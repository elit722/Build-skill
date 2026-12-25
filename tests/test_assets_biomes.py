"""Assets, gammes calculées, préfabs de biome et kit gothique."""
import numpy as np
import pytest

from buildkit import Build
from buildkit.assets import FAMILLES, THEMES, asset, pack
from buildkit.biome import BIOMES, RELIEFS, Biome, belvedere, mosaique, poser_terrain, prefab
from buildkit.controle import controler_build
from buildkit.finition import composantes
from buildkit.gammes import gamme
from buildkit.gothique import coller_angle, enrouler, facade, maison, peindre, rempart, travee
from buildkit.versions import lire_etat, version

BLOCS = version("1.21").blocs


@pytest.mark.parametrize("nom", FAMILLES)
def test_famille(nom):
    th = list(THEMES)[sum(map(ord, nom)) % len(THEMES)]
    a, b = asset(nom, 24, th, 3), asset(nom, 24, th, 3)
    assert (a.a == b.a).all() and a.etats == b.etats, "même graine, même asset"
    assert a.hors == 0
    assert len(composantes(a)[1]) == 1, "un asset tient en un seul morceau"
    assert a.o[1] <= 0 < a.o[1] + a.dim[1], "le pied traverse le sol"
    assert not controler_build(a, mur_max=99).erreurs


def test_themes_complets():
    for nom, th in THEMES.items():
        for role, v in th.items():
            for b in [v] if isinstance(v, str) else v:
                assert lire_etat(b)[0] in BLOCS, (nom, role, b)
    for nom, b in BIOMES.items():
        for x in b.falaise + b.dessus + [g[0] for g in b.grains + b.grains_falaise + b.semis]:
            assert lire_etat(x)[0] in BLOCS, (nom, x)
        assert all(e[0] in FAMILLES and e[2] in THEMES for e in b.assets), nom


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


def test_pack(tmp_path):
    a, cat, lignes = pack("essai", [("fougere", (8, 14), 2), ("cristaux", (12, 12), 1, "givre")], tmp_path)
    assert len(a) == 3 and len(lignes) == 4
    assert len(list(tmp_path.rglob("*.schem"))) == 4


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
