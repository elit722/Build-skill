"""Rendu d'images sans le jeu : lancer de rayons sur la grille, avec les vraies formes (escaliers, dalles, barrières...),
ombre du soleil et ombre de contact. Couleurs moyennes des blocs, pas de textures."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw

from .couleurs import couleur
from .versions import forme, lire_etat

P = 1 / 16
_COTE = {"north": (0, 0, 0, 1, 1, .5), "south": (0, 0, .5, 1, 1, 1), "west": (0, 0, 0, .5, 1, 1), "east": (.5, 0, 0, 1, 1, 1)}


def _plaque(face, e):
    return {"north": (0, 0, 0, 1, 1, e), "south": (0, 0, 1 - e, 1, 1, 1), "west": (0, 0, 0, e, 1, 1), "east": (1 - e, 0, 0, 1, 1, 1)}[face]


def _bras(p, l, bas, haut, oui=("true", "low", "tall")):
    a, b = .5 - l / 2, .5 + l / 2
    r = []
    if p.get("north") in oui:
        r.append((a, bas, 0, b, haut, .5))
    if p.get("south") in oui:
        r.append((a, bas, .5, b, haut, 1))
    if p.get("west") in oui:
        r.append((0, bas, a, .5, haut, b))
    if p.get("east") in oui:
        r.append((.5, bas, a, 1, haut, b))
    return r


@lru_cache(None)
def boites(etat):
    """Pavés (x0, y0, z0, x1, y1, z1) d'un état. Un cube plein renvoie un seul pavé unité."""
    nom, p = lire_etat(etat)
    f = forme(nom)
    haut = p.get("half") in ("top", "upper") or p.get("type") == "top"
    if f == "slab":
        return [(0, 0, 0, 1, 1, 1)] if p.get("type") == "double" else [(0, .5, 0, 1, 1, 1) if haut else (0, 0, 0, 1, .5, 1)]
    if f == "stairs":
        b, s = _COTE[p.get("facing", "north")], p.get("shape", "straight")
        y0, y1 = (0, .5) if haut else (.5, 1)
        from .build import DROITE, GAUCHE
        base = (0, 1 - y1, 0, 1, 1 - y0, 1)
        if s == "straight":
            m = [b]
        else:
            c = _COTE[(GAUCHE if s.endswith("left") else DROITE)[p["facing"]]]
            if s.startswith("outer"):
                m = [tuple(max(u, v) for u, v in zip(b[:3], c[:3])) + tuple(min(u, v) for u, v in zip(b[3:], c[3:]))]
            else:
                m = [b, c]
        return [base] + [(x0, y0, z0, x1, y1, z1) for x0, _, z0, x1, _, z1 in m]
    if f == "fence":
        return [(.375, 0, .375, .625, 1, .625)] + _bras(p, 2 * P, 6 * P, 9 * P) + _bras(p, 2 * P, 12 * P, 15 * P)
    if f == "wall":
        return ([(.25, 0, .25, .75, 1, .75)] if p.get("up", "true") == "true" else []) + _bras(p, 6 * P, 0, 1 if "tall" in p.values() else 14 * P)
    if f in ("glass_pane", "stained_glass_pane", "bars") or nom == "iron_bars":
        return [(7 * P, 0, 7 * P, 9 * P, 1, 9 * P)] + _bras(p, 2 * P, 0, 1)
    if f == "fence_gate":
        return [(0, .3, .4375, 1, .95, .5625) if p.get("facing") in ("north", "south") else (.4375, .3, 0, .5625, .95, 1)]
    if f == "trapdoor":
        if p.get("open") == "true":
            return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p["facing"]], 3 * P)]
        return [(0, 13 * P, 0, 1, 1, 1) if haut else (0, 0, 0, 1, 3 * P, 1)]
    if f == "door":
        return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p.get("facing", "north")], 3 * P)]
    if f == "carpet" or nom in ("moss_carpet", "pale_moss_carpet", "leaf_litter", "pink_petals", "wildflowers", "lily_pad"):
        return [(0, 0, 0, 1, P, 1)]
    if nom == "snow":
        return [(0, 0, 0, 1, int(p.get("layers", 1)) / 8, 1)]
    if nom == "ladder" or f == "wall_sign":
        return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p.get("facing", "north")], 2 * P)]
    if nom in ("vine", "glow_lichen"):
        return [_plaque(k, P) for k in _COTE if p.get(k) == "true"] or [(0, 15 * P, 0, 1, 1, 1)]
    if f == "lantern" or nom == "bell":
        y = P if p.get("hanging") == "true" else 0
        return [(5 * P, y, 5 * P, 11 * P, y + 9 * P, 11 * P)] + ([(7 * P, .6, 7 * P, 9 * P, 1, 9 * P)] if y else [])
    if f == "chain" or nom.endswith(("end_rod", "lightning_rod")):
        a = p.get("axis") or {"up": "y", "down": "y", "north": "z", "south": "z"}.get(p.get("facing"), "x" if p.get("facing") else "y")
        return [{"x": (0, .42, .42, 1, .58, .58), "y": (.42, 0, .42, .58, 1, .58), "z": (.42, .42, 0, .58, .58, 1)}[a]]
    if f in ("torch", "candle", "sapling") or nom.startswith("potted") or nom == "flower_pot":
        return [(.4, 0, .4, .6, .65, .6)]
    if f == "button":
        return [(.35, .35, .35, .65, .65, .65)]
    if f == "pressure_plate":
        return [(P, 0, P, 15 * P, P, 15 * P)]
    if f in ("bed",) or nom in ("daylight_detector", "stonecutter"):
        return [(0, .1, 0, 1, .56, 1)]
    if nom in ("campfire", "soul_campfire"):
        return [(0, 0, 0, 1, .44, 1)]
    if nom in ("dirt_path", "grass_path", "farmland"):
        return [(0, 0, 0, 1, 15 * P, 1)]
    if nom == "water":
        return [(0, 0, 0, 1, 14 * P, 1)]
    if nom == "cactus":
        return [(P, 0, P, 15 * P, 1, 15 * P)]
    from .finition import est_plein
    if f == "leaves" or f in ("glass", "stained_glass") or est_plein(nom) or nom in ("ice", "slime_block", "honey_block"):
        return [(0, 0, 0, 1, 1, 1)]
    if f in ("chest", "head", "skull"):
        return [(P, 0, P, 15 * P, 14 * P, 15 * P)]
    from .couleurs import table
    if ":" in nom or table().get(nom, [0, 0, 0, 0])[3] > .9:
        return [(0, 0, 0, 1, 1, 1)]
    return [(.5, 0, .15, .56, .8, .85), (.15, 0, .5, .85, .8, .56)]     # plante en croix


@njit(cache=True)
def _touche(ox, oy, oz, dx, dy, dz, bo, n0, n1, t0):
    """Premier pavé touché dans la cellule : (t, axe)."""
    mt, ma = 1e30, -1
    for q in range(n0, n1):
        tn, tf, ax = -1e30, 1e30, -1
        for k, o, d in ((0, ox, dx), (1, oy, dy), (2, oz, dz)):
            if abs(d) < 1e-12:
                if o < bo[q, k] or o > bo[q, k + 3]:
                    tf = -1e30
                continue
            a, b = (bo[q, k] - o) / d, (bo[q, k + 3] - o) / d
            if a > b:
                a, b = b, a
            if a > tn:
                tn, ax = a, k
            if b < tf:
                tf = b
        if tn <= tf and tf > t0 and tn < mt:
            mt, ma = max(tn, t0), ax
    return mt, ma


@njit(cache=True)
def _rayon(a, saut, deb, bo, verre, ox, oy, oz, dx, dy, dz, tmax):
    """Parcours de la grille. Renvoie t, axe, état, teinte de verre traversée (état ou 0)."""
    X, Y, Z = a.shape
    t0, t1 = 0.0, tmax
    for o, d, m in ((ox, dx, X), (oy, dy, Y), (oz, dz, Z)):
        if abs(d) < 1e-12:
            if o < 0 or o >= m:
                return -1.0, -1, 0, 0
            continue
        u, v = -o / d, (m - o) / d
        if u > v:
            u, v = v, u
        if u > t0:
            t0 = u
        t1 = min(t1, v)
    if t0 >= t1:
        return -1.0, -1, 0, 0
    t, teinte = t0 + 1e-5, 0
    while t < t1:
        px, py, pz = ox + dx * t, oy + dy * t, oz + dz * t
        i, j, k = int(np.floor(px)), int(np.floor(py)), int(np.floor(pz))
        if i < 0 or j < 0 or k < 0 or i >= X or j >= Y or k >= Z:
            return -1.0, -1, 0, teinte
        s = saut[i, j, k]
        if s > 1:                                   # rien à moins de s-1 cellules : on avance d'un coup
            t += (s - 1) * 0.999
            continue
        c = a[i, j, k]
        if c:
            tt, aa = _touche(ox - i, oy - j, oz - k, dx, dy, dz, bo, deb[c], deb[c + 1], t - 1e-4)
            if aa >= 0:
                if verre[c]:
                    if teinte == 0:
                        teinte = c
                else:
                    return tt, aa, c, teinte
        # cellule suivante
        n = 1e30
        for o, d, q in ((ox, dx, i), (oy, dy, j), (oz, dz, k)):
            if d > 1e-12:
                n = min(n, (q + 1 - o) / d)
            elif d < -1e-12:
                n = min(n, (q - o) / d)
        t = max(n, t) + 1e-5
    return -1.0, -1, 0, teinte


@njit(cache=True, parallel=True)
def _image(a, saut, deb, bo, verre, coul, lum, O, D, soleil, fond_h, fond_b, sol, sol_c, terre):
    H, W = O.shape[:2]
    out = np.empty((H, W, 3), np.float32)
    dirs = np.array([[.0, 1., .0], [.8, .5, .3], [-.8, .5, .3], [.3, .5, -.8], [-.3, .5, .8], [.6, .3, -.6], [-.6, .3, .6]])
    for y in prange(H):
        for x in range(W):
            ox, oy, oz = O[y, x]
            dx, dy, dz = D[y, x]
            t, ax, c, v = _rayon(a, saut, deb, bo, verre, ox, oy, oz, dx, dy, dz, 1e6)
            f = min(max(.5 + dy, 0.), 1.)
            r, g, b = [fond_b[q] + (fond_h[q] - fond_b[q]) * f for q in range(3)]
            nx = ny = nz = 0.
            cr = cg = cb = -1.
            if sol >= 0 and dy < -1e-6:                   # le terrain cache ce qui est enterré
                ts = (sol - oy) / dy
                if ts > 0 and (ax < 0 or ts < t - 1e-3):
                    i, k = int(np.floor(ox + dx * ts)), int(np.floor(oz + dz * ts))
                    if i < 0 or k < 0 or i >= terre.shape[0] or k >= terre.shape[1] or terre[i, k]:
                        t, ax, v = ts, -2, 0
            if ax >= 0:
                if ax == 0:
                    nx = -np.sign(dx)
                elif ax == 1:
                    ny = -np.sign(dy)
                else:
                    nz = -np.sign(dz)
                q = 0 if ny > 0 else 2 if ny < 0 else 1
                cr, cg, cb = coul[c, q]
            elif ax == -2:
                ny = 1.
                cr, cg, cb = sol_c
            if cr >= 0:
                px, py, pz = ox + dx * t + nx * 2e-3, oy + dy * t + ny * 2e-3, oz + dz * t + nz * 2e-3
                if ax >= 0 and lum[c] > 0:
                    e = 1.25
                else:
                    ns = nx * soleil[0] + ny * soleil[1] + nz * soleil[2]
                    s = 0.
                    if ns > 0:
                        ta, aa, _, _ = _rayon(a, saut, deb, bo, verre, px, py, pz, soleil[0], soleil[1], soleil[2], 1e6)
                        s = 1. if aa < 0 else 0.
                    amb, n = 0., 0.
                    for q in range(dirs.shape[0]):
                        ux, uy, uz = dirs[q]
                        l = ux * nx + uy * ny + uz * nz
                        if l < 0:
                            ux, uy, uz = ux - 2 * l * nx, uy - 2 * l * ny, uz - 2 * l * nz
                            l = -l
                        l += .1
                        n += l
                        ta, aa, _, _ = _rayon(a, saut, deb, bo, verre, px, py, pz, ux, uy, uz, 14.)
                        amb += l * (1. if aa < 0 or ta < 0 else min(ta / 14., 1.) * .8)
                    e = .16 + .50 * amb / n * (.86 + .14 * ny) + .62 * max(ns, 0.) * s
                if ax >= 0:                         # joint léger entre les blocs, pour lire l'échelle
                    m = 1.
                    for w, p in ((nx, px), (ny, py), (nz, pz)):
                        if w == 0:
                            fr = p - np.floor(p)
                            if fr < .045 or fr > .955:
                                m = .93
                    if t < 220:
                        e *= m
                r, g, b = cr * e, cg * e, cb * e
            if v:
                q = coul[v, 1]
                r, g, b = r * .62 + q[0] * .30, g * .62 + q[1] * .30, b * .62 + q[2] * .30
            out[y, x, 0], out[y, x, 1], out[y, x, 2] = r, g, b
    return out


_LUM = ("glowstone", "sea_lantern", "lantern", "torch", "shroomlight", "froglight", "end_rod", "campfire", "lava", "jack_o_lantern", "beacon",
        "fire", "magma_block", "redstone_lamp", "candle", "copper_bulb", "crying_obsidian")


class Scene:
    def __init__(self, b, sol=True, teinte_sol=(118, 142, 84)):
        from scipy.ndimage import distance_transform_cdt, label
        lo, hi = b.limites()
        self.a = np.ascontiguousarray(b.a[tuple(slice(l, h + 1) for l, h in zip(lo, hi))]).astype(np.int32)
        self.taille = np.array(self.a.shape, float)
        self.sol = float(max(-lo[1] - b.o[1], 0)) if sol else -1.
        # colonnes où l'on voit le terrain : air relié au bord, juste sous le niveau du sol
        n = int(min(max(self.sol, 1), self.a.shape[1]))
        zone, _ = label(np.pad(self.a[:, n - 1] == 0, 1, constant_values=True))
        self.terre = (zone == zone[0, 0])[1:-1, 1:-1]
        d = distance_transform_cdt(np.pad(self.a, 1) == 0, "chessboard")[1:-1, 1:-1, 1:-1]
        i = np.argwhere((self.a != 0) & (d <= 1))
        ext = np.unique(np.concatenate([i[np.lexsort((i[:, k], i[:, m]))][np.r_[0, np.flatnonzero(np.diff(np.sort(i[:, m]))) + 1]]
                                        for k in range(3) for m in range(3) if k != m] + [i[:: max(1, len(i) // 20000)]]), axis=0)
        self.points = np.unique((ext[:, None] + np.array([[n >> k & 1 for k in range(3)] for n in range(8)])).reshape(-1, 3), axis=0).astype(float)
        self.saut = np.minimum(d, 200).astype(np.int32)
        bx = [boites(e) if e not in ("air", "cave_air", "structure_void", "barrier", "light") else [] for e in b.etats]
        self.deb = np.cumsum([0] + [len(x) for x in bx]).astype(np.int64)
        self.bo = np.array([q for x in bx for q in x] or [[0] * 6], float)
        noms = [lire_etat(e)[0] for e in b.etats]
        self.coul = np.array([couleur(n)[:3] for n in noms], np.float64) / 255
        for i, e in enumerate(b.etats):                                   # bûche couchée : bout et écorce changent de face
            if lire_etat(e)[1].get("axis") in ("x", "z"):
                self.coul[i] = self.coul[i, 1]
        self.verre = np.array([forme(n) in ("glass", "stained_glass", "glass_pane", "stained_glass_pane") or n in ("water", "ice")
                               for n in noms], np.int32)
        self.lum = np.array([n.endswith(_LUM) and not n.startswith("unlit") or "lit=true" in e for n, e in zip(noms, b.etats)], np.int32)
        self.sol_c = np.array(teinte_sol, float) / 255

    def vue(self, azimut=35., elevation=25., taille=(1200, 900), zoom=1., cible=None, ortho=False, ouverture=38., silhouette=False, distance=None,
            oeil=None):
        """azimut : 0 = on regarde la face sud, 90 = la face est. oeil=(x, y, z) en cellules pour une vue à hauteur de joueur."""
        W, H = taille
        ss = 2 if W * H <= 1.3e6 else 1
        W, H = W * ss, H * ss
        az, el = np.radians(azimut), np.radians(elevation)
        c = self.taille / 2 if cible is None else np.asarray(cible, float)
        v = np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])
        if oeil is not None:
            oeil = np.asarray(oeil, float)
            v = (oeil - c) / np.linalg.norm(oeil - c)
        d = np.cross([0, 1., 0], v) if abs(v[1]) < .999 else np.array([np.cos(az), 0, -np.sin(az)])
        d /= np.linalg.norm(d)
        h = np.cross(v, d)
        # cadrage sur les blocs réels, pas sur la boîte
        if cible is None and oeil is None:
            q = self.points - c
            for _ in range(2):                             # recentre l'ensemble dans l'image
                qd, qh = q @ d, q @ h
                q = q - d * (qd.max() + qd.min()) / 2 - h * (qh.max() + qh.min()) / 2
            c = c + (self.points - c - q)[0]
        coins = self.points - c
        u, w, p = coins @ d, coins @ h, coins @ v
        tx, ty = (np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2
        if ortho:
            e = max(np.abs(u).max(), np.abs(w).max() * W / H) * 1.04 / zoom
            r = np.linalg.norm(self.taille) + 10
            O = c + v * r + tx[None, :, None] * e * d + ty[:, None, None] * e * H / W * h
            D = np.broadcast_to(-v, O.shape).copy()
        else:
            f = np.tan(np.radians(ouverture) / 2)
            if oeil is None:
                r = distance or max((np.abs(u) / f * H / W + p).max(), (np.abs(w) / f + p).max()) * 1.05 / zoom
                oeil = c + v * r
            D = -v + tx[None, :, None] * f * W / H * d + ty[:, None, None] * f * h
            D /= np.linalg.norm(D, axis=-1, keepdims=True)
            O = np.broadcast_to(oeil, D.shape).copy()
        s = np.array([np.sin(az - .75) * .72, .78, np.cos(az - .75) * .72])
        s /= np.linalg.norm(s)
        coul, sol = self.coul, self.sol
        if silhouette:
            sol = -1.
        im = _image(self.a, self.saut, self.deb, self.bo, self.verre, coul, self.lum, O.astype(np.float64), D.astype(np.float64), s,
                    np.array([.50, .68, .92]), np.array([.86, .91, .96]), sol, self.sol_c, self.terre)
        if silhouette:
            fond = _image(np.zeros((1, 1, 1), np.int32), np.ones((1, 1, 1), np.int32), self.deb, self.bo, self.verre, coul, self.lum,
                          O.astype(np.float64), D.astype(np.float64), s, np.array([.50, .68, .92]), np.array([.86, .91, .96]), -1., self.sol_c, self.terre)
            im = np.where(np.abs(im - fond).max(-1, keepdims=True) > 1e-4, .08, 1.)
            im = np.broadcast_to(im, fond.shape)
        im = np.clip(im, 0, 1)
        if ss > 1:
            im = im.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
        return Image.fromarray((im * 255 + .5).astype(np.uint8))


VUES = {
    "trois_quarts": dict(azimut=35, elevation=22), "arriere": dict(azimut=215, elevation=30), "face": dict(azimut=0, elevation=4),
    "cote": dict(azimut=90, elevation=4), "dessus": dict(azimut=0, elevation=89.9, ortho=True), "joueur": "joueur",
}


def vues(b, dossier, taille=(1100, 825), noms=None, silhouette=True, face=0, coupe=None):
    """Rend les vues de contrôle et une planche. face : azimut de la façade principale (0 = sud).
    coupe : 'x' ou 'z', ajoute une vue de l'intérieur, build tranché en 0 sur cet axe. Renvoie les chemins."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    s, images = Scene(b), {}
    for n in noms or VUES:
        r = VUES[n]
        if r == "joueur":                                  # œil à 1,6 bloc du sol, à une distance où l'on voit l'ensemble sans tout écraser
            az = np.radians(face + 24)
            rayon = np.hypot(s.taille[0], s.taille[2]) / 2 + 6 + s.taille[1] * .35
            c = s.taille / 2
            pied = max(s.sol, 0)
            r = dict(oeil=(c[0] + np.sin(az) * rayon, pied + 1.6, c[2] + np.cos(az) * rayon),
                     cible=(c[0], pied + (s.taille[1] - pied) * .42, c[2]), ouverture=70)
        else:
            r = {**r, "azimut": r["azimut"] + face}
        images[n] = s.vue(taille=taille, **r)
    if silhouette:
        images["silhouette"] = s.vue(azimut=35 + face, elevation=8, taille=taille, silhouette=True)
    if coupe:
        c = b.calque()
        c.etats, c.a = b.etats, b.a.copy()
        k = "xyz".index(coupe)
        c.a[tuple(slice(max(int(-b.o[q]), 0), None) if q == k else slice(None) for q in range(3))] = 0
        images["coupe"] = Scene(c, sol=False).vue(azimut=90 if coupe == "x" else 0, elevation=8, taille=taille)
    chemins = []
    for n, im in images.items():
        chemins.append(dossier / f"{b.nom}_{n}.jpg")
        im.save(chemins[-1], quality=90)
    chemins.append(planche(images, dossier / f"{b.nom}_planche.jpg"))
    return chemins


def planche(images, sortie, colonnes=3, largeur=640):
    n = len(images)
    l0, h0 = next(iter(images.values())).size
    h = round(largeur * h0 / l0)
    lignes = -(-n // colonnes)
    p = Image.new("RGB", (colonnes * largeur, lignes * (h + 22)), (28, 30, 34))
    t = ImageDraw.Draw(p)
    for i, (nom, im) in enumerate(images.items()):
        x, y = i % colonnes * largeur, i // colonnes * (h + 22)
        p.paste(im.resize((largeur, h), Image.LANCZOS), (x, y + 22))
        t.text((x + 8, y + 5), nom.replace("_", " "), fill=(230, 230, 230))
    p.save(sortie, quality=90)
    return Path(sortie)
