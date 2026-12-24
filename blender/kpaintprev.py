# Lit preview of painted textures: blender -b -P kpaintprev.py -- <workdir> <texdir> <livery> name:px,py,pz:tx,ty,tz:lens ... [--res=WxH] [--bump]
import bpy, os, sys, math
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from kshape import TR_HUB
from preview import look_cam, render
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; WORK, TEX, LIV = A[:3]; SPEC = [a for a in A[3:] if not a.startswith("--")]
res = next((a[6:].split("x") for a in A if a.startswith("--res=")), ("1200", "800")); BUMP = "--bump" in A
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_kspace.blend")); sc = bpy.context.scene
def img(n, nc):
    p = os.path.join(TEX, n + ".png"); p = p if os.path.exists(p) else os.path.join(WORK, "tex", n + ".png")
    im = bpy.data.images.load(p, check_existing=True)
    if nc: im.colorspace_settings.name = 'Non-Color'
    return im
def pbr(mat, base, metal, normal, ao, flat=None):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); L = nt.links; new = nt.nodes.new
    out = new('ShaderNodeOutputMaterial'); p = new('ShaderNodeBsdfPrincipled'); L.new(p.outputs[0], out.inputs[0])
    tex = lambda n, nc: (lambda t: (setattr(t, 'image', img(n, nc)), t)[1])(new('ShaderNodeTexImage'))
    if flat: p.inputs['Base Color'].default_value = (*flat, 1)
    elif base:
        c = tex(base, False).outputs['Color']
        if ao:
            mx = new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.8; i = [q for q in mx.inputs if q.type == 'RGBA']
            L.new(c, i[0]); L.new(tex(ao, True).outputs['Color'], i[1]); c = [q for q in mx.outputs if q.type == 'RGBA'][0]
        L.new(c, p.inputs['Base Color'])
    if metal:
        m = tex(metal, True); L.new(m.outputs['Color'], p.inputs['Metallic']); s = new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1.0
        L.new(m.outputs['Alpha'], s.inputs[1]); L.new(s.outputs[0], p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = 0.6
    if normal:
        nm = new('ShaderNodeNormalMap'); L.new(tex(normal, True).outputs['Color'], nm.inputs['Color']); L.new(nm.outputs[0], p.inputs['Normal'])
pbr(bpy.data.materials["Kiowa_Skin"], LIV, "skin_metal", "skin_normal", "skin_ao", (0.35, 0.36, 0.34) if BUMP else None)
have = lambda n: os.path.exists(os.path.join(TEX, n + ".png"))
if "Kiowa_MMS" in bpy.data.materials: pbr(bpy.data.materials["Kiowa_MMS"], "mms_base", "mms_metal", "mms_normal" if have("mms_normal") else None, None)
pbr(bpy.data.materials["Kiowa_Rotor"], "rotor_base" if have("rotor_base") else None, "rotor_metal" if have("rotor_metal") else None, "rotor_normal" if have("rotor_normal") else None, None, None if have("rotor_base") else (0.02, 0.02, 0.02))
bpy.data.materials["Kiowa_Cockpit"].use_nodes = True
for g in ("Kiowa_Glass", "Kiowa_GlassInterior"):
    m = bpy.data.materials[g]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (0.012, 0.018, 0.022, 1); p.inputs['Roughness'].default_value = 0.04; p.inputs['Alpha'].default_value = next((float(a[8:]) for a in A if a.startswith('--glass=')), 0.45); nt.links.new(p.outputs[0], o.inputs[0])
if "Kiowa_Vent" in bpy.data.materials:                                             # clear plastic, one layer per outward face, as in the game (KiowaBuild: Kiowa_Vent)
    m = bpy.data.materials["Kiowa_Vent"]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (0.70, 0.75, 0.74, 1); p.inputs['Roughness'].default_value = 0.08; ge = nt.nodes.new('ShaderNodeNewGeometry'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = -.20; mu.inputs[2].default_value = .20
    nt.links.new(ge.outputs['Backfacing'], mu.inputs[0]); nt.links.new(mu.outputs[0], p.inputs['Alpha']); nt.links.new(p.outputs[0], o.inputs[0])
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = o.name.endswith("_col") or "blur" in o.name or o.name.startswith(("blade_seg", "tailRotorBlades"))
for k in range(4):
    a = math.radians(45 + 90*k); h = Vector((0.42*math.sin(a), 0.42*math.cos(a), 3.10))
    for i in range(4):
        c = bpy.data.objects['blade_seg%d' % (i+1)].copy(); sc.collection.objects.link(c); c.hide_render = False
        c.matrix_world = Matrix.Translation(h) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, 1.229*i, 0))
c = bpy.data.objects['tailRotorBlades_mesh'].copy(); sc.collection.objects.link(c); c.hide_render = False; c.matrix_world = Matrix.Translation(TR_HUB) @ Matrix.Rotation(math.pi/2, 4, 'Z')
sys.path.insert(0, r"C:\Users\user\Desktop\KiowaMod\blender"); import kgutsmat; kgutsmat.apply(P if isinstance(globals().get("P"), str) else r"C:\Users\user\Desktop\KiowaMod\work\texprev", LIV)
FP = '--fp' in (sys.argv if 'args' not in globals() else args)
for o in bpy.data.objects:                       # same swap the game makes: detailed interior in first person, simple one from outside
    if o.type != 'MESH' or not o.data.materials or not o.data.materials[0]: continue
    mn = o.data.materials[0].name
    if o.name.startswith(('dash_', 'rack_')): continue                         # smoke grenades, rifles and rack show in both views
    if (mn in ('Kiowa_Cockpit', 'Kiowa_TacScreen', 'Kiowa_Warning', 'Kiowa_GlassInterior') and not FP) or (mn == 'Kiowa_SimpleInterior' and FP): o.hide_render = True
if not FP: pbr(bpy.data.materials["Kiowa_Cockpit"], "cockpit_base", "cockpit_metal", "cockpit_normal", "cockpit_ao")
pbr(bpy.data.materials["Kiowa_SimpleInterior"], "interior_simple", None, None, None)
for n_ in bpy.data.materials["Kiowa_SimpleInterior"].node_tree.nodes:
    if n_.type == 'TEX_IMAGE': n_.interpolation = 'Closest'
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.threads_mode = 'FIXED'; sc.render.threads = 5
sc.render.resolution_x, sc.render.resolution_y = int(res[0]), int(res[1]); sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()          # sky gradient so satin paint has something to reflect
o = nt.nodes.new('ShaderNodeOutputWorld'); b = nt.nodes.new('ShaderNodeBackground'); r = nt.nodes.new('ShaderNodeValToRGB'); t = nt.nodes.new('ShaderNodeTexCoord'); s = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(t.outputs['Generated'], s.inputs[0]); nt.links.new(s.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0]); b.inputs[1].default_value = 0.9
e = r.color_ramp.elements; e[0].position = 0.0; e[0].color = (0.62, 0.66, 0.70, 1); e[1].position = 0.7; e[1].color = (0.22, 0.38, 0.68, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = 0.01
sd = next((a[6:] for a in A if a.startswith("--sun=")), "48,38"); el, az = [math.radians(float(v)) for v in sd.split(",")]
sun.rotation_euler = Vector((math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
me = bpy.data.meshes.new("gnd"); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("gnd", me); sc.collection.objects.link(go)
gm = bpy.data.materials.new("gm"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = (0.22, 0.21, 0.18, 1); me.materials.append(gm)
for s_ in SPEC:
    n, p, t, l, *aim = s_.split(":")                 # optional 5th field: mast sight yaw,tilt in degrees (right / down positive, as in the game)
    if aim:
        from kshape import MMS_C; ya, ti = [math.radians(float(v)) for v in aim[0].split(",")]
        for n_ in ("MMS_yaw", "MMS_pitch", "MMS_glass"): bpy.data.objects[n_].matrix_world = Matrix.Translation(MMS_C) @ Matrix.Rotation(-ya, 4, 'Z') @ (Matrix.Rotation(-ti, 4, 'X') if n_ != "MMS_yaw" else Matrix.Identity(4))
    render(os.path.join(TEX, "prev_%s.png" % n), look_cam("cam_" + n, tuple(map(float, p.split(","))), tuple(map(float, t.split(","))), float(l)))
print("PREVIEW DONE")
