"""Paints the captain's chart that covers the table.

  Blender --background --python art/world/table_chart.py      (numpy only, about 20 s)

Writes three textures into assets/models:
  table_chart.png  painted vellum: depth washes, land tint, folds, stains, pin holes
  table_lines.png  distance fields for the line work, so it stays sharp at any zoom
                   R gilt engraving, G pale ink, B solid fills (0.5 is the stroke edge)
  table_grain.png  tiling vellum surface: R tone, GB surface slope

The sheet covers x -9.75..9.75 and z -9.6..8.4 of the table. The game camera looks
from +Z, so z runs down the image.
"""
import os, struct, sys, zlib
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
N = 2048
X0, X1, Z0, Z1 = -9.75, 9.75, -9.6, 8.4
SPREAD = 0.08           # world units covered by half of a distance channel
ISLANDS = [(-5.22, 0.0), (0.0, 0.0), (5.22, 0.0)]
rng = np.random.default_rng(41)

xs = X0 + (np.arange(N) + 0.5) / N * (X1 - X0)
zs = Z0 + (np.arange(N) + 0.5) / N * (Z1 - Z0)
X, Z = np.meshgrid(xs.astype(np.float32), zs.astype(np.float32))


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)], np.float32)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def save(name, a):
    """Tiny PNG writer so the painter needs nothing but numpy."""
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = a.shape[:2]
    raw = np.zeros((h, w * 3 + 1), np.uint8)
    raw[:, 1:] = a.reshape(h, -1)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ noise
def lattice(u, v, seed, wrap=0):
    """Gradient noise in about -1..1. `wrap` repeats the lattice for tiling."""
    iu, iv = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    fu, fv = u - iu, v - iv
    table = np.random.default_rng(seed).random((256, 256)) * 2 * np.pi

    def g(du, dv):
        a, b = iu + du, iv + dv
        if wrap:
            a, b = a % wrap, b % wrap
        t = table[b & 255, a & 255]
        return np.cos(t) * (fu - du) + np.sin(t) * (fv - dv)
    su, sv = fu ** 3 * (fu * (fu * 6 - 15) + 10), fv ** 3 * (fv * (fv * 6 - 15) + 10)
    top = g(0, 0) * (1 - su) + g(1, 0) * su
    bot = g(0, 1) * (1 - su) + g(1, 1) * su
    return ((top * (1 - sv) + bot * sv) * 1.5).astype(np.float32)


def fbm(u, v, freq, seed, octaves=4):
    out, amp = 0, 1.0
    for o in range(octaves):
        out = out + lattice(u * freq * 2 ** o + 31.7 * o, v * freq * 2 ** o + 12.9 * o, seed + o) * amp
        amp *= 0.5
    return out / 1.6


# ------------------------------------------------------------------ line work
gilt = np.full((N, N), -9.0, np.float32)    # positive inside a stroke
ink = gilt.copy()
fill = gilt.copy()


def window(x0, x1, z0, z1, pad=0.1):
    a = np.clip(((np.array([x0 - pad, x1 + pad]) - X0) / (X1 - X0) * N).astype(int) + [0, 1], 0, N)
    b = np.clip(((np.array([z0 - pad, z1 + pad]) - Z0) / (Z1 - Z0) * N).astype(int) + [0, 1], 0, N)
    return slice(b[0], b[1]), slice(a[0], a[1])


def put(D, win, val):
    if win[0].stop > win[0].start and win[1].stop > win[1].start:
        D[win] = np.maximum(D[win], val)


def seg(D, a, b, w):
    a, b = np.array(a, float), np.array(b, float)
    win = window(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))
    d = b - a
    px, pz = X[win] - a[0], Z[win] - a[1]
    t = np.clip((px * d[0] + pz * d[1]) / max(d @ d, 1e-9), 0, 1)
    put(D, win, w - np.hypot(px - t * d[0], pz - t * d[1]))


def path(D, pts, w):
    for a, b in zip(pts[:-1], pts[1:]):
        seg(D, a, b, w)


def ring(D, c, r, w):
    win = window(c[0] - r, c[0] + r, c[1] - r, c[1] + r)
    put(D, win, w - np.abs(np.hypot(X[win] - c[0], Z[win] - c[1]) - r))


def dot(D, c, r):
    win = window(c[0] - r, c[0] + r, c[1] - r, c[1] + r)
    put(D, win, r - np.hypot(X[win] - c[0], Z[win] - c[1]))


def poly(D, pts):
    """Convex polygon, either winding."""
    P = np.array(pts, float)
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0:
        P = P[::-1]
    win = window(P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max())
    d = np.full(X[win].shape, 9.0, np.float32)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        d = np.minimum(d, -(X[win] - a[0]) * e[1] + (Z[win] - a[1]) * e[0])
    put(D, win, d)


def polar(c, r, deg):
    a = np.radians(deg)
    return (c[0] + np.sin(a) * r, c[1] - np.cos(a) * r)


def arc(c, r, a0, a1, n=10):
    return [polar(c, r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]


# An invented pilot's script. Strokes live in a box 0..1 wide and 0..1.4 tall.
GLYPHS = [
    [[(.5, 0), (.5, 1.4)], [(.5, .45), (.95, .1)]],
    [[(.1, 1.4), (.1, .5), (.5, 0), (.9, .5), (.9, 1.4)]],
    [[(.1, .1), (.5, .9), (.9, .1)], [(.5, .9), (.5, 1.4)]],
    [[(.1, 0), (.1, 1.4)], [(.1, .7), (.8, .7)], [(.8, .35), (.8, 1.05)]],
    [arc((.5, .55), .42, -160, 160), [(.5, .55), (.5, 1.4)]],
    [[(.1, .3), (.9, .3)], [(.5, .3), (.5, 1.1)], [(.2, 1.4), (.5, 1.1), (.8, 1.4)]],
    [arc((.5, .7), .45, 20, 200), [(.2, .1), (.2, .45)]],
    [[(.15, 1.4), (.15, .2), (.85, 1.1), (.85, 0)]],
    [[(.1, .2), (.9, .2)], [(.1, .7), (.9, .7)], [(.5, .7), (.5, 1.4)]],
    [arc((.5, .4), .36, 0, 360, 14), [(.15, 1.3), (.85, 1.3)]],
    [[(.9, 0), (.2, .7), (.9, 1.4)], [(.55, .7), (.95, .7)]],
    [[(.1, 1.0), (.35, .5), (.6, 1.0), (.85, .5)], [(.5, 0), (.5, .22)]],
]
TALLY = [
    [[(.5, .1), (.5, 1.3)]],
    [[(.3, .1), (.3, 1.3)], [(.7, .1), (.7, 1.3)]],
    [[(.15, .1), (.5, 1.3), (.85, .1)]],
    [[(.15, .1), (.5, 1.3), (.85, .1)], [(.2, 1.3), (.8, 1.3)]],
    [arc((.5, .7), .5, 0, 360, 14)],
    [arc((.5, .7), .5, 0, 360, 14), [(.5, .2), (.5, 1.2)]],
    [[(.15, .2), (.85, .2), (.15, 1.3), (.85, 1.3)]],
]


def write(D, marks, at, size, w, turn=0.0, gap=1.35):
    """Set a row of glyphs centred on `at`, reading along `turn` degrees."""
    a = np.radians(turn)
    total = (len(marks) - 1) * gap + 1
    for i, g in enumerate(marks):
        for stroke in g:
            pts = []
            for u, v in stroke:
                p, q = (i * gap + u - total / 2) * size, (v - 0.7) * size
                pts.append((at[0] + p * np.cos(a) - q * np.sin(a), at[1] + p * np.sin(a) + q * np.cos(a)))
            path(D, pts, w)


def word(n, bank=GLYPHS):
    out = []
    while len(out) < n:
        k = int(rng.integers(0, len(bank)))
        if not out or out[-1] != k:
            out.append(k)
    return [bank[k] for k in out]


# ------------------------------------------------------------------ sea floor
warp_x, warp_z = fbm(X, Z, 0.35, 5, 3) * 0.9, fbm(X, Z, 0.35, 15, 3) * 0.9
depth = fbm(X + warp_x, Z + warp_z, 0.24, 25, 5) * 1.5 - 1.25
# Invented coasts in the corners, a few low shoals elsewhere.
for cx, cz, r, k in [(-9.2, -9.4, 3.2, 2.5), (9.6, -9.0, 3.9, 2.4), (9.6, 7.8, 3.6, 2.4), (-9.6, 7.0, 3.4, 2.3),
                     (-2.4, -9.8, 1.7, 1.2), (3.6, 7.2, 1.5, 1.1), (2.7, -6.6, 0.9, 0.8), (-7.9, 4.0, 0.9, 0.7)]:
    depth += k * np.exp(-((X + warp_x * 0.7 - cx) ** 2 + (Z + warp_z * 0.7 - cz) ** 2) / (r * r))
# The seabed rises softly under each living island.
near = np.full((N, N), 9.0, np.float32)
for cx, cz in ISLANDS:
    near = np.minimum(near, np.hypot((X - cx) / 2.25, (Z - cz) / 2.95))
gz, gx = np.gradient(depth, (Z1 - Z0) / N, (X1 - X0) / N)
slope = np.hypot(gx, gz) + 0.05
land = step(-0.02, 0.02, depth)


def contour(level, w):
    return w - np.abs(depth - level) / slope


gilt = np.maximum(gilt, contour(0.0, 0.017))
for i, level in enumerate([-0.35, -0.75, -1.2, -1.7, -2.2]):
    c = contour(level, 0.0085)
    if i % 2:      # every other fathom line is broken into dashes
        c = np.where(lattice(X * 3.1, Z * 3.1, 77) > -0.12, c, -9)
    ink = np.maximum(ink, c)
# Engraver's hatching on the land side of the coast.
hatch = 0.007 - np.abs((X * 0.8 + Z * 1.0) / 0.085 % 1 - 0.5) * 0.085 * 0.78
ink = np.maximum(ink, np.where((depth > 0.05) & (depth < 0.34 + 0.2 * lattice(X * 1.7, Z * 1.7, 9)), hatch, -9))

# ------------------------------------------------------------------ wind rose
C = (0.0, -0.35)
R = 5.05
for r, w in [(R, 0.020), (R - 0.10, 0.008), (R - 0.52, 0.010), (R - 0.60, 0.007), (1.15, 0.010), (3.3, 0.007)]:
    ring(gilt if w > 0.009 else ink, C, r, w)
for k in range(180):
    long = 0.34 if k % 15 == 0 else (0.20 if k % 5 == 0 else 0.10)
    seg(gilt if k % 5 == 0 else ink, polar(C, R - 0.12, k * 2), polar(C, R - 0.12 - long, k * 2), 0.009 if k % 5 == 0 else 0.007)
for k in range(32):
    if k % 2:
        seg(ink, polar(C, 1.2, k * 11.25), polar(C, R - 0.62, k * 11.25), 0.006)


def point(deg, length, half, base):
    tip, l, r, o = polar(C, length, deg), polar(C, base, deg - half), polar(C, base, deg + half), C
    poly(fill, [tip, r, o])
    for a, b in ((tip, l), (tip, r), (tip, o), (l, o)):
        seg(gilt, a, b, 0.010)


for k in range(8):
    point(k * 45 + 22.5, 3.25, 22, 0.62)
for k in range(4):
    point(k * 90 + 45, 4.1, 24, 0.86)
for k in range(4):
    point(k * 90, 5.0, 26, 1.1)
# Crown of the north point: a small lighthouse flame over three waves.
top = polar(C, R + 0.12, 0)
for dx, h, w in [(0, 0.62, 0.15), (-0.27, 0.40, 0.11), (0.27, 0.40, 0.11)]:
    f = [(top[0] + dx, top[1]), (top[0] + dx + w, top[1] - h * 0.45), (top[0] + dx * 1.5, top[1] - h), (top[0] + dx - w, top[1] - h * 0.45)]
    path(gilt, f + f[:1], 0.013)
    poly(fill, [f[0], f[1], f[2]])
for k in range(8):
    write(gilt, [GLYPHS[(k * 5 + 1) % len(GLYPHS)]], polar(C, R + 0.30, k * 45) if k else polar(C, R + 0.95, 0), 0.17, 0.011, k * 45)

# Portolan web: sixteen nodes, each joined to the far side.
NR = 11.2
for k in range(16):
    for hop in (5, 6, 7, 8):
        if hop == 8 and k > 7:
            continue
        a, b = polar(C, NR, k * 22.5), polar(C, NR, (k + hop) * 22.5)
        (seg(gilt, a, b, 0.0085) if hop == 8 and k % 2 == 0 else seg(ink, a, b, 0.0065))

# Two lesser roses anchor the far corners.
for c, r in [((-6.35, -7.15), 0.72), ((6.5, 5.6), 0.8), ((6.15, -7.3), 0.62)]:
    ring(gilt, c, r, 0.011)
    ring(ink, c, r * 0.86, 0.007)
    for k in range(16):
        L = r * (1.25 if k % 4 == 0 else 0.86 if k % 2 == 0 else 0.55)
        o, t = polar(c, r * 0.16, k * 22.5 + 45), polar(c, L, k * 22.5)
        if k % 2 == 0:
            poly(fill, [t, polar(c, r * 0.2, k * 22.5 + 40), c])
            path(gilt, [polar(c, r * 0.2, k * 22.5 - 40), t, polar(c, r * 0.2, k * 22.5 + 40)], 0.009)
        else:
            seg(ink, c, t, 0.007)

# ------------------------------------------------------------------ living islands' berths, route, soundings
for cx, cz in ISLANDS:
    e = np.hypot((X - cx) / 2.25, (Z - cz) / 2.95)
    ang = np.arctan2((Z - cz) / 2.95, (X - cx) / 2.25)
    for scale, w, dash in [(1.10, 0.014, 0), (1.17, 0.007, 0), (1.30, 0.009, 96)]:
        v = w - np.abs(e - scale) * 2.5
        if dash:
            v = np.where((ang / (2 * np.pi) * dash) % 1 < 0.5, v, -9)
        gilt = np.maximum(gilt, v) if w > 0.008 else gilt
        ink = np.maximum(ink, v) if w <= 0.008 else ink
route = [(-9.3, 3.0), (-8.1, 2.1), (-5.22, 1.2), (-2.6, 0.35), (0, -0.3), (2.6, -0.65), (5.22, -0.2), (7.7, -1.9), (9.2, -3.1)]
P = np.array(route)
t = np.linspace(0, len(P) - 1, 700)
curve = np.stack([np.interp(t, np.arange(len(P)), P[:, i]) for i in (0, 1)], 1)
k = np.ones(61) / 61
curve = np.stack([np.convolve(np.pad(curve[:, i], 30, mode="edge"), k, "valid") for i in (0, 1)], 1)
run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(curve, axis=0).T))])
for i in range(len(curve) - 1):
    if run[i] % 0.30 < 0.17:
        seg(gilt, curve[i], curve[i + 1], 0.016)

taken = []
for _ in range(9000):
    p = (rng.uniform(X0 + 0.9, X1 - 0.9), rng.uniform(Z0 + 0.9, Z1 - 0.9))
    iy, ix = int((p[1] - Z0) / (Z1 - Z0) * N), int((p[0] - X0) / (X1 - X0) * N)
    rr = np.hypot(p[0] - C[0], p[1] - C[1])
    if depth[iy, ix] > -0.25 or near[iy, ix] < 1.38 or abs(rr - R + 0.1) < 0.75 or any(np.hypot(p[0] - q[0], p[1] - q[1]) < 0.62 for q in taken):
        continue
    if any(np.hypot(p[0] - c[0], p[1] - c[1]) < 1.15 for c in [(-6.35, -7.15), (6.5, 5.6), (6.15, -7.3)]):
        continue
    taken.append(p)
    write(ink, word(1 + int(depth[iy, ix] < -1.3), TALLY), p, 0.085, 0.0085, rng.uniform(-6, 6))
for at, n, size, turn in [((-3.6, -7.9), 6, 0.17, -5), ((3.3, -8.05), 7, 0.15, 4), ((-7.6, 5.4), 5, 0.17, 16), ((7.75, 2.75), 5, 0.13, -58),
                          ((-8.35, -1.15), 5, 0.13, 74), ((8.35, -5.35), 4, 0.15, 12), ((0.2, 6.6), 9, 0.17, 0), ((3.9, -5.55), 5, 0.13, 20)]:
    write(gilt, word(n), at, size, size * 0.062, turn)

# ------------------------------------------------------------------ border
for inset, w in [(0.30, 0.020), (0.38, 0.008), (0.60, 0.012)]:
    a, b, c, d = X0 + inset, X1 - inset, Z0 + inset, Z1 - inset
    path(gilt, [(a, c), (b, c), (b, d), (a, d), (a, c)], w)
step_x, step_z = (X1 - X0 - 0.76) / 46, (Z1 - Z0 - 0.76) / 42
for i in range(46):
    a = X0 + 0.38 + i * step_x
    for z in (Z0 + 0.38, Z1 - 0.60):
        if i % 2 == 0:
            poly(fill, [(a, z), (a + step_x, z), (a + step_x, z + 0.22), (a, z + 0.22)])
for i in range(42):
    a = Z0 + 0.38 + i * step_z
    for x in (X0 + 0.38, X1 - 0.60):
        if i % 2 == 0:
            poly(fill, [(x, a), (x + 0.22, a), (x + 0.22, a + step_z), (x, a + step_z)])

# Outside the neat line the sheet is bare.
bare = (X < X0 + 0.27) | (X > X1 - 0.27) | (Z < Z0 + 0.27) | (Z > Z1 - 0.27)
inner = (X > X0 + 0.61) & (X < X1 - 0.61) & (Z > Z0 + 0.61) & (Z < Z1 - 0.61)
for D in (gilt, ink, fill):
    D[bare] = -9
band = ~inner & ~bare
ink[band] = -9

lines = np.stack([gilt, ink, fill], -1) / SPREAD * 0.5 + 0.5
save("table_lines", lines)

# ------------------------------------------------------------------ paint
deep, mid, shoal = rgb("#0c1830"), rgb("#122443"), rgb("#1b3858")
earth, earth2 = rgb("#33303a"), rgb("#443a38")
tone = np.clip((depth + 2.4) / 2.4, 0, 1)
wash = mix(mix(np.broadcast_to(deep, (N, N, 3)), mid, step(0.05, 0.55, tone)), shoal, step(0.6, 1.0, tone))
# Each depth tint was laid as its own wash, so pigment pools along the contours.
pool = np.zeros((N, N), np.float32)
for level in [-0.35, -0.75, -1.2, -1.7]:
    d = (depth - level) / slope
    pool += np.exp(-np.maximum(d, 0) / 0.10) * (d > 0) - 0.6 * np.exp(-np.maximum(-d, 0) / 0.05) * (d < 0)
wash = wash * (1 + 0.13 * pool[..., None])
grit = fbm(X, Z, 1.1, 60, 5)
wash = wash * (1 + 0.24 * grit[..., None])
blot = fbm(X + warp_x, Z - warp_z, 0.5, 90, 4)
wash = mix(wash, wash * np.array([0.80, 0.90, 1.16], np.float32), step(-0.1, 0.5, blot) * 0.6)
soil = mix(np.broadcast_to(earth, (N, N, 3)), earth2, step(0.1, 0.9, depth + 0.4 * grit)) * (1 + 0.3 * grit[..., None])
col = mix(wash, soil, land)
# Outside the neat line the vellum was never painted.
col = np.where(bare[..., None], rgb("#23263a") * (1 + 0.35 * grit[..., None]), col)
coast = np.exp(-np.abs(depth) / slope / 0.12) * (depth < 0) * ~bare
col = col * (1 - 0.28 * coast[..., None])

# Folded once each way and twice across: creases are scuffed pale with a dark valley.
def crease(d, along, seed):
    wob = lattice(along * 0.9, along * 0 + seed, seed) * 0.018 + lattice(along * 5, along * 0 + 3.3, seed + 1) * 0.004
    d = d + wob
    wear = 0.45 + 0.55 * step(-0.35, 0.5, lattice(along * 1.3, along * 0 + 7.7, seed + 2))
    fray = 0.6 + 0.8 * lattice(X * 9, Z * 9, seed + 3)
    return np.exp(-(d / 0.016) ** 2) * wear * np.clip(fray, 0, 1.4), np.exp(-((d - 0.045) / 0.04) ** 2) * wear
scuff, dip = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
folds_x, folds_z = [-4.875 - 2.24, -2.61, 2.61, 7.115], [-5.1, 3.9]
for i, f in enumerate(folds_x):
    a, b = crease(X - f, Z, 200 + i * 5); scuff += a; dip += b
for i, f in enumerate(folds_z):
    a, b = crease(Z - f, X, 240 + i * 5); scuff += a; dip += b
for fx in folds_x:
    for fz in folds_z:
        d = np.hypot(X - fx, Z - fz)
        scuff += np.exp(-(d / 0.13) ** 2) * np.clip(0.4 + 1.6 * lattice(X * 11, Z * 11, 300), 0, 1.2)
col = col * (1 - 0.26 * np.clip(dip, 0, 1)[..., None])
col = mix(col, rgb("#5d6b86"), np.clip(scuff, 0, 1) * 0.50)

# Handling marks: worn margins, foxing, scratches, an old coffee ring.
edge = np.minimum(np.minimum(X - X0, X1 - X), np.minimum(Z - Z0, Z1 - Z))
col = mix(col, rgb("#4a4a5c"), np.clip(1 - (edge + 0.10 * grit) / 0.30, 0, 1) * 0.55)
fox = step(0.62, 1.05, lattice(X * 1.3, Z * 1.3, 400) + 0.30 * lattice(X * 6, Z * 6, 401))
col = mix(col, rgb("#4b3a34"), fox * 0.22)
for _ in range(90):
    p = np.array([rng.uniform(X0, X1), rng.uniform(Z0, Z1)])
    a, L = rng.uniform(0, np.pi), rng.uniform(0.2, 1.3)
    q = p + np.array([np.cos(a), np.sin(a)]) * L
    win = window(min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1]))
    d = q - p
    px, pz = X[win] - p[0], Z[win] - p[1]
    s = np.clip((px * d[0] + pz * d[1]) / (d @ d), 0, 1)
    v = np.exp(-(np.hypot(px - s * d[0], pz - s * d[1]) / 0.008) ** 2) * np.sin(np.pi * s) * rng.uniform(0.05, 0.22)
    col[win] = mix(col[win], rgb("#7483a0"), v)
for c, r, k in [((-8.28, 1.95), 0.50, 0.62), ((-8.02, 2.32), 0.50, 0.22)]:
    d = np.hypot(X - c[0], Z - c[1]) - r - 0.02 * lattice(X * 1.6, Z * 1.6, 500)
    a = np.arctan2(Z - c[1], X - c[0])
    body = (np.exp(-(d / 0.028) ** 2) + 0.45 * np.exp(-((d + 0.07) / 0.06) ** 2)) * (0.62 + 0.38 * np.sin(a * 1.0 + 0.8))
    col = mix(col, rgb("#6d4c35"), np.clip(body, 0, 1) * k)
pins = [(-8.9, -8.75), (8.85, -8.7), (-8.45, -0.35), (-7.72, -4.15), (8.2, -2.25), (8.52, 0.75), (7.9, 3.4), (-7.95, 3.35), (2.62, -4.7), (-2.58, 3.45), (2.7, 0.15), (-2.7, -3.9), (6.3, -5.4), (-5.4, -5.7)]
for p in pins:
    win = window(p[0] - 0.12, p[0] + 0.12, p[1] - 0.12, p[1] + 0.12)
    d = np.hypot(X[win] - p[0], Z[win] - p[1])
    lip = np.exp(-((d - 0.034) / 0.012) ** 2) * step(-0.03, 0.04, (X[win] - p[0]) + (Z[win] - p[1]))
    col[win] = mix(mix(col[win], rgb("#02040a"), 1 - step(0.018, 0.030, d)), rgb("#8291ad"), lip * 0.6)
save("table_chart", col)

# ------------------------------------------------------------------ vellum grain, tiling
M = 512
u, v = np.meshgrid((np.arange(M) + 0.5) / M, (np.arange(M) + 0.5) / M)
h = np.zeros((M, M), np.float32)
for f, a, s in [(8, 0.5, 1), (16, 0.6, 2), (32, 0.7, 3), (64, 0.8, 4), (128, 0.5, 5)]:
    h += lattice(u * f, v * f, 600 + s, f) * a
# Pebbled hide: distance to the nearest of many wrapped points.
q = rng.random((1100, 2))
best = np.full((M, M), 9.0)
for p in q:
    du, dv = np.abs(u - p[0]), np.abs(v - p[1])
    best = np.minimum(best, np.hypot(np.minimum(du, 1 - du), np.minimum(dv, 1 - dv)))
h = h * 0.5 + np.clip(1 - (best * 30) ** 2, -0.4, 1) * 0.9
for _ in range(420):   # long fibres
    p, a, L = rng.random(2), rng.normal(0.3, 0.5), rng.uniform(0.03, 0.12)
    n = int(L * M * 2)
    s = np.linspace(0, 1, n)
    x = ((p[0] + np.cos(a) * L * s) * M).astype(int) % M
    y = ((p[1] + np.sin(a) * L * s + 0.01 * np.sin(s * 5)) * M).astype(int) % M
    h[y, x] += 0.35 * rng.choice([-1, 1])
h = (h + np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 5
sx = (np.roll(h, -1, 1) - np.roll(h, 1, 1))
sy = (np.roll(h, -1, 0) - np.roll(h, 1, 0))
h = (h - h.mean()) / h.std()
save("table_grain", np.stack([0.5 + h * 0.16, 0.5 + sx * 0.55, 0.5 + sy * 0.55], -1))

# ------------------------------------------------------------------ drifting air, tiling
M = 256
u, v = np.meshgrid((np.arange(M) + 0.5) / M, (np.arange(M) + 0.5) / M)
soft = lambda f, s: sum(lattice(u * f * 2 ** o, v * f * 2 ** o, s + o, f * 2 ** o) * 0.55 ** o for o in range(4))
norm = lambda a: 0.5 + (a - a.mean()) / a.std() * 0.2
save("table_drift", np.stack([norm(soft(2, 700)), norm(soft(4, 720)), norm(soft(8, 740))], -1))

if "--preview" in sys.argv:
    cov = lambda D: np.clip(0.5 + D / 0.0095, 0, 1)
    out = mix(mix(mix(col, rgb("#8a6a3a"), cov(fill) * 0.30), rgb("#8ea6cc"), cov(ink) * 0.26), rgb("#d9a860"), cov(gilt) * 0.5)
    save("../../_shots/chart_preview", out)
print("chart done")
