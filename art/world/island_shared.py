"""Tiling water texture shared by all islands.
RG: ripple slope, B: caustic web, A: foam noise.

  Blender --background --python art/world/island_shared.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from island_kit import MODELS, write_png, step

N = 512
rng = np.random.default_rng(4)


def band(lo, hi, power=0.0, seed=0):
    """Random periodic field with wavelengths between N/hi and N/lo texels."""
    r = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N
    a = np.where((f >= lo) & (f <= hi), 1 / np.maximum(f, 1) ** power, 0)
    h = np.fft.ifft2(a * np.exp(2j * np.pi * r.random((N, N)))).real
    return (h - h.mean()) / h.std()


def web(n, seed, warp):
    """Periodic cell borders, bright and thin like light on a pool floor."""
    r = np.random.default_rng(seed)
    pts = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + 0.5 + r.uniform(-0.42, 0.42, (n * n, 2))) / n
    y, x = np.mgrid[0:N, 0:N] / N
    x = x + warp * band(1, 5, 1, seed + 1)
    y = y + warp * band(1, 5, 1, seed + 2)
    f1 = np.full((N, N), 9.0)
    f2 = f1.copy()
    for px, py in pts:
        dx, dy = (x - px + 0.5) % 1 - 0.5, (y - py + 0.5) % 1 - 0.5
        d = np.hypot(dx, dy)
        f2 = np.where(d < f1, f1, np.minimum(f2, d))
        f1 = np.minimum(f1, d)
    e = (f2 - f1) * n
    return np.exp(-(e / 0.13)) * 0.85 + 0.25 * np.exp(-(e / 0.4))


h = band(3, 9, 0.6, 1) * 1.0 + band(9, 26, 0.8, 2) * 0.35
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
k = 0.5 / (3.2 * dx.std())
foam = band(2, 60, 1.25, 7) * 0.5 + band(10, 60, 0.8, 8) * 0.5
foam = np.clip(foam / 5 + 0.5, 0, 1)
out = np.stack([np.clip(0.5 - dx * k, 0, 1), np.clip(0.5 - dy * k, 0, 1), np.clip(web(9, 3, 0.012), 0, 1), foam], -1)
write_png(os.path.join(MODELS, "island_waves.png"), out)
