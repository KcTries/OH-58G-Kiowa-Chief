# Inside-of-the-glass texture: blender -b -P kglass.py -- <workdir>   -> work/tex/glass_int_b.png
# Same recipe as the vanilla *_glass_int_b sheets (clear middle, haze towards the frame, thin black seal at the edge), but
# measured from OUR panes. Edges shared by two panes (or two parts) count as continuous glass. Rerun after every export build.
import bpy, sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils.kdtree import KDTree
W = sys.argv[sys.argv.index("--") + 1:][0]; S = 1024
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_kspace.blend"))
obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == "Kiowa_GlassInterior"]
key = lambda v: tuple(int(round(c*500)) for c in v); ed = {}; tris = []
for o in obs:
    me = o.data; me.calc_loop_triangles(); P = [o.matrix_world @ v.co for v in me.vertices]; uv = me.uv_layers.active.data
    for p in me.polygons:
        vs = list(p.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]): k = tuple(sorted((key(P[a]), key(P[b])))); ed.setdefault(k, []).append((P[a], P[b]))
    for t in me.loop_triangles: tris.append(([P[i] for i in t.vertices], [uv[l].uv.copy() for l in t.loops]))
import kparts
rim = [v[0] for v in ed.values() if len(v) == 1 and not any((v[0][0].y - y)**2 + (v[0][0].z - h)**2 < (kparts.VENT_R + .012)**2 for y, h in kparts.VENTS)]      # the vent holes carry a clear collar, not a black seal
pts = [a.lerp(b, i/n) for a, b in rim for n in [max(1, int((b - a).length/0.004))] for i in range(n + 1)]
kd = KDTree(len(pts)); [kd.insert(p, i) for i, p in enumerate(pts)]; kd.balance()
D = np.full((S, S), -1.0, np.float32)
for (A, B, C), (a, b, c) in tris:
    a, b, c = [np.array((q.x*S - .5, q.y*S - .5)) for q in (a, b, c)]; d = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
    if abs(d) < 1e-9: continue
    x0, x1 = int(max(0, min(a[0], b[0], c[0]) - 1)), int(min(S-1, max(a[0], b[0], c[0]) + 1)); y0, y1 = int(max(0, min(a[1], b[1], c[1]) - 1)), int(min(S-1, max(a[1], b[1], c[1]) + 1))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            u = ((x-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(y-a[1]))/d; v = ((b[0]-a[0])*(y-a[1]) - (x-a[0])*(b[1]-a[1]))/d
            if u < -.02 or v < -.02 or u + v > 1.02: continue
            D[y, x] = kd.find(A + (B - A)*u + (C - A)*v)[2]
have = D >= 0; F = D.copy(); M = have.copy()
for _ in range(6):
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
        m = ~M & np.roll(M, s, ax); F[m] = np.roll(F, s, ax)[m]; M |= m
ss = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - a)/(b - a), 0, 1))
F[~M] = 0; haze = 0.5*(1 - ss(0.0, 0.13, F))**1.3; seal = 1 - ss(0.004, 0.012, F)
im = np.zeros((S, S, 4), np.float32); im[..., :3] = np.array([118, 131, 128])/255*(1 - seal)[..., None]; im[..., 3] = np.maximum(haze, seal); im[~M] = (118/255, 131/255, 128/255, .5)
b = bpy.data.images.new("g", S, S, alpha=True); b.alpha_mode = 'CHANNEL_PACKED'; b.pixels.foreach_set(im.ravel()); b.filepath_raw = os.path.join(W, "tex", "glass_int_b.png"); b.file_format = 'PNG'; b.save()
print("GLASS panes", len(obs), "rim edges", len(rim), "of", len(ed), "coverage %.2f" % have.mean(), "clear share %.2f" % (F[have] > .13).mean())
