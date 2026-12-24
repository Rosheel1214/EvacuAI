"""Choose the gate with the shortest expected TIME, using A* search.

Run python -m backend.astar. The older planner.py compares distance only.
This one also counts delays that might happen on a path, such as a queue at a gate.
"""
from heapq import heappop, heappush
from math import dist, isfinite

from .umt_map import build_graph, load_campus


def expected_delays(graph, delays):
    """Turn (point a, point b, probability, seconds) into average extra seconds.

    A 50% chance of losing 10 seconds costs 0.5 x 10 = 5 seconds on average.
    """
    extra = {}
    for a, b, probability, seconds in delays:
        a, b = tuple(a), tuple(b)
        if not graph.has_edge(a, b):
            raise ValueError(f"No path on the map between {a} and {b}")
        if not 0 <= probability <= 1:
            raise ValueError("Probability must be between 0 and 1.")
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("A delay must be finite and cannot be negative.")
        key = frozenset((a, b))
        extra[key] = extra.get(key, 0) + probability * seconds
    return extra


def straight_line_time(point, goal, speed):
    """The heuristic, h. Nobody can beat a straight line with no delays,
    so this guess is never higher than the real time. That keeps A* correct."""
    return dist(point, goal) / speed


def astar(graph, start, goal, speed, extra=None, blocked=(), heuristic=straight_line_time):
    """Return the quickest expected route, or None if the goal cannot be reached.

    g = expected seconds from the start to this point
    h = the straight-line guess from this point to the goal
    A* always explores the point with the smallest f = g + h next.
    """
    start, goal = tuple(start), tuple(goal)
    extra = extra or {}
    g = {start: 0.0}
    came_from = {}
    waiting = [(heuristic(start, goal, speed), 0.0, start)]
    explored = 0

    while waiting:
        _, seconds, point = heappop(waiting)
        if seconds > g[point]:
            continue  # We already found a quicker way to this point.
        explored += 1
        if point == goal:
            points = [point]
            while point in came_from:
                point = came_from[point]
                points.append(point)
            points.reverse()
            distance = sum(dist(a, b) for a, b in zip(points, points[1:]))
            return {"points": points, "distance": distance,
                    "expected_time": seconds, "explored": explored}

        for neighbour, edge in graph[point].items():
            key = frozenset((point, neighbour))
            if key in blocked:
                continue
            total = seconds + edge["length"] / speed + extra.get(key, 0)
            if total < g.get(neighbour, float("inf")):
                g[neighbour] = total
                came_from[neighbour] = point
                f = total + heuristic(neighbour, goal, speed)
                heappush(waiting, (f, total, neighbour))
    return None


def plan_fastest(graph, start, gates, speed, delays=(), closed_gates=(), blocked_paths=()):
    """Run A* to every open gate and choose the lowest expected time."""
    if not isfinite(speed) or speed <= 0:
        raise ValueError("Speed must be positive and finite.")
    closed = set(closed_gates)
    unknown = closed - {gate["id"] for gate in gates}
    if unknown:
        raise ValueError(f"Unknown gate: {sorted(unknown)}")
    for a, b in blocked_paths:
        if not graph.has_edge(tuple(a), tuple(b)):
            raise ValueError(f"No path on the map between {a} and {b}")
    blocked = {frozenset((tuple(a), tuple(b))) for a, b in blocked_paths}
    extra = expected_delays(graph, delays)

    best = None
    considered = []
    for gate in gates:
        option = {"gate": gate["id"], "result": "closed", "distance": None,
                  "walking_time": None, "expected_delay": None, "expected_time": None}
        considered.append(option)
        if gate["id"] in closed:
            continue
        path = astar(graph, start, gate["point"], speed, extra, blocked)
        if path is None:
            option["result"] = "unreachable"
            continue
        delay = sum(extra.get(frozenset(step), 0)
                    for step in zip(path["points"], path["points"][1:]))
        option.update(result="available", distance=path["distance"],
                      walking_time=path["distance"] / speed, expected_delay=delay,
                      expected_time=path["expected_time"])
        # Only a strictly quicker route wins, so a tie goes to the earlier gate.
        if best is None or path["expected_time"] < best["expected_time"]:
            best = {"gate": gate["id"], "gate_name": gate["name"], **path}

    if best is None:
        return {"status": "no_route", "gate": None, "gate_name": None, "points": [],
                "distance": None, "expected_time": None, "considered": considered}
    return {"status": "ok", **best, "considered": considered}


def demo():
    campus = load_campus()
    graph = build_graph(campus)
    main = next(b for b in campus["buildings"] if b["id"] == "main")
    gate_n = ((820, 45), (820, 0))  # The last piece of path before Gate N.
    speed = 30

    print(f"{main['name']}, walking at {speed} units per second")
    for title, delays in (
        ("No delays", []),
        ("Gate N: 10% chance of a 10 s delay", [(*gate_n, 0.1, 10)]),
        ("Gate N: 50% chance of a 10 s delay", [(*gate_n, 0.5, 10)]),
    ):
        plan = plan_fastest(graph, main["door"], campus["gates"], speed, delays)
        print(f"\n{title}")
        print("   Gate         Walk  + Delay  = Expected time")
        for o in plan["considered"]:
            print(f"   {o['gate']:<10} {o['walking_time']:5.1f} s {o['expected_delay']:5.1f} s"
                  f" {o['expected_time']:8.1f} s")
        print(f"   Choice: {plan['gate_name']}")


if __name__ == "__main__":
    demo()
