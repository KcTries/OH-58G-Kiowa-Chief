# Geometry helpers for the OH-58D build.
# Work space ("K-space"): X = right, Y = forward, Z = height above ground (m).
# The build converts to the export convention (front = -Y) at the very end.
import bpy, bmesh, math
from mathutils import Vector, Matrix

def pchip(points):
    """Monotone cubic interpolation through (t, v) points (t ascending or descending)."""
    pts = sorted(points)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    n = len(xs)
    if n == 1:
        return lambda t: ys[0]
    h = [xs[i+1]-xs[i] for i in range(n-1)]
    d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [0.0]*n
    m[0] = d[0]; m[-1] = d[-1]
    for i in range(1, n-1):
        if d[i-1]*d[i] <= 0: m[i] = 0.0
        else:
            w1 = 2*h[i]+h[i-1]; w2 = h[i]+2*h[i-1]
            m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    def f(t):
        if t <= xs[0]: return ys[0]
        if t >= xs[-1]: return ys[-1]
        lo, hi = 0, n-1
        while hi-lo > 1:
            mid = (lo+hi)//2
            if xs[mid] <= t: lo = mid
            else: hi = mid
        i = lo; s = (t-xs[i])/h[i]
        h00 = 2*s**3-3*s**2+1; h10 = s**3-2*s**2+s; h01 = -2*s**3+3*s**2; h11 = s**3-s**2
        return h00*ys[i]+h10*h[i]*m[i]+h01*ys[i+1]+h11*h[i]*m[i+1]
    return f

def spow(v, e):
    return math.copysign(abs(v)**e, v)

def superring(hc, w, a_up, a_dn, n_up, n_dn, seg):
    """Ring of (x, h) points; t=0 at top centre going clockwise seen from the front (right side first)."""
    pts = []
    for i in range(seg):
        t = 2*math.pi*i/seg
        s, c = math.sin(t), math.cos(t)
        n = n_up if c >= 0 else n_dn
        a = a_up if c >= 0 else a_dn
        x = w*spow(s, 2.0/n)
        y = hc + a*spow(c, 2.0/n)
        pts.append((x, y))
    return pts

def loft(name, zs, ring_fn, seg, cap_front=True, cap_back=True, tip_front=False, tip_back=False):
    """Build a lofted surface. zs: list of stations (Y values); ring_fn(z)-> list of (x,h).
    tip_*: collapse that end to a single vertex (pointed/rounded nose)."""
    bm = bmesh.new()
    rings = []
    for z in zs:
        ring = [bm.verts.new((x, z, h)) for (x, h) in ring_fn(z)]
        if len(ring) != seg: raise ValueError("loft %s: outline has %d points but seg is %d" % (name, len(ring), seg))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i+1) % seg
            # winding so normals face outward with Y forward and zs descending
            bm.faces.new((a[i], a[j], b[j], b[i]))
    def cap(ring, tip, front):
        if tip:
            c = Vector((0, 0, 0))
            for v in ring: c += v.co
            c /= len(ring)
            cv = bm.verts.new(c)
            for i in range(seg):
                j = (i+1) % seg
                if front: bm.faces.new((ring[j], ring[i], cv))
                else: bm.faces.new((ring[i], ring[j], cv))
        else:
            f = bm.faces.new(ring if not front else list(reversed(ring)))
    if cap_front: cap(rings[0], tip_front, True)
    if cap_back: cap(rings[-1], tip_back, False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    fix_normals(ob)
    return ob

def fix_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

def stations(segments):
    """segments: list of (z_start, z_end, step) -> descending list of unique stations."""
    out = []
    for z0, z1, step in segments:
        n = max(1, int(round(abs(z1-z0)/step)))
        for i in range(n+1):
            z = z0 + (z1-z0)*i/n
            if not out or abs(out[-1]-z) > 1e-6: out.append(z)
    return out

def tip_stations(z_tip, z_end, n, power=2.0):
    """Stations bunched near a rounded tip (z_tip) -> z_end."""
    return [z_tip + (z_end-z_tip)*((i/n)**power) for i in range(n+1)]

def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def tube_path(name, path, radius, seg=12, caps=True):
    """Tube along a polyline of Vectors (sharp-free if path is dense)."""
    bm = bmesh.new()
    rings = []
    n = len(path)
    prev_side = None
    for i, p in enumerate(path):
        p = Vector(p)
        if i == 0: t = (Vector(path[1]) - p)
        elif i == n-1: t = (p - Vector(path[i-1]))
        else: t = (Vector(path[i+1]) - Vector(path[i-1]))
        t.normalize()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        if prev_side is not None:
            ref = prev_side
        side = t.cross(ref).cross(t).normalized() if prev_side is not None else t.cross(ref).normalized()
        if prev_side is not None:
            side = (prev_side - t*prev_side.dot(t)).normalized()
        prev_side = side
        up = t.cross(side).normalized()
        ring = []
        for k in range(seg):
            a = 2*math.pi*k/seg
            ring.append(bm.verts.new(p + (side*math.cos(a) + up*math.sin(a))*radius))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            j = (k+1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    ob = new_obj(name, bm)
    fix_normals(ob)
    return ob

def arc_points(center, r, a0, a1, n, plane='XZ'):
    pts = []
    for i in range(n+1):
        a = a0 + (a1-a0)*i/n
        if plane == 'XZ': pts.append(Vector((center[0]+r*math.cos(a), center[1], center[2]+r*math.sin(a))))
        else: pts.append(Vector((center[0], center[1]+r*math.cos(a), center[2]+r*math.sin(a))))
    return pts

def box(name, center, size, bevel=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2]))
    ob = new_obj(name, bm)
    ob.location = Vector(center)
    if bevel > 0:
        add_bevel(ob, bevel, segs)
    return ob

def add_bevel(ob, width, segs=2, angle=40):
    m = ob.modifiers.new("bevel", 'BEVEL')
    m.width = width; m.segments = segs
    m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle)
    m.harden_normals = False
    apply_mods(ob)

def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

def cylinder(name, p0, p1, r0, r1=None, seg=16, caps=True):
    r1 = r0 if r1 is None else r1
    p0 = Vector(p0); p1 = Vector(p1)
    ax = (p1-p0).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    s = ax.cross(ref).normalized(); u = ax.cross(s).normalized()
    bm = bmesh.new()
    ra, rb = [], []
    for k in range(seg):
        a = 2*math.pi*k/seg
        d = s*math.cos(a)+u*math.sin(a)
        ra.append(bm.verts.new(p0+d*r0)); rb.append(bm.verts.new(p1+d*r1))
    for k in range(seg):
        j = (k+1) % seg
        bm.faces.new((ra[k], ra[j], rb[j], rb[k]))
    if caps:
        bm.faces.new(list(reversed(ra))); bm.faces.new(rb)
    ob = new_obj(name, bm); fix_normals(ob); return ob

def sphere(name, center, radius, seg=24, rings=12, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co = Vector((v.co.x*scale[0], v.co.y*scale[1], v.co.z*scale[2])) + Vector(center)
    return new_obj(name, bm)

def airfoil_pts(chord, thick, n=12, camber=0.0):
    """Closed airfoil outline (u along chord 0=LE..1=TE, v thickness); returns list of (u, v) in metres,
    LE at u=0, TE at u=chord; upper surface first (LE->TE) then lower (TE->LE)."""
    def yt(xc):
        return 5*thick*(0.2969*math.sqrt(xc)-0.1260*xc-0.3516*xc**2+0.2843*xc**3-0.1036*xc**4)
    xs = [0.5*(1-math.cos(math.pi*i/n)) for i in range(n+1)]
    up = [(x*chord, (yt(x)+camber*4*x*(1-x))*chord) for x in xs]
    lo = [(x*chord, (-yt(x)+camber*4*x*(1-x))*chord) for x in reversed(xs[1:-1])]
    return up + lo

def wing(name, root_le, tip_le, root_chord, tip_chord, thick, span_axis, chord_axis, thick_axis,
         n=12, camber=0.0, cap=True, round_tip=True):
    """Generic lifting surface between two leading-edge points. Axes are unit Vectors (K-space)."""
    span_axis = Vector(span_axis); chord_axis = Vector(chord_axis); thick_axis = Vector(thick_axis)
    bm = bmesh.new()
    rings = []
    for le, c in ((Vector(root_le), root_chord), (Vector(tip_le), tip_chord)):
        ring = [bm.verts.new(le + chord_axis*u + thick_axis*v) for (u, v) in airfoil_pts(c, thick, n, camber)]
        rings.append(ring)
    m = len(rings[0])
    for k in range(m):
        j = (k+1) % m
        bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k]))
    if cap:
        bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[1])))
    ob = new_obj(name, bm); fix_normals(ob)
    return ob

def join(name, obs):
    obs = [o for o in obs if o is not None]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    return ob

def set_origin(ob, p):
    p = Vector(p)
    ob.data.transform(Matrix.Translation(-(p - ob.location)))
    ob.location = p

def mirror_x(ob, name):
    me = ob.data.copy()
    me.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
    me.flip_normals()
    o2 = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o2)
    o2.location = Vector((-ob.location.x, ob.location.y, ob.location.z))
    return o2

def smooth(ob, angle=35):
    me = ob.data; ob["sm"] = float(angle)            # remembered: merge() applies it again
    for p in me.polygons: p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass

def material(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m

def assign(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)

# ---------------------------------------------------------------- lean meshes
def _pick(P, sel, err_tol, mirror=None):
    """Greedy choice of rows of P (n, m, 3) so that every dropped row stays within err_tol of the straight line between
    its kept neighbours, for all m columns. mirror(i) = index that must be kept together with i."""
    import numpy as np
    sel = sorted(sel)
    while True:
        worst, wi = err_tol, None
        for a, b in zip(sel[:-1], sel[1:]):
            if b - a < 2: continue
            A, B = P[a], P[b]; d = B - A; L2 = np.maximum((d*d).sum(-1), 1e-12); Q = P[a+1:b]
            t = np.clip(((Q - A)*d).sum(-1)/L2, 0, 1); e = np.linalg.norm(Q - (A + d*t[..., None]), axis=-1).max(1)
            k = int(e.argmax())
            if e[k] > worst: worst, wi = float(e[k]), a + 1 + k
        if wi is None: return sel
        sel = sorted(set(sel) | {wi} | ({mirror(wi)} if mirror else set()))

def loft_fit(name, zs, ring_fn, seg=192, tol=0.002, cap_front=True, cap_back=True, tip_front=False, deform=None, refine=4, strips=False):
    """Loft whose rings and lengthwise lines sit only where the surface bends: a clean quad grid within tol of the true
    shape. ring_fn(z, seg) -> outline starting at top centre; deform(array of points) may bend the result."""
    import numpy as np
    zf = []
    for a, b in zip(zs[:-1], zs[1:]): zf += [a + (b - a)*i/refine for i in range(refine)]
    zf.append(zs[-1])
    P = np.array([[(x, z, h) for (x, h) in ring_fn(z, seg)] for z in zf], float)
    if deform is not None: P = deform(P)
    C = np.concatenate([P, P[:, :1]], 1).transpose(1, 0, 2)                      # columns first, closed
    cols = _pick(C, {0, seg//4, seg//2, 3*seg//4, seg}, tol, lambda i: seg - i)[:-1]
    rows = _pick(P[:, cols], {0, len(zf) - 1}, tol)
    bm = bmesh.new(); R = []
    for r in rows:
        if r == 0 and tip_front:
            c = P[r].mean(0); R.append([bm.verts.new(c)]*len(cols))
        else: R.append([bm.verts.new(P[r, c]) for c in cols])
    n = len(cols)
    for A, B in zip(R[:-1], R[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], B[j], B[i]) if A[i] is A[j] else (A[i], A[j], B[j], B[i]))
    if cap_front and strips:                                      # bent end face: level strips from side to side
        r = R[0]
        for i in range(n//2):
            q = []
            for v in (r[i], r[(n - i) % n], r[n - i - 1], r[i + 1]):
                if v not in q: q.append(v)
            if len(q) > 2: bm.faces.new(q)
    elif cap_front and not tip_front: bm.faces.new(list(reversed(R[0])))
    if cap_back: bm.faces.new(R[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ob = new_obj(name, bm); fix_normals(ob)
    print("FIT", name, "%d rings x %d" % (len(rows), n)); return ob

def tidy_bm(bm, angle=2.0, short=0.010):
    """Remove the splinters that cutting leaves behind: merge near-flat neighbours of the same material, then collapse
    edges shorter than `short`. Material borders keep their line and corners."""
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(angle), verts=bm.verts[:], edges=bm.edges[:], use_dissolve_boundaries=False, delimit={'MATERIAL'})
    def rank(v):
        """0 = free, 1 = on a border, 2 = border corner (never moves)."""
        be = [e for e in v.link_edges if e.is_boundary or not e.is_manifold or len({f.material_index for f in e.link_faces}) > 1 or (len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6)]
        if not be: return 0
        if len(be) != 2: return 2
        a, b = [(e.other_vert(v).co - v.co).normalized() for e in be]
        return 1 if a.dot(b) < -0.94 else 2
    for _ in range(12):                                           # passes: each vertex is touched at most once per pass
        pairs = {}; used = set()
        for e in sorted((e for e in bm.edges if e.calc_length() < short), key=lambda e: e.calc_length()):
            a, b = e.verts
            if a in used or b in used: continue
            ra, rb = rank(a), rank(b)
            if ra == 2 and rb == 2: continue
            if min(ra, rb) > 0 and not (       # a border point may only slide along its own border
                    e.is_boundary or len({f.material_index for f in e.link_faces}) > 1 or e.calc_face_angle(0) > 0.6): continue
            keep, drop = (a, b) if ra >= rb else (b, a); co = keep.co.copy()
            ok = True                                             # refuse a collapse that would flip or fold a face
            for f in drop.link_faces:
                if keep in f.verts: continue
                vs = [co if v is drop else v.co for v in f.verts]; nn = Vector((0, 0, 0))
                for i in range(1, len(vs) - 1): nn += (vs[i] - vs[0]).cross(vs[i+1] - vs[0])
                if nn.length < 1e-10 or nn.normalized().dot(f.normal) < 0.9: ok = False; break
            if not ok: continue
            pairs[drop] = keep
            for v in (a, b): used.add(v); used.update(q.other_vert(v) for q in v.link_edges)
        if not pairs: break
        bmesh.ops.weld_verts(bm, targetmap=pairs); bm.normal_update()
    bad = [f for f in bm.faces if f.calc_area() < 1e-9]
    if bad: bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=list({e for f in bad for e in f.edges}))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='BEAUTY')

def tidy(ob, angle=2.0, short=0.010):
    """tidy_bm for an object whose faces carry a "region" attribute: regions are treated as materials meanwhile."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); lay = bm.faces.layers.float.get("region")
    old = {}
    if lay:
        for f in bm.faces: old[f.index] = f.material_index; f.material_index = int(f[lay])
    tidy_bm(bm, angle, short)
    if lay:
        for f in bm.faces: f[lay] = float(f.material_index); f.material_index = 0
    bm.to_mesh(ob.data); bm.free()

def seg_for(r, seg):
    """Sides a round part needs for its size (outline error stays about 1-2 mm)."""
    for lim, s in ((0.009, 6), (0.013, 8), (0.022, 10), (0.030, 14), (0.044, 18), (0.075, 24), (0.13, 28), (0.22, 32)):
        if r < lim: return min(seg, s)
    return min(seg, 32)

def lean_bm(bm, tol=0.0015, btol=0.0008, longest=0.32):
    """Thin a triangle mesh out by collapsing edges wherever the result stays within `tol` of every point of the original
    surface (`btol` along material borders, open edges and creases). Regions of different material keep their outline."""
    from mathutils.geometry import closest_point_on_tri as near_tri
    import heapq
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update(); bm.verts.index_update()
    V = [v.co.copy() for v in bm.verts]; F = {}; VF = [set() for _ in V]; M = {}; NN = {}; PT = {}; lay = bm.faces.layers.float.get("region"); reg = {}
    for i, f in enumerate(bm.faces):
        F[i] = tuple(v.index for v in f.verts); M[i] = f.material_index; NN[i] = f.normal.copy(); PT[i] = []; reg[i] = f[lay] if lay else 0
        for a in F[i]: VF[a].add(i)
    crease = {}                                                   # border / crease edges
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.link_faces[0].material_index != e.link_faces[1].material_index or e.calc_face_angle(0) > 0.45: crease[frozenset((e.verts[0].index, e.verts[1].index))] = []
    CN = [set() for _ in V]
    for k in crease: a, b = tuple(k); CN[a].add(b); CN[b].add(a)
    ring = lambda a: {q for f in VF[a] for q in F[f] if q != a}
    def attempt(a, b):
        """Try moving point a onto its neighbour b."""
        if len(CN[a]) not in (0, 2) or (CN[a] and b not in CN[a]): return False
        both = VF[a] & VF[b]
        if len(both) != len(ring(a) & ring(b)): return False
        if CN[a]:
            c = next(q for q in CN[a] if q != b)
            if c in CN[b]: return False
            u, w = V[c], V[b]; d = w - u; L = d.length_squared; pts = crease[frozenset((a, b))] + crease[frozenset((a, c))] + [V[a]]
            if L < 1e-12 or L > longest*longest: return False
            for p in pts:
                if (p - (u + d*max(0, min(1, (p - u).dot(d)/L)))).length > btol: return False
        new = {}; q0 = 1.0
        for f in VF[a]:
            A_, B_, C_ = (V[q] for q in F[f]); m = max((A_ - B_).length, (B_ - C_).length, (C_ - A_).length); q0 = min(q0, 2*(B_ - A_).cross(C_ - A_).length/2/(m*m + 1e-12))
            if f in both: continue
            t = tuple(b if q == a else q for q in F[f]); A_, B_, C_ = (V[q] for q in t); n = (B_ - A_).cross(C_ - A_); L = n.length; m = max((A_ - B_).length, (B_ - C_).length, (C_ - A_).length)
            if m > longest or L < 1e-9 or n.dot(NN[f])/L < 0.94: return False
            if L/(m*m) < 0.10 and L/(m*m) < q0*0.9: return False
            new[f] = (t, n/L, A_, B_, C_)
        if not new: return False
        have = {frozenset(F[f]) for f in VF[b] if f not in both}
        if any(frozenset(r[0]) in have for r in new.values()): return False
        by = {}
        for f in new: by.setdefault(M[f], []).append(f)
        place = []
        for f in VF[a]:
            for p in PT[f] + ([V[a]] if f == min(VF[a]) else []):
                best = 9.0
                for g in by.get(M[f], new):
                    d = (near_tri(p, *new[g][2:]) - p).length
                    if d < best: best = d; bg = g
                if best > tol: return False
                place.append((bg, p))
        for f in new: PT[f] = []
        for g, p in place: PT[g].append(p)
        for f in both:
            for q in F[f]: VF[q].discard(f)
            del F[f]
        for f, r in new.items(): F[f] = r[0]; NN[f] = r[1]; VF[b].add(f)
        VF[a] = set()
        if CN[a]:
            crease[frozenset((b, c))] = pts; del crease[frozenset((a, b))], crease[frozenset((a, c))]; CN[b].discard(a); CN[c].discard(a); CN[b].add(c); CN[c].add(b); CN[a] = set()
        return True
    n0 = len(F)
    for _ in range(4):
        H = [(min((V[a] - V[b]).length for b in ring(a)), a) for a in range(len(V)) if VF[a]]; done = 0
        for _d, a in sorted(H):
            if not VF[a]: continue
            for b in sorted(CN[a] or ring(a), key=lambda b: (V[a] - V[b]).length):
                if attempt(a, b): done += 1; break
        if done < 8: break
    out = bmesh.new(); vm = {}; l2 = out.faces.layers.float.new("region") if lay else None
    dup = set(); twice = 0
    for i, f in F.items():
        if frozenset(f) in dup: twice += 1; continue
        dup.add(frozenset(f))
        for q in f:
            if q not in vm: vm[q] = out.verts.new(V[q])
        g = out.faces.new([vm[q] for q in f]); g.material_index = M[i]
        if lay: g[l2] = reg[i]
    # straighten the triangulation: swap diagonals of nearly flat neighbours where that gives better shaped triangles
    out.normal_update()
    flat = [e for e in out.edges if len(e.link_faces) == 2 and e.link_faces[0].material_index == e.link_faces[1].material_index and e.calc_face_angle(9) < 0.012]
    fs = list({f for e in flat for f in e.link_faces})
    if fs: bmesh.ops.beautify_fill(out, faces=fs, edges=flat, use_restrict_tag=False, method='AREA')
    me = bpy.data.meshes.new("lean_tmp"); out.to_mesh(me); out.free(); bm.clear(); bm.from_mesh(me); bpy.data.meshes.remove(me); bm.normal_update()
    print("LEAN", n0, "->", len(bm.faces), "doubled faces dropped:", twice, "open edges", sum(1 for e in bm.edges if e.is_boundary)); return bm

def lean(ob, tol=0.0015, btol=0.0008, longest=0.32):
    """lean_bm for an object; a "region" face attribute is kept and treated as a border."""
    bm = bmesh.new(); bm.from_mesh(ob.data); lay = bm.faces.layers.float.get("region"); old = {}
    if lay:
        for f in bm.faces: f.material_index = old.setdefault(f[lay], len(old))
    else:
        for f in bm.faces: f.material_index = 0
    lean_bm(bm, tol, btol, longest)
    for f in bm.faces: f.material_index = 0
    bm.to_mesh(ob.data); bm.free(); return ob
