"""Assets bâtis : un exemplaire des familles construites (ruines, portails, temples, statues, îles volantes, maisons, camps, arènes) sur un présentoir.

Les packs complets, un schematic par asset : python -m buildkit pack --sortie packs"""
from buildkit.packs import echantillon

EXPORT = dict(versions=["1.21", "1.12.2", "26.4"], formats=("schem",), face=0, mur_max=99, flottant=True, ambiance="jour", plans=dict(allee=dict(azimut=0, elevation=32)))


def construire():
    return echantillon(("ruines_et_portails", "temples", "statues", "creatures_et_iles_du_ciel", "maisons", "maisons_abandonnees", "camps_orques_et_arenes"), "pack_batis", 7)
