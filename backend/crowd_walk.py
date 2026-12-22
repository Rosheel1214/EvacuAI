"""Classroom demonstration of single-file queues that join on a campus graph."""
from functools import lru_cache
from math import dist
from itertools import pairwise

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .student import Student
from .umt_map import ROOT, build_graph, load_campus, route

app = FastAPI(title="EvacuAI crowd walk")
campus = load_campus()
graph = build_graph(campus)
HZ = 5
GAP = 30
SIZES = (25, 50, 100)
SPEEDS = (25, 30, 35, 40)


def nearest_gate(building):
    paths = [route(graph, building["door"], g["point"]) for g in campus["gates"]]
    gate = min(range(len(paths)), key=lambda i: paths[i]["distance"])
    return {**paths[gate], "gate": gate, "name": building["name"]}


routes = [nearest_gate(b) for b in campus["buildings"]]


def shared_length(a, b):
    """How much of the walk from the first shared junction to the gate is common?"""
    if a["gate"] != b["gate"]:
        return None
    common = []
    for p, q in zip(reversed(a["points"]), reversed(b["points"])):
        if p != q:
            break
        common.append(p)
    return sum(dist(x, y) for x, y in pairwise(common))


shared = [[shared_length(a, b) for b in routes] for a in routes]


class Walker:
    def __init__(self, number):
        self.source = number % len(routes)
        self.route = routes[self.source]
        speed = SPEEDS[(number + number // len(routes)) % len(SPEEDS)]
        self.agent = Student(f"S{number+1:03d}", self.route["points"], speed)
        self.record = {"id": self.agent.student_id, "route": self.source,
                       "speed": speed, "start": None, "steps": [0]}

    @property
    def remaining(self):
        return self.route["distance"] - self.agent.walked


def limit(walker, ahead):
    # A student on the same lane keeps a gap behind the student in front.
    # At a merge, the nearer student has priority. Reserve space just before
    # the junction until that student has moved through it.
    required = 0
    for first in ahead:
        junction = shared[first.source][walker.source]
        if junction is not None:
            required = max(required, min(junction, first.remaining) + GAP)
    return required


@lru_cache(maxsize=3)
def simulate(size):
    if size not in SIZES:
        raise ValueError("Choose 25, 50 or 100 students.")
    walkers = [Walker(i) for i in range(size)]
    active = []
    tick = 0
    finished = 0
    while finished < size:
        # Students wait indoors until a place opens up at their door.
        for walker in walkers:
            if walker.record["start"] is not None:
                continue
            if any(shared[other.source][walker.source] is not None and
                   other.remaining < shared[other.source][walker.source] + GAP and
                   walker.remaining < shared[other.source][walker.source] + GAP
                   for other in active if other.source != walker.source):
                continue
            if walker.remaining >= limit(walker, active):
                walker.record["start"] = tick
                active.append(walker)

        active.sort(key=lambda w: (w.remaining, w.agent.student_id))
        ahead = []
        for walker in active:
            room = max(0, walker.remaining - limit(walker, ahead))
            agent = walker.agent
            distance = min(room, agent.speed / HZ)
            agent.advance(distance / agent.speed)
            walker.record["steps"].append(round(agent.walked, 6))
            ahead.append(walker)
            if agent.arrived:
                finished += 1
        active = [w for w in active if not w.agent.arrived]
        tick += 1
        if tick > 300 * HZ:
            raise RuntimeError("A queue has stopped making progress.")
    return {"size": size, "hz": HZ, "gap": GAP, "ticks": tick, "routes": routes,
            "students": [w.record for w in walkers]}


@app.get("/api/crowd")
def crowd(size: int = 25):
    if size not in SIZES:
        raise HTTPException(400, "Choose 25, 50 or 100 students.")
    return simulate(size)


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "crowd", html=True), name="crowd")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8015)
