"""Bâtiment, style médiéval à colombages : auberge du moulin, au bord d'un ruisseau. Sert aussi de structure de mod.

Montre : volumes de hauteurs différentes, étages en encorbellement, trois plans par façade, travées toutes différentes, toits à rives,
lucarnes, roue à aubes, cour vivante, intérieur meublé."""
import numpy as np

from buildkit import Build, finir, melange
from buildkit.archi import Mur, facades, lucarne, murs, toit
from buildkit.bruit import blanc, fbm
from buildkit.decor import banc, barque, charrette, cheminee, etal, guirlande, jardiniere, lampadaire, puits, table, tonneaux
from buildkit.matieres import par_pente, peau
from buildkit.patine import lierre, nuancer
from buildkit.terrain import arbre, bord, grille, poser_relief, rocher, semer

EXPORT = dict(versions=["1.21", "26.4"], formats=("schem",), face=20, coupe="z", enterre=True, socle=True, mur_max=14,
              mod=dict(modid="exemple", biomes=["minecraft:plains", "minecraft:meadow", "minecraft:forest"]),
              plans=dict(cour=dict(azimut=25, elevation=9, zoom=2.2)))

POT, POU, BOIS = "dark_oak_log[axis=y]", "stripped_spruce_log", "spruce"
RUISSEAU = 25


def sol(b):
    X, Z = grille(b)
    h = .8 + 2.2 * fbm(X, 0, Z, 26, 3, 4)
    # l'auberge sur une terrasse, le ruisseau à l'est
    axe = RUISSEAU + 3.2 * np.sin(Z / 11) * np.clip((np.abs(Z - 2) - 12) / 10, 0, 1)
    d = np.abs(X - axe)
    plat = np.clip(1 - np.maximum(np.maximum(np.abs(X + 3) - 27, np.abs(Z - 4) - 20), 0) / 7, 0, 1)
    h = h * (1 - plat) + 1 * plat
    h = np.where((X < -30) | (Z < -20), h + 2.6 * np.clip((np.maximum(-X - 28, -Z - 18)) / 9, 0, 1) ** .8 * 2, h)
    h = h * np.clip((d - 3.2) / 3.5, 0, 1) - 3.2 * np.clip(1 - (d - 2) / 3.4, 0, 1)
    lit = np.clip(1 - (d - 4) / 4, 0, 1)                                # le ruisseau file jusqu'au bord, le reste rejoint le terrain
    w = np.maximum(bord(b, 9, irregularite=.3, graine=2), lit)
    return h * w - 1 * (1 - w)


def travee(m, i, h, sorte):
    """Une travée de pan de bois : poteau à gauche, remplissage en retrait, motif propre."""
    l = m.l
    m.boite(0, 0, 0, l - 1, h - 1, 0, "white_terracotta")
    m.boite(0, 0, 1, 0, h - 1, 1, POT)
    m.boite(1, 0, 1, l - 1, 0, 1, f"{POU}[axis=u]")
    m.boite(1, h - 1, 1, l - 1, h - 1, 1, f"{POU}[axis=u]")
    c = 1 + (l - 1) // 2
    if sorte == "fenetre" and l >= 4:
        a, z = c - 1, min(c + (1 if l % 2 == 0 else 0), l - 2)
        a = max(a, 1)
        for u in range(a, z + 1):
            m.boite(u, 2, 0, u, 3, 0, "glass_pane")
            m.poser(u, 1, 0, "spruce_planks")
            m.poser(u, 4, 0, "dark_oak_planks")
            m.poser(u, 4, 1, "dark_oak_stairs[facing=int,half=top]")
            m.poser(u, 1, 1, "rooted_dirt")
            m.poser(u, 1, 2, "spruce_trapdoor[facing=ext,open=true,half=bottom]")
            m.poser(u, 2, 1, ("poppy", "azure_bluet", "fern", "pink_tulip")[(u * 3 + i) % 4])
        for u in (a - 1, z + 1):
            if 0 < u < l:
                m.boite(u, 2, 1, u, 3, 1, "spruce_trapdoor[facing=ext,open=true,half=bottom]")
    elif sorte == "croix":
        for u in range(1, l):
            t = (u - 1) / max(l - 2, 1)
            for v in (1 + round(t * (h - 3)), h - 2 - round(t * (h - 3))):
                m.poser(u, v, 0, "dark_oak_planks")
    elif sorte in ("k", "k2"):
        for u in range(1, l):
            t = (u - 1) / max(l - 2, 1)
            t = 1 - t if sorte == "k2" else t
            v = 1 + round(t * (h - 3))
            m.poser(u, v, 0, "dark_oak_planks")
    else:
        m.boite(1, h // 2, 0, l - 1, h // 2, 0, "stripped_spruce_wood")
        m.poser(c, h // 2 - 1, 0, "dark_oak_planks")


def etage_bois(b, x0, z0, x1, z1, y, h, motifs, faces=("south", "north", "east", "west")):
    """Étage en encorbellement : planchers, consoles, travées, poteaux corniers."""
    b.boite((x0, y - 1, z0), (x1, y - 1, z1), "spruce_planks")
    murs(b, x0, z0, x1, z1, y, h, "white_terracotta")
    for f, m in facades(b, x0, z0, x1, z1, y).items():
        for u in range(m.l):                                        # poutres dépassantes et consoles
            m.poser(u, -1, 0, "dark_oak_planks")
            if u % 3 == 1:
                m.poser(u, -1, 1, "stripped_dark_oak_log[axis=d]")
            else:
                m.poser(u, -1, 1, "dark_oak_stairs[facing=int,half=top]")
            m.poser(u, -2, 0, "dark_oak_stairs[facing=int,half=top]" if u % 3 != 1 else "dark_oak_planks", True)
        if f not in faces:
            continue
        n = max(2, round((m.l - 1) / 5))
        mo = motifs[f]
        m.travees(n, lambda t, i: travee(t, i, h, mo[i % len(mo)]))
        m.boite(m.l - 1, 0, 1, m.l - 1, h - 1, 1, POT)
        for u in (0, m.l - 1):
            m.boite(u, 0, 0, u, h - 1, 0, POT)


def soubassement(b, x0, z0, x1, z1, y, h, ouvertures):
    """Rez-de-chaussée de pierre : fruit au pied, chaînes d'angle, contreforts, baies en arc profondes."""
    b.boite((x0, y - 5, z0), (x1, y - 1, z1), "cobblestone", "vide")
    murs(b, x0, z0, x1, z1, y, h, "stone_bricks", 2)
    b.boite((x0 + 2, y - 1, z0 + 2), (x1 - 2, y - 1, z1 - 2), "spruce_planks")
    b.vide((x0 + 2, y, z0 + 2), (x1 - 2, y + h - 2, z1 - 2))
    for f, m in facades(b, x0, z0, x1, z1, y).items():
        for u in range(m.l):
            m.boite(u, -4, 1, u, -1, 1, "cobblestone")
            p = float(blanc(np.array([u]), np.array([y]), np.array([ord(f[0])]), 3)[0])
            m.poser(u, 0, 1, "cobblestone" if p < .45 else "cobblestone_stairs[facing=int]" if p < .8 else "mossy_cobblestone_stairs[facing=int]")
        for u in (0, m.l - 2):                                      # angles en gros appareil
            for v in range(h):
                m.boite(u + (v % 2 and u > 0), v, 1, u + (1 if v % 2 == 0 else (0 if u == 0 else 1)), v, 1, "polished_andesite" if v % 2 else "stone_bricks")
        for sorte, u in ouvertures.get(f, []):
            if sorte == "porte":
                m.arc(u, 0, 4, 5, -1, 1, "surbaisse", "air", "polished_andesite")
                for q in (-1, 4):
                    m.boite(u + q, 0, 1, u + q, 3, 1, "stone_brick_wall")
                    m.poser(u + q, 4, 1, "lantern")
                for q, g in ((1, "left"), (2, "right")):
                    m.poser(u + q, 0, -1, f"spruce_door[facing=int,half=lower,hinge={g}]")
                    m.poser(u + q, 1, -1, f"spruce_door[facing=int,half=upper,hinge={g}]")
                    m.boite(u + q, 2, -1, u + q, 4, -1, "spruce_planks", "vide")
                for q in (0, 3):
                    m.boite(u + q, 0, -1, u + q, 3, -1, "stripped_dark_oak_log[axis=y]", "vide")
                m.boite(u, -1, 1, u + 3, -1, 2, "polished_andesite")
                m.boite(u - 1, -1, 3, u + 4, -1, 3, "stone_brick_stairs[facing=int]")
            elif sorte == "baie":
                m.arc(u, 1, 3, 4, -1, 0, "plein", "air", "polished_andesite", 0)
                m.boite(u, 1, -1, u + 2, 4, -1, "glass_pane", "vide")
                m.poser(u + 1, 4, -1, "iron_bars")
                for q in range(-1, 4):
                    m.poser(u + q, 0, 1, "stone_brick_stairs[facing=int,half=top]")
                    m.poser(u + q, 5, 1, "stone_brick_slab[type=bottom]" if q in (-1, 3) else "stone_brick_stairs[facing=int]")
                for q in (-1, 3):
                    m.boite(u + q, 1, 1, u + q, 2, 1, "dark_oak_trapdoor[facing=ext,open=true,half=bottom]")
                m.poser(u + 1, 1, 0, ("potted_fern", "candle[candles=3,lit=true]")[u % 2])
            elif sorte == "contrefort":
                m.boite(u, -3, 1, u + 1, 2, 2, "stone_bricks")
                m.boite(u, 3, 2, u + 1, 3, 2, "stone_brick_stairs[facing=int]")
                m.boite(u, 3, 1, u + 1, 4, 1, "stone_bricks")
                m.boite(u, 5, 1, u + 1, 5, 1, "stone_brick_stairs[facing=int]")
            elif sorte == "soupirail":
                m.boite(u, 1, 0, u + 1, 1, 0, "iron_bars")
                m.boite(u, 1, -1, u + 1, 1, -1, "air")


def roue(b, x, y, z, r=7):
    """Roue à aubes, axe est-ouest, sur deux flasques."""
    for i in range(-r - 1, r + 2):
        for k in range(-r - 1, r + 2):
            d, a = np.hypot(i, k), np.degrees(np.arctan2(i, k)) % 360
            rayon = min(abs((a - q + 180) % 360 - 180) for q in range(0, 360, 45)) * np.pi / 180 * d < .62
            for dx in (0, 1, 2, 3):
                if dx in (0, 3):
                    if r - 1.4 < d <= r + .1:
                        b.poser(x + dx, y + i, z + k, "stripped_spruce_wood" if int(a / 11) % 3 else "spruce_planks")
                    elif rayon and d < r:
                        b.poser(x + dx, y + i, z + k, "stripped_oak_wood")
                    elif d < 1.6:
                        b.poser(x + dx, y + i, z + k, "dark_oak_wood")
                elif r - 1.2 < d <= r + .9 and int((a + 5) / 15) % 2 == 0:
                    b.poser(x + dx, y + i, z + k, "spruce_planks")
    b.boite((x - 3, y, z), (x + 5, y, z), "stripped_dark_oak_log[axis=x]")


def construire():
    b = Build("auberge", (-44, 44), (-8, 50), (-34, 40), graine=5)
    h = sol(b)
    herbe = melange({"grass_block": 9, "moss_block": 1}, 7)
    poser_relief(b, h, peau(par_pente(herbe, melange({"coarse_dirt": 1, "rooted_dirt": 1, "gravel": 1}, 4), melange({"stone": 2, "andesite": 1, "cobblestone": 1}, 4)), "dirt", "stone"),
                 fond=-8)
    X, Z = grille(b)
    # ruisseau : l'eau remplit le lit jusqu'à y = -2
    for i, k in np.argwhere((h < -2) & (np.abs(X - RUISSEAU) < 16)):
        x, z = int(X[i, k]), int(Z[i, k])
        haut = b.hauteur(x, z, -8)
        if haut < -2 and -31 < z < 37:
            b.poser(x, haut, z, ("gravel", "sand", "clay", "mossy_cobblestone")[int(fbm(np.array([x]), 0, np.array([z]), 4, 2, 6)[0] * 4 + 2) % 4])
            b.boite((x, haut + 1, z), (x, -2, z), "water")
    for z in (-34, -33, -32, -31, 37, 38, 39, 40):                    # l'eau est tenue aux deux bouts
        for x in range(RUISSEAU - 12, RUISSEAU + 13):
            if b.hauteur(x, z, -9) < -2:
                b.boite((x, -8, z), (x, -2 + (z in (-31, 37)), z), melange({"stone": 1, "mossy_cobblestone": 1}, 3))
    Y = 2                                                              # premier bloc au-dessus du plancher bas

    # -- corps principal, faîtage est-ouest ---------------------------------------------------------------------------
    soubassement(b, -14, -9, 8, 3, Y, 6, {"south": [("porte", 9), ("baie", 3), ("contrefort", 0), ("baie", 16)], "north": [("baie", 4), ("contrefort", 9), ("baie", 14), ("contrefort", 20)],
                                          "west": [("baie", 5)]})
    etage_bois(b, -15, -10, 9, 4, Y + 7, 6, {"south": ["fenetre", "k", "fenetre", "k2", "fenetre"], "north": ["croix", "fenetre", "plein", "fenetre", "croix"],
                                             "east": ["k", "fenetre", "k2"], "west": ["k", "fenetre", "k2"]})
    pente = lambda d, D, p: np.where(d < 2.01, d * .5, 1 + (d - 2) * p)          # égout retroussé
    toit(b, -15, -10, 9, 4, Y + 13, "deepslate_tiles", "x", 1.5, pente, "deepslate_tile_stairs", "deepslate_tile_slab", 2, pignon="white_terracotta", rive="dark_oak_planks")

    # -- aile avant, faîtage nord-sud, pignon sur cour --------------------------------------------------------------------
    soubassement(b, 6, -13, 17, 12, Y, 6, {"south": [("baie", 1), ("baie", 7)], "east": [("contrefort", 1), ("soupirail", 5), ("contrefort", 23), ("baie", 18)], "west": [("baie", 2)], "north": [("porte", 4)]})
    etage_bois(b, 5, -14, 18, 13, Y + 7, 6, {"south": ["k", "fenetre", "k2"], "north": ["croix", "fenetre", "croix"], "east": ["fenetre", "croix", "plein", "fenetre", "croix"], "west": ["croix", "fenetre", "plein", "k", "fenetre"]})
    toit(b, 5, -14, 18, 13, Y + 13, "deepslate_tiles", "z", 1.65, pente, "deepslate_tile_stairs", "deepslate_tile_slab", 2, pignon="white_terracotta", rive="dark_oak_planks")
    for z, f in ((13, "south"), (-14, "north")):                                    # pignon : poinçon, entraits, oculus
        m = facades(b, 5, -14, 18, 13, Y + 13)[f]
        for v, q in ((0, 0), (4, 3)):
            for u in range(q, 14 - q):
                m.poser(u, v, 1, f"{POU}[axis=u]")
        for v in range(1, 11):
            for u in ((6, 7) if v < 4 or v > 7 else (5, 8)):
                m.poser(u, v, 1, POT)
        for u in (3, 10):
            m.boite(u, 1, 1, u, 3, 1, POT)
        for v in (5, 6, 7):
            for u in (6, 7):
                m.poser(u, v, 0, "glass_pane")
                m.poser(u, v - 4, 0, "glass_pane")
        for u in (4, 9):
            for v in (1, 2, 3):
                m.poser(u, v, 0, "dark_oak_planks" if (u + v) % 2 else "white_terracotta")
        m.poser(6, 12, 2, "stripped_dark_oak_log[axis=d]")
        m.poser(7, 12, 2, "stripped_dark_oak_log[axis=d]")

    # -- tour d'angle ---------------------------------------------------------------------------------------------------
    soubassement(b, -24, -5, -14, 5, Y, 6, {"south": [("baie", 4)], "west": [("baie", 4)], "north": [("contrefort", 0), ("contrefort", 9)]})
    murs(b, -23, -4, -15, 4, Y + 6, 9, "stone_bricks", 2)
    for f, m in facades(b, -23, -4, -15, 4, Y + 6).items():
        m.boite(0, 0, 1, 8, 0, 1, "stone_brick_stairs[facing=int]")
        for u in (0, 8):
            m.boite(u, 1, 0, u, 8, 0, "polished_andesite")
        if f != "east":
            m.arc(4, 3, 1, 3, -1, 0, "plat", "air")
            m.boite(4, 3, -1, 4, 5, -1, "iron_bars")
            m.poser(4, 2, 1, "stone_brick_stairs[facing=int,half=top]")
            m.poser(4, 6, 1, "stone_brick_stairs[facing=int]")
    etage_bois(b, -25, -6, -13, 6, Y + 16, 6, {f: ["k", "fenetre", "k2"] for f in ("south", "north", "east", "west")})
    toit(b, -25, -6, -13, 6, Y + 22, "deepslate_tiles", "croupe", 2., lambda d, D, p: np.where(d < 2.01, d * .5, 1 + (d - 2) * p), "deepslate_tile_stairs", "deepslate_tile_slab", 2)
    H = b.hauteur(-19, 0)
    for v, e in enumerate(("deepslate_tile_wall", "deepslate_tile_wall", "lightning_rod")):
        b.poser(-19, H + 1 + v, 0, e)
    for f, m in facades(b, -25, -6, -13, 6, Y + 22).items():
        for u in range(-1, 14):
            m.poser(u, 0, 1, "dark_oak_stairs[facing=int,half=top]", True)
        c = m.monde(6, 1, -1)
        lucarne(b, *c, f, 1, 3, 4, "white_terracotta", toiture="dark_oak_planks", volet=None)

    # -- lucarnes et cheminées --------------------------------------------------------------------------------------------
    for x in (-9, -2):
        lucarne(b, x, Y + 14, 3, "south", 3, 4, 7, "white_terracotta", toiture="dark_oak_planks")
    for x in (-10, -2):
        lucarne(b, x, Y + 14, -9, "north", 1, 4, 6, "white_terracotta", toiture="dark_oak_planks")
    lucarne(b, 17, Y + 15, 5, "east", 3, 4, 6, "white_terracotta", toiture="dark_oak_planks")
    cheminee(b, -6, Y + 20, -6, 8, "bricks", 2)
    cheminee(b, 14, Y + 17, -9, 11, "bricks", 2)

    # -- balcon de la façade sud ------------------------------------------------------------------------------------------
    m = facades(b, -15, -10, 9, 4, Y + 7)["south"]
    m.boite(9, -1, 1, 15, -1, 3, "spruce_planks")
    for u in range(9, 16):
        m.poser(u, -2, 3, "dark_oak_stairs[facing=int,half=top]")
        m.poser(u, 0, 3, "dark_oak_fence")
    for u in (9, 15):
        m.boite(u, 0, 2, u, 0, 3, "dark_oak_fence")
        m.boite(u, 1, 3, u, 3, 3, "dark_oak_fence")
        m.boite(u, -8, 3, u, -2, 3, "stripped_dark_oak_log[axis=y]")
        m.poser(u, -9, 3, "polished_andesite")
        m.poser(u, 4, 3, "dark_oak_planks")
    for u in range(8, 17):
        for d, v in ((4, 4), (3, 5), (2, 5), (1, 5)):
            m.poser(u, v, d, "dark_oak_stairs[facing=int]" if d in (4,) else "dark_oak_slab[type=bottom]" if d < 3 else "dark_oak_stairs[facing=int]")
    m.poser(12, 0, 0, "spruce_door[facing=int,half=lower]")
    m.poser(12, 1, 0, "spruce_door[facing=int,half=upper]")
    for u in (10, 14):
        m.poser(u, 4, 2, "lantern[hanging=true]")
        m.poser(u, 0, 2, "potted_flowering_azalea_bush")
    m.poser(12, -2, 2, "lantern[hanging=true]")

    # enseigne
    e = Mur(b, (6, Y + 6, 12), "south", 12)
    for d in range(1, 5):
        e.poser(-1, 1, d, "stripped_dark_oak_log[axis=d]")
    for v, l in enumerate(("BBB", "BGB", "BBB")):
        for q, c in enumerate(l):
            e.poser(-1, -1 - v, 2 + q, "gold_block" if c == "G" else "spruce_planks")
    e.poser(-1, 0, 2, "chain[axis=y]")
    e.poser(-1, 0, 4, "chain[axis=y]")

    # -- roue du moulin et bief ----------------------------------------------------------------------------------------------
    roue(b, 20, 3, -2)
    for z in (-6, 2):
        b.boite((18, -6, z), (18, 1, z), "stone_bricks")
    b.boite((25, -6, -3), (26, 4, -1), "stone_bricks")
    b.boite((25, 5, -3), (26, 5, -1), "stone_brick_slab")

    pont(b)
    interieur(b, Y)
    cour(b, h, X, Z, Y)

    # -- texture finale -----------------------------------------------------------------------------------------------------
    nuancer(b, ["stone_bricks", "cobblestone"], ["deepslate_bricks", "tuff_bricks", "mossy_cobblestone", "cobblestone", "stone_bricks", "stone_bricks", "andesite", "polished_andesite"],
            hauteur=.55, relief=.7, bruit=.55, grain=.3, coulures=.3, echelle=7, bornes=(0, 16))
    nuancer(b, "deepslate_tiles", ["polished_blackstone_bricks", "deepslate_tiles", "deepslate_tiles", "deepslate_bricks", "polished_deepslate", "cobbled_deepslate", "tuff", "mossy_cobblestone"],
            relief=.5, dessus=.0, bruit=.75, grain=.45, echelle=8, biais=-.12, graine=4)
    nuancer(b, "white_terracotta", ["mud_bricks", "packed_mud", "white_terracotta", "mushroom_stem", "calcite", "bone_block", "calcite"], hauteur=.3, relief=.9, bruit=.5, grain=.25, coulures=.4, echelle=6, biais=.12)
    nuancer(b, "dark_oak_planks", ["dark_oak_planks", "dark_oak_planks", "stripped_dark_oak_wood", "spruce_planks"], relief=.6, bruit=.6, grain=.4, biais=-.1)
    nuancer(b, "bricks", ["mud_bricks", "bricks", "bricks", "cobblestone"], hauteur=-.5, bruit=.6, grain=.5)
    lierre(b, .22, 8, graine=6)
    return finir(b)


def pont(b):
    """Pont de pierre en dos d'âne, dans l'axe de la cour."""
    z0, z1 = 19, 24
    for x in range(RUISSEAU - 11, RUISSEAU + 12):
        t = (x - RUISSEAU) / 11
        y = round(4.4 * (1 - t * t))
        arc = 5.2 ** 2 - (x - RUISSEAU) ** 2
        bas = -7 if arc <= 0 else round(-3 + np.sqrt(arc) * 1.05)
        for z in range(z0, z1 + 1):
            b.boite((x, min(bas, y), z), (x, y, z), "stone_bricks" if z in (z0, z1) else "cobblestone")
            b.boite((x, y + 1, z), (x, y + 4, z), "air")
        for z in (z0, z1):
            if arc > 0 and abs(x - RUISSEAU) <= 6:
                b.poser(x, bas, z, "polished_andesite")
            b.poser(x, y + 1, z, "stone_brick_wall")
            if (x - RUISSEAU) % 5 == 0:
                b.poser(x, y + 1, z, "stone_bricks")
                b.poser(x, y + 2, z, "lantern" if (x - RUISSEAU) % 10 == 0 else "stone_brick_slab")
        yp = round(4.4 * (1 - ((abs(x - RUISSEAU) - 1) / 11) ** 2))
        if yp > y and x != RUISSEAU:
            for z in range(z0 + 1, z1):
                b.poser(x, y + 1, z, f"cobblestone_stairs[facing={'east' if x < RUISSEAU else 'west'}]")


def interieur(b, Y):
    """Grande salle, bar, cuisine, chambres : assez pour que l'on ait envie d'entrer."""
    b.vide((4, Y, -6), (9, Y + 3, 1))                                         # passage salle - aile
    b.boite((4, Y + 4, -6), (9, Y + 4, 1), "dark_oak_planks")
    b.boite((-14, Y, -2), (-13, Y + 2, 0), "air")
    for z in range(-6, 2, 4):
        b.boite((-12, Y + 5, z), (15, Y + 5, z), "stripped_dark_oak_log[axis=x]", "vide")
    for x in (-8, 0):
        b.boite((x, Y, -2), (x, Y + 5, -2), "stripped_dark_oak_log[axis=y]")
        for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            f = {(-1, 0): "east", (1, 0): "west", (0, -1): "south", (0, 1): "north"}[d]
            b.poser(x + d[0], Y + 4, -2 + d[1], f"dark_oak_stairs[facing={f},half=top]")
    for x, z in ((-10, 0), (-5, 0), (3, 0), (-4, -4)):
        table(b, x, Y, z)
    # âtre au nord
    b.boite((-7, Y, -8), (-3, Y + 4, -7), "bricks")
    b.vide((-6, Y, -7), (-4, Y + 1, -7))
    for x in (-6, -5, -4):
        b.poser(x, Y, -7, "campfire[lit=true]")
    b.boite((-8, Y + 2, -6), (-2, Y + 2, -6), "spruce_slab[type=top]")
    # comptoir
    for x in range(9, 15):
        b.poser(x, Y, -3, "barrel[facing=up]" if x % 2 else "spruce_planks")
        b.poser(x, Y + 1, -3, "spruce_slab[type=bottom]" if x % 3 else "candle[candles=2,lit=true]")
        b.poser(x, Y, -8, "barrel[facing=south]")
        b.poser(x, Y + 1, -8, "barrel[facing=south]")
        b.poser(x, Y + 2, -8, ("chiseled_bookshelf[facing=south]", "bookshelf")[x % 2])
        if x % 2:
            b.poser(x, Y, -1, "spruce_trapdoor[facing=north,half=top]")
    for x, z in ((-10, -4), (-3, -2), (4, -2), (12, -5), (12, 4), (12, 8), (-18, 0)):
        b.poser(x, Y + 5, z, "chain[axis=y]", True)
        b.poser(x, Y + 4, z, "lantern[hanging=true]", True)
    tonneaux(b, 14, Y, 9, 4, 6)
    tonneaux(b, 9, Y, 9, 7, 5)
    # escalier
    for i in range(7):
        b.poser(-12 + i, Y + i, -7, "spruce_stairs[facing=east]")
        b.boite((-12 + i, Y + i + 1, -7), (-12 + i, Y + i + 3, -7), "air")
        if i:
            b.boite((-12 + i, Y, -7), (-12 + i, Y + i - 1, -7), "spruce_planks", "vide")
    # étage : cloisons, lits, coffres, tapis
    y = Y + 7
    b.boite((-14, y - 1, -9), (8, y - 1, 3), "spruce_planks", "vide")
    b.vide((-12, y - 1, -7), (-6, y - 1, -7))
    for x in (-8, -1):
        b.boite((x, y, -4), (x, y + 5, 3), "stripped_spruce_wood")
    b.boite((-14, y, -4), (8, y + 5, -4), "spruce_planks")
    for x0 in (-13, -6, 2):
        b.boite((x0 + 1, y, -4), (x0 + 1, y + 1, -4), "air")
        b.poser(x0 + 1, y, -4, "spruce_door[facing=south,half=lower]")
        b.poser(x0 + 1, y + 1, -4, "spruce_door[facing=south,half=upper]")
        b.poser(x0 + 3, y, -2, "red_bed[facing=east,part=foot]")
        b.poser(x0 + 4, y, -2, "red_bed[facing=east,part=head]")
        b.poser(x0 + 4, y, -1, "barrel[facing=up]")
        b.poser(x0 + 4, y + 1, -1, "lantern")
        b.poser(x0, y, 1, "chest[facing=east]")
        b.entites_bloc[x0, y, 1] = {"id": "minecraft:chest", "LootTable": "minecraft:chests/village/village_plains_house"}
        b.boite((x0 + 1, y, 0), (x0 + 2, y, 1), "red_carpet", "vide")
    for x, z in ((-10, -6), (-3, -6), (3, -6), (12, -8), (12, 0), (12, 8), (-19, 0)):
        b.poser(x, y + 5, z, "spruce_planks", True)
        b.poser(x, y + 4, z, "lantern[hanging=true]", True)
    b.boite((-14, y + 6, -9), (8, y + 6, 3), "spruce_planks", "vide")
    b.boite((6, y + 6, -13), (17, y + 6, 12), "spruce_planks", "vide")
    for x, z in ((-9, 1), (-2, 1), (12, 11), (12, -12), (15, 5), (-19, 0)):
        b.poser(x, y + 7, z, "lantern", True)
    b.boite((-22, Y + 5, -3), (-16, Y + 5, 3), "spruce_planks")
    b.boite((-22, Y + 14, -3), (-16, Y + 14, 3), "spruce_planks")
    b.boite((-24, Y + 22, -5), (-14, Y + 22, 5), "spruce_planks", "vide")
    for y0, y1 in ((Y, Y + 15),):
        b.boite((-22, y0, -3), (-22, y1, -3), "ladder[facing=east]")
    b.poser(-19, Y + 13, 0, "lantern[hanging=true]")
    b.poser(-19, Y + 21, 0, "lantern[hanging=true]")


def cour(b, h, X, Z, Y):
    """Chemin, puits, étals, lampes, arbres : ce qui fait vivre le lieu."""
    pav = melange({"cobblestone": 3, "gravel": 3, "stone_bricks": 1, "packed_mud": 1, "andesite": 2, "mossy_cobblestone": 1}, 3, grain=.6)
    pts = np.array([[-3, 8], [-3, 14], [0, 20], [9, 21.5], [14, 21.5]], float)
    ailleurs = np.array([[0, 20], [-10, 25], [-22, 28], [-32, 34]], float)
    droite = np.array([[36, 21.5], [41, 24]], float)
    from buildkit import courbe
    C = np.vstack([courbe(np.c_[p[:, 0], 0 * p[:, 0], p[:, 1]], 60) for p in (pts, ailleurs, droite)])
    d = np.min(np.hypot(X[..., None] - C[:, 0], Z[..., None] - C[:, 2]), -1) + 1.1 * fbm(X, 0, Z, 5, 2, 3)
    place = np.hypot((X + 3) / 13, (Z - 12) / 7) + .22 * fbm(X, 0, Z, 5, 2, 8)
    for i, k in np.argwhere((d < 2.3) | (place < 1)):
        x, z = int(X[i, k]), int(Z[i, k])
        y = b.hauteur(x, z)
        if y is not None and b.nom_en(x, y, z) in ("grass_block", "moss_block", "coarse_dirt", "rooted_dirt", "gravel"):
            b.cellules(np.array([x]), np.array([y]), np.array([z]), pav)
    terre = {(int(x), int(z)): int(np.floor(v)) for x, z, v in zip(X.ravel(), Z.ravel(), h.ravel())}
    s = lambda x, z: terre[x, z] + 1
    puits(b, -10, s(-10, 15), 15)
    etal(b, -20, s(-18, 14), 12, "south", 5)
    etal(b, 1, s(3, 15), 14, "south", 5, ("orange_wool", "white_wool"), marchandises=["hay_block", "pumpkin", "barrel[facing=up]", "carved_pumpkin[facing=south]"])
    charrette(b, -25, s(-25, 20), 19, "east")
    for x, z, f in ((-7, 19, "south"), (5, 24, "north"), (12, 18, "south"), (-20, 24, "south"), (-15, 10, "east")):
        lampadaire(b, x, s(x, z), z, f)
    for x, z, g, n in ((-13, 6, 1, 5), (3, 6, 2, 5), (19, 11, 3, 4), (-26, 8, 5, 6), (-12, -12, 6, 5), (3, -16, 8, 4)):
        tonneaux(b, x, s(x, z), z, g, n)
    banc(b, -8, s(-7, 7), 7, "south", 3)
    jardiniere(b, 8, s(9, 15), 14, "south", 4)
    guirlande(b, (-13, 14, 7), (4, 14, 14), mou=2, pas=4)
    barque(b, 24, -1, 12, "south")
    # ponton
    for z in range(8, 14):
        b.boite((19, -1, z), (21, -1, z), "spruce_slab[type=top]")
    for z in (8, 13):
        b.boite((21, -6, z), (21, 0, z), "spruce_log[axis=y]")
    b.poser(21, 1, 13, "lantern")
    # rochers et arbres
    for x, z, r in ((31, 14, 3), (33, 17, 2), (-36, 22, 4), (-29, -24, 5), (18, 32, 3), (31, -8, 3.4), (-3, 32, 2.4)):
        rocher(b, x, (b.hauteur(x, z) or 0) + .5, z, r, melange({"stone": 2, "andesite": 1, "mossy_cobblestone": 1}, 3), graine=x)
    for x, z, H, t, f, bo, fe in ((-32, 12, 18, 1.35, "rond", "oak_wood", {"oak_leaves": 5, "azalea_leaves": 1}), (-31, -16, 23, 1.4, "rond", "oak_wood", {"oak_leaves": 5, "dark_oak_leaves": 2}),
                                  (34, 7, 19, 1.35, "rond", "oak_wood", {"oak_leaves": 4, "flowering_azalea_leaves": 1}), (35, -20, 24, 1.3, "conifere", "spruce_wood", "spruce_leaves"),
                                  (-20, -26, 20, 1.1, "conifere", "spruce_wood", "spruce_leaves"), (-12, -26, 25, 1.3, "conifere", "spruce_wood", "spruce_leaves"), (4, -27, 22, 1.1, "conifere", "spruce_wood", "spruce_leaves"),
                                  (36, 31, 14, 1.2, "pleureur", "oak_wood", {"oak_leaves": 3, "azalea_leaves": 1}), (-37, -4, 20, 1.2, "conifere", "spruce_wood", "spruce_leaves"),
                                  (-14, 33, 13, 1.2, "rond", "cherry_wood", "cherry_leaves")):
        y = b.hauteur(x, z)
        if y is not None:
            arbre(b, x, y + 1, z, H, t, bo, fe, f, graine=x)
    semer(b, {"short_grass": 9, "fern": 3, "tall_grass": 1.5, "poppy": .7, "azure_bluet": .7, "oxeye_daisy": .7, "cornflower": .5, "sweet_berry_bush[age=3]": .4, "azalea": .5, "moss_carpet": .7}, .45, graine=4)
    for i, k in np.argwhere((h < -2) & (h > -3.6)):
        x, z = int(X[i, k]), int(Z[i, k])
        if b.nom_en(x, -2, z) == "water" and b.nom_en(x, -1, z) == "air" and fbm(np.array([x]), 0, np.array([z]), 5, 2, 9)[0] > .22:
            b.poser(x, -1, z, "lily_pad")
