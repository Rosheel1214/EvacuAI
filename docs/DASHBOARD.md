# Dashboard

One command starts the whole project:

```powershell
.\.venv\Scripts\python.exe -m backend.dashboard
```

Open http://127.0.0.1:8020/ in Chrome. Press Ctrl+C in the terminal to stop.

The page works straight away. The terminal prints "Everything is ready." when all results have been worked out in advance. Wait for that before a demo, so that 100 students opens quickly.

## Tabs

| Tab | What it shows |
| --- | --- |
| Emergencies | Five scenarios, a live chart, the queue at every gate, and each student's story |
| Gate plan | Nearest gate against the AI plan, and why each student got their gate |
| Uncertain gate | Bayes' rule and the choice between two plans |
| Results | The comparison of all three methods, with graphs and every number |

## What the numbers mean

Every student is in exactly one group, so the five numbers always add up to the total.

| Number | Meaning |
| --- | --- |
| Inside | Has not left the building yet |
| Walking | On a path and moving |
| Waiting | On a path but held up by someone in front, or by a busy junction |
| Out | Has gone through a gate |
| Stranded | Has no safe route |

In **Gates now**, `15 waiting` is how many students heading for that gate are being held up right now. `6 / 34` means 6 are out and 34 in total are using that gate.

The chart shows how many students are out over time, for both methods. Point at it to read both numbers. Click it to move the simulation to that moment. Dotted red lines mark the emergencies.

## If something goes wrong

- **"Something is already running"**: the dashboard is open in another terminal. Use that one, or stop it with Ctrl+C.
- **An old version of the page appears**: press Ctrl+F5.
- **The dashboard does not start**: each page still runs by itself. Use `backend.emergency_crowd` (port 8018), `backend.smart_crowd` (port 8016) or `backend.risk_crowd` (port 8017).
