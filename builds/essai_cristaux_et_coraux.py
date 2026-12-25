"""Essai en jeu du pack complet « cristaux_et_coraux »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("cristaux_et_coraux")), "cristaux_et_coraux_catalogue")
