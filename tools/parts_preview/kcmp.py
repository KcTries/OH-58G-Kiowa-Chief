# kparts_r.py <workdir> <k/n> [shot names...] : our parts one by one with the game's shared materials; skin painted if textures exist
import bpy, os, sys, math; from mathutils import Vector
A = sys.argv[sys.argv.index("--")+1:]; W, KN = A[:2]; k_, n_ = map(int, KN.split("/")); WANT = A[2:]
bpy.ops.wm.open_mainfile(filepath=W + r"\kiowa_kspace.blend"); sc = bpy.context.scene; T = r"C:\Users\user\Desktop\NuclearOptionAssetRipperOutput_035\AssetRipper_export_0351\ExportedProject\Assets\Texture2D"; P_ = W + r"\texprev"; OUTP = r"C:\Users\user\Desktop\KiowaMod\work\fpt"; PAINT = os.path.exists(P_ + r"\livery_boscali_drab.png") and "--flat" not in WANT; WANT = [w for w in WANT if w != "--flat"]
TEX = {"jet_mechanical": (T + r"\jet_mechanical_AlbedoTransparency", T + r"\jet_mechanical_MetallicSmoothness", T + r"\jet_mechanical_n"), "honeycomb": (T + r"\honeycomb_b", T + r"\honeycomb_m", T + r"\honeycomb_n"), "aircraft_structure": (T + r"\aircraft_structure_b", T + r"\aircraft_structure_m", T + r"\aircraft_structure_n")}
for n in ("Kiowa_Skin", "Kiowa_SkinInner"): TEX[n] = (P_ + r"\livery_boscali_drab", P_ + r"\skin_metal", P_ + r"\skin_normal") if PAINT else None
FLAT = {"Kiowa_Skin": (.12, .14, .08), "Kiowa_SkinInner": (.10, .12, .07), "Matte_black": (.01, .01, .01)}
def setup(m):
    n = m.name; two = n in ("Kiowa_Skin",) and not PAINT; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); g = N('ShaderNodeNewGeometry')
    if not two: L(g.outputs['Backfacing'], mx.inputs[0])
    else: mx.inputs[0].default_value = 0
    L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); p.inputs['Base Color'].default_value = (*FLAT.get(n, (.05, .06, .06)), 1); p.inputs['Roughness'].default_value = .6; t = TEX.get(n)
    if not t: return
    def im(f, nc): i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(f + ".png", check_existing=True); i.image.alpha_mode = 'CHANNEL_PACKED'; i.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
    L(im(t[0], False).outputs[0], p.inputs['Base Color']); k = im(t[1], True); s = N('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; L(k.outputs[1], s.inputs[1]); L(s.outputs[0], p.inputs['Roughness']); L(k.outputs[0], p.inputs['Metallic'])
    q = N('ShaderNodeNormalMap'); L(im(t[2], True).outputs[0], q.inputs[1]); L(q.outputs[0], p.inputs['Normal'])
for m in list(bpy.data.materials):
    if m.users: setup(m)
sys.path.insert(0, r"C:\Users\user\Desktop\KiowaMod\blender"); import kgutsmat; kgutsmat.apply(P_ if PAINT else "none", "livery_boscali_drab")
GL = bpy.data.materials.get("Kiowa_Glass")
if GL: b = [x for x in GL.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Alpha'].default_value = .35; b.inputs['Base Color'].default_value = (.01, .015, .02, 1); b.inputs['Roughness'].default_value = .05
ALL = [o for o in bpy.data.objects if o.type == 'MESH']
def parts(*names): return [o for o in ALL if any(o.name == n or o.name in (n + "_guts", n + "_int_simple", n + "_glass") for n in names)]
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.4
_bg = lambda w: None
def neutral(w):
    nt = w.node_tree; bg = nt.nodes["Background"]; b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (.115, .125, .14, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0]); bg.inputs[1].default_value = .85
neutral(w)
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (.7, .4, .5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; sc.render.threads_mode = 'FIXED'; sc.render.threads = 5; sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .02
def shot(name, vis, d, z=1.0, tgt=None, res=(1000, 700), lens=45, hide=()):
    vis = [o for o in vis if o.name not in hide]
    for o in ALL: o.hide_render = o not in vis
    P = [o.matrix_world @ v.co for o in vis for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = Vector(tgt) if tgt else (lo + hi)/2; r = (hi - lo).length/2; d = Vector(d).normalized()
    e = c + d*r*(lens/18.0)*1.10*z; cam.data.lens = lens; cam.location = e; cam.rotation_euler = (c - e).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = OUTP + "\\fp_k_%s.png" % name; bpy.ops.render.render(write_still=True)
SH = [("root_f", parts("Kiowa"), (.55, 1, .35), .62, None), ("root_r", parts("Kiowa"), (.6, -1, .45), .62, None), ("gearbox", parts("Kiowa"), (.8, -.75, .55), .32, (0, .02, 1.93)),
      ("aft_f", parts("fuselage_aft"), (.45, 1, .30), .85, None), ("engine", parts("engine", "exhaust"), (1, .55, .35), .80, None), ("engine_l", parts("engine"), (-1, -.5, .25), .80, None),
      ("nose", parts("nose"), (.5, -1, .55), .72, None), ("cockpit", parts("cockpit"), (.5, -1, .25), .8, None), ("tailF", parts("tail_F"), (.35, 1, .28), .30, (0, -2.6, 1.68)), ("tailR", parts("tail_R"), (.45, 1, .30), .34, (0, -4.95, 1.80)),
      ("cowlF", parts("cowl_F"), (.6, -1, -.35), .8, None), ("cowlA", parts("cowl_A"), (.6, 1, -.30), .8, None), ("hstab", parts("hstab_R"), (-1, .5, .3), .8, None), ("hub", parts("rotorhub"), (.6, -1, -.4), .8, None), ("deck", parts("Kiowa", "fuselage_aft", "engine", "exhaust"), (1, .35, .55), .40, (0, -.75, 1.95))]
SH = [("c_engine", parts("engine", "exhaust"), (1, .55, .35), .92, (0, -1.18, 2.12)), ("c_gear", parts("Kiowa"), (.38, 1, .42), .98, (0, .1, 1.35)), ("c_tail", parts("tail_F"), (.50, 1, .32), .42, (0, -2.75, 1.70)), ("c_bay", parts("fuselage_aft"), (.45, 1, .30), .85, None), ("c_nose", parts("nose"), (.5, -1, .45), .72, None)]
SH = [s for s in SH if not WANT or s[0] in WANT]
for s in SH[k_::n_]: shot(*s[:2], s[2], s[3], s[4], (760, 500))
print("KP ok", len(SH[k_::n_]))
