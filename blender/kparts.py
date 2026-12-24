# Detailed exterior parts for the OH-58D (K-space). Builds and returns a dict name -> object.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from kgeo import *
from kshape import *

# ---------- side-view polygons (z, h) ----------
def rounded(poly, radii, seg=3):
    """Polygon with its corners turned into arcs of the given radii."""
    out = []; n = len(poly)
    for i in range(n):
        a, b, d = Vector(poly[i-1]), Vector(poly[i]), Vector(poly[(i+1) % n]); u, v = (a - b).normalized(), (d - b).normalized(); r = radii[i]
        half = 0.5*math.acos(max(-1, min(1, u.dot(v)))); c = b + (u + v).normalized()*(r/math.sin(half)); p, q = b + u*(r/math.tan(half)) - c, b + v*(r/math.tan(half)) - c
        a0 = math.atan2(p.y, p.x); da = (math.atan2(q.y, q.x) - a0 + math.pi) % (2*math.pi) - math.pi
        out += [(c.x + r*math.cos(a0 + da*k/seg), c.y + r*math.sin(a0 + da*k/seg)) for k in range(seg + 1)]
    return out
# corner order: lower front, upper front, upper rear, lower rear. Rounding from the CroAF OH-58D close-up and the Korea door-off photo (ref/doors, ref/photos/cockpit)
FRONT_DOOR_Q = [(2.35, 0.61), (1.64, 1.73), (1.09, 1.73), (1.37, 0.58)]
FRONT_WIN_Q = [(1.90, 1.13), (1.615, 1.68), (1.235, 1.68), (1.395, 1.13)]
FRONT_DOOR = rounded(FRONT_DOOR_Q, (0.075, 0.055, 0.045, 0.050)); FRONT_WIN = rounded(FRONT_WIN_Q, (0.040, 0.038, 0.038, 0.040))
VENTS = ((1.335, 1.545), (1.775, 1.225)); VENT_R = 0.048                      # round snap vents in the door window (y, h); real holes in the glass
VENT_HOLES = [[(y + VENT_R*math.cos(2*math.pi*(k + .5)/16), h + VENT_R*math.sin(2*math.pi*(k + .5)/16)) for k in range(16)] for y, h in VENTS]
DOOR_HINGE_H = (0.83, 1.52)                          # heights of the two hinges on the slanted front edge (same photos)
def door_front_y(h): a, b = FRONT_DOOR_Q[0], FRONT_DOOR_Q[1]; return a[0] + (b[0] - a[0])*(h - a[1])/(b[1] - a[1])
REAR_DOOR = [(1.31, 0.58), (1.00, 1.73), (0.04, 1.73), (0.27, 0.61)]
REAR_WIN = [(1.03, 1.14), (0.93, 1.68), (0.17, 1.68), (0.28, 1.27), (0.77, 1.14)]
WS_BOTTOM = ((3.10, 1.245), (2.20, 0.975))          # windscreen lower edge (extended)
PILLAR = ((2.42, 0.58), (1.555, 1.95))              # windscreen side boundary (ahead of the door edge)
SPLIT = ((1.345, 0.30), (1.04, 1.95))               # cockpit part / root part boundary
ROOF_WS_Z = 1.83
# Lower nose windows (Kandahar 30959, Hukou front view, Hongchailin side view, 3-view): level top edge under the riveted strap, a narrow centre
# strip that widens into the belly as it runs aft, wrapped round the flank to a leaning rear edge, with a big round corner at the back.
CHIN_TOP, CHIN_Y = 0.880, 2.50
def chin_f(x, y, h):
    """Signed distance-like value on the nose skin: > 0 inside a lower window, 0 on its edge."""
    top = CHIN_TOP - h; rear = y - (2.535 + 0.17*(h - 0.55)); inner = abs(x) - (0.108 + 0.30*(max(0.0, 3.13 - y)/0.60)**1.35)
    rnd = lambda a, b, r: r - math.hypot(max(r - a, 0.0), max(r - b, 0.0))
    return min(rnd(top, inner, 0.045), rnd(inner, rear, 0.13), rnd(top, rear, 0.035))
ROOFWIN = dict(z0=1.16, z1=1.73, x0=0.33, x1=0.565, h=1.70)     # x1: leaves the metal rail over the door that the photos show

def side_normal(p1, p2):
    dz, dh = p2[0]-p1[0], p2[1]-p1[1]
    n = Vector((0, -dh, dz)).normalized()
    return n

def side_side(p, a, b):
    """>0 if point (z,h) is left of directed line a->b in the (z,h) plane."""
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])

def in_poly(p, poly):
    z, h = p; inside = False
    n = len(poly)
    for i in range(n):
        z1, h1 = poly[i]; z2, h2 = poly[(i+1) % n]
        if (h1 > h) != (h2 > h):
            zi = z1 + (h - h1)*(z2 - z1)/(h2 - h1)
            if z < zi: inside = not inside
    return inside

def region_geom(bm, zmin, zmax, hmin, hmax, xmin=-9, xmax=9):
    faces = []
    for f in bm.faces:
        cs = [v.co for v in f.verts]
        if max(c.y for c in cs) < zmin or min(c.y for c in cs) > zmax: continue
        if max(c.z for c in cs) < hmin or min(c.z for c in cs) > hmax: continue
        if max(c.x for c in cs) < xmin or min(c.x for c in cs) > xmax: continue
        faces.append(f)
    edges = set(); verts = set()
    for f in faces:
        edges.update(f.edges); verts.update(f.verts)
    return list(verts) + list(edges) + faces

def cut_side_line(bm, a, b, margin=0.12, hmin=None, hmax=None, xside=None):
    zmin = min(a[0], b[0]) - margin; zmax = max(a[0], b[0]) + margin
    h0 = min(a[1], b[1]) - margin if hmin is None else hmin
    h1 = max(a[1], b[1]) + margin if hmax is None else hmax
    geom = region_geom(bm, zmin, zmax, h0, h1)
    if not geom: return
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector((0, a[0], a[1])), plane_no=side_normal(a, b))

def cut_plane(bm, co, no, zmin=-99, zmax=99, hmin=-99, hmax=99, xmin=-9, xmax=9):
    geom = region_geom(bm, zmin, zmax, hmin, hmax, xmin, xmax)
    if geom:
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector(co), plane_no=Vector(no))

def cut_poly(bm, poly, margin=0.06):
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i+1) % n]
        # extend the edge a little past its endpoints so corners are clean
        d = Vector((b[0]-a[0], b[1]-a[1])).normalized()*margin
        a2 = (a[0]-d.x, a[1]-d.y); b2 = (b[0]+d.x, b[1]+d.y)
        zmin = min(a2[0], b2[0]); zmax = max(a2[0], b2[0])
        hmin = min(a2[1], b2[1]); hmax = max(a2[1], b2[1])
        geom = region_geom(bm, zmin-0.02, zmax+0.02, hmin-0.02, hmax+0.02)
        # only side-ish faces (the polygons are side-view features)
        geom = [g for g in geom if not isinstance(g, bmesh.types.BMFace) or abs(g.normal.x) > 0.2]
        fs = [g for g in geom if isinstance(g, bmesh.types.BMFace)]
        es = set(); vs = set()
        for f in fs: es.update(f.edges); vs.update(f.verts)
        if fs:
            bmesh.ops.bisect_plane(bm, geom=list(vs)+list(es)+fs, dist=1e-5,
                                   plane_co=Vector((0, a[0], a[1])), plane_no=side_normal(a, b))

def nose_front(x, h):
    from kext import pod_f
    lo, hi = 2.3, NOSE_Z
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(x, m, h) <= 0: lo = m
        else: hi = m
    return 0.5*(lo + hi)

def retip(bm, front):
    """The rings of the shell all run together at the nose tip, which leaves slivers folded over each other there. Replace the patch round the
    tip by an even layout of triangles, every point on the true surface (front(x, h) = station of the nose surface)."""
    from mathutils.geometry import delaunay_2d_cdt
    B = lambda c: abs(c.x) < 0.113 and 0.715 < c.z < 0.945 and c.y > 3.30
    F = [q for q in bm.faces if CLASSES[q.material_index] == "skin_nose" and all(B(v.co) for v in q.verts)]; S = set(F)
    if not F: return
    mi = F[0].material_index; rim = [e for e in {e for q in F for e in q.edges} if sum(g in S for g in e.link_faces) == 1 and len(e.link_faces) > 1]      # (an open slit inside the patch simply closes)
    vs = list({v for e in rim for v in e.verts}); ix = {v: i for i, v in enumerate(vs)}; P = [Vector((v.co.x, v.co.z)) for v in vs]; E = [(ix[e.verts[0]], ix[e.verts[1]]) for e in rim]
    def inside(p):
        k = False
        for a, b in E:
            a, b = P[a], P[b]
            if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (p.y - a.y)*(b.x - a.x)/(b.y - a.y): k = not k
        return k
    n = len(P); G = [Vector((x, h)) for h, xs in ((0.8605, (-0.072, -0.036, 0, 0.036, 0.072)), (0.815, (-0.055, 0, 0.055)), (0.765, (-0.03, 0.03)), (0.902, (-0.05, 0, 0.05))) for x in xs]
    G = [g for g in G if inside(g) and min((g - p).length for p in P) > 0.012]
    bmesh.ops.delete(bm, geom=F, context='FACES_ONLY')                      # the rim stays
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces and not (e.verts[0] in ix and e.verts[1] in ix)], context='EDGES')
    pts, _, tris, *_ = delaunay_2d_cdt(P + G, E, [], 0, 1e-6); vs = [v for v in vs]; assert len(pts) == n + len(G), "nose tip: rim crosses itself"
    vs += [bm.verts.new((g.x, front(g.x, g.y), g.y)) for g in G]; m = 0
    for t in tris:
        c = sum((Vector(pts[i]) for i in t), Vector((0, 0)))/3
        if not inside(c): continue
        a, b, d = [vs[i] for i in t]
        if (b.co - a.co).cross(d.co - a.co).y < 0: b, d = d, b
        q = bm.faces.new((a, b, d)); q.material_index = mi; q.smooth = True; m += 1
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    print("TIDY nose tip", len(F), "->", m, "open edges", sum(1 for e in bm.edges if e.is_boundary))

def cut_curve(bm, f, near, fine=0.045):
    """Cut the mesh along the curve f = 0 (f of a point; > 0 inside) in the area near() allows."""
    for _ in range(5):                                            # short edges beside the curve, so it comes out round
        es = [e for e in bm.edges if e.calc_length() > fine and near((e.verts[0].co + e.verts[1].co)/2) and min(abs(f(v.co)) for v in e.verts) < e.calc_length()*1.1]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1); bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    surf = BVHTree.FromBMesh(bm)
    for v in bm.verts:                                            # points already almost on the curve count as on it
        v.tag = near(v.co) and abs(f(v.co)) < 0.004
    for e in list(bm.edges):
        a, b = e.verts; fa, fb = f(a.co), f(b.co)
        if a.tag or b.tag or fa*fb >= 0 or not near((a.co + b.co)/2): continue
        lo, hi = (0.0, 1.0) if fa < 0 else (1.0, 0.0)
        for _k in range(30):
            m = (lo + hi)/2
            if f(a.co.lerp(b.co, m)) < 0: lo = m
            else: hi = m
        _e, v = bmesh.utils.edge_split(e, a, lo); v.tag = True
    e = 1e-3
    for v in bm.verts:                                            # settle them on it exactly, staying on the skin
        if v.tag:
            for _k in range(3):
                g = Vector([(f(v.co + d) - f(v.co - d))/(2*e) for d in (Vector((e, 0, 0)), Vector((0, e, 0)), Vector((0, 0, e)))])
                if g.length > 1e-3: v.co = surf.find_nearest(v.co - g*(f(v.co)/g.length_squared))[0]
    for q in list(bm.faces):
        t = [v for v in q.verts if v.tag]
        if len(t) == 2 and not any(e.verts[0].tag and e.verts[1].tag for e in q.edges): bmesh.utils.face_split(q, t[0], t[1])

NOSE_Y, AFT_Y = 2.47, -0.72                          # nose breaks off below the windscreen sill; aft fuselage behind the fuel cell
CLASSES = ["skin_cockpit", "skin_root", "skin_nose", "skin_aft", "door_L", "door_R", "glass_ws", "glass_doorL", "glass_doorR",
           "glass_rear", "glass_roof", "glass_chin", "vent_hole"]

def classify(c, n):
    x, z, h = c.x, c.y, c.z
    p = (z, h)
    sidef = abs(n.x) > 0.25
    if sidef and in_poly(p, FRONT_DOOR):
        if any(in_poly(p, q) for q in VENT_HOLES): return "vent_hole"
        if in_poly(p, FRONT_WIN): return "glass_doorL" if x < 0 else "glass_doorR"
        return "door_L" if x < 0 else "door_R"
    # armed OH-58Ds have a solid aft door: no rear cabin window
    # windscreen
    if side_side(p, WS_BOTTOM[0], WS_BOTTOM[1]) < 0 and side_side(p, PILLAR[0], PILLAR[1]) < 0 \
            and z > ROOF_WS_Z and abs(x) > 0.025:
        return "glass_ws"
    if z > CHIN_Y and h < CHIN_TOP and chin_f(x, z, h) > 0: return "glass_chin"
    R = ROOFWIN
    if R['z0'] < z < R['z1'] and R['x0'] < abs(x) < R['x1'] and h > R['h'] and n.z > 0.15:
        return "glass_roof"
    if z > NOSE_Y and side_side(p, WS_BOTTOM[0], WS_BOTTOM[1]) > 0: return "skin_nose"
    if z < AFT_Y: return "skin_aft"
    return "skin_cockpit" if side_side(p, SPLIT[0], SPLIT[1]) < 0 else "skin_root"

def build_pod_split():
    pod = build_pod()
    bm = bmesh.new(); bm.from_mesh(pod.data)
    bm.normal_update()
    for poly in [FRONT_DOOR, FRONT_WIN] + VENT_HOLES: cut_poly(bm, poly, 0.004)
    cut_poly(bm, REAR_DOOR)
    cut_side_line(bm, WS_BOTTOM[0], WS_BOTTOM[1], margin=0.05, hmin=0.85, hmax=1.4)
    cut_side_line(bm, PILLAR[0], PILLAR[1], margin=0.05, hmin=0.85, hmax=2.0)
    cut_plane(bm, (0, ROOF_WS_Z, 0), (0, 1, 0), zmin=1.6, zmax=2.1, hmin=1.55)
    for sx in (1, -1):
        cut_plane(bm, (0.025*sx, 0, 0), (1, 0, 0), zmin=1.75, zmax=3.2, hmin=1.0, xmin=-0.1, xmax=0.1)
        cut_plane(bm, (ROOFWIN['x0']*sx, 0, 0), (1, 0, 0), zmin=1.05, zmax=1.85, hmin=1.6)
        cut_plane(bm, (ROOFWIN['x1']*sx, 0, 0), (1, 0, 0), zmin=1.05, zmax=1.85, hmin=1.6)
    cut_curve(bm, lambda c: chin_f(c.x, c.y, c.z), lambda c: c.y > CHIN_Y - 0.02 and c.z < CHIN_TOP + 0.06)
    cut_plane(bm, (0, ROOFWIN['z0'], 0), (0, 1, 0), zmin=1.0, zmax=1.3, hmin=1.6)
    cut_plane(bm, (0, ROOFWIN['z1'], 0), (0, 1, 0), zmin=1.6, zmax=1.85, hmin=1.6)
    cut_side_line(bm, SPLIT[0], SPLIT[1], margin=0.05)
    cut_plane(bm, (0, NOSE_Y, 0), (0, 1, 0), zmin=2.3, zmax=2.7, hmax=1.12)
    cut_plane(bm, (0, AFT_Y, 0), (0, 1, 0), zmin=-1.0, zmax=-0.5)
    bm.normal_update()
    # classify
    cls_index = {c: i for i, c in enumerate(CLASSES)}
    counts = {}
    for f in bm.faces:
        c = classify(f.calc_center_median(), f.normal)
        counts[c] = counts.get(c, 0) + 1
        f.material_index = cls_index[c]
    print("CLASSIFY", counts); n0 = len(bm.faces); tidy_bm(bm, 0.3, 0.006); n1 = len(bm.faces); lean_bm(bm, 0.0020, 0.0010, 0.40); retip(bm, nose_front); print("TIDY pod", n0, "->", n1, "->", len(bm.faces))
    pod.data.materials.clear()
    for c in CLASSES:
        pod.data.materials.append(bpy.data.materials.get("CLS_" + c) or bpy.data.materials.new("CLS_" + c))
    bm.to_mesh(pod.data); bm.free()
    # separate per class
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = pod; pod.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
    out = {}
    for o in bpy.context.selected_objects:
        if not o.data.polygons: continue
        cls = CLASSES[o.data.polygons[0].material_index] if o.data.materials[o.data.polygons[0].material_index] is None else \
            o.data.materials[o.data.polygons[0].material_index].name[4:]
        o.name = "pod_" + cls; o.data.name = o.name
        out[cls] = o
    return out
