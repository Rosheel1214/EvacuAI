# EvacuAI · Connection and graphics check

Use this starter inside the existing EvacuAI project. It assumes the project already has a working Python environment with FastAPI, Uvicorn and HTTPX, plus a frontend with Vite, PixiJS 8 and a build script. Keep the existing package.json, package-lock.json and requirements.txt.

## Run on Windows

In the project root, run each PowerShell command separately. Stop if any fails.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and look for **Backend connected**. Keep the terminal running. Press Ctrl+C to stop it. After changes to the frontend, rebuild before restarting the server.

## How it works

1. FastAPI receives a request for 50, 100 or 200 students at `/api/preview`. It sends a repeatable set of starting positions, speeds and four fixed paths.
2. PixiJS turns the coordinates into a tilted view of a fictional campus. Each orange dot advances along its assigned path. The green gates mark exits.
3. The browser counts completed paths and measures average frames per second while drawing. Changing the student count requests fresh data. Replay reuses the same positions.

## Check your laptop

Start with 100 students. Keep the tab visible until the count reaches 100/100. Repeat with 50 and 200 students at the same browser size and record your results. If possible, repeat each size three times. Include a run with screen recording enabled before the viva.

| Students | Final count | Average FPS | Pauses or errors |
|---|---|---|---|
| 50 | | | |
| 100 | | | |
| 200 | | | |

The preview measures graphics performance. It has no hazards, capacity constraints, search algorithm or live safety guidance. Keep these measurements separate from later AI evaluation results. In AI_USAGE.md, describe how you reviewed the starter code and record the tests you actually ran.

## If you need help

- If the build script is missing, run `npm.cmd --prefix frontend pkg set "scripts.build=vite build"` and repeat the build.
- If the connection fails, open http://127.0.0.1:8000/api/preview?count=50 and check for student data. Check the terminal for errors.
- If port 8000 is busy, stop your own earlier server or use --port 8001 and change the address in the browser to match.
- If the graphics do not load, try an up-to-date Chrome or Edge browser with graphics acceleration enabled.
