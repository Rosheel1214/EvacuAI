"""Watch the AI decide when Gate N might open late. Run python -m backend.risk_crowd."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .crowd_walk import SIZES, campus
from .umt_map import ROOT
from .uncertainty import (ACCURACY, LATE_BY, PRIOR, REPORTS, decide, run_trials,
                          simulate_plans, time_table)

app = FastAPI(title="EvacuAI uncertain gate")


def check_size(size):
    if size not in SIZES:
        raise HTTPException(400, "Choose 25, 50 or 100 students.")


@app.get("/api/runs")
def runs(size: int = 25):
    check_size(size)
    return {"runs": simulate_plans(size), "late_by": LATE_BY}


@app.get("/api/decisions")
def decisions(size: int = 25, prior: float = PRIOR):
    """One decision for each possible report, and the average over random days."""
    check_size(size)
    if not 0 < prior < 1:
        raise HTTPException(400, "The chance must be above 0 and below 1.")
    table = time_table(size)
    return {"table": table, "accuracy": ACCURACY, "prior": prior,
            "decisions": {report or "none": decide(table, prior, ACCURACY, report)
                          for report in REPORTS},
            "trials": run_trials(table, prior)}


@app.get("/api/map")
def campus_map():
    return campus


@app.get("/art.js")
def art():
    return FileResponse(ROOT / "frontend" / "umt" / "art.js", media_type="text/javascript")


app.mount("/", StaticFiles(directory=ROOT / "frontend" / "risk", html=True, check_dir=False),
          name="risk")

if __name__ == "__main__":
    import uvicorn
    print("Open http://127.0.0.1:8017/ in Chrome. Press Ctrl+C here to stop.")
    uvicorn.run(app, host="127.0.0.1", port=8017)
