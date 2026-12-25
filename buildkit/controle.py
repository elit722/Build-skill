"""Contrôle d'un build avant livraison : fichier relu, blocs valides, supports, eau, qualité visuelle mesurable.

Niveaux : ERREUR (à corriger), ALERTE (à regarder : peut être voulu), INFO."""
import gzip
import hashlib
import re

import numpy as np

from .build import DROITE, FACES, GAUCHE, OPPOSE
from .export import lire, data_palette
from .finition import composantes, est_plein
from .versions import BlocInconnu, forme, lire_etat

GRAVITE = re.compile(r"(^|_)(sand|gravel|anvil|dragon_egg)$|concrete_powder$")
_SOL_ANCIEN = {"grass_block", "dirt", "coarse_dirt", "podzol", "farmland"}                  # avant la 1.17
_SOL = _SOL_ANCIEN | {"rooted_dirt", "moss_block", "pale_moss_block", "mud", "muddy_mangrove_roots", "mycelium"}
_PLANTES = re.compile(r"^(?!potted_)(short_grass|grass|tall_grass|fern|large_fern|dandelion|poppy|blue_orchid|allium|azure_bluet|oxeye_daisy|cornflower"
                      r"|lily_of_the_valley|sunflower|lilac|rose_bush|peony|sweet_berry_bush|bush|firefly_bush|torchflower|pink_petals|wildflowers"
                      r"|azalea|flowering_azalea|.*_tulip|.*_sapling|.*eyeblossom)$")
_SEC = {"sand", "red_sand", "terracotta"} | {f"{c}_terracotta" for c in ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan",
                                                                       "purple", "blue", "brown", "green", "red", "black")}
_NYLIUM = {"crimson_nylium", "warped_nylium"}
# ce qu'un bloc à gravité écrase en tombant : ne le porte pas
ECRASABLES = {"air", "water", "lava", "vine", "glow_lichen", "snow", "short_grass", "grass", "tall_grass", "fern", "large_fern", "dead_bush", "bush", "seagrass", "tall_seagrass",
              "warped_roots", "crimson_roots", "nether_sprouts", "hanging_roots", "short_dry_grass", "tall_dry_grass", "leaf_litter", "fire", "soul_fire", "light", "structure_void"}


def sols(nom, v=None):
    """Blocs sur lesquels la plante `nom` tient en jeu, dans la version `v` ; None si elle n'a pas de règle connue."""
    ancien = v is not None and v.cle < (1, 17)
    sol = _SOL_ANCIEN if ancien else _SOL
    if nom == "dead_bush":
        return _SEC | (sol - {"grass_block", "farmland"} if ancien else sol)
    if nom in ("red_mushroom", "brown_mushroom"):                # ailleurs, la lumière du jour les fait tomber
        return _NYLIUM | {"podzol", "mycelium"}
    if nom in ("warped_roots", "crimson_roots", "nether_sprouts", "warped_fungus", "crimson_fungus"):
        return sol | _NYLIUM | {"soul_soil"}
    return sol if _PLANTES.match(nom) else None


class Rapport(list):
    def dire(self, niveau, texte):
        self.append((niveau, texte))

    @property
    def erreurs(self):
        return [t for n, t in self if n == "ERREUR"]

    def __str__(self):
        return "\n".join(f"{n:7}{t}" for n, t in self)


def controler_fichiers(sorties, rapport=None):
    """Relit chaque fichier et le compare au volume d'origine, bloc par bloc."""
    r, vus = Rapport() if rapport is None else rapport, set()
    for s in sorties:
        vol, v = s["volume"], s["volume"].v
        for e in vol.etats:
            try:
                v.verifier(e)
            except BlocInconnu as x:
                r.dire("ERREUR", f"{s['version']} : {x}")
        chemins = s["chemin"] if isinstance(s["chemin"], list) else [(s["chemin"], (0, 0, 0))]
        ok, octets, empreinte = True, 0, hashlib.sha256()
        for c, (x, y, z) in chemins:
            octets += c.stat().st_size
            empreinte.update(gzip.decompress(c.read_bytes()))
            q = lire(c)
            X, Y, Z = q.taille
            att = vol.a[x:x + X, y:y + Y, z:z + Z]
            if s["format"] == "schematic":
                noms = [f"#{i}:{d}" for i, d in (v.id_numerique(e) for e in vol.etats)]
            else:
                noms = vol.etats
            table = {n: i for i, n in enumerate(dict.fromkeys([*noms, *q.etats]))}
            ok &= att.shape == q.a.shape and np.array_equal(np.array([table[n] for n in noms])[att], np.array([table[n] for n in q.etats])[q.a])
            ok &= q.v is v or (s["format"] in ("litematic", "nbt") and q.v.data == data_palette(v))
        r.dire("INFO" if ok else "ERREUR",
               f"{s['version']} {s['format']} : {'relu à l’identique' if ok else 'la relecture diffère du build'}, "
               f"{len(chemins)} fichier(s), {octets / 1024:.0f} Ko, {' × '.join(map(str, vol.taille))}, {len(vol.etats) - 1} états, empreinte {empreinte.hexdigest()[:12]}")
        h = v.y_max - v.y_min + 1
        if vol.taille[1] > h:
            r.dire("ERREUR", f"{s['version']} : {vol.taille[1]} blocs de haut, le monde n'en fait que {h}")
        if vol.remplaces and s["version"] not in vus:
            vus.add(s["version"])
            tri = sorted(vol.remplaces.items(), key=lambda t: -t[1])
            r.dire("ALERTE", f"{s['version']} : blocs remplacés car absents : " + ", ".join(f"{a} → {b} ({n})" for (a, b), n in tri[:12])
                   + (f" et {len(tri) - 12} autres" if len(tri) > 12 else ""))
    return r


def _voisins(m):
    p = np.pad(m, 1)
    return {"up": p[1:-1, 2:, 1:-1], "down": p[1:-1, :-2, 1:-1], "east": p[2:, 1:-1, 1:-1], "west": p[:-2, 1:-1, 1:-1],
            "south": p[1:-1, 1:-1, 2:], "north": p[1:-1, 1:-1, :-2]}


def _au_sol(b):
    """Cellules posées sur le terrain du monde."""
    s, lo = np.zeros(b.a.shape, bool), b.limites()[0]
    s[:, :max(1, lo[1] + 1)] = True
    if b.o[1] < 0 <= b.o[1] + b.dim[1] - 1:
        z = int(-b.o[1])                                  # au niveau zéro, là où le build n'a pas de fondation
        s[:, z] |= b.a[:, z - 1] == 0
    return s


_VERS = {"up": (0, 1, 0), "down": (0, -1, 0), **{f: (x, 0, z) for f, (x, z) in FACES.items()}}
_INVERSE = {"up": "down", "down": "up", **OPPOSE}
_FRAGILES = re.compile("lantern$|torch$|candle$|carpet$|door$|pressure_plate$|rail$|^lever$|_button$|^snow$|_coral(_wall)?(_fan)?$|^sea_pickle$|^cactus$|^sugar_cane$"
                       "|^(cave|weeping)_vines|^hanging_roots$|^spore_blossom$|^pale_hanging_moss$|^pointed_dripstone$|^dead_bush$|^(red|brown)_mushroom$|_roots$|_sprouts$"
                       "|_fungus$|^vine$|^glow_lichen$|^sculk_vein$|amethyst_(cluster|bud)$|^ladder$|wall_banner$|wall_sign$|_bed$")
_CREUX = {"composter", "honey_block", "structure_void", "dirt_path", "grass_path", "farmland"}


def faces(nom, p):
    """Ce qu'un bloc offre à ses voisins, comme le jeu en juge : (faces pleines, faces dont le centre porte une lanterne ou une torche)."""
    f, six = forme(nom), set(_VERS)
    pleines = set()
    if f == "slab":
        pleines = {"double": six, "top": {"up"}, "bottom": {"down"}}[p["type"]]
    elif f == "stairs":
        c, s = p["facing"], p.get("shape", "straight")
        pleines = {"up" if p["half"] == "top" else "down", *({c} if not s.startswith("outer") else ()),
                   *({GAUCHE[c]} if s == "inner_left" else {DROITE[c]} if s == "inner_right" else ())}
    elif f == "trapdoor":
        pleines = {OPPOSE[p["facing"]]} if p["open"] == "true" else {"up" if p["half"] == "top" else "down"}
    elif nom in _CREUX:
        pleines = {"down"} if nom not in ("honey_block", "structure_void") else set()
    elif est_plein(nom) or nom in ("mangrove_roots", "spawner", "trial_spawner", "vault"):
        pleines = six
    centre = pleines & {"up", "down"}
    if (f in ("fence", "wall", "glass_pane", "stained_glass_pane", "bars") or f == "chain" and p.get("axis", "y") == "y" or nom == "decorated_pot"
            or (f == "lightning_rod" or nom == "end_rod") and p.get("facing") in ("up", "down")):
        centre = {"up", "down"}
    elif f == "fence_gate" and p.get("open") == "false":
        centre = {"up"}                                   # rien ne pend sous un portillon
    return pleines, centre


def sans_support(b, au_sol=None):
    """[(nom, masque)] des blocs que le jeu ferait tomber ou disparaître faute d'appui. Voir finition.purger pour les ôter.

    Le jeu ne le vérifie qu'au prochain changement voisin : un bloc mal accroché tient avec /setblock et tombe quand WorldEdit le colle."""
    etats, a = [lire_etat(e) for e in b.etats], b.a
    offre = [faces(n, p) for n, p in etats]
    table = lambda f: np.array([bool(f(n, p)) for n, p in etats])
    nomme = lambda motif: table(lambda n, p: re.search(motif, n))
    X, Y, Z = np.nonzero(table(lambda n, p: _FRAGILES.search(n) or _PLANTES.match(n) or GRAVITE.search(n))[a])      # on ne regarde que ces blocs et leurs voisins
    if not len(X):
        return []
    ici, P = a[X, Y, Z], np.pad(a, 1)
    a_cote = {f: P[X + 1 + dx, Y + 1 + dy, Z + 1 + dz] for f, (dx, dy, dz) in _VERS.items()}
    au_sol = (_au_sol(b) if au_sol is None else au_sol)[X, Y, Z]
    feuille = table(lambda n, p: forme(n) == "leaves")
    r = []

    def contre(vers, quoi=0, feuilles=False):
        """Le voisin du côté `vers` offre-t-il la face qui nous touche ?"""
        return (np.array([_INVERSE[vers] in o[quoi] for o in offre]) | feuille & feuilles)[a_cote[vers]]

    def regle(nom, f, ok):
        """f(nom, propriétés) choisit les blocs, ok() dit lesquels tiennent."""
        t = table(f)
        if t.any() and (m := t[ici] & ~ok()).any():
            q = np.zeros(a.shape, bool)
            q[X[m], Y[m], Z[m]] = True
            r.append((nom, q))
    sol, centre = lambda: contre("down") | au_sol, lambda: contre("down", 1) | au_sol
    plafond, crochet = lambda: contre("up"), lambda: contre("up", 1)
    sur = lambda motif: nomme(motif)[a_cote["down"]]
    sous = lambda motif: nomme(motif)[a_cote["up"]]
    occupe = table(lambda n, p: n not in ("air", "water", "lava") and not _PLANTES.match(n) and forme(n) not in ("torch", "carpet"))
    terre = lambda nom: np.isin([n for n, _ in etats], list(sols(nom, b.v)))[a_cote["down"]] | au_sol
    commande = lambda n: n == "lever" or n.endswith("_button")

    regle("blocs à gravité sans support, ils tomberaient", lambda n, p: GRAVITE.search(n),
          lambda: (occupe & ~table(lambda n, p: n in ECRASABLES))[a_cote["down"]] | au_sol)
    regle("lanternes sans support", lambda n, p: n.endswith("lantern") and p.get("hanging") == "false", centre)
    regle("lanternes suspendues sans support", lambda n, p: n.endswith("lantern") and p.get("hanging") == "true", crochet)
    regle("torches sans support", lambda n, p: forme(n) == "torch" and "wall" not in n, centre)
    regle("bougies sans support", lambda n, p: n.endswith("candle"), centre)
    regle("tapis sans support", lambda n, p: forme(n) == "carpet", lambda: occupe[a_cote["down"]] | au_sol)
    regle("portes sans support", lambda n, p: forme(n) == "door" and p["half"] == "lower", sol)
    regle("portes sans leur bas", lambda n, p: forme(n) == "door" and p["half"] == "upper", lambda: table(lambda n, p: forme(n) == "door" and p["half"] == "lower")[a_cote["down"]])
    regle("plaques et rails sans support", lambda n, p: forme(n) == "pressure_plate" or n.endswith("rail"), sol)
    regle("leviers ou boutons sans support", lambda n, p: commande(n) and p.get("face") == "floor", sol)
    regle("leviers ou boutons sans plafond", lambda n, p: commande(n) and p.get("face") == "ceiling", plafond)
    regle("neige en couche sans support", lambda n, p: n == "snow", lambda: (contre("down", feuilles=True) | au_sol) & ~sur("^(packed_|frosted_)?ice$"))
    regle("coraux sans support", lambda n, p: re.search("_coral(_fan)?$", n), sol)
    regle("concombres de mer sans support", lambda n, p: n == "sea_pickle", lambda: centre() | sur("(stairs|leaves)$"))
    regle("cactus sans sable dessous", lambda n, p: n == "cactus", lambda: sur("^(cactus|(suspicious_|red_)?sand)$") | au_sol)
    regle("cannes à sucre sans support", lambda n, p: n == "sugar_cane", lambda: sur(r"^(sugar_cane|(red_)?sand|grass_block|(coarse_|rooted_)?dirt|podzol|mud|moss_block)$") | au_sol)
    regle("racines ou lianes de grotte sans plafond", lambda n, p: re.search("^(cave|weeping)_vines|^hanging_roots$", n), lambda: plafond() | sous("^(cave|weeping)_vines_plant$"))
    regle("fleurs de spores sans plafond", lambda n, p: n == "spore_blossom", crochet)
    regle("mousses pendantes sans plafond", lambda n, p: n == "pale_hanging_moss", lambda: contre("up", feuilles=True) | sous("^pale_hanging_moss$"))
    regle("stalactites sans plafond", lambda n, p: n == "pointed_dripstone" and p["vertical_direction"] == "down", lambda: plafond() | sous("^pointed_dripstone$"))
    regle("stalagmites sans support", lambda n, p: n == "pointed_dripstone" and p["vertical_direction"] == "up", lambda: sol() | sur("^pointed_dripstone$"))
    regle("plantes sans support", lambda n, p: _PLANTES.match(n) and p.get("half") != "upper", lambda: terre("poppy"))
    regle("plantes doubles sans leur bas", lambda n, p: _PLANTES.match(n) and p.get("half") == "upper",
          lambda: table(lambda n, p: _PLANTES.match(n) and p.get("half") == "lower")[a_cote["down"]])
    for plante in ("dead_bush", "red_mushroom", "brown_mushroom", "warped_roots", "crimson_roots", "nether_sprouts", "warped_fungus", "crimson_fungus"):
        regle(f"{plante} sans support", lambda n, p: n == plante, lambda: terre(plante))
    for face in _VERS:                                    # une face de liane ou de lichen sans rien de plein derrière disparaît ; une liane tient aussi à celle du dessus
        regle("lianes sans rien de plein derrière", lambda n, p: n == "vine" and p.get(face) == "true",
              lambda: contre(face, feuilles=True) | (face != "up") & table(lambda n, p: n == "vine" and p.get(face) == "true")[a_cote["up"]])
        regle("lichens sans rien de plein derrière", lambda n, p: n in ("glow_lichen", "sculk_vein") and p.get(face) == "true", lambda: contre(face, feuilles=True))
        regle("cristaux sans support", lambda n, p: re.search("amethyst_(cluster|bud)$", n) and p.get("facing") == _INVERSE[face], lambda: contre(face))
    for face in FACES:
        dos, ainsi = _INVERSE[face], lambda f: lambda n, p: p.get("facing") == face and f(n, p)
        regle("échelles ou torches murales sans mur derrière", ainsi(lambda n, p: n == "ladder" or n.endswith("wall_torch")), lambda: contre(dos))
        regle("bannières ou panneaux muraux sans mur derrière", ainsi(lambda n, p: n.endswith("wall_banner") or forme(n) == "wall_sign"), lambda: occupe[a_cote[dos]])
        regle("leviers ou boutons sans mur derrière", ainsi(lambda n, p: commande(n) and p.get("face") == "wall"), lambda: contre(dos))
        regle("coraux muraux sans mur derrière", ainsi(lambda n, p: n.endswith("coral_wall_fan")), lambda: contre(dos))
        for part, vers in (("head", dos), ("foot", face)):
            regle("lits coupés en deux", ainsi(lambda n, p: n.endswith("_bed") and p.get("part") == part),
                  lambda: table(lambda n, p: n.endswith("_bed") and p.get("part") != part and p.get("facing") == face)[a_cote[vers]])
    return r


def controler_build(b, flottant=False, mur_max=12, rapport=None):
    """flottant : True si le build est censé contenir des parties en l'air (îles, vaisseaux)."""
    r = Rapport() if rapport is None else rapport
    noms, props = zip(*(lire_etat(e) for e in b.etats))
    a = b.a
    lo, hi = b.limites()
    bas, au_sol = lo[1] + b.o[1], _au_sol(b)
    if b.hors:
        r.dire("ERREUR", f"{b.hors} bloc(s) demandés hors du volume : agrandir les bornes")

    def ou(m):
        i = np.argwhere(m)
        return f"{len(i)} (ex. {', '.join(str(tuple(int(q) for q in p + b.o)) for p in i[:3])})"

    def sel(f):
        return np.array([bool(f(n, p)) for n, p in zip(noms, props)])[a]

    # morceaux en l'air
    lab, t = composantes(b)
    if len(t) > 1:
        poses = np.unique(lab[:, :lo[1] + 1 + max(0, -int(bas))])
        vol = [i + 1 for i in range(len(t)) if i + 1 not in poses]
        gros = max(range(len(t)), key=lambda i: t[i]) + 1
        vol = [i for i in vol if i != gros]
        if vol:
            r.dire("INFO" if flottant else "ALERTE", f"{len(vol)} morceau(x) détaché(s) en l'air, tailles {sorted((int(t[i - 1]) for i in vol), reverse=True)[:6]} : "
                   + ou(np.isin(lab, vol)))

    for nom, m in sans_support(b, au_sol):
        r.dire("ERREUR", f"{nom} : {ou(m)}")
    m = sel(lambda n, p: n == "lily_pad") & ~_voisins(sel(lambda n, p: n in ("water", "ice", "frosted_ice")))["down"]
    if m.any():
        r.dire("ERREUR", f"nénuphars hors de l'eau : {ou(m)}")
    m = sel(lambda n, p: n.endswith("leaves") and p.get("persistent") == "false")
    if m.any():
        r.dire("ERREUR", f"feuilles non persistantes, elles disparaîtraient : {ou(m)}")

    # eau et lave qui couleraient
    m = sel(lambda n, p: n in ("water", "lava"))
    if m.any():
        etanche = _voisins(~sel(lambda n, p: n == "air" or _PLANTES.match(n)))
        bord = _voisins(np.ones(a.shape, bool))
        tombe = sel(lambda n, p: n in ("water", "lava") and int(p.get("level", 0)) > 0)      # nappe déjà en chute : seul le bas compte
        fuite = m & ~(tombe & (etanche["down"] | au_sol)) & ~((etanche["down"] | au_sol) & np.logical_and.reduce([etanche[f] | ~bord[f] for f in ("north", "south", "east", "west")]))
        if fuite.any():
            r.dire("ALERTE", f"liquide à côté d'un vide, il coulera : {ou(fuite)}")

    # qualité : murs nus, palette
    plein = np.array([est_plein(n) for n in noms])[a]
    pire = (0, None)
    for axe in (0, 2):
        for sens in (1, -1):
            v = np.zeros_like(plein)
            if axe == 0:
                (v[:-1] if sens > 0 else v[1:])[:] = a[1:] != 0 if sens > 0 else a[:-1] != 0
            else:
                (v[:, :, :-1] if sens > 0 else v[:, :, 1:])[:] = a[:, :, 1:] != 0 if sens > 0 else a[:, :, :-1] != 0
            nu = plein & ~v
            for i in range(a.shape[axe]):
                c = nu[i] if axe == 0 else nu[:, :, i]
                if c.sum() > pire[0] ** 2:
                    k = _carre(c)
                    if k > pire[0]:
                        pire = (k, f"{'x' if axe == 0 else 'z'} = {i + int(b.o[axe])}")
    if pire[0] > mur_max:
        r.dire("ALERTE", f"mur nu de {pire[0]} × {pire[0]} blocs en {pire[1]} : ajouter du relief, ou assumer (style moderne, brutaliste)")
    n = b.compter()
    tot = sum(n.values())
    r.dire("INFO", f"{tot} blocs, {len(n)} sortes ; principaux : " + ", ".join(f"{k} {100 * c / tot:.0f} %" for k, c in list(n.items())[:6]))
    x0, x1 = lo + b.o, hi + b.o
    r.dire("INFO", "étendue : " + ", ".join(f"{k} {int(p)} à {int(q)}" for k, p, q in zip("xyz", x0, x1)))
    return r


def _carre(m):
    """Côté du plus grand carré plein d'un masque."""
    t = np.zeros(m.shape[1] + 1, int)
    best = 0
    for ligne in m:
        n = np.zeros_like(t)
        for j in np.flatnonzero(ligne):
            n[j + 1] = 1 + min(t[j], t[j + 1], n[j])
        best = max(best, n.max())
        t = n
    return int(best)
