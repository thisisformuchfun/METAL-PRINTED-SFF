"""Clearance checks for the V2 canal network:  /opt/venv/bin/python -m design.v2check [--plot] [--v3]

  - canal to canal (different runs): centrelines >= 2 r + 4 mm, so at least 4 mm of metal between bores
  - wet bones to everything the machine carries (boards, blocks, riser, heart, pump, radiators, PSU,
    the screw holes of the board and GPU standoffs): bone surface >= 1.5 mm away
  - V3 (pump top fused into the frame): the two canals that run into the heart are allowed inside the heart
    body, which is now frame; against the pump motor they keep >= 2 mm of metal under the canal
"""
from __future__ import annotations

import sys

import numpy as np

from . import canals as C
from . import params as P

V = P.WET
E = np.array([P.E_X, P.E_S, P.E_N])            # rows: e_x, e_s, e_n
O = np.array(P.SHOW_O)


def to_show(p):
    return (np.asarray(p) - O) @ E.T


def keepouts():
    """(name, kind, data): 'show' boxes in (x, s, n), 'world' boxes, 'axis' = cylinder (show a, b, r)."""
    K = []
    g0x, g0s = P.GPU_AT["x0"], P.GPU_AT["s0"]
    K.append(("GPU PCB (+ back parts)", "show", (g0x, g0s, -4.0), (g0x + P.GPU["pcb_l"], g0s + P.GPU["pcb_h"], 0.0)))
    K.append(("GPU block", "show", (g0x + 17.5, g0s + 1.5, 0.0), (g0x + 226.2, g0s + 125.5, 27.0)))
    b0x, b0s = P.BOARD_AT["x0"], P.BOARD_AT["s0"]
    K.append(("board PCB", "show", (b0x, b0s, -3.0), (b0x + 170, b0s + 170, 0.0)))
    K.append(("board front parts", "show", (b0x, b0s, 0.0), (b0x + 170, b0s + 170, 36.0)))
    K.append(("PCIe riser", "show", (-96.0, 140.0, -12.0), (0.0, 186.0, 34.0)))
    K.append(("riser behind GPU", "show", (-96.0, 0.0, -12.0), (0.0, 151.0, -5.0)))
    cx, cs = P.HEART["centre_show"]
    K.append(("pump body", "show", (cx - 31, cs - 31, -38.0), (cx + 31, cs + 31, 0.0)))
    K.append(("heart body", "show", (cx - 32, cs - 47, 3.5), (cx + 34, cs + 70, 45.0)))
    R = P.RAD
    K.append(("radiators + fans", "world", (-140.0, R["y_fan0"], R["centres_z"][1] - 60.5), (140.0 + 0.0, R["y_rear"], R["centres_z"][0] + 60.5)))
    lo = np.array(P.PSU["lo"])
    K.append(("PSU", "world", tuple(lo), tuple(lo + np.array(P.PSU["size"]))))
    for (x, y) in P.BOARD["holes"]:
        K.append((f"board standoff {x:.0f},{y:.0f}", "axis", (b0x + x, b0s + y, -11.6), (b0x + x, b0s + y, 0.0), 1.25 + 2.0))
    for nm in P.GPU_BLOCK["frame_holes"]:
        xg, yg = P.GPU["mec"][nm]
        K.append((f"GPU standoff {nm}", "axis", (g0x + xg, g0s + yg, -20.0), (g0x + xg, g0s + yg, 0.0), 1.7 + 2.0))
    return K


def dist_box(pts, lo, hi):
    lo, hi = np.asarray(lo), np.asarray(hi)
    c = (lo + hi) / 2
    h = (hi - lo) / 2
    q = np.abs(pts - c) - h
    out = np.linalg.norm(np.maximum(q, 0.0), axis=1)
    inside = np.minimum(np.max(q, axis=1), 0.0)
    return out + inside


def dist_seg(pts, a, b):
    a, b = np.asarray(a), np.asarray(b)
    ab = b - a
    t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)


def check(verbose=True):
    R, T = C.runs()
    rb, rc = V["bone_r"], V["canal_r"]
    if V["bone_teardrop"]:                       # the teardrop bone reaches higher on its roof side: take that everywhere
        rb = max(rb, rc * V["canal_flat"] + V["bone_wall"])
    worst = []
    names = list(R)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = R[a]["pl"], R[b]["pl"]
            d = np.min(np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2))
            ok = d >= 2 * rc + 4.0
            worst.append((f"canal {a}-{b}", d - (2 * rc + 4.0), ok))
    fused = {k for k, r in R.items() if T[r["start"]]["fused"] or T[r["end"]]["fused"]}
    for name, kind, *data in keepouts():
        for k, r in R.items():
            pl = r["pl"]
            if k in fused and name == "heart body":
                continue
            if kind == "show":
                d = dist_box(to_show(pl), *data)
            elif kind == "world":
                d = dist_box(pl, *data)
            else:
                d = dist_seg(to_show(pl), data[0], data[1]) - data[2]
            # the last few mm at an organ terminal are allowed to approach that organ
            dd = d[6:-6] if len(d) > 14 else d
            m = float(np.min(dd))
            margin = m - ((rc + 2.0) if (k in fused and name == "pump body") else (rb + 1.5))
            if margin < 0:
                j = int(np.argmin(dd)) + (6 if len(d) > 14 else 0)
                xs = to_show(pl[j:j + 1])[0]
                worst.append((f"{k} vs {name} @ x{xs[0]:.0f} s{xs[1]:.0f} n{xs[2]:.0f}", margin, False))
    if verbose:
        for w in sorted(worst, key=lambda w: w[1]):
            if not w[2] or w[1] < 2:
                print(f"  {'OK ' if w[2] else 'BAD'} {w[0]:44s} margin {w[1]:6.1f} mm")
        print("clearance:", "all clear" if all(w[2] for w in worst) else "PROBLEMS")
    return worst


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R, T = C.runs()
    cols = dict(K="tab:red", R="tab:orange", M="tab:blue", H="tab:green", P="tab:purple")
    fig, axs = plt.subplots(1, 3, figsize=(21, 8))
    views = [("front (x, s)", lambda p: to_show(p)[:, [0, 1]]), ("side (y, z)", lambda p: p[:, [1, 2]]), ("top (x, y)", lambda p: p[:, [0, 1]])]
    for ax, (title, fn) in zip(axs, views):
        for name, kind, *data in keepouts():
            if kind in ("show", "world"):
                lo, hi = np.array(data[0]), np.array(data[1])
                corners = np.array([[lo[0], lo[1], lo[2]], [hi[0], hi[1], hi[2]]])
                if (kind == "show") == (title.startswith("front")):
                    c2 = corners[:, [0, 1]] if title.startswith("front") else None
                if kind == "show":
                    cs = np.array([[x, s, n] for x in (lo[0], hi[0]) for s in (lo[1], hi[1]) for n in (lo[2], hi[2])])
                    w = O + cs @ E
                else:
                    w = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
                q = fn(w)
                ax.add_patch(plt.Rectangle(q.min(axis=0), *(q.max(axis=0) - q.min(axis=0)), fill=False, ec=(0.5, 0.5, 0.5), lw=0.6))
        for k, r in R.items():
            q = fn(r["pl"])
            ax.plot(q[:, 0], q[:, 1], "-", color=cols[k], lw=2.5, label=f"{k}: {r['start']} -> {r['end']}")
        for tn, t in T.items():
            q = fn(np.array([t["face"]]))
            ax.plot(q[0, 0], q[0, 1], "ko", ms=3)
        ax.set_title(title)
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=8, loc="lower right")
    plt.tight_layout()
    plt.savefig(path, dpi=60)


if __name__ == "__main__":
    check()
    if "--plot" in sys.argv:
        plot(f"build/{P.GEN}/canals.png")
