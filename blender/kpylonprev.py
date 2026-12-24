# Close-ups of every adapter between our rack and its weapon: blender -b -P kpylonprev.py -- <workdir> <mount,...>  -> work/mounts/fit_<mount>.png + overlap report
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]; W = A[0]; want = A[1].split(",")
J = json.load(open(os.path.join(W, "kiowa_pylons.json"))); use = {m["mount"]: m for m in J["mounts"]}; TIP = Vector(J["tip"]); WITHTIP = "tip" in A      # "tip" = also hang the end pylon with its tube
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_pylons.blend")); sc = bpy.context.scene
ad = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
with bpy.data.libraries.load(os.path.join(W, "kiowa_kspace.blend")) as (src, dst): dst.objects = [n for n in src.objects if n in ("pylon_R", "hardpoint_R", "pylon_r", "hardpoint_r")]; print("RACK objects", dst.objects, [n for n in src.objects if "pyl" in n.lower() or "hardp" in n.lower()])
HP = Vector((1.16, .36, .93)); rack = []
def mat(n, c, m, r):
    x = bpy.data.materials.new(n); x.use_nodes = True; b = next(q for q in x.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r; return x
grey, green = mat("rackgrey", (.30, .31, .31), .5, .5), mat("wpn", (.10, .13, .08), .1, .6)
for o in dst.objects:
    if o is None or o.type != 'MESH': continue
    sc.collection.objects.link(o); mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; bb = [mw @ Vector(c) for c in o.bound_box]; print("RACK", o.name, [round(min(q[i] for q in bb), 3) for i in range(3)], [round(max(q[i] for q in bb), 3) for i in range(3)]); rack.append(o)
    o.data.materials.clear(); o.data.materials.append(grey)
off = Vector((0, 0, 0))
if rack:
    zs = [(o.matrix_world @ Vector(c)) for o in rack for c in o.bound_box]; hi = max(q.z for q in zs)
    if hi > .6: off = -HP                                            # still in aircraft space
    for o in rack: o.location = o.location + off
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 900, 620; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.55, .6, .66, 1)
for d, e in (((.9, -.5, .7), 3.5), ((-.6, .8, .2), 1.5)): l = bpy.data.lights.new("s", 'SUN'); l.energy = e; o = bpy.data.objects.new("s", l); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
def tree(o): m = o.matrix_world; return BVHTree.FromPolygons([m @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
if WITHTIP:
    v, t = [], []
    for l in open(os.path.join(W, "mounts", "IRMS1_single.obj")):
        a = l.split()
        if a and a[0] == 'v': v.append(Vector(map(float, a[1:4])) + TIP)
        elif a and a[0] == 'f': t.append([int(i) - 1 for i in a[1:4]])
    me = bpy.data.meshes.new("tiptube"); me.from_pydata(v, [], t); me.materials.append(green); tipo = bpy.data.objects.new("tiptube", me); sc.collection.objects.link(tipo)
for m in want:
    u = use[m]; v, t = [], []
    for l in open(os.path.join(W, "mounts", u.get("shape", m) + ".obj")):
        a = l.split()
        if a and a[0] == 'v': v.append(Vector(map(float, a[1:4])) + Vector((u.get("out", 0), 0, -u["drop"])))
        elif a and a[0] == 'f': t.append([int(i) - 1 for i in a[1:4]])
    me = bpy.data.meshes.new(m); me.from_pydata(v, [], t); me.materials.append(green); wo = bpy.data.objects.new(m, me); sc.collection.objects.link(wo)
    a = ad["adapter_%s_R" % u["adapter"]]
    for n, o in ad.items(): o.hide_render = not (o is a or (WITHTIP and n == "adapter_endpylon_R"))
    bpy.context.view_layer.update(); wt = tree(wo); at = tree(a); dist = min((wt.find_nearest(a.matrix_world @ q.co)[3] for q in a.data.vertices), default=9)
    print("FIT %-28s drop %.3f adapter-weapon crossings %d nearest %.4f | rack-weapon crossings %d" % (m, u["drop"], len(at.overlap(wt)), dist, sum(len(tree(o).overlap(wt)) for o in rack)))
    if WITHTIP: print("TIP vs %s: tube crosses weapon %d, adapter %d; arm crosses weapon %d" % (m, len(tree(tipo).overlap(wt)), len(tree(tipo).overlap(at)), len(tree(ad["adapter_endpylon_R"]).overlap(wt))))
    for tag, p, tgt in (("a", (1.5, 1.5, .75), (.2, .05, .0)), ("b", (.15, 3.0, .15), (.2, 0, -.10))) if WITHTIP else (("a", (1.05, .95, .32), (0, .02, -.07)), ("b", (.02, 1.55, .02), (0, 0, -.10))):
        cam.location = p; cam.rotation_euler = (Vector(tgt) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 60 if tag == "a" else 75; sc.render.filepath = os.path.join(W, "mounts", "fit_%s_%s.png" % (m, tag)); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(wo)
