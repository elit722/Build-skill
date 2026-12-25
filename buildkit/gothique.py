"""Kit gothique : modules à répéter pour composer un très grand édifice. Chaque module est un petit Build tourné vers le sud (+z = dehors),
centré en x, posé en y = 0. On le colle avec coller(tour=), à un angle quelconque avec coller_angle, ou enroulé autour d'un axe avec enrouler.

PIERRE et TAILLE (moulures) sont des blocs provisoires : la patine finale les remplace par des gammes (voir peindre)."""
import numpy as np

from .bruit import blanc
from .build import DROITE, FACES, OPPOSE, Build, tourner
from .patine import nuancer

PIERRE, TAILLE, TOIT, FAITE, LUEUR = "stone_bricks", "polished_diorite", "oxidized_cut_copper", "gold_block", "ochre_froglight"
VITRAIL = ["blue", "purple", "magenta", "red", "orange", "yellow", "light_blue"]


# -- pose par masques ---------------------------------------------------------------------------------------------------

def _plan(b):
    return np.meshgrid(np.arange(b.dim[0]) + b.o[0], np.arange(b.dim[1]) + b.o[1], indexing="ij")


def _mettre(b, m, z0, z1, bloc):
    """Pose bloc là où m(x, y) est vrai, sur l'épaisseur z0..z1. bloc : nom ou tableau d'indices."""
    for z in range(min(z0, z1), max(z0, z1) + 1):
        b.a[:, :, z - b.o[2]][m] = b.id(bloc) if isinstance(bloc, str) else bloc[m]


def ogive(x, y, r, y0, ys):
    """Distance signée à une baie en arc brisé : demi-largeur r, seuil y0, naissance de l'arc ys."""
    a = np.abs(x)
    return np.maximum(np.where(y > ys, np.hypot(a + r, y - ys) - 2 * r, a - r), y0 - y)


def haut_ogive(r, ys):
    return ys + r * 3 ** .5


def baie(b, x0, y0, r, ys, z=0, vitre=True, retrait=1, abat_sons=False, graine=0, archivoltes=1, gable=0):
    """Fenêtre à remplages : ébrasement, meneaux, rosace, vitrail éclairé par derrière, archivolte et gâble."""
    X, Y = _plan(b)
    X = X - x0
    d = ogive(X, Y, r, y0, ys)
    for i in range(archivoltes, 0, -1):
        _mettre(b, (d > .3) & (d <= .3 + i * 1.05) & (Y >= y0), z - (archivoltes - i), z + (1 if i == archivoltes else 0), TAILLE if i % 2 else PIERRE)
    v = d <= .3
    _mettre(b, v, z - 3, z + 1, "air")
    if abat_sons:
        _mettre(b, v & (Y % 2 == 0), z - 2, z - 2, "dark_oak_slab[type=top]")
        _mettre(b, v & (Y % 2 == 1), z - 1, z - 1, "dark_oak_stairs[facing=north,half=top]")
        _mettre(b, v, z - 3, z - 3, "black_concrete")
    elif vitre:
        t = (Y - y0) / max(haut_ogive(r, ys) - y0, 1)
        q = 5.5 * t + 1.1 * np.abs(np.sin(X * 1.7 + Y * .6)) + 1.2 * (blanc(X, Y, 0, graine) - .5) + graine % 3
        ids = np.array([b.id(f"{c}_stained_glass") for c in VITRAIL], np.uint16)[q.astype(int) % len(VITRAIL)]
        _mettre(b, v, z - 2, z - 2, ids)
        _mettre(b, v & (blanc(X, Y, 3, graine) < .16), z - 3, z - 3, LUEUR)
    # meneaux et rosace
    if r >= 1.5:
        n = 2 if r < 3 else 3
        colonnes = np.zeros(X.shape, bool)
        for k in range(1, n):
            colonnes |= np.abs(X - (-r + 2 * r * k / n)) < .5 if n % 2 == 0 or r >= 3 else X == 0
        _mettre(b, colonnes & v & (Y <= ys - (.2 * r)), z - retrait, z - retrait, "stone_brick_wall")
        if r >= 2:
            rr, yc = r * .58, ys + r * .42
            e = np.hypot(X, Y - yc)
            _mettre(b, v & (np.abs(e - rr) < .55), z - retrait, z - retrait, TAILLE)
            _mettre(b, v & (Y > ys - .3 * r) & (Y < yc) & (e > rr) & (np.abs(np.abs(X) - r * .5 - (ys - Y) * .1) < .5), z - retrait, z - retrait, TAILLE)
    # seuil en glacis
    _mettre(b, (np.abs(X) <= r + 1) & (Y == y0 - 1), z, z + 1, TAILLE)
    if gable:
        s = haut_ogive(r, ys) + gable
        g = np.abs(X) * 1.75 + Y - s                               # rampants
        _mettre(b, (g <= 0) & (g > -2.2) & (Y >= ys - 1), z + 1, z + 1, TAILLE)
        _mettre(b, (g <= -2.2) & (d > 1.4) & (Y >= ys - 1), z + 1, z + 1, PIERRE)
        _mettre(b, (np.hypot(X, Y - s + gable * .95) < 1.2) & (d > 1.4), z + 1, z + 1, "black_concrete")
        for y in range(int(ys), int(s), 3):
            for c in (-1, 1):
                b.poser(x0 + c * round((s - y) / 1.75 + .6), y, z + 1, "polished_diorite_stairs[facing=%s,half=top]" % ("west" if c > 0 else "east"))
        fleuron(b, x0, int(s), z + 1)


def fleuron(b, x, y, z, haut=1):
    b.boite((x, y, z), (x, y + haut, z), TAILLE)
    for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
        b.poser(x + dx, y + haut, z + dz, f"polished_diorite_stairs[facing={f},half=top]", si_vide=True)
    b.poser(x, y + haut + 1, z, "stone_brick_wall")
    b.poser(x, y + haut + 2, z, "lightning_rod")


def pinacle(b, x, y, z, h=10, r=1):
    """Pinacle : dé à gâbles, flèche à crochets, fleuron. r : demi-largeur du dé."""
    d = max(3, int(h * .32))
    b.boite((x - r, y, z - r), (x + r, y + d, z + r), PIERRE)
    for dx, dz, f in ((0, 1, "south"), (0, -1, "north"), (1, 0, "east"), (-1, 0, "west")):
        b.boite((x + dx * r, y + 1, z + dz * r), (x + dx * r, y + d - 1, z + dz * r), "air")
        b.poser(x + dx * r, y + d - 1, z + dz * r, f"stone_brick_stairs[facing={OPPOSE[f]},half=top]")
        b.boite((x, y, z), (x, y + d, z), TAILLE)
        for k in range(-r - 1, r + 2):                                # corniche
            p = (x + dx * (r + 1) + (k if dz else 0), y + d, z + dz * (r + 1) + (k if dx else 0))
            b.poser(*p, f"polished_diorite_stairs[facing={OPPOSE[f]},half=top]")
        b.poser(x + dx * (r + 1), y + d + 1, z + dz * (r + 1), f"polished_diorite_stairs[facing={OPPOSE[f]}]")
    f0 = y + d + 1
    n = h - d
    for i in range(n):
        q = r * (1 - i / n) + .2
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= q * 1.5 and max(abs(dx), abs(dz)) <= q:
                    b.poser(x + dx, f0 + i, z + dz, TAILLE if dx and dz else PIERRE)
        b.poser(x, f0 + i, z, PIERRE)
        if i % 4 == 1 and i < n - 2:
            e = int(q) + 1
            for dx, dz, f in ((0, 1, "south"), (0, -1, "north"), (1, 0, "east"), (-1, 0, "west")):
                b.poser(x + dx * e, f0 + i, z + dz * e, f"polished_diorite_stairs[facing={OPPOSE[f]},half=top]", si_vide=True)
    fleuron(b, x, f0 + n - 1, z, 0)


def _corniche(b, x0, x1, y, z, garde=True, modillons=True):
    """Corniche à modillons et garde-corps ajouré, le long de x."""
    for x in range(x0, x1 + 1):
        if modillons:
            b.poser(x, y - 1, z + 1, "polished_diorite_stairs[facing=north,half=top]" if x % 2 else "stone_brick_wall")
        b.poser(x, y, z + 1, TAILLE)
        b.poser(x, y, z + 2, "polished_diorite_slab[type=top]")
        b.poser(x, y, z, TAILLE)
        if garde:
            b.poser(x, y + 1, z + 1, TAILLE if x % 4 == 0 else "stone_brick_wall")
            b.poser(x, y + 2, z + 1, "polished_diorite_slab[type=bottom]" if x % 4 else TAILLE)
            if x % 4 == 0:
                b.poser(x, y + 3, z + 1, "stone_brick_wall")


def travee(L=11, H=40, r=3, seuil=12, naissance=26, arcature=True, gable=0, garde=True, epais=3, graine=0):
    """Travée de mur : soubassement, arcature aveugle, grande baie, corniche. Les contreforts couvrent ses bords."""
    k = L // 2
    b = Build("travee", (-k, k), (0, H + 14), (-epais - 1, 4))
    X, Y = _plan(b)
    _mettre(b, Y <= H, -epais + 1, 0, PIERRE)
    _mettre(b, Y <= 2, 1, 1, PIERRE)
    for x in range(-k, k + 1):
        b.poser(x, 3, 1, "polished_diorite_stairs[facing=north]")
    if arcature and seuil >= 7:
        h = min(8, seuil - 3)
        for c in range(-k + 2, k, 3):
            m = (np.abs(X - c) < 1.1) & (Y >= 4) & (Y < h) | (X == c) & (Y == h)
            _mettre(b, m, 0, 0, "air")
        _mettre(b, ((X + k) % 3 == 0) & (Y >= 4) & (Y < h), 1, 1, "stone_brick_wall")
        _mettre(b, (Y == h + 1), 1, 1, TAILLE)
        for x in range(-k, k + 1):
            b.poser(x, h, 1, f"polished_diorite_stairs[facing={'east' if (x + k) % 3 == 1 else 'west'},half=top]" if (x + k) % 3 else TAILLE)
    baie(b, 0, seuil, r, naissance, 0, graine=graine, archivoltes=2 if L >= 9 else 1, gable=gable)
    _corniche(b, -k, k, H, 0, garde)
    for x in range(-k + 1, k, 4):                                     # gargouilles
        if abs(x) == k - 1:
            b.poser(x, H, 3, "stone_brick_wall")
            b.poser(x, H, 4, "stone_brick_wall")
    return b


def contrefort(H=30, prof=5, larg=3, portee=10, H_haut=44, pinacle_h=14, volees=2):
    """Contrefort à ressauts, pinacle, et arcs-boutants qui montent vers le haut vaisseau (en z négatif, à `portee` du mur bas)."""
    k = larg // 2
    b = Build("contrefort", (-k - 2, k + 2), (0, H + pinacle_h + 12 + H_haut - H), (-portee - 2, prof + 2))
    for i, (h, p) in enumerate(((H * .34, prof), (H * .68, prof - 1), (H, prof - 2))):
        h = int(h)
        b.boite((-k, 0, 0), (k, h, p), PIERRE)
        for q in range(-k, k + 1):
            b.poser(q, h + 1, p, "polished_diorite_stairs[facing=north]")
            b.poser(q, h, p + 1, "polished_diorite_stairs[facing=north,half=top]")
        if i < 2:
            b.boite((0, h - 6, p), (0, h - 2, p), "air")                  # niche et statue
            b.poser(0, h - 6, p, "stone_brick_wall")
            b.poser(0, h - 5, p, TAILLE)
            b.poser(0, h - 4, p, "stone_brick_wall")
            b.poser(0, h - 2, p, "stone_brick_stairs[facing=north,half=top]")
    b.boite((-k, 0, 0), (k, H + 3, prof - 3), PIERRE)
    b.boite((-k, H, -1), (k, H + 3, prof - 2), PIERRE)
    for v in range(volees):
        y0, y1 = H + 1 - v * 9, H_haut - 4 - v * 10
        for i in range(portee + 1):
            t = i / portee
            haut = y0 + (y1 - y0) * t
            arc = haut - 2.2 - 6.5 * (1 - np.sqrt(max(1 - (1 - t) ** 2, 0))) * (y1 > y0)
            for y in range(int(np.floor(arc)), int(np.floor(haut)) + 1):
                b.poser(0, y, -i, TAILLE if y >= int(haut) else PIERRE)
            b.poser(0, int(haut) + 1, -i, "polished_diorite_stairs[facing=north]" if i % 2 else "polished_diorite_slab[type=bottom]")
            if i % 3 == 1:
                b.poser(0, int(np.floor(arc)) - 1, -i, "polished_diorite_slab[type=top]")
    pinacle(b, 0, H + 4, (prof - 3) // 2, pinacle_h, 1)
    return b


def rosace(b, x0, y0, R, z=0, petales=None, graine=0):
    """Rose rayonnante : moulure, pétales de pierre, vitrail en anneaux de couleur."""
    X, Y = _plan(b)
    X, Y, petales = X - x0, Y - y0, petales or (8 if R < 8 else 12)
    q, a = np.hypot(X, Y), np.arctan2(Y, X)
    for i, (e, dz) in enumerate(((3.2, 1), (2.1, 0), (1.05, -1))):
        _mettre(b, (q <= R + e) & (q > R), z + dz, z + dz, TAILLE if i != 1 else PIERRE)
    v = q <= R
    _mettre(b, v, z - 3, z + 1, "air")
    k = (q / R * 5.2 + .9 * np.cos(a * petales)).astype(int) + graine
    _mettre(b, v, z - 2, z - 2, np.array([b.id(f"{c}_stained_glass") for c in VITRAIL], np.uint16)[k % len(VITRAIL)])
    _mettre(b, v & (blanc(X, Y, 5, graine) < .2), z - 3, z - 3, LUEUR)
    rayons = np.abs(np.sin(a * petales / 2)) * q * 2 / petales < .45
    _mettre(b, v & rayons & (q > R * .3), z - 1, z - 1, "stone_brick_wall")
    _mettre(b, v & ((np.abs(q - R * .3) < .5) | (np.abs(q - R * .68) < .5)), z - 1, z - 1, TAILLE)
    _mettre(b, q < 1, z - 1, z - 1, FAITE)


def portail(b, x0, r=4, ys=9, z=0, voussures=5, gable=9):
    """Portail profond : voussures en retrait successif, trumeau, tympan, gâble."""
    X, Y = _plan(b)
    X = X - x0
    e = r + voussures
    s = haut_ogive(e, ys) + gable * .4
    g = np.abs(X) * 1.35 + Y - s
    _mettre(b, (g <= 0) & (np.abs(X) <= e + 1), z, z + voussures, PIERRE)
    _mettre(b, (g <= 0) & (g > -2) & (Y >= ys), z + voussures, z + voussures + 1, TAILLE)
    d = ogive(X, Y, r, 0, ys)
    for i in range(voussures + 1):
        _mettre(b, d <= i * 1.02 + .3, z + i, z + i + (i == voussures), "air")
        _mettre(b, (d > i * 1.02 - .72) & (d <= i * 1.02 + .3) & (Y > 0), z + i - 1, z + i - 1, TAILLE if i % 2 else PIERRE)
        if i % 2 == 0 and i:
            _mettre(b, (np.abs(np.abs(X) - r - i) < .5) & (Y >= 1) & (Y < ys), z + i, z + i, "stone_brick_wall")
    _mettre(b, d <= .3, z - 3, z, "air")
    _mettre(b, d <= .3, z - 2, z - 2, "dark_oak_planks")
    _mettre(b, (d <= .3) & (X % 2 == 0), z - 2, z - 2, "stripped_dark_oak_log[axis=y]")
    _mettre(b, (d <= .3) & (Y > ys - 1), z - 2, z - 1, TAILLE)
    _mettre(b, (d <= -1) & (Y > ys) & ((X + Y) % 2 == 0), z - 1, z - 1, PIERRE)
    _mettre(b, (X == 0) & (Y <= ys), z - 1, z - 1, TAILLE)
    for c in (-1, 1):
        b.poser(x0 + c, 4, z - 1, "lantern[hanging=true]")
        b.poser(x0 + c, 5, z - 1, TAILLE)
    fleuron(b, x0, int(s), z + voussures)


def facade(L=19, H=46, R=6, portail_r=4, pignon_h=20, epais=3, graine=0):
    """Façade entre deux massifs : portail, galerie de statues, rose, pignon ajouré."""
    k = L // 2
    b = Build("facade", (-k, k), (0, H + pignon_h + 8), (-epais - 1, 8))
    X, Y = _plan(b)
    _mettre(b, Y <= H, -epais + 1, 0, PIERRE)
    p = np.abs(X) * pignon_h / (k + .5) + Y - H - pignon_h
    _mettre(b, (Y > H) & (p <= 0), -epais + 1, 0, PIERRE)
    _mettre(b, (Y > H) & (p <= 0) & (p > -2.6), 0, 1, TAILLE)
    portail(b, 0, portail_r, 8, 0, 4 if k > 8 else 3)
    yg = int(haut_ogive(portail_r + 4, 8) + 5)                          # galerie
    yg = min(yg, H - 2 * R - 10)
    for y in (yg, yg + 6):
        for x in range(-k, k + 1):
            b.poser(x, y, 1, TAILLE)
            b.poser(x, y, 2, "polished_diorite_slab[type=top]")
    m = (Y > yg) & (Y < yg + 6) & (X % 3 != 0)
    _mettre(b, m & (Y < yg + 5), 0, 0, "air")
    _mettre(b, (Y > yg) & (Y < yg + 6) & (X % 3 == 0), 1, 1, "stone_brick_wall")
    _mettre(b, (Y > yg) & (Y < yg + 4) & (X % 3 == 1), 0, 0, "stone_brick_wall")
    _mettre(b, (Y == yg + 3) & (X % 3 == 1), 0, 0, TAILLE)
    rosace(b, 0, yg + 6 + R + 4, R, 0, graine=graine)
    _corniche(b, -k, k, H, 0)
    baie(b, 0, H + 4, 1.5, H + pignon_h * .38, 0, graine=graine + 1)
    fleuron(b, 0, H + pignon_h, 0, 2)
    return b


def face_tour(L=21, etages=((0, 24, 2.5, False), (24, 50, 2.5, False), (50, 84, 2.5, True)), coin=5, graine=0):
    """Une face de tour carrée, sans les angles. etages : (bas, haut, demi-largeur des baies, abat-sons)."""
    k, H = L // 2, etages[-1][1]
    b = Build("face", (-k, k), (0, H + 6), (-3, 4))
    X, Y = _plan(b)
    _mettre(b, Y <= H, -2, 0, PIERRE)
    c = (L - 2 * coin) / 4
    for n, (y0, y1, r, sons) in enumerate(etages):
        h = y1 - y0
        for x in (-round(c), round(c)):
            baie(b, x, y0 + max(5, int(h * .22)), r - .5, y0 + int(h * .62), 0, abat_sons=sons, graine=graine + n + x, archivoltes=1, gable=3 if h > 24 else 0)
        for x in range(-k, k + 1):                                    # bandeau et arcature sous chaque étage
            b.poser(x, y1, 1, TAILLE)
            b.poser(x, y1 - 1, 1, "polished_diorite_stairs[facing=north,half=top]")
            b.poser(x, y1 + 1, 1, "polished_diorite_stairs[facing=north]") if n < len(etages) - 1 else None
            if x % 2:
                b.boite((x, y1 - 5, 0), (x, y1 - 3, 0), "air")
        _mettre(b, (Y == y0 + 3) & (n > 0), 1, 1, "polished_diorite_slab[type=bottom]")
        _mettre(b, (X == 0) & (Y > y0 + 2) & (Y < y1 - 1), 1, 1, PIERRE)
    _corniche(b, -k, k, H, 0)
    return b


def fleche(h=56, r=9, lucarnes=True, bagues=3):
    """Flèche octogonale à arêtes et crochets, lucarnes à la base, bagues ajourées."""
    b = Build("fleche", (-r - 4, r + 4), (0, h + 8), (-r - 4, r + 4))
    x, z = np.meshgrid(np.arange(b.dim[0]) + b.o[0], np.arange(b.dim[2]) + b.o[2], indexing="ij")
    ax, az = np.abs(x), np.abs(z)
    o = np.maximum(np.maximum(ax, az), (ax + az) * .7071)
    for y in range(h):
        t = y / h
        q = r * (1 - t) ** 1.06 + .35
        c = b.a[:, y]
        c[(o <= q) & (o > q - 2.2)] = b.id(TOIT)
        bord = (o <= q) & (o > q - 1.1)
        c[bord & (np.abs(ax - az * 2.414) < 1.1 + .2 * (q < 4)) | bord & (np.abs(az - ax * 2.414) < 1.1 + .2 * (q < 4))] = b.id(TAILLE)
        if y % 5 == 3 and q > 1.6:                                      # crochets
            for i in range(8):
                g = np.pi / 8 + i * np.pi / 4
                X, Z = round(np.cos(g) * (q / np.cos(np.pi / 8) + .9)), round(np.sin(g) * (q / np.cos(np.pi / 8) + .9))
                b.poser(X, y, Z, "polished_diorite_slab[type=bottom]", si_vide=True)
        for n in range(1, bagues + 1):
            if y == int(h * n / (bagues + 1.4)):
                c[(o <= q + 1.2) & (o > q - 1)] = b.id(TAILLE)
                b.a[:, y + 1][(o <= q + 1.2) & (o > q + .2)] = b.id("stone_brick_wall")
    if lucarnes:
        for k in range(4):
            l = Build("lucarne", (-3, 3), (0, 16), (-3, 5))
            X, Y = _plan(l)
            _mettre(l, (np.abs(X) <= 2) & (Y <= 8), 0, 3, PIERRE)
            _mettre(l, (np.abs(X) * 1.9 + Y <= 14) & (Y > 8), 0, 3, TOIT)
            _mettre(l, (np.abs(X) * 1.9 + Y <= 14) & (np.abs(X) * 1.9 + Y > 12) & (Y > 7), 3, 4, TAILLE)
            _mettre(l, (np.abs(X) <= 1) & (Y >= 2) & (Y <= 7) | (X == 0) & (Y == 8), 3, 3, "air")
            _mettre(l, (np.abs(X) <= 1) & (Y >= 2) & (Y <= 7) | (X == 0) & (Y == 8), 2, 2, "yellow_stained_glass")
            _mettre(l, (X == 0) & (Y >= 2) & (Y <= 7), 1, 1, LUEUR)
            fleuron(l, 0, 13, 4)
            d = r - 3
            b.coller(l, *((0, 0, d), (-d, 0, 0), (0, 0, -d), (d, 0, 0))[k], tour=k)
    b.boite((0, h - 3, 0), (0, h + 1, 0), TAILLE)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.poser(d[0], h - 1, d[1], FAITE)
    b.poser(0, h + 2, 0, FAITE)
    b.poser(0, h + 3, 0, "stone_brick_wall")
    b.poser(0, h + 4, 0, "lightning_rod")
    return b


def tour_carree(L=21, etages=((0, 24, 2.5, False), (24, 50, 2.5, False), (50, 84, 2.5, True)), h_fleche=56, coin=5, graine=0):
    """Tour de façade complète : quatre faces, contreforts d'angle à ressauts et pinacles, flèche."""
    k, H = L // 2, etages[-1][1]
    b = Build("tour", (-k - 6, k + 6), (0, H + h_fleche + 12), (-k - 6, k + 6))
    f = face_tour(L, etages, coin, graine)
    for t in range(4):
        b.coller(f, *((0, 0, k), (-k, 0, 0), (0, 0, -k), (k, 0, 0))[t], tour=t)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for n, (y0, y1, *_) in enumerate(etages):
                e = 4 - n                                               # saillie qui diminue d'étage en étage
                for (dx, dz) in ((1, 0), (0, 1)):                        # deux contreforts perpendiculaires par angle
                    x0, z0 = sx * (k - 3 if dz else k - 2), sz * (k - 3 if dx else k - 2)
                    x1, z1 = sx * (k + e if dx else k - 1), sz * (k + e if dz else k - 1)
                    b.boite((x0, y0, z0), (x1, y1 - 1, z1), PIERRE)
                    for u in range(3):
                        a = (x1, y1, sz * (k - 3 + u)) if dx else (sx * (k - 3 + u), y1, z1)
                        s = ("west" if sx > 0 else "east") if dx else ("north" if sz > 0 else "south")
                        b.poser(*a, f"polished_diorite_stairs[facing={s}]")
                    for y in range(y0 + 6, y1 - 3, 9):                    # niches étroites
                        a = (x1, sz * (k - 2)) if dx else (sx * (k - 2), z1)
                        b.boite((a[0], y, a[1]), (a[0], y + 3, a[1]), "air")
                        b.poser(a[0], y, a[1], "stone_brick_wall")
                        b.poser(a[0], y + 1, a[1], TAILLE)
                    if n < len(etages) - 1:
                        px, pz = sx * (k + e - 1 if dx else k - 2), sz * (k + e - 1 if dz else k - 2)
                        pinacle(b, px, y1, pz, 9, 1)
            pinacle(b, sx * (k - 1), H, sz * (k - 1), 24, 2)
    b.coller(fleche(h_fleche, k - 2), 0, H, 0)
    b.boite((-k + 2, H - 1, -k + 2), (k - 2, H - 1, k - 2), PIERRE)
    return b


def toiture(L, demi, h, lucarne=0, crete=True, decor=6):
    """Toit à deux pans raides, faîtage selon x, posé en y = 0 au-dessus des murs. demi : demi-portée. lucarne : pas des lucarnes."""
    b = Build("toiture", (0, L - 1), (0, h + 5), (-demi - 1, demi + 1))
    p = h / (demi + 1)
    for z in range(-demi - 1, demi + 2):
        a = demi + 1 - abs(z)
        y0, y1 = int(a * p), int((a + 1) * p) if z else int(a * p)
        f = "north" if z > 0 else "south"
        for y in range(max(0, y0 - 2), y1):
            if y < y1 - 1 or z == 0:
                b.boite((0, y, z), (L - 1, y, z), TOIT)
        if z:
            b.boite((0, y1 - 1, z), (L - 1, y1 - 1, z), f"oxidized_cut_copper_stairs[facing={f}]")
    i = np.argwhere(b.a != 0)                                        # losanges de tuiles claires
    x, y = i[:, 0], i[:, 1]
    if decor:
        m = (np.abs((x + y) % (2 * decor) - decor) == 0) | (np.abs((x - y) % (2 * decor) - decor) == 0)
        table = np.array([b.id(e.replace("oxidized_cut_copper", "dark_prismarine")) for e in b.etats], np.uint16)
        q = i[m]
        b.a[tuple(q.T)] = table[b.a[tuple(q.T)]]
    if crete:
        for x in range(L):
            b.poser(x, h, 0, TAILLE)
            b.poser(x, h + 1, 0, FAITE if x % 6 == 3 else "stone_brick_wall")
            if x % 6 == 3:
                b.poser(x, h + 2, 0, "lightning_rod")
    if lucarne:
        for x in range(lucarne // 2, L - 1, lucarne):
            for s in (-1, 1):
                l = Build("l", (-2, 2), (0, 9), (-5, 1))
                X, Y = _plan(l)
                _mettre(l, (np.abs(X) <= 1) & (Y <= 4), -5, 0, PIERRE)
                _mettre(l, (np.abs(X) * 1.5 + Y <= 7.5) & (Y > 4), -5, 0, TOIT)
                _mettre(l, (np.abs(X) * 1.5 + Y <= 7.5) & (np.abs(X) * 1.5 + Y > 5.8) & (Y >= 4), 1, 1, TAILLE)
                _mettre(l, (X == 0) & (Y >= 1) & (Y <= 4), 0, 0, "yellow_stained_glass")
                _mettre(l, (X == 0) & (Y >= 1) & (Y <= 4), -1, -1, LUEUR)
                l.poser(0, 8, 1, "lightning_rod")
                b.coller(l, x, int(h * .24), s * int(demi * .82), tour=0 if s > 0 else 2)
    return b


def rempart(L=12, H=18, epais=4, archeres=True):
    """Courtine : fruit à la base, archères, mâchicoulis, créneaux couverts de dalles."""
    k = L // 2
    b = Build("rempart", (-k, L - k - 1), (0, H + 5), (-epais, 4))
    b.boite((b.o[0], 0, -epais + 1), (L - k - 1, H, 0), PIERRE)
    for x in range(b.o[0], L - k):
        b.boite((x, 0, 1), (x, 3, 2), PIERRE)
        b.poser(x, 4, 1, PIERRE)
        b.poser(x, 4, 2, "stone_brick_stairs[facing=north]")
        b.poser(x, 5, 1, "stone_brick_stairs[facing=north]")
        if x % 3 == 0:                                                # consoles
            b.poser(x, H - 3, 1, "polished_diorite_stairs[facing=north,half=top]")
            b.poser(x, H - 2, 1, TAILLE)
            b.poser(x, H - 2, 2, "polished_diorite_stairs[facing=north,half=top]")
        else:
            b.poser(x, H - 2, 1, "stone_brick_stairs[facing=%s,half=top]" % ("west" if x % 3 == 2 else "east"))
        b.boite((x, H - 1, 1), (x, H - 1, 2), PIERRE)
        b.poser(x, H, 2, PIERRE)
        b.poser(x, H, 1, "smooth_stone_slab[type=bottom]")
        if x % 4 < 2:
            b.boite((x, H + 1, 2), (x, H + 2, 2), PIERRE)
            b.poser(x, H + 3, 2, "polished_diorite_slab[type=bottom]")
        else:
            b.poser(x, H + 1, 2, "stone_brick_slab[type=bottom]")
        b.poser(x, H + 1, -epais + 1, "stone_brick_wall")
        b.poser(x, 11 if H > 14 else 8, 0, TAILLE)
    if archeres:
        b.boite((0, 6, 0), (0, 9, 0), "air")
        b.boite((0, 6, -1), (0, 9, -1), "black_concrete")
        b.poser(0, H - 5, 1, "lantern[hanging=true]")
        b.poser(0, H - 4, 1, "polished_diorite_stairs[facing=north]")           # dessous plat : la lanterne y tient
    return b


# -- transformations ----------------------------------------------------------------------------------------------------

def _tourne(m, quarts):
    return np.array([0 if e == "air" else i for i, e in enumerate(m.etats)]), [[tourner(e, q) if q else e for e in m.etats] for q in range(4)]


def coller_angle(b, m, x, y, z, angle, mode="vide"):
    """Colle un module tourné d'un angle quelconque (radians ; 0 = vers le sud, pi/2 = vers l'ouest, comme les quarts de coller)."""
    c, s = np.cos(angle), np.sin(angle)
    R = int(np.ceil(np.hypot(max(abs(m.o[0]), m.o[0] + m.dim[0]), max(abs(m.o[2]), m.o[2] + m.dim[2])))) + 1
    X, Z = np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1), indexing="ij")
    u, w = np.round(X * c + Z * s).astype(int) - m.o[0], np.round(-X * s + Z * c).astype(int) - m.o[2]
    ok = (u >= 0) & (u < m.dim[0]) & (w >= 0) & (w < m.dim[2])
    q = int(np.round(angle / (np.pi / 2))) % 4
    _ecrire(b, m, X[ok] + x, y, Z[ok] + z, u[ok], w[ok], np.full(int(ok.sum()), q), mode)


def enrouler(b, m, cx, y, cz, R, debut=0., fin=2 * np.pi, n=None, mode="vide"):
    """Enroule un module répété autour d'un axe vertical : son plan z = 0 devient un cylindre de rayon R. Angles comme coller_angle."""
    L = m.dim[0]
    n = n or max(1, round((fin - debut) * R / L))
    pas = (fin - debut) / n
    E = R + m.o[2] + m.dim[2] + 1
    X, Z = np.meshgrid(np.arange(-E, E + 1), np.arange(-E, E + 1), indexing="ij")
    r, a = np.hypot(X, Z), (np.arctan2(-X, Z) - debut) % (2 * np.pi)
    w = np.round(r - R).astype(int) - m.o[2]
    ok = (a < fin - debut + 1e-6) & (w >= 0) & (w < m.dim[2])
    u = -(((a % pas) / pas - .5) * L)
    u = np.clip(np.round(u - .5 * (L % 2 == 0)).astype(int) - m.o[0], 0, L - 1)
    q = np.round((a + debut) / (np.pi / 2)).astype(int) % 4
    _ecrire(b, m, X[ok] + cx, y, Z[ok] + cz, u[ok], w[ok], q[ok], mode)


def _ecrire(b, m, x, y, z, u, w, q, mode):
    _, etats = _tourne(m, 4)
    T = np.array([[b.id(e) for e in l] for l in etats], np.uint16)
    v = m.a[u, :, w]                                                 # (cellules, hauteur)
    i, j = np.nonzero(v)
    p = np.stack([x[i] - b.o[0], j + m.o[1] + y - b.o[1], z[i] - b.o[2]])
    ok = np.all((p >= 0) & (p < np.array(b.dim)[:, None]), 0)
    b.hors += int((~ok).sum())
    i, j, p = i[ok], j[ok], p[:, ok]
    if mode == "vide":
        l = b.a[tuple(p)] == 0
        i, j, p = i[l], j[l], p[:, l]
    b.a[tuple(p)] = T[q[i], v[i, j]]


def peindre(b, bornes, zone=None, graine=0, mousse=.0):
    """Patine d'ensemble : pierre sombre et humide en bas, claire en haut ; moulures plus claires ; cuivre oxydé en nappes."""
    nuancer(b, PIERRE, ["deepslate_bricks", "tuff_bricks", "stone_bricks", "stone_bricks", "andesite", "polished_andesite", "diorite"], hauteur=.5, relief=.5, dessus=.1, bruit=.5, grain=.35, coulures=.3, biais=.12, bornes=bornes, zone=zone, graine=graine)
    nuancer(b, TAILLE, ["stone_bricks", "polished_andesite", "polished_diorite", "diorite", "calcite", "smooth_quartz"], hauteur=.45, relief=.5, dessus=.2, bruit=.35, grain=.3, coulures=.3, bornes=bornes, zone=zone, graine=graine + 1)
    nuancer(b, TOIT, ["dark_prismarine", "warped_planks", "oxidized_cut_copper", "oxidized_cut_copper", "weathered_cut_copper"], hauteur=.2, relief=.3, bruit=.7, grain=.35, coulures=.4, bornes=bornes, zone=zone, graine=graine + 2)


# -- maisons ------------------------------------------------------------------------------------------------------------

TUILE = "bricks"


# couverture des maisons : bloc plein, famille de ses escaliers et dalles, gamme de la patine
COUVERTURES = dict(tuile=("bricks", "brick", ["mangrove_planks", "bricks", "bricks", "granite", "acacia_planks"]),
                   ardoise=("deepslate_tiles", "deepslate_tile", ["polished_blackstone", "deepslate_tiles", "deepslate_bricks", "polished_deepslate", "tuff_bricks"]),
                   bardeaux=("spruce_planks", "spruce", ["dark_oak_planks", "dark_oak_planks", "spruce_planks", "mud_bricks"]),
                   cuivre=("weathered_cut_copper", "weathered_cut_copper", ["dark_prismarine", "warped_planks", "weathered_cut_copper", "exposed_cut_copper"]),
                   brun=("mud_bricks", "mud_brick", ["spruce_planks", "mud_bricks", "granite", "polished_granite"]))


def maison(l=9, p=11, etages=2, graine=0, couverture="tuile"):
    """Maison à pans de bois, pignon sur rue : rez-de-chaussée de pierre, étages en encorbellement, lucarne, cheminée, enseigne.
    couverture : clé de COUVERTURES ; une rue où tous les toits sont du même ton fait maquette."""
    rng = np.random.default_rng(graine)
    k = l // 2
    remplissage = ("calcite", "white_terracotta", "yellow_terracotta", "light_gray_terracotta", "mushroom_stem")[int(rng.integers(5))]
    volet = ("dark_oak", "spruce", "warped", "mangrove")[int(rng.integers(4))]
    H = 5 + 4 * etages
    b = Build("maison", (-k - 3, k + 3), (-5, H + k * 2 + 8), (-p - 2, 4))
    b.boite((-k, -5, -p + 1), (k, 4, 0), PIERRE)
    b.boite((-k + 1, 1, -p + 2), (k - 1, 4, -1), "air")
    b.boite((-k + 1, 0, -p + 2), (k - 1, 0, -1), "spruce_planks")
    for x in (-k, k):
        b.boite((x, 0, 0), (x, 4, 0), TAILLE)
    e = 1
    for n in range(etages):
        y0 = 5 + 4 * n
        a, z1, z0 = k + (n > 0), e + (n > 0), -p + 1
        b.boite((-a, y0, z0), (a, y0 + 3, z1), remplissage)
        b.boite((-a + 1, y0, z0 + 1), (a - 1, y0 + 3, z1 - 1), "air")
        b.boite((-a, y0, z0), (a, y0, z1), "dark_oak_planks")
        for x in range(-a, a + 1):
            b.poser(x, y0, z1, "stripped_dark_oak_log[axis=x]")
            b.poser(x, y0 - 1, z1, "dark_oak_stairs[facing=north,half=top]" if x % 2 == 0 else "air", si_vide=True)
            if (x + a) % 3 == 0 or x == a:
                b.boite((x, y0 + 1, z1), (x, y0 + 3, z1), "stripped_dark_oak_log[axis=y]")
                b.boite((x, y0 + 1, z0), (x, y0 + 3, z0), "stripped_dark_oak_log[axis=y]")
            elif (x + a) % 3 == 1 and rng.random() < .8:
                b.boite((x, y0 + 1, z1), (x, y0 + 2, z1), "glass_pane")
                b.poser(x, y0 + 1, z1 - 1, "lantern")
                b.poser(x, y0 + 1, z1 + 1, f"{volet}_trapdoor[facing=south,half=bottom,open=false]" if rng.random() < .4 else "air")
        for z in range(z0, z1 + 1):
            for s in (-1, 1):
                b.poser(s * a, y0, z, "stripped_dark_oak_log[axis=z]")
                if (z - z0) % 4 == 0 or z == z1:
                    b.boite((s * a, y0 + 1, z), (s * a, y0 + 3, z), "stripped_dark_oak_log[axis=y]")
                elif (z - z0) % 4 == 2:
                    b.boite((s * a, y0 + 1, z), (s * a, y0 + 2, z), "glass_pane")
                    b.poser(s * (a - 1), y0 + 1, z, "lantern")
    # toit : pignon côté rue
    a, y0, zf = k + (etages > 1) + 1, H, e + (etages > 1) + 1
    for x in range(-a, a + 1):
        h = (a - abs(x)) * 3 // 2
        h2 = (a - abs(x) + 1) * 3 // 2
        for z in range(-p, zf + 1):
            for y in range(max(h - 1, 0), h2):
                b.poser(x, y0 + y, z, TUILE)
            if x:
                b.poser(x, y0 + h2 - 1, z, f"brick_stairs[facing={'west' if x > 0 else 'east'}]")
        if abs(x) < a - 1:
            for z in (-p + 1, zf - 1):
                b.boite((x, y0, z), (x, y0 + max(h - 1, 0), z), remplissage if x % 3 else "stripped_dark_oak_log[axis=y]")
        b.poser(x, y0 + max(h - 1, 0), zf, "dark_oak_planks" if x else "dark_oak_log")
    s = y0 + (a + 1) * 3 // 2
    for z in range(-p, zf + 1):
        b.poser(0, s - 1, z, TUILE)
        b.poser(0, s, z, "brick_slab[type=bottom]")
    b.boite((0, y0 + 1, zf - 1), (0, y0 + 3, zf - 1), "yellow_stained_glass")
    b.poser(0, y0 + 1, zf - 2, "spruce_planks")
    b.poser(0, y0 + 2, zf - 2, "lantern")
    cx, cz = (k - 1) * (1 if rng.random() < .5 else -1), -int(rng.integers(3, p - 3))   # cheminée
    b.boite((cx, 5, cz), (cx, s + 1, cz + 1), PIERRE)
    b.poser(cx, s + 2, cz, "stone_brick_wall")
    b.poser(cx, s + 2, cz + 1, "stone_brick_slab[type=bottom]")
    # rez-de-chaussée : porte, vitrine, enseigne
    d = -1 if rng.random() < .5 else 1
    b.poser(d * 2, 1, 0, f"{volet}_door[facing=north,half=lower]")
    b.poser(d * 2, 2, 0, f"{volet}_door[facing=north,half=upper]")
    b.poser(d * 2, 3, 0, TAILLE)
    b.poser(d * 2, 0, 1, "stone_brick_stairs[facing=north]")
    b.boite((-d * 3 if k > 3 else -d * 2, 1, 0), (-d, 3, 0), "dark_oak_planks")
    b.boite((-d * 2, 2, 0), (-d, 3, 0), "glass_pane")
    b.poser(-d, 1, -1, "spruce_planks")
    b.poser(-d, 2, -1, "lantern")
    b.poser(0, 4, 1, "dark_oak_fence")
    b.poser(0, 3, 1, "lantern[hanging=true]")
    if rng.random() < .5:
        b.poser(-d * 2, 0, 1, "barrel[facing=up]")
        b.poser(-d * 2, 1, 1, "potted_fern")
    plein, piece, gamme = COUVERTURES[couverture]
    b.etats = [plein if e == TUILE else e.replace("brick_", piece + "_", 1) if e.startswith("brick_") else e for e in b.etats]
    b._i = {e: i for i, e in enumerate(b.etats)}
    nuancer(b, plein, gamme, bruit=.7, grain=.4, graine=graine)
    return b


def banniere(b, x, haut, z, face, long=12, drap="red", bord="yellow"):
    """Longue bannière de laine à queue d'aronde, pendue devant un mur quel que soit son relief ; (x, haut, z) : près du mur, à la hauteur de la hampe."""
    n, t = FACES[face], FACES[DROITE[face]]
    mur = lambda u, v: next((w for w in range(9, -10, -1) if b.lire(x + u * t[0] + w * n[0], haut - v, z + u * t[1] + w * n[1]) != "air"), -10)
    w = max(mur(u, v) for u in range(-3, 4) for v in range(-1, 3)) + 1
    if w < -8:
        return
    pose = lambda u, v, e: b.poser(x + u * t[0] + w * n[0], haut - v, z + u * t[1] + w * n[1], e, si_vide=True)
    for u in range(-4, 5):
        pose(u, 0, f"stripped_dark_oak_log[axis={'x' if t[0] else 'z'}]" if abs(u) < 4 else FAITE)
    for u in range(-3, 4):
        for v in range(1, long + abs(u) - 2):
            losange = 2 <= abs(u) + abs(v - 5) <= 2 or u == 0 and v == 5
            pose(u, v, f"{bord if abs(u) == 3 or losange or v == long + abs(u) - 3 else drap}_wool")
