"""Organique territorial, style badlands : canyon à arche naturelle, rivière, cheminées de fées et village troglodyte.

Montre : relief en vrai volume (surplombs), strates dures en saillie et tendres en retrait, trois valeurs par strate, histoire à découvrir."""
import numpy as np

from buildkit import Build, courbe, finir, melange, tube, union
from buildkit.bruit import blanc, fbm
from buildkit.patine import champ_relief
from buildkit.sdf import Forme
from buildkit.terrain import arbre, grille, rocher, semer

EXPORT = dict(versions=["1.21"], formats=("schem",), face=90, socle=True, mur_max=99,
              plans=dict(village=dict(oeil=(28, 28, -8), cible=(35, 18, 48), ouverture=65), arche=dict(azimut=100, elevation=18, zoom=1.5)))

# (épaisseur, dureté, [creux, face, arête]) du bas vers le haut
STRATES = [(5, .7, ["brown_terracotta", "mud_bricks", "packed_mud"]), (3, -.8, ["red_terracotta", "terracotta", "terracotta"]), (4, .9, ["terracotta", "cut_red_sandstone", "red_sandstone"]),
           (2, -1., ["white_terracotta", "smooth_sandstone", "sandstone"]), (5, .5, ["red_terracotta", "terracotta", "orange_terracotta"]), (3, -.6, ["brown_terracotta", "red_terracotta", "terracotta"]),
           (6, 1., ["terracotta", "terracotta", "orange_terracotta"]), (2, -.9, ["white_terracotta", "sandstone", "smooth_sandstone"]), (4, .3, ["red_terracotta", "terracotta", "acacia_planks"]),
           (3, -.7, ["brown_terracotta", "red_terracotta", "red_terracotta"]), (7, 1.1, ["brown_terracotta", "terracotta", "terracotta"]), (9, .6, ["packed_mud", "sandstone", "smooth_sandstone"])]
FIN = np.cumsum([s[0] for s in STRATES])
RIV = courbe([(-74, 0, 18), (-46, 0, 4), (-22, 0, -8), (4, 0, 4), (24, 0, 12), (48, 0, -2), (74, 0, -16)], 300)
EAU = 0


def strate(x, y, z):
    v = y + 4 + 2.6 * fbm(x, 0 * x, z, 46, 2, 7) + .02 * x
    return np.clip(np.searchsorted(FIN, v, "right"), 0, len(STRATES) - 1)


def distance_riviere(X, Z):
    return np.min(np.hypot(X[..., None] - RIV[:, 0], Z[..., None] - RIV[:, 2]), -1)


def relief3d(b):
    """Profil en travers du canyon, décalé strate par strate : c'est ce qui crée corniches et surplombs."""
    X, Z = grille(b)
    d = distance_riviere(X, Z)
    lent = 9 * fbm(X, 0, Z, 38, 3, 3) + 3.2 * fbm(X, 0, Z, 11, 2, 5)
    ravines = 7 * np.clip(fbm(X, 0, Z, 17, 2, 21, crete=True) - .35, 0, 1)
    duretes = np.array([s[1] for s in STRATES])
    # contour de mesa : le plateau se termine par ses propres falaises, pas par une coupe droite
    bord = 1 - np.maximum(np.abs(X) / 66., np.abs(Z - 10) / 71.) - .5 * np.maximum(np.hypot(X / 66., (Z - 10) / 71.) - 1, 0)
    dehors = bord * 64 + 7 * fbm(X, 0, Z, 26, 3, 33) - 4 * np.clip(fbm(X, 0, Z, 13, 2, 41, crete=True) - .3, 0, 1)
    haut = 45 + 5 * fbm(X, 0, Z, 30, 3, 9)
    for y in range(int(b.o[1]), 58):
        s = strate(X, y * np.ones_like(X), Z)
        e = d + lent - ravines - 1.0 + 1.9 * duretes[s] + 1.2 * fbm(X, y * .6, Z, 5, 2, 12)
        H = np.interp(np.minimum(e, 10 + 1.5 * dehors + 1.9 * duretes[s] + 1.2 * fbm(X, y * .6, Z, 5, 2, 12)), [0, 5, 8, 13, 17, 20, 21.5, 27, 28.5, 36, 38, 60], [-4.5, -3, 1, 2.5, 6, 11, 21, 24, 35, 38, 45, 46])
        H = np.where(e > 36, np.minimum(H, haut), H)
        H = np.where(dehors < 7, np.maximum(H, 1.2), H)               # retient la rivière à ses deux bouts
        H = np.where(dehors < 1.5, -9, H)
        m = y <= H
        i = np.argwhere(m) + (b.o[0], b.o[2])
        b.cellules(i[:, 0], np.full(len(i), y), i[:, 1], "stone")


def arche(b):
    f = tube([(-12, 0, -30), (-10, 22, -21), (-7, 37, -9), (-2, 39, 4), (4, 31, 18), (9, 16, 25), (12, 0, 30)], [10, 7.5, 5.4, 4.6, 5.6, 8, 11])
    duretes = np.array([s[1] for s in STRATES])

    def g(x, y, z):
        return f(x, y, z) - 1.5 * duretes[strate(x, y, z)] + 1.8 * fbm(x, y, z, 8, 3, 4)
    b.sculpter(Forme(g, f.lo - 3, f.hi + 3), "stone")


def cheminees(b):
    """Cheminées de fées : fût étranglé sous un chapeau dur."""
    rng = np.random.default_rng(8)
    for x, z, h in ((-38, 24, 25), (-31, 28, 19), (-43, 31, 30), (-28, 35, 14), (33, -22, 24), (40, -19, 17), (30, -30, 30), (44, 22, 15)):
        y0 = b.hauteur(x, z, 0)
        y0 = min(y0, 20)
        r = rng.uniform(2.6, 3.8)

        def f(X, Y, Z, x=x, z=z, y0=y0, h=h, r=r):
            t = np.clip((Y - y0) / h, 0, 1)
            q = r * np.interp(t, [0, .25, .55, .74, .78, .92, 1], [1.7, 1.1, .85, .6, 1.45, 1.35, .4]) + .7 * np.array([s[1] for s in STRATES])[strate(X, Y, Z)] * (t < .74)
            return np.maximum(np.hypot(X - x - 1.5 * np.sin(Y / 9), Z - z) - q + 1.1 * fbm(X, Y, Z, 5, 2, 6), np.maximum(Y - y0 - h, y0 - 5 - Y))
        b.sculpter(Forme(f, (x - 9, y0 - 5, z - 9), (x + 9, y0 + h, z + 9)), "stone")


def colorer(b):
    """Couleur : la strate choisit la famille, le relief choisit la valeur, le dessus reçoit sable et végétation sèche."""
    m = b.masque("stone")
    r = champ_relief(b)[m]
    i = np.argwhere(m)
    x, y, z = (i + b.o).T
    s = strate(x.astype(float), y.astype(float), z.astype(float))
    t = .46 + .55 * r + .28 * fbm(x, y, z, 7, 2, 3) + .25 * (blanc(x, y, z, 1) - .5) - .35 * np.clip(fbm(x * 2., y * .1, z * 2., 5, 2, 15) * 2, 0, 1)
    q = np.clip((t * 3).astype(int), 0, 2)
    pal = np.array([k[2] for k in STRATES], object)
    e = pal[s, q]
    dessus = np.ones(b.a.shape, bool)
    dessus[:, :-1] = b.a[:, 1:] == 0
    porte = np.zeros(b.a.shape, bool)
    porte[:, 1:] = b.a[:, :-1] != 0
    top = dessus[m] & porte[m]
    n = fbm(x, 0 * y, z, 9, 3, 30)
    d = np.min(np.hypot(x[:, None] - RIV[::4, 0], z[:, None] - RIV[::4, 2]), 1)
    berge = top & (y < 9) & (d < 17)
    plateau = top & (y > 38)
    e = np.where(plateau, np.where(n > .15, "coarse_dirt", np.where(n > -.16, "red_sand", "packed_mud")), e)
    e = np.where(top & (y >= 9) & (y <= 38) & (n > .05), "red_sand", e)
    e = np.where(berge & (y > EAU), np.where(n > -.12, "grass_block", np.where(n > -.25, "coarse_dirt", "red_sand")), e)
    e = np.where(top & (y <= EAU), np.where(n > .1, "gravel", np.where(n > -.1, "sand", "clay")), e)
    b.a[tuple(i.T)] = b.ids(e)


def village(b):
    """Maisons de pisé sous une grande voûte creusée dans la falaise nord."""
    y0 = 13
    creux = union(*[Forme(lambda x, y, z, c=c, r=r: (np.sqrt(((x - c[0]) / r[0]) ** 2 + (np.maximum(y - c[1], 0) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2) - 1) * 6 + 1.2 * fbm(x, y, z, 6, 2, 9),
                         (c[0] - r[0] - 2, y0, c[2] - r[2] - 2), (c[0] + r[0] + 2, c[1] + r[1] + 2, c[2] + r[2] + 2)) for c, r in (((36, y0, 44), (23, 17, 15)), ((20, y0, 46), (12, 11, 11)))])
    plat = Forme(lambda x, y, z: np.maximum(creux(x, y, z), y0 - y), creux.lo, creux.hi)
    b.sculpter(plat, "air")
    X, Z = grille(b)
    zone = (np.hypot((X - 34) / 25, (Z - 46) / 15) < 1) & (Z > 33)
    for i, k in np.argwhere(zone):
        b.boite((X[i, k], y0 - 12, Z[i, k]), (X[i, k], y0 - 1, Z[i, k]), "stone", "vide")
    return y0


def maisons(b, y0):
    adobe = melange({"mud_bricks": 3, "packed_mud": 4, "white_terracotta": 2, "smooth_sandstone": 1}, 4, grain=.4)
    rng = np.random.default_rng(12)
    for x, z, l, p, h in ((18, 44, 6, 6, 5), (25, 47, 7, 7, 9), (33, 49, 6, 6, 13), (40, 46, 8, 7, 9), (49, 45, 6, 6, 5), (30, 41, 6, 5, 5), (38, 39, 5, 5, 4)):
        b.boite((x, y0, z), (x + l, y0 + h - 1, z + p), adobe)
        b.vide((x + 1, y0, z + 1), (x + l - 1, y0 + h - 2, z + p - 1))
        b.boite((x + 1, y0 - 1, z + 1), (x + l - 1, y0 - 1, z + p - 1), "packed_mud")
        for e in range(y0 + 3, y0 + h, 4):                          # planchers à poutres dépassantes
            b.boite((x + 1, e, z + 1), (x + l - 1, e, z + p - 1), "spruce_planks")
            for u in range(x + 1, x + l, 2):
                b.poser(u, e, z - 1, "stripped_spruce_log[axis=z]")
        for u in range(x, x + l + 1):                                # acrotère irrégulier
            for w in range(z, z + p + 1):
                if u in (x, x + l) or w in (z, z + p):
                    if rng.random() < .75:
                        b.poser(u, y0 + h, w, "mud_brick_slab" if rng.random() < .5 else "packed_mud")
        c = x + l // 2
        b.boite((c, y0, z), (c, y0 + 1, z), "air")
        b.poser(c, y0 + 2, z, "stripped_spruce_log[axis=x]")
        for e in range(y0 + 4, y0 + h - 1, 4):
            for u in (x + 1, x + l - 1):
                b.poser(u, e + 1, z, "air")
                b.poser(u, e + 1, z + 1, "ochre_froglight" if rng.random() < .5 else "air", False)
            b.poser(c, e, z, "air")
            b.poser(c, e + 1, z, "air")
        b.poser(c, y0, z + p - 1, "lantern")
        for v in range(y0, y0 + h + 1):                              # échelle extérieure
            if h > 5 and b.nom_en(x + l - 1, v, z) not in ("air", "mud_brick_slab"):
                b.poser(x + l - 1, v, z - 1, "ladder[facing=north]")
        if h <= 5:
            b.poser(x + 1, y0 + h, z + 1, "decorated_pot")
            b.poser(x + 2, y0 + h, z + 2, "barrel[facing=up]")
    for x, z in ((23, 38), (35, 36), (45, 40)):
        if b.nom_en(x, y0 - 1, z) != "air":
            b.poser(x, y0, z, "campfire[lit=true]")
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                b.poser(x + dx, y0, z + dz, "mud_brick_slab")
    for x, z, e in ((28, 38, "decorated_pot"), (29, 38, "decorated_pot"), (41, 43, "hay_block"), (42, 43, "barrel[facing=up]"), (48, 42, "hay_block"), (21, 41, "barrel[facing=up]")):
        if b.nom_en(x, y0 - 1, z) != "air" and b.nom_en(x, y0, z) == "air":
            b.poser(x, y0, z, e)


def construire():
    b = Build("canyon", (-64, 64), (-6, 66), (-62, 82), graine=6)
    relief3d(b)
    arche(b)
    cheminees(b)
    y0 = village(b)
    # gués et rochers
    for x, z, r in ((-40, 12, 3), (-33, -8, 2.5), (17, 1, 3), (32, 16, 2.4), (-14, -20, 3.4), (52, 8, 3), (-56, 24, 3), (12, 30, 3)):
        rocher(b, x, min(b.hauteur(x, z, 0), 12) + .5, z, r, "stone", graine=x)
    colorer(b)
    maisons(b, y0)
    X, Z = grille(b)
    for i, k in np.argwhere(distance_riviere(X, Z) < 22):             # la rivière
        x, z = int(X[i, k]), int(Z[i, k])
        c = b.a[x - b.o[0], :, z - b.o[2]]
        if not c[:EAU - b.o[1] + 1].any():
            continue
        for y in range(EAU, -6, -1):
            if not c[y - b.o[1]]:
                b.poser(x, y, z, "water")
    # végétation : arbres près de l'eau, broussailles sur le plateau
    feuilles = {"acacia_leaves": 5, "azalea_leaves": 1}
    for x, z, h, f in ((-50, 20, 13, "etale"), (-27, 6, 14, "etale"), (-6, 13, 11, "etale"), (19, 19, 13, "etale"), (39, 8, 14, "etale"), (54, -16, 12, "etale"), (-34, -13, 11, "etale"),
                       (-50, -40, 12, "etale"), (8, -46, 13, "etale"), (52, -44, 9, "mort"), (-20, 52, 10, "mort"), (52, 40, 11, "etale")):
        y = b.hauteur(x, z)
        if y is not None and y > EAU and b.nom_en(x, y, z) != "water":
            arbre(b, x, y + 1, z, h, 1.05, "acacia_wood", feuilles, f, .55, graine=x)
    semer(b, {"short_grass": 8, "fern": 2, "tall_grass": 2, "azalea": .7, "dead_bush": .6, "orange_tulip": .5, "dandelion": .6}, .5, sur=("grass_block",), graine=1)
    semer(b, {"dead_bush": 1}, .10, sur=("red_sand", "coarse_dirt", "sandstone"), graine=2)
    rng = np.random.default_rng(5)
    sable = np.argwhere(b.masque("red_sand"))
    for i, j, k in sable[rng.permutation(len(sable))[:150]]:
        if 0 < i < b.dim[0] - 1 and 0 < k < b.dim[2] - 1 and not b.a[i, j + 1:j + 5, k].any():
            if all(not b.a[i + dx, j + 1:j + 5, k + dz].any() for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                for v in range(1, int(rng.integers(2, 5))):
                    b.a[i, j + v, k] = b.id("cactus")
    return finir(b)
