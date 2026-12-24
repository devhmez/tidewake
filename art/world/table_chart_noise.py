"""Tiling gradient noise used by the table textures (numpy only)."""
import numpy as np


def tile(u, v, wrap, seed, wrap_v=256):
    """Gradient noise in about -1..1, repeating every `wrap` lattice cells along u."""
    iu, iv = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    fu, fv = u - iu, v - iv
    table = np.random.default_rng(seed).random((512, 512)) * 2 * np.pi

    def g(du, dv):
        t = table[(iv + dv) % wrap_v, (iu + du) % wrap]
        return np.cos(t) * (fu - du) + np.sin(t) * (fv - dv)
    su, sv = fu ** 3 * (fu * (fu * 6 - 15) + 10), fv ** 3 * (fv * (fv * 6 - 15) + 10)
    a = g(0, 0) * (1 - su) + g(1, 0) * su
    b = g(0, 1) * (1 - su) + g(1, 1) * su
    return (a * (1 - sv) + b * sv) * 1.5
