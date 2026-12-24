"""Contrôle d'un build avant livraison : fichier relu, blocs valides, supports, eau, qualité visuelle mesurable.

Niveaux : ERREUR (à corriger), ALERTE (à regarder : peut être voulu), INFO."""
import gzip
import hashlib
import re

import numpy as np

from .export import lire, data_palette
from .finition import composantes, est_plein
from .versions import BlocInconnu, forme, lire_etat

GRAVITE = re.compile(r"(^|_)(sand|gravel|anvil|dragon_egg)$|concrete_powder$")
_SOL = {"grass_block", "dirt", "coarse_dirt", "podzol", "rooted_dirt", "moss_block", "pale_moss_block", "mud", "muddy_mangrove_roots", "farmland",
        "mycelium", "clay"}
_PLANTES = re.compile(r"^(?!potted_)(short_grass|grass|tall_grass|fern|large_fern|dandelion|poppy|blue_orchid|allium|azure_bluet|oxeye_daisy|cornflower"
                      r"|lily_of_the_valley|sunflower|lilac|rose_bush|peony|sweet_berry_bush|bush|firefly_bush|torchflower|pink_petals|wildflowers"
                      r"|azalea|flowering_azalea|.*_tulip|.*_sapling|.*eyeblossom)$")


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


def controler_build(b, flottant=False, mur_max=12, rapport=None):
    """flottant : True si le build est censé contenir des parties en l'air (îles, vaisseaux)."""
    r = Rapport() if rapport is None else rapport
    noms, props = zip(*(lire_etat(e) for e in b.etats))
    a = b.a
    lo, hi = b.limites()
    bas = lo[1] + b.o[1]
    au_sol = np.zeros(a.shape, bool)                      # cellules posées sur le terrain du monde
    au_sol[:, :max(1, lo[1] + 1)] = True
    if b.o[1] < 0 <= b.o[1] + b.dim[1] - 1:
        z = int(-b.o[1])                                  # au niveau zéro, là où le build n'a pas de fondation
        au_sol[:, z] |= a[:, z - 1] == 0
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

    # supports
    appui = sel(lambda n, p: est_plein(n) or (forme(n) == "slab" and p["type"] != "bottom") or (forme(n) == "stairs" and p["half"] == "top"))
    quelque = sel(lambda n, p: n not in ("air", "water", "lava") and not _PLANTES.match(n) and forme(n) not in ("torch", "carpet"))
    porte_fin = appui | sel(lambda n, p: forme(n) in ("fence", "wall", "chain") or n in ("iron_bars", "hopper", "end_rod"))
    va, vq, vf = _voisins(appui), _voisins(quelque), _voisins(porte_fin)
    va["down"] = va["down"] | au_sol
    vq["down"] = vq["down"] | au_sol
    vf["down"] = vf["down"] | au_sol
    m = sel(lambda n, p: GRAVITE.search(n)) & ~vq["down"]
    if m.any():
        r.dire("ERREUR", f"blocs à gravité sans support, ils tomberaient : {ou(m)}")
    regles = [
        ("lanternes", lambda n, p: n.endswith("lantern") and "hanging" in p and p["hanging"] == "false", vf["down"]),
        ("lanternes suspendues", lambda n, p: p.get("hanging") == "true" and n.endswith("lantern"),
         vf["up"] | _voisins(sel(lambda n, p: forme(n) == "slab" or forme(n) == "stairs"))["up"]),
        ("torches", lambda n, p: forme(n) == "torch" and "wall" not in n, vf["down"]),
        ("tapis", lambda n, p: forme(n) == "carpet", vq["down"]),
        ("portes, bas", lambda n, p: forme(n) == "door" and p["half"] == "lower", va["down"]),
        ("portes, haut", lambda n, p: forme(n) == "door" and p["half"] == "upper", _voisins(sel(lambda n, p: forme(n) == "door" and p["half"] == "lower"))["down"]),
        ("plaques et rails", lambda n, p: forme(n) == "pressure_plate" or n.endswith("rail"), va["down"]),
        ("neige en couche", lambda n, p: n == "snow", va["down"] | _voisins(sel(lambda n, p: forme(n) == "leaves"))["down"]),
        ("plantes", lambda n, p: _PLANTES.match(n) and p.get("half") != "upper", _voisins(np.isin(noms, list(_SOL))[a])["down"] | au_sol),
        ("plantes doubles, haut", lambda n, p: _PLANTES.match(n) and p.get("half") == "upper",
         _voisins(sel(lambda n, p: _PLANTES.match(n) and p.get("half") == "lower"))["down"]),
    ]
    for nom, f, ok in regles:
        m = sel(f) & ~ok
        if m.any():
            r.dire("ERREUR", f"{nom} sans support : {ou(m)}")
    from .build import OPPOSE
    for face in ("north", "south", "east", "west"):
        m = sel(lambda n, p: (n == "ladder" or n.endswith("wall_torch") or forme(n) == "wall_sign") and p.get("facing") == face) & ~va[OPPOSE[face]]
        if m.any():
            r.dire("ERREUR", f"échelles, torches ou panneaux muraux sans mur derrière : {ou(m)}")
        m = sel(lambda n, p: (n == "lever" or n.endswith("_button")) and p.get("face") == "wall" and p.get("facing") == face) & ~va[OPPOSE[face]]
        if m.any():
            r.dire("ERREUR", f"leviers ou boutons sans mur derrière : {ou(m)}")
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
