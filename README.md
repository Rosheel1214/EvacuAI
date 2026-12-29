# EvacuAI

**A simulator that uses AI to get students off a campus faster in an emergency.**

EvacuAI is a semester project for Introduction to Artificial Intelligence at the University of Management and Technology (project A03, Multi-agent campus emergency routing simulator).

![The dashboard during a fire and a closed gate](docs/screenshots/emergencies.jpg)

> This is a classroom simulation on a fictional campus. The map, speeds and emergencies are made up. Never use it to guide people in a real emergency.

## The problem

In an emergency, most people walk to the nearest exit. One gate gets crowded while another stays almost empty. Gates can also close and paths can be blocked while people are already walking.

EvacuAI asks: **does planning with AI get everyone out faster than walking to the nearest gate?**

## The answer

Yes, when it is crowded. I ran 900 simulations on random crowds.

| Students | AI faster | Same time | AI slower |
| ---: | ---: | ---: | ---: |
| 25 | 12 | 87 | 1 |
| 50 | 72 | 22 | 6 |
| 100 | 95 | 3 | 2 |

With 100 students the AI saved 7.9 seconds on average. If students never change their route, 29 of 100 on average never get out when the main gate closes. With new routes, everyone does. The full report, with the cases where the AI loses, is in [docs/EVALUATION.md](docs/EVALUATION.md).

## Features

- **Emergencies:** gates close, paths are blocked and fires start while students are walking
- **New routes:** the AI plans again for everyone still on campus
- **Fair comparison:** the AI and the nearest-gate method always get the same students and the same emergency
- **Explanations:** pick any student to see why they were sent to their gate
- **Live chart and queues:** see who is winning at every moment
- **Honest counting:** students with no safe route are shown as stranded, never as evacuated

## AI topics

| Course topic | What it does here | Code | Tests |
| --- | --- | --- | --- |
| Informed search | A\* finds the fastest expected route | [astar.py](backend/astar.py) | [test_astar.py](tests/test_astar.py) |
| Constraint satisfaction | Shares students between gates within their limits | [gate_plan.py](backend/gate_plan.py) | [test_gate_plan.py](tests/test_gate_plan.py) |
| Probabilistic reasoning | Bayes' rule updates the chance that a gate opens late | [uncertainty.py](backend/uncertainty.py) | [test_uncertainty.py](tests/test_uncertainty.py) |
| Agents and PEAS | Describes the planner, what it knows and what it can do | [docs/AGENT.md](docs/AGENT.md) | |

## Technology

| Tool | Used for |
| --- | --- |
| Python | All planning and simulation |
| [NetworkX](https://networkx.org/documentation/stable/) | The campus as a graph, and an independent check of A\* |
| [OR-Tools CP-SAT](https://developers.google.com/optimization/cp/cp_solver) | Solving the gate limits |
| [FastAPI](https://fastapi.tiangolo.com/) and Uvicorn | Sending results to the browser |
| JavaScript and Canvas | The map, animation and chart, with no extra library |

## Install

You need Windows with Python 3.13 or 3.14, and Git. It was tested with Python 3.14 on Windows and Python 3.13 on Linux.

```powershell
git clone https://github.com/Rosheel1214/EvacuAI.git
cd EvacuAI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

There are no passwords, keys or settings to add. The dashboard does not need Node.js.

## Run

```powershell
.\.venv\Scripts\python.exe -m backend.dashboard
```

Open http://127.0.0.1:8020/ and keep the terminal open. For a demo, wait until the terminal says `Everything is ready.` Press Ctrl+C to stop.

| Tab | Try this |
| --- | --- |
| Emergencies | Choose 100 students and "Main gate closes", then press Start |
| Gate plan | Choose 100, click AI plan, then pick a student marked "moved" |
| Uncertain gate | Change the guard's report and watch the AI change its plan |
| Results | See the graphs and every number |

![Why a student was sent to their gate](docs/screenshots/gate-plan.jpg)

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

To check that your computer gets the saved results, run:

```powershell
.\.venv\Scripts\python.exe -m backend.evaluate --check
```

## Try your own input

- **A new emergency:** copy a file in [scenarios](scenarios) and change it. [docs/EMERGENCIES.md](docs/EMERGENCIES.md) shows how.
- **New crowds:** `.\.venv\Scripts\python.exe -m backend.evaluate --size 50 --crowds 3 --seed 900`
- **One student:** `.\.venv\Scripts\python.exe -m backend.explain S008 100`

Real inputs and outputs are in [docs/SAMPLES.md](docs/SAMPLES.md).

## Folders

| Folder | What is inside |
| --- | --- |
| `backend` | Planning, simulation and the web server |
| `frontend` | The pages you see in the browser |
| `data` | The campus map |
| `scenarios` | The five emergencies |
| `tests` | Automatic checks |
| `results` | Saved measurements, raw data and graphs |
| `docs` | Guides, diagrams and pictures |

## Documents

| File | What it explains |
| --- | --- |
| [FLOW.md](FLOW.md) | How the system works, step by step, with diagrams |
| [DECISIONS.md](DECISIONS.md) | What was chosen, why, and what was given up |
| [AI_USAGE.md](AI_USAGE.md) | How AI tools were used and checked |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Who did what, and how to add something |
| [REFLECTION.md](REFLECTION.md) | Challenges, limits and lessons |
| [AGENTS.md](AGENTS.md) | Rules for AI coding tools in this repository |
