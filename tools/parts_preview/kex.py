# kex.py : exploded view of every part that can break off, plus label anchor points -> work/fpt/explode.png, explode.json
import bpy, os, sys, math, json; from mathutils import Vector, Matrix; from bpy_extras.object_utils import world_to_camera_view
W = r"C:\Users\user\Desktop\KiowaMod\work"; bpy.ops.wm.open_mainfile(filepath=W + r"\kiowa_kspace.blend"); sc = bpy.context.scene; P_ = W + r"\texprev"; LIV = "livery_boscali_drab"
sys.path.insert(0, r"C:\Users\user\Desktop\KiowaMod\blender"); import kgutsmat; kgutsmat.apply(P_, LIV); R = (int(sys.argv[-2]), int(sys.argv[-1]))
def pbr(n, b, m, nn, cull=True):
    mt = bpy.data.materials.get(n)
    if not mt: return
    mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); g = N('ShaderNodeNewGeometry')
    L(g.outputs['Backfacing'], mx.inputs[0]); L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    def im(f, nc): i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(P_, f + ".png"), check_existing=True); i.image.alpha_mode = 'CHANNEL_PACKED'; i.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
    L(im(b, False).outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .6
    if m and os.path.exists(os.path.join(P_, m + ".png")): k = im(m, True); s = N('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; L(k.outputs[1], s.inputs[1]); L(s.outputs[0], p.inputs['Roughness']); L(k.outputs[0], p.inputs['Metallic'])
    if nn and os.path.exists(os.path.join(P_, nn + ".png")): q = N('ShaderNodeNormalMap'); L(im(nn, True).outputs[0], q.inputs[1]); L(q.outputs[0], p.inputs['Normal'])
pbr("Kiowa_Skin", LIV, "skin_metal", "skin_normal"); pbr("Kiowa_MMS", "mms_base", "mms_metal", "mms_normal"); pbr("Kiowa_SimpleInterior", "interior_simple", None, None)
if os.path.exists(P_ + r"\rotor_base.png"): pbr("Kiowa_Rotor", "rotor_base", "rotor_metal", "rotor_normal")
gl = bpy.data.materials["Kiowa_Glass"]; gl.use_nodes = True; b = [x for x in gl.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Alpha'].default_value = .35; b.inputs['Base Color'].default_value = (.01, .015, .02, 1); b.inputs['Roughness'].default_value = .05
OFF = {"Kiowa": (0, 0, 0), "cockpit": (0, 1.7, 0), "nose": (0, 2.7, 0), "door_R": (1.25, 2.15, -.25), "door_L": (-1.25, 1.7, .55), "cowl_F": (0, .35, 1.0), "rotorhub": (0, .35, 1.75), "fuselage_aft": (0, -1.25, 0), "engine": (0, -1.35, .95), "exhaust": (0, -1.35, 1.72), "cowl_A": (0, -1.45, 2.75), "jammer": (0, -2.6, .85),
       "tail_F": (0, -2.45, 0), "hstab_R": (.55, -2.45, 0), "hstab_L": (-.55, -2.45, 0), "tail_R": (0, -3.45, 0), "fin": (.95, -4.15, 0), "tailrotor": (-1.0, -3.6, .35), "skid_R": (.55, -.35, -.80), "skid_L": (-.55, -.55, -.95), "pylon_R": (1.05, -.1, 0), "pylon_L": (-1.6, .95, .95)}
NAME = {"Kiowa": "Centre fuselage + gearbox", "cockpit": "Cockpit", "nose": "Nose", "door_R": "Right door", "door_L": "Left door", "cowl_F": "Gearbox cowling", "rotorhub": "Mast + hub", "fuselage_aft": "Aft fuselage", "engine": "Engine", "exhaust": "Exhaust", "cowl_A": "Engine cowling", "jammer": "IR jammer",
        "tail_F": "Tail boom, front", "hstab_R": "Right stabiliser", "hstab_L": "Left stabiliser", "tail_R": "Tail boom, rear", "fin": "Fins", "tailrotor": "Tail rotor", "skid_R": "Right skid", "skid_L": "Left skid", "pylon_R": "Right pylon", "pylon_L": "Left pylon"}
SUF = ("_guts", "_int_simple", "_glass"); BOX = {}; vis = []
def add(part, o, d): o.matrix_world = Matrix.Translation(d) @ o.matrix_world; vis.append(o); BOX.setdefault(part, []).extend(o.matrix_world @ v.co for v in o.data.vertices)
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    n = o.name; base = next((n[:-len(s)] for s in SUF if n.endswith(s)), n); base = "rotorhub" if base == "rotorhub_visible" else base
    if base in OFF: add(base, o, Vector(OFF[base]))
J = json.load(open(W + r"\kiowa_nodes.json"))["nodes"]; k = lambda n: Vector((J[n]["unity_world"][0], J[n]["unity_world"][2], J[n]["unity_world"][1] + 1.25)); D = Vector(OFF["rotorhub"])
def tmpl(src, M, part=None):
    c = bpy.data.objects[src].copy(); sc.collection.objects.link(c); c.matrix_world = M; vis.append(c)
    if part: BOX.setdefault(part, []).extend(M @ v.co for v in c.data.vertices)
for i in range(4):
    a = math.radians(45 + 90*i); h = Vector((.42*math.sin(a), .42*math.cos(a), 3.10)) + D + Vector((math.sin(a), math.cos(a), 0))*.22; tmpl('blade_seg1', Matrix.Translation(h) @ Matrix.Rotation(-a, 4, 'Z'), "blade%d" % i)
for m in ("MMS", "MMS_glass"):
    if m in bpy.data.objects: tmpl(m, Matrix.Translation(k("mmsMount") + D + Vector((0, 0, .22))), "mms")
tmpl('tailRotorBlades_mesh', Matrix.Translation(k("tailRotorBlades") + Vector(OFF["tailrotor"])) @ Matrix.Rotation(math.pi/2, 4, 'Z'), "tailrotor")
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = o not in vis
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs[0].default_value = (.62, .72, .90, 1); bg.inputs[1].default_value = .9; b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (.115, .125, .14, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.4; sun.data.angle = .03; sun.rotation_euler = Vector((.55, .55, .75)).to_track_quat('Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; sc.render.threads_mode = 'FIXED'; sc.render.threads = 12; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = R; sc.render.resolution_percentage = 100
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; tgt = Vector((0, -2.55, 1.95)); d = Vector((1, .52, .40)).normalized(); cam.location = tgt + d*42; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
A = [world_to_camera_view(sc, cam, p) for q in BOX.values() for p in q]; x0, x1, y0, y1 = min(a.x for a in A), max(a.x for a in A), min(a.y for a in A), max(a.y for a in A); s = max(x1 - x0, y1 - y0)*1.10; cam.data.lens /= s; asp = R[1]/R[0]; cam.data.shift_x = ((x0 + x1)/2 - .5)/s; cam.data.shift_y = ((y0 + y1)/2 - .5)/s*asp; bpy.context.view_layer.update()
out = {}
for p, q in BOX.items():
    B = [world_to_camera_view(sc, cam, v) for v in q]; xs = [b.x*R[0] for b in B]; ys = [(1 - b.y)*R[1] for b in B]; out[p] = {"name": NAME.get(p, p), "x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys), "tris": sum(len(f.vertices) - 2 for o in vis if o.name in (p, p + "_guts", p + "_int_simple", p + "_glass") for f in o.data.polygons)}
json.dump(out, open(W + r"\fpt\explode.json", "w"), indent=1); sc.render.filepath = W + r"\fpt\explode.png"; bpy.ops.render.render(write_still=True); print("EX ok", {k_: [round(v[c]) for c in ("x0", "x1", "y0", "y1")] for k_, v in out.items()})
