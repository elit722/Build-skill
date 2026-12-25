"""Assets naturels et fantastiques : arbres, champignons, cristaux, coraux, roches, fossiles, grandes plantes.

    b = asset("banian", 48, "feerie", graine=3)          # un Build, pied en (0, 0, 0), racines sous le sol

Ligne de commande : python -m buildkit asset banian 48 --theme feerie --nombre 3. Packs par catégorie : packs.py.

Une famille est une fonction (b, H, th, rng, g). Un thème donne les gammes de chaque rôle ; il se copie et se modifie librement."""
import inspect
from difflib import get_close_matches

import numpy as np

from .bruit import blanc, fbm
from .build import Build
from .chantier import STYLES
from .gammes import gamme
from .toile import Toile

TAU = 2 * np.pi
FAMILLES, _ENCOMBREMENT = {}, {}


def _verre(*c):
    return [f"{k}_stained_glass" for k in c]


# rôles : bois, feuille, lueur, fil (ce qui pend), chapeau, taches, lamelle, pied, verre, coeur, corail, pointe, roche, veine, mousse, os, petale, herbe
_BASE = dict(
    bois=["dark_oak_wood", "spruce_wood", "dark_oak_planks", "spruce_wood", "stripped_dark_oak_wood", "brown_terracotta", "spruce_planks"],
    feuille=["dark_oak_leaves", "spruce_leaves", "oak_leaves", "jungle_leaves", "azalea_leaves"], lueur="shroomlight", fil=["brown_stained_glass_pane"],
    chapeau=["red_nether_bricks", "red_concrete", "red_wool", "red_mushroom_block", "red_wool"], taches=["bone_block", "white_wool", "mushroom_stem"],
    lamelle=["white_terracotta", "bone_block", "stripped_birch_wood"], pied=["packed_mud", "white_terracotta", "bone_block", "calcite", "smooth_quartz"],
    verre=_verre("green", "cyan", "lime", "yellow", "white"), coeur=["emerald_block", "verdant_froglight"], corail=["red_nether_bricks", "red_concrete", "red_terracotta", "orange_concrete", "orange_wool", "honeycomb_block"],
    pointe=["honeycomb_block", "ochre_froglight", "yellow_wool"], roche=["blackstone", "cobbled_deepslate", "tuff", "stone", "andesite", "stone"],
    veine=["magma_block", "shroomlight", "orange_concrete"], mousse=["moss_block", "green_terracotta", "lime_terracotta", "moss_block"],
    os=["dripstone_block", "white_terracotta", "bone_block", "calcite", "smooth_quartz"], petale=["magenta_concrete", "magenta_wool", "pink_wool", "white_wool"], herbe=["short_grass", "fern"], brindille="dark_oak_fence")
_BASE["roche"] = ["blackstone", "deepslate", "cobbled_deepslate", "tuff", "stone", "granite", "andesite", "stone"]


def theme(**roles):
    """Thème complet à partir de quelques rôles ; les autres viennent du thème forêt."""
    return {**_BASE, **roles}


THEMES = {
    "foret": theme(),
    "automne": theme(feuille=gamme(["#5a1a10", "#a03018", "#d87018", "#e8a820"], 8), bois=["dark_oak_wood", "spruce_wood", "dark_oak_planks", "mangrove_wood", "oak_wood"], lueur="ochre_froglight",
                     fil=["orange_stained_glass_pane"], chapeau=gamme(["#4a2414", "#a05020", "#d89040"], 7), petale=gamme(["#a03018", "#f0a020", "#f8d860"], 5), verre=_verre("red", "orange", "yellow", "white"),
                     coeur=["raw_gold_block", "ochre_froglight"]),
    "cerisier": theme(brindille="cherry_fence", feuille=["pink_concrete", "pink_wool", "cherry_leaves", "cherry_leaves", "pink_wool", "cherry_leaves"], bois=["cherry_wood", "black_terracotta", "cherry_wood", "gray_terracotta", "purple_terracotta"],
                      lueur="pearlescent_froglight", fil=["pink_stained_glass_pane"], chapeau=gamme(["#8a2a5a", "#e080a8", "#f8d0e0"], 6), verre=_verre("purple", "magenta", "pink", "white"),
                      coeur=["amethyst_block", "pearlescent_froglight"], corail=gamme(["#4a1434", "#b04078", "#e890b0", "#f8d8e4"], 8), pointe=["pearlescent_froglight", "white_wool", "pink_wool"]),
    "feerie": theme(brindille="warped_fence", feuille=["cyan_terracotta", "dark_prismarine", "warped_planks", "warped_wart_block", "warped_wart_block", "cyan_wool", "prismarine_bricks"],
                    bois=["black_terracotta", "gray_terracotta", "crimson_hyphae", "purple_terracotta", "warped_hyphae", "cyan_terracotta"], lueur="ochre_froglight", fil=["cyan_stained_glass_pane", "light_blue_stained_glass_pane"],
                    chapeau=["warped_planks", "warped_wart_block", "cyan_concrete", "cyan_wool", "light_blue_concrete"], taches=["pearlescent_froglight", "verdant_froglight"], lamelle=["light_blue_terracotta", "white_terracotta", "pearlescent_froglight"],
                    pied=["gray_terracotta", "light_gray_terracotta", "calcite", "bone_block"], verre=_verre("blue", "light_blue", "cyan", "white"), coeur=["sea_lantern", "prismarine_bricks"], corail=["black_concrete", "blue_concrete", "purple_concrete", "cyan_concrete", "cyan_wool", "prismarine_bricks"],
                    pointe=["prismarine_bricks", "verdant_froglight", "light_blue_wool", "sea_lantern"], roche=["black_concrete", "blackstone", "deepslate", "cyan_terracotta", "dark_prismarine", "warped_wart_block", "prismarine"],
                    veine=["sea_lantern", "verdant_froglight", "cyan_wool"], mousse=["dark_prismarine", "warped_wart_block", "prismarine", "prismarine_bricks"], petale=["cyan_concrete", "light_blue_concrete", "light_blue_wool", "white_wool"], herbe=["warped_roots", "nether_sprouts"]),
    "crepuscule": theme(brindille="crimson_fence", feuille=["blue_concrete", "purple_concrete", "purple_concrete", "purple_wool", "purple_wool", "amethyst_block", "magenta_wool"],
                        bois=["black_terracotta", "crimson_hyphae", "purple_terracotta", "gray_terracotta", "blue_terracotta"], lueur="pearlescent_froglight", fil=["purple_stained_glass_pane", "magenta_stained_glass_pane"],
                        chapeau=["purple_concrete", "purple_wool", "magenta_concrete", "magenta_wool", "pink_wool"], taches=["pearlescent_froglight", "white_wool"], lamelle=["magenta_terracotta", "pink_terracotta", "pearlescent_froglight"],
                        verre=_verre("blue", "purple", "magenta", "pink", "white"), coeur=["amethyst_block", "pearlescent_froglight"],
                        corail=["black_concrete", "blue_concrete", "purple_concrete", "purple_concrete", "purple_wool", "magenta_concrete", "magenta_wool"], pointe=["magenta_stained_glass", "pink_wool", "orange_stained_glass", "ochre_froglight", "cherry_planks", "honeycomb_block", "pearlescent_froglight", "raw_gold_block", "bone_block", "lime_stained_glass"],
                        roche=["black_concrete", "blackstone", "obsidian", "blue_terracotta", "purple_terracotta", "amethyst_block"], veine=["pearlescent_froglight", "magenta_wool", "amethyst_block"], mousse=["purple_concrete", "purple_wool", "magenta_terracotta"],
                        petale=["purple_wool", "magenta_wool", "pink_wool", "white_wool"], herbe=["crimson_roots"]),
    "braise": theme(brindille="nether_brick_fence", feuille=gamme(["#2a0a0a", "#7a1414", "#c02a20"], 6), bois=["black_concrete", "blackstone", "basalt", "polished_basalt", "gray_terracotta"], fil=["red_stained_glass_pane", "orange_stained_glass_pane"],
                    lamelle=["magma_block", "shroomlight"], verre=_verre("black", "red", "orange", "yellow"), coeur=["magma_block", "shroomlight"], roche=["black_concrete", "blackstone", "polished_blackstone", "smooth_basalt", "basalt", "tuff"], mousse=["black_wool", "gray_wool"],
                    herbe=["crimson_roots"]),
    "fauve": theme(brindille="mangrove_fence", feuille=["green_terracotta", "lime_terracotta", "yellow_terracotta", "end_stone_bricks", "end_stone"], bois=["black_terracotta", "brown_terracotta", "purple_terracotta", "orange_terracotta"], lueur="ochre_froglight",
                   fil=["yellow_stained_glass_pane"], roche=["blue_terracotta", "purple_terracotta", "brown_terracotta", "red_terracotta", "orange_terracotta", "acacia_planks"], mousse=["end_stone", "end_stone_bricks", "lime_terracotta", "lime_stained_glass"],
                   chapeau=["cyan_terracotta", "warped_planks", "warped_wart_block", "cyan_concrete"], herbe=["dead_bush"], verre=_verre("purple", "orange", "yellow", "lime"), coeur=["honeycomb_block", "ochre_froglight"]),
    "givre": theme(brindille="birch_fence", feuille=["cyan_terracotta", "light_blue_terracotta", "light_blue_concrete", "light_blue_wool", "white_wool", "snow_block"], bois=["gray_terracotta", "light_gray_terracotta", "calcite", "white_concrete"],
                   lueur="sea_lantern", fil=["light_blue_stained_glass_pane", "white_stained_glass_pane"], chapeau=["light_blue_terracotta", "light_blue_concrete", "light_blue_wool", "white_wool"], verre=_verre("blue", "light_blue", "light_blue", "white"),
                   coeur=["blue_ice", "sea_lantern"], corail=["blue_concrete", "blue_ice", "light_blue_concrete", "packed_ice", "light_blue_wool", "snow_block"], pointe=["snow_block", "white_wool", "sea_lantern"],
                   roche=["deepslate", "tuff", "andesite", "diorite", "calcite", "snow_block"], mousse=["snow_block", "white_wool"], veine=["blue_ice", "sea_lantern"], petale=["light_blue_wool", "white_wool", "snow_block"]),
}


THEMES.update({
    "prisme": {**THEMES["crepuscule"], "verre": [f"{c}_stained_glass" for c in ("purple", "red", "orange", "yellow", "lime", "light_blue", "white")], "coeur": ["ochre_froglight", "honeycomb_block", "pearlescent_froglight"]},
    "ambre": {**THEMES["braise"], "corail": ["brown_terracotta", "orange_terracotta", "yellow_terracotta", "honeycomb_block", "yellow_wool"], "pointe": ["bone_block", "ochre_froglight", "white_wool"]},
    "pale": {**THEMES["givre"], "feuille": ["light_gray_terracotta", "white_terracotta", "bone_block", "white_wool"], "verre": _verre("gray", "light_gray", "orange", "white"), "coeur": ["honeycomb_block", "ochre_froglight"], "lueur": "ochre_froglight",
             "fil": ["white_stained_glass_pane", "light_gray_stained_glass_pane"], "mousse": ["light_gray_wool", "white_wool", "light_gray_terracotta"], "chapeau": ["light_gray_terracotta", "white_terracotta", "white_wool"], "petale": ["orange_wool", "white_wool", "white_wool"],
             "roche": ["cobbled_deepslate", "tuff", "stone", "andesite", "diorite", "calcite"], "veine": ["honeycomb_block", "ochre_froglight"]},
    "savane": {**THEMES["fauve"], "feuille": ["black_terracotta", "brown_terracotta", "green_terracotta", "green_terracotta", "green_terracotta", "lime_terracotta", "moss_block"], "bois": ["black_terracotta", "black_concrete", "brown_terracotta", "gray_terracotta"],
               "brindille": "dark_oak_fence"},
    "abysse": {**THEMES["feerie"], "feuille": ["blue_terracotta", "blue_concrete", "blue_wool", "cyan_terracotta", "light_blue_terracotta", "light_blue_wool"], "bois": ["black_terracotta", "blue_terracotta", "black_concrete", "gray_terracotta", "purple_terracotta"],
               "fil": ["orange_stained_glass_pane", "yellow_stained_glass_pane", "chain"], "lueur": "shroomlight"},
})


def famille(largeur, bas=5, marge=6, tenue="bloc", haut=1.18):
    """largeur : demi-emprise en part de la hauteur ; haut : hauteur réservée. tenue : ce qu'on garde au nettoyage, "bloc" (le plus gros
    morceau), "sol" (tout ce qui touche le sol) ou "libre" (les pièces flottantes sont voulues)."""
    def d(f):
        FAMILLES[f.__name__], _ENCOMBREMENT[f.__name__] = f, (largeur, bas, marge, tenue, haut)
        return f
    return d


def choisir(table, nom, quoi):
    """Valeur d'une table par son nom ; sinon, une erreur qui propose les noms proches."""
    if nom not in table:
        proches = get_close_matches(str(nom), list(table), 4, .5)
        raise ValueError(f"{quoi} : « {nom} » n'existe pas." + (f" Proches : {', '.join(proches)}." if proches else "") + " Liste complète : python -m buildkit familles")
    return table[nom]


def asset(nom, hauteur, th="foret", graine=0, version_mc=None, **options):
    """Construit un asset, le nettoie et le rogne. th : nom de thème ou de style, ou dictionnaire de rôles. options : réglages propres à la famille."""
    from .finition import finir, nettoyer, purger
    f = choisir(FAMILLES, nom, "Famille")
    l, bas, marge, tenue, haut = _ENCOMBREMENT[nom]
    th = choisir(THEMES, th, "Thème ou style") if isinstance(th, str) else th
    R = int(hauteur * l + marge)
    b = Build(f"{nom}_{hauteur}", (-R, R), (-bas, int(hauteur * haut) + 8), (-R, R), version_mc, graine=graine)
    f(b, float(hauteur), th, np.random.default_rng((graine * 7919 + hauteur * 31 + sum(map(ord, nom))) & 0xFFFFFFFF), graine, **options)
    if tenue == "bloc":
        _seul_tenant(b)
    elif tenue == "sol":
        from .chantier import tenir
        tenir(b)
    else:
        nettoyer(b, 5)
    if tenue != "bloc":
        purger(b)
    a = b.a != 0
    b.hors += int(sum(f.sum() for f in (a[0], a[-1], a[:, :, 0], a[:, :, -1], a[:, -1])))       # une forme qui touche le bord y est coupée
    finir(b, miettes=0)
    return rogner(b)


def rogner(b):
    lo, hi = b.limites()
    r = b.calque()
    r.etats, r._i, r.o = list(b.etats), dict(b._i), np.array(b.o) + lo
    r.a = b.a[tuple(slice(l, h + 1) for l, h in zip(lo, hi))].copy()
    r.dim, r.hors = r.a.shape, b.hors
    return r


def _seul_tenant(b):
    """Garde les morceaux reliés au plus gros par une face, une arête ou un coin."""
    from .finition import composantes
    l, n = composantes(b)
    if len(n) > 1:
        b.a[(l != 0) & (l != 1 + int(np.argmax(n)))] = 0


# -- outils -------------------------------------------------------------------------------------------------------------

def _dir(a, monte=0.):
    v = np.array([np.cos(a), monte, np.sin(a)])
    return v / np.linalg.norm(v)


def _racines(T, r, n, rng, long=3.2, prof=3.):
    for i in range(n):
        a = TAU * (i + rng.uniform(-.3, .3)) / n
        d, l = _dir(a), r * rng.uniform(.65, 1.15) * long
        lat = _dir(a + np.pi / 2) * l * rng.uniform(-.25, .25)
        T.trait([(0, r * 2.1, 0) + d * r * .35, d * l * .38 + (0, r * .75, 0), d * l * .75 + lat + (0, .4, 0), d * l * 1.08 + lat * 1.5 + (0, -prof, 0)], [r * .55, r * .46, r * .3 + .3, .6], t=(.12, 0), k=r * .4)


def _branche(T, p, d, l, r, rng, monte=.3, noue=.18, r1=None, t=(.4, 1.)):
    """Branche sinueuse ; renvoie ses points."""
    d = np.asarray(d, float)
    lat = np.cross(d, (0, 1., 0))
    lat /= np.linalg.norm(lat) + 1e-9
    s1, s2 = rng.uniform(-noue, noue, 2) * l
    pts = [p, p + d * l * .35 + lat * s1 - (0, monte * l * .08, 0), p + d * l * .7 + lat * s2 + (0, monte * l * .35, 0), p + d * l + (0, monte * l, 0)]
    return T.trait(pts, [r, r * .8, r * .6, r1 or max(r * .42, .55)], t=t, k=min(r * .5, 2.))


def _ramifier(T, p, d, l, r, n, rng, monte=.35, ouverture=.75, bouts=None, raccourci=.68, fils=(2, 4)):
    """Ramification récursive ; renvoie les bouts [(point, direction, longueur)]."""
    bouts = [] if bouts is None else bouts
    c = _branche(T, p, d, l, r, rng, monte * rng.uniform(.6, 1.3))
    f = c[-1] - c[-3]
    f = f / (np.linalg.norm(f) + 1e-9)
    if n == 0:
        bouts.append((c[-1], f, l))
        return bouts
    m, a0 = int(rng.integers(fils[0], fils[1])), rng.uniform(0, TAU)
    u = np.cross(f, (.3, 1, .2))
    u /= np.linalg.norm(u)
    w = np.cross(f, u)
    for i in range(m):
        a = a0 + TAU * i / m + rng.uniform(-.4, .4)
        e = f + ouverture * rng.uniform(.7, 1.2) * (np.cos(a) * u + np.sin(a) * w)
        e[1] = max(e[1], -.15)
        _ramifier(T, c[-1] - f * .5, e / np.linalg.norm(e), l * raccourci * rng.uniform(.8, 1.2), max(r * .62, .6), n - 1, rng, monte, ouverture, bouts, raccourci, fils)
    if n >= 1 and rng.random() < .8:
        k = len(c) * 6 // 10
        a = rng.uniform(0, TAU)
        e = f * .4 + np.cos(a) * u + np.sin(a) * w
        e[1] = max(e[1], .05)
        _ramifier(T, c[k], e / np.linalg.norm(e), l * .6, max(r * .5, .55), max(n - 2, 0), rng, monte, ouverture, bouts, raccourci, fils)
    return bouts


def _ecorce(T, b, th, g, H, lueurs=(), mousse=.18):
    T.deformer(.9, 3.2, g, etire=5.)
    T.peindre(th["bois"], lambda c: .42 + .42 * c.bruit(3., 1, 6.) + .22 * c.ny + .18 * np.clip(c.y / H, 0, 1), graine=g, lueurs=[
        (th["mousse"][0], mousse, lambda c: (c.ny > .35) & (c.bruit(5, 9) > 0) & (c.y < H * .6)), *lueurs])


def _brindilles(b, bouts, th, rng, long, par_bout=2):
    """Prolonge les branches par des barrières, plus fines que des blocs, qui montent en zigzag."""
    q = b.id(th["brindille"])
    for c, f, l in bouts:
        for _ in range(par_bout):
            p = np.round(c - b.o).astype(int)
            d = f + rng.uniform(-.7, .7, 3) + (0, .45, 0)
            for _ in range(int(long * rng.uniform(.5, 1.2))):
                k = int(rng.choice(3, p=np.abs(d) / np.abs(d).sum()))
                p[k] += 1 if d[k] > 0 else -1
                if not (0 <= p).all() or not (p < b.dim).all():
                    break
                if b.a[tuple(p)] == 0:
                    b.a[tuple(p)] = q


def _feuillage(F, th, g, contraste=1., lueur=.006, force=1.1, mode="vide", gam=None):
    F.deformer(1.3, 4.5, g + 5)
    F.effilocher(force, g + 6)
    F.peindre(gam or th["feuille"], lambda c: .40 + contraste * (.24 * c.ny + .34 * (c.t - .5)) + .30 * c.bruit(7, 2), grain=1.3, mode=mode, graine=g,
              lueurs=[(th["lueur"], lueur, lambda c: c.ny < .2)] if lueur else ())


def fils(b, n, longueur, blocs, bout=None, rng=None, sous=None, ecart=2, y_min=3, serre=0.):
    """Fils qui pendent sous les masses (lianes, lichens, guirlandes lumineuses). sous : noms des blocs auxquels s'accrocher."""
    rng = rng or np.random.default_rng(1)
    dessous = (b.a[:, 1:] != 0) & (b.a[:, :-1] == 0)
    if sous is not None:
        dessous &= np.isin(b.noms(), [s.split("[")[0] for s in sous])[b.a[:, 1:]]
    dessous[:, :max(0, int(y_min - b.o[1]))] = False
    i = np.argwhere(dessous)
    if not len(i):
        return 0
    x, y, z = (i + b.o).T
    poids = np.exp(serre * 4 * fbm(x, 0, z, 7, 2, 77))
    i = i[rng.choice(len(i), min(len(i), n * 6), replace=False, p=poids / poids.sum())]
    pris, fait, ids = set(), 0, [b.id(q) for q in blocs]
    for a, h, c in i:
        if any((a + u, c + v) in pris for u in range(1 - ecart, ecart) for v in range(1 - ecart, ecart)):
            continue
        l = int(rng.uniform(.35, 1.) * longueur) + 1
        libre = b.a[a, max(h - l - 2, 0):h + 1, c][::-1]
        l = min(l, int(np.argmax(libre != 0)) - 1 if libre.any() else len(libre) - 1)
        if l < 2:
            continue
        q = ids[int(rng.integers(len(ids)))]
        b.a[a, h - l + 1:h + 1, c] = q
        if bout and rng.random() < .75:
            b.a[a, h - l, c] = b.id(bout)
        pris.add((a, c))
        fait += 1
        if fait >= n:
            break
    return fait


# -- arbres -------------------------------------------------------------------------------------------------------------

@famille(.30, 6)
def sequoia(b, H, th, rng, g, base=.24, large=.215):
    """Conifère géant : étages de branches retombantes séparés par du vide, cime irrégulière."""
    T, F, r = Toile(b), Toile(b), max(H * .034, 1.1)
    pen = rng.uniform(-.035, .035, 2) * H
    axe = T.trait([(0, -4, 0), (0, H * .3, 0), (pen[0] * .5, H * .65, pen[1] * .5), (pen[0], H, pen[1])], [r * 1.35, r, r * .72, .6], k=1)
    _racines(T, r, int(rng.integers(5, 8)), rng, 2.6, 4)
    y, a = H * base, rng.uniform(0, TAU)
    while y < H * .985:
        t = (y / H - base) / (1 - base)
        p = axe[min(int((y + 4) / (H + 4) * (len(axe) - 1)), len(axe) - 1)]
        L = H * large * (1 - t) ** .78 * (.55 + .45 * min(1, t * 5)) + 1.3
        n = int(np.clip(L * .62, 3, 8))
        for i in range(n):
            a += TAU / n + rng.uniform(-.25, .25)
            l = L * rng.uniform(.62, 1.18)
            d = _dir(a)
            q = [p, p + d * l * .5 + (0, -l * .10, 0), p + d * l + (0, -l * rng.uniform(.2, .42), 0)]
            if l > 2.5:
                T.trait(q, [max(r * .28 * (1 - t), .6), .6, .5], t=(.5, 1))
            for s in np.arange(.3, 1.01, max(.16, 1.7 / l)):
                c = q[0] + (q[2] - q[0]) * s + (0, -l * .1 * np.sin(np.pi * s), 0)
                w = (.95 + l * .15) * (1.1 - .45 * abs(s - .6)) * rng.uniform(.75, 1.2)
                F.masses(c + rng.uniform(-.5, .5, 3), (w, w * .5 + .3, w))
            F.trait([q[2], q[2] + d * l * .16 - (0, .8, 0)], [.8, .5], t=(.5, .3))
        y += max(2.5, L * .46) * rng.uniform(.85, 1.15)
    F.masses(axe[-1] + (0, 1, 0), (1.1, 2.6, 1.1))
    _ecorce(T, b, th, g, H)
    F.effilocher(.75, g + 6)
    F.peindre(th["feuille"], lambda c: .34 + .30 * c.ny + .30 * (c.t - .5) + .22 * np.clip(np.hypot(c.x, c.z) / (H * large), 0, 1) + .22 * c.bruit(6, 2), grain=1.1, mode="vide", graine=g, lueurs=[(th["lueur"], .003, None)])


@famille(.66, 6, 8)
def chene_geant(b, H, th, rng, g, niveaux=2, ouverture=.8, aplati=.62, branches=5):
    """Feuillu ancien : tronc épais, charpentières tordues, couronne en masses bien séparées."""
    T, F, r = Toile(b), Toile(b), max(H * .062, 1.5)
    d = _dir(rng.uniform(0, TAU)) * H * .07
    axe = T.trait([(0, -4, 0), (d[0] * .3, H * .18, d[2] * .3), (d[0] * 1.2, H * .36, d[2] * 1.2), (d[0], H * .55, d[2])], [r * 1.35, r, r * .88, r * .6], t=(0, .5), k=1)
    _racines(T, r, int(rng.integers(5, 8)), rng, 3.4)
    a = rng.uniform(0, TAU)
    for i in range(branches):
        a += 2.399963 + rng.uniform(-.3, .3)
        q = rng.uniform(.55, .98)
        p = axe[int(q * (len(axe) - 1))]
        for c, f, l in _ramifier(T, p, _dir(a, rng.uniform(.15, .7)), H * rng.uniform(.20, .30), r * .55, niveaux - 1 + (i % 2), rng, .3, ouverture):
            F.houppe(c + f * 1.5, H * rng.uniform(.085, .125) + 1.3, aplati, rng)
    F.houppe(axe[-1] + (0, H * .22, 0), H * .13 + 1.4, aplati, rng)
    T.trait([axe[-1], axe[-1] + (d[2] * .4, H * .22, d[0] * .4)], [r * .6, .8], t=(.5, 1))
    _ecorce(T, b, th, g, H)
    _feuillage(F, th, g)


@famille(.78, 6)
def banian(b, H, th, rng, g, fil=.34):
    """Arbre-monde suspendu : ombrelle immense, racines aériennes et fils lumineux qui pendent."""
    T, F, r = Toile(b), Toile(b), max(H * .068, 1.6)
    for i in range(4):                                              # tronc tressé
        a = TAU * i / 4 + rng.uniform(-.3, .3)
        s = _dir(a) * r * .75
        s2 = _dir(a + 1.7) * r * .65
        T.trait([s * 1.6 - (0, 4, 0), s + (0, H * .16, 0), s2 + (0, H * .36, 0), s2 * .7 + (0, H * .58, 0)], [r * .9, r * .72, r * .62, r * .5], t=(0, .5), k=1.4)
    _racines(T, r * 1.1, 8, rng, 3.6)
    bouts, n = [], 8
    for i in range(n):
        a = TAU * (i + rng.uniform(-.25, .25)) / n
        bouts += _ramifier(T, np.array([0, H * rng.uniform(.46, .6), 0]) + _dir(a) * r * .3, _dir(a, .42), H * rng.uniform(.24, .33), r * .46, 1, rng, .22, .7)
    for c, f, l in bouts:
        F.houppe(c + (0, 1, 0), H * rng.uniform(.095, .135) + 1.2, .42, rng, 8)
    for i in range(7):
        a, q = rng.uniform(0, TAU), rng.uniform(0, .28) * H
        F.houppe(_dir(a) * q + (0, H * rng.uniform(.80, .92), 0), H * rng.uniform(.10, .15) + 1.2, .5, rng, 8)
    for c, f, l in bouts[::3]:                                      # racines aériennes jusqu'au sol
        e = c * (.8, 0, .8)
        T.trait([c - (0, 1, 0), (c[0] * .9, c[1] * .5, c[2] * .9), (e[0], -3, e[2])], [.62, .7, .95], t=(.6, .1))
    _ecorce(T, b, th, g, H)
    _feuillage(F, th, g, lueur=.004)
    fils(b, int(H * 2.6), H * fil, th["fil"], th["lueur"], rng, th["feuille"], y_min=H * .15, serre=.8)


@famille(.56, 6)
def parasol(b, H, th, rng, g, etages=4, fil=.22):
    """Arbre à plateaux : disques de feuillage étagés autour d'un tronc sinueux, franges pendantes."""
    T, F, r = Toile(b), Toile(b), max(H * .042, 1.2)
    a0 = rng.uniform(0, TAU)
    pts = [(0, -4, 0)] + [tuple(_dir(a0 + 2.2 * i) * H * .055 * (i > 0) + (0, H * q, 0)) for i, q in enumerate((.12, .34, .58, .8, .95))]
    axe = T.trait(pts, [r * 1.5, r * 1.1, r * .9, r * .75, r * .6, .7], t=(0, .6), k=1)
    _racines(T, r, 6, rng, 3.4)
    for i in range(etages):
        q = .46 + .52 * i / max(etages - 1, 1)
        p, haut = axe[int(q * (len(axe) - 1))], i == etages - 1
        n = 1 if haut else int(rng.integers(1, 3))
        for j in range(n):
            a = a0 + 2.4 * i + np.pi * j + rng.uniform(-.4, .4)
            L = 0 if haut else H * rng.uniform(.17, .27)
            c = p + _dir(a) * L + (0, H * .05, 0)
            R = H * (.24 if haut else rng.uniform(.13, .19)) + 1
            if not haut:
                _branche(T, p, _dir(a), L, r * .5, rng, .28)
            F.houppe(c, R, .26, rng, 11)
            F.houppe(c + (0, R * .22, 0), R * .6, .3, rng, 6)
            for k in range(5):
                e = _dir(TAU * k / 5 + a) * R * .6
                T.trait([c - (0, 1.5, 0), c + e + (0, .3, 0)], [r * .35, .55], t=(.6, 1))
    _ecorce(T, b, th, g, H)
    _feuillage(F, th, g, 1.2)
    fils(b, int(H * 3), H * fil, th["fil"], None, rng, th["feuille"], y_min=H * .12, serre=.5)


@famille(.55, 6)
def arbre_mort(b, H, th, rng, g, niveaux=3):
    """Squelette tordu, creux, sans feuilles."""
    T, r = Toile(b), max(H * .055, 1.2)
    d = _dir(rng.uniform(0, TAU)) * H * .12
    axe = T.trait([(0, -4, 0), (d[0] * .4, H * .14, -d[2] * .3), (-d[0] * .3, H * .32, d[2] * .6), (d[0], H * .52, d[2])], [r * 1.3, r, r * .85, r * .6], t=(0, .5), k=1)
    _racines(T, r, 6, rng, 3.6)
    bouts, a = [], rng.uniform(0, TAU)
    for i in range(7):
        a += 2.399963
        p = axe[int(rng.uniform(.42, 1) * (len(axe) - 1))] if i else axe[-1]
        bouts += _ramifier(T, p, _dir(a, rng.uniform(.35, 1.3)), H * rng.uniform(.17, .27), r * .5, niveaux - 1 + (i % 2), rng, .4, .85, raccourci=.70)
    _ecorce(T, b, th, g, H, mousse=.3)
    _brindilles(b, bouts, th, rng, 3 + H * .06)


@famille(.55, 6)
def saule(b, H, th, rng, g):
    """Dôme de feuillage dont tombent des rideaux de feuilles jusqu'au ras du sol."""
    T, F, r = Toile(b), Toile(b), max(H * .055, 1.3)
    d = _dir(rng.uniform(0, TAU)) * H * .06
    axe = T.trait([(0, -4, 0), (d[0], H * .25, d[2]), (-d[0] * .3, H * .5, -d[2] * .3)], [r * 1.4, r, r * .7], t=(0, .5), k=1)
    _racines(T, r, 7, rng, 3.4)
    bouts = []
    for i in range(6):
        bouts += _ramifier(T, axe[-1], _dir(TAU * i / 6 + rng.uniform(-.3, .3), .8), H * rng.uniform(.2, .27), r * .5, 1, rng, .25, .7)
    for c, f, l in bouts:
        F.houppe(c, H * .085 + 1.2, .6, rng)
    F.houppe((0, H * .84, 0), H * .16 + 1, .55, rng, 9)
    for c, f, l in bouts:
        for _ in range(4):
            q = c + rng.uniform(-1, 1, 3) * (H * .1, 1, H * .1)
            q[[0, 2]] *= 1.08
            bas = q[1] - H * rng.uniform(.25, .66)
            F.trait([q, q * (1.05, 1, 1.05) - (0, (q[1] - bas) * .5, 0), (q[0] * 1.02, max(bas, 1.5), q[2] * 1.02)], [1.15, .85, .5], t=(.9, .15))
    _ecorce(T, b, th, g, H)
    F.effilocher(.7, g)
    F.peindre(th["feuille"], lambda c: .1 + .6 * c.t + .25 * c.ny + .3 * c.bruit(5, 2, 3.), grain=1.2, mode="vide", graine=g, lueurs=[(th["lueur"], .01, lambda c: c.t < .35)])


@famille(.5, 4, 8)
def palmier(b, H, th, rng, g, palmes=11):
    """Tronc annelé et penché, palmes arquées à folioles, régime de fruits."""
    T, F = Toile(b), Toile(b)
    d = _dir(rng.uniform(0, TAU)) * H * rng.uniform(.10, .24)
    r = max(H * .032, .85)
    axe = T.trait([(0, -3, 0), d * .12 + (0, H * .22, 0), d * .45 + (0, H * .52, 0), d + (0, H * .80, 0)], [r * 1.8, r * 1.15, r, r * .95], k=.6)
    T.masses(axe[-1], (r * 1.7, r * 1.5, r * 1.7))
    c = axe[-1] + (0, r, 0)
    for i in range(palmes):
        a, haut = TAU * i / palmes + rng.uniform(-.2, .2), i % 3
        _fronde(F, c, a, H * rng.uniform(.30, .40) * (1 - .12 * haut), H * (.05 + .07 * haut) * rng.uniform(.8, 1.3), H * rng.uniform(.10, .20), H * .085 + .4)
    T.peindre(th["bois"], lambda k: .35 + .35 * (k.y % 3 == 0) + .3 * k.bruit(3) + .2 * k.t, grain=.5, graine=g)
    F.peindre(th["feuille"], lambda k: .16 + .62 * k.t + .2 * k.ny + .18 * k.bruit(4, 1), mode="vide", graine=g)
    for i in range(5):
        q = np.round(c + _dir(TAU * i / 5) * (r * 1.7 + .6) - (0, r + 1, 0)).astype(int)
        b.poser(*q, th["petale"][0] if i % 2 else th["lueur"], si_vide=True)


def _fronde(F, c, a, l, monte, chute, large, pas=1):
    """Feuille composée : nervure arquée et folioles de part et d'autre."""
    d, w = _dir(a), _dir(a + np.pi / 2)
    p = F.trait([c, c + d * l * .3 + (0, monte, 0), c + d * l * .68 + (0, monte * .9 - chute * .22, 0), c + d * l + (0, monte * .4 - chute, 0)], [.78, .65, .6, .5], t=(0, 1), n=max(6, int(l / 1.4)))
    for k in range(1, len(p), pas):
        q = k / len(p)
        e = large * np.sin(np.pi * min(.12 + q * .98, 1)) ** .7 + .4
        for s in (-1, 1):
            F.trait([p[k], p[k] + w * s * e + d * e * .45 - (0, e * .42, 0)], [.6, .5], t=(q, 1), n=4)


@famille(.26, 5)
def peuplier(b, H, th, rng, g):
    """Arbre en colonne : fuseau de masses superposées, tronc visible par endroits."""
    T, F, r = Toile(b), Toile(b), max(H * .026, .9)
    d = _dir(rng.uniform(0, TAU)) * H * .03
    axe = T.trait([(0, -4, 0), d + (0, H * .4, 0), -d + (0, H * .92, 0)], [r * 1.7, r, .6], k=1)
    _racines(T, r, 5, rng, 2.8)
    y = H * .17
    while y < H * .97:
        t = y / H
        R = H * .125 * np.sin(np.pi * min(max(t - .08, .02) / .98, 1) ** .72) ** .8 + 1
        p = axe[min(int(t * len(axe)), len(axe) - 1)] * (1, 0, 1) + (0, y, 0) + _dir(rng.uniform(0, TAU)) * R * .28
        F.houppe(p, R, 1.15, rng, 6)
        y += R * rng.uniform(.75, 1.15)
    F.masses((axe[-1][0], H, axe[-1][2]), (1.2, 3, 1.2))
    _ecorce(T, b, th, g, H)
    _feuillage(F, th, g, 1.1)


@famille(1.0, 3, 5)
def buisson(b, H, th, rng, g, fleurs=.05):
    """Massif bas en coussins, piqué de fleurs."""
    F = Toile(b)
    n = int(rng.integers(4, 7))
    for i in range(n):
        q = _dir(2.399963 * i + g) * H * (.14 + .42 * np.sqrt(i / n))
        h = H * (1 - .5 * i / n) * rng.uniform(.75, 1)
        F.houppe(q + (0, h * .42, 0), h * .5, .95, rng, 5)
    F.deformer(1., 3.5, g)
    F.effilocher(.9, g + 1)
    F.D[:, :max(0, int(-b.o[1]) - 1)] = 9
    F.peindre(th["feuille"], lambda c: .34 + .3 * c.ny + .3 * (c.t - .5) + .3 * c.bruit(5, 2), grain=1.2, graine=g,
              lueurs=[(th["petale"][1 + i % (len(th["petale"]) - 1)], fleurs * .7, lambda c, i=i: (c.ny > .1) & (c.bruit(4, 5 + i) > 0)) for i in range(2)] + [(th["lueur"], .006, None)])


# -- champignons --------------------------------------------------------------------------------------------------------

def _chapeau(T, c, R, haut, profil, incl, rng, creux=.62, ondule=.08, plie=0.):
    """Chapeau de révolution incliné. profil : rayon relatif (0 en haut, 1 au bord) -> hauteur relative. plie : pointe qui retombe.
    T.T : 0 dessous, 1 dessus et au bord."""
    ax, az = incl
    ph, cap = rng.uniform(0, TAU, 3), rng.uniform(0, TAU)
    lx, lz = np.array([1, -ax, 0]) / np.hypot(1, ax), np.array([0, -az, 1]) / np.hypot(1, az)
    n = np.cross(lz, lx)

    def repere(x, y, z):
        p = np.stack([x - c[0], y - c[1], z - c[2]], -1)
        u, v, w = p @ lx, p @ n, p @ lz
        if plie:
            e = plie * R * np.clip(v / haut, 0, 1.2) ** 2.2
            u, w = u - e * np.cos(cap), w - e * np.sin(cap)
        a = np.arctan2(w, u)
        q = np.hypot(u, w) / (R * (1 + ondule * (np.sin(3 * a + ph[0]) + .6 * np.sin(5 * a + ph[1]))))
        dessus = haut * np.interp(q, *profil)
        return v, q, dessus, np.minimum(dessus * creux, dessus) - np.maximum(1.3, haut * .10)

    def f(x, y, z):
        v, q, dessus, dessous = repere(x, y, z)
        return np.maximum(np.maximum(v - dessus, dessous - v) * .7, (q - 1) * R * .7)

    def t(x, y, z):
        v, q, dessus, dessous = repere(x, y, z)
        return np.where(q > .95, 1, np.clip((v - dessous) / (dessus - dessous), 0, 1))
    T.forme(f, t)
    return lx, n, lz


_PROFILS = {"cone": ([0, .10, .30, .62, .86, 1], [1, .92, .64, .27, .07, -.10]), "plat": ([0, .4, .75, .93, 1], [1, .9, .55, .1, -.25]), "cloche": ([0, .3, .62, .86, 1], [1, .92, .66, .2, -.18]),
            "disque": ([0, .25, .6, .9, 1], [.25, .22, .45, .92, 1.]), "bulbe": ([0, .35, .7, .92, 1], [1, .93, .68, .28, -.12])}


def _champignon(b, H, th, rng, g, chapeau, R, haut, rp, lueur_dessous=False, pied0=(0, 0), courbure=.10, taches=.5):
    P, C = Toile(b), Toile(b)
    x0, z0 = pied0
    d = _dir(rng.uniform(0, TAU)) * H * courbure
    y1 = H - haut * (.95 if chapeau != "disque" else 1.)
    s = P.trait([(x0, -3, z0), (x0 - d[0] * .5, H * .25, z0 - d[2] * .5), (x0 + d[0] * .4, H * .55, z0 + d[2] * .4), (x0 + d[0], y1 + (haut * .35 if chapeau != "disque" else -haut * .12 - rp), z0 + d[2])],
                [rp * 1.7, rp * 1.08, rp * .85, rp * (1.05 if chapeau != "disque" else 1.9)], k=.8)
    for i in range(5):
        a = rng.uniform(0, TAU)
        P.trait([(x0, rp * 1.3, z0) + _dir(a) * rp * .6, (x0, -2, z0) + _dir(a) * rp * 2.6], [rp * .6, .6], t=(.1, 0), k=1)
    c = np.array([s[-1][0], y1, s[-1][2]])
    if chapeau not in ("disque",):                                   # collerette
        q = s[int(len(s) * .68)]
        P.masses(q, (rp * 1.9, .9, rp * 1.9))
    inc = (d[0] / H * 1.6 + rng.uniform(-.09, .09), d[2] / H * 1.6 + rng.uniform(-.09, .09))
    lx, n, lz = _chapeau(C, c, R, haut, _PROFILS[chapeau], inc, rng, .62 if chapeau != "disque" else .35, .11 if chapeau == "cone" else .08, .55 if chapeau == "cone" else 0.)
    C.deformer(.7, 6, g)
    P.deformer(.8, 3.5, g + 2, etire=4.)
    P.peindre(th["pied"], lambda k: .25 + .45 * k.t + .3 * k.bruit(4, 1, 5.) + .1 * k.ny, graine=g)

    def polaire(k):
        p = np.stack([k.x - c[0], k.y - c[1], k.z - c[2]], -1)
        return np.arctan2(p @ lz, p @ lx), np.hypot(p @ lx, p @ lz) / R

    lam = th["lamelle"]
    C.peindre(th["chapeau"], lambda k: .55 + .30 * k.ny - .34 * polaire(k)[1] + .34 * k.bruit(7, 3) + .14 * k.bruit(2.5, 8, 2.) + (.35 * (polaire(k)[1] > .9) if chapeau == "disque" else 0), graine=g + 1, grain=1.)
    m = (C.D <= 0) & (C.T < .34)                                     # lamelles rayonnantes sous le chapeau
    C.D[~m] = 9
    n_l = max(10, int(R * 1.7))
    C.peindre(lam, lambda k: .5 + .5 * np.sign(np.sin(polaire(k)[0] * n_l)) * .8, grain=.2, graine=g, lueurs=[(th["lueur"], .12, None)] if lueur_dessous else ())
    if taches:                                                      # pastilles en relief, plus petites vers le bord
        S = Toile(b)
        for i in range(int(6 + R * 1.3)):
            q, a = np.sqrt(rng.uniform(.01, .85)), 2.399963 * i
            h = haut * np.interp(q, *_PROFILS[chapeau])
            S.masses(c + lx * np.cos(a) * q * R + lz * np.sin(a) * q * R + n * h, max(R * .13 * (1.15 - q) * taches * 2 * rng.uniform(.7, 1.3), .75) * np.array([1, .6, 1]))
        S.peindre(th["taches"], lambda k: .5 + .3 * k.ny, graine=g + 4)


@famille(.42, 4, 8)
def champignon_plat(b, H, th, rng, g):
    """Amanite : large chapeau bombé à pastilles, lamelles, collerette."""
    _champignon(b, H, th, rng, g, "plat", H * rng.uniform(.33, .41), H * .22, max(H * .055, 1.1))


@famille(.34, 4, 8)
def champignon_cone(b, H, th, rng, g):
    """Haut chapeau pointu et penché."""
    _champignon(b, H, th, rng, g, "cone", H * rng.uniform(.2, .27), H * rng.uniform(.38, .5), max(H * .05, 1.1), courbure=.15, taches=0)


@famille(.34, 4, 8)
def champignon_cloche(b, H, th, rng, g):
    """Cloche lumineuse par-dessous."""
    _champignon(b, H, th, rng, g, "cloche", H * rng.uniform(.21, .27), H * .34, max(H * .04, 1.), True, taches=.3)
    fils(b, int(H * .8), H * .18, th["fil"], th["lueur"], rng, th["lamelle"] + th["chapeau"], y_min=H * .3)


@famille(.5, 4, 8)
def champignon_disque(b, H, th, rng, g):
    """Coupe évasée à bord relevé, portée par un pied en trompe."""
    _champignon(b, H, th, rng, g, "disque", H * rng.uniform(.36, .46), H * .2, max(H * .045, 1.1), True, taches=0)


@famille(.62, 4, 10)
def bouquet_champignons(b, H, th, rng, g):
    """Un grand, des moyens, des petits : le groupe pousse du même pied."""
    n = 6
    for i in range(n):
        h = H * (1 if i == 0 else rng.uniform(.28, .75))
        q = 0 if i == 0 else H * rng.uniform(.13, .32)
        p = _dir(TAU * i / (n - 1) + rng.uniform(-.3, .3)) * q
        forme = ("cone", "plat", "cloche", "bulbe")[(g + i) % 4]
        _champignon(b, h, th, rng, g + i, forme, h * rng.uniform(.2, .3), h * (.4 if forme == "cone" else .24), max(h * .05, .9), i % 2 == 1, (p[0], p[2]), .12, .4)


@famille(.5, 4, 6)
def bulbes(b, H, th, rng, g, n=7):
    """Tiges souples terminées par des bulbes lumineux dans un calice de verre et de sépales."""
    T, V, C = Toile(b), Toile(b), Toile(b)
    for i in range(n):
        h = H * (1 if i == 0 else rng.uniform(.32, .82))
        o, d = _dir(2.399963 * i) * H * .07 * np.sqrt(i), _dir(2.399963 * i + rng.uniform(-.4, .4)) * h * rng.uniform(.10, .32) * (i > 0)
        r, q = max(h * .022, .6), h * rng.uniform(.075, .105) + .9
        s = T.trait([o - (0, 2, 0), o + d * .2 + (0, h * .4, 0), o + d * .75 + (0, h * .78, 0), o + d + (0, h - q, 0)], [r * 1.6, r, r, r * 1.2], t=(0, .7))
        c = s[-1] + (0, q * .8, 0)
        V.masses(c, (q, q * 1.18, q))
        C.masses(c, (q * .55, q * .7, q * .55))
        for k in range(5):
            e = _dir(TAU * k / 5 + i)
            T.trait([s[-1] - (0, .5, 0), s[-1] + e * q * .95 + (0, q * .35, 0), s[-1] + e * q * 1.25 + (0, q * 1.1, 0)], [.7, .65, .5], t=(.7, 1))
        for k in range(3):                                            # feuilles au pied
            e = _dir(rng.uniform(0, TAU))
            T.trait([o, o + e * h * .10 + (0, h * .10, 0), o + e * h * .20 + (0, h * .05, 0)], [.7, .8, .5], t=(.3, .8))
    V.peindre(th["verre"][len(th["verre"]) // 2 - 1:], lambda c: .1 + .8 * c.t + .1 * c.bruit(3), grain=.5, graine=g)
    C.peindre([th["coeur"][-1], th["lueur"]], lambda c: .5 + .5 * c.bruit(2), graine=g)
    T.peindre(th["feuille"][:-1], lambda c: .08 + .8 * c.t + .15 * c.ny + .2 * c.bruit(4, 1), mode="vide", graine=g)


# -- cristaux et coraux -------------------------------------------------------------------------------------------------

def _prisme(b, th, base, d, l, r, cotes, rng, g, verre=True):
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, (.31, .2, .93))
    u /= np.linalg.norm(u)
    w, ph = np.cross(d, u), rng.uniform(0, TAU)
    angles = ph + TAU * np.arange(cotes) / cotes
    R = r + 2
    bout = base + d * l
    T = Toile(b, np.minimum(base, bout) - R, np.maximum(base, bout) + R)
    x, y, z = T.xyz()
    px, py, pz = x - base[0], y - base[1], z - base[2]
    h = px * d[0] + py * d[1] + pz * d[2]
    face = np.stack([(px * (np.cos(a) * u + np.sin(a) * w)[0] + py * (np.cos(a) * u + np.sin(a) * w)[1] + pz * (np.cos(a) * u + np.sin(a) * w)[2]) for a in angles])
    q = face.max(0)
    ep = np.interp(h / l, [0, .1, .68, 1], [.75, 1, .86, 0]) * r
    T.D[:] = np.maximum(q - ep, np.maximum(-h, h - l))
    T.T[:] = np.clip(h / l, 0, 1)
    deux = np.partition(face, cotes - 2, 0)
    teinte = (np.argmax(face, 0) * 7 % cotes) / cotes * .30 + .30 * (deux[-1] - deux[-2] < 1.)       # une nuance par facette, arêtes claires
    T.peindre(th["verre"], lambda c: -.06 + .82 * c.t + teinte[c.x - T.lo[0], c.y - T.lo[1], c.z - T.lo[2]] + .07 * c.bruit(5, 1), grain=.35, graine=g)
    T.D += max(1.6, r * .42)
    T.peindre(th["coeur"], lambda c: c.t * .7 + .25 * c.bruit(4, 2) + .1, grain=1.2, graine=g + 1)


@famille(.55, 5, 8)
def cristaux(b, H, th, rng, g, n=12):
    """Grappe de prismes de verre à cœur lumineux : un maître, des satellites inclinés, des éclats au pied."""
    _prisme(b, th, np.array([0, -4., 0]), (rng.uniform(-.1, .1), 1, rng.uniform(-.1, .1)), H + 4, H * .085 + .9, 6, rng, g)
    for i in range(n):
        a, q = 2.399963 * i + rng.uniform(-.3, .3), rng.uniform(.15, .75)
        l = H * rng.uniform(.3, .72) * (1.15 - .45 * q)
        _prisme(b, th, _dir(a) * H * .11 * (.6 + q) + (0, -2.5, 0), _dir(a) * q * .85 + (0, 1, 0), l + 2, l * .095 + .9, int(rng.integers(5, 7)), rng, g + i)
    T = Toile(b)
    T.masses((0, -1.5, 0), (H * .24 + 2, 2.8, H * .24 + 2))
    T.deformer(1.6, 5, g)
    T.peindre(th["roche"], lambda c: .4 + .35 * c.ny + .4 * c.bruit(4), mode="vide", graine=g)


@famille(.42, 5, 8)
def voile_de_verre(b, H, th, rng, g):
    """Lame translucide géante, striée, dont les couleurs fondent de bas en haut."""
    a, L, e = rng.uniform(-.6, .6), H * .36, max(H * .035, 1.2)
    T = Toile(b)
    u, w = _dir(a), _dir(a + np.pi / 2)
    x, y, z = T.xyz()
    s, q = x * u[0] + z * u[2], x * w[0] + z * w[2]
    t = np.clip(y / H, 0, 1)
    q = q - H * .10 * np.sin(s / L * 2.2 + 1.5 * t)
    crete = H * (1 - .72 * np.clip((s + L * .55) / (1.5 * L), 0, 1) ** 1.2) * np.clip((s + L) / (L * .35), 0, 1) ** .5 - H * .07 * fbm(s, 0, 0 * s, 4, 2, g, crete=True)
    T.D[:] = np.maximum(np.maximum(np.abs(q) - e * (1.15 - .6 * t), y - crete), np.maximum(np.abs(s) - L, -4 - y))
    T.T[:] = t
    T.peindre(th["verre"], lambda c: .85 * c.t + .5 * c.bruit(9, 1, 2.5), grain=1.2, graine=g, lueurs=[(th["coeur"][-1], .035, lambda c: c.bruit(8, 4) > .1)])


@famille(.5, 5, 8)
def corail_main(b, H, th, rng, g):
    """Corail digité géant : socle sombre, bras écartés, mains ouvertes dont les doigts finissent en éclats lumineux."""
    T, r = Toile(b), H * .046 + .6
    bras, a0 = int(rng.integers(3, 5)), rng.uniform(0, TAU)
    T.trait([(0, -4, 0), (0, H * .10, 0), (0, H * .22, 0)], [r * 3.0, r * 2.3, r * 1.1], t=(0, .28), k=r)
    for i in range(bras):
        a = a0 + TAU * i / bras + rng.uniform(-.25, .25)
        d, h1 = _dir(a) * H * rng.uniform(.17, .23), H * rng.uniform(.34, .52)
        c = T.trait([d * .1 + (0, H * .05, 0), d * .55 + (0, h1 * .40, 0), d * .95 + (0, h1 * .72, 0), d + (0, h1, 0)], [r * 1.7, r * 1.3, r * 1.0, r * .9], t=(.05, .45), k=r * .5)
        m = int(rng.integers(3, 5)) if bras == 3 else 3
        for j in range(m):                                          # la main : des doigts longs, souples, bien séparés
            a2 = a + TAU * (j + .5) / m + rng.uniform(-.2, .2)
            e, lat = _dir(a2) * H * rng.uniform(.085, .115), _dir(a2 + np.pi / 2) * H * rng.uniform(-.04, .04)
            s = c[-1] - (0, r * .5, 0)
            l = min(H * rng.uniform(.32, .56), H * 1.02 - s[1])
            c2 = T.trait([s, s + e * .9 + lat * .4 + (0, l * .14, 0), s + e * 1.15 + lat + (0, l * .42, 0), s + e * .85 - lat * .5 + (0, l * .72, 0), s + e * 1.1 + (0, l, 0)],
                         [r * .70, r * .56, r * .54, r * .42, .7], t=(.45, 1), k=r * .15)
            if rng.random() < .45:
                q = c2[int(rng.uniform(.35, .6) * (len(c2) - 1))]
                f, l2 = _dir(a2 + rng.uniform(-.9, .9)) * H * rng.uniform(.05, .07), l * rng.uniform(.22, .36)
                T.trait([q, q + f + (0, l2 * .3, 0), q + f * 1.2 + (0, l2, 0)], [r * .42, r * .36, .6], t=(.7, 1), k=.6)
    for i in range(12):                                             # rejets au pied
        a, q, l = rng.uniform(0, TAU), H * rng.uniform(.12, .27), H * rng.uniform(.10, .30)
        T.trait([_dir(a) * q - (0, 3, 0), _dir(a) * q * 1.1 + (0, l * .5, 0), _dir(a) * q * 1.3 + (0, l, 0)], [r * .85, r * .6, .6], t=(.05, .55), k=1)
    T.deformer(.8, 4, g)
    T.effilocher(.5, g)
    T.peindre(th["corail"], lambda c: .04 + 1.3 * c.t + .30 * c.bruit(6, 1) + .14 * c.ny, grain=1.4, graine=g)
    T.D[T.T + .16 * fbm(*T.xyz(), 5, 2, g + 9) < .66] = 9
    T.peindre(th["pointe"], lambda c: .5 + .9 * (blanc(c.x, c.y, c.z, g + 8) - .5) + .4 * c.bruit(4, 5), grain=.5, graine=g)


@famille(.5, 4, 8)
def corail_tubes(b, H, th, rng, g, n=13):
    """Orgues : tubes ouverts de hauteurs inégales, bord clair, gorge lumineuse."""
    P = []
    for i in range(n):
        q = H * .085 * np.sqrt(i) * 1.45
        p = _dir(2.399963 * i) * q
        l = H * (1 - .72 * (i / n) ** .8) * rng.uniform(.8, 1.05)
        P.append((p, l, max(H * .062 * rng.uniform(.75, 1.2), 1.4), p * rng.uniform(.1, .5)))
    T, V = Toile(b), Toile(b)
    for p, l, r, e in P:
        T.trait([p * .5 - (0, 3, 0), p + (0, l * .45, 0), p + e + (0, l, 0)], [r * .8, r * .85, r * 1.2], k=.6)
        V.trait([p + e + (0, l + r, 0), p + e * .8 + (0, l * .72, 0)], [r * .72, r * .4])
    T.deformer(.6, 3, g, etire=3.)
    for p, l, r, e in P:
        x, y, z = T.xyz()
        T.D[(np.hypot(x - (p + e)[0], z - (p + e)[2]) < r * 1.9) & (y > l + .5)] = 9
    T.D = np.maximum(T.D, -V.D)
    T.peindre(th["corail"], lambda c: .1 + .75 * c.t + .3 * c.bruit(3, 1, 4.), graine=g, lueurs=[(th["pointe"][0], .85, lambda c: c.t > .95)])
    V.D = np.maximum(V.D, 0) + 9 * (V.D > -.1)
    for p, l, r, e in P:
        c = p + e * .8 + (0, round(l * .72) - 1, 0)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if np.hypot(dx, dz) <= r * .4 and b.dedans(*np.round(c + (dx, 0, dz)).astype(int)):
                    b.poser(round(c[0]) + dx, c[1], round(c[2]) + dz, th["lueur"])


@famille(.62, 4, 8)
def corail_eventail(b, H, th, rng, g):
    """Gorgone : éventail plat finement ramifié, nervures épaisses et dentelle au bord."""
    T, a = Toile(b), rng.uniform(-.6, .6)                           # tourné vers le sud, à peu de chose près
    u, w, r, n0 = _dir(a), _dir(a + np.pi / 2), H * .024 + .5, 6

    def pousse(p, ang, l, q, n):
        e = p + (u * np.sin(ang) + np.array([0, np.cos(ang), 0])) * l + w * rng.uniform(-.09, .09) * l
        T.trait([p, (p + e) / 2 + u * rng.uniform(-.09, .09) * l, e], [q, q * .9, max(q * .78, .5)], t=(1 - n / n0, 1 - (n - 1) / n0), k=.5)
        if n > 1:
            for s in (-1, 0, 1) if n == n0 else (-1, 1):
                pousse(e, ang + (s + .12 * (s == 0)) * rng.uniform(.24, .5) * (1.5 if n == n0 else 1), l * rng.uniform(.76, .95), max(q * .72, .5), n - 1)
    pousse(np.array([0, -2., 0]), 0., H * .235, r * 1.9, n0)
    for i in range(6):
        d = _dir(TAU * i / 6 + a) * r * 3.4
        T.trait([(0, r * 1.5, 0), d + (0, -1.5, 0)], [r * 1.2, .6], t=(0, 0), k=1)
    T.peindre(th["corail"], lambda c: .05 + .9 * c.t + .25 * c.bruit(4, 1), graine=g, lueurs=[(th["pointe"][0], .30, lambda c: c.t > .86)])


# -- roches -------------------------------------------------------------------------------------------------------------

def _peindre_roche(T, th, g, H, mousse=.5, veines=None):
    m = th["mousse"]
    T.peindre(th["roche"], lambda c: .44 + .20 * c.ny + .52 * c.bruit(9, 1, 2.2) + .22 * c.bruit(3, 2) + .10 * np.clip(c.y / H, 0, 1), grain=1., graine=g,
              lueurs=[(m[i % len(m)], .6 * mousse, lambda c, i=i: (c.ny > .55) & (c.bruit(6, 20 + i) > .02)) for i in range(min(len(m), 3))])


@famille(.36, 6, 8)
def aiguille(b, H, th, rng, g):
    """Aiguille rocheuse cannelée, contreforts et éboulis, plantée d'éclats plus petits."""
    T = Toile(b)
    for i in range(7):
        a, q = 2.399963 * i, (0 if i == 0 else rng.uniform(.09, .2)) * H
        l = H * (1 if i == 0 else rng.uniform(.25, .7) * (1.2 - q / H * 2))
        p, pen = _dir(a) * q, _dir(a + rng.uniform(-1, 1)) * l * .08
        T.trait([p - (0, 5, 0), p + (0, l * .4, 0) - pen * .3, p + pen + (0, l, 0)], [l * .15 + 1.5, l * .10 + .8, .6], k=2)
    T.deformer(H * .045 + .8, H * .12 + 3, g, 3, True, 3.5)
    T.deformer(1.1, 3, g + 1, etire=4.)
    for _ in range(14):
        p = _dir(rng.uniform(0, TAU)) * H * rng.uniform(.16, .3)
        T.masses(p, rng.uniform(.9, 1.4 + H * .02, 3))
    _peindre_roche(T, th, g, H)


@famille(.72, 6, 8)
def arche(b, H, th, rng, g):
    """Arche naturelle : deux piles inégales, tablier aminci au milieu, blocs tombés dessous."""
    T, a = Toile(b), rng.uniform(0, TAU)
    u, L, r = _dir(a), H * .46, H * .10 + 1
    w = _dir(a + np.pi / 2) * H * rng.uniform(-.12, .12)
    T.trait([-u * L * 1.1 - (0, 5, 0), -u * L + (0, H * .45, 0), -u * L * .35 + w + (0, H * .86, 0), u * L * .4 + w + (0, H * .80, 0), u * L + (0, H * .38, 0), u * L * 1.15 - (0, 5, 0)], [r * 1.9, r * 1.25, r * .9, r * .78, r * 1.15, r * 2.1], k=1)
    for s in (-1, 1):
        T.trait([u * s * L * 1.25 - (0, 5, 0) + w, u * s * L * 1.2 + (0, H * rng.uniform(.2, .5), 0)], [r * 1.5, .8], k=3)
    T.deformer(H * .04 + 1, H * .11 + 3, g, 3, True, 1.8)
    T.deformer(1.1, 3, g + 1, etire=2.)
    for _ in range(12):
        T.masses(u * rng.uniform(-.8, .8) * L + _dir(a + 1.57) * rng.uniform(-.2, .2) * H, rng.uniform(.9, 1.6 + H * .025, 3))
    _peindre_roche(T, th, g, H, .8)
    fils(b, int(H * .5), H * .2, th["fil"], th["lueur"], rng, y_min=H * .4)


@famille(.62, 8, 8)
def calice(b, H, th, rng, g):
    """Mesa renversée : colonne qui s'évase en plateau habitable."""
    T, R = Toile(b), H * .42
    x, y, z = T.xyz()
    a, q = np.arctan2(z, x), np.hypot(x, z)
    t = np.clip(y / H, 0, 1)
    ray = R * np.interp(t, [0, .12, .38, .7, .93, 1], [.66, .52, .46, .72, 1, .96]) * (1 + .09 * fbm(np.cos(a) * 3, 0, np.sin(a) * 3, 1.6, 3, g))
    T.D[:] = np.maximum((q - ray) * .75, np.maximum(y - H - 1.2 * fbm(x, 0, z, 12, 2, g), -7 - y))
    T.T[:] = t
    T.deformer(1.8, 5, g, 3, True, 4.)
    _peindre_roche(T, th, g, H, 1.)
    fils(b, int(H * 1.1), H * .3, th["fil"], th["lueur"], rng, y_min=H * .4, serre=.8)


def _bloc_taille(T, c, s, rng, faces=11, haut=1.):
    """Bloc à facettes : intersection de demi-espaces."""
    x, y, z = T.xyz()
    x, y, z = x - c[0], (y - c[1]) / haut, z - c[2]
    d = np.sqrt(x * x + y * y / 1.4 + z * z) - s * 1.25
    for _ in range(faces):
        v = rng.normal(size=3) * (1, .8, 1)
        v /= np.linalg.norm(v)
        d = np.maximum(d, x * v[0] + y * v[1] + z * v[2] - s * rng.uniform(.62, .95))
    T.D = np.minimum(T.D, d)


@famille(.95, 6, 6)
def rochers(b, H, th, rng, g, n=6):
    """Groupe de blocs taillés à facettes, moussus dessus, avec leurs éclats."""
    T = Toile(b)
    for i in range(n + 7):
        gros = i < n
        q = 0 if i == 0 else H * rng.uniform(.38, .72) if gros else H * rng.uniform(.6, 1.0)
        s = H * (.60 if i == 0 else rng.uniform(.22, .42) if gros else rng.uniform(.06, .13)) + .4
        _bloc_taille(T, _dir(2.399963 * i + g) * q + (0, s * rng.uniform(.35, .75), 0), s, rng, haut=1.25 if i == 0 else 1.)
    T.deformer(.7, 4, g, 2, True, 1.6)
    _peindre_roche(T, th, g, H, 1.)


@famille(.62, 5, 6)
def orgues(b, H, th, rng, g, cote=2.6):
    """Colonnes de basalte : prismes serrés, de hauteurs inégales, joints sombres, têtes claires ou moussues."""
    from scipy.spatial import cKDTree
    R, pas = H * .55, cote + H * .018
    n = int(np.ceil(R * 1.3 / pas))
    s = np.array([(i * pas * 1.732 + (j % 2) * pas * .866, j * pas * 1.5) for i in range(-n, n + 1) for j in range(-n, n + 1)])
    s += rng.uniform(-.22, .22, s.shape) * pas
    a, c0 = rng.uniform(0, TAU), rng.uniform(-.25, .25, 2) * R
    e = np.hypot((s @ (np.cos(a), np.sin(a))) / 1.0, (s @ (-np.sin(a), np.cos(a))) / .72) / R + .16 * fbm(s[:, 0], 0, s[:, 1], R * .6, 2, g)
    h = H * np.clip(1 - np.clip(np.hypot(*(s - c0).T) / R, 0, 2) ** 1.5 * .9, .06, 1) * rng.uniform(.72, 1.0, len(s))
    h[e > 1] = -9
    x, z = np.meshgrid(np.arange(b.dim[0]) + b.o[0], np.arange(b.dim[2]) + b.o[2], indexing="ij")
    d, i = cKDTree(s).query(np.stack([x, z], -1), 2)
    joint = d[..., 1] - d[..., 0] < .85
    haut, k = h[i[..., 0]] - joint * 1., i[..., 0]
    y = np.arange(b.dim[1]) + b.o[1]
    m = (y[None, :, None] <= haut[:, None, :]) & (haut[:, None, :] > 0)
    i0, j0, k0 = np.nonzero(m)
    roche = th["roche"]
    v = .46 + .22 * (blanc(k[i0, k0], 0, 0, g) - .5) - .30 * joint[i0, k0] + .30 * fbm(x[i0, k0], y[j0] / 4, z[i0, k0], 7, 2, g) + .28 * (y[j0] > haut[i0, k0] - 1.01)
    q = np.clip((v * len(roche) + .6 * (blanc(i0, j0, k0, g + 1) - .5)).astype(int), 0, len(roche) - 1)
    ids = np.array([b.id(r) for r in roche], np.uint16)[q]
    tete = (y[j0] > haut[i0, k0] - 1.01) & (blanc(k[i0, k0], 5, 0, g) < .45) & (blanc(i0, j0, k0, g + 2) < .75)
    ids[tete] = b.id(th["mousse"][0])
    b.a[i0, j0, k0] = ids


@famille(.85, 5, 6)
def rocher_fendu(b, H, th, rng, g):
    """Gros bloc à facettes parcouru de fissures : certaines luisent, les autres restent noires."""
    from scipy.spatial import cKDTree
    T = Toile(b)
    for i in range(9):
        q = 0 if i == 0 else H * rng.uniform(.30, .5) if i < 5 else H * rng.uniform(.6, .8)
        s = H * (.52 if i == 0 else rng.uniform(.2, .36) if i < 5 else rng.uniform(.05, .11)) + .4
        _bloc_taille(T, _dir(2.399963 * i + g) * q + (0, s * (.85 if i == 0 else .5), 0), s, rng, 13, 1.2 if i == 0 else 1.)
    T.deformer(.8, 5, g, 2, True)
    i = np.nonzero(np.abs(T.D) < 3)                                  # frontières d'un diagramme de Voronoï = fissures
    s = rng.uniform(-1, 1, (34, 3)) * (H * .62, H * .5, H * .62) + (0, H * .45, 0)
    p = np.stack([k + l for k, l in zip(i, T.lo)], 1).astype(float)
    v = fbm(*p.T, H * .3 + 3, 2, g + 9)
    p += 1.6 * np.stack([fbm(*p.T, 5, 2, g + k) for k in range(3)], 1)
    d, _ = cKDTree(s).query(p, 2)
    f = d[:, 1] - d[:, 0]
    V, N = Toile(b), Toile(b)
    fissure, vive = np.zeros(T.D.shape, bool), np.zeros(T.D.shape, bool)
    fissure[i] = f < .85
    vive[i] = v > -.12
    V.D[fissure & vive & (T.D <= -.6)] = -1
    N.D[fissure & ~vive & (T.D <= -.6)] = -1
    T.D[fissure & (T.D > -.6)] = 9
    _peindre_roche(T, th, g, H, .5)
    N.peindre(th["roche"][:1], graine=g)
    V.peindre(th["veine"], lambda c: .42 + .8 * c.bruit(4, 1), grain=1.1, graine=g)


# -- fossiles et plantes ------------------------------------------------------------------------------------------------

def _crane(T, V, c, u, s, rng, ouvre=.4, cornes=1.9, dents=9):
    """Crâne de saurien tourné vers u, demi-largeur s : boîte, museau, arcades, mâchoire ouverte, dents, cornes. V reçoit orbites et narines."""
    c, u, w = np.asarray(c, float), np.asarray(u, float), np.array([-u[2], 0, u[0]])
    p = lambda a, h, l=0.: c + u * s * a + (0, s * h, 0) + w * s * l
    T.masses([p(-.1, .2), p(.5, .16), p(1.05, .04), p(1.6, -.06), p(2.05, -.12)], np.array([(.92, .74, .92), (.80, .56, .80), (.62, .42, .62), (.48, .34, .48), (.40, .30, .40)]) * s, k=s * .3)
    e = max(s * .10, .5)
    for l in (-1, 1):
        T.trait([p(-.55, .72, l * .55), p(.2, .86, l * .62), p(.95, .5, l * .5)], [s * .17, s * .2, s * .1], k=1)            # arcade
        T.trait([p(-.6, -.1, l * .85), p(.35, -.18, l * .92), p(1.1, -.2, l * .6)], [s * .15, s * .13, s * .12], k=1)       # pommette
        T.trait([p(-.55, -.25, l * .78), p(.4, -.52 - ouvre * .5, l * .66), p(1.3, -.55 - ouvre * 1.05, l * .42), p(2.0, -.5 - ouvre * 1.5, l * .12)], [s * .2, s * .2, s * .16, s * .15], k=1)
        V.masses(p(.42, .36, l * .74), s * .33)
        V.masses(p(-.42, .30, l * .95), s * .27)
        V.masses(p(1.95, .12, l * .34), s * .15 + .2)
        for a in np.linspace(.75, 2.2, dents):
            q, k = np.interp(a, [.75, 1.5, 2.2], [.56, .42, .22]), rng.uniform(.75, 1.25) * (1.35 if 1.6 < a < 1.95 else 1)
            T.trait([p(a, -.32, l * q), p(a, -.32 - .34 * k, l * q)], [e, e * .55])
            if a < 1.95:
                y = np.interp(a, [.4, 1.3, 2.0], [-.52 - ouvre * .5, -.55 - ouvre * 1.05, -.5 - ouvre * 1.5])
                T.trait([p(a, y, l * q * .9), p(a, y + .36 * k, l * q * .95)], [e, e * .55])
        if cornes:
            T.trait([p(-.55, .7, l * .5), p(-.9 - cornes * .25, 1.05, l * .85), p(-.6 - cornes * .8, 1.1 + cornes * .12, l * 1.0), p(-.5 - cornes * 1.05, 1.0 + cornes * .42, l * .85)], [s * .25, s * .2, s * .13, .5], k=1)


def _peindre_os(T, th, g, H):
    T.peindre(th["os"], lambda c: .52 + .25 * c.ny + .45 * c.bruit(6, 1) + .15 * np.clip(c.y / H, 0, 1), graine=g, lueurs=[(th["mousse"][0], .4, lambda c: (c.ny > .5) & (c.bruit(6, 3) > .15) & (c.y < H * .7))])


@famille(1.75, 6, 8)
def fossile(b, H, th, rng, g):
    """Squelette couché à demi enfoui : crâne dressé, cage thoracique, bassin, queue qui sort du sol, une patte."""
    T, V, a = Toile(b), Toile(b), rng.uniform(0, TAU)
    u, w = _dir(a), _dir(a + np.pi / 2)
    r, sens = H * .030 + .55, rng.choice([-1, 1])
    p = lambda s, h, l=0.: u * s * H + (0, H * h, 0) + w * l * H * sens
    s = H * .155 + 1
    tete = p(1.10, .52, .16)
    dos = T.trait([p(-1.55, -.12, .42), p(-1.1, .10, .22), p(-.62, .50, .02), p(-.1, .72, 0), p(.38, .62, 0), p(.72, .52, .05), p(1.02, .60, .14)], [.6, r * .7, r * 1.15, r * 1.25, r * 1.15, r, r], n=int(H * 1.6), t=(.5, .5))
    for i in range(0, len(dos) - 1, 2):                               # vertèbres : corps, épine, apophyses
        q = i / len(dos)
        k = np.interp(q, [0, .3, .55, .8, 1], [.35, 1, 1.15, .8, .6])
        T.masses(dos[i], r * 1.5 * k + .2)
        T.trait([dos[i], dos[i] + (0, r * 3.6 * k, 0) - u * r * .8], [r * .75, .5])
        T.trait([dos[i] - w * r * 2.1 * k, dos[i] + w * r * 2.1 * k], [.55, .55])
    for i, f in enumerate(np.linspace(-.42, .46, 8)):                 # côtes
        o = dos[int(np.argmin(np.abs((dos @ u) - f * H)))]
        k = H * .40 * np.sqrt(1 - (f / .74) ** 2)
        for c in (-1, 1):
            if rng.random() < .10:
                continue
            fin = -3 if rng.random() < .7 else o[1] * rng.uniform(.25, .5)
            T.trait([o, o + w * c * k * .72 + (0, H * .01, 0), o + w * c * k * 1.08 + (0, (fin - o[1]) * .5, 0) - u * H * .05, o + w * c * k * .60 + (0, fin - o[1], 0) - u * H * .09], [r * 1.05, r, r * .85, .55], t=(1, 0))
    for c in (-1, 1):                                                 # bassin et pattes
        h = p(-.60, .50) + w * c * H * .16
        T.masses(h, (r * 2.4, r * 1.6, r * 2.4), k=1)
        T.trait([h, h + w * c * H * .22 + u * H * .16 + (0, -H * .12, 0), h + w * c * H * .26 - u * H * .10 + (0, -H * .52, 0)], [r * 1.3, r, r * 1.1])
        e = p(.52, .46) + w * c * H * .22
        m = e + w * c * H * .20 - u * H * .12 + (0, -H * .30, 0)
        f = m + u * H * .30 + (0, -H * .14, 0)
        T.trait([dos[int(len(dos) * .72)], e, m], [r * .9, r * 1.2, r])
        T.trait([m, f], [r * .9, r * .7])
        for k in (-.5, 0, .5):
            T.trait([f, f + _dir(a + k) * H * .12 + (0, r, 0), f + _dir(a + k) * H * .2 - (0, r * 1.5, 0)], [r * .6, .55, .5])
    _crane(T, V, tete, _dir(a + .25 * sens), s, rng, .42, 1.7, max(4, int(s)))
    T.D = np.maximum(T.D, -V.D)
    T.deformer(.4, 3, g)
    _peindre_os(T, th, g, H)


@famille(1.7, 6, 8)
def crane(b, H, th, rng, g, ouvre=.55):
    """Crâne géant posé au sol, gueule ouverte, moussu, une corne brisée."""
    T, V, a = Toile(b), Toile(b), rng.uniform(0, TAU)
    s, u = H * .46, _dir(a)
    _crane(T, V, (-u * s * .55) + (0, s * (.75 + ouvre * .9), 0), u, s, rng, ouvre, 1.6, 9)
    T.D = np.maximum(T.D, -V.D)
    w = np.array([-u[2], 0, u[0]]) * rng.choice([-1, 1])
    bout = -u * s * 2.4 + w * s * .85 + (0, s * 2.6, 0)
    x, y, z = T.xyz()
    T.D = np.maximum(T.D, s * .75 + .8 * fbm(x, y, z, 3, 2, g) - np.sqrt((x - bout[0]) ** 2 + (y - bout[1]) ** 2 + (z - bout[2]) ** 2))
    T.deformer(H * .015 + .4, 6, g, 3, True)
    i = (np.abs(fbm(x, y / 2, z, H * .3, 3, g + 7)) < .012 + .15 / H) & (T.D > -1.1) & (T.D <= 0)
    T.D[i] = 9
    _peindre_os(T, th, g, H)
    fils(b, int(H * .6), H * .22, th["fil"], th["lueur"], rng, y_min=H * .3)


@famille(.95, 3, 6)
def fougere(b, H, th, rng, g, n=9):
    """Fougère arborescente : frondes arquées à folioles."""
    T, F = Toile(b), Toile(b)
    h0 = H * .28
    T.trait([(0, -2, 0), (0, h0, 0)], [H * .05 + .7, H * .04 + .6])
    for i in range(n):
        m = H * rng.uniform(.42, .72)
        _fronde(F, (0, h0, 0), TAU * i / n + rng.uniform(-.2, .2), H * rng.uniform(.62, .85), m * .8, m * .62, H * .17)
    T.peindre(th["bois"], lambda c: .5 + .5 * c.bruit(3), graine=g)
    F.peindre(th["feuille"], lambda c: .2 + .6 * c.t + .15 * c.ny + .2 * c.bruit(4, 1), mode="vide", graine=g)


@famille(.5, 3, 6)
def fleur_geante(b, H, th, rng, g, petales=7):
    """Fleur aux pétales recourbés, cœur lumineux, tige et feuilles."""
    T, P, C = Toile(b), Toile(b), Toile(b)
    d = _dir(rng.uniform(0, TAU)) * H * .1
    h = H * .7
    s = T.trait([(0, -2, 0), (-d[0], h * .45, -d[2]), (d[0], h, d[2])], [H * .035 + .7, H * .025 + .6, H * .03 + .7], t=(0, .6))
    for i in range(4):
        a, l = TAU * i / 4 + rng.uniform(-.4, .4), H * rng.uniform(.2, .32)
        for e in (-.5, 0, .5):
            T.trait([(0, h * .1, 0), _dir(a + e * .35) * l * .6 + (0, h * .1 + l * .55, 0), _dir(a + e * .15) * l * 1.2 + (0, h * .1 + l * .3, 0)], [.7, 1., .5], t=(.5, 1))
    c0 = s[-1]
    for rang, (R, m, n) in enumerate(((H * .37, .20, petales), (H * .27, .44, petales - 1), (H * .15, .62, petales - 2))):
        for i in range(n):
            a, k = TAU * (i + .5 * rang) / n + rng.uniform(-.08, .08), R * rng.uniform(.9, 1.1)
            q = np.linspace(0, 1, max(8, int(R * 1.6)))
            for e in np.linspace(-1, 1, max(7, int(R * 1.1) | 1)):       # nappe : large au milieu, pointue au bout, bord relevé
                l = np.sin(np.pi * np.clip(q * .86 + .10, 0, 1)) ** .8 * .62 * np.pi / n * 1.25
                A = a + e * l
                Y = H * m * (np.sin(q * np.pi * .62) * .62 - .30 * np.clip(q - .62, 0, 1) ** 1.3 * 2) + abs(e) ** 2 * R * .09
                P.trait(np.stack([c0[0] + np.cos(A) * k * q, c0[1] + Y, c0[2] + np.sin(A) * k * q], 1), [.72, .72], t=(0, 1), n=len(q) * 2)
    C.masses(c0 + (0, 1.2, 0), (H * .065 + .8, H * .06 + .8, H * .065 + .8))
    T.peindre(th["feuille"][:4], lambda c: .2 + .5 * c.t + .2 * c.ny, graine=g)
    P.peindre(th["petale"], lambda c: .02 + .9 * c.t + .15 * c.bruit(3, 1), grain=.6, graine=g)
    C.peindre([th["lueur"], "honeycomb_block", th["lueur"]], lambda c: .5 + .5 * c.bruit(2), graine=g)


@famille(.75, 4, 6)
def tronc_couche(b, H, th, rng, g):
    """Tronc abattu et creux, moussu, colonisé de petits champignons. La hauteur donne la longueur."""
    T, a = Toile(b), rng.uniform(0, TAU)
    u, r = _dir(a), H * .10 + 1.6
    w = _dir(a + np.pi / 2)
    c = T.trait([-u * H * .5 + (0, r * .75, 0), w * H * .03 + (0, r * .6, 0), u * H * .5 + (0, r * .5, 0)], [r * 1.15, r, r * .8])
    for i in range(6):
        d = _dir(rng.uniform(0, TAU), rng.uniform(-.2, .6))
        T.trait([c[0], c[0] - u * r * .9 + d * r * 1.7], [r * .4, .55], t=(0, 0))
    for i in range(3):
        k = int(rng.uniform(.3, .9) * (len(c) - 1))
        _branche(T, c[k], _dir(a + rng.choice([-1, 1]) * rng.uniform(.6, 1.2), .7), H * rng.uniform(.1, .2), r * .35, rng)
    T.deformer(.8, 3, g)
    V = Toile(b)
    V.trait([-u * H * .62 + (0, r * .75, 0), w * H * .03 + (0, r * .6, 0), u * H * .62 + (0, r * .5, 0)], [r * .74, r * .6, r * .46])
    T.D = np.maximum(T.D, -V.D)
    T.peindre(th["bois"], lambda k: .45 + .5 * k.bruit(3, 1) + .1 * k.ny, graine=g, lueurs=[(th["mousse"][i], .5, lambda k, i=i: (k.ny > .4) & (k.bruit(6, i) > -.05)) for i in range(2)])
    for i in range(7):
        k = c[int(rng.uniform(.05, .95) * (len(c) - 1))] + w * rng.uniform(-.7, .7) * r
        y = b.hauteur(k[0], k[2])
        if y is not None:
            h = int(rng.integers(1, 4))
            b.boite((round(k[0]), y + 1, round(k[2])), (round(k[0]), y + h, round(k[2])), "mushroom_stem")
            C = Toile(b, k - 5, k + (5, 12, 5))
            C.masses((round(k[0]), y + h + 1, round(k[2])), (1.6 + h * .3, .8, 1.6 + h * .3))
            C.peindre(th["chapeau"], lambda q: .6 + .3 * q.ny, mode="vide", graine=g + i)


# -- présentation --------------------------------------------------------------------------------------------------------------

def presentoir(assets, nom="presentoir", ecart=6, colonnes=None, sol="grass_block"):
    """Range des assets en rangs centrés sur un sol plat, comme un catalogue à parcourir en jeu. Sans colonnes : des rangs de largeur égale."""
    from .finition import raccorder
    large = [a.dim[0] + ecart for a in assets]
    cote = max(max(large), 1.1 * sum(l * (a.dim[2] + ecart) for l, a in zip(large, assets)) ** .5)
    rangs = [[]]
    for a, l in zip(assets, large):
        if rangs[-1] and (len(rangs[-1]) >= colonnes if colonnes else sum(q.dim[0] + ecart for q in rangs[-1]) + l * .6 > cote):
            rangs.append([])
        rangs[-1].append(a)
    X = max(sum(a.dim[0] + ecart for a in r) for r in rangs)
    cases, z = [], 0
    for r in rangs:
        prof, x = max(a.dim[2] for a in r), (X - sum(a.dim[0] + ecart for a in r)) // 2
        for a in r:
            cases.append((a, x - int(a.o[0]), z + prof // 2 - int(a.o[2]) - a.dim[2] // 2))
            x += a.dim[0] + ecart
        z += prof + ecart
    bas, haut = min(int(a.o[1]) for a in assets), max(int(a.o[1]) + a.dim[1] for a in assets)
    b = Build(nom, (-ecart, X), (min(bas, -2), haut), (-ecart, z))
    b.boite((-ecart, min(bas, -2), -ecart), (X, -1, z), "dirt")
    b.boite((-ecart, -1, -ecart), (X, -1, z), sol)
    for a, x, zz in cases:
        b.coller(a, x, 0, zz)
    raccorder(b)
    return b


def familles():
    """{nom: description} de toutes les familles."""
    return {k: inspect.getdoc(f).split("\n")[0] for k, f in FAMILLES.items()}


# chaque nom vaut pour les plantes et pour la pierre : asset("tour", 50, "foret") et asset("banian", 40, "gres") marchent tous deux
_PIERRE = {"foret": "mousse", "automne": "cuivre", "cerisier": "marbre", "feerie": "difforme", "crepuscule": "end", "braise": "cramoisi", "fauve": "gres", "savane": "badlands", "prisme": "end", "ambre": "basalte", "abysse": "sculk"}
for _n, _s in STYLES.items():
    THEMES[_n] = {**THEMES[_s["nature"]], **THEMES.get(_n, {}), **_s}
for _n, _s in _PIERRE.items():
    THEMES[_n] = {**STYLES[_s], **THEMES[_n], "nature": _n}

from . import assets_batis, lieux, statues  # noqa: E402,F401  (enregistrent leurs familles)
