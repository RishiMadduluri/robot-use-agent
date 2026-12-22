"""Path-traced studio render of a recorded episode.  blender -b -P blender/studio.py -- <motion.npz> <shot.json> <out_prefix>
shot: {"frames": [t, ...] (source tick per output frame, may repeat or run backwards), "cam": [[u, [x,y,z], [lx,ly,lz], lens, fstop], ...], "size": [w, h], "spp": 48}"""
import bpy, json, math, sys
import numpy as np
from mathutils import Quaternion, Vector
a = sys.argv[sys.argv.index("--") + 1:]; D = np.load(a[0]); J = json.load(open(a[1])); out = a[2]; T = J["frames"]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles; C.samples = J.get("spp", 48); C.use_denoising = True; C.adaptive_threshold = .03; C.max_bounces = 6; C.caustics_reflective = C.caustics_refractive = False
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); C.device = "GPU"
for x in pr.devices: x.use = x.type == "METAL"
S.render.resolution_x, S.render.resolution_y = J.get("size", [1920, 1080]); S.render.fps = 30; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = J.get("exposure", 0.); S.render.use_motion_blur = J.get("blur", True); S.render.motion_blur_shutter = .35; S.render.use_persistent_data = True
def mat(name, col, rough, coat=0., bump=False, spec=.5, sss=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    for k, v in (("Base Color", (*col, 1)), ("Roughness", rough), ("Coat Weight", coat), ("Coat Roughness", .06), ("Specular IOR Level", spec), ("Subsurface Weight", sss)): b.inputs[k].default_value = v
    if sss: b.inputs["Subsurface Radius"].default_value = (.004, .003, .003)
    if bump: tc, w, bp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexWave"), n.new("ShaderNodeBump"); w.bands_direction = "Z"; w.inputs["Scale"].default_value = 800; w.inputs["Distortion"].default_value = .3; bp.inputs["Strength"].default_value = .08; bp.inputs["Distance"].default_value = .0002; l.new(tc.outputs["Object"], w.inputs["Vector"]); l.new(w.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
M = dict(arm=mat("arm", (.022, .023, .026), .4, bump=True), servo=mat("servo", (.010, .010, .012), .25), red=mat("red", (.62, .012, .012), .14, coat=1.), pad=mat("pad", (.9, .9, .88), .6), green=mat("green", (.006, .30, .10), .2, coat=.4, sss=.05), blue=mat("blue", (.012, .085, .52), .2, coat=.4, sss=.05), yellow=mat("yellow", (.86, .50, .012), .2, coat=.4, sss=.05), orange=mat("orange", (.83, .15, .008), .2, coat=.4, sss=.05))
objs = []
for i, (nm, mt) in enumerate(zip(D["names"], D["mats"])):
    nm, mt = str(nm), str(mt); me = bpy.data.meshes.new(nm); me.from_pydata(D[f"v{i}"].tolist(), [], D[f"f{i}"].tolist()); me.validate(); o = bpy.data.objects.new(nm, me); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"; me.materials.append(M[mt] if mt in M else M["servo" if "sts3215" in nm else "arm"])
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(28)); o.select_set(False)
    if mt in M or "sts" not in nm: b = o.modifiers.new("b", "BEVEL"); b.width = .0004; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    objs.append(o)
for k, t in enumerate(T):
    lo = int(math.floor(t)); hi = min(lo + 1, len(D["pos"]) - 1); u = t - lo
    if np.abs(D["pos"][hi] - D["pos"][lo]).max() > .03: hi = lo                                # a rollback or a bump: never blend across it
    for i, o in enumerate(objs):
        q, q2 = Quaternion(D["quat"][lo, i]), Quaternion(D["quat"][hi, i]); q = q.slerp(q2, u) if u and hi != lo else q; o.location = Vector(D["pos"][lo, i].tolist()).lerp(Vector(D["pos"][hi, i].tolist()), u)
        if k and q.dot(o.rotation_quaternion) < 0: q.negate()
        o.rotation_quaternion = q; o.keyframe_insert("location", frame=k); o.keyframe_insert("rotation_quaternion", frame=k)
tb = float(D["table"]); bg = J.get("bg", [.78, .76, .72])
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, tb)); fl = bpy.context.object; fm = mat("floor", bg, .55, spec=.3); fl.data.materials.append(fm)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .55
def area(loc, look, size, power, col): d = bpy.data.lights.new("a", "AREA"); d.energy = power; d.color = col; d.size = size; o = bpy.data.objects.new("a", d); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
g = (.2, 0, .04); area((.9, .75, 1.1), g, .5, 26, (1, .95, .88)); area((-.3, -1., .9), g, 1.2, 9, (.82, .90, 1.)); area((-.7, .5, .8), g, .4, 12, (1, .93, .84)); area((.3, 0, 1.7), g, 1.4, 7, (1, 1, 1))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); S.collection.objects.link(cam); S.camera = cam; cd.sensor_width = 36; cd.dof.use_dof = True; cam.rotation_mode = "QUATERNION"; K = J["cam"]; n = max(len(T) - 1, 1)
def ease(x): return x * x * (3 - 2 * x)
for k in range(len(T)):
    u = k / n; j = max(i for i in range(len(K)) if K[i][0] <= u + 1e-9); c0, c1 = K[j], K[min(j + 1, len(K) - 1)]; w = ease((u - c0[0]) / (c1[0] - c0[0])) if c1[0] > c0[0] else 0; L = lambda x: Vector(c0[x]).lerp(Vector(c1[x]), w); p, l = L(1), L(2)
    cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat("-Z", "Y"); cd.lens = c0[3] + (c1[3] - c0[3]) * w; cd.dof.aperture_fstop = c0[4] + (c1[4] - c0[4]) * w; cd.dof.focus_distance = (l - p).length
    for x in ("location", "rotation_quaternion"): cam.keyframe_insert(x, frame=k)
    cd.keyframe_insert("lens", frame=k); cd.dof.keyframe_insert("aperture_fstop", frame=k); cd.dof.keyframe_insert("focus_distance", frame=k)
act = [o.animation_data.action for o in objs + [cam] if o.animation_data]
S.frame_start, S.frame_end, S.frame_step = J.get("start", 0), J.get("end", len(T) - 1), J.get("step", 1); S.render.image_settings.file_format = "PNG"; S.render.filepath = out + "_"; S.render.use_overwrite = False; bpy.ops.render.render(animation=True)
