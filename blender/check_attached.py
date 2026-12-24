# Every exterior piece must touch the airframe: blender -b -P check_attached.py
# Builds the pieces unmerged, links those that intersect or lie within 4 mm, and lists anything not connected to the fuselage.
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.argv = ["x", "--", os.path.join(HERE, "..", "work")]
import bpy
from mathutils.bvhtree import BVHTree
src = open(os.path.join(HERE, "build_kiowa.py"), encoding="utf8").read(); src = src[:src.rindex("\nmain()")]
g = {"__name__": "chk", "__file__": os.path.join(HERE, "build_kiowa.py")}; exec(compile(src, "build_kiowa.py", "exec"), g)
bpy.ops.wm.read_factory_settings(use_empty=True); objs, _ = g["build_all"]()
ext = [o for o in objs if o.get("mat") not in ("simple", "interior", "cushion", "strap", "glass_int", "screen", "tacscreen", "warn", "soldier", "guts") and g["GROUP"].get(o.get("mat")) != "Kiowa_Cockpit" and o.get("part") != "mms" and len(o.data.polygons)]
D = []
for o in ext:
    V = [o.matrix_world @ v.co for v in o.data.vertices]; P = [tuple(p.vertices) for p in o.data.polygons]
    D.append((V, BVHTree.FromPolygons(V, P), [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]))
par = list(range(len(ext)))
def root(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
T = 0.004
for i in range(len(ext)):
    for j in range(i):
        a, b = D[i], D[j]
        if any(a[2][k] > b[3][k] + T or b[2][k] > a[3][k] + T for k in range(3)) or root(i) == root(j): continue
        s, l = (a, b) if len(a[0]) <= len(b[0]) else (b, a)
        if a[1].overlap(b[1]) or any(l[1].find_nearest(v, T)[0] is not None for v in s[0]): par[root(i)] = root(j)
import collections
grp = collections.defaultdict(list)
for i, o in enumerate(ext): grp[root(i)].append(o.name)
main_ = max(grp.values(), key=len)
print("ATTACH pieces %d, connected %d" % (len(ext), len(main_)))
for v in grp.values():
    if v is not main_: print("ATTACH LOOSE", v[:12], len(v))

# exterior solids must be closed: open edges mean a missing side (panels and decals that are meant to be flat are listed)
import bmesh
FLAT = ("skin", "glass", "door", "jam_facets", "hump_grille", "exhaust_grate", "chin_strap", "nose_vent", "side_panel", "boom_F", "boom_R", "pod")
for o in ext:
    bm = bmesh.new(); bm.from_mesh(o.data); n = sum(e.is_boundary for e in bm.edges); bm.free()
    if n > (30 if o.name == "dh_fwd" else 0) and not o.name.startswith(FLAT): print("OPEN", o.name, n)   # dh_fwd: 30 floor edges, 12-50 mm under the roof
