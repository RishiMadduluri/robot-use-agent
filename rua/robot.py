"""The robot side of the API: motion, gripping, sensing, checks and snapshots, over any SimBackend."""
from __future__ import annotations
import numpy as np
from . import perception, verify
from .sim.base import SimBackend

class OutOfTime(Exception): ...

class Robot:
    """All lengths in metres and angles in degrees, in the robot's base frame (+x forward, +y left, +z up)."""
    KI, IMAX = .10, np.deg2rad(8)
    def __init__(self, sim: SimBackend, budget_s=240.):
        self.sim, self.budget = sim, budget_s; self.stow_q = None
    def begin(self):                                                     # call after every sim.reset
        self.q = self.sim.proprio()[:5].copy(); self.gap = float(self.sim.proprio()[5]); self.i = np.zeros(5); self.used = 0.; self.log = []; self.snaps = {}; self.on_tick = None
    # ---------------------------------------------------------------- motion
    def _tick(self, q, gap):
        if self.used > self.budget: raise OutOfTime(f"the episode's {self.budget:.0f} s of robot time are used up")
        self.i = np.clip(self.i + self.KI * (q - self.sim.proprio()[:5]), -self.IMAX, self.IMAX) if self.used else self.i     # integral action against sag
        ff = self.sim.feedforward(q, (q - self.q) / self.sim.dt); self.sim.command(np.r_[q + self.i + ff, gap]); self.used += self.sim.dt; self.q, self.gap = q, gap
        if self.on_tick: self.on_tick()
    def _go(self, q1, speed):
        q0 = self.q.copy(); T = max(.25, np.abs(q1 - q0).max() / speed); n = int(np.ceil(T / self.sim.dt))
        for k in range(1, n + 1): u = k / n; self._tick(q0 + (q1 - q0) * u * u * (3 - 2 * u), self.gap)
    def _glide(self, q1, speed):                                              # constant-speed segment of a straight line
        q0 = self.q.copy(); n = max(1, int(np.ceil(np.abs(q1 - q0).max() / speed / self.sim.dt)))
        for k in range(1, n + 1): self._tick(q0 + (q1 - q0) * k / n, self.gap)
    def _settle(self, s=.3):
        for _ in range(int(s / self.sim.dt)): self._tick(self.q, self.gap)
    def _arrive(self, xyz, least, most=1.2):
        """Hold until the encoders say we are there, or give up."""
        self._settle(least); t = 0.; e = 9.
        while t < most and (e := float(np.linalg.norm(self.sim.fk(self.sim.proprio())[0] - xyz))) > .002: self._tick(self.q, self.gap); t += self.sim.dt
        return float(np.linalg.norm(self.sim.fk(self.sim.proprio())[0] - xyz)) * 1000
    def _yaws(self, yaw, sym): return [((yaw + k + 180) % 360) - 180 for k in ((0, 90, 180, 270) if sym else (0,))]
    def solve(self, xyz, yaw, sym=False):
        R = [(self.sim.ik(xyz, y, self.q), y) for y in self._yaws(yaw, sym)]; c = [r[1] * 1000 + r[2] * .3 + r[3] * .5 + .02 * np.rad2deg(np.abs(r[0] - self.q).max()) for r, _ in R]; k = int(np.argmin(c)); return R[k][0], R[k][1]
    def move(self, x, y, z, yaw=0., speed=1.2, line=False, settle=.25):
        """Tool centre to (x, y, z). line=True goes straight in space, for approaching and retreating."""
        (q, err, tilt, _), _y = self.solve((x, y, z), yaw)
        if err > .008: return self._note("move", dict(ok=False, code="UNREACHABLE", detail=f"({x:.3f}, {y:.3f}, {z:.3f}) is out of reach by {err*1000:.0f} mm", error_mm=round(err * 1000, 1), tilt_deg=round(tilt, 1)))
        if line:
            p0, _ = self.sim.fk(self.q); n = max(2, int(np.ceil(np.linalg.norm(np.array([x, y, z]) - p0) / .012)))
            for k in range(1, n + 1): qk = self.sim.ik(p0 + (np.array([x, y, z]) - p0) * k / n, yaw, self.q, near=True)[0]; self._glide(qk, speed)
        else: self._go(q, speed)
        e = self._arrive(np.array([x, y, z]), settle)
        return self._note("move", dict(ok=e < 12, code="" if e < 12 else "BLOCKED", detail="" if e < 12 else f"stopped {e:.0f} mm short: something is in the way", error_mm=round(e, 1), tilt_deg=round(tilt, 1)))
    def grip(self, gap, squeeze=.012, speed=.08):
        """Open or close the jaws to `gap` metres. Closing stops on contact, then keeps `squeeze` metres of extra closing."""
        gap = float(np.clip(gap, .007, .087)); g = self.gap if self.gap > self.sim.proprio()[5] else float(self.sim.proprio()[5])
        step = speed * self.sim.dt * (1 if gap > g else -1); stalled = 0
        while abs(gap - g) > abs(step):
            g += step; self._tick(self.q, g); lag = self.sim.proprio()[5] - g
            stalled = stalled + 1 if step < 0 and lag > .0065 else 0
            if stalled >= 3: self._tick(self.q, max(.007, float(self.sim.proprio()[5]) - squeeze)); break
        else: self._tick(self.q, gap)
        self._settle(.3); w = float(self.sim.proprio()[5]); return self._note("grip", dict(ok=True, code="", width=round(w, 4), holding=w - self.gap > .004))
    def stow(self):
        """Fold the arm back so the camera sees the whole table."""
        if self.stow_q is None: self.stow_q = self.sim.ik((.125, 0, .135), 0.)[0]
        p, _ = self.sim.fk(self.q)
        if p[2] < .10: r = self.sim.ik((p[0], p[1], .115), 0., self.q); r[1] < .02 and self._go(r[0], 1.2)
        self._go(self.stow_q, 1.6); self._settle(.2); return self._note("stow", dict(ok=True, code=""))
    def wait(self, s=.5): self._settle(min(float(s), 10)); return dict(ok=True, code="")
    def state(self): q = self.sim.proprio(); p, y = self.sim.fk(q); return dict(x=round(float(p[0]), 4), y=round(float(p[1]), 4), z=round(float(p[2]), 4), yaw=round(y, 1), gap=round(float(q[5]), 4), holding=bool(q[5] - self.gap > .004), time_left=round(self.budget - self.used, 1))
    # ---------------------------------------------------------------- sensing and checks
    def observe(self): return perception.detect(*self.sim.rgbd(), self.sim.table_z, self.sim.brick)
    def check(self, expr): ok, why = verify.evaluate(self.sim.truth(), expr); return self._note("check", dict(ok=ok, code="" if ok else "CHECK_FAILED", check=expr, detail=why))
    # ---------------------------------------------------------------- snapshots
    def save(self, name="s"): self.snaps[name] = (self.sim.save(), self.q.copy(), self.gap, self.i.copy()); return self._note("save", dict(ok=True, code="", name=name))
    def rollback(self, name="s"):
        if name not in self.snaps: return dict(ok=False, code="NO_SNAPSHOT", detail=f"no snapshot {name!r}; have {sorted(self.snaps)}")
        st, self.q, self.gap, i = self.snaps[name]; self.q, self.i = self.q.copy(), i.copy(); self.sim.load(st); return self._note("rollback", dict(ok=True, code="", name=name))
    def _note(self, op, r): self.log.append((round(self.used, 2), op, r)); return r
