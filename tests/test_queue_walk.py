import unittest

from backend.queue_walk import experiment, GAP, HZ, SPEEDS


class QueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = experiment()

    def test_straight_path(self):
        self.assertEqual(self.data["distance"], 538)
        self.assertTrue(all(y == 235 for x, y in self.data["path"]))

    def test_no_passes_or_contact(self):
        for mode in ("stops", "continuous"):
            for frame in self.data[mode]["frames"]:
                active = [d for d, state, v in frame if state != "Arrived"]
                for first, second in zip(active, active[1:]):
                    self.assertGreaterEqual(first-second, GAP-1e-7)

    def test_speed_limits_and_motion(self):
        for mode in ("stops", "continuous"):
            frames = self.data[mode]["frames"]
            for before, after in zip(frames, frames[1:]):
                for (d, state, v), (end, _, _), limit in zip(before, after, SPEEDS):
                    self.assertTrue(0 <= v <= limit)
                    self.assertAlmostEqual(end-d, v/HZ)
                    if state == "Arrived":
                        self.assertEqual(d, self.data["distance"])
                        self.assertEqual(end, d)

    def test_stop_and_restart(self):
        frames = self.data["stops"]["frames"]
        self.assertEqual([s for d,s,v in frames[8*HZ]], ["Stopped"]+["Waiting"]*4)
        self.assertEqual([v for d,s,v in frames[8*HZ]], [0]*5)
        self.assertEqual([v for d,s,v in frames[10*HZ]], [20]*5)
        self.assertTrue(all(v > 0 for d,s,v in self.data["continuous"]["frames"][8*HZ]))

    def test_both_runs_finish(self):
        for mode, expected in (("stops",24), ("continuous",20)):
            run = self.data[mode]
            self.assertEqual(run["duration"], expected)
            self.assertEqual(len(run["frames"]), expected * HZ + 1)
            self.assertEqual(run["frames"][-1], [[538, "Arrived", 0]] * 5)
