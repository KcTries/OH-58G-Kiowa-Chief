# Textured preview of the baked Kiowa: blender -b -P ktexprev.py -- <workdir> <livery> [views]
import bpy, os, sys, math
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from preview import look_cam, render

args = sys.argv[sys.argv.index("--") + 1:]
WORK, LIVERY = args[0], args[1]
VIEWS = args[2].split(",") if len(args) > 2 else ["fl", "rr", "side", "top"]
TEX = os.path.join(WORK, "tex")
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_export.blend"))
sc = bpy.context.scene

def img(name, noncolor):
    im = bpy.data.images.load(os.path.join(TEX, name + ".png"), check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

def pbr(mat, base, metal, normal, ao):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); L = nt.links
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    L.new(p.outputs[0], out.inputs['Surface'])
    b = nt.nodes.new('ShaderNodeTexImage'); b.image = img(base, False)
    col = b.outputs['Color']
    if ao:
        a = nt.nodes.new('ShaderNodeTexImage'); a.image = img(ao, True)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0
        ins = [i for i in mx.inputs if i.type == 'RGBA']; L.new(col, ins[0]); L.new(a.outputs['Color'], ins[1])
        col = [o for o in mx.outputs if o.type == 'RGBA'][0]
    L.new(col, p.inputs['Base Color'])
    if metal:
        m = nt.nodes.new('ShaderNodeTexImage'); m.image = img(metal, True)
        L.new(m.outputs['Color'], p.inputs['Metallic'])
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        L.new(m.outputs['Alpha'], inv.inputs[1]); L.new(inv.outputs[0], p.inputs['Roughness'])
    if normal:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(normal, True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); L.new(n.outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], p.inputs['Normal'])

pbr(bpy.data.materials["Kiowa_Skin"], LIVERY, "skin_metal", "skin_normal", "skin_ao")
pbr(bpy.data.materials["Kiowa_Cockpit"], "cockpit_base", "cockpit_metal", None, "cockpit_ao")
pbr(bpy.data.materials["Kiowa_MMS"], "mms_base", "mms_metal", None, None)
for gname in ("Kiowa_Glass", "Kiowa_GlassInterior"):
    g = bpy.data.materials[gname]; g.use_nodes = True; nt = g.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (0.05, 0.07, 0.08, 1); p.inputs['Roughness'].default_value = 0.05
    p.inputs['Alpha'].default_value = 0.35
    nt.links.new(p.outputs[0], out.inputs['Surface'])
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    hide = o.name.endswith("_col") or o.name.startswith(("blade_seg", "tailRotorBlades_blur", "MMS")) or "blur" in o.name
    o.hide_render = hide
# put the mast sight on the mast for the preview
for n in ("MMS", "MMS_glass"):
    o = bpy.data.objects[n]; o.hide_render = False
    o.matrix_world.translation = (0, 0, 1.95)
# show the main blades (slow meshes) radiating from the hub
for k in range(4):
    for i in range(4):
        src = bpy.data.objects["blade_seg%d" % (i + 1)]
        c = src.copy(); sc.collection.objects.link(c); c.hide_render = False
        a = math.radians(45 + 90 * k)
        from mathutils import Matrix, Vector
        hinge = Vector((0.42 * math.sin(a), 0.42 * math.cos(a), 1.85))
        c.matrix_world = Matrix.Translation(hinge) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, 1.229 * i, 0))

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
sc.render.image_settings.file_format = 'PNG'
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.55, 0.65, 0.8, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.rotation_euler = (math.radians(40), 0, math.radians(35))
gp = bpy.data.meshes.new("ground"); gp.from_pydata([(-40, -40, -1.25), (40, -40, -1.25), (40, 40, -1.25), (-40, 40, -1.25)], [], [(0, 1, 2, 3)])
go = bpy.data.objects.new("ground", gp); sc.collection.objects.link(go)
gm = bpy.data.materials.new("groundm"); gm.diffuse_color = (0.3, 0.3, 0.28, 1); gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = (0.25, 0.25, 0.22, 1); gp.materials.append(gm)

V = {"fl": ((-7.0, 7.0, 1.4), (0, 0.0, 0.2), 40), "rr": ((7.5, -9.5, 2.6), (0, -2.8, 0.3), 40),
     "side": ((-11.0, -1.6, 0.4), (0, -1.6, 0.3), 40), "top": ((-3.0, 1.0, 7.0), (0, -0.8, 0.4), 32),
     "boom": ((-3.2, -3.6, 0.8), (0, -3.4, 0.45), 50), "nose": ((-2.6, 5.2, 0.3), (0, 2.0, 0.0), 45)}
tag = LIVERY.replace("livery_", "")
for k in VIEWS:
    p, t, lens = V[k]
    render(os.path.join(WORK, "tex_%s_%s.png" % (tag, k)), look_cam("cam_" + k, p, t, lens))
print("PREVIEW DONE")
