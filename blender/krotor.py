# Main rotor blade templates (hinge-local frame, K-space axes: span +Y, leading edge -X, up +Z).
# The rotor turns anticlockwise seen from above (Bell), so a blade pointing +Y moves towards -X.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from kgeo import *

HINGE_R = 0.42            # hinge radius from the shaft axis
TIP_R = 5.335             # rotor radius (35 ft diameter)
BLADE_LEN = TIP_R - HINGE_R
NSEG = 4
SEG_LEN = BLADE_LEN/NSEG
CHORD = 0.24
TIP_LEN = 0.36
CUFF_END = 0.30           # grip/cuff region (local y) before the aerofoil starts

def _section(y):
    """(chord, thickness ratio, LE x offset) at local span y."""
    if y < CUFF_END:
        return 0.10 + 0.10*(y/CUFF_END), 0.55 - 0.40*(y/CUFF_END), 0.0
    if y < CUFF_END + 0.25:
        t = (y - CUFF_END)/0.25
        return 0.20 + (CHORD - 0.20)*t, 0.15 - 0.03*t, 0.0
    tip0 = BLADE_LEN - TIP_LEN
    if y > tip0:
        # swept tip (OH-58D / Bell 406 composite blade): leading edge sweeps back, trailing edge stays straight
        t = ((y - tip0)/TIP_LEN)**1.5
        c = CHORD - 0.13*t
        return c, 0.12 - 0.03*t, 0.13*t - 0.25*CHORD + 0.25*c
    return CHORD, 0.12, 0.0

def blade_segment(i):
    """Mesh for segment i (0-based) with its origin at the segment root."""
    y0 = i*SEG_LEN; y1 = (i+1)*SEG_LEN
    n = 2 if i > 0 else 5                  # constant section: rings only for the root, the twist and the tip
    ys = [y0 + (y1 - y0)*k/n for k in range(n+1)]
    if i == 0:
        extra = [CUFF_END, CUFF_END + 0.125, CUFF_END + 0.25]
        ys = sorted(set([round(v, 5) for v in ys + extra]))
    if i == NSEG - 1:
        tip0 = BLADE_LEN - TIP_LEN
        ys = sorted(set([round(v, 5) for v in ys if v < tip0] + [tip0 + TIP_LEN*k/5 for k in range(6)]))
    bm = bmesh.new()
    rings = []
    m = None
    for y in ys:
        c, th, sweep = _section(y)
        pts = airfoil_pts(c, th, 8, 0.012 if y > CUFF_END else 0.0)
        # chord runs LE(-X) -> TE(+X); quarter chord on the span axis; 3 deg built-in twist root->tip
        twist = math.radians(-3.0*(y/BLADE_LEN))
        ring = []
        for (u, v) in pts:
            x = -0.25*c + u + sweep
            z = v
            xr = x*math.cos(twist) - z*math.sin(twist)
            zr = x*math.sin(twist) + z*math.cos(twist)
            ring.append(bm.verts.new((xr, y - y0, zr)))
        rings.append(ring); m = len(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(m):
            j = (k+1) % m
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    ob = new_obj("blade_seg%d" % (i+1), bm); fix_normals(ob)
    smooth(ob, 30)
    ob["mat"] = "rotor"
    return ob

BLUR_SPAN = math.radians(90.0)       # each blade's blur covers a quarter disc
BLUR_LEAD = math.radians(14.0)       # how far the blur starts ahead of the blade

def blade_blur_segment(i):
    """Flat annular sector trailing the blade, in the segment's local frame (origin at segment root).
    UV: u = 0 at the leading end of the sector -> 1 at the trailing end, v = radius / tip radius."""
    y0 = i*SEG_LEN; y1 = (i+1)*SEG_LEN
    r0 = HINGE_R + y0; r1 = HINGE_R + y1
    if i == 0: r0 = HINGE_R + 0.25
    nr = 4; na = 16
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grid = []
    for a_i in range(na+1):
        f = a_i/na
        ang = math.pi/2 + BLUR_LEAD - (BLUR_SPAN + BLUR_LEAD)*f     # from ahead of the blade, sweeping back (CW)
        row = []
        for r_i in range(nr+1):
            r = r0 + (r1 - r0)*r_i/nr
            p = Vector((r*math.cos(ang), r*math.sin(ang) - HINGE_R - y0, 0.0))
            row.append((bm.verts.new(p), (f, r/TIP_R)))
        grid.append(row)
    for a_i in range(na):
        for r_i in range(nr):
            q = [grid[a_i][r_i], grid[a_i+1][r_i], grid[a_i+1][r_i+1], grid[a_i][r_i+1]]
            face = bm.faces.new([p[0] for p in q])
            for loop, p in zip(face.loops, q):
                loop[uv].uv = p[1]
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    ob = new_obj("blade_seg%d_blur" % (i+1), bm)
    ob["mat"] = "rotorblur"; ob["keep_uv"] = 1
    return ob

def build_blade_templates():
    segs = [blade_segment(i) for i in range(NSEG)]
    blurs = [blade_blur_segment(i) for i in range(NSEG)]
    return segs, blurs
