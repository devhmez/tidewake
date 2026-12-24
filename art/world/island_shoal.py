"""Shoal: a sandbar that caught a small ship long ago."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from island_kit import *
from island_flora import *

CFG = {
    "seed": 5, "notches": [72, 131, 171], "rim": 34, "dip": (0.022, -0.010), "wind": 32,
    "banks": [(1.42, 0.16, 1.05, 0.62, 40, 0.062), (-0.95, -0.55, 0.55, 0.35, 20, 0.0), (0.35, 2.35, 0.5, 0.28, 0, -0.02)],
    "boulders": [(-1.62, 0.95, 0.17), (-1.78, 0.72, 0.10), (1.72, -0.98, 0.18), (1.55, -1.22, 0.10), (-0.55, -2.32, 0.12),
                 (0.88, 2.22, 0.11), (1.86, 0.92, 0.11)],
}
PAL = {
    "sand_low": rgb("#a8641f"), "sand_high": rgb("#edb158"),
    "strata": np.array([rgb(h) for h in ("#2f3b57", "#27324a", "#6f4e34", "#2c3852", "#212b43", "#1c263c", "#182035")]),
    "vein": rgb("#5f7299"), "deep": rgb("#10172c"), "rim": rgb("#36425c"), "rim2": rgb("#505d79"),
    "pad": rgb("#3b4761"), "pad2": rgb("#62708d"), "brass": rgb("#c9974a"),
}


def wreck():
    """Keel, ribs, stem and a broken mast, heeled over in the sand."""
    s = np.array([0.90, 0.0, 0.62])
    b = np.array([1.97, 0.0, -0.26])
    L = b - s
    n = np.linalg.norm(L)
    ax = L / n
    side = np.array([-ax[2], 0, ax[0]])
    heel = math.radians(-11)
    up = np.array([0, 1, 0]) * math.cos(heel) + side * math.sin(heel)
    out = side * math.cos(heel) - np.array([0, 1, 0]) * math.sin(heel)
    W = world_of(s + np.array([0, -0.02, 0]), ax, up, out)
    P = []

    def wood(a, c, r0, r1, seed, light="#b09a7c", dark="#57453a", sq=None, seg=6, mid=None):
        pts = [a, c] if mid is None else [a] + mid + [c]
        pt, cv = timber(np.array(c) - np.array(a), light, dark, seed)
        P.extend(beam([W(*q) for q in pts], [r0, r1], seg if mid else 1, pt, sq, carve=cv, moss=0.35))
    # keel and stem
    wood((-0.02, -0.05, 0), (n * 0.9, 0.0, 0), 0.05, 0.05, 1, "#8d7862", "#46382f")
    wood((n * 0.80, 0.03, 0), (n + 0.10, 0.93, 0), 0.058, 0.034, 2, "#bda584", "#5a473b", (ax, 1.0), 8, [(n * 1.03, 0.08, 0), (n * 0.98, 0.55, 0)])
    st = [0.06, 0.23, 0.40, 0.57, 0.73, 0.87]
    H = [0.20, 0.27, 0.36, 0.52, 0.62, 0.66]
    B = [0.25, 0.32, 0.36, 0.36, 0.30, 0.19]
    snap = {(1, -1): 0.8, (3, -1): 0.66, (2, 1): 0.75, (4, 1): 0.66, (5, 1): 0.9}
    for i, t in enumerate(st):
        for sg in (-1, 1):
            if i == 0 or (sg == 1 and i < 2):       # the stern has rotted away
                continue
            k = snap.get((i, sg), 1.0)
            h, w = H[i] * (1.0 if sg < 0 else 0.82), B[i]
            if sg < 0:
                curve = [(t * n, 0.0, 0), (t * n, 0.0, -w * 1.35), (t * n + 0.01, h * 0.6, -w * 1.28), (t * n + 0.03, h, -w * 0.86)]
            else:
                curve = [(t * n, -0.06, w * 0.55), (t * n, -0.02, w * 1.12), (t * n + 0.02, h * 0.55, w * 1.30), (t * n + 0.05, h, w * 1.10)]
            full = bezier(curve, 12)
            m = max(3, int(round(12 * k)))
            pt, cv = timber(up, "#cbb491", "#5d4a3d", 10 + i * 2 + sg)
            R = np.linspace(0.050, 0.034, 13)
            for j in range(m):
                P.append(capsule(W(*full[j]), W(*full[j + 1]), R[j], R[j + 1], pt, (ax, 0.72), carve=cv, k=0.02, moss=0.3))
    # strakes still nailed to the far side
    for r, (h0, h1), (i0, i1) in ((0, (0.14, 0.17), (2, 5)), (1, (0.25, 0.30), (2, 5)), (2, (0.40, 0.44), (4, 5))):
        for i in range(i0, i1):
            def q(j, hh):
                f = hh / H[j]
                return (st[j] * n, hh, -B[j] * (1.12 - 0.20 * f * f) - 0.03)
            t0, t1 = h0 + (h1 - h0) * (i - i0) / (i1 - i0), h0 + (h1 - h0) * (i + 1 - i0) / (i1 - i0)
            if h1 * 0.98 > H[i]:
                continue
            wood(q(i, t0), q(i + 1, t1), 0.050, 0.050, 40 + r * 7 + i, "#8f7a62", "#43352e", (out, 0.36))
    # mast stump leaning back with a broken yard
    a, c = W(n * 0.46, 0.03, -0.02), np.array([1.80, 0.98, -0.12])
    pt, cv = timber(c - a, "#c4ad8b", "#604c3e", 71)
    P += beam([a, (a + c) / 2 + np.array([0.02, 0, 0.02]), c], [0.043, 0.030], 4, pt, carve=cv, moss=0.1)
    m = a + (c - a) * 0.76
    pt, cv = timber((1, 0.25, 0.5), "#b49c7b", "#57443a", 72)
    P.append(capsule(m - np.array([0.20, 0.07, 0.11]), m + np.array([0.23, 0.06, 0.12]), 0.024, 0.017, pt, carve=cv, moss=0.1))
    for q in (0.0, 0.03, 0.06):       # rope lashing
        P.append(capsule(m + np.array([-0.035, q - 0.03, -0.0]), m + np.array([0.045, q - 0.03, 0.0]), 0.040, 0.040, lambda p, n: mix(rgb("#8a7349"), rgb("#d9c08a"), noise(p, 60, 2)), moss=0))
    # loose planks and a keg on the bar
    for (x, z, yaw, l), sd in (((1.02, 0.96, 24, 0.24), 81), ((0.72, 0.34, -38, 0.19), 82), ((2.0, 0.40, 70, 0.17), 83)):
        ax_ = rot_y(math.radians(yaw)) @ np.array([1, 0, 0])
        pt, cv = timber(ax_, "#a8927a", "#4f4037", sd)
        P.append(box((x, 0.072, z), (l, 0.016, 0.045), (0, yaw, 3), 0.006, pt, carve=cv, moss=0.2))
    k = np.array([1.70, 0.13, 0.62])
    kax = np.array([0.75, 0.10, 0.62])
    kax /= np.linalg.norm(kax)
    pt, cv = timber(kax, "#a9805a", "#523828", 91)

    def keg(p):
        q = p - k
        t = q @ kax
        r = np.linalg.norm(q - t[:, None] * kax, axis=1)
        return np.maximum(r - (0.098 - 1.35 * t * t), np.abs(t) - 0.125) * 0.9

    def keg_paint(p, n):
        t = (p - k) @ kax
        hoop = (np.abs(np.abs(t) - 0.072) < 0.013)
        return np.where(hoop[:, None], mix(rgb("#4a4a52"), rgb("#8d5a3a"), noise(p, 30, 3)), pt(p, n))
    P.append(Piece(keg, k, 0.18, keg_paint, lambda p: 0.006 * (np.abs(np.abs((p - k) @ kax) - 0.072) < 0.013) + cv(p) * 0.6, moss=0.2))
    # an old anchor half sunk between the pads
    o = np.array([0.56, 0.02, 0.24])
    A = world_of(o, (0.86, 0.10, -0.50), (-0.12, 0.99, 0.0), (0.50, 0.05, 0.86))
    for a, c, r in (((-0.24, 0.075, 0), (0.15, 0.045, 0), 0.021), ((-0.19, 0.075, -0.10), (-0.19, 0.075, 0.10), 0.015)):
        P.append(capsule(A(*a), A(*c), r, r, iron, k=0.008, moss=0.3))
    P += beam([A(0.06, 0.13, -0.17), A(0.19, 0.03, -0.09), A(0.19, 0.03, 0.09), A(0.06, 0.13, 0.17)], [0.014, 0.024, 0.014], 8, iron, moss=0.3)
    for sg in (-1, 1):
        P.append(capsule(A(0.045, 0.14, 0.155 * sg), A(0.105, 0.10, 0.165 * sg), 0.034, 0.012, iron, moss=0))
    c = A(-0.275, 0.08, 0)
    P.append(Piece(lambda p: np.hypot(np.hypot((p - c)[:, 0], (p - c)[:, 2]) - 0.036, (p - c)[:, 1]) - 0.010, c, 0.06, iron, moss=0))
    return P


POSTS = [(14, 0.24, 200), (98, 0.17, 20), (152, 0.24, 330), (214, 0.26, 160), (322, 0.26, 160)]
LAMPS = post_lamps(POSTS)

if __name__ == "__main__":
    body, H = base("shoal", CFG, wreck, PAL, LAMPS)
    G = Garden(body, H, 21, [(1.45, 0.18, 0.66), (0.56, 0.24, 0.26)])
    W, D, taken = plant(G, [(-1.72, -0.75, 0.50), (-1.55, -0.98, 0.42), (-0.72, -0.62, 0.40), (1.72, -0.72, 0.52), (1.55, -0.92, 0.40),
                            (1.60, 1.98, 0.40), (-1.52, 1.42, 0.36), (-0.95, -2.12, 0.42), (0.95, 0.75, 0.24), (0.62, 2.25, 0.26)], 15)
    bones(D, G.rng, 0.10, G.y(0.10, 0.12) + 0.01, 0.12, 0.36, 0.5)
    W.mesh("wet")
    D.mesh("dry")
    T = fittings(G, POSTS, [(60, 0.42), (84, 0.34), (108, 0.5), (119, 0.3), (148, 0.4), (30, 0.36), (8, 0.3), (186, 0.4)],
                 [(52, 0.55), (92, 0.62), (118, 0.5), (146, 0.55), (20, 0.5), (168, 0.5)])
    T.mesh("trim")
    export("shoal")
