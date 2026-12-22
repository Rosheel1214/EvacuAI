from math import dist
import unittest

from backend.group_walk import GROUP, make_run, buildings, goals


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.run = make_run()
        self.tracks = self.run["students"]

    def test_five_unique_students(self):
        self.assertEqual([t["id"] for t in self.tracks], ["S001", "S002", "S003", "S004", "S005"])
        self.assertEqual(len({t["speed"] for t in self.tracks}), 5)

    def test_every_turn_and_destination(self):
        for t, (_, source, goal, _) in zip(self.tracks, GROUP):
            with self.subTest(student=t["id"]):
                positions = t["positions"]
                self.assertEqual(positions[0], tuple(buildings[source]["door"]))
                self.assertEqual(positions[-1], tuple(goals[goal]["point"]))
                self.assertEqual(len(positions), t["distance"] + 1)
                self.assertTrue(all(p in positions for p in t["points"]))
                self.assertTrue(all(dist(a, b) == 1 for a, b in zip(positions, positions[1:])))
                self.assertAlmostEqual(t["duration"] * t["speed"], t["distance"])

    def test_admissions_walk(self):
        s = self.tracks[0]
        self.assertEqual((s["distance"], s["speed"]), (970, 31))
        self.assertEqual(s["positions"][654], (282, 468))

    def test_first_and_last_arrivals(self):
        first = min(self.tracks, key=lambda t: t["duration"])
        self.assertEqual(first["id"], "S005")
        self.assertAlmostEqual(first["duration"], 7.84)
        self.assertEqual(self.run["duration"], 970 / 31)
        self.assertEqual(sum(t["duration"] <= 21.11 for t in self.tracks), 4)

    def test_restart(self):
        self.assertEqual(self.run, make_run())
