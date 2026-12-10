<p align="center"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/"><img src="docs/readme/banner.jpg" alt="MARROW. Printed bone. Liquid marrow. A mini-ITX board and an RTX 4090 on a tilted plane under printed aluminium cold plates, with no tubes: the coolant runs inside the aluminium frame." width="100%"></a></p>

<p align="center">
<b><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/">Website</a></b> &nbsp;·&nbsp;
<b><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html">3D</a></b> &nbsp;·&nbsp;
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

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/v2-vitals-dark.svg"><img src="docs/readme/v2-vitals-light.svg" alt="V2: no tubes; 1.19 kg aluminium frame; 4.42 L/min; $50 to $127 less than V1" width="100%"></picture>

## The frame is the manifold

<table><tr><td width="58%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html"><img src="docs/media/v2_hero.jpg" alt="V2. The same machine with no tubes: the coolant runs inside the frame." width="100%"></a><br><sub><b>V2.</b> The same machine with no tubes: the coolant runs inside the frame.</sub></td><td width="42%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html"><img src="docs/media/v2_ghost.jpg" alt="Marrow. The frame drawn as glass, the coolant in it lit." width="100%"></a><br><sub><b>Marrow.</b> The frame drawn as glass, the coolant in it lit.</sub></td></tr></table>

In V1 five soft tubes and ten fittings join the organs. **V2 has none.** One coolant canal runs inside the frame: down the
front spine, through the keel, up the rear spine, behind the radiators and over the crown. Every organ plugs into it.
The frame is a manifold first. It sheds a little heat of its own, roughly 10-15 W by a hand estimate (about 0.19 m2 of
outer surface, 10-15 K above the room, still air), which the loop model leaves out.
[**Watch the coolant run through the bones in 3D.**](https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html)

**What it costs.** Less than V1. Printed in AlSi10Mg, which also makes the loop a single metal, V2 comes to
$903-$1,316 for the prints and the plumbing: **$50 to $127 less than V1** ($953-$1,443). The first V2 came to $1,017-$1,483; this one is $114-$167 cheaper.
The frame is bigger than V1's (446 cm3 against 290, because the wet bones are 16 mm across), but aluminium
costs about 60 % as much per cm3 as steel. Ten fittings and a tube give way to sleeves, O-rings and four radiator
fittings, which cost a little less. Keeping **316L** for the frame is the expensive option: **+$262 to +$399** over V1,
and 3.6 kg of steel. What V2 costs in time instead: about 2-3.5 hours of reaming, lapping,
flushing and pressure testing, against about an hour of tapping ports for V1.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/v2-price-dark.svg"><img src="docs/readme/v2-price-light.svg" alt="V1 against V2 with an aluminium frame and V2 with a steel frame: organs, frame and hardware" width="100%"></picture>

### What we cut

The first V2 was dearer than V1. Three cuts brought it under, and none of them touches anything that carries heat or coolant:

1. **Two frame segments, not four.** A lower half (the base, the foot of the rear spine and the front spine up to the
   board) and an upper half (the rear spine, the crown and the top of the front spine). Two flanges to seal instead of
   four, four fewer faces to lap, two pressure tests instead of four. Both halves still fit a 300 mm aluminium printer.
2. **Less dry bone.** The stretches of spine with no canal inside are 12-14 mm across instead of 14-16, and each
   radiator hangs on four screws instead of six (the middle pair of outer ribs is gone). The frame went from
   510 to 446 cm3 and from 1.36 to 1.19 kg; the stress check below still finds a wide margin.
3. **No decorative skin.** The organs lost the bone-like gyroid skin over their tops. It was dry and there for the look;
   smooth tops shake out powder more easily and are simpler to finish. The gyroid cores that do the cooling are unchanged.

The M.2 sink stays: alone in still air it sheds about 3 W of the drive's and chipset's 13 W, so it still needs the
monoblock's tail to reach the coolant.

<table><tr><td width="50%" valign="top"><img src="docs/media/v2_frame.jpg" alt="The frame. Two AlSi10Mg segments, 1.19 kg." width="100%"><br><sub><b>The frame.</b> Two AlSi10Mg segments, 1.19 kg.</sub></td><td width="50%" valign="top"><img src="docs/media/organs_v2.jpg" alt="The organs. Smooth-topped, each with its hilum on one edge." width="100%"><br><sub><b>The organs.</b> Smooth-topped, each with its hilum on one edge.</sub></td></tr></table>

### How it plugs together

Loop order, from the pump: **4090, keel, rear spine, radiator B, radiator A, crown, CPU + VRM, pump.** Down the front
spine and up the rear is the only direction in which every organ's two branches leave the spine without crossing, and
it hands the CPU the coolest coolant in the loop.

- **Canals.** A 10 mm bore inside 16 mm bones, 1.51 m in five runs. Every segment prints upright: where a canal runs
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

<table><tr><td width="58%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html"><img src="docs/media/v2_exploded.jpg" alt="Undocked. Organs off their hilums, radiators off the aorta, the two segments apart." width="100%"></a><br><sub><b>Undocked.</b> Organs off their hilums, radiators off the aorta, the two segments apart.</sub></td><td width="42%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html"><img src="docs/media/v2_rear.jpg" alt="Aorta. The radiators turned round, ports into the canal behind them." width="100%"></a><br><sub><b>Aorta.</b> The radiators turned round, ports into the canal behind them.</sub></td></tr></table>

<table><tr><td width="33%" valign="top"><img src="docs/media/v2_hilum.jpg" alt="Hilum. The 4090 block meets the frame: two sleeves, a 2 mm band of coolant." width="100%"><br><sub><b>Hilum.</b> The 4090 block meets the frame: two sleeves, a 2 mm band of coolant.</sub></td><td width="33%" valign="top"><img src="docs/media/v2_vertebra.jpg" alt="Vertebra. Where the canal crosses a joint: the two segments meet on a flange, an O-ring between them." width="100%"><br><sub><b>Vertebra.</b> Where the canal crosses a joint: the two segments meet on a flange, an O-ring between them.</sub></td><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/v2.html"><img src="docs/readme/v2-viewer.jpg" alt="In 3D. The coolant flowing through the bones, coloured by temperature." width="100%"></a><br><sub><b>In 3D.</b> The coolant flowing through the bones, coloured by temperature.</sub></td></tr></table>

### Does it still cool?

Yes, to within a degree or so. The plumbing in V2 costs the pump more: 25.5 kPa at 5 L/min against 12.4 kPa
for V1's tubes and fittings worked out the same way. (V1's loop model used a smaller allowance for its fittings; at
like-for-like V1 runs at 5.0 L/min, not 5.6.) Flow falls to 4.4 L/min, the 4090 runs +1.1 K and the CPU
-1.4 K at full load, because the CPU now takes its coolant straight from the radiators. The organ ducts are the largest single cost;
widening them is the first thing to try.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/v2-pressure-dark.svg"><img src="docs/readme/v2-pressure-light.svg" alt="Pressure drop between the organs at 5 L/min: V1 tubes and fittings against V2 canals, sleeves, adapters and organ ducts" width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/v2-temps-dark.svg"><img src="docs/readme/v2-temps-light.svg" alt="4090 hot spot, CPU junction and warmest coolant, V1 against V2, at full load and gaming, 1500 rpm" width="100%"></picture>

### Does it still stand?

Yes. AlSi10Mg is about 40 % as stiff as 316L, but the wet bones are fatter, and the frame still has at least a tenfold
margin on yield (`sim/v2/frame2_fea.py`, same solver and load cases as V1, the coolant included as load):

| Load case | V1, 316L | V2, AlSi10Mg | V2, 316L |
|---|---|---|---|
| Standing, 1 g | 0.16 mm, 11 MPa (36x) | 0.37 mm, 10 MPa (24x) | 0.14 mm, 13 MPa (32x) |
| Standing, 1 g down + 1 g sideways | 1.37 mm, 27 MPa (15x) | 1.69 mm, 22 MPa (11x) | 0.94 mm, 30 MPa (13x) |
| Lifted by the crown, 1 g | 0.50 mm, 18 MPa (22x) | 0.47 mm, 6 MPa (36x) | 0.21 mm, 9 MPa (44x) |
| Frame mass | 2.33 kg | 1.19 kg | 3.55 kg |

### V2 prints

<details><summary>The six V2 parts as a table</summary>

| File | Part | Metal | Mass | Bounding box (mm) | JLC3DP | PCBWay |
|---|---|---|---|---|---|---|
| `gpu_block_v2.3mf` | Organ I - 4090 block, hilum on its top edge | AlSi10Mg | 487 g | 209 x 124 x 31 | $193 | $274 |
| `monoblock_v2.3mf` | Organ II - CPU + VRM block, hilum toward the spine head | AlSi10Mg | 231 g | 96 x 138 x 38 | $92 | $130 |
| `heart_v2.3mf` | Organ III - pump top, both ports on its back | AlSi10Mg | 146 g | 74 x 113 x 47 | $58 | $82 |
| `m2_sink.3mf` | Organ IV - M.2 / chipset sink (unchanged from V1) | AlSi10Mg | 33 g | 107 x 27 x 17 | $13 | $18 |
| `frame2_lower.3mf` | Lower segment - keel canal, feet, PSU cradle, drain, front spine and the 4090 terminals | AlSi10Mg | 565 g | 256 x 294 x 226 | $224 | $317 |
| `frame2_upper.3mf` | Upper segment - rear spine, aorta, crown, heart and CPU terminals, bleed | AlSi10Mg | 626 g | 268 x 176 x 294 | $249 | $352 |
| | **All six** | | **2.09 kg** | | **$829** | **$1,173** |

Hardware that changes, against V1 (retail estimates):

| V2 | Qty | Cost |
|---|---|---|
| Sleeve, 12/8 mm acrylic, 22 mm, two O-ring grooves (turned): 6 at the organs, 4 as radiator spigots | 10 | $20-$45 |
| O-ring 9 x 1.5 mm FKM (two per sleeve) | 20 | $5-$9 |
| G1/4 fitting for 12 mm OD hard tube (radiator ports) | 4 | $32-$56 |
| Flange O-ring 14 x 2 mm FKM | 2 | $1-$1 |
| M5 x 16 stainless socket screw (flanges) | 4 | $1-$2 |
| Hand reamer, 12 mm H8 (one-off tool) | 1 | $15-$30 |

| V1 | Qty | Cost |
|---|---|---|
| G1/4 compression fitting, 10/13 mm, stainless or anodised | 10 | $80-$150 |
| 10/13 mm soft tube, 1.5 m | 1 | $8-$15 |

</details>

**Before you order V2,** in addition to the general list under [Before you order](#before-you-order):

1. **Ream and lap.** Ream 16 bores to 12 mm H8 (printed 11.4 mm): ten frame terminals and six organ hilums. Lap the four flange faces flat.
2. **Get the powder out.** There are 1.5 m of 10 mm canal with bends inside the frame. Ask for powder removal, then flush, clean
   ultrasonically, look inside with a borescope, and pressure-test each segment with its terminals capped before assembly.
3. **Support one duct.** The monoblock's inlet duct bridges about 25 mm over the socket area and prints on supports; remove them and check the duct.
4. **Size limits.** The upper segment is 294 mm tall: it fits the 300 mm aluminium envelope upright, but in 316L it is over JLC3DP's 290 mm,
   so PCBWay only. Both segments are over JLC3DP's 250 mm surcharge line, which the quotes above leave out.
5. **Coolant.** The default loop is all aluminium: use an aluminium-safe inhibited coolant. With the 316L frame, use a coolant made for
   mixed-metal systems (automotive OAT/HOAT type).
6. **Envelope.** V2 is about 300 x 312 x 394 mm: the crown and its bleed screw add 18 mm of height, the aorta 7 mm of depth.
7. **Fill and bleed.** Fill at the heart, bleed at the screw on the crown (the loop's highest point), drain at the keel.

## V3 proposal: fused heart, lean bones

**A proposal, not the default build.** V2 stays the build the site, the print files list and the kits describe. V3 sits
next to it (`--v3` on the same generators, `sim/v3/`), and every number below is simulated or estimated, like V2's.

<table><tr><td width="58%" valign="top"><img src="docs/media/v3_hero.jpg" alt="V3. Same machine; the pump top is now part of the frame." width="100%"><br><sub><b>V3.</b> Same machine; the pump top is now part of the frame.</sub></td><td width="42%" valign="top"><img src="docs/media/v3_heart_ghost.jpg" alt="Fused heart. Two canals run straight into the pump top: no sleeves." width="100%"><br><sub><b>Fused heart.</b> Two canals run straight into the pump top: no sleeves.</sub></td></tr></table>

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
| Printed parts | 6 | 5 |
| Frame volume (cm3) / mass (kg) | 446.0 / 1.19 | 461.6 / 1.23 |
| All prints, mass (kg) | 2.09 | 2.0 |
| Prints, JLC3DP-PCBWay ($) | 829-1173 | 794-1123 |
| Hardware ($) | 74-143 | 69-132 |
| Prints + plumbing ($) | 903-1316 | 863-1255 |
| Sleeves / sleeve O-rings | 10 / 20 | 8 / 16 |
| Bores to ream | 16 | 12 |
| Finishing (h) | 2.0-3.5 | 1.7-3.0 |
| Internal duct on supports | monoblock inlet, 26 mm | none |
| Plumbing dp at 5 L/min (kPa) | 25.5 | 16.15 |
| Flow, full load, 1500 rpm (L/min) | 4.42 | 4.79 |
| 4090 hot spot, full load (C) | 74.3 (71.2-78.8) | 73.9 (70.8-78.4) |
| CPU junction, full load (C) | 88.3 (85.3-92.9) | 88.2 (85.2-92.8) |
| Flow, gaming, 1500 rpm (L/min) | 4.42 | 4.79 |
| 4090 hot spot, gaming (C) | 66.1 (63.7-69.7) | 65.8 (63.4-69.4) |
| CPU junction, gaming (C) | 67.3 (65.0-70.9) | 67.3 (64.9-70.9) |
| Frame FEA, standing 1 g | 0.36 mm, 12 MPa, SF 19.5 | 0.39 mm, 12 MPa, SF 19.5 |
| Frame FEA, 1 g down + 1 g sideways | 1.67 mm, 24 MPa, SF 9.7 | 2.36 mm, 26 MPa, SF 8.7 |
| Frame FEA, lifted by the crown | 0.47 mm, 8 MPa, SF 29.7 | 0.68 mm, 9 MPa, SF 25.8 |
| Frame bounding box (mm) | 268 x 294 x 392 | 269 x 294 x 391 |
| Segments over JLC's 250 mm line | frame2_lower, frame2_upper | frame3_lower, frame3_upper |

**What it buys.** $40 to $61 less than V2 ($863-$1,255), one print fewer, two
sleeves and four bores fewer, nothing to cut out of a duct, and 16.15 kPa of plumbing
loss at 5 L/min instead of 25.5.

**What it does not.** Cooling barely moves: the extra flow is worth a few tenths of a degree, because the slim radiators'
air side, not the coolant flow, sets the coolant temperature. The CPU still sits at its limit at the synthetic full load.
The frame weighs about the same: the slimmer bones save metal, and the pump top puts about as much back. It is also
softer: the sideways load case bends it 2.36 mm against V2's
1.67 mm at the same mesh (1.25 mm voxels), with a safety factor on
yield of 8.7 or more in every case. Both segments are still over JLC3DP's 250 mm surcharge line, the board layout is
still representative, the power supply is still under MSI's 850 W minimum, and nothing has been pressure-tested.
A pump-top defect now scraps a frame segment instead of a small organ.

<table><tr><td width="33%" valign="top"><img src="docs/media/v3_heart.jpg" alt="Pump top in the frame. The DDC pump bolts to the upper segment." width="100%"><br><sub><b>Pump top in the frame.</b> The DDC pump bolts to the upper segment.</sub></td><td width="33%" valign="top"><img src="docs/media/v3_frame.jpg" alt="The V3 frame. Teardrop wet bones with a 2 mm wall." width="100%"><br><sub><b>The V3 frame.</b> Teardrop wet bones with a 2 mm wall.</sub></td><td width="33%" valign="top"><img src="docs/media/v3_ghost.jpg" alt="Marrow, V3. The frame as glass, the coolant lit." width="100%"><br><sub><b>Marrow, V3.</b> The frame as glass, the coolant lit.</sub></td></tr></table>

Print files: [`gpu_block_v3`](exports/print/gpu_block_v3.3mf), [`monoblock_v3`](exports/print/monoblock_v3.3mf),
[`frame3_lower`](exports/print/frame3_lower.3mf), [`frame3_upper`](exports/print/frame3_upper.3mf), with the V2 M.2 sink.
**Proposed next step:** make V3 the default build and re-price the kits from it, once someone has reviewed the fused
pump top against a real DDC pump's face and impeller. Neither the default build nor the shop is changed here.

## Kits

**Not on sale.** No orders or payments are being taken. Three made-to-order kits are drafted for when a printed
prototype has been built and pressure-tested; until then the files above are the way to build one.

| Kit | What it is | Estimated price | Prints + hardware + finishing |
|---|---|---|---|
| **Printed kit** | Everything printed for a MARROW V2: the two-piece manifold frame and the four organs, finished and pressure-tested, with the sleeves, O-rings and fittings that join them. | $2,019 | $1,173 + $113 + $210 |
| **Manifold frame** | The MARROW V2 frame on its own: two printed aluminium segments with the coolant canal inside, finished and pressure-tested. | $1,189 | $669 + $59 + $147 |
| **Organs** | The four printed aluminium organs of MARROW V2: 4090 block, CPU and VRM monoblock, pump top and M.2 sink, with the sleeves that dock them to the frame. | $839 | $504 + $54 + $63 |

Estimates: the PCBWay quote for the prints, the high hardware estimate and the finishing hours at $60/h, plus
35 %. The Shopify listings are in [`shop/`](shop) as a product import, every product a draft; see [`shop/README.md`](shop/README.md).

## V1: the first build

MARROW began with five 316L steel bones, four aluminium organs and a loop of five soft tubes and ten fittings. It is
still a complete design, and its files are still here. Everything from here down to [Before you order](#before-you-order)
is V1: the film, the 3D theatre, the skeleton and the loop model. The organs' cooling cores, and the simulations behind
them, carried over to V2 unchanged.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/vitals-dark.svg"><img src="docs/readme/vitals-light.svg" alt="V1: envelope 300 x 305 x 376 mm; 2.3 kg of printed steel; 4090 hot spot 73 C at full load; all nine prints 865 to 1278 US dollars" width="100%"></picture>

### Take it apart

<table><tr><td width="50%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/readme/assembly.gif" alt="Assembly. The exploded view closing up." width="100%"></a><br><sub><b>Assembly.</b> The exploded view closing up.</sub></td><td width="50%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/#film"><img src="docs/readme/turntable.gif" alt="Turntable. A rendered camera arc from the film." width="100%"></a><br><sub><b>Turntable.</b> A rendered camera arc from the film.</sub></td></tr></table>

<table><tr><td width="58%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/media/exploded.jpg" alt="Exploded. Five bones, four organs and the hardware they carry, pulled apart along the axes they assemble on." width="100%"></a><br><sub><b>Exploded.</b> Five bones, four organs and the hardware they carry, pulled apart along the axes they assemble on.</sub></td><td width="42%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/media/exploded_top.jpg" alt="From above. The power supply slides out of the pelvis to the left." width="100%"></a><br><sub><b>From above.</b> The power supply slides out of the pelvis to the left.</sub></td></tr></table>

#### The 3D theatre

The [theatre](https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html) is the same model in your browser: orbit it, pull every part out, select one for its mass,
size and print price, slide the fan speed and watch the coolant temperatures respond, follow the flow round the loop, or
look into the 4090 block cut through the die. There is a guided tour if you would rather watch.

<table><tr><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#exploded"><img src="docs/readme/theatre-exploded.jpg" alt="Exploded. Every part pulled out, named and selectable." width="100%"></a><br><sub><b>Exploded.</b> Every part pulled out, named and selectable.</sub></td><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#heat"><img src="docs/readme/theatre-heat.jpg" alt="Heat. Metal and coolant temperatures that follow the fan slider." width="100%"></a><br><sub><b>Heat.</b> Metal and coolant temperatures that follow the fan slider.</sub></td><td width="33%" valign="top"><a href="https://thisisformuchfun.github.io/METAL-PRINTED-SFF/theatre.html#inside"><img src="docs/readme/theatre-inside.jpg" alt="Inside. The 4090 block cut open, coloured by temperature." width="100%"></a><br><sub><b>Inside.</b> The 4090 block cut open, coloured by temperature.</sub></td></tr></table>

### Anatomy

<table><tr><td width="33%" valign="top"><img src="docs/media/frame.jpg" alt="The skeleton. Five 316L segments, nine bolts." width="100%"><br><sub><b>The skeleton.</b> Five 316L segments, nine bolts.</sub></td><td width="33%" valign="top"><img src="docs/media/organs.jpg" alt="The organs. Four AlSi10Mg prints, as they come off the plate." width="100%"><br><sub><b>The organs.</b> Four AlSi10Mg prints, as they come off the plate.</sub></td><td width="33%" valign="top"><img src="docs/media/cut_gpu.jpg" alt="Inside Organ I. Ports, slot nozzle, gyroid core, gallery." width="100%"><br><sub><b>Inside Organ I.</b> Ports, slot nozzle, gyroid core, gallery.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/board.jpg" alt="Organ II. CPU and VRM block with its tail to the M.2 sink." width="100%"><br><sub><b>Organ II.</b> CPU and VRM block with its tail to the M.2 sink.</sub></td><td width="33%" valign="top"><img src="docs/media/gpu.jpg" alt="Organ I. The 4090 under a gyroid skin." width="100%"><br><sub><b>Organ I.</b> The 4090 under a gyroid skin.</sub></td><td width="33%" valign="top"><img src="docs/media/heart.jpg" alt="Organ III. Pump top with a 41 mL atrium." width="100%"><br><sub><b>Organ III.</b> Pump top with a 41 mL atrium.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/rear.jpg" alt="Lungs. Ribs over two 240 mm radiators." width="100%"><br><sub><b>Lungs.</b> Ribs over two 240 mm radiators.</sub></td><td width="33%" valign="top"><img src="docs/media/side.jpg" alt="Side. The show plane leans back 25°." width="100%"><br><sub><b>Side.</b> The show plane leans back 25°.</sub></td><td width="33%" valign="top"><img src="docs/media/top.jpg" alt="Above. Everything reachable from the front." width="100%"><br><sub><b>Above.</b> Everything reachable from the front.</sub></td></tr><tr><td width="33%" valign="top"><img src="docs/media/macro_ports.jpg" alt="Port. G1/4, tapped after printing." width="100%"><br><sub><b>Port.</b> G1/4, tapped after printing.</sub></td><td width="33%" valign="top"><img src="docs/media/macro_knuckle.jpg" alt="Knuckle. Half-lap joint, two M5 bolts." width="100%"><br><sub><b>Knuckle.</b> Half-lap joint, two M5 bolts.</sub></td><td width="33%" valign="top"><img src="docs/media/macro_tube.jpg" alt="Blood. Ruby coolant in soft tube." width="100%"><br><sub><b>Blood.</b> Ruby coolant in soft tube.</sub></td></tr></table>

Films: [`docs/media/film.mp4`](docs/media/film.mp4) (84 s launch film) and [`docs/media/short.mp4`](docs/media/short.mp4)
(30 s engineering cut). The score is original and synthesised; it was checked by measurement only
(`media/score/QA.md`), nobody has listened to it.

### How V1 cools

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

### How close to the limits

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/margins-dark.svg"><img src="docs/readme/margins-light.svg" alt="Each quantity against its limit: 4090 hot spot, CPU junction, frame stress, longest printed part" width="100%"></picture>

**Frame** (`sim/fea`, 86,648 hex elements, 6.2 kg of hardware on a 2.33 kg frame):

<img src="docs/sim/sim_fea.png" alt="Von Mises stress in the frame for three load cases" width="100%">

| Load case | Peak deflection | Peak stress | Margin on 400 MPa yield |
|---|---|---|---|
| Standing, 1 g | 0.16 mm | 11 MPa | 37x |
| Standing, 1 g down + 1 g sideways | 1.37 mm | 27 MPa | 15x |
| Lifted by the crown, 1 g | 0.50 mm | 18 MPa | 22x |

### Nine prints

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
