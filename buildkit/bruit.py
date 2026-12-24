"""Bruit cohérent 2D/3D à graine fixe (Perlin), octaves et variantes. Tout accepte des tableaux numpy."""
import numpy as np
from numba import njit, prange


@njit(cache=True)
def _h(x, y, z, g):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + g * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return h ^ (h >> 13)


@njit(cache=True)
def _grad(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)


@njit(cache=True)
def _perlin(x, y, z, g):
    xi, yi, zi = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    x, y, z = x - xi, y - yi, z - zi
    u, v, w = [t * t * t * (t * (t * 6 - 15) + 10) for t in (x, y, z)]
    r = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                p = (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w)
                r += p * _grad(_h(xi + dx, yi + dy, zi + dz, g), x - dx, y - dy, z - dz)
    return r


@njit(cache=True, parallel=True)
def _fbm(x, y, z, g, octaves, gain, crete):
    out = np.empty(x.size, np.float32)
    for i in prange(x.size):
        a, f, s, n = 1.0, 1.0, 0.0, 0.0
        for o in range(octaves):
            v = _perlin(x[i] * f, y[i] * f, z[i] * f, g + o * 101)
            if crete:
                v = 1 - 2 * abs(v)
            s += a * v
            n += a
            a *= gain
            f *= 2.03
        out[i] = s / n
    return out


def fbm(x, y=0., z=0., echelle=20., octaves=3, graine=0, gain=.5, crete=False):
    """Bruit fractal, environ -1..1. echelle : taille en blocs du plus grand motif. crete=True : arêtes vives."""
    x, y, z = np.broadcast_arrays(*(np.asarray(v, np.float64) / echelle for v in (x, y, z)))
    r = _fbm(x.ravel(), y.ravel(), z.ravel(), int(graine), int(octaves), float(gain), crete).reshape(x.shape)
    return r


def blanc(x, y=0, z=0, graine=0):
    """Tirage 0..1 propre à chaque bloc, stable d'une exécution à l'autre."""
    x, y, z = np.broadcast_arrays(*(np.asarray(v).astype(np.int64) for v in (x, y, z)))
    m = 0xFFFFFFFF
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + graine * 1274126177) & m
    for s, k in ((13, 1274126177), (16, 2246822519)):
        h = ((h ^ (h >> s)) * k) & m
    return ((h ^ (h >> 13)) / m).astype(np.float32)
