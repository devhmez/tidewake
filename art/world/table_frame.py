"""The walnut frame around the chart, with a brass fillet, and its tiling texture.

  Blender --background --python art/world/table_frame.py
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from props_kit import *
import table_chart_noise as tn

# Sheet edge in game x and z; the frame overlaps it slightly.
XA, XB, ZA, ZB = -9.70, 9.70, -9.55, 8.35

# Cross-section from the chart outward: (offset, height, texture v). The brass
# fillet uses the top strip of the texture, 0.90 to 1.
PROFILE = [(0.0, -.01, .905), (0.0, .035, .92), (.035, .055, .95), (.085, .055, .98), (.11, .035, .995),
           (.111, .035, .02), (.13, .10, .06), (.17, .17, .11), (.24, .215, .16), (.30, .225, .19), (.33, .25, .22), (.37, .30, .26),
           (.43, .33, .30), (.52, .338, .35), (1.28, .338, .74), (1.40, .31, .80), (1.47, .24, .84), (1.49, .10, .86), (1.49, -1.4, .89)]


def frame():
    V, F, UV = [], [], []
    runs = [((XA, ZA), (XB, ZA), (0, -1)), ((XB, ZA), (XB, ZB), (1, 0)), ((XB, ZB), (XA, ZB), (0, 1)), ((XA, ZB), (XA, ZA), (-1, 0))]
    for k, (a, b, nrm) in enumerate(runs):
        ax = ((b[0] - a[0]), (b[1] - a[1]))
        L = math.hypot(*ax)
        ax = (ax[0] / L, ax[1] / L)
        cuts = 24
        for i in range(cuts + 1):
            for off, h, v in PROFILE:
                # Mitred ends: outer edges run longer than inner ones.
                s = -off + (L + 2 * off) * i / cuts
                V.append((a[0] + ax[0] * s + nrm[0] * off, -(a[1] + ax[1] * s + nrm[1] * off), h))
                UV.append((s / 5.2 + k * .37, v))
        m, base = len(PROFILE), k * (cuts + 1) * len(PROFILE)
        for i in range(cuts):
            for j in range(m - 1):
                if j == 4:
                    continue
                F.append((base + i * m + j, base + (i + 1) * m + j, base + (i + 1) * m + j + 1, base + i * m + j + 1))
    me = bpy.data.meshes.new("frame")
    me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        uv.data[l.index].uv = UV[l.vertex_index]
    n = np.array([p.normal.z for p in me.polygons])
    if n.sum() < 0:
        me.flip_normals()
    mat = bpy.data.materials.new("walnut")
    ob = bpy.data.objects.new("frame", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(50))
    return ob


def texture():
    W, H = 1024, 512
    u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
    # Long flowing grain that repeats along the rail, with cathedral arches and pores.
    bend = tn.tile(u * 3, v * 3, 3, 11) * .16 + tn.tile(u * 8, v * 6, 8, 12) * .03
    rings = np.sin((v * 13 + bend * 12 + .8 * tn.tile(u * 2, v * 9, 2, 13)) * 2 * np.pi * .55)
    fine = tn.tile(u * 6, v * 160, 6, 14) * .6 + tn.tile(u * 14, v * 256, 14, 15) * .4
    pores = np.clip((tn.tile(u * 24, v * 256, 24, 16) - .32) * 4, 0, 1)
    patch = tn.tile(u * 4, v * 4, 4, 17)
    t = np.clip(.5 + rings * .22 + fine * .38 + patch * .28, 0, 1)
    dark, base, light = [np.array(lin_s(h)) for h in ("#22120b", "#4d2c1a", "#835233")]
    col = np.where(t[..., None] < .5, dark + (base - dark) * (t * 2)[..., None], base + (light - base) * (t * 2 - 1)[..., None])
    col *= (1 - .55 * pores)[..., None]
    occ = np.interp(v, [0, .05, .10, .16, .20, .24, .30, .36, .74, .80, .86, .90], [.35, .45, .75, .92, .55, .60, .9, 1, 1, .92, .7, .5])
    worn = np.interp(v, [0, .145, .165, .185, .27, .31, .345, .38, .72, .775, .81, .9], [0, 0, 1, 0, 0, .9, .7, 0, 0, 1, 0, 0]) * np.clip(.55 + patch + fine * .6, 0, 1)
    col = col * (.45 + .55 * occ)[..., None]
    col += (np.array(lin_s("#b98253")) - col) * (worn * .55)[..., None]
    rough = np.clip(.44 + patch * .12 - worn * .10 + pores * .25, .2, .9)
    metal = np.zeros_like(rough)
    b = v > .90
    s = np.clip((v - .90) / .10, 0, 1)
    tarn = np.clip(.5 + tn.tile(u * 12, v * 40, 12, 18) * .8 + tn.tile(u * 40, v * 128, 40, 19) * .5, 0, 1)
    gl = np.exp(-((s - .55) / .22) ** 2)
    bc = np.array(lin_s("#3f2714")) + (np.array(lin_s("#b9863f")) - np.array(lin_s("#3f2714"))) * (tarn * (.35 + .65 * gl))[..., None]
    bc += (np.array(lin_s("#f6d58c")) - bc) * (gl ** 3 * .5 * tarn)[..., None]
    col = np.where(b[..., None], bc, col)
    occ, rough, metal = np.where(b, .4 + .6 * gl, occ), np.where(b, .40, rough), np.where(b, .45, 0)
    for name, a, raw_ in (("table_frame_albedo", col, False), ("table_frame_mask", np.stack([occ, rough, metal], -1), True)):
        im = bpy.data.images.new(name, W, H, alpha=False, is_data=raw_)
        buf = np.ones((H, W, 4), np.float32)
        buf[..., :3] = np.clip(a, 0, 1)
        im.pixels.foreach_set(buf.ravel())
        im.filepath_raw = os.path.join(MODELS, name + ".png")
        im.file_format = "PNG"
        im.save()


def lin_s(h):
    h = h.lstrip("#")
    return [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]


clear()
ob = frame()
texture()
export([ob], "table_frame")
