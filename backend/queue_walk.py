"""A single-file line on the simulated solar walkway. Run python -m backend.queue_walk."""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .student import Student
from .umt_map import ROOT, build_graph, load_campus, route

app = FastAPI(title="EvacuAI walkway queue")
campus = load_campus()
path = route(build_graph(campus), (820, 235), (282, 235))
GAP = 30  # Distance along one fictional lane, in map units.
HZ = 10
SPEEDS = (20, 30, 40, 45, 50)
STARTS = (200, 150, 100, 50, 0)  # Initial distances along the same route.


def simulate(pause=True):
    """Update front to back. A student moves only as far as the free space allows."""
    line = []
    for i, speed in enumerate(SPEEDS):
        walker = Student(f"S{i+1:03d}", path["points"], speed)
        walker.advance(STARTS[i] / speed)
        line.append(walker)
    frames = []
    tick = 0
    while True:
        frame = []
        leader = None
        for i, walker in enumerate(line):
            before = walker.walked
            if walker.arrived:
                frame.append([before, "Arrived", 0])
                continue
            step = walker.speed / HZ
            if i == 0 and pause and 6 * HZ <= tick < 10 * HZ:
                step = 0
            if leader is not None:
                room = max(0, leader.walked - GAP - before)
                step = min(step, room)
            walker.advance(step / walker.speed)
            # Even on the tick the leader finishes, reserve their space.
            # They leave the lane before the next tick.
            leader = walker
            speed = round((walker.walked - before) * HZ, 6)
            state = "Walking"
            if speed == 0:
                state = "Stopped" if i == 0 else "Waiting"
            elif speed < walker.speed and not walker.arrived:
                state = "Following"
            frame.append([before, state, speed])
        frames.append(frame)
        if all(state == "Arrived" for _, state, _ in frame):
            break
        tick += 1
    return {"frames": frames, "duration": tick / HZ}


@app.get("/api/queue")
def experiment():
    return {
        "path": path["points"], "distance": path["distance"],
        "gap": GAP, "hz": HZ, "speeds": SPEEDS,
        "stops": simulate(True), "continuous": simulate(False),
    }


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "queue", html=True), name="queue")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8014)
