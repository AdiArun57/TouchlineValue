"""Regression checks for identity joins, date boundaries and published forecasts."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import numpy as np
import pandas as pd

from build_forecasts import LEAGUES, METRICS, fit_predict, load_roster, rolling_origin_split


ROOT = Path(__file__).resolve().parents[1]


class PlayerMatchingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        players = pd.DataFrame([
            [10660, "João Gomes", "J. Gomes", None, "midfielder", 10, "Aston Villa", "2026-11-08"],
            [2, "Shared Name", "S. Name", None, "forward", 10, "Aston Villa", "2026-11-08"],
            [3, "João Gomes", "J. Gomes", "2003-01-01", "midfielder", 10, "Aston Villa", "2026-11-08"],
            [4, "Unique Player", "U. Player", None, "defender", 10, "Aston Villa", "2026-11-08"],
        ], columns=["player_id", "name", "short_name", "birth_date", "usual_position_group",
                    "current_team_id", "current_team_name", "team_as_of"])
        self.write_zip("players", {
            "players": players,
            "format_version": pd.DataFrame({"built_at": ["2026-11-10"]}),
        })
        for league, (_, filename) in LEAGUES.items():
            matches = pd.DataFrame({
                "local_date": ["2026-08-01"], "home_team_id": [10 if league == "GB1" else 99],
                "away_team_id": [11 if league == "GB1" else 98],
            })
            membership = pd.DataFrame([
                [10660, 20, "2023-08-01", "2026-05-17"],
                [2, 20, "2023-08-01", "2026-05-17"],
                [2, 21, "2024-08-01", "2026-05-17"],
            ], columns=["player_id", "team_id", "from_date", "to_date"])
            self.write_zip(filename, {
                "matches": matches, "squad_memberships": membership,
                "teams": pd.DataFrame({"team_id": [20, 21], "name": ["Wolverhampton Wanderers", "Other Club"]}),
            })
        self.profiles = pd.DataFrame([
            [735570, "João Gomes", "João", "Gomes", "2001-02-12", "Wolverhampton Wanderers"],
            [343488, "João Gomes", "João", "Gomes", "1997-04-29", "Académica Coimbra"],
            [50, "Shared Name", "Shared", "Name", "2000-01-01", "Wolverhampton Wanderers"],
            [51, "Shared Name", "Shared", "Name", "2001-01-01", "Other Club"],
            [52, "Unique Player", "Unique", "Player", "2002-03-04", "Other Club"],
        ], columns=["player_id", "name", "first_name", "last_name", "date_of_birth",
                    "current_club_name"]).set_index("player_id")
        self.profiles.date_of_birth = pd.to_datetime(self.profiles.date_of_birth)

    def write_zip(self, name, tables):
        with zipfile.ZipFile(self.data / (name + ".csv.zip"), "w") as archive:
            for table, frame in tables.items():
                archive.writestr(table + ".csv", frame.to_csv(index=False))

    def test_transfer_with_missing_birthday_matches_former_club(self):
        _, roster = load_roster(self.data, self.profiles, {}, {"uniqueplayer": 52})
        records = {p["id"]: p for p in roster}
        self.assertEqual(records[10660]["tm"], 735570)
        self.assertEqual(records[10660]["birth"], "2001-02-12")
        self.assertIsNone(records[2]["tm"], "Ambiguous club history must remain unresolved")
        self.assertIsNone(records[3]["tm"], "A conflicting birth date must prevent a name-only match")
        self.assertEqual(records[4]["tm"], 52)


class ForecastTimingTests(unittest.TestCase):
    def test_training_outcomes_never_pass_forecast_origin(self):
        frame = pd.DataFrame({"endpoint": range(2010, 2027)})
        for horizon in range(1, 6):
            train, test = rolling_origin_split(frame, 2026, horizon)
            self.assertLessEqual(train.endpoint.max(), 2026 - horizon)
            self.assertEqual(test.endpoint.tolist(), [2026])
            self.assertEqual(len(train) + horizon, len(frame))

    def test_direct_euro_model_accepts_missing_performance_inputs(self):
        sample = pd.DataFrame({
            "log_value": np.log1p(np.linspace(500_000, 10_000_000, 80)),
            "minutes": np.full(80, np.nan), "target": np.full(80, -0.2),
        })
        query = sample.iloc[:3].drop(columns="target")
        result = fit_predict(sample, query, ["log_value", "minutes"], "euros")
        prices = np.expm1(query.log_value + result)
        self.assertTrue(np.isfinite(prices).all())
        self.assertTrue((prices >= 0).all())


class PublishedDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "dist" / "players.json").read_text(encoding="utf-8"))

    def test_joao_gomes_has_the_correct_identity_and_five_forecasts(self):
        player = next(p for p in self.data["players"] if p["id"] == 10660)
        self.assertTrue(player["source"].endswith("/735570"))
        self.assertEqual(player["birth"], "2001-02-12")
        self.assertEqual(len(player["forecast"]), 5)
        self.assertIsNotNone(player["metrics"]["ga90"])

    def test_dates_ranges_positions_and_roster_ids(self):
        players = self.data["players"]
        self.assertEqual(len(players), len({p["id"] for p in players}))
        self.assertEqual({p["league"] for p in players}, set(LEAGUES))
        self.assertEqual({p["pos"] for p in players if p["forecast"]}, set(METRICS))
        year = int(self.data["asOf"][:4])
        for player in players:
            with self.subTest(player=player["name"]):
                self.assertIn(len(player["forecast"]), (0, 5))
                history_dates = [d for d, _ in player["history"]]
                self.assertEqual(history_dates, sorted(history_dates))
                self.assertTrue(all(d <= self.data["asOf"] for d in history_dates))
                if player["forecast"]:
                    self.assertTrue(player["history"])
                    self.assertEqual([d for d, *_ in player["forecast"]],
                                     [f"{year+h}-06-30" for h in range(1, 6)])
                for _, value, low, high in player["forecast"]:
                    self.assertTrue(np.isfinite([value, low, high]).all())
                    self.assertLessEqual(0, low)
                    self.assertLessEqual(low, value)
                    self.assertLessEqual(value, high)

    def test_final_evaluation_is_separate_from_model_selection(self):
        for report in self.data["reports"]:
            self.assertLess(max(report["selectionYears"]), report["testYear"])
            self.assertGreater(report["test"], 0)
            self.assertTrue(0 <= report["intervalCoverage"] <= 1)

    def test_five_year_model_beats_age_baseline_on_recorded_backtest(self):
        report = next(r for r in self.data["reports"] if r["year"] == 5)
        self.assertLess(report["mae"][report["chosen"]], report["mae"]["Position age curve"])


if __name__ == "__main__":
    unittest.main()
