"""Intervals and reliability metrics. The unit of resampling is a (task, seed) cell, because repeats of a cell are not independent."""
from math import comb, sqrt
import numpy as np

def wilson(k, n, z=1.96):
    if n == 0: return (0., 1.)
    p = k / n; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return max(0., c - h), min(1., c + h)
def pass_k(cells, k):
    """Mean over cells of the unbiased chance that k fresh tries all succeed, C(s, k) / C(n, k)."""
    return float(np.mean([comb(int(sum(c)), k) / comb(len(c), k) for c in cells if len(c) >= k]))
def cluster_bootstrap(cells, stat, n=4000, seed=0):
    cells = list(cells); u = {stat([c]) for c in cells}
    if u in ({0.}, {1.}): return wilson(len(cells) if u == {1.} else 0, len(cells))      # resampling identical cells would claim certainty
    g = np.random.default_rng(seed); v = [stat([cells[i] for i in g.integers(0, len(cells), len(cells))]) for _ in range(n)]; return tuple(np.nanpercentile(v, [2.5, 97.5]))
def paired_diff(a, b, n=4000, seed=0):
    """Mean difference b - a over matched cells, with a bootstrap interval."""
    d = np.array([np.mean(y) - np.mean(x) for x, y in zip(a, b)]); g = np.random.default_rng(seed); return float(d.mean()), tuple(np.percentile([d[g.integers(0, len(d), len(d))].mean() for _ in range(n)], [2.5, 97.5]))
