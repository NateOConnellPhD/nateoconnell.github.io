"""Push a checked publication without serializing independent model fits.

Only conflicting provider envelopes may be resolved automatically. Keep the
newest validated observation and rebuild its derived season data. Public
ranking/forecast indexes and maintained source must merge without conflicts.
"""
import json
import re
import subprocess
from pathlib import Path

from sync_data import API, SCHEMA, digest, encoded, instant, merge_games, normalize

ROOT = Path(__file__).resolve().parents[2]
FEEDS = {
    'teams.json': ('/teams/fbs', {}),
    'calendar.json': ('/calendar', {}),
    'games.json': ('/games', {'seasonType': 'both', 'classification': 'fbs'}),
    'games-fcs.json': ('/games', {'seasonType': 'both', 'classification': 'fcs'}),
}
SHARED = re.compile(r'_cfb_data/seasons/([0-9]{4})/(teams|calendar|games|games-fcs|normalized)\.json')


def git(root, *args, check=True):
    return subprocess.run(['git', *args], cwd=root, check=check,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def checked_feed(body, season, name):
    value = json.loads(body)
    endpoint, parameters = FEEDS[name]
    if (value.get('schema') != SCHEMA or value.get('season') != season
            or value.get('source') != API + endpoint
            or value.get('parameters') != {'year': season, **parameters}
            or not isinstance(value.get('payload'), list)
            or value.get('payload_sha256') != digest(value['payload'])):
        raise ValueError(f'Invalid provider envelope: {season}/{name}')
    instant(value['retrieved_at'])
    return value


def newest_feed(ours, theirs, season, name):
    left = checked_feed(ours, season, name)
    right = checked_feed(theirs, season, name)
    a, b = (instant(v['retrieved_at']) for v in (left, right))
    if a == b and left != right:
        raise ValueError(f'Conflicting observations at the same time: {season}/{name}')
    return left if a >= b else right


def resolve_feeds(root):
    paths = [p.decode() for p in git(root, 'diff', '--name-only', '--diff-filter=U', '-z').stdout.split(b'\0') if p]
    if not paths:
        raise ValueError('Git merge failed without a resolvable provider conflict')
    unexpected = [p for p in paths if not SHARED.fullmatch(p)]
    if unexpected:
        raise ValueError('Refusing to overwrite conflicting source or publication: ' + ', '.join(unexpected))
    # Validate every resolution before changing the conflicted worktree.
    writes, seasons = {}, set()
    for path in paths:
        season = int(SHARED.fullmatch(path)[1]); seasons.add(season)
        name = Path(path).name
        if name == 'normalized.json':
            continue  # Always derive this from the chosen raw feeds below.
        sides = [git(root, 'show', f':{stage}:{path}', check=False) for stage in (2, 3)]
        if any(p.returncode for p in sides):
            raise ValueError('Refusing a provider deletion conflict: ' + path)
        writes[path] = newest_feed(sides[0].stdout, sides[1].stdout, season, name)
    for season in sorted(seasons):
        folder = f'_cfb_data/seasons/{season}'
        feeds = {}
        for name in FEEDS:
            path = f'{folder}/{name}'
            if path in writes:
                feeds[name] = writes[path]
            elif (root / path).exists():
                feeds[name] = checked_feed((root / path).read_bytes(), season, name)
        derived = f'{folder}/normalized.json'
        if len(feeds) == len(FEEDS):
            observed = min(instant(feeds[n]['retrieved_at']) for n in ('games.json', 'games-fcs.json'))
            writes[derived] = normalize(season, feeds['teams.json']['payload'], feeds['calendar.json']['payload'],
                merge_games(feeds['games.json']['payload'], feeds['games-fcs.json']['payload']),
                observed, include_fcs=True)
        elif derived in paths or (root / derived).exists():
            raise ValueError(f'Cannot rebuild season {season} without its complete provider feeds')
        # Home-history-only seasons legitimately contain just teams and FBS games.
    for path, value in writes.items():
        (root / path).write_bytes(encoded(value))
    git(root, 'add', '--', *writes)
    git(root, 'diff', '--cached', '--check')
    git(root, 'commit', '--no-edit')
    print('Merged concurrent provider observations for seasons: ' + ', '.join(map(str, sorted(seasons))), flush=True)


def push(root=ROOT):
    root = Path(root)
    if git(root, 'status', '--porcelain', '--untracked-files=no').stdout:
        raise ValueError('Commit the checked publication before pushing')
    if git(root, 'rev-parse', '-q', '--verify', 'MERGE_HEAD', check=False).returncode == 0:
        raise ValueError('Resolve the existing merge before publishing')
    for attempt in range(1, 4):
        git(root, 'fetch', 'origin', 'main')
        # A shallow Actions checkout still contains its common starting commit.
        merged = git(root, 'merge', '--no-edit', 'FETCH_HEAD', check=False)
        if merged.returncode:
            resolve_feeds(root)
        pushed = git(root, 'push', 'origin', 'HEAD:main', check=False)
        if pushed.returncode == 0:
            print('Saved checked publication to main.', flush=True)
            return
        print(f'Push attempt {attempt} did not complete: ' + pushed.stderr.decode().strip(), flush=True)
    raise RuntimeError('Could not push after three attempts; checked local commits were retained')


if __name__ == '__main__':
    push()
