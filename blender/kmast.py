# Mast-top radar and jammer for the Kiowa (loadout options next to the sight): blender -b --python-exit-code 1 -P kmast.py -- <workdir> [nobake]
# Shapes from photos: radar = Longbow dome on a WAH-64 (flattened disc, finned electronics drum with looping hoses, bolted column);
# jammer = the MUMT-X antenna stack on AH-64E masts (boxes round a drum, pancake radome, top stub) with the ALQ-131 pod's black antenna faces.
# Origin = mast flange (K 0,0,3.20), x right, y forward, z up. Own file and own 2048 sheet: never touches the airframe's texture layout.
#   -> Kiowa_Mast.fbx (mast_radar, mast_jammer, *_lod1), tex/mast_{base,metal,normal,ao,paint}.png, kiowa_mast.blend
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kgeo import box, cylinder, tube_path, join, smooth
A = sys.argv[sys.argv.index("--") + 1:]; W = A[0]; BAKE = "nobake" not in A
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; V = Vector; pi = math.pi
# colour, metal, smoothness, wear colour, wear amount, takes livery colour
PAINT = {"paint": ("6a6a66", .05, .30, "8c8b85", .45, 1), "dome": ("6a6a66", 0, .22, "777570", .12, 1), "frame": ("2a2d2b", .15, .34, "6f706b", .5, 0), "steel": ("6b6d6b", .85, .5, "a3a4a0", .4, 0), "bolt": ("8b8a82", .9, .55, "b8b6ac", .3, 0),
         "radome": ("121314", 0, .30, "2c2d2e", .25, 0), "cable": ("111111", 0, .42, "2a2a2a", .2, 0), "brass": ("a8842c", .8, .5, "d0ac50", .3, 0), "plate": ("23416b", .3, .5, "8a94a0", .3, 0), "red": ("a11d18", 0, .35, "7a4a44", .3, 0)}
K_ = list(PAINT); lin1 = lambda c: ((c + .055)/1.055)**2.4 if c > .04045 else c/12.92
def lin(h): return [lin1(int(h[i:i+2], 16)/255) for i in (0, 2, 4)]
MAT = {}
for n in PAINT: MAT[n] = bpy.data.materials.new(n); MAT[n].use_nodes = True
def put(o, m): o.data.materials.clear(); o.data.materials.append(MAT[m]); return o
def cyl(r0, r1, z0, z1, m, seg=32): o = put(cylinder("c", V((0, 0, z0)), V((0, 0, z1)), r0, r1, seg=seg), m); smooth(o, 45); return o
def lathe(prof, m, seg=40, name="lathe"):
    bm = bmesh.new(); rings = []
    for r, z in prof: rings.append([bm.verts.new((0, 0, z))] if r < 1e-5 else [bm.verts.new((r*math.sin(2*pi*k/seg), r*math.cos(2*pi*k/seg), z)) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg; f = [a[k % len(a)], a[j % len(a)], b[j % len(b)], b[k % len(b)]]; bm.faces.new(list(dict.fromkeys(f)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return put(o, m) if m in MAT else o
def disc(a, b, zc, n, steps, r_in=.10):                                      # flattened disc with full, tight sides (superellipse turned round the mast)
    P = [(r_in, zc - b)]
    for k in range(steps + 1):
        t = -pi/2 + pi*k/steps; c, s = math.cos(t), math.sin(t); r = a*abs(c)**(2/n)
        if r > r_in or k == steps: P.append((r if k < steps else 0, zc + b*math.copysign(abs(s)**(2/n), s)))
    return P
def turn(o, a): o.data.transform(o.matrix_basis.copy()); o.matrix_basis = Matrix(); o.data.transform(Matrix.Rotation(-a, 4, 'Z')); return o           # a = clockwise from the nose, seen from above
def at(a, r, z): return V((r*math.sin(a), r*math.cos(a), z))
def bolts(n, r, z, d=1, s=.009, off=.5): return [put(cylinder("b", at(2*pi*(k + off)/n, r, z), at(2*pi*(k + off)/n, r, z + d*.010), s, seg=6), "bolt") for k in range(n)]
def blk(a, c, size, m, bev=.004): return turn(put(box("k", V(c), size, bevel=bev, segs=1), m), a)                                          # box built in front of the mast, then turned to angle a
def hose(pts, r=.011, m="cable"): o = put(tube_path("h", [V(p) for p in pts], r, seg=7), m); smooth(o, 60); return o
def curve(P, n=9):                                                              # smooth path through 4 control points
    P = [V(p) for p in P]; return [P[0]*(1-t)**3 + P[1]*3*t*(1-t)**2 + P[2]*3*t*t*(1-t) + P[3]*t**3 for t in (i/(n-1) for i in range(n))]
def base():                                                                     # same foot as the sight, so it sits on the hub the same way
    return [cyl(.175, .175, 0, .035, "paint", 36), *bolts(16, .158, .035, s=.0085), cyl(.150, .108, .034, .105, "paint", 36)]

def radar():
    o = base() + [cyl(.108, .104, .100, .240, "paint", 32), cyl(.112, .112, .150, .166, "steel", 32), cyl(.148, .148, .236, .262, "paint", 32), *bolts(12, .131, .262)]
    o += [cyl(.112, .112, .262, .475, "frame", 28), cyl(.142, .142, .300, .312, "frame", 28), cyl(.150, .150, .470, .492, "paint", 32), *bolts(12, .134, .470, -1), cyl(.130, .150, .490, .545, "paint", 32)]
    for k in range(24):                                                         # cooling fins round the transmitter drum
        a = 2*pi*k/24
        if k % 6 in (0,): continue                                              # gaps where the junction boxes sit
        o.append(blk(a, (0, .125, .392), (.007, .036, .150), "frame", 0))
    for q in range(4):                                                          # junction boxes with connectors, hoses looping up into the dome
        a = q*pi/2; o.append(blk(a, (0, .132, .385), (.062, .052, .125), "steel" if q % 2 else "paint"))
        for s in (-1, 1): o.append(turn(put(cylinder("p", V((s*.016, .155, .345)), V((s*.016, .172, .345)), .010, seg=8), "brass"), a))
        for da, rr in ((.36, .205), (-.36, .190)):
            b = a + pi/4 + da*.9; p = curve([at(b, .118, .325), at(b, rr + .045, .315), at(b, rr + .055, .480), at(b, rr, .548)], 9); o += [hose(p, .0105 if da > 0 else .0085), put(cylinder("f", p[0] - V((0, 0, 0)), p[0] + (p[1] - p[0]).normalized()*.028, .015, seg=8), "brass"), put(cylinder("f", p[-1] - V((0, 0, .022)), p[-1] + V((0, 0, .004)), .0155, seg=8), "brass")]
    d = lathe(disc(.440, .170, .705, 2.65, 22), "dome", 48); smooth(d, 60); o.append(d)
    for k in range(8): o.append(blk(2*pi*(k + .5)/8, (0, .315, .562), (.050, .034, .024), "frame"))                                         # latches of the lower access cover
    o += [cyl(.030, .026, .872, .882, "steel", 12)] + [put(cylinder("l", at(a, .20, .866), at(a, .20, .880), .011, seg=8), "bolt") for a in (0, 2*pi/3, 4*pi/3)]     # lifting points on top
    return o

def jammer():
    o = base() + [cyl(.108, .104, .100, .215, "paint", 32), cyl(.165, .165, .212, .238, "paint", 32), *bolts(16, .150, .238), cyl(.165, .165, .590, .614, "paint", 32), *bolts(16, .150, .590, -1)]
    o.append(turn(put(cylinder("drum", V((0, 0, .236)), V((0, 0, .592)), .148, seg=8), "paint"), pi/8))
    for q in range(4):
        a = q*pi/2                                                              # black antenna faces looking ahead, right, back and left
        o += [blk(a, (0, .146, .415), (.158, .036, .250), "paint", .006), blk(a, (0, .184, .445), (.128, .060, .150), "radome", .020), blk(a, (0, .172, .325), (.100, .034, .050), "radome", .012)]
        for sx in (-1, 1):
            for z in (.302, .528): o.append(turn(put(cylinder("b", V((sx*.068, .162, z)), V((sx*.068, .171, z)), .007, seg=6), "bolt"), a))
        b = a + pi/4                                                            # finned power amplifiers between them, each with its cable from the column
        o.append(blk(b, (0, .158, .430), (.088, .046, .215), "paint", .005))
        for k in range(8): o.append(blk(b, (0, .190, .352 + k*.0235), (.078, .026, .0075), "frame", 0))
        o.append(turn(put(cylinder("p", V((0, .166, .324)), V((0, .166, .304)), .014, seg=8), "brass"), b))
        o.append(hose(curve([at(b, .166, .306), at(b, .170, .245), at(b, .215, .205), at(b, .100, .165)]), .0095)); o.append(put(cylinder("p2", at(b, .099, .165), at(b, .122, .168), .015, seg=8), "steel"))
    d = lathe(disc(.238, .084, .712, 2.5, 16), "dome", 40); smooth(d, 60); o += [cyl(.120, .150, .612, .640, "paint", 28), d]
    o += [cyl(.066, .060, .790, .812, "paint", 24), *bolts(8, .053, .812, s=.006), cyl(.043, .043, .810, .905, "radome", 20), cyl(.047, .036, .905, .930, "radome", 20)]
    for a in (pi/8*3, pi/8*11):                                                 # red RF warning diamonds, like the vanilla ECM pod's
        r = put(box("dia", V((0, 0, 0)), (.034, .003, .034)), "red"); r.data.transform(r.matrix_basis.copy()); r.matrix_basis = Matrix(); r.data.transform(Matrix.Translation((0, .1105, .180)) @ Matrix.Rotation(pi/4, 4, 'Y')); o.append(turn(r, a))
    o.append(blk(pi, (0, .1085, .180), (.052, .004, .032), "plate", 0)); return o

heads = []
for n, f in (("mast_radar", radar), ("mast_jammer", jammer)):
    o = join(n, f()); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); bpy.ops.object.select_all(action='DESELECT'); smooth(o, 45); heads.append(o)
    c = [v.co for v in o.data.vertices]; print("HEAD", n, sum(len(p.vertices) - 2 for p in o.data.polygons), "tris, radius %.2f, height %.2f" % (max(math.hypot(v.x, v.y) for v in c), max(v.z for v in c)))
for o in heads: o.select_set(True); (o.data.uv_layers.new(name="UVMap") if not o.data.uv_layers else None)
bpy.context.view_layer.objects.active = heads[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.003, area_weight=.2, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.003); bpy.ops.object.mode_set(mode='OBJECT')

class N:                                                                        # tiny arithmetic on shader nodes
    def __init__(s, t, k): s.t, s.k = t, k
    def op(s, o, *a):
        m = s.t.nodes.new('ShaderNodeMath'); m.operation = o
        for i, x in enumerate((s,) + a): (s.t.links.new(x.k, m.inputs[i]) if isinstance(x, N) else setattr(m.inputs[i], 'default_value', x))
        return N(s.t, m.outputs[0])
    def __add__(s, b): return s.op('ADD', b)
    def __sub__(s, b): return s.op('SUBTRACT', b)
    def __mul__(s, b): return s.op('MULTIPLY', b)
    def line(s, at_, w): return (s - at_).op('ABSOLUTE').op('LESS_THAN', w)
def marks(t):
    """panel seams + rivets of both domes (height) and stencils (ink): texture work only, no geometry"""
    c = t.nodes.new('ShaderNodeTexCoord'); x_ = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(c.outputs['Object'], x_.inputs[0]); x, y, z = (N(t, x_.outputs[i]) for i in range(3))
    oi = t.nodes.new('ShaderNodeObjectInfo'); rad = N(t, oi.outputs['Object Index']).op('LESS_THAN', 1.5); jam = rad.op('MULTIPLY', -1.0) + 1.0
    r = (x*x + y*y).op('SQRT'); a = y.op('ARCTAN2', x)
    def rivets(n, z0, s=.0042): f = (a*(n/(2*pi))).op('FRACT') - .5; d = f*r*(2*pi/n); dz = z - z0; return (d*d + dz*dz).op('SQRT').op('LESS_THAN', s)
    out = r.op('GREATER_THAN', .20)
    seam = (z.line(.612, .0022).op('MAXIMUM', (a*(4/(2*pi))).op('FRACT').line(.5, .0012)*z.op('LESS_THAN', .612)))*rad*out
    hatch = (x.line(0, .075)*z.line(.735, .046) - x.line(0, .072)*z.line(.735, .043)).op('MAXIMUM', 0.0)*y.op('LESS_THAN', 0.0)*rad*out
    seam = seam.op('MAXIMUM', hatch).op('MAXIMUM', z.line(.668, .0020)*jam*out).op('MAXIMUM', (r.line(.150, .0018)*z.op('GREATER_THAN', .76)*jam)); riv = (rivets(48, .598)*rad*out).op('MAXIMUM', rivets(28, .656, .0036)*jam*out)
    im = bpy.data.images.load(os.path.join(W, "tex", "mast_ink.png"), check_existing=True); im.colorspace_settings.name = 'Non-Color'; ink = None
    def stamp(cx, cz, w, h, tile, side, which, su=1):                           # one quarter of the stencil picture, projected flat onto a side
        nonlocal ink
        u = (x - cx)*(su/w) + .5; v = (z - cz)*(1/h) + .5; ok = u.line(.5, .49)*v.line(.5, .49)*(y.op('GREATER_THAN', .03) if side > 0 else y.op('LESS_THAN', -.03))*which
        cb = t.nodes.new('ShaderNodeCombineXYZ'); t.links.new((u*.5 + tile[0]*.5).k, cb.inputs[0]); t.links.new((v*.5 + tile[1]*.5).k, cb.inputs[1]); ti = t.nodes.new('ShaderNodeTexImage'); ti.image = im; ti.extension = 'CLIP'; t.links.new(cb.outputs[0], ti.inputs[0])
        q = N(t, ti.outputs[0])*ok; ink = q if ink is None else ink.op('MAXIMUM', q)
    stamp(-.17, .700, .130, .062, (0, 1), -1, rad*out, 1); stamp(.17, .735, .150, .075, (1, 1), -1, rad*out, 1); stamp(0, .735, .170, .085, (1, 1), 1, rad*out, -1)
    stamp(.0, .725, .150, .075, (1, 0), 1, jam*out, -1); stamp(.0, .725, .110, .055, (0, 0), -1, jam*out, 1)
    return seam, riv, ink
heads[0].pass_index = 1; heads[1].pass_index = 2
S = 2048
if BAKE:
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; r.threads_mode = 'FIXED'; r.threads = 8; sc.cycles.use_denoising = False
    for i, o in enumerate(heads): o.location.x = i*2.0
    def pas(name, samples, what):
        im = bpy.data.images.new(name, S, S, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        for n in PAINT:
            t = MAT[n].node_tree; t.nodes.clear(); Q = t.nodes.new; L = t.links.new; out = Q('ShaderNodeOutputMaterial'); img = Q('ShaderNodeTexImage'); img.image = im; t.nodes.active = img
            if what == 'normal':
                b = Q('ShaderNodeBevel'); b.inputs[0].default_value = .0025; b.samples = 8; no = Q('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 260; bp = Q('ShaderNodeBump'); bp.inputs['Strength'].default_value = .05; bp.inputs['Distance'].default_value = .001; L(no.outputs[0], bp.inputs['Height']); L(b.outputs[0], bp.inputs['Normal']); last = bp
                if n == 'dome':
                    se, ri, _ = marks(t)
                    for h, dist in ((se, -.0016), (ri, .0013)): q = Q('ShaderNodeBump'); q.inputs['Strength'].default_value = 1; q.inputs['Distance'].default_value = abs(dist); q.invert = dist < 0; L(h.k, q.inputs['Height']); L(last.outputs[0], q.inputs['Normal']); last = q
                d = Q('ShaderNodeBsdfDiffuse'); L(last.outputs[0], d.inputs['Normal']); L(d.outputs[0], out.inputs[0]); continue
            e = Q('ShaderNodeEmission'); L(e.outputs[0], out.inputs[0])
            if what == 'ao': a = Q('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .12; a.samples = 16; L(a.outputs['AO'], e.inputs[0])
            if what == 'edge':
                b = Q('ShaderNodeBevel'); b.inputs[0].default_value = .0035; b.samples = 12; g = Q('ShaderNodeNewGeometry'); dp = Q('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; L(b.outputs[0], dp.inputs[0]); L(g.outputs['Normal'], dp.inputs[1]); L(dp.outputs['Value'], e.inputs[0])
            if what == 'noise':
                g = Q('ShaderNodeTexCoord'); cx = Q('ShaderNodeCombineXYZ')
                for k_, s_ in enumerate((7, 45, 240)): no = Q('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = s_; no.inputs['Detail'].default_value = 4; L(g.outputs['Object'], no.inputs['Vector']); L(no.outputs[0], cx.inputs[k_])
                L(cx.outputs[0], e.inputs[0])
            if what == 'id': e.inputs[0].default_value = (K_.index(n)/16, 1, 0, 1)
            if what == 'marks':
                if n == 'dome': cx = Q('ShaderNodeCombineXYZ'); [L(m.k, cx.inputs[k_]) for k_, m in enumerate(marks(t))]; L(cx.outputs[0], e.inputs[0])
                else: e.inputs[0].default_value = (0, 0, 0, 1)
        sc.cycles.samples = samples; bpy.ops.object.bake(type='NORMAL' if what == 'normal' else 'EMIT', margin=10, use_clear=True); a = np.empty(S*S*4, np.float32); im.pixels.foreach_get(a); return a.reshape(S, S, 4)
    ident = pas("id", 1, 'id'); ao = pas("ao", 12, 'ao')[..., 0]; edge = 1 - pas("edge", 12, 'edge')[..., 0]; no = pas("noise", 1, 'noise')[..., :3]; mk = pas("marks", 8, 'marks')[..., :3]; nr = pas("nrm", 12, 'normal')[..., :3]
    idx = np.rint(ident[..., 0]*16).astype(int).clip(0, len(K_) - 1); P = list(PAINT.values()); pick = lambda k: np.array([p[k] for p in P], np.float32)[idx]
    col = np.array([lin(p[0]) for p in P], np.float32)[idx]; wc = np.array([lin(p[3]) for p in P], np.float32)[idx]; mt, sm, wa, lv = pick(1), pick(2), pick(4), pick(5); n0, n1, n2 = no[..., 0], no[..., 1], no[..., 2]
    worn = np.clip((edge*3.2 - .10)*(.35 + 1.6*np.clip(n1 - .38, 0, 1)*2), 0, 1)*wa; worn = np.maximum(worn, np.clip((n2*.5 + n1*.5 - .62)*16, 0, 1)*wa*.3); grime = np.clip((1 - ao)*1.0 + (n0 - .5)*.45, 0, 1); seam, riv, ink = mk[..., 0], mk[..., 1], np.clip(mk[..., 2], 0, 1)
    col = col*(.86 + .28*n0)[..., None]; col = col*(1 - worn[..., None]) + wc*worn[..., None]; col = col*(1 - .6*grime[..., None]) + np.array(lin("1b1913"), np.float32)*.25*grime[..., None]; col = col*(1 - .55*seam[..., None]); col = col*(1 - ink[..., None]) + .012*ink[..., None]
    paint = lv*(.80 + .26*n0)*(1 - .45*grime)*(1 - worn*.9)*(1 - .5*seam)*(1 - ink)                         # 1 = the aircraft's paint colour, 0 = the part's own colour
    mt = np.clip(mt + worn*.5, 0, 1)*(1 - .5*grime); sm = np.clip(sm + worn*.12 - .14*grime + (n1 - .5)*.10, .05, .8); s8 = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-6, 1)**(1/2.4) - .055)
    def save(a, n): im = bpy.data.images.new("o_" + n, S, S, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(W, "tex", n + ".png"); im.file_format = 'PNG'; im.save()
    one = np.ones((S, S, 1), np.float32); g3 = lambda q: np.stack([q, q, q, one[..., 0]], 2)
    save(np.concatenate([s8(col), one], 2), "mast_base"); save(np.stack([mt, mt, mt, sm], 2), "mast_metal"); save(np.concatenate([nr, one], 2), "mast_normal"); save(g3(.35 + .65*ao), "mast_ao"); save(g3(paint), "mast_paint")
    u = ident[..., 1] > .5; print("BAKED fill %.2f painted %.2f seam px %d ink px %d ao %.2f" % (u.mean(), (paint > .5)[u].mean(), (seam > .5).sum(), (ink > .5).sum(), ao[u].mean()))
    for o in heads: o.location.x = 0
fin = bpy.data.materials.new("Kiowa_Mast"); lod = bpy.data.materials.new("LOD")
for o in heads:
    o.data.materials.clear(); o.data.materials.append(fin)
    for p in o.data.polygons: p.material_index = 0
lods = [lathe([(0, 0), (.14, 0), (.11, .25), (.13, .53), (.33, .54), (.44, .70), (.33, .87), (0, .875)], "", 9, "mast_radar_lod1"), lathe([(0, 0), (.14, 0), (.11, .21), (.19, .25), (.19, .59), (.238, .71), (.17, .79), (.045, .80), (.04, .93), (0, .93)], "", 8, "mast_jammer_lod1")]
for o in lods: o.data.materials.append(lod); o.data.uv_layers.new(name="UVMap"); print("LOD", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "tris")
allobs = heads + lods; bpy.ops.object.select_all(action='DESELECT')
for o in allobs: o.select_set(True)
bpy.context.view_layer.objects.active = allobs[0]; bpy.context.view_layer.update(); assert all(o.matrix_world == Matrix() for o in allobs)
bpy.ops.export_scene.fbx(filepath=os.path.join(W, "Kiowa_Mast.fbx"), use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', bake_space_transform=True, apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', add_leaf_bones=False, use_mesh_modifiers=True, use_custom_props=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, "kiowa_mast.blend")); print("OK", len(allobs))
