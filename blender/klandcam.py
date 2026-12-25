# What the landing camera sees, on the painted aircraft: blender -b -P klandcam.py -- <workdir> <livery> <outprefix> "name:y,z,tiltdown,height above ground" ...
# Same picture shape as the cockpit screen (360 x 200) and the same 45 degree view as the game. K-space: y forward, z up from the skids.
import bpy, os, sys, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; W, LIV, OUTP = A[:3]; VIEWS = A[3:]
HERE = r"C:\Users\user\Desktop\KiowaMod\blender"; sys.path.insert(0, HERE); sys.argv = ["b", "--", W, os.path.join(W, "texprev"), LIV, "--sun=42,60"]
exec(compile(open(os.path.join(HERE, "kpaintprev.py")).read(), "kpaintprev", "exec"))
for o in bpy.data.objects:
    if o.type == 'MESH' and max(o.dimensions) > 30: o.hide_render = True           # the preview's own floor
def flat(n, c, r=.9):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
def quad(n, x0, y0, x1, y1, z, m):
    me = bpy.data.meshes.new(n); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, me); me.materials.append(m); sc.collection.objects.link(o); o.parent = pad; return o
pad = bpy.data.objects.new("pad", None); sc.collection.objects.link(pad); W_ = flat("line", (.75, .75, .72)); G = flat("grass", (.075, .10, .035)); C = flat("concrete", (.26, .255, .24))
nt = G.node_tree; t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs["Scale"].default_value = .6; t.inputs["Detail"].default_value = 8; r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.045, .065, .02, 1); r.color_ramp.elements[1].color = (.13, .14, .06, 1); co = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs["Object"], t.inputs[0]); nt.links.new(t.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
quad("grass", -3000, -3000, 3000, 3000, -.02, G); quad("pad_", -9, -9, 9, 9, 0, C)                         # 18 m pad with a border and an H, the mast in its middle
for a in ((-8.5, -8.5, 8.5, -8.2), (-8.5, 8.2, 8.5, 8.5), (-8.5, -8.5, -8.2, 8.5), (8.2, -8.5, 8.5, 8.5), (-1.7, -2.2, -1.1, 2.2), (1.1, -2.2, 1.7, 2.2), (-1.1, -.3, 1.1, .3)): quad("l", *a, .006, W_)
cd = bpy.data.cameras.new("land"); cam = bpy.data.objects.new("land", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(45); cd.clip_start = .1; cd.clip_end = 10000
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 600, 100
p_ = bpy.context.preferences.addons['cycles'].preferences; p_.compute_device_type = 'OPTIX'; p_.get_devices()
for d in p_.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX'; sc.render.image_settings.file_format = 'PNG'
for v in VIEWS:
    n, c = v.split(":"); y, z, tilt, h = map(float, c.split(",")); cam.location = (0, y, z); cam.rotation_euler = (math.radians(90 - tilt), 0, 0); pad.location = (0, 0, -h); sc.render.filepath = OUTP + "_" + n + ".png"; bpy.ops.render.render(write_still=True)
print("LAND DONE")
