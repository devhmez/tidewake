"""Signal Spires: one design per seat so colour is never the only cue.

  Blender --background --python art/world/spire.py
spire_0 is six-sided with a round halo about a lozenge crystal.
spire_1 is square, turned like rope, with four tines about a tall shard.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from props_kit import *

FAST = "--fast" in sys.argv


def finishes():
    fine = dict(ao=.10, edge=.008, scale=2.2)
    return (paint("brass", **{**BRASS, **fine}),
            paint("slate", "#2c3d66", "#0d1430", "#8198c8", rough=.62, kind="stone", vary=.3, wear=.85, **fine),
            paint("pale", "#4b608f", "#18213f", "#a9bce4", rough=.6, kind="stone", vary=.3, wear=.8, **fine),
            paint("rune", "#dfe6f2", "#c8d2e8", "#ffffff", glow=1.0, vary=.05, wear=.1, ao=.02))


def prism(rows, sides, mat, turn=0.0, twist=None, smooth=25):
    """Faceted shaft from [(radius, z)]; `twist(z)` in degrees rotates each row."""
    V, F = [], []
    for r, z in rows:
        for k in range(sides):
            a = math.radians(turn + (twist(z) if twist else 0) + 360 * k / sides)
            V.append((math.cos(a) * r, math.sin(a) * r, z))
    for j in range(len(rows) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            F.append((j * sides + k, j * sides + l, (j + 1) * sides + l, (j + 1) * sides + k))
    F.append(tuple(reversed(range(sides))))
    F.append(tuple((len(rows) - 1) * sides + k for k in range(sides)))
    return raw(V, F, mat, smooth)


def crystal(rows, sides, turn=0.0):
    V, F = [(0, 0, rows[0][1])], []
    mid = rows[1:-1]
    for i, (r, z) in enumerate(mid):
        for k in range(sides):
            a = math.radians(turn + 360 * k / sides + (180 / sides if i % 2 else 0))
            V.append((math.cos(a) * r, math.sin(a) * r, z))
    V.append((0, 0, rows[-1][1]))
    for k in range(sides):
        F.append((0, 1 + (k + 1) % sides, 1 + k))
    for j in range(len(mid) - 1):
        a0, b0 = 1 + j * sides, 1 + (j + 1) * sides
        for k in range(sides):
            l = (k + 1) % sides
            if j % 2 == 0:
                F += [(a0 + k, a0 + l, b0 + k), (a0 + l, b0 + l, b0 + k)]
            else:
                F += [(a0 + k, a0 + l, b0 + l), (a0 + k, b0 + l, b0 + k)]
    top = len(V) - 1
    for k in range(sides):
        F.append((1 + (len(mid) - 1) * sides + k, 1 + (len(mid) - 1) * sides + (k + 1) % sides, top))
    ob = raw(V, F, None, 5)
    ob.data.materials.clear()
    for p in ob.data.polygons:
        p.use_smooth = False
    return ob


def rune(k, rune_mat, size=1.0):
    """A short vertical sign: strokes standing slightly proud of the stone."""
    w, t = .0085 * size, .007
    s = size
    bars = [[(0, -.055, 0, .055)], [(0, -.055, 0, .055), (0, .01, .030, .040)], [(-.022, .05, 0, .01), (.022, .05, 0, .01), (0, .01, 0, -.05)],
            [(0, -.055, 0, .055), (-.026, 0, .026, 0)]][k % 4]
    out = []
    for x0, y0, x1, y1 in bars:
        L = math.hypot(x1 - x0, y1 - y0)
        out.append(put(block((L * s + w, w, t), rune_mat), ((x0 + x1) / 2 * s, (y0 + y1) / 2 * s, 0), (0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0)))))
    return out


def stand(obs, r, z, turn, lean=0.0):
    group(obs, rot=(90 - lean, 0, 0))
    group(obs, (0, -r, z))
    return group(obs, rot=(0, 0, turn))


def mint():
    clear()
    brass, slate, pale, glow = finishes()
    o = [prism([(.225, -.12), (.250, 0), (.255, .035), (.240, .055)], 6, slate, 30),
         prism([(.200, .05), (.205, .085), (.190, .105)], 6, pale, 30)]
    o.append(lathe([(.150, .10), (.172, .108), (.176, .128), (.160, .142), (.130, .146)], brass, 24))
    for k in range(6):
        a = math.radians(60 * k + 30)
        o.append(put(lathe([(0, 0), (.022, 0), (.026, .014), (.016, .034), (0, .040)], brass, 10), (math.cos(a) * .205, math.sin(a) * .205, .060)))
    shaft = [(.128, .14), (.118, .20), (.104, .36), (.092, .52), (.082, .66), (.078, .72)]
    o.append(prism(shaft, 6, slate, 0))
    lean = math.degrees(math.atan2(.036, .46))
    for k in range(6):
        for j, z in enumerate((.255, .405, .555)):
            r = np.interp(z, [p[1] for p in shaft], [p[0] for p in shaft]) * math.cos(math.radians(30))
            # Raised pale panel with a sign cut in light.
            o += stand([plate([(-.040, -.062), (.040, -.062), (.034, .062), (-.034, .062)], .007, pale, .003)], r - .002, z, k * 60, lean)
            o += stand(rune(k + j, glow, .82), r + .006, z, k * 60, lean)
    for z, r in ((.480, .105), (.330, .118)):
        o.append(prism([(r - .008, z - .010), (r + .004, z - .006), (r + .004, z + .006), (r - .008, z + .010)], 6, brass, 0))
    o.append(lathe([(.070, .70), (.100, .712), (.112, .735), (.104, .752), (.070, .765), (.048, .79), (.040, .815), (.052, .83), (.052, .845), (.030, .855), (0, .86)], brass, 20))
    # Open halo standing toward the player, thicker at the foot.
    n, R, cz = 38, .200, 1.050
    pts, rad = [], []
    for i in range(n + 1):
        a = math.radians(-90 + 22 + 316 * i / n)
        pts.append((math.cos(a) * R, 0, cz + math.sin(a) * R))
        rad.append(.0265 - .011 * math.sin(math.pi * i / n))
    o.append(tube(pts, rad, brass, 8))
    for p in (pts[0], pts[-1]):
        o.append(put(orb(.030, brass, 12, 8), p))
    o.append(tube([(0, 0, .85), (.030, 0, .862), (.062, 0, .868)], [.016, .015, .013], brass, 7))
    o.append(tube([(0, 0, .85), (-.030, 0, .862), (-.062, 0, .868)], [.016, .015, .013], brass, 7))
    for a in (0, 90, 180):
        t = math.radians(a)
        o.append(put(lathe([(0, -.024), (.020, -.008), (.020, .008), (0, .024)], brass, 6), (math.cos(t) * (R + .012), 0, cz + math.sin(t) * (R + .012)), (0, 90 - a, 0)))
    body = join(o, "body")
    gem = crystal([(0, -.150), (.088, -.032), (.088, .032), (0, .160)], 6)
    gem.name = gem.data.name = "crystal"
    gem.location = (0, 0, cz)
    return body, gem


def coral():
    clear()
    brass, slate, pale, glow = finishes()
    o = [prism([(.250, -.12), (.285, 0), (.290, .040), (.265, .062)], 4, slate, 45),
         prism([(.215, .06), (.220, .092), (.200, .112)], 4, pale, 45)]
    for k in range(4):
        a = math.radians(90 * k + 45)
        o.append(put(lathe([(0, .0), (.030, .0), (.034, .02), (.020, .05), (.008, .075), (0, .08)], brass, 10), (math.cos(a) * .235, math.sin(a) * .235, .055)))
    twist = lambda z: 90 * min(max((z - .16) / .54, 0), 1) ** 1.0
    rows = [(.150, .11), (.152, .16)] + [(.150 - .052 * i / 14, .16 + .54 * i / 14) for i in range(1, 15)] + [(.096, .73)]
    o.append(prism(rows, 4, slate, 45, twist, 28))
    # Brass fillets ride the turning edges.
    for k in range(4):
        pts = []
        for i in range(19):
            z = .15 + .56 * i / 18
            r = np.interp(z, [q[1] for q in rows], [q[0] for q in rows]) + .002
            a = math.radians(45 + 90 * k + twist(z))
            pts.append((math.cos(a) * r, math.sin(a) * r, z))
        o.append(tube(pts, .0125, brass, 6))
        for j, z in enumerate((.265, .43, .595)):
            r = np.interp(z, [q[1] for q in rows], [q[0] for q in rows]) * .7071
            o += stand(rune(k + j + 1, glow, .80), r + .002, z, 90 * k + twist(z), 5.5)
    o.append(prism([(.155, .118), (.172, .124), (.172, .146), (.155, .152)], 4, brass, 45))
    o.append(prism([(.090, .715), (.128, .728), (.136, .752), (.118, .772), (.080, .782), (.050, .80)], 4, brass, 45))
    for k in range(4):      # tines
        a = math.radians(90 * k + 45)
        c, s = math.cos(a), math.sin(a)
        path = [(.075, .765), (.135, .800), (.172, .870), (.176, .950), (.150, 1.035), (.128, 1.105), (.140, 1.180)]
        fine = []
        for i in range(len(path) - 1):
            for t in (0, .5):
                fine.append([path[i][j] * (1 - t) + path[i + 1][j] * t for j in (0, 1)])
        fine.append(path[-1])
        n = len(fine) - 1
        o.append(tube([(c * r, s * r, z) for r, z in fine], [.026 * (1 - .82 * (i / n) ** 1.4) for i in range(n + 1)], brass, 7))
        o.append(put(orb(.020, brass, 8, 6), (c * .176, s * .176, .945)))
    body = join(o, "body")
    gem = crystal([(0, -.165), (.066, -.060), (.082, .045), (0, .225)], 4, 0)
    bits = [gem]
    for a, r, z, s in ((30, .112, -.075, .36), (165, .108, .020, .28), (275, .112, -.030, .32)):
        t = math.radians(a)
        bits.append(put(crystal([(0, -.15), (.055, -.03), (.055, .03), (0, .15)], 4), (math.cos(t) * r, math.sin(t) * r, z), (8, 6, a), s))
    gem = join(bits, "crystal")
    gem.location = (0, 0, .985)
    return body, gem


for side, build in ((0, mint), (1, coral)):
    body, gem = build()
    unwrap(body, 55, .004)
    bake(body, "spire_%d" % side, 1024, 4 if FAST else 16)
    export([body, gem], "spire_%d" % side)
