"""Checks for the illustrative campus only. Run from the root of EvacuAI."""
import unittest
from itertools import pairwise

import networkx as nx

from backend.umt_map import build_graph, load_campus, route


class CampusTests(unittest.TestCase):
    def setUp(self):
        self.data = load_campus()
        self.graph = build_graph(self.data)

    def test_landmarks(self):
        buildings, gates, areas = (self.data[k] for k in ("buildings", "gates", "areas"))
        self.assertEqual((len(buildings), len(gates), len(areas)), (10, 4, 2))
        self.assertEqual(len({i["id"] for i in buildings + gates + areas}), 16)

    def test_connected(self):
        self.assertTrue(nx.is_connected(self.graph))
        for x, y in self.graph:
            self.assertTrue(0 <= x <= self.data["width"] and 0 <= y <= self.data["height"])

    def test_no_path_crosses_a_building_interior(self):
        for (x1, y1), (x2, y2) in self.graph.edges:
            self.assertTrue((x1 == x2) != (y1 == y2))
            for block in self.data["buildings"]:
                x, y = block["x"], block["y"]
                crosses_x = max(x1, x2) > x and min(x1, x2) < x + block["w"]
                crosses_y = max(y1, y2) > y and min(y1, y2) < y + block["d"]
                self.assertFalse(crosses_x and crosses_y, block["id"])

    def test_field_opening(self):
        canopy = self.data["solarWalk"]
        field = self.data["landmarks"][0]
        self.assertEqual(field["join"], [canopy["opening"], canopy["centerY"]])
        self.assertTrue(canopy["left"] < canopy["opening"] < canopy["right"])
        self.assertGreater(field["point"][1], canopy["centerY"] + canopy["depth"] / 2)
        door = next(b["door"] for b in self.data["buildings"] if b["id"] == "sen")
        walk = route(self.graph, door, field["point"])
        self.assertEqual(walk["distance"], 217)
        self.assertEqual(walk["points"], [(432, 193), (432, 235), (550, 235), (550, 292)])

    def test_all_seventy_routes(self):
        for site in self.data["buildings"]:
            for target in self.data["gates"] + self.data["areas"] + self.data["landmarks"]:
                result = route(self.graph, site["door"], target["point"])
                path = result["points"]
                self.assertEqual(path[0], tuple(site["door"]))
                self.assertEqual(path[-1], tuple(target["point"]))
                self.assertTrue(all(self.graph.has_edge(a, b) for a, b in pairwise(path)))
                self.assertGreater(result["distance"], 0)
                expected = nx.bellman_ford_path_length(self.graph, path[0], path[-1], weight="length")
                self.assertEqual(result["distance"], expected)

    def test_walk_from_mosque_to_west_gate(self):
        # Door to road (66), west (119), north (239), west (40).
        self.assertEqual(route(self.graph, [159, 408], [0, 235])["distance"], 464)
