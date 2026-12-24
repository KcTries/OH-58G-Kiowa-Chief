w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.4
_bg = lambda w: None
def neutral(w):
    nt = w.node_tree; bg = nt.nodes["Background"]; b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (.115, .125, .14, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0]); bg.inputs[1].default_value = .85
neutral(w)
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (.7, .4, .5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; sc.render.threads_mode = 'FIXED'; sc.render.threads = 6; sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .02
def box(L): P = [o.matrix_world @ v.co for o in L for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); return (lo + hi)/2, hi - lo
def shot(name, only, d, res=(760, 520), z=1.0, lens=45):
    vis = [o for n in only for o in OB[n]]
    for L in OB.values():
        for o in L: o.hide_render = o not in vis
    c, s = box(vis); d = Vector(d).normalized(); r = s.length/2; cam.data.lens = lens; e = c + d*r*(lens/18.0)*1.12*z; cam.location = e; cam.rotation_euler = (c - e).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = OUTP + "\\fp_v_%s.png" % name; bpy.ops.render.render(write_still=True)
for n_, L in OB.items():                                   # inner skins lie exactly on the outer ones here too: give the path tracer the same 2 mm gap as on ours
    seen = set()
    for o in L:
        A = {}
        for p in o.data.polygons:
            k = tuple(sorted(tuple(round(c, 3) for c in o.data.vertices[v].co) for v in p.vertices))
            if k in seen:
                for v in p.vertices: A[v] = A.get(v, Vector()) + p.normal*p.area
            seen.add(k)
        for v, n in A.items():
            if n.length > 1e-9: o.data.vertices[v].co += n.normalized()*.004
if PF == "UtilityHelo1":
    tr = "(root)" if "(root)" in OB else next(k for k in OB if any("transmission" in x.data.name for x in OB[k])); SH = [("c_engine", ["engine_L"], (1, .7, .1), .92), ("c_gear", [tr], (1, .9, -.1), .82), ("c_tail", ["tail"], (.5, 1, .45), .95), ("c_bay", ["exhaust"], (.4, 1, .1), .85), ("c_nose", ["cockpit"], (.5, -1, .3), .85)]; pre = "u_"
else:
    r_ = next(k for k in OB if any(x.data.name.startswith("attackhelo1_fuselage") for x in OB[k])); SH = [("c_engine", ["engine_L"], (1, .6, .1), .82), ("c_gear", [r_], (1, .9, .2), .82), ("c_tail", ["tail_R"], (.5, 1, .45), .85), ("c_bay", ["weaponbay_L"], (1, .5, .2), .82), ("c_nose", ["cockpit_F"], (.5, -1, .3), .85)]; pre = "a_"
for n, o, d, z in SH: shot(pre + n, o, d, (760, 500), z)
print("PARTS", PF)
