"""Essai en jeu de la carte « jungle_abyssale »."""
from buildkit.biome import carte

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=999, flottant=True, socle="fond")


def construire():
    return carte("jungle_abyssale", 240, 240, 5)
