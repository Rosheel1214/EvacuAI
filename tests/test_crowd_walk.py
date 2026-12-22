from itertools import combinations, pairwise
from math import dist
import unittest

from fastapi import HTTPException
from backend.crowd_walk import (GAP, HZ, SIZES, campus, crowd, graph, routes,
                                route, shared, simulate)


class CrowdTests(unittest.TestCase):
    def test_all_sizes_finish(self):
        for n in SIZES:
            data = simulate(n)
            people = data["students"]
            self.assertEqual(len(people), n)
            self.assertEqual(len({p["id"] for p in people}), n)
            self.assertEqual({p["route"] for p in people}, set(range(10)))
            self.assertEqual({routes[p["route"]]["gate"] for p in people}, set(range(4)))
            self.assertEqual(max(p["start"]+len(p["steps"])-1 for p in people), data["ticks"])
            for p in people:
                self.assertEqual(p["steps"][0], 0)
                self.assertEqual(p["steps"][-1], routes[p["route"]]["distance"])

    def test_shortest_gate(self):
        for plan, building in zip(routes, campus["buildings"]):
            goal = campus["gates"][plan["gate"]]
            self.assertEqual(plan["points"][-1], tuple(goal["point"]))
            self.assertEqual(plan["distance"], min(
                route(graph, building["door"], gate["point"])["distance"]
                for gate in campus["gates"]))
            self.assertEqual(plan["distance"], sum(dist(a,b) for a,b in pairwise(plan["points"])))

    def test_speed_and_queuing(self):
        for n in SIZES:
            slowed = 0
            for p in simulate(n)["students"]:
                for a,b in pairwise(p["steps"]):
                    self.assertLessEqual(0, b-a)
                    self.assertLessEqual(b-a, p["speed"]/HZ)
                    if b-a < p["speed"]/HZ and b < p["steps"][-1]:
                        slowed += 1
            self.assertGreater(slowed, 0)

    def test_spacing_and_order_at_merges(self):
        for n in SIZES:
            data = simulate(n)
            for a,b in combinations(data["students"], 2):
                junction = shared[a["route"]][b["route"]]
                if junction is None:
                    continue
                start = max(a["start"], b["start"])
                end = min(s["start"]+len(s["steps"]) for s in (a,b))
                previous = None
                for tick in range(start,end):
                    x,y = [s["steps"][-1]-s["steps"][tick-s["start"]] for s in (a,b)]
                    if min(x,y) <= junction:
                        self.assertGreaterEqual(abs(x-y), GAP-1e-6)
                        if previous is not None:
                            self.assertEqual(previous, x < y)
                        previous = x < y
                    else:
                        self.assertGreaterEqual(x+y-2*junction, GAP-1e-6)

    def test_reproducible(self):
        first = simulate(25)
        simulate.cache_clear()
        self.assertEqual(simulate(25), first)

    def test_reject_unsupported_counts(self):
        for n in (-1, 0, 26, 101):
            with self.assertRaises(HTTPException) as e:
                crowd(n)
            self.assertEqual(e.exception.status_code, 400)
