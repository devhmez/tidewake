"""Two small helper textures for the lamp room.

room_noise: tileable, R soft billows, G waves, B fine grain.
room_gobo: the three windows with their glazing bars, seen along the low sun.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from props_kit import MODELS

N = 512


def spectrum(seed, low, high, slope):
    rnd = np.random.default_rng(seed)
    f = np.fft.fft2(rnd.normal(size=(N, N)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N))
    k[0, 0] = 1
    g = k ** -slope * (k >= low) * (k <= high)
    a = np.real(np.fft.ifft2(f * g))
    # Even histogram, so thresholds in the shader mean what they say.
    r = a.ravel().argsort().argsort().reshape(N, N) / (N * N - 1.0)
    return r


soft = spectrum(3, 2, 90, 1.75)
a, b = spectrum(5, 3, 60, 1.4), spectrum(6, 3, 60, 1.4)
wave = 1 - np.minimum(abs(a - .5), abs(b - .5)) * 4
wave = np.clip(wave, 0, 1)
fine = spectrum(9, 24, 200, .6)


def save(name, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, is_data=True)
    buf = np.ones((h, w, 4), np.float32)
    buf[..., :3] = rgb
    im.pixels.foreach_set(buf.ravel())
    im.filepath_raw = os.path.join(MODELS, name + ".png")
    im.file_format = "PNG"
    im.save()


save("room_noise", np.stack([soft, wave, fine], -1))

# Game axes: Y up, room axis at (0, 0, -4). Same numbers as shaders/room_air.gdshader.
SPAN, WALL, SILL = 56.0, 26.0, -5.0
D = np.array((-.3924, -.1710, .9037))
ACROSS, UP = np.array((.9173, 0, .3983)), np.array((-.0681, .9853, .1569))
M = 512
u, v = np.meshgrid((np.arange(M) + .5) / M - .5, (np.arange(M) + .5) / M - .5)
P = (u * SPAN)[..., None] * ACROSS + (v * SPAN + 3.0)[..., None] * UP
a_ = D[0] ** 2 + D[2] ** 2
b_ = -(P[..., 0] * D[0] + P[..., 2] * D[2])
c_ = P[..., 0] ** 2 + P[..., 2] ** 2 - WALL ** 2
disc = b_ * b_ - a_ * c_
t = (-b_ + np.sqrt(np.maximum(disc, 0))) / a_
H = P - D * t[..., None]
th, y = np.arctan2(H[..., 0], -H[..., 2]), H[..., 1]
out = np.zeros((M, M))
for ang, w, sp in ((-.5308, 3.8, 6.9), (0, 4.4, 8.0), (.5308, 3.8, 6.9)):
    x = (th - ang) * WALL
    k = np.hypot(x, np.maximum(y - sp, 0))
    hole = np.clip(np.minimum(w - k, y - SILL) / .12 + .5, 0, 1)
    r = np.hypot(x, y - sp)
    ring = w * .74
    bar = lambda d, half: np.clip((abs(d) - half) / .10 + .5, 0, 1)
    solid = bar(r - ring, .17)
    foot = sp - np.sqrt(ring ** 2 - (w * .37) ** 2)
    solid = np.minimum(solid, np.where(y < foot, bar(abs(x) - w * .37, .10), 1))
    for f in (.36, .74):
        solid = np.minimum(solid, bar(y - (SILL + (sp - ring - SILL) * f), .09))
    ang2 = np.arctan2(y - sp, x)
    spoke = abs(((ang2 / (np.pi / 8) + .5) % 1) - .5) * np.pi / 8 * r
    solid = np.minimum(solid, np.where((r > ring) & (y > sp - .2), np.clip((spoke - .08) / .10 + .5, 0, 1), 1))
    out = np.maximum(out, hole * solid)
out[disc < 0] = 0
save("room_gobo", np.repeat(out[..., None], 3, -1))
