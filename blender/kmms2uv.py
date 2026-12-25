# kmms2uv.py -- <dir> : lays the new sight's UVs out INSIDE the texels the old sight owned (mask.npz), so liveries made for the old one still paint it. Writes <dir>/mms2_uv.blend
import bpy, bmesh, sys, math, numpy as np
D = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.open_mainfile(filepath=D + "/mms2.blend"); N = 1024
z = np.load(D + "/mask.npz"); q, oth = z["sight"], z["other"]; M = q.reshape(N, 2, N, 2).all((1, 3))
OB = [bpy.data.objects[n] for n in ("MMS2_pitch", "MMS2_yaw", "MMS2")]; bpy.ops.object.select_all(action='DESELECT')
for o in OB:
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="UVMap"); o.select_set(True)
bpy.context.view_layer.objects.active = OB[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(float(__import__("os").environ.get("ANG", 40))), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
I = []                                                                        # islands: (object, loops, uv in metres, hidden)
for o in OB:
    me = o.data; ul = me.uv_layers[0].data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); lay = bm.loops.layers.uv[0]; seen = set()
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); F = []
        while st:
            g = st.pop(); F.append(g)
            for l in g.loops:
                m = l.link_loop_radial_next
                if m is l or m.face.index in seen: continue
                if (l[lay].uv - m.link_loop_next[lay].uv).length < 1e-5 and (l.link_loop_next[lay].uv - m[lay].uv).length < 1e-5: seen.add(m.face.index); st.append(m.face)
        li = [l.index for g in F for l in g.loops]; uv = np.array([ul[i].uv[:] for i in li]); A3 = sum(g.calc_area() for g in F); t = uv.reshape(-1, 3, 2); e, h = t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]; A2 = abs(e[:, 0]*h[:, 1]-e[:, 1]*h[:, 0]).sum()/2
        c = sum((g.calc_center_median()*g.calc_area() for g in F), start=__import__('mathutils').Vector())/max(A3, 1e-12); hid = (o is OB[0] and c.length < .30 and c.z < -.05 and max(g.calc_center_median().length for g in F) < .316) or (o is OB[1])
        uv = (uv - uv.mean(0))*math.sqrt(A3/max(A2, 1e-12))
        w, V = np.linalg.eigh(np.cov(uv.T)); uv = uv @ V; I.append([o, li, uv, hid, A3])
    bm.free()
# the free space is made of many small patches: halve every island that is longer than LIM, so the pieces fit and the whole can be larger
LIM = float(__import__("os").environ.get("LIM", .30)); Q, I = I, []
while Q:
    o, li, uv, hid, A3 = Q.pop(); t = uv.reshape(-1, 3, 2); w = np.ptp(uv, 0); k = int(np.argmax(w))
    if w[k] <= LIM*(3 if hid else 1) or len(t) < 8: I.append([o, li, uv, hid, A3]); continue
    c = t.mean(1)[:, k]; m = c < (uv[:, k].min() + uv[:, k].max())/2; li = np.array(li).reshape(-1, 3)
    if m.all() or not m.any(): I.append([o, li.ravel().tolist(), uv, hid, A3]); continue
    ar = lambda t: abs((t[:, 1, 0]-t[:, 0, 0])*(t[:, 2, 1]-t[:, 0, 1])-(t[:, 2, 0]-t[:, 0, 0])*(t[:, 1, 1]-t[:, 0, 1])).sum()/2
    for h in (m, ~m): Q.append([o, li[h].ravel().tolist(), t[h].reshape(-1, 2) - t[h].reshape(-1, 2).mean(0), hid, ar(t[h])])
I.sort(key=lambda i: -np.prod(np.ptp(i[2], 0))*(.2 if i[3] else 1)); print("UV", len(I), "islands, area", round(sum(i[4] for i in I), 3), "m2")
def raster(t, pad):
    mn = t.min((0, 1)); t = t - mn + pad + 1; W = int(math.ceil(t[..., 0].max())) + pad + 1; H = int(math.ceil(t[..., 1].max())) + pad + 1; g = np.zeros((H, W), bool)
    for p in t:
        a = np.floor(p.min(0)).astype(int); b = np.ceil(p.max(0)).astype(int); X, Y = np.meshgrid(np.arange(a[0], b[0]+1), np.arange(a[1], b[1]+1)); d = (p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1]); s = 1 if d > 0 else -1; ok = np.ones(X.shape, bool)
        for k in range(3):
            e = p[(k+1) % 3]-p[k]; L = max(np.hypot(*e), 1e-6); ok &= s*(e[0]*(Y+.5-p[k, 1])-e[1]*(X+.5-p[k, 0]))/L > -.75
        g[a[1]:b[1]+1, a[0]:b[0]+1] |= ok[:max(0, H-a[1]), :max(0, W-a[0])]
    return g, mn - pad - 1
def pack(S):
    free = M.copy(); out = []
    for o, li, uv, hid, _ in I:
        sc = S*(.35 if hid else 1); best = None; Fb = np.fft.rfft2((~free).astype(np.float32))
        for r in range(0, 180, 45):
            a = math.radians(r); R2 = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); t = (uv @ R2.T)*sc; g, off = raster(t.reshape(-1, 3, 2), 0)
            if g.shape[0] >= N or g.shape[1] >= N: continue
            K = np.zeros((N, N), np.float32); K[:g.shape[0], :g.shape[1]] = g; C = np.fft.irfft2(Fb*np.conj(np.fft.rfft2(K)), s=(N, N)); C = C[:N-g.shape[0], :N-g.shape[1]]; y, x = np.nonzero(C < .5)
            if len(y):
                pd = np.pad(~free, 1).astype(np.float32); ring = np.zeros((g.shape[0]+2, g.shape[1]+2), bool)           # tightest seat: most blocked neighbours
                for dy in (0, 1, 2):
                    for dx in (0, 1, 2): ring[dy:dy+g.shape[0], dx:dx+g.shape[1]] |= g
                ii = np.linspace(0, len(y)-1, min(len(y), 160)).astype(int); sco = [(pd[y[i]:y[i]+ring.shape[0], x[i]:x[i]+ring.shape[1]]*ring).sum()/ring.sum() for i in ii]; j = int(np.argmax(sco))
                if best is None or sco[j] > best[0]: best = (sco[j], y[ii[j]], x[ii[j]], g, t - off)
        if best is None: return None
        _, y, x, g, t = best; free[y:y+g.shape[0], x:x+g.shape[1]] &= ~g; out.append(t + (x, y))
    return out
lo, hi, P = 20.0, 110.0, None
for _ in range(6):
    S = (lo + hi)/2; r = pack(S)
    if r: lo, P, SB = S, r, S
    else: hi = S
if P is None: print("UV FAILED: does not fit"); sys.exit(1)
for (o, li, *_), t in zip(I, P):
    for i, c in zip(li, t/N): o.data.uv_layers[0].data[i].uv = c
T = 2048; bad = tot = air = 0                                                        # proof: every texel the new sight samples
for o in OB:
    me = o.data; L = me.uv_layers[0].data
    for p in me.polygons:
        a = np.array([L[i].uv[:] for i in p.loop_indices]); rng = np.random.default_rng(p.index); w = rng.dirichlet((1, 1, 1), 24); s = np.floor((w @ a)*T).astype(int); tot += 24; bad += int((~q[s[:, 1], s[:, 0]]).sum()); air += int(oth[s[:, 1], s[:, 0]].sum())
print("UV fits at %.0f texels per metre (4096 sheet; the airframe has 331); samples outside the old sight's area: %d of %d; on the airframe: %d" % (SB*4, bad, tot, air)); bpy.ops.wm.save_as_mainfile(filepath=D + "/mms2_uv%s.blend" % __import__("os").environ.get("TAG", ""))
