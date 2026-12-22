"""Checks for our first moving student on the Milestone 2 campus."""
import unittest
from itertools import pairwise

from backend.student import Student
from backend.umt_map import build_graph, load_campus, route


def on_walkway(position, points):
    """The campus walkways are horizontal or vertical in the map data."""
    x, y = position
    for (x1, y1), (x2, y2) in pairwise(points):
        if min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2):
            return True
    return False


class TestFirstWalk(unittest.TestCase):
    def setUp(self):
        self.data = load_campus()
        self.graph = build_graph(self.data)
        self.path = route(self.graph, [432, 193], [550, 292])["points"]

    def test_logged_positions(self):
        student = Student("S001", self.path, 31)
        self.assertEqual(student.position, (432, 193))
        expected = [
            (432, 224), (452, 235), (483, 235), (514, 235),
            (545, 235), (550, 261), (550, 292),
        ]
        for position in expected:
            self.assertFalse(student.arrived)
            student.advance(1)
            self.assertEqual(student.position, position)
        self.assertTrue(student.arrived)
        self.assertEqual(student.walked, 217)

    def test_turns(self):
        student = Student("S001", self.path, 1)
        for duration, point in zip([42, 118, 57], self.path[1:], strict=True):
            student.advance(duration)
            self.assertEqual(student.position, point)

    def test_all_destinations(self):
        targets = self.data["gates"] + self.data["areas"] + self.data["landmarks"]
        for start in self.data["buildings"]:
            for end in targets:
                with self.subTest(start=start["id"], end=end["id"]):
                    path = route(self.graph, start["door"], end["point"])
                    student = Student("S001", path["points"], 31)
                    for _ in range(200):
                        student.advance(0.5)
                        self.assertTrue(on_walkway(student.position, path["points"]))
                        if student.arrived:
                            break
                    self.assertTrue(student.arrived)
                    self.assertEqual(student.position, tuple(end["point"]))
                    self.assertEqual(student.walked, path["distance"])

    def test_no_overshoot(self):
        student = Student("S001", self.path, 31)
        student.advance(1000)
        student.advance(1000)
        self.assertTrue(student.arrived)
        self.assertEqual(student.walked, 217)
        self.assertEqual(student.position, (550, 292))

    def test_pause_and_independence(self):
        first = Student("S001", self.path, 31)
        second = Student("S002", self.path, 2)
        first.advance(1)
        first.advance(0)
        self.assertEqual(first.position, (432, 224))
        self.assertEqual(second.position, (432, 193))

    def test_bad_inputs(self):
        for speed in (-1, 0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                Student("S001", self.path, speed)
        with self.assertRaises(ValueError):
            Student("S001", [], 31)
        with self.assertRaises(ValueError):
            Student("S001", self.path, 31).advance(-1)
