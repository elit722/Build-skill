"""Créatures : une échine donne un repère qui suit le corps (longueur, angle), pour poser écailles, plaques, crinière et membres au bon endroit.

    e = Echine(points, rayons, dos=(0, 1, 0))
    b.sculpter(e.forme(), e.peau(ecailles=GAMMES["jade"], ventre=GAMMES["or"]))
    for s in e.pas(4, 20, 280):  b.sculpter(e.meche(s, 0, 6), "red_concrete")"""
import numpy as np
from scipy.spatial import cKDTree

from .bruit import blanc, fbm
from .sdf import Forme, capsule, courbe, tube, union


class Echine:
    """points : ligne de force. rayons : un par point. dos : direction du dos (vecteur, liste de vecteurs, ou fonction points -> vecteurs).
    aplati : largeur / hauteur de la section."""

    def __init__(self, points, rayons, dos=(0, 1, 0), aplati=1.):
        c = courbe(points, 600)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        self.long = float(l[-1])
        n = int(self.long * 2) + 2
        s = np.linspace(0, self.long, n)
        self.s = s
        self.p = np.stack([np.interp(s, l, c[:, k]) for k in range(3)], 1)
        u = np.linspace(0, 1, len(c))
        self.r = np.interp(np.interp(s, l, u), np.linspace(0, 1, len(rayons)), rayons)
        t = np.gradient(self.p, axis=0)
        self.t = t / np.linalg.norm(t, axis=1)[:, None]
        d = dos(self.p) if callable(dos) else np.asarray(dos, float)
        if d.ndim == 1:
            d = np.broadcast_to(d, self.p.shape)
        elif len(d) != n:
            d = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(d)), d[:, k]) for k in range(3)], 1)
        d = d - self.t * (d * self.t).sum(1)[:, None]
        self.d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)
        self.g = np.cross(self.t, self.d)
        self.aplati = aplati
        self.arbre = cKDTree(self.p)

    def forme(self, bosses=0., pas=8.):
        """bosses : renflements réguliers du corps (muscles, anneaux)."""
        r = self.r * (1 + bosses * np.cos(self.s * 2 * np.pi / pas))
        m = r.max() * max(1, self.aplati) + 2

        def f(x, y, z):
            q = np.stack([x, y, z], -1).reshape(-1, 3)
            _, i = self.arbre.query(q, workers=-1)
            v = q - self.p[i]
            a, h = (v * self.g[i]).sum(1) / self.aplati, (v * self.d[i]).sum(1)
            b = (v * self.t[i]).sum(1)
            return (np.sqrt(a * a + h * h + b * b) - r[i]).reshape(np.shape(x)).astype(np.float32)
        return Forme(f, self.p.min(0) - m, self.p.max(0) + m)

    def coord(self, c):
        """(s, angle, distance / rayon). angle : 0 au dos, ±pi au ventre."""
        q = np.c_[c.x, c.y, c.z].astype(float)
        _, i = self.arbre.query(q, workers=-1)
        v = q - self.p[i]
        a, h = (v * self.g[i]).sum(1), (v * self.d[i]).sum(1)
        return self.s[i], np.arctan2(a, h), np.hypot(a, h) / self.r[i]

    def _i(self, s):
        return int(np.clip(np.searchsorted(self.s, s), 0, len(self.s) - 1))

    def rayon(self, s):
        return float(self.r[self._i(s)])

    def point(self, s, angle=0., hors=0.):
        """Point de la surface, `hors` blocs au-dessus de la peau."""
        i = self._i(s)
        return self.p[i] + (self.d[i] * np.cos(angle) + self.g[i] * np.sin(angle) * self.aplati) * (self.r[i] + hors)

    def normale(self, s, angle=0.):
        i = self._i(s)
        return self.d[i] * np.cos(angle) + self.g[i] * np.sin(angle)

    def tangente(self, s):
        return self.t[self._i(s)]

    def pas(self, ecart, debut=0., fin=None):
        return np.arange(debut, self.long if fin is None else fin, ecart)

    def meche(self, s, angle, longueur, base=1.4, couche=.8, vrille=0.):
        """Mèche, épine ou flamme couchée vers la queue. couche : 0 dressée, 1.5 très couchée."""
        n, t = self.normale(s, angle), -self.tangente(s)
        g = np.cross(n, t)
        p = self.point(s, angle, -.6)
        a = p + n * longueur * .5 + t * longueur * couche * .3 + g * vrille * longueur * .15
        b = p + n * longueur * .85 + t * longueur * couche + g * vrille * longueur * .4
        return tube([p, a, b], [base, base * .8, .45])

    def peau(self, ecailles, ventre=None, taille=4., ouverture=.62, plaque=3., bande=None, graine=0):
        """Écailles en quinconce : chacune va du sombre (racine) au clair (pointe). ventre : gamme des plaques ventrales, larges de `plaque`.
        ouverture : demi-angle du ventre, en radians. bande : gamme d'un liseré entre le dos et le ventre."""
        from .patine import GAMMES
        ecailles, ventre, bande = (GAMMES.get(g, g) if isinstance(g, str) else g for g in (ecailles, ventre, bande))

        def f(c):
            s, a, _ = self.coord(c)
            r = np.interp(s, self.s, self.r)
            v = a * r / taille
            rang = np.floor(s / (taille * .75))
            u = s / (taille * .75) - rang
            w = (v + .5 * (rang % 2)) % 1. - .5
            # pointe arrondie : l'écaille du rang précédent déborde au milieu
            t = (1 - u) * .9 + .35 * (1 - 4 * w * w) - .2
            t = t + .30 * fbm(c.x, c.y, c.z, 14, 2, graine) + .16 * (blanc(c.x, c.y, c.z, graine) - .5) - .22 * (np.abs(a) / np.pi - .25)
            g = np.array(ecailles, object)
            o = g[np.clip((t * len(g)).astype(int), 0, len(g) - 1)]
            if ventre is not None:
                m = np.abs(a) > np.pi - ouverture
                h = np.array(ventre, object)
                k = (s / plaque) % 1.
                q = np.clip(((.25 + .85 * k - .25 * (np.abs(a) < np.pi - ouverture * .72)) * len(h)).astype(int), 0, len(h) - 1)
                o = np.where(m, h[q], o)
                if bande is not None:
                    o = np.where((np.abs(a) > np.pi - ouverture - 1.5 / np.maximum(r, 2)) & ~m, bande, o)
            return o
        return f


def patte(hanche, coude, cheville, pied, r=(4., 2.8, 1.9), doigts=4, griffe=4.5, avant=None):
    """Membre musclé avec doigts et griffes. Renvoie (chair, griffes). avant : direction des doigts."""
    h, c, k, p = (np.asarray(q, float) for q in (hanche, coude, cheville, pied))
    v = p - k if avant is None else np.asarray(avant, float)
    v = v / np.linalg.norm(v)
    lat = np.cross(v, [0, 1., 0])
    lat = lat / (np.linalg.norm(lat) + 1e-9)
    chair = [capsule(h, c, r[0], r[1]), capsule((h * .55 + c * .45), (h * .2 + c * .8), r[0] * .95, r[1]), capsule(c, k, r[1] * 1.08, r[2]),
             capsule(k, p, r[2], r[2] * 1.15)]
    serres = []
    for i in range(doigts):
        a = (i / max(doigts - 1, 1) - .5) * 1.9 if i < doigts - 1 or doigts < 4 else np.pi          # le dernier part en arrière
        d = v * np.cos(a) + lat * np.sin(a)
        m = p + d * griffe * .6 + (0, .9, 0)
        chair.append(tube([p, p + d * griffe * .35 + (0, 1.2, 0), m], [r[2] * .8, r[2] * .75, r[2] * .55]))
        serres.append(tube([m, m + d * griffe * .35, m + d * griffe * .62 + (0, -1.7, 0)], [r[2] * .6, r[2] * .45, .5]))
    return union(chair, k=1.6), union(serres)
