"""The local task suite: sixteen tasks in four tiers. A seed fixes the layout, the hidden physics and any disturbance.

`dev` seeds are for tuning constants and collecting failure memories. `hidden` seeds are for reported numbers only and draw
from wider physics. `tune` seeds use that wider range on their own stream, for the optimizer. No two splits share a seed stream.
"""
from __future__ import annotations
import zlib
from dataclasses import dataclass, field, replace
import numpy as np
from .sim.base import SceneSpec, ObjectSpec, Physics, Event

BOWL = (.2485, -.2157)

@dataclass(frozen=True)
class Task:
    name: str
    tier: int
    text: str                              # exactly what the agent reads
    goal: tuple[str, ...]                  # what the grader checks; never shown to the agent
    build: object = field(repr=False, compare=False, default=None)

@dataclass
class Instance:
    task: Task; seed: int; split: str; scene: SceneSpec; goal: tuple[str, ...]

def _physics(g, split):
    if split == "dev": return Physics(friction=g.uniform(.8, 1.1), mass=.018 * g.uniform(.8, 1.3), gain=tuple(g.uniform(.95, 1.05, 5)), joint_bias=tuple(g.normal(0, .15, 5)), depth_noise=.001, cam_bias=tuple(g.normal(0, .001, 2)))
    return Physics(friction=g.uniform(.35, 1.2), mass=.018 * g.uniform(.6, 3.), gain=tuple(g.uniform(.8, 1.2, 5)), joint_bias=tuple(g.normal(0, .5, 5)), depth_noise=.002, cam_bias=tuple(g.normal(0, .0025, 2)))

def _spread(g, n, avoid=(), gap=.068, box=((.175, .30), (-.10, .13))):
    while True:
        P = []
        for _ in range(400):
            p = (g.uniform(*box[0]), g.uniform(*box[1]))
            if all(np.hypot(p[0] - q[0], p[1] - q[1]) > gap for q in [*P, *avoid]) and np.hypot(p[0] - BOWL[0], p[1] - BOWL[1]) > .11: P.append(p)
            if len(P) == n: return P

def _bricks(g, names, **kw): return [ObjectSpec(n, p, float(g.uniform(-45, 45))) for n, p in zip(names, _spread(g, len(names), **kw))]
def _plain(names, bowl=False, pad=None):
    def f(g): p = pad and (float(g.uniform(.2, .28)), float(g.uniform(-.07, .05))); return dict(objects=_bricks(g, names, avoid=[p] if p else []), bowl=BOWL if bowl else None, pad=p)
    return f
def _crowded(g):
    """Green in the middle with a brick 12-16 mm away on two sides."""
    c = np.array([g.uniform(.21, .26), g.uniform(-.02, .06)]); y = float(g.uniform(-20, 20)); a = np.deg2rad(y); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); k = g.choice([-1, 1])
    return dict(objects=[ObjectSpec("green", tuple(c), y), ObjectSpec("blue", tuple(c + u * k * (.032 + g.uniform(.012, .016))), y), ObjectSpec("yellow", tuple(c - u * k * (.032 + g.uniform(.012, .016))), y)], bowl=BOWL)
def _buried(g): o = _bricks(g, ("blue", "green")); return dict(objects=[o[0], ObjectSpec("yellow", o[0].xy, o[0].yaw + float(g.uniform(-8, 8)), on="blue"), o[1]], bowl=BOWL)
def _swap(g): return dict(objects=_bricks(g, ("green", "blue"), gap=.09))
def _moved(names, trig, target, **kw):
    def f(g):
        d = _plain(names, **kw)(g); t = next(o for o in d["objects"] if o.name == target); others = [o.xy for o in d["objects"] if o.name != target] + ([d["pad"]] if d["pad"] else [])
        while True:
            a = g.uniform(0, 2 * np.pi); r = g.uniform(.035, .05); q = (t.xy[0] + r * np.cos(a), t.xy[1] + r * np.sin(a))
            if .17 < q[0] < .31 and -.11 < q[1] < .14 and all(np.hypot(q[0] - x, q[1] - y) > .06 for x, y in others): return {**d, "events": [Event(trig, target, (q[0] - t.xy[0], q[1] - t.xy[1]), float(g.uniform(-30, 30)))]}
    return f

# Tier 4: faults a deployed robot meets and nobody announces. Added after tiers 1-3 saturated on dev seeds, before any hidden run.
def _fault(base, **ph): return lambda g: {**base(g), "fault": {k: f(g) for k, f in ph.items()}}
def _knock(g): a = g.uniform(0, 2 * np.pi); r = g.uniform(.05, .06); return (float(r * np.cos(a)), float(r * np.sin(a)))
def _far_bias(g): a = g.uniform(0, 2 * np.pi); r = g.uniform(.014, .020); return (float(r * np.cos(a)), float(r * np.sin(a)))
def _knocked(g):
    d = _plain(("green", "blue", "yellow"))(g); return {**d, "events": [Event("yellow", "blue", _knock(g), float(g.uniform(-40, 40)), fall=True)]}

T = [
    Task("lift", 1, "Pick up the green brick and hold it at least 5 cm above the table.", ("held(green, 40)",), _plain(("green", "blue"))),
    Task("bowl", 1, "Put the green brick in the red bowl.", ("in_bowl(green)",), _plain(("green", "blue"), bowl=True)),
    Task("pad", 1, "Put the blue brick on the white pad.", ("on_pad(blue)",), _plain(("green", "blue"), pad=True)),
    Task("stack", 2, "Stack the green brick on top of the blue brick.", ("on(green, blue)",), _plain(("green", "blue", "yellow"))),
    Task("sort", 2, "Put the green brick in the red bowl and the yellow brick on the white pad.", ("in_bowl(green)", "on_pad(yellow)"), _plain(("green", "yellow"), bowl=True, pad=True)),
    Task("crowded", 2, "Put the green brick in the red bowl. Do not move the blue or yellow brick by more than 1.5 cm.", ("in_bowl(green)", "still(blue)", "still(yellow)"), _crowded),
    Task("row", 2, "Line up the three bricks on the table in a straight row along the y axis at x = 0.24 m: green at y = -0.07, blue at y = 0.00, yellow at y = 0.07.", ("at(green, .24, -.07)", "at(blue, .24, 0)", "at(yellow, .24, .07)"), _plain(("green", "blue", "yellow"))),
    Task("tower", 3, "Build a tower of three bricks: green at the bottom, blue in the middle, yellow on top.", ("on(blue, green)", "on(yellow, blue)"), _plain(("green", "blue", "yellow"))),
    Task("buried", 3, "Put the blue brick in the red bowl. The yellow brick must end up stacked on the green brick.", ("in_bowl(blue)", "on(yellow, green)"), _buried),
    Task("swap", 3, "Swap the positions of the green and blue bricks.", ("swapped(green, blue)",), _swap),
    Task("moving_stack", 3, "Stack the green brick on top of the blue brick, then put the yellow brick on top of the green one. Someone may bump the table while you work.", ("on(green, blue)", "on(yellow, green)"), _moved(("green", "blue", "yellow"), "green", "blue")),
    Task("inspect_sort", 3, "Stack the blue brick on the yellow brick on the white pad, and put the green brick in the red bowl. Someone may bump the table while you work.", ("on_pad(yellow)", "on(blue, yellow)", "in_bowl(green)"), _moved(("green", "blue", "yellow"), "yellow", "blue", bowl=True, pad=True)),
    Task("shifted_camera", 4, "Stack the green brick on top of the blue brick. The overhead camera was knocked during transport and may no longer be calibrated.", ("on(green, blue)",), _fault(_plain(("green", "blue")), cam_bias=_far_bias)),
    Task("precise", 4, "Place the green brick with its centre within 4 mm of (0.240, 0.050) and the blue brick within 4 mm of (0.240, -0.050), both with their sides parallel to the x and y axes to within 4 degrees.", ("at(green, .24, .05, 4)", "yaw(green, 0, 4)", "at(blue, .24, -.05, 4)", "yaw(blue, 0, 4)"), _plain(("green", "blue"))),
    Task("knocked_tower", 4, "Build a tower of three bricks: green at the bottom, blue in the middle, yellow on top. Someone may knock it while you work.", ("on(blue, green)", "on(yellow, blue)"), _knocked),
    Task("heavy", 4, "Put the green brick on the white pad, then stack the blue brick on it. The bricks are heavy and oily, and the gripper is worn.", ("on_pad(green)", "on(blue, green)"), _fault(_plain(("green", "blue"), pad=True), mass=lambda g: float(g.uniform(.10, .16)), friction=lambda g: float(g.uniform(.25, .35)), grip=lambda g: float(g.uniform(.10, .18)))),
]
TASKS = {t.name: t for t in T}

def make(name: str, index: int, split: str = "dev") -> Instance:
    t = TASKS[name]; g = np.random.default_rng([zlib.crc32(name.encode()), index, dict(dev=11, tune=5077, hidden=90210)[split]]); d = t.build(g); scene = SceneSpec(d["objects"], d.get("bowl"), d.get("pad"), replace(_physics(g, split), **d.get("fault", {})), d.get("events", []))
    xy = {o.name: o.xy for o in scene.objects}; goal = []
    for e in t.goal:                                              # goals that refer to the starting layout become absolute
        if e.startswith("still("): n = e[6:-1]; goal.append(f"at({n}, {xy[n][0]:.4f}, {xy[n][1]:.4f}, 15)")
        elif e.startswith("swapped("): a, b = (s.strip() for s in e[8:-1].split(",")); goal += [f"at({a}, {xy[b][0]:.4f}, {xy[b][1]:.4f}, 20)", f"at({b}, {xy[a][0]:.4f}, {xy[a][1]:.4f}, 20)"]
        else: goal.append(e)
    return Instance(t, index, split, scene, tuple(goal))
