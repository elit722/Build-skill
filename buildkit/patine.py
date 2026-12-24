"""Texture de niveau pro : gammes de blocs du plus sombre au plus clair, placées selon le relief, la hauteur, l'usure et la pluie.

    nuancer(b, "stone_bricks", GAMMES["pierre"], hauteur=.5, relief=.9)

Un mur, ses dalles, escaliers et murets changent ensemble de teinte : la forme de chaque bloc est gardée."""
import numpy as np
from scipy.ndimage import uniform_filter

from .bruit import blanc, fbm
from .finition import variante
from .versions import ecrire_etat, forme, lire_etat

# du plus sombre au plus clair ; deux voisins d'une gamme doivent se confondre à trois mètres
GAMMES = {
    "pierre": ["deepslate_bricks", "tuff_bricks", "mossy_stone_bricks", "stone_bricks", "stone", "andesite", "polished_andesite"],
    "pierre_brute": ["cobbled_deepslate", "tuff", "mossy_cobblestone", "cobblestone", "stone", "andesite"],
    "ardoise": ["blackstone", "polished_blackstone_bricks", "deepslate_tiles", "deepslate_bricks", "polished_deepslate", "cobbled_deepslate", "tuff"],
    "claire": ["andesite", "polished_diorite", "diorite", "calcite", "smooth_quartz", "quartz_block"],
    "gres": ["packed_mud", "mud_bricks", "sandstone", "cut_sandstone", "smooth_sandstone", "end_stone_bricks"],
    "enduit": ["white_terracotta", "mushroom_stem", "calcite", "bone_block", "smooth_quartz", "white_concrete"],
    "bois_sombre": ["dark_oak_planks", "stripped_dark_oak_wood", "brown_terracotta", "spruce_planks"],
    "bois_chaud": ["dark_oak_planks", "spruce_planks", "stripped_spruce_wood", "oak_planks", "stripped_oak_wood"],
    "laque": ["red_nether_bricks", "nether_wart_block", "mangrove_planks", "red_concrete", "red_terracotta"],
    "tuile": ["mangrove_planks", "red_terracotta", "bricks", "terracotta", "acacia_planks"],
    "jade": ["dark_prismarine", "warped_planks", "oxidized_cut_copper", "prismarine", "prismarine_bricks"],
    "cuivre": ["brown_terracotta", "exposed_cut_copper", "cut_copper", "weathered_cut_copper", "oxidized_cut_copper"],
    "or": ["yellow_terracotta", "honeycomb_block", "raw_gold_block", "yellow_concrete", "gold_block"],
    "mousse": ["green_terracotta", "green_wool", "moss_block", "lime_terracotta"],
}


def champ_relief(b, rayon=2):
    """-1 au creux d'un angle rentrant, 0 sur un mur plat, +1 sur une arête ou une pointe."""
    p = np.pad((b.a != 0).astype(np.float32), rayon, mode="constant")
    n = 2 * rayon + 1
    libre = 1 - uniform_filter(p, n)[(slice(rayon, -rayon),) * 3]
    plat = rayon / n                                             # part d'air devant un mur plat
    return np.clip(np.where(libre < plat, (libre - plat) / plat, (libre - plat) / (1 - plat) * 2), -1, 1)


def nuancer(b, sources, gamme, hauteur=0., relief=.6, dessus=.25, bruit=.45, grain=.35, echelle=9., coulures=0., biais=0., zone=None, bornes=None,
            graine=0):
    """Remplace les blocs `sources` (nom ou liste, avec leurs dalles, escaliers et murets) par ceux de la gamme.

    Chaque réglage pousse vers le clair (positif) : hauteur (le haut), relief (les arêtes, creux sombres), dessus (faces vues du ciel),
    bruit (grandes taches), grain (hasard fin), coulures (traînées de pluie sombres). biais décale tout. bornes : (y0, y1) du dégradé.
    zone : masque de cellules, ou fonction (x, y, z) -> booléens."""
    sources = [sources] if isinstance(sources, str) else list(sources)
    gamme = GAMMES[gamme] if isinstance(gamme, str) else list(gamme)
    blocs = b.v.blocs
    famille = {}
    for s in sources:
        famille[s] = ("", s)
        for q in ("stairs", "slab", "wall"):
            v = variante(s, q, blocs)
            if v:
                famille[v] = (q, s)
    noms = b.noms()
    m = np.isin(noms, list(famille))[b.a]
    if zone is not None and not callable(zone):
        m = m & zone
    if not m.any():
        return 0
    r = champ_relief(b)[m]
    libre = np.ones(b.a.shape, bool)
    libre[:, :-1] = b.a[:, 1:] == 0
    i = np.argwhere(m)
    x, y, z = (i + b.o).T
    if callable(zone):
        k = zone(x, y, z)
        i, r, x, y, z = i[k], r[k], x[k], y[k], z[k]
        if not len(i):
            return 0
    y0, y1 = bornes or (y.min(), max(y.max(), y.min() + 1))
    t = .5 + biais + hauteur * (np.clip((y - y0) / (y1 - y0), 0, 1) - .5) + relief * .5 * r + dessus * .5 * libre[tuple(i.T)]
    t = t + bruit * fbm(x, y, z, echelle, 3, graine) + grain * .5 * (blanc(x, y, z, graine + 5) - .5)
    if coulures:
        t = t - coulures * np.clip(fbm(x * 2.2, y * .13, z * 2.2, 5, 2, graine + 9) * 2, 0, 1)
    n = len(gamme)
    q = np.clip((t * n).astype(int), 0, n - 1)
    ids = b.a[tuple(i.T)]
    # une forme absente d'un bloc de la gamme prend le voisin le plus proche qui l'a
    neuf = np.array(ids)
    for c in np.unique(ids):
        nom, p = lire_etat(b.etats[c])
        quoi = famille[nom][0]
        sel = ids == c
        choix = [g if not quoi else variante(g, quoi, blocs) for g in gamme]
        dispo = [k for k, g in enumerate(choix) if g]
        if not dispo:
            continue
        for k in np.unique(q[sel]):
            g = choix[min(dispo, key=lambda d: abs(d - k))]
            neuf[sel & (q == k)] = b.id(ecrire_etat(g, p if quoi else {}))
    b.a[tuple(i.T)] = neuf
    return len(i)


def matiere(gamme, champ, flou=.5, graine=0):
    """Matière à gamme pour sculpter() : champ(ctx) donne 0 (sombre) à 1 (clair)."""
    gamme = GAMMES[gamme] if isinstance(gamme, str) else list(gamme)

    def f(c):
        t = champ(c) * len(gamme) + flou * (blanc(c.x, c.y, c.z, graine) - .5) * 2
        q = np.clip(np.floor(t).astype(int), 0, len(gamme) - 1)
        return np.array(gamme, object)[q]
    return f


def lierre(b, taux=.2, longueur=7, zone=None, graine=0, bloc="vine", support=("bricks", "stone", "cobblestone", "andesite", "tuff", "deepslate")):
    """Lianes qui pendent des murs de pierre, plus denses par taches."""
    from .build import FACES
    from .finition import est_plein
    noms = b.noms()
    pierre = np.array([est_plein(n) and any(s in n for s in support) for n in noms])[b.a]
    rng, n = np.random.default_rng(graine), 0
    for f, (dx, dz) in FACES.items():
        v = np.zeros(b.a.shape, bool)
        s = [slice(None)] * 3
        t = [slice(None)] * 3
        for k, d in ((0, dx), (2, dz)):
            if d:
                s[k], t[k] = (slice(None, -1), slice(1, None)) if d > 0 else (slice(1, None), slice(None, -1))
        v[tuple(s)] = pierre[tuple(t)]                           # cellule dont le voisin côté f est un mur
        i = np.argwhere(v & (b.a == 0))
        if not len(i):
            continue
        x, y, z = (i + b.o).T
        k = fbm(x, y * .5, z, 8, 2, graine) + .5 * blanc(x, y, z, graine) > .95 - taux * 1.6
        if zone:
            k &= zone(x, y, z)
        for c in i[k]:
            for q in range(int(rng.integers(1, longueur + 1))):
                p = (c[0], c[1] - q, c[2])
                if p[1] < 0 or b.a[p] or not v[p]:
                    break
                b.a[p] = b.id(f"vine[{f}=true]") if bloc == "vine" else b.id(bloc)
                n += 1
    return n


__all__ = ["GAMMES", "champ_relief", "nuancer", "matiere", "lierre", "forme"]
