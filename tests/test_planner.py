"""Checks for choosing the nearest open and reachable gate."""
import unittest

import networkx as nx

from backend.crowd_walk import routes as crowd_routes
from backend.planner import plan_route
from backend.umt_map import build_graph, load_campus


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.campus = load_campus()
        self.graph = build_graph(self.campus)
        self.gates = self.campus["gates"]
        self.doors = {b["id"]: b["door"] for b in self.campus["buildings"]}

    def plan(self, building, **changes):
        return plan_route(self.graph, self.doors[building], self.gates, **changes)

    def test_all_open_matches_the_milestone_3_crowd(self):
        for building, old in zip(self.campus["buildings"], crowd_routes):
            with self.subTest(building=building["id"]):
                new = self.plan(building["id"])
                self.assertEqual(new["gate"], self.gates[old["gate"]]["id"])
                self.assertEqual(new["distance"], old["distance"])
                self.assertEqual(new["points"], old["points"])

    def test_main_block_changes_gate_when_north_closes(self):
        before = self.plan("main")
        after = self.plan("main", closed_gates=["north"])
        self.assertEqual((before["gate"], before["distance"]), ("north", 536))
        self.assertEqual((after["gate"], after["distance"]), ("east", 596))
        self.assertEqual(after["points"][-1], (1120, 628))

    def test_all_gates_closed_gives_no_route(self):
        plan = self.plan("main", closed_gates=[g["id"] for g in self.gates])
        self.assertEqual(plan["status"], "no_route")
        self.assertIsNone(plan["gate"])
        self.assertEqual(plan["points"], [])
        self.assertEqual([c["result"] for c in plan["considered"]], ["closed"] * 4)

    def test_unreachable_gate_is_skipped(self):
        # Gate N is open, but the only path to it is blocked.
        plan = self.plan("main", blocked_paths=[((820, 45), (820, 0))])
        self.assertEqual((plan["gate"], plan["distance"]), ("east", 596))
        results = {c["gate"]: c["result"] for c in plan["considered"]}
        self.assertEqual(results["north"], "unreachable")

    def test_blocked_door_strands_only_that_building(self):
        blocked = [((922, 434), (820, 434))]
        self.assertEqual(self.plan("main", blocked_paths=blocked)["status"], "no_route")
        self.assertEqual(self.plan("library", blocked_paths=blocked)["gate"], "southgate")

    def test_route_goes_around_a_blocked_path(self):
        block = ((820, 434), (820, 235))
        plan = self.plan("main", blocked_paths=[block])
        steps = {frozenset(step) for step in zip(plan["points"], plan["points"][1:])}
        self.assertEqual(plan["status"], "ok")
        self.assertNotIn(frozenset(block), steps)

    def test_planning_never_changes_the_map(self):
        before = nx.to_dict_of_dicts(self.graph)
        self.plan("main", closed_gates=["north"], blocked_paths=[((820, 45), (820, 0))])
        self.assertEqual(nx.to_dict_of_dicts(self.graph), before)
        self.assertEqual(self.plan("main")["gate"], "north")

    def test_tie_goes_to_the_earlier_gate(self):
        graph = nx.Graph()
        graph.add_edge((0, 0), (5, 0), length=5)
        graph.add_edge((0, 0), (-5, 0), length=5)
        a = {"id": "a", "name": "Gate A", "point": [5, 0]}
        b = {"id": "b", "name": "Gate B", "point": [-5, 0]}
        self.assertEqual(plan_route(graph, (0, 0), [a, b])["gate"], "a")
        self.assertEqual(plan_route(graph, (0, 0), [b, a])["gate"], "b")

    def test_spelling_mistakes_are_reported(self):
        with self.assertRaises(ValueError):
            self.plan("main", closed_gates=["nroth"])
        with self.assertRaises(ValueError):
            self.plan("main", blocked_paths=[((0, 0), (1, 1))])


if __name__ == "__main__":
    unittest.main()
