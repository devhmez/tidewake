"""Dune Fox: slim and springy, all ears, with little suns down its brush tail."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ORANGE, RUST, ROSE, CREAM = "#e08f42", "#a94f2b", "#b3616a", "#fbeccb"
PLUM, INK, GOLD, SUNLIT = "#472636", "#1b1118", "#f3b64a", "#f7c077"


# ------------------------------------------------------------------ helpers
class Crew(Creature):
    """Kit creature plus planted feet and padded textures."""

    def _chunk(self):
        self.ob.data.validate()  # decimation can leave a doubled face
        super()._chunk()

    def _save(self, name, a, raw=False):
        # Grow painted texels into the unpainted gutter so mipmaps never pull in grey.
        void = (a[..., 1] == 0) if raw else (a == 0.5).all(-1)
        a = a.copy()
        for _ in range(12):
            if not void.any():
                break
            acc, cnt = np.zeros_like(a), np.zeros(void.shape)
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                ok = ~np.roll(void, s, ax)
                acc += np.roll(a, s, ax) * ok[..., None]
                cnt += ok
            fill = void & (cnt > 0)
            a[fill] = acc[fill] / cnt[fill][:, None]
            void = void & ~fill
        super()._save(name, a, raw)

    def plant(self, legs):
        """legs: [(lower leg bone, foot bone)]. The foot hangs from the root, so it stays
        where it is keyed while the body moves; IK folds the leg and the export bakes it."""
        for low, foot in legs:
            c = self.rig.pose.bones[low].constraints.new("IK")
            c.target, c.subtarget, c.chain_count = self.rig, foot, 2


def sides(bones):
    """Add the _r twin of every _l bone."""
    f = lambda v: (-v[0], v[1], v[2])
    for n in list(bones):
        if n.endswith("_l"):
            h, t, p = bones[n]
            bones[n[:-2] + "_r"] = (f(h), f(t), p[:-2] + "_r" if p.endswith("_l") else p)
    return bones


def both(name, r=(0, 0, 0), l=None, s=None):
    """The same gesture on both sides, mirrored across X."""
    out = {}
    for tag, m in (("_l", 1), ("_r", -1)):
        d = {"r": (r[0], r[1] * m, r[2] * m)}
        if l:
            d["l"] = (l[0] * m, l[1], l[2])
        if s:
            d["s"] = s
        out[name + tag] = d
    return out


def spline(P, n):
    """Even samples along a Catmull-Rom curve through P."""
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    fine = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.linspace(0, 1, 24, endpoint=False):
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine = np.array(fine + [P[-1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, L[-1], n + 1), L, fine[:, k]) for k in range(3)], 1)


# ------------------------------------------------------------------ skeleton
TAIL = [(0, 0.330, 0.500), (0, 0.480, 0.425), (0, 0.655, 0.480), (0, 0.755, 0.700), (0, 0.700, 0.935), (0.0, 0.640, 1.110), (0.0, 0.665, 1.270)]
bones = sides({
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "body": ((0, 0.24, 0.50), (0, 0.02, 0.50), "root"),
    "chest": ((0, 0.02, 0.50), (0, -0.20, 0.54), "body"),
    "neck": ((0, -0.18, 0.59), (0, -0.32, 0.76), "chest"),
    "head": ((0, -0.32, 0.77), (0, -0.66, 0.77), "neck"),
    "eye_l": ((0.140, -0.550, 0.890), (0.21, -0.62, 0.91), "head"),
    "ear1_l": ((0.128, -0.300, 0.965), (0.162, -0.279, 1.190), "head"),
    "ear2_l": ((0.162, -0.279, 1.190), (0.200, -0.256, 1.440), "ear1_l"),
    "tail1": (TAIL[0], TAIL[1], "body"),
    "tail2": (TAIL[1], TAIL[2], "tail1"),
    "tail3": (TAIL[2], TAIL[3], "tail2"),
    "tail4": (TAIL[3], TAIL[4], "tail3"),
    "tail5": (TAIL[4], TAIL[6], "tail4"),
    "legf1_l": ((0.110, -0.150, 0.425), (0.122, -0.105, 0.245), "chest"),
    "legf2_l": ((0.122, -0.105, 0.245), (0.122, -0.185, 0.080), "legf1_l"),
    "footf_l": ((0.122, -0.185, 0.080), (0.122, -0.300, 0.080), "root"),
    "legb1_l": ((0.120, 0.255, 0.440), (0.138, 0.150, 0.265), "body"),
    "legb2_l": ((0.138, 0.150, 0.265), (0.132, 0.290, 0.080), "legb1_l"),
    "footb_l": ((0.132, 0.290, 0.080), (0.132, 0.175, 0.080), "root"),
})
LEGS = [("leg%s2_%s" % (a, b), "foot%s_%s" % (a, b)) for a in "fb" for b in "lr"]

# ------------------------------------------------------------------ tail
TN = 20
TP = spline(np.array(TAIL), TN)
TU = np.linspace(0, 1, TN + 1)
TRAD = np.interp(TU, [0, 0.14, 0.32, 0.50, 0.68, 0.82, 0.92, 1.0], [0.045, 0.070, 0.135, 0.165, 0.150, 0.108, 0.058, 0.010])
_knots = np.array([0, 0.14, 0.32, 0.50, 0.70, 1.0])  # where the tail joints fall along the curve


def tail_shapes(grow=0.0):
    out = [cone(TP[i], TP[i + 1], TRAD[i] + grow, TRAD[i + 1] + grow, ORANGE,
                "tail%d" % min(5, np.searchsorted(_knots, (TU[i] + TU[i + 1]) / 2)), k=0.05 if i == 0 else 0.02) for i in range(TN)]
    # Loose locks break the outline and point toward the tip.
    for u, a, size in ((0.26, 180, 0.070), (0.40, 180, 0.090), (0.48, 115, 0.080), (0.48, 245, 0.080), (0.55, 180, 0.085), (0.64, 75, 0.070),
                       (0.64, 285, 0.070)):
        i = int(u * TN)
        t = TP[i + 1] - TP[i]
        t /= np.linalg.norm(t)
        side = np.array([1.0, 0, 0])
        inner = np.cross(side, t)          # toward the head
        d = side * math.sin(math.radians(a)) + inner * math.cos(math.radians(a))
        c = TP[i] + d * TRAD[i] * 0.62
        out.append(cone(c, c + d * 0.052 + t * 0.205, size + grow, 0.012 + grow, ORANGE,
                        "tail%d" % min(5, np.searchsorted(_knots, u)), k=0.045))
    return out


def tail_u(p):
    """0..1 along the tail and distance from its centre line."""
    best, u = np.full(len(p), 9.0), np.zeros(len(p))
    for i in range(TN):
        a, ab = TP[i], TP[i + 1] - TP[i]
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(p - a - t[:, None] * ab, axis=1)
        m = d < best
        best, u = np.where(m, d, best), np.where(m, TU[i] + t / TN, u)
    return u, best


# ------------------------------------------------------------------ coat
coat = [
    ellipsoid((0, -0.115, 0.520), (0.165, 0.200, 0.190), ORANGE, "chest"),
    ellipsoid((0, 0.060, 0.505), (0.132, 0.230, 0.140), ORANGE, "body", k=0.08),
    ellipsoid((0, 0.225, 0.500), (0.165, 0.170, 0.172), ORANGE, "body", k=0.07),
    cone((0, -0.170, 0.600), (0, -0.330, 0.800), 0.140, 0.150, ORANGE, "neck", k=0.07),
    # Bib: three soft points of chest fur.
    cone((0, -0.260, 0.600), (0, -0.375, 0.430), 0.095, 0.014, CREAM, "chest", k=0.05),
    ellipsoid((0, -0.385, 0.870), (0.255, 0.220, 0.205), ORANGE, "head", k=0.05),
    cone((0, -0.520, 0.812), (0, -0.715, 0.772), 0.118, 0.052, ORANGE, "head", k=0.06),
] + mirror([
    cone((0.055, -0.250, 0.580), (0.110, -0.335, 0.450), 0.080, 0.012, CREAM, "chest", k=0.04),
    # Cheek ruff, two points.
    cone((0.160, -0.420, 0.810), (0.345, -0.345, 0.735), 0.095, 0.012, CREAM, "head", k=0.05),
    cone((0.130, -0.400, 0.770), (0.255, -0.330, 0.655), 0.085, 0.012, CREAM, "head", k=0.05),
    ellipsoid((0.140, -0.500, 0.955), (0.090, 0.075, 0.040), ORANGE, "head", rot=(-28, -10, 18), k=0.07),
    # Front legs: straight and fine.
    cone((0.100, -0.140, 0.470), (0.122, -0.105, 0.245), 0.092, 0.052, ORANGE, "legf1_l", k=0.05),
    cone((0.122, -0.105, 0.245), (0.122, -0.180, 0.075), 0.050, 0.043, PLUM, "legf2_l", k=0.03),
    ellipsoid((0.122, -0.212, 0.046), (0.062, 0.086, 0.050), PLUM, "footf_l", k=0.03),
    # Hind legs: springy haunch and hock.
    ellipsoid((0.120, 0.225, 0.420), (0.090, 0.135, 0.150), ORANGE, "legb1_l", rot=(-25, 0, 0), k=0.05),
    cone((0.125, 0.200, 0.370), (0.138, 0.150, 0.265), 0.085, 0.060, ORANGE, "legb1_l", k=0.04),
    cone((0.138, 0.150, 0.265), (0.132, 0.290, 0.085), 0.056, 0.040, PLUM, "legb2_l", k=0.03),
    ellipsoid((0.132, 0.262, 0.046), (0.062, 0.088, 0.050), PLUM, "footb_l", k=0.03),
]) + [box((0, 0, -0.5), (2, 2, 0.5), PLUM, "root", r=0.0, k=0.010, cut=True)]

EAR_B, EAR_L = np.array([0.128, -0.300, 0.955]), 0.500
EAR_A = np.array([0.150, 0.090, 1.0]) / np.linalg.norm([0.150, 0.090, 1.0])
EAR_N = np.array([0.55, -0.83, 0.0])
EAR_N -= EAR_A * (EAR_N @ EAR_A)
EAR_N /= np.linalg.norm(EAR_N)
EAR_S = np.cross(EAR_A, EAR_N)


def ear_local(p):
    """Position on the ear: x across, t 0..1 base to tip, z out of the cup, and the half width there."""
    q = p - EAR_B
    x, y, z = q @ EAR_S, q @ EAR_A, q @ EAR_N
    t = np.clip(y / EAR_L, 0, 1)
    w = 0.154 * np.sqrt(np.clip(t * 3.2 + 0.42, 0, 1)) * (1 - t) ** 0.72 + 0.006
    return x, y, t, z, w


def ear_field(p):
    """A cupped leaf: turned a third outward so it reads as a triangle from either seat."""
    x, y, t, z, w = ear_local(p)
    bowl = z - 2.6 * x * x * (1 - 0.5 * t) + 0.030
    thick = 0.030 * (1 - 0.55 * t)
    flat = (np.abs(x) - w) * 0.80
    e = np.abs(bowl) / np.sqrt(1 + (5.2 * x) ** 2) - thick * np.sqrt(np.clip(1 - (np.abs(x) / (w + 0.02)) ** 4, 0.06, 1))
    k = 0.020
    h = np.clip(0.5 + 0.5 * (flat - e) / k, 0, 1)
    d = e * (1 - h) + flat * h + k * h * (1 - h)
    return np.maximum(d, np.maximum(y - EAR_L, -0.05 - y))


def ear_half(lo, hi):
    """The same ear owned by one bone; the pair blends at the fold."""
    def fn(p):
        y = (p - EAR_B) @ EAR_A / EAR_L
        return np.maximum(ear_field(p), np.maximum(lo - y, y - hi) * EAR_L)
    return fn


ears = mirror([Shape(ear_half(-1, 0.46), ORANGE, "ear1_l"), Shape(ear_half(0.44, 2), ORANGE, "ear2_l", k=0.004)])


def fur(p, n, c):
    """Short brushed strokes that follow the coat, shared by every furry part."""
    s = noise(p * np.array([1.0, 0.35, 0.55]), 34, 12) - 0.5
    return np.clip(c * (1 + s * 0.16)[:, None], 0, 1)


def coat_paint(p, n, base):
    ax = np.abs(p[:, 0])
    wob = fbm(p, 11, 2) - 0.5
    zig = np.abs(((ax * 9 + p[:, 1] * 7) % 1) - 0.5) * 2 - 0.5
    c = mix(rgb(ORANGE)[None] * np.ones((len(p), 1)), rgb(SUNLIT), step(0.15, 0.95, n[:, 2]) * 0.55)
    c = mix(c, rgb(ROSE), step(0.05, -0.75, n[:, 2] + wob * 0.4) * 0.72)
    head = p[:, 1] < -0.34
    trunk = (p[:, 2] > 0.34) & ~(head & (p[:, 2] > 0.62))
    # Saddle stripe down the spine.
    sad = step(0.070, 0.045, ax + wob * 0.05) * step(0.3, 0.7, n[:, 2]) * trunk
    c = mix(c, rgb(RUST), sad * 0.70)
    # Dry-grass dapples loosen the saddle's edge over the ribs and haunch.
    dap = step(0.60, 0.70, noise(p * np.array([1, 0.75, 1.5]), 13, 17)) * step(0.17, 0.10, ax) * step(0.46, 0.56, p[:, 2]) * step(-0.12, -0.02, p[:, 1])
    c = mix(c, rgb(RUST), dap * trunk * 0.42)
    # Cream bib and belly.
    bib = step(0.105, 0.080, ax + wob * 0.05 + np.maximum(0, p[:, 2] - 0.60) * 0.25) * step(-0.17, -0.22, p[:, 1]) * step(0.1, -0.15, n[:, 1])
    belly = step(-0.62, -0.80, n[:, 2] + wob * 0.3) * (np.abs(p[:, 1]) < 0.2)
    c = mix(c, rgb(CREAM), np.maximum(bib, belly * 0.8) * trunk)
    # Face: cream cheeks and muzzle sides, a rust blaze over the brow.
    q = p - np.array([0, -0.385, 0.87])
    line = 0.868 - 0.25 * np.clip(-0.60 - p[:, 1], -0.1, 0.2) - 0.62 * np.maximum(0, 0.10 - ax) + wob * 0.05 + zig * 0.012
    cheek = step(0.012, -0.012, p[:, 2] - line) * (p[:, 1] < -0.30) * (p[:, 2] > 0.60)
    c = mix(c, rgb(CREAM), cheek)
    c = mix(c, rgb(ROSE), step(0.74, 0.66, p[:, 2]) * cheek * 0.55)
    blaze = step(0.052, 0.034, ax + wob * 0.03 - q[:, 2] * 0.10) * step(0.10, 0.45, n[:, 2]) * step(-0.60, -0.50, p[:, 1]) * head * (p[:, 2] > 0.88)
    c = mix(c, rgb(RUST), blaze * 0.75)
    for k in (0.105, 0.165):
        w = np.abs(ax - k - (p[:, 1] + 0.36) * 0.16)
        c = mix(c, rgb(RUST), step(0.016, 0.007, w + wob * 0.012) * step(0.6, 0.8, n[:, 2]) * step(-0.42, -0.38, p[:, 1]) * head * (p[:, 2] > 0.95) * 0.6)
    # Dark liner sweeps back from the eye.
    e = np.linalg.norm(np.stack([ax - 0.142, p[:, 1] + 0.560, p[:, 2] - 0.888], 1) / np.array([1, 1, 1.2]), axis=1)
    c = mix(c, rgb(PLUM), step(0.106, 0.090, e + wob * 0.02) * head * 0.92)
    c = mix(c, rgb("#d07c3e"), step(0.082, 0.072, e) * head)  # the lid, seen only in a blink
    sweep = step(0.020, 0.008, np.abs(p[:, 2] - 0.905 - (ax - 0.18) * 0.35)) * step(0.27, 0.20, ax) * step(0.17, 0.19, ax) * head
    c = mix(c, rgb(PLUM), sweep * 0.85)
    # Mouth.
    m = np.abs(p[:, 2] - (0.738 + 1.5 * ax * (0.09 - ax) - 0.10 * (p[:, 1] + 0.70))) < 0.0075
    c = mix(c, rgb(INK), (m & (p[:, 1] < -0.62) & (ax < 0.085)) * 0.8)
    # Dark socks with a ragged top.
    top = np.where(p[:, 1] < 0.02, 0.235, 0.215) + zig * 0.045 + wob * 0.06
    sock = step(0.012, -0.012, p[:, 2] - top)
    c = mix(c, rgb(PLUM), sock)
    c = mix(c, rgb("#7a4350"), sock * step(0.3, 0.95, n[:, 2]) * 0.55)
    toe = step(0.010, 0.004, np.abs(np.abs(ax - np.where(p[:, 1] < 0.02, 0.122, 0.132)) - 0.020)) * step(0.06, 0.05, p[:, 2]) * step(-0.2, -0.6, n[:, 1])
    return fur(p, n, mix(c, rgb(INK), toe * 0.7))


def ear_paint(p, n, base):
    q = p * np.where(p[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    x, y, t, z, w = ear_local(q)
    m = n * np.where(p[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    wob = fbm(p, 12, 4) - 0.5
    c = mix(base, rgb(SUNLIT), step(0.0, 0.8, n[:, 2]) * 0.35)
    c = mix(c, rgb(ROSE), step(0.45, 0.05, t) * 0.35)
    rel = np.abs(x) / w + wob * 0.30
    cup = step(0.05, 0.35, m @ EAR_N) * step(0.86, 0.72, rel) * step(0.93, 0.84, t)
    # Rose deep in the cup, cream fluff toward the rim.
    c = mix(c, rgb("#f6d9b4"), cup)
    c = mix(c, rgb("#bd6c68"), cup * step(0.62, 0.20, rel + t * 0.35) * 0.85)
    fluff = step(0.55, 0.72, noise(np.stack([x * 30, y * 9, z * 0], 1), 1.0, 4)) * step(0.42, 0.10, t)
    c = mix(c, rgb(CREAM), cup * fluff * 0.8)
    tip = step(0.79, 0.83, t + wob * 0.14 + (np.abs(((x * 26) % 1) - 0.5) - 0.25) * 0.10)
    return fur(p, n, mix(c, rgb(PLUM), tip))


def tail_paint(p, n, base):
    u, _ = tail_u(p)
    wob = fbm(p, 9, 6) - 0.5
    ang = np.arctan2(p[:, 0], 0.8 - p[:, 1])
    zig = np.abs(((ang * 1.6 + p[:, 2] * 1.5) % 1) - 0.5) * 2 - 0.5
    c = mix(base, rgb(SUNLIT), step(0.1, 0.9, n[:, 2]) * 0.55)
    c = mix(c, rgb(ROSE), step(0.1, -0.8, n[:, 2] + wob * 0.4) * 0.70)
    c = mix(c, rgb(RUST), step(0.20, 0.04, u) * 0.4)
    # Long brush marks run root to tip.
    streak = noise(np.stack([ang * 6, u * 5, u * 0], 1), 2.2, 9)
    c = mix(c, rgb(RUST), step(0.60, 0.80, streak) * 0.40)
    edge = u + zig * 0.055 + wob * 0.05
    c = mix(c, rgb(RUST), step(0.70, 0.745, edge) * 0.85)
    c = mix(c, rgb(CREAM), step(0.755, 0.768, edge))
    c = mix(c, rgb("#e7b98f"), step(0.755, 0.768, edge) * step(0.0, -0.8, n[:, 2]) * 0.8)
    return fur(p, n, c)


# ------------------------------------------------------------------ suns
MARKS = [(0.240, 0.70), (0.415, 0.84), (0.615, 0.92)]  # place along the tail, size


def _mark(u):
    i = min(int(u * TN), TN - 1)
    c = TP[i] + (TP[i + 1] - TP[i]) * (u * TN - i)
    t = TP[i + 1] - TP[i]
    t /= np.linalg.norm(t)
    d = np.array([0.90, 0, 0]) + np.cross([1.0, 0, 0], t) * 0.42
    d /= np.linalg.norm(d)
    return c, d, t, np.cross(d, t), np.interp(u, TU, TRAD)


def sun(p):
    """Rough distance to the nearest sun, for shading only."""
    q0 = p * np.where(p[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    best = np.full(len(p), 9.0)
    for u, size in MARKS:
        c, d, t, s, r = _mark(u)
        q = q0 - c
        best = np.minimum(best, np.maximum(np.hypot(q @ t, q @ s) - 0.07 * size, r * 0.55 - q @ d))
    return best


class Inlay(Part):
    """Enamel suns laid on the tail as clean polygons. They borrow the tail's own shapes for
    weights, so they bend with it, and each keeps one flat glow tier across its texture island,
    so filtering cannot light it early."""

    def mesh(self):
        V, F = [], []
        skin = Part("t", tail_shapes(), 0.02)
        for m in (1, -1):
            for u, size in MARKS:
                c, d, t, s, r = _mark(u)
                n0 = len(V)
                rows = []
                for f, lift in ((0.0, 0.006), (0.50, 0.006), (1.0, 0.003), (1.0, -0.012)):
                    row = []
                    for k in range(16 if f else 1):
                        a = k * math.pi / 8
                        rad = (0.092 if k % 2 == 0 else 0.048) * size if f == 1.0 else 0.052 * size * f * 2 * 0.82
                        q = c + d * r * 1.25 + (t * math.cos(a) + s * math.sin(a)) * (rad if f else 0)
                        for _ in range(8):  # drop onto the tail along the mark's normal
                            q = q - d * skin.field(q[None])[0] * 0.9
                        row.append(n0 + sum(map(len, rows)) + len(row))
                        V.append((q + d * lift) * np.array([m, 1, 1]))
                    rows.append(row)
                quad = []
                for k in range(16):
                    j = (k + 1) % 16
                    quad.append((rows[0][0], rows[1][k], rows[1][j]))
                    for A, B in ((rows[1], rows[2]), (rows[2], rows[3])):
                        # Cut each quad along the diagonal that keeps the ray's ridge.
                        quad += [(A[k], B[k], B[j]), (A[k], B[j], A[j])] if k % 2 else [(A[k], B[k], A[j]), (A[j], B[k], B[j])]
                F += quad if m == 1 else [q[::-1] for q in quad]
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in V], [], F)
        cen, nor = np.array([p.center[:] for p in me.polygons]), np.array([p.normal[:] for p in me.polygons])
        if np.einsum("ij,ij->i", skin.grad(cen), nor).mean() < 0:
            me.flip_normals()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


suns = tail_shapes(0.007) + [Shape(lambda p: -sun(p), GOLD, "root", k=0.003, cut=True)]


def sun_paint(p, n, base):
    """Old gilding when unlit: dark, so the lit state is unmistakable."""
    q0 = p * np.where(p[:, :1] < 0, -1, 1) ** np.array([1, 0, 0])
    rad = np.full(len(p), 9.0)
    for u, size in MARKS:
        c, d, t, s, r = _mark(u)
        rad = np.minimum(rad, np.hypot((q0 - c) @ t, (q0 - c) @ s) / size)
    c = mix(np.ones((len(p), 1)) * rgb("#7a2c2c"), rgb("#a8482c"), step(0.050, 0.035, rad))
    return mix(c, rgb("#d98a3c"), step(0.026, 0.018, rad) * 0.9)


def sun_glow(p):
    u, _ = tail_u(p)
    return (np.abs(u[:, None] - np.array([m[0] for m in MARKS])[None]).argmin(1) + 1) / 3


# ------------------------------------------------------------------ eyes and nose
EYE = np.array([0.142, -0.558, 0.888])
eyes = mirror([ellipsoid(EYE, (0.074, 0.064, 0.094), INK, "eye_l", rot=(-14, -14, 30))])


def eye_paint(p, n, base):
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - EYE
    c = mix(base, rgb("#c87a2a"), step(0.0, -0.075, q[:, 2]) * 0.95)
    s = np.sign(p[:, 0])
    a = np.hypot(p[:, 0] - s * (EYE[0] + 0.012) + 0.012, q[:, 2] - 0.034)
    b = np.hypot(p[:, 0] - s * (EYE[0] + 0.018) - 0.016, q[:, 2] + 0.030)
    c = mix(c, rgb("#ffffff"), step(0.028, 0.020, a) * (n[:, 1] < 0.35))
    return mix(c, rgb("#ffe2b0"), step(0.013, 0.007, b) * (n[:, 1] < 0.35))


nose = [ellipsoid((0, -0.762, 0.792), (0.042, 0.032, 0.032), INK, "head")]

parts = [
    Part("coat", coat, voxel=0.015, tris=3500, paint=coat_paint, rough=0.72, soft=0.035),
    Part("ears", ears, voxel=0.011, tris=1240, paint=ear_paint, rough=0.74, soft=0.05),
    Part("tail", tail_shapes(), voxel=0.016, tris=1700, paint=tail_paint, rough=0.80, soft=0.05),
    Inlay("suns", suns, voxel=0.008, tris=480, paint=sun_paint, glow=sun_glow, rough=0.45, soft=0.05, ao=0.0),
    Part("eyes", eyes, voxel=0.008, tris=420, paint=eye_paint, rough=0.08, ao=0.3),
    Part("nose", nose, voxel=0.008, tris=100, rough=0.15, ao=0.2),
]

# ------------------------------------------------------------------ animation
SHUT = both("eye", l=(-0.010, 0.014, -0.012), s=(1, 1, 0.10))
OPEN = both("eye", l=(0, 0, 0), s=1)


def legs(**feet):
    """Foot offsets (y, z, toe pitch) by corner: fl fr bl br. Missing feet stay planted."""
    d = {}
    for a in "fb":
        for s in "lr":
            y, z, *rx = feet.get(a + s, (0, 0))
            d["foot%s_%s" % (a, s)] = {"l": (0, y, z), "r": (rx[0] if rx else 0, 0, 0)}
    return d


def ear(side, r1, r2=None):
    """One ear. rx tips it forward (+) or back (-), ry spreads it out (+), rz turns the cup outward (+)."""
    m = 1 if side == "l" else -1
    r2 = r2 or tuple(v * 0.6 for v in r1)
    return {"ear1_" + side: (r1[0], r1[1] * m, r1[2] * m), "ear2_" + side: (r2[0], r2[1] * m, r2[2] * m)}


def ears_(r1, r2=None):
    return {**ear("l", r1, r2), **ear("r", r1, r2)}


def tail(lift=(0, 0, 0, 0, 0), sway=(0, 0, 0, 0, 0)):
    """lift: rx per joint, positive raises the tail root and curls the tip forward. sway: side to side."""
    return {"tail%d" % (i + 1): (lift[i], sway[i] * (0.4 if i < 2 else 1.0), sway[i] * (1.0 if i < 2 else 0.2)) for i in range(5)}


def wrap(turn, a, b, c, dip=0):
    """Lay the brush over to the right and curl it forward round the body."""
    return {"tail1": (dip, turn, 0), "tail2": (0, 0, 0), "tail3": (a, 0, 0), "tail4": (b, 0, 0), "tail5": (c, 0, 0)}


STAND = {
    "root": (0, 0, 0), "body": {"l": (0, 0, -0.018)}, "chest": (0, 0, 0), "neck": (0, 0, -4), "head": (-10, 0, -8),
    **ears_((0, 0, 0)), **tail(sway=(-5, -6, -4, -2, 2)), **OPEN, **legs(),
}


def pose(**over):
    d = dict(STAND)
    d.update(over.pop("extra", {}))
    d.update(over)
    return d


def animate(cr):
    V = lambda z=0.0, y=0.0, x=0.0, r=(0, 0, 0), s=1: {"l": (x, y, z - 0.018), "r": r, "s": s}
    # Tail sways as a travelling wave; the ears listen on their own.
    cr.clip("idle", 3.2, [
        (0.0, pose()),
        (0.45, {"body": V(0.010, 0, 0.006), "chest": (-1.5, 0, 0), **ear("l", (4, 4, 18)), **tail(sway=(3, -2, -6, -8, -6))}),
        (0.80, {"head": (-12, 3, -4), "neck": (-1, 0, -2), **ear("r", (0, 0, 4)), **ear("l", (4, 5, 20))}),
        (0.90, ear("r", (-16, 12, 22), (-24, 8, 10))), (1.00, ear("r", (4, -3, -4), (10, -4, 0))), (1.10, ear("r", (0, 0, 2))),
        (1.20, {"body": V(-0.006, 0, 0.010), "chest": (1.5, 0, 0), **tail(sway=(9, 9, 3, -4, -10)), "head": (-9, 2, -6)}),
        (1.75, {**ear("l", (0, 0, 0)), **tail(sway=(5, 9, 10, 7, 0)), **OPEN}), (1.83, SHUT), (1.92, OPEN),
        (2.05, {"body": V(0.010, 0, -0.006), "chest": (-1.5, 0, 0), "head": (-11, -3, -11), "neck": (0, 0, -6), **ear("r", (6, 4, 20))}),
        (2.40, {**tail(sway=(-4, 0, 6, 10, 9)), **ear("l", (0, 0, 4))}),
        (2.50, ear("l", (-14, 11, 16), (-22, 8, 8))), (2.60, ear("l", (4, -3, -4), (8, -4, 0))), (2.72, ear("l", (0, 0, 0))),
        (2.80, {"body": V(-0.004, 0, -0.004), "chest": (1, 0, 0), "head": (-10, -1, -9), **tail(sway=(-7, -7, -1, 4, 8)), **ear("r", (4, 2, 10))}),
    ], loop=True)

    cr.clip("summon", 0.6, [
        (0.0, pose(root={"s": 0.45, "l": (0, 0, 0.10), "r": (0, 0, 60)}, body=V(-0.10, r=(8, 0, 0)), head=(24, 0, 0),
                   extra={**ears_((-60, 10, 0), (-40, 0, 0)), **tail((-30, -20, 30, 40, 30))})),
        (0.20, {"root": {"s": 1.04, "l": (0, 0, 0.12), "r": (0, 0, -6)}, "body": V(0.02, r=(-6, 0, 0)), "head": (-18, 0, -8), **ears_((-30, 6, 0), (-30, 0, 0)),
                **legs(fl=(0.0, -0.02), fr=(0.0, -0.02)), **tail((-22, -14, 10, 20, 20))}),
        (0.31, {"root": {"s": (1.04, 1.04, 0.95), "l": (0, 0, 0), "r": (0, 0, 0)}, "body": V(-0.085, r=(3, 0, 0)), "head": (6, 0, -8), **ears_((18, -4, 0), (24, 0, 0)),
                **tail((16, 12, -8, -12, -10)), **legs()}),
        (0.44, {"root": {"s": 1}, "body": V(0.016), "head": (-15, 0, -8), **ears_((-10, 3, 0), (-14, 0, 0)), **tail((-6, -5, 4, 8, 8))}),
        (0.6, pose()),
    ])

    # Pounce: sink and wiggle, spring in an arc, both front paws pin the mark on 0.30.
    cr.clip("attack", 0.6, [
        (0.0, pose()),
        (0.12, {"body": V(-0.135, 0.10, 0, (-4, 0, 0)), "chest": (8, 0, 0), "neck": (6, 0, 0), "head": (-10, 0, 0), **ears_((-34, 6, 0), (-20, 0, 0)),
                **tail((22, 14, -6, -10, -8), (8, 6, 4, 0, 0)), **legs(fl=(-0.02, 0), fr=(-0.02, 0), bl=(0.02, 0), br=(0.02, 0)), "root": (0, 0, 0)}),
        (0.21, {"root": {"l": (0, -0.06, 0.23)}, "body": V(0.02, 0, 0, (-20, 0, 0)), "chest": (-8, 0, 0), "neck": (4, 0, 0), "head": (14, 0, 0), **ears_((-24, 0, 0), (-26, 0, 0)),
                **legs(fl=(-0.13, 0.15, -10), fr=(-0.11, 0.13, -10), bl=(0.13, -0.02, 50), br=(0.12, -0.02, 50)), **tail((-14, -14, -16, -10, -4), (0, 0, 0, 0, 0))}),
        (0.30, {"root": {"l": (0, -0.13, 0.0)}, "body": V(0.030, -0.02, 0, (32, 0, 0)), "chest": (8, 0, 0), "neck": (-4, 0, 0), "head": (2, 0, 0), **ears_((-44, 4, 0), (-26, 0, 0)),
                **legs(fl=(-0.10, 0.0), fr=(-0.09, 0.0), bl=(0.10, 0.25, 50), br=(0.09, 0.22, 50)), **tail((-44, -26, 4, 14, 20))}),
        (0.38, {"root": {"l": (0, -0.08, 0.0)}, "body": V(-0.080, 0.02, 0, (6, 0, 0)), "chest": (4, 0, 0), "head": (-2, 0, -4), **ears_((14, -2, 0), (22, 0, 0)),
                **legs(fl=(-0.06, 0), fr=(-0.05, 0), bl=(0.03, 0), br=(0.03, 0)), **tail((18, 14, -6, -14, -14))}),
        (0.47, {"root": {"l": (0, -0.01, 0.045)}, "body": V(0.010, 0.02, 0, (-4, 0, 0)), "chest": (-2, 0, 0), "neck": (0, 0, -4), "head": (-14, 0, -8), **ears_((-8, 2, 0), (-10, 0, 0)),
                **legs(), **tail((-4, -4, 4, 6, 8), (-4, -4, -2, 0, 2))}),
        (0.6, pose()),
    ])

    cr.clip("hit", 0.45, [
        (0.0, pose()),
        (0.07, {"body": V(-0.045, 0.12, -0.03, (-14, 10, 8)), "chest": (-6, 0, 6), "neck": (-10, 6, 12), "head": (-10, 14, 16), **SHUT, **ears_((-50, 14, 0), (-30, 0, 0)),
                **tail((24, 20, 14, 10, 6), (16, 14, 10, 6, 0))}),
        (0.21, {"body": V(-0.070, 0.04, 0.02, (4, -5, -4)), "chest": (4, 0, -2), "neck": (6, 0, -6), "head": (6, -8, -14), **SHUT, **ears_((-30, 16, 0), (10, 0, 0)),
                **tail((-10, -8, -4, 4, 8), (-14, -12, -8, -4, 0))}),
        (0.43, pose()),
    ])

    # Guard: flatten, ears pinned, and whip the brush round in front as a shield.
    cr.clip("guard", 0.5, [
        (0.0, pose()),
        (0.10, {"body": V(-0.130, 0.07, 0, (2, 0, 0)), "chest": (8, 0, 0), "neck": (4, 0, 6), "head": (8, 0, 10), **ears_((-56, 10, 0), (-24, 0, 0)),
                **both("eye", s=(1, 1, 0.55)), **wrap(-84, 34, 40, 34, -8)}),
        (0.19, {"body": V(-0.125, 0.10, 0, (0, 0, 0)), "head": (4, 0, 10), **wrap(-88, 40, 48, 44, -8)}),
        (0.32, {"body": V(-0.125, 0.07, 0, (2, 0, 0)), "chest": (8, 0, 0), "neck": (4, 0, 6), "head": (7, 0, 10), **ears_((-52, 10, 0), (-22, 0, 0)), **both("eye", s=(1, 1, 0.6)),
                **wrap(-86, 36, 44, 38, -8)}),
        (0.49, pose()),
    ])

    # Sun soaks in: coil, bounce up tall on tiptoe, ears and brush at full height.
    cr.clip("rise", 0.9, [
        (0.0, pose()),
        (0.15, {"body": V(-0.105, 0, 0, (2, 0, 0)), "chest": (6, 0, 0), "neck": (6, 0, 0), "head": (12, 0, 0), **ears_((-40, 8, 0), (-30, 0, 0)), **SHUT,
                **tail((18, 14, -10, -14, -12)), "root": (0, 0, 0)}),
        (0.34, {"root": {"l": (0, 0, 0.13)}, "body": V(0.030, 0, 0, (-10, 0, 0)), "chest": (-8, 0, 0), "neck": (-8, 0, -4), "head": (-22, 0, -6), **ears_((10, 4, 6), (12, 0, 0)), **OPEN,
                **tail((-24, -16, 6, 12, 12)), **legs(fl=(-0.03, 0.03, 20), fr=(-0.02, 0.0, 14), bl=(0.03, 0.0, 24), br=(0.03, 0.0, 24))}),
        (0.45, {"root": {"l": (0, 0, 0)}, "body": V(-0.060, 0, 0, (2, 0, 0)), "chest": (3, 0, 0), "neck": (0, 0, -4), "head": (-4, 0, -8), **ears_((-12, 0, 0), (-18, 0, 0)), **legs(),
                **tail((8, 8, -4, -8, -10))}),
        (0.62, {"body": V(0.022, 0, 0, (-3, 0, 0)), "chest": (-4, 0, 0), "neck": (-4, 0, -4), "head": (-16, 0, -8), **ears_((4, 2, 8), (5, 0, 0)), **tail((-12, -8, 4, 8, 10), (-3, 0, 4, 6, 8))}),
        (0.9, pose()),
    ])

    # Soaked: shrink from the wet, then shake it off nose to tail.
    def shake(a, z=-0.05, ex=None):
        return {"body": V(z, 0.01, 0, (3, a, 0)), "chest": (3, -a * 0.5, 0), "neck": (8, -a * 0.6, 0), "head": (8, -a * 2.1, a * 0.6),
                **ear("l", (-24, 22 + a * 2.0, 0), (-6, a * 2.6, 0)), **ear("r", (-24, 22 - a * 2.0, 0), (-6, -a * 2.6, 0)),
                **tail((22, 14, 2, 0, 0), (a, a * 1.4, a * 1.8, a * 1.8, a * 1.5)), **(ex or {})}
    cr.clip("wilt", 0.9, [
        (0.0, pose()),
        (0.16, {"body": V(-0.085, 0.04, 0, (2, 0, 0)), "chest": (8, 0, 0), "neck": (10, 0, 0), "head": (16, 0, 4), **ears_((-46, 18, 0), (-20, 0, 0)),
                **tail((30, 24, 10, 4, 0)), **SHUT, "footf_r": {"l": (0, -0.02, 0.05), "r": (16, 0, 0)}}),
        (0.27, shake(12, ex={"footf_r": {"l": (0, 0, 0)}})), (0.34, shake(-15)), (0.41, shake(15)), (0.48, shake(-14)), (0.55, shake(11)), (0.62, shake(-6, ex=SHUT)),
        (0.72, {"body": V(-0.030), "chest": (3, 0, 0), "neck": (6, 0, -2), "head": (6, 0, -4), **ears_((-18, 14, 0), (8, 0, 0)), **tail((16, 10, 2, 0, 0)), **both("eye", s=(1, 1, 0.7))}),
        (0.9, pose()),
    ])

    # Curled up: belly down, chin on the paws, brush wrapped round the right flank.
    LOW = pose(body=V(-0.245, 0.02, 0, (0, 3, 0)), chest=(2, 0, -6), neck=(26, 0, -14), head=(10, 0, -16),
               extra={**ears_((-34, 16, 0), (-14, 0, 0)), **SHUT, **legs(fl=(-0.25, 0), fr=(-0.21, 0), bl=(-0.07, 0), br=(-0.09, 0)),
                      **wrap(-86, 38, 46, 40, -3)})
    LOW2 = {**LOW, "body": V(-0.232, 0.02, 0, (0, 3, 0)), "chest": (0, 0, -6), "neck": (25, 0, -14), "head": (9, 0, -16), **ears_((-31, 15, 0), (-10, 0, 0)),
            **wrap(-86, 37, 43, 32, -3)}
    # Shape: dig in, throw the warm air up at 0.42, turn in and curl down.
    cr.clip("shape", 0.95, [
        (0.0, pose()),
        (0.22, {"body": V(-0.120, 0.05, 0, (4, 0, 0)), "chest": (10, 0, 0), "neck": (10, 0, 0), "head": (20, 0, 0), **ears_((-44, 8, 0), (-26, 0, 0)), **SHUT,
                **tail((26, 18, -6, -10, -10)), **legs()}),
        (0.42, {"body": V(0.030, 0.06, 0, (-24, 0, 0)), "chest": (-10, 0, 0), "neck": (-10, 0, 0), "head": (-24, 0, 0), **ears_((8, 6, 6), (12, 0, 0)), **OPEN,
                **tail((-20, -12, 8, 14, 16)), **legs(fl=(0.0, 0.20, 20), fr=(0.0, 0.17, 16))}),
        (0.60, {"body": V(-0.110, 0.02, 0, (4, 0, 0)), "chest": (4, 0, -2), "neck": (8, 0, -6), "head": (4, 0, -10), **ears_((-18, 8, 0), (-18, 0, 0)), **both("eye", s=(1, 1, 0.55)),
                **wrap(-52, 18, 18, 10, -2), **legs(fl=(-0.08, 0), fr=(-0.06, 0))}),
        (0.93, LOW),
    ])
    cr.clip("rest", 3.4, [(0.0, LOW), (1.05, LOW2), (1.15, ear("l", (-20, 18, 14), (-20, 8, 0))), (1.27, ear("l", (-32, 15, 0), (-6, 0, 0))), (1.7, LOW2)], loop=True)

    cr.clip("ko", 0.5, [
        (0.0, pose()),
        (0.10, {"root": {"r": (-10, 0, 0), "l": (0, 0.04, 0.10)}, "body": V(0.02, 0.06, 0, (-20, -10, 0)), "neck": (-14, 0, 10), "head": (-22, 0, 14), **SHUT, **ears_((20, 10, 0), (30, 0, 0)),
                **legs(fl=(-0.06, 0.12, 30), fr=(-0.02, 0.10, 24), bl=(-0.02, 0.02), br=(0, 0.02)), **tail((20, 24, 20, 14, 10))}),
        (0.25, {"root": {"r": (-14, -52, 12), "l": (0.22, 0.08, 0.32)}, **ears_((-30, 12, 0), (-20, 0, 0)), "neck": (0, 0, 6), "head": (-6, 6, 8), **tail((-10, 6, 16, 20, 16), (14, 14, 10, 6, 0))}),
        (0.38, {"root": {"r": (0, -90, 14), "l": (0.46, 0.06, 0.25)}, "neck": (4, 0, 24), "head": (6, 0, 14), **ear("l", (-10, 24, 0), (-6, 10, 0)), **ear("r", (-14, -34, 0), (-6, -34, 0)),
                **tail((8, 6, 4, 0, -4)), "tail1": (8, 24, -30), "tail2": (4, 10, -14)}),
        (0.5, {"root": {"r": (0, -86, 14), "l": (0.46, 0.06, 0.24)}, "neck": (8, 0, 20), "head": (10, 0, 10), **ear("l", (-16, 18, 0), (-8, 4, 0)), **ear("r", (-18, -36, 0), (-8, -36, 0)),
               **legs(fl=(-0.07, 0.05, 30), fr=(-0.05, 0.03, 20), bl=(0.03, 0.03), br=(0.02, 0.02))}),
    ])

    # Play-bow with a fast tail, then one delighted hop.
    cr.clip("win", 1.1, [
        (0.0, pose()),
        (0.16, {"body": V(0.012, 0.05, 0, (17, 0, 0)), "chest": (12, 0, 0), "neck": (-22, 0, 0), "head": (-22, 0, 6), **ears_((-20, 10, 0), (-12, 0, 0)), **legs(fl=(-0.13, 0), fr=(-0.12, 0)),
                **tail((-24, -14, 0, 4, 8), (18, 20, 18, 12, 6))}),
        (0.27, tail((-24, -14, 0, 4, 8), (-18, -22, -20, -14, -6))),
        (0.38, {"body": V(0.004, 0.05, 0, (18, 0, 0)), "head": (-20, 0, -10), **tail((-24, -14, 0, 4, 8), (18, 22, 20, 14, 6)), **legs(fl=(-0.13, 0), fr=(-0.12, 0)), "root": (0, 0, 0), **OPEN}),
        (0.48, {"body": V(-0.110, 0, 0, (0, 0, 0)), "chest": (4, 0, 0), "neck": (0, 0, 0), "head": (-2, 0, 0), **legs(), "root": {"l": (0, 0, 0)}, **ears_((-30, 6, 0), (-26, 0, 0)),
                **tail((18, 12, -4, -8, -8))}),
        (0.64, {"root": {"l": (0, 0, 0.26), "r": (0, 0, 14)}, "body": V(0.02, 0, 0, (-12, 0, 0)), "chest": (-6, 0, 0), "neck": (-6, 0, 0), "head": (-16, 6, 0), **SHUT, **ears_((-26, 14, 0), (-34, 0, 0)),
                **legs(fl=(-0.05, 0.09, 40), fr=(-0.02, 0.06, 40), bl=(0.05, -0.02, 40), br=(0.05, 0.0, 40)), **tail((6, 6, 10, 12, 10), (10, 8, 4, 0, 0))}),
        (0.79, {"root": {"l": (0, 0, 0), "r": (0, 0, 0)}, "body": V(-0.090, 0, 0, (3, 0, 0)), "chest": (4, 0, 0), "neck": (2, 0, -4), "head": (0, 0, -8), **legs(), **SHUT, **ears_((14, 2, 0), (24, 0, 0)),
                **tail((14, 12, -6, -12, -12))}),
        (0.93, {"body": V(0.012), "chest": (-1, 0, 0), "neck": (0, 0, -4), "head": (-14, 0, -8), **ears_((-6, 2, 0), (-8, 0, 0)), **OPEN, **tail((-4, -4, 4, 6, 6), (-5, -6, -4, -2, 2))}),
        (1.1, pose()),
    ])

    # Look: one ear leads, the head follows, a quick sniff at the ground, then the far side.
    cr.clip("look", 2.0, [
        (0.0, pose()),
        (0.18, {**ear("l", (2, 8, 42), (2, 6, 14)), "head": (-10, 0, -6)}),
        (0.42, {"neck": (-2, 0, 20), "head": (-12, -8, 26), "chest": (0, 0, 5), **ear("l", (6, 2, 6)), **ear("r", (6, 0, -10)), "body": V(0.012, 0, 0.012), **tail(sway=(-12, -10, -6, 0, 4)), **OPEN}),
        (0.74, {"neck": (-2, 0, 21), "head": (-13, -9, 27), **OPEN}), (0.81, SHUT), (0.89, OPEN),
        (1.06, {"body": V(-0.035, -0.02, 0, (4, 0, 0)), "chest": (9, 0, 0), "neck": (26, 0, 0), "head": (6, 0, 0), **ears_((8, 6, 4), (6, 0, 0)), "footf_r": {"l": (0, 0, 0)}, **tail((-8, -6, 0, 4, 6), (6, 6, 4, 0, 0))}),
        (1.15, {"head": (0, 0, -2)}), (1.23, {"head": (7, 0, -3)}), (1.31, {"head": (0, 0, -4)}),
        (1.42, {"neck": (6, 0, -8), "head": (-6, 0, -14), **ear("r", (2, 8, 42), (2, 6, 14)), "chest": (2, 0, 0)}),
        (1.64, {"body": V(0.012, 0, -0.012), "chest": (0, 0, -5), "neck": (-4, 0, -16), "head": (-14, 7, -22), **ear("r", (6, 2, 6)), **ear("l", (6, 0, -10)), **tail(sway=(10, 10, 8, 4, 0)),
                "footf_r": {"l": (0, -0.01, 0.05), "r": (18, 0, 0)}}),
        (2.0, pose()),
    ])


CLIPS = {"idle": (0, 0.45, 0.9, 1.2, 2.5), "summon": (0, 0.12, 0.2, 0.31, 0.44), "attack": (0.12, 0.17, 0.21, 0.3, 0.38), "hit": (0, 0.07, 0.15, 0.21, 0.36),
         "guard": (0, 0.1, 0.19, 0.32, 0.45), "rise": (0.15, 0.25, 0.34, 0.45, 0.62), "wilt": (0.16, 0.34, 0.41, 0.48, 0.72), "shape": (0.22, 0.32, 0.42, 0.6, 0.93),
         "rest": (0, 1.05, 1.15, 1.7), "ko": (0.1, 0.18, 0.25, 0.38, 0.5), "win": (0.16, 0.27, 0.48, 0.64, 0.79), "look": (0.18, 0.42, 1.06, 1.42, 1.64)}

cr = Crew("fox", parts, bones)
cr.build()
cr.plant(LEGS)
animate(cr)
if "preview" in args():
    # `-- preview` draws every clip; `-- preview turn attack` only those.
    want = args()[1:] or ["turn", *CLIPS]
    shots = os.path.join(ROOT, "_shots", "creatures")
    os.makedirs(shots, exist_ok=True)
    bpy.context.scene.eevee.taa_render_samples = 12
    if "turn" in want:
        preview(cr, os.path.join(shots, "fox_turn.png"), "idle", (0, 1.3), yaws=(-25, 100), px=640)
    for c in [c for c in CLIPS if c in want]:
        preview(cr, os.path.join(shots, "fox_%s.png" % c), c, CLIPS[c], yaws=(-25, 100), px=300)
else:
    cr.export()
