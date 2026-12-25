"""Pack d'assets : chaque famille en deux thèmes et trois tailles, un schematic par asset, et un catalogue à parcourir en jeu.

    python exemples/pack_assets.py <dossier> [nom de pack...]     # écrit tous les fichiers

construire() rend un échantillon de toutes les familles : c'est lui qui passe les essais en jeu."""
import sys

from buildkit.assets import FAMILLES, asset, pack, presentoir

EXPORT = dict(versions=["1.21"], formats=("schem",), face=0, mur_max=99, ambiance="jour", plans=dict(allee=dict(azimut=0, elevation=32, zoom=1.35)))

# famille : (petite taille, grande taille, thèmes)
PACKS = {
    "arbres": dict(sequoia=(28, 84, ("foret", "givre")), chene_geant=(22, 58, ("automne", "cerisier")), banian=(36, 80, ("abysse", "feerie")), parasol=(26, 62, ("crepuscule", "fauve")),
                   arbre_mort=(24, 56, ("foret", "braise")), saule=(22, 48, ("feerie", "cerisier"))),
    "champignons": dict(champignon_plat=(16, 48, ("foret", "crepuscule")), champignon_cone=(20, 60, ("automne", "feerie")), champignon_cloche=(14, 40, ("crepuscule", "feerie")),
                        champignon_disque=(16, 46, ("fauve", "crepuscule")), bouquet_champignons=(18, 44, ("foret", "automne"))),
    "cristaux_et_coraux": dict(cristaux=(18, 52, ("crepuscule", "prisme")), voile_de_verre=(28, 80, ("prisme", "feerie")), corail_main=(28, 90, ("crepuscule", "ambre")), corail_tubes=(14, 40, ("feerie", "braise")),
                               corail_eventail=(16, 44, ("braise", "crepuscule"))),
    "roches": dict(aiguille=(22, 66, ("foret", "fauve")), arche=(22, 54, ("foret", "feerie")), calice=(24, 58, ("fauve", "foret")), rocher_fendu=(12, 40, ("braise", "crepuscule"))),
    "plantes_et_fossiles": dict(fossile=(18, 40, ("foret", "braise")), fougere=(9, 26, ("foret", "feerie")), fleur_geante=(14, 40, ("foret", "crepuscule")), tronc_couche=(20, 44, ("foret", "feerie"))),
}


def recette(nom):
    return [(f, (a, b), 3, t) for f, (a, b, themes) in PACKS[nom].items() for t in themes]


def construire():
    tailles = {f: v for p in PACKS.values() for f, v in p.items()}
    b = presentoir([asset(f, (tailles[f][0] * 2 + tailles[f][1]) // 3, tailles[f][2][i % 2], 3 + i) for i, f in enumerate(FAMILLES)], "pack_assets", colonnes=6)
    return b


if __name__ == "__main__":
    for n in sys.argv[2:] or PACKS:
        print(n, len(pack(n, recette(n), f"{sys.argv[1]}/{n}")[0]), "assets", flush=True)
