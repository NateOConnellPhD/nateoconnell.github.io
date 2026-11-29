"""Publish completed weeks using the existing cached fitting pipeline.

Calendar selection belongs here, outside the numerical request-key sources:
changing when a snapshot becomes current must not invalidate historical fits.
"""
import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import update_rankings as pipeline
from historical_rankings import closed_weeks, prepare_history, record_sampling_failure
from sampling_retry import ExactLOOSamplingError
from full_fit_retry import FullFitSamplingError
from season_inputs import load_fit_inputs as load_inputs
from sync_data import DATA, UTC, encoded, instant, read_saved, sync, normalize, merge_games
from home_history_inputs import ensure_history


def calendar_for(season, root=DATA):
    saved = read_saved(root / str(season) / 'calendar.json', season, '/calendar', {'year': season})
    if saved is None:
        raise ValueError(f'Missing saved calendar for {season}')
    return saved['payload']


def history_allowed(now):
    """Reserve the shared publication queue for the weekend's current results."""
    local = now.astimezone(ZoneInfo('America/New_York'))
    return not (8 <= local.month <= 12 and
                ((local.weekday() == 5 and local.hour >= 22) or
                 (local.weekday() == 6 and local.hour < 13)))


def prepare_archive(retry_failed=False):
    now = dt.datetime.now(UTC)
    if history_allowed(now):
        return prepare_history(retry_failed=retry_failed)
    plan = {'mode': 'history', 'season': pipeline.current_season(now),
            'key': 'current-week-priority', 'needs_fit': False, 'history_deferred': True}
    pipeline.TASK.mkdir(parents=True, exist_ok=True)
    pipeline.PLAN.write_bytes(encoded(plan))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
            handle.write(f"season={plan['season']}\nkey={plan['key']}\nneeds_fit=false\ncontinue_history=false\n")
    print(json.dumps(plan), flush=True)


def current_plan(season, now, root=DATA, destination=pipeline.PUBLIC):
    saved = read_saved(root / str(season) / 'games.json', season, '/games',
                       {'year': season, 'seasonType': 'both', 'classification': 'fbs'})
    if saved is None:
        raise ValueError(f'Missing saved games for {season}')
    fcs = read_saved(root / str(season) / 'games-fcs.json', season, '/games',
                     {'year': season, 'seasonType': 'both', 'classification': 'fcs'})
    if fcs is None: raise ValueError(f'Missing saved FCS games for {season}; sync the season first')
    observed = min(now, instant(saved['retrieved_at']), instant(fcs['retrieved_at']))
    calendar = read_saved(root / str(season) / 'calendar.json', season, '/calendar', {'year': season})
    if calendar is None: raise ValueError(f'Missing saved calendar for {season}')
    weeks = closed_weeks(calendar['payload'], observed)
    early = {}
    candidates = [w for w in calendar['payload'] if w['seasonType'] == 'regular' and w['week'] >= 0
                  and instant(w['startDate']) <= observed < instant(w['endDate'])]
    if candidates:
        teams = read_saved(root / str(season) / 'teams.json', season, '/teams/fbs', {'year': season})
        if teams is None: raise ValueError(f'Missing saved teams for {season}')
        normalized = normalize(season, teams['payload'], calendar['payload'],
                               merge_games(saved['payload'], fcs['payload']), observed, include_fcs=True)
        for window in candidates:
            # Include pending Division I games, but exclude cancelled games,
            # FCS playoffs, and opponents outside the statistical scope.
            games = [g for g in normalized['games'] if g['week'] == window['week']
                     and g['season_type'] == 'regular'
                     and set(g['exclusions']) <= {'not_completed', 'future_game'}]
            if games and all(g['eligible'] for g in games):
                early[window['week']] = {
                    'basis': 'all_scheduled_games_final', 'checked_at': observed.isoformat(),
                    'calendar_end': instant(window['endDate']).isoformat(),
                    'game_ids': sorted(g['id'] for g in games),
                    'source_sha256': {name: source['payload_sha256'] for name, source in
                        (('teams', teams), ('calendar', calendar), ('games', saved), ('games-fcs', fcs))}}
    weeks = sorted(set(weeks) | set(early), reverse=True)
    for week in weeks:
        cutoff = {'as_of': observed.isoformat()} if week in early else {}
        try:
            inputs = load_inputs(season, through_week=week, root=root, **cutoff)
        except ValueError as error:
            if str(error) == 'No eligible completed games at the selected cutoff':
                continue
            raise
        key = pipeline.request_key(inputs)
        reusable = pipeline.matching_snapshot(pipeline.read_index(destination), key, destination, historical=True)
        if reusable and (reusable.get('week_complete') is False
                         or (week in early and not reusable.get('week_completion'))):
            reusable = None
        return {'mode': 'current', 'season': season, 'through_week': week,
                'key': key, 'needs_fit': reusable is None, **cutoff,
                **({'week_completion': early[week]} if week in early else {})}
    return {'mode': 'current', 'season': season, 'key': 'no-completed-week',
            'needs_fit': False, 'no_completed_week': True}


def mark_completed(index, root=DATA):
    seasons = {r['season'] for r in index['snapshots']}
    windows = {season: {w['week']: w for w in calendar_for(season, root)
                        if w['seasonType'] == 'regular'} for season in seasons}
    for row in index['snapshots']:
        window = windows[row['season']].get(row['week'])
        end = instant(window['endDate']) if window else None
        # Compare with the snapshot's own cutoff, never today's clock. An old
        # partial-week snapshot does not become complete just by getting older.
        cutoff = instant(row['data_cutoff'])
        proof = row.get('week_completion') or {}
        all_final = (end is not None and proof.get('basis') == 'all_scheduled_games_final'
                     and proof.get('checked_at') == row['data_cutoff']
                     and proof.get('calendar_end') == end.isoformat()
                     and bool(proof.get('game_ids')) and instant(window['startDate']) <= cutoff < end)
        row['week_complete'] = bool(end is not None and (cutoff >= end or all_final))
    complete = [r for r in index['snapshots'] if r['week_complete']]
    latest = max(complete, key=lambda r: (r['season'], r['week'], instant(r['data_cutoff']),
                                        instant(r['published_at'])), default=None)
    index['latest'] = latest['id'] if latest else None
    return index


def refresh_index(destination=pipeline.PUBLIC, root=DATA):
    pipeline.write_index(mark_completed(pipeline.read_index(destination), root), destination)


def completed_poll(season, now, root=DATA, destination=pipeline.PUBLIC):
    """After this weekend publishes, overnight polls need no provider requests."""
    if not all((root / str(season) / f'{name}.json').exists()
               for name in ('games', 'games-fcs', 'teams', 'calendar')):
        return None
    active = {w['week'] for w in calendar_for(season, root) if w['seasonType'] == 'regular'
              and instant(w['startDate']) <= now < instant(w['endDate'])}
    if not active: return None
    plan = current_plan(season, now, root, destination)
    if plan.get('through_week') in active and not plan['needs_fit'] and plan.get('week_completion'):
        return {**plan, 'poll_unchanged': True, 'requests': 0}
    return None


def prepare(season, refresh_metadata=False, poll=False):
    now = dt.datetime.now(UTC)
    year = pipeline.current_season(now) if season == 'current' else int(season)
    if not 2002 <= year <= now.year:
        raise ValueError('Use a season from 2002 through the current year')
    plan = completed_poll(year, now) if poll and not refresh_metadata else None
    if plan is None:
        fetched = sync(year, os.environ.get('CFBD_API_KEY', ''), refresh_metadata=refresh_metadata)
        historical_requests = ensure_history(year, os.environ.get('CFBD_API_KEY', ''))
        plan = current_plan(year, dt.datetime.now(UTC))
        plan['requests'] = fetched['requests'] + historical_requests
    pipeline.TASK.mkdir(parents=True, exist_ok=True)
    pipeline.PLAN.write_bytes(encoded(plan))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
            handle.write(f"season={year}\nkey={plan['key']}\nneeds_fit={str(plan['needs_fit']).lower()}\n")
    print(json.dumps(plan), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'complete', 'failed', 'history-gate'))
    parser.add_argument('--season', default='current')
    parser.add_argument('--refresh-metadata', action='store_true')
    parser.add_argument('--history', action='store_true')
    parser.add_argument('--retry-failed', action='store_true', help='Explicitly retry deferred archive weeks once')
    parser.add_argument('--poll', action='store_true', help='Skip provider refresh after this weekend is published')
    args = parser.parse_args()
    if args.phase == 'history-gate':
        print(str(history_allowed(dt.datetime.now(UTC))).lower())
        return
    if args.phase == 'prepare':
        try:
            if args.history:
                prepare_archive(retry_failed=args.retry_failed)
            else:
                prepare(args.season, args.refresh_metadata, args.poll)
        except (ValueError, KeyError, OSError) as error:
            # Preparation can fail before a plan exists. Save that failure too,
            # so the website does not suggest the stopped queue is still running.
            year = None if args.history else (pipeline.current_season(dt.datetime.now(UTC))
                                             if args.season == 'current' else int(args.season))
            pipeline.record_failure(year, historical=args.history, reason=str(error))
            if os.environ.get('GITHUB_OUTPUT'):
                with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
                    handle.write('status_saved=true\n')
            raise
    else:
        plan = json.loads(pipeline.PLAN.read_text())
        if args.phase == 'failed':
            if not plan.get('sampling_failure_recorded'):
                pipeline.record_failure(plan['season'], historical=plan.get('mode') != 'current')
        elif plan.get('no_completed_week'):
            print('No completed week with eligible games yet; retaining the last published rankings.')
        elif plan.get('poll_unchanged'):
            print('This weekend is already published; no provider requests, installation, or fit needed.')
        elif plan.get('history_deferred'):
            print('Historical fitting pauses for current-week publication; it resumes Sunday afternoon.')
        elif plan.get('history_done'):
            print(f"Archive pass finished; {plan['failed_weeks']} weeks still need sampling review."
                  if plan.get('failed_weeks') else 'All eligible historical weeks are saved; nothing to fit.')
        elif plan.get('history_scan_only'):
            print('Saved historical data; continuing to the next season with eligible games.')
        else:
            try:
                row = pipeline.complete()
            except (ExactLOOSamplingError, FullFitSamplingError) as error:
                historical = plan.get('mode') != 'current'
                if historical:
                    record_sampling_failure(plan, error)
                else:
                    pipeline.record_failure(plan['season'], reason=str(error), details=error.details)
                plan['sampling_failure_recorded'] = True
                pipeline.PLAN.write_bytes(encoded(plan))
                if os.environ.get('GITHUB_OUTPUT'):
                    with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
                        handle.write('sampling_failed=true\n')
                        if historical: handle.write('continue_history=true\n')
                # Keep this run visibly failed; the workflow may continue other
                # archive cutoffs only after the failure record is committed.
                raise
            if plan.get('mode') == 'current':
                index = pipeline.read_index()
                index['last_attempt'] = {'season': row['season'], 'at': dt.datetime.now(UTC).isoformat(),
                                         'status': 'updated' if plan['needs_fit'] else 'unchanged'}
                pipeline.write_index(index)
            if os.environ.get('GITHUB_STEP_SUMMARY'):
                with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as handle:
                    handle.write(f"## Margin of Merit: {row['season']}, through Week {row['week']}\n\n"
                                 f"{row['games']} completed Division I games in the joint fit; FBS teams ranked. Saved snapshot: `{row['id']}`.\n\n"
                                 "[View rankings](https://nateoconnell.com/blog/cfb/) after the Pages build.\n")
    refresh_index()


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        print('Weekly publication stopped: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
