"""MARROW V2 - the coolant canal network inside the skeleton.

One loop, five runs. Coolant flows DOWN the front spine and UP the rear spine (this is the only
direction in which each organ's take-off and return branches leave the spine without crossing):

    crown -> [M] -> CPU+VRM monoblock -> [H] -> heart (pump) -> [P] -> 4090 block -> [K] ->
    keel -> rear spine -> radiator B -> [R] -> radiator A -> [M] -> crown

  run   from                      to                        through
  K     4090 hilum, outlet        radiator B, lower port     front spine low, keel, rear spine, bottom rib, aorta
  R     radiator B, upper port    radiator A, lower port     aorta (link)
  M     radiator A, upper port    monoblock hilum, inlet     aorta top, top rib, rear spine top, crown, spine head
  H     monoblock hilum, outlet   heart, inlet               spine top, upper front spine
  P     heart, outlet             4090 hilum, inlet          front spine middle

Every run is a list of WORLD control points (mm); the CAD smooths them into a dense polyline and
uses the same curve for the bone (outer) and the canal (inner), so the hydraulic model reads the
exact geometry that gets printed. Each end is a terminal: a reamed bore facing an organ's port.

V3 (params.WET["heart_fused"]): the pump top is part of the upper frame segment, so the two heart ends
are not terminals but junctions inside it. H runs straight into the bottom of the atrium, and P starts in
the volute's tangential discharge and runs left, in front of the pump face, before it turns back to the
spine (behind the face is the pump motor). Every other run is the V2 route.
"""
from __future__ import annotations

import numpy as np

from . import params as P
from . import sdf

V = P.WET
FX = V["spine_x"]
RY = V["rear_y"]
EX, ES, EN = np.array(P.E_X), np.array(P.E_S), np.array(P.E_N)
FS_N = [(-12, -24.0), (10, -24.0), (28, -24.0), (62, -24.0), (104, -23.5), (130, -24.0), (140, -24.0), (160, -24.5),
        (180, -25.0), (216, -26.5), (268, -28.0), (326, -26.0), (352, -24.3), (372, -24.0)]


def spine_n(s):
    return float(np.interp(s, [c[0] for c in FS_N], [c[1] for c in FS_N]))


def S(x, s, n=None):
    """Show-plane point (x, s, n) in WORLD mm; n defaults to the front spine's depth at s."""
    return np.array(P.show(x, s, spine_n(s) if n is None else n))


def F(s):
    """Point on the front spine centreline."""
    return S(FX, s)


def gpu(xg, yg, zg):
    return np.array(P.gpu_to_world(xg, yg, zg))


def board(xb, yb, zb):
    return np.array(P.board_to_world(xb, yb, zb))


def heart(xh, yh, zh):
    cx, cs = P.HEART["centre_show"]
    return np.array(P.show(cx + xh, cs + yh, P.HEART.get("n0", 0.0) + zh))


# ----------------------------------------------------------------------------
# terminals: face centre, opening direction (toward the organ), organ port it meets
# ----------------------------------------------------------------------------
def terminals():
    g, m, h = V["gpu_hilum"], V["mono_hilum"], V["heart_ports"]
    gap, dep = V["sleeve_gap"], V["bore_depth"]
    T = {}
    for k in ("inlet", "outlet"):
        xg, yg = g[k]
        T["gpu_" + k] = dict(face=gpu(xg, yg + gap, g["z"]), dir=-ES, organ="gpu_block", port=k)
        xb, yb = m[k]
        T["mono_" + k] = dict(face=board(xb, yb + gap, m["z"]), dir=-ES, organ="monoblock", port=k)
        xh, yh = h[k]
        T["heart_" + k] = dict(face=heart(xh, yh, h["face_z"] - gap), dir=EN.copy(), organ="heart", port=k)
    xr = P.RAD["core"][0] / 2 - P.RAD["tank_len"] / 2
    yf = P.RAD["y_rear"] + 5.0                       # adapter hex (4 mm) on the radiator face + 1 mm
    zA, zB = P.RAD["centres_z"]
    dz = P.RAD["port_dz"]
    for name, z in (("radB_lo", zB - dz), ("radB_hi", zB + dz), ("radA_lo", zA - dz), ("radA_hi", zA + dz)):
        T[name] = dict(face=np.array([xr, yf, z]), dir=np.array([0.0, -1.0, 0.0]), organ=name[:4], port=name[5:])
    for t in T.values():
        t["bottom"] = t["face"] - t["dir"] * dep           # where the reamed bore meets the canal
        t["fused"] = False
    if V["heart_fused"]:
        # no bores at the heart: the canal ends inside it (H in the atrium floor, P in the volute discharge)
        hi = V["heart_ports"]["inlet"]
        T["heart_inlet"].update(face=heart(hi[0], hi[1], HEART_ATRIUM_Z), bottom=heart(hi[0], hi[1], HEART_ATRIUM_Z), fused=True)
        T["heart_outlet"].update(face=heart(*HEART_DISCHARGE), bottom=heart(*HEART_DISCHARGE), dir=np.array(P.E_X), fused=True)
    return T


def into(t, extra=8.0):
    """Canal point straight behind a terminal's bore (the canal leaves along the bore axis first)."""
    return t["bottom"] - t["dir"] * extra


# ----------------------------------------------------------------------------
# runs
# ----------------------------------------------------------------------------
HEART_ATRIUM_Z = 16.5                                    # heart frame: just inside the atrium floor (13.5)
HEART_DISCHARGE = (-14.0, -17.6, 5.8)                    # heart frame: inside the volute's tangential discharge
XR = P.RAD["core"][0] / 2 - P.RAD["tank_len"] / 2      # 128.75: radiator end-tank ports
YA = P.RAD["y_rear"] + 19.0                              # aorta centreline, behind the radiators
KZ = 13.0                                                # keel height


def runs():
    T = terminals()
    R = {}

    def ent(name, extra=6.0):
        t = T[name]
        return [t["bottom"], t["bottom"] - t["dir"] * extra]

    def aorta(name):
        return T[name]["face"] * [1, 0, 1] + [0, YA, 0]

    # K: 4090 outlet -> front spine (down) -> keel -> rear spine (up) -> bottom rib -> aorta -> radiator B lower port.
    #    It crosses the PCB plane in the 23 mm gap between the card and the board.
    R["K"] = dict(start="gpu_outlet", end="radB_lo", pts=ent("gpu_outlet", 2.0) + [
        S(30, 162.6, 2.0), S(29, 162.4, -15.0), S(24, 152, -22.0), F(132), F(100), F(64), F(32), F(4), np.array([FX, 64.0, KZ]),
        np.array([5.0, 200.0, KZ]), np.array([0.0, RY, KZ]), np.array([0.0, RY, 132.0]), np.array([112.0, YA, 142.0]),
        np.array([XR, YA, 147.0]), aorta("radB_lo")])
    # R: radiator B upper port -> radiator A lower port, straight up the aorta
    R["R"] = dict(start="radB_hi", end="radA_lo", pts=[aorta("radB_hi"), aorta("radA_lo")])
    # M: radiator A upper port -> aorta top -> top rib -> rear spine top -> crown (over the radiators, then
    #    forward on the left) -> down onto the monoblock inlet from above: the loop's highest point
    R["M"] = dict(start="radA_hi", end="mono_inlet", pts=[
        aorta("radA_hi"), np.array([XR, YA, 329.0]), np.array([110.0, YA, 336.0]), np.array([0.0, RY, 341.0]),
        np.array([0.0, RY, 365.0]), np.array([-4.0, 274.0, 375.0]), np.array([-22.0, 236.0, 378.0]),
        np.array([-40.0, 200.0, 383.0])] + ent("mono_inlet", 6.0)[::-1])
    # H: monoblock outlet -> spine head -> front spine (down) -> heart inlet
    R["H"] = dict(start="mono_outlet", end="heart_inlet", pts=ent("mono_outlet", 6.0) + [
        S(-14, 365, 4.0), S(4, 356, -17.0), F(346), F(298), S(26, 293.5, -24.0), S(70, 297.5, -14.0)]
        + ([heart(*V["heart_ports"]["inlet"], 2.0), T["heart_inlet"]["bottom"]] if V["heart_fused"] else ent("heart_inlet", 5.0)[::-1]))
    # P: heart outlet -> front spine (down) -> behind the board's corner -> out through the gap right of the
    #    board -> 4090 inlet
    if V["heart_fused"]:
        # V3: out of the volute discharge, left in front of the pump face (rising off it), round the pump's
        # left edge, back to the spine above the J1 flange, then the V2 route down to the 4090
        R["P"] = dict(start="heart_outlet", end="gpu_inlet", pts=[
            T["heart_outlet"]["bottom"], heart(-30.0, -16.5, 9.0), S(50, 225, 5.0), S(50, 236, -15.0), S(26, 266, -25.0), F(250), F(222),
            F(188),
            S(46, 191, -26.0), S(54, 172, -9.0)] + ent("gpu_inlet", 2.0)[::-1])
    else:
        R["P"] = dict(start="heart_outlet", end="gpu_inlet", pts=ent("heart_outlet", 5.0) + [
            S(56, 276, -19.0), S(30, 264, -24.0), F(250), F(222), F(188), S(46, 191, -26.0), S(54, 172, -9.0)]
            + ent("gpu_inlet", 2.0)[::-1])
    for r in R.values():
        r["pl"] = sdf.polyline(r["pts"], step=1.5, radius=r.get("bend_r", 12.0))
    return R, T


def run_stats(pl):
    """Length, and the bends as (angle_deg, radius_mm) from the dense polyline (for the hydraulic model)."""
    d = np.diff(pl, axis=0)
    seg = np.linalg.norm(d, axis=1)
    L = float(seg.sum())
    u = d / seg[:, None]
    turn = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(axis=1), -1.0, 1.0)))
    bends = []
    acc, accL = 0.0, 0.0
    for i, a in enumerate(turn):
        if a > 0.8:
            acc += a
            accL += 0.5 * (seg[i] + seg[i + 1])
        elif acc > 0:
            bends.append((acc, accL / max(np.radians(acc), 1e-6)))
            acc, accL = 0.0, 0.0
    if acc > 0:
        bends.append((acc, accL / max(np.radians(acc), 1e-6)))
    return dict(length_mm=L, bends=[(round(a, 1), round(r, 1)) for a, r in bends if a >= 5.0])


if __name__ == "__main__":
    R, T = runs()
    for k, r in R.items():
        st = run_stats(r["pl"])
        print(k, r["start"], "->", r["end"], f"{st['length_mm']:.0f} mm,", len(st["bends"]), "bends", st["bends"][:12])
