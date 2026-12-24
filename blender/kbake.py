# OH-58D Kiowa Warrior - texture bake.
# blender -b -P kbake.py -- <workdir>
# Opens <workdir>/kiowa_export.blend (export frame: X right, Y forward, Z up = Unity X, Z, Y) and bakes, from
# procedural shaders, every texture KiowaBuild.Import copies from <workdir>/tex:
#   skin_ao / skin_normal / skin_metal (R metallic, A smoothness) and four liveries (base colour),
#   cockpit_ao / cockpit_base / cockpit_metal, mms_base / mms_metal, rotorblur_base.
import bpy, os, sys, math
import numpy as np

WORK = sys.argv[sys.argv.index("--") + 1]
TEX = os.path.join(WORK, "tex"); os.makedirs(TEX, exist_ok=True)
ROUNDELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref", "tex", "roundels.png")
FAST = "--fast" in sys.argv                     # low-res test run

bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_export.blend"))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.render.bake.margin = 8
sc.render.bake.use_clear = True
if sc.world is None: sc.world = bpy.data.worlds.new("World")

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

MESH = [o for o in bpy.data.objects if o.type == 'MESH']
TEMPLATE = ("blade_seg", "tailRotorBlades", "MMS")
def by_mat(name, templates=False):
    out = []
    for o in MESH:
        if not o.data.materials or o.data.materials[0] is None or o.data.materials[0].name != name: continue
        if o.name.startswith(TEMPLATE) != templates: continue
        out.append(o)
    return out
SKIN = by_mat("Kiowa_Skin"); COCK = by_mat("Kiowa_Cockpit"); MMS = [o for o in MESH if o.name in ("MMS", "MMS_yaw", "MMS_pitch")]
print("SKIN", [o.name for o in SKIN]); print("COCK", [o.name for o in COCK])

# ------------------------------------------------------------------ node builder
class NB:
    def __init__(s, mat):
        mat.use_nodes = True
        s.nt = mat.node_tree; s.nt.nodes.clear(); s.L = s.nt.links
        g = s.n('ShaderNodeNewGeometry')
        p = s.n('ShaderNodeSeparateXYZ'); s.L.new(g.outputs['Position'], p.inputs[0])
        q = s.n('ShaderNodeSeparateXYZ'); s.L.new(g.outputs['Normal'], q.inputs[0])
        s.pos = g.outputs['Position']
        s.px, s.py, s.pz = p.outputs[0], p.outputs[1], p.outputs[2]
        s.nx, s.ny, s.nz = q.outputs[0], q.outputs[1], q.outputs[2]
        a = s.n('ShaderNodeAttribute'); a.attribute_type = 'GEOMETRY'; a.attribute_name = 'region'
        s.region = a.outputs['Fac']
        s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, t): return s.nt.nodes.new(t)
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, clamp=False):
        n = s.n('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        s.set(n.inputs[0], a); s.set(n.inputs[1], b)
        return n.outputs[0]
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def mx(s, a, b): return s.m('MAXIMUM', a, b)
    def mn(s, a, b): return s.m('MINIMUM', a, b)
    def ab(s, a): return s.m('ABSOLUTE', a)
    def lt(s, a, b): return s.m('LESS_THAN', a, b)
    def gt(s, a, b): return s.m('GREATER_THAN', a, b)
    def clamp01(s, a): return s.m('ADD', a, 0.0, clamp=True)
    def ss(s, e0, e1, x):
        n = s.n('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        s.set(n.inputs['Value'], x); n.inputs['From Min'].default_value = e0; n.inputs['From Max'].default_value = e1
        return n.outputs['Result']
    def eq(s, a, v): return s.lt(s.ab(s.sub(a, v)), 0.5)
    def _mix(s, kind, fac, a, b):
        n = s.n('ShaderNodeMix'); n.data_type = kind; n.clamp_factor = True
        t = 'RGBA' if kind == 'RGBA' else 'VALUE'
        ins = [i for i in n.inputs if i.type == t]
        f = [i for i in n.inputs if i.name == 'Factor' and i.type == 'VALUE'][0]
        s.set(f, fac); s.set(ins[-2], a); s.set(ins[-1], b)
        return [o for o in n.outputs if o.type == t][0]
    def mixc(s, fac, a, b): return s._mix('RGBA', fac, a, b)
    def mixf(s, fac, a, b): return s._mix('FLOAT', fac, a, b)
    def by_region(s, table, default, color):
        v = default
        for rid, val in table.items():
            v = (s.mixc if color else s.mixf)(s.eq(s.region, rid), v, val)
        return v
    def noise(s, scale, vec=None, detail=4.0):
        n = s.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        s.set(n.inputs['Vector'], vec if vec is not None else s.pos)
        return n.outputs['Fac']
    def vec(s, x, y, z):
        n = s.n('ShaderNodeCombineXYZ'); s.set(n.inputs[0], x); s.set(n.inputs[1], y); s.set(n.inputs[2], z)
        return n.outputs[0]
    def image(s, img, vec=None, ext='REPEAT'):
        n = s.n('ShaderNodeTexImage'); n.image = img; n.extension = ext
        if vec is not None: s.set(n.inputs['Vector'], vec)
        return n
    def emit(s, col):
        if isinstance(col, (int, float)): col = (col, col, col, 1.0)
        e = s.n('ShaderNodeEmission'); s.set(e.inputs['Color'], col); e.inputs['Strength'].default_value = 1.0
        s.L.new(e.outputs[0], s.out.inputs['Surface'])
    def principled(s, normal=None):
        p = s.n('ShaderNodeBsdfPrincipled')
        if normal is not None: s.L.new(normal, p.inputs['Normal'])
        s.L.new(p.outputs[0], s.out.inputs['Surface'])

def new_img(name, size, noncolor, alpha=False):
    w, h = (size, size) if isinstance(size, int) else size
    if FAST: w, h = max(64, w // 4), max(64, h // 4)
    im = bpy.data.images.new(name, w, h, alpha=alpha)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

def save(im, file):
    im.filepath_raw = os.path.join(TEX, file + ".png"); im.file_format = 'PNG'; im.save()
    print("SAVED", file, tuple(im.size))

def bake(targets, visible, mat, img, btype, build, samples=1):
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = o not in visible
    nb = NB(mat); build(nb)
    node = nb.image(img); nb.nt.nodes.active = node
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in targets: o.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    sc.cycles.samples = samples
    bpy.ops.object.bake(type=btype, margin=8, use_clear=True, pass_filter=set())
    print("BAKED", btype, img.name)

def pixels(im):
    a = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)

def pack_metal(name, metal_img, smooth_img):
    m = pixels(metal_img); s = pixels(smooth_img)
    out = bpy.data.images.new(name, metal_img.size[0], metal_img.size[1], alpha=True); out.colorspace_settings.name = "Non-Color"
    o = np.empty_like(m); o[:, 0] = o[:, 1] = o[:, 2] = m[:, 0]; o[:, 3] = s[:, 0]
    out.pixels.foreach_set(o.ravel()); save(out, name)

# ------------------------------------------------------------------ skin geometry probes
def probe_boom(y):
    zs = []; xs = []
    for o in SKIN:
        if o.name not in ("tail_F", "tail_R"): continue
        mw = o.matrix_world
        P = [mw @ v.co for v in o.data.vertices]
        for e in o.data.edges:                        # edges crossing the y plane (the boom has few rings)
            p, q = P[e.vertices[0]], P[e.vertices[1]]
            if (p.y - y) * (q.y - y) < 0:
                t = (y - p.y) / (q.y - p.y); r = p.lerp(q, t)
                zs.append(r.z); xs.append(abs(r.x))
    return (min(zs) + max(zs)) / 2, max(zs) - min(zs), max(xs)
DECAL_Y = -3.15
boom_zc, boom_h, boom_r = probe_boom(DECAL_Y)
DECAL = 0.80 * boom_h
print("BOOM at", DECAL_Y, "zc %.3f h %.3f r %.3f decal %.3f" % (boom_zc, boom_h, boom_r, DECAL))

STATIONS = [3.05, 2.6, 1.05, 0.45, -0.25, -0.95, -1.6, -2.3, -2.95, -3.75, -4.55, -5.35, -6.15, -6.95]
LINE_W = 0.0032
SIDE_PANELS = [(-2.0, -0.6, 0.65, 1.2), (0.15, 0.95, -0.55, 0.30), (2.45, 3.0, -0.5, -0.05)]   # y0, y1, z0, z1
TOP_PANELS = [(-0.5, 0.35, -0.28, 0.28)]                                                          # y0, y1, x0, x1
H_SEAMS = [(0.62, -2.3, 1.1), (-0.62, -0.95, 2.6)]                                                # z, y0, y1

def line(nb, d, w=LINE_W): return nb.ss(w * 1.7, w * 0.5, nb.ab(d))
def rect_outline(nb, u, v, u0, u1, v0, v1):
    du = nb.sub(nb.ab(nb.sub(u, (u0 + u1) / 2)), (u1 - u0) / 2)
    dv = nb.sub(nb.ab(nb.sub(v, (v0 + v1) / 2)), (v1 - v0) / 2)
    return line(nb, nb.mx(du, dv))
def within(nb, x, a, b): return nb.mul(nb.gt(x, a), nb.lt(x, b))

def panel_mask(nb):
    acc = None
    for st in STATIONS:
        l = line(nb, nb.sub(nb.py, st)); acc = l if acc is None else nb.mx(acc, l)
    for z, y0, y1 in H_SEAMS:
        acc = nb.mx(acc, nb.mul(line(nb, nb.sub(nb.pz, z)), within(nb, nb.py, y0, y1)))
    side = nb.gt(nb.ab(nb.nx), 0.35)
    for y0, y1, z0, z1 in SIDE_PANELS:
        acc = nb.mx(acc, nb.mul(side, rect_outline(nb, nb.py, nb.pz, y0, y1, z0, z1)))
    top = nb.gt(nb.nz, 0.5)
    for y0, y1, x0, x1 in TOP_PANELS:
        acc = nb.mx(acc, nb.mul(top, rect_outline(nb, nb.py, nb.px, y0, y1, x0, x1)))
    body = nb.mul(nb.lt(nb.ab(nb.px), 0.78), nb.gt(nb.pz, -0.9))
    return nb.mul(nb.mul(acc, body), nb.eq(nb.region, 0))

def soot_mask(nb):
    # exhaust stain along the top of the aft fairing / tail boom
    up = nb.ss(0.0, 0.5, nb.nz)
    across = nb.ss(0.38, 0.05, nb.ab(nb.px))
    behind = nb.ss(-1.55, -2.0, nb.py)
    fade = nb.m('EXPONENT', nb.mul(nb.add(nb.py, 1.8), 0.85))          # 1 at the exhaust, fading aft
    streak = nb.add(0.55, nb.mul(0.45, nb.noise(6.0, nb.vec(nb.mul(nb.px, 9.0), nb.mul(nb.py, 0.4), nb.pz), 2.0)))
    return nb.clamp01(nb.mul(nb.mul(nb.mul(nb.mul(up, across), behind), nb.mn(fade, 1.0)), streak))

REGION_COL = {1: lin("3a3a3a"), 2: lin("c8140f"), 3: lin("19b030"), 4: lin("f0f0e6"), 5: lin("161616"),
              6: lin("0e0e0e"), 7: lin("0a0a0a"), 8: lin("8c8c88"), 9: lin("8a8a34"),
              23: lin("c98bb4"), 24: lin("a9bf7a"), 25: lin("c9883a")}
REGION_SMOOTH = {1: 0.55, 2: 0.85, 3: 0.85, 4: 0.85, 5: 0.15, 6: 0.05, 7: 0.10, 8: 0.50, 9: 0.35, 23: 0.92, 24: 0.92, 25: 0.92}
REGION_METAL = {1: 0.6, 8: 0.8, 23: 0.7, 24: 0.7, 25: 0.7}
LIVERIES = [("livery_boscali_drab", "4a4e34", 0), ("livery_boscali_navy", "5b6670", 0),
            ("livery_primeva_black", "1c1d1f", 1), ("livery_primeva_desert", "a58d65", 1)]

S = 2048
vis_body = SKIN + COCK

# ---- skin AO
sc.world.light_settings.distance = 0.6
skin_ao = new_img("skin_ao", S, True)
bake(SKIN, vis_body, bpy.data.materials["Kiowa_Skin"], skin_ao, 'AO', lambda nb: nb.principled(), samples=16 if FAST else 96)
save(skin_ao, "skin_ao")

# ---- skin normal (panel seams as grooves)
def b_normal(nb):
    h = nb.sub(1.0, panel_mask(nb))
    bump = nb.n('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8; bump.inputs['Distance'].default_value = 0.0025
    nb.set(bump.inputs['Height'], h)
    nb.principled(bump.outputs['Normal'])
skin_n = new_img("skin_normal", S, True)
bake(SKIN, vis_body, bpy.data.materials["Kiowa_Skin"], skin_n, 'NORMAL', b_normal)
save(skin_n, "skin_normal")

def ao_in(nb, img):
    return nb.image(img).outputs['Color']

def grime(nb, ao_img):
    ao = nb.m('POWER', ao_in(nb, ao_img), 1.0)
    dirt = nb.mul(nb.sub(1.0, ao), 0.9)
    streak = nb.noise(4.0, nb.vec(nb.mul(nb.px, 25.0), nb.mul(nb.py, 25.0), nb.mul(nb.pz, 1.2)), 3.0)
    return nb.clamp01(nb.add(dirt, nb.mul(nb.sub(streak, 0.5), 0.25)))

# ---- skin metal / smoothness
def b_metal(nb): nb.emit(nb.by_region(REGION_METAL, 0.0, False))
def b_smooth(nb):
    base = nb.by_region(REGION_SMOOTH, 0.42, False)
    g = grime(nb, skin_ao)
    v = nb.sub(nb.sub(nb.sub(base, nb.mul(panel_mask(nb), 0.22)), nb.mul(g, 0.22)), nb.mul(soot_mask(nb), 0.3))
    nb.emit(nb.clamp01(v))
mtmp = new_img("tmp_metal", S, True); stmp = new_img("tmp_smooth", S, True)
bake(SKIN, vis_body, bpy.data.materials["Kiowa_Skin"], mtmp, 'EMIT', b_metal)
bake(SKIN, vis_body, bpy.data.materials["Kiowa_Skin"], stmp, 'EMIT', b_smooth)
pack_metal("skin_metal", mtmp, stmp)

# ---- liveries
rimg = bpy.data.images.load(os.path.abspath(ROUNDELS))
BG = lin("5a645a")
def b_livery(hexcol, faction):
    def build(nb):
        col = lin(hexcol)
        mott = nb.add(0.92, nb.mul(nb.noise(2.2), 0.16))
        base = nb.mixc(1.0, (0, 0, 0, 1), col)                       # constant -> socket
        mm = nb.n('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.clamp_factor = True
        nb.set([i for i in mm.inputs if i.name == 'Factor' and i.type == 'VALUE'][0], 1.0)
        ins = [i for i in mm.inputs if i.type == 'RGBA']; nb.set(ins[0], base); nb.set(ins[1], nb.vec(mott, mott, mott))
        c = [o for o in mm.outputs if o.type == 'RGBA'][0]
        for rid, rc in REGION_COL.items():
            c = nb.mixc(nb.eq(nb.region, rid), c, rc)
        c = nb.mixc(nb.mul(panel_mask(nb), 0.45), c, (0.01, 0.01, 0.01, 1))
        c = nb.mixc(nb.mul(grime(nb, skin_ao), 0.35), c, (0.02, 0.018, 0.015, 1))
        c = nb.mixc(nb.mul(soot_mask(nb), 0.85), c, (0.012, 0.011, 0.010, 1))
        # faction roundel on both tail-boom sides (side projection; both roundels are left-right symmetric)
        a = nb.mul(nb.sub(nb.py, DECAL_Y), 1.0 / DECAL); b = nb.mul(nb.sub(nb.pz, boom_zc), 1.0 / DECAL)
        u = nb.add(nb.mul(a, 0.5), 0.25 + 0.5 * faction); v = nb.add(b, 0.5)
        img = nb.image(rimg, nb.vec(u, v, 0.0), 'CLIP')
        d = nb.n('ShaderNodeVectorMath'); d.operation = 'DISTANCE'
        nb.L.new(img.outputs['Color'], d.inputs[0]); d.inputs[1].default_value = BG[:3]
        keyed = nb.ss(0.02, 0.06, d.outputs['Value'])
        inside = nb.mul(nb.mul(nb.lt(nb.ab(a), 0.47), nb.lt(nb.ab(b), 0.47)), nb.gt(nb.ab(nb.nx), 0.4))
        mask = nb.mul(nb.mul(inside, keyed), nb.eq(nb.region, 0))
        c = nb.mixc(mask, c, img.outputs['Color'])
        nb.emit(c)
    return build
for name, hexcol, faction in LIVERIES:
    im = new_img(name, S, False)
    bake(SKIN, vis_body, bpy.data.materials["Kiowa_Skin"], im, 'EMIT', b_livery(hexcol, faction))
    save(im, name)

# ---- cockpit
COCK_COL = {10: lin("3a3d3f"), 11: lin("4b4a3a"), 12: lin("5a5a3c"), 13: lin("1a1b1c"), 14: lin("2a2c2e"),
            15: lin("101010"), 16: lin("0c0c0c"), 17: lin("08110c"), 18: lin("4e5052")}
COCK_SMOOTH = {10: 0.35, 11: 0.08, 12: 0.10, 13: 0.25, 14: 0.35, 15: 0.10, 16: 0.60, 17: 0.85, 18: 0.30}
sc.world.light_settings.distance = 0.3
cmat = bpy.data.materials["Kiowa_Cockpit"]
c_ao = new_img("cockpit_ao", S, True)
bake(COCK, vis_body, cmat, c_ao, 'AO', lambda nb: nb.principled(), samples=16 if FAST else 96)
save(c_ao, "cockpit_ao")
def b_cbase(nb):
    c = nb.by_region(COCK_COL, COCK_COL[10], True)
    c = nb.mixc(nb.mul(grime(nb, c_ao), 0.25), c, (0.015, 0.015, 0.015, 1))
    nb.emit(c)
cb = new_img("cockpit_base", S, False)
bake(COCK, vis_body, cmat, cb, 'EMIT', b_cbase); save(cb, "cockpit_base")
mtmp2 = new_img("tmp_cm", S, True); stmp2 = new_img("tmp_cs", S, True)
bake(COCK, vis_body, cmat, mtmp2, 'EMIT', lambda nb: nb.emit(0.0))
bake(COCK, vis_body, cmat, stmp2, 'EMIT', lambda nb: nb.emit(nb.clamp01(nb.sub(nb.by_region(COCK_SMOOTH, 0.3, False), nb.mul(grime(nb, c_ao), 0.15)))))
pack_metal("cockpit_metal", mtmp2, stmp2)

# ---- mast-mounted sight (template at the origin: bake it alone)
mm_mat = bpy.data.materials["Kiowa_MMS"]
sc.world.light_settings.distance = 0.3
m_ao = new_img("mms_ao_tmp", 1024, True)
bake(MMS, MMS, mm_mat, m_ao, 'AO', lambda nb: nb.principled(), samples=16 if FAST else 64)
def b_mbase(nb):
    c = nb.mixc(nb.mul(nb.sub(1.0, ao_in(nb, m_ao)), 0.6), lin("4a4d45"), (0.02, 0.02, 0.02, 1))
    nb.emit(c)
mb = new_img("mms_base", 1024, False)
bake(MMS, MMS, mm_mat, mb, 'EMIT', b_mbase); save(mb, "mms_base")
mt3 = new_img("tmp_mm", 1024, True); st3 = new_img("tmp_ms", 1024, True)
bake(MMS, MMS, mm_mat, mt3, 'EMIT', lambda nb: nb.emit(0.0))
bake(MMS, MMS, mm_mat, st3, 'EMIT', lambda nb: nb.emit(nb.sub(0.4, nb.mul(nb.sub(1.0, ao_in(nb, m_ao)), 0.3))))
pack_metal("mms_metal", mt3, st3)

# ---- rotor blur (u: 0 = leading end of a blade's sector, blade at 0.135, 1 = trailing end; v = r / tip)
W_, H_ = (256, 512)
u = (np.arange(W_) + 0.5) / W_; v = (np.arange(H_) + 0.5) / H_
U, V = np.meshgrid(u, v)                       # rows = v (bottom-up, as Blender stores pixels)
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
lead = sstep(0.0, 0.135, U)
trail = np.clip(1 - (U - 0.135) / 0.865, 0, 1) ** 1.6
rng = np.random.default_rng(7)
rows = np.convolve(rng.random(H_), np.ones(5) / 5, mode='same')
streak = 0.78 + 0.22 * rows[:, None]
radial = sstep(0.06, 0.12, V) * (0.85 + 0.15 * V)
alpha = np.clip(0.5 * lead * trail * streak * radial, 0, 1)
blur = bpy.data.images.new("rotorblur_base", W_, H_, alpha=True)
px = np.zeros((H_, W_, 4), np.float32); g = 0.03
px[..., 0] = g; px[..., 1] = g; px[..., 2] = g; px[..., 3] = alpha
blur.pixels.foreach_set(px.ravel()); save(blur, "rotorblur_base")
print("BAKE DONE")
