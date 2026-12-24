"""Ember Ram: a stocky woolly bruiser with banked coals in the grooves of its horns."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

CLAY, RUST, COCOA, CREAM, SAND = "#bd5f36", "#8e3b2a", "#5a2c2a", "#ecd4a8", "#c99a68"
COAL, ASH, BASALT, EMBER, MAUVE = "#2b2228", "#7d6a66", "#47302f", "#8c321d", "#a9727a"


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


# ------------------------------------------------------------------ skeleton
bones = sides({
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "body": ((0, 0.40, 0.58), (0, 0.10, 0.62), "root"),
    "chest": ((0, 0.10, 0.62), (0, -0.22, 0.68), "body"),
    "neck": ((0, -0.20, 0.70), (0, -0.42, 0.80), "chest"),
    "head": ((0, -0.42, 0.80), (0, -0.80, 0.72), "neck"),
    "brow_l": ((0.10, -0.62, 0.97), (0.24, -0.58, 0.98), "head"),
    "eye_l": ((0.166, -0.655, 0.856), (0.24, -0.735, 0.886), "head"),
    "horn_l": ((0.12, -0.46, 0.98), (0.42, -0.30, 1.00), "head"),
    "ear_l": ((0.22, -0.42, 0.83), (0.52, -0.39, 0.80), "head"),
    "tail": ((0, 0.53, 0.72), (0, 0.69, 0.70), "body"),
    "legf1_l": ((0.215, -0.06, 0.47), (0.215, -0.005, 0.28), "chest"),
    "legf2_l": ((0.215, -0.005, 0.28), (0.215, -0.08, 0.10), "legf1_l"),
    "footf_l": ((0.215, -0.08, 0.10), (0.215, -0.22, 0.10), "root"),
    "legb1_l": ((0.205, 0.37, 0.47), (0.205, 0.30, 0.28), "body"),
    "legb2_l": ((0.205, 0.30, 0.28), (0.205, 0.39, 0.10), "legb1_l"),
    "footb_l": ((0.205, 0.39, 0.10), (0.205, 0.25, 0.10), "root"),
})
LEGS = [("leg%s2_%s" % (a, b), "foot%s_%s" % (a, b)) for a in "fb" for b in "lr"]

# ------------------------------------------------------------------ wool
rng = np.random.default_rng(11)
CORE_C, CORE_R = np.array([0, 0.165, 0.655]), np.array([0.38, 0.43, 0.33])
tufts = []  # (centre, radius, bone)


def fleece(c, r, n, size, bone, keep=lambda d: True, jitter=0.12):
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996 + 0.4
        d = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
        if keep(d):
            q = np.array(c) + np.array(r) * d
            tufts.append((q, size * (1 + rng.uniform(-jitter, jitter)), bone(q) if callable(bone) else bone))


fleece(CORE_C, CORE_R * 0.80, 40, 0.150, lambda q: "chest" if q[1] < 0.10 else "body", lambda d: d[2] > -0.62)
fleece((0, 0.05, 0.73), (0.26, 0.18, 0.22), 14, 0.140, "chest", lambda d: d[2] > 0.1)
fleece((0, -0.24, 0.70), (0.25, 0.14, 0.25), 18, 0.125, "neck", lambda d: d[1] < 0.35)
# Forelock between the horns, and the tail puff.
for q, r in (((0.01, -0.50, 1.050), 0.118), ((0.078, -0.592, 1.012), 0.082), ((-0.070, -0.600, 1.018), 0.088),
             ((0.012, -0.668, 0.970), 0.072), ((0.05, -0.38, 1.03), 0.115), ((-0.06, -0.37, 1.02), 0.115)):
    tufts.append((np.array(q), r, "head"))
for q, r in (((0, 0.595, 0.74), 0.095), ((0, 0.655, 0.70), 0.072)):
    tufts.append((np.array(q), r, "tail"))
TC, TR = np.array([t[0] for t in tufts]), np.array([t[1] for t in tufts])
TA = np.stack([(t[0] - (np.array([0, -0.46, 0.80]) if t[2] == "head" else CORE_C)) for t in tufts])
TA /= np.linalg.norm(TA, axis=1)[:, None]

wool = [ellipsoid(CORE_C, CORE_R * 0.86, CREAM, "body", k=0.05),
        ellipsoid((0, -0.02, 0.70), (0.30, 0.26, 0.29), CREAM, "chest", k=0.08)]
wool += [ball(c, r, CREAM, b, k=0.022) for c, r, b in tufts]


def wool_paint(p, n, base):
    D = np.linalg.norm(p[:, None] - TC[None], axis=2) - TR[None]
    j = D.argmin(1)
    a = TA[j]
    u = np.cross(a, np.array([0.13, 0.31, 0.94]))
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-6)[:, None]
    v = np.cross(a, u)
    q = (p - TC[j]) / TR[j][:, None]
    x, y = (q * u).sum(1), (q * v).sum(1)
    hand = np.where(j % 2 == 0, 1, -1)
    rad, ang = np.hypot(x, y) + (noise(p, 14, 3) - 0.5) * 0.10, np.arctan2(y * hand, x) + j * 1.7
    # One brushed curl on every tuft.
    turn = (rad * 2.1 - ang / (2 * math.pi)) % 1.0
    curl = step(0.17, 0.05, np.abs(turn - 0.5)) * step(0.10, 0.22, rad) * step(0.95, 0.70, rad)
    low = step(0.86, 0.40, p[:, 2] + (fbm(p, 7, 4) - 0.5) * 0.22)
    c = mix(base, rgb(SAND), low * 0.85)
    c = mix(c, rgb(MAUVE), step(0.35, -0.55, n[:, 2]) * 0.62)
    c = mix(c, rgb("#fff0d0"), step(0.45, 0.98, n[:, 2]) * step(0.62, 0.95, p[:, 2]) * 0.6)
    c = mix(c, rgb("#a9683f"), curl * 0.62)
    # Singed tips where the horns rest.
    soot = step(0.40, 0.18, np.linalg.norm(np.stack([np.abs(p[:, 0]) - 0.34, p[:, 1] + 0.12, p[:, 2] - 0.90], 1), axis=1)
                + (noise(p, 16, 8) - 0.5) * 0.12)
    return mix(c, rgb("#9a5a44"), soot * 0.42)


# ------------------------------------------------------------------ hide: head, legs, ears
hide = [
    ellipsoid((0, -0.50, 0.825), (0.228, 0.240, 0.210), CLAY, "head"),
    cone((0, -0.60, 0.780), (0, -0.785, 0.690), 0.176, 0.146, CLAY, "head", k=0.08),
    ellipsoid((0, -0.850, 0.722), (0.108, 0.072, 0.074), COCOA, "head", k=0.035),
    cone((0, -0.18, 0.66), (0, -0.44, 0.78), 0.20, 0.17, CLAY, "neck", k=0.08),
] + mirror([
    # Cheek, heavy brow, ear.
    ellipsoid((0.125, -0.62, 0.735), (0.100, 0.12, 0.09), CLAY, "head", k=0.06),
    ellipsoid((0.150, -0.648, 0.968), (0.135, 0.095, 0.050), RUST, "brow_l", rot=(-24, -15, 14), k=0.026),
    cone((0.19, -0.43, 0.83), (0.365, -0.405, 0.810), 0.044, 0.084, CLAY, "ear_l", k=0.04, flat=((0.1, 0.55, 1), 0.36)),
    cone((0.365, -0.405, 0.810), (0.475, -0.395, 0.735), 0.084, 0.034, RUST, "ear_l", k=0.05, flat=((0.1, 0.55, 1), 0.36)),
    # Legs: short, thick, soot-dark toward the hoof.
    cone((0.205, -0.05, 0.50), (0.215, -0.005, 0.28), 0.130, 0.092, CLAY, "legf1_l", k=0.05),
    cone((0.215, -0.005, 0.28), (0.215, -0.08, 0.15), 0.088, 0.070, RUST, "legf2_l", k=0.04),
    ellipsoid((0.215, -0.075, 0.150), (0.104, 0.108, 0.052), CREAM, "footf_l", k=0.018),
    cone((0.195, 0.37, 0.50), (0.205, 0.30, 0.28), 0.150, 0.095, CLAY, "legb1_l", k=0.05),
    cone((0.205, 0.30, 0.28), (0.205, 0.39, 0.15), 0.088, 0.070, RUST, "legb2_l", k=0.04),
    ellipsoid((0.205, 0.395, 0.150), (0.104, 0.108, 0.052), CREAM, "footb_l", k=0.018),
])


def hide_paint(p, n, base):
    ax = np.abs(p[:, 0])
    wob = (fbm(p, 10, 2) - 0.5)
    c = mix(base, rgb("#d9854e"), step(0.1, 0.9, n[:, 2]) * 0.45)
    c = mix(c, rgb(MAUVE), step(0.0, -0.9, n[:, 2]) * 0.35)
    face = p[:, 1] < -0.45
    # Pale blaze from forelock to nose, with a ragged edge.
    blaze = step(0.062, 0.040, ax + wob * 0.05 - (p[:, 1] + 0.80) * 0.05) * step(0.10, 0.35, n[:, 2]) * step(-0.845, -0.80, p[:, 1]) * face
    c = mix(c, rgb(CREAM), blaze * 0.85)
    # Sooty mask around the eye makes the glossy eye pop.
    e = np.linalg.norm(np.stack([ax - 0.166, p[:, 1] + 0.678, p[:, 2] - 0.846], 1) / np.array([1, 1, 1.15]), axis=1)
    c = mix(c, rgb(COCOA), step(0.128, 0.095, e + wob * 0.03) * 0.85 * face)
    c = mix(c, rgb("#a9552f"), step(0.088, 0.076, e) * face)  # the lid, seen only in a blink
    # Legs burn down to coal.
    fet = step(0.196, 0.180, p[:, 2] + wob * 0.05)
    c = mix(c, rgb(COCOA), step(0.34, 0.20, p[:, 2] + wob * 0.10) * 0.75 * (1 - fet))
    c = mix(c, rgb("#e9cfa6"), fet)
    c = mix(c, rgb(MAUVE), step(0.150, 0.110, p[:, 2]) * 0.6)
    # Nostrils and mouth.
    nos = np.linalg.norm(np.stack([(ax - 0.058) * 0.8, p[:, 1] + 0.895, p[:, 2] - 0.742], 1), axis=1)
    c = mix(c, rgb("#1c1216"), step(0.034, 0.024, nos))
    m = np.abs(p[:, 2] - (0.635 + 1.7 * p[:, 0] ** 2)) < 0.010
    c = mix(c, rgb("#2a1518"), (m & (ax < 0.10) & (p[:, 1] < -0.70)) * 0.85)
    # Inner ear.
    ear = step(0.30, 0.36, ax) * step(0.1, -0.5, n[:, 1]) * step(-0.45, -0.30, p[:, 1])
    return mix(c, rgb("#e6a27e"), ear * 0.7)


# ------------------------------------------------------------------ horns
# Left horn: out of the forelock, back over the skull, down, and forward round the ear.
CURL = np.array([(0.050, -0.520, 0.900), (0.130, -0.465, 1.110), (0.275, -0.310, 1.235), (0.430, -0.150, 1.165), (0.540, -0.080, 0.975),
                 (0.600, -0.140, 0.790), (0.625, -0.295, 0.700), (0.640, -0.435, 0.755), (0.655, -0.485, 0.885), (0.675, -0.415, 0.990),
                 (0.710, -0.320, 0.985)])
HN = 44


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


HORN = spline(CURL, HN)
HLEN = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(HORN, axis=0), axis=1))])
HU = HLEN / HLEN[-1]
HRAD = 0.126 * (1 - HU) ** 0.55 + 0.018
GROOVES = 6
# Groove positions bunch up toward the tip, like growth rings.
GPOS = 1 - (1 - np.linspace(0.185, 0.880, GROOVES)) ** 1.10


def along(p):
    """Distance to the horn's centre line, position 0..1 along it, and its radius there."""
    p = p * np.where(p[:, :1] < 0, -1, 1)[:, :1] ** np.array([1, 0, 0])
    best, u, rr = np.full(len(p), 9.0), np.zeros(len(p)), np.zeros(len(p))
    for i in range(HN):
        a, ab = HORN[i], HORN[i + 1] - HORN[i]
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        r = HRAD[i] + (HRAD[i + 1] - HRAD[i]) * t
        d = np.linalg.norm(p - a - t[:, None] * ab, axis=1) - r
        m = d < best
        best, u, rr = np.where(m, d, best), np.where(m, HU[i] + (HU[i + 1] - HU[i]) * t, u), np.where(m, r, rr)
    return best, u, rr


def groove(u):
    """0..1 depth of the nearest groove and its index."""
    g = np.abs(u[:, None] - GPOS[None])
    k = g.argmin(1)
    return g[np.arange(len(u)), k] * HLEN[-1], k


def left(p):
    """Keep only the left horn; mirror() makes the other."""
    q = p.copy()
    q[:, 0] = np.where(p[:, 0] < 0, 9, p[:, 0])
    return q


def horn_field(p):
    d, u, r = along(left(p))
    g, _ = groove(u)
    half = 0.016 + 0.185 * r
    return d + r * 0.26 * step(half + 0.012, half - 0.008, g)


def ember_field(p):
    """Coals bedded in the grooves. Separate geometry, so each ring owns one flat glow
    tier and texture filtering can never light a neighbour's edge early."""
    d, u, r = along(left(p))
    g, _ = groove(u)
    return np.maximum(d + 0.115 * r, g - 0.022 - 0.185 * r)


horns = mirror([Shape(horn_field, BASALT, "horn_l")])
embers = mirror([Shape(ember_field, EMBER, "horn_l")])


def horn_paint(p, n, base):
    _, u, r = along(p)
    g, _ = groove(u)
    c = mix(base, rgb("#6b4a42"), step(0.15, 0.65, u))
    c = mix(c, rgb("#c79a78"), step(0.80, 1.0, u) * 0.85)
    c = mix(c, rgb("#94705f"), step(0.2, 0.95, n[:, 2]) * 0.50)
    # Scorched lips on either side of a groove.
    return mix(c, rgb("#1c1217"), step(0.042, 0.012, g - 0.008 - 0.185 * r + (noise(p, 26, 6) - 0.5) * 0.020) * 0.85)


def ember_paint(p, n, base):
    _, u, r = along(p)
    g, _ = groove(u)
    c = mix(base, rgb("#3a1514"), step(0.35, 1.0, g / (0.022 + 0.185 * r) + (noise(p, 34, 2) - 0.5) * 0.8))
    return mix(c, rgb("#c9582a"), step(0.62, 0.80, noise(p, 28, 7)) * 0.6)


def ember_glow(p):
    """Two rings per tier, spreading from the skull to the tip."""
    _, k = groove(along(p)[1])
    return (k // 2 + 1) / 3


# ------------------------------------------------------------------ hooves and eyes
def hoof(x, y, bone):
    return [cone((x, y, 0.115), (x, y - 0.018, 0.02), 0.078, 0.108, COAL, bone, k=0.02),
            ellipsoid((x, y - 0.045, 0.035), (0.098, 0.108, 0.070), COAL, bone, k=0.03)]


hooves = mirror(hoof(0.215, -0.08, "footf_l") + hoof(0.205, 0.39, "footb_l")) + [
    box((0, 0, -0.5), (2, 2, 0.5), COAL, "root", r=0.0, k=0.012, cut=True)]


def hoof_paint(p, n, base):
    ax = np.abs(p[:, 0])
    cleft = step(0.016, 0.006, np.abs(ax - np.where(p[:, 1] < 0.18, 0.215, 0.205))) * step(0.15, 0.10, p[:, 2]) * step(0.1, -0.4, n[:, 1])
    c = mix(base, rgb(ASH), step(0.07, 0.0, p[:, 2]) * 0.45 + step(0.3, 0.9, n[:, 2]) * 0.25)
    return mix(c, rgb("#0d0a0e"), cleft)


EYE = np.array([0.166, -0.668, 0.858])
eyes = mirror([ellipsoid(EYE, (0.082, 0.074, 0.098), "#1a1014", "eye_l", rot=(-16, 0, 30))])


def eye_paint(p, n, base):
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - EYE
    c = mix(base, rgb("#d8642a"), step(0.0, -0.075, q[:, 2]) * 0.9)
    s = np.sign(p[:, 0])
    a = np.stack([p[:, 0] - s * (EYE[0] + 0.012) + 0.012, q[:, 2] - 0.036], 1)
    b = np.stack([p[:, 0] - s * (EYE[0] + 0.020) - 0.018, q[:, 2] + 0.030], 1)
    c = mix(c, rgb("#ffffff"), step(0.029, 0.021, np.hypot(a[:, 0], a[:, 1])) * (n[:, 1] < 0.35))
    return mix(c, rgb("#ffd9b0"), step(0.014, 0.008, np.hypot(b[:, 0], b[:, 1])) * (n[:, 1] < 0.35))


parts = [
    Part("wool", wool, voxel=0.020, tris=2700, paint=wool_paint, rough=0.86, soft=0.05),
    Part("hide", hide, voxel=0.016, tris=1980, paint=hide_paint, rough=0.62, soft=0.035),
    Part("horns", horns, voxel=0.014, tris=1720, paint=horn_paint, rough=0.46, ao=0.8),
    Part("embers", embers, voxel=0.011, tris=760, paint=ember_paint, glow=ember_glow, rough=0.70, ao=0.0),
    Part("hooves", hooves, voxel=0.015, tris=420, paint=hoof_paint, rough=0.34),
    Part("eyes", eyes, voxel=0.009, tris=400, paint=eye_paint, rough=0.08, ao=0.3),
]

# ------------------------------------------------------------------ animation
SHUT = both("eye", l=(-0.010, 0.014, -0.012), s=(1, 1, 0.10))
OPEN = both("eye", l=(0, 0, 0), s=1)


def legs(**feet):
    """Foot offsets (y, z) by corner: fl fr bl br. Missing feet stay planted."""
    d = {}
    for a in "fb":
        for s in "lr":
            y, z, *rx = feet.get(a + s, (0, 0))
            d["foot%s_%s" % (a, s)] = {"l": (0, y, z), "r": (rx[0] if rx else 0, 0, 0)}
    return d


# The head carries slightly up and to its right, so both seats see an eye.
STAND = {
    "root": (0, 0, 0), "body": {"l": (0, 0, -0.030)}, "chest": (0, 0, 0), "neck": (-3, 0, -4), "head": (-9, 0, -7),
    "tail": (0, 0, 0), **both("brow"), **both("horn"), **both("ear"), **OPEN, **legs(),
}


def pose(**over):
    """STAND with replacements. `both(...)` results are passed through `extra`."""
    d = dict(STAND)
    d.update(over.pop("extra", {}))
    d.update(over)
    return d


def animate(cr):
    V = lambda z=0.0, y=0.0, x=0.0, r=(0, 0, 0), s=1: {"l": (x, y, z - 0.030), "r": r, "s": s}
    # Breathe, lean left, snort, lift and plant the right front hoof.
    cr.clip("idle", 3.6, [
        (0.0, pose()),
        (0.55, {"body": V(0.012, 0, 0.018, (0, 1.5, 0)), "chest": (-1.5, 0, 0), "neck": (-1, 0, -2), "head": (-6, 2, -10),
                **both("ear", (0, 4, 4))}),
        (1.15, {"body": V(-0.006, 0.01, 0.026, (0, 2, 0)), "chest": (1, 0, 0), "neck": (-9, 0, -2), "head": (-14, 0, -5),
                "tail": (0, 0, 10), "ear_r": (0, 14, 8)}),
        (1.30, {"neck": (4, 0, -2), "head": (5, 0, -4), "chest": (3, 0, 0), "ear_r": (0, -4, -14), "ear_l": (0, 4, 14), "tail": (0, 0, -14)}),
        (1.50, {"neck": (-2, 0, -4), "head": (-7, 0, -8), "chest": (0, 0, 0), "ear_r": (0, 0, 0), "ear_l": (0, 0, 0), "tail": (0, 0, 8)}),
        (1.75, {"body": V(0.004, 0.015, 0.034, (-1, 2.5, 0)), "footf_r": {"l": (0, 0, 0)}, "tail": (0, 0, 0), **OPEN}),
        (1.83, SHUT), (1.92, OPEN),
        (1.95, {"footf_r": {"l": (0, -0.015, 0.062), "r": (14, 0, 0)}, "body": V(0.010, 0.012, 0.036, (-2, 3, 0))}),
        (2.10, {"footf_r": {"l": (0, 0, 0)}, "body": V(-0.022, 0.008, -0.004, (2, -1.5, 0)), "chest": (2.5, 0, 0), "head": (-3, 0, -7)}),
        (2.40, {"body": V(0.004, 0, -0.018, (0, -1.5, 0)), "chest": (-1, 0, 0), "head": (-10, -2, -4), **both("ear", (0, -5, 0))}),
        (3.05, {"body": V(-0.004, 0, -0.012, (0, -1, 0)), "head": (-8, 0, -9)}),
    ], loop=True)

    cr.clip("summon", 0.6, [
        (0.0, pose(root={"s": 0.50, "l": (0, 0, 0.18), "r": (0, 0, -50)}, body=V(0.02, r=(-10, 0, 0)), head=(20, 0, 0),
                   extra=both("horn", (0, 0, -14), s=0.8))),
        (0.22, {"root": {"s": 1.06, "l": (0, 0, 0.05), "r": (0, 0, 6)}, "head": (-20, 0, -4)}),
        (0.30, {"root": {"s": (1.05, 1.05, 0.95), "l": (0, 0, 0), "r": (0, 0, 2)}, "body": V(-0.10, r=(3, 0, 0)), "head": (8, 0, -6),
                **both("horn", (0, 0, 8), s=1.06), **both("ear", (0, 18, 0))}),
        (0.43, {"root": {"s": 1.0, "l": (0, 0, 0)}, "body": V(0.022), "head": (-14, 0, -7), **both("horn"), **both("ear", (0, -8, 0))}),
        (0.6, pose()),
    ])

    # Rear back on the haunches, drop the skull and drive the horns through on 0.30.
    cr.clip("attack", 0.6, [
        (0.0, pose()),
        (0.12, {"body": V(0.030, 0.13, 0, (-21, 0, 0)), "chest": (-8, 0, 0), "neck": (6, 0, 0), "head": (16, 0, 0),
                **legs(fl=(0.05, 0.19, 30), fr=(0.02, 0.14, 26)), **both("ear", (0, 0, 26)), **both("brow", (10, -8, 0), (0, 0, -0.018)), "tail": (-30, 0, 0)}),
        (0.23, {"body": V(-0.010, -0.09, 0, (3, 0, 0)), "neck": (14, 0, 0), "head": (34, 0, 0), **legs(fl=(-0.12, 0.05, 8), fr=(-0.10, 0.03, 8))}),
        (0.30, {"body": V(-0.025, -0.20, 0, (8, 0, 0)), "chest": (4, 0, 0), "neck": (13, 0, 0), "head": (34, 0, 0),
                **legs(fl=(-0.15, 0), fr=(-0.13, 0), bl=(0.02, 0), br=(0.02, 0)), **both("ear", (0, 0, 34)), "tail": (26, 0, 0)}),
        (0.37, {"body": V(-0.040, -0.12, 0, (5, 0, 0)), "chest": (-3, 0, 0), "neck": (2, 0, 0), "head": (14, 0, -6), **both("ear", (0, 0, -16)),
                **legs(fl=(-0.15, 0), fr=(-0.13, 0))}),
        (0.47, {"body": V(0.008, 0.03, 0, (-3, 0, 0)), "neck": (-9, 0, -4), "head": (-16, 0, -7), **legs(fl=(-0.05, 0.03), fr=(-0.04, 0.02)),
                **both("brow"), "tail": (-6, 0, 0)}),
        (0.6, pose()),
    ])

    cr.clip("hit", 0.45, [
        (0.0, pose()),
        (0.07, {"body": V(-0.045, 0.11, -0.03, (-9, 9, 6)), "chest": (-6, 0, 4), "neck": (-10, 6, 14), "head": (-14, 12, 14), **SHUT,
                **both("ear", (0, 26, 20)), **both("brow", (0, 14, 0)), "tail": (0, 0, 20)}),
        (0.22, {"body": V(-0.060, 0.03, 0.02, (4, -4, -3)), "chest": (3, 0, -2), "neck": (8, 0, -8), "head": (6, -6, -14), **SHUT,
                **both("ear", (0, -10, -8)), "tail": (0, 0, -14)}),
        (0.43, pose()),
    ])

    # Brace: drop, square the feet and put the horns between it and the blow.
    cr.clip("guard", 0.5, [
        (0.0, pose()),
        (0.10, {"body": V(-0.110, 0.05, 0, (5, 0, 0)), "chest": (6, 0, 0), "neck": (12, 0, 4), "head": (27, 0, 6),
                **both("horn", (0, 0, 9), s=1.10), **both("ear", (0, 0, 30)), **both("brow", (8, -8, 0), (0, 0, -0.020)), "tail": (14, 0, 0)}),
        (0.18, {"body": V(-0.105, 0.085, 0, (3, 0, 0)), "neck": (11, 0, 4), "head": (28, 0, 6)}),
        (0.32, {"body": V(-0.105, 0.045, 0, (5, 0, 0)), "chest": (6, 0, 0), "neck": (12, 0, 4), "head": (26, 0, 6), **both("horn", (0, 0, 7), s=1.08),
                **both("brow", (8, -8, 0), (0, 0, -0.020))}),
        (0.49, pose()),
    ])

    # Heat climbs the horns: gather, throw the head up, stamp, hold proud.
    cr.clip("rise", 0.9, [
        (0.0, pose()),
        (0.15, {"body": V(-0.085, 0.04, 0, (4, 0, 0)), "chest": (6, 0, 0), "neck": (10, 0, 0), "head": (18, 0, 0), **both("horn", (0, 0, -7), s=0.95),
                **both("ear", (0, 10, 20)), **SHUT, "footf_r": {"l": (0, 0, 0)}}),
        (0.36, {"body": V(0.028, 0.03, 0.02, (-11, 0, 0)), "chest": (-8, 0, 0), "neck": (-12, 0, -4), "head": (-26, 0, -6), **both("horn", (0, -7, 15), s=1.17),
                **both("ear", (0, -22, -10)), **OPEN, "footf_r": {"l": (0, -0.05, 0.17), "r": (24, 0, 0)}, "tail": (-26, 0, 0)}),
        (0.46, {"body": V(-0.055, -0.03, 0, (4, 0, 0)), "chest": (4, 0, 0), "neck": (-2, 0, -4), "head": (-6, 0, -6), "footf_r": {"l": (0, 0, 0)},
                **both("horn", (0, -4, 11), s=1.12), "tail": (12, 0, 0)}),
        (0.62, {"body": V(0.022, 0, 0, (-3, 0, 0)), "chest": (-4, 0, 0), "neck": (-9, 0, -4), "head": (-18, 0, -7), **both("horn", (0, -5, 11), s=1.12),
                **both("ear", (0, -8, 0)), "tail": (-6, 0, 0)}),
        (0.9, pose()),
    ])

    # Fire out: a sigh, the skull sinks until the chin nearly brushes the ground.
    cr.clip("wilt", 0.9, [
        (0.0, pose()),
        (0.14, {"body": V(0.014), "neck": (-6, 0, -4), "head": (-13, 0, -4), **both("brow", (0, 8, 0))}),
        (0.38, {"body": V(-0.085, 0.02, 0, (4, 0, 0)), "chest": (6, 0, 0), "neck": (18, 0, 0), "head": (13, 0, 8), **both("horn", (0, 5, -7), s=0.95),
                **both("ear", (0, 36, 10)), **both("brow", (0, 20, 0), (0, 0, -0.012)), **both("eye", s=(1, 1, 0.45)), "tail": (20, 0, 0)}),
        (0.55, {"neck": (19, 0, 0), "head": (13, 0, -9), **SHUT}),
        (0.66, {"body": V(-0.092, 0.02, 0, (5, 0, 0)), "neck": (17, 0, 0), "head": (12, 0, -2), **both("horn", (0, 5, -6), s=0.95), **both("ear", (0, 32, 6)),
                **both("eye", s=(1, 1, 0.5))}),
        (0.9, pose()),
    ])

    LOW = pose(body=V(-0.222, 0.02, 0, (0, 2, 0)), chest=(2, 0, 0), neck=(15, 0, -4), head=(9, 0, -8), tail=(24, 0, 0),
               extra={**legs(fl=(-0.21, 0), fr=(-0.17, 0), bl=(-0.10, 0), br=(-0.12, 0)), **both("ear", (0, 24, 6)), **SHUT, **both("horn", (0, 3, -4), s=0.97)})
    LOW2 = {**LOW, "body": V(-0.206, 0.02, 0, (0, 2, 0)), "chest": (0, 0, 0), "neck": (13, 0, -4), "head": (7, 0, -8), **both("ear", (0, 20, 2)), "tail": (20, 0, 4)}
    # Shape: gather heat low, bellow it out at 0.42, then fold down to rest.
    cr.clip("shape", 0.95, [
        (0.0, pose()),
        (0.22, {"body": V(-0.110, 0.05, 0, (4, 0, 0)), "chest": (7, 0, 0), "neck": (14, 0, 0), "head": (20, 0, 0), **both("horn", (0, 0, -8), s=0.93),
                **both("ear", (0, 0, 28)), **SHUT, **legs(), "tail": (20, 0, 0)}),
        (0.42, {"body": V(0.020, 0.09, 0, (-19, 0, 0)), "chest": (-9, 0, 0), "neck": (-14, 0, 0), "head": (-30, 0, 0), **both("horn", (0, -6, 16), s=1.18),
                **both("ear", (0, -24, -12)), **OPEN, **legs(fl=(0.02, 0.17, 26), fr=(0.0, 0.13, 22)), "tail": (-28, 0, 0)}),
        (0.60, {"body": V(-0.085, 0.0, 0, (4, 0, 0)), "chest": (6, 0, 0), "neck": (6, 0, -4), "head": (2, 0, -6), **both("horn", s=1.02),
                **legs(fl=(-0.10, 0), fr=(-0.07, 0)), **both("eye", s=(1, 1, 0.55)), **both("ear", (0, 10, 0))}),
        (0.93, LOW),
    ])
    cr.clip("rest", 3.6, [(0.0, LOW), (1.7, LOW2)], loop=True)

    cr.clip("ko", 0.5, [
        (0.0, pose()),
        (0.10, {"body": V(0.02, 0.10, 0, (-20, -8, 0)), "neck": (-14, 0, 10), "head": (-20, 0, 16), **SHUT, **legs(fl=(-0.03, 0.14, 30), fr=(0, 0.10, 20)),
                **both("ear", (0, -20, -10)), "root": (0, 0, 0)}),
        (0.27, {"root": {"r": (0, -38, 8), "l": (0.18, 0.05, 0.20)}, "body": V(-0.04, 0.06, 0, (-6, -8, 0)), "neck": (4, 0, 6), "head": (4, 8, 8)}),
        (0.40, {"root": {"r": (0, -80, 10), "l": (0.42, 0.06, 0.315)}, "body": V(-0.02, 0.03, 0), "neck": (6, 22, 10), "head": (6, 30, 6),
                **legs(fl=(-0.08, 0.05, 20), fr=(-0.03, 0.0, 10), bl=(0.06, 0.05), br=(0.0, 0.0)), **both("ear", (0, 26, 0))}),
        (0.5, {"root": {"r": (0, -77, 10), "l": (0.42, 0.06, 0.310)}, "head": (9, 26, 6), "neck": (8, 20, 10)}),
    ])

    # Victory: toss the horns left and right, then stamp both front feet.
    cr.clip("win", 1.1, [
        (0.0, pose()),
        (0.14, {"body": V(-0.075, 0.03, 0, (4, 0, 0)), "neck": (8, 0, 6), "head": (12, 0, 10), **legs()}),
        (0.34, {"body": V(0.026, 0.02, 0.03, (-8, 5, 0)), "chest": (-6, 0, 8), "neck": (-12, -8, 12), "head": (-22, -14, 16), "footf_r": {"l": (0, -0.03, 0.11), "r": (20, 0, 0)},
                **both("horn", (0, 0, 6), s=1.05), "tail": (0, 0, 24), **both("ear", (0, -14, 0))}),
        (0.46, {"body": V(-0.04, 0.0, 0.0, (2, 0, 0)), "footf_r": {"l": (0, 0, 0)}, "chest": (3, 0, 0), "neck": (0, 0, 0), "head": (-2, 0, 0), "tail": (0, 0, 0)}),
        (0.64, {"body": V(0.026, 0.02, -0.03, (-8, -5, 0)), "chest": (-6, 0, -8), "neck": (-12, 8, -14), "head": (-22, 14, -18), "footf_l": {"l": (0, -0.03, 0.12), "r": (20, 0, 0)},
                "tail": (0, 0, -24)}),
        (0.78, {"body": V(-0.055, 0.0, 0, (4, 0, 0)), "footf_l": {"l": (0, 0, 0)}, "chest": (4, 0, 0), "neck": (3, 0, -4), "head": (2, 0, -6), "tail": (0, 0, 0),
                **both("horn", s=1.03), **both("ear", (0, 16, 0)), **SHUT}),
        (0.92, {"body": V(0.012), "chest": (-2, 0, 0), "neck": (-7, 0, -4), "head": (-15, 0, -7), **both("horn"), **both("ear", (0, -6, 0)), **SHUT}),
        (1.1, pose()),
    ])

    # Look: size up one side, sniff the ground, check the other side.
    cr.clip("look", 2.0, [
        (0.0, pose()),
        (0.35, {"body": V(0.004, 0, 0.016, (0, 1.5, 0)), "neck": (-5, 0, 16), "head": (-10, -4, 22), "ear_l": (0, -10, -14), "ear_r": (0, 6, 14)}),
        (0.75, {"neck": (-5, 0, 17), "head": (-11, -5, 24), **OPEN}), (0.82, SHUT), (0.90, OPEN),
        (1.12, {"body": V(-0.030, -0.015, 0, (3, 0, 0)), "chest": (5, 0, 0), "neck": (19, 0, 0), "head": (15, 0, 0), **both("ear", (0, 12, -8)), "tail": (0, 0, 12)}),
        (1.24, {"head": (9, 0, -1)}), (1.34, {"head": (15, 0, -2), "tail": (0, 0, -12)}),
        (1.66, {"body": V(0.004, 0, -0.014, (0, -1.5, 0)), "chest": (0, 0, 0), "neck": (-6, 0, -12), "head": (-13, 3, -18), "ear_r": (0, -10, -14), "ear_l": (0, 6, 14)}),
        (2.0, pose()),
    ])


CLIPS = {"idle": (0, 1.15, 1.3, 1.95, 2.1), "summon": (0, 0.12, 0.22, 0.3, 0.43), "attack": (0, 0.12, 0.23, 0.3, 0.42), "hit": (0, 0.07, 0.15, 0.22, 0.36),
         "guard": (0, 0.1, 0.2, 0.32, 0.45), "rise": (0.15, 0.27, 0.36, 0.46, 0.62), "wilt": (0.14, 0.27, 0.38, 0.55, 0.78), "shape": (0.22, 0.32, 0.42, 0.6, 0.93),
         "rest": (0, 0.9, 1.7, 2.6), "ko": (0.1, 0.2, 0.27, 0.4, 0.5), "win": (0.14, 0.34, 0.46, 0.64, 0.78), "look": (0.35, 0.75, 1.12, 1.3, 1.66)}

cr = Crew("ram", parts, bones)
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
        preview(cr, os.path.join(shots, "ram_turn.png"), "idle", (0, 1.3), yaws=(-25, 100), px=640)
    for c in [c for c in CLIPS if c in want]:
        preview(cr, os.path.join(shots, "ram_%s.png" % c), c, CLIPS[c], yaws=(-25, 100), px=300)
else:
    cr.export()
