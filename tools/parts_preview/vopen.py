# the same see-through measure on the vanilla parts, as the yardstick
import json, sys, math, collections; from mathutils import Vector; from mathutils.bvhtree import BVHTree
PF = sys.argv[-1]; S = r"C:\Users\user\AppData\Local\Temp\claude\s\941897780529\scratchpad\van\parts"
def sph(n): return [Vector((math.sqrt(1 - z*z)*math.cos(i*2.399963), math.sqrt(1 - z*z)*math.sin(i*2.399963), z)) for i in range(n) for z in (1 - (2*i + 1)/n,)]
P = collections.defaultdict(list); [P[d["part"]].append(d) for d in json.load(open(S + "\\%s_mesh.json" % PF))]; out = []
for p, L in P.items():
    seen = {}; A = [([], []), ([], [])]
    for d in L:
        V = [Vector((v[0], v[2], v[1])) for v in d["v"]]; b = [len(A[0][0]), len(A[1][0])]; A[0][0].extend(V); A[1][0].extend(V)
        for t in d["tri"]:
            t = (t[0], t[2], t[1]); k = tuple(sorted(tuple(round(c, 3) for c in V[i]) for i in t)); w = 1 if k in seen else 0; seen[k] = 1; A[w][1].append(tuple(b[w] + i for i in t))
    TT = [BVHTree.FromPolygons(*a) for a in A if a[1]]; Q = A[0][0]; lo = Vector([min(q[i] for q in Q) for i in range(3)]); hi = Vector([max(q[i] for q in Q) for i in range(3)]); c = (lo + hi)/2; r = (hi - lo).length/2; n = bad = 0
    for v in sph(40):
        e = c + v*r*4
        for u in sph(300):
            d = (Vector([c[i] + u[i]*(hi[i] - lo[i])*.5 for i in range(3)]) - e).normalized(); best = None; B = []
            for T in TT:
                q = e.copy()
                for _ in range(60):
                    h, nn, k, _d = T.ray_cast(q, d, 90)
                    if h is None: break
                    s = (h - e).length
                    if nn.dot(d) < 0: best = s if best is None else min(best, s); break
                    B.append(s); q = h + d*1e-4
            b = any(s < (best - 3e-4 if best else 1e9) for s in B); n += bool(best or b); bad += b
    out.append((p, round(100*bad/max(1, n), 1)))
print("VOPEN", PF, "mean %.1f%%" % (sum(x[1] for x in out)/len(out)), sorted(out, key=lambda x: -x[1]))
