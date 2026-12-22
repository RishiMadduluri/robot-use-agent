"""Run episodes in parallel and append one JSON line per episode.  python -m rua.run --harness full --tasks all --seeds 0-2 --reps 1 --split hidden --out runs/x.jsonl"""
import argparse, json, multiprocessing as mp, sys, time, traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

W = {}
def _init(): from .sim.so101 import SO101; W["sim"] = SO101()
def job(j):
    import cv2, numpy as np
    from . import tasks, agent; from .llm import ClaudeCLI
    root = Path(__file__).parent; T = root / "tuned.json"; M = root / "memory.json"; tuned = json.loads(T.read_text())["P"] if T.exists() else {}; mem = json.loads(M.read_text()) if M.exists() else []
    inst = tasks.make(j["task"], j["seed"], j["split"]); vf = None; pol = None; h = agent.VARIANTS[j["harness"]]
    if h.vlm: from .vlm import ask_image; vf = lambda im, q: ask_image(im, q, j["model"])  # noqa: E731
    if h.policy: from .learned import run_policy as pol
    try: r = agent.run_episode(inst, h, W["sim"], lambda s: ClaudeCLI(s, j["model"], j["effort"]), tuned, mem, j["rep"], j["record"], vf, pol)
    except Exception as e: return dict(j, crash=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
    if j["art"]:
        d = Path(j["art"]); d.mkdir(parents=True, exist_ok=True); s = f"{j['harness']}_{j['task']}_{j['seed']}_{j['rep']}"; cv2.imwrite(str(d / f"{s}.jpg"), W["sim"].render("front")[..., ::-1])
        if j["record"]: np.savez_compressed(d / f"{s}.npz", trace=np.array(W["sim"].trace, np.float32))
    return dict(r, effort=j["effort"])

def span(s): return [x for p in s.split(",") for x in (range(int(p.split("-")[0]), int(p.split("-")[1]) + 1) if "-" in p else [int(p)])]
def main():
    from . import tasks
    a = argparse.ArgumentParser(); a.add_argument("--harness", default="full"); a.add_argument("--tasks", default="all"); a.add_argument("--seeds", default="0"); a.add_argument("--reps", default="0"); a.add_argument("--split", default="dev", choices=["dev", "hidden"]); a.add_argument("--model", default="claude-opus-5-6"); a.add_argument("--effort", default="low"); a.add_argument("--out", default="runs/dev.jsonl"); a.add_argument("--art"); a.add_argument("--record", action="store_true"); a.add_argument("--workers", type=int, default=5); a = a.parse_args()
    names = list(tasks.TASKS) if a.tasks == "all" else a.tasks.split(","); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); key = lambda r: (r["harness"], r["task"], r["seed"], r["rep"], r["split"], r["model"])  # noqa: E731
    have = {key(json.loads(l)) for l in out.read_text().splitlines()} if out.exists() else set()                  # resumable: finished episodes are never re-run or replaced
    J = [dict(harness=h, task=t, seed=s, rep=r, split=a.split, model=a.model, effort=a.effort, art=a.art, record=a.record) for r in span(a.reps) for s in span(a.seeds) for t in names for h in a.harness.split(",")]; J = [j for j in J if key(j) not in have]; t0 = time.time(); n = ok = 0; cost = 0.; crash = 0
    with ProcessPoolExecutor(a.workers, mp.get_context("spawn"), _init) as ex, out.open("a") as f:
        for fu in as_completed([ex.submit(job, j) for j in J]):
            r = fu.result(); n += 1
            if "crash" in r and crash >= 12: print("too many infrastructure failures, stopping", flush=True); ex.shutdown(cancel_futures=True); break
            if "crash" in r: crash += 1; print("CRASH", r["harness"], r["task"], r["crash"], r["trace"][-400:], flush=True); continue             # infrastructure failure: not written, so a rerun retries it
            f.write(json.dumps(r, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n"); f.flush(); ok += r["success"]; cost += r["cost"]
            print(f"{n}/{len(J)} {r['harness']:9s} {r['task']:13s} s{r['seed']} r{r['rep']} {'PASS' if r['success'] else 'fail'} turns {r['turns']} ${r['cost']:.3f} robot {r['robot_s']}s wall {r['wall_s']}s {'' if r['success'] else [g[2] for g in r['grade'] if not g[1]]} {r['error'] or ''}", flush=True)
    print(f"done {ok}/{n - crash} solved, {crash} crashed, ${cost:.2f}, {time.time() - t0:.0f} s")
if __name__ == "__main__": main()
