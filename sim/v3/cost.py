"""V2 against V3 bill of materials: printed parts (exports/meta, same per-cm3 quote rates as V1 and V2) and the
hardware and finishing that change. Hardware prices are retail estimates (late 2026), not quotes.

    /opt/venv/bin/python -m sim.v3.cost        (after the V3 parts are exported and sim.v2.cost has run)
Output: sim/out/v3/cost.json
"""
from __future__ import annotations

import json
import pathlib

from design import canals as C
from design import params as P
from sim.v2 import cost as C2

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "sim" / "out" / "v3"
V = P.V3
assert P.GEN == "v3", "run as python -m sim.v3.cost"

V3_ORGANS = [P.NAMES["gpu_block"], P.NAMES["monoblock"], "m2_sink"]
V3_FRAME = [P.NAMES["frame"] + s for s in V["segments"]]


def counts():
    """Connections, read from the V3 canal layout: a sleeve at every organ terminal that is not fused, a G1/4
    adapter with a short 14 mm spigot at every radiator terminal, an O-ring and two M5 screws at every vertebra."""
    _, T = C.runs()
    n_rad = sum(1 for k in T if k.startswith("rad"))
    n_fused = sum(1 for t in T.values() if t["fused"])
    n_organ = len(T) - n_rad - n_fused
    return dict(organ=n_organ, rad=n_rad, fused=n_fused, joints=len(V["joints"]))


N = counts()
OD, ID = int(V["sleeve_od"]), int(V["sleeve_id"])
HARDWARE = [
    (f"Sleeve, {OD}/{ID} mm acrylic, 22 mm, two O-ring grooves (turned): {N['organ']} at the organs, {N['rad']} as radiator spigots",
     N["organ"] + N["rad"], 2.0, 4.5),
    (f"O-ring {V['oring_sleeve'][0]:.0f} x {V['oring_sleeve'][1]} mm FKM (two per sleeve)", 2 * (N["organ"] + N["rad"]), 0.25, 0.45),
    (f"G1/4 fitting for {OD} mm OD hard tube (radiator ports)", N["rad"], 8.0, 14.0),
    ("Flange O-ring 14 x 2 mm FKM", N["joints"], 0.3, 0.6),
    ("M5 x 16 stainless socket screw (flanges)", 2 * N["joints"], 0.25, 0.5),
    (f"Hand reamer, {OD} mm H8 (one-off tool)", 1, 15.0, 30.0),
]
# finishing time: V2's published 2-3.5 h, less what V3 removes, plus what it adds (minutes, low-high) [EST]
BORES_V2 = 16
FINISH_DELTA = [
    (f"{BORES_V2 - (2 * N['organ'] + N['rad'])} fewer bores to ream (5-8 min each)", -(BORES_V2 - (2 * N["organ"] + N["rad"])) * 5,
     -(BORES_V2 - (2 * N["organ"] + N["rad"])) * 8),
    ("no supports to cut out of the monoblock inlet duct", -10, -20),
    ("finish the fused pump face: stone the O-ring land flat, clear the volute and atrium through it", 10, 20),
]


def main():
    v2 = json.loads((ROOT / "sim" / "out" / "v2" / "cost.json").read_text())
    rows = C2.printed(V3_ORGANS) + C2.printed(V3_FRAME, "AlSi10Mg")
    rows_s = C2.printed(V3_ORGANS) + C2.printed(V3_FRAME, "316L")
    items = [dict(item=i, qty=q, low=round(q * a, 2), high=round(q * b, 2)) for i, q, a, b in HARDWARE]
    hlo, hhi = round(sum(x["low"] for x in items), 0), round(sum(x["high"] for x in items), 0)
    h2 = v2["builds"]["v2_alu"]["labour"]["hours"]
    lab_lo = round(h2[0] + sum(d[1] for d in FINISH_DELTA) / 60.0, 1)     # fewest minutes removed with fewest added
    lab_hi = round(h2[1] + sum(d[2] for d in FINISH_DELTA) / 60.0, 1)
    labour = dict(what=f"ream {2 * N['organ'] + N['rad']} sleeve bores ({N['organ'] + N['rad']} frame terminals, {N['organ']} organ "
                       f"hilums), lap {2 * N['joints']} flange faces, finish the fused pump face, tap the drain and fill, flush "
                       f"the canals and pressure-test the {len(V['segments'])} segments",
                  hours=(min(lab_lo, lab_hi), max(lab_lo, lab_hi)), vs_v2=FINISH_DELTA)
    builds = {}
    for key, label, rs in (("v3_alu", "V3 - AlSi10Mg frame with the pump top printed in", rows),
                           ("v3_316l", "V3 - 316L frame (option; the pump top would then be steel too)", rows_s)):
        frame = [r for r in rs if r["part"].startswith("frame")]
        organs = [r for r in rs if r not in frame]
        builds[key] = dict(
            label=label, parts=rs, hardware=items, labour=labour,
            printed_jlc=C2.total(rs, "jlc"), printed_pcbway=C2.total(rs, "pcbway"),
            frame_jlc=C2.total(frame, "jlc"), frame_pcbway=C2.total(frame, "pcbway"),
            organs_jlc=C2.total(organs, "jlc"), organs_pcbway=C2.total(organs, "pcbway"),
            hardware_low=hlo, hardware_high=hhi,
            total_low=C2.total(rs, "jlc") + hlo, total_high=C2.total(rs, "pcbway") + hhi,
            printed_mass_kg=round(sum(r["mass_g"] for r in rs) / 1000.0, 2),
            frame_mass_kg=round(sum(r["mass_g"] for r in frame) / 1000.0, 2),
            frame_volume_cm3=round(sum(r["volume_cm3"] for r in frame), 1),
            n_printed=len(rs),
            parts_over_250mm=[r["part"] for r in rs if r["over_250"]],
            parts_not_upright=[r["part"] for r in rs if not r["fits_upright"]],
            parts_not_fitting=[r["part"] for r in rs if not r["fits"]])
    b2 = v2["builds"]["v2_alu"]
    b3 = builds["v3_alu"]
    res = dict(note="Printed prices: volume x the automated-quote rates used for V1 and V2 (JLC3DP, PCBWay); hardware: retail "
                    "estimates; finishing: V2's estimate adjusted task by task. Nothing has been quoted or built.",
               counts=N, builds=builds, v2_alu=b2,
               delta_v3_vs_v2=dict(printed=[b3["printed_jlc"] - b2["printed_jlc"], b3["printed_pcbway"] - b2["printed_pcbway"]],
                                   hardware=[b3["hardware_low"] - b2["hardware_low"], b3["hardware_high"] - b2["hardware_high"]],
                                   total=[b3["total_low"] - b2["total_low"], b3["total_high"] - b2["total_high"]],
                                   frame_volume_cm3=round(b3["frame_volume_cm3"] - b2["frame_volume_cm3"], 1)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cost.json").write_text(json.dumps(res, indent=1))
    for k, v in builds.items():
        print(f"{v['label']:58s} printed ${v['printed_jlc']:.0f}-{v['printed_pcbway']:.0f} (frame ${v['frame_jlc']:.0f}-{v['frame_pcbway']:.0f}, "
              f"{v['frame_volume_cm3']} cm3, {v['frame_mass_kg']} kg)  hardware ${v['hardware_low']:.0f}-{v['hardware_high']:.0f}  "
              f"total ${v['total_low']:.0f}-{v['total_high']:.0f}  >250mm {v['parts_over_250mm']}  not upright {v['parts_not_upright']}")
    print(f"V2 (AlSi10Mg) for reference: printed ${b2['printed_jlc']:.0f}-{b2['printed_pcbway']:.0f}, total ${b2['total_low']:.0f}-{b2['total_high']:.0f}")
    print("V3 - V2:", res["delta_v3_vs_v2"], " finishing", labour["hours"], "h")
    return res


if __name__ == "__main__":
    main()
