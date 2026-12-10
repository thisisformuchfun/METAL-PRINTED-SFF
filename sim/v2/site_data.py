"""Everything V2 the renders, the site and the README need, in one file:

    /opt/venv/bin/python -m sim.v2.site_data            (python -m sim.v3.site_data: the same for V3, build/v3_paths.json, docs/data/v3.json)

    build/v2_paths.json   canal centre-lines, terminals, sleeves, flanges (WORLD mm) for Blender
    docs/data/v2.json     the same geometry (decimated) + hydraulics, loop, FEA and cost results for the site
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from design import canals as C
from design import frame2 as F2
from design import params as P

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUTD = ROOT / "sim" / "out" / P.GEN
V = P.WET


def r2(a):
    return [round(float(v), 2) for v in a]


def resample(pl, step):
    d = np.linalg.norm(np.diff(pl, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(d)])
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, pl[:, i]) for i in range(3)], axis=1)


def geometry(step):
    R, T = C.runs()
    runs = {k: dict(start=r["start"], end=r["end"], length_mm=round(float(np.linalg.norm(np.diff(r["pl"], axis=0), axis=1).sum()), 1),
                    pts=[r2(p) for p in resample(r["pl"], step)]) for k, r in R.items()}
    terms = {}
    for k, t in T.items():
        rad = k.startswith("rad")
        terms[k] = dict(face=r2(t["face"]), dir=[round(float(v), 4) for v in t["dir"]], bottom=r2(t["bottom"]),
                        kind="fused" if t["fused"] else ("adapter" if rad else "sleeve"))
        # the sleeve (or the adapter's spigot) runs from 1 mm off the terminal's bore bottom into the organ's bore
        a = t["bottom"] + t["dir"] * 1.0
        b = t["face"] + t["dir"] * (V["sleeve_gap"] + V["bore_depth"] - 1.0) if not rad else t["face"] + t["dir"] * 5.0
        terms[k]["sleeve"] = [r2(a), r2(b)]
    fl = {jn: dict(c=r2(c), segs=list(F2.JOINT_SEGS[jn])) for jn, c in F2.joint_centres().items()}
    return dict(runs=runs, terminals=terms, flanges=fl,
                flange=dict(od=V["flange_od"], t=V["flange_t"], bolt_r=V["flange_bolt_circle"] / 2),
                canal_r=V["canal_r"], bone_r=V["bone_r"], sleeve=dict(od=V["sleeve_od"], id=V["sleeve_id"], gap=V["sleeve_gap"]))


def results():
    load = lambda n: json.loads((OUTD / n).read_text()) if (OUTD / n).exists() else None
    out = {}
    hy = load("hydraulics.json")
    if hy:
        def grp(rows):
            return [dict(name=r["name"], dp=r["dp_kpa"], L=r["length_mm"], v=r["v_ms"]) for g in rows.values() for r in g]
        out["hydraulics"] = dict(q_ref=hy["q_ref_lpm"], v2_total=hy["v2_total_kpa"], v1_total=hy["v1_total_kpa"],
                                 canal_length_mm=hy["canal_length_mm"], v1_tube_length_mm=hy["v1_tube_length_mm"],
                                 v2=grp(hy["v2"]), v1=grp(hy["v1"]), section=hy["canal_section"])
    lp = load("loop_v2.json") or load("loop.json")
    if lp:
        keep = ("case", "load", "rpm", "flow_lpm", "loop_dp_kpa", "coolant_max_c", "gpu_hotspot_c", "cpu_tj_c", "tubes_c",
                "dp_parts_kpa", "gpu_hotspot_band_c", "cpu_tj_band_c", "coolant_gpu_in_c", "coolant_mono_in_c")
        out["loop"] = dict(sweep=[{k: r[k] for k in keep} for r in lp["sweep"]], curves=lp["curves"])
    fea = {}
    for m in ("AlSi10Mg", "316L"):
        s = load(f"fea_summary_{m}.json") or load(f"summary_{m}.json") or load(f"summary_{m}_1.25mm.json")
        if s:
            fea[m] = dict(elements=s["elements"], mass_frame_kg=round(s["mass_frame_kg"], 2), mass_components_kg=round(s["mass_components_kg"], 2),
                          material=s["material"],
                          cases=[dict(name=c["name"], max_disp_mm=round(c["max_disp_mm"], 2), vm_max_MPa=round(c["vm_max_smoothed_MPa"], 1),
                                      sf=round(c["safety_factor_yield"], 1), where=c.get("vm_max_part")) for c in s["cases"]])
    v1 = ROOT / "sim" / "out" / "fea" / "summary.json"
    if v1.exists():
        s = json.loads(v1.read_text())
        fea["V1_316L"] = dict(elements=s["elements"], mass_frame_kg=round(s["mass_frame_kg"], 2), mass_components_kg=round(s["mass_components_kg"], 2),
                              material=s["material"],
                              cases=[dict(name=c["name"], max_disp_mm=round(c["max_disp_mm"], 2), vm_max_MPa=round(c["vm_max_smoothed_MPa"], 1),
                                          sf=round(c["safety_factor_yield"], 1), where=c.get("vm_max_part")) for c in s["cases"]])
    if fea:
        out["fea"] = fea
    co = load("cost.json")
    if co:
        out["cost"] = co
    return out


def main():
    g = geometry(3.0)
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / f"{P.GEN}_paths.json").write_text(json.dumps(g))
    site = dict(geometry=geometry(6.0), **results())
    if P.GEN != "v2" and (OUTD / "compare.json").exists():
        site["compare"] = json.loads((OUTD / "compare.json").read_text())
    (ROOT / "docs" / "data").mkdir(parents=True, exist_ok=True)
    out = ROOT / "docs" / "data" / f"{P.GEN}.json"
    out.write_text(json.dumps(site, separators=(",", ":")))
    print(f"{P.GEN}_paths:", {k: len(v["pts"]) for k, v in g["runs"].items()}, "| site keys:", list(site),
          round(out.stat().st_size / 1e3), "kB")


if __name__ == "__main__":
    main()
