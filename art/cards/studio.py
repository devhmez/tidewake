"""Shared stage for the card pictures: painted props, islands, light, camera and finish.

Props are sculpted and painted with the same tools as the creatures, so the
pictures look like photographs of the game's own miniatures.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "creatures"))
from kit import *
from kit import _rot

CARDS = os.path.join(ROOT, "assets", "cards")
W, H = 640, 360
SS = 2  # supersampling
NAVY = "#0b1530"


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("night")
    sc.world = w
    w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = w.node_tree.nodes.new("ShaderNodeBackground")
        out = w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*lin(rgb("#2c3f78")), 1)
    bg.inputs[1].default_value = 0.42
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ materials
def nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def painted(spec=0.4, glow_color=None, glow=6.0, coat=0.0):
    """Reads the painted colour from `Col` and roughness / glow from `Mask`."""
    m, nt, out = nodes("painted")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"
    k = nt.nodes.new("ShaderNodeAttribute"); k.attribute_name = "Mask"
    s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(k.outputs["Color"], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Coat Weight"].default_value = coat
    if glow_color is not None:
        x = nt.nodes.new("ShaderNodeMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = glow
        nt.links.new(s.outputs[2], x.inputs[0])
        nt.links.new(x.outputs[0], b.inputs["Emission Strength"])
        b.inputs["Emission Color"].default_value = (*lin(rgb(glow_color)), 1)
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


def light_mat(color, strength, alpha=1.0, attr=False):
    """Pure light, optionally faded by the alpha painted into `Col`."""
    m, nt, out = nodes("light")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*lin(rgb(color)), 1)
    e.inputs[1].default_value = strength
    t = nt.nodes.new("ShaderNodeBsdfTransparent")
    x = nt.nodes.new("ShaderNodeMixShader")
    x.inputs[0].default_value = alpha
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"
        nt.links.new(a.outputs["Color"], e.inputs[0])
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = alpha
        nt.links.new(a.outputs["Alpha"], k.inputs[0])
        nt.links.new(k.outputs[0], x.inputs[0])
    nt.links.new(t.outputs[0], x.inputs[1])
    nt.links.new(e.outputs[0], x.inputs[2])
    nt.links.new(x.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ props
class Prop(Part):
    def __init__(self, name, shapes, lo, hi, voxel=0.02, **kw):
        kw.setdefault("tris", 10 ** 9)
        super().__init__(name, shapes, voxel=voxel, **kw)
        self.lo, self.hi = np.array(lo, float), np.array(hi, float)

    def bounds(self):
        return self.lo, self.hi


class _Brush:
    _shade = Creature._shade

    def __init__(self, parts):
        self.parts = parts


def attribute(me, name, rgba):
    a = me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.asarray(rgba, np.float32).ravel())


def make(part, mat=None, others=(), at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Sculpt and paint one prop, then place it."""
    ob = part.mesh()
    if ob.name not in bpy.context.scene.collection.all_objects:
        link(ob)
    me = ob.data
    P = np.array([v.co[:] for v in me.vertices])
    brush = _Brush([part, *others])
    col, msk = [], []
    for c in np.array_split(P, max(1, len(P) // 60000)):
        a, b = brush._shade(part, c, part.grad(c))
        col.append(a), msk.append(b)
    col, msk = np.concatenate(col), np.concatenate(msk)
    attribute(me, "Col", np.concatenate([lin(col), np.ones((len(P), 1))], 1))
    attribute(me, "Mask", np.concatenate([msk, np.ones((len(P), 1))], 1))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat or painted())
    ob.location, ob.scale = at, (scale,) * 3 if isinstance(scale, (int, float)) else scale
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def strip(pts, width, side, color, alpha=None, mat=None, thick=0.0):
    """A ribbon through `pts`; `width` and `alpha` are lists spread along it and
    `side` gives the cross direction (one vector, or one per point)."""
    P = np.array(pts, float)
    n = len(P)
    S = np.broadcast_to(np.array(side, float), (n, 3))
    S = S / np.linalg.norm(S, axis=1)[:, None]
    t = np.linspace(0, 1, n)
    w = np.interp(t, np.linspace(0, 1, len(width)), width)
    al = np.ones(n) if alpha is None else np.interp(t, np.linspace(0, 1, len(alpha)), alpha)
    cols = np.array([rgb(c) if isinstance(c, str) else c for c in (color if isinstance(color, (list, tuple)) else [color])])
    C = np.stack([np.interp(t, np.linspace(0, 1, len(cols)), cols[:, k]) for k in range(3)], 1)
    across = np.linspace(-1, 1, 9)
    V, A, F = [], [], []
    for j, u in enumerate(across):
        V.append(P + S * (u * w)[:, None])
        A.append(np.concatenate([lin(C), (al * (1 - abs(u) ** 2.2) if alpha is not None else al)[:, None]], 1))
    V, A = np.concatenate(V), np.concatenate(A)
    for j in range(len(across) - 1):
        for i in range(n - 1):
            a = j * n + i
            F.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new("strip")
    me.from_pydata([tuple(v) for v in V], [], F)
    attribute(me, "Col", A)
    attribute(me, "Mask", np.tile([1, 0.45, 0, 1], (len(V), 1)))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat or light_mat("#ffffff", 2.0, 1.0, True))
    ob = link(bpy.data.objects.new("strip", me))
    if thick:
        m = ob.modifiers.new("solid", "SOLIDIFY"); m.thickness = thick; m.offset = 0
    return ob


def beads(pts, radii, mat):
    """Many small spheres in one mesh: motes, sparks, spray."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    src = bpy.context.object
    v0 = np.array([v.co[:] for v in src.data.vertices])
    f0 = [tuple(p.vertices) for p in src.data.polygons]
    bpy.data.objects.remove(src, do_unlink=True)
    V, F = [], []
    for i, (p, r) in enumerate(zip(pts, radii)):
        V.append(v0 * r + np.array(p))
        F += [tuple(a + i * len(v0) for a in f) for f in f0]
    me = bpy.data.meshes.new("beads")
    me.from_pydata([tuple(v) for v in np.concatenate(V)], [], F)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    return link(bpy.data.objects.new("beads", me))


def motes(n, lo, hi, color, strength=6, seed=1, size=(0.006, 0.016)):
    """Drifting specks. They stay behind the subject so nothing crosses a face."""
    r = np.random.default_rng(seed)
    lo = (lo[0], 0.45, lo[2])
    return beads(r.uniform(lo, hi, (n, 3)), r.uniform(*size, n), light_mat(color, strength))


# ------------------------------------------------------------------ islands
ROCK, ROCK_L, SAND, OCHRE = "#3a3f63", "#7d7a99", "#f0c47c", "#c9803a"
WATER, DEEPW, FOAM = "#35c6c4", "#0c6a8c", "#eafff8"


def cracks(p, f, seed=5, jitter=0.85):
    """Distance to the nearest Voronoi border in the ground plane."""
    warp = np.stack([fbm(p, 2.2, seed + 11), fbm(p, 2.2, seed + 12)], 1) - 0.5
    q = (p[:, :2] + warp * 0.55 + (np.stack([noise(p, 9, seed + 13), noise(p, 9, seed + 14)], 1) - 0.5) * 0.05) * f
    cell = np.floor(q)
    best, second, cb, cs = np.full(len(p), 9.0), np.full(len(p), 9.0), np.zeros((len(p), 2)), np.zeros((len(p), 2))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = cell + (dx, dy)
            z = np.concatenate([c, np.zeros((len(p), 1))], 1) + 0.5
            s = c + 0.5 + (np.stack([noise(z, 1, seed), noise(z, 1, seed + 1)], 1) - 0.5) * jitter
            d = np.linalg.norm(q - s, axis=1)
            nearer = d < best
            second = np.where(nearer, best, np.minimum(second, d))
            cs = np.where(nearer[:, None], cb, np.where((d <= second)[:, None], s, cs))
            cb = np.where(nearer[:, None], s, cb)
            best = np.where(nearer, d, best)
    return (second - best) / f, noise(np.concatenate([np.floor(cb), np.zeros((len(p), 1))], 1) + 0.5, 1, seed + 7)


def island(wet, seed=1, rx=1.55, ry=1.25, at=(0, 0, 0), scale=1.0, crack=0.0, hot=None, voxel=0.026):
    """One slice of the archipelago: a layered rock plug with a sand or water top."""
    def reach(p):
        a = np.arctan2(p[:, 1] / ry, p[:, 0] / rx)
        lobe = 1 + 0.050 * np.sin(3 * a + seed) + 0.035 * np.sin(5 * a + seed * 2.1) + 0.020 * np.sin(9 * a + seed)
        return np.hypot(p[:, 0] / rx, p[:, 1] / ry) / lobe

    def body(p):
        r = reach(p)
        z = p[:, 2]
        prof = np.interp(-z, [0, 0.10, 0.22, 0.30, 0.55, 0.62, 0.90, 1.25], [1.0, 1.02, 0.97, 0.90, 0.80, 0.70, 0.50, 0.05])
        rough = (fbm(p * np.array([1, 1, 1.6]), 3.6, seed + 3) - 0.5) * 0.16 * step(-0.02, -0.16, z)
        side = (r - prof) * min(rx, ry) * 0.75 + rough
        top = z - 0.02 * np.sin(p[:, 0] * 3 + seed) * np.cos(p[:, 1] * 4)
        if wet:
            # A shallow basin held by a low sandy rim.
            top = z - 0.055 * step(0.74, 0.90, r) + 0.09 * step(0.88, 0.62, r)
        elif crack:
            e, h = cracks(p, crack, seed)
            top = z - 0.030 * h + 0.055 * step(0.045, 0.0, e)
        else:
            top = z - 0.016 * np.sin(p[:, 0] * 15 + p[:, 1] * 6 + 3 * fbm(p, 1.6, 4))
        k = 0.05
        m = np.clip(0.5 + 0.5 * (side - top) / k, 0, 1)
        return top * (1 - m) + side * m + k * m * (1 - m)

    def paint(p, n, base):
        r, z = reach(p), p[:, 2]
        band = np.sin((z + 0.05 * fbm(p, 3, 8)) * 30 + seed)
        rock = mix(np.broadcast_to(rgb(ROCK), p.shape), rgb(ROCK_L), step(0.0, 0.9, band) * 0.45 + step(0.55, 0.8, fbm(p, 5, 12)) * 0.25)
        rock = mix(rock, rgb("#23284a"), step(-0.35, -0.95, z) * 0.7)
        if wet:
            soil = mix(np.broadcast_to(rgb("#d8c08a"), p.shape), rgb("#6fae74"), step(0.45, 0.62, fbm(p, 4.5, 6)) * step(0.80, 0.90, r) * 0.85)
        else:
            soil = mix(np.broadcast_to(rgb(SAND), p.shape), rgb(OCHRE), step(0.35, 0.75, fbm(p, 3.0, 6)) * 0.55)
            soil = mix(soil, rgb("#fbe0a6"), step(0.3, 1.0, np.sin(p[:, 0] * 15 + p[:, 1] * 6 + 3 * fbm(p, 1.6, 4))) * 0.4 * (not crack))
        if crack:
            e, h = cracks(p, crack, seed)
            e2, h2 = cracks(p, crack * 2.6, seed + 40)
            soil = mix(soil, rgb("#b5682f"), h * 0.45 + h2 * 0.15)
            soil = mix(soil, rgb("#ffdf9c"), step(0.03, 0.10, e) * step(0.45, 0.7, fbm(p, 4, 18)) * 0.45)
            soil = mix(soil, rgb("#7a3a1e"), step(0.014, 0.003, e2) * step(0.40, 0.55, h) * 0.75)
            soil = mix(soil, rgb("#4a1c14"), step(0.042, 0.014, e))
        c = mix(rock, soil, step(-0.13, -0.05, z + (fbm(p, 7, 2) - 0.5) * 0.10) * step(-0.2, 0.3, n[:, 2] + 0.25))
        return c

    def heat(p):
        if not hot:
            return np.zeros(len(p))
        e, _ = cracks(p, crack, seed)
        return step(0.020, 0.004, e) * step(-0.12, -0.03, p[:, 2])

    lo, hi = (-rx * 1.2, -ry * 1.2, -1.28), (rx * 1.2, ry * 1.2, 0.16)
    obs = [make(Prop("island", [Shape(body, rgb(SAND), "x")], lo, hi, voxel, paint=paint, rough=0.85, glow=heat),
                painted(0.25, hot, 5.0), at=at, scale=scale)]
    if wet:
        obs.append(water(reach, rx, ry, seed, at, scale))
    return obs


def water(reach, rx, ry, seed, at, scale, rings=()):
    """Lagoon surface: deep centre, pale shallows, a drawn foam line."""
    n = 220
    xs, ys = np.meshgrid(np.linspace(-rx, rx, n), np.linspace(-ry, ry, n), indexing="ij")
    p = np.stack([xs.ravel(), ys.ravel(), np.zeros(n * n)], 1)
    r = reach(p)
    wave = 0.010 * np.sin(p[:, 0] * 13 + 4 * fbm(p, 2, 3)) + 0.009 * np.sin(p[:, 1] * 17 + p[:, 0] * 5 + 4 * fbm(p, 2.5, 9))
    p[:, 2] = -0.012 + wave
    shore = r + (fbm(p, 6, seed) - 0.5) * 0.06
    c = mix(np.broadcast_to(rgb(DEEPW), p.shape), rgb(WATER), step(0.25, 0.75, shore + (fbm(p, 3, 14) - 0.5) * 0.25))
    c = mix(c, rgb("#9ff0dc"), step(0.70, 0.84, shore) * 0.7)
    c = mix(c, rgb(FOAM), step(0.030, 0.010, np.abs(shore - 0.845)) * 0.95)
    c = mix(c, rgb(FOAM), step(0.016, 0.004, np.abs(shore - 0.72)) * step(0.45, 0.6, fbm(p, 5, 31)) * 0.7)
    ok = r < 0.93
    idx = -np.ones(n * n, int)
    idx[ok] = np.arange(ok.sum())
    F = []
    for i in range(n - 1):
        for j in range(n - 1):
            q = (i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)
            if all(ok[a] for a in q):
                F.append(tuple(int(idx[a]) for a in q))
    me = bpy.data.meshes.new("water")
    me.from_pydata([tuple(v) for v in p[ok]], [], F)
    attribute(me, "Col", np.concatenate([lin(c[ok]), np.ones((ok.sum(), 1))], 1))
    attribute(me, "Mask", np.tile([1, 0.10, 0, 1], (ok.sum(), 1)))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.materials.append(painted(0.6))
    ob = link(bpy.data.objects.new("water", me))
    ob.location, ob.scale = at, (scale,) * 3
    return ob


def stones(spots, color="#6d6b8c", seed=2):
    """Rounded boulders: [(x, y, z, r)]."""
    r = np.random.default_rng(seed)
    out = []
    for x, y, z, s in spots:
        sh = [ellipsoid((0, 0, 0), (s, s * 0.85, s * 0.72), color, "x", rot=tuple(r.uniform(-25, 25, 3)))]
        sh.append(ellipsoid((s * 0.45, -s * 0.1, -s * 0.2), (s * 0.6, s * 0.6, s * 0.45), color, "x", k=s * 0.25))
        b = s * 1.4
        out.append(make(Prop("stone", sh, (-b,) * 3, (b,) * 3, s / 14, rough=0.8,
                             paint=lambda p, n, c: mix(c, rgb("#7fae78"), step(0.45, 0.9, n[:, 2] + (fbm(p, 9, 3) - 0.5)) * 0.7)), at=(x, y, z)))
    return out


def reeds(roots, h=0.5, color=("#2f7d5a", "#a8d977"), seed=3, lean=0.25):
    r = np.random.default_rng(seed)
    for x, y, z in roots:
        for _ in range(5):
            a, l = r.uniform(0, 6.28), r.uniform(0.6, 1.1) * h
            d = np.array([math.cos(a), math.sin(a) * 0.6, 0]) * l * lean * r.uniform(0.5, 1.6)
            b = np.array([x, y, z]) + r.uniform(-0.05, 0.05, 3) * (1, 1, 0)
            strip(bezier([b, b + (0, 0, l * 0.6), b + d + (0, 0, l)], 12), [0.018, 0.022, 0.014, 0.002], (math.sin(a) + 0.3, 1, 0) if r.random() < 0.3 else (1, 0.2, 0), list(color), None, painted(0.3))


# ------------------------------------------------------------------ creatures
GLOW = {"ray": "#7ff0ff", "ram": "#ff7a2e", "turtle": "#7dffd0", "fox": "#ffc25a", "owl": "#cdbcff", "beetle": "#ff6a3c"}


def textured(name, light, glow, metal=False):
    """The game's painted textures with every glow tier lit. In a table piece the low
    half of the third mask channel is metal and only the high half glows."""
    m, nt, out = nodes("crew")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    alb, msk = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeTexImage")
    alb.image = bpy.data.images.load(os.path.join(MODELS, name + "_albedo.png"))
    msk.image = bpy.data.images.load(os.path.join(MODELS, name + "_mask.png"))
    msk.image.colorspace_settings.name = "Non-Color"
    s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(msk.outputs[0], s.inputs[0])
    nt.links.new(alb.outputs[0], b.inputs["Base Color"])
    nt.links.new(s.outputs[1], b.inputs["Roughness"])
    g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.55 if metal else 0.16
    if metal:
        k = nt.nodes.new("ShaderNodeMapRange")
        k.interpolation_type = "LINEAR"
        k.inputs["From Max"].default_value = 0.45
        w = nt.nodes.new("ShaderNodeMath"); w.operation = "SUBTRACT"
        nt.links.new(s.outputs[2], k.inputs["Value"])
        nt.links.new(k.outputs[0], w.inputs[0]); nt.links.new(g.outputs[0], w.inputs[1])
        nt.links.new(w.outputs[0], b.inputs["Metallic"])
        # Carved signs read as letters at card size, so they sink into the stone here.
        c = nt.nodes.new("ShaderNodeMix"); c.data_type = "RGBA"
        c.inputs["B"].default_value = (*lin(rgb("#56658c")), 1)
        nt.links.new(g.outputs[0], c.inputs["Factor"]); nt.links.new(alb.outputs[0], c.inputs["A"])
        nt.links.new(c.outputs["Result"], b.inputs["Base Color"])
    x = nt.nodes.new("ShaderNodeMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = glow
    nt.links.new(s.outputs[2], g.inputs[0]); nt.links.new(g.outputs[0], x.inputs[0])
    nt.links.new(x.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (*lin(rgb(light)), 1)
    b.inputs["Specular IOR Level"].default_value = 0.5
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


def creature(cid, clip, t, yaw, at=(0, 0, 0), scale=1.0, glow=2.2, pitch=0, roll=0):
    """Append a finished crew member from its source file and freeze it mid-clip."""
    path = os.path.join(SOURCE, cid + ".blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("body", "rig")]
        dst.actions = list(src.actions)
    obs = {o.name.split(".")[0]: o for o in dst.objects}
    body, rig = obs["body"], obs["rig"]
    link(body), link(rig)
    act = next(a for a in dst.actions if a.name.split(".")[0] == clip)
    rig.animation_data_create()
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    f = t * FPS
    bpy.context.scene.frame_set(int(f), subframe=f % 1)
    pivot = link(bpy.data.objects.new("pivot", None))
    rig.parent = pivot
    pivot.rotation_euler = [math.radians(a) for a in (pitch, roll, yaw)]
    pivot.location, pivot.scale = at, (scale,) * 3
    m = textured(cid, GLOW[cid], glow)
    body.data.materials.clear()
    body.data.materials.append(m)
    return pivot


# ------------------------------------------------------------------ light, backdrop, camera
def lamp(kind, at, target, color, power, size=1.0):
    l = bpy.data.lights.new(kind, kind)
    l.energy, l.color = power, tuple(lin(rgb(color)))
    if kind == "AREA":
        l.size = size
    elif kind == "SUN":
        l.angle = size
    else:
        l.shadow_soft_size = size
    o = link(bpy.data.objects.new("lamp", l))
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def piece(name, at=(0, 0, 0), yaw=0, scale=1.0, light="#a8ffe6", glow=3.0):
    """A finished table piece (no rig) from its source file."""
    with bpy.data.libraries.load(os.path.join(SOURCE, name + ".blend")) as (src, dst):
        dst.objects = list(src.objects)
    pivot = link(bpy.data.objects.new("pivot", None))
    out_ = {}
    for o in dst.objects:
        if o.type != "MESH":
            continue
        link(o)
        o.parent = pivot
        out_[o.name.split(".")[0]] = o
    pivot.location, pivot.scale, pivot.rotation_euler = at, (scale,) * 3, (0, 0, math.radians(yaw))
    out_["body"].data.materials.clear()
    out_["body"].data.materials.append(textured(name, light, glow, True))
    return out_


def lights(key="#ffd3a0", rim="#7fb4ff", k=1.0, r=1.0, aim=(0, 0, 0.6), fill="#7d98e0"):
    """Warm key high on the left, strong cool rim from behind on the right, faint bounce."""
    lamp("AREA", (-3.0, -4.4, 4.2), aim, key, 640 * k, 1.5)
    lamp("AREA", (3.4, 3.2, 3.0), aim, rim, 620 * r, 1.4)
    lamp("AREA", (-3.0, 3.6, 1.6), aim, rim, 200 * r, 1.4)
    lamp("AREA", (2.8, -4.2, 0.9), aim, fill, 90, 3.0)


CAM = {}


def camera(aim, tall, elev=16, azim=0, lens=58, stop=1.6):
    """`tall` is the height of the picture in game units at the subject."""
    dist = tall * W / H * lens / 36
    sc = bpy.context.scene
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    o = link(bpy.data.objects.new("cam", c))
    e, a = math.radians(elev), math.radians(azim)
    aim = Vector(aim)
    o.location = aim + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    o.rotation_euler = (aim - o.location).to_track_quat("-Z", "Y").to_euler()
    c.dof.use_dof = True
    c.dof.focus_distance = dist
    c.dof.aperture_fstop = stop
    sc.camera = o
    CAM.update(ob=o, lens=lens)
    return o


def backdrop(glow, mid, disc=None, centre=(0.5, 0.55), radius=0.30, edge=NAVY, seed=1, rays=0.0, dist=9.0, stars=60, bands=1.0, level=1.0):
    """A painted night: navy corners, a coloured heart, and one big soft moon behind the subject."""
    w, h = 1280, 720
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    x, y = (u - centre[0]) * 16 / 9, v - centre[1]
    p = np.stack([u.ravel() * 16 / 9, v.ravel(), np.zeros(w * h)], 1)
    # Long slanted strokes, as from a wide dry brush.
    q = p @ _rot((0, 0, 24))
    stroke = (fbm(q * np.array([1.6, 9, 1]), 2.2, seed) - 0.5).reshape(h, w)
    fine = (fbm(q * np.array([3, 26, 1]), 2.5, seed + 3) - 0.5).reshape(h, w)
    soft = (fbm(p * np.array([1, 2.6, 1]), 2.1, seed + 9) - 0.5).reshape(h, w)
    r = np.hypot(x, y) + stroke * 0.16 + soft * 0.12
    f = lambda a: a.reshape(-1)
    c = np.broadcast_to(rgb(edge), (w * h, 3))
    c = mix(c, rgb(mid), step(1.05, 0.30, f(r)) * 0.95)
    c = mix(c, rgb(glow), step(0.66, 0.10, f(r)) * 0.80)
    # Drifting bars of cloud.
    bar = step(0.06, 0.26, f(soft + stroke * 0.35)) * step(0.9, 0.2, np.abs(f(y)))
    c = mix(c, mix(np.broadcast_to(rgb(mid), c.shape), rgb(glow), 0.45 * np.ones(w * h)), bar * 0.55 * bands)
    if rays:
        a = np.arctan2(f(y), f(x))
        fan = step(0.52, 0.72, noise(np.stack([np.cos(a) * 5.5, np.sin(a) * 5.5, a * 0], 1), 1.0, seed + 21))
        c = mix(c, rgb(glow), fan * step(1.2, 0.2, f(np.hypot(x, y))) * rays)
    if disc:
        rr = f(np.hypot(x, y) + stroke * 0.018 + fine * 0.010)
        d = step(radius + 0.008, radius - 0.008, rr)
        tone = mix(np.broadcast_to(rgb(disc), c.shape), rgb(glow), np.clip(0.30 + f(soft) * 1.6 - f(y) * 0.9, 0, 0.85))
        c = mix(c, rgb(disc), step(radius + 0.16, radius, rr) * 0.28)
        c = mix(c, tone, d * 0.92)
    c = c * (1 + f(fine) * 0.20 + f(stroke) * 0.16)[:, None]
    g = np.random.default_rng(seed)
    c = np.clip(c, 0, 1).reshape(h, w, 3)
    for _ in range(stars):
        i, j, s = g.integers(8, h - 8), g.integers(8, w - 8), g.uniform(0.7, 2.4)
        if np.hypot(x[i, j], y[i, j]) < radius + 0.05:
            continue
        yy, xx = np.mgrid[-6:7, -6:7]
        k = np.exp(-(yy ** 2 + xx ** 2) / (2 * s * s)) * g.uniform(0.3, 1.0)
        c[i - 6:i + 7, j - 6:j + 7] += k[..., None] * (rgb("#ffeccb") if g.random() < 0.4 else rgb("#cfe4ff"))
    im = bpy.data.images.new("sky", w, h, float_buffer=True, is_data=True)
    buf = np.ones((h, w, 4), np.float32)
    buf[..., :3] = lin(np.clip(c, 0, 1.6)) * level
    im.pixels.foreach_set(buf.ravel())
    m, nt, out = nodes("sky")
    e, tx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeTexImage")
    tx.image = im
    nt.links.new(tx.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    cam = CAM["ob"]
    bpy.context.view_layer.update()
    hw = 18 / CAM["lens"] * dist * 1.05
    hh = hw * 9 / 16
    me = bpy.data.meshes.new("sky")
    me.from_pydata([(-hw, -hh, -dist), (hw, -hh, -dist), (hw, hh, -dist), (-hw, hh, -dist)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(m)
    o = link(bpy.data.objects.new("sky", me))
    o.matrix_world = cam.matrix_world.copy()
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    return o


def haze(z, y, color, alpha=0.5, height=0.9, width=9):
    """A bank of low fog standing across the scene."""
    xs = np.linspace(-width / 2, width / 2, 40)
    pts = [(x, y, z + 0.10 * math.sin(x * 2.1 + y)) for x in xs]
    return strip(pts, [height], (0, 0, 1), color, [alpha * 0.5, alpha, alpha * 0.7, alpha, alpha * 0.5], light_mat("#ffffff", 0.55, 1.0, True))


# ------------------------------------------------------------------ finish
def blur(a, s):
    h, w = a.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    g = np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy))
    return np.stack([np.fft.irfft2(np.fft.rfft2(a[..., k]) * g, (h, w)) for k in range(a.shape[2])], -1)


def brushed(a, r=4):
    """Kuwahara filter: flattens texture into dabs while keeping contours hard."""
    h, w = a.shape[:2]
    P = np.pad(a, ((r, r), (r, r), (0, 0)), "edge")
    L = P @ np.array([0.3, 0.55, 0.15])
    S = lambda z: np.pad(z, [(1, 0), (1, 0)] + [(0, 0)] * (z.ndim - 2)).cumsum(0).cumsum(1)
    s1, l1, l2 = S(P), S(L), S(L * L)
    n = r + 1
    box = lambda s, dy, dx: s[dy + n:dy + n + h, dx + n:dx + n + w] - s[dy:dy + h, dx + n:dx + n + w] - s[dy + n:dy + n + h, dx:dx + w] + s[dy:dy + h, dx:dx + w]
    out, tot = 0, 0
    for dy in (0, r):
        for dx in (0, r):
            m = box(l1, dy, dx) / n ** 2
            var = np.maximum(box(l2, dy, dx) / n ** 2 - m * m, 0)
            k = 1 / (1e-5 + var) ** 1.6
            out = out + (box(s1, dy, dx) / n ** 2) * k[..., None]
            tot = tot + k
    return out / tot[..., None]


def shoot(name, samples=72, exposure=1.0, bloom=0.55, folder=CARDS, engine="BLENDER_EEVEE"):
    sc = bpy.context.scene
    sc.render.engine = engine
    if engine != "CYCLES":
        sc.eevee.taa_render_samples = samples
        sc.eevee.use_raytracing = True
        for m in bpy.data.materials:
            if m.name.startswith("light"):
                m.surface_render_method = "BLENDED"
    else:
        try:
            pr = bpy.context.preferences.addons["cycles"].preferences
            pr.compute_device_type = "METAL"
            pr.get_devices()
            for d in pr.devices:
                d.use = d.type != "CPU"
            sc.cycles.device = "GPU"
        except Exception as e:
            print("no GPU:", e)
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 5, 24
    sc.render.resolution_x, sc.render.resolution_y = W * SS, H * SS
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "16"
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, name + ".tmp.exr")
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp)
    w, h = im.size
    b = np.zeros(w * h * 4, np.float32)
    im.pixels.foreach_get(b)
    os.remove(tmp)
    a = b.reshape(h, w, 4)[..., :3].astype(float) * exposure
    hot = np.clip(a - 0.85, 0, 6)
    a = a + bloom * (blur(hot, 5) * 0.55 + blur(hot, 18) * 0.40 + blur(hot, 55) * 0.35)
    # Extended Reinhard keeps the lights soft and the colour rich.
    a = np.clip(a, 0, None)
    a = a * (1 + a / 9.0) / (1 + a * 0.62)
    a = np.clip(srgb(a), 0, 1)
    a = brushed(a, 4) * 0.8 + a * 0.2
    g = a @ np.array([0.3, 0.55, 0.15])
    a = np.clip(g[..., None] + (a - g[..., None]) * 1.14, 0, 1)
    a = a + (a * a * (3 - 2 * a) - a) * 0.30  # a little more punch for the small size
    v, u = np.mgrid[0:h, 0:w]
    r = np.hypot((u / w - 0.5) * 1.15, v / h - 0.5)
    vig = step(0.40, 0.82, r)[..., None] * 0.62
    a = a * (1 - vig) + a * rgb("#2a3a70") * vig
    p = np.stack([u.ravel() / 3.0, v.ravel() / 3.0, u.ravel() * 0], 1)
    a = a * (1 + (noise(p, 1.0, 4).reshape(h, w, 1) - 0.5) * 0.045)
    a = a.reshape(H, SS, W, SS, 3).mean((1, 3))
    a = np.clip(a + (a - blur(a, 1.2)) * 0.45, 0, 1)
    out = bpy.data.images.new(name, W, H, alpha=False)
    buf = np.ones((H, W, 4), np.float32)
    buf[..., :3] = a
    out.pixels.foreach_set(buf.ravel())
    out.filepath_raw = os.path.join(folder, name + ".png")
    out.file_format = "PNG"
    out.save()
    print("card", name)
