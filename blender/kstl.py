# blender -b -P kstl.py -- <kiowa_kspace.blend> <out.bin> : outer shape of the Kiowa as raw triangles for the wind tunnel: float32 x9 + label (1 airframe, 2 rotor mast + hub, 3 mast sight)
import bpy, sys, struct, array
A=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); out=array.array('f'); n={}
OK={"Kiowa_Skin","Kiowa_Glass","Kiowa_Vent"}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.polygons or not o.data.materials or not o.data.materials[0] or o.data.materials[0].name not in OK or o.name.startswith("lamp_"): continue
    lab=3 if o.name.startswith("MMS") else 2 if o.name.startswith("rotorhub") else 6 if o.name.startswith("pylon_") else 1; me=o.data; me.calc_loop_triangles(); M=o.matrix_world; V=[M@v.co for v in me.vertices]
    for t in me.loop_triangles:
        for i in t.vertices: out.extend(V[i])
        out.append(lab)
    n[lab]=n.get(lab,0)+len(me.loop_triangles)
out.tofile(open(A[1],'wb')); print("TRIS",n)
# the radar and jammer heads, standing where the sight stands (labels 4 and 5)
bpy.ops.wm.open_mainfile(filepath=A[0].replace("kspace","mast"))
for nm,lab in (("mast_radar",4),("mast_jammer",5)):
    o=bpy.data.objects[nm]; me=o.data; me.calc_loop_triangles(); V=[o.matrix_world@v.co for v in me.vertices]
    for t in me.loop_triangles:
        for i in t.vertices: out.extend((V[i].x,V[i].y,V[i].z+3.20))
        out.append(lab)
out.tofile(open(A[1],'wb'))
