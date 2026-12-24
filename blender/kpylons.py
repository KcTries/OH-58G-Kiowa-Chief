# Weapon adapters for the Kiowa's pylon racks: blender -b --python-exit-code 1 -P kpylons.py -- <workdir> [nobake]
# Own file on purpose: does not touch the airframe's texture layout. Space: origin = hardpoint (underside of the rack), x right, y forward, z up, metres.
#   -> <work>/Kiowa_Pylons.fbx (adapter_<kind>_R/_L), <work>/tex/pylons_{base,metal,normal}.png, <work>/kiowa_pylons.blend, <work>/kiowa_pylons.json (which weapon uses which, and how far it hangs)
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kgeo import box, cylinder, tube_path, join, smooth
A = sys.argv[sys.argv.index("--") + 1:]; W = A[0]; BAKE = "nobake" not in A
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
V = Vector
# weapon mount name -> adapter, drop (metres the weapon hangs below the rack)
USE = {"RocketPod1_single": ("lynchpin", 0.0), "Rocket2_4Pod": ("kingpin", 0.0), "gun_12.7mm_pod": ("gunpod", 0.012), "gun_20mm_pod": ("cannon", 0.050), "IRMS1_double": ("stinger", 0.130),
       "AGM1_double_compact": ("launcher", 0.022), "AGM_scanner1_double_compact": ("launcher", 0.022), "ATGM1_quad": ("quad", 0.034),
       "ECMPod1": ("ecm", 0.020), "Kiowa_AGM_scanner1_quad": ("outrigger", -0.120), "AGM1_quad": ("outrigger", -0.120),
       "AGM_heavy_single": ("heavy", 0.070), "Kiowa_ATGM1_octo": ("wide", 0.034), "Kiowa_RocketPod1_double": ("quad", 0.034), "IRMS1_triple": ("quad", 0.034), "Kiowa_AAM3_double": ("twinrail", 0.030), "AAM1_single": ("rail", 0.030)}
SHAPE = {"Kiowa_AGM_scanner1_quad": "AGM1_quad"}      # own mounts: whose exported outline to preview with
TIP = V((0.46, 0.0, 0.25))                            # end-pylon hardpoint, from the main hardpoint (outboard, forward, up)
OUT = {"Kiowa_AGM_scanner1_quad": 0.190, "AGM1_quad": 0.190, "AGM_heavy_single": 0.100, "Kiowa_ATGM1_octo": 0.190}      # weapon -> metres further outboard, if it would touch the pylon tube
# colour, metal, smoothness, wear colour, wear amount
PAINT = {"frame": ("2a2d2b", .15, .34, "6f706b", .55), "steel": ("6b6d6b", .85, .52, "a3a4a0", .4), "bolt": ("8b8a82", .9, .55, "b8b6ac", .3), "rubber": ("0d0d0d", 0, .28, "242424", .2), "cable": ("111111", 0, .42, "2a2a2a", .2), "label": ("b9b39a", 0, .3, "77725f", .5), "cap": ("a9aaa4", .55, .45, "6e6f6a", .5)}
def lin(h): return [((c/255 + .055)/1.055)**2.4 if c/255 > .04045 else c/255/12.92 for c in (int(h[i:i+2], 16) for i in (0, 2, 4))]
MAT = {}
for n, (c, m, s, wc, wa) in PAINT.items():
    mt = bpy.data.materials.new(n); mt.use_nodes = True; MAT[n] = mt
def put(o, m): o.data.materials.clear(); o.data.materials.append(MAT[m]); return o
def vg(o, n): o.vertex_groups.new(name=n).add(range(len(o.data.vertices)), 1, "REPLACE"); return o
def plate(name, pts, x0, x1, bevel=.003):
    """flat plate: outline in the y-z plane, from x0 to x1"""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in pts]; b = [bm.verts.new((x1, y, z)) for y, z in pts]; bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .6], offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def hexbolt(p, d, r=.009, h=.008): return put(cylinder("b", V(p), V(p) + V(d).normalized()*h, r, seg=6), "bolt")
def arm(sx, y, root, tip, pad, nrm):
    """sway-brace arm: forged bar from the rack's side out over the store, threaded bolt and swivel pad pressed square onto the store's shoulder"""
    out = []; n = V((sx*nrm[0], 0, nrm[1])).normalized(); pad = V((sx*pad[0], y, pad[1])); r0 = V((sx*root[0], y, root[1])); top = pad + n*tip
    prof = [r0 + V((0, 0, .022)), r0 + V((0, 0, -.006)), top + V((0, 0, -.010)), top + V((sx*.016, 0, 0)), top + V((0, 0, .016))]
    bm = bmesh.new(); a = [bm.verts.new((q.x, y - .013, q.z)) for q in prof]; b = [bm.verts.new((q.x, y + .013, q.z)) for q in prof]; bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(5): j = (i + 1) % 5; bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.003, segments=1, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new("arm"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("arm", me); sc.collection.objects.link(o); out.append(put(o, "frame"))
    out.append(put(cylinder("bolt", pad + n*.006, top + n*.026, .0065, seg=8), "steel")); out.append(put(cylinder("nut", top + n*.012, top + n*.021, .0125, seg=6), "bolt"))
    out.append(put(cylinder("pad", pad + n*-.001, pad + n*.007, .019, seg=12), "rubber")); return out
def braces(pad, nrm, tip, root=(.058, .018), ys=(-.205, .225)):
    out = []
    for y in ys:
        for sx in (-1, 1): out += arm(sx, y, root, tip, pad, nrm)
        out.append(put(box("yoke", V((0, y, root[1] + .006)), (.128, .040, .022), bevel=.004, segs=1), "frame"))
    return out
def cable(end, sag=.03, r=.0075):
    """umbilical from the connector on the rack's outer face (x .10, y .26, z .065) to the weapon"""
    p0 = V((.098, .26, .065)); p3 = V(end); p1 = p0 + V((.055, -.01, -.005)); p2 = p3 + V((.05, .03, .02)); path = []
    for i in range(9):
        t = i/8; q = p0*(1 - t)**3 + p1*3*t*(1 - t)**2 + p2*3*t*t*(1 - t) + p3*t**3; path.append(q - V((0, 0, sag*math.sin(math.pi*t))))
    o = put(tube_path("cable", path, r, seg=7), "cable"); smooth(o, 60); return [o, put(cylinder("plug", p0 - V((.004, 0, 0)), p0 + V((.024, 0, 0)), .0165, seg=10), "steel"), put(cylinder("plug2", p3 - V((.004, 0, 0)), p3 + V((.018, .006, .006)), .0135, seg=10), "steel")]
def label(c, size): return put(box("label", V(c), size), "label")

def lynchpin(): return braces((.108, -.139), (.868, .496), .030) + cable((.075, .10, -.088)) + [put(box("lug", V((0, y, .0)), (.034, .05, .07), bevel=.005, segs=1), "steel") for y in (-.178, .178)]
def kingpin(): return braces((.112, -.202), (.707, .707), .040, ys=(-.205, .225)) + cable((.052, .08, -.075))
def gunpod():
    d = USE["gun_12.7mm_pod"][1]; out = braces((.078, -.018 - d), (0, 1), .016, root=(.058, .020))
    for y in (-.178, .178): out.append(put(box("saddle", V((0, y, -.010)), (.072, .075, .036), bevel=.005, segs=1), "steel"))
    out.append(put(box("feedcover", V((0, 0, -.012)), (.050, .20, .030), bevel=.006, segs=1), "frame")); return out + cable((.095, .05, -.036))
def cannon():
    # 20 mm pod: wide and flat on top, so it needs a spacer beam to clear the pylon tube, and wide braces against its recoil
    d = USE["gun_20mm_pod"][1]; out = [put(box("beam", V((0, 0, -d/2 + .002)), (.076, .52, d + .002), bevel=.006, segs=1), "frame")] + braces((.128, -.007 - d), (.12, 1), .024, root=(.058, .016), ys=(-.225, .245))
    for y in (-.178, .178):
        out.append(put(box("lug", V((0, y, -.020)), (.094, .070, .052), bevel=.006, segs=1), "steel")); out += [hexbolt((sx*.047, y + q, -.020), (sx, 0, 0), .009, .007) for sx in (-1, 1) for q in (-.018, .018)]
    for y in (-.235, .235): out.append(put(box("stop", V((0, y, -d + .008)), (.110, .030, .016), bevel=.004, segs=1), "steel"))          # recoil stops front and back
    return out + cable((.150, .04, -d - .008), sag=.0) + [label((.0385, .06, -.026), (.0015, .045, .018))]
def ecm(): return braces((.0905, -.040 - USE["ECMPod1"][1]), (.95, .30), .026, root=(.058, .018)) + cable((.062, .06, -.022), sag=.0) + [put(box("saddle", V((0, 0, -.008)), (.070, .46, .026), bevel=.005, segs=1), "frame")] + [put(box("lug", V((0, y, -.006)), (.084, .050, .034), bevel=.005, segs=1), "steel") for y in (-.178, .178)]
def across(name, pts, y0, y1, m, bevel=.003):
    """flat plate: outline in the x-z plane, from y0 to y1"""
    o = plate(name, [(x, z) for x, z in pts], y0, y1, bevel); o.data.transform(Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); o.data.flip_normals(); return put(o, m)
def outrigger():
    # four-missile rack: hung under our rack it would sit on the skid, so it is bolted to the rack's outer side and rides 12 cm higher
    out = []
    for y in (-.155, .145): out.append(across("gusset", [(-.055, -.003), (-.055, -.020), (.075, -.045), (.1290, -.045), (.1290, .118), (.066, .118), (.066, -.003)], y - .013, y + .013, "frame")); out += [hexbolt((x, y, -.016 - .19*max(0, x + .055)), (0, 0, -1), .009, .008) for x in (-.035, .040)]
    out.append(put(box("spacer", V((.097, -.005, .068)), (.062, .22, .080), bevel=.004, segs=1), "steel")); out.append(put(box("cap", V((.160, 0, .127)), (.180, .42, .014), bevel=.004, segs=1), "frame"))
    for y in (-.18, -.06, .06, .18):
        for x in (.150, .230): out.append(hexbolt((x, y, .133), (0, 0, 1), .010, .009))
    out.append(put(cylinder("plug", V((.094, .26, .065)), V((.131, .26, .065)), .0165, seg=10), "steel")); return out + [label((.165, -.12, .1345), (.05, .022, .0015))]
def endpylon():
    # optional outer pylon: a short tapered arm clamped over the top of the rack; the launch tube hangs from the shoe at its end
    T = TIP; out = []; bm = bmesh.new(); rings = []
    for x, c, h in ((-.060, .300, .056), (.075, .290, .056), (T.x - .035, .200, .046), (T.x + .040, .170, .040)):       # flat-sided wing section, thinner towards the end
        z = .222; rings.append([bm.verts.new((x, y*c, z + k*h)) for y, k in ((.5, 0), (.36, .5), (-.25, .5), (-.5, .08), (-.5, -.08), (-.25, -.5), (.36, -.5))])
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    for a, b in zip(rings, rings[1:]):
        for i in range(7): j = (i + 1) % 7; bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .5], offset=.004, segments=1, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new("arm"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("arm", me); sc.collection.objects.link(o); out.append(vg(put(o, "frame"), "arm"))
    for sx in (-1, 1):                                                              # clamp cheeks down both sides of the rack
        for y in (-.085, .085): out.append(put(box("cheek", V((sx*.0745, y, .160)), (.010, .060, .090), bevel=.003, segs=1), "steel")); out += [hexbolt((sx*.0795, y, z), (sx, 0, 0), .009, .007) for z in (.132, .160)]
    out.append(put(box("saddle", V((0, 0, .190)), (.150, .23, .020), bevel=.004, segs=1), "steel"))
    out.append(vg(put(box("shoe", V((T.x, 0, .268)), (.074, .46, .046), bevel=.012, segs=2), "frame"), "tip"))
    for y in (-.17, .17):
        out.append(vg(put(box("clamp", V((T.x, y, .247)), (.090, .055, .022), bevel=.004, segs=1), "steel"), "tip")); out += [vg(hexbolt((T.x + sx*.037, y, .268), (sx, 0, 0), .010, .008), "tip") for sx in (-1, 1)]
    for x, y in ((.02, -.10), (.02, .08), (.14, -.09), (.14, .07), (.26, -.07), (.26, .06)): out.append(vg(hexbolt((x, y, .247 - .010*max(0, x - .075)/.32), (0, 0, 1), .007, .004), "skin%.2f" % x))
    p = [V((.365, .062, .205)), V((.362, .085, .172)), V((.368, .120, .148)), V((.380, .150, .140)), V((.396, .165, .146))]; c = put(tube_path("cable", p, .0065, seg=7), "cable"); vg(c, "cable"); smooth(c, 60)
    return out + [c, vg(put(cylinder("plug", p[0] + V((0, 0, .01)), p[0] - V((0, 0, .012)), .012, seg=10), "steel"), "cable"), vg(put(cylinder("plug2", p[-1] - V((.012, 0, 0)), p[-1] + V((.012, 0, -.004)), .011, seg=10), "steel"), "cable")]
def stinger():
    d = USE["IRMS1_double"][1]; z0 = -d; out = []
    web = [(-.235, .006), (.235, .006), (.275, z0 + .050), (.275, z0 + .022), (-.275, z0 + .022), (-.275, z0 + .050)]
    for sx in (-1, 1): out.append(put(plate("web", web, sx*.030, sx*.040), "frame"))                        # two side webs ...
    for y in (-.215, -.075, .075, .215): out.append(put(box("rib", V((0, y, (z0 + .02)/2)), (.062, .012, d - .024), bevel=0), "frame"))   # ... with ribs between them
    for y in (-.145, 0, .145):
        for sx in (-1, 1): out.append(put(cylinder("hole", V((sx*.0395, y, z0/2 + .012)), V((sx*.0415, y, z0/2 + .012)), .026, seg=16), "rubber")); out.append(put(cylinder("ring", V((sx*.0395, y, z0/2 + .012)), V((sx*.0445, y, z0/2 + .012)), .033, .031, seg=16, caps=False), "frame"))
    out.append(put(box("cap", V((0, 0, .004)), (.100, .48, .014), bevel=.004, segs=1), "steel"))
    # spreader plate carrying the two launch tubes, gussets from the webs
    out.append(put(box("spreader", V((0, 0, z0 + .013)), (.300, .50, .020), bevel=.005, segs=1), "frame"))
    for sx in (-1, 1):
        for y in (-.20, 0, .20):
            g = plate("gus", [(sx*.040, z0 + .022), (sx*.120, z0 + .022), (sx*.040, z0 + .085)], -.005, .005, 0); g.matrix_world = Matrix.Translation((0, y, 0)) @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); g.data.transform(g.matrix_world); g.matrix_world = Matrix(); g.data.flip_normals(); out.append(put(g, "frame"))
        for y in (-.215, -.09, .09, .215): out.append(hexbolt((sx*.133, y, z0 + .022), (0, 0, 1)))
        for y in (-.18, .18): out.append(put(box("clamp", V((sx*.080, y, z0 + .001)), (.060, .055, .022), bevel=.004, segs=1), "steel"))
    out.append(put(cylinder("bottle", V((0, -.33, z0 + .048)), V((0, -.12, z0 + .048)), .026, seg=14), "steel"))                     # coolant bottle for the seekers
    return out + cable((.115, .12, z0 + .026), sag=.0) + [label((.0412, .185, z0/2 + .03), (.0015, .045, .022))]
def launcher():
    d = USE["AGM1_double_compact"][1]; out = [put(box("shoe", V((0, 0, -d/2)), (.062, .50, d + .006), bevel=.005, segs=1), "frame")]
    for y in (-.178, .178): out.append(put(box("lug", V((0, y, -.006)), (.082, .046, .032), bevel=.005, segs=1), "steel")); out += [hexbolt((sx*.041, y, -.006), (sx, 0, 0), .010, .007) for sx in (-1, 1)]
    return out + braces((.030, -.034), (.45, .9), .018, root=(.056, .018), ys=(-.225, .245)) + cable((.115, .02, -.150), sag=.0)
def flat(d, w, l, bolts, end):
    out = [put(box("plate", V((0, 0, -d/2)), (w, l, d - .004), bevel=.006, segs=1), "frame"), put(box("pad", V((0, 0, -.003)), (.118, l*.86, .018), bevel=.004, segs=1), "steel")]
    for y in np.linspace(-l/2 + .035, l/2 - .035, bolts):
        for sx in (-1, 1): out.append(hexbolt((sx*(w/2 - .020), y, -.003), (0, 0, 1), .010, .009))
    return out + cable(end, sag=.0)
def quad(): return flat(USE["ATGM1_quad"][1], .176, .500, 5, (.075, .10, -.016))

def grips(x, z, w, ys, h=.034):
    """steel blocks that close round the top of a missile's own pylon"""
    out = []
    for y in ys: out.append(put(box("grip", V((x, y, z)), (w, .070, h), bevel=.005, segs=1), "steel")); out += [hexbolt((x + sx*w/2, y + q, z), (sx, 0, 0), .009, .007) for sx in (-1, 1) for q in (-.020, .020)]
    return out
def rail():
    # one long missile on its own pylon
    d = USE["AAM1_single"][1]; out = [put(box("shoe", V((0, .02, -d/2)), (.066, .72, d + .004), bevel=.005, segs=1), "frame")]
    return out + grips(0, -d - .004, .092, (-.265, .02, .305)) + braces((.030, -.044), (.45, .9), .016, root=(.056, .018), ys=(-.12, .16)) + cable((.040, .10, -.030), sag=.0)
def heavy():
    # 250 kg missile: a long beam 10 cm outboard of the rack's middle, so its big fins stay clear of the pylon tube and the skid
    d, X = USE["AGM_heavy_single"][1], OUT["AGM_heavy_single"]; out = [put(box("saddle", V((.045, .01, -.014)), (.210, .60, .024), bevel=.005, segs=1), "frame"), put(box("beam", V((X, .01, -.024 - (d - .024)/2)), (.080, .98, d - .018), bevel=.006, segs=1), "frame")]
    for y in (-.20, -.02, .22): out.append(across("gus", [(-.050, -.024), (X - .038, -.024), (X - .038, -d + .010)], y - .006, y + .006, "frame", 0))
    for y in np.linspace(-.24, .26, 5): out += [hexbolt((x, y, -.003), (0, 0, 1), .010, .009) for x in (.084, .130)]
    return out + grips(X, -d - .002, .112, (-.37, -.13, .15, .39), .038) + cable((X + .038, .10, -.045), sag=.0) + [label((X + .0405, -.26, -.045), (.0015, .05, .020))]
def wide():
    # two four-tube AT-145 launchers side by side: a wide plate, hung from the rack and braced from its outer side
    d = USE["Kiowa_ATGM1_octo"][1]; out = [put(box("plate", V((.190, 0, -.019)), (.560, .50, .026), bevel=.006, segs=1), "frame"), put(box("pad", V((0, 0, -.003)), (.118, .43, .018), bevel=.004, segs=1), "steel")]
    for y in (-.155, .145): out.append(across("gusset", [(.066, -.008), (.066, .078), (.110, .078), (.455, .004), (.455, -.008)], y - .012, y + .012, "frame")); out.append(put(box("foot", V((.275, y, -.003)), (.340, .062, .010), bevel=.003, segs=1), "steel")); out += [hexbolt((x, y + q, .002), (0, 0, 1), .008, .007) for x in (.16, .28, .40) for q in (-.022, .022)]
    for y in np.linspace(-.215, .215, 4): out += [hexbolt((x, y, -.006), (0, 0, 1), .010, .009) for x in (-.072, .450)]
    out.append(put(box("tie", V((.300, -.005, .012)), (.040, .29, .030), bevel=.004, segs=1), "frame")); return out + cable((.140, .20, -.004), sag=.0) + [label((.40, 0, -.0052), (.06, .025, .0015))]
def twinrail():
    # two IRM-S2 on slim rails, 24 cm apart (the game's own double rack is 94 cm wide)
    d = USE["Kiowa_AAM3_double"][1]; out = [put(box("neck", V((0, .02, -.022)), (.096, .50, .044), bevel=.005, segs=1), "frame"), put(box("plate", V((0, .02, -.053)), (.300, .56, .024), bevel=.006, segs=1), "frame")]
    for sx in (-1, 1):
        r = plate("rail", [(-.60, -.066), (.60, -.066), (.72, -.098), (.72, -.116), (-.66, -.116), (-.66, -.084)], sx*.120 - .017, sx*.120 + .017, .003); out.append(put(r, "steel"))
        for y in (-.20, .02, .24): out += [hexbolt((sx*.120 + q, y, -.041), (0, 0, 1), .008, .007) for q in (-.015, .015)]
        for y in (-.42, .44): out.append(put(box("shoe", V((sx*.120, y, -.112)), (.046, .070, .012), bevel=.003, segs=1), "bolt"))
    return out + cable((.105, .12, -.041), sag=.0) + [label((.0, .3005, -.053), (.05, .0015, .016))]

# flare bucket, fixed to the rear fuselage (part of the airframe, not a loadout item; it only shares this texture sheet). Shape from the M-130 on a CH-47F:
# square-celled block of 2 x 4 flares on a tapered shoe, bolted flange behind the mouth, cable into the skin, and the UH-60J's deflector lip.
FLARE_AT = V((0.335, -1.70, 0.905)); FLARE_DIR = V((.72, -.10, -.69)).normalized(); FLARE_W = .118       # point on the right-hand skin, firing direction, how far out the mouth sits
def flarebucket():
    p, wall, W1 = .036, .0025, FLARE_W; U, H = 2*p + .005, p + .005; out = []
    def tub(name, rings, m, bevel=0):                                              # closed box through rectangles (half length, half height, how far out)
        bm = bmesh.new(); r = [[bm.verts.new((sx*a, sy*b, w)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, w in rings]
        for a, b in zip(r, r[1:]):
            for i in range(4): j = (i + 1) % 4; bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(r[0][::-1]); bm.faces.new(r[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return put(o, m)
    out.append(tub("shoe", [(U + .026, H + .030, -.060), (U + .012, H + .010, .030)], "frame"))
    # block with eight open cells: walls, then the mouth as a grid of strips, each cell a short well with the flare's end cap at the bottom
    bm = bmesh.new(); lay = lambda x, y, w: bm.verts.new((x, y, w)); q = lambda *v: bm.faces.new(v)
    a = [lay(sx*U, sy*H, .028) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; xs = [-U] + [e for i in range(4) for e in (-2*p + i*p + wall, -2*p + (i + 1)*p - wall)] + [U]; ys = [-H] + [e for i in range(2) for e in (-p + i*p + wall, -p + (i + 1)*p - wall)] + [H]
    g = [[lay(x, y, W1) for x in xs] for y in ys]; caps = []
    for j in range(5):
        for i in range(9):
            c = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
            if i % 2 and j % 2:
                d = [lay(v.co.x, v.co.y, W1 - .024) for v in c]; caps.append(q(*d))
                for k in range(4): n = (k + 1) % 4; q(c[k], c[n], d[n], d[k])
            else: q(*c)
    q(a[0], a[1], *g[0][::-1]); q(a[2], a[3], *g[5]); q(a[1], a[2], *[r[-1] for r in g[::-1]]); q(a[3], a[0], *[r[0] for r in g])
    me = bpy.data.meshes.new("block"); bm.faces.index_update(); ci = [f_.index for f_ in caps]; bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("block", me); sc.collection.objects.link(o); put(o, "frame"); o.data.materials.append(MAT["cap"])
    for i in ci: o.data.polygons[i].material_index = 1
    out.append(o)
    out.append(put(box("flange", V((-.004, 0, .088)), (2*U + .052, 2*H + .036, .006)), "frame"))
    for sx in (-1, 1):
        for sy in (-1, 1): out.append(hexbolt((sx*(U + .013) - .004, sy*(H + .009), .091), (0, 0, 1), .0065, .005))
    out.append(put(box("lip", V((0, H + .0015, .112)), (2*U + .010, .003, .058)), "frame"))                                                # keeps the burning flares off the boom
    for x in (-.040, .040): out.append(put(box("latch", V((x, -H - .003, .060)), (.016, .006, .030)), "steel"))
    c = put(tube_path("cable", [V((-U + .004, .004, .056)), V((-U - .034, .006, .058)), V((-U - .055, .012, .034)), V((-U - .058, .018, -.008)), V((-U - .050, .022, -.055)), V((-U - .036, .024, -.105))], .0062, seg=6), "cable"); smooth(c, 60); out += [c, put(cylinder("plug", V((-U + .002, .004, .056)), V((-U - .016, .005, .057)), .0105, seg=8), "steel")]
    d = FLARE_DIR; u = (V((0, 1, 0)) - d*d.y).normalized(); v = d.cross(u); M = Matrix((u, v, d)).transposed().to_4x4()
    for o in out: o.data.transform(M @ o.matrix_basis); o.matrix_basis = Matrix()
    return out

kinds = [k for k in dict.fromkeys(u[0] for u in USE.values())] + ["endpylon", "flarebucket"]; right = []
for k in kinds:
    ps = globals()[k](); o = join("adapter_%s_R" % k, ps); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); bpy.ops.object.select_all(action='DESELECT'); smooth(o, 40); right.append(o)
    print("ADAPTER", k, sum(len(p.vertices) - 2 for p in o.data.polygons), "tris")
# The end arm as fitted: its shoe is rolled 90 degrees, so the store lies on the OUTBOARD side of it instead of hanging below, on a short bracket
# just long enough for the store to pass outside the box of the four-missile Eyeball rack. Parts are told apart by vertex group.
NEWTIP = V((0.25, 0.0, 0.222)); OX, NX, NZ = (-.060, .075, .425, .500), (-.060, .075, .195, .222), (0, 0, 0, 0)          # flat; NZ lifts the outer end if it ever has to rise
def bent(x): return float(np.interp(x, OX, NX)), float(np.interp(x, OX, NZ))
for o in right:
    if o.name.startswith("adapter_endpylon"):
        gn = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            g = next((gn[q.group] for q in v.groups), "")
            if g == "arm": x, dz = bent(v.co.x); v.co.x = x; v.co.z += dz
            elif g.startswith("skin"):                                               # bolts on the arm's top: moved whole, tilted with it
                cx = float(g[4:]); cz = .247 - .010*max(0, cx - .075)/.32; nx, dz = bent(cx); t = math.atan2(bent(cx + .005)[1] - bent(cx - .005)[1], bent(cx + .005)[0] - bent(cx - .005)[0]); q = Matrix.Rotation(-t, 3, "Y") @ (v.co - V((cx, v.co.y, cz))); v.co = V((nx + q.x, v.co.y, cz + dz + q.z))
            elif g in ("tip", "cable"):
                d = v.co - TIP; w = min(1, max(0, (.165 - v.co.y)/.103)) if g == "cable" else 0; v.co = NEWTIP + V((-d.z - .055*w, d.y, d.x + .055*w))
        o.vertex_groups.clear(); o.data.update()
TIP = NEWTIP
# one shared 1024 sheet
bpy.ops.object.select_all(action='DESELECT')
for o in right: o.select_set(True); (o.data.uv_layers.new(name="UVMap") if not o.data.uv_layers else None)
bpy.context.view_layer.objects.active = right[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.003, area_weight=.2, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.003); bpy.ops.object.mode_set(mode='OBJECT')
if BAKE:
    S = 1024; r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; r.threads_mode = 'FIXED'; r.threads = 8; sc.cycles.use_denoising = False
    for i, o in enumerate(right): o.location.x = i*1.5                                  # apart, so they do not shade each other
    imgs = {}
    def pas(name, samples, what):
        im = bpy.data.images.new(name, S, S, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; imgs[name] = im
        for n, (c, m, s, wc, wa) in PAINT.items():
            t = MAT[n].node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; out = N('ShaderNodeOutputMaterial'); img = N('ShaderNodeTexImage'); img.image = im; t.nodes.active = img
            if what == 'normal':
                b = N('ShaderNodeBevel'); b.inputs[0].default_value = .0025; b.samples = 8; no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 260; bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .05 if n in ('frame', 'steel') else .02; bp.inputs['Distance'].default_value = .001
                L(no.outputs[0], bp.inputs['Height']); L(b.outputs[0], bp.inputs['Normal']); d = N('ShaderNodeBsdfDiffuse'); L(bp.outputs[0], d.inputs['Normal']); L(d.outputs[0], out.inputs[0]); continue
            e = N('ShaderNodeEmission'); L(e.outputs[0], out.inputs[0]); src = N('ShaderNodeMath'); src.operation = 'ADD'
            if what == 'ao': a = N('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .05; a.samples = 16; L(a.outputs['AO'], e.inputs[0])
            if what == 'edge':                                                       # 1 where the rounded normal leaves the flat one = worn edges
                b = N('ShaderNodeBevel'); b.inputs[0].default_value = .0035; b.samples = 12; g = N('ShaderNodeNewGeometry'); dp = N('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; L(b.outputs[0], dp.inputs[0]); L(g.outputs['True Normal'], dp.inputs[1]); L(dp.outputs['Value'], e.inputs[0])
            if what == 'noise':
                g = N('ShaderNodeTexCoord'); cx = N('ShaderNodeCombineXYZ')
                for k_, sc_ in enumerate((9, 55, 240)): no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = sc_; no.inputs['Detail'].default_value = 4; L(g.outputs['Object'], no.inputs['Vector']); L(no.outputs[0], cx.inputs[k_])
                L(cx.outputs[0], e.inputs[0])
            if what == 'depth':                                                      # how far out along the firing direction, and which object
                g = N('ShaderNodeTexCoord'); dp = N('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; dp.inputs[1].default_value = FLARE_DIR; L(g.outputs['Object'], dp.inputs[0]); oi = N('ShaderNodeObjectInfo'); cx = N('ShaderNodeCombineXYZ'); L(dp.outputs['Value'], cx.inputs[0]); L(oi.outputs['Object Index'], cx.inputs[1]); L(cx.outputs[0], e.inputs[0])
            if what == 'id': e.inputs[0].default_value = (list(PAINT).index(n)/8, 1, 0, 1)
        sc.cycles.samples = samples; bpy.ops.object.bake(type='NORMAL' if what == 'normal' else 'EMIT', margin=6 if what != 'id' else 6, use_clear=True)
        a = np.empty(S*S*4, np.float32); im.pixels.foreach_get(a); return a.reshape(S, S, 4)
    for o in right: o.pass_index = 1 if o.name.startswith('adapter_flarebucket') else 0
    dep = pas("dep", 1, 'depth')
    ident = pas("id", 1, 'id'); ao = pas("ao", 12, 'ao')[..., 0]; edge = 1 - pas("edge", 12, 'edge')[..., 0]; no = pas("noise", 1, 'noise')[..., :3]; nr = pas("nrm", 12, 'normal')[..., :3]
    idx = np.rint(ident[..., 0]*8).astype(int).clip(0, len(PAINT) - 1); P = list(PAINT.values())
    col = np.array([lin(p[0]) for p in P], np.float32)[idx]; wc = np.array([lin(p[3]) for p in P], np.float32)[idx]; mt = np.array([p[1] for p in P], np.float32)[idx]; sm = np.array([p[2] for p in P], np.float32)[idx]; wa = np.array([p[4] for p in P], np.float32)[idx]
    n0, n1, n2 = no[..., 0], no[..., 1], no[..., 2]; worn = np.clip((edge*3.2 - .10)*(.35 + 1.6*np.clip(n1 - .38, 0, 1)*2), 0, 1) * wa; chip = np.clip((n2*.5 + n1*.5 - .62)*16, 0, 1)*wa*.35; worn = np.maximum(worn, chip)
    grime = np.clip((1 - ao)*1.1 + (n0 - .5)*.5, 0, 1)
    col = col*(.86 + .28*n0)[..., None]; col = col*(1 - worn[..., None]) + wc*worn[..., None]; col = col*(1 - .62*grime[..., None]) + np.array(lin("1b1913"), np.float32)*.25*grime[..., None]
    mt = np.clip(mt + worn*.5, 0, 1)*(1 - .5*grime); sm = np.clip(sm + worn*.12 - .16*grime + (n1 - .5)*.10, .05, .8)
    burnt = np.clip((dep[..., 0] - .072)/.040, 0, 1)*(dep[..., 1] > .5)*np.clip(.35 + 1.1*n1*.6 + (n0 - .5)*.8, 0, 1); isc = idx == list(PAINT).index("cap"); burnt = np.maximum(burnt*np.where(isc, .55, .92), (isc & (dep[..., 1] > .5))*np.clip((n1 - .40)*3, 0, .8))      # powder soot on the flare bucket's mouth
    col = col*(1 - .9*burnt[..., None]) + np.array((.010, .009, .008), np.float32)*.9*burnt[..., None]; mt = mt*(1 - .8*burnt); sm = np.clip(sm*(1 - .55*burnt), .05, .8)
    srgb = np.where(col <= .0031308, col*12.92, 1.055*np.clip(col, 1e-6, 1)**(1/2.4) - .055)
    def save(a, n):
        im = bpy.data.images.new("o_" + n, S, S, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(W, "tex", n + ".png"); im.file_format = 'PNG'; im.save()
    one = np.ones((S, S, 1), np.float32); save(np.concatenate([srgb, one], 2), "pylons_base"); save(np.stack([mt, mt, mt, sm], 2), "pylons_metal"); save(np.concatenate([nr, one], 2), "pylons_normal")
    print("BAKED fill", round(float((ident[..., 1] > .5).mean()), 2), "edge", round(float(edge.mean()), 3), "ao", round(float(ao[ident[..., 1] > .5].mean()), 2))
    for o in right: o.location.x = 0
# one material, left-hand copies share the texture
fin = bpy.data.materials.new("Kiowa_Pylons"); fin.use_nodes = True; allobs = list(right)
for o in right:
    o.data.materials.clear(); o.data.materials.append(fin)
    for p in o.data.polygons: p.material_index = 0
for o in list(right):
    c = o.copy(); c.data = o.data.copy(); c.name = o.name[:-1] + "L"; c.data.name = c.name; sc.collection.objects.link(c); c.data.transform(Matrix.Scale(-1, 4, V((1, 0, 0)))); c.data.flip_normals(); allobs.append(c)
nt = fin.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
if os.path.exists(os.path.join(W, "tex", "pylons_base.png")):
    for f, sock, cs in (("base", 'Base Color', 'sRGB'), ("metal", 'Metallic', 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(W, "tex", "pylons_%s.png" % f)); t.image.colorspace_settings.name = cs; nt.links.new(t.outputs[0], b.inputs[sock])
        if f == "metal": iv = nt.nodes.new('ShaderNodeInvert'); nt.links.new(t.outputs[1], iv.inputs[1]); nt.links.new(iv.outputs[0], b.inputs['Roughness'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(W, "tex", "pylons_normal.png")); t.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
for o in bpy.context.selected_objects: o.select_set(False)
for o in allobs: o.select_set(True)
bpy.context.view_layer.objects.active = allobs[0]; bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=os.path.join(W, "Kiowa_Pylons.fbx"), use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', bake_space_transform=True, apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', add_leaf_bones=False, use_mesh_modifiers=True, use_custom_props=False, path_mode='STRIP')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, "kiowa_pylons.blend"))
json.dump({"mounts": [{"mount": m, "adapter": a, "drop": d, "out": OUT.get(m, 0.0), "shape": SHAPE.get(m, m)} for m, (a, d) in USE.items()], "tip": list(TIP), "tipRoll": 90, "flareAt": list(FLARE_AT), "flareDir": list(FLARE_DIR), "flareMouth": FLARE_W}, open(os.path.join(W, "kiowa_pylons.json"), "w"), indent=1)
assert all(o.matrix_world == Matrix() for o in allobs)
print("OK", len(allobs), "objects")
