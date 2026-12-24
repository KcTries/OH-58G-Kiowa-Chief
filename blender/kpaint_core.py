# Shared core of the texture painters (kpaint.py skin, kpaint_small.py sight + blades). Not run directly: the caller sets
# ATLAS ("skin" / "mms" / "rotor") and execs this file.
import bpy, os, sys, math, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kext import *
import kparts
A = sys.argv[sys.argv.index("--") + 1:]; WORK, OUT = A[0], A[1]; WANT = (A[2] if len(A) > 2 and not A[2].startswith('--') else "livery_boscali_drab").split(",")
os.makedirs(OUT, exist_ok=True); GEO = os.path.join(WORK, "texgeo"); T0 = time.time()
def log(*a): print("PAINT %5.1fs" % (time.time() - T0), *a, flush=True)
load = lambda f: np.load(os.path.join(GEO, f + ".npy"))
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (0, 2, 4)]); return np.where(c <= 0.04045, c/12.92, ((c + 0.055)/1.055)**2.4).astype(np.float32)

# ------------------------------------------------------------------ texels
POS = load(ATLAS + "_pos"); S = POS.shape[0]; valid = np.isfinite(POS[..., 0]); IDX = np.flatnonzero(valid)
P = POS.reshape(-1, 3)[IDX]; N = load(ATLAS + "_nrm").reshape(-1, 3)[IDX]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
R_ = load(ATLAS + "_reg").reshape(-1, 3)[IDX]; REG = R_[:, 0]; PART = R_[:, 1]
PARTS = open(os.path.join(GEO, ATLAS + "_parts.txt")).read().split("\n") if ATLAS != "mms" else ["MMS"]; pid = lambda n: PARTS.index(n) + 1
ao = load(ATLAS + "_ao") if ATLAS != "rotor" else np.ones((S, S), np.float32)
for _ in range(4):                                         # grow shading into the uncovered edge pixels of each island
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        h_ = np.isnan(ao); ao[h_] = np.roll(ao, d, ax)[h_]
ao = np.nan_to_num(ao, nan=1.0)
AO = np.repeat(np.repeat(ao, S//ao.shape[0], 0), S//ao.shape[1], 1).reshape(-1)[IDX]
M = len(IDX); X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; skin = (REG == 0) if ATLAS == "skin" else np.ones(M, bool)
log("texels", M)
CELL = 0.03; org = np.array([-3.0, -9.0, -1.0]); DIM = (200, 460, 200)
c = np.floor((P - org)/CELL).astype(np.int32); key = (c[:, 0]*DIM[1] + c[:, 1])*DIM[2] + c[:, 2]
order = np.argsort(key, kind='stable'); ks = key[order]; del c
starts = np.searchsorted(ks, np.arange(DIM[0]*DIM[1]*DIM[2] + 1)); log("hashed")
def near(cell):
    """Texel indices in the 27 cells around an integer cell."""
    i, j, k = cell; out = []
    for a in (i-1, i, i+1):
        for b in (j-1, j, j+1):
            s = (a*DIM[1] + b)*DIM[2] + k; q = order[starts[s-1]:starts[s+2]]
            if len(q): out.append(q)
    return np.concatenate(out) if out else np.empty(0, np.int64)

# ------------------------------------------------------------------ surface tracing
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_kspace.blend"))
def bvh_of(names):
    V = []; F = []
    for n in names:
        o = bpy.data.objects[n]; b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
if ATLAS == "skin": BODY = bvh_of(["Kiowa", "cockpit", "nose", "fuselage_aft", "cowl_F", "cowl_A", "door_L", "door_R"]); TAIL = bvh_of(["tail_F", "tail_R", "hstab_L", "hstab_R", "fin"])
elif ATLAS == "mms": BODY = bvh_of(["MMS", "MMS_yaw", "MMS_pitch"])
else: BODY = None
STEP = 0.003
def sample(pts, step=STEP):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        a = np.array(a, float); b = np.array(b, float); n = max(1, int(np.linalg.norm(b - a)/step))
        out += [a + (b - a)*i/n for i in range(n)]
    out.append(np.array(pts[-1], float)); return out
def cast(rays, tree, gap=0.035):
    """Fire rays (origin, dir); return runs of (pos, normal), split where the surface jumps."""
    runs = [[]]
    for o, d in rays:
        h = tree.ray_cast(Vector(o), Vector(d).normalized(), 9.0)
        if h[0] is None: runs.append([]); continue
        n = h[1] if h[1].dot(Vector(d)) < 0 else -h[1]
        if runs[-1] and (runs[-1][-1][0] - h[0]).length > gap: runs.append([])
        runs[-1].append((h[0], n))
    out = []
    for r in runs:                                         # where the surface tilts away from the rays, fill in to keep lines solid
        q = []
        for (a, na), (b, nb) in zip(r[:-1], r[1:]):
            m = max(1, int((b - a).length/STEP + 0.5)); q += [(a.lerp(b, i/m), na.lerp(nb, i/m)) for i in range(m)]
        if len(r) > 1: out.append(q + [r[-1]])
    return out
def side(s, pts, tree=None, x0=None):
    """Project (y, h) points onto one flank. Tail rays start 0.6 m out so they reach the boom, not the stabiliser tip."""
    x0 = x0 if x0 is not None else (0.6*s if tree is not None and tree is globals().get("TAIL") else 3.0*s)
    return cast([((x0, p[0], p[1]), (-s, 0, 0)) for p in sample(pts)], tree or BODY)
def top(pts, tree=None): return cast([((p[0], p[1], 5.0), (0, 0, -1)) for p in sample(pts)], tree or BODY)
def bottom(pts, tree=None): return cast([((p[0], p[1], -2.0), (0, 0, 1)) for p in sample(pts)], tree or BODY)
def front(pts, tree=None): return cast([((p[0], 6.0, p[1]), (0, -1, 0)) for p in sample(pts)], tree or BODY)
def ring(y, h, a0=0, a1=360, tree=None, slope=0.0, R=2.5):
    """Hoop around the body at station y (degrees: 0 = top, 90 = right), slope leans it with height."""
    rays = []
    for a in np.arange(a0, a1 + 0.01, 0.2):
        t = math.radians(a); dx, dz = math.sin(t), math.cos(t); rays.append(((dx*R, y + slope*(dz*R), h + dz*R), (-dx, -slope*dz, -dz)))
    return cast(rays, tree or BODY)
def oval(cx, cy, a, b, n=2.0, f=top, tree=None):
    t = np.linspace(0, 2*math.pi, 160); sp = lambda v: np.sign(v)*np.abs(v)**(2/n)
    return f([(cx + a*x, cy + b*y) for x, y in zip(sp(np.cos(t)), sp(np.sin(t)))], tree)
def rrect(y0, y1, h0, h1, r=0.02):
    pts = []
    for cy, ch, a in ((y1-r, h1-r, 0), (y0+r, h1-r, 90), (y0+r, h0+r, 180), (y1-r, h0+r, 270)):
        pts += [(cy + r*math.cos(math.radians(a+k)), ch + r*math.sin(math.radians(a+k))) for k in (0, 30, 60, 90)]
    return pts + [pts[0]]
def spaced(run, d, phase=0.5, off=0.0, tree=None):
    """Evenly spaced points along a run (arc length), optionally shifted sideways on the surface."""
    out = []; acc = -phase*d
    for k in range(1, len(run)):
        a, b = run[k-1][0], run[k][0]; L = (b - a).length
        if L < 1e-7: continue
        while acc + L >= 0:
            t = -acc/L; p = a.lerp(b, max(0, min(1, t))); n = run[k][1]
            if off:
                q = p + n.cross(b - a).normalized()*off; h = (tree or BODY).find_nearest(q, 0.05)
                if h[0] is None: acc -= d; continue
                p = h[0]; n = h[1] if h[1].dot(n) > 0 else -h[1]
            out.append((p, n)); acc -= d
        acc += L
    return out

# ------------------------------------------------------------------ stamping
HGT = np.zeros(M, np.float32); SEAM = np.zeros(M, np.float32); RIV = np.zeros(M, np.float32); HALO = np.zeros(M, np.float32); TINT = np.zeros(M, np.float32)
DARK = np.zeros(M, np.float32); WEARD = np.full(M, 0.2, np.float32)          # WEARD: distance to the nearest seam/rivet
stats = {"seam_m": 0.0, "rivets": 0}
def stamp_points(pts, R, fn):
    """fn(texel idx, distance to nearest stamped point): called per group of points sharing a hash cell."""
    if not pts: return
    C = np.array([p for p, n in pts], np.float32); NN = np.array([n for p, n in pts], np.float32)
    cc = np.floor((C - org)/CELL).astype(np.int32); o = np.lexsort(cc.T); cc = cc[o]; C = C[o]; NN = NN[o]
    cutp = np.flatnonzero(np.any(np.diff(cc, axis=0), axis=1)) + 1
    for a, b in zip(np.r_[0, cutp], np.r_[cutp, len(C)]):
        t = near(cc[a])
        if not len(t): continue
        d2 = ((P[t][:, None, :] - C[None, a:b])**2).sum(2); k = d2.argmin(1); d = np.sqrt(d2[np.arange(len(t)), k])
        ok = (d < R) & ((N[t]*NN[a:b][k]).sum(1) > 0.35)
        if ok.any(): fn(t[ok], d[ok])
def ss(a, b, x): t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)
def seam(runs, w=0.0030, depth=0.0014, strength=1.0):
    pts = [q for r in runs for q in r]; stats["seam_m"] += len(pts)*STEP
    def f(t, d):
        g = 1 - ss(w*0.35, w*1.35, d); HGT[t] = np.minimum(HGT[t], -depth*g); SEAM[t] = np.maximum(SEAM[t], g*strength); WEARD[t] = np.minimum(WEARD[t], d)
    stamp_points(pts, 0.028, f)
def rivets(pts, r=0.0046, h=0.0013, dome=True):
    stats["rivets"] += len(pts)
    def f(t, d):
        q = np.clip(1 - (d/r)**2, 0, 1)
        if dome: HGT[t] = np.maximum(HGT[t], h*np.sqrt(q))
        else: HGT[t] = np.where(d < r*1.25, -h*0.6*(1 - np.abs(d/r - 0.85)/0.4).clip(0, 1), HGT[t])   # flush screw: ring groove
        RIV[t] = np.maximum(RIV[t], 1 - ss(r*0.75, r*1.1, d)); HALO[t] = np.maximum(HALO[t], 1 - ss(r*0.9, r*2.6, d)); WEARD[t] = np.minimum(WEARD[t], np.maximum(d - r, 0))
    stamp_points(pts, 0.014, f)
def row(runs, d=0.032, offs=(0.0,), r=0.0046, tree=None, **k):
    for i, o in enumerate(offs): rivets([q for run in runs for q in spaced(run, d, 0.5*(i % 2) + 0.25, o, tree)], r, **k)
def joint(runs, d=0.032, gap=0.013, tree=None, one=False):       # butt seam with a rivet row each side
    seam(runs); row(runs, d, (gap,) if one else (gap, -gap), tree=tree)
def panel(s, pts, d=0.045, inset=0.014, r=0.0052, tint=0.0, tree=None):   # access panel: seam + flush fasteners just inside
    runs = side(s, pts, tree); seam(runs)
    cy = sum(p[0] for p in pts)/len(pts); ch = sum(p[1] for p in pts)/len(pts)
    k = [(cy + (p[0]-cy)*(1 - inset/max(0.02, abs(p[0]-cy)) if abs(p[0]-cy) > 0.02 else 1), ch + (p[1]-ch)*(1 - inset/max(0.02, abs(p[1]-ch)) if abs(p[1]-ch) > 0.02 else 1)) for p in pts]
    row(side(s, k, tree), d, r=r, dome=False)
    if tint: TINT[inside(s, pts)] += tint
def disc(p, n, R, h, ring=0.6, soft=0.0022):
    """Raised round plate of radius R (height h) on the skin at p, with a dark line round its edge."""
    p = np.array(p, np.float32); n = np.array(n, np.float32); q = P - p; t = np.flatnonzero((np.abs(q) < R + 0.02).all(1) & (N@n > 0.5)); q = q[t]; k = q@n; m = np.abs(k) < 0.03; t = t[m]; d = np.linalg.norm(q[m] - k[m][:, None]*n, axis=1)
    HGT[t] += h*(1 - ss(R - soft, R + soft, d)); g = 1 - ss(0.0010, 0.0038, np.abs(d - R)); SEAM[t] = np.maximum(SEAM[t], ring*g); WEARD[t] = np.minimum(WEARD[t], np.abs(d - R)); return t, d
def circle(p, n, R, k, off=0.0):
    """k points (with normals) evenly round a circle on the skin."""
    n = Vector(n); a = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((0, 1, 0))).normalized(); b = n.cross(a); return [(Vector(p) + (a*math.cos(2*math.pi*(i + off)/k) + b*math.sin(2*math.pi*(i + off)/k))*R, n) for i in range(k)]
def inside(s, pts):
    """Skin texels of one flank whose side projection falls inside a polygon."""
    y0, y1 = min(p[0] for p in pts), max(p[0] for p in pts); h0, h1 = min(p[1] for p in pts), max(p[1] for p in pts)
    t = np.flatnonzero((Y > y0) & (Y < y1) & (Z > h0) & (Z < h1) & (N[:, 0]*s > 0.3) & (X*s > 0.2)); a, b = Y[t], Z[t]; m = np.zeros(len(t), bool)
    for (p0, q0), (p1, q1) in zip(pts, pts[1:] + pts[:1]):
        if q0 == q1: continue
        m ^= ((q0 > b) != (q1 > b)) & (a < p0 + (b - q0)*(p1 - p0)/(q1 - q0))
    return t[m]
def louvres(s, y0, y1, h0, h1, n):
    panel(s, rrect(y0 - 0.022, y1 + 0.022, h0 - 0.022, h1 + 0.022, 0.012), 0.05, 0.010, 0.004)
    for i in range(n):
        h = h0 + (h1 - h0)*(i + 0.5)/n; runs = side(s, [(y0, h), (y1, h)])
        def f(t, d):
            z = Z[t] - h; HGT[t] = np.where(d < 0.009, np.where(z > 0, 0.0022*(1 - np.abs(z)/0.009), -0.0016*(1 - np.abs(z)/0.009)), HGT[t]); DARK[t] = np.maximum(DARK[t], np.where(z < 0.001, 1 - ss(0.001, 0.007, d), 0))
        stamp_points([q for r in runs for q in r], 0.012, f)

# ------------------------------------------------------------------ noise
def noise(q, seed=0):
    """Value noise 0..1 at points q (n,3)."""
    U = np.uint32; f = np.floor(q); g = f.astype(np.int32).astype(U); u = (q - f).astype(np.float32); u = u*u*(3 - 2*u); tot = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (g[:, 0]+U(dx))*U(374761393) + (g[:, 1]+U(dy))*U(668265263) + (g[:, 2]+U(dz))*U(1274126177) + U(seed*974711)
                h = (h ^ (h >> U(13)))*U(1274126177)
                tot = tot + ((h ^ (h >> U(16))) & U(0xffff)).astype(np.float32)/65535*(u[:, 0] if dx else 1-u[:, 0])*(u[:, 1] if dy else 1-u[:, 1])*(u[:, 2] if dz else 1-u[:, 2])
    return tot
# ------------------------------------------------------------------ compose
def image(arr, name, noncolor, size=S):
    ch = arr.shape[1]; full = np.zeros((S*S, 4), np.float32); full[IDX, :ch] = arr; w = np.zeros(S*S, np.float32); w[IDX] = 1
    full = full.reshape(S, S, 4); w = w.reshape(S, S)
    for _ in range(5):                                       # bleed colours past the island edges
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = (w == 0) & (np.roll(w, d, ax) > 0)
            if m.any(): full[m] = np.roll(full, d, ax)[m]; w[m] = 1
    if size < S: k = S//size; full = full.reshape(size, k, size, k, 4).mean((1, 3))
    if ch == 3: full[..., 3] = 1
    if not noncolor: full[..., :3] = np.where(full[..., :3] <= 0.0031308, full[..., :3]*12.92, 1.055*np.power(np.maximum(full[..., :3], 1e-8), 1/2.4) - 0.055)
    b = bpy.data.images.new(name, size, size, alpha=ch == 4); b.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    b.pixels.foreach_set(np.clip(full, 0, 1).astype(np.float32).ravel()); b.filepath_raw = os.path.join(OUT, name + ".png"); b.file_format = 'PNG'; b.save(); bpy.data.images.remove(b); log("saved", name, size)
def normal_map():
    # height gradient in texel space, scaled by the real size of a texel, gives the tangent-space normal
    HG = np.zeros(S*S, np.float32); HG[IDX] = HGT*(skin | (REG == 28)); HG = HG.reshape(S, S); V = valid
    def grad(ax):
        a_, b_ = np.roll(HG, -1, ax), np.roll(HG, 1, ax); va, vb = np.roll(V, -1, ax), np.roll(V, 1, ax)
        pa, pb = np.roll(POS, -1, ax), np.roll(POS, 1, ax)
        la = np.sqrt(((pa - POS)**2).sum(2)); lb = np.sqrt(((pb - POS)**2).sum(2)); va &= (la < 0.02); vb &= (lb < 0.02)
        num = np.where(va, a_ - HG, 0) + np.where(vb, HG - b_, 0); den = np.where(va, la, 0) + np.where(vb, lb, 0); return np.where(den > 1e-6, num/np.maximum(den, 1e-6), 0)
    gx, gy = grad(1), grad(0); n = np.stack([-gx, -gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n*0.5 + 0.5).reshape(-1, 3)[IDX]
