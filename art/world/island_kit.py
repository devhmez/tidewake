"""Tidewake island kit.

Sculpts one island as a distance field, meshes it, paints it from that same
field and exports a GLB plus its textures. Everything is original.

  Blender --background --python art/world/island_shoal.py [-- draft]

All fields work in GAME space: x right, y up, z toward the player, units as in
the game. Meshes are converted to Blender's Z-up frame only when created.
"""
import bpy, math, os, struct, sys, time, zlib
import numpy as np
import openvdb as vdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models")
SOURCE = os.path.join(ROOT, "art", "source")
f32 = np.float32

# The footprint and the anchors the game relies on (see view/look.gd).
RX, RZ = 2.25, 2.95
PADS = [(-0.45, 1.30), (0.45, -1.30)]
PAD_R, PAD_Y = 0.92, 0.14
SPIRES = [(1.38, 1.45), (-1.38, -1.45)]
BEACON = (-1.55, -0.05)
LAND = (1.50, 0.10)
WATER_Y = 0.06
TOP_X, TOP_Z = 2.4, 3.1      # half extents of the planar height map
SAND, SIDE, STONE, PADSTONE, PLINTH = 0, 1, 2, 3, 4
T0 = time.time()


def log(*a):
    print("[%5.1fs]" % (time.time() - T0), *a, flush=True)


# ------------------------------------------------------------------ colour and noise
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)], f32)


def mix(a, b, t):
    t = np.asarray(t, f32)
    if t.ndim == 1:
        t = t[:, None]
    return a * (1 - t) + b * t


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_R = np.random.default_rng(11)
_T3 = _R.random(64 ** 3).astype(f32)
_A = _R.random(65536).astype(f32)
_B = _R.random(65536).astype(f32)
_C = _R.random(65536).astype(f32)


def noise(p, freq=1.0, seed=0):
    """Smooth 3D value noise in 0..1. `freq` may be a tuple to stretch it."""
    q = p * np.asarray(freq, f32) + np.array([seed * 7.13 + 31.7, seed * 3.71 + 57.3, seed * 5.33 + 11.9], f32)
    i = np.floor(q)
    f = q - i
    f = f * f * (3 - 2 * f)
    i = i.astype(np.int32) & 63
    j = (i + 1) & 63
    x0, x1 = i[:, 0], j[:, 0]
    y0, y1 = i[:, 1] << 6, j[:, 1] << 6
    z0, z1 = i[:, 2] << 12, j[:, 2] << 12
    fx, fy, fz = f[:, 0], f[:, 1], f[:, 2]

    def e(a, b, t):
        return a + (b - a) * t
    a = e(e(_T3[x0 + y0 + z0], _T3[x1 + y0 + z0], fx), e(_T3[x0 + y1 + z0], _T3[x1 + y1 + z0], fx), fy)
    b = e(e(_T3[x0 + y0 + z1], _T3[x1 + y0 + z1], fx), e(_T3[x0 + y1 + z1], _T3[x1 + y1 + z1], fx), fy)
    return e(a, b, fz)


def fbm(p, freq=1.0, seed=0, octaves=3):
    s = np.zeros(len(p), f32)
    a, t = 1.0, 0.0
    for o in range(octaves):
        s += a * noise(p, np.asarray(freq, f32) * 2.03 ** o, seed + o * 3)
        t += a
        a *= 0.5
    return s / t


def flat(x, z):
    return np.stack([x, np.zeros_like(x), z], 1).astype(f32)


def cells(x, z, freq, seed=0, jitter=0.8):
    """2D cellular noise: nearest distance, second distance, random id per cell."""
    x = x * freq + seed * 5.17 + 100
    z = z * freq + seed * 9.31 + 100
    ix, iz = np.floor(x).astype(np.int32), np.floor(z).astype(np.int32)
    f1 = np.full(x.shape, 9, f32)
    f2 = f1.copy()
    who = np.zeros(x.shape, f32)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            h = ((ix + dx) & 255) + (((iz + dz) & 255) << 8)
            d = np.hypot(ix + dx + 0.5 + (_A[h] - 0.5) * jitter - x, iz + dz + 0.5 + (_B[h] - 0.5) * jitter - z)
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d))
            who = np.where(m, _C[h], who)
            f1 = np.where(m, d, f1)
    return f1 / freq, f2 / freq, who


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


# ------------------------------------------------------------------ solid pieces
class Piece:
    """One solid with a bounding ball. `d(p)` is its distance, `paint(p, n)` gives
    sRGB, `carve(p)` is fine relief that only the painter and normals see."""

    def __init__(self, d, c, r, paint, carve=None, k=0.0, cut=False, rough=0.8, moss=1.0):
        self.d, self.c, self.r = d, np.array(c, f32), r
        self.paint, self.carve, self.k, self.cut, self.rough, self.moss = paint, carve, k, cut, rough, moss


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], f32)


def euler(rx, ry, rz):
    """Rotation matrix for degrees about x, then z, then y (yaw last)."""
    rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return (rot_y(ry) @ Z @ X).astype(f32)


def rock(c, half, rng, yaw=0.0, chips=4, tilt=0.16, paint=None, round_=0.012, **kw):
    """Chiselled boulder: a tilted box with corners knocked off."""
    c = np.array(c, f32)
    half = np.array(half, f32)
    N, O = [], []
    for a in range(3):
        for s in (-1, 1):
            n = np.zeros(3)
            n[a] = s
            n += rng.normal(0, tilt, 3) * (0.5 if a == 1 and s > 0 else 1)
            n /= np.linalg.norm(n)
            N.append(n)
            O.append(half[a] * rng.uniform(0.88, 1.0))
    for _ in range(chips):
        n = np.array([rng.choice([-1, 1]), rng.uniform(0.1, 1.0), rng.choice([-1, 1])]) * rng.uniform(0.4, 1, 3)
        n /= np.linalg.norm(n)
        N.append(n)
        O.append(float(np.abs(n) @ half) * rng.uniform(0.68, 0.86))
    N = (np.array(N) @ rot_y(yaw).T).astype(f32)
    O = np.array(O, f32)

    def d(p):
        v = (p - c) @ N.T - O
        m = v.max(1)
        return m + round_ * np.log(np.exp((v - m[:, None]) / round_).sum(1))
    return Piece(d, c, float(np.linalg.norm(half)) * 1.05, paint, **kw)


def box(c, half, rot=(0, 0, 0), r=0.012, paint=None, warp=None, **kw):
    c, half, m = np.array(c, f32), np.array(half, f32) - r, euler(*rot)

    def d(p):
        q = p - c
        if warp:
            q = warp(q)
        q = np.abs(q @ m) - half
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
    return Piece(d, c, float(np.linalg.norm(half)) + r + 0.05, paint, **kw)


def capsule(a, b, ra, rb, paint=None, squash=None, **kw):
    a, b = np.array(a, f32), np.array(b, f32)
    ab = b - a
    L2 = max(float(ab @ ab), 1e-9)
    if squash:
        ax = np.array(squash[0], f32)
        ax /= np.linalg.norm(ax)

    def d(p):
        q = p - a
        t = np.clip(q @ ab / L2, 0, 1)
        v = q - t[:, None] * ab
        if squash:
            v = v + ((v @ ax) * (1 / squash[1] - 1))[:, None] * ax
            return (np.linalg.norm(v, axis=1) - (ra + (rb - ra) * t)) * squash[1] ** 0.5
        return np.linalg.norm(v, axis=1) - (ra + (rb - ra) * t)
    return Piece(d, (a + b) / 2, math.sqrt(L2) / 2 + max(ra, rb) + 0.02, paint, **kw)


def bezier(pts, n):
    out = []
    for i in range(n + 1):
        q = [np.array(p, float) for p in pts]
        t = i / n
        while len(q) > 1:
            q = [q[j] * (1 - t) + q[j + 1] * t for j in range(len(q) - 1)]
        out.append(q[0])
    return np.array(out)


def beam(pts, radii, n=7, paint=None, squash=None, **kw):
    """Curved tapered timber made of capsules."""
    P = bezier(pts, n)
    R = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(radii)), radii)
    return [capsule(P[i], P[i + 1], R[i], R[i + 1], paint, squash, k=0.008, **kw) for i in range(n)]


def disc(c, r, top, bottom, seed=0, sides=0, paint=None, bevel=0.02, **kw):
    """Low round or polygonal stone slab."""
    a0 = seed * 1.7

    def d(p):
        x, z = p[:, 0] - c[0], p[:, 2] - c[1]
        q = np.hypot(x, z)
        if sides:
            a = np.arctan2(z, x) + a0
            w = 2 * math.pi / sides
            q = q * (np.cos((a + 50 * w) % w - w / 2) * 0.55 + 0.45)
        q = q - r - 0.012 * (noise(p, 5, seed) - 0.5)
        y = p[:, 1] - top
        return np.maximum(np.maximum(np.maximum(q, y), (q + y + bevel) * 0.7071), bottom - p[:, 1])
    return Piece(d, (c[0], (top + bottom) / 2, c[1]), math.hypot(r, (top - bottom) / 2) + 0.05, paint, **kw)


class Group:
    """Union of pieces. field() returns distance and the winning piece index."""

    def __init__(self, pieces):
        self.pieces = pieces

    def field(self, p, fine=False, only=None):
        d = np.full(len(p), 0.5, f32)
        who = np.full(len(p), -1, np.int16)
        for i, s in enumerate(self.pieces):
            q = p - s.c
            m = np.nonzero((q * q).sum(1) < (s.r + 0.1) ** 2)[0]
            if not len(m):
                continue
            pm = p[m]
            e = s.d(pm).astype(f32)
            if fine and s.carve:
                e = e - s.carve(pm)
            if s.cut:
                d[m] = np.maximum(d[m], -e)
                continue
            old = d[m]
            w = e < old
            who[m[w]] = i
            d[m] = smin(old, e, s.k) if s.k else np.minimum(old, e)
        return d, who


# ------------------------------------------------------------------ the island body
class Body:
    """Carved rock plate: strata with vertical joints, torn underside, sand bed,
    loose rim stones, two crew plateaus and the small footings."""

    def __init__(self, cfg):
        self.cfg = cfg
        rng = self.rng = np.random.default_rng(cfg["seed"])
        self.LY = np.array([9, -0.045, -0.165, -0.215, -0.40, -0.57, -0.76, -9], f32)
        self.LR = np.array([0.985, 0.976, 0.984, 0.983, 0.972, 0.945, 0.90], f32)
        self.NB = np.array([30, 21, 44, 17, 23, 15, 13], f32)
        self.OFF = rng.uniform(-1, 1, (7, 64)).astype(f32)
        self.TILT = rng.uniform(-1, 1, (7, 64)).astype(f32)
        self.PH = rng.random(7).astype(f32)
        self.OFF[2] *= 0.35         # the sandstone band is inlaid, not a shelf
        self.TILT[2] *= 0.2
        self.notches = [math.radians(a) for a in cfg["notches"]]
        self.dip = cfg.get("dip", (0.02, -0.012))
        # Torn underside: a lower envelope of pointed stones.
        C = []
        for i in range(-6, 7):
            for j in range(-7, 8):
                x, z = (i + rng.uniform(-0.48, 0.48)) * 0.46, (j + rng.uniform(-0.48, 0.48)) * 0.46
                u = math.hypot(x / RX, z / RZ)
                if u < 0.97:
                    big = math.sin(3 * math.atan2(z, x) + self.cfg["seed"]) * 0.5 + 0.5
                    deep = 0.70 + 0.24 * big * rng.random() + 0.20 * rng.random() ** 2 if u > 0.66 else rng.uniform(0.85, 1.12)
                    C.append((x, min(deep, 1.12), z, rng.choice([0.7, 1.1, 1.7, 2.6]) * rng.uniform(0.9, 1.1)))
        self.fangs = np.array(C, f32)
        self.stones = Group(self._rim(rng) + self._boulders(rng) + cfg.get("rocks", lambda r, b: [])(rng, self))

    # -- loose stones
    def ring(self, a, u=1.0):
        return RX * u * math.cos(a), RZ * u * math.sin(a)

    def near_notch(self, a):
        return min(abs((a - n + math.pi) % (2 * math.pi) - math.pi) for n in self.notches)

    def _rim(self, rng):
        """Broken wall of stones of uneven length, some fallen, some missing."""
        out = []
        lo, hi = self.cfg.get("rim_h", (0.11, 0.215))
        back = self.cfg.get("rim_back", 0.0)
        a = rng.uniform(0, 0.2)
        end = a + 2 * math.pi - 0.05
        while a < end:
            L = rng.choice([0.24, 0.36, 0.48, 0.62], p=[0.24, 0.34, 0.28, 0.14]) * rng.uniform(0.9, 1.12)
            w = L / math.hypot(RX * math.sin(a), RZ * math.cos(a))
            m = a + w / 2
            a += w
            if self.near_notch(m) < 0.075 + w / 2 or rng.random() < 0.05:
                continue
            x, z = self.ring(m, rng.uniform(0.93, 0.95))
            yaw = -math.atan2(RZ * math.cos(m), -RX * math.sin(m)) + rng.normal(0, 0.05)
            top = rng.uniform(lo, hi) + back * max(0, -math.sin(m)) * rng.random()
            if L < 0.3 and rng.random() < 0.4:
                top = rng.uniform(0.07, 0.10)
            h = (top + 0.14) / 2
            out.append(rock((x, top - h, z), (L * rng.uniform(0.49, 0.55), h, rng.uniform(0.12, 0.17)), rng, yaw,
                            chips=int(rng.integers(3, 6)), tilt=0.12))
            if L > 0.4 and rng.random() < 0.45:     # a second small course on top
                s = L * rng.uniform(0.2, 0.3)
                q = m + rng.uniform(-0.25, 0.25) * w
                x, z = self.ring(q, 0.945)
                if top < 0.17:
                    out.append(rock((x, top + 0.012, z), (s, 0.045, 0.09), rng, yaw + rng.normal(0, 0.2), chips=5, tilt=0.2))
            if rng.random() < 0.5:      # a chip that has fallen inward
                q = m + rng.uniform(-0.07, 0.07)
                x, z = self.ring(q, rng.uniform(0.83, 0.88))
                if self.clear(x, z, 0.09):
                    s = rng.uniform(0.035, 0.075)
                    out.append(rock((x, s * 0.4, z), (s, s * 0.8, s * 0.8), rng, rng.uniform(0, 6), tilt=0.25))
        return out

    def _boulders(self, rng):
        out = []
        for x, z, s in self.cfg.get("boulders", []):
            out.append(rock((x, s * 0.32, z), (s, s * 0.72, s * 0.85), rng, rng.uniform(0, 6), chips=6, tilt=0.22))
        return out

    def clear(self, x, z, r):
        """True when a disc of radius r stays off the pads and the reserved spots."""
        for (cx, cz), cr in ((PADS[0], 1.0), (PADS[1], 1.0), (SPIRES[0], 0.33), (SPIRES[1], 0.33), (BEACON, 0.45)):
            if math.hypot(x - cx, z - cz) < cr + r:
                return False
        return True

    # -- fields
    def bed(self, x, z):
        """Height of the sand."""
        q = flat(x, z)
        u = np.hypot(x / RX, z / RZ)
        h = -0.115 + 0.085 * (noise(q, 0.95, 3 + self.cfg["seed"]) - 0.5) * 2 + 0.035 * (noise(q, 2.3, 9) - 0.5) * 2
        h = h + (0.015 - h) * step(0.74, 0.93, u) * 0.85
        for (cx, cz), r, w, top in ((PADS[0], 0.98, 0.26, -0.005), (PADS[1], 0.98, 0.26, -0.005),
                                    (SPIRES[0], 0.3, 0.25, 0.02), (SPIRES[1], 0.3, 0.25, 0.02), (BEACON, 0.42, 0.25, 0.02)):
            r = np.hypot(x - cx, z - cz) - r
            h = h + (top - h) * (1 - step(-0.02, w, r)) * 0.8
        for cx, cz, ax, az, yaw, top in self.cfg.get("banks", []):
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            dx, dz = x - cx, z - cz
            r = np.hypot((dx * c + dz * s) / ax, (-dx * s + dz * c) / az) + (noise(q, 3, 21) - 0.5) * 0.25
            h = np.maximum(h, h + (top - h) * (1 - step(0.45, 1.1, r)))
        h = h + (0.078 + 0.03 * (noise(q, 4.5, 33) - 0.5) - h) * step(0.885, 0.945, u)
        a = np.arctan2(z / RZ, x / RX)
        for n in self.notches:
            t = np.abs((a - n + math.pi) % (2 * math.pi) - math.pi)
            w = (1 - step(0.055, 0.115, t)) * step(0.72, 0.86, u)
            h = h + (0.012 - h) * w
        return h

    def strata(self, p):
        """Layer index, joint distance and radius offset of the side wall."""
        x, y, z = p.T
        yy = y + self.dip[0] * x + self.dip[1] * z + 0.045 * (noise(p, (1.1, 0.3, 1.1), 5) - 0.5)
        L = np.clip(np.searchsorted(-self.LY, -yy) - 1, 0, 6)
        a = np.arctan2(z / RZ, x / RX) / (2 * math.pi) + 1
        c = a * self.NB[L] + self.PH[L] + 0.5 * (noise(p, 2.6, 8) - 0.5)
        b = np.floor(c)
        c = c - b
        b = b.astype(np.int32) % self.NB[L].astype(np.int32)
        el = np.minimum(np.abs(yy - self.LY[L]), np.abs(yy - self.LY[L + 1]))
        eb = np.minimum(c, 1 - c) * 16.4 / self.NB[L]
        off = self.OFF[L, b] * 0.028 + self.TILT[L, b] * (c - 0.5) * 0.09
        return L, b, np.minimum(eb * 1.2, el), off

    def side(self, p, fine):
        x, y, z = p.T
        u = np.hypot(x / RX, z / RZ)
        R = np.clip(np.hypot(x, z) / np.maximum(u, 1e-3), RX, RZ)
        L, b, e, off = self.strata(p)
        U = self.LR[L] + 0.018 * (noise(p, (0.9, 0.2, 0.9), 31) - 0.5) * 2
        g = np.clip(1 - e / 0.045, 0, 1)
        d = (u - U) * R - off + 0.03 * g * g
        if fine:
            d = d - 0.016 * (fbm(p, (7, 11, 7), 41, 3) - 0.5) + 0.022 * np.clip(1 - e / 0.013, 0, 1)
        return d

    def under(self, p):
        """Height of the torn underside at each point."""
        out = np.full(len(p), -0.5, f32)
        for chunk in np.array_split(np.arange(len(p)), max(1, len(p) // 40000)):
            q = p[chunk]
            r = np.hypot(q[:, 0:1] - self.fangs[None, :, 0], q[:, 2:3] - self.fangs[None, :, 2])
            out[chunk] = np.minimum(-0.5, (-self.fangs[None, :, 1] + r * self.fangs[None, :, 3]).min(1))
        return out

    def pads(self, p, fine):
        d = np.full(len(p), 0.5, f32)
        plinth = d.copy()
        for k, (cx, cz) in enumerate(PADS):
            x, z = p[:, 0] - cx, p[:, 2] - cz
            r = np.hypot(x, z)
            m = np.nonzero(r < 1.3)[0]
            if not len(m):
                continue
            r, x, z, q, y = r[m], x[m], z[m], p[m], p[m, 1]
            a = np.arctan2(z, x) / (2 * math.pi) + 1
            e = np.maximum(np.maximum(r - 0.945, y - PAD_Y), (r - 0.945 + y - PAD_Y + 0.022) * 0.7071)
            e = np.maximum(e, -0.3 - y)
            if fine:
                e = e + pad_relief(r, a, x, z, k)
            # A lower course of rough blocks the tide laps against.
            c = a * 15 + 0.37 * k
            b = np.floor(c)
            c = c - b
            h = ((b.astype(np.int32) % 15) * 7 + k * 31 + self.cfg["seed"] * 13) & 1023
            top = -0.035 + 0.055 * _A[h]
            rr = 1.015 + 0.07 * _B[h]
            joint = np.minimum(c, 1 - c) * 6.4 / 15
            f = np.maximum(np.maximum(r - rr, y - top), (r - rr + y - top + 0.02) * 0.7071)
            f = np.maximum(np.maximum(f, 0.012 - joint), -0.3 - y)
            d[m] = np.minimum(d[m], e)
            plinth[m] = np.minimum(plinth[m], f)
        return d, plinth

    def feet(self, p, fine=False):
        """Flat stones for the towers and the lighthouse."""
        d = np.full(len(p), 0.5, f32)
        for i, ((cx, cz), r, n) in enumerate(((SPIRES[0], 0.335, 7), (SPIRES[1], 0.335, 7), (BEACON, 0.45, 9))):
            x, z = p[:, 0] - cx, p[:, 2] - cz
            q = np.hypot(x, z)
            m = np.nonzero(q < 0.8)[0]
            if not len(m):
                continue
            w = 2 * math.pi / n
            a = np.arctan2(z[m], x[m]) + i
            q = q[m] * (np.cos((a + 50 * w) % w - w / 2) * 0.5 + 0.5) - r
            y = p[m, 1] - 0.08
            e = np.maximum(np.maximum(np.maximum(q, y), (q + y + 0.018) * 0.7071), -0.3 - p[m, 1])
            if fine:
                e = e + 0.012 * np.clip(1 - np.abs(q + 0.085) / 0.014, 0, 1)
                f1, f2, _ = cells(x[m], z[m], 3.6, 40 + i, 0.8)
                e = e + 0.010 * np.clip(1 - (f2 - f1) / 0.022, 0, 1) * (q < -0.085)
            d[m] = np.minimum(d[m], e)
        return d

    def field(self, p, fine=False):
        x, y, z = p.T
        d = np.full(len(p), 0.5, f32)
        mat = np.full(len(p), SAND, np.int16)
        s = self.side(p, fine)
        if fine:
            s = np.where(y > -0.5, s, s)
        core = smax(s, y - self.bed(x, z), 0.02)
        low = np.nonzero(y < -0.42)[0]
        if len(low):
            q = p[low]
            f = (self.under(q) - q[:, 1]) * 0.55
            if fine:
                f = f - 0.03 * (fbm(q, 6, 77, 3) - 0.5)
            core[low] = smax(core[low], f, 0.03)
        u = np.hypot(x / RX, z / RZ)
        above = y - self.bed(x, z)
        mat[:] = np.where((above > s - 0.004) & (above > -0.05) & (u < 0.905), SAND, SIDE)
        d = core
        top = np.nonzero(y > -0.35)[0]
        if len(top):
            q = p[top]
            a, b = self.pads(q, fine)
            c = self.feet(q, fine)
            g, who = self.stones.field(q)
            # Rim stones are cut back so a standing token never touches them.
            for (cx, cz), cr in ((SPIRES[0], 0.315), (SPIRES[1], 0.315), (BEACON, 0.435)):
                g = np.maximum(g, cr - np.hypot(q[:, 0] - cx, q[:, 2] - cz))
            if fine:
                n = fbm(q, 8, 51, 3) - 0.5
                b = b - 0.016 * n
                c = c - 0.010 * n
                g = g - 0.022 * n
            for e, m, k in ((b, PLINTH, 0.012), (a, PADSTONE, 0.0), (c, PLINTH, 0.012), (g, STONE, 0.012)):
                w = e < d[top]
                mat[top[w]] = m
                d[top] = smin(d[top], e, k) if k else np.minimum(d[top], e)
        return d, mat


def compass(x, z):
    """Chart rose with four long and four short points.
    Returns distance to its lines, inside flag, and which half of a point we are on."""
    r = np.hypot(x, z)
    s = np.arctan2(z, x) / (math.pi / 4) + 16
    n = np.round(s)
    f = (s - n) * (math.pi / 4)
    R = np.where(n.astype(np.int32) % 2 == 0, 0.545, 0.375)
    ri, w = 0.150, math.pi / 8
    px, py = r * np.cos(f), r * np.abs(np.sin(f))
    ex, ey = ri * math.cos(w) - R, ri * math.sin(w)
    L = np.hypot(ex, ey)
    side = ((px - R) * ey - py * ex) / L         # negative inside the point
    inside = side < 0
    line = np.where((r > ri * 0.8) & (r < R + 0.02), np.abs(side), 1)
    line = np.minimum(line, np.where(r < R, py, 1))
    return np.where(r < 0.075, np.abs(r - 0.06), line), inside, f > 0


def pad_relief(r, a, x, z, k):
    """Depth of the carving on a crew plateau: two rings, wave marks and joints."""
    def groove(t, w):
        return np.clip(1 - np.abs(t) / w, 0, 1)
    d = 0.013 * groove(r - 0.835, 0.016) + 0.006 * (np.abs(r - 0.786) < 0.019)
    c = a * 12 + 0.5 * k
    j = np.abs(c - np.round(c)) * 2 * math.pi * r / 12
    d = d + 0.014 * groove(j, 0.016) * (r > 0.84)
    # Two chiselled swells in each outer block.
    w = (a * 12 * 2 + k) % 1.0
    d = d + 0.008 * groove(r - 0.886 - 0.016 * np.sin(w * 2 * math.pi), 0.011) * (r > 0.85) * (r < 0.925)
    line, inside, _ = compass(x, z)
    d = d + 0.010 * np.maximum(groove(line, 0.011), groove(r - 0.615, 0.010)) - 0.004 * inside
    f1, f2, who = cells(x, z, 1.75, 4 + k, 0.75)
    d = d + (0.011 * groove(f2 - f1, 0.022) + 0.006 * who) * (r < 0.745)
    return d


# ------------------------------------------------------------------ voxels
class Volume:
    """Occupancy blurred at several sizes: cheap wide ambient occlusion."""

    def __init__(self, fields, v=0.03, lo=(-2.55, -1.26, -3.25), hi=(2.55, 1.2, 3.25)):
        self.lo, self.v = np.array(lo, f32), v
        ax = [np.arange(lo[a], hi[a] + v, v, dtype=f32) for a in range(3)]
        self.shape = tuple(len(a) for a in ax)
        P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        D = np.concatenate([np.min([f(c) for f in fields], 0) for c in np.array_split(P, max(1, len(P) // 250000))])
        self.dist = D.reshape(self.shape).astype(f32)
        occ = np.clip(0.5 - self.dist / v, 0, 1)
        self.blur = [self._box(self._box(occ, r), r) for r in (1, 3, 7)]

    @staticmethod
    def _box(a, r):
        for ax in range(3):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="edge"), axis=ax, dtype=np.float64)
            n = c.shape[ax]
            a = ((np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)).astype(f32)
        return a

    def sample(self, g, p):
        q = (p - self.lo) / self.v
        i = np.floor(q).astype(np.int32)
        for a in range(3):
            i[:, a] = np.clip(i[:, a], 0, self.shape[a] - 2)
        f = np.clip(q - i, 0, 1)
        ix, iy, iz = i.T
        fx, fy, fz = f.T
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    out = out + g[ix + dx, iy + dy, iz + dz] * (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
        return out

    def skyline(self):
        """Function giving the topmost surface height at x, z."""
        inside = self.dist < 0
        ny = self.shape[1]
        j = ny - 1 - np.argmax(inside[:, ::-1, :], axis=1)
        I, K = np.meshgrid(np.arange(self.shape[0]), np.arange(self.shape[2]), indexing="ij")
        a, b = self.dist[I, j, K], self.dist[I, np.minimum(j + 1, ny - 1), K]
        h = self.lo[1] + self.v * (j + np.where(b > a, -a / np.maximum(b - a, 1e-6), 0))
        h = np.where(inside.any(1), h, -9)

        def at(x, z):
            i = np.clip(np.round((x - self.lo[0]) / self.v).astype(int), 0, self.shape[0] - 1)
            k = np.clip(np.round((z - self.lo[2]) / self.v).astype(int), 0, self.shape[2] - 1)
            return h[i, k]
        return at

    def ao(self, p, n):
        o = np.zeros(len(p), f32)
        for g, h, w in zip(self.blur, (0.055, 0.14, 0.33), (0.9, 0.95, 0.8)):
            o += w * np.clip(self.sample(g, p + n * h) - 0.06, 0, 1)
        return np.clip(1 - o * 1.25, 0.12, 1)


def polygonize(dist, lo, v, fn, tris, name):
    grid = vdb.FloatGrid(background=float(v * 3))
    grid.copyFromArray(np.clip(dist, -v * 3, v * 3).astype(f32))
    pts, t, q = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    P = (pts * v + np.array(lo)).astype(f32)
    # Pull vertices onto the true field so chiselled edges stay crisp.
    for _ in range(2):
        e = v * 0.35
        g = np.stack([fn(P + np.eye(3, dtype=f32)[a] * e) - fn(P - np.eye(3, dtype=f32)[a] * e) for a in range(3)], 1) / (2 * e)
        s = fn(P) / np.maximum((g * g).sum(1), 0.3)
        P = (P - g * np.clip(s, -v * 0.6, v * 0.6)[:, None]).astype(f32)
    faces = [tuple(int(i) for i in reversed(x)) for x in t] + [tuple(int(i) for i in reversed(x)) for x in q]
    ob = make(name, P, faces)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n > tris:
        bpy.context.view_layer.objects.active = ob
        m = ob.modifiers.new("dec", "DECIMATE")
        m.ratio = tris / n
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
        ob.data.validate()
    me = ob.data
    V, F = arrays(me)
    c = V[F].mean(1)
    nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (fn((c + 0.01 * nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]).astype(f32)) - fn(c.astype(f32))).mean() < 0:
        me.flip_normals()
    log(name, n, "->", len(me.polygons), "tris")
    return ob


def make(name, P, faces):
    """Mesh object from game-space points."""
    me = bpy.data.meshes.new(name)
    P = np.asarray(P, float)
    me.from_pydata(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], faces)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def arrays(me):
    V = np.zeros(len(me.vertices) * 3, f32)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)
    F = np.array([p.vertices[:3] for p in me.polygons], np.int32)
    return V, F


# ------------------------------------------------------------------ texture atlas
class Atlas:
    """Charts in a square texture: the walkable top is a plain planar projection,
    the wall, the underside and the landmark are unwrapped into their own boxes."""
    TOP = (0.0, 0.0, 0.57, 0.735)
    WALL = (0.575, 0.0, 1.0, 0.425)
    MARK = (0.575, 0.43, 1.0, 0.855)
    UNDER = (0.0, 0.74, 0.255, 0.995)

    @staticmethod
    def top_uv(x, z):
        a, b, c, d = Atlas.TOP
        return a + (x / (2 * TOP_X) + 0.5) * (c - a), b + (z / (2 * TOP_Z) + 0.5) * (d - b)

    @staticmethod
    def unwrap(ob, marks, sky):
        """marks: true for landmark faces. sky(x, z): height of the topmost surface."""
        me = ob.data
        V, F = arrays(me)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        c = V[F].mean(1)
        group = np.where(marks, 2, np.where((n[:, 1] > 0.45) & (c[:, 1] > sky(c[:, 0], c[:, 2]) - 0.03) & (c[:, 1] > -0.3), 0, np.where(n[:, 1] < -0.35, 3, 1)))
        uv = me.uv_layers.new(name="atlas")
        out = np.zeros((len(me.loops), 2), f32)
        x, y = Atlas.top_uv(V[F][:, :, 0], V[F][:, :, 2])
        out = np.stack([x, y], -1).reshape(-1, 2)
        bpy.context.view_layer.objects.active = ob
        for o in bpy.data.objects:
            o.select_set(o == ob)
        for g, box in ((1, Atlas.WALL), (2, Atlas.MARK), (3, Atlas.UNDER)):
            sel = group == g
            if not sel.any():
                continue
            me.polygons.foreach_set("select", sel)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_mode(type="FACE")
            bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=0.004, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode="OBJECT")
            uv = me.uv_layers["atlas"]
            q = np.zeros(len(me.loops) * 2, f32)
            uv.data.foreach_get("uv", q)
            q = q.reshape(-1, 2)
            m = np.repeat(sel, 3)
            lo, hi = q[m].min(0), q[m].max(0)
            s = min((box[2] - box[0] - 0.004) / (hi[0] - lo[0]), (box[3] - box[1] - 0.004) / (hi[1] - lo[1]))
            out[m] = (q[m] - lo) * s + np.array([box[0] + 0.002, box[1] + 0.002])
        me.uv_layers["atlas"].data.foreach_set("uv", out.astype(f32).ravel())
        return group, out


def rasterize(V, F, uv, N, tag):
    """Position and face tag for every texel. Row 0 is v = 0."""
    pos = np.zeros((N, N, 3), f32)
    own = np.full((N, N), -1, np.int16)
    T = uv.reshape(-1, 3, 2) * N
    for i in range(len(F)):
        a, b, c = T[i]
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-7:
            continue
        x0, x1 = max(int(min(a[0], b[0], c[0]) - 1.5), 0), min(int(max(a[0], b[0], c[0]) + 2.5), N)
        y0, y1 = max(int(min(a[1], b[1], c[1]) - 1.5), 0), min(int(max(a[1], b[1], c[1]) + 2.5), N)
        if x1 <= x0 or y1 <= y0:
            continue
        xs = np.arange(x0, x1, dtype=f32)[None] + 0.5
        ys = np.arange(y0, y1, dtype=f32)[:, None] + 0.5
        u = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        v = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        w = 1 - u - v
        tol = 1.5 / max(math.sqrt(abs(den)), 1.0)
        m = (u >= -tol) & (v >= -tol) & (w >= -tol)
        o = own[y0:y1, x0:x1]
        m &= ((u >= 0) & (v >= 0) & (w >= 0)) | (o < 0)
        if not m.any():
            continue
        q = u[..., None] * V[F[i, 0]] + v[..., None] * V[F[i, 1]] + w[..., None] * V[F[i, 2]]
        pos[y0:y1, x0:x1][m] = q[m]
        o[m] = tag[i]
    return pos, own


def spread(img, have, times):
    """Grow painted texels outward so mipmaps never pull in blank colour."""
    have = have.copy()
    for _ in range(times):
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            h = np.roll(have, s, ax)
            m = h & ~have
            img[m] = np.roll(img, s, ax)[m]
            have |= m
    return img


def write_png(path, a):
    """a: (h, w, 3 or 4) floats 0..1, row 0 at the top."""
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, c = a.shape
    d = a.reshape(h, -1)
    up = d.copy()
    up[1:] -= d[:-1]
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), up], 1).tobytes()

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if c == 4 else 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    log("wrote", os.path.basename(path), a.shape, os.path.getsize(path) // 1024, "KB")


def write_jpg(path, a, quality=93):
    h, w, _ = a.shape
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    buf = np.ones((h, w, 4), f32)
    buf[..., :3] = np.clip(a[::-1], 0, 1)
    im.pixels.foreach_set(buf.ravel())
    im.filepath_raw = path
    im.file_format = "JPEG"
    im.save(quality=quality)
    log("wrote", os.path.basename(path), a.shape, os.path.getsize(path) // 1024, "KB")
    return im


# ------------------------------------------------------------------ painting
class Painter:
    """Hand-painted resin look: strata colour, brush strokes, dry-brushed edges,
    dark washes in the creases, moss where it could grow."""

    def __init__(self, body, mark, vol, pal, lamps):
        self.body, self.mark, self.vol, self.pal, self.lamps = body, mark, vol, pal, lamps

    def relief(self, p, marks):
        """Fine field for a set of points that all belong to one mesh."""
        if marks:
            return self.mark.field(p, True)
        return self.body.field(p, True)

    def shade(self, p, marks, e):
        eye = np.eye(3, dtype=f32)
        d0, mat = self.relief(p, marks)
        g = np.zeros((len(p), 3), f32)
        lap = -6 * d0
        for a in range(3):
            hi, _ = self.relief(p + eye[a] * e, marks)
            lo, _ = self.relief(p - eye[a] * e, marks)
            g[:, a] = hi - lo
            lap += hi + lo
        n = g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]
        lap = lap / (6 * e)
        edge = np.clip((lap - 0.05) * 2.4, 0, 1)
        crease = np.clip((-lap - 0.03) * 2.8, 0, 1)
        ao = self.vol.ao(p, n)
        stroke = fbm(p, (9, 5, 9), 5, 3) - 0.5
        fine = noise(p, (42, 18, 42), 9) - 0.5
        up = np.clip(n[:, 1], -1, 1)
        base = np.zeros((len(p), 3), f32)
        moss = np.zeros(len(p), f32)
        if marks:
            for i in np.unique(mat):
                m = mat == i
                s = self.mark.pieces[max(i, 0)]
                base[m] = s.paint(p[m], n[m])
                moss[m] = s.moss
            moss *= step(0.25, 0.8, up) * step(0.35, 0.7, fbm(p, 3.2, 61, 3) + 0.12)
            worn = np.minimum(base * 1.35 + 0.10, 1)
            inlay = np.zeros(len(p), f32)
        else:
            base, moss, inlay = self._ground(p, n, mat, up)
            worn = np.minimum(base * 1.45 + np.array([0.09, 0.10, 0.13], f32), 1)
        sand = (mat == SAND) & (not marks)
        k = np.where(sand, 0.25, 1.0).astype(f32)
        value = 1 + stroke * 0.42 * k + fine * 0.10 + (up * 0.5) * 0.20 * k
        c = base * value[:, None]
        if not marks:
            rocky = (~sand).astype(f32)
            mass = self.vol.sample(self.vol.blur[0], p)
            broad = np.clip((0.44 - mass) * 5.0, 0, 1) * rocky
            brush = np.clip(0.35 + 1.5 * (fbm(p, (13, 7, 13), 15, 2) - 0.32), 0, 1)
            c = mix(c, np.minimum(base * 1.9 + np.array([0.10, 0.105, 0.12], f32), 1), broad * brush * 0.72)
            c = mix(c, base * np.array([0.45, 0.43, 0.55], f32), np.clip((mass - 0.58) * 3.2, 0, 1) * rocky * 0.7)
            f1, f2, who = cells(p[:, 0] + p[:, 1] * 0.7 + 0.06 * (stroke + fine), p[:, 2] - p[:, 1] * 0.6 + 0.06 * stroke, 3.3, 7, 0.9)
            hair = np.clip(1 - (f2 - f1) / 0.010, 0, 1) * (noise(p, 2.4, 19) > 0.56) * rocky * (mat != PADSTONE)
            c = mix(c, base * 0.42, hair * 0.75)
        c = mix(c, worn, edge * 0.62 * k * (0.55 + 0.9 * np.clip(stroke + 0.5, 0, 1)))
        c = mix(c, base * np.array([0.40, 0.38, 0.52], f32), crease * 0.72 * k)
        c = mix(c, c * np.array([0.50, 0.49, 0.68], f32), (1 - ao) * 0.62)
        return np.clip(c, 0, 1), n, ao, np.clip(moss, 0, 1), inlay

    def _ground(self, p, n, mat, up):
        x, y, z = p.T
        pal = self.pal
        base = np.zeros((len(p), 3), f32)
        moss = np.zeros(len(p), f32)
        inlay = np.zeros(len(p), f32)
        grow = fbm(p, 2.6, 61, 3)
        q = flat(x, z)
        # sand
        t = np.clip(0.5 + (self.body.bed(x, z) + 0.06) * 3.2 + (fbm(q, 2.4, 71, 3) - 0.5) * 1.1, 0, 1)
        sand = mix(pal["sand_low"], pal["sand_high"], t)
        speck = noise(q, 60, 13)
        sand = mix(sand, pal["sand_low"] * 0.7, (speck > 0.86) * 0.35)
        sand = mix(sand, np.minimum(pal["sand_high"] * 1.12, 1), (speck < 0.12) * 0.4)
        # strata
        L, b, e, off = self.body.strata(p)
        rock_ = pal["strata"][L] * (0.88 + 0.24 * _A[(L * 97 + b * 13) & 65535])[:, None]
        rock_ = mix(rock_, pal["vein"], step(0.60, 0.72, noise(p, (2.2, 26, 2.2), 17)) * 0.28)
        rock_ = mix(rock_, pal["deep"], step(-0.35, -1.0, y) * 0.7)
        stone = mix(pal["rim"], pal["rim2"], np.clip(fbm(p, 1.7, 83, 3) * 1.6 - 0.3, 0, 1))
        pad = mix(pal["pad"], pal["pad2"], np.clip(fbm(q, 2.2, 23, 3) * 1.7 - 0.35, 0, 1))
        for m, c in ((SAND, sand), (SIDE, rock_), (STONE, stone), (PLINTH, mix(stone, pal["pad"], 0.45)), (PADSTONE, pad)):
            s = mat == m
            base[s] = c[s]
        rocky = (mat == STONE) | (mat == PLINTH) | (mat == SIDE)
        moss = np.where(rocky, step(0.15, 0.75, up) * step(0.46, 0.66, grow) * (y > -0.5), 0).astype(f32)
        for (cx, cz), cr in ((SPIRES[0], 0.335), (SPIRES[1], 0.335), (BEACON, 0.45)):
            r = np.hypot(x - cx, z - cz)
            moss = np.where((mat == PLINTH) & (r < cr + 0.03), moss * step(cr * 0.62, cr * 0.98, r + 0.10 * (grow - 0.5)), moss)
        moss = np.where((mat == SIDE) | (mat == STONE), np.maximum(moss, step(0.55, 0.7, grow) * step(-0.42, 0.02, y) * (up > -0.2) * 0.8), moss)
        for k, (cx, cz) in enumerate(PADS):
            r = np.hypot(x - cx, z - cz)
            s = (mat == PADSTONE) & (r < 1.0)
            inlay = np.where(s, np.maximum(inlay, step(0.020, 0.015, np.abs(r - 0.786)) * (up > 0.6)), inlay)
            # Worn paler where feet land, a little growth at the lip only.
            _l, star, half = compass(x - cx, z - cz)
            base = np.where((s & star & half)[:, None], mix(base, pal["pad2"] * 1.30, np.full(len(p), 0.60, f32)), base)
            base = np.where((s & star & ~half)[:, None], base * 0.72, base)
            base = np.where((s & (r < 0.74))[:, None], mix(base, pal["pad2"] * 1.10, step(0.75, 0.1, r) * 0.40), base)
            moss = np.where(s, step(0.86, 0.95, r) * step(0.50, 0.68, grow) * 0.7, moss)
        base = mix(base, pal["brass"], inlay * 0.55)
        # B carries two flags: full for the seat ring, about a third for sand.
        inlay = np.where(mat == SAND, 0.35, inlay)
        return base.astype(f32), moss.astype(f32), inlay.astype(f32)

    def pool(self, p):
        """Soft light that each lantern throws on what surrounds it."""
        o = np.zeros(len(p), f32)
        for c, r in self.lamps:
            d = np.linalg.norm(p - np.array(c, f32), axis=1) / r
            o = np.maximum(o, np.clip(1 - d, 0, 1) ** 2)
        return o


def bake(name, ob, group, uv, painter, N, size_mask):
    me = ob.data
    V, F = arrays(me)
    pos, own = rasterize(V, F, uv, N, group)
    log("raster", N, "%.0f%% used" % ((own >= 0).mean() * 100))
    alb = np.zeros((N, N, 3), f32)
    nor = np.zeros((N, N, 3), f32) + 0.5
    msk = np.zeros((N, N, 4), f32)
    for marks in (False, True):
        sel = (own == 2) if marks else ((own >= 0) & (own != 2))
        P = pos[sel]
        if not len(P):
            continue
        # Texel order is spatially coherent, which keeps the piece culling cheap.
        out = [[], [], []]
        for c in np.array_split(P, max(1, len(P) // 120000)):
            field = painter.relief
            for _ in range(1):      # settle onto the real surface under the decimated one
                e = 0.012
                d, _m = field(c, marks)
                g = np.stack([field(c + np.eye(3, dtype=f32)[a] * e, marks)[0] - d for a in range(3)], 1) / e
                s = np.clip(d / np.maximum((g * g).sum(1), 0.3), -0.02, 0.02)
                c = (c - g * s[:, None]).astype(f32)
            col, n, ao, moss, inlay = painter.shade(c, marks, 0.0075)
            out[0].append(col)
            out[1].append(n * 0.5 + 0.5)
            out[2].append(np.stack([ao, moss, inlay, painter.pool(c)], 1))
        alb[sel], nor[sel], msk[sel] = (np.concatenate(o) for o in out)
        log("painted", "landmark" if marks else "ground", len(P))
    have = own >= 0
    grow = N // 128
    spread(alb, have, grow)
    spread(nor, have, grow)
    spread(msk, have, grow)
    # Files store row 0 at the top. Blender's v runs upward and the exporter flips it.
    im = write_jpg(os.path.join(MODELS, "island_%s_albedo.jpg" % name), alb[::-1])
    write_png(os.path.join(MODELS, "island_%s_normal.png" % name), nor[::-1])
    k = N // size_mask
    msk = msk.reshape(size_mask, k, size_mask, k, 4).mean((1, 3))
    write_png(os.path.join(MODELS, "island_%s_mask.png" % name), msk[::-1])
    return im


# ------------------------------------------------------------------ planar maps
def top_map(name, body, mark, N):
    """RG: slope of wind ripples and cracks. B: ground height -0.3..0.3. A: cracks.
    Sampled by the ground and the water. Row 0 is z = -TOP_Z."""
    def lattice(M):
        x = (np.arange(M, dtype=f32) + 0.5) / M * 2 * TOP_X - TOP_X
        z = (np.arange(M, dtype=f32) + 0.5) / M * 2 * TOP_Z - TOP_Z
        X, Z = np.meshgrid(x, z)
        return X.ravel(), Z.ravel()

    # Heights are searched on a half-size lattice; only the sand detail needs more.
    M = N // 2
    X, Z = lattice(M)

    def solid(y):
        p = np.stack([X, y, Z], 1).astype(f32)
        d = np.concatenate([np.minimum(body.field(c)[0], mark.field(c)[0]) for c in np.array_split(p, max(1, len(p) // 200000))])
        return d < 0
    # Highest solid level on a coarse ladder, then bisect up from it.
    y = body.bed(X, Z).astype(f32)
    for lv in np.linspace(-0.08, 0.28, 13):
        up = np.maximum(y, lv).astype(f32)
        s = solid(up) & (up > y)
        y = np.where(s, up, y)
    lo, hi = y.copy(), y + 0.03
    for _ in range(3):
        mid = (lo + hi) / 2
        s = solid(mid)
        lo, hi = np.where(s, mid, lo), np.where(s, hi, mid)
    h = np.pad(lo.reshape(M, M), 1, mode="edge")
    k = (np.arange(N) + 0.5) / 2 + 0.5
    i = np.floor(k).astype(int)
    f = (k - i).astype(f32)
    h = h[i] * (1 - f)[:, None] + h[i + 1] * f[:, None]
    H = h[:, i] * (1 - f)[None] + h[:, i + 1] * f[None]
    X, Z = lattice(N)
    q = flat(X, Z)
    bed = body.bed(X, Z)
    sandy = step(0.03, 0.004, H.ravel() - bed) * step(0.95, 0.88, np.hypot(X / RX, Z / RZ))
    # Wind ripples bend around the dunes and fade in the hollows.
    w = np.radians(body.cfg.get("wind", 28))
    s = (X * math.cos(w) + Z * math.sin(w)) * 6.6 + 1.9 * fbm(q, 1.1, 91, 2) * 2 + 0.7 * noise(q, 3.1, 92)
    f = s % 1.0
    wave = np.where(f < 0.68, f / 0.68, (1 - f) / 0.32)
    wave = wave * wave * (3 - 2 * wave)
    hollow = step(-0.075, -0.125, bed + 0.03 * (noise(q, 4, 93) - 0.5))
    amp = 0.013 * (0.35 + 0.9 * noise(q, 1.6, 94)) * (1 - hollow)
    f1, f2, who = cells(X + 0.05 * noise(q, 6, 95), Z + 0.05 * noise(q, 6, 96), 3.1, 97, 0.85)
    e = f2 - f1
    crack = np.clip(1 - e / 0.030, 0, 1) * hollow
    curl = np.clip(e / 0.16, 0, 1)
    D = ((wave * amp + hollow * (0.010 * (1 - (1 - curl) ** 2) * -1 + 0.012 * (1 - np.clip(1 - e / 0.05, 0, 1)))) * sandy).reshape(N, N)
    dx = np.gradient(D, 2 * TOP_X / N, axis=1)
    dz = np.gradient(D, 2 * TOP_Z / N, axis=0)
    crack = (crack * sandy).reshape(N, N)
    out = np.stack([0.5 - dx * 1.0, 0.5 - dz * 1.0, H / 0.6 + 0.5, crack], -1)
    write_png(os.path.join(MODELS, "island_%s_top.png" % name), out)
    return H


# ------------------------------------------------------------------ small painted meshes
class Sprigs:
    """Many small plants or props in one vertex-painted mesh.

    COLOR rgb: paint (sRGB), a: pivot height or glow (see each user)
    UV:  x bend weight 0..1, y random phase
    UV2: pivot x and z, mapped from -4..4 to 0..1
    """

    def __init__(self, seed=1, trim=False):
        self.trim = trim            # COLOR.a means lamp glass instead of pivot height
        self.V, self.F, self.C, self.W, self.P = [], [], [], [], []
        self.n = 0
        self.rng = np.random.default_rng(seed)
        self.piv = (0, 0, 0)
        self.phase = 0.0

    def at(self, x, y, z):
        """Start a new plant; everything added next grows from this point."""
        self.piv = (x, y, z)
        self.phase = float(self.rng.random())
        return self

    def add(self, V, F, col, bend=0.0, a=None):
        V = np.asarray(V, float) + np.array(self.piv)
        n = len(V)
        col = np.asarray(col, float)
        if col.ndim == 1:
            col = np.repeat(col[None], n, 0)
        bend = np.full(n, bend, float) if np.isscalar(bend) else np.asarray(bend, float)
        alpha = (0.0 if self.trim else np.clip(self.piv[1] + 0.5, 0, 1)) if a is None else a
        self.V.append(V)
        self.F += [tuple(int(i) + self.n for i in f) for f in F]
        self.C.append(np.concatenate([np.clip(col, 0, 1), np.full((n, 1), alpha)], 1))
        self.W.append(np.stack([bend, np.full(n, self.phase)], 1))
        self.P.append(np.repeat([[self.piv[0] / 8 + 0.5, self.piv[2] / 8 + 0.5]], n, 0))
        self.n += n

    # -- shapes, all relative to the pivot
    def tube(self, pts, radii, c0, c1, sides=5, bend=(0, 1), cap=True, a=None, wob=0.0):
        P = np.asarray(pts, float)
        n = len(P)
        R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        ref = np.array([0, 1, 0]) if abs(T[0][1]) < 0.8 else np.array([1, 0, 0])
        V, C, W = [], [], []
        for i in range(n):
            u = np.cross(T[i], ref)
            u /= np.linalg.norm(u)
            v = np.cross(T[i], u)
            t = i / (n - 1)
            for k in range(sides):
                q = 2 * math.pi * k / sides
                r = R[i] * (1 + wob * (self.rng.random() - 0.5))
                V.append(P[i] + (u * math.cos(q) + v * math.sin(q)) * r)
                C.append(mix(np.array(c0), np.array(c1), t) * (0.9 + 0.2 * self.rng.random()))
                W.append(bend[0] + (bend[1] - bend[0]) * t)
        F = [(i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k, i * sides + k)
             for i in range(n - 1) for k in range(sides)]
        if cap:
            F.append(tuple((n - 1) * sides + k for k in range(sides)))
        self.add(V, F, np.array(C), W, a)

    def blade(self, height, lean, yaw, width, c0, c1, segs=4, curl=0.5, bend=1.0, y0=0.0, fold=0.35):
        """Grass blade: a narrow folded strip that arcs over."""
        d = np.array([math.cos(yaw), 0, math.sin(yaw)])
        s = np.array([-math.sin(yaw), 0, math.cos(yaw)])
        V, C, W = [], [], []
        for i in range(segs + 1):
            t = i / segs
            p = d * lean * (t ** (1 + curl)) + np.array([0, y0 + height * (t - 0.18 * curl * t * t), 0])
            w = width * (1 - t) ** 0.6 * (0.55 + 0.9 * min(t * 3, 1)) if i < segs else 0
            c = mix(np.array(c0), np.array(c1), t)
            if i < segs:
                V += [p - s * w, p + d * w * fold, p + s * w]
                C += [c * 0.92, c * 1.08, c * 0.92]
                W += [t * t * bend] * 3
            else:
                V.append(p)
                C.append(c)
                W.append(bend)
        F = []
        for i in range(segs - 1):
            a, b = i * 3, i * 3 + 3
            F += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
        a = (segs - 1) * 3
        F += [(a, a + 1, segs * 3), (a + 1, a + 2, segs * 3)]
        self.add(V, F, np.array(C), W)

    def ball(self, c, r, col, col2=None, rings=4, sides=7, bend=0.0, squash=1.0, bump=0.0, a=None, top=1.0):
        V, C = [], []
        r = np.array([r, r * squash, r], float) if np.isscalar(r) else np.array(r, float)
        col2 = col if col2 is None else col2
        for i in range(rings + 1):
            ph = math.pi * i / rings
            for k in range(sides):
                q = 2 * math.pi * (k + 0.5 * (i % 2)) / sides
                s = 1 + bump * (self.rng.random() - 0.5)
                V.append(np.array([math.sin(ph) * math.cos(q), math.cos(ph) * top, math.sin(ph) * math.sin(q)]) * r * s + np.array(c))
                C.append(mix(np.array(col2), np.array(col), (math.cos(ph) + 1) / 2))
        F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
             for i in range(rings) for k in range(sides)]
        self.add(V, F, np.array(C), bend, a)

    def slab(self, c, half, col, rot=(0, 0, 0), bend=0.0, a=None, taper=1.0):
        m = np.array(euler(*rot))
        V = [np.array([x * half[0] * (taper if y > 0 else 1), y * half[1], z * half[2] * (taper if y > 0 else 1)]) for y in (-1, 1) for x in (-1, 1) for z in (-1, 1)]
        V = [m @ v + np.array(c) for v in V]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        col = np.array(col)
        # Separate faces keep hard edges and allow a little value change per side.
        for f in F:
            self.add([V[i] for i in f], [(0, 1, 2, 3)], np.repeat([col * self.rng.uniform(0.92, 1.06)], 4, 0), bend, a)

    def mesh(self, name, smooth=True):
        V = np.concatenate(self.V)
        ob = make(name, V, self.F)
        me = ob.data
        C, W, P = (np.concatenate(x) for x in (self.C, self.W, self.P))
        li = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", li)
        for nm, q in (("bend", W), ("pivot", P)):
            q = q[li].copy()
            q[:, 1] = 1 - q[:, 1]       # the exporter flips v
            me.uv_layers.new(name=nm).data.foreach_set("uv", q.astype(f32).ravel())
        att = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        att.data.foreach_set("color", C[li].astype(f32).ravel())
        me.color_attributes.active_color = att
        me.color_attributes.render_color_index = 0
        for p in me.polygons:
            p.use_smooth = smooth
        bpy.context.view_layer.objects.active = ob
        for o in bpy.data.objects:
            o.select_set(o == ob)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.object.mode_set(mode="OBJECT")
        log(name, len(me.polygons), "tris", len(me.vertices), "verts")
        return ob


# ------------------------------------------------------------------ water
def water_mesh(body, cell=0.096):
    """One sheet over the basin and through the notches. UV2-free: position is enough."""
    nx, nz = int(2 * RX / cell) + 1, int(2 * RZ / cell) + 1
    xs, zs = np.linspace(-RX, RX, nx), np.linspace(-RZ, RZ, nz)
    X, Z = np.meshgrid(xs, zs)
    x, z = X.ravel(), Z.ravel()
    u = np.hypot(x / RX, z / RZ)
    a = np.arctan2(z / RZ, x / RX)
    lim = np.full(len(x), 0.945)
    for n in body.notches:
        t = np.abs((a - n + math.pi) % (2 * math.pi) - math.pi)
        lim = np.where(t < 0.13, 1.0, lim)
    ok = u < lim
    for cx, cz in PADS:                     # nothing to see under the plateaus
        ok &= np.hypot(x - cx, z - cz) > 0.84
    keep = {}
    P, F = [], []
    idx = np.full(len(x), -1)
    for i in np.nonzero(ok)[0]:
        idx[i] = len(P)
        P.append((x[i], WATER_Y, z[i]))
    for j in range(nz - 1):
        for i in range(nx - 1):
            q = [idx[j * nx + i], idx[j * nx + i + 1], idx[(j + 1) * nx + i + 1], idx[(j + 1) * nx + i]]
            q = [int(k) for k in q if k >= 0]
            if len(q) >= 3:
                F.append(tuple(reversed(q)))
    ob = make("water", P, F)
    for p in ob.data.polygons:
        p.use_smooth = True
    tidy(ob)
    log("water", len(ob.data.polygons), "tris")
    return ob


def fall_mesh(body, segs=16, across=5):
    """Ribbons that leave each notch, arc over the rim and drop.
    UV: across, along. UV2: the notch position, so the sheet follows the change there."""
    V, F, U, P2 = [], [], [], []
    for n in body.notches:
        w = 0.052
        path = [(0.90, WATER_Y + 0.004), (0.96, WATER_Y + 0.002), (1.0, WATER_Y - 0.006), (1.022, WATER_Y - 0.04)]
        for i in range(1, segs - 2):
            t = i / (segs - 3)
            path.append((1.026 + 0.028 * math.sqrt(t), WATER_Y - 0.05 - 1.12 * t ** 1.25))
        cx, cz = body.ring(n, 0.97)
        base = len(V)
        for i, (u, y) in enumerate(path):
            t = i / (len(path) - 1)
            for k in range(across):
                s = k / (across - 1) * 2 - 1
                a = n + s * w * (1.05 - 0.22 * t + 0.10 * math.sin(t * 9 + n * 5) * t)
                x, z = body.ring(a, u - 0.006 * s * s * (i > 2))
                V.append((x, y, z))
                U.append((k / (across - 1), t))
                P2.append((cx / 8 + 0.5, cz / 8 + 0.5))
        for i in range(len(path) - 1):
            for k in range(across - 1):
                q = base + i * across + k
                F.append((q, q + across, q + across + 1, q + 1))
    ob = make("falls", V, F)
    me = ob.data
    li = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    for nm, q in (("flow", np.array(U)), ("pivot", np.array(P2))):
        q = q[li].copy()
        q[:, 1] = 1 - q[:, 1]
        me.uv_layers.new(name=nm).data.foreach_set("uv", q.astype(f32).ravel())
    for p in me.polygons:
        p.use_smooth = True
    tidy(ob)
    return ob


def tidy(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.data.objects:
        o.select_set(o == ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------------------------ build and export
def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def sculpt(name, cfg, mark_pieces, pal, lamps, draft=False, body_tris=12800, mark_tris=7400):
    """Body and landmark in one mesh with one atlas. Returns (object, Body, height map)."""
    os.makedirs(MODELS, exist_ok=True)
    body = Body(cfg)
    mark = Group(mark_pieces)
    v = 0.04 if draft else 0.03
    vol = Volume([lambda p: body.field(p)[0]], v)
    log("volume", vol.shape)
    sky = vol.skyline()
    top = polygonize(vol.dist, vol.lo, v, lambda p: body.field(p)[0], body_tris, "body")
    # The landmark is small and needs a finer grid.
    lo = np.min([s.c - s.r for s in mark_pieces if not s.cut], 0) - 0.03
    hi = np.max([s.c + s.r for s in mark_pieces if not s.cut], 0) + 0.03
    lo[1] = max(lo[1], -0.16)
    mv = 0.015 if draft else 0.012
    ax = [np.arange(lo[a], hi[a] + mv, mv, dtype=f32) for a in range(3)]
    P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    D = np.concatenate([mark.field(c)[0] for c in np.array_split(P, max(1, len(P) // 250000))])
    # Close the cut at the bottom of the box.
    D = np.maximum(D, lo[1] + mv * 2 - P[:, 1]).reshape([len(a) for a in ax])
    m = polygonize(D, lo, mv, lambda p: mark.field(p)[0], mark_tris, "mark")
    n_body = len(top.data.polygons)
    bpy.context.view_layer.objects.active = top
    for o in bpy.data.objects:
        o.select_set(o in (top, m))
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for p in ob.data.polygons:
        p.use_smooth = True
    marks = np.arange(len(ob.data.polygons)) >= n_body
    group, uv = Atlas.unwrap(ob, marks, sky)
    # Occlusion should also see the landmark.
    vol = Volume([lambda p: body.field(p)[0], lambda p: mark.field(p)[0]], v)
    painter = Painter(body, mark, vol, pal, lamps)
    N = 1024 if draft else 2048
    im = bake(name, ob, group, uv, painter, N, N // 2)
    H = top_map(name, body, mark, 512 if draft else 1024)
    mat = bpy.data.materials.new("paint")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    nt.links.new(tex.outputs[0], next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob, body, H


def base(name, cfg, mark_pieces, pal, lamps):
    """Sculpt, bake, water and falls. With `-- plants` it reopens the saved island
    and keeps all of that, so planting can be tuned in seconds."""
    if "plants" not in args():
        reset()
        _, body, H = sculpt(name, cfg, mark_pieces(), pal, lamps, "draft" in args())
        water_mesh(body)
        fall_mesh(body)
        return body, H
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SOURCE, "island_%s.blend" % name))
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] not in ("body", "water", "falls"):
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if not me.users:
            bpy.data.meshes.remove(me)
    im = bpy.data.images.load(os.path.join(MODELS, "island_%s_top.png" % name))
    im.colorspace_settings.name = "Non-Color"
    n = im.size[0]
    q = np.zeros(n * n * 4, f32)
    im.pixels.foreach_get(q)
    bpy.data.images.remove(im)
    return Body(cfg), (q.reshape(n, n, 4)[::-1, :, 2] - 0.5) * 0.6


def height_at(H, x, z):
    N = H.shape[0]
    i = int(np.clip((x / (2 * TOP_X) + 0.5) * N, 0, N - 1))
    j = int(np.clip((z / (2 * TOP_Z) + 0.5) * N, 0, N - 1))
    return float(H[j, i])


def export(name):
    os.makedirs(SOURCE, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, "island_%s.glb" % name), export_format="GLB", use_selection=True, export_yup=True,
        export_apply=False, export_animations=False, export_materials="NONE", export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True)
    for im in bpy.data.images:
        if im.name.startswith("island_"):
            im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SOURCE, "island_%s.blend" % name), compress=True)
    log("exported", name, {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


# ------------------------------------------------------------------ paint helpers
def timber(axis, light="#9c8a72", dark="#4c3d35", seed=0, wear=0.5):
    """Weathered wood: long grain along `axis`, bleached on top, dark in the splits."""
    ax = np.array(axis, f32)
    ax /= np.linalg.norm(ax)
    c0, c1 = rgb(light), rgb(dark)

    def paint(p, n):
        t = p @ ax
        q = (p - t[:, None] * ax) * 46 + t[:, None] * ax * 3.2
        g = noise(q.astype(f32), 1, seed) * 0.65 + noise(q.astype(f32), 2.3, seed + 4) * 0.35
        c = mix(c1, c0, np.clip(g * 1.5 - 0.3 + 0.25 * n[:, 1] * wear, 0, 1))
        return mix(c, c1 * 0.7, step(0.80, 0.90, noise(q.astype(f32), 1.4, seed + 9)) * 0.7)

    def carve(p):
        t = p @ ax
        q = ((p - t[:, None] * ax) * 46 + t[:, None] * ax * 3.2).astype(f32)
        return 0.0045 * noise(q, 1, seed)
    return paint, carve


def masonry(c0, c1, seed=0, freq=3.0):
    """Mottled painted stone between two colours."""
    a, b = rgb(c0), rgb(c1)

    def paint(p, n):
        return mix(a, b, np.clip(fbm(p, freq, seed, 3) * 1.8 - 0.4 + 0.15 * n[:, 1], 0, 1))

    def carve(p):
        return 0.012 * (fbm(p, 14, seed + 2, 3) - 0.3)
    return paint, carve


def iron(p, n):
    return mix(rgb("#3b3d46"), rgb("#9a5a34"), step(0.45, 0.72, fbm(p, 14, 6, 3)))


def world_of(origin, ax, ay, az):
    """Local (a, b, c) to game space along three axes."""
    o, m = np.array(origin, float), np.array([ax, ay, az], float)
    return lambda a, b, c: o + np.array([a, b, c], float) @ m
