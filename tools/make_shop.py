"""Shopify product drafts for MARROW V2, built from the cost model so the prices follow the parts:

    /opt/venv/bin/python tools/make_shop.py

    shop/products.csv   Shopify product import (Products > Import), every product as a DRAFT
    shop/products.json  the same products and their cost breakdown, read by the README and the website's shop section

Suggested price = (PCBWay quote for the parts + hardware at the high estimate + finishing hours at LABOUR_RATE)
x (1 + MARGIN), rounded up to the next $10 less $1. These are starting points for the store owner, not quotes.
"""
from __future__ import annotations

import csv
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
COST = ROOT / "sim" / "out" / "v2" / "cost.json"
OUT = ROOT / "shop"
PAGES = "https://thisisformuchfun.github.io/METAL-PRINTED-SFF"
REPO = "https://github.com/thisisformuchfun/METAL-PRINTED-SFF"

LABOUR_RATE = 60.0      # USD per hour of reaming, lapping, flushing and pressure testing
MARGIN = 0.35           # on top of the cost at the higher quote
VENDOR = "MARROW"

STATUS = ("<p><strong>Made to order, from an untested design.</strong> MARROW is a design study: no unit has been printed, "
          "assembled or tested yet, and every temperature, pressure and stress figure on the project pages comes from "
          "simulation. The first kits will be the first prints. Lead time and the final price are confirmed with you "
          "before anything is printed.</p>")
FILES = (f'<p>The print files, the parametric source and the simulations are free in the <a href="{REPO}">project '
         f'repository</a>. Buy a kit if you would rather not deal with the print shop and the finishing.</p>')
NOT_INCLUDED = ("<p><strong>Not included:</strong> motherboard, CPU, RTX 4090, power supply, pump (DDC-class), "
                "radiators (2 x 240 mm slim, aluminium), fans, PCIe riser and coolant (use an aluminium-safe "
                "inhibited coolant).</p>")


def price(cost):
    return math.ceil(cost * (1 + MARGIN) / 10.0) * 10 - 1


def kind(item):
    i = item.lower()
    if "reamer" in i:
        return None                                   # a workshop tool, used in the finishing, not shipped
    if "flange" in i or "m5" in i or "radiator ports" in i:
        return "frame"
    return "organs"                                   # sleeves and their O-rings: the organs' hilums


def main():
    c = json.loads(COST.read_text())
    b = c["builds"]["v2_alu"]
    parts = {p["part"]: p for p in b["parts"]}
    frame = [k for k in parts if k.startswith("frame2_")]
    organs = [k for k in parts if not k.startswith("frame2_")]
    hw = {"frame": [], "organs": []}
    for h in b["hardware"]:
        k = kind(h["item"])
        if k:
            hw[k].append(h)
    hrs = b["labour"]["hours"][1]
    labour = {"frame": 0.7 * hrs, "organs": 0.3 * hrs}   # the frame has most of the bores, all the flanges and the canals

    def build(keys, hwk):
        pr = sum(parts[k]["pcbway"] for k in keys)
        hwc = sum(h["high"] for g in hwk for h in hw[g])
        lab = sum(labour[g] for g in hwk) * LABOUR_RATE
        grams = sum(parts[k]["mass_g"] for k in keys) + 40 * len(hwk)
        cost = pr + hwc + lab
        return dict(print_usd=round(pr, 2), hardware_usd=round(hwc, 2), labour_usd=round(lab, 2), cost_usd=round(cost, 2),
                    price_usd=price(cost), grams=int(round(grams)))

    fm = sum(parts[k]["mass_g"] for k in frame)
    img = lambda f: f"{PAGES}/media/{f}"
    products = [
        dict(handle="marrow-v2-printed-kit", title="MARROW V2 · Printed kit",
             type="PC case kit", tags="MARROW, V2, small form factor, mini-ITX, AM5, RTX 4090, water cooling, metal 3D printing",
             summary="Everything printed for a MARROW V2: the two-piece manifold frame and the four organs, finished and "
                     "pressure-tested, with the sleeves, O-rings and fittings that join them.",
             body=[
                 "<p>An open small-form-factor chassis for a mini-ITX AM5 board and an RTX 4090, in which the frame is the "
                 "plumbing. One coolant canal runs inside the printed aluminium frame; the 4090 block, the CPU and VRM "
                 "block and the pump top plug straight into it through short sleeves. No tubes, one metal in the loop.</p>",
                 "<p><strong>In the box:</strong></p><ul>"
                 f"<li>Manifold frame, two AlSi10Mg segments ({fm / 1000:.2f} kg), canals cleared, flushed and pressure-tested</li>"
                 "<li>Organ I: full-cover block for the RTX 4090 SUPRIM LIQUID (PCB MS-V510)</li>"
                 "<li>Organ II: CPU and VRM monoblock for AM5</li>"
                 "<li>Organ III: pump top with a 41 mL reservoir, for a DDC-class pump</li>"
                 "<li>Organ IV: M.2 and chipset sink</li>"
                 "<li>Sleeves, O-rings, radiator fittings and flange screws</li></ul>",
                 "<p>All bores reamed to 12 mm H8, flange faces and contact pads lapped.</p>",
                 NOT_INCLUDED, STATUS, FILES],
             parts=frame + organs, hw=["frame", "organs"],
             images=[("v2_hero.jpg", "MARROW V2 from the front left: the board and an RTX 4090 on a tilted plane, with no tubes"),
                     ("v2_ghost.jpg", "The V2 frame drawn as glass, with the coolant inside it lit red"),
                     ("v2_exploded.jpg", "V2 pulled apart: organs off their hilums, radiators off the aorta, the two frame segments apart"),
                     ("v2_hilum.jpg", "Close-up: two clear sleeves join the 4090 block to the frame"),
                     ("organs_v2.jpg", "The four V2 organs laid out")]),
        dict(handle="marrow-v2-manifold-frame", title="MARROW V2 · Manifold frame",
             type="PC case frame", tags="MARROW, V2, frame, manifold, AlSi10Mg, metal 3D printing",
             summary="The MARROW V2 frame on its own: two printed aluminium segments with the coolant canal inside, "
                     "finished and pressure-tested.",
             body=[
                 "<p>The skeleton of MARROW V2, and its plumbing: a 10 mm canal runs down the front spine, through the keel, up "
                 "the rear spine, behind the radiators and over the crown. The organs and both radiators plug into it.</p>",
                 "<p><strong>In the box:</strong></p><ul>"
                 f"<li>Two AlSi10Mg segments, {fm / 1000:.2f} kg together, joined at two O-ring flanges</li>"
                 "<li>Ten terminal bores reamed to 12 mm H8, flange faces lapped, drain tapped</li>"
                 "<li>Canals cleared of powder, flushed, inspected and pressure-tested</li>"
                 "<li>Flange O-rings and screws, four G1/4 radiator fittings</li></ul>",
                 "<p>You need the four V2 organs as well (sold separately, or print them from the free files).</p>",
                 NOT_INCLUDED, STATUS, FILES],
             parts=frame, hw=["frame"],
             images=[("v2_frame.jpg", "The bare V2 frame: two printed aluminium segments"),
                     ("v2_ghost.jpg", "The V2 frame drawn as glass, with the coolant inside it lit red"),
                     ("v2_ghost_rear.jpg", "From behind: down the front spine, through the keel, up the rear spine, over the crown"),
                     ("v2_vertebra.jpg", "A vertebra: two frame segments meet on a flange, sealed by an O-ring")]),
        dict(handle="marrow-v2-organs", title="MARROW V2 · Organs",
             type="Water cooling blocks", tags="MARROW, V2, water block, RTX 4090, AM5, monoblock, pump top, AlSi10Mg",
             summary="The four printed aluminium organs of MARROW V2: 4090 block, CPU and VRM monoblock, pump top and "
                     "M.2 sink, with the sleeves that dock them to the frame.",
             body=[
                 "<p>Each cold plate is a single aluminium print with a sheet-gyroid core. In V2 the coolant leaves each organ "
                 "at one edge, its hilum, through two reamed bores that take short acrylic sleeves into the frame.</p>",
                 "<p><strong>In the box:</strong></p><ul>"
                 "<li>Organ I: full-cover block for the RTX 4090 SUPRIM LIQUID (PCB MS-V510)</li>"
                 "<li>Organ II: CPU and VRM monoblock for AM5</li>"
                 "<li>Organ III: pump top with a 41 mL reservoir, for a DDC-class pump</li>"
                 "<li>Organ IV: M.2 and chipset sink</li>"
                 "<li>Sleeves and O-rings; bores reamed, contact pads lapped, each block leak-tested</li></ul>",
                 "<p><strong>Check your hardware first.</strong> The monoblock is drawn on a representative AM5 mini-ITX VRM "
                 "layout and the 4090 block on measured PCB photographs. We confirm your board and card before printing.</p>",
                 NOT_INCLUDED, STATUS, FILES],
             parts=organs, hw=["organs"],
             images=[("organs_v2.jpg", "The four V2 organs laid out"),
                     ("v2_hilum.jpg", "Close-up: two clear sleeves join the 4090 block to the frame"),
                     ("v2_hero.jpg", "MARROW V2 assembled")]),
    ]

    cols = ["Handle", "Title", "Body (HTML)", "Vendor", "Product Category", "Type", "Tags", "Published",
            "Option1 Name", "Option1 Value", "Variant SKU", "Variant Grams", "Variant Inventory Tracker",
            "Variant Inventory Qty", "Variant Inventory Policy", "Variant Fulfillment Service", "Variant Price",
            "Variant Compare At Price", "Variant Requires Shipping", "Variant Taxable", "Image Src", "Image Position",
            "Image Alt Text", "Gift Card", "SEO Title", "SEO Description", "Variant Weight Unit", "Cost per item", "Status"]
    OUT.mkdir(exist_ok=True)
    rows, site = [], []
    for p in products:
        m = build(p["parts"], p["hw"])
        p.update(m)
        body = "".join(p["body"])
        first = {k: "" for k in cols}
        first.update({"Handle": p["handle"], "Title": p["title"], "Body (HTML)": body, "Vendor": VENDOR, "Type": p["type"],
                      "Tags": p["tags"], "Published": "FALSE", "Option1 Name": "Title", "Option1 Value": "Default Title",
                      "Variant SKU": p["handle"].upper().replace("-", "_"), "Variant Grams": m["grams"],
                      "Variant Inventory Tracker": "", "Variant Inventory Qty": "", "Variant Inventory Policy": "continue",
                      "Variant Fulfillment Service": "manual", "Variant Price": f"{m['price_usd']:.2f}",
                      "Variant Requires Shipping": "TRUE", "Variant Taxable": "TRUE", "Gift Card": "FALSE",
                      "SEO Title": p["title"], "SEO Description": p["summary"][:320], "Variant Weight Unit": "kg",
                      "Cost per item": f"{m['cost_usd']:.2f}", "Status": "draft"})
        for i, (f, alt) in enumerate(p["images"], start=1):
            r = first if i == 1 else {k: "" for k in cols} | {"Handle": p["handle"]}
            r.update({"Image Src": img(f), "Image Position": i, "Image Alt Text": alt})
            rows.append(r)
        site.append(dict(handle=p["handle"], title=p["title"], summary=p["summary"], price_usd=m["price_usd"],
                         cost_usd=m["cost_usd"], print_usd=m["print_usd"], hardware_usd=m["hardware_usd"],
                         labour_usd=m["labour_usd"], grams=m["grams"], image=p["images"][0][0], alt=p["images"][0][1]))
    with open(OUT / "products.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    (OUT / "products.json").write_text(json.dumps(dict(labour_rate=LABOUR_RATE, margin=MARGIN, products=site), indent=1))
    for s in site:
        print(f"{s['title']:32s} cost ${s['cost_usd']:8.2f} (print {s['print_usd']:.0f}, hw {s['hardware_usd']:.0f}, "
              f"labour {s['labour_usd']:.0f})  -> suggested ${s['price_usd']}")


if __name__ == "__main__":
    main()
