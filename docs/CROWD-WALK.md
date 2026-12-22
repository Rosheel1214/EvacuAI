# EvacuAI crowd walk

Run this classroom experiment from the project folder in Windows PowerShell.

```powershell
.\.venv\Scripts\python.exe -m backend.crowd_walk
```

Open [Crowd walk](http://127.0.0.1:8015/) in Chrome. Choose 25 and press **Start crowd**. Click a gate in the list to zoom in on its routes. **Full campus** returns to the whole map. Pause or drag the slider to inspect the counts. Choosing another group size resets the clock.

## What the numbers mean

The three counts always add up to the selected group size.

- **Inside** counts students waiting for space at a building door.
- **On paths** counts everyone outside who has yet to reach a gate. This includes people waiting in a queue.
- **Arrived** counts people who reached a gate and left the map.

The gate rows show arrivals out of everyone assigned to that gate. Switching to a gate view zooms the picture. The three counts still cover the whole campus.

## Reproduce the example

| Students | Gate W | Gate N | Gate E | Gate S | Last arrival in simulated seconds |
|---:|---:|---:|---:|---:|---:|
| 25 | 9 | 8 | 2 | 6 | 22.8 |
| 50 | 15 | 15 | 5 | 15 | 28.8 |
| 100 | 30 | 30 | 10 | 30 | 46.6 |

The simulation assigns students across ten buildings in a repeating order. Every building uses Dijkstra's shortest walking distance to one of four gates. Students have different preferred speeds. Every 0.2 simulated seconds, Python moves the closest students first. Where two lines join, the student with less distance left has priority. A tie goes to the lower student ID. Students keep 30 map units of space along shared routes. The browser replays the resulting positions. Faster playback changes how long you watch, while the simulated times stay the same.

These are deterministic results for this fictional campus and these rules. The model covers single-file movement toward gates. It omits opposing traffic, building interiors, real measurements, blocked routes and emergency conditions. It is for classroom use only.

## Run the six crowd tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_crowd_walk.py" -v
```

Use Ctrl+C in the server terminal to stop the demo. The previous previews remain available through their original commands.
