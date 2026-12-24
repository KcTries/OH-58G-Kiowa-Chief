# UV layout of the first-person cockpit (material Kiowa_Cockpit). Texel density follows what the crew sees: full near the eyes,
# falling with distance, tiny for faces nobody can see; printed faces are laid out as exact rectangles at the highest density.
# The left half shares the right half's texture wherever the shape is a true mirror image (face attribute fpmir = 1), never the print.
# build_kiowa.py calls uv_atlas_fp(); alone: blender -b -P kuv_fp.py -- <workdir>  re-lays kiowa_kspace.blend and prints densities.
import bpy, math, os, sys, collections, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import uvpack
EYES = [Vector((s*0.36 + dx, 1.42 + dy, 1.62 + dz)) for s in (1, -1) for dx, dy, dz in ((0, 0, 0), (.14, 0, 0), (-.14, 0, 0), (0, .16, 0), (0, 0, .10), (0, .05, -.12))]
OUTER = [Vector(p) for p in ((0, 6, 2.6), (3, 4.5, 2.2), (-3, 4.5, 2.2), (4, 1.6, 2.0), (-4, 1.6, 2.0), (1.6, 3.6, 3.4), (-1.6, 3.6, 3.4))]       # grenades and rack show from outside too
DECAL, HIDDEN, PRINT = 51, 0.10, 4.2
DENS = {34: 1.25, 33: 1.15, 35: 1.2, 53: 1.4, 49: 0.8, 12: 1.1, 18: 0.62, 10: 0.8, 11: 0.8, 52: 0.6, 31: 0.85}     # by region: controls sharper, big plain linings softer

def weights(obs, blockers):
    V = []; P = []
    for o in blockers:
        b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]; P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    T = BVHTree.FromPolygons(V, P); W = {}
    for o in obs:
        mw = o.matrix_world; n3 = mw.to_3x3(); me = o.data; r = me.attributes["region"].data; W[o.name] = w = []; views = EYES + (OUTER if o.name.startswith(("dash_", "rack_")) else [])
        for p in me.polygons:
            n = (n3 @ p.normal).normalized(); vs = [mw @ me.vertices[i].co for i in p.vertices]; c = sum(vs, Vector())/len(vs); best = 0; k = min(6, max(1, int(max((vs[0] - vs[1]).length, (vs[1] - vs[2]).length, (vs[2] - vs[0]).length)/0.06)))
            pts = [c] + [(vs[0]*(i + .1) + vs[1]*(j + .1) + vs[2]*(k - i - j + .1))/(k + .3) for i in range(k + 1) for j in range(k + 1 - i)]
            for e in views:
                if best and (c - e).length > 1.0: continue
                for q in pts:
                    d = q - e
                    if d.dot(n) < -0.02*d.length and T.ray_cast(e, d.normalized(), d.length - .0012)[0] is None:
                        L = min((c - e).length, (q - e).length) if e in EYES else 1.1; best = max(best, min(1.5, max(0.42, 0.75/L))); break
            w.append(best*DENS.get(int(round(r[p.index].value)), 1.0) if best else HIDDEN)
    return W

def islands(me, uv, want=lambda i: True):
    """Polygons grouped by shared UV corners."""
    par = list(range(len(me.polygons)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    seen = {}
    for p in me.polygons:
        if not want(p.index): continue
        for li in p.loop_indices:
            k = (me.loops[li].vertex_index, round(uv[li].uv.x, 6), round(uv[li].uv.y, 6)); q = seen.setdefault(k, p.index); par[f(p.index)] = f(q)
    g = collections.defaultdict(list)
    for p in me.polygons:
        if want(p.index): g[f(p.index)].append(p.index)
    return list(g.values())

def mirror_table(obs):
    """right-hand corners by position: key -> [(normal, object, polygon, loop)]"""
    D = collections.defaultdict(list)
    for o in obs:
        mw = o.matrix_world; n3 = mw.to_3x3(); me = o.data; r = me.attributes["region"].data
        for p in me.polygons:
            if (mw @ p.center).x <= 1e-4 or int(round(r[p.index].value)) == DECAL: continue
            n = (n3 @ p.normal).normalized()
            for li in p.loop_indices: c = mw @ me.vertices[me.loops[li].vertex_index].co; D[round(c.x*2000), round(c.y*2000), round(c.z*2000)].append((n, o, p.index, li))
    return D
def near(D, c):
    k = (c.x*2000, c.y*2000, c.z*2000); q = []
    for a in {math.floor(k[0] + .25), math.floor(k[0] + .75)}:
        for b in {math.floor(k[1] + .25), math.floor(k[1] + .75)}:
            for d in {math.floor(k[2] + .25), math.floor(k[2] + .75)}: q += D.get((a, b, d), [])
    return q
def match(obs, D, isl_of):
    """left-hand polygon -> loops of the mirrored corners, all in one right-hand UV island"""
    out = {}; V = []; P = []
    for o in obs:                                                    # right-hand surface: a left face only borrows where there really is one
        mw = o.matrix_world; r = o.data.attributes["region"].data
        for p in o.data.polygons:
            if (mw @ p.center).x > 1e-4 and int(round(r[p.index].value)) != DECAL: b = len(V); V += [mw @ o.data.vertices[i].co for i in p.vertices]; P.append(tuple(range(b, len(V))))
    right = BVHTree.FromPolygons(V, P)
    for o in obs:
        mw = o.matrix_world; n3 = mw.to_3x3(); me = o.data; r = me.attributes["region"].data
        for p in me.polygons:
            if (mw @ p.center).x >= -1e-4 or int(round(r[p.index].value)) == DECAL: continue
            n = (n3 @ p.normal).normalized(); n.x = -n.x; C = []; e = mw @ p.center; e.x = -e.x
            if not any(q[1].dot(n) > .9 for q in right.find_nearest_range(e, 0.0008)): continue
            for li in p.loop_indices:
                c = mw @ me.vertices[me.loops[li].vertex_index].co; c.x = -c.x; e = {}
                for (m, q, pi, l2) in near(D, c):
                    if m.dot(n) > 0.94 and q.data.attributes["region"].data[pi].value == r[p.index].value: e.setdefault(isl_of(q, pi), (m.dot(n), q, l2)); e[isl_of(q, pi)] = max(e[isl_of(q, pi)], (m.dot(n), q, l2), key=lambda t: t[0])
                C.append(e)
            k = set.intersection(*[set(e) for e in C])
            if k: k = max(k, key=lambda i: sum(e[i][0] for e in C)); out[o.name, p.index] = [(e[k][1], e[k][2]) for e in C]
    return out

def uv_atlas_fp(obs, blockers):
    W = weights(obs, blockers); print("UVFP hidden", {k: "%d/%d" % (sum(1 for x in w if x == HIDDEN), len(w)) for k, w in W.items()})
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs:
        if "UVMap" not in o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]; o.data.uv_layers["UVMap"].active_render = True; o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    for o in obs:
        if "fpmir" not in o.data.attributes: o.data.attributes.new("fpmir", 'INT', 'FACE')
    D = mirror_table(obs); pre = match(obs, D, lambda o, i: 0)                  # candidates; the partner shares the better weight
    for (n, i), q in pre.items():
        for o2, l2 in q: j = next(p.index for p in [o2.data.polygons[l2//3]] if l2 in p.loop_indices); W[o2.name][j] = max(W[o2.name][j], W[n][i])
    for step in (0, 1, 2):
        bpy.ops.object.mode_set(mode='OBJECT')
        if step == 2:                                                 # mirrored faces that straddle a seam get their own space after all
            I = {}
            for o in obs:
                for g, isl in enumerate(islands(o.data, o.data.uv_layers["UVMap"].data, lambda i, o=o: (o.name, i) not in pre)):
                    for i in isl: I[o.name, i] = (o.name, g)
            mir = match(obs, D, lambda o, i: I.get((o.name, i), (o.name, -1 - i))); left = {k for k in pre if k not in mir}; print("UVFP mirrored %d, own space after all %d" % (len(mir), len(left)))
            if not left: break
        for o in obs:
            for x in (o.data.edges, o.data.vertices): x.foreach_set("select", [False]*len(x))
            for p in o.data.polygons: p.select = ((o.name, p.index) in left if step == 2 else (o.name, p.index) not in pre and (W[o.name][p.index] == HIDDEN) == bool(step))
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
        bpy.ops.uv.smart_project(angle_limit=math.radians(52), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False, rotate_method='AXIS_ALIGNED')
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        a = o.data.attributes["fpmir"].data
        for p in o.data.polygons: a[p.index].value = int((o.name, p.index) in mir); p.select = (o.name, p.index) not in mir
        for x in (o.data.edges, o.data.vertices): x.foreach_set("select", [False]*len(x))
        for p in o.data.polygons:
            if (o.name, p.index) not in mir: p.select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    ua = ra = 0
    for o in obs:
        uv = o.data.uv_layers["UVMap"].data
        for p in o.data.polygons:
            if (o.name, p.index) in mir: continue
            a, b, c = [uv[i].uv for i in list(p.loop_indices)[:3]]; ua += abs((b - a).cross(c - a))/2; ra += p.area
    s = math.sqrt(ua/ra)                                             # uv units per metre
    for o in obs:
        me = o.data; uv = me.uv_layers["UVMap"].data; w = W[o.name]; r = me.attributes["region"].data; dec = me.uv_layers["decal"].data if "decal" in me.uv_layers else None
        for isl in islands(me, uv, lambda i: (o.name, i) not in mir):
            A = sum(me.polygons[i].area for i in isl) or 1; k = sum(w[i]*me.polygons[i].area for i in isl)/A; k = max(k, 0.6*max(w[i] for i in isl)); k = 2**(round(math.log2(k)*4)/4)
            for i in isl:
                if dec and int(round(r[i].value)) == DECAL: continue
                for li in me.polygons[i].loop_indices: uv[li].uv *= k
        if dec:
            for p in me.polygons:
                if int(round(r[p.index].value)) != DECAL: continue
                L = list(p.loop_indices); q = [(dec[i].uv.copy(), me.vertices[me.loops[i].vertex_index].co) for i in L[:3]]
                (d0, p0), (d1, p1), (d2, p2) = q; m = max((p1 - p0).length, (p2 - p0).length, (p2 - p1).length)/max((d1 - d0).length, (d2 - d0).length, (d2 - d1).length)*s*PRINT       # one print cell: same metres per decal unit both ways
                for i in L: uv[i].uv = dec[i].uv*m
    J = []; T = []
    for o in obs:
        me = o.data; uv = me.uv_layers["UVMap"].data
        for isl in islands(me, uv, lambda i: (o.name, i) not in mir): J.append((o.name, isl)); T.append(np.array([[uv[l].uv[:] for l in list(me.polygons[i].loop_indices)[:3]] for i in isl], np.float64))
    s2, place = uvpack.pack(T)
    for (n, isl), (rot, dx, dy) in zip(J, place):
        me = bpy.data.objects[n].data; uv = me.uv_layers["UVMap"].data
        for i in isl:
            for l in me.polygons[i].loop_indices: u, v = uv[l].uv*s2; uv[l].uv = ((-v if rot else u) + dx, (u if rot else v) + dy)
    for (n, i), q in mir.items():
        o = bpy.data.objects[n]; uv = o.data.uv_layers["UVMap"].data
        for li, (o2, l2) in zip(o.data.polygons[i].loop_indices, q): uv[li].uv = o2.data.uv_layers["UVMap"].data[l2].uv
    T = collections.defaultdict(lambda: [0, 0]); use = 0
    for o in obs:
        uv = o.data.uv_layers["UVMap"].data; r = o.data.attributes["region"].data
        for p in o.data.polygons:
            if (o.name, p.index) in mir: continue
            a, b, c = [uv[i].uv for i in list(p.loop_indices)[:3]]; u = abs((b - a).cross(c - a))/2; use += u
            if W[o.name][p.index] != HIDDEN: e = T[int(round(r[p.index].value))]; e[0] += u; e[1] += p.area
        o.select_set(False)
    print("UVFP fill %.0f%%  mm per texel at 2048:" % (use*100), {k: round(1000/2048/math.sqrt(u/a), 2) for k, (u, a) in sorted(T.items()) if u})

if __name__ == "__main__":
    f = os.path.join(sys.argv[sys.argv.index("--") + 1], "kiowa_kspace.blend"); bpy.ops.wm.open_mainfile(filepath=f)
    M = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and not o.name.endswith("_col")]; n = lambda o: o.data.materials[0].name
    uv_atlas_fp([o for o in M if n(o) == "Kiowa_Cockpit"], [o for o in M if n(o) in ("Kiowa_Cockpit", "Kiowa_TacScreen", "Kiowa_Warning", "Kiowa_Rifle", "Kiowa_Skin")]); bpy.ops.wm.save_as_mainfile(filepath=f); print("UVFP saved")
