"""Scripted skill, learned skill, and learned skill with a check and a scripted fallback, on the 45 brick placements of the real demos.  No model calls.
python -m rua.compare_learned --workers 2"""
import argparse, dataclasses, json, multiprocessing as mp, os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from .stats import wilson
ROOT = Path(__file__).parent; W = {}
def init(): os.environ["HF_HUB_OFFLINE"] = "1"; from .sim.so101 import SO101; W["sim"] = SO101()
def job(j):
    from . import tasks, verify; from .learned import run_policy; from .robot import Robot; from .sim.base import ObjectSpec, Physics, SceneSpec; from .tune import Direct
    i, shift = j; B = np.load(ROOT.parent / "vendor/so101_twin/data/brick_start.npy"); B = B[np.isfinite(B[:, 1])]; P = json.loads((ROOT / "tuned.json").read_text())["P"]; s = W["sim"]; h = tasks.make("bowl", 500 + i, "hidden").scene          # unused seeds, for their physics only
    sc = SceneSpec([ObjectSpec("green", tuple(B[i, 1:3]), B[i, 3])], bowl=(.2485, -.2157), physics=h.physics if shift else Physics()); ok = lambda: bool(verify.evaluate(s.truth(), "in_bowl(green)")[0])  # noqa: E731
    def fresh(): s.trace = None; s.reset(sc, i); r = Robot(s, 240); r.begin(); return r
    def script(r):
        try: Direct(r, P).ns["drop_in_bowl"]("green")
        except Exception: pass                                                   # out of robot time counts as a failure
        r.budget = 1e9; r.wait(.5)
    r = fresh(); r.stow(); script(r); a = ok(); r = fresh(); run_policy(r, s); r.wait(.5); b = ok()
    if not b: r.stow(); script(r)
    return dict(i=i, shift=shift, scripted=a, learned=b, learned_checked=ok())
def main():
    a = argparse.ArgumentParser(); a.add_argument("--workers", type=int, default=2); a.add_argument("--n", type=int, default=45); a = a.parse_args()
    with ProcessPoolExecutor(a.workers, mp.get_context("spawn"), init) as ex: R = list(ex.map(job, [(i, s) for s in (False, True) for i in range(a.n)]))
    S = {}
    for s in (False, True):
        X = [r for r in R if r["shift"] == s]; S["hidden physics" if s else "nominal physics"] = {k: dict(solved=sum(x[k] for x in X), n=len(X), ci=wilson(sum(x[k] for x in X), len(X))) for k in ("scripted", "learned", "learned_checked")}
    print(json.dumps(S, indent=1))
    if a.n == 45: (ROOT.parent / "results/learned.json").write_text(json.dumps(S, indent=1))
if __name__ == "__main__": main()
