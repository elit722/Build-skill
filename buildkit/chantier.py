"""Chantier : construire par formules (rayon, angle, distance) des pièces rondes, carrées ou polygonales, les vieillir, puis les habiller d'un style.

    c = Chantier(b)
    y = c.gradins(c.r, 20, 4)                     # emmarchement rond ; renvoie le niveau du sol
    c.poser((c.r <= 12) & (c.r > 10) & (c.y >= y) & (c.y < y + 9), MUR)
    ruiner(b, .5); habiller(b, STYLES["gres"])

On pose des blocs provisoires (MUR, TAILLE, TOIT, ACCENT, RUNE, LUEUR, VERRE, ENDUIT, bois de chêne, toile blanche ou rouge) ; habiller() met les gammes du style."""
from functools import lru_cache

import numpy as np

from .bruit import blanc, fbm
from .build import Build
from .finition import est_plein, variante
from .patine import lierre, nuancer
from .versions import lire_etat

TAU = 2 * np.pi
MUR, TAILLE, TOIT, ACCENT, RUNE, LUEUR, VERRE, ENDUIT = "stone_bricks", "andesite", "bricks", "gold_block", "sea_lantern", "glowstone", "white_stained_glass", "white_concrete"
_ESC = {MUR: "stone_brick", TAILLE: "andesite", TOIT: "brick", "oak_planks": "oak"}

# mur, taille (moulures), toit : du sombre au clair, avec des blocs qui ont escaliers, dalles et murets ; nature : thème des plantes
STYLES = {
    "mousse": dict(mur=["deepslate_bricks", "tuff_bricks", "mossy_cobblestone", "mossy_stone_bricks", "stone_bricks", "stone_bricks", "andesite"], taille=["stone_bricks", "andesite", "polished_andesite", "polished_diorite", "diorite"],
                   toit=["dark_prismarine", "warped_planks", "oxidized_cut_copper", "oxidized_cut_copper", "weathered_cut_copper"], accent=["oxidized_copper", "weathered_copper", "exposed_copper"], mousse_mur=["moss_block", "green_terracotta", "moss_block"], liane="vine",
                   phare="ochre_froglight", rune=["verdant_froglight", "emerald_block", "verdant_froglight"], vitre=["green", "lime", "yellow", "white"], essence="dark_oak", toile=["white", "green"], nature="foret"),
    "gres": dict(mur=["mud_bricks", "sandstone", "smooth_sandstone", "sandstone", "end_stone_bricks"], taille=["sandstone", "smooth_sandstone", "cut_sandstone", "birch_planks", "smooth_quartz"],
                 toit=["warped_planks", "oxidized_cut_copper", "prismarine_bricks"], accent=["lapis_block", "gold_block", "raw_gold_block"], mousse_mur=["smooth_sandstone", "end_stone"], liane=None,
                 phare="ochre_froglight", rune=["sea_lantern", "light_blue_concrete", "verdant_froglight"], vitre=["blue", "light_blue", "cyan", "white"], essence="acacia", toile=["white", "cyan"], nature="fauve"),
    "badlands": dict(mur=["mud_bricks", "bricks", "red_sandstone", "smooth_red_sandstone", "acacia_planks"], taille=["granite", "polished_granite", "smooth_sandstone", "sandstone", "end_stone_bricks"],
                     toit=["mangrove_planks", "red_nether_bricks", "bricks"], accent=["cyan_glazed_terracotta", "cyan_terracotta", "raw_copper_block"], mousse_mur=["smooth_red_sandstone", "orange_terracotta"], liane=None,
                     phare="shroomlight", rune=["shroomlight", "honeycomb_block", "ochre_froglight"], vitre=["red", "orange", "yellow"], essence="mangrove", toile=["red", "orange"], nature="savane"),
    "givre": dict(mur=["tuff_bricks", "stone_bricks", "andesite", "polished_andesite", "polished_diorite", "diorite"], taille=["polished_diorite", "diorite", "smooth_quartz", "quartz_bricks", "smooth_quartz"],
                  toit=["dark_prismarine", "prismarine_bricks", "prismarine_bricks"], accent=["blue_ice", "packed_ice", "light_blue_concrete"], mousse_mur=["snow_block", "snow_block", "packed_ice"], liane=None,
                  phare="sea_lantern", rune=["sea_lantern", "blue_ice", "sea_lantern"], vitre=["blue", "light_blue", "white"], essence="spruce", toile=["light_blue", "white"], nature="givre"),
    "sculk": dict(mur=["blackstone", "deepslate_tiles", "deepslate_bricks", "polished_deepslate", "cobbled_deepslate"], taille=["deepslate_bricks", "polished_deepslate", "tuff_bricks", "polished_tuff"],
                  toit=["deepslate_tiles", "dark_prismarine", "polished_blackstone"], accent=["waxed_oxidized_copper", "warped_planks", "waxed_oxidized_copper"], mousse_mur=["sculk", "sculk", "black_concrete"], liane=None,
                  phare="sea_lantern", rune=["sea_lantern", "cyan_concrete", "sea_lantern"], vitre=["black", "blue", "cyan", "light_blue"], essence="dark_oak", toile=["black", "cyan"], nature="abysse"),
    "pale": dict(mur=["stone_bricks", "polished_andesite", "polished_diorite", "diorite", "birch_planks", "smooth_quartz"], taille=["polished_diorite", "smooth_quartz", "quartz_bricks", "smooth_quartz"],
                 toit=["deepslate_tiles", "polished_deepslate", "stone_bricks"], accent=["orange_terracotta", "honeycomb_block", "orange_concrete"], mousse_mur=["light_gray_wool", "white_wool", "light_gray_terracotta"], liane=None,
                 phare="ochre_froglight", rune=["honeycomb_block", "ochre_froglight", "shroomlight"], vitre=["orange", "yellow", "white"], essence="birch", toile=["white", "light_gray"], nature="pale"),
    "cramoisi": dict(mur=["polished_blackstone_bricks", "nether_bricks", "nether_bricks", "red_nether_bricks", "red_nether_bricks", "mangrove_planks"], taille=["blackstone", "polished_blackstone_bricks", "polished_blackstone", "deepslate_bricks"],
                     toit=["nether_bricks", "crimson_planks", "red_nether_bricks"], accent=["gilded_blackstone", "gold_block", "raw_gold_block"], mousse_mur=["crimson_nylium", "nether_wart_block", "nether_wart_block"], liane=None,
                     phare="shroomlight", rune=["magma_block", "shroomlight", "shroomlight"], vitre=["black", "red", "orange", "yellow"], essence="crimson", toile=["red", "black"], nature="braise"),
    "difforme": dict(mur=["deepslate_tiles", "dark_prismarine", "dark_prismarine", "warped_planks", "oxidized_cut_copper", "prismarine_bricks"], taille=["deepslate_bricks", "polished_deepslate", "tuff_bricks", "polished_tuff"],
                     toit=["crimson_planks", "purpur_block", "purpur_block"], accent=["raw_gold_block", "gold_block", "honeycomb_block"], mousse_mur=["warped_wart_block", "warped_wart_block", "warped_nylium"], liane=None,
                     phare="shroomlight", rune=["shroomlight", "ochre_froglight", "honeycomb_block"], vitre=["purple", "magenta", "orange", "yellow"], essence="warped", toile=["white", "purple"], nature="feerie"),
    "marbre": dict(mur=["polished_andesite", "polished_diorite", "diorite", "smooth_quartz", "quartz_bricks", "smooth_quartz"], taille=["diorite", "smooth_quartz", "quartz_block", "smooth_quartz"],
                   toit=["warped_planks", "oxidized_cut_copper", "prismarine_bricks"], accent=["raw_gold_block", "gold_block", "gold_block"], mousse_mur=["moss_block", "lime_terracotta"], liane="vine",
                   phare="pearlescent_froglight", rune=["ochre_froglight", "gold_block", "ochre_froglight"], vitre=["pink", "yellow", "white"], essence="cherry", toile=["white", "yellow"], nature="cerisier"),
    "prismarine": dict(mur=["dark_prismarine", "dark_prismarine", "prismarine", "prismarine_bricks", "prismarine_bricks"], taille=["warped_planks", "oxidized_cut_copper", "prismarine_bricks", "smooth_quartz"],
                       toit=["polished_deepslate", "deepslate_tiles", "dark_prismarine"], accent=["raw_gold_block", "gold_block", "lapis_block"], mousse_mur=["warped_wart_block", "dried_kelp_block", "green_wool"], liane=None,
                       phare="sea_lantern", rune=["sea_lantern", "verdant_froglight", "sea_lantern"], vitre=["blue", "cyan", "light_blue", "white"], essence="warped", toile=["cyan", "light_blue"], nature="givre"),
    "end": dict(mur=["mud_bricks", "end_stone_bricks", "end_stone_bricks", "end_stone_bricks", "birch_planks"], taille=["crimson_planks", "purpur_block", "purpur_block", "cherry_planks"],
                toit=["blackstone", "purpur_block", "purpur_block"], accent=["obsidian", "crying_obsidian", "purple_concrete"], mousse_mur=["end_stone", "purple_concrete"], liane=None,
                phare="pearlescent_froglight", rune=["pearlescent_froglight", "magenta_concrete", "pearlescent_froglight"], vitre=["black", "purple", "magenta", "pink"], essence="crimson", toile=["purple", "magenta"], nature="crepuscule"),
    "basalte": dict(mur=["blackstone", "polished_blackstone_bricks", "deepslate_tiles", "polished_blackstone", "deepslate_bricks"], taille=["polished_blackstone", "deepslate_bricks", "polished_deepslate", "tuff_bricks"],
                    toit=["nether_bricks", "red_nether_bricks", "crimson_planks"], accent=["gilded_blackstone", "raw_gold_block", "gold_block"], mousse_mur=["magma_block", "black_concrete", "black_wool"], liane=None,
                    phare="shroomlight", rune=["magma_block", "shroomlight", "orange_concrete"], vitre=["black", "red", "orange"], essence="dark_oak", toile=["black", "red"], nature="braise"),
    "cuivre": dict(mur=["tuff", "tuff_bricks", "polished_tuff", "andesite", "polished_andesite"], taille=["exposed_cut_copper", "cut_copper", "waxed_cut_copper", "acacia_planks"],
                   toit=["oxidized_cut_copper", "weathered_cut_copper", "weathered_cut_copper", "exposed_cut_copper"], accent=["raw_copper_block", "copper_block", "honeycomb_block"], mousse_mur=["moss_block", "brown_terracotta"], liane="vine",
                   phare="ochre_froglight", rune=["ochre_froglight", "shroomlight", "honeycomb_block"], vitre=["brown", "orange", "yellow"], essence="spruce", toile=["white", "orange"], nature="automne"),
}

_ENDUITS = dict(mousse=["mushroom_stem", "white_terracotta", "calcite"], gres=["smooth_sandstone", "white_terracotta", "bone_block"], badlands=["orange_terracotta", "terracotta", "smooth_red_sandstone"], givre=["diorite", "calcite", "snow_block"],
                sculk=["light_gray_terracotta", "tuff", "light_gray_terracotta"], pale=["white_terracotta", "calcite", "bone_block"], cramoisi=["red_terracotta", "mangrove_planks", "red_terracotta"], difforme=["cyan_terracotta", "light_blue_terracotta", "cyan_terracotta"],
                marbre=["pink_terracotta", "white_terracotta", "calcite"], prismarine=["light_blue_terracotta", "prismarine_bricks", "light_blue_terracotta"], end=["end_stone", "end_stone_bricks", "bone_block"], basalte=["gray_terracotta", "tuff", "light_gray_terracotta"],
                cuivre=["yellow_terracotta", "white_terracotta", "bone_block"])
for _n, _e in _ENDUITS.items():
    STYLES[_n]["enduit"] = _e
# planches de chaque essence, du sombre au clair : une seule sorte de planche fait toujours plat
PLANCHES = dict(dark_oak=["dark_oak_planks", "dark_oak_planks", "stripped_dark_oak_wood", "spruce_planks"], spruce=["dark_oak_planks", "spruce_planks", "spruce_planks", "stripped_spruce_wood"], acacia=["mangrove_planks", "acacia_planks", "acacia_planks", "stripped_acacia_wood"],
                mangrove=["dark_oak_planks", "mangrove_planks", "mangrove_planks", "stripped_mangrove_wood"], birch=["oak_planks", "birch_planks", "stripped_birch_wood", "birch_planks"], crimson=["red_nether_bricks", "crimson_planks", "crimson_planks", "stripped_crimson_hyphae"],
                warped=["dark_prismarine", "warped_planks", "warped_planks", "stripped_warped_hyphae"], cherry=["pink_terracotta", "cherry_planks", "stripped_cherry_wood", "cherry_planks"])


class Chantier:
    """x, y, z, r (rayon), a (angle), c (distance carrée) et o8 (octogonale) de toutes les cellules, autour d'un axe vertical."""

    def __init__(self, b, cx=0., cz=0.):
        self.b = b
        self.x = (np.arange(b.dim[0], dtype=np.float32) + b.o[0] - cx)[:, None, None]
        self.y = (np.arange(b.dim[1], dtype=np.float32) + b.o[1])[None, :, None]
        self.z = (np.arange(b.dim[2], dtype=np.float32) + b.o[2] - cz)[None, None, :]
        self.r, self.a = np.hypot(self.x, self.z), np.arctan2(self.z, self.x)
        self.c = np.maximum(np.abs(self.x), np.abs(self.z))
        self.o8 = np.maximum(self.c, (np.abs(self.x) + np.abs(self.z)) * .7071)

    def poser(self, m, bloc, vide=False):
        m = np.broadcast_to(m, self.b.dim)
        self.b.a[m & (self.b.a == 0) if vide else m] = self.b.id(bloc)

    def hasard(self, m, blocs, graine=0, echelle=4., grain=.7, vide=False):
        """Mélange par taches : blocs du début à la fin de la liste."""
        m = np.broadcast_to(m, self.b.dim)
        i = np.nonzero(m & (self.b.a == 0) if vide else m)
        x, y, z = (k + o for k, o in zip(i, self.b.o))
        v = .5 + fbm(x, y, z, echelle, 2, graine) + grain * (blanc(x, y, z, graine) - .5)
        self.b.a[i] = np.array([self.b.id(q) for q in blocs], np.uint16)[np.clip((v * len(blocs)).astype(int), 0, len(blocs) - 1)]

    def biais(self, m, bloc=TAILLE, haut=False, dehors=False, vide=True):
        """Escaliers tournés vers l'axe (dehors : dos à l'axe). haut : retournés, pour un encorbellement."""
        m = np.broadcast_to(m, self.b.dim)
        i = np.nonzero(m & (self.b.a == 0) if vide else m)
        x, z = self.x[i[0], 0, 0], self.z[0, 0, i[2]]
        q = np.where(np.abs(x) >= np.abs(z), np.where(x > 0, 0, 1), np.where(z > 0, 2, 3))
        f = ("east", "west", "south", "north") if dehors else ("west", "east", "north", "south")
        self.b.a[i] = np.array([self.b.id(f"{_ESC[bloc]}_stairs[facing={k},half={'top' if haut else 'bottom'}]") for k in f], np.uint16)[q]

    def entre(self, y0, y1):
        return (self.y >= y0) & (self.y <= y1)

    def gradins(self, d, R, n, y0=0, bloc=TAILLE, coeur=MUR, pas=1.7):
        """n marches à nez d'escalier ; d : self.r, self.c ou self.o8. Renvoie le premier niveau d'air."""
        for i in range(n):
            q = R - i * pas
            self.poser((d <= q) & (self.y == y0 + i), coeur if i < n - 1 else bloc)
            self.biais((d > q) & (d <= q + 1) & (self.y == y0 + i), bloc)
        return y0 + n

    def corniche(self, d, R, y, bloc=TAILLE, denticules=True):
        """Moulure en encorbellement au rayon R : escaliers retournés, larmier, denticules."""
        if denticules:
            self.poser((d > R) & (d <= R + 1) & (self.y == y - 1) & ((self.x + self.z) % 2 == 0), {TAILLE: "andesite_wall", MUR: "stone_brick_wall", TOIT: "brick_wall"}[bloc], True)
        self.biais((d > R) & (d <= R + 1) & (self.y == y), bloc, haut=True)
        self.poser((d <= R + 1.8) & (d > R - 1) & (self.y == y + 1), {TAILLE: "andesite_slab", MUR: "stone_brick_slab", TOIT: "brick_slab"}[bloc] + "[type=bottom]", True)

    def arc(self, u, y0, demi, haut, pointe=True):
        """Distance signée à une baie : u = coordonnée le long du mur, demi-largeur, hauteur totale depuis y0."""
        u, k = np.abs(u), demi * (1.73 if pointe else 1.)
        ys = y0 + max(haut - k, 0)
        v = np.maximum(self.y - ys, 0)
        d = np.hypot(u + demi, v) - 2 * demi if pointe else np.hypot(u, v) - demi
        return np.maximum(np.where(self.y > ys, d, u - demi), y0 - self.y)

    def ecart(self, a0):
        """Écart d'angle signé à a0, entre -pi et pi."""
        return (self.a - a0 + np.pi) % TAU - np.pi

    def baie_ronde(self, a0, y0, demi, haut, r0, r1, vitre=None, cadre=TAILLE, pointe=True):
        """Baie percée dans un mur rond, à l'angle a0, avec son encadrement."""
        ec = self.ecart(a0)
        d = self.arc(ec * self.r, y0, demi, haut, pointe)
        p = np.abs(ec) < 1.4
        if cadre:
            self.poser(p & (d > 0) & (d <= 1.1) & (self.r > r1 - 1) & (self.r <= r1 + .7) & (self.y >= y0 - 1), cadre)
        self.poser(p & (d <= 0) & (self.r >= r0 - 1) & (self.r <= r1 + 1), "air")
        if vitre:
            self.poser(p & (d <= 0) & (np.abs(self.r - (r0 + r1) / 2) < .5), vitre)


@lru_cache(512)
def _colonne(h, r, bague):
    b = Build("colonne", (-r, r), (0, h - 1), (-r, r))
    c = Chantier(b)
    fut = c.r <= {1: .5, 2: 1.5, 3: 2.4}.get(r, r - .6)
    c.poser(fut, TAILLE)
    if r == 2:
        c.poser((np.abs(c.x) == 1) & (np.abs(c.z) == 1) & (c.y % bague != 0), "andesite_wall")
    elif r >= 3:
        c.poser(fut & (c.r > r - 1.4) & ((c.x + c.z) % 2 != 0) & (c.y % bague != 0), "andesite_wall")
    for y, e in ((0, 0), (h - 1, 0)):
        c.poser((c.c <= r) & (c.r <= r * 1.3) & (c.y == y), TAILLE)
    for y, haut in ((1, False), (h - 2, True)):
        c.biais((c.c <= r) & (c.r <= r * 1.3) & (c.y == y), haut=haut)
    return b


def colonne(b, x, y, z, h, r=2, casse=None, rng=None, bague=7, mode="remplacer"):
    """Colonne à base et chapiteau. r : demi-largeur de la base (fût de 1, 3 ou 5 blocs). casse : hauteur de la cassure."""
    m = _colonne(int(h), int(r), bague)
    if casse is not None:
        n, rng = m.calque(), rng or np.random.default_rng(0)
        n.etats, n._i, n.a = list(m.etats), dict(m._i), m.a.copy()
        for i in range(n.dim[0]):
            for k in range(n.dim[2]):
                n.a[i, max(0, int(casse + rng.integers(-1, 3) + (i - k) * .5)):, k] = 0
        m = n
    b.coller(m, round(x), int(y), round(z), mode=mode)


def fut_couche(b, x, y, z, long, r, axe="x", graine=0):
    """Tambours de colonne tombés en file, disjoints et à demi enfoncés."""
    c = Chantier(b, x, z)
    u, w = (c.x, c.z) if axe == "x" else (c.z, c.x)
    ray = {1: .6, 2: 1.5, 3: 2.4}.get(r, r - .6)
    k = np.floor((u + long / 2) / 4)
    dec = (blanc(k, 0, 0, graine) - .5) * 1.8
    m = (np.abs(u) <= long / 2) & (np.hypot(w - dec, c.y - y - ray * .55 + .4) <= ray) & ((u + long / 2) % 4 > .9)
    c.poser(m, TAILLE)


def ruiner(b, force=.5, graine=0, gravats=1., penche=None, sol=0, pas_moins=0.):
    """Vieillit un build : sommet arasé d'un côté, morsures, arêtes ébréchées, gravats au pied. Marche sur n'importe quel build.
    penche : angle du côté le plus abîmé. pas_moins : hauteur (en part du total) jamais rasée."""
    if force <= 0:
        return b
    rng = np.random.default_rng(graine * 31 + 7)
    lo, hi = b.limites()
    H, E = hi[1] + b.o[1] + 1 - sol, max(hi[0] - lo[0], hi[2] - lo[2]) / 2 + 1
    c = Chantier(b, (lo[0] + hi[0]) / 2 + b.o[0], (lo[2] + hi[2]) / 2 + b.o[2])
    a = rng.uniform(0, TAU) if penche is None else penche
    n = fbm(c.x + 500, 0, c.z, E * .7 + 3, 2, graine)
    q = np.clip(.12 + 1.5 * n + .55 * (np.cos(a) * c.x + np.sin(a) * c.z) / E, 0, 1)
    ligne = sol + H * np.maximum(1 - force * 1.15 * q, pas_moins) + 2.2 * fbm(c.x, 0, c.z, 4, 2, graine + 1) * (q > .02) + 4 * (q <= .02)
    m = c.y > ligne
    surf = np.argwhere((b.a != 0) & (c.y > sol + H * max(.18, pas_moins)))
    for i in rng.choice(len(surf), min(int(1 + 6 * force), len(surf)), replace=False) if len(surf) else ():
        p, R = surf[i] + b.o, H * rng.uniform(.05, .10 + .12 * force) + 1
        s = tuple(slice(max(0, int(v - o - R - 3)), max(0, int(v - o + R + 4))) for v, o in zip(p, b.o))
        x, y, z = np.meshgrid(*(np.arange(k.start, min(k.stop, d)) + o for k, d, o in zip(s, b.dim, b.o)), indexing="ij")
        d = np.sqrt((x - p[0]) ** 2 + ((y - p[1]) / 1.25) ** 2 + (z - p[2]) ** 2) + 2.6 * fbm(x, y, z, 5, 2, graine + 3)
        m = np.array(np.broadcast_to(m, b.dim)) if m.shape != b.dim or not m.flags.writeable else m
        m[s] |= (d < R) & (y > sol + H * pas_moins)
    m = np.broadcast_to(m, b.dim) & (b.a != 0)
    avant = b.a.copy()
    b.a[m] = 0
    tenir(b, sol)
    ote = (avant != 0) & (b.a == 0)
    _ebrecher(b, ote, rng)
    n = int(ote.sum() * .10 * gravats)
    if n and gravats:
        _gravats(b, avant, ote, min(n, int(E * E * 1.6) + 40), rng, sol, 2.5 + E * .10)
    return b


def tenir(b, sol=0):
    """Ne garde que ce qui est relié au sol (y <= sol)."""
    from .finition import composantes
    l, n = composantes(b)
    if len(n) > 1:
        k = np.unique(l[:, :max(1, int(sol - b.o[1]) + 1)])
        b.a[(l != 0) & ~np.isin(l, k)] = 0


def _ebrecher(b, ote, rng, part=.4):
    """Les blocs mis à nu par une cassure deviennent en partie dalles, escaliers ou murets."""
    v = np.zeros(ote.shape, bool)
    v[:, :-1] |= ote[:, 1:]
    for k in (0, 2):
        s, t = [slice(None)] * 3, [slice(None)] * 3
        s[k], t[k] = slice(None, -1), slice(1, None)
        v[tuple(s)] |= ote[tuple(t)]
        v[tuple(t)] |= ote[tuple(s)]
    libre = np.zeros(ote.shape, bool)
    libre[:, :-1] = b.a[:, 1:] == 0
    i = np.argwhere(v & libre & (b.a != 0))
    noms = b.noms()
    for p in i[rng.random(len(i)) < part]:
        n = noms[b.a[tuple(p)]] if b.a[tuple(p)] < len(noms) else None
        k = rng.random()
        q = n and est_plein(n) and variante(n, "stairs" if k < .5 else "slab" if k < .85 else "wall", b.v.blocs)
        if q:
            b.a[tuple(p)] = b.id(q + (f"[facing={('north', 'south', 'east', 'west')[int(rng.integers(4))]}]" if k < .5 else "[type=bottom]" if k < .85 else ""))


def _gravats(b, avant, ote, n, rng, sol, dispersion):
    """Une partie de ce qui est tombé s'entasse au pied, en blocs, dalles et escaliers."""
    src = np.argwhere(ote)
    noms, h0 = b.noms(), int(sol - b.o[1])
    for p in src[rng.integers(0, len(src), n)]:
        x, z = np.round(p[[0, 2]] + rng.normal(0, dispersion, 2)).astype(int)
        if not (1 <= x < b.dim[0] - 1 and 1 <= z < b.dim[2] - 1):
            continue
        y = h0
        while y < h0 + 7 and b.a[x, y, z]:
            y += 1
        if y >= h0 + 7 or (y > h0 and not est_plein(lire_etat(b.etats[b.a[x, y - 1, z]])[0])):
            continue
        nom = noms[avant[tuple(p)]] if avant[tuple(p)] < len(noms) else "air"
        nom = nom if est_plein(nom) and nom not in (RUNE, LUEUR, "air") else MUR
        k = rng.random()
        q = variante(nom, "stairs" if k < .22 else "slab", b.v.blocs) if k < .5 else None
        b.a[x, y, z] = b.id(nom if not q else f"{q}[facing={('north', 'south', 'east', 'west')[int(rng.integers(4))]}]" if k < .22 else f"{q}[type=bottom]")


def eboulis(b, x, z, r, h, blocs=(MUR, TAILLE), graine=0, y0=0):
    """Tas de pierres conique, irrégulier."""
    c = Chantier(b, x, z)
    m = c.y <= y0 + h * (1 - c.r / r) + 1.3 * fbm(c.x + 99, 0, c.z, 2.5, 2, graine) - .4
    c.hasard(m & (c.r < r) & (c.y >= y0), list(blocs), graine, 2.5, 1., vide=True)


def _remplacer_noms(b, f):
    """Applique f(état) -> état à toute la palette."""
    t = np.array([b.id(f(e)) if i else 0 for i, e in enumerate(list(b.etats))], np.uint16)
    b.a = t[b.a]


def habiller(b, s, graine=0, mousse=.35, lianes=.12, coulures=.3, bornes=None):
    """Remplace les blocs provisoires par les gammes du style, puis ajoute mousse et lianes."""
    noms, v = b.noms(), b.v.blocs
    gam = {MUR: s["mur"], TAILLE: s["taille"], TOIT: s["toit"], ACCENT: s["accent"], RUNE: s["rune"], VERRE: [f"{c}_stained_glass" for c in s["vitre"]], ENDUIT: s["enduit"], "oak_planks": PLANCHES[s["essence"]]}
    zones = {}
    for r in gam:
        zones[r] = np.isin(noms, [r] + [q for q in (variante(r, k, v) for k in ("stairs", "slab", "wall")) if q])[b.a]
    lueur = np.isin(noms, [LUEUR])[b.a]
    for n, (r, gamme) in enumerate(gam.items()):
        fort = r in (MUR, TAILLE, TOIT, "oak_planks")
        nuancer(b, r, gamme, hauteur=.22 if fort else 0, relief=.75 if fort else .2, dessus=.15 if fort else 0, bruit=.65, grain=.4, echelle=9 if fort else 5, coulures=coulures if r == MUR else 0, biais=.04, zone=zones[r], bornes=bornes, graine=graine + n)
    b.a[lueur] = b.id(s["phare"])
    e, t = s["essence"], s["toile"]
    nether = e in ("crimson", "warped")

    def f(q):
        n, p = q.partition("[")[::2]
        if n.startswith(("oak_", "stripped_oak_")):
            n = n.replace("oak", e)
            n = n.replace("_log", "_stem").replace("_wood", "_hyphae") if nether else n
        elif n.startswith("white_") and n.endswith(("_wool", "_carpet", "_banner")):
            n = n.replace("white", t[0])
        elif n.startswith("red_") and n.endswith(("_wool", "_carpet", "_banner")):
            n = n.replace("red", t[1])
        return n + ("[" + p if p else "")
    _remplacer_noms(b, f)
    if mousse:
        _mousse(b, zones[MUR] | zones[TAILLE] | zones[TOIT], s["mousse_mur"], mousse, graine)
    if lianes and s["liane"]:
        lierre(b, lianes, 9, graine=graine, support=("brick", "stone", "andesite", "tuff", "deepslate", "diorite", "quartz", "copper", "moss", "cobblestone"))
    return b


def _mousse(b, zone, blocs, part, graine):
    """Mousse, neige ou sable sur les dessus, par taches, avec quelques coulures sur les côtés."""
    plein = np.array([est_plein(n) for n in b.noms()])[b.a]
    dessus = plein & zone
    dessus[:, :-1] &= b.a[:, 1:] == 0
    cote = plein & zone
    cote[:, :-1] &= np.roll(dessus, -1, 1)[:, :-1]
    for m, k in ((dessus, part), (cote, part * .45)):
        i = np.argwhere(m)
        if len(i):
            x, y, z = (i + b.o).T
            t = fbm(x, y * .6, z, 6, 3, graine + 40) + .30 * (blanc(x, y, z, graine + 41) - .5) > .42 - part
            t &= blanc(x, y, z, graine + 42) < k * 1.5 + .2
            q = np.array([b.id(n) for n in blocs], np.uint16)[(blanc(x, y, z, graine + 43) * len(blocs)).astype(int)]
            b.a[tuple(i[t].T)] = q[t]
