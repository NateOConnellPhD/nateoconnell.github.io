"""Offline regression checks for partial-week forecasts and saved slate labels."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts/cfb')]
from cfb_forecast import inputs, export


class SlateTests(unittest.TestCase):
    def setUp(self):
        self.observed = '2026-11-27T13:23:00Z'
        base = dict(season=2026, seasonType='regular', week=13, homeId=1, awayId=2,
                    neutralSite=False, completed=False)
        self.raw = [dict(base, id=1, week=12, completed=True, startDate='2026-11-21T20:00:00Z'),
                    dict(base, id=2, completed=True, startDate='2026-11-26T20:00:00Z'),
                    dict(base, id=3, startDate='2026-11-28T20:00:00Z'),
                    dict(base, id=4, week=14, startDate='2026-12-05T20:00:00Z'),
                    dict(base, id=5, startDate='2026-11-28T23:00:00Z', notes='Cancelled')]
        self.fitted = dict(teams=[{'id': n, 'classification': 'fbs'} for n in (1, 2)],
                          games=[dict(id=g['id'], week=g['week'], start_date=g['startDate'],
                                      home_fbs=True, away_fbs=True) for g in self.raw if g['completed']],
                          data={'margin': [6, 7]}, strength_structure={},
                          home_history={'input_sha256': 'unchanged'})
        self.prior = dict(mean_by_id={'1': 1., '2': 0.}, sd=6., fcs_mean_by_id={},
                          fcs_sd=7., fcs_gap=20., tau_fbs=10., tau_fcs=10., sigma=14., config={})

    def load(self, week=None):
        saved = json.dumps({'retrieved_at': self.observed, 'payload': self.raw})
        original = Path.read_text
        def read(path, *args, **kwargs):
            return saved if path.name in ('games.json', 'games-fcs.json') else original(path, *args, **kwargs)
        with patch.object(inputs, 'preseason', return_value=self.prior), \
                patch.object(inputs, 'load_fit_inputs', return_value=copy.deepcopy(self.fitted)), \
                patch.object(Path, 'read_text', autospec=True, side_effect=read):
            return inputs.load(2026, forecast_week=week)

    def test_thursday_final_does_not_drop_saturday_or_advance_slate(self):
        fit, _, _, games, _, _ = self.load()
        self.assertEqual(fit['last_training_week'], 13)
        self.assertEqual(fit['forecast_week'], 14, 'QB cutoff must still include Thursday’s result')
        self.assertEqual([g['id'] for g in games], [3, 4])
        self.assertEqual(games[0]['week'], 13)
        self.assertEqual([g['ahead'] for g in games], [1, 1], 'Preserve the supplied drift horizon')

    def test_after_all_saturday_games_finish_next_slate_becomes_current(self):
        self.observed = '2026-11-29T13:23:00Z'
        self.raw[2]['completed'] = True
        fit, _, _, games, _, _ = self.load()
        self.assertEqual(fit['forecast_week'], 14)
        self.assertEqual([g['id'] for g in games], [4])

    def test_in_progress_game_is_not_reintroduced_as_upcoming(self):
        self.observed = '2026-11-28T21:00:00Z'
        self.assertEqual([g['id'] for g in self.load()[3]], [4])

    def test_historical_week_still_excludes_its_own_results(self):
        fit, _, _, games, observed, _ = self.load(13)
        self.assertEqual([g['id'] for g in fit['games']], [1])
        self.assertEqual(fit['data']['margin'], [6])
        self.assertEqual(fit['forecast_week'], 13)
        self.assertEqual([g['id'] for g in games], [2, 3])
        self.assertEqual(observed, '2026-11-26T20:00:00+00:00')

    def test_index_labels_slate_and_keeps_prior_predictions_for_lookback(self):
        parent = Path(os.environ.get('CFB_TEST_TMP', ROOT / '.codex-tmp/cfb-slate-review'))
        created = not parent.exists()
        parent.mkdir(parents=True, exist_ok=True)
        if created: self.addCleanup(parent.rmdir)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            meta = dict(season=2026, week=13, through_date=self.raw[1]['startDate'],
                        observed_at=self.observed, input_key='first')
            game = dict(id=3, week=13, date=self.raw[2]['startDate'], season_type='regular')
            a = export.write({'meta': meta, 'games': [game]}, {}, directory)
            b = export.write({'meta': {**meta, 'input_key': 'revised'}, 'games': [game]}, {}, directory)
            index = json.loads((Path(directory) / 'index.json').read_text())
            self.assertEqual(index['latest'], b['id'])
            self.assertEqual(len(index['snapshots']), 2)
            self.assertTrue((Path(directory) / a['file']).exists())
            self.assertEqual([r['forecast_week'] for r in index['snapshots']], [13, 13])
            self.assertEqual(b['forecast_season_type'], 'regular')
            self.assertIsNotNone(b['saved_at'])


if __name__ == '__main__': unittest.main()
