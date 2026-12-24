import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import importlib, kgeo, kshape, kparts, preview
for m in (kgeo, kshape, kparts, preview): importlib.reload(m)
from kparts import *
from preview import *
OUT = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
cols = {"skin_cockpit": (0.8, 0.8, 0.75), "skin_root": (0.6, 0.65, 0.6), "door_L": (0.9, 0.6, 0.3), "door_R": (0.9, 0.6, 0.3),
        "glass_ws": (0.1, 0.3, 0.6), "glass_doorL": (0.1, 0.5, 0.7), "glass_doorR": (0.1, 0.5, 0.7),
        "glass_rear": (0.2, 0.2, 0.8), "glass_roof": (0.3, 0.1, 0.6), "glass_chin": (0.0, 0.5, 0.4)}
parts = build_pod_split()
for k, o in parts.items():
    m = material("M_" + k, cols[k]); assign(o, m); smooth(o)
print("PARTS", {k: len(o.data.polygons) for k, o in parts.items()})
setup_workbench()
render_views(OUT, "pod")
