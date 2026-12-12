# design/

Parametric source of truth for MARROW. `params.py` holds every dimension (mm) and
writes `layout.json`, which the CAD generators, the simulations, the Blender scene
and the website all read.

The manifold generations share one set of modules (`canals.py`, `hilum.py`, `frame2.py`, the organ generators).
They read `params.WET`: V2 by default, V3 with `--v3` on the command line or `MARROW_GEN=v3` in the environment.
V3 is the "fused heart, lean bones" proposal; see [`V3.md`](V3.md) for the directions weighed and the results.
