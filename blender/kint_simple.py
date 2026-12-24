# Outside-view interior: a low-poly stand-in shown only when looking at the aircraft from outside (the game's
# Aircraft.exteriorRenderers), exactly as the vanilla Ibis does with cockpit_int_simple / door_*_int_simple. It keeps the big
# shapes you can read through the glass - dash hood, panel, pedestal, seats, bulkhead, frames - and no switches or small parts.
# Shapes from OH-58D photos: Korea 131010-A-SC579-005 (door off, side), Bell instrument-panel photo, ROCA 633, CroAF 332, Kandahar.
# Colours come from a small palette texture (one cell per region), so there is nothing to bake.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from kgeo import *
from kshape import *
from kext import tag, regn, ring_solid, apply_rot, pod_f, pod_normal, on_pod
from kint import FLOOR_H, SEAT_X, shell_inner

TRIM, HOOD, LINER, SEAT, METAL, SCREEN, STRAP, ACCENT = 40, 41, 42, 43, 44, 45, 46, 47
PALETTE = {TRIM: "121416", HOOD: "1d2022", LINER: "2b302c", SEAT: "101113", METAL: "303437", SCREEN: "0b211b", STRAP: "23261f", ACCENT: "a8923a"}
def pal_uv(rid): return ((rid - 40 + 0.5)/8, 0.5)

def S(ob, rid, part="cockpit"): return regn(tag(ob, part, "simple"), rid)

def fit(p, margin=0.055):
    """Pull a point towards the cabin axis until it clears the inside of the skin / glass (bisection along the ray)."""
    x, z, h = p; hc = POD_HC(z); r = math.hypot(x, h - hc)
    if r < 1e-4: return Vector(p)
    ux, uh = x/r, (h - hc)/r
    if pod_f(ux*(r + margin), z, hc + uh*(r + margin)) < 0: return Vector(p)
    lo, hi = 0.0, r
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(ux*(m + margin), z, hc + uh*(m + margin)) < 0: lo = m
        else: hi = m
    return Vector((ux*lo, z, hc + uh*lo))

def facet(ob):
    """Hard edges everywhere: every face keeps its own corners, so later smoothing cannot round it off."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.split_edges(bm, edges=bm.edges); bm.to_mesh(ob.data); bm.free(); return ob

HOOD_ST = [  # station z, lean, base half-width, base h, shoulder half-width, shoulder h, top half-width, top h
    (2.84, 0.00, 0.42, 1.140, 0.36, 1.195, 0.27, 1.235), (2.55, 0.10, 0.555, 1.065, 0.50, 1.270, 0.40, 1.385),
    (2.16, 0.30, 0.625, 0.985, 0.585, 1.300, 0.455, 1.500), (1.94, 0.33, 0.615, 0.985, 0.580, 1.300, 0.450, 1.495)]
def dash_hood():
    """Big faceted glareshield nearly as wide as the cabin: flat top with a raised centre tray, sloped shoulders, near-vertical
    flanks down to the sill; its aft edge leans with the windscreen pillar. Open underneath, the panel sits back under the lip."""
    out = []; rings = []; t = 0.022
    for (z, ln, wb, hb, ws, hs, wt, ht) in HOOD_ST:
        half = [(wb, hb), (ws, hs), (wt, ht)]; ih = [(wb - t, hb), (ws - t, hs - 0.008), (wt - 0.008, ht - t)]
        ring = half + [(-x, h) for x, h in reversed(half)] + [(-x, h) for x, h in ih] + list(reversed(ih))
        rings.append([fit((x, z + ln*(1.50 - h), h), 0.048 if k < 6 else 0.066) for k, (x, h) in enumerate(ring)])
    out.append(S(facet(ring_solid("sx_hood", rings)), HOOD))
    R = [[Vector(p) for p in r[:6]] for r in rings]                                   # outer outline: base, shoulder, top | top, shoulder, base
    def plate(name, a, b, c, d, u0, u1, v0, v1, lift, rid):
        """Thin raised plate on the facet a-b-c-d (u along a->b, v along a->d)."""
        q = lambda u, v: (a.lerp(b, u)).lerp(d.lerp(c, u), v); n = (b - a).cross(d - a).normalized(); m = (a + b + c + d)/4
        if n.dot(m - Vector((0, m.y, 1.0))) < 0: n = -n
        P = [q(u0, v0), q(u1, v0), q(u1, v1), q(u0, v1)]; return S(facet(ring_solid(name, [[p - n*0.012 for p in P], [p + n*lift for p in P]])), rid)
    for i, sd in ((0, 1), (5, -1)):
        s_ = i + 1 if sd > 0 else i - 1; tp = i + 2 if sd > 0 else i - 2
        out.append(plate("sx_hoodflank_%d" % sd, R[2][i], R[1][i], R[1][s_], R[2][s_], 0.10, 0.80, 0.18, 0.84, 0.014, TRIM))      # flank panel
        out.append(plate("sx_hoodlobe_%d" % sd, R[2][s_], R[1][s_], R[1][tp], R[2][tp], 0.08, 0.86, 0.14, 0.86, 0.014, TRIM))     # shoulder panel
    out.append(plate("sx_hoodtray", R[3][2], R[2][2].lerp(R[1][2], 0.55), R[2][3].lerp(R[1][3], 0.55), R[3][3], 0.04, 0.96, 0.33, 0.67, 0.042, HOOD))
    # sill deck closing the gap between the hood and the window frame, all the way round the front
    bm = bmesh.new(); rows = []
    for z in (2.88, 2.78, 2.60, 2.40, 2.20, 2.178, 2.158, 2.06):               # from 2.158 back it runs beside the crew door: kept clear of its swing
        a, b = next(((p, q) for p, q in zip(HOOD_ST[:-1], HOOD_ST[1:]) if q[0] <= z <= p[0]), (HOOD_ST[0], HOOD_ST[1])); u = min(1, max(0, (a[0] - z)/(a[0] - b[0])))
        h = 0.975 + 0.3*(z - 2.20) - (0.036 if z > 2.85 else 0.012); w = pod_side(z, h) - (0.050 if z > 2.85 else 0.030 if z > 2.17 else 0.054); wi = max(0.02, a[2] + (b[2] - a[2])*u - 0.05) if z < 2.87 else 0.02
        rows.append([[bm.verts.new((s_*x, z, h + dh)) for x in (wi, w)] for s_ in (1, -1) for dh in (0.0,)])
    for p, q in zip(rows[:-1], rows[1:]):
        for k in (0, 1): bm.faces.new((p[k][0], p[k][1], q[k][1], q[k][0]))
    bm.faces.new((rows[0][0][0], rows[0][0][1], rows[0][1][1], rows[0][1][0])) if False else None
    dk = new_obj("sx_sill", bm); fix_normals(dk); so = dk.modifiers.new("s", 'SOLIDIFY'); so.thickness = 0.014; so.offset = 0.0; apply_mods(dk); out.append(S(dk, TRIM))
    return out

def pod_side(z, h):
    lo, hi = 0.0, 1.5
    for _ in range(40):
        m = 0.5*(lo + hi)
        if pod_f(m, z, h) <= 0: lo = m
        else: hi = m
    return lo

def prism(name, poly, z0, z1, tilt=0.0, h0=1.2):
    """Outline (x, h) extruded from station z0 (aft face) to z1; tilt leans the top forward."""
    return ring_solid(name, [[Vector((x, z + tilt*(h - h0), h)) for (x, h) in poly] for z in (z0, z1)])

def build_simple():
    out = []
    # floor, up to the pedals
    bm = bmesh.new(); rows = []
    for z in (2.66, 2.30, 1.70, 0.98):
        w = shell_inner(z, FLOOR_H); rows.append([bm.verts.new((x, z, FLOOR_H)) for x in (-w, w)])
    for a, b in zip(rows[:-1], rows[1:]): bm.faces.new((a[0], b[0], b[1], a[1]))
    fl = new_obj("sx_floor", bm); fix_normals(fl)
    if fl.data.polygons[0].normal.z < 0: fl.data.flip_normals()
    so = fl.modifiers.new("s", 'SOLIDIFY'); so.thickness = 0.022; so.offset = -1.0; apply_mods(fl)          # a slab: its underside shows through the lower nose windows
    out.append(S(fl, TRIM)); out += dash_hood()
    # instrument panel: two display blocks either side of a central cluster, cut away below for the legs (Bell photo)
    half = [(0.105, 0.90), (0.130, 1.00), (0.235, 1.03), (0.455, 1.045), (0.560, 1.14), (0.560, 1.29), (0.440, 1.482)]
    pn = prism("sx_panel", half + [(-x, h) for x, h in reversed(half)], 2.03, 2.10, 0.22); out.append(S(pn, TRIM))
    tz = lambda h, d=0.0: 2.03 + 0.22*(h - 1.2) - d
    for sd in (1, -1):
        for (nm, w, hh, d, r) in (("bezel", 0.265, 0.265, 0.016, METAL), ("screen", 0.195, 0.180, 0.020, SCREEN)):
            c = (sd*0.315, 1.245)
            out.append(S(prism("sx_%s_%d" % (nm, sd), [(c[0] + a*w/2, c[1] + b*hh/2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 2.03 - d, 2.04, 0.22), r))
    for (nm, x, h, w, hh, r) in (("radio", 0, 1.335, 0.20, 0.115, METAL), ("gauges", 0, 1.185, 0.21, 0.085, METAL), ("sub", 0, 1.075, 0.19, 0.095, METAL)):
        out.append(S(prism("sx_" + nm, [(x + a*w/2, h + b*hh/2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 2.016, 2.04, 0.22), r))
    # centre pedestal: slanted keyboard face from the panel down, then a low console running back between the seats
    rows = [(2.10, 0.98), (1.99, 0.965), (1.86, 0.80), (1.40, 0.77), (1.27, 0.75)]
    out.append(S(ring_solid("sx_pedestal", [[Vector((x, z, h)) for (x, h) in ((-0.095, FLOOR_H - 0.01), (0.095, FLOOR_H - 0.01), (0.095, t), (-0.095, t))] for z, t in rows]), TRIM))
    for (z0, z1, h0, h1) in ((1.975, 1.875, 0.955, 0.830), (1.80, 1.50, 0.800, 0.785)):
        out.append(S(ring_solid("sx_ped_face_%.1f" % z0, [[Vector((x, z, h + d)) for (x, d) in ((-0.078, -0.02), (0.078, -0.02), (0.078, 0.012), (-0.078, 0.012))] for z, h in ((z0, h0), (z1, h1))]), METAL))
    # seats, sized around the game's pilot model: cushion top 0.85, back cushion face about 1.29 at the base
    for sd in (1, -1):
        x = sd*SEAT_X
        def sect(name, pts, w, rid, w2=None):
            """Side profile (y, h) extruded across the seat, narrower at the edges for a soft corner."""
            w2 = w - 0.030 if w2 is None else w2; cy = sum(p[0] for p in pts)/len(pts); ch = sum(p[1] for p in pts)/len(pts)
            sh = lambda k: [Vector((0, cy + (y - cy)*k, ch + (h - ch)*k)) for y, h in pts]
            ob = ring_solid(name, [[p + Vector((x + dx, 0, 0)) for p in sh(k)] for dx, k in ((-w/2, 0.93), (-w2/2, 1.0), (w2/2, 1.0), (w/2, 0.93))]); return S(ob, rid)
        out.append(sect("sx_seatbase_%d" % sd, [(1.24, FLOOR_H - 0.01), (1.63, FLOOR_H - 0.01), (1.67, 0.745), (1.20, 0.745)], 0.42, METAL, 0.42))
        out.append(sect("sx_seatpan_%d" % sd, [(1.17, 0.735), (1.68, 0.745), (1.70, 0.785), (1.17, 0.775)], 0.48, TRIM, 0.48))
        out.append(sect("sx_cushion_%d" % sd, [(1.22, 0.770), (1.66, 0.780), (1.715, 0.805), (1.715, 0.840), (1.67, 0.870), (1.50, 0.862), (1.30, 0.845), (1.22, 0.845)], 0.45, SEAT))
        out.append(sect("sx_back_%d" % sd, [(1.19, 0.820), (1.285, 0.830), (1.270, 1.00), (1.235, 1.22), (1.195, 1.43), (1.165, 1.470), (1.115, 1.465), (1.105, 1.30)], 0.45, SEAT))
        out.append(sect("sx_backshell_%d" % sd, [(1.165, 0.735), (1.215, 0.735), (1.130, 1.50), (1.075, 1.50)], 0.49, TRIM, 0.49))
        for k in (1, -1):                                         # lap and shoulder straps as flat strips
            out.append(S(ring_solid("sx_strap_%d_%d" % (sd, k), [[Vector((x + k*0.085 + dx, y + dy, h)) for dx, dy in ((-0.018, 0), (0.018, 0), (0.018, 0.007), (-0.018, 0.007))]
                                                                  for y, h in ((1.150, 1.478), (1.195, 1.445), (1.238, 1.22), (1.278, 0.98))]), STRAP))
        # pedals and their arms, seen through the chin windows
        for k in (1, -1):
            p = box("sx_pedal_%d_%d" % (sd, k), (x + 0.11*k, 2.40, 0.775), (0.085, 0.022, 0.15)); p.rotation_euler = (math.radians(20), 0, 0); apply_rot(p); out.append(S(p, METAL))
            out.append(S(box("sx_pedalarm_%d_%d" % (sd, k), (x + 0.11*k, 2.425, 0.675), (0.022, 0.022, 0.13)), TRIM))
        # cyclic stick (grip leaning back over the seat edge) and collective lever left of the seat
        pts = [Vector((x, 1.83, FLOOR_H - 0.005)), Vector((x, 1.86, 0.86)), Vector((x, 1.79, 1.00))]
        for q in range(2): out.append(S(cylinder("sx_cyc_%d_%d" % (sd, q), pts[q], pts[q+1], 0.014, seg=6), TRIM))
        out.append(S(cylinder("sx_cycgrip_%d" % sd, pts[2] - Vector((0, -0.004, 0.02)), pts[2] + Vector((0, -0.035, 0.125)), 0.021, 0.027, seg=6), SEAT))
        xc = x - 0.262; out.append(S(cylinder("sx_coll_%d" % sd, (xc, 1.24, 0.70), (xc, 1.66, 0.865), 0.015, seg=6), TRIM))
        out.append(S(cylinder("sx_collhead_%d" % sd, (xc, 1.655, 0.863), (xc, 1.755, 0.892), 0.029, seg=6), SEAT)); out.append(S(box("sx_collmount_%d" % sd, (xc, 1.235, 0.665), (0.05, 0.07, 0.10)), TRIM))
    # bulkhead behind the seats following the cabin section, rack between the seats, equipment boxes at head height
    pts = [fit((math.sin(a)*2, 0.985, POD_HC(0.985) + math.cos(a)*2), 0.050) for a in [2*math.pi*i/28 for i in range(28)]]
    pts = [Vector((p.x, p.y, max(p.z, FLOOR_H - 0.03))) for p in pts]
    out.append(S(ring_solid("sx_bulkhead", [pts, [p - Vector((0, 0.02, 0)) for p in pts]]), TRIM))
    out.append(S(box("sx_rack", (0, 1.075, 1.02), (0.20, 0.18, 0.84)), TRIM))
    for (h, hh, r) in ((1.33, 0.13, METAL), (1.15, 0.15, HOOD), (0.95, 0.13, METAL)): out.append(S(box("sx_rack_u%.2f" % h, (0, 1.168, h), (0.165, 0.02, hh)), r))
    for sd in (1, -1):
        out.append(S(box("sx_eqbox_%d" % sd, (sd*0.30, 1.03, 1.585), (0.30, 0.09, 0.17)), METAL)); out.append(S(box("sx_eqface_%d" % sd, (sd*0.265, 1.078, 1.59), (0.15, 0.012, 0.12)), TRIM))
        out.append(S(box("sx_eqside_%d" % sd, (sd*0.545, 1.03, 1.45), (0.10, 0.09, 0.26)), HOOD)); out.append(S(box("sx_eqtag_%d" % sd, (sd*0.395, 1.077, 1.61), (0.030, 0.008, 0.055)), ACCENT))
    # nose structure between the two chin windows (keeps you from seeing straight through), with an equipment box behind it
    def span(z, x, m):
        """Lowest and highest inside heights of the nose at station z and offset x."""
        hs = [h for h in [0.45 + 0.01*i for i in range(90)] if pod_f(x, z, h - m) < 0 and pod_f(x, z, h + m) < 0]
        return (min(hs), max(hs)) if hs else None
    rows = []
    for z in (3.30, 3.18, 3.02, 2.86, 2.70, 2.56):
        s_ = span(z, 0.115, 0.045)
        if s_ and s_[1] - s_[0] > 0.03: rows.append([Vector((x_, z, h)) for x_, h in ((-0.105, s_[0]), (0.105, s_[0]), (0.105, min(s_[1], 1.10)), (-0.105, min(s_[1], 1.10)))])
    out.append(S(facet(ring_solid("sx_noseweb", rows)), TRIM))
    s_ = span(2.62, 0.20, 0.05); out.append(S(box("sx_nosebox", (0, 2.60, 0.90), (0.42, 0.20, 0.24)), HOOD))
    # overhead panel on the roof centreline
    ht = POD_TOP(1.50) - 0.026
    out.append(S(ring_solid("sx_overhead", [[Vector((x_, z, h)) for x_, h in ((-0.125, ht), (0.125, ht), (0.105, ht - 0.055), (-0.105, ht - 0.055))] for z in (1.72, 1.22)]), TRIM))
    return out

def simple_shell(inner, part, ymin=None):
    """Low-poly copy of the cabin's inner skin (window frames, roof, side walls) for the outside view."""
    ob = inner.copy(); ob.data = inner.data.copy(); bpy.context.scene.collection.objects.link(ob); ob.name = inner.name + "_simple"
    a = ob.data.attributes.get("region")
    if a: ob.data.attributes.remove(a)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    if ymin is not None: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, ymin, 0), plane_no=(0, 1, 0))
    if ymin is not None: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < ymin], context='FACES')
    if not bm.faces: bm.free(); bpy.data.objects.remove(ob, do_unlink=True); return None
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(7), verts=bm.verts, edges=bm.edges, use_dissolve_boundaries=False)
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    return S(ob, LINER, part)

def door_handle(nm, sd):
    """Inside door handle (TM fig. 2-4): round plate, spindle and D-shaped grip. Returns plate, spindle, grip."""
    P = Vector((sd*shell_inner(1.62, 1.030, 0.030), 1.62, 1.030)); n = -pod_normal(on_pod(sd, 1.62, 1.030)); U = Vector((0, 1, 0)); U = (U - n*U.dot(n)).normalized(); V = n.cross(U); V = V if V.z > 0 else -V; Q = P + n*.028
    d = [(.050, 0), (.050, -.014), (.030, -.038), (0, -.046), (-.030, -.038), (-.050, -.014), (-.050, 0), (0, .003), (.050, 0)]
    return [cylinder(nm + "_plate", P - n*.004, P + n*.004, .042, seg=16), cylinder(nm + "_spindle", P, Q, .010, seg=8), tube_path(nm + "_grip", [Q + U*a + V*b for a, b in d], .0062, seg=6)]

def door_furniture(s):
    """Grab handle and latch bar on the inside of a cockpit door."""
    sd = 1 if s == "R" else -1; D = "door_" + s; out = [S(o, r, D) for o, r in zip(door_handle("sx_door_" + s, sd), (HOOD, METAL, METAL))]
    p = Vector((sd*0.684, 1.822, 1.487)); e = p + Vector((-sd*0.052, 0.058, 0.004))                        # yellow emergency release knob: on the pillar, not on the door
    out += [S(tube_path("sx_release_arm_" + s, [p, e], 0.0045, seg=4), HOOD), S(sphere("sx_release_" + s, e, 0.0145, seg=8, rings=5), ACCENT)]
    return out

def paint_palette(ob):
    """Point every face at its palette cell."""
    me = ob.data; uv = (me.uv_layers.active or me.uv_layers.new(name="UVMap")).data; a = me.attributes["region"].data
    for p in me.polygons:
        for li in p.loop_indices: uv[li].uv = pal_uv(int(round(a[p.index].value)))

def write_palette(path):
    im = bpy.data.images.new("interior_simple", 64, 8, alpha=False); px = []
    for y in range(8):
        for x in range(64):
            h = PALETTE[40 + x//8]; px += [int(h[i:i+2], 16)/255 for i in (0, 2, 4)] + [1.0]
    im.pixels.foreach_set(px); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
