"""Turn inside-out meshes the right way round, in place: every triangle wound so its normal points out of the part.

    /opt/venv/bin/python tools/fix_winding.py [files ...]      (default: exports/print/*.stl and build/*.ply)

Meshes made before design/sdf.py checked the winding came out inside-out (negative signed volume). Reversing each
triangle's vertex order fixes that exactly: no vertex moves. Meshes that are already right are left alone.
Run tools/export_3mf.py afterwards to rewrite the 3MF print files from the fixed STLs.
"""
import pathlib
import sys

import numpy as np
import trimesh

ROOT = pathlib.Path(__file__).resolve().parent.parent


def signed_volume(m):
    t = m.triangles
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def main(paths):
    for p in paths:
        m = trimesh.load(p, process=False)
        v = signed_volume(m)
        if v >= 0:
            print(f"  ok       {p.name}")
            continue
        m.faces = m.faces[:, ::-1]
        m.export(p)
        print(f"  flipped  {p.name}  ({v / 1000:.1f} -> {signed_volume(m) / 1000:.1f} cm3)")


if __name__ == "__main__":
    args = [pathlib.Path(a) for a in sys.argv[1:]]
    main(args or sorted((ROOT / "exports" / "print").glob("*.stl")) + sorted((ROOT / "build").glob("*.ply")))
