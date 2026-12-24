"""Crown: standing stones set like the points of a broken crown."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from island_kit import *
from island_flora import *

CFG = {
    "seed": 17, "notches": [58, 118, 8], "dip": (-0.018, 0.014), "wind": -24,
    "rim_h": (0.12, 0.22), "rim_back": 0.13,
    "banks": [(1.50, 0.10, 0.95, 0.80, 0, 0.03), (-0.85, 0.05, 0.40, 0.30, 0, -0.01), (0.25, 2.45, 0.6, 0.25, 0, -0.03), (-1.0, -2.0, 0.4, 0.3, 30, 0.0)],
    "boulders": [(-1.85, 0.75, 0.13), (-0.95, -2.12, 0.17), (-0.72, -2.28, 0.10), (1.72, -1.18, 0.16), (1.05, 2.28, 0.12), (-1.52, 1.72, 0.12), (1.88, 1.12, 0.10)],
}
PAL = {
    "sand_low": rgb("#a55d24"), "sand_high": rgb("#e9a957"),
    "strata": np.array([rgb(h) for h in ("#3d3c52", "#323146", "#6b4f34", "#3a394e", "#2c2b40", "#242337", "#1c1b2d")]),
    "vein": rgb("#77748f"), "deep": rgb("#131222"), "rim": rgb("#45445a"), "rim2": rgb("#656479"),
    "pad": rgb("#414256"), "pad2": rgb("#6b6c84"), "brass": rgb("#c9974a"),
}


def menhir(c, h, w, t, yaw, lean, rng, seed, band=True):
    """Tapered standing stone with a chisel point. lean: tilt vector (x, z) at the top."""
    c = np.array(c, f32)
    R = rot_y(yaw)
    N, O = [(0, -1, 0)], [0.10]
    tp = rng.uniform(0.16, 0.24)
    for a, half in ((0, w), (2, t)):
        for s in (-1, 1):
            n = np.zeros(3)
            n[a] = s
            n[1] = tp * (half / h) * 2.0
            n += rng.normal(0, 0.05, 3)
            k = np.linalg.norm(n)
            N.append(n / k)
            O.append(half / k)
    for s, q in ((1, rng.uniform(0.9, 1.3)), (-1, rng.uniform(0.35, 0.6))):       # the point sits off centre
        n = np.array([s * q, 1, rng.uniform(-0.15, 0.15)])
        k = np.linalg.norm(n)
        N.append(n / k)
        O.append((h + s * q * w * 0.15) / k)
    for _ in range(4):
        n = np.array([rng.choice([-1, 1]), rng.uniform(-0.2, 0.9), rng.choice([-1, 1])]) * rng.uniform(0.5, 1, 3)
        n /= np.linalg.norm(n)
        y = rng.uniform(0.25, 0.9) * h
        O.append(float(n[1] * y + abs(n[0]) * w * 0.92 + abs(n[2]) * t * 0.92) * rng.uniform(0.86, 0.97))
        N.append(n)
    N, O = np.array(N, f32), np.array(O, f32)
    L = np.array(lean, f32)

    def local(p):
        q = p - c
        y = np.maximum(q[:, 1], 0)
        q = q.copy()
        q[:, 0] -= L[0] * y / h
        q[:, 2] -= L[1] * y / h
        return q @ R

    def d(p):
        v = local(p) @ N.T - O
        m = v.max(1)
        return (m + 0.010 * np.log(np.exp((v - m[:, None]) / 0.010).sum(1))) * 0.95
    c0, c1, gold = rgb("#605e74"), rgb("#aeabb8"), rgb("#d9a550")

    def bands(q):
        """Two rings and a row of peaks between them."""
        y = q[:, 1] / h
        s = (q[:, 0] + q[:, 2]) * 13
        peak = np.abs((s % 1.0) - 0.5) * 2
        g = np.maximum(step(0.013, 0.006, np.abs(q[:, 1] - 0.50 * h)), step(0.013, 0.006, np.abs(q[:, 1] - 0.66 * h)))
        z = step(0.016, 0.008, np.abs(q[:, 1] - h * 0.53 - peak * 0.10 * h))
        return np.maximum(g, z) if band else np.zeros(len(q), f32)

    def paint(p, n):
        q = local(p)
        b = mix(c0, c1, np.clip(fbm(p, (4, 2.4, 4), seed, 3) * 1.9 - 0.45 + 0.25 * q[:, 1] / h, 0, 1))
        b = mix(b, rgb("#c9b27a"), step(0.60, 0.70, fbm(p, 9, seed + 5, 3)) * 0.55)
        b = mix(b, c0 * 0.55, step(0.12, 0.0, q[:, 1]) * 0.6)
        return mix(b, gold, bands(q) * 0.85)

    def carve(p):
        return 0.014 * (fbm(p, 12, seed + 2, 3) - 0.4) - 0.010 * bands(local(p))
    return Piece(d, c + np.array([L[0] * 0.4, h / 2, L[1] * 0.4], f32), math.hypot(h / 2, w) + 0.10, paint, carve, moss=0.9)


def crown():
    rng = np.random.default_rng(31)
    cx, cz = LAND
    P = []
    pt, cv = masonry("#4a4960", "#7a788e", 5)
    # paving, broken on the side of the fallen stones, around a small bowl
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        if k in (4,):
            continue
        for r, s in ((0.60, 0.15), (0.31, 0.10)):
            x, z = cx + math.cos(a) * r, cz + math.sin(a) * r
            if math.hypot(x / RX, z / RZ) > 0.93:
                continue
            P.append(rock((x, 0.015, z), (s * 0.95, 0.068 + rng.uniform(-0.012, 0.012), r * 0.62 * 0.5), rng, -a, chips=4, tilt=0.05, paint=pt, carve=cv))
    bowl = np.array([cx, 0.09, cz], f32)

    def basin(p):
        q = p - bowl
        r = np.hypot(q[:, 0], q[:, 2])
        out = np.maximum(r - 0.155 - q[:, 1] * 0.25, np.abs(q[:, 1]) - 0.075)
        return np.maximum(out, -(np.linalg.norm(q - np.array([0, 0.13, 0], f32), axis=1) - 0.155))
    P.append(Piece(basin, bowl, 0.23, lambda p, n: mix(pt(p, n), rgb("#d9a550"), step(0.012, 0.005, np.abs(p[:, 1] - 0.135)) * 0.8), cv, moss=0.5))
    # (angle, height, half width, half depth, inward lean); tall ones on the outer side
    for i, (a, h, w, lean) in enumerate(((-98, 0.80, 0.135, 0.05), (-52, 1.06, 0.165, 0.10), (-6, 0.90, 0.150, 0.09), (42, 0.72, 0.140, 0.07), (84, 0.48, 0.120, -0.03))):
        a = math.radians(a)
        r = 0.55
        x, z = cx + 0.02 + math.cos(a) * r, cz + math.sin(a) * r * 1.05
        P.append(menhir((x, 0.0, z), h, w, 0.085, math.pi / 2 - a, (-math.cos(a) * lean, -math.sin(a) * lean), rng, 40 + i))
    # broken stubs and the fallen point
    P.append(menhir((1.03, 0.0, 0.42), 0.24, 0.10, 0.07, 0.6, (0.0, 0.03), rng, 51, band=False))
    P.append(menhir((1.00, 0.0, -0.16), 0.17, 0.10, 0.07, 1.9, (0.02, 0.0), rng, 52, band=False))
    pt2, cv2 = masonry("#605e74", "#aeabb8", 9)
    P.append(rock((0.70, 0.04, 0.12), (0.21, 0.065, 0.10), rng, 0.55, chips=6, tilt=0.10, paint=lambda p, n: mix(pt2(p, n), rgb("#d9a550"), step(0.012, 0.005, np.abs((p[:, 0] - 0.66) * 0.85 - (p[:, 2] - 0.12) * 0.52)) * 0.7), carve=cv2))
    P.append(rock((0.45, 0.02, 0.30), (0.07, 0.05, 0.05), rng, 1.2, chips=6, tilt=0.2, paint=pt2, carve=cv2))
    return P


POSTS = [(30, 0.22, 210), (88, 0.16, 10), (140, 0.24, 330), (202, 0.26, 20), (262, 0.24, 70), (330, 0.26, 170)]
LAMPS = post_lamps(POSTS) + [((LAND[0], 0.16, LAND[1]), 0.55)]

if __name__ == "__main__":
    body, H = base("crown", CFG, crown, PAL, LAMPS)
    G = Garden(body, H, 33, [(1.50, 0.10, 0.74), (0.66, 0.14, 0.24)])
    W, D, taken = plant(G, [(-1.70, -0.80, 0.46), (-0.78, -0.42, 0.38), (-1.62, 1.02, 0.44), (1.74, -0.86, 0.46), (1.52, -1.30, 0.38),
                            (-0.62, -2.30, 0.44), (1.70, 1.86, 0.34), (0.72, 2.10, 0.26)], 16, flower="#c9f5e2", bloom=("#e3d3ff", "#ffffff"))
    bones(D, G.rng, 0.12, G.y(0.12, -0.02) + 0.01, -0.02, 0.32, -0.7)
    W.mesh("wet")
    D.mesh("dry")
    T = fittings(G, POSTS, [(44, 0.4), (76, 0.32), (100, 0.44), (132, 0.5), (156, 0.34), (22, 0.3), (190, 0.4)],
                 [(40, 0.5), (80, 0.6), (104, 0.55), (136, 0.6), (14, 0.5), (172, 0.55)])
    # an ember kept in the bowl
    T.at(LAND[0], 0.13, LAND[1])
    T.ball((0, 0.0, 0), (0.055, 0.032, 0.055), rgb("#fff0cc"), None, 4, 9, 0, a=1.0)
    T.mesh("trim")
    export("crown")
