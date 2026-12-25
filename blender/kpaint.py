# Exterior skin painter: blender -b -P kpaint.py -- <workdir> <outdir> [livery,...|all]
# Panel seams, rivets, fasteners, louvres, stencils, wear and dirt, placed on the real surface (see kpaint_core.py).
# No geometry is added; everything lives in the normal / base colour / metal-smoothness maps.
import os
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kshape
ATLAS = "skin"
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kpaint_core.py"), encoding="utf8").read(), "kpaint_core.py", "exec"))

# ------------------------------------------------------------------ the panel map (K-space metres: y forward of the mast, h height)
FD, FDR, FWR = kparts.FRONT_DOOR_Q, kparts.FRONT_DOOR, kparts.FRONT_WIN
def grow(poly, g):
    cy = sum(p[0] for p in poly)/len(poly); ch = sum(p[1] for p in poly)/len(poly); out = []
    for i in range(len(poly)):
        a, b, d = np.array(poly[i-1]), np.array(poly[i]), np.array(poly[(i+1) % len(poly)])
        n1 = np.array([(b-a)[1], -(b-a)[0]]); n1 = n1/np.linalg.norm(n1); n2 = np.array([(d-b)[1], -(d-b)[0]]); n2 = n2/np.linalg.norm(n2)
        if np.dot(n1, b - np.array([cy, ch])) < 0: n1 = -n1
        if np.dot(n2, b - np.array([cy, ch])) < 0: n2 = -n2
        m = n1 + n2; m = m/np.dot(m, n1); out.append(tuple(b + m*g))
    return out + [out[0]]
AVD = [(1.02, 1.70), (-0.24, 1.70), (-0.31, 1.68), (-0.35, 1.63), (-0.37, 1.56), (-0.34, 1.25), (-0.31, 1.02), (-0.28, 0.97), (-0.22, 0.945), (1.20, 0.945)]
for s in (1, -1):
    # cockpit door: rivets just inside the skin edge and around the window; door posts
    [seam(side(s, grow(FDR, o)), w=0.0036, depth=0.0024) for o in (-0.0022, 0.0022)]; seam(side(s, grow(FWR, 0.034)), w=0.0022, strength=0.45)      # the gap round the door; edge of the riveted strip round the window
    row(side(s, grow(FDR, -0.022)), 0.034); row(side(s, grow(FWR, 0.020)), 0.030, r=0.0040)
    row(side(s, grow(FD, 0.024)[:2] + [grow(FD, 0.024)[1]]), 0.034)
    row(side(s, [(1.005, 1.72), (1.285, 0.60)]), 0.034, (0.0, 0.028))
    # avionics bay door behind it
    dr = side(s, AVD); seam(dr); row(dr, 0.042, (-0.018 if s > 0 else 0.018,)); TINT[inside(s, AVD)] += 0.03
    for y, h in ((0.93, 1.60), (1.02, 1.12)): panel(s, rrect(y-0.05, y+0.03, h-0.03, h+0.03, 0.008), 0.03, 0.008, 0.004)
    panel(s, rrect(0.36, 0.60, 1.20, 1.56, 0.02), 0.04, 0.012, 0.0045)
    # lower cabin panel and its frames
    joint(side(s, [(0.70, 0.94), (0.70, 0.56)])); joint(side(s, [(-0.05, 0.94), (-0.05, 0.52)])); row(side(s, [(1.17, 0.915), (-0.36, 0.915)]), 0.034)
    panel(s, rrect(0.78, 1.02, 0.63, 0.90, 0.02)) if s > 0 else None
    # mid fuselage: longerons, small access panels, louvres
    joint(side(s, [(-0.42, 1.60), (-1.26, 1.645), (-1.42, 1.636), (-1.66, 1.580), (-1.90, 1.560), (-2.10, 1.560), (-2.28, 1.572)]), one=True);          # runs into the edge of the shoulder strip under the cowl and follows it
    row(side(s, [(-1.46, 1.687), (-2.25, 1.687)]), 0.060, r=0.0045, dome=False); joint(side(s, [(-0.62, 1.14), (-1.46, 1.17)]), one=True)
    row(side(s, [(0.98, 1.755), (-2.25, 1.775)]), 0.034)
    panel(s, rrect(-0.59, -0.41, 1.29, 1.50, 0.015), tint=0.02); panel(s, rrect(-0.59, -0.40, 0.98, 1.08, 0.015)); panel(s, rrect(-1.60, -1.30, 1.38, 1.57, 0.012), 0.032, 0.012, 0.0045, 0.05)
    louvres(s, -0.86, -0.72, 0.86, 1.06, 9); louvres(s, -1.36, -1.24, 0.92, 1.10, 8)
    for y, h, r in ((-0.80, 1.38, 0.075), (-2.16, 1.36, 0.050)):
        c_ = [(y + r*math.cos(a), h + r*math.sin(a)) for a in np.linspace(0, 2*math.pi, 40)]; seam(side(s, c_)); row(side(s, [(y + (p-y)*0.8, h + (q-h)*0.8) for p, q in c_]), r*0.62, dome=False)
    # sponson and nose-side frames
    row(side(s, rrect(-2.02, -1.69, 1.18, 1.47, 0.01)), 0.040, r=0.0042)
    joint(side(s, [(2.44, 1.02), (2.44, 0.56)])); 
    row(side(s, [(3.02, 1.19), (2.42, 1.005), (2.30, 0.965)]), 0.030); row(side(s, [(2.42, 0.585), (1.625, 1.72)]), 0.032)
for y in (-0.62, -1.46): joint(ring(y, 1.25, 72, 288))
seam(ring(-2.32, 1.60, 0, 360)); row(ring(-2.29, 1.60, 0, 360), 0.045, r=0.0060); row(ring(-2.20, 1.60, 60, 300), 0.034)
# belly
for x in (0.24, -0.24): joint(bottom([(x, 2.35), (x, -1.80)]), one=True)
for y, a in ((1.95, 134), (1.05, 118), (0.20, 118)): joint(ring(y, 1.10, a, 360 - a))       # the front one stops under the crew doors
# roof shoulders and nose top
for x in (0.60, -0.60): row(top([(x, 0.95), (x*0.985, -0.50)]), 0.034)
for s in (1, -1):
    seam(front([(0.118*s, 0.912), (0.118*s, 1.125)])); rivets([q for r in front([(0.092*s, 0.928), (0.093*s, 0.928)]) for q in r[:1]], 0.010, dome=False); row(front([(0.135*s, 0.90), (0.135*s, 1.12)]), 0.030, r=0.0040); row(front([(0.018*s, 1.20), (0.55*s, 1.145)]), 0.030, r=0.0040)
# lower nose windows: raised riveted frame all round, black seal against the glass (Kandahar close-up)
_g = bpy.data.objects["nose_glass"]; _bm = __import__("bmesh").new(); _bm.from_mesh(_g.data); _ed = {}
for e_ in _bm.edges:
    if e_.is_boundary: a_, b_ = e_.verts; _ed.setdefault(a_.index, []).append(b_.index); _ed.setdefault(b_.index, []).append(a_.index)
_co = [_g.matrix_world @ v.co for v in _bm.verts]; FRAME = []
while _ed:
    k0 = next(iter(_ed)); lp = [k0]
    while True:
        nx = [q for q in _ed.pop(lp[-1], []) if q in _ed]
        if not nx: break
        lp.append(nx[0])
    if len(lp) > 8: FRAME.append(sample([_co[i] for i in lp + lp[:1]]))
_bm.free(); FRAME_W = 0.027
for lp in FRAME:
    run = []
    for i, p in enumerate(lp):
        run.append((Vector(p), (Vector(p) - Vector((0, 2.45, 0.95))).normalized()))      # steady outward direction: the nearest face may be the window's inner lip
    def off_(o):
        out = []
        for i, (p, n_) in enumerate(run):
            t_ = (run[(i + 2) % len(run)][0] - run[i - 2][0]).normalized(); w_ = n_.cross(t_); w_ = w_ if kparts.chin_f(*(p + w_*0.012)) < kparts.chin_f(*(p - w_*0.012)) else -w_; h_ = BODY.find_nearest(p + w_*o, 0.05); nn = h_[1] if h_[1].dot(n_) > 0 else -h_[1]; out.append((h_[0], nn))
        return out
    # one distance to the window edge for every texel first (points come in groups), then frame, seal and seam all from that: no steps where groups meet
    near_ = {}
    def f(t, d): near_.setdefault("t", []).append(t); near_.setdefault("d", []).append(d)
    stamp_points([(p, n_) for p, n_ in run], 0.034, f); t = np.concatenate(near_["t"]); d = np.concatenate(near_["d"]); o_ = np.lexsort((d, t)); t = t[o_]; d = d[o_]; k_ = np.r_[True, t[1:] != t[:-1]]; t = t[k_]; d = d[k_]
    HGT[t] += 0.0020*(1 - ss(FRAME_W - 0.0018, FRAME_W + 0.0018, d)); DARK[t] = np.maximum(DARK[t], 1 - ss(0.0025, 0.0050, d)); WEARD[t] = np.minimum(WEARD[t], np.abs(d - FRAME_W))
    g_ = 1 - ss(0.0008, 0.0032, np.abs(d - FRAME_W - 0.0012)); HGT[t] = np.where(g_ > 0, np.minimum(HGT[t], HGT[t]*(1 - g_) - 0.0008*g_), HGT[t]); SEAM[t] = np.maximum(SEAM[t], 0.75*g_)
    row([[q for q in off_(0.0150) if abs(q[0].x) > 0.118 or q[0].z < 0.80]], 0.0265, r=0.0050, h=0.0020)      # no rivets under the pitot foot
# cooling grilles on the upper nose: three rows of upright slots under a sloping top edge, in a screwed-on plate (Kandahar, Hukou)
GR = dict(x=0.245, h=0.927, w=0.128, hh=0.150, n=8)
for s in (1, -1):
    t = np.flatnonzero(skin & (np.abs(X*s - GR["x"]) < 0.11) & (Z > 0.88) & (Z < 1.13) & (Y > 2.6) & (N[:, 1] > 0.02)); u = (X[t]*s - GR["x"])/GR["w"] + 0.5; v = (Z[t] - GR["h"])/GR["hh"]        # u: 0 inboard .. 1 outboard
    roof = np.where(u < 0.62, 0.80 + 0.20*np.clip(u, 0, 1)/0.62, 1.0 - 0.16*(np.clip(u, 0, 1) - 0.62)/0.38); edge = np.minimum(np.minimum(u, 1 - u)*GR["w"], np.minimum(v, roof - v)*GR["hh"])                       # metres inside the slotted field
    HGT[t] += 0.0014*ss(-0.0165, -0.0130, edge); g_ = 1 - ss(0.0010, 0.0032, np.abs(edge + 0.0148)); SEAM[t] = np.maximum(SEAM[t], 0.55*g_)
    uu = u*GR["n"]; bar = np.abs(uu - np.floor(uu) - 0.5)*GR["w"]/GR["n"]; r1, r2 = 0.335, 0.670; hb_ = np.minimum(np.abs(v - r1), np.abs(v - r2))*GR["hh"]                                                         # metres from a slot's middle / from a cross bar
    slot = ss(0.0060, 0.0044, bar)*ss(0.0024, 0.0044, hb_)*ss(0.0, 0.0024, edge); HGT[t] -= 0.0050*slot; DARK[t] = np.maximum(DARK[t], slot)
    pr = [q for r in front([(s*(GR["x"] + (a_ - 0.5)*GR["w"]), GR["h"] + b_*GR["hh"]) for a_, b_ in ((-.065, -.055), (0.5, -.055), (1.065, -.055), (1.065, 0.42), (1.065, 0.88), (0.62, 1.055), (-.065, 0.83), (-.065, 0.40))]) for q in r]
    rivets([min(pr, key=lambda q: (q[0].x - s*(GR["x"] + (a_ - 0.5)*GR["w"]))**2 + (q[0].z - GR["h"] - b_*GR["hh"])**2) for a_, b_ in ((-.065, -.055), (0.5, -.055), (1.065, -.055), (1.065, 0.42), (1.065, 0.88), (0.62, 1.055), (-.065, 0.83), (-.065, 0.40))], 0.0042, dome=False)
    # blanked round port outboard of the grille, foot of the small dome light
    p_, n_ = pod_front_point(0.395*s, 0.965); disc(p_, n_, 0.058, 0.0014, 0.5); disc(p_, n_, 0.041, 0.0030, 0.9); rivets(circle(p_, n_, 0.0500, 10), 0.0044, h=0.0020)
    q_ = Vector((s*pod_side_x(2.93, 1.02), 2.93, 1.02)); h_ = BODY.find_nearest(q_, 0.05); disc(q_, Vector((s*0.62, 0.62, 0.45)).normalized(), 0.027, 0.0016, 0.7)
# ground-power cover on the centre strip, screwed ring round the landing light
p_, n_ = pod_front_point(0.0, 0.790); disc(p_, n_, 0.050, 0.0012, 0.5); t, d = disc(p_, n_, 0.037, 0.0040, 0.9); rivets(circle(p_, n_, 0.0435, 8, .5), 0.0040, h=0.0018); rivets([(p_ + Vector((0, 0, 0.027)), n_)], 0.0055, h=0.0030)
_c = Vector((0, 3.135, belly(0, 3.135))); _n = Vector((0, 0.45, -0.89)).normalized(); disc(_c, _n, 0.0975, 0.0020, 0.7); rivets([(BODY.find_nearest(p, 0.05)[0], n) for p, n in circle(_c, _n, 0.0885, 12)], 0.0042, h=0.0018)
for h in (0.912, 1.125): seam(front([(-0.118, h), (0.118, h)]))
row(front([(-0.105, 1.112), (0.105, 1.112)]), 0.040, dome=False)
TINT[np.flatnonzero((np.abs(X) < 0.118) & (Z > 0.912) & (Z < 1.125) & (Y > 2.7))] += 0.03
# doghouse: scoop hood, hump, engine cowl
for s in (1, -1):
    seam(side(s, [(-0.20, 2.42), (-0.20, 2.06)])); row(side(s, [(-0.575, 2.40), (-0.575, 2.06)]), 0.055, r=0.0062, dome=False); row(side(s, [(-0.555, 2.075), (0.70, 2.115)]), 0.050, r=0.0050)
    row(side(s, [(-0.22, 2.40), (-0.22, 2.08)]), 0.040, dome=False)
    row(side(s, [(1.20, 1.90), (-0.60, 1.905)]), 0.045, r=0.0050)
    joint(side(s, [(-0.67, 2.42), (-0.67, 1.88)])); joint(side(s, [(-1.74, 2.38), (-1.74, 1.88)]), one=True); seam(side(s, [(-0.67, 2.335), (-1.74, 2.215), (-2.04, 2.19)])); row(side(s, [(-0.70, 2.312), (-1.74, 2.195), (-2.02, 2.17)]), 0.050, dome=False)
    row(side(s, [(-0.62, 1.835), (-2.20, 1.835)]), 0.050, r=0.0055); row(side(s, [(-2.05, 2.34), (-2.05, 1.90)]), 0.034)
    for y in (-0.82, -1.19, -1.55): row(side(s, rrect(y-0.045, y+0.045, 1.855, 2.20, 0.01)), 0.060, r=0.0036, dome=False)
    pt = [(s*(DECK_W(y) - 0.028), y) for y in np.linspace(0.50, -2.08, 60)]; row(top(pt), 0.045, r=0.0048)
row(top([(-0.40, 0.605), (0.40, 0.605)]), 0.045); joint(top([(-0.50, -0.52), (0.50, -0.52)])); joint(top([(-0.44, -1.08), (0.44, -1.08)]), one=True); row(top([(-0.33, -2.15), (0.33, -2.15)]), 0.045)
row(oval(0, WELL_Y, WELL_A + 0.030, WELL_B + 0.030), 0.045, r=0.0050); row(oval(0, EXH_TOPC, EXH_A + 0.050, EXH_B + 0.050, 2.7), 0.040, r=0.0050)
row(ring(1.02, 1.95, 300, 420), 0.034)
# mesh-covered air inlet on the front of the hump, just above the windscreen
t = np.flatnonzero(skin & (np.abs(X) < 0.16) & (Z > 1.90) & (Z < 2.01) & (Y > 0.7) & (N[:, 1] > 0.05)); v = Z[t] - 1.926; r_ = np.sqrt((X[t]/0.135)**2 + (np.maximum(v, 0)/0.064)**2); e_ = np.minimum((1 - r_)*0.066, v)               # metres inside the opening
HGT[t] += 0.0030*ss(-0.0105, -0.0085, e_)*ss(0.0010, -0.0010, e_); g_ = ss(0.0, 0.0022, e_); m_ = np.minimum(np.abs((X[t]*0.7 + v*1.0)/0.0125 % 1 - 0.5), np.abs((X[t]*0.7 - v*1.0)/0.0125 % 1 - 0.5))*0.0125; w_ = ss(0.0024, 0.0012, m_); HGT[t] += g_*(-0.0030 + 0.0022*w_); DARK[t] = np.maximum(DARK[t], g_*(1 - 0.55*w_)); g_ = 1 - ss(0.0010, 0.0034, np.abs(e_ + 0.0100)); SEAM[t] = np.maximum(SEAM[t], 0.5*g_)
# round port low at the back of each hood, slotted oval vent under the right-hand hood
for s in (1, -1):
    r_ = [q for r in side(s, [(-0.37, 2.20), (-0.369, 2.20)]) for q in r]
    if r_: disc(r_[0][0], r_[0][1], 0.034, 0.0026, 0.9); rivets(circle(r_[0][0], r_[0][1], 0.0250, 4, .5), 0.0040, dome=False)
OV = (-0.46, 1.890, 0.082, 0.038)
t = np.flatnonzero(skin & (X > 0.25) & (np.abs(Y - OV[0]) < 0.12) & (np.abs(Z - OV[1]) < 0.07) & (N[:, 0] > 0.3)); r_ = np.sqrt(((Y[t] - OV[0])/OV[2])**2 + ((Z[t] - OV[1])/OV[3])**2); e_ = (1 - r_)*OV[3]; b_ = np.abs((Y[t] - OV[0])/0.0175 % 1 - 0.5)*0.0175
HGT[t] += 0.0034*ss(-0.0105, -0.0085, e_)*ss(0.0010, -0.0010, e_); sl = ss(0.0, 0.0022, e_)*ss(0.0062, 0.0045, b_); HGT[t] -= 0.0045*sl; DARK[t] = np.maximum(DARK[t], sl); g_ = 1 - ss(0.0010, 0.0034, np.abs(e_ + 0.0100)); SEAM[t] = np.maximum(SEAM[t], 0.6*g_)
# skid gear: bolt heads and clamp bands
rivets(skid_bolts(), 0.0078, h=0.0042)
for y_ in SKID_BANDS:
    t = np.flatnonzero((REG == 28) & (np.abs(Y - y_) < 0.016) & (Z < 0.30) & (np.hypot(np.abs(X) - kshape.SKID_X, Z - kshape.SKID_H) < 0.12)); HGT[t] = np.maximum(HGT[t], 0.0034*ss(0.0122, 0.0100, np.abs(Y[t] - y_)))
log("body", dict(stats))
# ---- tail boom, driveshaft cover, fins, stabiliser
for s in (1, -1):
    for dh in (0.80, -0.82): joint(side(s, [(y_, BOOM_HC(y_) + dh*BOOM_A(y_)) for y_ in np.linspace(-2.38, -6.24, 12)], TAIL), tree=TAIL, one=True)          # high and low on the flank, clear of the markings
    row(side(s, [(-2.42, BOOM_HC(-2.42) + BOOM_A(-2.42) - 0.012), (-6.25, BOOM_HC(-6.25) + BOOM_A(-6.25) - 0.008)], TAIL), 0.045, r=0.0050, tree=TAIL)
    panel(s, rrect(-2.98, -2.80, BOOM_HC(-2.9) - 0.055, BOOM_HC(-2.9) + 0.055, 0.02), 0.045, 0.012, 0.0045, tree=TAIL); panel(s, rrect(-5.62, -5.44, BOOM_HC(-5.5) - 0.04, BOOM_HC(-5.5) + 0.03, 0.015), 0.04, 0.010, 0.0045, tree=TAIL)
for y in (-2.36, -4.60): joint(ring(y, BOOM_HC(y), 0, 360, TAIL), 0.030, tree=TAIL)
for y in (-3.40, -3.95, -5.25, -5.90): row(ring(y, BOOM_HC(y), 40, 320, TAIL), 0.034, (0, 0.018), tree=TAIL)
for y in (-2.90, -3.56, -4.30, -5.15, -5.70): joint(ring(y, BOOM_HC(y) + 0.13, 268, 452, TAIL), 0.030, tree=TAIL)
H = HSTAB
for f in (top, bottom):
    for s in (1, -1):
        for x in (0.32, 0.62, 0.92, 1.18): row(f([(s*x, H['z_le'] - 0.03), (s*x, H['z_le'] - H['chord'] + 0.03)], TAIL), 0.034, tree=TAIL)
        for u in (0.20, 0.62): joint(f([(s*0.22, H['z_le'] - H['chord']*u), (s*1.24, H['z_le'] - H['chord']*u)], TAIL), tree=TAIL, one=True)
kv = {k: [v.co for v in [(bpy.data.objects['fin'].matrix_world @ q.co, q)[1] for q in bpy.data.objects['fin'].data.vertices]] for k in ("a",)}["a"]
def fin_edges(h):
    """Leading / trailing edge stations of the fins at height h, by scanning rays from the right."""
    ys = [y for y in np.arange(-5.8, -7.9, -0.01) if TAIL.ray_cast(Vector((1.2, y, h)), Vector((-1, 0, 0)), 1.6)[0] is not None and TAIL.ray_cast(Vector((1.2, y, h)), Vector((-1, 0, 0)), 1.6)[0].x > 0.125]
    return (max(ys), min(ys)) if ys else None
for (h0, h1, ribs) in ((1.90, 3.00, (2.05, 2.32, 2.62, 2.97)), (1.80, 1.05, (1.62, 1.36, 1.08))):
    e0, e1 = fin_edges(h0), fin_edges(h1)
    if not e0 or not e1: log("fin edges missing", h0, h1); continue
    at = lambda u, h: ((e0[0] + (e0[1]-e0[0])*u) + ((e1[0] + (e1[1]-e1[0])*u) - (e0[0] + (e0[1]-e0[0])*u))*(h - h0)/(h1 - h0), h)
    for s in (1, -1):
        for u, two in ((0.07, False), (0.30, True), (0.74, True), (0.94, False)):
            r = side(s, [at(u, h0), at(u, h1)], TAIL, 0.6 if s > 0 else 0.118); (joint(r, tree=TAIL, one=True) if two else row(r, 0.034, tree=TAIL))
        for h in ribs: row(side(s, [at(0.08, h), at(0.93, h)], TAIL, 0.6 if s > 0 else 0.118), 0.034, tree=TAIL)
# fin: hatch on the upper half; boom: riveted doubler around the stabiliser root (01-325 close-up)
for s in (1, -1):
    pt = [(-6.62, 2.46), (-6.83, 2.46), (-6.76, 2.33), (-6.55, 2.33)]; r = side(s, pt + pt[:1], TAIL, 0.6 if s > 0 else 0.118); seam(r); row(r, 0.040, (0.012,), tree=TAIL)
    dbl = rrect(-4.37, -3.63, 1.525, 1.795, 0.02); r = side(s, dbl, TAIL); seam(r, w=0.0024); row(side(s, rrect(-4.355, -3.645, 1.54, 1.78, 0.02), TAIL), 0.032, tree=TAIL); row(side(s, rrect(-4.32, -3.68, 1.575, 1.745, 0.02), TAIL), 0.034, tree=TAIL)
# bolts that used to be modelled: fin elbow, tail gearbox flange, antenna plate; drain holes on the stabiliser tips
_FX = kshape.FIN_X; rivets([q for y, h in ((-6.26, 1.84), (-6.30, 1.74), (-6.42, 1.86), (-6.45, 1.74), (-6.58, 1.85), (-6.59, 1.75)) for q in [(lambda r: (r[0], r[1]) if r[1].x > 0 else (r[0], -r[1]))(TAIL.ray_cast(Vector((1.0, y, h)), Vector((-1, 0, 0)), 1.0))]], 0.0120, h=0.0050)
rivets([(Vector((-0.056, TR_HUB.y + math.cos(a)*0.118, TR_HUB.z + math.sin(a)*0.118)), Vector((-1, 0, 0))) for a in [2*math.pi*(k + .5)/10 for k in range(10)]], 0.0080, h=0.0040)
_h = cover_top(-3.25) + 0.075; rivets([(Vector((a*0.040, -3.25 + b*0.068, _h)), Vector((0, 0, 1))) for a in (1, -1) for b in (1, -1)], 0.0068, h=0.0036)
for s in (1, -1):
    for dh in (0.012, -0.014): t = np.flatnonzero((np.abs(X - s*(H['half_span'] + 0.006)) < 0.004) & (np.hypot(Y - H['z_le'] + 0.215*H['chord'], Z - H['h'] + 0.016 - dh) < 0.0058)); DARK[t] = 1.0
log("tail", dict(stats))
# ---- mast sight: shell seams, rivet rows, column bands
import kmms2
MT = bvh_of(["MMS", "MMS_yaw", "MMS_pitch"]); C0 = kshape.MMS_C; mms = np.isin(PART, [pid(n) for n in ("MMS", "MMS_yaw", "MMS_pitch")]); MB = bvh_of(["MMS_pitch"]); MCOL = bvh_of(["MMS"])
def ray_(d, tree=None): d = Vector(d).normalized(); return (C0 + d*1.2, -d)
_b0 = kmms2.BASE; _sm = kmms2.SEAM; _u = Vector((1, 0, 0)); _w = _sm.cross(_u); RS_ = 0.0056                     # rivet radius: about two texels here
def hoop(off, a0=0, a1=360, n=900): return cast([ray_((_u*math.cos(a) + _w*math.sin(a)) + _sm*(off/kmms2.R)) for a in np.linspace(math.radians(a0), math.radians(a1), n)], MB)
# the lapped joint between the front and rear shells: a flat strip with an edge line on both sides and one row of screws (photos: about 6 cm apart)
_dp = np.abs(((P - np.array(C0))@np.array(_sm))); _t = np.flatnonzero((PART == pid("MMS_pitch")) & (_dp < 0.016) & (np.linalg.norm(P - np.array(C0), axis=1) > 0.30)); HGT[_t] += 0.0022*ss(0.0135, 0.0115, _dp[_t])
seam(hoop(-0.0135), w=0.0030, depth=0.0012, strength=0.9); row(hoop(0), 0.058, r=RS_, h=0.0026, tree=MB)
# the rear shell is two halves and a middle strip that carries the humps: rivet lines up the back, one round the lower rim
for x_ in (0.021, -0.021, 0.188, -0.188): row(cast([(C0 + Vector((x_, -1.2*math.cos(e), 1.2*math.sin(e))), Vector((0, math.cos(e), -math.sin(e)))) for e in np.linspace(math.radians(-24), math.radians(41), 200)], MB), 0.036, r=0.0046, h=0.0018, tree=MB)
# front shell: a faint moulding line over the crown, four plugs beside the small window
seam(cast([ray_((math.sin(a)*math.cos(math.radians(42)), math.cos(a)*math.cos(math.radians(42)), math.sin(math.radians(42)))) for a in np.linspace(math.radians(-88), math.radians(88), 500)], MB), w=0.0026, depth=0.0006, strength=0.22)
rivets([(h[0], h[1]) for h in (MB.ray_cast(*ray_((math.sin(math.radians(a))*math.cos(math.radians(e)), math.cos(math.radians(a))*math.cos(math.radians(e)), math.sin(math.radians(e))))) for a, e in ((44, 30), (47, 34), (41, 34), (44, 26))) if h[0]], 0.0050, h=0.0016)
# window rims: a line round the glass and the screws of the retaining ring
for L_ in kmms2.LENS:
    c_, n_, s_ = kmms2.frame(L_); c_ = c_ + C0; k_ = 8 if L_[4] < .08 else 12; up_ = Vector((0, 0, 1)); rr_ = (L_[4] + L_[5] - kmms2.EDGE)/2
    rivets([(c_ + s_*rr_*math.cos(a) + up_*rr_*math.sin(a), n_) for a in [2*math.pi*(q + .5)/k_ for q in range(k_)]], RS_, h=0.0028)
    _q = P - np.array(c_); _r = np.linalg.norm(_q - np.outer(_q@np.array(n_), np.array(n_)), axis=1); _t = np.flatnonzero(mms & (np.abs(_q@np.array(n_)) < 0.016) & (_r < L_[4] + 0.006)); DARK[_t] = np.maximum(DARK[_t], 0.90*ss(L_[4] + 0.0045, L_[4] + 0.001, _r[_t]))      # sealant
# column: rivet rows up four sides, ring of bolts on the foot, screws round the can's ring and the rear cover
col_ = lambda a, z0, z1: cast([((math.cos(a), math.sin(a), z), (-math.cos(a), -math.sin(a), 0)) for z in np.linspace(z0, z1, 200)], MCOL)
for a in (45, 135, 225, 315): row(col_(math.radians(a), _b0 + .065, _b0 + .44), 0.034, r=0.0046, h=0.0018, tree=MCOL)
seam(cast([((math.cos(a), math.sin(a), _b0 + .056), (-math.cos(a), -math.sin(a), 0)) for a in np.linspace(0, 2*math.pi, 500)], MCOL), w=0.0028, strength=0.6)
rivets([(Vector((0.139*math.cos(a), 0.139*math.sin(a), _b0 + .020)), Vector((0, 0, 1))) for a in [2*math.pi*(q + .5)/18 for q in range(18)]], 0.0075, h=0.0040)
rivets([(Vector((0.0625*math.cos(a), 0.119, _b0 + .205 + 0.0625*math.sin(a))), Vector((0, 1, 0))) for a in [2*math.pi*(q + .5)/8 for q in range(8)]], 0.0050, h=0.0022)
rivets([(Vector((0.036*math.cos(a), -0.1105, _b0 + .205 + 0.036*math.sin(a))), Vector((0, -1, 0))) for a in [2*math.pi*(q + .5)/6 for q in range(6)]], 0.0050, h=0.0022)
log("mast sight", dict(stats))

# ------------------------------------------------------------------ weathering masks
sc_ = lambda a, b, c_: P*np.array([a, b, c_], np.float32)
n_big = noise(sc_(2.2, 2.2, 2.2), 1)*0.6 + noise(sc_(5.5, 5.5, 5.5), 2)*0.4
n_fine = noise(sc_(38, 38, 38), 3); n_chip = noise(sc_(95, 95, 95), 4)*0.55 + noise(sc_(210, 210, 210), 5)*0.45
n_str = noise(sc_(34, 34, 1.6), 6)*0.6 + noise(sc_(80, 80, 2.6), 7)*0.4; log("noise")
up = N[:, 2]; vert = 1 - np.abs(up)
low = ss(1.05, 0.55, Z)*ss(0.5, -0.4, up)*np.isin(PART, [pid(n) for n in ("Kiowa", "cockpit", "nose", "fuselage_aft", "door_L", "door_R")])
grime = np.clip((1 - AO)*1.15 + 0.10*(n_big - 0.5), 0, 1); streak = np.clip((n_str - 0.52)*2.6, 0, 1)*vert
soot = ss(0.0, 0.5, up + 0.25)*ss(0.42, 0.06, np.abs(X))*np.where(Y > EXH_TOPC, ss(-0.95, -1.35, Y), np.exp((Y + 1.6)*0.62))*(0.55 + 0.45*noise(sc_(16, 1.2, 8), 8))*(Y < -0.95)*(Z > 1.6)
_e = ((np.abs(X)/(EXH_A + 0.03))**2.7 + (np.abs(Y - EXH_TOPC)/(EXH_B + 0.03))**2.7)**(1/2.7)            # 1 at the exhaust rim
soot = np.clip(soot*1.35 + 0.75*np.exp(-np.maximum(_e - 1, 0)*7)*(Z > 2.3)*(up > 0.3)*(0.6 + 0.4*n_big), 0, 1)
# flare buckets (positions from kpylons.py): burnt powder round the mouth, blown back along the hull in streaks
import json
_J = json.load(open(os.path.join(WORK, "kiowa_pylons.json"))); FL = {}; fsoot = np.zeros(M, np.float32)
for s in (1, -1):
    d_ = np.array(_J["flareDir"]); u_ = np.array([0, 1, 0]) - d_*d_[1]; u_ /= np.linalg.norm(u_); v_ = np.cross(d_, u_); mir = np.array([s, 1, 1]); d_, u_, v_ = d_*mir, u_*mir, v_*mir; q = P - np.array(_J["flareAt"])*mir
    fu, fv, fw = q@u_, q@v_, q@d_; ok = skin & (np.abs(fw) < 0.45) & (N@d_ > -0.05) & (X*s > 0); FL[s] = (fu, fv, ok & (N@d_ > 0.3) & (np.abs(fw) < 0.12))
    t = -fu - 0.05; tp = np.maximum(t, 0); wv = fv + 0.010*(n_fine - 0.5) + 0.03*(n_big - 0.5); wid = 0.075 + 0.16*tp                # t = metres behind the bucket
    streaks = sum(w_*noise(np.stack([fu*a_, wv*b_, fw*b_*0.3 + s*9], 1).astype(np.float32), 21 + i_) for i_, (w_, a_, b_) in enumerate(((.40, 3.1, 34), (.35, 6.3, 83), (.25, 13, 170))))
    plume = np.exp(-((wv - 0.015 - 0.10*tp)/wid)**2)*np.exp(-tp/0.42)*ss(-0.22, -0.02, t)*(0.62 + 0.75*ss(0.34, 0.66, streaks))
    out_ = np.hypot(np.maximum(np.abs(fu) - 0.085, 0), np.maximum(np.abs(wv) - 0.055, 0)); halo = np.exp(-out_/0.060)*(0.60 + 0.5*n_big)*(1 - 0.75*ss(0.07, 0.12, fu))                             # little of it goes forward
    fsoot = np.maximum(fsoot, np.where(ok, np.clip(1 - (1 - np.clip(1.15*plume, 0, 1))*(1 - np.clip(0.75*halo, 0, 1)), 0, 1)*ss(1.10, 0.70, t), 0))
chip = np.clip((n_chip - 0.64 - WEARD*9)*7, 0, 1)*skin*ss(0.40, 0.68, n_big)

# ------------------------------------------------------------------ stencils
im = bpy.data.images.load(os.path.join(HERE, "..", "ref", "tex", "stencils.png")); im.colorspace_settings.name = 'Non-Color'
a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); SH = a.reshape(im.size[1], im.size[0], 4)[::-1, :, 0]
LAB = {l.split()[0]: (i, int(l.split()[1]), int(l.split()[2])) for i, l in enumerate(open(os.path.join(HERE, "..", "ref", "tex", "stencils.txt")).read().strip().split("\n"))}
PALAAF = (0.05, 2.217, 0.130)                # centre y, height above ground, letter height (m)
def fin_tiles(y, h, cols=2, rows=(6, 4)):
    """PALA tail pattern fitted to the fin: columns of cells run from the elbow to each tip parallel to the fin's edges, each cell cut into a white triangle (point up) and a red one (point down).
    Rows shrink with the chord, so the triangles keep their shape and none is cut by an edge. Returns (white, on the fin)."""
    fp = kshape.fin_points(); wh = np.zeros(len(y), bool); on = np.zeros(len(y), bool)
    for tip, n, upper in (("up", rows[0], True), ("dn", rows[1], False)):
        (ly0, lh0), (ty0, th0), (ly1, lh1), (ty1, th1) = fp["mid_le"], fp["mid_te"], fp[tip + "_le"], fp[tip + "_te"]; ok = (h >= lh0) if upper else (h < lh0)
        le, te = ly0 + (ly1 - ly0)*(h - lh0)/(lh1 - lh0), ty0 + (ty1 - ty0)*(h - th0)/(th1 - th0); u = (le - y)/(le - te); g = np.clip((h - lh0)/(lh1 + (th1 - lh1)*np.clip(u, 0, 1) - lh0), -0.02, 1.03); on |= ok & (u > -0.06) & (u < 1.06) & (g < 1.002)
        k = (ly1 - ty1)/(ly0 - ty0); r = np.log(np.maximum(1 + (k - 1)*g, 1e-3))/np.log(k)*n; ri = np.clip(np.floor(r), 0, n - 1); g0, g1 = (k**(ri/n) - 1)/(k - 1), (k**((ri + 1)/n) - 1)/(k - 1); f = np.clip((g - g0)/(g1 - g0), 0, 1)      # f = 0 at the row's elbow side, 1 at its tip side
        uc = np.clip(u, 0, 0.99999)*cols; c = uc - np.floor(uc); chord = lambda q: 1 + (k - 1)*q; w0, w1 = chord(g0), chord(g1); w = chord(g)
        # straight cut between opposite corners of the cell: upper half elbow-aft to tip-front, lower half elbow-aft to tip-front as well (mirrored about the elbow)
        cut = (1 - f)*w0/w; wh |= ok & ((c < cut) if upper else (c > cut))
    return wh & on, on
AUD = []
def note(key, view, y, h, W, H, t, val):
    """remember a marking for the label audit"""
    k = t[val > 0.22]; AUD.append((key, next((n.split("_")[-1] for n, l in OWN.items() if l is DEST), "all"), view, y, h, W, H, np.stack([Y[k], X[k] if view == "T" else Z[k]], 1)))
STN = []; OWN = {}; DEST = STN                              # (texels, coverage, colour name); OWN[livery] = markings only that livery wears
def stencil(key, s, y, h, size, col="dark", tilt=0.0, fade=0.85, xr=None, proj="side", alt=None):
    """Paint a label: centre (y, h), text height in metres; reads correctly on both flanks. proj 'top': x across, reads from behind."""
    i, w, hh = LAB[key]; W = size*w/hh
    if proj == "side": t = np.flatnonzero((np.abs(Y - y) < W) & (np.abs(Z - h) < W) & (N[:, 0]*s > 0.25) & (X*s > (-0.02 if xr is None else xr)) & skin); u, v = (Y[t] - y)*s, Z[t] - h
    elif proj == "nose": t = np.flatnonzero((np.abs(Y - y) < W) & (np.abs(X - h) < W) & (N[:, 2] > 0.3) & (Y > 2.6) & (Z < 1.35) & skin); u, v = -(X[t] - h), (y - Y[t])*1.05
    else: t = np.flatnonzero((np.abs(Y - y) < W) & (np.abs(X - h) < W) & (N[:, 2] > 0.5) & (Z > 1.5) & skin); u, v = X[t] - h, Y[t] - y
    if tilt: c_, s_ = math.cos(tilt), math.sin(tilt); u, v = u*c_ + v*s_, -u*s_ + v*c_
    m = (np.abs(u) < W/2) & (np.abs(v) < size/2); t, u, v = t[m], u[m], v[m]
    px = np.clip(((u/W + 0.5)*w), 0, w - 1.01); py = np.clip(((0.5 - v/size)*hh), 0, hh - 1.01) + i*128
    x0, y0 = px.astype(int), py.astype(int); fx, fy = px - x0, py - y0
    val = (SH[y0, x0]*(1-fx) + SH[y0, x0+1]*fx)*(1-fy) + (SH[y0+1, x0]*(1-fx) + SH[y0+1, x0+1]*fx)*fy
    val = val*fade*np.clip(1.15 - np.clip((n_chip[t] - 0.60)*5, 0, 1)*0.8, 0, 1)
    note(key, {"side": "R" if s > 0 else "L", "top": "T", "nose": "N"}[proj], y, h, W, size, t, val)
    if alt is None: DEST.append((t, val, col)); return
    ink = np.r_[0, (SH[i*128:i*128 + 128, :w].max(0) > 0.25).astype(int), 0]; a_, b_ = np.flatnonzero(np.diff(ink) == 1), np.flatnonzero(np.diff(ink) == -1); assert len(a_) == alt[2], ("letters run together", key, len(a_))      # alt = (letter numbers, their colour, how many letters)
    pick = np.zeros(len(t), bool)
    for k in alt[0]: pick |= (px > a_[k] - 2) & (px < b_[k] + 1)
    DEST.append((t[~pick], val[~pick], col)); DEST.append((t[pick], val[pick], alt[1]))
def stencil_flare(key, s, u0, v0, size, col, fade=0.92):
    """label on the sloping skin beside a flare bucket, square to the skin there: u0 = metres forward of the bucket's centre, v0 = metres up from it"""
    global fsoot
    i, w, hh = LAB[key]; W = size*w/hh; fu, fv, ok = FL[s]; fu = fu - u0; t = np.flatnonzero(ok & (np.abs(fu) < W/2) & (np.abs(fv - v0) < size/2)); u, v = fu[t]*s, fv[t] - v0
    val = np.zeros(len(t), np.float32); e_ = 0.0013*np.array([-.75, -.25, .25, .75])                                                       # averaged over the texel, so small letters keep clean edges
    for du in e_:
        for dv in e_: px = np.clip(((u + du)/W + 0.5)*w, 0, w - 1.01).astype(int); py = np.clip((0.5 - (v + dv)/size)*hh, 0, hh - 1.01).astype(int) + i*128; val += SH[py, px]/16
    STN.append((t, val*fade*np.clip(1.15 - np.clip((n_chip[t] - 0.66)*5, 0, 1)*0.6, 0, 1), col)); note(key, "R" if s > 0 else "L", 0, 0, W, size, t, val)
    fsoot = np.where(ok, fsoot*(1 - 0.55*ss(0.02, 0.0, np.abs(fv - v0) - size/2)*ss(0.03, 0.0, np.abs(fu) - W/2)), fsoot); log("flare label", key, s, "width %.3f m, %d texels, %.1f texels tall" % (W, len(t), math.sqrt(len(t)*size/W)))
def patch(s, poly, col, fade=0.9): t = inside(s, poly); t = t[skin[t]]; STN.append((t, np.full(len(t), fade, np.float32), col))
for s in (1, -1):
    stencil_flare("flare", s, 0.186, 0.006, 0.066, "flare")
    y0 = 0.16; stencil("year", s, y0 - s*0.195, 1.989, 0.150, "dark"); stencil("big", s, y0 + s*0.0, 1.989, 0.150, "tan")
    stencil("trans", s, -0.312, 1.952, 0.028); stencil("exit", s, 1.60, 1.060, 0.026); stencil("turnpull", s, 1.385, 0.990, 0.060)
    stencil("ground", s, -0.50, 1.105, 0.018); stencil("hyd", s, -1.45, 1.535, 0.018); stencil("lift", s, -0.33, 0.80, 0.024); stencil("nopush", s, -2.10, 1.98, 0.022)
    stencil("serial", s, -6.762 if s > 0 else -6.752, 2.515 if s > 0 else 2.520, 0.039, "tan", xr=-0.3); stencil("nopush", s, -6.93, 1.80, 0.024, "dark", xr=0.0);
for n_ in ("livery_boscali_drab", "livery_boscali_navy", "livery_primeva_black", "livery_primeva_desert"):
    DEST = OWN.setdefault(n_, []); army = n_ == "livery_boscali_drab"; navy = n_ == "livery_boscali_navy"
    if navy:
        # black anti-glare panel on the nose: windscreen base down to the seam over the chin windows, edges inboard of the side sensors (outline in the front view)
        w_ = np.interp(Z, [0.898, 0.905, 0.915, 0.935, 0.965, 1.05, 1.15, 1.26], [0.375, 0.410, 0.432, 0.452, 0.463, 0.470, 0.490, 0.545]); ok = skin & (Y > 2.76) & (Z > 0.9085) & (Z < 1.235) & ((N[:, 1] > 0.05) | (N[:, 2] > 0.2)) & ~((np.abs(X) < 0.05) & (Y < 2.885))
        t = np.flatnonzero(ok & (np.abs(X) < w_ + 0.003)); DEST.append((t, 0.95*np.clip((w_[t] - np.abs(X[t]))/0.0025 + 0.5, 0, 1), "matte")); log("anti-glare", len(t), "texels")
    if navy or n_.startswith("livery_primeva"):
        # tail guard tube: bands along its length, black and white (navy) or red and white (PALA)
        c1_, c2_ = ("black", "white") if navy else ("tilered", "tilewhite")
        lt = kshape.fin_points()['dn_le']; pl = [np.array([kshape.FIN_X, lt[0] + a_, lt[1] + b_]) for a_, b_ in ((-0.03, 0.02), (-0.09, -0.045), (-0.60, -0.19), (-1.06, -0.315), (-1.16, -0.33), (-1.20, -0.31))]
        t = np.flatnonzero((np.abs(X - kshape.FIN_X) < 0.03) & (Y < lt[0] - 0.055) & (Z < lt[1] + 0.03) & skin); best = np.full(len(t), 9.0); along = np.zeros(len(t)); run = 0.0
        for a_, b_ in zip(pl[:-1], pl[1:]):
            L_ = np.linalg.norm(b_ - a_); h_ = np.clip((P[t] - a_)@(b_ - a_)/L_**2, 0, 1); d_ = np.linalg.norm(P[t] - (a_ + h_[:, None]*(b_ - a_)), axis=1); c_ = d_ < best; best[c_] = d_[c_]; along[c_] = run + h_[c_]*L_; run += L_
        m = (best < 0.024) & (along > 0.075); t, along = t[m], along[m]; wh = ((along - 0.075)/((run - 0.075)/11)).astype(int) % 2 == 1; worn_ = np.clip(1.1 - np.clip((n_chip[t] - 0.64)*5, 0, 1)*0.6, 0, 1)
        DEST.append((t[~wh], 0.96*worn_[~wh], c1_)); DEST.append((t[wh], 0.96*worn_[wh], c2_)); log("tail guard", len(t), "texels, %.2f m long, bands %.3f m" % (run, (run - 0.075)/11))
    stencil("bat_acc", 0, 2.985, 0.0, 0.020, "flare" if navy else "dark", proj="nose")
    for s in (1, -1):
        if (army or navy) and s < 0:                                             # tail rotor side: on the driveshaft cover, ahead of the red band and pointing at it
            ink = "black" if army else "flare"; stencil("keepaway", s, -5.318, 1.902, 0.088, ink, fade=0.90, xr=0.0); y1, hb, L_, w0, w1, col_ = -5.629, 1.902, 0.205, 0.017, 0.040, ink
        else:
            yd = -5.735; stencil("danger", s, yd, BOOM_HC(yd) + 0.005, 0.055, "dark", xr=0.0); y1, hb, L_, w0, w1, col_ = -6.11, BOOM_HC(-5.98), 0.172, 0.018, 0.042, "dark"
        t = np.flatnonzero((Y < y1 + L_) & (Y > y1 - 0.01) & (N[:, 0]*s > 0.2) & skin & (np.abs(X) < 0.3) & (X*s > 0)); v_, w_ = Y[t] - y1, np.abs(Z[t] - hb); hd_ = 0.08       # arrow pointing aft, v_ = metres from its tip
        m = ((v_ >= hd_) & (w_ < w0)) | ((v_ > 0) & (v_ < hd_) & (w_ < w1*v_/hd_)); DEST.append((t[m], np.full(int(m.sum()), 0.85, np.float32), col_)); note("arrow", "R" if s > 0 else "L", y1, hb, L_, 2*w1, t[m], np.ones(int(m.sum())))
        if army or navy: ya, sa = (-4.917, 0.099) if army else (-4.925, 0.135); stencil("army" if army else "navy", s, ya, BOOM_HC(ya) + 0.004, sa, "black", tilt=-0.044*s, fade=0.90, xr=0.0)      # service name behind the stabiliser, level with the boom
    if army or navy:                                               # thin red band on the tail rotor's side (left), just ahead of where the blade tips sweep past the boom (y -5.69)
        t = np.flatnonzero((np.abs(Y + 5.655) < 0.018) & (X < -0.004) & (X > -0.3) & (Z > 1.5) & (Z < 2.05) & skin); edge_ = np.clip((0.0155 - np.abs(Y[t] + 5.655))/0.0025 + 0.5, 0, 1)
        DEST.append((t, 0.92*edge_*np.clip(1.15 - np.clip((n_chip[t] - 0.62)*5, 0, 1)*0.7, 0, 1), "stripe")); log("rotor stripe", len(t), "texels")
DEST = OWN["livery_primeva_black"]
t = np.flatnonzero((np.abs(X - kshape.FIN_X) < 0.046) & skin & np.isin(PART, [pid("fin"), pid("tail_R")])); pw = np.zeros(len(t), np.float32); pi = np.zeros(len(t), np.float32)      # red and white triangles over the whole fin
for dy in (-.7e-3, 0, .7e-3):
    for dz in (-.7e-3, 0, .7e-3): a_, b_ = fin_tiles(Y[t] + dy, Z[t] + dz); pw += a_/9; pi += b_/9
lt = kshape.fin_points()["dn_le"]; m = (pi > 0) & ~((np.abs(Y[t] - lt[0] + 0.05) < 0.0515) & (np.abs(Z[t] - lt[1]) < 0.0365)); t, pw, pi = t[m], pw[m], pi[m]; worn_ = np.clip(1.12 - np.clip((n_chip[t] - 0.66)*5, 0, 1)*0.5, 0, 1); DEST.append((t, pi, "base")); DEST.append((t, 0.96*pi*worn_, "tilered")); DEST.append((t, 0.96*pw*worn_, "tilewhite")); log("fin triangles", len(t), "texels, white share %.2f" % (pw.sum()/pi.sum()))
for s in (1, -1): stencil("palaaf", s, *PALAAF, "palared", fade=0.94, alt=((1, 3), "tilewhite", 6))                      # service name on the intake cowling, over the aircraft number
DEST = OWN["livery_primeva_desert"]
for s in (1, -1): stencil("pala", s, *PALAAF, "black", fade=0.92)
DEST = STN
stencil("fuel", 1, -0.50, 1.265, 0.022); stencil("shore", -1, 1.62, 0.66, 0.018); stencil("oil", 1, -1.20, 2.225, 0.020)
stencil("nostep", 0, -0.72, 0.30, 0.040, proj="top"); stencil("nostep", 0, -0.72, -0.30, 0.040, proj="top"); stencil("hot", 0, -2.075, 0.0, 0.034, "dark", proj="top")
t = np.flatnonzero((np.abs(X) > 1.268) & (np.abs(Y + 4.10) < 0.022) & (np.abs(Z - 1.642) < 0.010) & (np.abs(N[:, 0]) > 0.7) & skin); STN.append((t, np.full(len(t), 0.9, np.float32), "white"))
log("stencils", len(STN))

if "--audit" in sys.argv:
    for s in (1, -1):                                                  # the roundel, from its place below
        D_ = 0.78*2*BOOM_A(-3.22); t = np.flatnonzero((np.hypot(Y + 3.22, Z - BOOM_HC(-3.22)) < 0.45*D_) & (N[:, 0]*s > 0.35) & (np.abs(X) < 0.4) & (X*s > 0) & skin); note("roundel", "R" if s > 0 else "L", -3.22, BOOM_HC(-3.22), D_, D_, t, np.ones(len(t)))
    exec(compile(open(os.path.join(HERE, "kaudit.py"), encoding="utf8").read(), "kaudit.py", "exec")); audit(AUD); os._exit(0)
# ------------------------------------------------------------------ compose
image(normal_map(), "skin_normal", True)
RC = {1: "3a3a3a", 2: "c8140f", 3: "19b030", 4: "d8d9d0", 5: "161616", 6: "0e0e0e", 7: "0a0a0a", 8: "8c8c88", 9: "8a8a34", 23: "c98bb4", 24: "a9bf7a", 25: "c9883a", 26: "d59a12", 27: "1d62a8", 28: "121211"}
RS = {1: .55, 2: .85, 3: .85, 4: .85, 5: .15, 6: .05, 7: .10, 8: .50, 9: .35, 23: .92, 24: .92, 25: .92, 26: .45, 27: .55, 28: .50}; RM = {1: .6, 8: .8, 23: .7, 24: .7, 25: .7}
sm = 0.36 + 0.06*(n_fine - 0.5) - 0.10*SEAM - 0.10*HALO + 0.10*RIV - 0.16*grime - 0.08*streak - 0.25*soot - 0.22*fsoot - 0.12*low + 0.18*chip; mt = chip*0.55
for r, v in RS.items(): sm = np.where(REG == r, v - 0.15*grime, sm)
for r, v in RM.items(): mt = np.where(REG == r, v, mt)
# skid gear: black paint in every scheme, rubbed to metal where boots and ground touch it, dusty low down
gear = REG == 28
gwear = np.clip((noise(sc_(260, 260, 260), 9)*0.6 + n_chip*0.4 - 0.62)*5, 0, 1)*ss(0.40, 0.75, n_big)*ss(0.2, 0.9, up)*0.35 + ss(-0.75, -0.97, up)*(Z < 0.03)*ss(0.25, 0.6, n_big*0.6 + n_fine*0.4)*0.9
# paint chipped off to metal: mostly on top, on the clamp bands' edges and round the bolts; dried mud in patches, thinning out up the cross tubes
_r = np.hypot(np.abs(X) - kshape.SKID_X, Z - kshape.SKID_H); band = gear & (_r < kshape.SKID_R + 0.012) & (np.min(np.abs(Y[:, None] - np.array(SKID_BANDS, np.float32)[None]), 1) < 0.0112)
n_mud = noise(sc_(9, 6, 9), 11)*0.55 + noise(sc_(30, 22, 30), 12)*0.45
gwear += np.clip((n_chip - 0.70)*9, 0, 1)*ss(0.50, 0.72, n_big*0.5 + n_mud*0.5)*(0.15 + 0.85*ss(0.2, 0.9, up)) + 0.7*band*np.clip((n_chip - 0.62)*6, 0, 1)
gwear = np.clip(gwear, 0, 1)*gear; gdust = gear*np.clip(ss(0.20, 0.0, Z)*(0.12 + 0.55*ss(0.52, 0.74, n_mud)) + 0.25*grime*ss(0.6, 0.1, Z), 0, 1)
mt = np.where(gear, 0.7*gwear, mt); sm = sm + gear*(0.12*gwear - 0.18*gdust)
image(np.stack([mt, mt, mt, np.clip(sm, 0.02, 1)], 1).astype(np.float32), "skin_metal", True, S//2)
image(np.repeat(AO[:, None], 3, 1), "skin_ao", True, S//2)
LIV = {"livery_boscali_drab": ("4a4e34", "a58f5c", "23241a", 0), "livery_boscali_navy": ("5b6670", "b9b7a6", "2a3036", 0), "livery_primeva_black": ("26282a", "8f8468", "0b0b0c", 1), "livery_primeva_desert": ("a58d65", "3d3426", "5c4a30", 1)}
LIV_KIT = {"blank_template": ("9b9d99", "b9b7a6", "2a3036", 0)}                                     # for people painting their own: same dirt and part colours, no markings (not part of "all")
if WANT == ["all"]: WANT = list(LIV)
LIV.update(LIV_KIT)
ro = bpy.data.images.load(os.path.join(HERE, "..", "ref", "tex", "roundels.png")); a = np.empty(len(ro.pixels), np.float32); ro.pixels.foreach_get(a); RO = a.reshape(ro.size[1], ro.size[0], 4)[..., :3]
# subdued badge: one black ink on the bare paint, each colour of the artwork at its own strength (outline solid, blue dark, green light, white and background bare)
_pal = np.array([[0, 0, 0], [0x00, 0x33, 0x80], [0x33, 0x66, 0x00], [0xe6, 0xe6, 0xe6], [0x5a, 0x64, 0x5a], [0x90, 0x00, 0x00]], np.float32)/255; _ink = np.array([.92, .62, .24, 0, 0, .55], np.float32)
SUBDUED = _ink[np.argmin(((RO[:, :, None] - _pal[None, None])**2).sum(-1), -1)]; WEARS_SUBDUED = ("livery_boscali_drab", "livery_boscali_navy", "livery_primeva_desert")
# arid camouflage: big olive patches in 3D space (so they run on over seams, doors and the roof), with a soft sprayed edge of even width and a fine overspray speckle
CAMO = dict(ink="575c38", level=0.0, soft=0.075)
BLOBS = [  # centre x, y, h and half-sizes (m); + x is the right side
    (.15, 2.95, 1.15, .55, .55, .34), (.70, 1.10, 1.02, .45, .52, .62), (.60, -1.30, 1.42, .50, .74, .46), (.35, -.10, .58, .55, .55, .26), (.35, .95, 2.24, .55, .42, .30), (.25, -1.75, 2.42, .55, .50, .42),
    (-.70, .35, 1.28, .45, .80, .50), (-.50, -1.95, 1.20, .50, .52, .46), (-.42, -.85, 2.30, .36, .50, .32), (-.62, 2.30, .80, .45, .50, .34), (0, -5.05, 1.70, .45, .58, .50),
    (1.00, -4.0, 1.65, .32, .50, .20), (-.62, -3.95, 1.65, .30, .42, .20), (.17, -6.80, 2.72, .20, .42, .36), (.17, -6.55, 1.45, .25, .46, .38), (.20, .12, 4.10, .30, .34, .20), (-.24, -.16, 3.80, .26, .30, .18)]
def camo_field(Q):
    w1 = [noise((Q*2.3 + o_).astype(np.float32), 61 + i_) - 0.5 for i_, o_ in enumerate((3, 17, 29))]; w2 = [noise((Q*6.1 + o_).astype(np.float32), 71 + i_) - 0.5 for i_, o_ in enumerate((5, 13, 41))]
    q = Q + 0.46*np.stack(w1, 1) + 0.15*np.stack(w2, 1); tot = np.zeros(len(Q), np.float32)                           # the wobble makes loose hand-sprayed outlines out of the ellipsoids
    for b_ in BLOBS: r_ = np.sqrt((((q - np.array(b_[:3], np.float32))/np.array(b_[3:], np.float32))**2).sum(1)); tot += np.exp(np.clip(7*(1 - r_), -40, 12))
    return np.log(tot + 1e-9)/7
def camo_mask():
    n0 = camo_field(P); e_ = 0.03; g2 = sum(((camo_field(P + np.eye(3, dtype=np.float32)[k_]*e_) - n0)/e_)**2 for k_ in range(3))
    n0 = n0 - 0.55*np.exp(-(((Y - 0.05)/0.48)**2 + ((Z - 2.05)/0.24)**2)**2) - 0.55*np.exp(-(((Y + 3.22)/0.26)**2 + ((Z - BOOM_HC(-3.22))/0.3)**2)**2)          # thin out behind the number and the roundel, so both stay readable
    d_ = (n0 - CAMO["level"])/np.maximum(np.sqrt(g2), 0.25)                                             # metres inside (+) or outside (-) the patch
    grain = noise(sc_(150, 150, 150), 43)*0.6 + noise(sc_(420, 420, 420), 44)*0.4; a_ = ss(-CAMO["soft"], CAMO["soft"], d_ + 0.022*(n_fine - 0.5)); a_ = np.clip(a_ + 1.3*(grain - 0.5)*4*a_*(1 - a_)*0.45, 0, 1); log("camo cover %.2f" % float((a_*skin).sum()/skin.sum())); return a_
tolin = lambda c_: np.where(c_ <= 0.04045, c_/12.92, ((c_ + 0.055)/1.055)**2.4)
for name in WANT:
    base, tan, dark, fac = LIV[name]; c0 = lin(base); col = np.repeat(c0[None], M, 0)
    lum = 1 + 0.16*(n_big - 0.5) + 0.05*(n_fine - 0.5) + TINT*1.6; col *= lum[:, None]
    def over(m, c_): m = np.clip(m, 0, 1)[:, None]; col[:] = col*(1 - m) + np.asarray(c_, np.float32)*m
    if name == "livery_primeva_desert": k = (0.93*camo_mask()*skin)[:, None]; col = col*(1 - k) + lin(CAMO["ink"])[None]*(1 + 1.3*(lum[:, None] - 1))*k
    over(0.10*ss(0.2, 0.9, up), c0*1.7 + 0.02)                                                     # sun-faded upper surfaces
    # faction roundel on the boom, then stencils
    yc = -3.22; hc_ = BOOM_HC(yc); D = 0.78*2*BOOM_A(yc); ua, va = np.sign(X)*(Y - yc)/D, (Z - hc_)/D; m = np.flatnonzero((np.abs(ua) < 0.47) & (np.abs(va) < 0.47) & (np.abs(N[:, 0]) > 0.35) & skin & (np.abs(X) < 0.4))
    iy = ((va[m] + 0.5)*RO.shape[0]).astype(int).clip(0, RO.shape[0]-1); ix = ((ua[m]*0.5 + 0.25 + 0.5*fac)*RO.shape[1]).astype(int).clip(0, RO.shape[1]-1); rc = RO[iy, ix]; bg = np.array([0x5a, 0x64, 0x5a])/255
    if name in LIV_KIT: pass
    elif name in WEARS_SUBDUED:
        k = np.zeros(len(m), np.float32)
        for du in (-.33, 0, .33):
            for dv in (-.33, 0, .33):                                     # averaged over the texel for clean edges
                k += SUBDUED[((va[m] + dv*.0025/D + .5)*RO.shape[0]).astype(int).clip(0, RO.shape[0]-1), (((ua[m] + du*.0025/D)*.5 + .25 + .5*fac)*RO.shape[1]).astype(int).clip(0, RO.shape[1]-1)]/9
        k = (k*np.clip(1.15 - np.clip((n_chip[m] - 0.62)*5, 0, 1)*0.7, 0, 1))[:, None]; col[m] = col[m]*(1-k) + lin("0b0b0b")*k
    else: k = ss(0.02, 0.08, np.abs(rc - bg).sum(1))[:, None]*0.9; col[m] = col[m]*(1-k) + tolin(rc)*k
    cols = {"dark": lin(dark), "tan": lin(tan), "red": lin("a02018"), "white": lin("c9c7ba"), "black": lin("0b0b0b"), "stripe": lin("b3201a"), "matte": lin("131415"), "palared": lin("b8140f"), "base": c0, "tilered": lin("900000"), "tilewhite": lin("e6e6e6"), "flare": lin("c9c7ba" if name in ("livery_primeva_black", "livery_boscali_navy") else "0b0b0b")}
    for t, v, c_ in ([] if name in LIV_KIT else STN + OWN[name]): col[t] = col[t]*(1 - v[:, None]) + cols[c_]*v[:, None]
    over(0.06*RIV, c0*2 + 0.03); over(0.62*SEAM, c0*0.10); over(0.30*HALO*(1 - RIV), c0*0.22); over(0.85*DARK, (0.01, 0.01, 0.01))
    over(0.30*streak*(0.35 + 0.65*ss(0.12, 0.0, WEARD)), c0*0.30); over(0.55*grime, c0*0.18 + 0.002); over(0.22*low*(0.5 + n_big*0.8), lin("8a7a5c")); over(chip*0.75, lin("77776c") if name != "livery_primeva_desert" else lin("6a6a60")); over(0.95*soot**0.75, (0.012, 0.011, 0.010)); over(0.88*fsoot, (0.011, 0.010, 0.009))
    for r, h_ in RC.items():
        m = REG == r
        if m.any(): col[m] = lin(h_)*(1 - 0.55*grime[m][:, None])*(1 + 0.25*(n_big[m][:, None] - 0.5))
    over(gear*0.55*HALO*(1 - RIV), (0.0015, 0.0015, 0.0015)); over(gear*RIV*0.30, lin("4a4a46")); over(gear*gdust*0.45, lin("5f523a")); over(gwear*0.85, lin("83827b"))
    # plates: laser warning on the sight's chin (red head, white field with print), two data plates on the front of the column
    for x0, z0, w2, h2, tree_, head in ((-0.036, C0.z - 0.160, 0.036, 0.024, "MMS_pitch", True), (0.0, _b0 + .088, 0.026, 0.0135, "MMS", False), (0.0, _b0 + .312, 0.020, 0.0125, "MMS", False)):
        zc = z0; pl = np.flatnonzero((PART == pid(tree_)) & (np.abs(X - x0) < w2) & (np.abs(Z - zc) < h2) & (Y > 0) & (N[:, 1] > 0.3)); v_ = (Z[pl] - zc)/h2; q_ = np.abs(X[pl] - x0)/w2; col[pl] = lin("b9b6a4")*(1 - 0.25*n_big[pl][:, None]); 
        if head: col[pl[v_ > 0.30]] = lin("8e1f16")
        ln = pl[(np.abs(v_ - (0.62 if head else 0.55)) < 0.13) & (q_ < 0.62)]; col[ln] = lin("d8d5c6") if head else lin("3c3c38")
        for y_ in ((-0.02, -0.36, -0.68) if head else (0.0, -0.55)): ln = pl[(np.abs(v_ - y_) < 0.10) & (q_ < 0.80) & (np.sin(X[pl]*1500 + y_*9) > -0.55)]; col[ln] = lin("3c3c38")
    image(col.astype(np.float32), name, False)
log("DONE", stats)
