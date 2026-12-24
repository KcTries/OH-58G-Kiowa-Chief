# ktiplights.py -- <texdir>... : lit twins of the rotor blur sheet (rotorblur_base): a thin green arc swept by the light in each blade tip.
# u = 0 leading end of a blade's sector -> 1 trailing end, v = radius / tip radius (krotor.py). Main and tail rotor differ in the width of the arc only.
import bpy, sys, os, numpy as np
D = sys.argv[sys.argv.index("--") + 1:]
im = bpy.data.images.load(os.path.join(D[0], "rotorblur_base.png")); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
ss = lambda x0, x1, x: (lambda t: t*t*(3 - 2*t))(np.clip((x - x0)/(x1 - x0), 0, 1)); u = (np.arange(w) + .5)/w; v = (np.arange(h) + .5)/h
sweep = ss(0.02, 0.20, u)*ss(1.0, 0.30, u)                              # brightest where the blade is, trailing off behind it
for name, mid, half in (("rotorblur_lit", 0.984, 0.0060), ("tailblur_lit", 0.968, 0.0170)):
    arc = (ss(half, half*0.45, np.abs(v - mid))[:, None]*sweep[None]).astype(np.float32); b = a.copy(); b[..., :3] = b[..., :3]*(1 - arc[..., None]) + np.array([.02, .10, .03])*arc[..., None]; b[..., 3] = np.maximum(b[..., 3], arc)
    e = np.ones_like(a); e[..., :3] = arc[..., None]
    for d in D:
        for n, p in ((name, b), (name + "_e", e)):
            o = bpy.data.images.new(n, w, h, alpha=True); o.alpha_mode = 'CHANNEL_PACKED'; o.pixels.foreach_set(p.astype(np.float32).ravel()); o.filepath_raw = os.path.join(d, n + ".png"); o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
    print("TIP", name, w, h, "arc texels tall %.1f" % (2*half*h))
