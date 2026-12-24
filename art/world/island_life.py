"""The small animals of the islands: crab, fish, lizard and a ball of dry grass.
All face +X with their feet at y = 0. UV.x is how far a leg swings.

  Blender --background --python art/world/island_life.py
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from island_kit import *


def crab():
    S = Sprigs(1, trim=True).at(0, 0, 0)
    c, d, l = rgb("#c4513a"), rgb("#6e2a26"), rgb("#f0a06a")
    S.ball((0, 0.030, 0), (0.034, 0.020, 0.044), c * 1.1, d, 4, 9, 0.0)
    for s in (-1, 1):
        for i in range(3):
            S.phase = 0.13 * i + (0.5 if s > 0 else 0)
            x = -0.022 + i * 0.020
            S.tube([(x, 0.028, 0.034 * s), (x * 1.5, 0.044, 0.062 * s), (x * 1.9, 0.0, 0.080 * s)], [0.007, 0.006, 0.003], c, d, 4, (0, 1))
        S.phase = 0.8
        S.tube([(0.022, 0.028, 0.030 * s), (0.050, 0.034, 0.044 * s)], [0.007, 0.008], c, c, 4, (0, 0.2))
        S.ball((0.064, 0.036, 0.040 * s), (0.020, 0.013, 0.014), l, c, 3, 6, 0.2)
        S.tube([(0.024, 0.040, 0.014 * s), (0.030, 0.058, 0.016 * s)], [0.003, 0.003], d, d, 3, (0, 0))
        S.ball((0.030, 0.060, 0.016 * s), 0.006, rgb("#1a1420"), None, 2, 5)
    return S.mesh("crab")


def fish():
    S = Sprigs(2, trim=True).at(0, 0, 0)
    top, side, belly = rgb("#e07a3c"), rgb("#ffd08a"), rgb("#fff2dc")
    S.ball((0, 0, 0), (0.072, 0.034, 0.022), top, belly, 6, 9)
    for s in (-1, 1):
        S.ball((0.045, 0.008, 0.016 * s), 0.0065, rgb("#1a1420"), None, 2, 5)
        S.add([(0.010, -0.008, 0.018 * s), (-0.020, -0.012, 0.046 * s), (-0.012, -0.020, 0.020 * s)], [(0, 1, 2)], side, [0, 1, 0])
    for a, b in ((0.044, 0.0), (-0.036, 0.0)):
        S.add([(-0.062, 0.004, 0), (-0.118, a, 0.004), (-0.096, 0, 0), (-0.062, -0.004, 0)], [(0, 1, 2, 3)], np.array([side, top, top, side]), [0, 1, 0.8, 0])
    S.add([(0.020, 0.030, 0), (-0.012, 0.058, 0), (-0.036, 0.024, 0)], [(0, 1, 2)], top, 0)
    return S.mesh("fish")


def lizard():
    S = Sprigs(3, trim=True).at(0, 0, 0)
    c, d, y = rgb("#7f8f4a"), rgb("#4b5a34"), rgb("#e3c169")
    S.tube([(0.085, 0.024, 0), (0.060, 0.030, 0), (0.030, 0.022, 0), (-0.010, 0.024, 0), (-0.045, 0.020, 0), (-0.090, 0.012, 0.012), (-0.150, 0.006, -0.012)],
           [0.007, 0.017, 0.012, 0.019, 0.014, 0.007, 0.002], y, d, 7, (0, 0.3))
    for x, r in ((0.052, 0.007), (0.012, 0.008), (-0.016, 0.008), (-0.042, 0.007)):
        S.ball((x, 0.036, 0), (r, 0.006, r * 1.4), d * 0.8, None, 2, 5)
    for s in (-1, 1):
        S.ball((0.068, 0.034, 0.011 * s), 0.0045, rgb("#1a1420"), None, 2, 5)
        for i, x in enumerate((0.022, -0.034)):
            S.phase = 0.5 * ((i + (s > 0)) % 2)
            S.tube([(x, 0.022, 0.010 * s), (x + 0.010, 0.026, 0.034 * s), (x + 0.018, 0.0, 0.044 * s)], [0.006, 0.005, 0.003], c, d, 4, (0, 1))
    return S.mesh("lizard")


def tumble():
    S = Sprigs(4, trim=True).at(0, 0, 0)
    r = S.rng
    for i in range(15):
        n = r.normal(size=3)
        n /= np.linalg.norm(n)
        u = np.cross(n, [0.3, 0.8, 0.2])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        R, a0 = r.uniform(0.055, 0.082), r.uniform(0, 6)
        P = [n * r.uniform(-0.02, 0.02) + (u * math.cos(a0 + t) + v * math.sin(a0 + t)) * R * (1 + 0.10 * math.sin(t * 3)) for t in np.linspace(0, 4.4, 9)]
        S.tube(P, [0.0045, 0.0045, 0.002], rgb("#a5763a"), rgb("#edcb86"), 3, (0, 0))
    return S.mesh("tumble")


reset()
crab(), fish(), lizard(), tumble()
export("life")
