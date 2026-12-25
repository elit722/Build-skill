"""Essai en jeu de la carte « foret_geante »."""
from buildkit.biome import carte

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=999, flottant=True, socle="fond")


def construire():
    return carte("foret_geante", 240, 240, 2)
