"""Tests rapides, sans serveur."""
import sys
from pathlib import Path

import numpy as np
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE)]
from buildkit import Build, BlocInconnu, VersionInconnue, finir, raccorder, refleter, sphere, tourner, version  # noqa: E402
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


def test_fond_de_terrain_ferme():
    """Le bas d'un terrain ne contient rien qui tombe ; un asset sur une petite plage garde son sable."""
    b = Build("t", (0, 9), (0, 9), (0, 9))
    b.boite((0, 0, 0), (9, 1, 9), "sand")
    b.boite((0, 0, 0), (4, 0, 9), "gravel")
    finir(b)
    assert (b.lire(9, 0, 9), b.lire(0, 0, 0), b.lire(9, 1, 9)) == ("sandstone", "stone", "sand")
    b = Build("a", (0, 9), (0, 9), (0, 9))
    b.boite((3, 0, 3), (5, 0, 5), "sand")
    b.boite((0, 1, 0), (9, 1, 9), "stone")
    assert finir(b).lire(4, 0, 4) == "sand"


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


def test_nuancer_garde_la_forme():
    from buildkit.patine import GAMMES, champ_relief, nuancer
    b = Build("mur", (0, 20), (0, 12), (0, 6))
    b.boite((2, 0, 2), (18, 9, 4), "stone_bricks")
    b.boite((2, 10, 3), (18, 10, 3), "stone_brick_stairs[facing=east,half=top]")
    avant = b.a != 0
    r = champ_relief(b)
    assert r[2, 9, 2] > r[10, 5, 2] + .1                                    # une arête ressort plus qu'un plein mur
    nuancer(b, "stone_bricks", GAMMES["pierre"], hauteur=.3, coulures=.3)
    assert ((b.a != 0) == avant).all()
    noms = b.compter()
    assert len(noms) >= 5
    for x in range(2, 19):
        e = b.lire(x, 10, 3)
        assert "stairs" not in b.nom_en(x, 10, 3) or ("facing=east" in e and "half=top" in e)


def test_les_gammes_existent():
    from buildkit.patine import GAMMES
    b = Build("gammes", (0, 1), (0, 1), (0, 1))
    for g in GAMMES.values():
        assert all(b.id(n) for n in g)


def test_echine():
    from buildkit.organique import Echine
    e = Echine([(0, 5, -20), (4, 9, -7), (-4, 9, 7), (0, 5, 20)], [2, 4, 4, 2])
    p, n = np.asarray(e.point(20, 0.)), np.asarray(e.normale(20, 0.))
    assert n[1] > .7 and abs(np.linalg.norm(n) - 1) < 1e-6                  # l'angle 0 est le dos
    f = e.forme()
    assert f(*(p - 1.5 * n)[:, None]) < 0 < f(*(p + 1.5 * n)[:, None])
    b = Build("ver", (-12, 12), (-2, 20), (-26, 26))
    b.sculpter(f, e.peau(["dark_prismarine", "prismarine", "prismarine_bricks"], ventre=["sandstone", "smooth_sandstone"]))
    assert b.hors == 0 and len(b.compter()) >= 4


def test_decor_valide():
    from buildkit import decor as d
    b = Build("decor", (-30, 30), (-4, 20), (-30, 30))
    b.boite((-30, -4, -30), (30, -1, 30), "stone")
    for i, (f, o) in enumerate((("south", d.lampadaire), ("east", d.etal), ("north", d.banc), ("west", d.charrette))):
        o(b, -20 + 13 * i, 0, -15, f)
    d.table(b, -20, 0, 0)
    d.puits(b, -5, 0, 0)
    d.cheminee(b, 10, 0, 0, 6)
    d.tonneaux(b, 20, 0, 0)
    b = finir(b)
    erreurs = [t for n, t in controler_build(b) if n == "ERREUR"]
    assert not erreurs, erreurs


def test_rendu_sans_textures(monkeypatch):
    """Sans réseau, le rendu se replie sur les couleurs moyennes ; une lanterne éclaire le mur voisin la nuit."""
    monkeypatch.setenv("BUILDKIT_TEXTURES", "0")
    from buildkit.rendu import Scene
    images = []
    for lampe in ("air", "sea_lantern"):
        b = Build("nuit", (-6, 6), (0, 8), (-6, 6))
        b.boite((-6, 0, -2), (6, 8, -2), "white_concrete")
        b.poser(0, 4, 1, lampe)
        images.append(np.asarray(Scene(b).vue(azimut=0, elevation=5, taille=(160, 120), ambiance="nuit").convert("L"), float))
    assert images[1].mean() > images[0].mean() + 3


def test_pots_ne_sont_pas_des_plantes():
    b = Build("pot", (0, 2), (0, 3), (0, 2))
    b.boite((0, 0, 0), (2, 0, 2), "stone")
    b.poser(1, 1, 1, "potted_red_tulip")
    assert not [t for n, t in controler_build(b) if n == "ERREUR"]


def test_raccords_aux_noms_trompeurs():
    b = Build("vitres", (0, 20), (0, 3), (0, 2))
    for i, n in enumerate(("light_gray_concrete", "nether_wart_block", "warped_stem", "oak_leaves", "jack_o_lantern", "daylight_detector")):
        b.poser(3 * i, 0, 0, n)
        b.poser(3 * i + 1, 0, 0, "glass_pane")
    b.boite((18, 0, 0), (19, 0, 0), "mushroom_stem")
    finir(b, miettes=0)
    assert ["west=true" in b.lire(3 * i + 1, 0, 0) for i in range(6)] == [True] * 3 + [False] * 3
    assert "east=false" in b.lire(18, 0, 0) and "west=true" in b.lire(18, 0, 0) and "west=false" in b.lire(19, 0, 0)


def test_nenuphar_pose_apres_l_eau(tmp_path):
    from buildkit.serveur import commandes
    b = Build("mare", (0, 2), (0, 1), (0, 2))
    b.boite((0, 0, 0), (2, 0, 2), "water")
    b.poser(1, 1, 1, "lily_pad")
    for v in ("1.12.2", "1.21"):
        s = exporter(b, tmp_path, [v], ("schem",))[0]
        c = commandes(lire(s["chemin"]), (0, 0, 0))
        assert "water" in c[0] and ("lily" in c[-1])


def test_barriere_et_trappe_ouverte_selon_la_version():
    from buildkit.export import preparer
    b = Build("trappe", (0, 0), (0, 0), (0, 1))
    b.poser(0, 0, 0, "oak_fence")
    b.poser(0, 0, 1, "oak_trapdoor[facing=south,open=true]")
    finir(b, miettes=0)
    for v, attendu in (("1.13.2", "south=false"), ("1.16.5", "south=true"), ("1.21", "south=true")):
        vol = preparer(b, v)
        assert attendu in next(e for e in vol.etats if "fence" in e and vol.etats.index(e) in vol.a)


def test_muret_contre_un_angle_et_sous_des_feuilles():
    """Relevé en jeu : un angle rentrant d'escalier a deux côtés pleins, et des feuilles posées sur un muret le font monter."""
    b = Build("m", (0, 4), (0, 3), (0, 4))
    b.poser(1, 0, 1, "smooth_quartz_stairs[facing=south]")
    b.poser(1, 0, 0, "smooth_quartz_stairs[facing=east]")            # derrière lui, tourné vers sa gauche : angle rentrant
    b.poser(2, 0, 1, "sandstone_wall")
    b.poser(4, 0, 3, "stone_brick_wall")
    b.poser(4, 0, 4, "stone_brick_wall")
    b.poser(4, 1, 4, "spruce_leaves[persistent=true]")
    raccorder(b)
    assert "shape=inner_left" in b.lire(1, 0, 1)
    assert "west=low" in b.lire(2, 0, 1)
    assert "north=tall" in b.lire(4, 0, 4) and "south=low" in b.lire(4, 0, 3)


def test_sable_sur_une_liane():
    """Une liane ne porte pas le sable : le contrôle le dit, et la purge remplit au lieu de laisser la colonne tomber."""
    from buildkit.controle import sans_support
    from buildkit.finition import purger
    b = Build("x", (0, 1), (0, 4), (0, 1))
    b.boite((0, 0, 0), (1, 0, 1), "stone")
    b.boite((0, 1, 0), (0, 4, 0), "stone")
    b.boite((1, 1, 0), (1, 2, 0), "vine[west=true]")
    b.boite((1, 3, 0), (1, 4, 0), "sand")
    assert [int(m.sum()) for t, m in sans_support(b) if "gravité" in t] == [1]
    purger(b)
    assert [b.nom_en(1, y, 0) for y in range(1, 5)] == ["sand"] * 4 and not sans_support(b)


def test_appuis_comme_en_jeu():
    """Relevé en collant avec WorldEdit : une lanterne sous un maillon couché ou un escalier renversé tombe, alors que /setblock la laisse."""
    from buildkit.controle import sans_support

    def tiennent(objet, appuis, dx, dy, dz):
        b = Build("x", (0, 3 * len(appuis)), (0, 4), (0, 4))
        for i, e in enumerate(appuis):
            b.poser(3 * i + 1, 2, 2, objet)
            b.poser(3 * i + 1 + dx, 2 + dy, 2 + dz, e)
        tombe = {int(x) for _, m in sans_support(b, np.zeros(b.a.shape, bool)) for x in np.nonzero((m & (b.a == b.id(objet))).any((1, 2)))[0]}
        return [3 * i + 1 not in tombe for i in range(len(appuis))]
    esc = "oak_stairs[facing={},half={}]"
    bons = ["stone", "glass", "chain[axis=y]", "oak_fence", "stone_brick_wall", "iron_bars", "end_rod[facing=up]"]
    dessus = ["chain[axis=x]", esc.format("north", "top"), "oak_slab[type=top]", "oak_fence_gate[open=false]", "oak_leaves[persistent=true]", "oak_trapdoor[half=top,open=false]"]
    assert tiennent("lantern[hanging=true]", bons + [esc.format("north", "bottom"), "oak_slab[type=bottom]", "oak_trapdoor[half=bottom,open=false]", "composter"], 0, 1, 0) == [True] * 11
    assert tiennent("soul_lantern[hanging=true]", dessus, 0, 1, 0) == [False] * 6
    for objet in ("lantern[hanging=false]", "candle", "torch"):
        assert tiennent(objet, bons + [esc.format("north", "top"), "oak_slab[type=top]", "oak_fence_gate[open=false]"], 0, -1, 0) == [True] * 10, objet
        assert tiennent(objet, ["composter", "dirt_path", "chain[axis=z]", esc.format("north", "bottom"), "oak_slab[type=bottom]", "oak_leaves[persistent=true]"], 0, -1, 0) == [False] * 6, objet
    murs = ["stone", esc.format("south", "bottom"), "oak_slab[type=double]", "oak_trapdoor[open=true,facing=north]"]
    creux = [esc.format("north", "bottom"), "oak_slab[type=top]", "oak_fence", "oak_trapdoor[open=true,facing=south]"]
    for objet in ("ladder[facing=south]", "wall_torch[facing=south]", "vine[north=true]", "glow_lichen[north=true]", "amethyst_cluster[facing=south]", "stone_button[face=wall,facing=south]"):
        assert tiennent(objet, murs + creux, 0, 0, -1) == [True] * 4 + [False] * 4, objet
        assert tiennent(objet, ["oak_leaves[persistent=true]"], 0, 0, -1) == [objet[0] in "vg"], objet
    assert tiennent("dead_brain_coral_fan", ["stone", "oak_slab[type=top]", "oak_fence", "oak_slab[type=bottom]"], 0, -1, 0) == [True, True, False, False]


def test_finition_durable():
    """Ce qui change tout seul en jeu est figé : cuivre ciré, nylium et herbe à l'abri remplacés."""
    b = Build("x", (0, 5), (0, 2), (0, 0))
    for x, e in enumerate(("cut_copper", "weathered_cut_copper_stairs[facing=east]", "oxidized_copper", "warped_nylium", "grass_block", "grass_block")):
        b.poser(x, 0, 0, e)
    b.poser(3, 1, 0, "stone")
    b.poser(4, 1, 0, "stone_slab[type=bottom]")
    b.poser(5, 1, 0, "stone_slab[type=top]")
    finir(b, miettes=0)
    assert [b.nom_en(x, 0, 0) for x in range(6)] == ["waxed_cut_copper", "waxed_weathered_cut_copper_stairs", "oxidized_copper", "warped_wart_block", "dirt", "grass_block"]
    assert "facing=east" in b.lire(1, 0, 0)
