"""Run this separate map preview with python -m backend.umt_preview."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .umt_map import ROOT, build_graph, load_campus, route

app = FastAPI(title="EvacuAI campus preview")
campus = load_campus()
graph = build_graph(campus)
doors = {b["id"]: b["door"] for b in campus["buildings"]}
targets = {t["id"]: t["point"] for t in campus["gates"] + campus["areas"] + campus["landmarks"]}
frontend = ROOT / "frontend"


@app.get("/api/map")
def map_data():
    return campus


@app.get("/api/path")
def path(start: str, end: str):
    if start not in doors or end not in targets:
        raise HTTPException(status_code=404, detail="Unknown starting building or destination.")
    return route(graph, doors[start], targets[end])


@app.get("/pixi.min.js")
def pixi():
    # Serve only this installed file, never the entire dependency directory.
    library = frontend / "node_modules" / "pixi.js" / "dist" / "pixi.min.js"
    if not library.is_file():
        raise HTTPException(status_code=404, detail="PixiJS is missing from frontend.")
    return FileResponse(library, media_type="text/javascript")


app.mount("/", StaticFiles(directory=frontend / "umt", html=True), name="campus")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8011)
