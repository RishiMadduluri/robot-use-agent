# Verifier-first robot use

![A simulated robot arm stacks three bricks. The tower gets knocked, a check catches it, and the agent rewrites its own skill and finishes.](media/demo.gif)

**[Watch the full video](media/demo.mp4)** (58 s, 6 MB) or the [full-quality version](media/demo_hq.mp4) (19 MB).

A language model drives a simulated SO-101 arm by writing code against a small robot API. After each step a program measures the world, and only a passing check counts as progress. When a check fails, the agent can roll back to a verified state, rewrite a skill and try again. Everything here is simulation (MuJoCo).

## Main takeaways

- **The harness did most of the work for a small model.** Claude Haiku 5.5 solved 23% of hidden-seed episodes with a single program, and 97% with skills, tuned constants and the verifier.
- **With the verifier, it never finished wrongly.** Without feedback, Haiku said it was done when it wasn't in 111 of 144 episodes. With the verifier, 0 of 144.
- **A small model with a harness beat a large model without one.** That Haiku setup solved 97% at $0.0013 per solved task. A single Claude Opus 5.6 program solved 88% at $0.13. I picked the Haiku row after seeing the results.
- **Rollback made results worse, by 6 points.** Going back to before a disturbance makes it happen again. Repairing the scene as it is worked better.
- **A check makes an unreliable skill dependable.** My learned policy succeeded in 35 of 45 trials alone, and in 45 of 45 with a check and a scripted fallback.

The checks read simulator state, which a real arm does not have. [Limits](#limits) has the rest.

## The run in the video

The task: "Build a tower of three bricks: green at the bottom, blue in the middle, yellow on top. Someone may knock it while you work." Times are robot time.

| Time | What happened |
|---|---|
| 18 s | Blue goes on green. The check measures it 1 mm off centre, and the agent saves the state. |
| 30 s | A scripted disturbance knocks blue off while the arm fetches yellow. The skill still reports success. The check does not: blue is 56 mm off. |
| 36 s | The agent rolls back and retries. The rollback also rewinds the knock, so it comes again. This time the agent names the cause: "this looks like an outside knock rather than a bad placement." |
| 70 s | It rebuilds, but blue sits 15 mm off centre and yellow topples. It rolls back again and blames the skill library: "put_on looks for the base while the arm partly hides it." |
| 101 s | With its own version of the skill, both bricks land centred. All five checks pass, and it checks again after three seconds before finishing. |

The agent read the source of `put_on` and replaced the function mid-episode, so that the arm moves out of the way before it looks:

```python
# library version                          # the agent's version
def put_on(name, base):                    def put_on(name, base):
    r = pick(name)                             r = pick(name)
    if not r: return r                         if not r: return r
    objs = {o.name: o                          robot.stow()
            for o in robot.observe()}          b = look().get(base)
    b = objs.get(base) or look().get(base)     ...
    ...
```

This is `knocked_tower`, development seed 3, with Claude Opus 5.6 and the full harness: solved in 7 turns with 2 rollbacks, 105.8 s of robot time and $0.13. The run was not scripted. The video re-renders its recorded states, speeds them up and shortens the code on screen.

## Results on hidden seeds

![Share of episodes solved as each harness part is added, for Haiku and Opus, with 95% intervals](media/ladder.png)

Claude Haiku 5.5 on 16 tasks with 3 hidden seeds each and 3 attempts per seed (144 episodes per row, 1,008 in total):

| Harness | Solved (pass@1) | 95% interval | 3 of 3 (pass^3) | Cost per solved | Finished wrongly |
|---|---|---|---|---|---|
| One program, no feedback | 33/144 (23%) | 15-32% | 4% | $0.0094 | 111 |
| + persistent kernel | 44/144 (31%) | 21-41% | 12% | $0.0126 | 74 |
| + skill library | 108/144 (75%) | 64-85% | 67% | $0.0025 | 25 |
| + tuned constants | 130/144 (90%) | 83-97% | 85% | $0.0018 | 12 |
| + verifier | 139/144 (97%) | 91-100% | 96% | $0.0013 | 0 |
| + rollback | 131/144 (91%) | 83-98% | 88% | $0.0014 | 1 |
| + failure memory (full) | 133/144 (92%) | 85-98% | 88% | $0.0016 | 1 |

Claude Opus 5.6 on the same tasks and seeds, one attempt each (48 episodes per row, three rows only):

| Harness | Solved | 95% interval | Cost per solved | Finished wrongly |
|---|---|---|---|---|
| One program, no feedback | 42/48 (88%) | 77-96% | $0.1313 | 6 |
| + persistent kernel | 46/48 (96%) | 90-100% | $0.0981 | 2 |
| Full harness | 48/48 (100%) | 93-100% | $0.0479 | 0 |

"Finished wrongly" counts episodes where the agent said it was done and the grader disagreed.

Three parts give clear paired gains: the skill library (+44 points, 32 to 58), the tuned constants (+15, 6 to 26) and the verifier (+6, 1 to 12). Persistent kernel (+8, -1 to 17) and failure memory (+1, -3 to 7) are unproven.

For Opus, the full harness beats a single program by 12 points (4 to 23).

**A small model with a harness beat a large model without one.** Haiku with skills, tuning and the verifier solved 97% at $0.0013 per solved task. A single Opus program solved 88% at $0.13, about 100 times the cost. The paired difference is 9 points (2 to 17). I chose that Haiku row after seeing the results. For the full harness the difference is 5 points (-6 to 16), which is unproven.

**Rollback made Haiku's results worse: -6 points (-11 to -1).** Six of the eight extra failures are on one task, `knocked_tower`, where the verifier row solves 9 of 9 and the rollback row 3 of 9. A snapshot restores the whole simulator, including the knock that had not happened yet. An agent that rolls back to before the knock meets the same knock again, and often runs out of turns. Without rollback it rebuilds from the scene as it is. A real robot could not rewind either, so repairing from the current state is the better default. I found this explanation by reading the logs after the evaluation.

More tables, including results by tier: [docs/RESULTS.md](docs/RESULTS.md).

### 24 hidden-seed runs at once

![24 simulated arms work at the same time. 23 tiles turn green and one turns red.](media/farm.gif)

A random draw of logged first attempts by Haiku with the full harness, replayed in simulation and sped up. Green tiles were solved, and the red one failed. [Video file](media/farm.mp4).

### A check makes the learned skill dependable

`python -m rua.compare_learned` puts the green brick in the bowl from the 45 brick positions of the real demos. It uses no language model.

| Skill | Nominal physics | Hidden physics |
|---|---|---|
| Learned policy (ACT) alone | 37/45 | 35/45 (64-87%) |
| Learned policy, check, scripted skill if the check fails | 45/45 | 45/45 (92-100%) |
| Scripted skill alone | 45/45 | 44/45 (88-100%) |

The scripted skill is as good on its own here. The check matters when a skill is less reliable, and it reads simulator state.

### A vision model as judge

`python -m rua.judge` shows a vision model one clean render of the final scene from 40 solved and 40 failed hidden-seed episodes.

| Judge | Wrongly approved a failure | Confirmed a success | Unsure (of all 80) |
|---|---|---|---|
| Claude Opus 5.6 | 1/40 (0-13%) | 29/40 (57-84%) | 15 |
| Claude Haiku 5.5 | 1/40 (0-13%) | 23/40 (42-71%) | 21 |

All 11 of Opus's misses are on tasks where one photo is weak evidence: 4 mm precision, lift height, or where bricks started. An earlier version used the camera with a photo backdrop. I discarded it because the backdrop shows the table edge in the wrong place.

## How the evaluation works

- Each rung of the ladder adds one part: one program, persistent kernel, skill library, tuned constants, verifier, rollback, failure memory.
- The grader is separate from the agent's own checks and reads final simulator state.
- Hidden seeds change the layout, friction, mass, servo behaviour and camera error. I froze skills, constants, memory, tasks and prompts (commit `6c0001c`) before running any of them.
- pass@1 is the share of attempts solved. pass^k is the chance that k attempts at the same task and seed all succeed.
- Intervals are 95% bootstrap intervals over (task, seed) cells, because repeats of one cell are not independent. If every cell in a row agrees, a bootstrap would claim certainty, so I use a Wilson interval over cells there.
- If the model service fails, the episode is discarded and rerun. It is not counted as a robot failure.
- `video/replay.py` replays logged episodes without a model and stops if the grade differs.

## Limits

- **Privileged state.** The verifier and rollback read simulator state. A real arm has neither, so the verifier row is an upper bound for hardware.
- **Rollback replays disturbances.** See the result above. I left it unchanged, because the harness was frozen before the hidden evaluation.
- **An added camera.** Brick poses come from pixels, but from an overhead depth camera that my real setup does not have.
- **My own suite.** This is not Moonlake's benchmark, whose tasks are not public. There is one simulator backend so far; the adapter is a contract that a second one has not tested.
- **Tier 4 came later.** I added it after tiers 1 to 3 proved too easy on development seeds.
- **Tuning gain.** Most of the constant tuner's gain on tuning seeds comes from one task, `heavy`, which needs a firmer squeeze.
- **A known flaw is still in the library.** `put_on` looks for the lower brick while the arm partly hides it. The agent found this in the demo run. The library stays frozen so that the hidden results remain valid.
- **Cost** is the API list price that the CLI reports. The runs used my Claude Code account's plan usage, so I did not pay these amounts per call.

## Run it

```bash
python3.12 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m pytest -q
.venv/bin/python -m rua.run --harness full --tasks knocked_tower --seeds 3 --model claude-opus-5-6 --out runs/try.jsonl
```

The agent talks to the model through the Claude Code CLI, so `claude` has to be installed and signed in. Any class with `.ask(text, images)` can replace it (`rua/llm.py`). The learned skill needs the extra packages noted in `pyproject.toml`.

## Parts

| Part | File |
|---|---|
| Simulator adapter: the contract, and the SO-101 MuJoCo backend | `rua/sim/base.py`, `rua/sim/so101.py` |
| Robot API: move, grip, stow, wait, observe, check, save, rollback | `rua/robot.py` |
| Brick poses from the overhead depth camera | `rua/perception.py` |
| Sandboxed Python kernel, with skill source the agent can read and redefine | `rua/kernel.py` |
| Scripted skills, and a learned one (ACT, 50 real demos) | `rua/skills/library.py`, `rua/learned.py` |
| Checks with signed errors in mm | `rua/verify.py` |
| Constant tuning with CMA-ES | `rua/tune.py`, `rua/tuned.json` |
| Failure memory, 10 lessons from development seeds | `rua/memory.py`, `rua/memory.json` |
| Task suite: 16 tasks, 4 tiers, separate dev, tune and hidden seeds | `rua/tasks.py` |
| Agent loop and the ablation ladder | `rua/agent.py` |
| Vision model as second opinion | `rua/vlm.py` |
| Runner, statistics, report | `rua/run.py`, `rua/stats.py`, `rua/report.py` |
| Video: Blender renders, overlays, model-free replays | `blender/`, `video/` |
| README chart and clips | `rua/figure.py`, `video/gifs.sh` |

The SO-101 twin in `vendor/so101_twin/` comes from my so101-sim2real project (`SOURCE.txt` has the commit). The learned skill is my ACT policy trained with LeRobot.

Claude designed most of the library, including the scripted skills, and made all the visuals. The model runs in the evaluation used my own Claude Code account.
