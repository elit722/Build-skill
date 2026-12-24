"""Structure de mod : tour de guet en ruine avec crypte, coffres à table de butin et fichiers de génération.

Montre : fondations sous le niveau zéro, intérieur creusé, ruine logique (un côté effondré, gravats au pied), végétation qui reprend."""
import numpy as np

from buildkit import Build, boite, degrade, finir, melange
from buildkit.archi import Mur, creneaux_ronds, fleche, tour, user, vis
from buildkit.bruit import blanc, fbm
from buildkit.terrain import rocher

EXPORT = dict(versions=["1.21", "26.4"], formats=("schem",), face=0, coupe="x", enterre=True,
              mod=dict(modid="exemple", biomes=["#minecraft:is_forest", "minecraft:plains"], espacement=28, separation=10))

R, H = 11, 34


def construire():
    b = Build("tour_ruinee", (-27, 27), (-12, 66), (-27, 27), graine=5)
    # du sombre au clair en montant : la base humide, le haut lavé par la pluie
    pierre = degrade(["cobbled_deepslate", melange({"stone_bricks": 3, "cobblestone": 2}, 4), melange({"stone_bricks": 4, "andesite": 1}, 5),
                      melange({"polished_andesite": 2, "andesite": 2, "stone_bricks": 1}, 5)], -4, 38, bruit=.12)
    # fondations et crypte
    tour(b, 0, -11, 0, R + 1, 11, "cobbled_deepslate", 2.6)
    for x in range(-R - 1, R + 2):
        for z in range(-R - 1, R + 2):
            q = np.hypot(x, z)
            if q <= R + .8:
                b.boite((x, -12, z), (x, -11, z), "deepslate_bricks")
                b.poser(x, 0, z, "polished_andesite" if q < R - 1 and (x + z) % 3 else "stone_bricks")
                b.poser(x, -1, z, "stone_bricks")
    for a in range(6):
        x, z = round(6 * np.cos(a * np.pi / 3)), round(6 * np.sin(a * np.pi / 3))
        b.boite((x, -10, z), (x, -2, z), "polished_deepslate")
        for f, dx, dz in (("west", 1, 0), ("east", -1, 0), ("north", 0, 1), ("south", 0, -1)):
            b.poser(x + dx, -2, z + dz, f"deepslate_brick_stairs[facing={f},half=top]", si_vide=True)
            b.poser(x + dx, -10, z + dz, f"deepslate_brick_stairs[facing={f}]", si_vide=True)
    # fût à fruit, bandeaux, contreforts
    tour(b, 0, 1, 0, R, H, pierre, 2.2, evase=1.8)
    for y in (12, 23, H):
        b.sculpter(_anneau(y, R + .9), "polished_andesite", mode="vide")
        b.sculpter(_anneau(y - 1, R + .6), "stone_bricks", mode="vide")
    for y in (12, 23):
        for x in range(-R, R + 1):
            for z in range(-R, R + 1):
                if np.hypot(x, z) < R - 1.2:
                    b.poser(x, y, z, "spruce_planks" if (x // 3) % 2 or abs(z) % 5 else "stripped_spruce_log[axis=z]")
    for a in range(4):                                   # contreforts d'angle à trois ressauts
        for larg, d, h in ((3.2, 5, 9), (2.6, 3.4, 18), (2, 2, 27)):
            b.sculpter(boite((-larg + .5, 0, R - 2), (larg - .5, h, R + d)).tourner("y", 45 + 90 * a), pierre)
            b.sculpter(boite((-larg, h, R - 2), (larg, h, R + d + .4)).tourner("y", 45 + 90 * a), "polished_andesite")
    # couronnement en encorbellement, chemin de ronde, toit conique
    for k, y in enumerate((H + 1, H + 2)):
        b.sculpter(_anneau(y, R + 1.4 + k, 4), "polished_andesite" if k else "stone_bricks", mode="vide")
    for a in range(20):
        c, s = np.cos(a * np.pi / 10), np.sin(a * np.pi / 10)
        b.boite((round(c * (R + 1.6)), H - 2, round(s * (R + 1.6))), (round(c * (R + 1.6)), H, round(s * (R + 1.6))), "polished_andesite", mode="vide")
    creneaux_ronds(b, 0, H + 3, 0, R + 2, "stone_bricks", 14, 3)
    tour(b, 0, H + 3, 0, R - 2, 7, melange({"spruce_planks": 3, "stripped_spruce_wood": 1}, 4), 1.6)
    for a in range(10):
        c, s = np.cos(a * np.pi / 5), np.sin(a * np.pi / 5)
        b.boite((round(c * (R - 2)), H + 3, round(s * (R - 2))), (round(c * (R - 2)), H + 9, round(s * (R - 2))), "dark_oak_log")
    fleche(b, 0, H + 9, 0, R + 1, 17, melange({"dark_oak_planks": 4, "spruce_planks": 1}, 4), 0, .9, "lightning_rod")
    # porche au sud : arc clair, perron, vantail arraché
    b.boite((-4, 0, R), (4, 9, R + 3), pierre)
    m = Mur(b, (-4, 1, R + 3), "south", 9)
    m.arc(2, 0, 5, 7, -7, 0, "brise", "air", "polished_andesite", 0)
    m.corniche(8, "polished_andesite", "stone_brick_stairs", debord=1)
    for k in range(4):
        b.boite((-4 + k, 10 + k, R), (4 - k, 10 + k, R + 3), "stone_bricks" if k < 3 else "polished_andesite")
        for u, f in ((-4 + k, "east"), (4 - k, "west")):
            b.boite((u, 10 + k, R), (u, 10 + k, R + 4), f"dark_oak_stairs[facing={f}]")
    b.boite((-3, 0, R + 4), (3, 0, R + 6), melange({"stone_bricks": 2, "cobblestone": 1}, 3))
    b.boite((-2, 1, R - 2), (-2, 5, R - 2), "spruce_planks")
    b.boite((-1, 1, R - 2), (-1, 3, R - 2), "spruce_planks")
    for x in (-5, 5):
        b.boite((x, 0, R + 5), (x, 2, R + 5), "cobblestone_wall")
        b.poser(x, 3, R + 5, "lantern")
    for y in (7, 16, 27):
        for a in range(4):
            if y == 7 and a == 1:
                continue                                 # le porche est là
            c, s = round(np.cos(a * np.pi / 2)), round(np.sin(a * np.pi / 2))
            b.vide((c * (R - 3), y, s * (R - 3)), (c * (R + 1), y + 2, s * (R + 1)))
    # escalier en vis, de la crypte au sommet
    for x in range(-4, 5):
        for z in range(-4, 5):
            if np.hypot(x, z) < 3.7:
                b.vide((x, -9, z), (x, H + 1, z))
    vis(b, 0, -10, 0, 3, H + 11, "stone_brick_slab", "stone_bricks", "polished_deepslate")

    # effondrement : une entaille oblique côté nord-ouest
    i = np.argwhere(b.a != 0)
    x, y, z = (i + b.o).T
    bord = 17 + 1.5 * (x * .75 + z * .66 + 10) + 6 * fbm(x, y, z, 9, 3, 4)
    b.a[tuple(i[(y > bord) & (y > 1)].T)] = 0
    # gravats au pied de l'entaille
    rng = np.random.default_rng(3)
    for k in range(26):
        a, q = rng.normal(np.pi * 1.23, .42), rng.uniform(R + 1, R + 8)
        rocher(b, round(q * np.cos(a)), 0, round(q * np.sin(a)), rng.uniform(1.1, 2.8), pierre, k)
    i = np.argwhere(b.a != 0)
    dehors = np.hypot(i[:, 0] + b.o[0], i[:, 2] + b.o[2]) > R + 2.5
    b.a[tuple(i[dehors & (i[:, 1] + b.o[1] < -2)].T)] = 0

    user(b, {"stone_bricks": ["mossy_stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks"], "cobblestone": ["mossy_cobblestone"]}, .2, graine=2,
         bas=0, portee=26)
    # lierre : coulées de feuilles sur les parois au nord et à l'est
    i = np.argwhere(b.a != 0)
    x, y, z = (i + b.o).T
    q = np.hypot(x, z)
    m = (q > R - .6) & (y > 0) & (y < 26) & (fbm(x, y * .35, z, 8, 3, 12) + .012 * (12 - y) > .2) & (x - z > -4)
    for x, y, z in i[m] + b.o:
        d = max(abs(x), abs(z))
        b.poser(x + int(round(x / d)), y, z + int(round(z / d)), "oak_leaves[persistent=true]", si_vide=True)
    # mousse sur les dessus exposés
    plein = b.a != 0
    dessus = plein.copy()
    dessus[:, :-1] &= ~plein[:, 1:]
    i = np.argwhere(dessus)
    x, y, z = (i + b.o).T
    m = (blanc(x, y, z, 9) < .22) & (y > 1) & np.isin(b.noms()[b.a[tuple(i.T)]], ["stone_bricks", "mossy_stone_bricks", "cobblestone", "andesite", "spruce_planks"])
    for p in i[m] + b.o:
        if b.hauteur(p[0], p[2]) == p[1]:
            b.poser(p[0], p[1] + 1, p[2], "moss_carpet", si_vide=True)

    # vie : coffres à butin, lumière, mobilier
    for (x, y, z), f, table in (((8, -10, 0), "west", "minecraft:chests/simple_dungeon"), ((-8, -10, 0), "east", "minecraft:chests/simple_dungeon"),
                                ((6, 13, 2), "west", "minecraft:chests/abandoned_mineshaft")):
        b.poser(x, y, z, f"chest[facing={f}]")
        b.entites_bloc[x, y, z] = {"id": "minecraft:chest", "LootTable": table}
    for a in range(6):
        x, z = round(8 * np.cos(a * np.pi / 3 + .52)), round(8 * np.sin(a * np.pi / 3 + .52))
        b.poser(x, -10, z, "polished_blackstone_wall", si_vide=True)
        b.poser(x, -9, z, "soul_lantern" if a % 2 else "candle[candles=3,lit=true]", si_vide=True)
    b.poser(0, -10, 7, "polished_blackstone")
    b.poser(0, -9, 7, "skeleton_skull[rotation=8]")
    b.poser(5, 13, 5, "crafting_table")
    b.poser(4, 13, 6, "barrel[facing=up]")
    b.poser(5, 1, 5, "barrel[facing=up]")
    b.poser(6, 1, 4, "cobweb")
    return finir(b, miettes=14)


def _anneau(y, r, e=2.2):
    from buildkit import cylindre
    return cylindre((0, y, 0), r, .01) - cylindre((0, y - 2, 0), r - e, 4)
