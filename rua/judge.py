"""How far can a vision model replace the grader?  Show it the final photo of logged episodes and compare its verdict with the grade.
python -m rua.judge runs/hidden_haiku.jsonl runs/hidden_haiku --n 40 --models claude-haiku-5-5,claude-opus-5-6"""
import argparse, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
from . import tasks
from .vlm import ask_image, verdict
from .stats import wilson
def main():
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("art"); a.add_argument("--n", type=int, default=40); a.add_argument("--models", default="claude-haiku-5-5"); a.add_argument("--out", default="runs/judge.jsonl"); a = a.parse_args()
    R = [r for r in map(json.loads, open(a.file)) if r["rep"] == 0 and (Path(a.art) / f"{r['harness']}_{r['task']}_{r['seed']}_{r['rep']}.jpg").exists()]; rng = np.random.default_rng(0); pick = []
    for s in (True, False): X = [r for r in R if r["success"] == s]; pick += [X[i] for i in rng.permutation(len(X))[:a.n]]           # equal numbers of solved and failed episodes
    out = Path(a.out); have = {(j["model"], j["id"]) for j in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    def one(j):
        m, r = j; i = f"{r['harness']}_{r['task']}_{r['seed']}_{r['rep']}"; im = cv2.imread(str(Path(a.art) / f"{i}.jpg"))[..., ::-1]
        try: t, c = ask_image(im, f"The robot was told: \"{tasks.TASKS[r['task']].text}\" The robot has stopped. Is the task finished correctly in this photo?", m)
        except Exception as e: print("skipped", i, e); return None                                                                   # a service failure is not a verdict
        return dict(model=m, id=i, task=r["task"], tier=r["tier"], truth=r["success"], verdict=verdict(t), text=t, cost=c)
    J = [(m, r) for m in a.models.split(",") for r in pick if (m, f"{r['harness']}_{r['task']}_{r['seed']}_{r['rep']}") not in have]
    with ThreadPoolExecutor(4) as ex, out.open("a") as f:
        for x in ex.map(one, J):
            if x: f.write(json.dumps(x) + "\n"); f.flush()
    A = [json.loads(l) for l in out.open()]; S = {}
    for m in a.models.split(","):
        X = [x for x in A if x["model"] == m]; P, N = [x for x in X if x["truth"]], [x for x in X if not x["truth"]]; tp, fp = sum(x["verdict"] is True for x in P), sum(x["verdict"] is True for x in N); uns = sum(x["verdict"] is None for x in X)
        S[m] = dict(solved=len(P), failed=len(N), said_yes_when_solved=tp, said_yes_when_failed=fp, unsure=uns, hit_ci=wilson(tp, len(P)), false_yes_ci=wilson(fp, len(N)), balanced_accuracy=(tp / len(P) + sum(x["verdict"] is False for x in N) / len(N)) / 2, cost=sum(x["cost"] for x in X)); print(m, S[m])
    Path("results/vlm.json").write_text(json.dumps(S, indent=1, default=float))
if __name__ == "__main__": main()
