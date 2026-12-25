"""Watch the five emergency scenarios. Run python -m backend.emergency_crowd."""
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .crowd_walk import SIZES, campus
from .scenarios import load_scenarios, play
from .umt_map import ROOT

app = FastAPI(title="EvacuAI emergencies")


@lru_cache(maxsize=32)
def page_data(size, scenario):
    """The same recording, with positions rounded so the page loads quickly."""
    data = dict(play(size, scenario))
    for name in ("basic", "smart"):
        data[name] = {**data[name], "students": [
            {**s, "positions": [[round(v, 2) for v in p] for p in s["positions"]]}
            for s in data[name]["students"]]}
    return data


@app.get("/api/scenarios")
def scenarios():
    return [{k: s[k] for k in ("id", "name", "description")} for s in load_scenarios().values()]


@app.get("/api/play")
def play_scenario(size: int = 25, scenario: str = "1-normal"):
    if size not in SIZES:
        raise HTTPException(400, "Choose 25, 50 or 100 students.")
    if scenario not in load_scenarios():
        raise HTTPException(404, "There is no scenario with this id.")
    return page_data(size, scenario)


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "emergency", html=True,
                           check_dir=False), name="emergency")

if __name__ == "__main__":
    import uvicorn
    print("Open http://127.0.0.1:8018/ in Chrome. Press Ctrl+C here to stop.")
    uvicorn.run(app, host="127.0.0.1", port=8018)
