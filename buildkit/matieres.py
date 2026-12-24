"""Matières : un état de bloc (texte) ou une fonction ctx -> tableau d'états. ctx donne x, y, z, nx, ny, nz (normale), d (profondeur).

La texture doit suivre une logique (hauteur, pente, usure, lumière) : ces fonctions sont faites pour ça.
"""
import numpy as np

from .bruit import blanc, fbm


class Ctx:
    """Cellules à remplir. ny proche de 1 = dessus plat, 0 = paroi, -1 = dessous."""
    def __init__(self, x, y, z, d=None, n=None):
        self.x, self.y, self.z = x, y, z
        self.d = np.zeros(len(x), np.float32) if d is None else d
        self.nx, self.ny, self.nz = n if n is not None else (np.zeros(len(x)), np.ones(len(x)), np.zeros(len(x)))

    def sous(self, m):
        return Ctx(self.x[m], self.y[m], self.z[m], self.d[m], (self.nx[m], self.ny[m], self.nz[m]))


def appliquer(mat, ctx):
    """Renvoie un tableau d'objets (états)."""
    if isinstance(mat, str) or mat is None:
        r = np.empty(len(ctx.x), object)
        r[:] = mat or "air"
        return r
    return mat(ctx)


def _choisir(blocs, i, ctx):
    r = np.empty(len(ctx.x), object)
    i = np.clip(i, 0, len(blocs) - 1)
    for k, b in enumerate(blocs):
        m = i == k
        if m.any():
            r[m] = appliquer(b, ctx.sous(m))
    return r


def degrade(blocs, de, a, axe="y", flou=.35, bruit=.0, echelle=10., graine=0):
    """Dégradé de blocs (du premier au dernier) entre deux coordonnées. axe : 'x','y','z' ou fonction ctx -> valeur.
    flou : mélange aux frontières (0 = bandes nettes). bruit : ondulation des frontières, en part du dégradé."""
    def f(c):
        v = axe(c) if callable(axe) else getattr(c, axe)
        t = (v - de) / (a - de)
        if bruit:
            t = t + bruit * fbm(c.x, c.y, c.z, echelle, 2, graine)
        i = t * len(blocs) + flou * (blanc(c.x, c.y, c.z, graine) - .5) * 2
        return _choisir(blocs, np.floor(i).astype(int), c)
    return f


def melange(blocs, echelle=6., graine=0, grain=.25):
    """Taches cohérentes. blocs : {bloc: poids}. grain : part de hasard bloc par bloc (garder sous 0.4)."""
    noms, poids = list(blocs), np.array(list(blocs.values()), float)
    seuils = np.cumsum(poids) / poids.sum()

    def f(c):
        n = fbm(c.x, c.y, c.z, echelle, 2, graine)
        from scipy.special import ndtr
        t = ndtr(n / .30) * (1 - grain) + grain * blanc(c.x, c.y, c.z, graine + 7)
        return _choisir(noms, np.searchsorted(seuils, t), c)
    return f


def par_pente(plat, moyen, raide, dessous=None, seuils=(.8, .5), bruit=.12, graine=0):
    """La pente décide du bloc : plat (herbe), moyen (terre, gravier), raide (roche)."""
    def f(c):
        n = c.ny + bruit * fbm(c.x, c.y, c.z, 6, 2, graine)
        i = np.where(n > seuils[0], 0, np.where(n > seuils[1], 1, np.where(n > -.35, 2, 3)))
        return _choisir([plat, moyen, raide, dessous or raide], i, c)
    return f


def peau(surface, dessous, coeur=None, epaisseur=1., sous=4.):
    """Couches selon la profondeur sous la surface : herbe, puis terre, puis roche."""
    return lambda c: _choisir([surface, dessous, coeur or dessous], np.where(-c.d < epaisseur, 0, np.where(-c.d < sous, 1, 2)), c)


def si(condition, alors, sinon):
    """condition : fonction ctx -> booléens."""
    return lambda c: _choisir([sinon, alors], condition(c).astype(int), c)


def bandes(blocs, hauteurs, axe="y", ondulation=0., echelle=30., graine=0):
    """Strates répétées : roche sédimentaire, assises. hauteurs : épaisseur de chaque bande."""
    fin = np.cumsum(hauteurs)

    def f(c):
        v = getattr(c, axe) + (ondulation * fbm(c.x, 0, c.z, echelle, 2, graine) if ondulation else 0)
        return _choisir(blocs, np.searchsorted(fin, np.mod(v, fin[-1]), "right"), c)
    return f


def ventre_dos(ventre, flanc, dos, bruit=.15, graine=0):
    """Créatures : clair dessous, sombre dessus, d'après la normale de la surface."""
    def f(c):
        n = c.ny + bruit * fbm(c.x, c.y, c.z, 7, 2, graine)
        return _choisir([ventre, flanc, dos], np.where(n < -.35, 0, np.where(n < .45, 1, 2)), c)
    return f


def axe_buche(bloc):
    """Oriente bûches, piliers et os selon la direction dominante de la surface (tronc vertical, branche horizontale)."""
    def f(c):
        a = np.abs(np.stack([c.nx, c.ny, c.nz]))
        i = np.where(a[1] < .55, 1, np.where(a[0] < a[2], 0, 2))
        return _choisir([f"{bloc}[axis={k}]" for k in "xyz"], i, c)
    return f
