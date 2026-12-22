"""Light meshes for the browser replay.  blender -b -P blender/lite.py -- blender/hero.npz web/lite.npz"""
import bpy, sys
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; D = np.load(a[0]); out = {}; tot = 0
for i, n in enumerate(D["names"]):
    me = bpy.data.meshes.new("m"); me.from_pydata(D[f"v{i}"].tolist(), [], D[f"f{i}"].tolist()); me.validate(); o = bpy.data.objects.new("m", me); bpy.context.scene.collection.objects.link(o); w = o.modifiers.new("w", "WELD"); w.merge_threshold = 1e-5; nf = len(me.polygons); goal = 2600 if "|brick|" not in str(n) else 99999
    if nf > goal: d = o.modifiers.new("d", "DECIMATE"); d.ratio = goal / nf
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.array([v.co[:] for v in e.vertices], np.float32); F = np.array([t.vertices[:] for t in e.loop_triangles], np.uint16); out[f"v{i}"], out[f"f{i}"] = V, F; tot += len(F)
np.savez(a[1], **out); print("LITE", tot)
