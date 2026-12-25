"""Biomes : terrain sculpté, grandes taches de matières, assets semés en étages, et préfabs carrés qui se raccordent.

    b = prefab("foret_geante", "crete", taille=96, graine=4)     # une tuile, bords standard
    m = mosaique(tuiles, 3)                                       # tuiles assemblées
    c = carte("jungle_abyssale", 240, 240, graine=2)              # terrain continu, sans découpe

Toutes les tuiles d'une même taille ont le même bord, symétrique, sur leurs quatre côtés : n'importe laquelle se pose à côté
de n'importe quelle autre, dans n'importe quel sens, même d'un autre biome. y = 0 est la surface moyenne du bord."""
from dataclasses import dataclass, field, replace

import numpy as np
from scipy import ndimage as nd

from .assets import asset, choisir, fils
from .bruit import blanc, fbm
from .build import Build


@dataclass
class Biome:
    """Recette de biome. Les listes de blocs forment des taches (une par bloc) ; répéter un bloc agrandit sa part.

    assets : (famille, (h_min, h_max), thème, nombre pour 100 x 100 blocs, pente maximale[, options de l'asset])
    semis : (bloc, part, blocs de sol acceptés ou None) posé sur la surface
    grains : (bloc, part) mêlés à la surface plate, isolés : lueurs, verre, cailloux"""
    falaise: list
    dessus: list
    assets: list
    semis: list = field(default_factory=list)
    grains: list = field(default_factory=list)
    grains_falaise: list = field(default_factory=list)
    coeur: str = "stone"
    tache: float = 13.          # taille des taches de falaise
    etire: float = 2.6          # allongement vertical des taches
    tache_dessus: float = 9.
    colonnes: float = 1.        # décrochements verticaux des pentes, colonne par colonne
    pente: float = 1.5          # au-delà, la falaise remplace le dessus
    amplitude: float = 34.
    eau: float | None = None
    bloc_eau: str = "water"
    lianes: tuple | None = None  # (nombre pour 100 x 100, longueur, blocs, bout) sous les surplombs et les assets
    batis: list = field(default_factory=list)   # ruines, statues : (famille, (h_min, h_max), style, nombre pour 100 x 100[, options])
    ambiance: dict = field(default_factory=dict)


BIOMES = {
    "foret_geante": Biome(
        falaise=["deepslate", "stone", "cobbled_deepslate", "granite", "andesite", "stone", "blackstone", "moss_block", "polished_granite"],
        dessus=["grass_block", "grass_block", "moss_block", "podzol", "moss_block", "coarse_dirt"],
        assets=[("sequoia", (58, 88), "foret", 3.5, 2.2), ("champignon_cone", (34, 62), "automne", 2.2, 2.), ("champignon_plat", (24, 42), "foret", 1.8, 1.6), ("champignon_plat", (18, 30), "automne", 2, 1.6), ("bouquet_champignons", (20, 38), "foret", 2.4, 1.8),
                ("chene_geant", (20, 30), "foret", 3, 2.), ("aiguille", (16, 34), "foret", 4, 9.), ("champignon_cone", (16, 30), "foret", 4, 2.), ("tronc_couche", (18, 28), "foret", 4, .9), ("sequoia", (16, 34), "foret", 9, 2.4),
                ("champignon_cloche", (9, 18), "automne", 12, 2.5), ("fougere", (7, 13), "foret", 34, 2.5), ("fleur_geante", (8, 14), "foret", 5, 1.5), ("rochers", (4, 9), "foret", 14, 9.), ("palmier", (14, 22), "foret", 1.5, 1.6), ("buisson", (3, 6), "foret", 20, 2.5), ("champignon_plat", (5, 9), "foret", 22, 2.5), ("chene_geant", (7, 11), "foret", 36, 2.5)],
        semis=[("short_grass", .22, None), ("fern", .14, None), ("large_fern", .05, None), ("azalea", .012, None), ("flowering_azalea", .012, None), ("red_mushroom", .006, None), ("moss_carpet", .05, None)],
        grains=[("shroomlight", .0025), ("mossy_cobblestone", .02)], ambiance=dict(ambiance="jour", brume=.0016),
        batis=[("tour_ruinee", (34, 48), "mousse", .22), ("temple_rond", (24, 32), "mousse", .22), ("tete_geante", (28, 40), "mousse", .22), ("arches", (24, 34), "mousse", .18), ("portail", (26, 34), "mousse", .12)]),
    "recif_onirique": Biome(
        falaise=["obsidian", "black_concrete", "purple_terracotta", "blackstone", "blue_terracotta", "crying_obsidian", "purple_concrete", "orange_terracotta"],
        dessus=["black_concrete", "orange_terracotta", "yellow_terracotta", "purple_terracotta", "blackstone", "brown_terracotta", "honeycomb_block"],
        assets=[("corail_main", (64, 92), "crepuscule", 1.5, 2.5), ("voile_de_verre", (44, 84), "prisme", 1.6, 3.), ("cristaux", (24, 44), "prisme", 2.2, 3.), ("corail_main", (20, 36), "crepuscule", 3, 3.), ("corail_eventail", (18, 30), "braise", 3.5, 3.),
                ("corail_tubes", (12, 24), "crepuscule", 5, 3.), ("corail_eventail", (10, 18), "crepuscule", 9, 3.), ("cristaux", (7, 14), "crepuscule", 16, 4.), ("corail_main", (8, 14), "ambre", 12, 4.), ("corail_tubes", (6, 10), "feerie", 24, 4.), ("bulbes", (9, 16), "crepuscule", 9, 3.), ("fougere", (5, 9), "crepuscule", 26, 3.)],
        semis=[("dead_brain_coral_fan[waterlogged=false]", .10, None), ("dead_tube_coral_fan[waterlogged=false]", .06, None), ("amethyst_cluster[facing=up]", .02, None), ("candle[candles=3,lit=true]", .004, None)],
        grains=[("pearlescent_froglight", .005), ("magenta_stained_glass", .02), ("purple_stained_glass", .03), ("ochre_froglight", .003)], grains_falaise=[("amethyst_block", .03), ("magenta_stained_glass", .01)],
        coeur="blackstone", amplitude=24, etire=1.8, ambiance=dict(ambiance="couchant", brume=.0007),
        batis=[("portail", (28, 40), "end", .20), ("monument_flottant", (34, 48), "end", .20), ("arches", (24, 34), "end", .18), ("main_geante", (28, 40), "end", .15)]),
    "hautes_terres": Biome(
        falaise=["orange_terracotta", "brown_terracotta", "purple_terracotta", "orange_terracotta", "blue_terracotta", "acacia_planks", "red_terracotta", "yellow_terracotta", "black_terracotta"],
        dessus=["end_stone", "end_stone_bricks", "lime_terracotta", "end_stone", "orange_terracotta", "yellow_terracotta", "green_terracotta"],
        assets=[("rocher_fendu", (24, 40), "braise", 1.8, 3.5), ("champignon_disque", (24, 40), "fauve", 1.5, 3.), ("arbre_mort", (26, 44), "braise", 2, 3.), ("parasol", (22, 34), "savane", 1.4, 2.5), ("calice", (22, 38), "fauve", .8, 3.), ("orgues", (12, 24), "fauve", 1.6, 9.),
                ("aiguille", (14, 34), "fauve", 4, 9.), ("champignon_disque", (8, 16), "fauve", 5, 4.), ("rocher_fendu", (6, 12), "braise", 8, 5.), ("chene_geant", (9, 15), "crepuscule", 3, 2.5), ("arbre_mort", (8, 16), "braise", 12, 4.), ("fougere", (4, 6), "savane", 14, 3.), ("buisson", (3, 5), "savane", 16, 3.), ("rochers", (3, 6), "fauve", 12, 6.)],
        semis=[("dead_bush", .10, None), ("dead_horn_coral_fan[waterlogged=false]", .05, None), ("lime_carpet", .02, None)], grains=[("lime_stained_glass", .09), ("yellow_stained_glass", .04), ("ochre_froglight", .004)], grains_falaise=[("honeycomb_block", .012)],
        coeur="terracotta", tache=12, etire=2.8, colonnes=1.6, pente=1.3, amplitude=52, ambiance=dict(ambiance="couchant", brume=.0007),
        batis=[("crane", (16, 24), "savane", .25), ("arches", (26, 36), "badlands", .18), ("tour_orque", (32, 42), "badlands", .20), ("hutte_orque", (18, 22), "badlands", .20), ("epee_geante", (34, 50), "basalte", .10), ("obelisque", (24, 34), "badlands", .15)]),
    "jungle_abyssale": Biome(
        falaise=["blackstone", "dark_prismarine", "deepslate", "blue_terracotta", "warped_wart_block", "cyan_terracotta", "black_concrete", "warped_planks"],
        dessus=["warped_nylium", "dark_prismarine", "warped_wart_block", "warped_nylium", "blue_terracotta", "prismarine"],
        assets=[("banian", (50, 76), "abysse", .9, 2.), ("parasol", (34, 56), "crepuscule", 2.2, 2.5), ("saule", (22, 34), "feerie", 2, 2.), ("chene_geant", (22, 34), "feerie", 2.2, 2.5), ("aiguille", (24, 48), "feerie", 2.2, 9.), ("champignon_cloche", (18, 30), "crepuscule", 2.5, 2.5),
                ("parasol", (13, 22), "crepuscule", 6, 3.), ("saule", (9, 16), "feerie", 16, 3.), ("champignon_cloche", (6, 13), "cerisier", 12, 3.), ("corail_tubes", (6, 10), "feerie", 14, 3.), ("fougere", (6, 12), "feerie", 40, 3.), ("chene_geant", (7, 12), "crepuscule", 9, 3.), ("fleur_geante", (8, 13), "crepuscule", 7, 2.), ("bulbes", (8, 15), "feerie", 7, 3.), ("orgues", (12, 24), "feerie", 1.5, 9.), ("buisson", (3, 6), "abysse", 18, 3.)],
        semis=[("warped_roots", .22, ["warped_nylium"]), ("nether_sprouts", .16, ["warped_nylium"]), ("warped_fungus", .02, ["warped_nylium"]), ("glow_lichen[down=true]", .03, None), ("sea_pickle[pickles=3,waterlogged=false]", .01, None)],
        grains=[("shroomlight", .005), ("verdant_froglight", .003), ("sea_lantern", .002)], grains_falaise=[("prismarine_bricks", .02), ("verdant_froglight", .001)], coeur="deepslate", amplitude=40, lianes=(60, 14, ["cyan_stained_glass_pane"], "shroomlight"), ambiance=dict(ambiance="abysse", brume=.0022),
        batis=[("temple_rond", (28, 38), "difforme", .20), ("portail", (28, 38), "sculk", .20), ("hibou", (30, 42), "difforme", .15), ("colonnade", (18, 24), "difforme", .18), ("tete_geante", (30, 40), "sculk", .15)]),
}

# -- reliefs ------------------------------------------------------------------------------------------------------------

def _massif(x, z, g, ech, crete=.6):
    """Relief 0..1 à crêtes, tordu par lui-même."""
    dx, dz = ech * .35 * fbm(x, 3, z, ech * .9, 2, g + 1), ech * .35 * fbm(x, 9, z, ech * .9, 2, g + 2)
    a = np.clip(.5 + .75 * fbm(x + dx, 0, z + dz, ech, 5, g), 0, 1)
    c = np.clip(.5 + .5 * fbm(x + dx, 5, z + dz, ech * .8, 4, g + 3, crete=True), 0, 1)
    return (1 - crete) * a + crete * c ** 1.3


def _plaine(u, v, x, z, g, A):
    return .22 * A * (_massif(x, z, g, 40, .2) - .35)


def _colline(u, v, x, z, g, A):
    return A * .62 * np.exp(-((u - .1) ** 2 + (v + .05) ** 2) * 2.6) * (.6 + .8 * _massif(x, z, g, 34)) + _plaine(u, v, x, z, g, A)


def _crete(u, v, x, z, g, A):
    a = blanc(g, 5) * np.pi
    q = u * np.cos(a) + v * np.sin(a) + .34 * fbm(x, 0, z, 46, 3, g)
    s = -u * np.sin(a) + v * np.cos(a)
    return A * 1.25 * np.exp(-np.abs(q) ** 1.25 * 4.2) * (1.05 - .5 * s * s) * (.55 + .8 * _massif(x, z, g, 28, .8))


def _gouffre(u, v, x, z, g, A):
    a = blanc(g, 6) * np.pi
    q = np.abs(u * np.cos(a) + v * np.sin(a) + .42 * fbm(x, 0, z, 50, 3, g))
    s = np.abs(-u * np.sin(a) + v * np.cos(a))
    fond = np.clip(1.3 - (q / .27) ** 3, 0, 1) * np.clip((1.05 - s) * 4, 0, 1)
    return -A * .8 * fond + A * .55 * np.exp(-((q - .55) / .22) ** 2) * _massif(x, z, g, 26, .7)


def _lac(u, v, x, z, g, A):
    r = np.hypot(u, v) + .22 * fbm(x, 0, z, 34, 3, g)
    return -12 * np.clip(1.25 - (r / .55) ** 4, 0, 1) + A * .35 * np.exp(-((r - .82) / .16) ** 2) * _massif(x, z, g, 24)


def _pitons(u, v, x, z, g, A):
    m = np.clip(fbm(x, 0, z, 26, 2, g + 7) * 3.2 - .55, 0, 1)
    return A * 1.05 * m ** .55 * (.55 + .6 * _massif(x, z, g, 40)) + _plaine(u, v, x, z, g, A)


RELIEFS = {"plaine": _plaine, "colline": _colline, "crete": _crete, "gouffre": _gouffre, "lac": _lac, "pitons": _pitons}


def _lisse(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _profil(s, demi):
    """Hauteur du bord : même courbe symétrique pour toutes les tuiles."""
    q = np.abs(s) / demi
    return 1.6 * np.cos(q * np.pi) + 1.1 * np.cos(q * np.pi * 3)


# -- pose ---------------------------------------------------------------------------------------------------------------

def _taches(blocs, X, Y, Z, ech, etire, g, bord=None):
    """Indice de bloc par grandes taches franches : le plus fort de plusieurs bruits. bord : (poids, coordonnée symétrique a, b)."""
    m, r = None, np.zeros(X.shape, np.int16)
    for i in range(len(blocs)):
        v = fbm(X, Y / etire, Z, ech, 3, g + 11 * i)
        if bord is not None:
            w, a, c = bord
            v = v * w + (1 - w) * fbm(a, Y / etire, c, ech, 3, 900 + 11 * i)
        v = v + .10 * (blanc(X, Y, Z, g + i) - .5)
        if m is None:
            m = v
        else:
            k = v > m
            m, r = np.where(k, v, m), np.where(k, i, r)
    return r


def poser_terrain(b, h, biome, graine=0, bord=None):
    """Remplit les colonnes de b jusqu'à h (carte de hauteurs) avec les matières du biome. Renvoie (h entier, pente)."""
    x0, y0, z0 = b.o
    X, Z = np.meshgrid(np.arange(b.dim[0]) + x0, np.arange(b.dim[2]) + z0, indexing="ij")
    gx, gz = np.gradient(nd.gaussian_filter(h, .8))
    pente = np.hypot(gx, gz)
    w = 1. if bord is None else bord[0]
    # décrochements : des colonnes de une à deux cases qui dépassent, d'autant plus que la pente est forte
    j = .65 * (blanc(X, 0, Z, graine + 5) - .5) + .6 * (blanc(X // 2, 1, (Z + X // 2) // 2, graine + 6) - .5)
    h = np.round(h + biome.colonnes * np.minimum(pente, 4.) * 1.7 * j * w).astype(int)
    h = np.clip(h, y0 + 2, y0 + b.dim[1] - 2)
    voisin = nd.minimum_filter(h, 3, mode="nearest")
    Y = np.arange(b.dim[1]) + y0
    plein = Y[None, :, None] <= h[:, None, :]
    b.a[plein] = b.id(biome.coeur)
    voisin[[0, -1]] = voisin[:, [0, -1]] = y0                        # la tranche du bord montre aussi les taches de roche
    peau = plein & (Y[None, :, None] >= np.minimum(voisin, h)[:, None, :] - 1)
    i, k, l = np.nonzero(peau)
    f = lambda q: q[i, l]
    P = [v.astype(np.float32) for v in (i + x0, k + y0, l + z0)]
    bb = None if bord is None else tuple(f(q) for q in bord)
    ids = np.array([b.id(q) for q in biome.falaise], np.uint16)[_taches(biome.falaise, *P, biome.tache, biome.etire, graine + 100, bb)]
    for n, (bloc, part) in enumerate(biome.grains_falaise):
        ids[blanc(*P, graine + 60 + n) < part] = b.id(bloc)
    # dessus : cases les plus hautes des pentes douces, lisière irrégulière
    prof = f(h) - (k + y0)
    lim = biome.pente * (1 + .7 * fbm(P[0], 0, P[2], 8, 2, graine + 9) + .5 * (blanc(P[0], 0, P[2], graine + 10) - .5))
    haut = (f(pente) < lim) & (prof <= 0)
    q = [p[haut] for p in P]
    bh = None if bb is None else tuple(v[haut] for v in bb)
    dessus = np.array([b.id(q) for q in biome.dessus], np.uint16)[_taches(biome.dessus, q[0], q[1] * 0, q[2], biome.tache_dessus, 1., graine + 300, bh)]
    for n, (bloc, part) in enumerate(biome.grains):
        dessus[blanc(*q, graine + 80 + n) < part] = b.id(bloc)
    ids[haut] = dessus
    b.a[i, k, l] = ids
    if biome.eau is not None:
        b.a[(~plein) & (Y[None, :, None] <= biome.eau)] = b.id(biome.bloc_eau)
    return h, pente


def amenager(h, biome, graine=0, origine=(0, 0), marge=6, batis=None):
    """Choisit la place des lieux bâtis du biome et aplanit le terrain dessous, en pente douce tout autour.
    Renvoie (hauteurs, [(asset, x, y, z, tour)]). batis : nombre de lieux imposé, sinon selon les densités du biome."""
    rng, h, poses = np.random.default_rng(graine + 501), h.copy(), []
    if not biome.batis or batis == 0:
        return h, poses
    if batis is None:
        n = [e[3] * h.size / 1e4 for e in biome.batis]
        choix = [e for e, k in zip(biome.batis, n) for _ in range(int(k) + (rng.random() < k % 1))]
    else:
        choix = [biome.batis[(graine + i) % len(biome.batis)] for i in range(batis + len(biome.batis) - 1)]
    for k, e in enumerate(sorted(choix, key=lambda q: -q[1][1]) if batis is None else choix):
        if len(poses) == batis:
            break
        for haut in (int(rng.integers(e[1][0], e[1][1] + 1)), e[1][0]):     # trop large pour la tuile : sa plus petite taille, puis le lieu suivant
            a = asset(e[0], haut, e[2], graine * 7 + k, **(e[4] if len(e) > 4 else {}))
            r = int(max(-a.o[0], a.o[0] + a.dim[0], -a.o[2], a.o[2] + a.dim[2])) + 1
            m, meilleur = r + marge, None
            if 2 * m < min(h.shape):
                break
        else:
            continue
        for _ in range(60):
            x, z = int(rng.integers(m, h.shape[0] - m)), int(rng.integers(m, h.shape[1] - m))
            if any((x - u) ** 2 + (z - v) ** 2 < (r + q + 8) ** 2 for u, v, q in ((p[1], p[3], p[5]) for p in poses)):
                continue
            c = h[x - r:x + r + 1, z - r:z + r + 1]
            s = c.std() + .02 * max(0, (biome.eau or -99) + 2 - np.median(c)) * 99
            if meilleur is None or s < meilleur[0]:
                meilleur = (s, x, z, float(np.median(c)))
        if meilleur is None:
            continue
        _, x, z, y = meilleur
        y = round(y)
        i, j = np.ogrid[:h.shape[0], :h.shape[1]]
        d = np.maximum(np.hypot(i - x, j - z) + 2.5 * fbm(i, 0, j, 11, 2, graine + k), 0)
        w = _lisse(1 - (d - r - 1) / (r * .45 + 5))
        h = h * (1 - w) + (y - .01) * w
        poses.append((a, x, y, z, int(rng.integers(4)), r))
    return h, [(a, x + origine[0], y + 1, z + origine[1], t, r) for a, x, y, z, t, r in poses]


def _poser_batis(b, poses):
    """Pose les lieux ; leurs assises descendent jusqu'au terrain."""
    for a, x, y, z, t, r in poses:
        b.coller(a, x, y, z, t)


def _bibliotheque(biome, graine, variantes=3):
    r = []
    for n, e in enumerate(biome.assets):
        f, (h0, h1), th = e[:3]
        opt = e[5] if len(e) > 5 else {}
        nv = variantes if h1 >= 20 else variantes + 1
        r.append([asset(f, int(round(h0 + (h1 - h0) * i / (nv - 1))), th, graine * 13 + 5 * n + i, **opt) for i in range(nv)])
    return r


def semer_assets(b, h, pente, biome, graine=0, bib=None, densite=1., dedans=True, marge=1, lieux=()):
    """Sème les assets du biome, des plus grands aux plus petits : les couronnes des géants ne se mêlent pas, les petits poussent dessous."""
    rng = np.random.default_rng(graine + 77)
    bib = bib or _bibliotheque(biome, graine)
    nx, nz = h.shape
    couronne, tronc = np.zeros((nx, nz), bool), np.zeros((nx, nz), bool)
    ii, kk = np.ogrid[:nx, :nz]
    poses, hors = [], b.hors
    for a, x, _, z, _, r in lieux:                                   # rien ne pousse au milieu d'une ruine
        d2 = (ii - x + int(b.o[0])) ** 2 + (kk - z + int(b.o[2])) ** 2
        tronc |= d2 <= (r * .92) ** 2
        couronne |= d2 <= (r + 7) ** 2
    ordre = sorted(range(len(bib)), key=lambda i: -biome.assets[i][1][1])
    plat = nd.uniform_filter(pente, 5)
    for i in ordre:
        e, hm = biome.assets[i], biome.assets[i][1][1]
        voulu = e[3] * nx * nz / 1e4 * densite
        voulu = int(voulu) + (rng.random() < voulu % 1)
        essais, fait = voulu * 25, 0
        while fait < voulu and essais > 0:
            essais -= 1
            a = bib[i][int(rng.integers(len(bib[i])))]
            tour, mir = int(rng.integers(4)), (None, "x", "z")[int(rng.integers(3))]
            H = a.dim[1]
            ex = int(max(-a.o[0], a.o[0] + a.dim[0] - 1, -a.o[2], a.o[2] + a.dim[2] - 1)) + marge
            m = ex if dedans else 2
            if 2 * m >= min(nx, nz) - 2:
                continue
            x, z = int(rng.integers(m, nx - m)), int(rng.integers(m, nz - m))
            if plat[x, z] > e[4] or (couronne if hm >= 20 else tronc)[x, z]:
                continue
            if hm < 20 and fbm(x, 0, z, 17, 2, graine + 31 * i) < -.18:       # les petits vont par plaques
                continue
            if hm >= 13 and fbm(x, 40, z, 52, 2, graine + 7) < -.14 + .10 * (hm >= 45):   # clairières : le relief reste lisible
                continue
            if biome.eau is not None and h[x, z] < biome.eau:
                continue
            rp = 1 + int(H * .045)
            y = int(np.percentile(h[max(0, x - rp):x + rp + 1, max(0, z - rp):z + rp + 1], 25)) + 1
            if y + a.o[1] + H >= b.o[1] + b.dim[1]:
                continue
            b.coller(a, x + int(b.o[0]), y, z + int(b.o[2]), tour, mir, mode="vide")
            d2 = (ii - x) ** 2 + (kk - z) ** 2
            tronc |= d2 <= (H * .07 + 1.5) ** 2
            if hm >= 20:
                couronne |= d2 <= (ex * .95 + 2) ** 2
            poses.append((e[0], x + int(b.o[0]), y, z + int(b.o[2]), H))
            fait += 1
    if not dedans:
        b.hors = hors                                                # une couronne coupée au bord est alors voulue
    return poses


def _semis(b, h, biome, graine):
    ok = h - b.o[1] + 1 < b.dim[1]
    x, z = np.nonzero(ok)
    y = h[x, z] - b.o[1]
    if biome.eau is not None:
        g = h[x, z] >= biome.eau
        x, y, z = x[g], y[g], z[g]
    from .finition import est_plein
    noms = np.array(b.noms())
    pleins = np.array([est_plein(n) for n in noms])
    libre = (b.a[x, y + 1, z] == 0) & pleins[b.a[x, y, z]]
    from .controle import sols
    for n, (bloc, part, sur) in enumerate(biome.semis):
        nom = bloc.split("[")[0]
        tient = sols(nom)                                              # une plante ne va que là où elle tient en jeu
        sur = tient if sur is None else [q for q in sur if tient is None or q in tient]
        p = blanc(x, n, z, graine + 400) < part * np.clip(1 + 2.2 * fbm(x, 0, z, 9, 2, graine + 420 + n), 0, 3)
        m = libre & p
        if sur is not None:
            m &= np.isin(noms, list(sur))[b.a[x, y, z]]
        if nom == "large_fern":
            m &= (y + 2 < b.dim[1])
            m[m] = b.a[x[m], y[m] + 2, z[m]] == 0
            b.a[x[m], y[m] + 1, z[m]] = b.id("large_fern[half=lower]")
            b.a[x[m], y[m] + 2, z[m]] = b.id("large_fern[half=upper]")
        else:
            b.a[x[m], y[m] + 1, z[m]] = b.id(bloc)
        libre &= ~m


def _habiller(b, h, pente, B, graine, bib, densite, dedans, lieux=()):
    from .finition import finir
    _poser_batis(b, lieux)
    poses = semer_assets(b, h, pente, B, graine, bib, densite, dedans, lieux=lieux)
    _semis(b, h, B, graine)
    if B.lianes:
        n, l, blocs, bout = B.lianes
        fils(b, int(n * h.size / 1e4), l, blocs, bout, np.random.default_rng(graine), y_min=float(h.min()) + 4, serre=.6)
    finir(b, miettes=2)
    b.poses = poses + [(a.nom.rsplit("_", 1)[0], x, y, z, a.dim[1]) for a, x, y, z, _, _ in lieux]
    return b


def _biome(x):
    return choisir(BIOMES, x, "Biome") if isinstance(x, str) else x


def prefab(biome, relief="colline", taille=96, graine=0, fond=None, ciel=None, densite=1., bib=None, raccord=20, version_mc=None, batis=0):
    """Tuile carrée. relief : nom dans RELIEFS ou fonction (u, v, x, z, graine, amplitude) -> hauteur, u et v allant de -1 à 1.
    batis : nombre de lieux du biome (ruines, statues) à y poser."""
    B, nom = _biome(biome), biome if isinstance(biome, str) else "biome"
    f = choisir(RELIEFS, relief, "Relief") if isinstance(relief, str) else relief
    if relief == "lac" and B.eau is None:
        B = replace(B, eau=-4.)
    demi = (taille - 1) / 2
    x = np.arange(taille) - taille // 2
    X, Z = np.meshgrid(x, x, indexing="ij")
    c = x - x[0] - demi
    U, V = np.meshgrid(c, c, indexing="ij")
    w = _lisse((demi - np.maximum(np.abs(U), np.abs(V))) / raccord)
    e = _profil(U, demi) + _profil(V, demi) - _profil(demi, demi)
    h = e + w * f(U / demi, V / demi, X.astype(float), Z.astype(float), graine * 101 + 7, B.amplitude)
    h1, lieux = amenager(h, B, graine, (int(x[0]), int(x[0])), raccord // 2, batis)
    h = h + (h1 - h) * _lisse((demi - np.maximum(np.abs(U), np.abs(V))) / (raccord // 2))       # le terrassement s'éteint avant le bord
    grand = max([a[1][1] for a in B.assets] + [p[0].dim[1] for p in lieux] + [0]) * 1.2 + 6
    fond = int(np.floor(h.min())) - 6 if fond is None else fond
    ciel = int(np.ceil(h.max() + grand)) if ciel is None else ciel
    b = Build(f"{nom}_{relief if isinstance(relief, str) else 'libre'}_{graine}", (int(x[0]), int(x[-1])), (min(fond, -12), ciel), (int(x[0]), int(x[-1])), version_mc, graine=graine)
    # coordonnées symétriques du bord : identiques des deux côtés d'une jonction, quel que soit le sens
    a, bb = np.maximum(np.abs(U), np.abs(V)), np.minimum(np.abs(U), np.abs(V))
    h, p = poser_terrain(b, h, B, graine, (w, bb, (demi - a) * .5))
    _habiller(b, h, p, B, graine, bib, densite, True, lieux)
    return b


def carte(biome, largeur=224, profondeur=224, graine=0, relief=None, densite=1., bib=None, fond=8, version_mc=None, batis=None, coupe=False):
    """Carte d'un seul tenant. relief : fonction (x, z) -> hauteurs ; sinon crêtes, vallées et plateaux du biome.

    coupe=True : les grands arbres vont jusqu'au bord et y sont tranchés, comme dans un morceau découpé d'un monde plus grand."""
    B, nom = _biome(biome), biome if isinstance(biome, str) else "biome"
    x, z = np.arange(largeur) - largeur // 2, np.arange(profondeur) - profondeur // 2
    X, Z = np.meshgrid(x.astype(float), z.astype(float), indexing="ij")
    if relief is None:
        m = _massif(X, Z, graine * 31 + 3, 95, .55)
        val = np.abs(fbm(X + 30 * fbm(X, 0, Z, 60, 2, graine), 0, Z, 130, 3, graine + 50))      # vallée sinueuse
        h = B.amplitude * (2.1 * (m - .30)) * _lisse(val * 7 + .12) + 5 * fbm(X, 0, Z, 24, 3, graine + 4)
    else:
        h = np.broadcast_to(relief(X, Z), X.shape).astype(float)
    h, lieux = amenager(h, B, graine, (int(x[0]), int(z[0])), 6, batis)
    grand = max([a[1][1] for a in B.assets] + [p[0].dim[1] for p in lieux] + [0]) * 1.2 + 6
    b = Build(f"{nom}_carte", (int(x[0]), int(x[-1])), (int(np.floor(h.min())) - fond, int(np.ceil(h.max() + grand))), (int(z[0]), int(z[-1])), version_mc, graine=graine)
    h, p = poser_terrain(b, h, B, graine)
    return _habiller(b, h, p, B, graine, bib, densite, not coupe, lieux)


def mosaique(tuiles, colonnes=None, nom="mosaique", tours=None):
    """Assemble des tuiles de même taille, bord à bord. tours : quarts de tour par tuile."""
    t = tuiles[0].dim[0]
    n = colonnes or int(np.ceil(np.sqrt(len(tuiles))))
    r = (len(tuiles) + n - 1) // n
    bas, haut = min(int(q.o[1]) for q in tuiles), max(int(q.o[1]) + q.dim[1] - 1 for q in tuiles)
    x0, z0 = -(n * t) // 2, -(r * t) // 2
    b = Build(nom, (x0, x0 + n * t - 1), (bas, haut), (z0, z0 + r * t - 1))
    for i, q in enumerate(tuiles):
        k = (tours[i] if tours else 0) % 4
        # origine du coin après rotation : (x, z) -> (-z, x), donc décalage d'une case quand la taille est paire
        cx, cz = x0 + (i % n) * t, z0 + (i // n) * t
        ox, oz = int(q.o[0]), int(q.o[2])
        for _ in range(k):
            ox, oz = -(oz + t - 1), ox
        b.coller(q, cx - ox, 0, cz - oz, k)
    # une tuile moins profonde que les autres est prolongée vers le bas
    bas_col = np.argmax(b.a != 0, 1)
    x, z = np.nonzero(bas_col > 0)
    for y in range(int(bas_col.max())):
        m = bas_col[x, z] > y
        b.a[x[m], y, z[m]] = b.a[x[m], bas_col[x[m], z[m]], z[m]]
    return b


def belvedere(b, n=160, graine=0, hauteur=(4, 22), portee=110):
    """Cherche un point de vue à hauteur de promeneur, dégagé et bien entouré. Renvoie (oeil, cible) pour Scene.vue, en cellules."""
    rng, plein = np.random.default_rng(graine), b.a != 0
    nx, ny, nz = b.dim
    sol = ny - 1 - np.argmax(plein[:, ::-1], 1)
    r = np.arange(1, portee)
    meilleur = (-1, None, None)
    for _ in range(n):
        x, z = int(rng.uniform(.06, .94) * nx), int(rng.uniform(.06, .94) * nz)
        y = min(int(sol[x, z] + rng.uniform(*hauteur)), ny - 2)
        for cap in rng.uniform(0, 2 * np.pi, 3):
            a = cap + np.linspace(-.42, .42, 9)[:, None, None]
            e = np.linspace(-.22, .26, 7)[None, :, None]
            q = [np.round(o + r * d).astype(int) for o, d in ((x, np.cos(a) * np.cos(e)), (y, np.sin(e)), (z, np.sin(a) * np.cos(e)))]
            dans = (q[0] >= 0) & (q[0] < nx) & (q[1] >= 0) & (q[1] < ny) & (q[2] >= 0) & (q[2] < nz)
            t = plein[tuple(np.clip(v, 0, m - 1) for v, m in zip(q, b.dim))] & dans
            d = np.where(t.any(-1), t.argmax(-1), 999)
            s = np.mean((d > 18) & (d < portee)) + .25 * np.std(np.minimum(d, portee)) / portee - 2 * np.mean(d < 9) - .5 * np.mean(d == 999)
            if s > meilleur[0]:
                meilleur = (s, (x + .5, y + .5, z + .5), (x + 40 * np.cos(cap), y + .5, z + 40 * np.sin(cap)))
    return meilleur[1], meilleur[2]
