"""Packs d'assets par catégorie : recettes, fabrication en parallèle, catalogue à parcourir en jeu.

    python -m buildkit pack temples statues --sortie packs         # des catégories entières
    python -m buildkit asset portail 40 --theme sculk --nombre 5   # des variantes d'une seule famille

Une recette est une liste de (famille, (hauteur_min, hauteur_max), thèmes[, options])."""
import sys
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context
from pathlib import Path

from .assets import FAMILLES, asset, choisir, presentoir

PACKS = {
    "arbres": [
        ("sequoia", (28, 84), ("foret", "givre")), ("chene_geant", (22, 58), ("foret", "automne", "cerisier")), ("banian", (36, 80), ("abysse", "feerie")), ("parasol", (26, 62), ("crepuscule", "savane")),
        ("arbre_mort", (24, 56), ("pale", "braise")), ("saule", (22, 48), ("feerie", "cerisier")), ("palmier", (18, 40), ("foret", "fauve")), ("peuplier", (22, 54), ("foret", "automne")), ("buisson", (5, 14), ("foret", "crepuscule"))],
    "champignons": [
        ("champignon_plat", (16, 48), ("foret", "crepuscule")), ("champignon_cone", (20, 60), ("automne", "feerie")), ("champignon_cloche", (14, 40), ("crepuscule", "cerisier")), ("champignon_disque", (16, 46), ("fauve", "crepuscule")),
        ("bouquet_champignons", (18, 44), ("foret", "automne")), ("bulbes", (10, 28), ("feerie", "braise"))],
    "cristaux_et_coraux": [
        ("cristaux", (18, 52), ("crepuscule", "prisme", "givre")), ("voile_de_verre", (28, 80), ("prisme", "feerie")), ("corail_main", (28, 90), ("crepuscule", "ambre")), ("corail_tubes", (14, 40), ("feerie", "braise")),
        ("corail_eventail", (16, 44), ("braise", "crepuscule"))],
    "roches": [
        ("aiguille", (22, 66), ("foret", "fauve")), ("arche", (22, 54), ("foret", "feerie")), ("calice", (24, 58), ("fauve", "foret")), ("rocher_fendu", (12, 40), ("braise", "crepuscule")), ("rochers", (5, 16), ("foret", "givre")),
        ("orgues", (16, 40), ("abysse", "fauve"))],
    "plantes_et_fossiles": [
        ("fossile", (18, 40), ("foret", "braise", "givre")), ("crane", (14, 34), ("savane", "abysse")), ("fougere", (9, 26), ("foret", "feerie")), ("fleur_geante", (14, 40), ("foret", "crepuscule")), ("tronc_couche", (20, 44), ("foret", "feerie"))],
    "ruines_et_portails": [
        ("portail", (26, 52), ("mousse", "sculk", "cramoisi"), dict(ruine=.35)), ("tour_ruinee", (30, 64), ("mousse", "gres", "givre")), ("colonnade", (14, 32), ("marbre", "gres", "difforme"), dict(ruine=.5)), ("arches", (24, 48), ("mousse", "badlands"), dict(ruine=.45)),
        ("obelisque", (24, 56), ("gres", "sculk"), dict(ruine=.25)), ("pont", (18, 36), ("mousse", "cuivre"), dict(ruine=.3))],
    "temples": [
        ("temple_rond", (24, 52), ("marbre", "mousse", "prismarine", "difforme")), ("pyramide", (26, 60), ("mousse", "gres", "sculk")), ("temple_desert", (26, 46), ("gres", "badlands", "basalte"))],
    "statues": [
        ("gardien", (28, 68), ("mousse", "marbre", "sculk")), ("tete_geante", (26, 56), ("mousse", "gres", "cuivre")), ("main_geante", (24, 52), ("end", "basalte")), ("epee_geante", (28, 68), ("givre", "cramoisi")), ("hibou", (26, 56), ("mousse", "pale", "difforme"))],
    "creatures_et_iles_du_ciel": [
        ("tortue_monde", (24, 44), ("mousse", "marbre")), ("baleine_celeste", (22, 40), ("cuivre", "sculk")), ("ile_volante", (36, 72), ("mousse",), dict(decor="temple_rond")), ("ile_volante", (36, 66), ("marbre",), dict(decor="portail")),
        ("ile_volante", (36, 66), ("difforme",), dict(decor="hibou")), ("monument_flottant", (34, 72), ("end", "prismarine", "givre"))],
    "maisons": [
        ("chaumiere", (24, 38), ("mousse", "cuivre", "marbre", "givre"), dict(ruine=0.)), ("moulin", (32, 56), ("mousse", "gres", "pale"), dict(ruine=0.)), ("fontaine", (16, 32), ("marbre", "mousse", "gres"), dict(ruine=0.))],
    "maisons_abandonnees": [
        ("chaumiere", (24, 38), ("mousse", "pale", "basalte"), dict(ruine=.45)), ("moulin", (32, 56), ("mousse", "difforme"), dict(ruine=.45)), ("epave", (28, 48), ("mousse", "sculk", "gres"))],
    "camps_orques_et_arenes": [
        ("tour_orque", (28, 54), ("badlands", "basalte", "givre")), ("hutte_orque", (16, 30), ("badlands", "basalte")), ("arene", (18, 32), ("gres", "mousse", "cramoisi"))],
}


def recette(nom, nombre=3):
    """Développe une catégorie : [(famille, hauteur, thème, graine, options, nom de fichier)], `nombre` tailles par famille et par thème."""
    r, vus = [], {}
    for f, (h0, h1), themes, *o in choisir(PACKS, nom, "Catégorie") if isinstance(nom, str) else nom:
        for t in themes:
            for i in range(nombre):
                k = vus[f, t] = vus.get((f, t), 0) + 1
                r.append((f, int(round(h0 + (h1 - h0) * i / max(nombre - 1, 1))), t, 17 * i + 1 + 5 * themes.index(t), o[0] if o else {}, f"{f}_{t}_{k:02d}"))
    return r


def _un(a):
    from .controle import controler_build, controler_fichiers
    from .export import exporter
    (f, h, t, g, o, nom), dossier, versions, formats = a
    b = asset(f, h, t, g, **o)
    b.nom, b.erreurs = nom, []
    if dossier:
        b.erreurs = controler_fichiers(exporter(b, dossier, versions, formats), controler_build(b, flottant=True, mur_max=99)).erreurs
    return b


def fabriquer(recettes, dossier=None, versions=("1.21",), formats=("schem",), coeurs=None):
    """Fabrique, écrit et contrôle les assets de recette(), un processus par cœur. Renvoie les builds dans l'ordre ; b.erreurs : ce que le contrôle a trouvé."""
    t = [(r, dossier, versions, formats) for r in recettes]
    principal = getattr(sys.modules["__main__"], "__file__", None)
    if len(t) > 2 and coeurs != 1 and (principal is None or Path(principal).exists()):         # un script lu sur l'entrée standard ne se relance pas
        try:
            with ProcessPoolExecutor(coeurs, get_context("spawn")) as e:                       # fork ne supporte pas les boucles parallèles de numba
                return list(e.map(_un, t))
        except BrokenProcessPool:                                                              # script sans `if __name__ == "__main__":`
            pass
    return [_un(a) for a in t]


def pack(nom, dossier, nombre=3, versions=("1.21",), formats=("schem",), catalogue=True):
    """Écrit un schematic par asset, <nom>_catalogue avec tous les assets alignés sur l'herbe, et liste.csv. nom : clé de PACKS, ou (nom, recettes).
    Renvoie (assets, catalogue)."""
    from .export import exporter
    nom, r = (nom, recette(nom, nombre)) if isinstance(nom, str) else (nom[0], recette(nom[1], nombre))
    d = Path(dossier) / nom
    assets = fabriquer(r, d, versions, formats)
    cat = presentoir(assets, f"{nom}_catalogue") if catalogue else None
    if cat:
        exporter(cat, d, versions, ("schem",))
    d.mkdir(parents=True, exist_ok=True)
    lignes = ["fichier,famille,theme,largeur,hauteur,profondeur,racines_sous_le_sol,blocs,controle"]
    lignes += [f"{a.nom},{f},{t},{a.dim[0]},{a.dim[1] + int(a.o[1])},{a.dim[2]},{-int(a.o[1])},{int((a.a != 0).sum())},{'ok' if not a.erreurs else len(a.erreurs)}" for a, (f, _, t, *_) in zip(assets, r)]
    (d / "liste.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return assets, cat


def echantillon(categories, nom, colonnes=None):
    """Un asset par ligne de recette, thèmes à tour de rôle, sur un seul présentoir : ce que les essais en jeu posent."""
    r = [(f, (2 * h0 + h1) // 3, t[i % len(t)], 3 + i, o[0] if o else {}, f) for i, (f, (h0, h1), t, *o) in enumerate(l for c in categories for l in choisir(PACKS, c, "Catégorie"))]
    return presentoir(fabriquer(r), nom, colonnes=colonnes)


assert {l[0] for p in PACKS.values() for l in p} == set(FAMILLES), "chaque famille a sa place dans un pack"
