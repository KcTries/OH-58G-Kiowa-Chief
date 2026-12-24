# Textured viewing copy: blender -b -P kview.py -- <workdir> <texdir> <livery> --glass=0.35  -> KiowaMod/Kiowa_view.blend
import bpy, os
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kpaintprev.py")
exec(compile(open(src, encoding="utf8").read(), src, "exec"))
def coll(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
C = {"Aircraft": coll("Aircraft (outside view)"), "FP": coll("First-person cockpit (hidden)"), "X": coll("Collision and spares (hidden)")}
for o in list(bpy.data.objects):
    if o in (sun, go): continue
    k = "Aircraft"
    if o.type == 'MESH' and o.hide_render:
        k = "FP" if o.data.materials and o.data.materials[0] and o.data.materials[0].name in ('Kiowa_Cockpit', 'Kiowa_TacScreen', 'Kiowa_Warning', 'Kiowa_GlassInterior') else "X"
        o.hide_render = False
    elif o.type == 'EMPTY': k = "X"
    for c in list(o.users_collection): c.objects.unlink(o)
    C[k].objects.link(o)
for k in ("FP", "X"): C[k].hide_viewport = C[k].hide_render = True
go.hide_viewport = go.hide_render = True
out_ = os.path.join(os.path.dirname(os.path.abspath(WORK)), "Kiowa_view.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_, compress=True)
print("VIEW", {c.name: len(c.objects) for c in C.values()}, out_, "missing", [i.name for i in bpy.data.images if i.source == 'FILE' and not os.path.exists(bpy.path.abspath(i.filepath))])
