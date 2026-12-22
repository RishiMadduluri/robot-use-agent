"""Write results/summary.json and the clip list into site/index.html, so the page opens from disk with no server.  python site/build.py"""
import json, re, shutil
from pathlib import Path
R = Path(__file__).parent.parent; P = R / "site/index.html"; S = json.loads((R / "results/summary.json").read_text()); K = ("episodes", "solved", "cells", "reps", "pass_at_1", "pass_at_1_ci", "pass^3", "pass^3_ci", "cost_per_solved", "false_done", "claimed")
out = {m: dict(arms={h: {k: a[k] for k in K if k in a} for h, a in d["arms"].items()}) for m, d in S.items()}; clips = []; G = R / "renders/grid/index.json"
for c in (json.loads(G.read_text()) if G.exists() else [])[:12]:
    if c["state"] == "ok": shutil.copy(R / f"renders/grid/{c['name']}.mp4", R / "site/media"); clips.append(dict(name=c["name"], task=re.match(r"full_(.+)_\d+_\d+$", c["name"])[1], success=c["success"]))
s = P.read_text(); s = re.sub(r"<!--DATA-->.*?<!--/DATA-->", lambda _: f"<!--DATA--><script>window.RESULTS={json.dumps(out)};window.CLIPS={json.dumps(clips)}</script><!--/DATA-->", s, flags=re.S); P.write_text(s); print(list(out), len(clips), "clips")
