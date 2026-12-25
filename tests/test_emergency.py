"""Checks for gates closing, paths blocked and fires during the walk."""
from itertools import combinations
from math import dist
import unittest

from fastapi import HTTPException

from backend.crowd_walk import GAP, HZ
from backend.emergency import GATE_IDS, GATES, run_emergency, summary
from backend.emergency_crowd import play_scenario
from backend.gate_plan import make_students
from backend.scenarios import check, load_scenarios, play
from backend.smart_crowd import compare

METHODS = (("basic", "nearest"), ("smart", "ai"))


def first_routes(size, name):
    old = compare(size)[name]
    return [old["routes"][s["route"]]["points"] for s in old["students"]]


def run(events, size=25, name="basic", policy="nearest"):
    return run_emergency(make_students(size, 10), first_routes(size, name), events, policy)


def every_run(size=50):
    for key in load_scenarios():
        for name, _ in METHODS:
            yield key, name, play(size, key)[name]


class NormalDayTests(unittest.TestCase):
    def test_without_problems_it_is_exactly_milestone_4(self):
        for size in (25, 50):
            for name, policy in METHODS:
                old = compare(size)[name]
                new = run([], size, name, policy)
                self.assertEqual(new["ticks"], old["ticks"])
                for a, b in zip(new["students"], old["students"], strict=True):
                    self.assertEqual((a["id"], a["start"], a["end"]),
                                     (b["id"], b["start"], b["start"] + len(b["steps"]) - 1))


class SafetyTests(unittest.TestCase):
    def test_nobody_uses_a_gate_after_it_closes(self):
        for name in ("basic", "smart"):
            result = play(50, "3-main-gate-closed")[name]
            for s in result["students"]:
                if s["gate"] == GATE_IDS.index("north"):
                    self.assertLessEqual(s["end"], 12 * HZ)
            self.assertEqual(result["summary"]["evacuated"], 50)

    def test_nobody_walks_into_a_fire(self):
        fire = load_scenarios()["2-building-fire"]["events"][0]
        center, radius = fire["fires"][0]["center"], fire["fires"][0]["radius"]
        for name in ("basic", "smart"):
            for s in play(50, "2-building-fire")[name]["students"]:
                later = s["positions"][max(0, fire["time"] * HZ - s["start"]):]
                inside = [dist(p, center) < radius - 1e-6 for p in later]
                # Someone already in the fire may walk out. Nobody may walk in.
                self.assertFalse(any(b and not a for a, b in zip(inside, inside[1:])))

    def test_nobody_passes_a_blocked_path(self):
        event = load_scenarios()["4-blocked-paths"]["events"][0]
        for name in ("basic", "smart"):
            for s in play(50, "4-blocked-paths")[name]["students"]:
                later = s["positions"][max(0, event["time"] * HZ - s["start"]):]
                for a, b in event["block_paths"]:
                    axis = 0 if a[1] == b[1] else 1
                    line, middle = a[1 - axis], (a[axis] + b[axis]) / 2
                    for p, q in zip(later, later[1:]):
                        if abs(p[1 - axis] - line) < 1e-6 and abs(q[1 - axis] - line) < 1e-6:
                            self.assertFalse((p[axis] - middle) * (q[axis] - middle) < -1e-9)


class MovementTests(unittest.TestCase):
    def test_nobody_jumps_when_the_route_changes(self):
        for _, _, result in every_run():
            for s in result["students"]:
                for a, b in zip(s["positions"], s["positions"][1:]):
                    self.assertLessEqual(dist(a, b), s["speed"] / HZ + 1e-6)

    def test_students_walking_the_same_way_keep_their_gap(self):
        for _, _, result in every_run():
            moving = [s for s in result["students"] if s["start"] is not None]
            for a, b in combinations(moving, 2):
                first = max(a["start"], b["start"])
                last = min(s["start"] + len(s["positions"]) for s in (a, b)) - 1
                for tick in range(first, last):
                    (p, p2), (q, q2) = [s["positions"][tick - s["start"]:][:2] for s in (a, b)]
                    u, v = [(d[0] - c[0], d[1] - c[1]) for c, d in ((p, p2), (q, q2))]
                    # Both must stay on one straight line. While the student in front turns
                    # a corner, a straight ruler would be shorter than the path itself.
                    side = max(abs((c[0] - p[0]) * u[1] - (c[1] - p[1]) * u[0]) for c in (q, q2))
                    if u[0]*v[0] + u[1]*v[1] > 1e-9 and side < 1e-6 and dist(p2, q2) < GAP - 1e-6:
                        self.fail(f"{a['id']} and {b['id']} are too close at tick {tick}.")


class StrandedTests(unittest.TestCase):
    def test_everyone_is_counted_once(self):
        for _, _, result in every_run():
            s = result["summary"]
            self.assertEqual(s["evacuated"] + s["stranded"] + s["unfinished"], 50)
            self.assertEqual(sum(s["gates"]), s["evacuated"])
            for person in result["students"]:
                self.assertEqual(person["state"] == "evacuated", person["end"] is not None)
                if person["end"] is not None:
                    self.assertEqual(person["positions"][-1], GATES[person["gate"]])

    def test_no_open_gate_strands_everyone_left(self):
        for name, policy in METHODS:
            result = run([{"time": 10, "name": "All gates close", "close_gates": GATE_IDS}],
                         name=name, policy=policy)
            s = summary(result)
            self.assertGreater(s["stranded"], 0)
            self.assertEqual(s["evacuated"] + s["stranded"], 25)
            self.assertTrue(all(p["end"] <= 50 for p in result["students"] if p["end"]))

    def test_stranded_students_leave_when_a_gate_opens_again(self):
        for name, policy in METHODS:
            result = run([{"time": 10, "name": "All close", "close_gates": GATE_IDS},
                          {"time": 20, "name": "Gate E opens", "open_gates": ["east"]}],
                         name=name, policy=policy)
            self.assertEqual(summary(result)["evacuated"], 25)
            late = [p for p in result["students"] if p["stranded"]]
            self.assertTrue(late)
            for p in late:
                self.assertEqual(p["stranded"], [[50, 100]])
                self.assertEqual(p["gate"], GATE_IDS.index("east"))

    def test_blocked_door_strands_students_inside(self):
        event = {"time": 0, "name": "Door blocked", "block_paths": [[[820, 434], [922, 434]]]}
        result = run([event])
        stranded = [p for p in result["students"] if p["state"] == "stranded"]
        self.assertEqual({p["building"] for p in stranded}, {7})
        self.assertEqual(result["log"][0]["needed"] - result["log"][0]["found"], len(stranded))


class EventTests(unittest.TestCase):
    def test_two_problems_at_the_same_moment(self):
        both = [{"time": 8, "name": "A", "close_gates": ["north"]},
                {"time": 8, "name": "B", "close_gates": ["west"]}]
        result = run(both)
        self.assertEqual(len(result["log"]), 2)
        self.assertEqual(summary(result)["evacuated"], 25)
        for s in result["students"]:
            if s["end"] > 40:
                self.assertIn(s["gate"], (2, 3))

    def test_same_result_every_time(self):
        events = load_scenarios()["3-main-gate-closed"]["events"]
        self.assertEqual(run(events, name="smart", policy="ai"),
                         run(events, name="smart", policy="ai"))

    def test_mistakes_in_a_scenario_are_explained(self):
        good = {"id": "x", "name": "X", "description": "", "events": []}
        self.assertEqual(check(good), good)
        for event, words in (
                ({"time": 5, "close_gates": ["north"]}, "needs a name"),
                ({"name": "A", "time": -1, "close_gates": ["north"]}, "needs a time"),
                ({"name": "A", "time": 5}, "does not do anything"),
                ({"name": "A", "time": 5, "close_gates": ["nroth"]}, "no gate called"),
                ({"name": "A", "time": 5, "closed": ["north"]}, "unknown"),
                ({"name": "A", "time": 5, "block_paths": [[[0, 0], [1, 1]]]}, "no path"),
                ({"name": "A", "time": 5, "fires": [{"center": [1, 1], "radius": 0}]}, "radius")):
            with self.assertRaisesRegex(ValueError, words):
                check({**good, "events": [event]})

    def test_page_data(self):
        self.assertEqual(len(load_scenarios()), 5)
        self.assertEqual(len(play_scenario(25, "1-normal")["smart"]["students"]), 25)
        for size, key, code in ((26, "1-normal", 400), (25, "missing", 404)):
            with self.assertRaises(HTTPException) as caught:
                play_scenario(size, key)
            self.assertEqual(caught.exception.status_code, code)


if __name__ == "__main__":
    unittest.main()
