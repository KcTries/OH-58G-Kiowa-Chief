# klod.py -- <workdir> : distance (LOD1) shells, vanilla style: one tiny closed hull per breakable part, flat shaded, no texture.
# Reads the finished kiowa_kspace.blend and writes Kiowa_LOD.fbx, so the main export / texture layout is never touched.
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = sys.argv[sys.argv.index("--") + 1]
src = open(os.path.join(HERE, "build_kiowa.py")).read(); i = src.rstrip().rfind("\nmain()")
K = {"__file__": os.path.join(HERE, "build_kiowa.py"), "__name__": "kbuild"}; exec(compile(src[:i], "build_kiowa.py", "exec"), K)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "kiowa_kspace.blend"))

def points(names, min_area=0.0, clip=()):
    """Vertices of the big pieces of these parts; clip = (axis, low, high) boxes, cut exactly along the edges."""
    P = []
    for nm in names:
        o = bpy.data.objects[nm]; me = o.data; mw = o.matrix_world
        par = list(range(len(me.vertices)))
        def f(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for e in me.edges: par[f(e.vertices[0])] = f(e.vertices[1])
        ar = {}
        for p in me.polygons: r = f(p.vertices[0]); ar[r] = ar.get(r, 0) + p.area
        co = np.array([mw @ v.co for v in me.vertices])
        seg = np.array([(co[e.vertices[0]], co[e.vertices[1]]) for e in me.edges if ar.get(f(e.vertices[0]), 0) >= min_area])
        for ax, lo, hi in clip:
            for lim, sgn in ((lo, 1), (hi, -1)):
                da = (seg[:, 0, ax] - lim)*sgn; db = (seg[:, 1, ax] - lim)*sgn
                k = (da >= 0) | (db >= 0); seg = seg[k]; da = da[k]; db = db[k]
                t = np.where(da == db, 0, da/np.where(da == db, 1, da - db))[:, None]
                x = seg[:, 0] + (seg[:, 1] - seg[:, 0])*t
                seg[:, 0] = np.where((da < 0)[:, None], x, seg[:, 0]); seg[:, 1] = np.where((db < 0)[:, None], x, seg[:, 1])
        P.append(seg.reshape(-1, 3))
    return np.unique(np.round(np.concatenate(P), 4), axis=0)

def hull(pts):
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.normal_update()
    return bm

def shell(P, budget, sym):
    """Start from the extremes, keep adding the point that sticks out furthest until the triangle budget is used."""
    m = lambda p: p*np.array((-1, 1, 1))
    S = []
    def add(L, p):
        for q in ([p, m(p)] if sym and abs(p[0]) > 1e-3 else [p]):
            if not any(np.abs(q - s).max() < 1e-4 for s in L): L.append(q)
    if sym: P = np.concatenate([P, m(P)])
    c = P.mean(0); ext = P.max(0) - P.min(0) + 1e-6
    # opposite corners of the (scaled) box: a box-like start
    for d in [(1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1)] + ([] if sym else [(-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1)]):
        add(S, P[np.argmax((P/ext) @ np.array(d))])
    bm = hull(S)
    while True:
        N = np.array([f.normal for f in bm.faces]); D = np.array([f.verts[0].co.dot(f.normal) for f in bm.faces])
        out = (P @ N.T - D).max(1); err = out.max()
        if err < 0.004: break
        T = list(S); add(T, P[np.argmax(out)])
        if len(T) == len(S): break
        b2 = hull(T)
        if len(b2.faces) > budget: b2.free(); break
        bm.free(); bm = b2; S = T
    return bm, err

Z = 1.72                                             # fin: the part above / below the tail cone
SPEC = [  # name, damage part, material, [(sources, min piece area, clip, triangles, symmetric)]
    ("fuselage_lod1", "Kiowa", "LOD", [(["Kiowa"], .5, (), 32, True)]),
    ("cockpit_lod1", "cockpit", "LOD", [(["cockpit", "door_L", "door_R"], .5, ((2, 0, 1.13),), 28, True), (["cockpit", "cockpit_glass"], .15, ((2, 1.76, 9),), 16, True)]),
    ("canopy_lod1", "cockpit", "Mirror", [(["cockpit", "cockpit_glass", "door_L", "door_R"], .2, ((2, 1.13, 1.76),), 24, True)]),
    ("nose_lod1", "nose", "LOD", [(["nose", "nose_glass"], .2, (), 32, True)]),
    ("fuselage_aft_lod1", "fuselage_aft", "LOD", [(["fuselage_aft"], 1, (), 28, True)]),
    ("cowl_F_lod1", "cowl_F", "LOD", [(["cowl_F"], 1, (), 32, True)]),
    ("cowl_A_lod1", "cowl_A", "LOD", [(["cowl_A"], 1, (), 28, True)]),
    ("exhaust_lod1", "exhaust", "LOD", [(["exhaust"], .2, ((2, 2.40, 9),), 12, True)]),
    ("jammer_lod1", "jammer", "LOD", [(["jammer"], .09, (), 16, True)]),
    ("rotorhub_lod1", "rotorhub", "LOD", [(["rotorhub", "rotorhub_visible"], .15, ((2, 2.0, 3.0),), 12, True), (["rotorhub_visible"], .11, ((2, 3.0, 9),), 20, True)]),
    ("tail_F_lod1", "tail_F", "LOD", [(["tail_F"], 1, (), 24, True)]),
    ("tail_R_lod1", "tail_R", "LOD", [(["tail_R"], .2, (), 24, True)]),
    ("fin_lod1", "fin", "LOD", [(["fin"], 1, ((2, Z, 9),), 16, False), (["fin"], 1, ((2, 0, Z),), 16, False), (["fin"], .1, ((2, 0, 1.05),), 8, False)]),
]
for s in "LR":
    SPEC += [("hstab_%s_lod1" % s, "hstab_" + s, "LOD", [(["hstab_" + s], .5, (), 12, False)]),
             ("pylon_%s_lod1" % s, "pylon_" + s, "LOD", [(["pylon_" + s], .3, (), 12, False), (["pylon_" + s], .11, ((0, -1.12, 1.12),), 12, False)]),
             ("skid_%s_lod1" % s, "skid_" + s, "LOD", [(["skid_" + s], .5, (), 12, False)] +
              [(["skid_" + s], .15, ((1, a, b), (2, .15, 9)), 16, False) for a, b in ((1.3, 1.6), (-.3, 0))])]
SPEC += [("MMS_lod1", "MMS", "LOD", [(["MMS", "MMS_yaw"], .1, ((2, 0, 3.75),), 12, True), (["MMS_pitch"], .5, (), 36, True)])]
PIV = dict(K["PIVOT"]); PIV["MMS"] = Vector((0, 0, 3.20))

obs = []; J = {}; dump = []
for name, part, mat, hulls in SPEC:
    bm = bmesh.new(); errs = []
    for srcs, area, clip, budget, sym in hulls:
        P = points(srcs, area, clip)
        if part.startswith("skid") and len(clip) == 2:                           # the legs end above the tube: run them down into it
            y = P[:, 1].mean(); x = 0.97*(-1 if part[-1] == "L" else 1); P = np.concatenate([P, [(x, y - .03, .06), (x, y + .03, .06)]])
        h, e = shell(P, budget, sym); errs.append(e)
        t = bpy.data.meshes.new("t"); h.to_mesh(t); h.free(); bm.from_mesh(t)
    vol = bm.calc_volume(signed=True)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    dump.append({"name": name, "mat": mat, "v": [list(v.co) for v in me.vertices], "tri": [list(p.vertices) for p in me.polygons]})
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat); me.materials.append(m)
    me.uv_layers.new(name="UVMap")                   # all zero, like nothing: the material has no texture; the layer only keeps the mesh format standard
    for v in me.vertices: v.co = v.co - PIV[part]
    me.transform(K["R180"]); obs.append(o)
    J[name] = {"part": part, "mat": mat, "tris": len(me.polygons)}
    print("LOD %-18s %-13s %3d tris  worst %.0f mm  vol %.3f" % (name, part, len(me.polygons), max(errs)*1000, abs(vol)))
print("LOD TOTAL", sum(j["tris"] for n, j in J.items() if n != "MMS_lod1"), "+ mast sight", J["MMS_lod1"]["tris"])
json.dump(J, open(os.path.join(OUT, "kiowa_lod.json"), "w"), indent=1); json.dump(dump, open(os.path.join(OUT, "kiowa_lod_mesh.json"), "w"))
K["export_fbx"](os.path.join(OUT, "Kiowa_LOD.fbx"), obs)
print("LOD EXPORTED")
