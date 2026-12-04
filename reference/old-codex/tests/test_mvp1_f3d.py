import sys
import unittest
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mvp1_f3d import predict, losses


class F3DChronologyTests(unittest.TestCase):
    def row(self, outcome, yards):
        return pd.DataFrame([{"season": 2023, "week": 3, "game_id": "target", "player_id": "p",
                              "roster_position": "RB", "market": "RB_rushing", "period": "development",
                              "roster_status": "ACT", "prior_observed_games": 2, "season_mean": 20.0,
                              "outcome_state": outcome, "yards": yards, "stat_team": "X",
                              "stat_position": "RB", "stat_position_disagrees": False}])

    def test_target_and_future_stats_do_not_change_predictions(self):
        h = defaultdict(list)
        h[("RB", 2023, "p")] = [(1, "g1", 10.0, 3), (2, "g2", 30.0, 8),
                                (3, "target", 999.0, 99), (4, "future", 999.0, 99)]
        spread = {(2023, 3, "RB_rushing"): (30, 10.0)}
        a = predict(self.row("recorded_value", 999), h, spread)
        h[("RB", 2023, "p")][-2:] = [(3, "target", -999.0, 0), (4, "future", -999.0, 0)]
        b = predict(self.row("missing_stat_row", float("nan")), h, spread)
        for method in ("frequency_raw", "frequency_jeffreys", "normal_season"):
            self.assertTrue(a[method].equals(b[method]))
        self.assertTrue(b.attained.isna().all())
        self.assertEqual(a.prior_source_game_ids.iloc[0], "g1,g2")

    def test_log_floor_only(self):
        brier, logloss = losses([0, 1], [1, 0])
        self.assertEqual(brier.tolist(), [1, 1])
        self.assertTrue(all(x > 10 for x in logloss))


if __name__ == "__main__":
    unittest.main()
