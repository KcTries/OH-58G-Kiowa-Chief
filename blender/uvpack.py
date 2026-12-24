# Tight UV packer. Blender's own packer drops to loose rows above ~1000 islands (28% fill on the cockpit); this one fits the big
# islands by their true outline (FFT overlap test) and drops the small ones into the gaps. pack(list of (tris (n,3,2))) -> scale, [(rot, dx, dy)]
import numpy as np, math, time
G, F = 1024, 2048                                   # outline grid / small-island grid
def outline(T, pad=1.0):
    """Cells touched by the triangles (in cell units, island min at 0), grown by pad cells."""
    w, h = np.ceil(T.reshape(-1, 2).max(0) + 2*pad).astype(int) + 1; m = np.zeros((h, w), bool)
    for t in T + pad:
        d = (t[1,0]-t[0,0])*(t[2,1]-t[0,1]) - (t[2,0]-t[0,0])*(t[1,1]-t[0,1])
        if d < 0: t = t[::-1]
        x0, y0 = np.maximum(np.floor(t.min(0) - pad).astype(int), 0); x1, y1 = np.minimum(np.ceil(t.max(0) + pad).astype(int), (w, h)); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); ok = np.ones(X.shape, bool)
        if abs(d) > 1e-9:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                nx, ny = -(t[b,1]-t[a,1]), t[b,0]-t[a,0]; L = math.hypot(nx, ny)
                if L > 1e-9: ok &= ((X - t[a,0])*nx + (Y - t[a,1])*ny)/L >= -(pad + .5*(abs(nx) + abs(ny))/L)
        m[y0:y1, x0:x1] |= ok
    return m
def attempt(tris, s, nbig):
    occ = np.zeros((G, G), np.float32); out = [None]*len(tris); size = [(t.reshape(-1, 2).max(0) - t.reshape(-1, 2).min(0))*s for t in tris]
    order = sorted(range(len(tris)), key=lambda i: -(size[i].max() + .5*size[i].min())); big = sorted(order[:nbig], key=lambda i: -(size[i].prod() + .02*size[i].max()**2))
    for i in big:
        T = tris[i]*s*G; best = None; FO = np.fft.rfft2(occ)
        for rot in (0, 1):
            t = np.stack([-T[..., 1], T[..., 0]], -1) if rot else T; lo = t.reshape(-1, 2).min(0); m = outline(t - lo); h, w = m.shape
            if h > G or w > G: continue
            c = np.fft.irfft2(FO*np.conj(np.fft.rfft2(m.astype(np.float32), (G, G))), (G, G))[:G - h + 1, :G - w + 1] < .5
            if not c.any(): continue
            y = int(c.any(1).argmax()); x = int(c[y].argmax()); k = (y + h, x)
            if best is None or k < best[0]: best = (k, rot, x, y, lo, m)
        if best is None: return None
        k, rot, x, y, lo, m = best; occ[y:y + m.shape[0], x:x + m.shape[1]] += m; out[i] = (rot, (x + 1 - lo[0])/G, (y + 1 - lo[1])/G)
    O = np.repeat(np.repeat(occ > .5, F//G, 0), F//G, 1); groups = {}
    for i in order[nbig:]:
        w, h = size[i]*F; rot = int(h > w); w, h = (h, w) if rot else (w, h); groups.setdefault((int(math.ceil(h)) + 3, int(math.ceil(w/2))*2 + 3), []).append((i, rot))
    for (h, w), L in sorted(groups.items(), key=lambda g: (-g[0][0]*g[0][1])):
        while L:
            I = np.zeros((F + 1, F + 1), np.int32); I[1:, 1:] = O.cumsum(0, dtype=np.int32).cumsum(1); free = (I[h:, w:] - I[:-h, w:] - I[h:, :-w] + I[:-h, :-w]) == 0; done = 0; rows = np.flatnonzero(free.any(1)); y = 0
            for y in rows:
                fr = np.flatnonzero(free[y]); x = -1
                for q in fr:
                    if q < x or O[y:y + h, q:q + w].any(): continue
                    i, rot = L.pop(); O[y:y + h, q:q + w] = True; x = q + w; T = tris[i]*s*F; t = np.stack([-T[..., 1], T[..., 0]], -1) if rot else T; lo = t.reshape(-1, 2).min(0); out[i] = (rot, (q + 1.5 - lo[0])/F, (y + 1.5 - lo[1])/F); done += 1
                    if not L: break
                if not L: break
            if not done: return None
    return out
def pack(tris, nbig=220, fill=.80):
    t0 = time.time(); A = sum(float(np.abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1]) - (t[:,2,0]-t[:,0,0])*(t[:,1,1]-t[:,0,1])).sum()/2) for t in tris); nbig = min(nbig, len(tris))
    while fill > .2:
        s = math.sqrt(fill/A); r = attempt(tris, s, nbig); print("UVPACK fill %.3f %s %.0fs" % (fill, "ok" if r else "no", time.time() - t0), flush=True)
        if r: return s, r
        fill -= .03
    raise RuntimeError("uv pack failed")
