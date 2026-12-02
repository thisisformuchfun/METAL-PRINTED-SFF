"""MARROW loop model: one pump, one loop - hydraulic operating point and steady
temperatures of every heat source, for a sweep of fan speeds and two cold-plate metals.

    /opt/venv/bin/python -m sim.loop.loop_model

Inputs that come from our own simulations (read from sim/out/<case>/summary.json):
    cold-plate pressure drop and thermal resistance (conjugate LBM/FV runs)
Inputs that are engineering assumptions (flagged [ASM]; every one is in ASSUME below):
    pump curve, radiator air-side performance, TIM and package resistances, loads
Output: sim/out/loop/loop.json (+ a table on stdout)
"""
from __future__ import annotations

import json
import math
import pathlib

import numpy as np

from design import params as P

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUTD = ROOT / "sim" / "out"

ASSUME = dict(
    coolant="30 % ethylene-glycol / water with aluminium-safe inhibitors",
    rho=1035.0, cp=3750.0,                         # kg/m3, J/kgK at ~40 C
    # DDC-class 12 V pump at full speed: shut-off head 5.2 m, free flow 15 L/min  [ASM]
    pump_p0_kpa=5.2 * 9.81 * 1.035, pump_qmax_lpm=15.0, pump_exp=1.6, pump_heat_w=14.0,
    # restrictions other than our cold plates, as k in dp = k Q^2 (kPa, L/min)       [ASM]
    k_radiator=1.1 / 3.785 ** 2,                   # ~1.1 kPa at 1 gpm, per slim 240
    k_fittings=0.16 / 3.785 ** 2,                  # per G1/4 fitting pair + tube run
    n_fittings=6, k_heart=0.6 / 3.785 ** 2,
    # radiator air side: slim 27 mm aluminium 240 with two 120 mm fans               [ASM]
    rad_wk_at_1500=17.0, rad_rpm_exp=0.72,         # W/K per radiator at 1500 rpm, scaling exponent
    rad_uncertainty=0.20,
    # interface / package resistances                                                  [ASM]
    gpu_tim_k_per_w=0.08e-4 / (23.4e-3 * 26.4e-3),  # 0.08 cm2K/W paste on the bare die
    gpu_hotspot_k=4.0,                             # die-surface mean -> reported hot-spot offset
    cpu_tim_k_per_w=0.020, cpu_package_k_per_w=0.30,   # IHS paste; junction->IHS of a stacked X3D die
    ambient_c=25.0,
)

LOADS = {
    # aux = M.2 SSD + chipset, which reach the loop through the monoblock's conduction tail
    "gaming": dict(label="4K gaming", gpu=380.0, cpu=75.0, vrm=12.0, aux=6.0),
    "full": dict(label="Synthetic full load", gpu=450.0, cpu=120.0, vrm=22.0, aux=13.0),
}


def read_case(name):
    p = OUTD / name / "summary.json"
    return json.loads(p.read_text()) if p.exists() else None


def block_curves():
    """Fit dp = k Q^n and R(Q) for each cold plate from whatever CHT runs exist."""
    out = {}
    for blk in ("gpu_block", "monoblock"):
        runs = []
        for d in sorted(OUTD.glob(f"{blk}_*")):
            s = read_case(d.name)
            if s:
                runs.append((d.name, s))
        out[blk] = runs
    return out


def fit_power(qs, ys, default_n):
    qs, ys = np.asarray(qs, float), np.asarray(ys, float)
    if len(qs) >= 2 and len(set(np.round(qs, 3))) >= 2:
        n, lk = np.polyfit(np.log(qs), np.log(ys), 1)
        return float(math.exp(lk)), float(n)
    return float(ys[0] / qs[0] ** default_n), float(default_n)


def pump_dp(q, speed=1.0):
    a = ASSUME
    qm = a["pump_qmax_lpm"] * speed
    return a["pump_p0_kpa"] * speed ** 2 * max(0.0, 1.0 - (q / qm) ** a["pump_exp"])


def operating_point(sys_dp, speed=1.0):
    lo, hi = 0.01, ASSUME["pump_qmax_lpm"] * speed
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if pump_dp(mid, speed) > sys_dp(mid):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def rad_wk(rpm):
    return ASSUME["rad_wk_at_1500"] * (rpm / 1500.0) ** ASSUME["rad_rpm_exp"]


def solve(material, blocks, load, rpm, pump_speed=1.0, rad_scale=1.0, plumbing=None, order="v1"):
    """plumbing: optional dp(Q) callable (kPa, L/min) for everything between the organs, replacing the
    lump-sum fittings allowance (sim/v2/hydraulics.py builds one for V1's tubes or V2's canals).
    order: "v1" pump -> 4090 -> monoblock -> radiator A -> radiator B -> pump;
           "v2" pump -> 4090 -> radiator B -> radiator A -> monoblock -> pump (the frame-manifold loop)."""
    a = ASSUME
    g, m = blocks["gpu_block"][material], blocks["monoblock"][material]

    def links(q):
        return plumbing(q) if plumbing is not None else a["n_fittings"] * a["k_fittings"] * q ** 2

    def sys_dp(q):
        return (g["k"] * q ** g["n"] + m["k"] * q ** m["n"] + 2 * a["k_radiator"] * q ** 2
                + links(q) + a["k_heart"] * q ** 2)

    q = operating_point(sys_dp, pump_speed)
    mdot = q / 60000.0 * a["rho"]
    C = mdot * a["cp"]
    p_tot = load["gpu"] + load["cpu"] + load["vrm"] + load.get("aux", 0.0) + a["pump_heat_w"] * pump_speed ** 3
    # two radiators in series, each an exchanger against ambient air with capacity UA_eff = W/K
    wk = rad_wk(rpm) * rad_scale
    eff = 1.0 - math.exp(-wk / C)                # water-side effectiveness of one radiator
    # steady state: T after pump (= GPU inlet) is T0; walk the loop
    # unknown T0; heat rejected must equal p_tot -> solve linear relation
    p_mono = load["cpu"] + load["vrm"] + load.get("aux", 0.0)

    def loop(T0):
        T = T0
        Tg_in = T
        T += load["gpu"] / C
        if order == "v2":
            Tr_in = T
            mids = []
            for _ in range(2):
                T -= eff * (T - a["ambient_c"])
                mids.append(T)
            Tm_in = T
            T += p_mono / C
            mids.append(T)
        else:
            Tm_in = T
            T += p_mono / C
            Tr_in = T
            mids = []
            for _ in range(2):
                T -= eff * (T - a["ambient_c"])
                mids.append(T)
        T += a["pump_heat_w"] * pump_speed ** 3 / C
        return T, Tg_in, Tm_in, Tr_in, mids
    lo, hi = a["ambient_c"], a["ambient_c"] + 120.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if loop(mid)[0] > mid:
            lo = mid
        else:
            hi = mid
    T0 = 0.5 * (lo + hi)
    _, Tg_in, Tm_in, Tr_in, mids = loop(T0)
    Rg = g["R_k"] * q ** g["R_n"]
    Rc = m["R_k"] * q ** m["R_n"]
    p_die = load["gpu"] * g["die_share"]
    gpu_die = Tg_in + Rg * p_die + a["gpu_tim_k_per_w"] * p_die
    gpu_hot = gpu_die + a["gpu_hotspot_k"]
    cpu_ihs = Tm_in + Rc * load["cpu"]
    cpu_tj = cpu_ihs + (a["cpu_tim_k_per_w"] + a["cpu_package_k_per_w"]) * load["cpu"]
    # coolant temperature in each tube, in loop order (pump -> 4090 -> monoblock -> radiator A -> radiator B -> pump)
    if order == "v2":   # the canals, named as in design/canals.py
        tubes = dict(P_heart_gpu=Tg_in, K_gpu_radB=Tr_in, R_radB_radA=mids[0], M_radA_mono=Tm_in, H_mono_heart=mids[2])
    else:
        tubes = dict(T1_heart_gpu=Tg_in, T2_gpu_mono=Tm_in, T3_mono_radA=Tr_in, T4_radA_radB=mids[0], T5_radB_heart=mids[1])
    T_max = max(Tr_in, Tm_in + p_mono / C)
    # where the degrees go, from the room to each chip
    budget = dict(
        gpu=[["Room", a["ambient_c"]], ["Radiators", Tg_in - a["ambient_c"]], ["Cold plate", Rg * p_die],
             ["Paste", a["gpu_tim_k_per_w"] * p_die], ["Hot-spot offset", a["gpu_hotspot_k"]]],
        cpu=[["Room", a["ambient_c"]], ["Radiators", Tm_in - a["ambient_c"]], ["Cold plate", Rc * load["cpu"]],
             ["Paste", a["cpu_tim_k_per_w"] * load["cpu"]], ["Inside the chip", a["cpu_package_k_per_w"] * load["cpu"]]])
    parts_dp = dict(gpu_block=g["k"] * q ** g["n"], monoblock=m["k"] * q ** m["n"], radiators=2 * a["k_radiator"] * q ** 2,
                    fittings=links(q), pump_top=a["k_heart"] * q ** 2)
    return dict(material=material, rpm=rpm, flow_lpm=round(q, 2), loop_dp_kpa=round(sys_dp(q), 1),
                dp_gpu_kpa=round(g["k"] * q ** g["n"], 2), dp_mono_kpa=round(m["k"] * q ** m["n"], 2),
                heat_w=round(p_tot, 0), coolant_gpu_in_c=round(Tg_in, 1), coolant_mono_in_c=round(Tm_in, 2),
                coolant_max_c=round(T_max, 1),
                coolant_rise_k=round(T_max - min(Tg_in, Tm_in), 1), delta_coolant_ambient_k=round(T_max - a["ambient_c"], 1),
                R_gpu_k_per_w=round(Rg, 4), R_cpu_k_per_w=round(Rc, 4),
                gpu_die_c=round(gpu_die, 1), gpu_hotspot_c=round(gpu_hot, 1),
                cpu_ihs_c=round(cpu_ihs, 1), cpu_tj_c=round(cpu_tj, 1),
                tubes_c={k: round(v, 2) for k, v in tubes.items()},
                budget={k: [[n_, round(v, 2)] for n_, v in rows] for k, rows in budget.items()},
                dp_parts_kpa={k: round(v, 2) for k, v in parts_dp.items()})


def gather_blocks():
    """Reduce CHT summaries to {block: {material: {k, n, R_k, R_n, ...}}}."""
    raw = block_curves()
    out = {}
    for blk, runs in raw.items():
        per = {}
        for name, s in runs:
            mat = "316L" if "316" in name else "AlSi10Mg"
            per.setdefault(mat, []).append(s)
        res = {}
        for mat, lst in per.items():
            qs = [s["flow_lpm"] for s in lst]
            dps = [s["dp_Pa"] / 1000.0 for s in lst]
            h1 = [s["heaters"]["1"] for s in lst]
            Rs = [h["R_K_per_W"] for h in h1]
            k, n = fit_power(qs, dps, 1.8)
            Rk, Rn = fit_power(qs, Rs, -0.25)
            share = h1[0]["power_W"] / lst[0]["energy_in_W"] if blk == "gpu_block" else 1.0
            res[mat] = dict(k=k, n=n, R_k=Rk, R_n=Rn, heater_w=h1[0]["power_W"], die_share=share,
                            runs=[dict(flow_lpm=q_, dp_kpa=d_, R=r_) for q_, d_, r_ in zip(qs, dps, Rs)])
        # hydraulics do not depend on the metal: a metal simulated at one flow rate borrows the exponents
        ref = res.get("AlSi10Mg")
        for mat, v in res.items():
            if ref and mat != "AlSi10Mg" and len(v["runs"]) < 2:
                v["k"], v["n"], v["R_n"] = ref["k"], ref["n"], ref["R_n"]
                v["R_k"] = v["runs"][0]["R"] / v["runs"][0]["flow_lpm"] ** ref["R_n"]
        out[blk] = res
    return out


def main():
    blocks = gather_blocks()
    missing = [b for b in ("gpu_block", "monoblock") if not blocks.get(b)]
    if missing:
        print("No CHT results yet for:", missing, "- run the cold-plate simulations first.")
        return None
    res = dict(assumptions=ASSUME, loads=LOADS, blocks=blocks, sweep=[])
    mats = [m for m in ("AlSi10Mg", "316L") if all(m in blocks[b] for b in blocks)]
    for mat in mats:
        for lk, load in LOADS.items():
            for rpm in (800, 1000, 1200, 1500, 1800, 2000):
                r = solve(mat, blocks, load, rpm)
                r["load"] = lk
                r_lo = solve(mat, blocks, load, rpm, rad_scale=1 - ASSUME["rad_uncertainty"])
                r_hi = solve(mat, blocks, load, rpm, rad_scale=1 + ASSUME["rad_uncertainty"])
                r["gpu_hotspot_band_c"] = [r_hi["gpu_hotspot_c"], r_lo["gpu_hotspot_c"]]
                r["cpu_tj_band_c"] = [r_hi["cpu_tj_c"], r_lo["cpu_tj_c"]]
                res["sweep"].append(r)
    # pump curve against the system curve (aluminium blocks), for the operating-point chart
    g, m = blocks["gpu_block"]["AlSi10Mg"], blocks["monoblock"]["AlSi10Mg"]
    a = ASSUME
    qs = [round(0.25 * i, 2) for i in range(1, 49)]
    res["curves"] = dict(
        q_lpm=qs, pump_kpa=[round(pump_dp(q), 2) for q in qs],
        system_kpa=[round(g["k"] * q ** g["n"] + m["k"] * q ** m["n"] + 2 * a["k_radiator"] * q ** 2
                          + a["n_fittings"] * a["k_fittings"] * q ** 2 + a["k_heart"] * q ** 2, 2) for q in qs])
    (OUTD / "loop").mkdir(parents=True, exist_ok=True)
    (OUTD / "loop" / "loop.json").write_text(json.dumps(res, indent=1))
    hdr = "material   load    rpm  L/min  dp_kPa  coolant_C  GPU_hot  CPU_Tj"
    print(hdr)
    for r in res["sweep"]:
        print(f"{r['material']:9s} {r['load']:7s} {r['rpm']:4d}  {r['flow_lpm']:5.2f}  {r['loop_dp_kpa']:6.1f}  "
              f"{r['coolant_max_c']:9.1f}  {r['gpu_hotspot_c']:7.1f}  {r['cpu_tj_c']:6.1f}")
    return res


if __name__ == "__main__":
    main()
