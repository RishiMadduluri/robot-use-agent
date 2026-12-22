"""Recorded episode -> part meshes and per-frame transforms that Blender can load.  python blender/export.py <trace.npz> <out.npz>"""
import sys; sys.path.insert(0, ".")
import mujoco, numpy as np
from rua.sim.so101 import SO101, tw
b = SO101(); m, d = b.nom, b.kd; Q = np.load(sys.argv[1])["trace"]; parts = []
for g in range(m.ngeom):
    if m.geom_group[g] not in (1, 2): continue
    mat = m.mat(m.geom_matid[g]).name if m.geom_matid[g] >= 0 else ""; name = m.body(m.geom_bodyid[g]).name
    if m.geom_type[g] == 7: k = m.geom_dataid[g]; a, n, f, fn = m.mesh_vertadr[k], m.mesh_vertnum[k], m.mesh_faceadr[k], m.mesh_facenum[k]; V, F, mesh = m.mesh_vert[a:a + n].copy(), m.mesh_face[f:f + fn].copy(), m.mesh(k).name
    elif m.geom_type[g] == 6: s = m.geom_size[g]; V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s; F = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]); mesh = "box"
    else: continue
    parts.append(dict(name=f"{name}|{mesh}|{g}", mat=mat, V=V, F=F, g=g))
P, W = np.zeros((len(Q), len(parts), 3), np.float32), np.zeros((len(Q), len(parts), 4), np.float32)
for t, q in enumerate(Q):
    d.qpos[:] = q[:m.nq]; d.mocap_pos[:] = q[m.nq:].reshape(-1, 3); mujoco.mj_kinematics(m, d)
    for i, p in enumerate(parts): P[t, i] = d.geom_xpos[p["g"]]; o = np.zeros(4); mujoco.mju_mat2Quat(o, d.geom_xmat[p["g"]]); W[t, i] = o
keep = [i for i in range(len(parts)) if np.abs(P[:, i, :2]).max() < 1.]                       # drop bricks parked off the table
np.savez_compressed(sys.argv[2], pos=P[:, keep], quat=W[:, keep], names=[parts[i]["name"] for i in keep], mats=[parts[i]["mat"] for i in keep], table=tw.TABLE, **{f"v{k}": parts[i]["V"] for k, i in enumerate(keep)}, **{f"f{k}": parts[i]["F"] for k, i in enumerate(keep)}); print(sys.argv[2], P[:, keep].shape)
