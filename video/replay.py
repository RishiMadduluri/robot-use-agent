"""Replay logged episodes without calling a model: the recorded replies go through the same harness and the same simulator, and the grade must match.
Films each one with a clean studio camera.  python video/replay.py runs/hidden_haiku.jsonl --harness full --n 24 --out renders/grid"""
import argparse, json, multiprocessing as mp, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent)); W = {}
class Tape:
    """Stands in for the model and answers with the recorded replies."""
    def __init__(self, replies, model): self.r, self.model, self.cost, self.tokens = list(replies), model, 0., {}
    def ask(self, text, images=()): return self.r.pop(0) if self.r else "I have nothing to add."
    def close(self): pass
def init(): from rua.sim.so101 import SO101; W["sim"] = SO101()
def studio(sim, size):
    """A clean light table and a free camera, for filming only. It works on a copy of the model, so the episode is untouched."""
    import copy, cv2, mujoco
    m = copy.copy(sim.m); g = m.geom("table_plain").id; m.geom_rgba[g] = [.70, .695, .68, 1]; m.geom_size[g] = [3, 3, .02]; m.vis.headlight.ambient[:] = .42; m.vis.headlight.diffuse[:] = .3; m.light_specular[:] = .15; m.mat_rgba[:13, :3] = .17; m.mat_specular[:13] = .6
    big = (size[0] * 2, size[1] * 2); r = mujoco.Renderer(m, *big); o = mujoco.MjvOption(); o.geomgroup[:] = 0; o.geomgroup[[1, 2, 4]] = 1; c = mujoco.MjvCamera(); c.lookat[:] = [.215, .01, .05]; c.distance, c.azimuth, c.elevation = .60, 148, -30
    def shoot(): r.update_scene(sim.d, c, o); return cv2.resize(r.render(), (size[1], size[0]), interpolation=cv2.INTER_AREA)
    return shoot
def film(a):
    import mujoco
    from rua import agent, tasks
    e, out, size, secs = a; root = Path(agent.__file__).parent; sim = W["sim"]; tuned = json.loads((root / "tuned.json").read_text())["P"]; mem = json.loads((root / "memory.json").read_text())
    r = agent.run_episode(tasks.make(e["task"], e["seed"], e["split"]), agent.VARIANTS[e["harness"]], sim, lambda s: Tape([t["reply"] for t in e["transcript"]], e["model"]), tuned, mem, e["rep"], True)
    name = f"{e['harness']}_{e['task']}_{e['seed']}_{e['rep']}"
    if r["success"] != e["success"]: return name, "MISMATCH", None
    if secs == 0: np.savez_compressed(Path(out) / f"{name}.npz", trace=np.array(sim.trace, np.float32)); return name, "ok", bool(r["success"])     # --seconds 0: keep the motion, film nothing
    if secs < 0:                                                                 # --seconds -1: one still of the end state
        import cv2
        sim.trace = None; cv2.imwrite(str(Path(out) / f"{name}.jpg"), studio(sim, (540, 720))()[..., ::-1]); return name, "ok", bool(r["success"])
    T = np.array(sim.trace); sim.trace = None; pick = np.linspace(0, len(T) - 1, int(secs * 30)).astype(int); nq = sim.m.nq
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[1]}x{size[0]}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(Path(out) / f"{name}.mp4")], stdin=subprocess.PIPE)
    shoot = studio(sim, size)
    for i in pick: sim.d.qpos[:] = T[i][:nq]; sim.d.mocap_pos[:] = T[i][nq:].reshape(-1, 3); mujoco.mj_forward(sim.m, sim.d); p.stdin.write(shoot().tobytes())
    p.stdin.close(); p.wait(); return name, "ok", bool(r["success"])
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("--harness", default="full"); a.add_argument("--n", type=int, default=24); a.add_argument("--out", default="renders/grid"); a.add_argument("--seconds", type=float, default=5.5); a.add_argument("--workers", type=int, default=3); a.add_argument("--ids", help="only the episodes named in this rua.judge log"); a.add_argument("--reps", type=int, default=99); a = a.parse_args(); Path(a.out).mkdir(parents=True, exist_ok=True)
    ids = {json.loads(l)["id"] for l in open(a.ids)} if a.ids else None; nm = lambda r: f"{r['harness']}_{r['task']}_{r['seed']}_{r['rep']}"
    R = [r for r in map(json.loads, open(a.file)) if (nm(r) in ids if ids else r["harness"] == a.harness and r["rep"] < a.reps)]; a.n = len(R) if ids else a.n; R = [R[i] for i in np.random.default_rng(0).permutation(len(R))[:a.n]]           # a random draw, failures included
    with ProcessPoolExecutor(a.workers, mp.get_context("spawn"), init) as ex: X = list(ex.map(film, [(r, a.out, (360, 480), a.seconds) for r in R]))
    json.dump([dict(name=n, state=s, success=k) for n, s, k in X], open(Path(a.out) / "index.json", "w")); print(X)
