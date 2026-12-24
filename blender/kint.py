# OH-58D cockpit interior (K-space). Pilot sits right, copilot/observer left.
# Objects are tagged with ob["part"] / ob["mat"]; "pivot" objects carry ob["pivot"] = (x, y, z).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from kgeo import *
from kshape import *
from kext import tag, tagall, apply_rot, apply_scale

SEAT_X = 0.36
FLOOR_H = 0.62
EYE = {1: Vector((SEAT_X, 1.42, 1.62)), -1: Vector((-SEAT_X, 1.42, 1.62))}
PANEL_Z = 2.12          # instrument panel face (at its middle)
PANEL_TOP = 1.30

def pod_halfwidth(z, h):
    """Outer half-width of the pod skin at station z and height h (same superellipse as kshape.pod_ring)."""
    top, bot, hc, w = POD_TOP(z), POD_BOT(z), POD_HC(z), POD_W(z)
    if h >= hc: a, n = max(top - hc, 0.002), POD_NUP(z)
    else: a, n = max(hc - bot, 0.002), POD_NDN(z)
    t = min(abs(h - hc)/a, 1.0)
    return w*max(1.0 - t**n, 0.0)**(1.0/n)

def shell_inner(z, h, margin=0.05):
    """Inside half-width of the cabin at station z, height h: outer skin minus the 0.03 skin and a clearance."""
    return max(pod_halfwidth(z, h) - margin, 0.0)

def floor_plate():
    bm = bmesh.new()
    zs = [2.62, 2.4, 2.0, 1.6, 1.2, 0.98]
    rows = []
    for z in zs:
        w = shell_inner(z, FLOOR_H)
        rows.append([bm.verts.new((x, z, FLOOR_H)) for x in (-w, -w*0.5, 0, w*0.5, w)])
    for a, b in zip(rows[:-1], rows[1:]):
        for i in range(4):
            bm.faces.new((a[i], b[i], b[i+1], a[i+1]))
    ob = new_obj("floor", bm); fix_normals(ob)
    so = ob.modifiers.new("s", 'SOLIDIFY'); so.thickness = 0.02; apply_mods(ob)
    return ob

def instrument_panel():
    out = []
    # panel: slightly tilted back, spans the cabin; lower edge at 0.95, top 1.30
    w = 0.66
    bm = bmesh.new()
    pts = []
    tilt = math.radians(14)
    for (x, h) in ((-w, 0.95), (w, 0.95), (w, PANEL_TOP), (-w, PANEL_TOP)):
        z = PANEL_Z + (h - 1.12)*math.tan(tilt)
        pts.append(bm.verts.new((x, z, h)))
    bm.faces.new(pts)
    pn = new_obj("panel", bm); fix_normals(pn)
    so = pn.modifiers.new("s", 'SOLIDIFY'); so.thickness = 0.05; so.offset = 1.0; apply_mods(pn)
    out.append(tag(pn, "cockpit", "cockpit"))
    # glareshield: shroud over the panel top
    gs = loft("glareshield", stations([(2.45, 2.05, 0.05)]),
              lambda z: superring(PANEL_TOP + 0.01, 0.68 - 0.25*max(0, z - 2.2), 0.06 - 0.12*max(0, z - 2.2), 0.005,
                                  4.0, 2.0, 24), 24)
    out.append(tag(gs, "cockpit", "cockpit"))
    # MFDs in front of each seat
    for side in (1, -1):
        cx = SEAT_X*side*0.92
        zc = PANEL_Z + (1.13 - 1.12)*math.tan(tilt) - 0.012
        bez = box("mfd_bezel_%d" % side, (cx, zc, 1.13), (0.27, 0.035, 0.27), bevel=0.008)
        bez.rotation_euler = (-tilt, 0, 0); apply_rot(bez)
        out.append(tag(bez, "cockpit", "cockpit"))
        # buttons around the bezel
        for k in range(5):
            for (dx, dh) in ((-0.115, -0.08 + 0.04*k), (0.115, -0.08 + 0.04*k)):
                b = box("mfd_btn_%d_%d_%d" % (side, k, int(dx > 0)), (cx + dx, zc - 0.022, 1.13 + dh), (0.018, 0.012, 0.022))
                b.rotation_euler = (-tilt, 0, 0); apply_rot(b)
                out.append(tag(b, "cockpit", "cockpit"))
        # screen quad (UV 0..1), slightly in front of the bezel
        bm = bmesh.new()
        sw, sh = 0.20, 0.20
        corners = [(-sw/2, -sh/2), (sw/2, -sh/2), (sw/2, sh/2), (-sw/2, sh/2)]
        vs = []
        for (dx, dh) in corners:
            p = Vector((cx + dx, 0, dh))
            p = Matrix.Rotation(-tilt, 4, 'X') @ p
            vs.append(bm.verts.new((p.x, zc - 0.019 + p.y, 1.13 + p.z)))
        f = bm.faces.new(vs)
        uv = bm.loops.layers.uv.new("UVMap")
        for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = (1 - u, v)       # export flips X: keep the screen readable in game
        name = "tacScreen" if side > 0 else "mfd_left_screen"
        scr = new_obj(name, bm)
        scr["keep_uv"] = 1
        out.append(tag(scr, "cockpit", "tacscreen" if side > 0 else "screen"))
    # central standby instruments and annunciators
    for i, (x, h) in enumerate(((-0.08, 1.22), (0.08, 1.22), (-0.08, 1.06), (0.08, 1.06), (0.0, 0.98))):
        z = PANEL_Z + (h - 1.12)*math.tan(tilt) - 0.012
        g = cylinder("gauge_%d" % i, (x, z + 0.01, h), (x, z - 0.02, h), 0.045, seg=20)
        out.append(tag(g, "cockpit", "cockpit"))
        face = cylinder("gauge_face_%d" % i, (x, z - 0.02, h), (x, z - 0.021, h), 0.040, seg=20)
        out.append(tag(face, "cockpit", "gauge"))
    # warning lights on top of the glareshield (missile / terrain), facing the crew
    for name, x in (("warningLightMissile", 0.10), ("warningLightTerrain", 0.20)):
        bm = bmesh.new()
        z = 2.08; h = PANEL_TOP + 0.075
        vs = [bm.verts.new((x - 0.035, z, h - 0.012)), bm.verts.new((x + 0.035, z, h - 0.012)),
              bm.verts.new((x + 0.035, z + 0.01, h + 0.012)), bm.verts.new((x - 0.035, z + 0.01, h + 0.012))]
        bm.faces.new(list(reversed(vs)))
        wl = new_obj(name, bm); fix_normals(wl)
        out.append(tag(wl, "cockpit", "warn"))
        hous = box(name + "_housing", (x, z + 0.012, h), (0.08, 0.02, 0.035))
        out.append(tag(hous, "cockpit", "cockpit"))
    return out

def seat(side):
    out = []
    x = SEAT_X*side
    s = "R" if side > 0 else "L"
    pan = box("seat_pan_" + s, (x, 1.33, 0.86), (0.46, 0.46, 0.09), bevel=0.02)
    pan.rotation_euler = (math.radians(-6), 0, 0); apply_rot(pan)
    back = box("seat_back_" + s, (x, 1.07, 1.24), (0.46, 0.09, 0.72), bevel=0.02)
    back.rotation_euler = (math.radians(-12), 0, 0); apply_rot(back)
    cush = box("seat_cush_" + s, (x, 1.34, 0.92), (0.40, 0.42, 0.05), bevel=0.02)
    cush.rotation_euler = (math.radians(-6), 0, 0); apply_rot(cush)
    bcush = box("seat_bcush_" + s, (x, 1.12, 1.25), (0.40, 0.05, 0.55), bevel=0.02)
    bcush.rotation_euler = (math.radians(-12), 0, 0); apply_rot(bcush)
    out += tagall([pan, back], "cockpit", "cockpit")
    out += tagall([cush, bcush], "cockpit", "cushion")
    # armour side wings
    for k in (1, -1):
        wg = box("seat_wing_%s_%d" % (s, k), (x + 0.24*k, 1.12, 1.05), (0.025, 0.36, 0.48), bevel=0.01)
        wg.rotation_euler = (math.radians(-10), 0, 0); apply_rot(wg)
        out.append(tag(wg, "cockpit", "cockpit"))
    # seat bucket support / base
    out.append(tag(box("seat_base_" + s, (x, 1.30, 0.73), (0.40, 0.40, 0.20)), "cockpit", "cockpit"))
    # harness straps
    for k in (1, -1):
        st = box("strap_%s_%d" % (s, k), (x + 0.09*k, 1.14, 1.30), (0.045, 0.012, 0.50))
        st.rotation_euler = (math.radians(-12), 0, 0); apply_rot(st)
        out.append(tag(st, "cockpit", "strap"))
    return out

def cyclic(side):
    """Cyclic stick; pivot at its floor gimbal. Returns (objects, pivot)."""
    x = SEAT_X*side
    piv = Vector((x, 1.66, FLOOR_H + 0.04))
    path = [piv, piv + Vector((0, -0.02, 0.20)), piv + Vector((0, -0.08, 0.38)), piv + Vector((0, -0.12, 0.46))]
    shaft = tube_path("cyclic_shaft_" + ("R" if side > 0 else "L"), path, 0.014, seg=10)
    grip = cylinder("cyclic_grip_" + ("R" if side > 0 else "L"), path[-1], path[-1] + Vector((0, -0.03, 0.13)),
                    0.022, 0.026, seg=12)
    boot = cylinder("cyclic_boot_" + ("R" if side > 0 else "L"), piv + Vector((0, 0, -0.03)), piv + Vector((0, 0, 0.08)),
                    0.05, 0.02, seg=12)
    obs = [shaft, grip, boot]
    for o in obs: o["mat"] = "cockpit"
    grip["mat"] = "rubber"; boot["mat"] = "rubber"
    return obs, piv

def collective(side):
    """Collective lever to the left of each seat; pivot at its aft end."""
    x = SEAT_X*side - 0.29
    piv = Vector((x, 1.05, 0.74))
    tip = piv + Vector((0, 0.50, 0.12))
    lv = cylinder("collective_lever_" + ("R" if side > 0 else "L"), piv, tip, 0.016, seg=10)
    hd = cylinder("collective_head_" + ("R" if side > 0 else "L"), tip, tip + Vector((0, 0.12, 0.03)), 0.03, 0.028, seg=12)
    hb = box("collective_box_" + ("R" if side > 0 else "L"), tip + Vector((0, 0.08, 0.04)), (0.05, 0.06, 0.04), bevel=0.008)
    lv["mat"] = "cockpit"; hd["mat"] = "rubber"; hb["mat"] = "cockpit"
    return [lv, hd, hb], piv

def pedals(side):
    out = []
    x = SEAT_X*side
    for k in (1, -1):
        p = box("pedal_%d_%d" % (side, k), (x + 0.11*k, 2.38, 0.78), (0.08, 0.03, 0.16), bevel=0.006)
        p.rotation_euler = (math.radians(20), 0, 0); apply_rot(p)
        out.append(tag(p, "cockpit", "cockpit"))
        arm = cylinder("pedal_arm_%d_%d" % (side, k), (x + 0.11*k, 2.43, FLOOR_H), (x + 0.11*k, 2.39, 0.72), 0.012, seg=8)
        out.append(tag(arm, "cockpit", "cockpit"))
    return out

def console():
    out = []
    # centre console from the panel bottom aft between the seats
    bm = bmesh.new()
    prof = [(2.20, 0.98), (2.0, 0.90), (1.70, 0.86), (1.45, 0.86)]
    w = 0.15
    rows = []
    for (z, h) in prof:
        rows.append([bm.verts.new((-w, z, FLOOR_H)), bm.verts.new((-w, z, h)), bm.verts.new((w, z, h)),
                     bm.verts.new((w, z, FLOOR_H))])
    for a, b in zip(rows[:-1], rows[1:]):
        for i in range(3):
            bm.faces.new((a[i], a[i+1], b[i+1], b[i]))
    bm.faces.new(rows[0]); bm.faces.new(list(reversed(rows[-1])))
    co = new_obj("console", bm); fix_normals(co)
    out.append(tag(co, "cockpit", "cockpit"))
    # control display unit / radios on the console top
    for i, (z, h, ln) in enumerate(((2.0, 0.905, 0.22), (1.75, 0.87, 0.20), (1.55, 0.87, 0.14))):
        u = box("console_unit_%d" % i, (0, z, h + 0.012), (0.26, ln - 0.02, 0.025), bevel=0.004)
        out.append(tag(u, "cockpit", "panelface"))
    # overhead console
    ov = box("overhead", (0, 1.45, 1.80), (0.30, 0.55, 0.06), bevel=0.012)
    out.append(tag(ov, "cockpit", "panelface"))
    # rear bulkhead behind the seats, with avionics racks in the aft cabin
    bm = bmesh.new()
    vs = []
    for (sx, h) in ((-1, 0.55), (1, 0.55), (1, 1.84), (-1, 1.84)):
        vs.append(bm.verts.new((sx*min(0.72, shell_inner(0.98, h)), 0.98, h)))
    bm.faces.new(vs)
    bh = new_obj("bulkhead", bm); fix_normals(bh)
    so = bh.modifiers.new("s", 'SOLIDIFY'); so.thickness = 0.02; apply_mods(bh)
    out.append(tag(bh, "cockpit", "cockpit"))
    for i, (x, h, sz) in enumerate(((-0.45, 0.80, (0.40, 0.55, 0.30)), (0.45, 0.80, (0.40, 0.55, 0.30)),
                                    (-0.45, 1.15, (0.38, 0.50, 0.35)), (0.45, 1.15, (0.38, 0.50, 0.35)),
                                    (0.0, 0.85, (0.35, 0.55, 0.45)))):
        # keep the outer face inside the skin across the box depth and height
        lim = min(shell_inner(z_, h_) for z_ in (0.62 - sz[1]/2, 0.62 + sz[1]/2) for h_ in (h - sz[2]/2, h + sz[2]/2))
        if abs(x) + sz[0]/2 > lim:
            sz = (max(lim - abs(x), 0.05)*2 if x == 0 else sz[0] - 2*(abs(x) + sz[0]/2 - lim), sz[1], sz[2])
            if x != 0: x = math.copysign(lim - sz[0]/2, x)
        av = box("avionics_%d" % i, (x, 0.62, h), sz, bevel=0.01)
        out.append(tag(av, "fuselage", "avionics"))
    # rear cabin floor
    fw = 2*min(shell_inner(z_, 0.56) for z_ in (-0.175, 0.40, 0.975))
    fl = box("rear_floor", (0, 0.40, 0.56), (fw, 1.15, 0.02))
    out.append(tag(fl, "fuselage", "avionics"))
    # side wall trim panels below the door windows
    for side in (1, -1):
        kx = min(shell_inner(z_, h_) for z_ in (1.73, 2.27) for h_ in (0.65, 0.91)) - 0.01
        tp = box("kick_panel_%d" % side, (kx*side, 2.0, 0.78), (0.02, 0.55, 0.26))
        out.append(tag(tp, "cockpit", "cockpit"))
    return out

def build_interior():
    """Returns (objects, pivots) where pivots maps a name -> (objects, pivot)."""
    out = []
    out.append(tag(floor_plate(), "cockpit", "cockpit"))
    out += instrument_panel()
    for side in (1, -1):
        out += seat(side)
        out += pedals(side)
    out += console()
    pivots = {}
    for side in (1, -1):
        s = "R" if side > 0 else "L"
        obs, piv = cyclic(side)
        for o in obs: o["part"] = "stick_" + s
        pivots["stick_" + s] = (obs, piv)
        obs, piv = collective(side)
        for o in obs: o["part"] = "collective_" + s
        pivots["collective_" + s] = (obs, piv)
    return out, pivots
