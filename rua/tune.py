"""Tune the skill library's constants with CMA-ES on `tune` seeds. No LLM calls, no hidden seeds.  python -m rua.tune"""
import argparse, json, math, multiprocessing as mp, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from .agent import DEFAULT
from .kernel import LIB, Rec

BOUNDS = dict(open=(.045, .075), above=(.045, .075), depth=(-.008, .008), shift=(-.001, .009), squeeze=(.004, .03), speed=(.8, 2.6), slow=(.3, 1.6), release=(0., .010), let_go=(.04, .07), bowl=(.07, .11)); KEYS = list(BOUNDS); LO, HI = np.array(list(BOUNDS.values())).T
JOBS = [("stack", lambda n: n["put_on"]("green", "blue")), ("pad", lambda n: n["put_on_pad"]("blue")), ("crowded", lambda n: n["drop_in_bowl"]("green")), ("tower", lambda n: n["put_on"]("blue", "green") and n["put_on"]("yellow", "blue")), ("heavy", lambda n: n["put_on_pad"]("green") and n["put_on"]("blue", "green"))]
W = {}
def init(): from .sim.so101 import SO101; W["sim"] = SO101()

class Direct:
    """The skill library called in-process, for tuning and tests only. The agent always goes through the kernel."""
    def __init__(self, robot, P): self.r = robot; self.ns = dict(robot=self, math=math, np=np, held={}, Result=Rec, TABLE_Z=robot.sim.table_z, BRICK=robot.sim.brick, P=dict(P)); exec(LIB.read_text(), self.ns)
    def __getattr__(self, k):
        def f(*a, **kw): o = getattr(self.r, k)(*a, **kw); return [Rec(**x) for x in o] if isinstance(o, list) else Rec(**o)
        return f

def rollout(job):
    """-> (success, millimetres of placement error proxy, robot seconds)"""
    from . import tasks, verify; from .robot import Robot
    P, k, seed, split = job; name, fn = JOBS[k]; inst = tasks.make(name, seed, split); sim = W["sim"]; sim.trace = None; sim.reset(inst.scene, seed); r = Robot(sim, 120); r.begin(); r.stow()
    try: fn(Direct(r, P).ns)
    except Exception: pass                                                       # out of robot time counts as a failed rollout
    r.budget = 1e9; r.wait(1.); g = [verify.evaluate(sim.truth(), e)[0] for e in inst.goal]; return float(all(g)), float(np.mean(g)), r.used

def score(ex, P, seeds, split="tune"):
    R = np.array(list(ex.map(rollout, [(P, k, s, split) for k in range(len(JOBS)) for s in seeds], chunksize=1))); return R[:, 0].mean(), R[:, 1].mean(), R[:, 2].mean()

def main():
    a = argparse.ArgumentParser(); a.add_argument("--gens", type=int, default=12); a.add_argument("--pop", type=int, default=8); a.add_argument("--seeds", type=int, default=4); a.add_argument("--workers", type=int, default=6); a.add_argument("--val", type=int, default=24); a = a.parse_args(); g = np.random.default_rng(0); n = len(KEYS); t0 = time.time()
    dec = lambda z: dict(zip(KEYS, map(float, LO + (HI - LO) * np.clip(z, 0, 1))))  # noqa: E731
    m = (np.array([DEFAULT[k] for k in KEYS]) - LO) / (HI - LO); sig = .22; C = np.eye(n); mu = a.pop // 2; w = np.log(mu + .5) - np.log(np.arange(1, mu + 1)); w /= w.sum(); me = 1 / (w ** 2).sum(); cs = (me + 2) / (n + me + 5); ds = 1 + cs; cc = 4 / (n + 4); c1 = 2 / ((n + 1.3) ** 2 + me); cm = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me)); ps = pc = np.zeros(n); chi = np.sqrt(n) * (1 - 1 / (4 * n)); hist = []
    with ProcessPoolExecutor(a.workers, mp.get_context("spawn"), init) as ex:
        for gen in range(a.gens):
            D, B = np.linalg.eigh(C); D = np.sqrt(np.maximum(D, 1e-12)); Y = (B * D @ g.standard_normal((n, a.pop))).T; Z = m + sig * Y; seeds = range(gen * a.seeds, (gen + 1) * a.seeds); fs = [ex.submit(rollout, (dec(z), k, s, "tune")) for z in Z for k in range(len(JOBS)) for s in seeds]; R = np.array([f.result() for f in fs]).reshape(a.pop, -1, 3).mean(1)
            f = R[:, 0] + .5 * R[:, 1] - .004 * R[:, 2] - .3 * np.maximum(0, np.abs(Z - .5) - .5).sum(1); o = np.argsort(-f)[:mu]; y = w @ Y[o]; m = m + sig * y; ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * me) * (B / D @ B.T @ y); pc = (1 - cc) * pc + np.sqrt(cc * (2 - cc) * me) * y; C = (1 - c1 - cm) * C + c1 * np.outer(pc, pc) + cm * (w[:, None, None] * np.einsum("ki,kj->kij", Y[o], Y[o])).sum(0); sig *= np.exp(cs / ds * (np.linalg.norm(ps) / chi - 1))
            hist.append(dict(gen=gen, best=float(R[:, 0].max()), mean=float(R[:, 0].mean()), seconds=float(R[:, 2].mean()))); print(hist[-1], f"{time.time() - t0:.0f} s", flush=True)
        V = range(10000, 10000 + a.val); b = score(ex, DEFAULT, V); c = score(ex, dec(m), V); print("fresh seeds: before", b, "after", c)
    keep = c[0] - .002 * c[2] >= b[0] - .002 * b[2]; P = dec(m) if keep else dict(DEFAULT)
    json.dump(dict(P={k: round(v, 4) for k, v in P.items()}, kept=bool(keep), before=dict(success=b[0], seconds=b[2]), after=dict(success=c[0], seconds=c[2]), rollouts_per_arm=a.val * len(JOBS), history=hist), open(Path(__file__).parent / "tuned.json", "w"), indent=1)
if __name__ == "__main__": main()
