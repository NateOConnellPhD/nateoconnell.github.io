"""Exercise concurrent publication using tiny local Git fixtures, without APIs."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from push_generated import checked_feed, newest_feed, push
from sync_data import encoded, envelope, instant, sync
from test_sync_data import fixture

ROOT = Path(__file__).resolve().parents[2]
GAME_PATH = '_cfb_data/seasons/2026/games.json'


def game_feed(hour, points=27):
    game = fixture()['/games'][0]
    game['homePoints'] = points
    return envelope(2026, '/games', {'year': 2026, 'seasonType': 'both', 'classification': 'fbs'},
                    [game], f'2026-11-29T{hour:02d}:00:00+00:00')


class FeedTests(unittest.TestCase):
    def test_newest_observation_wins_regardless_of_push_order(self):
        early, late = game_feed(1), game_feed(2, 31)
        for a, b in ((early, late), (late, early)):
            self.assertEqual(newest_feed(encoded(a), encoded(b), 2026, 'games.json'), late)

    def test_same_timestamp_conflicting_results_are_not_guessed(self):
        with self.assertRaisesRegex(ValueError, 'same time'):
            newest_feed(encoded(game_feed(1)), encoded(game_feed(1, 31)), 2026, 'games.json')

    def test_invalid_provenance_is_rejected(self):
        for change in ({'season': 2025}, {'source': 'https://example.invalid/games'},
                       {'parameters': {'year': 2026}}, {'payload_sha256': 'incorrect'},
                       {'retrieved_at': '2026-11-29T01:00:00'}, {'payload': []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                checked_feed(encoded({**game_feed(1), **change}), 2026, 'games.json')


class ConcurrentPushTests(unittest.TestCase):
    def setUp(self):
        self.parent = ROOT / '.codex-tmp/cfb-publication-review'
        created = not self.parent.exists()
        self.parent.mkdir(parents=True, exist_ok=True)
        if created: self.addCleanup(self.parent.rmdir)
        temporary = tempfile.TemporaryDirectory(dir=self.parent)
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.repo = self.folder / 'work'; self.repo.mkdir()
        self.remote = self.folder / 'remote.git'
        self.run_git('init', '--bare', str(self.remote))
        self.run_git('init', '-b', 'main')
        self.run_git('config', 'user.name', 'Publication fixture')
        self.run_git('config', 'user.email', 'fixture@example.invalid')
        self.run_git('config', 'commit.gpgsign', 'false')
        self.run_git('remote', 'add', 'origin', str(self.remote))
        self.save_inputs(0, 27)
        self.write('page.md', 'Existing website page\n')
        self.commit('Initial fixture')
        self.run_git('push', 'origin', 'main')

    def run_git(self, *args, check=True):
        return subprocess.run(['git', *args], cwd=self.repo, check=check,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, name, value):
        path = self.repo / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)

    def commit(self, message):
        self.run_git('add', '--all')
        self.run_git('commit', '-m', message)
        return self.run_git('rev-parse', 'HEAD').stdout.strip()

    def save_inputs(self, hour, points):
        raw = fixture(); raw['/games'][0]['homePoints'] = points
        fcs = dict(raw['/games'][0], id=201, homeId=8, awayId=9,
                   homeTeam='FCS A', awayTeam='FCS B', homeClassification='fcs', awayClassification='fcs')

        def fetch(endpoint, parameters, key):
            return copy.deepcopy([fcs] if parameters.get('classification') == 'fcs' else raw[endpoint])

        sync(2026, 'fixture-only', destination=self.repo / '_cfb_data/seasons', fetcher=fetch,
             now=instant(f'2026-11-29T{hour:02d}:00:00+00:00'))

    def concurrent_updates(self, local_newer=False):
        self.run_git('checkout', '-b', 'codex/pending')
        self.save_inputs(3 if local_newer else 1, 31)
        self.write('assets/data/cfb/index.json', '{"latest":"ranking"}\n')
        local = self.commit('Checked ranking')
        self.run_git('checkout', 'main')
        self.save_inputs(1 if local_newer else 3, 42)
        self.write('assets/data/cfb/projections/index.json', '{"latest":"forecast"}\n')
        self.write('page.md', 'Concurrent manual website edit\n')
        remote = self.commit('Checked forecast and separate page edit')
        self.run_git('push', 'origin', 'main')
        self.run_git('checkout', 'codex/pending')
        return local, remote

    def assert_publications_preserved(self, commits, points):
        for commit in commits:
            self.run_git('merge-base', '--is-ancestor', commit.decode(), 'HEAD')
        self.assertEqual(self.run_git('rev-parse', 'HEAD').stdout,
                         self.run_git('--git-dir', str(self.remote), 'rev-parse', 'main').stdout)
        self.assertEqual(json.loads((self.repo / GAME_PATH).read_text())['payload'][0]['homePoints'], points)
        normalized = json.loads((self.repo / '_cfb_data/seasons/2026/normalized.json').read_text())
        self.assertEqual(next(g for g in normalized['games'] if g['id'] == 101)['home_points'], points)
        self.assertEqual((self.repo / 'page.md').read_text(), 'Concurrent manual website edit\n')
        for name in ('assets/data/cfb/index.json', 'assets/data/cfb/projections/index.json'):
            self.assertTrue((self.repo / name).exists())
        self.assertFalse(self.run_git('status', '--porcelain').stdout)

    def test_slower_ranking_cannot_replace_newer_forecast_feed(self):
        commits = self.concurrent_updates()
        push(self.repo)
        self.assert_publications_preserved(commits, 42)

    def test_newer_ranking_feed_survives_earlier_forecast_push(self):
        commits = self.concurrent_updates(local_newer=True)
        push(self.repo)
        self.assert_publications_preserved(commits, 31)

    def test_public_index_conflict_stops_without_pushing(self):
        self.run_git('checkout', '-b', 'codex/pending')
        self.write('assets/data/cfb/index.json', '{"latest":"local"}\n')
        self.commit('Local publication')
        self.run_git('checkout', 'main')
        self.write('assets/data/cfb/index.json', '{"latest":"remote"}\n')
        remote = self.commit('Concurrent publication')
        self.run_git('push', 'origin', 'main')
        self.run_git('checkout', 'codex/pending')
        with self.assertRaisesRegex(ValueError, 'Refusing to overwrite'):
            push(self.repo)
        self.assertEqual(self.run_git('--git-dir', str(self.remote), 'rev-parse', 'main').stdout.strip(), remote)

    def test_disjoint_changes_merge_normally(self):
        self.run_git('checkout', '-b', 'codex/pending')
        self.write('assets/data/cfb/index.json', '{"latest":"ranking"}\n')
        local = self.commit('Local publication')
        self.run_git('checkout', 'main')
        self.write('page.md', 'Concurrent edit\n')
        remote = self.commit('Remote edit')
        self.run_git('push', 'origin', 'main')
        self.run_git('checkout', 'codex/pending')
        push(self.repo)
        for commit in (local, remote):
            self.run_git('merge-base', '--is-ancestor', commit.decode(), 'HEAD')
        self.assertEqual((self.repo / 'page.md').read_text(), 'Concurrent edit\n')


if __name__ == '__main__':
    unittest.main()
