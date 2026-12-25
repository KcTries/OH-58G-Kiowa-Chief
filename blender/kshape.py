# OH-58D exterior shape definitions (K-space: X right, Y forward from mast axis, Z height above ground).
# Measurements taken from the Wikimedia OH-58D 3-view (side view 111.3 px/m) - see ref/images.
import math
from mathutils import Vector
from kgeo import *

NOSE_Z = 3.44      # nose tip, metres forward of the mast
BOOM_Z = -2.35     # pod/boom joint
HUB_H = 3.10       # main rotor hub height above ground

# ---------------- fuselage pod ----------------
POD_TOP = pchip([(3.44, 0.86), (3.40, 0.95), (3.31, 1.02), (3.10, 1.12), (2.91, 1.19), (2.70, 1.40),
                 (2.51, 1.59), (2.25, 1.74), (1.96, 1.835), (1.70, 1.865), (1.0, 1.87), (0.0, 1.865),
                 (-1.0, 1.85), (-2.0, 1.83), (-2.35, 1.82)])
POD_BOT = pchip([(3.44, 0.86), (3.40, 0.76), (3.31, 0.68), (3.10, 0.585), (2.80, 0.525), (2.49, 0.50),
                 (1.0, 0.48), (-0.13, 0.465), (-0.70, 0.56), (-1.30, 0.70), (-1.90, 0.86), (-2.15, 1.07),
                 (-2.35, 1.38)])
POD_W = pchip([(3.44, 0.0), (3.43, 0.10), (3.40, 0.19), (3.33, 0.28), (3.23, 0.37), (3.10, 0.48), (3.0, 0.56),
               (2.77, 0.67), (2.5, 0.72), (2.0, 0.73), (0.8, 0.73), (0.2, 0.715), (-0.3, 0.67), (-0.8, 0.59),
               (-1.3, 0.50), (-1.8, 0.405), (-2.1, 0.33), (-2.35, 0.245)])
POD_HC = pchip([(3.44, 0.86), (3.2, 0.90), (2.9, 0.95), (2.5, 1.00), (1.0, 1.02), (-0.5, 1.06),
                (-1.5, 1.28), (-2.0, 1.45), (-2.35, 1.60)])
POD_NUP = pchip([(3.44, 2.1), (3.1, 2.4), (2.7, 3.2), (2.2, 4.0), (-0.5, 4.0), (-1.5, 3.3), (-2.35, 2.2)])
POD_NDN = pchip([(3.44, 2.1), (3.1, 2.6), (2.6, 3.6), (2.2, 4.2), (-0.2, 4.2), (-1.5, 3.2), (-2.35, 2.2)])

def pod_ring(z, seg):
    top, bot, hc = POD_TOP(z), POD_BOT(z), POD_HC(z)
    w = max(POD_W(z), 0.002)
    return superring(hc, w, max(top-hc, 0.002), max(hc-bot, 0.002), POD_NUP(z), POD_NDN(z), seg)

POD_SEG = 96
def pod_stations():
    return tip_stations(NOSE_Z, 3.10, 14, 2.0)[:-1] + stations([(3.10, 1.0, 0.05), (1.0, -0.2, 0.06),
                                                               (-0.2, BOOM_Z, 0.10)])

def build_pod():
    return loft_fit("pod", pod_stations(), pod_ring, 192, tol=0.0010, cap_back=False, tip_front=True)

# ---------------- tail boom ----------------
BOOM_END = -6.72
BOOM_HC = pchip([(BOOM_Z, 1.60), (BOOM_END, 1.79)])
BOOM_A = pchip([(BOOM_Z, 0.22), (BOOM_END, 0.085)])
BOOM_W = pchip([(BOOM_Z, 0.245), (BOOM_END, 0.105)])
BOOM_SEG = 28

def boom_ring(z, seg):
    return superring(BOOM_HC(z), BOOM_W(z), BOOM_A(z), BOOM_A(z), 2.2, 2.2, seg)

def build_boom(z0, z1, name):
    zs = stations([(z0, z1, 0.75)])                          # straight taper: rings only to keep the faces well shaped
    return loft(name, zs, lambda z: boom_ring(z, BOOM_SEG), BOOM_SEG, cap_front=False, cap_back=True)

def build_driveshaft_cover(z0, z1, name):
    # flat-topped fairing along the boom top
    def ring(z):
        top = BOOM_HC(z) + BOOM_A(z)
        hc = top + 0.0
        return superring(hc - 0.02, 0.088, 0.152, 0.06, 4.0, 3.0, 20)          # tall cover: about 13 cm above the boom
    return loft(name, stations([(z0, z1, 0.75)]), ring, 20)

# ---------------- doghouse (transmission / engine fairing), scooped OH-58D version ----------------
# Laid out from side-on photos (Aoki-1, 01-332) and front views (Hukou, Iraq 2004, Kandahar 30959).
# Core = hump behind the windscreen + transmission/engine cowl; the scoop hood and the deck plate are separate.
DECK_H = pchip([(1.10, 2.325), (0.66, 2.345), (0.0, 2.405), (-0.60, 2.45), (-1.10, 2.475), (-1.50, 2.465),
                (-2.0, 2.40), (-2.22, 2.36)])            # top of the deck plate: rises aft, droops at the tail end
DH_TOP = pchip([(1.46, 1.84), (1.38, 1.96), (1.25, 2.035), (1.07, 2.08), (0.80, 2.105), (0.50, 2.115), (0.0, 2.115),
                (-0.36, 2.115), (-0.42, 2.20), (-0.50, 2.36), (-0.55, 2.42), (-0.60, 2.43), (-1.10, 2.455), (-1.50, 2.445),
                (-2.0, 2.38), (-2.085, 2.365), (-2.10, 2.29), (-2.13, 2.16), (-2.20, 2.03), (-2.28, 1.96), (-2.35, 1.92)])
DH_W = pchip([(1.46, 0.22), (1.38, 0.31), (1.20, 0.37), (0.95, 0.40), (0.44, 0.41), (0.0, 0.42), (-0.60, 0.42),
              (-1.40, 0.41), (-1.90, 0.385), (-2.10, 0.36), (-2.35, 0.27)])
DH_BASE = 1.70   # loft bottom tucked inside the pod roof
HOOD_W = pchip([(1.0, 0.345), (0.94, 0.41), (0.82, 0.485), (0.62, 0.54), (0.40, 0.56), (0.0, 0.57), (-0.60, 0.565)])
HOOD_B = pchip([(1.0, 2.02), (0.80, 2.045), (0.50, 2.065), (0.0, 2.065), (-0.60, 2.03)])
HOOD_Z0, HOOD_Z1 = 1.0, -0.60
DECK_W = pchip([(0.66, 0.40), (0.60, 0.455), (0.45, 0.50), (0.0, 0.535), (-0.50, 0.54), (-0.62, 0.535), (-0.80, 0.505), (-1.10, 0.475),
                (-1.90, 0.445), (-2.10, 0.41), (-2.18, 0.35), (-2.21, 0.27)])
_dhn = pchip([(1.46, 2.8), (1.15, 3.0), (0.80, 3.8), (0.40, 4.6), (-0.30, 5.0), (-0.55, 8.0), (-2.35, 8.0)])
def DH_N(z): return _dhn(min(max(z, -2.35), 1.46))

def dh_ring(z, seg):
    return superring(DH_BASE, DH_W(z), DH_TOP(z) - DH_BASE, 0.001, DH_N(z), 2.0, seg)

def build_doghouse(z0, z1, name, seg=64):
    zs = [z0]
    for z in stations([(z0, z1, 0.06)]):
        if z < zs[-1] - 1e-4: zs.append(z)
    extra = [1.46, 1.42, 1.38, -0.36, -0.42, -0.50, -0.55, -0.60, -2.085, -2.093, -2.10, -2.115, -2.13, -2.16, -2.20, -2.24, -2.28]
    zs = sorted(set([round(z, 4) for z in zs] + [e for e in extra if z1 < e < z0]), reverse=True)
    return loft_fit(name, zs, dh_ring, 192, tol=0.0012, refine=2)

def build_hood(name, seg=72):
    """Scoop hood: one rounded body wider than the cowl, its front face raked back; mouth is cut out later."""
    def ring(z, seg):
        t = DECK_H(z) - 0.007; b = HOOD_B(z); s = 1.0
        if z > 0.965: s = 1 - 0.10*(z - 0.965)/0.035          # soft front edge
        c = 0.5*(t + b); a = 0.5*(t - b)*s
        return superring(c, HOOD_W(z)*(0.5 + 0.5*s), a, a, 7.0, 4.0, seg)
    zs = [1.0, 0.99, 0.965] + stations([(0.93, HOOD_Z1, 0.06)])
    def rake(P):                                                # rake: the top of the front face lies 0.32 m aft
        z = P[..., 1]; k = ((z - 0.15)/0.85).clip(0, 1); k = k*k*(3 - 2*k); f = ((P[..., 2] - 2.10)/0.23).clip(0, 1)
        P[..., 1] = z - 0.32*k*f; return P
    return loft_fit(name, zs, ring, 192, tol=0.0012, deform=rake, refine=3, strips=True)

def build_deck_lip(name):
    """Deck plate: flush over the hood, overhanging the narrower engine cowl like a hat brim, drooping aft."""
    zs = [0.655, 0.64, 0.60] + stations([(0.52, -1.90, 0.08)]) + [-1.98, -2.05, -2.10, -2.14, -2.18, -2.20, -2.21]
    def ring(z, seg):
        th = 0.018*(1.0 if -2.18 < z < 0.645 else 0.45)
        return superring(DECK_H(z) - 0.018, DECK_W(z), th, th, 6.0, 6.0, seg)
    return loft_fit(name, zs, ring, 160, tol=0.002, refine=2)

# ---------------- skids ----------------
# Measured off the Hongchailin side view (S3), the low telephoto DVIDS 241757 and the ship-unloading front view:
# skid tubes 0.97 m either side, toe tip 0.67 m ahead of the front tube, heel 0.41 m behind the rear one.
SKID_X = 0.97
SKID_R = 0.052
SKID_H = 0.056                       # tube centre height: leaves room for the wear shoe
SKID_HEEL, SKID_BEND = -0.54, 1.79   # straight part
SKID_BR, SKID_TOE = 0.30, math.radians(34)
CT_Y, CT_R = (1.43, -0.13), 0.034
def skid_frame(y):
    """(centre y, centre z, tangent angle) of the skid tube; past SKID_BEND, y counts distance along the tube."""
    d = y - SKID_BEND
    if d <= 0: return y, SKID_H, 0.0
    a = min(d/SKID_BR, SKID_TOE); r = max(0.0, d - SKID_BR*SKID_TOE)
    return SKID_BEND + SKID_BR*math.sin(a) + r*math.cos(a), SKID_H + SKID_BR*(1 - math.cos(a)) + r*math.sin(a), a

def cross_half(side, zt):
    """One side of a cross tube: level under the belly, then a single long bow down and out to the skid."""
    x0, x1, z1 = 0.42, 0.935, 0.13
    th = 2*math.atan((zt - z1)/(x1 - x0)); R = (x1 - x0)/math.sin(th); n = 14
    pts = [Vector(((x0 + R*math.sin(th*i/n))*side, 0, zt - R*(1 - math.cos(th*i/n)))) for i in range(n + 1)]
    d = Vector((math.cos(th)*side, 0, -math.sin(th))); pts.append(pts[-1] + d*((z1 - SKID_H)/math.sin(th)))
    return pts, d

# ---------------- tail surfaces ----------------
FIN_X = 0.172        # the fin hangs on the right side of the boom
def fin_points():
    """Chevron fin outline (y, h): tip, elbow at boom height, lower tip (3-view, checked against the right-side photos)."""
    return dict(up_le=(-6.86, 3.04), up_te=(-7.17, 3.05), mid_le=(-6.13, 1.85), mid_te=(-6.69, 1.85), dn_le=(-6.60, 0.99), dn_te=(-6.94, 1.02))

TR_HUB = Vector((-0.335, -6.49, 1.965))   # tail rotor hub: out on the left on a long shaft
TR_R = 0.825
HSTAB = dict(z_le=-3.69, chord=0.62, h=1.66, half_span=1.27)

MMS_C = Vector((0, 0.0, 3.94))        # mast sight: ball centre; the model itself is kmms2.py, put in by kmms2swap.py
MMS_R = 0.324
