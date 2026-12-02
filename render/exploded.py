"""Exploded views of the assembled scene (run inside Blender on a built .blend):

    blender -b build/marrow_hero.blend --python render/exploded.py -- still <name> [--factor 1] [--az -52 --el 17 --dist 2500]
    blender -b build/marrow_hero.blend --python render/exploded.py -- anim <name> --frames 0:47 --total 48

Part offsets come from design/explode.json, the same table the web theatre uses (--table explode_v2 for V2).
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bpy
from mathutils import Vector

import marrow_scene as ms

REPO = pathlib.Path(__file__).resolve().parents[1]
_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
_tab = _argv[_argv.index("--table") + 1] if "--table" in _argv else "explode"
TABLE = json.loads((REPO / "design" / f"{_tab}.json").read_text())
EN, ES = Vector(TABLE["basis"]["en"]), Vector(TABLE["basis"]["es"])


def offset_of(row):
    return (Vector((row.get("x", 0.0), row.get("y", 0.0), row.get("z", 0.0))) + EN * row.get("en", 0.0) + ES * row.get("es", 0.0))


def tops():
    """Top-level scene objects (children of the mm root), with their rest location."""
    root = bpy.data.objects.get("MARROW_ROOT")
    out = []
    for o in bpy.data.objects:
        if o.parent is root and o.type in {"MESH", "EMPTY"}:
            if "rest" not in o:
                o["rest"] = list(o.location)
            out.append(o)
    return out


def explode(f):
    """Move every top-level object to factor f (0 assembled .. 1 fully exploded)."""
    lift = Vector((0, 0, TABLE.get("lift", 0.0)))
    hit = set()
    for o in tops():
        row = next((r for r in TABLE["parts"] if o.name.startswith(r["match"])), None)
        rest = Vector(o["rest"])
        if row is None:
            o.location = rest
            continue
        hit.add(row["match"])
        if row.get("fade"):
            hide = f > 0.02
            for c in [o] + list(o.children_recursive):
                c.hide_render = hide
            continue
        o.location = rest + (offset_of(row) + (Vector() if row.get("nolift") else lift)) * f
    return hit


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    mode, name = argv[0], argv[1]
    o = dict(res="1600x900", spp="64", out=str(ms.BUILD / "stills"), factor="1", az="-52", el="17", dist="2500", lens="50",
             frames="0:47", total="48", exposure="0.25", tx="0", ty="150", tz="170", fstop="16", table="explode")
    for i in range(2, len(argv) - 1, 2):
        o[argv[i][2:]] = argv[i + 1]
    res = tuple(int(v) for v in o["res"].split("x"))
    out = pathlib.Path(o["out"])
    out.mkdir(parents=True, exist_ok=True)
    sc = ms.render_settings(res=res, spp=int(o["spp"]), exposure=float(o["exposure"]))
    sc.use_nodes = False
    sc.render.use_persistent_data = True
    cam = sc.camera
    cam.data.lens = float(o["lens"])
    tgt = Vector((float(o["tx"]), float(o["ty"]), float(o["tz"])))
    ms.aim(cam, ms.orbit(float(o["az"]), float(o["el"]), float(o["dist"]), tgt), tgt, fstop=float(o["fstop"]))
    if mode == "still":
        hit = explode(float(o["factor"]))
        print("matched:", sorted(hit), flush=True)
        ms.render_still(out / f"{name}.png")
    else:
        a, b = [int(v) for v in o["frames"].split(":")]
        total = int(o["total"])
        for f in range(a, b + 1):
            explode(ease(1.0 - f / max(total - 1, 1)))         # frame 0 exploded, last frame assembled
            ms.render_still(out / f"{name}_{f:04d}.png")


main()
