# Quick untextured pictures of work/kiowa_kspace.blend: -- <out prefix> "camx,camy,camz,tx,ty,tz,lens[,name]" ... [--wire]
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; W = r"C:\Users\user\Desktop\KiowaMod\work"; wire = "--wire" in A; A = [a for a in A if a != "--wire"]
bpy.ops.wm.open_mainfile(filepath=W + r"\kiowa_kspace.blend"); sc = bpy.context.scene
def mat(n, c, r=.55, m=0.0):
    x = bpy.data.materials.new(n); x.use_nodes = True; b = x.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m; return x
G, D, S, WM = mat("g", (.30, .33, .26)), mat("d", (.012, .02, .03), .08), mat("s", (.10, .10, .10)), mat("w", (0, 0, 0))
HIDE = ("_interior", "_blur", "_guts", "_glass_interior")
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    o.hide_render = o.name.endswith(HIDE) or o.name.endswith("_col") or o.name.startswith(("blade_", "stick_", "collective_", "tacS", "warn"))
    m = D if "glass" in o.name else S if "simple" in o.name else G; o.data.materials.clear(); o.data.materials.append(m)
    if wire and not o.hide_render:
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); w = c.modifiers.new("w", 'WIREFRAME'); w.thickness = .0022; w.use_even_offset = False; c.data.materials.clear(); c.data.materials.append(WM)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sun.data.energy = 3.2; sun.data.angle = .1; sun.rotation_euler = (math.radians(48), 0, math.radians(140)); sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .62, .72, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1100, 760
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = 'GPU'; sc.view_settings.view_transform = 'Standard'
for i, a in enumerate(A[1:]):
    q = a.split(","); v = [float(x) for x in q[:7]]; cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v[6]; cam.data.clip_start = .02
    sc.render.filepath = A[0] + (q[7] if len(q) > 7 else str(i)) + ".png"; bpy.ops.render.render(write_still=True); print("CLAY", sc.render.filepath)
