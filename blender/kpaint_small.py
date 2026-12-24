# Mast-mounted sight and rotor-blade painter: blender -b -P kpaint_small.py -- <workdir> <outdir> mms|rotor
import os, sys
ATLAS = sys.argv[-1]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kpaint_core.py"), encoding="utf8").read(), "kpaint_core.py", "exec"))
sc_ = lambda a, b, c_: P*np.array([a, b, c_], np.float32)
n_big = noise(sc_(5, 5, 5), 1)*0.6 + noise(sc_(12, 12, 12), 2)*0.4; n_chip = noise(sc_(95, 95, 95), 4)*0.55 + noise(sc_(210, 210, 210), 5)*0.45; n_fine = noise(sc_(40, 40, 40), 3)
if ATLAS == "mms":
    C0, r0 = MMS_C, MMS_R
    def sph(az, el0, el1, n=160):                          # meridian on the ball (azimuth from the nose, elevation), degrees
        ray = []
        for e in np.linspace(el0, el1, n):
            a, e = math.radians(az), math.radians(e); d = Vector((math.sin(a)*math.cos(e), math.cos(a)*math.cos(e), math.sin(e))); ray.append((C0 + d*1.2, -d))
        return cast(ray, BODY)
    def lat(el, a0, a1, n=400): return cast([(C0 + d*1.2, -d) for d in [Vector((math.sin(math.radians(a))*math.cos(math.radians(el)), math.cos(math.radians(a))*math.cos(math.radians(el)), math.sin(math.radians(el)))) for a in np.linspace(a0, a1, n)]], BODY)
    for az in (56, 180, 304): seam(sph(az, -46, 62)); row(sph(az + 2.4, -46, 62), 0.036, r=0.0038)
    for az in (128, 232): row(sph(az, -46, 62), 0.036, r=0.0038)
    seam(lat(62, 0, 360)); row(lat(59.5, 0, 360), 0.036, r=0.0038); seam(lat(-46, 40, 320)); row(lat(-43.5, 40, 320), 0.036, r=0.0038)
    for az in (0,): row(sph(az, 40, 60), 0.03)
    nr = Vector((0, math.cos(math.radians(22)), math.sin(math.radians(22)))); u_ = Vector((1, 0, 0)); w_ = nr.cross(u_)
    for o in (0.026, -0.026):                               # rivets either side of the raised seam band
        row(cast([(C0 + (u_*math.cos(a) + w_*math.sin(a))*1.2 + nr*o, -(u_*math.cos(a) + w_*math.sin(a))) for a in np.linspace(0, 2*math.pi, 700)], BODY), 0.036, r=0.0038)
    for z in (3.33, 3.45, 3.56, 3.665): row(cast([((math.cos(a)*1.0, math.sin(a)*1.0, z), (-math.cos(a), -math.sin(a), 0)) for a in np.linspace(0, 2*math.pi, 500)], BODY), 0.026, r=0.0042)
    for a in (0.9, 0.9 + math.pi): joint(cast([((math.cos(a), math.sin(a), z), (-math.cos(a), -math.sin(a), 0)) for z in np.linspace(3.31, 3.70, 130)], BODY), 0.026, 0.010)
    grime = np.clip((1 - AO)*1.0 + 0.12*(n_big - 0.5), 0, 1); chip = np.clip((n_chip - 0.60 - WEARD*9)*7, 0, 1)*ss(0.35, 0.6, n_big)
    c0 = lin("3a3c38"); col = np.repeat(c0[None], M, 0)*(1 + 0.18*(n_big - 0.5) + 0.05*(n_fine - 0.5))[:, None]
    def over(m, c_): m = np.clip(m, 0, 1)[:, None]; col[:] = col*(1 - m) + np.asarray(c_, np.float32)*m
    pl = np.flatnonzero((np.abs(X - 0.10) < 0.036) & (np.abs(Z - (C0.z - 0.115)) < 0.016) & (Y > 0.26) & (N[:, 1] > 0.8)); col[pl] = lin("b9b6a4"); ln = pl[np.sin((Z[pl])*900) > 0.45]; col[ln] = lin("4a4a44")
    over(0.10*ss(0.2, 0.9, N[:, 2]), c0*1.7 + 0.02); over(0.06*RIV, c0*2 + 0.03); over(0.62*SEAM, c0*0.10); over(0.30*HALO*(1 - RIV), c0*0.22); over(0.6*grime, c0*0.15); over(chip*0.7, lin("77776c"))
    sm = 0.36 - 0.10*SEAM - 0.10*HALO + 0.10*RIV - 0.16*grime + 0.18*chip; mt = chip*0.55
else:
    seg = np.array([int(n[9]) - 1 if n.startswith("blade_seg") else -1 for n in PARTS])[PART - 1]; main = seg >= 0
    r = np.where(main, 0.42 + 1.229*seg + Y, np.abs(Y) if True else 0); TIP = 5.335
    le = np.clip((X + 0.0601)/0.24, 0, 1)                   # 0 = leading edge
    n_wear = noise(sc_(30, 3, 30), 7)
    strip = main & (r > 0.95) & (le < 0.13); sweep = main & (r > TIP - 0.36) & (X < -0.02 + 0.13*np.clip((r - TIP + 0.36)/0.36, 0, 1)**1.5)
    seamm = np.zeros(M, np.float32)
    for q in ((np.abs(le - 0.135) < 0.008) & main & (r > 0.95), main & (np.abs(r - (TIP - 0.10)) < 0.0025), main & (np.abs(r - 0.95) < 0.0025), main & (np.abs(le - 0.80) < 0.006) & (r > 3.6) & (r < 4.3)): seamm[q] = 1
    SEAM[:] = seamm; HGT[:] = -0.0012*seamm
    scr = main & (np.hypot(np.abs(r - (TIP - 0.085)), (np.mod(X, 0.030) - 0.015)) < 0.0042); RIV[scr] = 1; HGT[scr] = -0.0006
    c0 = lin("1f2020"); col = np.repeat(c0[None], M, 0)*(1 + 0.5*(n_big - 0.5) + 0.25*(n_fine - 0.5))[:, None]
    def over(m, c_): m = np.clip(m, 0, 1)[:, None]; col[:] = col*(1 - m) + np.asarray(c_, np.float32)*m
    er = np.clip(strip*(0.35 + 0.9*ss(0.10, 0.0, le)*(0.4 + n_wear)) + sweep*0.35*n_wear, 0, 1)
    over(er*0.8, lin("6d6a62")); over(main*np.clip((n_wear - 0.55)*2, 0, 1)*0.22, lin("5a5348")); over(0.7*SEAM, (0.003, 0.003, 0.003)); over(0.5*RIV, lin("6d6a62"))
    # tail rotor: black blades with a tan-grey leading-edge guard on the outer half (angled inner end), root placard,
    # bare-metal links and collars, drab output shaft
    tl = ~main; rt = np.abs(Z); ule = X*np.sign(Z)                       # ule: +0.05 at the leading edge, -0.095 at the trailing edge
    bl = tl & (REG == 30) & (rt > 0.27); g_ = np.clip((rt - (0.40 + (0.05 - ule)*1.1))*60, 0, 1)*np.clip((ule - 0.006)*220, 0, 1)*bl
    over(g_*0.92, lin("8d8676")*1.0); over(g_*np.clip((n_wear - 0.5)*2, 0, 1)*0.5, lin("5b574e")); er = np.maximum(er, g_*0.6)
    pl = tl & (REG == 30) & (np.abs(rt - 0.30) < 0.018) & (np.abs(ule + 0.02) < 0.012) & (np.abs(N[:, 1]) > 0.7); col[pl] = lin("8c8b84")
    for r_, h_ in ((8, "8f8f8a"), (1, "4a4a48"), (0, "4a4e34")):
        q = tl & (REG == r_); col[q] = lin(h_)*(1 + 0.3*(n_big[q] - 0.5))[:, None]
    for a_, b_ in ((TIP - 0.055, TIP + 1),): over((main & (r > a_) & (r < b_))*0.75, lin("a08a3a"))      # dull yellow tip band: visible when spinning down
    sm = 0.30 + 0.25*er - 0.1*n_wear*0.5; mt = 0.65*er; q = tl & (REG == 8); sm[q] = 0.55; mt[q] = 0.8; q = tl & (REG == 1); sm[q] = 0.45; mt[q] = 0.6; mt[tl & (REG == 30)] *= 0.3
if ATLAS == "rotor":                                        # green tip lights: a small lens in every blade tip, main and tail (used only by the lit twin of the material)
    lamp = main*ss(TIP - 0.050, TIP - 0.042, r)*ss(0.20, 0.27, le)*ss(0.80, 0.73, le); lamp = np.maximum(lamp, tl*(REG == 30)*ss(TR_R - 0.030, TR_R - 0.025, rt)*ss(0.034, 0.028, np.abs(ule + 0.022)))
    log("tip lights", int((lamp > 0.5).sum()), "texels"); image(np.repeat(lamp[:, None], 3, 1).astype(np.float32), "rotor_e", False); col[:] = col*(1 - lamp[:, None]) + lin("5f8f6a")[None]*lamp[:, None]
image(normal_map(), ATLAS + "_normal", True); image(np.stack([mt, mt, mt, np.clip(sm, 0.02, 1)], 1).astype(np.float32), ATLAS + "_metal", True); image(np.asarray(col, np.float32), ATLAS + "_base", False)
log("DONE", ATLAS, stats)
