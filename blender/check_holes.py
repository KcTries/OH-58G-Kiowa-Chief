# Holes in the outside view: blender -b -P check_holes.py -- <workdir>
# Shoots rays at the assembled aircraft from 60 directions; a ray whose first hit is the back of a face has gone through a missing one.
import bpy, sys, os, math, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.join(sys.argv[sys.argv.index("--") + 1], "kiowa_kspace.blend")); bpy.context.view_layer.update()
V, P, N, G = [], [], [], []
for o in bpy.data.objects:
    m = o.get("mat", "")
    if o.type != 'MESH' or m not in ("Kiowa_Skin", "Kiowa_Glass", "Kiowa_SimpleInterior", "Kiowa_MMS") or o.name.endswith("_col"): continue
    b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]
    for p in o.data.polygons: P.append(tuple(b + i for i in p.vertices)); N.append(o.name); G.append("Glass" in m)
bv = BVHTree.FromPolygons(V, P); n = 0; bad = collections.defaultdict(list)
for k in range(60):
    z = 1 - (2*k + 1)/60; r = math.sqrt(1 - z*z); a = k*2.399963; d = Vector((r*math.cos(a), r*math.sin(a), z)); s = d.cross(Vector((0, 0, 1))).normalized(); u = s.cross(d)
    for i in range(-150, 151):
        for j in range(-45, 46):
            q = Vector((0, -1.8, 1.8)) + s*(i*0.0353 + 0.003*(j % 7)) + u*(j*0.0353 + 0.003*(i % 5)) - d*9; seen = 0
            while seen < 6:
                h = bv.ray_cast(q, d, 20)
                if h[0] is None: break
                if G[h[2]]: q = h[0] + d*0.0005; seen += 1; continue            # look on through glass
                n += 1
                if h[1].dot(d) > 0.02: bad[N[h[2]]].append(h[0])
                break
print("HOLES rays on target", n, "| back faces seen", sum(map(len, bad.values())))
for k, L in sorted(bad.items(), key=lambda e: -len(e[1])):
    c = collections.Counter((round(p.x, 1), round(p.y, 1), round(p.z, 1)) for p in L); print("HOLES", k, len(L), c.most_common(6))
