"""Checks that the comparison between nearest gate and AI plan is fair."""
from itertools import combinations, pairwise
import unittest

from fastapi import HTTPException

from backend.crowd_walk import GAP, HZ, simulate
from backend.gate_plan import find_options, make_students
from backend.smart_crowd import (campus, compare, comparison, graph, run_crowd,
                                 shared_length, split_length)

SIZES = (25, 50)  # The 100-student plan takes several seconds, so it is not run here.


class SmartCrowdTests(unittest.TestCase):
    def check_spacing(self, run):
        """Nobody comes closer than the gap, before a split or after a merge."""
        for a, b in combinations(run["students"], 2):
            ra, rb = run["routes"][a["route"]], run["routes"][b["route"]]
            merge, split = shared_length(ra, rb), split_length(ra, rb)
            start = max(a["start"], b["start"])
            end = min(s["start"] + len(s["steps"]) for s in (a, b))
            for tick in range(start, end):
                x, y = [s["steps"][tick - s["start"]] for s in (a, b)]
                if split is not None:
                    gap = abs(x-y) if min(x, y) <= split else x + y - 2*split
                    self.assertGreaterEqual(gap, GAP - 1e-6)
                if merge is not None:
                    x, y = a["steps"][-1] - x, b["steps"][-1] - y
                    gap = abs(x-y) if min(x, y) <= merge else x + y - 2*merge
                    self.assertGreaterEqual(gap, GAP - 1e-6)

    def test_nearest_gate_run_is_exactly_milestone_3(self):
        for size in SIZES:
            old, new = simulate(size), compare(size)["basic"]
            self.assertEqual(new["ticks"], old["ticks"])
            self.assertEqual(new["students"], old["students"])

    def test_both_runs_have_the_same_students(self):
        for size in SIZES:
            data = compare(size)
            who = [[(s["id"], s["speed"], data[m]["routes"][s["route"]]["name"])
                    for s in data[m]["students"]] for m in ("basic", "smart")]
            self.assertEqual(who[0], who[1])

    def test_everyone_arrives_within_the_speed_limit(self):
        for size in SIZES:
            run = compare(size)["smart"]
            for s in run["students"]:
                self.assertEqual(s["steps"][-1], run["routes"][s["route"]]["distance"])
                for a, b in pairwise(s["steps"]):
                    self.assertTrue(-1e-9 <= b - a <= s["speed"] / HZ + 1e-5)

    def test_spacing_in_the_ai_run(self):
        for size in SIZES:
            self.check_spacing(compare(size)["smart"])

    def test_spacing_when_one_door_splits(self):
        # Main Block students take turns between Gate N and Gate E.
        options = find_options(graph, campus)
        students = [{**s, "building": 7} for s in make_students(12, 10)]
        run = run_crowd(students, [options[7, 1], options[7, 2]], [i % 2 for i in range(12)])
        self.assertEqual(split_length(options[7, 1], options[7, 2]), 102)
        self.check_spacing(run)

    def test_crossing_groups_are_refused(self):
        options = find_options(graph, campus)
        students = [{**s, "building": b} for s, b in zip(make_students(2, 10), (7, 2))]
        with self.assertRaises(ValueError):
            run_crowd(students, [options[7, 0], options[2, 1]], [0, 1])

    def test_unsupported_size(self):
        with self.assertRaises(HTTPException):
            comparison(26)


if __name__ == "__main__":
    unittest.main()
