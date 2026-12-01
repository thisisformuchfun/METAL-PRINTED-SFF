"""Write the tube centre-lines and port positions (WORLD mm) to build/loop_paths.json:

    blender -b --python render/dump_loop_paths.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import marrow_scene as ms
from pcp_geom import smooth_path

routes, P = ms.tube_routes()
out = dict(tubes={}, ports={})
for name, pts in routes.items():
    path = smooth_path([tuple(v) for v in pts], 5.0)
    out["tubes"][name] = [[round(float(c), 2) for c in p] for p in path]
for k, (p, d) in P.items():
    out["ports"][k] = dict(p=[round(float(c), 2) for c in p], d=[round(float(c), 4) for c in d])
(ms.BUILD / "loop_paths.json").write_text(json.dumps(out))
print("LOOP_PATHS", {k: len(v) for k, v in out["tubes"].items()})
