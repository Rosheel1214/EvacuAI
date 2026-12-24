"""Checks that every explanation is true for the finished plan."""
from collections import Counter
import unittest

from backend.explain import explain_plan
from backend.gate_plan import (CAPACITY, SLOT, find_options, first_slot, make_students,
                               plan_gates)
from backend.umt_map import build_graph, load_campus


class ExplainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.campus = load_campus()
        cls.options = find_options(build_graph(cls.campus), cls.campus)
        cls.limits = {g: CAPACITY for g in range(4)}
        cls.students = make_students(50, 10)
        cls.plan = plan_gates(cls.students, cls.options, cls.limits)
        cls.why = explain_plan(cls.students, cls.options, cls.plan, cls.limits, cls.campus)

    def test_every_student_has_one_chosen_gate(self):
        for a, w in zip(self.plan["assignments"], self.why, strict=True):
            chosen = [o for o in w["options"] if o["result"] == "chosen"]
            self.assertEqual([(o["gate"], o["slot"]) for o in chosen], [(a["gate"], a["slot"])])
            self.assertEqual(len(w["options"]), 4)

    def test_free_places_really_are_the_first_free_places(self):
        taken = Counter((a["gate"], a["slot"]) for a in self.plan["assignments"])
        checked = 0
        for s, w in zip(self.students, self.why):
            for o in w["options"]:
                if o["result"] in ("later", "farther"):
                    checked += 1
                    start = first_slot(s, self.options[s["building"], o["gate"]])
                    self.assertLess(taken[o["gate"], o["slot"]], CAPACITY)
                    self.assertTrue(all(taken[o["gate"], t] == CAPACITY
                                        for t in range(start, o["slot"])))
        self.assertGreater(checked, 0)

    def test_no_single_student_could_do_better(self):
        for s, w in zip(self.students, self.why):
            def cost(o):
                return o["slot"] * SLOT + o["distance"] / s["speed"]
            chosen = next(o for o in w["options"] if o["result"] == "chosen")
            for o in w["options"]:
                if o["result"] in ("later", "farther", "equal"):
                    self.assertGreaterEqual(cost(o), cost(chosen) - 0.11)

    def test_moved_student_is_explained(self):
        why = self.why[7]  # S008 starts at Main Block.
        self.assertTrue(why["moved"])
        self.assertIn("The nearest gate, Gate N, has no free place until", why["reason"])
        self.assertIn("Gate E is 60 units farther", why["reason"])

    def test_closed_gate_and_stranded_student(self):
        options = {k: o for k, o in self.options.items() if k[1] != 1 and k[0] != 7}
        students = self.students[:10]
        plan = plan_gates(students, options, self.limits)
        why = explain_plan(students, options, plan, self.limits, self.campus)
        self.assertEqual(why[7]["reason"], "No open gate can be reached.")
        self.assertEqual(why[0]["options"][1]["result"], "closed")


if __name__ == "__main__":
    unittest.main()
