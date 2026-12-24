# First-person set: blender -b -P check_fp.py : pieces that float free, pieces that go through the outer glass, dash kit clearance, clear view from both eyes.
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.argv = ["x", "--", os.path.join(HERE, "..", "work")]
import bpy, math, collections; from mathutils import Vector; from mathutils.bvhtree import BVHTree
src = open(os.path.join(HERE, "build_kiowa.py"), encoding="utf8").read(); src = src[:src.rindex("\nmain()")]
g = {"__name__": "chk", "__file__": os.path.join(HERE, "build_kiowa.py")}; exec(compile(src, "b", "exec"), g)
bpy.ops.wm.read_factory_settings(use_empty=True); objs, _ = g["build_all"](); bpy.context.view_layer.update(); import kint_fp
fpm = ("interior", "cushion", "strap", "screen", "tacscreen", "warn", "soldier", "panelface", "avionics", "gauge")
def geo(o): return [o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
fps = [o for o in objs if len(o.data.polygons) and (o.get("mat") in fpm or (o.get("mat") == "cockpit" ) or str(o.get("part")).startswith(("dash_", "rack_")))]
gl = [o for o in objs if o.get("mat") == "glass"]; V, P = [], []
for o in gl: v, p = geo(o); b = len(V); V += v; P += [tuple(b + i for i in q) for q in p]
G = BVHTree.FromPolygons(V, P); print("FPSET", len(fps), "pieces")
D = [(v, BVHTree.FromPolygons(v, p), [min(q[i] for q in v) for i in range(3)], [max(q[i] for q in v) for i in range(3)]) for v, p in map(geo, fps)]
RF = [i for i, o in enumerate(fps) if o.name.startswith("rifle_")]
for i in RF:                                                          # rifles against everything else: real cuts, not contact
    for j, o in enumerate(fps):
        n = len(D[i][1].overlap(D[j][1])) if j != i else 0
        if n: print("FPCUT", fps[i].name, o.name, n)
for o, (v, *_r) in zip(fps, D):                                      # through the glass?
    w = [((q - h[0]).dot(h[1]), q) for q in v for h in [G.find_nearest(q, .06)] if h[0] is not None]; w = [x for x in w if x[0] > -.002]
    if w: m = max(w, key=lambda x: x[0]); print("THRU", o.name, len(w), round(m[0]*1000, 1), "mm", tuple(round(c, 2) for c in m[1]))
par = list(range(len(fps)))
def root(i):
    while par[i] != i: i = par[i]
    return i
T = .004
for i in range(len(fps)):
    for j in range(i):
        a, b = D[i], D[j]
        if any(a[2][k] > b[3][k] + T or b[2][k] > a[3][k] + T for k in range(3)) or root(i) == root(j): continue
        s, l = (a, b) if len(a[0]) <= len(b[0]) else (b, a)
        if a[1].overlap(b[1]) or any(l[1].find_nearest(v, T)[0] is not None for v in s[0]): par[root(i)] = root(j)
grp = collections.defaultdict(list); [grp[root(i)].append(o.name) for i, o in enumerate(fps)]; M = max(grp.values(), key=len); print("FPATTACH", len(fps), "connected", len(M))
for v in grp.values():
    if v is not M:
        vv = [q for i, o in enumerate(fps) if o.name in v for q in D[i][0]]; best = min(((h[3], fps[i].name, tuple(round(c, 3) for c in q), tuple(round(c, 3) for c in h[0])) for i, o in enumerate(fps) if o.name not in v for q in vv for h in [D[i][1].find_nearest(q, .2)] if h[0] is not None), default=None); print("FPLOOSE", len(v), v[:2], "gap to", best)
# what blocks each screen from each eye
A, B, own = [], [], []
for o, (v, *_r) in zip(fps, D):
    b = len(A); A += v; q = [tuple(b + i for i in p.vertices) for p in o.data.polygons]; B += q; own += [o.name]*len(q)
W = BVHTree.FromPolygons(A, B); ts = next(o for o in fps if o.get("mat") == "tacscreen")
for nm, ex in (("R", .36), ("L", -.36)):
    e = Vector((ex, 1.42, 1.62)); r = []
    for p in ts.data.polygons:
        q = [ts.matrix_world @ ts.data.vertices[i].co for i in p.vertices]; c = sum(q, Vector())/len(q); hit = collections.Counter(); n = 0
        if len(q) != 4: continue
        for i in range(9):
            for j in range(9):
                u, t = .04 + .115*i, .04 + .115*j; x = (q[0]*(1-u) + q[1]*u)*(1-t) + (q[3]*(1-u) + q[2]*u)*t; n += 1; h = W.ray_cast(e, (x - e).normalized(), (x - e).length - .003)
                if h[0] is not None: hit[own[h[2]]] += 1
        r.append("x%.2f h%.2f %d%%%s" % (c.x, c.z, 100 - 100*sum(hit.values())/n, " by " + ",".join(hit) if hit else ""))
    print("SEEN", nm, " | ".join(r))
