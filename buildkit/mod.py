"""Structure pour un mod ou un datapack : le .nbt et les fichiers de génération (1.19 et suivantes)."""
import json
import zlib
from pathlib import Path

import numpy as np

from .export import interieur, preparer, structure


def paquet(b, dossier, modid, version_mc=None, biomes=("#minecraft:is_overworld",), espacement=32, separation=12, etape="surface_structures",
           adaptation="beard_thin", sans_worldgen=False):
    """Écrit data/<modid>/... prêt à copier dans src/main/resources du mod, ou à servir de datapack. Renvoie (chemins, avis).

    Le build tient dans un seul .nbt : la génération par jigsaw accepte plus de 48 blocs, la limite est la distance au centre (116)."""
    vol = preparer(b, version_mc)
    v, nom = vol.v, b.nom
    d, avis = Path(dossier) / "data" / modid, []
    sorties = [c for c, _ in structure(vol, d / v.dossier_structures, nom, piece=10 ** 6, garder_air=interieur(vol))]
    if v.cle < (1, 19) or sans_worldgen:
        if v.cle < (1, 19):
            avis.append(f"{v.nom} : seul le .nbt est fourni, la génération se déclare en code avant la 1.19")
        return sorties, avis
    rayon = int(np.ceil(np.hypot(vol.taille[0], vol.taille[2])))         # le jeu part d'un coin et tourne la pièce
    limite = 116 if adaptation != "none" else 128
    if max(vol.taille[0], vol.taille[2]) > limite:
        avis.append(f"trop large pour une seule pièce ({max(vol.taille[0], vol.taille[2])} > {limite}) : découper en pièces reliées par des blocs jigsaw")
    ident = f"{modid}:{nom}"
    fichiers = {
        f"worldgen/structure/{nom}.json": {
            "type": "minecraft:jigsaw", "biomes": f"#{modid}:has_structure/{nom}", "step": etape, "spawn_overrides": {},
            "terrain_adaptation": adaptation, "start_pool": ident, "size": 1, "start_height": {"absolute": int(vol.o[1]) + 1},
            "project_start_to_heightmap": "WORLD_SURFACE_WG", "max_distance_from_center": min(max(rayon, 16), limite), "use_expansion_hack": False},
        f"worldgen/template_pool/{nom}.json": {
            "name": ident, "fallback": "minecraft:empty",
            "elements": [{"weight": 1, "element": {"element_type": "minecraft:single_pool_element", "location": ident,
                                                   "processors": "minecraft:empty", "projection": "rigid"}}]},
        f"worldgen/structure_set/{nom}.json": {
            "structures": [{"structure": ident, "weight": 1}],
            "placement": {"type": "minecraft:random_spread", "spacing": espacement, "separation": separation, "salt": zlib.crc32(ident.encode()) >> 1}},
        f"tags/worldgen/biome/has_structure/{nom}.json": {"values": list(biomes)},
    }
    for c, j in fichiers.items():
        f = d / c
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(j, indent=2) + "\n")
        sorties.append(f)
    return sorties, avis
