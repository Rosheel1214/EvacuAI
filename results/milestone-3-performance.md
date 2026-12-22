# EvacuAI · Milestone 3
## Crowd movement and calculation time

**22 December 2026 · Local Windows run**

The laptop calculated the movements of 100 students in **111.37 milliseconds** (about 0.11 seconds). In the simulated campus, the last student reached a gate after **46.6 simulated seconds**. These numbers describe different clocks. The first measures how long Python worked. The second measures time passing for the virtual students.

| Students | Median calculation time | Last arrival in simulated time |
| ---: | ---: | ---: |
| 25 | 7.32 ms | 22.8 s |
| 50 | 20.39 ms | 28.8 s |
| 100 | 111.37 ms | 46.6 s |

### What changed as the crowd grew

Doubling the group from 50 to 100 students increased the median calculation time by **5.46 times**. With more students, the simulation checks more pairs of walkers to decide who can move at a shared junction. Measuring the time spent in each part of the code would show how much those checks contribute.

In the 100-student run at 12.9 simulated seconds, 2 students were inside, 86 were on paths and 12 had arrived. The 27 students waiting on paths were already included in the 86. All 100 students were accounted for.

### What the benchmark covers

The program assigns students to ten buildings and uses shortest paths to four simulated gates. It updates movement five times per simulated second. Students wait at doors and keep a gap of 30 map units on shared routes. See the [crowd walk guide](../docs/CROWD-WALK.md) for instructions and assumptions.

Each crowd size ran five times. The program cleared the saved simulation result before each run, timed the call to `simulate(size)` and reported the middle of five times. Python had already loaded the map and calculated the routes. The timings exclude startup, route preparation, sending data to the browser and drawing the animation.

The results cover these three classroom scenarios on one laptop. They do not establish browser frame rate, performance beyond 100 students or real-world evacuation times.

### Automated checks

The local test suite reported **35 tests passed in 1.084 seconds**. This covers the project tests, including crowd counts, route selection, spacing at merges and repeatability. The suite runtime is separate from the benchmark above.

### Repeat the benchmark

Open PowerShell in the project folder with the Python environment set up. Run the whole block together.

```powershell
@'
from backend.crowd_walk import simulate
from time import perf_counter
from statistics import median

for size in (25, 50, 100):
    times = []
    for trial in range(5):
        simulate.cache_clear()
        start = perf_counter()
        result = simulate(size)
        times.append((perf_counter() - start) * 1000)
    print(size, 'students -', round(median(times), 2), 'ms')
'@ | .\.venv\Scripts\python.exe -
```

The calculation times can vary between runs. Record the Python version and processor when comparing results across computers.
