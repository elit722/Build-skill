"""Essai en jeu du pack complet « ruines_et_portails »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("ruines_et_portails")), "ruines_et_portails_catalogue")
