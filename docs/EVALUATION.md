# Does the AI get students out faster?

**Yes, when the gates are crowded.** With 100 students the AI plan was faster than Nearest gate in 95 of 100 tests, and saved 7.9 seconds on average. With 25 students the time was usually the same, because there are few queues to avoid.

This is a classroom simulation on a fictional campus. It is not advice for a real evacuation.

## What was compared

| Method | What students do |
| --- | --- |
| Shortest path only | Take the shortest route and never change it. This is the baseline in the project brief. |
| Nearest gate | Take the shortest route. If it stops being safe, walk to the nearest open gate. |
| AI plan | A\* finds the routes, the CSP shares the gates, and the AI plans again after each emergency. |

There are 20 random crowds for each group size (25, 50 and 100 students). Each crowd has its own mix of buildings and walking speeds. Every method was tested on the same crowds, in the same five scenarios, with the same walking rules. That makes 3 sizes x 20 crowds x 5 scenarios x 3 methods = **900 simulations**.

## Results with 100 students

Average of 20 crowds.

| Scenario | Last one out, Nearest | Last one out, AI | Held up per student, Nearest | Held up per student, AI | Left behind, shortest path only |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal day | 49.6 s | 40.7 s | 11.3 s | 9.3 s | 0 |
| Building fire | 56.0 s | 42.4 s | 11.8 s | 8.9 s | 6.3 |
| Main gate closes | 57.1 s | 49.3 s | 10.9 s | 9.4 s | 29.0 |
| Several paths blocked | 47.4 s | 44.8 s | 9.2 s | 8.1 s | 22.4 |
| Everything together | 65.9 s | 59.4 s | 10.1 s | 8.3 s | 35.4 |

![When does the last student get out?](../results/evaluation/time.svg)

![How many students never get out?](../results/evaluation/stranded.svg)

## How often is the AI faster?

| Students | AI faster | Same time | AI slower |
| ---: | ---: | ---: | ---: |
| 25 | 12 | 87 | 1 |
| 50 | 72 | 22 | 6 |
| 100 | 95 | 3 | 2 |

![How often is the AI faster?](../results/evaluation/wins.svg)

## What the results show

1. **Finding a new route matters most.** With shortest path only, 29 of 100 students on average never get out when the main gate closes. With either of the other methods, everyone does.
2. **Sharing the gates helps when it is crowded.** The AI sends some students to a quieter gate, so queues are shorter.
3. **The AI does not always win.** It was slower in 9 of 300 tests, by 2 seconds at most.
4. **New routes were found whenever one existed.** In the four scenarios without a blocked door, both methods found a new route for every student who needed one. In "Everything together", some Main Block students have no way out.

## Checking the other AI topics

- **A\*:** it explored 430 points to find 40 routes. The same search without its heuristic explored 1,122.
- **Bayes' rule:** over 1,000 random days when Gate N might open late, it gave 44.3 s on average, against 55.1 s for Nearest gate. Its worst day was 64.4 s, because the guard's report can be wrong.

## Limits

- The campus, speeds and emergencies are made up, and there is only one map.
- Do not compare the exit time of "shortest path only" with the others. It looks fast only because it leaves many students behind.
- In 5 of 300 tests the AI left one more student behind than Nearest gate, and it never left fewer. All five were in "Everything together". One more student was still behind the block when Main Block's path was cut off.
- Everyone hears about a problem at once and follows the plan. Real people may not.
- The first AI plan for 100 students took about 9 seconds to work out on the test computer. Nearest gate needs almost no time.
- The simulated clock does not include this planning time. A real system would have to make its first plan before an emergency.

## Repeat it

```powershell
.\.venv\Scripts\python.exe -m backend.evaluate --check
```

This repeats 300 of the 900 simulations and checks that they are exactly the same as the saved ones. To try new crowds, use for example:

```powershell
.\.venv\Scripts\python.exe -m backend.evaluate --size 50 --crowds 3 --seed 900
```

Without any options, the whole comparison runs again and replaces the saved files in `results/evaluation`. Every single run is in `raw.csv`.
