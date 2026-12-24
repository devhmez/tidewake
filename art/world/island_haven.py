"""Haven: three crooked cottages, a small pier and a rowing boat."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from island_kit import *
from island_flora import *

CFG = {
    "seed": 29, "notches": [64, 124, 183], "dip": (0.012, 0.016), "wind": 8,
    "rim_h": (0.09, 0.19), "rim": 34,
    "banks": [(1.72, 0.14, 0.72, 0.98, 0, 0.082), (-0.95, -0.62, 0.42, 0.30, 0, -0.01), (0.10, 2.45, 0.55, 0.25, 0, -0.03), (-0.9, 0.0, 0.3, 0.25, 0, -0.02)],
    "boulders": [(-1.70, 1.02, 0.15), (-1.82, 0.78, 0.09), (-0.62, -2.30, 0.14), (1.70, -1.20, 0.15), (1.88, 1.10, 0.12), (0.98, 2.25, 0.10)],
}
PAL = {
    "sand_low": rgb("#a96a28"), "sand_high": rgb("#efbb66"),
    "strata": np.array([rgb(h) for h in ("#3a4354", "#2f3748", "#6e5236", "#36404f", "#293242", "#222b3a", "#1a2231")]),
    "vein": rgb("#7c8794"), "deep": rgb("#111826"), "rim": rgb("#48515f"), "rim2": rgb("#6b7480"),
    "pad": rgb("#434e60"), "pad2": rgb("#6f7b8c"), "brass": rgb("#c9974a"),
}


class Cottage:
    """Leaning little house. Everything is modelled upright in local space and bent."""

    def __init__(self, x, z, yaw, w, d, wall, peak, roof, plaster, seed, lean=0.10, chimney=1):
        self.o = np.array([x, 0.06, z], f32)
        self.R = euler(0, yaw, 0)
        self.w, self.d, self.wall, self.peak = w, d, wall, peak
        self.lean, self.seed, self.chimney = lean, seed, chimney
        self.roof, self.plaster = roof, plaster

    def local(self, p):
        q = (p - self.o) @ self.R
        y = q[:, 1]
        q = q.copy()
        q[:, 0] -= self.lean * np.maximum(y, 0) ** 2 / self.peak + 0.012 * np.sin(y * 11 + self.seed)
        q[:, 2] -= 0.02 * np.sin(y * 7 + self.seed * 2)
        return q

    def world(self, a, b, c):
        x = a + self.lean * max(b, 0) ** 2 / self.peak + 0.012 * math.sin(b * 11 + self.seed)
        z = c + 0.02 * math.sin(b * 7 + self.seed * 2)
        return self.o + self.R @ np.array([x, b, z], f32)

    def piece(self, c, half, paint, carve=None, r=0.006, fn=None, moss=0.0):
        half = np.array(half, f32)
        c0 = np.array(c, f32)

        def d(p):
            q = self.local(p)
            if fn:
                return fn(q) * 0.85
            q = np.abs(q - c0) - (half - r)
            return (np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r) * 0.9
        return Piece(d, self.world(*c), float(np.linalg.norm(half)) * 1.1 + 0.04, lambda p, n: paint(self.local(p), p, n),
                     (lambda p: carve(self.local(p), p)) if carve else None, moss=moss)

    def build(self):
        w, d, H, K, s = self.w, self.d, self.wall, self.peak, self.seed
        c0, c1 = rgb(self.plaster), rgb(self.plaster) * np.array([0.62, 0.58, 0.55], f32)
        wood0, wood1 = rgb("#4a3426"), rgb("#7a583c")

        def plaster(q, p, n):
            c = mix(c0, c1, np.clip(fbm(p, 9, s, 3) * 1.5 - 0.55 + step(0.10, 0.0, q[:, 1]) * 0.7, 0, 1))
            stone = q[:, 1] < 0.055 + 0.02 * noise(p, 30, s)
            return np.where(stone[:, None], mix(rgb("#59616d"), rgb("#8a919a"), noise(p, 34, s + 1)), c)
        out = [self.piece((0, H / 2, 0), (w / 2, H / 2 + 0.02, d / 2), plaster, lambda q, p: 0.006 * (fbm(p, 22, s, 2) - 0.5))]
        # gable: a wedge the same width as the walls
        slope = (K - H) / (w / 2 + 0.035)
        L = math.hypot(1, slope)

        def gable(q):
            return np.maximum(np.maximum((np.abs(q[:, 0]) * slope + q[:, 1] - K + 0.03) / L, H - 0.03 - q[:, 1]), np.abs(q[:, 2]) - d / 2 + 0.004)
        out.append(self.piece((0, (H + K) / 2, 0), (w / 2, (K - H) / 2 + 0.03, d / 2), plaster, None, fn=gable))
        # timber frame
        tim = lambda q, p, n: mix(wood0, wood1, noise(p, (30, 8, 30), s + 7))
        for sx in (-1, 1):
            for sz in (-1, 1):
                out.append(self.piece((sx * w / 2, H / 2, sz * d / 2), (0.014, H / 2 + 0.01, 0.014), tim))
        for sz in (-1, 1):
            out.append(self.piece((0, H * 0.99, sz * d / 2), (w / 2 + 0.01, 0.012, 0.013), tim))
            out.append(self.piece((0, (H + K) / 2 - 0.02, sz * d / 2), (0.011, (K - H) / 2 - 0.02, 0.011), tim))
        # roof: two thick sheets with scalloped shingle rows and a sagging ridge
        t = 0.024
        r0, r1 = rgb(self.roof[0]), rgb(self.roof[1])

        def sheet(q):
            sag = 0.028 * (1 - (q[:, 2] / (d / 2 + 0.05)) ** 2)
            v = (np.abs(q[:, 0]) * slope + q[:, 1] - K + sag) / L
            eave = np.abs(q[:, 0]) - (w / 2 + 0.055)
            return np.maximum(np.maximum(np.maximum(v - t, -v - t * 0.4), eave), np.abs(q[:, 2]) - d / 2 - 0.048)

        def rows(q):
            u = np.hypot(q[:, 0], q[:, 1] - K) * 1.0 / 0.052
            r = np.floor(u)
            c = q[:, 2] / 0.050 + 0.5 * (r % 2)
            k = np.floor(c)
            fu, fc = u - r, c - k - 0.5
            lip = fu + 1.1 * fc * fc
            return r, k, np.clip(lip, 0, 1.2)

        def shingle(q, p, n):
            r, k, lip = rows(q)
            h = (r.astype(np.int32) * 57 + k.astype(np.int32) * 131 + s * 17 + (q[:, 0] > 0) * 501) & 65535
            c = mix(r0, r1, _pick(h))
            return mix(c, c * 0.45, step(0.82, 1.0, lip) * 0.8)

        def tiles(q, p):
            return 0.010 * np.clip(rows(q)[2], 0, 0.95)
        out.append(self.piece((0, (H + K) / 2, 0), (w / 2 + 0.07, (K - H) / 2 + 0.07, d / 2 + 0.06), shingle, tiles, fn=sheet, moss=0.35))
        out.append(self.piece((0, K + 0.004, 0), (0.020, 0.020, d / 2 + 0.05), lambda q, p, n: mix(r1, r0, noise(p, 30, 3)) * 0.85,
                              fn=lambda q: np.hypot(q[:, 0], q[:, 1] - K + 0.028 * (1 - (q[:, 2] / (d / 2 + 0.05)) ** 2) - 0.004) - 0.020 + 10 * np.maximum(np.abs(q[:, 2]) - d / 2 - 0.05, 0)))
        # door and frames on the front
        f = d / 2 + 0.004
        dx = -w * 0.20
        out.append(self.piece((dx, 0.088, f), (0.043, 0.088, 0.012), lambda q, p, n: mix(rgb("#5f7f86"), rgb("#36525c"), noise(p, (60, 6, 60), s)), r=0.004))
        for a, b, e, g in ((dx - 0.05, 0.095, 0.009, 0.10), (dx + 0.05, 0.095, 0.009, 0.10), (dx, 0.192, 0.062, 0.011)):
            out.append(self.piece((a, b, f + 0.006), (e, g, 0.012), tim, r=0.003))
        for a, b in self.windows():
            out.append(self.piece((a, b, f + 0.004), (0.050, 0.056, 0.010), tim, r=0.004))
            out.append(self.piece((a, b - 0.056, f + 0.014), (0.058, 0.009, 0.018), tim, r=0.003))
        if self.chimney:
            sx, hz = w * 0.24, -d * 0.16
            brick = lambda q, p, n: mix(rgb("#8a4f3c"), rgb("#5f6570"), step(0.35, 0.65, noise(p, 38, s + 3)))
            top = K + 0.09
            out.append(self.piece((sx, (H + top) / 2, hz), (0.042, (top - H) / 2, 0.042), brick, lambda q, p: 0.010 * noise(p, 40, 6)))
            out.append(self.piece((sx, top, hz), (0.053, 0.014, 0.053), brick))
        return out

    def windows(self):
        w = self.w
        out = [(w * 0.20, 0.125)]
        if self.wall > 0.30:
            out += [(0.0, self.wall + 0.055)]
        return out

    def light(self, T):
        """Warm panes set into the frames, and one on each side wall."""
        f = self.d / 2 + 0.016
        for a, b in self.windows():
            self.pane(T, a, b, f, 0)
        self.pane(T, 0, 0.14, 0, 1)
        self.pane(T, 0, 0.14, 0, -1)

    def pane(self, T, a, b, f, side):
        T.at(*self.world(a if not side else side * self.w / 2, b, f if not side else 0))
        glass = rgb("#fff0cc")
        frame = rgb("#4a3426")
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    du, dv = sx * 0.0195 + u * 0.0165, sy * 0.0225 + v * 0.0195
                    if side:
                        q.append(self.R @ np.array([side * 0.008, dv, -side * du]))
                    else:
                        q.append(self.R @ np.array([du, dv, 0.001]))
                T.add(q, [(0, 1, 2, 3)], glass, 0, a=1.0)
        if side:
            for c, h in (((0, 0.052, 0), (0.012, 0.007, 0.050)), ((0, -0.052, 0), (0.016, 0.007, 0.052)), ((0, 0, 0.044), (0.012, 0.050, 0.007)), ((0, 0, -0.044), (0.012, 0.050, 0.007))):
                yaw = math.degrees(math.atan2(self.R[0, 2], self.R[0, 0]))
                T.slab(self.R @ np.array(c), h, frame, (0, yaw, 0))

    def smoke(self):
        return self.world(self.w * 0.24, self.peak + 0.12, -self.d * 0.16)


def _pick(h):
    from island_kit import _A
    return _A[h]


HOMES = [
    Cottage(1.70, -0.24, -16, 0.40, 0.36, 0.36, 0.76, ("#35566b", "#5c8494"), "#e9dcbd", 3, 0.085),
    Cottage(1.88, 0.34, 20, 0.34, 0.31, 0.24, 0.54, ("#8c4a2c", "#c27a45"), "#e3cfa6", 8, -0.05),
    Cottage(1.53, 0.70, 34, 0.25, 0.24, 0.17, 0.37, ("#7a6a35", "#b59a4e"), "#d9d0bb", 12, 0.05, 0),
]
PIER = [(1.30, 0.42), (0.66, 0.30)]


def village():
    rng = np.random.default_rng(44)
    P = []
    pt, cv = masonry("#4b5564", "#7e8792", 5)
    for x, z, s, h in ((1.68, -0.24, 0.33, 0.075), (1.86, 0.32, 0.29, 0.070), (1.53, 0.70, 0.22, 0.065), (1.42, 0.24, 0.20, 0.066), (1.42, -0.02, 0.16, 0.060)):
        P.append(rock((x, h - 0.09, z), (s, 0.09, s * 0.9), rng, rng.uniform(0, 3), chips=6, tilt=0.05, paint=pt, carve=cv))
    for h in HOMES:
        P += h.build()
    # pier
    a, b = np.array([PIER[0][0], 0, PIER[0][1]]), np.array([PIER[1][0], 0, PIER[1][1]])
    L = np.linalg.norm(b - a)
    ax = (b - a) / L
    sd = np.array([-ax[2], 0, ax[0]])
    yaw = math.degrees(math.atan2(-ax[2], ax[0]))
    n = 12
    for i in range(n):
        c = a + ax * L * (i + 0.5) / n + sd * rng.uniform(-0.008, 0.008)
        pt2, cv2 = timber(sd, "#b49d7e", "#5b4a3d", 60 + i)
        P.append(box((c[0], 0.118 + rng.uniform(-0.004, 0.004), c[2]), (L / n * 0.43, 0.011, 0.105 + rng.uniform(-0.01, 0.01)), (rng.uniform(-2, 2), yaw + rng.uniform(-3, 3), 0), 0.004, pt2, carve=cv2, moss=0.15))
    for t in (0.06, 0.50, 0.96):
        for s in (-1, 1):
            c = a + ax * L * t + sd * s * 0.098
            pt2, cv2 = timber((0, 1, 0), "#8f7860", "#42342b", 80 + int(t * 9) + s)
            P.append(capsule((c[0], -0.15, c[2]), (c[0] + 0.004, 0.165 + 0.03 * rng.random() + (0.04 if t > 0.9 else 0), c[2]), 0.020, 0.017, pt2, carve=cv2, moss=0.6))
    for s in (-1, 1):
        P.append(capsule(tuple(a + sd * s * 0.075 + np.array([0, 0.098, 0])), tuple(b + sd * s * 0.075 + np.array([0, 0.098, 0])), 0.012, 0.012, timber(ax, "#8f7860", "#42342b", 95)[0], moss=0.2))
    # crates and a well-worn stone step
    for (x, z, s, y), k in (((1.33, 0.62, 0.050, 20), 1), ((1.24, 0.56, 0.036, -12), 2)):
        pt2, cv2 = timber((1, 0, 0.2), "#b08a58", "#5d4128", 120 + k)
        P.append(box((x, 0.055 + s, z), (s, s, s), (0, y, 0), 0.006, pt2, carve=cv2, moss=0.1))
    return P


def rowboat():
    """Clinker hull with benches and shipped oars. Origin at the waterline."""
    S = Sprigs(5, trim=True)
    S.at(0, 0, 0)
    L, W = 0.255, 0.098
    n, m = 9, 6
    out0, out1, inn = rgb("#3f7f8c"), rgb("#6fb0b4"), rgb("#d0a873")

    def hull(t, k, inset):
        x = -L + 2 * L * t
        f = math.sin(math.pi * min(max(t * 0.90 + 0.07, 0), 1)) ** 0.62
        w = (W - inset) * f
        a = math.pi * k / m
        sheer = 0.056 + 0.052 * (2 * t - 1) ** 2
        y = -0.040 + inset * 0.8 + (sheer + 0.040) * (1 - math.sin(a)) ** 1.15 if k not in (0, m) else sheer
        return np.array([x * (1 - inset * 0.25), y, -math.cos(a) * w])
    for inset, flip in ((0.0, False), (0.013, True)):
        V, C = [], []
        for i in range(n):
            for k in range(m + 1):
                V.append(hull(i / (n - 1), k, inset))
                top = k in (0, m)
                C.append(inn * (1.1 if top else 0.75) if flip else (rgb("#f0dfba") if top else mix(out0, out1, 0.35 + 0.65 * (k % 2))))
        F = []
        for i in range(n - 1):
            for k in range(m):
                q = (i * (m + 1) + k, i * (m + 1) + k + 1, (i + 1) * (m + 1) + k + 1, (i + 1) * (m + 1) + k)
                F.append(q if flip else tuple(reversed(q)))
        S.add(V, F, np.array(C), 0)
    for sg in (0, m):       # gunwale
        S.tube([hull(i / (n - 1), sg, 0.006) + np.array([0, 0.003, 0]) for i in range(n)], [0.009, 0.009], rgb("#e9d9b4"), rgb("#f6ead0"), 5, (0, 0))
    for x, w in ((-0.09, 0.088), (0.08, 0.090)):
        S.slab((x, 0.030, 0), (0.024, 0.006, w), rgb("#b8976b"))
    for sg in (-1, 1):
        S.tube([(-0.17, 0.052, 0.040 * sg), (0.17, 0.066, 0.052 * sg)], [0.0065, 0.0065], rgb("#c9a874"), rgb("#d9bc8a"), 5, (0, 0))
        S.slab((0.205, 0.067, 0.054 * sg), (0.038, 0.004, 0.015), rgb("#d9bc8a"))
    S.ball((-0.20, 0.050, 0.0), (0.028, 0.016, 0.028), rgb("#d8c08a"), rgb("#8d7440"), 3, 8)     # coil of rope
    ob = S.mesh("boat")
    x, z = BOAT
    ob.location = (x, -z, 0)
    return ob


BOAT = (0.70, 0.62)
POSTS = [(24, 0.24, 200), (92, 0.17, 10), (148, 0.24, 330), (208, 0.25, 20), (300, 0.25, 110)]
LAMPS = post_lamps(POSTS) + [(tuple(HOMES[0].world(0.03, 0.14, 0.27)), 0.42), (tuple(HOMES[1].world(0.03, 0.12, 0.24)), 0.42),
                             (tuple(HOMES[2].world(0.02, 0.10, 0.20)), 0.34), ((PIER[1][0] + 0.04, 0.22, PIER[1][1] + 0.08), 0.5)]

if __name__ == "__main__":
    body, H = base("haven", CFG, village, PAL, LAMPS)
    G = Garden(body, H, 55, [(1.70, 0.12, 0.62), (1.00, 0.38, 0.30), (0.70, 0.62, 0.30), (1.5, 0.72, 0.28)])
    W, D, taken = plant(G, [(-1.75, -0.72, 0.48), (-0.70, -0.52, 0.40), (-1.55, 1.55, 0.36), (1.66, -0.98, 0.42), (-0.35, -2.42, 0.44),
                            (1.62, 1.95, 0.40), (0.55, 2.32, 0.26), (-1.78, 0.52, 0.42)], 13, flower="#ffe27a", bloom=("#ffffff", "#ffd0e6"), lilies=14)
    bones(D, G.rng, 0.08, G.y(0.08, 0.05) + 0.01, 0.05, 0.30, 0.2)
    W.mesh("wet")
    D.mesh("dry")
    T = fittings(G, POSTS, [(40, 0.42), (76, 0.40), (104, 0.36), (136, 0.5), (160, 0.4), (12, 0.34), (196, 0.4), (112, 0.5)],
                 [(48, 0.55), (84, 0.6), (108, 0.5), (140, 0.6), (18, 0.5)])
    for h in HOMES:
        h.light(T)
    # storm lamp at the end of the pier and a washing line between the houses
    b = np.array([PIER[1][0], 0, PIER[1][1]])
    lantern(T, G.rng, b[0] + 0.02, 0.12, b[2] + 0.10, 0.17, (0.0, 0.0), 0.05, 2.6)
    p, q = HOMES[0].world(0.16, 0.36, 0.20), HOMES[1].world(-0.10, 0.27, 0.17)
    T.at(0, 0, 0)
    line = [p + (q - p) * t - np.array([0, 0.05 * math.sin(math.pi * t), 0]) for t in np.linspace(0, 1, 7)]
    T.tube(line, [0.0035, 0.0035], rgb("#cdbb98"), rgb("#cdbb98"), 3, (0, 0))
    for i, c in ((2, "#e9dcc0"), (3, "#7fa3b5"), (4, "#d9a35a")):
        o, s = line[i], (line[i + 1] - line[i]) * 0.38
        T.phase = i * 0.21
        T.add([o - s, o + s, o + s * 0.9 - np.array([0, 0.062, 0]), o - s * 0.9 - np.array([0, 0.070, 0])], [(0, 1, 2, 3)], rgb(c), [0.0, 0.0, 0.8, 0.8])
    T.mesh("trim")
    rowboat()
    print("SMOKE", [tuple(round(float(v), 3) for v in h.smoke()) for h in HOMES if h.chimney])
    export("haven")
