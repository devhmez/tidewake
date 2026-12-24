"""Small modelling and paint kit for the table props, the beacon and the spires.

Shapes are plain meshes built from turned profiles, tubes and cut plates. Paint is
baked with Cycles into two textures shared by everything in a file:
  <name>_albedo.png  painted colour: base, brush variation, dark recesses, worn edges
  <name>_mask.png    R occlusion, G roughness, B under 0.5 metal amount / over 0.5 glow
Space: Blender Z up, the player is toward -Y. One unit is one game unit.
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models")
SOURCE = os.path.join(ROOT, "art", "source")


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    if s.world is None:
        s.world = bpy.data.worlds.new("w")


def lin(h):
    h = h.lstrip("#")
    c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


# ------------------------------------------------------------------ shapes
def _link(me, mat, smooth):
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    return ob


def raw(verts, faces, mat, smooth=38, weld=1e-5):
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return _link(me, mat, smooth)


def lathe(profile, mat, seg=32, smooth=38, squash=None, wobble=None, caps=True):
    """Turned shape from [(radius, z)]. `wobble(angle, z)` scales the radius.
    Pass caps=False when the ends are buried, so they waste no paint."""
    V, F = [], []
    n = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in profile:
            k = wobble(a, z) if wobble else 1
            V.append((math.cos(a) * r * k, math.sin(a) * r * k * (squash or 1), z))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    if caps and profile[0][0] > 1e-6:
        F.append(tuple(i * n for i in reversed(range(seg))))
    if caps and profile[-1][0] > 1e-6:
        F.append(tuple(i * n + n - 1 for i in range(seg)))
    return raw(V, F, mat, smooth)


def tube(points, radii, mat, seg=10, smooth=50, flat=1.0, caps=True):
    P = [Vector(p) for p in points]
    n = len(P)
    if isinstance(radii, (int, float)):
        radii = [radii] * n
    V, F = [], []
    up = Vector((0, 0, 1))
    side = None
    for i, p in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        if side is None:
            side = t.cross(up if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized()
        side = (side - t * side.dot(t)).normalized()
        nor = side.cross(t).normalized()
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append(p + side * math.cos(a) * radii[i] + nor * math.sin(a) * radii[i] * flat)
    for i in range(n - 1):
        for k in range(seg):
            l = (k + 1) % seg
            F.append((i * seg + k, i * seg + l, (i + 1) * seg + l, (i + 1) * seg + k))
    if caps:
        F.append(tuple(reversed(range(seg))))
        F.append(tuple((n - 1) * seg + k for k in range(seg)))
    return raw(V, F, mat, smooth)


def loop(center, R, r, mat, axis="Z", seg=24, sides=8, arc=360, start=0, flat=1.0):
    pts = []
    n = seg if arc >= 360 else seg + 1
    for i in range(n):
        a = math.radians(start + arc * i / seg)
        c, s = math.cos(a) * R, math.sin(a) * R
        pts.append({"Z": (c, s, 0), "Y": (c, 0, s), "X": (0, c, s)}[axis])
    if arc < 360:
        ob = tube(pts, r, mat, sides, flat=flat)
    else:
        V, F = [], []
        ax = {"Z": Vector((0, 0, 1)), "Y": Vector((0, 1, 0)), "X": Vector((1, 0, 0))}[axis]
        for p in pts:
            o = Vector(p).normalized()
            for k in range(sides):
                b = 2 * math.pi * k / sides
                V.append(Vector(p) + o * math.cos(b) * r + ax * math.sin(b) * r * flat)
        for i in range(n):
            j = (i + 1) % n
            for k in range(sides):
                l = (k + 1) % sides
                F.append((i * sides + k, j * sides + k, j * sides + l, i * sides + l))
        ob = raw(V, F, mat, 60)
    return put(ob, center)


def plate(outline, height, mat, bevel=0.0, smooth=30, z=0.0):
    """Flat cut plate from a 2D outline, extruded upward and optionally bevelled."""
    n = len(outline)
    V = [(x, y, z) for x, y in outline] + [(x, y, z + height) for x, y in outline]
    F = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    F += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    ob = raw(V, F, mat, smooth)
    return chamfer(ob, bevel, smooth) if bevel else ob


def block(size, mat, bevel=0.0, smooth=30, segs=2):
    x, y, z = (s / 2 for s in size)
    V = [(sx * x, sy * y, sz * z) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = raw(V, F, mat, smooth)
    return chamfer(ob, bevel, smooth, segs) if bevel else ob


def orb(r, mat, seg=16, rings=10, scale=(1, 1, 1)):
    prof = [(math.sin(math.pi * i / rings) * r, -math.cos(math.pi * i / rings) * r) for i in range(rings + 1)]
    prof[0], prof[-1] = (0, -r), (0, r)
    ob = lathe(prof, mat, seg, 60)
    return put(ob, scale=scale)


def chamfer(ob, width, smooth=30, segs=2):
    m = ob.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = width, segs, "ANGLE", math.radians(28)
    return bake_mods(ob, smooth)


def bake_mods(ob, smooth=38):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    return ob


def put(ob, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Bake a transform into the mesh: scale, then rotate (degrees, XYZ), then move."""
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    m = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    ob.data.transform(m)
    if scale[0] * scale[1] * scale[2] < 0:
        ob.data.flip_normals()
    ob.data.update()
    return ob


def group(obs, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
    for o in obs:
        put(o, at, rot, scale)
    return obs


def edit(ob, fn):
    """Move every vertex through fn(x, y, z) -> (x, y, z)."""
    for v in ob.data.vertices:
        v.co = fn(*v.co)
    ob.data.update()
    return ob


def join(obs, name):
    obs = [o for o in obs if o]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


# ------------------------------------------------------------------ paint
def paint(name, base, dark, light, rough=0.55, metal=0.0, glow=0.0, kind="plain", scale=1.0,
          ao=0.22, edge=0.016, wear=0.7, vary=0.28, grad=0.25):
    """A painted finish. Colours are sRGB hex. `kind` adds a surface: plain, metal, wood, stone, paper."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_(op, a, b=0.0, c=0.0, clamp=False):
        n = N("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if hasattr(v, "is_output"):
                L(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def ramp(v, a, b):
        n = N("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        L(v, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        return n.outputs["Result"]

    def mix(f, a, b, blend="MIX"):
        n = N("ShaderNodeMix")
        n.data_type, n.blend_type, n.clamp_factor = "RGBA", blend, True
        for sock, v in ((n.inputs["Factor"], f), (n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(v, "is_output"):
                L(v, sock)
            else:
                sock.default_value = v
        return n.outputs[2]

    co = N("ShaderNodeTexCoord").outputs["Object"]

    def noise(freq, stretch=(1, 1, 1), detail=4.0):
        mp = N("ShaderNodeMapping")
        L(co, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = stretch
        n = N("ShaderNodeTexNoise")
        L(mp.outputs[0], n.inputs["Vector"])
        n.inputs["Scale"].default_value = freq * scale
        n.inputs["Detail"].default_value = detail
        return n.outputs[0]

    geo = N("ShaderNodeNewGeometry")
    occ = N("ShaderNodeAmbientOcclusion")
    occ.samples = 6
    occ.inputs["Distance"].default_value = ao
    a = occ.outputs["AO"]
    bev = N("ShaderNodeBevel")
    bev.samples = 6
    bev.inputs["Radius"].default_value = edge
    dot = N("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L(bev.outputs[0], dot.inputs[0])
    L(geo.outputs["Normal"], dot.inputs[1])
    big, mid, fine = noise(1.7), noise(7), noise(34, detail=3)
    worn = math_("MULTIPLY", ramp(math_("SUBTRACT", 1.0, dot.outputs["Value"]), 0.015, 0.16),
                 math_("MULTIPLY", ramp(a, 0.30, 0.75), math_("ADD", 0.45, ramp(mid, 0.35, 0.65)), clamp=True), clamp=True)
    up = N("ShaderNodeSeparateXYZ")
    L(geo.outputs["Normal"], up.inputs[0])

    B, D, H = lin(base), lin(dark), lin(light)
    c = mix(math_("MULTIPLY", ramp(big, 0.35, 0.75), vary), B, D)
    c = mix(math_("MULTIPLY", ramp(mid, 0.45, 0.8), vary * 0.8), c, H)
    r = math_("ADD", rough, math_("MULTIPLY", math_("SUBTRACT", mid, 0.5), 0.35))
    if kind == "wood":
        g = noise(9, (0.35, 5, 5), 6)
        c = mix(ramp(g, 0.42, 0.62), c, D)
        c = mix(math_("MULTIPLY", ramp(noise(30, (0.2, 6, 6), 2), 0.55, 0.7), 0.5), c, H)
    elif kind == "stone":
        v = N("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        L(co, v.inputs["Vector"])
        v.inputs["Scale"].default_value = 4.2 * scale
        c = mix(math_("MULTIPLY", ramp(fine, 0.52, 0.72), 0.35), c, H)
        c = mix(math_("SUBTRACT", 0.55, ramp(v.outputs["Distance"], 0.0, 0.035), clamp=True), c, D)
    elif kind == "metal":
        # Old brass: brown bloom in patches, a faint verdigris in the deepest recesses.
        c = mix(math_("MULTIPLY", ramp(noise(4.5, detail=6), 0.52, 0.72), 0.55), c, D)
        c = mix(math_("MULTIPLY", math_("SUBTRACT", 1.0, ramp(a, 0.10, 0.55)), 0.35), c, lin("#3f6a5e"))
        r = math_("ADD", r, math_("MULTIPLY", ramp(noise(4.5, detail=6), 0.5, 0.75), 0.18))
    elif kind == "paper":
        c = mix(math_("MULTIPLY", ramp(noise(26, (1, 6, 1), 3), 0.5, 0.75), 0.3), c, D)
    c = mix(math_("MULTIPLY", math_("SUBTRACT", fine, 0.5), 0.35, clamp=True), c, H)
    # Painted light: a little paler on top, cooler and darker underneath.
    c = mix(math_("MULTIPLY", ramp(up.outputs["Z"], 0.2, 1.0), grad * 0.5), c, H)
    c = mix(math_("MULTIPLY", math_("SUBTRACT", 1.0, ramp(up.outputs["Z"], -0.9, 0.1)), grad), c, D)
    c = mix(math_("MULTIPLY", math_("SUBTRACT", 1.0, a), 0.85, clamp=True), c, D)
    c = mix(math_("MULTIPLY", worn, wear), c, H)
    r = math_("SUBTRACT", r, math_("MULTIPLY", worn, 0.15), clamp=True)
    comb = N("ShaderNodeCombineColor")
    L(a, comb.inputs[0])
    L(r, comb.inputs[1])
    comb.inputs[2].default_value = 0.6 + 0.4 * glow if glow else metal * 0.45
    e1, e2 = N("ShaderNodeEmission"), N("ShaderNodeEmission")
    L(c, e1.inputs[0])
    L(comb.outputs[0], e2.inputs[0])
    out = N("ShaderNodeOutputMaterial")
    L(e1.outputs[0], out.inputs[0])
    m["albedo"], m["mask"] = e1.name, e2.name
    m.diffuse_color = B
    return m


BRASS = dict(base="#b3803a", dark="#3b2414", light="#f6d58c", rough=0.34, metal=1.0, kind="metal", vary=0.35)


def unwrap(ob, angle=60, margin=0.003):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(ob, name, size=1024, samples=10):
    """Bake the painted materials of one joined object to its two textures."""
    s = bpy.context.scene
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    s.render.bake.margin = 10
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mats = [m for m in ob.data.materials if m]
    images = {}
    for which in ("albedo", "mask"):
        im = bpy.data.images.new(name + "_" + which, size, size, alpha=False, is_data=(which == "mask"))
        images[which] = im
        for m in set(mats):
            nt = m.node_tree
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = im
            nt.nodes.active = t
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            nt.links.new(nt.nodes[m[which]].outputs[0], out.inputs[0])
        bpy.ops.object.bake(type="EMIT")
        im.filepath_raw = os.path.join(MODELS, name + "_" + which + ".png")
        im.file_format = "PNG"
        os.makedirs(MODELS, exist_ok=True)
        im.save()
    flat = bpy.data.materials.new(name + "_paint")
    flat.use_nodes = True
    nt = flat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = images["albedo"]
    images["albedo"].pack()
    images["mask"].pack()
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    ob.data.materials.clear()
    ob.data.materials.append(flat)
    for p in ob.data.polygons:
        p.material_index = 0
    return images


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_animations=False,
                              export_materials="PLACEHOLDER")
    os.makedirs(SOURCE, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SOURCE, name + ".blend"), compress=True)
    print(name, {o.name: tris(o) for o in obs})


def rock(r, mat, seed, scale=(1, 1, .8), cuts=9):
    """A chipped boulder: a sphere trimmed by random planes."""
    rnd = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    P = np.array([v.co[:] for v in bm.verts])
    for _ in range(cuts):
        n = rnd.normal(size=3)
        n /= np.linalg.norm(n)
        d = r * rnd.uniform(.66, .86)
        over = np.maximum(P @ n - d, 0)
        P -= over[:, None] * n * .94
    P *= np.array(scale)
    P += rnd.normal(size=P.shape) * r * .008
    for v, p in zip(bm.verts, P):
        v.co = p
    bm.normal_update()
    me = bpy.data.meshes.new("rock")
    bm.to_mesh(me)
    bm.free()
    ob = _link(me, mat, 24)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = .45
    return bake_mods(ob, 24)
