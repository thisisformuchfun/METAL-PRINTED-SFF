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

README = f"""<p align="center"><a href="{PAGES}/"><img src="docs/readme/banner.jpg" alt="MARROW. Printed bone. Liquid marrow. A mini-ITX board and an RTX 4090 on a tilted plane, under printed aluminium cold plates, on a thin printed-steel frame." width="100%"></a></p>

<p align="center">
<b><a href="{PAGES}/">Website</a></b> &nbsp;·&nbsp;
<b><a href="{PAGES}/theatre.html">3D theatre</a></b> &nbsp;·&nbsp;
<b><a href="docs/media/film.mp4">Film</a></b> &nbsp;·&nbsp;
<b><a href="exports/print">Print files</a></b> &nbsp;·&nbsp;
<b><a href="#before-you-order">Before you order</a></b>
</p>

An open small-form-factor chassis for a mini-ITX AM5 board and a liquid-cooled RTX 4090. Five 316L steel "bones",
four AlSi10Mg "organs", one coolant loop. Every printed part fits a 300 mm metal printer at JLC3DP or PCBWay.

> **Status: design study.** Nothing in this repository has been printed, assembled or tested. Every temperature,
> pressure and stress quoted here comes from the simulations in `sim/`. Read [Before you order](#before-you-order) first.

{chart("vitals", "Envelope 300 x 305 x 376 mm; 2.3 kg of printed steel; 4090 hot spot 73 C at full load; all nine prints 865 to 1278 US dollars")}

## Take it apart

{moving}

{exploded}

### The 3D theatre

The [theatre]({PAGES}/theatre.html) is the same model in your browser: orbit it, pull every part out, select one for its mass,
size and print price, slide the fan speed and watch the coolant temperatures respond, follow the flow round the loop, or
look into the 4090 block cut through the die. There is a guided tour if you would rather watch.

{theatre}

## Anatomy

{gallery}

Films: [`docs/media/film.mp4`](docs/media/film.mp4) (84 s launch film) and [`docs/media/short.mp4`](docs/media/short.mp4)
(30 s engineering cut). The score is original and synthesised; it was checked by measurement only
(`media/score/QA.md`), nobody has listened to it.

## How it cools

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

## How close to the limits

{chart("margins", "Each quantity against its limit: 4090 hot spot, CPU junction, frame stress, longest printed part")}

**Frame** (`sim/fea`, {fea['elements']:,} hex elements, {fea['mass_components_kg']:.1f} kg of hardware on a {fea['mass_frame_kg']:.2f} kg frame):

<img src="docs/sim/sim_fea.png" alt="Von Mises stress in the frame for three load cases" width="100%">

| Load case | Peak deflection | Peak stress | Margin on 400 MPa yield |
|---|---|---|---|
{fea_rows}

## Nine prints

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
5. **Post-process the prints.** Tap the G1/4 ports (11.8 mm pilots) and spot-face their seats, tap the M3/M4 pilots,
   lap the die / IHS / memory lands flat, then leak-test at 1 bar before filling. Thin printed aluminium often needs sealing.
6. **Tail joint.** The monoblock's tail lands on the M.2 sink with a 0.5 mm gap pad (6 W/mK assumed) and two M3 x 6
   screws into blind holes. Fit the sink first, then the monoblock; check the gap on your board before choosing the pad.
7. **Check the riser.** The card sits below the board on a 200 mm PCIe 4.0 riser that runs behind the PCB.

## Repository map

| Path | What it is |
|---|---|
| `design/params.py` | Single source of truth for every dimension; writes `design/layout.json` |
| `design/sdf.py`, `part.py`, `meshfix.py` | Implicit-modelling toolkit (gyroid, Voronoi, bones), meshing, watertight export |
| `design/gpu_block.py`, `monoblock.py`, `heart.py`, `m2_sink.py`, `frame.py` | Generators for the nine printed parts |
| `design/explode.json` | The exploded-view offsets, shared by the renders and the web theatre |
| `sim/cell/` | Resolved lattice flow and heat transfer (LBM + finite volume) |
| `sim/macro/` | Block-level conjugate model, M.2 sink model |
| `sim/loop/`, `sim/fea/` | Loop operating point and temperatures; frame FEA |
| `sim/validation/`, `sim/post/` | Kernel validation; figures and site data |
| `render/` | Procedural PC hardware, scene assembly, shots and exploded views (Blender 4.5, Cycles) |
| `media/score/`, `media/film/` | Score synthesiser and its QA; film editor and simulation plates |
| `docs/` | The website, served by GitHub Pages: `index.html`, `theatre.html`, models, data, and the README's images |
| `exports/print/` | 3MF print files; `exports/meta/` per-part mass, size, cost, checks |
| `tools/` | Rebuild scripts, README and chart generators, 3MF export, interference check |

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
