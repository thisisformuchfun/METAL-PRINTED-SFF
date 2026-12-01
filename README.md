<p align="center"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/"><img src="docs/readme/banner.jpg" alt="MARROW. Printed bone. Liquid marrow. A mini-ITX board and an RTX 4090 on a tilted plane, under printed aluminium cold plates, on a thin printed-steel frame." width="100%"></a></p>

<p align="center">
<b><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/">Website</a></b> &nbsp;·&nbsp;
<b><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html">3D theatre</a></b> &nbsp;·&nbsp;
<b><a href="docs/media/film.mp4">Film</a></b> &nbsp;·&nbsp;
<b><a href="exports/print">Print files</a></b> &nbsp;·&nbsp;
<b><a href="#before-you-order">Before you order</a></b>
</p>

An open small-form-factor chassis for a mini-ITX AM5 board and a liquid-cooled RTX 4090. Five 316L steel "bones",
four AlSi10Mg "organs", one coolant loop. Every printed part fits a 300 mm metal printer at JLC3DP or PCBWay.

> **Status: design study.** Nothing in this repository has been printed, assembled or tested. Every temperature,
> pressure and stress quoted here comes from the simulations in `sim/`. Read [Before you order](#before-you-order) first.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/vitals-dark.svg"><img src="docs/readme/vitals-light.svg" alt="Envelope 300 x 305 x 376 mm; 2.3 kg of printed steel; 4090 hot spot 73 C at full load; all nine prints 865 to 1278 US dollars" width="100%"></picture>

## Take it apart

<table><tr><td width="50%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/readme/assembly.gif" alt="Assembly. The exploded view closing up." width="100%"></a><br><sub><b>Assembly.</b> The exploded view closing up.</sub></td><td width="50%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/#film"><img src="docs/readme/turntable.gif" alt="Turntable. A rendered camera arc from the film." width="100%"></a><br><sub><b>Turntable.</b> A rendered camera arc from the film.</sub></td></tr></table>

<table><tr><td width="58%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/media/exploded.jpg" alt="Exploded. Five bones, four organs and the hardware they carry, pulled apart along the axes they assemble on." width="100%"></a><br><sub><b>Exploded.</b> Five bones, four organs and the hardware they carry, pulled apart along the axes they assemble on.</sub></td><td width="42%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/media/exploded_top.jpg" alt="From above. The power supply slides out of the pelvis to the left." width="100%"></a><br><sub><b>From above.</b> The power supply slides out of the pelvis to the left.</sub></td></tr></table>

### The 3D theatre

The [theatre](https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html) is the same model in your browser: orbit it, pull every part out, select one for its mass,
size and print price, slide the fan speed and watch the coolant temperatures respond, follow the flow round the loop, or
look into the 4090 block cut through the die. There is a guided tour if you would rather watch.

<table><tr><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/readme/theatre-exploded.jpg" alt="Exploded. Every part pulled out, named and selectable." width="100%"></a><br><sub><b>Exploded.</b> Every part pulled out, named and selectable.</sub></td><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#heat"><img src="docs/readme/theatre-heat.jpg" alt="Heat. Metal and coolant temperatures that follow the fan slider." width="100%"></a><br><sub><b>Heat.</b> Metal and coolant temperatures that follow the fan slider.</sub></td><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#inside"><img src="docs/readme/theatre-inside.jpg" alt="Inside. The 4090 block cut open, coloured by temperature." width="100%"></a><br><sub><b>Inside.</b> The 4090 block cut open, coloured by temperature.</sub></td></tr></table>

## Anatomy

<table><tr><td width="33%" valign="top"><img src="docs/media/frame.jpg" alt="The skeleton. Five 316L segments, nine bolts." width="100%"><br><sub><b>The skeleton.</b> Five 316L segments, nine bolts.</sub></td><td width="33%" valign="top"><img src="docs/media/organs.jpg" alt="The organs. Four AlSi10Mg prints, as they come off the plate." width="100%"><br><sub><b>The organs.</b> Four AlSi10Mg prints, as they come off the plate.</sub></td><td width="33%" valign="top"><img src="docs/media/cut_gpu.jpg" alt="Inside Organ I. Ports, slot nozzle, gyroid core, gallery." width="100%"><br><sub><b>Inside Organ I.</b> Ports, slot nozzle, gyroid core, gallery.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/board.jpg" alt="Organ II. CPU and VRM block with its tail to the M.2 sink." width="100%"><br><sub><b>Organ II.</b> CPU and VRM block with its tail to the M.2 sink.</sub></td><td width="33%" valign="top"><img src="docs/media/gpu.jpg" alt="Organ I. The 4090 under a gyroid skin." width="100%"><br><sub><b>Organ I.</b> The 4090 under a gyroid skin.</sub></td><td width="33%" valign="top"><img src="docs/media/heart.jpg" alt="Organ III. Pump top with a 41 mL atrium." width="100%"><br><sub><b>Organ III.</b> Pump top with a 41 mL atrium.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/rear.jpg" alt="Lungs. Ribs over two 240 mm radiators." width="100%"><br><sub><b>Lungs.</b> Ribs over two 240 mm radiators.</sub></td><td width="33%" valign="top"><img src="docs/media/side.jpg" alt="Side. The show plane leans back 25°." width="100%"><br><sub><b>Side.</b> The show plane leans back 25°.</sub></td><td width="33%" valign="top"><img src="docs/media/top.jpg" alt="Above. Everything reachable from the front." width="100%"><br><sub><b>Above.</b> Everything reachable from the front.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/macro_ports.jpg" alt="Port. G1/4, tapped after printing." width="100%"><br><sub><b>Port.</b> G1/4, tapped after printing.</sub></td><td width="33%" valign="top"><img src="docs/media/macro_knuckle.jpg" alt="Knuckle. Half-lap joint, two M5 bolts." width="100%"><br><sub><b>Knuckle.</b> Half-lap joint, two M5 bolts.</sub></td><td width="33%" valign="top"><img src="docs/media/macro_tube.jpg" alt="Blood. Ruby coolant in soft tube." width="100%"><br><sub><b>Blood.</b> Ruby coolant in soft tube.</sub></td></tr></table>

Films: [`docs/media/film.mp4`](docs/media/film.mp4) (84 s launch film) and [`docs/media/short.mp4`](docs/media/short.mp4)
(30 s engineering cut). The score is original and synthesised; it was checked by measurement only
(`media/score/QA.md`), nobody has listened to it.

## How it cools

One loop: pump, 4090, processor and VRM, upper radiator, lower radiator, pump. Each cold plate is a single
aluminium print with a sheet-gyroid core that needs no supports and leaves no sealed pockets.

<table><tr><td width="40%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#flow"><img src="docs/readme/flow.gif" alt="Flow. Coolant leaves the slot nozzle over the die and spreads through the gyroid core." width="100%"></a><br><sub><b>Flow.</b> Coolant leaves the slot nozzle over the die and spreads through the gyroid core.</sub></td><td width="60%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#heat"><img src="docs/readme/heat.gif" alt="Heat. Simulated metal temperature on the underside of the 4090 block: die, memory, VRM rails." width="100%"></a><br><sub><b>Heat.</b> Simulated metal temperature on the underside of the 4090 block: die, memory, VRM rails.</sub></td></tr></table>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/loop-dark.svg"><img src="docs/readme/loop-light.svg" alt="Simulated temperatures against radiator fan speed, at the gaming load and at full load" width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/budget-dark.svg"><img src="docs/readme/budget-light.svg" alt="Where the degrees go from the room to each chip: radiators, cold plate, paste, inside the chip" width="100%"></picture>

<details><summary>The numbers behind that chart</summary>

| Rise, K | RTX 4090 | CPU |
|---|---|---|
| Room | 25.0 | 25.0 |
| Radiators | 17.4 | 18.6 |
| Cold plate | 21.3 | 7.3 |
| Paste | 5.0 | 2.4 |
| Hot-spot offset | 4.0 | 36.0 |
| **Hottest point** | **72.7 C** | **89.4 C** |

</details>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/pump-dark.svg"><img src="docs/readme/pump-light.svg" alt="Pump curve against loop resistance, and where the pressure drop goes" width="100%"></picture>

**CPU margin.** At the synthetic full load (120 W into an X3D part, which no game does) the model puts the junction at 89.4 C with the fans at 1500 rpm. The limit of the Ryzen 7 X3D parts is 89 C, so the chip would hold temperature by throttling until the fans reach 1800 rpm (87.2 C). Most of that rise is the chip's own junction-to-lid resistance (0.30 K/W assumed), not the block. At a 75 W gaming load the junction is 68 C.

**M.2 / chipset sink.** The first version of this part was passive, and the model failed it: with 13 W on it in still air the SSD pad ran +152 to +305 K over the room (film coefficient 10 to 5 W/m2K), so the lattice alone is good for about 3 W. The monoblock therefore has a solid conduction tail that clamps onto the sink through a 0.5 mm gap pad. With that, at full load the model puts the SSD controller at 67 C and the chipset at 72 C (7 W and 6 W continuous, coolant 44 C), and 83 % of the heat leaves through the loop.

Why two metals: neither service prints copper, and steel cold plates do not work on a 4090 (the same block in 316L
puts the hot spot at 157 C). So the structure is steel and everything that carries heat is aluminium.

## How close to the limits

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/margins-dark.svg"><img src="docs/readme/margins-light.svg" alt="Each quantity against its limit: 4090 hot spot, CPU junction, frame stress, longest printed part" width="100%"></picture>

**Frame** (`sim/fea`, 86,648 hex elements, 6.2 kg of hardware on a 2.33 kg frame):

<img src="docs/sim/sim_fea.png" alt="Von Mises stress in the frame for three load cases" width="100%">

| Load case | Peak deflection | Peak stress | Margin on 400 MPa yield |
|---|---|---|---|
| Standing, 1 g | 0.16 mm | 11 MPa | 37x |
| Standing, 1 g down + 1 g sideways | 1.37 mm | 27 MPa | 15x |
| Lifted by the crown, 1 g | 0.50 mm | 18 MPa | 22x |

## Nine prints

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/parts-dark.svg"><img src="docs/readme/parts-light.svg" alt="Mass and print price of the nine printed parts" width="100%"></picture>

Prices are automated, pre-review quotes scaled by volume (JLC3DP / PCBWay, November 2026). JLC3DP adds a surcharge
above 250 mm, which applies to the pelvis and the dorsal segment and is not included.

<details><summary>The parts as a table</summary>

| File | Part | Metal | Mass | Bounding box (mm) | Fits 300 x 300 x 290 | Watertight | JLC3DP | PCBWay |
|---|---|---|---|---|---|---|---|---|
| `gpu_block.3mf` | Organ I - RTX 4090 full-cover block | AlSi10Mg | 491 g | 209 x 124 x 27 | yes | yes | $195 | $276 |
| `monoblock.3mf` | Organ II - CPU + VRM monoblock (AM5) | AlSi10Mg | 212 g | 93 x 131 x 29 | yes | yes | $84 | $119 |
| `heart.3mf` | Organ III - pump top + 41 mL reservoir | AlSi10Mg | 156 g | 74 x 113 x 51 | yes | yes | $62 | $88 |
| `m2_sink.3mf` | Organ IV - M.2 / chipset sink (clamped to the monoblock tail) | AlSi10Mg | 33 g | 107 x 27 x 17 | yes | yes | $13 | $18 |
| `frame_pelvis.3mf` | Pelvis - keel, feet, PSU cradle, riser shelf | 316L | 839 g | 254 x 283 x 111 | yes | yes | $185 | $282 |
| `frame_lumbar.3mf` | Lumbar - lower front spine, GPU ribs | 316L | 317 g | 239 x 93 x 203 | yes | yes | $70 | $107 |
| `frame_thoracic.3mf` | Thoracic - upper front spine, board ribs | 316L | 363 g | 200 x 111 x 214 | yes | yes | $80 | $122 |
| `frame_dorsal.3mf` | Dorsal - lower rear spine, radiator ribs | 316L | 523 g | 234 x 23 x 268 | yes | yes | $115 | $176 |
| `frame_cervical.3mf` | Cervical - upper rear spine, crown | 316L | 272 g | 234 x 92 x 122 | yes | yes | $60 | $92 |
| | **All nine** | | **3.21 kg** | | | | **$865** | **$1,278** |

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

Envelope 300 x 305 x 376 mm (W x D x H). The board and the card share one show
plane leaning back 25 degrees; all external cables (board I/O, display outputs, mains) leave on the left.

## What the simulations say

**Cold plates** (two-scale conjugate model, `sim/cell` + `sim/macro`; temperatures are rises over the coolant
entering the block):

| Case | Flow | Pressure drop | Pad temperatures | Energy balance error |
|---|---|---|---|---|
| 4090 block, AlSi10Mg | 3 L/min | 5.1 kPa | die +24.4 K (peak +29.8), memory +3.7 K, VRM +11.9 K | 0.00 % |
| 4090 block, 316L (for comparison) | 3 L/min | 5.1 kPa | die +122.2 K, memory +10.6 K, VRM +76.9 K | 0.00 % |
| CPU + VRM monoblock, AlSi10Mg | 3 L/min | 5.1 kPa | CPU pad +8.5 K, VRM +4.1 K | 0.00 % |

**Whole loop** at 1500 rpm fans in a 25 C room (`sim/loop`; band = +-20 % radiator performance):

| Cold-plate metal | Load | Heat | Flow | Coolant | 4090 hot spot | CPU junction |
|---|---|---|---|---|---|---|
| AlSi10Mg | 4K gaming | 487 W | 5.6 L/min | 40 C | 65 C (62-68) | 68 C |
| AlSi10Mg | Synthetic full load | 619 W | 5.6 L/min | 44 C | 73 C (70-77) | 89 C |
| 316L | 4K gaming | 487 W | 5.6 L/min | 40 C | 136 C (134-140) | 86 C |
| 316L | Synthetic full load | 619 W | 5.6 L/min | 44 C | 157 C (154-162) | 118 C |

**Checks**

- Flow kernel vs analytic Poiseuille flow at the lattice's channel resolution (13 cells): +0.33 %.
- Heat kernel vs plate Nusselt number (7.54 developed, Hausen-type while developing): -4.9 to -14.3 % (under-predicts, the safe direction).
- Block models conserve energy to within 0.00 %.
- Frame FEA reactions equal the applied weight (83.9 N).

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
