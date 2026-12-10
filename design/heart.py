"""ORGAN IV - "the heart": printed top for a DDC-class pump with an integrated micro
reservoir (air trap + fill port), AlSi10Mg, monolithic.

Local HEART frame: origin at the centre of the pump's mating face, +z toward the viewer
(= SHOW e_n), x = SHOW e_x, y = SHOW e_s (up the slope). The pump motor hangs behind (z<0).

  volute      Ø42 x 11 chamber on the mating face, tangential discharge -> OUT port (+z)
  atrium      ~43 mL capsule reservoir above the volute, feeds the impeller eye axially
  IN port     on the back of the atrium (-z), return from radiator B
  FILL port   at the top of the atrium (+y), sits at the high point of the loop
"""
from __future__ import annotations

import json
import sys

import numpy as np

from . import params as P
from . import part, sdf

H = P.HEART
LT = P.LATTICE

VOL_R = H["volute_d"] / 2
VOL_H = H["volute_h"]
RES_R = 15.0
RES_A = (0.0, 9.0, 13.5 + RES_R)          # capsule axis start
RES_B = (0.0, 47.0, 13.5 + RES_R)
WALL = 2.2
OUT = (-21.5, -22.0)                       # discharge port (faces +z)
OUT_Z = 19.0
IN_BACK = (0.0, 47.0)                      # return port on the back of the atrium (faces -z)
FILL_Y = RES_B[1] + RES_R + WALL + 4.0     # top face of the fill boss
EARS = [(-37.0, -6.0), (-27.0, 55.0), (23.0, -39.5)]
EARS_V2 = [(-37.0, -6.0), (-13.0, 60.0), (23.0, -39.5)]   # ear B moves between the two back ports (onto the frame's heart pad)
HP = P.V2["heart_ports"]
DISCHARGE_V2 = [(-21.5, -(VOL_R - 3.4), 5.8), (-28.5, 4.0, 9.0), (-31.0, 31.0, 12.0), (HP["outlet"][0], HP["outlet"][1], 16.5)]
SCREW = [(-25.0, -25.0), (25.0, -25.0), (-25.0, 25.0), (25.0, 25.0)]


def build(h=0.25, verbose=True, v2=False):
    tm = part.Timer()
    grid = sdf.Grid((-45.0, -47.0, -1.0), (37.0, FILL_Y + 1.5, RES_A[2] + RES_R + WALL + 6.5), h)
    if verbose:
        print(f"heart grid {grid.shape} = {np.prod(grid.n) / 1e6:.1f} M voxels")
    x, y, z = grid.coords()

    # ---------------- outer body ----------------
    flange = sdf.smax(sdf.rect2(x, y, (-32, -32), (32, 32), r=9.0), np.maximum(-z, z - 6.0), 1.2)
    housing = sdf.smax(sdf.circle2(x, y, (0, 0), VOL_R + 4.0), np.maximum(-z, z - (VOL_H + 3.2)), 2.0)
    res = sdf.capsule(x, y, z, RES_A, RES_B, RES_R + WALL)
    f = sdf.smin(sdf.smin(flange, housing, 5.0), res, 7.0)
    f = np.maximum(f, -z)                                       # flat mating face
    del flange, housing, res
    ears = EARS_V2 if v2 else EARS
    # ears for the frame
    for (ex, ey) in ears:
        sdf.add_capsule(f, grid, (ex * 0.55, ey * 0.55, 3.0), (ex, ey, 3.0), 5.2, 5.0, k=4.0)
    f = np.maximum(f, -z)
    # port bosses
    rs = P.LOOP["port_seat_d"] / 2
    if v2:
        # outlet: a duct from the volute's discharge up the left side to a second back port; both back
        # ports end on one face plane, facing the frame's heart pad
        rh = P.V2["hilum_r"]
        zf = HP["face_z"]
        dpl = sdf.polyline(DISCHARGE_V2, step=1.0, radius=8.0)
        sdf.add_tube(f, grid, dpl, P.V2["duct_bone_r"], k=3.0)
        xo, yo = HP["outlet"]
        sdf.apply(f, grid, (xo - rh, yo - rh, zf), (xo + rh, yo + rh, 22.0),
                  lambda X, Y, Z: sdf.smax(sdf.circle2(X, Y, (xo, yo), rh), np.maximum(zf - Z, Z - 22.0), 0.8), op="union", k=3.0)
    else:
        sdf.apply(f, grid, (OUT[0] - rs, OUT[1] - rs, 0), (OUT[0] + rs, OUT[1] + rs, OUT_Z),
                  lambda X, Y, Z: sdf.smax(sdf.circle2(X, Y, OUT, rs), np.maximum(-Z, Z - OUT_Z), 0.8), op="union", k=3.0)
    zb = HP["face_z"] if v2 else RES_A[2] - RES_R - WALL - 2.0   # back boss bottom face
    pin = HP["inlet"] if v2 else IN_BACK
    sdf.apply(f, grid, (pin[0] - rs, pin[1] - rs, zb), (pin[0] + rs, pin[1] + rs, RES_A[2]),
              lambda X, Y, Z: sdf.smax(sdf.circle2(X, Y, pin, rs), np.maximum(zb - Z, Z - RES_A[2]), 0.8), op="union", k=3.0)
    fa, fb = (0.0, RES_B[1], RES_B[2]), (0.0, FILL_Y, RES_B[2])
    sdf.apply(f, grid, (-rs, RES_B[1], RES_B[2] - rs), (rs, FILL_Y, RES_B[2] + rs),
              lambda X, Y, Z: sdf.cylinder(X, Y, Z, fa, fb, rs), op="union", k=3.0)
    tm("outer body")

    # ---------------- bone skin on the atrium ----------------
    sk = grid.box((-30, -6, 13.0), (30, FILL_Y - 5.0, 60.0))
    xk, yk, zk = grid.coords(sk)
    r_res = sdf.capsule(xk, yk, zk, RES_A, RES_B, RES_R + WALL)
    t_skin = 4.6 * (P.V2["skin_scale"] if v2 else 1.0) + (1.2 if v2 else 0.0)   # 4.6 mm in V1; V2 (lean) about half
    env = np.maximum(r_res - t_skin, -(r_res + 0.6))            # skin shell
    env = np.maximum(env, 16.0 - zk)                            # front + sides only
    net = sdf.gyroid_network(grid, sk, LT["skin_cell"] * 0.82, bias=0.56, phase=(0.3, 1.2, 2.2), warp_amp=1.2, warp_len=29.0)
    skin = sdf.smax(net, env, 0.9) if (not v2 or P.V2["skin_scale"] > 0) else np.full_like(env, 50.0)
    skin = np.maximum(skin, -(sdf.cylinder(xk, yk, zk, fa, fb, rs + 2.5)))
    f[sk] = sdf.smin(f[sk], skin, 0.9)
    del net, env, skin
    tm("bone skin")

    # ---------------- wet volumes ----------------
    # volute, open to the pump
    sdf.apply(f, grid, (-VOL_R, -VOL_R, -2), (VOL_R, VOL_R, VOL_H),
              lambda X, Y, Z: sdf.smax(sdf.circle2(X, Y, (0, 0), VOL_R), Z - VOL_H, 2.5), op="cut")
    # atrium
    sdf.apply(f, grid, (-RES_R, RES_A[1] - RES_R, RES_A[2] - RES_R), (RES_R, RES_B[1] + RES_R, RES_A[2] + RES_R),
              lambda X, Y, Z: sdf.capsule(X, Y, Z, RES_A, RES_B, RES_R), op="cut")
    # eye: atrium -> impeller centre
    sdf.add_cyl(f, grid, (0, 0, VOL_H - 1.0), (0, 6.0, RES_A[2] - RES_R + 4.0), 5.0, op="cut")
    # discharge: tangential run along the bottom of the volute, then up to the port
    sdf.add_capsule(f, grid, (4.0, -(VOL_R - 4.6), 5.6), (OUT[0], -(VOL_R - 3.4), 5.8), 4.4, op="cut")
    tap = P.LOOP["port_tap"] / 2
    if v2:
        rp = P.V2["bore_pilot"] / 2
        sdf.cut_canal(f, grid, sdf.polyline(DISCHARGE_V2, step=1.0, radius=8.0), P.V2["duct_r"])
        xo, yo = HP["outlet"]
        sdf.add_cyl(f, grid, (xo, yo, zb - 3), (xo, yo, zb + P.V2["bore_depth"] + 1.5), rp, op="cut")
        sdf.add_cyl(f, grid, (pin[0], pin[1], zb - 3), (pin[0], pin[1], RES_A[2] - RES_R + 3.0), rp, op="cut")
    else:
        sdf.add_capsule(f, grid, (OUT[0], -(VOL_R - 3.4), 5.8), (OUT[0], OUT[1], 9.5), 4.4, op="cut")
        sdf.add_cyl(f, grid, (OUT[0], OUT[1], 8.5), (OUT[0], OUT[1], OUT_Z + 3), tap, op="cut")
        sdf.add_cyl(f, grid, (IN_BACK[0], IN_BACK[1], zb - 3), (IN_BACK[0], IN_BACK[1], RES_A[2] - RES_R + 3.0), tap, op="cut")
    sdf.add_cyl(f, grid, (0, RES_B[1] + RES_R - 3.0, RES_B[2]), (0, FILL_Y + 3, RES_B[2]), tap, op="cut")
    # anti-vortex vane across the atrium floor
    sdf.add_box(f, grid, (-0.6, 2.0, RES_A[2] - RES_R - 0.5), (0.6, 30.0, RES_A[2] - 2.0), r=0.0)
    sdf.add_cyl(f, grid, (0, 0, VOL_H - 1.0), (0, 6.0, RES_A[2] - RES_R + 4.0), 3.6, op="cut")
    tm("wet volumes")

    # ---------------- seals + fasteners ----------------
    sdf.apply(f, grid, (-27, -27, -1), (27, 27, 2.2),
              lambda X, Y, Z: np.maximum(np.abs(sdf.circle2(X, Y, (0, 0), 24.3)) - 1.15, Z - 1.9), op="cut")   # O-ring groove
    for (sx, sy) in SCREW:
        sdf.add_cyl(f, grid, (sx, sy, -2), (sx, sy, 5.0), 1.65, op="cut")                                    # M4 pilot
    for (ex, ey) in ears:
        sdf.add_cyl(f, grid, (ex, ey, -2), (ex, ey, 12), 2.15, op="cut")
    removed = sdf.keep_largest_solid(f, h)
    wet_ml = float(((sdf.capsule(x, y, z, RES_A, RES_B, RES_R) < 0)).sum()) * h ** 3 / 1000.0
    info = dict(reservoir_ml=round(wet_ml, 1), islands_removed_voxels=removed,
                ports=(dict(out=(OUT[0], OUT[1], OUT_Z), inlet_back=(IN_BACK[0], IN_BACK[1], zb), fill=(0.0, FILL_Y, RES_B[2])) if not v2 else
                       dict(outlet=(HP["outlet"][0], HP["outlet"][1], zb), inlet=(pin[0], pin[1], zb), fill=(0.0, FILL_Y, RES_B[2]), faces="-z")),
                ears=ears, screws=SCREW)
    if v2:
        info.update(wet_check(f, grid))
    tm("clean-up")
    return f, grid, info


# ----------------------------------------------------------------------------
# V3: the heart printed as part of the upper frame segment
# ----------------------------------------------------------------------------
# The frame prints upright (world Z up), so in the heart's own frame "up" is e_s cos(tilt) + e_n sin(tilt).
UP_FUSED = (0.0, float(np.cos(np.radians(P.TILT))), float(np.sin(np.radians(P.TILT))))
VOL_ALPHA = float(np.arcsin(np.cos(np.radians(45.0)) / np.cos(np.radians(P.TILT))))   # 51.3 degrees
VOL_ROOF_Y = 1.25 * VOL_R


def _cone_roof(X, Y, Z, c, r, u):
    """The 3-D teardrop cap over a sphere (centre c, radius r): a 45-degree cone along u, tangent to it."""
    a = np.asarray(c, float) + np.asarray(u, float) * r * np.sqrt(2.0)
    vx, vy, vz = X - a[0], Y - a[1], Z - a[2]
    hh = -(vx * u[0] + vy * u[1] + vz * u[2])                         # depth below the apex
    q = np.sqrt(np.maximum(vx * vx + vy * vy + vz * vz - hh * hh, 0.0))
    return np.maximum((q - hh) / np.sqrt(2.0), hh - r / np.sqrt(2.0)).astype(np.float32)


def fused_fields(h=0.5):
    """V3 pump top, in the heart's own frame, as two fields for the frame generator to place:
         solid  the body (pump flange and housing, atrium shell with its 45-degree roof cone, fill boss,
                two lugs where the frame's struts meet it); no ports, no ears, no hilum
         cav    everything cut out of it: volute (with a teardrop roof toward the print direction), eye,
                tangential discharge (teardrop), atrium (with its cone), fill port, O-ring groove, M4 pilots
       The frame unions `solid` with its bones, cuts its canals (H ends in the atrium floor, P starts in the
       discharge), then cuts `cav`. The canals' own bores are the frame's; nothing here faces a sleeve."""
    u = UP_FUSED
    top = RES_B[2] + RES_R + WALL + 1.0
    grid = sdf.Grid((-46.0, -48.0, -1.0), (38.0, RES_B[1] + (RES_R + WALL) * np.sqrt(2.0) * u[1] + 6.0, top + 12.0), h)
    x, y, z = grid.coords()
    flange = sdf.smax(sdf.rect2(x, y, (-32, -32), (32, 32), r=9.0), np.maximum(-z, z - 6.0), 1.2)
    ro = VOL_R + 4.0                             # the housing carries the volute's roof too (4 mm wall)
    hplan = np.minimum(sdf.circle2(x, y, (0, 0), ro),
                       np.maximum((np.abs(x) + y - ro * np.sqrt(2.0)) / np.sqrt(2.0), y - (1.38 * VOL_R + 4.0)))
    housing = sdf.smax(hplan, np.maximum(-z, z - (VOL_H + 3.2)), 2.0)
    del hplan
    res = np.minimum(sdf.capsule(x, y, z, RES_A, RES_B, RES_R + WALL), _cone_roof(x, y, z, RES_B, RES_R + WALL, u))
    solid = sdf.smin(sdf.smin(flange, housing, 5.0), res, 7.0)
    del flange, housing, res
    rs = P.LOOP["port_seat_d"] / 2
    fa, fb = (0.0, RES_B[1], RES_B[2]), (0.0, FILL_Y, RES_B[2])
    sdf.apply(solid, grid, (-rs, RES_B[1], RES_B[2] - rs), (rs, FILL_Y, RES_B[2] + rs),
              lambda X, Y, Z: sdf.cylinder(X, Y, Z, fa, fb, rs), op="union", k=3.0)
    for (ex, ey) in EARS_V2[:2]:                 # lugs where the thoracic rib and the heart pad strut meet the body
        sdf.add_capsule(solid, grid, (ex * 0.55, ey * 0.55, 3.0), (ex, ey, 3.0), 5.2, 5.0, k=4.0)
    solid = np.maximum(solid, -z)                # flat mating face for the pump
    cav = grid.new()
    vol = lambda X, Y, Z: sdf.smax(sdf.circle2(X, Y, (0, 0), VOL_R), Z - VOL_H, 2.5)
    # volute: in its own plane "up" is +y, and the plane leans back by the tilt, so a roof line whose in-plane
    # normal is ALPHA from +x prints at exactly 45 degrees. The roof starts 3 mm above the pump face: below
    # that the rim stays round, inside the pump's O-ring (the groove is 1.9 deep, so 1.1 mm of metal is left
    # between it and the roof pocket). Cut flat where the bridge is 1.6 mm wide.
    ca, sa = np.cos(VOL_ALPHA), np.sin(VOL_ALPHA)
    vroof = lambda X, Y, Z: np.maximum(np.maximum((np.abs(X) * ca + Y * sa - VOL_R), Y - VOL_ROOF_Y),
                                       np.maximum(np.maximum(Z - VOL_H, 3.0 - Z), -Y))
    sdf.apply(cav, grid, (-VOL_R, -VOL_R, -2), (VOL_R, VOL_ROOF_Y + 1.0, VOL_H), lambda X, Y, Z: np.minimum(vol(X, Y, Z), vroof(X, Y, Z)),
              op="union")
    sdf.apply(cav, grid, (-RES_R, RES_A[1] - RES_R, RES_A[2] - RES_R), (RES_R, RES_B[1] + 2 * RES_R, RES_A[2] + 2 * RES_R),
              lambda X, Y, Z: np.minimum(sdf.capsule(X, Y, Z, RES_A, RES_B, RES_R), _cone_roof(X, Y, Z, RES_B, RES_R, u)), op="union")
    sdf.add_cyl(cav, grid, (0, 0, VOL_H - 1.0), (0, 6.0, RES_A[2] - RES_R + 4.0), 5.0)                      # eye
    dpl = np.array([(4.0, -(VOL_R - 4.6), 5.6), (-21.5, -(VOL_R - 3.4), 5.8)])
    sdf._chain(cav, grid, dpl, lambda X, Y, Z, a, b: sdf.canal(X, Y, Z, a, b, 4.4, u, 1.2), 4.4 * 1.6, "union")  # discharge
    tap = P.LOOP["port_tap"] / 2
    sdf.add_cyl(cav, grid, (0, RES_B[1] + RES_R - 3.0, RES_B[2]), (0, FILL_Y + 3, RES_B[2]), tap)          # fill port (G1/4)
    sdf.apply(cav, grid, (-27, -27, -1), (27, 27, 2.2),
              lambda X, Y, Z: np.maximum(np.abs(sdf.circle2(X, Y, (0, 0), 24.3)) - 1.15, Z - 1.9), op="union")   # O-ring groove
    for (sx, sy) in SCREW:
        sdf.add_cyl(cav, grid, (sx, sy, -2), (sx, sy, 5.0), 1.65)                                            # M4 pilots
    # anti-vortex vane: solid, standing on the atrium floor (taken out of the cavity)
    sdf.add_box(cav, grid, (-0.6, 2.0, RES_A[2] - RES_R - 0.5), (0.6, 30.0, RES_A[2] - 2.0), op="cut")
    sdf.add_cyl(cav, grid, (0, 0, VOL_H - 1.0), (0, 6.0, RES_A[2] - RES_R + 4.0), 3.6)
    info = dict(fill=(0.0, FILL_Y, RES_B[2]), fill_dir=(0.0, 1.0, 0.0), pump_face_r=26.0, screws=SCREW,
                pump_footprint=(31.5, 31.5), atrium_ml=round(float((sdf.capsule(x, y, z, RES_A, RES_B, RES_R) < 0).sum()) * h ** 3 / 1000.0, 1))
    return grid, solid, cav, info


def wet_check(f, grid):
    """Inlet bore -> atrium -> eye -> volute -> discharge -> outlet bore, with the pump face closed."""
    from scipy import ndimage as ndi
    h = grid.h
    x, y, z = grid.coords()
    void = (f >= 0) & ~((z < 0.6) & (sdf.circle2(x, y, (0, 0), 26.0) < 0))        # the pump closes the volute
    zf = HP["face_z"]
    for k in ("inlet", "outlet"):
        void &= ~((sdf.circle2(x, y, HP[k], 8.0) < 0) & (z < zf + 0.6))              # cap the two back faces
    void &= ~((sdf.circle2(x, z, (0.0, RES_B[2]), 8.0) < 0) & (y > FILL_Y - 0.6))     # and the fill port
    lab, n = ndi.label(void)
    idx = lambda p: tuple(int(round((p[i] - grid.lo[i]) / h)) for i in range(3))
    li = lab[idx((HP["inlet"][0], HP["inlet"][1], zf + 3.0))]
    lo_ = lab[idx((HP["outlet"][0], HP["outlet"][1], zf + 3.0))]
    outside = lab[0, 0, -1]
    return dict(inlet_outlet_connected=bool(li == lo_ and li not in (0, outside)), wet_leaks_to_outside=bool(li == outside),
                wet_volume_ml=float((lab == li).sum()) * h ** 3 / 1000.0)


def main(h=0.25, do_export=True, v2=False):
    f, grid, info = build(h=h, v2=v2)
    print(json.dumps(info, indent=1))
    if do_export:
        meta = part.export_part("heart_v2" if v2 else "heart", f, grid, "AlSi10Mg", "heart", extra=dict(checks=info),
                                print_faces=500_000, web_faces=90_000, hero_faces=2_000_000)
        print(json.dumps(meta, indent=1))
    return f, grid, info


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    hh = float(args[0]) if args else 0.25
    main(h=hh, do_export=("--noexport" not in sys.argv), v2=("--v2" in sys.argv))
