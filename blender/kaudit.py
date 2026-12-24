# Label audit, run inside kpaint.py (--audit) once every seam, rivet and label is laid out. For each side it rasters what a label must
# not touch: seams, rivets, painted fittings, non-skin parts, steps between surfaces and sharp folds, all as seen by someone facing that side.
# Then every label's ink is tested against it, and for a dirty label the nearest clean spot is searched. Saves work/audit_<view>.png.
G_ = 0.005; Y0_, Y1_, H0_, H1_ = -7.95, 3.45, 0.35, 3.10; NY_, NH_ = int((Y1_ - Y0_)/G_), int((H1_ - H0_)/G_)
def _tree_all():
    V = []; F = []; K = []
    for o in bpy.data.objects:
        m = o.data.materials[0].name if o.type == 'MESH' and len(o.data.materials) else ""
        if o.type != 'MESH' or o.name.endswith("_col") or m not in ("Kiowa_Skin", "Kiowa_Glass", "Kiowa_Vent"): continue
        if o.name.startswith(("MMS", "blade", "tailRotor", "rack_", "dash_", "pylon_")) or "blur" in o.name: continue
        at = o.data.attributes.get("region"); b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]
        for p in o.data.polygons: F.append(tuple(b + i for i in p.vertices)); K.append(99 if m != "Kiowa_Skin" else (int(at.data[p.index].value) if at else 0))
    return BVHTree.FromPolygons(V, F), K
def _raster(view, T, K):
    """depth and reason map: 0 clean, 1 no skin / other material, 2 step or fold, 3 seam, 4 rivet or fastener, 5 painted fitting"""
    na, nb = (NY_, NH_) if view != "T" else (NY_, 260); D = np.full((nb, na), np.nan, np.float32); NR = np.zeros((nb, na, 3), np.float32); bad = np.zeros((nb, na), np.uint8); rc = T.ray_cast
    s = {"R": 1, "L": -1, "T": 0}[view]; d = Vector((-s, 0, 0)) if s else Vector((0, 0, -1))
    for j in range(nb):
        for i in range(na):
            y = Y0_ + (i + .5)*G_; h = rc(Vector((s*2.2, y, H0_ + (j + .5)*G_)) if s else Vector((-0.65 + (j + .5)*G_, y, 5.0)), d, 9)
            if h[0] is None: bad[j, i] = 1; continue
            D[j, i] = h[0].x*s if s else h[0].z; NR[j, i] = h[1]*(1 if h[1].dot(d) < 0 else -1); r = K[h[2]]
            if r != 0: bad[j, i] = 1 if r not in (26, 27, 1, 8) else 5
    if s: bad[D < 0.0] = np.maximum(bad[D < 0.0], 0)
    for ax in (0, 1):                                           # steps (> 4 mm off the slope either side) and folds (> 18 deg)
        a, b = np.roll(D, 1, ax), np.roll(D, -1, ax); q = np.abs(a + b - 2*D) > 0.004; dn = (np.roll(NR, 1, ax)*np.roll(NR, -1, ax)).sum(2) < math.cos(math.radians(24)); bad[(q | dn) & (bad == 0)] = 2
    q = np.isnan(D); bad[q] = 1
    yi = ((Y - Y0_)/G_).astype(int); hi = ((Z - H0_)/G_).astype(int) if s else ((X + 0.65)/G_).astype(int); ok = (yi >= 0) & (yi < na) & (hi >= 0) & (hi < nb) & ((N[:, 0]*s > .2) if s else (N[:, 2] > .3))
    t = np.flatnonzero(ok); dep = (X*s if s else Z)[t]; t = t[np.abs(dep - D[hi[t], yi[t]]) < 0.012]
    for arr, lim, code in ((RIV, .15, 4), (SEAM, .22, 3), (DARK, .2, 5)): k = t[arr[t] > lim]; m = bad[hi[k], yi[k]]; w = (m == 0) | ((m == 4) & (code == 3)); bad[hi[k][w], yi[k][w]] = code
    return D, bad
WHY = {1: "edge/other part", 2: "step", 3: "seam", 4: "rivet", 5: "fitting"}
def audit(labels, search=0.45):
    import time as _t; t0 = _t.time(); T, K = _tree_all(); maps = {}
    f = os.path.join(WORK, "audit_maps.npz")
    for v in ("R", "L", "T"): maps[v] = _raster(v, T, K)
    np.savez_compressed(f, **{v + "_bad": maps[v][1] for v in maps}); log("audit maps %.0fs" % (_t.time() - t0)); pics = {}
    for v, (D, bad) in maps.items():
        im_ = np.zeros(bad.shape + (3,), np.float32) + .82; im_[bad == 1] = (.25, .25, .28); im_[bad == 2] = (.45, .45, .5); im_[bad == 3] = (.1, .1, .1); im_[bad == 4] = (.55, .35, .1); im_[bad == 5] = (.4, .2, .5); pics[v] = im_
    out = []
    for key, liv, view, y, h, W, H, ink in labels:              # ink: list of (y, height or x) points actually painted
        if view not in maps: continue
        D, bad = maps[view]; b0 = H0_ if view != "T" else -0.65; pts = np.unique(np.stack([((ink[:, 1] - b0)/G_).astype(int), ((ink[:, 0] - Y0_)/G_).astype(int)], 1), axis=0)
        ker = pts                                                  # one cell of air all round the ink
        ker = np.unique(np.concatenate([pts + np.array(o_) for o_ in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]), axis=0)
        def hits(dj, di):
            j, i = ker[:, 0] + dj, ker[:, 1] + di
            if j.min() < 0 or i.min() < 0 or j.max() >= bad.shape[0] or i.max() >= bad.shape[1]: return 1e9, None
            q = bad[j, i]; return int((q > 0).sum()), q
        n0, q = hits(0, 0); why = ", ".join("%s %d" % (WHY[c], (q == c).sum()) for c in WHY if q is not None and (q == c).any()); best = None
        exp_ = max(1, W*H)
        if n0 > 0:
            R_s = int(search/G_); cand = sorted(((dj*dj*1.6 + di*di, dj, di) for dj in range(-R_s//2, R_s//2 + 1, 2) for di in range(-R_s, R_s + 1, 2)))
            low = (n0, 0, 0)
            for c_, dj, di in cand:
                n, _q = hits(dj, di)
                if n < low[0]: low = (n, dj, di)
                if n == 0: break
            best = low
        jj, ii = pts[:, 0].clip(0, bad.shape[0]-1), pts[:, 1].clip(0, bad.shape[1]-1); pics[view][jj, ii] = (.05, .55, .12) if n0 == 0 else (.9, .1, .05)
        log("LABEL %-9s %-6s %s at %.3f, %.3f  %.0f x %.0f mm : %s" % (key, liv, view, y, h, W*1000, H*1000, "clear" if n0 == 0 else "%d of %d cells dirty (%s) -> move %+.3f, %+.3f leaves %d" % (n0, len(ker), why, best[2]*G_, best[1]*G_, best[0]))); out.append((key, n0))
    for v, im_ in pics.items():
        a_ = im_ if v == "R" else im_[:, ::-1]                    # as the eye sees each side
        a_ = np.repeat(np.repeat(a_, 1, 0), 1, 1); im2 = bpy.data.images.new("aud_" + v, a_.shape[1], a_.shape[0]); f_ = np.ones(a_.shape[:2] + (4,), np.float32); f_[..., :3] = a_; im2.pixels.foreach_set(f_.ravel()); im2.filepath_raw = os.path.join(WORK, "audit_" + v + ".png"); im2.file_format = "PNG"; im2.save()
    log("AUDIT: %d labels, %d dirty, %.0fs" % (len(out), sum(n > 0 for _, n in out), _t.time() - t0))
