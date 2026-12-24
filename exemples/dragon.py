"""Organique structurel : dragon dressé sur un rocher, ailes déployées (asset unique).

Montre : ligne de force en courbe, membres fondus au corps, membranes, dégradé ventre/dos, tête détaillée."""
import numpy as np

from buildkit import Build, capsule, courbe, ellipsoide, finir, melange, par_pente, sphere, tube, union, ventre_dos, voile
from buildkit.matieres import degrade, si

EXPORT = dict(versions=["1.21", "1.16.5"], formats=("schem", "litematic"), face=0, mur_max=14)


def P(*a):
    return np.array(a, float)


def construire():
    b = Build("dragon", (-68, 68), (-3, 104), (-62, 58), graine=4)

    # -- rocher -----------------------------------------------------------------------------------------------------
    roche = union(ellipsoide((0, 4, -4), (25, 15, 21)), ellipsoide((13, 2, 9), (15, 11, 13)), ellipsoide((-15, 1, 7), (15, 9, 14)), k=6)
    roche = roche.bruiter(4.5, 15, 3, 4, crete=True)
    b.sculpter(roche, par_pente(melange({"moss_block": 3, "grass_block": 2, "tuff": 1}, 6), melange({"tuff": 2, "andesite": 2, "stone": 1}, 5),
                                melange({"deepslate": 2, "tuff": 2, "cobbled_deepslate": 1}, 7)))
    b.vide((-68, -3, -62), (68, -1, 58))

    # -- corps : une seule ligne de force, de la queue à la tête -----------------------------------------------------
    dos = [P(30, 3, -44), P(38, 7, -26), P(24, 14, -13), P(6, 23, -11), P(0, 35, -7), P(0, 47, 0), P(-1, 60, 1), P(-2, 72, 8), P(0, 79, 19)]
    r = [.7, 2.2, 4.0, 6.8, 9.2, 9.6, 6.4, 4.6, 4.4]
    corps = tube(dos, r, 60, k=1.5)
    poitrail = ellipsoide((0, 43, 3), (9.5, 12, 9))
    corps = corps.fondre(poitrail, 5)

    # -- pattes, dessinées à gauche puis reflétées -------------------------------------------------------------------
    hanche, genou, talon, pied = P(7, 24, -10), P(17, 25, 1), P(16, 16, -6), P(17, 13.5, 4)
    arriere = union(capsule(hanche, genou, 7, 4.6), capsule(genou, talon, 4.2, 2.6), capsule(talon, pied, 2.6, 2.2), k=3)
    epaule, coude, poignet = P(8, 48, 5), P(16, 38, 9), P(13, 31, 20)
    avant = union(capsule(epaule, coude, 5, 3.3), capsule(coude, poignet, 3.2, 2.2), k=3)
    griffes = []
    for base, dirs in ((pied, ((-3, -1.8, 5), (0, -1.8, 6.5), (3.4, -1.8, 5))), (poignet, ((-3, -2, 4), (0, -2.5, 5), (3, -2, 4)))):
        for d in dirs:
            m = base + P(*d) * .62
            griffes.append((base, m, base + P(*d)))
    doigts = union([capsule(a, m, 1.8, 1.3) for a, m, _ in griffes], k=1)
    membres = union(arriere, avant, doigts, k=2).miroir("x")

    # -- cou et tête ------------------------------------------------------------------------------------------------
    t = P(0, 81, 24)
    crane = union(ellipsoide(t, (5.2, 4.6, 6.4)), ellipsoide(t + (0, -.6, 9), (3.4, 2.5, 7.4)), ellipsoide(t + (0, .9, 15), (2.7, 1.7, 2.2)), k=3)
    joues = union(ellipsoide(t + (3.6, -1.6, 1), (2.6, 3, 4.2)), ellipsoide(t + (3.1, 3.1, 4.6), (1.5, 1.2, 3.4)), k=1).miroir("x")
    machoire = union(ellipsoide(t + (0, -5.6, 5), (3.1, 1.5, 5)), ellipsoide(t + (0, -7.4, 11), (2.4, 1.2, 4.6)), k=2)
    tete = union(crane, joues, machoire, k=1.5)
    animal = union(corps, membres, tete, k=3.2)

    ecailles = ventre_dos("smooth_sandstone", melange({"red_terracotta": 3, "red_concrete": 2, "red_nether_bricks": 1}, 5, 2),
                          melange({"red_nether_bricks": 3, "nether_bricks": 2, "nether_wart_block": 1}, 5, 5))
    b.sculpter(animal, ecailles)

    # ventre clair, en plaques qui suivent la courbe du corps
    ligne = courbe(dos, 260)
    from scipy.spatial import cKDTree
    arbre = cKDTree(ligne)
    tang = np.gradient(ligne, axis=0)
    tang /= np.linalg.norm(tang, axis=1)[:, None]
    # « dessous » local : l'avant du corps quand il se dresse
    avant_v = P(0, -.45, 1) - tang * (tang @ P(0, -.45, 1))[:, None]
    avant_v /= np.linalg.norm(avant_v, axis=1)[:, None]

    def ventre(c):
        p = np.c_[c.x, c.y, c.z]
        _, i = arbre.query(p)
        q = p - ligne[i]
        n = np.linalg.norm(q, axis=1) + 1e-6
        return ((q * avant_v[i]).sum(1) / n > .74) & (n > 2) & (i > 70) & (i < 238)

    def plaque(c):
        return arbre.query(np.c_[c.x, c.y, c.z])[1] % 9 < 2
    b.repeindre(si(lambda c: ventre(c) & (np.abs(c.x) < 9), si(plaque, "cut_sandstone", "smooth_sandstone"), lambda c: _garder(b, c)),
                ["red_terracotta", "red_concrete", "red_nether_bricks", "nether_bricks", "nether_wart_block", "smooth_sandstone"])

    # -- crête dorsale ----------------------------------------------------------------------------------------------
    for i in range(12, 246, 9):
        p, nrm = ligne[i], -avant_v[i]
        rr = np.interp(i / 259, np.linspace(0, 1, len(r)), r)
        h = 2.6 + 3.2 * np.sin(np.pi * i / 259)
        f = tang[i]
        b.sculpter(union(capsule(p + nrm * rr * .85, p + nrm * (rr + h) - f * h * .55, 1.35, .5)), "polished_blackstone", mode="vide")
    for a, m, f in griffes:
        for s in (1, -1):
            q = P(s, 1, 1)
            b.sculpter(capsule(m * q, (f + P(0, -.6, .8)) * q, 1.15, .55), "polished_blackstone")

    # -- gueule, cornes, yeux ----------------------------------------------------------------------------------------
    b.sculpter(union(capsule(t + (0, -3.6, 4), t + (0, -3.7, 17), 1.8, 1.5)), "air")
    b.sculpter(capsule(t + (0, -4.9, 3), t + (0, -4.6, 13), 1.1, .7), "nether_wart_block")
    for s in (1, -1):
        for z, dy in ((16, -1.2), (13, -1.9), (10, -2.1), (7, -2.3)):
            x = s * (1 if z > 15 else 2)
            y = int(round(t[1] + dy - 1))
            b.poser(x, y, t[2] + z, "quartz_block")
            b.poser(x, y - 3, t[2] + z - 2, "quartz_block", si_vide=True)
        b.sculpter(tube([t + (s * 3, 3, -3), t + (s * 6, 8, -9), t + (s * 7.5, 11, -18), t + (s * 5.5, 16, -25)], [2.1, 1.7, 1.2, .5]),
                   degrade(["polished_blackstone", "deepslate", "tuff", "bone_block"], t[2] - 3, t[2] - 25, "z"))
        b.sculpter(tube([t + (s * 5, -1, -3), t + (s * 9, -1, -8), t + (s * 11, 1, -13)], [1.5, 1.1, .5]), "polished_blackstone")
        b.sculpter(tube([t + (s * 4, -4, 0), t + (s * 7, -6, -4), t + (s * 8, -6, -8)], [1.2, .9, .5]), "polished_blackstone")
        b.sculpter(sphere(t + (s * 4.4, 1.3, 5.2), 1.5), "polished_blackstone")
        b.boite((s * 5, t[1] + 1, t[2] + 5), (s * 5, t[1] + 1, t[2] + 6), "shroomlight")
        b.sculpter(sphere(t + (s * 2, 2.3, 16), .7), "blackstone")

    # -- ailes -------------------------------------------------------------------------------------------------------
    for s in (1, -1):
        q = P(s, 1, 1)
        attache, coude_a, main = P(6, 52, -4) * q, P(24, 68, -16) * q, P(33, 86, -12) * q
        bouts = [P(50, 98, -18) * q, P(64, 80, -28) * q, P(63, 58, -34) * q, P(50, 40, -34) * q, P(28, 33, -26) * q]
        os_ = [tube([attache, coude_a, main], [3.6, 2.7, 2.2], k=1)]
        rayons = []
        for i, bout in enumerate(bouts):
            mil = (main + bout) / 2 + P(4 * s, 5 - i, -3)
            rayons.append([main, mil, bout])
            os_.append(tube(rayons[-1], [1.7, 1.25, .6]))
        for i in range(len(bouts) - 1):
            b.sculpter(voile(rayons[i], rayons[i + 1], .78, ventre=-2.5 + i * .3),
                       degrade(["nether_wart_block", "red_nether_bricks", "red_terracotta", "orange_terracotta"], 0, 44,
                               lambda c, m=main: np.sqrt((c.x - m[0]) ** 2 + (c.y - m[1]) ** 2 + (c.z - m[2]) ** 2), flou=.5, bruit=.12), mode="vide")
        b.sculpter(voile([*rayons[-1][::-1]], [P(16, 30, -20) * q, P(9, 40, -12) * q, coude_a, main], .78),
                   melange({"nether_wart_block": 2, "red_nether_bricks": 1}, 6), mode="vide")
        b.sculpter(union(os_), melange({"nether_bricks": 2, "red_nether_bricks": 1}, 4, 8))
        b.sculpter(capsule(main, main + P(2 * s, 6, 3), 1.4, .5), "polished_blackstone")

    # bout de queue en fer de lance
    b.sculpter(union(ellipsoide(dos[0], (3.8, 1.2, 5)), k=0), "polished_blackstone")
    return finir(b)


def _garder(b, c):
    e = np.array(b.etats, object)
    return e[b.a[c.x - b.o[0], c.y - b.o[1], c.z - b.o[2]]]
