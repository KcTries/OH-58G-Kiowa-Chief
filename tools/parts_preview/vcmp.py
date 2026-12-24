# vparts.py <pf> <mode:shots> : vanilla parts with their real materials. backfaces are transparent, as in game.
import bpy, json, sys, os, math; from mathutils import Vector
PF, OUTP = sys.argv[-2:]; S = r"C:\Users\user\AppData\Local\Temp\claude\s\941897780529\scratchpad"; T = r"C:\Users\user\Desktop\NuclearOptionAssetRipperOutput_035\AssetRipper_export_0351\ExportedProject\Assets\Texture2D"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; X = {"UtilityHelo1": "utilityHelo1_skin", "AttackHelo1": "attackHelo1_skin"}
TEX = {"UtilityHelo1_skin": ("utilityHelo1_skin_b", "utilityHelo1_skin_m", "utilityHelo1_skin_n"), "AttackHelo1_skin": ("attackHelo1_b", "attackHelo1_skin_m", "attackHelo1_skin_n"), "jet_mechanical": ("jet_mechanical_AlbedoTransparency", "jet_mechanical_MetallicSmoothness", "jet_mechanical_n"), "honeycomb": ("honeycomb_b", "honeycomb_m", "honeycomb_n"), "aircraft_structure": ("aircraft_structure_b", "aircraft_structure_m", "aircraft_structure_n"), "utilityHelo1_attachments": ("utilityHelo1_attachments_b", "utilityHelo1_attachments_m", "utilityHelo1_attachments_n"), "UtilityHelo1_rotor": ("utilityHelo1_rotor_b", None, None), "attackHelo1_rotor": ("attackHelo1_rotor_b", None, None)}
MC = {}
def mat(n):
    if n in MC: return MC[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); g = N('ShaderNodeNewGeometry')
    L(g.outputs['Backfacing'], mx.inputs[0]); L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); p.inputs['Base Color'].default_value = (.05, .05, .05, 1); p.inputs['Roughness'].default_value = .6
    t = TEX.get(n)
    if t:
        def im(f, nc): i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(T, f + ".png"), check_existing=True); i.image.alpha_mode = 'CHANNEL_PACKED'; i.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
        L(im(t[0], False).outputs[0], p.inputs['Base Color'])
        if t[1]: k = im(t[1], True); s = N('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; L(k.outputs[1], s.inputs[1]); L(s.outputs[0], p.inputs['Roughness']); L(k.outputs[0], p.inputs['Metallic'])
        if t[2]: q = N('ShaderNodeNormalMap'); L(im(t[2], True).outputs[0], q.inputs[1]); L(q.outputs[0], p.inputs['Normal'])
    MC[n] = m; return m
OB = {}
for d in json.load(open(S + r"\van\parts\%s_mesh.json" % PF)):
    if not d["tri"]: continue
    me = bpy.data.meshes.new(d["mesh"]); me.from_pydata([(v[0], v[2], v[1]) for v in d["v"]], [], [(t[0], t[2], t[1]) for t in d["tri"]]); uv = me.uv_layers.new(name="UVMap").data
    if len(me.polygons) != len(d["tri"]): print("PARTS odd", d["mesh"])
    for p in me.polygons:
        for li in p.loop_indices: uv[li].uv = d["uv"][me.loops[li].vertex_index]
    for m in d["mat"]: me.materials.append(mat(m))
    for i, s in enumerate(d["sub"][:len(d["mat"])]):
        for k in range(int(s[0]), int(s[0] + s[1])): me.polygons[k].material_index = i
    o = bpy.data.objects.new(d["part"] + "|" + d["name"], me); sc.collection.objects.link(o); OB.setdefault(d["part"], []).append(o)
exec(open(S + r"\vcmp_shots.py").read())
