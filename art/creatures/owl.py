"""Mist Owl: a round lavender owl whose long pale feathers trail like fog."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _rot

NIGHT, DUSK, LAV, LILAC = "#2b2166", "#5443b0", "#8370dc", "#c0b0f6"
MIST, CREAM, GOLD, INK = "#e4f1ff", "#f6eef8", "#f2a63f", "#120f26"

E = np.array([0.168, -0.318, 0.945])       # left eye
S = np.array([0.350, 0.050, 0.790])        # left shoulder

bones = {
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "body": ((0, 0.04, 0.08), (0, 0.04, 0.55), "root"),
    "head": ((0, 0.00, 0.68), (0, 0.00, 1.05), "body"),
    "eye_l": ((E[0], E[1], E[2] - 0.05), (E[0], E[1], E[2] + 0.08), "head"),
    "lid_l": (tuple(E), (E[0], E[1] - 0.14, E[2]), "head"),
    "tuft1_l": ((0.11, -0.27, 1.08), (0.24, -0.15, 1.24), "head"),
    "tuft2_l": ((0.24, -0.15, 1.24), (0.44, -0.01, 1.42), "tuft1_l"),
    "foot_l": ((0.17, -0.12, 0.10), (0.17, -0.34, 0.03), "root"),
    "wing1_l": (tuple(S), (0.56, 0.06, 0.79), "body"),
    "wing2_l": ((0.56, 0.06, 0.79), (0.76, 0.08, 0.79), "wing1_l"),
    "tail1": ((0, 0.30, 0.30), (0, 0.50, 0.17), "body"),
    "tail2": ((0, 0.50, 0.17), (0, 0.76, 0.13), "tail1"),
    "tail1_l": ((0.10, 0.28, 0.30), (0.22, 0.46, 0.18), "body"),
    "tail2_l": ((0.22, 0.46, 0.18), (0.36, 0.66, 0.15), "tail1_l"),
}
# Mist feathers: root, bend and tip for each, spread wing pose. (parent, points, width)
FEATHERS = [  # each: parent, (root, bend, tip) with the wing spread, half width
    ("wing2_l", ((0.70, -0.01, 0.79), (0.93, -0.05, 0.80), (1.17, 0.02, 0.86)), 0.066),
    ("wing2_l", ((0.70, 0.07, 0.785), (0.94, 0.11, 0.79), (1.15, 0.24, 0.85)), 0.072),
    ("wing2_l", ((0.66, 0.14, 0.78), (0.84, 0.28, 0.78), (1.01, 0.47, 0.83)), 0.072),
    ("wing1_l", ((0.55, 0.18, 0.775), (0.67, 0.38, 0.77), (0.77, 0.60, 0.81)), 0.066),
    ("wing1_l", ((0.44, 0.19, 0.775), (0.49, 0.38, 0.77), (0.52, 0.57, 0.80)), 0.060),
]
for i, (parent, (a, b, c), w) in enumerate(FEATHERS):
    bones["mist%d_l" % i] = (a, b, parent)
    bones["wisp%d_l" % i] = (b, c, "mist%d_l" % i)
for n in list(bones):
    if n.endswith("_l"):
        h, t, p = bones[n]
        f = lambda v: (-v[0], v[1], v[2])
        bones[n[:-2] + "_r"] = (f(h), f(t), p[:-2] + "_r" if p.endswith("_l") else p)

UP = (0, 0, 1)


def scallop(u, v):
    """Overlapping rows of round feathers. Returns 0 at a feather's lip rising to 1 at its root,
    and a random number per feather. v runs down the body."""
    lip, rnd = np.zeros(len(u)), np.zeros(len(u))
    done = np.zeros(len(u), bool)
    for back in (1, 0):
        k = np.floor(v) - back
        off = np.where(k % 2 == 0, 0.0, 0.5)
        i = np.round(u - off)
        d = np.hypot((u - off - i) * 1.05, np.maximum(v - k - 0.55, 0))
        e = 0.60 - d
        hit = (~done) & ((e > 0) | (back == 0))
        lip = np.where(hit, np.clip(e / 0.60, 0, 1), lip)
        rnd = np.where(hit, noise(np.stack([i, k, i * 0 + 3], 1) + 0.5, 1.0, 11), rnd)
        done |= hit
    return lip, rnd


def plumage(p, c, dark, pale, size=0.105, z0=1.0, amount=1.0):
    """Soft overlapping feathers with uneven tints and a few dark flecks."""
    a = np.arctan2(p[:, 0], -p[:, 1])
    lip, r = scallop(a * 0.42 / size + (fbm(p, 6, 3) - 0.5) * 0.9, (z0 - p[:, 2]) / (size * 0.95) + (fbm(p, 5, 5) - 0.5) * 0.9)
    amount = np.broadcast_to(np.asarray(amount, float), len(p)) * (0.55 + 0.7 * fbm(p, 4, 15))
    c = mix(c, pale, (r - 0.45).clip(0, 1) * 0.55 * amount)
    c = mix(c, dark, step(0.40, 0.95, lip) * 0.50 * amount)
    c = mix(c, pale, step(0.26, 0.05, lip) * 0.45 * amount)
    fleck = step(0.60, 0.80, lip) * step(0.96, 0.86, lip) * (r > 0.62)
    return mix(c, dark, fleck * 0.55 * amount)


# ---------------------------------------------------------------- body
body = [
    ellipsoid((0, 0.05, 0.47), (0.425, 0.385, 0.410), LAV, "body"),
    ellipsoid((0, -0.08, 0.41), (0.345, 0.315, 0.330), LAV, "body", k=0.08),
    ellipsoid((0, 0.24, 0.30), (0.210, 0.190, 0.150), LAV, "body", rot=(-30, 0, 0), k=0.08),
] + mirror([ellipsoid((0.175, -0.13, 0.165), (0.125, 0.135, 0.120), CREAM, "body", k=0.05)])


def body_paint(p, n, base):
    c = mix(base, rgb(DUSK), step(0.75, 0.10, p[:, 2]) * step(-0.1, 0.25, p[:, 1]) * 0.45)
    c = plumage(p, c, rgb(DUSK), rgb(LILAC))
    # The plumage thins to fog toward the tail.
    c = mix(c, rgb(MIST), step(0.34, 0.10, p[:, 2] + (fbm(p, 9, 13) - 0.5) * 0.22) * step(0.0, 0.2, p[:, 1]) * 0.75)
    # Pale bib with a feathered, hand-cut edge.
    edge = (fbm(p, 10, 2) - 0.5) * 0.16 + 0.025 * np.sin(p[:, 2] * 46)
    bib = step(0.02, 0.09, 0.335 - np.abs(p[:, 0]) * (0.95 + 0.35 * np.abs(p[:, 2] - 0.42)) + edge) * step(0.03, -0.10, p[:, 1])
    chest = mix(np.broadcast_to(rgb(CREAM), p.shape), rgb(LILAC), step(0.34, 0.12, p[:, 2]) * 0.5)
    # Soft bars, drawn as rows of shallow smiles.
    row = (0.72 - p[:, 2]) / 0.098
    k = np.floor(row)
    u = p[:, 0] / 0.135 + np.where(k % 2 == 0, 0.0, 0.5)
    q = u - np.round(u)
    f = row - k
    bar = step(0.17, 0.07, np.abs(f - 0.62 + 1.5 * q * q + (fbm(p, 16, 9) - 0.5) * 0.22)) * step(0.46, 0.33, np.abs(q))
    chest = mix(chest, rgb(LAV), bar * 0.80 * step(0.74, 0.66, p[:, 2]))
    return mix(c, chest, bib)


# ---------------------------------------------------------------- head
FACE = (0, -0.82, 0.57)


def plume(pts, w, bones_):
    """A broad soft brow feather: narrow root, full middle, drawn-out tip."""
    P = bezier(pts, 6)
    W = np.interp(np.linspace(0, 1, 7), (0, 0.4, 0.75, 1.0), (0.60, 1.0, 0.74, 0.30)) * w
    return [cone(P[i], P[i + 1], W[i], W[i + 1], DUSK, bones_[0] if i < 3 else bones_[1], k=0.02, flat=(FACE, 0.42)) for i in range(6)]


BROW = [(0.085, -0.300, 1.045), (0.215, -0.235, 1.230), (0.255, -0.080, 1.300), (0.440, -0.010, 1.425)]
RUFF = np.array([0, 0.015, 0.725])


def _ruff(p):
    """A collar of soft lobes, tucked in at the throat and full at the nape."""
    q = p - RUFF
    a = np.arctan2(q[:, 1], q[:, 0])
    back = step(-0.5, 0.7, np.sin(a))
    lobe = 1 + 0.045 * np.cos(a * 11) + 0.05 * back
    rr = np.array([0.415, 0.365, 0.085])
    s = q / (rr * np.stack([lobe, lobe, np.ones(len(p))], 1))
    k0, k1 = np.linalg.norm(s, axis=1), np.linalg.norm(s / rr, axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


head = [
    ellipsoid((0, 0.01, 0.905), (0.420, 0.355, 0.310), LAV, "head"),
    ellipsoid((0, -0.02, 0.800), (0.370, 0.315, 0.200), LAV, "head", k=0.07),
    Shape(_ruff, rgb(MIST), "head", k=0.030),
] + mirror([
    # Two shallow bowls meet in a heart-shaped face.
    ellipsoid((0.165, -0.245, 0.930), (0.225, 0.100, 0.235), CREAM, "head", rot=(-17, 0, 20), k=0.035),
    ellipsoid((0.095, -0.255, 0.800), (0.150, 0.090, 0.110), CREAM, "head", rot=(-8, 0, 12), k=0.05),
] + plume(BROW, 0.084, ("tuft1_l", "tuft2_l"))
  + plume([(0.150, -0.265, 1.060), (0.270, -0.190, 1.170), (0.330, -0.090, 1.200), (0.455, -0.030, 1.262)], 0.062, ("tuft1_l", "tuft1_l")))


def head_paint(p, n, base):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    crown = step(1.02, 1.16, p[:, 2])
    c = mix(np.broadcast_to(rgb(LAV), p.shape), rgb(DUSK), step(0.98, 1.20, p[:, 2] + (fbm(p, 6, 17) - 0.5) * 0.2) * 0.55)
    # Pale fog gathers at the nape.
    c = mix(c, rgb(LILAC), step(0.90, 0.68, p[:, 2] + (fbm(p, 8, 19) - 0.5) * 0.18) * 0.75)
    c = plumage(p, c, rgb(DUSK), rgb(LILAC), 0.092, 1.25, 1 - crown)
    # On the crown the feathers are fine: silver flecks combed back from the brow.
    comb = noise(p * np.array([34, 9, 9]), 1.0, 23)
    c = mix(c, rgb(LILAC), step(0.70, 0.86, comb) * crown * 0.65)
    a = np.arctan2(p[:, 1] - RUFF[1], p[:, 0])
    fog = step(0.815, 0.740, p[:, 2] + 0.022 * np.cos(a * 11) + (fbm(p, 14, 29) - 0.5) * 0.06)
    c = mix(c, mix(np.broadcast_to(rgb(MIST), p.shape), rgb(LILAC), step(-0.2, -0.9, np.cos(a * 11)) * 0.55), fog * 0.92)
    # Face disc: distance in the plane of the bowl around each eye.
    d = (q - E) @ _rot((-17, 0, 20))
    r = np.hypot(d[:, 0] / 0.205, (d[:, 2] + 0.012) / 0.215)
    low = np.hypot((q[:, 0] - 0.085) / 0.150, (q[:, 2] - 0.800) / 0.105)
    r = np.minimum(r, low * 0.98) + (fbm(p, 12, 4) - 0.5) * 0.12
    front = step(-0.12, -0.20, p[:, 1])
    ang = np.arctan2(d[:, 2], d[:, 0])
    disc = mix(np.broadcast_to(rgb(CREAM), p.shape), rgb(LILAC), step(0.45, 0.95, r) * 0.75)
    disc = mix(disc, rgb(LAV), step(0.55, 0.95, np.sin(ang * 17 + fbm(p, 8, 7) * 5)) * step(0.60, 0.95, r) * 0.45)
    # Smoky shadow round the eyes makes them read as larger.
    disc = mix(disc, rgb(LAV), step(0.78, 0.56, r) * step(0.40, 0.55, np.hypot(d[:, 0], d[:, 2]) / 0.235) * 0.0)
    c = mix(c, disc, step(1.02, 0.96, r) * front)
    c = mix(c, rgb(NIGHT), step(0.075, 0.03, np.abs(r - 1.045)) * front * 0.70)
    # Brows: dark roots, barbs along the vane, silver toward the tips.
    P = np.array(bezier(BROW, 24))
    dd = np.linalg.norm(q[:, None] - P[None], axis=2)
    j = dd.argmin(1)
    # Slide along the nearest segment so the gradient does not step.
    d1 = P[np.minimum(j + 1, 24)] - P[np.maximum(j - 1, 0)]
    t = np.clip((j + 2 * ((q - P[j]) * d1).sum(1) / (d1 * d1).sum(1)) / 24.0, 0, 1)
    near = (dd.min(1) < 0.115) & (q[:, 2] > 1.045 + 0.10 * (1 - t)) & (n[:, 1] < 0.75) | (q[:, 2] > 1.235)
    P2 = np.array(bezier([(0.150, -0.265, 1.060), (0.270, -0.190, 1.170), (0.330, -0.090, 1.200), (0.455, -0.030, 1.262)], 12))
    near2 = (np.linalg.norm(q[:, None] - P2[None], axis=2).min(1) < 0.050) & (q[:, 0] > 0.30)
    t = np.where(near2 & ~near, np.clip((q[:, 0] - 0.30) / 0.16, 0, 1) * 0.6 + 0.4, t)
    brow = mix(np.broadcast_to(rgb(DUSK), p.shape), rgb(NIGHT), step(0.45, 0.0, t) * 0.75)
    brow = mix(brow, rgb(LILAC), step(0.40, 0.95, t + (fbm(p, 16, 8) - 0.5) * 0.3) * 0.85)
    shaft = np.minimum(dd.min(1), 9) + (fbm(p, 20, 3) - 0.5) * 0.02
    brow = mix(brow, rgb(NIGHT), step(0.020, 0.008, shaft) * step(0.9, 0.5, t) * 0.45)
    brow = mix(brow, rgb("#c4ccff"), step(0.60, 0.95, t + (fbm(p, 18, 41) - 0.5) * 0.25) * 0.85)
    return np.where((near | near2)[:, None], brow, c)


def head_glow(p):
    return np.where((p[:, 2] > 1.330) & (np.abs(p[:, 0]) > 0.24), 1.0, 0.0)


beak = [
    cone((0, -0.375, 0.880), (0, -0.425, 0.815), 0.044, 0.030, GOLD, "head", k=0.02),
    cone((0, -0.425, 0.815), (0, -0.408, 0.765), 0.030, 0.010, GOLD, "head", k=0.02),
]
feet = mirror([s for dx, ang in ((-0.062, -16), (0.0, 0), (0.062, 16))
               for u in [np.array([math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0])]
               for s in (cone(np.array([0.175 + dx * 0.6, -0.175, 0.046]), np.array([0.175 + dx, -0.255, 0.040]) + u * 0.055, 0.044, 0.040, GOLD, "foot_l", k=0.018),
                         cone(np.array([0.175 + dx, -0.255, 0.030]) + u * 0.075, np.array([0.175 + dx, -0.255, 0.014]) + u * 0.125, 0.022, 0.008, NIGHT, "foot_l", k=0.006))]
              + [ellipsoid((0.175, -0.150, 0.060), (0.075, 0.085, 0.058), GOLD, "foot_l", k=0.03)])

# ---------------------------------------------------------------- eyes
eyes = mirror([ellipsoid(E, (0.124, 0.096, 0.132), INK, "eye_l", rot=(-17, 0, 20))])


def eye_paint(p, n, base):
    side = np.sign(p[:, 0])
    q = np.stack([np.abs(p[:, 0]) - E[0], p[:, 1] - E[1], p[:, 2] - E[2]], 1)
    c = mix(base, rgb("#6b54e0"), step(0.005, -0.10, q[:, 2]) * 0.95)
    c = mix(c, rgb("#b9a6ff"), step(-0.070, -0.110, q[:, 2]) * 0.6)
    front = q[:, 1] < -0.02
    big = np.hypot(p[:, 0] - side * E[0] + 0.030, q[:, 2] - 0.040)
    small = np.hypot(p[:, 0] - side * E[0] - 0.042, q[:, 2] + 0.040)
    c = mix(c, rgb("#ffffff"), step(0.040, 0.031, big) * front)
    return mix(c, rgb("#e8e0ff"), step(0.020, 0.012, small) * front * 0.85)


LID = (-80, -7, 0)
lids = mirror([
    ellipsoid(E, (0.135, 0.109, 0.144), LAV, "lid_l", rot=(-17, 0, 20)),
    box(E + _rot(LID) @ np.array([0, 0, -0.18]), (0.25, 0.25, 0.18), LAV, "lid_l", rot=LID, r=0.01, k=0.012, cut=True),
])


def lid_paint(p, n, base):
    q = p - np.stack([np.sign(p[:, 0]) * E[0], np.full(len(p), E[1]), np.full(len(p), E[2])], 1)
    e = q @ (_rot(LID) @ np.array([0, 0, 1.0]))
    c = mix(base, rgb(LILAC), step(0.03, 0.10, e) * 0.65)
    return mix(c, rgb(NIGHT), step(0.036, 0.022, e + (fbm(p, 20, 3) - 0.5) * 0.008) * 0.9)


# ---------------------------------------------------------------- wings, modelled spread
wing = mirror([
    cone((0.33, 0.07, 0.785), (0.56, 0.08, 0.79), 0.165, 0.170, LAV, "wing1_l", k=0.05, flat=(UP, 0.26)),
    cone((0.56, 0.08, 0.79), (0.72, 0.07, 0.79), 0.170, 0.105, LAV, "wing2_l", k=0.05, flat=(UP, 0.24)),
    # Rolled leading edge.
    cone((0.33, -0.045, 0.795), (0.56, -0.055, 0.80), 0.050, 0.046, DUSK, "wing1_l", k=0.035),
    cone((0.56, -0.055, 0.80), (0.76, -0.005, 0.80), 0.046, 0.026, DUSK, "wing2_l", k=0.03),
    # Covert feathers give the trailing edge its scallops.
    ellipsoid((0.40, 0.225, 0.783), (0.070, 0.110, 0.027), DUSK, "wing1_l", rot=(0, 0, 4), k=0.015),
    ellipsoid((0.515, 0.235, 0.783), (0.068, 0.115, 0.027), DUSK, "wing1_l", rot=(0, 0, -8), k=0.015),
    ellipsoid((0.625, 0.215, 0.783), (0.064, 0.115, 0.027), DUSK, "wing2_l", rot=(0, 0, -26), k=0.015),
    ellipsoid((0.715, 0.150, 0.785), (0.058, 0.110, 0.026), DUSK, "wing2_l", rot=(0, 0, -52), k=0.015),
])


def wing_paint(p, n, base):
    x = np.abs(p[:, 0])
    top = step(-0.25, 0.15, n[:, 2])
    c = mix(np.broadcast_to(rgb(LAV), p.shape), rgb(DUSK), step(0.10, 0.30, p[:, 1]) * 0.75)
    lip, r = scallop(x / 0.088 + (fbm(p, 8, 2) - 0.5) * 0.3, (p[:, 1] + 0.14) / 0.082 + (fbm(p, 7, 5) - 0.5) * 0.3)
    c = mix(c, rgb(NIGHT), step(0.5, 0.95, lip) * 0.35)
    c = mix(c, rgb(LILAC), step(0.28, 0.08, lip) * 0.65)
    c = mix(c, rgb(DUSK), step(-0.02, -0.07, p[:, 1]) * 0.65)
    # Two pale wing bars.
    for y in (0.085, 0.265):
        c = mix(c, rgb(MIST), step(0.030, 0.012, np.abs(p[:, 1] - y - 0.02 * np.sin(x * 34) - (fbm(p, 15, 3) - 0.5) * 0.03)) * 0.55)
    under = mix(np.broadcast_to(rgb(CREAM), p.shape), rgb(LILAC), step(0.55, 0.95, np.sin(p[:, 1] * 62 + fbm(p, 9, 4) * 3)) * 0.8)
    return mix(under, c, top)


# ---------------------------------------------------------------- mist feathers
def quill(a, b, c, w, b1, b2):
    """A long soft feather through three points, fullest past the middle."""
    P = bezier((a, np.array(b) * 2 - (np.array(a) + np.array(c)) / 2, c), 6)
    W = np.interp(np.linspace(0, 1, 7), (0, 0.30, 0.60, 0.85, 1.0), (0.45, 0.85, 1.0, 0.74, 0.36)) * w
    return [cone(P[i], P[i + 1], W[i], W[i + 1], MIST, b1 if i < 3 else b2, k=0.012, flat=(UP, 0.30 + 0.12 * i / 5)) for i in range(6)]


mist = []
for i, (parent, (a, b, c), w) in enumerate(FEATHERS):
    mist += quill(a, b, c, w, "mist%d_l" % i, "wisp%d_l" % i)
mist += quill((0.10, 0.26, 0.29), (0.24, 0.48, 0.13), (0.41, 0.72, 0.25), 0.076, "tail1_l", "tail2_l")
mist = mirror(mist) + quill((0, 0.28, 0.29), (0, 0.55, 0.11), (0, 0.87, 0.26), 0.084, "tail1", "tail2")
AXES = [(np.array(f[1][0]), np.array(f[1][2])) for f in FEATHERS] + [(np.array([0.10, 0.26, 0.29]), np.array([0.42, 0.74, 0.25])), (np.array([0, 0.28, 0.29]), np.array([0, 0.90, 0.26]))]


def along(p):
    """Which feather a point belongs to, how far down it, and the offset from its shaft."""
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    best, ti, si, idx = np.full(len(p), 9.0), np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p), int)
    for k, (a, b) in enumerate(AXES):
        ab = b - a
        t = np.clip((q - a) @ ab / (ab @ ab), 0, 1.05)
        off = q - a - t[:, None] * ab
        d = np.linalg.norm(off * np.array([1, 1, 0.6]), axis=1)
        m = d < best
        side = (np.cross(ab / np.linalg.norm(ab), np.array([0, 0, 1.0])) * off).sum(1)
        best, ti, si, idx = np.where(m, d, best), np.where(m, t, ti), np.where(m, side, si), np.where(m, k, idx)
    return idx, ti, si


def mist_paint(p, n, base):
    k, t, s = along(p)
    c = mix(np.broadcast_to(rgb(LAV), p.shape), rgb(LILAC), step(0.0, 0.35, t))
    c = mix(c, rgb(MIST), step(0.25, 0.80, t + (fbm(p, 14, 3) - 0.5) * 0.3) * 0.95)
    # Barbs slant away from the shaft and fade, so the vane looks thin enough to see through.
    barb = np.sin((t * 34 - np.abs(s) * 60) + fbm(p, 10, 6) * 2)
    c = mix(c, rgb("#a9c6f4"), step(0.2, 0.9, barb) * 0.42 * step(0.15, 0.4, t))
    c = mix(c, rgb("#ffffff"), step(0.010, 0.004, np.abs(s)) * 0.75)
    return mix(c, rgb("#7f86e6"), step(-0.05, 0.02, tip(p, t, s)) * 0.80)


def tip(p, t, s):
    """Positive past the tip line, which follows the barbs in a soft chevron."""
    return t + np.abs(s) * 1.5 + (fbm(p, 24, 5) - 0.5) * 0.10 - 0.80


def mist_glow(p):
    """Tier 1: wing feather tips. Tier 2: the tail tips. Tier 3: the brow plumes (see head_glow)."""
    k, t, s = along(p)
    return np.where(tip(p, t, s) > 0, np.where(k < 5, 0.33, 0.66), 0.0)


parts = [
    Part("body", body, voxel=0.017, tris=1250, paint=body_paint, rough=0.70),
    Part("head", head, voxel=0.015, tris=2200, paint=head_paint, glow=head_glow, rough=0.68, soft=0.03),
    Part("beak", beak, voxel=0.009, tris=150, rough=0.30, ao=0.5),
    Part("eyes", eyes, voxel=0.011, tris=460, paint=eye_paint, rough=0.07, ao=0.3),
    Part("lids", lids, voxel=0.011, tris=380, paint=lid_paint, rough=0.65, ao=0.3),
    Part("feet", feet, voxel=0.010, tris=560, rough=0.50, ao=0.7),
    Part("wings", wing, voxel=0.014, tris=1150, paint=wing_paint, rough=0.68, ao=0.5),
    Part("mist", mist, voxel=0.0105, tris=1800, paint=mist_paint, glow=mist_glow, rough=0.35, soft=0.03, ao=0.25),
]


# ---------------------------------------------------------------- motion
def turn(*steps):
    """Chain world-axis turns, first one first, into the single Euler pose the kit wants."""
    m = Matrix.Identity(3)
    for axis, deg in steps:
        m = Matrix.Rotation(math.radians(deg), 3, axis.upper()) @ m
    return tuple(math.degrees(a) for a in m.to_euler("XYZ"))


def both(name, r, l=None, s=None):
    """The same pose on the left bone and mirrored on the right."""
    a, b = {"r": r}, {"r": (r[0], -r[1], -r[2])}
    if l is not None:
        a["l"], b["l"] = l, (-l[0], l[1], l[2])
    if s is not None:
        a["s"] = b["s"] = s
    return {name + "_l": a, name + "_r": b}


def wings(w1, w2, fan=(0, 0, 0, 0, 0), curl=0, lift=0, s=1):
    """fan spreads the four mist feathers apart (degrees, + toward the back when spread); curl bends their ends up."""
    d = {**both("wing1", w1, s=s), **both("wing2", w2)}
    for i in range(5):
        d.update(both("mist%d" % i, (0, -lift, fan[i])))
        d.update(both("wisp%d" % i, (curl * 0.6 if i > 1 else 0, -curl, fan[i] * 0.5)))
    return d


def tail(a, b, wide=0, z=0):
    return {"tail1": (a, 0, z), "tail2": (b, 0, z), **both("tail1", (a, 0, -wide)), **both("tail2", (b, 0, -wide * 0.7))}


def lids_(a, squash=1.0):
    """0 is open and curious, 85 is shut, negative tucks the lid away."""
    e = {"s": (1, 1, squash)}
    return {"lid_l": (a, 0, 0), "lid_r": (a, 0, 0), "eye_l": e, "eye_r": e}


def tufts(droop, back=0, skew=0):
    d = {**both("tuft1", (-back, droop, 0)), **both("tuft2", (-back * 0.7, droop * 0.8, 0))}
    for b in ("tuft1", "tuft2"):
        d[b + "_l"]["r"] = (-back, droop + skew, 0)
    return d


def drift(t, period, amp=6.0, base=8.0):
    """Feather ends float on a slow current, each a little behind the one before."""
    d = {}
    for i in range(5):
        for side, lag in (("l", 0.0), ("r", 0.9)):
            v = base + amp * math.sin(2 * math.pi * t / period - i * 0.75 - lag)
            d["wisp%d_%s" % (i, side)] = (v * 0.5 if i > 1 else 0, -v if side == "l" else v, 0)
    v = amp * math.sin(2 * math.pi * t / period - 2.0)
    d.update({"tail2": (v, 0, v * 0.8), "tail2_l": (v * 0.8, 0, v), "tail2_r": (-v * 0.5, 0, v)})
    return d


def smooth_spin(cr, name):
    """Keep neighbouring rotation keys on the same side of the quaternion sphere so
    wide turns do not unwind."""
    bag = cr.clips[name][0].layers[0].strips[0].channelbags[0]
    by = {}
    for fc in bag.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            by.setdefault(fc.data_path, [None] * 4)[fc.array_index] = fc
    for fcs in by.values():
        last = None
        for i in range(min(len(f.keyframe_points) for f in fcs)):
            q = [f.keyframe_points[i].co[1] for f in fcs]
            if last and sum(a * b for a, b in zip(q, last)) < 0:
                q = [-v for v in q]
                for f, v in zip(fcs, q):
                    f.keyframe_points[i].co[1] = v
            last = q
        for f in fcs:
            f.update()


def about(point, r, l=(0, 0, 0)):
    """Root pose that turns the whole creature about a ground point instead of the origin."""
    m, p = _rot(r), np.array(point, float)
    return {"r": r, "l": tuple(p - m @ p + np.array(l))}


def animate(cr):
    B = lambda z=0.0, r=(0, 0, 0), y=0.0, s=1: {"r": r, "l": (0, y, z), "s": s}
    folded = lambda out=0, back=24, s=0.86, fan=(10, 4, 0, -4, -8), curl=8, lift=5: wings(turn(("Y", 76 - out), ("X", back)), (0, 12 - out * 0.3, 0), fan, curl, lift, s)
    # A raised wing: the flat side faces forward, `up` lifts it and `sweep` swings it (+ back, - forward).
    spread = lambda up, sweep, face=-52, s=1.28, bend=-8, fan=(-14, -8, 0, 6, 10), curl=10, lift=4: wings(turn(("X", face), ("Y", -up), ("Z", sweep)), (0, bend, 0), fan, curl, lift, s)

    def shield(s=1.12):
        """Both wings folded across the chest."""
        d = spread(10, -128, -78, s, 2, (-4, -4, 0, 4, 8), 4, 9)
        for side, x in (("l", 1), ("r", -1)):
            d["wing1_" + side] = {**d["wing1_" + side], "l": (0.075 * x, -0.235, -0.10)}
        return d

    HOME = both("wing1", turn(("Y", 76), ("X", 24)), (0, 0, 0), 0.86)
    STAND = {"root": {"l": (0, 0, 0)}, "body": B(), "head": B(), **folded(), **HOME, **tail(0, 0), **tufts(0), **lids_(0),
             "foot_l": (0, 0, 0), "foot_r": (0, 0, 0), **drift(0, 3.4)}

    # Curious: it tips its head as if listening, blinks slowly, and puffs up with each breath.
    keys = [(0.0, STAND)] + [(3.4 * k / 6, drift(3.4 * k / 6, 3.4)) for k in range(1, 6)]
    keys += [
        (0.95, {"body": B(0.010, (-1, 1.0, 0), 0, (1.040, 1.040, 1.020)), "head": B(0.010, (-2, 0, -3)), **tufts(-3, -2), **both("wing1", turn(("Y", 73), ("X", 25)), (0.012, 0, 0), 0.87)}),
        (1.35, {"head": B(0.010, (-3, 13, 8)), **tufts(2, 3, 5)}),
        (1.95, {"body": B(0.0, (0, 1.6, 0), 0, (1.0, 1.0, 0.995)), "head": B(0.004, (-2, 15, 9)), **tufts(-2, 0, 2), **HOME}),
        (2.35, {"head": B(0.004, (0, -5, -4)), **tufts(3, 3, -4)}),
        (2.80, {"body": B(0.006, (-0.6, -1.2, 0), 0, (1.026, 1.026, 1.014)), "head": B(0.006, (0, -3, -2)), **tufts(0, 0), **both("wing1", turn(("Y", 74), ("X", 24)), (0.008, 0, 0), 0.865)}),
        # One long blink while the head is tipped, one quick one on the way back.
        (1.45, lids_(0)), (1.63, lids_(85, 0.6)), (1.76, lids_(85, 0.6)), (1.99, lids_(0)),
        (2.92, lids_(0)), (3.00, lids_(85, 0.6)), (3.10, lids_(0)),
        # Resettles its right foot.
        (2.42, {"foot_r": (0, 0, 0)}), (2.54, {"foot_r": {"r": (-14, 0, -3), "l": (0, 0, 0.022)}}), (2.66, {"foot_r": (0, 0, 0)}),
    ]
    cr.clip("idle", 3.4, sorted(keys, key=lambda k: k[0]), loop=True)

    # Rolled up tight, bursts open, lands on both feet and shakes itself down.
    cr.clip("summon", 0.6, [
        (0.0, {**STAND, **shield(0.8), "root": {"l": (0, 0, 0.34), "s": 0.5}, "body": B(0, (24, 0, -50), 0, (0.92, 0.92, 1.0)), "head": B(-0.08, (26, 0, -20)), **tufts(46, 18), **lids_(85, 0.6), **tail(-20, -20)}),
        (0.18, {**spread(34, 6, -50, 1.25), "root": {"l": (0, 0, 0.20), "s": 0.98}, "body": B(0, (-8, 0, 6), 0, (0.97, 0.97, 1.06)), "head": B(0.03, (-10, 0, 0)), **tufts(-14, -4), **lids_(-8), "foot_l": (24, 0, 0), "foot_r": (24, 0, 0), **tail(14, 14, 8)}),
        (0.32, {**spread(-6, 4, -34, 1.12, 4), "root": {"l": (0, 0, 0), "s": 1.02}, "body": B(-0.03, (6, 0, 0), 0, (1.08, 1.08, 0.88)), "head": B(-0.03, (6, 0, 0)), **tufts(16, 6), "foot_l": (0, 0, 0), "foot_r": (0, 0, 0), **tail(-10, -12)}),
        (0.45, {**folded(14), "root": {"s": 1}, "body": B(0.01, (-2, 0, 0), 0, (1.02, 1.02, 1.04)), "head": B(0.012, (-3, -6, 0)), **tufts(-6, -3), **tail(4, 5)}),
        (0.6, STAND),
    ])

    # Mist gust: a deep breath with the wings hauled back, then both sweep the air forward at 0.30.
    cr.clip("attack", 0.6, [
        (0.0, STAND),
        (0.12, {**spread(46, 40, -48, 1.26, -14, curl=-6), "body": B(0.03, (-15, 0, 0), 0.05, (1.07, 1.07, 1.03)), "head": B(0.0, (6, 0, 0)), **tufts(-10, -8), **lids_(-10), **tail(-10, -14, 6), "foot_l": (0, 0, 0)}),
        (0.21, {**spread(26, -14, -68, 1.36, -4, curl=-26, lift=-4), "body": B(0.02, (6, 0, 0), -0.05, (1.02, 1.02, 1.03)), "head": B(0.0, (-4, 0, 0)), **tufts(6, 14)}),
        (0.30, {**spread(30, -66, -84, 1.30, -4, (-10, -5, 0, 5, 8), -18, -2), "body": B(-0.02, (23, 0, 0), -0.10, (0.97, 0.99, 0.99)), "head": B(0.0, (-17, 0, 0)), **tufts(12, 26), **lids_(34, 0.95), **tail(26, 24, 10)}),
        (0.36, {**spread(22, -84, -86, 1.26, 0, (-6, -3, 0, 3, 5), 16, 4), "body": B(-0.02, (19, 0, 0), -0.085), "head": B(0.0, (-15, 0, 0)), **tufts(4, 10), **lids_(24)}),
        (0.47, {**spread(-30, -14, -30, 1.05, 14), "body": B(0.0, (-5, 0, 0), 0.01, (1.02, 1.02, 0.99)), "head": B(0.0, (3, 0, 0)), **tufts(-6, -8), **lids_(0), **tail(-6, -8)}),
        (0.6, STAND),
    ])

    cr.clip("hit", 0.45, [
        (0.0, STAND),
        (0.07, {**spread(14, 24, -30, 1.10, -10, curl=22), "body": B(-0.02, (-19, 7, 6), 0.05, (1.05, 1.05, 0.95)), "head": B(-0.02, (-15, 9, 12)), **tufts(34, -26), **lids_(85, 0.55), **tail(20, 24, 10)}),
        (0.21, {**folded(18, 14, 0.94), "body": B(-0.03, (9, -4, -3), -0.02, (1.05, 1.05, 0.93)), "head": B(-0.03, (10, -5, -5)), **tufts(22, 20), **lids_(96, 0.7), **tail(-12, -14)}),
        (0.33, {**folded(5), "body": B(0.008, (-3, 1, 0), 0, (1.01, 1.01, 1.02)), "head": B(0.01, (-3, 2, 0)), **tufts(-5, -5), **lids_(20)}),
        (0.45, STAND),
    ])

    # Crosses its wings over its chest like a cloak and peers over the top.
    cr.clip("guard", 0.5, [
        (0.0, STAND),
        (0.10, {**shield(1.18), "body": B(-0.045, (9, 0, 0), 0, (1.05, 1.05, 0.93)), "head": B(-0.055, (4, 0, 0)), **tufts(20, 10), **lids_(62, 0.9), **tail(8, 8, 10)}),
        (0.17, {**shield(1.12), "body": B(-0.035, (6, 0, 0), 0.015, (1.03, 1.03, 0.95)), "head": B(-0.045, (3, 0, 0)), **tufts(14, 4)}),
        (0.30, {**shield(1.13), "body": B(-0.038, (7, 0, 0), 0.01, (1.035, 1.035, 0.945)), "head": B(-0.048, (2, 0, 0)), **tufts(15, 6), **lids_(40)}),
        (0.40, {**spread(-24, 6, -20, 1.02, 10), "body": B(0.01, (-4, 0, 0), 0, (1.0, 1.0, 1.03)), "head": B(0.012, (-4, 0, 0)), **tufts(-8, -4), **lids_(-6)}),
        (0.5, STAND),
    ])

    # Power gained: rises on its toes and unfurls every feather.
    TALL = {"body": B(0.055, (-6, 0, 0), 0, (0.98, 0.98, 1.07)), "head": B(0.03, (-9, 0, 0))}
    cr.clip("rise", 0.9, [
        (0.0, STAND),
        (0.15, {**folded(-4, 30, 0.82), "body": B(-0.05, (9, 0, 0), 0, (1.07, 1.07, 0.88)), "head": B(-0.05, (16, 0, 0)), **tufts(26, 14), **lids_(80, 0.8), **tail(12, 12, -6)}),
        (0.40, {**spread(34, 8, -58, 1.42, -12, (-22, -12, 0, 10, 16), 14, 6), **TALL, **tufts(-20, -4), **lids_(-14), **tail(-8, -6, 22)}),
        (0.52, {**spread(26, 4, -56, 1.38, -6, (-20, -11, 0, 9, 15), 2, 2), **tufts(-14, -2)}),
        (0.66, {**spread(31, 7, -57, 1.40, -10, (-21, -11, 0, 9, 15), 14, 6), **TALL, **tufts(-17, -3), **lids_(-10), **tail(-4, 2, 20)}),
        (0.80, {**folded(20, 18, 1.0), "body": B(0.0, (1, 0, 0), 0, (1.03, 1.03, 0.98)), "head": B(0.0, (2, 0, 0)), **tufts(6, 4), **tail(2, 2, 6)}),
        (0.9, STAND),
    ])

    # Power lost: deflates, the brows fall and the feathers trail on the ground.
    cr.clip("wilt", 0.9, [
        (0.0, STAND),
        (0.28, {**folded(16, 4, 0.92, (4, 2, 0, -2, -4), -14, -8), "body": B(-0.055, (5, 0, 0), 0, (1.07, 1.07, 0.87)), "head": B(-0.075, (13, 5, 7)), **tufts(58, 6), **lids_(52, 0.95), **tail(10, 6, 8)}),
        (0.44, {"head": B(-0.078, (14, -5, -8)), **tufts(62, 8), **lids_(98, 0.7)}),
        (0.60, {**folded(14, 6, 0.91, (4, 2, 0, -2, -4), -12, -7), "body": B(-0.048, (4, 0, 0), 0, (1.06, 1.06, 0.89)), "head": B(-0.068, (11, 3, 5)), **tufts(54, 5), **lids_(46, 0.95)}),
        (0.78, {"head": B(-0.01, (0, 0, 0)), **tufts(8, 0), **lids_(6)}),
        (0.9, STAND),
    ])

    # Shape: folds in, throws the weather upward at 0.42, then settles into a sleepy ball.
    LOW = {**STAND, **folded(5, 16, 0.92, curl=0, lift=2), **both("wing1", turn(("Y", 71), ("X", 16)), (0.03, 0, -0.02), 0.92),
           "body": B(-0.060, (3, 0, 0), 0, (1.10, 1.10, 0.88)), "head": B(-0.095, (9, 7, 4)), **tufts(30, 12), **lids_(100, 0.65), **tail(6, 4, 4), **drift(0, 3.8, 3, 0)}
    cr.clip("shape", 0.95, [
        (0.0, STAND),
        (0.22, {**shield(1.05), "body": B(-0.06, (13, 0, 0), 0, (1.07, 1.07, 0.88)), "head": B(-0.07, (18, 0, 0)), **tufts(36, 18), **lids_(85, 0.6), **tail(12, 12, -4)}),
        (0.42, {**spread(56, 0, -66, 1.40, -14, (-16, -8, 0, 8, 12), 16, 8), "body": B(0.06, (-11, 0, 0), 0, (0.97, 0.97, 1.08)), "head": B(0.03, (-16, 0, 0)), **tufts(-22, -8), **lids_(-14), **tail(-14, -10, 20)}),
        (0.58, {**spread(4, 4, -40, 1.18, 4, curl=26), "body": B(0.01, (-2, 0, 0)), "head": B(-0.01, (-3, 0, 0)), **tufts(4, 0), **lids_(24), **tail(0, 0, 10)}),
        (0.95, LOW),
    ])
    cr.clip("rest", 3.8, [
        (0.0, LOW), (0.95, drift(0.95, 3.8, 3, 0)),
        (1.9, {"body": B(-0.050, (2, 0, 0), 0, (1.125, 1.125, 0.905)), "head": B(-0.085, (8, 7, 4)), **tufts(26, 10), **lids_(85, 0.72), **drift(1.9, 3.8, 3, 0),
               **both("wing1", turn(("Y", 69), ("X", 16)), (0.04, 0, -0.015), 0.92)}),
        (2.85, drift(2.85, 3.8, 3, 0)),
    ], loop=True)

    cr.clip("ko", 0.5, [
        (0.0, STAND),
        (0.10, {**spread(40, 10, -30, 1.25), "root": about((0, 0.1, 0), (-18, 6, 8), (0, 0.06, 0.06)), "head": B(0, (-12, 10, 16)), **tufts(20, -20), **lids_(-14), "foot_l": (-30, 0, 0), "foot_r": (-22, 0, 0)}),
        (0.28, {**spread(64, -14, -30, 1.2, 4, curl=24), "root": about((0, 0.1, 0), (-58, 12, 18), (0, 0.20, 0.30)), "head": B(0, (8, 6, -8)), **tufts(40, 10), **lids_(85, 0.5), "foot_l": (-46, 0, 0), "foot_r": (-34, 0, 0)}),
        (0.5, {**spread(18, 0, -14, 1.15, 6, curl=-6), "root": about((0, 0.1, 0), (-88, 10, 24), (0, 0.26, 0.46)), **tail(52, 26, 8), "head": B(0, (18, -8, 10)), **tufts(50, 16), **lids_(85, 0.5), "foot_l": (-20, 0, 0), "foot_r": (-40, 0, 0)}),
    ])

    # Two delighted hops with the wings clapping overhead.
    up = lambda z: {"root": {"l": (0, 0, z)}}
    happy = lids_(85, 0.55)
    cr.clip("win", 1.1, [
        (0.0, STAND),
        (0.14, {**folded(10), **up(0), "body": B(-0.05, (8, 0, 0), 0, (1.07, 1.07, 0.87)), "head": B(-0.04, (8, 0, 0)), **tufts(18, 8), **lids_(30)}),
        (0.30, {**spread(58, -8, -64, 1.34, -16, curl=4), **up(0.22), "body": B(0, (-6, 0, 10), 0, (0.96, 0.96, 1.07)), "head": B(0.02, (-8, 12, 8)), **tufts(-16, -4), **happy, "foot_l": (30, 0, 0), "foot_r": (30, 0, 0), **tail(-10, -10, 16)}),
        (0.46, {**spread(-14, 6, -40, 1.18, 8, curl=24), **up(0), "body": B(-0.035, (5, 0, 0), 0, (1.07, 1.07, 0.89)), "head": B(-0.02, (4, 0, 0)), **tufts(12, 6), "foot_l": (0, 0, 0), "foot_r": (0, 0, 0), **tail(6, 8, 6)}),
        (0.62, {**spread(60, -8, -64, 1.34, -16, curl=4), **up(0.26), "body": B(0, (-6, 0, -12), 0, (0.96, 0.96, 1.07)), "head": B(0.02, (-8, -12, -8)), **tufts(-16, -4), **happy, "foot_l": (30, 0, 0), "foot_r": (30, 0, 0), **tail(-10, -10, 16)}),
        (0.80, {**spread(-20, 6, -30, 1.10, 8, curl=24), **up(0), "body": B(-0.04, (6, 0, 0), 0, (1.08, 1.08, 0.87)), "head": B(-0.03, (6, 0, 0)), **tufts(16, 6), **lids_(40), "foot_l": (0, 0, 0), "foot_r": (0, 0, 0), **tail(6, 8, 4)}),
        (0.94, {**folded(6), "body": B(0.008, (-2, 0, 0), 0, (1.0, 1.0, 1.03)), "head": B(0.012, (-2, 0, 0)), **tufts(-6, -2), **lids_(-6)}),
        (1.1, STAND),
    ])

    # The head goes a long way round while the body barely moves.
    cr.clip("look", 2.0, [
        (0.0, STAND),
        (0.22, {"head": B(0.014, (-2, 0, 48)), "body": B(0.006, (0, 0, 2)), **tufts(6, 6)}),
        (0.50, {"head": B(0.018, (-4, 4, 142)), "body": B(0.008, (0, 1.5, 8), 0, (1.02, 1.02, 1.01)), **tufts(-4, -4), **drift(0.5, 2.0)}),
        (0.62, {"head": B(0.016, (-3, 8, 152)), **tufts(2, 0)}),
        (0.72, lids_(0)), (0.82, lids_(85, 0.6)), (0.94, lids_(0)),
        (1.02, {"head": B(0.016, (-3, 10, 150)), "body": B(0.008, (0, 1, 7), 0, (1.02, 1.02, 1.01)), **tufts(0, 0), **drift(1.0, 2.0)}),
        (1.24, {"head": B(0.012, (0, 0, 60)), "body": B(0.004, (0, 0, 0)), **tufts(6, 6)}),
        (1.46, {"head": B(0.010, (-2, -8, -46)), "body": B(0.004, (0, -1.5, -5)), **tufts(-3, -3), **drift(1.5, 2.0)}),
        (1.64, {"head": B(0.010, (-2, -13, -44)), **lids_(-6), **tufts(0, 0)}),
        (2.0, STAND),
    ])
    smooth_spin(cr, "look")


def bleed(cr, reach=24):
    """Grow the paint outward past every UV island. Without this the empty gutters
    leak grey into the seams once the texture is mipmapped."""
    N = cr.size
    ims = [cr.img_mask, cr.img_albedo]
    A = []
    for im in ims:
        b = np.zeros(N * N * 4, np.float32)
        im.pixels.foreach_get(b)
        A.append(b.reshape(N, N, 4))
    # A half-covered edge texel would read as a lower glow tier: give it to one side.
    g = A[0][..., 2]
    tier = np.round(g * 3)
    pure = np.where(np.abs(g * 3 - tier) < 0.08, tier, 0)
    near = np.max([np.roll(pure, (i, j), (0, 1)) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)], 0)
    A[0][..., 2] = np.where(np.abs(g * 3 - tier) < 0.08, tier, np.where(g * 3 > near * 0.5, near, 0)) / 3
    done = A[0][..., 1] > 0.02  # painted texels always carry some roughness
    for _ in range(reach):
        w = np.zeros((N, N), np.float32)
        acc = [np.zeros((N, N, 3), np.float32) for _ in A]
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            k = np.roll(done, d, ax)
            w += k
            for s, a in zip(acc, A):
                s += np.roll(a[..., :3], d, ax) * k[..., None]
        new = ~done & (w > 0)
        for s, a in zip(acc, A):
            a[new, :3] = s[new] / w[new][:, None]
        done |= new
    for im, a in zip(ims, A):
        im.pixels.foreach_set(a.ravel())
        im.save()


SHEETS = {
    "idle": (0, 0.6, 0.95, 1.35, 1.7, 2.54), "summon": (0, 0.1, 0.18, 0.32, 0.45, 0.6), "attack": (0, 0.12, 0.21, 0.3, 0.36, 0.47),
    "hit": (0, 0.07, 0.14, 0.21, 0.33, 0.45), "guard": (0, 0.05, 0.1, 0.3, 0.4, 0.5), "rise": (0, 0.15, 0.28, 0.4, 0.66, 0.8),
    "wilt": (0, 0.14, 0.28, 0.44, 0.6, 0.78), "shape": (0, 0.22, 0.32, 0.42, 0.58, 0.95), "rest": (0, 0.95, 1.9, 2.85), "ko": (0, 0.1, 0.2, 0.28, 0.4, 0.5),
    "win": (0, 0.14, 0.3, 0.46, 0.62, 0.8), "look": (0, 0.22, 0.5, 0.82, 1.24, 1.64),
}
cr = Creature("owl", parts, bones)
cr.build()
bleed(cr)
animate(cr)
if "preview" in args():
    # `-- preview` renders every clip; `-- preview attack guard` only those.
    shots = os.path.join(ROOT, "_shots", "creatures")
    os.makedirs(shots, exist_ok=True)
    # A floor shows at once when anything sinks through it.
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type="NGON")
    floor = bpy.data.materials.new("floor")
    floor.use_nodes = True
    next(x for x in floor.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.32, 0.27, 0.20, 1)
    bpy.context.object.data.materials.append(floor)
    if "still" in args():
        preview(cr, os.path.join(shots, "owl_still.png"), "idle", (0,), yaws=(-25, 100, 170), px=560)
        preview(cr, os.path.join(shots, "owl_open.png"), "rise", (0.4,), yaws=(-25, 100, 170), px=560)
    for c, t in SHEETS.items():
        if c in args() or len(args()) == 1:
            preview(cr, os.path.join(shots, "owl_%s.png" % c), c, t, yaws=(-25, 100), px=300)
else:
    cr.export()
