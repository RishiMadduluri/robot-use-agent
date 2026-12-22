# Draft for the Robotics First Exam, Moonlake track

The form was not open when I wrote this, so fields and length limits are unknown. Numbers come from docs/RESULTS.md.

## One line

A robot-use agent that treats every step as unproven until a program has measured it.

## Short version

Language models can already write robot programs, but a program that runs without errors has not necessarily moved the brick. My agent writes code against a small robot API, and a verifier measures the world after every step. If a check fails, the agent reads the error in millimetres, rolls back to the last verified state and changes its approach, including the source of its own skills.

I built a working version on a MuJoCo twin of my SO-101 arm, with 16 tasks in 4 tiers and hidden seeds. In one unscripted run, a scripted disturbance knocked the tower down, and it struck again after the agent rolled back. A later attempt toppled by itself. The agent recognised the outside knock, traced the topple to a flaw in one of the library skills, rewrote that skill and finished the tower.

On hidden seeds, Claude Haiku 5.5 solved 33 of 144 episodes with a single program. With skills, tuned constants and the verifier it solved 139 of 144, and it never claimed success wrongly in that setting. Adding rollback then lowered the score to 131. Rolling back to before a disturbance made the disturbance happen again, so the agent kept meeting the same knock. Repairing from the current state worked better, and it is also what a real robot has to do. I want to test that on a harder benchmark.

Claude Opus 5.6 went from 42 of 48 with a single program to 48 of 48 with the full harness. The small model with skills, tuning and the verifier also beat the single Opus program, 97% to 88%, at about 1% of the cost per solved task. I picked that row after seeing the results, so I would confirm it on new seeds.

The verifier shows its value most clearly on a skill that fails sometimes. My learned policy, trained on 50 real demonstrations, succeeds in 35 of 45 trials under hidden physics. With a check and a scripted fallback, it succeeds in all 45.

## What I would do at the event

1. Put Moonlake's simulator behind my adapter and get the first checks running.
2. Generate a verifier for each task from its instructions, and test it against states that should fail before trusting it.
3. Spend the remaining time on the failures the logs show, one harness part at a time, each measured on held-out seeds.

## The open question I care about

My checks read simulator state. How much of the gain survives when the verifier has to work from cameras alone? That decides whether this approach carries over to real robots. I have a first data point: from a single clean render of the final scene, Claude Opus 5.6 wrongly approved 1 of 40 failed episodes and confirmed 29 of 40 solved ones. The misses were on tasks where one photo is weak evidence, such as 4 mm precision, so the next step is several views and a before-and-after comparison.

## What exists today

Code, tests, evaluation results and a demo video, all shown in the README. All of it is simulation. The learned skill comes from a policy I trained on 50 demonstrations on the real arm.
