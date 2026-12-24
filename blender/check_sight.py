# Can the crew read every printed label and readout? Rays from both eye points to a 7x3 grid on each text of the decal sheet.
# blender -b -P check_sight.py -- <workdir>   lists labels less than 90 % visible from the better seat (side plates: their own seat)
import bpy, sys, os, json; from mathutils import Vector; from mathutils.bvhtree import BVHTree
W = sys.argv[sys.argv.index("--") + 1]; T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref", "tex"); bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend"))
DEC = json.load(open(os.path.join(T, "cockpit_decals.json"))); TXT = json.load(open(os.path.join(T, "cockpit_texts.json"))); V = []; F = []; Q = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials or not o.data.materials[0]: continue
    if o.data.materials[0].name not in ('Kiowa_Cockpit', 'Kiowa_TacScreen', 'Kiowa_Warning', 'Kiowa_Rifle', 'Kiowa_Skin') or o.name.endswith("_col"): continue
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]; uv = o.data.uv_layers.get("decal"); rg = o.data.attributes.get("region")
    if not uv or not rg: continue
    for p in o.data.polygons:
        if int(round(rg.data[p.index].value)) != 51: continue
        c = [(uv.data[l].uv.x, 1 - uv.data[l].uv.y, mw @ o.data.vertices[o.data.loops[l].vertex_index].co) for l in p.loop_indices]; u0, v0, u1, v1 = min(a[0] for a in c), min(a[1] for a in c), max(a[0] for a in c), max(a[1] for a in c)
        n = next((k for k, d in DEC.items() if abs(d[0] - u0) + abs(d[1] - v0) + abs(d[2] - u1) + abs(d[3] - v1) < 1e-3), None)
        if not n: continue
        K = {(abs(a[0] - u1) < 1e-3, abs(a[1] - v1) < 1e-3): a[2] for a in c}                                   # corners (right?, bottom?); triangles miss one
        for r in (False, True):
            for d in (False, True):
                if (r, d) not in K: K[r, d] = K[not r, d] + K[r, not d] - K[not r, not d]
        ce = (K[False, False] + K[True, True])/2
        if not any(q[0] == n and ((q[1] + q[2])/2 + (q[3] - q[1])/2 - ce).length < .001 for q in Q): Q.append((n, K[False, False], K[True, False], K[False, True], p.normal))
B = BVHTree.FromPolygons(V, F); E = [Vector((s*0.36, 1.42, 1.62)) for s in (1, -1)]; bad = 0; cnt = 0; print("plates", len(Q), sorted(set(DEC) - {q[0] for q in Q}))
for n, o, x, y, nr in Q:                                          # lettering reads left to right from the seats?
    if (x - o).cross(o - y).dot(Vector((0, 1.42, 1.62)) - o) <= 0: print("MIRRORED", n); bad += 1
    cx = (o.x + x.x)/2; seats = [E[0]] if cx > .15 else [E[1]] if cx < -.15 else E
    for cell, t, a0, b0, a1, b1 in TXT:
        if cell != n: continue
        best = 0; cnt += 1
        for e in seats:
            hit = 0
            for i in range(7):
                for j in range(3):
                    p = o + (x - o)*(a0 + (a1 - a0)*i/6) + (y - o)*(b0 + (b1 - b0)*j/2); d = p - e; h = B.ray_cast(e, d.normalized(), d.length - .0012); hit += h[0] is None
            best = max(best, hit/21)
        if best < .9: bad += 1; print("HIDDEN %3d%% seen  %-10s %s" % (best*100, n, t))
# live screens: same test for every text on the shared 1024x512 image (longest values too)
SC = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'Kiowa_TacScreen' and not o.name.endswith("_col"):
        U = o.data.uv_layers.get("UVMap") or o.data.uv_layers[0]
        for p in o.data.polygons: SC.append([(U.data[l].uv.x*1024, 512 - U.data[l].uv.y*512, o.matrix_world @ o.data.vertices[o.data.loops[l].vertex_index].co) for l in p.loop_indices])
sb = 0; sn = 0
for q in SC:
    A, B2, C2 = q[:3]; du = (B2[0] - A[0], C2[0] - A[0]); dv = (B2[1] - A[1], C2[1] - A[1]); D = du[0]*dv[1] - du[1]*dv[0]; r = ((B2[2] - A[2])*dv[1] - (C2[2] - A[2])*dv[0])/D; dn = ((C2[2] - A[2])*du[0] - (B2[2] - A[2])*du[1])/D
    if r.cross(-dn).dot(Vector((0, 1.42, 1.62)) - A[2]) <= 0: print("MIRRORED screen at x %.2f" % A[2].x); sb += 1
for fn in (os.path.join(T, "tac_mock_texts.json"), os.path.join(T, "..", "..", "work", "ui", "tac_mock_worst_texts.json")):
    for t, x0, y0, x1, y1 in json.load(open(fn)):
        for tri in SC:
            (ax, ay, A), (bx, by, B2), (cx, cy, C2) = tri[:3]; D = (bx - ax)*(cy - ay) - (cx - ax)*(by - ay)
            def loc(x, y): s = ((x - ax)*(cy - ay) - (cx - ax)*(y - ay))/D; r = ((bx - ax)*(y - ay) - (x - ax)*(by - ay))/D; return s, r, A + (B2 - A)*s + (C2 - A)*r
            s, r, m = loc((x0 + x1)/2, (y0 + y1)/2)
            if len(tri) == 3 and (s < 0 or r < 0 or s + r > 1): continue
            if len(tri) == 4:
                xs = [q[0] for q in tri]; ys = [q[1] for q in tri]
                if not (min(xs) <= (x0 + x1)/2 <= max(xs) and min(ys) <= (y0 + y1)/2 <= max(ys)): continue
            e = E if abs(m.x) < .15 else [E[0] if m.x > 0 else E[1]]; best = 0; sn += 1
            for q in e:
                hit = 0
                for i in range(7):
                    for j in range(5): p = loc(x0 + (x1 - x0)*i/6, y0 + (y1 - y0)*j/4)[2]; d = p - q; hit += B.ray_cast(q, d.normalized(), d.length - .0012)[0] is None
                best = max(best, hit/35)
            if best < .999: sb += 1; print("SCREEN %3d%% seen  %s  x %.2f" % (best*100, t, m.x))
print("SCREENS", sn, "texts,", sb, "cut by a bezel")
# the line the hood lip draws across the panel, as a height on the upper plates
for n, o, x, y, nr in Q:
    if n in ("captions", "lcd_a", "lcd_b"):
        cx = (o.x + x.x)/2; e = E[0] if cx > -.01 else E[1]; m = (o + x)/2; dn = (y - o).normalized(); k = next((i for i in range(60) if B.ray_cast(e, (m + dn*i*.001 - e).normalized(), (m + dn*i*.001 - e).length - .0012)[0] is None), 99); print("HOOD hides the top %d mm of %s" % (k, n))
print("SIGHT", cnt, "texts,", bad, "hidden")
