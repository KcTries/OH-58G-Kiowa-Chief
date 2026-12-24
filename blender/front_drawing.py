# front-view line drawing of the Kiowa for the stores page (white lines, clear background, 512x512) - Freestyle
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\user\Desktop\KiowaMod\work\kiowa_kspace.blend"); sc = bpy.context.scene
for l in list(bpy.data.lights): pass
names = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    m = o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
    y = [(o.matrix_world @ Vector(c)) for c in o.bound_box]
    skip = o.name.endswith("_col") or "blur" in o.name or o.name.startswith(("blade", "tailRotor", "dash_", "rack_", "fp_")) or m in ('Kiowa_Cockpit','Kiowa_TacScreen','Kiowa_Warning','Kiowa_GlassInterior','Kiowa_SimpleInterior','Kiowa_Rifle') or max(v.y for v in y) < -1.2
    o.hide_render = skip
    if not skip: names.append((o.name, len(o.data.polygons)))
print("SHOWN", names)
import bmesh
for o in bpy.data.objects:                       # weld so shared edges are not drawn as borders
    if o.type == 'MESH' and not o.hide_render:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004); bm.to_mesh(o.data); bm.free()
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4.36; cam.location = (0, 20, 2.09); cam.rotation_euler = (1.5707963, 0, 3.14159265); sc.camera = cam
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; r.threads_mode = 'FIXED'; r.threads = 6; r.resolution_x = r.resolution_y = 1024; r.film_transparent = True; r.use_freestyle = True; sc.view_settings.view_transform = 'Standard'
vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings; fs.crease_angle = 2.2; fs.use_culling = True
for l in list(fs.linesets): fs.linesets.remove(l)
ls = fs.linesets.new("a"); ls.select_silhouette = True; ls.select_border = False; ls.select_crease = True; ls.select_external_contour = True; ls.select_material_boundary = True
st = ls.linestyle; st.color = (1, 1, 1); st.thickness = 3.6; st.use_length_min = True; st.length_min = 14
vl.freestyle_settings.as_render_pass = True
sc.use_nodes = True
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
try:
    t = sc.compositing_node_group or bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = t; new = True
except AttributeError: t = sc.node_tree; new = False
t.nodes.clear(); rl = t.nodes.new('CompositorNodeRLayers')
if new:
    t.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor'); out = t.nodes.new('NodeGroupOutput')
else: out = t.nodes.new('CompositorNodeComposite')
t.links.new(rl.outputs['Freestyle'], out.inputs[0]); r.filepath = os.path.join(r"C:\Users\user\Desktop\KiowaMod\ref\tex", "kiowa_front_ortho.png"); bpy.ops.render.render(write_still=True); print("OK")
