"""Essai en jeu du pack complet « camps_orques_et_arenes »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("camps_orques_et_arenes")), "camps_orques_et_arenes_catalogue")
