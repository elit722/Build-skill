"""Passes de fin : raccords des barrières et escaliers, adoucissement des contours, nettoyage."""
import re

import numpy as np

from .build import FACES, GAUCHE, OPPOSE
from .couleurs import table as couleurs
from .versions import ecrire_etat, forme, lire_etat

LIAISON = {"fence", "wall", "glass_pane", "stained_glass_pane", "bars"}
_SANS_FACE = ("leaves", "slab", "stairs", "wall", "fence", "fence_gate", "trapdoor", "door", "button", "pressure_plate", "carpet", "glass_pane",
              "stained_glass_pane", "sapling", "torch", "hanging_sign", "wall_sign", "sign", "bed", "wall_banner", "banner", "candle", "bars", "chain", "lantern", "chest",
              "lightning_rod", "skull", "head", "coral", "coral_fan", "golem_statue", "shelf")
_FIN = ("ladder", "vine", "rail", "flower", "grass", "fern", "bush", "water", "lava", "snow", "carpet", "rod", "bell", "campfire", "pot", "potted",
        "cake", "cactus", "bamboo", "scaffolding", "dripstone", "cluster", "bud", "petals", "litter", "roots", "sprouts", "lichen", "cobweb",
        "tulip", "orchid", "allium", "bluet", "daisy", "poppy", "dandelion", "lily", "peony", "rose", "lilac", "sunflower", "azalea", "sugar_cane",
        "kelp", "seagrass", "pickle", "egg", "wire", "lever", "tripwire", "repeater", "comparator", "hopper", "anvil", "brewing", "cauldron",
        "grindstone", "lectern", "stonecutter", "enchanting", "mushroom", "fungus", "light", "structure_void", "barrier", "air", "crystal",
        "air", "conduit", "dirt_path", "farmland", "vines", "vines_plant", "heavy_core", "spawner", "portal", "fire", "wart", "wheat", "carrots",
        "potatoes", "beetroots", "stem", "cocoa", "torchflower", "pitcher", "dragon_egg", "eyeblossom", "chorus")

# cubes complets dont le nom contient un mot de _FIN
_PLEINS = {"crimson_stem", "warped_stem", "stripped_crimson_stem", "stripped_warped_stem", "nether_wart_block", "warped_wart_block", "dripstone_block",
           "dried_kelp_block", "fire_coral_block", "dead_fire_coral_block", "beacon"}
_CHAMPIGNONS = ("mushroom_stem", "brown_mushroom_block", "red_mushroom_block")


def est_plein(nom):
    """Cube complet et opaque (approximation d'après le nom)."""
    if nom in ("grass_block", "snow_block", "brown_mushroom_block", "red_mushroom_block", "mushroom_stem", "glowstone", "bamboo_block",
               "stripped_bamboo_block", "bamboo_planks", "bamboo_mosaic", "sea_lantern", "rooted_dirt", "redstone_lamp", "flowering_azalea_leaves",
               "crying_obsidian", "chiseled_bookshelf", "waxed_lightning_rod", "muddy_mangrove_roots"):
        return nom not in ("waxed_lightning_rod", "flowering_azalea_leaves")
    if forme(nom) in _SANS_FACE or nom == "daylight_detector":
        return False
    if nom in _PLEINS:
        return True
    mots = set(re.sub("^light_(?=blue|gray)", "", nom.split(":")[-1]).split("_"))
    return not (mots & set(_FIN)) and couleurs().get(nom, [0, 0, 0, 1.])[3] >= .95 or forme(nom) in ("glass", "stained_glass", "grate")


def _lire_tout(b):
    noms, props = zip(*(lire_etat(e) for e in b.etats))
    return noms, props


def raccorder(b):
    """Calcule les coins d'escaliers et les liaisons (barrières, murets, vitres, barreaux), comme le ferait le jeu."""
    _coins(b)
    noms, props = _lire_tout(b)
    formes = [forme(n) if n != "iron_bars" else "bars" for n in noms]
    pleins = [est_plein(n) or (f == "slab" and p.get("type") == "double") for n, f, p in zip(noms, formes, props)]
    # ce qui couvre tout le haut du bloc du dessous
    couvre = [bool(q or f == "leaves" or n in ("dirt_path", "farmland", "mud", "soul_sand") or (f == "slab" and p.get("type") == "bottom") or (f == "stairs" and p.get("half") == "bottom"))
              for n, q, f, p in zip(noms, pleins, formes, props)]
    a, d = b.a, b.dim

    def voisin(i, j, k):
        return int(a[i, j, k]) if 0 <= i < d[0] and 0 <= j < d[1] and 0 <= k < d[2] else 0

    def etat(v):
        if v >= len(noms_):                          # état créé pendant cette passe
            for e in b.etats[len(noms_):]:
                n, p = lire_etat(e)
                noms_.append(n)
                props_.append(p)
        return noms_[v], props_[v]
    noms_, props_ = list(noms), list(props)

    def accroche(f, nom, v, face):
        n, p = etat(v)
        g = "bars" if n == "iron_bars" else forme(n)
        if est_plein(n) or (g == "slab" and p.get("type") == "double"):
            return not n.endswith(("shulker_box", "pumpkin", "melon", "jack_o_lantern"))
        if g == "stairs":
            dos = p["facing"]                        # le dos est plein, et un second côté dans un angle rentrant
            cote = {"inner_left": GAUCHE[dos], "inner_right": OPPOSE[GAUCHE[dos]]}.get(p["shape"])
            return OPPOSE[face] in (dos, cote) and not p["shape"].startswith("outer")
        if g == "trapdoor" and p["open"] == "true" and p["facing"] == face:         # trappe ouverte, dos plein contre nous
            return True
        if g == "fence_gate":
            return f in ("fence", "wall") and face not in (p["facing"], OPPOSE[p["facing"]])
        if f == "fence":
            return g == "fence" and (nom == "nether_brick_fence") == (n == "nether_brick_fence")
        return g in ("glass_pane", "stained_glass_pane", "bars", "wall")

    lie = np.array([f in LIAISON for f in formes])
    cases = np.argwhere(lie[a])
    # un bloc de champignon perd sa peau contre un bloc de la même sorte
    for i, j, k in np.argwhere(np.isin(noms, _CHAMPIGNONS)[a]):
        nom, p = etat(voisin(i, j, k))
        colle = {f: "false" for f, (dx, dy, dz) in {**{f: (x, 0, z) for f, (x, z) in FACES.items()}, "up": (0, 1, 0), "down": (0, -1, 0)}.items()
                 if etat(voisin(i + dx, j + dy, k + dz))[0] == nom}
        if colle:
            a[i, j, k] = b.id(ecrire_etat(nom, {**p, **colle}))

    for i, j, k in cases[np.argsort(-cases[:, 1], kind="stable")]:       # du haut vers le bas : un muret dépend de celui du dessus
        c = voisin(i, j, k)
        nom, p = etat(c)
        p, f0 = dict(p), "bars" if nom == "iron_bars" else forme(nom)
        bras = {f: accroche(f0, nom, voisin(i + dx, j, k + dz), f) for f, (dx, dz) in FACES.items()}
        if f0 == "wall":
            v = voisin(i, j + 1, k)
            nd, pd = etat(v)
            fd = forme(nd)
            plein_d = couvre[v] if v < len(couvre) else False
            for f in FACES:
                haut = plein_d or (fd == "wall" and pd.get(f, "none") not in ("none", "false"))
                p[f] = "none" if not bras[f] else "tall" if haut else "low"
            n, s, e, w = (p[f] for f in ("north", "south", "east", "west"))
            r = [x != "none" for x in (n, s, e, w)]
            if fd == "wall" and pd.get("up") == "true":
                up = True
            elif not any(r) or r[0] != r[1] or r[2] != r[3]:
                up = True
            elif n == s == "tall" or e == w == "tall":
                up = False
            else:
                up = plein_d or fd in ("fence", "torch", "wall_sign", "sign", "wall_banner", "banner", "pressure_plate", "lantern", "chain", "skull", "head")
            p["up"] = "true" if up else "false"
        else:
            p.update({f: "true" if v else "false" for f, v in bras.items()})
        a[i, j, k] = b.id(ecrire_etat(nom, p))


def _coins(b):
    noms, props = _lire_tout(b)
    esc = np.array([forme(n) == "stairs" for n in noms])
    a, d = b.a.copy(), b.dim
    vertical = ("north", "south")

    def esc_en(i, j, k, moitie):
        if not (0 <= i < d[0] and 0 <= k < d[2]):
            return None
        v = a[i, j, k]
        return props[v] if esc[v] and props[v]["half"] == moitie else None

    for i, j, k in np.argwhere(esc[a]):
        c = a[i, j, k]
        p = dict(props[c])
        f, h, s = p["facing"], p["half"], "straight"
        dx, dz = FACES[f]

        def libre(face):
            q = esc_en(i + FACES[face][0], j, k + FACES[face][1], h)
            return q is None or q["facing"] != f
        q = esc_en(i + dx, j, k + dz, h)
        if q and (q["facing"] in vertical) != (f in vertical) and libre(OPPOSE[q["facing"]]):
            s = "outer_left" if q["facing"] == GAUCHE[f] else "outer_right"
        else:
            q = esc_en(i - dx, j, k - dz, h)
            if q and (q["facing"] in vertical) != (f in vertical) and libre(q["facing"]):
                s = "inner_left" if q["facing"] == GAUCHE[f] else "inner_right"
        if s != p["shape"]:
            p["shape"] = s
            b.a[i, j, k] = b.id(ecrire_etat(noms[c], p))


def variante(nom, quoi, blocs):
    """Dalle ou escalier assorti à un cube : stone_bricks -> stone_brick_stairs. None s'il n'existe pas."""
    base = nom.removesuffix("_block").removesuffix("_planks")
    for n in (nom, base, base.removesuffix("s"), {"quartz_pillar": "quartz", "quartz_bricks": "quartz", "grass_block": "", "dirt": "",
              "smooth_quartz": "smooth_quartz"}.get(nom, "?")):
        if n and f"{n}_{quoi}" in blocs:
            return f"{n}_{quoi}"
    return None


def adoucir(b, noms=None, escaliers=True, dalles=True):
    """Casse les marches d'une forme organique : ajoute dalles et escaliers assortis dans les creux du contour.
    Utile de près, sur des blocs qui ont ces variantes (pierre, bois, cuivre taillé, quartz...)."""
    a = b.a
    nn, _ = _lire_tout(b)
    plein = np.array([est_plein(n) for n in nn])
    choisi = np.array([noms is None or n in noms for n in nn]) & plein
    P = np.pad(plein[a], 1)
    vide = a == 0
    V = {f: P[1 + dx:P.shape[0] - 1 + dx, 1:-1, 1 + dz:P.shape[2] - 1 + dz] for f, (dx, dz) in FACES.items()}
    sous, sur = P[1:-1, :-2, 1:-1], P[1:-1, 2:, 1:-1]
    blocs, n = b.v.blocs, 0
    ajout = {}
    nb = sum(v.astype(np.int8) for v in V.values())
    for moitie, appui, contre in (("bottom", sous, sur), ("top", sur, sous)):
        cand = vide & appui & ~contre & (nb >= 1) & (nb <= 2)
        for i, j, k in np.argwhere(cand):
            if (i, j, k) in ajout:
                continue
            f = [f for f in FACES if V[f][i, j, k]]
            if len(f) == 2 and f[0] == OPPOSE[f[1]]:
                continue
            dx, dz = FACES[f[0]]
            src = a[i + dx, j, k + dz]
            if not choisi[src]:
                continue
            # le voisin de côté a-t-il de l'air au-dessus ? sinon c'est un mur, pas une marche
            jj = j + (1 if moitie == "bottom" else -1)
            mur = 0 <= jj < a.shape[1] and plein[a[i + dx, jj, k + dz]]
            quoi = "stairs" if mur and escaliers else "slab" if dalles and not mur else None
            if not quoi:
                continue
            nom = variante(nn[src], quoi, blocs)
            if nom:
                ajout[i, j, k] = f"{nom}[facing={f[0]},half={moitie}]" if quoi == "stairs" else f"{nom}[type={moitie}]"
    for p, e in ajout.items():
        a[p] = b.id(e)
        n += 1
    return n


def composantes(b):
    """Étiquette des morceaux reliés par une face, une arête ou un coin."""
    from scipy.ndimage import label
    l, n = label(b.a != 0, np.ones((3, 3, 3)))
    return l, np.bincount(l.ravel())[1:] if n else np.zeros(0, int)


def nettoyer(b, taille_min=12):
    """Retire les miettes flottantes de moins de taille_min blocs (ce qui touche le sol, y <= 0, reste)."""
    l, t = composantes(b)
    pose = np.unique(l[:, :max(0, 1 - int(b.o[1]))])
    m = np.isin(l, np.setdiff1d(1 + np.flatnonzero(t < taille_min), pose))
    b.a[m] = 0
    return int(m.sum())


def purger(b, tours=6):
    """Retire ce que le jeu ferait tomber : plantes, lanternes, échelles, bannières, lits ou sable sans appui. À passer après une ruine."""
    from .controle import ECRASABLES, GRAVITE, sans_support
    noms, n = _lire_tout(b)[0], 0
    lourd, mou = np.array([bool(GRAVITE.search(q)) for q in noms]), np.array([q in ECRASABLES and q not in ("air", "water", "lava") for q in noms])
    if lourd.any() and mou.any():                          # le sable posé sur une liane l'écrase, au lieu de disparaître avec elle
        for y in range(b.dim[1] - 2, -1, -1):
            m = lourd[b.a[:, y + 1]] & mou[b.a[:, y]]
            b.a[:, y][m] = b.a[:, y + 1][m]
    for _ in range(tours):
        r = sans_support(b)
        if not r:
            break
        for _, m in r:
            n += int(m.sum())
            b.a[m] = 0
    return n


def sol_couvert(b):
    """L'herbe sous un bloc opaque devient de la terre, un chemin aussi dès qu'on pose dessus autre chose qu'un petit objet, comme en jeu."""
    noms, props = _lire_tout(b)
    ferme = np.array([est_plein(n) or forme(n) == "slab" and p.get("type") != "top" or forme(n) == "stairs" and p.get("half") == "bottom" for n, p in zip(noms, props)])
    pose = ferme | np.array([forme(n) in ("slab", "stairs", "wall", "fence", "trapdoor", "door", "chest") for n in noms])
    neuf = {"warped_nylium": "warped_wart_block", "crimson_nylium": "nether_wart_block", **dict.fromkeys(("grass_block", "podzol", "mycelium", "dirt_path", "farmland"), "dirt")}
    chemin = ("dirt_path", "farmland")
    sol, haut = b.a[:, :-1], b.a[:, 1:]
    m = np.isin(noms, [n for n in neuf if n not in chemin])[sol] & ferme[haut] | np.isin(noms, chemin)[sol] & pose[haut]
    if m.any():
        t = np.array([b.id(neuf.get(n, "air")) for n in noms])
        sol[m] = t[sol[m]]


def cirer(b):
    """Le cuivre verdit avec le temps : on pose sa version cirée, d'aspect identique."""
    t = np.arange(len(b.etats))
    for i, e in enumerate(list(b.etats)):
        n, p = lire_etat(e)
        if "copper" in n and not n.startswith(("waxed_", "oxidized_")) and f"waxed_{n}" in b.v.blocs:
            t[i] = b.id(ecrire_etat(f"waxed_{n}", p))
    if (t != np.arange(len(t))).any():
        b.a = t.astype(b.a.dtype)[b.a]


def affermir(b):
    """Tout en bas d'un terrain, le sable devient grès et le gravier pierre : collés au-dessus d'un creux du monde, ils tomberaient."""
    bas = b.a[:, int(b.a.any((0, 2)).argmax())]
    if np.count_nonzero(bas) > .9 * np.count_nonzero(b.a.any(1)):      # un asset posé sur un peu de sable garde son sable
        dur = {"sand": "sandstone", "red_sand": "red_sandstone", "gravel": "stone"}
        for i, n in enumerate(_lire_tout(b)[0]):
            n = dur.get(n.removeprefix("suspicious_"), n[:-7] if n.endswith("concrete_powder") else None)
            if n:
                bas[bas == i] = b.id(n)


def finir(b, miettes=12):
    """À appeler une fois, juste avant l'export."""
    if miettes:
        nettoyer(b, miettes)
    affermir(b)
    sol_couvert(b)
    cirer(b)
    raccorder(b)
    return b
