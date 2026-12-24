# Outside-view interior checks: nothing pokes through the skin/glass, nothing floats, triangle count vs the detailed set.
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from kint_simple import *
bpy.ops.wm.read_factory_settings(use_empty=True)
obs = build_simple(); bpy.context.view_layer.update(); bad = {}
for o in obs:
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        if pod_f(p.x, p.y, p.z) > -0.02: bad[o.name] = bad.get(o.name, 0) + 1
print("SI poke-through:", bad or "none", "| tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs))
D = []
for o in obs:
    V = [o.matrix_world @ v.co for v in o.data.vertices]; D.append((V, BVHTree.FromPolygons(V, [tuple(p.vertices) for p in o.data.polygons])))
par = list(range(len(obs)))
def root(i):
    while par[i] != i: i = par[i]
    return i
for i in range(len(obs)):
    for j in range(i):
        if root(i) != root(j) and (D[i][1].overlap(D[j][1]) or any(D[j][1].find_nearest(v, 0.004)[0] is not None for v in D[i][0]) or any(D[i][1].find_nearest(v, 0.004)[0] is not None for v in D[j][0])): par[root(i)] = root(j)
m = root(next(i for i, o in enumerate(obs) if o.name == "sx_floor"))
print("SI not touching the floor group:", [o.name for i, o in enumerate(obs) if root(i) != m])
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data); n = sum(e.is_boundary for e in bm.edges); bm.free()
    if n and o.name != "sx_floor": print("SI open", o.name, n)
