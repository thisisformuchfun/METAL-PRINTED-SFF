"""Static charts for the README, drawn from the simulation data as SVG, one light and one dark file each:

    /opt/venv/bin/python tools/make_readme_charts.py        -> docs/readme/<name>-light.svg, <name>-dark.svg

GitHub shows a README's images without scripts or web fonts, so these are plain SVG in the system sans, and
the README swaps the two files with <picture>. The palettes were checked with the data-viz validator
(colour-blind separation, contrast and lightness bands) against GitHub's light and dark page colours.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "readme"
D = json.loads((ROOT / "docs" / "data" / "site.json").read_text())
LOOP = D["sims"]["loop"]
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = dict(
    light=dict(surface="#ffffff", ring="#d1d9e0", ink="#1f2328", ink2="#59636e", grid="#e7e7e7", axis="#c2c2c2",
               c3=["#ec4647", "#257de0", "#00b894"], c2=["#257de0", "#f47230"],
               cat5=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"],
               ramp=["#eb8f9f", "#dc5772", "#bb2847", "#7f1027"], neutral="#d0d7de",
               good="#257de0", good_track="#cce3fd", warn="#f2a600", warn_track="#fdebc0", crit="#dc3c3d", crit_track="#f9d5d5"),
    dark=dict(surface="#0d1117", ring="#30363d", ink="#f0f6fc", ink2="#9198a1", grid="#21262d", axis="#3d444d",
              c3=["#eb6263", "#338ced", "#00a888"], c2=["#338ced", "#e76624"],
              cat5=["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"],
              ramp=["#a02845", "#cc4666", "#e97a92", "#f8bcc7"], neutral="#3d444d",
              good="#338ced", good_track="#0e3d7e", warn="#fbb315", warn_track="#4d3a08", crit="#eb6263", crit_track="#5a1c1d"),
)


def lum(hexc):
    r, g, b = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def on(fill):
    """Ink for a label printed inside a fill: white or near-black, by the fill's luminance."""
    return "#0b0b0b" if lum(fill) > 0.36 else "#ffffff"


def tw(s, size, bold=False):
    """Rough text width in px for the system sans (no font metrics are available where this is drawn)."""
    w = 0.0
    for ch in str(s):
        w += 0.28 if ch in " .,:;'|il" else 0.72 if ch in "MW@%" else 0.62 if ch.isupper() or ch in "+−–=" else 0.56
    return w * size * (1.06 if bold else 1.0)


class Svg:
    def __init__(self, w, h, t, title, desc):
        self.w, self.h, self.t = w, h, t
        self.o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" font-family="{FONT}">',
                  f"<title>{title}</title>", f"<desc>{desc}</desc>",
                  f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{t["surface"]}" stroke="{t["ring"]}"/>']

    def text(self, x, y, s, size=12, fill=None, anchor="start", weight=400, tab=False):
        extra = ' font-variant-numeric="tabular-nums"' if tab else ""
        s = str(s).replace("&", "&amp;").replace("<", "&lt;")
        self.o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill or self.t["ink"]}" text-anchor="{anchor}" font-weight="{weight}"{extra}>{s}</text>')

    def line(self, x1, y1, x2, y2, stroke=None, w=1):
        self.o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke or self.t["grid"]}" stroke-width="{w}"/>')

    def rect(self, x, y, w, h, fill, rx=0):
        if w > 0 and h > 0:
            self.o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" rx="{rx}"/>')

    def hbar(self, x, y, w, h, fill, r=4):
        """Horizontal bar: square at the baseline (left), rounded at the data end."""
        if w <= 0:
            return
        r = min(r, w, h / 2)
        self.o.append(f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z" fill="{fill}"/>')

    def poly(self, pts, stroke, w=2):
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.o.append(f'<polyline points="{d}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')

    def dot(self, x, y, fill, r=4.5):
        self.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{self.t["surface"]}" stroke-width="2"/>')

    def key(self, x, y, fill, label, kind="swatch"):
        """Legend entry; returns the x after it."""
        if kind == "line":
            self.o.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 16}" y2="{y - 4}" stroke="{fill}" stroke-width="2" stroke-linecap="round"/>')
            x += 22
        else:
            self.rect(x, y - 9, 10, 10, fill, rx=2)
            x += 15
        self.text(x, y, label, 12, self.t["ink2"])
        return x + tw(label, 12) + 18

    def save(self, name, mode):
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{name}-{mode}.svg").write_text("\n".join(self.o + ["</svg>"]) + "\n")


def rows(load):
    return sorted([r for r in LOOP["sweep"] if r["material"] == "AlSi10Mg" and r["load"] == load], key=lambda r: r["rpm"])


def ref(load="full", rpm=1500):
    return [r for r in rows(load) if r["rpm"] == rpm][0]


# ---------------------------------------------------------------------------------------------------------
def chart_loop(mode):
    """Small multiples: temperatures against fan speed, at the gaming load and at full load."""
    t = THEMES[mode]
    W, H = 860, 384
    s = Svg(W, H, t, "Simulated temperatures against radiator fan speed",
            "Two panels, gaming load and synthetic full load. Lines: RTX 4090 hot spot, CPU junction and coolant, from 800 to 2000 rpm. "
            "The CPU reaches its 89 degree limit at full load near 1500 rpm; the 4090 stays below its 88 degree limit throughout.")
    s.text(24, 32, "Temperatures against fan speed", 15, weight=600)
    s.text(24, 51, "Loop model, 25 °C room, two 240 mm radiators. Values at the right are at 2000 rpm.", 12, t["ink2"])
    series = [("gpu_hotspot_c", "RTX 4090 hot spot", t["c3"][0]), ("cpu_tj_c", "CPU junction", t["c3"][1]), ("coolant_max_c", "Coolant", t["c3"][2])]
    x = 24
    for _, name, c in series:
        x = s.key(x, 76, c, name, "line")
    y0, y1, t0, t1 = 112, 334, 20.0, 110.0
    Y = lambda v: y1 - (v - t0) / (t1 - t0) * (y1 - y0)
    pw = 328
    for pi, load in enumerate(("gaming", "full")):
        px = 52 + pi * (pw + 78)
        X = lambda rpm: px + (rpm - 800) / 1200 * pw
        rr = rows(load)
        for tick in (20, 40, 60, 80, 100):
            s.line(px, Y(tick), px + pw, Y(tick))
            if pi == 0:
                s.text(px - 8, Y(tick) + 4, f"{tick}°", 11, t["ink2"], "end", tab=True)
        for rpm in (800, 1200, 1600, 2000):
            s.text(X(rpm), y1 + 18, rpm, 11, t["ink2"], "middle", tab=True)
        s.line(px, y1, px + pw, y1, t["axis"])
        s.text(px, y0 - 10, f"{LOOP['loads'][load]['label']}, {rr[0]['heat_w']:.0f} W", 12, t["ink"], weight=600)
        # the two chips throttle at 88 and 89 degrees: one solid hairline, named once
        s.line(px, Y(88.5), px + pw, Y(88.5), t["ink2"])
        if pi == 0:
            s.text(px + 6, Y(88.5) - 6, "both chips throttle here, 88–89 °C", 11, t["ink2"])
        ends = []
        for key, name, c in series:
            s.poly([(X(r["rpm"]), Y(r[key])) for r in rr], c)
            ends.append([Y(rr[-1][key]), rr[-1][key], c])
        # value labels at the line ends, pushed apart where they would collide, with a leader back to the dot
        ends.sort(key=lambda e: e[0])
        ly = [e[0] for e in ends]
        for _ in range(4):
            for i in range(1, len(ly)):
                if ly[i] - ly[i - 1] < 14:
                    mid = (ly[i] + ly[i - 1]) / 2
                    ly[i - 1], ly[i] = mid - 7, mid + 7
        for (yy, v, c), lab in zip(ends, ly):
            xe = X(2000)
            if abs(lab - yy) > 2:
                s.line(xe + 6, yy, xe + 13, lab, t["ink2"])
            s.dot(xe, yy, c)
            s.text(xe + 16, lab + 4, f"{v:.0f}°", 12, t["ink"], weight=600, tab=True)
    s.text(52 + pw + 39 + pw / 2 + 39, H - 12, "radiator fan speed, rpm", 11, t["ink2"], "middle")
    s.save("loop", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_budget(mode):
    """Where the degrees go: stacked rises from the room to each chip, on one shared axis."""
    t = THEMES[mode]
    r = ref()
    W, H = 860, 250
    s = Svg(W, H, t, "Where the degrees go, from the room to each chip",
            "Stacked bars at full load and 1500 rpm. RTX 4090: room 25, radiators +17.4, cold plate +21.3, paste +5.1, inside the chip +4.0, total 72.7 degrees. "
            "CPU: room 25, radiators +18.7, cold plate +7.3, paste +2.4, inside the chip +36.0, total 89.4 degrees.")
    s.text(24, 32, "Where the degrees go", 15, weight=600)
    s.text(24, 51, f"From a 25 °C room to the hottest point of each chip. Full load, {r['heat_w']:.0f} W, fans at {r['rpm']} rpm.", 12, t["ink2"])
    names = ["Room", "Radiators", "Cold plate", "Paste", "Inside the chip"]
    fills = [t["neutral"]] + t["ramp"]
    x = 24
    for n, c in zip(names, fills):
        x = s.key(x, 78, c, n)
    x0, x1, vmax = 138, W - 118, 95.0
    X = lambda v: x0 + v / vmax * (x1 - x0)
    for tick in (0, 25, 50, 75):
        s.line(X(tick), 96, X(tick), 208)
        s.text(X(tick), 226, f"{tick} °C", 11, t["ink2"], "middle", tab=True)
    labels = dict(gpu=("RTX 4090", "hot spot"), cpu=("Ryzen CPU", "junction"))
    for i, key in enumerate(("gpu", "cpu")):
        y = 112 + i * 50
        s.text(24, y + 11, labels[key][0], 13, weight=600)
        s.text(24, y + 26, labels[key][1], 11, t["ink2"])
        acc = 0.0
        for j, (_, v) in enumerate(r["budget"][key]):
            xa, xb = X(acc), X(acc + v)
            gap = 0 if j == 0 else 2                       # 2 px of surface between segments
            last = j == len(names) - 1
            if last:
                s.hbar(xa + gap, y, xb - xa - gap, 22, fills[j])
            else:
                s.rect(xa + gap, y, xb - xa - gap, 22, fills[j])
            lab = f"{v:.0f} °C" if j == 0 else f"+{v:.1f}"
            if xb - xa - gap >= tw(lab, 11) + 12:
                s.text(xa + gap + 6, y + 15, lab, 11, on(fills[j]), tab=True)
            acc += v
        s.text(X(acc) + 8, y + 16, f"{acc:.1f} °C", 13, weight=600, tab=True)
    s.save("budget", mode)


# ---------------------------------------------------------------------------------------------------------
PARTS = [("gpu_block", "Organ I · 4090 block"), ("monoblock", "Organ II · CPU + VRM block"), ("heart", "Organ III · pump top"),
         ("m2_sink", "Organ IV · M.2 sink"), ("frame_pelvis", "Pelvis"), ("frame_lumbar", "Lumbar"), ("frame_thoracic", "Thoracic"),
         ("frame_dorsal", "Dorsal"), ("frame_cervical", "Cervical")]


def chart_parts(mode):
    """Nine printed parts: mass, and the range of the two print quotes. Two panels, shared rows, one axis each."""
    t = THEMES[mode]
    W, H = 860, 396
    P = D["parts"]
    tot = [sum(P[k]["cost_usd_jlc_pcbway"][i] for k, _ in PARTS) for i in (0, 1)]
    s = Svg(W, H, t, "Mass and print price of the nine printed parts",
            "For each part: mass in grams, and the price range from JLC3DP to PCBWay. " +
            "; ".join(f"{n}: {P[k]['mass_g']:.0f} g, ${P[k]['cost_usd_jlc_pcbway'][0]:.0f} to ${P[k]['cost_usd_jlc_pcbway'][1]:.0f}" for k, n in PARTS) + ".")
    s.text(24, 32, "Nine prints", 15, weight=600)
    s.text(24, 51, f"Mass, and the two automated quotes (JLC3DP to PCBWay). All nine: {sum(P[k]['mass_g'] for k, _ in PARTS) / 1000:.2f} kg, ${tot[0]:,.0f} to ${tot[1]:,.0f}.", 12, t["ink2"])
    cm = {"316L": t["c2"][0], "AlSi10Mg": t["c2"][1]}
    x = s.key(24, 78, cm["AlSi10Mg"], "AlSi10Mg aluminium")
    s.key(x, 78, cm["316L"], "316L steel")
    ax0, ax1, bx0, bx1 = 218, 458, 560, 782
    mmax, cmax = 900.0, 300.0
    XA = lambda v: ax0 + v / mmax * (ax1 - ax0)
    XB = lambda v: bx0 + v / cmax * (bx1 - bx0)
    top, rh = 108, 28
    bot = top + rh * len(PARTS)
    s.text(ax0, top - 10, "Mass, g", 11, t["ink2"])
    s.text(bx0, top - 10, "Print price, US$", 11, t["ink2"])
    for tick in (0, 300, 600, 900):
        s.line(XA(tick), top, XA(tick), bot)
        s.text(XA(tick), bot + 16, tick, 11, t["ink2"], "middle", tab=True)
    for tick in (0, 100, 200, 300):
        s.line(XB(tick), top, XB(tick), bot)
        s.text(XB(tick), bot + 16, tick, 11, t["ink2"], "middle", tab=True)
    for i, (k, name) in enumerate(PARTS):
        p, y = P[k], top + i * rh
        c = cm[p["material"]]
        s.text(24, y + 18, name, 12)
        s.hbar(XA(0), y + 7, XA(p["mass_g"]) - XA(0), 14, c)
        s.text(XA(p["mass_g"]) + 6, y + 18, f"{p['mass_g']:.0f}", 11, t["ink2"], tab=True)
        lo, hi = p["cost_usd_jlc_pcbway"]
        s.line(XB(lo), y + 14, XB(hi), y + 14, c, 2)
        s.dot(XB(lo), y + 14, c, 4)
        s.dot(XB(hi), y + 14, c, 4)
        s.text(XB(hi) + 9, y + 18, f"${lo:.0f}–{hi:.0f}", 11, t["ink2"], tab=True)
    s.line(XA(0), top, XA(0), bot, t["axis"])
    s.save("parts", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_pump(mode):
    """Operating point: pump curve against loop resistance; below it, where the pressure drop goes."""
    t = THEMES[mode]
    r = ref()
    cv = LOOP["curves"]
    W, H = 860, 452
    s = Svg(W, H, t, "Pump curve against loop resistance, and where the pressure drop goes",
            f"The pump curve and the loop's resistance curve cross at {r['flow_lpm']:.1f} litres per minute and {r['loop_dp_kpa']:.0f} kilopascals. "
            "Of that drop: " + ", ".join(f"{k.replace('_', ' ')} {v:.1f}" for k, v in r["dp_parts_kpa"].items()) + " kPa.")
    s.text(24, 32, "Where the loop settles", 15, weight=600)
    s.text(24, 51, "A DDC-class pump against the resistance of the whole loop (aluminium blocks).", 12, t["ink2"])
    x = s.key(24, 76, t["c2"][0], "Pump", "line")
    s.key(x, 76, t["c2"][1], "Loop resistance", "line")
    x0, x1, y0, y1 = 56, W - 150, 96, 318
    qmax, pmax = 12.0, 60.0
    X = lambda q: x0 + q / qmax * (x1 - x0)
    Y = lambda p: y1 - p / pmax * (y1 - y0)
    for tick in (0, 20, 40, 60):
        s.line(x0, Y(tick), x1, Y(tick))
        s.text(x0 - 8, Y(tick) + 4, tick, 11, t["ink2"], "end", tab=True)
    for tick in (0, 3, 6, 9, 12):
        s.text(X(tick), y1 + 18, tick, 11, t["ink2"], "middle", tab=True)
    s.line(x0, y1, x1, y1, t["axis"])
    s.text(x0 - 34, y0 - 8, "kPa", 11, t["ink2"])
    s.text(x1, y1 + 36, "flow, L/min", 11, t["ink2"], "end")
    pump = [(X(q), Y(p)) for q, p in zip(cv["q_lpm"], cv["pump_kpa"]) if q <= qmax]
    sysc = [(X(q), Y(p)) for q, p in zip(cv["q_lpm"], cv["system_kpa"]) if q <= qmax and p <= pmax]
    s.poly(pump, t["c2"][0])
    s.poly(sysc, t["c2"][1])
    s.text(pump[-1][0] + 8, pump[-1][1] + 4, "Pump", 12, t["ink2"])
    s.text(sysc[-1][0] + 8, sysc[-1][1] + 4, "Loop resistance", 12, t["ink2"])
    ox, oy = X(r["flow_lpm"]), Y(r["loop_dp_kpa"])
    s.line(ox, oy, ox, y1, t["ink2"])
    s.o.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="5.5" fill="{t["ink"]}" stroke="{t["surface"]}" stroke-width="2"/>')
    s.text(ox + 14, oy - 20, f"{r['flow_lpm']:.1f} L/min at {r['loop_dp_kpa']:.0f} kPa", 13, weight=600, tab=True)
    # tall segmented bar: one whole, five parts
    parts = [("gpu_block", "4090 block"), ("monoblock", "CPU + VRM block"), ("radiators", "Two radiators"), ("fittings", "Tubes and fittings"), ("pump_top", "Pump top")]
    vals = [r["dp_parts_kpa"][k] for k, _ in parts]
    total = sum(vals)
    s.text(24, 372, f"Where the {total:.0f} kPa goes", 13, weight=600)
    bx0, bx1, by = 24, W - 24, 384
    acc = 0.0
    for i, ((k, name), v) in enumerate(zip(parts, vals)):
        xa = bx0 + acc / total * (bx1 - bx0)
        xb = bx0 + (acc + v) / total * (bx1 - bx0)
        c = t["cat5"][i]
        s.rect(xa + (0 if i == 0 else 2), by, xb - xa - (0 if i == 0 else 2), 28, c, rx=4)
        lab = f"{100 * v / total:.0f}%"
        if xb - xa >= tw(lab, 12) + 16:
            s.text(xa + 9, by + 19, lab, 12, on(c), weight=600, tab=True)
        acc += v
    x = 24
    for i, ((k, name), v) in enumerate(zip(parts, vals)):
        x = s.key(x, by + 50, t["cat5"][i], f"{name} {v:.1f}")
    s.save("pump", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_margins(mode):
    """Meter list: each quantity against its own limit."""
    t = THEMES[mode]
    r = ref()
    fe = D["sims"]["fea"]["cases"][1]
    longest = max(v["longest_mm"] for v in D["parts"].values() if v["material"] == "316L")
    items = [
        ("RTX 4090 hot spot", "full load, 1500 rpm", r["gpu_hotspot_c"], 88.0, "°C", 1),
        ("CPU junction", "synthetic 120 W, 1500 rpm", r["cpu_tj_c"], 89.0, "°C", 1),
        ("Frame stress", "1 g down + 1 g sideways", fe["vm_max_smoothed_MPa"], 400.0, "MPa", 0),
        ("Longest printed part", "against the 300 mm plate", longest, 300.0, "mm", 0),
    ]
    W, H = 860, 96 + 46 * len(items)
    s = Svg(W, H, t, "Margins: each quantity against its limit",
            "; ".join(f"{n}: {v:.1f} of {lim:.0f} {u}" for n, _, v, lim, u, _ in items) + ".")
    s.text(24, 32, "How close to the limits", 15, weight=600)
    s.text(24, 51, "Each bar runs to its own limit. Blue has room, amber is close, red is at or past it.", 12, t["ink2"])
    bx0, bx1 = 262, W - 268
    for i, (name, sub, v, lim, unit, dec) in enumerate(items):
        y = 84 + i * 46
        if dec == 0:
            v = float(int(v + 0.5))                  # whole units, rounded half up as everywhere else
        k = v / lim
        state = "crit" if k >= 0.985 else "warn" if k >= 0.9 else "good"
        fill, track = t[state], t[state + "_track"]
        s.text(24, y + 4, name, 13, weight=600)
        s.text(24, y + 20, sub, 11, t["ink2"])
        s.rect(bx0, y, bx1 - bx0, 8, track, rx=4)
        s.rect(bx0, y, max(8, min(1.0, k) * (bx1 - bx0)), 8, fill, rx=4)
        s.text(bx1 + 14, y + 9, f"{v:.{dec}f} of {lim:.0f} {unit}", 13, weight=600, tab=True)
        room = lim - v
        note = {"good": f"{100 * (1 - k):.0f} % to spare", "warn": f"close: {room:.0f} {unit} to spare",
                "crit": (f"over by {-room:.1f} {unit}" if room < 0 else "at the limit")}[state]
        mark = {"good": "●", "warn": "▲", "crit": "■"}[state]
        s.text(bx1 + 14, y + 26, mark, 9, fill)
        s.text(bx1 + 27, y + 26, note, 11, t["ink2"])
    s.save("margins", mode)


# ---------------------------------------------------------------------------------------------------------
def chart_vitals(mode):
    """A row of stat tiles: the handful of headline numbers."""
    t = THEMES[mode]
    r, g = ref(), ref("gaming")
    P = D["parts"]
    env = D["layout"]["envelope"]
    steel = sum(v["mass_g"] for v in P.values() if v["material"] == "316L") / 1000
    tot = [sum(v["cost_usd_jlc_pcbway"][i] for v in P.values()) for i in (0, 1)]
    tiles = [
        ("Envelope", f"{env['width']:.0f} × {env['depth']:.0f} × {env['height']:.0f}", "mm, width × depth × height"),
        ("Printed steel", f"{steel:.2f} kg", "five frame segments, 316L"),
        ("4090 hot spot", f"{r['gpu_hotspot_c']:.0f} °C", f"full load; {g['gpu_hotspot_c']:.0f} °C when gaming"),
        ("All nine prints", f"${tot[0]:,.0f}–{tot[1]:,.0f}", "JLC3DP to PCBWay quotes"),
    ]
    W, H = 860, 112
    s = Svg(W, H, t, "Headline numbers", "; ".join(f"{a}: {b} ({c})" for a, b, c in tiles) + ".")
    tw_ = (W - 2) / len(tiles)
    for i, (label, value, sub) in enumerate(tiles):
        x = 1 + i * tw_
        if i:
            s.line(x, 18, x, H - 18, t["ring"])
        s.text(x + 22, 34, label, 12, t["ink2"])
        s.text(x + 22, 68, value, 21 if len(value) > 12 else 24, weight=600)
        s.text(x + 22, 90, sub, 11, t["ink2"])
    s.save("vitals", mode)


def main():
    for mode in THEMES:
        for fn in (chart_vitals, chart_loop, chart_budget, chart_parts, chart_pump, chart_margins):
            fn(mode)
    print("README charts:", sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
