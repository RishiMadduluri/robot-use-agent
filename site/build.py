"""results/summary.json -> site/data.js, so the page opens from disk with no server.  python site/build.py"""
import json
from pathlib import Path
R = Path(__file__).parent.parent; S = json.loads((R / "results/summary.json").read_text()); K = ("episodes", "solved", "cells", "reps", "pass_at_1", "pass_at_1_ci", "pass^3", "pass^3_ci", "cost_per_solved", "cost_per_solved_ci", "turns", "robot_s", "false_done", "claimed", "tiers", "tasks")
V = R / "results/vlm.json"; out = {m: dict(arms={h: {k: a[k] for k in K if k in a} for h, a in d["arms"].items()}, steps=d["steps"]) for m, d in S.items()}
(R / "site/data.js").write_text("window.RESULTS=" + json.dumps(out) + ";\nwindow.VLM=" + (V.read_text() if V.exists() else "null") + ";\n"); print("site/data.js", list(out))
