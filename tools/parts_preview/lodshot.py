# lodshot.py -- <Kiowa|Chicane|Ibis> : full model and LOD1 as grey clay, front 3/4 and rear 3/4, plus real size at the swap distance (1080p)
import bpy, sys, json, math, numpy as np; from mathutils import Vector
WHO=sys.argv[-1]; S=r"C:\Users\user\AppData\Local\Temp\claude\s\941897780529\scratchpad"; W=r"C:\Users\user\Desktop\KiowaMod\work"
if WHO=="Kiowa": bpy.ops.wm.open_mainfile(filepath=W+r"\kiowa_kspace.blend")
else: bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def mk(n,c):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); return m
G=mk("clay",(.42,.44,.36)); L=mk("lodc",(.42,.44,.36)); Q=mk("glass_c",(.10,.13,.17))
near=[];far=[]
def add(d,m,lst):
    me=bpy.data.meshes.new("m"); me.from_pydata([tuple(v) for v in d["v"]],[],[tuple(t) for t in d["tri"]]); me.materials.append(m); o=bpy.data.objects.new("m",me); sc.collection.objects.link(o); lst.append(o); return o
if WHO=="Kiowa":
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(bpy.data.objects):
        nm=o.data.materials[0].name if o.type=='MESH' and len(o.data.polygons) and o.data.materials else ""
        if not nm or any(k in nm for k in ("Blur","Rotor","Interior","Cockpit","Guts")) or o.name.startswith("MMS"): o.hide_render=True; continue
        g="Glass" in nm; o.data.materials.clear(); o.data.materials.append(Q if g else G); o.hide_render=False; near.append(o)
    J=json.load(open(W+r"\kiowa_lod_mesh.json"))
    for d in J:
        if d["name"]!="MMS_lod1": add(d,Q if d["mat"]=="Mirror" else L,far)
else:
    pf={"Chicane":"AttackHelo1","Ibis":"UtilityHelo1"}[WHO]
    for f,l in (("_mesh",near),("_lod",far)):
        for d in json.load(open(S+r"\van\parts\%s%s.json"%(pf,f))):
            if d["name"].startswith("segment") or not d["tri"]: continue
            d["v"]=[(v[0],v[2],v[1]) for v in d["v"]]; d["tri"]=[(t[0],t[2],t[1]) for t in d["tri"]]
            o=add(d,Q if d["name"]=="canopy_lod1" else G,l)
bpy.context.view_layer.update()
P=np.array([o.matrix_world@Vector(c) for o in near for c in o.bound_box]); c=Vector((P.max(0)+P.min(0))/2); R=float(np.linalg.norm(P.max(0)-P.min(0)))
sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'; sh.show_cavity=False; sh.show_shadows=False; sh.show_backface_culling=False
sc.render.film_transparent=False; sc.world=sc.world or bpy.data.worlds.new("w"); sh.background_type='VIEWPORT'; sh.background_color=(.62,.68,.74); sc.view_settings.view_transform='Standard'
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
def shot(n,az,el,dist,fov,w,h):
    a,e=math.radians(az),math.radians(el); d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))); cam.location=c+d*dist; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.angle=math.radians(fov); cam.data.clip_end=5000; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.filepath=n; bpy.ops.render.render(write_still=True)
for tag,on,off in (("lod0",near,far),("lod1",far,near)):
    for o in on: o.hide_render=False
    for o in off: o.hide_render=True
    for v,az in (("f",40),("r",140)): shot(W+r"\fpt\lod_%s_%s_%s.png"%(WHO,tag,v),az,12,R*2.0,34,640,400)
    # at the swap: the vanilla threshold is 4-5 % of the screen height -> on 1080 lines
    size,th={"Kiowa":(11.4,.04),"Chicane":(16.55,.04),"Ibis":(14.67,.05)}[WHO]; dist=size/(2*th*math.tan(math.radians(30)))
    f=2*math.degrees(math.atan(math.tan(math.radians(30))*110/1080)); shot(W+r"\fpt\lod_%s_%s_far.png"%(WHO,tag),40,12,dist,2*math.degrees(math.atan(math.tan(math.radians(f/2))*160/110)),160,110)
    print("SHOT",WHO,tag,"swap at %.0f m"%dist,flush=True)
