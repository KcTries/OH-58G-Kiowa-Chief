# kmms2.py -- <outdir> : new mast sight, shaped from Commons photos (4-6 ARS 131006-A-ZF701-007 front, ROCA 620/624/636, Croatian 332, 92-00581, CCK rear view)
# and the maker's sizes (turret 25.5 in across, 47 in high). Stand-alone: writes <outdir>/mms2.blend, does not touch the aircraft.
# x = aircraft right, y = forward, z = up; everything about the ball centre C. Stages as before: MMS (column, fixed), MMS_yaw (turns), MMS_pitch + MMS_glass (turn and tilt).
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
R = 0.324; C = Vector((0, 0, 3.94)); BASE = 3.20                            # the photos give 1.06 m from the foot flange to the crown
LZ = -0.028                                                  # height of the window centres
# name, centre x, y, toe-out (degrees, + = to the aircraft right), glass radius, housing radius. Least-squares fit to three photos (work/mms2/fit2.js): both faces lie equally far
# from the ball centre. The small one (TV, laser) on the aircraft right looks straight ahead, the big one (FLIR) on its left faces 24 degrees outward
FACE = 0.363
LENS = [(n, x, (FACE - x*math.sin(math.radians(t)))/math.cos(math.radians(t)), t, g, h) for n, x, t, g, h in (("tv", 0.114, 0, 0.072, 0.116), ("flir", -0.212, -24, 0.101, 0.124))]
def frame(L): a = math.radians(L[3]); return Vector((L[1], L[2], LZ)), Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0))      # centre, normal, sideways
BUMP = (0.112, 0.056)                                         # rear fairings: centre x, half width
SEAM = Vector((0, math.sin(math.radians(45)), math.cos(math.radians(45))))   # joint plane: high at the back, low at the front
BALL_TRIS = 2050
SLOT = (0.092, math.radians(43), math.radians(52), 0.150)     # half width, front / rear end (angle from straight down), depth radius

def obj(name, bm):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def hull(pts, solid=False):
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.triangulate(bm, faces=bm.faces)
    if solid: return obj('mms2_box', bm)
    return BVHTree.FromBMesh(bm)
def sph(el, az, r=R): return Vector((r*math.cos(el)*math.sin(az), r*math.cos(el)*math.cos(az), r*math.sin(el)))
def shell(r): return [sph(math.radians(-90 + 7.5*i), math.radians(10*j), r) for i in range(25) for j in range(36)]
# ---- the front: one distance field (ball + two round housings + the casing between them), blended smoothly, so there are no joins to crease
EDGE = 0.012; SIDE, TOP = math.radians(17), math.radians(38)               # rounding of the housing edge; how fast a housing widens towards the ball at its sides / its top
BLEND, WEB = 0.048, 0.075
def smax(a, b, k): return -smin(-a, -b, k)
def corner(f, g, r): f, g = f + r, g + r; return np.minimum(np.maximum(f, g), 0) + np.hypot(np.maximum(f, 0), np.maximum(g, 0)) - r        # edge rounded with radius r
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0)/k; return np.minimum(a, b) - h*h*k*.25
def housing(P, L):
    c, n, s = (np.array(v) for v in frame(L)); d = P - c; a = -(d @ n); u = d @ s; v = d[:, 2]; rho = np.hypot(u, v) + 1e-9
    t = np.clip(v/rho, 0, 1)**1.6; b = SIDE + (TOP - SIDE)*t
    h = corner(-a, (rho - L[5] - np.clip(a, 0, None)*np.tan(b))*np.cos(b), EDGE)
    return smax(h, np.linalg.norm(P, axis=1) - (R + .140*(1 - a/.125)), .035)                                 # sinks into the ball all round instead of ending in a step
def casing(P):
    """Full, rounded chin that carries the skin across between the windows (the laser plate sits on it)."""
    x = np.maximum(np.abs(P[:, 0] + .045) - .085, 0)/.11; y = (P[:, 1] - .182)/.150; dz = P[:, 2] + .060; c = np.where(dz > 0, .20, .150); z = dz/c
    g = np.sqrt(x*x + y*y + z*z) + 1e-9; return g*(g - 1)/(np.sqrt((x/.11)**2 + (y/.150)**2 + (z/c)**2) + 1e-9)
def humps(P):
    """The two rear fairings: upright ridges, fullest a little below the middle, running out into the ball at the top."""
    y = np.clip(-P[:, 1] - .26, -.2, None)/.111; dz = P[:, 2] + .045; c = np.where(dz > 0, .17, .118); z = dz/c; g = np.sqrt(y*y + z*z) + 1e-9
    e = g*(g - 1)/(np.sqrt((y/.111)**2 + (z/c)**2) + 1e-9); w = np.abs(np.abs(P[:, 0]) - BUMP[0]) - BUMP[1] + np.clip(-P[:, 1] - .30, 0, None)*.36
    return corner(e, w*.94, .024)
def field(P):
    f = smin(humps(P), front_field(P), .022)
    for L in LENS:                                                             # nothing may swell up in front of a window face: keep each one flat right out to its rim
        c, n, s = (np.array(v) for v in frame(L)); d = P - c; a = -(d @ n); f = smax(f, -np.maximum(a, np.hypot(d @ s, d[:, 2]) - (L[5] + .006)), .005)
    return f
def front_field(P): return smin(smin(np.linalg.norm(P, axis=1) - R, casing(P), WEB), smin(housing(P, LENS[0]), housing(P, LENS[1]), BLEND), BLEND)
def front(D):
    """Distance from the centre to the skin along each unit direction."""
    lo = np.full(len(D), .30); hi = np.full(len(D), .50)
    for _ in range(22): m = (lo + hi)/2; q = field(D*m[:, None]) < 0; lo = np.where(q, m, lo); hi = np.where(q, hi, m)
    return lo
SKIN = None
def hit(t, d): h = t.ray_cast(d*1.0, -d, 1.0); return h[0].length if h[0] is not None else 0.0
def radius(d): return hit(SKIN, d.normalized())                                                            # the finished skin

def ball():
    """One skin, resampled evenly and lightly smoothed, then reduced for the game."""
    global SKIN
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1.0)
    D = np.array([v.co.normalized()[:] for v in bm.verts]); D *= front(D)[:, None]
    for v, p in zip(bm.verts, D): v.co = p
    hi = obj2("mms2_hi", bm); m = hi.modifiers.new("r", 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0042; m = hi.modifiers.new("s", 'SMOOTH'); m.factor = .5; m.iterations = 5; apply(hi)
    m = hi.modifiers.new("t", 'TRIANGULATE'); apply(hi); SKIN = BVHTree.FromPolygons([v.co for v in hi.data.vertices], [tuple(p.vertices) for p in hi.data.polygons])
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = "mms2_ball"; bpy.context.scene.collection.objects.link(lo)
    m = lo.modifiers.new("d", 'DECIMATE'); m.ratio = BALL_TRIS/len(lo.data.polygons); m.use_symmetry = False; apply(lo); return hi, lo
def apply(o):
    bpy.context.view_layer.objects.active = o; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
def loft(name, rings, cap=True, foot=True):
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0])
    for a, b in zip(V, V[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap:
        bm.faces.new(V[-1])
        if foot: bm.faces.new(V[0][::-1])
    if cap and foot: return obj(name, bm)
    bm.normal_update(); c = sum((v.co for v in V[0]), Vector())/n; up = sum((v.co for v in V[-1]), Vector())/n - c            # open foot: turn it outward by hand
    if bm.faces[:][-1].normal.dot(up) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return obj2(name, bm)
def lathe(name, prof, axis, at, seg=24, foot=True):
    """prof = [(distance along the axis, radius)]"""
    axis = Vector(axis).normalized(); u = axis.orthogonal().normalized(); w = axis.cross(u)
    return loft(name, [[Vector(at) + axis*t + (u*math.cos(2*math.pi*k/seg) + w*math.sin(2*math.pi*k/seg))*r for k in range(seg)] for t, r in prof], foot=foot)
def cut(o, c):
    m = o.modifiers.new("b", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c; apply(o); bpy.data.objects.remove(c)
def slot():
    hw, af, ar, ri = SLOT; rings = []; RS = R - .001
    for k in range(21):
        x = hw*math.cos(math.pi*(1 - k/20)); arch = (1 - math.sqrt(max(0, 1 - (x/hw)**2)))*hw/R
        a = [-(ar - arch) + (af - arch + ar - arch)*i/10 for i in range(11)]
        rings.append([Vector((x, .6*math.sin(t), -.6*math.cos(t))) for t in a] + [Vector((x, RS*math.sin(a[-1]), -RS*math.cos(a[-1])))] + [Vector((x, ri*math.sin(t), -ri*math.cos(t))) for t in [q + .26*i/10 for i, q in enumerate(a)][::-1]] + [Vector((x, RS*math.sin(a[0]), -RS*math.cos(a[0])))])
    return loft("cut_slot", rings)          # the front lip is undercut (.26) to clear the column at full tilt; RS: a corner of the cutter right at the skin, for a clean edge
def in_slot(d):
    t = math.atan2(d.y, -d.z); r = radius(d); hw, af, ar, _ = SLOT; x = d.normalized().x*r
    if abs(x) > hw + .004: return False
    arch = (1 - math.sqrt(max(0, 1 - min(1, abs(x)/hw)**2)))*hw/R; return -(ar - arch) - .012 < t < af - arch + .012
def seam():
    """Lapped joint: a raised strip with screws, following the skin; open where the slot crosses it."""
    u = Vector((1, 0, 0)); w = SEAM.cross(u); n = 160; W = .011; H = .0035; bm = bmesh.new(); prev = None; out = []
    for k in range(n + 1):
        a = 2*math.pi*k/n; d = u*math.cos(a) + w*math.sin(a)
        if in_slot(d): prev = None; continue
        q = []
        for off, h in ((-W, -.004), (-W*.85, H), (W*.85, H), (W, -.004)): e = (d*R + SEAM*off).normalized(); q.append(bm.verts.new(e*(radius(e) + h)))
        if prev:
            for i in range(3): bm.faces.new((prev[i], prev[i + 1], q[i + 1], q[i]))
        prev = q
        if k % 10 == 5:
            r = radius(d); p = d*(r + H); s = SEAM; t = d.cross(s).normalized(); ro = .0055
            out.append([[p + (s*math.cos(b) + t*math.sin(b))*ro*f + d*g for b in [2*math.pi*j/8 for j in range(8)]] for f, g in ((1, -.001), (.7, .0045))])
    st = obj("mms2_seam", bm)
    if sum(p.normal.dot(p.center) for p in st.data.polygons) < 0: st.data.flip_normals()
    return [st] + [loft("mms2_screw_%d" % i, q, foot=False) for i, q in enumerate(out)]
def plate():
    """Laser warning plate under and between the windows."""
    bm = bmesh.new(); d = lambda a, b: Vector((-.036 + a*.036, .322, -.160 + b*.025)).normalized(); n, m = 4, 2
    V = [[bm.verts.new(d(-1 + 2*i/n, -1 + 2*j/m)*(radius(d(-1 + 2*i/n, -1 + 2*j/m)) + .004)) for i in range(n + 1)] for j in range(m + 1)]
    for j in range(m):
        for i in range(n): bm.faces.new((V[j][i], V[j + 1][i], V[j + 1][i + 1], V[j][i + 1]))
    bm.normal_update()
    if bm.faces[:][0].normal.dot(d(0, 0)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    edge = [e for e in bm.edges if e.is_boundary]; x = bmesh.ops.extrude_edge_only(bm, edges=edge)
    for v in x['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co *= .975
    return obj2("mms2_placard", bm)

def build():
    hi, b = ball(); parts = [b]; glass = []; det = []                        # det = fasteners, joint strip, plate: only for the texture bake
    for L in LENS:
        c, n, s = frame(L); nm, rw, rim = L[0], L[4], L[5]
        cut(b, lathe("c", [(-.012, rw), (.05, rw)], n, c, 32))
        glass.append(lathe("mms2_win_" + nm, [(-.0050, rw + .002), (-.0045, rw + .002)], n, c, 32, foot=False))
        k0 = 8 if rw < .08 else 12
        for k in range(k0): a = 2*math.pi*(k + .5)/k0; rr = (rw + rim - EDGE)/2; det.append(lathe("mms2_rimscrew", [(-.002, .0045), (.0025, .0035)], n, c + s*(rr*math.cos(a)) + Vector((0, 0, rr*math.sin(a))), 8, foot=False))
    cut(b, slot()); det += seam() + [plate()]
    yaw = [lathe("mms2_az", [(-.176, .044), (-.146, .044)], (0, 0, 1), (0, 0, 0), 16)]
    z = lambda h: h - C.z; col = []
    col.append(lathe("mms2_column", [(z(BASE), .150), (z(BASE + .020), .150), (z(BASE + .022), .127), (z(BASE + .048), .121), (z(BASE + .225), .1025), (z(BASE + .330), .0865), (z(BASE + .43), .069), (-.235, .058), (-.185, .050), (-.172, .046)], (0, 0, 1), (0, 0, 0), 24))
    col.append(lathe("mms2_can", [(.085, .072), (.119, .072), (.122, .068), (.123, .053), (.214, .053), (.220, .048)], (0, 1, 0), (0, 0, z(BASE + .205)), 16))
    col.append(lathe("mms2_cover", [(.075, .050), (.1085, .050), (.1105, .045)], (0, -1, 0), (0, 0, z(BASE + .205)), 14))
    col.append(lathe("mms2_cleat", [(.09, .013), (.122, .013), (.124, .019), (.134, .019)], (-1, .35, 0), (0, 0, z(BASE + .235)), 8))
    G = {}
    for nm, L in (("MMS2_pitch", parts), ("DET_pitch", det), ("MMS2_glass", glass), ("MMS2_yaw", yaw), ("MMS2", col)):
        bm = bmesh.new()
        for o in L: bm.from_mesh(o.data)
        for o in L: bpy.data.objects.remove(o)
        bmesh.ops.triangulate(bm, faces=bm.faces); o = obj2(nm, bm); o.location = C; G[nm] = o
        for p in o.data.polygons: p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(38 if nm == "MMS2_pitch" else 30))
    # smooth shading of the full-density shape on the light mesh
    o = G["MMS2_pitch"]; t = BVHTree.FromPolygons([v.co for v in hi.data.vertices], [tuple(p.vertices) for p in hi.data.polygons]); me = o.data; N = [Vector(x.vector) for x in me.corner_normals]
    for p in me.polygons:
        for l in p.loop_indices:
            h = t.find_nearest(me.vertices[me.loops[l].vertex_index].co)
            if h[3] is not None and h[3] < .0016 and p.normal.dot(h[1]) > .80:
                i = min(hi.data.polygons[h[2]].vertices, key=lambda v: (hi.data.vertices[v].co - h[0]).length); N[l] = hi.data.vertices[i].normal.copy()
    me.normals_split_custom_set(N)
    hi.hide_render = True; hi.hide_viewport = True; return G, hi
def obj2(name, bm): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.read_factory_settings(use_empty=True); G, hi = build(); tot = 0
    for n, o in list(G.items()):
        if n[0] == "D": continue
        v = np.array([o.matrix_world @ x.co for x in o.data.vertices]); tot += len(o.data.polygons); print("MMS2", n, len(o.data.polygons), "tris", np.round(v.min(0), 3), np.round(v.max(0), 3))
    for a in (-30, -20, -10, 0, 10, 20, 30):
        M = Matrix.Rotation(math.radians(a), 4, 'X'); p = G["MMS2_pitch"].data
        t = BVHTree.FromPolygons([M @ v.co for v in p.vertices], [tuple(f.vertices) for f in p.polygons]); hits = 0                       # the turning neck joins the pivot inside the ball, so only the column counts
        for o in (G["MMS2"],): hits += len(t.overlap(BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])))
        near = min(t.find_nearest(v.co)[3] for v in G["MMS2"].data.vertices); print("MMS2 tilt", a, "touching", hits, "closest corner", round(near*1000), "mm")
    print("MMS2 total", tot, "(old 3573)"); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mms2.blend"))
