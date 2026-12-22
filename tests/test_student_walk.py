import unittest
from math import dist

from fastapi import HTTPException

from backend.student_walk import doors, goals, walk


class WalkPreviewTests(unittest.TestCase):
    def test_same_as_terminal(self):
        run = walk()
        self.assertEqual(run["student_id"], "S001")
        self.assertEqual((run["speed"], run["distance"], run["duration"]), (31, 217, 7))
        self.assertEqual(run["positions"][::31], [
            (432, 193), (432, 224), (452, 235), (483, 235),
            (514, 235), (545, 235), (550, 261), (550, 292),
        ])

    def test_corners_between_seconds(self):
        data = walk()["positions"]
        self.assertEqual(data[42], (432, 235))
        self.assertEqual(data[160], (550, 235))

    def test_all_walks(self):
        self.assertEqual(len(doors) * len(goals), 70)
        for start, door in doors.items():
            for end, goal in goals.items():
                with self.subTest(start=start, end=end):
                    run = walk(start, end)
                    frames = run["positions"]
                    self.assertEqual(frames[0], tuple(door))
                    self.assertEqual(frames[-1], tuple(goal))
                    self.assertEqual(len(frames), run["distance"] + 1)
                    self.assertTrue(all(dist(a, b) == 1 for a, b in zip(frames, frames[1:])))
                    self.assertTrue(all(p in frames for p in run["points"]))

    def test_unknown_location(self):
        for pair in (("missing", "field"), ("sen", "missing")):
            with self.assertRaises(HTTPException) as caught:
                walk(*pair)
            self.assertEqual(caught.exception.status_code, 404)
