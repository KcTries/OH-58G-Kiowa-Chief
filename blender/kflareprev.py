# Flare buckets on the painted aircraft: blender -b -P kflareprev.py -- <workdir> <livery> <outprefix> view,... [--draft]
import bpy, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]; W, LIV, OUTP, WANT = A[0], A[1], A[2], A[3].split(","); DRAFT = "--draft" in A; FLAGS = list(A)
HERE = r"C:\Users\user\Desktop\KiowaMod\blender"; sys.path.insert(0, HERE); sys.argv = ["b", "--", W, os.path.join(W, "texprev"), LIV, "--sun=42,60"]
exec(compile(open(os.path.join(HERE, "kpaintprev.py")).read(), "kpaintprev", "exec"))
J = json.load(open(os.path.join(W, "kiowa_pylons.json"))); at = Vector(J["flareAt"]); d = Vector(J["flareDir"])
aft = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("fuselage_aft") and not o.hide_render]; print("AFT", [o.name for o in aft])
trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]) for o in aft if len(o.data.polygons) > 200]
with bpy.data.libraries.load(os.path.join(W, "kiowa_pylons.blend")) as (src, dst): dst.objects = ["adapter_flarebucket_R", "adapter_flarebucket_L"]
for o in dst.objects:
    s = 1 if o.name.endswith("_R") else -1; sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((s*at.x, at.y, at.z)); o.hide_render = False
    if s > 0:                                                                  # every shoe corner must end below the skin
        dep = []
        for v in o.data.vertices:
            p = at + v.co; w = v.co.dot(d)
            if w < -.055: h = [t.ray_cast(p + d*.5, -d, .8) for t in trees]; h = [x for x in h if x[0]]; dep.append(max((x[0] - p).dot(d) for x in h) if h else -9)
        tip = min((v.co for v in o.data.vertices), key=lambda c: c.dot(d)); h = [t.ray_cast(at + tip + d*.5, -d, .8) for t in trees]; print("CABLE end below skin (cm): %.1f" % (100*max((x[0] - at - tip).dot(d) for x in h if x[0])))
        print("SHOE corners below skin (cm):", [round(x*100, 1) for x in dep])
fill = bpy.data.objects.new("f", bpy.data.lights.new("f", "SUN")); fill.data.energy = 1.6; fill.data.use_shadow = False; fill.rotation_euler = Vector((.8, -.5, -.1)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(fill)
if "--sunleft" in FLAGS: sun.rotation_euler = Vector((-.55, -.25, .6)).to_track_quat("Z", "Y").to_euler()
if "--doors" in FLAGS:                                                             # doors open as in the game: about the slanted hinge line (KiowaBuild hingeAngle)
    import math, kext; ANG = float(next((a[6:] for a in FLAGS if a.startswith("--ang=")), "75"))
    for s_, sx in (("R", 1), ("L", -1)):
        p0, p1 = kext.door_hinge(sx, 0), kext.door_hinge(sx, 1); hp = Matrix.Translation(p0); M_ = hp @ Matrix.Rotation(math.radians(ANG*sx), 4, p1 - p0) @ hp.inverted()
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name.startswith("door_" + s_) and not o.name.endswith("_col"): o.matrix_world = M_ @ o.matrix_world
V_ = {"rdL": ((-2.2, -3.1, 1.95), (-0.15, -3.22, 1.72), 50), "edR": ((2.6, -1.2, 1.7), (0.6, -1.0, 1.45), 50), "topq": ((4.2, 5.6, 6.6), (0, -1.6, 1.7), 45), "fnB": ((1.5, -6.3, 1.0), (0.17, -6.72, 1.05), 60), "fnT": ((1.4, -6.6, 3.2), (0.17, -7.0, 2.98), 60), "fnR": ((5.2, -5.6, 2.1), (0.17, -6.6, 2.02), 50), "fnL": ((-5.2, -5.9, 2.1), (0.17, -6.6, 2.02), 50), "fnQ": ((3.6, -10.4, 2.9), (0.17, -6.2, 2.0), 45), "cwR": ((3.4, 0.35, 2.25), (0, 0.0, 2.10), 45), "cwL": ((-3.4, 0.35, 2.25), (0, 0.0, 2.10), 45), "q34": ((6.4, 8.2, 3.0), (0, -0.6, 1.55), 38), "q34L": ((-8.4, -11.6, 3.6), (0, -2.6, 1.6), 38), "flkR": ((17, -2.3, 2.0), (0, -2.3, 1.75), 48), "flkL": ((-17, -2.3, 2.0), (0, -2.3, 1.75), 48), "smF": ((0.9, 5.2, 2.05), (0, 2.02, 1.42), 85), "smR": ((3.2, 3.2, 1.9), (0, 1.95, 1.38), 80), "smT": ((0.8, 3.1, 2.5), (0, 1.98, 1.42), 60), "vtO": ((1.75, 2.35, 1.50), (0.72, 1.56, 1.38), 50), "vtS": ((2.0, 1.56, 1.42), (0.72, 1.56, 1.38), 60), "vtI": ((-0.15, 1.35, 1.62), (0.72, 1.60, 1.36), 40), "vtR": ((1.6, 0.75, 1.55), (0.72, 1.56, 1.38), 50), "dcS": ((4.2, 1.75, 1.35), (0, 1.75, 1.15), 70), "dcQ": ((2.6, 3.9, 1.6), (0.5, 1.75, 1.15), 55), "dcH": ((1.75, 1.15, 1.35), (0.72, 1.42, 1.10), 55), "dcP": ((1.6, 2.75, 1.25), (0.72, 2.05, 1.15), 50), "diH": ((-0.2, 3.3, 1.75), (0.95, 1.75, 1.15), 45), "diP": ((1.9, 0.7, 1.35), (0.7, 1.95, 1.2), 45), "drF": ((6.6, 8.6, 2.9), (0, 0.6, 1.45), 50), "drS": ((4.6, 1.0, 1.75), (0, 1.55, 1.2), 42), "drA": ((3.6, -1.6, 2.1), (0.2, 1.6, 1.15), 42), "drH": ((3.0, 4.2, 1.7), (0.6, 2.0, 1.1), 50), "drT": ((0.9, 2.0, 7.0), (0, 1.99, 1.1), 60), "noseT": ((1.6, 5.6, 2.9), (0, 2.75, 1.1), 60), "noseF": ((0, 7.4, 2.2), (0, 2.6, 1.15), 60), "noseS": ((4.6, 4.3, 1.6), (0, 2.6, 1.15), 60), "guard": ((-3.4, -6.6, 1.5), (0, -7.0, 1.2), 50), "bdgR": ((3.2, -3.6, 2.15), (.15, -3.3, 1.66), 60), "bdgL": ((-3.2, -3.6, 2.15), (-.15, -3.3, 1.66), 60), "sideR": ((13, -2.0, 1.9), (0, -2.0, 1.9), 42), "cov": ((-2.6, -5.2, 2.15), (-.08, -5.45, 1.84), 60), "trL": ((-3.4, -5.0, 2.1), (-.1, -5.75, 1.82), 55), "trS": ((-6.5, -5.75, 1.85), (0, -5.75, 1.85), 80), "boomR": ((4.6, -6.6, 2.0), (.1, -4.75, 1.72), 55), "boomL": ((-4.6, -6.6, 2.0), (-.1, -4.75, 1.72), 55), "ql": ((-9.4, -12.6, 3.4), (-.1, -2.9, 1.85), 46), "qf": ((8.2, 9.6, 3.0), (.1, -1.0, 1.85), 47), "qr": ((9.4, -12.6, 3.4), (.1, -2.9, 1.85), 46), "aftR": ((1.5, -3.7, 1.15), (.28, -2.1, 1.68), 65), "aftlow": ((1.35, -2.9, .85), (.33, -1.95, 1.66), 60), "eave": ((2.9, -3.3, 1.45), (.35, -1.55, 1.78), 70), "eave2": ((1.7, -2.9, 1.25), (.40, -1.75, 1.75), 60), "eave3": ((3.6, -1.5, 1.75), (.35, -1.5, 1.80), 75), "eave4": ((.9, -4.2, 1.6), (.3, -1.9, 1.85), 60), "left": ((-1.55, -1.75, .55), (-.40, -1.62, .90), 60), "right": ((1.55, -1.75, .55), (.40, -1.62, .90), 60), "text": ((1.75, -1.95, .02), (.30, -1.74, .86), 75), "low34": ((3.4, -3.9, .35), (.25, -1.75, .98), 70), "close": ((1.45, -2.35, .45), (.40, -1.70, .87), 70), "top": ((1.5, -1.15, 1.5), (.40, -1.70, .88), 70), "side": ((4.6, -4.4, .95), (.2, -1.6, 1.15), 52), "full": ((6.8, -7.6, 1.9), (0, -1.6, 1.55), 42), "under": ((0, -4.6, .25), (0, -1.6, 1.0), 48)}
sc.render.resolution_x, sc.render.resolution_y = (820, 560) if DRAFT else (1500, 1000); sc.cycles.samples = 8 if DRAFT else 28; sc.render.threads = 5
if "--gpu" in FLAGS:
    cp_ = bpy.context.preferences.addons['cycles'].preferences; cp_.compute_device_type = 'OPTIX'; cp_.get_devices()
    for d_ in cp_.devices: d_.use = d_.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = 96; sc.cycles.denoiser = 'OPTIX'
m_ = bpy.data.materials.get("Kiowa_Rifle")                                         # the rifle texture is the game's own and not in the project: plain dark metal in previews
if m_: m_.use_nodes = True; b_ = next(n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); [m_.node_tree.links.remove(l) for l in list(b_.inputs["Base Color"].links)]; b_.inputs["Base Color"].default_value = (.03, .032, .034, 1); b_.inputs["Roughness"].default_value = .55
for q_ in FLAGS:                                                               # --v=name:x,y,z,tx,ty,tz,lens : any other camera
    if q_.startswith("--v="): n_, c_ = q_[4:].split(":"); c_ = [float(k_) for k_ in c_.split(",")]; V_[n_] = (tuple(c_[:3]), tuple(c_[3:6]), c_[6])
if "--dusk" in FLAGS:                                                              # --dusk [--lit] [--spin] : evening light, lamps burning as in the game (KiowaBuild lamps + plugin TipLights), rotors turning
    LIT = "--lit" in FLAGS; sun.data.energy = .10; fill.data.energy = .03; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .055; T_ = os.path.join(W, "tex")
    def glow(n, col): x = bpy.data.materials.new(n); x.use_nodes = True; b = x.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = 1; return x
    RED, GRN, WHT, FRM = (7.888, .203, .079), (.373, 7.92, .083), (23.97, 23.97, 23.97), (.30, 1.15, .42)
    if LIT:
        for n_, c_, e_ in (("lamp_navL", RED, 1), ("lamp_navR", GRN, 1), ("lamp_tail", WHT, .5), ("lamp_land", WHT, 0), ("lamp_top", RED, 0), ("lamp_belly", RED, 0), ("lamp_form", FRM, 0)):
            o_ = bpy.data.objects[n_]; o_.data.materials.clear(); o_.data.materials.append(glow(n_, c_)); at_ = o_.matrix_world @ (sum((Vector(q) for q in o_.bound_box), Vector())/8)
            if e_: l_ = bpy.data.objects.new(n_ + "_l", bpy.data.lights.new(n_ + "_l", "POINT")); l_.data.color = [q/max(c_) for q in c_]; l_.data.energy = 6*e_; l_.data.shadow_soft_size = .03; l_.location = at_ + Vector((.08*(1 if at_.x > .5 else -1 if at_.x < -.5 else 0), -.10 if n_ == "lamp_tail" else 0, 0)); sc.collection.objects.link(l_)
        sp = bpy.data.objects.new("spot", bpy.data.lights.new("spot", "SPOT")); sp.data.energy = 900; sp.data.spot_size = .70; sp.data.spot_blend = .5; sp.data.shadow_soft_size = .05; sp.location = (0, 3.215, .528); sp.rotation_euler = Vector((0, .788, -.616)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(sp)
    def sheet(n, base, emi, k):                                                    # the game's blur material: see-through sheet plus light, both by the sheet's alpha
        x = bpy.data.materials.new(n); x.use_nodes = True; nt = x.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; L_ = nt.links.new; out = N_('ShaderNodeOutputMaterial'); b = N_('ShaderNodeBsdfPrincipled'); L_(b.outputs[0], out.inputs[0]); t = N_('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(T_, base + ".png")); t.image.alpha_mode = 'CHANNEL_PACKED'; L_(t.outputs[0], b.inputs["Base Color"]); L_(t.outputs[1], b.inputs["Alpha"])
        if emi: e = N_('ShaderNodeTexImage'); e.image = bpy.data.images.load(os.path.join(T_, emi + ".png")); mu = N_('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; i = [q for q in mu.inputs if q.type == 'RGBA']; L_(e.outputs[0], i[0]); i[1].default_value = (0, 11.98*k, .489*k, 1); L_([q for q in mu.outputs if q.type == 'RGBA'][0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
        return x
    real = [o for o in sc.objects if o.name.startswith(("blade_seg", "tailRotorBlades")) and not o.hide_render and "blur" not in o.name]
    if "--spin" in FLAGS:
        dark = sheet("bl", "rotorblur_base", None, 0); tip_ = sheet("blt", "rotorblur_lit", "rotorblur_lit_e", .25) if LIT else dark; tail_ = sheet("tlt", "tailblur_lit", "tailblur_lit_e", .25) if LIT else dark
        for o in real:
            src = bpy.data.objects[("tailRotorBlades_blur" if o.name.startswith("tail") else o.name[:10] + "_blur")]; c = src.copy(); c.data = src.data.copy(); c.matrix_world = o.matrix_world.copy(); c.hide_render = False; o.hide_render = True; sc.collection.objects.link(c)
            c.data.materials.clear(); c.data.materials.append(tail_ if o.name.startswith("tail") else tip_ if o.name.startswith("blade_seg4") else dark)
    elif LIT:
        x = bpy.data.materials["Kiowa_Rotor"]; nt = x.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); e = nt.nodes.new('ShaderNodeTexImage'); e.image = bpy.data.images.load(os.path.join(T_, "rotor_e.png")); mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; i = [q for q in mu.inputs if q.type == 'RGBA']; nt.links.new(e.outputs[0], i[0]); i[1].default_value = (0, 7.79, .318, 1); nt.links.new([q for q in mu.outputs if q.type == 'RGBA'][0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
    sc.cycles.transparent_max_bounces = 16; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'
def bloom(p):                                                                      # what the game camera adds: light over 1 spreads into a soft halo
    import numpy as np; im = bpy.data.images.load(p); w_, h_ = im.size; a = np.empty(w_*h_*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h_, w_, 4)[..., :3].astype(np.float64); br = np.minimum(np.maximum(a - 1, 0), 12); fy, fx = np.fft.fftfreq(h_)[:, None], np.fft.rfftfreq(w_)[None]; o = a.copy()
    for sg, k_ in ((3, .30), (9, .22), (26, .16), (60, .08)): g_ = np.exp(-2*(np.pi*sg)**2*(fx*fx + fy*fy)); o += k_*np.stack([np.fft.irfft2(np.fft.rfft2(br[..., c]*1.0)*g_, s=(h_, w_)) for c in range(3)], -1)*1.0
    o = np.clip(o, 0, None); m_ = o.max(-1, keepdims=True); o = np.where(m_ > 1, o/np.maximum(m_, 1e-6)*1 + np.clip((m_ - 1)*.10, 0, .8), o); o = np.clip(o, 0, 1); o = np.where(o < .0031308, o*12.92, 1.055*np.maximum(o, 1e-9)**(1/2.4) - .055)
    r_ = bpy.data.images.new("b", w_, h_); r_.colorspace_settings.name = 'Non-Color'; r_.pixels.foreach_set(np.concatenate([o, np.ones((h_, w_, 1))], -1).astype(np.float32).ravel()); r_.filepath_raw = p[:-4] + ".png"; r_.file_format = 'PNG'; r_.save(); bpy.data.images.remove(im); os.remove(p)
for v in WANT:
    X_ = ".exr" if "--dusk" in FLAGS else ".png"; render(OUTP + "_" + v + X_, look_cam("cam_" + v, *V_[v]))
    if X_ == ".exr": bloom(OUTP + "_" + v + X_)
print("FLARE DONE")
