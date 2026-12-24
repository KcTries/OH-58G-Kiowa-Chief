# Wireframe-on-clay previews (triangles as the game gets them): blender -b -P kwire.py -- <workdir> <texdir> <livery> @name:px,py,pz:tx,ty,tz:lens ...
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WS = [a[1:] for a in sys.argv if a.startswith("@")]; sys.argv = [a for a in sys.argv if not a.startswith("@")]
src = os.path.join(HERE, "kpaintprev.py"); exec(compile(open(src, encoding="utf8").read(), src, "exec"))
def wire(name, rgb, alpha, line):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links; new = nt.nodes.new
    o = new('ShaderNodeOutputMaterial'); mix = new('ShaderNodeMixShader'); w = new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = 0.9
    p = new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = 0.8; p.inputs['Alpha'].default_value = alpha
    e = new('ShaderNodeEmission'); e.inputs[0].default_value = (*line, 1); L.new(w.outputs[0], mix.inputs[0]); L.new(p.outputs[0], mix.inputs[1]); L.new(e.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], o.inputs[0]); return m
K = (0.01, 0.012, 0.02); M = {"Glass": wire("w_glass", (0.25, 0.45, 0.6), 0.12, (0.02, 0.10, 0.22)), "SimpleInterior": wire("w_int", (0.75, 0.42, 0.18), 1, K), "": wire("w_body", (0.62, 0.64, 0.66), 1, K)}
T = {}
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or o is go: continue
    n = o.data.materials[0].name if o.data.materials and o.data.materials[0] else ""; k = next(q for q in M if q in n)
    o.data = o.data.copy(); T[n] = T.get(n, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    for i in range(len(o.data.materials)): o.data.materials[i] = M[k]
print("WTRIS", sum(T.values()), T)
sc.cycles.samples = 32; sc.cycles.use_denoising = False
for s_ in WS:
    n, p, t, l = s_.split(":"); render(os.path.join(TEX, "prev_%s.png" % n), look_cam("cam_" + n, tuple(map(float, p.split(","))), tuple(map(float, t.split(","))), float(l)))
