"""Reef Shell: an old sea turtle carrying a small living reef on its back."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit import _rot

ABYSS, SHELL, JADE, FOAM = "#07353f", "#0f7873", "#2fb39a", "#b4f2d8"
SKIN, SKIN_D, CREAM, INK = "#93c97a", "#2f7f72", "#f3ecd2", "#10202a"
CORAL, BLUSH, BONE = "#f47d6a", "#ffd2bd", "#ece0c6"

# Shell dome.
C = np.array([0, 0.28, 0.38])
R = np.array([0.68, 0.60, 0.53])
# Scute centres as directions from the dome centre: a spine row, then the flanks.
_s = lambda a: (0, math.sin(math.radians(a)), math.cos(math.radians(a)))
_f = lambda a, e: (math.cos(math.radians(e)) * math.cos(math.radians(a)), math.cos(math.radians(e)) * math.sin(math.radians(a)), math.sin(math.radians(e)))
SPINE = [_s(a) for a in (-64, -22, 20, 62)]
FLANK = [_f(a, e) for a, e in ((-52, 32), (0, 36), (50, 32))]
SEAM = 0.43  # height where the dome meets the skirt
SCUTES = np.array(SPINE + FLANK + [(-x, y, z) for x, y, z in FLANK])


def scute(p):
    """Index of the scute under each point and the distance to its border."""
    q = (p - C) / R
    q = q / np.maximum(np.linalg.norm(q, axis=1), 1e-6)[:, None]
    d = ((q[:, None] - SCUTES[None]) ** 2).sum(-1)
    o = np.argsort(d, 1)
    a, b = o[:, 0], o[:, 1]
    rows = np.arange(len(p))
    gap = np.linalg.norm(SCUTES[a] - SCUTES[b], axis=1)
    e = (d[rows, b] - d[rows, a]) / (2 * np.maximum(gap, 1e-6))
    # The skirt closes the outer plates off at the bottom.
    return a, np.minimum(e, (p[:, 2] - SEAM) * 1.7)


bones = {
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "body": ((0, 0.28, 0.20), (0, 0.28, 0.60), "root"),
    "neck": ((0, -0.10, 0.38), (0, -0.44, 0.60), "body"),
    "head": ((0, -0.44, 0.62), (0, -0.74, 0.74), "neck"),
    "eye_l": ((0.182, -0.622, 0.800), (0.182, -0.622, 0.930), "head"),
    "lid_l": ((0.182, -0.622, 0.848), (0.182, -0.760, 0.848), "head"),
    "foot1_l": ((0.40, -0.04, 0.24), (0.64, -0.38, 0.06), "root"),
    "foot2_l": ((0.40, 0.50, 0.22), (0.54, 0.67, 0.06), "root"),
    "tail": ((0, 0.78, 0.26), (0, 0.94, 0.14), "body"),
    "coral1": ((0.12, 0.46, 0.84), (0.14, 0.48, 1.06), "body"),
    "coral2": ((-0.30, 0.42, 0.78), (-0.34, 0.45, 0.95), "body"),
    "anem": ((-0.12, 0.10, 0.84), (-0.13, 0.05, 1.00), "body"),
}

# Staghorn branches: (from, to, radius from, radius to, bone)
BRANCH = [
    ((0.12, 0.46, 0.80), (0.14, 0.48, 1.05), 0.092, 0.066, "coral1"),
    ((0.14, 0.48, 1.03), (0.04, 0.45, 1.19), 0.062, 0.050, "coral1"),
    ((0.04, 0.45, 1.19), (0.06, 0.42, 1.35), 0.050, 0.042, "coral1"),
    ((0.14, 0.48, 1.03), (0.27, 0.52, 1.15), 0.060, 0.050, "coral1"),
    ((0.27, 0.52, 1.15), (0.28, 0.54, 1.27), 0.050, 0.042, "coral1"),
    ((0.13, 0.46, 0.95), (0.28, 0.36, 1.03), 0.056, 0.042, "coral1"),
    ((0.04, 0.45, 1.18), (-0.08, 0.47, 1.25), 0.044, 0.036, "coral1"),
    ((-0.30, 0.42, 0.74), (-0.34, 0.45, 0.93), 0.074, 0.054, "coral2"),
    ((-0.34, 0.45, 0.92), (-0.28, 0.48, 1.08), 0.050, 0.040, "coral2"),
    ((-0.34, 0.45, 0.91), (-0.47, 0.44, 1.01), 0.050, 0.038, "coral2"),
]
TIPS = [((0.06, 0.42, 1.365), 0.056, "coral1"), ((0.28, 0.54, 1.285), 0.056, "coral1"), ((0.29, 0.352, 1.037), 0.054, "coral1"),
        ((-0.095, 0.472, 1.26), 0.048, "coral1"), ((-0.278, 0.482, 1.095), 0.054, "coral2"), ((-0.485, 0.44, 1.02), 0.052, "coral2")]
for i, (c, r, b) in enumerate(TIPS):
    bones["polyp%d" % i] = ((c[0], c[1], c[2] - 0.03), (c[0], c[1], c[2] + 0.05), b)
AN = np.array([-0.14, 0.05, 0.99])  # anemone mouth
ARMS = 7
for i in range(ARMS):
    a = 2 * math.pi * i / ARMS + 0.3
    u = np.array([math.cos(a), math.sin(a), 0])
    bones["arm%d" % i] = (tuple(AN + u * 0.060), tuple(AN + u * 0.12 + (0, 0, 0.15)), "anem")
for n in list(bones):
    if n.endswith("_l"):
        h, t, p = bones[n]
        f = lambda v: (-v[0], v[1], v[2])
        bones[n[:-2] + "_r"] = (f(h), f(t), p[:-2] + "_r" if p.endswith("_l") else p)

# ---------------------------------------------------------------- shell
_dome = ellipsoid(C, R, SHELL, "body")


def _scuted(p):
    _, e = scute(p)
    lift = step(0.0, 0.13, e) * step(SEAM, SEAM + 0.09, p[:, 2])
    # Only the dome is kept; its lower half would hang below the feet.
    return np.maximum(_dome.d(p) - 0.040 * lift, 0.26 - p[:, 2])


def _brim(p):
    """Flared skirt with a scalloped edge, one lobe per marginal plate."""
    q = p - np.array([0, 0.28, 0.335])
    a = np.arctan2(q[:, 1] / 0.64, q[:, 0] / 0.72)
    lobe = 1 + 0.030 * np.abs(np.cos(a * 7))
    rr = np.array([0.725, 0.625, 0.105])
    s = q / (rr * np.stack([lobe, lobe, np.ones(len(p))], 1))
    k0 = np.linalg.norm(s, axis=1)
    k1 = np.linalg.norm(s / rr, axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


shell = [
    Shape(_scuted, rgb(SHELL), "body"),
    Shape(_brim, rgb(JADE), "body", k=0.075),
    # The lip arches up over the neck.
    ellipsoid((0, -0.26, 0.47), (0.27, 0.10, 0.085), JADE, "body", k=0.08),
    ellipsoid((0, -0.40, 0.33), (0.21, 0.20, 0.135), SHELL, "body", k=0.05, cut=True),
]


def shell_paint(p, n, base):
    idx, e = scute(p)
    e = e + (fbm(p, 13, 4) - 0.5) * 0.030
    dome = step(SEAM - 0.02, SEAM + 0.03, p[:, 2] + (fbm(p, 8, 8) - 0.5) * 0.03)
    # Each plate runs from a dark edge to a warm lit heart, with its own tint.
    tint = np.array([0.0, 0.35, 0.1, 0.4, 0.3, 0.05, 0.25, 0.15, 0.35, 0.0])[idx]
    plate = mix(rgb(ABYSS), rgb(SHELL), step(-0.01, 0.09, e))
    plate = mix(plate, rgb(JADE), step(0.10, 0.30, e) * (0.62 + tint))
    grow = np.sin(e * 95 + fbm(p, 6, 3) * 3)
    plate = mix(plate, rgb(ABYSS), step(0.55, 0.95, grow) * step(0.03, 0.08, e) * 0.22)
    a = np.arctan2((p[:, 1] - 0.28) / 0.64, p[:, 0] / 0.72)
    seam = step(0.22, 0.08, np.abs(np.cos(a * 7)) + (fbm(p, 14, 6) - 0.5) * 0.2)
    rim = mix(rgb(JADE), rgb(FOAM), step(0.62, 0.80, np.hypot(p[:, 0] / 1.04, (p[:, 1] - 0.28) / 0.90)) * 0.65)
    rim = mix(rim, rgb(SHELL), seam * 0.85)
    c = mix(rim, plate, dome)
    # Dark join where the dome meets the skirt.
    c = mix(c, rgb(ABYSS), step(0.030, 0.008, np.abs(p[:, 2] - SEAM - (fbm(p, 8, 8) - 0.5) * 0.03)) * step(0.70, 0.60, np.hypot(p[:, 0] / 1.05, (p[:, 1] - 0.28) / 0.91)) * 0.55)
    # Moss creeping down from the reef.
    moss = step(0.52, 0.66, fbm(p, 6.5, 21) + step(0.55, 0.95, p[:, 2]) * 0.16) * step(0.0, 0.4, n[:, 2]) * dome
    c = mix(c, rgb("#8fb04e"), moss * 0.45)
    # Rings carved in the plates, pale while they are dark.
    c = mix(c, rgb("#5cc0a4"), ring(p) * 0.85)
    under = step(-0.25, -0.65, n[:, 2])
    c = mix(c, rgb("#c9b98f"), under * 0.8)
    hollow = step(0.24, 0.14, np.hypot(p[:, 0], (p[:, 2] - 0.33) * 1.5)) * step(-0.18, -0.26, p[:, 1]) * step(0.40, 0.34, p[:, 2])
    return mix(c, rgb("#0a2229"), hollow * 0.9)


def ring(p):
    _, e = scute(p)
    e = e + (fbm(p, 9, 12) - 0.5) * 0.014
    return step(0.105, 0.118, e) * step(0.162, 0.149, e)


def shell_glow(p):
    """Tier 1: the two crown plates. Tier 2: the flanks. Tier 3: front, back and all the rest."""
    idx, _ = scute(p)
    tier = np.array([1.0, 0.33, 0.33, 1.0, 0.66, 0.66, 0.66, 0.66, 0.66, 0.66])[idx]
    return np.where(ring(p) > 0.5, tier, 0)


# ---------------------------------------------------------------- skin
skin = [
    ellipsoid((0, 0.28, 0.27), (0.54, 0.50, 0.13), CREAM, "body"),
    cone((0, 0.10, 0.34), (0, -0.33, 0.46), 0.185, 0.160, SKIN, "neck", k=0.06),
    cone((0, -0.33, 0.46), (0, -0.46, 0.64), 0.155, 0.140, SKIN, "neck", k=0.05),
    ellipsoid((0, -0.53, 0.77), (0.245, 0.225, 0.195), SKIN, "head", k=0.07),
    ellipsoid((0, -0.715, 0.715), (0.165, 0.135, 0.115), SKIN, "head", k=0.07),
    # A small hooked beak.
    ellipsoid((0, -0.828, 0.735), (0.055, 0.040, 0.052), SKIN, "head", rot=(20, 0, 0), k=0.04),
    cone((0, 0.74, 0.25), (0, 0.92, 0.11), 0.075, 0.022, SKIN, "tail", k=0.04),
] + mirror([
    ellipsoid((0.175, -0.53, 0.86), (0.095, 0.110, 0.090), SKIN, "head", k=0.05),
    # Paddles: broad, flat and planted.
    cone((0.38, -0.02, 0.26), (0.56, -0.27, 0.12), 0.130, 0.110, SKIN, "foot1_l", k=0.05),
    ellipsoid((0.630, -0.375, 0.070), (0.145, 0.205, 0.070), SKIN, "foot1_l", rot=(0, 0, 32), k=0.05),
    cone((0.38, 0.50, 0.24), (0.47, 0.60, 0.11), 0.115, 0.095, SKIN, "foot2_l", k=0.05),
    ellipsoid((0.505, 0.625, 0.060), (0.130, 0.155, 0.060), SKIN, "foot2_l", rot=(0, 0, -32), k=0.05),
])


def skin_paint(p, n, base):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    c = mix(base, rgb(SKIN_D), step(0.30, 0.95, fbm(p, 5, 31)) * 0.35)
    # Hand-placed freckles: cells whose dot radius varies.
    f = 11.0
    cell = np.floor(p * f + 0.37)
    h = lambda k: noise(cell + 0.5, 1.0, k)
    cen = (cell + 0.13 + (np.stack([h(1), h(2), h(3)], 1) - 0.5) * 0.5) / f
    dot = np.linalg.norm(p - cen, axis=1) + (fbm(p, 30, 2) - 0.5) * 0.02
    on_top = step(-0.1, 0.35, n[:, 2]) * step(0.30, 0.36, np.maximum(p[:, 2], (p[:, 2] < 0.3) * 0.4))
    size = 0.012 + 0.022 * h(4)
    face = (p[:, 1] < -0.66) & (p[:, 2] < 0.82)
    c = mix(c, rgb(SKIN_D), step(size + 0.006, size - 0.004, dot) * on_top * ~face * 0.85)
    # Cream throat, muzzle and paddle rims.
    throat = step(0.05, -0.55, n[:, 2] + (fbm(p, 9, 2) - 0.5) * 0.4) * (p[:, 1] < 0.0)
    c = mix(c, rgb(CREAM), throat * 0.9)
    muzzle = step(0.19, 0.10, np.linalg.norm((p - np.array([0, -0.80, 0.665])) * np.array([0.85, 1, 1.2]), axis=1))
    c = mix(c, rgb(CREAM), muzzle * 0.75)
    low = step(0.075, 0.030, p[:, 2] + (fbm(p, 12, 7) - 0.5) * 0.03)
    c = mix(c, rgb(SKIN_D), low * 0.55)
    # A gentle, slightly crooked smile and two nostrils.
    m = np.abs(p[:, 2] - (0.668 + 1.5 * p[:, 0] ** 2 + 0.05 * p[:, 0]))
    c = mix(c, rgb(INK), step(0.0135, 0.0065, m) * step(0.158, 0.135, q[:, 0]) * (p[:, 1] < -0.66) * 0.88)
    nos = np.linalg.norm(q - np.array([0.026, -0.848, 0.768]), axis=1)
    c = mix(c, rgb(INK), step(0.013, 0.008, nos) * 0.8)
    blush = step(0.085, 0.030, np.linalg.norm(q - np.array([0.170, -0.725, 0.715]), axis=1))
    return mix(c, rgb(CORAL), blush * 0.45)




def claws(centre, half, turn, bone, toward, size):
    """Three blunt claws set into the front edge of a paddle."""
    out = []
    for a in (-34, 0, 34):
        a = math.radians(a)
        d = _rot((0, 0, turn)) @ np.array([math.sin(a) * half[0], toward * math.cos(a) * half[1], 0]) * 0.92
        ang = math.degrees(math.atan2(d[0], -d[1]))
        out.append(ellipsoid((centre[0] + d[0], centre[1] + d[1], size * 1.25), (size, size * 1.6, size), BONE, bone, rot=(0, 0, ang), k=0.004))
    return out


nails = mirror(claws((0.630, -0.375), (0.145, 0.205), 32, "foot1_l", -1, 0.030) + claws((0.505, 0.625), (0.130, 0.155), -32, "foot2_l", 1, 0.023))

# ---------------------------------------------------------------- eyes and lids
E = np.array([0.182, -0.622, 0.848])
eyes = mirror([ellipsoid(E, (0.106, 0.098, 0.116), INK, "eye_l", rot=(-18, 0, 24))])


def eye_paint(p, n, base):
    q = np.stack([np.abs(p[:, 0]) - E[0], p[:, 1] - E[1], p[:, 2] - E[2]], 1)
    c = mix(base, rgb("#2f9a86"), step(0.005, -0.085, q[:, 2]) * 0.9)
    front = q[:, 1] < -0.02
    big = np.hypot(p[:, 0] - np.sign(p[:, 0]) * E[0] + 0.024, q[:, 2] - 0.026)
    small = np.hypot(p[:, 0] - np.sign(p[:, 0]) * E[0] - 0.034, q[:, 2] + 0.036)
    c = mix(c, rgb("#ffffff"), step(0.036, 0.028, big) * front)
    return mix(c, rgb("#d8fff0"), step(0.018, 0.011, small) * front * 0.8)


LID = (-50, 9, 0)  # tilt of the lid's edge at rest: half awake, drooping outward
lids = mirror([
    ellipsoid(E, (0.122, 0.114, 0.130), SKIN_D, "lid_l", rot=(-18, 0, 24)),
    box(E + _rot(LID) @ np.array([0, 0, -0.18]), (0.25, 0.25, 0.18), SKIN_D, "lid_l", rot=LID, r=0.01, k=0.012, cut=True),
])


def lid_paint(p, n, base):
    q = p - np.stack([np.sign(p[:, 0]) * E[0], np.full(len(p), E[1]), np.full(len(p), E[2])], 1)
    edge = (q * np.array([1, 1, 1])) @ (_rot((LID[0], 0, 0)) @ np.array([0, 0, 1.0]))
    return mix(base, rgb(SKIN), step(0.020, 0.075, edge + (fbm(p, 14, 3) - 0.5) * 0.03) * 0.8)


# ---------------------------------------------------------------- reef
coral = [cone(a, b, ra, rb, CORAL, bone, k=0.022) for a, b, ra, rb, bone in BRANCH]


def coral_paint(p, n, base):
    c = mix(base, rgb("#b8405c"), step(1.00, 0.78, p[:, 2]) * 0.7)
    c = mix(c, rgb(BLUSH), step(1.12, 1.36, p[:, 2]) * 0.45)
    pores = noise(p, 62, 3)
    return mix(c, rgb(BLUSH), step(0.74, 0.86, pores) * 0.55)


PETALS = 6


def _polyp(c, r):
    """A flower-shaped bud: a low cup with a lobed rim."""
    c = np.array(c)

    def fn(p):
        q = p - c
        a = np.arctan2(q[:, 1], q[:, 0])
        rr = r * (1.0 + 0.24 * np.cos(a * PETALS))
        s = q / np.stack([rr, rr, np.full(len(p), r * 0.74)], 1)
        dish = 0.30 * r * np.exp(-(np.hypot(q[:, 0], q[:, 1]) / (r * 0.42)) ** 2) * (q[:, 2] > 0)
        return (np.linalg.norm(s, axis=1) - 1) * r * 0.74 + dish
    return fn


polyps = [Shape(_polyp(c, r * 1.12), rgb(BLUSH), "polyp%d" % i, k=0.004) for i, (c, r, b) in enumerate(TIPS)]


def polyp_paint(p, n, base):
    c = base
    for t, r, _ in TIPS:
        q = p - np.array(t)
        d = np.hypot(q[:, 0], q[:, 1]) / r
        near = np.linalg.norm(q, axis=1) < r * 1.7
        cc = mix(np.broadcast_to(rgb("#fff4e2"), p.shape), rgb("#ff9a86"), step(-0.1, -0.7, q[:, 2] / r))
        cc = mix(cc, rgb("#e2596a"), step(0.46, 0.30, d) * (q[:, 2] > 0))
        c = np.where(near[:, None], cc, c)
    return c


_bub = [((0.27, 0.42, 0.850), 0.074), ((0.03, 0.34, 0.915), 0.058), ((0.215, 0.54, 0.850), 0.062), ((0.185, 0.33, 0.890), 0.050), ((-0.205, 0.37, 0.875), 0.056), ((-0.255, 0.54, 0.805), 0.062)]
_barn = [((-0.40, 0.05, 0.775), 0.084, (18, -34, 0)), ((-0.52, 0.16, 0.695), 0.062, (6, -46, 0)), ((-0.44, -0.08, 0.675), 0.052, (34, -40, 0)),
         ((0.40, 0.17, 0.800), 0.070, (4, 34, 0)), ((0.48, 0.07, 0.715), 0.052, (12, 46, 0))]
crust = [
    # Brain coral behind the branches.
    ellipsoid((-0.10, 0.66, 0.79), (0.150, 0.130, 0.115), JADE, "body", k=0.012),
    ellipsoid((0.33, 0.65, 0.695), (0.105, 0.095, 0.080), JADE, "body", k=0.012),
]
for c, r, t in _barn:
    m, c = _rot(t), np.array(c)
    crust.append(cone(c - m @ np.array((0, 0, r * 0.7)), c + m @ np.array((0, 0, r * 0.7)), r, r * 0.62, BONE, "body", k=0.012))
crust += [ball(c, r, "#ffb59a", "body", k=0.006) for c, r in _bub]
crust += [ball(np.array(c) + _rot(t) @ np.array((0, 0, r * 1.25)), r * 0.42, BONE, "body", k=0.008, cut=True) for c, r, t in _barn]


def crust_paint(p, n, base):
    c = base
    for t, r, tilt in _barn:
        q = (p - np.array(t)) @ _rot(tilt)
        near = np.linalg.norm(q, axis=1) < r * 1.9
        a = np.arctan2(q[:, 1], q[:, 0])
        rib = step(0.2, 0.9, np.cos(a * 7)) * (q[:, 2] < r * 0.95)
        hole = np.hypot(q[:, 0], q[:, 1]) < r * 0.40
        cc = mix(np.broadcast_to(rgb(BONE), p.shape), rgb("#a98f86"), rib * 0.6)
        cc = mix(cc, rgb("#3b2b3c"), (hole & (q[:, 2] > 0)) * 0.9)
        c = np.where(near[:, None], cc, c)
    for t, r in _bub:
        q = p - np.array(t)
        near = np.linalg.norm(q, axis=1) < r * 1.12
        cc = mix(np.broadcast_to(rgb("#e8705f"), p.shape), rgb("#ffd9b8"), step(-0.2, 0.9, q[:, 2] / r))
        c = np.where(near[:, None], cc, c)
    brain = (p[:, 1] > 0.55) & (np.linalg.norm(p - np.array(_bub[5][0]), axis=1) > 0.06)
    maze = np.sin(p[:, 0] * 58 + 9 * np.sin(p[:, 1] * 15) + 4 * np.sin(p[:, 2] * 26))
    b = mix(np.broadcast_to(rgb("#d9c56a"), p.shape), rgb("#8d8a3c"), step(-0.1, 0.5, maze) * 0.8)
    return np.where(brain[:, None], b, c)


anem = [cone((-0.125, 0.11, 0.83), tuple(AN), 0.110, 0.092, "#a83a62", "anem")]
for i in range(ARMS):
    a = 2 * math.pi * i / ARMS + 0.3
    u = np.array([math.cos(a), math.sin(a), 0])
    anem.append(cone(AN + u * 0.062, AN + u * 0.122 + (0, 0, 0.095), 0.034, 0.029, CREAM, "arm%d" % i, k=0.012))
    anem.append(cone(AN + u * 0.122 + (0, 0, 0.095), AN + u * 0.118 + (0, 0, 0.170), 0.029, 0.035, "#ff9fae", "arm%d" % i, k=0.010))

parts = [
    Part("shell", shell, voxel=0.018, tris=2150, paint=shell_paint, glow=shell_glow, rough=0.40),
    Part("skin", skin, voxel=0.017, tris=2150, paint=skin_paint, rough=0.55, soft=0.035),
    Part("nails", nails, voxel=0.010, tris=260, rough=0.35, ao=0.5),
    Part("eyes", eyes, voxel=0.010, tris=420, paint=eye_paint, rough=0.08, ao=0.3),
    Part("lids", lids, voxel=0.010, tris=420, paint=lid_paint, rough=0.55, ao=0.4),
    Part("coral", coral, voxel=0.013, tris=700, paint=coral_paint, rough=0.60, ao=0.7),
    Part("polyps", polyps, voxel=0.010, tris=540, paint=polyp_paint, glow=lambda p: np.full(len(p), 1.0), rough=0.35, ao=0.3),
    Part("crust", crust, voxel=0.013, tris=700, paint=crust_paint, rough=0.75, ao=0.8),
    Part("anemone", anem, voxel=0.010, tris=620, rough=0.35, soft=0.012, ao=0.6),
]


# ---------------------------------------------------------------- motion
def about(point, r, l=(0, 0, 0)):
    """Root pose that turns the whole creature about a ground point instead of the origin."""
    m, p = _rot(r), np.array(point, float)
    return {"r": r, "l": tuple(p - m @ p + np.array(l))}


def arms(tilt, wave=0.0, phase=0.0):
    """Anemone arms: tilt 0 is the closed cup, 50 is wide open."""
    d = {}
    for i in range(ARMS):
        a = 2 * math.pi * i / ARMS + 0.3
        t = tilt + wave * math.sin(phase + i * 0.9)
        e = Quaternion((-math.sin(a), math.cos(a), 0), math.radians(t)).to_euler("XYZ")
        d["arm%d" % i] = tuple(math.degrees(x) for x in e)
    return d


def buds(s):
    return {"polyp%d" % i: {"s": s} for i in range(len(TIPS))}


def lids_(a, squash=1.0):
    """Lid angle: 0 is the sleepy resting gaze, 86 is shut, negative is wide awake."""
    e = {"s": (1, 1, squash)}
    return {"lid_l": (a, 0, 0), "lid_r": (a, 0, 0), "eye_l": e, "eye_r": e}


def feet(fl=(0, 0, 0), fr=(0, 0, 0), bl=(0, 0, 0), br=(0, 0, 0)):
    return {"foot1_l": fl, "foot1_r": fr, "foot2_l": bl, "foot2_r": br}


def tucked(k=1.0):
    """Feet and head pulled in under the shell; k = 1 is fully hidden."""
    s = 1 - 0.38 * k
    d = {"neck": {"r": (10 * k, 0, 0), "l": (0, 0.60 * k, -0.19 * k)}, "head": {"r": (8 * k, 0, 0), "s": 1 - 0.16 * k}, "tail": {"l": (0, -0.24 * k, 0.13 * k)}}
    for side, x in (("l", 1), ("r", -1)):
        d["foot1_" + side] = {"s": s, "l": (-0.20 * k * x, 0.20 * k, 0.03 * k)}
        d["foot2_" + side] = {"s": s, "l": (-0.16 * k * x, -0.24 * k, 0.03 * k)}
    return d


def smooth_spin(cr, name):
    """Keep neighbouring rotation keys on the same side of the quaternion sphere so
    turns past half a circle do not unwind."""
    act = cr.clips[name][0]
    bag = act.layers[0].strips[0].channelbags[0]
    by = {}
    for fc in bag.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            by.setdefault(fc.data_path, [None] * 4)[fc.array_index] = fc
    for fcs in by.values():
        n = min(len(f.keyframe_points) for f in fcs)
        last = None
        for i in range(n):
            q = [f.keyframe_points[i].co[1] for f in fcs]
            if last and sum(a * b for a, b in zip(q, last)) < 0:
                q = [-v for v in q]
                for f, v in zip(fcs, q):
                    f.keyframe_points[i].co[1] = v
            last = q
        for f in fcs:
            f.update()


def animate(cr):
    B = lambda z=0.0, r=(0, 0, 0), y=0.0, s=1: {"r": r, "l": (0, y, z), "s": s}
    STAND = {"root": about((0, 0, 0), (0, 0, 0)), "body": B(), "neck": (0, 0, 0), "head": (0, 0, 0), "tail": (0, 0, 0),
             "coral1": (0, 0, 0), "coral2": (0, 0, 0), "anem": (0, 0, 0), **arms(16, 9, 0), **buds(1.0), **lids_(0), **feet()}
    # Old and unhurried: a deep breath, the head swaying on a long arc, one paddle resettled.
    keys = [(0.0, STAND)]
    keys += [(t, arms(16, 9, 2 * math.pi * t / 3.6)) for t in (0.6, 1.2, 1.8, 2.4, 3.0)]
    keys += [
        (0.9, {"body": B(0.016, (-1, 0, 0), 0, (1.006, 1.006, 1.012)), "neck": (-3, 0, 5), "head": (-3, 3, 4), "coral1": (2, 0, 0), "tail": (0, 0, 14)}),
        (1.8, {"body": B(0.030, (-1.6, 0.8, 0), 0, (1.010, 1.010, 1.022)), "neck": (-4, 0, -2), "head": (-2, 0, -3), "anem": (4, 3, 0), "coral2": (-2, 1, 0)}),
        (2.7, {"body": B(0.012, (-0.4, 1.4, 0), 0, (1.004, 1.004, 1.008)), "neck": (0, 0, -7), "head": (2, -3, -5), "coral1": (-2, 0, 0), "tail": (0, 0, -12)}),
        # Slow, heavy blink.
        (1.10, lids_(0)), (1.26, lids_(86, 0.5)), (1.36, lids_(86, 0.5)), (1.62, lids_(0)),
        # The left paddle lifts, reaches and pats back down.
        (2.05, {"foot1_l": (0, 0, 0)}), (2.28, {"foot1_l": {"r": (-13, -4, 5), "l": (0, -0.01, 0.025)}}),
        (2.50, {"foot1_l": {"r": (3, 0, 7), "l": (0, 0, 0)}}), (3.05, {"foot1_l": (0, 0, 6)}),
    ]
    cr.clip("idle", 3.6, sorted(keys, key=lambda k: k[0]), loop=True)

    # The closed shell drops in and rocks, then the owner looks out.
    cr.clip("summon", 0.6, [
        (0.0, {**STAND, **tucked(), "root": {"l": (0, 0, 0.60), "s": 0.55}, "body": B(-0.10, (0, 0, -80)), **arms(-6), **buds(0.4), **lids_(86, 0.5)}),
        (0.20, {**tucked(), "root": {"l": (0, 0, 0), "s": 1.02}, "body": B(-0.12, (0, 0, 0), 0, (1.07, 1.07, 0.84)), **arms(44), "coral1": (14, 0, 0)}),
        (0.30, {**tucked(0.7), "root": {"s": 1}, "body": B(0.02, (-5, 0, 0), 0, (0.98, 0.98, 1.06)), **buds(0.6), **lids_(60), "coral1": (-9, 0, 0)}),
        (0.43, {"body": B(0.02, (3, 0, 0)), "neck": {"r": (-8, 0, 0), "l": (0, -0.05, 0.05)}, "head": {"r": (-10, 0, 0), "s": 1.05}, "tail": {"l": (0, 0, 0)}, **feet(), **buds(1.2), **arms(30), **lids_(-24), "coral1": (3, 0, 0)}),
        (0.6, STAND),
    ])
    smooth_spin(cr, "summon")

    # Shell spin-shove: brace and coil, vanish into the shell, one full turn that lands at 0.30.
    spin = lambda a, z=-0.11, s=1: B(z, (0, 0, a), 0, s)
    cr.clip("attack", 0.6, [
        (0.0, STAND),
        (0.12, {**tucked(0.45), "root": {"r": (-7, 0, 0), "l": (0, 0.13, 0)}, "body": spin(44, -0.09, (1.03, 1.03, 0.93)), **lids_(40), **arms(-4), "coral1": (0, 0, 16), "anem": (0, 0, 14)}),
        (0.19, {**tucked(), "root": {"r": (4, 0, 0), "l": (0, 0.00, 0.02)}, "body": spin(-10), **lids_(86, 0.5), **arms(30)}),
        (0.245, {"body": spin(-100), **arms(52), "coral1": (0, 0, -14), "root": {"r": (9, 0, 0), "l": (0, -0.17, 0.03)}}),
        (0.30, {**tucked(), "root": {"r": (13, 0, 0), "l": (0, -0.34, 0.02)}, "body": spin(-196, -0.11, (1.05, 1.05, 0.95)), **arms(62), "anem": (0, 0, -18)}),
        (0.36, {"root": {"r": (4, 0, 0), "l": (0, -0.24, 0.03)}, "body": spin(-272, -0.10), **arms(48)}),
        (0.43, {**tucked(0.75), "root": {"r": (-5, 0, 0), "l": (0, -0.04, 0.02)}, "body": spin(-338, -0.08), **lids_(50), "coral1": (0, 0, 8)}),
        (0.51, {"root": {"r": (1, 0, 0), "l": (0, 0.03, 0)}, "body": spin(-367, 0.0), "neck": {"r": (-6, 0, 6), "l": (0, -0.03, 0.03)}, "head": {"r": (-6, 0, 4), "s": 1.03}, "tail": {"l": (0, 0, 0)}, **feet(), **lids_(-14), **arms(26)}),
        (0.6, {**STAND, "body": spin(-360, 0.0)}),
    ])
    smooth_spin(cr, "attack")

    # Rocked back on planted feet; the head ducks and the reef snaps shut.
    cr.clip("hit", 0.45, [
        (0.0, STAND),
        (0.07, {"body": B(-0.03, (-13, 5, 5), 0.13), "neck": {"r": (6, 0, -6), "l": (0, 0.20, -0.06)}, "head": (-14, 0, -8), "coral1": (-12, 0, 0), "coral2": (-14, 0, 0), "anem": (-12, 0, 0), **arms(-8), **buds(0.45), **lids_(86, 0.45)}),
        (0.20, {"body": B(-0.05, (6, -3, -2), -0.03), "neck": {"r": (10, 0, 3), "l": (0, 0.10, -0.05)}, "head": (6, 0, 4), "coral1": (9, 0, 0), "coral2": (10, 0, 0), "anem": (9, 0, 0), **lids_(80, 0.6)}),
        (0.33, {"body": B(0.01, (-2, 1, 0), 0.01), "coral1": (-3, 0, 0), "coral2": (-3, 0, 0), "anem": (-3, 0, 0), **arms(4), **lids_(20)}),
        (0.45, STAND),
    ])

    # Snap! The shell claps down, holds, and the head pops out blinking.
    cr.clip("guard", 0.5, [
        (0.0, STAND),
        (0.08, {**tucked(), "body": B(-0.145, (0, 0, 0), 0, (1.05, 1.05, 0.90)), **lids_(86, 0.5), **arms(-8), **buds(0.35), "coral1": (7, 0, 0), "coral2": (7, 0, 0)}),
        (0.14, {"body": B(-0.125, (0, 2, 0), 0, 1), "coral1": (-3, 0, 0), "coral2": (-3, 0, 0)}),
        (0.28, {**tucked(), "body": B(-0.130, (0, -1, 0)), "coral1": (0, 0, 0), "coral2": (0, 0, 0), **buds(0.35), **arms(-8), **lids_(60)}),
        (0.38, {"body": B(0.025, (-3, 0, 0), 0, (0.99, 0.99, 1.03)), "neck": {"r": (-7, 0, 0), "l": (0, -0.06, 0.05)}, "head": {"r": (-6, 0, 0), "s": 1.05}, "tail": {"l": (0, 0, 0)}, **feet(), **lids_(-26), **arms(24), **buds(1.2)}),
        (0.5, STAND),
    ])

    # Power gained: the old turtle stands tall and every polyp in the reef opens.
    late = lambda i, s: {"polyp%d" % i: {"s": s}}
    keys = [
        (0.0, STAND),
        (0.16, {"body": B(-0.07, (4, 0, 0), 0, (1.03, 1.03, 0.94)), "neck": {"r": (14, 0, 0), "l": (0, 0.06, -0.04)}, "head": (12, 0, 0), **arms(-8), **buds(0.45), **lids_(60, 0.8), "anem": {"s": 0.92}, "coral1": {"s": (1, 1, 0.94)}, "coral2": {"s": (1, 1, 0.94)}}),
        (0.40, {"body": B(0.125, (-7, 0, 0), 0, (0.99, 0.99, 1.04)), "neck": {"r": (-8, 0, 0), "l": (0, 0.00, 0.02)}, "head": (-10, 0, 0), **arms(60), **lids_(-34), "anem": {"s": 1.16, "r": (0, 0, 24)}, "coral1": {"s": 1.09, "r": (-4, 0, 0)}, "coral2": {"s": 1.10, "r": (0, -5, 0)}}),
        (0.64, {"body": B(0.105, (-6, 0, 0)), "neck": {"r": (-7, 0, 0), "l": (0, 0.00, 0.015)}, "head": (-9, 0, 0), **arms(50, 8, 1), **buds(1.30), "anem": {"s": 1.12, "r": (0, 0, -8)}, "coral1": {"s": 1.06}, "coral2": {"s": 1.07}, **lids_(-28)}),
        (0.9, STAND),
    ]
    keys += [(0.30 + 0.035 * i, late(i, 1.42)) for i in range(len(TIPS))]
    cr.clip("rise", 0.9, sorted(keys, key=lambda k: k[0]))

    # Power lost: everything sags toward the dry ground, a tired shake of the head.
    cr.clip("wilt", 0.9, [
        (0.0, STAND),
        (0.28, {"body": B(-0.095, (4, 0, 0), 0, (1.02, 1.02, 0.95)), "neck": {"r": (26, 0, 6), "l": (0, 0.05, -0.06)}, "head": (-10, 6, 8), **arms(78), **buds(0.40), **lids_(26), "anem": {"r": (16, 10, 0), "s": (1, 1, 0.84)}, "coral1": {"r": (10, 6, 0), "s": (1, 1, 0.93)}, "coral2": {"r": (8, -10, 0), "s": (1, 1, 0.93)}}),
        (0.44, {"neck": {"r": (27, 0, -4), "l": (0, 0.05, -0.065)}, "head": (-9, -4, -9), **lids_(80, 0.6)}),
        (0.60, {"body": B(-0.085, (4, 0, 0), 0, (1.015, 1.015, 0.96)), "neck": {"r": (24, 0, 3), "l": (0, 0.05, -0.055)}, "head": (-10, 2, 6), **arms(72), **buds(0.45), **lids_(22), "coral1": {"r": (8, 5, 0), "s": (1, 1, 0.94)}}),
        (0.9, STAND),
    ])

    # Shape: gather in, release upward at 0.42, then settle with the chin on the ground.
    LOW = {**STAND, "body": B(-0.125, (2, 0, 0), 0, (1.015, 1.015, 0.97)), "neck": {"r": (44, 0, 4), "l": (0, 0.12, -0.02)}, "head": {"r": (-36, 0, 6)},
           **arms(-4, 5, 0), **buds(0.5), **lids_(74, 0.75), "tail": (-10, 0, 0),
           **feet({"r": (0, 0, 10), "l": (0.02, 0, 0)}, {"r": (0, 0, -10), "l": (-0.02, 0, 0)}, (0, 0, -6), (0, 0, 6))}
    cr.clip("shape", 0.95, [
        (0.0, STAND),
        (0.22, {**tucked(0.35), "body": B(-0.11, (6, 0, 0), 0, (1.04, 1.04, 0.92)), "head": (16, 0, 0), **arms(-8), **buds(0.4), **lids_(86, 0.6), "coral1": (6, 0, 0)}),
        (0.42, {"body": B(0.13, (-12, 0, 0), 0, (0.98, 0.98, 1.05)), "neck": {"r": (-9, 0, 0), "l": (0, 0.0, 0.02)}, "head": (-12, 0, 0), "tail": (0, 0, 0), **feet(), **arms(64), **buds(1.42), **lids_(-32), "coral1": (-8, 0, 0)}),
        (0.56, {"body": B(0.05, (-5, 0, 0)), "neck": {"r": (-2, 0, 0), "l": (0, 0, 0.03)}, "head": (-8, 0, 0), **arms(46), **lids_(0), "coral1": (4, 0, 0)}),
        (0.95, LOW),
    ])
    cr.clip("rest", 3.6, [
        (0.0, LOW),
        (0.9, arms(-2, 5, 1.6)),
        (1.8, {"body": B(-0.108, (1.4, 0, 0), 0, (1.025, 1.025, 1.0)), "neck": {"r": (43, 0, 3), "l": (0, 0.115, -0.015)}, "head": {"r": (-36, 0, 4)}, **arms(0, 5, 3.2), **buds(0.58), **lids_(68, 0.8)}),
        (2.7, arms(-2, 5, 4.8)),
    ], loop=True)

    # Tipped right over by the blow.
    cr.clip("ko", 0.5, [
        (0.0, STAND),
        (0.10, {"root": {"r": (-16, 14, 6), "l": (0, 0.12, 0.14)}, "neck": {"r": (-14, 0, 10), "l": (0, 0.05, 0)}, "head": (-18, 0, 12), **arms(30), **lids_(-34), **feet((-24, 0, 0), (-24, 0, 0), (20, 0, 0), (20, 0, 0))}),
        (0.28, {"root": {"r": (-14, 66, 16), "l": (0.05, 0.20, 0.72)}, "neck": {"r": (6, 0, -8)}, "head": (10, 0, -10), **lids_(86, 0.4), **feet((-40, 0, 0), (-10, 0, 0), (10, 0, 0), (36, 0, 0))}),
        (0.5, {"root": {"r": (-10, 112, 24), "l": (0.10, 0.28, 0.80)}, "neck": {"r": (24, 0, 0)}, "head": (16, 0, 0), **arms(70), **buds(0.4), **feet((-8, 0, 0), (-34, 0, 0), (34, 0, 0), (8, 0, 0))}),
    ])
    smooth_spin(cr, "ko")

    # Rears up on the back paddles and claps the front ones like a pup.
    BACK = (0, 0.66, 0)
    rear = lambda a, z=0.0, roll=0: about(BACK, (-a, roll, 0), (0, 0, z))
    hind = lambda a: {"foot2_l": (a, 0, 0), "foot2_r": (a, 0, 0)}
    cr.clip("win", 1.1, [
        (0.0, STAND),
        (0.16, {"root": rear(-3), "body": B(-0.09, (5, 0, 0), 0, (1.03, 1.03, 0.92)), "neck": {"r": (12, 0, 0), "l": (0, 0.04, -0.03)}, "head": (10, 0, 0), **lids_(20), **arms(0), **buds(0.8), **hind(0)}),
        (0.38, {"root": rear(33, 0.05), "body": B(0.03, (0, 0, 0)), "neck": {"r": (8, 0, 0), "l": (0, -0.05, 0.03)}, "head": (12, 8, 0), "foot1_l": (-34, -40, 0), "foot1_r": (-34, 40, 0), **hind(28), **lids_(86, 0.5), **arms(55), **buds(1.38)}),
        (0.52, {"root": rear(29, 0.02, 5), "head": (10, -9, 5), "foot1_l": (-10, 10, 14), "foot1_r": (-46, 24, 0), **arms(48, 10, 1)}),
        (0.66, {"root": rear(31, 0.03, -5), "head": (10, 9, -5), "foot1_l": (-46, -24, 0), "foot1_r": (-10, -10, -14), **arms(48, 10, 3), **hind(27), **lids_(86, 0.5)}),
        (0.84, {"root": rear(0, 0), "body": B(-0.07, (3, 0, 0), 0, (1.04, 1.04, 0.92)), "neck": {"r": (8, 0, 0), "l": (0, 0.02, -0.02)}, "head": (6, 0, 0), **feet(), **lids_(10), **arms(36), **buds(1.2), "coral1": (8, 0, 0)}),
        (0.96, {"body": B(0.02, (-2, 0, 0)), "coral1": (-4, 0, 0), "neck": (-3, 0, 0), "head": (-3, 0, 0), **lids_(-10)}),
        (1.1, STAND),
    ])

    # Stretches the neck for a slow look at the weather on either side.
    cr.clip("look", 2.0, [
        (0.0, STAND),
        (0.45, {"body": B(0.02, (-2, 3, 3)), "neck": {"r": (-8, 6, 26), "l": (0, -0.05, 0.05)}, "head": (-6, 4, 30), **lids_(-18), **arms(26, 8, 1.5), "coral1": (0, 2, 0)}),
        (0.80, {"neck": {"r": (-9, 6, 27), "l": (0, -0.05, 0.055)}, "head": (-14, 10, 32)}),
        (0.92, lids_(-16)), (1.02, lids_(86, 0.5)), (1.14, lids_(-10)),
        (1.36, {"body": B(0.015, (-1, -3, -3)), "neck": {"r": (-4, -6, -24), "l": (0, -0.04, 0.03)}, "head": (2, -4, -28), **arms(18, 8, 4), "coral1": (0, -2, 0), "foot1_r": (0, 0, 0)}),
        (1.52, {"foot1_r": {"r": (-15, 5, -4), "l": (0, 0, 0.03)}}),
        (1.66, {"neck": {"r": (-3, -5, -20), "l": (0, -0.03, 0.02)}, "head": (4, -4, -22), "foot1_r": (0, 0, 0)}),
        (2.0, STAND),
    ])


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
    "idle": (0, 0.9, 1.3, 1.8, 2.28, 2.7), "summon": (0, 0.1, 0.2, 0.3, 0.43, 0.6), "attack": (0, 0.12, 0.2, 0.3, 0.36, 0.5),
    "hit": (0, 0.07, 0.14, 0.2, 0.33, 0.45), "guard": (0, 0.05, 0.1, 0.28, 0.38, 0.5), "rise": (0, 0.16, 0.28, 0.4, 0.64, 0.8),
    "wilt": (0, 0.14, 0.28, 0.44, 0.6, 0.78), "shape": (0, 0.22, 0.34, 0.42, 0.65, 0.95), "rest": (0, 0.9, 1.8, 2.7), "ko": (0, 0.1, 0.2, 0.28, 0.4, 0.5),
    "win": (0, 0.16, 0.38, 0.52, 0.66, 0.84), "look": (0, 0.45, 0.8, 1.02, 1.36, 1.52),
}
cr = Creature("turtle", parts, bones)
cr.build()
bleed(cr)
animate(cr)
if "preview" in args():
    # `-- preview` renders every clip; `-- preview attack guard` only those.
    shots = os.path.join(ROOT, "_shots", "creatures")
    os.makedirs(shots, exist_ok=True)
    if "still" in args():
        preview(cr, os.path.join(shots, "turtle_still.png"), "idle", (0,), yaws=(-25, 100, 145), px=640)
    # A floor shows at once when anything sinks through it.
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type="NGON")
    floor = bpy.data.materials.new("floor")
    floor.use_nodes = True
    next(x for x in floor.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.32, 0.27, 0.20, 1)
    bpy.context.object.data.materials.append(floor)
    for c, t in SHEETS.items():
        if c in args() or len(args()) == 1:
            preview(cr, os.path.join(shots, "turtle_%s.png" % c), c, t, yaws=(-25, 100), px=300)
else:
    cr.export()
