"""Essai en jeu du pack complet « maisons_abandonnees »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("maisons_abandonnees")), "maisons_abandonnees_catalogue")
