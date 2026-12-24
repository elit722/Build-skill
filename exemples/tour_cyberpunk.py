"""Bâtiment, style cyberpunk : bloc d'habitation vertical, rue commerçante, enseignes au néon, métro aérien.

Montre : empilement de volumes décalés, façades modulaires tirées dans un répertoire, enseignes, gaines et câbles, éclairage coloré."""
import numpy as np

from buildkit import Build, finir, melange
from buildkit.archi import Mur, facades, murs
from buildkit.decor import tonneaux
from buildkit.patine import lierre, nuancer

EXPORT = dict(versions=["1.21"], formats=("schem",), face=20, mur_max=99, ambiance="nuit",
              plans=dict(rue=dict(azimut=18, elevation=9, zoom=3.4, cible=(0, 20, 14), ambiance="nuit", exposition=1.4)))

CYAN, ROSE, OR, VERT = "sea_lantern", "pearlescent_froglight", "ochre_froglight", "verdant_froglight"
VERRE = {CYAN: "cyan_stained_glass", ROSE: "magenta_stained_glass", OR: "orange_stained_glass", VERT: "lime_stained_glass"}
rng = np.random.default_rng(2077)


def neon(m, u, v, d, long, axe, couleur):
    """Tube lumineux gainé de verre teinté."""
    for i in range(long):
        q = (u + i, v) if axe == "u" else (u, v + i)
        m.poser(*q, d, couleur)
        m.poser(*q, d + 1, VERRE[couleur])


LETTRES = {"A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"], "E": ["111", "100", "110", "100", "111"], "H": ["101", "101", "111", "101", "101"],
           "L": ["100", "100", "100", "100", "111"], "O": ["111", "101", "101", "101", "111"], "T": ["111", "010", "010", "010", "010"], "R": ["110", "101", "110", "101", "101"],
           "N": ["111", "101", "101", "101", "101"], "X": ["101", "101", "010", "101", "101"], "S": ["111", "100", "111", "001", "111"], "7": ["111", "001", "010", "010", "010"],
           "K": ["101", "110", "100", "110", "101"], "I": ["111", "010", "010", "010", "111"], "#": ["11111", "00100", "11111", "00100", "11011"], "@": ["10101", "11111", "00100", "11111", "10001"],
           "%": ["11111", "10001", "11111", "10101", "10111"]}


def enseigne_drapeau(m, u, v, texte, couleur):
    """Enseigne verticale perpendiculaire à la façade, lisible des deux côtés."""
    h = len(texte) * 6 + 1
    m.boite(u - 1, v, 2, u + 1, v + h, 8, "black_concrete")
    m.boite(u - 1, v - 1, 2, u + 1, v - 1, 8, "polished_deepslate_slab[type=top]")
    m.boite(u - 1, v + h + 1, 2, u + 1, v + h + 1, 8, "polished_deepslate_slab[type=bottom]")
    for k in (1, h - 1):
        m.boite(u, v + k, 1, u, v + k, 1, "iron_bars")
    for i, c in enumerate(texte):
        for y, l in enumerate(LETTRES[c]):
            for x, q in enumerate(l):
                if q == "1":
                    yy = v + h - 1 - i * 6 - y
                    for cote, d in ((1, 5 + len(l) // 2 - x), (-1, 5 - len(l) // 2 + x)):     # chaque face se lit dans le bon sens
                        m.poser(u + cote, yy, d, VERRE[couleur])
                        m.poser(u, yy, d, couleur)


def ecran(m, u, v, l, h, couleurs, motif):
    """Panneau publicitaire animé, encadré, sur structure métallique."""
    m.boite(u - 1, v - 1, 1, u + l, v + h, 1, "polished_deepslate")
    for i in range(l):
        for j in range(h):
            x, y = (i + .5) / l * 2 - 1, (j + .5) / h * 2 - 1
            k = motif(x, y)
            m.poser(u + i, v + j, 2, couleurs[int(k) % len(couleurs)])
    m.boite(u - 1, v - 1, 2, u + l, v - 1, 2, "polished_deepslate_slab[type=top]")
    m.boite(u - 1, v + h, 2, u + l, v + h, 2, "polished_deepslate_slab[type=bottom]")
    for i in range(0, l, 4):
        m.poser(u + i, v + h, 3, "end_rod[facing=ext]")


def clim(m, u, v, d=1):
    m.poser(u, v, d, "smooth_stone")
    m.poser(u, v, d + 1, "iron_trapdoor[facing=ext,open=true,half=bottom]")
    m.poser(u + 1, v, d, "light_gray_concrete")
    m.poser(u + 1, v, d + 1, "iron_trapdoor[facing=ext,open=true,half=bottom]")
    m.poser(u, v - 1, d, "polished_deepslate_stairs[facing=int,half=top]", True)


def logement(m, i):
    """Module d'habitation, 5 de large, 5 de haut : jamais deux voisins identiques."""
    l, s = m.l, int(rng.integers(0, 7))
    allume = rng.random() < .62
    lum = [OR, OR, ROSE, CYAN, "shroomlight"][rng.integers(5)]
    m.boite(0, 0, 0, l - 1, 4, 0, "gray_concrete")
    m.boite(0, 0, 1, 0, 4, 1, "polished_deepslate")
    m.boite(0, 4, 1, l - 1, 4, 1, "deepslate_tiles")
    m.boite(1, 1, 0, l - 2, 3, 0, "gray_stained_glass_pane" if s % 2 else "glass_pane")
    m.boite(1, 1, -1, l - 2, 3, -1, lum if allume else "black_concrete")
    if allume:
        m.poser(1, 3, -1, "red_wool" if s < 3 else "cyan_wool")
        m.poser(l - 2, 1, -1, "spruce_planks")
        m.poser(1, 1, -1, "bookshelf")
    if s in (0, 1):                                                     # balcon garni
        m.boite(0, 0, 1, l - 1, 0, 3, "polished_andesite")
        m.boite(0, 1, 3, l - 1, 1, 3, "iron_bars")
        m.poser(0, 1, 2, "iron_bars")
        m.poser(l - 1, 1, 2, "iron_bars")
        m.poser(1, 1, 2, ("potted_bamboo", "potted_fern", "barrel[facing=up]", "flowering_azalea_leaves[persistent=true]")[rng.integers(4)])
        m.poser(l - 2, 1, 2, ("barrel[facing=ext]", "potted_cactus", "composter", "white_wool")[rng.integers(4)])
        t = ("red_wool", "lime_wool", "orange_wool", "cyan_wool", "white_wool")[rng.integers(5)]
        if s == 0:
            for u in range(l):
                m.poser(u, 4, 2, t if u % 2 else "white_wool")
                m.poser(u, 3, 3, f"{'crimson' if t[0] == 'r' else 'spruce'}_trapdoor[facing=ext,half=top,open=true]")
    elif s == 2:                                                        # bow-window
        m.boite(1, 0, 1, l - 2, 0, 2, "deepslate_tiles")
        m.boite(1, 1, 1, l - 2, 3, 2, "gray_stained_glass")
        m.boite(1, 1, 1, l - 2, 3, 1, lum if allume else "black_stained_glass")
        m.boite(1, 4, 1, l - 2, 4, 2, "deepslate_tile_slab[type=bottom]")
        m.boite(1, -1, 1, l - 2, -1, 1, "deepslate_tile_stairs[facing=int,half=top]")
    elif s == 3:                                                        # volet métallique et climatiseur
        m.boite(1, 2, 0, l - 2, 3, 0, "iron_trapdoor[facing=ext,half=bottom,open=true]")
        clim(m, 1, 1)
    elif s == 4:                                                        # auvent et linge
        m.boite(1, 4, 2, l - 2, 4, 2, "waxed_exposed_cut_copper_slab[type=bottom]")
        clim(m, l - 3, 1)
    elif s == 5:                                                        # panneau technique
        m.boite(1, 1, 0, l - 2, 3, 0, "copper_grate" if i % 2 else "deepslate_tiles")
        m.boite(2, 0, 1, 2, 4, 1, "waxed_copper_block")
        m.poser(1, 2, 1, "lever[face=wall,facing=ext]")
    else:
        m.boite(1, 0, 1, l - 2, 0, 1, "polished_deepslate_stairs[facing=int]")


def volume_logements(b, x0, z0, x1, z1, y0, etages):
    h = etages * 5
    murs(b, x0, z0, x1, z1, y0, h, "gray_concrete", 2)
    for e in range(etages + 1):
        b.boite((x0, y0 + e * 5 - 1, z0), (x1, y0 + e * 5 - 1, z1), "deepslate_tiles")
    for f, m in facades(b, x0, z0, x1, z1, y0).items():
        for e in range(etages):
            q = Mur(b, m.monde(0, e * 5), f, m.l)
            q.travees(max(2, round(m.l / 5)), lambda t, i: logement(t, i))
        for u in (0, m.l - 1):
            m.boite(u, 0, 0, u, h - 1, 0, "polished_deepslate")
        # gaine verticale
        u = int(rng.integers(1, max(m.l // 5, 2))) * 5
        if u < m.l - 1:
            m.boite(u, 0, 1, u, h - 1, 2, "waxed_exposed_copper")
            for v in range(2, h, 6):
                m.boite(u - 1, v, 2, u + 1, v, 2, "polished_blackstone")
    corniche(b, x0, z0, x1, z1, y0 + h)


def corniche(b, x0, z0, x1, z1, y):
    b.boite((x0, y - 1, z0), (x1, y - 1, z1), "polished_andesite")
    for f, m in facades(b, x0, z0, x1, z1, y).items():
        m.boite(-1, -1, 1, m.l, -1, 1, "polished_deepslate")
        m.boite(-1, 0, 1, m.l, 0, 1, "iron_bars")
        for u in range(-1, m.l + 1):
            m.poser(u, -2, 1, "polished_deepslate_stairs[facing=int,half=top]", True)


def volume_vitre(b, x0, z0, x1, z1, y0, y1, couleur):
    """Mur-rideau : trames noires, plateaux éclairés par taches, bandeau lumineux."""
    murs(b, x0, z0, x1, z1, y0, y1 - y0 + 1, "black_stained_glass", 1)
    for y in range(y0, y1 + 1, 4):
        b.boite((x0 + 1, y, z0 + 1), (x1 - 1, y, z1 - 1), "polished_deepslate")
    for f, m in facades(b, x0, z0, x1, z1, y0).items():
        for u in range(m.l):
            for v in range(y1 - y0 + 1):
                if v % 4 == 0:
                    m.poser(u, v, 0, "polished_deepslate")
                    m.poser(u, v, 1, "polished_deepslate_slab[type=bottom]")
                else:
                    c = np.sin(u // 3 * 12.9 + v // 4 * 78.2 + ord(f[0])) * 43758.5 % 1
                    m.poser(u, v, -1, OR if c < .22 else CYAN if c < .32 else "light_gray_concrete" if c < .45 else "gray_concrete")
                    m.poser(u, v, 0, "gray_stained_glass" if c < .45 else "light_blue_stained_glass" if c < .62 else "black_stained_glass")
            if u % 6 == 0 or u == m.l - 1:
                m.boite(u, 0, 1, u, y1 - y0, 1, "polished_blackstone")
        for u in (0, m.l - 1):
            neon(m, u, 0, 1, y1 - y0 + 1, "v", couleur)
    corniche(b, x0, z0, x1, z1, y1 + 1)


def rue(b):
    """Boutiques en pied d'immeuble : chaque travée a son enseigne, sa toile et son étalage."""
    x0, z0, x1, z1 = -20, -16, 20, 14
    murs(b, x0, z0, x1, z1, 0, 13, "gray_concrete", 2)
    b.boite((x0, -1, z0), (x1, -1, z1), "polished_andesite")
    b.boite((x0, 12, z0), (x1, 12, z1), "deepslate_tiles")
    cols = [ROSE, CYAN, OR, VERT]
    toiles = ["red", "cyan", "orange", "lime", "purple", "yellow"]
    noms = ["XO", "OK", "7X", "EX", "NO", "AI", "TK", "LO"]

    def boutique(m, i):
        l, c, t = m.l, cols[(i + ord(m.face[0])) % 4], toiles[(i * 5 + ord(m.face[0])) % 6]
        m.boite(0, 0, 0, 0, 12, 1, "polished_blackstone")
        m.boite(1, 0, -1, l - 1, 5, 0, "air")
        m.boite(1, 0, -6, l - 1, 5, -6, "purple_terracotta" if i % 2 else "cyan_terracotta")
        m.boite(1, 6, -6, l - 1, 6, 0, "deepslate_tiles")
        m.boite(1, 5, -5, l - 1, 5, -5, c)
        m.boite(1, 5, -3, l - 1, 5, -3, "ochre_froglight")
        for u in range(1, l):
            m.poser(u, 0, -5, ("barrel[facing=ext]", "bookshelf", "chiseled_bookshelf[facing=ext]", "decorated_pot[facing=ext]")[(u + i) % 4])
            m.poser(u, 2, -5, ("dark_oak_slab[type=top]", "dark_oak_slab[type=top]")[u % 2])
            m.poser(u, 3, -5, ("potted_red_tulip", "candle[candles=4,lit=true]", "potted_cactus", "lantern")[(u * 3 + i) % 4])
            if i % 3 == 0:
                m.poser(u, 0, -1, "dark_oak_planks" if u != l // 2 else "air")
                m.poser(u, 1, -1, "dark_oak_slab[type=bottom]" if u != l // 2 else "air")
            elif i % 3 == 1:
                m.boite(u, 0, 0, u, 4, 0, "glass_pane" if u != l // 2 else "air")
            else:
                m.poser(u, 0, 0, ("melon", "pumpkin", "hay_block", "barrel[facing=up]")[u % 4] if u != l // 2 else "air")
            m.poser(u, 6, 1, f"{t}_wool" if u % 2 else "white_wool")
            m.poser(u, 5, 2, f"{t}_wool" if u % 2 else "white_wool")
        # bandeau et lettres
        m.boite(1, 7, 1, l - 1, 7, 1, "polished_deepslate")
        m.boite(1, 7, 1, l - 1, 12, 1, "black_concrete")
        txt = noms[(i + ord(m.face[0])) % len(noms)]
        w = len(txt) * 4 - 1
        o = 1 + (l - 1 - w) // 2
        for k, ch in enumerate(txt):
            for y, li in enumerate(LETTRES[ch]):
                for x, q in enumerate(li):
                    if q == "1":
                        m.poser(o + k * 4 + x, 12 - y, 0, c)
                        m.poser(o + k * 4 + x, 12 - y, 1, VERRE[c])
        m.boite(1, 13, 1, l - 1, 13, 1, "polished_deepslate_slab[type=bottom]", "vide")
    for f, m in facades(b, x0, z0, x1, z1, 0).items():
        m.travees(4 if m.l > 35 else 3, boutique)
        m.boite(m.l - 1, 0, 0, m.l - 1, 12, 1, "polished_blackstone")


def metro(b):
    """Viaduc et rame qui traversent l'immeuble."""
    y, zc = 24, 21
    for x in range(-46, 47):
        b.boite((x, y, zc - 4), (x, y, zc + 4), "polished_deepslate" if x % 8 else "polished_blackstone")
        b.boite((x, y - 1, zc - 2), (x, y - 1, zc + 2), "deepslate_tiles")
        for z in (zc - 4, zc + 4):
            b.poser(x, y + 1, z, "polished_deepslate_wall" if x % 8 else "polished_blackstone")
            b.poser(x, y - 1, z, "polished_deepslate_stairs[facing=%s,half=top]" % ("south" if z < zc else "north"))
            if x % 8 == 4:
                b.poser(x, y - 1, z, CYAN)
        for z in (zc - 1, zc + 1):
            b.poser(x, y + 1, z, "polished_andesite_slab[type=bottom]" if x % 2 else "iron_trapdoor[half=bottom]")
    for x in (-36, -12, 12, 36):                                       # piles en T
        b.boite((x - 1, -1, zc - 1), (x + 1, y - 2, zc + 1), "gray_concrete")
        for k in range(4):
            b.boite((x - 1, y - 2 - k, zc - 4 + k), (x + 1, y - 2 - k, zc + 4 - k), "polished_deepslate")
        for f, m in facades(b, x - 1, zc - 1, x + 1, zc + 1, 0).items():
            m.boite(1, 2, 0, 1, 17, 0, ROSE if x % 24 else CYAN)
            m.boite(1, 2, 1, 1, 17, 1, "magenta_stained_glass_pane" if x % 24 else "cyan_stained_glass_pane")
        b.boite((x - 2, -1, zc - 2), (x + 2, 0, zc + 2), "polished_blackstone_bricks")
    # rame : deux voitures profilées
    for a, s in ((-34, -1), (-13, 1)):
        for i in range(20):
            x = a + i
            nez = i if s < 0 else 19 - i
            e = max(0, 3 - nez)
            b.boite((x, y + 2, zc - 2), (x, y + 2, zc + 2), "polished_deepslate")
            for v in range(3, 8):
                w = 2 if v < 7 else 1
                if v - 3 > 4 - e:
                    continue
                for z in range(-w, w + 1):
                    bord_ = abs(z) == w or v == 7 or nez == 0 or v - 3 == 4 - e
                    if not bord_:
                        b.poser(x, y + v, zc + z, "air")
                        continue
                    mat = "white_concrete" if v in (3, 7) else "red_concrete" if v == 4 else ("black_stained_glass" if i % 5 else "light_gray_concrete")
                    b.poser(x, y + v, zc + z, mat)
                if v == 6 and i % 3 == 1:
                    b.poser(x, y + v, zc, OR)
            if nez == 0:
                b.poser(x, y + 3, zc - 1, "sea_lantern")
                b.poser(x, y + 3, zc + 1, "sea_lantern")


def toiture_technique(b, x0, z0, x1, z1, y):
    """Édicules, citernes, paraboles, antennes, jardin sauvage."""
    b.boite((x0, y - 1, z0), (x1, y - 1, z1), "smooth_stone", "vide")
    b.boite((x0 + 2, y, z0 + 2), (x0 + 6, y + 4, z0 + 7), "deepslate_tiles")
    b.boite((x0 + 2, y + 5, z0 + 2), (x0 + 6, y + 5, z0 + 7), "polished_deepslate_slab")
    from buildkit import cylindre
    c = (x1 - 4, y, z0 + 4)
    b.sculpter(cylindre((c[0], y + 2, c[2]), 2.6, 5), "spruce_planks")
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        b.boite((c[0] + dx, y, c[2] + dz), (c[0] + dx, y + 2, c[2] + dz), "dark_oak_fence")
    b.sculpter(cylindre((c[0], y + 8, c[2]), 3, 2, .4), "exposed_cut_copper")
    for i in range(3):
        u = x0 + 3 + i * 4
        if u < x1 - 2:
            b.boite((u, y, z1 - 4), (u + 1, y + 1, z1 - 3), "smooth_stone")
            b.boite((u, y + 2, z1 - 4), (u + 1, y + 2, z1 - 3), "iron_trapdoor[half=bottom]")


def construire():
    b = Build("tour_cyberpunk", (-48, 48), (-3, 158), (-32, 40), graine=3)
    # chaussée mouillée, passages, trottoirs
    b.boite((-46, -1, -30), (46, -1, 38), melange({"black_concrete": 3, "gray_concrete": 3, "blackstone": 1, "deepslate_tiles": 1}, 6))
    b.boite((-24, -1, -20), (24, -1, 17), melange({"polished_andesite": 3, "andesite": 1, "smooth_stone": 1}, 4))
    for x in range(-45, 46):
        if x % 6 < 3:
            b.boite((x, -1, 30), (x, -1, 30), "yellow_concrete")
        if abs(x) < 6 and x % 2:
            b.boite((x, -1, 26), (x, -1, 34), "white_concrete")
    rue(b)
    volume_logements(b, -19, -15, 12, 12, 13, 5)                      # y 13 à 37
    volume_vitre(b, 8, -14, 21, 10, 13, 68, CYAN)
    volume_logements(b, -23, -12, 4, 8, 39, 5)                         # déborde à l'ouest, y 39 à 63
    volume_logements(b, -14, -15, 9, 11, 65, 4)                        # y 65 à 84
    volume_vitre(b, -16, -10, 0, 6, 86, 124, ROSE)
    volume_logements(b, -2, -12, 13, 8, 70, 7)                         # y 70 à 104
    volume_vitre(b, -11, -6, -3, 2, 126, 140, CYAN)
    for x0, z0, x1, z1, y in ((-23, -12, 4, 8, 38), (-2, -12, 13, 8, 69)):  # consoles des porte-à-faux
        for f, m in facades(b, x0, z0, x1, z1, y).items():
            for u in range(1, m.l, 4):
                for k in range(3):
                    m.boite(u, -k, -3 + k - 3, u, -k, -k, "polished_blackstone", "vide")
    toiture_technique(b, 1, -11, 12, 7, 106)
    toiture_technique(b, -21, -11, -15, 7, 65)
    b.boite((-11, 125, -6), (-3, 125, 2), "polished_deepslate")
    # couronne et antennes
    for x, z, h in ((-7, -2, 15), (-10, -5, 9), (-4, 1, 7)):
        b.boite((x, 141, z), (x, 142 + h - 4, z), "polished_blackstone_wall" if h < 15 else "iron_block")
        b.boite((x, 142 + h - 3, z), (x, 142 + h - 1, z), "lightning_rod[facing=up]")
        b.poser(x, 142 + h, z, "redstone_block" if h < 15 else ROSE)
    for y, r in ((130, 8), (135, 7)):                                  # anneaux holographiques
        for a in np.linspace(0, 2 * np.pi, 160):
            x, z = round(-7 + (r + 3) * np.cos(a)), round(-2 + (r + 3) * np.sin(a))
            b.poser(x, y, z, "magenta_stained_glass" if y == 130 else "cyan_stained_glass", True)
        for q in ((-7 - r - 3, -2), (-7 + r + 3, -2), (-7, -2 - r - 3), (-7, -2 + r + 3)):
            b.poser(q[0], y, q[1], ROSE if y == 130 else CYAN)
            n = np.sign([-7 - q[0], -2 - q[1]]).astype(int)
            for k in range(1, r + 3):
                b.poser(q[0] + n[0] * k, y, q[1] + n[1] * k, "iron_bars", True)
    # écrans et enseignes
    oeil = lambda x, y: 0 if x * x + (y * 1.6) ** 2 > .86 else 1 if x * x + (y * 1.1) ** 2 > .20 else 2 if x * x + y * y * 1.1 > .05 else 3
    vague = lambda x, y: int((y * 3 + 1.2 * np.sin(x * 4)) + 6) % 4
    s = facades(b, 8, -14, 21, 10, 13)["south"]
    ecran(s, 1, 30, 12, 20, ["magenta_concrete", ROSE, "purple_concrete", CYAN], vague)
    e = facades(b, 8, -14, 21, 10, 13)["east"]
    ecran(e, 3, 14, 18, 12, ["black_concrete", CYAN, "blue_concrete", "white_concrete"], oeil)
    enseigne_drapeau(s, 0, 2, "HOTEL", CYAN)
    enseigne_drapeau(facades(b, -23, -12, 4, 8, 39)["south"], 3, 1, "#@%", ROSE)
    enseigne_drapeau(facades(b, -23, -12, 4, 8, 39)["west"], 14, 0, "BAR", OR)
    enseigne_drapeau(facades(b, -14, -15, 9, 11, 65)["south"], 6, 0, "%#@", OR)
    enseigne_drapeau(facades(b, -2, -12, 13, 8, 70)["east"], 12, 3, "NEON", ROSE)
    enseigne_drapeau(facades(b, -19, -15, 12, 12, 13)["north"], 10, 4, "@%#", VERT)
    metro(b)
    # mobilier de rue
    for x in (-40, -20, 20, 40):
        for z in (15, 28):
            b.boite((x, 0, z), (x, 6, z), "polished_blackstone_wall")
            b.boite((x, 7, z), (x, 7, z + (2 if z == 15 else -2)), "polished_deepslate_slab[type=bottom]")
            b.poser(x, 6, z + (2 if z == 15 else -2), CYAN if x % 40 else OR)
    for x, z, g in ((-23, 12, 1), (23, 8, 2), (-22, -10, 3), (17, 16, 4), (-9, 16, 5), (22, -14, 6)):
        tonneaux(b, x, 0, z, g, 5)
    for x, c in ((-30, "cyan"), (24, "magenta"), (34, "orange")):
        voiture(b, x, 0, 26 if c != "cyan" else 34, c)
    nuancer(b, "gray_concrete", ["black_concrete", "gray_concrete", "gray_concrete", "deepslate_tiles", "polished_deepslate", "cyan_terracotta"], relief=.5, bruit=.5, grain=.2, coulures=.4, echelle=8, biais=.05, zone=lambda x, y, z: y >= 0)
    nuancer(b, "polished_andesite", ["tuff", "polished_tuff", "andesite", "polished_andesite", "smooth_stone"], relief=.4, bruit=.6, grain=.4)
    lierre(b, .10, 9, graine=3, support=("deepslate", "concrete", "andesite", "tuff"), zone=lambda x, y, z: (y > 36) & (y < 110))
    return finir(b)


def voiture(b, x, y, z, c):
    """Voiture volante garée, 9 de long."""
    b.boite((x, y, z - 1), (x + 8, y, z + 1), "black_stained_glass")
    for u in range(9):
        b.poser(x + u, y, z, CYAN if u in (1, 7) else "polished_deepslate")
        for w in (-2, 2):
            b.poser(x + u, y + 1, z + w, f"{c}_concrete" if 0 < u < 8 else "polished_deepslate_stairs[facing=%s]" % ("east" if u == 0 else "west"))
        b.boite((x + u, y + 1, z - 1), (x + u, y + 1, z + 1), f"{c}_concrete" if 0 < u < 8 else "polished_deepslate")
        if 2 <= u <= 6:
            b.boite((x + u, y + 2, z - 1), (x + u, y + 2, z + 1), "black_stained_glass")
            if 3 <= u <= 5:
                b.boite((x + u, y + 3, z - 1), (x + u, y + 3, z + 1), "polished_deepslate_slab[type=bottom]")
    for w in (-1, 1):
        b.poser(x + 9, y + 1, z + w, "sea_lantern")
        b.poser(x - 1, y + 1, z + w, "redstone_block")
