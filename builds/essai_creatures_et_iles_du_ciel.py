"""Essai en jeu du pack complet « creatures_et_iles_du_ciel »."""
from buildkit.assets import presentoir
from buildkit.packs import fabriquer, recette

EXPORT = dict(versions=["1.21"], formats=("schem",), mur_max=99, flottant=True)


def construire():
    return presentoir(fabriquer(recette("creatures_et_iles_du_ciel")), "creatures_et_iles_du_ciel_catalogue")
