"""Organique territorial : archipel flottant, biome d'arbres roses, cascade et pont de racines (morceau de monde).

Montre : îles décentrées, matière selon la profondeur, arbres sur mesure en trois tailles, eau contenue, végétation en groupes."""
import numpy as np

from buildkit import Build, finir, melange, peau, si, tube, union
from buildkit.archi import dome
from buildkit.bruit import fbm
from buildkit.terrain import arbre, disperser, grille, ile, rocher, semer

EXPORT = dict(formats=("schem",), flottant=True, face=20)


def construire():
    b = Build("ile", (-78, 86), (-4, 156), (-74, 82), graine=11)
    X, Z = grille(b)
    herbe = melange({"grass_block": 3, "moss_block": 1}, 14, 3, .12)
    dessus = peau(herbe, melange({"dirt": 3, "rooted_dirt": 1}, 5), "stone", 1, 3)
    roche = melange({"stone": 3, "andesite": 2, "tuff": 2, "calcite": .5}, 9, 5)
    dessous = si(lambda c: fbm(c.x, c.y * 3, c.z, 16, 2, 8) > .28, melange({"calcite": 2, "diorite": 1}, 5), roche)

    hp = ile(b, (0, 78, 0), 46, dessus, dessous, epaisseur=66, relief_haut=11, graine=5, pointes=13)
    ile(b, (60, 94, 24), 19, dessus, dessous, epaisseur=30, relief_haut=5, graine=8, pointes=6)
    ile(b, (-54, 104, -34), 17, dessus, dessous, epaisseur=26, relief_haut=4, graine=9, pointes=5)
    ile(b, (38, 58, -48), 11, dessus, dessous, epaisseur=20, relief_haut=3, graine=12, pointes=4)

    # étang et cascade : le niveau d'eau se cale sur le point le plus bas de la berge
    ex, ez, er = 14, 17, 9.5
    d = np.hypot(X - ex, (Z - ez) * 1.25) + 1.6 * fbm(X, 0, Z, 9, 2, 3)
    berge = (d > er) & (d < er + 2.2) & ~np.isnan(hp)
    niv = int(np.nanmin(hp[berge])) - 1
    for x, z in np.argwhere(d <= er + 2.2):
        wx, wz = int(X[x, z]), int(Z[x, z])
        b.vide((wx, niv + 1, wz), (wx, niv + 14, wz))
        if d[x, z] <= er:
            f = niv - int(round(3.2 * max(0, 1 - (d[x, z] / er) ** 2)))
            b.boite((wx, f - 3, wz), (wx, f - 1, wz), "clay" if d[x, z] < 5 else "stone")
            b.boite((wx, f, wz), (wx, niv, wz), "water")
        else:
            b.boite((wx, niv - 4, wz), (wx, niv - 1, wz), "stone")
            b.poser(wx, niv, wz, "moss_block" if (wx * 7 + wz * 3) % 5 else "mossy_cobblestone")
    # chute : une rigole taillée jusqu'au bord, puis une nappe d'eau source tenue par la falaise
    z = ez + 7
    while z < 70 and b.hauteur(ex, z) is not None and b.hauteur(ex, z) >= niv - 6:
        for x in range(ex - 3, ex + 4):
            b.vide((x, niv + 1, z), (x, niv + 10, z))
            b.boite((x, niv - 3, z), (x, niv - 1, z), "stone")
            b.poser(x, niv, z, "water" if abs(x - ex) < 3 else "mossy_cobblestone")
        z += 1
    # l'île basse reçoit la chute dans une vasque
    vy = 48
    ile(b, (ex + 1, vy, z + 4), 15, dessus, dessous, epaisseur=26, relief_haut=2, graine=14, pointes=5)
    for i in range(-9, 10):
        for k in range(-9, 10):
            q = np.hypot(i, k)
            if q < 8.6:
                x, zz = ex + i, z + 3 + k
                b.vide((x, vy + 1, zz), (x, vy + 8, zz))
                b.boite((x, vy - 4, zz), (x, vy, zz), "stone" if q < 6.6 else "mossy_cobblestone")
                if q < 6.6:
                    b.boite((x, vy - (2 if q < 4 else 1), zz), (x, vy, zz), "water")
    for x in range(ex - 2, ex + 3):
        b.boite((x, vy + 1, z), (x, niv - 1, z), "water[level=8]", mode="vide")
        b.poser(x, niv, z, "water[level=1]")

    # arbres : un géant, des moyens, des petits
    gx, gz = -15, -10
    rose = {"cherry_leaves": 5, "pink_wool": 1, "flowering_azalea_leaves": .6}
    arbre(b, gx, b.hauteur(gx, gz) + 1, gz, 52, 4.6, "cherry_log", rose, "rond", .16, 15, 9, graine=3,
          ecorce=melange({"cherry_wood": 4, "dark_oak_wood": 1}, 6))
    loin = lambda x, z: np.hypot(x - gx, z - gz) > 17 and np.hypot(x - ex, z - ez) > 13 and not (abs(x - ex) < 8 and z > ez) and np.hypot(x + 54, z + 34) > 11
    for i, (x, y, zz) in enumerate(disperser(b, 13, 12, 5, zone=loin, sur=("grass_block", "moss_block"), marge=9)):
        t = (18, 13, 9)[i % 3]
        arbre(b, x, y, zz, t, (1.5, 1.2, .8)[i % 3], "cherry_log", rose, ("rond", "etale", "rond")[i % 3], .2, graine=20 + i)
    for i, (x, y, zz) in enumerate(disperser(b, 10, 9, 8, zone=loin, sur=("grass_block", "moss_block"))):
        rocher(b, x, y - 1, zz, 1.6 + i % 3, melange({"mossy_cobblestone": 1, "stone": 2, "andesite": 1}, 4), i)

    # ponts de racines entre les îles
    for a, c, creux in (((38, 80, 12), (50, 93, 20), 4), ((-36, 82, -20), (-46, 102, -28), 3)):
        m = (np.array(a) + c) / 2 - (0, creux, 0)
        b.sculpter(union(tube([a, m, c], [2.4, 1.6, 2.2]), tube([np.array(a) + (2, 1, -2), m + (1, 1.4, 1), np.array(c) + (0, 1, 2)], [1.2, .9, 1.2])),
                   melange({"cherry_wood": 3, "moss_block": 1}, 4), mode="vide")

    # sanctuaire sur l'île haute : repère à l'échelle du joueur
    sx, sz = -54, -34
    sy = b.hauteur(sx, sz) + 1
    for i in range(sx - 6, sx + 7):
        for k in range(sz - 6, sz + 7):
            if np.hypot(i - sx, k - sz) < 6.4:
                b.boite((i, sy - 4, k), (i, sy, k), "polished_andesite" if np.hypot(i - sx, k - sz) < 5.3 else "stone_bricks")
                b.vide((i, sy + 1, k), (i, sy + 9, k))
    for a in range(8):
        px, pz = round(sx + 4.6 * np.cos(a * np.pi / 4 + .39)), round(sz + 4.6 * np.sin(a * np.pi / 4 + .39))
        b.boite((px, sy + 1, pz), (px, sy + 6, pz), "quartz_pillar")
    dome(b, sx, sy + 7, sz, 6, "oxidized_cut_copper", lanternon="lightning_rod")
    b.poser(sx, sy + 1, sz, "chiseled_quartz_block")
    b.poser(sx, sy + 2, sz, "lantern")

    # racines et lianes sous l'île
    rng = np.random.default_rng(2)
    for _ in range(26):
        a, q = rng.uniform(0, 6.28), rng.uniform(15, 40)
        x, zz = int(q * np.cos(a)), int(q * np.sin(a))
        col = np.flatnonzero(b.a[x - b.o[0], :, zz - b.o[2]])
        if len(col):
            y = col[0] + b.o[1]
            b.sculpter(tube([(x, y + 3, zz), (x + rng.normal(0, 1.5), y - 5, zz + rng.normal(0, 1.5)), (x + rng.normal(0, 3), y - rng.uniform(8, 17), zz)],
                            [1.1, .7, .5]), "mangrove_roots", mode="vide")
    semer(b, {"short_grass": 6, "fern": 2, "tall_grass": 1.5, "pink_tulip": 1, "allium": .7, "white_tulip": .6, "azalea": .4}, .34, 10, graine=6)
    return finir(b, miettes=60)
