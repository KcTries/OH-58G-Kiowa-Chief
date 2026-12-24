# Internals of the OH-58D: what shows when a part breaks off. Built the way the game's own Ibis and Chicane are:
#  - inner skin = flipped copy of the outer faces with the same texture coordinates (add_inner_skin, run after the UV layout)
#  - hoop frames with lightening holes, square stringers, web beams
#  - the shared game materials jet_mechanical / aircraft_structure / honeycomb instead of our own texture sheet
# Placement of the electronics is by function (no public bay diagram of the 58D found): sight processor and targeting computers in
# the rear cabin racks, navigation and radios in the aft bay, warning-sensor and air-data boxes in the nose.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from kgeo import *
from kshape import *
V = Vector; MECH, STRUCT, HONEY, BLACK = "jet_mechanical", "aircraft_structure", "honeycomb", "Matte_black"
SLOTS = ["Kiowa_SkinInner", MECH, STRUCT, HONEY, BLACK]
# strips of the jet_mechanical sheet: (v0, v1); u runs along the piece
HOLES, TRUSS, PLAIN, ROD, PIPES, RIBS, TEETH, ISO, EXH = (.878, .939), (.826, .872), (.772, .790), (.806, .818), (.657, .755), (.362, .398), (.305, .355), (.44, .60), (.605, .640)

class G:
    """A piece made of loose faces, each with its own texture coordinates and a hint for which way is out."""
    def __init__(s, name, part, sm=35): s.n, s.p, s.sm, s.f = name, part, sm, []
    def q(s, pts, uvs, mat, hint): s.f.append(([V(p) for p in pts], uvs, mat, V(hint))); return s
    def done(s):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        for P, U, m, h in s.f:
            nn = V((0, 0, 0))
            for i in range(1, len(P) - 1): nn += (P[i] - P[0]).cross(P[i+1] - P[0])
            if nn.length < 1e-12: continue
            if nn.dot(h) < 0: P = P[::-1]; U = list(U)[::-1]
            f = bm.faces.new([bm.verts.new(p) for p in P]); f.material_index = SLOTS.index(m)
            for l, t in zip(f.loops, U): l[uv].uv = t
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-5); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); ob = new_obj(s.n, bm)
        for m in SLOTS: ob.data.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        ob["part"] = s.p; ob["mat"] = "guts"; ob["region"] = 0; smooth(ob, s.sm); return ob

# ------------------------------------------------------------------ building blocks
def hoop(name, part, outer, inner, y, t=0.018, closed=True, band=HOLES, dens=1.25):
    """Ring frame at station y: web with lightening holes on both sides and a plain inner flange. outer / inner = (x, h) lists."""
    g = G(name, part); n = len(outer); u = 0.0
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; a, b, c, d = outer[i], outer[j], inner[j], inner[i]; L = 0.5*(math.dist(a, b) + math.dist(c, d)); u1 = u + L*dens
        for s in (1, -1): g.q([(p[0], y + s*t/2, p[1]) for p in (a, b, c, d)], [(u, band[1]), (u1, band[1]), (u1, band[0]), (u, band[0])], MECH, (0, s, 0))
        m = V(((d[0] + c[0] - a[0] - b[0])/2, 0, (d[1] + c[1] - a[1] - b[1])/2))
        g.q([(d[0], y + t/2, d[1]), (c[0], y + t/2, c[1]), (c[0], y - t/2, c[1]), (d[0], y - t/2, d[1])], [(u*.6, PLAIN[1]), (u1*.6, PLAIN[1]), (u1*.6, PLAIN[0]), (u*.6, PLAIN[0])], MECH, m); u = u1
    if not closed:
        for a, d in ((outer[0], inner[0]), (outer[-1], inner[-1])):
            g.q([(a[0], y + t/2, a[1]), (a[0], y - t/2, a[1]), (d[0], y - t/2, d[1]), (d[0], y + t/2, d[1])], [(0, PLAIN[0]), (.01, PLAIN[0]), (.01, PLAIN[1]), (0, PLAIN[1])], MECH, (0, 0, -1))
    return g.done()

def stringer(name, part, pts, inw, w=0.018, d=0.018):
    """Square strip against the skin: pts on the skin side, inw = inward direction at each point; the skin-side face is left out."""
    g = G(name, part, 30); u = 0.0
    for k in range(len(pts) - 1):
        a, b = V(pts[k]), V(pts[k+1]); t = (b - a).normalized(); sa, sb = [t.cross(V(i)).normalized()*w/2 for i in (inw[k], inw[k+1])]; ia, ib = V(inw[k])*d, V(inw[k+1])*d; u1 = u + (b - a).length*.45
        U = [(u, PLAIN[0]), (u1, PLAIN[0]), (u1, PLAIN[1]), (u, PLAIN[1])]
        g.q([a + ia - sa, b + ib - sb, b + ib + sb, a + ia + sa], U, MECH, inw[k])
        for s in (1, -1): g.q([a + sa*s, b + sb*s, b + ib + sb*s, a + ia + sa*s], U, MECH, sa*s)
        u = u1
    return g.done()

def beam(name, part, p0, p1, w, h, up=(0, 0, 1), band=HOLES, dens=None):
    """Web beam: two deep sides with holes, plain caps and ends."""
    p0, p1 = V(p0), V(p1); t = (p1 - p0).normalized(); s = t.cross(V(up)).normalized()*w/2; k = s.cross(t).normalized()*h/2; L = (p1 - p0).length; dens = dens or (band[1] - band[0])/h; g = G(name, part, 30)
    for q in (1, -1):
        g.q([p0 + s*q - k, p1 + s*q - k, p1 + s*q + k, p0 + s*q + k], [(0, band[0]), (L*dens, band[0]), (L*dens, band[1]), (0, band[1])], MECH, s*q)
        g.q([p0 - s + k*q, p1 - s + k*q, p1 + s + k*q, p0 + s + k*q], [(0, PLAIN[0]), (L*.45, PLAIN[0]), (L*.45, PLAIN[1]), (0, PLAIN[1])], MECH, k*q)
        e = p1 if q > 0 else p0; g.q([e - s - k, e + s - k, e + s + k, e - s + k], [(0, PLAIN[0]), (.01, PLAIN[0]), (.01, PLAIN[1]), (0, PLAIN[1])], MECH, t*q)
    return g.done()

def tube(name, part, path, r, seg=8, mat=MECH, band=ROD, dens=.45, caps=True):
    path = [V(p) for p in path]; n = len(path); R = []; prev = None; g = G(name, part, 80 if seg > 5 else 95); u = [0.0]
    for i, p in enumerate(path):
        t = (path[min(i+1, n-1)] - path[max(i-1, 0)]).normalized(); ref = prev or (V((0, 0, 1)) if abs(t.z) < .9 else V((1, 0, 0))); s = (ref - t*ref.dot(t)).normalized(); prev = s; w = t.cross(s)
        R.append([p + (s*math.cos(2*math.pi*k/seg) + w*math.sin(2*math.pi*k/seg))*r for k in range(seg)])
        if i: u.append(u[-1] + (p - path[i-1]).length*dens)
    for i in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg; v0, v1 = [band[0] + (band[1] - band[0])*q/seg for q in (k, k + 1)]
            g.q([R[i][k], R[i][j], R[i+1][j], R[i+1][k]], [(u[i], v0), (u[i], v1), (u[i+1], v1), (u[i+1], v0)], mat, (R[i][k] + R[i][j])/2 - path[i])
    if caps:
        for i, s in ((0, -1), (-1, 1)): g.q(R[i], [(.003*math.cos(2*math.pi*k/seg) + .5, .781 + .003*math.sin(2*math.pi*k/seg)) for k in range(seg)], mat, (path[-1] - path[0])*s)
    return g.done()

FAN, DISC, SLATE = ((.797, .513), .066), ((.672, .540), .045), ((.80, .385), .045)
def lathe(name, part, o, axis, prof, seg=16, sm=40, ends=(SLATE, SLATE)):
    """Stepped round body. prof = [(distance along axis, radius, strip)] ; the strip belongs to the stretch up to the next entry:
    (v0, v1[, u0, u1]) on jet_mechanical, or a number = tiles of aircraft_structure round the body."""
    o = V(o); ax = V(axis).normalized(); ref = V((0, 0, 1)) if abs(ax.z) < .9 else V((0, 1, 0)); s = ax.cross(ref).normalized(); w = ax.cross(s); g = G(name, part, sm)
    D = [s*math.cos(2*math.pi*k/seg) + w*math.sin(2*math.pi*k/seg) for k in range(seg + 1)]
    for (d0, r0, b), (d1, r1, _) in zip(prof[:-1], prof[1:]):
        for k in range(seg):
            a, c = D[k], D[k+1]; m = (a + c)/2; f0, f1 = k/seg, (k + 1)/seg; ln = math.hypot(d1 - d0, r1 - r0); mat = MECH
            if isinstance(b, tuple):
                u0, u1 = (b[2], b[3]) if len(b) > 2 else (0, max(1, round(2*math.pi*max(r0, r1)*.9))); U = [(u0 + (u1 - u0)*f, v) for f, v in ((f0, b[0]), (f1, b[0]), (f1, b[1]), (f0, b[1]))]
            else: mat = STRUCT; U = [(b*f, .3 + d*.7) for f, d in ((f0, d0), (f1, d0), (f1, d1 + (0 if abs(d1 - d0) > .004 else ln)), (f0, d1 + (0 if abs(d1 - d0) > .004 else ln)))]
            g.q([o + ax*d0 + a*r0, o + ax*d0 + c*r0, o + ax*d1 + c*r1, o + ax*d1 + a*r1], U, mat, m*(d1 - d0) - ax*(r1 - r0))
    for e, (d, r, _), sg in ((ends[0], prof[0], -1), (ends[1], prof[-1], 1)):
        if e and r > .004: g.q([o + ax*d + D[k]*r for k in range(seg)], [(e[0][0] + e[1]*math.cos(2*math.pi*k/seg), e[0][1] + e[1]*math.sin(2*math.pi*k/seg)) for k in range(seg)], MECH, ax*sg)
    return g.done()

def crate(name, part, c, size, look="dark", rot=None, ch=0.012, bottom=True):
    """Equipment case: box with the four upright edges chamfered. look: dark (slate, riveted) or struct (light, panelled)."""
    c = V(c); sx, sy, sz = [q/2 for q in size]; M = rot or Matrix.Identity(3); g = G(name, part, 30); k = min(ch, sx*.5, sy*.5)
    P = [(sx, -sy + k), (sx, sy - k), (sx - k, sy), (-sx + k, sy), (-sx, sy - k), (-sx, -sy + k), (-sx + k, -sy), (sx - k, -sy)]; off = (hash(name) % 7)/7 if False else (sum(map(ord, name)) % 7)/7
    def U(a, b):                                                                   # a, b in metres on the face
        return (.68 + min(.27, max(0, a*.45)), .338 + min(.085, max(0, b*.45))) if look == "dark" else (off + a*.8, off*.6 + b*.8)
    mat = MECH if look == "dark" else STRUCT
    for i in range(8):
        a, b = P[i], P[(i + 1) % 8]; L = math.dist(a, b); n = V((b[1] - a[1], a[0] - b[0], 0))
        g.q([c + M @ V((*a, -sz)), c + M @ V((*b, -sz)), c + M @ V((*b, sz)), c + M @ V((*a, sz))], [U(0, 0), U(L, 0), U(L, 2*sz), U(0, 2*sz)], mat, M @ n)
    for s in ((1, -1) if bottom else (1,)): g.q([c + M @ V((*p, s*sz)) for p in P], [U(p[0] + sx, p[1] + sy) for p in P], mat, M @ V((0, 0, s)))
    return g.done()

def panel(name, part, pts, look="struct", hint=(0, 0, 1), both=False, dens=.55):
    """Flat plate given by its outline; textured by projection on its own plane."""
    pts = [V(p) for p in pts]; h = V(hint).normalized(); a = (pts[1] - pts[0]).normalized(); b = h.cross(a).normalized(); g = G(name, part)
    mat = {"struct": STRUCT, "honey": HONEY, "black": BLACK, "iso": MECH, "dark": MECH}[look]; w = max((p - pts[0]).dot(a) for p in pts) - min((p - pts[0]).dot(a) for p in pts); lo = min((p - pts[0]).dot(a) for p in pts); lb = min((p - pts[0]).dot(b) for p in pts); hb = max((p - pts[0]).dot(b) for p in pts) - lb
    def uv(p):
        x, y = (p - pts[0]).dot(a) - lo, (p - pts[0]).dot(b) - lb
        if look == "iso": return (.02 + .54*x/max(w, 1.2), .44 + .16*y/max(hb, .35))
        if look == "dark": return (.68 + .27*x/max(w, .6), .338 + .085*y/max(hb, .2))
        return (x*dens, y*dens)
    g.q(pts, [uv(p) for p in pts], mat, h)
    if both: g.q([p - h*.004 for p in pts], [uv(p) for p in pts], mat, -h)
    return g.done()

def avbox(name, part, c, size, face, look="dark", kind="radio"):
    """Electronics unit on its tray. face = direction of the front panel (x or y axis). kind adds what tells it apart:
    computer = cooling fins + connectors, optics = lens barrel + connector, radio = knobs + handle, power = finned heat sink + terminals."""
    c = V(c); f = V(face); s = V((0, 0, 1)).cross(f); hx = abs(f.x)*size[0]/2 + abs(f.y)*size[1]/2; hw = abs(s.x)*size[0]/2 + abs(s.y)*size[1]/2; hz = size[2]/2; out = [crate(name, part, c, size, look)]
    P = lambda a, b, d=0: c + f*(hx + d) + s*a + V((0, 0, b)); inv = "struct" if look == "dark" else "dark"
    out.append(panel(name + "_face", part, [P(-hw*.80, -hz*.78, .003), P(hw*.80, -hz*.78, .003), P(hw*.80, hz*.78, .003), P(-hw*.80, hz*.78, .003)], inv, f, dens=1.1))
    plug = lambda i, a, b, r=.017: out.append(lathe(name + "_plug%d" % i, part, P(a, b), f, [(0, r, ROD), (.020, r, ROD), (.020, r*.72, TEETH), (.034, r*.72, ROD)], 6, 40, (None, SLATE)))
    def handle(i, a):
        out.append(tube(name + "_grip%d" % i, part, [P(a, -hz*.55), P(a, -hz*.55, .030), P(a, hz*.55, .030), P(a, hz*.55)], .005, 4, BLACK))
    if kind == "computer":
        for i in range(3): plug(i, hw*(-.45 + .45*i), -hz*.38)
        n = 6
        for i in range(n):
            x = hw*(-.78 + 1.56*i/(n - 1)); g = G(name + "_fin%d" % i, part); a = [c - f*hx*.85 + s*x + V((0, 0, hz)), c + f*hx*.85 + s*x + V((0, 0, hz))]; u = V((0, 0, .022))
            for q in (1, -1): g.q([a[0] + s*.003*q, a[1] + s*.003*q, a[1] + s*.003*q + u, a[0] + s*.003*q + u], [(0, .80), (.1, .80), (.1, .805), (0, .805)], MECH, s*q)
            g.q([a[0] - s*.003 + u, a[1] - s*.003 + u, a[1] + s*.003 + u, a[0] + s*.003 + u], [(0, .80), (.1, .80), (.1, .805), (0, .805)], MECH, u); out.append(g.done())
        handle(0, hw*.88); handle(1, -hw*.88)
    elif kind == "optics":
        r = min(hz*.62, hw*.55); out.append(lathe(name + "_barrel", part, P(-hw*.30, 0), f, [(0, r*1.12, HOLES), (.012, r*1.12, ROD), (.012, r, TEETH), (.055, r, ROD), (.055, r*.80, ROD), (.040, r*.78, ROD)], 12, 40, (None, None)))
        out.append(panel(name + "_glass", part, [P(-hw*.30, 0, .041) + s*math.cos(q*math.pi/6)*r*.79 + V((0, 0, math.sin(q*math.pi/6)*r*.79)) for q in range(12)], "black", f)); plug(0, hw*.45, hz*.35); plug(1, hw*.45, -hz*.35)
    elif kind == "power":
        for i in range(4): plug(i, hw*(-.6 + .4*i), hz*.30, .012)
        handle(0, hw*.88)
    else:
        plug(0, -hw*.45, -hz*.2, .013); plug(1, hw*.45, -hz*.2, .013); handle(0, 0)
    return out

# ------------------------------------------------------------------ sections
def section(top, bot, w, hc, nup, ndn, n, off, offs=None):
    """Superellipse outline (x, h), moved inward by off."""
    P = superring(hc, w, top - hc, hc - bot, nup, ndn, n); out = []
    for x, h in P:
        a, e = (top - hc, nup) if h >= hc else (hc - bot, ndn); gx = math.copysign(abs(x/w)**(e - 1)/w, x); gh = math.copysign(abs((h - hc)/a)**(e - 1)/a, h - hc); L = math.hypot(gx, gh) or 1
        out.append((x - gx/L*off, h - gh/L*off))
    return out
def pod_sec(y, off, n=20): return section(POD_TOP(y), POD_BOT(y), POD_W(y), POD_HC(y), POD_NUP(y), POD_NDN(y), n, off)
def boom_sec(y, off, n=12): c, a, w = BOOM_HC(y), BOOM_A(y), BOOM_W(y); return section(c + a, c - a, w, c, 2.2, 2.2, n, off)

def pod_hoop(name, part, y, d=0.050, skin=0.005): return hoop(name, part, pod_sec(y, skin), pod_sec(y, skin + d), y)
def lines(name, part, sec, ys, idx, n, skin=0.004):
    """Stringers following the skin at the given outline positions."""
    out = []
    for i in idx:
        A = [sec(y, skin, n)[i] for y in ys]; B = [sec(y, skin + .05, n)[i] for y in ys]; pts = [(a[0], y, a[1]) for a, y in zip(A, ys)]; inw = [V((b[0] - a[0], 0, b[1] - a[1])).normalized() for a, b in zip(A, B)]
        out.append(stringer("%s_%d" % (name, i), part, pts, inw))
    return out

# ------------------------------------------------------------------ the parts
AFT_Y = -0.72; NOSE_Y = 2.47
SH = 1.862                                                                        # height of the drive shaft behind the engine
ENG = V((0, 0, 2.035))                                                            # engine centreline
def shaft_h(y):
    """Tail drive shaft height: level behind the engine, then along the boom top to the tail gearbox input."""
    return SH if y > -2.28 else SH + (1.94 - SH)*(y + 2.28)/(-6.30 + 2.28)
def coupling(name, part, y, h, r=.042):
    return lathe(name, part, (0, y + .016, h), (0, -1, 0), [(0, r, ROD), (.008, r, ROD), (.008, r*.7, ROD), (.012, r*.7, ROD), (.012, r, ROD), (.020, r, ROD), (.020, r*.7, ROD), (.024, r*.7, ROD), (.024, r, ROD), (.032, r, ROD)][::1], 10, 40)

def centre_fuselage():
    P = "fuselage"; out = [pod_hoop("gf_%.2f" % y, P, y) for y in (0.70, 0.36, 0.03, -0.34, -0.695)]
    out += lines("gs", P, pod_sec, (0.88, 0.44, 0.03, -0.34, -0.71), (2, 4, 6, 8, 12, 14, 16, 18), 20)
    for sd in (1, -1):
        from kext import belly; k = [(sd*.24, y, belly(.24, y) + .060) for y in (.90, -.10, -.42, -.70)]; out += [beam("g_keel_%d_%d" % (sd, i), P, k[i], k[i+1], .020, .10) for i in range(3)]
        out.append(beam("g_roofbeam_%d" % sd, P, (sd*.25, .60, 1.800), (sd*.25, -.70, 1.795), .024, .085))
    for y in (.27, -.27): out.append(beam("g_roofcross_%.2f" % y, P, (-.38, y, 1.780), (.38, y, 1.780), .022, .06))
    out.append(panel("g_floor", P, [(-.645, .88, .632), (.645, .88, .632), (.645, .035, .632), (-.645, .035, .632)], "honey", (0, 0, 1), True))
    # fuel cell behind the cabin, strapped down, filler neck out to the cap on the right
    ys = (.015, -.05, -.58, -.645); ring = lambda y, o: [(x, min(h, 1.27 - (o - .070))) for x, h in pod_sec(y, o)]; g = G("g_tank", P, 40); R = [ring(ys[0], .115), ring(ys[1], .070), ring(ys[2], .070), ring(ys[3], .115)]
    for k in range(3):
        u = 0
        for i in range(20):
            j = (i + 1) % 20; a, b, c, d = R[k][i], R[k][j], R[k+1][j], R[k+1][i]; L = math.dist(a, b); q = [(a[0], ys[k], a[1]), (b[0], ys[k], b[1]), (c[0], ys[k+1], c[1]), (d[0], ys[k+1], d[1])]
            g.q(q, [(.68 + min(.27, (x if t < 2 else x)*.45), .338 + (.0 if t in (0, 1) else .085)) for t, x in enumerate((0, L, L, 0))], MECH, (a[0] + b[0], (0.3 if k == 0 else -0.3 if k == 2 else 0)*2, a[1] + b[1] - 1.8))
    for k, s in ((0, 1), (3, -1)): g.q([(x, ys[k], h) for x, h in R[k]], [(.815 + x*.24, .38 + (h - .9)*.11) for x, h in R[k]], MECH, (0, s, 0))
    out.append(g.done())
    for y in (-.16, -.46):
        o, i = ring(y, .064), ring(y, .072); g = G("g_strap_%.2f" % y, P, 40)
        for a in range(20):
            b = (a + 1) % 20; g.q([(o[a][0], y + .02, o[a][1]), (o[b][0], y + .02, o[b][1]), (o[b][0], y - .02, o[b][1]), (o[a][0], y - .02, o[a][1])], [(0, .905), (.1, .905), (.1, .945), (0, .945)], MECH, (o[a][0], 0, o[a][1] - .9))
            for s in (1, -1): g.q([(o[a][0], y + .02*s, o[a][1]), (o[b][0], y + .02*s, o[b][1]), (i[b][0], y + .02*s, i[b][1]), (i[a][0], y + .02*s, i[a][1])], [(0, PLAIN[0]), (.1, PLAIN[0]), (.1, PLAIN[1]), (0, PLAIN[1])], MECH, (0, s, 0))
        out.append(g.done())
    out.append(tube("g_filler", P, [(.50, -.50, 1.19), (.56, -.53, 1.20), (.625, -.55, 1.205)], .032, 8)); out.append(tube("g_fuelline", P, [(.20, -.40, 1.26), (.20, -.40, 1.50), (.20, -.55, 1.62), (.20, -.72, 1.66)], .012, 5, BLACK))
    # rear cabin racks: sight processor and targeting computers right, displays / data link / recorder left
    for sd in (1, -1):
        for x in (.09, .535):
            for y in (.17, .66): out.append(beam("g_post_%d_%.2f_%.2f" % (sd, x, y), P, (sd*x, y, .63), (sd*x, y, 1.60), .018, .024, (0, 1, 0), PLAIN, .45))
        for h in (.655, 1.00, 1.33): out.append(panel("g_shelf_%d_%.2f" % (sd, h), P, [(sd*.08, .68, h), (sd*.545, .68, h), (sd*.545, .15, h), (sd*.08, .15, h)], "struct", (0, 0, 1), True))
    F = (0, 1, 0)
    for nm, x, h, sz, look, kind in (("av_mission_computer_1", .200, .775, (.20, .40, .21), "dark", "computer"), ("av_mission_computer_2", .425, .775, (.20, .40, .21), "dark", "computer"),
                                     ("av_sight_processor", .3125, 1.135, (.40, .42, .25), "struct", "optics"), ("av_laser_supply", .3125, 1.445, (.36, .34, .20), "dark", "power"),
                                     ("av_targeting_computer", -.3125, .795, (.42, .42, .25), "struct", "computer"), ("av_symbol_generator", -.200, 1.115, (.20, .38, .20), "dark", "radio"),
                                     ("av_data_modem", -.425, 1.115, (.20, .38, .20), "dark", "radio"), ("av_video_recorder", -.3125, 1.435, (.34, .34, .17), "struct", "radio")):
        h = max(q for q in (.655, 1.00, 1.33) if q < h) + .001 + sz[2]/2; out += avbox(nm, P, (x, .42, h), sz, F, look, kind)
    # looms: rack to roof, and back over the tank
    for sd in (1, -1):
        out.append(tube("g_loom_%d" % sd, P, [(sd*.565, .22, .80), (sd*.565, .18, 1.30), (sd*.50, .10, 1.62), (sd*.42, -.30, 1.70), (sd*.36, -.72, 1.62)], .020, 6, BLACK)); out.append(tube("g_pipe_%d" % sd, P, [(sd*.668, .86, 1.30), (sd*.664, .03, 1.30), (sd*.602, -.34, 1.30), (sd*.548, -.70, 1.30)], .010, 5))
    return out + gearbox()

def gearbox():
    """Main transmission on the cabin roof under the mast: ring-gear case, planet stage under the mast socket, input quill aft."""
    P = "fuselage"; T = 1.862; out = [lathe("gb_case", P, (0, 0, T), (0, 0, 1), [(-.02, .135, 1), (.030, .165, 2), (.095, .178, HOLES), (.100, .203, ROD), (.122, .203, HOLES), (.127, .178, TEETH), (.150, .178, ROD), (.150, .150, ROD), (.120, .148, ROD)], 20, 40, (None, None))]
    g = [lathe("gb_sun", P, (0, 0, T + .10), (0, 0, 1), [(0, .042, TEETH), (.055, .042, ROD), (.055, .026, ROD), (.03, .026, ROD)], 12, 40, (None, SLATE)), panel("gb_floor", P, [(.15*math.cos(a*math.pi/10), .15*math.sin(a*math.pi/10), T + .118) for a in range(20)], "dark")]
    for k in range(4):
        a = math.pi/4 + k*math.pi/2; g.append(lathe("gb_planet_%d" % k, P, (.092*math.cos(a), .092*math.sin(a), T + .10), (0, 0, 1), [(0, .046, TEETH), (.045, .046, ROD), (.045, .018, ROD), (.056, .016, ROD)], 12, 40, (None, SLATE)))
    out += g
    q = lambda y, h=1.950, x=0: (x, y, h)
    out.append(lathe("gb_quill", P, q(-.13), (0, -1, 0), [(0, .088, 1), (.10, .080, ROD), (.10, .098, HOLES), (.118, .098, ROD), (.118, .060, 1), (.17, .050, ROD), (.17, .034, ROD)], 14)); out.append(tube("gb_shaft", P, [q(-.30), q(-.655, 1.905)], .022, 8))
    out.append(lathe("gb_coupling", P, q(-.325, 1.947), (0, -1, 0), [(0, .052, ROD), (.010, .052, ROD), (.010, .034, ROD), (.018, .034, ROD), (.018, .052, ROD), (.028, .052, ROD)], 12))
    out.append(lathe("gb_accessory", P, q(.13, 1.945, .02), (0, 1, 0), [(0, .070, 1), (.09, .064, ROD), (.09, .078, HOLES), (.104, .078, ROD), (.104, .050, PIPES), (.20, .046, ROD), (.20, .02, ROD)], 12))
    out.append(lathe("gb_filter", P, (-.205, .13, T + .008), (0, 0, 1), [(0, .034, 1), (.085, .034, ROD), (.085, .040, ROD), (.105, .040, ROD)], 10)); out.append(tube("gb_filterpipe", P, [(-.205, .13, T + .10), (-.205, .13, T + .135), (-.150, .10, T + .13)], .010, 5))
    out += [crate("gb_hydraulics", P, (.235, .30, T + .055), (.13, .15, .115), "struct"), lathe("gb_reservoir", P, (-.235, .33, T), (0, 0, 1), [(0, .055, ISO), (.12, .055, ROD), (.135, .038, ROD), (.15, .02, ROD)], 12), tube("gb_hyd_1", P, [(.20, .24, T + .08), (.18, .15, T + .09), (.15, .09, T + .08)], .009, 5), tube("gb_hyd_2", P, [(-.19, .33, T + .06), (0, .37, T + .05), (.18, .33, T + .06)], .009, 5, BLACK)]
    for sx in (1, -1):
        for sy in (1, -1):
            f = V((sx*.265, sy*.235, T + .012)); out.append(tube("gb_strut_%d_%d" % (sx, sy), P, [f, (sx*.135, sy*.120, T + .108)], .013, 6)); out.append(crate("gb_foot_%d_%d" % (sx, sy), P, f, (.060, .060, .030), "struct", None, .008, False))
    return out

def nose():
    P = "nose"; y = 2.516; A, B = pod_sec(y, .034, 32), pod_sec(y, .064, 32); k = [i for i in list(range(8, 25)) if A[i][1] < 1.02]; out = [hoop("gn_hoop", P, [A[i] for i in k], [B[i] for i in k], y, .018, False)]     # up to the windscreen sill
    # shelf above the chin windows, under the instrument hood: warning-sensor electronics, air data, nose junction box
    h0 = .905; out.append(panel("gn_shelf", P, [(-.44, 2.52, h0), (.44, 2.52, h0), (.36, 2.86, h0), (.17, 3.06, h0), (-.17, 3.06, h0), (-.36, 2.86, h0)], "struct", (0, 0, 1), True))
    for sd in (1, -1): out.append(beam("gn_beam_%d" % sd, P, (sd*.120, 2.510, .892), (sd*.120, 3.06, .892), .018, .018)); out.append(tube("gn_loom_%d" % sd, P, [(sd*.42, 2.70, .97), (sd*.54, 2.72, .98), (sd*.63, 2.75, 1.01)], .012, 5, BLACK))
    out += avbox("av_warning_optics", P, (.335, 2.645, h0 + .058), (.20, .20, .105), (0, -1, 0), "dark", "optics"); out += avbox("av_air_data", P, (-.335, 2.645, h0 + .058), (.20, .20, .105), (0, -1, 0), "struct", "radio")
    out += avbox("av_nose_junction", P, (0, 2.528, .90), (.40, .020, .22), (0, 1, 0), "dark", "power")
    return out

def cockpit_back():
    """Aft face of the cockpit: stiffened wall and a hoop, seen when the crew compartment breaks away."""
    P = "cockpit"; y = .945; wall = [(x, y + .012, h) for x, h in pod_sec(y, .054)]
    out = [panel("gc_wall", P, wall, "struct", (0, -1, 0)), pod_hoop("gc_hoop", P, y - .004, .045, .054)]
    for x in (-.36, -.12, .12, .36): out.append(beam("gc_rib_%.2f" % x, P, (x, y, .60), (x, y, 1.76), .020, .030, (0, 1, 0), PLAIN, .45))
    out.append(beam("gc_sill", P, (-.66, y - .002, 1.10), (.66, y - .002, 1.10), .035, .045, (0, 0, 1), HOLES))
    for sd in (1, -1): out.append(tube("gc_loom_%d" % sd, P, [(sd*.24, y - .02, .62), (sd*.24, y - .024, 1.30), (sd*.50, y - .024, 1.55)], .018, 6, BLACK))
    return out

def aft_fuselage():
    P = "fuselage_aft"; out = [pod_hoop("ga_%.2f" % y, P, y, d) for y, d in ((-.745, .050), (-1.13, .048), (-1.52, .044), (-1.90, .038), (-2.27, .030))]
    out += lines("gas", P, pod_sec, (-.735, -1.13, -1.52, -1.90, -2.10, -2.22, -2.30), (2, 4, 6, 8, 12, 14, 16, 18), 20)
    for h, w0, w1, y1 in ((1.20, .545, .395, -1.62), (1.50, .530, .345, -1.86)): out.append(panel("ga_shelf_%.2f" % h, P, [(-w0, -.77, h), (w0, -.77, h), (w1, y1, h), (-w1, y1, h)], "struct", (0, 0, 1), True))
    F = (0, 1, 0)
    # each unit stands on the shelf (or bar) below it
    for nm, x, y, h, sz, look, kind in (("av_nav_unit", .20, -.96, 1.605, (.26, .30, .19), "struct", "power"), ("av_radio_1", -.09, -.95, 1.60, (.16, .28, .18), "dark", "radio"), ("av_radio_2", -.28, -.95, 1.60, (.16, .28, .18), "dark", "radio"),
                                        ("av_threat_processor", .0, -1.38, 1.60, (.34, .28, .18), "dark", "computer"), ("av_jammer_supply", .0, -1.70, 1.585, (.24, .20, .15), "struct", "power"),
                                        ("av_inverter", .23, -.97, 1.300, (.26, .30, .18), "dark", "power"), ("av_flight_computer", -.21, -.97, 1.315, (.30, .32, .21), "struct", "computer"), ("av_battery", 0, -.98, .845, (.34, .30, .24), "dark", "power")):
        h = max(q for q in (.720, 1.20, 1.50) if q < h) + .001 + sz[2]/2; out += avbox(nm, P, (x, y, h), sz, F, look, kind)
    out.append(beam("ga_battery_bar", P, (-.40, -.98, .700), (.40, -.98, .700), .05, .040, (0, 0, 1), HOLES))
    for sd in (1, -1): out.append(tube("ga_loom_%d" % sd, P, [(sd*.36, -.73, 1.62), (sd*.34, -1.20, 1.72), (sd*.22, -1.80, 1.70), (sd*.12, -2.34, 1.66)], .019, 6, BLACK)); out.append(tube("ga_pipe_%d" % sd, P, [(sd*.505, -.73, 1.42), (sd*.42, -1.15, 1.42), (sd*.30, -1.80, 1.44)], .009, 5))
    out.append(tube("ga_ctrlrod", P, [(-.04, -.73, 1.78), (-.04, -2.34, 1.72)], .012, 6))
    # titanium engine deck on the roof
    g = G("ga_deck", P); ys = (-.73, -1.00, -1.30, -1.60, -1.85, -2.05); xs = (-.25, -.13, 0, .13, .25); from kext import pod_f
    def top(x, y):
        lo, hi = POD_HC(y), POD_TOP(y) + .01
        for _ in range(30): m = (lo + hi)/2; lo, hi = (m, hi) if pod_f(x, y, m) < 0 else (lo, m)
        return lo + .006
    for a, b in zip(ys[:-1], ys[1:]):
        for c, d in zip(xs[:-1], xs[1:]): k = [(c, a), (d, a), (d, b), (c, b)]; g.q([(x, y, top(x, y)) for x, y in k], [(x*.6 + .2, y*.6) for x, y in k], STRUCT, (0, 0, 1))
    out.append(g.done()); return out

def engine():
    """T703 (Allison 250-C30R): inlet and single-stage centrifugal compressor in front, two air tubes aft along the sides to the
    combustor at the tail, turbine and upward exhaust collector between them, accessory gearbox below with the drive output."""
    P = "engine"; Y = lambda y, x=0.0, h=0.0: V((x, y, ENG.z + h)); out = []; S0 = -.84
    prof = [(-.840, .128, ROD), (-.852, .150, ROD), (-.885, .150, ROD), (-.905, .128, ISO), (-.965, .116, ROD), (-.965, .130, ROD), (-.980, .130, ROD), (-.980, .117, ISO), (-1.130, .122, ROD), (-1.130, .134, HOLES), (-1.146, .134, ROD), (-1.146, .126, 2),
            (-1.215, .166, ROD), (-1.215, .176, HOLES), (-1.235, .176, ROD), (-1.235, .168, 2), (-1.300, .150, ROD), (-1.335, .112, 1), (-1.430, .112, ROD), (-1.430, .138, HOLES), (-1.447, .138, ROD), (-1.447, .124, RIBS), (-1.500, .126, EXH + (.62, 1.0)),
            (-1.515, .143, EXH + (.62, 1.0)), (-1.765, .143, EXH + (.62, 1.0)), (-1.780, .124, ROD), (-1.780, .138, HOLES), (-1.797, .138, ROD), (-1.797, .120, PIPES), (-1.885, .114, ROD), (-1.885, .127, HOLES), (-1.900, .127, ROD), (-1.900, .112, PIPES), (-2.050, .106, ROD), (-2.090, .080, ROD), (-2.105, .035, ROD), (-2.150, .016, ROD), (-2.150, .0, ROD)]
    out.append(lathe("t703_case", P, Y(0), (0, -1, 0), [(-y, r, b) for y, r, b in prof], 18, 40, (None, None)))
    # open inlet: throat, bladed wheel with its spinner
    out.append(lathe("t703_throat", P, Y(0), (0, 1, 0), [(-.915, .104, ROD), (-.840, .128, ROD)], 18, 60, (None, None))); th = out[-1].data; th.flip_normals()
    out.append(panel("t703_wheel", P, [Y(-.912, .106*math.cos(k*math.pi/9), .106*math.sin(k*math.pi/9)) for k in range(18)], "dark", (0, 1, 0))); w = out[-1].data
    for l in w.loops: c = w.vertices[l.vertex_index].co; w.uv_layers[0].data[l.index].uv = (FAN[0][0] + c.x/.106*FAN[1], FAN[0][1] + (c.z - ENG.z)/.106*FAN[1])
    out.append(lathe("t703_spinner", P, Y(-.914), (0, 1, 0), [(0, .036, ROD), (.030, .026, ROD), (.048, .006, ROD)], 10, 60, (None, SLATE)))
    for sd in (1, -1):
        out.append(tube("t703_airtube_%d" % sd, P, [Y(-1.262, .135*sd, .0), Y(-1.30, .190*sd, .0), Y(-1.40, .205*sd, .0), Y(-1.76, .200*sd, .0), Y(-1.90, .182*sd, .0), Y(-1.975, .100*sd, .0)], .032, 10, MECH, RIBS, .9))
        for y in (-1.44, -1.72): out.append(lathe("t703_clamp_%d_%.2f" % (sd, y), P, Y(y + .008, .2035*sd), (0, -1, 0), [(0, .037, ROD), (.016, .037, ROD)], 10, 40))
        # mounts to the deck
        out.append(tube("t703_mount_%d_f" % sd, P, [(.275*sd, -1.23, 1.858), Y(-1.225, .150*sd, -.075)], .012, 6)); out.append(tube("t703_mount_%d_r" % sd, P, [(.255*sd, -1.86, 1.846), Y(-1.79, .105*sd, -.075)], .012, 6)); out.append(tube("t703_mount_%d_d" % sd, P, [(.275*sd, -1.23, 1.858), Y(-1.44, .112*sd, -.070)], .010, 6))
    # accessory gearbox with starter-generator, fuel control, governor, oil filter; free-wheel unit and drive output
    gb = crate("t703_gearbox", P, (0, -1.345, 1.920), (.300, .200, .115), "struct", None, .03); out.append(gb)
    out.append(lathe("t703_starter", P, (.180, -1.250, 1.928), (0, 1, 0), [(0, .050, HOLES), (.014, .050, ROD), (.014, .044, ISO), (.135, .044, ROD), (.135, .036, TEETH), (.175, .034, ROD)], 12)); out.append(lathe("t703_fuelctl", P, (-.180, -1.250, 1.928), (0, 1, 0), [(0, .046, HOLES), (.014, .046, ROD), (.014, .036, 1), (.075, .036, ROD), (.075, .024, ROD), (.11, .022, ROD)], 10))
    out.append(crate("t703_governor", P, (-.110, -1.485, 1.915), (.075, .085, .075), "dark")); out.append(lathe("t703_oilfilter", P, (.110, -1.440, 1.915), (0, -1, 0), [(0, .030, 1), (.075, .030, ROD), (.085, .02, ROD)], 8))
    out.append(crate("t703_ignition", P, (.255, -1.02, 1.905), (.09, .15, .075), "dark")); out.append(tube("t703_ignlead", P, [(.255, -1.09, 1.93), (.265, -1.40, 2.10), (.22, -1.90, 2.10), Y(-2.04, .10, .02)], .007, 4, BLACK))
    out.append(lathe("t703_oiltank", P, (-.262, -.78, 1.862), (0, 0, 1), [(0, .070, ISO), (.17, .070, ROD), (.195, .045, ROD), (.195, .026, ROD), (.215, .026, ROD)], 12)); out.append(tube("t703_oilline", P, [(-.262, -.85, 1.90), (-.25, -1.05, 1.89), (-.16, -1.27, 1.90)], .009, 5, BLACK))
    out.append(tube("t703_fuelline", P, [(-.18, -1.22, 1.97), (-.20, -1.10, 2.10), (-.13, -1.25, 2.20), (-.10, -1.85, 2.165), Y(-2.12, 0, .01)], .008, 5)); out.append(tube("t703_bleed", P, [Y(-1.05, .05, .11), Y(-1.05, .10, .17), Y(-1.18, .17, .13), Y(-1.262, .15, .06)], .010, 5))
    out.append(tube("t703_driveshaft", P, [(0, -.655, 1.905), (0, -1.255, 1.880)], .020, 8)); out.append(coupling("t703_drive_cpl", P, -.665, 1.904, .046))
    out.append(lathe("t703_freewheel", P, (0, -1.44, SH + .004), (0, -1, 0), [(0, .040, 1), (.05, .034, ROD), (.05, .022, ROD)], 10, 40, (None, None))); out.append(tube("t703_tailshaft", P, [(0, -1.47, SH), (0, -2.255, SH)], .0145, 8)); out.append(coupling("t703_tail_cpl", P, -2.235, SH, .036)); out.append(crate("t703_hanger", P, (0, -1.93, SH - .006), (.085, .022, .040), "struct", None, .008))
    # firewall across the front of the engine bay, held by its own hoop, open in the middle for the air inlet and the shaft
    y = -.700; O = [(x, h) for x, h in superring(DH_BASE, DH_W(y) - .010, DH_TOP(y) - .034 - DH_BASE, .001, DH_N(y), 2.0, 32) if h > POD_TOP(y) + .006 and True]
    k0 = max(range(len(O)), key=lambda i: math.dist(O[i], O[i-1])); O = O[k0:] + O[:k0]                                # start at the open (deck) end
    b = POD_TOP(y) + .008; O = [(O[0][0], b)] + O + [(O[-1][0], b)]; cen = (0, ENG.z); I = []
    for x, h in O: d = V((x - cen[0], h - cen[1])).normalized(); I.append((cen[0] + d.x*.165, cen[1] + d.y*.165))
    g = G("t703_firewall", P)
    for i in range(len(O) - 1):
        for s in (1, -1): q = [O[i], O[i+1], I[i+1], I[i]]; g.q([(x, y + s*.004, h) for x, h in q], [(x*.9 + .5, h*.9) for x, h in q], STRUCT, (0, s, 0))
        q = [I[i], I[i+1]]; g.q([(q[0][0], y + .004, q[0][1]), (q[1][0], y + .004, q[1][1]), (q[1][0], y - .004, q[1][1]), (q[0][0], y - .004, q[0][1])], [(0, PLAIN[0]), (.05, PLAIN[0]), (.05, PLAIN[1]), (0, PLAIN[1])], MECH, (-q[0][0], 0, cen[1] - q[0][1]))
    out.append(g.done()); return out

def cowl_ribs():
    """Hoops inside the two cowlings; where the mast well or the exhaust passes, only the side legs."""
    out = []
    def dh(y, off): return section(DH_TOP(y), DH_BASE - .3, DH_W(y), DH_BASE, DH_N(y), 4, 36, off)
    for part, y, xmin in (("cowl_F", .86, 0), ("cowl_F", .62, 0), ("cowl_F", -.02, .345), ("cowl_F", -.425, 0), ("cowl_A", -.500, 0), ("cowl_A", -1.02, 0), ("cowl_A", -1.37, .235), ("cowl_A", -1.72, .235)):
        A, B = dh(y, .007), dh(y, .040); base = POD_TOP(y) + (.004 if y < 1.0 else .01); idx = [i for i in range(-17, 18) if A[i][1] > base and B[i][1] > base]
        runs = [idx] if not xmin else [[i for i in idx if i < 0 and abs(B[i][0]) > xmin], [i for i in idx if i > 0 and abs(B[i][0]) > xmin]]
        for r_, r in enumerate(runs):
            if len(r) < 2: continue
            o = [A[i] for i in r]; n = [B[i] for i in r]
            if not xmin or r_ == 0: o = [(o[0][0], base)] + o; n = [(n[0][0], base)] + n
            if not xmin or r_ == 1: o = o + [(o[-1][0], base)]; n = n + [(n[-1][0], base)]
            out.append(hoop("gr_%s_%.2f_%d" % (part, y, r_), part, o, n, y, .014, False))
    return out

def tail():
    out = []; P = "tail_F"
    for part, ys, d in (("tail_F", (-2.375, -2.93, -3.49, -4.05, -4.575), .034), ("tail_R", (-4.625, -5.18, -5.75, -6.30), .026)):
        for y in ys: out.append(hoop("gt_%.2f" % y, part, boom_sec(y, .004), boom_sec(y, .004 + d*(.7 if y < -5.5 else 1)), y, .014))
        for y in ys[::2]:                                                                             # cross bars carrying the control rod and the wiring
            for dh in ((.05, -.07) if y > -5.5 else (.03, -.05)): hw = BOOM_W(y)*(max(0, 1 - (abs(dh)/BOOM_A(y))**2.2))**(1/2.2) - .012; out.append(beam("gt_bar_%.2f_%.2f" % (y, dh), part, (-hw, y, BOOM_HC(y) + dh), (hw, y, BOOM_HC(y) + dh), .012, .020, (0, 0, 1), PLAIN, .45))
        out += lines("gts_" + part, part, boom_sec, (ys[0] + .02, (ys[0] + ys[-1])/2, ys[-1] - (.02 if part == "tail_F" else .30)), (2, 4, 8, 10), 12, .003)
    sh = lambda y: (0, y, shaft_h(y))
    out.append(tube("gt_shaft_F", P, [sh(-2.262), sh(-4.590)], .0145, 8)); out.append(tube("gt_shaft_R", "tail_R", [sh(-4.592), sh(-6.29)], .0145, 8))
    for part, ys in (("tail_F", (-2.275, -3.42, -4.575)), ("tail_R", (-4.610, -5.45))):
        for y in ys: out.append(coupling("gt_cpl_%.2f" % y, part, y, shaft_h(y), .034))
    for part, ys in (("tail_F", (-2.42, -3.46, -4.50)), ("tail_R", (-4.70, -5.50, -6.20))):                              # hanger bearings on the boom top
        for y in ys: z0 = BOOM_HC(y) + BOOM_A(y) - .004; z1 = shaft_h(y) + .026; out.append(crate("gt_hanger_%.2f" % y, part, (0, y, (z0 + z1)/2), (.090, .022, z1 - z0), "struct", None, .010))
    for part, a, b in (("tail_F", -2.33, -4.60), ("tail_R", -4.60, -6.42)):                                              # pitch control rod and wiring
        out.append(tube("gt_ctrl_" + part, part, [(-.045, a, BOOM_HC(a) + .05), (-.045*(.6 if b < -6 else 1), b, BOOM_HC(b) + (.05 if b > -6 else .02))], .011, 6)); out.append(tube("gt_loom_" + part, part, [(.05, a, BOOM_HC(a) - .07), (.05*(.7 if b < -6 else 1), b, BOOM_HC(b) - (.07 if b > -6 else .04))], .014, 6, BLACK))
    out += avbox("av_radar_warning", P, (0, -2.62, BOOM_HC(-2.62) - .075), (.20, .22, .10), (0, 1, 0), "dark", "radio")
    return out

def stub_ends():
    """Mast splines under the hub, spar stubs and honeycomb root ribs of the stabiliser."""
    out = [lathe("gh_mast", "rotorhub", (0, 0, 2.04), (0, 0, -1), [(0, .040, ROD), (.045, .040, TEETH), (.110, .040, ROD), (.120, .030, ROD)], 14, 40, (None, SLATE))]
    for sd, p in ((1, "hstab_R"), (-1, "hstab_L")): out.append(tube("gh_spar_%d" % sd, p, [(sd*.02, -3.86, 1.645), (sd*.16, -3.86, 1.645)], .022, 8, MECH, ROD, .45, True)); out.append(tube("gh_spar2_%d" % sd, p, [(sd*.04, -4.08, 1.645), (sd*.16, -4.08, 1.645)], .012, 6, MECH, ROD, .45, True))
    return out

def build_guts():
    out = centre_fuselage() + nose() + cockpit_back() + aft_fuselage() + engine() + cowl_ribs() + tail() + stub_ends()
    print("GUTS pieces", len(out), "tris", sum(len(p.vertices) - 2 for o in out for p in o.data.polygons)); return out

# ------------------------------------------------------------------ inner skin
def add_inner_skin(merged, rays=48):
    """After the UV layout: give every shell face (face attribute shell = 1) that can be seen from its back a flipped twin with the same
    texture coordinates, in the part's _guts mesh. Faces whose back never shows (closed boxes, sandwiched plates) get none."""
    from mathutils.bvhtree import BVHTree
    dirs = []
    for i in range(rays*2): z = 1 - (2*i + 1)/(rays*2); r = math.sqrt(1 - z*z); a = i*2.399963; dirs.append(V((r*math.cos(a), r*math.sin(a), z)))
    tot = 0; rep = {}
    for name, (o, part, mat) in list(merged.items()):
        if mat != "Kiowa_Skin" or "shell" not in o.data.attributes: continue
        me = o.data; sh = me.attributes["shell"].data; cand = [p for p in me.polygons if sh[p.index].value > .5]
        if not cand: continue
        VV = []; PP = []
        for (q, pq, mq) in merged.values():
            if pq != part or mq not in ("Kiowa_Skin", "Kiowa_Guts"): continue
            b = len(VV); VV += [q.matrix_world @ v.co for v in q.data.vertices]; PP += [tuple(b + i for i in p.vertices) for p in q.data.polygons]
        T = BVHTree.FromPolygons(VV, PP); mw = o.matrix_world; n3 = mw.to_3x3(); gn = ("Kiowa" if part == "fuselage" else part) + "_guts"
        if gn not in merged:
            e = bmesh.new(); e.loops.layers.uv.new("UVMap"); q = new_obj(gn, e); [q.data.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m)) for m in SLOTS]; merged[gn] = (q, part, "Kiowa_Guts")
        g = merged[gn][0]; bm = bmesh.new(); bm.from_mesh(g.data); uv = bm.loops.layers.uv["UVMap"]; src = me.uv_layers.active.data; si = [m.name for m in g.data.materials].index("Kiowa_SkinInner"); vm = {}; n = 0; gi = g.matrix_world.inverted()
        for p in cand:
            nn = -(n3 @ p.normal).normalized(); vs = [mw @ me.vertices[i].co for i in p.vertices]; c = sum(vs, V())/len(vs); seen = False
            for q in [c] + [c.lerp(x, .75) for x in vs]:
                if any(d.dot(nn) > .03 and T.ray_cast(q + nn*.001, d, 15)[0] is None for d in dirs): seen = True; break
            if not seen: continue
            ls = list(p.loop_indices)[::-1]; f = bm.faces.new([vm.setdefault(me.loops[l].vertex_index, None) or vm.__setitem__(me.loops[l].vertex_index, bm.verts.new(gi @ (mw @ me.vertices[me.loops[l].vertex_index].co))) or vm[me.loops[l].vertex_index] for l in ls]); f.material_index = si; f.smooth = True; n += 1
            for l, k in zip(f.loops, ls): l[uv].uv = src[k].uv
        bm.to_mesh(g.data); bm.free(); smooth(g, 40); rep[name] = "%d/%d" % (n, len(cand)); tot += n
    print("INNER SKIN", tot, rep)
