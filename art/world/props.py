"""Things a keeper leaves around a chart: lamp, compass, dividers, magnifier, ink, coins, shells.

  Blender --background --python art/world/props.py

Positions are given as (x, z) in game space with the table top at height 0.
Everything still is one mesh; the needle, chimney glass and lens are separate.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from props_kit import *

FAST = "--fast" in sys.argv
clear()
random.seed(7)

brass = paint("brass", **BRASS)
steel = paint("steel", "#8b95a6", "#232a3a", "#e3ebf5", rough=0.32, metal=0.85, kind="metal", vary=0.25)
iron = paint("iron", "#2c313d", "#0f1219", "#77809a", rough=0.55, metal=0.4)
walnut = paint("walnut", "#5b3520", "#22110a", "#a56b3f", rough=0.42, kind="wood")
vellum = paint("vellum", "#cdb88c", "#6d4d2c", "#f4e8c6", rough=0.85, kind="paper", wear=0.35)
inside = paint("inside", "#8d754e", "#33210f", "#cdb88c", rough=0.9, kind="paper", wear=0.2)
ribbon = paint("ribbon", "#8e2f33", "#3b0f18", "#cf6a5a", rough=0.6, wear=0.4)
dial = paint("dial", "#efe2c0", "#a5875a", "#fff8e2", rough=0.5, wear=0.3, vary=0.18)
inked = paint("inked", "#1c2440", "#0b0f1e", "#46557f", rough=0.5)
wax = paint("wax", "#e4d1a4", "#9a6f3c", "#fff3d2", rough=0.45, vary=0.2, wear=0.35)
char = paint("char", "#1b1512", "#080605", "#54382a", rough=0.9)
bottle = paint("bottle", "#1e3a52", "#070f1c", "#7fb0c8", rough=0.12, wear=0.8)
feather = paint("feather", "#d9dde6", "#5f6f92", "#ffffff", rough=0.8, wear=0.5, vary=0.35)
quillbone = paint("quillbone", "#e8d9b4", "#8d734a", "#fffbe9", rough=0.45)
pearl = paint("pearl", "#e6cdb6", "#8f5c4c", "#fff3e4", rough=0.38, vary=0.35)
blush = paint("blush", "#cf8f78", "#7d4138", "#f8dcc6", rough=0.42, vary=0.4)
coin = paint("coin", "#c49446", "#3f2712", "#ffe3a0", rough=0.36, metal=1.0, kind="metal", vary=0.4, edge=0.008)
silver = paint("silver", "#9aa3b2", "#2b3142", "#f2f7ff", rough=0.34, metal=1.0, kind="metal", vary=0.4, edge=0.008)

still, moving = [], []


def at(x, z, y=0.0):
    return (x, -z, y)


def ribs(n, R, r, z0, z1, mat, seg=5, slope=0.0):
    """Little raised flutes around a turned body."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        pts, rad = [], []
        for t, k in ((0, .25), (.10, .72), (.5, 1.0), (.88, .86), (1, .30)):
            pts.append((c * (R + slope * t), s * (R + slope * t), z0 + (z1 - z0) * t))
            rad.append(r * k)
        out.append(tube(pts, rad, mat, seg))
    return out


def curve(points, along, steps=5):
    """Smooth (reach, height) points into 3D, reaching out along a ground direction."""
    P = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = P[i:i + 4]
        for k in range(steps + (i == len(points) - 2)):
            t = k / steps
            r, z = (0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1))
            out.append((along[0] * r, along[1] * r, z))
    return out


# ------------------------------------------------------------------ oil lamp
def lamp():
    o = [lathe([(0, 0), (.70, 0), (.73, .03), (.73, .07), (.69, .10), (.685, .13), (.62, .155), (.60, .19), (.61, .21), (.57, .235), (.40, .29),
                (.25, .38), (.175, .48), (.155, .58), (.17, .63), (.215, .655), (.22, .69), (.17, .72), (.15, .76), (.19, .80), (.33, .86),
                (.45, .94), (.515, 1.03), (.53, 1.10), (.545, 1.115), (.545, 1.145), (.53, 1.16), (.50, 1.23), (.41, 1.31), (.29, 1.36),
                (.215, 1.385), (.205, 1.40), (.225, 1.415), (.225, 1.46), (.20, 1.475), (.185, 1.53), (.25, 1.55), (.315, 1.585),
                (.325, 1.61), (.30, 1.625), (.12, 1.63), (.075, 1.64), (.075, 1.72), (0, 1.72)], brass, 40)]
    o += ribs(18, .275, .040, .345, .268, brass, 7, slope=.27)    # petals on the foot
    o += ribs(18, .24, .030, .835, .985, brass, slope=.255)      # gadroons under the font
    # Pierced gallery that holds the glass.
    for i in range(18):
        a = 2 * math.pi * i / 18
        o.append(put(plate([(-.030, 0), (.030, 0), (.034, .07), (0, .125), (-.034, .07)], .012, brass),
                     (math.cos(a) * .305, math.sin(a) * .305, 1.61), (90, 0, math.degrees(a) + 90)))
    o.append(loop((0, 0, 1.70), .312, .010, brass, seg=32, sides=6))
    # Wick key and filler cap.
    o.append(tube([(.14, -.10, 1.50), (.40, -.28, 1.50)], .016, brass, 8))
    o.append(put(lathe([(0, -.014), (.085, -.014), (.092, 0), (.085, .014), (0, .014)], brass, 14), (.41, -.287, 1.50), (0, 90, -35)))
    o.append(put(lathe([(0, 0), (.075, 0), (.08, .03), (.05, .05), (.03, .08), (.035, .10), (0, .11)], brass, 14), (.30, .20, 1.315), (18, 14, 0)))
    # Finger loop on the near side and a spill dent on the foot.
    o.append(tube(curve([(.48, 1.12), (.66, 1.21), (.80, 1.12), (.83, .94), (.72, .77), (.54, .73), (.34, .82)], (.94, -.34)), .031, brass, 8))
    o.append(tube([(0, 0, 1.70), (0, 0, 1.775)], [.055, .045], char, 8))
    glass = lathe([(.245, 1.635), (.262, 1.70), (.315, 1.80), (.352, 1.91), (.350, 2.01), (.30, 2.13), (.225, 2.26), (.185, 2.40), (.175, 2.55),
                   (.182, 2.68), (.200, 2.735), (.206, 2.745)], brass, 32, 80)
    return o, glass


L, chimney = lamp()
still += group(L, at(-8.95, -4.75), (0, 0, 20), .92)
put(chimney, scale=.92)
chimney.location = at(-8.95, -4.75)
chimney.name = "chimney"
moving.append(chimney)


# ------------------------------------------------------------------ candle stub in a chamberstick
def candle():
    o = [lathe([(0, .02), (.20, .015), (.40, .0), (.47, .02), (.515, .075), (.535, .085), (.53, .10), (.50, .095), (.45, .045), (.36, .03), (.20, .04),
                (.17, .06), (.155, .12), (.165, .20), (.21, .23), (.215, .25), (.15, .255), (0, .255)], brass, 32)]
    o.append(loop((.62, 0, .13), .13, .026, brass, "Y", 18, 7))
    o.append(put(plate([(-.09, -.05), (.08, -.035), (.10, 0), (.08, .035), (-.09, .05)], .016, brass, .005), (.63, 0, .265)))
    def melt(a, z):
        return 1 + .05 * math.sin(a * 3 + 1) * (z > .5) + .03 * math.sin(a * 5 + z * 9)
    o.append(lathe([(.145, .24), (.15, .30), (.147, .55), (.155, .72), (.150, .765), (.12, .775), (.08, .745), (.03, .735), (0, .735)], wax, 24, 60, wobble=melt))
    for a, l, r in [(20, .34, .034), (75, .22, .028), (150, .46, .036), (200, .16, .026), (262, .30, .034), (318, .40, .030)]:
        c, s = math.cos(math.radians(a)) * .148, math.sin(math.radians(a)) * .148
        o.append(tube([(c * .85, s * .85, .765), (c, s, .75), (c * 1.04, s * 1.04, .76 - l * .6), (c * 1.05, s * 1.05, .76 - l)], [r * .5, r * .8, r * .7, r * 1.15], wax, 7))
        o.append(put(orb(r * 1.2, wax, 8, 6), (c * 1.05, s * 1.05, .76 - l)))
    o.append(lathe([(0, .245), (.24, .247), (.25, .255), (.20, .27), (.15, .28), (0, .28)], wax, 20, 60, wobble=lambda a, z: 1 + .12 * math.sin(a * 3) + .06 * math.sin(a * 7)))
    o.append(tube([(0, 0, .73), (.004, 0, .79), (.018, 0, .845)], [.012, .011, .008], char, 6))
    return o


still += group(candle(), at(8.35, -6.55), (0, 0, -140), 1.0)


# ------------------------------------------------------------------ pocket compass
def compass():
    R = .60
    o = [lathe([(0, 0), (.52, 0), (.585, .035), (.60, .075), (.60, .13), (.612, .145), (.612, .165), (.595, .18), (.545, .182), (.535, .165), (.53, .115), (0, .115)], brass, 40)]
    o.append(lathe([(0, .112), (.532, .112), (.532, .120), (0, .120)], dial, 40))
    o.append(loop((0, 0, .122), .485, .006, inked, seg=40, sides=4, flat=.4))
    o.append(loop((0, 0, .122), .33, .004, inked, seg=32, sides=4, flat=.4))
    for i in range(32):
        a = math.radians(i * 11.25)
        L = .085 if i % 8 == 0 else .055 if i % 4 == 0 else .032
        w = .010 if i % 4 == 0 else .006
        o.append(put(plate([(.475 - L, -w), (.475, -w), (.475, w), (.475 - L, w)], .004, inked, z=.119), rot=(0, 0, math.degrees(a))))
    for i in range(8):
        big = i % 2 == 0
        t, b = (.31, .062) if big else (.20, .045)
        o.append(put(plate([(0, 0), (b, -b), (t, 0)], .005, inked, z=.119), rot=(0, 0, i * 45)))
        o.append(put(plate([(0, 0), (t, 0), (b, b)], .005, ribbon if big else coin, z=.119), rot=(0, 0, i * 45)))
    # Bow, stem, hinge and the raised lid leaning on it.
    o.append(put(lathe([(.045, 0), (.05, .03), (.04, .07), (.062, .09), (.062, .12), (.03, .14), (0, .14)], brass, 14), (0, -.60, .09), (90, 0, 0)))
    o.append(loop((0, -.83, .10), .115, .018, brass, "Z", 22, 7))
    o.append(put(lathe([(.034, -.13), (.034, .13)], brass, 12), (0, .625, .155), (0, 90, 0)))
    lid = [lathe([(0, .085), (.30, .08), (.50, .055), (.575, .02), (.60, 0), (.60, -.02), (.57, -.02), (.545, .005), (.48, .032), (.28, .055), (0, .058)], brass, 40)]
    # A rising sun over waves is chased into the inner face.
    for i in range(9):
        a = math.radians(i * 22.5)
        lid.append(tube([(math.cos(a) * .14, -math.sin(a) * .14 + .02, .050), (math.cos(a) * .30, -math.sin(a) * .30 + .02, .042)], [.017, .009], brass, 6))
    lid.append(loop((0, .02, .050), .10, .013, brass, "Z", 18, 5, 180, 180))
    for k, y in enumerate((.09, .17, .25)):
        w = .34 - k * .06
        lid.append(tube([(-w + 2 * w * i / 12, y + .022 * math.sin(i * 1.57), .046) for i in range(13)], .009, brass, 5))
    lid.append(loop((0, 0, .015), .555, .012, brass, seg=40, sides=5))
    o += group(group(lid, (0, -.62, 0)), (0, .625, .17), (-118, 0, 0))
    return o


PLACE, TURN = at(8.62, -3.95, 0), -16
still += group(compass(), PLACE, (0, 0, TURN))
needle = join([put(plate([(0, -.040), (.40, 0), (0, .040)], .012, ribbon), (0, 0, 0)), put(plate([(0, .040), (-.36, 0), (0, -.040)], .012, steel), (0, 0, 0)),
               put(lathe([(0, 0), (.045, 0), (.05, .012), (.03, .035), (0, .04)], brass, 14))], "needle")
needle.location = (PLACE[0], PLACE[1], PLACE[2] + .148)
moving.append(needle)


# ------------------------------------------------------------------ dividers
def dividers(spread):
    o = []
    for s in (-1, 1):
        leg = [plate([(-.055, 0), (.055, 0), (.052, -.34), (.026, -.42), (.036, -.50), (.030, -.92), (.018, -.96), (-.018, -.96), (-.030, -.92), (-.036, -.50), (-.026, -.42), (-.052, -.34)],
                     .055, brass, .012)]
        leg.append(tube([(0, -.94, .028), (0, -1.10, .028), (0, -1.46, .028)], [.024, .020, .003], steel, 8))
        leg.append(put(lathe([(.024, -.03), (.034, 0), (.024, .03)], brass, 10), (0, -.955, .028), (90, 0, 0)))
        leg.append(plate([(-.010, -.08), (.010, -.08), (.006, -.30), (-.006, -.30)], .008, inked, z=.052))
        o += group(leg, (0, 0, .012 if s > 0 else 0), (0, 0, s * spread / 2))
    o.append(lathe([(0, -.004), (.105, -.004), (.115, .01), (.115, .07), (.10, .085), (.06, .09), (.055, .11), (.03, .118), (0, .118)], brass, 22))
    o.append(tube([(0, .08, .04), (0, .17, .04), (0, .26, .045)], [.035, .022, .040], brass, 10))
    o.append(put(orb(.045, brass, 12, 8), (0, .28, .045)))
    # Quadrant arc that locks the spread.
    o.append(loop((0, 0, .035), .60, .013, brass, "Z", 16, 6, spread + 12, 270 - spread / 2 - 6))
    return o


still += group(dividers(34), at(8.62, -2.35), (0, 0, -14), 1.0)


# ------------------------------------------------------------------ magnifier
def magnifier():
    o = [lathe([(.47, .03), (.50, .0), (.54, .0), (.565, .03), (.565, .075), (.54, .105), (.50, .105), (.47, .075), (.47, .03)], brass, 44)]
    o.append(tube([(0, -.55, .055), (0, -.62, .055), (0, -.66, .055), (0, -.72, .055), (0, -.76, .055)], [.032, .045, .070, .070, .052], brass, 14))
    o.append(tube([(0, -.75, .06), (0, -.86, .066), (0, -1.05, .078), (0, -1.28, .080), (0, -1.46, .070), (0, -1.53, .056)], [.048, .062, .082, .078, .070, .052], walnut, 16))
    o.append(tube([(0, -1.52, .062), (0, -1.55, .062), (0, -1.60, .062), (0, -1.635, .062)], [.058, .064, .055, .015], brass, 14))
    return o


MAG = at(8.36, 1.25)
still += group(magnifier(), MAG, (0, 0, 14), .92)
lens = lathe([(0, .10), (.16, .097), (.32, .082), (.485, .05)], steel, 40, 80)
put(lens, scale=.92)
lens.location = MAG
lens.name = "lens"
moving.append(lens)


# ------------------------------------------------------------------ rolled charts
def roll(length, r, turns=2.6, tie=0.1):
    n, rows = int(turns * 26), 6
    o = []
    V, F = [], []
    for j in range(rows + 1):
        x = (j / rows - .5) * length
        for i in range(n + 1):
            t = i / n
            a = t * turns * 2 * math.pi
            rad = r * (.42 + .58 * t) + .006 * math.sin(a * 2 + j)
            flare = 1 + .05 * abs(j / rows - .5) * 2
            V.append((x + .02 * math.sin(a * 3) * (j in (0, rows)), math.cos(a) * rad * flare, math.sin(a) * rad * flare + r * 1.04))
    m = n + 1
    for j in range(rows):
        for i in range(n):
            F.append((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i))
    ob = raw(V, F, vellum, 60)
    s = ob.modifiers.new("t", "SOLIDIFY")
    s.thickness, s.offset = .014, 0
    o.append(bake_mods(ob, 60))
    # A narrow painted border shows on the outer turn.
    if tie is not None:
        for dx in (0, .055):
            o.append(put(loop((0, 0, 0), r * 1.02, .020, ribbon, "X", 26, 6, flat=1.0), (tie * length + dx, 0, r * 1.05)))
        o.append(put(orb(.05, ribbon, 10, 7, (1.2, .9, .8)), (tie * length + .03, -r * .62, r * 1.92)))
        for s in (-1, 1):
            o.append(put(loop((0, 0, 0), .075, .017, ribbon, "Z", 14, 5), (tie * length + .03 + s * .10, -r * .70, r * 1.86), (40, 0, s * 12), (1.25, .7, 1)))
            o.append(tube([(tie * length + .03, -r * .66, r * 1.88), (tie * length + .03 + s * .08, -r * 1.05, r * 1.35), (tie * length + .03 + s * .13, -r * 1.22, r * .55)], [.012, .022, .026], ribbon, 5, flat=.4))
    return o


still += group(roll(2.7, .21, 2.8, -.12), at(7.55, -8.35), (0, 0, -7))
still += group(roll(2.1, .16, 2.3, None), at(8.35, -7.80), (0, 0, 6))
still += group(roll(2.5, .19, 2.6, .16), at(-8.05, -7.75), (0, 0, 16))


# ------------------------------------------------------------------ ink pot and quill
def ink():
    o = [lathe([(0, 0), (.30, 0), (.325, .02), (.33, .06), (.33, .24), (.30, .31), (.20, .35), (.155, .37), (.15, .42), (.185, .44), (.19, .47), (.15, .48), (.125, .47), (.12, .40), (0, .39)], bottle, 8, 25)]
    for z, r in ((.03, .345), (.235, .345)):
        o.append(put(lathe([(r * .94, -.014), (r, -.008), (r, .008), (r * .94, .014)], brass, 8, 25), (0, 0, z)))
    o.append(lathe([(.150, .425), (.195, .43), (.20, .455), (.195, .48), (.150, .482)], brass, 20))
    o.append(put(lathe([(0, 0), (.17, 0), (.18, .02), (.15, .05), (.05, .07), (.045, .10), (0, .12)], brass, 18), (-.42, -.22, 0), (0, 0, 0)))
    # Quill: curved shaft with a split, barbed vane on both sides.
    base, ctrl, tip = Vector((.03, 0, .30)), Vector((.05, .25, 1.15)), Vector((.60, .62, 1.80))
    def bow(t):
        return base * (1 - t) ** 2 + ctrl * 2 * t * (1 - t) + tip * t * t
    n = 26
    o.append(tube([bow(i / n) for i in range(n + 1)], [.022 * (1 - .8 * i / n) + .003 for i in range(n + 1)], quillbone, 7))
    side = Vector((.86, -.42, -.28)).normalized()
    for s in (-1, 1):
        V, F = [], []
        for i in range(n + 1):
            t = .30 + .70 * i / n
            p = bow(min(t, 1))
            d = (bow(min(t + .02, 1.02)) - bow(t - .02)).normalized()
            w = (.155 if s > 0 else .105) * math.sin(min(1, (i / n) * 1.25 + .06) * math.pi) ** .55
            if i % 7 == 4:
                w *= .74      # gaps where barbs have parted
            q = p + side * s * w - d * w * .75
            mid = p + side * s * w * .5 - d * w * .30 + Vector((0, -.02, .018))
            V += [p, mid, q]
        for i in range(n):
            a = i * 3
            F += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
        ob = raw(V, F, feather, 60)
        m = ob.modifiers.new("t", "SOLIDIFY")
        m.thickness = .010
        o.append(bake_mods(ob, 60))
    return o


still += group(ink(), at(9.45, -5.62), (0, 0, -18), .98)


# ------------------------------------------------------------------ coins and shells
def money(mat, motif):
    o = [lathe([(0, 0), (.205, 0), (.215, .008), (.215, .034), (.205, .042), (.188, .042), (.182, .034), (0, .034)], mat, 28)]
    for i in range(20):
        a = 2 * math.pi * i / 20
        o.append(put(orb(.008, mat, 6, 4), (math.cos(a) * .165, math.sin(a) * .165, .036)))
    if motif == 0:      # a small lighthouse
        o.append(plate([(-.034, -.10), (.034, -.10), (.020, .04), (-.020, .04)], .010, mat, .003, z=.032))
        o.append(plate([(-.030, .045), (.030, .045), (.022, .082), (0, .108), (-.022, .082)], .010, mat, .003, z=.032))
        for s in (-1, 1):
            o.append(plate([(s * .040, .055), (s * .118, .030), (s * .118, .088)][::s], .007, mat, z=.032))
    else:               # three waves
        for y in (-.055, .005, .065):
            w = .11 - abs(y) * .5
            o.append(tube([(-w + 2 * w * i / 10, y + .014 * math.sin(i * 1.9), .036) for i in range(11)], .009, mat, 5))
    return o


for x, z, y, mat, motif, turn, tilt in [(-8.62, -.22, 0, coin, 1, 20, 0), (-8.60, -.20, .042, coin, 0, 80, 0), (-8.63, -.235, .084, silver, 1, -30, 0),
                                       (-8.20, .10, 0, silver, 0, 14, 0), (-8.36, -.02, .026, coin, 0, -28, 9), (-8.72, .52, 0, coin, 1, 50, 0)]:
    still += group(group(money(mat, motif), (0, 0, 0), (tilt, tilt, turn)), at(x, z, y + (.03 if tilt else 0)))


def whorl(turns=2.6, R=.30, grow=2.9, mat=pearl, lip=blush):
    """A coiled shell: a tube swept along a widening spiral, with growth ridges."""
    V, F = [], []
    n, k = int(turns * 26), 14
    for i in range(n + 1):
        t = i / n
        a = t * turns * 2 * math.pi
        s = grow ** ((t - 1) * turns)
        c = Vector((math.cos(a) * R * s, math.sin(a) * R * s, .18 * (1 - s) * R * 2.2))
        o = Vector((math.cos(a), math.sin(a), 0))
        r = R * .62 * s * (1 + .045 * math.sin(i * 2.1))
        for j in range(k):
            b = 2 * math.pi * j / k
            V.append(c + o * math.cos(b) * r + Vector((0, 0, 1)) * math.sin(b) * r * .92)
    for i in range(n):
        for j in range(k):
            l = (j + 1) % k
            F.append((i * k + j, i * k + l, (i + 1) * k + l, (i + 1) * k + j))
    F.append(tuple(range(k)))
    out = [raw(V, F, mat, 60)]
    a = turns * 2 * math.pi
    c, o = Vector((math.cos(a) * R, math.sin(a) * R, 0)), Vector((math.cos(a), math.sin(a), 0))
    rim = [c + o * math.cos(2 * math.pi * j / 18) * R * .60 + Vector((0, 0, 1)) * math.sin(2 * math.pi * j / 18) * R * .56 for j in range(19)]
    out.append(tube(rim, R * .055, lip, 6, caps=False))
    out.append(tube([c - Vector((math.sin(-a), math.cos(a), 0)) * .0, c + Vector((-math.sin(a), math.cos(a), 0)) * -.10], [R * .56, R * .30], blush, 14))
    lift = min(v.co.z for ob in out for v in ob.data.vertices)
    return group(out, (0, 0, -lift))


def scallop(R=.26, mat=blush):
    V, F = [], []
    n, m = 77, 8
    for j in range(m + 1):
        t = j / m
        for i in range(n + 1):
            a = math.radians(-68 + 136 * i / n)
            rib = math.cos(i / n * 11 * 2 * math.pi)
            r = R * t * (1 + .028 * rib * t)
            h = R * .42 * (1 - (t * 2 - .75) ** 2 * .62) * math.cos(a * .95) ** .5 * min(1, t * 3)
            V.append((math.sin(a) * r, -math.cos(a) * r, max(h, 0) + .009 * rib * t + .010))
    w = n + 1
    for j in range(m):
        for i in range(n):
            F.append((j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i))
    ob = raw(V, F, mat, 60)
    s = ob.modifiers.new("t", "SOLIDIFY")
    s.thickness = .010
    return [bake_mods(ob, 60), plate([(-.085, .03), (.085, .03), (.05, -.05), (-.05, -.05)], .045, mat, .012)]


still += group(whorl(), at(-8.58, -2.05), (0, 0, 200), 1.05)
still += group(scallop(.27), at(-8.22, -1.42), (0, 0, 35))
still += group(scallop(.19, pearl), at(8.95, -.62), (0, 0, -40))
still += group(whorl(2.2, .13, 3.0, blush, pearl), at(8.52, 3.62), (0, 0, 40))


# ------------------------------------------------------------------ brass corners for the frame
def corner():
    pts = [(0, 0), (1.72, 0), (1.72, -.18), (1.60, -.30)]
    pts += [(1.42 - .52 * math.sin(math.radians(a)), -.30 - .28 * (1 - math.cos(math.radians(a)))) for a in range(0, 91, 15)]
    pts += [(.90 - .0, -.58), (.90, -.62)]
    a = [(x, y) for x, y in pts]
    b = [(-y, -x) for x, y in reversed(pts[1:])]
    outline = a + b
    o = [plate(outline, .035, brass, .010, z=0)]
    inner = [(x * .90 + .06, y * .90 - .06) for x, y in outline]
    o.append(tube([(x, y, .036) for x, y in inner + inner[:1]], .010, brass, 5))
    for x, y in ((.22, -.22), (1.48, -.16), (.16, -1.48)):
        o.append(put(lathe([(0, 0), (.062, 0), (.058, .014), (.030, .026), (0, .028)], brass, 14), (x, y, .034)))
        o.append(put(block((.085, .012, .010), iron), (x, y, .062), (0, 0, random.uniform(0, 180))))
    # A small wave scroll engraved between the screws.
    o.append(tube([(.44 + .16 * math.cos(t * .5) * (1 - t / 18), -.44 + .16 * math.sin(t * .5) * (1 - t / 18), .036) for t in range(17)], .011, brass, 5))
    for d in (0, 1):
        s = [(.72 + .10 * i, -.17 + .045 * math.sin(i * 1.4), .036) for i in range(7)]
        o.append(tube(s if d == 0 else [(-y, -x, z) for x, y, z in s], .010, brass, 5))
    return o


OUT_X, OUT_Z, TOP = 11.18, 11.03, .335
for sx in (-1, 1):
    still += group(corner(), (sx * OUT_X, OUT_Z, TOP), (0, 0, 0), (-sx, 1, 1) if sx > 0 else (1, 1, 1))
    still += group(corner(), (sx * OUT_X, -OUT_Z + 1.2, TOP), (0, 0, 0), (-sx if sx > 0 else 1, -1, 1))

body = join(still, "still")
print("props tris", tris(body))
unwrap(body, 55, .002)
bake(body, "props", 1024 if FAST else 2048, 4 if FAST else 12)
for m in moving:
    if m.name == "needle":
        unwrap(m, 60, .02)
        bake(m, "props_needle", 128, 16)
    else:
        m.data.materials.clear()
export([body] + moving, "props")
