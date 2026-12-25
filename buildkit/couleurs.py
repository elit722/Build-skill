"""Couleur moyenne de chaque bloc (dessus, côté, dessous) : sert au rendu et aux remplacements entre versions."""
import gzip
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"

TEINTE_HERBE, TEINTE_FEUILLE = (145, 189, 89), (119, 171, 47)
TEINTES = {
    "spruce_leaves": (97, 153, 97), "birch_leaves": (128, 167, 85), "lily_pad": (32, 128, 48),
    "water": (63, 118, 228),
    **{n: TEINTE_FEUILLE for n in ("oak_leaves", "jungle_leaves", "acacia_leaves", "dark_oak_leaves", "mangrove_leaves", "vine")},
    **{n: TEINTE_HERBE for n in ("short_grass", "grass", "tall_grass", "fern", "large_fern", "potted_fern", "sugar_cane",
                                 "bush", "melon_stem", "pumpkin_stem", "attached_melon_stem", "attached_pumpkin_stem")},
}
ANCIENS_NOMS = {"short_grass": "grass", "dirt_path": "grass_path", "iron_chain": "chain"}


def couleurs_depuis_assets(dossier):
    """dossier : blocks/ (textures PNG), blocks_models.json, blocks_states.json."""
    import numpy as np
    from PIL import Image

    modeles = json.loads((dossier / "blocks_models.json").read_text())
    etats = json.loads((dossier / "blocks_states.json").read_text())
    court = lambda s: s.split(":")[-1].removeprefix("block/").removeprefix("blocks/")

    @lru_cache(None)
    def moyenne(tex):
        f = dossier / "blocks" / f"{tex}.png"
        if not f.exists():
            return None
        im = np.asarray(Image.open(f).convert("RGBA"), float)
        a = im[..., 3:] / 255
        if a.sum() < 1:
            return None
        return tuple((im[..., :3] * a).sum((0, 1)) / a.sum()), float((a > .1).mean())

    def textures(nom):
        t, vus = {}, 0
        while nom and vus < 12:
            m = modeles.get(court(nom), {})
            for k, v in m.get("textures", {}).items():
                t.setdefault(k, v["sprite"] if isinstance(v, dict) else v)
            nom, vus = m.get("parent"), vus + 1

        def suivre(v):
            for _ in range(8):
                if not v.startswith("#"):
                    return court(v)
                v = t.get(v[1:], "")
            return ""
        return {k: suivre(v) for k, v in t.items()}

    def premier_modele(e):
        if "variants" in e:
            v = next(iter(e["variants"].values()))
        else:
            v = e["multipart"][0]["apply"]
        return (v[0] if isinstance(v, list) else v)["model"]

    sortie = {}
    for bloc, e in etats.items():
        t = textures(premier_modele(e))
        if not t and f"{bloc}_side" in modeles:
            t = textures(f"{bloc}_side")
        repli = [v for k, v in t.items() if k != "particle"] + [t.get("particle", "")]

        def choisir(*cles):
            for c in [t.get(k) for k in cles] + repli:
                m = c and moyenne(c)
                if m:
                    return m
            return None
        faces = [choisir("up", "top", "end", "all"), choisir("side", "north", "front", "wall", "all"),
                 choisir("down", "bottom", "end", "all")]
        if not faces[0]:
            continue
        teinte = TEINTES.get(bloc)
        rvb = []
        for i, (c, _) in enumerate(faces):
            m = teinte or (TEINTE_HERBE if bloc == "grass_block" and i == 0 else None)
            rvb.append([round(x * m[j] / 255) if m else round(x) for j, x in enumerate(c)])
        sortie[bloc] = rvb + [round(faces[1][1], 2)]
    sortie["water"] = [[50, 92, 178]] * 3 + [1.0]
    sortie["lava"] = [[212, 90, 18]] * 3 + [1.0]
    for nouveau, ancien in ANCIENS_NOMS.items():
        if nouveau in sortie:
            sortie[ancien] = sortie[nouveau]
    return sortie


@lru_cache(None)
def table():
    t = json.loads(gzip.decompress((DATA / "couleurs.json.gz").read_bytes()))
    plus = DATA / "couleurs_ajoutees.json"
    if plus.exists():
        t = {**json.loads(plus.read_text()), **t}
    return t


def couleur(nom):
    """[dessus, côté, dessous, part opaque] ; magenta si le bloc est inconnu (bloc de mod sans couleur déclarée)."""
    if nom.endswith(("_banner", "_bed")):                    # le modèle ne connaît que le bois du montant : la toile a la couleur de la laine
        nom = nom.removesuffix("_bed").removesuffix("_banner").removesuffix("_wall") + "_wool"
    elif nom.startswith(("skeleton_", "wither_skeleton_")):
        return [[196, 196, 184] if nom[0] == "s" else [46, 46, 46]] * 3 + [1.0]
    return table().get(nom) or [[200, 60, 200]] * 3 + [1.0]


def declarer(nom, dessus, cote=None, dessous=None):
    """Donne une couleur de rendu à un bloc de mod : declarer('monmod:acier', (90, 95, 100))."""
    table()[nom] = [list(dessus), list(cote or dessus), list(dessous or dessus), 1.0]
