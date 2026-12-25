# Mod kit export: blender -b -P kkit.py -- <workdir> <kit folder>     (kit folder already holds Textures/)
# Aircraft in one piece (own meshes only: no game rifles, no game textures), extras, mast heads, pylon racks as FBX, and the livery paint guide as SVG.
import bpy, os, sys, math, json
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; W, KIT = A[:2]; T = os.path.join(KIT, "Textures"); bpy.ops.wm.open_mainfile(filepath=os.path.join(W, "kiowa_export.blend")); sc = bpy.context.scene; D = bpy.data.objects
def mat(n, tex=None, col=(.05, .05, .05), rough=.5, metal=0, alpha=1):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; o = N('ShaderNodeOutputMaterial'); p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], o.inputs[0])
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha; m.diffuse_color = (*col, alpha)
    def im(f, nc=True): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(T, f + ".png"), check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return t
    if tex:
        b, rest = tex; L(im(b, False).outputs[0], p.inputs['Base Color'])
        if rest: L(im(rest + "_roughness").outputs[0], p.inputs['Roughness']); L(im(rest + "_metallic").outputs[0], p.inputs['Metallic']); q = N('ShaderNodeNormalMap'); L(im(rest + "_normal").outputs[0], q.inputs['Color']); L(q.outputs[0], p.inputs['Normal'])
def looks():
    mat("Kiowa_Skin", ("livery_boscali_drab", "skin")); mat("Kiowa_SkinInner", ("livery_boscali_drab", "skin")); mat("Kiowa_Rotor", ("rotor_base", "rotor")); mat("Kiowa_Cockpit", ("cockpit_base", "cockpit")); mat("Kiowa_Pylons", ("pylons_base", "pylons")); mat("Kiowa_Mast", ("mast_base", "mast")); mat("Kiowa_SimpleInterior", ("interior_simple", None), rough=.8)
    mat("Kiowa_RotorBlur", ("rotorblur_base", None), alpha=.5); mat("Kiowa_Glass", None, (.012, .018, .022), .04, 0, .45); mat("Kiowa_GlassInterior", None, (.012, .018, .022), .04, 0, .1); mat("Kiowa_Vent", None, (.7, .75, .74), .08, 0, .25); mat("Kiowa_TacScreen", None, (.004, .005, .005), .18); mat("Kiowa_Warning", None, (.1, .02, .015), .3)
    mat("jet_mechanical", None, (.18, .18, .17), .45, .8); mat("aircraft_structure", None, (.22, .25, .14), .6, .1); mat("honeycomb", None, (.25, .22, .15), .7); mat("Matte_black", None, (.01, .01, .01), .8); mat("LOD", None, (.07, .08, .05), .8)
looks(); up = lambda: bpy.context.view_layer.update(); up()
def put(o, par, M): sc.collection.objects.link(o) if o.name not in sc.collection.all_objects else None; o.parent = par; o.matrix_parent_inverse = Matrix(); up(); o.matrix_world = M; up()
def empty(n, par, M): e = D.new(n, None); e.empty_display_size = .1; put(e, par, M); return e
def dup(n, new): c = D[n].copy(); c.name = new; return c
TR = Matrix.Translation; H0 = 1.25; blur = []
for k in range(4):                                                                 # rotor put together as in the game: four blades of four sections each
    a = math.radians(45 + 90*k); e = empty("blade_%d" % (k + 1), D["rotorhub"], TR((.42*math.sin(a), .42*math.cos(a), 3.10 - H0)) @ Matrix.Rotation(-a, 4, 'Z')); prev = e
    b = empty("blade_%d_blur" % (k + 1), None, e.matrix_world.copy()); blur.append(b)
    for i in range(4): M = e.matrix_world @ TR((0, 1.229*i, 0)); o = dup("blade_seg%d" % (i + 1), "blade_%d_section_%d" % (k + 1, i + 1)); put(o, prev, M); prev = o; o = dup("blade_seg%d_blur" % (i + 1), "blade_%d_blur_%d" % (k + 1, i + 1)); put(o, b, M); blur.append(o)
M = D["tailRotorBlades"].matrix_world @ Matrix.Rotation(math.pi/2, 4, 'Z'); par = D["tailrotor"]; bpy.data.objects.remove(D["tailRotorBlades"]); put(dup("tailRotorBlades_mesh", "tailRotorBlades"), par, M); o = dup("tailRotorBlades_blur", "tailRotorBlades_blurdisc"); put(o, None, M); blur.append(o)
mm = D["mmsMount"]; put(D["MMS"], mm, mm.matrix_world.copy()); put(D["MMS_yaw"], mm, mm.matrix_world @ TR((0, 0, .74))); put(D["MMS_pitch"], D["MMS_yaw"], D["MMS_yaw"].matrix_world.copy()); put(D["MMS_glass"], D["MMS_pitch"], D["MMS_yaw"].matrix_world.copy())
J = json.load(open(os.path.join(W, "kiowa_pylons.json"))); at = J["flareAt"]
with bpy.data.libraries.load(os.path.join(W, "kiowa_pylons.blend")) as (s, d): d.objects = [n for n in s.objects if n.startswith("adapter_")]; racks = d.objects
with bpy.data.libraries.load(os.path.join(W, "kiowa_mast.blend")) as (s, d): d.objects = [n for n in s.objects if n.startswith("mast_")]; masts = d.objects
racks, masts = list(racks), list(masts)
for o in racks + masts: put(o, None, Matrix())
for ob, n in ((o, x) for o in racks + masts for x in ("Kiowa_Pylons", "Kiowa_Mast", "LOD")):                      # library copies get a .001 material: use ours
    for i, m in enumerate(ob.data.materials):
        if m and m.name.split(".")[0] == n: ob.data.materials[i] = bpy.data.materials[n]
for o in list(racks):
    if "flarebucket" in o.name: s = 1 if o.name.endswith("_R") else -1; put(o, D["fuselage_aft"], TR((s*at[0], at[1], at[2] - H0))); o.name = "flarebucket_" + ("R" if s > 0 else "L"); racks.remove(o)
bpy.data.objects.remove(D["rack_rifles"])                                          # the game's own infantry rifles: not ours to hand out
SEG = ("blade_seg", "tailRotorBlades_mesh"); fam = lambda o: [o] + [x for c in o.children for x in fam(c)]
tree = fam(D["Kiowa"]); tree = [o for o in tree if not (o.type == 'EMPTY' and o.name in ("UILogicHolder", "TacScreenAudioSource", "contactSparks", "downwash"))]; extra_ends = ("_col", "_guts", "_int_simple", "_glass_interior")
ex = [o for o in tree if o.name.endswith(extra_ends)]; main = [o for o in tree if o not in ex]; assert not [o for o in main + ex if o.parent and o.parent not in tree]
tri = lambda obs: sum(len(p.vertices) - 2 for o in obs if o.type == 'MESH' for p in o.data.polygons)
def export(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.hide_viewport = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; up(); f = os.path.join(KIT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'MESH', 'EMPTY'}, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False, use_mesh_modifiers=True, bake_anim=False, path_mode='RELATIVE')
    print("KIT", name, len([o for o in obs if o.type == 'MESH']), "meshes", tri(obs), "tris")
for o in main:
    if o.type == 'MESH' and not len(o.data.polygons): print("KIT EMPTY MESH", o.name)
# nose towards Blender's front (-Y), so that it points along +Z in Unity: every mesh and every local position turned half way round, no rotation left on any object
Z2 = Matrix.Rotation(math.pi, 4, 'Z'); up(); loc = {o: o.matrix_parent_inverse @ o.matrix_basis for o in D}
for me in {o.data for o in D if o.type == 'MESH'}: me.transform(Z2)
for o, l in loc.items(): o.matrix_parent_inverse = Matrix(); o.matrix_basis = Z2 @ l @ Z2
up(); export("OH58D_Kiowa", main)
for o in ex: M = o.matrix_world.copy(); o.parent = None; o.matrix_world = M
up(); groups = {"collision": [], "internals": [], "simple_interior": [], "glass_inside": [], "rotor_blur": [b for b in blur if b.parent is None]}
for o in ex: groups["collision" if o.name.endswith("_col") else "internals" if o.name.endswith("_guts") else "simple_interior" if o.name.endswith("_int_simple") else "glass_inside"].append(o)
out = []
for g, obs in groups.items():
    e = empty("extras_" + g, None, Matrix()); out.append(e)
    for o in obs:
        if o.type == 'MESH' and not len(o.data.polygons): continue
        M = o.matrix_world.copy(); put(o, e, M); out += fam(o)
export("OH58D_Kiowa_Extras", out); masts = [o for o in masts if "lod" not in o.name]
for i, o in enumerate(sorted(masts, key=lambda o: o.name)): o.location.x = i*1.5; up()
export("OH58D_Kiowa_MastHeads", masts); keys = sorted({o.name[8:-2] for o in racks})
for o in racks: o.location = ((-.35 if o.name.endswith("R") else .35), 1.0*keys.index(o.name[8:-2]), 0)
export("OH58D_Kiowa_PylonRacks", racks); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, "kit_tmp", "kit.blend"), copy=True)
# ---------------------------------------------------------------- paint guide: every piece of the livery sheet, coloured by part, named, with an arrow to the nose (or up)
NICE = {"Kiowa": "CABIN", "cockpit": "COCKPIT", "nose": "NOSE", "fuselage_aft": "REAR FUSELAGE", "cowl_F": "GEARBOX COWL", "cowl_A": "ENGINE COWL", "tail_F": "BOOM FRONT", "tail_R": "BOOM REAR", "hstab_L": "STABILISER L", "hstab_R": "STABILISER R", "fin": "FIN", "door_L": "DOOR L", "door_R": "DOOR R", "skid_L": "SKID L", "skid_R": "SKID R", "pylon_L": "PYLON L", "pylon_R": "PYLON R", "rotorhub": "ROTOR HEAD", "rotorhub_visible": "ROTOR HEAD", "MMS": "SIGHT COLUMN", "MMS_yaw": "SIGHT NECK", "MMS_pitch": "MAST SIGHT", "exhaust": "EXHAUST", "jammer": "IR BEACON", "tailrotor": "TAIL ROTOR SHAFT"}
S = 4096; svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096" viewBox="0 0 4096 4096">']; lab = []; isl_n = 0; parts = [o for o in main if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == "Kiowa_Skin"]
for pi, o in enumerate(sorted(parts, key=lambda o: o.name)):
    me = o.data; uv = me.uv_layers[0].data; hue = (pi*137.5) % 360; P = [[(uv[l].uv[0]*S, (1 - uv[l].uv[1])*S) for l in p.loop_indices] for p in me.polygons]; key = lambda q: (round(q[0]*4), round(q[1]*4)); own = {}; par = list(range(len(P)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    ed = {}
    for i, q in enumerate(P):
        for a, b in zip(q, q[1:] + q[:1]): ed.setdefault(frozenset((key(a), key(b))), []).append((i, a, b))
    for v in ed.values():
        for x in v[1:]: par[find(x[0])] = find(v[0][0])
    svg.append('<g id="%s"><path d="%s" fill="hsl(%.0f,70%%,55%%)" fill-opacity=".38" stroke="#fff" stroke-opacity=".35" stroke-width=".6"/>' % (o.name, "".join("M" + "L".join("%.1f %.1f" % c for c in q) + "Z" for q in P), hue))
    svg.append('<path d="%s" fill="none" stroke="#000" stroke-width="2.2"/></g>' % "".join("M%.1f %.1fL%.1f %.1f" % (*v[0][1], *v[0][2]) for v in ed.values() if len(v) == 1)); isl = {}
    for i in range(len(P)): isl.setdefault(find(i), []).append(i)
    isl_n += len(isl); R = (Z2 @ o.matrix_world).to_3x3()
    for fs in isl.values():
        ar = 0; nn = Vector(); g = {'FWD': Vector((0, 0)), 'UP': Vector((0, 0))}; xs, ys = [c[0] for i in fs for c in P[i]], [c[1] for i in fs for c in P[i]]; cx = cy = 0
        for i in fs:
            p = me.polygons[i]; q = P[i]; v = [R @ me.vertices[k].co for k in p.vertices]
            for k in range(1, len(q) - 1):
                a1, a2 = Vector(q[k]) - Vector(q[0]), Vector(q[k+1]) - Vector(q[0]); e1, e2 = v[k] - v[0], v[k+1] - v[0]; s = abs(a1.x*a2.y - a1.y*a2.x)/2; ar += s; cx += s*(q[0][0] + q[k][0] + q[k+1][0])/3; cy += s*(q[0][1] + q[k][1] + q[k+1][1])/3; G = e1.dot(e1), e1.dot(e2), e2.dot(e2); dt = G[0]*G[2] - G[1]**2; nn += e1.cross(e2)
                if dt < 1e-14: continue
                for n, d in (('FWD', Vector((0, 1, 0))), ('UP', Vector((0, 0, 1)))): b1, b2 = d.dot(e1), d.dot(e2); g[n] += s*(a1*((b1*G[2] - b2*G[1])/dt) + a2*((b2*G[0] - b1*G[1])/dt))
        sm = o.name.startswith("MMS")                       # the sight is many small pieces: short names, smaller letters allowed
        if ar < (350 if sm else 2500): continue
        w, h = max(xs) - min(xs), max(ys) - min(ys); cx /= ar; cy /= ar; nn.normalize(); side = ""
        if not o.name.endswith(("_L", "_R")) : side = " right" if nn.x > .6 else " left" if nn.x < -.6 else " top" if nn.z > .6 else " underside" if nn.z < -.6 else " front" if nn.y > .6 else " back" if nn.y < -.6 else ""
        elif abs(nn.z) > .6: side = " top" if nn.z > 0 else " underside"
        elif abs(nn.x) > .6 and o.name.startswith("door"): side = " outside" if nn.x*(1 if o.name.endswith("_R") else -1) > 0 else " inside"
        t = NICE.get(o.name, o.name) + side; rot = h > 1.6*w; t = {"MMS": "COLUMN", "MMS_yaw": "NECK"}.get(o.name, "SIGHT") if sm else t; long_, sh = (h, w) if rot else (w, h); fsz = min(long_*.92/(.62*len(t)), sh*.55, 54)
        if fsz < (5.5 if sm else 9): continue
        lab.append('<g transform="translate(%.0f %.0f)%s" ><text text-anchor="middle" dominant-baseline="central" font-family="Arial" font-weight="700" font-size="%.1f" fill="#fff" stroke="#000" stroke-width="%.1f" paint-order="stroke">%s</text></g>' % (cx, cy, " rotate(-90)" if rot else "", fsz, fsz*.16, t))
        n = 'FWD' if g['FWD'].length >= .55*g['UP'].length else 'UP'; v = g[n]
        if v.length > 0 and sh > 60: v = v.normalized(); l = min(90, sh*.3); off = Vector((-v.y, v.x))*(fsz*.9 if abs(v.x if not rot else v.y) > .5 else 0) + v*(fsz*.9 if abs(v.x if not rot else v.y) <= .5 else 0); a = Vector((cx, cy)) + off; b = a + v*l; c = Vector((-v.y, v.x))*l*.16; tip = b + v*l*.28; f2 = max(11, min(24, l*.3)); tx = tip + v*f2*1.1; lab.append('<path d="M%.0f %.0fL%.0f %.0fM%.0f %.0fL%.0f %.0fL%.0f %.0fZ" fill="#ffe000" stroke="#ffe000" stroke-width="4"/><text x="%.0f" y="%.0f" text-anchor="middle" dominant-baseline="central" font-family="Arial" font-weight="700" font-size="%.0f" fill="#ffe000" stroke="#000" stroke-width="3" paint-order="stroke">%s</text>' % (*a, *b, *(b + c), *(b - c), *tip, *tx, f2, n))
svg += lab + ['</svg>']; os.makedirs(os.path.join(KIT, "Livery_Template"), exist_ok=True); open(os.path.join(KIT, "Livery_Template", "uv_guide.svg"), "w").write("\n".join(svg)); print("KIT GUIDE", len(parts), "parts", isl_n, "islands", len(lab), "labels")
