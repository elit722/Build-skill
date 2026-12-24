"""Banc d'essai technique : petit volume qui réunit les cas délicats (coins d'escaliers, murets, vitres, portes, plantes, eau, fondations)."""
from buildkit import Build, adoucir, finir, sphere
from buildkit.archi import Mur, toit

EXPORT = dict(formats=("schem", "litematic", "nbt"), flottant=False, mur_max=99)


def construire():
    b = Build("banc", (-20, 20), (-3, 24), (-20, 20))
    b.boite((-20, -3, -20), (20, -1, 20), "stone")
    b.boite((-20, 0, -20), (20, 0, 20), "grass_block")
    # maison : murs, porte, vitres, toit à quatre pans en escaliers
    b.boite((-15, 1, -15), (-5, 5, -7), "stone_bricks")
    b.vide((-14, 1, -14), (-6, 5, -8))
    m = Mur(b, (-15, 1, -7), "south", 11)
    m.poser(5, 0, 0, "oak_door[facing=int,half=lower]")
    m.poser(5, 1, 0, "oak_door[facing=int,half=upper]")
    for u in (2, 8):
        m.boite(u, 1, 0, u + (1 if u == 2 else 0), 2, 0, "glass_pane")
    m.poser(1, 2, 1, "wall_torch[facing=ext]")
    toit(b, -15, -15, -5, -7, 6, "spruce_planks", escalier="spruce_stairs")
    # murets et barrières : lignes, coins, croix, superposition
    for x in range(2, 15):
        b.poser(x, 1, -14, "cobblestone_wall")
        b.poser(x, 1, -4, "oak_fence")
    for z in range(-14, -8):
        b.poser(2, 1, z, "cobblestone_wall")
        b.poser(8, 1, z, "cobblestone_wall")
        b.poser(8, 2, z, "cobblestone_wall")
    b.poser(14, 2, -14, "cobblestone_wall")
    b.boite((5, 2, -14), (5, 2, -14), "stone")
    b.poser(4, 1, -4, "oak_fence_gate[facing=south]")
    b.boite((10, 1, -6), (10, 4, -6), "iron_bars")
    b.boite((11, 1, -6), (12, 4, -6), "iron_bars")
    b.poser(13, 1, -6, "stone")
    # boule adoucie, matières sensibles
    b.sculpter(sphere((-10, 6, 8), 6), "stone_bricks")
    adoucir(b, ["stone_bricks"])
    b.boite((4, 1, 4), (8, 1, 8), "sandstone")
    b.boite((4, 2, 4), (8, 2, 8), "sand")
    b.boite((5, 0, 12), (9, 0, 16), "water")
    b.boite((12, 1, 4), (12, 7, 4), "oak_log")
    b.boite((10, 6, 2), (14, 9, 6), "oak_leaves[persistent=true]", mode="vide")
    b.poser(16, 1, 4, "oak_fence")
    b.poser(16, 2, 4, "lantern")
    b.boite((15, 1, 8), (15, 4, 8), "stone")
    b.poser(16, 4, 8, "stone")
    b.poser(16, 3, 8, "lantern[hanging=true]")
    b.boite((15, 1, 9), (15, 3, 9), "ladder[facing=south]")
    for i, p in enumerate(("poppy", "dandelion", "short_grass", "fern", "blue_orchid")):
        b.poser(-2 + i, 1, 14, p)
    b.poser(-3, 1, 16, "rose_bush[half=lower]")
    b.poser(-3, 2, 16, "rose_bush[half=upper]")
    b.boite((-2, 1, 17), (2, 1, 17), "red_carpet")
    b.poser(4, 1, 18, "stone_slab[type=top]")
    b.poser(5, 1, 18, "stone_slab[type=double]")
    b.boite((7, 1, 18), (9, 1, 18), "spruce_log[axis=x]")
    b.poser(11, 1, 18, "oak_trapdoor[facing=north,half=top,open=true]")
    # vitres contre des cubes au nom trompeur, blocs de champignon collés
    for i, p in enumerate(("light_gray_concrete", "light_blue_wool", "nether_wart_block", "jack_o_lantern", "oak_leaves[persistent=true]", "beacon")):
        b.poser(-18 + 3 * i, 1, 19, p)
        b.poser(-17 + 3 * i, 1, 19, "glass_pane")
    b.boite((14, 1, 11), (16, 3, 13), "mushroom_stem")
    b.boite((14, 4, 11), (17, 4, 13), "red_mushroom_block")
    b.poser(-18, 1, 11, "oak_fence")
    b.poser(-18, 1, 12, "oak_trapdoor[facing=south,half=top,open=true]")
    b.poser(-16, 1, 11, "glass_pane")
    b.poser(-16, 1, 10, "oak_trapdoor[facing=north,half=bottom,open=true]")
    b.poser(7, 1, 14, "lily_pad")
    return finir(b)
