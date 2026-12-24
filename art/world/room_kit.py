"""Modelling, paint and light-baking helpers for the lamp room.

The room is never lit in the engine. Instead each part carries
  room_<set>_albedo   painted colour
  room_<set>_light0   how much of each lamp reaches a spot: R table lamp, G stove, B storm lantern
  room_<set>_light1   the same for the three windows: R left, G middle, B right
  room_<set>_light2   R great lens, G low sun through the glass, B soft fill from the player's side
Light is stored as its square root. The shader turns each lamp up or down.
Space: Blender Z up, the player is toward -Y, positions are game positions (x, z, -y).
"""
from props_kit import *
from mathutils import noise as mnoise
from mathutils.geometry import delaunay_2d_cdt

R = 26.0
MID = (0.0, 4.0)          # room axis in Blender x, y (game z = -4)


def at(deg, r, y):
    a = math.radians(deg)
    return Vector((MID[0] + r * math.sin(a), MID[1] + r * math.cos(a), y))


# ------------------------------------------------------------------ meshes
def mesh(V, F, mat, smooth=38, pc=None, toward=None):
    """Mesh with paint coordinates `pc` (x runs along the grain). `toward` orients open sheets."""
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    me.validate()
    if toward is None:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    else:
        s = sum((Vector(toward) - p.center).normalized().dot(p.normal) * p.area for p in me.polygons)
        if s < 0:
            me.flip_normals()
    ob = bpy.data.objects.new("part", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    a = me.attributes.new("pc", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.array([tuple(p) for p in (pc if pc is not None else V)], np.float32).ravel())
    return ob


def grain(ob, axis="Z", seed=0.0):
    """Give a kit part paint coordinates from its present shape, grain along `axis`."""
    me = ob.data
    n = len(me.vertices)
    P = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    order = {"X": (0, 1, 2), "Y": (1, 0, 2), "Z": (2, 0, 1)}[axis]
    P = P[:, order] + np.array([seed * 3.7, seed * 1.3, seed * 2.1], np.float32)
    if "pc" in me.attributes:
        me.attributes.remove(me.attributes["pc"])
    a = me.attributes.new("pc", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", P.astype(np.float32).ravel())
    return ob


def sweep(points, section, mat, up=(0, 0, 1), closed=True, scale=None, caps=True, smooth=40, toward=None, loop_path=False, seed=0.0):
    """Drag a 2D section [(side, up)] along a path. Seams are split so paint can run around."""
    P = [Vector(p) for p in points]
    n = len(P)
    S = list(section) + ([section[0]] if closed else [])
    m = len(S)
    per = [0.0]
    for i in range(1, m):
        per.append(per[-1] + math.dist(S[i], S[i - 1]))
    V, F, PC = [], [], []
    run = 0.0
    side = None
    for i, p in enumerate(P):
        if loop_path:
            t = (P[(i + 1) % (n - 1)] - P[(i - 1) % (n - 1)]).normalized()
        else:
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        if up is None:                      # carried frame for free curves
            if side is None:
                side = t.cross(Vector((0.3, 0.2, 1))).normalized()
            side = (side - t * side.dot(t)).normalized()
            nor = side.cross(t).normalized()
        else:
            side = t.cross(Vector(up)).normalized()
            nor = side.cross(t).normalized()
        if i:
            run += (p - P[i - 1]).length
        k = scale[i] if scale else 1.0
        for j, (a, b) in enumerate(S):
            V.append(p + side * a * k + nor * b * k)
            PC.append((run + seed * 3.7, per[j] + seed * 1.3, seed))
    for i in range(n - 1):
        for j in range(m - 1):
            F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
    if caps and closed and not loop_path:
        F.append(tuple(range(m - 1)))
        F.append(tuple((n - 1) * m + j for j in reversed(range(m - 1))))
    return mesh(V, F, mat, smooth, PC, toward)


def rope(points, r, mat, sides=7, closed=False, seed=0.0):
    sec = [(math.cos(2 * math.pi * k / sides) * r, math.sin(2 * math.pi * k / sides) * r) for k in range(sides)]
    if closed:
        points = list(points) + [points[0]]
    ob = sweep(points, sec, mat, up=None, smooth=80, loop_path=closed, seed=0)
    a = ob.data.attributes["pc"]
    n = len(a.data)
    P = np.empty(n * 3, np.float32)
    a.data.foreach_get("vector", P)
    P = P.reshape(-1, 3)
    P[:, 0] /= r                            # strands scale with thickness
    P[:, 1] /= (2 * r * math.sin(math.pi / sides) * sides)
    P[:, 2] = seed
    a.data.foreach_set("vector", P.ravel())
    return ob


def curved_box(deg0, deg1, y0, y1, r0, r1, mat, n=8, bevel=0.08, seed=0.0, smooth=35):
    """A slab that follows the round wall. r0 is the room side."""
    V, PC = [], []
    for i in range(n + 1):
        d = deg0 + (deg1 - deg0) * i / n
        for r, y in ((r0, y0), (r0, y1), (r1, y1), (r1, y0)):
            V.append(at(d, r, y))
            PC.append((math.radians(d) * R + seed * 5.1, y + seed, r))
    F = [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)]
    for i in range(n):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            F.append((a, a + 4, b + 4, b))
    ob = mesh(V, F, mat, smooth, PC)
    return bevel_(ob, bevel, smooth) if bevel else ob


def bevel_(ob, width, smooth=35, segs=1):
    m = ob.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = width, segs, "ANGLE", math.radians(30)
    return bake_mods(ob, smooth)


# ------------------------------------------------------------------ paint
class Graph:
    """Terse shader-node building."""
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.N, self.L = self.nt.nodes.new, self.nt.links.new

    def put(self, sock, v):
        if hasattr(v, "is_output"):
            self.L(v, sock)
        else:
            sock.default_value = v

    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.N("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mul(self, *v):
        o = v[0]
        for w in v[1:]:
            o = self.m("MULTIPLY", o, w)
        return o

    def add(self, a, b):
        return self.m("ADD", a, b)

    def inv(self, a):
        return self.m("SUBTRACT", 1.0, a)

    def ramp(self, v, a, b, lo=0.0, hi=1.0):
        n = self.N("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.put(n.inputs["Value"], v)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = lo, hi
        return n.outputs["Result"]

    def mix(self, f, a, b, blend="MIX"):
        n = self.N("ShaderNodeMix")
        n.data_type, n.blend_type, n.clamp_factor = "RGBA", blend, True
        self.put(n.inputs["Factor"], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def warp(self, co, stretch):
        mp = self.N("ShaderNodeMapping")
        self.L(co, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = stretch
        return mp.outputs[0]

    def noise(self, co, freq, stretch=(1, 1, 1), detail=4.0, distort=0.0):
        n = self.N("ShaderNodeTexNoise")
        self.L(self.warp(co, stretch), n.inputs["Vector"])
        n.inputs["Scale"].default_value = freq
        n.inputs["Detail"].default_value = detail
        n.inputs["Distortion"].default_value = distort
        return n.outputs[0]


def finish(name, base, dark, light, kind="plain", scale=1.0, ao=1.3, edge=0.07, wear=0.7, vary=0.35, grad=0.25,
           relief=1.0, metal=0.0, gloss=0.0, glow=0.0, other=None):
    """A painted finish. Colours are sRGB hex. metal, gloss and glow become vertex colour."""
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    N, L = g.N, g.L
    attr = N("ShaderNodeAttribute")
    attr.attribute_name = "pc"
    pc = attr.outputs["Vector"]
    co = N("ShaderNodeTexCoord").outputs["Object"]
    sep = N("ShaderNodeSeparateXYZ")
    L(pc, sep.inputs[0])
    x, y = sep.outputs[0], sep.outputs[1]
    geo = N("ShaderNodeNewGeometry")
    occ = N("ShaderNodeAmbientOcclusion")
    occ.samples = 8
    occ.inputs["Distance"].default_value = ao
    a = occ.outputs["AO"]
    bev = N("ShaderNodeBevel")
    bev.samples = 6
    bev.inputs["Radius"].default_value = edge
    dot = N("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L(bev.outputs[0], dot.inputs[0])
    L(geo.outputs["Normal"], dot.inputs[1])
    big, mid, fine = g.noise(co, .33 * scale), g.noise(co, 1.5 * scale, distort=.6), g.noise(co, 6.5 * scale, detail=3)
    B, D, H = lin(base), lin(dark), lin(light)
    worn = g.m("MULTIPLY", g.ramp(g.inv(dot.outputs["Value"]), .015, .16),
               g.m("MULTIPLY", g.ramp(a, .30, .75), g.add(.45, g.ramp(mid, .35, .65)), clamp=True), clamp=True)
    c = g.mix(g.mul(g.ramp(big, .35, .72), vary), B, D)
    c = g.mix(g.mul(g.ramp(mid, .45, .75), vary * .8), c, H)
    h = g.add(g.mul(mid, .5), g.mul(fine, .12))          # relief height, about one unit
    if kind == "wood":
        # Long brushed grain with knots, dark in the furrows.
        f = g.noise(pc, 1.1 * scale, (.10, 1.6, 1.6), 5, 1.2)
        thin = g.noise(pc, 5.0 * scale, (.05, 1.8, 1.8), 3)
        c = g.mix(g.mul(g.ramp(f, .42, .64), .85), c, D)
        c = g.mix(g.mul(g.ramp(thin, .50, .68), .45), c, H)
        c = g.mix(g.mul(g.ramp(thin, .46, .30), .55), c, D)
        h = g.add(g.mul(f, -.5), g.mul(thin, .55))
    elif kind == "boards":
        # Upright planks: x runs up the board, y across.
        w = 1.35 / scale
        cell = g.m("FRACT", g.m("DIVIDE", y, w))
        idn = g.m("FLOOR", g.m("DIVIDE", y, w))
        wn = N("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "1D"
        L(idn, wn.inputs["W"])
        gap = g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", cell, .5)), .455, .495)
        f = g.noise(pc, 1.3, (.10, 1.8, 1.8), 5, 1.0)
        c = g.mix(g.mul(wn.outputs["Value"], .55), c, D)
        c = g.mix(g.mul(g.ramp(f, .42, .64), .6), c, D)
        c = g.mix(g.mul(g.ramp(g.m("ABSOLUTE", g.m("SUBTRACT", cell, .5)), .40, .455), .35), c, H)
        c = g.mix(gap, c, tuple(v * .25 for v in D[:3]) + (1,))
        h = g.add(g.mul(f, -.25), g.mul(gap, -.9))
    elif kind == "lime":
        # Limewash over masonry: worn patches let the blocks show through.
        br = N("ShaderNodeTexBrick")
        L(g.warp(pc, (1, 1, 1)), br.inputs["Vector"])
        jit = N("ShaderNodeVectorMath")
        jit.operation = "ADD"
        L(pc, jit.inputs[0])
        nz = N("ShaderNodeTexNoise")
        L(pc, nz.inputs["Vector"])
        nz.inputs["Scale"].default_value = .7
        off = N("ShaderNodeVectorMath")
        off.operation = "MULTIPLY_ADD"
        L(nz.outputs["Color"], off.inputs[0])
        off.inputs[1].default_value = (.55, .55, 0)
        off.inputs[2].default_value = (-.27, -.27, 0)
        L(off.outputs[0], jit.inputs[1])
        L(jit.outputs[0], br.inputs["Vector"])
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = 2.5
        br.inputs["Row Height"].default_value = 1.25
        br.inputs["Mortar Size"].default_value = .10
        br.inputs["Mortar Smooth"].default_value = .8
        br.inputs["Color1"].default_value = lin((other or ("#6d6a72", "#4c4a58", "#8d8578"))[0])
        br.inputs["Color2"].default_value = lin((other or ("#6d6a72", "#4c4a58", "#8d8578"))[1])
        br.inputs["Mortar"].default_value = lin("#3a3540")
        br.inputs["Bias"].default_value = 0.0
        joint = br.outputs["Fac"]
        gone = g.ramp(g.add(g.noise(co, .20, detail=5, distort=.8), g.mul(g.inv(joint), .05)), .53, .60)
        rim = g.mul(gone, g.inv(gone), 4.0)
        bare = g.mix(g.mul(g.ramp(mid, .4, .7), .45), br.outputs["Color"], lin((other or (0, 0, "#8d8578"))[2]))
        c = g.mix(g.mul(joint, .22), c, D)              # blocks ghost through the wash
        c = g.mix(gone, c, bare)
        c = g.mix(g.mul(rim, .55), c, H)
        h = g.add(g.mul(mid, .30), g.add(g.mul(fine, .10), g.add(g.mul(gone, -.30), g.mul(joint, g.add(-.10, g.mul(gone, -.45))))))
    elif kind == "stone":
        v = N("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        L(co, v.inputs["Vector"])
        v.inputs["Scale"].default_value = .55 * scale
        crack = g.m("SUBTRACT", .5, g.ramp(v.outputs["Distance"], 0.0, .03), clamp=True)
        wn = N("ShaderNodeTexWhiteNoise")               # each block its own tone
        wn.noise_dimensions = "1D"
        L(sep.outputs[2], wn.inputs["W"])
        c = g.mix(g.mul(wn.outputs["Value"], .5), c, D)
        c = g.mix(g.mul(g.ramp(fine, .52, .72), .35), c, H)
        c = g.mix(g.mul(crack, .6), c, D)
        h = g.add(g.mul(mid, .55), g.add(g.mul(fine, .22), g.mul(crack, -.12)))
    elif kind == "metal":
        # Old brass: brown bloom in patches, faint verdigris in the deepest recesses.
        tar = g.noise(co, 1.1 * scale, detail=6)
        c = g.mix(g.mul(g.ramp(tar, .50, .70), .6), c, D)
        c = g.mix(g.mul(g.inv(g.ramp(a, .10, .55)), .30), c, lin("#3f6a5e"))
        h = g.mul(mid, .15)
    elif kind == "iron":
        c = g.mix(g.mul(g.ramp(g.noise(co, 1.4 * scale, detail=6), .55, .72), .6), c, lin("#6a3a22"))
        h = g.add(g.mul(mid, .15), g.mul(fine, .14))
    elif kind == "rope":
        s = g.m("SINE", g.mul(g.add(g.mul(x, .32), g.mul(y, 3.0)), 2 * math.pi))
        lay = g.ramp(s, -.9, .4)
        c = g.mix(g.mul(g.inv(lay), .8), c, D)
        c = g.mix(g.mul(g.ramp(s, .5, 1.0), .4), c, H)
        h = g.mul(lay, .22)
    elif kind == "cloth":
        weave = g.noise(pc, 9 * scale, (1, .2, .2), 2)
        c = g.mix(g.mul(g.ramp(weave, .45, .7), .3), c, D)
        h = g.add(g.mul(big, .8), g.mul(mid, .3))
        if other:                                       # woven stripes across y
            st = g.m("FRACT", g.mul(y, other[1]))
            band = g.mul(g.ramp(st, .0, .06), g.ramp(st, other[2] + .06, other[2]))
            c = g.mix(g.mul(band, .9), c, lin(other[0]))
    elif kind == "band":                                # lifebuoy: painted quarters
        st = g.m("FRACT", x)
        band = g.mul(g.ramp(st, .30, .315), g.ramp(st, .70, .685))
        c = g.mix(band, c, lin(other[0]))
        chip = g.ramp(g.add(fine, g.mul(mid, .4)), .82, .90)
        c = g.mix(g.mul(chip, .7), c, lin(other[1]))
        h = g.add(g.mul(mid, .25), g.mul(chip, -.05))
    c = g.mix(g.m("MULTIPLY", g.m("SUBTRACT", fine, .5), .35, clamp=True), c, H)
    up = N("ShaderNodeSeparateXYZ")
    L(geo.outputs["Normal"], up.inputs[0])
    c = g.mix(g.mul(g.ramp(up.outputs["Z"], .2, 1.0), grad * .5), c, H)
    c = g.mix(g.mul(g.inv(g.ramp(up.outputs["Z"], -.9, .1)), grad), c, D)
    c = g.mix(g.m("MULTIPLY", g.inv(a), .80, clamp=True), c, D)
    c = g.mix(g.mul(worn, wear), c, H)
    e = N("ShaderNodeEmission")
    L(c, e.inputs[0])
    bump = N("ShaderNodeBump")
    bump.inputs["Strength"].default_value = min(1.0, .85 * relief)
    bump.inputs["Distance"].default_value = .30 / scale
    L(h, bump.inputs["Height"])
    d = N("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value = (.62, .62, .62, 1)
    L(bump.outputs[0], d.inputs["Normal"])
    out = N("ShaderNodeOutputMaterial")
    L(e.outputs[0], out.inputs[0])
    mat["paint"], mat["lit"] = e.name, d.name
    mat["rgb"] = (metal, glow, gloss)
    mat.diffuse_color = B
    return mat


# ------------------------------------------------------------------ atlas
def density(ob, k):
    """Texture density of a part against the back wall (1). Read back when packing."""
    ob["dens"] = k
    return ob


def assemble(parts, name):
    """Join the parts, unwrap, and give each its own texture density."""
    for ob in parts:
        if "pc" not in ob.data.attributes:
            grain(ob)
        a = ob.data.attributes.new("dens", "FLOAT", "FACE")
        a.data.foreach_set("value", np.full(len(ob.data.polygons), ob.get("dens", 1.0), np.float32))
    ob = join(parts, name)
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(74), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    n = len(me.loops)
    uv = np.empty(n * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    k = np.empty(len(me.polygons), np.float32)
    me.attributes["dens"].data.foreach_get("value", k)
    count = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", count)
    k = np.repeat(k, count)
    q = uv
    # One texel size for every object that shares the sheet.
    start = np.concatenate(([0], np.cumsum(count)[:-1]))
    idx = np.arange(n)
    nxt = idx + 1
    last = start + count - 1
    nxt[last] = start
    area_uv = abs(np.add.reduceat(q[:, 0] * q[nxt, 1] - q[nxt, 0] * q[:, 1], start)).sum() * .5
    area = np.empty(len(me.polygons), np.float32)
    me.polygons.foreach_get("area", area)
    uv = uv * (k * math.sqrt(area.sum() / max(area_uv, 1e-9)) * .01)[:, None]
    me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    return ob


def pack(obs, margin=0.002):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True, margin_method="FRACTION", shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    used = 0.0
    for o in obs:
        for p in o.data.polygons:
            q = [o.data.uv_layers[0].data[i].uv for i in p.loop_indices]
            used += abs(sum(q[i][0] * q[i - 1][1] - q[i][1] * q[i - 1][0] for i in range(len(q)))) * .5
    print("atlas used %.0f%%" % (used * 100))


def colours(ob):
    """Metal, glow and gloss of each material as vertex colour."""
    me = ob.data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    v = np.ones((len(me.loops), 4), np.float32)
    for p in me.polygons:
        rgb = me.materials[p.material_index].get("rgb", (0, 0, 0))
        v[p.loop_start:p.loop_start + p.loop_total, :3] = tuple(rgb)
    ca.data.foreach_set("color", v.ravel())
    me.color_attributes.active_color = ca


# ------------------------------------------------------------------ baking
def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "METAL"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "METAL"
        bpy.context.scene.cycles.device = "GPU"
    except TypeError:
        pass


def _target(obs, node, image):
    for m in {m for o in obs for m in o.data.materials if m}:
        nt = m.node_tree
        t = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeTexImage")
        t.name = "bake"
        t.image = image
        for n in nt.nodes:
            n.select = False
        t.select = True
        nt.nodes.active = t
    for m in bpy.data.materials:
        if m.get(node):
            nt = m.node_tree
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            nt.links.new(nt.nodes[m[node]].outputs[0], out.inputs[0])


def _select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def bake_paint(obs, name, size, samples):
    s = bpy.context.scene
    s.cycles.samples = samples
    s.render.bake.margin = 8
    im = bpy.data.images.new(name + "_albedo", size, size, alpha=False)
    _target(obs, "paint", im)
    _select(obs)
    bpy.ops.object.bake(type="EMIT")
    save(im, name + "_albedo.png")


def save(im, file):
    im.filepath_raw = os.path.join(MODELS, file)
    im.file_format = "PNG"
    im.save()


def bake_light(obs, name, size, samples, soften=1):
    """Bake whatever lamps are on. Red, green and blue lamps land in separate channels."""
    s = bpy.context.scene
    s.cycles.samples = samples
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 5
    s.cycles.sample_clamp_indirect = 6
    s.render.bake.margin = 8
    im = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True, is_data=True)
    im.generated_color = (0, 0, 0, 0)
    _target(obs, "lit", im)
    _select(obs)
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)
    bpy.data.images.remove(im)
    return a[..., :3]


def smooth_light(L, steps=2, k=.35):
    """Edge-aware blur: removes path noise and leaves painted shadow edges alone."""
    L = np.sqrt(np.maximum(L, 0))
    for i in range(steps):
        d = 2 ** i
        acc, wsum = L.copy(), np.ones(L.shape, np.float32)
        for dy, dx in ((0, d), (0, -d), (d, 0), (-d, 0), (d, d), (d, -d), (-d, d), (-d, -d)):
            q = np.roll(L, (dy, dx), (0, 1))
            w = np.exp(-((q - L) / (k * (L + .02) + 1e-4)) ** 2) * (q > 0) * (L > 0)
            acc += q * w
            wsum += w
        L = acc / wsum
    return L * L


def save_light(L, name, scale):
    """Square-root encoded, scaled so that 1.0 is the bright end of each lamp."""
    v = np.sqrt(np.clip(L / np.array(scale, np.float32), 0, 1))
    size = v.shape[0]
    im = bpy.data.images.new(name, size, size, alpha=False, is_data=True)
    im.colorspace_settings.name = "Non-Color"
    buf = np.ones((size, size, 4), np.float32)
    buf[..., :3] = v
    im.pixels.foreach_set(buf.ravel())
    save(im, name + ".png")
