"""Compare nearest-gate walking with the AI gate plan. Run python -m backend.smart_crowd.

Both runs use the same students, speeds, starting buildings and movement rules as
the Milestone 3 crowd. Only the choice of gate is different.
"""
from functools import lru_cache
from math import dist

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .crowd_walk import GAP, HZ, SIZES, campus, graph, routes as nearest_routes, shared_length
from .explain import explain_plan
from .gate_plan import (CAPACITY, SLOT, compatible, find_options, make_students,
                        plan_gates, shared_start)
from .student import Student
from .umt_map import ROOT

app = FastAPI(title="EvacuAI gate plan")


def split_length(a, b):
    """For two routes from one door to different gates, how long is the shared start?"""
    if a["building"] != b["building"] or a["gate"] == b["gate"]:
        return None
    points = a["points"][:shared_start(a, b)]
    return sum(dist(p, q) for p, q in zip(points, points[1:]))


class Walker:
    def __init__(self, person, route_index, route):
        self.source = route_index
        self.route = route
        self.agent = Student(person["id"], route["points"], person["speed"])
        self.record = {"id": person["id"], "route": route_index, "speed": person["speed"],
                       "start": None, "steps": [0]}

    @property
    def remaining(self):
        return self.route["distance"] - self.agent.walked


def run_crowd(students, routes, chosen, opens=None):
    """Move everyone. chosen[i] is the index of the route that student i follows.

    These are the crowd_walk.py rules, plus one more. Students from the same door
    who walk to different gates also keep their gap until their routes split.
    opens can hold {gate index: seconds} for a gate that opens late.
    """
    opens = opens or {}
    used = sorted(set(chosen))
    for a in used:
        for b in used:
            if a < b and not compatible(routes[a], routes[b]):
                raise ValueError(f"{routes[a]['name']} and {routes[b]['name']} would cross.")
    merge = [[shared_length(a, b) for b in routes] for a in routes]
    split = [[split_length(a, b) for b in routes] for a in routes]

    def merge_limit(walker, ahead):
        required = 0
        for first in ahead:
            junction = merge[first.source][walker.source]
            if junction is not None:
                required = max(required, min(junction, first.remaining) + GAP)
        return required

    def split_room(walker, walked, others):
        """Room behind students in front who have not yet cleared the split."""
        room = float("inf")
        for other, position in others:
            shared = split[other.source][walker.source]
            if other is walker or shared is None:
                continue
            if position >= walked and position < shared + GAP:
                room = min(room, max(0, position - GAP - walked))
        return room

    walkers = [Walker(s, r, routes[r]) for s, r in zip(students, chosen)]
    active = []
    tick = finished = 0
    while finished < len(walkers):
        for walker in walkers:
            if walker.record["start"] is not None:
                continue
            if any(merge[o.source][walker.source] is not None and
                   o.remaining < merge[o.source][walker.source] + GAP and
                   walker.remaining < merge[o.source][walker.source] + GAP
                   for o in active if o.source != walker.source):
                continue
            # The door must be clear of students who are walking to another gate.
            if any(split[o.source][walker.source] is not None and o.agent.walked < GAP
                   for o in active):
                continue
            if walker.remaining >= merge_limit(walker, active):
                walker.record["start"] = tick
                active.append(walker)

        active.sort(key=lambda w: (w.remaining, w.agent.student_id))
        before = [(w, w.agent.walked) for w in active]
        ahead = []
        for walker in active:
            agent = walker.agent
            room = max(0, walker.remaining - merge_limit(walker, ahead))
            room = min(room, split_room(walker, agent.walked, before))
            if tick < opens.get(walker.route["gate"], 0) * HZ:
                room = min(room, max(0, walker.remaining - GAP))  # Queue at the gate.
            agent.advance(min(room, agent.speed / HZ) / agent.speed)
            walker.record["steps"].append(round(agent.walked, 6))
            ahead.append(walker)
            finished += agent.arrived
        active = [w for w in active if not w.agent.arrived]
        tick += 1
        if tick > 300 * HZ:
            raise RuntimeError("A queue has stopped making progress.")
    return {"size": len(walkers), "hz": HZ, "gap": GAP, "ticks": tick, "routes": routes,
            "students": [w.record for w in walkers]}


def summary(run):
    """Numbers for comparing two runs."""
    arrivals = [(s["start"] + len(s["steps"]) - 1) / HZ for s in run["students"]]
    held = sum(s["start"] + sum(a == b for a, b in zip(s["steps"], s["steps"][1:]))
               for s in run["students"]) / HZ
    gates = [0] * len(campus["gates"])
    for s in run["students"]:
        gates[run["routes"][s["route"]]["gate"]] += 1
    return {"last_arrival": max(arrivals), "average_arrival": sum(arrivals) / len(arrivals),
            "average_wait": held / len(arrivals),
            "average_walk": sum(s["steps"][-1] for s in run["students"]) / len(arrivals),
            "gates": gates}


@lru_cache(maxsize=len(SIZES))
def compare(size):
    if size not in SIZES:
        raise ValueError("Choose 25, 50 or 100 students.")
    students = make_students(size, len(campus["buildings"]))
    basic_routes = [{**r, "building": b} for b, r in enumerate(nearest_routes)]
    basic = run_crowd(students, basic_routes, [s["building"] for s in students])

    options = find_options(graph, campus)
    limits = {g: CAPACITY for g in range(len(campus["gates"]))}
    plan = plan_gates(students, options, limits)
    if plan["status"] != "ok":
        raise RuntimeError("The gate planner found no complete plan.")
    keys = sorted({(s["building"], a["gate"]) for s, a in zip(students, plan["assignments"])})
    smart = run_crowd(students, [options[k] for k in keys],
                      [keys.index((s["building"], a["gate"]))
                       for s, a in zip(students, plan["assignments"])])
    changed = [i for i, (s, a) in enumerate(zip(students, plan["assignments"]))
               if a["gate"] != nearest_routes[s["building"]]["gate"]]
    return {"basic": {**basic, "summary": summary(basic)},
            "smart": {**smart, "summary": summary(smart)},
            "why": explain_plan(students, options, plan, limits, campus),
            "changed": [students[i]["id"] for i in changed],
            "capacity": CAPACITY, "slot": SLOT}


@app.get("/api/compare")
def comparison(size: int = 25):
    if size not in SIZES:
        raise HTTPException(400, "Choose 25, 50 or 100 students.")
    return compare(size)


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "smart", html=True, check_dir=False),
          name="smart")

if __name__ == "__main__":
    import uvicorn
    print("Open http://127.0.0.1:8016/ in Chrome. Press Ctrl+C here to stop.")
    uvicorn.run(app, host="127.0.0.1", port=8016)
