"""Move a crowd while gates close, paths are blocked and fires start.

The Milestone 3 and 4 engines gave every student one fixed route. Here a student
can turn around and take a new route halfway. The walking rules are:

  - Students walking the same way keep 30 units apart.
  - Paths are two-way. Students walking in opposite directions can pass.
  - At a junction the closest student goes first. Others wait 30 units back.
  - Everyone hears about a problem at the moment it happens.
  - A student with no safe route is stranded, and is never counted as evacuated.

With no emergency, the results are exactly the same as in Milestone 4.
"""
from math import dist, inf

from .astar import astar
from .crowd_walk import GAP, HZ, campus, graph
from .gate_plan import CAPACITY, SPACING, plan_gates

LIMIT = 300  # Stop after this many simulated seconds.
GATES = [tuple(gate["point"]) for gate in campus["gates"]]
GATE_IDS = [gate["id"] for gate in campus["gates"]]
TINY = 1e-9


class Hazards:
    """What is closed or blocked right now."""

    def __init__(self):
        self.closed = set()   # Gate positions in the campus file
        self.blocks = {}      # {path: [(from, to)]} measured from its smaller end point

    def apply(self, event):
        for name in event.get("close_gates", []):
            self.closed.add(GATE_IDS.index(name))
        for name in event.get("open_gates", []):
            self.closed.discard(GATE_IDS.index(name))
        for a, b in event.get("block_paths", []):
            a, b = tuple(a), tuple(b)
            middle = dist(a, b) / 2
            self.blocks.setdefault(frozenset((a, b)), []).append((middle, middle))
        for fire in event.get("fires", []):
            for a, b in graph.edges:
                part = burning_part(min(a, b), max(a, b), fire["center"], fire["radius"])
                if part is not None:
                    self.blocks.setdefault(frozenset((a, b)), []).append(part)

    def can_walk_on(self, a, b, walked):
        """Can a student who is part of the way from a to b still reach b?"""
        length = dist(a, b)
        for low, high in self.blocks.get(frozenset((a, b)), []):
            start = low if a < b else length - high
            if start > walked + TINY:
                return False  # The problem is in front. Behind or here is fine.
        return True


def burning_part(a, b, center, radius):
    """Which part of the path from a to b is inside the fire circle?"""
    length = dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    along = (center[0] - a[0]) * ux + (center[1] - a[1]) * uy
    away = abs((center[0] - a[0]) * uy - (center[1] - a[1]) * ux)
    if away >= radius:
        return None
    half = (radius**2 - away**2) ** 0.5
    low, high = max(0, along - half), min(length, along + half)
    return (low, high) if low < high else None


class Walker:
    """One student. They are on the path from a to b, and nodes are still to come."""

    def __init__(self, number, person, points):
        self.number = number
        self.id = person["id"]
        self.speed = person["speed"]
        self.building = person["building"]
        self.state = "inside"
        self.start = self.end = None
        self.positions = []
        self.legs = []
        self.stranded = []  # [from tick, to tick]. The end is None if nothing changed.
        self.set_route(points[0], points[1:], 0)

    def set_route(self, a, nodes, walked, gate=None):
        """nodes are the points ahead. The first one is the end of the current path."""
        self.a, self.nodes, self.s = tuple(a), [tuple(n) for n in nodes], walked
        self.length = dist(self.a, self.nodes[0])
        self.gate = GATES.index(self.nodes[-1])

    @property
    def b(self):
        return self.nodes[0]

    @property
    def remaining(self):
        return self.length - self.s + sum(dist(p, q) for p, q in zip(self.nodes, self.nodes[1:]))

    @property
    def position(self):
        part = self.s / self.length
        return tuple(p + part * (q - p) for p, q in zip(self.a, self.b))

    def move(self, distance):
        self.s += distance
        while self.s >= self.length - TINY:
            if len(self.nodes) == 1:
                self.s = self.length
                self.state = "evacuated"
                return
            self.s = max(0, self.s - self.length)
            self.a = self.nodes.pop(0)
            self.length = dist(self.a, self.b)

    def route_is_safe(self, hazards):
        if self.gate in hazards.closed:
            return False
        if not hazards.can_walk_on(self.a, self.b, self.s):
            return False
        return all(frozenset(step) not in hazards.blocks
                   for step in zip(self.nodes, self.nodes[1:]))

    def routes(self, hazards):
        """The shortest safe route from here to every open gate, using A*."""
        found = {}
        for g, goal in enumerate(GATES):
            if g in hazards.closed:
                continue
            for a, b, walked in ((self.a, self.b, self.s),
                                 (self.b, self.a, self.length - self.s)):
                # Students inside can only come out of the door.
                if self.state == "inside" and a != self.a:
                    continue
                if not hazards.can_walk_on(a, b, walked):
                    continue
                path = astar(graph, b, goal, 1, blocked=hazards.blocks)
                if path is None:
                    continue
                distance = self.length - walked + path["distance"]
                if g not in found or distance < found[g]["distance"] - TINY:
                    found[g] = {"a": a, "nodes": path["points"], "walked": walked,
                                "distance": distance, "gate": g}
        return found

    def follow(self, route):
        self.set_route(route["a"], route["nodes"], route["walked"])

    def note_leg(self, tick):
        """Remember the route, so the page can draw it."""
        points = [self.position, *self.nodes]
        if self.legs and self.legs[-1]["tick"] == tick:
            self.legs.pop()
        self.legs.append({"tick": tick, "gate": self.gate, "points": points})


def room_ahead(walker, others, before, moved):
    """How far can this student walk before getting too close to someone?"""
    room = inf
    s, to_junction = walker.s, walker.length - walker.s

    def place(other):
        # Students going to another gate count where they were when this tick began.
        if other.gate != walker.gate and other in before:
            return *before[other], 0
        return other.a, other.b, other.s, other.length, other.nodes, moved.get(other, 0)

    for other in others:
        if other is walker:
            continue
        a, b, along, length, nodes, step = place(other)
        if a == walker.a and b == walker.b:
            # Same path, same direction. Only people in front matter.
            if (-along, other.number) < (-s, walker.number):
                room = min(room, along - s - GAP)
        elif a == walker.b and b != walker.a:
            # Just past the next junction. Once clear, only people on our path matter.
            if along >= GAP and (len(walker.nodes) < 2 or b != walker.nodes[1]):
                continue
            room = min(room, to_junction + along - GAP)
        elif b == walker.b and a != walker.a and len(walker.nodes) > 1:
            # Coming to the same junction from another path.
            ahead = walker.nodes[1]
            theirs = nodes[1] if len(nodes) > 1 else None
            if theirs == walker.a or a == ahead:
                continue  # They are walking towards us and will pass.
            # Compare distances from when this tick began, so the order is fair.
            if (length - along + step, other.number) < (to_junction, walker.number):
                room = min(room, to_junction - GAP)
    return room


def fixed_policy(walkers, hazards, first):
    """Shortest path only. A student whose route is no longer safe never gets another."""
    for w in walkers:
        if w.state == "stranded" or not w.route_is_safe(hazards):
            yield w, None


def nearest_policy(walkers, hazards, first):
    """Go to the nearest open gate. Choose again only when the route is not safe."""
    for w in walkers:
        if first or w.state == "stranded" or not w.route_is_safe(hazards):
            yield w, min(w.routes(hazards).values(), key=lambda r: (r["distance"], r["gate"]),
                         default=None)


def ai_policy(walkers, hazards, first):
    """Share everyone who is still on campus between the open gates again (CSP)."""
    people, options, waiting = [], {}, {}
    for i, w in enumerate(walkers):
        wait = 0
        if w.state == "inside":
            wait = waiting.get(w.building, 0) * SPACING
            waiting[w.building] = waiting.get(w.building, 0) + 1
        people.append({"id": w.id, "building": i, "speed": w.speed, "door_wait": wait})
        for g, route in w.routes(hazards).items():
            options[i, g] = {**route, "delay": 0}
    plan = plan_gates(people, options, {g: CAPACITY for g in range(len(GATES))}, may_cross=True)
    if plan["status"] == "not_solved":
        yield from nearest_policy(walkers, hazards, first)
        return
    for i, w in enumerate(walkers):
        chosen = plan["assignments"][i]
        yield w, None if chosen is None else options[i, chosen["gate"]]


POLICIES = {"fixed": fixed_policy, "nearest": nearest_policy, "ai": ai_policy}


def run_emergency(people, first_routes, events, policy):
    """Play one scenario. first_routes holds the points each student starts with."""
    choose = POLICIES[policy]
    walkers = [Walker(i, p, points) for i, (p, points) in enumerate(zip(people, first_routes))]
    events = sorted(events, key=lambda e: e["time"])
    hazards = Hazards()
    log = []
    for w in walkers:
        w.note_leg(0)

    tick = 0
    while True:
        # Step 1. Did something just happen? Then everyone checks their route.
        while events and round(events[0]["time"] * HZ) <= tick:
            event = events.pop(0)
            hazards.apply(event)
            here = [w for w in walkers if w.state != "evacuated"]
            stuck = {w.id for w in here if w.state == "stranded"}
            unsafe = {w.id for w in here if w.id not in stuck and not w.route_is_safe(hazards)}
            changed = found = 0
            for w, route in list(choose(here, hazards, False)):
                if route is None:
                    if w.state != "stranded":
                        w.resume = w.state
                        w.stranded.append([tick, None])
                    w.state = "stranded"
                    continue
                if w.state == "stranded":
                    w.state = w.resume
                    w.stranded[-1][1] = tick
                found += w.id in unsafe
                if w.id in unsafe or w.id in stuck or route["gate"] != w.gate:
                    changed += route["gate"] != w.gate
                    w.follow(route)
                    w.note_leg(tick)
            log.append({"time": tick / HZ, "name": event["name"], "needed": len(unsafe),
                        "found": found, "changed_gate": changed})

        walking = [w for w in walkers if w.state == "walking"]
        inside = [w for w in walkers if w.state == "inside"]
        if not walking and not inside and not events:
            break
        if tick >= LIMIT * HZ:
            break

        # Step 2. Students leave their building when the door is clear.
        for w in inside:
            if room_ahead(w, walking, {}, {}) >= 0:
                w.state, w.start = "walking", tick
                w.positions.append(w.position)
                walking.append(w)

        # Step 3. Everyone walks, starting with the student closest to a gate.
        before = {w: (w.a, w.b, w.s, w.length, list(w.nodes)) for w in walking}
        moved = {}
        for w in sorted(walking, key=lambda w: (w.remaining, w.id)):
            moved[w] = min(max(0, room_ahead(w, walking, before, moved)), w.speed / HZ)
            w.move(moved[w])
            w.positions.append(w.position)
            if w.state == "evacuated":
                w.end = tick + 1
        for w in walkers:
            if w.state == "stranded" and w.start is not None:
                w.positions.append(w.position)
        tick += 1

    return {"ticks": tick, "hz": HZ, "log": log, "students": [
        {"id": w.id, "speed": w.speed, "building": w.building, "start": w.start, "end": w.end,
         "state": w.state if w.state in ("evacuated", "stranded") else "unfinished",
         "gate": w.gate, "positions": w.positions, "legs": w.legs,
         "stranded": w.stranded} for w in walkers]}


def summary(run):
    """Numbers for comparing two runs. Stranded students are always shown separately."""
    out = [s for s in run["students"] if s["state"] == "evacuated"]
    times = [s["end"] / HZ for s in out]
    waits = [(s["start"] + sum(a == b for a, b in zip(s["positions"], s["positions"][1:]))) / HZ
             for s in out]
    gates = [0] * len(GATES)
    for s in out:
        gates[s["gate"]] += 1
    count = {state: sum(s["state"] == state for s in run["students"])
             for state in ("evacuated", "stranded", "unfinished")}
    return {**count, "gates": gates,
            "last_out": max(times, default=None),
            "average_out": sum(times) / len(times) if times else None,
            "average_wait": sum(waits) / len(waits) if waits else None,
            "needed_route": sum(e["needed"] for e in run["log"]),
            "found_route": sum(e["found"] for e in run["log"])}
