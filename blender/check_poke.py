import sys, os; HERE = r"C:\Users\user\Desktop\KiowaMod\blender"; sys.path.insert(0, HERE); sys.argv = ["x", "--", os.path.join(HERE, "..", "work")]
import bpy; from mathutils import Vector; from mathutils.bvhtree import BVHTree
src = open(os.path.join(HERE, "build_kiowa.py"), encoding="utf8").read(); src = src[:src.rindex("\nmain()")]
g = {"__name__": "chk", "__file__": os.path.join(HERE, "build_kiowa.py")}; exec(compile(src, "b", "exec"), g)
bpy.ops.wm.read_factory_settings(use_empty=True); objs, _ = g["build_all"](); bpy.context.view_layer.update()
V, P = [], []
for o in objs:
    if o.get("mat") == "glass": b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
bv = BVHTree.FromPolygons(V, P)
for o in objs:
    if o.get("mat") != "simple": continue
    w = []
    for p in o.data.polygons:
        q = [o.matrix_world @ o.data.vertices[i].co for i in p.vertices]
        for k in range(1, len(q) - 1):
            for i in range(9):
                for j in range(9 - i):
                    c = q[0]*(i/8) + q[k]*(j/8) + q[k+1]*(1 - i/8 - j/8); h = bv.find_nearest(c, 0.06)
                    if h[0] is not None and (h[0] - c).length < 0.05:
                        s = (c - h[0]).dot(h[1])
                        if s > -0.004: w.append((round(s*1000, 1), tuple(round(x, 2) for x in c)))
    if w: w.sort(reverse=True); print("PK", o.name, len(w), w[:3], w[-1])
