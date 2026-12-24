# Close-up check renders of the K-space model (workbench).
# blender -b -P kcheck.py -- <workdir> name:px,py,pz:tx,ty,tz:lens [...]
import bpy, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from kshape import TR_HUB
from preview import look_cam, render, setup_workbench
args = sys.argv[sys.argv.index("--") + 1:]
WORK = args[0]
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "kiowa_kspace.blend"))
setup_workbench((1000, 700))
bpy.context.scene.display.shading.show_xray = False
for o in bpy.data.objects:
    if o.type == 'MESH' and ("blur" in o.name or o.name.endswith("_col")): o.hide_render = True
if '--noshadow' in args: bpy.context.scene.display.shading.show_shadows = False
# place copies of the rotor templates (built at the origin in their hinge / hub frames)
import math
from mathutils import Matrix, Vector
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith(('blade_seg', 'tailRotorBlades')): o.hide_render = True
for k in range(4):
    a = math.radians(45 + 90*k)
    hinge = Vector((0.42*math.sin(a), 0.42*math.cos(a), 3.10))
    for i in range(4):
        src = bpy.data.objects.get('blade_seg%d' % (i+1))
        if src is None: continue
        c = src.copy(); sc.collection.objects.link(c); c.hide_render = False
        c.matrix_world = Matrix.Translation(hinge) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, 1.229*i, 0))
tr = bpy.data.objects.get('tailRotorBlades_mesh')
if tr:
    c = tr.copy(); sc.collection.objects.link(c); c.hide_render = False
    c.matrix_world = Matrix.Translation(TR_HUB) @ Matrix.Rotation(math.pi/2, 4, 'Z')
for a_ in args:
    if a_.startswith('--hide='):
        for nm in a_[7:].split(','):
            o_ = bpy.data.objects.get(nm)
            if o_: o_.hide_render = True
FP = '--fp' in (sys.argv if 'args' not in globals() else args)
for o in bpy.data.objects:                       # same swap the game makes: detailed interior in first person, simple one from outside
    if o.type != 'MESH' or not o.data.materials or not o.data.materials[0]: continue
    mn = o.data.materials[0].name
    if (mn in ('Kiowa_Cockpit', 'Kiowa_TacScreen', 'Kiowa_Warning', 'Kiowa_GlassInterior') and not FP) or (mn == 'Kiowa_SimpleInterior' and FP): o.hide_render = True
if '--regions' in args:                       # colour faces by texture region (dark openings, primer, lights...)
    COL = {0: (.30,.33,.24), 1: (.10,.10,.10), 2: (.8,.05,.05), 3: (.05,.7,.1), 4: (.9,.9,.8), 5: (.03,.03,.03), 6: (.012,.012,.012),
           7: (.008,.008,.008), 8: (.5,.5,.48), 9: (.42,.40,.08), 23: (.75,.35,.62), 24: (.50,.68,.30), 25: (.80,.42,.12), 26: (.85,.55,.03), 40: (.05,.055,.06), 41: (.11,.12,.125), 42: (.17,.19,.17), 43: (.035,.036,.04), 44: (.20,.215,.23), 45: (.03,.14,.11), 46: (.10,.11,.09), 47: (.65,.55,.2), 27: (.05,.22,.6), 30: (.05,.05,.05), 20: (.13,.14,.12)}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        me = o.data; a = me.attributes.get('region'); glass = any(m and 'Glass' in m.name for m in me.materials)
        ca = me.color_attributes.new('rc', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = ca
        for p in me.polygons:
            c = (.10,.16,.20) if glass else COL.get(int(round(a.data[p.index].value)) if a else 0, (.3,.3,.3))
            for li in p.loop_indices: ca.data[li].color = (*c, 1)
    bpy.context.scene.display.shading.color_type = 'VERTEX'
    bpy.context.scene.display.shading.background_type = 'VIEWPORT'
    bpy.context.scene.display.shading.background_color = (.55,.62,.70)
RED = '--red' in args
if RED:
    bpy.context.scene.display.shading.color_type = 'OBJECT'
    for o in bpy.data.objects:
        if o.type == 'MESH':
            mats = [m.name for m in o.data.materials if m]
            o.color = (1, 0.05, 0.05, 1) if any('Cockpit' in m for m in mats) else (0.6, 0.62, 0.55, 1)
for spec in [a for a in args[1:] if not a.startswith('--')]:
    n, p, t, lens = spec.split(":")
    p = tuple(float(x) for x in p.split(",")); t = tuple(float(x) for x in t.split(","))
    render(os.path.join(WORK, "chk_%s.png" % n), look_cam("cam_" + n, p, t, float(lens)))
print("CHECK DONE")
