# kmms2mask.py -- <out.npz> : which texels of the livery sheet belong to the current sight and to the airframe (2048 grid), from the livery template
import bpy, numpy as np, sys, math
OUT = sys.argv[sys.argv.index("--") + 1]; N = 2048
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=r"C:\Users\user\Desktop\KiowaMod\share\OH58D_Kiowa_LiveryTemplate\SkinTemplateKiowa.fbx")
G = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data; uv = np.array([l.uv[:] for l in me.uv_layers[0].data])*N; me.calc_loop_triangles(); g = np.zeros((N, N), bool); A3 = A2 = 0; W = o.matrix_world
    for t in me.loop_triangles:
        p = uv[list(t.loops)]; a = np.floor(p.min(0)).astype(int).clip(0, N-1); b = np.ceil(p.max(0)).astype(int).clip(0, N-1); d = (p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        v = [W @ me.vertices[i].co for i in t.vertices]; A3 += (v[1]-v[0]).cross(v[2]-v[0]).length/2; A2 += abs(d)/2
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(a[0], b[0]+1)+.5, np.arange(a[1], b[1]+1)+.5)
        u = ((X-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; w = ((p[1,0]-p[0,0])*(Y-p[0,1])-(X-p[0,0])*(p[1,1]-p[0,1]))/d; g[a[1]:b[1]+1, a[0]:b[0]+1] |= (u >= 0) & (w >= 0) & (u+w <= 1)
    G[o.name] = g; print("MASK", o.name, len(me.loop_triangles), "tris, %.2f%% of the sheet, %.0f texels per metre at 4096" % (100*g.mean(), 2*math.sqrt(A2/max(A3, 1e-9))))
s = [k for k in G if 'Sight' in k][0]; q = G[s]; np.savez_compressed(OUT, sight=q, other=G[[k for k in G if 'Shell' in k][0]])          # radar and jammer heads have a sheet of their own
lab = np.zeros(q.shape, int); n = 0; L = []
for y, x in zip(*np.nonzero(q)):
    if lab[y, x]: continue
    n += 1; st = [(y, x)]; lab[y, x] = n; c = 0; bx = [y, y, x, x]
    while st:
        i, j = st.pop(); c += 1; bx = [min(bx[0], i), max(bx[1], i), min(bx[2], j), max(bx[3], j)]
        for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if 0 <= a < N and 0 <= b < N and q[a, b] and not lab[a, b]: lab[a, b] = n; st.append((a, b))
    L.append((c, bx[3]-bx[2]+1, bx[1]-bx[0]+1, bx[2], bx[0]))
L.sort(reverse=True); print("MASK", n, "islands; largest (px, w, h, x, y at 2048):", L[:16])
