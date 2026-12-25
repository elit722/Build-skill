"""Assets, gammes calculées, préfabs de biome et kit gothique."""
from dataclasses import replace

import numpy as np
import pytest

from buildkit import Build
from buildkit.__main__ import main
from buildkit.assets import FAMILLES, THEMES, asset
from buildkit.biome import BIOMES, RELIEFS, Biome, amenager, belvedere, mosaique, prefab
from buildkit.chantier import ACCENT, MUR, PLANCHES, STYLES, Chantier, habiller, ruiner
from buildkit.controle import controler_build, sans_support
from buildkit.finition import composantes, purger
from buildkit.gammes import gamme
from buildkit.gothique import coller_angle, enrouler, facade, maison, peindre, rempart, travee
from buildkit.packs import PACKS, pack, recette
from buildkit.versions import lire_etat, version

BLOCS = version("1.21").blocs
BATIES = [n for n, f in FAMILLES.items() if f.__module__ != "buildkit.assets"]


@pytest.mark.parametrize("nom", [n for n in FAMILLES if n not in BATIES])
def test_famille(nom):
    th = list(THEMES)[sum(map(ord, nom)) % len(THEMES)]
    a, b = asset(nom, 24, th, 3), asset(nom, 24, th, 3)
    assert (a.a == b.a).all() and a.etats == b.etats, "même graine, même asset"
    assert a.hors == 0
    assert len(composantes(a)[1]) == 1, "un asset tient en un seul morceau"
    assert a.o[1] <= 0 < a.o[1] + a.dim[1], "le pied traverse le sol"
    assert not controler_build(a, mur_max=99).erreurs


@pytest.mark.parametrize("nom", BATIES)
def test_famille_batie(nom):
    """Un style différent par famille, entière puis en ruine : solide, reproductible, sans rien hors du volume."""
    import inspect
    i = BATIES.index(nom)
    style, h = list(STYLES)[i % len(STYLES)], 30
    o = dict(ruine=.5) if "ruine" in inspect.signature(FAMILLES[nom]).parameters else {}
    a, b = asset(nom, h, style, 3), asset(nom, h, style, 3, **o)
    assert (b.a == asset(nom, h, style, 3, **o).a).all(), "même graine, même asset"
    for q in (a, b):
        assert q.hors == 0
        assert q.o[1] <= 0
        assert not controler_build(q, flottant=True, mur_max=99).erreurs
    assert len(set(b.noms())) > 8, "un style, pas un bloc"


def test_styles_complets():
    """Tous les blocs existent, et les pièces façonnées (escaliers, dalles, bois) se trouvent dans chaque style."""
    for nom, s in STYLES.items():
        assert s["nature"] in THEMES and f"{s['essence']}_planks" in BLOCS, nom
        assert all(f"{c}_{x}" in BLOCS for c in s["toile"] for x in ("wool", "carpet", "wall_banner")), nom
        for role in ("mur", "taille", "toit", "accent", "mousse_mur", "rune", "enduit"):
            assert all(lire_etat(b)[0] in BLOCS for b in s[role]), (nom, role)
        assert s["phare"] in BLOCS and (not s["liane"] or s["liane"] in BLOCS)
        assert not any(b in ("sand", "red_sand", "gravel") or b.endswith("concrete_powder") for r in ("mur", "taille", "toit", "mousse_mur", "enduit") for b in s[r]), "rien qui tombe dans un mur"
    assert all(b in BLOCS for l in PLANCHES.values() for b in l)


def test_chantier_et_ruine():
    b = Build("c", (-14, 14), (0, 30), (-14, 14))
    c = Chantier(b)
    y = c.gradins(c.r, 12, 3)
    assert y == 3
    c.poser((c.r <= 8) & (c.r > 6) & (c.y >= y) & (c.y < 26), MUR)
    b.poser(0, y, 0, ACCENT)
    n = int((b.a != 0).sum())
    ruiner(b, .6, 4)
    assert .3 * n < (b.a != 0).sum() < n, "la ruine ôte des murs mais laisse une silhouette"
    habiller(b, STYLES["gres"], 4)
    assert "stone_bricks" not in b.noms() and "gold_block" not in b.noms() or "gold_block" in STYLES["gres"]["accent"]
    assert "sandstone" in b.noms()


def test_purger():
    b = Build("p", (0, 6), (0, 6), (0, 6))
    b.boite((0, 0, 0), (6, 0, 6), "stone")
    for x, y, z, e in ((1, 3, 1, "sand"), (2, 3, 2, "fern"), (3, 4, 3, "ladder[facing=north]"), (4, 3, 4, "lantern[hanging=false]"), (5, 1, 5, "white_carpet"), (5, 2, 5, "white_carpet")):
        b.poser(x, y, z, e)
    assert len(sans_support(b)) == 5
    assert purger(b) == 5 and not sans_support(b)
    assert b.nom_en(5, 1, 5) == "white_carpet"


def test_themes_complets():
    for nom, th in THEMES.items():
        for role, v in th.items():
            if role in ("nature", "essence", "toile", "vitre", "liane"):
                continue
            for b in [v] if isinstance(v, str) else v:
                assert lire_etat(b)[0] in BLOCS, (nom, role, b)
    for nom, b in BIOMES.items():
        for x in b.falaise + b.dessus + [g[0] for g in b.grains + b.grains_falaise + b.semis]:
            assert lire_etat(x)[0] in BLOCS, (nom, x)
        assert all(e[0] in FAMILLES and e[2] in THEMES for e in b.assets), nom
        assert all(e[0] in FAMILLES and e[2] in THEMES for e in b.batis), nom


def test_gamme():
    g = gamme(["#101018", "#e8e8f0"], 6)
    assert len(set(g)) == len(g) >= 4
    from buildkit.couleurs import table
    clarte = [sum(table()[b][1]) for b in g]
    assert clarte == sorted(clarte)


def _nu(nom):
    b = BIOMES[nom]
    return Biome(falaise=b.falaise, dessus=b.dessus, assets=[], amplitude=b.amplitude, pente=b.pente)


def _dessus(b):
    return b.o[1] + b.dim[1] - 1 - np.argmax(b.a[:, ::-1] != 0, 1)


def test_bords_se_raccordent():
    """Tous les reliefs, tous les biomes, les quatre côtés et les deux sens donnent la même ligne de crête."""
    lignes = set()
    for i, r in enumerate(RELIEFS):
        b = prefab(_nu(list(BIOMES)[i % 4]), r, 48, graine=i)
        h = _dessus(b)
        for l in (h[0], h[-1], h[:, 0], h[:, -1]):
            lignes |= {tuple(l), tuple(l[::-1])}
    assert len(lignes) == 1


def test_mosaique_et_belvedere():
    t = [prefab(_nu("hautes_terres"), r, 48, graine=i) for i, r in enumerate(("crete", "gouffre", "plaine", "colline"))]
    m = mosaique(t, 2, tours=[0, 1, 2, 3])
    assert m.dim[0] == m.dim[2] == 96 and m.hors == 0
    assert (m.a[:, 0] != 0).all(), "aucune colonne vide sous les tuiles"
    h = _dessus(m)
    assert np.abs(h[47] - h[48]).max() == 0 and np.abs(h[:, 47] - h[:, 48]).max() == 0
    oeil, cible = belvedere(m, 30)
    assert m.a[tuple(int(v) for v in oeil)] == 0


def test_prefab_peuple():
    b = prefab("recif_onirique", "plaine", 64, graine=2)
    assert b.hors == 0 and len(b.poses) > 5
    assert not controler_build(b, mur_max=99).erreurs


def test_lieux_dans_un_prefab():
    """Une ruine choisit un endroit, aplanit le sol, et le bord de la tuile ne bouge pas."""
    nu = replace(BIOMES["foret_geante"], assets=[], semis=[], grains=[])
    a, b = prefab(nu, "colline", 64, graine=3), prefab(nu, "colline", 64, graine=3, batis=1)
    assert b.hors == 0 and (b.a != 0).sum() > (a.a != 0).sum() + 1000 and not controler_build(b, mur_max=99).erreurs
    h, g = _dessus(a), _dessus(b)
    for bord in (np.s_[0], np.s_[-1], np.s_[:, 0], np.s_[:, -1]):
        assert (h[bord] == g[bord]).all()
    assert len(amenager(np.zeros((48, 48)), BIOMES["recif_onirique"], 1, batis=1)[1]) == 1, "trop étroit pour un lieu : un plus petit prend sa place"


def test_anciennes_versions():
    """Thèmes, styles et biomes s'exportent partout ; un sol remplacé perd les plantes qu'il ne tient plus."""
    from buildkit.export import preparer
    blocs = {b for t in THEMES.values() for r in t.values() if isinstance(r, (list, tuple)) for b in r if isinstance(b, str) and lire_etat(b)[0] in BLOCS}
    for q in BIOMES.values():
        blocs |= {b for r in (q.falaise, q.dessus) for b in r} | {b[0] for r in (q.semis, q.grains, q.grains_falaise) for b in r}
    for v in ("1.12.2", "1.13.2", "1.16.5", "1.18.2", "1.20.1", "26.4"):
        for e in blocs:
            version(v).convertir(e)
    vol = preparer(prefab("jungle_abyssale", "plaine", 32, graine=2), "1.12.2")
    assert not sans_support(vol)
    assert any(z == "air" for _, z in vol.remplaces), "les pousses du nylium ont disparu"


def test_buisson_mort_et_eau_en_1_12():
    """Le buisson mort garde un sol qui le tient ; l'eau arrive au repos, sinon tout le lac se recalcule au collage."""
    from buildkit.export import preparer
    b = Build("x", (0, 3), (0, 1), (0, 0))
    for x, sol in enumerate(("grass_block", "orange_terracotta", "mycelium", "stone")):
        b.poser(x, 0, 0, sol)
        b.poser(x, 1, 0, ("dead_bush", "dead_bush", "poppy", "water")[x])
    for vmc, reste in (("1.21", "poppy"), ("1.16.5", "air"), ("1.12.2", "air")):
        vol = preparer(b, vmc)
        assert vol.etats[vol.a[0, 0, 0]].startswith("grass_block" if vmc == "1.21" else "coarse_dirt")
        assert [vol.etats[i] for i in vol.a[:3, 1, 0]] == ["dead_bush", "dead_bush", reste]
    assert [vol.v.id_numerique(vol.etats[i]) for i in vol.a[[0, 1, 3], 1, 0]] == [(32, 0), (32, 0), (9, 0)]


def test_banniere_et_lit_en_1_12():
    """La couleur est rangée à côté du bloc, l'orientation dans sa donnée."""
    from buildkit.export import preparer
    b = Build("x", (0, 4), (0, 2), (0, 2))
    b.boite((0, 0, 0), (4, 2, 0), "stone")
    b.poser(1, 1, 1, "red_wall_banner[facing=south]")
    b.poser(3, 1, 1, "blue_wall_banner[facing=south]")
    vol = preparer(b, "1.12.2")
    assert vol.v.id_numerique(vol.etats[vol.a[1, 1, 1]]) == (177, 3)
    assert [vol.be[x, 1, 1]["Base"] for x in (1, 3)] == [1, 4] and not vol.remplaces


def test_packs(tmp_path):
    assert {l[0] for p in PACKS.values() for l in p} == set(FAMILLES)
    for n in PACKS:
        r = recette(n)
        assert len({x[-1] for x in r}) == len(r), "des noms de fichiers tous différents"
        assert all(x[2] in THEMES for x in r)
    a, cat = pack(("essai", [("fougere", (8, 14), ("foret",)), ("cristaux", (12, 12), ("givre",))]), tmp_path, nombre=2)
    assert len(a) == 4 and cat.hors == 0
    assert len(list(tmp_path.rglob("*.schem"))) == 5
    l = (tmp_path / "essai" / "liste.csv").read_text().split("\n")
    assert len(l) == 6 and all(x.endswith(",ok") for x in l[1:5]), "chaque asset est contrôlé et relu"


def test_commandes(tmp_path, monkeypatch, capsys):
    def lance(*a):
        monkeypatch.setattr("sys.argv", ["buildkit", *map(str, a)])
        return main()
    assert lance("familles") == 0 and "temple_rond" in capsys.readouterr().out
    assert lance("asset", "colonnade", 14, "--theme", "gres,mousse", "-o", "ruine=.4", "--sortie", tmp_path) == 0
    assert lance("prefab", "hautes_terres", "plaine", "--taille", 48, "--sortie", tmp_path, "--sans-rendu") == 0
    assert {p.name for p in tmp_path.rglob("*.*") if p.is_file()} == {"colonnade_gres_01.schem", "colonnade_mousse_01.schem", "colonnade.jpg", "hautes_terres_plaine.schem"}
    assert "aucune erreur" in capsys.readouterr().out
    assert lance("asset", "colonade", 14) == 2 and "Proches : colonnade" in capsys.readouterr().err, "un nom inconnu propose les noms proches"
    assert lance("prefab", "hautes_terre") == 2 and "hautes_terres" in capsys.readouterr().err


def test_forme_coupee_par_le_bord():
    """Un asset qui touche le bord de son volume y est coupé : le contrôle le signale."""
    from buildkit.assets import _ENCOMBREMENT
    garde = _ENCOMBREMENT["rochers"]
    try:
        _ENCOMBREMENT["rochers"] = (.2, *garde[1:2], 0, *garde[3:])
        assert controler_build(asset("rochers", 14), mur_max=99).erreurs
    finally:
        _ENCOMBREMENT["rochers"] = garde


def test_kit_gothique():
    b = Build("g", (-40, 40), (0, 80), (-40, 40))
    m = travee(11, 30, 3, 10, 18)
    b.coller(m, 0, 0, 30)
    n = int((b.a != 0).sum())
    c = b.calque()
    coller_angle(c, m, 0, 0, 30, 0.)
    assert (c.a != 0).sum() == n, "angle nul : même résultat que coller"
    enrouler(b, rempart(9, 20), 0, 0, 0, 9)
    b.coller(facade(19, 40, 5, 3, 14), 0, 0, -20, 2)
    b.coller(maison(9, 11, 2, 1), -28, 0, 0, 1)
    assert b.hors <= 9 * 11 * 5 + 200                                   # seule la cave de la maison sort du volume
    peindre(b, (0, 60))
    assert "stone_bricks" in b.noms() and "calcite" in b.noms()
