# Livery template: blender -b -P kliv.py -- <workdir> <template folder>     (after kkit.py; folder holds the sheets)
# Laid out like the community's Revoker template: painted shell only, one mesh, one material, nose to -Y. No glass, cockpit, blades, racks or hinges.
import bpy, os, sys, numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; W, OUT = A[:2]; bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kit_tmp", "kit.blend")); sc = bpy.context.scene; D = bpy.data.objects; bpy.context.view_layer.update()
fam = lambda o: [o] + [x for c in o.children for x in fam(c)]; dg = bpy.context.evaluated_depsgraph_get(); skin = [o for o in fam(D["Kiowa"]) if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == "Kiowa_Skin" and len(o.data.polygons)]
sight = [o for o in skin if o.name.startswith("MMS")]; shell = [o for o in skin if o not in sight]; at = D["mmsMount"].matrix_world.translation.copy()
def join(name, obs, origin):
    new = []
    for o in obs: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(Matrix.Translation(-origin) @ o.matrix_world); q = D.new("t", me); sc.collection.objects.link(q); new.append(q)
    bpy.ops.object.select_all(action='DESELECT')
    for q in new: q.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    if len(new) > 1: bpy.ops.object.join()
    q = bpy.context.view_layer.objects.active; q.location = origin; return q, name
# the four modelled door hinges go: every loose piece that lies wholly within 10 cm of a hinge point
import bmesh; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kext
HP = [Vector((-p.x, -p.y, p.z - 1.25)) for p in (kext.door_hinge(s, i) for s in (-1, 1) for i in (0, 1))]
for n in ("door_L", "door_R", "cockpit"):
    o = D[n]; o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); cut = []; k = 0
    for v in bm.verts:
        if v in seen: continue
        st = [v]; seen.add(v); isl = []
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        if any(all((o.matrix_world @ q.co - h).length < .10 for q in isl) for h in HP): cut += isl; k += 1
    f0 = len(bm.faces); bmesh.ops.delete(bm, geom=cut, context='VERTS'); print("LIVKIT hinge pieces off", n, k, "faces", f0 - len(bm.faces)); bm.to_mesh(o.data); bm.free()
dg = bpy.context.evaluated_depsgraph_get()
made = [join("Kiowa_Shell", shell, Vector()), join("MastHead_Sight", sight, at)]
for n, x in (("mast_radar", 1.6), ("mast_jammer", -1.6)): o = D[n]; o.location = (0, 0, 0); bpy.context.view_layer.update(); q, nm = join("MastHead_" + n[5:].capitalize(), [o], Vector()); q.location = at + Vector((x, 0, 0)); made.append((q, nm))
keep = [q for q, n in made]
for o in list(D):
    if o not in keep: D.remove(o)
for q, n in made: q.name = q.data.name = n
def mat(m, files):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], o.inputs[0])
    for f, s in zip(files, ('Base Color', 'Metallic', 'Roughness', 'Normal')):
        t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, f + ".png")); t.image.colorspace_settings.name = 'sRGB' if s == 'Base Color' else 'Non-Color'
        if s == 'Normal': q = N('ShaderNodeNormalMap'); L(t.outputs[0], q.inputs['Color']); L(q.outputs[0], p.inputs[s])
        else: L(t.outputs[0], p.inputs[s])
for q in keep:                                                                     # one clean material slot each
    n = q.data.materials[0].name.split(".")[0]; m = bpy.data.materials[n]; q.data.materials.clear(); q.data.materials.append(m); q.data.polygons.foreach_set("material_index", np.zeros(len(q.data.polygons), np.int32))
    for u in list(q.data.uv_layers)[1:]: q.data.uv_layers.remove(u)
    q.data.uv_layers[0].name = "UVMap"
    for a in [a.name for a in q.data.attributes if not a.is_internal and not a.is_required and a.name not in ("UVMap", "sharp_face", "sharp_edge", "custom_normal", "material_index")]: q.data.attributes.remove(q.data.attributes[a])
mat(bpy.data.materials["Kiowa_Skin"], ("Kiowa_skin_base", "Kiowa_skin_metallic", "Kiowa_skin_roughness", "Kiowa_skin_normal")); mat(bpy.data.materials["Kiowa_Mast"], ("masthead_base", "masthead_metallic", "masthead_roughness", "masthead_normal"))
bpy.ops.object.select_all(action='DESELECT')
for q in keep: q.select_set(True)
bpy.context.view_layer.objects.active = keep[0]; bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SkinTemplateKiowa.fbx"), use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, path_mode='RELATIVE')
print("LIVKIT", [(q.name, sum(len(p.vertices) - 2 for p in q.data.polygons), [m.name for m in q.data.materials]) for q in keep], "shell from", sorted(o for o in [x.name for x in keep]))
