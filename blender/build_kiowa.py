# OH-58D Kiowa Warrior - full model build.
# blender -b -P build_kiowa.py -- <outdir> [--preview] [--export]
# Builds in K-space (X right, Y fwd, Z AGL), merges geometry into game parts, sets pivots, converts to the
# export frame (front = +Y, origin at H0 above ground on the mast axis) and exports FBX + pivot JSON.
import bpy, bmesh, sys, os, math, json
DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
import importlib, kgeo, kshape, kparts, kext, kint, kint_simple, kint_fp, krotor, preview
for m in (kgeo, kshape, kparts, kext, kint, kint_simple, kint_fp, krotor, preview): importlib.reload(m)
from mathutils import Vector, Matrix
from kgeo import *
from kshape import *
from kparts import build_pod_split, NOSE_Y, AFT_Y
from kguts import build_guts, add_inner_skin
from kext import *
from kint import EYE, SEAT_X
from kint_fp import build_interior
from kint_simple import build_simple, simple_shell, door_furniture, paint_palette, write_palette
from krotor import build_blade_templates, HINGE_R

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(DIR), "work")
DO_PREVIEW = "--preview" in argv
DO_EXPORT = "--export" in argv
if DO_EXPORT and "--new-layout" not in argv: sys.exit("STOP: an export repacks the paint layout and scrambles every livery people have made. Add --new-layout only if that is intended (then run kmms2swap.py after it).")
H0 = 1.25                      # Unity origin height above ground

# material groups -> export material names
GROUP = {"skin": "Kiowa_Skin", "light_red": "Kiowa_Skin", "light_green": "Kiowa_Skin", "light_white": "Kiowa_Skin",
         "cockpit": "Kiowa_Cockpit", "cushion": "Kiowa_Cockpit", "strap": "Kiowa_Cockpit", "panelface": "Kiowa_Cockpit",
         "avionics": "Kiowa_Cockpit", "rubber": "Kiowa_Cockpit", "gauge": "Kiowa_Cockpit", "screen": "Kiowa_Cockpit",
         "interior": "Kiowa_Cockpit", "simple": "Kiowa_SimpleInterior",
         "glass": "Kiowa_Glass", "glass_int": "Kiowa_GlassInterior", "mmsglass": "Kiowa_Glass", "vent": "Kiowa_Vent",
         "rotor": "Kiowa_Rotor", "rotorblur": "Kiowa_RotorBlur", "trblur": "Kiowa_RotorBlur",
         "soldier": "Kiowa_Rifle", "tacscreen": "Kiowa_TacScreen", "warn": "Kiowa_Warning", "mms": "Kiowa_MMS", "guts": "Kiowa_Guts"}
# region ids baked into the textures (face attribute "region")
REGION = {"skin": 0, "metal": 1, "light_red": 2, "light_green": 3, "light_white": 4, "rubber_ext": 5, "soot": 6,
          "recess": 7, "bare": 8, "primer": 9, "jam_pink": 23, "jam_green": 24, "jam_amber": 25, "yellow": 26, "blue": 27, "gear": 28,
          "cockpit": 10, "cushion": 11, "strap": 12, "panelface": 13, "avionics": 14, "rubber": 15, "gauge": 16,
          "screen": 17, "interior": 18, "mms": 20, "rotor": 30}
PREVIEW_COL = {"Kiowa_Skin": (0.42, 0.45, 0.36), "Kiowa_Cockpit": (0.25, 0.26, 0.27), "Kiowa_Glass": (0.35, 0.55, 0.65),
               "Kiowa_GlassInterior": (0.35, 0.55, 0.65), "Kiowa_Rotor": (0.15, 0.15, 0.15),
               "Kiowa_RotorBlur": (0.5, 0.5, 0.5), "Kiowa_TacScreen": (0.1, 0.5, 0.2), "Kiowa_Warning": (0.8, 0.2, 0.1),
               "Kiowa_MMS": (0.55, 0.57, 0.55), "Kiowa_SimpleInterior": (0.10, 0.11, 0.11)}
REGION_COL = {1: (0.12, 0.12, 0.12), 2: (0.8, 0.05, 0.05), 3: (0.05, 0.7, 0.1), 4: (0.9, 0.9, 0.85), 5: (0.05, 0.05, 0.05),
              6: (0.03, 0.03, 0.03), 7: (0.02, 0.02, 0.02), 8: (0.5, 0.5, 0.5), 9: (0.45, 0.44, 0.10), 23: (0.75, 0.4, 0.65), 24: (0.55, 0.7, 0.35), 25: (0.75, 0.4, 0.2), 26: (0.8, 0.5, 0.03), 27: (0.05, 0.2, 0.5), 28: (0.06, 0.06, 0.055)}

def set_region(ob, rid):
    me = ob.data
    a = me.attributes.get("region") or me.attributes.new("region", 'FLOAT', 'FACE')
    for i in range(len(me.polygons)): a.data[i].value = rid

def ensure_region(ob):
    if ob.data.attributes.get("region") is not None: return
    tagm = ob.get("mat", "skin")
    rid = ob.get("region", REGION.get(tagm, 0))
    set_region(ob, rid)

def mark(ob, part, mat, region=None):
    ob["part"] = part; ob["mat"] = mat
    if region is not None: ob["region"] = region
    return ob

def offset_along_normals(ob, d):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
    for v in bm.verts: v.co += v.normal*d
    bm.to_mesh(ob.data); bm.free()

def flipped_copy(ob, name):
    me = ob.data.copy(); me.flip_normals()
    o2 = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o2)
    o2.location = ob.location
    for k in ob.keys(): o2[k] = ob[k]
    return o2

def solidify_split(ob, thick, part, ext_mat="skin"):
    """Give a single-sided outer skin thickness inward; outer faces keep ext_mat, inner shell + rims become interior."""
    me = ob.data
    me.materials.clear()
    me.materials.append(bpy.data.materials.get("TMP_ext") or bpy.data.materials.new("TMP_ext"))
    me.materials.append(bpy.data.materials.get("TMP_int") or bpy.data.materials.new("TMP_int"))
    for p in me.polygons: p.material_index = 0
    m = ob.modifiers.new("solid", 'SOLIDIFY')
    m.thickness = thick; m.offset = -1.0; m.use_rim = True; m.use_even_offset = False; m.use_quality_normals = True  # even offset spiked the inner shell out at sharp door-frame corners
    m.material_offset = 1; m.material_offset_rim = 0      # rims (cut edges at doors/sills/joins) show from outside: skin
    N = len(me.vertices); apply_mods(ob); me = ob.data
    if len(me.vertices) == 2*N:                     # inner copies follow the outer points: offset them along the true pod normal
        for i in range(N):
            p = me.vertices[i].co; e = 1e-3; F = lambda dx, dy, dz: pod_f(p.x + dx, p.y + dy, p.z + dz)
            n = Vector((F(e, 0, 0) - F(-e, 0, 0), F(0, e, 0) - F(0, -e, 0), F(0, 0, e) - F(0, 0, -e)))
            k = min(1.0, max(0.0, (p.y - 3.28)/0.12))                   # the outline formula is singular at the nose tip: ease over to a plain direction
            if k > 0: n = n.normalized()*(1 - k) + (p - Vector((0, 3.22, 0.86))).normalized()*k
            if n.length > 1e-9: me.vertices[N + i].co = p - n.normalized()*thick
    else: print("WARN solidify layout", ob.name, N, len(me.vertices))
    # split interior faces into their own object
    bm = bmesh.new(); bm.from_mesh(me)
    inner = [f for f in bm.faces if f.material_index == 1]
    bm2 = bmesh.new()
    vmap = {}
    for f in inner:
        vs = []
        for v in f.verts:
            if v.index not in vmap: vmap[v.index] = bm2.verts.new(v.co)
            vs.append(vmap[v.index])
        try: bm2.faces.new(vs)
        except ValueError: pass
    bmesh.ops.delete(bm, geom=inner, context='FACES')
    bm.to_mesh(me); bm.free()
    me.materials.clear()
    io = new_obj(ob.name + "_inner", bm2)
    mark(ob, part, ext_mat); mark(io, part, "interior")
    return io

# ------------------------------------------------------------------ which piece breaks off with which part
SHELL = ("pod_skin_root", "pod_skin_aft", "dh_fwd", "dh_aft", "dh_skirt", "dh_shoulder", "boom_F", "boom_R", "dshaft_F", "dshaft_R", "tail_cone", "jam_pedestal", "eb_saddle", "sh_saddle")
def split_parts(objs):
    """Re-tag pieces to the finer set of breakable parts by where they sit; cut the cross tubes in half; mark open shells."""
    out = []
    for o in objs:
        n = o.name; part = o.get("part", "fuselage"); P = [o.location + v.co for v in o.data.vertices] if o.type == 'MESH' else []
        if not P: out.append(o); continue
        c = sum(P, Vector())/len(P); y1 = max(p.y for p in P); y0 = min(p.y for p in P); ext = GROUP.get(o.get("mat", "skin")) == "Kiowa_Skin"
        if part == "cockpit" and (n.startswith("sx_nose") or (ext and not n.startswith("pod_") and y0 > NOSE_Y - 0.02 and c.z < 1.25)): o["part"] = "nose"
        elif part == "cockpit" and ext and c.y < 1.0 and not n.startswith("pod_"): o["part"] = "fuselage"
        elif part == "fuselage" and ext and c.y < AFT_Y and not n.startswith("pod_"): o["part"] = "fuselage_aft"
        elif part == "engine" and ext and not n.startswith("exhaust"): o["part"] = "cowl_A"
        elif n.startswith(("hstab_", "navlight_")): o["part"] = "hstab_R" if c.x > 0 else "hstab_L"
        elif n == "jam_foot": o["part"] = "tail_F"                                         # bolted to the shaft cover
        elif n.startswith(("fin", "tail_skid")) and n != "fin_mount": o["part"] = "fin"
        elif part == "skids":
            if min(p.x for p in P) < -0.05 and max(p.x for p in P) > 0.05:                 # cross tube: one half per side, ends closed
                for sd, s in ((1, "R"), (-1, "L")):
                    q = o.copy(); q.data = o.data.copy(); q.name = n + "_" + s; bpy.context.scene.collection.objects.link(q); q["part"] = "skid_" + s
                    bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=-o.location, plane_no=(sd, 0, 0), clear_inner=True)
                    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(q.data); bm.free(); smooth(q, 60); out.append(q)
                bpy.data.objects.remove(o, do_unlink=True); continue
            o["part"] = "skid_R" if c.x > 0 else "skid_L"
        if n in ("hstab_1", "hstab_-1"):                                                   # root rib inside the boom instead of on the centreline
            for v in o.data.vertices:
                if abs(v.co.x + o.location.x) < 0.05: v.co.x = (0.10 if n == "hstab_1" else -0.10) - o.location.x
        if n.startswith(SHELL) and ext:
            a = o.data.attributes.get("shell") or o.data.attributes.new("shell", 'FLOAT', 'FACE')
            for p in o.data.polygons: a.data[p.index].value = 1.0
        if n in ("dshaft_F", "dshaft_R"):                                                  # shaft cover: open at the breaks, sides end just inside the boom skin
            open_ends(o)
            for v in o.data.vertices:
                p = v.co + o.location; a = BOOM_A(p.y); h = BOOM_HC(p.y) + a*(max(0.0, 1 - (abs(p.x)/BOOM_W(p.y))**2.2))**(1/2.2) - 0.010
                if p.z < h: v.co.z = h - o.location.z
        out.append(o)
    return out

# ------------------------------------------------------------------ build everything (K-space)
def build_all():
    objs = []
    pod = build_pod_split()
    cls_map = {"skin_cockpit": ("cockpit", "skin"), "skin_root": ("fuselage", "skin"), "door_L": ("door_L", "skin"),
               "door_R": ("door_R", "skin"), "glass_ws": ("cockpit", "glass"), "glass_roof": ("cockpit", "glass"),
               "glass_chin": ("nose", "glass"), "skin_nose": ("nose", "skin"), "skin_aft": ("fuselage_aft", "skin"), "glass_doorL": ("door_L", "glass"), "glass_doorR": ("door_R", "glass"),
               "glass_rear": ("fuselage", "glass")}
    for cls, ob in pod.items():
        if cls == "vent_hole": bpy.data.objects.remove(ob, do_unlink=True); continue       # the vents stand open: nothing there but air
        part, mat = cls_map[cls]
        smooth(ob, 35)
        if cls == "skin_aft": smooth(ob, 55); mark(ob, part, mat); objs.append(ob); continue       # nobody sees this from the cockpit: bare shell, inner skin added later
        if mat == "skin":
            inner = solidify_split(ob, 0.03, part)
            if part == "fuselage":                               # the lining is only for the crew's view: past the rear bulkhead it is never seen
                bm = bmesh.new(); bm.from_mesh(inner.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.72, 0), plane_no=(0, 1, 0), clear_inner=True); bm.to_mesh(inner.data); bm.free()
            smooth(ob, 55); smooth(inner, 35)
            objs += [ob, inner]
            sh = simple_shell(inner, part, 0.95 if part == "fuselage" else None)      # low-poly copy for the outside view
            if sh: objs.append(sh)
        else:
            mark(ob, part, "glass")
            offset_along_normals(ob, -0.006)
            gi = flipped_copy(ob, ob.name + "_int")
            offset_along_normals(gi, 0.008)       # normals flipped: + moves inward
            mark(gi, part, "glass_int")
            objs += [ob, gi]
    objs += build_doghouse_parts()
    objs += build_mast_static()
    objs += build_hub_rotating()
    objs += build_tail()
    objs += build_boom_antennas()
    objs += build_tail_rotor_hub()
    objs += build_skids()
    objs += build_wsps()
    objs += build_pylons()
    objs += build_pod_details()
    inter, pivots = build_interior()
    objs += inter
    objs += build_simple() + door_furniture("L") + door_furniture("R")
    for name, (obs, piv) in pivots.items():
        objs += obs
    objs = split_parts(objs); objs += build_guts()
    # region overrides for mechanical / special pieces
    for o in objs:
        n = o.name
        if o.get("part") in ("rotorhub", "rotorhub_visible") or n.startswith(("servo_", "tr_hub", "tr_gearbox_out")):
            o["region"] = REGION["metal"]
        if n.startswith(("inlet_slat", "oilcooler_grille")): o["region"] = REGION["metal"]
        if n.startswith("inlet_recess"): o["region"] = REGION["recess"]
        if n.startswith("exhaust_inner"): o["region"] = REGION["soot"]
        if str(o.get("part")).startswith("skid_"): o["region"] = REGION["gear"]
        if n.startswith(("wsps_up_cutter", "wsps_low_base")): o["region"] = REGION["bare"]
        m = o.get("mat")
        if m in ("light_red", "light_green", "light_white"): o["region"] = REGION[m]
        if o.get("mat") == "interior": o["region"] = REGION["interior"]
    return objs, pivots

# ------------------------------------------------------------------ pivots (K-space) and hierarchy
PIVOT = {
    "Kiowa": Vector((0, 0, H0)),
    "cockpit": Vector((0, 1.9, 1.2)),
    "door_L": (door_hinge(-1, 0) + door_hinge(-1, 1))/2, "door_R": (door_hinge(1, 0) + door_hinge(1, 1))/2,      # on the hinge line, midway between the hinges
    "engine": Vector((0, -1.2, 2.0)), "nose": Vector((0, 2.47, 0.80)), "fuselage_aft": Vector((0, AFT_Y, 1.25)), "cowl_F": Vector((0, 0.30, 2.05)), "cowl_A": Vector((0, -1.2, 2.25)),
    "jammer": Vector((0, -2.345, 2.03)), "hstab_L": Vector((-0.16, -3.95, 1.645)), "hstab_R": Vector((0.16, -3.95, 1.645)), "fin": Vector((0.172, -6.45, 1.79)),
    "exhaust": Vector((0, -1.72, 2.47)),
    "rotorhub": Vector((0, 0, HUB_H)), "rotorhub_visible": Vector((0, 0, HUB_H)),
    "tail_F": Vector((0, BOOM_Z, 1.60)), "tail_R": Vector((0, -4.6, 1.70)),
    "tailrotor": Vector(TR_HUB), "tailRotorBlades": Vector(TR_HUB),
    "skid_L": Vector((-0.40, 0.6, 0.45)), "skid_R": Vector((0.40, 0.6, 0.45)),
    "pylon_L": Vector((-0.9, 0.4, 0.9)), "pylon_R": Vector((0.9, 0.4, 0.9)),
}
PARENT = {"cockpit": "Kiowa", "door_L": "cockpit", "door_R": "cockpit", "nose": "cockpit", "fuselage_aft": "Kiowa", "cowl_F": "Kiowa", "cowl_A": "fuselage_aft", "jammer": "fuselage_aft", "hstab_L": "tail_F", "hstab_R": "tail_F", "fin": "tail_R", "engine": "fuselage_aft", "exhaust": "engine",
          "rotorhub": "Kiowa", "rotorhub_visible": "rotorhub", "tail_F": "fuselage_aft", "tail_R": "tail_F",
          "tailrotor": "tail_R", "tailRotorBlades": "tailrotor", "skid_L": "Kiowa", "skid_R": "Kiowa", "pylon_L": "Kiowa",
          "pylon_R": "Kiowa", "fuselage": None}

def empties_spec(pivots):
    """Name -> (parent, K-space position). Logical transforms the Unity build attaches components to."""
    E = {}
    E["pilot"] = ("cockpit", Vector((SEAT_X, 1.42 + 0.066, 1.62 - 0.715)))
    E["copilot"] = ("cockpit", Vector((-SEAT_X, 1.42 + 0.066, 1.62 - 0.715)))
    E["helmetCamPoint"] = ("Kiowa", EYE[1].copy())
    E["cockpitViewPoint"] = ("cockpit", EYE[1].copy())
    E["targetCamNose"] = ("nose", Vector((0, 3.30, 0.80)))
    E["landingCam"] = ("cockpit", Vector((0, -2.5, 1.0)))      # under the root of the tail boom (skin at 1.39 there)
    E["TacScreenAudioSource"] = ("cockpit", Vector((0.33, 2.05, 1.13)))
    for i in range(4):
        a = math.pi/4 + math.pi/2*i
        E["hinge%d" % (i+1)] = ("rotorhub_visible", Vector((HINGE_R*math.cos(a), HINGE_R*math.sin(a), HUB_H)))
    E["thrustDirection"] = ("rotorhub", Vector((0, 0, HUB_H)))
    E["mmsMount"] = ("rotorhub", Vector((0, 0, 3.20)))
    E["tailRotorThrustVector"] = ("tailrotor", Vector(TR_HUB))
    E["hardpoint_L"] = ("pylon_L", PYLON_HP[-1].copy()); E["hardpoint_R"] = ("pylon_R", PYLON_HP[1].copy())
    for nm, (x, z) in (("gear_FL", (-SKID_X, 1.55)), ("gear_FR", (SKID_X, 1.55)), ("gear_RL", (-SKID_X, -0.35)),
                       ("gear_RR", (SKID_X, -0.35))):
        E[nm] = ("skid_" + nm[-1], Vector((x, z, SKID_R)))
    E["gear_tail"] = ("fin", Vector((FIN_X, -7.76, 0.66)))
    E["exhaustIR"] = ("exhaust", Vector((0, -1.57, 2.60)))
    E["heatBlur"] = ("exhaust", Vector((0, -1.60, 2.62)))
    E["engineFailEffect"] = ("engine", Vector((0, -1.5, 2.3)))
    E["navlight_L"] = ("hstab_L", Vector((-1.33, -3.93, 1.642))); E["navlight_R"] = ("hstab_R", Vector((1.33, -3.93, 1.639)))   # stabiliser tips
    E["taillight"] = ("tail_R", Vector((0, -7.26, 1.822)))           # clear light on the tail cone
    ld = Vector((0, 0.66, -0.75)).normalized(); E["spotlight"] = ("nose", Vector((0, 3.135, belly(0, 3.135))) + ld*0.085)      # just in front of the landing-light glass
    E["flareEjectorL"] = ("fuselage_aft", Vector((-0.70, -1.2, 1.0))); E["flareEjectorR"] = ("fuselage_aft", Vector((0.70, -1.2, 1.0)))
    for s_, sd_ in (("L", -1), ("R", 1)): E["doorHingeTop_" + s_] = ("cockpit", door_hinge(sd_, 1))                       # with the door pivot this gives the slanted hinge line
    E["downwash"] = ("Kiowa", Vector((0, 0, 0.0)))
    E["contactSparks"] = ("Kiowa", Vector((0, 0, 0.05)))
    E["UILogicHolder"] = ("Kiowa", Vector((0, 0, H0)))
    for name, (obs, piv) in pivots.items():
        E[name] = ("cockpit", piv)
    return E

# ------------------------------------------------------------------ merge per (part, export material)
# lamp glasses are objects of their own, as on the vanilla craft: the game swaps the whole material of a lamp when it is switched on
LAMPS = {"navlight_L": "lamp_navL", "navlight_R": "lamp_navR", "tail_poslight": "lamp_tail", "tail_beacon": "lamp_tail", "landing_light": "lamp_land",
         "anticol_top": "lamp_top", "anticol_belly": "lamp_belly", "door_lamp_1": "lamp_form", "door_lamp_-1": "lamp_form"}
LEAN = ("crosstube", "exhaust_duct", "exhaust_rim", "cab_", "pylon_hose", "hub_cap", "mast_base", "sponson")
def merge(objs):
    for o in objs:                                                                # long bent tubes and turned pieces: keep only the points their shape needs
        if o.name.startswith(LEAN) and "shell" not in o.data.attributes: lean(o, 0.0022 if o.name.startswith("crosstube") else 0.0013, 0.0009, 0.5)
    with open(os.path.join(OUT, "pieces.tsv"), "w") as fh:                     # triangle count of every piece, for the polygon budget
        for o in objs: fh.write("%s\t%s\t%s\t%d\n" % (o.get("part", "fuselage"), GROUP[o.get("mat", "skin")], o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
    for o in objs:
        ensure_region(o); smooth(o, o.get("sm", 35))          # each piece keeps its own edge angle
    groups = {}
    for o in objs:
        part = o.get("part", "fuselage")
        mat = GROUP[o.get("mat", "skin")]
        groups.setdefault((part, mat, LAMPS.get(o.name)), []).append(o)
    merged = {}
    for (part, mat, lamp), obs in groups.items():
        base = "Kiowa" if part == "fuselage" else part
        suffix = {"Kiowa_Skin": "", "Kiowa_Cockpit": "_interior", "Kiowa_SimpleInterior": "_int_simple", "Kiowa_Glass": "_glass", "Kiowa_Rifle": "",
                  "Kiowa_GlassInterior": "_glass_interior", "Kiowa_Vent": "_vent", "Kiowa_TacScreen": "", "Kiowa_Warning": "",
                  "Kiowa_MMS": "", "Kiowa_Rotor": "", "Kiowa_RotorBlur": "_blur", "Kiowa_Guts": "_guts"}[mat]
        if mat in ("Kiowa_TacScreen", "Kiowa_Warning"):
            for o in obs:                           # keep these as individual named objects
                merged[o.name] = (o, part, mat)
            continue
        if part.startswith(("stick_", "collective_", "dash_", "rack_")) and mat == "Kiowa_Cockpit":
            suffix = ""
        name = lamp or base + suffix
        ob = join(name, obs)
        merged[name] = (ob, part, mat)
    for name, (ob, part, mat) in merged.items():
        if mat == "Kiowa_Guts": ob["part"] = part; ob["mat"] = mat; continue       # keeps its set of shared materials
        m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
        ob.data.materials.clear(); ob.data.materials.append(m)
        m.diffuse_color = (*PREVIEW_COL.get(mat, (0.5, 0.5, 0.5)), 1)
        ob["part"] = part; ob["mat"] = mat
    return merged

def pivot_of(part, pivots):
    if part in PIVOT: return PIVOT[part]
    if part in pivots: return pivots[part][1]
    if part.startswith(("dash_", "rack_")): return PIVOT["cockpit"]
    return PIVOT["Kiowa"]

def parent_of(name, part):
    if name == "Kiowa": return None
    if part == "fuselage": return "Kiowa"
    if part.startswith(("stick_", "collective_", "dash_", "rack_")): return "cockpit"
    if name == part: return PARENT.get(part, "Kiowa") or "Kiowa"
    return part if part != "fuselage" else "Kiowa"

# ------------------------------------------------------------------ K-space -> export frame
R180 = Matrix.Identity(4)          # Unity's FBX import maps export (x, y, z) -> (x, z, y)
def to_export(p):
    return R180 @ (Vector(p) - Vector((0, 0, H0)))

def finalize(merged, pivots, templates):
    """Origins at pivots, empties, K-space -> export frame, parent hierarchy. Returns (nodes, parent_map)."""
    nodes = {}
    for name, (ob, part, mat) in merged.items():
        if name.startswith("lamp_") and name != "lamp_form":                     # a lamp turns and glows about its own middle
            P = [ob.matrix_world @ v.co for v in ob.data.vertices]; set_origin(ob, Vector([(min(p[i] for p in P) + max(p[i] for p in P))/2 for i in range(3)]))
        else: set_origin(ob, pivot_of(part, pivots))
        nodes[name] = ob
    E = empties_spec(pivots)
    for part in PIVOT:
        if part not in nodes:
            e = bpy.data.objects.new(part, None); bpy.context.scene.collection.objects.link(e)
            e.location = PIVOT[part]; e.empty_display_size = 0.15
            nodes[part] = e
    for name, (par, pos) in E.items():
        if name in nodes: continue
        e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
        e.location = pos; e.empty_display_size = 0.08
        nodes[name] = e
    # colliders are children of their part with identity local transform
    cols = build_colliders(merged, pivots)
    for name, ob in cols.items(): nodes[name] = ob
    # convert everything (templates too) to the export frame
    for ob in list(nodes.values()) + templates:
        if ob.type == 'MESH': ob.data.transform(R180)
        if ob in templates:
            ob.location = (0, 0, 0)                   # templates: mesh origin = their mount/hinge point
        else:
            ob.location = to_export(ob.location)
    parent_map = {}
    for name, ob in nodes.items():
        if name == "Kiowa": par = None
        elif name in merged: par = parent_of(name, merged[name][1])
        elif name in E: par = E[name][0]
        elif name.endswith("_col"): par = ob["col_parent"]
        else: par = PARENT.get(name, "Kiowa") or "Kiowa"
        if par == "fuselage": par = "Kiowa"
        parent_map[name] = par
    w = {n: ob.location.copy() for n, ob in nodes.items()}
    for name, par in parent_map.items():
        if par is None: continue
        ob = nodes[name]
        ob.parent = nodes[par]
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.location = w[name] - w[par]
    return nodes, parent_map, w

COLLIDER_PARTS = {"Kiowa": ["Kiowa"], "cockpit": ["cockpit"], "door_L": ["door_L"], "door_R": ["door_R"], "nose": ["nose"], "fuselage_aft": ["fuselage_aft"],
                  "cowl_F": ["cowl_F"], "cowl_A": ["cowl_A"], "engine": ["cowl_A"], "exhaust": ["exhaust"], "jammer": ["jammer"], "rotorhub": ["rotorhub", "rotorhub_visible"],
                  "tail_F": ["tail_F"], "hstab_L": ["hstab_L"], "hstab_R": ["hstab_R"], "tail_R": ["tail_R"], "fin": ["fin"], "tailrotor": ["tailrotor"],
                  "skid_L": ["skid_L"], "skid_R": ["skid_R"], "pylon_L": ["pylon_L"], "pylon_R": ["pylon_R"]}
# the cowling closely wraps the engine: hits on its sides must reach the engine, so the engine takes the cowl's body and the cowling keeps the deck plate
COLLIDER_FILTER = {"engine": lambda co: co.z < 2.40 and abs(co.x) < 0.425, "cowl_A": lambda co: co.z > 2.36,
                   "skid_L": lambda co: co.z > 0.30, "skid_R": lambda co: co.z > 0.30}         # struts only: the skid tubes rest on the landing-gear springs, a hull there would fight them

def build_colliders(merged, pivots, max_tris=250):
    """Convex hulls (<=255 tris) per damageable part, origin at the part pivot."""
    out = {}; print("STALE", [n for n, (o, p, m) in merged.items() if (o.matrix_world.translation - o.location).length > 1e-4])
    bpy.context.view_layer.update()                       # object positions were just set; without this the points below are read as if every part sat at the origin
    for part, srcs in COLLIDER_PARTS.items():
        pts = []
        for nm in srcs:
            if nm not in merged: continue
            ob = merged[nm][0]
            mw = ob.matrix_world
            f = COLLIDER_FILTER.get(part)
            for v in ob.data.vertices:
                co = mw @ v.co
                if f is None or f(co): pts.append(co)
        if part == "tailrotor":
            # include the rotor disc so blade strikes register on the tail rotor part
            for k in range(16):
                a = 2*math.pi*k/16
                pts.append(Vector((TR_HUB.x - 0.05, TR_HUB.y + TR_R*math.cos(a), TR_HUB.z + TR_R*math.sin(a))))
                pts.append(Vector((TR_HUB.x + 0.02, TR_HUB.y + TR_R*math.cos(a), TR_HUB.z + TR_R*math.sin(a))))
        if len(pts) < 4: continue
        grid = 0.04
        while True:
            seen = {}
            for p in pts:
                k = (round(p.x/grid), round(p.y/grid), round(p.z/grid))
                if k not in seen: seen[k] = p
            bm = bmesh.new()
            for p in seen.values(): bm.verts.new(p)
            res = bmesh.ops.convex_hull(bm, input=bm.verts)
            hull_faces = set(f for f in res["geom"] if isinstance(f, bmesh.types.BMFace))
            keep = set(v for f in hull_faces for v in f.verts)
            loose = [v for v in bm.verts if v not in keep]
            if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
            bmesh.ops.triangulate(bm, faces=bm.faces)
            if len(bm.faces) <= max_tris or grid > 1.0: break
            bm.free(); grid *= 1.35
        ob = new_obj(part + "_col", bm)
        piv = pivot_of(part, pivots) if part != "Kiowa" else PIVOT["Kiowa"]
        set_origin(ob, piv)
        ob["col_parent"] = part
        ob.display_type = 'WIRE'; ob.hide_render = True
        out[ob.name] = ob
        q = [ob.location + v.co for v in ob.data.vertices]; print("COLLIDER", ob.name, len(ob.data.polygons), "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % tuple(f(p[i] for p in q) for i in range(3) for f in (min, max)))
    return out

# ------------------------------------------------------------------ UV atlases
ATLAS_GROUPS = {"Kiowa_Skin": 0.0012, "Kiowa_Cockpit": 0.002, "Kiowa_Rotor": 0.004, "Kiowa_MMS": 0.004,
                "Kiowa_Glass": 0.004, "Kiowa_GlassInterior": 0.004}

def uv_atlas(obs, margin, angle=60):
    obs = [o for o in obs if o.type == 'MESH' and not o.get("keep_uv")]
    if not obs: return
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs:
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs: o.select_set(False)

UV_WEIGHT = {"nose": 1.35, "skid_L": 0.7, "skid_R": 0.7, "rotorhub": 0.55, "rotorhub_visible": 0.6, "exhaust": 0.5, "pylon_L": 0.8, "pylon_R": 0.8}
UV_HIDDEN = 0.10                                    # density of faces nobody can ever see

def hidden_faces(obs, blockers, rays=48):
    """Faces of obs from which no ray escapes to the outside (buried in other solids). Glass never blocks."""
    from mathutils.bvhtree import BVHTree
    V = []; P = []
    for o in blockers:
        b = len(V); mw = o.matrix_world
        V += [mw @ v.co for v in o.data.vertices]
        P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(V, P)
    dirs = []                                       # even spread over the sphere
    for i in range(rays*2):
        z = 1 - (2*i + 1)/(rays*2); r = math.sqrt(1 - z*z); a = i*2.399963
        dirs.append(Vector((r*math.cos(a), r*math.sin(a), z)))
    out = {}
    for o in obs:
        mw = o.matrix_world; n3 = mw.to_3x3(); hid = set(); me = o.data
        for p in me.polygons:
            n = (n3 @ p.normal).normalized(); c = mw @ p.center
            pts = [c] + [c.lerp(mw @ me.vertices[i].co, 0.8) for i in p.vertices] if p.area > 0.0004 else [c]
            free = False
            for q in pts:
                q = q + n*0.0015
                for d in dirs:
                    if d.dot(n) > 0.05 and bvh.ray_cast(q, d, 12.0)[0] is None: free = True; break
                if free: break
            if not free: hid.add(p.index)
        out[o.name] = hid
    return out

RIGID = {"exhaust": "engine"}                       # parts that always stay together
def drop_buried(merged, templates, rays=96):
    """Delete faces buried inside their own part (bolt undersides, tube ends, overlaps): nothing can ever show them, even
    after the part breaks off. Then triangulate, so the mesh that is baked is the mesh the game gets."""
    from mathutils.bvhtree import BVHTree
    dirs = []
    for i in range(rays*2):
        z = 1 - (2*i + 1)/(rays*2); r = math.sqrt(1 - z*z); a = i*2.399963; dirs.append(Vector((r*math.cos(a), r*math.sin(a), z)))
    jobs = {}
    for (o, part, mat) in merged.values():
        if "Glass" not in mat and "Blur" not in mat: jobs.setdefault(RIGID.get(part, part), []).append((o, mat))
    for o in templates:
        if "Glass" not in o["mat"] and "Blur" not in o["mat"]: jobs[o.name] = [(o, o["mat"])]
    import hashlib, pickle
    n = 0; m = 0; cf = os.path.join(OUT, "buried_cache.pkl"); new = {}       # unchanged parts keep last build's answer
    try: cache = pickle.load(open(cf, "rb"))
    except Exception: cache = {}
    for part, L in jobs.items():
        V = []; P = []
        for o, mat in L:
            if mat == "Kiowa_SimpleInterior": continue        # swapped out in first person: must not hide anything
            b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
        if not P: continue
        bvh = BVHTree.FromPolygons(V, P); key = hashlib.md5(repr(([tuple(round(c, 5) for c in v) for v in V], P, rays, 6, [(o.name, len(o.data.polygons)) for o, m_ in L])).encode()).hexdigest()
        for o, mat in L:
            if mat not in ("Kiowa_Skin", "Kiowa_MMS", "Kiowa_Rotor", "Kiowa_Guts"): continue
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
            bm.normal_update(); m += len(bm.faces); dead = []; bm.faces.index_update(); bm.faces.ensure_lookup_table(); hit = cache.get((key, o.name)); mw = o.matrix_world; n3 = mw.to_3x3()
            if hit is not None: dead = [bm.faces[i] for i in hit]
            for f in (bm.faces if hit is None else ()):
                a, b, c = [mw @ v.co for v in f.verts]; nn = (n3 @ f.normal).normalized(); e = max((a - b).length, (b - c).length, (c - a).length)
                k = min(9, max(2, int(e/0.025)))               # sample grid over the triangle, about 2.5 cm apart
                front = [d for d in dirs if d.dot(nn) > 0.03]
                pts = [a*(i + 0.05) + b*(j + 0.05) + c*(k - i - j + 0.05) for i in range(k + 1) for j in range(k + 1 - i)]
                seen = False
                for q in pts:
                    q = q/(k + 0.15) + nn*0.0006
                    for d in front:
                        if bvh.ray_cast(q, d, 15.0)[0] is None: seen = True; break
                    if seen: break
                if not seen: dead.append(f)
            new[(key, o.name)] = [f.index for f in dead]
            n += len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); bm.free()
    for (o, part, mat) in merged.values():
        if any(len(p.vertices) > 3 for p in o.data.polygons):
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.to_mesh(o.data); bm.free()
    pickle.dump(new, open(cf, "wb")); print("BURIED faces removed", n, "of", m)

def uv_atlas_skin(obs, blockers, margin):
    """Exterior atlas: visible skin at full density, small mechanical parts lower, never-seen faces tiny."""
    hid = hidden_faces(obs, blockers)
    print("UV hidden faces", {k: "%d/%d" % (len(v), len(bpy.data.objects[k].data.polygons)) for k, v in hid.items()})
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs:
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    def select(want_hidden):
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in obs:
            h = hid[o.name]
            for e in o.data.edges: e.select = False
            for v in o.data.vertices: v.select = False
            for p in o.data.polygons: p.select = (p.index in h) == want_hidden
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    for want in (False, True):
        select(want)
        bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        w = UV_WEIGHT.get(o.name, 1.0); h = hid[o.name]; uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            k = UV_HIDDEN if p.index in h else w
            if k != 1.0:
                for li in p.loop_indices: uv[li].uv *= k
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs: o.select_set(False)

def do_uvs(merged, templates):
    by = {}
    for name, (ob, part, mat) in merged.items(): by.setdefault(mat, []).append(ob)
    for ob in templates: by.setdefault(ob["mat"], []).append(ob)
    for mat, obs in by.items():
        if mat == "Kiowa_Skin":
            uv_atlas_skin(obs, [o for (o, p, m) in merged.values() if "Glass" not in m and "Blur" not in m and "Simple" not in m and "Guts" not in m], 0.0008)
        elif mat == "Kiowa_Cockpit":
            import kuv_fp; kuv_fp.uv_atlas_fp(obs, [o for (o, p, m) in merged.values() if m in ("Kiowa_Cockpit", "Kiowa_TacScreen", "Kiowa_Warning", "Kiowa_Rifle", "Kiowa_Skin")])
        elif mat in ATLAS_GROUPS:
            uv_atlas(obs, ATLAS_GROUPS[mat])
            print("UV", mat, len(obs))

def true_normals(merged):
    """Shade the cabin shell and its glass with the exact normals of the shape it was made from, so the thinned-out mesh shows no facets."""
    n_ = 0
    for ob, part, mat in merged.values():
        if mat not in ("Kiowa_Skin", "Kiowa_Glass", "Kiowa_GlassInterior") or part in ("skid_L", "skid_R", "rotorhub", "pylon_L", "pylon_R"): continue
        me = ob.data; out = [Vector((0, 0, 0))]*len(me.loops); any_ = False; seen = {}; auto = [Vector(c.vector) for c in me.corner_normals]
        for p in me.polygons:
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index
                if vi not in seen:
                    c = ob.matrix_world @ me.vertices[vi].co; seen[vi] = None
                    if c.y > -2.33 and 0.40 < c.z < 2.0 and abs(c.x) < 0.80:
                        e = 5e-4; F = lambda dx, dy, dz: pod_f(c.x + dx, c.y + dy, c.z + dz)
                        g = Vector((F(e, 0, 0) - F(-e, 0, 0), F(0, e, 0) - F(0, -e, 0), F(0, 0, e) - F(0, 0, -e)))/(2*e)
                        if g.length > 1e-6 and abs(pod_f(c.x, c.y, c.z))/g.length < 0.012: seen[vi] = g.normalized()
                g = seen[vi]
                if g is None: continue
                d = g.dot(p.normal)
                if abs(d) < 0.955: continue
                g = g if d > 0 else -g; y = (ob.matrix_world @ me.vertices[vi].co).y; k = min(1.0, max(0.0, (y - 3.20)/0.10))     # the formula is singular at the nose tip
                out[li] = (g*(1 - k) + auto[li]*k).normalized(); any_ = True; n_ += 1
        if any_: me.normals_split_custom_set(out)
    print("TRUE NORMALS", n_, "corners")

# ------------------------------------------------------------------ export
def export_fbx(path, obs):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    # bake_space_transform mis-converts nested translations, so export a one-level hierarchy (everything a
    # direct child of the root, world transforms kept) and restore the parenting afterwards.
    saved = {}
    bpy.context.view_layer.update()
    top = next((o for o in obs if o.name == "Kiowa"), None)
    for o in obs:
        saved[o.name] = o.parent
        want = top if (top is not None and o is not top) else None
        if o.parent is not want:
            mw = o.matrix_world.copy(); o.parent = want; o.matrix_world = mw
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
                             axis_forward='-Z', axis_up='Y', bake_space_transform=True,
                             apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', add_leaf_bones=False,
                             use_mesh_modifiers=True, use_custom_props=False, path_mode='STRIP')
    for o in obs:
        p = saved[o.name]
        if o.parent is not p:
            mw = o.matrix_world.copy(); o.parent = p; o.matrix_world = mw

def unity_pos(k):
    """K-space point -> Unity aircraft-root local position."""
    return [round(k.x, 4), round(k.z - H0, 4), round(k.y, 4)]

def write_json(nodes, parent_map, w, path):
    data = {"H0": H0, "nodes": {}}
    for name, ob in nodes.items():
        b = w[name]                                   # export-frame world location
        uni = [round(b.x, 4), round(b.z, 4), round(b.y, 4)]
        data["nodes"][name] = {"parent": parent_map.get(name), "unity_world": uni,
                               "type": ob.type, "tris": (sum(len(p.vertices) - 2 for p in ob.data.polygons)
                                                         if ob.type == 'MESH' else 0)}
    with open(path, "w") as f: json.dump(data, f, indent=1)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import time; t0 = time.time(); lap = lambda s: print("LAP", s, round(time.time() - t0, 1), flush=True)
    objs, pivots = build_all(); lap("pieces")
    merged = merge(objs)
    templates = build_templates()
    lap("merged"); drop_buried(merged, templates); lap("buried")
    print("MERGED", sorted((n, len(o.data.polygons)) for n, (o, p, m) in merged.items()))
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for (o, p, m) in merged.values())
    print("TOTAL TRIS", tris)
    if DO_PREVIEW:
        preview_render(merged)
    if "--quick" not in argv: do_uvs(merged, templates); lap("uvs"); add_inner_skin(merged); lap("inner skin")          # --quick: shape checks only, no texture layout
    for ob, part, mat in merged.values():
        if mat == "Kiowa_SimpleInterior": paint_palette(ob)
    true_normals(merged)
    for d in ("tex", "texprev"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True); write_palette(os.path.join(OUT, d, "interior_simple.png"))
    print("SIMPLE INTERIOR", {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, (o, p_, m) in merged.items() if m == "Kiowa_SimpleInterior"})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kiowa_kspace.blend"))
    if DO_EXPORT:
        nodes, parent_map, w = finalize(merged, pivots, templates)
        root = [nodes["Kiowa"]] + [o for n, o in nodes.items() if n != "Kiowa"]
        for o in root:                                                       # print layer is only for baking (it stays in kiowa_kspace.blend)
            if o.type == "MESH" and "decal" in o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers["decal"])
        export_fbx(os.path.join(OUT, "Kiowa.fbx"), root)
        export_fbx(os.path.join(OUT, "Kiowa_Parts.fbx"), templates)
        write_json(nodes, parent_map, w, os.path.join(OUT, "kiowa_nodes.json"))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kiowa_export.blend"))
        print("EXPORTED", len(nodes), "nodes")

# ------------------------------------------------------------------ templates (separate FBX)
def build_templates():
    segs, blurs = build_blade_templates()
    trb = build_tr_blades(False); trblur = build_tr_blades(True)[0]
    mms = build_mms()
    for o in mms + trb: smooth(o, o.get("sm", 35))
    tr = join("tailRotorBlades_mesh", trb)
    tr["mat"] = "rotor"
    trblur.name = "tailRotorBlades_blur"; trblur["mat"] = "trblur"
    body_list = [o for o in mms if o["mat"] != "mmsglass"]; glass_list = [o for o in mms if o["mat"] == "mmsglass"]
    # three moving stages: column (fixed), neck (turns), ball + windows (turns and tilts about the ball centre)
    from kshape import MMS_C
    AZ = [o for o in body_list if o.name.startswith("mms_az")]
    FIX = [o for o in body_list if o.name.startswith(("mms_col", "mms_stub", "mms_flare", "mms_flange", "mms_bolt"))]
    mms_pitch = join("MMS_pitch", [o for o in body_list if o not in AZ and o not in FIX])
    mms_yaw = join("MMS_yaw", AZ); mms_body = join("MMS", FIX)
    mms_glass = join("MMS_glass", glass_list)
    set_origin(mms_body, (0, 0, 3.20))
    for o in (mms_yaw, mms_pitch, mms_glass): set_origin(o, MMS_C)
    out = segs + blurs + [tr, trblur, mms_body, mms_yaw, mms_pitch, mms_glass]
    for o in out:
        mat = GROUP[o.get("mat", "rotor")] if not o.name.startswith("MMS") else "Kiowa_Skin"        # the sight wears the livery, like the airframe
        if o.name == "MMS_glass": mat = "Kiowa_Glass"
        m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
        o.data.materials.clear(); o.data.materials.append(m)
        m.diffuse_color = (*PREVIEW_COL.get(mat, (0.5, 0.5, 0.5)), 1)
        o["mat"] = mat
        if o.name != "tailRotorBlades_mesh":                    # the tail rotor keeps its own per-part regions
            set_region(o, REGION["skin"] if mat == "Kiowa_Skin" else REGION["rotor"])
    # blur meshes double sided
    for o in blurs + [trblur]:
        bm = bmesh.new(); bm.from_mesh(o.data)
        uvl = bm.loops.layers.uv.active
        fs = list(bm.faces)
        for f in fs:
            nf = bm.faces.new([bm.verts.new(v.co) for v in reversed(f.verts)])
            if uvl:
                for l_new, l_old in zip(nf.loops, reversed(f.loops)): l_new[uvl].uv = l_old[uvl].uv
        bm.to_mesh(o.data); bm.free()
    return out

def preview_render(merged):
    from preview import setup_workbench, render_views
    setup_workbench(color_type='MATERIAL')
    views = dict(preview.STD_VIEWS)
    views["fl"] = ((-9.5, 10.0, 4.2), (0, -0.8, 1.6), 40)
    views["rl"] = ((-9.0, -12.0, 5.0), (0, -3.0, 1.8), 40)
    views["side"] = ((-20.0, -2.2, 1.9), (0, -2.2, 1.9), 30)
    views["cockpit"] = ((0.36, 1.42, 1.62), (0.2, 3.0, 1.1), 18)
    views["cockpit_wide"] = ((0.36, 1.30, 1.65), (0.0, 3.0, 1.15), 14)
    views["rear_q"] = ((5.0, -6.0, 3.5), (0, -4.5, 1.9), 35)
    render_views(OUT, "k", views)

main()
