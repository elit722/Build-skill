"""Le build : un volume de blocs à coordonnées libres (x est, y haut, z sud), y=0 étant le premier bloc au-dessus du sol."""
from functools import lru_cache

import numpy as np

from .matieres import Ctx, appliquer
from .versions import BlocInconnu, derniere, ecrire_etat, lire_etat, version

FACES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPPOSE = {"north": "south", "south": "north", "west": "east", "east": "west"}
DROITE = {"north": "east", "east": "south", "south": "west", "west": "north"}
GAUCHE = {v: k for k, v in DROITE.items()}


class Build:
    """Build('tour', (-20, 20), (-3, 90), (-20, 20)) : bornes incluses. Le point (0, 0, 0) est le point de collage."""

    def __init__(self, nom, xs, ys, zs, version_mc=None, mods=(), graine=1):
        from .versions import DEFAUT
        self.nom, self.v, self.mods, self.graine = nom, version(version_mc or DEFAUT), list(mods), graine
        self.o = np.array([xs[0], ys[0], zs[0]])
        self.dim = tuple(int(b - a + 1) for a, b in (xs, ys, zs))
        self.a = np.zeros(self.dim, np.uint16)
        self.etats = ["air"]
        self._i = {"air": 0}
        self.entites_bloc = {}
        self.hors = 0                       # blocs demandés hors du volume : contrôlé avant livraison

    # -- palette ------------------------------------------------------------------------------------------------
    def id(self, etat):
        """Numéro de palette. L'état doit exister dans la version visée ou dans une autre (il sera alors remplacé à l'export)."""
        i = self._i.get(etat)
        if i is None:
            complet = _completer(etat, self.v)
            i = self._i.get(complet)
            if i is None:
                i = self._i[complet] = len(self.etats)
                self.etats.append(complet)
            self._i[etat] = i
        return i

    def ids(self, etats):
        u, inv = np.unique(etats.astype(str), return_inverse=True)
        return np.array([self.id(e) for e in u], np.uint16)[inv] if len(u) else np.zeros(0, np.uint16)

    def noms(self):
        return np.array([lire_etat(e)[0] for e in self.etats])

    def masque(self, *noms):
        """Cellules dont le bloc est l'un des noms donnés."""
        return np.isin(self.noms(), noms)[self.a]

    # -- accès direct -------------------------------------------------------------------------------------------
    def dedans(self, x, y, z):
        i = (x - self.o[0], y - self.o[1], z - self.o[2])
        return all(0 <= v < d for v, d in zip(i, self.dim))

    def poser(self, x, y, z, etat, si_vide=False):
        x, y, z = int(x), int(y), int(z)
        if not self.dedans(x, y, z):
            self.hors += 1
            return
        p = (x - self.o[0], y - self.o[1], z - self.o[2])
        if not (si_vide and self.a[p]):
            self.a[p] = self.id(etat)

    def lire(self, x, y, z):
        x, y, z = int(x), int(y), int(z)
        return self.etats[self.a[x - self.o[0], y - self.o[1], z - self.o[2]]] if self.dedans(x, y, z) else "air"

    def nom_en(self, x, y, z):
        return lire_etat(self.lire(x, y, z))[0]

    def boite(self, a, b, mat, mode="remplacer"):
        """Pavé plein, bornes incluses, dans n'importe quel ordre."""
        lo, hi = np.minimum(a, b).astype(int), np.maximum(a, b).astype(int)
        g = np.mgrid[tuple(slice(l, h + 1) for l, h in zip(lo, hi))].reshape(3, -1)
        self.cellules(*g, mat, mode=mode)

    def vide(self, a, b):
        self.boite(a, b, "air")

    def cellules(self, x, y, z, mat, mode="remplacer", d=None, n=None):
        """Remplit une liste de cellules. mode : remplacer, vide (seulement dans l'air), plein (seulement sur un bloc)."""
        i = np.stack([np.asarray(v).astype(int) - self.o[k] for k, v in enumerate(np.broadcast_arrays(x, y, z))])
        ok = np.all((i >= 0) & (i < np.array(self.dim)[:, None]), 0)
        self.hors += int((~ok).sum())
        if mode != "remplacer":
            t = self.a[tuple(i[:, ok])] != 0
            ok[np.flatnonzero(ok)[t if mode == "vide" else ~t]] = False
        if not ok.any():
            return 0
        i = i[:, ok]
        ctx = Ctx(*(i[k] + self.o[k] for k in range(3)), None if d is None else d[ok], None if n is None else tuple(v[ok] for v in n))
        self.a[tuple(i)] = self.id(mat) if isinstance(mat, str) else self.ids(appliquer(mat, ctx))
        return int(ok.sum())

    # -- sculpture ----------------------------------------------------------------------------------------------
    def sculpter(self, forme, mat, mode="remplacer", seuil=-.2, brique=32):
        """Remplit une forme de sdf.py. La matière reçoit la normale et la profondeur.
        seuil : légèrement négatif, pour éviter le bloc isolé au pôle des sphères."""
        lo = np.floor(forme.lo).astype(int) - 1
        hi = np.ceil(forme.hi).astype(int) + 1
        bas, haut = np.maximum(lo, self.o), np.minimum(hi, self.o + self.dim - 1)
        n, coupe = 0, False
        if np.any(bas > haut):
            self.hors += 1
            return 0
        for bx in range(bas[0], haut[0] + 1, brique):
            for by in range(bas[1], haut[1] + 1, brique):
                for bz in range(bas[2], haut[2] + 1, brique):
                    f = [min(b + brique - 1, h) for b, h in zip((bx, by, bz), haut)]
                    # un bloc de marge pour la normale
                    x, y, z = (g.astype(np.float32) for g in np.mgrid[bx - 1:f[0] + 2, by - 1:f[1] + 2, bz - 1:f[2] + 2])
                    d = np.asarray(forme(x, y, z), np.float32)
                    c = d[1:-1, 1:-1, 1:-1]
                    m = c <= seuil
                    if not m.any():
                        continue
                    for k in (0, 1, 2):                          # la forme est-elle vraiment tranchée par un bord du volume ?
                        if forme.lo[k] < self.o[k] - 1 and (bx, by, bz)[k] == self.o[k] and k != 1:
                            coupe = coupe or m.take(0, k).any()
                        if forme.hi[k] > self.o[k] + self.dim[k] and f[k] == self.o[k] + self.dim[k] - 1:
                            coupe = coupe or m.take(-1, k).any()
                    g = [(d[2:, 1:-1, 1:-1] - d[:-2, 1:-1, 1:-1])[m], (d[1:-1, 2:, 1:-1] - d[1:-1, :-2, 1:-1])[m],
                         (d[1:-1, 1:-1, 2:] - d[1:-1, 1:-1, :-2])[m]]
                    l = np.sqrt(sum(v * v for v in g)) + 1e-6
                    n += self.cellules(x[1:-1, 1:-1, 1:-1][m], y[1:-1, 1:-1, 1:-1][m], z[1:-1, 1:-1, 1:-1][m], mat, mode,
                                       c[m], tuple(v / l for v in g))
        # une forme coupée par le bord du volume est presque toujours une erreur de dimensions
        self.hors += int(coupe)
        return n

    def repeindre(self, mat, noms=None, surface=True):
        """Change la matière des blocs déjà posés (texture finale), en calculant la normale de la surface."""
        from scipy.ndimage import distance_transform_edt, gaussian_filter
        plein = self.a != 0
        m = plein if noms is None else self.masque(*([noms] if isinstance(noms, str) else noms))
        if surface:
            p = np.pad(plein, 1)
            cache = p[2:, 1:-1, 1:-1] & p[:-2, 1:-1, 1:-1] & p[1:-1, 2:, 1:-1] & p[1:-1, :-2, 1:-1] & p[1:-1, 1:-1, 2:] & p[1:-1, 1:-1, :-2]
            m = m & ~cache
        flou = gaussian_filter(np.pad(plein.astype(np.float32), 2), 1.2)
        g = [-v[2:-2, 2:-2, 2:-2][m] for v in np.gradient(flou)]
        l = np.sqrt(sum(v * v for v in g)) + 1e-6
        d = -distance_transform_edt(np.pad(plein, 1))[1:-1, 1:-1, 1:-1][m] + 1 if not surface else np.zeros(int(m.sum()))
        i = np.argwhere(m).T
        return self.cellules(*(i[k] + self.o[k] for k in range(3)), mat, d=d, n=tuple(v / l for v in g))

    def hauteur(self, x, z, defaut=None):
        """y du bloc le plus haut de la colonne."""
        c = np.flatnonzero(self.a[int(x) - self.o[0], :, int(z) - self.o[2]]) if self.dedans(x, self.o[1], z) else []
        return int(c[-1] + self.o[1]) if len(c) else defaut

    # -- assemblage ---------------------------------------------------------------------------------------------
    def coller(self, autre, x=0, y=0, z=0, tour=0, miroir=None, mode="remplacer"):
        """Colle un autre build (son air n'efface rien). tour : quarts de tour horaires vus du dessus ; miroir : 'x' ou 'z'."""
        a, o = autre.a, autre.o.copy()
        table = list(autre.etats)
        if miroir:
            k = {"x": 0, "z": 2}[miroir]
            a = np.flip(a, k)
            o[k] = -(o[k] + a.shape[k] - 1)
            table = [refleter(e, miroir) for e in table]
        for _ in range(tour % 4):                       # (x, z) -> (-z, x)
            a = np.flip(a.transpose(2, 1, 0), 0)
            o = np.array([-(o[2] + a.shape[0] - 1), o[1], o[0]])
            table = [tourner(e) for e in table]
        trad = np.array([self.id(e) for e in table], np.uint16)
        i = np.argwhere(a != 0)
        p = i + o + (x, y, z) - self.o
        ok = np.all((p >= 0) & (p < self.dim), 1)
        self.hors += int((~ok).sum())
        i, p = i[ok], p[ok]
        if mode == "vide":
            libre = self.a[tuple(p.T)] == 0
            i, p = i[libre], p[libre]
        self.a[tuple(p.T)] = trad[a[tuple(i.T)]]

    def calque(self, nom=None):
        """Build vide de mêmes bornes, pour préparer une partie à part."""
        s = [(int(o), int(o + d - 1)) for o, d in zip(self.o, self.dim)]
        return Build(nom or self.nom, *s, version_mc=self.v.nom, mods=self.mods, graine=self.graine)

    def symetriser(self, axe="x", garder="+"):
        """Recopie une moitié sur l'autre, autour de 0. garder : moitié conservée ('+' ou '-')."""
        k = {"x": 0, "z": 2}[axe]
        c = self.calque()
        i = np.argwhere(self.a != 0)
        co = i[:, k] + self.o[k]
        i = i[co >= 0 if garder == "+" else co <= 0]
        c.etats, c._i = list(self.etats), dict(self._i)
        c.a[tuple(i.T)] = self.a[tuple(i.T)]
        self.a[:] = c.a
        self.coller(c, miroir=axe, mode="vide")

    # -- bilan --------------------------------------------------------------------------------------------------
    def limites(self):
        i = np.argwhere(self.a != 0)
        if not len(i):
            raise ValueError("le build est vide")
        return i.min(0), i.max(0)

    def compter(self):
        n = np.bincount(self.a.ravel(), minlength=len(self.etats))
        t = {}
        for e, c in zip(self.etats, n):
            if c and e != "air":
                t[lire_etat(e)[0]] = t.get(lire_etat(e)[0], 0) + int(c)
        return dict(sorted(t.items(), key=lambda kv: -kv[1]))


@lru_cache(None)
def _completer(etat, v):
    try:
        return v.verifier(etat)
    except BlocInconnu as e:
        for autre in (derniere(), version("1.21"), version("1.16.5"), version("1.13")):
            try:
                complet = autre.verifier(etat)
                v.convertir(complet)                    # lève BlocInconnu s'il n'y a pas d'équivalent
                return complet
            except BlocInconnu:
                pass
        raise e


@lru_cache(None)
def tourner(etat, n=1):
    """Quart de tour horaire vu du dessus."""
    nom, p = lire_etat(etat)
    for _ in range(n % 4):
        q = {}
        for k, v in p.items():
            if k == "facing":
                v = DROITE.get(v, v)
            elif k == "axis":
                v = {"x": "z", "z": "x"}.get(v, v)
            elif k == "rotation":
                v = str((int(v) + 4) % 16)
            elif k == "shape" and "rail" in nom:
                v = {"north_south": "east_west", "east_west": "north_south", "ascending_north": "ascending_east",
                     "ascending_east": "ascending_south", "ascending_south": "ascending_west", "ascending_west": "ascending_north",
                     "south_east": "south_west", "south_west": "north_west", "north_west": "north_east", "north_east": "south_east"}[v]
            q[DROITE.get(k, k)] = v
        p = q
    return ecrire_etat(nom, p)


@lru_cache(None)
def refleter(etat, axe):
    """Symétrique par rapport à x=0 (axe 'x') ou z=0 (axe 'z')."""
    nom, p = lire_etat(etat)
    ech = {"east": "west", "west": "east"} if axe == "x" else {"north": "south", "south": "north"}
    q = {}
    for k, v in p.items():
        if k == "facing":
            v = ech.get(v, v)
        elif k == "shape" and "rail" not in nom:
            v = v.replace("left", "?").replace("right", "left").replace("?", "right")
        elif k == "hinge":
            v = {"left": "right", "right": "left"}[v]
        elif k == "rotation":
            v = str((-int(v)) % 16 if axe == "x" else (8 - int(v)) % 16)
        elif k == "type" and v in ("left", "right"):
            v = {"left": "right", "right": "left"}[v]
        q[ech.get(k, k)] = v
    return ecrire_etat(nom, q)
