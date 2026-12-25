"""The whole project on one page. Run python -m backend.dashboard.

  /            Emergencies, with a live chart and the queue at every gate
  /gates/      Gate plan (Milestone 4)
  /uncertain/  Uncertain gate (Milestone 4)
  /results/    The saved comparison of all methods (Milestone 7)

The older pages still work on their own ports, so there is always a backup.
"""
from contextlib import asynccontextmanager
import socket
from threading import Lock, Thread

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from . import emergency_crowd, risk_crowd, smart_crowd
from .crowd_walk import SIZES, campus
from .scenarios import load_scenarios
from .umt_map import ROOT

FRONTEND = ROOT / "frontend"
TABS = (("/", "Emergencies"), ("/gates/", "Gate plan"), ("/uncertain/", "Uncertain gate"),
        ("/results/", "Results"))

# Only one plan is worked out at a time, so nothing is ever calculated twice.
planning = Lock()


def prepare():
    """Work out every result in advance, so the pages open quickly in a demo."""
    for size in SIZES:
        for scenario in load_scenarios():
            with planning:
                emergency_crowd.page_data(size, scenario)
        with planning:
            risk_crowd.simulate_plans(size)
        print(f"Ready for {size} students.", flush=True)
    print("Everything is ready.", flush=True)


@asynccontextmanager
async def start(app):
    Thread(target=prepare, daemon=True).start()
    yield


app = FastAPI(title="EvacuAI", lifespan=start)


def with_tabs(page, current):
    """Read a page and put the tabs where its name was."""
    html = (FRONTEND / page / "index.html").read_text(encoding="utf-8")
    name = dict(TABS)[current]
    links = "".join(
        f'<a href="{url}"{" aria-current=" + chr(34) + "page" + chr(34) if url == current else ""}>'
        f"{words}</a>" for url, words in TABS)
    if f"<span>{name}</span>" not in html:
        raise RuntimeError(f"The page {page} has no place for the tabs.")
    html = html.replace(f"<span>{name}</span>", f'<nav aria-label="Pages">{links}</nav>', 1)
    return html.replace("</head>", '  <link rel="stylesheet" href="/tabs.css">\n</head>', 1)


@app.get("/", response_class=HTMLResponse)
def home():
    return with_tabs("dashboard", "/")


@app.get("/gates/", response_class=HTMLResponse)
def gates_page():
    return with_tabs("smart", "/gates/")


@app.get("/uncertain/", response_class=HTMLResponse)
def uncertain_page():
    return with_tabs("risk", "/uncertain/")


@app.get("/results/", response_class=HTMLResponse)
def results_page():
    return with_tabs("results", "/results/")


@app.get("/api/play")
def play_scenario(size: int = 25, scenario: str = "1-normal"):
    if size not in SIZES:
        raise HTTPException(400, "Choose 25, 50 or 100 students.")
    with planning:
        data = emergency_crowd.play_scenario(size, scenario)
        first = smart_crowd.compare(size)["why"]
    return {**data, "why": [student["reason"] for student in first]}


@app.get("/api/compare")
def comparison(size: int = 25):
    with planning:
        return smart_crowd.comparison(size)


@app.get("/api/runs")
def runs(size: int = 25):
    with planning:
        return risk_crowd.runs(size)


@app.get("/api/decisions")
def decisions(size: int = 25, prior: float = risk_crowd.PRIOR):
    with planning:
        return risk_crowd.decisions(size, prior)


app.get("/api/scenarios")(emergency_crowd.scenarios)


@app.get("/api/map")
def campus_map():
    return campus


def file_route(url, path, kind):
    app.get(url)(lambda: FileResponse(FRONTEND / path, media_type=kind))


file_route("/art.js", "umt/art.js", "text/javascript")
file_route("/emergency.js", "emergency/emergency.js", "text/javascript")
file_route("/emergency.css", "emergency/emergency.css", "text/css")
app.mount("/gates", StaticFiles(directory=FRONTEND / "smart"), name="gates")
app.mount("/uncertain", StaticFiles(directory=FRONTEND / "risk"), name="uncertain")
app.mount("/results", StaticFiles(directory=FRONTEND / "results"), name="results")
app.mount("/evaluation", StaticFiles(directory=ROOT / "results" / "evaluation", check_dir=False),
          name="evaluation")
app.mount("/", StaticFiles(directory=FRONTEND / "dashboard"), name="dashboard")

def already_running(port):
    with socket.socket() as test:
        test.settimeout(1)
        return test.connect_ex(("127.0.0.1", port)) == 0


if __name__ == "__main__":
    import uvicorn
    if already_running(8020):
        raise SystemExit("Something is already running at http://127.0.0.1:8020/. If it is the"
                         " dashboard, just open that page, or press Ctrl+C in its terminal first.")
    print("Open http://127.0.0.1:8020/ in Chrome. Press Ctrl+C here to stop.")
    print("Working out the results in the background. The page already works.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8020, log_level="warning")
