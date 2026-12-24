"""Checks for A* search with expected delays."""
from random import Random
import unittest

import networkx as nx

from backend.astar import astar, expected_delays, plan_fastest, straight_line_time
from backend.planner import plan_route
from backend.umt_map import build_graph, load_campus

GATE_N = ((820, 45), (820, 0))


class AStarTests(unittest.TestCase):
    def setUp(self):
        self.campus = load_campus()
        self.graph = build_graph(self.campus)
        self.gates = self.campus["gates"]
        self.doors = {b["id"]: b["door"] for b in self.campus["buildings"]}

    def plan(self, building, speed=30, **changes):
        return plan_fastest(self.graph, self.doors[building], self.gates, speed, **changes)

    def random_delays(self, seed):
        rng = Random(seed)
        edges = rng.sample(sorted(self.graph.edges), 20)
        return [(a, b, rng.random(), rng.uniform(0, 40)) for a, b in edges]

    def test_without_delays_it_matches_the_distance_planner(self):
        for building, door in self.doors.items():
            with self.subTest(building=building):
                old = plan_route(self.graph, door, self.gates)
                new = self.plan(building)
                self.assertEqual((new["gate"], new["distance"]), (old["gate"], old["distance"]))
                self.assertAlmostEqual(new["expected_time"], old["distance"] / 30)

    def test_same_cost_as_dijkstra_with_random_delays(self):
        # NetworkX's Dijkstra is an independent check on our own A* code.
        for seed in range(10):
            extra = expected_delays(self.graph, self.random_delays(seed))

            def seconds(a, b, edge):
                return edge["length"] / 30 + extra.get(frozenset((a, b)), 0)

            for door in self.doors.values():
                for gate in self.gates:
                    ours = astar(self.graph, door, gate["point"], 30, extra)
                    correct = nx.dijkstra_path_length(
                        self.graph, tuple(door), tuple(gate["point"]), weight=seconds)
                    self.assertAlmostEqual(ours["expected_time"], correct)
                    cost = sum(seconds(a, b, self.graph[a][b])
                               for a, b in zip(ours["points"], ours["points"][1:]))
                    self.assertAlmostEqual(cost, correct)

    def test_heuristic_never_guesses_too_high(self):
        for gate in self.gates:
            goal = tuple(gate["point"])
            real = nx.single_source_dijkstra_path_length(self.graph, goal, weight="length")
            for point, distance in real.items():
                self.assertLessEqual(straight_line_time(point, goal, 30), distance / 30 + 1e-9)

    def test_heuristic_explores_fewer_points(self):
        with_h = without_h = 0
        for door in self.doors.values():
            for gate in self.gates:
                with_h += astar(self.graph, door, gate["point"], 30)["explored"]
                without_h += astar(self.graph, door, gate["point"], 30,
                                   heuristic=lambda *_: 0)["explored"]
        self.assertLess(with_h, without_h)

    def test_likely_delay_changes_the_gate(self):
        small = self.plan("main", delays=[(*GATE_N, 0.1, 10)])
        large = self.plan("main", delays=[(*GATE_N, 0.5, 10)])
        self.assertEqual(small["gate"], "north")
        self.assertAlmostEqual(small["expected_time"], 536 / 30 + 1)
        self.assertEqual(large["gate"], "east")
        self.assertAlmostEqual(large["expected_time"], 596 / 30)
        north = next(c for c in large["considered"] if c["gate"] == "north")
        self.assertAlmostEqual(north["expected_time"], 536 / 30 + 5)

    def test_impossible_and_certain_delays(self):
        never = self.plan("main", delays=[(*GATE_N, 0, 1000)])
        always = self.plan("main", delays=[(*GATE_N, 1, 1)])
        self.assertEqual(never["gate"], "north")
        self.assertAlmostEqual(never["expected_time"], 536 / 30)
        self.assertAlmostEqual(always["expected_time"], 536 / 30 + 1)

    def test_equal_times_go_to_the_earlier_gate(self):
        # At 1 unit per second, 536 + 60 for Gate N equals 596 for Gate E.
        plan = self.plan("main", speed=1, delays=[(*GATE_N, 0.5, 120)])
        times = {c["gate"]: c["expected_time"] for c in plan["considered"]}
        self.assertEqual(times["north"], times["east"])
        self.assertEqual(plan["gate"], "north")

    def test_delay_applies_in_both_directions(self):
        a, b = GATE_N
        self.assertEqual(self.plan("main", delays=[(a, b, 0.5, 10)]),
                         self.plan("main", delays=[(b, a, 0.5, 10)]))

    def test_closed_gates_and_blocked_paths(self):
        self.assertEqual(self.plan("main", closed_gates=["north"])["gate"], "east")
        self.assertEqual(self.plan("main", blocked_paths=[GATE_N])["gate"], "east")
        nothing = self.plan("main", closed_gates=[g["id"] for g in self.gates])
        self.assertEqual((nothing["status"], nothing["points"]), ("no_route", []))

    def test_map_is_never_changed(self):
        before = nx.to_dict_of_dicts(self.graph)
        self.plan("main", delays=self.random_delays(1), blocked_paths=[GATE_N])
        self.assertEqual(nx.to_dict_of_dicts(self.graph), before)

    def test_bad_inputs(self):
        for speed in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.plan("main", speed=speed)
        for delay in ((*GATE_N, 1.1, 5), (*GATE_N, -0.1, 5), (*GATE_N, 0.5, -5),
                      ((0, 0), (1, 1), 0.5, 5)):
            with self.assertRaises(ValueError):
                self.plan("main", delays=[delay])
        with self.assertRaises(ValueError):
            self.plan("main", closed_gates=["nroth"])


if __name__ == "__main__":
    unittest.main()
