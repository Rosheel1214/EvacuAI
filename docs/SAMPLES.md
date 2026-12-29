# Sample inputs and outputs

These are real outputs. Run the command to get the same text.

## Nearest open gate

Three situations for Main Block: all gates open, Gate N closed, and every gate closed.

```powershell
.\.venv\Scripts\python.exe -m backend.planner
```

```text
Main Block | All gates open
   west       1121 units
   north      536 units
   east       596 units
   southgate  1006 units
   Choice: Gate N, 536 units

Main Block | Gate N closed
   west       1121 units
   north      closed
   east       596 units
   southgate  1006 units
   Choice: Gate E, 596 units

Main Block | All gates closed
   west       closed
   north      closed
   east       closed
   southgate  closed
   Choice: no route
```

## A\* with expected delays

A likely delay at Gate N makes the longer walk to Gate E the better choice.

```powershell
.\.venv\Scripts\python.exe -m backend.astar
```

```text
Main Block, walking at 30 units per second

No delays
   Gate         Walk  + Delay  = Expected time
   west        37.4 s   0.0 s     37.4 s
   north       17.9 s   0.0 s     17.9 s
   east        19.9 s   0.0 s     19.9 s
   southgate   33.5 s   0.0 s     33.5 s
   Choice: Gate N

Gate N: 10% chance of a 10 s delay
   Gate         Walk  + Delay  = Expected time
   west        37.4 s   0.0 s     37.4 s
   north       17.9 s   1.0 s     18.9 s
   east        19.9 s   0.0 s     19.9 s
   southgate   33.5 s   0.0 s     33.5 s
   Choice: Gate N

Gate N: 50% chance of a 10 s delay
   Gate         Walk  + Delay  = Expected time
   west        37.4 s   0.0 s     37.4 s
   north       17.9 s   5.0 s     22.9 s
   east        19.9 s   0.0 s     19.9 s
   southgate   33.5 s   0.0 s     33.5 s
   Choice: Gate E
```

## Sharing the gates

100 students, with at most 5 per gate every 6 seconds.

```powershell
.\.venv\Scripts\python.exe -m backend.gate_plan
```

```text
100 students. Each gate takes at most 5 students every 6 seconds.

Gate      Nearest gate   AI plan
Gate W         30           30
Gate N         30           21
Gate E         10           19
Gate S         30           30

Buildings where the AI plan changed the gate
   Main Block      9 students  Gate N -> Gate E

Fullest slot: 5 of 5. Planned slots: 7. Best possible plan proved: True
```

## Why did this student get their gate?

Student S008 in the plan for 100 students.

```powershell
.\.venv\Scripts\python.exe -m backend.explain S008 100
```

```text
S008 starts at Main Block and walks 40 units per second.

   Gate W    1121 units   Would cross Admissions students
   Gate N     536 units   Next free place 36-42 s
   Gate E     596 units   Chosen
   Gate S    1006 units   Next free place 36-42 s

The nearest gate, Gate N, has no free place until 36-42 s. Gate E is 60 units farther but has a place at 12-18 s.
```

## An uncertain gate

The same guard's report can be right or wrong.

```powershell
.\.venv\Scripts\python.exe -m backend.uncertainty
```

```text
100 students. Working out the plans, please wait...

Last arrival        Gate N on time   Gate N 40 s late
   nearest              46.6 s           74.8 s
   usual                40.6 s           64.4 s
   backup               42.4 s           51.6 s

Before any report, the chance of a late gate is 30%. Guards are right 90% of the time.

Guard says     Chance late    Usual plan   Backup plan   AI chooses
nothing           30.0%          47.7 s        45.2 s   backup
on time            4.5%          41.7 s        42.8 s   usual
late              79.4%          59.5 s        49.7 s   backup

1000 random days, 300 with a late gate
   Nearest gate               average 55.1 s   worst 74.8 s
   AI, ignores the risk       average 47.7 s   worst 64.4 s
   AI, knows the risk         average 45.2 s   worst 51.6 s
   AI, also uses the report   average 44.3 s   worst 64.4 s
   Using the risk and report was better on 282 days, the same on 633 and worse on 85.
```

## The five emergencies

100 students, with both methods.

```powershell
.\.venv\Scripts\python.exe -m backend.scenarios 100
```

```text
100 students. Playing 5 scenarios, please wait...

Scenario                Method     Got out  Stranded  Last out  New routes
Normal day              Nearest        100         0    46.6 s           -
                        AI             100         0    40.6 s           -
Building fire           Nearest        100         0    57.0 s      8 of 8
                        AI             100         0    42.4 s      8 of 8
Main gate closes        Nearest        100         0    57.0 s    29 of 29
                        AI             100         0    47.2 s    20 of 20
Several paths blocked   Nearest        100         0    44.0 s    23 of 23
                        AI             100         0    44.0 s    17 of 17
Everything together     Nearest         94         6    70.6 s    39 of 45
                        AI              94         6    60.4 s    31 of 37
```

## A mistake in a scenario file

If a file in `scenarios` closes a gate called `nroth`, the program stops and says:

```text
Scenario test: there is no gate called 'nroth'. Use west, north, east, southgate.
```

## Input files

- [Campus map](../data/umt-campus.json)
- [Scenario: main gate closes](../scenarios/3-main-gate-closed.json)
- [Scenario: everything together](../scenarios/5-everything.json)

## Larger outputs

- [Every one of the 900 runs](../results/evaluation/raw.csv)
- [The summary](../results/evaluation/summary.json)
