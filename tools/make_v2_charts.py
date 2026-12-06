"""README / site charts for V2 (the frame as the manifold), from docs/data/v2.json:

    /opt/venv/bin/python -m sim.v2.site_data && /opt/venv/bin/python tools/make_v2_charts.py

    docs/readme/v2-vitals-{light,dark}.svg     headline numbers
    docs/readme/v2-price-{light,dark}.svg      V1 against V2 (aluminium frame) and V2 (steel frame)
    docs/readme/v2-pressure-{light,dark}.svg   where the pressure goes between the organs, V1 against V2
    docs/readme/v2-temps-{light,dark}.svg      chip and coolant temperatures, V1 against V2
Same drawing kit and themes as tools/make_readme_charts.py.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_readme_charts import THEMES, Svg, on, tw  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "docs" / "data" / "v2.json").read_text())
CO = D["cost"]["builds"]
HY = D["hydraulics"]
LP = D["loop"]["sweep"]
FE = D.get("fea", {})


def row(case, load="full", rpm=1500):
    return next(r for r in LP if r["case"] == case and r["load"] == load and r["rpm"] == rpm)


def money(v):
    return f"${v:,.0f}"


# ---------------------------------------------------------------------------------------------------------
def srange(v):
    """A signed price range, smaller magnitude first: "−$50 to −$127", '+$262 to +$399'."""
    lo, hi = sorted(v, key=abs)
    sg = lambda x: ("−" if x < 0 else "+") + money(abs(x))
    return f"{sg(lo)} to {sg(hi)}"


def chart_vitals(mode):
    t = THEMES[mode]
    v1, v2 = CO["v1"], CO["v2_alu"]
    r1, r2 = row("v1_repriced"), row("v2")
    tiles = [
        ("Tubes in the loop", "0", f"{HY['canal_length_mm'] / 1000:.2f} m of canal instead"),
        ("Frame", f"{v2['frame_mass_kg']:.2f} kg", f"aluminium; V1 steel: {v1['frame_mass_kg']:.2f} kg"),
        ("Coolant flow", f"{r2['flow_lpm']:.1f} L/min", f"V1: {r1['flow_lpm']:.1f} (same method)"),
        ("Price against V1", srange(D['cost']['delta_vs_v1']['v2_alu']['total']), "prints + hardware"),
    ]
    W, H = 860, 112
    s = Svg(W, H, t, "V2 headline numbers", "; ".join(f"{a}: {b} ({c})" for a, b, c in tiles) + ".")
    w = (W - 2) / len(tiles)
    for i, (label, value, sub) in enumerate(tiles):
        x = 1 + i * w
        if i:
            s.line(x, 18, x, H - 18, t["ring"])
        s.text(x + 20, 34, label, 12, t["ink2"])
        s.text(x + 20, 68, value, 20 if len(value) > 11 else 24, weight=600, tab=True)
        s.text(x + 20, 90, sub if tw(sub, 11) < w - 30 else sub[: int((w - 40) / 6.2)] + "…", 11, t["ink2"])
    s.save("v2-vitals", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_price(mode):
    """Three builds, one bar each: organs, frame and hardware stacked at the low quote; a whisker to the high."""
    t = THEMES[mode]
    builds = [("v1", "V1", "316L skeleton, tubes, fittings"), ("v2_alu", "V2 (default)", "AlSi10Mg manifold frame"),
              ("v2_316l", "V2 in steel", "316L manifold frame (option)")]
    W, H = 860, 314
    desc = "; ".join(f"{n}: prints {money(CO[k]['printed_jlc'])} to {money(CO[k]['printed_pcbway'])}, hardware "
                     f"{money(CO[k]['hardware_low'])} to {money(CO[k]['hardware_high'])}, total {money(CO[k]['total_low'])} to "
                     f"{money(CO[k]['total_high'])}" for k, n, _ in builds)
    s = Svg(W, H, t, "What V2 costs against V1", desc + ".")
    s.text(24, 32, "What the manifold frame costs", 15, weight=600)
    s.text(24, 51, "Bars: the lower (JLC3DP) print quotes plus the low hardware estimate. Whisker: up to the PCBWay quotes and the high estimate.",
           12, t["ink2"])
    cols = [("organs", "Organs (4 prints)", t["cat5"][0]), ("frame", "Frame", t["cat5"][1]), ("hw", "Fittings, tube, sleeves, O-rings", t["cat5"][2])]
    x = 24
    for _, lab, c in cols:
        x = s.key(x, 78, c, lab)
    x0, x1 = 212, W - 150
    vmax = 2200.0
    X = lambda v: x0 + v / vmax * (x1 - x0)
    top, rh = 104, 52
    bot = top + rh * len(builds)
    for tick in (0, 500, 1000, 1500, 2000):
        s.line(X(tick), top - 6, X(tick), bot - 10)
        s.text(X(tick), bot + 6, money(tick), 11, t["ink2"], "middle", tab=True)
    for i, (k, name, sub) in enumerate(builds):
        b, y = CO[k], top + i * rh
        s.text(24, y + 16, name, 13, weight=600)
        s.text(24, y + 32, sub, 11, t["ink2"])
        vals = [b["organs_jlc"], b["frame_jlc"], b["hardware_low"]]
        acc = 0.0
        for j, (v, (_, _, c)) in enumerate(zip(vals, cols)):
            xa, xb = X(acc), X(acc + v)
            s.rect(xa + (0 if j == 0 else 1.5), y + 6, xb - xa - (0 if j == 0 else 1.5), 22, c, rx=3)
            lab = f"{money(v)}"
            if xb - xa > tw(lab, 11) + 12:
                s.text(xa + 6, y + 21, lab, 11, on(c), weight=600, tab=True)
            acc += v
        s.line(X(b["total_low"]), y + 17, X(b["total_high"]), y + 17, t["ink2"], 1.5)
        s.line(X(b["total_high"]), y + 11, X(b["total_high"]), y + 23, t["ink2"], 1.5)
        s.text(X(b["total_high"]) + 10, y + 21, f"{money(b['total_low'])}–{b['total_high']:,.0f}", 12, weight=600, tab=True)
    s.line(X(0), top - 6, X(0), bot - 10, t["axis"])
    d = D["cost"]["delta_vs_v1"]
    a, b = sorted(d["v2_alu"]["total"]), sorted(d["v2_316l"]["total"])
    s.text(24, H - 22, f"V2 with the aluminium frame: {srange(a)} against V1. "
           f"Keeping steel for the frame: {srange(b)}.", 12, t["ink2"])
    s.save("v2-price", mode)


# ---------------------------------------------------------------------------------------------------------
def groups(rows, v2):
    if v2:
        cats = [("canal", "Canals in the frame"), ("sleeve", "Sleeves"), ("adapter", "Radiator adapters"), ("duct", "Ducts inside the organs")]
    else:
        cats = [("tube", "Tubes"), ("fittings", "Fittings")]
    out = []
    for key, lab in cats:
        out.append((lab, sum(r["dp"] for r in rows if key in r["name"])))
    return out


def chart_pressure(mode):
    t = THEMES[mode]
    q = HY["q_ref"]
    g1, g2 = groups(HY["v1"], False), groups(HY["v2"], True)
    W, H = 860, 250
    s = Svg(W, H, t, "Pressure drop between the organs, V1 against V2",
            f"At {q:g} L/min. V1: " + ", ".join(f"{a} {b:.1f} kPa" for a, b in g1) + f". V2: " + ", ".join(f"{a} {b:.1f} kPa" for a, b in g2) + ".")
    s.text(24, 32, "What it costs the pump", 15, weight=600)
    s.text(24, 51, f"Pressure lost between the organs at {q:g} L/min, both versions worked out the same way from their geometry.", 12, t["ink2"])
    x0, x1 = 128, W - 120
    vmax = 30.0
    X = lambda v: x0 + v / vmax * (x1 - x0)
    pal = {"Tubes": t["cat5"][0], "Fittings": t["cat5"][1], "Canals in the frame": t["cat5"][0], "Sleeves": t["cat5"][2],
           "Radiator adapters": t["cat5"][1], "Ducts inside the organs": t["cat5"][3]}
    for i, (name, g) in enumerate((("V1", g1), ("V2", g2))):
        y = 78 + i * 58
        s.text(24, y + 20, name, 13, weight=600)
        acc = 0.0
        for j, (lab, v) in enumerate(g):
            c = pal[lab]
            xa, xb = X(acc), X(acc + v)
            s.rect(xa + (0 if j == 0 else 1.5), y + 4, xb - xa - (0 if j == 0 else 1.5), 26, c, rx=3)
            txt = f"{v:.1f}"
            if xb - xa > tw(txt, 11) + 10:
                s.text(xa + 6, y + 21, txt, 11, on(c), weight=600, tab=True)
            acc += v
        s.text(X(acc) + 10, y + 22, f"{acc:.1f} kPa", 13, weight=600, tab=True)
    for tick in (0, 10, 20, 30):
        s.text(X(tick), 206, tick, 11, t["ink2"], "middle", tab=True)
    x = 24
    for lab, key in (("Tubes", "Tubes (V1) / canals (V2)"), ("Fittings", "Fittings (V1) / radiator adapters (V2)"), ("Sleeves", "Sleeves"),
                     ("Ducts inside the organs", "Ducts inside the organs")):
        x = s.key(x, 234, pal[lab], key)
    s.save("v2-pressure", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_temps(mode):
    """Dumbbells: each temperature in V1 (tubes costed the same way) and V2, full load and gaming, 1500 rpm."""
    t = THEMES[mode]
    items = []
    for load, ln in (("full", "full load"), ("gaming", "gaming")):
        a, b = row("v1_repriced", load), row("v2", load)
        items += [(f"4090 hot spot, {ln}", a["gpu_hotspot_c"], b["gpu_hotspot_c"]), (f"CPU junction, {ln}", a["cpu_tj_c"], b["cpu_tj_c"]),
                  (f"Warmest coolant, {ln}", a["coolant_max_c"], b["coolant_max_c"])]
    W, H = 860, 96 + 30 * len(items) + 30
    s = Svg(W, H, t, "Temperatures, V1 against V2",
            "; ".join(f"{n}: V1 {a:.1f} °C, V2 {b:.1f} °C" for n, a, b in items) + ". Fans at 1500 rpm.")
    s.text(24, 32, "Same temperatures, give or take a degree", 15, weight=600)
    s.text(24, 51, f"Fans at 1500 rpm. Less flow in V2 ({row('v2')['flow_lpm']:.1f} against {row('v1_repriced')['flow_lpm']:.1f} L/min), but the CPU now gets the coolant straight from the radiators.",
           12, t["ink2"])
    c1, c2 = t["c2"][0], t["c2"][1]
    x = s.key(24, 76, c1, "V1", "swatch")
    s.key(x, 76, c2, "V2", "swatch")
    x0, x1 = 232, W - 110
    lo, hi = 40.0, 100.0
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    top = 98
    bot = top + 30 * len(items)
    for tick in range(40, 101, 10):
        s.line(X(tick), top - 8, X(tick), bot - 6)
        s.text(X(tick), bot + 12, f"{tick} °C", 11, t["ink2"], "middle", tab=True)
    for i, (name, a, b) in enumerate(items):
        y = top + i * 30 + 8
        s.text(24, y + 4, name, 12)
        s.line(X(min(a, b)), y, X(max(a, b)), y, t["axis"], 3)
        s.dot(X(a), y, c1, 5)
        s.dot(X(b), y, c2, 5)
        d = b - a
        s.text(X(max(a, b)) + 12, y + 4, f"{'+' if d >= 0 else '−'}{abs(d):.1f} K", 11, t["ink2"], tab=True)
    s.save("v2-temps", mode)


def main():
    for mode in THEMES:
        for fn in (chart_vitals, chart_price, chart_pressure, chart_temps):
            fn(mode)
    print("V2 charts:", sorted(p.name for p in (ROOT / "docs" / "readme").glob("v2-*.svg")))


if __name__ == "__main__":
    main()
