"""Checks for deciding when the gate might open late."""
from itertools import combinations, pairwise
import unittest

from fastapi import HTTPException

from backend.crowd_walk import GAP, HZ
from backend.risk_crowd import decisions, runs
from backend.smart_crowd import shared_length, split_length
from backend.uncertainty import (GATE, LATE_BY, choose_plan, decide, expected_time,
                                 run_trials, simulate_plans, time_table, update_belief)

# Simple times for working out answers by hand.
TABLE = {"nearest": {"on_time": 50, "late": 90}, "usual": {"on_time": 40, "late": 80},
         "backup": {"on_time": 50, "late": 50}}


class BeliefTests(unittest.TestCase):
    def test_bayes_by_hand(self):
        # Out of 100 days, 30 are late. Guards say "late" on 27 of them,
        # and also, by mistake, on 7 of the 70 normal days. 27 / 34 = 79.4%.
        self.assertAlmostEqual(update_belief(0.3, 0.9, "late"), 27 / 34)
        self.assertAlmostEqual(update_belief(0.3, 0.9, "on_time"), 3 / 66)

    def test_no_report_changes_nothing(self):
        self.assertEqual(update_belief(0.3, 0.9, None), 0.3)

    def test_a_guessing_guard_changes_nothing(self):
        for report in ("late", "on_time"):
            self.assertAlmostEqual(update_belief(0.3, 0.5, report), 0.3)

    def test_certain_situations(self):
        self.assertEqual(update_belief(0, 0.9, "late"), 0)
        self.assertEqual(update_belief(1, 0.9, "on_time"), 1)
        self.assertEqual(update_belief(0.3, 1, "late"), 1)

    def test_bad_inputs(self):
        for prior, accuracy, report in ((-0.1, 0.9, None), (1.1, 0.9, None),
                                        (0.3, 2, "late"), (0.3, 0.9, "maybe"),
                                        (0, 1, "late")):
            with self.assertRaises(ValueError):
                update_belief(prior, accuracy, report)


class DecisionTests(unittest.TestCase):
    def test_expected_time_by_hand(self):
        self.assertAlmostEqual(expected_time(0.3, TABLE["usual"]), 0.7 * 40 + 0.3 * 80)
        self.assertEqual(expected_time(0, TABLE["usual"]), 40)
        self.assertEqual(expected_time(1, TABLE["usual"]), 80)

    def test_choice_changes_at_the_right_point(self):
        # 40 + 40p equals 50 when p is 0.25. A tie keeps the usual plan.
        self.assertEqual(choose_plan(0.24, TABLE), "usual")
        self.assertEqual(choose_plan(0.25, TABLE), "usual")
        self.assertEqual(choose_plan(0.26, TABLE), "backup")

    def test_report_changes_the_choice(self):
        self.assertEqual(decide(TABLE, 0.3, 0.9, "on_time")["choice"], "usual")
        self.assertEqual(decide(TABLE, 0.3, 0.9, "late")["choice"], "backup")

    def test_trials_repeat_and_match_the_theory(self):
        first = run_trials(TABLE, count=20000)
        self.assertEqual(first, run_trials(TABLE, count=20000))
        self.assertNotEqual(first["late_days"], run_trials(TABLE, count=20000, seed=5)["late_days"])
        self.assertAlmostEqual(first["average"]["usual"], 52, delta=0.6)
        # Right report 90%: late days 50 or 80, normal days 40 or 50.
        theory = 0.3 * (0.9 * 50 + 0.1 * 80) + 0.7 * (0.9 * 40 + 0.1 * 50)
        self.assertAlmostEqual(first["average"]["with_report"], theory, delta=0.4)
        self.assertEqual(sum(first["report_vs_usual"].values()), 20000)

    def test_trials_when_nothing_is_uncertain(self):
        never = run_trials(TABLE, prior=0, count=50)
        always = run_trials(TABLE, prior=1, count=50)
        self.assertEqual((never["late_days"], never["average"]["with_report"]), (0, 40))
        self.assertEqual((always["late_days"], always["average"]["no_report"]), (50, 50))


class LateGateTests(unittest.TestCase):
    def test_nobody_leaves_before_the_gate_opens(self):
        for both in simulate_plans(25).values():
            run = both["late"]
            for s in run["students"]:
                if run["routes"][s["route"]]["gate"] == GATE:
                    self.assertGreater((s["start"] + len(s["steps"]) - 1) / HZ, LATE_BY)

    def test_everyone_still_arrives_and_keeps_the_gap(self):
        for both in simulate_plans(25).values():
            run = both["late"]
            for s in run["students"]:
                self.assertEqual(s["steps"][-1], run["routes"][s["route"]]["distance"])
                self.assertTrue(all(a <= b for a, b in pairwise(s["steps"])))
            for a, b in combinations(run["students"], 2):
                ra, rb = run["routes"][a["route"]], run["routes"][b["route"]]
                merge, split = shared_length(ra, rb), split_length(ra, rb)
                first = max(a["start"], b["start"])
                last = min(s["start"] + len(s["steps"]) for s in (a, b))
                for tick in range(first, last):
                    x, y = [s["steps"][tick - s["start"]] for s in (a, b)]
                    if split is not None:
                        gap = abs(x-y) if min(x, y) <= split else x + y - 2*split
                        self.assertGreaterEqual(gap, GAP - 1e-6)
                    if merge is not None:
                        x, y = a["steps"][-1] - x, b["steps"][-1] - y
                        gap = abs(x-y) if min(x, y) <= merge else x + y - 2*merge
                        self.assertGreaterEqual(gap, GAP - 1e-6)

    def test_backup_plan_is_a_real_trade_off(self):
        table = time_table(25)
        self.assertLess(table["usual"]["on_time"], table["backup"]["on_time"])
        self.assertGreater(table["usual"]["late"], table["backup"]["late"])

    def test_page_data(self):
        self.assertEqual(set(runs(25)["runs"]), {"nearest", "usual", "backup"})
        self.assertEqual(set(decisions(25)["decisions"]), {"none", "on_time", "late"})
        for call in (lambda: runs(26), lambda: decisions(25, 0), lambda: decisions(25, 1)):
            with self.assertRaises(HTTPException):
                call()


if __name__ == "__main__":
    unittest.main()
