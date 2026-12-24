# Mast options on the painted aircraft: blender -b -P kmastprev.py -- <workdir> <livery> <out prefix> view:head,... [--draft]   head = radar | jammer | mms | empty
import bpy, os, sys, math, json, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; W, LIV, OUTP, WANT = A[0], A[1], A[2], [x.split(":") for x in A[3].split(",")]; DRAFT = "--draft" in A; LIVERY = LIV
sys.argv = ["b", "--", W, os.path.join(W, "texprev"), LIV, "--sun=42,60", "--glass=0.5"]; HERE = r"C:\Users\user\Desktop\KiowaMod\blender"
exec(compile(open(os.path.join(HERE, "kpaintprev.py")).read(), "kpaintprev", "exec"))
CP = os.path.join(W, "mast_livery.json"); LC = json.load(open(CP))[LIVERY]                         # sRGB 0..1, measured from the painted sheets
with bpy.data.libraries.load(os.path.join(W, "kiowa_mast.blend")) as (src, dst): dst.objects = ["mast_radar", "mast_jammer"]
m = bpy.data.materials.new("MAST"); pbr(m, "mast_base", "mast_metal", "mast_normal", "mast_ao"); nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); l = p.inputs['Base Color'].links[0]; mulao = l.from_node
tb = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and "mast_base" in n.image.filepath); tp = nt.nodes.new('ShaderNodeTexImage'); tp.image = img("mast_paint", True); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; i = [q for q in mx.inputs if q.type == 'RGBA']
lin1 = lambda c: ((c + .055)/1.055)**2.4 if c > .04045 else c/12.92
nt.links.new(tp.outputs[0], mx.inputs[0]); nt.links.new(tb.outputs[0], i[0]); i[1].default_value = (*[lin1(c) for c in LC], 1); nt.links.new([q for q in mx.outputs if q.type == 'RGBA'][0], [q for q in mulao.inputs if q.type == 'RGBA'][0])
H = {}
for o in dst.objects: sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((0, 0, 3.20)); o.data.materials.clear(); o.data.materials.append(m); H[o.name[5:]] = [o]
H["mms"] = [o for o in bpy.data.objects if o.name.startswith("MMS")]; H["empty"] = []
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); fill.data.energy = 1.0; fill.data.angle = .6; fill.data.use_shadow = False; fill.rotation_euler = Vector((-.8, .6, .35)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(fill)
blades = [(o, o.matrix_world.copy()) for o in bpy.data.objects if o.name.startswith("blade_seg") and not o.hide_render]
V_ = {"t": ((4.9, 6.2, 3.3), (0.1, -.35, 2.62), 42, 18), "q": ((6.6, 8.2, 2.9), (0.1, -1.1, 1.95), 42, 0), "front": ((0.0, 11.5, 2.1), (0, 0, 2.15), 50, 20), "c": ((1.9, 2.0, 4.15), (0, 0, 3.66), 60, 0), "cr": ((-1.7, -2.1, 3.45), (0, 0, 3.66), 60, 0), "side": ((9.5, .6, 2.4), (0, -1.3, 2.0), 40, 10)}
sc.render.resolution_x, sc.render.resolution_y = (1000, 690) if DRAFT else (1600, 1080); sc.cycles.samples = 8 if DRAFT else 24; sc.render.threads = 5
for v, h in WANT:
    P_, T_, lens, rot = V_[v]
    for k, os_ in H.items():
        for o in os_: o.hide_render = k != h
    for o, mw in blades: o.matrix_world = Matrix.Rotation(math.radians(rot), 4, "Z") @ mw
    render(OUTP + "_%s_%s.png" % (v, h), look_cam("cam_" + v, P_, T_, lens))
print("MAST DONE")
