# outline match of LOD1 against the full model, from side / top / front / 3 diagonals (rotor blades left out, as vanilla does)
import bpy, json, numpy as np, math
from mathutils import Vector, Matrix
S=r"C:\Users\user\AppData\Local\Temp\claude\s\941897780529\scratchpad"; W=r"C:\Users\user\Desktop\KiowaMod\work"
def van(pf):
    A=[];B=[]
    for d in json.load(open(S+r"\van\parts\%s_mesh.json"%pf)):
        if d["name"].startswith("segment") or not d["tri"]: continue
        A.append((np.array(d["v"])[:,[0,2,1]],np.array(d["tri"])))
    for d in json.load(open(S+r"\van\parts\%s_lod.json"%pf)): B.append((np.array(d["v"])[:,[0,2,1]],np.array(d["tri"])))
    return A,B
def kio():
    A=[];B=[]; bpy.ops.wm.open_mainfile(filepath=W+r"\kiowa_kspace.blend"); bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type!="MESH" or not len(o.data.polygons) or not o.data.materials or any(k in o.data.materials[0].name for k in ("Blur","Rotor")) or o.name.startswith("MMS"): continue
        o.data.calc_loop_triangles(); A.append((np.array([o.matrix_world@v.co for v in o.data.vertices]),np.array([t.vertices[:] for t in o.data.loop_triangles])))
    for d in json.load(open(W+r"\kiowa_lod_mesh.json")):
        if d["name"]!="MMS_lod1": B.append((np.array(d["v"]),np.array(d["tri"])))
    return A,B
VIEW={"side":(90,0),"top":(0,90),"front":(0,0),"front34":(40,12),"rear34":(140,25),"low":(60,-25)}
def mask(M,az,el,lo,px,n):
    a,e=math.radians(az),math.radians(el); d=np.array((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
    r=np.array((math.cos(a),-math.sin(a),0)); u=np.cross(d,r)*1.0
    img=np.zeros((n,n),bool)
    for v,t in M:
        p=np.stack([v@r,v@u],1); q=((p-lo)/px)[t]
        for T in q:
            x0,y0=np.floor(T.min(0)).astype(int); x1,y1=np.ceil(T.max(0)).astype(int)+1
            x0=max(x0,0);y0=max(y0,0);x1=min(x1,n);y1=min(y1,n)
            if x1<=x0 or y1<=y0: continue
            X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); E=[]
            for i in range(3):
                a_,b_=T[i],T[(i+1)%3]; E.append((b_[0]-a_[0])*(Y-a_[1])-(b_[1]-a_[1])*(X-a_[0]))
            E=np.array(E); img[y0:y1,x0:x1]|=(E>=0).all(0)|(E<=0).all(0)
    return img
import sys; WHO=sys.argv[-1]; A,B={"Chicane":lambda:van("AttackHelo1"),"Ibis":lambda:van("UtilityHelo1"),"Kiowa":kio}[WHO]()
for nm in (WHO,):
    P=np.concatenate([v for v,t in A]); c=(P.max(0)+P.min(0))/2; size=np.linalg.norm(P.max(0)-P.min(0)); A=[(v-c,t) for v,t in A]; B=[(v-c,t) for v,t in B]
    n=300; px=size/n; out=[]
    for k,(az,el) in VIEW.items():
        a=mask(A,az,el,-size/2,px,n); b=mask(B,az,el,-size/2,px,n); out.append((k,(a&b).sum()/(a|b).sum()))
    print("SIL %-8s tris %6d -> %4d  "%(nm,sum(len(t) for v,t in A),sum(len(t) for v,t in B))+"  ".join("%s %.0f%%"%(k,x*100) for k,x in out)+"  mean %.0f%%"%(100*sum(x for k,x in out)/len(out)),flush=True)
