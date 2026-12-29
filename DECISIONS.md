# Decisions

The main choices in EvacuAI, why I made them, and what I gave up. AI tools suggested many of these options. `AI_USAGE.md` explains how that worked.

## 1. A fictional campus instead of a real map

- **Choice:** the campus looks like UMT, but its distances, gates and paths are made up.
- **Why:** real evacuation routes are a safety matter, and there was no official data. The brief also asks for simulation in safety-critical decisions.
- **Alternative:** measure the real campus or use a map service.
- **Trade-off:** the results tell us which method is better in this model, not how long a real evacuation takes.

## 2. A\* written in the project, checked against NetworkX

- **Choice:** A\* is written in `astar.py`, not called from a library.
- **Why:** it is a core course topic, so I need to be able to explain every step. The heuristic is the straight-line time, which can never be higher than the real time, so A\* still finds the best route.
- **Alternative:** call `networkx.astar_path`.
- **Trade-off:** more code to test. A test compares its cost with NetworkX's Dijkstra on 400 routes with random delays.

## 3. Gate limits as a CSP with OR-Tools

- **Choice:** each student is a variable. The values are pairs of gate and time slot. CP-SAT finds the plan.
- **Why:** "at most 5 students per gate every 6 seconds" is naturally a constraint, and CP-SAT can prove that no better plan exists.
- **Alternatives:** a greedy rule is faster but can get stuck with a poor plan. Hand-written backtracking would be too slow for 100 students.
- **Trade-off:** the first plan for 100 students takes about 9 seconds on the test computer.

## 4. The limit comes from the walking rules

- **Choice:** 5 students every 6 seconds.
- **Why:** students keep 30 units apart and the slowest walks 25 units per second, so one student passes every 1.2 seconds. No separate number had to be invented.
- **Trade-off:** slots are estimates. A student may reach the gate later than planned if the queue moves in a different order.

## 5. A tie rule for equally good plans

- **Choice:** when two plans are equally good, keep students at their nearest gate, then move the lowest student number.
- **Why:** two computers once showed an average wait of 9.0 and 9.1 seconds. Both plans were equally good, and each computer had picked a different one.
- **Trade-off:** a slightly longer formula, but the result is the same everywhere.

## 6. Bayes' rule and expected time for an uncertain gate

- **Choice:** update the chance of a late gate from the guard's report, then pick the plan with the lowest expected time.
- **Why:** it is easy to check by hand and shows why a report should not simply be believed.
- **Alternative:** a Markov decision process, which can plan many steps ahead.
- **Trade-off:** the best average is not the best worst case. When the guard is wrong, the evacuation takes 64.4 seconds, while always using the backup plan never took more than 51.6.

## 7. A new engine for emergencies

- **Choice:** `emergency.py` is separate from the Milestone 3 and 4 engines.
- **Why:** those engines give each student one fixed route. Turning around halfway needs a different model. Keeping the old ones protects results that were already checked.
- **Trade-off:** more code. With no emergency, the new engine must match the old one exactly, and a test checks this.

## 8. Fixed time steps instead of SimPy

- **Choice:** the simulation moves in steps of 0.2 seconds.
- **Why:** spacing between students has to be checked all the time, and a fixed step is simple to replay, pause and test.
- **Alternative:** SimPy, which the brief suggests. It works well when things happen at separate moments, such as a customer arriving.
- **Trade-off:** more calculations than an event-based model.

## 9. Two baselines, not one

- **Choice:** compare the AI with "shortest path only" and with "nearest gate".
- **Why:** the brief asks for shortest-path-only routing. That method never changes a route, so it leaves many students behind and is easy to beat. Nearest gate finds new routes too, which makes it a fairer opponent.
- **Trade-off:** more simulations, but a more honest result.

## 10. Random crowds in the evaluation

- **Choice:** 20 random crowds for each group size, made from seeds.
- **Why:** one crowd could favour the AI by luck.
- **Trade-off:** the full comparison takes several minutes, so the results are saved and `--check` repeats a part of them.

## 11. Record first, play later

- **Choice:** Python works out the whole run. The browser only plays the recording.
- **Why:** pausing, going back and changing speed can never change the result.
- **Trade-off:** you cannot close a gate by clicking during playback. New emergencies are written in a scenario file.

## 12. One dashboard that reuses the pages

- **Choice:** the dashboard uses the emergency page's code and adds the chart and queues.
- **Why:** two copies of the same code would slowly become different.
- **Alternative:** a framework such as React.
- **Trade-off:** plain JavaScript needs more code for some things, but there is nothing extra to install or build.

## Tools explored for this project

| Tool | Why it was used | Its limits |
| --- | --- | --- |
| NetworkX | Paths and junctions fit a graph well, and `restricted_view` hides a closed gate without changing the map | It knows nothing about crowds or time. It is written in Python, so very large maps would be slow |
| OR-Tools CP-SAT | It finds a plan and proves that no better one exists | It works with whole numbers only, so times become slots. More students and slots make it slower |
