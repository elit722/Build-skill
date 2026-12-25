"""Essai en jeu du pack complet « plantes_et_fossiles »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("plantes_et_fossiles")), "plantes_et_fossiles_catalogue")
