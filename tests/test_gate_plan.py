"""Checks for sharing students between gates."""
from collections import Counter
import unittest

from backend.gate_plan import (CAPACITY, SLOT, compatible, find_options, make_students,
                               plan_gates)
from backend.umt_map import build_graph, load_campus


class GatePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.campus = load_campus()
        cls.graph = build_graph(cls.campus)
        cls.options = find_options(cls.graph, cls.campus)
        cls.limits = {g: CAPACITY for g in range(4)}

    def small(self, count, capacity):
        """Tiny case worked out by hand. Everyone starts at one door at once.

        Gate 0 is 60 units away and gate 1 is 180. At 30 units per second the
        walks take 2 and 6 seconds, so they reach slot 0 and slot 1.
        """
        students = [{"id": f"S{i}", "building": 0, "speed": 30, "door_wait": 0}
                    for i in range(count)]
        options = {
            (0, 0): {"points": [(0, 0), (60, 0)], "distance": 60, "gate": 0, "delay": 0},
            (0, 1): {"points": [(0, 0), (0, 180)], "distance": 180, "gate": 1, "delay": 0},
        }
        return plan_gates(students, options, capacity)

    def test_limit_comes_from_the_movement_rules(self):
        # 30 units behind a 25 unit/s walker is 1.2 s each, so 5 in 6 s.
        self.assertEqual((SLOT, CAPACITY), (6, 5))

    def test_small_case_by_hand(self):
        # Slot 0 fits one at gate 0. Slot 1 fits one at each gate. Total 3.
        plan = self.small(3, {0: 1, 1: 1})
        self.assertEqual(plan["slots"], 2)
        self.assertEqual(sorted((a["gate"], a["slot"]) for a in plan["assignments"]),
                         [(0, 0), (0, 1), (1, 1)])

    def test_enough_room_means_everyone_uses_the_near_gate(self):
        plan = self.small(3, {0: 3, 1: 3})
        self.assertEqual([a["gate"] for a in plan["assignments"]], [0, 0, 0])

    def test_more_students_than_one_slot_wait_for_later_slots(self):
        plan = self.small(4, {0: 1, 1: 0})
        self.assertEqual(sorted(a["slot"] for a in plan["assignments"]), [0, 1, 2, 3])

    def test_zero_capacity_everywhere_strands_everyone(self):
        plan = self.small(2, {0: 0, 1: 0})
        self.assertEqual((plan["status"], plan["stranded"]), ("no_route", [0, 1]))
        self.assertEqual(plan["assignments"], [None, None])

    def test_negative_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.small(1, {0: -1, 1: 1})

    def test_campus_plan_obeys_every_constraint(self):
        students = make_students(50, 10)
        plan = plan_gates(students, self.options, self.limits)
        self.assertEqual(plan["status"], "ok")
        self.assertTrue(all(plan["assignments"]))
        slots = Counter((a["gate"], a["slot"]) for a in plan["assignments"])
        self.assertLessEqual(max(slots.values()), CAPACITY)
        for s, a in zip(students, plan["assignments"]):
            path = self.options[s["building"], a["gate"]]
            arrival = s["door_wait"] + path["distance"] / s["speed"]
            self.assertGreater((a["slot"] + 1) * SLOT, arrival)
        used = {(s["building"], a["gate"]) for s, a in zip(students, plan["assignments"])}
        self.assertTrue(all(compatible(self.options[a], self.options[b])
                            for a in used for b in used))

    def test_same_gates_whatever_order_the_solver_searches(self):
        # Two laptops once chose different plans that were equally good.
        students = make_students(50, 10)
        plans = [plan_gates(students, self.options, self.limits, seed=n) for n in (21, 1, 2)]
        gates = [[a["gate"] for a in plan["assignments"]] for plan in plans]
        self.assertEqual(gates[0], gates[1])
        self.assertEqual(gates[0], gates[2])
        self.assertTrue(all(plan["proved_best"] for plan in plans))

    def test_tie_moves_the_lower_student_number(self):
        # Two identical students, one place at each gate in slot 1 or earlier.
        plan = self.small(2, {0: 1, 1: 1})
        self.assertEqual([a["gate"] for a in plan["assignments"]], [0, 0])
        # Gate 1 is needed by one of these three, and S0 has the lowest number.
        plan = self.small(3, {0: 1, 1: 1})
        self.assertEqual([a["gate"] for a in plan["assignments"]], [1, 0, 0])

    def test_closed_gate_is_never_used(self):
        options = find_options(self.graph, self.campus, closed_gates=["north"])
        plan = plan_gates(make_students(25, 10), options, self.limits)
        self.assertEqual(plan["status"], "ok")
        self.assertNotIn(1, {a["gate"] for a in plan["assignments"]})
        with self.assertRaises(ValueError):
            find_options(self.graph, self.campus, closed_gates=["nroth"])


if __name__ == "__main__":
    unittest.main()
