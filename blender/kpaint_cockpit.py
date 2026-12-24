# First-person cockpit painter: blender -b -P kpaint_cockpit.py -- <workdir> <outdir> [--half]
# Needs the c_* maps of kgeo_maps.py. Writes cockpit_base / _normal / _metal (R metallic, A smoothness) / _ao / _emit at 2048 (painted at 4096, --half: at 2048).
import os, sys
ATLAS = "cock"; HALF = "--half" in sys.argv; HEREP = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HEREP, "kpaint_core.py"), encoding="utf8").read()
if HALF: src = src.replace('np.load(os.path.join(GEO, f + ".npy"))', '(lambda a: a[::a.shape[0]//2048, ::a.shape[1]//2048])(np.load(os.path.join(GEO, f + ".npy")))')
exec(compile(src, "kpaint_core.py", "exec"))
up = lambda a: np.repeat(np.repeat(a, S//a.shape[0], 0), S//a.shape[1], 1)
def grow(a, n=4):                                            # fill uncovered border texels of a coarser map from the island itself
    for _ in range(n):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): h_ = np.isnan(a); a[h_] = np.roll(a, d, ax)[h_]
    return a
EDGE = 1 - np.nan_to_num(up(grow(load("cock_edge").astype(np.float32)).copy()).reshape(-1)[IDX], nan=1.0)
BEV = np.nan_to_num(up(grow(load("cock_bev").astype(np.float32))).reshape(-1, 3)[IDX], nan=0.5)*2 - 1; BEV[np.abs(BEV).max(1) < .02] = (0, 0, 1)
DUV = np.nan_to_num(load("cock_duv").astype(np.float32).reshape(-1, 3)[IDX])
R = REG.astype(int); is_ = lambda *k: np.isin(R, k); part = lambda *n: np.isin(PART, [PARTS.index(x) + 1 for x in PARTS if x.startswith(n)])
log("edge pct", np.percentile(EDGE[::50], (5, 50, 75, 90, 97)).round(2))
q3 = lambda a, b, c_: P*np.array([a, b, c_], np.float32)
n_big = noise(q3(6, 6, 6), 1)*.6 + noise(q3(15, 15, 15), 2)*.4; n_mid = noise(q3(60, 60, 60), 3); n_chip = noise(q3(130, 130, 130), 4)*.55 + noise(q3(300, 300, 300), 5)*.45
n_streak = noise(q3(150, 150, 9), 6); n_scr = noise(q3(26, 260, 260), 7); n_fine = noise(q3(560, 560, 560), 8); log("noise")
LOOK = {10: ("484c4f", .30, 0), 11: ("313436", .10, 0), 12: ("4a4e40", .14, 0), 13: ("585c60", .36, 0), 14: ("26282a", .3, 0), 15: ("161717", .24, 0), 16: ("101111", .6, 0), 17: ("101111", .6, 0), 18: ("565a5d", .26, 0), 31: ("1d1f20", .12, 0),
        32: ("5f6b5e", .7, 0), 33: ("5c6063", .36, 0), 34: ("151617", .46, 0), 35: ("a3150f", .48, 0), 36: ("d2940f", .45, 0), 37: ("2f8a38", .42, 0), 38: ("6a35a3", .42, 0), 39: ("b3211c", .42, 0), 48: ("50583c", .32, 0), 49: ("a6a8a8", .62, .85), 50: ("111112", .42, 0), 51: ("585c60", .36, 0), 52: ("3e4144", .22, 0), 53: ("c9cac4", .4, 0)}
col = np.zeros((M, 3), np.float32); sm = np.zeros(M, np.float32); mt = np.zeros(M, np.float32); emit = np.zeros((M, 3), np.float32)
for k, (h, s_, m_) in LOOK.items(): q = R == k; col[q] = lin(h); sm[q] = s_; mt[q] = m_
def over(m, c_): m = np.clip(m, 0, 1)[:, None]; col[:] = col*(1 - m) + np.asarray(c_, np.float32)*m
def dent(m, d, dark=0.0): HGT[:] += d*m; SEAM[:] = np.maximum(SEAM, dark*m)
def line(v, at, w): return 1 - ss(w*.5, w, np.abs(v - at))
def comb(v, d, w, off=0.0): return 1 - ss(w*.5, w, np.abs(np.mod(v - off + d/2, d) - d/2))
def dots(a, b, da, db, r, oa=0.0, ob=0.0): return np.hypot(np.mod(a - oa + da/2, da) - da/2, np.mod(b - ob + db/2, db) - db/2) < r
AN = np.abs(N); ax = AN.argmax(1); aX = np.abs(X)
fab, hard = is_(11, 12), is_(10, 13, 18, 33, 48)
# ---- general tone
col *= (1 + .16*(n_big - .5) + .07*(n_mid - .5))[:, None]
# ---- upholstery: sewn channels on the seats, webbing on the belts
c = is_(11); u = aX - .36; chan = c & (np.abs(u) < .20); bk = c & (Z > .93); d = comb(u, .062, .0062, .031)*chan
HGT[:] += np.where(c, .0035*np.sqrt(np.clip(1 - d, 0, 1))*chan, 0); over(d*.55, lin("0c0d0d")); st = chan & (np.abs(np.abs(np.mod(u - .031 + .031, .062) - .031) - .0085) < .0012) & (np.mod(np.where(bk, Z, Y), .009) < .0055); col[st] = lin("4a4d4f"); HGT[st] += .0006
wv = (np.sin(X*2*math.pi/.0056)*np.sin(np.where(bk, Z, Y)*2*math.pi/.0056)); HGT[:] += np.where(c, .00022*wv, 0); col *= np.where(c, 1 + .10*wv + .35*(n_fine - .5), 1)[:, None]; over(c*np.clip((n_big - .5)*2.2, 0, 1)*.35, lin("4a4b48"))
w = is_(12); rb = np.sin((X + Y + Z)*2*math.pi/.006); HGT[:] += np.where(w, .0003*rb, 0); col *= np.where(w, 1 + .16*rb, 1)[:, None]
# ---- hood: crackle finish; rubber
h_ = is_(31); cr = noise(q3(230, 230, 230), 11); HGT[:] += np.where(h_, .0006*cr, 0); col *= np.where(h_, .8 + .4*cr, 1)[:, None]; HGT[:] += np.where(is_(15), .0002*n_fine, 0)
over(h_*np.clip((n_big - .52)*2.5, 0, 1)*ss(.3, .9, N[:, 2])*.30, lin("6b675c"))                                  # sun-faded dust on top
# ---- cabin lining: riveted sheet, stiffening seams; quilted blanket on the roof and rear wall
L = is_(18); a = np.where(ax == 1, aX, Y); b = np.where(ax == 2, aX, Z); aft = L & (Y < 1.12); q = aft & ((ax == 1) | (N[:, 2] < -.6)); s1 = (a + b)/.115; s2 = (a - b)/.115; f1, f2 = np.abs(s1 - np.round(s1)), np.abs(s2 - np.round(s2))
HGT[:] += np.where(q, .009*np.sqrt(np.clip(np.minimum(f1, f2)*2, 0, 1)), 0); over(q*(1 - ss(0, .05, np.minimum(f1, f2)))*.5, lin("17191a")); sn = q & (np.hypot(f1, f2)*.115/1.414 < .007); col[sn] = lin("8d908f"); mt[sn] = .7; sm[sn] = .5
wall = L & ~q
for at in (1.36, 1.66, 1.98, 2.30, 2.62, 2.95): m = wall & (ax != 1); dent(m*line(Y, at, .0030), -.0014, .9); rv = m & (np.hypot(np.abs(Y - at) - .012, np.mod(np.where(ax == 2, X, Z), .034) - .017) < .0036); RIV[rv] = 1; HGT[rv] += .0011
for at in (.86, 1.10, 1.34): m = wall & (ax != 2); dent(m*line(Z, at, .0028), -.0013, .8); rv = m & (np.hypot(np.abs(Z - at) - .012, np.mod(np.where(ax == 0, Y, X), .034) - .017) < .0036); RIV[rv] = 1; HGT[rv] += .0011
# ---- posts, frames, console sides: fasteners down the big trim pieces
T = is_(10) & part("cockpit_interior"); rv = T & (EDGE < .1) & dots(np.where(ax == 1, X, Y), np.where(ax == 2, X, Z), .075, .075, .0040, .02, .02); HGT[rv] -= .0007; RIV[rv] = 1; over(rv*.45, lin("0f1011"))
# ---- floor: non-slip strips, boots have worn it by the pedals
F = is_(52); g = F & (np.abs(aX - .36) < .17); tr = g*np.clip(np.sin(X*2*math.pi/.03)*3 - 1.2, 0, 1); HGT[:] += .0011*tr; over(tr*.6, lin("151617")); wr = g*np.clip((n_big - .40)*2.4, 0, 1)*(.4 + .9*n_scr); over(wr*.45, lin("7b7a74")); mt += .25*wr; dent(F*line(Y, 1.70, .003), -.0014, .9); dent(F*comb(X, .42, .003, .15), -.0014, .9)
# ---- printed faces
D = is_(51); sheet = {}
for nm in ("cockpit_decals", "cockpit_decals_e"):
    i_ = bpy.data.images.load(os.path.join(HEREP, "..", "ref", "tex", nm + ".png")); W_ = i_.size[0]; z = np.empty(W_*W_*4, np.float32); i_.pixels.foreach_get(z); sheet[nm] = z.reshape(W_, W_, 4)[..., :3]
def pick(im, uv):
    n = im.shape[0]; x, y = uv[:, 0]*n - .5, uv[:, 1]*n - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - i)[:, None], (y - j)[:, None]; g_ = lambda a, b: im[np.clip(b, 0, n - 1), np.clip(a, 0, n - 1)]
    return (g_(i, j)*(1 - fx) + g_(i + 1, j)*fx)*(1 - fy) + (g_(i, j + 1)*(1 - fx) + g_(i + 1, j + 1)*fx)*fy
tolin = lambda c: np.where(c <= .04045, c/12.92, ((np.maximum(c, 0) + .055)/1.055)**2.4)
dc = pick(sheet["cockpit_decals"], DUV[D]); bg = np.median(sheet["cockpit_decals"][::16, ::16].reshape(-1, 3), 0); df = np.abs(dc - bg).max(1); ink = np.clip(df/.10, 0, 1)[:, None]; wh = (dc.min(1) > bg.max() + .03) & (dc.max(1) - dc.min(1) < .12); ink[wh, 0] = np.clip(df[wh]*1.9, 0, 1); dc[wh] = (.90, .90, .87); log("printed texels", int(D.sum()), "sheet ground", bg.round(3))
glass = np.clip((.10 - dc.max(1))/.05, 0, 1); em = tolin(pick(sheet["cockpit_decals_e"], DUV[D])); lit = np.clip(em.max(1)*3, 0, 1)
# ---- wear: grime in corners, chipped and polished edges, scratches
grime = np.clip((1 - AO)*.9 - .12 + .25*(n_big - .5), 0, 1); over(grime*np.where(is_(53, 34, 33), .10, np.where(fab, .25, .42)), lin("121313")); over(np.clip(SEAM, 0, 1)*.75, lin("0c0d0d")); over(RIV*L*.25, lin("8b8e8f"))
eg = np.clip((EDGE - .22)*3.2, 0, 1)*np.where(part("dash_smokes"), np.where(is_(48), .12, .4), 1); chip = hard*np.clip(eg*(n_chip*1.7 + .6*n_big - .92)*3, 0, 1)*.8; rub = hard*eg*(1 - chip)*.13; over(rub, lin("85898b")); over(chip*.85, lin("a9acab")); mt = np.maximum(mt, chip*.55)
spot = hard*np.clip((n_chip - .81)*14, 0, 1)*ss(.45, .7, n_big)*(AO > .35); over(spot*.55, lin("9a9d9c")); mt = np.maximum(mt, spot*.4)
scr = (is_(10, 13, 18) & ~q)*np.clip((n_scr - .80)*7, 0, 1)*ss(.5, .72, n_big); over(scr*.22, lin("9ea2a4")); stk = (L & ~q)*np.clip((n_streak - .62)*3, 0, 1)*ss(.42, .75, n_big)*ss(1.5, .9, Z); over(stk*.32, lin("9aa0a4"))
kn = is_(34, 15, 35)*eg*np.clip(n_chip*1.6 - .5, 0, 1); over(kn*.35, lin("5d5f60"))
over(is_(49)*np.clip((n_big - .4)*1.5, 0, 1)*.35, lin("4b4c4b"))
# printed ink goes on after the paint wear, a few letters rubbed thin but always readable
dk = dc.max(1) < .8; un = (np.clip(em.max(1), 0, 1) < .02) & (dc.max(1) > .16) & (glass < .1) & ~wh & (dc.max(1) - dc.min(1) > .12); dc[un] = np.clip(dc[un]*1.45, 0, 1); base = col[D]; fade = np.where((glass[:, None] > .1) | (lit[:, None] > .05), 1.0, .92 + .08*ss(.25, .55, n_big[D])[:, None]); col[D] = base*(1 - ink*fade) + tolin(dc)*ink*fade; emit[D] = em + (np.where(wh, .045, np.where(un, .16, 0))*ink[:, 0])[:, None]*tolin(dc); sm[D] = np.maximum(sm[D], .80*np.maximum(glass, lit)); mt[D] *= 1 - ink[:, 0]
dg = D.copy(); dg[D] = glass > .5
sm += np.where(fab | dg, 0, .16*chip + .08*rub*3 - .14*grime + .06*(n_mid - .5) + .05*(n_fine - .5)); HGT -= .0004*chip
image(np.asarray(col, np.float32), "cockpit_base", False, 2048); image(emit, "cockpit_emit", False, 2048)
image(np.stack([mt, mt, mt, np.clip(sm, .03, .95)], 1).astype(np.float32), "cockpit_metal", True, 2048); aoo = AO[:, None].repeat(3, 1); image(aoo.astype(np.float32), "cockpit_ao", True, 2048)
n1 = normal_map()*2 - 1; nn = np.stack([n1[:, 0] + BEV[:, 0], n1[:, 1] + BEV[:, 1], n1[:, 2]*np.maximum(BEV[:, 2], .2)], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); image((nn*.5 + .5).astype(np.float32), "cockpit_normal", True, 2048)
log("DONE cockpit")
