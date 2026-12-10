"""MARROW V2 loop: operating point and temperatures with the frame as the manifold.

    /opt/venv/bin/python -m sim.v2.loop_v2 [--v3]

Three cases, same pump, same radiators, same cold-plate curves (sim/out/<block>_*):
    v1_published   V1 as published: tubes + fittings as a lump-sum allowance
    v1_repriced    V1's five tubes and ten fittings priced with the V2 physics (like for like)
    v2             V2: canals, sleeves, radiator adapters, flanges and organ ducts, V2 loop order
Output: sim/out/v2/loop_v2.json; with --v3 the third case is the V3 manifold (same loop order as V2) and the
output is sim/out/v3/loop.json
"""
from __future__ import annotations

import json

from design import params as P
from sim.loop import loop_model as LM

from . import hydraulics as HY

RPMS = (800, 1000, 1200, 1500, 1800, 2000)


def main():
    blocks = LM.gather_blocks()
    cases = dict(v1_published=dict(plumbing=None, order="v1"),
                 v1_repriced=dict(plumbing=HY.plumbing("v1"), order="v1"),
                 **{P.GEN: dict(plumbing=HY.plumbing("v2"), order="v2")})
    res = dict(cases=list(cases), sweep=[], loads=LM.LOADS)
    mat = "AlSi10Mg"
    for name, kw in cases.items():
        for lk, load in LM.LOADS.items():
            for rpm in RPMS:
                r = LM.solve(mat, blocks, load, rpm, **kw)
                lo = LM.solve(mat, blocks, load, rpm, rad_scale=1 - LM.ASSUME["rad_uncertainty"], **kw)
                hi = LM.solve(mat, blocks, load, rpm, rad_scale=1 + LM.ASSUME["rad_uncertainty"], **kw)
                r.update(case=name, load=lk, gpu_hotspot_band_c=[hi["gpu_hotspot_c"], lo["gpu_hotspot_c"]],
                         cpu_tj_band_c=[hi["cpu_tj_c"], lo["cpu_tj_c"]])
                res["sweep"].append(r)
    # system curves for the operating-point chart
    g, m = blocks["gpu_block"][mat], blocks["monoblock"][mat]
    a = LM.ASSUME
    qs = [round(0.25 * i, 2) for i in range(1, 49)]
    base = lambda q: g["k"] * q ** g["n"] + m["k"] * q ** m["n"] + 2 * a["k_radiator"] * q ** 2 + a["k_heart"] * q ** 2
    res["curves"] = dict(q_lpm=qs, pump_kpa=[round(LM.pump_dp(q), 2) for q in qs])
    for name, kw in cases.items():
        pl = kw["plumbing"] or (lambda q: a["n_fittings"] * a["k_fittings"] * q ** 2)
        res["curves"][name] = [round(base(q) + pl(q), 2) for q in qs]
    HY.OUT.mkdir(parents=True, exist_ok=True)
    (HY.OUT / ("loop_v2.json" if P.GEN == "v2" else "loop.json")).write_text(json.dumps(res, indent=1))
    print("case          load    rpm  L/min  dp_kPa  links_kPa  coolant_max  GPU_hot  CPU_Tj")
    for r in res["sweep"]:
        if r["rpm"] in (1000, 1200, 1500):
            print(f"{r['case']:13s} {r['load']:7s} {r['rpm']:4d}  {r['flow_lpm']:5.2f}  {r['loop_dp_kpa']:6.1f}  "
                  f"{r['dp_parts_kpa']['fittings']:9.1f}  {r['coolant_max_c']:11.1f}  {r['gpu_hotspot_c']:7.1f}  {r['cpu_tj_c']:6.1f}")
    return res


if __name__ == "__main__":
    main()
