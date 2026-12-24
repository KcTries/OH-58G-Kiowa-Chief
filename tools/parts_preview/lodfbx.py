# re-import the exported file: names, sizes and positions must land on the full parts once each shell is put at its part's pivot
import bpy,json; from mathutils import Vector
W=r"C:\Users\user\Desktop\KiowaMod\work"; bpy.ops.wm.open_mainfile(filepath=W+r"\kiowa_export.blend"); bpy.context.view_layer.update(); J=json.load(open(W+r"\kiowa_lod.json")); D=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=W+r"\Kiowa_LOD.fbx",use_custom_normals=True); bpy.context.view_layer.update(); N={o.name:o for o in bpy.data.objects if o not in D}; bad=0
def box(o,off=Vector()):
    p=[o.matrix_world@v.co+off for v in o.data.vertices]; return [f(q[i] for q in p) for i in range(3) for f in (min,max)]
for n,j in J.items():
    o=N[n]; par=bpy.data.objects.get(j["part"])
    e=[(-1)**(k+1)*1 for k in range(6)]
    if n=="MMS_lod1": continue
    a=box(o,par.matrix_world.translation); names=[j["part"]]+([j["part"]+"_visible"] if n.startswith("rotorhub") else [])+(["door_L","door_R","cockpit_glass"] if j["part"]=="cockpit" else [])+(["nose_glass"] if n.startswith("nose") else [])
    F=[box(bpy.data.objects[k]) for k in names if bpy.data.objects[k].type=="MESH"]; b=[(min,max)[i%2](f[i] for f in F) for i in range(6)]
    over=max([b[i]-a[i] for i in (0,2,4)]+[a[i]-b[i] for i in (1,3,5)]); ok=over<.005; bad+=not ok
    if not ok: print("FBX BAD",n,"sticks out %.3f"%over,[round(x,2) for x in a],[round(x,2) for x in b])
print("FBX",len(N),"shells, outside their part:",bad,"loose/open edges:",sum(1 for o in N.values() for e in o.data.edges if sum(1 for p in o.data.polygons if e.key in p.edge_keys)!=2))
