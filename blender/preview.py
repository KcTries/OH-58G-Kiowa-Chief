# Preview render helpers (Workbench) - perspective views around the model.
import bpy, math, os
from mathutils import Vector, Matrix

def look_cam(name, pos, target, lens=50, ortho=None):
    sc = bpy.context.scene
    c = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    c.lens = lens; c.clip_end = 500
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    o = bpy.data.objects.get(name) or bpy.data.objects.new(name, c)
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    look = (Vector(target) - Vector(pos)).normalized()
    up = Vector((0, 0, 1))
    right = look.cross(up).normalized(); up = right.cross(look).normalized()
    m = Matrix((right, up, -look)).transposed().to_4x4(); m.translation = Vector(pos)
    o.matrix_world = m
    return o

def setup_workbench(res=(1280, 800), color_type='MATERIAL', cavity=True, outline=True):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = color_type
    sh.show_cavity = cavity; sh.show_object_outline = outline
    sh.show_shadows = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'

def render(path, cam):
    sc = bpy.context.scene
    sc.camera = cam; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

STD_VIEWS = {
    "fl": ((-7.5, 8.0, 3.2), (0, 0.4, 1.5), 40),
    "fr": ((7.0, 6.5, 2.0), (0, 0.4, 1.4), 40),
    "rl": ((-8.0, -9.0, 4.5), (0, -2.5, 1.6), 40),
    "nose": ((-2.2, 5.5, 1.5), (0, 2.2, 1.2), 45),
    "top": ((-4.0, 2.0, 7.0), (0, 0.5, 1.8), 40),
}

def render_views(outdir, prefix, views=STD_VIEWS):
    for k, (p, t, lens) in views.items():
        render(os.path.join(outdir, "%s_%s.png" % (prefix, k)), look_cam("cam_" + k, p, t, lens))
