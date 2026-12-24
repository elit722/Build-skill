"""Tests rapides, sans serveur."""
import sys
from pathlib import Path

import numpy as np
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE)]
from buildkit import Build, BlocInconnu, VersionInconnue, finir, refleter, sphere, tourner, version  # noqa: E402
from buildkit import nbt  # noqa: E402
from buildkit.__main__ import charger  # noqa: E402
from buildkit.controle import GRAVITE, controler_build, controler_fichiers  # noqa: E402
from buildkit.export import _dvarint, _varint, etats_de, exporter, lire  # noqa: E402
from buildkit.versions import liste_versions  # noqa: E402

VERSIONS = ["1.12.2", "1.13.2", "1.16.5", "1.18.2", "1.20.1", "1.21", max(liste_versions(), key=lambda n: version(n).cle)]


@pytest.fixture(scope="module")
def banc():
    return charger(RACINE / "tests/builds/banc.py").construire()


def test_nbt_aller_retour():
    d = {"a": nbt.Byte(-3), "b": nbt.Long(2 ** 40), "é\0😀": "x" * 300, "l": [{"q": nbt.Short(4)}], "t": np.arange(5, dtype=np.int64),
         "vide": nbt.Liste([], 10), "f": 1.5}
    n, r = nbt.lire(nbt.ecrire(d, "racine"))
    assert n == "racine" and r["a"] == -3 and r["b"] == 2 ** 40 and r["l"] == [{"q": 4}] and list(r["t"]) == list(range(5)) and r["f"] == 1.5


def test_varint():
    v = np.array([0, 127, 128, 300, 16383, 16384, 70000])
    assert list(_dvarint(_varint(v), len(v))) == list(v)


@pytest.mark.parametrize("v", VERSIONS)
def test_export_relu_a_l_identique(banc, tmp_path, v):
    r = controler_fichiers(exporter(banc, tmp_path, [v], ("schem", "litematic", "nbt")))
    assert not r.erreurs, str(r)


def test_banc_sans_erreur(banc):
    r = controler_build(banc, mur_max=99)
    assert not r.erreurs, str(r)


@pytest.mark.parametrize("v", [n for n in liste_versions()])
def test_tout_bloc_1_21_se_convertit_ou_se_refuse(v):
    """Aucun remplacement ne doit donner un état invalide, ni un bloc qui tombe à la place d'un bloc qui tient."""
    cible, refus = version(v), 0
    for n in version("1.21").blocs:
        try:
            e, change = cible.convertir(version("1.21").verifier(n))
        except BlocInconnu:
            refus += 1
            continue
        cible.verifier(e)
        if change:
            assert GRAVITE.search(n) or not GRAVITE.search(e.split("[")[0]), (n, e)
        if not cible.aplatie:
            i, d = cible.id_numerique(e)
            assert 0 <= i < 255 and 0 <= d < 16
    assert refus < (250 if cible.cle < (1, 14) else 120)


def test_erreurs_claires():
    with pytest.raises(VersionInconnue, match="version-ajouter"):
        version("99.1")
    b = Build("x", (0, 3), (0, 3), (0, 3))
    with pytest.raises(BlocInconnu, match="stone_bricks"):
        b.poser(0, 0, 0, "stone_brick")
    with pytest.raises(BlocInconnu, match="facing"):
        b.poser(0, 0, 0, "oak_stairs[face=north]")


def test_rotations_et_miroirs():
    e = "oak_stairs[facing=east,half=top,shape=inner_left,waterlogged=false]"
    assert tourner(e, 4) == e and refleter(refleter(e, "x"), "x") == e
    assert "facing=south" in tourner(e) and "inner_right" in refleter(e, "x") and "facing=west" in refleter(e, "x")
    a = Build("a", (-6, 6), (0, 2), (-6, 6))
    a.poser(5, 0, 1, "oak_stairs[facing=east]")
    c = a.calque()
    c.coller(a, tour=1)
    assert c.lire(-1, 0, 5).startswith("oak_stairs[facing=south")
    a.symetriser("x")
    assert "facing=west" in a.lire(-5, 0, 1)


def test_le_controle_voit_les_defauts():
    b = Build("d", (-9, 9), (0, 20), (-9, 9))
    b.boite((-3, 0, -3), (3, 0, 3), "stone")
    b.poser(0, 5, 0, "sand")
    b.poser(2, 1, 2, "poppy")
    b.poser(-2, 3, 0, "lantern")
    b.poser(40, 0, 0, "stone")
    t = "\n".join(controler_build(b).erreurs)
    for mot in ("gravité", "plantes", "lanternes", "hors du volume"):
        assert mot in t


def test_sphere_sans_verrue():
    b = Build("s", (-15, 15), (-15, 15), (-15, 15))
    b.sculpter(sphere((0, 0, 0), 12), "stone")
    couches = [int((c != 0).sum()) for c in b.a if c.any()]
    assert min(couches) > 9                       # pas de bloc isolé aux pôles


def test_reproductible():
    f = charger(RACINE / "tests/builds/banc.py")
    assert np.array_equal(f.construire().a, f.construire().a)


def test_lecteurs_independants(banc, tmp_path):
    """Une bibliothèque écrite par d'autres lit le même contenu."""
    litemapy = pytest.importorskip("litemapy")
    s = {x["format"]: x for x in exporter(banc, tmp_path, ["1.21"], ("schem", "litematic", "nbt"))}
    reg = next(iter(litemapy.Schematic.load(str(s["litematic"]["chemin"])).regions.values()))
    vol = s["litematic"]["volume"]
    assert (reg.width, reg.height, reg.length) == vol.taille
    for p in np.argwhere(vol.a != 0)[::37]:
        q = reg[tuple(int(i) for i in p)]
        assert q.id == "minecraft:" + vol.etats[vol.a[tuple(p)]].split("[")[0]
    nbtlib = pytest.importorskip("nbtlib")
    d = nbtlib.load(str(s["schem"]["chemin"]), gzipped=True)
    assert int(d["Schematic"]["Version"]) == 3 and int(d["Schematic"]["DataVersion"]) == 3953
    assert lire(s["schem"]["chemin"]).taille == vol.taille


def test_finir_raccorde():
    b = Build("r", (0, 4), (0, 2), (0, 4))
    for x in range(5):
        b.poser(x, 0, 2, "oak_fence")
    finir(b)
    assert "east=true" in b.lire(0, 0, 2) and "west=false" in b.lire(0, 0, 2)


def test_cave_creusee_terrain_garde():
    """L'air intérieur est distinct de l'air extérieur, et les commandes d'essai couvrent chaque bloc une seule fois."""
    from buildkit.export import creuser_terrain, preparer
    from buildkit.serveur import commandes
    b = Build("cave", (0, 8), (-5, 4), (0, 8))
    b.boite((0, -5, 0), (8, 0, 8), "stone")
    b.vide((2, -4, 2), (6, -1, 6))
    b.boite((0, 1, 0), (0, 4, 0), "stone")
    vol = creuser_terrain(preparer(b))
    e = lambda x, y, z: vol.etats[vol.a[x, y + 5, z]]
    assert e(4, -2, 4) == "air" and e(5, 3, 5) == "structure_void" and e(0, 0, 0) == "stone"
    n = 0
    for c in commandes(preparer(b), (0, 0, 0)):
        m = c.split()
        p = [int(q) for q in m[1:7]] if m[0] == "fill" else [int(q) for q in m[1:4]] * 2
        n += (p[3] - p[0] + 1) * (p[4] - p[1] + 1) * (p[5] - p[2] + 1)
    assert n == int((b.a != 0).sum())


def test_palettes_du_jeu():
    """Les trois écritures d'un état dans un monde : ancienne, 26.4, et texte."""
    assert etats_de([{"Name": "minecraft:oak_log", "Properties": {"axis": "x"}}, {"id": "minecraft:oak_log", "properties": {"axis": "x"}},
                     {"id": "minecraft:stone"}, "minecraft:stone", {"": "minecraft:stone"}]) == ["oak_log[axis=x]"] * 2 + ["stone"] * 3


def test_structure_recente(banc, tmp_path):
    """Une structure 26.4 garde l'ancienne palette, donc le numéro de données que le jeu sait convertir."""
    s = exporter(banc, tmp_path, ["26.4"], ("nbt",))
    assert not controler_fichiers(s).erreurs
    c = s[0]["chemin"][0][0]
    assert int(nbt.lire(c.read_bytes())[1]["DataVersion"]) == version("26.1").data
