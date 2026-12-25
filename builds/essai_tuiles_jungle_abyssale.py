"""Essai en jeu des douze tuiles « jungle_abyssale »."""
from buildkit.biome import RELIEFS, mosaique, prefab

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=999, flottant=True, socle="fond")


def construire():
    return mosaique([prefab("jungle_abyssale", n, 80, 20 + i, batis=k) for k in (0, 1) for i, n in enumerate(RELIEFS)], 4, "essai_tuiles_jungle_abyssale")
