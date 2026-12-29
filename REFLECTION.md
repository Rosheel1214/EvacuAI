# Reflection

## In my own words

**What was the hardest part?**

Understanding the concepts, and understanding the graphs.

**What did I learn?**

I learned how to use GitHub, commits and so on. I also learned about simulation. It was a good experience for me.

**Which AI topic do I understand best, and which one least?**

I understand A\* and CSP best, and Bayes' rule least.

**What would I improve with more time?**

I would like to improve the colours of the simulation and its interface.

## Technical challenges

1. **Making the comparison fair.** The AI must win because of better planning, not because of easier rules. All methods use the same students, speeds and walking rules, and each new engine had to repeat the old results exactly.
2. **Turning around halfway.** The first engines gave each student one fixed route. Emergencies needed a new way to move, with rules for junctions and for students walking in opposite directions.
3. **Getting the same answer on every computer.** Two equally good plans gave two different results. A tie rule solved it.
4. **Trusting tests.** Two tests failed although the program was right. A failed test has to be understood before anything is changed.

## Limits

- The campus, speeds and emergencies are made up. The results are not advice for a real evacuation.
- Everyone hears about a problem at once and follows the plan.
- Fires do not grow, and there is no smoke, panic or injury.
- The AI reacts to an emergency but does not predict one.
- The first plan for 100 students takes about 9 seconds on the test computer.
- The AI was slower in 9 of 300 tests, and left one more student behind in 5.

## Possible improvements

- Let news of a problem spread slowly from student to student
- Let students choose not to follow the plan
- Try more maps and larger groups
- Make a fire grow, and let the AI plan for where it may go next
- Make the first plan faster, for example by planning for groups instead of single students
