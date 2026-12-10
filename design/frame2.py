"""MARROW V2 skeleton - the frame is the manifold.

Two AlSi10Mg segments that bolt into one closed ring. A single coolant canal (design/canals.py) runs
inside the bones; every organ plugs into a terminal at its hilum through a short clear sleeve, and
the radiators plug into the rear "aorta" through G1/4 adapters. Each segment is two regions:

    lower = pelvis      keel (wet), rear spine stub, front spine stub, feet, PSU cradle, riser shelf, drain
          + lumbar      lower front spine (wet), 4090 ribs + standoffs, both 4090 branches and terminals
    upper = thoracic    middle front spine (wet), board ribs + standoffs, heart pad with both heart terminals
          + dorsal      rear spine, aorta behind the radiators (four terminals), both canal ribs, crown,
                        spine head with the monoblock terminals, radiator mounting ribs, bleed screw

Where the canal crosses from one segment to the other (J1 on the front spine, J4 on the rear) the two
meet on a horizontal "vertebra" flange: an O-ring in a gland in the lower face, two M5 screws. Both
segments print upright (Z up), so every canal uses the self-supporting teardrop section.
Coordinates: WORLD (mm).

V3 (--v3, or MARROW_GEN=v3; exports frame3_lower / frame3_upper): the same two segments, with
    - wet bones as teardrops with a uniform 2 mm wall round the canal (V2: 16 mm round bars)
    - the pump top (design/heart.py fused_fields) printed into the thoracic region of the upper segment:
      H ends in its atrium floor, P starts in its volute discharge, no heart terminals, no heart ears to screw
    - 14 mm H8 terminal bores for 14/10 sleeves

    /opt/venv/bin/python -m design.frame2 [h=0.5] [segment ...] [--noexport] [--v3]
"""
from __future__ import annotations

import json
import sys

import numpy as np

from . import canals as C
from . import frame as F1
from . import heart as HT
from . import params as P
from . import part, sdf

V = P.WET
FUSED = V["heart_fused"]
RB, RC = V["bone_r"], V["canal_r"]
FX, RY = V["spine_x"], V["rear_y"]
EX, ES, EN = np.array(P.E_X), np.array(P.E_S), np.array(P.E_N)
J = dict(V["joints"])                       # the two vertebrae (flanged joints between the segments)
ZB = {**V["regions"], **V["joints"]}        # region boundaries (J3, J1, J5, J4)
REGION_SEG = {r: seg for seg, regs in V["segments"].items() for r in regs}
JOINT_SEGS = dict(J1=("lower", "upper"), J4=("lower", "upper"))
FL_R = V["flange_od"] / 2        # 37 mm OD
FL_T = V["flange_t"]
BOLT_R = V["flange_bolt_circle"] / 2   # two M5 screws on the x axis, 13.5 mm either side of the canal
ORING_ID, ORING_CS = V["oring_flange"]
MAT = V["frame_material"]


def region(p):
    """Which anatomical region a point belongs to (the boundaries are horizontal planes)."""
    x, y, z = p
    if z < ZB["J3"] or (y > 255.0 and z < ZB["J4"]):
        return "pelvis"
    if y < 245.0:
        if z < ZB["J1"]:
            return "lumbar"
        if z < ZB["J5"]:
            return "thoracic"
    return "dorsal"


def owner(p):
    """Which printed segment a point belongs to."""
    return REGION_SEG[region(p)]


def pieces():
    """{segment: [dict(run, pl, start_open, end_open)]} - each run cut where it crosses a joint, with
    ~9 mm of overlap past the plane so the bone and canal reach through the flange face."""
    R, T = C.runs()
    out = {k: [] for k in V["segments"]}
    for name, r in R.items():
        pl = r["pl"]
        own = [owner(p) for p in pl]
        i0 = 0
        for i in range(1, len(pl) + 1):
            if i == len(pl) or own[i] != own[i0]:
                a = max(0, i0 - 6)
                b = min(len(pl), i + 6)
                out[own[i0]].append(dict(run=name, pl=pl[a:b], core=pl[i0:i], first=i0 == 0, last=i == len(pl)))
                i0 = i
    return out, R, T


def joint_centres():
    """Where the canal crosses each joint plane (front spine for J1, rear spine for J4)."""
    R, T = C.runs()
    c = {}
    for jn, zj in J.items():
        rn = dict(J1="P", J4="K")[jn]
        pl = R[rn]["pl"]
        best = None
        for a, b in zip(pl[:-1], pl[1:]):
            if (a[2] - zj) * (b[2] - zj) <= 0 and abs(b[2] - a[2]) > 1e-6:
                t = (zj - a[2]) / (b[2] - a[2])
                p = a + t * (b - a)
                if jn == "J4" and p[1] < 255:
                    continue
                if jn != "J4" and p[1] > 245:
                    continue
                best = p
                break
        c[jn] = best
    return c


def seg_terminals(T):
    return {k: t for k, t in T.items() if owner(t["bottom"]) is not None}


# ----------------------------------------------------------------------------
# shared features
# ----------------------------------------------------------------------------
def add_flange(f, grid, c, role):
    """role 'lower': disc under the plane + cone below; 'upper': disc above + cone above."""
    zj = c[2]
    if role == "lower":
        sdf.apply(f, grid, (c[0] - FL_R, c[1] - FL_R, zj - FL_T - 10.5), (c[0] + FL_R, c[1] + FL_R, zj),
                  lambda X, Y, Z: _disc(X, Y, Z, c, zj - FL_T, zj, -1), op="union", k=2.0)
    else:
        sdf.apply(f, grid, (c[0] - FL_R, c[1] - FL_R, zj), (c[0] + FL_R, c[1] + FL_R, zj + FL_T + 10.5),
                  lambda X, Y, Z: _disc(X, Y, Z, c, zj, zj + FL_T, +1), op="union", k=2.0)


def _disc(X, Y, Z, c, z0, z1, side):
    r = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2)
    disc = np.maximum(r - FL_R, np.maximum(z0 - Z, Z - z1))
    # 45-degree cone from the disc rim back into the bone (prints without support, reads as a vertebra)
    if side < 0:
        cone = np.maximum((r - (FL_R - (z0 - Z))) / np.sqrt(2.0), np.maximum(z0 - 10.5 - Z, Z - z0))
    else:
        cone = np.maximum((r - (FL_R - (Z - z1))) / np.sqrt(2.0), np.maximum(z1 - Z, Z - (z1 + 10.5)))
    return np.minimum(disc, cone).astype(np.float32)


def cut_plane(f, grid, c, role):
    """Remove whatever of this segment reaches past the joint plane near the joint."""
    zj = c[2]
    lo = (c[0] - FL_R - 1, c[1] - FL_R - 1, zj - 40) if role == "upper" else (c[0] - FL_R - 1, c[1] - FL_R - 1, zj)
    hi = (c[0] + FL_R + 1, c[1] + FL_R + 1, zj) if role == "upper" else (c[0] + FL_R + 1, c[1] + FL_R + 1, zj + 40)
    sl = grid.box(lo, hi)
    if sl is None:
        return
    x, y, z = grid.coords(sl)
    r = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2) - (FL_R + 0.6)
    side = (zj + 0.05 - z) if role == "upper" else (z - (zj - 0.05))
    region = np.maximum(r, -side)
    f[sl] = np.maximum(f[sl], -region)


def bolt_angles(jn):
    # on the x axis: the spines lean in y, so above and below a flange the canal drifts in y, never toward these
    return (0.0, 180.0)


def cut_flange_holes(f, grid, jn, c, role):
    zj = c[2]
    for a in bolt_angles(jn):
        p = c + BOLT_R * np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0.0])
        if role == "lower":
            sdf.add_cyl(f, grid, p + [0, 0, -12.0], p + [0, 0, 1.0], 2.1, op="cut")       # M5 tapping drill 4.2
        else:
            sdf.add_cyl(f, grid, p + [0, 0, -1.0], p + [0, 0, FL_T + 9.0], 2.75, op="cut")      # 5.5 clearance
            sdf.add_cyl(f, grid, p + [0, 0, FL_T], p + [0, 0, FL_T + 9.0], 4.75, op="cut")       # head counterbore through the cone
    if role == "lower":
        # O-ring gland: a counterbore ring in the lower face, 1.5 mm deep
        ri, ro = ORING_ID / 2, ORING_ID / 2 + ORING_CS + 0.35
        sdf.apply(f, grid, (c[0] - ro, c[1] - ro, zj - 1.5), (c[0] + ro, c[1] + ro, zj + 0.5),
                  lambda X, Y, Z: np.maximum(np.abs(np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2) - 0.5 * (ri + ro)) - 0.5 * (ro - ri),
                                             np.maximum(zj - 1.5 - Z, Z - zj - 0.5)), op="cut")


def add_wet_bone(f, grid, pl, k=2.0):
    """The bone round a canal: V2 a round bar (bone_r); V3 the canal's own section grown by a uniform wall,
    so where the canal prints with its teardrop roof the bone has a ridge over it."""
    if not V["bone_teardrop"]:
        sdf.add_tube(f, grid, pl, RB, k=k)
        return
    ro = RC + V["bone_wall"]
    flat = (RC * V["canal_flat"] + V["bone_wall"]) / ro
    sdf._chain(f, grid, np.asarray(pl, float), lambda x, y, z, a, b: sdf.canal(x, y, z, a, b, ro, (0.0, 0.0, 1.0), flat),
               ro * 1.6, "union", k)


def heart_to_world_fields(grid, h):
    """V3: the fused pump top's solid and cavity fields, resampled from its own frame onto this grid.
    Returns (slice, solid, cav, info) or None if the heart is not in this grid."""
    from scipy import ndimage as ndi
    hg, hs, hc, info = HT.fused_fields(h=min(h, 0.5))
    cx, cs = P.HEART["centre_show"]
    o = np.array(P.show(cx, cs, P.HEART.get("n0", 0.0)))
    corners = np.array([[a, b, c] for a in (hg.lo[0], hg.hi[0]) for b in (hg.lo[1], hg.hi[1]) for c in (hg.lo[2], hg.hi[2])])
    wc = o + corners @ np.array([EX, ES, EN])
    sl = grid.box(wc.min(axis=0), wc.max(axis=0))
    if sl is None:
        return None
    x, y, z = grid.coords(sl)
    X, Y, Z = np.broadcast_arrays(x - o[0], y - o[1], z - o[2])
    loc = [X * e[0] + Y * e[1] + Z * e[2] for e in (EX, ES, EN)]
    idx = [(loc[i] - hg.lo[i]) / hg.h for i in range(3)]
    solid = ndi.map_coordinates(hs, idx, order=1, mode="constant", cval=50.0).astype(np.float32)
    cav = ndi.map_coordinates(hc, idx, order=1, mode="constant", cval=50.0).astype(np.float32)
    # the pump motor's box behind the mating face stays clear of everything the frame adds there
    px, py = info["pump_footprint"]
    keep = np.maximum(np.maximum(np.abs(loc[0]) - px, np.abs(loc[1]) - py), np.maximum(loc[2], -40.0 - loc[2])).astype(np.float32)
    return sl, solid, cav, keep, info


def heart_world(xh, yh, zh):
    return C.heart(xh, yh, zh)


def add_terminal(f, grid, t):
    face, d = t["face"], t["dir"]
    back = t["bottom"] - d * (6.0 if t["organ"] not in ("radA", "radB") else 0.0)
    rh = V["hilum_r"]
    sdf.add_capsule(f, grid, face - d * rh * 0.0 - d * 0.0 + d * 0.0, back, rh, k=2.5)
    # flat face (the sleeve or adapter seats square on it)
    lo = np.minimum(face, face + d * (rh + 2)) - rh - 2
    hi = np.maximum(face, face + d * (rh + 2)) + rh + 2
    sl = grid.box(lo, hi)
    if sl is not None:
        x, y, z = grid.coords(sl)
        beyond = (x - face[0]) * d[0] + (y - face[1]) * d[1] + (z - face[2]) * d[2]
        near = np.sqrt(((x - face[0]) - beyond * d[0]) ** 2 + ((y - face[1]) - beyond * d[1]) ** 2 + ((z - face[2]) - beyond * d[2]) ** 2) - (rh + 1.5)
        f[sl] = np.maximum(f[sl], -np.maximum(-beyond, near))


def cut_terminal(f, grid, t):
    face, d = t["face"], t["dir"]
    sdf.add_cyl(f, grid, face + d * 2.0, t["bottom"] - d * 0.5, V["bore_pilot"] / 2, op="cut")


def tap_port(f, grid, p, d, depth=10.0, boss=True):
    """G1/4 port (11.8 pilot, tapped) at point p facing d, boss Ø21."""
    d = np.asarray(d, float)
    if boss:
        sdf.add_capsule(f, grid, p - d * 9.0, p - d * 2.0, P.LOOP["port_seat_d"] / 2, k=3.0)
        lo = p - 14
        hi = p + 14
        sl = grid.box(lo, hi)
        x, y, z = grid.coords(sl)
        beyond = (x - p[0]) * d[0] + (y - p[1]) * d[1] + (z - p[2]) * d[2]
        f[sl] = np.maximum(f[sl], -np.maximum(-beyond, -100.0 + 0 * x))
    sdf.add_cyl(f, grid, p + d * 2.0, p - d * depth, P.LOOP["port_tap"] / 2, op="cut")


def wet(f, grid, segs, own_pieces, terms, joints, ports=(), joined=()):
    """Each canal piece in this segment: one connected void, open only at its flange faces / terminal bores.
    joined: sets of runs that are meant to share one void (V3: H and P meet inside the fused heart)."""
    from scipy import ndimage as ndi
    h = grid.h
    void = f >= 0
    x, y, z = grid.coords()
    # cap the openings
    for t in terms:
        face, d = t["face"], t["dir"]
        sl = grid.box(face - 8.5, face + 8.5)
        if sl is not None:
            xs, ys, zs = grid.coords(sl)
            beyond = (xs - face[0]) * d[0] + (ys - face[1]) * d[1] + (zs - face[2]) * d[2]
            r = np.sqrt((xs - face[0] - beyond * d[0]) ** 2 + (ys - face[1] - beyond * d[1]) ** 2 + (zs - face[2] - beyond * d[2]) ** 2)
            void[sl] &= ~((r < 7.5) & (beyond > -0.8) & (beyond < 3.0))
    for (pp, dd, rr) in ports:                    # drain / bleed: plugged in service
        pp, dd = np.asarray(pp, float), np.asarray(dd, float)
        sl = grid.box(pp - rr - 2, pp + rr + 2)
        if sl is not None:
            xs, ys, zs = grid.coords(sl)
            beyond = (xs - pp[0]) * dd[0] + (ys - pp[1]) * dd[1] + (zs - pp[2]) * dd[2]
            r = np.sqrt((xs - pp[0] - beyond * dd[0]) ** 2 + (ys - pp[1] - beyond * dd[1]) ** 2 + (zs - pp[2] - beyond * dd[2]) ** 2)
            void[sl] &= ~((r < rr + 1.0) & (beyond > -1.5) & (beyond < 2.0))
    for c in joints:
        sl = grid.box(c - [9.5, 9.5, 1.6], c + [9.5, 9.5, 1.6])
        if sl is not None:
            xs, ys, zs = grid.coords(sl)
            void[sl] &= ~((np.sqrt((xs - c[0]) ** 2 + (ys - c[1]) ** 2) < 9.0) & (np.abs(zs - c[2]) < 0.8))
    lab, n = ndi.label(void)
    outside = lab[0, 0, 0]
    res = []
    seen = {}
    for pc in own_pieces:
        core = pc["core"]
        mid = core[len(core) // 2]
        i = tuple(int(round((mid[k] - grid.lo[k]) / h)) for k in range(3))
        try:
            L_ = int(lab[i])
        except IndexError:
            L_ = -1
        res.append(dict(run=pc["run"], label=L_, leaks=L_ == outside or L_ == 0, length_mm=float(np.linalg.norm(np.diff(core, axis=0), axis=1).sum())))
        seen.setdefault(L_, []).append(pc["run"])
    crosstalk = {k: v for k, v in seen.items() if len(set(v)) > 1 and not any(set(v) <= set(j) for j in joined)}
    out = dict(pieces=[dict(run=r["run"], leaks=bool(r["leaks"]), length_mm=round(r["length_mm"], 1)) for r in res],
               crosstalk=bool(crosstalk), any_leak=any(r["leaks"] for r in res))
    for j in joined:              # runs meant to meet (V3: H into the atrium, P out of the volute) must share one void
        labs = {r["label"] for r in res if r["run"] in j}
        out["joined_" + "".join(j)] = bool(len(labs) == 1 and not any(r["leaks"] for r in res if r["run"] in j))
    return out


# ----------------------------------------------------------------------------
# segments
# ----------------------------------------------------------------------------
def bounds(points, extra=14.0):
    P_ = np.vstack(points)
    return P_.min(axis=0) - extra, P_.max(axis=0) + extra


def build(seg, h=0.5):
    tm = part.Timer()
    PC, R, T = pieces()
    own = PC[seg]
    jc = joint_centres()
    terms = [t for k, t in T.items() if owner(t["bottom"]) == seg and not t["fused"]]
    feats = [pc["pl"] for pc in own] + [np.array([t["face"], t["bottom"]]) for t in terms]
    regs = V["segments"][seg]
    extra_pts = np.vstack([EXTRA_POINTS[r]() for r in regs])
    lo, hi = bounds(feats + [extra_pts])
    grid = sdf.Grid(lo, hi, h)
    f = grid.new()
    tm(f"{seg}: grid {grid.shape} = {np.prod(grid.n) / 1e6:.0f} M voxels")
    # wet bones
    for pc in own:
        add_wet_bone(f, grid, pc["pl"], k=2.0)
    hrt = None
    if FUSED and "thoracic" in V["segments"][seg]:
        hrt = heart_to_world_fields(grid, h)
        hsl, hsolid, _, _, _ = hrt
        f[hsl] = sdf.smin(f[hsl], hsolid, 2.0)
        tm("fused heart: body placed")
    for t in terms:
        add_terminal(f, grid, t)
    joints = [(jn, jc[jn], "lower" if JOINT_SEGS[jn][0] == seg else "upper") for jn in J if seg in JOINT_SEGS[jn]]
    for jn, c, role in joints:
        add_flange(f, grid, c, role)
    tm("wet bones, terminals, flanges")
    # dry structure for this segment
    holes = {r: DRY[r](f, grid, T, jc) for r in regs}
    ports = []
    if hrt is not None:
        fill = np.array(heart_world(*hrt[4]["fill"]))
        ports.append((fill, tuple(ES), P.LOOP["port_tap"] / 2 + 1.0))                       # fill port: plugged in service
        ports.append((heart_world(0.0, 0.0, 0.0), tuple(-EN), hrt[4]["pump_face_r"]))        # the pump closes the volute
    for hr in holes.values():
        if "drain" in hr:
            ports.append((hr["drain"], (1.0, 0.0, 0.0), P.LOOP["port_tap"] / 2))
        if "bleed" in hr:
            ports.append((hr["bleed"] + np.array([0, 0, RB + 3.0]), (0.0, 0.0, 1.0), 2.1))
    tm("dry structure")
    for jn, c, role in joints:
        cut_plane(f, grid, c, role)
    # cuts: canals, bores, flange holes, mounting holes
    for pc in own:
        sdf.cut_canal(f, grid, pc["pl"], RC, up=(0.0, 0.0, 1.0), flat=V["canal_flat"])
    for t in terms:
        cut_terminal(f, grid, t)
    for jn, c, role in joints:
        cut_flange_holes(f, grid, jn, c, role)
    for r in regs:
        CUTS[r](f, grid, holes[r])
    if hrt is not None:
        hsl, _, hcav, hkeep, _ = hrt
        f[hsl] = np.maximum(f[hsl], -hcav)                       # volute, eye, discharge, atrium, fill, groove, pilots
        f[hsl] = np.maximum(f[hsl], -hkeep)                      # nothing behind the mating face inside the pump's box
    tm("canals, bores, holes")
    removed = sdf.keep_largest_solid(f, h)
    info = wet(f, grid, seg, own, terms, [c for _, c, _ in joints], ports, joined=[("H", "P")] if hrt is not None else ())
    info["islands_removed_voxels"] = removed
    info["terminals"] = sorted(k for k, t in T.items() if owner(t["bottom"]) == seg and not t["fused"])
    if hrt is not None:
        info["fused_heart"] = dict(atrium_ml=hrt[4]["atrium_ml"], junctions=["H -> atrium floor", "volute discharge -> P"])
    info["joints"] = {jn: dict(z=round(float(c[2]), 1), role=role) for jn, c, role in joints}
    tm(f"wet check: leak={info['any_leak']} crosstalk={info['crosstalk']}")
    return f, grid, info


# ---- dry structure per segment ----------------------------------------------
N_GPU_PAD = F1.N_GPU_PAD
N_BRD_PAD = F1.N_BRD_PAD
N_HEART = F1.N_HEART


def S(x, s, n=None):
    return C.S(x, s, n)


def spine(s0, s1, step=24.0):
    ss = list(np.arange(s0, s1, step)) + [s1]
    return [C.F(s) for s in ss]


def rib(f, grid, root_s, tip, n_tip, r0=F1.R_RIB0, r1=F1.R_RIB1, bow=0.0):
    x1, s1 = tip
    root_n = C.spine_n(root_s)
    p0 = S(FX, root_s, root_n)
    pm = S(FX + 0.48 * (x1 - FX), root_s + 0.62 * (s1 - root_s) + bow, root_n + 0.35 * (n_tip - root_n) - 1.0)
    p1 = S(x1, s1, n_tip)
    F1.bone(f, grid, [p0, pm, p1], r0, r1, belly=-0.35, k=F1.K_ROOT)
    sdf.add_capsule(f, grid, p1, p1, r1 + 1.6, k=2.0)


def standoff(f, grid, tip, n_pad, n_top, d_boss, d_hole, cb=None):
    a = S(tip[0], tip[1], n_pad)
    b = S(tip[0], tip[1], n_top)
    sdf.add_cyl(f, grid, a - EN * 2.0, b, d_boss / 2, k=1.2)
    return (a, b, d_hole, cb)


def drill(f, grid, holes):
    for (a, b, d_hole, cb) in holes:
        sdf.add_cyl(f, grid, a - EN * 12, b + EN * 2, d_hole / 2, op="cut")
        if cb:
            sdf.add_cyl(f, grid, a - EN * 14, a - EN * 4.2, cb / 2, op="cut")


def heart_ears_v2():
    cx, cs = P.HEART["centre_show"]
    return [(cx + ex, cs + ey) for (ex, ey) in HT.EARS_V2]


def kf():
    return np.array([FX, 64.0, C.KZ])


def kr():
    return np.array([0.0, RY, C.KZ])


def dry_pelvis(f, grid, T, jc):
    Kf, Kr = kf(), kr()
    feet = P.FRAME["feet"]
    for (fx, fy) in feet:
        K = Kf if fy < 150 else Kr
        mid = np.array([fx * 0.48, K[1] + (fy - K[1]) * 0.55, 9.5])
        F1.bone(f, grid, [K, mid, (fx, fy, 6.8)], F1.R_KEEL - 0.2, 4.2, belly=-0.2, k=3.5)
        sdf.add_capsule(f, grid, (fx, fy, 6.5), (fx, fy, 6.5), 7.2, k=3.0)
    psu_lo = np.array(P.PSU["lo"])
    psu_sz = np.array(P.PSU["size"])
    kz = C.KZ
    zp = psu_lo[2]
    peds = [(4.0, psu_lo[1] + 18.0), (2.0, psu_lo[1] + psu_sz[1] - 18.0)]
    yo = psu_lo[1] + 0.5 * psu_sz[1]
    for sgn in (-1, 1):
        F1.bone(f, grid, [(3.0, yo, kz), (sgn * 40, yo + 2, kz + 2), (sgn * 68, yo, zp - 5.0)], F1.R_RIB0, F1.R_RIB1 + 0.2, k=3.0)
        peds.append((sgn * 68.0, yo))
    for (px, py) in peds:
        sdf.add_cyl(f, grid, (px, py, kz + 3), (px, py, zp), 5.2, k=2.5)
    xb = psu_lo[0] - 0.4 - 3.2
    y0, y1 = psu_lo[1], psu_lo[1] + psu_sz[1]
    z0, z1 = psu_lo[2], psu_lo[2] + psu_sz[2]
    sl = grid.box((xb - 1.5, y0 - 1, z0 - 1), (xb + 4.5, y1 + 1, z1 + 1))
    x, y, z = grid.coords(sl)
    ring = np.maximum(sdf.rect2(y, z, (y0, z0), (y1, z1), r=7.0), -sdf.rect2(y, z, (y0 + 12, z0 + 12), (y1 - 12, z1 - 12), r=6.0))
    scr = [(y1 - u, z0 + v) for (u, v) in P.PSU["rear_holes"]]
    for (sy, sz) in scr:
        ring = np.minimum(ring, sdf.circle2(y, z, (sy, sz), 7.0))
    ring = sdf.smax(ring, np.maximum(xb - x, x - (xb + 3.2)), 0.8)
    f[sl] = np.minimum(f[sl], ring)
    for (a, b) in (((-68.0, yo, zp - 5.0), (xb + 1.6, yo, z0 + 5.0)),
                   ((feet[2][0] * 0.48, Kr[1] + (feet[2][1] - Kr[1]) * 0.55, 9.5), (xb + 1.6, y1 - 6.0, z0 + 5.0)),
                   ((feet[0][0] * 0.48, Kf[1] + (feet[0][1] - Kf[1]) * 0.55, 9.5), (xb + 1.6, y0 + 6.0, z0 + 5.0))):
        m = 0.5 * (np.array(a) + np.array(b)) + np.array([-6.0, 0.0, -2.0])
        F1.bone(f, grid, [a, m, b], F1.R_RIB0, F1.R_RIB1 + 0.3, k=3.0)
    sdf.add_box(f, grid, psu_lo + np.array([-0.2, -0.2, 0.0]), psu_lo + psu_sz + np.array([0.2, 0.2, 0.2]), op="cut")
    # riser shelf just below the PCIe fingers, tied back to the keel and the front-left foot
    gx0 = P.GPU_AT["x0"]
    s_sh = P.GPU_AT["s0"] + P.GPU["tongue_y"] - 8.8
    xa, xb2 = gx0 + P.GPU["tongue_x"][0] - 11.0, -1.2
    ca, cb = S(xa, s_sh, -8.0), S(xb2, s_sh, -8.0)
    sl = grid.box(np.minimum(ca, cb) - 12, np.maximum(ca, cb) + 12)
    x, y, z = grid.coords(sl)
    o = S(0, s_sh, -8.0)
    ds = (x - o[0]) * ES[0] + (y - o[1]) * ES[1] + (z - o[2]) * ES[2]
    dn = (x - o[0]) * EN[0] + (y - o[1]) * EN[1] + (z - o[2]) * EN[2]
    shelf = np.maximum(sdf.rect2(x, dn, (xa, -7.0), (xb2, 7.0), r=4.0) + 0 * ds, np.abs(ds) - 1.6)
    f[sl] = np.minimum(f[sl], shelf.astype(np.float32))
    F1.bone(f, grid, [S(xa + 8, s_sh, -11.0), S(-70, s_sh - 6, -16.0), (feet[0][0] * 0.48, Kf[1] + (feet[0][1] - Kf[1]) * 0.55, 9.5)],
            F1.R_RIB1 + 0.3, F1.R_RIB0, k=3.0)
    F1.bone(f, grid, [S(xb2 - 9, s_sh, -11.0), S(FX - 4.0, s_sh - 3, -18.0), S(FX, 6.0)], F1.R_RIB1 + 0.2, F1.R_RIB0, k=3.0)
    # drain: a G1/4 port on the keel's right side at its lowest straight run
    pd = np.array([5.0 + RB + 6.0, 200.0, C.KZ])
    sdf.add_capsule(f, grid, (4.5, 200.0, C.KZ), pd, P.LOOP["port_seat_d"] / 2, k=3.0)
    return dict(shelf=(xa, xb2, s_sh), scr=scr, xb=xb, drain=pd)


def cut_pelvis(f, grid, H):
    for (sy, sz) in H["scr"]:
        sdf.add_cyl(f, grid, (H["xb"] - 6, sy, sz), (H["xb"] + 6, sy, sz), 2.0, op="cut")
    xa, xb2, s_sh = H["shelf"]
    for xs_ in (xa + 6.0, xb2 - 6.0):
        sdf.add_cyl(f, grid, S(xs_, s_sh - 6, -8.0), S(xs_, s_sh + 6, -8.0), 1.7, op="cut")
    pd = H["drain"]
    sl = grid.box(pd - 12, pd + 12)
    x, y, z = grid.coords(sl)
    f[sl] = np.maximum(f[sl], -(pd[0] - 0.2 - x + 0 * y))                       # flat seat for the plug
    sdf.add_cyl(f, grid, pd + [1.0, 0, 0], np.array([4.5, 200.0, C.KZ]), P.LOOP["port_tap"] / 2, op="cut")
    sl = grid.box((-200, -200, -5), (200, 400, 1.5))
    if sl is not None:
        f[sl] = np.maximum(f[sl], 0.25)                                            # flat feet (1.5 mm rubber pads)


def dry_lumbar(f, grid, T, jc):
    rd = V["dry_spine_r"]
    F1.bone(f, grid, spine(128, 236), rd, rd, k=3.0)          # dry stretch between the two 4090 branches
    gp = F1.gpu_points()
    holes = []
    for name, root in (("MEC13", 54.0), ("MEC7", 54.0), ("MEC4", 116.0), ("MEC8", 116.0)):
        rib(f, grid, root, gp[name], N_GPU_PAD - 2.0)
        holes.append(standoff(f, grid, gp[name], N_GPU_PAD - 2.0, -P.GPU["pcb_t"], 6.0, 3.4, cb=6.4))
    bp = F1.board_points()
    bholes = []
    for tip, root, bow in ((bp[2], 214.0, -2.0), (bp[3], 214.0, 2.0)):
        rib(f, grid, root, tip, N_BRD_PAD - 2.0, bow=bow)
        bholes.append(standoff(f, grid, tip, N_BRD_PAD - 2.0, -P.BOARD["pcb_t"], 7.5, 2.5))
    e = heart_ears_v2()[2]
    if not FUSED:                # V3: the heart is part of the upper segment; no bracket to it from below
        p0 = S(gp["MEC8"][0], gp["MEC8"][1], N_GPU_PAD - 2.0)
        F1.bone(f, grid, [p0, S(96, 168, -10), S(e[0], e[1], N_HEART - 3.0)], F1.R_RIB0 - 0.3, F1.R_RIB1, k=3.0)
        sdf.add_cyl(f, grid, S(e[0], e[1], N_HEART - 5.0), S(e[0], e[1], N_HEART), 5.0, k=1.5)
    # a short bridge between the two 4090 terminals
    sdf.add_capsule(f, grid, T["gpu_inlet"]["face"] + ES * 9.0 - EN * 4.0, T["gpu_outlet"]["face"] + ES * 9.0 - EN * 4.0, 4.5, k=2.0)
    return dict(holes=holes, bholes=bholes, ear=e)


def blind(f, grid, holes, depth=10.0):
    """Board standoffs: blind tapped holes (M3, 2.5 drill) from the standoff top, so canals can pass behind."""
    for (a, b, d_hole, cb) in holes:
        sdf.add_cyl(f, grid, b - EN * depth, b + EN * 2, d_hole / 2, op="cut")


def cut_lumbar(f, grid, H):
    drill(f, grid, H["holes"])
    blind(f, grid, H["bholes"])
    e = H["ear"]
    if not FUSED:
        sdf.add_cyl(f, grid, S(e[0], e[1], N_HEART - 9), S(e[0], e[1], N_HEART + 2), 1.65, op="cut")


def dry_thoracic(f, grid, T, jc):
    F1.bone(f, grid, spine(220, 326), RB, RB, k=3.0)
    bp = F1.board_points()
    holes = []
    for tip, root, bow in ((bp[0], 304.0, 6.0), (bp[1], 300.0, 2.0)):
        rib(f, grid, root, tip, N_BRD_PAD - 2.0, bow=bow)
        holes.append(standoff(f, grid, tip, N_BRD_PAD - 2.0, -P.BOARD["pcb_t"], 7.5, 2.5))
    ears = heart_ears_v2()
    rib(f, grid, 244.0, ears[0], N_HEART - 3.0, r0=F1.R_RIB0 - 0.2)
    sdf.add_cyl(f, grid, S(ears[0][0], ears[0][1], N_HEART - 5.0), S(ears[0][0], ears[0][1], N_HEART), 5.0, k=1.5)
    # heart pad: ear B boss between the two heart terminals, tied to both
    eb = S(ears[1][0], ears[1][1], N_HEART - 5.0)
    sdf.add_cyl(f, grid, eb, S(ears[1][0], ears[1][1], N_HEART), 5.0, k=1.5)
    for k in (("heart_inlet", "heart_outlet") if not FUSED else ()):
        sdf.add_capsule(f, grid, eb - EN * 2.0, T[k]["bottom"] - EN * 3.0, 4.5, k=2.5)
    return dict(holes=holes, ears=ears[:2])


def cut_thoracic(f, grid, H):
    blind(f, grid, H["holes"])
    for e in (H["ears"] if not FUSED else ()):
        sdf.add_cyl(f, grid, S(e[0], e[1], N_HEART - 9), S(e[0], e[1], N_HEART + 2), 1.65, op="cut")


def rad_z():
    za, zb = P.RAD["centres_z"]
    return dict(top=za + 52.5, mid_hi=za - 52.5, mid_lo=zb + 52.5, bot=zb - 52.5)


def rear_pad(f, grid, x, z, holes):
    y0 = P.RAD["y_rear"]
    sdf.add_cyl(f, grid, (x, y0, z), (x, y0 + 4.2, z), 4.6, k=1.2)
    holes.append((x, z))


def rear_rib(f, grid, sign, z_root, tips, holes):
    y0 = P.RAD["y_rear"]
    for zt in tips:
        p0 = np.array([0.0, RY, z_root])
        pm = np.array([sign * 60.0, RY + 9.0, 0.5 * (z_root + zt) + 4.0])
        p1 = np.array([sign * 108.5, y0 + 5.2, zt + 2.0])
        F1.bone(f, grid, [p0, pm, p1, np.array([sign * 112.5, y0 + 3.0, zt])], F1.R_RIB0 + 0.2, F1.R_RIB1, belly=-0.3, k=F1.K_ROOT)
        rear_pad(f, grid, sign * 112.5, zt, holes)


def dry_dorsal(f, grid, T, jc):
    rr = V["rear_spine_r"]
    F1.bone(f, grid, [(0, RY, J["J4"] + 2.0), (0, RY + 2.0, 180.0), (0, RY, 260.0), (0, RY, 344.0)], rr + 1.0, rr, belly=-0.6, k=3.0)
    F1.bone(f, grid, spine(312, 352), RB, RB, k=3.0)                                # spine head
    # neck: crown -> spine head (closes the ring the short way)
    F1.bone(f, grid, [np.array([-10.0, 252.0, 376.0]), np.array([0.0, 236.0, 366.0]), C.F(350)], 6.5, 6.0, k=3.0)
    # bridge between the two monoblock terminals
    sdf.add_capsule(f, grid, T["mono_inlet"]["face"] + ES * 9.0 - EN * 4.0, T["mono_outlet"]["face"] + ES * 9.0 - EN * 4.0, 4.5, k=2.0)
    # aorta ends and a third tie to the rear spine half way up
    F1.bone(f, grid, [np.array([C.XR, C.YA, 236.0]), np.array([60.0, RY + 6.0, 238.0]), np.array([0.0, RY, 240.0])], 5.5, 5.0, k=3.0)
    rz = rad_z()
    holes = []
    for sgn in (-1, 1):
        rear_rib(f, grid, sgn, rz["bot"] + 20.0, [rz["bot"]], holes)
        if V["rad_mid_ribs"]:
            rear_rib(f, grid, sgn, 0.5 * (rz["mid_hi"] + rz["mid_lo"]) + 4.0, [rz["mid_lo"], rz["mid_hi"]], holes)
        rear_rib(f, grid, sgn, rz["top"] - 20.0, [rz["top"]], holes)
        # inner fan-screw pads only on the middle rows: at the top and bottom rows the rear spine carries the
        # canal, and a screw access hole 7.5 mm from it would break into it
        for zz in (rz["mid_lo"], rz["mid_hi"]):
            sdf.add_capsule(f, grid, (0, RY - 2.5, zz), (sgn * 7.5, P.RAD["y_rear"] + 2.6, zz), 4.2, 3.6, k=2.0)
            rear_pad(f, grid, sgn * 7.5, zz, holes)
    # bleed screw at the loop's highest point (on the crown, just before it drops onto the monoblock)
    R, _ = C.runs()
    pl = R["M"]["pl"]
    top = pl[int(np.argmax(pl[:, 2]))]
    sdf.add_capsule(f, grid, top, top + np.array([0, 0, RB + 3.0]), 6.0, k=2.5)
    return dict(holes=holes, bleed=top)


def cut_dorsal(f, grid, H):
    R_ = P.RAD
    sdf.add_box(f, grid, (-140.0, R_["y_fan0"] - 1.0, R_["centres_z"][1] - 60.5), (140.0, R_["y_rear"], R_["centres_z"][0] + 60.5), op="cut")
    y0 = R_["y_rear"]
    for (x, z) in H["holes"]:
        sdf.add_cyl(f, grid, (x, y0 - 2, z), (x, y0 + 30, z), 1.75, op="cut")
        sdf.add_cyl(f, grid, (x, y0 + 4.2, z), (x, y0 + 30, z), 3.4, op="cut")
    b = H["bleed"]
    top = b + np.array([0, 0, RB + 3.0])
    sl = grid.box(top - 8, top + 8)
    x, y, z = grid.coords(sl)
    f[sl] = np.maximum(f[sl], z - top[2])                                            # flat seat
    sdf.add_cyl(f, grid, top + [0, 0, 1.0], b, 2.1, op="cut")                         # M5 tapping drill (bleed screw + washer)


EXTRA_POINTS = dict(
    pelvis=lambda: np.array([[-131, 15, -0.5], [129, RY + 12, 120.0]]),
    lumbar=lambda: np.vstack([C.S(-131, -12, -34), C.S(124, 236, 4), C.S(-131, 236, -34), C.S(124, -12, 4)]),
    thoracic=lambda: np.vstack([C.S(-131, 214, -34), C.S(110, 214, 4), C.S(-131, 330, -34), C.S(110, 330, 4)]),
    dorsal=lambda: np.array([[-121, 160, J["J4"] - 6], [140, RY + 22, 395.0]]),
)
DRY = dict(pelvis=dry_pelvis, lumbar=dry_lumbar, thoracic=dry_thoracic, dorsal=dry_dorsal)
CUTS = dict(pelvis=cut_pelvis, lumbar=cut_lumbar, thoracic=cut_thoracic, dorsal=cut_dorsal)
SEGMENTS = tuple(V["segments"])


def main(h=0.5, only=None, do_export=True):
    out = {}
    for seg in SEGMENTS:
        if only and seg not in only:
            continue
        f, grid, info = build(seg, h)
        print(seg, json.dumps({k: info[k] for k in ("any_leak", "crosstalk", "pieces", "joints", "terminals")}))
        if do_export:
            meta = part.export_part(f"{P.NAMES['frame']}{seg}", f, grid, MAT, "world", extra=dict(checks=info),
                                    print_faces=500_000, web_faces=70_000, hero_faces=1_400_000, smooth_iters=2)
            out[seg] = meta
            print(seg, json.dumps({k: meta[k] for k in ("volume_cm3", "mass_g", "bbox_mm", "fits_envelope", "cost_usd_jlc_pcbway")}))
        else:
            sdf.mesh(f, grid).export(part.WORK / f"{P.NAMES['frame']}{seg}_c.ply")
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    hh = float(args[0]) if args else 0.5
    main(h=hh, only=args[1:] or None, do_export=("--noexport" not in sys.argv))
