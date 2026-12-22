"""Programmatic checks over simulator state. Used by the verifier (during an episode) and, separately, by the grader."""
import re
import numpy as np
from .sim.base import Truth

def _up(t, n): w, x, y, z = t.quat[n]; return 1 - 2 * (x * x + y * y)                 # world-z part of the brick's own z axis
def _yaw(t, n): w, x, y, z = t.quat[n]; return np.rad2deg(np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
def _d(a, b): return float(np.hypot(a[0] - b[0], a[1] - b[1]))
def _need(t, *names):
    for n in names:
        if n not in t.pos: raise ValueError(f"no object '{n}' in this scene (have {sorted(t.pos)})")

def on(t, a, b):
    _need(t, a, b); dz = t.pos[a][2] - t.pos[b][2] - t.brick; dxy = _d(t.pos[a], t.pos[b])
    return dxy < .016 and abs(dz) < .006 and not t.touching_gripper[a], f"{a} is {dxy*1000:.0f} mm off {b}'s centre (dx {(t.pos[a][0]-t.pos[b][0])*1000:+.0f}, dy {(t.pos[a][1]-t.pos[b][1])*1000:+.0f} mm), height error {dz*1000:.0f} mm" + (", still touching the gripper" if t.touching_gripper[a] else "")
def in_bowl(t, a):
    _need(t, a)
    if t.bowl is None: raise ValueError("there is no bowl in this scene")
    d = _d(t.pos[a], t.bowl); z = t.pos[a][2] - t.table_z
    return d < t.bowl_radius - .008 and z < t.bowl_height + .035 and not t.touching_gripper[a], f"{a} is {d*1000:.0f} mm from the bowl centre at height {z*1000:.0f} mm" + (", still touching the gripper" if t.touching_gripper[a] else "")
def at(t, a, x, y, tol=15.):
    _need(t, a); d = _d(t.pos[a], (x, y)) * 1000; h = (t.pos[a][2] - t.table_z - t.brick / 2) * 1000
    return d < tol and abs(h) < 6 and not t.touching_gripper[a], f"{a} is {d:.1f} mm from ({x:.3f}, {y:.3f}) (dx {(t.pos[a][0]-x)*1000:+.1f}, dy {(t.pos[a][1]-y)*1000:+.1f} mm), {h:.0f} mm above the table" + (", still touching the gripper" if t.touching_gripper[a] else "")
def on_pad(t, a, tol=15.):
    if t.pad is None: raise ValueError("there is no pad in this scene")
    return at(t, a, *t.pad, tol)
def held(t, a, height=40.):
    _need(t, a); h = (t.pos[a][2] - t.table_z - t.brick / 2) * 1000; return t.touching_gripper[a] and h > height, f"{a} is {h:.0f} mm above the table, {'in' if t.touching_gripper[a] else 'not in'} the gripper"
def yaw(t, a, deg, tol=8.):
    _need(t, a); e = (_yaw(t, a) - deg + 45) % 90 - 45; return abs(e) < tol, f"{a}'s yaw is off by {e:+.1f} deg"
def upright(t, a): _need(t, a); return _up(t, a) > .97, f"{a} is tilted {np.rad2deg(np.arccos(np.clip(_up(t, a), -1, 1))):.0f} deg"

CHECKS = dict(on=on, in_bowl=in_bowl, at=at, on_pad=on_pad, held=held, yaw=yaw, upright=upright)

def evaluate(truth: Truth, expr: str) -> tuple[bool, str]:
    """'on(blue, green)' -> (passed, measured evidence)."""
    m = re.fullmatch(r"\s*(\w+)\(([^()]*)\)\s*", expr)
    if not m or m[1] not in CHECKS: raise ValueError(f"unknown check {expr!r}; use one of {', '.join(CHECKS)}")
    args = [x.strip().strip("'\"") for x in m[2].split(",") if x.strip()]; args = [float(x) if re.fullmatch(r"[-+]?\d*\.?\d+(e-?\d+)?", x) else x for x in args]
    try: ok, why = CHECKS[m[1]](truth, *args)
    except TypeError as e: raise ValueError(f"bad arguments in {expr!r}: {e}") from None
    return bool(ok), why
