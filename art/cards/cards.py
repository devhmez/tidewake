"""The twelve card pictures.

  Blender --background --python art/cards/cards.py                 all of them
  Blender --background --python art/cards/cards.py -- owl rain     only these
  Blender --background --python art/cards/cards.py -- draft owl    fast and noisy, into _shots/cards
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *


# ------------------------------------------------------------------ crew
def ray():
    camera((0, 0, 0.98), 2.08, 21)
    backdrop("#3f9bd8", "#1a4a86", "#a9e6f7", (0.52, 0.66), 0.31, seed=3)
    island(True, 2, 2.0, 1.3, at=(0.1, 0.25, -0.12), voxel=0.035)
    creature("ray", "look", 0.42, -28, (0.12, 0.20, 0.13), 1.50, 3.0, pitch=24, roll=-10)
    stones([(-1.25, -0.35, -0.07, 0.17), (-1.48, -0.22, -0.08, 0.11), (1.42, 0.0, -0.07, 0.15)])
    reeds([(1.25, 0.35, -0.1), (1.5, 0.5, -0.1), (-1.4, 0.4, -0.1)], 0.45)
    motes(26, (-2, -1.2, 0.2), (2, 1.2, 2.1), "#aef0ff", 7, 2)
    lights("#ffd9ac", "#6fb8ff", 0.95, 1.25, (0, 0, 1))


def ram():
    camera((0, 0, 0.74), 1.90, 14)
    backdrop("#e8873a", "#6d2f3f", "#ffc777", (0.42, 0.60), 0.28, seed=5, rays=0.12)
    island(False, 4, 2.2, 1.6, at=(0, 0.35, 0), crack=2.1, hot="#ff7a2e", voxel=0.04)
    creature("ram", "rise", 0.42, 32, (0.05, 0, 0.02), 1.12, 3.2)
    stones([(-1.45, 0.1, 0.03, 0.22), (1.5, 0.5, 0.03, 0.26), (1.25, -0.6, 0.0, 0.12)], "#7a4f45")
    motes(46, (-2, -1.4, 0.1), (2, 1.2, 2.0), "#ff9a3c", 11, 4)
    lights("#ffcf96", "#7f9cff", 1.05, 1.0)


def turtle():
    camera((-0.03, 0, 0.77), 1.96, 15)
    backdrop("#3fb8a4", "#15565f", "#b8f2d4", (0.60, 0.64), 0.29, seed=8)
    island(True, 6, 2.3, 1.7, at=(0, 0.35, 0.02), voxel=0.04)
    creature("turtle", "idle", 0.9, -44, (0.10, 0, 0.02), 1.12, 1.5)
    stones([(-1.5, 0.4, 0.05, 0.22), (1.55, -0.3, 0.04, 0.17)])
    reeds([(1.55, 0.65, 0), (-1.75, 0.0, 0), (-1.3, 0.8, 0)], 0.6)
    motes(30, (-2, -1.2, 0.2), (2, 1.2, 2.0), "#b4ffe2", 7, 5)
    lights("#ffd9a6", "#69c8ff", 1.0, 1.15)


def fox():
    camera((0, 0, 0.84), 2.04, 12)
    backdrop("#f0a94e", "#7a4350", "#ffdf9a", (0.40, 0.60), 0.28, seed=9, rays=0.08)
    island(False, 3, 2.3, 1.7, at=(0, 0.35, 0), voxel=0.04)
    creature("fox", "attack", 0.24, 36, (-0.06, 0, 0.0), 1.16, 3.0)
    stones([(-1.4, 0.4, 0.02, 0.18), (1.55, 0.25, 0.02, 0.22)], "#93674f")
    reeds([(-1.65, 0.1, 0), (1.3, 0.75, 0)], 0.42, ("#a8773a", "#f0d58c"), 5, 0.5)
    motes(34, (-2, -1.3, 0.1), (2, 1.2, 1.9), "#ffd58a", 7, 6)
    lights("#ffd49a", "#8da6ff", 1.05, 1.0)


def owl():
    camera((0, 0, 0.90), 2.10, 12)
    backdrop("#8f86e6", "#393a8a", "#dcd6ff", (0.5, 0.56), 0.31, seed=11)
    island(True, 1, 2.2, 1.6, at=(0, 0.35, 0), voxel=0.04)
    creature("owl", "attack", 0.22, -20, (-0.02, 0, 0.03), 1.14, 1.5)
    stones([(-1.35, -0.3, 0.03, 0.15), (1.5, 0.3, 0.04, 0.20)])
    reeds([(-1.65, 0.5, 0), (1.7, -0.1, 0)], 0.5, ("#3e6f8a", "#b6dfe6"), 7)
    haze(0.10, 1.35, "#c8c4ff", 0.45, 0.42)
    motes(34, (-2.2, -1.2, 0.2), (2.2, 1.2, 2.3), "#e6e0ff", 7, 7)
    lights("#ffe2c0", "#8fa2ff", 1.35, 1.25, (0, 0, 0.9), "#a69cf0")


def beetle():
    camera((0, 0, 0.78), 2.02, 14)
    backdrop("#d9553a", "#5a2238", "#ffae78", (0.57, 0.60), 0.28, seed=13, rays=0.10)
    island(False, 7, 2.2, 1.6, at=(0, 0.35, 0), crack=2.4, hot="#ff5a2a", voxel=0.04)
    creature("beetle", "attack", 0.34, -34, (0.04, 0, 0.02), 1.16, 3.0)
    stones([(-1.5, 0.35, 0.03, 0.24), (1.45, 0.3, 0.02, 0.19)], "#6e4048")
    motes(46, (-2, -1.4, 0.1), (2, 1.2, 2.0), "#ff8a4a", 11, 8)
    lights("#ffc894", "#8c9cff", 1.05, 1.05)


# ------------------------------------------------------------------ spells
def rain():
    camera((0, 0, 0.98), 2.66, 14)
    backdrop("#4a93c9", "#1b3f77", "#9fd3ea", (0.5, 0.62), 0.33, seed=15)
    island(True, 5, 1.75, 1.35, at=(0, 0, -0.12))
    # A small cloud with a very full belly.
    puffs = [((0, 0, 0), 0.50), ((-0.55, 0.02, -0.06), 0.38), ((0.56, 0, -0.04), 0.40), ((-0.24, -0.08, 0.30), 0.37), ((0.28, 0.02, 0.33), 0.41),
             ((-0.93, 0.05, -0.12), 0.24), ((0.96, 0.02, -0.12), 0.26), ((0.02, -0.18, -0.15), 0.42), ((-0.36, -0.22, -0.14), 0.30), ((0.40, -0.2, -0.14), 0.31)]
    sh = [ball(c, r, "#8fa9d8", "x", k=0.07) for c, r in puffs]

    def cloud(p, n, base):
        z = p[:, 2] + (fbm(p, 4, 3) - 0.5) * 0.25
        c = mix(np.broadcast_to(rgb("#34498c"), p.shape), rgb("#86a9de"), step(-0.42, 0.10, z))
        c = mix(c, rgb("#fbf6ec"), step(0.02, 0.45, z) * 0.95)
        return mix(c, rgb("#263569"), step(-0.30, -0.62, z) * 0.7)
    make(Prop("cloud", sh, (-1.35, -0.8, -0.75), (1.4, 0.7, 0.95), 0.026, paint=cloud, rough=0.95, ao=0.7), painted(0.1), at=(0, 0, 1.58), scale=0.92)
    r = np.random.default_rng(5)
    drop = light_mat("#d4f2ff", 2.3, 0.85, True)
    for _ in range(84):
        x, y = r.uniform(-0.82, 0.82), r.uniform(-0.45, 0.35)
        z, l = r.uniform(0.12, 1.05), r.uniform(0.16, 0.34)
        strip([(x, y, z + l), (x - 0.02, y, z + l * 0.5), (x - 0.04, y, z)], [0.004, 0.011, 0.016], (1, 0, 0), "#d9f4ff", [0.2, 0.9, 1.0], drop)
    # Splashes and rings where it lands.
    for x, y, s in ((-0.55, -0.45, 1.0), (0.12, -0.62, 1.25), (0.62, -0.25, 0.9), (-0.18, -0.12, 0.8), (0.95, -0.55, 0.7), (-0.98, -0.2, 0.7)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.17 * s, minor_radius=0.011, major_segments=48, minor_segments=8, location=(x, y, -0.115))
        bpy.context.object.data.materials.append(light_mat("#eafcff", 1.5))
        pts = [(x + math.cos(a) * 0.075 * s, y + math.sin(a) * 0.05 * s, -0.10 + 0.10 * s * h) for a, h in zip(np.linspace(0, 5.6, 7), (0.6, 1.1, 0.8, 1.3, 0.7, 1.0, 0.9))]
        beads(pts, [0.017 * s] * 7, light_mat("#ffffff", 1.7))
    stones([(-1.25, 0.3, -0.08, 0.17), (1.28, 0.25, -0.08, 0.14)])
    reeds([(1.2, 0.55, -0.1), (-1.3, 0.6, -0.1)], 0.42)
    lights("#ffdcb0", "#7cc0ff", 0.9, 1.3, (0, 0, 0.9))


def heat():
    camera((0, 0, 0.98), 2.72, 16)
    backdrop("#ffb04a", "#8a4340", None, (0.5, 0.70), 0.1, seed=17, rays=0.75, stars=24, level=1.15)
    island(False, 9, 1.9, 1.45, at=(0, -0.05, -0.12), crack=1.9)
    # The sun, with a crown of stubby painted flames.
    m = light_mat("#ffd268", 3.4)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.50, location=(0, 1.2, 1.58))
    bpy.context.object.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    for i in range(16):
        a = i * math.tau / 16 + 0.1
        d, s = np.array([math.cos(a), 0, math.sin(a)]), (1.0 if i % 2 else 0.66)
        side = np.array([-d[2], 0, d[0]])
        b = np.array([0, 1.25, 1.58]) + d * 0.57
        strip([b, b + d * 0.16 * s + side * 0.02, b + d * 0.36 * s + side * 0.07], [0.085, 0.060, 0.004], side, "#ffb63e", None, light_mat("#ffa838", 2.6))
    # Cloud banks pushed aside.
    def bank(p, n, base):
        c = mix(np.broadcast_to(rgb("#6d5090"), p.shape), rgb("#f0a888"), step(-0.32, 0.12, p[:, 2] + (fbm(p, 4, 3) - 0.5) * 0.2))
        return mix(c, rgb("#fff0cf"), step(0.06, 0.34, p[:, 2]) * 0.95)
    for s in (-1, 1):
        sh = [ball((s * x, y, z), r, "#ffffff", "x", k=0.06) for x, y, z, r in ((0, 0, 0, 0.34), (0.42, 0.05, 0.08, 0.40), (0.88, 0, 0.0, 0.36), (-0.30, 0, -0.08, 0.20), (0.45, -0.1, -0.18, 0.28), (1.25, 0.1, -0.06, 0.3))]
        make(Prop("bank", sh, (-1.7, -0.6, -0.6), (1.7, 0.6, 0.65), 0.026, paint=bank, rough=0.95, ao=0.6), painted(0.1), at=(s * 0.80, 0.62, 1.40 - 0.12 * s), scale=0.92)
    # Broad shafts of light reach the ground.
    for x0, x1, w, a in ((-0.30, -1.15, 0.26, 0.26), (-0.06, -0.30, 0.22, 0.32), (0.14, 0.42, 0.24, 0.30), (0.34, 1.20, 0.24, 0.24)):
        strip([(x0, 0.9, 1.35), ((x0 + x1) / 2, 0.45, 0.65), (x1, 0.0, -0.1)], [w * 0.35, w * 0.8, w * 1.25], (1, 0, 0), "#ffe6a4", [0.75, 0.8, 0.25], light_mat("#ffffff", 1.4, a, True))
    stones([(-1.25, 0.05, -0.10, 0.18), (1.30, 0.2, -0.10, 0.22), (0.95, -0.75, -0.12, 0.10)], "#8c5a48")
    reeds([(-1.05, 0.45, -0.1), (1.0, 0.55, -0.1)], 0.30, ("#8d5a2c", "#d9a75a"), 8, 0.9)
    motes(30, (-1.8, -1.2, 0.0), (1.8, 0.8, 1.6), "#ffe09a", 6, 9)
    lights("#ffd59a", "#ffb070", 1.0, 0.5, (0, 0, 0.3), "#d99a80")
    lamp("AREA", (0, 0.9, 1.9), (0, -0.4, 0), "#ffc15a", 95, 0.9)


def star_mesh(R=0.42, r=0.20, depth=0.17, points=5, turn=0.0):
    """A plump five-pointed star with a ridge down each arm."""
    ring = []
    for i in range(points * 2):
        a = math.pi / 2 + turn + i * math.pi / points
        k = R if i % 2 == 0 else r
        ring.append((math.cos(a) * k, 0, math.sin(a) * k))
    V = ring + [(0, -depth, 0), (0, depth, 0)]
    n = len(ring)
    F = [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)]
    me = bpy.data.meshes.new("star")
    me.from_pydata(V, [], F)
    ob = link(bpy.data.objects.new("star", me))
    b = ob.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method = 0.035, 3, "NONE"
    return ob


def bolt():
    camera((0.12, 0, 0.72), 2.25, 15)
    backdrop("#5c7fe6", "#262f7d", None, (0.40, 0.42), 0.2, seed=21, stars=150, bands=0.8)
    island(False, 8, 1.75, 1.35, at=(-0.15, 0, -0.10), crack=2.3, hot="#ffe08a")
    hit = np.array([-0.38, -0.12, 0.36])
    away = np.array([0.80, 0.20, 0.62]) / np.linalg.norm([0.80, 0.20, 0.62])
    s = star_mesh(0.50, 0.25, 0.20)
    s.location, s.rotation_euler = hit + away * 0.10, (math.radians(-8), math.radians(-24), math.radians(6))
    m, nt, out = nodes("star")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*lin(rgb("#ffd35e")), 1)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Emission Color"].default_value = (*lin(rgb("#ffc24a")), 1)
    b.inputs["Emission Strength"].default_value = 0.45
    nt.links.new(b.outputs[0], out.inputs[0])
    s.data.materials.append(m)
    # Tail: a broad pale sheet with brighter threads inside it.
    side = np.cross(away, (0, -1, 0)); side /= np.linalg.norm(side)
    T = lambda off, l, bow=0.0: [hit + away * (0.25 + l * t) + side * (off * (1 + 0.5 * t) + bow * math.sin(t * 3.1)) for t in np.linspace(0, 1, 24)]
    glow_ = lambda k, a: light_mat("#ffffff", k, a, True)
    strip(T(0, 2.7), [0.40, 0.36, 0.22, 0.06], side, ["#ffe7a6", "#9fc4ff", "#7c8cff"], [0.9, 0.6, 0.35, 0.0], glow_(1.5, 0.75))
    for o, l, w, bow in ((0.0, 2.6, 0.10, 0.0), (0.20, 1.9, 0.045, 0.03), (-0.21, 2.1, 0.045, -0.03), (0.32, 1.2, 0.028, 0.04), (-0.33, 1.3, 0.028, -0.04)):
        strip([p + np.array([0, -0.05, 0]) for p in T(o, l, bow)], [w, w * 0.8, w * 0.4, 0.003], side, ["#fff6d8", "#ffe39a", "#bcd2ff"], [1, 0.9, 0.5, 0.0], glow_(3.6, 1.0))
    # Impact: a low ring of light and flying ground.
    for R, w, k in ((0.62, 0.030, 3.2), (0.95, 0.016, 1.8)):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=w, major_segments=80, minor_segments=8, location=(-0.38, -0.12, -0.05 + w))
        bpy.context.object.scale.z = 0.5
        bpy.context.object.data.materials.append(light_mat("#ffe6a0", k))
    r = np.random.default_rng(3)
    for i in range(20):
        a = math.pi + (i / 19 - 0.5) * 4.6
        d = np.array([math.cos(a), math.sin(a) * 0.7, 0])
        l = r.uniform(0.55, 1.15)
        z = r.uniform(0.10, 0.75)
        if d[1] < 0 and abs(d[0]) < 0.75:
            continue
        k = r.uniform(0.045, 0.115)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=k, location=(-0.38 + d[0] * l, -0.12 + d[1] * l, z))
        o = bpy.context.object
        o.scale, o.rotation_euler = (1, r.uniform(0.6, 1), r.uniform(0.5, 0.9)), r.uniform(0, 6, 3)
        mm, nt, out = nodes("shard")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (*lin(rgb(("#c9803a", "#8c5a48", "#5b5a86")[i % 3])), 1)
        b.inputs["Roughness"].default_value = 0.8
        nt.links.new(b.outputs[0], out.inputs[0])
        o.data.materials.append(mm)
    beads(np.stack([-0.38 + r.normal(0, 0.6, 46), 0.25 + np.abs(r.normal(0, 0.3, 46)), np.abs(r.normal(0.1, 0.42, 46))], 1), r.uniform(0.010, 0.026, 46), light_mat("#fff0b8", 7))
    lights("#ffd9a6", "#7f9cff", 0.45, 1.1, (0, 0, 0.4))
    lamp("POINT", tuple(hit + (0.0, -0.55, 0.15)), (0, 0, 0), "#ffcf6a", 70, 0.25)


def _heart(p):
    """Rounded heart, point down, facing the camera (-Y)."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = np.stack([x, y, z], 1)
    a = ellipsoid((0.275, 0, 0.20), (0.315, 0.27, 0.35), "#ffffff", "x", rot=(0, 22, 0)).d(q)
    b = cone((0.20, 0, 0.08), (0.0, 0, -0.46), 0.27, 0.06, "#ffffff", "x").d(q)
    k = 0.10
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return a * (1 - h) + b * h - k * h * (1 - h)


def mend():
    camera((0, 0, 0.92), 2.25, 11)
    backdrop("#4fbf96", "#17505a", "#c9f5c9", (0.5, 0.56), 0.31, seed=23)
    island(True, 3, 1.9, 1.45, at=(0, 0.25, -0.10), voxel=0.03)

    def stone(p, n, base):
        c = mix(np.broadcast_to(rgb("#c9485e"), p.shape), rgb("#ff9f90"), step(-0.35, 0.45, p[:, 2] + (fbm(p, 4, 3) - 0.5) * 0.5))
        c = mix(c, rgb("#8f3350"), step(0.62, 0.78, fbm(p, 7, 9)) * 0.45)
        return c

    def seam(p):
        line = 0.09 * np.sin(p[:, 2] * 11) + 0.05 * np.sin(p[:, 2] * 27 + 1)
        return step(0.022, 0.006, np.abs(p[:, 0] + 0.05 - line)) * step(-0.30, -0.18, p[:, 2]) * step(0.0, -0.1, p[:, 1])
    at, sc = np.array([0, 0, 0.94]), 1.30
    make(Prop("heart", [Shape(_heart, rgb("#ffffff"), "x")], (-0.75, -0.45, -0.65), (0.75, 0.45, 0.65), 0.016, paint=stone, rough=0.55, glow=seam),
         painted(0.4, "#ffe6a0", 7.0, 0.15), at=at, scale=sc)
    # Kelp climbs round the stone, resting on its surface.
    e = np.eye(3) * 0.004
    grad = lambda q: np.array([(_heart(q[None] + e[k]) - _heart(q[None] - e[k]))[0] for k in range(3)])
    pts, sides = [], []
    turns = 1.42
    for t in np.linspace(0, 1, 260):
        a = -2.7 + t * turns * math.tau
        q = np.array([math.cos(a) * 0.9, math.sin(a) * 0.7, -0.36 + 0.40 * t + 0.03 * math.sin(a * 2)])
        for _ in range(60):  # walk inward to just above the surface, keeping the height
            d = _heart(q[None])[0] - 0.045
            q = q - np.array([math.cos(a) * 0.9, math.sin(a) * 0.7, 0]) / 1.1 * d * 0.6
        pts.append(at + q * sc)
    pts = np.array(pts)
    for i in range(len(pts)):
        tan = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        nrm = grad((pts[i] - at) / sc)
        sides.append(np.cross(tan, nrm) + 0.10 * nrm * math.sin(i * 0.55) * np.linalg.norm(tan))
    # Loose ends drift off the bottom and top.
    head = [pts[-1] + np.array([0.026 * k, -0.012 * k, 0.012 * k + 0.09 * math.sin(k * 0.2)]) for k in range(1, 26)]
    foot = [pts[0] + np.array([-0.028 * k, -0.012 * k, -0.010 * k + 0.05 * math.sin(k * 0.3)]) for k in range(26, 0, -1)]
    P = np.array(foot + list(pts) + head)
    S = np.array([sides[0]] * 26 + sides + [sides[-1]] * 25)
    S = S / np.linalg.norm(S, axis=1)[:, None]
    wide = [0.01, 0.09] + [0.105 + 0.022 * math.sin(k * 1.9) for k in range(30)] + [0.09, 0.01]
    strip(P, wide, S, ["#1f7a55", "#2f9c66", "#5fc47c", "#3aa86a", "#8fe08e"], None, painted(0.6), 0.022)
    F = P + S * 0.0 + np.array([(P[i] - at) / max(np.linalg.norm(P[i] - at), 1e-6) for i in range(len(P))]) * 0.022
    strip(F, [0.004, 0.020] + [0.024] * 10 + [0.020, 0.004], S, "#d6ffc4", None, light_mat("#c8ffb4", 3.4))
    r = np.random.default_rng(4)
    pick = r.choice(np.arange(20, len(P) - 20), 9, replace=False)
    beads([F[i] + S[i] * wide[min(int(i / len(P) * len(wide)), len(wide) - 1)] * 0.62 * r.choice([-1, 1]) for i in pick], r.uniform(0.024, 0.040, 9), light_mat("#d8ffb8", 2.0))
    stones([(-0.35, -0.05, -0.02, 0.24), (0.32, 0.0, -0.02, 0.26), (0.0, -0.22, -0.05, 0.17), (1.5, 0.3, -0.08, 0.18), (-1.45, 0.2, -0.08, 0.15)])
    reeds([(1.45, 0.65, -0.1), (-1.5, 0.6, -0.1)], 0.6)
    motes(40, (-1.6, -1.0, 0.1), (1.6, 0.9, 2.0), "#d2ffc0", 7, 12)
    lights("#ffdcb2", "#6fd0ff", 0.95, 1.15, (0, 0, 0.95))


def spire():
    camera((0, 0, 0.80), 2.02, 11)
    backdrop("#4fb7ac", "#1a4c66", None, (0.5, 0.76), 0.2, seed=25, rays=0.30, stars=110)
    island(True, 4, 1.8, 1.4, at=(0, 0, -0.10))
    s, z0 = 1.24, -0.06
    got = piece("spire_0", (0, 0, z0), 20, s, "#8ff0d6", 0.0)
    lampz = 1.05 * s + z0
    if "crystal" in got:
        got["crystal"].data.materials.clear()
        got["crystal"].data.materials.append(light_mat("#b4ffe8", 6.5))
    for sx in (-1, 1):  # the beam sweeps both ways, slightly tilted
        far = np.array([sx * 3.4, -0.2, 0.34 * sx])
        P = [np.array([0, 0.02, lampz]) + far * t for t in np.linspace(0.03, 1, 30)]
        strip(P, [0.07, 0.30, 0.58], (0, 0, 1), ["#e4fff6", "#9ff0dc"], [0.95, 0.60, 0.36, 0.12], light_mat("#ffffff", 1.5, 0.85, True))
        strip([q + np.array([0, -0.03, 0]) for q in P], [0.03, 0.11, 0.20], (0, 0, 1), "#f4fffa", [1.0, 0.6, 0.3, 0.0], light_mat("#ffffff", 1.9, 0.7, True))
    stones([(-0.52, 0.05, -0.08, 0.19), (0.50, 0.12, -0.08, 0.22), (0.42, -0.30, -0.10, 0.11), (-1.35, 0.3, -0.10, 0.15)])
    reeds([(1.25, 0.35, -0.1), (-1.15, 0.6, -0.1)], 0.42)
    motes(34, (-2, -0.8, 0.2), (2, 0.8, 2.1), "#c8fff0", 7, 14)
    lights("#ffd9a8", "#6fc4ff", 0.95, 1.2, (0, 0, 0.8))
    lamp("POINT", (0, -0.55, lampz + 0.1), (0, 0, 0), "#a8ffe6", 26, 0.2)


def swap():
    mid = 0.70
    camera((0, 0, mid - 0.04), 2.46, 14)
    backdrop("#6fb0c8", "#2a4a80", None, (0.5, 0.52), 0.2, seed=27, bands=1.3)
    for wet, seed, x in ((True, 2, -1.02), (False, 5, 1.02)):
        island(wet, seed, 1.5, 1.2, at=(x, 0.0, mid - 0.10), scale=0.54, crack=0 if wet else 2.0)
    z = mid - 0.12
    reeds([(-1.42, 0.15, z), (-1.28, 0.32, z)], 0.36)
    stones([(-0.72, 0.12, z + 0.03, 0.10), (1.40, 0.15, z + 0.03, 0.13), (0.74, 0.18, z + 0.03, 0.08)], "#8a7a86")

    def gust(sign, color, y=0.0):
        """One arm of the wind: leaves an island, arcs across and rolls into a curl at the other."""
        P = []
        for t in np.linspace(0, 1, 70):
            x = -1.45 + 2.35 * t
            P.append((x, 0.20 + 0.66 * math.sin(t * math.pi * 0.66)))
        cx, cz = P[-1][0], P[-1][1] - 0.27
        for t in np.linspace(0, 1, 90)[1:]:
            a = math.pi / 2 - t * 1.62 * math.tau
            R = 0.27 * (1 - 0.72 * t)
            P.append((cx + math.cos(a) * R, cz + math.sin(a) * R))
        P = [np.array([sign * x, y - 0.0015 * i, mid + sign * z]) for i, (x, z) in enumerate(P)]
        T = np.gradient(np.array(P), axis=0)
        S = np.cross(T, (0, 1, 0))
        body = light_mat("#ffffff", 1.25, 0.92, True)
        strip(P, [0.02, 0.10, 0.155, 0.15, 0.11, 0.075, 0.02], S, color, [0.0, 0.75, 1, 1, 1, 1, 0.9], body)
        hi = [p + np.array([0, -0.02, 0]) + s / max(np.linalg.norm(s), 1e-9) * 0.055 for p, s in zip(P, S)]
        strip(hi, [0.004, 0.018, 0.026, 0.024, 0.016, 0.004], S, "#ffffff", [0, 0.9, 1, 1, 1, 0.8], light_mat("#ffffff", 2.2, 1.0, True))
        return P
    A = gust(1, ["#4fc9c0", "#a5efe0", "#eafff8"], -0.15)
    B = gust(-1, ["#e09a4c", "#ffd792", "#fff3d2"], -0.75)
    # Leaves ride both arms.
    r = np.random.default_rng(6)
    for path, cols in ((A, ("#6fc46e", "#b6e07a")), (B, ("#f0a03c", "#ffd36a"))):
        for i in np.linspace(14, len(path) - 40, 8).astype(int):
            c = np.array(path[i]) + r.normal(0, 0.10, 3) * (1, 0.6, 1.3) + np.array([0, -0.10, 0])
            d = r.normal(0, 1, 3) * (1, 0.4, 1); d /= np.linalg.norm(d)
            l = r.uniform(0.09, 0.15)
            up = np.cross(d, (0, 1, 0.2)); up /= np.linalg.norm(up)
            q = [c + d * l * (t - 0.5) * 2 + np.array([0, -1, 0]) * 0.03 * math.sin(t * 3.1) for t in np.linspace(0, 1, 12)]
            strip(q, [0.002, l * 0.36, l * 0.46, l * 0.30, 0.002], up, cols[int(r.integers(2))], None, painted(0.3))
    motes(30, (-2, -0.8, 0.0), (2, 0.8, 1.9), "#e8fff8", 6, 15)
    lights("#ffdcb0", "#7cc0ff", 0.95, 1.1, (0, 0, 0.5))


SCENES = {f.__name__: f for f in (ray, ram, turtle, fox, owl, beetle, rain, heat, bolt, mend, spire, swap)}

if __name__ == "__main__":
    words = args()
    draft = "draft" in words
    todo = [w for w in words if w in SCENES] or list(SCENES)
    for name in todo:
        if not os.path.exists(os.path.join(SOURCE, name + ".blend")) and name in GLOW:
            print("skipped, no source model yet:", name)
            continue
        reset()
        SCENES[name]()
        if draft:
            shoot(name, 24, folder=os.path.join(ROOT, "_shots", "cards"))
        else:
            shoot(name, 96)
