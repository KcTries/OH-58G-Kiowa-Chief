import bpy, math; from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\user\Desktop\KiowaMod\work\kiowa_kspace.blend"); C=Vector((0,0,4.06)); I=Matrix.Identity(4)
D=[]
for i in range(1500):
    z=1-(2*i+1)/1500; r=math.sqrt(1-z*z); D.append(Vector((r*math.cos(i*2.399963),r*math.sin(i*2.399963),z)))
bpy.context.view_layer.update()
for a in (-30,-20,-10,0,10,20,30):
    M=Matrix.Translation(C)@Matrix.Rotation(math.radians(-a),4,'X')@Matrix.Translation(-C); V=[];F=[];T=[]
    for n,X in (("MMS",I),("MMS_yaw",I),("MMS_pitch",M),("MMS_glass",M)):
        o=bpy.data.objects[n]; b=len(V); V+=[X@(o.matrix_world@v.co) for v in o.data.vertices]; F+=[[b+i for i in p.vertices] for p in o.data.polygons]; T+=[n]*len(o.data.polygons)
    t=BVHTree.FromPolygons(V,F); back={}; top=0; tot=0
    for d in D:
        s=d.orthogonal().normalized(); u=d.cross(s)
        for i in range(-6,7):
            for j in range(-6,7):
                q=C+Vector((0,0,-.12))+s*(i*.06+.007)+u*(j*.06+.011)+d*3
                h=t.ray_cast(q,-d,6)
                if h[0] is None: continue
                tot+=1
                if h[1].dot(d)<-0.02: back[T[h[2]]]=back.get(T[h[2]],0)+1
                if T[h[2]]=="MMS_yaw" and h[0].z>3.80: top+=1
    print("VIS tilt %+d: rays %d, hole (inside of a face seen) %s, neck top showing %d"%(a,tot,back or 0,top),flush=True)
