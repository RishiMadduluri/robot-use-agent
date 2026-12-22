"""MuJoCo backend: the calibrated SO-101 twin with several bricks, a bowl and a pad."""
from __future__ import annotations
import sys
from pathlib import Path
import mujoco, numpy as np
from .base import SceneSpec, Truth, COLORS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vendor" / "so101_twin"))
from twin import scene as tw  # noqa: E402  (vendored, unmodified)

RGB = dict(green=(.03, .55, .25), blue=(.04, .20, .75), yellow=(.95, .72, .03), orange=(.95, .33, .02))
SIG = int(mujoco.mjtState.mjSTATE_INTEGRATION)
TOOL_Z = -0.0955                                   # grasp centre along the gripper axis, gripper frame
PARK = (3.0, 3.0)                                  # unused bodies wait far off the table
HOME = np.array([0.0, -101.3, 94.3, 57.2, 0.0])    # the twin's rest pose (deg, LeRobot units), pan and roll centred

def _build():
    """The twin's own scene, with the brick replicated in four colours, a pad and an RGB-D camera."""
    s = mujoco.MjSpec.from_file(str(tw.ROOT / "assets/so101/so101.xml")); s.compiler.meshdir = str(tw.ROOT / "assets/so101/assets"); s.option.timestep = 1 / (tw.FPS * tw.SUB)
    G = mujoco.mjtGeom
    for mat in s.materials: mat.rgba = [.035, .035, .038, 1]; mat.specular = .35; mat.shininess = .35
    v = s.visual; v.global_.offwidth, v.global_.offheight = 1920, 1080; v.quality.shadowsize = 4096; v.map.znear = .004
    v.headlight.ambient = [.42] * 3; v.headlight.diffuse = [.12] * 3; v.headlight.specular = [0] * 3
    w = s.worldbody
    s.add_texture(name="room", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT, rgb1=[.80, .81, .84], rgb2=[.62, .60, .58], width=64, height=384)
    for n in ("front", "wrist"):
        s.add_texture(name="table_" + n, type=mujoco.mjtTexture.mjTEXTURE_2D, file=str(tw.ROOT / f"assets/table_{n}.png"))
        mt = s.add_material(name="table_" + n, specular=0. if n == "front" else .3, shininess=.5); mt.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "table_" + n
    s.add_material(name="red", rgba=[.72, .03, .035, 1], specular=.8, shininess=.85); s.add_material(name="pad", rgba=[.9, .9, .9, 1], specular=.1)
    for c in COLORS: s.add_material(name=c, rgba=[*RGB[c], 1], specular=.4, shininess=.5)
    T = tw.TABLE; look = dict(contype=0, conaffinity=0, mass=0)
    w.add_geom(name="table", type=G.mjGEOM_BOX, size=[.60, .60, .02], pos=[.20, -.15, T - .02], group=3, friction=[.6, .005, .0001])
    w.add_geom(name="table_front", type=G.mjGEOM_BOX, size=[.60, .60, .02], pos=[.20, -.15, T - .02], material="table_front", group=0, **look)
    w.add_geom(name="table_plain", type=G.mjGEOM_BOX, size=[.60, .60, .02], pos=[.20, -.15, T - .02], rgba=[.17, .17, .18, 1], group=4, **look)
    # what only the wrist camera sees; the learned policy needs it to look like its training data
    import json
    J = json.loads((tw.ROOT / "results/table.json").read_text()); c, e, i = (np.array(J[k]) for k in ("corner", "edge", "inward")); a = np.arctan2(e[1], e[0]); qz = [np.cos(a / 2), 0, 0, np.sin(a / 2)]; mid = c + e * .75 + i * .45
    w.add_geom(name="table_wrist", type=G.mjGEOM_BOX, size=[.75, .45, .02], pos=[*mid, T - .02], quat=qz, material="table_wrist", group=5, **look)
    w.add_geom(name="floor_wrist", type=G.mjGEOM_BOX, size=[1.6, 1.6, .01], pos=[*(c - e * .9), T - .72], quat=qz, rgba=[.74, .75, .78, 1], group=5, **look)
    w.add_geom(name="wood_wrist", type=G.mjGEOM_BOX, size=[1.2, .8, .01], pos=[*(c + e * .9 - i * .86), T - .45], quat=qz, rgba=[.42, .25, .14, 1], group=5, **look)
    w.add_light(name="key", pos=[.42, -.12, 1.1], dir=[-.12, 0, -1], diffuse=[.55, .53, .5], specular=[.4] * 3, castshadow=True, type=mujoco.mjtLightType.mjLIGHT_SPOT, cutoff=70, exponent=2)
    w.add_light(name="fill", pos=[-.3, -.5, 1.2], dir=[.4, .3, -1], diffuse=[.2, .2, .22], castshadow=False)
    # bowl: same visual mesh and contact rings as the twin, on a mocap body so each scene can move or remove it
    b = w.add_body(name="bowl", pos=[tw.BOWL["x"], tw.BOWL["y"], T], mocap=True); tw.add_mesh(s, "bowl", *tw.lathe(tw.bowl_profile(), 96)); b.add_geom(type=G.mjGEOM_MESH, meshname="bowl", material="red", group=1, **look)
    R, H = tw.BOWL["rim_radius"], tw.BOWL["rim_height"]; n = 20; wall = [(.031, .004), (.046, .013), (.057, .027), (R - .0012, H)]
    b.add_geom(name="bowl_floor", type=G.mjGEOM_CYLINDER, size=[.034, .003, 0], pos=[0, 0, .003], group=3, friction=[.35, .005, .0001])
    for (r0, z0), (r1, z1) in zip(wall[:-1], wall[1:]):
        t = np.arctan2(z1 - z0, r1 - r0); L = np.hypot(r1 - r0, z1 - z0) / 2 + .001
        for a in np.arange(n) * 2 * np.pi / n:
            q, q2, o = np.zeros(4), np.zeros(4), np.zeros(4); mujoco.mju_axisAngle2Quat(q, np.array([0, 0, 1.]), a); mujoco.mju_axisAngle2Quat(q2, np.array([0, 1., 0]), -t); mujoco.mju_mulQuat(o, q, q2)
            b.add_geom(type=G.mjGEOM_BOX, size=[L, r1 * np.tan(np.pi / n) + .0005, .0012], pos=[(r0 + r1) / 2 * np.cos(a), (r0 + r1) / 2 * np.sin(a), (z0 + z1) / 2], quat=o, group=3, friction=[.35, .005, .0001])
    p = w.add_body(name="pad", pos=[*PARK, T], mocap=True); p.add_geom(type=G.mjGEOM_BOX, size=[.027, .027, .0006], pos=[0, 0, .0004], material="pad", group=1, **look)
    tw.add_mesh(s, "brick", *tw.brick_mesh()); h = tw.BRICK / 2
    for k, col in enumerate(COLORS):
        k = w.add_body(name=col, pos=[PARK[0] + .1 * k, PARK[1], T + h]); k.add_freejoint(name=col)
        k.add_geom(type=G.mjGEOM_MESH, meshname="brick", material=col, contype=0, conaffinity=0, group=1, mass=0)
        k.add_geom(name=col, type=G.mjGEOM_BOX, size=[h] * 3, mass=.018, group=3, friction=[1., .005, .0001], condim=4)
    w.add_geom(name="park", type=G.mjGEOM_BOX, size=[.5, .5, .02], pos=[*PARK, T - .02], group=3)
    # a fixed RGB-D camera above and in front of the table: an addition, the real rig has two RGB cameras
    w.add_camera(name="rgbd", pos=[.245, -.045, .62], quat=[np.sqrt(.5), 0, 0, -np.sqrt(.5)], fovy=48)
    F = tw.FRONT; pp = np.array(F["p"]); rv = pp[:3]; an = np.linalg.norm(rv); q, M = np.zeros(4), np.zeros(9); mujoco.mju_axisAngle2Quat(q, rv / an, an); mujoco.mju_quat2Mat(M, q); mujoco.mju_mat2Quat(q, (M.reshape(3, 3).T @ np.diag([1., -1, -1])).ravel())
    w.add_camera(name="front", pos=F["center"], quat=q, fovy=F["fovy"])
    m = s.compile(); tip = (m.geom_group == 4) & (np.arange(m.ngeom) != m.geom('table_plain').id); m.geom_rgba[tip, 3] = 0; c = m.camera("wrist_cam").id; W = tw.WRIST; m.cam_pos[c] = W["pos"]; m.cam_quat[c] = W["quat"]; m.cam_fovy[c] = W["fovy"]; tw.set_servo(m)
    return m

# jaw gap (m) <-> gripper joint angle, tabulated from the model's own geometry
def _gap_table(m, d):
    a = np.linspace(-.12, 1.05, 60); g = []
    for x in a: d.qpos[5] = x; mujoco.mj_kinematics(m, d); R = d.xmat[m.body("gripper").id].reshape(3, 3); g.append((R.T @ (d.geom("moving_jaw_box2").xpos - d.geom("fixed_jaw_box4").xpos))[0] - .002)
    return a, np.array(g)

class SO101:
    name = "so101-mujoco"
    dt = 1 / tw.FPS
    table_z = tw.TABLE
    brick = tw.BRICK
    def __init__(self):
        self.m = _build(); self.d = mujoco.MjData(self.m); self.nom = _build(); self.kd = mujoco.MjData(self.nom); self.ffd = mujoco.MjData(self.nom); self.vd = mujoco.MjData(self.m); self.ffb = np.zeros(self.nom.nv); self.kg = self.nom.body("gripper").id
        self.lo, self.hi = self.nom.jnt_range[:5, 0].copy() + .02, self.nom.jnt_range[:5, 1].copy() - .02
        self.home = tw.to_sim(np.r_[HOME, 0])[:5]; self.ang, self.gap = _gap_table(self.nom, self.kd); self.r = {}; self.trace = None
        self.base = {k: getattr(self.m, k).copy() for k in ("geom_friction", "body_mass", "body_inertia", "actuator_gainprm", "actuator_biasprm", "actuator_forcerange")}
        self.pads = [g for g in range(self.m.ngeom) if self.m.geom_priority[g] == 1]
        self.gid = {c: self.m.body(c).id for c in COLORS}; self.jaw = {self.m.body("gripper").id, self.m.body("moving_jaw_so101_v1").id}
    def _jaw(self, gap): return float(np.interp(gap, self.gap, self.ang))
    # ---------------------------------------------------------------- lifecycle
    def reset(self, scene: SceneSpec, seed: int):
        m, d = self.m, self.d; self.scene = scene; self.rng = np.random.default_rng(seed); ph = scene.physics
        for k, x in self.base.items(): getattr(m, k)[:] = x
        for c in COLORS: g = m.geom(c).id; m.geom_friction[g, 0] = ph.friction; f = ph.mass / .018; m.body_mass[self.gid[c]] *= f; m.body_inertia[self.gid[c]] *= f
        for g in self.pads: m.geom_friction[g, 0] = ph.friction              # jaw pads have contact priority, so they carry the friction
        mujoco.mj_setConst(m, self.ffd)                                          # derived inertias must follow the new masses
        gain = np.array(ph.gain); m.actuator_gainprm[:5, 0] *= gain; m.actuator_biasprm[:5, 1] *= gain; m.actuator_forcerange[5] *= ph.grip; self.bias = np.deg2rad(ph.joint_bias)
        mujoco.mj_resetData(m, d); d.qpos[:5] = self.home; d.qpos[5] = self._jaw(.02); d.ctrl[:] = d.qpos[:6]
        d.mocap_pos[m.body("bowl").mocapid[0]] = [*(scene.bowl or (PARK[0], PARK[1] + 1)), tw.TABLE]; d.mocap_pos[m.body("pad").mocapid[0]] = [*(scene.pad or (PARK[0], PARK[1] + 2)), tw.TABLE]
        z = {}
        for o in scene.objects: z[o.name] = z[o.on] + tw.BRICK if o.on else tw.TABLE + tw.BRICK / 2; self._place(o.name, *o.xy, o.yaw, z[o.name])
        self.queue = [d.ctrl.copy()] * 4; self.fired = []; self.lifted = set(); self.names = [o.name for o in scene.objects]; mujoco.mj_forward(m, d); self.ticks = 0
        for _ in range(8): self.command(np.r_[self.home + self.bias, .02])
        self.ticks = 0
    def _place(self, name, x, y, yaw, z):
        a = self.m.joint(name).qposadr[0]; h = np.deg2rad(yaw) / 2; self.d.qpos[a:a + 7] = [x, y, z, np.cos(h), 0, 0, np.sin(h)]; v = self.m.joint(name).dofadr[0]; self.d.qvel[v:v + 6] = 0
    # ---------------------------------------------------------------- control
    def command(self, q):
        m, d = self.m, self.d; u = np.r_[np.clip(np.asarray(q[:5]) - self.bias, self.lo - .1, self.hi + .1), self._jaw(q[5])]; self.queue = self.queue[-3:] + [u]; lag = tw.SYS["delay"] * tw.FPS
        for k in range(tw.SUB): d.ctrl[:] = self.queue[len(self.queue) - 1 + min(0, int(np.floor(k / tw.SUB - lag)))]; mujoco.mj_step(m, d)
        self.ticks += 1; self._events()
        if self.trace is not None: self.trace.append(np.r_[d.qpos.copy(), d.mocap_pos.ravel()])
    def _events(self):

        for i, e in enumerate(self.scene.events):
            if i in self.fired: continue
            if self.d.xpos[self.gid[e.trigger], 2] > tw.TABLE + tw.BRICK / 2 + .03:
                p = self.d.xpos[self.gid[e.target]]; self._place(e.target, p[0] + e.dxy[0], p[1] + e.dxy[1], np.rad2deg(self.yaw(e.target)) + e.dyaw, tw.TABLE + tw.BRICK / 2 + .001 if e.fall else p[2] + .0005); self.fired.append(i); mujoco.mj_kinematics(self.m, self.d)

    def yaw(self, n): R = self.d.xmat[self.gid[n]].reshape(3, 3); return float(np.arctan2(R[1, 0], R[0, 0]))
    def proprio(self): q = self.d.qpos; return np.r_[q[:5] + self.bias, np.interp(q[5], self.ang, self.gap)]
    # ---------------------------------------------------------------- kinematics (nominal model: it does not know the hidden physics)
    def _tool(self, half): return np.array([-.008 + half, 0, TOOL_Z])
    def fk(self, q, half=.016):
        self.kd.qpos[:5] = q[:5]; mujoco.mj_kinematics(self.nom, self.kd); R = self.kd.xmat[self.kg].reshape(3, 3); return self.kd.xpos[self.kg] + R @ self._tool(half), float(np.rad2deg(np.arctan2(R[1, 0], R[0, 0])))
    def ik(self, xyz, yaw, seed_q=None, half=.016, near=False):
        """Prioritised inverse kinematics: position first, then a vertical approach and jaw yaw (degrees)."""
        m, d, g = self.nom, self.kd, self.kg; xyz = np.asarray(xyz, float); ya = np.deg2rad(yaw); want_x = np.array([np.cos(ya), np.sin(ya), 0]); best = None; pan = -np.arctan2(xyz[1], xyz[0] - .0388)
        seeds = ([np.asarray(seed_q[:5], float)] if seed_q is not None else []) + [np.array([pan, a, b, c, r]) for a, b, c in ((-.3, .3, 1.4), (.3, -.2, 1.0), (-.9, .9, .6)) for r in (-1.2, 0., 1.2)]
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        for q in seeds:
            q = np.clip(q, self.lo, self.hi)
            for _ in range(80):
                d.qpos[:5] = q; mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d); R = d.xmat[g].reshape(3, 3); p = d.xpos[g] + R @ self._tool(half); mujoco.mj_jac(m, d, jp, jr, p, g)
                ez, ex = np.cross(R[:, 2], [0, 0, 1.]), np.cross(R[:, 0], want_x); Jp = jp[:, :5]; Jr = np.r_[jr[:, :5], .5 * jr[2:3, :5]]; er = np.r_[ez, .5 * ex[2]]
                free = np.ones(5)
                for _k in range(3):                                          # joints at a limit are frozen and the step is solved again
                    Jpf, Jrf = Jp * free, Jr * free; P = Jpf.T @ np.linalg.inv(Jpf @ Jpf.T + 1e-6 * np.eye(3)); N = np.diag(free) - P @ Jpf; dp = P @ (xyz - p); A = Jrf @ N
                    dq = dp + N @ A.T @ np.linalg.solve(A @ A.T + 1e-3 * np.eye(4), er - Jrf @ dp); stuck = ((q <= self.lo + 1e-9) & (dq < 0)) | ((q >= self.hi - 1e-9) & (dq > 0))
                    if not (stuck & (free > 0)).any(): break
                    free[stuck] = 0
                n = np.abs(dq).max(); q = np.clip(q + dq * min(1, .25 / max(n, 1e-9)), self.lo, self.hi)
                if n < 1e-5: break
            d.qpos[:5] = q; mujoco.mj_kinematics(m, d); R = d.xmat[g].reshape(3, 3); p = d.xpos[g] + R @ self._tool(half); err = float(np.linalg.norm(xyz - p)); tilt = float(np.rad2deg(np.arccos(np.clip(R[2, 2], -1, 1)))); ye = float(np.rad2deg(np.arcsin(np.clip(abs(np.cross(R[:, 0], want_x)[2]), 0, 1)))) if R[:, 0] @ want_x > 0 else 90.
            cost = err * 1000 + tilt * .3 + ye * .3
            if best is None or cost < best[0]: best = (cost, q.copy(), err, tilt, ye)
            if cost < .5 or (near and err < 1e-3): break                         # near: stay on the current branch
        return best[1], best[2], best[3], best[4]
    def feedforward(self, q, qd):
        """Servo offset (rad) that cancels gravity and viscous lag, from the nominal model."""
        d = self.ffd; d.qpos[:5] = q; mujoco.mj_kinematics(self.nom, d); mujoco.mj_comPos(self.nom, d); mujoco.mj_crb(self.nom, d); mujoco.mj_comVel(self.nom, d); d.qvel[:] = 0; mujoco.mj_rne(self.nom, d, 0, self.ffb)
        return (self.ffb[:5] + self.nom.dof_damping[:5] * qd) / self.nom.actuator_gainprm[:5, 0]
    # ---------------------------------------------------------------- sensing
    def _renderer(self, size):
        if size not in self.r: self.r[size] = mujoco.Renderer(self.m, *size)
        return self.r[size]
    def _opt(self, groups): o = mujoco.MjvOption(); o.geomgroup[:] = 0; o.geomgroup[list(groups)] = 1; return o
    def rgbd(self):
        r = self._renderer((480, 640)); o = self._opt((1, 2, 4)); r.update_scene(self.d, "rgbd", o); rgb = r.render().copy(); r.enable_depth_rendering(); r.update_scene(self.d, "rgbd", o); dep = r.render().copy(); r.disable_depth_rendering()
        dep += self.rng.normal(0, self.scene.physics.depth_noise, dep.shape).astype(np.float32); c = self.nom.camera("rgbd"); f = 240 / np.tan(np.deg2rad(c.fovy[0]) / 2); R = np.zeros(9); mujoco.mju_quat2Mat(R, c.quat)
        return rgb, dep, dict(f=f, cx=319.5, cy=239.5, R=R.reshape(3, 3), t=c.pos + np.r_[self.scene.physics.cam_bias, 0])
    def render(self, camera="front", size=(480, 640)):
        r = self._renderer(size); r.update_scene(self.d, camera, self._opt((1, 2, 5) if camera == "wrist_cam" else (0, 1, 2))); return r.render().copy()
    # ---------------------------------------------------------------- the learned policy's own interface (LeRobot units, real camera look)
    def policy_obs(self, hist, lag=3):
        """State and both images as the ACT policy saw them on the real arm. `hist` is a list of past qpos."""
        import cv2
        v = self.vd; v.qpos[:] = hist[-1 - min(lag, len(hist) - 1)]; v.mocap_pos[:] = self.d.mocap_pos; mujoco.mj_forward(self.m, v); out = []
        for cam, g, scale, gam in (("front", (0, 1, 2), .93, 1.03), ("wrist_cam", (1, 2, 5), 1., 1.25)):
            r = self._renderer((480, 640)); r.update_scene(v, cam, self._opt(g)); x = np.clip(r.render().astype(np.float32) * scale / 255, 0, 1) ** gam; x = cv2.GaussianBlur(x, (0, 0), .7) * 255; out.append(np.clip(x + self.rng.normal(0, 1.5, x.shape), 0, 255).astype(np.uint8))
        return tw.to_real(self.d.qpos[:6]).astype(np.float32), out[0], out[1]
    def policy_action(self, a): q = tw.to_sim(a); return q[:5], float(np.interp(q[5], self.ang, self.gap))
    # ---------------------------------------------------------------- state
    def save(self): s = np.empty(mujoco.mj_stateSize(self.m, SIG)); mujoco.mj_getState(self.m, self.d, s, SIG); return s, [x.copy() for x in self.queue], list(self.fired)
    def load(self, st): mujoco.mj_setState(self.m, self.d, st[0], SIG); mujoco.mj_forward(self.m, self.d); self.queue = [x.copy() for x in st[1]]; self.fired = list(st[2])
    def truth(self):
        m, d = self.m, self.d; touch = {n: False for n in self.names}
        for c in d.contact[:d.ncon]:
            a, b = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            for n in self.names:
                if (a == self.gid[n] and b in self.jaw) or (b == self.gid[n] and a in self.jaw): touch[n] = True
        return Truth({n: d.xpos[self.gid[n]].copy() for n in self.names}, {n: d.xquat[self.gid[n]].copy() for n in self.names}, {n: float(np.linalg.norm(d.qvel[(v := m.joint(n).dofadr[0]):v + 3])) for n in self.names}, touch, self.scene.bowl, self.scene.pad, tw.TABLE, tw.BRICK, tw.BOWL["rim_radius"], tw.BOWL["rim_height"])
