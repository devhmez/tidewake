"""The keeper's lamp room: a round stone room at night, wrapped around the far side of the table.

  Blender --background --python art/world/room.py -- [draft] [geo] [paint] [light] [set=shell|props]

With no step named it does everything. `geo` exports the mesh, `paint` and `light` bake.
Writes assets/models/room.glb and room_{shell,props}_{albedo,light0,light1,light2}.png, art/source/room.blend.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_parts import *

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "draft" in args
STEPS = [a for a in args if a in ("geo", "paint", "light")] or ["geo", "paint", "light"]
ONLY = [a[4:] for a in args if a.startswith("set=")]
T0 = time.time()


def note(*a):
    print("[%4.0fs]" % (time.time() - T0), *a, flush=True)


def lamp(kind, name, colour, power, loc, size=.4, look=None, **k):
    d = bpy.data.lights.new(name, kind)
    d.color, d.energy = colour, power
    if kind == "POINT":
        d.shadow_soft_size = size
    elif kind == "SUN":
        d.angle = math.radians(size)
    else:
        d.shape = "RECTANGLE"
        d.size, d.size_y = size
    for a, v in k.items():
        setattr(d, a, v)
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    if look is not None:
        ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Z").to_euler()
    bpy.context.collection.objects.link(ob)
    return ob


RED, GREEN, BLUE = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def rigs():
    """Three passes of three lamps."""
    sx, sy = STOVE_AT
    face = Vector((math.sin(math.radians(23.5)), -math.cos(math.radians(23.5)), 0))
    st = Vector((sx, sy, 0))
    yield "light0", lambda: [
        lamp("POINT", "table", RED, 6000, (-8.95, 4.75, .5), .35),
        lamp("POINT", "candle", RED, 2600, (8.34, 6.54, -.4), .3),
        lamp("AREA", "ember", GREEN, 1500, st + face * 2.95 + Vector((0, 0, -2.4)), (2.0, 1.9), look=st + face * 12 + Vector((0, 0, -3.0))),
        lamp("POINT", "ember2", GREEN, 220, st + face * 3.6 + Vector((0, 0, -2.2)), .7),
        lamp("POINT", "storm", BLUE, 3200, (LANTERN_AT[0], LANTERN_AT[1], LANTERN_MID), .55),
    ]
    def win(k, c):
        d, w, sp = WINDOWS[k]
        mid = (SILL + sp + w) / 2
        return lamp("AREA", "win%d" % k, c, 5200 * (w / 4.4), pane_at(d, 0, mid, -.1), (w * 2, sp + w * .8 - SILL), look=at(d, 0, mid))
    yield "light1", lambda: [win(0, RED), win(1, GREEN), win(2, BLUE)]
    low = Vector((math.sin(math.radians(23.5)), math.cos(math.radians(23.5)), .19)).normalized()
    yield "light2", lambda: [
        lamp("POINT", "lens", RED, 5200, (LENS_AT[0], LENS_AT[1], 3.0), 1.1),
        lamp("SUN", "sun", GREEN, 6.0, (0, 60, 20), 1.5, look=Vector((0, 60, 20)) - low),
        lamp("AREA", "fill", BLUE, 26000, (-6, -16, 15), (22, 14), look=(0, 24, 1)),
    ]


FILE = os.path.join(SOURCE, "room.blend")
SETS = {"shell": ["shell"], "props": ["still", "lantern", "needle"]}


def build():
    """Model, unwrap, export and keep the .blend, so bakes can be repeated on their own."""
    clear()
    sh = shell()
    glass = panes()
    M = paints()
    carriage, lens = great_lens(M)
    corks, jar, marks = jars(M)
    dial, needle = barometer(M)
    big = lambda obs, k: [density(o, k) for o in obs]
    still = big(carriage, .62) + big(stove(M), .75) + big(telescope(M), 1.0) + big(corks, 1.1) + big(shelves(M), 1.1)
    still += big(polishing_cloth(M), 1.1) + big(dial, 1.35) + big(knots(M), 1.1) + big(rope_coil(M), .95) + big(floats(M), .8)
    still += big(lifebuoy(M), .85) + big(oilskin(M), .62)
    note("modelled")
    parts = {
        "shell": [assemble(sh, "shell")],
        "props": [assemble(still, "still"), assemble(big(lantern(M), 1.15), "lantern"), assemble(big(needle, 1.35), "needle")],
    }
    hang = parts["props"][1]
    hang.location = (LANTERN_AT[0], LANTERN_AT[1], LANTERN_TOP)
    ndl = parts["props"][2]
    ndl.location = at(DIAL_AT[0], R - .28, DIAL_AT[1])
    ndl.rotation_euler = (0, 0, math.radians(-DIAL_AT[0]))
    for obs in parts.values():
        pack(obs, .0014)
        for o in obs:
            colours(o)
    everything = [o for obs in parts.values() for o in obs]
    count = {o.name: tris(o) for o in everything + [glass, lens]}
    count["jars"] = tris(jar) * len(marks)
    note("unwrapped", count, "total", sum(count.values()))
    # One surface per object in the engine: swap in copies with a single material.
    one = bpy.data.materials.new("room")
    real = {o: o.data for o in everything}
    for o in everything:
        me = o.data.copy()
        me.materials.clear()
        me.materials.append(one)
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        o.data = me
    bpy.ops.object.select_all(action="DESELECT")
    for o in everything + [glass, lens, jar] + marks:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "room.glb"), export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=False, export_animations=False, export_materials="PLACEHOLDER", export_vertex_color="ACTIVE",
                              export_attributes=False)
    for o, me in real.items():
        o.data = me
    os.makedirs(SOURCE, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=FILE, compress=True)
    note("exported")


def bake():
    bpy.ops.wm.open_mainfile(filepath=FILE)
    gpu()
    # Glass never blocks a baked lamp; the table does.
    for n in ("panes", "lens", "jar"):
        bpy.data.objects[n].hide_render = True
    grain(put(block((22.4, 21.0, 1.4), bpy.data.materials["felt"]), at=(0, .6, -2.0)))
    hang = bpy.data.objects["lantern"]
    size = 1024 if DRAFT else 2048
    for name, names in SETS.items():
        if ONLY and name not in ONLY:
            continue
        obs = [bpy.data.objects[n] for n in names]
        if "paint" in STEPS:
            bake_paint(obs, "room_" + name, size, 4 if DRAFT else 16)
            note(name, "painted")
        if "light" in STEPS:
            hang.visible_shadow = hang.visible_diffuse = False     # its own flame sits inside it
            for tag, rig in rigs():
                lamps = rig()
                L = bake_light(obs, name + tag, size // 2 if DRAFT else size, 48 if DRAFT else 220)
                L = smooth_light(L)
                for ob in lamps:
                    bpy.data.objects.remove(ob)
                lit = L[L.max(-1) > 1e-5]
                note(name, tag, "p50 %s p99 %s" % (np.percentile(lit, 50, axis=0).round(3), np.percentile(lit, 99, axis=0).round(3)))
                save_light(L, "room_%s_%s" % (name, tag), SCALE[tag])
            hang.visible_shadow = hang.visible_diffuse = True


# Irradiance that maps to 1.0 in each channel, shared by both sets. shaders/room.gdshader undoes it.
SCALE = {"light0": (1.0, 0.5, 1.5), "light1": (3.0, 3.0, 3.0), "light2": (2.5, 1.5, 2.2)}
if "geo" in STEPS:
    build()
if "paint" in STEPS or "light" in STEPS:
    bake()
