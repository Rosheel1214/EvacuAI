"""Checks that the comparison is fair and that the saved results are true."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from backend.charts import draw_all
from backend.crowd_walk import HZ
from backend.evaluate import (CROWDS, FOLDER, METHODS, differences, evaluate, first_plan,
                              load_rows, make_crowd, measure, pairs, summarise)
from backend.emergency import run_emergency


def quiet(_):
    pass


def drawing(svg):
    """Everything you can see in a picture. A hidden <metadata> label is left out."""
    root = ET.fromstring(svg)
    return [(e.tag, sorted(e.attrib.items()), e.text) for e in [root, *(
        e for child in root if not child.tag.endswith("metadata") for e in child.iter())]]


class CrowdTests(unittest.TestCase):
    def test_same_seed_gives_the_same_crowd(self):
        self.assertEqual(make_crowd(50, 7), make_crowd(50, 7))
        self.assertNotEqual(make_crowd(50, 7), make_crowd(50, 8))

    def test_students_queue_at_their_own_door(self):
        crowd = make_crowd(50, 7)
        for building in range(10):
            waits = [s["door_wait"] for s in crowd if s["building"] == building]
            for n, wait in enumerate(waits):
                self.assertAlmostEqual(wait, n * 1.2)


class MeasureTests(unittest.TestCase):
    def run_by_hand(self, **changes):
        # Two students. A waits 1 step inside and is held up for 2 steps on the path.
        a = {"id": "A", "start": 1, "end": 6, "state": "evacuated", "stranded": [],
             "legs": [{"tick": 0, "gate": 0}],
             "positions": [(0, 0), (1, 0), (1, 0), (1, 0), (2, 0), (3, 0)]}
        b = {"id": "B", "start": 0, "end": 5, "state": "evacuated", "stranded": [],
             "legs": [{"tick": 0, "gate": 0}],
             "positions": [(9, 0), (8, 0), (8, 0), (7, 0), (6, 0), (5, 0)], **changes}
        return {"students": [a, b], "log": [{"needed": 3, "found": 2}, {"needed": 1, "found": 1}]}

    def test_measurements_by_hand(self):
        m = measure(self.run_by_hand())
        self.assertEqual(m["last_out"], round(6 / HZ, 1))
        self.assertEqual(m["average_out"], round(5.5 / HZ, 2))
        self.assertEqual(m["waiting"], round((1 + 2 + 1) / HZ, 1))
        self.assertEqual(m["longest_queue"], 1)
        self.assertEqual((m["needed_route"], m["found_route"]), (4, 3))

    def test_stranded_students_are_not_counted_as_waiting_or_out(self):
        m = measure(self.run_by_hand(state="stranded", end=None, stranded=[[1, None]]))
        self.assertEqual((m["evacuated"], m["stranded"]), (1, 1))
        self.assertEqual(m["waiting"], round((1 + 2) / HZ, 1))


class FairnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = evaluate((25,), 3, tell=quiet)

    def test_every_method_runs_on_every_crowd_and_scenario(self):
        together = pairs(self.rows)
        self.assertEqual(len(self.rows), 3 * 5 * 3)
        self.assertTrue(all(set(v) == set(METHODS) for v in together.values()))
        self.assertTrue(all(r["evacuated"] + r["stranded"] == 25 for r in self.rows))

    def test_shortest_path_only_equals_nearest_gate_when_nothing_happens(self):
        for (_, scenario, _), v in pairs(self.rows).items():
            if scenario == "1-normal":
                for key in ("last_out", "waiting", "longest_queue", "stranded"):
                    self.assertEqual(v["fixed"][key], v["nearest"][key])

    def test_shortest_path_only_never_finds_a_new_route(self):
        crowd = make_crowd(25, 100)
        event = {"time": 5, "name": "Gate N closes", "close_gates": ["north"]}
        run = run_emergency(crowd, first_plan(crowd, "fixed"), [event], "fixed")
        self.assertGreater(run["log"][0]["needed"], 0)
        self.assertEqual(run["log"][0]["found"], 0)
        self.assertTrue(all(len(s["legs"]) == 1 for s in run["students"]))

    def test_wins_ties_and_losses_add_up(self):
        for g in summarise(self.rows):
            self.assertEqual(g["faster"] + g["equal"] + g["slower"], g["crowds"])


class SavedResultsTests(unittest.TestCase):
    def test_saved_file_is_complete(self):
        rows = load_rows()
        self.assertEqual(len(rows), 3 * CROWDS * 5 * 3)
        for r in rows:
            self.assertEqual(r["evacuated"] + r["stranded"], r["size"])
            self.assertLessEqual(r["found_route"], r["needed_route"])

    def test_summary_was_made_from_the_raw_data(self):
        saved = json.loads((FOLDER / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["groups"], json.loads(json.dumps(summarise(load_rows()))))

    def test_a_new_run_gives_the_saved_numbers(self):
        new = evaluate((25,), 4, tell=quiet) + evaluate((50,), 1, tell=quiet)
        self.assertEqual(differences(new, load_rows()), [])

    def test_a_changed_number_is_noticed(self):
        rows = load_rows()[:3]
        changed = [{**rows[0], "last_out": 1.0}, *rows[1:]]
        self.assertEqual(len(differences(changed, rows)), 1)

    def test_graphs_match_the_summary(self):
        saved = json.loads((FOLDER / "summary.json").read_text(encoding="utf-8"))
        with TemporaryDirectory() as folder:
            draw_all(saved, Path(folder))
            for name in ("time", "waiting", "stranded", "wins"):
                new = (Path(folder) / f"{name}.svg").read_text(encoding="utf-8")
                old = (FOLDER / f"{name}.svg").read_text(encoding="utf-8")
                self.assertEqual(drawing(new), drawing(old))


if __name__ == "__main__":
    unittest.main()
