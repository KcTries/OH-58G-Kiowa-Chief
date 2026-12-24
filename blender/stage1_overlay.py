# Stage 1: rough exterior + ortho renders aligned to the 3-view for overlay checks.
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Vector, Matrix
import importlib, kgeo, kshape
importlib.reload(kgeo); importlib.reload(kshape)
from kgeo import *
from kshape import *

OUT = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

obs = []
obs.append(build_pod())
obs.append(build_doghouse(1.46, -2.35, "doghouse"))
obs.append(build_deck_lip("lip"))
obs.append(build_boom(BOOM_Z, BOOM_END, "boom"))
obs.append(build_driveshaft_cover(BOOM_Z + 0.05, -6.45, "dscover"))
fp = fin_points()
def finwing(name, rle, tle, rte, tte, thick=0.12):
    rc = abs(rte[0]-rle[0]); tc = abs(tte[0]-tle[0])
    return wing(name, (0, rle[0], rle[1]), (0, tle[0], tle[1]), rc, tc, thick,
                (0, 0, 1), (0, -1, 0), (1, 0, 0))
obs.append(finwing("fin_up", fp['up_root_le'], fp['up_tip_le'], fp['up_root_te'], fp['up_tip_te']))
obs.append(finwing("fin_dn", fp['dn_root_le'], fp['dn_tip_le'], fp['dn_root_te'], fp['dn_tip_te']))
hs = HSTAB
obs.append(wing("hstab", (-hs['half_span'], hs['z_le'], hs['h']), (hs['half_span'], hs['z_le'], hs['h']),
                hs['chord'], hs['chord'], 0.10, (1, 0, 0), (0, -1, 0), (0, 0, 1), camber=-0.03))
for s in (1, -1):
    obs.append(tube_path("skid", skid_path(s), SKID_R))
for z in (1.43, -0.13):
    obs.append(tube_path("xtube", cross_tube_path(z), 0.04))
obs.append(tube_path("tailskid", [Vector((0, -6.72, 0.95)), Vector((0, -7.3, 0.78)), Vector((0, -7.79, 0.64))], 0.02))
# mast / hub / blades
obs.append(cylinder("mast", (0, 0, 2.40), (0, 0, HUB_H + 0.05), 0.085))
obs.append(cylinder("swash", (0, 0, 2.62), (0, 0, 2.70), 0.24))
obs.append(cylinder("hub", (0, 0, HUB_H - 0.05), (0, 0, HUB_H + 0.06), 0.30))
for ang in (0, 90, 180, 270):
    a = math.radians(ang)
    d = Vector((math.sin(a), math.cos(a), 0))
    obs.append(wing("blade", Vector((0, 0, HUB_H)) + d*0.42, Vector((0, 0, HUB_H)) + d*5.335, 0.27, 0.27, 0.10,
                    d, d.cross(Vector((0, 0, 1))), (0, 0, 1)))
obs.append(cylinder("mmspost", (0, 0, HUB_H + 0.06), (0, 0, 3.75), 0.19, 0.09))
obs.append(sphere("mms", MMS_C, MMS_R))
obs.append(cylinder("trdisk", TR_HUB, TR_HUB + Vector((-0.02, 0, 0)), TR_R, seg=32))
for o in obs:
    smooth(o)

# ---- renders ----
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (0.1, 0.35, 1.0)
sc.render.film_transparent = True
sc.render.resolution_x = 2400; sc.render.resolution_y = 1423
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'

def cam(name, pos, look, up, scale):
    c = bpy.data.cameras.new(name); c.type = 'ORTHO'; c.ortho_scale = scale
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o)
    look = Vector(look).normalized(); up = Vector(up).normalized()
    right = look.cross(up).normalized(); up = right.cross(look).normalized()
    m = Matrix((right, up, -look)).transposed().to_4x4()
    m.translation = Vector(pos)
    o.matrix_world = m
    return o

views = {
    "side":  cam("cs", (-50, (655-1200)/111.3, (1178-711.5)/111.3), (1, 0, 0), (0, 0, 1), 2400/111.3),
    "front": cam("cf", ((664-1200)/106.0, 50, (517-711.5)/106.0), (0, -1, 0), (0, 0, 1), 2400/106.0),
    "top":   cam("ct", ((1200-1932)/108.8, (127 + NOSE_Z*108.8 - 711.5)/108.8, 50), (0, 0, -1), (0, 1, 0), 2400/108.8),
}
for k, c in views.items():
    sc.camera = c
    sc.render.filepath = os.path.join(OUT, "ov_%s.png" % k)
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "stage1.blend"))
