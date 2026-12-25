# kmms2swap.py -- <workdir> : puts the finished mast sight (mms2/mms2_uv.blend) into kiowa_kspace.blend and kiowa_export.blend and rewrites Kiowa_Parts.fbx.
# The aircraft itself is not exported again, so its paint layout, and with it everyone's liveries, stays as it is.
import bpy, sys, os, hashlib, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); W = sys.argv[sys.argv.index("--") + 1]
from kshape import MMS_C
src = open(os.path.join(HERE, "build_kiowa.py")).read(); i = src.rstrip().rfind("\nmain()"); K = {"__file__": os.path.join(HERE, "build_kiowa.py"), "__name__": "kbuild"}; exec(compile(src[:i], "build_kiowa.py", "exec"), K)
FOOT = Vector((0, 0, 3.20)); PARTS = {"MMS": FOOT, "MMS_yaw": MMS_C, "MMS_pitch": MMS_C, "MMS_glass": MMS_C}
def digest(o): me = o.data; a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); u = np.zeros(len(me.loops)*2, np.float32); me.uv_layers[0].data.foreach_get("uv", u) if me.uv_layers else None; return hashlib.md5(a.tobytes() + u.tobytes()).hexdigest()
for f in ("kiowa_kspace.blend", "kiowa_export.blend"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(W, f)); D = bpy.data.objects; before = {o.name: digest(o) for o in D if o.type == 'MESH' and o.name not in PARTS}
    with bpy.data.libraries.load(os.path.join(W, "mms2", "mms2_uv.blend")) as (a, b): b.objects = ["MMS2" + n[3:] for n in PARTS]
    for (n, at), new in zip(PARTS.items(), b.objects):
        o = D[n]; old = o.data; mats = list(old.materials); me = new.data; assert (new.location - MMS_C).length < 1e-5, "ball centre differs from kshape.MMS_C"
        if n == "MMS": me.transform(Matrix.Translation(MMS_C - FOOT))
        if not me.uv_layers: me.uv_layers.new(name="UVMap")
        me.materials.clear(); [me.materials.append(m) for m in mats]; o.data = me; me.name = n; K["set_region"](o, K["REGION"]["skin"]); D.remove(new); bpy.data.meshes.remove(old)
        if f.startswith("kiowa_k"): o.location = at
        print("SWAP", f, n, len(me.polygons), "tris")
    bpy.context.view_layer.update(); after = {o.name: digest(o) for o in D if o.type == 'MESH' and o.name not in PARTS}; print("SWAP others unchanged:", before == after, len(after))
    bpy.ops.wm.save_mainfile()
T = [o for o in D if o.type == 'MESH' and o.name.startswith(("blade_seg", "tailRotorBlades", "MMS"))]; print("SWAP parts file:", sorted(o.name for o in T)); K["export_fbx"](os.path.join(W, "Kiowa_Parts.fbx"), T)
