"""Write results/summary.json into site/index.html, so the numbers show without a server.  python site/build.py"""
import json, re
from pathlib import Path
R = Path(__file__).parent.parent; P = R / "site/index.html"; S = json.loads((R / "results/summary.json").read_text()); K = ("episodes", "solved", "cells", "reps", "pass_at_1", "pass_at_1_ci", "pass^3", "pass^3_ci", "cost_per_solved", "false_done", "claimed")
out = {m: dict(arms={h: {k: a[k] for k in K if k in a} for h, a in d["arms"].items()}) for m, d in S.items()}
s = P.read_text(); s = re.sub(r"<!--DATA-->.*?<!--/DATA-->", lambda _: f"<!--DATA--><script>window.RESULTS={json.dumps(out)}</script><!--/DATA-->", s, flags=re.S); P.write_text(s); print(list(out))
