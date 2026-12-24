# sweep the ball through its travel: does it touch the fixed column, does the neck ever show through, is the lens where the camera looks
import bpy, math, numpy as np; from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\user\Desktop\KiowaMod\work\kiowa_kspace.blend"); C=Vector((0,0,4.06)); O={n:bpy.data.objects[n] for n in ("MMS","MMS_yaw","MMS_pitch","MMS_glass")}
for n,o in O.items(): print("SIGHT",n,"tris",sum(len(p.vertices)-2 for p in o.data.polygons),"origin",tuple(round(x,3) for x in o.location), "uv", bool(o.data.uv_layers), "mat", o.data.materials[0].name)
def tree(o,M): return BVHTree.FromPolygons([M@(o.matrix_world@v.co) for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
I=Matrix.Identity(4); col=tree(O["MMS"],I); neckv=[O["MMS_yaw"].matrix_world@v.co for v in O["MMS_yaw"].data.vertices]; top=[v for v in neckv if v.z>3.85]; low=[v for v in neckv if v.z<3.705]
def inside(t,p):
    n=0
    for d in (Vector((.31,.17,.93)).normalized(),Vector((-.5,.4,.77)).normalized(),Vector((.2,-.7,.68)).normalized()):
        k=0; q=p.copy()
        while True:
            h=t.ray_cast(q,d,5)
            if h[0] is None: break
            k+=1; q=h[0]+d*1e-4
        n+=k%2
    return n>=2
for a in range(-30,31,10):           # + = looking down, as in the game
    M=Matrix.Translation(C)@Matrix.Rotation(math.radians(-a),4,'X')@Matrix.Translation(-C); b=tree(O["MMS_pitch"],M)
    zs=min((M@(O["MMS_pitch"].matrix_world@v.co)).z for v in O["MMS_pitch"].data.vertices)
    print("SIGHT tilt %+d: touches column %s, neck top inside ball %d/%d, neck base clear %d/%d, lowest ball point %.3f"%(a,bool(b.overlap(col)),sum(inside(b,p) for p in top),len(top),sum(not inside(b,p) for p in low),len(low),zs))
