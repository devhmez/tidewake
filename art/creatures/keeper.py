"""Brannock Tull, keeper of the north light: a stout, vain, warm-hearted puffin in a
weathered oilskin, seen from the waist up across the table.

Built at crew scale and enlarged five times in view/keeper.gd. Z = 0 sits a little
below the table edge, so nothing under it is ever seen.

  Blender --background --python art/creatures/keeper.py -- [bake SIZE] [fast] [turn] [poses clip ...] [noexport]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import *
from kit import _rot

CORAL, CORAL_LIT, CORAL_DEEP = "#933d33", "#b96b55", "#4a1b22"
NAVY, NAVY_LIT, NAVY_DEEP, LINING = "#2c4474", "#6484b2", "#16223f", "#6b85a8"
CREAM, CREAM_DEEP = "#ecdcb9", "#a98f68"
BRASS, BRASS_DEEP = "#d9a550", "#6d4318"
FACE, FACE_SHADE, HOOD = "#f4eee1", "#b9bdc9", "#252c3d"
SLATE, OCHRE, BRICK = "#51678c", "#e0982c", "#a83420"
DOWN, QUILL, TIP = "#2a3346", "#46546e", "#93a3bd"
MAW, TONGUE, INK = "#4d1420", "#d9756b", "#15101a"

E = np.array([0.268, -0.275, 1.580])              # left eye
R_EYE = 0.135
HINGE = np.array([0, -0.33, 1.245])               # jaw
SH, EL, WR, TP = (np.array(v) for v in ((0.58, 0.05, 0.88), (0.93, 0.08, 0.51), (0.90, -0.35, 0.57), (0.82, -0.80, 0.65)))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


HAND_D = unit(TP - WR)
HAND_N = unit(np.array([0.10, 0.0, -1.0]) - HAND_D * (np.array([0.10, 0.0, -1.0]) @ HAND_D))   # palm faces down
HAND_S = np.cross(HAND_N, HAND_D)                                                              # across the palm


BIG = 1.2       # actor's hands


def hand(d, s, n=0.0):
    """A point on the left hand: along the fingers, across the palm, out of the palm."""
    return WR + (HAND_D * d + HAND_S * s + HAND_N * n) * BIG


# Three long feather fingers and a thumb: root angle, length.
FINGERS = [(-21, 0.29), (-1, 0.315), (19, 0.285)]


def finger(i, t):
    a = math.radians(FINGERS[i][0])
    base = hand(0.165, 0.062 * (i - 1))
    return base + (HAND_D * math.cos(a) + HAND_S * math.sin(a)) * FINGERS[i][1] * BIG * t


THUMB = [hand(0.07, -0.055, 0.0), hand(0.155, -0.145, 0.015), hand(0.235, -0.170, 0.02)]

bones = {
    "root": ((0, 0, 0), (0, 0, 0.15), None),
    "spine1": ((0, 0.10, 0.15), (0, 0.10, 0.50), "root"),
    "belly": ((0, -0.05, 0.42), (0, -0.30, 0.42), "spine1"),
    "spine2": ((0, 0.08, 0.55), (0, 0.06, 0.95), "spine1"),
    "collar": ((0, 0.05, 1.00), (0, 0.05, 1.20), "spine2"),
    "neck": ((0, 0.05, 1.02), (0, 0.03, 1.22), "spine2"),
    "head": ((0, 0.02, 1.24), (0, 0.02, 1.70), "neck"),
    "beak_u": ((0, -0.33, 1.32), (0, -0.70, 1.36), "head"),
    "beak_l": (tuple(HINGE), (0, -0.70, 1.17), "head"),
    "hat": ((0, 0.10, 1.80), (0, 0.10, 2.10), "head"),
    "tuft": ((0, 0.06, 1.88), (0, 0.10, 2.05), "head"),
    "eye_l": (tuple(E), tuple(E + [0, -0.12, 0]), "head"),
    "lid_l": (tuple(E), tuple(E + [0, 0, 0.12]), "head"),
    "lidlow_l": (tuple(E), tuple(E + [0, 0, -0.12]), "head"),
    "spark_l": (tuple(E), tuple(E + [0, -0.06, 0.06]), "head"),
    "brow_l": ((0.255, -0.40, 1.755), (0.38, -0.36, 1.775), "head"),
    "browtip_l": ((0.38, -0.36, 1.775), (0.54, -0.20, 1.71), "brow_l"),
    "chop_l": ((0.40, -0.12, 1.36), (0.56, -0.06, 1.27), "head"),
    "shrug_l": ((0.16, 0.06, 0.93), tuple(SH), "spine2"),
    "wing1_l": (tuple(SH), tuple(EL), "shrug_l"),
    "wing2_l": (tuple(EL), tuple(WR), "wing1_l"),
    "wing3_l": (tuple(WR), tuple(hand(0.165, 0)), "wing2_l"),
    "thumb_l": (tuple(THUMB[0]), tuple(THUMB[2]), "wing3_l"),
}
for i in range(3):
    bones["fing%d_l" % i] = (tuple(finger(i, 0.0)), tuple(finger(i, 0.5)), "wing3_l")
    bones["fend%d_l" % i] = (tuple(finger(i, 0.45)), tuple(finger(i, 1.0)), "fing%d_l" % i)
for n in list(bones):
    if n.endswith("_l"):
        h, t, p = bones[n]
        f = lambda v: (-v[0], v[1], v[2])
        bones[n[:-2] + "_r"] = (f(h), f(t), p[:-2] + "_r" if p.endswith("_l") else p)
# Where the game hangs his fan of cards and the one he is about to play.
bones["cards"] = (tuple(hand(0.20, 0, 0.03)), tuple(hand(0.20, 0, 0.13)), "wing3_l")
bones["pinch"] = (tuple(hand(0.36, 0, 0.03) * [-1, 1, 1]), tuple(hand(0.36, 0, 0.13) * [-1, 1, 1]), "wing3_r")
bones["tip_l"] = (tuple(finger(1, 1.0)), tuple(finger(1, 1.0) + HAND_D * 0.05), "fend1_l")
bones["tip_r"] = tuple(tuple(np.array(v) * [-1, 1, 1]) for v in bones["tip_l"][:2]) + ("fend1_r",)
bones["face"] = ((0, -0.42, 1.60), (0, -0.52, 1.60), "head")


# ------------------------------------------------------------------ extra tools
class Piece(Part):
    """A kit part with surface relief, a fine height map and material tags.

    relief(p)  distance added to the field: real folds and grooves
    fine(p,n)  0..1 painted height for the shader's bump (knit, weave, barbs)
    metal, fuzz, lamp: numbers or functions of p, stored in vertex colour
    texel: how much texture this part gets compared with the coat
    """

    def __init__(self, name, shapes, voxel, tris, relief=None, fine=None, metal=0.0, fuzz=0.0, lamp=0.0, texel=1.0, **kw):
        super().__init__(name, shapes, voxel, tris, **kw)
        self.relief, self.fine, self.tags, self.texel = relief, fine, (metal, fuzz, lamp), texel

    def field(self, p):
        d = super().field(p)
        return d + self.relief(p) if self.relief else d


def poly2(y, z, V):
    """Signed distance to a closed polygon in the YZ plane."""
    V = np.asarray(V, float)
    q = np.stack([y, z], 1)
    d = ((q - V[0]) ** 2).sum(1)
    s = np.ones(len(q))
    for i in range(len(V)):
        a, b = V[i], V[i - 1]
        e, w = b - a, q - a
        t = np.clip((w @ e) / (e @ e), 0, 1)
        d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
        c1, c2, c3 = q[:, 1] >= a[1], q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def inflate(outline, width, depth, color, bone, k=0.02):
    """Puff a side profile up into a solid. `width(y, z)` is the half thickness it
    reaches once `depth` inside the outline."""
    def fn(p):
        W = width(p[:, 1], p[:, 2])
        e = np.maximum(1 + poly2(p[:, 1], p[:, 2], outline) / depth, 0)
        a = p[:, 0] / W
        r = np.hypot(a, e)
        g = np.hypot(a / W, e / depth)
        return np.where(g > 1e-6, (r - 1) * r / np.maximum(g, 1e-6), -0.05)
    return Shape(fn, color, bone, k)


def along(p, pts):
    """Distance to a polyline, its parameter 0..1 per segment plus index, for |x|."""
    q = p * np.array([1.0, 1.0, 1.0])
    q[:, 0] = np.abs(q[:, 0])
    best, tt = np.full(len(p), 9.0), np.zeros(len(p))
    for i in range(len(pts) - 1):
        a, b = np.asarray(pts[i], float), np.asarray(pts[i + 1], float)
        ab = b - a
        t = np.clip((q - a) @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(q - a - t[:, None] * ab, axis=1)
        m = d < best
        best, tt = np.where(m, d, best), np.where(m, i + t, tt)
    return best, tt


def tint(p, h):
    return np.broadcast_to(rgb(h), p.shape)


def front_y(piece, x, z, y0=-1.2):
    """Where a line from the player's side first meets a part."""
    p = np.array([[x, y0, z]], float)
    for _ in range(120):
        d = float(piece.field(p)[0])
        if d < 0.0004:
            break
        p[0, 1] += d * 0.6
    return float(p[0, 1])


# ------------------------------------------------------------------ coat
def placket(z):
    """The overlap runs down the front, a little off centre."""
    return 0.075 + 0.012 * np.sin(z * 9.0)


def coat_relief(p):
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.06))
    drape = np.sin(a * 11 + fbm(p, 3, 4) * 5) * step(0.66, 0.15, p[:, 2]) * 0.011
    # Tension lines pull from each toggle across a well-fed front.
    pull = np.zeros(len(p))
    for z in TOGGLES:
        r = np.hypot(p[:, 0] - 0.02, p[:, 2] - z)
        th = np.arctan2(p[:, 2] - z, np.abs(p[:, 0] - 0.02))
        pull += np.sin(th * 9) * step(0.36, 0.06, r) * step(0.02, 0.09, r)
    front = step(-0.1, -0.3, p[:, 1])
    flap = -0.013 * step(0.004, -0.004, p[:, 0] - placket(p[:, 2])) * step(-0.30, -0.26, p[:, 0]) * front
    # The flap thins out toward his right so only its edge stands proud.
    flap *= step(-0.26, 0.05, p[:, 0])
    return drape + pull * 0.0085 * front + flap


TOGGLES = (0.60, 0.40, 0.20)
coat = Piece("coat", [
    ellipsoid((0, 0.06, 0.36), (0.690, 0.50, 0.64), CORAL, "spine1"),
    ellipsoid((0, 0.06, 0.02), (0.700, 0.49, 0.50), CORAL, "root", k=0.14),
    ellipsoid((0, 0.06, 0.80), (0.62, 0.36, 0.27), CORAL, "spine2", k=0.14),
    ellipsoid((0, -0.13, 0.38), (0.51, 0.365, 0.40), CORAL, "belly", k=0.14),
    box((0, 0, -0.30), (1.4, 1.4, 0.25), CORAL, "spine1", k=0.012, cut=True),
], voxel=0.021, tris=1900, relief=coat_relief, soft=0.09, rough=0.44)


def oilskin(p, n, base, seed=0, hem=None):
    """Old waxed cloth: sun-faded on top, grime in the lows, salt at the hems, split wax."""
    big = fbm(p, 2.6, 31 + seed)
    c = mix(tint(p, CORAL), rgb(CORAL_DEEP), step(0.50, 0.80, big) * 0.50)
    c = mix(c, rgb(CORAL_LIT), step(0.52, 0.22, big) * 0.45)
    c = mix(c, rgb("#a9654f"), step(0.25, 0.95, n[:, 2]) * 0.50)
    # Runs and drips where years of rain found the same way down.
    run = noise(np.stack([p[:, 0] * 17, p[:, 1] * 17, p[:, 2] * 2.2], 1), 1.0, 17 + seed)
    c = mix(c, rgb(CORAL_DEEP), step(0.62, 0.90, run) * step(0.75, 0.2, n[:, 2]) * 0.42)
    c = mix(c, rgb("#c08a72"), step(0.30, 0.08, run) * 0.26)
    crack = np.abs(fbm(p, 13, 7 + seed) - 0.5)
    c = mix(c, rgb("#3a141b"), step(0.017, 0.005, crack) * step(0.50, 0.70, noise(p, 3.5, 3 + seed)) * 0.25)
    rub = step(0.60, 0.74, fbm(p * np.array([1, 1, 2.0]), 8, 13 + seed))
    c = mix(c, rgb("#cf9a80"), rub * 0.34)
    if hem is not None:
        tide = hem + (fbm(p, 9, 5 + seed) - 0.5) * 0.06
        c = mix(c, rgb(CORAL_DEEP), step(0.10, 0.02, tide) * 0.45)
        c = mix(c, rgb("#d9b79a"), step(0.012, 0.0, np.abs(tide - 0.095)) * 0.55)
    return c


def stitches(d, t, half=0.0045, gap=0.028):
    """A dashed line: d is the distance from the seam, t runs along it."""
    return step(half, half * 0.5, np.abs(d)) * step(0.34, 0.26, np.abs((t / gap) % 1 - 0.5))


def coat_paint(p, n, base):
    c = oilskin(p, n, base)
    d = p[:, 0] - placket(p[:, 2])
    front = step(-0.12, -0.25, p[:, 1])
    c = mix(c, rgb(CORAL_DEEP), step(0.016, 0.002, np.abs(d - 0.006)) * front * 0.75)
    c = mix(c, rgb("#e8c79a"), stitches(d + 0.028, p[:, 2]) * front * 0.85)
    c = mix(c, rgb(CORAL_DEEP), step(0.55, 0.05, p[:, 2]) * 0.30)
    return c


def crinkle(p, n=None):
    """Waxed cloth never lies quite flat."""
    c = fbm(p * np.array([1, 1, 0.7]), 13, 3)
    return 0.5 + (np.abs(c - 0.5) - 0.10) * 2.2 + (noise(p, 90, 4) - 0.5) * 0.10


def weave(p, n=None):
    return crinkle(p) * 0.6 + 0.2 + 0.05 * np.sin(p[:, 0] * 420) * np.sin(p[:, 2] * 420)


coat.paint, coat.fine = coat_paint, crinkle


# Shoulder cape: the big round silhouette, with a scalloped storm edge.
def cape_line(p):
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.05))
    return 0.690 + 0.018 * np.cos(a * 9 + 0.5) + 0.040 * step(1.1, 0.1, np.abs(a)) - 0.030 * step(0.5, 0.05, np.abs(np.abs(a) - 1.65))


def cape_relief(p):
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.05))
    low = p[:, 2] - cape_line(p)
    roll = -0.012 * np.exp(-((low - 0.012) / 0.016) ** 2)
    folds = np.sin(a * 10 + fbm(p, 3, 8) * 5) * step(1.02, 0.74, p[:, 2]) * 0.0135
    split = 0.020 * np.exp(-((p[:, 0] - 0.055) / 0.010) ** 2) * step(-0.1, -0.3, p[:, 1])
    return roll + folds + split


cape_shapes = [
    ellipsoid((0, 0.05, 0.79), (0.66, 0.485, 0.335), CORAL, "spine2"),
] + mirror([ellipsoid((0.505, 0.05, 0.755), (0.330, 0.385, 0.300), CORAL, "shrug_l", k=0.12)])


# The cutter is everything below the storm edge.
cape = Piece("cape", cape_shapes + [Shape(lambda p: p[:, 2] - cape_line(p), CORAL, "spine2", k=0.018, cut=True)],
             voxel=0.018, tris=1600, relief=cape_relief, soft=0.12, rough=0.42)


def cape_paint(p, n, base):
    low = p[:, 2] - cape_line(p)
    c = oilskin(p, n, base, 4, low)
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.05))
    c = mix(c, rgb("#e8c79a"), stitches(low - 0.050, a * 0.70) * 0.85)
    # Shoulder seam.
    seam = np.abs(p[:, 1] - 0.03 + 0.03 * np.sin(p[:, 0] * 6)) * 1.0
    c = mix(c, rgb(CORAL_DEEP), step(0.007, 0.002, seam) * 0.55)
    c = mix(c, rgb("#5a1d20"), step(0.0, -0.35, n[:, 2]) * step(0.05, 0.0, low) * 0.7)
    return c


cape.paint, cape.fine = cape_paint, crinkle


# Turned-up collar, open at the throat.
def _collar(p):
    x, y, z = p[:, 0], (p[:, 1] - 0.045) / 0.93, p[:, 2]
    a = np.arctan2(x, -y)
    r = np.hypot(x, y)
    h = np.clip((z - 0.98) / 0.28, -0.4, 1.4)
    mid = 0.440 + 0.085 * h + 0.045 * h * h + 0.008 * np.sin(a * 7)
    top = 1.235 - 0.050 * step(1.5, 0.7, np.abs(a)) + 0.045 * step(0.86, 0.60, np.abs(a))
    wall = np.abs(r - mid) * 0.95 - 0.024
    cap = np.maximum(z - top, 0.97 - z)
    gape = (0.50 + 0.36 * h - np.abs(a)) * 0.42          # the points flare apart
    m = np.stack([wall, cap, gape], 1)
    return np.linalg.norm(np.maximum(m + 0.010, 0), axis=1) + np.minimum(m.max(1) + 0.010, 0) - 0.010


def collar_paint(p, n, base):
    out = np.stack([p[:, 0], p[:, 1] - 0.045, np.zeros(len(p))], 1)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    inside = step(0.1, -0.35, (n * out).sum(1))
    c = oilskin(p, n, base, 9)
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.045))
    cord = mix(tint(p, "#8a6238"), rgb("#4f3420"), step(-0.2, 0.7, np.sin(a * 88)))
    edge = step(0.035, 0.015, np.abs(p[:, 2] - 1.215))
    c = mix(c, rgb("#e8c79a"), stitches(p[:, 2] - 1.150, a * 0.5) * 0.6)
    return mix(c, cord, inside)


collar = Piece("collar", [Shape(_collar, CORAL, "collar")], voxel=0.015, tris=800, paint=collar_paint, fine=crinkle, rough=0.46)


# ------------------------------------------------------------------ jumper
def _wool(R, r, z0, squash=1.0):
    def fn(p):
        rho = np.hypot(p[:, 0], (p[:, 1] - 0.03) / 0.93)
        return np.hypot(rho - R, (p[:, 2] - z0) / squash) * min(squash, 1) - r
    return fn


def rib(p, k=40):
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.03))
    return np.cos(a * k + np.sin(p[:, 2] * 22) * 0.35)


def wool_relief(p):
    return -0.0075 * rib(p) + (fbm(p, 5, 3) - 0.5) * 0.012


def wool_paint(p, n, base):
    v = rib(p)
    c = mix(tint(p, CREAM), rgb(CREAM_DEEP), step(-0.15, -0.95, v) * 0.75)
    c = mix(c, rgb("#fbf0d6"), step(0.4, 1.0, v) * 0.55)
    # Cable stitches down each rib.
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.03))
    knit = np.sin(p[:, 2] * 210 + np.abs((a * 40 / (2 * math.pi)) % 1 - 0.5) * 9)
    c = mix(c, rgb(CREAM_DEEP), step(0.45, 0.95, knit) * 0.35)
    # Tea, soup and lamp oil.
    c = mix(c, rgb("#b58c55"), step(0.60, 0.78, fbm(p, 6, 21)) * 0.38)
    return mix(c, rgb("#7d6148"), step(0.045, 0.0, np.abs(p[:, 2] - 1.060)) * step(0.2, -0.2, v) * 0.25)


def wool_fine(p, n):
    a = np.arctan2(p[:, 0], -(p[:, 1] - 0.03))
    return 0.5 + 0.30 * np.sin(p[:, 2] * 210 + np.abs((a * 40 / (2 * math.pi)) % 1 - 0.5) * 9) + (fbm(p, 60, 4) - 0.5) * 0.6


jumper = Piece("jumper", [
    Shape(_wool(0.345, 0.092, 1.010), CREAM, "spine2"),
    Shape(_wool(0.320, 0.098, 1.125, 0.95), CREAM, "neck", k=0.012),
    ellipsoid((0, 0.03, 1.05), (0.30, 0.28, 0.16), CREAM, "neck", k=0.02),
], voxel=0.0155, tris=1400, relief=wool_relief, paint=wool_paint, fine=wool_fine, fuzz=0.9, rough=0.92, soft=0.03, ao=0.8)


# ------------------------------------------------------------------ head
SOCKET = E + np.array([0.004, 0.012, 0.0])


def head_relief(p):
    # A soft pad under each eye and a fold where the cheek meets the bill.
    return (fbm(p, 7, 3) - 0.5) * 0.010


head = Piece("head", [
    ellipsoid((0, 0.03, 1.500), (0.480, 0.425, 0.425), FACE, "head"),
    ellipsoid((0, -0.04, 1.330), (0.475, 0.355, 0.260), FACE, "head", k=0.12),
    ellipsoid((0, 0.03, 1.12), (0.27, 0.25, 0.22), FACE, "neck", k=0.10),
] + mirror([
    ellipsoid((0.275, -0.225, 1.315), (0.195, 0.165, 0.165), FACE, "head", k=0.07),   # cheeks
    ellipsoid((0.265, -0.300, 1.715), (0.170, 0.075, 0.052), FACE, "head", rot=(0, 8, 24), k=0.06),   # brow shelf
]) + mirror([ball(SOCKET, R_EYE + 0.022, FACE_SHADE, "head", k=0.030, cut=True)]),
    voxel=0.0175, tris=1700, relief=head_relief, fuzz=0.6, rough=0.80, soft=0.05, texel=1.35)


def head_paint(p, n, base):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    # Feather strokes comb back from the bill.
    comb = noise(np.stack([q[:, 0] * 34, p[:, 1] * 9, p[:, 2] * 24], 1), 1.0, 23)
    c = mix(tint(p, FACE), rgb(FACE_SHADE), step(0.55, 0.90, comb) * 0.40)
    c = mix(c, rgb("#fffaf0"), step(0.40, 0.12, comb) * 0.45)
    c = mix(c, rgb("#9aa3b8"), step(1.36, 1.14, p[:, 2] + (fbm(p, 9, 2) - 0.5) * 0.1) * 0.55)
    # Wind-burnt cheeks.
    r = np.linalg.norm((q - np.array([0.315, -0.330, 1.330])) * [1, 0.6, 1.15], axis=1)
    c = mix(c, rgb("#dd8a72"), step(0.150, 0.02, r + (fbm(p, 12, 5) - 0.5) * 0.05) * 0.50)
    # The ink-dark hood, with a widow's peak and a ragged edge.
    line = 0.045 - 0.52 * np.maximum(q[:, 2] - 1.60, 0) * step(0.46, 0.15, q[:, 0]) + 0.10 * step(1.45, 1.20, q[:, 2])
    edge = q[:, 1] - line + (fbm(p, 13, 8) - 0.5) * 0.10
    hood = np.maximum(step(-0.012, 0.022, edge), step(1.795, 1.835, q[:, 2] + (fbm(p, 15, 6) - 0.5) * 0.05 - 0.10 * q[:, 0]))
    dark = mix(tint(p, HOOD), rgb("#4c5a78"), step(0.55, 0.85, comb) * 0.7)
    c = mix(c, dark, hood)
    # The puffin's own greasepaint: a slate wedge over the eye and a crease behind it.
    d = q - E
    ang = np.arctan2(d[:, 2], d[:, 0])
    ring = np.hypot(d[:, 0], d[:, 2])
    wedge = step(0.215, 0.175, ring + 0.030 * np.cos((ang - 1.45) * 3.0) + (fbm(p, 16, 3) - 0.5) * 0.02) * (p[:, 1] < -0.10)
    c = mix(c, rgb("#7c89a4"), wedge * step(-0.55, 0.35, np.sin(ang)) * 0.80 * (1 - hood))
    dd, _ = along(p, [(0.365, -0.215, 1.525), (0.420, -0.130, 1.470), (0.465, -0.010, 1.375), (0.470, 0.09, 1.30)])
    c = mix(c, rgb("#5b667f"), step(0.018, 0.006, dd) * 0.80 * (1 - hood))
    c = mix(c, rgb(BRICK), step(R_EYE + 0.045, R_EYE + 0.022, np.linalg.norm(d, axis=1)) * 0.65)
    return c


def feather_fine(p, n):
    return 0.5 + (noise(np.stack([np.abs(p[:, 0]) * 70, p[:, 1] * 22, p[:, 2] * 46], 1), 1.0, 5) - 0.5) * 0.9


head.paint, head.fine = head_paint, feather_fine


def whisker(pts, w):
    P = bezier(pts, 5)
    W = np.interp(np.linspace(0, 1, 6), (0, 0.3, 0.65, 1.0), (0.75, 1.0, 0.75, 0.12)) * w
    return [cone(P[i], P[i + 1], W[i], W[i + 1], FACE, "head" if i < 1 else "chop_l", k=0.012, flat=((0.25, 1, 0.1), 0.62)) for i in range(5)]


chops = Piece("chops", mirror(
    whisker([(0.365, -0.150, 1.440), (0.480, -0.130, 1.440), (0.545, -0.080, 1.385), (0.620, -0.050, 1.400)], 0.058)
    + whisker([(0.360, -0.170, 1.365), (0.480, -0.160, 1.350), (0.545, -0.110, 1.290), (0.625, -0.080, 1.290)], 0.062)
    + whisker([(0.330, -0.190, 1.285), (0.440, -0.190, 1.260), (0.490, -0.140, 1.210), (0.560, -0.120, 1.190)], 0.054)),
    voxel=0.0135, tris=700, fuzz=0.7, rough=0.82, ao=0.5, soft=0.03,
    paint=lambda p, n, b: (lambda st: mix(mix(tint(p, FACE), rgb("#9aa3b8"), step(0.45, 0.85, st) * 0.6), rgb("#fffdf5"), step(0.48, 0.60, np.abs(p[:, 0])) * 0.6))(
        noise(np.stack([np.abs(p[:, 0]) * 8, p[:, 1] * 40, p[:, 2] * 60], 1), 1.0, 13)))

# ------------------------------------------------------------------ bill
UPPER = [(-0.28, 1.600), (-0.42, 1.648), (-0.56, 1.645), (-0.70, 1.595), (-0.83, 1.500), (-0.925, 1.375), (-0.975, 1.245), (-0.972, 1.150),
         (-0.940, 1.160), (-0.87, 1.196), (-0.76, 1.226), (-0.62, 1.238), (-0.48, 1.230), (-0.28, 1.190)]
LOWER = [(-0.28, 1.225), (-0.48, 1.268), (-0.62, 1.274), (-0.75, 1.258), (-0.860, 1.208), (-0.820, 1.122), (-0.71, 1.060), (-0.56, 1.028), (-0.42, 1.040), (-0.28, 1.08)]


def bill_r(p):
    """Bands ring the corner of the mouth, as they grow on a real bill."""
    return np.hypot(-p[:, 1] - 0.29, (p[:, 2] - 1.255) * 0.92)


def bill_relief(p):
    r = bill_r(p)
    g = np.zeros(len(p))
    for at, w, h in ((0.372, 0.026, -0.0105), (0.462, 0.011, 0.0085), (0.545, 0.011, 0.0085), (0.622, 0.010, 0.0060)):
        g += h * np.exp(-((r - at) / w) ** 2)
    return g


def bill_paint(p, n, base):
    r = bill_r(p) + (fbm(p, 9, 3) - 0.5) * 0.010
    c = mix(tint(p, SLATE), rgb("#33435f"), step(0.24, 0.06, r) * 0.7)
    c = mix(c, rgb("#7f95b5"), step(0.30, 0.345, r) * 0.45)
    red = mix(tint(p, BRICK), rgb("#dd6a3a"), step(0.55, 0.40, r) * 0.55)
    red = mix(red, rgb("#8c2a1f"), step(0.60, 0.70, r) * 0.65)
    c = mix(c, red, step(0.395, 0.405, r))
    c = mix(c, rgb(OCHRE), step(0.034, 0.027, np.abs(r - 0.372)))
    c = mix(c, rgb("#fbd583"), step(0.012, 0.004, np.abs(r - 0.368)) * 0.6)
    for at in (0.462, 0.545, 0.622):
        c = mix(c, rgb("#701d18"), step(0.015, 0.006, np.abs(r - at)) * 0.85)
        c = mix(c, rgb("#f0a457"), step(0.007, 0.003, np.abs(r - at - 0.017)) * 0.65)
    # Old scratches along the bill.
    sc = noise(p * np.array([30, 6, 60]), 1.0, 12)
    c = mix(c, c * 0.72, step(0.80, 0.92, sc) * 0.6)
    c = mix(c, rgb("#1b2030"), step(0.013, 0.006, np.hypot((p[:, 1] + 0.475) * 0.35, p[:, 2] - 1.335 - (p[:, 1] + 0.475) * 0.25)) * 0.9)
    # Inside the mouth.
    c = mix(c, rgb("#4a1a1c"), step(0.016, 0.004, np.abs(p[:, 2] - np.interp(-p[:, 1], [0.28, 0.48, 0.62, 0.76, 0.87], [1.208, 1.250, 1.257, 1.243, 1.206]))) * step(-0.93, -0.88, p[:, 1]) * 0.65)
    flat = step(-0.45, -0.80, n[:, 2]) * step(1.30, 1.27, p[:, 2]) * step(-0.90, -0.86, p[:, 1]) * step(0.80, 0.62, np.abs(p[:, 0]) / w_up(p[:, 1], p[:, 2]))
    return mix(c, rgb(MAW), flat)


def lower_paint(p, n, base):
    c = bill_paint(p, n * np.array([1, 1, 0]), base)
    top = step(0.45, 0.80, n[:, 2]) * step(1.17, 1.19, p[:, 2]) * step(0.84, 0.66, np.abs(p[:, 0]) / w_lo(p[:, 1], p[:, 2]))
    return mix(c * 0.94, rgb(MAW), top)


w_up = lambda y, z: np.interp(-y, (0.30, 0.45, 0.70, 0.97), (0.212, 0.200, 0.138, 0.055)) * np.interp(z, (1.20, 1.45, 1.65), (1.03, 0.92, 0.62))
w_lo = lambda y, z: np.interp(-y, (0.30, 0.45, 0.70, 0.87), (0.196, 0.182, 0.120, 0.055)) * np.interp(z, (1.03, 1.25), (0.72, 1.0))
bill = Piece("bill", [inflate(UPPER, w_up, 0.150, SLATE, "beak_u")], voxel=0.0130, tris=1300, relief=bill_relief, paint=bill_paint,
             rough=0.26, texel=1.45, ao=0.6)
jaw = Piece("jaw", [inflate(LOWER, w_lo, 0.075, SLATE, "beak_l")], voxel=0.0125, tris=600, relief=bill_relief, paint=lower_paint,
            rough=0.28, texel=1.35, ao=0.45)
mouth = Piece("mouth", [ellipsoid((0, -0.385, 1.235), (0.160, 0.085, 0.130), MAW, "head"),
                        ellipsoid((0, -0.60, 1.262), (0.078, 0.190, 0.026), TONGUE, "beak_l", k=0.01)],
              voxel=0.014, tris=220, rough=0.30, ao=0.3)


def gape_relief(p):
    return 0.0042 * np.sin(np.arctan2(p[:, 2] - 1.245, np.abs(p[:, 0]) - 0.15) * 8)


gape = Piece("gape", mirror([ellipsoid((0.182, -0.424, 1.242), (0.027, 0.066, 0.056), "#c98a3c", "head", rot=(0, 0, 26))]),
             voxel=0.0115, tris=240, relief=gape_relief, rough=0.45, ao=0.5,
             paint=lambda p, n, b: mix(b, rgb("#9a4a26"), step(0.35, -0.7, np.sin(np.arctan2(p[:, 2] - 1.245, np.abs(p[:, 0]) - 0.15) * 8)) * 0.65))

# ------------------------------------------------------------------ eyes and lids
GAZE = unit([-0.02, -1.0, -0.03])


def eye_paint(p, n, base):
    s = np.sign(p[:, 0])
    d = p - np.stack([s * E[0], np.full(len(p), E[1]), np.full(len(p), E[2])], 1)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
    a = np.degrees(np.arccos(np.clip(d[:, 0] * GAZE[0] * s + d[:, 1] * GAZE[1] + d[:, 2] * GAZE[2], -1, 1)))
    c = mix(tint(p, "#f7f0df"), rgb("#c9b9a6"), step(52, 85, a) * 0.8)
    c = mix(c, rgb("#b8604a"), step(0.62, 0.85, noise(p, 60, 4)) * step(50, 75, a) * 0.35)
    ray_ = noise(np.stack([np.arctan2(d[:, 2], d[:, 0]) * 9, a * 0.03, a * 0], 1), 1.0, 9)
    iris = mix(tint(p, "#7a3d17"), rgb("#e39a3c"), step(0.15, -0.75, d[:, 2] / np.sin(np.radians(44))) * 0.9 + (ray_ - 0.5) * 0.35)
    c = mix(c, iris, step(43.5, 41.5, a))
    c = mix(c, rgb("#1c0f12"), step(3.6, 2.0, np.abs(a - 42.0)) * 0.95)
    return mix(c, rgb("#0b0810"), step(29.5, 27.5, a))


eyes = Piece("eyes", mirror([ball(E, R_EYE, "#f7f0df", "eye_l")]), voxel=0.0135, tris=640, paint=eye_paint, rough=0.06, ao=0.12, texel=1.7)
# Fixed catch lights: they stay put while the eye turns beneath them.
glint = Piece("glint", mirror([ball((0.40, 0, 0), 0.001, "#ffffff", "spark_l")]), voxel=0.006, tris=200, rough=0.1, ao=0.0, lamp=0.5, texel=0.6)
glint.shapes = []
for s in (-1, 1):
    c_ = E * [s, 1, 1]
    for off, r in (((-0.36, -0.80, 0.48), 0.030), ((0.34, -0.90, -0.30), 0.013)):
        u = unit(off)
        glint.shapes.append(ellipsoid(c_ + u * (R_EYE - 0.001), (r, 0.006, r), "#ffffff", "spark_l" if s > 0 else "spark_r",
                                      rot=(math.degrees(math.asin(-u[2])) * 1.0, 0, math.degrees(math.atan2(u[0], -u[1]))), k=0.001))

OPEN, LOW_OPEN = 47.0, -54.0         # lid edge heights in degrees with the eye open


def _lid(rad, edge, upper):
    a = math.radians(edge)
    nrm = np.array([0, math.sin(a), math.cos(a)]) * (1 if upper else -1)
    shape = [ball(E, rad, "#7886a2", "lid_l" if upper else "lidlow_l")]
    shape.append(Shape(lambda p: (p - E) @ nrm, "#7886a2", shape[0].bone, k=0.007, cut=True))
    return shape


def lid_paint(upper):
    edge = math.radians(OPEN if upper else LOW_OPEN)
    nrm = np.array([0, math.sin(edge), math.cos(edge)]) * (1 if upper else -1)

    def fn(p, n, base):
        d = p - np.stack([np.sign(p[:, 0]) * E[0], np.full(len(p), E[1]), np.full(len(p), E[2])], 1)
        h = d @ nrm
        c = mix(tint(p, "#75829f" if upper else "#a9b0c0"), rgb("#4e5a76"), step(0.45, 0.8, fbm(p, 14, 5)) * 0.55)
        c = mix(c, rgb("#9fabc4"), step(0.030, 0.055, h) * step(0.085, 0.060, h) * 0.5)
        c = mix(c, rgb(BRICK), step(0.026, 0.018, h))
        return mix(c, rgb("#2a1118"), step(0.0085, 0.004, h) * 0.9)
    return fn


lids = Piece("lids", mirror(_lid(R_EYE + 0.0165, OPEN, True)), voxel=0.0115, tris=560, paint=lid_paint(True), rough=0.55, ao=0.10)
lidlow = Piece("lidlow", mirror(_lid(R_EYE + 0.0115, LOW_OPEN, False)), voxel=0.0115, tris=420, paint=lid_paint(False), rough=0.6, ao=0.10)

# ------------------------------------------------------------------ brows
BROW = [(0.120, -0.425, 1.735), (0.250, -0.470, 1.805), (0.395, -0.385, 1.805), (0.570, -0.200, 1.720)]


def clump(pts, w, n=7):
    P = bezier(pts, n)
    W = np.interp(np.linspace(0, 1, n + 1), (0, 0.30, 0.62, 1.0), (0.55, 1.0, 0.86, 0.16)) * w
    return [cone(P[i], P[i + 1], W[i], W[i + 1], DOWN, "brow_l" if i < n * 0.6 else "browtip_l", k=0.010, flat=((0.15, 0.9, 0.35), 0.68)) for i in range(n)]


brows = Piece("brows", mirror(
    clump(BROW, 0.054)
    + clump([(0.150, -0.435, 1.765), (0.265, -0.460, 1.850), (0.385, -0.385, 1.875), (0.520, -0.240, 1.835)], 0.040, 6)
    + clump([(0.155, -0.430, 1.715), (0.280, -0.440, 1.750), (0.400, -0.355, 1.730), (0.525, -0.210, 1.630)], 0.034, 6)),
    voxel=0.0125, tris=950, fuzz=0.7, rough=0.78, soft=0.03, ao=0.45, texel=1.2)


def brow_paint(p, n, base):
    d, t = along(p, bezier(BROW, 8))
    t = t / 8
    strand = noise(np.stack([np.abs(p[:, 0]) * 8, p[:, 1] * 50, p[:, 2] * 62], 1), 1.0, 3)
    c = mix(tint(p, "#3b475f"), rgb("#8fa0ba"), step(0.35, 0.75, strand) * 0.85)
    grey = step(0.05, 0.52, t + (strand - 0.5) * 0.55)
    return mix(c, mix(tint(p, "#cdd5df"), rgb("#f7f6f0"), step(0.4, 0.75, strand)), grey * 0.95)


brows.paint = brow_paint
brows.fine = lambda p, n: noise(np.stack([np.abs(p[:, 0]) * 14, p[:, 1] * 80, p[:, 2] * 100], 1), 1.0, 3)

# ------------------------------------------------------------------ hat
HC = np.array([0, 0.045, 1.800])


def _hat_polar(p):
    q = p - HC
    return np.arctan2(q[:, 0], -q[:, 1]), np.hypot(q[:, 0], q[:, 1] / 0.95), q[:, 2]


def _brim_curve(a):
    c = np.cos(a)
    flip = step(0.22, 0.90, c)
    back = step(0.2, -0.9, c)
    reach = (0.680 + 0.125 * back + 0.014 * np.sin(a * 5 + 1)) * (1 - flip) + (0.545 + 0.006 * np.cos(a * 11)) * flip
    slope = (-0.12 - 0.62 * back + 0.05 * np.sin(a * 3 + 0.6)) * (1 - flip) + 1.75 * flip
    return reach, slope, flip


def _brim_height(x, y):
    a, rho = np.arctan2(x, -y), np.hypot(x, y / 0.95)
    t = np.maximum(rho - 0.415, 0)
    return _brim_curve(a)[1] * t * t / (t + 0.018)


def _brim(p):
    """A sheet over the XY plane; its thickness is measured square to the sheet."""
    q, e = p - HC, 0.004
    a, rho, z = _hat_polar(p)
    zb = _brim_height(q[:, 0], q[:, 1])
    gx = (_brim_height(q[:, 0] + e, q[:, 1]) - _brim_height(q[:, 0] - e, q[:, 1])) / (2 * e)
    gy = (_brim_height(q[:, 0], q[:, 1] + e) - _brim_height(q[:, 0], q[:, 1] - e)) / (2 * e)
    k = np.sqrt(1 + np.minimum(gx * gx + gy * gy, 9.0))
    reach = _brim_curve(a)[0]
    # Measure the rim along the sheet, or a steep brim ends in slivers.
    g = (gx * q[:, 0] + gy * q[:, 1]) / np.maximum(rho, 0.05)
    rho = rho + (z - zb) * g / (1 + g * g)
    thick = 0.0175 + 0.0095 * np.exp(-((reach - rho) * k / 0.030) ** 2)
    m = np.stack([np.abs(z - zb) / k - thick, (rho - reach) * k, 0.37 - rho], 1)
    return np.linalg.norm(np.maximum(m + 0.014, 0), axis=1) + np.minimum(m.max(1) + 0.014, 0) - 0.014


def hat_relief(p):
    a, rho, z = _hat_polar(p)
    up = step(0.03, 0.10, z) * step(0.475, 0.450, rho)
    gore = 0.007 * np.exp(-((((a / (2 * math.pi) * 6) % 1) - 0.5) / 0.045) ** 2) * step(0.02, 0.12, rho)
    dent = 0.016 * np.exp(-(((p[:, 0] - 0.16) / 0.13) ** 2 + ((p[:, 1] + 0.10) / 0.16) ** 2 + ((p[:, 2] - 2.12) / 0.10) ** 2))
    return (gore + (fbm(p, 4.2, 6) - 0.5) * 0.030) * up + dent


hat = Piece("hat", [
    ellipsoid((0, 0.05, 1.835), (0.445, 0.425, 0.360), NAVY, "hat"),
    ellipsoid((-0.05, 0.07, 2.02), (0.30, 0.29, 0.185), NAVY, "hat", k=0.10),
    box((0, 0, 1.50), (1.2, 1.2, 0.30), NAVY, "hat", k=0.012, cut=True),
    ellipsoid((0, 0.05, 1.815), (0.405, 0.385, 0.315), LINING, "hat", k=0.012, cut=True),
    Shape(_brim, NAVY, "hat", k=0.018),
], voxel=0.0150, tris=2700, relief=hat_relief, rough=0.50, texel=1.05)


def hat_paint(p, n, base):
    a, rho, z = _hat_polar(p)
    reach, slope, flip = _brim_curve(a)
    big = fbm(p, 3.0, 41)
    c = mix(tint(p, NAVY), rgb(NAVY_DEEP), step(0.55, 0.80, big) * 0.55)
    c = mix(c, rgb(NAVY_LIT), step(0.48, 0.20, big) * 0.50)
    c = mix(c, rgb("#7f9cc4"), step(0.60, 0.80, fbm(p, 9, 44)) * 0.38)
    crack = np.abs(fbm(p, 13, 47) - 0.5)
    c = mix(c, rgb("#9fb6d4"), step(0.016, 0.005, crack) * step(0.48, 0.60, noise(p, 4, 9)) * 0.45)
    s = ((a / (2 * math.pi) * 6) % 1) - 0.5
    dome = step(0.05, 0.10, z) * step(0.47, 0.44, rho)
    c = mix(c, rgb(NAVY_DEEP), step(0.030, 0.012, np.abs(s)) * dome * 0.8)
    for side in (-0.075, 0.075):
        c = mix(c, rgb("#c7b48d"), stitches((s - side) * 0.42, z, 0.0045, 0.030) * dome * step(0.10, 0.2, rho) * 0.75)
    # The brim shows its paler lining where it turns up, and underneath.
    zb = slope * np.maximum(rho - 0.415, 0)
    under = step(0.0, -0.35, n[:, 2]) * step(0.36, 0.40, rho)
    lining = mix(tint(p, LINING), rgb("#90a7c1"), step(0.40, 0.70, fbm(p, 8, 51)) * 0.6)
    lining = mix(lining, rgb("#3f5678"), step(0.0, 0.9, np.sin((p[:, 0] + p[:, 2]) * 95)) * 0.22 + step(0.0, 0.9, np.sin((p[:, 0] - p[:, 2]) * 95)) * 0.22)
    c = mix(c, lining, np.maximum(under, step(0.02, -0.02, z) * step(0.40, 0.37, rho)))
    edge = (reach - rho) * np.sqrt(1 + slope ** 2)
    c = mix(c, rgb("#d9c79d"), stitches(edge - 0.040, a * 0.6, 0.0045, 0.030) * step(0.44, 0.47, rho) * 0.8)
    c = mix(c, rgb("#aebfd6"), step(0.014, 0.002, edge) * step(0.44, 0.47, rho) * 0.55)
    # A sailcloth patch, sewn by someone in a hurry.
    u, v = p[:, 0] - 0.265, p[:, 2] - 2.03
    u, v = u * 0.94 + v * 0.34, v * 0.94 - u * 0.34
    m = np.maximum(np.abs(u) / 0.075, np.abs(v) / 0.062) + (fbm(p, 20, 2) - 0.5) * 0.10
    on = (p[:, 1] < 0.03)
    c = mix(c, mix(tint(p, "#b9a171"), rgb("#8b744c"), step(0.4, 0.7, fbm(p, 24, 8)) * 0.6), step(1.0, 0.95, m) * on)
    c = mix(c, rgb("#1a2136"), stitches((m - 1.0) * 0.07, np.arctan2(v, u) * 0.07, 0.010, 0.024) * on * 0.9)
    return c


hat.paint, hat.fine = hat_paint, weave


def rope(p):
    a, rho, z = _hat_polar(p)
    return 0.005 * np.sin(a * 46 + (z - 0.045) * 60)


cord = Piece("cord", [Shape(lambda p: (lambda a, rho, z: np.hypot(rho - 0.437 - 0.02 * np.exp(-(z / 0.05) ** 2) * 0, z - 0.048 - 0.02 * step(0.3, 0.9, np.cos(a))) - 0.021)(*_hat_polar(p)), "#cdb27c", "hat")],
             voxel=0.0125, tris=420, relief=rope, rough=0.75, ao=0.8,
             paint=lambda p, n, b: (lambda a, rho, z: mix(b, rgb("#7a5a30"), step(-0.1, -0.9, np.sin(a * 46 + (z - 0.045) * 60)) * 0.8))(*_hat_polar(p)))

# The lamp badge: a small brass lantern on a rayed plate. Its pane is really lit.
BADGE = np.array([0, -0.478, 1.905])
B_ROT = (17, 0, 0)
BM = _rot(B_ROT)


def badge_at(x, y, z):
    return BADGE + BM @ np.array([x, y, z])


def badge_relief(p):
    q = (p - BADGE) @ BM
    a, r = np.arctan2(q[:, 2], q[:, 0]), np.hypot(q[:, 0], q[:, 2])
    return -0.0045 * np.cos(a * 16) * step(0.050, 0.062, r) * step(-0.012, -0.020, -np.abs(q[:, 1]) * 0 + q[:, 1])


badge = Piece("badge", [
    Shape(lambda p: (lambda q: np.maximum(np.hypot(q[:, 0], q[:, 2]) - 0.104 - 0.007 * np.cos(np.arctan2(q[:, 2], q[:, 0]) * 8), np.abs(q[:, 1]) - 0.016))((p - BADGE) @ BM), BRASS, "hat"),
    torus(badge_at(0, -0.018, 0), 0.080, 0.009, BRASS, "hat", rot=(90 + B_ROT[0], 0, 0), k=0.008),
    box(badge_at(0, -0.034, -0.046), (0.040, 0.020, 0.009), BRASS, "hat", rot=B_ROT, r=0.004, k=0.004),
    box(badge_at(0, -0.034, 0.030), (0.037, 0.020, 0.007), BRASS, "hat", rot=B_ROT, r=0.004, k=0.004),
    cone(badge_at(0, -0.032, 0.034), badge_at(0, -0.032, 0.066), 0.032, 0.007, BRASS, "hat", k=0.004),
] + [box(badge_at(x, -0.036, -0.008), (0.0050, 0.017, 0.040), BRASS, "hat", rot=B_ROT, r=0.002, k=0.003) for x in (-0.032, 0.032)],
    voxel=0.0072, tris=700, metal=1.0, rough=0.30, ao=0.7, texel=1.4,
    paint=lambda p, n, b: mix(mix(b, rgb(BRASS_DEEP), step(0.55, 0.80, fbm(p, 16, 3)) * 0.6), rgb("#f3d58d"), step(0.5, 0.25, fbm(p, 11, 5)) * 0.35))
pane = Piece("pane", [ellipsoid(badge_at(0, -0.034, -0.008), (0.028, 0.020, 0.036), "#ffd98a", "hat", rot=B_ROT)], voxel=0.0075, tris=90,
             lamp=1.0, rough=0.2, ao=0.0)

# Under the hat, where he hopes nobody looks.
tuft = Piece("tuft", tube([(0.00, 0.02, 1.89), (-0.02, 0.02, 2.00), (0.05, -0.02, 2.10)], (0.034, 0.030, 0.006), HOOD, "tuft", n=5, flat=((0, 1, 0), 0.6))
             + tube([(0.03, 0.05, 1.89), (0.09, 0.06, 1.98), (0.17, 0.03, 2.02)], (0.030, 0.026, 0.006), HOOD, "tuft", n=5, flat=((0, 1, 0), 0.6))
             + tube([(-0.03, 0.05, 1.89), (-0.09, 0.07, 1.97), (-0.12, 0.06, 2.05)], (0.028, 0.022, 0.006), HOOD, "tuft", n=5, flat=((0, 1, 0), 0.6)),
             voxel=0.0115, tris=240, fuzz=0.6, rough=0.75, ao=0.2,
             paint=lambda p, n, b: mix(b, rgb("#6b7ba0"), step(1.96, 2.08, p[:, 2]) * 0.8))


# ------------------------------------------------------------------ sleeves
ARM = [SH, EL, WR]


def sleeve_relief(p):
    d, t = along(p, ARM)
    elbow = np.exp(-((t - 1.0) / 0.42) ** 2)
    cuff = np.exp(-((t - 1.80) / 0.22) ** 2)
    ring = np.sin(t * 26 + fbm(p, 4, 6) * 5)
    return ring * (0.004 + elbow * 0.0135 + cuff * 0.0085) + (fbm(p, 5, 2) - 0.5) * 0.018


CUFF = WR - unit(WR - EL) * 0.055
sleeves = Piece("sleeves", mirror([
    cone(SH, EL, 0.225, 0.172, CORAL, "wing1_l"),
    cone(EL, WR - unit(WR - EL) * 0.03, 0.170, 0.140, CORAL, "wing2_l", k=0.03),
    cone(CUFF - unit(WR - EL) * 0.045, CUFF + unit(WR - EL) * 0.045, 0.172, 0.184, CORAL_LIT, "wing2_l", k=0.008),
]) + mirror([
    # Hollow the cuff so the wing grows out of it.
    cone(CUFF + unit(WR - EL) * 0.13, CUFF + unit(WR - EL) * 0.30, 0.144, 0.22, CORAL_DEEP, "wing2_l", k=0.012, cut=True),
]), voxel=0.0185, tris=1900, relief=sleeve_relief, soft=0.075, rough=0.43)


def sleeve_paint(p, n, base):
    d, t = along(p, ARM)
    c = oilskin(p, n, base, 14)
    w = unit(WR - EL)
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    s = (q - CUFF) @ w
    cuff = step(-0.105, -0.095, s) * (t > 1.3)
    c = mix(c, mix(tint(p, "#752c2a"), rgb(CORAL_LIT), step(0.5, 0.75, fbm(p, 8, 19)) * 0.5), cuff * 0.8)
    c = mix(c, rgb(CORAL_DEEP), step(0.012, 0.004, np.abs(s + 0.104)) * (t > 1.3) * 0.8)
    ang = np.arctan2((q - CUFF) @ np.cross(w, [0, 0, 1.0]), q[:, 2] - CUFF[2])
    c = mix(c, rgb("#e8c79a"), stitches(s + 0.075, ang * 0.15) * (t > 1.3) * 0.85)
    # Elbow patch.
    e = np.linalg.norm((q - EL - np.array([0.10, 0.10, -0.06])) * [1, 1, 0.9], axis=1) + (fbm(p, 14, 2) - 0.5) * 0.02
    c = mix(c, mix(tint(p, "#7a4a2c"), rgb("#a9774a"), step(0.4, 0.7, fbm(p, 12, 28)) * 0.7), step(0.128, 0.122, e))
    c = mix(c, rgb("#e8c79a"), step(0.006, 0.003, np.abs(e - 0.114)) * step(0.3, 0.2, np.abs((np.arctan2(q[:, 2] - EL[2], q[:, 1] - EL[1]) * 5) % 1 - 0.5)) * 0.8)
    return mix(c, mix(tint(p, "#8a6238"), rgb("#5c3a22"), step(-0.2, 0.7, np.sin(ang * 26))), step(0.156, 0.146, d) * step(-0.02, 0.0, s) * (t > 1.3))


sleeves.paint, sleeves.fine = sleeve_paint, crinkle


# ------------------------------------------------------------------ hands
def quill_finger(i):
    n, w = 7, 0.056 * BIG
    W = np.interp(np.linspace(0, 1, n + 1), (0, 0.25, 0.60, 0.88, 1.0), (0.80, 1.0, 1.0, 0.72, 0.30)) * w
    droop = lambda t: HAND_N * (0.030 * t * t)
    return [cone(finger(i, k / n) + droop(k / n), finger(i, (k + 1) / n) + droop((k + 1) / n), W[k], W[k + 1], DOWN,
                 ("wing3_l" if k < 1 else "fing%d_l" % i) if k < 4 else "fend%d_l" % i, k=0.012, flat=(HAND_N, 0.44)) for k in range(n)]


hands = Piece("hands", mirror(
    [cone(WR - HAND_D * 0.12, hand(0.02, 0), 0.134, 0.130, DOWN, "wing2_l", k=0.02),
     ellipsoid(hand(0.115, 0.0), (0.108 * BIG, 0.150 * BIG, 0.066 * BIG), DOWN, "wing3_l",
               rot=tuple(math.degrees(a) for a in Matrix(np.stack([HAND_S, HAND_D, HAND_N], 1).tolist()).to_euler("XYZ")), k=0.05)]
    + quill_finger(0) + quill_finger(1) + quill_finger(2)
    + [cone(THUMB[0], THUMB[1], 0.060, 0.053, DOWN, "thumb_l", k=0.03, flat=(HAND_N, 0.6)),
       cone(THUMB[1], THUMB[2], 0.053, 0.022, DOWN, "thumb_l", k=0.012, flat=(HAND_N, 0.6))]),
    voxel=0.0150, tris=2300, soft=0.035, fuzz=0.45, rough=0.62, ao=0.6, texel=1.1)


def hand_paint(p, n, base):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    v = q - WR
    d, s = v @ HAND_D, v @ HAND_S
    best, ti, si = np.full(len(p), 9.0), np.zeros(len(p)), np.zeros(len(p))
    for i in range(3):
        a, b = finger(i, 0), finger(i, 1)
        ab = b - a
        t = (q - a) @ ab / (ab @ ab)
        off = q - a - np.clip(t, 0, 1)[:, None] * ab
        r = np.linalg.norm(off - (off @ HAND_N)[:, None] * HAND_N, axis=1)
        m = r < best
        best, ti, si = np.where(m, r, best), np.where(m, t, ti), np.where(m, off @ np.cross(HAND_N, unit(ab)), si)
    c = mix(tint(p, DOWN), rgb(QUILL), step(0.45, 0.85, noise(np.stack([d * 60, s * 60, p[:, 2] * 0], 1), 1.0, 7)) * 0.6)
    long = step(0.02, 0.15, ti)
    barb = np.sin(ti * 62 - np.abs(si) * 120 + fbm(p, 9, 6) * 2)
    c = mix(c, rgb(QUILL), step(0.0, 0.9, barb) * long * 0.65)
    c = mix(c, rgb(TIP), step(0.62, 1.0, ti + (fbm(p, 14, 4) - 0.5) * 0.18) * 0.80)
    c = mix(c, rgb("#c3cddd"), step(0.0075, 0.003, np.abs(si)) * long * 0.7)
    # Short covert feathers over the back of the hand.
    row = np.sin(d * 95 + np.abs(np.sin(s * 60)) * 1.6)
    c = mix(c, rgb("#5d6d8b"), step(0.55, 0.95, row) * step(0.30, 0.10, d) * step(-0.02, 0.05, d) * 0.6)
    pale = step(0.15, 0.6, n @ HAND_N * np.where(p[:, 0] > 0, 1, 1))
    return mix(c, rgb("#6f7e99"), pale * 0.35)


hands.paint = hand_paint
hands.fine = lambda p, n: 0.5 + (noise(np.stack([p[:, 0] * 80, p[:, 1] * 24, p[:, 2] * 60], 1), 1.0, 5) - 0.5) * 0.8

# ------------------------------------------------------------------ brass and cord on the coat
def on_coat(piece, x, z, off):
    return np.array([x, front_y(piece, x, z) - off, z])


def _toggles():
    metal, line = [], []
    for z in TOGGLES:
        y = front_y(coat, 0.03, z) - 0.012
        tilt = 0.010 * math.sin(z * 40)
        metal += [cone((-0.050, y, z - tilt), (0.105, y - 0.002, z + tilt), 0.024, 0.024, BRASS, "belly", k=0.004),
                  torus((-0.050, y, z - tilt), 0.024, 0.007, BRASS, "belly", rot=(0, 90, 0), k=0.004),
                  torus((0.105, y, z + tilt), 0.024, 0.007, BRASS, "belly", rot=(0, 90, 0), k=0.004)]
        for s in (-1, 1):
            for dz in (-1, 1):
                pts = [on_coat(coat, 0.028 + s * 0.235 * t, z + dz * (0.014 + 0.016 * math.sin(t * math.pi * 0.85)), 0.009) for t in np.linspace(0.08, 1, 6)]
                line += [cone(pts[i], pts[i + 1], 0.0135, 0.0135, "#d8c08c", "belly", k=0.004) for i in range(5)]
            line.append(ellipsoid(on_coat(coat, 0.028 + s * 0.245, z, 0.004), (0.034, 0.015, 0.034), "#d8c08c", "belly", k=0.01))
    return metal, line


_metal, _line = _toggles()
MEDAL = on_coat(cape, -0.310, 0.785, 0.008)
RIB = on_coat(cape, -0.310, 0.880, 0.000)
fittings = Piece("fittings", _metal + [
    Shape(lambda p: np.maximum(np.hypot(p[:, 0] - MEDAL[0], p[:, 2] - MEDAL[2]) - 0.066 - 0.007 * np.cos(np.arctan2(p[:, 2] - MEDAL[2], p[:, 0] - MEDAL[0]) * 10),
                               np.abs(p[:, 1] - MEDAL[1]) - 0.014), BRASS, "spine2"),
    ellipsoid(MEDAL + [0, -0.012, 0], (0.040, 0.014, 0.040), "#f0cf8a", "spine2", k=0.006),
] + mirror([ellipsoid(CUFF + _rot((0, 0, 0)) @ np.array([0.130, 0.0, 0.128]), (0.032, 0.030, 0.030), BRASS, "wing2_l", k=0.004)]),
    voxel=0.0095, tris=850, metal=1.0, rough=0.28, ao=0.7,
    paint=lambda p, n, b: mix(mix(b, rgb(BRASS_DEEP), step(0.55, 0.80, fbm(p, 16, 3)) * 0.65), rgb("#f3d58d"), step(0.5, 0.25, fbm(p, 11, 5)) * 0.35))
trim = Piece("trim", _line + [box(RIB, (0.042, 0.016, 0.060), "#2c4a7c", "spine2", rot=(-38, 0, 0), r=0.006, k=0.004)], voxel=0.0100, tris=950, rough=0.75, ao=0.8,
             paint=lambda p, n, b: np.where((np.abs(p[:, 0] - RIB[0]) < 0.05)[:, None] & (p[:, 2] > 0.70)[:, None],
                                            mix(tint(p, "#2c4a7c"), rgb("#efe2c2"), step(0.013, 0.010, np.abs(p[:, 0] - RIB[0]))),
                                            mix(b, rgb("#8c6f3f"), step(0.1, 0.9, np.sin((p[:, 0] + p[:, 2]) * 260)) * 0.6)))

parts = [coat, cape, collar, jumper, head, bill, jaw, mouth, gape, eyes, glint, lids, lidlow, brows, hat, cord, badge, pane, tuft, sleeves, hands, fittings, trim, chops]


# ------------------------------------------------------------------ build
class Keeper(Creature):
    def _chunk(self):
        """Vertex colour carries material tags instead of shards: R metal, G fuzz, B lamp."""
        me = self.ob.data
        me.validate(clean_customdata=False)
        part_of = np.zeros(len(me.polygons), np.int32)
        me.attributes["part"].data.foreach_get("value", part_of)
        att = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        tags = np.array([[*(float(t) for t in p.tags), 1.0] for p in self.parts])
        att.data.foreach_set("color", np.repeat(tags[part_of], 3, axis=0).ravel())
        me.color_attributes.active_color = att
        me.color_attributes.render_color_index = 0
        self._density(part_of)
        self._normals(part_of)

    def _density(self, part_of):
        """Give the face more texture than the coat, then pack again."""
        me = self.ob.data
        uv = np.zeros(len(me.loops) * 2)
        me.uv_layers.active.data.foreach_get("uv", uv)
        k = np.repeat(np.array([p.texel for p in self.parts])[part_of], 3)
        uv = uv.reshape(-1, 2) * k[:, None]
        me.uv_layers.active.data.foreach_set("uv", uv.ravel())
        bpy.context.view_layer.objects.active = self.ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, margin=0.0035, scale=True)
        bpy.ops.object.mode_set(mode="OBJECT")

    def _normals(self, part_of):
        """Shade from the sculpted field, not from the thinned mesh."""
        me = self.ob.data
        P = np.array([v.co[:] for v in me.vertices])
        own = np.zeros(len(P), np.int32)
        for p in me.polygons:
            for v in p.vertices:
                own[v] = part_of[p.index]
        N = np.zeros_like(P)
        for i, part in enumerate(self.parts):
            m = own == i
            if m.any():
                N[m] = part.grad(P[m], 0.009)
        me.normals_split_custom_set_from_vertices([tuple(n) for n in N])

    def _shade(self, part, p, n):
        c, m = super()._shade(part, p, n)
        h = part.fine(p, n) if part.fine else np.full(len(p), 0.5)
        m[:, 2] = np.clip(h, 0, 1)
        return c, m


def turnaround(cr, path, views, px=520, clip=None, t=0.0, fov=34.0):
    """Quick look from the player's side. views: [(yaw, aim_z, distance)]."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.view_settings.view_transform = "Standard"
    for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.05, 0.07, 0.13, 1)
    bg.inputs[1].default_value = 2.2
    for rot, e, col in (((44, 0, -62), 3.4, (1, 0.86, 0.68)), ((60, 0, 142), 1.6, (0.55, 0.75, 1))):
        l = bpy.data.lights.new("l", "SUN")
        l.energy, l.color, l.angle = e, col, 0.1
        o = bpy.data.objects.new("l", l)
        o.rotation_euler = [math.radians(a) for a in rot]
        bpy.context.collection.objects.link(o)
    cam = bpy.data.cameras.new("c")
    cam.angle = math.radians(fov)
    co = bpy.data.objects.new("c", cam)
    bpy.context.collection.objects.link(co)
    sc.camera = co
    if clip:
        cr.rig.animation_data.action = cr.clips[clip][0]
        ts = t if isinstance(t, (list, tuple)) else [t]
    else:
        ts = [0]
    sheet = np.zeros((px * len(views), px * len(ts), 4), np.float32)
    for r, (yaw, z, dist) in enumerate(views):
        a = math.radians(yaw)
        co.location = (math.sin(a) * dist, -math.cos(a) * dist, z + dist * 0.03)
        co.rotation_euler = (math.radians(90 - 1.7), 0, a)
        for c, tt in enumerate(ts):
            sc.frame_set(int(tt * kit.FPS + 1e-6), subframe=(tt * kit.FPS + 1e-6) % 1)
            sc.render.filepath = path + ".tmp.png"
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(path + ".tmp.png")
            b = np.zeros(px * px * 4, np.float32)
            im.pixels.foreach_get(b)
            bpy.data.images.remove(im)
            y = (len(views) - 1 - r) * px
            sheet[y:y + px, c * px:(c + 1) * px] = b.reshape(px, px, 4)
    os.remove(path + ".tmp.png")
    if len(views) == 4 and len(ts) == 1:       # two by two reads better
        q = [sheet[(3 - i) * px:(4 - i) * px] for i in range(4)]
        sheet = np.concatenate([np.concatenate([q[2], q[3]], 1), np.concatenate([q[0], q[1]], 1)], 0)
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    if clip:
        cr.rig.animation_data.action = None


# ------------------------------------------------------------------ motion
# Poses are written as plain channels (degrees and model units) and sampled at 50 fps.
# Wings are placed by their tips, so a slap lands where it should whatever the body does.
kit.FPS = 50
DT = 1.0 / kit.FPS
ORDER = list(bones)
HEADS = {b: np.array(v[0], float) for b, v in bones.items()}
PARENT = {b: v[2] for b, v in bones.items()}
TIP_LEN = float(np.linalg.norm(finger(1, 1.0) - WR))
SIDE = {"l": np.array([1.0, 1, 1]), "r": np.array([-1.0, 1, 1])}

BASE = dict(lean=5, sway=0, twist=0, lift=0, push=0, chest=0, shrug_l=0, shrug_r=0, crane=0, jut=0, nod=5, turn=0, tip=0, jaw=0, bill=0,
            brow_l=0, brow_r=0, frown_l=4, frown_r=4, droop=0, lid_l=.27, lid_r=.27, slant=4, low_l=.10, low_r=.10, gx=0, gy=0, eye=1,
            hat_z=0, hat_y=0, hat_p=-3, hat_r=4, hat_t=0, collar=0, puff=0, curl_l=16, curl_r=10, fan_l=0, fan_r=0, thumb_l=0, thumb_r=0,
            tap0=0, tap1=0, tap2=0, tuft=.55, bush=1, sink=0, card_p=0, card_r=0)


def rx(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def frame(u, n):
    """Orthonormal frame with u first and n as near as it can be."""
    u = unit(u)
    n = unit(np.asarray(n, float) - u * (np.asarray(n, float) @ u))
    return np.stack([u, n, np.cross(u, n)], 1)


def halfway(a, b, t):
    return np.array(Matrix(a.tolist()).to_quaternion().slerp(Matrix(b.tolist()).to_quaternion(), t).to_matrix())


def curve(keys, T, loop):
    """Monotone cubic through the keys: eases at every extreme and never overshoots."""
    k = sorted(keys)
    t = np.array([a for a, _ in k], float)
    v = np.array([b for _, b in k], float)
    if len(t) == 1:
        return np.full(len(T), v[0])
    if loop:
        L = loop
        if t[-1] < L:
            t, v = np.append(t, t[0] + L), np.append(v, v[0])
        t = np.concatenate([t[:-1] - L, t, t[1:] + L])
        v = np.concatenate([v[:-1], v, v[1:]])
    h = np.diff(t)
    d = np.diff(v) / h
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = np.clip(np.searchsorted(t, T, side="right") - 1, 0, len(t) - 2)
    u = np.clip((T - t[i]) / h[i], 0, 1)
    return ((1 + 2 * u) * (1 - u) ** 2 * v[i] + u * (1 - u) ** 2 * h[i] * m[i] + u * u * (3 - 2 * u) * v[i + 1] + u * u * (u - 1) * h[i] * m[i + 1])


def follow(x, freq, damp, loop):
    """A damped spring chasing x; returns how far it trails."""
    n = len(x)
    src = np.concatenate([x[:-1], x[:-1], x]) if loop else x
    w = 2 * math.pi * freq
    y, v, out = src[0], 0.0, []
    for s in src:
        for _ in range(4):
            v += (w * w * (s - y) - 2 * damp * w * v) * DT / 4
            y += v * DT / 4
        out.append(y - s)
    out = np.array(out[-n:])
    if not loop:
        out *= step(1.0, 0.72, np.linspace(0, 1, n))
    return out


class Wing:
    """Key: (time, space, tip, fingers point, palm faces, elbow leans, ease, arc)."""

    def __init__(self, side, keys, loop):
        self.side, self.keys, self.loop = side, sorted(keys, key=lambda k: k[0]), loop
        if loop and self.keys[-1][0] < loop:
            self.keys.append((loop,) + tuple(self.keys[0][1:]))

    @staticmethod
    def place(key, D):
        sp, tip, d, palm, pole = key[1:6]
        M = D[sp]
        R = M[:3, :3]
        R = R / np.linalg.norm(R, axis=0)
        return M[:3, :3] @ np.array(tip, float) + M[:3, 3], R @ unit(d), R @ unit(palm), np.array(pole, float)

    def at(self, t, D):
        K = self.keys
        i = 0
        while i < len(K) - 2 and t >= K[i + 1][0] - 1e-9:
            i += 1
        if len(K) == 1:
            return self.place(K[0], D)
        a, b = K[i], K[i + 1]
        u = min(max((t - a[0]) / (b[0] - a[0]), 0), 1)
        ease = b[6] if len(b) > 6 else "s"
        u = {"s": u * u * (3 - 2 * u), "in": u ** 1.9, "out": 1 - (1 - u) ** 2.4, "lin": u}[ease]
        A, B = self.place(a, D), self.place(b, D)
        out = [p * (1 - u) + q * u for p, q in zip(A, B)]
        if len(b) > 7:
            out[0] = out[0] + np.array(b[7], float) * math.sin(math.pi * u)
        return out


R_REST = ("root", (-0.36, -0.76, 0.292), (0.62, -0.80, -0.03), (0.05, 0, -1), (-1, 0.7, 0.1))
L_REST = ("root", (0.62, -0.70, 1.02), (-0.16, -0.34, 0.92), (-0.42, 0.88, 0.22), (0.7, 0.45, -1.0))


def solve(ch, k, D, wings, t):
    """All bone transforms for one frame. D maps a bone to its 4x4 deform matrix."""
    c = {n: v[k] for n, v in ch.items()}
    local = {}

    def put(b, R=None, l=(0, 0, 0), s=(1, 1, 1)):
        R = np.eye(3) if R is None else R
        P = D[PARENT[b]] if PARENT[b] else np.eye(4)
        h = HEADS[b]
        A = R @ np.diag(s)
        M = np.eye(4)
        M[:3, :3] = A
        M[:3, 3] = h + np.array(l, float) - A @ h
        D[b] = P @ M
        local[b] = (R, np.array(l, float), np.array(s, float))

    put("root", None, (0, c["push"], c["lift"]))
    body = rz(c["twist"]) @ rx(c["lean"]) @ ry(c["sway"])
    put("spine1", halfway(np.eye(3), body, 0.45))
    p = c["puff"]
    put("belly", None, (0, c["_belly_y"], c["_belly_z"]), (1 + p * 0.7, 1 + p, 1 + p * 0.6))
    put("spine2", halfway(np.eye(3), body, 0.55) @ rx(c["chest"]))
    S2 = D["spine2"][:3, :3]
    put("collar", rx(c["_collar"]), (0, 0, c["collar"]))
    want = rz(c["turn"]) @ rx(c["nod"]) @ ry(c["tip"])
    local_head = S2.T @ want
    put("neck", halfway(np.eye(3), local_head, 0.45), S2.T @ np.array([0, -c["jut"], c["crane"]]))
    put("head", D["neck"][:3, :3].T @ want)
    put("beak_u", rx(-c["bill"]))
    put("beak_l", rx(c["jaw"]))
    put("hat", rz(c["hat_t"]) @ rx(c["hat_p"] + c["_hat_p"]) @ ry(c["hat_r"] + c["_hat_r"]), (0, c["hat_y"], max(c["hat_z"] + c["_hat_z"], min(c["hat_z"], -0.004))), (1 + 0.09 * c["sink"],) * 3)
    put("tuft", rx(c["_tuft"]), s=(1, 1, max(c["tuft"], 0.3)))
    for e, s in (("l", 1), ("r", -1)):
        # Under a pulled-down hat the eyes tuck back, or they would show through it.
        back, size = (0, 0.15 * c["sink"], 0), (c["eye"] * (1 - 0.25 * c["sink"]),) * 3
        put("eye_" + e, rz(c["gx"]) @ rx(-c["gy"]), back, size)
        put("spark_" + e, None, back, (max(c["eye"] * (1 - c["sink"]), 0.02),) * 3)
        put("lid_" + e, ry(-s * c["slant"]) @ rx(88 * c["lid_" + e] + (0.35 * -c["gy"])), back, size)
        put("lidlow_" + e, rx(-78 * c["low_" + e]), back, size)
        put("brow_" + e, ry(-s * c["frown_" + e]), (0, -0.25 * max(c["brow_" + e], 0) + 0.30 * (1 - c["bush"]), c["brow_" + e]), (c["bush"],) * 3)
        put("browtip_" + e, ry(s * (c["droop"] + c["_brow"])))
        put("chop_" + e, ry(s * c["_brow"] * 1.4) @ rz(c["_chop"]))
    for e, s in (("l", 1), ("r", -1)):
        m = SIDE[e]
        w1, w2, w3 = "wing1_" + e, "wing2_" + e, "wing3_" + e
        tip, d, palm, pole = wings[e].at(t, D)
        wrist = tip - unit(d) * TIP_LEN
        l1, l2 = np.linalg.norm(HEADS[w2] - HEADS[w1]), np.linalg.norm(HEADS[w3] - HEADS[w2])
        raise_ = c["shrug_" + e]
        for _ in range(3):       # the shoulder rides up with the arm
            put("shrug_" + e, ry(-s * raise_))
            sh = (D["shrug_" + e] @ np.append(HEADS[w1], 1))[:3]
            v = wrist - sh
            L = np.clip(np.linalg.norm(v), 0.18, (l1 + l2) * 0.995)
            u = unit(v)
            q = unit(pole - u * (pole @ u))
            x = (L * L + l1 * l1 - l2 * l2) / (2 * L)
            el = sh + u * x + q * math.sqrt(max(l1 * l1 - x * x, 0))
            up = math.degrees(math.asin(np.clip(unit(el - sh)[2], -1, 1)))
            raise_ = c["shrug_" + e] + 0.34 * max(0, up + 25)
        hinge0 = np.cross(HEADS[w2] - HEADS[w1], HEADS[w3] - HEADS[w2])
        hinge = np.cross(el - sh, sh + u * L - el)
        g1 = frame(el - sh, hinge) @ frame(HEADS[w2] - HEADS[w1], hinge0).T
        g2 = frame(sh + u * L - el, hinge) @ frame(HEADS[w3] - HEADS[w2], hinge0).T
        # Mirrored rest frames need mirrored handedness, which frame() already gives.
        g3 = frame(d, palm) @ frame(HAND_D * m, HAND_N * m).T
        put(w1, D["shrug_" + e][:3, :3].T @ g1)
        put(w2, D[w1][:3, :3].T @ g2)
        put(w3, D[w2][:3, :3].T @ g3)
        side_axis = np.cross(HAND_N * m, HAND_D * m)

        def bend(a):          # curl toward the palm
            return np.array(Matrix.Rotation(math.radians(a), 3, Vector(-side_axis)))

        def spread(a):
            return np.array(Matrix.Rotation(math.radians(a), 3, Vector(HAND_N * m)))
        for i in range(3):
            lift = c["tap%d" % i] if e == "r" else 0
            z = c["fan_" + e] * (i - 1) * s
            cu = c["curl_" + e]
            put("fing%d_%s" % (i, e), spread(z) @ bend(cu * 0.6 - lift))
            put("fend%d_%s" % (i, e), bend(cu - lift * 0.3))
        put("thumb_" + e, bend(c["thumb_" + e]))
        c["_miss_" + e] = float(np.linalg.norm((D[w3] @ np.append(HEADS[w3], 1))[:3] - wrist))
    put("cards", rx(c["card_p"]) @ ry(c["card_r"] + c["_cards"]))
    for b in ("pinch", "tip_l", "tip_r", "face"):
        put(b)
    return local, c


def perform(cr, name, length, keys, right, left, loop=False, base=None):
    """keys: [(time, {channel: value})]. Channels left out keep their base value."""
    T = np.arange(int(round(length * kit.FPS)) + 1) * DT
    lp = length if loop else 0
    b0 = {**BASE, **(base or {})}
    tracks = {}
    for t, k in keys:
        for n, v in k.items():
            both_ = [n + "_l", n + "_r"] if n + "_l" in b0 else [n]
            for q in both_:
                if q not in b0:
                    raise RuntimeError("clip %s: no channel %s" % (name, q))
                tracks.setdefault(q, []).append((t, v))
    ch = {}
    for n, v in b0.items():
        k = tracks.get(n, [(0.0, v)])
        if min(a for a, _ in k) > 0:
            k = [(0.0, v)] + k
        ch[n] = curve(k, T, lp)
    zero = np.zeros(len(T))
    for n in ("_belly_y", "_belly_z", "_collar", "_hat_p", "_hat_r", "_hat_z", "_tuft", "_brow", "_chop", "_cards"):
        ch[n] = zero
    wings = {"r": Wing("r", right, lp), "l": Wing("l", left, lp)}
    # First pass: where the head and chest go. Second: what trails behind them.
    D = {}
    hz, bz, pitch, roll, yaw, by, lx = ([] for _ in range(7))
    for i, t in enumerate(T):
        solve(ch, i, D, wings, t)
        p = (D["head"] @ np.array([0, 0.05, 1.80, 1]))[:3]
        q = (D["spine2"] @ np.array([0, -0.40, 0.60, 1]))[:3]
        hz.append(p[2]); bz.append(q[2]); by.append(q[1])
        lx.append((D["wing3_l"] @ np.append(HEADS["cards"], 1))[0])
    hz, bz, by, lx = map(np.array, (hz, bz, by, lx))
    ch["_hat_z"] = np.clip(follow(hz, 3.2, 0.30, loop) * 0.85, -0.006, 0.20)
    ch["_hat_p"] = np.clip(follow(ch["nod"], 3.4, 0.28, loop) * 0.40, -14, 14)
    ch["_hat_r"] = np.clip(follow(ch["tip"] + ch["sway"] * 0.3, 3.0, 0.28, loop) * 0.45 + follow(ch["turn"], 3.0, 0.3, loop) * 0.10, -12, 12)
    ch["_brow"] = np.clip(follow(hz, 4.2, 0.22, loop) * -170 + follow(ch["brow_l"], 4.0, 0.25, loop) * -200, -26, 26)
    ch["_chop"] = np.clip(follow(ch["turn"], 4.0, 0.25, loop) * 0.7, -22, 22)
    ch["_belly_z"] = np.clip(follow(bz, 2.8, 0.24, loop) * 0.55, -0.045, 0.045)
    ch["_belly_y"] = np.clip(follow(by, 3.0, 0.30, loop) * 0.35, -0.035, 0.030)
    ch["_collar"] = np.clip(follow(ch["lean"] + ch["nod"] * 0.3, 4.0, 0.3, loop) * 0.35, -9, 9)
    ch["_tuft"] = np.clip(follow(hz, 5.0, 0.12, loop) * -260 + follow(ch["nod"], 4.5, 0.12, loop) * 1.2, -45, 45)
    ch["_cards"] = np.clip(follow(lx, 3.6, 0.28, loop) * 60, -14, 14)
    data = {b: np.zeros((len(T), 10)) for b in ORDER}
    miss = np.zeros((len(T), 2))
    for i, t in enumerate(T):
        local, c = solve(ch, i, D, wings, t)
        miss[i] = c["_miss_r"], c["_miss_l"]
        for b, (R, l, s) in local.items():
            Rr = REST_R[b]
            q = Matrix((Rr.T @ R @ Rr).tolist()).to_quaternion()
            o = data[b]
            q = np.array(q[:])
            if i and q @ o[i - 1, :4] < 0:
                q = -q
            o[i, :4], o[i, 4:7] = q, Rr.T @ l
            # Scale axes: every scaled bone is aligned or uniform enough to map by nearest axis.
            o[i, 7:10] = [s[int(np.abs(Rr[:, a]).argmax())] for a in range(3)]
    act = bpy.data.actions.new(name)
    cr.rig.animation_data_create()
    cr.rig.animation_data.action = act
    for b in ORDER:
        pb = cr.rig.pose.bones[b]
        for prop in ("rotation_quaternion", "location", "scale"):
            pb.keyframe_insert(prop, frame=0)
    F = T * kit.FPS
    for fc in act.layers[0].strips[0].channelbags[0].fcurves:
        b = fc.data_path.split('"')[1]
        col = {"rotation_quaternion": 0, "location": 4, "scale": 7}[fc.data_path.rsplit(".", 1)[1]] + fc.array_index
        v = data[b][:, col]
        if np.ptp(v) < 1e-6:
            F_, v = F[[0, -1]], v[[0, -1]]
        else:
            F_ = F
        fc.keyframe_points.add(len(F_) - 1)
        co = np.zeros((len(F_), 2))
        co[:, 0], co[:, 1] = F_, v
        fc.keyframe_points.foreach_set("co", co.ravel())
        fc.keyframe_points.foreach_set("interpolation", np.full(len(F_), 1, np.int32))     # linear between samples
        fc.update()
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, length * kit.FPS
    act.use_fake_user = True
    cr.clips[name] = (act, length, loop)
    cr.rig.animation_data.action = None
    if miss.max() > 0.01:
        k = miss.argmax(0)
        print("  %s: wing out of reach, right %.3f at %.2f, left %.3f at %.2f" % (name, miss[k[0], 0], T[k[0]], miss[k[1], 1], T[k[1]]))
    return data


def animate(cr):
    global REST_R
    REST_R = {b: np.array(m) for b, m in cr.rest.items()}
    P = lambda name, length, keys, right, left=None, **kw: perform(cr, name, length, keys, right, left or [(0,) + L_REST], **kw)
    r0, l0 = (0.0,) + R_REST, (0.0,) + L_REST
    end = lambda t, rest: (t,) + rest
    blink = lambda t, open_=.27: [(t, {"lid": open_}), (t + .07, {"lid": 1.0, "low": .28}), (t + .10, {"lid": 1.0}), (t + .22, {"lid": open_, "low": .10})]

    # Waiting, with the patience of a man who believes he is winning.
    P("idle", 4.0, [
        (0.0, dict(puff=0, lift=0, gx=0, gy=0, turn=0, nod=5, tip=0, brow=0, lean=5, crane=0, sway=0)),
        (1.0, dict(puff=.045, lift=.012, crane=.012)), (2.0, dict(puff=0, lift=0, crane=0)), (3.0, dict(puff=.045, lift=.012, crane=.012)),
        # Eyes lead, the great bill follows.
        (0.80, dict(gx=0, gy=0)), (0.98, dict(gx=24, gy=-20)), (0.90, dict(turn=0, nod=5, tip=0, brow_l=0, frown_l=4)),
        (1.35, dict(turn=21, nod=15, tip=-6, brow_l=.030, frown_l=-7)), (1.50, dict(gx=16, gy=-16)), (1.75, dict(gx=24, gy=-14)), (2.05, dict(gx=12, gy=-18)),
        (2.15, dict(turn=20, nod=15, tip=-5, brow_l=.026, frown_l=-5, brow_r=-.004)), (2.30, dict(gx=12, gy=-16)), (2.48, dict(gx=-10, gy=2)),
        (2.70, dict(turn=-3, nod=4, tip=2, brow_l=0, frown_l=4, brow_r=.012)), (2.85, dict(gx=0, gy=0)), (3.4, dict(turn=0, nod=5, tip=0, brow_r=0)),
        # Three feathers drum on the table edge.
        *[(t, {f: v}) for n, f in enumerate(("tap2", "tap1", "tap0")) for o in (2.95, 3.33) for t, v in ((o + n * .07, 0), (o + .07 + n * .07, 24), (o + .14 + n * .07, 0))],
        *blink(0.86), *blink(2.42), *blink(3.62)], [r0], loop=True)

    TAP, AWAY = (-0.115, -0.900, 1.300), (-0.225, -0.985, 1.235)
    chin = lambda t, p, e="s": (t, "head", p, (0.60, -0.40, 0.70), (0.74, 0.52, -0.35), (-1, 0.1, -0.75), e)
    P("think", 3.2, [
        (0.0, dict(twist=8, lean=17, nod=17, turn=-13, tip=7, gx=-14, gy=-15, brow_l=.040, brow_r=-.018, frown_l=-9, frown_r=15, slant=6, puff=0, crane=0)),
        (0.62, dict(gx=-16, gy=-16)), (0.80, dict(gx=2, gy=-20)), (1.0, dict(turn=0, nod=20, tip=4, lean=18)), (1.35, dict(gx=3, gy=-19)), (1.55, dict(gx=19, gy=-15)),
        (1.60, dict(brow_l=.040, brow_r=-.018)), (1.75, dict(turn=11, nod=17, tip=-4, twist=16)), (2.72, dict(twist=14)), (1.95, dict(brow_l=-.014, brow_r=.040, frown_l=14, frown_r=-9)),
        (2.35, dict(gx=20, gy=-15)), (2.62, dict(gx=-4, gy=-2)), (2.72, dict(turn=8, brow_l=-.010, brow_r=.036)), (2.95, dict(gx=-14, gy=-14)),
        (0.8, dict(puff=.04, crane=.010)), (1.6, dict(puff=0, crane=0)), (2.4, dict(puff=.04, crane=.010)),
        *blink(0.66), *blink(2.52)],
        [chin(0.0, AWAY), chin(0.30, AWAY), chin(0.40, TAP, "in"), chin(0.56, AWAY), chin(0.68, TAP, "in"), chin(0.90, AWAY),
         chin(1.80, AWAY), chin(1.90, TAP, "in"), chin(2.06, AWAY), chin(2.18, TAP, "in"), chin(2.34, AWAY)],
        [(0.0, "root", (0.62, -0.78, 0.94), (-0.14, -0.42, 0.90), (-0.42, 0.86, 0.28), (0.7, 0.45, -1.0))],
        loop=True, base=dict(curl_r=26, thumb_r=20, fan_r=-5, low=.18))

    # The slap. Contact is exactly 0.42 s after the start.
    SLAP = (0.0, -1.44, 0.226)
    P("place", 1.0, [
        (0.0, dict(lean=5, nod=5, twist=0, gx=0, gy=0, brow=0, frown=4, jaw=0, curl_r=10, fan_r=0, chest=0, lift=0, hat_z=0, slant=4, lid=.27, low=.10, crane=0, turn=0, thumb_r=0, sway=0)),
        (0.12, dict(gy=-22)), (0.20, dict(lean=-9, chest=-6, twist=-20, nod=2, brow=.045, frown=-4, lift=.03, crane=.04, curl_r=30, thumb_r=34, lid=.05, jaw=11, sway=-6)),
        (0.25, dict(lean=-10, twist=-21)), (0.40, dict(jaw=13)), (0.42, dict(curl_r=4, fan_r=9, thumb_r=6, twist=27, crane=-.02)),
        (0.44, dict(lean=33, chest=6, nod=27, brow=-.030, frown=19, lid=.38, low=.30, slant=12, lift=-.012, jaw=0, sway=5)),
        (0.50, dict(lean=31.5, nod=30, lift=0)), (0.60, dict(lean=32, twist=27, nod=26, gy=-16, frown=17, fan_r=7, chest=5)),
        (0.68, dict(gy=6, brow=-.02, curl_r=4)), (0.86, dict(lid=.42, brow_l=.03)), (0.94, dict(lean=6, nod=4)),
        (1.0, dict(lean=5, nod=5, twist=0, gx=0, gy=0, brow=0, frown=4, jaw=0, curl_r=10, fan_r=0, chest=0, lift=0, slant=4, lid=.27, low=.10, crane=0, turn=0, thumb_r=0, sway=0))],
        [r0, (0.21, "root", (-0.80, -0.36, 1.86), (0.10, -0.12, 0.99), (0.15, -0.95, -0.15), (-1, 0.3, 0.1), "out", (-0.16, -0.10, 0)),
         (0.25, "root", (-0.79, -0.33, 1.89), (0.10, -0.06, 0.99), (0.15, -0.95, -0.10), (-1, 0.3, 0.1), "s"),
         (0.42, "root", SLAP, (0.30, -0.95, -0.07), (0, 0, -1), (-1, 0.4, 0.55), "in", (0, -0.24, 0.16)),
         (0.60, "root", SLAP, (0.30, -0.95, -0.07), (0, 0, -1), (-1, 0.4, 0.55), "lin"),
         (0.72, "root", (-0.12, -1.20, 0.42), (0.45, -0.88, 0.10), (0.05, 0.1, -1), (-1, 0.4, 0.4), "in"), (1.0,) + R_REST + ("out",)],
        [l0, (0.22, "root", (0.62, -0.56, 1.12), (-0.18, -0.10, 0.97), (-0.42, 0.90, 0.05), (1, 0.45, -0.55)),
         (0.46, "root", (0.66, -0.72, 0.86), (-0.05, -0.45, 0.88), (-0.42, 0.85, 0.30), (1, 0.45, -0.55)), (0.62, "root", (0.66, -0.72, 0.86), (-0.05, -0.45, 0.88), (-0.42, 0.85, 0.30), (1, 0.45, -0.55)), (1.0,) + L_REST])

    # Pleased with himself: breath in, bill up, a rub of the medal, brows working one at a time.
    MED = (-0.255, -0.455, 0.800)
    rub = lambda t, dx, dz=0.0: (t, "spine2", (MED[0] + dx, MED[1], MED[2] + dz), (0.93, -0.22, 0.28), (0.15, 0.95, -0.2), (-1, 0.25, -0.35))
    P("smug", 1.6, [
        (0.0, dict(lean=5, chest=0, nod=5, tip=0, turn=0, puff=0, crane=0, lid=.27, low=.10, gy=0, brow=0, frown=4, slant=4, lift=0, shrug=0, bill=0, curl_r=10, hat_p=-3)),
        (0.12, dict(lean=9, nod=10, puff=-.02)),
        (0.42, dict(lean=-9, chest=-9, nod=-15, tip=7, turn=9, puff=.14, crane=.045, lid=.55, low=.34, gy=-13, lift=.03, shrug=7, frown=-2, slant=-3, curl_r=22, hat_p=-6)),
        (0.46, dict(brow_l=.052, brow_r=-.004)), (0.66, dict(brow_l=-.004, brow_r=.052)), (0.86, dict(brow_l=.052, brow_r=-.004)), (1.06, dict(brow_l=0, brow_r=.050)), (1.22, dict(brow_l=.02, brow_r=.02)),
        (1.18, dict(lean=-8, chest=-8, nod=-13, tip=7, turn=9, puff=.12, crane=.04, lid=.52, low=.34, gy=-13, lift=.025, shrug=6, frown=-2, slant=-3, curl_r=22, hat_p=-6)),
        (1.6, dict(lean=5, chest=0, nod=5, tip=0, turn=0, puff=0, crane=0, lid=.27, low=.10, gy=0, brow=0, frown=4, slant=4, lift=0, shrug=0, curl_r=10, hat_p=-3))],
        [r0, (0.38,) + rub(0, 0)[1:] + ("s", (-0.18, -0.16, 0.05)), rub(0.55, .05, .02), rub(0.70, -.04, -.02), rub(0.85, .05, .02), rub(1.0, -.04, -.02), rub(1.15, .02), (1.6,) + R_REST + ("s", (-0.16, -0.14, 0.05))],
        [l0, (0.44, "root", (0.78, -0.52, 1.06), (0.10, -0.16, 0.95), (-0.50, 0.85, 0.05), (1, 0.45, -0.45)), (1.18, "root", (0.78, -0.52, 1.06), (0.10, -0.16, 0.95), (-0.50, 0.85, 0.05), (1, 0.45, -0.45)), (1.6,) + L_REST])

    # Head thrown back, shoulders going, one wing hammering the table.
    beats = [0.30, 0.50, 0.70, 0.90, 1.09]
    up_, dn_ = lambda t, k=1: (t, "root", (-0.74, -0.70, 0.30 + 0.46 * k), (0.52, -0.80, 0.30), (0.05, -0.1, -1), (-1, 0.6, 0.25), "out"), lambda t: (t, "root", (-0.42, -0.78, 0.285), (0.60, -0.80, -0.03), (0.05, 0, -1), (-1, 0.6, 0.25), "in")
    P("laugh", 1.6, [
        (0.0, dict(lean=5, chest=0, nod=5, tip=0, turn=0, jaw=0, bill=0, lid=.27, low=.10, brow=0, frown=4, slant=4, crane=0, lift=0, shrug=0, puff=0, curl_r=10, gy=0)),
        (0.14, dict(lean=12, nod=15, jaw=4, lift=-.02, puff=.05, shrug=6)),
        (0.30, dict(lean=-14, chest=-7, nod=-27, tip=12, turn=30, jaw=40, bill=12, lid=.52, low=.86, brow=.050, frown=-12, slant=-8, crane=.03)),
        *[(t, dict(lift=-.022, shrug=0, puff=.02)) for t in beats], *[(t + .09, dict(lift=.040, shrug=19, puff=.10)) for t in beats[:-1]],
        (0.40, dict(jaw=28)), (0.70, dict(nod=-23, tip=-3, turn=36, jaw=40, lean=-10)), (0.60, dict(jaw=28)), (0.50, dict(jaw=40)), (0.80, dict(jaw=26)), (0.90, dict(jaw=37, nod=-26, tip=11, turn=28, lean=-13)), (1.09, dict(jaw=26, nod=-14, tip=0, turn=18, bill=9, lid=.52, low=.80, lean=-3)),
        (1.28, dict(jaw=9, brow=.02, lid=.40, low=.45, shrug=8, bill=2)),
        (1.6, dict(lean=5, chest=0, nod=5, tip=0, turn=0, jaw=0, bill=0, lid=.27, low=.10, brow=0, frown=4, slant=4, crane=0, lift=0, shrug=0, puff=0, curl_r=10))],
        [r0, up_(0.21, 1.2), dn_(0.30), up_(0.41), dn_(0.50), up_(0.61), dn_(0.70), up_(0.81), dn_(0.90), up_(1.0, .7), dn_(1.09), (1.6,) + R_REST],
        [l0, (0.30, "root", (0.98, -0.58, 1.02), (0.30, -0.26, 0.91), (-0.54, 0.82, 0.05), (1, 0.45, -0.45)), (1.05, "root", (0.98, -0.58, 1.02), (0.30, -0.26, 0.91), (-0.54, 0.82, 0.05), (1, 0.45, -0.45)), (1.6,) + L_REST])

    # Everything he owns leaves the ground.
    P("shock", 1.3, [
        (0.0, dict(lean=5, nod=5, chest=0, jaw=0, bill=0, lid=.27, low=.10, brow=0, frown=4, slant=4, eye=1, crane=0, lift=0, hat_z=0, hat_p=-3, hat_r=4, tuft=.55, gy=0, curl=12, fan=0, shrug=0, push=0, droop=0)),
        (0.07, dict(lean=11, nod=12, lift=-.03, lid=.45, brow=-.02, crane=-.03)),
        (0.17, dict(lid=-.18, low=-.05, eye=1.09, brow=.125, frown=-16, slant=-6, jaw=44, bill=9, curl=-8, fan=15, droop=-14)),
        (0.20, dict(lean=-22, chest=-7, nod=-9, crane=.085, lift=.09, push=.05, shrug=10)), (0.17, dict(hat_z=.05)), (0.31, dict(hat_z=.30, hat_p=-17, hat_r=-7, tuft=1.35)),
        (0.34, dict(lift=.02, gy=-6)), (0.47, dict(hat_z=.015, hat_p=5, hat_r=9)), (0.53, dict(hat_z=.055, hat_p=0)), (0.60, dict(hat_z=.0, hat_p=2, hat_r=8, tuft=.55)),
        (0.62, dict(jaw=37, lean=-18, lift=0, crane=.07)), (0.76, dict(jaw=39, lean=-18, nod=-8, brow=.110, lid=-.15, eye=1.07, chest=-6, fan=13, curl=-6)),
        (0.82, dict(lid=-.15)), (0.90, dict(lid=1.0)), (0.97, dict(lid=.10)),
        (1.3, dict(lean=5, nod=5, chest=0, jaw=0, bill=0, lid=.27, low=.10, brow=0, frown=4, slant=4, eye=1, crane=0, lift=0, hat_z=0, hat_p=-3, hat_r=4, tuft=.55, gy=0, curl_l=16, curl_r=10, fan=0, shrug=0, push=0, droop=0))],
        [r0, (0.07,) + R_REST, (0.21, "root", (-1.30, -0.36, 1.50), (-0.52, -0.22, 0.83), (0.25, -0.93, -0.10), (-0.8, 0.5, -0.8), "out"),
         (0.31, "root", (-1.26, -0.38, 1.44), (-0.48, -0.26, 0.83), (0.25, -0.93, -0.10), (-0.8, 0.5, -0.8)), (0.76, "root", (-1.25, -0.38, 1.44), (-0.48, -0.26, 0.83), (0.25, -0.93, -0.10), (-0.8, 0.5, -0.8)), (1.3,) + R_REST],
        [l0, (0.07,) + L_REST, (0.21, "root", (1.20, -0.42, 1.42), (0.40, -0.20, 0.88), (-0.55, 0.80, 0.0), (0.8, 0.5, -0.8), "out"),
         (0.76, "root", (1.16, -0.44, 1.38), (0.38, -0.22, 0.88), (-0.55, 0.80, 0.0), (0.8, 0.5, -0.8)), (1.3,) + L_REST])

    # Sinks into his collar and mutters, one eye on you.
    ARMX = ("spine2", (0.180, -0.565, 0.560), (0.95, -0.24, 0.16), (0.10, 0.97, 0.1), (-1, -0.05, -0.65))
    P("grumble", 1.6, [
        (0.0, dict(lean=5, nod=5, turn=0, tip=0, crane=0, shrug=0, collar=0, gx=0, gy=0, lid=.27, low=.10, slant=4, brow=0, frown=4, jaw=0, puff=0, curl_r=10, chest=0, lift=0, hat_p=-3)),
        (0.12, dict(crane=.03, lean=2, puff=.06)),
        (0.42, dict(lean=13, chest=5, nod=14, turn=-27, tip=-7, crane=-.150, shrug=21, collar=.085, gx=27, gy=5, lid=.50, low=.30, slant=15, brow=-.030, frown=23, puff=0, curl_r=18, lift=-.03, hat_p=3)),
        *[(0.46 + i * .10, dict(jaw=[1, 8, 2, 6, 1, 9, 3, 6, 1][i])) for i in range(9)],
        *[(0.50 + i * .10, dict(tip=[-7, -5, -8, -5, -7, -5, -8, -6][i])) for i in range(8)],
        (1.22, dict(lean=13, chest=5, nod=15, turn=-25, crane=-.150, shrug=21, collar=.085, gx=26, gy=5, lid=.50, low=.30, slant=15, brow=-.030, frown=23, curl_r=18, lift=-.03, hat_p=3)),
        (1.6, dict(lean=5, nod=5, turn=0, tip=0, crane=0, shrug=0, collar=0, gx=0, gy=0, lid=.27, low=.10, slant=4, brow=0, frown=4, jaw=0, curl_r=10, chest=0, lift=0, hat_p=-3))],
        [r0, (0.40,) + ARMX + ("s", (-0.10, -0.12, 0.05)), (1.22,) + ARMX, (1.6,) + R_REST + ("s", (-0.10, -0.12, 0.05))],
        [l0, (0.42, "root", (0.40, -0.62, 0.86), (-0.52, -0.24, 0.80), (-0.35, 0.92, 0.05), (1, 0.4, -0.7)), (1.22, "root", (0.40, -0.62, 0.86), (-0.52, -0.24, 0.80), (-0.35, 0.92, 0.05), (1, 0.4, -0.7)), (1.6,) + L_REST])

    # One keeper to another: hat off, head down.
    BRIM = ("hat", (-0.525, -0.330, 1.850), (0.46, -0.10, 0.88), (0.80, 0.45, -0.30), (-1, 0.0, -0.30))
    P("nod", 1.1, [
        (0.0, dict(lean=5, nod=5, hat_z=0, hat_y=0, hat_p=-3, hat_r=4, lid=.27, low=.10, brow=0, frown=4, slant=4, tuft=.55, curl_r=10, thumb_r=0, crane=0, gy=0, tip=0)),
        (0.24, dict(lean=2, nod=0, crane=.02, curl_r=10, hat_z=0, hat_p=-3, hat_r=4, tuft=.55, tip=3)),
        (0.33, dict(curl_r=34, thumb_r=40, hat_z=.01, shrug_r=4)), (0.50, dict(shrug_r=15, hat_z=.205, hat_y=-.10, hat_p=17, hat_r=11, tuft=1.45, brow=.035, frown=-9)),
        (0.56, dict(lean=17, nod=28, lid=.88, low=.25, slant=-4, crane=0, tip=5)), (0.68, dict(shrug_r=15, hat_z=.195, hat_y=-.10, hat_p=16, hat_r=10, tuft=1.30, lean=17, nod=28, lid=.88, brow=.035, frown=-9)),
        (0.84, dict(shrug_r=3, hat_z=0, hat_y=0, hat_p=1, hat_r=3, tuft=.55, curl_r=30, thumb_r=36, lid=.30)), (0.90, dict(nod=8, lean=6)),
        (1.1, dict(lean=5, nod=5, hat_p=-3, hat_r=4, lid=.27, low=.10, brow=0, frown=4, slant=4, curl_r=10, thumb_r=0, tip=0, shrug_r=0))],
        [r0, (0.27,) + BRIM + ("s", (-0.22, -0.14, 0)), (0.86,) + BRIM, (1.1,) + R_REST + ("s", (-0.22, -0.14, 0))])

    # A victory dance nobody was meant to see. Four beats of 0.4 s.
    HI_R = ("spine2", (-1.12, -0.30, 2.02), (-0.22, -0.16, 0.96), (0.35, -0.90, -0.10), (-1, 0.3, -0.35))
    LO_R = ("spine2", (-1.34, -0.44, 0.72), (-0.84, -0.42, 0.24), (0.25, -0.60, -0.70), (-0.8, 0.5, -0.8))
    HI_L = ("spine2", (1.12, -0.32, 1.92), (0.24, -0.16, 0.96), (-0.45, 0.88, 0.0), (1, 0.3, -0.35))
    LO_L = ("spine2", (1.26, -0.46, 0.86), (0.76, -0.40, 0.50), (-0.50, 0.78, 0.25), (0.8, 0.5, -0.8))
    P("cheer", 1.6, [
        *[(i * .4, dict(sway=[15, -15][i % 2], twist=[-13, 13][i % 2], tip=[-13, 13][i % 2], turn=[9, -9][i % 2], lift=-.035, nod=[-6, 3][i // 2], jaw=[31, 22, 33, 24][i], puff=-.03, brow=.03, shrug=0)) for i in range(4)],
        *[(i * .4 + .2, dict(lift=.085, nod=-12, puff=.09, brow=.065, shrug=10)) for i in range(4)],
        *[(t, dict(jaw=v)) for t, v in ((.2, 17), (.6, 32), (1.0, 18), (1.4, 32))],
        (0.0, dict(lid=.50, low=.82, bill=10, lean=-4, chest=-6, frown=-14, slant=-8, curl_r=-6, fan_r=14)), (0.7, dict(lid=.50, low=.82)), (0.82, dict(lid=.06, low=.35)), (1.30, dict(lid=.06, low=.35, gx=0)), (1.42, dict(lid=.50, low=.82)),
        (0.8, dict(gx=0)), (1.0, dict(gx=0))],
        [(0.0,) + HI_R, (0.4,) + LO_R, (0.8,) + HI_R, (1.2,) + LO_R], [(0.0,) + LO_L, (0.4,) + HI_L, (0.8,) + LO_L, (1.2,) + HI_L], loop=True)

    # Hat over the eyes. It holds the pose that defeat_rest breathes in.
    LOW = dict(lean=23, chest=8, nod=31, turn=-7, tip=-9, crane=-.120, jut=.02, shrug_l=-6, shrug_r=4, lift=-.05, hat_z=-.185, hat_y=-.110, hat_p=17, hat_r=6, lid=1.0, low=.35, slant=-10, brow=-.045, frown=-20, droop=22,
               jaw=5, puff=-.03, curl_r=30, thumb_r=30, card_p=26, card_r=-8, gy=-12, gx=0, collar=.04, tuft=.35, bush=.2, sink=1)
    HOLD = ("hat", (-0.060, -0.520, 1.930), (0.72, -0.30, 0.62), (0.30, 0.88, -0.30), (-1, -0.25, -0.75))
    DROP = ("root", (0.40, -0.98, 0.42), (-0.32, -0.84, 0.42), (-0.30, 0.42, 0.85), (1, 0.5, 0.1))
    b = dict(BASE)
    P("defeat", 2.4, [
        (0.0, {k: b.get(k, b.get(k + "_l", 0)) for k in LOW} | dict(eye=1, bill=0)),
        (0.10, dict(lean=2, crane=.03, lid=.0, brow=.06, frown=-14, eye=1.05)), (0.22, dict(gy=-24, gx=10, nod=14, jaw=16, turn=6)), (0.55, dict(gy=-24, gx=-8, nod=17, jaw=18, turn=-5, lid=.02, brow=.05, eye=1.04, lean=4, crane=.02)),
        (0.80, dict(lid=.70, jaw=8, brow=.01, frown=-22, eye=1, slant=-12)), (0.95, dict(nod=8, lean=8, hat_z=0, hat_y=0, hat_p=-3, hat_r=4, curl_r=10, thumb_r=0, crane=0, chest=0)),
        (1.05, dict(curl_r=34, thumb_r=34)), (1.12, dict(hat_z=.03, nod=2, bush=1, sink=0)), (1.27, dict(bush=.2, sink=1)), (1.32, dict(hat_z=-.12, hat_y=-.085, hat_p=12, hat_r=2, nod=26, lean=17)), (1.42, dict(hat_z=-.105, nod=22)),
        (1.58, dict(hat_z=-.205, hat_y=-.112, hat_p=20, hat_r=7, nod=37, lean=24, lid=1.0, brow=-.045, droop=22)), (1.60, dict(shrug=2, puff=.09, crane=-.02, lift=.01, card_p=8)),
        (2.05, dict(shrug_l=-9, shrug_r=2, puff=-.05, crane=-.140, lift=-.065, lean=25, nod=33, jaw=12, card_p=32)), (2.4, LOW)],
        [r0, (0.12,) + R_REST, (0.60, "root", (-0.62, -0.86, 0.62), (0.35, -0.75, 0.50), (0.1, 0.2, -1), (-1, 0.4, -0.2)), (0.98,) + HOLD + ("s", (-0.20, -0.16, 0)), (2.4,) + HOLD],
        [l0, (0.22, "root", (0.52, -0.72, 0.98), (-0.20, -0.36, 0.90), (-0.45, 0.85, 0.15), (1, 0.45, -0.55)), (0.75, "root", (0.52, -0.74, 0.92), (-0.20, -0.42, 0.88), (-0.45, 0.85, 0.2), (1, 0.45, -0.5)), (1.75,) + DROP + ("in",), (1.88, "root", (0.40, -0.98, 0.455), (-0.32, -0.80, 0.47), (-0.30, 0.42, 0.85), (1, 0.5, 0.1), "out"), (2.05,) + DROP + ("in",), (2.4,) + DROP])
    P("defeat_rest", 3.0, [(0.0, LOW), (1.15, dict(puff=.075, crane=-.095, lift=-.035, shrug_l=2, shrug_r=8, lean=21.5, nod=28, jaw=2)), (1.30, dict(jaw=2)), (1.42, dict(jaw=13)), (1.85, dict(puff=-.045, lift=-.055, crane=-.13, jaw=8, shrug_l=-8, shrug_r=2)),
                             (2.10, dict(turn=-7)), (2.35, dict(turn=-2)), (2.6, dict(turn=-10)), (2.2, dict(jaw=5))], [(0.0,) + HOLD], [(0.0,) + DROP], loop=True, base=LOW_BASE(LOW))


def LOW_BASE(low):
    out = {}
    for k, v in low.items():
        for q in ([k + "_l", k + "_r"] if k + "_l" in BASE else [k]):
            out[q] = v
    return out


CLIPS = {"idle": (0.0, 1.0, 1.6, 2.5, 3.05), "think": (0.0, 0.40, 0.56, 1.3, 1.9), "place": (0.12, 0.24, 0.34, 0.42, 0.72), "smug": (0.12, 0.46, 0.66, 0.86, 1.3), "laugh": (0.14, 0.30, 0.40, 0.70, 1.2),
         "shock": (0.07, 0.17, 0.31, 0.60, 1.0), "grumble": (0.12, 0.42, 0.66, 1.0, 1.4), "nod": (0.15, 0.30, 0.50, 0.68, 0.90), "cheer": (0.0, 0.2, 0.4, 0.6, 1.0), "defeat": (0.22, 0.80, 1.05, 1.58, 2.4), "defeat_rest": (0.0, 1.15, 1.42, 1.85, 2.4)}

if __name__ == "__main__":
    A = args()
    size = int(A[A.index("bake") + 1]) if "bake" in A else 2048
    shots = os.path.join(ROOT, "_shots", "creatures")
    os.makedirs(shots, exist_ok=True)
    cache = os.path.join(shots, "keeper_built.blend")
    if "fast" in A:            # keep the sculpt, redo the acting
        bpy.ops.wm.open_mainfile(filepath=cache)
        cr = Keeper.__new__(Keeper)
        cr.name, cr.clips, cr.parts, cr.bones = "keeper", {}, parts, bones
        cr.ob, cr.rig = bpy.data.objects["body"], bpy.data.objects["rig"]
        cr.rest = {b.name: b.matrix_local.to_3x3() for b in cr.rig.data.bones}
        cr.img_albedo, cr.img_mask = bpy.data.images["keeper_albedo"], bpy.data.images["keeper_mask"]
    else:
        cr = Keeper("keeper", parts, bones, size=size)
        cr.build()
        for im in (cr.img_albedo, cr.img_mask):
            im.pack()
            im.use_fake_user = True
        bpy.ops.wm.save_as_mainfile(filepath=cache)
    animate(cr)
    if "turn" in A:
        turnaround(cr, os.path.join(shots, "keeper_turn.png"), [(0, 1.12, 4.0), (-35, 1.12, 4.0), (90, 1.12, 4.0), (-12, 1.52, 2.2)])
    if "poses" in A:
        for c in A[A.index("poses") + 1:]:
            if c in CLIPS:
                turnaround(cr, os.path.join(shots, "keeper_%s.png" % c), [(0, 1.15, 4.4)], px=300, clip=c, t=CLIPS[c])
    if "noexport" not in A:
        cr.export()
