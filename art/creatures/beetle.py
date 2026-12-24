"""Kiln Beetle: a walking pot with a banked fire. Glazed wing cases, one strong horn, six steady feet."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

GLAZE, OXBLOOD, APRICOT, CLAY = "#aa2f25", "#64181f", "#e87f49", "#dca06c"
UMBER, HORN, COLD, FACE, INK = "#4b2a2c", "#2c1a20", "#4a1614", "#e2a066", "#1a0f14"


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
    "body": ((0, 0.30, 0.42), (0, 0.00, 0.42), "root"),
    "chest": ((0, -0.04, 0.46), (0, -0.36, 0.48), "body"),
    "head": ((0, -0.38, 0.45), (0, -0.66, 0.45), "chest"),
    "horn": ((0, -0.54, 0.57), (0, -0.84, 0.88), "head"),
    "eye_l": ((0.140, -0.622, 0.498), (0.21, -0.70, 0.52), "head"),
    "ant1_l": ((0.165, -0.560, 0.585), (0.300, -0.660, 0.700), "head"),
    "ant2_l": ((0.300, -0.660, 0.700), (0.430, -0.770, 0.700), "ant1_l"),
    "case_l": ((0.100, -0.120, 0.760), (0.160, 0.640, 0.600), "body"),
    "legf1_l": ((0.215, -0.235, 0.345), (0.395, -0.375, 0.345), "body"),
    "legf2_l": ((0.395, -0.375, 0.345), (0.475, -0.475, 0.090), "legf1_l"),
    "footf_l": ((0.475, -0.475, 0.090), (0.540, -0.560, 0.090), "root"),
    "legm1_l": ((0.300, 0.060, 0.345), (0.510, 0.055, 0.345), "body"),
    "legm2_l": ((0.510, 0.055, 0.345), (0.610, 0.050, 0.090), "legm1_l"),
    "footm_l": ((0.610, 0.050, 0.090), (0.710, 0.045, 0.090), "root"),
    "legb1_l": ((0.255, 0.330, 0.345), (0.430, 0.470, 0.345), "body"),
    "legb2_l": ((0.430, 0.470, 0.345), (0.505, 0.565, 0.090), "legb1_l"),
    "footb_l": ((0.505, 0.565, 0.090), (0.575, 0.640, 0.090), "root"),
})
LEGS = [("leg%s2_%s" % (a, b), "foot%s_%s" % (a, b)) for a in "fmb" for b in "lr"]

# ------------------------------------------------------------------ shell
SC, SR = np.array([0, 0.195, 0.470]), np.array([0.505, 0.565, 0.475])
_dome = ellipsoid(SC, SR, GLAZE, "body").d
_inner = ellipsoid(SC, SR - 0.058, GLAZE, "body").d
_plate = ellipsoid((0, -0.235, 0.485), (0.375, 0.250, 0.325), GLAZE, "chest").d


def _core(p):
    """The fire bed. It wells up under the seam and the collar so the heat shows from the side."""
    near = np.minimum(np.abs(p[:, 0]) - 0.020, _plate(p) - 0.040)
    return _dome(p) + 0.066 - 0.046 * step(0.045, 0.005, near)


def smax(a, b, k):
    h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h + k * h * (1 - h)


def case_field(p):
    """Left wing case: a thick fired shell with a rolled edge along the seam and the collar."""
    x = p[:, 0]
    d = _dome(p)
    # Two shallow thrown grooves run nose to tail.
    a = np.arctan2(np.abs(x) / SR[0], np.maximum(p[:, 2] - SC[2], 0.001) / SR[2])
    for g in (0.52, 0.98):
        d = d + 0.011 * step(0.060, 0.0, np.abs(a - g)) * step(-0.05, 0.10, p[:, 1]) * step(0.70, 0.45, p[:, 1])
    d = smax(d, -_inner(p), 0.012)
    gap = 0.021 + 0.022 * step(0.30, 0.72, p[:, 1])      # the seam opens slightly toward the tail
    d = smax(d, gap - x, 0.030)
    d = smax(d, 0.042 - _plate(p), 0.028)
    return smax(d, 0.262 + 0.010 * np.sin(p[:, 1] * 9) - p[:, 2], 0.022)


cases = mirror([Shape(case_field, GLAZE, "case_l")])
core = [Shape(lambda p: smax(smax(_core(p), 0.020 - _plate(p), 0.02), 0.28 - p[:, 2], 0.02), COLD, "body")]
plate = [
    Shape(lambda p: smax(_plate(p), 0.235 - p[:, 2], 0.03), GLAZE, "chest"),
    ellipsoid((0, -0.300, 0.730), (0.130, 0.130, 0.075), GLAZE, "chest", rot=(24, 0, 0), k=0.09),
] + mirror([ellipsoid((0.255, -0.175, 0.600), (0.085, 0.120, 0.085), GLAZE, "chest", k=0.08)])

_rng = np.random.default_rng(29)


def cells(p, S, warp, freq, seed):
    """Distance to the nearest cell wall."""
    q = p + warp * (np.stack([noise(p, freq, seed + k) for k in range(3)], 1) - 0.5)
    d = np.sort(np.linalg.norm(q[:, None] - S[None], axis=2), 1)
    return (d[:, 1] - d[:, 0]) * 0.5


def grow_cracks():
    """Kiln cracks: jagged walks that split off the long seam and thin out over the dome.
    Returns [(points, half widths)]; the two sides differ, as real cracks would."""
    out = []

    def walk(at, head, steps, wide, side):
        P, W = [at], [wide]
        for k in range(steps):
            head += _rng.uniform(0.25, 0.75) * (1 if k % 2 else -1)
            n = (P[-1] - SC) / (SR * SR)
            n /= np.linalg.norm(n)
            fwd = np.array([side * math.cos(head), math.sin(head), 0.0])
            fwd -= n * (fwd @ n)
            q = P[-1] + fwd / np.linalg.norm(fwd) * _rng.uniform(0.062, 0.100)
            q = SC + (q - SC) / np.linalg.norm((q - SC) / SR)
            if q[2] < 0.52 or _plate(q[None])[0] < 0.075:
                break
            P.append(q)
            W.append(wide * (1 - (k + 1) / steps) ** 0.8 + 0.0015)
            if k in (1, 3) and wide > 0.010:
                walk(q, head + _rng.choice([-1, 1]) * 0.9, 3, W[-1] * 0.8, side)
        if len(P) > 2:
            # Thinner tips than this shimmer at game distance.
            out.append((np.array(P), np.maximum(W, 0.0038)))
    for side, starts in ((1, (0.00, 0.27, 0.52)), (-1, (0.10, 0.38, 0.60))):
        for y in starts:
            q = np.array([side * 0.040, y, 0.0])
            q[2] = SC[2] + SR[2] * math.sqrt(1 - (q[0] / SR[0]) ** 2 - ((y - SC[1]) / SR[1]) ** 2)
            walk(q, _rng.uniform(-0.45, 0.45), 6, 0.0150, side)
    return out


CRACKS = grow_cracks()


def crack(p):
    """Distance from the lip of the nearest crack (negative inside)."""
    best = np.full(len(p), 9.0)
    for P, W in CRACKS:
        for i in range(len(P) - 1):
            ab = P[i + 1] - P[i]
            t = np.clip((p - P[i]) @ ab / (ab @ ab), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - P[i] - t[:, None] * ab, axis=1) - (W[i] + (W[i + 1] - W[i]) * t))
    return best


class Ribbons(Part):
    """Cracks as thin strips on the glaze. They share the wing cases' shapes, so they ride the
    cases exactly, and each strip owns one flat glow tier: texture filtering cannot leak it."""

    def mesh(self):
        V, F = [], []
        skin = Part("c", self.shapes, 0.02)
        for P, W in CRACKS:
            n0 = len(V)
            for i in range(len(P)):
                n = (P[i] - SC) / (SR * SR)
                n /= np.linalg.norm(n)
                t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
                s = np.cross(n, t / np.linalg.norm(t))
                for k in (-1, 0, 1):
                    q = P[i] + s * k * W[i]
                    for _ in range(4):
                        q = q - n * skin.field(q[None])[0]
                    V.append(q + n * (0.0065 if k == 0 else 0.004))
            for i in range(len(P) - 1):
                a = n0 + i * 3
                for k in (0, 1):
                    F += [(a + k, a + k + 1, a + k + 4), (a + k, a + k + 4, a + k + 3)]
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in V], [], F)
        cen, nor = np.array([p.center[:] for p in me.polygons]), np.array([p.normal[:] for p in me.polygons])
        flip = np.einsum("ij,ij->i", cen - SC, nor) < 0
        if flip.any():
            me = bpy.data.meshes.new(self.name)
            me.from_pydata([tuple(v) for v in V], [], [f[::-1] if x else f for f, x in zip(F, flip)])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


FINE = SC + SR * (lambda v: v / np.linalg.norm(v, axis=1)[:, None])(np.abs(_rng.normal(0, 1, (150, 3))) * np.array([1, 1, 1]) * np.sign(_rng.normal(0, 1, (150, 3)) + np.array([0, 0, 0.9])))


def glaze(p, n, base, rim):
    """Shared pot surface: pooled glaze, crackle, and a bare clay foot where the glaze stopped running."""
    ax = np.abs(p[:, 0])
    wob = fbm(p, 6, 3) - 0.5
    c = mix(np.ones((len(p), 1)) * rgb(GLAZE), rgb(APRICOT), step(0.55, 1.0, n[:, 2] + wob * 0.5) * 0.52)
    c = mix(c, rgb(OXBLOOD), step(0.35, -0.35, n[:, 2] + wob * 0.6) * 0.75)
    c = mix(c, rgb(OXBLOOD), step(rim + 0.40, rim + 0.20, p[:, 2] + wob * 0.16) * 0.55)
    c = mix(c, rgb("#8a2430"), step(0.52, 0.72, fbm(p, 5, 21)) * 0.55)
    c = mix(c, rgb(OXBLOOD), step(0.010, 0.002, cells(p, FINE, 0.05, 14, 60)) * 0.28)
    ang = np.arctan2(p[:, 0], p[:, 1])
    run = 0.075 * noise(np.stack([ang * 5.5, ang * 0, ang * 0], 1), 1.0, 8) + 0.085 * np.maximum(0, np.sin(ang * 13 + 2 * np.sin(ang * 5))) ** 3
    line = p[:, 2] - (rim + 0.215 - run)
    c = mix(c, rgb(OXBLOOD), step(0.030, 0.004, line) * 0.75)
    foot = step(0.004, -0.004, line)
    clay = mix(np.ones((len(p), 1)) * rgb("#dba878"), rgb("#a8653f"), step(0.40, 0.70, noise(p, 16, 5)) * 0.55)
    return mix(c, clay, foot), foot


def case_paint(p, n, base):
    c, foot = glaze(p, n, base, 0.262)
    ax = np.abs(p[:, 0])
    # Scorched lip along the seam and the collar.
    lip = np.minimum(ax - 0.021 - 0.022 * step(0.30, 0.72, p[:, 1]), _plate(p) - 0.042)
    c = mix(c, rgb(OXBLOOD), step(0.055, 0.010, lip + (noise(p, 20, 4) - 0.5) * 0.03) * 0.8)
    c = mix(c, rgb("#3a1016"), step(0.022, 0.002, crack(p) + (noise(p, 40, 9) - 0.5) * 0.012) * 0.92)
    # Inside of the shell: baked orange, seen when the cases open.
    inside = step(0.006, -0.012, _dome(p) + 0.030) * (np.einsum("ij,ij->i", n, p - SC) < 0)
    return mix(c, rgb("#a5462c"), inside)


def plate_paint(p, n, base):
    c, foot = glaze(p, n, base, 0.215)
    ax = np.abs(p[:, 0])
    c = mix(c, rgb(OXBLOOD), step(0.06, 0.0, np.abs(_dome(p))) * step(-0.25, -0.15, p[:, 1]) * 0.6)
    # A potter's mark: one brushed cream arc across the collar.
    arc = np.abs(np.hypot(p[:, 0], (p[:, 1] + 0.02) * 1.0) - 0.300 + (fbm(p, 9, 4) - 0.5) * 0.03)
    c = mix(c, rgb("#f3d3a0"), step(0.020, 0.010, arc) * step(0.35, 0.6, n[:, 2]) * step(0.22, 0.17, ax) * step(-0.14, -0.20, p[:, 1]) * 0.9)
    return c


def core_paint(p, n, base):
    """Cold clinker. All the light comes from the glow, so a cold kiln looks cold."""
    v = fbm(p, 9, 31)
    c = mix(base, rgb("#8a2f1c"), step(0.52, 0.70, v) * 0.7)
    return mix(c, rgb("#220c0e"), step(0.42, 0.30, v) * 0.85)


def core_glow(p):
    """Tier 1 is the long seam and the fire bed, tier 2 the collar seam. Tier 3 is the cracks."""
    return np.where((_plate(p) < 0.115) & (np.abs(p[:, 0]) > 0.030), 2 / 3, 1 / 3)


# ------------------------------------------------------------------ belly, legs, head
def leg(tag, hip, knee, ankle, r=1.0):
    h, k, a = (np.array(v, float) for v in (hip, knee, ankle))
    out = (a - h) * np.array([1, 1, 0])
    out /= np.linalg.norm(out)
    yaw = math.degrees(math.atan2(out[1], out[0]))
    return [
        cone(h, k, 0.100 * r, 0.090 * r, UMBER, "leg%s1_l" % tag, k=0.03),
        ellipsoid(k + np.array([0, 0, 0.008]), np.array([0.098, 0.090, 0.088]) * r, "#8a4f3a", "leg%s2_l" % tag, rot=(0, 0, yaw), k=0.020),
        cone(k, a + np.array([0, 0, 0.01]), 0.082 * r, 0.068 * r, UMBER, "leg%s2_l" % tag, k=0.02),
        ellipsoid((a[0] + out[0] * 0.022, a[1] + out[1] * 0.022, 0.044), (0.108 * r, 0.088 * r, 0.054), HORN, "foot%s_l" % tag, rot=(0, 0, yaw), k=0.020),
    ]


limbs = [ellipsoid((0, 0.115, 0.345), (0.425, 0.560, 0.165), UMBER, "body")]
limbs += mirror(leg("f", (0.215, -0.235, 0.345), (0.395, -0.375, 0.345), (0.475, -0.475, 0.090)) +
                leg("m", (0.300, 0.060, 0.345), (0.510, 0.055, 0.345), (0.610, 0.050, 0.090)) +
                leg("b", (0.255, 0.330, 0.345), (0.430, 0.470, 0.345), (0.505, 0.565, 0.090)))
limbs += [box((0, 0, -0.5), (2, 2, 0.5), HORN, "root", r=0.0, k=0.010, cut=True)]


def limb_paint(p, n, base):
    wob = fbm(p, 11, 2) - 0.5
    c = mix(base, rgb("#8a5146"), step(0.2, 0.95, n[:, 2] + wob * 0.4) * 0.55)
    c = mix(c, rgb("#2b1622"), step(0.1, -0.7, n[:, 2]) * 0.5)
    under = step(-0.35, -0.60, n[:, 2]) * step(0.42, 0.38, np.abs(p[:, 0])) * step(0.16, 0.18, p[:, 2])
    seg = np.abs(((p[:, 1] - 0.9 * p[:, 0] ** 2) * 4.6 % 1) - 0.5)
    c = mix(c, rgb("#9a6250"), under * step(0.24, 0.40, seg) * 0.75)
    c = mix(c, rgb("#1c0f16"), under * step(0.10, 0.03, seg) * 0.8)
    # Clay dust on the knees, soot on the feet.
    c = mix(c, rgb(CLAY), step(0.55, 1.0, n[:, 2] + wob * 0.7) * step(0.33, 0.40, p[:, 2]) * 0.50)
    return mix(c, rgb(HORN), step(0.130, 0.095, p[:, 2] + wob * 0.04) * 0.85)


face = [
    ellipsoid((0, -0.500, 0.440), (0.232, 0.205, 0.190), FACE, "head"),
    ellipsoid((0, -0.655, 0.375), (0.120, 0.070, 0.070), FACE, "head", k=0.05),
    ellipsoid((0, -0.500, 0.580), (0.140, 0.120, 0.060), UMBER, "head", k=0.04),
] + mirror([ellipsoid((0.130, -0.590, 0.402), (0.085, 0.075, 0.070), FACE, "head", k=0.04)])


def face_paint(p, n, base):
    ax = np.abs(p[:, 0])
    wob = fbm(p, 11, 2) - 0.5
    c = mix(rgb(FACE)[None] * np.ones((len(p), 1)), rgb("#f6cf98"), step(0.0, 0.9, n[:, 2]) * step(0.62, 0.45, p[:, 2]) * 0.5)
    # Umber cap comes down between the eyes in a soft point.
    cap = step(0.012, -0.012, 0.548 - 0.30 * np.maximum(0, 0.10 - ax) + ax * 0.10 + wob * 0.05 - p[:, 2] + 0.20 * (p[:, 1] + 0.60))
    c = mix(c, rgb(UMBER), cap)
    c = mix(c, rgb("#8a5146"), cap * step(0.4, 0.95, n[:, 2]) * 0.45)
    c = mix(c, rgb(UMBER), step(-0.42, -0.36, p[:, 1]) * 0.8)
    e = np.linalg.norm(np.stack([ax - 0.140, p[:, 1] + 0.640, p[:, 2] - 0.496], 1) / np.array([1, 1, 1.2]), axis=1)
    c = mix(c, rgb(UMBER), step(0.104, 0.088, e + wob * 0.02))
    c = mix(c, rgb("#cf8450"), step(0.080, 0.070, e))
    blush = np.linalg.norm(np.stack([ax - 0.185, p[:, 1] + 0.640, p[:, 2] - 0.390], 1), axis=1)
    c = mix(c, rgb("#d2503a"), step(0.060, 0.020, blush) * 0.65)
    m = np.abs(p[:, 2] - (0.352 + 2.6 * p[:, 0] ** 2)) < 0.0085
    return mix(c, rgb("#4a1a1c"), (m & (ax < 0.105) & (p[:, 1] < -0.55)) * 0.9)


HP = np.array([(0, -0.520, 0.540), (0, -0.665, 0.660), (0, -0.800, 0.820), (0, -0.855, 1.030), (0, -0.800, 1.240)])


def catmull(P, n):
    """Even samples along a smooth curve through P."""
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


_H = catmull(HP, 4)
_HR = np.interp(np.linspace(0, 1, len(_H)), [0, 0.2, 0.55, 0.85, 1], [0.118, 0.094, 0.070, 0.042, 0.016])
horn = [cone(_H[i], _H[i + 1], _HR[i], _HR[i + 1], HORN, "horn", k=0.02, flat=((1, 0, 0), 0.86)) for i in range(len(_H) - 1)]
horn += [torus((0, -0.575, 0.600), 0.098, 0.026, HORN, "horn", rot=(42, 0, 0), k=0.03)]


def horn_paint(p, n, base):
    c = mix(base, rgb("#6d4046"), step(0.0, 0.9, n[:, 2]) * 0.55)
    c = mix(c, rgb("#8f5a4c"), step(0.95, 1.22, p[:, 2]) * 0.55)
    ring = np.abs(((p[:, 2] + 0.35 * p[:, 1]) * 9 % 1) - 0.5)
    c = mix(c, rgb("#160c12"), step(0.10, 0.02, ring) * step(0.92, 0.70, p[:, 2]) * 0.6)
    return mix(c, rgb("#b98a72"), step(0.030, 0.010, np.abs(p[:, 0])) * step(0.1, -0.6, n[:, 1]) * 0.35)


antennae = mirror(tube([(0.150, -0.545, 0.570), (0.240, -0.620, 0.700), (0.335, -0.685, 0.740), (0.415, -0.745, 0.690)], [0.021, 0.015, 0.015], UMBER, ["ant1_l", "ant2_l"], n=6, k=0.01)
                  + [ellipsoid((0.425, -0.755, 0.683), (0.042, 0.034, 0.034), APRICOT, "ant2_l", rot=(0, 20, -40), k=0.010)])

EYE = np.array([0.140, -0.636, 0.496])
eyes = mirror([ellipsoid(EYE, (0.076, 0.066, 0.092), INK, "eye_l", rot=(-14, 0, 30))])


def eye_paint(p, n, base):
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - EYE
    c = mix(base, rgb("#b0452a"), step(0.0, -0.075, q[:, 2]) * 0.95)
    s = np.sign(p[:, 0])
    a = np.hypot(p[:, 0] - s * (EYE[0] + 0.012) + 0.012, q[:, 2] - 0.034)
    b = np.hypot(p[:, 0] - s * (EYE[0] + 0.018) - 0.016, q[:, 2] + 0.030)
    c = mix(c, rgb("#ffffff"), step(0.028, 0.020, a) * (n[:, 1] < 0.35))
    return mix(c, rgb("#ffd0a0"), step(0.013, 0.007, b) * (n[:, 1] < 0.35))


parts = [
    Part("cases", cases, voxel=0.015, tris=2400, paint=case_paint, rough=0.20, ao=0.7),
    Ribbons("cracks", cases, tris=600, paint=lambda p, n, b: np.ones((len(p), 1)) * rgb("#26090c"), glow=lambda p: np.ones(len(p)), rough=0.7, ao=0.0),
    Part("core", core, voxel=0.018, tris=620, paint=core_paint, glow=core_glow, rough=0.80, ao=0.15),
    Part("plate", plate, voxel=0.018, tris=640, paint=plate_paint, rough=0.22, ao=0.8),
    Part("limbs", limbs, voxel=0.018, tris=1920, paint=limb_paint, rough=0.50, soft=0.03),
    Part("face", face, voxel=0.015, tris=780, paint=face_paint, rough=0.48),
    Part("horn", horn, voxel=0.014, tris=460, paint=horn_paint, rough=0.30, ao=0.7),
    Part("antennae", antennae, voxel=0.010, tris=420, rough=0.45, ao=0.4),
    Part("eyes", eyes, voxel=0.008, tris=400, paint=eye_paint, rough=0.08, ao=0.3),
]

# ------------------------------------------------------------------ animation
SHUT = both("eye", l=(-0.010, 0.014, -0.012), s=(1, 1, 0.10))
OPEN = both("eye", l=(0, 0, 0), s=1)


def legs(**feet):
    """Foot offsets (outward, y, z) by corner: fl fr ml mr bl br. Missing feet stay planted."""
    d = {}
    for a in "fmb":
        for s, m in (("l", 1), ("r", -1)):
            x, y, z = feet.get(a + s, (0, 0, 0))
            d["foot%s_%s" % (a, s)] = {"l": (x * m, y, z)}
    return d


def cases_(a, tilt=0.45, l=0.0):
    """Open both wing cases by `a` degrees about their front hinges."""
    return both("case", (a * tilt, a * 0.42, -a), (0, 0, l))


def feel(a, b=None, out=0):
    """Antennae: lift in degrees (first joint, second joint) and outward sweep."""
    b = a if b is None else b
    return {**both("ant1", (-a, 0, out)), **both("ant2", (-b, 0, out))}


STAND = {
    "root": (0, 0, 0), "body": {"l": (0, 0, -0.025)}, "chest": (0, 0, 0), "head": (-9, 0, -8), "horn": (0, 0, 0),
    **cases_(0), **feel(0), **OPEN, **legs(),
}


def pose(**over):
    d = dict(STAND)
    d.update(over.pop("extra", {}))
    d.update(over)
    return d


def animate(cr):
    V = lambda z=0.0, y=0.0, x=0.0, r=(0, 0, 0), s=1: {"l": (x, y, z - 0.025), "r": r, "s": s}
    # A slow breath; twice a cycle the cases loosen and tick shut like cooling pottery.
    cr.clip("idle", 3.4, [
        (0.0, pose()),
        (0.60, {"body": V(0.014, 0, 0.008, (-1, 1.5, 0)), "chest": (-1.5, 0, 0), "head": (-10, 3, -11), "ant1_l": (-10, 0, 8), "ant2_l": (-6, 0, 10), "ant1_r": (6, 0, 4), "ant2_r": (12, 0, 0), **cases_(0)}),
        (0.98, cases_(5.5)), (1.05, cases_(-0.8)), (1.12, cases_(2.4)), (1.18, cases_(0)),
        (1.10, {"body": V(-0.008, 0, 0.010, (0.5, 1, 0)), "head": (-7, 2, -9), "ant1_l": (4, 0, -6), "ant2_l": (10, 0, -8), "ant1_r": (-8, 0, -10), "ant2_r": (-10, 0, -8)}),
        (1.62, {"body": V(-0.010, 0, -0.004, (1, 0, 0)), "chest": (1, 0, 0), "ant1_r": (4, 0, 6), "ant2_r": (12, 0, 8), "ant1_l": (-6, 0, 4), "ant2_l": (-10, 0, 0), **OPEN}),
        (1.70, SHUT), (1.80, OPEN),
        (2.15, {"body": V(0.013, 0, -0.010, (-1, -1.5, 0)), "chest": (-1.5, 0, 0), "head": (-11, -3, -5), **feel(-4, 6, 4), **cases_(0)}),
        (2.42, both("case", (1.6, 1.5, -3.6))), (2.48, cases_(-0.6)), (2.55, cases_(0)),
        (2.80, {"body": V(-0.006, 0, -0.004, (0.5, -0.5, 0)), "chest": (1, 0, 0), "head": (-8, 0, -8), "ant1_l": (6, 0, -4), "ant2_l": (8, 0, 6), "ant1_r": (-6, 0, 6), "ant2_r": (-8, 0, 6)}),
    ], loop=True)

    # Lands like a dropped pot: thud, cases clap open, then clack shut.
    cr.clip("summon", 0.6, [
        (0.0, pose(root={"s": 0.50, "l": (0, 0, 0.30), "r": (-14, 0, 40)}, body=V(0.03), head=(14, 0, 0), extra={**cases_(20), **feel(-30, -30)})),
        (0.20, {"root": {"s": 1.03, "l": (0, 0, 0.04), "r": (0, 0, -3)}, "head": (-14, 0, -4), **cases_(26), **feel(-24, -30)}),
        (0.27, {"root": {"s": (1.05, 1.05, 0.96), "l": (0, 0, 0), "r": (0, 0, 0)}, "body": V(-0.115, r=(3, 0, 0)), "head": (8, 0, -8), **cases_(18), **feel(24, 34), **SHUT}),
        (0.40, {"root": {"s": 1}, "body": V(0.022, r=(-2, 0, 0)), "head": (-14, 0, -8), **cases_(-1), **feel(-10, -16), **OPEN}),
        (0.46, cases_(3)),
        (0.6, pose()),
    ])

    # Scoop: horn low, shove under the target at 0.30, then toss it skyward.
    cr.clip("attack", 0.6, [
        (0.0, pose()),
        (0.12, {"body": V(-0.040, 0.115, 0, (5, 0, 0)), "chest": (7, 0, 0), "head": (17, 0, 0), "horn": (6, 0, 0), **feel(-26, -30, -16), **cases_(-1), **legs()}),
        (0.23, {"body": V(-0.040, -0.08, 0, (5, 0, 0)), "chest": (8, 0, 0), "head": (21, 0, 0), "horn": (8, 0, 0), **cases_(4)}),
        (0.30, {"body": V(-0.035, -0.200, 0, (0, 0, 0)), "chest": (4, 0, 0), "head": (12, 0, 0), "horn": (4, 0, 0), **feel(-34, -40, -10), **cases_(9),
                **legs(fl=(0.0, -0.07, 0), fr=(0, -0.07, 0))}),
        (0.38, {"body": V(0.045, -0.110, 0, (-13, 0, 0)), "chest": (-13, 0, 0), "head": (-30, 0, 0), "horn": (-7, 0, 0), **feel(14, 26, 6), **cases_(16), **legs(fl=(0.0, -0.05, 0.05), fr=(0, -0.05, 0.05))}),
        (0.48, {"body": V(-0.030, 0.010, 0, (3, 0, 0)), "chest": (3, 0, 0), "head": (-4, 0, -8), "horn": (0, 0, 0), **feel(-6, -8), **cases_(-1), **legs()}),
        (0.6, pose()),
    ])

    cr.clip("hit", 0.45, [
        (0.0, pose()),
        (0.07, {"body": V(-0.050, 0.100, -0.03, (-9, 8, 6)), "chest": (-4, 0, 4), "head": {"r": (-6, 8, 12), "l": (0, 0.05, -0.01)}, **SHUT, **cases_(13), **feel(34, 30, 10)}),
        (0.14, cases_(-1)), (0.18, cases_(7)),
        (0.24, {"body": V(-0.065, 0.030, 0.02, (4, -4, -3)), "chest": (3, 0, -2), "head": {"r": (6, -5, -12), "l": (0, 0.03, -0.01)}, **SHUT, **cases_(-1), **feel(-20, -26)}),
        (0.30, cases_(3)),
        (0.43, pose()),
    ])

    # Guard: slam to the ground, head in, lid shut. Only shell shows.
    TUCK = {"r": (13, 0, 0), "l": (0, 0.125, 0.030)}
    cr.clip("guard", 0.5, [
        (0.0, pose()),
        (0.05, {"body": V(0.035, 0, 0, (-3, 0, 0)), "head": (-12, 0, -6), **cases_(7)}),
        (0.11, {"body": V(-0.160, 0.02, 0, (1, 0, 0)), "chest": {"r": (7, 0, 0), "l": (0, 0.03, 0)}, "head": TUCK, "horn": (10, 0, 0), **cases_(-1.2, l=-0.008), **SHUT, **feel(40, 40, -20)}),
        (0.17, {"body": V(-0.140, 0.045, 0, (0, 0, 0)), **cases_(1.5)}),
        (0.22, {"body": V(-0.158, 0.030, 0, (1, 0, 0)), **cases_(-1.2, l=-0.008)}),
        (0.33, {"body": V(-0.156, 0.025, 0, (1, 0, 0)), "chest": {"r": (7, 0, 0), "l": (0, 0.03, 0)}, "head": TUCK, "horn": (10, 0, 0), **cases_(-1.2, l=-0.008), **SHUT, **feel(40, 40, -20)}),
        (0.49, pose()),
    ])

    # Fire up: press down, then the lid cracks open on the heat and shivers there.
    cr.clip("rise", 0.9, [
        (0.0, pose()),
        (0.15, {"body": V(-0.100, 0.02, 0, (3, 0, 0)), "chest": (5, 0, 0), "head": (14, 0, 0), **cases_(-1.2), **SHUT, **feel(26, 30)}),
        (0.33, {"body": V(0.050, 0.02, 0, (-9, 0, 0)), "chest": (-7, 0, 0), "head": (-24, 0, -6), "horn": {"r": (-4, 0, 0), "s": 1.08}, **cases_(31), **OPEN, **feel(-26, -18, 14)}),
        (0.40, cases_(26)), (0.46, cases_(30)), (0.52, cases_(27)),
        (0.58, {"body": V(0.036, 0.01, 0, (-6, 0, 0)), "chest": (-5, 0, 0), "head": (-19, 0, -8), "horn": {"r": (-3, 0, 0), "s": 1.06}, **cases_(29), **feel(-18, -22, 10)}),
        (0.72, {"body": V(-0.022, 0, 0, (1, 0, 0)), "chest": (1, 0, 0), "head": (-5, 0, -8), "horn": {"s": 1.0}, **cases_(-1), **feel(8, 12)}),
        (0.78, cases_(3)),
        (0.9, pose()),
    ])

    # Rain on hot clay: sag, and the shell ticks as it cools.
    cr.clip("wilt", 0.9, [
        (0.0, pose()),
        (0.12, {"body": V(0.012), "head": (-13, 0, -4), **feel(-10, -6), **cases_(6)}),
        (0.36, {"body": V(-0.105, 0.01, 0, (4, 0, 0)), "chest": (6, 0, 0), "head": (13, 0, 4), "horn": (5, 0, 0), **feel(44, 38, -6), **cases_(0), **both("eye", s=(1, 1, 0.45))}),
        (0.42, cases_(4)), (0.47, cases_(-0.5)), (0.53, cases_(2.8)), (0.58, cases_(-0.4)), (0.64, cases_(1.6)), (0.68, cases_(0)),
        (0.56, {"head": (14, 0, -7), **SHUT}),
        (0.68, {"body": V(-0.092, 0.01, 0, (3, 0, 0)), "chest": (5, 0, 0), "head": (13, 0, -6), "horn": (4, 0, 0), **feel(36, 32, -4), **both("eye", s=(1, 1, 0.5))}),
        (0.9, pose()),
    ])

    LOW = pose(body=V(-0.160, 0.01, 0, (1, 0, 0)), chest={"r": (4, 0, 0), "l": (0, 0.02, 0)}, head={"r": (11, 0, -6), "l": (0, 0.075, 0.005)}, horn=(3, 0, 0),
               extra={**SHUT, **feel(38, 34, -14), **cases_(0)})
    LOW2 = {**LOW, "body": V(-0.146, 0.01, 0, (0, 0, 0)), "head": {"r": (11, 0, -6), "l": (0, 0.070, 0.008)}, **feel(33, 28, -12), **cases_(1.6)}
    # Shape: stoke, throw the lid wide on the heat at 0.42, then bank the fire and settle.
    cr.clip("shape", 0.95, [
        (0.0, pose()),
        (0.22, {"body": V(-0.115, 0.03, 0, (3, 0, 0)), "chest": (5, 0, 0), "head": (14, 0, 0), **cases_(-1.2), **SHUT, **feel(34, 36, -10)}),
        (0.42, {"body": V(0.060, 0.03, 0, (-13, 0, 0)), "chest": (-9, 0, 0), "head": (-28, 0, 0), "horn": {"r": (-4, 0, 0), "s": 1.08}, **cases_(50), **OPEN, **feel(-30, -20, 16),
                **legs(fl=(0.02, 0, 0.05), fr=(0.02, 0, 0.05))}),
        (0.62, {"body": V(-0.060, 0.01, 0, (2, 0, 0)), "chest": (3, 0, 0), "head": (2, 0, -6), "horn": {"s": 1.0}, **cases_(6), **both("eye", s=(1, 1, 0.55)), **feel(10, 16), **legs()}),
        (0.70, cases_(-1)), (0.76, cases_(2.5)),
        (0.93, LOW),
    ])
    cr.clip("rest", 3.6, [(0.0, LOW), (1.7, LOW2), (2.62, cases_(1.0)), (2.68, cases_(-0.6)), (2.74, cases_(0.8)), (2.82, cases_(0))], loop=True)

    # Knocked onto its back, feet in the air.
    cr.clip("ko", 0.5, [
        (0.0, pose()),
        (0.09, {"root": {"r": (-16, 0, 0), "l": (0, 0.04, 0.17)}, "body": V(0.0, 0.04), "head": (-16, 0, 10), **SHUT, **cases_(10), **feel(34, 34), **legs(fl=(0.02, 0, 0.05), fr=(0.02, 0, 0.05))}),
        (0.16, {"root": {"r": (-50, 0, 3), "l": (0, 0.02, 0.62)}}),
        (0.24, {"root": {"r": (-92, 0, 6), "l": (0, 0.0, 0.95)}, **cases_(16), "head": (0, 0, 6), **legs(fl=(-0.05, 0.05, 0.10), fr=(-0.02, 0.02, 0.07), ml=(-0.08, 0, 0.06), mr=(-0.05, 0, 0.09), bl=(-0.04, -0.06, 0.05), br=(-0.03, -0.04, 0.08))}),
        (0.38, {"root": {"r": (-153, 0, 10), "l": (0, -0.05, 0.985)}, **cases_(-1), "head": (12, 0, 4), **feel(-10, -30), **legs(fl=(-0.13, 0.08, 0.16), fr=(-0.09, 0.05, 0.11), ml=(-0.17, 0, 0.12), mr=(-0.13, 0, 0.17), bl=(-0.10, -0.10, 0.11), br=(-0.12, -0.08, 0.15))}),
        (0.5, {"root": {"r": (-146, 0, 10), "l": (0, -0.05, 1.000)}, **cases_(0), "head": (8, 0, 4), **legs(fl=(-0.09, 0.05, 0.11), fr=(-0.13, 0.08, 0.16), ml=(-0.13, 0, 0.17), mr=(-0.17, 0, 0.12), bl=(-0.12, -0.08, 0.15), br=(-0.10, -0.10, 0.11))}),
    ])

    # Drum dance: stamp left, stamp right, cases clapping, horn high.
    cr.clip("win", 1.1, [
        (0.0, pose()),
        (0.12, {"body": V(-0.070, 0, 0, (2, 0, 0)), "chest": (3, 0, 0), "head": (6, 0, 0), **cases_(0), **feel(16, 20)}),
        (0.26, {"body": V(0.040, 0, -0.035, (-6, -7, 0)), "chest": (-6, 0, 6), "head": (-22, 8, 8), **cases_(20), **feel(-24, -18, 10), **legs(fl=(0.0, -0.02, 0.12), ml=(0, 0, 0.05))}),
        (0.38, {"body": V(-0.050, 0, 0.0, (2, 0, 0)), "chest": (2, 0, 0), "head": (-4, 0, 0), **cases_(-1), **feel(18, 24), **legs()}),
        (0.52, {"body": V(0.040, 0, 0.035, (-6, 7, 0)), "chest": (-6, 0, -6), "head": (-22, -8, -14), **cases_(20), **feel(-24, -18, 10), **legs(fr=(0.0, -0.02, 0.12), mr=(0, 0, 0.05))}),
        (0.64, {"body": V(-0.060, 0, 0, (3, 0, 0)), "chest": (3, 0, 0), "head": (6, 0, -4), **cases_(-1), **feel(18, 24), **legs(), **OPEN}),
        (0.80, {"body": V(0.055, 0.02, 0, (-12, 0, 0)), "chest": (-9, 0, 0), "head": (-28, 0, -6), "horn": {"r": (-4, 0, 0), "s": 1.06}, **cases_(26), **feel(-28, -24, 14), **SHUT}),
        (0.96, {"body": V(-0.018, 0, 0, (1, 0, 0)), "chest": (1, 0, 0), "head": (-6, 0, -8), "horn": {"s": 1.0}, **cases_(-1), **feel(8, 10), **OPEN}),
        (1.02, cases_(2.5)),
        (1.1, pose()),
    ])

    # Look: the antennae read the air on each side before the head commits.
    cr.clip("look", 2.0, [
        (0.0, pose()),
        (0.22, {"ant1_l": (-16, 0, 26), "ant2_l": (-10, 0, 20), "ant1_r": (10, 0, 0), "head": (-9, 0, -4)}),
        (0.48, {"body": V(0.008, 0, 0.012, (0, 1.5, 3)), "chest": (0, 0, 6), "head": (-13, -9, 22), "ant1_l": (-4, 0, 10), "ant2_l": (14, 0, 6), "ant1_r": (-14, 0, 10), "ant2_r": (-12, 0, 0), **OPEN}),
        (0.80, {"head": (-14, -10, 23), "ant1_l": (-12, 0, 16), "ant2_l": (-8, 0, 10), **OPEN, **cases_(0)}), (0.87, SHUT), (0.95, OPEN),
        (0.90, cases_(4)), (0.97, cases_(-0.5)), (1.04, cases_(0)),
        (1.18, {"body": V(-0.030, -0.02, 0, (4, 0, 0)), "chest": (6, 0, 0), "head": (16, 0, 0), "ant1_l": (22, 0, -8), "ant2_l": (26, 0, -10), "ant1_r": (14, 0, 8), "ant2_r": (30, 0, 6)}),
        (1.30, {"ant1_l": (10, 0, 4), "ant2_l": (12, 0, 4), "ant1_r": (26, 0, 8), "ant2_r": (22, 0, 10)}),
        (1.62, {"body": V(0.008, 0, -0.012, (0, -1.5, -3)), "chest": (0, 0, -6), "head": (-13, 7, -24), "ant1_r": (-16, 0, -20), "ant2_r": (-10, 0, -14), "ant1_l": (-8, 0, -6), "ant2_l": (8, 0, 0)}),
        (2.0, pose()),
    ])


CLIPS = {"idle": (0, 0.6, 0.98, 1.62, 2.42), "summon": (0, 0.12, 0.2, 0.27, 0.4), "attack": (0.12, 0.23, 0.3, 0.38, 0.48), "hit": (0, 0.07, 0.14, 0.24, 0.36),
         "guard": (0.05, 0.11, 0.2, 0.33, 0.42), "rise": (0.15, 0.25, 0.33, 0.52, 0.72), "wilt": (0.12, 0.27, 0.36, 0.56, 0.75), "shape": (0.22, 0.32, 0.42, 0.62, 0.93),
         "rest": (0, 0.9, 1.7, 2.62), "ko": (0.09, 0.17, 0.24, 0.38, 0.5), "win": (0.12, 0.26, 0.38, 0.52, 0.8), "look": (0.22, 0.48, 0.9, 1.18, 1.62)}

cr = Crew("beetle", parts, bones)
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
        preview(cr, os.path.join(shots, "beetle_turn.png"), "idle", (0, 1.3), yaws=(-25, 100), px=640)
    for c in [c for c in CLIPS if c in want]:
        preview(cr, os.path.join(shots, "beetle_%s.png" % c), c, CLIPS[c], yaws=(-25, 100), px=300)
else:
    cr.export()
