"""Véhicule, style steampunk : dirigeable de course à coque de bois, enveloppe de toile à fuseaux et armature de laiton (asset unique).

Montre : formes exactes par équations, bordé de planches posé en virures, pièces mécaniques lisibles, voiles nervurées, gréement."""
import numpy as np

from buildkit import Build, capsule, finir, melange, tube, union, voile
from buildkit.bruit import blanc, fbm
from buildkit.decor import tonneaux
from buildkit.patine import matiere, nuancer
from buildkit.sdf import Forme

EXPORT = dict(versions=["1.21"], formats=("schem", "litematic"), face=0, flottant=True, mur_max=99,
              plans=dict(pont=dict(azimut=-22, elevation=14, zoom=2.4, cible=(-4, 16, 0))))

LAITON = ["brown_terracotta", "yellow_terracotta", "honeycomb_block", "raw_gold_block"]
P = lambda *a: np.array(a, float)
YB, RB = 45, 14.5                                  # axe et rayon de l'enveloppe


def rayon(x):
    """Profil de l'enveloppe : nez rond, poupe effilée."""
    t = np.clip((x + 52) / 104, 0, 1)
    return RB * np.clip(4 * t * (1 - t), 0, 1) ** .52 * (1 - .22 * (1 - t) ** 2)


def enveloppe(b):
    def f(x, y, z):
        a = np.arctan2(z, y - YB)
        r = rayon(x) * (1 + .035 * np.abs(np.cos(a * 6)) ** .6 - .015)
        d = np.hypot(y - YB, z) - r
        return np.where((x < -52) | (x > 52), np.maximum(np.abs(x) - 51, d), d) * .9
    forme = Forme(f, (-52, YB - RB - 2, -RB - 2), (52, YB + RB + 2, RB + 2))

    def toile(c):
        a = np.arctan2(c.z, c.y - YB)
        k = np.abs(((a / (np.pi / 6) + .5) % 1) - .5)                        # distance à la couture du fuseau
        n = .62 + .38 * np.abs(np.cos(a * 6)) - .30 * (k < .07) + .45 * fbm(c.x, c.y, c.z, 9, 3, 2) - .28 * np.clip((YB - c.y) / RB, 0, 1)
        n = n + .12 * (blanc(c.x, c.y, c.z, 4) - .5)
        creme = np.array(["packed_mud", "white_terracotta", "smooth_sandstone", "mushroom_stem", "bone_block", "calcite", "white_wool"], object)
        rouge = np.array(["red_nether_bricks", "crimson_hyphae", "mangrove_planks", "red_terracotta", "red_wool", "red_terracotta"], object)
        o = creme[np.clip((n * 7).astype(int), 0, 6)]
        bande = ((np.abs(c.x - 27) < 5) | (np.abs(c.x + 27) < 5) | (np.abs(c.x) > 47))
        o = np.where(bande, rouge[np.clip((n * 6).astype(int), 0, 5)], o)
        # pièces recousues
        q = np.floor(c.x / 6) * 13 + np.floor(a * 4) * 7
        piece = (blanc(q, q * 0, q * 0 + 1, 8) > .93) & ~bande
        return np.where(piece, "terracotta", o)
    b.sculpter(forme.coque(2.2), toile)
    # cercles et lisses de laiton
    lait = matiere(LAITON, lambda c: .5 + .35 * (c.y - YB) / RB + .5 * fbm(c.x, c.y, c.z, 5, 2, 1), .6)
    for x0 in range(-45, 46, 9):
        g = Forme(lambda x, y, z, x0=x0: np.maximum(np.abs(x - x0) - .55, np.abs(np.hypot(y - YB, z) - rayon(x) - .75) - .8), (x0 - 1, YB - RB - 3, -RB - 3), (x0 + 1, YB + RB + 3, RB + 3))
        b.sculpter(g, lait)
        for a in np.arange(np.pi / 12, 2 * np.pi, np.pi / 6):                # rivets et anneaux sur les coutures
            r = rayon(x0) + 2
            b.poser(x0, round(YB + r * np.cos(a)), round(r * np.sin(a)), "polished_blackstone_wall" if np.cos(a) > -.5 else "polished_blackstone", True)
    # nez et poupe
    for s, l in ((1, 9), (-1, 6)):
        b.sculpter(capsule((s * 46, YB, 0), (s * (50 + l * .3), YB, 0), 7.2, 3.4), lait)
        b.sculpter(tube([(s * 50, YB, 0), (s * (52 + l), YB, 0)], [2.2, .6]), "raw_gold_block")
    # empennage : quatre dérives nervurées
    for v in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        v = P(*v)
        o = P(-30, YB, 0) + v * 11.5
        bord = [o, P(-41, YB, 0) + v * 19, P(-53, YB, 0) + v * 21, P(-57, YB, 0) + v * 13]
        base = [o, P(-38, YB, 0) + v * 9, P(-46, YB, 0) + v * 6, P(-52, YB, 0) + v * 4]
        b.sculpter(voile(bord, base, .75), melange({"red_terracotta": 2, "red_wool": 2, "mangrove_planks": 1}, 4), "vide")
        b.sculpter(tube(bord, [1.2, 1.1, .8]), lait)
        for t in (.35, .6, .85):
            p, q = P(-30 - 26 * t, YB, 0) + v * (11 - 6 * t), P(-30 - 28 * t, YB, 0) + v * (12 + 9 * min(t * 1.5, 1))
            b.sculpter(tube([p, q], [.9, .6]), "stripped_dark_oak_wood")


PONT = 12


def largeur(x):
    t = np.clip((x + 34) / 64, 0, 1)
    return 9.4 * np.clip(1 - np.abs(2 * t - .92) ** 3.0, 0, 1) ** .62


def tonture(x):
    """Pont relevé aux deux bouts."""
    return PONT + 5.5 * np.clip((x - 6) / 24, 0, 1) ** 2 + 4.2 * np.clip((-x - 10) / 24, 0, 1) ** 1.7


def coque(b):
    def f(x, y, z):
        p = tonture(x)
        t = np.clip((p - y) / (11.5 - 3 * np.clip((x - 8) / 22, 0, 1)), 0, 1.4)
        w = largeur(x) * np.sqrt(np.clip(1 - np.clip(t, 0, 1) ** 2.4, 0, 1)) + .25
        d = np.abs(z) - w
        return np.maximum(np.maximum(d, y - p - .5), (p - 11.5) - y)
    F = Forme(f, (-35, 0, -11), (31, PONT + 7, 11))

    def borde(c):
        v = c.y - tonture(c.x)
        rang = np.floor(v * .999).astype(int)
        lame = np.floor((c.x + rang * 5) / 7)
        k = blanc(rang * 3., lame, lame * 0, 5)
        o = np.array(["spruce_planks", "stripped_spruce_wood", "dark_oak_planks", "spruce_planks", "brown_terracotta", "stripped_dark_oak_wood"], object)[(k * 6).astype(int).clip(0, 5)]
        o = np.where(rang == -1, "stripped_oak_wood", o)                     # préceintes claires
        o = np.where(rang == -2, "dark_oak_planks", o)
        o = np.where(rang == -7, "cut_copper", o)
        return np.where(rang < -8, np.where(k > .5, "exposed_cut_copper", "cut_copper"), o)
    b.sculpter(F, borde)
    # vide intérieur
    G = Forme(lambda x, y, z: np.maximum(F(x, y, z) + 1.9, y - tonture(x) + 1.2), F.lo, F.hi)
    b.sculpter(G, "air")
    for x in range(-34, 31):                                                 # entrepont
        for z in range(-9, 10):
            if b.nom_en(x, 6, z) == "air" and abs(z) < largeur(x) - 1.4 and tonture(x) < 18:
                b.poser(x, 6, z, "spruce_planks")
    # membrures, lisse, sabords, hublots
    for x in range(-33, 31):
        w = largeur(x)
        if w < 1.5:
            continue
        p = int(np.floor(tonture(x)))
        for s, f_, o_ in ((1, "south", "north"), (-1, "north", "south")):
            z = int(round(w)) * s
            b.poser(x, p + 1, z, "dark_oak_fence")
            b.poser(x, p + 2, z, "stripped_oak_wood" if x % 6 == 0 else "spruce_slab[type=bottom]")
            if x % 6 == 0:
                b.poser(x, p + 1, z, "stripped_dark_oak_wood")
                for v in range(p - 7, p):
                    zz = next((q for q in range(12, 0, -1) if b.nom_en(x, v, q * s) != "air"), None)
                    if zz and (v - p) in (-5, -4, -3):
                        b.poser(x, v, (zz + 1) * s, f"dark_oak_trapdoor[facing={f_},open=true,half=bottom]", True)
            if x % 6 == 3 and -26 < x < 18:
                v = p - 4
                zz = next((q for q in range(12, 0, -1) if b.nom_en(x, v, q * s) != "air"), None)
                if zz:
                    for i in (-1, 0, 1):
                        for j in (-1, 0, 1):
                            zq = next((q for q in range(12, 0, -1) if b.nom_en(x + i, v + j, q * s) != "air"), None)
                            if zq and (i or j):
                                b.poser(x + i, v + j, zq * s, "cut_copper" if i and j else "waxed_exposed_cut_copper")
                    b.poser(x, v, zz * s, "ochre_froglight")
                    b.poser(x, v, (zz + 1) * s, "iron_trapdoor[facing=%s,open=true,half=bottom]" % f_, True)


def grande_voile(b, s):
    """Aileron latéral en éventail, tendu sur cinq bômes."""
    o = P(4, PONT - 2, s * 8)
    bouts = [P(16, 22, s * 33), P(6, 16, s * 38), P(-6, 11, s * 37), P(-17, 7, s * 31), P(-22, 6, s * 21)]
    r = [[o, (o + q) / 2 + P(0, 2.5, 0), q] for q in bouts]
    for i in range(4):
        b.sculpter(voile(r[i], r[i + 1], .7, ventre=1.2), matiere(["red_nether_bricks", "crimson_hyphae", "mangrove_planks", "red_terracotta", "terracotta", "orange_terracotta"],
                   lambda c: np.sqrt((c.x - o[0]) ** 2 + (c.z - o[2]) ** 2) / 34 + .5 * fbm(c.x, c.y, c.z, 6, 2, 5), .5), "vide")
    for i, q in enumerate(r):
        b.sculpter(tube(q, [1.35, 1, .6]), melange({"stripped_dark_oak_wood": 2, "dark_oak_planks": 1}, 3))
        b.sculpter(capsule(bouts[i], bouts[i] + (bouts[i] - o) * .06, .8, .5), "raw_gold_block")
    b.sculpter(capsule(o - P(0, 0, s * 1), o + P(0, 0, s), 2.4, 2), "cut_copper")


def helice(b, c, rayon_, axe="x", pales=4, sens=1):
    """Hélice à pales vrillées dans un plan perpendiculaire à x."""
    c = P(*c)
    b.sculpter(capsule(c - P(1.5, 0, 0), c + P(1.6, 0, 0), 1.9, 1.3), matiere(LAITON, lambda k: .6 + .4 * k.ny, .5))
    for i in range(pales):
        a = 2 * np.pi * i / pales + .4
        u, w = P(0, np.cos(a), np.sin(a)), P(0, -np.sin(a), np.cos(a))
        A = [c + u * t * rayon_ + w * (1.3 + 1.1 * np.sin(np.pi * t)) * sens + P(-.9 * (1 - t) - .3, 0, 0) for t in (.1, .4, .7, 1)]
        B = [c + u * t * rayon_ - w * (1.0 + 1.0 * np.sin(np.pi * t)) * sens + P(.9 * (1 - t) + .3, 0, 0) for t in (.1, .4, .7, .96)]
        b.sculpter(voile(A, B, .62), melange({"stripped_oak_wood": 2, "stripped_spruce_wood": 1}, 3))
        b.sculpter(capsule(c + u * (rayon_ - 1), c + u * rayon_, 1.1, .9), "raw_gold_block")


def machines(b):
    """Chaudière, tuyaux, cheminées, engrenages : à l'arrière, sous l'enveloppe."""
    y = int(tonture(-20)) + 1
    cuivre = matiere(["exposed_cut_copper", "cut_copper", "waxed_cut_copper", "cut_copper", "raw_copper_block"], lambda c: .5 + .3 * c.ny + .5 * fbm(c.x, c.y, c.z, 4, 2, 3), .6)
    b.sculpter(capsule((-26, y + 3.5, 0), (-13, y + 3.5, 0), 4.2, 4.2), cuivre)
    for x in (-25, -20, -15):
        b.sculpter(Forme(lambda X, Y, Z, x=x: np.maximum(np.abs(X - x) - .5, np.abs(np.hypot(Y - y - 3.5, Z) - 4.6) - .7), (x - 1, y - 3, -6), (x + 1, y + 10, 6)), "polished_blackstone")
    b.boite((-9, y + 1, -1), (-9, y + 4, 1), "blast_furnace[facing=east,lit=true]")
    b.boite((-10, y, -2), (-9, y + 5, 2), "polished_blackstone_bricks", "vide")
    for s in (1, -1):
        b.sculpter(tube([(-22, y + 5, s * 4), (-24, y + 7, s * 9), (-27, y + 12, s * 12.5), (-31, y + 13, s * 14)], [1.5, 1.4, 1.3, 1.5]), cuivre)
        b.sculpter(tube([(-31, y + 13, s * 14), (-36, y + 14, s * 15)], [1.9, 2.4]), "polished_blackstone")
        b.poser(-38, y + 14, s * 15, "campfire[lit=true]")
        b.poser(-38, y + 13, s * 15, "polished_blackstone")
        # engrenage
        for i in range(-5, 6):
            for k in range(-5, 6):
                r, a = np.hypot(i, k), np.degrees(np.arctan2(i, k)) % 360
                if (r < 4.2 or (r < 5.5 and int((a + 11) / 22.5) % 2 == 0)) and not (1.6 < r < 3 and int((a + 20) / 40) % 2):
                    b.poser(-17 + i, y + 3 + k, s * 6, "raw_gold_block" if r < 1.5 else "cut_copper" if r < 4.2 else "exposed_cut_copper")
        # moteur en nacelle et hélice latérale
        b.sculpter(tube([(-8, 8, s * 8), (-9, 9, s * 13), (-10, 9, s * 17)], [1.3, 1.1, 1.3]), "stripped_dark_oak_wood")
        b.sculpter(capsule((-15, 9, s * 17), (-4, 9, s * 17), 2.6, 3), cuivre)
        for x in (-13, -9, -5):
            b.sculpter(Forme(lambda X, Y, Z, x=x, s=s: np.maximum(np.abs(X - x) - .5, np.abs(np.hypot(Y - 9, Z - s * 17) - 3.1) - .6), (x - 1, 4, s * 17 - 5), (x + 1, 14, s * 17 + 5)), "polished_blackstone")
        helice(b, (-18, 9, s * 17), 8, sens=s)
    helice(b, (-41, 9, 0), 10)
    b.sculpter(tube([(-33, 9, 0), (-40, 9, 0)], [2.4, 1.3]), cuivre)


def pont_(b):
    """Timonerie, mât, canons, treuils, figure de proue."""
    # château arrière
    y = int(tonture(-6)) + 1
    b.boite((-7, y, -5), (0, y + 5, 5), "spruce_planks")
    b.vide((-6, y, -4), (-1, y + 4, 4))
    for x in range(-7, 1):
        for z in (-5, 5):
            b.poser(x, y, z, "dark_oak_planks")
            if x in (-7, 0, -4, -3):
                b.boite((x, y, z), (x, y + 5, z), "stripped_dark_oak_wood")
            else:
                b.boite((x, y + 2, z), (x, y + 3, z), "glass_pane")
                b.poser(x, y + 1, z + (1 if z > 0 else -1), "dark_oak_trapdoor[facing=%s,open=true,half=bottom]" % ("south" if z > 0 else "north"))
    for z in range(-4, 5):
        if z not in (0,):
            b.boite((0, y + 1, z), (0, y + 3, z), "glass_pane" if z % 3 else "stripped_dark_oak_wood")
    b.boite((0, y, 0), (0, y + 1, 0), "air")
    b.poser(0, y, 0, "dark_oak_door[facing=east,half=lower]")
    b.poser(0, y + 1, 0, "dark_oak_door[facing=east,half=upper]")
    for i, e in enumerate(range(6, 2, -1)):
        b.boite((-8 - 0, y + 6 + i, -e), (1, y + 6 + i, e), "cut_copper" if i % 2 else "exposed_cut_copper")
        for z, f in ((-e, "south"), (e, "north")):
            b.boite((-8, y + 6 + i, z), (1, y + 6 + i, z), f"cut_copper_stairs[facing={f}]")
    b.boite((-6, y + 6, -4), (-1, y + 7, 4), "air")
    b.poser(-3, y + 5, 0, "lantern[hanging=true]")
    b.poser(-3, y + 6, 0, "chain[axis=y]")
    b.poser(-3, y + 7, 0, "chain[axis=y]")
    b.poser(-2, y, 2, "cartography_table")
    b.poser(-2, y, -2, "lectern[facing=west]")
    # canons sur affût
    for x in (6, 12, 18):
        w = int(round(largeur(x)))
        q = int(np.floor(tonture(x))) + 1
        for s, f in ((1, "south"), (-1, "north")):
            b.poser(x, q, s * (w - 1), "dark_oak_stairs[facing=%s]" % ("north" if s > 0 else "south"))
            b.boite((x, q + 1, s * (w - 1)), (x, q + 1, s * (w + 2)), "polished_blackstone_wall")
            b.poser(x, q + 1, s * (w - 2), "polished_blackstone")
            b.poser(x, q + 1, s * (w + 3), "polished_blackstone_button[face=wall,facing=%s]" % f)
    # barre, écoutille, tonneaux
    q = int(np.floor(tonture(2))) + 1
    for x in range(4, 8):
        for z in range(-1, 2):
            b.poser(x, q - 1, z, "spruce_trapdoor[half=top,facing=south]")
    for x, z, g in ((10, -3, 1), (14, 3, 2), (3, 5, 3), (3, -5, 4)):
        tonneaux(b, x, int(np.floor(tonture(x))) + 1, z, g, 4)
    # beaupré, figure de proue, voile d'étai
    b.sculpter(tube([(25, 16, 0), (36, 21, 0), (50, 25, 0)], [1.6, 1.2, .6]), "stripped_dark_oak_wood")
    for i, x in enumerate(range(30, 48, 4)):
        yy = int(np.interp(x, [25, 36, 50], [16, 21, 25]))
        b.poser(x, yy - 2, 0, "chain[axis=y]", True)
        b.poser(x, yy - 3, 0, "lantern[hanging=true]" if i % 2 == 0 else "chain[axis=y]", True)
    or_ = matiere(["honeycomb_block", "raw_gold_block", "gold_block"], lambda c: .5 + .5 * c.ny, .5)
    b.sculpter(union(tube([(28, 10, 0), (31, 13, 0), (33, 17, 0), (36, 18, 0)], [1.6, 2, 1.7, 1.2]), tube([(36, 18, 0), (39, 17, 0)], [.9, .5])), or_)
    for s in (1, -1):                                                         # ailes repliées de l'aigle, plaquées sur la joue
        for k in range(4):
            b.sculpter(tube([(31 - k, 14 - k * 1.3, s * 1.6), (26 - k, 15.4 - k * 1.7, s * (5.4 + k * .1)), (20 - k * 1.5, 15 - k * 1.8, s * (8.6 + k * .1))], [1, .9, .5]), or_)
    b.sculpter(voile([(30, 20, 0), (38, 28, 0), (45, 38, 0)], [(33, 20, 0), (42, 23, 0), (49, 26, 0)], .6, ventre=0), matiere(["white_terracotta", "smooth_sandstone", "bone_block", "white_wool"],
               lambda c: .6 + .6 * fbm(c.x, c.y, c.z, 5, 2, 2), .5), "vide")


def greement(b):
    """Suspentes : poutre de laiton sous l'enveloppe, bielles et chaînes verticales jusqu'à la lisse."""
    for s in (1, -1):
        for x in range(-27, 28, 9):
            z = s * int(round(largeur(x)))
            bas = int(np.floor(tonture(x))) + 2
            haut = next((v for v in range(bas + 1, YB) if b.nom_en(x, v, z) not in ("air",)), None)
            if haut:
                b.boite((x, bas + 1, z), (x, haut - 1, z), "chain[axis=y]", "vide")
                b.poser(x, bas, z, "stripped_dark_oak_wood")
    for x in (-18, 0, 18):
        for s in (1, -1):
            z0 = s * int(round(largeur(x)) - 2)
            y0 = int(np.floor(tonture(x))) + 1
            b.sculpter(tube([(x, y0, z0), (x + 2, (y0 + YB - RB) / 2, s * 7.5), (x, YB - RB + 2.5, s * 6)], [1, .8, 1.2]), "stripped_dark_oak_wood", "vide")
    for x in range(-27, 28):                                                  # poutre faîtière ajourée
        q = next((v for v in range(20, YB) if b.nom_en(x, v, 0) != "air"), None)
        if q:
            b.poser(x, q - 1, 0, "stripped_dark_oak_wood")
            b.poser(x, q - 2, 0, "copper_grate" if x % 3 else "cut_copper", True)
            if x % 9 == 4:
                b.poser(x, q - 3, 0, "chain[axis=y]", True)
                b.poser(x, q - 4, 0, "lantern[hanging=true]", True)


def construire():
    b = Build("dirigeable", (-64, 64), (-6, 74), (-42, 42), graine=11)
    enveloppe(b)
    coque(b)
    for s in (1, -1):
        grande_voile(b, s)
    machines(b)
    pont_(b)
    greement(b)
    nuancer(b, "cut_copper", ["exposed_cut_copper", "exposed_cut_copper", "cut_copper", "cut_copper"], relief=.7, bruit=.5, grain=.2, echelle=6)
    return finir(b)
