# Emergency scenarios

Milestone 5 lets something go wrong while students are walking. This is a classroom simulation on a fictional campus. It must never be used to guide a real evacuation.

## Run it

```powershell
.\.venv\Scripts\python.exe -m backend.emergency_crowd
```

Open http://127.0.0.1:8018/. To print the results as a table instead, run `.\.venv\Scripts\python.exe -m backend.scenarios 100`.

## The five scenarios

Each one is a file in the `scenarios` folder.

| Scenario | What happens |
| --- | --- |
| Normal day | Nothing goes wrong |
| Building fire | At 4 s, a fire beside SEN Building blocks the walk towards Gate W |
| Main gate closes | At 12 s, Gate N closes. Gate N was chosen as the main gate because the longest queue forms there |
| Several paths blocked | At 10 s, three paths are blocked |
| Everything together | Fire at 4 s, Main Block's door path blocked at 6 s, Gate N closes at 12 s |

## What students do

- **Nearest gate:** a student keeps their route until it is no longer safe. Then they walk to the nearest gate that is open and reachable.
- **AI plan:** after every event, the agent shares everyone still on campus between the open gates again, starting from where each person is now.
- Both methods hear about a problem at the same moment, and both follow the same walking rules.

## Walking rules

- Students walking the same way keep 30 units apart along the path.
- Paths are two-way, so students walking in opposite directions can pass.
- At a junction, the closest student goes first.
- Nobody may walk into a fire or past a blocked point. Someone already there may walk out.
- A student with no safe route is **stranded**. They are counted separately and never as evacuated.

With no emergency, this engine gives exactly the same result as Milestone 4.

## Results

Time when the last student who can leave gets out.

| Scenario, 100 students | Nearest gate | AI plan | Stranded, both methods |
| --- | ---: | ---: | ---: |
| Normal day | 46.6 s | 40.6 s | 0 |
| Building fire | 57.0 s | 42.4 s | 0 |
| Main gate closes | 57.0 s | 47.2 s | 0 |
| Several paths blocked | 44.0 s | 44.0 s | 0 |
| Everything together | 70.6 s | 60.4 s | 6 |

The AI plan is not always faster. A separate check closed each of the four gates at 3, 8, 12, 16 and 24 seconds, with 25, 50 and 100 students. In those 60 cases the AI plan was faster in 28, equal in 27 and slower in 5. The worst case was Gate E closing at 24 s with 100 students. The AI had sent extra students to Gate E, so more of them had to turn back. A larger comparison with random crowds is in `EVALUATION.md`.

## Make your own scenario

Copy a file in `scenarios`, then change the id, name, description and events. An event needs a `name`, a `time` in seconds, and at least one of these:

```json
{"time": 12, "name": "Gate N closes", "close_gates": ["north"]}
{"time": 20, "name": "Gate N opens", "open_gates": ["north"]}
{"time": 10, "name": "Path blocked", "block_paths": [[[820, 235], [820, 434]]]}
{"time": 4, "name": "Fire", "fires": [{"center": [370, 215], "radius": 55}]}
```

Gate ids are `west`, `north`, `east` and `southgate`. Path points must be neighbours in `data/umt-campus.json`. If something is wrong, the program says what to fix. Restart the server to load a new file.

## Limits

- Everyone hears about a problem instantly. Real news takes time to spread.
- The fire does not grow, and there is no smoke, panic or injury.
- The agent does not guess what will go wrong next.
- The AI groups may cross at junctions after a new plan. In Milestone 4 they could not, so a new plan can sometimes beat the first one.
