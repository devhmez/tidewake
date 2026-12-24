"""Plants, shells, lanterns and vines for the islands. Tiny vertex-painted shapes
gathered into one mesh per weather, each growing from its own pivot."""
import math
import numpy as np
from island_kit import *

U = lambda r, a, b: float(r.uniform(a, b))


def room(x, z):
    """How tall something may be here without hiding a crew behind it."""
    for cx, cz in PADS:
        if abs(x - cx) < 0.98 and z > cz:
            return 0.30
    return 0.60


class Garden:
    def __init__(self, body, H, seed, keep=()):
        self.body, self.H = body, H
        self.rng = np.random.default_rng(seed)
        self.keep = list(keep)      # (x, z, r) areas to leave alone

    def free(self, x, z, r):
        return self.body.clear(x, z, r) and all(math.hypot(x - a, z - b) > c + r for a, b, c in self.keep)

    def y(self, x, z):
        return height_at(self.H, x, z)

    def spots(self, n, r=0.06, gap=0.2, u=(0.0, 0.87), low=None, high=None, tall=0.0, near=None, taken=None):
        """Up to n random free places. low/high bound the ground height."""
        out = []
        taken = [] if taken is None else taken
        for _ in range(n * 160):
            if len(out) >= n:
                break
            if near:
                c = near[int(self.rng.integers(len(near)))]
                x, z = c[0] + self.rng.normal(0, c[2]), c[1] + self.rng.normal(0, c[2])
            else:
                x, z = U(self.rng, -RX, RX), U(self.rng, -RZ, RZ)
            q = math.hypot(x / RX, z / RZ)
            if not (u[0] < q < u[1]) or not self.free(x, z, r) or room(x, z) < tall:
                continue
            y = self.y(x, z)
            if (low is not None and y < low) or (high is not None and y > high):
                continue
            if any(math.hypot(x - a, z - b) < gap for a, b in out + taken):
                continue
            out.append((x, z))
        return out

    def rim(self, n, gap=0.12):
        out = []
        for _ in range(n * 60):
            if len(out) >= n:
                break
            a = U(self.rng, 0, 2 * math.pi)
            if self.body.near_notch(a) < 0.14:
                continue
            x, z = self.body.ring(a, U(self.rng, 0.87, 0.965))
            if self.y(x, z) > 0.02 and all(math.hypot(x - p, z - q) > gap for p, q in out) and self.body.clear(x, z, 0.03):
                out.append((x, z))
        return out


# ------------------------------------------------------------------ wet
def reeds(S, r, x, y, z, tall, n=8, heads=3, c0="#2f6b34", c1="#a9cf55"):
    S.at(x, y - 0.02, z)
    c0, c1 = rgb(c0), rgb(c1)
    for i in range(n):
        a = U(r, 0, 6.28)
        S.piv = (x, y - 0.02, z)
        off = np.array([math.cos(a), 0, math.sin(a)]) * U(r, 0.0, 0.05)
        S.piv = (x + off[0], y - 0.02, z + off[2])
        S.blade(tall * U(r, 0.55, 1.0), tall * U(r, 0.12, 0.42), a, U(r, 0.014, 0.020), c0 * U(r, 0.85, 1.1), c1 * U(r, 0.85, 1.1), 4, U(r, 0.3, 1.0))
    S.piv = (x, y - 0.02, z)
    for i in range(heads):
        a, h = U(r, 0, 6.28), tall * U(r, 0.8, 1.12)
        d = np.array([math.cos(a), 0, math.sin(a)])
        b, t = d * 0.02, d * tall * 0.16 + np.array([0, h, 0])
        S.tube([b, (b + t) / 2 + d * -0.01, t], [0.007, 0.006], c0, rgb("#7fa24a"), 4)
        u = (t - b) / np.linalg.norm(t - b)
        S.tube([t - u * 0.10, t - u * 0.085, t - u * 0.02, t], [0.008, 0.020, 0.020, 0.008], rgb("#5a3118"), rgb("#8c5227"), 6, (0.85, 1))
        S.tube([t, t + u * 0.05], [0.006, 0.002], rgb("#d7c27a"), rgb("#f0e0a0"), 3, (1, 1))


def lily(S, r, x, z, size, bloom=None):
    S.at(x, WATER_Y + 0.006, z)
    a0, n = U(r, 0, 6.28), 11
    c0, c1 = rgb("#2f8a4c"), rgb("#86d06a")
    V, C = [(0, 0.002, 0)], [c1 * 1.05]
    for k in range(n + 1):
        a = a0 + 0.28 + (2 * math.pi - 0.56) * k / n
        for q, h in ((0.62, 0.001), (1.0, 0.010)):
            s = size * q * U(r, 0.95, 1.04)
            V.append((math.cos(a) * s, h, math.sin(a) * s))
            C.append(mix(c0, c1, 0.75 if q < 0.8 else (0.05 if k % 2 else 0.35)))
    F = []
    for k in range(n):
        i = 1 + k * 2
        F += [(0, i + 2, i), (i, i + 2, i + 3, i + 1)]
    S.add(V, F, np.array(C), 0.35)
    if bloom is not None:
        c = rgb(bloom)
        q = np.array([math.cos(a0 + 3.1), 0, math.sin(a0 + 3.1)]) * size * 0.25
        for ring, (m, l, up) in enumerate(((7, 0.052, 0.022), (5, 0.036, 0.042))):
            for k in range(m):
                a = 2 * math.pi * (k + 0.5 * ring) / m
                d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
                b = q + np.array([0, 0.012, 0])
                S.add([b, b + d * l * 0.6 + s * 0.016 + np.array([0, up * 0.55, 0]), b + d * l + np.array([0, up, 0]),
                       b + d * l * 0.6 - s * 0.016 + np.array([0, up * 0.55, 0])], [(0, 1, 2, 3)],
                      np.array([c * 0.75, c, np.minimum(c * 1.15, 1), c]), 0.35)
        S.ball(q + np.array([0, 0.03, 0]), 0.013, rgb("#ffe08a"), rgb("#e0a53a"), 3, 5, 0.35)


def coral(S, r, x, y, z, size, c, kind):
    S.at(x, y - 0.01, z)
    c = rgb(c)
    dark, light = c * np.array([0.62, 0.50, 0.66]), np.minimum(c * 1.15 + 0.12, 1)
    if kind == "branch":
        for i in range(6):
            a = 6.28 * i / 6 + U(r, -0.4, 0.4)
            d = np.array([math.cos(a), 0, math.sin(a)])
            h = size * U(r, 0.7, 1.05)
            m, t = d * size * 0.22 + np.array([0, h * 0.5, 0]), d * size * U(r, 0.30, 0.5) + np.array([0, h, 0])
            S.tube([d * 0.008, m, t], [0.024, 0.019, 0.013], dark, c, 5, (0, 0.15))
            S.ball(t, 0.018, light, c, 3, 5, 0.15)
            if i % 2:
                t2 = m + d * size * 0.28 + np.array([0, h * 0.18, 0])
                S.tube([m, t2], [0.016, 0.011], c, c, 4, (0.05, 0.15))
                S.ball(t2, 0.015, light, c, 2, 5, 0.15)
    elif kind == "brain":
        S.ball((0, size * 0.22, 0), (size * 0.55, size * 0.42, size * 0.5), light, dark, 5, 10, 0, bump=0.14)
        S.ball((size * 0.45, size * 0.10, size * 0.2), size * 0.28, light, dark, 4, 8, 0, 0.8, 0.16)
    elif kind == "fan":
        a0 = U(r, -0.5, 0.5)
        s = np.array([math.cos(a0), 0, math.sin(a0)])
        for i in range(7):
            q = (i - 3) / 3
            t = s * size * 0.72 * q + np.array([0, size * (1.05 - 0.45 * q * q), 0])
            S.tube([(0, 0, 0), s * size * 0.30 * q + np.array([0, size * 0.5, 0]), t], [0.017, 0.013, 0.010], dark, light, 4, (0, 0.6))
        S.tube([s * -size * 0.42 + np.array([0, size * 0.60, 0]), np.array([0, size * 0.66, 0]), s * size * 0.42 + np.array([0, size * 0.60, 0])], [0.009, 0.009], c, c, 4, (0.3, 0.3))
    else:   # sponge tubes
        for i in range(4):
            a = 6.28 * i / 4 + U(r, -0.3, 0.3)
            b = np.array([math.cos(a), 0, math.sin(a)]) * size * 0.2
            h = size * U(r, 0.55, 1.1)
            t = b * 1.5 + np.array([0, h, 0])
            S.tube([b, t], [0.021, 0.030], dark, light, 7, (0, 0.1), cap=False)
            S.tube([t + np.array([0, 0.0, 0]), t - np.array([0, 0.03, 0])], [0.029, 0.005], dark * 0.5, dark * 0.3, 7, (0.1, 0.1))


def weed(S, r, x, y, z, tall):
    S.at(x, y - 0.01, z)
    for i in range(5):
        a = U(r, 0, 6.28)
        S.blade(tall * U(r, 0.7, 1.1), tall * 0.5, a, 0.014, rgb("#1f6b4f"), rgb("#5fc07a"), 4, 0.8, 1.0)


def tuft(S, r, x, y, z, tall, c0, c1, n=7, flower=None):
    S.at(x, y - 0.012, z)
    c0, c1 = rgb(c0), rgb(c1)
    for i in range(n):
        a = 6.28 * i / n + U(r, -0.4, 0.4)
        S.blade(tall * U(r, 0.6, 1.1), tall * U(r, 0.25, 0.75), a, U(r, 0.009, 0.013), c0 * U(r, 0.85, 1.1), c1 * U(r, 0.88, 1.08), 3, U(r, 0.4, 1.1), 0.7)
    if flower is not None:
        for i in range(int(r.integers(2, 4))):
            a = U(r, 0, 6.28)
            t = np.array([math.cos(a) * tall * 0.4, tall * U(r, 0.8, 1.15), math.sin(a) * tall * 0.4])
            S.tube([(0, 0, 0), t], [0.004, 0.003], c0, c1, 3, (0, 0.7))
            S.ball(t, (0.016, 0.010, 0.016), rgb(flower), rgb(flower) * 0.8, 2, 5, 0.7)


# ------------------------------------------------------------------ dry
def cactus(S, r, x, y, z, size, kind="barrel", bloom="#ff5f97"):
    S.at(x, y - 0.012, z)
    dark, light = rgb("#4c6b3e"), rgb("#a9bd6d")

    def column(base, axis, rad, h, sides=14, rings=6, dome=0.55):
        base, axis = np.array(base, float), np.array(axis, float) / np.linalg.norm(axis)
        u = np.cross(axis, [0.3, 0.1, 0.9])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        V, C = [], []
        for i in range(rings + 1):
            t = i / rings
            q = rad * (0.86 + 0.14 * math.sin(t * 3.1)) * (math.sqrt(max(0, 1 - max(0, (t - dome) / (1 - dome)) ** 2)))
            for k in range(sides):
                a = 6.283 * k / sides
                m = 1.0 if k % 2 == 0 else 0.80
                V.append(base + axis * h * t + (u * math.cos(a) + v * math.sin(a)) * max(q, 0.002) * m)
                C.append(mix(dark, light, (0.85 if k % 2 == 0 else 0.05) * (0.6 + 0.4 * t)))
        F = [(i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k, i * sides + k) for i in range(rings) for k in range(sides)]
        S.add(V, F, np.array(C), 0.0)
        return base + axis * h
    if kind == "barrel":
        tops = [column((0, 0, 0), (0, 1, 0), size * 0.50, size * 0.82)]
        if r.random() < 0.7:
            a = U(r, 0, 6.28)
            tops.append(column((math.cos(a) * size * 0.62, 0, math.sin(a) * size * 0.62), (0, 1, 0), size * 0.28, size * 0.45, 10, 5))
    else:
        top = column((0, 0, 0), (0.05, 1, 0), size * 0.17, size, 10, 7, 0.8)
        tops = [top]
        for sg, h in ((1, 0.38), (-1, 0.55)):
            d = np.array([sg, 0, U(r, -0.4, 0.4)])
            b = np.array([0, size * h, 0])
            e = b + d * size * 0.27 + np.array([0, size * 0.05, 0])
            S.tube([b, b + d * size * 0.17, e], [size * 0.10, size * 0.10], dark, mix(dark, light, 0.5), 7, (0, 0), cap=False)
            tops.append(column(e - np.array([0, size * 0.06, 0]), (0, 1, 0), size * 0.115, size * U(r, 0.30, 0.42), 10, 5, 0.6))
    for t in tops[:2]:
        for k in range(5):
            a = 6.28 * k / 5
            d = np.array([math.cos(a), 0, math.sin(a)])
            S.add([t, t + d * 0.018 + np.array([0, 0.012, 0]) + np.array([-d[2], 0, d[0]]) * 0.008, t + d * 0.028 + np.array([0, 0.022, 0]),
                   t + d * 0.018 + np.array([0, 0.012, 0]) - np.array([-d[2], 0, d[0]]) * 0.008], [(0, 1, 2, 3)], rgb(bloom) * U(r, 0.9, 1.05))
        S.ball(t + np.array([0, 0.012, 0]), 0.009, rgb("#ffe08a"), None, 2, 5)


def thorn(S, r, x, y, z, size):
    S.at(x, y - 0.012, z)
    c0, c1 = rgb("#5a3b2c"), rgb("#b98c5e")
    for i in range(9):
        a, e = 6.28 * i / 9 + U(r, -0.3, 0.3), U(r, 0.5, 1.25)
        d = np.array([math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)])
        t = d * size * U(r, 0.7, 1.05)
        m = t * 0.5 + r.normal(0, size * 0.07, 3)
        S.tube([(0, 0, 0), m, t], [0.011, 0.008, 0.003], c0, c1, 3, (0, 0.3))
        for _ in range(2):
            f = m + (t - m) * U(r, 0, 0.6)
            S.tube([f, f + r.normal(0, 1, 3) * size * 0.16 + d * size * 0.2], [0.006, 0.002], c0, c1, 3, (0.15, 0.35))


def bones(S, r, x, y, z, size, yaw):
    """Skeleton of an ordinary little fish, bleached by the sun."""
    S.at(x, y + 0.006, z)
    c0, c1 = rgb("#cdbb98"), rgb("#fff6e0")
    m = rot_y(yaw)
    q = lambda *a: m @ np.array(a) * size
    S.tube([q(-0.36, 0.06, 0), q(0, 0.10, 0), q(0.42, 0.05, 0)], [0.012, 0.012, 0.007], c1, c0, 5, (0, 0))
    S.ball(q(-0.50, 0.07, 0), (0.16 * size, 0.09 * size, 0.11 * size), c1, c0, 4, 8)
    S.ball(q(-0.53, 0.13, 0.05), 0.028 * size, rgb("#4a3a30"), None, 2, 5)
    for i in range(6):
        t = -0.24 + i * 0.105
        w = 0.20 * math.sin(math.pi * (0.25 + i / 8))
        for sg in (-1, 1):
            S.tube([q(t, 0.095, 0), q(t + 0.05, 0.10, sg * w * 0.7), q(t + 0.09, 0.0, sg * w)], [0.0075, 0.0065, 0.004], c1, c0, 4, (0, 0))
    for sg in (-1, 0.2, 1):
        S.tube([q(0.42, 0.05, 0), q(0.60, 0.04, 0.17 * sg)], [0.010, 0.005], c1, c0, 4, (0, 0))


def shell(S, r, x, y, z, size, kind):
    S.at(x, y, z)
    yaw = U(r, 0, 6.28)
    m = rot_y(yaw)
    if kind == "fan":
        V, C = [m @ np.array([0, 0.006, 0])], [rgb("#c98a68")]
        n = 10
        for k in range(n + 1):
            a = -1.15 + 2.3 * k / n
            for q in (0.55, 1.0):
                rr = size * q * (1.0 if k % 2 else 0.93)
                h = size * (0.36 * math.sin(q * 2.6) + 0.10) * (1.12 if k % 2 else 0.95)
                V.append(m @ np.array([math.sin(a) * rr, h * 0.8, math.cos(a) * rr]))
                C.append(rgb("#fff0dc") if k % 2 else (rgb("#e8a584") if q < 0.8 else rgb("#f2c6a8")))
        F = []
        for k in range(n):
            i = 1 + 2 * k
            F += [(0, i, i + 2), (i, i + 1, i + 3, i + 2)]
        S.add(V, F, np.array(C))
    elif kind == "star":
        V, C = [(0, size * 0.32, 0)], [rgb("#f0a259")]
        for k in range(10):
            a = 6.283 * k / 10 + yaw
            q = size if k % 2 == 0 else size * 0.40
            V.append((math.cos(a) * q, 0.004 if k % 2 == 0 else 0.012, math.sin(a) * q))
            C.append(rgb("#ffd9a0") if k % 2 == 0 else rgb("#c9643a"))
        S.add(V, [(0, 1 + (k + 1) % 10, 1 + k) for k in range(10)], np.array(C))
    else:   # spiral
        for k in range(6):
            t = k / 5
            c = mix(rgb("#fff0dc"), rgb("#c97f5a"), (k % 2) * 0.7)
            S.ball(m @ np.array([size * (0.9 * t - 0.3), size * 0.42 * (1 - t * 0.75), 0]), size * 0.46 * (1 - t * 0.82), c, c * 0.75, 4, 7)


# ------------------------------------------------------------------ always there
def lantern(S, r, x, y, z, tall=0.24, lean=(0.03, 0.0), arm=0.085, yaw=0.0):
    """Crooked post with a small storm lantern. Returns the lamp position."""
    S.at(x, y - 0.03, z)
    w0, w1 = rgb("#4a382e"), rgb("#8d6f52")
    top = np.array([lean[0], tall + 0.03, lean[1]])
    S.tube([(0, 0, 0), top * 0.5 + np.array([0.006, 0, -0.004]), top], [0.017, 0.014, 0.012], w0, w1, 6, (0, 0))
    d = np.array([math.cos(yaw), 0, math.sin(yaw)])
    e = top + d * arm + np.array([0, 0.004, 0])
    S.tube([top - d * 0.025 - np.array([0, 0.012, 0]), top + np.array([0, 0.008, 0]), e], [0.009, 0.009, 0.007], w0, w1, 5, (0, 0))
    c = e - np.array([0, 0.088, 0])
    lamp(S, c)
    return (x + c[0], y - 0.03 + c[1], z + c[2])


def lamp(S, c, s=1.45):
    c = np.array(c, float)
    iron_, gold = rgb("#2e2c33"), rgb("#a87a3a")
    S.tube([c + np.array([0, 0.062, 0]) * s, c + np.array([0, 0.045, 0]) * s], [0.003 * s, 0.003 * s], iron_, iron_, 4, (0, 0))
    S.tube([c + np.array([0, 0.050, 0]) * s, c + np.array([0, 0.030, 0]) * s], [0.007 * s, 0.034 * s], gold, gold * 0.8, 7, (0, 0))
    S.ball(c, (0.026 * s, 0.032 * s, 0.026 * s), rgb("#fff3d8"), None, 4, 7, 0, a=1.0)
    S.tube([c - np.array([0, 0.026, 0]) * s, c - np.array([0, 0.042, 0]) * s], [0.028 * s, 0.026 * s], gold, iron_, 7, (0, 0))


def vine(S, r, body, a, length, c0="#2f5a34", c1="#7fae4c"):
    """Creeper that hangs over the rim."""
    x, z = body.ring(a, 0.985)
    out = np.array([x / RX ** 2, 0, z / RZ ** 2])
    out /= np.linalg.norm(out)
    S.at(x, 0.10, z)
    pts = [np.array([0, 0, 0]) - out * 0.10, out * 0.05 + np.array([0, 0.015, 0]), out * 0.085 + np.array([0, -length * 0.35, 0]), out * 0.05 + np.array([U(r, -0.05, 0.05), -length, U(r, -0.03, 0.03)])]
    P = bezier(pts, 7)
    S.tube(P, [0.010, 0.004], rgb(c0), rgb(c0), 4, (0, 0.8))
    for i in range(1, 8):
        for sg in (-1, 1):
            t = np.array([-out[2], 0, out[0]]) * sg
            l = 0.040 * (1.15 - 0.09 * i) * U(r, 0.8, 1.2)
            p = P[i]
            q = t * l + out * l * 0.7 + np.array([0, -l * 0.35, 0])
            n = np.array([0, 1, 0]) * l * 0.45
            c = mix(rgb(c0), rgb(c1), U(r, 0.2, 1.0))
            S.add([p, p + q * 0.55 + n, p + q, p + q * 0.55 - n], [(0, 1, 2, 3)], np.array([c * 0.8, c, c * 1.1, c * 0.9]), 0.1 * i)


def root(S, r, body, a, length, u=0.93, y=-0.30):
    x, z = body.ring(a, u)
    out = np.array([x, 0, z]) / math.hypot(x, z)
    S.at(x, y, z)
    side = np.array([-out[2], 0, out[0]])
    p = [np.array([0, 0.0, 0]) - out * 0.05, out * 0.11 + side * U(r, -0.1, 0.1) + np.array([0, -length * 0.25, 0]),
         -out * 0.02 + side * U(r, -0.16, 0.16) + np.array([0, -length * 0.7, 0]), out * 0.03 + side * U(r, -0.2, 0.2) + np.array([0, -length, 0])]
    P = bezier(p, 8)
    S.tube(P, [0.040, 0.026, 0.006], rgb("#33271f"), rgb("#6b533c"), 5, (0, 0.3), wob=0.3)
    for i in (3, 5):
        q = P[i] + side * U(r, -0.12, 0.12) + out * 0.03 + np.array([0, -0.12, 0])
        S.tube([P[i], (P[i] + q) / 2 + out * 0.02, q], [0.015, 0.004], rgb("#453528"), rgb("#6b533c"), 4, (0.1, 0.4))


def pebbles(S, G, n, c=("#4c5a78", "#8a97b0", "#7d6a58")):
    r = G.rng
    for x, z in G.spots(n, 0.03, 0.07, (0, 0.9)):
        s = U(r, 0.012, 0.032)
        S.at(x, G.y(x, z), z)
        k = rgb(c[int(r.integers(len(c)))])
        S.ball((0, s * 0.3, 0), (s * U(r, 0.9, 1.5), s * 0.75, s), k * 1.15, k * 0.6, 3, 6, 0, bump=0.3)


# ------------------------------------------------------------------ default planting
def plant(G, reed_at, corals, wet_mix=1.0, flower="#fff2c4", bloom=("#ffd0e6", "#fff4e0"), lilies=12, extra=None):
    """The same places carry reeds when wet and straw when dry."""
    r = G.rng
    W, D = Sprigs(3), Sprigs(4)
    taken = []
    for x, z, tall in reed_at:
        y = G.y(x, z)
        tall = min(tall, room(x, z))
        reeds(W, r, x, y, z, tall, 9 if tall > 0.32 else 7, 3 if tall > 0.32 else 0)
        tuft(D, r, x + 0.03, y, z + 0.02, tall * 0.62, "#8a5f2a", "#ecc978", 9)
        taken.append((x, z))
    for i, (x, z) in enumerate(G.spots(corals, 0.07, 0.19, (0, 0.86), low=-0.13, high=0.0, taken=taken)):
        taken.append((x, z))
        kind = ("branch", "brain", "fan", "sponge")[i % 4]
        c = ("#ff4f86", "#ffb02e", "#b46bff", "#ff7a3d", "#ff86c2", "#ffd84f")[int(r.integers(6))]
        y = G.y(x, z)
        coral(W, r, x, y, z, U(r, 0.13, 0.17) + max(0, -y) * 1.0, c, kind)
    pads_ = []
    seeds = G.spots(4, 0.12, 0.7, (0, 0.80), high=-0.05)
    near = [(x, z, 0.17) for x, z in seeds]
    for i, (x, z) in enumerate(G.spots(lilies, 0.10, 0.17, (0, 0.84), high=-0.015, near=near)):
        lily(W, r, x, z, U(r, 0.065, 0.110), bloom[i % len(bloom)] if i % 3 == 0 else None)
        pads_.append((x, z))
    for x, z in G.spots(7, 0.05, 0.16, (0, 0.88), high=-0.02, taken=taken):
        weed(W, r, x, G.y(x, z), z, U(r, 0.09, 0.15))
    rim = G.rim(30)
    for i, (x, z) in enumerate(rim):
        y, t = G.y(x, z), U(r, 0.07, 0.12)
        tuft(W, r, x, y, z, t, "#3b7a35", "#b5d65c", 6, flower if i % 3 == 0 else None)
        if i % 2 == 0:
            tuft(D, r, x, y, z, t * 0.85, "#9a6d31", "#efcf86", 4)
    # dry
    kinds = 0
    for x, z in G.spots(7, 0.09, 0.42, (0.35, 0.86), taken=taken):
        taken.append((x, z))
        tall = room(x, z)
        k = "arms" if (tall > 0.4 and kinds < 2) else "barrel"
        kinds += k == "arms"
        cactus(D, r, x, G.y(x, z), z, U(r, 0.34, 0.42) if k == "arms" else U(r, 0.13, 0.20), k)
    for x, z in G.spots(5, 0.08, 0.4, (0.3, 0.88), taken=taken):
        taken.append((x, z))
        thorn(D, r, x, G.y(x, z), z, U(r, 0.15, 0.22))
    for i, (x, z) in enumerate(G.spots(13, 0.05, 0.2, (0, 0.88), taken=taken)):
        shell(D, r, x, G.y(x, z), z, U(r, 0.045, 0.075), ("fan", "star", "spiral")[i % 3])
    for i, (x, z) in enumerate(G.spots(9, 0.05, 0.2, (0, 0.88), taken=taken)):
        tuft(D, r, x, G.y(x, z), z, U(r, 0.10, 0.18), "#8a5f2a", "#e8c26c", 7)
    return W, D, taken


def fittings(G, posts, vines, roots):
    """Lantern posts, creepers, roots and pebbles. Returns the mesh builder."""
    r = G.rng
    S = Sprigs(9, trim=True)
    for a, tall, yaw in posts:
        x, z = G.body.ring(math.radians(a), 0.935)
        y = max(G.y(x, z), 0.08)
        if tall < 0.2:      # in front of a crew the lamp just stands on the stones
            S.at(x, y, z)
            lamp(S, (0, 0.052, 0), 1.35)
            S.tube([(-0.026, 0.085, 0), (-0.018, 0.128, 0), (0.018, 0.128, 0), (0.026, 0.085, 0)], [0.004, 0.004], rgb("#2e2c33"), rgb("#2e2c33"), 4, (0, 0))
        else:
            lantern(S, r, x, y, z, tall, (U(r, -0.03, 0.03), U(r, -0.02, 0.02)), 0.08, math.radians(yaw))
    for a, l in vines:
        vine(S, r, G.body, math.radians(a), l)
    for a, l in roots:
        root(S, r, G.body, math.radians(a), l)
    pebbles(S, G, 36)
    return S


def post_lamps(posts, tall_pool=0.75):
    """Lamp positions for the baked light pools, before the final heights are known."""
    out = []
    for a, tall, yaw in posts:
        x, z = RX * 0.935 * math.cos(math.radians(a)), RZ * 0.935 * math.sin(math.radians(a))
        d = math.radians(yaw)
        out.append(((x + 0.08 * math.cos(d), 0.14 + tall - 0.06, z + 0.08 * math.sin(d)) if tall >= 0.2 else (x, 0.24, z), tall_pool))
    return out
