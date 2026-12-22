# Verifier-first robot use

A language model drives a simulated SO-101 arm by writing code against a small robot API. After each step a program measures the world, and only a passing check counts as progress. When a check fails, the agent can roll back to a verified state, rewrite a skill and try again.

Everything here is simulation (MuJoCo). Results: [docs/RESULTS.md](docs/RESULTS.md). Project page: download [site/index.html](site/index.html) and open it. It is one file with the video and the 3D replay inside. Video alone: [site/media/demo.mp4](site/media/demo.mp4).

## Main result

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

## A check makes the learned skill dependable

`python -m rua.compare_learned` puts the green brick in the bowl from the 45 brick positions of the real demos. It uses no language model.

| Skill | Nominal physics | Hidden physics |
|---|---|---|
| Learned policy (ACT) alone | 37/45 | 35/45 (64-87%) |
| Learned policy, check, scripted skill if the check fails | 45/45 | 45/45 (92-100%) |
| Scripted skill alone | 45/45 | 44/45 (88-100%) |

The scripted skill is as good on its own here. The check matters when a skill is less reliable, and it reads simulator state.

## A vision model as judge

`python -m rua.judge` shows a vision model one clean render of the final scene from 40 solved and 40 failed hidden-seed episodes.

| Judge | Wrongly approved a failure | Confirmed a success | Unsure (of all 80) |
|---|---|---|---|
| Claude Opus 5.6 | 1/40 (0-13%) | 29/40 (57-84%) | 15 |
| Claude Haiku 5.5 | 1/40 (0-13%) | 23/40 (42-71%) | 21 |

All 11 of Opus's misses are on tasks where one photo is weak evidence: 4 mm precision, lift height, or where bricks started. An earlier version used the camera with a photo backdrop. I discarded it because the backdrop shows the table edge in the wrong place.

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
| Project page, with a 3D replay of the demo run (three.js) | `site/page.html` and `site/build.py` make `site/index.html`; `web/` |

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
- **Cost** is the API list price that the CLI reports.

## Demo run

`knocked_tower`, development seed 3, Claude Opus 5.6, full harness: solved in 7 turns with 2 rollbacks, 105.8 s of robot time and $0.13. The run was not scripted. The video re-renders its recorded states, speeds them up and shortens the code on screen.

## Credits

The SO-101 twin in `vendor/so101_twin/` comes from my so101-sim2real project (`SOURCE.txt` has the commit). The learned skill is my ACT policy trained with LeRobot.
