"""Bâtiment : cathédrale gothique (façade à deux tours, nef, transept, chœur rond, arcs-boutants, flèche).

Montre : plan d'abord, travées répétées, trois plans de profondeur, toits raides, intérieur voûté et éclairé."""
import numpy as np

from buildkit import Build, finir, melange
from buildkit.archi import Mur, facades, fleche, murs, profil_arc, toit, user

EXPORT = dict(versions=["1.21", "1.12.2"], formats=("schem", "nbt"), face=0, mur_max=15, coupe="x")

MUR, TAILLE, SOMBRE, TOIT = "smooth_sandstone", "polished_diorite", "polished_deepslate", "deepslate_tiles"
VITRAIL = ["blue_stained_glass", "red_stained_glass", "purple_stained_glass", "light_blue_stained_glass", "yellow_stained_glass"]


def vitrail(m, u, v, l, h, graine=0, d=-1):
    """Baie brisée : meneau, vitrail à motif, remplage dans l'arc."""
    m.arc(u, v, l, h, d, 0, "brise", "air", TAILLE, 0)
    g = profil_arc(l, h, "brise")
    for i in range(l):
        for j in range(g[i]):
            meneau = l >= 5 and i == l // 2 and j < h - l * .7
            c = (abs(i - l // 2) * 2 + j + graine) % 7
            e = VITRAIL[(j // 3 + graine) % 5] if c < 5 else VITRAIL[(j // 3 + graine + 2) % 5]
            m.poser(u + i, v + j, d, "sandstone_wall" if meneau else e)
    m.boite(u - 1, v - 1, 1, u + l, v - 1, 1, "sandstone_stairs[facing=int,half=top]")


def pinacle(b, x, y, z, h=7):
    b.boite((x, y, z), (x, y + h // 2, z), TAILLE)
    for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
        b.poser(x + dx, y + h // 2 - 1, z + dz, f"diorite_stairs[facing={f},half=top]", si_vide=True)
        b.poser(x + dx, y + h // 2, z + dz, f"diorite_stairs[facing={f}]", si_vide=True)
    b.boite((x, y + h // 2 + 1, z), (x, y + h - 1, z), "diorite_wall")
    b.poser(x, y + h, z, "lightning_rod")


def construire():
    b = Build("cathedrale", (-34, 34), (-4, 122), (-72, 44), graine=7)
    # plan : axe nord-sud, façade au sud (z = 36). Nef large de 15, bas-côtés de 7
    NX, BX, ZF, ZN = 7, 15, 30, -28
    HB, HN = 15, 33                                  # hauteurs des bas-côtés et de la nef

    # socle et parvis
    pave = melange({"stone_bricks": 4, "andesite": 1, "cracked_stone_bricks": .6}, 5)
    for z in range(ZN - 20, ZF + 10):                  # chevet arrondi, élargi au droit du transept
        demi = BX + 5 if z >= ZN else int((BX + 5) * np.sqrt(max(0, 1 - ((ZN - z) / 21) ** 2)))
        demi = 29 if -16 <= z <= 8 else demi
        b.boite((-demi, -4, z), (demi, -1, z), "stone_bricks")
        b.boite((-demi, 0, z), (demi, 0, z), pave)
    for i in range(3):
        b.boite((-14 - i, 0 - i, ZF + 9), (14 + i, 0 - i, ZF + 10 + i), "stone_bricks")
        b.boite((-14 - i, 0 - i, ZF + 11 + i), (14 + i, 0 - i, ZF + 11 + i), "sandstone_stairs[facing=north]")

    # -- bas-côtés, nef ---------------------------------------------------------------------------------------------
    murs(b, -BX, ZN, BX, ZF, 1, HB, MUR, 2)
    murs(b, -NX - 1, ZN, NX + 1, ZF, 1, HN, MUR, 2)
    travees = 8
    pas = (ZF - ZN) // travees                       # 7 blocs
    for cote in (1, -1):
        for t in range(travees):
            z0 = ZN + 1 + t * pas
            # grandes arcades entre nef et bas-côté
            for i, h in enumerate(profil_arc(5, 11, "brise")):
                b.vide((cote * NX, 1, z0 + 1 + i), (cote * (NX + 1), h, z0 + 1 + i))
            # triforium
            for i, h in enumerate(profil_arc(5, 4, "brise")):
                if i != 2:
                    b.vide((cote * NX, 15, z0 + 1 + i), (cote * NX, 14 + h, z0 + 1 + i))
        ouest = cote < 0
        bas = Mur(b, (cote * BX, 1, ZN if ouest else ZF), "west" if ouest else "east", ZF - ZN + 1)
        haut = Mur(b, (cote * (NX + 1), 1, ZN if ouest else ZF), "west" if ouest else "east", ZF - ZN + 1)

        def module_bas(m, i):
            vitrail(m, 2, 4, 3, 9, i)

        def module_haut(m, i):
            vitrail(m, 1, 19, 5, 12, i + 2)
        bas.travees(travees, module_bas, 1)
        haut.travees(travees, module_haut, 1)
        bas.boite(0, 0, 1, bas.l - 1, 1, 1, TAILLE)
        bas.boite(0, 2, 1, bas.l - 1, 2, 1, "diorite_stairs[facing=int]")
        bas.corniche(HB, TAILLE, "diorite_stairs")
        haut.corniche(HN, TAILLE, "diorite_stairs")
        # contreforts, arcs-boutants à deux volées, pinacles
        for t in range(travees + 1):
            u = round(1 + t * (bas.l - 2) / travees)
            u = min(max(u, 0), bas.l - 1)
            bas.contrefort(u, 20, MUR, 1, 5, 3, "sandstone_stairs", d=1)
            bas.boite(u, 0, 1, u, 22, 2, MUR)
            for base, sommet in ((17, 24), (24, 30)):
                larg = BX - NX + 1
                for i in range(larg):
                    s = i / (larg - 1)
                    y = round(base + (sommet - base) * (1 - (1 - s) ** 2))
                    d = 1 - i
                    bas.boite(u, y, d, u, y + 1, d, MUR)
                    bas.poser(u, y + 2, d, "sandstone_stairs[facing=int]", si_vide=True)
            bas.boite(u, 23, 1, u, 26, 2, MUR)
            p = bas.monde(u, 27, 2)
            pinacle(b, *p, 8)
    # couverture des bas-côtés en appentis
    for s in range(BX - NX - 1):
        for cote in (1, -1):
            x, y = cote * (BX - s), HB + 1 + s // 2
            b.boite((x, y, ZN), (x, y, ZF), f"deepslate_tile_{'slab[type=bottom]' if s % 2 == 0 else 'slab[type=double]'}")

    # -- transept ---------------------------------------------------------------------------------------------------
    TZ0, TZ1, TX = -12, 4, 25
    for cote in (1, -1):
        x0, x1 = sorted((cote * (NX + 1), cote * TX))
        murs(b, x0, TZ0, x1, TZ1, 1, HN, MUR, 2)
        b.vide((x0 + 1, 1, TZ0 + 2), (x1 - 2 if cote > 0 else x1 - 1, HN, TZ1 - 2) if cote > 0 else (x1 - 1, HN, TZ1 - 2))
        m = Mur(b, (cote * TX, 1, TZ1 if cote > 0 else TZ0), "east" if cote > 0 else "west", TZ1 - TZ0 + 1)
        m.boite(5, 16, -1, 11, 28, 0, MUR)
        m.arc(5, 0, 7, 11, -1, 1, "brise", "air", TAILLE, 1)
        for i, h in enumerate(profil_arc(7, 11, "brise")):         # portail latéral, fermé de vantaux
            m.boite(5 + i, 0, -1, 5 + i, h - 1, -1, "dark_oak_planks" if 0 < i < 6 else TAILLE, mode="vide")
        m.poser(8, 5, -1, "chiseled_sandstone")
        m.rosace(8, 21, 6, VITRAIL, TAILLE, -1, 8)
        for i in range(-8, 9):
            for j in range(-8, 9):
                if 6.6 < np.hypot(i, j) < 7.6:
                    m.poser(8 + i, 21 + j, 1, TAILLE, si_vide=True)
        for u in (0, 16):
            m.contrefort(u if u == 0 else 15, 30, MUR, 2, 4, 3, "sandstone_stairs")
            pinacle(b, *m.monde(u, HN + 1, 0), 11)
        for f, m2 in facades(b, x0, TZ0, x1, TZ1, 1).items():
            if f in ("north", "south"):
                dehors = 8 if (f == "south") == (cote > 0) else 2
                vitrail(m2, dehors, 17, 5, 13, 3)
                vitrail(m2, dehors, 4, 5, 9, 1)
            m2.corniche(HN, TAILLE, "diorite_stairs")
    # -- chœur en abside --------------------------------------------------------------------------------------------
    CZ, R = ZN, NX + 1
    for x in range(-R - 9, R + 10):
        for z in range(CZ - R - 10, CZ + 1):
            q = np.hypot(x, z - CZ)
            if q <= R + 7.4:
                b.boite((x, 1, z), (x, 11, z), MUR if q > R + 5.6 else "air")
                b.poser(x, 12, z, TOIT)
            if q <= R + .4:
                b.boite((x, 1, z), (x, HN, z), MUR if q > R - 1.4 else "air")
    for k in range(7):
        a = np.pi * (k + .5) / 7
        for rr, y0, h, lg in ((R, 16, 14, 2.1), (R + 7, 3, 7, 2.4)):
            for s in np.arange(-lg, lg + .01, .25):
                hh = profil_arc(9, h, "brise")[int(np.clip((s / lg + 1) * 4.5, 0, 8))]
                for q in np.arange(rr - 1.8, rr + .8, .25):
                    x, z = round(np.cos(a) * q - np.sin(a) * s), round(CZ - np.sin(a) * q - np.cos(a) * s)
                    b.boite((x, y0, z), (x, y0 + hh - 1, z), VITRAIL[(k + int(abs(s) * 2)) % 5], mode="plein")
    for k in range(8):
        a = np.pi * k / 7
        c, s = np.cos(a), -np.sin(a)
        for q in np.arange(R, R + 11, .5):
            x, z = round(c * q), round(CZ + s * q)
            v = (q - R) / 8
            if q <= R + 8.5:
                y = round(29 - 9 * v ** 1.6)
                b.boite((x, y - 1, z), (x, y, z), MUR)
            if q > R + 7:
                b.boite((x, 1, z), (x, 21 if q < R + 9 else 13, z), MUR)
        pinacle(b, round(c * (R + 8)), 22, round(CZ + s * (R + 8)), 8)
    # -- toits ------------------------------------------------------------------------------------------------------
    faite = toit(b, -NX - 1, ZN, NX + 1, ZF, HN + 2, TOIT, "z", 1.7, escalier="deepslate_tile_stairs", pignon=MUR, faitage="deepslate_tile_wall")
    toit(b, -TX, TZ0, TX, TZ1, HN + 2, TOIT, "x", 1.6, escalier="deepslate_tile_stairs", pignon=MUR, faitage="deepslate_tile_wall")
    for j in range(17):                               # croupe ronde du chœur
        r = (R + 1.2) * (1 - j / 16)
        g = np.mgrid[-R - 2:R + 3, -R - 2:1].reshape(2, -1)
        m = (np.hypot(*g) <= r + .3) & (np.hypot(*g) > r - 2.2)
        b.cellules(g[0][m], np.full(m.sum(), HN + 1 + j), CZ + g[1][m], TOIT, mode="vide")
    # flèche de croisée
    zc = (TZ0 + TZ1) // 2
    b.boite((-4, HN + 10, zc - 4), (4, faite + 3, zc + 4), MUR)
    for f, m in facades(b, -4, zc - 4, 4, zc + 4, faite - 4).items():
        m.arc(2, 0, 2, 6, 0, 0, "brise", SOMBRE)
        m.arc(5, 0, 2, 6, 0, 0, "brise", SOMBRE)
        m.corniche(8, TAILLE, "diorite_stairs")
        for u in (0, 8):
            pinacle(b, *m.monde(u, 8, 0), 8)
    fleche(b, 0, faite + 4, zc, 4, 46, melange({TOIT: 3, "cracked_deepslate_tiles": 1}, 4), 8, 1.05, ["gold_block", "lightning_rod"])
    for j in range(4, 40, 6):
        r = round(4 * (1 - j / 46) ** 1.05) + 1
        for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r)):
            b.poser(dx, faite + 4 + j, zc + dz, TAILLE, si_vide=True)

    # -- façade occidentale : deux tours, trois portails, rose ---------------------------------------------------------
    T0, T1 = ZF - 5, ZF + 6
    HT = 62
    for cote in (1, -1):
        x0, x1 = sorted((cote * 7, cote * 18))
        murs(b, x0, T0, x1, T1, 1, HT, MUR, 2)
        for y in (17, 35, 48):
            b.boite((x0 + 2, y, T0 + 2), (x1 - 2, y, T1 - 2), "spruce_planks")
        for f, m in facades(b, x0, T0, x1, T1, 1).items():
            for u in (0, 10):
                m.contrefort(u, HT - 2, MUR, 2, 3, 4, "sandstone_stairs")
            for v in (17, 35, HT):
                m.corniche(v, TAILLE, "diorite_stairs", debord=0)
            # étage des cloches : baies jumelles très hautes
            for u in (3, 7):
                m.arc(u, 38, 2, 18, -1, 0, "brise", "air", TAILLE, 0)
                for k in range(39, 53, 2):
                    m.boite(u, k - 1, -1, u + 1, k - 1, -1, "deepslate_tile_stairs[facing=int,half=top]")
            if f != ("west" if cote > 0 else "east"):
                vitrail(m, 4, 20, 4, 12, 1)
            m.boite(2, 33, 1, 9, 33, 1, "sandstone_wall")
            for u in range(1, 11):
                m.poser(u, HT + 1, 1, "sandstone_wall")
        cx = (x0 + x1) / 2
        cx, cz = int(np.floor(cx)), (T0 + T1) // 2
        b.boite((x0, HT, T0), (x1, HT + 1, T1), MUR)
        fleche(b, cx, HT + 2, cz, 5, 34, melange({TOIT: 3, "cracked_deepslate_tiles": 1}, 4), 8, 1.1, ["gold_block", "lightning_rod"])
        for px in (x0, x1):
            for pz in (T0, T1):
                pinacle(b, px, HT + 2, pz, 13)
    # corps central
    b.boite((-7, 1, T1 - 3), (7, 40, T1 - 1), MUR)
    f = Mur(b, (-18, 1, T1), "south", 37)
    c = Mur(b, (-6, 1, T1 - 1), "south", 13)
    c.rosace(6, 23, 6, VITRAIL, TAILLE, 0, 8)
    c.boite(0, 16, 0, 0, 30, 0, MUR)
    for i in range(-6, 7):
        for j in range(-6, 7):
            if np.hypot(i, j) <= 6.4:
                b.vide((i, 24 + j, T1 - 3), (i, 24 + j, T1 - 2))
    for i in range(-8, 9):
        for j in range(-8, 9):
            if 6.7 < np.hypot(i, j) < 7.7 and abs(6 + i - 6) <= 6:
                c.poser(6 + i, 23 + j, 1, TAILLE)
    # galerie des rois puis pignon
    for u in range(0, 13):
        c.poser(u, 32, 1, TAILLE)
        c.poser(u, 37, 1, TAILLE)
        if u % 2 == 0:
            c.boite(u, 33, 1, u, 36, 1, "diorite_wall")
        else:
            c.poser(u, 33, 0, "chiseled_sandstone")
            c.boite(u, 34, 0, u, 35, 0, SOMBRE)
            c.poser(u, 36, 1, "diorite_stairs[facing=int,half=top]")
    for j in range(8):
        c.boite(j, 40 + j, -1, 12 - j, 40 + j, 0, MUR)
        for u, k in ((j, "dr"), (12 - j, "g")):
            c.poser(u, 40 + j, 1, f"diorite_stairs[facing={k}]")
    pinacle(b, 0, 48, T1 - 1, 7)
    # portails en ébrasement : cinq voussures emboîtées
    for centre, l, h, prof in ((18, 7, 13, 4), (5, 5, 11, 3), (31, 5, 11, 3)):
        for k in range(prof):
            ll, hh = l + 2 * (prof - 1 - k), h + (prof - 1 - k)
            pr = profil_arc(ll, hh, "brise")
            mat = (TAILLE, "cut_sandstone", TAILLE, MUR)[k % 4]
            for i in range(-1, ll + 1):
                g = pr[i] if 0 <= i < ll else 0
                voisin = max(pr[i - 1] if 0 < i <= ll else 0, pr[i + 1] if -1 <= i < ll - 1 else 0)
                u = centre - ll // 2 + i
                f.boite(u, 0, 2 - k, u, max(g, voisin), 2 - k, mat)
                if g:
                    f.boite(u, 0, 2 - k, u, g - 1, 2 - k, "air")
        pr = profil_arc(l, h, "brise")
        for i in range(l):
            u = centre - l // 2 + i
            fond = 2 - prof
            f.boite(u, 6, fond, u, pr[i] - 1, fond, "chiseled_sandstone" if (i + pr[i]) % 2 else TAILLE)
            f.boite(u, 0, fond, u, 4, fond, "air")
            f.boite(u, 5, fond, u, 5, fond, "dark_oak_planks")
            for d in range(fond - 5, fond):
                f.boite(u, 0, d, u, 5, d, "air")
        for q, ch in ((centre - 1, "right"), (centre, "left")):
            f.poser(q, 0, fond, f"dark_oak_door[facing=int,half=lower,hinge={ch}]")
            f.poser(q, 1, fond, f"dark_oak_door[facing=int,half=upper,hinge={ch}]")
            f.boite(q, 2, fond, q, 4, fond, "dark_oak_planks")
        for i in range(l):
            q = centre - l // 2 + i
            if q not in (centre - 1, centre):
                f.boite(q, 0, fond, q, 4, fond, "dark_oak_planks" if abs(q - centre + .5) < 2 else TAILLE)

    # -- intérieur --------------------------------------------------------------------------------------------------
    b.vide((-NX + 1, 1, TZ0 + 2), (NX - 1, HN - 1, TZ1 - 2))
    for cote in (1, -1):                              # croisée ouverte sur les bras du transept
        for i, h in enumerate(profil_arc(TZ1 - TZ0 - 3, 29, "brise")):
            b.vide((cote * NX, 1, TZ0 + 2 + i), (cote * (NX + 1), h, TZ0 + 2 + i))
    for x in range(-NX + 1, NX):                       # passage vers le chœur et la façade
        h = profil_arc(2 * NX - 1, 30, "brise")[x + NX - 1]
        b.vide((x, 1, ZN), (x, h, ZN + 1))
        b.vide((x, 1, ZF - 1), (x, 14, ZF + 2))
    b.boite((-NX + 1, 0, ZN - 6), (NX - 1, 0, ZF + 4), lambda c: np.where((c.x + c.z) % 2 == 0, "polished_diorite", "polished_deepslate").astype(object))
    b.boite((-1, 1, ZN + 2), (1, 1, ZF - 1), "red_carpet")
    # voûtes d'ogives
    for t in range(travees):
        z0 = ZN + 1 + t * pas
        for x in range(-NX + 1, NX):
            for k in range(pas):
                s, q = x / NX, (k - (pas - 1) / 2) / (pas / 2)
                y = HN - 1 - round(6 * (1 - np.sqrt(max(1 - s * s, 0))))
                y = min(HN - 1, max(y, HN - 1 - round(5 * (1 - np.sqrt(max(1 - s * s, 0))) * (.35 + .65 * abs(q)) + .2)))
                nerf = abs(abs(s) - abs(q)) < .13 or k == 0
                b.poser(x, y, z0 + k, TAILLE if nerf else "smooth_sandstone")
        for cote in (1, -1):
            b.boite((cote * (NX - 1), 1, z0), (cote * (NX - 1), HN - 5, z0), TAILLE)
            b.poser(cote * (NX - 1), 1, z0, "chiseled_sandstone")
            b.poser(cote * (NX - 2), 9, z0, "diorite_stairs[facing=%s,half=top]" % ("east" if cote > 0 else "west"))
            b.poser(cote * (NX - 2), 10, z0, "lantern")
        if t % 2:
            z = z0 + 3
            som = next(y for y in range(HN, 0, -1) if b.nom_en(0, y, z) not in ("air",) and y < HN)
            b.boite((0, 17, z), (0, som - 1, z), "chain")
            b.boite((-1, 16, z - 1), (1, 16, z + 1), "dark_oak_fence")
            b.poser(0, 16, z, "dark_oak_planks")
            for dx, dz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                b.poser(dx, 17, z + dz, "lantern")
        if 0 < t < travees and not TZ0 - 3 < z0 < TZ1 + 2:
            for cote in (1, -1):
                for z in (z0 + 1, z0 + 4):
                    b.boite((cote * 2, 1, z), (cote * 5, 1, z), "dark_oak_stairs[facing=south]")
    # maître-autel
    b.boite((-5, 1, ZN - 5), (5, 1, ZN + 1), TAILLE)
    b.boite((-4, 1, ZN + 2), (4, 1, ZN + 2), "polished_diorite_stairs[facing=north]")
    b.boite((-2, 2, ZN - 3), (2, 2, ZN - 3), "chiseled_quartz_block")
    b.poser(-2, 3, ZN - 3, "lantern")
    b.poser(2, 3, ZN - 3, "lantern")
    b.boite((0, 2, ZN - 5), (0, 6, ZN - 5), "gold_block")
    b.boite((-1, 5, ZN - 5), (1, 5, ZN - 5), "gold_block")

    # -- usure : plus forte au pied ------------------------------------------------------------------------------------
    user(b, {MUR: ["sandstone", "cut_sandstone", "sandstone"]}, .10, graine=3, bas=1, portee=30)
    user(b, {TAILLE: ["diorite"]}, .06, graine=5, bas=1)
    b.o[1] += 3                                       # le socle de trois marches passe au-dessus du sol
    return finir(b)
