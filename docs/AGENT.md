# EvacuAI agent description

This page describes the AI part of EvacuAI (Milestones 4 and 5). It is a classroom simulation on a fictional campus. It must never be used to guide a real evacuation.

## What the agent is

The agent is **one planner for the whole campus**. It decides which gate each student should use before anyone starts walking, and decides again when an emergency happens. The students are not separate AI agents. They follow their route, keep their distance and wait in queues.

It is a **utility-based agent**. It does not only ask "can everyone get out?" It compares plans and picks the one with the best expected time.

## PEAS

| Part | In EvacuAI |
| --- | --- |
| **Performance measure** | Time when the last student gets out. The average wait is reported too. |
| **Environment** | Campus paths, 10 buildings, 4 gates, 25 to 100 students, queues, a gate that might open late, and emergencies |
| **Actuators** | Give each student a gate and a route, and choose the usual plan or the backup plan |
| **Sensors** | The campus map, open and closed gates, each student's building and walking speed, the guard's report, and news of closed gates, blocked paths and fires |

## What kind of environment it is

| Property | Type | Why |
| --- | --- | --- |
| Observable | Partly | The agent cannot see whether Gate N will be late. The guard's report can be wrong. |
| Deterministic | No | Gate N is late by chance. Once that is known, the walking always repeats exactly. |
| Episodic or sequential | Sequential | One student's gate affects the queue for everyone else. |
| Static or dynamic | Dynamic | Gates can close and fires can start during the walk. Nothing changes while the agent is deciding. |
| Discrete or continuous | Discrete time | The simulation moves in steps of 0.2 seconds. |
| Number of agents | One planner | The students follow the plan and do not make their own choices. |

## How it decides

1. **Find routes with A\*.** For every building and open gate, find the route with the lowest expected time. The heuristic is the straight-line time, which is never too high.
2. **Share the gates as a constraint satisfaction problem.** Each student gets one gate and one time slot. A gate takes at most 5 students every 6 seconds. Groups going to different gates may not cross. OR-Tools finds a plan with the fewest slots.
3. **Update its belief with Bayes' rule.** The guard's report changes the chance that Gate N will open late.
4. **Pick the plan with the lowest expected time.** A likely delay leads to the backup plan.
5. **Plan again in an emergency.** Repeat steps 1 and 2 for everyone still on campus, from where they are now.
6. **Explain it.** For each student, show every gate and why it was or was not chosen.

## Where to find it

| Topic | Code | Tests |
| --- | --- | --- |
| Closed gates and blocked paths | `backend/planner.py` | `tests/test_planner.py` |
| Informed search (A\*) | `backend/astar.py` | `tests/test_astar.py` |
| Constraint satisfaction | `backend/gate_plan.py` | `tests/test_gate_plan.py` |
| Probabilistic reasoning | `backend/uncertainty.py` | `tests/test_uncertainty.py` |
| Emergencies and new routes | `backend/emergency.py` | `tests/test_emergency.py` |
| Explanations | `backend/explain.py` | `tests/test_explain.py` |
| Fair comparison with the nearest gate | `backend/smart_crowd.py` | `tests/test_smart_crowd.py` |

## Results so far

Time when the last student gets out, in simulated seconds. Both methods use the same students, speeds and walking rules.

| Students | Nearest gate | AI plan |
| ---: | ---: | ---: |
| 25 | 22.8 | 22.8 |
| 50 | 28.8 | 26.6 |
| 100 | 46.6 | 40.6 |

With 25 students the AI plan does not help, because the gates are not crowded.

With 100 students and a gate that may be late, using the guard's report gave the lowest average over 1,000 random days (44.3 s). It did not give the best worst case. When the guard is wrong it can take 64.4 s, while always using the backup plan never took more than 51.6 s.

## Limits to be honest about

- The map, speeds, 30% chance, 40 second delay and 90% guard accuracy are made-up classroom values.
- The agent knows every student's walking speed exactly. A real planner would not.
- Time slots are estimates used to share the gates. Students follow their planned gate, but queues can change who arrives first, so some arrive after their planned slot.
- Only Gate N can be late, and only by 40 seconds.
- The agent reacts to an emergency, but does not predict one. See `docs/EMERGENCIES.md` for the results and the cases where it is slower.
- The results on this page cover three group sizes on one map. They do not prove that the AI plan is always better.
