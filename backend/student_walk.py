"""Open the one-student classroom demo with python -m backend.student_walk."""

from math import dist

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .student import Student
from .umt_map import ROOT, build_graph, load_campus, route

app = FastAPI(title="EvacuAI student walk")
campus = load_campus()
graph = build_graph(campus)
doors = {b["id"]: b["door"] for b in campus["buildings"]}
goals = {g["id"]: g["point"] for category in ("landmarks", "gates", "areas")
         for g in campus[category]}


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/api/walk")
def walk(start: str = "sen", end: str = "field"):
    """Let Python walk the route once. The browser can replay it at any time."""
    if start not in doors or end not in goals:
        raise HTTPException(404, "Unknown building or destination.")
    path = route(graph, doors[start], goals[end])
    student = Student("S001", path["points"], speed=31)
    # On this classroom map each path segment is a whole number of units.
    # Keep every unit, including corners between the terminal's one-second rows.
    positions = [student.position]
    for _ in range(round(path["distance"])):
        student.advance(1 / student.speed)
        positions.append(student.position)
    if not student.arrived or any(dist(a, b) % 1 for a, b in zip(student.points, student.points[1:])):
        raise ValueError("The walk preview expects whole-unit campus paths.")
    return {
        "student_id": student.student_id,
        "speed": student.speed,
        "distance": student.walked,
        "duration": student.walked / student.speed,
        "positions": positions,
        "points": student.points,
    }


@app.get("/art.js")
def artwork():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "walk", html=True), name="walk")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8012)
