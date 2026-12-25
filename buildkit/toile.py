"""Toile : champ de distance local où l'on trace des milliers de branches et de masses en une fraction de seconde.

Chaque trait garde un paramètre t (0 à la base, 1 au bout ; pour une masse, 0 dessous et 1 dessus) que la peinture utilise pour ses dégradés."""
import numpy as np
from numba import njit

from .bruit import blanc, fbm
from .sdf import courbe


@njit(cache=True)
def _segments(D, T, S, ox, oy, oz, k):
    nx, ny, nz = D.shape
    for s in range(len(S)):
        ax, ay, az, bx, by, bz, ra, rb, ta, tb = S[s]
        r = max(ra, rb) + k + 2.5
        ux, uy, uz = bx - ax, by - ay, bz - az
        l2 = ux * ux + uy * uy + uz * uz + 1e-9
        for i in range(max(0, int(min(ax, bx) - r - ox)), min(nx, int(max(ax, bx) + r - ox) + 2)):
            for j in range(max(0, int(min(ay, by) - r - oy)), min(ny, int(max(ay, by) + r - oy) + 2)):
                for m in range(max(0, int(min(az, bz) - r - oz)), min(nz, int(max(az, bz) + r - oz) + 2)):
                    px, py, pz = i + ox - ax, j + oy - ay, m + oz - az
                    h = min(1., max(0., (px * ux + py * uy + pz * uz) / l2))
                    d = np.sqrt((px - h * ux) ** 2 + (py - h * uy) ** 2 + (pz - h * uz) ** 2) - (ra + (rb - ra) * h)
                    o = D[i, j, m]
                    if d < o:
                        T[i, j, m] = ta + (tb - ta) * h
                    e = max(k - abs(o - d), 0.) / k if k > 0 else 0.
                    D[i, j, m] = min(o, d) - e * e * k * .25


@njit(cache=True)
def _masses(D, T, S, ox, oy, oz, k):
    nx, ny, nz = D.shape
    for s in range(len(S)):
        cx, cy, cz, rx, ry, rz = S[s]
        g = min(rx, ry, rz)
        q = 1 + (k + 2.5) / g
        for i in range(max(0, int(cx - rx * q - ox)), min(nx, int(cx + rx * q - ox) + 2)):
            for j in range(max(0, int(cy - ry * q - oy)), min(ny, int(cy + ry * q - oy) + 2)):
                for m in range(max(0, int(cz - rz * q - oz)), min(nz, int(cz + rz * q - oz) + 2)):
                    a, b, c = (i + ox - cx) / rx, (j + oy - cy) / ry, (m + oz - cz) / rz
                    n = np.sqrt(a * a + b * b + c * c)
                    d = (n - 1) * g
                    o = D[i, j, m]
                    if d < o:
                        T[i, j, m] = min(1., max(0., .5 + .5 * b))
                    e = max(k - abs(o - d), 0.) / k if k > 0 else 0.
                    D[i, j, m] = min(o, d) - e * e * k * .25


class Toile:
    """Toile(b) couvre tout le build ; Toile(b, lo, hi) une partie. Tracer, déformer, puis peindre."""

    def __init__(self, b, lo=None, hi=None):
        self.b = b
        self.lo = np.maximum(b.o, b.o if lo is None else np.floor(lo).astype(int))
        fin = np.array(b.o) + b.dim - 1
        self.hi = np.minimum(fin, fin if hi is None else np.ceil(hi).astype(int))
        self.D = np.full(tuple(self.hi - self.lo + 1), 1e3, np.float32)
        self.T = np.zeros_like(self.D)

    def trait(self, points, rayons, t=(0., 1.), k=0., n=None):
        """Trait courbe à rayon variable."""
        p = np.asarray(points, float)
        n = n or max(4, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / 2.5) + 2)
        c = courbe(p, n) if len(p) > 2 else np.linspace(p[0], p[1], n)
        r = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(rayons)), rayons)
        q = np.linspace(t[0], t[1], len(c))
        _segments(self.D, self.T, np.c_[c[:-1], c[1:], r[:-1], r[1:], q[:-1], q[1:]].astype(float), *(float(v) for v in self.lo), float(k))
        return c

    def masses(self, centres, rayons, k=0.):
        """Ellipsoïdes. rayons : un nombre, (rx, ry, rz), ou une ligne par centre."""
        c = np.atleast_2d(np.asarray(centres, float))
        r = np.maximum(np.broadcast_to(np.asarray(rayons, float).reshape(-1, 1) if np.ndim(rayons) == 1 and len(c) == len(rayons) != 3 else rayons, c.shape), .3)
        _masses(self.D, self.T, np.c_[c, r].astype(float), *(float(v) for v in self.lo), float(k))

    def houppe(self, p, r, aplati=.7, rng=None, lobes=7):
        """Masse de feuillage : un cœur et des lobes, jamais une boule nette."""
        p, rng = np.asarray(p, float), rng or np.random.default_rng(0)
        c, q = [p], [(r * .72, r * aplati * .8, r * .72)]
        for i in range(lobes):
            a, e, s = 2.399963 * i + rng.uniform(-.5, .5), rng.uniform(.5, .85) * r, rng.uniform(.34, .56) * r
            c.append(p + (np.cos(a) * e, r * aplati * rng.uniform(-.35, .55), np.sin(a) * e))
            q.append((s, s * max(aplati, .45), s))
        self.masses(c, q)

    def forme(self, f, t=None):
        """Ajoute une forme : fonction (x, y, z) -> distance. t : fonction (x, y, z) -> 0..1."""
        g = self.xyz()
        d = np.asarray(f(*g), np.float32)
        m = d < self.D
        self.D[m] = d[m]
        if t is not None:
            self.T[m] = np.broadcast_to(t(*g), d.shape)[m]

    def xyz(self):
        return np.meshgrid(*(np.arange(l, h + 1, dtype=np.float32) for l, h in zip(self.lo, self.hi)), indexing="ij")

    def deformer(self, force, echelle, graine=0, octaves=2, crete=False, etire=1.):
        """Bruit sur la peau. etire > 1 : cannelures verticales (écorce, roche)."""
        m = np.abs(self.D) < force * 1.6 + 1.5
        x, y, z = (i + l for i, l in zip(np.nonzero(m), self.lo))
        self.D[m] += force * fbm(x, y / etire, z, echelle, octaves, graine, crete=crete)

    def effilocher(self, force=1.2, graine=0):
        """Contour déchiqueté bloc par bloc : feuillage, coraux, mousses."""
        m = np.abs(self.D) < force + 1
        x, y, z = (i + l for i, l in zip(np.nonzero(m), self.lo))
        self.D[m] += force * 2 * (blanc(x, y, z, graine) - .5)

    def peindre(self, gamme, valeur=None, grain=.8, mode="remplacer", graine=0, lueurs=(), creux=None, seuil=0.):
        """Pose la matière. gamme : blocs du sombre au clair. valeur(c) : 0 à 1, c ayant x, y, z, t, nx, ny, nz, d et bruit(echelle).
        lueurs : [(bloc, part, condition(c) ou None)] posées par points. creux : épaisseur gardée, l'intérieur reste vide.
        mode : remplacer, vide."""
        b, D = self.b, self.D
        m = D <= seuil
        if creux:
            m &= D > -creux
        s = tuple(slice(l - o, h - o + 1) for l, h, o in zip(self.lo, self.hi, b.o))
        if mode == "vide":
            m &= b.a[s] == 0
        i = np.nonzero(m)
        if not len(i[0]):
            return 0
        c = _Points(self, i, graine)
        g = [gamme] if isinstance(gamme, str) else list(gamme)
        v = np.full(len(i[0]), .5) if valeur is None else np.broadcast_to(np.asarray(valeur(c), float), i[0].shape)
        q = np.clip(np.floor(v * len(g) + grain * (blanc(c.x, c.y, c.z, graine + 3) - .5)), 0, len(g) - 1).astype(int)
        ids = np.array([b.id(e + ("[persistent=true]" if e.endswith("leaves") else "")) for e in g], np.uint16)[q]
        for n, (bloc, part, cond) in enumerate(lueurs):
            k = blanc(c.x, c.y, c.z, graine + 50 + n) < part
            if cond:
                k &= cond(c)
            ids[k] = b.id(bloc)
        b.a[s][i] = ids
        return len(ids)


class _Points:
    def __init__(self, t, i, graine):
        self._g = graine
        self.x, self.y, self.z = (k + l for k, l in zip(i, t.lo))
        self.t, self.d = t.T[i], t.D[i]
        P = np.pad(np.clip(t.D, -6, 6), 1, mode="edge")
        j = tuple(k + 1 for k in i)
        g = []
        for a in range(3):
            u, w = list(j), list(j)
            u[a], w[a] = j[a] + 1, j[a] - 1
            g.append(P[tuple(u)] - P[tuple(w)])
        l = np.sqrt(sum(v * v for v in g)) + 1e-6
        self.nx, self.ny, self.nz = (v / l for v in g)

    def bruit(self, echelle, graine=0, etire=1., octaves=2):
        return fbm(self.x, self.y / etire, self.z, echelle, octaves, self._g + graine)
