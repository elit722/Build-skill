"""Préfabs de biome : tuiles carrées dont les quatre bords se raccordent toujours, dans n'importe quel sens, et cartes d'un seul tenant.

    python -m buildkit prefab hautes_terres --batis 1          # les six reliefs d'un biome, 80 x 80, avec une ruine par tuile
    python -m buildkit carte jungle_abyssale 240 240           # une carte continue

construire() assemble neuf tuiles des quatre biomes, tournées au hasard : c'est lui qui passe les essais en jeu."""
from buildkit.biome import mosaique, prefab

EXPORT = dict(versions=["1.21", "1.12.2", "1.16.5"], formats=("schem",), face=0, socle="fond", mur_max=99, ambiance="jour", plans=dict(survol=dict(azimut=20, elevation=38)))
# biome, relief, quarts de tour, nombre de lieux bâtis
DEMO = (("foret_geante", "colline", 0, 1), ("foret_geante", "lac", 1, 0), ("hautes_terres", "crete", 2, 1), ("foret_geante", "crete", 3, 0), ("jungle_abyssale", "gouffre", 1, 0), ("hautes_terres", "gouffre", 0, 0),
        ("jungle_abyssale", "lac", 2, 1), ("jungle_abyssale", "pitons", 3, 0), ("recif_onirique", "plaine", 1, 1))


def construire():
    return mosaique([prefab(b, r, 80, graine=i + 1, batis=k) for i, (b, r, _, k) in enumerate(DEMO)], 3, "prefabs_biomes", [d[2] for d in DEMO])
