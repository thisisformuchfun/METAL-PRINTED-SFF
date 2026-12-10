"""Regenerate README.md from the current design and simulation data:
    /opt/venv/bin/python tools/make_readme.py
"""
import json
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "docs" / "data" / "site.json").read_text())
P, S = d["parts"], d["sims"]
ORDER = ["gpu_block", "monoblock", "heart", "m2_sink", "frame_pelvis", "frame_lumbar", "frame_thoracic", "frame_dorsal", "frame_cervical"]
NAMES = {
    "gpu_block": "Organ I - RTX 4090 full-cover block", "monoblock": "Organ II - CPU + VRM monoblock (AM5)",
    "heart": "Organ III - pump top + 41 mL reservoir", "m2_sink": "Organ IV - M.2 / chipset sink (clamped to the monoblock tail)",
    "frame_pelvis": "Pelvis - keel, feet, PSU cradle, riser shelf", "frame_lumbar": "Lumbar - lower front spine, GPU ribs",
    "frame_thoracic": "Thoracic - upper front spine, board ribs", "frame_dorsal": "Dorsal - lower rear spine, radiator ribs",
    "frame_cervical": "Cervical - upper rear spine, crown",
}


def money(v):
    return f"${v:,.0f}"


rows = []
tot = [0.0, 0.0, 0.0]
steel_g = 0.0
for k in ORDER:
    p = P[k]
    bb = " x ".join(str(int(v + 0.5)) for v in p["bbox_mm"])
    ok = "yes" if p["fits_envelope"] else "NO"
    wt = "yes" if p["print_stl"]["watertight"] else "NO"
    rows.append(f"| `{k}.3mf` | {NAMES[k]} | {p['material']} | {p['mass_g']:.0f} g | {bb} | {ok} | {wt} | {money(p['cost_usd_jlc_pcbway'][0])} | {money(p['cost_usd_jlc_pcbway'][1])} |")
    tot[0] += p["mass_g"]
    tot[1] += p["cost_usd_jlc_pcbway"][0]
    tot[2] += p["cost_usd_jlc_pcbway"][1]
    if p["material"] == "316L":
        steel_g += p["mass_g"]
rows.append(f"| | **All nine** | | **{tot[0]/1000:.2f} kg** | | | | **{money(tot[1])}** | **{money(tot[2])}** |")
parts_table = "\n".join(rows)

m = S.get("macro", {})
g, gs, c = m.get("gpu_block_AlSi10Mg_3"), m.get("gpu_block_316L_3"), m.get("monoblock_AlSi10Mg_3")
loop = S.get("loop", {}).get("sweep", [])


def lp(mat, load, rpm):
    r = [x for x in loop if x["material"] == mat and x["load"] == load and x["rpm"] == rpm]
    return r[0] if r else None


fea = S.get("fea")
fea_rows = ""
if fea:
    nm = ["Standing, 1 g", "Standing, 1 g down + 1 g sideways", "Lifted by the crown, 1 g"]
    fea_rows = "\n".join(f"| {nm[i]} | {cse['max_disp_mm']:.2f} mm | {cse['vm_max_smoothed_MPa']:.0f} MPa | {cse['safety_factor_yield']:.0f}x |" for i, cse in enumerate(fea["cases"]))

sim_rows = []
if g:
    h = g["heaters"]
    sim_rows.append(f"| 4090 block, AlSi10Mg | {g['flow_lpm']:.0f} L/min | {g['dp_Pa']/1000:.1f} kPa | die +{h['1']['T_mean_rise_K']:.1f} K (peak +{h['1']['T_max_rise_K']:.1f}), memory +{h['2']['T_mean_rise_K']:.1f} K, VRM +{h['3']['T_mean_rise_K']:.1f} K | {abs(g['energy_closure_pct']):.2f} % |")
if gs:
    h = gs["heaters"]
    sim_rows.append(f"| 4090 block, 316L (for comparison) | {gs['flow_lpm']:.0f} L/min | {gs['dp_Pa']/1000:.1f} kPa | die +{h['1']['T_mean_rise_K']:.1f} K, memory +{h['2']['T_mean_rise_K']:.1f} K, VRM +{h['3']['T_mean_rise_K']:.1f} K | {abs(gs['energy_closure_pct']):.2f} % |")
if c:
    h = c["heaters"]
    sim_rows.append(f"| CPU + VRM monoblock, AlSi10Mg | {c['flow_lpm']:.0f} L/min | {c['dp_Pa']/1000:.1f} kPa | CPU pad +{h['1']['T_mean_rise_K']:.1f} K, VRM +{h['2']['T_mean_rise_K']:.1f} K | {abs(c['energy_closure_pct']):.2f} % |")
sim_table = "\n".join(sim_rows)

loop_rows = []
for mat in ("AlSi10Mg", "316L"):
    for load in ("gaming", "full"):
        r = lp(mat, load, 1500)
        if r:
            loop_rows.append(f"| {mat} | {'4K gaming' if load == 'gaming' else 'Synthetic full load'} | {r['heat_w']:.0f} W | {r['flow_lpm']:.1f} L/min | {r['coolant_max_c']:.0f} C | {r['gpu_hotspot_c']:.0f} C ({r['gpu_hotspot_band_c'][0]:.0f}-{r['gpu_hotspot_band_c'][1]:.0f}) | {r['cpu_tj_c']:.0f} C |")
loop_table = "\n".join(loop_rows)

m2 = S.get("m2_sink")
m2_line = ""
if m2:
    mid = m2["cases"][1]
    m2_line = (f"**M.2 / chipset sink.** The first version of this part was passive, and the model failed it: with "
               f"{sum(m2['power_w'].values()):.0f} W on it in still air the SSD pad ran +{m2['cases'][2]['rise_ssd_K']:.0f} to "
               f"+{m2['cases'][0]['rise_ssd_K']:.0f} K over the room (film coefficient 10 to 5 W/m2K), so the lattice alone is good "
               f"for about {m2['power_for_45K_W']:.0f} W.")
    cp = m2.get("coupled")
    if cp:
        share = 100 * cp["q_to_loop_W"] / (cp["q_to_loop_W"] + cp["q_to_air_W"])
        m2_line += (f" The monoblock therefore has a solid conduction tail that clamps onto the sink through a {m2['assumptions']['pad_t_mm']} mm gap pad. "
                    f"With that, at full load the model puts the SSD controller at {cp['ssd_c']:.0f} C and the chipset at {cp['chipset_c']:.0f} C "
                    f"(7 W and 6 W continuous, coolant {cp['coolant_mono_in_c']:.0f} C), and {share:.0f} % of the heat leaves through the loop.")

cpu_line = ""
_r = lp("AlSi10Mg", "full", 1500)
_g = lp("AlSi10Mg", "gaming", 1500)
if _r and _g:
    _cool = [x for x in sorted(loop, key=lambda x: x["rpm"]) if x["material"] == "AlSi10Mg" and x["load"] == "full" and x["cpu_tj_c"] <= 89.0]
    _fan = f" until the fans reach {_cool[0]['rpm']} rpm ({_cool[0]['cpu_tj_c']:.1f} C)" if _cool else ""
    cpu_line = (f"**CPU margin.** At the synthetic full load (120 W into an X3D part, which no game does) the model puts the junction at "
                f"{_r['cpu_tj_c']:.1f} C with the fans at 1500 rpm. The limit of the Ryzen 7 X3D parts is 89 C, so the chip would hold temperature by "
                f"throttling{_fan}. Most of that rise is the chip's own junction-to-lid resistance (0.30 K/W assumed), not the block. "
                f"At a 75 W gaming load the junction is {_g['cpu_tj_c']:.0f} C.")

val = S.get("validation")
val_lines = ""
if val:
    p13 = [r for r in val["poiseuille"] if r["cells_across"] == 13 and r["smagorinsky"] == 0][0]
    h13 = [r for r in val["plates_heat"] if r["cells_across"] == 13]
    val_lines = (f"- Flow kernel vs analytic Poiseuille flow at the lattice's channel resolution (13 cells): {p13['error_pct']:+.2f} %.\n"
                 f"- Heat kernel vs plate Nusselt number (7.54 developed, Hausen-type while developing): {h13[0]['error_pct']:.1f} to {h13[-1]['error_pct']:.1f} % "
                 f"(under-predicts, the safe direction).\n"
                 f"- Block models conserve energy to within {max(abs(v['energy_closure_pct']) for v in m.values()):.2f} %.\n"
                 f"- Frame FEA reactions equal the applied weight ({-fea['cases'][0]['reaction_N'][2]:.1f} N).")

env = d["layout"]["envelope"]
r_full = lp("AlSi10Mg", "full", 1500)
headline = f"{r_full['gpu_hotspot_c']:.0f} C" if r_full else "n/a"

PAGES = "https://thisisformuchfun.github.io/METAL-PRINTED-SFF"


def chart(name, alt):
    """A chart that follows the reader's GitHub theme."""
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/{name}-dark.svg">'
            f'<img src="docs/readme/{name}-light.svg" alt="{alt}" width="100%"></picture>')


def cell(img, cap, link=None, w="33%"):
    alt = re.sub(r"<[^>]+>", "", cap)
    pic = f'<img src="{img}" alt="{alt}" width="100%">'
    if link:
        pic = f'<a href="{link}">{pic}</a>'
    return f'<td width="{w}" valign="top">{pic}<br><sub>{cap}</sub></td>'


def grid(cells, per=3):
    rows_ = ["<tr>" + "".join(cells[i:i + per]) + "</tr>" for i in range(0, len(cells), per)]
    return "<table>" + "".join(rows_) + "</table>"


M = "docs/media"
gallery = grid([
    cell(f"{M}/frame.jpg", "<b>The skeleton.</b> Five 316L segments, nine bolts."),
    cell(f"{M}/organs.jpg", "<b>The organs.</b> Four AlSi10Mg prints, as they come off the plate."),
    cell(f"{M}/cut_gpu.jpg", "<b>Inside Organ I.</b> Ports, slot nozzle, gyroid core, gallery."),
    cell(f"{M}/board.jpg", "<b>Organ II.</b> CPU and VRM block with its tail to the M.2 sink."),
    cell(f"{M}/gpu.jpg", "<b>Organ I.</b> The 4090 under a gyroid skin."),
    cell(f"{M}/heart.jpg", "<b>Organ III.</b> Pump top with a 41 mL atrium."),
    cell(f"{M}/rear.jpg", "<b>Lungs.</b> Ribs over two 240 mm radiators."),
    cell(f"{M}/side.jpg", "<b>Side.</b> The show plane leans back 25°."),
    cell(f"{M}/top.jpg", "<b>Above.</b> Everything reachable from the front."),
    cell(f"{M}/macro_ports.jpg", "<b>Port.</b> G1/4, tapped after printing."),
    cell(f"{M}/macro_knuckle.jpg", "<b>Knuckle.</b> Half-lap joint, two M5 bolts."),
    cell(f"{M}/macro_tube.jpg", "<b>Blood.</b> Ruby coolant in soft tube."),
])
theatre = grid([
    cell("docs/readme/theatre-exploded.jpg", "<b>Exploded.</b> Every part pulled out, named and selectable.", f"{PAGES}/theatre.html#exploded"),
    cell("docs/readme/theatre-heat.jpg", "<b>Heat.</b> Metal and coolant temperatures that follow the fan slider.", f"{PAGES}/theatre.html#heat"),
    cell("docs/readme/theatre-inside.jpg", "<b>Inside.</b> The 4090 block cut open, coloured by temperature.", f"{PAGES}/theatre.html#inside"),
])
moving = grid([
    cell("docs/readme/assembly.gif", "<b>Assembly.</b> The exploded view closing up.", f"{PAGES}/theatre.html#exploded", "50%"),
    cell("docs/readme/turntable.gif", "<b>Turntable.</b> A rendered camera arc from the film.", f"{PAGES}/#film", "50%"),
], per=2)
physics = grid([
    cell("docs/readme/flow.gif", "<b>Flow.</b> Coolant leaves the slot nozzle over the die and spreads through the gyroid core.", f"{PAGES}/theatre.html#flow", "40%"),
    cell("docs/readme/heat.gif", "<b>Heat.</b> Simulated metal temperature on the underside of the 4090 block: die, memory, VRM rails.", f"{PAGES}/theatre.html#heat", "60%"),
], per=2)
exploded = grid([
    cell(f"{M}/exploded.jpg", "<b>Exploded.</b> Five bones, four organs and the hardware they carry, pulled apart along the axes they assemble on.", f"{PAGES}/theatre.html#exploded", "58%"),
    cell(f"{M}/exploded_top.jpg", "<b>From above.</b> The power supply slides out of the pelvis to the left.", f"{PAGES}/theatre.html#exploded", "42%"),
], per=2)
budget_rows = ""
if r_full and "budget" in r_full:
    names = [n for n, _ in r_full["budget"]["gpu"]]
    g_, c_ = r_full["budget"]["gpu"], r_full["budget"]["cpu"]
    budget_rows = "\n".join(f"| {n} | {a[1]:.1f} | {b[1]:.1f} |" for n, a, b in zip(names, g_, c_))
    budget_rows += f"\n| **Hottest point** | **{sum(v for _, v in g_):.1f} C** | **{sum(v for _, v in c_):.1f} C** |"

# ---------------------------------------------------------------- V3 (proposal; the default build stays V2)
V3P = ROOT / "docs" / "data" / "v3.json"
v3_section = ""
if V3P.exists():
    V3 = json.loads(V3P.read_text())
    CMP = V3["compare"]
    tbl = "\n".join(f"| {r['metric']} | {r['v2']} | {r['v3']} |" for r in CMP["rows"])
    R3 = {r["metric"]: r for r in CMP["rows"]}
    C3 = V3["cost"]["builds"]["v3_alu"]
    d3 = V3["cost"]["delta_v3_vs_v2"]["total"]
    sf3 = min(c["sf"] for c in V3["fea"]["AlSi10Mg"]["cases"])
    v3_top = grid([
        cell(f"{M}/v3_hero.jpg", "<b>V3.</b> Same machine; the pump top is now part of the frame.", None, "58%"),
        cell(f"{M}/v3_heart_ghost.jpg", "<b>Fused heart.</b> Two canals run straight into the pump top: no sleeves.", None, "42%"),
    ], per=2)
    v3_more = grid([
        cell(f"{M}/v3_heart.jpg", "<b>Pump top in the frame.</b> The DDC pump bolts to the upper segment."),
        cell(f"{M}/v3_frame.jpg", "<b>The V3 frame.</b> Teardrop wet bones with a 2 mm wall."),
        cell(f"{M}/v3_ghost.jpg", "<b>Marrow, V3.</b> The frame as glass, the coolant lit."),
    ])
    v3_section = f"""## V3 proposal: fused heart, lean bones

**A proposal, not the default build.** V2 stays the build the site, the print files list and the kits describe. V3 sits
next to it (`--v3` on the same generators, `sim/v3/`), and every number below is simulated or estimated, like V2's.

{v3_top}

Three directions were weighed ([`design/V3.md`](design/V3.md)): open up the plumbing only, fuse and slim the frame, or
fit bigger radiators. V3 is the second, with the first folded in, because it is the only one that removes seals, bores
and supports as well as pressure drop:

- **The pump top is printed into the upper frame segment.** No heart organ, no heart sleeves: canal H runs straight into
  the atrium floor and canal P out of the volute's discharge. The atrium gets a 45-degree cone roof and the volute a
  roof that starts 3 mm above the pump face (1.1 mm of metal over the O-ring groove), so they print upright in the
  frame's orientation.
- **Wet bones are teardrops with a uniform 2 mm wall** instead of 16 mm round bars.
- **Organ ducts are 10 mm** instead of 8, and every sleeve is 14/10 mm in a 14 mm H8 bore: one reamer for all twelve.
- **The monoblock's inlet duct rides a 45-degree web** where it leaves the block, so it no longer prints on supports.

| | V2 | V3 |
|---|---|---|
{tbl}

**What it buys.** {money(-d3[0])} to {money(-d3[1])} less than V2 ({money(C3['total_low'])}-{money(C3['total_high'])}), one print fewer, two
sleeves and four bores fewer, nothing to cut out of a duct, and {R3['Plumbing dp at 5 L/min (kPa)']['v3']} kPa of plumbing
loss at 5 L/min instead of {R3['Plumbing dp at 5 L/min (kPa)']['v2']}.

**What it does not.** Cooling barely moves: the extra flow is worth a few tenths of a degree, because the slim radiators'
air side, not the coolant flow, sets the coolant temperature. The CPU still sits at its limit at the synthetic full load.
The frame weighs about the same: the slimmer bones save metal, and the pump top puts about as much back. It is also
softer: the sideways load case bends it {R3['Frame FEA, 1 g down + 1 g sideways']['v3'].split(',')[0]} against V2's
{R3['Frame FEA, 1 g down + 1 g sideways']['v2'].split(',')[0]} at the same mesh (1.25 mm voxels), with a safety factor on
yield of {sf3:.1f} or more in every case. Both segments are still over JLC3DP's 250 mm surcharge line, the board layout is
still representative, the power supply is still under MSI's 850 W minimum, and nothing has been pressure-tested.
A pump-top defect now scraps a frame segment instead of a small organ.

{v3_more}

Print files: [`gpu_block_v3`](exports/print/gpu_block_v3.3mf), [`monoblock_v3`](exports/print/monoblock_v3.3mf),
[`frame3_lower`](exports/print/frame3_lower.3mf), [`frame3_upper`](exports/print/frame3_upper.3mf), with the V2 M.2 sink.
**Proposed next step:** make V3 the default build and re-price the kits from it, once someone has reviewed the fused
pump top against a real DDC pump's face and impeller. Neither the default build nor the shop is changed here.

"""

# ---------------------------------------------------------------- V2: the frame is the manifold
V2P = ROOT / "docs" / "data" / "v2.json"
v2_section = ""
if V2P.exists():
    V2 = json.loads(V2P.read_text())
    CB = V2["cost"]["builds"]
    dv = {k: sorted(v["total"]) for k, v in V2["cost"]["delta_vs_v1"].items()}
    HY2 = V2["hydraulics"]
    lp2 = lambda case, load="full", rpm=1500: next(r for r in V2["loop"]["sweep"] if r["case"] == case and r["load"] == load and r["rpm"] == rpm)
    a1, a2, a0 = lp2("v1_repriced"), lp2("v2"), lp2("v1_published")
    g1, g2 = lp2("v1_repriced", "gaming"), lp2("v2", "gaming")
    FE2 = V2.get("fea", {})
    names2 = {"gpu_block_v2": "Organ I - 4090 block, hilum on its top edge", "monoblock_v2": "Organ II - CPU + VRM block, hilum toward the spine head",
              "heart_v2": "Organ III - pump top, both ports on its back", "m2_sink": "Organ IV - M.2 / chipset sink (unchanged from V1)",
              "frame2_lower": "Lower segment - keel canal, feet, PSU cradle, drain, front spine and the 4090 terminals",
              "frame2_upper": "Upper segment - rear spine, aorta, crown, heart and CPU terminals, bleed"}
    prow = []
    for r in CB["v2_alu"]["parts"]:
        bb = " x ".join(str(int(v + 0.5)) for v in r["bbox_mm"])
        fn = f"`{r['part']}.3mf`"
        prow.append(f"| {fn} | {names2.get(r['part'], r['part'])} | {r['material']} | {r['mass_g']:.0f} g | {bb} | {money(r['jlc'])} | {money(r['pcbway'])} |")
    prow.append(f"| | **All six** | | **{CB['v2_alu']['printed_mass_kg']:.2f} kg** | | **{money(CB['v2_alu']['printed_jlc'])}** | **{money(CB['v2_alu']['printed_pcbway'])}** |")
    v2_parts_table = "\n".join(prow)
    hw = "\n".join(f"| {h['item']} | {h['qty']} | {money(h['low'])}-{money(h['high'])} |" for h in CB["v2_alu"]["hardware"])
    hw1 = "\n".join(f"| {h['item']} | {h['qty']} | {money(h['low'])}-{money(h['high'])} |" for h in CB["v1"]["hardware"])
    fea2 = ""
    if "AlSi10Mg" in FE2 and "V1_316L" in FE2:
        nm = ["Standing, 1 g", "Standing, 1 g down + 1 g sideways", "Lifted by the crown, 1 g"]
        cols = [k for k in ("V1_316L", "AlSi10Mg", "316L") if k in FE2]
        head = {"V1_316L": "V1, 316L", "AlSi10Mg": "V2, AlSi10Mg", "316L": "V2, 316L"}
        fea2 = "| Load case | " + " | ".join(head[k] for k in cols) + " |\n|---|" + "---|" * len(cols) + "\n"
        for i, n_ in enumerate(nm):
            fea2 += f"| {n_} | " + " | ".join(f"{FE2[k]['cases'][i]['max_disp_mm']:.2f} mm, {FE2[k]['cases'][i]['vm_max_MPa']:.0f} MPa ({FE2[k]['cases'][i]['sf']:.0f}x)" for k in cols) + " |\n"
        fea2 += "| Frame mass | " + " | ".join(f"{FE2[k]['mass_frame_kg']:.2f} kg" for k in cols) + " |\n"
    v2_top = grid([
        cell(f"{M}/v2_hero.jpg", "<b>V2.</b> The same machine with no tubes: the coolant runs inside the frame.", f"{PAGES}/v2.html", "58%"),
        cell(f"{M}/v2_ghost.jpg", "<b>Marrow.</b> The frame drawn as glass, the coolant in it lit.", f"{PAGES}/v2.html", "42%"),
    ], per=2)
    v2_more = grid([
        cell(f"{M}/v2_exploded.jpg", "<b>Undocked.</b> Organs off their hilums, radiators off the aorta, the two segments apart.", f"{PAGES}/v2.html", "58%"),
        cell(f"{M}/v2_rear.jpg", "<b>Aorta.</b> The radiators turned round, ports into the canal behind them.", f"{PAGES}/v2.html", "42%"),
    ], per=2)
    v2_macro = grid([
        cell(f"{M}/v2_hilum.jpg", "<b>Hilum.</b> The 4090 block meets the frame: two sleeves, a 2 mm band of coolant."),
        cell(f"{M}/v2_vertebra.jpg", "<b>Vertebra.</b> Where the canal crosses a joint: the two segments meet on a flange, an O-ring between them."),
        cell("docs/readme/v2-viewer.jpg", "<b>In 3D.</b> The coolant flowing through the bones, coloured by temperature.", f"{PAGES}/v2.html"),
    ])
    v2_parts = grid([
        cell(f"{M}/v2_frame.jpg", "<b>The frame.</b> Two AlSi10Mg segments, " + f"{CB['v2_alu']['frame_mass_kg']:.2f} kg.", None, "50%"),
        cell(f"{M}/organs_v2.jpg", "<b>The organs.</b> Smooth-topped, each with its hilum on one edge.", None, "50%"),
    ], per=2)
    F0 = V2["cost"].get("v2_first", {})
    first = (f" The first V2 came to {money(F0['total'][0])}-{money(F0['total'][1])}; this one is {money(F0['total'][0] - CB['v2_alu']['total_low'])}-"
             f"{money(F0['total'][1] - CB['v2_alu']['total_high'])} cheaper.") if F0 else ""
    v2_section = f"""## The frame is the manifold

{v2_top}

In V1 five soft tubes and ten fittings join the organs. **V2 has none.** One coolant canal runs inside the frame: down the
front spine, through the keel, up the rear spine, behind the radiators and over the crown. Every organ plugs into it.
The frame is a manifold first. It sheds a little heat of its own, roughly 10-15 W by a hand estimate (about 0.19 m2 of
outer surface, 10-15 K above the room, still air), which the loop model leaves out.
[**Watch the coolant run through the bones in 3D.**]({PAGES}/v2.html)

**What it costs.** Less than V1. Printed in AlSi10Mg, which also makes the loop a single metal, V2 comes to
{money(CB['v2_alu']['total_low'])}-{money(CB['v2_alu']['total_high'])} for the prints and the plumbing: **{money(-dv['v2_alu'][1])} to {money(-dv['v2_alu'][0])} less than V1** ({money(CB['v1']['total_low'])}-{money(CB['v1']['total_high'])}).{first}
The frame is bigger than V1's ({CB['v2_alu']['frame_volume_cm3']:.0f} cm3 against {CB['v1']['frame_volume_cm3']:.0f}, because the wet bones are 16 mm across), but aluminium
costs about 60 % as much per cm3 as steel. Ten fittings and a tube give way to sleeves, O-rings and four radiator
fittings, which cost a little less. Keeping **316L** for the frame is the expensive option: **+{money(dv['v2_316l'][0])} to +{money(dv['v2_316l'][1])}** over V1,
and {CB['v2_316l']['frame_mass_kg']:.1f} kg of steel. What V2 costs in time instead: about {CB['v2_alu']['labour']['hours'][0]:g}-{CB['v2_alu']['labour']['hours'][1]:g} hours of reaming, lapping,
flushing and pressure testing, against about an hour of tapping ports for V1.

{chart("v2-price", "V1 against V2 with an aluminium frame and V2 with a steel frame: organs, frame and hardware")}

### What we cut

The first V2 was dearer than V1. Three cuts brought it under, and none of them touches anything that carries heat or coolant:

1. **Two frame segments, not four.** A lower half (the base, the foot of the rear spine and the front spine up to the
   board) and an upper half (the rear spine, the crown and the top of the front spine). Two flanges to seal instead of
   four, four fewer faces to lap, two pressure tests instead of four. Both halves still fit a 300 mm aluminium printer.
2. **Less dry bone.** The stretches of spine with no canal inside are 12-14 mm across instead of 14-16, and each
   radiator hangs on four screws instead of six (the middle pair of outer ribs is gone). The frame went from
   510 to {CB['v2_alu']['frame_volume_cm3']:.0f} cm3 and from 1.36 to {CB['v2_alu']['frame_mass_kg']:.2f} kg; the stress check below still finds a wide margin.
3. **No decorative skin.** The organs lost the bone-like gyroid skin over their tops. It was dry and there for the look;
   smooth tops shake out powder more easily and are simpler to finish. The gyroid cores that do the cooling are unchanged.

The M.2 sink stays: alone in still air it sheds about 3 W of the drive's and chipset's 13 W, so it still needs the
monoblock's tail to reach the coolant.

{v2_parts}

### How it plugs together

Loop order, from the pump: **4090, keel, rear spine, radiator B, radiator A, crown, CPU + VRM, pump.** Down the front
spine and up the rear is the only direction in which every organ's two branches leave the spine without crossing, and
it hands the CPU the coolest coolant in the loop.

- **Canals.** A 10 mm bore inside 16 mm bones, {HY2['canal_length_mm'] / 1000:.2f} m in five runs. Every segment prints upright: where a canal runs
  flatter than 45 degrees it gets a 45-degree teardrop roof (a 2.1 mm flat bridge), so nothing inside needs support.
- **Hilums.** Each organ's old G1/4 ports are now closed knots. Printed ducts carry the coolant over the organ to one
  edge, where two reamed bores face the frame.
- **Sleeves.** Organ and frame meet through 12/8 mm acrylic sleeves 22 mm long, an O-ring at each end, in reamed 12 mm H8
  bores 2 mm apart. That 2 mm band is the only place the coolant shows.
- **Docking.** The 4090 and the board sit on their standoffs 12 mm short of the frame, slide up the show plane until
  both sleeves seat, then screw down. The heart drops straight onto its pad.
- **Vertebrae.** Where the canal crosses a joint, the two segments meet on a horizontal 37 mm flange: an O-ring in the
  lower face, two M5 screws across the canal. Two of them, one on each spine: the frame is two segments.
- **Aorta.** The radiators are turned round so their ports face backwards, into terminals on a canal behind them,
  through G1/4 fittings for 12 mm hard tube.
- **M.2 and chipset.** Not plumbed. They stay on the monoblock's conduction tail as in V1: a wet plate would add two
  more seals and clash with the riser, for 13 W.

{v2_more}

{v2_macro}

### Does it still cool?

Yes, to within a degree or so. The plumbing in V2 costs the pump more: {HY2['v2_total']:.1f} kPa at {HY2['q_ref']:g} L/min against {HY2['v1_total']:.1f} kPa
for V1's tubes and fittings worked out the same way. (V1's loop model used a smaller allowance for its fittings; at
like-for-like V1 runs at {a1['flow_lpm']:.1f} L/min, not {a0['flow_lpm']:.1f}.) Flow falls to {a2['flow_lpm']:.1f} L/min, the 4090 runs {a2['gpu_hotspot_c'] - a1['gpu_hotspot_c']:+.1f} K and the CPU
{a2['cpu_tj_c'] - a1['cpu_tj_c']:+.1f} K at full load, because the CPU now takes its coolant straight from the radiators. The organ ducts are the largest single cost;
widening them is the first thing to try.

{chart("v2-pressure", "Pressure drop between the organs at 5 L/min: V1 tubes and fittings against V2 canals, sleeves, adapters and organ ducts")}

{chart("v2-temps", "4090 hot spot, CPU junction and warmest coolant, V1 against V2, at full load and gaming, 1500 rpm")}

### Does it still stand?

Yes. AlSi10Mg is about 40 % as stiff as 316L, but the wet bones are fatter, and the frame still has at least a tenfold
margin on yield (`sim/v2/frame2_fea.py`, same solver and load cases as V1, the coolant included as load):

{fea2}
### V2 prints

<details><summary>The six V2 parts as a table</summary>

| File | Part | Metal | Mass | Bounding box (mm) | JLC3DP | PCBWay |
|---|---|---|---|---|---|---|
{v2_parts_table}

Hardware that changes, against V1 (retail estimates):

| V2 | Qty | Cost |
|---|---|---|
{hw}

| V1 | Qty | Cost |
|---|---|---|
{hw1}

</details>

**Before you order V2,** in addition to the general list under [Before you order](#before-you-order):

1. **Ream and lap.** Ream 16 bores to 12 mm H8 (printed 11.4 mm): ten frame terminals and six organ hilums. Lap the four flange faces flat.
2. **Get the powder out.** There are {HY2['canal_length_mm'] / 1000:.1f} m of 10 mm canal with bends inside the frame. Ask for powder removal, then flush, clean
   ultrasonically, look inside with a borescope, and pressure-test each segment with its terminals capped before assembly.
3. **Support one duct.** The monoblock's inlet duct bridges about 25 mm over the socket area and prints on supports; remove them and check the duct.
4. **Size limits.** The upper segment is 294 mm tall: it fits the 300 mm aluminium envelope upright, but in 316L it is over JLC3DP's 290 mm,
   so PCBWay only. Both segments are over JLC3DP's 250 mm surcharge line, which the quotes above leave out.
5. **Coolant.** The default loop is all aluminium: use an aluminium-safe inhibited coolant. With the 316L frame, use a coolant made for
   mixed-metal systems (automotive OAT/HOAT type).
6. **Envelope.** V2 is about 300 x 312 x 394 mm: the crown and its bleed screw add 18 mm of height, the aorta 7 mm of depth.
7. **Fill and bleed.** Fill at the heart, bleed at the screw on the crown (the loop's highest point), drain at the keel.

"""

v2_vitals = chart("v2-vitals", "V2: no tubes; " + (f"{CB['v2_alu']['frame_mass_kg']} kg aluminium frame; {a2['flow_lpm']} L/min; {money(-dv['v2_alu'][1])} to {money(-dv['v2_alu'][0])} less than V1" if V2P.exists() else ""))
SHOP = ROOT / "shop" / "products.json"
kits = ""
if SHOP.exists():
    sh = json.loads(SHOP.read_text())
    krows = "\n".join(f"| **{k['title'].replace('MARROW V2 · ', '')}** | {k['summary']} | {money(k['price_usd'])} | {money(k['print_usd'])} + {money(k['hardware_usd'])} + {money(k['labour_usd'])} |"
                      for k in sh["products"])
    kits = f"""## Kits

**Not on sale.** No orders or payments are being taken. Three made-to-order kits are drafted for when a printed
prototype has been built and pressure-tested; until then the files above are the way to build one.

| Kit | What it is | Estimated price | Prints + hardware + finishing |
|---|---|---|---|
{krows}

Estimates: the PCBWay quote for the prints, the high hardware estimate and the finishing hours at ${sh['labour_rate']:.0f}/h, plus
{sh['margin'] * 100:.0f} %. The Shopify listings are in [`shop/`](shop) as a product import, every product a draft; see [`shop/README.md`](shop/README.md).

"""

README = f"""<p align="center"><a href="{PAGES}/"><img src="docs/readme/banner.jpg" alt="MARROW. Printed bone. Liquid marrow. A mini-ITX board and an RTX 4090 on a tilted plane under printed aluminium cold plates, with no tubes: the coolant runs inside the aluminium frame." width="100%"></a></p>

<p align="center">
<b><a href="{PAGES}/">Website</a></b> &nbsp;·&nbsp;
<b><a href="{PAGES}/v2.html">3D</a></b> &nbsp;·&nbsp;
<b><a href="#what-we-cut">What we cut</a></b> &nbsp;·&nbsp;
<b><a href="#v3-proposal-fused-heart-lean-bones">V3</a></b> &nbsp;·&nbsp;
<b><a href="#kits">Kits</a></b> &nbsp;·&nbsp;
<b><a href="exports/print">Print files</a></b> &nbsp;·&nbsp;
<b><a href="#before-you-order">Before you order</a></b> &nbsp;·&nbsp;
<b><a href="#v1-the-first-build">V1</a></b>
</p>

An open small-form-factor chassis for a mini-ITX AM5 board and a liquid-cooled RTX 4090, in which **the frame is the
plumbing**: one coolant canal runs inside two printed aluminium segments, and the cold plates plug straight into it.
No tubes, one metal in the loop, six printed parts. Every one fits a 300 mm metal printer at JLC3DP or PCBWay.

> **Status: design study.** Nothing in this repository has been printed, assembled or tested. Every temperature,
> pressure and stress quoted here comes from the simulations in `sim/`. Read [Before you order](#before-you-order) first.

{v2_vitals}

{v2_section}{v3_section}{kits}## V1: the first build

MARROW began with five 316L steel bones, four aluminium organs and a loop of five soft tubes and ten fittings. It is
still a complete design, and its files are still here. Everything from here down to [Before you order](#before-you-order)
is V1: the film, the 3D theatre, the skeleton and the loop model. The organs' cooling cores, and the simulations behind
them, carried over to V2 unchanged.

{chart("vitals", "V1: envelope 300 x 305 x 376 mm; 2.3 kg of printed steel; 4090 hot spot 73 C at full load; all nine prints 865 to 1278 US dollars")}

### Take it apart

{moving}

{exploded}

#### The 3D theatre

The [theatre]({PAGES}/theatre.html) is the same model in your browser: orbit it, pull every part out, select one for its mass,
size and print price, slide the fan speed and watch the coolant temperatures respond, follow the flow round the loop, or
look into the 4090 block cut through the die. There is a guided tour if you would rather watch.

{theatre}

### Anatomy

{gallery}

Films: [`docs/media/film.mp4`](docs/media/film.mp4) (84 s launch film) and [`docs/media/short.mp4`](docs/media/short.mp4)
(30 s engineering cut). The score is original and synthesised; it was checked by measurement only
(`media/score/QA.md`), nobody has listened to it.

### How V1 cools

One loop: pump, 4090, processor and VRM, upper radiator, lower radiator, pump. Each cold plate is a single
aluminium print with a sheet-gyroid core that needs no supports and leaves no sealed pockets.

{physics}

{chart("loop", "Simulated temperatures against radiator fan speed, at the gaming load and at full load")}

{chart("budget", "Where the degrees go from the room to each chip: radiators, cold plate, paste, inside the chip")}

<details><summary>The numbers behind that chart</summary>

| Rise, K | RTX 4090 | CPU |
|---|---|---|
{budget_rows}

</details>

{chart("pump", "Pump curve against loop resistance, and where the pressure drop goes")}

{cpu_line}

{m2_line}

Why two metals: neither service prints copper, and steel cold plates do not work on a 4090 (the same block in 316L
puts the hot spot at {lp('316L', 'full', 1500)['gpu_hotspot_c']:.0f} C). So the structure is steel and everything that carries heat is aluminium.

### How close to the limits

{chart("margins", "Each quantity against its limit: 4090 hot spot, CPU junction, frame stress, longest printed part")}

**Frame** (`sim/fea`, {fea['elements']:,} hex elements, {fea['mass_components_kg']:.1f} kg of hardware on a {fea['mass_frame_kg']:.2f} kg frame):

<img src="docs/sim/sim_fea.png" alt="Von Mises stress in the frame for three load cases" width="100%">

| Load case | Peak deflection | Peak stress | Margin on 400 MPa yield |
|---|---|---|---|
{fea_rows}

### Nine prints

{chart("parts", "Mass and print price of the nine printed parts")}

Prices are automated, pre-review quotes scaled by volume (JLC3DP / PCBWay, November 2026). JLC3DP adds a surcharge
above 250 mm, which applies to the pelvis and the dorsal segment and is not included.

<details><summary>The parts as a table</summary>

| File | Part | Metal | Mass | Bounding box (mm) | Fits 300 x 300 x 290 | Watertight | JLC3DP | PCBWay |
|---|---|---|---|---|---|---|---|---|
{parts_table}

</details>

## The build this was designed around

| Item | What was assumed |
|---|---|
| Graphics card | MSI GeForce RTX 4090 SUPRIM LIQUID 24G (PCB MS-V510), stock AIO removed |
| Motherboard | mini-ITX, AM5 (exact model not known - a representative layout is modelled) |
| CPU | Ryzen 7 X3D class, 120 W design load |
| Power supply | EVGA SuperNOVA NEX650G, ATX, bay sized 150 x 86 x 180 mm |
| Radiators | 2 x 240 mm slim (27 mm) **aluminium**, four 120 mm fans |
| Pump | DDC-class, on the printed top |

Envelope {env['width']:.0f} x {env['depth']:.0f} x {env['height']:.0f} mm (W x D x H). The board and the card share one show
plane leaning back 25 degrees; all external cables (board I/O, display outputs, mains) leave on the left.

## What the simulations say

**Cold plates** (two-scale conjugate model, `sim/cell` + `sim/macro`; temperatures are rises over the coolant
entering the block):

| Case | Flow | Pressure drop | Pad temperatures | Energy balance error |
|---|---|---|---|---|
{sim_table}

**Whole loop** at 1500 rpm fans in a 25 C room (`sim/loop`; band = +-20 % radiator performance):

| Cold-plate metal | Load | Heat | Flow | Coolant | 4090 hot spot | CPU junction |
|---|---|---|---|---|---|---|
{loop_table}

**Checks**

{val_lines}

<table><tr>
<td width="50%"><img src="docs/sim/sim_cell.png" alt="Resolved flow in the gyroid core" width="100%"><br><sub>Resolved flow in a patch of the 5 mm gyroid core (0.125 mm voxels).</sub></td>
<td width="50%"><img src="docs/sim/sim_mono.png" alt="Flow path and temperature of the CPU and VRM monoblock" width="100%"><br><sub>Monoblock: coolant path through core, bridge and arm, and the underside temperature.</sub></td>
</tr></table>

How it works: a patch of each lattice (with its real floor and ceiling) is resolved with a D3Q19 TRT lattice-Boltzmann
solver and a TVD finite-volume heat solver. That gives each lattice a Darcy-Forchheimer resistance, a volumetric
heat-transfer law and an effective metal conductivity. A 0.5 mm block-level model built from the same CAD fields as
the print files then solves porous flow plus a two-temperature energy equation with those laws. Expect about +-25 %
on the cold-plate temperature rises.

## Before you order

1. **Set the board dimensions.** The VRM layout under the monoblock is representative, not yours. Measure your board
   and edit `BOARD['vrm_left']`, `BOARD['vrm_top']`, `BOARD['socket']` and `MONOBLOCK['arm_*']` in `design/params.py`,
   then rerun the generators. The AM5 hole pattern (54 x 90 mm, UNC 6-32) and the mini-ITX holes are standard.
2. **Measure the 4090's component heights.** Hole positions, memory, VRM rows and outline were measured from PCB
   photographs (about +-0.3 mm) - `design/data/gpu_pcb_layout.json`. Heights of the die, inductors and capacitors are
   not published; the `z_*` values in `params.GPU` are assumptions. Also confirm your card says "MS-V510" on the PCB.
3. **Power supply.** MSI lists 850 W as the minimum for this card and recommends 1000 W. A 650 W unit is below that,
   and the NEX650G predates the 16-pin connector, so the card would run from the adapter. Treat the PSU as the first
   thing to upgrade.
4. **Keep the loop all-aluminium.** Aluminium blocks with copper or brass radiators corrode. Use aluminium radiators
   (the SUPRIM's own 240 mm radiator is aluminium), stainless or anodised fittings, and coolant with aluminium inhibitors.
5. **Post-process the prints.** For V2, ream, lap, flush and pressure-test as listed under [V2 prints](#v2-prints). For V1,
   tap the G1/4 ports (11.8 mm pilots) and spot-face their seats. Either way tap the M3/M4 pilots, lap the die / IHS /
   memory lands flat, and leak-test before filling. Thin printed aluminium often needs sealing.
6. **Tail joint.** The monoblock's tail lands on the M.2 sink with a 0.5 mm gap pad (6 W/mK assumed) and two M3 x 6
   screws into blind holes. Fit the sink first, then the monoblock; check the gap on your board before choosing the pad.
7. **Check the riser.** The card sits below the board on a 200 mm PCIe 4.0 riser that runs behind the PCB.

## Repository map

| Path | What it is |
|---|---|
| `design/params.py` | Single source of truth for every dimension; writes `design/layout.json` |
| `design/sdf.py`, `part.py`, `meshfix.py` | Implicit-modelling toolkit (gyroid, Voronoi, bones), meshing, watertight export |
| `design/gpu_block.py`, `monoblock.py`, `heart.py`, `m2_sink.py`, `frame.py` | Generators for the printed parts (`--v2` for the V2 organs; `frame.py` is V1's frame) |
| `design/explode.json` | The exploded-view offsets, shared by the renders and the web theatre |
| `design/canals.py`, `hilum.py`, `frame2.py` | V2: the canal network, the organs' hilums, the two-segment manifold frame |
| `design/explode_v2.json` | V2 undock offsets, shared by the exploded render and the V2 viewer |
| `sim/cell/` | Resolved lattice flow and heat transfer (LBM + finite volume) |
| `sim/macro/` | Block-level conjugate model, M.2 sink model |
| `sim/loop/`, `sim/fea/` | Loop operating point and temperatures; frame FEA |
| `sim/validation/`, `sim/post/` | Kernel validation; figures and site data |
| `sim/v2/` | V2: plumbing pressure drop, loop temperatures, frame FEA in AlSi10Mg and 316L, cost against V1, site data |
| `render/` | Procedural PC hardware, scene assembly, shots and exploded views (Blender 4.5, Cycles) |
| `media/score/`, `media/film/` | Score synthesiser and its QA; film editor and simulation plates |
| `docs/` | The website, served by GitHub Pages: `index.html`, `theatre.html`, `v2.html`, models, data, and the README's images |
| `exports/print/` | 3MF print files; `exports/meta/` per-part mass, size, cost, checks |
| `tools/` | Rebuild scripts, README and chart generators, 3MF export, interference check, shop drafts (`make_shop.py`), mesh winding repair (`fix_winding.py`) |
| `shop/` | Shopify product drafts for the V2 kits (`products.csv`, import as drafts) and how the prices are worked out |

**The website** is plain static files in `docs/`. To publish it, open the repository's Settings, Pages, choose
"Deploy from a branch", branch `main`, folder `/docs`. To look at it locally: `cd docs && python3 -m http.server`.

Rebuild everything: `tools/build_all.sh` (CAD, simulations, renders, film, site). It needs Python 3.13 with the packages in
`requirements.txt`, Blender 4.5 LTS and ffmpeg; the web viewers are bundled with esbuild and the web models are packed with
gltfpack (`tools/build_site.sh`). `pymeshlab` needs the system library `libopengl0`. The scripts look for the tools under
`/opt`; set `PY`, `BLENDER` and `GLTFPACK` to point elsewhere. Two inputs are not stored in git: the studio light
(`studio_small_09_2k.hdr` from Poly Haven, CC0, into `render/hdri/`) and the uncompressed score (`media/score/score.py`
writes it; the MP3 and M4A are in the repository). Path tracing is on the CPU: allow about two hours for the stills, the
camera arc and the assembly sequence on four cores.

## Credits

Studio lighting: "Studio Small 09" from Poly Haven (CC0). Typefaces in the film and site: Bodoni Moda and IBM Plex
(SIL Open Font License). The score is original and synthesised by `media/score/score.py`. Product and company names
are used only to say what the parts fit.
"""

(ROOT / "README.md").write_text(README)
print("README.md written,", len(README), "chars")
