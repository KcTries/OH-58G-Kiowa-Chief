# Doors opening as Canopy.Update does it (75 deg at openSpeed 1/s, linear): blender -b -P kdooranim.py -- <workdir> <livery> <outdir> shot first last step
import bpy, os, sys, math, time
from mathutils import Vector, Matrix
A0 = sys.argv[sys.argv.index("--") + 1:]; W, LIV, OUT, SHOT, F0, F1, ST = A0[0], A0[1], A0[2], A0[3], int(A0[4]), int(A0[5]), int(A0[6]); FPS = 60
HERE = r"C:\Users\user\Desktop\KiowaMod\blender"; sys.path.insert(0, HERE); sys.argv = ["b", "--", W, LIV, os.path.join(OUT, "x"), "drF"]
src = open(os.path.join(HERE, "kflareprev.py")).read(); exec(compile(src[:src.index("for v in WANT:")], "kflareprev", "exec"))
import kext
cp = bpy.context.preferences.addons['cycles'].preferences; cp.compute_device_type = 'OPTIX'; cp.get_devices()
for d_ in cp.devices: d_.use = d_.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX'; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.cycles.seed = 0; sc.cycles.use_animated_seed = False
m = bpy.data.materials.get("Kiowa_Rifle")                                          # the game's own rifle texture is not in the project: plain dark metal here
if m: m.use_nodes = True; b_ = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = (.03, .032, .034, 1); b_.inputs['Roughness'].default_value = .55; [m.node_tree.links.remove(l) for l in list(b_.inputs['Base Color'].links)]
D = []
for s_, sx in (("R", 1), ("L", -1)):
    p0, p1 = kext.door_hinge(sx, 0), kext.door_hinge(sx, 1); T = Matrix.Translation(p0)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith("door_" + s_) and not o.name.endswith("_col"): D.append((o, o.matrix_world.copy(), T, p1 - p0, sx))
# camera path: start position, end position, start target, end target, lens
P = {"front": ((6.9, 7.6, 2.7), (5.6, 8.6, 2.5), (0, 0.9, 1.45), (0, 1.0, 1.45), 48), "rear": ((3.9, -1.5, 2.1), (4.4, -0.6, 2.0), (.45, 1.65, 1.22), (.45, 1.7, 1.22), 40)}[SHOT]
N = 3*FPS; START = int(.6*FPS); t0 = time.time(); os.makedirs(OUT, exist_ok=True)
for f in range(F0, min(F1, N) + 1, ST):
    a = max(0.0, min(1.0, (f - START)/FPS))*75; u = f/N; u = u*u*(3 - 2*u)
    for o, M, T, ax, sx in D: o.matrix_world = T @ Matrix.Rotation(math.radians(a*sx), 4, ax) @ T.inverted() @ M
    cam = look_cam("cam_a%d" % f, tuple(Vector(P[0]).lerp(Vector(P[1]), u)), tuple(Vector(P[2]).lerp(Vector(P[3]), u)), P[4])
    render(os.path.join(OUT, "%s_%04d.png" % (SHOT, f)), cam)
print("ANIM %s %d-%d %.0fs angle %.0f" % (SHOT, F0, F1, time.time() - t0, a))
