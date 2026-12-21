"""Deliver a repeatable graphics test to the browser. No routing decisions yet."""
from pathlib import Path
from random import Random

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="EvacuAI", version="0.1.0")
BUNDLE = Path(__file__).resolve().parents[1] / "frontend" / "dist"

# Fixed test paths on a square campus, in map units. Four paths end at two gates.
PATHS = [
    [[-4, -3], [-4, 0], [0, 0], [0, 6]],
    [[-2, -4], [0, -4], [0, 0], [6, 0]],
    [[3, -4], [4, -4], [4, 0], [6, 0]],
    [[-4, 2], [-4, 4], [0, 4], [0, 6]],
]


@app.get("/api/preview")
def preview(count: int = 100):
    if count not in (50, 100, 200):
        raise HTTPException(status_code=422, detail="Choose 50, 100 or 200 students.")
    rng = Random(21)
    agents = [
        {"path": i % len(PATHS), "offset": rng.random() * 0.77,
         "lane": rng.uniform(-0.23, 0.23), "speed": rng.uniform(0.44, 0.85)}
        for i in range(count)
    ]
    return {"name": "North Campus", "paths": PATHS, "students": agents}


# Serve only the built website, never the repository or Python environment.
if (BUNDLE / "index.html").is_file():
    app.mount("/", StaticFiles(directory=BUNDLE, html=True), name="frontend")
else:
    @app.get("/")
    def build_instructions():
        return {"next": "Run npm.cmd --prefix frontend run build and restart the server."}
