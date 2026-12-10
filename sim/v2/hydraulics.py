"""MARROW V2 hydraulics - pressure drop of everything between the organs, read from the CAD curves.

    /opt/venv/bin/python -m sim.v2.hydraulics [--v3]

In V1 the organs were joined by five soft tubes and ten G1/4 fittings. In V2 the coolant runs inside
the frame: five canals (design/canals.py), six sleeves, four radiator adapters, the vertebra flanges,
and in each organ a duct from its old port to its hilum. This module measures every one of those from
the same polylines the CAD cuts, and gives the loop model a dp(Q) for the V2 plumbing.

For a like-for-like comparison it also prices V1's tubes and fittings with the SAME physics (the V1
loop model used a lump-sum allowance; both numbers are reported).

Physics: Darcy-Weisbach with Colebrook friction on the hydraulic diameter of the real section (round, or
the self-supporting teardrop); Idelchik's smooth-bend loss on top of the friction for every bend found
in a polyline; K values for steps, sleeves, adapters and flanges (every K is flagged [ASM]).
Output: sim/out/v2/hydraulics.json (with --v3 or MARROW_GEN=v3: the V3 manifold, sim/out/v3/hydraulics.json)
"""
from __future__ import annotations

import json
import math
import pathlib

import numpy as np

from design import canals as C
from design import hilum as HL
from design import params as P

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "sim" / "out" / P.GEN
V = P.WET

FLUID = dict(rho=1035.0, mu=1.45e-3)             # 30 % EG at ~40 C [ASM]
ASSUME = dict(
    rough_am_um=V["roughness_um"],               # as-printed AlSi10Mg bore, unmachined [ASM]
    rough_tube_um=1.5,                           # PETG / acrylic tube [ASM]
    sleeve_id=V["sleeve_id"],                    # V2 12/8, V3 14/10 acrylic tube cut to 22 mm, an O-ring groove at each end
    k_sleeve=0.35,                               # bore step in + bore step out, on the sleeve velocity [ASM]
    adapter_id=7.5, k_adapter=0.45,              # G1/4 -> Ø12 spigot on each radiator port [ASM]
    k_flange=0.10,                               # O-ring counterbore step where a canal crosses a joint [ASM]
    k_knot=1.10,                                 # vertical port bore turning into a horizontal duct (sharp, r/D ~0.5) [ASM]
    fitting_id=7.5, k_fitting=0.45,              # V1: one G1/4 compression fitting (tube <-> port) [ASM]
    k_bend_cap=1.2,
)


def section(r, teardrop, flat=V["canal_flat"]):
    """Area (mm2) and wetted perimeter (mm) of a bore: a circle, or the circle with a 45-degree roof cut flat."""
    if not teardrop:
        return math.pi * r * r, 2 * math.pi * r
    n = 4001
    th = np.linspace(-math.pi, math.pi, n)
    # boundary in polar form: the circle, then the roof lines w + v = r sqrt2 (tangent at 45 deg), cut at v = flat r
    pts = []
    for t in th:
        v, w = r * math.sin(t), abs(r * math.cos(t))
        if v > r / math.sqrt(2):                  # above the tangent points: on the roof
            # ray from the centre at angle t meets w + v = r sqrt2, or the flat v = flat r
            s, c = math.sin(t), abs(math.cos(t))
            rho = min(r * math.sqrt(2) / (s + c), flat * r / s)
            v, w = rho * s, rho * c
        pts.append((w * (1 if math.cos(t) >= 0 else -1), v))
    p = np.array(pts)
    x, y = p[:, 0], p[:, 1]
    area = 0.5 * abs(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))
    per = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
    return float(area), per


def colebrook(re, rel):
    if re < 2300:
        return 64.0 / max(re, 1e-9)
    f = 0.02
    for _ in range(40):
        f = (-2.0 * math.log10(rel / 3.7 + 2.51 / (re * math.sqrt(f)))) ** -2
    if re < 4000:                                 # transition: blend linearly
        fl = 64.0 / 2300.0
        return fl + (f - fl) * (re - 2300.0) / 1700.0
    return f


def k_bend(angle_deg, r_over_d):
    """Idelchik: local loss of a smooth bend (friction along the arc is counted separately)."""
    a = angle_deg
    if a <= 70:
        A = 0.9 * math.sin(math.radians(a))
    elif a >= 100:
        A = 0.7 + 0.35 * a / 90.0
    else:
        A0, A1 = 0.9 * math.sin(math.radians(70)), 0.7 + 0.35 * 100 / 90.0
        A = A0 + (1.0 - A0) * (a - 70) / 20.0 if a <= 90 else 1.0 + (A1 - 1.0) * (a - 90) / 10.0
    rd = max(r_over_d, 0.3)
    B = 0.21 / rd ** 0.5 if rd >= 1.0 else 0.21 / rd ** 2.5
    return min(A * B, ASSUME["k_bend_cap"])


def roofed_fraction(pl):
    """Share of a polyline's length that prints with the teardrop roof (segments > 45 deg from vertical)."""
    d = np.diff(pl, axis=0)
    L = np.linalg.norm(d, axis=1)
    steep = np.abs(d[:, 2]) / np.maximum(L, 1e-9) > 0.7071
    return float(L[~steep].sum() / max(L.sum(), 1e-9))


class Element:
    """One piece of plumbing: friction over a length of one section + a sum of K (on that section's velocity)."""

    def __init__(self, name, length_mm, area_mm2, per_mm, rough_um, k_sum=0.0, note=""):
        self.name, self.L, self.A, self.Pw, self.eps, self.K, self.note = name, length_mm, area_mm2, per_mm, rough_um, k_sum, note
        self.Dh = 4 * area_mm2 / per_mm

    def dp_kpa(self, q_lpm):
        v = q_lpm / 60000.0 / (self.A * 1e-6)
        dyn = 0.5 * FLUID["rho"] * v * v
        re = FLUID["rho"] * v * self.Dh * 1e-3 / FLUID["mu"]
        f = colebrook(re, self.eps / (self.Dh * 1e3)) if self.L > 0 else 0.0
        return (f * self.L / self.Dh + self.K) * dyn / 1000.0

    def row(self, q):
        v = q / 60000.0 / (self.A * 1e-6)
        return dict(name=self.name, length_mm=round(self.L, 1), dh_mm=round(self.Dh, 2), k=round(self.K, 2),
                    v_ms=round(v, 2), re=round(FLUID["rho"] * v * self.Dh * 1e-3 / FLUID["mu"]), dp_kpa=round(self.dp_kpa(q), 3),
                    note=self.note)


def bends_k(pl, d_mm):
    st = C.run_stats(pl)
    return sum(k_bend(a, r / d_mm) for a, r in st["bends"]), st


def joint_crossings(pl):
    from design import frame2 as F2
    own = [F2.owner(p) for p in pl]
    return sum(1 for a, b in zip(own[:-1], own[1:]) if a != b)


def v2_elements():
    """Every piece of V2 plumbing, grouped by the run it belongs to."""
    R, T = C.runs()
    rc = V["canal_r"]
    a_round, p_round = section(rc, False)
    a_tear, p_tear = section(rc, True)
    eps = ASSUME["rough_am_um"]
    sid = ASSUME["sleeve_id"]
    a_sl, p_sl = section(sid / 2, False)
    a_ad, p_ad = section(ASSUME["adapter_id"] / 2, False)
    a_du, p_du = section(V["duct_r"], True)
    els = {}
    for k, r in R.items():
        pl = r["pl"]
        fr = roofed_fraction(pl)
        L = float(np.linalg.norm(np.diff(pl, axis=0), axis=1).sum())
        kb, st = bends_k(pl, 2 * rc)
        nj = joint_crossings(pl)
        A = fr * a_tear + (1 - fr) * a_round
        Pw = fr * p_tear + (1 - fr) * p_round
        row = [Element(f"{k} canal", L, A, Pw, eps, kb + nj * ASSUME["k_flange"],
                       f"{len(st['bends'])} bends, {nj} flange(s), {100 * fr:.0f} % teardrop")]
        for end in (r["start"], r["end"]):
            if T[end]["fused"]:
                continue                          # V3: the canal runs straight into the fused heart (its losses are k_heart)
            if end.startswith("rad"):
                row.append(Element(f"{k} adapter ({end})", 18.0, a_ad, p_ad, 5.0, ASSUME["k_adapter"], f"G1/4 -> Ø{V['sleeve_od']:.0f} spigot"))
            else:
                row.append(Element(f"{k} sleeve ({end})", V["sleeve_len"], a_sl, p_sl, ASSUME["rough_tube_um"], ASSUME["k_sleeve"],
                                   f"{V['sleeve_od']:.0f}/{V['sleeve_id']:.0f} acrylic, O-ring each end"))
        els[k] = row
    # organ ducts (V1's port bosses are inside the CHT results; these are what V2 adds on top)
    from design import gpu_block as GB
    from design import monoblock as MB
    from design import heart as HT
    org = []
    for name, mod, hz in (("4090 block", GB, V["gpu_hilum"]["z"]), ("monoblock", MB, V["mono_hilum"]["z"])):
        ports = getattr(mod, "V2_PORTS", None) or mod.v2_ports()
        for pk, pt in ports.items():
            pl = HL.duct_path(pt["knot"], mod.Z_DUCT, pt["hilum"], hz)
            L = float(np.linalg.norm(np.diff(pl, axis=0), axis=1).sum()) + V["bore_depth"]
            kb, st = bends_k(pl, 2 * V["duct_r"])
            org.append(Element(f"{name} duct ({pk})", L, a_du, p_du, eps, kb + ASSUME["k_knot"], f"{len(st['bends'])} bends + knot turn"))
    if not V["heart_fused"]:                      # V3: the discharge is the start of canal P, counted there
        pl = np.array(HT.sdf.polyline(HT.DISCHARGE_V2, step=1.0, radius=8.0))
        L = float(np.linalg.norm(np.diff(pl, axis=0), axis=1).sum())
        kb, st = bends_k(pl, 2 * V["duct_r"])
        org.append(Element("heart discharge duct", L, a_du, p_du, eps, kb + 0.5, f"{len(st['bends'])} bends + turn into the back face"))
    els["organs"] = org
    return els


def v1_elements():
    """V1's five tubes and ten fittings, priced with the same physics (centre-lines from the theatre data)."""
    d = json.loads((ROOT / "docs" / "data" / "theatre.json").read_text())
    a_t, p_t = section(P.LOOP["tube_id"] / 2 if hasattr(P, "LOOP") else 5.0, False)
    a_f, p_f = section(ASSUME["fitting_id"] / 2, False)
    out = {}
    for k, pts in d["tubes"].items():
        pts = np.array(pts["pts"] if isinstance(pts, dict) else pts, float)
        L = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        kb, st = bends_k(pts, 10.0)
        out[k] = [Element(f"{k} tube", L, a_t, p_t, ASSUME["rough_tube_um"], kb, f"{len(st['bends'])} bends, 10 mm ID"),
                  Element(f"{k} fittings x2", 2 * 16.0, a_f, p_f, 5.0, 2 * ASSUME["k_fitting"], "G1/4 compression, 7.5 mm bore")]
    return out


def dp_total(els, q):
    return sum(e.dp_kpa(q) for grp in els.values() for e in grp)


def fit_k(els, qs=(1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0)):
    """dp = k Q^n through the sampled points, for the loop model."""
    y = [dp_total(els, q) for q in qs]
    n, lk = np.polyfit(np.log(qs), np.log(y), 1)
    return dict(k=float(math.exp(lk)), n=float(n))


def plumbing(layout="v2"):
    """A dp(Q) callable (kPa, L/min) for the loop model."""
    els = v2_elements() if layout == "v2" else v1_elements()
    return lambda q: dp_total(els, q)


def main(q_ref=5.0):
    v2 = v2_elements()
    v1 = v1_elements()
    a_round, p_round = section(V["canal_r"], False)
    a_tear, p_tear = section(V["canal_r"], True)
    res = dict(gen=P.GEN, assumptions=ASSUME, fluid=FLUID, q_ref_lpm=q_ref,
               canal_section=dict(round_area_mm2=round(a_round, 1), teardrop_area_mm2=round(a_tear, 1),
                                  teardrop_dh_mm=round(4 * a_tear / p_tear, 2)),
               v2={k: [e.row(q_ref) for e in grp] for k, grp in v2.items()},
               v1={k: [e.row(q_ref) for e in grp] for k, grp in v1.items()},
               v2_total_kpa=round(dp_total(v2, q_ref), 2), v1_total_kpa=round(dp_total(v1, q_ref), 2),
               v2_fit=fit_k(v2), v1_fit=fit_k(v1),
               canal_length_mm=round(sum(e.L for k, g in v2.items() if k != "organs" for e in g if "canal" in e.name), 0),
               v1_tube_length_mm=round(sum(e.L for g in v1.values() for e in g if "tube" in e.name), 0))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "hydraulics.json").write_text(json.dumps(res, indent=1))
    print(f"canal section: round {a_round:.1f} mm2, teardrop {a_tear:.1f} mm2 (Dh {4 * a_tear / p_tear:.2f} mm)")
    print(f"at {q_ref} L/min:")
    for tag, els in ((P.GEN.upper(), v2), ("V1", v1)):
        for k, grp in els.items():
            for e in grp:
                r = e.row(q_ref)
                print(f"  {tag} {r['name']:34s} L {r['length_mm']:6.0f}  Dh {r['dh_mm']:5.2f}  K {r['k']:5.2f}  v {r['v_ms']:4.2f}  "
                      f"Re {r['re']:6d}  dp {r['dp_kpa']:6.2f} kPa  {r['note']}")
        print(f"  {tag} total {dp_total(els, q_ref):.2f} kPa")
    print("fits:", res["v2_fit"], res["v1_fit"])
    return res


if __name__ == "__main__":
    main()
