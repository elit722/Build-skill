"""Architecture : repère de façade, travées, arcs, toits, tours, escaliers.

Un `Mur` donne un repère local à une façade : u vers la droite (vue de l'extérieur), v vers le haut, d vers l'extérieur.
Les orientations s'écrivent `ext`, `int`, `g`, `dr` : un module dessiné une fois sert sur les quatre côtés.

    m = Mur(b, coin=(-20, 0, 12), face="south", largeur=41)
    m.motif(3, 1, 0, ["ALB", "V V", "V V"], {"V": "glass_pane", "A": "stone_brick_stairs[facing=dr,half=top]", ...})
"""
import re

import numpy as np

from .bruit import blanc
from .build import DROITE, FACES, GAUCHE, OPPOSE

_LOCAL = re.compile(r"=(ext|int|dr|g|u|d)\b")


class Mur:
    """coin : extrémité gauche du mur, vue de l'extérieur, au pied. face : direction de l'extérieur."""

    def __init__(self, b, coin, face, largeur, hauteur=None):
        self.b, self.c, self.face, self.l, self.h = b, tuple(coin), face, largeur, hauteur
        self.n = FACES[face]
        self.dr = GAUCHE[face]                       # la droite de celui qui regarde la façade
        self.t = FACES[self.dr]

    def monde(self, u, v, d=0):
        return (self.c[0] + u * self.t[0] + d * self.n[0], self.c[1] + v, self.c[2] + u * self.t[1] + d * self.n[1])

    def etat(self, e):
        """Traduit facing=ext|int|g|dr et axis=u|d (le long du mur, perpendiculaire)."""
        t = {"ext": self.face, "int": OPPOSE[self.face], "dr": self.dr, "g": OPPOSE[self.dr],
             "u": "x" if self.t[0] else "z", "d": "z" if self.t[0] else "x"}
        return _LOCAL.sub(lambda m: "=" + t[m[1]], e) if isinstance(e, str) else e

    def poser(self, u, v, d, etat, si_vide=False):
        self.b.poser(*self.monde(u, v, d), self.etat(etat), si_vide)

    def boite(self, u0, v0, d0, u1, v1, d1, mat, mode="remplacer"):
        self.b.boite(self.monde(u0, v0, d0), self.monde(u1, v1, d1), self.etat(mat), mode)

    def motif(self, u, v, d, lignes, cles):
        """Dessin en texte, première ligne en haut. Espace : ne touche à rien. '.' : air. cles : {caractère: état}."""
        for j, l in enumerate(lignes):
            for i, c in enumerate(l):
                if c != " ":
                    self.poser(u + i, v + len(lignes) - 1 - j, d, "air" if c == "." else cles[c])

    def travees(self, nombre, module, marge=0):
        """Répartit `nombre` travées sur la largeur et appelle module(mur_de_travée, i). Symétrique par construction."""
        bords = np.linspace(marge, self.l - marge, nombre + 1)
        r = [round(x) if i <= nombre / 2 else None for i, x in enumerate(bords)]
        for i in range(nombre + 1):
            if r[i] is None:
                r[i] = self.l - r[nombre - i]
        for i in range(nombre):
            module(Mur(self.b, self.monde(r[i], 0), self.face, r[i + 1] - r[i], self.h), i)

    # -- éléments -----------------------------------------------------------------------------------------------
    def arc(self, u, v, largeur, hauteur, d0=0, d1=0, forme="plein", remplir="air", cadre=None, saillie=None):
        """Baie à arc. v : pied ; hauteur : totale, arc compris. d0..d1 : profondeur percée. cadre : bloc du contour (saillie : son d)."""
        g = profil_arc(largeur, hauteur, forme)
        for i in range(largeur):
            if g[i] > 0:
                self.boite(u + i, v, d0, u + i, v + g[i] - 1, d1, remplir)
        if cadre:
            s = d1 if saillie is None else saillie
            for i in range(-1, largeur + 1):
                ici = g[i] if 0 <= i < largeur else 0
                vois = max(g[i - 1] if 0 < i <= largeur else 0, g[i + 1] if -1 <= i < largeur - 1 else 0)
                for j in range(ici, max(vois, ici) + 1):
                    if 0 <= i < largeur or j < vois:
                        self.poser(u + i, v + j, s, cadre)

    def fenetre(self, u, v, largeur, hauteur, verre="glass_pane", forme="plat", retrait=1, cadre=None, appui=None, linteau=None, meneau=None):
        """Fenêtre en retrait, avec encadrement, appui saillant et linteau."""
        self.arc(u, v, largeur, hauteur, -retrait, 0, forme, "air", cadre, 0)
        g = profil_arc(largeur, hauteur, forme)
        for i in range(largeur):
            for j in range(g[i]):
                m = meneau and largeur > 2 and i == largeur // 2 and largeur % 2
                self.poser(u + i, v + j, -retrait, meneau if m else verre)
        if appui:
            self.boite(u - 1, v - 1, 1, u + largeur, v - 1, 1, appui)
        if linteau:
            self.boite(u - 1, v + hauteur, 1, u + largeur, v + hauteur, 1, linteau)

    def corniche(self, v, mat, escalier=None, d=1, debord=1):
        """Bandeau saillant sur toute la largeur, avec modénature en escaliers renversés dessous."""
        self.boite(-debord, v, d, self.l - 1 + debord, v, d, mat)
        if escalier:
            self.boite(-debord + 1, v - 1, d, self.l - 2 + debord, v - 1, d, f"{escalier}[facing=int,half=top]")

    def rosace(self, u, v, rayon, verre, pierre, d=0, rayons=12, epaisseur=.95):
        """Rose gothique : anneaux et rayons de pierre, verre entre les deux. verre : bloc ou liste (du centre au bord).
        Tout ce qui se trouve devant (jusqu'à d = 1) est percé."""
        verres = [verre] if isinstance(verre, str) else verre
        for i in range(-rayon - 1, rayon + 2):
            for j in range(-rayon - 1, rayon + 2):
                r, a = np.hypot(i, j), np.arctan2(j, i)
                if r > rayon + .5:
                    continue
                k = a * rayons / (2 * np.pi) + (.5 if r > rayon * .62 else 0)          # rayons décalés d'un anneau à l'autre
                trait = abs(k - round(k)) * 2 * np.pi / rayons * r < epaisseur / 2 and r > rayon * .3
                anneau = r > rayon - .5 or abs(r - rayon * .62) < .42
                e = pierre if trait or anneau else verres[min(int(r / rayon * len(verres)), len(verres) - 1)]
                self.poser(u + i, v + j, d, e)
                for q in range(d + 1, 2):
                    self.poser(u + i, v + j, q, "air")

    def pilier(self, u, hauteur, fut, base=None, chapiteau=None, d=1, v=0):
        self.boite(u, v, d, u, v + hauteur - 1, d, fut)
        if base:
            self.poser(u, v, d, base)
        if chapiteau:
            self.poser(u, v + hauteur - 1, d, chapiteau)

    def contrefort(self, u, hauteur, mat, largeur=2, saillie=4, ressauts=3, chaperon=None, d=1):
        """Contrefort à ressauts : plus épais en bas. chaperon : escalier posé sur chaque ressaut."""
        for s in range(ressauts):
            h, p = round(hauteur * (s + 1) / ressauts), max(1, round(saillie * (ressauts - s) / ressauts))
            q = round(hauteur * s / ressauts)
            self.boite(u, q, d, u + largeur - 1, h - 1, d + p - 1, mat)
            suivant = max(1, round(saillie * (ressauts - s - 1) / ressauts)) if s < ressauts - 1 else 0
            if chaperon:
                self.boite(u, h, d + suivant, u + largeur - 1, h, d + p - 1, f"{chaperon}[facing=int,half=bottom]")


def profil_arc(largeur, hauteur, forme="plein"):
    """Hauteur libre de chaque colonne. Formes : plat, plein (cintre), brise (gothique), surbaisse, outrepasse, accolade (ogee), triangle."""
    x = (np.arange(largeur) + .5) / largeur * 2 - 1             # -1..1
    a = np.abs(x)
    r = largeur / 2
    fleche = {"plat": 0, "plein": r, "brise": r * 1.6, "surbaisse": r * .5, "outrepasse": r * 1.1, "accolade": r * 1.7, "triangle": r}[forme]
    fleche = min(fleche, hauteur)
    if forme == "plat":
        y = np.ones(largeur)
    elif forme == "brise":
        y = np.sqrt(np.maximum(4 - (a + 1) ** 2, 0)) / np.sqrt(3)
    elif forme == "accolade":
        y = np.where(a < .35, .72 + .28 * np.maximum(1 - a / .35, 0) ** 1.5, .72 * np.sqrt(np.maximum(1 - ((a - .35) / .65) ** 2, 0)))
    elif forme == "triangle":
        y = 1 - a
    else:
        y = np.sqrt(1 - a ** 2)
    return np.maximum(np.round(hauteur - fleche + fleche * y), 0).astype(int)


def murs(b, x0, z0, x1, z1, y0, hauteur, mat, epaisseur=1):
    """Quatre murs d'un rectangle. Renvoie {face: Mur}, chaque repère étant à fleur de l'extérieur."""
    e = epaisseur - 1
    for a, c in (((x0, z0), (x1, z0 + e)), ((x0, z1 - e), (x1, z1)), ((x0, z0), (x0 + e, z1)), ((x1 - e, z0), (x1, z1))):
        b.boite((a[0], y0, a[1]), (c[0], y0 + hauteur - 1, c[1]), mat)
    return facades(b, x0, z0, x1, z1, y0, hauteur)


def facades(b, x0, z0, x1, z1, y0, hauteur=None):
    return {"south": Mur(b, (x0, y0, z1), "south", x1 - x0 + 1, hauteur), "north": Mur(b, (x1, y0, z0), "north", x1 - x0 + 1, hauteur),
            "east": Mur(b, (x1, y0, z1), "east", z1 - z0 + 1, hauteur), "west": Mur(b, (x0, y0, z0), "west", z1 - z0 + 1, hauteur)}


# -- toits ----------------------------------------------------------------------------------------------------------

PROFILS = {
    "droit": lambda d, D, p: d * p,
    "chinois": lambda d, D, p: D * p * (.42 * d / D + .58 * (d / D) ** 2.1),              # pente qui s'adoucit vers l'égout
    "bombe": lambda d, D, p: D * p * np.sqrt(np.maximum(1 - (1 - np.minimum(d / D, 1)) ** 2, 0)),
    "mansarde": lambda d, D, p: np.where(d < 3.01, d * 2.6, 3 * 2.6 + (d - 3) * .45 * p),
    "cloche": lambda d, D, p: D * p * (1 - np.cos(np.pi * np.minimum(d / D, 1) ** 1.2)) / 2,
}


def toit(b, x0, z0, x1, z1, y, mat, forme="croupe", pente=1., profil="droit", escalier=None, dalle=None, debord=1, releve=0.,
         plein=False, pignon=None, faitage=None, hauteur_max=None, rive=None):
    """Toit sur un rectangle (murs compris), posé à la hauteur y.

    forme : 'croupe' (4 pans), 'x' ou 'z' (2 pans, faîtage le long de cet axe). profil : voir PROFILS, ou fonction (d, D, pente).
    releve : coins relevés (blocs), pour l'Asie. pignon : matière des murs pignons (2 pans). faitage : bloc de crête.
    escalier et dalle : variantes pour des pentes nettes. rive : bloc du bandeau de rive (2 pans), avec escaliers renversés dessous,
    ce qui détache le toit du mur."""
    f = PROFILS[profil] if isinstance(profil, str) else profil
    X0, Z0, X1, Z1 = x0 - debord, z0 - debord, x1 + debord, z1 + debord
    xs, zs = np.meshgrid(np.arange(X0, X1 + 1), np.arange(Z0, Z1 + 1), indexing="ij")
    dx, dz = np.minimum(xs - X0, X1 - xs), np.minimum(zs - Z0, Z1 - zs)
    d = {"croupe": np.minimum(dx, dz), "x": dz, "z": dx}[forme].astype(float)
    D = max(d.max(), 1)
    h = np.asarray(f(d, D, pente), float)
    if releve:
        coin = np.maximum(0, 1 - np.hypot(dx, dz) / (min(X1 - X0, Z1 - Z0) * .28))
        bord = np.maximum(0, 1 - d / 4)
        h = h + releve * coin ** 1.6 * np.maximum(bord, .35)
    if hauteur_max is not None:
        h = np.minimum(h, hauteur_max)
    H = np.floor(h + 1e-6).astype(int)
    frac = h - H
    G = np.pad(H, 1, mode="edge")
    vois = {"west": G[:-2, 1:-1], "east": G[2:, 1:-1], "north": G[1:-1, :-2], "south": G[1:-1, 2:]}
    bas = np.minimum.reduce(list(vois.values()))
    for (i, j), hh in np.ndenumerate(H):
        x, z = int(xs[i, j]), int(zs[i, j])
        sur_mur = x0 <= x <= x1 and z0 <= z <= z1
        # épaisseur : descend jusqu'au voisin le plus bas, pour ne laisser aucun jour
        pied = min(int(bas[i, j]) + 1, hh) if not plein else 0
        b.boite((x, y + max(pied, 0), z), (x, y + hh, z), mat)
        if pied > 0 and sur_mur and (x in (x0, x1) or z in (z0, z1)):      # le mur monte jusqu'à la sous-face
            b.boite((x, y, z), (x, y + pied - 1, z), pignon or mat, mode="vide")
        monte = [k for k in FACES if vois[k][i, j] > hh]
        baisse = [k for k in FACES if vois[k][i, j] < hh]
        bord_ext = d[i, j] == 0
        if escalier and (baisse or bord_ext) and frac[i, j] < .5:
            k = monte[0] if monte else OPPOSE[baisse[0]] if baisse else None
            if k and not (len(baisse) >= 2 and OPPOSE[baisse[0]] in baisse):
                b.poser(x, y + hh, z, f"{escalier}[facing={k}]")
        elif dalle and frac[i, j] >= .5:
            b.poser(x, y + hh + 1, z, f"{dalle}[type=bottom]", si_vide=True)
        if faitage and h[i, j] >= h.max() - .01:
            b.poser(x, y + hh + 1, z, faitage)
        if pignon and forme in "xz" and sur_mur:
            bout = (x in (x0, x1)) if forme == "x" else (z in (z0, z1))
            if bout and hh > 0:
                b.boite((x, y, z), (x, y + hh - 1, z), pignon, mode="vide")
    if rive:
        from .finition import variante
        er = variante(rive, "stairs", b.v.blocs)
        bord_ = (dx == 0) if forme == "x" else (dz == 0) if forme == "z" else np.zeros_like(dx, bool)
        for i, j in np.argwhere(bord_):
            x, z, hh = int(xs[i, j]), int(zs[i, j]), int(H[i, j])
            k = next((f for f in FACES if vois[f][i, j] > hh), None)
            pied = min(int(bas[i, j]) + 1, hh)
            b.boite((x, y + max(pied, 0), z), (x, y + hh, z), rive)
            if k and er:
                b.poser(x, y + hh, z, f"{er}[facing={k}]")
                b.poser(x, y + max(pied, 0) - 1, z, f"{er}[facing={OPPOSE[k]},half=top]", True)
            else:
                b.poser(x, y + hh + 1, z, rive)
        # sous l'égout : escaliers renversés le long des murs
        if er:
            for f, m in facades(b, x0, z0, x1, z1, y).items():
                if (f in ("north", "south")) == (forme == "x"):
                    for u in range(-debord + 1, m.l + debord - 1):
                        m.poser(u, 0, 1, f"{er}[facing=int,half=top]", True)
    return y + int(H.max())


def lucarne(b, x, y, z, face, largeur=3, hauteur=3, prof=8, mur="white_concrete", poteau="dark_oak_log", toiture="dark_oak_planks", verre="glass_pane",
            volet="spruce_trapdoor"):
    """Lucarne à pignon. (x, y, z) : pied du milieu de la baie, au nu de la façade de la lucarne ; elle s'enfonce de `prof` dans le toit."""
    from .finition import variante
    e = variante(toiture, "stairs", b.v.blocs)
    n = largeur // 2
    m = Mur(b, (x, y, z), face, 1)
    for u in range(-n - 1, n + 2):
        for d in range(0, prof):
            for v in range(hauteur + n + 2):
                toit_ = hauteur + n + 1 - abs(u)
                if v > toit_ or (v == toit_ and False):
                    continue
                if abs(u) <= n and v < toit_ - (1 if abs(u) else 0) and d > 0:
                    m.poser(u, v, -d, "air")
        for v in range(hauteur + n + 1 - abs(u)):
            m.poser(u, v, 0, poteau if abs(u) == n + 1 else mur)
        if abs(u) == n + 1:
            for d in range(1, prof):
                m.boite(u, 0, -d, u, hauteur - 1, -d, mur, "vide")
    for u in range(-n, n + 1):
        for v in range(1, hauteur):
            m.poser(u, v, 0, verre)
    if volet:
        for v in range(1, hauteur):
            for s in (-1, 1):
                m.poser(s * (n + 1), v, 1, f"{volet}[facing=ext,open=true,half=bottom]")
    for d in range(-1, prof):
        for u in range(-n - 2, n + 3):
            v = hauteur + n + 1 - abs(u)
            if u:
                m.poser(u, v, -d, f"{e}[facing={'g' if u > 0 else 'dr'}]", d > 1)
                if d == -1:
                    m.poser(u, v - 1, -d, f"{e}[facing={'dr' if u > 0 else 'g'},half=top]", True)
                elif abs(u) <= n + 1:
                    m.poser(u, v - 1, -d, toiture, True)
            else:
                m.poser(0, v, -d, toiture, d > 1)
                m.poser(0, v + 1, -d, variante(toiture, "slab", b.v.blocs), True)


def dome(b, x, y, z, rayon, mat, hauteur=None, epaisseur=2.2, forme="demi", tambour=0, lanternon=None):
    """Coupole creuse. forme : demi, bulbe (russe, moghol), pointe (persan), surbaisse. Renvoie la hauteur du sommet."""
    from .sdf import revolution
    r, h = rayon, hauteur or {"demi": rayon, "bulbe": rayon * 1.9, "pointe": rayon * 1.45, "surbaisse": rayon * .55}[forme]
    t = np.linspace(0, 1, 40)
    if forme == "bulbe":
        # renflement au tiers, puis pointe concave
        c = np.interp(t, [0, .08, .2, .34, .5, .66, .8, .91, 1], [.84, .95, 1.09, 1.14, 1.0, .68, .33, .12, .03]) * r
    elif forme == "pointe":
        c = r * np.interp(t, [0, .2, .4, .6, .78, .9, 1], [1, 1.02, .97, .80, .53, .28, .03])
    else:
        c = r * np.sqrt(np.maximum(1 - t ** 2, 0))
    profil = ([(0, c[0]), (tambour, c[0])] if tambour else []) + [(tambour + a * h + (1e-6 if tambour else 0), max(q, .7)) for a, q in zip(t, c)]
    f = revolution((x, y, z), profil)
    if r > epaisseur + 1:                              # vide intérieur : même profil, réduit
        k, c0 = (h - epaisseur) / h, min(c[0], r) - epaisseur
        garde = [(tambour + a * h * k + 1e-5, q - epaisseur) for a, q in zip(t, c) if q - epaisseur > .8]
        dedans = [(-2, c0), (tambour, c0), *garde, (garde[-1][0] + 1e-5, .01)]
        f = f - revolution((x, y, z), dedans)
    b.sculpter(f, mat)
    haut = y + round(tambour + h)
    if lanternon:
        for i in range(max(2, rayon // 4)):
            b.poser(x, haut + 1 + i, z, lanternon)
    return haut


def tour(b, x, y, z, rayon, hauteur, mat, epaisseur=1.6, evase=0.):
    """Tour ronde creuse. evase : rayon ajouté au pied (fruit)."""
    from .sdf import revolution
    pr = [(0, rayon + evase), (hauteur * .35, rayon + evase * .25), (hauteur - 1, rayon)] if evase else [(0, rayon), (hauteur - 1, rayon)]
    f = revolution((x, y, z), pr)
    dedans = revolution((x, y - 2, z), [(0, rayon - epaisseur), (hauteur + 4, rayon - epaisseur)])
    b.sculpter(f - dedans, mat)
    return y + hauteur


def fleche(b, x, y, z, rayon, hauteur, mat, cotes=4, galbe=1., pointe=None):
    """Flèche à 4, 8 pans ou ronde (cotes=0). galbe > 1 : profil creusé, plus élancé."""
    for j in range(hauteur + 1):
        r = rayon * (1 - j / hauteur) ** galbe
        n = int(np.ceil(r))
        g = np.mgrid[-n:n + 1, -n:n + 1].reshape(2, -1)
        if cotes == 4:
            m = np.maximum(abs(g[0]), abs(g[1])) <= r + .01
        elif cotes == 8:
            m = np.maximum(np.maximum(abs(g[0]), abs(g[1])), (abs(g[0]) + abs(g[1])) * .7072) <= r + .2
        else:
            m = np.hypot(*g) <= r + .2
        if j < hauteur * .9 and r > 3:                         # creux à l'intérieur
            m &= ~(np.hypot(*g) < r - 2.2)
        b.cellules(x + g[0][m], np.full(m.sum(), y + j), z + g[1][m], mat)
    if pointe:
        for i, e in enumerate(pointe if isinstance(pointe, (list, tuple)) else [pointe]):
            b.poser(x, y + hauteur + 1 + i, z, e)
    return y + hauteur


def creneaux(b, x0, z0, x1, z1, y, mat, plein=2, creux=2, hauteur=2):
    """Parapet crénelé sur le bord d'un rectangle, symétrique."""
    def dent(i, n):
        i = min(i, n - 1 - i)
        return i % (plein + creux) < plein
    for face, m in facades(b, x0, z0, x1, z1, y).items():
        for u in range(m.l):
            m.boite(u, 0, 0, u, hauteur - 1 if dent(u, m.l) else 0, 0, mat)


def creneaux_ronds(b, x, y, z, rayon, mat, dents=10, hauteur=2):
    n = int(rayon) + 1
    for i in range(-n, n + 1):
        for k in range(-n, n + 1):
            r = np.hypot(i, k)
            if rayon - 1.1 < r <= rayon + .2:
                t = (np.arctan2(k, i) / (2 * np.pi) * dents) % 1
                b.boite((x + i, y, z + k), (x + i, y + (hauteur - 1 if t < .55 else 0), z + k), mat)


def volee(b, x, y, z, face, largeur, marches, escalier, dessous=None):
    """Escalier droit qui monte vers `face`. (x, y, z) : première marche, à gauche en montant."""
    dx, dz = FACES[face]
    lx, lz = FACES[DROITE[face]]
    for i in range(marches):
        for k in range(largeur):
            p = (x + dx * i + lx * k, y + i, z + dz * i + lz * k)
            b.poser(*p, f"{escalier}[facing={face}]")
            b.boite((p[0], p[1] + 1, p[2]), (p[0], p[1] + 3, p[2]), "air")
            if dessous and i:
                b.boite((p[0], y, p[2]), (p[0], y + i - 1, p[2]), dessous)
    return x + dx * marches, y + marches, z + dz * marches


def vis(b, x, y, z, rayon, hauteur, dalle, plein, noyau=None):
    """Escalier en colimaçon en dalles. noyau : bloc du poteau central."""
    pas = max(8, round(2 * np.pi * rayon * .62))
    for i in range(hauteur * 2):
        a0, a1 = 2 * np.pi * i / pas, 2 * np.pi * (i + 1.35) / pas
        e = f"{dalle}[type={'top' if i % 2 else 'bottom'}]"
        for a in np.linspace(a0, a1, 6):
            for r in np.arange(1, rayon + .01, .5):
                p = (round(x + r * np.cos(a)), y + i // 2, round(z + r * np.sin(a)))
                if b.nom_en(*p) == "air":
                    b.poser(*p, e)
    if noyau:
        b.boite((x, y, z), (x, y + hauteur, z), noyau)


def etage(b, x0, z0, x1, z1, y, mat, lampes=None, pas=6):
    """Plancher ; lampes : bloc lumineux encastré dessous tous les `pas` blocs."""
    b.boite((x0, y, z0), (x1, y, z1), mat)
    if lampes:
        for x in range(x0 + pas // 2, x1, pas):
            for z in range(z0 + pas // 2, z1, pas):
                b.poser(x, y, z, lampes)


def user(b, remplacements, taux=.15, noms=None, graine=0, bas=None, portee=20.):
    """Usure : remplace une part des blocs visibles, plus fort près du sol (bas = hauteur du pied). remplacements : {bloc: [usés]}."""
    from .bruit import fbm
    for src, dst in remplacements.items():
        i = np.argwhere(b.masque(src))
        if not len(i):
            continue
        x, y, z = (i + b.o).T
        t = fbm(x, y, z, 7, 2, graine) * .9 + blanc(x, y, z, graine) * .35
        s = np.full(len(i), taux, float)
        if bas is not None:
            s = s + .35 * np.clip(1 - (y - bas) / portee, 0, 1)
        m = t > np.quantile(t, 1 - min(taux, .9)) if bas is None else t > .62 - s * 1.3
        c = np.array(dst, object)[(blanc(x, y, z, graine + 3) * len(dst)).astype(int).clip(0, len(dst) - 1)]
        b.a[tuple(i[m].T)] = b.ids(c[m])
