# First-person cockpit (K-space). Same shapes as the outside-view stand-in (kint_simple): hood, panel outline, pedestal, seats,
# overhead. The panel contents are 2060s kit: eight live displays laid out like the vanilla Ibis (side-by-side crew), LCD
# strips, knobs and toggles in the gaps. Shape refs: DVIDS 536708 (left seat, in flight), AirCav "The Office", Bell panel photo.
# Live displays share one 1024x512 image, exactly as in the game: each screen shows a cut-out of tacScreen_UtilityHelo1.
# Printed faces (legends, LCDs, keyboards) carry a second UV layer "decal" into ref/tex/cockpit_decals.png (tools/make_cockpit_decals.js).
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from kgeo import *
from kshape import *
from kext import tag, regn, ring_solid, apply_rot, pod_f, cylinder, sphere, box
from kint import FLOOR_H, SEAT_X, shell_inner
import kint_simple as ks
from kint_simple import fit, pod_side

DIR = os.path.dirname(os.path.abspath(__file__))
# cockpit region ids (face attribute "region"); colours/roughness live in FP_LOOK, shared by preview and bake
TRIM, CUSH, STRAP, FACE, HOOD, LCD, KEY, KNOB, RED, YEL, SMG, SMV, SMR, OLIVE, STEEL, WIRE, DECAL, RUBR, FLOOR, WHITE = 10, 11, 12, 13, 31, 32, 33, 34, 35, 36, 37, 38, 39, 48, 49, 50, 51, 15, 52, 53
FP_LOOK = {TRIM: ("2c2f32", .62), CUSH: ("1a1b1c", .95), STRAP: ("2a2d26", .9), FACE: ("3a3e41", .55), HOOD: ("1c1e1f", .85), LCD: ("5f6b5e", .25),
           KEY: ("4a4e50", .6), KNOB: ("0f1011", .45), RED: ("8e1712", .45), YEL: ("c08a12", .5), SMG: ("2f7d35", .55), SMV: ("5b2f8a", .55), SMR: ("a11f1c", .55),
           OLIVE: ("6c7460", .6), STEEL: ("9a9c9c", .3), WIRE: ("0c0c0d", .5), DECAL: ("26292b", .5), RUBR: ("101011", .8), FLOOR: ("2b2e30", .75), WHITE: ("b9bab4", .6), 18: ("33373a", .7), 14: ("1b1d1f", .7), 16: ("0c0d0d", .3), 17: ("0c0d0d", .3)}
DEC = json.load(open(os.path.join(DIR, "..", "ref", "tex", "cockpit_decals.json"), encoding="utf-8-sig"))     # name -> [x0, y0, x1, y1] in 0..1, y down

def C(ob, rid, part="cockpit", sm=None):
    ob["region"] = rid; tag(ob, part, "cockpit")
    if sm: ob["sm"] = sm
    return ob

LEAN = 0.22
def PF(x, h, d=0.0):
    """Point on the instrument panel face, d metres proud of it (towards the crew)."""
    return Vector((x, 2.03 + LEAN*(h - 1.2) - d, h))
class Plane:
    """Local frame for flat faces other than the panel: o = centre, u = right, v = up (as read by the crew)."""
    def __init__(s, o, u, v): s.o = Vector(o); s.u = Vector(u).normalized(); v = Vector(v); s.v = (v - s.u*v.dot(s.u)).normalized(); s.n = s.u.cross(s.v)
    def __call__(s, x, h, d=0.0): return s.o + s.u*x + s.v*h + s.n*d
PANEL = PF

def quad(name, P, uvs=None, rid=DECAL, cell=None):
    """Single face (corners tl, tr, br, bl as read by the crew)."""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in (P[3], P[2], P[1], P[0])]); a = bm.loops.layers.uv.new("UVMap"); b = bm.loops.layers.uv.new("decal")
    for l, k in zip(f.loops, (3, 2, 1, 0)):
        if uvs: l[a].uv = uvs[k]
        if cell: x0, y0, x1, y1 = DEC[cell]; l[b].uv = ((x0, 1 - y0), (x1, 1 - y0), (x1, 1 - y1), (x0, 1 - y1))[k]
    return new_obj(name, bm)

def rect(F, x, h, w, hh, d): return [F(x - w/2, h + hh/2, d), F(x + w/2, h + hh/2, d), F(x + w/2, h - hh/2, d), F(x - w/2, h - hh/2, d)]
def plate(name, x, h, w, hh, d=0.004, rid=FACE, F=PF, c=0.004, cell=None):
    """Raised plate with a chamfered rim, optionally with a printed face."""
    out = [C(ring_solid(name, [rect(F, x, h, w, hh, -0.004), rect(F, x, h, w, hh, d - 0.0015), rect(F, x, h, w - 0.004, hh - 0.004, d)]), rid, sm=20)]
    if cell: out.append(C(quad(name + "_print", rect(F, x, h, w - 0.006, hh - 0.006, d + 0.0004), cell=cell), DECAL))
    return out

def screen(name, x, h, w, hh, px, F=PF, turn=False, rim=0.0075, d=0.009):
    """Display: slim bezel standing proud of the panel with the glass set 3 mm inside it. px = (x0, y0, x1, y1) in the 1024x512
    shared image, y up. turn = drawn sideways in the image, like the Ibis's tall outer screens."""
    R = [rect(F, x, h, w + 2*rim, hh + 2*rim, -0.004), rect(F, x, h, w + 2*rim, hh + 2*rim, d - 0.002), rect(F, x, h, w + 2*rim - 0.004, hh + 2*rim - 0.004, d), rect(F, x, h, w, hh, d), rect(F, x, h, w, hh, d - 0.004)]
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in R]
    for A, B in zip(V[:-1], V[1:]):
        for k in range(4): bm.faces.new((A[k], A[(k+1) % 4], B[(k+1) % 4], B[k]))
    fr = new_obj(name + "_bezel", bm); me = fr.data
    if (me.polygons[8].normal).dot(F(x, h, 1) - F(x, h, 0)) < 0: me.flip_normals()
    x0, y0, x1, y1 = px[0]/1024, px[1]/512, px[2]/1024, px[3]/512
    uv = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)] if turn else [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    q = quad(name, rect(F, x, h, w, hh, d - 0.0035), uvs=uv); q["keep_uv"] = 1
    return C(fr, KNOB, sm=20), q

def knob(name, x, h, r=0.010, l=0.013, F=PF, d=0.004, rid=KNOB):
    a, n = F(x, h, d), F(x, h, 1) - F(x, h, 0); o = [C(cylinder(name, a, a + n*l, r, r*0.86, seg=14), rid, sm=40)]
    o.append(C(box_on(F, name + "_mark", x, h + r*0.45, d + l, 0.0018, r*0.8, 0.0008), WHITE)); return o
def box_on(F, name, x, h, d, w, hh, t): return ring_solid(name, [rect(F, x, h, w, hh, d - 0.001), rect(F, x, h, w, hh, d + t)])
def toggle(name, x, h, F=PF, d=0.004, up=1, guard=False):
    n = F(x, h, 1) - F(x, h, 0); a = F(x, h, d); v = (F(x, h + 1, 0) - F(x, h, 0)).normalized(); out = [C(cylinder(name + "_nut", a, a + n*0.003, 0.0052, seg=6), STEEL)]
    tip = a + n*0.015 + v*0.006*up; out += [C(cylinder(name + "_bat", a, tip, 0.0014, 0.0024, seg=6), STEEL, sm=60)]
    if guard:
        p = lambda q, e: [F(x - 0.008, h + q, e), F(x + 0.008, h + q, e), F(x + 0.008, h + q, e - 0.0025), F(x - 0.008, h + q, e - 0.0025)]
        out.append(C(ring_solid(name + "_guard", [p(0.016, d + 0.003), p(0.013, d + 0.020), p(-0.015, d + 0.022), p(-0.018, d + 0.010)]), RED))
    return out
def keys(name, x, h, nx, ny, px, py, w, hh, F=PF, d=0.004, rid=KEY):
    bm = bmesh.new()
    for i in range(nx):
        for j in range(ny):
            cx, ch = x + (i - (nx - 1)/2)*px, h + (j - (ny - 1)/2)*py
            A = [bm.verts.new(p) for p in rect(F, cx, ch, w, hh, d)]; B = [bm.verts.new(p) for p in rect(F, cx, ch, w*0.86, hh*0.86, d + 0.003)]
            for k in range(4): bm.faces.new((A[(k+1) % 4], A[k], B[k], B[(k+1) % 4]))
            bm.faces.new(B[::-1])
    ob = new_obj(name, bm); n = F(x, h, 1) - F(x, h, 0)
    if ob.data.polygons[4].normal.dot(n) < 0: ob.data.flip_normals()
    return C(ob, rid)
def screws(name, pts, F=PF, d=0.004, r=0.0028):
    out = []
    for i, (x, h) in enumerate(pts): a = F(x, h, d - 0.001); out.append(C(cylinder("%s_%d" % (name, i), a, a + (F(x, h, 1) - F(x, h, 0))*0.0018, r, r*0.8, seg=6), STEEL))
    return out

def reuse(prefixes, look):
    """Take the big shapes straight from the outside-view interior."""
    out = []
    for o in ks.build_simple():
        k = next((p for p in prefixes if o.name.startswith(p)), None)
        if k is None: bpy.data.objects.remove(o, do_unlink=True); continue
        o.name = "fp_" + o.name[3:]; out.append(C(o, look[k]))
    return out

# ------------------------------------------------------------------ instrument panel
def panel():
    out = []; scr = []
    def S(*a, **k): b, q = screen(*a, **k); out.append(b); scr.append(q)
    for sd in (1, -1):                                                                                            # the same pictures the Ibis gives each seat
        S("scr_main_%d" % sd, sd*0.292, 1.302, 0.258, 0.185, (0, 127, 538, 512))                                   # map / radar / target camera
        S("scr_side_%d" % sd, sd*0.4775, 1.262, 0.078, 0.1656, (588, 6, 1021, 210), turn=True)                      # stores, fuel, IR, throttle
        S("scr_pfd_%d" % sd, sd*0.2385, 1.133, 0.150, 0.102, (355, 2, 537, 126))                                   # attitude, speed, height
    S("scr_eng_-1", -0.0725, 1.302, 0.131, 0.178, (587, 214, 803, 507)); S("scr_eng_1", 0.0725, 1.302, 0.131, 0.178, (804, 213, 1020, 506))   # engine, shafts, rotor
    tac = join("tacScreen", scr); tac["keep_uv"] = 1; tag(tac, "cockpit", "tacscreen"); out.append(tac)
    # upper row, kept below the line the hood lip draws from the pilots' eyes (1.434): caution captions in the middle, radio LCDs outboard, missile / terrain lights in front of each seat
    out += plate("cap_panel", 0, 1.417, 0.262, 0.032, cell="captions")
    for sd in (1, -1): out += plate("lcd_radio_%d" % sd, sd*0.377, 1.4185, 0.090, 0.029, cell="lcd_a" if sd > 0 else "lcd_b")
    for nm, x in (("warningLightMissile", 0.186), ("warningLightTerrain", 0.270)):
        qs = []
        for sd in (1, -1): out += plate("%s_box_%d" % (nm, sd), sd*x, 1.4185, 0.070, 0.029, 0.008, KNOB); qs.append(quad("w%d" % sd, rect(PF, sd*x, 1.4185, 0.058, 0.019, 0.0086), uvs=[(0, 1), (1, 1), (1, 0), (0, 0)]))
        out.append(tag(join(nm, qs), "cockpit", "warn"))
    # beside each attitude display: LCD strip, rotary and rockers
    for sd in (1, -1):
        s = "%d" % sd; out += plate("mode_" + s, sd*0.376, 1.135, 0.098, 0.106, cell="mode_r" if sd > 0 else "mode_l")
        out += knob("mode_knob_" + s, sd*0.376 - 0.022, 1.122, 0.0135, 0.015)
        for i, x in enumerate((0.012, 0.032)): out.append(C(box_on(PF, "mode_rock_%s_%d" % (s, i), sd*0.376 + x, 1.120, 0.004, 0.011, 0.026, 0.004), KEY))
        out += plate("out_" + s, sd*0.4775, 1.130, 0.080, 0.058, cell="out_r" if sd > 0 else "out_l")
        for i, x in enumerate((-0.022, 0, 0.022)): out += toggle("out_tog_%s_%d" % (s, i), sd*0.4775 + x, 1.130, up=(1, -1, 1)[i])
    # centre stack under the engine displays: master arm, jettison, knobs
    out += plate("stack", 0, 1.137, 0.278, 0.108, cell="stack")
    out += toggle("arm", -0.106, 1.137, guard=True) + toggle("jett", -0.072, 1.137, guard=True)
    for i, x in enumerate((-0.022, 0.022)): out += knob("stk_knob_%d" % i, x, 1.122, 0.0125, 0.014)
    for i, x in enumerate((0.062, 0.082, 0.102, 0.122)): out += toggle("stk_tog_%d" % i, x, 1.122, up=1 if i % 2 else -1)
    out += plate("sub", 0, 1.040, 0.190, 0.070, cell="sub")                                                        # fuel shut-off and fire handle
    h_ = PF(0, 1.030, 0.004); n = PF(0, 1.0, 1) - PF(0, 1.0, 0)
    out += [C(cylinder("fire_stem", h_, h_ + n*0.022, 0.004, seg=8), STEEL), C(box("fire_bar", h_ + n*0.026, (0.052, 0.012, 0.015), bevel=0.004), RED)]
    for i, x in enumerate((-0.066, 0.066)): out += knob("sub_knob_%d" % i, x, 1.030, 0.0105, 0.012)
    out += screws("pscrew", [(sd*x, h) for sd in (1, -1) for x, h in ((0.545, 1.275), (0.545, 1.150), (0.452, 1.462), (0.434, 1.080), (0.150, 1.055), (0.310, 1.460))])
    return out

# ------------------------------------------------------------------ hood, centre post, frames
def dash_top():
    out = []
    for o in ks.dash_hood(): o.name = "fp_" + o.name[3:]; out.append(C(o, HOOD if "sill" not in o.name else TRIM))
    # rubber lip along the aft edge of the hood, following its last station
    z, ln, wb, hb, ws, hs, wt, ht = ks.HOOD_ST[-1]; pts = []
    for x, h in ((wb, hb + 0.01), (ws, hs), (wt, ht), (-wt, ht), (-ws, hs), (-wb, hb + 0.01)): pts.append(fit((x, z + ln*(1.50 - h), h), 0.048) + Vector((0, -0.002, 0)))
    P = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):                                                               # ease the corners
        u, v = (a - b).normalized()*0.03, (c - b).normalized()*0.03; P += [b + u, b + (u + v)*0.30, b + v]
    out.append(C(tube_path("hood_lip", P + [pts[-1]], 0.0085, seg=6), RUBR, sm=60)); return out

def post_h(y, x=0.0, m=0.075): return fit((x, y, 2.6), m)
def overhead():
    out = []
    # cable bundle tied along the centre post, with the two map/helmet hooks from the photo
    ys = [1.74 + 0.98*i/12 for i in range(13)]
    for k, (dx, dm, r) in enumerate(((0.030, 0.052, 0.0052), (0.040, 0.046, 0.0040), (-0.032, 0.050, 0.0046))):
        out.append(C(tube_path("cable_%d" % k, [post_h(y, dx*(1 + 0.10*math.sin(9*y + k)), dm + 0.004*math.sin(14*y + 2*k)) for y in ys], r, seg=5), WIRE, sm=70))
    for i, y in enumerate((1.92, 2.12, 2.32, 2.52)):
        a, b = post_h(y, 0.050, 0.044), post_h(y, -0.046, 0.044); m = post_h(y, 0, 0.066); out.append(C(tube_path("tie_%d" % i, [a, a.lerp(m, 0.7), m, b.lerp(m, 0.7), b], 0.003, seg=4), RUBR))
    for i, (sd, y) in enumerate(((1, 2.02), (-1, 2.07))):
        a = post_h(y, sd*0.020, 0.057); hk = [a, a + Vector((sd*0.004, 0.0, -0.038))] + [a + Vector((sd*(0.004 + 0.017*(1 - math.cos(t))), 0, -0.038 - 0.017*math.sin(t))) for t in (0.6, 1.2, 1.8, 2.4, 3.0)] + [a + Vector((sd*0.042, 0, -0.026))]
        out += [C(tube_path("hook_%d" % i, hk, 0.0028, seg=6), STEEL, sm=70), C(sphere("hook_tip_%d" % i, hk[-1], 0.0042, seg=6, rings=4), STEEL, sm=80)]
    # overhead panel face: printed breaker / lighting panel with toggles
    ht = POD_TOP(1.50) - 0.026 - 0.055; F = Plane((0, 1.47, ht), (1, 0, 0), (0, -1, 0)); F.n = Vector((0, 0, -1))          # head tipped back: top of the lettering is aft
    out += plate("ovh", 0, 0, 0.196, 0.470, 0.004, F=F, cell="overhead")
    for j, y in enumerate((-0.165, -0.090, -0.015)):
        for i in range(6): out += toggle("ovh_tog_%d_%d" % (j, i), (i - 2.5)*0.029, y, F=F, up=-1 if (i*7 + j*3) % 5 == 0 else 1)
    for i in range(3): out += knob("ovh_knob_%d" % i, (i - 1)*0.055, 0.070, 0.012, 0.014, F=F)
    out.append(keys("ovh_brk", 0, 0.167, 7, 4, 0.024, 0.024, 0.011, 0.011, F=F, rid=KNOB))
    # jettison knob by the overhead (red) and the door-release knobs on the pillars (yellow)
    for sd in (1, -1):
        a = post_h(1.80, sd*0.17, 0.028); b = a + Vector((0, 0.010, -0.055)); out += [C(cylinder("rk_arm_%d" % sd, a, b, 0.004, seg=6), WIRE), C(sphere("rk_%d" % sd, b, 0.013, seg=10, rings=6), RED, sm=80)]
        p = Vector((sd*0.684, 1.822, 1.487)); e = p + Vector((-sd*0.052, 0.058, 0.004))
        out += [C(tube_path("yk_arm_%d" % sd, [p, p + Vector((-sd*0.026, 0.006, 0.006)), e], 0.0045, seg=6), WIRE, sm=60), C(sphere("yk_%d" % sd, e, 0.0145, seg=10, rings=6), YEL, sm=80)]
    return out

def door_inside():
    """Handles on the inside of the crew doors."""
    out = []
    for s, sd in (("R", 1), ("L", -1)): out += [C(o, r, "door_" + s, sm=60) for o, r in zip(ks.door_handle("door_in_" + s, sd), (WIRE, STEEL, WIRE))]
    return out

# ------------------------------------------------------------------ console
def console():
    out = []
    a, b = Vector((0, 1.975, 0.967)), Vector((0, 1.875, 0.842)); F = Plane((a + b)/2, (1, 0, 0), a - b)                # slanted keyboard face
    out += plate("kbd", 0, 0, 0.158, (a - b).length + 0.004, 0.004, F=F, cell="keyboard"); out.append(keys("kbd_keys", 0, -0.034, 9, 5, 0.0158, 0.0135, 0.0125, 0.0105, F=F))
    a, b = Vector((0, 1.80, 0.7968)), Vector((0, 1.50, 0.7772)); G = Plane((a + b)/2, (1, 0, 0), a - b)                  # low console between the seats
    L = (a - b).length
    out += plate("con_a", 0, L/2 - 0.052, 0.158, 0.098, 0.004, F=G, cell="con_a"); out += plate("con_b", 0, L/2 - 0.153, 0.158, 0.096, 0.004, F=G, cell="con_b"); out += plate("con_c", 0, L/2 - 0.252, 0.158, 0.094, 0.004, F=G, cell="con_c")
    for i, x in enumerate((-0.050, -0.022)): out += toggle("con_g%d" % i, x, L/2 - 0.052, F=G, guard=True)
    for i, x in enumerate((0.018, 0.052)): out += knob("con_k%d" % i, x, L/2 - 0.056, 0.013, 0.015, F=G)
    out.append(keys("con_pad", -0.036, L/2 - 0.160, 4, 4, 0.0160, 0.0150, 0.0125, 0.0115, F=G))
    for i in range(3): out += toggle("con_t%d" % i, 0.022 + 0.022*i, L/2 - 0.166, F=G, up=1 if i != 1 else -1)
    for i in range(2): out += knob("con_v%d" % i, -0.040 + 0.080*i, L/2 - 0.256, 0.0135, 0.015, F=G)
    return out

# ------------------------------------------------------------------ seats, controls
def seats():
    """Extra parts on the shared seat shapes: armour wings, belts and buckles, frame tubes."""
    out = []
    for sd in (1, -1):
        x = sd*SEAT_X; xw = sd*min(0.612, min(shell_inner(z, h) for z in (1.06, 1.30) for h in (0.72, 1.34)) - 0.012); s = "%d" % sd
        prof = [(1.090, 0.700), (1.300, 0.700), (1.330, 0.780), (1.275, 1.250), (1.215, 1.360), (1.080, 1.360)]          # sliding armour beside the torso
        def ring(q, k): cy, ch = 1.21, 1.03; return [Vector((q, cy + (y - cy)*k, ch + (h - ch)*k)) for y, h in prof]
        out.append(C(ring_solid("armour_" + s, [ring(xw + 0.009, 0.96), ring(xw + 0.004, 1), ring(xw - 0.008, 1), ring(xw - 0.012, 0.97)]), TRIM))
        for i in range(5): h = 0.80 + 0.11*i; p = Vector((xw - sd*0.010, 1.118, h)); out.append(C(cylinder("arm_bolt_%s_%d" % (s, i), p, p - Vector((sd*0.006, 0, 0)), 0.006, seg=6), STEEL))
        for k in (1, -1):                                                                                          # frame tubes either side of the back
            out.append(C(tube_path("seat_tube_%s_%d" % (s, k), [Vector((x + k*0.232, 1.190, 0.76)), Vector((x + k*0.232, 1.115, 1.44)), Vector((x + k*0.205, 1.105, 1.505))], 0.011, seg=8), TRIM, sm=60))
            lap = [Vector((x + k*0.222, 1.30, 0.800)), Vector((x + k*0.205, 1.33, 0.868)), Vector((x + k*0.120, 1.375, 0.874)), Vector((x + k*0.014, 1.42, 0.878))]
            out.append(C(ring_solid("lap_%s_%d" % (s, k), [[p + Vector((0, -0.021, 0)), p + Vector((0, 0.021, 0)), p + Vector((0, 0.021, 0.004)), p + Vector((0, -0.021, 0.004))] for p in lap]), STRAP))
            for h, y in ((1.10, 1.262), (1.33, 1.215)): out.append(C(box("adj_%s_%d_%.1f" % (s, k, h), (x + k*0.085, y, h), (0.050, 0.010, 0.026), bevel=0.003), STEEL))
        out += [C(cylinder("buckle_" + s, (x, 1.418, 0.872), (x, 1.418, 0.894), 0.030, 0.026, seg=12), TRIM), C(box("buckle_bar_" + s, (x, 1.418, 0.897), (0.044, 0.012, 0.007), bevel=0.002), STEEL)]
    return out

def cyclic(side):
    """Curved stick with the Kiowa's chunky multi-switch grip; pivot at its floor gimbal."""
    s = "R" if side > 0 else "L"; x = SEAT_X*side; piv = Vector((x, 1.83, FLOOR_H + 0.03)); V = lambda a, y, h: Vector((x + a, y, h))
    o = [(tube_path("cyc_shaft_" + s, [piv, V(0, 1.862, 0.74), V(0, 1.872, 0.85), V(0, 1.850, 0.94), V(0, 1.806, 0.985)], 0.0135, seg=10), TRIM, 70),
         (cylinder("cyc_boot_" + s, piv - Vector((0, 0, 0.03)), piv + Vector((0, 0.006, 0.060)), 0.050, 0.019, seg=12), RUBR, 50),
         (cylinder("cyc_collar_" + s, V(0, 1.812, 0.978), V(0, 1.798, 0.998), 0.020, 0.020, seg=12), STEEL, 40)]
    g = [(0.000, 1.800, 0.995, .018, .021), (0.000, 1.788, 1.025, .019, .025), (0.000, 1.776, 1.060, .018, .024), (0.000, 1.766, 1.092, .019, .024), (-0.002, 1.757, 1.112, .026, .027), (-0.003, 1.750, 1.140, .028, .028), (-0.003, 1.747, 1.153, .022, .021)]
    R = [[V(a + rx*math.cos(t), y + ry*math.sin(t), h + 0.25*ry*math.sin(t)) for t in [2*math.pi*i/12 for i in range(12)]] for a, y, h, rx, ry in g]
    o += [(ring_solid("cyc_grip_" + s, R), RUBR, 50), (cylinder("cyc_hat_" + s, V(-0.012, 1.732, 1.136), V(-0.013, 1.717, 1.142), 0.0068, 0.0058, seg=8), KEY, 40), (cylinder("cyc_btn_" + s, V(0.013, 1.732, 1.140), V(0.013, 1.721, 1.144), 0.0055, seg=8), RED, 40),
          (cylinder("cyc_hat2_" + s, V(0.0, 1.733, 1.116), V(0.0, 1.720, 1.119), 0.0058, 0.0050, seg=8), KEY, 40), (box("cyc_trig_" + s, V(-0.001, 1.797, 1.094), (0.010, 0.014, 0.026), bevel=0.003), KNOB, 30), (box("cyc_rest_" + s, V(0.0, 1.795, 1.006), (0.044, 0.050, 0.008), bevel=0.003), RUBR, 30)]
    return [C(a, r, "stick_" + s, m) for a, r, m in o], piv

def collective(side):
    s = "R" if side > 0 else "L"; x = SEAT_X*side - 0.245; x = max(x, -min(shell_inner(z, 0.86) for z in (1.42, 1.75)) + 0.034); piv = Vector((x, 1.40, 0.795)); d = Vector((0, 0.92, 0.38)).normalized(); u = Vector((0, -d.z, d.y)); P = lambda t, a=0, b=0: piv + d*t + Vector((a, 0, 0)) + u*b
    o = [(cylinder("col_lever_" + s, P(0), P(0.27), 0.0125, seg=10), TRIM, 50), (cylinder("col_twist_" + s, P(0.17), P(0.275), 0.0185, seg=12), RUBR, 40), (cylinder("col_end_" + s, P(0.275), P(0.290), 0.021, 0.019, seg=12), STEEL, 40)]
    bx = ring_solid("col_box_" + s, [[P(t, a*w, b) for a, b in ((-1, -0.016), (1, -0.016), (1, h), (-1, h))] for t, w, h in ((0.288, 0.024, 0.022), (0.300, 0.030, 0.030), (0.350, 0.030, 0.032), (0.362, 0.024, 0.022))])
    o += [(bx, FACE, 20)] + [(cylinder("col_btn_%s_%d" % (s, i), P(0.312 + 0.024*(i // 2), -0.013 + 0.026*(i % 2), 0.028), P(0.312 + 0.024*(i // 2), -0.013 + 0.026*(i % 2), 0.040), 0.0055, 0.0045, seg=8), (KEY, KNOB, RED, KEY)[i], 40) for i in range(4)]
    return [C(a, r, "collective_" + s, m) for a, r, m in o], piv

# ------------------------------------------------------------------ crew kit: smokes on the hood, rifle rack between the seats (seen from outside too)
def hood_bvh(obs):
    V, P = [], []
    for o in obs: b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P)
def top_at(bv, x, y): h = bv.ray_cast(Vector((x, y, 1.70)), Vector((0, 0, -1)), 1.0); return h[0].z if h[0] else None

def smokes(bv):
    """Three M18-style smoke grenades in spring clips along the aft edge of the hood's raised centre: green, violet, red."""
    out = []; r = 0.0295
    for i, (x, rid) in enumerate(((-0.082, SMG), (0.0, SMV), (0.082, SMR))):
        y0 = 1.962; za = top_at(bv, x, y0 + 0.030); zb = top_at(bv, x, y0 + 0.115); hc = max(za, zb) + r + 0.005; d = Vector((0, 1, (zb - za)/0.085*0.8)).normalized(); up = Vector((0, -d.z, d.y)); o = Vector((x, y0, hc)); P = lambda t, a=0.0, b=0.0: o + d*t + Vector((a, 0, 0)) + up*b
        def lathe(nm, prof, reg, sm=35, seg=16): return C(ring_solid(nm, [[P(t, q*math.cos(2*math.pi*k/seg), q*math.sin(2*math.pi*k/seg)) for k in range(seg)] for t, q in prof]), reg, "dash_smokes", sm)
        s = "%d" % i
        out += [lathe("smk_body_" + s, [(0.010, r - 0.001), (0.112, r - 0.001), (0.116, r - 0.006)], OLIVE), lathe("smk_band_" + s, [(0.030, r - 0.0006), (0.031, r), (0.043, r), (0.044, r - 0.0006)], rid),
                lathe("smk_lid_" + s, [(0.012, r), (0.002, r), (0.000, r - 0.002), (0.000, r - 0.006), (0.003, r - 0.008)], rid), lathe("smk_neck_" + s, [(0.004, 0.013), (-0.006, 0.013), (-0.007, 0.011)], STEEL, seg=10)]
        fz = lambda t, a, b: P(t, a, b)
        out.append(C(ring_solid("smk_fuze_" + s, [[P(t, a*0.008, b) for a, b in ((-1, -0.010), (1, -0.010), (1, 0.013), (-1, 0.013))] for t in (-0.005, -0.021)]), OLIVE, "dash_smokes"))
        lv = [(-0.022, 0.010), (-0.020, 0.017), (-0.004, r + 0.004), (0.020, r + 0.006), (0.075, r + 0.004), (0.088, r + 0.001)]                                             # safety lever over the body
        out.append(C(ring_solid("smk_lever_" + s, [[P(t, a*0.0065, b + c) for a, c in ((-1, 0), (1, 0), (1, 0.0016), (-1, 0.0016))] for t, b in lv]), OLIVE, "dash_smokes"))
        rc = P(-0.023, 0.017, -0.017); ax = Vector((0.93, -0.36, 0.0)); az = Vector((0.10, 0.10, 0.99)).normalized(); n = 14; ring = [rc + (ax*math.cos(2*math.pi*k/n) + az*math.sin(2*math.pi*k/n))*0.0155 for k in range(n)]
        rr = []; m = ax.cross(az).normalized()
        for k in range(n): q = (ring[k] - rc).normalized(); rr.append([ring[k] + (q*math.cos(t) + m*math.sin(t))*0.0014 for t in (0, 2.094, 4.189)])
        out.append(C(ring_solid("smk_ring_" + s, rr, close=False), STEEL, "dash_smokes", 80))
        for j, t0 in enumerate((0.056, 0.094)):                                                                      # spring clip: base strap and two arms hugging the can
            A = [math.radians(a) for a in (-38, -10, 25, 58)]
            for k in (1, -1): out.append(C(ring_solid("smk_clip_%s_%d_%d" % (s, j, k), [[P(t, k*q*math.cos(a), q*math.sin(a)) for t, q in ((t0, r + 0.0004), (t0 + 0.012, r + 0.0004), (t0 + 0.012, r + 0.0024), (t0, r + 0.0024))] for a in [math.radians(-90)] + A]), TRIM, "dash_smokes", 50))
    x0, x1 = -0.118, 0.118; y = 2.024                                                                                 # rail the clips are riveted to
    out.append(C(ring_solid("smk_rail", [[Vector((x, yy, top_at(bv, x, yy) + dz)) for yy, dz in ((y - 0.006, -0.002), (y + 0.052, -0.002), (y + 0.052, 0.0035), (y - 0.006, 0.0035))] for x in (x0, -0.041, 0.041, x1)]), TRIM, "dash_smokes"))
    return out

def rifle_pts():
    d = json.load(open(os.path.join(DIR, "..", "ref", "rifle_ibis.json"))); return d, [Vector((v[0], v[2], v[1])) for v in d["v"]]
RK = {"x": 0.044, "y": 1.205, "h": 0.788}                                      # rifle centre lines, rearmost point (sight), butt height
def rifles():
    """The Ibis infantry's rifle (from utilityHelo1_troops_F, original UVs, vanilla soldier1 material), two side by side, muzzles up,
    grips forward, in the rack between the seats. Pure turn of the model: x -> -X, y -> -Y, z (muzzle) -> up."""
    d, pts = rifle_pts(); out = []; cx = (min(p.x for p in pts) + max(p.x for p in pts))/2; my = max(p.y for p in pts); mz = min(p.z for p in pts)
    for sd in (1, -1):
        q = [Vector((sd*RK["x"] - (p.x - cx), RK["y"] + my - p.y, RK["h"] + p.z - mz)) for p in pts]
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); vs = [bm.verts.new(p) for p in q]
        for t in d["tri"]:
            try: f = bm.faces.new((vs[t[0]], vs[t[2]], vs[t[1]]))
            except ValueError: continue
            for l, i in zip(f.loops, (t[0], t[2], t[1])): l[uv].uv = d["uv"][i][:2]
        ob = new_obj("rifle_%d" % sd, bm); ob["keep_uv"] = 1; ob["sm"] = 45; out.append(tag(ob, "rack_rifles", "soldier"))
        print("RIFLE", sd, *("%s %.3f..%.3f" % (n, min(p[i] for p in q), max(p[i] for p in q)) for i, n in enumerate("xyz")))
    return out
def rack():
    """Rack frame: two rails up the equipment column, a boot for the butts on the console, a padded rest and a latch bar through the hand guards."""
    P = "rack_frame"; out = []; B = lambda n, c, s, r, bv=0.002: out.append(C(box("rr_" + n, c, s, bevel=bv), r, P))
    for sd in (1, -1):
        B("rail_%d" % sd, (sd*0.070, 1.182, 1.115), (0.020, 0.012, 0.670), FACE)
        for h in (0.86, 1.04, 1.24, 1.42): p = Vector((sd*0.070, 1.187, h)); out.append(C(cylinder("rr_bolt_%d_%.2f" % (sd, h), p, p + Vector((0, 0.005, 0)), 0.0055, seg=6), STEEL, P))
    # boot: floor, four walls and a divider, open at the top
    B("boot_floor", (0, 1.3435, 0.773), (0.188, 0.233, 0.028), FACE)
    for sd in (1, -1): B("boot_side_%d" % sd, (sd*0.0915, 1.3435, 0.806), (0.006, 0.233, 0.082), FACE)
    B("boot_front", (0, 1.4585, 0.800), (0.188, 0.006, 0.070), FACE); B("boot_back", (0, 1.2280, 0.806), (0.188, 0.006, 0.082), FACE); B("boot_div", (0, 1.3435, 0.806), (0.006, 0.226, 0.072), RUBR, 0.001)
    B("boot_tie", (0, 1.206, 0.830), (0.156, 0.042, 0.022), FACE)
    # rests behind the receivers and the sights
    B("rest_lo_arm", (0, 1.203, 1.035), (0.156, 0.034, 0.020), FACE); B("rest_lo", (0, 1.231, 1.035), (0.172, 0.022, 0.034), RUBR, 0.004); B("rest_hi", (0, 1.195, 1.345), (0.172, 0.018, 0.040), RUBR, 0.004)
    # latch: side arms from the rails, centre finger, padded bar in front of the receivers with a red release
    for sd in (1, -1): B("arm_%d" % sd, (sd*0.0895, 1.277, 1.335), (0.006, 0.186, 0.022), FACE); B("lug_%d" % sd, (sd*0.083, 1.186, 1.335), (0.016, 0.016, 0.030), FACE)
    B("finger", (0, 1.277, 1.335), (0.005, 0.180, 0.018), RUBR, 0.001)
    a, b = Vector((-0.096, 1.364, 1.335)), Vector((0.096, 1.364, 1.335)); out.append(C(cylinder("rr_bar", a, b, 0.0060, seg=10), STEEL, P, 60))
    for sd in (1, -1): out.append(C(cylinder("rr_pad_%d" % sd, Vector((sd*0.014, 1.364, 1.335)), Vector((sd*0.078, 1.364, 1.335)), 0.0095, seg=10), RUBR, P, 60)); out.append(C(cylinder("rr_nut_%d" % sd, Vector((sd*0.0925, 1.364, 1.335)), Vector((sd*0.099, 1.364, 1.335)), 0.0095, seg=8), STEEL, P))
    B("rel_arm", (0, 1.380, 1.335), (0.012, 0.030, 0.010), STEEL, 0.001); B("rel_tab", (0, 1.400, 1.330), (0.034, 0.010, 0.026), RED, 0.003)
    return out

def build_interior():
    """Returns (objects, pivots) where pivots maps a name -> (objects, pivot)."""
    look = {"sx_floor": FLOOR, "sx_panel": TRIM, "sx_pedestal": TRIM, "sx_seatbase": TRIM, "sx_seatpan": FACE, "sx_cushion": CUSH, "sx_backshell": FACE, "sx_back": CUSH, "sx_strap": STRAP,
            "sx_pedal": FACE, "sx_bulkhead": TRIM, "sx_rack": FACE, "sx_eq": FACE, "sx_nose": TRIM, "sx_overhead": TRIM}
    out = reuse(sorted(look, key=len, reverse=True), look); top = dash_top(); bv = hood_bvh([o for o in top if "hood" in o.name and "lip" not in o.name])
    out += top + panel() + overhead() + console() + seats() + smokes(bv) + rifles() + rack() + door_inside(); pivots = {}
    for side in (1, -1):
        for fn, nm in ((cyclic, "stick_"), (collective, "collective_")): obs, piv = fn(side); pivots[nm + ("R" if side > 0 else "L")] = (obs, piv)
    return out, pivots
