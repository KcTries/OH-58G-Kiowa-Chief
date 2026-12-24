# Opens the viewport on the nose in Material Preview shading
import bpy
from mathutils import Vector
def go():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type != 'VIEW_3D': continue
            s = a.spaces.active; s.shading.type = 'MATERIAL'; s.overlay.show_relationship_lines = False; s.clip_end = 500
            r = s.region_3d; r.view_perspective = 'PERSP'; r.view_location = Vector((0, 1.0, 1.4)); r.view_distance = 9.0
            r.view_rotation = (Vector((-0.62, 0.75, 0.22))).to_track_quat('Z', 'Y')
    return None
bpy.app.timers.register(go, first_interval=1.0)
