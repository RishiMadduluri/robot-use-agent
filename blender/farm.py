"""Path-traced pull-back over many arms, each replaying a different logged episode.  blender -b -P blender/farm.py -- <farm.npz> <out_prefix> [start end step spp width]"""
import bpy, math, sys
import numpy as np
from mathutils import Quaternion, Vector
a = sys.argv[sys.argv.index("--") + 1:]; D = np.load(a[0]); out = a[1]; st, en, step, spp, wd = [int(x) for x in (a[2:] + ["0", "149", "1", "24", "1600"][len(a) - 2:])]
P, Q, OK = D["pos"], D["quat"], D["ok"]; NR, N, NG = P.shape[:3]; COLS = 6; ROWS = math.ceil(NR / COLS); DX, DY = .78, .72
src = open(__file__.replace("farm.py", "studio.py")).read()
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles; C.samples = spp; C.use_denoising = True; C.adaptive_threshold = .03; C.max_bounces = 5; C.caustics_reflective = C.caustics_refractive = False
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); C.device = "GPU"
for x in pr.devices: x.use = x.type == "METAL"
S.render.resolution_x, S.render.resolution_y = wd, wd * 9 // 16; S.render.fps = 30; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .3; S.render.use_persistent_data = True
b0 = src.index("def mat("); b1 = src.index("objs = []"); exec(src[b0:b1])                                       # the same materials as the hero shots
meshes = []
for i, (nm, mt) in enumerate(zip(D["names"], D["mats"])):
    nm, mt = str(nm), str(mt); me = bpy.data.meshes.new(nm); me.from_pydata(D[f"v{i}"].tolist(), [], D[f"f{i}"].tolist()); me.validate(); o = bpy.data.objects.new(nm, me); S.collection.objects.link(o); me.materials.append(M[mt] if mt in M else M["servo" if "sts3215" in nm else "arm"])
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(28))
    if mt in M: b = o.modifiers.new("b", "BEVEL"); b.width = .0004; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    dg = bpy.context.evaluated_depsgraph_get(); meshes.append(bpy.data.meshes.new_from_object(o.evaluated_get(dg))); bpy.data.objects.remove(o)          # bake once, so every arm shares one mesh
tb = float(D["table"]); bg = (.78, .76, .72)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, tb)); bpy.context.object.data.materials.append(mat("floor", bg, .55, spec=.3))
def tile(col): m = bpy.data.materials.new("t"); m.use_nodes = True; n = m.node_tree.nodes["Principled BSDF"]; n.inputs["Roughness"].default_value = .5; return m, n
for r in range(NR):
    off = Vector(((r // COLS) * -DX, (r % COLS - (COLS - 1) / 2) * DY, 0))
    m, n = tile(None); bc = n.inputs["Base Color"]; base = (.70, .68, .64, 1); fin = (.23, .52, .33, 1) if OK[r] else (.78, .16, .10, 1); t0 = N - 34 + (r * 7) % 12
    for c, f in ((base, 0), (base, t0), (fin, t0 + 8)): bc.default_value = c; bc.keyframe_insert("default_value", frame=f)
    bpy.ops.mesh.primitive_cube_add(size=1, location=off + Vector((.17, 0, tb + .0004))); o = bpy.context.object; o.scale = (.62, .60, .0008); bv = None; o.data.materials.append(m)
    for i in range(NG):
        p = P[r, :, i]
        if np.abs(p[:, :2]).max() > 1.: continue                                             # parked off the table
        o = bpy.data.objects.new(f"{r}_{i}", meshes[i]); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; moving = np.ptp(p, 0).max() > 1e-5 or np.ptp(Q[r, :, i], 0).max() > 1e-4; prev = None
        for k in range(N if moving else 1):
            q = Quaternion(Q[r, k, i].tolist())
            if prev is not None and q.dot(prev) < 0: q.negate()
            prev = q; o.location = Vector(p[k].tolist()) + off; o.rotation_quaternion = q
            if moving: o.keyframe_insert("location", frame=k); o.keyframe_insert("rotation_quaternion", frame=k)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .55
def area(loc, look, size, power, col): d = bpy.data.lights.new("a", "AREA"); d.energy = power; d.color = col; d.size = size; o = bpy.data.objects.new("a", d); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
cx = -DX * (ROWS - 1) / 2; g = (cx, 0, 0); area((cx + 3.2, 3., 4.2), g, 1.6, 420, (1, .95, .88)); area((cx - 1, -4.5, 3.4), g, 3., 130, (.82, .90, 1.)); area((cx, 0, 5.), g, 4., 110, (1, 1, 1))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); S.collection.objects.link(cam); S.camera = cam; cd.sensor_width = 36; cd.lens = 38; cd.dof.use_dof = True; cam.rotation_mode = "QUATERNION"
A, AL, B, BL = Vector((.95, -.62, .42)), Vector((.12, -.36, .06)), Vector((3.42, -.50, 3.20)), Vector((cx + .30, .02, .10))
for k in range(N):
    u = min(k / (N - 30), 1); w = u * u * u * (u * (6 * u - 15) + 10); p, l = A.lerp(B, w), AL.lerp(BL, w); cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat("-Z", "Y"); cd.dof.focus_distance = (l - p).length; cd.dof.aperture_fstop = 7
    cam.keyframe_insert("location", frame=k); cam.keyframe_insert("rotation_quaternion", frame=k); cd.dof.keyframe_insert("focus_distance", frame=k)
S.frame_start, S.frame_end, S.frame_step = st, en, step; S.render.image_settings.file_format = "PNG"; S.render.filepath = out + "_"; S.render.use_overwrite = False; bpy.ops.render.render(animation=True)
