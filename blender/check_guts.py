# Internals check on a finished build: blender -b -P check_guts.py -- <workdir> [out|eyes|open|loose]
#  out   = nothing of the internals may show from outside on the intact aircraft (except through the exhaust, slots and glass)
#  eyes  = nothing of them may show from the pilots' seats
#  open  = per part on its own: share of the view that looks through a one-sided surface (game hides back faces)
#  loose = every internal piece must touch its own part
import bpy, sys, os, math, collections
from mathutils import Vector; from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]; W = A[0]; WHAT = A[1:] or ["out", "eyes", "open", "loose"]; HERE = os.path.dirname(os.path.abspath(__file__))
def sph(n): return [Vector((math.sqrt(1 - z*z)*math.cos(i*2.399963), math.sqrt(1 - z*z)*math.sin(i*2.399963), z)) for i in range(n) for z in (1 - (2*i + 1)/n,)]
if set(WHAT) & {"out", "eyes", "open"}:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend")); M = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.polygons and not o.name.startswith(("blade_seg", "tailRotorBlades", "MMS")) and not o.name.endswith("_col")]
    mn = lambda o: o.get("mat", "")
    def tree(L):
        """Two trees: the inner skin lies exactly on the outer one, so a single ray walk would step over both."""
        out = []
        for inner in (False, True):
            V = []; P = []; I = []
            for o in L:
                b = len(V); mats = [m.name if m else "" for m in o.data.materials]; V += [o.matrix_world @ v.co for v in o.data.vertices]
                for p in o.data.polygons:
                    if (mats[p.material_index] == "Kiowa_SkinInner") == inner: P.append(tuple(b + i for i in p.vertices)); I.append((o.name, p.index))
            out.append((BVHTree.FromPolygons(V, P), I) if P else None)
        return out, None
    def see(TT, e, d, _I, first=None):
        """First surface facing the viewer (back faces are invisible in game) and whether a back was passed on the way."""
        best = None; backs = []
        for T in TT:
            if not T: continue
            q = e.copy()
            for _ in range(60):
                h, n, k, _d = T[0].ray_cast(q, d, 60)
                if h is None: break
                s = (h - e).length
                if n.dot(d) < 0:
                    if best is None or s < best[0]: best = (s, T[1][k], h)
                    break
                backs.append((s, T[1][k], h)); q = h + d*1e-4
        lim = best[0] - 3e-4 if best else 1e9; b = [x for x in backs if x[0] < lim]
        if first is not None and b: first.append(min(b, key=lambda x: x[0]))
        return (best[1], best[2], len(b)) if best else (None, None, len(b))
    if "out" in WHAT:
        T, I = tree([o for o in M if mn(o) in ("Kiowa_Skin", "Kiowa_Guts", "Kiowa_SimpleInterior") or "Rifle" in mn(o)]); C = collections.defaultdict(list); n = 0
        for v in sph(90):
            e = Vector((0, -2, 1.5)) + v*14
            if e.z < .1: continue
            for u in sph(2500):
                t = Vector((u.x*.75, -2.2 + u.y*5.6, 1.45 + u.z*1.05)); s, h, b = see(T, e, (t - e).normalized(), I); n += 1
                if s and s[0].endswith("_guts"): C[s[0]].append(h)
        print("OUT rays", n)
        for k, L in C.items():
            g = collections.Counter((round(p.x, 1), round(p.y, 1), round(p.z, 1)) for p in L); print("OUT", k, len(L), g.most_common(6))
    if "eyes" in WHAT:
        T, I = tree([o for o in M if mn(o) in ("Kiowa_Skin", "Kiowa_Guts", "Kiowa_Cockpit", "Kiowa_TacScreen", "Kiowa_Warning", "Kiowa_Rifle")]); C = collections.defaultdict(list); n = 0
        for sx in (1, -1):
            for off in ((0, 0, 0), (.14, .08, .06), (-.14, .08, -.06), (0, .2, .02)):
                e = Vector((sx*.36 + off[0], 1.42 + off[1], 1.62 + off[2]))
                for d in sph(16000):
                    s, h, b = see(T, e, d, I); n += 1
                    if s and s[0].endswith("_guts"): C[s[0]].append(h)
        print("EYES rays", n, "hits", {k: (len(L), [tuple(round(c, 2) for c in p) for p in L[:3]]) for k, L in C.items()})
    if "open" in WHAT:
        parts = collections.defaultdict(list)
        for o in M:
            if mn(o) in ("Kiowa_Skin", "Kiowa_Guts", "Kiowa_SimpleInterior"): parts[{"exhaust": "engine", "rotorhub_visible": "rotorhub"}.get(o.get("part"), o.get("part"))].append(o)
        for p, L in sorted(parts.items()):
            T, I = tree(L); P = [o.matrix_world @ Vector(c) for o in L for c in o.bound_box]; lo = Vector([min(q[i] for q in P) for i in range(3)]); hi = Vector([max(q[i] for q in P) for i in range(3)]); c = (lo + hi)/2; r = (hi - lo).length/2; n = thru = bad = 0; W_ = collections.Counter()
            for v in sph(60):
                e = c + v*r*4
                for u in sph(500):
                    t = Vector([c[i] + u[i]*(hi[i] - lo[i])*.5 for i in range(3)]); F_ = []; s, h, b = see(T, e, (t - e).normalized(), I, F_)
                    if s or b: n += 1; bad += b > 0
                    if b:
                        W_[F_[0][1][0], tuple(round(x, 1) for x in F_[0][2])] += 1
            print("OPEN %-13s %5.1f%% of %d" % (p, 100*bad/max(n, 1), n), [(k[0], k[1], c_) for k, c_ in W_.most_common(4)])
if "loose" in WHAT:
    src = open(os.path.join(HERE, "build_kiowa.py"), encoding="utf8").read(); src = src[:src.rindex("\nmain()")]; sys.path.insert(0, HERE); sys.argv = ["x", "--", W]
    g = {"__name__": "chk", "__file__": os.path.join(HERE, "build_kiowa.py")}; exec(compile(src, "build_kiowa.py", "exec"), g); bpy.ops.wm.read_factory_settings(use_empty=True); objs, _ = g["build_all"](); bpy.context.view_layer.update()
    by = collections.defaultdict(list)
    for o in objs:
        if g["GROUP"].get(o.get("mat")) in ("Kiowa_Skin", "Kiowa_Guts", "Kiowa_SimpleInterior") and len(o.data.polygons):
            V = [o.matrix_world @ v.co for v in o.data.vertices]; by[{"exhaust": "engine", "rotorhub_visible": "rotorhub"}.get(o.get("part"), o.get("part", "fuselage"))].append((o.name, V, BVHTree.FromPolygons(V, [tuple(p.vertices) for p in o.data.polygons]), [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]))
    tot = 0
    for p, D in sorted(by.items()):
        par = list(range(len(D)))
        def root(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i in range(len(D)):
            for j in range(i):
                a, b = D[i], D[j]
                if any(a[3][k] > b[4][k] + .008 or b[3][k] > a[4][k] + .008 for k in range(3)) or root(i) == root(j): continue
                s, l = (a, b) if len(a[1]) <= len(b[1]) else (b, a)
                if a[2].overlap(b[2]) or any(l[2].find_nearest(v, .008)[0] is not None for v in s[1]) or any(s[2].find_nearest(v, .008)[0] is not None for v in l[1]): par[root(i)] = root(j)
        G = collections.defaultdict(list); [G[root(i)].append(d[0]) for i, d in enumerate(D)]; big = max(G.values(), key=len); tot += len(D)
        for v in G.values():
            if v is not big: print("LOOSE", p, v[:6], len(v))
    print("LOOSE checked", tot, "pieces in", len(by), "parts")
