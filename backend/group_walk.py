"""Five independent walkers on a shared classroom clock. Run python -m backend.group_walk."""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .student import Student
from .umt_map import ROOT, build_graph, load_campus, route

app = FastAPI(title="EvacuAI group walk")
campus = load_campus()
graph = build_graph(campus)
buildings = {b["id"]: b for b in campus["buildings"]}
goals = {p["id"]: p for key in ("areas", "gates", "landmarks") for p in campus[key]}

# ID, starting building, destination, map units per simulated second.
GROUP = (
    ("S001", "admit", "lawn-a", 31),
    ("S002", "hsm", "north", 27),
    ("S003", "main", "east", 33),
    ("S004", "mosque", "west", 29),
    ("S005", "library", "southgate", 25),
)


def make_run():
    """Record all five walks together. Each student stops at their own goal."""
    students, tracks = [], []
    for student_id, source, target, speed in GROUP:
        building, goal = buildings[source], goals[target]
        path = route(graph, building["door"], goal["point"])
        student = Student(student_id, path["points"], speed)
        students.append(student)
        tracks.append({
            "id": student_id,
            "start": building["name"],
            "goal": goal["name"],
            "speed": speed,
            "distance": path["distance"],
            "duration": path["distance"] / speed,
            "points": path["points"],
            "positions": [student.position],
        })

    # Within each second, sample each walker once per map unit. This keeps
    # every turn in the recording, even when two turns fall in one second.
    while any(not student.arrived for student in students):
        for student, track in zip(students, tracks):
            for _ in range(student.speed):
                if student.arrived:
                    break
                student.advance(1 / student.speed)
                track["positions"].append(student.position)
    return {"students": tracks, "duration": max(t["duration"] for t in tracks)}


@app.get("/api/group")
def group():
    return make_run()


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "group", html=True), name="group")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8013)
