"""V2: give an organ a hilum - one edge where its two vessels enter.

The organ's V1 port positions become closed "knots": the vertical bore still rises from the plenum or
gallery, but it turns into a duct that runs over the organ to a pair of reamed bores on one edge,
facing +y in the organ's own frame. A clear acrylic sleeve with an O-ring at each end joins each bore
to the frame terminal opposite it. Ducts carry a fin down to the body so they print without support,
and their bores use the same self-supporting teardrop section as the frame's canals.
"""
from __future__ import annotations

import numpy as np

from . import params as P
from . import sdf

V = P.V2


def duct_path(knot_xy, z_d, hil_xy, z_h):
    xk, yk = knot_xy
    xh, yf = hil_xy
    yb = yf - V["bore_depth"]                     # bore bottom
    if yb - yk < 22.0:                            # knot right behind its hilum: one straight run
        return sdf.polyline([(xk, yk, z_d), (xh, yb - 3.0, 0.5 * (z_d + z_h)), (xh, yb, z_h)], step=1.0, radius=4.0)
    return sdf.polyline([(xk, yk, z_d), (xh, yb - 12.0, z_d), (xh, yb - 2.0, z_h), (xh, yb, z_h)], step=1.0, radius=8.0)


def add_hilum(f, grid, ports, z_d, z_h, fin_floor=None, fin_keep=None):
    """ports: {name: dict(knot=(x, y), solid_z=z where the knot column starts, wet_z=z where its bore starts,
    hilum=(x, y_face))}.
    Adds knots, ducts, fins and hilum bosses (solids); returns the paths for cutting."""
    rb, rh = V["duct_bone_r"], V["hilum_r"]
    paths = {}
    for name, pt in ports.items():
        (xk, yk), (xh, yf) = pt["knot"], pt["hilum"]
        pl = duct_path((xk, yk), z_d, (xh, yf), z_h)
        paths[name] = pl
        # knot: a flat-bottomed column over the old port (starting on the roof, like the V1 boss), capped round
        z0 = pt["solid_z"]
        sdf.apply(f, grid, (xk - rb, yk - rb, z0), (xk + rb, yk + rb, z_d + rb),
                  lambda X, Y, Z, xk=xk, yk=yk, z0=z0: np.maximum(sdf.capsule(X, Y, Z, (xk, yk, z0 - rb), (xk, yk, z_d), rb), z0 - Z),
                  op="union", k=2.0)
        sdf.add_tube(f, grid, pl, rb, k=2.0)
        # fin under the duct, down to the body (prints without support, looks like a vein on a ridge)
        if fin_floor is not None:
            for a, b in zip(pl[:-1:3], pl[3::3]):
                lo = np.minimum(a, b) - [1.3, 1.3, 0]
                hi = np.maximum(a, b) + [1.3, 1.3, 0]
                lo[2] = fin_floor
                hi[2] = max(a[2], b[2])
                if fin_keep is not None and not fin_keep(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])):
                    continue
                sdf.add_capsule(f, grid, (a[0], a[1], fin_floor), (b[0], b[1], fin_floor), 1.2, k=0.0)
                sdf.apply(f, grid, lo, hi, lambda X, Y, Z, a=a, b=b: _fin(X, Y, Z, a, b, fin_floor), op="union", k=1.5)
        # hilum boss: round boss along +y, flat face at y_face
        y0 = yf - V["bore_depth"] - 7.0
        sdf.apply(f, grid, (xh - rh, y0, z_h - rh), (xh + rh, yf, z_h + rh),
                  lambda X, Y, Z, xh=xh, yf=yf, y0=y0: sdf.smax(sdf.capsule(X, Y, Z, (xh, y0, z_h), (xh, yf + rh, z_h), rh), Y - yf, 0.6),
                  op="union", k=2.5)
    return paths


def _fin(X, Y, Z, a, b, z0):
    """Vertical wall 2.4 mm thick under segment a-b, from z0 up to the segment."""
    ax, ay = a[0], a[1]
    dx, dy = b[0] - ax, b[1] - ay
    ll = dx * dx + dy * dy
    if ll < 1e-9:
        d2 = np.sqrt((X - ax) ** 2 + (Y - ay) ** 2)
    else:
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / ll, 0, 1)
        d2 = np.sqrt((X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2)
        ztop = a[2] + t * (b[2] - a[2])
        return np.maximum(d2 - 1.2, np.maximum(z0 - Z, Z - ztop)).astype(np.float32)
    return np.maximum(d2 - 1.2, np.maximum(z0 - Z, Z - a[2])).astype(np.float32)


def cut_hilum(f, grid, ports, paths, z_h):
    """Bores: knot riser, duct canal (teardrop, print +z up), reamed hilum bore (pilot)."""
    rd = V["duct_r"]
    rp = V["bore_pilot"] / 2
    for name, pt in ports.items():
        (xk, yk), (xh, yf) = pt["knot"], pt["hilum"]
        pl = paths[name]
        z_d = pl[0][2]
        sdf.apply(f, grid, (xk - rd - 0.6, yk - rd - 0.6, pt["wet_z"] - 1.0), (xk + rd + 0.6, yk + rd + 0.6, z_d + rd * 1.3),
                  lambda X, Y, Z, xk=xk, yk=yk, z0=pt["wet_z"]: sdf.cyl_z(X, Y, Z, (xk, yk), rd + 0.5, z0 - 1.0, z_d), op="cut")
        sdf.cut_canal(f, grid, pl[:-1], rd)
        yb = yf - V["bore_depth"]
        sdf.add_cyl(f, grid, (xh, yb - 0.5, z_h), (xh, yf + 2.0, z_h), rp, op="cut")


def ports_info(ports, z_h, frame):
    return {k: dict(face=(v["hilum"][0], v["hilum"][1], z_h), axis="+y", frame=frame,
                    bore=f"{V['bore_pilot']} printed, ream to {V['sleeve_od']} H8, {V['bore_depth']} deep") for k, v in ports.items()}
