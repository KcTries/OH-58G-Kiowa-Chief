# blender -b -P status_drawing.py -- <mode>   mode = line | mask | icon   -> work/ui/st_<mode>*.npy/png  (then make_status.py packs them)
# Seen from straight above, nose up. 1 display unit = 1/21.9 m; the vanilla damage display is 128 x 256 units, drawn at 4 px per unit.
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix
import bmesh
MODE = sys.argv[-1]; W = r"C:\Users\user\Desktop\KiowaMod\work"; OUT = W + r"\ui"; U = 21.9; CY = -2.095; SS = 2
bpy.ops.wm.open_mainfile(filepath=W + r"\kiowa_kspace.blend"); sc = bpy.context.scene
D = bpy.data.objects
# breakable part -> the meshes that make it up from above (names on the left are the game object names the damage display looks for)
PARTS = {'OH58D_Kiowa': ['Kiowa'], 'cockpit': ['cockpit', 'cockpit_glass'], 'nose': ['nose', 'nose_glass'], 'door_part_L': ['door_L', 'door_L_glass'], 'door_part_R': ['door_R', 'door_R_glass'],
  'cowl_F': ['cowl_F'], 'cowl_A': ['cowl_A'], 'fuselage_aft': ['fuselage_aft'], 'exhaust': ['exhaust'], 'jammer': ['jammer'], 'tail_F': ['tail_F'], 'tail_R': ['tail_R'], 'fin': ['fin'],
  'hstab_L': ['hstab_L'], 'hstab_R': ['hstab_R'], 'pylon_L': ['pylon_L'], 'pylon_R': ['pylon_R'], 'skid_L': ['skid_L'], 'skid_R': ['skid_R'], 'rotorhub': ['rotorhub', 'rotorhub_visible'], 'tailrotor': ['tailrotor', 'tailRotorBlades_mesh']}
use = {m: p for p, ms in PARTS.items() for m in ms}
D['tailRotorBlades_mesh'].matrix_world = Matrix.Translation(Vector((-0.335, -6.49, 1.965))) @ Matrix.Rotation(np.pi / 2, 4, 'X')   # blades lying fore and aft
for o in D:
    if o.type == 'MESH': o.hide_render = o.name not in use
cam = D.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; cam.location = (0, CY, 30); cam.data.clip_end = 100; sc.camera = cam
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.device = 'CPU'; r.threads_mode = 'FIXED'; r.threads = 6; sc.view_settings.view_transform = 'Standard'
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
def size(w, h, units): r.resolution_x = w; r.resolution_y = h; r.resolution_percentage = 100; cam.data.ortho_scale = units / U
def flat(o, v):
    m = bpy.data.materials.new("f"); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (v, v, v, 1); q = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], q.inputs[0])
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(m)
if MODE == 'mask':                                   # one picture whose grey level = part number (nearest part from above)
    ids = list(PARTS); size(512 * SS, 1024 * SS, 256)
    for o in D:
        if o.type == 'MESH' and not o.hide_render: flat(o, (ids.index(use[o.name]) + 1) / 32.0)
    sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 0.01; sc.render.dither_intensity = 0; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'; r.filepath = OUT + r"\st_mask.exr"
    json.dump({'ids': ids, 'box': {p: [min((D[m].matrix_world @ Vector(c))[i] for m in ms for c in D[m].bound_box) for i in (0, 1)] + [max((D[m].matrix_world @ Vector(c))[i] for m in ms for c in D[m].bound_box) for i in (0, 1)] for p, ms in PARTS.items()}}, open(OUT + r"\st_ids.json", 'w'))
    bpy.ops.render.render(write_still=True)
if MODE == 'line':
    for n in ('rotorhub', 'rotorhub_visible', 'exhaust', 'tailrotor'): D[n].hide_render = True      # drawn by hand in make_status.py: too fussy at this size
    for o in D:
        if o.type == 'MESH' and not o.hide_render:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
            seen = set(); kill = []                  # leave out the small stuff (screw heads, wires, lugs): a 2 px line cannot show it
            for f0 in bm.faces:
                if f0 in seen: continue
                st = [f0]; seen.add(f0); isl = []
                while st:
                    f = st.pop(); isl.append(f)
                    for e in f.edges:
                        for g in e.link_faces:
                            if g not in seen: seen.add(g); st.append(g)
                vs = [v.co for f in isl for v in f.verts]; dx = max(v.x for v in vs) - min(v.x for v in vs); dy = max(v.y for v in vs) - min(v.y for v in vs)
                if max(dx, dy) < 0.12 or (min(dx, dy) < 0.035 and max(dx, dy) < 0.6): kill += isl
            bmesh.ops.delete(bm, geom=kill, context='FACES'); o.data = o.data.copy(); bm.to_mesh(o.data); bm.free()
    size(512 * SS, 1024 * SS, 256); r.use_freestyle = True; vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings; fs.crease_angle = 2.35; fs.use_culling = True
    for l in list(fs.linesets): fs.linesets.remove(l)
    ls = fs.linesets.new("a"); ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_external_contour = True; ls.select_material_boundary = True
    st = ls.linestyle; st.color = (1, 1, 1); st.thickness = 2.1 * SS; st.use_length_min = True; st.length_min = 11 * SS
    vl.freestyle_settings.as_render_pass = True; sc.use_nodes = True
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = t; t.nodes.clear(); rl = t.nodes.new('CompositorNodeRLayers'); t.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor'); q = t.nodes.new('NodeGroupOutput'); t.links.new(rl.outputs['Freestyle'], q.inputs[0])
    r.filepath = OUT + r"\st_line.png"; bpy.ops.render.render(write_still=True)
print("OK", MODE)
