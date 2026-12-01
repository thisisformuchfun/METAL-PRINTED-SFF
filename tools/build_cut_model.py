"""Web model of the 4090 block cut through the die and coloured by simulated metal temperature:

    PYTHONPATH=. /opt/venv/bin/python tools/build_cut_model.py     -> build/web_cut_raw.glb

The half below the die centre is kept, so the cut faces up the slope and can be looked into from above.
Vertices are written in the viewer's frame (metres, Y up), in the block's assembled position.
"""
import json
import pathlib

import numpy as np
import trimesh
from matplotlib import cm
from scipy import ndimage as ndi

from design import gpu_block as GB
from design import sdf
from sim.post import site_assets as SA

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main(h=0.3, faces=380_000, tag="gpu_block_AlSi10Mg_3"):
    f, grid, info = GB.build(h=h, verbose=False)
    x, y, z = grid.coords()
    fc = np.maximum(f, (y - GB.CY).astype(np.float32))
    m = sdf.mesh(fc, grid)
    sdf.smooth(m, iters=1)
    m = sdf.decimate(m, faces)
    fl, s = SA.load(tag)
    (xa, ya, za), hh = SA.axes_of(fl)
    Ts = SA.fill_nearest(np.asarray(fl["Ts"], dtype=np.float32))
    v = np.asarray(m.vertices)
    c = [(v[:, i] - fl["origin_mm"][i]) / hh for i in range(3)]
    t = ndi.map_coordinates(Ts, c, order=1, mode="nearest")
    site = json.loads((ROOT / "docs" / "data" / "site.json").read_text())
    tmax = float(site["sims"].get("gpu_thermal_scale_K") or np.nanmax(fl["Ts"]))
    srgb = cm.inferno(np.clip(t / tmax, 0, 1))[:, :3]
    lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)        # glTF vertex colours are linear
    rgba = np.concatenate([np.round(lin * 255), np.full((len(lin), 1), 255)], axis=1).astype(np.uint8)
    vw = SA.to_world(v, "gpu")
    vv = np.stack([vw[:, 0], vw[:, 2], -vw[:, 1]], axis=1) * 1e-3
    mesh = trimesh.Trimesh(vv, np.asarray(m.faces), vertex_colors=rgba, process=False)
    _ = mesh.vertex_normals                      # computed here so the exporter writes them
    sc = trimesh.Scene()
    sc.add_geometry(mesh, node_name="gpu_block_cut", geom_name="gpu_block_cut")
    out = ROOT / "build" / "web_cut_raw.glb"
    sc.export(out)
    print("cut model", len(mesh.faces), "faces", round(out.stat().st_size / 1e6, 1), "MB; t range", float(t.min()), float(t.max()), "scale", tmax)


if __name__ == "__main__":
    main()
