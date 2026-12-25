"""Assets naturels et fantastiques : arbres, champignons, cristaux, coraux, roches, fossiles, grandes plantes.

    b = asset("banian", 48, "feerie", graine=3)          # un Build, pied en (0, 0, 0), racines sous le sol
    pack("jungle", [("banian", (30, 60), 4), ("champignon_disque", (12, 28), 3)], "feerie", dossier)

Une famille est une fonction (b, H, th, rng, g). Un thème donne les gammes de chaque rôle ; il se copie et se modifie librement."""
import inspect
from pathlib import Path

import numpy as np

from .bruit import blanc, fbm
from .build import Build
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
    os=["dripstone_block", "white_terracotta", "bone_block", "calcite", "smooth_quartz"], petale=["magenta_concrete", "magenta_wool", "pink_wool", "white_wool"], herbe=["short_grass", "fern"])
_BASE["roche"] = ["blackstone", "deepslate", "cobbled_deepslate", "tuff", "stone", "granite", "andesite", "stone"]


def theme(**roles):
    """Thème complet à partir de quelques rôles ; les autres viennent du thème forêt."""
    return {**_BASE, **roles}


THEMES = {
    "foret": theme(),
    "automne": theme(feuille=gamme(["#5a1a10", "#a03018", "#d87018", "#e8a820"], 8), bois=["dark_oak_wood", "spruce_wood", "dark_oak_planks", "mangrove_wood", "oak_wood"], lueur="ochre_froglight",
                     fil=["orange_stained_glass_pane"], chapeau=gamme(["#4a2414", "#a05020", "#d89040"], 7), petale=gamme(["#a03018", "#f0a020", "#f8d860"], 5), verre=_verre("red", "orange", "yellow", "white"),
                     coeur=["raw_gold_block", "ochre_froglight"]),
    "cerisier": theme(feuille=["pink_concrete", "pink_wool", "cherry_leaves", "cherry_leaves", "pink_wool", "cherry_leaves"], bois=["cherry_wood", "black_terracotta", "cherry_wood", "gray_terracotta", "purple_terracotta"],
                      lueur="pearlescent_froglight", fil=["pink_stained_glass_pane"], chapeau=gamme(["#8a2a5a", "#e080a8", "#f8d0e0"], 6)),
    "feerie": theme(feuille=["cyan_terracotta", "dark_prismarine", "warped_planks", "warped_wart_block", "warped_wart_block", "cyan_wool", "prismarine_bricks"],
                    bois=["black_terracotta", "gray_terracotta", "crimson_hyphae", "purple_terracotta", "warped_hyphae", "cyan_terracotta"], lueur="ochre_froglight", fil=["cyan_stained_glass_pane", "light_blue_stained_glass_pane"],
                    chapeau=["warped_planks", "warped_wart_block", "cyan_concrete", "cyan_wool", "light_blue_concrete"], taches=["pearlescent_froglight", "verdant_froglight"], lamelle=["light_blue_terracotta", "white_terracotta", "pearlescent_froglight"],
                    pied=["gray_terracotta", "light_gray_terracotta", "calcite", "bone_block"], verre=_verre("blue", "light_blue", "cyan", "white"), coeur=["sea_lantern", "prismarine_bricks"], corail=["black_concrete", "blue_concrete", "purple_concrete", "cyan_concrete", "cyan_wool", "prismarine_bricks"],
                    pointe=["prismarine_bricks", "verdant_froglight", "light_blue_wool", "sea_lantern"], roche=["black_concrete", "blackstone", "deepslate", "cyan_terracotta", "dark_prismarine", "warped_wart_block", "prismarine"],
                    veine=["sea_lantern", "verdant_froglight", "cyan_wool"], mousse=["dark_prismarine", "warped_wart_block", "prismarine", "prismarine_bricks"], petale=["cyan_concrete", "light_blue_concrete", "light_blue_wool", "white_wool"], herbe=["warped_roots", "nether_sprouts"]),
    "crepuscule": theme(feuille=["blue_concrete", "purple_concrete", "purple_concrete", "purple_wool", "purple_wool", "amethyst_block", "magenta_wool"],
                        bois=["black_terracotta", "crimson_hyphae", "purple_terracotta", "gray_terracotta", "blue_terracotta"], lueur="pearlescent_froglight", fil=["purple_stained_glass_pane", "magenta_stained_glass_pane"],
                        chapeau=["purple_concrete", "purple_wool", "magenta_concrete", "magenta_wool", "pink_wool"], taches=["pearlescent_froglight", "white_wool"], lamelle=["magenta_terracotta", "pink_terracotta", "pearlescent_froglight"],
                        verre=_verre("blue", "purple", "magenta", "pink", "white"), coeur=["amethyst_block", "pearlescent_froglight"],
                        corail=["black_concrete", "blue_concrete", "purple_concrete", "purple_concrete", "purple_wool", "magenta_concrete", "magenta_wool"], pointe=["magenta_stained_glass", "pink_wool", "orange_stained_glass", "ochre_froglight", "cherry_planks", "honeycomb_block", "pearlescent_froglight", "raw_gold_block", "bone_block", "lime_stained_glass"],
                        roche=["black_concrete", "blackstone", "obsidian", "blue_terracotta", "purple_terracotta", "amethyst_block"], veine=["pearlescent_froglight", "magenta_wool", "amethyst_block"], mousse=["purple_concrete", "purple_wool", "magenta_terracotta"],
                        petale=["purple_wool", "magenta_wool", "pink_wool", "white_wool"], herbe=["crimson_roots"]),
    "braise": theme(feuille=gamme(["#2a0a0a", "#7a1414", "#c02a20"], 6), bois=["black_concrete", "blackstone", "basalt", "polished_basalt", "gray_terracotta"], fil=["red_stained_glass_pane", "orange_stained_glass_pane"],
                    lamelle=["magma_block", "shroomlight"], verre=_verre("black", "red", "orange", "yellow"), coeur=["magma_block", "shroomlight"], roche=["black_concrete", "blackstone", "polished_blackstone", "smooth_basalt", "basalt", "tuff"], mousse=["black_wool", "gray_wool"],
                    herbe=["crimson_roots"]),
    "fauve": theme(feuille=["green_terracotta", "lime_terracotta", "yellow_terracotta", "end_stone_bricks", "end_stone"], bois=["black_terracotta", "brown_terracotta", "purple_terracotta", "orange_terracotta"], lueur="ochre_froglight",
                   fil=["yellow_stained_glass_pane"], roche=["blue_terracotta", "purple_terracotta", "brown_terracotta", "red_terracotta", "orange_terracotta", "acacia_planks"], mousse=["end_stone", "end_stone_bricks", "lime_terracotta", "lime_stained_glass"],
                   chapeau=["cyan_terracotta", "warped_planks", "warped_wart_block", "cyan_concrete"], herbe=["dead_bush"], verre=_verre("purple", "orange", "yellow", "lime"), coeur=["honeycomb_block", "ochre_froglight"]),
    "givre": theme(feuille=["cyan_terracotta", "light_blue_terracotta", "light_blue_concrete", "light_blue_wool", "white_wool", "snow_block"], bois=["gray_terracotta", "light_gray_terracotta", "calcite", "white_concrete"],
                   lueur="sea_lantern", fil=["light_blue_stained_glass_pane", "white_stained_glass_pane"], chapeau=["light_blue_terracotta", "light_blue_concrete", "light_blue_wool", "white_wool"], verre=_verre("blue", "light_blue", "light_blue", "white"),
                   coeur=["blue_ice", "sea_lantern"], corail=["blue_concrete", "blue_ice", "light_blue_concrete", "packed_ice", "light_blue_wool", "snow_block"], pointe=["snow_block", "white_wool", "sea_lantern"],
                   roche=["deepslate", "tuff", "andesite", "diorite", "calcite", "snow_block"], mousse=["snow_block", "white_wool"], veine=["blue_ice", "sea_lantern"], petale=["light_blue_wool", "white_wool", "snow_block"]),
}


THEMES.update({
    "prisme": {**THEMES["crepuscule"], "verre": [f"{c}_stained_glass" for c in ("purple", "red", "orange", "yellow", "lime", "light_blue", "white")], "coeur": ["ochre_froglight", "honeycomb_block", "pearlescent_froglight"]},
    "ambre": {**THEMES["braise"], "corail": ["brown_terracotta", "orange_terracotta", "yellow_terracotta", "honeycomb_block", "yellow_wool"], "pointe": ["bone_block", "ochre_froglight", "white_wool"]},
    "pale": {**THEMES["fauve"], "feuille": ["light_gray_terracotta", "white_terracotta", "bone_block", "white_wool"]},
    "abysse": {**THEMES["feerie"], "feuille": ["blue_terracotta", "blue_concrete", "blue_wool", "cyan_terracotta", "light_blue_terracotta", "light_blue_wool"], "bois": ["black_terracotta", "blue_terracotta", "black_concrete", "gray_terracotta", "purple_terracotta"],
               "fil": ["orange_stained_glass_pane", "yellow_stained_glass_pane", "chain"], "lueur": "shroomlight"},
})


def famille(largeur, bas=5, marge=6):
    """largeur : demi-emprise en part de la hauteur."""
    def d(f):
        FAMILLES[f.__name__], _ENCOMBREMENT[f.__name__] = f, (largeur, bas, marge)
        return f
    return d


def asset(nom, hauteur, th="foret", graine=0, version_mc=None, **options):
    """Construit un asset, le nettoie et le rogne. th : nom de thème ou dictionnaire de rôles. options : réglages propres à la famille."""
    from .finition import finir
    f, (l, bas, marge) = FAMILLES[nom], _ENCOMBREMENT[nom]
    th = THEMES[th] if isinstance(th, str) else th
    R = int(hauteur * l + marge)
    b = Build(f"{nom}_{hauteur}", (-R, R), (-bas, int(hauteur * 1.18) + 8), (-R, R), version_mc, graine=graine)
    f(b, float(hauteur), th, np.random.default_rng((graine * 7919 + hauteur * 31 + sum(map(ord, nom))) & 0xFFFFFFFF), graine, **options)
    _seul_tenant(b)
    finir(b, miettes=0)
    return rogner(b)


def rogner(b):
    lo, hi = b.limites()
    r = b.calque()
    r.etats, r._i, r.o = list(b.etats), dict(b._i), np.array(b.o) + lo
    r.a = b.a[tuple(slice(l, h + 1) for l, h in zip(lo, hi))].copy()
    r.dim = r.a.shape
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


@famille(.62, 6)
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
    for i in range(5):
        p = axe[int(rng.uniform(.5, 1) * (len(axe) - 1))] if i else axe[-1]
        _ramifier(T, p, _dir(rng.uniform(0, TAU) if i else 0, rng.uniform(.5, 1.4)), H * rng.uniform(.18, .27), r * .5, niveaux - 1, rng, .4, .8, raccourci=.72)
    _ecorce(T, b, th, g, H, mousse=.3)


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


# -- champignons --------------------------------------------------------------------------------------------------------

def _chapeau(T, c, R, haut, profil, incl, rng, creux=.62, ondule=.08):
    """Chapeau de révolution incliné. profil : rayon relatif (0 en haut, 1 au bord) -> hauteur relative. T.T : 0 dessous, 1 dessus."""
    ax, az = incl
    ph = rng.uniform(0, TAU, 3)
    lx, lz = np.array([1, -ax, 0]) / np.hypot(1, ax), np.array([0, -az, 1]) / np.hypot(1, az)
    n = np.cross(lz, lx)

    def f(x, y, z):
        p = np.stack([x - c[0], y - c[1], z - c[2]], -1)
        u, v, w = p @ lx, p @ n, p @ lz
        a = np.arctan2(w, u)
        q = np.hypot(u, w) / (R * (1 + ondule * (np.sin(3 * a + ph[0]) + .6 * np.sin(5 * a + ph[1]))))
        dessus = haut * np.interp(q, *profil)
        dessous = dessus * creux - np.maximum(1.3, haut * .10)
        e = np.maximum(v - dessus, dessous - v)
        return np.maximum(e * .7, (q - 1) * R * .7)

    def t(x, y, z):
        p = np.stack([x - c[0], y - c[1], z - c[2]], -1)
        q = np.hypot(p @ lx, p @ lz) / R
        d = haut * np.interp(q, *profil)
        return np.clip((p @ n - d * creux) / np.maximum(d * (1 - creux), 1.5), 0, 1)
    T.forme(f, t)
    return lx, n, lz


_PROFILS = {"cone": ([0, .12, .35, .7, .92, 1], [1, .93, .66, .28, .06, -.10]), "plat": ([0, .4, .75, .93, 1], [1, .9, .55, .1, -.25]), "cloche": ([0, .3, .62, .86, 1], [1, .92, .66, .2, -.18]),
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
    lx, n, lz = _chapeau(C, c, R, haut, _PROFILS[chapeau], inc, rng, .62 if chapeau != "disque" else .35)
    C.deformer(.7, 6, g)
    P.deformer(.8, 3.5, g + 2, etire=4.)
    P.peindre(th["pied"], lambda k: .25 + .45 * k.t + .3 * k.bruit(4, 1, 5.) + .1 * k.ny, graine=g)

    def polaire(k):
        p = np.stack([k.x - c[0], k.y - c[1], k.z - c[2]], -1)
        return np.arctan2(p @ lz, p @ lx), np.hypot(p @ lx, p @ lz) / R

    lam = th["lamelle"]
    C.peindre(th["chapeau"], lambda k: .55 + .32 * k.ny - .30 * polaire(k)[1] + .26 * k.bruit(6, 3) + (.35 * (polaire(k)[1] > .9) if chapeau == "disque" else 0), graine=g + 1, grain=1.)
    m = (C.D <= 0) & (C.T < .28)                                     # lamelles rayonnantes sous le chapeau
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
    """Coupe évasée à bord relevé, portée par un pied en tromperie."""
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
    teinte = (np.argmax(face, 0) * 7 % cotes) / cotes
    clair = lambda c: teinte[c.x - T.lo[0], c.y - T.lo[1], c.z - T.lo[2]]
    T.peindre(th["verre"], lambda c: .02 + .8 * c.t + .28 * (clair(c) - .4) + .12 * c.bruit(4, 1), grain=.9, graine=g)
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
    a, L, e = rng.uniform(0, TAU), H * .36, max(H * .035, 1.2)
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
    """Corail digité géant : socle sombre, doigts qui se divisent et finissent en éclats lumineux."""
    T, r = Toile(b), H * .058 + .7
    bras = int(rng.integers(3, 5))
    for i in range(bras):
        a = TAU * i / bras + rng.uniform(-.35, .35)
        o, d = _dir(a) * H * .06, _dir(a) * H * rng.uniform(.13, .22)
        h1 = H * rng.uniform(.30, .42)
        c = T.trait([o - (0, 4, 0), o + d * .4 + (0, h1 * .35, 0), o + d * 1.15 + (0, h1 * .75, 0), o + d * 1.2 + (0, h1, 0)], [r * 1.9, r * 1.4, r * 1.1, r], t=(0, .42), k=r * .7)
        m = int(rng.integers(2, 5))
        for j in range(m):
            a2 = a + TAU * j / m + rng.uniform(-.4, .4)
            e = _dir(a2) * H * rng.uniform(.07, .15)
            s = c[-1] - (0, rng.uniform(0, .06) * H, 0)
            l = H * rng.uniform(.26, .5) * (1. if j else 1.15)
            l = min(l, H * 1.02 - s[1])
            c2 = T.trait([s, s + e * .9 + (0, l * .28, 0), s + e * 1.35 + (0, l * .65, 0), s + e * 1.05 + (0, l, 0)], [r * .8, r * .66, r * .55, .75], t=(.42, 1), k=r * .4)
            for k in range(int(rng.integers(1, 4))):
                q = c2[int(rng.uniform(.3, .75) * (len(c2) - 1))]
                f, l2 = _dir(a2 + rng.uniform(-1.9, 1.9)) * H * rng.uniform(.035, .07), l * rng.uniform(.2, .42)
                T.trait([q, q + f + (0, l2 * .35, 0), q + f * 1.25 + (0, l2, 0)], [r * .5, r * .42, .6], t=(.66, 1), k=r * .25)
    for i in range(9):                                              # rejets au pied
        a, q, l = rng.uniform(0, TAU), H * rng.uniform(.14, .34), H * rng.uniform(.10, .30)
        T.trait([_dir(a) * q - (0, 3, 0), _dir(a) * q * 1.1 + (0, l * .5, 0), _dir(a) * q * 1.25 + (0, l, 0)], [r * .75, r * .55, .6], t=(.05, .55), k=1)
    T.deformer(1.2, 4, g)
    T.effilocher(.75, g)
    T.peindre(th["corail"], lambda c: .04 + 1.3 * c.t + .30 * c.bruit(6, 1) + .14 * c.ny, grain=1.4, graine=g)
    T.D[T.T + .16 * fbm(*T.xyz(), 5, 2, g + 9) < .60] = 9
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
                if b.lire(c[0] + dx, c[1], c[2] + dz) != "air":
                    b.poser(c[0] + dx, c[1], c[2] + dz, th["lueur"])


@famille(.62, 4, 8)
def corail_eventail(b, H, th, rng, g):
    """Gorgone : éventail plat finement ramifié."""
    T, a = Toile(b), rng.uniform(0, TAU)
    u, r = _dir(a), H * .04 + .5

    def pousse(p, ang, l, q, n):
        e = p + (u * np.sin(ang) + np.array([0, np.cos(ang), 0])) * l + _dir(a + np.pi / 2) * rng.uniform(-.06, .06) * l
        T.trait([p, (p + e) / 2 + u * rng.uniform(-.08, .08) * l, e], [q, q * .85, max(q * .7, .55)], t=(1 - n / 6, 1 - (n - 1) / 6), k=.6)
        if n > 1:
            for s in (-1, 1) if n < 5 else (-1, 0, 1):
                pousse(e, ang + s * rng.uniform(.3, .62), l * rng.uniform(.68, .86), max(q * .72, .6), n - 1)
    pousse(np.array([0, -2., 0]), 0., H * .27, r * 1.5, 6)
    T.masses((0, 0, 0), (H * .1 + 1, 2, H * .1 + 1))
    T.peindre(th["corail"], lambda c: .15 + .8 * c.t + .25 * c.bruit(4, 1), graine=g, lueurs=[(th["pointe"][0], .35, lambda c: c.t > .92)])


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


@famille(.62, 5, 6)
def rocher_fendu(b, H, th, rng, g):
    """Bloc craquelé dont les fissures luisent."""
    T = Toile(b)
    for i in range(5):
        p = _dir(TAU * i / 5 + rng.uniform(-.5, .5)) * H * rng.uniform(.05, .26) * (i > 0) + (0, H * (.42 if i == 0 else rng.uniform(.1, .35)), 0)
        T.masses(p, H * rng.uniform(.2, .32) * np.array([1.05, 1.5 if i == 0 else 1.1, 1.05]), k=2)
    T.deformer(H * .05 + .5, H * .25 + 2, g, 2, True)
    i = np.nonzero(np.abs(T.D) < 3)                                  # diagramme de Voronoï : frontières = fissures
    n = 60
    s = rng.uniform(-1, 1, (n, 3)) * (H * .5, H * .55, H * .5) + (0, H * .45, 0)
    from scipy.spatial import cKDTree
    p = np.stack([k + l for k, l in zip(i, T.lo)], 1).astype(float)
    p += 1.1 * np.stack([fbm(*p.T, 4, 2, g + k) for k in range(3)], 1)
    d, _ = cKDTree(s).query(p, 2)
    f = d[:, 1] - d[:, 0]
    V = Toile(b)
    fissure = np.zeros(T.D.shape, bool)
    fissure[i] = f < 1.15 * min(1, H / 26)
    V.D[:] = np.where(fissure & (T.D <= -.8), -1, 9)
    T.D[fissure & (T.D > -.8)] = 9
    _peindre_roche(T, th, g, H, .15)
    V.peindre(th["veine"], lambda c: .3 + .7 * c.bruit(4, 1) + .2, grain=1.4, graine=g)


# -- fossiles et plantes ------------------------------------------------------------------------------------------------

@famille(1.5, 6, 8)
def fossile(b, H, th, rng, g):
    """Cage thoracique à demi enfouie, vertèbres, crâne posé au bout du cou."""
    T, a = Toile(b), rng.uniform(0, TAU)
    u, w = _dir(a), _dir(a + np.pi / 2)
    L, r = H * 1.05, H * .032 + .55
    dos = lambda s: u * s * L + (0, H * (.92 - .62 * s * s) - 1.5, 0) + w * np.sin(s * 2.2) * H * .1
    for s in np.linspace(-1, 1, int(L / 1.7)):
        T.masses(dos(s), r * 1.6 * (1.1 - .45 * abs(s)))
        T.trait([dos(s), dos(s) + (0, r * 3.2 * (1.1 - .6 * abs(s)), 0)], [r * .8, .5])
    for s in np.linspace(-.62, .62, 8):
        o, k = dos(s), H * .46 * np.sqrt(1 - .75 * s * s)
        for c in (-1, 1):
            if rng.random() < .12:
                continue
            bas = -3 if rng.random() < .7 else o[1] * .4
            T.trait([o, o + w * c * k * .8 + (0, -H * .06, 0), o + w * c * k * 1.12 + (0, (bas - o[1]) * .55, 0) - u * H * .05, o + w * c * k * .62 + (0, bas - o[1], 0) - u * H * .08], [r * 1.15, r * 1.1, r * .9, .55], t=(1, 0))
    q = dos(1.) + u * H * .3
    q[1] = max(H * .13, 1.5)
    T.trait([dos(1.), q - u * H * .12 + (0, H * .06, 0)], [r * 1.4, r * 1.3])
    s = H * .16 + 1
    T.masses([q + (0, s * .25, 0), q + u * s * .95, q + u * s * 1.7], [(s, s * .85, s), (s * .75, s * .55, s * .75), (s * .5, s * .36, s * .5)], k=2)
    V = Toile(b)
    for c in (-1, 1):
        V.masses(q + u * s * .55 + w * c * s * .72 + (0, s * .42, 0), s * .36)
    T.D = np.maximum(T.D, -V.D)
    T.deformer(.5, 3, g)
    T.peindre(th["os"], lambda c: .5 + .25 * c.ny + .5 * c.bruit(5, 1) + .15 * np.clip(c.y / H, 0, 1), graine=g, lueurs=[(th["mousse"][0], .4, lambda c: (c.ny > .5) & (c.bruit(6, 3) > .15) & (c.y < H * .6))])


@famille(.95, 3, 6)
def fougere(b, H, th, rng, g, n=9):
    """Fougère arborescente : frondes arquées à folioles."""
    T, F = Toile(b), Toile(b)
    h0 = H * .28
    T.trait([(0, -2, 0), (0, h0, 0)], [H * .05 + .7, H * .04 + .6])
    for i in range(n):
        a, l = TAU * i / n + rng.uniform(-.2, .2), H * rng.uniform(.62, .85)
        m = H * rng.uniform(.42, .72)
        d, w = _dir(a), _dir(a + np.pi / 2)
        c = F.trait([(0, h0, 0), d * l * .3 + (0, h0 + m * .75, 0), d * l * .7 + (0, h0 + m * .85, 0), d * l + (0, h0 + m * .3, 0)], [.75, .65, .6, .5], t=(0, 1))
        for k in range(2, len(c)):
            q = k / len(c)
            e = H * .17 * np.sin(np.pi * min(q * 1.1, 1)) + .6
            for s in (-1, 1):
                F.trait([c[k], c[k] + w * s * e + d * e * .35 - (0, e * .35, 0)], [.62, .5], t=(q, 1))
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
    for rang, (R, m, n) in enumerate(((H * .34, .28, petales), (H * .22, .62, petales - 2))):
        for i in range(n):
            a = TAU * (i + .5 * rang) / n
            for e in np.linspace(-1, 1, 7):
                v = _dir(a + e * .34)
                l = R * (1 - .22 * e * e)
                P.trait([c0, c0 + v * l * .55 + (0, H * m * .42, 0), c0 + v * l * .95 + (0, H * m * .5, 0), c0 + _dir(a + e * .16) * l * 1.18 + (0, H * m * .28, 0)], [.8, .8, .72, .55], t=(0, 1), n=10)
    C.masses(c0 + (0, 1.2, 0), (H * .065 + .8, H * .06 + .8, H * .065 + .8))
    T.peindre(th["feuille"][:4], lambda c: .2 + .5 * c.t + .2 * c.ny, graine=g)
    P.peindre(th["petale"], lambda c: .02 + .9 * c.t + .15 * c.bruit(3, 1), grain=.6, graine=g)
    C.peindre([th["lueur"], "honeycomb_block", th["lueur"]], lambda c: .5 + .5 * c.bruit(2), graine=g)


@famille(.75, 4, 6)
def tronc_couche(b, H, th, rng, g):
    """Tronc abattu et creux, moussu, colonisé de petits champignons. La hauteur donne la longueur."""
    T, a = Toile(b), rng.uniform(0, TAU)
    u, r = _dir(a), H * .085 + 1.4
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


# -- packs --------------------------------------------------------------------------------------------------------------

def presentoir(assets, nom="presentoir", ecart=6, colonnes=None, sol="grass_block"):
    """Range des assets en grille sur un sol plat, comme un catalogue à parcourir en jeu."""
    n = colonnes or max(1, int(np.ceil(np.sqrt(len(assets)))))
    cases, z = [], 0
    for i in range(0, len(assets), n):
        rang = assets[i:i + n]
        prof, x = max(a.dim[2] for a in rang), 0
        for a in rang:
            cases.append((a, x - int(a.o[0]), z + prof // 2 - int(a.o[2]) - a.dim[2] // 2))
            x += a.dim[0] + ecart
        z += prof + ecart
    X = max(p[1] + int(p[0].o[0]) + p[0].dim[0] for p in cases)
    bas, haut = min(int(a.o[1]) for a in assets), max(int(a.o[1]) + a.dim[1] for a in assets)
    b = Build(nom, (-ecart, X + ecart), (min(bas, -2), haut), (-ecart, z))
    b.boite((-ecart, min(bas, -2), -ecart), (X + ecart, -1, z), "dirt")
    b.boite((-ecart, -1, -ecart), (X + ecart, -1, z), sol)
    for a, x, zz in cases:
        b.coller(a, x, 0, zz)
    return b


def pack(nom, recette, dossier, th="foret", versions=("1.21",), formats=("schem",), graine=0):
    """Fabrique un pack. recette : [(famille, (h_min, h_max), nombre) ou (famille, (h_min, h_max), nombre, thème)].
    Écrit un schematic par asset, <nom>_catalogue avec tous les assets alignés, et liste.csv. Renvoie (assets, catalogue, lignes)."""
    from .export import exporter
    d, assets, lignes = Path(dossier), [], ["fichier,famille,theme,largeur,hauteur,profondeur,racines_sous_le_sol,blocs"]
    for r in recette:
        fam, (h0, h1), n = r[:3]
        t = r[3] if len(r) > 3 else th
        for i in range(n):
            h = int(round(h0 + (h1 - h0) * (i / max(n - 1, 1))))
            a = asset(fam, h, t, graine + 17 * i + 1)
            a.nom = f"{fam}_{t if isinstance(t, str) else 'perso'}_{i + 1:02d}"
            assets.append(a)
            exporter(a, d, versions, formats)
            lignes.append(f"{a.nom},{fam},{t if isinstance(t, str) else 'perso'},{a.dim[0]},{a.dim[1] + int(a.o[1])},{a.dim[2]},{-int(a.o[1])},{int((a.a != 0).sum())}")
    cat = presentoir(assets, f"{nom}_catalogue")
    exporter(cat, d, versions, formats)
    d.mkdir(parents=True, exist_ok=True)
    (d / "liste.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return assets, cat, lignes


def familles():
    """{nom: description} de toutes les familles."""
    return {k: inspect.getdoc(f).split("\n")[0] for k, f in FAMILLES.items()}
