"""Assets naturels : un exemplaire des 31 familles (arbres, champignons, cristaux, coraux, roches, plantes, fossiles) sur un présentoir.

Les packs complets, un schematic par asset : python -m buildkit pack --sortie packs"""
from buildkit.packs import echantillon

EXPORT = dict(versions=["1.21", "1.12.2", "26.4"], formats=("schem",), face=0, mur_max=99, ambiance="jour", plans=dict(allee=dict(azimut=0, elevation=32)))


def construire():
    return echantillon(("arbres", "champignons", "cristaux_et_coraux", "roches", "plantes_et_fossiles"), "pack_assets", 6)
