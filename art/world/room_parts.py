"""Everything the keeper has collected: lens, stove, lantern, telescope, jars, ropes."""
from room_shell import *

TAU = 2 * math.pi
LENS_AT = (15.6, 17.6)             # Blender x, y
LENS_LOW, LENS_HIGH = -2.4, 8.0
STOVE_AT = (-12.4, 20.5)
LANTERN_AT = (-8.2, 19.0)
LANTERN_TOP = 17.0                 # where the chain is hooked
LANTERN_MID = 4.4
DIAL_AT = (-PIER, 1.45)            # angle, height


def paints():
    M = dict(
        oak=bpy.data.materials["oak"], stone=bpy.data.materials["dressing"],
        brass=finish("brass_fine", "#b98439", "#40270f", "#ffdf98", "metal", scale=2.4, ao=.5, edge=.035, wear=.85, metal=1.0, gloss=.9),
        copper=finish("copper", "#a85a34", "#3c1a12", "#f2b07a", "metal", scale=2.4, ao=.5, edge=.035, wear=.8, metal=1.0, gloss=.8),
        iron=finish("iron", "#3a3a42", "#17161c", "#80808a", "iron", scale=1.6, ao=.7, edge=.05, wear=.7, metal=.25, gloss=.45),
        enamel=finish("enamel", "#1f4a5c", "#0f2434", "#5fa0a8", "plain", scale=2.0, ao=.5, edge=.04, wear=.6, gloss=.6),
        leather=finish("leather", "#5b2f22", "#25120e", "#a0644a", "plain", scale=3.0, ao=.4, edge=.04, wear=.6, gloss=.3),
        rope=finish("rope", "#b59467", "#4d3520", "#e8cf9f", "rope", scale=2.0, ao=.35, edge=.03, wear=.2),
        cord=finish("cord", "#d9c9a4", "#6d5636", "#f7ebcb", "rope", scale=3.0, ao=.25, edge=.03, wear=.2),
        cork=finish("cork", "#a0754a", "#4f321d", "#d8ae7c", "plain", scale=4.0, ao=.3, edge=.04),
        paper=finish("card", "#d8c8a2", "#8d7750", "#f4e8c8", "plain", scale=2.0, ao=.4, edge=.03, wear=.3),
        felt=finish("felt", "#1c2d4d", "#0e1830", "#3b5480", "plain", scale=3.0, ao=.5, edge=.03, wear=.1),
        buoy=finish("buoy", "#e0d3b6", "#83715f", "#fff4da", "band", scale=1.0, ao=.8, edge=.05, wear=.3, other=("#b23c2b", "#d9c3a0"), gloss=.25),
        oilskin=finish("oilskin", "#cf8f25", "#6b3a14", "#ffd27a", "plain", scale=1.2, ao=1.0, edge=.10, wear=.55, gloss=.35),
        cloth=finish("cloth", "#dccfae", "#8a7a64", "#fff5db", "cloth", scale=1.0, ao=.6, edge=.06, wear=.3, other=("#2f7f80", 2.2, .30)),
        ember=finish("ember", "#ff8a35", "#c63a10", "#ffd27a", "plain", scale=3.0, ao=.2, edge=.02, wear=.0, glow=.5),
        globe=finish("globe", "#ffc070", "#e08030", "#fff0c0", "plain", scale=2.0, ao=.05, edge=.02, wear=.0, glow=1.0),
        float_=finish("float", "#2f7a72", "#123a42", "#8fd6c0", "plain", scale=1.6, ao=.4, edge=.04, wear=.1, gloss=1.0),
        red=finish("red", "#a63a28", "#4a1712", "#e2795a", "plain", scale=2.0, ao=.4, edge=.04, wear=.5, gloss=.3),
    )
    return M


def turned(profile, mat, seg=24, smooth=40, **k):
    return grain(lathe(profile, mat, seg, smooth, **k))


def wall_group(obs, deg, y, r=R):
    """Parts modelled facing -Y against a wall at y = 0, moved onto the round wall."""
    for o in obs:
        put(o, at=at(deg, r, y), rot=(0, 0, -deg))
    return obs


# ------------------------------------------------------------------ great lens
def lens_radius(y):
    t = (y - LENS_LOW) / (LENS_HIGH - LENS_LOW)
    return 2.7 + 1.7 * math.sin(math.pi * min(1, max(0, .10 + t * .86))) ** .75


def great_lens(M):
    """Returns the brass carriage and the glass, both in place."""
    brass, oak = M["brass"], M["iron"]
    x, y = LENS_AT
    o = []
    H = LENS_HIGH - LENS_LOW
    # One bull's-eye faces the title camera; two side by side would stare like an owl.
    off = math.radians(10)
    for k in range(8):
        a = TAU * (k + .5) / 8 + off
        pts = []
        for i in range(15):
            h = LENS_LOW + H * i / 14
            r = lens_radius(h) + .10
            pts.append((math.cos(a) * r, math.sin(a) * r, h))
        o.append(sweep(pts, [(-.13, 0), (.13, 0), (.09, .20), (-.09, .20)], brass, up=(math.cos(a), math.sin(a), .001)))
    for h, w in ((LENS_LOW + .05, .34), (1.05, .20), (4.55, .20), (LENS_HIGH - .05, .34)):
        o.append(put(loop((0, 0, 0), lens_radius(h) + .16, w * .62, brass, seg=40, sides=6), at=(0, 0, h)))
    top = lens_radius(LENS_HIGH)
    o.append(turned([(top + .25, LENS_HIGH), (top + .30, LENS_HIGH + .25), (top - .2, LENS_HIGH + .45), (top - .5, LENS_HIGH + 1.0), (1.2, LENS_HIGH + 1.75),
                     (.45, LENS_HIGH + 2.1), (.35, LENS_HIGH + 2.4), (.62, LENS_HIGH + 2.7), (.50, LENS_HIGH + 3.05), (0, LENS_HIGH + 3.2)], brass, 32, caps=False))
    low = lens_radius(LENS_LOW)
    o.append(turned([(1.6, -12), (1.6, -6.4), (2.2, -5.9), (2.3, -5.2), (low + .2, -4.6), (low + .55, -4.2), (low + .6, -3.4), (low + .3, -3.1),
                     (low + .34, LENS_LOW), (0, LENS_LOW)], brass, 32, caps=False))
    for ob in o:
        if "pc" not in ob.data.attributes:
            grain(ob)
        put(ob, at=(x, y, 0))
    # Glass: stacked prisms, a saw-tooth profile with a smooth belt in the middle.
    prof = []
    rows = 13
    for i in range(rows):
        a, b = LENS_LOW + H * i / rows, LENS_LOW + H * (i + 1) / rows
        ra, rb = lens_radius(a), lens_radius(b)
        if abs((a + b) / 2 - 2.8) < 2.4:         # the belt of bull's-eyes is ground smooth
            prof += [(ra, a), (lens_radius((a + b) / 2), (a + b) / 2)]
            continue
        lift = .16
        up = (a + b) / 2 > 2.8
        prof += [(ra + (.02 if up else lift) - .1, a + .02), ((ra + rb) / 2 + .10, (a + b) / 2), (rb + (lift if up else .02) - .1, b - .02)]
    seg = 40
    V, F, UV = [], [], []
    n = len(prof)
    for i in range(seg + 1):
        a = TAU * i / seg + off
        for r, h in prof:
            V.append((x + math.cos(a) * r, y + math.sin(a) * r, h))
            UV.append((i / seg, (h - LENS_LOW) / H))
    for i in range(seg):
        for j in range(n - 1):
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
    g = mesh(V, F, bpy.data.materials.new("glass"), 25, None)
    me = g.data
    me.attributes.remove(me.attributes["pc"])
    uv = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        uv.data[l.index].uv = UV[l.vertex_index]
    if sum((p.center - Vector((x, y, p.center.z))).dot(p.normal) for p in me.polygons) < 0:
        me.flip_normals()
    g.name = me.name = "lens"
    return o, g


# ------------------------------------------------------------------ stove
def stove(M):
    iron, brass = M["iron"], M["brass"]
    body = [(1.75, -5.7), (1.9, -5.45), (1.55, -5.0), (1.7, -4.3), (2.25, -3.5), (2.5, -2.6), (2.42, -1.75), (2.0, -.85), (1.72, -.35), (1.95, -.15),
            (1.98, .08), (1.75, .18), (0, .20)]
    o = [turned(body, iron, 32, 50, caps=False)]

    def rad(h):
        for (r0, h0), (r1, h1) in zip(body, body[1:]):
            if h0 <= h <= h1:
                t = (h - h0) / (h1 - h0)
                t = t * t * (3 - 2 * t) * .5 + t * .5
                return r0 + (r1 - r0) * t
        return 2

    def patch(a0, a1, h0, h1, lift, mat, na=8, nh=6, thick=0.0):
        V, F, PC = [], [], []
        for i in range(na + 1):
            a = math.radians(a0 + (a1 - a0) * i / na)
            for j in range(nh + 1):
                h = h0 + (h1 - h0) * j / nh
                k = rad(h) + lift
                V.append((math.sin(a) * k, -math.cos(a) * k, h))
                PC.append((a * 2, h, 0))
        for i in range(na):
            for j in range(nh):
                F.append((i * (nh + 1) + j, (i + 1) * (nh + 1) + j, (i + 1) * (nh + 1) + j + 1, i * (nh + 1) + j + 1))
        return mesh(V, F, mat, 60, PC, toward=(0, -30, -2))

    # Door: glowing grate behind bars, framed in iron with a brass latch.
    o.append(patch(-27, 27, -3.55, -1.35, .07, M["ember"]))
    for h in (-3.55, -1.35):
        o.append(sweep([(math.sin(math.radians(a)) * (rad(h) + .06), -math.cos(math.radians(a)) * (rad(h) + .06), h) for a in range(-32, 33, 8)],
                       [(-.12, -.16), (.12, -.16), (.12, .16), (-.12, .16)], iron))
    for a in (-29, -17.5, -6, 6, 17.5, 29):
        w = .17 if abs(a) == 29 else .085
        pts = [(math.sin(math.radians(a)) * (rad(h) + .07), -math.cos(math.radians(a)) * (rad(h) + .07), h) for h in (-3.6, -3.1, -2.6, -2.1, -1.6, -1.3)]
        o.append(sweep(pts, [(-w, -.10), (w, -.10), (w, .12), (-w, .12)], iron, up=(math.sin(math.radians(a)), -math.cos(math.radians(a)), .001)))
    o.append(put(orb(.17, brass, 10, 6), at=(1.52, -2.32, -2.4)))
    # Rail for drying things, pipe, plinth and the kettle.
    o.append(put(loop((0, 0, 0), 2.28, .075, brass, seg=36, sides=6), at=(0, 0, -.55)))
    pipe = [(.62, .1), (.62, 3.4), (.76, 3.45), (.76, 3.85), (.62, 3.9), (.62, 8.6), (.76, 8.65), (.76, 9.05), (.62, 9.1), (.62, 19)]
    o.append(put(turned(pipe, iron, 14, 40, caps=False), at=(0, 1.0, 0)))
    o.append(turned([(3.0, -12), (3.0, -6.0), (2.85, -5.7), (0, -5.7)], M["stone"], 20, caps=False))
    ket = [turned([(.70, 0), (.90, .06), (1.0, .22), (1.03, .42), (.99, .62), (.87, .84), (.70, 1.02), (.52, 1.12), (.48, 1.16), (.55, 1.19), (.44, 1.31), (.24, 1.40), (.09, 1.44), (.09, 1.52), (.17, 1.60), (.13, 1.70), (0, 1.73)], M["copper"], 26, caps=False)]
    ket.append(tube([(.78, 0, .35), (1.15, 0, .55), (1.32, 0, .92), (1.52, 0, 1.08)], [.19, .15, .11, .10], M["copper"], 8))
    ket.append(tube([(-.62, 0, 1.0), (-.60, 0, 1.55), (-.25, 0, 1.92), (.25, 0, 1.92), (.60, 0, 1.55), (.62, 0, 1.0)], .065, M["oak"], 6))
    group(ket, at=(-.25, -.75, .20), rot=(0, 0, -28))
    o += ket
    for ob in o:
        if "pc" not in ob.data.attributes:
            grain(ob)
        put(ob, at=(STOVE_AT[0], STOVE_AT[1], 0), rot=(0, 0, 23.5))
    return o


# ------------------------------------------------------------------ lantern
def lantern(M):
    """Built around its own hook so the engine can swing it."""
    b, x = M["brass"], M["iron"]
    z = LANTERN_MID - LANTERN_TOP
    o = [turned([(.62, z - 2.0), (1.02, z - 1.95), (1.10, z - 1.7), (1.10, z - 1.15), (.98, z - .98), (.62, z - .92), (.62, z - .72), (.80, z - .68), (.80, z - .55), (0, z - .55)], b, 20, caps=False)]
    o.append(turned([(.62, z - .6), (.80, z - .35), (.92, z + .05), (.88, z + .5), (.66, z + .95)], M["globe"], 20, 80, caps=False))
    o.append(turned([(1.0, z + .92), (1.06, z + 1.02), (.92, z + 1.14), (.66, z + 1.30), (.60, z + 1.62), (.76, z + 1.68), (.70, z + 1.86), (.30, z + 2.05), (0, z + 2.1)], b, 20, caps=False))
    for k in range(4):
        a = TAU * (k + .5) / 4
        c, s = math.cos(a), math.sin(a)
        o.append(tube([(c * 1.04, s * 1.04, z - 1.2), (c * 1.17, s * 1.17, z - .4), (c * 1.17, s * 1.17, z + .4), (c * 1.0, s * 1.0, z + 1.02)], .06, b, 5))
    o.append(loop((0, 0, z + .08), 1.17, .05, b, seg=20, sides=5))
    o.append(tube([(math.cos(a) * 1.12, 0, z + .95 + math.sin(a) * 1.75) for a in np.linspace(0, math.pi, 13)], .065, x, 5))
    y = z + 2.72
    k = 0
    while y < -4.2:                                 # chain, then a plain rod out of sight
        ring = loop((0, 0, 0), .20, .055, x, axis="X" if k % 2 else "Y", seg=8, sides=4)
        put(ring, at=(0, 0, y + .28), scale=(1, 1, 1.45))
        o.append(ring)
        y += .47
        k += 1
    o.append(tube([(0, 0, y), (0, 0, 0)], .06, x, 5))
    for ob in o:
        if "pc" not in ob.data.attributes:
            grain(ob)
    return o


# ------------------------------------------------------------------ telescope
def telescope(M):
    b = M["brass"]
    a, e = Vector((8.0, 22.2, -1.5)), Vector((11.3, 26.4, 1.75))
    axis = (e - a)
    L = axis.length
    turn = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    turn.translation = a
    o = [turned([(0, -.5), (.24, -.5), (.34, -.42), (.34, -.2), (.22, -.12), (.22, .5), (.36, .52), (.36, .7), (.33, .72), (.33, 1.9), (.50, 1.92), (.52, 2.15)], b, 18, caps=False),
         turned([(.47, 2.15), (.47, 4.9)], M["leather"], 18, caps=False),
         turned([(.52, 4.9), (.55, 4.95), (.55, 5.15), (.50, 5.2), (.52, L - .5), (.66, L - .4), (.68, L), (.56, L), (.54, L - .3), (0, L - .3)], b, 18, caps=False)]
    for ob in o:
        ob.data.transform(turn)
        ob.data.update()
    mid = a.lerp(e, .47)
    o.append(turned([(.16, -1.7), (.34, -1.6), (.34, -1.2), (.18, -1.1), (.18, -.75), (.50, -.62), (.55, -.42), (.30, -.3)], b, 14))
    put(o[-1], at=(mid.x, mid.y, mid.z))
    for k in range(3):
        t = TAU * k / 3 + .5
        c, s = math.cos(t), math.sin(t)
        o.append(sweep([(mid.x + c * .25, mid.y + s * .25, mid.z - 1.35), (mid.x + c * 1.3, mid.y + s * 1.3, -6), (mid.x + c * 2.5, mid.y + s * 2.5, -11.7)],
                       [(-.17, -.13), (.17, -.13), (.17, .13), (-.17, .13)], M["oak"], up=(-s, c, 0.001)))
    return o


# ------------------------------------------------------------------ jars
def jar_places():
    """(kind, angle, radius from the axis, height of its foot, width, tall)"""
    left, right = WINDOWS[0][0], WINDOWS[2][0]
    P = PIER
    sill = SILL + .02
    return [
        ("storm", -P - .68 * ARC, R - .80, -3.0, .60, 2.35), ("sunset", -P + .70 * ARC, R - .85, -3.0, .56, 2.0),
        ("aurora", -P + .66 * ARC, R - .80, 3.95, .58, 2.45), ("fog", -P - .72 * ARC, R - .84, 3.95, .55, 1.9),
        ("snow", left + 2.6 * ARC, R - .15, sill, .82, 2.5), ("sunset", left - .1 * ARC, R - .1, sill, .70, 1.8),
        ("fog", -3.55 * ARC, R - .1, sill, .80, 2.0), ("storm", -1.75 * ARC, R - .2, sill, .92, 2.75),
        ("aurora", right - 2.75 * ARC, R - .15, sill, .92, 2.85), ("stars", right - .85 * ARC, R - .1, sill, .72, 2.1),
    ]


JAR = [(0, 0), (.90, 0), (1.0, .035), (1.0, .70), (.93, .79), (.68, .87), (.60, .91), (.60, .96), (.70, .975), (.70, 1.0)]


def jars(M):
    """Stoppers and strings are painted here; the glass itself is one instanced mesh."""
    o, marks = [], []
    for k, (kind, d, r, y, w, h) in enumerate(jar_places()):
        p = at(d, r, y)
        o.append(put(turned([(.52 * w, h * .93), (.66 * w, h * 1.0 + .20), (.58 * w, h + .26), (0, h + .26)], M["cork"], 12, caps=False), at=p))
        o.append(put(loop((0, 0, 0), .64 * w, .045, M["cord"], seg=14, sides=5), at=p + Vector((0, 0, h * .925))))
        if k % 3 != 1:                                      # a blank card on a string
            a = math.radians(-d + (-20 if k % 2 else 24))
            tag = plate([(-.18, -.52), (.18, -.52), (.18, -.06), (.08, .06), (-.08, .06), (-.18, -.06)], .03, M["paper"])
            put(tag, rot=(90, 0, 0))
            put(tag, at=(0, -1.03 * w, h * .84), rot=(-6, 9, 0))
            put(tag, at=p, rot=(0, 0, math.degrees(a)))
            o.append(tag)
        e = bpy.data.objects.new("jar_%d_%s" % (k, kind), None)
        e.location, e.scale = p, (w, w, h)
        bpy.context.collection.objects.link(e)
        marks.append(e)
    glass = lathe(JAR, bpy.data.materials.new("jar"), 16, 60, caps=False)
    glass.name = glass.data.name = "jar"
    return o, glass, marks


# ------------------------------------------------------------------ walls
def shelves(M):
    o = []
    for y in (-3.0, 3.95):
        g = [grain(block((2.85, 1.45, .24), M["oak"], .05), "X", y), grain(put(block((2.85, .16, .34), M["oak"], .04), at=(0, -.70, .08)), "X", y + 2)]
        put(g[0], at=(0, 0, -.12))
        for o_ in g:
            put(o_, at=(0, -.78, 0))
        for s in (-1, 1):
            g.append(sweep([(s * .95, -1.25, -.26), (s * .95, -1.05, -.55), (s * .95, -.55, -.75), (s * .95, -.22, -1.15), (s * .95, -.12, -1.5)],
                           [(-.07, -.07), (.07, -.07), (.07, .07), (-.07, .07)], M["iron"], up=(1, 0, .001)))
        o += wall_group(g, -PIER, y)
    return o


def polishing_cloth(M):
    """On its hook by the stove, waiting for whoever loses."""
    V, F, PC = [], [], []
    n, m = 18, 9
    for i in range(n + 1):
        u = i / n * 2 - 1
        for j in range(m + 1):
            t = j / m
            wide = .18 + .72 * t ** .55
            x = u * wide + .10 * math.sin(t * 5)
            fold = math.sin(u * 7 + t * 1.3) * (.05 + .15 * t) + .10 * math.sin(u * 3)
            V.append((x, -.32 - fold - .12 * math.sin(math.pi * min(1, t * 2)), -t * (2.55 - .55 * abs(u) + .2 * math.sin(u * 2.4))))
            PC.append((t * 2.6, u * 1.1, 0))
    for i in range(n):
        for j in range(m):
            F.append((i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j))
    c = mesh(V, F, M["cloth"], 80, PC, toward=(0, -20, -1))
    hook = tube([(0, 0, .1), (0, -.35, .02), (0, -.48, .12), (0, -.44, .26)], .05, M["brass"], 6)
    return wall_group([c, grain(hook)], -PIER - .25 * ARC, -4.35)


def barometer(M):
    """Ivory dial, brass case. The needle is separate: it follows the weather on the table."""
    b = M["brass"]
    o = [turned([(0, 0), (1.42, 0), (1.46, .14), (1.30, .34), (1.16, .40), (1.10, .30), (1.08, .22)], b, 36, caps=False),
         turned([(1.09, .22), (0, .22)], M["paper"], 36, caps=False)]
    for i in range(21):
        a = math.radians(-120 + 12 * i)
        big = i % 5 == 0
        t = block((.045 if big else .025, .17 if big else .10, .02), b)
        put(t, at=(0, .92 if big else .955, .235))
        o.append(put(t, rot=(0, 0, math.degrees(-a))))
    # Little brass pictures instead of words: sun to the right, rain to the left.
    sun = [put(turned([(.13, 0), (.10, .05), (0, .06)], b, 12, caps=False), at=(.52, .22, .22))]
    for k in range(8):
        r = block((.03, .09, .03), b)
        put(r, at=(0, .21, .02))
        put(r, rot=(0, 0, 45 * k))
        sun.append(put(r, at=(.52, .22, .22)))
    rain = [put(orb(.12, M["enamel"], 8, 6, (1, 1, .35)), at=(-.56 + dx, .27 + dy, .23)) for dx, dy in ((0, .03), (.13, -.02), (-.13, -.02))]
    for k in range(3):
        rain.append(put(block((.025, .13, .03), M["enamel"]), at=(-.68 + .12 * k, .06 - .03 * (k % 2), .235), rot=(0, 0, 14)))
    o += sun + rain
    o.append(put(loop((0, 0, 0), .20, .06, b, seg=14, sides=6), at=(0, 1.62, .12)))
    for ob in o:
        put(ob, rot=(90, 0, 0))
    ndl = [plate([(-.035, -.38), (.035, -.38), (.055, 0), (.012, .92), (-.012, .92), (-.055, 0)], .035, M["enamel"]),
           put(turned([(.11, 0), (.11, .06), (.06, .10), (0, .11)], b, 12, caps=False), at=(0, 0, -.01)),
           put(turned([(.09, 0), (.09, .03), (0, .03)], M["enamel"], 10, caps=False), at=(0, -.36, 0))]
    for ob in ndl:
        put(ob, rot=(90, 0, 0))
    for ob in o + ndl:
        if "pc" not in ob.data.attributes:
            grain(ob)
    return wall_group(o, *DIAL_AT), ndl


def knots(M):
    """Framed sailor's work on the right-hand pier."""
    o = []
    w, h = 1.42, 1.95
    prof = [(-.16, 0), (.16, 0), (.16, .16), (.06, .26), (-.06, .22), (-.16, .10)]
    ring = [(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)]
    for k in range(4):
        a, b = Vector(ring[k]), Vector(ring[(k + 1) % 4])
        t = (b - a).normalized() * .15
        o.append(sweep([a - t, b + t], prof, M["oak"], up=(0, -1, .001), seed=k))
    o.append(grain(put(block((2 * w, .06, 2 * h), M["felt"]), at=(0, -.03, 0))))

    def tied(fn, n, cx, cz, s, r=.085):
        pts = []
        for i in range(n):
            x, z, d = fn(TAU * i / n)
            pts.append((cx + x * s, -.17 - d * r * 1.25, cz + z * s))
        o.append(rope(pts, r, M["cord"], 6, closed=True))
    tied(lambda t: ((math.sin(t) + 2 * math.sin(2 * t)) / 3, (math.cos(t) - 2 * math.cos(2 * t)) / 3, -math.sin(3 * t)), 40, -.66, 1.0, .58)
    tied(lambda t: ((2 + math.cos(2 * t)) * math.cos(3 * t) / 3, (2 + math.cos(2 * t)) * math.sin(3 * t) / 3, math.sin(4 * t)), 56, .68, .98, .58)
    tied(lambda t: (math.sin(2 * t + .3) * .9, math.sin(3 * t) * .75, math.cos(5 * t)), 52, -.62, -.62, .62)
    tied(lambda t: (math.sin(t) * .55 + .28 * math.sin(3 * t), math.cos(t) * .95, math.sin(4 * t)), 44, .70, -.62, .62)
    o.append(rope([(x, -.17 + .04 * math.sin(x * 9), -1.55 + .05 * math.sin(x * 9 + 1.5)) for x in np.linspace(-1.05, 1.05, 16)], .10, M["cord"], 6))
    nail = tube([(-1.0, -.06, h), (0, -.10, h + .75), (1.0, -.06, h)], .035, M["cord"], 4)
    o.append(grain(nail))
    o.append(grain(put(orb(.10, M["brass"], 8, 6), at=(0, -.12, h + .75))))
    return wall_group(o, PIER, 4.15)


def rope_coil(M):
    o = [grain(put(turned([(.20, 0), (.16, .12), (.13, .7), (.22, .78), (.20, .95), (0, 1.0)], M["oak"], 10, caps=False), rot=(80, 0, 0)))]
    rnd = np.random.default_rng(8)
    pts = []
    turns, n = 5, 26
    for i in range(turns * n + 1):
        a = TAU * i / n
        k = i / n
        rx = 1.02 + .09 * math.sin(k * 2.3) + .05 * math.sin(k * 5.1)
        rz = 1.35 + .10 * math.sin(k * 1.7 + 1)
        pts.append((math.sin(a) * rx, -.42 - .15 * math.sin(k * 2.6) + .03 * math.cos(a * 3), -1.18 + math.cos(a) * rz))
    o.append(rope(pts, .13, M["rope"], 6))
    for i in range(4):                                  # frapping turns across the coil
        o.append(rope([(math.sin(a) * .42 + .02 * i, -.42 + -math.cos(a) * .34, -1.55 - .24 * i + .05 * math.sin(a)) for a in np.linspace(0, TAU, 10)], .12, M["rope"], 6))
    o.append(rope([(-.05, -.45, -2.45), (.06, -.55, -2.9), (-.03, -.5, -3.4), (.10, -.45, -3.75)], .13, M["rope"], 6))
    return wall_group(o, PIER, .9)


def floats(M):
    """Glass net floats hung from the rib, left to turn in the draught."""
    o = []
    p = at(PIER + 1.2, R - 2.1, 0)
    for (dx, dy, z, r) in ((0, 0, 9.6, 1.0), (.75, .2, 8.0, .78), (-.65, -.1, 7.55, .66)):
        c = p + Vector((dx, dy, z))
        o.append(grain(put(orb(r, M["float_"], 18, 10), at=c)))
        for k in range(3):
            a = math.pi * k / 3 + dx
            pts = [c + Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))) * (r + .02) for t in np.linspace(0, TAU, 19)[:-1]]
            o.append(rope(pts, .04, M["cord"], 4, closed=True))
        o.append(rope([c + Vector((math.cos(t) * (r + .02), math.sin(t) * (r + .02), 0)) for t in np.linspace(0, TAU, 19)[:-1]], .04, M["cord"], 4, closed=True))
        o.append(rope([c + Vector((0, 0, r)), Vector((p.x + dx * .3, p.y, 12.0)), Vector((p.x, p.y + .3, 15.6))], .055, M["rope"], 5))
    return o


def lifebuoy(M):
    V, F, PC = [], [], []
    big, r, n, m = 2.45, .70, 40, 12
    for i in range(n + 1):
        a = TAU * i / n
        for j in range(m + 1):
            b = TAU * j / m
            k = big + math.cos(b) * r
            V.append((math.sin(a) * k, -r * .8 + math.sin(b) * r * .78, math.cos(a) * k))
            PC.append((i / n * 4 + .5, b, 0))
    for i in range(n):
        for j in range(m):
            a = i * (m + 1) + j
            F.append((a, a + 1, a + m + 2, a + m + 1))
    o = [mesh(V, F, M["buoy"], 80, PC)]
    for k in range(4):
        a0 = TAU * (k + .5) / 4 - math.pi / 4
        o.append(put(loop((0, 0, 0), r + .05, .075, M["cord"], axis="Z", seg=14, sides=5), at=(0, 0, 0)))
        t = o[-1]
        grain(t)
        put(t, scale=(1, .8, 1))
        put(t, rot=(0, 0, 0), at=(big, -r * .8, 0))
        put(t, rot=(0, math.degrees(a0), 0))
        pts = []
        for i in range(11):
            f = i / 10
            a = a0 + f * math.pi / 2
            k2 = big + r + .06 - .42 * math.sin(math.pi * f) * (1 if math.cos(a) > -.3 else -.5)
            pts.append((math.cos(a) * k2, -.62 - .30 * math.sin(math.pi * f), -math.sin(a) * k2))
        o.append(rope(pts, .085, M["rope"], 5))
    o.append(grain(put(turned([(.17, 0), (.13, .9), (.24, .95), (0, 1.1)], M["oak"], 10, caps=False), at=(0, 0, 1.55), rot=(80, 0, 0))))
    return wall_group(o, 60, -.35)


def oilskin(M):
    V, F, PC = [], [], []
    n, m = 40, 14
    for i in range(n + 1):
        a = math.radians(-100 + 200 * i / n)
        for j in range(m + 1):
            t = j / m
            w = .42 + 1.35 * min(1, t * 4) ** .7 + .55 * t
            fold = (.04 + .16 * t) * math.sin(a * 6.5 + 1.1 * math.sin(t * 3)) + .05 * math.sin(a * 13 + 2)
            deep = (.45 + .55 * min(1, t * 3)) * (1 + fold)
            V.append((math.sin(a) * w * (1 + fold * .6), -math.cos(a) * deep - .1, -t * 7.4 - .25 * math.cos(a * 3) * t))
            PC.append((t * 7, a * 2, 0))
    for i in range(n):
        for j in range(m):
            F.append((i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j))
    o = [mesh(V, F, M["oilskin"], 70, PC, toward=(0, -20, -3))]
    for s in (-1, 1):
        o.append(grain(tube([(s * 1.35, -.45, -.75), (s * 1.95, -.6, -1.9), (s * 2.12, -.7, -3.4), (s * 2.0, -.85, -4.8)], [.45, .52, .50, .56], M["oilskin"], 10, flat=.75)))
    o.append(sweep([(0, -1.02 - .02 * k, -.7 - k * .8) for k in range(9)], [(-.10, 0), (.10, 0), (.10, .06), (-.10, .06)], M["oilskin"], up=(0, -1, .001)))
    for k in range(4):
        o.append(grain(put(turned([(.13, 0), (.10, .07), (0, .08)], M["brass"], 8, caps=False), at=(.22, -1.10, -1.3 - 1.45 * k), rot=(90, 0, 0))))
    hat = turned([(1.45, -.42), (1.15, -.12), (.78, .05), (.76, .40), (.60, .72), (.30, .88), (0, .92)], M["oilskin"], 20, 60, caps=False)
    put(hat, scale=(1, 1.12, 1))
    o.append(put(hat, at=(.05, -.85, .55), rot=(24, 0, 6)))
    o.append(grain(put(turned([(.2, 0), (.14, .8), (.24, .9), (0, 1.0)], M["oak"], 10, caps=False), at=(0, 0, .35), rot=(80, 0, 0))))
    return wall_group(o, 74, 3.1)
