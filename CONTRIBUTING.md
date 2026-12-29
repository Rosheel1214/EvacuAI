# Contributions

## Who did what

This project was made by one student, [Rosheel1214](https://github.com/Rosheel1214). The brief asks for teams of three. The course instructor gave permission to do it individually in December 2026.

| Part | Milestone | Main files |
| --- | --- | --- |
| Setup and first graphics test | 1 | `backend/main.py`, `frontend/src` |
| Fictional campus and shortest paths | 2 | `data`, `backend/umt_map.py`, `frontend/umt` |
| Walking students, queues and crowd | 3 | `backend/student.py`, `backend/crowd_walk.py` |
| A\*, gate limits, Bayes' rule and explanations | 4 | `backend/astar.py`, `gate_plan.py`, `uncertainty.py`, `explain.py` |
| Emergencies and new routes | 5 | `backend/emergency.py`, `scenarios` |
| Dashboard | 6 | `backend/dashboard.py`, `frontend/dashboard` |
| Comparison of three methods | 7 | `backend/evaluate.py`, `results/evaluation` |
| Documents | 8 | This file and the others in the main folder |

Most of the code was written with AI tools. My own work was giving the reference pictures for the campus, running and checking every step on my laptop, reporting problems, and managing the branches, commits and pull requests. `AI_USAGE.md` gives the details.

## How the work was organised

- One branch and one pull request for each milestone after the first
- Small commits, each with one purpose
- All tests had to pass on Windows before a merge

## Adding something new

1. Make a branch: `git switch -c short-name`
2. Make the change and add a test for it.
3. Run `.\.venv\Scripts\python.exe -m unittest discover -s tests`
4. Commit only the files you meant to change, and open a pull request.

The easiest first change is a new emergency. Copy a file in `scenarios`, and see `docs/EMERGENCIES.md`. The rules in `AGENTS.md` apply to people too.
