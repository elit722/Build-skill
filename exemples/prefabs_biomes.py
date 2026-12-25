"""Préfabs de biome : tuiles carrées dont les quatre bords se raccordent toujours, dans n'importe quel sens, et cartes d'un seul tenant.

    python exemples/prefabs_biomes.py <dossier> tuiles [biome...]     # six reliefs par biome, 80 x 80
    python exemples/prefabs_biomes.py <dossier> cartes [biome...]     # une carte continue par biome

construire() assemble neuf tuiles des quatre biomes, tournées au hasard : c'est lui qui passe les essais en jeu."""
import sys

from buildkit.biome import BIOMES, RELIEFS, carte, mosaique, prefab
from buildkit.export import exporter

EXPORT = dict(versions=["1.21"], formats=("schem",), face=0, socle="fond", mur_max=99, ambiance="jour", plans=dict(survol=dict(azimut=20, elevation=38, zoom=1.35)))
TAILLE = 80
DEMO = (("foret_geante", "colline", 0), ("foret_geante", "lac", 1), ("hautes_terres", "crete", 2), ("foret_geante", "crete", 3), ("jungle_abyssale", "gouffre", 1), ("hautes_terres", "gouffre", 0),
        ("jungle_abyssale", "lac", 2), ("jungle_abyssale", "pitons", 3), ("recif_onirique", "plaine", 1))
GRAINES = dict(foret_geante=5, recif_onirique=5, hautes_terres=5, jungle_abyssale=5)


def construire():
    return mosaique([prefab(b, r, TAILLE, graine=i + 1) for i, (b, r, _) in enumerate(DEMO)], 3, "prefabs_biomes", [t for *_, t in DEMO])


if __name__ == "__main__":
    dossier, quoi, *noms = sys.argv[1:]
    for n in noms or BIOMES:
        if quoi == "tuiles":
            for i, r in enumerate(RELIEFS):
                b = prefab(n, r, TAILLE, graine=20 + i)
                b.nom = f"{n}_{r}"
                exporter(b, f"{dossier}/{n}", ("1.21",), ("schem",))
                print(b.nom, b.dim, flush=True)
        else:
            b = carte(n, 240, 240, GRAINES[n])
            exporter(b, dossier, ("1.21",), ("schem",))
            print(b.nom, b.dim, flush=True)
