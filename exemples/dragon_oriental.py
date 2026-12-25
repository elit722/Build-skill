"""Organique structurel, style chinois : dragon de jade enroulé autour d'un piton karstique, perle de feu dans la serre.

Montre : échine et écailles en quinconce, plaques ventrales, crinière en flammes, tête construite dans son propre repère, socle qui raconte un lieu."""
import numpy as np

from buildkit import Build, finir, melange, sphere, tube, union
from buildkit.archi import toit
from buildkit.bruit import fbm
from buildkit.matieres import par_pente
from buildkit.organique import Echine, patte
from buildkit.patine import lierre, matiere, nuancer
from buildkit.terrain import arbre, semer

EXPORT = dict(versions=["1.21"], formats=("schem",), face=0, mur_max=99,
              plans=dict(tete=dict(azimut=-48, elevation=6, zoom=2.4, cible=(-2, 98, 34))))

JADE = ["dark_prismarine", "dark_prismarine", "warped_planks", "warped_wart_block", "oxidized_cut_copper", "oxidized_copper", "prismarine_bricks"]
VENTRE = ["brown_terracotta", "yellow_terracotta", "honeycomb_block", "raw_gold_block", "smooth_sandstone", "smooth_sandstone"]
FLAMME = ["red_nether_bricks", "nether_wart_block", "red_concrete", "red_terracotta", "orange_terracotta", "orange_concrete", "honeycomb_block"]
CORNE = ["dark_oak_planks", "spruce_planks", "stripped_spruce_wood", "sandstone", "smooth_sandstone", "bone_block"]
P = lambda *a: np.array(a, float)


def flamme(b, pts, rayons, gamme=FLAMME, mode="remplacer", flou=.45):
    """Mèche dont la couleur monte de la racine à la pointe."""
    a, l = np.asarray(pts[0], float), max(np.linalg.norm(np.asarray(pts[-1], float) - pts[0]), 1)
    b.sculpter(tube(pts, rayons), matiere(gamme, lambda c: np.sqrt((c.x - a[0]) ** 2 + (c.y - a[1]) ** 2 + (c.z - a[2]) ** 2) / l, flou, 3), mode, seuil=.05)


def piton(b):
    """Colonne karstique : cannelures verticales, strates en surplomb, replats herbeux."""
    def r(y):
        return np.interp(y, [-3, 2, 9, 24, 40, 55, 66, 73], [27, 22, 15.5, 12.5, 11.5, 12.5, 14, 12])

    from buildkit.sdf import Forme

    def f(x, y, z):
        a = np.arctan2(z, x)
        cannelure = 1.9 * fbm(np.cos(a) * 14, y * .10, np.sin(a) * 14, 5, 3, 3)
        strate = 1.3 * fbm(x * .15, y, z * .15, 5.5, 2, 8)
        d = np.hypot(x + 2.2 * np.sin(y / 17), z) - r(y) + cannelure * 1.7 + strate
        return np.maximum(d, y - 72 - 2.2 * fbm(x, 0, z, 9, 2, 5))
    roche = Forme(f, (-34, -3, -34), (34, 77, 34))
    amas = union([sphere(P(*c), s).bruiter(2.6, 7, i, crete=True) for i, (c, s) in enumerate(
        [((21, 1, 14), 8), ((-23, 0, 10), 9), ((12, 0, -25), 9), ((-17, 1, -19), 8), ((27, -1, -7), 6), ((-6, -1, 27), 6)])])

    b.sculpter(roche | amas, par_pente(melange({"moss_block": 3, "grass_block": 4, "mossy_cobblestone": 1}, 6), melange({"moss_block": 1, "stone": 2}, 4), "stone",
                                       seuils=(.72, .58)))
    # creux sombres, arêtes claires, coulures de pluie : c'est le relief qui décide de la teinte
    nuancer(b, "stone", ["deepslate", "cobbled_deepslate", "tuff", "tuff", "andesite", "stone", "andesite", "stone", "polished_andesite", "diorite"],
            hauteur=.25, relief=1.1, dessus=.1, bruit=.5, grain=.25, echelle=13, coulures=.55, biais=.1, graine=2)


def construire():
    b = Build("dragon_oriental", (-52, 52), (-4, 134), (-42, 80), graine=7)
    piton(b)

    # -- pavillon au sommet, à demi caché ----------------------------------------------------------------------------
    b.boite((-6, 72, -10), (6, 73, 1), "stone_bricks")
    b.boite((-7, 73, -11), (7, 73, 2), "polished_andesite")
    for x in (-5, 0, 5):
        for z in (-9, 0):
            if x or z:
                b.boite((x, 74, z), (x, 79, z), "red_concrete")
                b.poser(x, 74, z, "chiseled_stone_bricks")
    for x0, z0, x1, z1 in ((-5, -9, 5, -9), (-5, 0, 5, 0), (-5, -9, -5, 0), (5, -9, 5, 0)):
        b.boite((x0, 79, z0), (x1, 79, z1), "stripped_dark_oak_log[axis=%s]" % ("x" if z0 == z1 else "z"))
        b.boite((x0, 74, z0), (x1, 74, z1), "dark_oak_fence", "vide")
    b.vide((-2, 74, 0), (2, 74, 0))
    toit(b, -5, -9, 5, 0, 80, "dark_prismarine", pente=1.1, profil="chinois", releve=3, debord=3, escalier="dark_prismarine_stairs", faitage="gold_block")
    b.poser(0, 78, -4, "lantern[hanging=true]")
    b.poser(0, 79, -4, "chain[axis=y]")

    # -- corps --------------------------------------------------------------------------------------------------------
    pts, dos = [], []
    n = 30
    for i in range(n + 1):
        t = i / n
        a = np.radians(200 - 620 * t)
        y = 9 + 56 * t ** 1.05 + 2.2 * np.sin(t * 19)
        R = np.interp(y, [0, 12, 26, 40, 56, 70], [24, 21, 18.5, 17.5, 18.5, 20]) + 1.5 * np.sin(t * 23) - 3 * (1 - min(t * 6, 1))
        pts.append(P(R * np.sin(a), y, R * np.cos(a)))
        dos.append(P(np.sin(a), .55, np.cos(a)))
    # queue libre, puis encolure en S vers l'avant
    pts = [P(30, 26, -31), P(33, 17, -26), P(26, 10, -24)] + pts[2:-2] + [P(-22, 71, 9), P(-20, 85, 18), P(-9, 95, 20), P(1, 98, 27), P(4, 95, 37)]
    dos = [P(.6, .3, -.6), P(.8, .2, -.6), P(.6, .6, -.6)] + dos[2:-2] + [P(-1, .2, .3), P(-.9, .5, -.2), P(-.3, .9, -.5), P(0, 1, -.1), P(0, 1, .1)]
    e = Echine(pts, [.6, 1.8, 3, 4.2, 5.2, 6, 6.6, 6.9, 6.9, 6.7, 6.2, 5.6, 5.2, 5.2, 5.6], dos)
    L = e.long
    b.sculpter(e.forme(.035, 9), e.peau(JADE, VENTRE, taille=4.2, ouverture=.78, plaque=3.4, bande="gold_block", graine=2))

    # crête en flammes, plus haute au garrot
    for i, s in enumerate(e.pas(3.1, 10, L - 16)):
        h = 3.2 + 3.6 * np.sin(np.pi * min(s / L * 1.15, 1)) + (1.8 if i % 3 == 0 else 0)
        i0, n0, t0 = e.point(s, 0, -1), e.normale(s), -e.tangente(s)
        flamme(b, [i0, i0 + n0 * h * .6 + t0 * h * .25, i0 + n0 * h + t0 * h * .95], [1.35, 1.1, .5], FLAMME, "vide")
    # queue en panache
    for a, l in ((-1.1, 11), (-.55, 15), (0, 18), (.55, 15), (1.1, 11), (1.9, 8), (-1.9, 8)):
        p, t0, n0, g0 = e.p[8], -e.t[4], e.d[4], e.g[4]
        v = t0 * np.cos(a) + (n0 * .8 + g0 * .6) * np.sin(a)
        flamme(b, [p, p + v * l * .5 + P(0, 1, 0), p + v * l + P(0, l * .22, 0)], [1.9, 1.6, .5])

    # -- pattes -------------------------------------------------------------------------------------------------------
    peau_m = matiere(JADE, lambda c: .5 + .5 * fbm(c.x, c.y, c.z, 4, 2, 6) + .3 * c.ny + .1, .8, 5)
    ongle = matiere(CORNE, lambda c: .6 + .2 * c.ny, .5)

    def membre(s, angle, coude, cheville, pied, avant, r=(4.6, 3.1, 2.1)):
        h = e.point(s, angle, -2.5)
        chair, serres = patte(h, h + P(*coude), P(*cheville), P(*pied), r, 5, 6, avant)
        b.sculpter(chair, peau_m)
        b.sculpter(serres, ongle)
        # flammes au coude
        c = h + P(*coude)
        v = (c - P(*cheville)) / np.linalg.norm(c - P(*cheville))
        for q in (-1, 0, 1):
            w = v + np.cross(v, P(0, 1, 0)) * q * .5
            flamme(b, [c, c + w * 4 + P(0, 1.2, 0), c + w * 8.5 + P(0, 3.5, 0)], [1.5, 1.1, .5])
        return P(*pied)
    s_av, s_ar = L * .80, L * .40
    p1 = e.p[e._i(s_av)]
    pied = membre(s_av, 1.9, (-9, -5, 6), p1 + P(-8, -9, 17), p1 + P(-3, -6, 25), (.25, .15, 1))
    perle = pied + P(2, 6, 4)
    b.sculpter(sphere(perle, 4.1), matiere(["ochre_froglight", "ochre_froglight", "pearlescent_froglight", "sea_lantern"], lambda c: .5 + .5 * c.ny, .6))
    for k in range(7):
        a = k * 2 * np.pi / 7
        v = P(np.cos(a), .5 + .4 * np.sin(k * 2.1), np.sin(a))
        flamme(b, [perle + v * 3.2, perle + v * 5.2 + P(0, 2, 0), perle + v * 6 + P(0, 6 + k % 3, 0)], [1.5, 1.1, .5], FLAMME[2:], "vide")
    q = e.p[e._i(s_av + 6)]
    membre(s_av + 6, -1.2, (7, 1, 9), q + P(15, -6, 12), q + P(17, -12, 7), (.5, -.9, .1))
    for s0, sg in ((s_ar, 1), (s_ar + 7, -1)):
        q = e.p[e._i(s0)]
        o = P(q[0], 0, q[2]) / np.hypot(q[0], q[2])
        l = np.cross(o, P(0, 1, 0))
        c = q + o * 9 + l * 7 + P(0, sg * 9, 0)
        k = P(q[0], 0, q[2]) - o * 2 + l * 15 + P(0, q[1] + sg * 13, 0)
        membre(s0, sg * 1.0, tuple(c - e.point(s0, sg, -2.5)), k + o * 4.5, k, tuple(l * .9 - o * .45 + P(0, sg * .3, 0)), (5, 3.6, 2.4))

    tete(b, P(4, 95.5, 41), lacet=14, tangage=9)

    # -- végétation accrochée ------------------------------------------------------------------------------------------
    def pin(x, y, z, h, g, penche=.5):
        arbre(b, x, y, z, h, 1.05, "spruce_log", {"spruce_leaves": 4, "dark_oak_leaves": 2, "azalea_leaves": 1}, "etale", penche, graine=g)
    pin(9, 72, -12, 19, 3)
    pin(-10, 72, -9, 14, 8)
    for x, z, h, g in ((24, 15, 14, 2), (-24, 11, 17, 5), (13, -26, 15, 9), (-18, -20, 12, 4), (-7, 26, 9, 6)):
        y = b.hauteur(x, z)
        if y is not None and y < 20:
            pin(x, y, z, h, g, .35)
    semer(b, {"short_grass": 6, "fern": 4, "moss_carpet": 3, "azalea": 1, "flowering_azalea": .6, "pink_petals[flower_amount=4]": 1.5}, .5, graine=3)
    lierre(b, .16, 9, graine=3, support=("stone", "andesite", "tuff", "deepslate", "diorite"))
    b.vide((-52, -4, -42), (52, -2, 74))
    b.poser(25, -1, 3, "air")                             # une touffe qui y perd sa terre
    return finir(b)


def tete(b, o, lacet=0, tangage=0):
    """Tête longue d'environ 28 blocs, dessinée face au sud puis orientée."""
    a, t = np.radians(lacet), np.radians(tangage)

    def T(x, y, z):
        y, z = y * np.cos(t) - z * np.sin(t), y * np.sin(t) + z * np.cos(t)
        return o + P(x * np.cos(a) + z * np.sin(a), y, -x * np.sin(a) + z * np.cos(a))

    def tb(pts, r):
        return tube([T(*p) for p in pts], r)

    def deux(pts, r):
        return [tb([(s * p[0], p[1], p[2]) for p in pts], r) for s in (1, -1)]

    crane = union(tb([(0, 0, -6), (0, 1, 0), (0, 1.2, 6)], [6.4, 6.9, 5.6]), tb([(0, .8, 5), (0, -.2, 12), (0, .6, 19)], [5.2, 4.0, 4.0]),
                  *deux([(4.2, -1.8, 2), (3.6, -2, 11), (2.6, -1.2, 19)], [2.8, 2.3, 2.2]), *deux([(1.9, 2.8, 17.5), (2.1, 2.7, 20.5)], [2.4, 2.1]),
                  *deux([(5.4, -2.6, -3), (5.6, -3.4, 2)], [3.6, 3]), k=2.2)
    machoire = union(tb([(0, -5.6, -4), (0, -9.4, 4), (0, -10.4, 15)], [4.4, 3.1, 2.5]), *deux([(3.4, -6.4, -1), (2.7, -9.2, 7), (1.2, -10, 15)], [2.4, 1.8, 1.8]), k=2)
    dessus = o[1]

    def teinte(c):
        return .46 + .34 * c.ny + .5 * fbm(c.x, c.y, c.z, 4.5, 3, 11) + .012 * (c.y - dessus)
    b.sculpter(union(crane, machoire, k=1.2), matiere(JADE, teinte, .7, 2))
    # intérieur de la gueule
    b.sculpter(union(tb([(0, -4.4, 1), (0, -5.6, 9), (0, -5.4, 20)], [2.6, 2.6, 2.7]), tb([(0, -6, 8), (0, -6, 21)], [2.9, 3])), "air")
    b.sculpter(union(tb([(0, -4.2, -2), (0, -4.6, 1)], [3, 2.6])), "nether_wart_block", "plein")
    b.sculpter(tb([(0, -7.4, 1), (0, -7.6, 9), (0, -6.4, 16), (1, -7.6, 22), (2, -10.5, 25)], [1.7, 1.6, 1.4, 1.1, .6]),
               matiere(["crimson_hyphae", "nether_wart_block", "red_concrete", "pink_terracotta"], lambda c: .5 + .4 * c.ny, .5))
    # lèvres, dents
    liseret = matiere(["yellow_terracotta", "honeycomb_block", "raw_gold_block", "gold_block"], lambda c: .55 + .4 * c.ny, .5)
    b.sculpter(union(*deux([(5, -3.6, 1), (4.5, -4, 9), (3.5, -3.3, 17), (1, -2.4, 21.5)], [1, .95, .95, .9]), *deux([(3.8, -8, 2), (3.1, -8.6, 9), (1.4, -8.7, 16.6)], [.95, .9, .9])), liseret)
    for z, l, x in ((18.5, 5.2, 3), (15, 2.4, 3.6), (12.3, 3.2, 3.9), (9.4, 2.2, 4.1), (6.6, 2.6, 4.3)):
        b.sculpter(union(*deux([(x, -3.4, z), (x * .97, -3.6 - l * .6, z + .3), (x * .92, -3.6 - l, z + .1)], [1.0, .8, .5])), "quartz_block", seuil=.05)
    for z, l, x in ((16, 4, 1.9), (12.8, 2, 2.4), (9.8, 2.6, 2.8), (6.8, 1.8, 3.1)):
        b.sculpter(union(*deux([(x, -8, z), (x, -8 + l, z + .2)], [.95, .5])), "smooth_quartz", seuil=.05)
    # naseaux, arcades, yeux
    b.sculpter(union(*deux([(2.3, 2.7, 22.2), (2.6, 3, 20.5)], [1.05, .9])), "black_concrete", "plein")
    b.sculpter(union(*deux([(5.3, 2.2, 5.6), (4.8, 2, 8)], [2.3, 1.8])), "black_concrete", "plein")
    b.sculpter(union(*deux([(5.3, 2.1, 6.1), (5.0, 2, 7.6)], [1.65, 1.45])), "ochre_froglight")
    b.sculpter(union(*deux([(6.5, 2.1, 7.2), (6.4, 2.1, 7.6)], [.75, .75])), "black_concrete", "plein", seuil=.05)
    for s in (1, -1):
        for d in ([(3.2, 4.6, 10.5), (5.2, 6, 6), (8.6, 8.4, -1), (11, 12.5, -6)], [(4.6, 5.2, 7), (7.8, 5.6, 1.5), (12, 6.6, -4), (14.5, 9.5, -9)]):
            flamme(b, [T(s * p[0], p[1], p[2]) for p in d], [1.5, 1.8, 1.2, .5], ["raw_gold_block", "honeycomb_block", "orange_concrete", "orange_terracotta", "red_concrete"])
        # oreille
        flamme(b, [T(s * 6.4, 1.6, -3), T(s * 10.5, 3, -7), T(s * 13.5, 1.6, -13)], [2, 1.9, .5], JADE[1:])
        # bois de cerf
        for d, r in (([(3.2, 5.5, -2), (5, 12, -7), (8.4, 18, -9.5), (8, 25, -14), (10.5, 30, -19)], [1.9, 1.7, 1.4, 1.1, .5]), ([(5, 12, -7), (9.4, 14, -4), (12, 18.5, -2.4)], [1.4, 1.1, .5]),
                     ([(8.4, 18, -9.5), (13, 21, -9), (15.4, 26, -10)], [1.25, 1, .5]), ([(8, 25, -14), (4.6, 28, -15), (3.6, 32, -17)], [1, .85, .5])):
            flamme(b, [T(s * p[0], p[1], p[2]) for p in d], r, CORNE, flou=.7)
        # moustaches
        flamme(b, [T(s * p[0], p[1], p[2]) for p in ((3.4, .6, 20.5), (9, 3.6, 25), (14.5, 0, 22), (18, -8, 19), (24, -11, 24), (28, -5, 27))], [1.05, .95, .85, .75, .65, .55], ["honeycomb_block", "raw_gold_block", "gold_block", "yellow_concrete"])
        # favoris et barbe
        for k, d in enumerate((((5, -6, -2), (8.5, -10, -5), (9.4, -16, -10)), ((3.8, -9, 2), (6, -13.5, 0), (6.4, -20, -5)), ((1.8, -11, 9), (2.8, -15.4, 8), (2.2, -21.5, 4)), ((7, -2, -5), (12.4, -4.5, -10), (17, -4, -17)))):
            flamme(b, [T(s * p[0], p[1], p[2]) for p in d], [1.7, 1.5, .5])
    flamme(b, [T(0, -11, 14.5), T(0, -16, 15), T(0, -23, 11)], [1.6, 1.5, .5])
    b.sculpter(union(*[tb([(0, 5.4 + i * .1, 9 - i * 4), (0, 7 + i * .5, 8 - i * 4), (0, 9 + i, 5.4 - i * 4)], [1.2, 1, .5]) for i in range(4)]), liseret)
    # crinière en couronne autour de la nuque
    rng = np.random.default_rng(5)
    for k in range(34):
        an = -2.5 + 5.0 * (k % 17) / 16 + rng.uniform(-.08, .08)
        rang, l = k // 17, rng.uniform(10, 17)
        v = P(np.sin(an), np.cos(an), 0)
        z = -5 - rang * 5
        p = v * (5.6 + rang * .3) + P(0, .4, z)
        m = p + v * l * .42 + P(0, 0, -l * .4)
        f = p + v * l * .62 + P(0, l * .16, -l * 1.05)
        flamme(b, [T(*p), T(*m), T(*f)], [2, 1.7, .5], FLAMME, "vide")
