"""The round room itself: limewashed wall, three tall windows, oak ribs, dome and floor."""
from room_kit import *

SILL = -5.0
TOP = 15.6
SPLAY = .5                 # the opening is wider on the room side
PANE = R + 1.6             # distance of the glass from the room axis, along each window's middle
ARC = 180 / math.pi / R    # degrees per unit of wall
# angle, half width of glass, height where the arch begins
WINDOWS = [(-13.8 * ARC, 3.8, 6.9), (0.0, 4.4, 8.0), (13.8 * ARC, 3.8, 6.9)]
PIER = 7.2 * ARC
SPAN = 112


def materials():
    return dict(
        lime=finish("lime", "#aea38f", "#6b6570", "#dccfb4", "lime", vary=.45, edge=.1, wear=.3),
        stone=finish("dressing", "#8f8378", "#4b4550", "#d0c1a5", "stone", edge=.11, wear=.85, relief=1.0),
        oak=finish("oak", "#6e4627", "#2c1910", "#b07c49", "wood", edge=.09, wear=.7),
        boards=finish("boards", "#5d3c25", "#28170e", "#94683e", "boards", edge=.05, wear=.4),
        roof=finish("roof", "#4d3a30", "#241812", "#7a5c40", "boards", scale=.8, edge=.05, wear=.3),
        brass=finish("brass", "#b3803a", "#3b2414", "#f6d58c", "metal", scale=1.2, edge=.05, wear=.8, metal=1.0, gloss=.7),
    )


def outline(w, spring, g, n=22):
    """Window edge from the left foot over the arch to the right foot, in wall units."""
    k = w + g
    pts = [(-k, SILL + (spring - SILL) * i / 6) for i in range(6)]
    pts += [(-math.cos(math.pi * i / n) * k, spring + math.sin(math.pi * i / n) * k) for i in range(n + 1)]
    return pts + [(k, SILL + (spring - SILL) * i / 6) for i in range(5, -1, -1)]


def inside(u, y, w, spring, g=0.0):
    k = w + g
    return abs(u) < k and y > SILL and (y < spring or u * u + (y - spring) ** 2 < k * k)


def pane_at(deg, u, y, inward=0.0):
    a = math.radians(deg)
    r = PANE - inward
    return Vector((MID[0] + r * math.sin(a) + u * math.cos(a), MID[1] + r * math.cos(a) - u * math.sin(a), y))


def wall(mat):
    lim = math.radians(SPAN) * R
    foot = SILL - .7
    P, E = [], []

    def loop_(pts):
        b = len(P)
        P.extend(pts)
        E.extend((b + i, b + (i + 1) % len(pts)) for i in range(len(pts)))

    nx = 80
    ny = 10
    edge = [(-lim + 2 * lim * i / nx, foot) for i in range(nx)] + [(lim, foot + (TOP - foot) * i / ny) for i in range(ny)]
    edge += [(lim - 2 * lim * i / nx, TOP) for i in range(nx)] + [(-lim, TOP - (TOP - foot) * i / ny) for i in range(ny)]
    loop_(edge)
    holes = [(math.radians(d) * R, w, s) for d, w, s in WINDOWS]
    for c, w, s in holes:
        loop_([(c + u, y) for u, y in outline(w, s, SPLAY)])
    rnd = np.random.default_rng(4)
    s = -lim + 1.2
    while s < lim - 1:
        step = 1.45 if abs(s) < 21 else 3.0
        for j in range(1, 14):
            q = (s + rnd.uniform(-.15, .15), foot + (TOP - foot) * j / 14 + rnd.uniform(-.1, .1))
            if not any(inside(q[0] - c, q[1], w, sp, SPLAY + .45) and True for c, w, sp in holes) and \
                    not any(abs(q[0] - c) < w + 1 and abs(q[1] - SILL) < .5 for c, w, sp in holes):
                P.append(q)
        s += step
    v2, _, f2, *_ = delaunay_2d_cdt([Vector(p) for p in P], E, [], 0, 1e-4)
    F = []
    for f in f2:
        cx = sum(v2[i].x for i in f) / len(f)
        cy = sum(v2[i].y for i in f) / len(f)
        if not any(inside(cx - c, cy, w, sp, SPLAY) for c, w, sp in holes):
            F.append(tuple(f))
    V, PC = [], []
    for p in v2:
        # Hand-laid plaster is never quite true.
        lump = .16 * mnoise.noise(Vector((p.x * .22, p.y * .22, 3))) + .07 * mnoise.noise(Vector((p.x * .8, p.y * .8, 7)))
        V.append(at(p.x * ARC, R + lump, p.y))
        PC.append((p.x, p.y, 0))
    return mesh(V, F, mat, 60, PC, toward=(0, 4, 5))


def reveal(deg, w, sp, mat):
    rows = [(SPLAY, None), (SPLAY * .55, .45), (0.0, 1.0)]
    V, F, PC = [], [], []
    outer = outline(w, sp, SPLAY)
    inner = outline(w, sp, 0.0)
    n = len(outer)
    run = 0
    for i in range(n):
        if i:
            run += math.dist(outer[i], outer[i - 1])
        a = at(deg + outer[i][0] * ARC, R - .05, outer[i][1])
        b = pane_at(deg, *inner[i])
        for k, t in enumerate((0, .5, 1)):
            V.append(a.lerp(b, t))
            PC.append((run, t * 2, 0))
    for i in range(n - 1):
        for k in range(2):
            F.append((i * 3 + k, i * 3 + k + 1, (i + 1) * 3 + k + 1, (i + 1) * 3 + k))
    return mesh(V, F, mat, 50, PC, toward=at(deg, R - 3, 3))


def dressing(deg, w, sp, mat, seed):
    """Cut stones around the opening, a keystone at the crown."""
    rnd = np.random.default_rng(seed)
    out = []
    g0, k = SPLAY - .14, w + SPLAY

    def stone(q, proud):
        V = []
        jig = rnd.uniform(-.045, .045, (4, 2))
        for r in (R - proud, R + .3):
            for (u, y), j in zip(q, jig):
                V.append(at(deg + (u + j[0]) * ARC, r, y + j[1]))
        F = [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        tone = float(rnd.integers(1, 90))
        ob = mesh(V, F, mat, 30, [(v.x, v.z, tone) for v in V], toward=(0, 4, 4))
        out.append(bevel_(ob, .11, 40))

    y = SILL
    i = 0
    while y < sp - .3:
        h = min(rnd.uniform(1.15, 1.75), sp - y)
        if sp - y - h < .7:
            h = sp - y
        for s in (-1, 1):
            wide = (.82 if (i + (s > 0)) % 2 else 1.28) + rnd.uniform(-.06, .06)
            a, b = s * (k - .14), s * (k + wide)
            out_q = [(a, y + .03), (b, y + .03), (b, y + h - .03), (a, y + h - .03)]
            stone(out_q, .34 + rnd.uniform(0, .12))
        y += h
        i += 1
    n = 13
    for i in range(n):
        a0, a1 = math.pi * i / n + .008, math.pi * (i + 1) / n - .008
        key = i == n // 2
        wide = 1.45 if key else (.98 + .22 * (i % 2)) + rnd.uniform(-.05, .05)
        ri, ro = w + g0 - (.12 if key else 0), k + wide
        if key:
            a0, a1 = a0 - .035, a1 + .035
        q = [(-math.cos(a0) * ri, sp + math.sin(a0) * ri), (-math.cos(a0) * ro, sp + math.sin(a0) * ro),
             (-math.cos(a1) * ro, sp + math.sin(a1) * ro), (-math.cos(a1) * ri, sp + math.sin(a1) * ri)]
        stone(q, .62 if key else .36 + rnd.uniform(0, .12))
    return out


def bar(deg, pts, width, depth, mat, closed=False, back=0.12):
    """A glazing bar with chamfered edges, lying just inside the glass."""
    n = len(pts)
    V, F, PC = [], [], []
    run = 0.0
    prof = [(-.5, 0.0), (-.5, .55), (-.2, 1.0), (.2, 1.0), (.5, .55), (.5, 0.0)]
    m = len(prof)
    count = n + 1 if closed else n
    for i in range(count):
        p = Vector(pts[i % n])
        a = Vector(pts[(i - 1) % n]) if closed or i else p
        b = Vector(pts[(i + 1) % n]) if closed or i < n - 1 else p
        d0, d1 = (p - a), (b - p)
        d0 = d0.normalized() if d0.length > 1e-6 else d1.normalized()
        d1 = d1.normalized() if d1.length > 1e-6 else d0
        t = (d0 + d1).normalized()
        nor = Vector((-t.y, t.x)) / max(.5, t.dot(d0))
        if i:
            run += (p - a).length
        for o, z in prof:
            q = p + nor * o * width
            V.append(pane_at(deg, q.x, q.y, back + z * depth))
            PC.append((run, o, z))
    for i in range(count - 1):
        for j in range(m - 1):
            F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
    return mesh(V, F, mat, 35, PC, toward=at(deg, R - 8, 4))


def glazing(deg, w, sp, mat):
    """Brass bars: a clear round pane inside a ring of rays, tall lights below."""
    ring = w * .74
    o = [bar(deg, outline(w, sp, -.08), .36, .42, mat, closed=True)]
    o.append(bar(deg, [(math.cos(2 * math.pi * i / 36) * ring, sp + math.sin(2 * math.pi * i / 36) * ring) for i in range(36)], .30, .40, mat, closed=True))
    for i in range(9):
        a = math.pi * i / 8
        c, s = math.cos(a), math.sin(a)
        o.append(bar(deg, [(c * ring, sp + s * ring), (c * w, sp + s * w)], .15, .28, mat))
    x = w * .37
    foot = sp - math.sqrt(ring * ring - x * x)
    for s in (-1, 1):
        o.append(bar(deg, [(s * x, SILL), (s * x, foot)], .17, .32, mat))
    span = sp - ring - SILL
    for f in (.36, .74):
        y = SILL + span * f
        o.append(bar(deg, [(-w, y), (w, y)], .15, .30, mat))
    boss = lathe([(0, 0), (.34, 0), (.40, .10), (.28, .24), (0, .32)], mat, 12)
    put(boss, rot=(90, 0, 0))
    put(boss, rot=(0, 0, -deg))
    put(boss, at=pane_at(deg, 0, sp + ring, .45))
    o.append(grain(boss))
    return o


def rib_path(deg, y0):
    pts = [at(deg, R - .55, y0), at(deg, R - .62, 11.5), at(deg, R - .75, 14)]
    for i in range(10):
        a = math.pi / 2 * i / 9
        pts.append(at(deg, 2.5 + (R - 3.4) * math.cos(a), 16 + 11.0 * math.sin(a)))
    return pts


def shell():
    M = materials()
    back, side = [], []
    back.append(density(wall(M["lime"]), 1.0))
    for i, (d, w, sp) in enumerate(WINDOWS):
        back.append(density(reveal(d, w, sp, M["lime"]), .8))
        back += [density(o, .95) for o in dressing(d, w, sp, M["stone"], 20 + i)]
        back += [density(o, .85) for o in glazing(d, w, sp, M["brass"])]
        half = (w + SPLAY + 1.35) * ARC
        s = curved_box(d - half, d + half, SILL - .62, SILL + .02, R - 1.15, R + 1.75, M["stone"], 8, .10, seed=i + 2)
        back.append(density(s, .9))
    # Panelling under the sills, a moulded rail over it.
    n = 72
    V, F, PC = [], [], []
    for i in range(n + 1):
        d = -SPAN + 2 * SPAN * i / n
        for y in (-11.8, -8.4, SILL - .6):
            V.append(at(d, R - .22, y))
            PC.append((y, math.radians(d) * R, 0))
    for i in range(n):
        for j in range(2):
            F.append((i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j))
    side.append(density(mesh(V, F, M["boards"], 60, PC, toward=(0, 4, 0)), .62))
    side.append(density(curved_box(-SPAN, SPAN, SILL - 1.05, SILL - .60, R - .72, R + .1, M["oak"], 72, .12), .62))
    side.append(density(curved_box(-SPAN, SPAN, TOP - 1.0, TOP + .55, R - 1.0, R + .1, M["oak"], 72, .16), .6))
    sec = [(-.50, -.62), (.50, -.62), (.50, .50), (.36, .64), (-.36, .64), (-.50, .50)]
    for k, d in enumerate((-PIER, PIER, -50, 50, -78, 78, -106, 106)):
        near = abs(d) < 20
        side.append(density(sweep(rib_path(d, 8.3), sec, M["oak"], up=(math.sin(math.radians(d)), math.cos(math.radians(d)), 0.001), seed=k), .7 if near else .4))
        c = curved_box(d - .80 * ARC, d + .80 * ARC, 7.0, 8.4, R - 1.25, R + .1, M["stone"], 1, .12, seed=k + 9)
        for v in c.data.vertices:           # a corbel leans out from the wall
            if v.co.z < 7.6:
                e = at(d, 1, 0) - at(d, 0, 0)
                flat = Vector((v.co.x, v.co.y, 0)) - Vector((MID[0], MID[1], 0))
                v.co += e * max(0, R - .25 - flat.length) * .8
        side.append(density(c, .7 if near else .4))
    # Curved braces carry the ring beam between the arches.
    for k, d in enumerate((-PIER, PIER)):
        for s in (-1, 1):
            pts = []
            for i in range(9):
                f = i / 8
                pts.append(at(d + s * (.25 + 2.55 * f ** 2.1) * ARC, R - .62, 9.6 + 5.2 * f))
            e = at(d, 1, 0) - at(d, 0, 0)
            side.append(density(sweep(pts, [(-.32, -.34), (.32, -.34), (.32, .24), (.22, .34), (-.22, .34), (-.32, .24)], M["oak"], up=-e + Vector((0, 0, .001)), seed=k * 2 + s), .75))
    # Boarded dome.
    V, F, PC = [], [], []
    m = 9
    for i in range(37):
        d = -SPAN + 2 * SPAN * i / 36
        for j in range(m):
            a = math.pi / 2 * j / (m - 1)
            V.append(at(d, .5 + (R - .5) * math.cos(a), TOP + .7 + 11.4 * math.sin(a)))
            PC.append((a * 20, math.radians(d) * R * max(.15, math.cos(a)), 1))
    for i in range(36):
        for j in range(m - 1):
            F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
    side.append(density(mesh(V, F, M["roof"], 60, PC, toward=(0, 4, 4)), .28))
    V, F, PC = [], [], []
    for i in range(25):
        d = -SPAN + 2 * SPAN * i / 24
        for j, r in enumerate((7, 14, 20, R)):
            p = at(d, r, -11.7)
            V.append(p)
            PC.append((p.y, p.x, 0))
    for i in range(24):
        for j in range(3):
            F.append((i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j))
    side.append(density(mesh(V, F, M["boards"], 60, PC, toward=(0, 4, 5)), .28))
    return back + side


def panes():
    """One arch of glass per window. UV is in wall units: across from the middle, and height."""
    out = []
    for k, (deg, w, sp) in enumerate(WINDOWS):
        o = outline(w, sp, .06)
        V = [pane_at(deg, 0, (SILL + sp) / 2)] + [pane_at(deg, u, y) for u, y in o]
        P = [(0, (SILL + sp) / 2)] + o
        F = [(0, i, i % len(o) + 1) for i in range(1, len(o) + 1)]
        ob = mesh(V, F, bpy.data.materials.new("pane"), 60, None, toward=(0, 4, 4))
        me = ob.data
        uv = me.uv_layers.new(name="UVMap")
        for l in me.loops:
            uv.data[l.index].uv = P[l.vertex_index]
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        for l in me.loops:
            ca.data[l.index].color = (k / 2, w / 8, sp / 16, 1)
        me.attributes.remove(me.attributes["pc"])
        out.append(ob)
    ob = join(out, "panes")
    ob.data.color_attributes.active_color = ob.data.color_attributes["Col"]
    return ob
