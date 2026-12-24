# The painted Kiowa carrying weapons: blender -b -P karmed.py -- <workdir> <livery> <out prefix> <view,view..> [--draft]
# KARM="left main,right main,end store" picks other weapons, e.g. AGM1_double_compact,AGM1_double_compact,AGM1_single. Default:
# Left: ECM pod. Right: Eyeball Mk.II x4. IRM-S1 tube on both end pylons. Views and their numbered notes are in VIEWS; note positions go to <out>_<view>.json
import bpy, os, sys, math, json
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; W, LIVERY, OUTP, WANT = A[0], A[1], A[2], A[3].split(","); DRAFT = "--draft" in A; DOORS = "--doors" in A
HERE = r"C:\Users\user\Desktop\KiowaMod\blender"; P2D = r"C:\Users\user\Desktop\BlueprinterEditor_035\Blueprinter-Editor-0.35\Assets\Blueprinter\_donotship\Texture2D"
sys.argv = ["b", "--", W, os.path.join(W, "texprev"), LIVERY, "--sun=42,60", "--glass=0.5"]
exec(compile(open(os.path.join(HERE, "kpaintprev.py")).read(), "kpaintprev", "exec"))
J = json.load(open(os.path.join(W, "kiowa_pylons.json"))); USE = {m["mount"]: m for m in J["mounts"]}; TIP = Vector(J["tip"]); HP = {"R": Vector((1.16, .36, .93)), "L": Vector((-1.16, .36, .93))}
ML, MR, *END = os.environ.get("KARM", "ECMPod1,Kiowa_AGM_scanner1_quad,IRMS1_single").split(","); END = {"L": END[0], "R": END[-1]}      # one end store for both sides, or left,right; empty = no end pylon
MATS = {}
for l_ in open(os.path.join(W, "mounts", "tex", "materials.txt")):
    if l_.startswith("MAT "): cur = MATS.setdefault(l_[4:].split(" shader ")[0], {})
    elif "=" in l_: a_, b_ = l_.split(" = "); cur[a_.strip()] = os.path.basename(b_.strip()).replace("_PLACEHOLDER.png", "")
T = lambda n: os.path.join(P2D, n + "_PLACEHOLDER")
def weapon(n, at, roll=0):
    old = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=os.path.join(W, "mounts", "tex", n + ".obj"), forward_axis='Y', up_axis='Z'); new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(roll), 4, "Y") @ o.matrix_world; o["wpn"] = n
        for i, s in enumerate(o.material_slots):
            b = s.material.name.split(".")[0]; m = bpy.data.materials.get("W_" + b)
            if m is None and b == "Glass_Missile":
                m = bpy.data.materials.new("W_" + b); pbr(m, None, None, None, None, flat=(.012, .014, .018)); p = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = .06; p.inputs["Metallic"].default_value = 0
            elif m is None and b == "Weapons1":
                m = bpy.data.materials.new("W_" + b); pbr(m, T("weapons1_AlbedoTransparency"), T("weapons1_MetallicSmoothness"), T("weapons1_Normal"), T("weapons1_AO"))
            elif m is None:
                q = MATS[b]; g = lambda *ks: next((T(q[k]) for k in ks if k in q), None)
                m = bpy.data.materials.new("W_" + b); pbr(m, g("_BaseMap", "_BaseColor", "_MainTex"), g("_MetallicGlossMap", "_Metallic"), g("_BumpMap", "_Normal"), g("_OcclusionMap", "_AO"))
            s.material = m
    return new
ads = ["adapter_%s_L" % USE[ML]["adapter"], "adapter_%s_R" % USE[MR]["adapter"], "adapter_endpylon_L", "adapter_endpylon_R"]
with bpy.data.libraries.load(os.path.join(W, "kiowa_pylons.blend")) as (src, dst): dst.objects = list(ads)
pm = bpy.data.materials.new("PYL"); pbr(pm, "pylons_base", "pylons_metal", "pylons_normal", None)
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); fill.data.energy = 1.1; fill.data.angle = .6; fill.data.use_shadow = False; fill.rotation_euler = Vector((-.8, .6, .35)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(fill)
AD = {}
for n, o in zip(ads, dst.objects):
    sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(HP[n[-1]]) @ o.matrix_world; o.hide_render = False; AD[n] = o
    for s in o.material_slots: s.material = pm
def seat(m, s): u = USE[m]; return HP[s] + Vector(((1 if s == "R" else -1)*u["out"], 0, -u["drop"]))
ecm = weapon(ML, seat(ML, "L")); eye = weapon(MR, seat(MR, "R"))
tubes = {s: [] if not END[s] else weapon(END[s], HP[s] + Vector(((1 if s == "R" else -1)*TIP.x, TIP.y, TIP.z)), (-1 if s == "R" else 1)*J.get("tipRoll", 0)) for s in "RL"}
R, L = HP["R"], HP["L"]; r = lambda x, y, z: R + Vector((x, y, z)); l = lambda x, y, z: L + Vector((-x, y, z))
#        camera, aim, lens, hide, notes [(world point, text)]
VIEWS = {
 "q_right": ((6.6, 8.2, 2.5), (0.1, -1.1, 1.75), 42, [], []),
 "q_left": ((-6.6, 8.2, 2.5), (-0.1, -1.1, 1.75), 42, [], []),
 "q_high": ((7.4, 6.4, 5.6), (0.2, -0.9, 1.55), 40, [], []),
 "q_rear": ((-7.6, -8.6, 3.4), (0, -1.9, 1.6), 42, [], []),
 "end": ((4.3, 3.1, 1.75), (1.25, .1, 1.0), 45, [], []),
 "low": ((3.1, 3.0, 1.0), (1.3, .15, .80), 58, [], []),
 "show": ((4.75, 4.30, 1.45), (1.35, .50, .86), 57, [], []),
 "tipf": ((2.6, 3.6, 1.55), (1.42, .3, 1.02), 62, [], []),
 "tipu": ((2.75, -1.7, 1.75), (1.42, .1, 1.08), 50, ["tubes"], []),
 "face": ((0.0, 40.0, 2.35), (0, 0, 2.0), 285, [], []),
 "front": ((0.0, 11.5, 1.9), (0, 0, 2.15), 50, [], []),
 "c_arm": ((3.05, 1.75, 2.35), r(.24, .02, .19), 58, [], [
    (r(.20, .02, .247), "Tapered wing-section arm"), (r(.0, .115, .190), "Saddle plate on the rack spine"), (r(.075, .085, .150), "Clamp cheeks, bolted both sides"),
    (r(.46, .0, .291), "Shoe the tube hangs from"), (r(.497, .17, .268), "Shoe bolts"), (r(.26, .06, .247), "Flush bolt rows")]),
 "c_under": ((2.75, 1.65, .72), r(.25, .02, .17), 56, ["tubes", "eye", "outrigger"], [
    (r(.46, .17, .240), "Tube clamps, front and rear"), (r(.380, .150, .136), "Firing cable, with plugs"), (r(.075, .085, .145), "Clamp cheeks gripping the rack"), (r(.20, .08, .200), "Arm tapers toward the tip"),]),
 "c_eye": ((2.75, -1.55, 1.85), r(.16, -.02, -.12), 50, ["tubes", "endpylon"], [
    (r(.160, .0, .134), "Cap plate bolted to the beam"), (r(.19, -.45, -.03), "Vanilla AGM-48 x4 rack"), (r(.364, -.35, -.216), "Eyeball Mk.II on every rail")]),
 "c_gus": ((2.45, 1.75, .72), r(.10, .0, .04), 66, ["tubes", "endpylon", "eye"], [
    (r(.10, .158, .10), "Gusset plates, front and rear"), (r(.02, .145, -.035), "Gusset bolts under the rack"), (r(.128, .02, .06), "Steel spacer block"), (r(.12, .26, .065), "Electrical plug"), (r(.22, .20, .127), "Cap plate over the beam")]),
 "c_ecm": ((-2.55, 1.85, 1.10), l(.02, .03, -.10), 52, ["tubes", "endpylon"], [
    (l(.042, -.165, -.014), "Shoe with steel lugs"), (l(.088, .13, -.055), "Sway braces with pads"), (l(.085, .06, .02), "Power cable to the rack"), (l(.08, .30, -.28), "Vanilla ECM pod")]),
}
if DRAFT: sc.render.resolution_x, sc.render.resolution_y = 760, 480; sc.cycles.samples = 8
else: sc.render.resolution_x, sc.render.resolution_y = 1600, 1010; sc.cycles.samples = 24
for s in "LR": AD["adapter_endpylon_" + s].hide_render = not END[s]
if "face" in WANT: sc.render.resolution_x = sc.render.resolution_y = 560 if DRAFT else 1100
sc.render.threads = 4
from bpy_extras.object_utils import world_to_camera_view
G = {"tubes": tubes["R"] + tubes["L"], "eye": eye, "ecm": ecm, "outrigger": [AD[ads[1]]], "endpylon": [AD["adapter_endpylon_R"], AD["adapter_endpylon_L"]]}
if DOORS:                                                            # nearest the open doors come to the end stores over their whole swing
    import kext; from mathutils.kdtree import KDTree
    bpy.context.view_layer.update()
    for s_, sx, what, obs in (("R", 1, "end store", tubes["R"]), ("R", 1, "main " + MR, eye), ("L", -1, "end store", tubes["L"]), ("L", -1, "main " + ML, ecm)):
        if not obs: continue
        vs = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]; kd = KDTree(len(vs)); [kd.insert(q, i) for i, q in enumerate(vs)]; kd.balance(); p0, p1 = kext.door_hinge(sx, 0), kext.door_hinge(sx, 1); T0 = Matrix.Translation(p0)
        ds = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("door_" + s_) and not o.name.endswith("_col") for v in o.data.vertices]
        best = min((min(kd.find(T0 @ Matrix.Rotation(math.radians(a*sx), 4, p1 - p0) @ T0.inverted() @ q)[2] for q in ds[::3]), a) for a in range(0, 76, 5)); print("DOOR", s_, what, "nearest %.2f m at %d deg open" % best)
blades = [o for o in bpy.data.objects if o.name.startswith("blade_seg") and not o.hide_render]; rest = [(o, o.matrix_world.copy()) for o in blades]
for v in WANT:
    for o, m in rest: o.matrix_world = Matrix.Rotation(math.radians({"q_high": 38, "front": 20, "face": 20}.get(v, 0)), 4, "Z") @ m
    p, t, lens, hide, notes = VIEWS[v]; cam = look_cam("cam_" + v, tuple(p), tuple(t), lens)
    for k, os_ in G.items():
        for o in os_: o.hide_render = k in hide or (o.name.startswith("adapter_endpylon") and not END[o.name[-1]])
    render(OUTP + "_" + v + ".png", cam); bpy.context.view_layer.update(); [setattr(o, "hide_viewport", o.hide_render) for o in bpy.data.objects if o.type == "MESH"]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for q, txt in notes:
        c = world_to_camera_view(sc, cam, Vector(q)); d = (Vector(q) - cam.location); hit, loc, *_ , ob, _m = sc.ray_cast(dg, cam.location, d.normalized())
        out.append({"x": c.x, "y": 1 - c.y, "text": txt}); print("NOTE", v, txt, "%.2f %.2f" % (c.x, 1 - c.y), "seen" if hit and (loc - Vector(q)).length < .05 else "covered by %s at %.2f m" % (ob.name if ob else "-", (loc - Vector(q)).length if hit else -1))
    json.dump(out, open(OUTP + "_" + v + ".json", "w"))
print("ARMED DONE")
