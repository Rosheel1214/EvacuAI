# How AI tools were used

AI-assisted development is part of this project's brief. This page says honestly what the tools did, what I did, and how the work was checked.

## Tools

| Tool | Used for |
| --- | --- |
| ChatGPT | Milestones 1 to 3: setup, campus drawing, walking students and the first crowd. It also wrote the handoff document used to move the project |
| Claude | Milestones 4 to 8: AI planning, emergencies, dashboard, evaluation, tests and these documents |

## What I did and what AI did

| Me | AI tools |
| --- | --- |
| Gave the reference pictures for the look of the campus | Suggested a plan and explained the options |
| Ran every program and test on my own laptop | Wrote most of the code and tests |
| Checked the pages and sent screenshots of what I saw | Found the cause of problems and fixed them |
| Made the commits, branches and pull requests | Suggested commit messages and pull request text |
| Asked for simpler explanations and for simulations to watch | Explained each part in simple words |

## The stages in the brief

| Stage | What happened |
| --- | --- |
| Plan | A nine-step plan with a goal and an acceptance check for each milestone |
| Explore | NetworkX and OR-Tools are the two main tools explored for this project. The code was checked against their official pages: [CP-SAT](https://developers.google.com/optimization/cp/cp_solver) and [restricted_view](https://networkx.org/documentation/stable/reference/generated/networkx.classes.function.restricted_view.html) |
| Build | One small part at a time, each on its own branch |
| Verify | Automatic tests, checks by hand, and a comparison with simpler methods |
| Reflect | This page and `REFLECTION.md` |

## Real prompts

These are copied exactly as I wrote them, with my spelling.

**ChatGPT, Milestones 1 to 3**

> no i dont Downloade any

> Also The Time is same as you Told

> First Tell me how much Percent milestone 3 is completed

ChatGPT gave me one step at a time. I ran the step, reported what I saw, and asked how much was left.

**Claude, Milestones 4 to 8**

> Do not restart the project, unnecessarily rewrite working code, fabricate data or make assumptions about inaccessible files. Before making any changes, provide a comprehensive understanding of the project, its current status and your recommended next steps.

> Also In the Gpt it use to perform the stimulation so we also do it here

This one changed how the work was done. After it, every AI step came with a simulation to watch.

> Tell me what have we done in Milestone 4

> tell me in simple words

> Start Milestone 5

Many prompts were this short, because the tool described the next step first and I agreed, changed it or asked questions.

## Problems that were found and corrected

| What was wrong | How it was found | What was done |
| --- | --- | --- |
| Two computers gave an average wait of 9.0 and 9.1 seconds | My screenshot showed a different number | There were two equally good plans. A tie rule and a test were added |
| The first emergency engine was up to 0.4 seconds different | It was compared with the Milestone 4 result | Two small rules were wrong. Now both engines match exactly |
| A test said that two students were too close | The test failed | The test measured across a corner, not along the path. The test was corrected |
| A graph test failed only on my laptop | I ran the tests on Windows | The test also compared hidden information in the picture file. Now it compares only the drawing |
| The page did not fit my screen | My screenshot | The page was fixed and measured again at my screen size |

## How the code was checked

- **Automatic tests**, run on Windows and Linux.
- **Independent checks:** A\* is compared with NetworkX's Dijkstra. Bayes' rule and small gate plans are compared with answers worked out by hand.
- **Breaking it on purpose:** mistakes were put into the code to see whether the tests notice. They did.
- **Repeating it:** 300 of the 900 simulations were repeated on my laptop and gave exactly the same results.

## Limits of using AI

- It can write a test that is wrong, not only code that is wrong. This happened twice.
- It can sound sure when something does not work yet. The page that "fits the screen" did not fit mine.
- It writes code faster than anyone can study it. I still have to be able to explain and change the code myself.
