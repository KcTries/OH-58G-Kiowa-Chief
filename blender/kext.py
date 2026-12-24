# Exterior detail parts for the OH-58D (K-space: X right, Y forward from mast, Z height AGL).
# Every builder returns a list of objects; each object carries ob["part"] and ob["mat"] tags that the
# main build uses to merge geometry into game parts and material groups.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from kgeo import *
from kshape import *
import kgeo as _g
import kparts
# outside parts: round shapes get only as many sides as their size needs, small edges one chamfer step
def cylinder(name, p0, p1, r0, r1=None, seg=16, caps=True):
    s = seg_for(max(r0, r1 or 0), seg); ob = _g.cylinder(name, p0, p1, r0, r1, s, caps); ob["sm"] = max(35.0, 360/s + 4); return ob
def sphere(name, center, radius, seg=24, rings=12, scale=(1, 1, 1)):
    s = seg_for(radius*max(scale), seg); ob = _g.sphere(name, center, radius, s, min(rings, max(4, s//2)), scale); ob["sm"] = 80.0; return ob
def box(name, center, size, bevel=0.0, segs=2): return _g.box(name, center, size, bevel, 1 if bevel < 0.018 else segs)

def tag(ob, part, mat="skin"):
    ob["part"] = part; ob["mat"] = mat
    return ob

def regn(ob, rid):
    ob["region"] = rid
    return ob

def tagall(obs, part, mat="skin"):
    for o in obs: tag(o, part, mat)
    return obs

def dh_halfwidth(z, h):
    """x of the doghouse side surface at station z and height h."""
    top = DH_TOP(z); w = DH_W(z); n = DH_N(z)
    a = top - DH_BASE
    t = min(max((h - DH_BASE)/a, 0.0), 0.999)
    return w*(1 - t**n)**(1.0/n)

def side_panel(name, z0, z1, h0, h1, side, inset=0.0, proud=0.004, nz=6, nh=4):
    """Thin plate conforming to the doghouse side between z0..z1, h0..h1 (side = +1 right, -1 left)."""
    bm = bmesh.new()
    grid = []
    for i in range(nz+1):
        z = z0 + (z1-z0)*i/nz
        row = []
        for j in range(nh+1):
            h = h0 + (h1-h0)*j/nh
            x = (dh_halfwidth(z, h) + proud - inset)*side
            row.append(bm.verts.new((x, z, h)))
        grid.append(row)
    for i in range(nz):
        for j in range(nh):
            bm.faces.new((grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]))
    ob = new_obj(name, bm)
    return ob

def dh_front_point(x, h, z_in=0.45):
    """Point on the doghouse's forward-facing surface at (x, h), with a numerical outward normal."""
    def inside(z, xx, hh):
        return hh <= DH_TOP(z) and abs(xx) <= dh_halfwidth(z, hh)
    def zf(xx, hh):
        lo, hi = z_in, 1.46
        for _ in range(40):
            m = 0.5*(lo + hi)
            if inside(m, xx, hh): lo = m
            else: hi = m
        return 0.5*(lo + hi)
    z = zf(x, h); e = 0.01
    dzdx = (zf(x + e, h) - zf(x - e, h))/(2*e); dzdh = (zf(x, h + e) - zf(x, h - e))/(2*e)
    n = Vector((-dzdx, 1.0, -dzdh)).normalized()
    return Vector((x, z, h)), n

# ---------------------------------------------------------------- exhaust duct + engine (inside the aft cowling)
EXH_TOPC = -1.57; EXH_BOTC = -1.64                                  # outlet / collector centre stations
EXH_A = 0.18; EXH_B = 0.42                                          # outlet semi-axes (across, along)
EXH_BOT = 2.17; EXH_RIM = 0.018                                     # collector height; rim height above the deck
ENG_H = 2.02; ENG_DY = 0.08                                         # engine centreline height, station shift

def exh_ring(u, grow=0.0, seg=36, lift=None):
    """Ring of the exhaust duct at fraction u (0 = deck outlet, 1 = collector); the outlet follows the deck curve."""
    k = u*u*(3 - 2*u); a = EXH_A + (0.165 - EXH_A)*k + grow; b = EXH_B + (0.13 - EXH_B)*k + grow
    cy = EXH_TOPC + (EXH_BOTC - EXH_TOPC)*k; n = 2.7 - 0.7*k; pts = []
    for i in range(seg):
        t = 2*math.pi*i/seg
        x = a*spow(math.cos(t), 2/n); y = cy + b*spow(math.sin(t), 2/n)
        top = DECK_H(y) + (EXH_RIM if lift is None else lift)
        pts.append(Vector((x, y, top + (EXH_BOT - top)*u)))
    return pts

def ring_solid(name, rings, close=True):
    """Skin a list of equal-length rings; close = cap both ends, else join the last ring back to the first."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rings]; seg = len(R[0])
    for A, B_ in list(zip(R[:-1], R[1:])) + ([] if close else [(R[-1], R[0])]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((A[k], A[j], B_[j], B_[k]))
    if close:
        bm.faces.new(list(reversed(R[0]))); bm.faces.new(R[-1])
    ob = new_obj(name, bm); fix_normals(ob); return ob

def cut(ob, cutter, keep=False):
    m = ob.modifiers.new("cut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cutter; m.solver = 'EXACT'
    apply_mods(ob)
    if not keep: bpy.data.objects.remove(cutter, do_unlink=True)

def paint_faces(ob, rules):
    """Per-face texture region: rules = [(region, test(centre, normal))]; first match wins, others stay skin."""
    me = ob.data; a = me.attributes.get("region") or me.attributes.new("region", 'FLOAT', 'FACE')
    for p in me.polygons:
        a.data[p.index].value = float(next((r for r, t in rules if t(p.center, p.normal)), 0))

def exhaust_grate(name, pitch=0.034, width=0.008):
    """Flat upward-facing crosshatch across the outlet, following the deck curve, 9 mm below the rim. The two
    strip directions are 1.5 mm apart in height so the crossings do not z-fight."""
    a = EXH_A - 0.006; b = EXH_B - 0.006; n = 2.7; bm = bmesh.new()
    H = lambda y, d: DECK_H(y) + EXH_RIM - 0.009 - d
    def quad(pts):
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    ext = lambda v, r, o: o*max(0.0, 1 - abs(v/r)**n)**(1/n)
    for k in range(-int((a - width)/pitch), int((a - width)/pitch) + 1):      # lengthwise, in short pieces
        x0 = k*pitch - width/2; x1 = x0 + width; l0 = ext(x0, a, b); l1 = ext(x1, a, b); N = 10
        for i in range(N):
            s0 = -1 + 2*i/N; s1 = -1 + 2*(i + 1)/N
            quad([(x, EXH_TOPC + y, H(EXH_TOPC + y, 0.0015)) for (x, y) in
                  ((x0, l0*s0), (x0, l0*s1), (x1, l1*s1), (x1, l1*s0))])
    for k in range(-int((b - width)/pitch), int((b - width)/pitch) + 1):      # crosswise
        y0 = k*pitch - width/2; y1 = y0 + width; l0 = ext(y0, b, a); l1 = ext(y1, b, a)
        quad([(x, EXH_TOPC + y, H(EXH_TOPC + y, 0)) for (x, y) in ((-l0, y0), (l0, y0), (l1, y1), (-l1, y1))])
    return new_obj(name, bm)

def build_exhaust():
    """Long oval outlet filling most of the aft deck (seen from above on an OH-58D over Korea, 2013), funnelling
    down to the exhaust collector of the single T703 / Allison 250-C30R; twin passages split by a centre plate."""
    out = []
    us = (0.0, 0.2, 0.45, 0.72, 1.0)
    duct = ring_solid("exhaust_duct", [exh_ring(u) for u in us] + [exh_ring(u, -0.012) for u in reversed(us)], close=False)
    smooth(duct, 50); out.append(regn(tag(duct, "exhaust"), 6))
    rim = ring_solid("exhaust_rim", [exh_ring(0, 0.028, lift=l) for l in (-0.012, 0.012)] +
                     [exh_ring(0, -0.008, lift=l) for l in (0.012, -0.012)], close=False)
    out.append(regn(tag(rim, "exhaust"), 1))
    bm = bmesh.new(); N = 8; cols = []                                          # centre plate, inside the funnel
    for i in range(N + 1):
        u = 0.06 + 0.92*i/N; r = exh_ring(u, -0.008)
        f = max(r, key=lambda p: p.y); b = min(r, key=lambda p: p.y)
        cols.append([[bm.verts.new((sx*0.006, p.y, p.z)) for p in (f, b)] for sx in (-1, 1)])
    for A, B_ in zip(cols[:-1], cols[1:]):
        for s in (0, 1): bm.faces.new((A[s][0], A[s][1], B_[s][1], B_[s][0]))
        for e in (0, 1): bm.faces.new((A[0][e], A[1][e], B_[1][e], B_[0][e]))
    for c in (cols[0], cols[-1]): bm.faces.new((c[0][0], c[0][1], c[1][1], c[1][0]))
    dv = new_obj("exhaust_divider", bm); fix_normals(dv); out.append(regn(tag(dv, "exhaust"), 6))
    fl = ring_solid("exhaust_inner", [exh_ring(0.985, -0.004), exh_ring(0.95, -0.004)])
    out.append(regn(tag(fl, "exhaust"), 6))
    out.append(regn(tag(exhaust_grate("exhaust_grate"), "exhaust"), 8))          # not on the real one; user request
    return out

def build_engine():
    """Simplified Rolls-Royce (Allison) 250-C30R turboshaft along the aircraft axis inside the aft cowling, fore to
    aft: inlet bellmouth + compressor, compressor scroll with the two air-transfer tubes running aft along the
    sides, reduction gearbox below, turbine section with the exhaust collector (outlet up into the duct), and the
    combustor at the tail. Only seen through the exhaust opening; kept inside the cowling skin."""
    out = []
    Y = lambda y, x=0.0, h=ENG_H: Vector((x, y + ENG_DY, h))
    def part(ob, reg=8): return regn(tag(ob, "engine"), reg)
    out.append(part(cylinder("eng_inlet", Y(-0.98), Y(-1.04), 0.13, 0.11, seg=24)))
    out.append(part(cylinder("eng_compressor", Y(-1.04), Y(-1.30), 0.11, 0.12, seg=24)))
    sc = sphere("eng_scroll", Y(-1.37), 1.0, 24, 12, (0.17, 0.08, 0.16)); smooth(sc, 50); out.append(part(sc))
    out.append(part(box("eng_gearbox", Y(-1.42, 0.0, ENG_H - 0.13), (0.22, 0.26, 0.18), bevel=0.03)))
    out.append(part(cylinder("eng_turbine", Y(-1.50), Y(-1.95), 0.13, 0.12, seg=24)))
    col = cylinder("eng_collector", Y(-1.58), Y(-1.86), 0.155, seg=32); smooth(col, 40); out.append(part(col, 1))
    out.append(part(cylinder("eng_combustor", Y(-1.95), Y(-2.12), 0.10, 0.085, seg=24)))
    out.append(part(sphere("eng_combustor_cap", Y(-2.12), 0.085, 16, 8, (1, 0.5, 1))))
    for side in (1, -1):                                   # air-transfer tubes: scroll -> combustor
        pts = [Y(-1.40, 0.16*side), Y(-1.60, 0.21*side), Y(-1.85, 0.20*side), Y(-2.02, 0.10*side)]
        for k in range(len(pts) - 1):
            out.append(part(cylinder("eng_airtube_%d_%d" % (side, k), pts[k], pts[k + 1], 0.034, seg=12)))
            if k: out.append(part(sphere("eng_airtube_j_%d_%d" % (side, k), pts[k], 0.034, 10, 5)))
    return out

# ---------------------------------------------------------------- AN/ALQ-144 infrared jammer ("disco ball")
JAM = Vector((0.0, -2.345, 0.0))
def build_jammer():
    """Faceted lamp drum on a tapered pedestal over the tail-boom root, right behind the doghouse and just under
    the drooping deck edge (Gangshan 633 and Fort-Campbell-era close-ups). Real drum: about 24 cm across."""
    out = []; P = "jammer"; hb, ht = 2.105, 2.315; r = 0.118; N, ROWS = 14, 3
    core = cylinder("jam_core", JAM + Vector((0, 0, hb)), JAM + Vector((0, 0, ht)), r - 0.004, seg=N)
    out.append(regn(tag(core, P), 7))
    bms = {k: bmesh.new() for k in (23, 24, 25)}                      # mirror facets, three coating tints
    pat = (23, 24, 23, 23, 24, 24, 23, 25, 23, 24, 24, 23, 24, 23)
    for i in range(N):
        a0 = 2*math.pi*(i + 0.05)/N; a1 = 2*math.pi*(i + 0.95)/N
        for j in range(ROWS):
            z0 = hb + (ht - hb)*(j + 0.04)/ROWS; z1 = hb + (ht - hb)*(j + 0.96)/ROWS
            bm = bms[pat[(i*3 + j*5) % N]]
            f = bm.faces.new([bm.verts.new(JAM + Vector((r*math.cos(a), r*math.sin(a), z)))
                              for (a, z) in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))])
            f.normal_update()
            c = f.calc_center_median() - JAM
            if f.normal.x*c.x + f.normal.y*c.y < 0: f.normal_flip()
    for rid, bm in bms.items(): out.append(regn(tag(new_obj("jam_facets_%d" % rid, bm), P), rid))
    out.append(regn(tag(cylinder("jam_cap", JAM + Vector((0, 0, ht)), JAM + Vector((0, 0, ht + 0.018)), 0.126, 0.118, seg=28), P), 1))
    out.append(regn(tag(cylinder("jam_ring", JAM + Vector((0, 0, hb - 0.012)), JAM + Vector((0, 0, hb)), 0.126, seg=28), P), 1))
    out.append(regn(tag(cylinder("jam_base", JAM + Vector((0, 0, hb - 0.075)), JAM + Vector((0, 0, hb - 0.012)), 0.128, 0.120, seg=28), P), 1))
    for k in range(6):                                                    # clamps and connectors around the base
        a = math.radians(30 + 60*k); d = Vector((math.cos(a), math.sin(a), 0))
        out.append(regn(tag(cylinder("jam_clamp_%d" % k, JAM + d*0.115 + Vector((0, 0, hb - 0.045)),
                                     JAM + d*0.150 + Vector((0, 0, hb - 0.045)), 0.013, seg=8), P), 8 if k % 2 else 1))
    bm = bmesh.new(); rings = []                                          # tapered pedestal
    for (h, y0, y1, hw) in ((2.032, -2.235, -2.455, 0.118), (1.99, -2.225, -2.462, 0.125), (1.66, -2.16, -2.56, 0.175)):
        pts = []
        for (sx, sy) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            y = y0 if sy > 0 else y1; c = 0.03
            pr = [Vector((sx*hw, y - sy*c, h)), Vector((sx*(hw - c), y, h))]
            pts += pr if sx*sy < 0 else list(reversed(pr))
        rings.append(pts)
    ped = ring_solid("jam_pedestal", rings); bm.free(); out.append(tag(ped, P))
    out.append(tag(box("jam_foot", (0, -2.565, 1.79), (0.26, 0.035, 0.10), bevel=0.01), P))
    return out

# ---------------------------------------------------------------- doghouse
WELL_A, WELL_B, WELL_Y, WELL_H = 0.335, 0.375, -0.02, 2.06
def tuck_under_roof(o, d=0.012):
    """The loft runs down to DH_BASE, which over the cabin is below the ceiling: open its floor and end the walls d under the roof skin."""
    from mathutils.bvhtree import BVHTree
    pod = build_pod(); T = BVHTree.FromPolygons([v.co.copy() for v in pod.data.vertices], [tuple(p.vertices) for p in pod.data.polygons]); bpy.data.objects.remove(pod, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.7 and max(v.co.z for v in f.verts) < DH_BASE + 0.03], context='FACES')
    for v in bm.verts:
        h = T.ray_cast(Vector((v.co.x, v.co.y, 3.0)), Vector((0, 0, -1)))[0]
        if h and v.co.z < h.z - d: v.co.z = h.z - d
    bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges[:]); bm.to_mesh(o.data); bm.free()
LIP_Y = -0.60
SHOULDER = pchip([(-0.80, 0.030), (-1.15, 0.032), (-1.30, 0.042), (-1.50, 0.070), (-1.70, 0.112), (-1.90, 0.130), (-2.10, 0.130), (-2.35, 0.115)])     # how far below the cowl's edge its lower strip lands on the hull
def shoulder_strips(cowl):
    """The fuselage narrows towards the boom but the cowl's lower edge runs level: a curved strip each side carries that edge down onto the
    hull, so nothing hangs over open air (Aoki-1, 92-00581: the skirt sits on the skin with only a seam). Closed at the boom end."""
    from mathutils.bvhtree import BVHTree
    tree = lambda o: BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    pod = build_pod(); T = tree(pod); bpy.data.objects.remove(pod, do_unlink=True); C = [tree(o) for o in cowl]
    def at(ts, y, h): return max((q[0].x for q in (t.ray_cast(Vector((2, y, h)), Vector((-1, 0, 0))) for t in ts) if q[0]), default=0)
    def edge(y): return next((h/1000 for h in range(1690, 1800, 2) if at(C, y, h/1000) > 0.2), DH_BASE)                                    # the cowl's lower edge climbs a little towards the front
    own = sorted({round(v.co.y, 3) for v in cowl[0].data.vertices if v.co.y < -0.85}, reverse=True); ys = own[:1]
    for y in own[1:]:
        if ys[-1] - y > 0.03: ys.append(y)                                                                                             # same stations as the skirt, so the two edges run together
    ys = [y + 0.0005 for y in ys if y > -2.27] + [-2.279, -2.31, -2.349]; print("SHOULDER stations", [round(y, 3) for y in ys]); out = []
    for side in (1, -1):
        bm = bmesh.new(); rows = []
        for y in ys:
            d = SHOULDER(y); E_ = edge(y); h1 = E_ - d; x0 = at(C, y, E_ + 0.006) - 0.0006; x1 = min(at([T], y, h1) - 0.006, x0 + 0.002); b = (at([T], y, h1) - at([T], y, h1 - 0.03))/0.03
            m0, m1 = Vector((x0, E_ - 0.36*d)), Vector((x1 + max(-0.4, min(0.4, b))*0.40*d, h1 + 0.40*d)); p0, p1 = Vector((x0, E_ + 0.006)), Vector((x1, h1))         # leaves the cowl straight down, meets the hull along its own slope
            q = [p0] + [p0*(1 - t)**3 + m0*3*t*(1 - t)**2 + m1*3*t*t*(1 - t) + p1*t**3 for t in (0.36, 0.68)] + [p1]
            rows.append([bm.verts.new((side*p.x, y, p.y)) for p in q])
        for a, b in zip(rows, rows[1:]):
            for i in range(3): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        e = rows[-1]; bm.faces.new(e + [bm.verts.new((side*(at([T], ys[-1], DH_BASE + 0.008) - 0.02), ys[-1], DH_BASE + 0.008))])          # end wall at the boom
        bm.normal_update()
        for f in bm.faces:
            if (f.normal.x*side < 0) if abs(f.normal.y) < 0.9 else (f.normal.y > 0): f.normal_flip()
        o = new_obj("dh_shoulder_%d" % side, bm); smooth(o, 40); out.append(tag(o, "cowl_A"))
    return out
def open_ends(o):
    """Take the lengthwise end caps and the hidden floor off a closed loft, leaving an open shell."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); ys = [v.co.y for v in bm.verts]; a, b = min(ys), max(ys)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4 or all(abs(v.co.y - a) < 1e-4 for v in f.verts) or all(abs(v.co.y - b) < 1e-4 for v in f.verts) or f.normal.z < -0.7], context='FACES')
    bm.to_mesh(o.data); bm.free()
def build_doghouse_parts():
    out = []
    fwd = build_doghouse(1.46, -0.45, "dh_fwd"); aft = build_doghouse(-0.45, -2.35, "dh_aft")
    hood = build_hood("dh_hood"); deck = build_deck_lip("dh_lip")
    # --- intake mouth: a deep opening under the deck, the hump running back into it
    cut(hood, super_slab("cut_mouth", (0, 0, 2.125), 0.235, 0.158, 0.45, 1.4, n=5.0, seg=28))
    # --- mast well: the deck is open around the mast down to the transmission, primer-coloured inside
    well = lambda h0, h1: ring_solid("cut_well", [[Vector((WELL_A*math.cos(t), WELL_Y + WELL_B*math.sin(t), h))
                                                   for t in [2*math.pi*i/32 for i in range(32)]] for h in (h0, h1)])
    for o in (fwd, hood, deck): cut(o, well(WELL_H, 2.7))
    # --- exhaust: funnel-shaped hole right down to the collector
    hole = lambda: ring_solid("cut_exh", [[p + Vector((0, 0, 0.3 if u == 0 else 0)) for p in exh_ring(max(u, 0), 0.003)]
                                          for u in (0.0, 0.0001, 0.2, 0.45, 0.72, 1.0)] +
                              [[p - Vector((0, 0, 0.03)) for p in exh_ring(1.0, 0.003)]])
    cut(aft, hole()); cut(deck, hole())
    # --- side openings: three columns of two plain slots, a tall vent behind them, and the rear opening under the deck
    boxes = []
    for side in (1, -1):
        for (y, h0, h1) in ((-0.82, 2.045, 2.175), (-0.82, 1.895, 2.02), (-1.19, 2.01, 2.14), (-1.19, 1.88, 1.985),
                            (-1.55, 1.985, 2.10), (-1.55, 1.875, 1.96)):
            boxes.append(box("c", (side*0.475, y, (h0 + h1)/2), (0.25, 0.048, h1 - h0)))
        b = box("c", (side*0.455, -1.91, 1.965), (0.25, 0.115, 0.19), bevel=0.02); apply_mods(b); boxes.append(b)
    cut(aft, join("cut_slots", boxes))
    cut(aft, super_slab("cut_rear", (0, 0, 2.245), 0.225, 0.075, -2.4, -2.03, n=6.0, seg=24))
    # texture regions of the cut faces
    inner = lambda c: (c.x/WELL_A)**2 + ((c.y - WELL_Y)/WELL_B)**2 < 1.02
    paint_faces(fwd, [(9, lambda c, n: c.z > WELL_H - 0.004 and inner(c))])
    paint_faces(hood, [(9, lambda c, n: inner(c)),
                       (6, lambda c, n: c.y > 0.44 and abs(c.x) < 0.2355 and 1.96 < c.z < 2.2835 and not (n.y > 0.4 and c.y > 0.5))])
    paint_faces(deck, [(9, lambda c, n: inner(c) and abs(n.z) < 0.5)])
    paint_faces(aft, [(6, lambda c, n: (abs(c.x) < 0.24 and c.y < -2.02 and 2.165 < c.z < 2.325 and c.y > -2.14)
                       or (-2.0 < c.y < -0.79 and abs(c.x) < dh_halfwidth(c.y, c.z) - 0.004 and c.z < 2.19 and c.z > 1.86)
                       or (abs(c.x) < 0.19 and -2.0 < c.y < -1.1 and c.z < DECK_H(c.y) - 0.03 and c.z > 2.1))])
    # the cowlings are open shells where they meet, so the ribs, gearbox and turbine show when one comes off
    for o, y in ((fwd, -0.45), (aft, -0.45)):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.y) > 0.99 and all(abs(v.co.y - y) < 0.001 for v in f.verts)], context='FACES'); bm.to_mesh(o.data); bm.free()
    deck.data.name = "dh_lip_A"; deck.name = "dh_lip_A"; dfw = deck.copy(); dfw.data = deck.data.copy(); dfw.name = "dh_lip_F"; bpy.context.scene.collection.objects.link(dfw)
    for o, keep_front in ((deck, False), (dfw, True)):              # deck plate: front half goes with the transmission cowling, rear half with the engine cowling
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, LIP_Y, 0), plane_no=(0, 1, 0), clear_inner=keep_front, clear_outer=not keep_front)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co.y - LIP_Y) < 1e-4 for v in e.verts)], sides=0); bm.to_mesh(o.data); bm.free()
    for o, part in ((fwd, "cowl_F"), (aft, "cowl_A"), (hood, "cowl_F"), (dfw, "cowl_F"), (deck, "cowl_A")):
        tidy(o, 0.5, 0.005); lean(o, 0.0022, 0.0010, 0.45)
        if o in (fwd, aft): tuck_under_roof(o)
        smooth(o, 35); out.append(tag(o, part))
    # flared skirt where the engine cowl meets the fuselage roof
    zs = stations([(-0.30, -2.28, 0.12)])
    sk = loft_fit("dh_skirt", zs, lambda z, seg: superring(DH_BASE, DH_W(z) + 0.034*min(1.0, max(0.0, (z + 2.30)/0.25)), 0.158, 0.001, 3.6, 2.0, seg), 96, tol=0.003, refine=2)
    smooth(sk, 40); out.append(tag(sk, "cowl_A")); open_ends(sk); tuck_under_roof(sk); out += shoulder_strips([sk, aft])
    # (the mesh inlet on the front of the hump, the round ports on the hood and the oval grille under it are painted: kpaint.py)
    # short stub antenna on the front deck edge
    out.append(tag(cylinder("deck_stub", (0, 0.55, 2.34), (0, 0.55, 2.46), 0.017, 0.013, seg=8), "cowl_F"))
    out += build_exhaust(); out += build_jammer()              # the engine itself is in kguts
    return out

def apply_rot(ob):
    ob.data.transform(ob.rotation_euler.to_matrix().to_4x4())     # about the object origin
    ob.rotation_euler = (0, 0, 0)

def apply_scale(ob):
    m = Matrix.Diagonal((*ob.scale, 1.0))
    ob.data.transform(m)
    ob.scale = (1, 1, 1)

def fin_blade(name, base, height, chord, thick, sweep=0.03):
    """Small swept blade antenna standing on +Z from base (K-space)."""
    bx, bz, bh = base
    ob = wing(name, (bx, bz + chord/2, bh - 0.01), (bx, bz + chord/2 - sweep, bh + height), chord, chord*0.6,
              thick/chord, (0, 0, 1), (0, -1, 0), (1, 0, 0), n=6)
    return ob

# ---------------------------------------------------------------- mast, swashplate, hub (stationary + rotating)
HUB = Vector((0, 0, HUB_H))
def build_mast_static():
    out = []
    # transmission top case, bellows and swashplate, sitting down inside the open deck well (Korea 2013, Iraq 2004)
    b = cylinder("mast_base", (0, 0, 2.03), (0, 0, 2.27), 0.20, 0.15, seg=20); smooth(b, 50)
    out.append(tag(b, "rotorhub"))
    out.append(tag(cylinder("mast_case_flange", (0, 0, 2.27), (0, 0, 2.29), 0.165, seg=20), "rotorhub"))
    bl = ring_solid("mast_bellows", [[Vector(((0.085 + 0.023*(k % 2))*math.cos(2*math.pi*i/16), (0.085 + 0.023*(k % 2))*math.sin(2*math.pi*i/16), 2.29 + 0.015*k)) for i in range(16)] for k in range(11)])
    out.append(tag(bl, "rotorhub"))                         # rubber bellows, one pleated tube
    sw = cylinder("swash_lower", (0, 0, 2.445), (0, 0, 2.485), 0.15, 0.16, seg=24); smooth(sw, 50)
    out.append(tag(sw, "rotorhub"))
    for k, a in enumerate((math.radians(90), math.radians(210), math.radians(330))):   # control actuators
        d = Vector((math.cos(a), math.sin(a), 0))
        out.append(tag(cylinder("servo_%d" % k, d*0.25 + Vector((0, 0, 2.05)), d*0.215 + Vector((0, 0, 2.30)), 0.030, seg=12), "rotorhub"))
        out.append(tag(cylinder("servo_rod_%d" % k, d*0.215 + Vector((0, 0, 2.30)), d*0.19 + Vector((0, 0, 2.465)), 0.014, seg=8), "rotorhub"))
        out.append(tag(cylinder("servo_arm_%d" % k, d*0.10 + Vector((0, 0, 2.465)), d*0.205 + Vector((0, 0, 2.465)), 0.020, seg=8), "rotorhub"))
    # stationary standpipe for the mast-mounted sight passes up through the hub
    sp = cylinder("standpipe", (0, 0, 3.10), (0, 0, 3.20), 0.055, seg=20)
    out.append(tag(sp, "rotorhub"))
    return out

def build_hub_rotating():
    out = []
    mast = cylinder("mast", (0, 0, 2.43), (0, 0, 3.02), 0.062, 0.062, seg=24); smooth(mast, 50)
    out.append(tag(mast, "rotorhub_visible"))
    sw = cylinder("swash_upper", (0, 0, 2.49), (0, 0, 2.54), 0.16, 0.13, seg=32); smooth(sw, 50)
    out.append(tag(sw, "rotorhub_visible"))
    # yoke: two stacked composite flexbeams crossing at the hub
    for k in range(2):
        a = math.pi/2*k + math.pi/4
        d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
        hz = 3.08 + 0.05*k
        bm = bmesh.new()
        L = 0.48; w0 = 0.15; w1 = 0.09; t = 0.035
        quad = []
        for (u, w) in ((-L, w1), (-0.12, w0), (0.12, w0), (L, w1)):
            quad.append([bm.verts.new(d*u + s*sw_*w + Vector((0, 0, hz + tz*t))) for sw_ in (-1, 1) for tz in (-0.5, 0.5)])
        out_ob = None
        # build as hull of the point cloud (simple, convex enough for a flexbeam)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        ob = new_obj("yoke_%d" % k, bm)
        out.append(tag(ob, "rotorhub_visible"))
    out.append(tag(cylinder("hub_plate_top", (0, 0, 3.155), (0, 0, 3.185), 0.20, 0.19, seg=24), "rotorhub_visible"))
    out.append(tag(cylinder("hub_plate_bot", (0, 0, 3.015), (0, 0, 3.045), 0.19, 0.20, seg=24), "rotorhub_visible"))
    for k in range(8):
        t = 2*math.pi*(k + 0.5)/8
        out.append(tag(cylinder("hub_bolt_%d" % k, (0.16*math.cos(t), 0.16*math.sin(t), 3.005), (0.16*math.cos(t), 0.16*math.sin(t), 3.195), 0.012, seg=6), "rotorhub_visible"))
    hubcap = sphere("hub_cap", (0, 0, 3.16), 0.12, 16, 8, (1, 1, 0.45))
    out.append(tag(hubcap, "rotorhub_visible"))
    # blade grips + elastomeric dampers + pitch horns, pitch links to the swashplate (4)
    for k in range(4):
        a = math.pi/2*k + math.pi/4
        d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
        g = cylinder("grip_%d" % k, d*0.30 + Vector((0, 0, 3.10)), d*0.60 + Vector((0, 0, 3.10)), 0.068, 0.058, seg=12)
        smooth(g, 45); out.append(tag(g, "rotorhub_visible"))
        # blade-bolt block at the outer end of the grip (blade root clevis) and the inner bearing housing
        out.append(tag(oriented_box("grip_block_%d" % k, d*0.57 + Vector((0, 0, 3.10)), d, s, Vector((0, 0, 1)), (0.11, 0.15, 0.12)), "rotorhub_visible"))
        out.append(tag(cylinder("grip_bolt_%d" % k, d*0.57 + Vector((0, 0, 3.035)), d*0.57 + Vector((0, 0, 3.175)), 0.022, seg=6), "rotorhub_visible"))
        out.append(tag(cylinder("grip_bearing_%d" % k, d*0.24 + Vector((0, 0, 3.10)), d*0.31 + Vector((0, 0, 3.10)), 0.085, 0.08, seg=14), "rotorhub_visible"))
        dmp = cylinder("damper_%d" % k, d*0.20 + s*0.10 + Vector((0, 0, 3.10)), d*0.42 + s*0.07 + Vector((0, 0, 3.10)),
                       0.035, seg=12)
        out.append(tag(dmp, "rotorhub_visible"))
        horn_end = d*0.24 - s*0.18 + Vector((0, 0, 3.06))
        hn = cylinder("horn_%d" % k, d*0.36 - s*0.04 + Vector((0, 0, 3.08)), horn_end, 0.022, 0.016, seg=8)
        out.append(tag(hn, "rotorhub_visible"))
        lk_bot = Vector((horn_end.x*0.97, horn_end.y*0.97, 2.535))
        out.append(tag(cylinder("swash_arm_%d" % k, Vector((lk_bot.x*0.35, lk_bot.y*0.35, 2.515)), lk_bot - Vector((0, 0, 0.015)), 0.024, 0.018, seg=8), "rotorhub_visible"))
        out.append(tag(box("swash_lug_%d" % k, lk_bot - Vector((0, 0, 0.015)), (0.04, 0.04, 0.03)), "rotorhub_visible"))
        lk = cylinder("pitchlink_%d" % k, lk_bot, horn_end, 0.016, seg=8)
        out.append(tag(lk, "rotorhub_visible"))
    return out

# ---------------------------------------------------------------- mast mounted sight (separate weapon mount mesh)
def ring_tube(name, p0, p1, ro, ri, seg=32):
    """Hollow cylinder (annulus extruded p0->p1): rims, hoods, seam bands."""
    seg = seg if seg > 40 else seg_for(ro, seg)
    p0 = Vector(p0); p1 = Vector(p1); ax = (p1 - p0).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    s = ax.cross(ref).normalized(); u = ax.cross(s).normalized()
    bm = bmesh.new(); R = []
    for (p, r) in ((p0, ro), (p1, ro), (p1, ri), (p0, ri)):
        R.append([bm.verts.new(p + (s*math.cos(2*math.pi*k/seg) + u*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for a_, b_ in ((R[0], R[1]), (R[1], R[2]), (R[2], R[3]), (R[3], R[0])):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a_[k], a_[j], b_[j], b_[k]))
    ob = new_obj(name, bm); fix_normals(ob); ob["sm"] = max(35.0, 360/seg + 4); return ob

def super_slab(name, c, a, b, y0, y1, shrink=0.0, n=3.0, seg=28):
    """Rounded-rectangle (superellipse |x/a|^n+|z/b|^n=1) slab extruded along +Y from y0 to y1 about centre c,
    the front ring shrunk by `shrink` for a chamfered edge."""
    bm = bmesh.new(); rings = []
    for (y, d) in ((y0, 0.0), (y1, shrink)):
        ring = []
        for k in range(seg):
            t = 2*math.pi*k/seg
            ring.append(bm.verts.new(Vector(c) + Vector(((a - d)*spow(math.cos(t), 2/n), y, (b - d)*spow(math.sin(t), 2/n)))))
        rings.append(ring)
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[1])
    ob = new_obj(name, bm); fix_normals(ob); return ob

MMS_TV = Vector((-0.100, 0.0, 0.025))        # TV/laser window centre (x, -, z) relative to the ball centre
def build_mms():
    """McDonnell Douglas mast-mounted sight, from close-ups of preserved OH-58Ds (Hongchailin 620, Guishan 624,
    Ching Chuang Kang rear view): 0.64 m ball whose front is cut flat and carries a protruding rounded-rectangle
    sensor housing - TV/laser lens in a deep hooded boss on the left, large dark FLIR window on a short drum on
    the right; a riveted seam band runs over the top, raised oval access fairings on both flanks, and the ball
    sits on a necked, tapered column with riveted bands, a round access cover, a connector stub and a bolted
    flange on the standpipe."""
    out = []
    c = MMS_C; r = MMS_R
    FACE = 0.62*r
    ball = _g.sphere("mms_ball", c, r, 48, 24)
    bm = bmesh.new(); bm.from_mesh(ball.data)
    for v in bm.verts:
        if v.co.y - c.y > FACE: v.co.y = c.y + FACE
    bm.to_mesh(ball.data); bm.free(); tidy(ball, 0.5, 0.004); lean(ball, 0.0016, 0.0010)          # the flat front becomes one face
    smooth(ball, 50); out.append(tag(ball, "mms"))
    fy = c.y + FACE
    # sensor housing: rounded-rectangle box standing proud of the flat face, chamfered front edge
    hc = Vector((0, 0, c.z - 0.01))
    hous = super_slab("mms_housing", hc, 0.215, 0.150, fy - 0.03, fy + 0.055, shrink=0.018, n=3.2)
    smooth(hous, 40); out.append(tag(hous, "mms"))
    hf = fy + 0.055                                                   # housing front plane
    out.append(tag(super_slab("mms_housing_lip", hc, 0.222, 0.157, fy - 0.006, fy + 0.004, n=3.2), "mms"))
    # TV / laser: hooded boss, lens set deep inside it
    tv = Vector((c.x + MMS_TV.x, 0, c.z + MMS_TV.z))
    out.append(tag(cylinder("mms_tv_boss", (tv.x, hf - 0.01, tv.z), (tv.x, hf + 0.03, tv.z), 0.068, 0.064, seg=20), "mms"))
    out.append(tag(ring_tube("mms_tv_hood", (tv.x, hf + 0.03, tv.z), (tv.x, hf + 0.066, tv.z), 0.064, 0.050), "mms"))
    out.append(tag(cylinder("mms_win_tv", (tv.x, hf + 0.028, tv.z), (tv.x, hf + 0.034, tv.z), 0.051, seg=20),
                   "mms", "mmsglass"))
    # FLIR: short drum with a large dark germanium window and a thin retaining ring
    fl = Vector((0.098, 0, c.z - 0.005))
    out.append(tag(cylinder("mms_flir_drum", (fl.x, hf - 0.01, fl.z), (fl.x, hf + 0.040, fl.z), 0.098, 0.094, seg=24), "mms"))
    out.append(tag(ring_tube("mms_flir_ring", (fl.x, hf + 0.040, fl.z), (fl.x, hf + 0.047, fl.z), 0.094, 0.082), "mms"))
    out.append(tag(cylinder("mms_win_flir", (fl.x, hf + 0.038, fl.z), (fl.x, hf + 0.044, fl.z), 0.083, seg=24),
                   "mms", "mmsglass"))
    # small boresight window and data placard on the housing face
    out.append(tag(cylinder("mms_win_bs", (-0.02, hf - 0.005, c.z - 0.105), (-0.02, hf + 0.006, c.z - 0.105), 0.018, seg=16),
                   "mms", "mmsglass"))
    out.append(tag(box("mms_placard", (0.10, hf + 0.002, c.z - 0.115), (0.07, 0.006, 0.03)), "mms"))
    # riveted seam band over the top: tilted great circle splitting the front cap from the rear shell
    nrm = Vector((0, math.cos(math.radians(22)), math.sin(math.radians(22))))
    out.append(tag(ring_tube("mms_seam", c - nrm*0.011, c + nrm*0.011, r + 0.007, r - 0.02, seg=48), "mms"))
    # raised oval access fairings on both flanks, with a fastener row each side
    for side in (1, -1):
        ear = sphere("mms_ear_%d" % side, c + Vector((side*(r - 0.03), -0.115, 0.0)), 1.0, 16, 10, (0.048, 0.078, 0.165))
        smooth(ear, 50); out.append(tag(ear, "mms"))
        # (its fasteners, the screws and bands of the column and the flange bolts are painted: kpaint.py)
    # rear cover plate (aft access panel) and lifting eye on top
    rc = c + Vector((0, -r + 0.004, 0.02))
    out.append(tag(ring_tube("mms_rear_cover", rc + Vector((0, 0.03, 0)), rc - Vector((0, 0.005, 0)), 0.125, 0.115, seg=24), "mms"))
    out.append(tag(ring_tube("mms_lift_eye", c + Vector((-0.008, -0.05, r + 0.012)), c + Vector((0.008, -0.05, r + 0.012)),
                             0.022, 0.012, seg=16), "mms"))
    out.append(tag(box("mms_lift_base", c + Vector((0, -0.05, r - 0.004)), (0.03, 0.05, 0.02)), "mms"))
    # The sight moves: names starting "mms_az" turn left/right on the column, the ball and all on it also tilts (+-30 deg)
    # about its centre. The neck's top edge stays 0.21 from that centre, inside the flat front (0.217) at any tilt.
    bot = c.z - r
    neck = cylinder("mms_az_neck", (0, 0, c.z - 0.161), (0, 0, bot + 0.035), 0.135, 0.130, seg=24); smooth(neck, 50); out.append(tag(neck, "mms"))
    neck = cylinder("mms_az_taper", (0, 0, bot + 0.035), (0, 0, bot - 0.012), 0.130, 0.104, seg=24); smooth(neck, 50); out.append(tag(neck, "mms"))
    out.append(tag(cylinder("mms_az_ring", (0, 0, bot - 0.010), (0, 0, bot - 0.028), 0.116, seg=24), "mms"))      # azimuth bearing, turns on the column top
    # column: tapered riveted tube, wider at the base
    ztop = bot - 0.02; zb = 3.30
    col = cylinder("mms_column", (0, 0, ztop), (0, 0, zb), 0.098, 0.108, seg=24); smooth(col, 50)
    out.append(tag(col, "mms"))
    # round access cover (aft-left) and connector stub with a cap (forward-right), per the close-ups
    a = math.radians(225); dvec = Vector((math.cos(a), math.sin(a), 0))
    zc = ztop + (zb - ztop)*0.45
    p = Vector((0, 0, zc)) + dvec*0.100
    out.append(tag(cylinder("mms_col_cover", p - dvec*0.005, p + dvec*0.014, 0.048, 0.045, seg=16), "mms"))
    a = math.radians(30); dvec = Vector((math.cos(a), math.sin(a), 0)); zs = ztop - 0.07
    p0 = Vector((0, 0, zs)) + dvec*0.08; p1 = Vector((0, 0, zs)) + dvec*0.19
    out.append(tag(cylinder("mms_stub", p0, p1, 0.034, 0.032, seg=12), "mms"))
    out.append(tag(cylinder("mms_stub_cap", p1, p1 + dvec*0.022, 0.040, 0.038, seg=12), "mms"))
    out.append(tag(cylinder("mms_stub_nut", p0 + dvec*0.02, p0 + dvec*0.035, 0.041, seg=6), "mms"))
    # base: flare, bolted flange on the standpipe
    flare = cylinder("mms_flare", (0, 0, zb + 0.005), (0, 0, 3.235), 0.108, 0.150, seg=24); smooth(flare, 50)
    out.append(tag(flare, "mms"))
    out.append(tag(cylinder("mms_flange", (0, 0, 3.235), (0, 0, 3.20), 0.175, seg=24), "mms"))
    return out

# ---------------------------------------------------------------- tail
def build_tail():
    out = []
    bf = build_boom(BOOM_Z, -4.6, "boom_F"); smooth(bf, 50); out.append(tag(bf, "tail_F"))
    br = build_boom(-4.6, BOOM_END, "boom_R"); smooth(br, 50); out.append(tag(br, "tail_R"))
    # remove the internal cap of the front boom section
    for ob in (bf,):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        caps = [f for f in bm.faces if len(f.verts) > 4]
        bmesh.ops.delete(bm, geom=caps, context='FACES')
        bm.to_mesh(ob.data); bm.free()
    dc = build_driveshaft_cover(BOOM_Z + 0.05, -4.6, "dshaft_F"); smooth(dc, 50); out.append(tag(dc, "tail_F"))
    dc2 = build_driveshaft_cover(-4.6, -6.345, "dshaft_R"); smooth(dc2, 50); out.append(tag(dc2, "tail_R"))
    # horizontal stabiliser (inverted camber), both halves through the boom
    H = HSTAB
    for side in (1, -1):
        st = wing("hstab_%d" % side, (0.0, H['z_le'], H['h']), (side*H['half_span'], H['z_le'], H['h']),
                  H['chord'], H['chord'], 0.138, (side, 0, 0), (0, -1, 0), (0, 0, 1), n=14, camber=-0.035,
                  round_tip=False)   # rectangular planform, square tips (underside photo)
        smooth(st, 40); out.append(tag(st, "tail_F"))
    # --- stabiliser tips: plain cut-off wing section closed by a flat rib, with a teardrop position light (blunt end
    #     forward, pointed end aft) in a thin metal collar and two drain holes ahead of it (01-325 tip close-up)
        xt = side*H['half_span']; z0, ch = H['z_le'], H['chord']
        rib = wing("hstab_tip_%d" % side, (xt - side*0.004, z0, H['h']), (xt + side*0.006, z0, H['h']),
                   ch, ch, 0.138, (side, 0, 0), (0, -1, 0), (0, 0, 1), n=14, camber=-0.035)
        out.append(tag(rib, "tail_F"))
        def tear(name, grow, depth):
            """Half teardrop standing on the tip rib: rings along the chord, each a half-ellipse outboard."""
            rings = []; L = 0.165 + 2*grow; y0 = z0 - 0.302*ch + grow
            for s_ in (0.0, 0.03, 0.10, 0.23, 0.45, 0.70, 0.90, 1.0):
                r = max(0.02, math.sqrt(max(0.0, 1 - ((0.26 - s_)/0.26)**2)) if s_ < 0.26 else (1 - ((s_ - 0.26)/0.74)**1.7)*0.98 + 0.02)
                y = y0 - L*s_; hc = H['h'] - 0.020 + 0.004*s_; hh = (0.029 + grow)*r; dd = depth*r**0.8
                rings.append([Vector((xt + side*(0.004 + max(0.0, dd*math.sin(math.pi*k/7))), y, hc + hh*math.cos(math.pi*k/7))) for k in range(8)] +
                             [Vector((xt - side*0.002, y, hc - hh)), Vector((xt - side*0.002, y, hc + hh))])
            ob = ring_solid(name, rings); smooth(ob, 60); return ob
        out.append(regn(tag(tear("hstab_light_collar_%d" % side, 0.006, 0.010), "tail_F"), 8))
        out.append(tag(tear("navlight_%s" % ("R" if side > 0 else "L"), 0.0, 0.038), "tail_F", "light_green" if side > 0 else "light_red"))
    # --- vertical fin: one swept-back chevron bolted to the RIGHT side of the boom, tail rotor on the left (Corpus Christi
    #     rear close-up; Aoki-1 and Guishan 624 from the right)
    FX = FIN_X; fp = fin_points(); rings = []
    for (le, te, th) in ((fp['up_le'], fp['up_te'], 0.105), (fp['mid_le'], fp['mid_te'], 0.130), (fp['dn_le'], fp['dn_te'], 0.115)):
        L_, T_ = Vector((FX, le[0], le[1])), Vector((FX, te[0], te[1])); c = (T_ - L_).length
        rings.append([L_ + (T_ - L_)*(u/c) + Vector((v, 0, 0)) for (u, v) in airfoil_pts(c, th, 10)])
    fin = ring_solid("fin", rings); smooth(fin, 40); out.append(tag(fin, "tail_R"))
    hb = BOOM_HC(-6.45); wb = BOOM_W(-6.45)
    out.append(regn(tag(box("fin_mount", ((wb + FX)/2 - 0.02, -6.44, hb), (FX - wb + 0.06, 0.36, 0.13), bevel=0.012), "tail_R"), 5))
    # guard loop and small antenna post on the fin tip
    a, b = Vector((FX, fp['up_le'][0] - 0.012, fp['up_le'][1] - 0.01)), Vector((FX, fp['up_te'][0] + 0.015, fp['up_te'][1] - 0.01))
    up_ = Vector((0, -0.30, 1.0)).normalized()*0.155; loop = [a, a + up_*0.86, a + up_ + (b - a)*0.08, b + up_ - (b - a)*0.08, b + up_*0.86, b]
    lp = tube_path("fin_loop", loop, 0.0075, seg=6); smooth(lp, 62); out.append(tag(lp, "tail_R"))
    m_ = a.lerp(b, 0.50); out.append(tag(cylinder("fin_loop_post", m_, m_ + up_, 0.006, seg=6), "tail_R"))
    out.append(tag(box("fin_tip_post", m_ + Vector((0, -0.028, 0.045)), (0.022, 0.030, 0.085), bevel=0.005), "tail_R"))
    # tail guard rod on a bracket under the fin
    lt = Vector((FX, fp['dn_le'][0], fp['dn_le'][1]))
    sk = tube_path("tail_skid", [lt + Vector((0, -0.03, 0.02)), lt + Vector((0, -0.09, -0.045)), lt + Vector((0, -0.60, -0.19)), lt + Vector((0, -1.06, -0.315)),
                                 lt + Vector((0, -1.16, -0.33)), lt + Vector((0, -1.20, -0.31))], 0.017, seg=8); smooth(sk, 60)
    out.append(tag(sk, "tail_R")); out.append(tag(box("tail_skid_mount", lt + Vector((0, -0.05, 0.0)), (0.050, 0.10, 0.07), bevel=0.01), "tail_R"))
    # --- tail cone: long tapered fairing whose underside sweeps up, clear tail light in a metal ring, white dome on top
    y0, y1 = BOOM_END + 0.02, -7.19; h0, h1 = BOOM_HC(BOOM_END), 1.822; rings = []
    for k in range(6):
        s_ = k/5; e = s_**1.25; w = BOOM_W(BOOM_END)*(1 - e) + 0.043*e; a_ = BOOM_A(BOOM_END)*(1 - e) + 0.043*e; hc = h0 + (h1 - h0)*s_
        rings.append([Vector((w*math.sin(t), y0 + (y1 - y0)*s_, hc + a_*math.cos(t))) for t in [2*math.pi*i/20 for i in range(20)]])
    tc = ring_solid("tail_cone", rings); smooth(tc, 50); out.append(tag(tc, "tail_R"))
    E_ = Vector((0, y1, h1)); B = Vector((0, -1, 0))
    out.append(regn(tag(cylinder("tail_light_seal", E_ - B*0.004, E_ + B*0.008, 0.0465, 0.0445, seg=16), "tail_R"), 1))
    out.append(regn(tag(ring_tube("tail_light_ring", E_ + B*0.004, E_ + B*0.022, 0.042, 0.033, seg=16), "tail_R"), 8))
    tl = sphere("tail_poslight", E_ + B*0.018, 0.034, 12, 6, (1, 1.05, 1)); smooth(tl, 70); out.append(tag(tl, "tail_R", "light_white"))
    yb = -7.03; hb_ = h0 + (h1 - h0)*((yb - y0)/(y1 - y0)) + (BOOM_A(BOOM_END)*(1 - ((yb-y0)/(y1-y0))**1.25) + 0.043*((yb-y0)/(y1-y0))**1.25)
    out.append(tag(cylinder("tail_beacon_base", (0, yb, hb_ - 0.012), (0, yb, hb_ + 0.010), 0.036, 0.034, seg=14), "tail_R"))
    tb = _g.sphere("tail_beacon", (0, yb, hb_ + 0.010), 0.030, 12, 6, (1, 1, 1.05)); smooth(tb, 70); out.append(tag(tb, "tail_R", "light_white"))
    # --- tail rotor gearbox on the boom end: drum housing with a bolted flange and ribs, bell to the output shaft,
    #     oil filler column with a yellow cap, blue-ringed sight glass, finned input coupling (Corpus Christi close-up)
    G = Vector((0, TR_HUB.y, TR_HUB.z)); X_ = Vector((1, 0, 0))
    dr = cylinder("tgb_drum", G + X_*0.060, G - X_*0.055, 0.098, 0.112, seg=24); smooth(dr, 40); out.append(tag(dr, "tail_R"))
    out.append(tag(cylinder("tgb_flange", G - X_*0.036, G - X_*0.056, 0.127, seg=24), "tail_R"))
    be = cylinder("tgb_bell", G - X_*0.055, G - X_*0.100, 0.108, 0.050, seg=24); smooth(be, 40); out.append(tag(be, "tail_R"))
    out.append(tag(cylinder("tgb_nose", G - X_*0.098, G - X_*0.118, 0.040, 0.034, seg=14), "tail_R"))
    for k in range(10):
        t = 2*math.pi*(k + 0.5)/10; d = Vector((0, math.cos(t), math.sin(t)))
        if k % 2: out.append(tag(oriented_box("tgb_rib_%d" % k, G - X_*0.076 + d*0.074, X_, d, X_.cross(d), (0.030, 0.056, 0.010)), "tail_R"))
    top_ = BOOM_HC(TR_HUB.y) + BOOM_A(TR_HUB.y)
    out.append(tag(box("tgb_base", (0.01, TR_HUB.y - 0.01, top_ - 0.005), (0.165, 0.25, 0.065), bevel=0.012), "tail_R"))
    C = Vector((0.052, TR_HUB.y - 0.105, 0))
    out.append(tag(cylinder("tgb_column", C + Vector((0, 0, top_ - 0.03)), C + Vector((0, 0, 2.050)), 0.040, 0.037, seg=14), "tail_R"))
    out.append(regn(tag(cylinder("tgb_filler_cap", C + Vector((0, 0, 2.050)), C + Vector((0, 0, 2.085)), 0.036, seg=14), "tail_R"), 26))
    sg = C + Vector((-0.045, -0.018, 1.925)); out.append(tag(cylinder("tgb_sight_boss", sg + Vector((0, 0.05, 0)), sg, 0.036, seg=12), "tail_R"))
    out.append(regn(tag(cylinder("tgb_sight_nut", sg, sg - Vector((0, 0.014, 0)), 0.036, seg=6), "tail_R"), 27))
    out.append(regn(tag(cylinder("tgb_sight_glass", sg - Vector((0, 0.010, 0)), sg - Vector((0, 0.017, 0)), 0.021, seg=12), "tail_R"), 7))
    inp = cylinder("tgb_input", G + Vector((0, 0.06, -0.02)), G + Vector((0, 0.135, -0.025)), 0.078, 0.052, seg=18); smooth(inp, 40); out.append(tag(inp, "tail_R"))
    for k in range(4):
        out.append(regn(tag(cylinder("tgb_coupling_%d" % k, G + Vector((0, 0.140 + 0.018*k, -0.026)), G + Vector((0, 0.149 + 0.018*k, -0.026)), 0.052 - 0.003*k, seg=14), "tail_R"), 5))
    out.append(regn(tag(cylinder("tgb_input_shaft", G + Vector((0, 0.12, -0.026)), G + Vector((0, 0.24, -0.028)), 0.022, seg=10), "tail_R"), 1))
    # wiring loom from the tail cone up to the fin
    pts = [Vector((0.085, -6.70, 1.80)), Vector((0.125, -6.72, 1.70)), Vector((0.135, -6.66, 1.645)), Vector((0.140, -6.56, 1.665)), Vector((FX - 0.02, -6.50, 1.72))]
    for k in range(4): out.append(regn(tag(cylinder("tail_loom_%d" % k, pts[k], pts[k+1], 0.0065, seg=6), "tail_R"), 5))
    # under-boom antenna
    out.append(tag(box("boom_antenna", (0, -2.90, 1.40), (0.03, 0.10, 0.12), bevel=0.01), "tail_F"))
    return out

def fin_from_outline(name, rle, tle, tte, rte, thick_ratio):
    """Fin in the YZ plane given side-view corner points (z, h)."""
    ob = wing(name, (0, rle[0], rle[1]), (0, tle[0], tle[1]), 1.0, 1.0, thick_ratio, (0, 0, 1), (0, -1, 0), (1, 0, 0), n=12)
    # re-map: each ring was created with chord 1 along -Y from the LE; move to the real outline
    me = ob.data
    nring = len(me.vertices)//2
    for i, v in enumerate(me.vertices):
        root = i < nring
        le = Vector((0, rle[0], rle[1])) if root else Vector((0, tle[0], tle[1]))
        te = Vector((0, rte[0], rte[1])) if root else Vector((0, tte[0], tte[1]))
        u = -(v.co.y - le.y)            # 0..1 along chord
        chord = (te - le).length
        v.co = le + (te - le)*u + Vector((v.co.x*chord, 0, 0))
    return ob

def cover_top(y):
    """Top of the driveshaft cover at station y (see build_driveshaft_cover)."""
    return BOOM_HC(y) + BOOM_A(y) + 0.132

def strap_loop(name, c, u, a, b, wide, thick=0.0045, seg=20, n=2.25):
    """Closed flat-strap hoop standing in the plane of u and Z: half-width a, half-height b, flattened top and bottom."""
    w = Vector((0, 0, 1)).cross(u).normalized(); P = []; rings = []
    for k in range(seg):
        t = 2*math.pi*k/seg; P.append(c + u*(a*spow(math.cos(t), 2/n)) + Vector((0, 0, b*spow(math.sin(t), 2/n))))
    for k in range(seg):
        tan = (P[(k + 1) % seg] - P[k - 1]).normalized(); nn = tan.cross(w).normalized()
        rings.append([P[k] + nn*(sx*thick/2) + w*(sy*wide/2) for (sx, sy) in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    ob = ring_solid(name, rings, close=False); smooth(ob, 40); return ob

def saddle(name, y, tiers):
    """Stepped mount sitting over the cover: tiers = (height above cover, half width, half length fore, half length aft)."""
    h = cover_top(y); rings = []
    for (dh, hw, lf, la) in tiers:
        rings.append([Vector((sx*hw, y + (lf if sy > 0 else -la), h + dh)) for (sx, sy) in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    return ring_solid(name, rings)

def cable(name, pts, r, part):
    """Flexible cable: smooth curve through the points (Catmull-Rom), swept as one six-sided tube."""
    q = [pts[0]*2 - pts[1]] + pts + [pts[-1]*2 - pts[-2]]; fine = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i-1], q[i], q[i+1], q[i+2]
        for t in (0.0, 0.34, 0.67): fine.append((b*2 + (c - a)*t + (a*2 - b*5 + c*4 - d)*t*t + (b*3 - a - c*3 + d)*t*t*t)*0.5)
    ob = tube_path(name, fine + [pts[-1]], r, seg=6); smooth(ob, 64); return [regn(tag(ob, part), 5)]

def build_boom_antennas():
    """Antennas along the top of the tail boom (Kandahar 30959; shapes checked on 01-325, 537 and the OH-58F): the crossed-
    loop "egg-beater" SATCOM antenna ahead of the stabiliser, a stepped housing, and a capped box further aft, with cables."""
    out = []; Z = Vector((0, 0, 1)); X = Vector((1, 0, 0)); Yv = Vector((0, 1, 0))
    # --- egg-beater: two flat strap loops at right angles on a post
    y = -3.25; h = cover_top(y); P = "tail_F"
    out.append(tag(saddle("eb_saddle", y, ((-0.075, 0.098, 0.125, 0.125), (0.004, 0.092, 0.118, 0.118), (0.052, 0.058, 0.090, 0.090))), P))
    out.append(tag(box("eb_plate", (0, y, h + 0.062), (0.105, 0.165, 0.026), bevel=0.004), P))
    z0 = h + 0.074; zb = z0 + 0.150; b = 0.105; c = Vector((0, y, zb + b))
    po = cylinder("eb_post", (0, y, z0 - 0.004), (0, y, zb + 0.006), 0.0245, 0.0235, seg=12); smooth(po, 50); out.append(tag(po, P))
    out.append(tag(cylinder("eb_post_foot", (0, y, z0), (0, y, z0 + 0.012), 0.036, 0.032, seg=12), P))
    out.append(tag(strap_loop("eb_loop_fore", c, Yv, 0.145, b, 0.046), P)); out.append(tag(strap_loop("eb_loop_side", c, X, 0.145, b - 0.005, 0.046), P))
    out.append(tag(cylinder("eb_mast", (0, y, zb), (0, y, zb + 2*b), 0.0125, seg=8), P))
    for (nm, za, zc, r_) in (("eb_hub_low", zb - 0.004, zb + 0.014, 0.032), ("eb_hub_top", zb + 2*b - 0.012, zb + 2*b + 0.009, 0.029)):
        out.append(tag(cylinder(nm, (0, y, za), (0, y, zc), r_, seg=12), P))
    # --- stepped housing: broad saddle with a tapered block on top
    y = -3.92; h = cover_top(y)
    out.append(tag(saddle("sh_saddle", y, ((-0.085, 0.102, 0.190, 0.185), (0.010, 0.096, 0.182, 0.178), (0.058, 0.078, 0.176, 0.172))), P))
    out.append(tag(saddle("sh_block", y + 0.012, ((0.052, 0.062, 0.088, 0.088), (0.186, 0.050, 0.070, 0.070), (0.196, 0.043, 0.062, 0.062))), P))
    # --- capped box aft
    y = -4.86; h = cover_top(y); R = "tail_R"
    out.append(tag(saddle("cb_base", y, ((-0.055, 0.094, 0.085, 0.085), (0.006, 0.088, 0.080, 0.080))), R))
    out.append(tag(box("cb_body", (0, y, h + 0.062), (0.112, 0.135, 0.122), bevel=0.008), R))
    out.append(tag(box("cb_cap", (0, y, h + 0.128), (0.122, 0.145, 0.014), bevel=0.004), R))
    # --- cables down the left side of the cover and along its foot
    side = lambda y_, dh, dx=0.0: Vector((-(0.100 + dx), y_, BOOM_HC(y_) + BOOM_A(y_) + dh))
    T = cover_top
    out += cable("cab_eb", [Vector((-0.050, -3.33, T(-3.33) + 0.060)), Vector((-0.095, -3.365, T(-3.36) + 0.035)), side(-3.35, 0.070, 0.010), side(-3.24, 0.030, 0.010),
                            side(-3.05, 0.004, 0.006), side(-2.80, -0.004, 0.004), side(-2.60, 0.002, 0.004)], 0.0075, P)
    out += cable("cab_eb2", [side(-3.35, 0.070, 0.010), side(-3.43, 0.055, 0.016), side(-3.46, 0.022, 0.014), side(-3.43, 0.000, 0.006)], 0.006, P)
    out += cable("cab_sh", [Vector((-0.088, -4.08, T(-4.08) + 0.020)), side(-4.13, 0.095, 0.014), side(-4.17, 0.050, 0.018), side(-4.24, 0.012, 0.012), side(-4.42, 0.004, 0.006), side(-4.585, 0.006, 0.004)], 0.0075, P)
    out += cable("cab_sh2", [side(-4.13, 0.095, 0.014), side(-4.20, 0.070, 0.024), side(-4.25, 0.030, 0.020), side(-4.24, 0.012, 0.012)], 0.006, P)
    out += cable("cab_cb", [side(-4.612, 0.006, 0.004), side(-4.76, 0.010, 0.010), side(-4.90, 0.045, 0.014), side(-4.94, 0.095, 0.012), Vector((-0.054, -4.90, T(-4.90) + 0.075))], 0.0075, R)
    for y_ in (-2.92, -4.34): out.append(regn(tag(box("cab_clamp_%.2f" % y_, side(y_, 0.0, -0.002), (0.022, 0.018, 0.024)), P), 8))
    return out

def build_tail_rotor_hub():
    """Static seal housing where the output shaft leaves the gearbox (the rotating hub and blades are a template)."""
    G = Vector((-0.118, TR_HUB.y, TR_HUB.z)); X_ = Vector((1, 0, 0))
    a = cylinder("tr_hub", G + X_*0.012, G - X_*0.012, 0.032, 0.027, seg=24)
    return [regn(tag(a, "tailrotor"), 1)]

def build_tr_blades(blur=False):
    """Two-blade tail rotor in the rotator's local frame: origin at the hub, disc in the K XZ plane
    (spin axis K +Y = outboard, which becomes the rotator's local Z in Unity)."""
    out = []
    if not blur:
        # from the Corpus Christi inspection close-up: long tapered output shaft with a bare collar, black forged yoke,
        # blades on clevis roots, weighted arms on every root, and the pitch crosshead outboard with bare-metal links
        Y = Vector((0, 1, 0)); pitch = math.radians(8)
        def add(ob, reg=30, sm=0):
            if sm: smooth(ob, sm)
            paint_faces(ob, [(reg, lambda c, n: True)]); out.append(ob); return ob
        L = abs(TR_HUB.x) - 0.115
        add(cylinder("trb_shaft_in", (0, -L, 0), (0, -0.040, 0), 0.0235, 0.0205, seg=20), 0, 50)          # painted output shaft
        add(cylinder("trb_collar", (0, -0.062, 0), (0, -0.030, 0), 0.034, 0.034, seg=24), 8, 40)
        add(cylinder("trb_collar_lip", (0, -0.070, 0), (0, -0.062, 0), 0.029, 0.037, seg=24), 0, 40)
        add(cylinder("trb_shaft_out", (0, 0.02, 0), (0, 0.165, 0), 0.0225, seg=18), 30, 50)
        add(cylinder("trb_bearing", (0, 0.048, 0), (0, 0.078, 0), 0.036, 0.034, seg=24), 8, 40)
        add(cylinder("trb_bearing_seal", (0, 0.078, 0), (0, 0.090, 0), 0.031, seg=24), 30)
        add(box("trb_yoke", (0, 0, 0), (0.088, 0.066, 0.150), bevel=0.016, segs=2)); apply_mods(out[-1]); paint_faces(out[-1], [(30, lambda c, n: True)])
        for k in range(2):
            a = math.pi*k + math.pi/2; d = Vector((math.cos(a), 0, math.sin(a))); c0 = Vector((-math.sin(a), 0, math.cos(a)))
            c = (c0*math.cos(pitch) + Y*math.sin(pitch)).normalized(); t = d.cross(c).normalized()
            if t.dot(Y) < 0: t = -t
            # blade: constant chord, square tip; thickened clevis root with bolts through it
            add(wing("trb_%d" % k, d*0.150 - c*0.050, d*TR_R - c*0.050, 0.145, 0.145, 0.115, d, c, t, n=9), 30, 40)
            add(wing("trb_root_%d" % k, d*0.098 - c*0.046, d*0.265 - c*0.046, 0.112, 0.100, 0.235, d, c, t, n=8), 30, 40)
            add(cylinder("trb_grip_%d" % k, d*0.03, d*0.14, 0.036, 0.030, seg=20), 30, 50)
            for (r_, q) in ((0.128, 0.012), (0.158, 0.012), (0.205, 0.022)):
                add(cylinder("trb_rootbolt_%d_%.3f" % (k, r_), d*r_ + c*(q - 0.012) - t*0.021, d*r_ + c*(q - 0.012) + t*0.021, 0.0085, seg=6), 1)
            # weighted arm reaching inboard from the root, weights stacked on its end
            p0 = d*0.128 + c0*0.030 - Y*0.010; p1 = d*0.145 + c0*0.048 - Y*0.092
            add(cylinder("trb_wt_arm_%d" % k, p0, p1, 0.011, 0.0085, seg=8)); w = (d*0.96 + c0*0.28).normalized()
            for j, (r_, o) in enumerate(((0.021, -0.020), (0.017, -0.006), (0.021, 0.008))): add(cylinder("trb_wt_%d_%d" % (k, j), p1 + w*o, p1 + w*(o + 0.012), r_, seg=20))
            add(cylinder("trb_wt_nut_%d" % k, p1 + w*0.020, p1 + w*0.030, 0.008, seg=6), 8)
            add(cylinder("trb_yokewash_%d" % k, d*0.045 - c0*0.040 + Y*0.020, d*0.045 - c0*0.060 + Y*0.020, 0.021, seg=20), 8)
            # pitch horn, bare-metal link and its rod ends, out to the crosshead
            horn = d*0.118 + c0*0.074 + Y*0.022; xh = c0*0.078 + Y*0.138
            add(oriented_box("trb_horn_%d" % k, d*0.118 + c0*0.048 + Y*0.014, c0, d, Y, (0.064, 0.034, 0.020)))
            ax = (xh - horn).normalized(); sd = ax.cross(d).normalized(); add(oriented_box("trb_link_%d" % k, (horn + xh)/2, ax, sd, ax.cross(sd).normalized(), ((xh - horn).length, 0.016, 0.006)), 8)
            for q in (horn, xh):
                add(cylinder("trb_rodend_%d_%.3f" % (k, q.y), q - d*0.011, q + d*0.011, 0.0135, seg=16), 8); add(cylinder("trb_rodbolt_%d_%.3f" % (k, q.y), q - d*0.018, q + d*0.018, 0.006, seg=6), 1)
            add(oriented_box("trb_xarm_%d" % k, c0*0.045 + Y*0.140, c0, d, Y, (0.076, 0.030, 0.026)))
            add(cylinder("trb_xpin_%d" % k, c0*0.030 + Y*0.150, c0*0.030 + Y*0.176, 0.0075, seg=8), 8)
        add(box("trb_crosshead", (0, 0.142, 0), (0.062, 0.040, 0.062), bevel=0.010, segs=2)); apply_mods(out[-1]); paint_faces(out[-1], [(30, lambda c, n: True)])
        add(cylinder("trb_nut", (0, 0.162, 0), (0, 0.182, 0), 0.020, 0.016, seg=6), 1)
        return out
    bm = bmesh.new(); seg = 48
    inner = []; outer = []
    for k in range(seg):
        a = 2*math.pi*k/seg
        inner.append(bm.verts.new((0.08*math.cos(a), 0, 0.08*math.sin(a))))
        outer.append(bm.verts.new((TR_R*math.cos(a), 0, TR_R*math.sin(a))))
    # same UV convention as the main-rotor blur sectors (u = angle across one blade's half-disc, v = r / tip),
    # so both share the Kiowa_RotorBlur texture
    uv = bm.loops.layers.uv.new("UVMap")
    half = seg // 2
    for k in range(seg):
        j = (k+1) % seg
        f = bm.faces.new((inner[k], inner[j], outer[j], outer[k]))
        uk = (k % half) / half; uj = uk + 1.0 / half
        for l, uu in zip(f.loops, (uk, uj, uj, uk)):
            l[uv].uv = (uu, l.vert.co.length / TR_R)
    ob = new_obj("tr_blur", bm)
    ob["keep_uv"] = 1
    return [ob]

# ---------------------------------------------------------------- skids
def skid_shell(name, side, ys, a0, a1, ri, ro, n=10):
    """Plate wrapped on the skid tube along ys, from angle a0 to a1 (degrees, 0 = top, + = outboard)."""
    rings = []
    for y in ys:
        cy, cz, t = skid_frame(y); up = Vector((0, -math.sin(t), math.cos(t))); c = Vector((SKID_X*side, cy, cz)); X = Vector((side, 0, 0))
        q = lambda r, i: c + (up*math.cos(math.radians(a0 + (a1 - a0)*i/n)) + X*math.sin(math.radians(a0 + (a1 - a0)*i/n)))*r
        rings.append([q(ro, i) for i in range(n + 1)] + [q(ri, i) for i in range(n, -1, -1)])
    return ring_solid(name, rings)

SKID_BANDS = (1.905, 1.59, 1.216, 0.873, 0.282, -0.47)
def skid_bolts():
    """Bolt heads of the skid gear as (point, outward normal): painted, not modelled."""
    out = []
    for side in (1, -1):
        for y in CT_Y:
            zt = belly(0, y) - CT_R + 0.006; R_, d_ = cross_half(1, zt); d = Vector((d_.x*side, 0, d_.z)); foot = Vector((SKID_X*side, y, SKID_H)); s_ = Vector((0, 1, 0)); u_ = d.cross(s_).normalized()
            for a in (-58, 58):
                n = Vector((side*math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); out += [(Vector((SKID_X*side, y - 0.170 + 0.056*k, SKID_H)) + n*(SKID_R + 0.006), n) for k in range(5)]
            for r in (0.105, 0.145):
                for a in (35, 145, 215, 325): n = s_*math.cos(math.radians(a)) + u_*math.sin(math.radians(a)); out.append((foot - d*r + n*0.042, n))
            for k in (1, -1): out.append((Vector((0.40*side, y + 0.058*k, belly(0.40*side, y) - 0.021)), Vector((0, 0, -1))))
    return out

def build_skids():
    """Black skid gear: bowed cross tubes in bolted sockets, 10 cm skid tubes with a scarfed toe, clamp bands, lugs and a wear shoe."""
    out = []; T = lambda ob, a=None: out.append(tag(smooth(ob, a) or ob if a else ob, "skids"))
    for side in (1, -1):
        X = SKID_X*side; seg = 14; rings = []
        for y, k in ((SKID_HEEL, 0.72), (SKID_HEEL + 0.008, 0.90), (SKID_HEEL + 0.022, 1.0), (0.6, 1.0), (SKID_BEND, 1.0)) + tuple((SKID_BEND + SKID_BR*SKID_TOE*i/4, 1.0) for i in range(1, 5)) + ((SKID_BEND + 0.50, 1.0),):
            cy, cz, t = skid_frame(y); up = Vector((0, -math.sin(t), math.cos(t)))
            rings.append([Vector((X, cy, cz)) + (Vector((1, 0, 0))*math.cos(2*math.pi*i/seg) + up*math.sin(2*math.pi*i/seg))*SKID_R*k for i in range(seg)])
        tube = ring_solid("skid_%d" % side, rings)
        # toe: the upswept end is sliced off level, leaving the long oval plate that faces up
        bm = bmesh.new(); bm.from_mesh(tube.data)
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 2.0, 0.142), plane_no=(0, 0.10, 0.995), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[q for q in bm.edges if q.is_boundary], sides=0); bm.to_mesh(tube.data); bm.free(); fix_normals(tube); T(tube, 33)
        # wear shoe along the underside
        T(skid_shell("skid_shoe_%d" % side, side, [-0.50, 0.6, SKID_BEND, SKID_BEND + 0.06, SKID_BEND + 0.12], 130, 230, SKID_R - 0.004, SKID_R + 0.004, 4), 50)
        # clamp bands with their bolt ears
        for y in SKID_BANDS:
            # (the band itself is painted: kpaint.py)
            cy, cz, t = skid_frame(y); u = Vector((0, -math.sin(t), math.cos(t))); w = Vector((side, 0, 0)); d = (u*0.80 + w*0.60)
            T(oriented_box("skid_ear_%d_%.2f" % (side, y), Vector((X, cy, cz)) + d*(SKID_R + 0.010) + Vector((0, -0.006, 0)), d.cross(Vector((0, 1, 0))).normalized(), Vector((0, 0.92, 0)) - d*0.38, d, (0.012, 0.034, 0.020)))
        # tie-down lugs, and the ring behind the toe
        for y in (0.39, 0.04):
            c = Vector((X, y, SKID_H + SKID_R + 0.022))
            T(ring_tube("skid_lug_%d_%.2f" % (side, y), c - Vector((0.007, 0, 0)), c + Vector((0.007, 0, 0)), 0.019, 0.009, seg=12), 50)
            T(box("skid_lugfoot_%d_%.2f" % (side, y), c - Vector((0, 0, 0.018)), (0.024, 0.050, 0.012)))
        T(tube_path("skid_ring_%d" % side, [Vector((X, 1.71 + 0.034*math.cos(math.pi*i/6), SKID_H + SKID_R - 0.006 + 0.044*math.sin(math.pi*i/6))) for i in range(7)], 0.006, seg=5), 75)
        for y in CT_Y:
            # bolted saddle plate, running aft from under the socket
            T(skid_shell("skid_saddle_%d_%.2f" % (side, y), side, [y - 0.19, y + 0.075], -72, 72, SKID_R - 0.003, SKID_R + 0.006, 6), 50)
            # (bolts of the saddle plates, sockets and belly clamps are painted: skid_bolts)
    for y in CT_Y:
        zt = belly(0, y) - CT_R + 0.006
        R_, d_ = cross_half(1, zt); L_, _ = cross_half(-1, zt); at = lambda P: [Vector((v.x, y, v.z)) for v in P]
        T(tube_path("crosstube_%.2f" % y, list(reversed(at(R_))) + at(L_), CT_R, seg=12), 60)
        for side in (1, -1):
            d = Vector((d_.x*side, 0, d_.z)); foot = Vector((SKID_X*side, y, SKID_H)); s_ = Vector((0, 1, 0)); u_ = d.cross(s_).normalized()
            nm = "%d_%.2f" % (side, y)
            T(cylinder("skid_flare_" + nm, foot - d*0.035, foot - d*0.085, 0.054, 0.043, seg=12), 50)
            T(cylinder("skid_socket_" + nm, foot - d*0.080, foot - d*0.185, 0.043, 0.041, seg=12), 50)
            T(cylinder("skid_collar_" + nm, foot - d*0.170, foot - d*0.192, 0.046, 0.045, seg=12), 50)
            # clamp holding the tube up against the belly
            c = Vector((0.40*side, y, zt))
            T(ring_tube("saddle_strap_" + nm, c - Vector((0.028, 0, 0)), c + Vector((0.028, 0, 0)), CT_R + 0.010, CT_R - 0.002, seg=16), 50)
            T(seat_on_belly(box("saddle_" + nm, Vector((c.x, y, belly(c.x, y) - 0.008)), (0.085, 0.150, 0.026)), 0.004))
    return out

# ---------------------------------------------------------------- wire strike protection
def build_wsps():
    out = []
    # --- upper wire cutter: forward-raked blade on the cabin roof above the windscreen, serrated cutting edge
    base = Vector((0, 1.80, 1.89)); top = Vector((0, 2.33, 2.36))       # root on the roof, tip forward and up
    span = (top - base).normalized(); perp = Vector((0, span.z, -span.y))   # perp = out of the cutting edge (fwd-down)
    chord = Vector((0, -1, 0.04)).normalized()                               # chord runs aft along the roof: broad triangular root
    blade = wing("wsps_up_blade", base, top, 0.24, 0.05, 0.10, span, chord, (1, 0, 0), n=6)
    out.append(tag(blade, "cockpit"))
    # cutter jaw at the tip and teeth along the leading (lower-forward) edge
    out.append(tag(box("wsps_up_jaw", top + chord*0.02 + span*0.01, (0.03, 0.08, 0.05), bevel=0.008), "cockpit"))
    for k in range(5):
        p = base.lerp(top, 0.25 + 0.14*k)
        t = wing("wsps_tooth_%d" % k, p - span*0.02, p + span*0.02 + perp*0.035, 0.035, 0.004, 0.35,
                 perp, span, (1, 0, 0), n=3)
        out.append(regn(tag(t, "cockpit"), 1))
    # mounting saddle on the roof
    out.append(tag(box("wsps_up_base", (0, 1.69, 1.885), (0.08, 0.30, 0.05), bevel=0.015, segs=3), "cockpit"))
    # cutter support struts, running back and out to the roof (head-on views)
    for side in (1, -1):
        out.append(tag(cylinder("wsps_strut_%d" % side, (0, 1.93, 2.02), (0.20*side, 1.50, 1.88), 0.011, seg=8), "cockpit"))
    # --- two antenna poles standing on the roof just aft of the windscreen and
    #     reaching above the engine deck (Hukou front view, Hongchailin side view)
    for side in (1, -1):
        b0 = Vector((0.16*side, 1.56, 1.86)); b1 = Vector((0.16*side, 1.50, 2.80))
        pl = cylinder("roof_pole_%d" % side, b0, b1, 0.024, 0.018, seg=14); smooth(pl, 50)
        out.append(tag(pl, "cockpit"))
        out.append(tag(cylinder("roof_pole_tip_%d" % side, b1, b1 + Vector((0, -0.30, 0.0)), 0.006, 0.004, seg=8), "cockpit"))
        out.append(tag(box("roof_pole_base_%d" % side, b0 + Vector((0, 0, 0.02)), (0.07, 0.10, 0.04), bevel=0.012, segs=3), "cockpit"))
        out.append(tag(cylinder("roof_pole_collar_%d" % side, b0 + Vector((0, 0, 0.04)), b0 + Vector((0, 0, 0.09)), 0.032, 0.026, seg=14), "cockpit"))
    # --- lower cutter under the chin
    # broad tapered blade raking forward and down from right behind the landing light (Kandahar 30959)
    lo = seat_on_belly(wing("wsps_low", (0, 2.90, 0.56), (0, 3.13, 0.20), 0.30, 0.09, 0.07, Vector((0, 0.56, -0.83)), (0, -1, 0), (1, 0, 0), n=4))
    out.append(tag(lo, "cockpit"))
    out.append(regn(tag(cylinder("wsps_low_edge", (0, 2.912, belly(0, 2.912) - 0.004), (0, 3.135, 0.20), 0.010, seg=6), "cockpit"), 8))
    # mounting shoe that follows the belly, and the two braces running up and out from the back of the blade
    rows = []
    for y in (2.55, 2.66, 2.78, 2.93):
        rows.append([Vector((x, y, belly(x, y) + o)) for x, o in ((-0.045, 0.004), (0.045, 0.004), (0.032, -0.022), (-0.032, -0.022))])
    out.append(tag(ring_solid("wsps_low_base", rows), "cockpit"))
    for side in (1, -1):
        a = Vector((0.125*side, 2.60, belly(0.125, 2.60))); b = Vector((0.004*side, 2.885, 0.375))
        out.append(tag(cylinder("wsps_low_brace_%d" % side, a + Vector((0, 0, 0.002)), b, 0.010, seg=8), "cockpit"))
        out.append(tag(seat_on_belly(box("wsps_low_foot_%d" % side, a + Vector((0, 0, -0.004)), (0.045, 0.06, 0.016)), 0.003), "cockpit"))
    return out

# ---------------------------------------------------------------- weapon pylons (universal weapons pylon)
PYLON_HP = {1: Vector((1.16, 0.36, 0.93)), -1: Vector((-1.16, 0.36, 0.93))}
def prism(name, pts, O, U, V, W, t):
    """Flat plate: outline pts in the (U, V) plane through O, thickness t centred along W."""
    bm = bmesh.new(); lo = [bm.verts.new(O + U*p + V*q - W*(t/2)) for p, q in pts]; hi = [bm.verts.new(O + U*p + V*q + W*(t/2)) for p, q in pts]; n = len(pts)
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i], lo[(i+1) % n], hi[(i+1) % n], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return new_obj(name, bm)

def pod_normal(p, e=1e-3):
    F = lambda dx, dy, dz: pod_f(p.x + dx, p.y + dy, p.z + dz)
    return Vector((F(e, 0, 0) - F(-e, 0, 0), F(0, e, 0) - F(0, -e, 0), F(0, 0, e) - F(0, 0, -e))).normalized()

def on_pod(side, y, h): return Vector((pod_side_x(y, h)*side, y, h))

VENT_OPEN = math.radians(38)                         # how far the window vents stand open
DOOR_PIN_OUT = 0.020                                 # the pins stand proud of the skin so the door edge, which bulges 14 mm between them, swings clear of the pillar
def door_hinge(side, i):
    """Point of hinge i (0 lower, 1 upper) of a crew door on its pin axis."""
    h = kparts.DOOR_HINGE_H[i]; p = on_pod(side, kparts.door_front_y(h), h); return p + Vector((DOOR_PIN_OUT*side, 0, 0))

def build_door_parts():
    """Crew door fittings after TM 55-1520-228-23-1 fig. 2-3 / 2-4 and the CroAF OH-58D close-up: two outside hinges on the slanted front edge,
    lever handle at the rear edge with its latch roller and striker, rubber seal round the opening, two snap vents in the window."""
    out = []
    for sd in (1, -1):
        s = "R" if sd > 0 else "L"; D = "door_" + s; lo, up = door_hinge(sd, 0), door_hinge(sd, 1); A = (up - lo).normalized()
        N = Vector((sd, 0, 0)); N = (N - A*N.dot(A)).normalized(); F = A.cross(N); F = F if F.y > 0 else -F
        for i, P in enumerate((lo, up)):
            q = "%s_%d" % (s, i)
            out.append(tag(prism("door_hinge_plate_" + q, [(-.076, -.022), (-.016, -.022), (-.016, .022), (-.050, .022), (-.076, .010)], P - N*.0185, F, A, N, .007), D))          # door half, riveted on
            out.append(tag(prism("door_hinge_arm_" + q, [(-.070, -.021), (-.016, -.021), (-.007, -.006), (.006, -.006), (.006, .006), (-.010, .007), (-.070, -.013)], P, F, N, A, .012), D))
            out.append(regn(tag(_g.cylinder("door_hinge_pin_" + q, P - A*.017, P + A*.017, .0042, seg=6), D), 8)); out.append(regn(tag(_g.cylinder("door_hinge_nut_" + q, P + A*.0135, P + A*.0205, .0075, seg=6), D), 8))
            out.append(regn(tag(tube_path("door_hinge_spring_" + q, [P - F*.066 - N*.013 + A*.016, P + N*.009 + A*.0155, P + N*.009 - A*.0155, P - F*.066 - N*.013 - A*.016], .0018, seg=4), D), 8))   # hold-open catch spring
            out.append(tag(prism("door_hinge_foot_" + q, [(.012, -.018), (.044, -.018), (.044, .018), (.012, .018)], P - N*.0185, F, A, N, .007), "cockpit"))                 # pillar half: foot and fork
            for k in (-1, 1): out.append(tag(prism("door_hinge_lug_%s_%d" % (q, k), [(.040, -.020), (.040, -.014), (.004, .008), (-.006, .008), (-.007, -.004), (.012, -.020)], P + A*(k*.0092), F, N, A, .005), "cockpit"))
        # outside lever: pivot under the rear corner of the window, tip at the door's rear edge
        p = on_pod(sd, 1.385, 1.086); n = pod_normal(p); B = Vector((0, -1, 0)); B = (B - n*B.dot(n)).normalized(); Z = Vector((0, 0, 1))
        out.append(tag(cylinder("door_lever_base_" + s, p - n*.003, p + n*.006, .021, .018, seg=14), D))
        hub = sphere("door_lever_hub_" + s, p + n*.024, .0150, seg=10, rings=6); out.append(tag(hub, D)); end = sphere("door_lever_end_" + s, p + n*.017 + B*.118 - Z*.016, .0110, seg=8, rings=5); out.append(tag(end, D))
        lev = tube_path("door_lever_" + s, [p, p + n*.024, p + n*.031 + B*.018, p + n*.027 + B*.065 - Z*.006, p + n*.017 + B*.118 - Z*.016], .0085, seg=8); lev["sm"] = 70; out.append(tag(lev, D))
        # latch roller in the rear edge, striker plate in the frame facing it
        a_, b_ = kparts.FRONT_DOOR_Q[2], kparts.FRONT_DOOR_Q[3]; E = Vector((0, a_[0] - b_[0], a_[1] - b_[1])).normalized(); ye = b_[0] + (a_[0] - b_[0])*(1.086 - b_[1])/(a_[1] - b_[1])
        r = on_pod(sd, ye, 1.086); nr = pod_normal(r); O = r - nr*.015; W = E.cross(nr).normalized(); W = W if W.y < 0 else -W                                                       # W: out of the door's rear edge
        out.append(regn(tag(prism("door_latch_" + s, [(-.012, -.006), (.012, -.006), (.012, .006), (-.012, .006)], O + W*.004, E, nr, W, .016), D), 8)); out.append(regn(tag(_g.cylinder("door_latch_roller_" + s, O + W*.014 - E*.008, O + W*.014 + E*.008, .0065, seg=8), D), 8))
        out.append(regn(tag(prism("door_striker_" + s, [(-.034, -.0125), (.034, -.0125), (.034, .0125), (-.034, .0125)], O - W*.0012, E, nr, W, .002), "cockpit"), 8)); out.append(regn(tag(prism("door_striker_hole_" + s, [(-.015, -.008), (.015, -.008), (.015, .008), (-.015, .008)], O - W*.0019, E, nr, W, .002), "cockpit"), 7))
        # black rubber seal: a band on the edge of the opening
        poly = kparts.FRONT_DOOR; pts = []; cy, ch = sum(p_[0] for p_ in poly)/len(poly), sum(p_[1] for p_ in poly)/len(poly)
        for i in range(len(poly)):
            u, v = Vector(poly[i]), Vector(poly[(i+1) % len(poly)]); k = max(1, int((v - u).length/.075 + .5)); pts += [(u + (v - u)*(j/k), (v - u).normalized()) for j in range(k)]
        bm = bmesh.new(); ring = []
        for u, d in pts:
            m = Vector((-d.y, d.x)); m = m if m.dot(Vector((cy, ch)) - u) > 0 else -m; w = u + m*.0016; c = on_pod(sd, w.x, w.y); nn = pod_normal(c); ring.append((bm.verts.new(c - nn*.004), bm.verts.new(c - nn*.0285), Vector((0, m.x, m.y))))
        for i in range(len(ring)):
            a0, a1, m = ring[i]; b0, b1, _ = ring[(i+1) % len(ring)]; f = bm.faces.new((a0, b0, b1, a1)); f.normal_update()
            if f.normal.dot(m) < 0: f.normal_flip()
        out.append(regn(tag(new_obj("door_seal_" + s, bm), "cockpit"), 5))
        # snap vents in the window (CroAF close-up): clear plastic discs with a thick rim and a brace bar, popped open: turned about their upright
        # diameter, rear half outside, so they scoop air. Nested closed rings: every layer of clear plastic adds a little, as the real edge does
        def ring(nm, c, U, V_, W, r0, r1, t, K=14):
            bm = bmesh.new(); q = [[bm.verts.new(c + (U*math.cos(2*math.pi*k/K) + V_*math.sin(2*math.pi*k/K))*r + W*w) for r, w in ((r1, -t/2), (r1, t/2), (r0, t/2), (r0, -t/2))] for k in range(K)]
            for k in range(K):
                for j in range(4): bm.faces.new((q[k][j], q[(k+1) % K][j], q[(k+1) % K][(j+1) % 4], q[k][(j+1) % 4]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = tag(new_obj(nm, bm), D, "vent"); o["sm"] = 60; out.append(o)
        for i, (y, h) in enumerate(kparts.VENTS):
            c = on_pod(sd, y, h); n = pod_normal(c); c = c - n*.006; U = (B - n*B.dot(n)).normalized(); V_ = n.cross(U).normalized(); q = "%s_%d" % (s, i)
            ring("door_vent_flange_" + q, c, U, V_, n, .0465, .0525, .0050)                                                      # fixed collar on the edge of the hole
            ca, sa = math.cos(VENT_OPEN), math.sin(VENT_OPEN); U2, W2 = U*ca + n*sa, n*ca - U*sa                                 # U points aft: the rear half goes outside
            disc = prism("door_vent_disc_" + q, [(.0440*math.cos(2*math.pi*k/14), .0440*math.sin(2*math.pi*k/14)) for k in range(14)], c, U2, V_, W2, .0016); out.append(tag(disc, D, "vent"))
            ring("door_vent_rim_" + q, c, U2, V_, W2, .0405, .0460, .0060)
            t = .55 if i == 0 else -.65; e, g = U2*math.cos(t) + V_*math.sin(t), V_*math.cos(t) - U2*math.sin(t)
            for j, (w, d) in enumerate(((.0030, .0050), (.0018, .0034))): out.append(tag(prism("door_vent_bar_%s_%d" % (q, j), [(-.0405, -w), (.0405, -w), (.0405, w), (-.0405, w)], c - W2*.0030, e, g, W2, d), D, "vent"))      # brace across the inside face
    return out

def pod_side_x(y, h):
    """x of the pod's side skin at station y (forward) and height h."""
    lo, hi = 0.0, 1.5
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(m, y, h) <= 0: lo = m
        else: hi = m
    return 0.5*(lo + hi)

def build_pylons():
    """OH-58D universal weapons pylon, per close-ups of M260 / Hellfire / M296 installations: a plain round
    tube stub leaves the cabin side low behind the cockpit door, carries a bare-metal ejector rack with sway
    braces and suspension hooks at its outer end, and black umbilical hoses run from the fuselage to the rack.
    The store hangs directly under the rack (hardpoint = rack bottom)."""
    out = []
    for side in (1, -1):
        s = "R" if side > 0 else "L"; P = "pylon_" + s
        hp = PYLON_HP[side]
        ty, th = 0.40, 0.975                                    # tube station / height
        rack_c = Vector((hp.x, 0.38, hp.z + 0.085))            # rack: 0.13 wide, 0.56 long, 0.15 tall
        rx0 = hp.x - side*0.065                                  # rack inboard face
        # tube stub: leaves the cabin side low and climbs outboard to the rack (Hukou front view), painted black
        R0 = Vector((side*pod_side_x(ty, 0.80), ty, 0.80)); E = Vector((rx0, ty, rack_c.z - 0.005))
        d = (E - R0).normalized()
        tb = cylinder("pylon_tube_" + s, R0 - d*0.10, E, 0.055, seg=24); smooth(tb, 50)
        out.append(regn(tag(tb, P), 5))
        out.append(tag(cylinder("pylon_collar_" + s, R0 - d*0.04, R0 + d*0.05, 0.11, 0.074, seg=28), P))
        for dx in (0.12, 0.26):
            q = R0 + d*dx
            out.append(regn(tag(cylinder("pylon_band_%s%.2f" % (s, dx), q - d*0.012, q + d*0.012, 0.061, seg=24), P), 1))
        out.append(regn(tag(cylinder("pylon_endring_" + s, E - d*0.035, E, 0.07, 0.076, seg=24), P), 1))
        # ejector rack body (bare metal) with a chamfered nose/tail, top spine and access plates
        rk = box("pylon_rack_" + s, rack_c, (0.13, 0.56, 0.15), bevel=0.02, segs=2)
        out.append(regn(tag(rk, P), 8))
        out.append(regn(tag(box("pylon_rack_spine_" + s, rack_c + Vector((0, -0.02, 0.085)), (0.09, 0.44, 0.03), bevel=0.008), P), 8))
        for dy in (-0.16, 0.12):
            out.append(regn(tag(box("pylon_rack_plate_%s%.2f" % (s, dy), rack_c + Vector((side*0.067, dy, 0.0)),
                                    (0.006, 0.14, 0.09), bevel=0.003), P), 8))
        # electrical connector on the outboard face
        out.append(regn(tag(cylinder("pylon_conn_" + s, rack_c + Vector((side*0.065, 0.24, -0.02)),
                                     rack_c + Vector((side*0.10, 0.24, -0.02)), 0.022, seg=12), P), 5))
        # suspension hooks (14-inch spacing) and four sway-brace arms with pads under the rack
        hb = hp.z
        for dy in (-0.178, 0.178):
            out.append(regn(tag(box("pylon_hook_%s%.2f" % (s, dy), (hp.x, hp.y + dy, hb + 0.005), (0.03, 0.03, 0.03)), P), 8))
        for dy in (-0.22, 0.24):
            for dx in (-0.045, 0.045):
                a0 = Vector((hp.x + dx, hp.y + dy, hb + 0.02)); a1 = Vector((hp.x + dx*1.6, hp.y + dy, hb + 0.004))
                out.append(regn(tag(cylinder("pylon_sway_%s%.2f%.3f" % (s, dy, dx), a0, a1, 0.011, seg=8), P), 8))
                out.append(regn(tag(box("pylon_swaypad_%s%.2f%.3f" % (s, dy, dx), a1 - Vector((0, 0, 0.008)), (0.035, 0.04, 0.012)), P), 5))
        # black umbilical hoses from the cabin side to the rack top, sagging slightly
        for k, (y0, y1, rr) in enumerate(((0.56, 0.52, 0.018), (0.24, 0.26, 0.014))):
            p0 = Vector((side*(pod_side_x(y0, 0.92) - 0.01), y0, 0.92)); p1 = Vector((side*(abs(rx0) + 0.02), y1, rack_c.z + 0.06))
            path = [p0.lerp(p1, t) + Vector((0, 0, -0.05*math.sin(math.pi*t))) for t in [i/6 for i in range(7)]]
            ho = tube_path("pylon_hose_%s%d" % (s, k), path, rr, seg=8); smooth(ho, 60); out.append(regn(tag(ho, P), 5))
    return out

# ---------------------------------------------------------------- nose surface helpers
def pod_f(x, z, h):
    """Implicit pod surface (<0 inside), same superellipse as kshape.pod_ring."""
    top, bot, hc, w = POD_TOP(z), POD_BOT(z), POD_HC(z), max(POD_W(z), 1e-4)
    if h >= hc: a, n = max(top - hc, 1e-4), POD_NUP(z)
    else: a, n = max(hc - bot, 1e-4), POD_NDN(z)
    return (abs(x)/w)**n + (abs(h - hc)/a)**n - 1.0

def belly(x, y):
    """Height of the pod's lower surface at (x, y)."""
    lo, hi = POD_BOT(y) - 0.05, POD_HC(y)
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(x, y, m) > 0: lo = m
        else: hi = m
    return 0.5*(lo + hi)

def seat_on_belly(ob, embed=0.006):
    """Trim a hung-on part to the belly: any vertex deeper than embed inside the skin is pulled down to it."""
    for v in ob.data.vertices:
        p = v.co + ob.location; h = belly(p.x, p.y) + embed      # boxes keep their position in ob.location
        if p.z > h: v.co.z = h - ob.location.z
    return ob

def to_skin(p, d):
    """From a point outside the pod, travel along d and return where it meets the skin."""
    lo, hi = 0.0, 0.30
    for _ in range(40):
        m = 0.5*(lo + hi); q = p + d*m
        if pod_f(q.x, q.y, q.z) > 0: lo = m
        else: hi = m
    return p + d*(0.5*(lo + hi))

def build_landing_light():
    """Short lamp drum on the centre strip ahead of the lower cutter; its back is trimmed to the skin (Kandahar, Hongchailin)."""
    out = []; ld = Vector((0, 0.66, -0.75)).normalized(); u = Vector((1, 0, 0)); w = ld.cross(u).normalized()
    c = Vector((0, 3.135, belly(0, 3.135))) + ld*0.066; seg = 18
    circ = lambda r, o=0.0: [c + ld*o + (u*math.cos(2*math.pi*i/seg) + w*math.sin(2*math.pi*i/seg))*r for i in range(seg)]
    foot = lambda r, o: [to_skin(q, -ld) + ld*o for q in circ(r)]
    can = ring_solid("landing_light_can", [foot(0.080, -0.003), circ(0.080, -0.004), circ(0.084, 0.0)]); smooth(can, 40)
    out.append(tag(can, "cockpit"))
    out.append(regn(tag(ring_tube("landing_light_ring", c - ld*0.002, c + ld*0.014, 0.087, 0.072, seg=seg), "cockpit"), 1))
    out.append(tag(cylinder("landing_light", c - ld*0.001, c + ld*0.006, 0.074, seg=seg), "cockpit", "light_white"))
    return out

def pod_front_point(x, h, z_in=2.3):
    """Point on the forward-facing nose surface at (x, h), and its outward normal."""
    lo, hi = z_in, NOSE_Z
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(x, m, h) <= 0: lo = m
        else: hi = m
    z = 0.5*(lo + hi); e = 1e-3
    g = Vector(((pod_f(x + e, z, h) - pod_f(x - e, z, h)), (pod_f(x, z + e, h) - pod_f(x, z - e, h)),
                (pod_f(x, z, h + e) - pod_f(x, z, h - e))))
    return Vector((x, z, h)), g.normalized()

def oriented_box(name, c, ax, ay, az, size):
    """Box centred at c with local axes ax/ay/az (unit Vectors) and full sizes along them."""
    bm = bmesh.new()
    vs = {}
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                vs[(i, j, k)] = bm.verts.new(c + ax*(i*size[0]/2) + ay*(j*size[1]/2) + az*(k*size[2]/2))
    for f in (((-1,-1,-1),(-1,1,-1),(1,1,-1),(1,-1,-1)), ((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)),
              ((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)), ((-1,1,-1),(-1,1,1),(1,1,1),(1,1,-1)),
              ((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)), ((1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1))):
        bm.faces.new([vs[q] for q in f])
    ob = new_obj(name, bm); fix_normals(ob)
    return ob

def nose_path(a, b, off, n=8):
    """Points on the nose surface from a=(x,h) to b=(x,h), lifted `off` along the local normal."""
    pts = []
    for i in range(n + 1):
        t = i/n
        p, nn = pod_front_point(a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t)
        pts.append(p + nn*off)
    return pts

def nose_plate(name, x0, x1, h0, h1, off=0.003, thick=0.005):
    """Thin raised access panel conforming to the nose surface."""
    bm = bmesh.new(); grid = []
    for i in range(5):
        row = []
        for j in range(5):
            p, n = pod_front_point(x0 + (x1 - x0)*i/4, h0 + (h1 - h0)*j/4)
            row.append(bm.verts.new(p + n*off))
        grid.append(row)
    for i in range(4):
        for j in range(4):
            bm.faces.new((grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]))
    ob = new_obj(name, bm); fix_normals(ob)
    so = ob.modifiers.new("s", 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0; apply_mods(ob)
    return ob

# ---------------------------------------------------------------- small exterior details on the pod
def build_pod_details():
    out = []
    # nose, matched to the Kandahar 30959 close-up: slatted grille either side of the battery panel, a blanked round
    # port outboard of it, a small teardrop light, then a large round sensor in a deep hooded ring on a bulged
    # fairing near the windscreen corner; riveted strap over the chin windows; pitot low on the right
    for side in (1, -1):
        # (the cooling grille, the blanked round port, the riveted window frames and the ground-power cover are painted: kpaint.py)
        q = Vector((side*pod_side_x(2.93, 1.02), 2.93, 1.02)); d = Vector((side*0.75, 0.55, 0.37)).normalized()
        dm = _g.sphere("nose_dome_%d" % side, q + d*0.008, 0.020, 10, 5); smooth(dm, 70); out.append(tag(dm, "cockpit", "light_white"))
        # large side sensor
        c = Vector((side*pod_side_x(2.74, 1.02), 2.74, 1.02)); d = Vector((side*0.72, 0.66, 0.21)).normalized()
        s_ = d.cross(Vector((0, 0, 1))).normalized(); u_ = d.cross(s_).normalized()
        rim = lambda r, o: [c + d*o + (s_*math.cos(2*math.pi*i/16) + u_*math.sin(2*math.pi*i/16))*r for i in range(16)]
        # the cone's buried end stops just under the skin, and never passes the front face where the nose bulges forward
        back = []
        for i, q in enumerate(rim(0.105, 0.12)):
            o = min(max((to_skin(q, -d) - c).dot(d) - 0.005, -0.075), 0.008)
            back.append(rim(0.105 - 0.027*max(0.0, (o + 0.040)/0.060), o)[i])
        f = ring_solid("nose_sensor_fairing_%d" % side, [back, rim(0.078, 0.020)]); smooth(f, 50)
        out.append(tag(f, "cockpit"))
        out.append(tag(ring_tube("nose_sensor_ring_%d" % side, c + d*0.015, c + d*0.050, 0.074, 0.056, seg=16), "cockpit"))
        out.append(regn(tag(ring_tube("nose_sensor_bezel_%d" % side, c + d*0.018, c + d*0.060, 0.057, 0.040, seg=16), "cockpit"), 1))
        out.append(regn(tag(cylinder("nose_sensor_back_%d" % side, c + d*0.010, c + d*0.032, 0.042, seg=12), "cockpit"), 25))
        out.append(regn(tag(cylinder("nose_sensor_eye_%d" % side, c + d*0.030, c + d*0.036, 0.017, seg=8), "cockpit"), 7))
    p, n = pod_front_point(0.085, 0.868)
    out.append(tag(box("nose_pitot_base", p + n*0.01, (0.04, 0.04, 0.03), bevel=0.006), "cockpit"))
    out.append(regn(tag(cylinder("nose_pitot", p + n*0.02, p + n*0.02 + Vector((0, 0.17, 0)), 0.011, 0.008, seg=10), "cockpit"), 1))
    # landing light on the centre strip, and the round ground-power cover above it
    out += build_landing_light()
    # top anti-collision beacon on the engine deck aft of the mast (red dome on a short base)
    hd = DECK_H(-0.98)
    out.append(tag(cylinder("anticol_top_base", (0.0, -0.98, hd - 0.01), (0.0, -0.98, hd + 0.035), 0.055, 0.05, seg=14), "engine"))
    out.append(tag(sphere("anticol_top", (0.0, -0.98, hd + 0.035), 0.045, 12, 6, (1, 1, 1.2)), "engine", "light_red"))
    # belly anti-collision strobe
    out.append(tag(sphere("anticol_belly", (0, -0.6, 0.53), 0.04, 12, 6, (1, 1.4, 0.8)), "fuselage", "light_red"))
    # antennas
    out.append(tag(fin_blade("ant_belly0", (0, 2.24, belly(0, 2.24) + 0.012), -0.125, 0.170, 0.030, 0.045), "cockpit"))
    out.append(tag(fin_blade("ant_belly1", (0, 0.4, POD_BOT(0.4) + 0.025), -0.16, 0.10, 0.012, 0.04), "fuselage"))
    out.append(tag(fin_blade("ant_belly2", (0, -1.1, POD_BOT(-1.1) + 0.03), -0.14, 0.09, 0.012, 0.04), "fuselage"))
    out += build_door_parts()
    # short peg antennas on the centre strip, just behind the landing light
    for side in (1, -1):
        p = Vector((0.095*side, 3.02, belly(0.095, 3.02))); n = Vector((side*0.12, 0.30, -1)).normalized()
        d = (n + Vector((0, 0.25, -0.15))).normalized()
        out.append(tag(cylinder("nose_peg_base_%d" % side, p - n*0.006, p + n*0.008, 0.017, 0.015, seg=8), "cockpit"))
        out.append(regn(tag(cylinder("nose_peg_%d" % side, p, p + d*0.085, 0.009, 0.008, seg=6), "cockpit"), 5))
    # recessed formation-light box on each aft door, and the flared equipment box low on each rear quarter
    for side in (1, -1):
        xs = pod_side_x(0.48, 1.38)
        out.append(tag(box("door_lampbox_%d" % side, (side*(xs + 0.004), 0.48, 1.38), (0.035, 0.20, 0.32), bevel=0.010), "fuselage"))
        out.append(regn(tag(box("door_lamp_recess_%d" % side, (side*(xs + 0.022), 0.48, 1.375), (0.004, 0.085, 0.20)), "fuselage"), 7))
        out.append(tag(box("door_lamp_%d" % side, (side*(xs + 0.024), 0.48, 1.375), (0.010, 0.040, 0.13), bevel=0.004), "fuselage", "light_white"))
        x1 = pod_side_x(-1.68, 1.36) + 0.055; rings = []
        for (x, gy, gh) in ((0.12, 0.03, 0.03), (x1 - 0.05, 0.03, 0.03), (x1, 0.0, 0.0)):
            rings.append([Vector((side*x, y, h)) for (y, h) in ((-1.66 + gy, 1.16 - gh), (-1.66 + gy, 1.49 + gh), (-2.04 - gy, 1.49 + gh), (-2.04 - gy, 1.16 - gh))])
        out.append(tag(ring_solid("sponson_%d" % side, rings), "fuselage"))
        out.append(regn(tag(box("sponson_window_%d" % side, (side*(x1 + 0.001), -1.76, 1.33), (0.006, 0.055, 0.21)), "fuselage"), 7))
    # hooded louvred vent low on the left side ahead of the pylon
    xw = pod_side_x(0.85, 0.78)
    out.append(tag(box("side_vent_frame", (-xw - 0.004, 0.85, 0.78), (0.012, 0.20, 0.11), bevel=0.004), "cockpit"))
    out.append(regn(tag(box("side_vent_recess", (-xw - 0.010, 0.85, 0.78), (0.004, 0.17, 0.08)), "cockpit"), 6))
    for k in range(4):
        sl = box("side_vent_slat%d" % k, (-xw - 0.016, 0.85, 0.75 + 0.02*k), (0.022, 0.17, 0.004))
        sl.rotation_euler = (0, math.radians(-30), 0); apply_rot(sl)
        out.append(tag(sl, "cockpit"))
    out.append(tag(box("side_vent_hood", (-xw - 0.02, 0.85, 0.84), (0.04, 0.20, 0.008), bevel=0.003), "cockpit"))
    # fuel filler and step recesses (aft fuselage right side)
    out.append(tag(cylinder("fuel_cap", (pod_side_x(-0.55, 1.20) - 0.02, -0.55, 1.20), (pod_side_x(-0.55, 1.20) + 0.012, -0.55, 1.20), 0.045, seg=14), "fuselage"))
    return out
