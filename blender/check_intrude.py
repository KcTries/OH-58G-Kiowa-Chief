# Outside parts must not reach into the cabin where the glass would show them: blender -b -P check_intrude.py
# Lists every exterior piece with a vertex more than 12 mm inside the nose/cabin skin (ahead of the rear bulkhead).
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.argv = ["x", "--", os.path.join(HERE, "..", "work")]
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kshape import build_pod
src = open(os.path.join(HERE, "build_kiowa.py"), encoding="utf8").read(); src = src[:src.rindex("\nmain()")]
g = {"__name__": "chk", "__file__": os.path.join(HERE, "build_kiowa.py")}; exec(compile(src, "build_kiowa.py", "exec"), g)
bpy.ops.wm.read_factory_settings(use_empty=True); objs, _ = g["build_all"]()
from kext import pod_f
pod = build_pod(); bpy.context.view_layer.update()
T = BVHTree.FromPolygons([pod.matrix_world @ v.co for v in pod.data.vertices], [tuple(p.vertices) for p in pod.data.polygons])
bad = {}
import kint
FP = {n for n in __import__("re").findall(r'"([a-z_A-Z]+)', open(os.path.join(HERE, "kint.py"), encoding="utf8").read()) if len(n) > 4}
for o in objs:
    if o.get("mat") in ("simple", "interior", "cushion", "strap", "glass_int", "screen", "tacscreen", "warn", "soldier", "cockpit", "panelface", "avionics", "gauge", "guts") or str(o.get("part")).startswith(("dash_", "rack_")) or str(o.get("part")) in ("cockpit_interior", "Kiowa_interior", "interior") or o.name.startswith(("pod_", "door_L", "door_R", "skin")) or any(o.name.startswith(n) for n in FP): continue
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        if not (1.0 < p.y < 3.5 and 0.4 < p.z < 1.95) or pod_f(p.x, p.y, p.z) >= 0: continue
        d = T.find_nearest(p)[3]
        if d > 0.012: bad[o.name] = max(bad.get(o.name, 0), d)
for n, d in sorted(bad.items(), key=lambda t: -t[1]): print("INTRUDE %s %.0f mm" % (n, d*1000))
print("INTRUDE total", len(bad))
