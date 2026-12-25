"""Essai en jeu de la carte « hautes_terres »."""
from buildkit.biome import carte

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=999, flottant=True, socle="fond")


def construire():
    return carte("hautes_terres", 240, 240, 5)
