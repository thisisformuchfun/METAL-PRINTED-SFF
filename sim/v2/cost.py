"""V1 vs V2 bill of materials: printed parts (from exports/meta, same per-cm3 quote rates as V1) and the
hardware that changes between them. Hardware prices are retail estimates (late 2026), not quotes.

    /opt/venv/bin/python -m sim.v2.cost
Output: sim/out/v2/cost.json
"""
from __future__ import annotations

import json
import pathlib

from design import canals as C
from design import params as P

ROOT = pathlib.Path(__file__).resolve().parents[2]
META = ROOT / "exports" / "meta"
OUT = ROOT / "sim" / "out" / "v2"

V1_PARTS = ["gpu_block", "monoblock", "heart", "m2_sink", "frame_pelvis", "frame_lumbar", "frame_thoracic", "frame_dorsal",
            "frame_cervical"]
V2_ORGANS = ["gpu_block_v2", "monoblock_v2", "heart_v2", "m2_sink"]
V2_FRAME = ["frame2_" + s for s in P.V2["segments"]]

# what V2 cost as first published (PR #3: four frame segments, the bone skin on the organs), for the record
V2_FIRST = dict(printed=(937.0, 1326.0), hardware=(80.0, 157.0), total=(1017.0, 1483.0), frame_volume_cm3=509.6,
                frame_mass_kg=1.36, note="four frame segments, four vertebrae, the V1 bone skin on the organs")


def v2_counts():
    """Connections, read from the canal layout: a sleeve at every organ terminal, a G1/4 adapter with a
    short 12 mm spigot at every radiator terminal, an O-ring and two M5 screws at every vertebra."""
    _, T = C.runs()
    n_rad = sum(1 for k in T if k.startswith("rad"))
    n_organ = len(T) - n_rad
    n_joint = len(P.V2["joints"])
    return dict(organ=n_organ, rad=n_rad, joints=n_joint)


N = v2_counts()
# (item, qty, unit low, unit high) - USD, retail estimates [EST]
HARDWARE = {
    "v1": [
        ("G1/4 compression fitting, 10/13 mm, stainless or anodised", 10, 8.0, 15.0),
        ("10/13 mm soft tube, 1.5 m", 1, 8.0, 15.0),
    ],
    "v2": [
        (f"Sleeve, 12/8 mm acrylic, 22 mm, two O-ring grooves (turned): {N['organ']} at the organs, "
         f"{N['rad']} as radiator spigots", N["organ"] + N["rad"], 2.0, 4.5),
        ("O-ring 9 x 1.5 mm FKM (two per sleeve)", 2 * (N["organ"] + N["rad"]), 0.25, 0.45),
        ("G1/4 fitting for 12 mm OD hard tube (radiator ports)", N["rad"], 8.0, 14.0),
        ("Flange O-ring 14 x 2 mm FKM", N["joints"], 0.3, 0.6),
        ("M5 x 16 stainless socket screw (flanges)", 2 * N["joints"], 0.25, 0.5),
        ("Hand reamer, 12 mm H8 (one-off tool)", 1, 15.0, 30.0),
    ],
}
LABOUR = {
    "v1": dict(what="tap 10 G1/4 ports, spot-face the O-ring seats", hours=(1.0, 1.5)),
    "v2": dict(what=f"ream {2 * N['organ'] + N['rad']} sleeve bores ({N['organ'] + N['rad']} frame terminals, {N['organ']} organ "
                    f"hilums), lap {2 * N['joints']} flange faces, tap the drain, flush 1.5 m of internal canal and "
                    f"pressure-test the {len(P.V2['segments'])} segments", hours=(2.0, 3.5)),
}


def meta(name):
    return json.loads((META / f"{name}.json").read_text())


def printed(names, material=None):
    rows = []
    for n in names:
        m = meta(n)
        mat = material or m["material"]
        lo, hi = (P.PRINT["rate_316l_usd_cm3"] if mat == "316L" else P.PRINT["rate_alu_usd_cm3"])
        rho = P.PRINT["rho_316l"] if mat == "316L" else P.PRINT["rho_alu"]
        dims = sorted(m["bbox_mm"])
        env = sorted(P.PRINT["env_316l"] if mat == "316L" else P.PRINT["env_alu"])
        rows.append(dict(part=n, material=mat, volume_cm3=m["volume_cm3"], mass_g=round(m["volume_cm3"] * rho, 1),
                         jlc=round(m["volume_cm3"] * lo, 2), pcbway=round(m["volume_cm3"] * hi, 2), bbox_mm=m["bbox_mm"],
                         longest_mm=max(m["bbox_mm"]), over_250=max(m["bbox_mm"]) > P.PRINT["soft_limit"],
                         fits=all(a <= b for a, b in zip(dims, env)),
                         fits_upright=(m["bbox_mm"][2] <= (P.PRINT["env_316l"] if mat == "316L" else P.PRINT["env_alu"])[2])))
    return rows


def total(rows, key):
    return round(sum(r[key] for r in rows), 0)


def hw(kind):
    items = [dict(item=i, qty=q, low=round(q * a, 2), high=round(q * b, 2)) for i, q, a, b in HARDWARE[kind]]
    return items, round(sum(x["low"] for x in items), 0), round(sum(x["high"] for x in items), 0)


def main():
    v1 = printed(V1_PARTS)
    v2a = printed(V2_ORGANS) + printed(V2_FRAME, "AlSi10Mg")
    v2s = printed(V2_ORGANS) + printed(V2_FRAME, "316L")
    h1, h1lo, h1hi = hw("v1")
    h2, h2lo, h2hi = hw("v2")
    res = dict(note="Printed prices: volume x the automated-quote rates used for V1 (JLC3DP, PCBWay); hardware: retail estimates.",
               v2_first=V2_FIRST, counts=N,
               rates=dict(alu=P.PRINT["rate_alu_usd_cm3"], s316l=P.PRINT["rate_316l_usd_cm3"]),
               builds={})
    for key, label, rows, hwl, lo, hi, lab in (
            ("v1", "V1 - 316L skeleton, tubes and fittings", v1, h1, h1lo, h1hi, LABOUR["v1"]),
            ("v2_alu", "V2 - AlSi10Mg manifold frame (the default build)", v2a, h2, h2lo, h2hi, LABOUR["v2"]),
            ("v2_316l", "V2 - 316L manifold frame (option)", v2s, h2, h2lo, h2hi, LABOUR["v2"])):
        frame = [r for r in rows if r["part"].startswith("frame")]
        res["builds"][key] = dict(
            label=label, parts=rows, hardware=hwl, labour=lab,
            printed_jlc=total(rows, "jlc"), printed_pcbway=total(rows, "pcbway"),
            frame_jlc=total(frame, "jlc"), frame_pcbway=total(frame, "pcbway"),
            organs_jlc=total([r for r in rows if r not in frame], "jlc"),
            organs_pcbway=total([r for r in rows if r not in frame], "pcbway"),
            hardware_low=lo, hardware_high=hi,
            total_low=total(rows, "jlc") + lo, total_high=total(rows, "pcbway") + hi,
            printed_mass_kg=round(sum(r["mass_g"] for r in rows) / 1000.0, 2),
            frame_mass_kg=round(sum(r["mass_g"] for r in frame) / 1000.0, 2),
            frame_volume_cm3=round(sum(r["volume_cm3"] for r in frame), 1),
            parts_over_250mm=[r["part"] for r in rows if r["over_250"]],
            parts_not_upright=[r["part"] for r in rows if not r["fits_upright"]])
    b = res["builds"]
    res["delta_vs_v1"] = {k: dict(printed=[b[k]["printed_jlc"] - b["v1"]["printed_jlc"], b[k]["printed_pcbway"] - b["v1"]["printed_pcbway"]],
                                  total=[b[k]["total_low"] - b["v1"]["total_low"], b[k]["total_high"] - b["v1"]["total_high"]])
                          for k in ("v2_alu", "v2_316l")}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cost.json").write_text(json.dumps(res, indent=1))
    for k, v in b.items():
        print(f"{v['label']:42s} printed ${v['printed_jlc']:.0f}-{v['printed_pcbway']:.0f} (frame ${v['frame_jlc']:.0f}-{v['frame_pcbway']:.0f}, "
              f"{v['frame_mass_kg']} kg)  hardware ${v['hardware_low']:.0f}-{v['hardware_high']:.0f}  total ${v['total_low']:.0f}-{v['total_high']:.0f}  "
              f"printed mass {v['printed_mass_kg']} kg  >250mm {v['parts_over_250mm']}  not upright {v['parts_not_upright']}")
    print("delta vs V1:", res["delta_vs_v1"])
    return res


if __name__ == "__main__":
    main()
