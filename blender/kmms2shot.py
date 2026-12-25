# kmms2shot.py -- <mms2.blend> <out.png> <W> <H> view... ; view = yaw,elev,sightpitch[,dist][,old]  yaw 0 = camera in front, 90 = camera on the aircraft's right, 180 = behind
import bpy, sys, math, os
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; blend, out, W, H = A[0], A[1], int(A[2]), int(A[3])
bpy.ops.wm.open_mainfile(filepath=blend); S = bpy.context.scene; C = S.objects['MMS2_pitch'].location.copy()
def mat(n, c, r, m=0):
    x = bpy.data.materials.new(n); x.use_nodes = True; p = x.node_tree.nodes["Principled BSDF"]; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = m; return x
clay = mat("clay", (.045, .048, .044), .5) if os.environ.get('DARK') else mat("clay", (.10, .105, .10), .55); gl = mat("gl", (.02, .012, .04), .08)
for o in S.objects:
    if o.type == 'MESH' and not o.hide_render: o.data.materials.clear(); o.data.materials.append(gl if "glass" in o.name else clay)
if os.environ.get('LIV'):                                             # wear a livery sheet: LIV=<png>, fasteners in the sheet's average sight colour
    import numpy as np
    im = bpy.data.images.load(os.environ['LIV']); n = clay.node_tree; t = n.nodes.new('ShaderNodeTexImage'); t.image = im; n.links.new(t.outputs[0], n.nodes['Principled BSDF'].inputs['Base Color'])
    m = np.load(os.path.join(os.path.dirname(blend), 'mask.npz'))['sight']; k = im.size[0]//m.shape[0]; px = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(px); c = np.median(px.reshape(im.size[1], im.size[0], 4)[::k, ::k, :3][m], 0); c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
    dm = mat('det', c, .55); [(o.data.materials.clear(), o.data.materials.append(dm)) for o in S.objects if o.name.startswith('DET')]
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.resolution_x = W; S.render.resolution_y = H
w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .70, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); sun.data.energy = 3.5; sun.data.angle = .05; S.collection.objects.link(sun)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = float(os.environ.get('LENS', 85)); cam.data.sensor_width = 36
for i, v in enumerate(A[4:]):
    q = v.split(","); ya, el, pi = (math.radians(float(x)) for x in q[:3]); d = float(q[3]) if len(q) > 3 else 3.6
    sy = math.radians(float(q[4])) if len(q) > 4 else 0                 # sight turned on its column, + = to the aircraft right
    for o in S.objects:
        if o.name.endswith(("_pitch", "_glass")) : o.matrix_world = Matrix.Translation(C) @ Matrix.Rotation(-sy, 4, 'Z') @ Matrix.Rotation(pi, 4, 'X')
    at = C + Vector((0, 0, float(os.environ.get('AIM', -.17)))); dirv = Vector((math.sin(ya)*math.cos(el), math.cos(ya)*math.cos(el), math.sin(el))); cam.location = at + dirv*d; cam.rotation_euler = (-dirv).to_track_quat('-Z', 'Y').to_euler()
    sd = Vector((math.sin(ya + .7), math.cos(ya + .7), 1.3)).normalized(); sun.rotation_euler = (-sd).to_track_quat('-Z', 'Y').to_euler()
    S.render.filepath = out.replace(".png", "_%02d.png" % i); bpy.ops.render.render(write_still=True)
