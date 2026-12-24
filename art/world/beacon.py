"""The brass lighthouse that marks the island worth two light.

  Blender --background --python art/world/beacon.py
Foot radius 0.36, 1.5 tall, door toward the player.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from props_kit import *

FAST = "--fast" in sys.argv
clear()
brass = paint("brass", **{**BRASS, "ao": .10, "edge": .008, "scale": 2.2})
ivory = paint("ivory", "#e9dcbc", "#8c6f49", "#fffaf0", rough=.34, vary=.22, ao=.12, edge=.008, scale=2.2, wear=.5)
navy = paint("navy", "#21406e", "#0c1530", "#6f9ad0", rough=.30, vary=.3, ao=.12, edge=.008, scale=2.2, wear=.8)
stone = paint("stone", "#5a6377", "#1f2434", "#a9b3c4", rough=.85, kind="stone", ao=.14, edge=.012, scale=1.6, wear=.8)
wood = paint("wood", "#6d3b24", "#2a130b", "#b9794b", rough=.55, kind="wood", ao=.08, edge=.006, scale=2.5)
glow = paint("glow", "#ffd98a", "#ffb84e", "#fff2c8", glow=1.0, wear=.2, vary=.1, ao=.02)
o = []

# ---- rock foot, reaching below ground so uneven land never shows a gap
for i, (a, d, r, z) in enumerate([(20, .20, .15, .02), (75, .19, .13, .03), (130, .20, .16, .02), (185, .19, .14, .04), (232, .20, .13, .01), (318, .20, .15, .03), (100, .05, .22, .02)]):
    c, s = math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d
    o.append(put(rock(r, stone, 30 + i, (1, 1, .85)), (c, s, z)))
o.append(lathe([(.30, -.16), (.31, -.04), (.27, .04), (.18, .06)], stone, 14, 30, caps=False))
for i in range(4):      # steps to the door
    o.append(put(block((.13 - i * .006, .062, .040), stone, .008), (0, -.335 + i * .036, .020 + i * .036)))

# ---- tower: enamel bands between raised brass rings
def rad(z):
    t = (z - .12) / .82
    return .205 - .098 * t + .018 * (1 - t) ** 3

o.append(lathe([(.225, .08), (.245, .10), (.245, .135), (.222, .15), (.215, .16), (.19, .16)], brass, 32, caps=False))
edges = [.150, .318, .478, .630, .772, .905]
for i in range(5):
    a, b = edges[i], edges[i + 1]
    m = ivory if i % 2 == 0 else navy
    o.append(lathe([(rad(a + (b - a) * k / 3), a + (b - a) * k / 3) for k in range(4)], m, 32, 60, caps=False))
    if i:
        r = rad(a)
        o.append(lathe([(r - .004, a - .015), (r + .013, a - .010), (r + .017, a), (r + .013, a + .010), (r - .004, a + .015)], brass, 32, 60, caps=False))
        for k in range(12):
            t = 2 * math.pi * k / 12
            o.append(put(orb(.0085, brass, 5, 3), (math.cos(t) * (r + .017), math.sin(t) * (r + .017), a)))

# ---- door and windows
def arch(w, h, n=8):
    return [(-w, 0), (w, 0)] + [(math.cos(math.pi * k / n) * w, h - w + math.sin(math.pi * k / n) * w) for k in range(n + 1)]

def on_wall(obs, z, turn, sink=0.0):
    """Stand flat art up against the tapered wall at height z, turned about the axis."""
    lean = math.degrees(math.atan2(rad(z) - rad(z + .1), .1))
    group(obs, rot=(90 - lean, 0, 0))
    group(obs, (0, -rad(z) + sink, z))
    return group(obs, rot=(0, 0, turn))

o += on_wall([plate(arch(.066, .185), .022, brass, .004), plate(arch(.050, .168), .028, wood, .003), put(orb(.008, brass, 8, 5), (.030, .075, .032)),
              put(block((.10, .008, .004), brass), (0, .05, .030)), put(block((.10, .008, .004), brass), (0, .115, .030))], .158, 0, .010)
for z, t in ((.40, -24), (.555, 26), (.705, -12), (.555, 180), (.40, 150), (.70, 110)):
    o += on_wall([plate(arch(.034, .088), .018, brass, .003), plate(arch(.022, .072), .021, glow, z=.002), put(block((.044, .006, .004), brass), (0, .034, .0245)),
                  put(block((.006, .066, .004), brass), (0, .036, .0245)), put(block((.084, .014, .026), brass, .003), (0, -.004, .010))], z, t, .006)

# ---- gallery
o.append(lathe([(rad(.895), .885), (.125, .905), (.150, .925), (.185, .940), (.198, .948), (.200, .966), (.190, .972), (.09, .972)], brass, 32, caps=False))
for k in range(10):     # corbels
    t = 2 * math.pi * k / 10
    c, s = math.cos(t), math.sin(t)
    o.append(tube([(c * .108, s * .108, .862), (c * .128, s * .128, .892), (c * .172, s * .172, .934)], [.007, .012, .010], brass, 6))
for k in range(14):
    t = 2 * math.pi * k / 14
    o.append(tube([(math.cos(t) * .184, math.sin(t) * .184, .965), (math.cos(t) * .184, math.sin(t) * .184, 1.055)], .0062, brass, 5))
    o.append(put(orb(.0095, brass, 6, 4), (math.cos(t) * .184, math.sin(t) * .184, 1.062)))
for z, r in ((1.052, .0075), (1.012, .005)):
    o.append(loop((0, 0, z), .184, r, brass, seg=32, sides=5))

# ---- lantern room
o.append(lathe([(.118, .970), (.122, .985), (.122, 1.012), (.110, 1.022), (0, 1.022)], brass, 8, 25, caps=False))
for k in range(8):
    t = 2 * math.pi * k / 8
    c, s = math.cos(t) * .108, math.sin(t) * .108
    o.append(tube([(c, s, 1.012), (c, s, 1.196)], .0085, brass, 5))
o.append(lathe([(0, 1.186), (.112, 1.188), (.136, 1.192), (.150, 1.204), (.146, 1.214), (.128, 1.224), (.122, 1.250), (.104, 1.286), (.072, 1.316), (.040, 1.332), (.026, 1.338),
                (.024, 1.352), (.036, 1.362), (.038, 1.374), (.024, 1.388), (.010, 1.396), (.007, 1.44), (.004, 1.495), (0, 1.50)], brass, 24, 45))
for k in range(8):
    t = 2 * math.pi * (k + .5) / 8
    c, s = math.cos(t), math.sin(t)
    o.append(tube([(c * .130, s * .130, 1.222), (c * .112, s * .112, 1.276), (c * .076, s * .076, 1.316), (c * .034, s * .034, 1.336)], [.007, .008, .007, .004], brass, 5))
# A small weather vane: an arrow riding a wave.
o.append(tube([(-.075, 0, 1.432), (.062, 0, 1.432)], .0055, brass, 5))
o.append(put(plate([(0, -.024), (.044, 0), (0, .024)], .008, brass), (.055, .004, 1.432), (90, 0, 0)))
o.append(put(plate([(0, 0), (-.040, .026), (-.034, 0), (-.040, -.026)], .008, brass), (-.055, .004, 1.432), (90, 0, 0)))

tower = join(o, "tower")
print("tower tris", tris(tower))
unwrap(tower, 55, .003)
bake(tower, "beacon", 1024, 4 if FAST else 16)

# Ribbed lens that burns when the beacon is lit, and the panes around it.
bulb = lathe([(0, 1.022), (.038, 1.026), (.046, 1.045), (.062, 1.060), (.058, 1.070), (.072, 1.085), (.069, 1.095), (.076, 1.108), (.069, 1.121), (.072, 1.131), (.058, 1.146), (.062, 1.156),
              (.046, 1.170), (.030, 1.185), (0, 1.188)], brass, 20, 50)
bulb.name = bulb.data.name = "bulb"
panes = lathe([(.106, 1.014), (.106, 1.194)], brass, 8, 20)
panes.name = panes.data.name = "panes"
for x in (bulb, panes):
    x.data.materials.clear()
export([tower, bulb, panes], "beacon")
