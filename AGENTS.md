# Guide for AI coding agents

Read this before changing anything. For how the system works, read `FLOW.md`. For why it works that way, read `DECISIONS.md`.

## The project

EvacuAI compares three ways of leaving a fictional campus: shortest path only, nearest gate, and an AI plan. It is a university project. The author must be able to explain every line in a viva, so clear code matters more than clever code.

## Structure

| Path | Role |
| --- | --- |
| `data/umt-campus.json` | The only source for buildings, gates and paths |
| `backend/umt_map.py` | Loads the map, builds the graph, finds the shortest path |
| `backend/student.py` | One student walking along a route |
| `backend/crowd_walk.py` | Milestone 3 crowd. The original baseline |
| `backend/planner.py` | Nearest open gate, by distance only |
| `backend/astar.py` | A\* written for this project, with expected delays |
| `backend/gate_plan.py` | Gate limits as a CSP, solved with OR-Tools |
| `backend/uncertainty.py` | Bayes' rule and the choice between two plans |
| `backend/explain.py` | Why each student got their gate |
| `backend/smart_crowd.py` | Fair comparison without emergencies |
| `backend/emergency.py` | Movement when routes change during the walk |
| `backend/scenarios.py` | Loads and checks `scenarios/*.json` |
| `backend/evaluate.py`, `backend/charts.py` | The 900 simulations and their graphs |
| `backend/dashboard.py` | One server for everything, port 8020 |
| `frontend/dashboard` | Dashboard page. It reuses `frontend/emergency/emergency.js` |

`backend/main.py`, `student_walk.py`, `group_walk.py`, `queue_walk.py`, `umt_preview.py` and `umt_export.py` are earlier stages. Keep them working.

## Commands

```powershell
.\.venv\Scripts\python.exe -m backend.dashboard
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m backend.evaluate --check
```

Running `backend.evaluate` with no options repeats all 900 simulations and replaces the saved results. Do that only when the walking rules or planning have changed on purpose.

## Rules that must stay true

1. **Fair comparison.** All methods get the same students, speeds, emergencies and walking rules.
2. **The baseline does not change.** With no emergency, `emergency.py` must give exactly the Milestone 4 result, and the nearest-gate run must give exactly the Milestone 3 result. Tests check this.
3. **Same input, same output.** Use a seed for anything random. Two equally good plans need a tie rule, or different computers will disagree.
4. **Never hide a bad result.** Stranded students are counted separately. Report ties and losses.
5. **Distances come from the map,** never from screen pixels.
6. **The campus is fictional.** Do not present the output as real safety advice.

## Style

- Python: standard library first, small functions, plain names, a short docstring that says what and why. Lines up to 100 characters.
- JavaScript: plain modules and Canvas, no framework and no build step for the dashboard.
- Raise `ValueError` with a sentence a beginner can act on.
- Text on the page and in documents: short, simple English.

## Making a change

1. Work on a branch, never directly on `main`.
2. Write or update a test first when behaviour changes. Check that it fails when the code is wrong.
3. Run all tests.
4. If a number in the results changes, explain why before saving it.
5. Do not add a dependency without asking the author.
6. Do not commit `.venv`, `node_modules`, ZIP files, passwords or keys.
7. Do not commit, push or merge unless the author asks.
