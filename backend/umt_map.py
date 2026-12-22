"""Build a graph from the paths drawn on the teaching model."""
import json
from itertools import pairwise
from math import dist
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]


def load_campus():
    with (ROOT / "data" / "umt-campus.json").open(encoding="utf-8") as source:
        return json.load(source)


def build_graph(campus):
    """A point is a node. Two points joined by a path form a weighted edge."""
    graph = nx.Graph()
    for lane in campus["lanes"]:
        for a, b in pairwise(map(tuple, lane)):
            graph.add_edge(a, b, length=dist(a, b))

    # A building door, gate, landmark or lawn connects to an existing junction.
    for key in ("buildings", "gates", "areas", "landmarks"):
        for place in campus[key]:
            entry = tuple(place["door" if key == "buildings" else "point"])
            junction = tuple(place["join"])
            if junction not in graph:
                raise ValueError(f"Missing path junction for {place['id']}")
            graph.add_edge(entry, junction, length=dist(entry, junction))
    return graph


def route(graph, start, end):
    """Distance-only comparison for a single walker, with no queues or hazards."""
    path = nx.shortest_path(graph, tuple(start), tuple(end), weight="length",
                            method="dijkstra")
    return {"points": path, "distance": nx.path_weight(graph, path, "length")}
