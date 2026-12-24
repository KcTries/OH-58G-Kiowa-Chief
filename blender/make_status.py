# blender -b -P make_status.py : packs the pictures from status_drawing.py (mask + line) into the damage display parts and the map icon.
#   ref/tex/status/kiowa_status.png (512x1024 line drawing), kiowa_status_<part>.png (flat grey shapes), kiowa_status.json (where each goes),
#   ref/tex/kiowa_mapicon.png (128x128), and work/ui/st_preview.png
import bpy, json, os, sys, numpy as np
W = r"C:\Users\user\Desktop\KiowaMod\work\ui"; OUT = r"C:\Users\user\Desktop\KiowaMod\ref\tex\status"; os.makedirs(OUT, exist_ok=True)
U = 21.9; CY = -2.095; K = 8                                     # units per metre, picture centre, mask pixels per display unit
def load(p):
    i = bpy.data.images.load(p); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)   # row 0 = bottom
def save(a, p):
    h, w = a.shape[:2]; i = bpy.data.images.new("o", w, h, alpha=True); i.colorspace_settings.name = 'Non-Color'; i.alpha_mode = 'STRAIGHT'; i.pixels.foreach_set(a.astype(np.float32).ravel()); i.filepath_raw = p; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
def box(a, n): h, w = a.shape[:2]; return a.reshape(h // n, n, w // n, n, *a.shape[2:]).mean((1, 3))
def grow(m, n):
    for _ in range(n):
        o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o
    return m
def shrink(m, n): return ~grow(~m, n)
def close(m, n): return shrink(grow(np.pad(m, n + 1), n), n)[n + 1:-n - 1, n + 1:-n - 1]
def biggest(m, keep=0.08):                                       # drops specks (antenna tips etc.) smaller than 8 % of the main piece
    lab = np.zeros(m.shape, int); n = 0; sizes = [0]; todo = m.copy()
    while todo.any():
        s = np.zeros_like(m); s[np.unravel_index(np.argmax(todo), m.shape)] = True
        while True:
            g = grow(s, 6) & todo
            if g.sum() == s.sum(): break
            s = g
        n += 1; lab[s] = n; sizes.append(int(s.sum())); todo &= ~s
    big = max(sizes); return np.isin(lab, [i for i in range(1, n + 1) if sizes[i] >= keep * big])
J = json.load(open(W + r"\st_ids.json")); ids = J['ids']; raw = load(W + r"\st_mask.exr"); num = np.where(raw[..., 3] > .5, np.rint(raw[..., 0] * 32), 0).astype(int); H, X = num.shape
xs = ((np.arange(X) + .5) / X - .5) * 128 / U; ys = ((np.arange(H) + .5) / H - .5) * 256 / U + CY; gx, gy = np.meshgrid(xs, ys)
m = {p: num == i + 1 for i, p in enumerate(ids)}
# --- tidy shapes: every part one clean tile, no tile on top of another (the HUD adds colours, red under yellow would read as yellow)
hub = np.hypot(gx, gy) < .47
for q in range(4):
    t = np.pi / 4 + q * np.pi / 2; hub |= (np.abs(gx * np.cos(t) - gy * np.sin(t)) < .085) & (np.abs(gx * np.sin(t) + gy * np.cos(t) - .3) < .32)
m['rotorhub'] = hub
ex = close(m['exhaust'], 14); m['exhaust'] = ex
m['cowl_A'] = close(m['cowl_A'] | ex, 30) & ~ex
m['cowl_A'] &= gy > -2.21
m['engine'] = m['cowl_A'] & (np.abs(gx) < .32) & (gy < -.62) & (gy > -2.12)      # hidden under the rear cowl, shown as its middle
m['cowl_A'] &= ~m['engine']; side = m['cowl_A'] & (np.abs(gx) > .455); m['cowl_A'] &= ~side; m['fuselage_aft'] |= side     # rear cabin sides sit under the cowl: give them its edge
for p, n in (('cowl_F', 24), ('cockpit', 30), ('nose', 24), ('tail_F', 16), ('tail_R', 16), ('fuselage_aft', 10), ('OH58D_Kiowa', 10), ('jammer', 10), ('hstab_L', 8), ('hstab_R', 8), ('pylon_L', 14), ('pylon_R', 14), ('skid_L', 8), ('skid_R', 8), ('tailrotor', 8)): m[p] = close(m[p], n)
for s, sg in (('L', -1), ('R', 1)): m['door_part_' + s] = close(m['door_part_' + s], 10) | ((gx * sg > .60) & (gx * sg < .76) & (gy > 1.1) & (gy < 2.34) & (m['cockpit'] | m['door_part_' + s]))
m['fin'] = grow(m['fin'], 6); m['tailrotor'] = ((np.abs(gx + .35) < .075) & (np.abs(gy + 6.49) < .82)) | ((np.abs(gy + 6.49) < .05) & (np.abs(gx + .2) < .12))
for s in 'LR': m['skid_' + s] = grow(m['skid_' + s], 3)
ORDER = ['rotorhub', 'exhaust', 'engine', 'jammer', 'cowl_A', 'cowl_F', 'door_part_L', 'door_part_R', 'fin', 'tailrotor', 'tail_F', 'tail_R', 'nose', 'cockpit', 'hstab_L', 'hstab_R', 'fuselage_aft', 'OH58D_Kiowa', 'pylon_L', 'pylon_R', 'skid_L', 'skid_R']
taken = np.zeros_like(hub); tiles = {}
m['nose'] &= gy < 3.49                                       # without the probe on its tip
for p in ORDER:
    t = m[p] & ~taken; taken |= t; t = shrink(t, 2); t = biggest(t); tiles[p] = t
info = {}; prev = np.zeros((1024, 512, 3), np.float32)
for p in ORDER:
    t = tiles[p]; r = np.where(t.any(1))[0]; c = np.where(t.any(0))[0]
    if len(r) == 0: print("EMPTY", p); continue
    pad = 8; y0, y1, x0, x1 = (r[0] - pad) // 8 * 8, -(-(r[-1] + pad) // 8) * 8, (c[0] - pad) // 8 * 8, -(-(c[-1] + pad) // 8) * 8
    # 4-pixel grid keeps the shapes exact: 2 mask px = 1 texture px
    pw, ph = x1 - x0, y1 - y0; pw += -pw % 8; ph += -ph % 8; full = np.zeros((ph, pw), np.float32); sy, sx = max(0, -y0), max(0, -x0); sub = t[max(0, y0):y0 + ph, max(0, x0):x0 + pw]; full[sy:sy + sub.shape[0], sx:sx + sub.shape[1]] = sub
    g = box(full, 2); a = np.ones((*g.shape, 4), np.float32); a[..., :3] = (g * .804)[..., None]; save(a, OUT + r"\kiowa_status_%s.png" % p)
    info[p] = dict(x=(x0 + pw / 2) / K - 64, y=(y0 + ph / 2) / K - 128, w=pw / K, h=ph / K)
    print("%-13s centre %6.1f %7.1f  size %5.1f x %5.1f  area %5.0f" % (p, info[p]['x'], info[p]['y'], pw / K, ph / K, t.sum() / K / K))
json.dump(info, open(OUT + r"\kiowa_status.json", 'w'), indent=1)
L_hi = load(W + r"\st_line.png")[..., 3].copy()
# hand-drawn bits: rotor head with four blade roots, exhaust with its grate, tail rotor shaft (2 px lines like the rest)
lx = ((np.arange(1024) + .5) / 1024 - .5) * 128 / U; ly = ((np.arange(2048) + .5) / 2048 - .5) * 256 / U + CY; LX, LY = np.meshgrid(lx, ly); px = 128 / U / 1024; hw = 2.1 * px
def outline(d): return np.clip((hw - np.abs(d)) / px + .5, 0, 1)                   # d = signed distance to the shape
R0 = np.hypot(LX, LY); arms = np.full(R0.shape, 9.)
for q in range(4):
    t = np.pi / 4 + q * np.pi / 2; u = LX * np.sin(t) + LY * np.cos(t); v = LX * np.cos(t) - LY * np.sin(t); arms = np.minimum(arms, np.maximum(np.abs(v) - .085, np.abs(u - .3) - .32))
head = np.minimum(R0 - .47, arms)
big = L_hi; big[head < .01] = 0; big = np.maximum(big, outline(head)); big = np.maximum(big, outline(R0 - .20))
oval = np.hypot(LX, np.maximum(np.abs(LY + 1.57) - .235, 0)) - .195; big[oval < .02] = 0; big = np.maximum(big, outline(oval)); slat = np.minimum.reduce([np.abs(LY + 1.57 - i * .098) for i in range(-3, 4)]); big = np.maximum(big, np.where(oval < -.035, np.clip((hw * .8 - slat) / px + .5, 0, 1), 0))
shaft = np.minimum(np.maximum(np.abs(LY + 6.49) - .05, np.abs(LX + .2) - .12), np.maximum(np.abs(LX + .35) - .075, np.abs(LY + 6.49) - .82)); big[(LX < -.2) & (np.abs(LY + 6.49) < .9)] = 0; big = np.maximum(big, outline(shaft))
L = box(np.clip(big, 0, 1), 2) * .741; a = np.ones((1024, 512, 4), np.float32); a[..., :3] = L[..., None]; save(a, OUT + r"\kiowa_status.png")
# --- map icon: filled shape + four blades on the diagonals, thickened so they survive at 20 px
def poly(P, gx, gy):
    ins = np.zeros(gx.shape, bool)
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[i - 1]; c = ((y1 > gy) != (y2 > gy)); ins ^= c & (gx < (x2 - x1) * (gy - y1) / (y2 - y1 if y2 != y1 else 1e-9) + x1)
    return ins
N = 128; Q = 8; S = N * Q; k = 122 / 11.62; cy = (3.80 - 7.82) / 2                # px per metre, picture centre
ix = ((np.arange(S) + .5) / Q - N / 2) / k; IX, IY = np.meshgrid(ix, ix + cy)
body = np.zeros((S, S), bool)
src = np.isin(num, [ids.index(p) + 1 for p in ids if not p.startswith('skid') and p != 'tailrotor']); sj = np.clip(((IX * U / 128 + .5) * X).astype(int), 0, X - 1); si = np.clip((((IY - CY) * U / 256 + .5) * H).astype(int), 0, H - 1)
body = src[si, sj] & (np.abs(IX) < 64 / U) & (IY > -4.6) & (IY < 3.47); body = close(body, 10); body = grow(body, 3)
body |= (np.abs(IX) < np.interp(IY, [-7.3, -6.9, -2.2], [.08, .22, .27])) & (IY < -2.2) & (IY > -7.3)                              # boom a little thicker than life
body |= (np.abs(IX - .2) < np.interp(IY, [-7.81, -7.6, -6.7, -6.2], [.08, .15, .15, .0])) & (IY < -6.2) & (IY > -7.81)
body |= (np.abs(IX + .62) < .13) & (np.abs(IY + 6.49) < .86); body |= (IX < 0) & (IX > -.6) & (np.abs(IY + 6.49) < .13)      # tail rotor on its shaft, left
for q in range(4):
    t = np.pi / 4 + q * np.pi / 2; u = IX * np.sin(t) + IY * np.cos(t); v = IX * np.cos(t) - IY * np.sin(t)            # u along the blade, v towards the trailing edge (rotor turns anticlockwise)
    body |= poly([(0, -.19), (4.75, -.23), (5.34, .16), (5.34, .42), (4.75, .27), (.6, .27), (0, .19)], u, v)
g = box(body.astype(np.float32), Q); a = np.empty((N, N, 4), np.float32); a[..., :3] = .96; a[..., 3] = g; save(a, r"C:\Users\user\Desktop\KiowaMod\ref\tex\kiowa_mapicon.png")
yy, xx = np.where(g > .3); print("icon box", xx.min(), 127 - yy.max(), xx.max(), 127 - yy.min())
# --- preview: line | tiles coloured by neighbour | both, damaged
def comp(cols, line=True):
    o = np.zeros((1024, 512, 3), np.float32)
    for p, c in cols.items(): o += box(tiles[p].astype(np.float32), 2)[..., None] * np.array(c) * .804
    return np.clip(o + (L[..., None] if line else 0), 0, 1)
import colorsys
A = comp({}); Bp = comp({p: colorsys.hsv_to_rgb(i * .381 % 1, .75, .9) for i, p in enumerate(tiles)}); C = comp({'cowl_A': (1, .9, 0), 'engine': (1, .1, 0), 'tail_R': (1, .5, 0), 'skid_L': (.7, 0, .25), 'nose': (.6, .6, 0), 'pylon_R': (1, 0, 0), 'hstab_L': (.7, 0, .25)})
o = np.concatenate([A, Bp, C], 1); o = np.maximum(o, np.array([.03, .05, .09])); save(np.dstack([o, np.ones(o.shape[:2], np.float32)]), W + r"\st_preview.png"); print("OK")
# --- the front drawing on the weapons page uses the same light-adding material: solid black background instead of a clear one (safe to repeat)
p = r"C:\Users\user\Desktop\KiowaMod\ref\tex\kiowa_front_ortho.png"; a = load(p); a[..., :3] *= a[..., 3:4]; a[..., 3] = 1; save(a, p); print("front drawing", a.shape, float(a[..., 0].max()))
