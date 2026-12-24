"""Formes par champs de distance : négatif dedans, positif dehors. On les combine, puis `Build.sculpter` les remplit.

    corps = ellipsoide((0, 20, 0), (9, 7, 16)) .fondre(capsule((0, 22, 12), (0, 34, 24), 5, 3), 4)

Chaque forme connaît sa boîte (`lo`, `hi`), ce qui permet de n'évaluer que les zones utiles.
"""
import numpy as np

from .bruit import fbm

V = lambda *a: np.array(a, float)


class Forme:
    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, np.asarray(lo, float), np.asarray(hi, float)

    def __call__(self, x, y, z):
        return self.f(x, y, z)

    # -- combinaisons -------------------------------------------------------------------------------------------
    def __or__(self, o):
        return union(self, o)

    def __sub__(self, o):
        return Forme(lambda x, y, z: np.maximum(self(x, y, z), -o(x, y, z)), self.lo, self.hi)

    def __and__(self, o):
        return Forme(lambda x, y, z: np.maximum(self(x, y, z), o(x, y, z)), np.maximum(self.lo, o.lo), np.minimum(self.hi, o.hi))

    def fondre(self, o, k=3.):
        return union(self, o, k=k)

    def creuser(self, o, k=2.):
        """Soustraction à bord adouci."""
        def f(x, y, z):
            a, b = self(x, y, z), -o(x, y, z)
            h = np.maximum(k - np.abs(a - b), 0) / k
            return np.maximum(a, b) + h * h * k / 4
        return Forme(f, self.lo, self.hi)

    def gonfler(self, r):
        return Forme(lambda x, y, z: self(x, y, z) - r, self.lo - r, self.hi + r)

    def coque(self, e):
        """Garde une peau d'épaisseur e vers l'intérieur."""
        def f(x, y, z):
            d = self(x, y, z)
            return np.maximum(d, -d - e)
        return Forme(f, self.lo, self.hi)

    # -- déplacements -------------------------------------------------------------------------------------------
    def deplacer(self, dx, dy, dz):
        d = V(dx, dy, dz)
        return Forme(lambda x, y, z: self(x - dx, y - dy, z - dz), self.lo + d, self.hi + d)

    def tourner(self, axe, degres, centre=(0, 0, 0)):
        a = np.radians(degres)
        c, s = np.cos(a), np.sin(a)
        i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axe]
        ce = np.asarray(centre, float)

        def f(*p):
            q = list(p)
            u, v = p[i] - ce[i], p[j] - ce[j]
            q[i], q[j] = c * u + s * v + ce[i], -s * u + c * v + ce[j]
            return self(*q)
        coins = np.array([[(self.lo, self.hi)[n >> k & 1][k] for k in range(3)] for n in range(8)]) - ce
        r = coins.copy()
        r[:, i], r[:, j] = c * coins[:, i] - s * coins[:, j], s * coins[:, i] + c * coins[:, j]
        return Forme(f, r.min(0) + ce, r.max(0) + ce)

    def miroir(self, axe="x", centre=0.):
        """Ajoute le symétrique (membres gauche et droit)."""
        k = "xyz".index(axe)

        def f(*p):
            q = list(p)
            q[k] = 2 * centre - p[k]
            return self(*q)
        lo, hi = self.lo.copy(), self.hi.copy()
        lo[k], hi[k] = 2 * centre - self.hi[k], 2 * centre - self.lo[k]
        return union(self, Forme(f, lo, hi))

    def bruiter(self, force=1.5, echelle=8., graine=0, octaves=3, crete=False):
        """Déforme la surface : roche, écorce, ruine."""
        return Forme(lambda x, y, z: self(x, y, z) + force * fbm(x, y, z, echelle, octaves, graine, crete=crete),
                     self.lo - force, self.hi + force)


def union(*formes, k=0.):
    """Union. k > 0 : raccord fondu sur environ k blocs (muscles, articulations, racines)."""
    formes = [g for f in formes for g in (f if isinstance(f, (list, tuple)) else [f])]
    plat = [g for f in formes for g in (f._parts if getattr(f, "_k", None) == k else [f])]
    lo, hi = np.min([f.lo for f in plat], 0) - k / 4, np.max([f.hi for f in plat], 0) + k / 4

    def f(x, y, z):
        d = None
        cadre = [(float(np.min(p)), float(np.max(p))) for p in (x, y, z)] if np.size(x) else None
        for g in plat:
            if cadre and len(plat) > 1:
                e = max(max(g.lo[i] - cadre[i][1], cadre[i][0] - g.hi[i]) for i in range(3))
                if e > k + 4:                      # trop loin pour toucher cette brique
                    continue
            n = g(x, y, z)
            if d is None:
                d = n
            elif k:
                h = np.maximum(k - np.abs(d - n), 0) / k
                d = np.minimum(d, n) - h * h * k / 4
            else:
                d = np.minimum(d, n)
        return np.full(np.broadcast(x, y, z).shape, 1e3, np.float32) if d is None else d
    r = Forme(f, lo, hi)
    r._parts, r._k = plat, k
    return r


# -- formes de base -------------------------------------------------------------------------------------------------

def sphere(c, r):
    c = np.asarray(c, float)
    return Forme(lambda x, y, z: np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r, c - r, c + r)


def ellipsoide(c, rayons):
    c, r = np.asarray(c, float), np.asarray(rayons, float)

    def f(x, y, z):
        px, py, pz = x - c[0], y - c[1], z - c[2]
        k0 = np.sqrt((px / r[0]) ** 2 + (py / r[1]) ** 2 + (pz / r[2]) ** 2)
        k1 = np.sqrt((px / r[0] ** 2) ** 2 + (py / r[1] ** 2) ** 2 + (pz / r[2] ** 2) ** 2)
        return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    return Forme(f, c - r, c + r)


def boite(a, b, arrondi=0.):
    """Pavé, bornes incluses, arêtes arrondies si besoin."""
    a, b = np.minimum(a, b) - .5, np.maximum(a, b) + .5
    c, h = (a + b) / 2, (b - a) / 2 - arrondi

    def f(x, y, z):
        q = [np.abs(p - c[i]) - h[i] for i, p in enumerate((x, y, z))]
        dehors = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q))
        return dehors + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - arrondi
    return Forme(f, a, b)


def capsule(a, b, ra, rb=None):
    """Segment à rayon variable (cône arrondi) : membre, branche, corne."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    ab = b - a
    l2 = max(float(ab @ ab), 1e-9)

    def f(x, y, z):
        px, py, pz = x - a[0], y - a[1], z - a[2]
        t = np.clip((px * ab[0] + py * ab[1] + pz * ab[2]) / l2, 0, 1)
        return np.sqrt((px - t * ab[0]) ** 2 + (py - t * ab[1]) ** 2 + (pz - t * ab[2]) ** 2) - (ra + (rb - ra) * t)
    m = max(ra, rb)
    return Forme(f, np.minimum(a, b) - m, np.maximum(a, b) + m)


def courbe(points, n=24):
    """Points d'une courbe lisse (Catmull-Rom) qui passe par tous les points donnés."""
    p = np.asarray(points, float)
    if len(p) < 3:
        return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = np.linspace(0, len(p) - 1, n)
    i = np.minimum(s.astype(int), len(p) - 2)
    t = (s - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def tube(points, rayons, n=None, k=0.):
    """Tube lisse le long d'une courbe. rayons : liste de rayons répartis le long du trajet, ou fonction de t (0..1)."""
    if n is None:
        l = np.linalg.norm(np.diff(np.asarray(points, float), axis=0), axis=1).sum()
        n = int(np.clip(l / 3, 4, 80))
    p = courbe(points, n + 1)
    t = np.linspace(0, 1, n + 1)
    r = np.array([rayons(v) for v in t]) if callable(rayons) else np.interp(t, np.linspace(0, 1, len(np.atleast_1d(rayons))), np.atleast_1d(rayons))
    return union([capsule(p[i], p[i + 1], r[i], r[i + 1]) for i in range(n)], k=k)


def cylindre(c, r, h, r2=None):
    """Cylindre ou tronc de cône vertical : base au point c, rayon r en bas, r2 en haut."""
    r2 = r if r2 is None else r2
    return revolution(c, [(0, r), (h, r2)])


def revolution(c, profil, lisse=False):
    """Solide tourné autour de la verticale. profil : [(hauteur, rayon), ...] ; c'est la base des tours, dômes, bulbes, vases."""
    c = np.asarray(c, float)
    h, r = (np.array(v, float) for v in zip(*profil))
    if lisse:
        q = courbe(np.c_[h, r, 0 * h], max(24, 6 * len(h)))
        h, r = np.maximum.accumulate(q[:, 0]) + np.arange(len(q)) * 1e-6, np.maximum(q[:, 1], 0)

    def f(x, y, z):
        v = y - c[1]
        d = np.sqrt((x - c[0]) ** 2 + (z - c[2]) ** 2) - np.interp(v, h, r)
        return np.maximum(d, np.maximum(h[0] - v, v - h[-1]) - .5)
    m = r.max()
    return Forme(f, c + (-m, h[0], -m), c + (m, h[-1], m))


def tore(c, R, r, axe="y"):
    c = np.asarray(c, float)
    k = "xyz".index(axe)

    def f(*p):
        q = [p[i] - c[i] for i in range(3)]
        a = q.pop(k)
        return np.sqrt((np.sqrt(q[0] ** 2 + q[1] ** 2) - R) ** 2 + a ** 2) - r
    e = np.full(3, R + r, float)
    e[k] = r
    return Forme(f, c - e, c + e)


def voile(contour_a, contour_b, epaisseur=.8, n=20, ventre=0.):
    """Membrane tendue entre deux courbes (aile, voile, feuille). ventre : creux du milieu, en blocs vers le bas."""
    from scipy.spatial import cKDTree
    a, b = courbe(contour_a, n * 4), courbe(contour_b, n * 4)
    m = int(max(np.linalg.norm(a - b, axis=1).max() / .7, 2)) + 1
    s = np.linspace(0, 1, m)[:, None, None]
    pts = a[None] * (1 - s) + b[None] * s
    pas = np.linalg.norm(np.diff(pts, axis=1), axis=2).max()
    if pas > .8:
        a, b = courbe(contour_a, int(n * 4 * pas / .7)), courbe(contour_b, int(n * 4 * pas / .7))
        pts = a[None] * (1 - s) + b[None] * s
    pts[..., 1] -= ventre * np.sin(np.pi * s[..., 0])
    pts = pts.reshape(-1, 3)
    arbre = cKDTree(pts)

    def f(x, y, z):
        q = np.stack(np.broadcast_arrays(x, y, z), -1)
        return arbre.query(q.reshape(-1, 3), distance_upper_bound=12, workers=-1)[0].clip(max=12).reshape(q.shape[:-1]) - epaisseur
    return Forme(f, pts.min(0) - epaisseur, pts.max(0) + epaisseur)
