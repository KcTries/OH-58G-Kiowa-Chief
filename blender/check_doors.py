# Door swing check: blender -b -P check_doors.py -- <workdir>   turns both crew doors about their hinge line and reports what they cut into
import bpy, sys, math, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); W = sys.argv[sys.argv.index("--") + 1]
from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree
import kext
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend")); O = bpy.data.objects
def tree(ns, M=Matrix()):
    v, f = [], []
    for n in ns:
        o = O[n]; b = len(v); v += [M @ (o.matrix_world @ q.co) for q in o.data.vertices]; f += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f), v, f
fixed = {n: tree([n]) for n in ("cockpit", "cockpit_glass", "Kiowa", "nose", "nose_glass", "cowl_F", "skid_L", "skid_R", "pylon_L", "pylon_R", "cockpit_int_simple", "cockpit_interior", "Kiowa_guts", "nose_guts")}
for s, sd in (("R", 1), ("L", -1)):
    p0, p1 = kext.door_hinge(sd, 0), kext.door_hinge(sd, 1); H = Matrix.Translation(p0); print("DOOR %s hinge line leans %.1f deg back, %.1f deg in" % (s, math.degrees(math.atan2(p0.y - p1.y, p1.z - p0.z)), math.degrees(math.atan2(abs(p0.x) - abs(p1.x), p1.z - p0.z))))
    for a in (0, 2, 5, 10, 20, 35, 50, 60, 70, 75, 80, 90):
        M = H @ Matrix.Rotation(math.radians(a*sd), 4, p1 - p0) @ H.inverted(); D, V, F = tree(["door_" + s, "door_%s_glass" % s, "door_%s_int_simple" % s, "door_%s_interior" % s], M); hit = []
        for n, (T, v, f) in fixed.items():
            ov = D.overlap(T)
            ov = [q for q in ov if min((sum((v[i] for i in f[q[1]]), Vector())/len(f[q[1]]) - p).length for p in (p0, p1)) > .055]        # the hinges themselves interlock
            if ov: c = [sum((v[i] for i in f[x]), Vector())/len(f[x]) for _, x in ov]; hit.append("%s %d @ y %.2f..%.2f z %.2f..%.2f x %.3f..%.3f" % (n, len(ov), min(q.y for q in c), max(q.y for q in c), min(q.z for q in c), max(q.z for q in c), min(abs(q.x) for q in c), max(abs(q.x) for q in c)))
        print("DOOR %s %2d deg: x %.2f..%.2f top %.2f low %.2f | %s" % (s, a, min(abs(q.x) for q in V), max(abs(q.x) for q in V), max(q.z for q in V), min(q.z for q in V), "; ".join(hit) or "clear"))
