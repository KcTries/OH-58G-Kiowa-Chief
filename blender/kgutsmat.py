# Preview only: gives the internals the game's own shared materials (from the asset export) and hides back faces the way the game does.
import bpy, os
from mathutils import Vector
T = r"C:\Users\user\Desktop\NuclearOptionAssetRipperOutput_035\AssetRipper_export_0351\ExportedProject\Assets\Texture2D"
def apply(texprev, livery):
    TEX = {"jet_mechanical": [T + r"\jet_mechanical_AlbedoTransparency", T + r"\jet_mechanical_MetallicSmoothness", T + r"\jet_mechanical_n"], "honeycomb": [T + "\\honeycomb_" + c for c in "bmn"], "aircraft_structure": [T + "\\aircraft_structure_" + c for c in "bmn"],
           "Kiowa_SkinInner": [os.path.join(texprev, livery), os.path.join(texprev, "skin_metal"), os.path.join(texprev, "skin_normal")], "Matte_black": None}
    for n, t in TEX.items():
        m = bpy.data.materials.get(n)
        if not m: continue
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); g = N('ShaderNodeNewGeometry')
        L(g.outputs['Backfacing'], mx.inputs[0]); L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); p.inputs['Base Color'].default_value = (.01, .01, .01, 1); p.inputs['Roughness'].default_value = .6
        if not t or not os.path.exists(t[0] + ".png"): continue
        def im(f, nc): i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(f + ".png", check_existing=True); i.image.alpha_mode = 'CHANNEL_PACKED'; i.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
        L(im(t[0], False).outputs[0], p.inputs['Base Color']); k = im(t[1], True); s = N('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; L(k.outputs[1], s.inputs[1]); L(s.outputs[0], p.inputs['Roughness']); L(k.outputs[0], p.inputs['Metallic'])
        q = N('ShaderNodeNormalMap'); L(im(t[2], True).outputs[0], q.inputs[1]); L(q.outputs[0], p.inputs['Normal'])
    for o in bpy.data.objects:                      # inner skin lies exactly on the outer one; the path tracer needs a gap, the game does not
        if o.type != 'MESH' or not o.name.endswith("_guts"): continue
        me = o.data; k = [i for i, m in enumerate(me.materials) if m and m.name == "Kiowa_SkinInner"]; A = {}
        for p in me.polygons:
            if p.material_index in k:
                for v in p.vertices: A[v] = A.get(v, Vector()) + p.normal*p.area
        for v, n in A.items():
            if n.length > 1e-9: me.vertices[v].co += n.normalized()*0.002
