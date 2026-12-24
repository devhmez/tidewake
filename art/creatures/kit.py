"""Tidewake creature kit.

Sculpts a creature from smooth signed-distance shapes, paints it, rigs it and
exports one GLB plus two textures. Everything is original and generated here.

Run one creature:
  Blender --background --python art/creatures/ray.py

Space: Blender Z up, the creature FACES -Y, its left is +X, feet at Z = 0.
Units are game units. A crew is about 1.3 tall and must stay inside a circle
of radius 0.95 around the origin in its idle pose.
"""
import bpy, math, os, sys
import numpy as np
import openvdb as vdb
from mathutils import Matrix, Euler, Vector, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models")
SOURCE = os.path.join(ROOT, "art", "source")
FPS = 30


# ------------------------------------------------------------------ colour
def rgb(h):
    """'#rrggbb' to an sRGB float array. All painting happens in sRGB."""
    h = h.lstrip("#")
    return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)])


def mix(a, b, t):
    t = np.asarray(t, float)
    if t.ndim == 1:
        t = t[:, None]
    return a * (1 - t) + b * t


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(p, freq=1.0, seed=0):
    """Smooth 3D value noise in 0..1 for an (n,3) array."""
    p = np.asarray(p) * freq + seed * 17.31
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)

    def h(dx, dy, dz):
        n = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 1274126177 + seed * 9176
        n = (n ^ (n >> 13)) * 1274126177
        n = n ^ (n >> 16)
        return (n & 0xFFFFFF) / 0xFFFFFF

    x, y, z = f.T
    a = h(0, 0, 0) * (1 - x) + h(1, 0, 0) * x
    b = h(0, 1, 0) * (1 - x) + h(1, 1, 0) * x
    c = h(0, 0, 1) * (1 - x) + h(1, 0, 1) * x
    d = h(0, 1, 1) * (1 - x) + h(1, 1, 1) * x
    return (a * (1 - y) + b * y) * (1 - z) + (c * (1 - y) + d * y) * z


def fbm(p, freq=1.0, seed=0, octaves=3):
    v, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        v = v + noise(p, freq * 2 ** o, seed + o) * amp
        tot += amp
        amp *= 0.5
    return v / tot


# ------------------------------------------------------------------ shapes
class Shape:
    """One primitive. `d(p)` is its signed distance for an (n,3) array."""

    def __init__(self, fn, color, bone, k=0.06, cut=False):
        self.d = fn
        self.color = rgb(color) if isinstance(color, str) else color
        self.bone = bone
        self.k = k          # smooth-blend radius with what came before
        self.cut = cut      # subtract instead of add


def _rot(r):
    return np.array(Euler([math.radians(a) for a in r]).to_matrix()) if r else np.eye(3)


def ellipsoid(c, r, color, bone, rot=None, k=0.06, cut=False):
    c, r, m = np.array(c, float), np.array(r, float), _rot(rot)

    def fn(p):
        q = (p - c) @ m
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min())
    return Shape(fn, color, bone, k, cut)


def ball(c, r, color, bone, k=0.06, cut=False):
    c = np.array(c, float)
    return Shape(lambda p: np.linalg.norm(p - c, axis=1) - r, color, bone, k, cut)


def cone(a, b, ra, rb, color, bone, k=0.06, flat=None, cut=False):
    """Capsule from a to b with end radii ra and rb. `flat=(axis, s)` squashes
    the cross-section along a world axis vector by the factor s (0..1)."""
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    L2 = max(ab @ ab, 1e-9)
    if flat:
        ax = np.array(flat[0], float)
        ax /= np.linalg.norm(ax)
        s = flat[1]

    def fn(p):
        q = p - a
        t = np.clip(q @ ab / L2, 0, 1)
        v = q - t[:, None] * ab
        if flat:
            w = v + ((v @ ax) * (1 / s - 1))[:, None] * ax
            L = np.maximum(np.linalg.norm(w, axis=1), 1e-6)
            g = w + ((w @ ax) * (1 / s - 1))[:, None] * ax
            g = np.maximum(np.linalg.norm(g, axis=1) / L, 1e-6)
            return (L - (ra + (rb - ra) * t)) / g
        return np.linalg.norm(v, axis=1) - (ra + (rb - ra) * t)
    return Shape(fn, color, bone, k, cut)


def box(c, half, color, bone, rot=None, r=0.03, k=0.03, cut=False):
    c, half, m = np.array(c, float), np.array(half, float) - r, _rot(rot)

    def fn(p):
        q = np.abs((p - c) @ m) - half
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
    return Shape(fn, color, bone, k, cut)


def torus(c, R, r, color, bone, rot=None, k=0.03, cut=False):
    c, m = np.array(c, float), _rot(rot)

    def fn(p):
        q = (p - c) @ m
        a = np.hypot(q[:, 0], q[:, 1]) - R
        return np.hypot(a, q[:, 2]) - r
    return Shape(fn, color, bone, k, cut)


def bezier(pts, n):
    """n+1 points along a Bezier curve through control points `pts`."""
    out = []
    for i in range(n + 1):
        q = [np.array(p, float) for p in pts]
        t = i / n
        while len(q) > 1:
            q = [q[j] * (1 - t) + q[j + 1] * t for j in range(len(q) - 1)]
        out.append(q[0])
    return out


def tube(pts, radii, color, bones, n=10, k=0.04, flat=None):
    """Tapered curve made of cones. `bones` is one name or a list spread along it.
    `radii` is a list interpolated along the length."""
    P = bezier(pts, n)
    R = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(radii)), radii)
    bones = [bones] if isinstance(bones, str) else bones
    return [cone(P[i], P[i + 1], R[i], R[i + 1], color,
                 bones[min(int(i / n * len(bones)), len(bones) - 1)], k if i == 0 else 0.02, flat)
            for i in range(n)]


def mirror(shapes, swap=("_l", "_r")):
    """Return the shapes plus their mirror image across X, renaming _l bones to _r."""
    out = list(shapes)
    for s in shapes:
        def fn(p, d=s.d):
            return d(p * np.array([-1, 1, 1]))
        b = s.bone[:-2] + swap[1] if s.bone.endswith(swap[0]) else s.bone
        out.append(Shape(fn, s.color, b, s.k, s.cut))
    return out


# ------------------------------------------------------------------ part
class Part:
    """A separately meshed piece. Keep hard features (horn, eye, hoof) in their
    own part so their edges stay crisp.

    paint(p, n, base) -> (m,3) sRGB     optional, receives position, normal, base colour
    glow(p) -> (m,) in 0..1             optional, emissive tier mask (see README)
    rough: 0..1 painted roughness
    """

    def __init__(self, name, shapes, voxel=0.02, tris=1500, paint=None, glow=None, rough=0.6, soft=0.05, ao=1.0):
        self.name, self.shapes, self.voxel, self.tris = name, shapes, voxel, tris
        self.paint, self.glow, self.rough, self.soft, self.ao = paint, glow, rough, soft, ao

    def field(self, p):
        d = None
        for s in self.shapes:
            e = s.d(p)
            if d is None:
                d = e
            elif s.cut:
                h = np.clip(0.5 - 0.5 * (d + e) / s.k, 0, 1)
                d = d * (1 - h) + (-e) * h + s.k * h * (1 - h)
            else:
                h = np.clip(0.5 + 0.5 * (d - e) / s.k, 0, 1)
                d = d * (1 - h) + e * h - s.k * h * (1 - h)
        return d

    def grad(self, p, e=0.004):
        g = np.stack([self.field(p + np.eye(3)[a] * e) - self.field(p - np.eye(3)[a] * e) for a in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]

    def affinity(self, p, soft):
        """Soft ownership of each point by each additive shape."""
        ds = np.stack([s.d(p) for s in self.shapes if not s.cut], 1)
        w = np.exp(-(ds - ds.min(1, keepdims=True)) / soft)
        return w / w.sum(1, keepdims=True)

    def base(self, p):
        cols = np.stack([s.color for s in self.shapes if not s.cut])
        return self.affinity(p, 0.018) @ cols

    def bounds(self):
        # Probe a coarse lattice for the inside region.
        g = np.stack(np.meshgrid(*[np.arange(-1.7, 1.7, 0.05)] * 2, np.arange(-0.4, 2.6, 0.05), indexing="ij"), -1)
        q = g.reshape(-1, 3)
        m = self.field(q) < 0.06
        if not m.any():
            raise RuntimeError("part %s is empty" % self.name)
        return q[m].min(0) - 0.1, q[m].max(0) + 0.1

    def mesh(self):
        lo, hi = self.bounds()
        v = self.voxel
        axes = [np.arange(lo[a], hi[a] + v, v) for a in range(3)]
        shape = tuple(len(a) for a in axes)
        q = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
        f = np.concatenate([self.field(c) for c in np.array_split(q, max(1, len(q) // 200000))])
        grid = vdb.FloatGrid(background=float(v * 4))
        grid.copyFromArray(np.clip(f, -v * 4, v * 4).reshape(shape).astype(np.float32))
        pts, tris, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        P = pts * v + lo
        faces = [tuple(int(i) for i in reversed(t)) for t in tris] + [tuple(int(i) for i in reversed(t)) for t in quads]
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(x) for x in P], [], faces)
        me.validate()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        self._snap(me, 2)
        n_tris = sum(len(p.vertices) - 2 for p in me.polygons)
        if n_tris > self.tris:
            bpy.context.view_layer.objects.active = ob
            m = ob.modifiers.new("dec", "DECIMATE")
            m.ratio = self.tris / n_tris
            m.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier="dec")
            self._snap(ob.data, 1)
        # Make sure faces point outward.
        me = ob.data
        c = np.array([p.center[:] for p in me.polygons])
        nn = np.array([p.normal[:] for p in me.polygons])
        if (np.einsum("ij,ij->i", self.grad(c), nn)).mean() < 0:
            me.flip_normals()
        return ob

    def _snap(self, me, times):
        P = np.array([x.co[:] for x in me.vertices])
        for _ in range(times):
            e = 0.004
            g = np.stack([self.field(P + np.eye(3)[a] * e) - self.field(P - np.eye(3)[a] * e) for a in range(3)], 1) / (2 * e)
            s = self.field(P) / np.maximum((g * g).sum(1), 0.2)
            P = P - g * np.clip(s, -self.voxel, self.voxel)[:, None]
        me.vertices.foreach_set("co", P.ravel())
        me.update()


# ------------------------------------------------------------------ creature
class Creature:
    def __init__(self, name, parts, bones, size=1024, chunks=26, seed=3):
        """bones: {name: (head, tail, parent or None)}; the first must be 'root'."""
        self.name, self.parts, self.bones, self.size = name, parts, bones, size
        self.chunks, self.seed = chunks, seed
        self.clips = {}
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    # -- geometry, weights, chunks
    def build(self):
        obs = []
        for pi, part in enumerate(self.parts):
            ob = part.mesh()
            me = ob.data
            P = np.array([v.co[:] for v in me.vertices])
            adds = [s for s in part.shapes if not s.cut]
            W = part.affinity(P, part.soft)
            names = sorted(set(s.bone for s in adds))
            for b in names:
                if b not in self.bones:
                    raise RuntimeError("part %s uses unknown bone %s" % (part.name, b))
            M = np.stack([W[:, [i for i, s in enumerate(adds) if s.bone == b]].sum(1) for b in names], 1)
            if M.shape[1] > 4:
                kth = np.sort(M, 1)[:, -4][:, None]
                M = np.where(M >= kth, M, 0)
            M[M < 0.02] = 0
            M /= M.sum(1, keepdims=True)
            for j, b in enumerate(names):
                g = ob.vertex_groups.new(name=b)
                for i in np.nonzero(M[:, j])[0]:
                    g.add([int(i)], float(M[i, j]), "REPLACE")
            a = me.attributes.new("part", "INT", "FACE")
            a.data.foreach_set("value", np.full(len(me.polygons), pi, np.int32))
            for p in me.polygons:
                p.use_smooth = True
            obs.append(ob)
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = "body"
        self.ob = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.006, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        self._chunk()
        self._bake()
        self._rig()
        print("%s: %d verts, %d tris" % (self.name, len(ob.data.vertices), len(ob.data.polygons)))

    def _chunk(self):
        """COLOR_0 holds the centre of the ceramic shard each face belongs to
        (xyz over a 4-unit box centred at the origin, z offset 1) and a random value."""
        me = self.ob.data
        C = np.array([p.center[:] for p in me.polygons])
        rng = np.random.default_rng(self.seed)
        S = C[rng.choice(len(C), min(self.chunks, len(C)), replace=False)]
        own = np.argmin(((C[:, None] - S[None]) ** 2).sum(-1), 1)
        cen = np.stack([C[own == j].mean(0) if (own == j).any() else S[j] for j in range(len(S))])
        rnd = rng.random(len(S))
        att = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        buf = np.zeros((len(me.loops), 4))
        for p in me.polygons:
            j = own[p.index]
            for li in p.loop_indices:
                buf[li, :3] = (cen[j] + np.array([2, 2, 1])) / 4
                buf[li, 3] = rnd[j]
        att.data.foreach_set("color", buf.ravel())
        me.color_attributes.active_color = att
        me.color_attributes.render_color_index = 0

    # -- painted textures
    def _bake(self):
        me = self.ob.data
        N = self.size
        uv = np.zeros(len(me.loops) * 2)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2) * N
        V = np.array([v.co[:] for v in me.vertices])
        part_of = np.zeros(len(me.polygons), np.int32)
        me.attributes["part"].data.foreach_get("value", part_of)
        pos = np.zeros((N, N, 3))
        own = np.full((N, N), -1, np.int32)
        for p in me.polygons:
            l = p.loop_indices
            a, b, c = uv[l[0]], uv[l[1]], uv[l[2]]
            A, B, C = V[p.vertices[0]], V[p.vertices[1]], V[p.vertices[2]]
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1.5).astype(int).clip(0, N - 1)
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1.5).astype(int).clip(0, N - 1)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9:
                continue
            u = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
            v = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
            w = 1 - u - v
            tol = 1.4 / max(math.sqrt(abs(den)), 1.0)
            m = (u >= -tol) & (v >= -tol) & (w >= -tol)
            inside = (u >= 0) & (v >= 0) & (w >= 0)
            iy, ix = np.nonzero(m)
            if len(iy) == 0:
                continue
            q = u[iy, ix, None] * A + v[iy, ix, None] * B + w[iy, ix, None] * C
            keep = inside[iy, ix] | (own[iy + y0, ix + x0] < 0)
            iy, ix, q = iy[keep], ix[keep], q[keep]
            pos[iy + y0, ix + x0] = q
            own[iy + y0, ix + x0] = part_of[p.index]
        alb = np.zeros((N, N, 3)) + 0.5
        msk = np.zeros((N, N, 3))
        msk[..., 0] = 1
        for pi, part in enumerate(self.parts):
            sel = own == pi
            if not sel.any():
                continue
            P = pos[sel]
            col, m3 = [], []
            for chunk in np.array_split(P, max(1, len(P) // 60000)):
                n = part.grad(chunk)
                chunk = chunk - n * np.clip(part.field(chunk), -0.02, 0.02)[:, None]
                col_c, m_c = self._shade(part, chunk, n)
                col.append(col_c)
                m3.append(m_c)
            alb[sel] = np.concatenate(col)
            msk[sel] = np.concatenate(m3)
        self._save(self.name + "_albedo", alb)
        self._save(self.name + "_mask", msk, raw=True)

    def _shade(self, part, p, n):
        base = part.base(p)
        if part.paint:
            base = part.paint(p, n, base)
        # Ambient occlusion from the whole creature's distance field.
        occ = np.zeros(len(p))
        for h, w in ((0.03, 0.9), (0.07, 0.7), (0.14, 0.45), (0.26, 0.25)):
            q = p + n * h
            d = np.min(np.stack([x.field(q) for x in self.parts]), 0)
            occ += w * np.clip((h - d) / h, 0, 1.4)
        ao = np.clip(1 - occ * 0.5 * part.ao, 0.18, 1)
        # Curvature: worn light edges, dark creases, like dry-brushed resin.
        e = 0.022
        lap = sum(part.field(p + np.eye(3)[a] * e) + part.field(p - np.eye(3)[a] * e) for a in range(3)) / (6 * e)
        edge = np.clip((lap - 0.10) * 2.2, 0, 1)
        crease = np.clip(-lap * 3.0, 0, 1)
        # Brush strokes: stretched noise plus a sky-to-ground value gradient.
        stroke = fbm(p * np.array([1, 1, 0.45]), 11, 5) - 0.5
        fine = noise(p * np.array([1, 0.4, 1]), 46, 9) - 0.5
        up = n[:, 2] * 0.5 + 0.5
        value = 1 + stroke * 0.20 + fine * 0.07 + (up - 0.5) * 0.18
        c = base * value[:, None]
        c = mix(c, np.minimum(base * 1.32 + 0.10, 1), edge * 0.55)
        c = mix(c, base * np.array([0.52, 0.46, 0.60]), crease * 0.6)
        c = mix(c, c * np.array([0.60, 0.56, 0.74]), (1 - ao) * 0.55)
        g = part.glow(p) if part.glow else np.zeros(len(p))
        m = np.stack([ao, np.clip(part.rough + fine * 0.10 - edge * 0.08, 0.05, 1), g], 1)
        return np.clip(c, 0, 1), m

    def _save(self, name, a, raw=False):
        N = a.shape[0]
        im = bpy.data.images.new(name, N, N, alpha=False, is_data=raw)
        buf = np.ones((N, N, 4), np.float32)
        buf[..., :3] = a
        im.pixels.foreach_set(buf.ravel())
        os.makedirs(MODELS, exist_ok=True)
        im.filepath_raw = os.path.join(MODELS, name + ".png")
        im.file_format = "PNG"
        im.save()
        setattr(self, "img_mask" if raw else "img_albedo", im)

    # -- rig
    def _rig(self):
        arm = bpy.data.armatures.new("rig")
        rig = bpy.data.objects.new("rig", arm)
        bpy.context.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for name, (h, t, parent) in self.bones.items():
            b = arm.edit_bones.new(name)
            b.head, b.tail = Vector(h), Vector(t)
            b.roll = 0
            if parent:
                b.parent = arm.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rig = rig
        self.ob.parent = rig
        m = self.ob.modifiers.new("rig", "ARMATURE")
        m.object = rig
        mat = bpy.data.materials.new("paint")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = self.img_albedo
        nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.55
        self.ob.data.materials.clear()
        self.ob.data.materials.append(mat)
        self.mat = mat
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
        self.rest = {b.name: b.matrix_local.to_3x3() for b in arm.bones}

    # -- animation
    def clip(self, name, length, keys, loop=False, base=None):
        """keys: [(time, {bone: pose})]. A pose is (rx, ry, rz) in degrees or a dict
        with r=(rx,ry,rz), l=(x,y,z) offset, s=scale or (sx,sy,sz).

        Rotations are about the creature's own axes, not bone-local ones:
          +rx nose down, +ry roll to its left side down... (right-hand rule, X right-hand axis)
          +rz turn toward its own left.
        Bones left out of a key are not keyed there. Every clip starts from `base`
        (a pose dict, default rest) at time 0 for bones that appear later.
        A looping clip gets its first key copied to the end."""
        act = bpy.data.actions.new(name)
        if self.rig.animation_data is None:
            self.rig.animation_data_create()
        self.rig.animation_data.action = act
        base = base or {}
        used = set(base)
        for _, k in keys:
            used |= set(k)
        keys = [(t, dict(k)) for t, k in keys]
        if keys[0][0] > 0:
            keys.insert(0, (0.0, {}))
        for b in used:
            keys[0][1].setdefault(b, base.get(b, (0, 0, 0)))
        if loop:
            keys.append((length, dict(keys[0][1])))
        for pb in self.rig.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        for t, k in keys:
            for b, pose in k.items():
                if b not in self.rig.pose.bones:
                    raise RuntimeError("clip %s: unknown bone %s" % (name, b))
                pose = pose if isinstance(pose, dict) else {"r": pose}
                pb = self.rig.pose.bones[b]
                R = self.rest[b]
                rot = Euler([math.radians(a) for a in pose.get("r", (0, 0, 0))], "XYZ").to_matrix()
                pb.rotation_quaternion = (R.inverted() @ rot @ R).to_quaternion()
                pb.location = R.inverted() @ Vector(pose.get("l", (0, 0, 0)))
                s = pose.get("s", 1)
                if isinstance(s, (int, float)):
                    pb.scale = (s, s, s)
                else:
                    # World-axis scale mapped to the nearest bone axes.
                    out = [1, 1, 1]
                    for wa in range(3):
                        col = [abs(R[wa][la]) for la in range(3)]
                        out[col.index(max(col))] = s[wa]
                    pb.scale = out
                fr = t * FPS
                pb.keyframe_insert("rotation_quaternion", frame=fr)
                pb.keyframe_insert("location", frame=fr)
                pb.keyframe_insert("scale", frame=fr)
        act.frame_range  # evaluate
        act.use_frame_range = True
        act.frame_start, act.frame_end = 0, length * FPS
        act.use_fake_user = True
        self.clips[name] = (act, length, loop)
        self.rig.animation_data.action = None

    def export(self):
        for pb in self.rig.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.scene.render.fps = FPS
        os.makedirs(SOURCE, exist_ok=True)
        # The game assigns its own material, so ship the mesh without embedded images.
        bpy.ops.object.select_all(action="DESELECT")
        self.ob.select_set(True)
        self.rig.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(MODELS, self.name + ".glb"), export_format="GLB", use_selection=True,
            export_yup=True, export_apply=False, export_animations=True, export_animation_mode="ACTIONS",
            export_force_sampling=True, export_optimize_animation_size=True, export_skins=True,
            export_materials="PLACEHOLDER", export_vertex_color="ACTIVE", export_all_influences=False,
            export_def_bones=False, export_rest_position_armature=True)
        self.img_albedo.pack()
        self.img_mask.pack()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SOURCE, self.name + ".blend"), compress=True)
        print("exported", self.name, sorted(self.clips))


# ------------------------------------------------------------------ preview
def preview(cr, path, clip=None, times=(0,), yaws=(-25, 150), px=360):
    """Contact sheet of one clip: a row per yaw, a column per time. EEVEE, no window."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.view_settings.view_transform = "Standard"
    for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o, do_unlink=True)
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.10, 0.14, 0.24, 1)
    bg.inputs[1].default_value = 1.6

    def light(rot, e, col):
        l = bpy.data.lights.new("l", "SUN")
        l.energy, l.color, l.angle = e, col, 0.1
        o = bpy.data.objects.new("l", l)
        o.rotation_euler = [math.radians(a) for a in rot]
        bpy.context.collection.objects.link(o)
    light((42, 0, -38), 3.6, (1, 0.86, 0.68))
    light((60, 0, 150), 1.4, (0.55, 0.75, 1))
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = 2.5
    co = bpy.data.objects.new("c", cam)
    bpy.context.collection.objects.link(co)
    sc.camera = co
    a = math.radians(39)
    co.location = (0, -10 * math.cos(a), 0.62 + 10 * math.sin(a))
    co.rotation_euler = (math.radians(90 - 39), 0, 0)
    if clip:
        cr.rig.animation_data.action = cr.clips[clip][0]
    sheet = np.zeros((px * len(yaws), px * len(times), 4), np.float32)
    for r, yaw in enumerate(yaws):
        cr.rig.rotation_euler = (0, 0, math.radians(yaw))
        for c, t in enumerate(times):
            sc.frame_set(int(t * FPS), subframe=(t * FPS) % 1)
            tmp = path + ".tmp.png"
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(tmp)
            b = np.zeros(px * px * 4, np.float32)
            im.pixels.foreach_get(b)
            bpy.data.images.remove(im)
            y = (len(yaws) - 1 - r) * px
            sheet[y:y + px, c * px:(c + 1) * px] = b.reshape(px, px, 4)
    os.remove(path + ".tmp.png")
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    cr.rig.rotation_euler = (0, 0, 0)
    cr.rig.animation_data.action = None


def args():
    """Words after `--` on the command line, e.g. `-- preview`."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
