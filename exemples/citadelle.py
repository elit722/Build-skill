"""Mégabuild, style gothique rayonnant : cathédrale-citadelle sur son rocher, ville basse, enceinte, pont et forêt d'automne.

Montre : un très grand édifice composé de modules répétés (buildkit.gothique), un site fait avec le moteur de biomes, des assets semés autour."""
import numpy as np

from buildkit import Build, finir
from buildkit.assets import asset
from buildkit.biome import Biome, poser_terrain, semer_assets, _semis
from buildkit.bruit import blanc, fbm
from buildkit.decor import barque, charrette, etal, guirlande, puits, tonneaux
from buildkit.gothique import (FAITE, LUEUR, PIERRE, TAILLE, TOIT, banniere, coller_angle, contrefort, enrouler, facade, fleche, maison, ogive, peindre, pinacle, rempart,
                               toiture, tour_carree, travee)
from buildkit.patine import lierre

EXPORT = dict(versions=["1.21"], formats=("schem",), face=90, socle="fond", enterre=False, mur_max=30, coupe="z",
              plans=dict(ensemble=dict(azimut=-42, elevation=20, zoom=1.28), porte=dict(azimut=-100, elevation=16, zoom=2.2, cible=(-120, -20, 0)), parvis=dict(oeil=(-122, -3.4, -20), cible=(-60, 34, 2), ouverture=75),
                         place=dict(oeil=(-5, -21.4, 80), cible=(-22, -19, 56), ouverture=75), chevet=dict(azimut=62, elevation=24, zoom=2.2, cible=(40, 30, 0)), nef=dict(oeil=(-52, 12.6, 0), cible=(40, 16, 0), ouverture=75)))
XS, YS, ZS = (-168, 112), (-58, 176), (-92, 104)
BAS = -26                                                             # sol de la ville basse
SITE = Biome(falaise=["stone", "andesite", "tuff", "cobbled_deepslate", "stone", "deepslate", "mossy_cobblestone", "granite"], dessus=["grass_block", "grass_block", "moss_block", "podzol", "coarse_dirt"],
             assets=[("sequoia", (30, 52), "foret", 5, 2.2), ("chene_geant", (22, 32), "automne", 7, 1.8), ("chene_geant", (12, 20), "automne", 22, 2.4), ("sequoia", (14, 28), "foret", 18, 2.8), ("aiguille", (12, 26), "foret", 3, 9.), ("fougere", (5, 8), "foret", 16, 2.)],
             semis=[("short_grass", .2, None), ("fern", .1, None), ("dead_bush", .01, None)], colonnes=1.2, tache=12, eau=-50.)
# ruines du versant sauvage : famille, hauteur, style, place, rayon, niveau du sol
LIEUX = (("tour_ruinee", 36, "mousse", (34, -68), 11, -6), ("temple_rond", 24, "mousse", (-68, -66), 14, -14), ("arches", 24, "mousse", (-14, -70), 13, -12))


def _s(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def relief(X, Z):
    """Vallée, terrasse de la ville au sud et à l'ouest, plateau de la cathédrale, éperon rocheux au nord."""
    n = fbm(X, 0, Z, 40, 4, 3)
    lit = _s(1 - (np.abs(X + 153 + 4 * np.sin(Z / 17)) - 4) / 6)         # rivière au pied des remparts
    vallee = np.maximum(-47 + 7 * n, -48) - 9 * lit
    d_ville = np.maximum(np.maximum(-130 - X, X - 84), np.maximum(Z - 82, -62 - Z))
    d_plat = np.maximum(np.maximum(-95 - X, X - 86), np.maximum(Z - 42, -44 - Z))
    h = np.where(d_ville <= 0, BAS, vallee + (BAS - vallee) * _s(1 - (d_ville + 3 * n) / 16) * (d_ville > 0))
    roc = _s((-40 - Z) / 26 + .5 * n)                                    # le nord reste sauvage
    h = h * (1 - roc) + roc * (-30 + 34 * np.clip(fbm(X, 7, Z, 34, 4, 8, crete=True) + .35, 0, 1.2) - 26 * _s((-66 - Z) / 26))
    pente = _s(1 - (d_plat + 2.5 * n) / 15)
    h = np.maximum(h, np.where(d_plat <= 0, -1, np.where((Z < -38) | (X > 84), h + (-1 - h) * pente, h)))
    h = np.where(d_plat <= 0, -1, h)
    for *_, (x, z), r, y in LIEUX:
        w = _s(1 - (np.hypot(X - x, Z - z) + 3 * n - r) / 9) * (d_plat > 4)
        h = h * (1 - w) + (y - .01) * w
    bord = np.minimum(np.minimum(X - XS[0], XS[1] - X), np.minimum(Z - ZS[0], ZS[1] - Z))
    return np.where(bord < 4, np.maximum(h, SITE.eau + 2), h)            # la rivière ne touche jamais la tranche


def cathedrale(b):
    haute, basse = travee(11, 44, 3, 26, 34, False, graine=1), [travee(11, 22, 2.6, 8, 14, True, 0, graine=g) for g in range(3)]
    c = contrefort(27, 6, 3, 10, 40, 15)
    centres = [-44, -33, -22, -11, 0, 32, 43, 54]
    for s, t in ((1, 0), (-1, 2)):
        for i, x in enumerate(centres):
            b.coller(haute, x, 0, 9 * s, t)
            b.coller(basse[i % 3], x, 0, 19 * s, t)
        for x in (-38, -27, -16, -5, 38, 49, 60):
            b.coller(c, x, 0, 19 * s, t)
        for x in range(-50, 61):                                      # toits en appentis des bas-côtés
            if 6 <= x <= 26:
                continue
            for z in range(10, 19):
                y = 23 + int((19 - z) * .45)
                b.poser(x, y, z * s, TOIT)
                b.poser(x, y + 1, z * s, "oxidized_cut_copper_slab[type=bottom]" if (19 - z) * .45 % 1 >= .45 else "air")
    # transept
    ft = facade(19, 44, 6, 3, 24, graine=4)
    for s, t in ((1, 0), (-1, 2)):
        b.coller(ft, 16, 0, 36 * s, t)
        for z in (15, 26):
            for x, q in ((7, 1), (25, 3)):
                b.coller(haute, x, 0, z * s, q)
        for x, q in ((7, 1), (25, 3)):
            b.boite((x, 0, 32 * s), (x, 44, 36 * s), PIERRE)
            for z in (21, 31):
                b.boite((x + (-3 if x < 16 else 3), 0, z * s - 1), (x, 34, z * s + 1), PIERRE)
                b.boite((x + (-5 if x < 16 else 5), 0, z * s - 1), (x, 20, z * s + 1), PIERRE)
                for k in (-1, 0, 1):
                    f = "east" if x < 16 else "west"
                    b.poser(x + (-5 if x < 16 else 5), 21, z * s + k, f"polished_diorite_stairs[facing={f}]")
                    b.poser(x + (-4 if x < 16 else 4), 21, z * s + k, TAILLE)
                pinacle(b, x + (-2 if x < 16 else 2), 35, z * s, 15, 1)
            pinacle(b, x, 45, 36 * s, 20, 2)
    # chevet
    enrouler(b, travee(7, 44, 1.6, 26, 36, False, graine=2), 60, 0, 0, 9, np.pi, 2 * np.pi, 5)
    enrouler(b, travee(11, 22, 2.6, 8, 14, True, graine=5), 60, 0, 0, 19, np.pi, 2 * np.pi, 5)
    for i in range(1, 5):
        coller_angle(b, c, 60 + round(19 * np.sin(np.pi * i / 5)), 0, -round(19 * np.cos(np.pi * i / 5)), np.pi + np.pi * i / 5)
    x, y, z = np.mgrid[60:82, 22:72, -20:21]
    r = np.hypot(x - 60, z)
    b.cellules(*(v[(r >= 9.5) & (r < 18.5) & (y == 23 + ((19 - r) * .45).astype(int))] for v in (x, y, z)), TOIT, mode="vide")
    k = 45 + 24 * (1 - r / 10)
    b.cellules(*(v[(r <= 10) & (y >= 45) & (y <= k) & (y > k - 5)] for v in (x, y, z)), TOIT, mode="vide")
    # grands combles
    b.coller(toiture(129, 9, 24, 11), -69, 45, 0, mode="vide")
    b.coller(toiture(71, 9, 24, 11), 16, 45, -35, 1, mode="vide")
    # massif occidental
    for s in (1, -1):
        b.coller(tour_carree(21, ((0, 25, 2.5, False), (25, 52, 2.5, False), (52, 86, 2.5, True)), 58, graine=3 * s + 5), -60, 0, 20 * s)
    b.coller(facade(19, 52, 7, 4, 20, graine=2), -71, 0, 0, 1)
    # tour-lanterne et flèche de croisée
    b.boite((6, 45, -10), (26, 58, 10), PIERRE)
    for sx in (6, 26):
        for sz in (-10, 10):
            pinacle(b, sx, 59, sz, 18, 1)
    enrouler(b, travee(9, 28, 2.2, 8, 17, False, graine=7), 16, 58, 0, 10, 0, 2 * np.pi, 8, mode="remplacer")
    for i in range(8):
        a = np.pi / 8 + i * np.pi / 4
        X, Z = 16 + round(11.5 * np.cos(a)), round(11.5 * np.sin(a))
        b.boite((X - 1, 58, Z - 1), (X + 1, 86, Z + 1), PIERRE)
        pinacle(b, X, 87, Z, 15, 1)
    b.coller(fleche(78, 9, True, 4), 16, 86, 0)
    interieur(b)


def interieur(b):
    """Sol en damier, grandes arcades, voûtes d'ogives, lustres, chœur."""
    b.boite((-68, 0, -7), (64, 21, 7), "air")
    for s in (1, -1):
        b.boite((-49, 0, 11 * s), (60, 21, 16 * s), "air")
        b.boite((9, 0, 7 * s), (23, 43, 33 * s), "air")
    x, y, z = np.mgrid[-69:79, 0:44, -34:35]
    dans = (np.abs(z) <= 16) & (x < 64) & (x > -50) | (np.abs(z) <= 7) & (x < 66) | (np.abs(x - 16) <= 7) & (np.abs(z) <= 33) | (np.hypot(x - 60, z) < 16) & (x >= 60)
    m = dans & (y == 0)
    b.cellules(x[m], y[m], z[m], lambda c: np.where((c.x // 2 + c.z // 2) % 2 == 0, "polished_diorite", "polished_deepslate"))
    m = (y == 0) & (np.abs(z) <= 1) & (x > -66) & (x < 48)
    b.cellules(x[m], y[m], z[m], "red_concrete")
    for cx in (-44, -33, -22, -11, 0, 32, 43, 54):
        u = x - cx
        m = (np.abs(z) >= 6) & (np.abs(z) <= 10) & (ogive(u, y, 3.6, 1, 11) <= 0)
        b.cellules(x[m], y[m], z[m], "air")
        for s in (1, -1):
            b.poser(cx, 17, 8 * s, "lantern[hanging=true]")
    v = 30 + np.sqrt(np.maximum(16.5 ** 2 - (np.abs(z) + 8.2) ** 2, 0)) * .92
    m = (np.abs(z) <= 7) & (y >= v) & (y < v + 2) & (y < 44) & (x > -56) & (x < 62) & (np.abs(x - 16) > 8)
    nerf = (np.abs((x + 5) % 11 - 0) < 1) | (np.abs(np.abs((x + 10.5) % 11 - 5.5) - np.abs(z) * .78) < .6)
    b.cellules(x[m & nerf], y[m & nerf], z[m & nerf], TAILLE)
    b.cellules(x[m & ~nerf], y[m & ~nerf], z[m & ~nerf], "calcite")
    for cx in (-39, -17, 38):                                          # lustres
        h = 24
        b.boite((cx, h + 1, 0), (cx, 43, 0), "chain")
        b.boite((cx - 2, h, -2), (cx + 2, h, 2), "dark_oak_slab[type=top]")
        for dx, dz in ((2, 2), (-2, 2), (2, -2), (-2, -2), (0, 2), (0, -2), (2, 0), (-2, 0)):
            b.poser(cx + dx, h + 1, dz, "lantern")
    for cx in range(-46, 0, 3):                                        # bancs
        for s in (1, -1):
            b.boite((cx, 1, 2 * s), (cx, 1, 5 * s), "spruce_stairs[facing=west]")
    b.boite((56, 1, -4), (62, 1, 4), TAILLE)
    b.boite((59, 2, -2), (59, 2, 2), "chiseled_quartz_block")
    for z_ in (-2, 0, 2):
        b.poser(59, 3, z_, "candle[candles=4,lit=true]")
    b.boite((62, 2, -1), (62, 9, 1), FAITE)


def enceinte(b):
    """Murs de soutènement du plateau, courtines de la ville, tours rondes, porte et pont, grand escalier."""
    sout = rempart(12, 25, 4)
    for x in range(-90, 86, 12):
        b.coller(sout, x, BAS, 43)
    for z in range(-38, 44, 12):
        if abs(z) > 12:
            b.coller(sout, -96, BAS, z, 1)
    for x, z, g in ((-94, 41, "cone"), (-94, -42, "cone"), (84, 41, "lanterne"), (-42, 44, "terrasse"), (22, 44, "terrasse")):
        tour_ronde(b, x, BAS - 2, z, 6, 32, 20, g)
    mur = rempart(12, 30, 5)
    y0 = BAS - 18
    for x in range(-124, 86, 12):
        b.coller(mur, x, y0, 84)
    for z in range(-46, 84, 12):
        if not -12 < z < 14:
            b.coller(mur, -132, y0, z, 1)
    for x, z, h, g in ((-130, 82, 46, "lanterne"), (-88, 86, 38, "terrasse"), (-44, 86, 44, "cone"), (2, 86, 38, "terrasse"), (46, 86, 42, "cone"), (86, 82, 46, "lanterne"), (-134, 44, 40, "terrasse"),
                       (-130, -52, 44, "cone")):
        tour_ronde(b, x, y0 - 4, z, 7, h, 24, g)
    # châtelet
    for s in (1, -1):
        tour_ronde(b, -134, y0 - 4, 12 * s, 7, 52, 30)
    b.boite((-138, BAS, -8), (-128, BAS + 24, 8), PIERRE)
    b.coller(rempart(17, 26, 6, False), -138, BAS, 0, 1)
    x, y, z = np.mgrid[-144:-126, BAS:BAS + 16, -5:6]
    m = ogive(z, y, 4, BAS, BAS + 7) <= 0
    b.cellules(x[m], y[m], z[m], "air")
    m = (ogive(z, y, 4, BAS, BAS + 7) <= 0) & (x == -136) & (y > BAS + 7)
    b.cellules(x[m], y[m], z[m], "iron_bars")
    b.boite((-144, BAS - 1, -4), (-126, BAS - 1, 4), "polished_andesite")
    b.coller(toiture(17, 6, 14), -133, BAS + 25, -8, 1, mode="vide")
    # pont à arches brisées
    x, y, z = np.mgrid[XS[0]:-137, YS[0]:BAS, -6:7]
    u = (x + 168) % 16 - 7.5
    pile = np.abs(u) > 5.2
    m = (ogive(u, y, 5.2, -99, BAS - 14) > 0) | (y >= BAS - 3)
    m &= (np.abs(z) <= 5) | pile & (np.abs(z) + (y - BAS) * .12 <= 6)
    b.cellules(x[m], y[m], z[m], PIERRE)
    for X in range(XS[0], -138):
        for s in (1, -1):
            b.poser(X, BAS, 5 * s, TAILLE if (X + 168) % 8 == 0 else "stone_brick_wall")
            b.poser(X, BAS - 1, 6 * s, "polished_diorite_stairs[facing=%s,half=top]" % ("north" if s > 0 else "south"))
            if (X + 168) % 16 == 0:
                b.boite((X, BAS, 5 * s), (X, BAS + 3, 5 * s), TAILLE)
                b.poser(X, BAS + 4, 5 * s, "lantern")
        for Z in range(-4, 5):
            b.poser(X, BAS - 1, Z, "polished_andesite" if abs(Z) == 4 else ("cobblestone", "stone_bricks", "andesite")[int(blanc(X, 0, Z, 3) * 3)])
    # grand escalier du parvis
    for i in range(25):
        X, y = -96 - i, -2 - i
        b.boite((X, BAS, -9), (X, y, 9), PIERRE)
        b.boite((X, y + 1, -9), (X, y + 4, 9), "air")
        b.boite((X, y + 1, -7), (X, y + 1, 7), "polished_diorite_stairs[facing=east]" if i % 6 else "smooth_stone")
        for s in (1, -1):
            b.boite((X, y + 1, 8 * s), (X, y + 2, 9 * s), TAILLE)
            if i % 8 == 0:
                pinacle(b, X, y + 3, 9 * s, 10, 1)
    for x_ in range(-95, 86):                                         # pavement du plateau
        for z_ in range(-42, 43):
            if b.nom_en(x_, 0, z_) == "air" and b.nom_en(x_, -1, z_) != "air":
                q = fbm(x_, 0, z_, 9, 2, 6) + .6 * (blanc(x_, 0, z_, 6) - .5)
                b.poser(x_, -1, z_, "polished_andesite" if x_ % 9 == 0 or z_ % 9 == 0 else ("mossy_stone_bricks" if q < -.32 else "stone_bricks" if q < 0 else "andesite" if q < .3 else "smooth_stone"))


def tour_ronde(b, x, y, z, R, H, toit, genre="cone"):
    """genre : cone, terrasse (créneaux nus et tourelle de guet) ou lanterne (toit coupé par un étage ouvert)."""
    enrouler(b, rempart(9, H, 4), x, y, z, R, mode="remplacer")
    g = np.mgrid[-R - 3:R + 4, 0:toit + 14, -R - 3:R + 4]
    r = np.hypot(g[0], g[2])
    if genre != "cone":
        m = (r <= R - 1) & (g[1] == 0)
        b.cellules(g[0][m] + x, g[1][m] + y + H, g[2][m] + z, "andesite")
        base, r1, h1, toit = (1, R - 3.4, 11, int(toit * .62)) if genre == "terrasse" else (1, R - 1.2, 13, int(toit * .8))
        Y, u = y + H + base, np.arctan2(g[2], g[0]) * 8 / (2 * np.pi)
        fut = (r <= r1) & (r > r1 - 1.6) & (g[1] < h1)
        jour = np.abs(u - np.round(u)) * 2 * np.pi / 8 * r1 < (.75 if genre == "terrasse" else 1.3)
        ouvert = jour & (g[1] >= (4 if genre == "terrasse" else 2)) & (g[1] < h1 - 3)
        for m, bloc in ((fut & ~ouvert, PIERRE), (fut & ouvert & (g[1] == (4 if genre == "terrasse" else 2)), "polished_diorite_slab[type=bottom]"),
                        ((r <= r1 + 1.1) & (r > r1 - 1) & (g[1] == h1 - 1), TAILLE), ((r <= r1 + 1.1) & (r > r1) & (g[1] == 1), TAILLE), ((r < 1) & (g[1] == 1), LUEUR)):
            b.cellules(g[0][m] + x, g[1][m] + Y, g[2][m] + z, bloc)
        q = (r1 + 1.6) * (1 - g[1] / toit) ** 1.12
        m = (r <= q) & (r > q - 2.2)
        b.cellules(g[0][m] + x, g[1][m] + Y + h1, g[2][m] + z, TOIT)
        c = int(toit * .45)
        m = (g[1] == c) & (r <= (r1 + 1.6) * (1 - c / toit) ** 1.12 + .8)
        b.cellules(g[0][m] + x, g[1][m] + Y + h1, g[2][m] + z, TAILLE)
        b.boite((x, Y + h1 + toit - 1, z), (x, Y + h1 + toit + 1, z), TAILLE)
        b.poser(x, Y + h1 + toit + 2, z, FAITE)
        b.poser(x, Y + h1 + toit + 3, z, "lightning_rod")
        return
    q = (R + .6) * (1 - g[1] / toit) ** 1.08
    m = (r <= q) & (r > q - 2.4)
    b.cellules(g[0][m] + x, g[1][m] + y + H + 1, g[2][m] + z, TOIT)
    for k in (.34, .62):                                               # bagues de pierre
        c = int(toit * k)
        s = (g[1] == c) & (r <= (R + .6) * (1 - c / toit) ** 1.08 + .9) & (r > 1)
        b.cellules(g[0][s] + x, g[1][s] + y + H + 1, g[2][s] + z, TAILLE)
    for q, (dx, dz) in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0))):   # lucarnes
        l = Build("l", (-2, 2), (0, 9), (-4, 1))
        for u in range(-2, 3):
            haut = 7 - 2 * abs(u)
            l.boite((u, 0, -3), (u, haut, 0), TOIT if abs(u) == 2 else PIERRE)
            l.poser(u, haut, 1, TAILLE)
            l.poser(u, haut, 0, TOIT)
        l.boite((0, 1, 0), (0, 4, 0), "yellow_stained_glass")
        l.boite((0, 1, -1), (0, 4, -1), LUEUR)
        l.poser(0, 8, 0, "lightning_rod")
        b.coller(l, x + dx * (R - 2), y + H + 1, z + dz * (R - 2), q)
    m = (r <= R - 3) & (g[1] == 0)
    b.cellules(g[0][m] + x, g[1][m] + y + H, g[2][m] + z, "spruce_planks")
    b.boite((x, y + H + toit, z), (x, y + H + toit + 2, z), TAILLE)
    b.poser(x, y + H + toit + 3, z, FAITE)
    b.poser(x, y + H + toit + 4, z, "lightning_rod")


def ville(b):
    """Deux rangs de maisons aux toits variés, une place de marché autour de sa fontaine, des arbres, des lanternes en travers de la rue."""
    couv = ("tuile", "ardoise", "tuile", "brun", "bardeaux", "ardoise", "tuile", "cuivre", "brun", "tuile")
    lib = [maison(l, p, e, i, couv[(i * 3 + i // 8) % 10]) for i, (l, p, e) in enumerate(((9, 11, 2), (7, 11, 2), (9, 11, 1), (11, 11, 2), (7, 11, 3), (9, 11, 3), (11, 11, 1), (9, 11, 2)) * 3)]
    rng = np.random.default_rng(4)
    for x in range(-129, 84):                                        # rues pavées
        for z in range(-50, 83):
            if (z > 43 or x < -96) and b.lire(x, BAS + 1, z) == "air" and b.lire(x, BAS, z) != "air":
                q = blanc(x, 1, z, 2)
                b.poser(x, BAS, z, "cobblestone" if q < .3 else "stone_bricks" if q < .5 else "andesite" if q < .75 else "gravel" if q < .8 else "mossy_cobblestone")
    for z, t, d in ((57, 0, 0), (68, 2, 0)):
        x = -122 if t else -90
        while x < 74:
            m = lib[int(rng.integers(len(lib)))]
            l = m.dim[0] - 6
            if not -30 < x + l // 2 < -4:
                b.coller(m, x + l // 2 + 1, BAS, z + int(rng.integers(-1, 2)), t)
            x += l + 2 + int(rng.random() < .25) * 2
    for z in range(-44, 72, 12):
        if abs(z) > 20:
            b.coller(lib[int(rng.integers(len(lib)))], -111, BAS, z, 3)
    for x, z, h, g in ((-121, -26, 16, 5), (-120, 32, 17, 6), (76, 62, 18, 7), (-28, 50, 13, 3), (-5, 50, 11, 8)):
        b.coller(asset("chene_geant", h, "automne", g), x, BAS + 1, z, mode="vide")
    b.coller(asset("fontaine", 15, "marbre", 2, ruine=0.), -17, BAS + 1, 63)
    y = BAS + 1
    for i, (x, z, f, c) in enumerate(((-30, 74, "north", ("red_wool", "white_wool")), (-10, 76, "north", ("yellow_wool", "white_wool")), (-20, 78, "north", ("cyan_wool", "white_wool")), (-19, 47, "south", ("orange_wool", "white_wool")),
                                      (-124, 14, "east", ("red_wool", "white_wool")), (-124, -20, "east", ("yellow_wool", "white_wool")), (-101, 18, "west", ("lime_wool", "white_wool")))):
        etal(b, x, y, z, f, 5, c)
        tonneaux(b, x + (7 if f in ("north", "south") else 0), y, z + (0 if f in ("north", "south") else -3), i)
    for x, z, f, c in ((-3, 72, "west", "hay_block"), (-104, -18, "south", "spruce_planks"), (40, 62, "east", "barrel[facing=up]"), (-60, 63, "west", "hay_block")):
        charrette(b, x, y, z, f, c)
    puits(b, -122, y, 60)
    for x in range(-108, 78, 18):                                     # lanternes en travers de la rue
        if not -34 < x < 0:
            guirlande(b, (x, y + 9, 57), (x, y + 9, 68), mou=2, pas=3)
    for x in range(-120, 82, 13):
        b.boite((x, BAS + 1, 62), (x, BAS + 3, 62), "spruce_fence", mode="vide")
        b.poser(x, BAS + 4, 62, "lantern", si_vide=True)


def parvis(b):
    """Colosses de part et d'autre du grand escalier, bannières, allées de peupliers, ruines du versant, barques."""
    for s, t in ((1, 1), (-1, 1)):
        b.coller(asset("gardien", 40, "mousse", 4 + s, ruine=0., socle=False), -83, 0, 26 * s, t, mode="vide")
    for s in (1, -1):
        for x in (-46, -34, -22, -10, 36, 48, 60, 72):
            b.boite((x - 1, -1, 37 * s - 1), (x + 1, -1, 37 * s + 1), "moss_block")
            b.coller(asset("peuplier", 13 + x % 4, "automne", x % 7), x, 0, 37 * s, mode="vide")
    y0 = BAS - 18
    for z in (12, -12):
        banniere(b, -141, y0 + 40, z, "west", 16)
    for z in (22, 33, -22, -33):
        banniere(b, -98, BAS + 19, z, "west", 12)
    for x in (-108, -66, -22, 24, 66):
        banniere(b, x, y0 + 24, 87, "south", 13)
    for x in (-66, -30, 10, 48, 70):
        banniere(b, x, BAS + 19, 46, "south", 9)
    for f, h, s, (x, z), _, y in LIEUX:
        b.coller(asset(f, h, s, 3), x, y + 1, z, mode="vide")
    for x, z, f in ((-153, 22, "south"), (-150, -14, "north"), (-155, 60, "east")):
        if b.lire(x, -50, z).startswith("water"):
            barque(b, x, -49, z, f)


def construire():
    b = Build("citadelle", XS, YS, ZS, graine=1)
    X, Z = np.meshgrid(np.arange(XS[0], XS[1] + 1.), np.arange(ZS[0], ZS[1] + 1.), indexing="ij")
    h, pente = poser_terrain(b, relief(X, Z), SITE, 2)
    enceinte(b)
    cathedrale(b)
    ville(b)
    noms = b.masque(PIERRE, TAILLE, TOIT, "calcite", "stripped_dark_oak_log")
    lierre(b, .10, 9, graine=3)
    peindre(b, (-40, 95), graine=4)
    parvis(b)
    # forêt : partout où rien n'est bâti
    libre = np.ones(h.shape, bool)
    from scipy.ndimage import binary_dilation
    libre &= ~binary_dilation(noms.any(1), iterations=5)
    for *_, (x, z), r, y in LIEUX:
        libre &= np.hypot(X - x, Z - z) > r + 3
    p2 = np.where(libre & (h != BAS) & (h != -1), pente, 99.)
    semer_assets(b, h, p2, SITE, 5, dedans=False, marge=2)
    _semis(b, np.where(libre, h, YS[1]), SITE, 3)
    return finir(b)
