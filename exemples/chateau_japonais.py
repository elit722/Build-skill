"""Bâtiment, style japonais Azuchi-Momoyama : donjon à cinq toits sur soubassement cyclopéen, douves, porte et cerisiers.

Montre : fruit courbe des murailles, toits à coins relevés avec chevrons et tuiles faîtières, pignons chidori et karahafu, dégradé de laque et de tuiles."""
import numpy as np

from buildkit import Build, finir, melange
from buildkit.archi import facades, murs, toit
from buildkit.bruit import fbm
from buildkit.build import OPPOSE
from buildkit.decor import barque
from buildkit.matieres import par_pente, peau
from buildkit.patine import lierre, nuancer
from buildkit.sdf import Forme
from buildkit.terrain import arbre, bord, grille, poser_relief, rocher, semer

EXPORT = dict(versions=["1.21"], formats=("schem",), face=0, socle=True, enterre=True, mur_max=14, coupe="x",
              plans=dict(porte=dict(azimut=22, elevation=14, zoom=3.2, cible=(0, 14, 16))))
EAU = -2


def muraille(b, x0, z0, x1, z1, y0, h, fruit):
    """Ishigaki : muraille de gros blocs, dont la pente se redresse vers le haut."""
    def f(x, y, z):
        t = np.clip((y - y0) / h, 0, 1)
        e = fruit * (1 - t) ** 1.9
        d = np.maximum(np.maximum(x0 - e - x, x - x1 - e), np.maximum(z0 - e - z, z - z1 - e))
        return np.maximum(np.maximum(d, y - y0 - h + .5), y0 - y - .5) + .55 * fbm(x, y, z, 3.2, 2, 5)
    b.sculpter(Forme(f, (x0 - fruit - 2, y0, z0 - fruit - 2), (x1 + fruit + 2, y0 + h, z1 + fruit + 2)), "stone")
    # chaînes d'angle en longues pierres alternées
    for v in range(h):
        e = round(fruit * (1 - v / h) ** 1.9)
        for sx, X in ((-1, x0 - e), (1, x1 + e)):
            for sz, Z in ((-1, z0 - e), (1, z1 + e)):
                long = 3 if (v // 2) % 2 else 1
                b.boite((X, y0 + v, Z), (X - sx * long, y0 + v, Z), "polished_andesite")
                b.boite((X, y0 + v, Z), (X, y0 + v, Z - sz * (4 - long)), "polished_andesite")


def pignon(b, m, u, v, largeur, d0, d1, courbe=False):
    """Pignon décoratif posé sur un toit : chidori-hafu (droit) ou karahafu (courbe)."""
    n = largeur // 2
    for i in range(-n, n + 1):
        t = abs(i) / n
        h = (n * .62 * (np.cos(np.pi * t) + 1) / 2 + .6 * (t > .85)) if courbe else (n - abs(i)) * .86 + .9 * max(t - .75, 0) * 4
        k = int(np.floor(h))
        for d in range(d0, d1 + 1):
            for q in range(k):
                m.poser(u + i, v + q, d, "white_concrete" if d >= d1 - 1 else "dark_prismarine")
            bout = d == d1
            f = "dr" if i < 0 else "g"
            if abs(i) > 0 and (not courbe or .15 < t < .85):
                m.poser(u + i, v + k, d, f"{'dark_oak' if bout else 'dark_prismarine'}_stairs[facing={f}]")
            else:
                m.poser(u + i, v + k, d, "dark_oak_slab[type=bottom]" if bout and courbe else "dark_oak_planks" if bout else "dark_prismarine")
        if k > 1:
            m.poser(u + i, v + k - 1, d1, "dark_oak_planks")
            if k > 3 and i % 2 == 0:
                m.boite(u + i, v, d1, u + i, v + k - 2, d1, "stripped_dark_oak_log[axis=y]")
    s = v + int(np.floor(n * (.62 if courbe else .86)))
    m.poser(u, s - 1, d1, "gold_block")
    for d in range(d0, d1 + 1):
        m.poser(u, s + 1, d, "dark_prismarine_slab[type=bottom]")
    m.poser(u, s + 1, d1, "gold_block")
    if n > 3:
        m.poser(u, s - 3, d1, "raw_gold_block")


def niveau(b, x0, z0, x1, z1, y, h, sombre, balcon=False):
    """Un étage : ossature noire en saillie, enduit blanc, fenêtres à barreaux, soubassement de planches."""
    murs(b, x0, z0, x1, z1, y, h, "white_concrete")
    b.boite((x0, y - 1, z0), (x1, y - 1, z1), "spruce_planks")
    for f, m in facades(b, x0, z0, x1, z1, y).items():
        L = m.l
        m.boite(0, 0, 0, L - 1, sombre - 1, 0, "dark_oak_planks")
        for u in range(0, L):
            if u % 2 == 0:
                m.boite(u, 0, 1, u, sombre - 1, 1, "dark_oak_trapdoor[facing=ext,open=true,half=bottom]")
        m.boite(-1, sombre, 1, L, sombre, 1, "dark_oak_slab[type=bottom]")
        c = (L - 1) / 2
        n = max(1, round(L / 7))
        for k in range(n):
            u = round(c + (k - (n - 1) / 2) * (L - 3) / n)
            for q in (-1, 0, 1):
                m.boite(u + q, sombre + 1, 0, u + q, h - 2, 0, "air")
                m.boite(u + q, sombre + 1, -1, u + q, h - 2, -1, "ochre_froglight" if q == 0 else "stripped_birch_wood")
                m.boite(u + q, sombre + 1, 0, u + q, h - 2, 0, "dark_oak_fence")
            m.boite(u - 2, h - 1, 1, u + 2, h - 1, 1, "dark_oak_slab[type=top]")
            for q in (-2, 2):
                m.boite(u + q, sombre + 1, 0, u + q, h - 1, 0, "stripped_dark_oak_log[axis=y]")
        for u in (0, L - 1):
            m.boite(u, 0, 0, u, h - 1, 0, "dark_oak_log[axis=y]")
        # chevrons sous le toit
        for u in range(-1, L + 1):
            m.poser(u, h - 1, 1, "stripped_spruce_log[axis=d]" if u % 2 else "dark_oak_stairs[facing=int,half=top]", True)
            if u % 2:
                m.poser(u, h - 1, 2, "spruce_trapdoor[facing=ext,half=top]", True)
        if balcon:
            m.boite(-2, -1, 1, L + 1, -1, 2, "spruce_slab[type=top]")
            m.boite(-2, 0, 2, L + 1, 0, 2, "crimson_fence")
            for u in range(-2, L + 2, 4):
                m.poser(u, 0, 2, "stripped_crimson_stem[axis=y]")
                m.poser(u, 1, 2, "gold_block" if u in (-2, L + 1) else "dark_oak_slab")


def toiture(b, x0, z0, x1, z1, y, debord, montee, releve, prof=None):
    """Jupe de toit entre deux étages, ou toit complet (prof=None)."""
    f = lambda d, D, p: np.where(d <= (prof or 99), p * (.35 * d + .65 * d ** 1.55 / max((prof or D), 1) ** .55), p * ((prof or D) * 1.0))
    haut = toit(b, x0, z0, x1, z1, y, "dark_prismarine", "croupe", montee, f, "dark_prismarine_stairs", "dark_prismarine_slab", debord, releve)
    X0, Z0, X1, Z1 = x0 - debord, z0 - debord, x1 + debord, z1 + debord
    for x, z, sx, sz in ((X0, Z0, -1, -1), (X1, Z0, 1, -1), (X0, Z1, -1, 1), (X1, Z1, 1, 1)):        # arêtiers dorés et clochettes
        hy = b.hauteur(x, z)
        b.poser(x, hy + 1, z, "dark_prismarine_slab[type=bottom]")
        b.poser(x + sx, hy + 1, z, "dark_oak_stairs[facing=%s,half=top]" % ("west" if sx > 0 else "east"))
        b.poser(x, hy + 1, z + sz, "dark_oak_stairs[facing=%s,half=top]" % ("north" if sz > 0 else "south"))
        bas = next(v for v in range(hy, hy - 6, -1) if b.nom_en(x, v - 1, z) == "air")
        b.poser(x, bas - 1, z, "lantern[hanging=true]")
        for i in range(1, debord + (prof or 0) + 1):                 # arêtier : tuiles noires dans le plan du toit
            px, pz = x - sx * i, z - sz * i
            q = b.hauteur(px, pz)
            if q is not None and y <= q <= haut and b.nom_en(px, q, pz).startswith("dark_prismarine"):
                b.poser(px, q, pz, "polished_blackstone")
                b.poser(px, q + 1, pz, "polished_blackstone_slab[type=bottom]")
    # rive claire sous l'égout
    for fa, m in facades(b, X0, Z0, X1, Z1, y).items():
        for u in range(3, m.l - 3):
            x, _, z = m.monde(u, 0, 0)
            q = next((v for v in range(y - 1, y + 5) if b.nom_en(x, v, z) != "air"), None)
            if q is not None:
                b.poser(x, q - 1, z, m.etat("dark_oak_trapdoor[facing=ext,half=top]" if u % 2 else "stripped_spruce_log[axis=d]"), True)
    return haut


def construire():
    b = Build("chateau_japonais", (-58, 58), (-9, 92), (-52, 64), graine=9)
    X, Z = grille(b)
    # -- terrain : île du château, douves, rive sud -----------------------------------------------------------------------
    h = -1 + 1.2 * np.clip(fbm(X, 0, Z, 22, 3, 2) + .25, 0, 1) * bord(b, 8)
    douve = np.clip(1 - np.abs(np.hypot(np.maximum(np.abs(X) - 22, 0), np.maximum(np.abs(Z + 4) - 18, 0)) - 14 - 1.6 * fbm(X, 0, Z, 14, 2, 4)) / 7.5, 0, 1)
    h = h - 7 * douve ** .7
    herbe = melange({"grass_block": 8, "moss_block": 2}, 7)
    poser_relief(b, h, peau(par_pente(herbe, melange({"coarse_dirt": 1, "gravel": 1}, 3), "stone"), "dirt", "stone"), eau=EAU + .5, fond=-9,
                 lit=melange({"gravel": 2, "clay": 1, "sand": 1, "mossy_cobblestone": 1}, 5))
    # -- soubassements en deux paliers ------------------------------------------------------------------------------------
    muraille(b, -27, -25, 27, 17, -6, 13, 6)
    b.boite((-26, 6, -24), (26, 6, 16), "stone")
    b.boite((-26, 7, -24), (26, 7, 16), melange({"gravel": 3, "andesite": 1, "stone": 1}, 5))
    muraille(b, -15, -19, 15, 5, 6, 13, 5)
    b.boite((-14, 18, -18), (14, 18, 4), "spruce_planks")
    for x0, z0, x1, z1 in ((-27, -25, 27, 17),):                       # muret crépi à toit de tuiles, meurtrières
        for f, m in facades(b, x0, z0, x1, z1, 7).items():
            for u in range(m.l):
                if f == "south" and abs(u - 27) < 5:
                    continue
                m.boite(u, 0, 0, u, 2, 0, "white_concrete" if u % 6 else "stripped_dark_oak_log[axis=y]")
                m.poser(u, 0, 0, "dark_oak_planks")
                if u % 6 == 3:
                    m.poser(u, 1, 0, "dark_oak_trapdoor[facing=ext,half=top]" if u % 12 == 3 else "stone_brick_wall")
                m.poser(u, 3, 0, "dark_prismarine")
                m.poser(u, 3, 1, "dark_prismarine_stairs[facing=int]")
                m.poser(u, 3, -1, "dark_prismarine_stairs[facing=ext]", True)
                m.poser(u, 4, 0, "dark_prismarine_slab")

    # -- donjon ---------------------------------------------------------------------------------------------------------------
    etages = [(14, 11, 8, 3), (11, 9, 7, 3), (9, 7, 6, 2), (7, 5, 6, 2), (5, 4, 6, 1)]
    y, zc = 19, -7
    for i, (dx, dz, hh, so) in enumerate(etages):
        niveau(b, -dx, zc - dz, dx, zc + dz, y, hh, so, balcon=i == 4)
        dernier = i == len(etages) - 1
        dep = 0 if dernier else dx - etages[i + 1][0]
        t = y + hh
        if not dernier:
            toiture(b, -dx, zc - dz, dx, zc + dz, t, 4, .72, 2.4, 4 + dep)
        else:
            toiture(b, -dx, zc - dz, dx, zc + dz, t, 4, 1.05, 3.2)
        fs = facades(b, -dx, zc - dz, dx, zc + dz, t)
        if i in (0, 2):
            for f in ("south", "north"):
                pignon(b, fs[f], dx, 1, 13 if i == 0 else 9, -3, 3)
            for f in ("east", "west"):
                pignon(b, fs[f], dz, 1, 9 if i == 0 else 7, -2, 3)
        if i == 1:
            for f in ("south", "north"):
                for u in (4, 2 * dx - 4):
                    pignon(b, fs[f], u, 1, 7, -2, 3)
            pignon(b, fs["south"], dx, 0, 9, -1, 4, courbe=True)
            pignon(b, fs["north"], dx, 0, 9, -1, 4, courbe=True)
        if i == 3:
            for f in ("south", "north"):
                pignon(b, fs[f], dx, 0, 9, -1, 4, courbe=True)
        if not dernier:
            m2 = etages[i + 1]
            y = t + int(round(.72 * (4 + dep) * .95)) + 1
            b.boite((-m2[0], t, zc - m2[1]), (m2[0], y - 1, zc + m2[1]), "white_concrete", "vide")
    # épi de faîtage doré
    top = b.hauteur(0, zc)
    for q, e in enumerate(("gold_block", "raw_gold_block", "polished_blackstone_wall", "gold_block", "polished_blackstone_wall", "lightning_rod")):
        b.poser(0, top + 1 + q, zc, e)
    for fa, (dx, dz) in {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}.items():
        b.poser(dx, top + 1, zc + dz, f"dark_prismarine_stairs[facing={OPPOSE[fa]}]")
        b.poser(dx, top + 4, zc + dz, f"dark_oak_trapdoor[facing={fa},open=true,half=bottom]")

    porte(b)
    # -- jardins -----------------------------------------------------------------------------------------------------------------
    for x, z, r_ in ((-42, 40, 3.4), (-37, 43, 2), (44, 36, 3), (39, 50, 2.6), (-50, 10, 3), (20, 12, 1.8), (-20, 13, 2.2)):
        rocher(b, x, (b.hauteur(x, z) or 0) + .6, z, r_, melange({"stone": 2, "andesite": 1, "mossy_cobblestone": 1}, 3), graine=x)
    rose = {"cherry_leaves": 6, "flowering_azalea_leaves": .6}
    for x, z, H, f, bo, fe, p in ((-40, 34, 17, "rond", "cherry_wood", rose, .35), (43, 30, 20, "rond", "cherry_wood", rose, .3), (-21, 11, 11, "rond", "cherry_wood", rose, .4),
                                  (33, 52, 14, "pleureur", "cherry_wood", rose, .25), (21, 10, 13, "etale", "spruce_wood", {"spruce_leaves": 3, "dark_oak_leaves": 1}, .5),
                                  (-50, 48, 16, "etale", "spruce_wood", {"spruce_leaves": 3, "dark_oak_leaves": 1}, .5), (-22, -20, 13, "etale", "spruce_wood", {"spruce_leaves": 3, "dark_oak_leaves": 1}, .4),
                                  (22, -20, 12, "rond", "cherry_wood", rose, .3), (-46, -36, 18, "rond", "cherry_wood", rose, .3), (42, -34, 16, "etale", "spruce_wood", {"spruce_leaves": 3, "dark_oak_leaves": 1}, .4)):
        arbre(b, x, b.hauteur(x, z) + 1, z, H, 1.25, bo, fe, f, p, graine=x + 60)
    for x, z in ((-7, 42), (7, 42), (-7, 52), (7, 52), (-12, 13), (12, 13)):
        toro(b, x, b.hauteur(x, z) + 1, z)
    # allée de gravier ratissé
    for x in range(-4, 5):
        for z in range(37, 65):
            q = b.hauteur(x, z)
            if q is not None and q < 3:
                b.poser(x, q, z, ("smooth_stone" if abs(x) < 3 and z % 4 < 3 and (x + z // 4) % 3 else "gravel") if abs(x) < 4 else "stone_bricks")
    semer(b, {"short_grass": 6, "fern": 2, "pink_petals[flower_amount=4]": 4, "pink_petals[flower_amount=2]": 2, "moss_carpet": 1, "azalea": .6, "pink_tulip": .5}, .42, graine=2)
    rng = np.random.default_rng(3)
    for i, k in np.argwhere(douve > .3):                                              # nénuphars et pétales
        x, z = int(X[i, k]), int(Z[i, k])
        if b.nom_en(x, EAU, z) == "water" and b.nom_en(x, EAU + 1, z) == "air" and fbm(np.array([x]), 0, np.array([z]), 6, 2, 9)[0] > .2 and rng.random() < .7:
            b.poser(x, EAU + 1, z, "lily_pad")
    barque(b, -34, EAU + 1, 22, "east", "dark_oak")

    # -- textures -----------------------------------------------------------------------------------------------------------------
    nuancer(b, ["stone", "polished_andesite"], ["deepslate_bricks", "cobbled_deepslate", "tuff", "mossy_cobblestone", "cobblestone", "stone", "andesite", "stone", "polished_andesite", "diorite"],
            hauteur=.45, relief=1.0, bruit=.45, grain=.8, coulures=.35, echelle=6, biais=.04, bornes=(-6, 19), zone=lambda x, y, z: y > -7)
    nuancer(b, "dark_prismarine", ["polished_blackstone_bricks", "deepslate_tiles", "dark_prismarine", "dark_prismarine", "dark_prismarine", "dark_prismarine", "warped_planks"],
            relief=.55, dessus=0, bruit=.6, grain=.5, echelle=7, biais=-.08, graine=3)
    nuancer(b, "white_concrete", ["white_terracotta", "mushroom_stem", "calcite", "bone_block", "white_concrete", "white_concrete"], hauteur=.2, relief=.8, bruit=.4, grain=.2, coulures=.45, echelle=6, biais=.22)
    lierre(b, .10, 9, graine=2, zone=lambda x, y, z: y < 19)
    return finir(b)


def toro(b, x, y, z):
    """Lanterne de pierre."""
    for v, e in enumerate(("polished_andesite", "andesite_wall", "chiseled_stone_bricks", "lantern", "polished_andesite_slab", "andesite_wall")):
        b.poser(x, y + v, z, e if v != 3 else "ochre_froglight")
    for f, (dx, dz) in {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}.items():
        b.poser(x + dx, y + 4, z + dz, f"stone_brick_stairs[facing={OPPOSE[f]}]")
        b.poser(x + dx, y + 3, z + dz, f"dark_oak_trapdoor[facing={f},open=true,half=bottom]")
    b.poser(x, y + 4, z, "stone_bricks")


def porte(b):
    """Pont de bois rouge, porte fortifiée, rampe d'escaliers jusqu'au donjon."""
    for z in range(16, 38):
        t = (z - 27) / 11
        y = round(4.6 * max(1 - t * t, 0) ** .8) if z > 18 else 0
        y = max(y, 0) - (0 if z < 37 else 1)
        for x in range(-3, 4):
            b.poser(x, y, z, "spruce_planks" if abs(x) < 3 else "stripped_crimson_hyphae")
            b.boite((x, y + 1, z), (x, y + 3, z), "air")
            if abs(x) == 3 and y > 0:
                b.poser(x, y - 1, z, "crimson_planks")
        yp = round(4.6 * max(1 - ((abs(z - 27) - 1) / 11) ** 2, 0) ** .8)
        if yp > y and 18 < z < 37:
            for x in range(-2, 3):
                b.poser(x, y + 1, z, "spruce_stairs[facing=%s]" % ("north" if z > 27 else "south"))
        for x in (-3, 3):
            b.poser(x, y + 1, z, "crimson_fence")
            if z % 4 == 3:
                b.boite((x, y + 1, z), (x, y + 2, z), "stripped_crimson_hyphae")
                b.poser(x, y + 3, z, "lantern" if z % 8 == 3 else "gold_block")
                b.boite((x, -8, z), (x, y - 1, z), "stripped_crimson_hyphae")
    # porte dans la muraille basse : passage couvert puis volée d'escaliers
    b.vide((-3, 1, 10), (3, 6, 24))
    b.boite((-3, 0, 8), (3, 0, 18), "stone_bricks")
    for i in range(7):
        b.boite((-3, 0, 14 - i), (3, i, 14 - i), "stone")
        b.vide((-3, i + 1, 14 - i), (3, 12, 14 - i))
        b.boite((-3, i + 1, 14 - i), (3, i + 1, 14 - i), "stone_brick_stairs[facing=north]")
    for x in (-4, 4):
        b.boite((x, 0, 15), (x, 9, 20), "stone")
    b.boite((-7, 7, 14), (7, 7, 20), "dark_oak_planks")
    niveau(b, -7, 14, 7, 20, 8, 5, 2)
    toiture(b, -7, 14, 7, 20, 13, 3, 1.0, 2.2)
    m = facades(b, -7, 14, 7, 20, 13)["south"]
    pignon(b, m, 7, 0, 9, -1, 3, courbe=True)
    for x in (-3, 3):
        b.boite((x, 1, 20), (x, 6, 20), "stripped_dark_oak_log[axis=y]")
        b.boite((x, 1, 19), (x, 5, 17), "dark_oak_planks")
        b.poser(x, 4, 21, "lantern")
        b.poser(x, 3, 21, "dark_oak_stairs[facing=north,half=top]")
    b.boite((-4, 6, 21), (4, 6, 21), "stripped_dark_oak_log[axis=x]")
    for x in (-3, -1, 1, 3):
        b.poser(x, 6, 22, "gold_block" if abs(x) == 1 else "stripped_dark_oak_log[axis=z]")
    # escalier du second palier
    for i in range(11):
        z = 15 - i + 1
        b.boite((8, 7, z - 3), (12, 7 + i, z - 3), "stone")
        b.boite((8, 8 + i, z - 3), (12, 8 + i, z - 3), "stone_brick_stairs[facing=north]")
        b.vide((8, 9 + i, z - 3), (12, 13 + i, z - 3))
    # entrée du donjon
    b.vide((8, 19, 2), (12, 22, 4))
    b.boite((7, 19, 5), (13, 19, 6), "air")
    for x in (7, 13):
        b.boite((x, 19, 5), (x, 22, 5), "stripped_crimson_hyphae")
        b.poser(x, 23, 5, "gold_block")
    b.boite((7, 23, 5), (13, 23, 5), "dark_oak_planks")
    b.boite((6, 24, 4), (14, 24, 6), "dark_prismarine_slab")
