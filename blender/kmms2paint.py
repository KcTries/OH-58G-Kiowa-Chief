# kmms2paint.py -- <old sheets> <old skin_pos.npy> <old skin_reg.npy> <new sheets> <workdir> <outdir> name... : takes the freshly painted sheets, but only inside the area the OLD
# sight owned. Every other pixel is copied from the old sheet, so the airframe's paint cannot change. Free pixels in that area get the nearest sight colour (no fringes at a distance).
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; OLD, OP, OR, NEW, W, OUT = A[:6]; NAMES = A[6:]; GEO = os.path.join(W, "texgeo"); os.makedirs(OUT, exist_ok=True); S = 4096
def parts(f): return open(f).read().split("\n")
def own(pos, reg, names): v = np.isfinite(np.load(pos)[..., 0]); r = np.load(reg)[..., 1]; s = np.isin(r, [i + 1 for i, n in enumerate(names) if n.startswith("MMS")]); return v & s, v & ~s
o_s, o_a = own(OP, OR, parts(os.path.join(os.path.dirname(OR), "skin_parts.txt"))); n_s, n_a = own(os.path.join(GEO, "skin_pos.npy"), os.path.join(GEO, "skin_reg.npy"), parts(os.path.join(GEO, "skin_parts.txt")))
print("COMP airframe pixels the same as before:", np.array_equal(o_a, n_a), int(o_a.sum()), "| old sight", int(o_s.sum()), "new sight", int(n_s.sum()), "| new sight on the airframe:", int((n_s & o_a).sum()), "outside the old sight:", int((n_s & ~o_s).sum()))
area = o_s.copy()                                              # the old sight's islands and the bleed round them, up to half way to the airframe
air = o_a.copy()
def grow(m): return m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
for _ in range(5): g = grow(area) & ~air; air |= grow(air) & ~g; area = g | area
def nearest(seed):
    """For every pixel the index of the nearest seed pixel (jump flooding)."""
    z = seed.shape[0]; src = np.where(seed.ravel(), np.arange(z*z, dtype=np.int32), -1).reshape(z, z); yy, xx = np.mgrid[0:z, 0:z].astype(np.int32); best = np.where(seed, 0, 2**30).astype(np.int32); k = 512
    while k:
        for dy, dx in ((0, k), (0, -k), (k, 0), (-k, 0), (k, k), (k, -k), (-k, k), (-k, -k)):
            r = np.full_like(src, -1); r[max(dy, 0):z + min(dy, 0), max(dx, 0):z + min(dx, 0)] = src[max(-dy, 0):z + min(-dy, 0), max(-dx, 0):z + min(-dx, 0)]
            d = np.where(r >= 0, (r//z - yy)**2 + (r % z - xx)**2, 2**30); m = d < best; best[m] = d[m]; src[m] = r[m]
        k //= 2
    return src
src = nearest(n_s); h_ = n_s.reshape(S//2, 2, S//2, 2).any((1, 3)); src2 = nearest(h_)
print("COMP area", int(area.sum()), "unfilled", int((area & (src < 0)).sum())); np.save(os.path.join(W, "mms2", "area.npy"), area)
def rd(p): im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); z = im.size[0]; c = im.channels; bpy.data.images.remove(im); return a.reshape(z, z, c)
for n in NAMES:
    a, b = rd(os.path.join(OLD, n + ".png")), rd(os.path.join(NEW, n + ".png")); z = a.shape[0]; k = S//z; assert a.shape == b.shape, (n, a.shape, b.shape); out = a.copy()
    if k == 1: m = area; s = src
    else: m = area.reshape(z, k, z, k).all((1, 3)); s = src2                       # half-size sheets: only pixels that lie wholly in the area
    out[m] = b.reshape(z*z, -1)[s[m]]; alpha = bool(a.shape[2] == 4 and a[..., 3].min() < 1)
    full = np.ones((z, z, 4), np.float32); full[..., :a.shape[2]] = out; im = bpy.data.images.new(n, z, z, alpha=alpha); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(full.ravel()); im.filepath_raw = os.path.join(OUT, n + ".png"); im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    c = rd(os.path.join(OUT, n + ".png")); print("COMP", n, z, "changed outside the sight's area:", int((np.abs(c[~m] - a[~m]) > 1e-6).any(1).sum()), "changed inside:", round(float((np.abs(c[m] - a[m]) > 1e-6).any(1).mean()), 2), "alpha", alpha)
