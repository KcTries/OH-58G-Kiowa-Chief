# blender -b -P check_controls.py -- <workdir> : swing cyclics and collectives through the game's travel (Cockpit.Joystick / Throttle, range 12) and list what they newly touch.
import bpy, sys, os, math, json, collections; from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree
W = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend")); J = json.load(open(os.path.join(W, "kiowa_nodes.json")))["nodes"]; H0 = 1.25; R = 12
def geo(o, M=None): M = M or o.matrix_world; return [M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
MOV = ["stick_L", "stick_R", "collective_L", "collective_R"]; st = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and not o.name.startswith(tuple(MOV)) and not o.name.endswith("_col") and o.data.materials[0].name in ("Kiowa_Cockpit", "Kiowa_TacScreen", "Kiowa_Rifle", "Kiowa_Skin", "Kiowa_GlassInterior")]
T = {o.name: (BVHTree.FromPolygons(*geo(o)), o) for o in st}; ex = lambda p: Matrix.Translation(p)
for n in MOV:
    o = next(x for x in bpy.data.objects if x.name.startswith(n) and x.type == 'MESH' and not x.name.endswith("_col")); u = J[n]["unity_world"]; p = Vector((u[0], u[2], u[1] + H0)); V, F = geo(o)
    poses = [(a, b) for a in (-1, -.5, 0, .5, 1) for b in (-1, 0, 1)] if n.startswith("stick") else [(t/4, 0) for t in range(5)]; rest = {}; new = collections.defaultdict(list)
    for (a, b) in [(0, 0)] + poses:
        # Unity +x turn = up leans forward; range is negative for the collective, so its front end rises
        rx = -math.radians(R*a) if n.startswith("stick") else math.radians(R*a); M = ex(p) @ Matrix.Rotation(math.radians(R*b), 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ ex(-p); vs = [M @ v for v in V]; b0 = BVHTree.FromPolygons(vs, F)
        for k, (t, so) in T.items():
            hit = {j for i, j in b0.overlap(t)}
            if not rest.get("done"): rest[k] = hit; continue
            d = hit - rest[k]
            if d: c = so.matrix_world @ so.data.polygons[next(iter(d))].center; rg = int(so.data.attributes["region"].data[next(iter(d))].value) if "region" in so.data.attributes else -1; new[k, rg].append(((a, b), len(d), [round(x, 2) for x in c]))
        rest["done"] = True
    tip = max(((ex(p) @ Matrix.Rotation(math.radians(R), 4, 'X') @ ex(-p) @ v) - v).length for v in V); print("CTRL", n, "pivot", [round(x, 3) for x in p], "origin", [round(x, 3) for x in o.matrix_world.translation], "tip travel %.0f mm" % (tip*1000), "touches at rest", sum(len(h) for k, h in rest.items() if k != "done"), "| new contacts:", len(new))
    for k, h in new.items(): print("CTRL    ", k, "poses", len(h), "first", h[0])
