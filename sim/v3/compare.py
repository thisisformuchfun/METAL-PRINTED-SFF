"""V2 against V3, every number read from the two generations' own outputs:

    /opt/venv/bin/python -m sim.v3.compare
Reads  sim/out/v2/{hydraulics,loop_v2,cost,interference,summary_AlSi10Mg_1.25mm}.json and exports/meta/*_v2.json, frame2_*.json
       sim/out/v3/{hydraulics,loop,cost,interference,summary_AlSi10Mg_1.25mm}.json and exports/meta/*_v3.json, frame3_*.json
Writes sim/out/v3/compare.json and prints the results table (markdown) used in the pull request and README.
Every figure is simulated or estimated; nothing has been printed or tested.
"""
from __future__ import annotations

import json
import pathlib

from design import params as P
from design import v2check

ROOT = pathlib.Path(__file__).resolve().parents[2]
O2, O3 = ROOT / "sim" / "out" / "v2", ROOT / "sim" / "out" / "v3"
META = ROOT / "exports" / "meta"


def jl(p):
    return json.loads(p.read_text())


def op(loop, case, load="full", rpm=1500):
    return next(r for r in loop["sweep"] if r["case"] == case and r["load"] == load and r["rpm"] == rpm)


def fea(d):
    return {c["name"].split()[0]: c for c in d["cases"]}


def checks(gen, organs, frames):
    out = {}
    for n in organs + frames:
        m = jl(META / f"{n}.json")
        c = m.get("checks", {})
        ok = dict(fits_envelope=m["fits_envelope"], watertight=m["print_stl"]["watertight"])
        if "any_leak" in c:
            ok.update(no_leak=not c["any_leak"], no_crosstalk=not c["crosstalk"])
            ok.update({k: v for k, v in c.items() if k.startswith("joined_")})
        if "inlet_outlet_connected" in c:
            ok.update(connected=c["inlet_outlet_connected"], no_leak=not c["wet_leaks_to_outside"])
        if "duct_needs_supports" in c:
            ok.update(no_internal_supports=not c["duct_needs_supports"])
        out[n] = dict(ok=ok, longest_mm=m["longest_mm"], bbox_mm=m["bbox_mm"], volume_cm3=m["volume_cm3"], mass_g=m["mass_g"])
    return out


def envelope(frames):
    lo = [min(jl(META / f"{n}.json")["bbox_lo"][i] for n in frames) for i in range(3)]
    hi = [max(jl(META / f"{n}.json")["bbox_hi"][i] for n in frames) for i in range(3)]
    return [round(hi[i] - lo[i], 1) for i in range(3)]


def main():
    h2, h3 = jl(O2 / "hydraulics.json"), jl(O3 / "hydraulics.json")
    l2, l3 = jl(O2 / "loop_v2.json"), jl(O3 / "loop.json")
    c2, c3 = jl(O2 / "cost.json"), jl(O3 / "cost.json")
    i2, i3 = jl(O2 / "interference.json"), jl(O3 / "interference.json")
    f2, f3 = fea(jl(O2 / "summary_AlSi10Mg_1.25mm.json")), fea(jl(O3 / "summary_AlSi10Mg_1.25mm.json"))
    b2, b3 = c2["builds"]["v2_alu"], c3["builds"]["v3_alu"]
    org2, fr2 = ["gpu_block_v2", "monoblock_v2", "heart_v2"], ["frame2_lower", "frame2_upper"]
    org3, fr3 = ["gpu_block_v3", "monoblock_v3"], ["frame3_lower", "frame3_upper"]
    ch2, ch3 = checks("v2", org2, fr2), checks("v3", org3, fr3)
    clear3 = all(w[2] for w in v2check.check(verbose=False))
    n2 = c2["counts"]
    n3 = c3["counts"]
    sleeves2, sleeves3 = n2["organ"] + n2["rad"], n3["organ"] + n3["rad"]
    rows = []

    def row(label, a, b, better=None):
        rows.append(dict(metric=label, v2=a, v3=b))

    row("Printed parts", b2["parts"].__len__(), b3["n_printed"])
    row("Frame volume (cm3) / mass (kg)", f"{b2['frame_volume_cm3']} / {b2['frame_mass_kg']}", f"{b3['frame_volume_cm3']} / {b3['frame_mass_kg']}")
    row("All prints, mass (kg)", b2["printed_mass_kg"], b3["printed_mass_kg"])
    row("Prints, JLC3DP-PCBWay ($)", f"{b2['printed_jlc']:.0f}-{b2['printed_pcbway']:.0f}", f"{b3['printed_jlc']:.0f}-{b3['printed_pcbway']:.0f}")
    row("Hardware ($)", f"{b2['hardware_low']:.0f}-{b2['hardware_high']:.0f}", f"{b3['hardware_low']:.0f}-{b3['hardware_high']:.0f}")
    row("Prints + plumbing ($)", f"{b2['total_low']:.0f}-{b2['total_high']:.0f}", f"{b3['total_low']:.0f}-{b3['total_high']:.0f}")
    row("Sleeves / sleeve O-rings", f"{sleeves2} / {2 * sleeves2}", f"{sleeves3} / {2 * sleeves3}")
    row("Bores to ream", 2 * n2["organ"] + n2["rad"], 2 * n3["organ"] + n3["rad"])
    row("Finishing (h)", "-".join(str(v) for v in b2["labour"]["hours"]), "-".join(str(v) for v in b3["labour"]["hours"]))
    sp2 = jl(META / "monoblock_v2.json")["checks"].get("duct_spans_off_body")
    sp3 = jl(META / "monoblock_v3.json")["checks"]["duct_spans_off_body"]
    row("Internal duct on supports", "monoblock inlet, 26 mm" if sp2 is None or any(not w["webbed"] for w in sp2) else "none",
        "none" if all(w["webbed"] for w in sp3) else "monoblock inlet")
    row("Plumbing dp at 5 L/min (kPa)", h2["v2_total_kpa"], h3["v2_total_kpa"])
    for load in ("full", "gaming"):
        a, b = op(l2, "v2", load), op(l3, "v3", load)
        tag = "full load" if load == "full" else "gaming"
        row(f"Flow, {tag}, 1500 rpm (L/min)", a["flow_lpm"], b["flow_lpm"])
        row(f"4090 hot spot, {tag} (C)", f"{a['gpu_hotspot_c']} ({a['gpu_hotspot_band_c'][0]}-{a['gpu_hotspot_band_c'][1]})",
            f"{b['gpu_hotspot_c']} ({b['gpu_hotspot_band_c'][0]}-{b['gpu_hotspot_band_c'][1]})")
        row(f"CPU junction, {tag} (C)", f"{a['cpu_tj_c']} ({a['cpu_tj_band_c'][0]}-{a['cpu_tj_band_c'][1]})",
            f"{b['cpu_tj_c']} ({b['cpu_tj_band_c'][0]}-{b['cpu_tj_band_c'][1]})")
    for k, lab in (("LC1", "standing 1 g"), ("LC2", "1 g down + 1 g sideways"), ("LC3", "lifted by the crown")):
        a, b = f2[k], f3[k]
        row(f"Frame FEA, {lab}", f"{a['max_disp_mm']:.2f} mm, {a['vm_max_smoothed_MPa']:.0f} MPa, SF {a['safety_factor_yield']:.1f}",
            f"{b['max_disp_mm']:.2f} mm, {b['vm_max_smoothed_MPa']:.0f} MPa, SF {b['safety_factor_yield']:.1f}")
    row("Frame bounding box (mm)", " x ".join(f"{v:.0f}" for v in envelope(fr2)), " x ".join(f"{v:.0f}" for v in envelope(fr3)))
    row("Segments over JLC's 250 mm line", ", ".join(b2["parts_over_250mm"]) or "none", ", ".join(b3["parts_over_250mm"]) or "none")
    all_ok3 = (all(all(v for v in c["ok"].values()) for c in ch3.values()) and clear3 and i3["clear"]
               and min(c["safety_factor_yield"] for c in f3.values()) >= 4.0 and not b3["parts_not_fitting"])
    res = dict(rows=rows, checks=dict(v2=ch2, v3=ch3, v3_clearance=clear3, v2_interference=i2["clear"], v3_interference=i3["clear"],
                                      v3_all_pass=all_ok3, fea_criterion="safety factor on yield >= 4 in every load case"),
               cost_delta=c3["delta_v3_vs_v2"])
    (O3 / "compare.json").write_text(json.dumps(res, indent=1))
    print("| | V2 | V3 |\n|---|---|---|")
    for r in rows:
        print(f"| {r['metric']} | {r['v2']} | {r['v3']} |")
    print("\nV3 checks:", json.dumps({k: v["ok"] for k, v in ch3.items()}))
    print("V3 clearance", clear3, " interference clear", i3["clear"], " all pass:", all_ok3)
    return res


if __name__ == "__main__":
    main()
