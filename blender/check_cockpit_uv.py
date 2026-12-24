# blender -b -P check_cockpit_uv.py -- <workdir> : every cockpit face must find its own surface (or its mirror image) in the baked position map.
# Catches overlapping islands, wrong mirror sharing, faces outside the sheet, and print that would end up mirrored.
import bpy, os, sys, numpy as np
W = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend")); POS = np.load(os.path.join(W, "texgeo", "cock_pos.npy"), mmap_mode="r"); S = POS.shape[0]; bad = []; n = mir = tiny = pr = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials or not o.data.materials[0] or o.data.materials[0].name != "Kiowa_Cockpit" or o.name.endswith("_col"): continue
    me = o.data; uv = me.uv_layers["UVMap"].data; f = me.attributes["fpmir"].data; r = me.attributes["region"].data; dec = me.uv_layers["decal"].data if "decal" in me.uv_layers else None
    for p in me.polygons:
        L = list(p.loop_indices); q = np.array([uv[l].uv[:] for l in L]); c = q.mean(0); m = f[p.index].value; n += 1; mir += m
        if q.min() < 0 or q.max() > 1: bad.append(("outside", o.name, p.index)); continue
        area = abs(np.cross(q[1] - q[0], q[2] - q[0]))/2*S*S
        if int(round(r[p.index].value)) == 51:
            pr += 1; d = np.array([dec[l].uv[:] for l in L]); s1, s2 = np.cross(q[1] - q[0], q[2] - q[0]), np.cross(d[1] - d[0], d[2] - d[0])
            if m or s1*s2 < 0: bad.append(("print mirrored", o.name, p.index))
        e = o.matrix_world @ p.center; e = np.array([-e.x if m else e.x, e.y, e.z]); i, j = int(c[0]*S), int(c[1]*S); w = np.array(POS[max(j-1, 0):j+2, max(i-1, 0):i+2]).reshape(-1, 3); w = w[np.isfinite(w[:, 0])]
        if not len(w): tiny += 1; (bad.append(("no texel", o.name, p.index)) if area > 12 else None); continue
        d = np.linalg.norm(w - e, axis=1).min()
        if d > .001 + 2.5*(p.area/max(area, 1e-6))**.5: bad.append(("%.3f m off" % d, o.name, p.index, int(round(r[p.index].value)), round(area, 1)))
big = [b for b in bad if len(b) < 5 or b[4] > 12]
print("CUV faces %d, mirrored %d, printed %d, too small for a texel %d; wrong surface: %d (of which visible size %d)" % (n, mir, pr, tiny, len(bad), len(big)))
for b in big[:12]: print("CUV", *b)
