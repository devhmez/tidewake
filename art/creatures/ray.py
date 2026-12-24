"""Stormray: a hovering kite-finned spirit. This is the reference creature for the kit."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

DEEP, BLUE, SKY, ICE, CREAM, INK = "#123a72", "#1f74c4", "#4fc3f0", "#bff4ff", "#eef6ea", "#10182c"
Z = 0.80  # hover height

bones = {
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "body": ((0, 0.18, Z), (0, -0.22, Z), "root"),
    "head": ((0, -0.22, Z), (0, -0.52, Z), "body"),
    "wing1_l": ((0.16, 0, Z + 0.02), (0.46, 0.02, Z + 0.06), "body"),
    "wing2_l": ((0.46, 0.02, Z + 0.06), (0.72, 0.09, Z + 0.10), "wing1_l"),
    "wing3_l": ((0.72, 0.09, Z + 0.10), (0.97, 0.24, Z + 0.12), "wing2_l"),
    "horn_l": ((0.17, -0.46, Z), (0.20, -0.68, Z - 0.02), "head"),
    "eye_l": ((0.235, -0.42, Z + 0.13), (0.30, -0.50, Z + 0.15), "head"),
    "tail1": ((0, 0.40, Z), (0, 0.64, Z + 0.03), "body"),
    "tail2": ((0, 0.64, Z + 0.03), (0, 0.84, Z + 0.12), "tail1"),
    "tail3": ((0, 0.84, Z + 0.12), (0, 0.98, Z + 0.30), "tail2"),
    "tail4": ((0, 0.98, Z + 0.30), (0, 1.02, Z + 0.50), "tail3"),
}
for n in list(bones):
    if n.endswith("_l"):
        h, t, p = bones[n]
        f = lambda v: (-v[0], v[1], v[2])
        bones[n[:-2] + "_r"] = (f(h), f(t), p[:-2] + "_r" if p.endswith("_l") else p)

UP = (0, 0, 1)
body = [
    ellipsoid((0, 0.02, Z), (0.36, 0.50, 0.215), BLUE, "body"),
    ellipsoid((0, -0.30, Z + 0.02), (0.31, 0.27, 0.20), BLUE, "head", k=0.10),
    ellipsoid((0, 0.05, Z + 0.10), (0.20, 0.36, 0.17), BLUE, "body", k=0.10),
] + mirror([
    cone((0.10, 0.02, Z + 0.01), (0.46, 0.02, Z + 0.06), 0.43, 0.33, BLUE, "wing1_l", k=0.09, flat=(UP, 0.20)),
    cone((0.46, 0.02, Z + 0.06), (0.72, 0.09, Z + 0.10), 0.33, 0.19, BLUE, "wing2_l", k=0.10, flat=(UP, 0.17)),
    cone((0.72, 0.09, Z + 0.10), (0.95, 0.24, Z + 0.13), 0.19, 0.035, SKY, "wing3_l", k=0.07, flat=(UP, 0.22)),
    # Forward horn fins, curled like a manta's.
    cone((0.17, -0.44, Z - 0.01), (0.215, -0.62, Z - 0.03), 0.085, 0.06, SKY, "horn_l", k=0.05, flat=((1, 0, 0.3), 0.55)),
    cone((0.215, -0.62, Z - 0.03), (0.15, -0.715, Z - 0.005), 0.06, 0.03, ICE, "horn_l", k=0.03, flat=((1, 0, 0.3), 0.6)),
    # Brow ridge above the eye.
    ellipsoid((0.225, -0.325, Z + 0.20), (0.105, 0.09, 0.05), DEEP, "head", rot=(-24, 26, 0), k=0.05),
]) + tube([(0, 0.38, Z), (0, 0.72, Z - 0.02), (0, 0.98, Z + 0.10), (0, 1.02, Z + 0.50)], [0.085, 0.045, 0.032, 0.026],
          BLUE, ["tail1", "tail2", "tail3", "tail4"], n=12)

SPOTS = [(0.36, 0.02, 0.055), (0.57, 0.05, 0.045), (0.755, 0.105, 0.036)]


def spot(p, x, y, r):
    return 1 - step(r * 0.72, r, np.hypot(np.abs(p[:, 0]) - x, p[:, 1] - y))


def paint(p, n, base):
    ax = np.abs(p[:, 0])
    # Pale belly with a soft hand-drawn edge.
    belly = step(-0.10, -0.55, n[:, 2] + (fbm(p, 9, 2) - 0.5) * 0.5) * step(0.74, 0.40, ax) * step(0.46, 0.36, p[:, 1])
    # Dark leading and trailing bands follow the kite outline.
    chord = np.interp(ax, [0.1, 0.46, 0.72, 0.95], [0.43, 0.33, 0.19, 0.035])
    mid = np.interp(ax, [0.1, 0.46, 0.72, 0.95], [0.02, 0.02, 0.09, 0.24])
    rim = step(0.66, 0.90, np.abs(p[:, 1] - mid) / np.maximum(chord, 0.02)) * step(0.22, 0.36, ax)
    c = mix(base, rgb(SKY), step(0.55, 0.98, ax) * 0.75)
    c = mix(c, rgb(DEEP), rim * 0.62)
    # Storm swirl down the spine.
    spine = step(0.10, 0.03, np.abs(p[:, 0] + 0.035 * np.sin(p[:, 1] * 17))) * step(0.0, 0.5, n[:, 2]) * step(-0.34, -0.20, p[:, 1])
    c = mix(c, rgb(DEEP), spine * 0.75)
    c = mix(c, rgb(CREAM), belly)
    for x, y, r in SPOTS:
        s = spot(p, x, y, r * 1.55) * step(-0.05, 0.2, n[:, 2])
        c = mix(c, rgb(DEEP), s * 0.9)
        c = mix(c, rgb(ICE), spot(p, x, y, r) * step(-0.05, 0.2, n[:, 2]))
    # Smile under the brow.
    m = np.abs(p[:, 2] - (Z - 0.035 + 1.1 * p[:, 0] ** 2)) < 0.010
    c = mix(c, rgb(INK), (m & (ax < 0.16) & (p[:, 1] < -0.42)) * 0.85)
    blush = step(0.075, 0.03, np.linalg.norm(np.stack([ax - 0.20, p[:, 1] + 0.52, p[:, 2] - Z + 0.0], 1), axis=1))
    return mix(c, rgb("#7fd8ff"), blush * 0.6)


def glow(p):
    """Tiers: a spot lights when the game sets glow_level >= its tier (0.33, 0.66, 1.0)."""
    g = np.zeros(len(p))
    for k, (x, y, r) in enumerate(SPOTS):
        g = np.where(spot(p, x, y, r) * (p[:, 2] > Z) > 0.5, (k + 1) / 3, g)
    return g


eyes = mirror([ellipsoid((0.235, -0.415, Z + 0.125), (0.098, 0.090, 0.122), INK, "eye_l", rot=(-14, 0, 26))])


def eye_paint(p, n, base):
    q = np.stack([np.abs(p[:, 0]) - 0.235, p[:, 1] + 0.415, p[:, 2] - Z - 0.125], 1)
    iris = step(0.0, -0.085, q[:, 2]) * 0.9
    c = mix(base, rgb("#2f86d8"), iris)
    # Two catch lights, placed toward the key light for both eyes.
    a = np.stack([p[:, 0] - np.sign(p[:, 0]) * 0.235 + 0.018, q[:, 2] - 0.050], 1)
    return mix(c, rgb("#ffffff"), step(0.036, 0.027, np.hypot(a[:, 0], a[:, 1])) * (p[:, 1] < -0.42))


lure = [ellipsoid((0, 1.02, Z + 0.56), (0.075, 0.03, 0.115), ICE, "tail4")]

parts = [
    Part("skin", body, voxel=0.017, tris=6200, paint=paint, glow=glow, rough=0.42),
    Part("eyes", eyes, voxel=0.010, tris=620, paint=eye_paint, rough=0.08, ao=0.3),
    Part("lure", lure, voxel=0.010, tris=260, glow=lambda p: np.full(len(p), 0.33), rough=0.25, ao=0.2),
]


def wings(a, b, c, extra=None):
    """Symmetric wing lift in degrees for the three joints (positive lifts the tips)."""
    d = {"wing1_l": (0, -a, 0), "wing1_r": (0, a, 0), "wing2_l": (0, -b, 0), "wing2_r": (0, b, 0),
         "wing3_l": (0, -c, 0), "wing3_r": (0, c, 0)}
    d.update(extra or {})
    return d


def tail(a, b, c, z=0):
    return {"tail1": (a, 0, z), "tail2": (b, 0, z * 1.2), "tail3": (c, 0, z * 1.5), "tail4": (c, 0, z * 1.5)}


def animate(cr):
    UPRIGHT = -17  # nose-up carriage so the face reads from the 39 degree camera
    H = lambda z, r=(0, 0, 0), y=0: {"r": (r[0] + UPRIGHT, r[1], r[2]), "l": (0, y, z)}
    shut = {"eye_l": {"s": (1, 1, 0.12)}, "eye_r": {"s": (1, 1, 0.12)}}
    open_ = {"eye_l": {"s": 1}, "eye_r": {"s": 1}}
    # Slow hover. Each joint trails the last by about a sixth of the cycle.
    cr.clip("idle", 3.2, [
        (0.0, wings(-8, -4, 10, {"body": H(0.00), **tail(3, 5, 6, 5), "head": (0, 0, 0), **open_})),
        (0.5, wings(-13, -10, -4, {"body": H(0.035, (-2, 0, 0))})),
        (1.0, wings(-6, -14, -16, {**tail(-2, 1, 5, 0), "head": (-2, 0, 3)})),
        (1.6, wings(12, 4, -12, {"body": H(-0.03, (2, 0, 0)), **tail(-4, -5, -4, -5)})),
        (2.2, wings(14, 14, 8, {"head": (2, 0, -3), **open_})),
        (2.29, shut), (2.38, open_),
        (2.7, wings(4, 10, 18, {"body": H(-0.008), **tail(0, 0, 0, -1)})),
    ], loop=True)
    cr.clip("summon", 0.6, [
        (0.0, wings(62, 40, 30, {"body": H(-0.42, (24, 0, -70)), **tail(30, 34, 34), "root": {"s": 0.55}})),
        (0.26, wings(-34, -22, -8, {"body": H(0.16, (-14, 0, 8)), **tail(-14, -4, 8), "root": {"s": 1.08}})),
        (0.42, wings(16, 12, 14, {"body": H(-0.05, (5, 0, 0)), **tail(6, 8, 8), "root": {"s": 0.98}})),
        (0.6, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6, 5), "root": {"s": 1}})),
    ])
    # Coil, whip the tail through on the contact frame at 0.30, settle by 0.54.
    cr.clip("attack", 0.6, [
        (0.0, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6, 5)})),
        (0.12, wings(44, 26, 18, {"body": H(0.10, (-22, 0, 0), 0.16), **tail(-20, -26, -30)})),
        (0.27, wings(-40, -30, -24, {"body": H(0.05, (26, 0, 0), -0.22), **tail(34, 44, 52)})),
        (0.32, wings(-46, -38, -34, {"body": H(0.02, (34, 0, 0), -0.26), **tail(46, 58, 60)})),
        (0.46, wings(6, -6, -14, {"body": H(0.04, (-6, 0, 0), 0.02), **tail(-10, 4, 20)})),
        (0.6, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6, 5)})),
    ])
    cr.clip("hit", 0.45, [
        (0.0, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6), **open_})),
        (0.07, wings(36, 30, 26, {"body": H(-0.02, (-20, 14, 10), 0.18), **tail(24, 30, 34), **shut})),
        (0.24, wings(-14, -8, 6, {"body": H(-0.05, (8, -6, -3), 0.05), **tail(-6, -2, 8), **shut})),
        (0.45, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6), **open_})),
    ])
    cr.clip("guard", 0.5, [
        (0.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6)})),
        (0.10, wings(-48, -40, -30, {"body": H(-0.08, (12, 0, 0)), "head": (14, 0, 0), **tail(20, 26, 30)})),
        (0.30, wings(-42, -36, -26, {"body": H(-0.07, (10, 0, 0)), "head": (12, 0, 0)})),
        (0.5, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6)})),
    ])
    # Power up: fins open wide, a lift, a proud hold.
    cr.clip("rise", 0.9, [
        (0.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6)})),
        (0.16, wings(-26, -18, -10, {"body": H(-0.10, (10, 0, 0)), "head": (8, 0, 0), **tail(10, 12, 14)})),
        (0.40, wings(24, 18, 22, {"body": H(0.17, (-16, 0, 0)), "head": (-12, 0, 0), **tail(-16, -14, -10)})),
        (0.62, wings(16, 14, 24, {"body": H(0.13, (-11, 0, 0)), "head": (-8, 0, 0)})),
        (0.9, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6)})),
    ])
    # Power down: droop, look at the dry ground.
    cr.clip("wilt", 0.9, [
        (0.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6), **open_})),
        (0.28, wings(-30, -26, -30, {"body": H(-0.13, (10, 0, 0)), "head": (18, 0, 6), **tail(16, 20, 22), **shut})),
        (0.58, wings(-26, -24, -28, {"body": H(-0.11, (8, 0, 0)), "head": (14, 0, -6), **shut})),
        (0.9, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6), **open_})),
    ])
    LOW = wings(-24, -20, -22, {"body": H(-0.30, (7, 0, 0)), "head": (13, 0, 0), **tail(12, 10, 4), **shut})
    # Shape: gather, release upward at 0.42, sink into the resting pose.
    cr.clip("shape", 0.95, [
        (0.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6), **open_})),
        (0.22, wings(-46, -38, -30, {"body": H(-0.20, (16, 0, 0)), "head": (16, 0, 0), **tail(22, 26, 28), **shut})),
        (0.42, wings(38, 28, 26, {"body": H(0.12, (-20, 0, 0)), "head": (-14, 0, 0), **tail(-18, -14, -8), **open_})),
        (0.95, LOW),
    ])
    LOW2 = wings(-20, -17, -20, {"body": H(-0.275, (6, 0, 0)), "head": (11, 0, 0), **tail(10, 9, 5)})
    cr.clip("rest", 3.6, [(0.0, LOW), (1.8, LOW2)], loop=True)
    cr.clip("ko", 0.5, [
        (0.0, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6), **open_})),
        (0.12, wings(46, 36, 30, {"body": H(0.10, (-26, 20, 20), 0.14), **tail(26, 30, 34), **shut})),
        (0.5, wings(60, 50, 44, {"body": H(-0.10, (-46, 40, 60), 0.22), **tail(40, 44, 44), **shut})),
    ])
    # A barrel roll and a happy bob after taking an island.
    cr.clip("win", 1.1, [
        (0.0, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6)})),
        (0.2, wings(26, 16, 8, {"body": H(0.02, (6, -20, 0))})),
        (0.5, wings(-20, -14, -8, {"body": H(0.24, (0, 175, 0)), **tail(-8, -4, 4)})),
        (0.52, wings(-20, -14, -8, {"body": H(0.24, (0, -173, 0)), **tail(-8, -4, 4)})),
        (0.8, wings(14, 12, 12, {"body": H(0.06, (-4, 0, 0)), **tail(4, 8, 10)})),
        (1.1, wings(-8, -4, 10, {"body": H(0), **tail(3, 5, 6)})),
    ])
    # Occasional idle variation: bank and look around.
    cr.clip("look", 2.0, [
        (0.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6, 5)})),
        (0.5, wings(8, 6, 10, {"body": H(0.03, (0, 12, 16)), "head": (-4, 0, 24), **tail(0, 2, 6, -10)})),
        (1.2, wings(-6, -8, -6, {"body": H(0.01, (0, -10, -14)), "head": (-2, 0, -22), **tail(2, 4, 6, 10)})),
        (2.0, wings(-8, -4, 10, {"body": H(0), "head": (0, 0, 0), **tail(3, 5, 6, 5)})),
    ])


cr = Creature("ray", parts, bones)
cr.build()
animate(cr)
if "preview" in args():
    shots = os.path.join(ROOT, "_shots", "creatures")
    os.makedirs(shots, exist_ok=True)
    preview(cr, os.path.join(shots, "ray_turn.png"), "idle", (0, 1.0), yaws=(-25, 145), px=560)
    for c, t in (("attack", (0, 0.12, 0.27, 0.32, 0.46)), ("rise", (0.16, 0.4, 0.7)), ("shape", (0.22, 0.42, 0.95))):
        preview(cr, os.path.join(shots, "ray_%s.png" % c), c, t, yaws=(-25,), px=300)
else:
    cr.export()
