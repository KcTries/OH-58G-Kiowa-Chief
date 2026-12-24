# Texture-space geometry capture: blender -b -P kgeo_maps.py -- <workdir> [pos|nrm|reg|ao|mms|c_pos|c_nrm|c_reg|c_duv|c_bev|c_edge|c_ao]  (c_* = first-person cockpit)
# For every texel of an atlas store its 3D surface position, normal and region (K-space), plus ambient occlusion.
# kpaint.py paints seams, rivets, wear and stencils from these. Reruns are only needed when geometry or UVs change.
import bpy, os, sys, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; WORK = A[0]; WHAT = A[1:] or ["pos", "nrm", "reg", "ao", "mms"]
GEO = os.path.join(WORK, "texgeo"); os.makedirs(GEO, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_kspace.blend"))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
if sc.world is None: sc.world = bpy.data.worlds.new("World")
MESH = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0]]
TPL = ("blade_seg", "tailRotorBlades", "MMS")
def mat(name, tpl=False): return [o for o in MESH if o.data.materials[0].name == name and o.name.startswith(TPL) == tpl]
SKIN = mat("Kiowa_Skin") + [o for o in MESH if o.name in ("MMS", "MMS_yaw", "MMS_pitch")]; BODY = SKIN + mat("Kiowa_Cockpit"); ROT = mat("Kiowa_Rotor", True)

def run(targets, visible, size, kind, file, samples=1):
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = o not in visible
    m = targets[0].data.materials[0]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if kind in ('AO', 'BEV'):
        p = nt.nodes.new('ShaderNodeBsdfPrincipled'); L.new(p.outputs[0], out.inputs[0])
        if kind == 'BEV': q = nt.nodes.new('ShaderNodeBevel'); q.samples = 8; q.inputs[0].default_value = 0.0024; L.new(q.outputs[0], p.inputs['Normal'])     # rounded edges as a tangent-space normal map
    else:
        e = nt.nodes.new('ShaderNodeEmission'); L.new(e.outputs[0], out.inputs[0])
        if kind == 'DUV':                                    # where on the print sheet this texel lies (blue = 1 on printed faces only via the region map)
            u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = "decal"; L.new(u.outputs[0], e.inputs[0])
        elif kind == 'EDGE':                                 # outside edges: short rays into the solid that come out again
            q = nt.nodes.new('ShaderNodeAmbientOcclusion'); q.inside = True; q.only_local = True; q.samples = 8; q.inputs['Distance'].default_value = 0.0028; L.new(q.outputs['AO'], e.inputs[0])
        elif kind == 'REG':
            a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'region'
            oi = nt.nodes.new('ShaderNodeObjectInfo'); c = nt.nodes.new('ShaderNodeCombineXYZ')
            L.new(a.outputs['Fac'], c.inputs[0]); L.new(oi.outputs['Object Index'], c.inputs[1]); c.inputs[2].default_value = 1.0
            L.new(c.outputs[0], e.inputs[0])
        else:
            g = nt.nodes.new('ShaderNodeNewGeometry'); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'ADD'
            v.inputs[1].default_value = (20, 20, 20); L.new(g.outputs['Position' if kind == 'POS' else 'Normal'], v.inputs[0])
            L.new(v.outputs[0], e.inputs[0])
    im = bpy.data.images.new(file, size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.nodes.active = n
    for o in bpy.context.selected_objects: o.select_set(False)
    for i, o in enumerate(targets): o.select_set(True); o.pass_index = i + 1
    bpy.context.view_layer.objects.active = targets[0]
    sc.cycles.samples = samples
    bpy.ops.object.bake(type={'AO': 'AO', 'BEV': 'NORMAL'}.get(kind, 'EMIT'), margin=0, use_clear=True, pass_filter=set())
    a = np.empty(size*size*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size, size, 4)
    if kind in ('POS', 'NRM'): a = np.where(a[..., :3] > 1.0, a[..., :3] - 20.0, np.nan).astype(np.float32)
    elif kind in ('BEV', 'DUV'): a = np.where(a[..., 3:] > 0.5, a[..., :3], np.nan).astype(np.float16)
    elif kind == 'REG': a = np.round(a[..., :3]).astype(np.uint8)
    else:
        # no bake margin: with several objects sharing one atlas it spills over neighbouring islands. Uncovered = NaN,
        # kpaint_core fills those from the island itself.
        a = np.where(a[..., 3] > 0.5, a[..., 0], np.nan).astype(np.float32); print("GEO AO coverage %.3f" % np.isfinite(a).mean())
    np.save(os.path.join(GEO, file + ".npy"), a); bpy.data.images.remove(im)
    print("GEO", file, a.shape, a.dtype)

for w_, k, f in (("pos", 'POS', "skin_pos"), ("nrm", 'NRM', "skin_nrm"), ("reg", 'REG', "skin_reg")):
    if w_ in WHAT:
        if w_ == "reg":
            with open(os.path.join(GEO, "skin_parts.txt"), "w") as fh: fh.write("\n".join(o.name for o in SKIN))
        run(SKIN, BODY, 4096, k, f)
if "ao" in WHAT:
    sc.world.light_settings.distance = 0.6
    run(SKIN, BODY, 2048, 'AO', "skin_ao", 40)
if "mms" in WHAT:
    for k, f in (('POS', "rotor_pos"), ('NRM', "rotor_nrm"), ('REG', "rotor_reg")): run(ROT, ROT, 1024, k, f)
    with open(os.path.join(GEO, "rotor_parts.txt"), "w") as f: f.write("\n".join(o.name for o in ROT))
if any(w.startswith("c_") for w in WHAT):
    COCK = mat("Kiowa_Cockpit"); ALL = COCK + mat("Kiowa_Skin") + mat("Kiowa_TacScreen") + mat("Kiowa_Rifle")
    for o in COCK:                                           # left-hand faces that borrow the right half's texture must not be baked over it
        me = o.data; uv = me.uv_layers["UVMap"].data; f = me.attributes["fpmir"].data; me.uv_layers.active = me.uv_layers["UVMap"]
        if "decal" not in me.uv_layers: d = me.uv_layers.new(name="decal"); d.data.foreach_set("uv", [0.0]*(2*len(me.loops))); me.uv_layers.active = me.uv_layers["UVMap"]
        me.uv_layers["UVMap"].active_render = True; uv = me.uv_layers["UVMap"].data
        for p in me.polygons:
            if f[p.index].value:
                for l in p.loop_indices: uv[l].uv = (uv[l].uv.x + 3, uv[l].uv.y)
    with open(os.path.join(GEO, "cock_parts.txt"), "w") as fh: fh.write("\n".join(o.name for o in COCK))
    for w_, k, z, n in (("c_pos", 'POS', 4096, 1), ("c_nrm", 'NRM', 4096, 1), ("c_reg", 'REG', 4096, 1), ("c_duv", 'DUV', 4096, 1), ("c_bev", 'BEV', 2048, 6), ("c_edge", 'EDGE', 2048, 6), ("c_ao", 'AO', 2048, 36)):
        if w_ in WHAT:
            sc.world.light_settings.distance = 0.35; run(COCK, ALL, z, k, "cock_" + w_[2:], n)
