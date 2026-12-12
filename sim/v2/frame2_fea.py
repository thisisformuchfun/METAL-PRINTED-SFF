"""Linear-elastic FEA of the V2 skeleton (the frame that is also the manifold).

Same solver as V1 (sim/fea/frame_fea.py: voxel hex-8 elements, AMG-CG, same three load cases), with
    - the frame2 segments, voxelised from their CAD fields (canals included, so the bones are tubes)
    - the vertebra flanges bonded where their faces meet (2 x M5 each)
    - V2 organ masses, the heart on its V2 ears, the radiators on their V2 pads (eight in the lean build:
      outer ribs at the top and bottom rows, inner pads at the middle rows)
    - the coolant in the canals as a load along their centre-lines
    - the crown lifted at the loop's highest point (the bleed boss)
and two metals: AlSi10Mg (the default: one metal in the whole loop) and 316L (the option).

    /opt/venv/bin/python -m sim.v2.frame2_fea [voxel_mm=1.5] [AlSi10Mg|316L ...] [--v3]
Outputs: sim/out/v2/summary_<metal>.json (+ fields); --v3 (or MARROW_GEN=v3): the V3 frame, sim/out/v3/. A voxel size
other than 1.5 mm is added to the file name (summary_<metal>_1.25mm.json), so runs at two resolutions sit side by side.

V3: the pump top is part of the frame, so its printed mass is frame self-weight; the pump motor and the coolant in
the heart hang on the four M4 screw bosses of its mating face.
"""
from __future__ import annotations

import json
import sys

import numpy as np
from scipy import ndimage as ndi

from design import canals as C
from design import frame as F1
from design import frame2 as F2
from design import params as P
from sim.fea import frame_fea as FEA

from . import hydraulics as HY

METALS = {
    "AlSi10Mg": dict(E=70e9, nu=0.33, rho=2670.0, yield_=230e6,
                     source="as-built SLM AlSi10Mg, typical datasheet values (E 70 GPa, Rp0.2 230 MPa) [ASM]"),
    "316L": dict(E=180e9, nu=0.30, rho=7980.0, yield_=400e6, source="JLC3DP 316L SLM datasheet values"),
}
META = P.HERE.parent / "exports" / "meta" if hasattr(P, "HERE") else None


def meta_mass(name, default):
    try:
        return json.loads((META / f"{name}.json").read_text())["mass_g"] / 1000.0
    except Exception:  # noqa: BLE001
        return default


_VOX = {}


def voxelise_v2(hv):
    if hv in _VOX:                       # both metals share one voxel model
        occ, lo, hv_ = _VOX[hv]
        return occ.copy(), lo, hv_
    lo = np.array([-142.0, 8.0, 0.0])
    hi = np.array([142.0, 316.0, 398.0])
    n = np.ceil((hi - lo) / hv).astype(int)
    occ = np.zeros(n, dtype=np.uint8)
    cx = [lo[i] + hv * (np.arange(n[i]) + 0.5) for i in range(3)]
    for pid, seg in enumerate(F2.SEGMENTS, start=1):
        f, g, _ = F2.build(seg, min(0.75, hv / 2))
        sl = []
        for i in range(3):
            a = int(np.searchsorted(cx[i], g.lo[i] + g.h))
            b = int(np.searchsorted(cx[i], g.hi[i] - g.h))
            sl.append(slice(a, max(b, a)))
        X, Y, Z = np.meshgrid(*[(cx[i][sl[i]] - g.lo[i]) / g.h for i in range(3)], indexing="ij")
        val = ndi.map_coordinates(f, [X, Y, Z], order=1, mode="nearest")
        sub = occ[tuple(sl)]
        sub[(val < 0) & (sub == 0)] = pid
        print(f"  voxelised {seg}: {(val < 0).sum():,} voxels", flush=True)
        del f
    lab, nl = ndi.label(occ > 0)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    keep = sizes.argmax()
    dropped = int(((lab > 0) & (lab != keep)).sum())
    occ[(lab > 0) & (lab != keep)] = 0
    print(f"  bonded frame: {int((occ > 0).sum()):,} voxels, {nl} components, dropped {dropped} voxels "
          f"(the flanges bond the segments where their faces meet)")
    _VOX[hv] = (occ.copy(), lo, hv)
    return occ, lo, hv


def canal_points(step=15.0):
    """(point, coolant mass kg) along every canal."""
    a, _ = HY.section(P.WET["canal_r"], True)
    kg_per_mm = a * 1e-9 * HY.FLUID["rho"]
    R, _ = C.runs()
    out = []
    for r in R.values():
        pl = r["pl"]
        d = np.linalg.norm(np.diff(pl, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(d)])
        for t in np.arange(step / 2, s[-1], step):
            out.append((np.array([np.interp(t, s, pl[:, i]) for i in range(3)]), kg_per_mm * step))
    return out


def load_points_v2():
    L = []
    gp = F1.gpu_points()
    m_gpu = P.GPU["mass_pcb_kg"] + meta_mass(P.NAMES["gpu_block"], 0.554) + 0.0634 * 1.035 + 0.10
    for (x, s) in gp.values():
        L.append((F1.S(x, s, F1.N_GPU_PAD - 2.0), m_gpu / 4, "gpu"))
    m_brd = P.BOARD["mass_kg"] + 0.08 + meta_mass(P.NAMES["monoblock"], 0.244) + 0.0559 * 1.035 + 0.031 + 0.20
    for (x, s) in F1.board_points():
        L.append((F1.S(x, s, F1.N_BRD_PAD - 2.0), m_brd / 4, "board"))
    if P.WET["heart_fused"]:
        from design import heart as HT
        m_heart = 0.22 + 0.0631 * 1.035                   # pump motor + the coolant in the pump top (the top is frame)
        for (sx, sy) in HT.SCREW:
            L.append((np.array(C.heart(sx, sy, 2.0)), m_heart / 4, "heart"))
    else:
        m_heart = 0.22 + meta_mass("heart_v2", 0.170) + 0.0631 * 1.035
        for (x, s) in F2.heart_ears_v2():
            L.append((F1.S(x, s, F1.N_HEART - 3.0), m_heart / 3, "heart"))
    rz = F2.rad_z()
    outer_rows = list(rz) if P.V2["rad_mid_ribs"] else ["top", "bot"]
    pads = [(sx * 112.5, rz[k]) for k in outer_rows for sx in (-1, 1)] + [(sx * 7.5, rz[k]) for k in ("mid_lo", "mid_hi") for sx in (-1, 1)]
    m_rad = 2 * P.MASSES["radiator_wet"]
    for (x, z) in pads:
        L.append((np.array([x, P.RAD["y_rear"] + 2.0, z]), m_rad / len(pads), "radiator"))
    psu_lo, psu_sz = np.array(P.PSU["lo"]), np.array(P.PSU["size"])
    yo = psu_lo[1] + psu_sz[1] / 2
    for (px, py) in ((0, psu_lo[1] + 18), (0, psu_lo[1] + psu_sz[1] - 18), (-68, yo), (68, yo)):
        L.append((np.array([px, py, psu_lo[2] - 1.5]), P.PSU["mass_kg"] / 4, "psu"))
    for (p, m) in canal_points():
        L.append((p, m, "coolant"))
    return L


def crown_point():
    R, _ = C.runs()
    pl = R["M"]["pl"]
    return pl[int(np.argmax(pl[:, 2]))]


def main(hv=1.5, metals=("AlSi10Mg", "316L")):
    out = HY.OUT
    res = {}
    for m in metals:
        print(f"== {m} ==", flush=True)
        s = FEA.solve(hv, vox=voxelise_v2, loads_fn=load_points_v2, crown_pt=crown_point(), mat=METALS[m], out=out,
                      parts=list(F2.SEGMENTS), tag=f"_{m}" + ("" if hv == 1.5 else f"_{hv:g}mm"),
                      notes=["vertebra flanges modelled as bonded where their faces meet (2 x M5 each)",
                             "coolant in the canals included as a distributed load",
                             (f"voxel hex-8 mesh at {hv} mm: a 16 mm wet bone with a 10 mm canal has ~{3.0 / hv:.0f} elements "
                              f"through its wall" if P.GEN == "v2" else
                              f"voxel hex-8 mesh at {hv} mm: the V3 wet bones have a 2 mm wall, ~{2.0 / hv:.0f} elements through it")
                             + ", so stiffness is approximate (deflections likely under-predicted by 10-25 %)"])
        res[m] = s
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    args = [a for a in args if not a.startswith("--")]
    hv = float(args[0]) if args and args[0][0].isdigit() else 1.5
    mets = [a for a in args if a in METALS] or ["AlSi10Mg", "316L"]
    main(hv, mets)
