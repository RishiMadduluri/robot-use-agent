"""Many recorded episodes -> one file for blender/farm.py, each squeezed into the same number of frames.  python blender/export_farm.py renders/farm 150"""
import json, sys; sys.path.insert(0, ".")
import mujoco, numpy as np
from pathlib import Path
from rua.sim.so101 import SO101
D, N = Path(sys.argv[1]), int(sys.argv[2]); I = json.loads((D / "index.json").read_text()); b = SO101(); m, d = b.nom, b.kd
G = [g for g in range(m.ngeom) if m.geom_group[g] in (1, 2) and m.geom_type[g] in (6, 7)]; P, Q = np.zeros((len(I), N, len(G), 3), np.float32), np.zeros((len(I), N, len(G), 4), np.float32); out = {}
for j, e in enumerate(I):
    T = np.load(D / f"{e['name']}.npz")["trace"]
    for k, t in enumerate(np.linspace(0, len(T) - 1, N - 25).astype(int).tolist() + [len(T) - 1] * 25):
        d.qpos[:] = T[t][:m.nq]; d.mocap_pos[:] = T[t][m.nq:].reshape(-1, 3); mujoco.mj_kinematics(m, d)
        for i, g in enumerate(G): P[j, k, i] = d.geom_xpos[g]; o = np.zeros(4); mujoco.mju_mat2Quat(o, d.geom_xmat[g]); Q[j, k, i] = o
for i, g in enumerate(G):
    if m.geom_type[g] == 7: k = m.geom_dataid[g]; a, n, f, fn = m.mesh_vertadr[k], m.mesh_vertnum[k], m.mesh_faceadr[k], m.mesh_facenum[k]; out[f"v{i}"], out[f"f{i}"] = m.mesh_vert[a:a + n], m.mesh_face[f:f + fn]
    else: s = m.geom_size[g]; out[f"v{i}"] = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s; out[f"f{i}"] = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
from rua.sim.so101 import tw
np.savez_compressed("blender/farm.npz", pos=P, quat=Q, mats=[m.mat(m.geom_matid[g]).name for g in G], names=[m.body(m.geom_bodyid[g]).name + "|" + (m.mesh(m.geom_dataid[g]).name if m.geom_type[g] == 7 else "box") for g in G], ok=[e["success"] for e in I], table=tw.TABLE, **out); print(P.shape, sum(e["success"] for e in I))
