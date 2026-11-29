"""Offline calendar, reuse and failure checks; temporary fixtures are cleaned."""
import copy
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import weekly_publication as weekly
from sync_data import UTC, instant, digest


class WeeklyTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 11, 20, 23, tzinfo=UTC)
        self.calendar = [
            {'season': 2026, 'week': 11, 'seasonType': 'regular', 'startDate': '2026-11-09T08:00:00Z', 'endDate': '2026-11-16T07:59:00Z'},
            {'season': 2026, 'week': 12, 'seasonType': 'regular', 'startDate': '2026-11-16T08:00:00Z', 'endDate': '2026-11-23T07:59:00Z'}]
        from test_sync_data import fixture
        raw = fixture()
        self.teams = raw['/teams/fbs']
        self.games = [dict(raw['/games'][0], id=week, week=week, startDate=f'2026-11-{day}T20:00:00Z')
                      for week, day in ((11, 14), (12, 21))]
        self.fcs_games = [dict(self.games[-1], id=201, homeId=8, awayId=9,
                              homeTeam='FCS A', awayTeam='FCS B', homeClassification='fcs', awayClassification='fcs')]
        self.observed = self.now
        def saved(path, *args):
            payload = {'calendar.json': self.calendar, 'teams.json': self.teams,
                       'games.json': self.games, 'games-fcs.json': self.fcs_games}[path.name]
            if path.name in ('games.json', 'games-fcs.json'):
                # Model a feed observed at this instant, not tomorrow's finals.
                payload = [dict(g, completed=False, homePoints=None, awayPoints=None)
                           if instant(g['startDate']) > self.observed else g for g in payload]
            return {'payload': payload, 'payload_sha256': digest(payload), 'retrieved_at': self.observed.isoformat()}
        self.saved = patch.object(weekly, 'read_saved', side_effect=saved)
        self.load = patch.object(weekly, 'load_inputs', side_effect=lambda year, **kw: {'through_week': kw['through_week']})
        self.key = patch.object(weekly.pipeline, 'request_key', side_effect=lambda inputs: str(inputs['through_week']))
        self.index = patch.object(weekly.pipeline, 'read_index', return_value={'snapshots': []})
        self.match = patch.object(weekly.pipeline, 'matching_snapshot', return_value=None)
        for p in (self.saved, self.load, self.key, self.index, self.match):
            mock = p.start(); self.addCleanup(p.stop)
            if p is self.load: self.loader = mock
            if p is self.match: self.matcher = mock

    def test_friday_uses_week_11_and_reuses_its_completed_snapshot(self):
        self.matcher.return_value = {'id': 'saved-week-11'}
        plan = weekly.current_plan(2026, self.now)
        self.assertEqual(plan['through_week'], 11)
        self.assertFalse(plan['needs_fit'])
        self.loader.assert_called_once_with(2026, through_week=11, root=weekly.DATA)
        self.assertTrue(self.matcher.call_args.kwargs['historical'])

    def test_next_week_requires_both_closed_calendar_and_fresh_data(self):
        monday = instant('2026-11-23T13:17:00Z')
        self.assertEqual(weekly.current_plan(2026, monday)['through_week'], 11)
        self.observed = monday
        self.assertEqual(weekly.current_plan(2026, monday)['through_week'], 12)
        self.observed = self.now
        self.assertEqual(weekly.current_plan(2026, self.now)['through_week'], 11)

    def test_no_closed_week_does_not_request_a_fit(self):
        self.observed = instant('2026-11-14T19:59:00Z')
        plan = weekly.current_plan(2026, self.observed)
        self.assertTrue(plan['no_completed_week'])
        self.assertFalse(plan['needs_fit'])
        self.loader.assert_not_called()

    def test_sunday_uses_finished_week_before_monday_calendar_boundary(self):
        self.observed = instant('2026-11-22T13:17:00Z')
        plan = weekly.current_plan(2026, self.observed)
        self.assertEqual(plan['through_week'], 12)
        self.assertEqual(plan['as_of'], self.observed.isoformat())
        self.assertEqual(plan['week_completion']['game_ids'], [12, 201])
        self.loader.assert_called_once_with(2026, through_week=12, root=weekly.DATA, as_of=plan['as_of'])
        row = dict(id='sunday-12', season=2026, week=12, data_cutoff=plan['as_of'],
                   published_at=plan['as_of'], week_completion=plan['week_completion'])
        self.assertEqual(weekly.mark_completed({'snapshots': [row]})['latest'], 'sunday-12')
        row['data_cutoff'] = self.now.isoformat()
        self.assertIsNone(weekly.mark_completed({'snapshots': [row]})['latest'])

    def test_sunday_waits_for_fresh_feeds_and_unfinished_fbs_or_fcs_games(self):
        sunday = instant('2026-11-22T13:17:00Z')
        self.assertEqual(weekly.current_plan(2026, sunday)['through_week'], 11)
        self.observed = sunday
        for game in (self.games[-1], self.fcs_games[-1]):
            game['completed'] = False
            self.assertEqual(weekly.current_plan(2026, sunday)['through_week'], 11)
            game['completed'] = True
        # Explicitly cancelled games do not hold up the whole weekend.
        self.fcs_games[-1].update(completed=False, notes='Cancelled')
        self.assertEqual(weekly.current_plan(2026, sunday)['through_week'], 12)

    def test_sunday_still_waits_for_games_scheduled_later_that_day(self):
        self.observed = instant('2026-11-22T13:17:00Z')
        self.games[-1].update(startDate='2026-11-22T20:00:00Z', completed=False)
        self.assertEqual(weekly.current_plan(2026, self.observed)['through_week'], 11)

    def test_partial_result_is_not_reused_as_a_finished_sunday(self):
        self.observed = instant('2026-11-22T13:17:00Z')
        self.matcher.return_value = {'id': 'partial-12', 'week_complete': False}
        self.assertTrue(weekly.current_plan(2026, self.observed)['needs_fit'])

    def test_final_results_publish_on_saturday_night_or_before_eight_eastern(self):
        for at in ('2026-11-22T04:17:00Z', '2026-11-22T08:17:00Z', '2026-11-22T12:59:00Z'):
            self.observed = instant(at)
            plan = weekly.current_plan(2026, self.observed)
            self.assertEqual(plan['through_week'], 12)
            row = dict(id='final-12', season=2026, week=12, data_cutoff=plan['as_of'],
                       published_at=plan['as_of'], week_completion=plan['week_completion'])
            self.assertEqual(weekly.mark_completed({'snapshots': [row]})['latest'], 'final-12')

    def test_overnight_poll_waits_for_late_game_then_reuses_the_published_fit(self):
        self.observed = instant('2026-11-22T08:17:00Z')
        self.games[-1].update(startDate='2026-11-22T04:30:00Z', completed=False)
        self.assertEqual(weekly.current_plan(2026, self.observed)['through_week'], 11)
        self.games[-1]['completed'] = True
        plan = weekly.current_plan(2026, self.observed)
        self.assertEqual(plan['through_week'], 12)
        self.assertTrue(plan['needs_fit'])
        self.matcher.return_value = {'id': 'final-12', 'week_complete': True,
                                     'week_completion': plan['week_completion']}
        self.observed = instant('2026-11-22T08:47:00Z')
        repeated = weekly.current_plan(2026, self.observed)
        self.assertEqual(repeated['key'], plan['key'])
        self.assertFalse(repeated['needs_fit'], 'A newer observation alone must not start another fit')

    def test_completed_poll_skips_only_the_published_active_week(self):
        self.observed = instant('2026-11-22T08:47:00Z')
        self.matcher.return_value = {'id': 'final-12', 'week_complete': True,
                                     'week_completion': {'basis': 'all_scheduled_games_final'}}
        with patch.object(Path, 'exists', return_value=True):
            self.assertTrue(weekly.completed_poll(2026, self.observed)['poll_unchanged'])
            self.matcher.return_value = None
            self.assertIsNone(weekly.completed_poll(2026, self.observed), 'Unpublished or changed inputs need refresh')
            self.games[-1]['completed'] = False
            self.matcher.return_value = {'id': 'final-11', 'week_complete': True}
            self.assertIsNone(weekly.completed_poll(2026, self.observed), 'Last week cannot suppress current results')

    def test_completed_poll_preparation_has_no_api_requests(self):
        now = instant('2026-11-22T09:17:00Z')
        ready = {'mode': 'current', 'season': 2026, 'key': 'current', 'needs_fit': False,
                 'poll_unchanged': True, 'requests': 0}
        with patch.object(weekly.dt, 'datetime') as clock, \
                patch.object(weekly, 'completed_poll', return_value=ready) as poll, \
                patch.object(weekly, 'sync') as sync, patch.object(weekly, 'ensure_history') as history, \
                patch.object(weekly.pipeline, 'TASK'), patch.object(weekly.pipeline, 'PLAN') as plan, \
                patch.dict(os.environ, {'GITHUB_OUTPUT': ''}):
            clock.now.return_value = now
            weekly.prepare('2026', poll=True)
            poll.assert_called_once_with(2026, now)
            sync.assert_not_called(); history.assert_not_called()
            self.assertEqual(json.loads(plan.write_bytes.call_args.args[0]), ready)

    def test_week_zero_is_supported_and_postseason_is_ignored(self):
        self.calendar = [{'week': 0, 'seasonType': 'regular', 'startDate': '2026-08-24T08:00:00Z', 'endDate': '2026-08-31T07:59:00Z'},
                         {'week': 1, 'seasonType': 'postseason', 'endDate': '2026-08-31T07:59:00Z'}]
        self.assertEqual(weekly.current_plan(2026, self.now)['through_week'], 0)

    def test_empty_fbs_week_preserves_previous_completed_week(self):
        self.observed = instant('2026-11-23T13:17:00Z')
        def inputs(year, through_week, **kw):
            if through_week == 12:
                raise ValueError('No eligible completed games at the selected cutoff')
            return {'through_week': through_week}
        self.loader.side_effect = inputs
        self.assertEqual(weekly.current_plan(2026, self.observed)['through_week'], 11)

    def test_partial_snapshot_never_becomes_a_completed_week(self):
        partial = {'id': 'partial-12', 'season': 2026, 'week': 12,
                   'data_cutoff': self.now.isoformat(), 'published_at': self.now.isoformat()}
        complete = {**partial, 'id': 'complete-11', 'week': 11, 'data_cutoff': '2026-11-16T07:59:00Z'}
        index = {'snapshots': [partial, complete], 'latest': partial['id']}
        originals = copy.deepcopy(index['snapshots'])
        weekly.mark_completed(index)
        self.assertEqual(index['latest'], 'complete-11')
        self.assertEqual([r['week_complete'] for r in index['snapshots']], [False, True])
        self.assertEqual([{k: v for k, v in r.items() if k != 'week_complete'}
                          for r in index['snapshots']], originals)
        full12 = {**partial, 'id': 'complete-12', 'data_cutoff': '2026-11-23T07:59:00Z'}
        index['snapshots'].insert(0, full12)
        weekly.mark_completed(index)
        self.assertEqual(index['latest'], 'complete-12')
        self.assertFalse(partial['week_complete'])


class QueuePriorityTests(unittest.TestCase):
    def test_backfill_yields_overnight_in_eastern_time_including_dst(self):
        for at in ('2026-11-22T03:00:00Z', '2026-11-22T17:59:00Z',
                   '2026-09-06T02:00:00Z', '2026-09-06T16:59:00Z'):
            self.assertFalse(weekly.history_allowed(instant(at)), at)
        for at in ('2026-11-22T02:59:00Z', '2026-11-22T18:00:00Z',
                   '2026-09-06T17:00:00Z', '2027-01-03T08:00:00Z'):
            self.assertTrue(weekly.history_allowed(instant(at)), at)

    def test_queued_archive_run_defers_without_fitting_or_fetching(self):
        now = instant('2026-11-22T08:00:00Z')
        with patch.object(weekly.dt, 'datetime') as clock, \
                patch.object(weekly, 'prepare_history') as history, \
                patch.object(weekly.pipeline, 'TASK'), patch.object(weekly.pipeline, 'PLAN') as plan, \
                patch.dict(os.environ, {'GITHUB_OUTPUT': ''}):
            clock.now.return_value = now
            weekly.prepare_archive()
            history.assert_not_called()
            saved = json.loads(plan.write_bytes.call_args.args[0])
            self.assertTrue(saved['history_deferred'])
            self.assertFalse(saved['needs_fit'])

    def test_archive_resumes_after_the_current_update_window(self):
        now = instant('2026-11-22T18:17:00Z')
        with patch.object(weekly.dt, 'datetime') as clock, patch.object(weekly, 'prepare_history') as history:
            clock.now.return_value = now
            weekly.prepare_archive(retry_failed=True)
            history.assert_called_once_with(retry_failed=True)


class PreparationFailureTests(unittest.TestCase):
    def test_prepare_failure_is_recorded_without_a_plan_and_can_be_committed(self):
        base = Path(os.environ.get('CFB_TEST_TMP', weekly.DATA.parents[1] / '.codex-tmp/cfb-weekly-review'))
        created = not base.exists()
        base.mkdir(parents=True, exist_ok=True)
        if created: self.addCleanup(base.rmdir)
        with tempfile.TemporaryDirectory(dir=base) as folder:
            for historical in (False, True):
                with self.subTest(historical=historical):
                    index = {'latest': 'last-good', 'snapshots': [{'id': 'last-good'}],
                             'backfill': {'status': 'pending', 'remaining': 10}}
                    output = Path(folder) / ('history' if historical else 'current')
                    argv = ['weekly_publication.py', 'prepare', '--season', '2026'] + (['--history'] if historical else [])
                    with patch.object(weekly, 'prepare', side_effect=ValueError('unresolved tied final')), \
                         patch.object(weekly, 'prepare_archive', side_effect=ValueError('unresolved tied final')), \
                         patch.object(weekly.pipeline, 'read_index', return_value=index), \
                         patch.object(weekly.pipeline, 'write_index') as write, \
                         patch.object(weekly, 'refresh_index') as refresh, \
                         patch.dict(os.environ, {'GITHUB_OUTPUT': str(output)}), patch('sys.argv', argv):
                        with self.assertRaisesRegex(ValueError, 'unresolved tied final'):
                            weekly.main()
                    write.assert_called_once_with(index, weekly.pipeline.PUBLIC)
                    self.assertEqual(index['latest'], 'last-good')
                    self.assertEqual(index['snapshots'], [{'id': 'last-good'}])
                    self.assertEqual(index['backfill']['remaining'], 10)
                    failure = index['backfill' if historical else 'last_attempt']
                    self.assertEqual(failure['status'], 'failed')
                    self.assertEqual(failure['reason'], 'unresolved tied final')
                    if not historical:
                        self.assertEqual(index['backfill']['status'], 'blocked')
                    self.assertEqual(output.read_text(), 'status_saved=true\n')
                    refresh.assert_not_called()


if __name__ == '__main__':
    unittest.main()
