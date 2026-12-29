# How EvacuAI works

This page follows one run from the input to the screen.

![Architecture](docs/diagrams/architecture.svg)

## The whole flow

```mermaid
flowchart TD
    A[Campus map, crowd and scenario] --> B[A* finds a route to every gate]
    B --> C[CSP gives each student a gate and a time slot]
    C --> D[Students walk in steps of 0.2 seconds]
    D --> E{Did something go wrong?}
    E -- No --> F{Is everyone out or stranded?}
    E -- Yes --> G[Find new routes from where each student is now]
    G --> H[Share the open gates again]
    H --> D
    F -- No --> D
    F -- Yes --> I[Save the recording and the measurements]
    I --> J[The browser plays the recording]
```

## Step by step

### 1. Input

| Input | Where it comes from | Checked by |
| --- | --- | --- |
| Campus | `data/umt-campus.json` | `build_graph()` stops if a door does not join a path |
| Students | `make_students()` on the dashboard, `make_crowd()` in the evaluation | Only 25, 50 or 100 students |
| Emergency | One file in `scenarios` | `check()` explains any mistake in words |
| Guard's report | The buttons on the Uncertain gate tab | `update_belief()` |

The map becomes a graph with 48 points and 57 paths. Each path has a length.

### 2. A\* finds the routes: `astar.py`

For each building and each open gate, A\* always explores the point with the smallest **f = g + h**.

- **g** is the expected time from the start to this point.
- **h** is the straight-line time from this point to the gate. It is never too high.
- A possible delay adds its average, which is chance x seconds.

Output: the route, its distance and its expected time.

### 3. The CSP shares the gates: `gate_plan.py`

- **Variable:** one for each student.
- **Values:** every gate and time slot that the student can reach.
- **Constraints:** one gate and slot for each student, at most 5 students per gate in 6 seconds, and no crossing between groups going to different gates.
- **Goal:** clear the campus in the fewest slots, then keep the total time low.

OR-Tools returns a gate for each student. If a student has no open gate, they are listed as stranded.

### 4. Bayes' rule handles uncertainty: `uncertainty.py`

This is used on the Uncertain gate tab.

1. Start with a 30% chance that Gate N opens late.
2. The guard says "late", and guards are right 90% of the time.
3. Bayes' rule gives 0.27 / (0.27 + 0.07) = 79.4%.
4. Work out the expected time of the usual plan and the backup plan.
5. Pick the lower one.

### 5. Students walk: `smart_crowd.py` and `emergency.py`

```mermaid
flowchart LR
    A[Is there an event now?] --> B[Let students leave when the door is clear]
    B --> C[Move everyone, closest to a gate first]
    C --> D[Remove students who are out]
    D --> A
```

- Students walking the same way keep 30 units apart.
- At a junction, the closest student goes first.
- After an event, every student's route is checked. **Nearest gate** changes only the routes that are not safe. **The AI plan** shares everyone again.
- A student with no safe route is stranded.

### 6. Output

| Output | Made by | Shown in |
| --- | --- | --- |
| Position of every student at every step | `run_emergency()` | Map and animation |
| Last student out, waiting, stranded, new routes | `summary()` and `measure()` | Table and graphs |
| Why this gate? | `explain_plan()` | Student panel |
| Raw data and graphs of 900 runs | `evaluate.py` and `charts.py` | Results tab and `results/evaluation` |

### 7. From Python to the browser

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as dashboard.py
    participant S as Simulation
    B->>D: GET /api/play?size=100&scenario=3-main-gate-closed
    D->>S: Run both methods, or use the saved answer
    S-->>D: Positions, routes and results
    D-->>B: JSON
    B->>B: Play, pause and draw the chart
```

Python does all the thinking. The browser never decides a route. The dashboard works out the common results in the background when it starts, so that a demo is quick.

## What happens when something goes wrong

| Problem | What the system does |
| --- | --- |
| A gate closes during the walk | Students turn around and take a new route |
| Every route is blocked | The student is shown as stranded |
| All gates close | The run ends and shows how many are left |
| A gate opens again | Stranded students get a route again |
| A mistake in a scenario file | A sentence says what to fix |
| A size other than 25, 50 or 100 | The server answers with a clear error |
