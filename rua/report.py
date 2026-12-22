"""Episode logs -> results/summary.json and docs/RESULTS.md.  python -m rua.report runs/hidden_haiku.jsonl runs/hidden_opus.jsonl"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from . import tasks
from .agent import LADDER
from .stats import wilson, pass_k, cluster_bootstrap, paired_diff

ORDER = [h.name for h in LADDER] + ["full_vlm", "full_policy"]
def load(files): return [json.loads(l) for f in files if Path(f).exists() for l in open(f)]
def cells(R): D = defaultdict(list); [D[(r["task"], r["seed"])].append(r) for r in sorted(R, key=lambda r: r["rep"])]; return D
def arm(R):
    C = cells(R); S = [[x["success"] for x in c] for c in C.values()]; n = len(R); k = sum(r["success"] for r in R); reps = min(len(s) for s in S)
    ks = [j for j in (1, 2, 3) if j <= reps]; cost = lambda cs: sum(x["cost"] for c in cs for x in c) / max(1, sum(x["success"] for c in cs for x in c))  # noqa: E731
    o = dict(episodes=n, solved=k, cells=len(C), reps=reps, pass_at_1=k / n, pass_at_1_ci=cluster_bootstrap(S, lambda c: pass_k(c, 1)), cost_total=sum(r["cost"] for r in R), cost_per_solved=cost(C.values()) if k else None, cost_per_solved_ci=cluster_bootstrap(C.values(), cost) if k else None, turns=float(np.mean([r["turns"] for r in R])), robot_s=float(np.mean([r["robot_s"] for r in R])), tripwire=sum(r["trips"] for r in R),
             false_done=sum(r["claimed"] and not r["success"] for r in R), claimed=sum(r["claimed"] for r in R), rollbacks=sum(r["rollbacks"] for r in R), tiers={})
    for j in ks: o[f"pass^{j}"] = pass_k(S, j); o[f"pass^{j}_ci"] = cluster_bootstrap(S, lambda c, j=j: pass_k(c, j))
    if reps >= 3: o["if_failures_were_random"] = (k / n) ** 3; o["cells_always"] = sum(all(s) for s in S); o["cells_never"] = sum(not any(s) for s in S); o["cells_mixed"] = len(S) - o["cells_always"] - o["cells_never"]
    for t in (1, 2, 3, 4):
        x = [r for r in R if r["tier"] == t]
        if x: s = [[y["success"] for y in c] for c in cells(x).values()]; o["tiers"][t] = dict(solved=sum(r["success"] for r in x), n=len(x), ci=cluster_bootstrap(s, lambda c: pass_k(c, 1)))
    o["tasks"] = {t: [sum(r["success"] for r in R if r["task"] == t), sum(r["task"] == t for r in R)] for t in tasks.TASKS}
    return o
def main():
    files = [f for f in sys.argv[1:] if not f.startswith("--reps=")]; keep = next((int(f[7:]) for f in sys.argv if f.startswith("--reps=")), 99); R = [r for r in load(files) if r["rep"] < keep]          # --reps=1 leaves out unfinished repeats
    assert all(r["split"] == "hidden" for r in R), "the report is for hidden seeds only"; out = {}; md = ["# Results on hidden seeds\n", "All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.\n"]
    for m in sorted({r["model"] for r in R}):
        A = {h: [r for r in R if r["model"] == m and r["harness"] == h] for h in ORDER}; A = {h: x for h, x in A.items() if x}; S = {h: arm(x) for h, x in A.items()}; hs = list(A); steps = []
        for a, b in list(zip(hs, hs[1:])) + ([("one_shot", "full")] if {"one_shot", "full"} <= set(hs) else []) + ([("skills", "full")] if {"skills", "full"} <= set(hs) else []):
            x, y = cells(A[a]), cells(A[b]); K = sorted(set(x) & set(y)); d, ci = paired_diff([[r["success"] for r in x[k]] for k in K], [[r["success"] for r in y[k]] for k in K]); steps.append(dict(frm=a, to=b, diff=d, ci=ci, cells=len(K)))
        out[m] = dict(arms=S, steps=steps); f = lambda c: f"{100*c[0]:.0f}-{100*c[1]:.0f}"  # noqa: E731
        md += [f"\n## {m}\n", "| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |", "|---|---|---|---|---|---|---|---|---|"]
        for h, s in S.items(): md.append(f"| {h} | {s['solved']}/{s['episodes']} | {100*s['pass_at_1']:.0f}% | {f(s['pass_at_1_ci'])} | " + (f"{100*s['pass^3']:.0f}% | {f(s['pass^3_ci'])}" if "pass^3" in s else "- | -") + f" | {'-' if s['cost_per_solved'] is None else '$%.4f' % s['cost_per_solved']} | {s['turns']:.1f} | {s['false_done']}/{s['claimed']} |")
        md += ["\nPaired change between rungs (same cells):\n", "| From | To | Change in pass@1 | 95% CI |", "|---|---|---|---|"] + [f"| {t['frm']} | {t['to']} | {100*t['diff']:+.0f} points | {100*t['ci'][0]:+.0f} to {100*t['ci'][1]:+.0f} |" for t in steps]
        md += ["\nBy tier:\n", "| Harness | " + " | ".join(f"Tier {t}" for t in (1, 2, 3, 4)) + " |", "|---|---|---|---|---|"] + [f"| {h} | " + " | ".join(f"{s['tiers'][t]['solved']}/{s['tiers'][t]['n']}" if t in s["tiers"] else "-" for t in (1, 2, 3, 4)) + " |" for h, s in S.items()]
    Path("results").mkdir(exist_ok=True); Path("docs").mkdir(exist_ok=True); Path("results/summary.json").write_text(json.dumps(out, indent=1, default=lambda x: x.item() if hasattr(x, "item") else list(x))); Path("docs/RESULTS.md").write_text("\n".join(md) + "\n"); print("\n".join(md))
if __name__ == "__main__": main()
