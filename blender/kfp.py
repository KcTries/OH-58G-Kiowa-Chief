# First-person cockpit preview: blender -b -P kfp.py -- <workdir with kiowa_kspace.blend> <outdir> name:px,py,pz:tx,ty,tz:lens ... [--res=WxH] [--sun=el,az] [--out] [--tex=<folder with cockpit_*.png>]
# Colours come from kint_fp.FP_LOOK (per region) and the printed-face sheet; --out keeps the outside set visible instead (glass, simple interior).
import bpy, sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mathutils import Vector; from preview import look_cam, render; import json
A = sys.argv[sys.argv.index("--") + 1:]; WORK, OUT = A[:2]; SPEC = [a for a in A[2:] if not a.startswith("--")]; os.makedirs(OUT, exist_ok=True); OUTSIDE = "--out" in A
res = next((a[6:].split("x") for a in A if a.startswith("--res=")), ("1200", "760")); TEX = os.path.join(HERE, "..", "ref", "tex")
GAME = os.path.expanduser(r"~\Desktop\NuclearOptionAssetRipperOutput_035\AssetRipper_export_0351\ExportedProject\Assets\Texture2D")
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_kspace.blend")); sc = bpy.context.scene
from kint_fp import FP_LOOK
def lin(h): return [((c/255/12.92) if c/255 <= .04045 else ((c/255 + .055)/1.055)**2.4) for c in (int(h[i:i+2], 16) for i in (0, 2, 4))]
def fresh(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], o.inputs[0]); return m, nt, p
def img(nt, path, uv=None, nc=False):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    if nc: t.image.colorspace_settings.name = 'Non-Color'
    if uv: u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = uv; nt.links.new(u.outputs[0], t.inputs[0])
    return t
for o in bpy.data.objects:                                  # region -> colour attribute
    if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == "Kiowa_Cockpit":
        me = o.data; r = me.attributes["region"].data; c = me.attributes.new("fpcol", 'FLOAT_COLOR', 'CORNER'); d = me.attributes.new("fpdec", 'FLOAT', 'FACE')
        for p in me.polygons:
            k = int(round(r[p.index].value)); h, ro = FP_LOOK.get(k, ("ff00ff", .5)); d.data[p.index].value = 1.0 if k == 51 else 0.0
            for li in p.loop_indices: c.data[li].color = (*lin(h), ro)
m, nt, p = fresh("Kiowa_Cockpit"); L = nt.links.new; N = nt.nodes.new
a = N('ShaderNodeAttribute'); a.attribute_name = "fpcol"; d = N('ShaderNodeAttribute'); d.attribute_name = "fpdec"; t = img(nt, os.path.join(TEX, "cockpit_decals.png"), "decal")
no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 9; no.inputs['Detail'].default_value = 6; tc = N('ShaderNodeTexCoord'); L(tc.outputs['Object'], no.inputs[0])
bv = N('ShaderNodeBevel'); bv.samples = 4; bv.inputs[0].default_value = 0.0012
mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(d.outputs['Fac'], mx.inputs[0]); L(a.outputs['Color'], mx.inputs[6]); L(t.outputs[0], mx.inputs[7])
v = N('ShaderNodeHueSaturation'); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .8; mr.inputs[4].default_value = 1.25; L(no.outputs[0], mr.inputs[0]); L(mr.outputs[0], v.inputs['Value']); L(mx.outputs[2], v.inputs['Color'])
te = img(nt, os.path.join(TEX, "cockpit_decals_e.png"), "decal"); L(te.outputs[0], p.inputs['Emission Color']); ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = .8; L(d.outputs['Fac'], ml.inputs[0]); L(ml.outputs[0], p.inputs['Emission Strength'])
L(v.outputs[0], p.inputs['Base Color']); L(a.outputs['Alpha'], p.inputs['Roughness']); L(bv.outputs[0], p.inputs['Normal'])
PT = next((a[6:] for a in A if a.startswith("--tex=")), None)
if PT:                                                       # the painted textures, wired the way the game's cockpit material uses them
    m, nt, p = fresh("Kiowa_Cockpit"); L = nt.links.new; N = nt.nodes.new; T_ = lambda n, nc=True: img(nt, os.path.join(PT, "cockpit_%s.png" % n), "UVMap", nc)
    ao_ = T_("ao"); g_ = N('ShaderNodeMix'); g_.data_type = 'RGBA'; g_.blend_type = 'MULTIPLY'; g_.inputs[0].default_value = .35; L(T_("base", False).outputs[0], g_.inputs[6]); L(ao_.outputs[0], g_.inputs[7]); L(g_.outputs[2], p.inputs['Base Color'])
    k = T_("metal"); L(k.outputs[0], p.inputs['Metallic']); iv = N('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; L(k.outputs[1], iv.inputs[1]); L(iv.outputs[0], p.inputs['Roughness']); k.image.alpha_mode = 'CHANNEL_PACKED'
    nm = N('ShaderNodeNormalMap'); nm.uv_map = "UVMap"; L(T_("normal").outputs[0], nm.inputs[1]); L(nm.outputs[0], p.inputs['Normal']); L(T_("emit", False).outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .8
for n in ("Kiowa_TacScreen",):
    m, nt, p = fresh(n); t = img(nt, os.path.join(TEX, "tac_mock.png")); p.inputs['Base Color'].default_value = (.004, .005, .005, 1); p.inputs['Roughness'].default_value = .18; nt.links.new(t.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1.3
m, nt, p = fresh("Kiowa_Warning"); p.inputs['Base Color'].default_value = (.10, .02, .015, 1); p.inputs['Roughness'].default_value = .3
m, nt, p = fresh("Kiowa_Rifle"); q = os.path.join(GAME, "soldier1_"); nt.links.new(img(nt, q + "b.png").outputs[0], p.inputs['Base Color']); s = img(nt, q + "m.png", nc=True); nt.links.new(s.outputs[0], p.inputs['Metallic']); p.inputs['Roughness'].default_value = .5
nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(img(nt, q + "n.png", nc=True).outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], p.inputs['Normal'])
m, nt, p = fresh("Kiowa_Skin"); p.inputs['Base Color'].default_value = (.07, .08, .05, 1)
for n in ("Kiowa_Glass", "Kiowa_GlassInterior"): m, nt, p = fresh(n); p.inputs['Base Color'].default_value = (.01, .015, .02, 1); p.inputs['Roughness'].default_value = .03; p.inputs['Alpha'].default_value = .30 if OUTSIDE else .06
m, nt, p = fresh("Kiowa_SimpleInterior"); nt.links.new(img(nt, os.path.join(WORK, "tex", "interior_simple.png")).outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .8
tri = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials or not o.data.materials[0]: continue
    mn = o.data.materials[0].name; fp = mn in ('Kiowa_Cockpit', 'Kiowa_TacScreen', 'Kiowa_Warning', 'Kiowa_GlassInterior'); kit = o.name.startswith(("dash_", "rack_")); bad = o.name.endswith("_col") or "blur" in o.name or o.name.startswith(("blade_seg", "tailRotorBlades"))
    show = kit or (fp != OUTSIDE if fp or mn in ('Kiowa_SimpleInterior', 'Kiowa_Glass') else True)
    if mn in ('Kiowa_SimpleInterior', 'Kiowa_Glass') and not OUTSIDE: show = False
    o.hide_render = bad or not show
    if (fp or kit) and not bad: tri[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
print("FPTRIS", sum(tri.values()), tri)
pl = bpy.data.meshes.new("g"); pl.from_pydata([(-400, -400, -30), (400, -400, -30), (400, 400, -30), (-400, 400, -30)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", pl); sc.collection.objects.link(go); gm, nt, p = fresh("gm"); pl.materials.append(gm)
n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40; n.inputs['Detail'].default_value = 8; r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.05, .075, .03, 1); r.color_ramp.elements[0].position = .4; r.color_ramp.elements[1].color = (.20, .18, .11, 1); r.color_ramp.elements[1].position = .62; tg = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tg.outputs['Generated'], n.inputs[0]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 1
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; b = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND'); 
for l in list(b.inputs[0].links): w.node_tree.links.remove(l)
b.inputs[0].default_value = (.42, .58, .85, 1); b.inputs[1].default_value = 1.7
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.data.angle = .01; el, az = [math.radians(float(x)) for x in next((a[6:] for a in A if a.startswith("--sun=")), "50,150").split(",")]
sun.rotation_euler = Vector((math.sin(az)*math.cos(el), math.cos(az)*math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 28; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.threads_mode = 'FIXED'; sc.render.threads = 6; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(next((a[5:] for a in A if a.startswith("--ev=")), ".35"))
sc.render.resolution_x, sc.render.resolution_y = map(int, res); sc.render.image_settings.file_format = 'PNG'
for s_ in SPEC:
    n, p, t, l = s_.split(":"); c = look_cam("cam_" + n, tuple(map(float, p.split(","))), tuple(map(float, t.split(","))), float(l)); c.data.clip_start = .02; render(os.path.join(OUT, "fp_%s.png" % n), c)
print("FP DONE")
