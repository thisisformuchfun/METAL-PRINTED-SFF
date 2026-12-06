# Shop: MARROW V2 kits for Shopify

Three made-to-order kits, drafted as Shopify products. **Nothing here is on sale.** Every product imports as a
**draft**, so nothing appears in the store until someone publishes it. MARROW has not been printed or tested yet. Keep the
products as drafts until a printed prototype has been built, pressure-tested and measured.

| Kit | Handle | What it is |
|---|---|---|
| Printed kit | `marrow-v2-printed-kit` | Both frame segments and all four organs, finished and pressure-tested, with the sleeves, O-rings, radiator fittings and flange screws |
| Manifold frame | `marrow-v2-manifold-frame` | The two frame segments, finished and pressure-tested, with flange O-rings, screws and radiator fittings |
| Organs | `marrow-v2-organs` | The 4090 block, CPU + VRM monoblock, pump top and M.2 sink, finished and leak-tested, with sleeves and O-rings |

The prices and costs are in `products.json`, and the website's shop section reads the same numbers.

## Import into Shopify

1. Wait until the pull request that adds this folder has merged and GitHub Pages has updated. The product images
   are fetched from the project site (`https://thisisformuchfun.github.io/METAL-PRINTED-SFF/media/...`) at import time.
2. In Shopify admin: **Products**, **Import**, choose `products.csv`. Leave "Overwrite products with matching handles" off
   the first time.
3. Every product arrives with status **draft** and is not published to any sales channel. Review the copy, set your
   own prices, shipping profile and tax settings, then publish when you are ready to take orders.

Each product has one variant. Inventory is not tracked, so a made-to-order kit can always be ordered once it is published.
The variant's cost is filled in, so Shopify can show the margin.

## How the prices are worked out

`tools/make_shop.py` builds both files from the cost model (`sim/v2/cost.py`):

    suggested price = (PCBWay quote for the parts + hardware, high estimate + finishing hours x $60/h) x 1.35,
                      rounded up to the next $10 less $1

- **Prints.** The higher of the two automated quotes (PCBWay), scaled by volume. JLC3DP is cheaper but adds a
  surcharge above 250 mm, which both frame segments are over.
- **Hardware.** Retail estimates for sleeves, O-rings, fittings and screws. The reamer is a workshop tool and is left out.
- **Finishing.** Reaming 16 bores, lapping the flange faces and contact pads, flushing the canals, and pressure testing:
  3.5 hours at the top of the estimate. 70 % of it is booked to the frame and 30 % to the organs.
- **Not included.** Shipping, payment fees, packaging, the JLC3DP surcharge, failed prints and your time answering
  questions. Set the rate and margin at the top of `tools/make_shop.py` and rerun it:

      /opt/venv/bin/python tools/make_shop.py

## What the copy says, and why

The descriptions state that MARROW is an untested design, that every figure on the project pages is simulated, and
that the first kits will be the first prints. They say what is not in the box (the PC parts, pump, radiators, fans,
riser and coolant), and that the files are free in the repository. Keep those lines if you edit the copy. Selling a
water-cooling part with only simulated figures behind it, without saying so, would mislead buyers.
