"""Assets bâtis : ruines, portails, temples, ponts, obélisques. Mêmes appels que les assets naturels.

    b = asset("tour_ruinee", 60, "gres", graine=3, ruine=.6)

Chaque famille accepte ruine (0 = neuf, 1 = presque rien debout). Les styles sont dans chantier.py."""
from functools import partial

import numpy as np

from .archi import vis
from .assets import _dir, asset, famille
from .bruit import blanc, fbm
from .chantier import ACCENT, LUEUR, MUR, RUNE, TAILLE, TOIT, VERRE, Chantier, colonne, eboulis, fut_couche, habiller, ruiner
from .toile import Toile

TAU = 2 * np.pi
monument = partial(famille, tenue="sol")


def _glyphe(rng, l=3, h=5):
    """Petit signe symétrique, toujours d'un seul tenant."""
    m = np.zeros((l, h), bool)
    m[l // 2] = True
    k = (l + 1) // 2
    m[:k] |= rng.random((k, h)) < .55
    return m | m[::-1]


def _planter(b, nom, h, s, x, y, z, g=0, mode="vide", th=None, **o):
    b.coller(asset(nom, int(h), th or s["nature"], g, **o), round(x), round(y), round(z), mode=mode)


def _brasero(b, x, y, z, r=1):
    """Vasque sur pied, feu toujours allumé."""
    b.poser(x, y, z, TAILLE)
    b.poser(x, y + 1, z, "andesite_wall")
    b.poser(x, y + 2, z, LUEUR)
    for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
        b.poser(x + dx, y + 2, z + dz, f"andesite_stairs[facing={f},half=top]", si_vide=True)


@monument(.62, 2, 6)
def temple_rond(b, H, s, rng, g, ruine=.35):
    """Temple rond à coupole côtelée : emmarchement, colonnade, frise, rosace au sol, autel au cristal."""
    c = Chantier(b)
    n, q = 3 + (H > 30) + (H > 54), 1 if H < 26 else 2 if H < 64 else 3
    R = H * .52
    y0 = c.gradins(c.r, R, n)
    Rp = R - (n - 1) * 1.7
    e = c.r / Rp                                                      # dallage en étoile
    sol = (c.y == y0 - 1) & (c.r <= Rp - 1)
    c.poser(sol & (np.cos(c.a * 8) * .22 + .52 > e), TAILLE)
    c.poser(sol & (np.cos(c.a * 8 + np.pi) * .16 + .34 > e), MUR)
    c.poser(sol & (np.abs(e - .80) < .035), ACCENT)
    Rc, hc = Rp - q - 1.2, round(H * .42)
    N = max(8, 4 * round(TAU * Rc / (2 * q + 2.4 + H * .045) / 4))
    for i in range(N):
        a = TAU * (i + .5) / N
        colonne(b, np.cos(a) * Rc, y0, np.sin(a) * Rc, hc, q)
        if i % (N // 4):                                             # garde-corps entre colonnes, sauf aux quatre entrées
            for k in np.linspace(.18, .82, 9):
                u = TAU * (i - .5 + k) / N
                p = round(np.cos(u) * Rc), round(np.sin(u) * Rc)
                b.poser(p[0], y0, p[1], "andesite_wall", si_vide=True)
                b.poser(p[0], y0 + 1, p[1], "andesite_slab[type=bottom]", si_vide=True)
    y1, f = y0 + hc, 2 + (H > 30)
    anneau = (c.r <= Rc + q) & (c.r > Rc - q)
    c.poser(anneau & (c.y == y1), TAILLE)
    c.poser(anneau & (c.r <= Rc + q - .6) & c.entre(y1 + 1, y1 + f), MUR)
    tri = np.floor(c.a * N * 2 / TAU * 2) % 2 == 0
    c.poser(anneau & (c.r > Rc + q - 1.5) & c.entre(y1 + 1, y1 + f) & tri, TAILLE)
    c.poser((np.abs(c.r - Rc - q + 1.1) < .5) & (c.y == y1 + f // 2 + 1) & ~tri & (np.floor(c.a * N * 2 / TAU * 6) % 6 == 2), ACCENT)
    y2 = y1 + f + 1
    c.poser(anneau & (c.y == y2), TAILLE)
    c.corniche(c.r, Rc + q - .2, y2)
    # coupole
    Rd, hd = Rc + q - 1.2, max(4, H * .97 - y2 - H * .13)
    d = (np.hypot(c.r / Rd, (c.y - y2) / hd) - 1) * min(Rd, hd)
    cote = np.abs(((c.a * N / TAU) % 1) - .5) * TAU / N * c.r
    c.poser((c.y >= y2) & (d <= 0) & (d > -1.8), TOIT)
    c.poser((c.y >= y2) & (d <= -.8) & (d > -1.8) & (c.y % 3 == 0), TAILLE)
    c.poser((c.y >= y2) & (d <= 1.0) & (d > -1) & (cote < .75), TAILLE)
    c.poser((c.y >= y2) & (d <= -.2) & (c.r < 2.4), "air")
    y3 = int(y2 + hd)                                                # lanternon
    c.poser((c.r <= 3.3) & (c.y == y3), TAILLE)
    c.poser((np.abs(c.r - 2.5) < .6) & c.entre(y3 + 1, y3 + 3) & (np.floor(c.a * 8 / TAU + .5) % 2 == 0), "andesite_wall")
    c.poser((c.r <= .5) & (c.y == y3 + 1), LUEUR)
    for i in range(int(H * .10) + 2):
        c.poser((c.r <= 3.3 * (1 - i / (H * .10 + 2)) ** 1.4) & (c.y == y3 + 4 + i), TOIT if i else TAILLE)
    b.poser(0, y3 + 6 + int(H * .10), 0, ACCENT)
    ruiner(b, ruine, g, pas_moins=.12)
    ya = c.gradins(c.o8, H * .10 + 1, 2, y0)                         # autel et cristal
    k = H * .085 + 1
    m = np.abs(c.x) + np.abs(c.z) + np.abs(c.y - ya - k * 1.5) * .62
    c.poser(m <= k, VERRE)
    c.poser(m <= k * .5, RUNE)
    c.poser((c.r <= .5) & c.entre(ya, ya + k * .6), "andesite_wall", True)
    for i in range(4):
        a = TAU * (i + .5) / 4
        _brasero(b, round(np.cos(a) * Rc * .62), y0, round(np.sin(a) * Rc * .62))
    if ruine:
        for i in range(3):
            a = rng.uniform(0, TAU)
            fut_couche(b, np.cos(a) * R * .95, 0, np.sin(a) * R * .95, hc * rng.uniform(.3, .6), q, "xz"[i % 2], g + i)
    habiller(b, s, g, .35 * (ruine > 0) + .08)


@monument(1.25, 2, 6)
def colonnade(b, H, s, rng, g, ruine=.45):
    """Allée à portiques : deux rangs de colonnes, entablement, dallage, fûts tombés."""
    c = Chantier(b)
    q = 1 if H < 14 else 2 if H < 34 else 3
    L, W = round(H * 1.12), round(H * .42) + q
    ax, az = np.abs(c.x), np.abs(c.z)
    for i in range(3):
        c.poser((ax <= L + 2 - i) & (az <= W + q + 3 - i) & (c.y == i - 1), MUR)
        c.biais((np.maximum(ax - L, az - W - q - 1) + i == 3) & (ax <= L + 3 - i) & (az <= W + q + 4 - i) & (c.y == i - 1) & (c.y >= 0), TAILLE)
    y0 = 2
    d = np.abs(((c.x + c.z) % 8) - 4) + np.abs(((c.x - c.z) % 8) - 4)
    c.poser((ax <= L) & (az <= W + q) & (c.y == 1) & (d < 3), TAILLE)
    c.poser((ax <= L) & (az < 1) & (c.y == 1) & (c.x % 4 == 0), ACCENT)
    n = max(3, round(2 * L / (2 * q + 3 + H * .12)))
    hc = round(H * .70)
    xs = np.round(np.linspace(-L + q, L - q, n)).astype(int)
    for x in xs:
        for z in (-W, W):
            colonne(b, x, y0, z, hc, q)
    y1 = y0 + hc
    dz = np.abs(az - W)
    f = 2 + (H > 24)
    c.poser((ax <= L) & (dz <= q - .5) & (c.y == y1), TAILLE)
    c.poser((ax <= L) & (dz <= q - 1 + (q == 1)) & c.entre(y1 + 1, y1 + f), MUR)
    c.poser((ax <= L) & (dz <= q - .5) & c.entre(y1 + 1, y1 + f) & (c.x % 5 < 2), TAILLE)
    c.poser((ax <= L + 1) & (dz <= q + .5) & (c.y == y1 + f + 1), TAILLE)
    for z in (-W, W):
        for x in range(-L, L + 1):
            for k, v in ((-1, "south"), (1, "north")):
                b.poser(x, y1 + f, z + k * (q + (q > 1) * 0), f"andesite_stairs[facing={v},half=top]", si_vide=True)
                b.poser(x, y1 + f + 2, z + k * q, "andesite_wall" if x % 3 == 0 else "andesite_slab[type=bottom]", si_vide=True)
    for x in xs:                                                     # urnes d'acrotère
        for z in (-W, W):
            b.boite((x, y1 + f + 2, z), (x, y1 + f + 3, z), TAILLE)
            b.poser(x, y1 + f + 4, z, ACCENT)
    ruiner(b, ruine, g, pas_moins=.12)
    for i in range(int(2 + ruine * 5)):
        fut_couche(b, rng.uniform(-.8, .8) * L, y0 if i % 2 else 0, rng.choice([-1, 1]) * (W * .3 if i % 2 else W + q + 5), hc * rng.uniform(.25, .5), q, "xz"[int(rng.integers(2))], g + i)
    habiller(b, s, g, .4 * (ruine > 0) + .08, .15)


@monument(.36, 3, 9)
def tour_ruinee(b, H, s, rng, g, ruine=.5):
    """Tour ronde : base talutée, baies, étages de bois, vis d'escalier, échauguette, couronne à mâchicoulis et toit conique."""
    c = Chantier(b)
    R, hm = H * .15 + 2.5, H * .66
    ray = R + (H * .035 + 1) * np.exp(-np.clip(c.y, 0, None) / (H * .07 + 1))
    c.poser((c.r <= ray) & (c.r > R - 2.6) & (c.y <= hm), MUR)
    c.poser((c.r <= R) & (c.y < 0), MUR)
    pas = max(7, round(H * .15))
    niveaux = list(range(pas, int(hm) - 3, pas))
    for y in niveaux:                                                # planchers et bandeaux
        c.poser((c.r <= R - 2.2) & (c.y == y), "oak_planks")
        c.poser((c.r <= R - 2.2) & (c.y == y - 1) & (c.z % 4 == 0), "oak_log[axis=x]")
        c.poser((c.r <= R + 1.05) & (c.r > R - .5) & (c.y == y), TAILLE)
        c.biais((c.r <= R + 1.05) & (c.r > R) & (c.y == y - 1), TAILLE, haut=True)
    c.poser((c.r <= R - 2.2) & (c.y == -1), TAILLE)
    a0 = rng.uniform(0, TAU)
    porte = round(a0 / (np.pi / 2)) * np.pi / 2
    c.baie_ronde(porte, 0, 1.6 + (H > 50) * .6, 5 + (H > 50) * 2, R - 3, R + H * .035 + 2)
    for i, y in enumerate(niveaux + [int(hm) - 1]):
        for k in range(3):
            a = porte + TAU * k / 3 + i * .7 + np.pi / 3
            if i % 2 == 0:
                c.baie_ronde(a, y + 2, .6, 4, R - 3, R + 1)
            elif y + 7 < hm:
                c.baie_ronde(a, y + 2, 1.5, 5, R - 3, R + 1, "iron_bars" if k else None)
    if R > 5.5:
        vis(b, 0, 0, 0, 2.6, int(hm) - 2, "andesite_slab", TAILLE, noyau=TAILLE)
    y1 = int(hm)                                                     # couronne : corbeaux, chemin de ronde, créneaux
    dent = np.floor(c.a * round(TAU * R / 3) / TAU * 1.) % 2 == 0
    for i in range(3):
        c.poser((c.r <= R + 1 + i * .8) & (c.r > R - 1) & (c.y == y1 - 2 + i) & (dent | (i == 2)), TAILLE)
    c.poser((c.r <= R + 2.7) & (c.y == y1 + 1), TAILLE)
    c.poser((c.r <= R + 1.4) & (c.y == y1 + 1), "oak_planks")
    c.poser((c.r <= R + 2.7) & (c.r > R + 1.5) & c.entre(y1 + 2, y1 + 3), MUR)
    c.poser((c.r <= R + 2.7) & (c.r > R + 1.5) & c.entre(y1 + 4, y1 + 5) & dent, MUR)
    c.poser((c.r <= R + 2.7) & (c.r > R + 1.5) & (c.y == y1 + 6) & dent, "andesite_slab[type=bottom]")
    h = H * .97 - y1 - 6                                             # toit en retrait, égout relevé, charpente visible dedans
    t = (c.y - y1 - 5) / h
    rt = (R + 1.6) * np.clip(1 - t, 0, 1) ** 1.25
    c.poser((c.r <= R + .4) & (c.r > R - .8) & c.entre(y1 + 2, y1 + 5) & (np.floor(c.a * 8 / TAU + .5) % 2 == 0), "oak_log")
    c.poser((t >= 0) & (t <= 1) & (c.r <= rt + .4) & (c.r > rt - 1.3), TOIT)
    c.poser((t >= 0) & (t <= 1) & (c.r <= rt - 1.3) & (c.r > rt - 2.2) & (np.floor(c.a * 8 / TAU + .5) % 2 == 0), "oak_planks")
    c.poser((c.r <= .5) & c.entre(y1 + 2, H), "oak_log")
    b.poser(0, int(H) + 1, 0, ACCENT)
    # échauguette
    ae, ye, re = porte + 2.2, hm * .62, R * .46 + .8
    e = Chantier(b, np.cos(ae) * (R + re * .45), np.sin(ae) * (R + re * .45))
    he = H * .16 + 3
    dehors = c.r > R - .4
    for y in range(int(ye - re * 1.8), int(ye)):                     # cul-de-lampe
        e.poser((e.r <= re * ((y - ye + re * 1.8) / (re * 1.8)) ** .6) & (e.y == y) & dehors, TAILLE if y % 3 == 0 else MUR)
    e.poser((e.r <= re) & e.entre(ye, ye + he) & dehors, MUR)
    e.poser((e.r <= re - 1.2) & e.entre(ye + 1, ye + he - 1) & (c.r > R - 2.7), "air")
    for k in (-.9, .3, 1.5):
        e.baie_ronde(ae + k, ye + 3, .6, 4, re - 1.5, re + 1)
    e.corniche(e.r, re - .3, int(ye + he))
    ht = he * 1.25
    t = (e.y - int(ye + he) - 1) / ht
    e.poser((t >= 0) & (t <= 1) & (e.r <= (re + 1) * np.clip(1 - t, 0, 1) ** 1.2 + .3) & dehors, TOIT)
    ruiner(b, ruine, g, penche=ae + np.pi, pas_moins=.15)
    for i in range(3):
        a = porte + rng.uniform(.8, 5.4)
        eboulis(b, np.cos(a) * (R + 3), np.sin(a) * (R + 3), rng.uniform(2.5, 5) * (.6 + ruine), rng.uniform(1.5, 4) * (.5 + ruine), graine=g + i)
    habiller(b, s, g, .35 * (ruine > 0) + .08, .16)


@monument(.80, 3, 8)
def portail(b, H, s, rng, g, ruine=.15, ouvert=True):
    """Portail annulaire : voussoirs à runes, couronne de pointes, voile de verre tourbillonnant, pylônes à braseros."""
    c = Chantier(b)
    n = 3 + (H > 36)
    q = np.maximum(np.abs(c.x) / 1.35, np.abs(c.z) / .8)
    y0 = c.gradins(q, H * .47, n)
    R, w, e = H * .40, H * .085 + 1, 1 + (H > 30) + (H > 66)
    yc = y0 + R - H * .07
    rho, th = np.hypot(c.x, c.y - yc), np.arctan2(c.y - yc, c.x)
    N = 2 * round(TAU * R / (H * .11 + 3) / 2)
    k = np.floor(th * N / TAU + .5)
    u = np.abs(((th * N / TAU + .5) % 1) - .5) * TAU / N * rho        # distance au milieu du voussoir
    az, pair = np.abs(c.z), k % 2 == 0
    c.poser((rho <= R) & (rho > R - w) & (az <= e), MUR)
    c.poser((rho <= R + 1.2) & (rho > R - w - .2) & (az <= e + 1) & pair & (u < H * .04 + .6), TAILLE)
    c.poser((np.abs(rho - R + w) < .6) & (az <= e + .5), TAILLE)
    c.poser((np.abs(rho - R) < .55) & (az <= e), TAILLE)
    for i in range(N):                                               # runes gravées dans les voussoirs impairs
        if i % 2:
            a, m = TAU * i / N, _glyphe(rng)
            for p in range(3):
                for v in range(5):
                    if m[p, v]:
                        r = R - w * .5 + (v - 2) * min(1, w / 5)
                        for f in (-1, 1):
                            b.poser(round(np.cos(a) * r - np.sin(a) * (p - 1)), round(yc + np.sin(a) * r + np.cos(a) * (p - 1)), f * e, RUNE)
    for i in range(9):                                               # couronne
        a = np.pi * (.5 + (i - 4) * .085)
        l = H * (.15 - .024 * abs(i - 4)) + 1
        T = Toile(b)
        T.trait([(np.cos(a) * R, yc + np.sin(a) * R, 0), (np.cos(a) * (R + l), yc + np.sin(a) * (R + l), 0)], [1.1 + H * .012, .5])
        T.peindre(TAILLE if i % 2 == 0 else ACCENT, mode="vide")
    for sx in (-1, 1):                                               # pylônes
        x0, h = sx * round(H * .56), round(H * .46)
        p = Chantier(b, x0, 0)
        l = (1.6 + H * .035) * (1 - .35 * p.y / h) + .4
        p.poser((p.c <= l) & p.entre(y0 - n, h), MUR)
        for y in (y0 + 1, h // 2 + 1, h - 1):
            p.poser((p.c <= l + .8) & (p.y == y), TAILLE)
        for f in (-1, 1):
            m = _glyphe(rng, 3, min(9, h // 4))
            for i, j in np.argwhere(m):
                y = h // 2 + 3 + j
                b.poser(x0 + i - 1, y, f * int(np.floor((1.6 + H * .035) * (1 - .35 * y / h) + .4)), RUNE)
        _brasero(b, x0, h + 1, 0)
        for f in (-1, 1):
            _brasero(b, x0 // 2, y0, f * round(H * .20))
    ruiner(b, ruine, g, pas_moins=.3)
    if ouvert:
        v = (rho / R * 1.3 + th * 3 / TAU + .5 * fbm(c.x, c.y, 0, H * .2, 2, g)) % 1
        d = (rho <= R - w - .4) & (c.z == 0) & (c.y >= y0)
        for i, q in enumerate(s["vitre"]):
            c.poser(d & (v >= i / len(s["vitre"])) & (v < (i + 1.01) / len(s["vitre"])), f"{q}_stained_glass", True)
        c.poser(d & (blanc(c.x, c.y, 0, g) < .10 + .5 * (rho < R * .12)), RUNE)
    habiller(b, s, g, .3 * (ruine > 0) + .06, .1)


@monument(.30, 2, 7)
def obelisque(b, H, s, rng, g, ruine=0.):
    """Obélisque gravé : socle mouluré, bandeaux de glyphes lumineux, pyramidion d'or, bornes enchaînées."""
    c = Chantier(b)
    y0 = c.gradins(c.c, H * .20 + 2, 3)
    l0 = H * .055 + 1.4
    c.poser((c.c <= l0 + 2) & c.entre(y0, y0 + H * .07 + 1), MUR)
    ys = int(y0 + H * .07 + 2)
    c.corniche(c.c, int(l0 + 2), ys)
    c.poser((c.c <= l0 + 1) & (c.y == ys + 1), TAILLE)
    yt = H * .86
    l = np.round(l0 + (H * .03 + .6 - l0) * np.clip((c.y - ys) / (yt - ys), 0, 1))
    c.poser((c.c <= l) & c.entre(ys, yt), MUR)
    c.poser((np.abs(c.x) == l) & (np.abs(c.z) == l) & c.entre(ys, yt), TAILLE)
    for y in range(ys + 3, int(yt) - 6, 8):                          # glyphes sur les quatre faces
        d = int(np.round(l0 + (H * .03 + .6 - l0) * (y + 2 - ys) / (yt - ys)))
        k = 5 if d >= 4 else 3
        for f in range(4):
            for i, j in np.argwhere(_glyphe(rng, k, 5)):
                e = int(np.round(l0 + (H * .03 + .6 - l0) * (y + j - ys) / (yt - ys)))
                u = i - k // 2
                b.poser(*((u, y + j, e), (u, y + j, -e), (e, y + j, u), (-e, y + j, u))[f], RUNE)
        c.poser((c.c <= l + .9) & (c.y == y + 6), TAILLE)
    lt = np.round(H * .03 + .6)
    c.corniche(c.c, lt, int(yt))
    c.poser((c.c <= (lt + 1) * (1 - (c.y - yt) / (H - yt))) & (c.y > yt), ACCENT)
    b.poser(0, int(H) + 1, 0, LUEUR)
    r = round(H * .20 + 1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = Chantier(b, sx * r, sz * r)
            q.poser((q.c <= 1) & q.entre(0, 3), MUR)
            q.poser((q.r <= .5) & q.entre(4, 5 + H * .05), TAILLE)
            b.poser(sx * r, int(6 + H * .05), sz * r, ACCENT)
        for u in range(-r + 2, r - 1):
            y = 4 - round(1.6 * (1 - (u / r) ** 2))
            b.poser(sx * r, y, u, "chain[axis=z]", si_vide=True)
            b.poser(u, y, sx * r, "chain[axis=x]", si_vide=True)
    ruiner(b, ruine, g, pas_moins=.62)
    habiller(b, s, g, .3, .06)


@monument(.95, 3, 11)
def pyramide(b, H, s, rng, g, ruine=.15):
    """Pyramide à degrés : talus et tableaux, quatre escaliers à rampes, temple sommital à crête, jungle qui reprend."""
    c = Chantier(b)
    n = 5 + (H > 34) + (H > 60)
    R, ht = H * .86, round(H * .66 / n)
    l = np.maximum(3, round(H * .13))
    R1 = l + H * .15 + 2                                             # demi-côté du dernier degré
    rs = [round(R - (R - R1) * i / (n - 1)) for i in range(n)]
    for i, r in enumerate(rs):
        y = i * ht
        pente = np.maximum(0, np.floor((c.y - y) / 3))
        c.poser((c.c <= r - pente) & c.entre(y, y + ht - 1), MUR)
        c.poser((c.c <= r + .5) & (c.y == y + ht - 1), TAILLE)
        c.biais((c.c > r) & (c.c <= r + 1) & (c.y == y + ht - 1) , TAILLE, haut=True)
        c.poser((c.c <= r) & (c.y == y), TAILLE)
        w = np.where(np.abs(c.x) > np.abs(c.z), c.z, c.x)            # tableaux : cadres, disques d'accent
        m = int(H * .12 + 4)
        t = np.abs((w + m / 2) % m - m / 2)
        face = (c.c > r - pente - 1) & (c.c <= r - pente)
        c.poser(face & c.entre(y + 2, y + ht - 3) & (t < m / 2 - 1.2) & (t > m / 2 - 2.3), TAILLE)
        c.poser(face & (np.hypot(t, c.y - y - ht / 2 + .5) < min(1.6, ht * .18)), ACCENT if i % 2 else RUNE)
    y1 = n * ht
    for q in range(4):                                               # escaliers et rampes
        f = ("south", "west", "north", "east")[q]
        dehors = {"south": (0, 1), "west": (-1, 0), "north": (0, -1), "east": (1, 0)}[f]
        monte = {"south": "north", "west": "east", "north": "south", "east": "west"}[f]
        prof = rs[-1] + y1 * (R - R1 + ht * .6) / y1
        for y in range(y1):
            d = round(prof - (prof - rs[-1]) * y / (y1 - 1))
            for u in range(-l - 1, l + 2):
                rampe = abs(u) > l - 1
                for k in range(rs[-1] - 3, d + 1):
                    p = (dehors[0] * k + dehors[1] * u, y, dehors[1] * k + dehors[0] * u)
                    b.poser(*p, TAILLE if rampe else MUR)
                p = (dehors[0] * (d + 1) + dehors[1] * u, y, dehors[1] * (d + 1) + dehors[0] * u)
                b.poser(*p, TAILLE if rampe else f"stone_brick_stairs[facing={monte}]")
                if rampe:
                    b.poser(p[0], y + 1, p[2], TAILLE)
        d = round(prof) + 2                                          # têtes de serpent au pied des rampes
        for sx in (-l, l):
            for k, h, larg in ((0, 3, 1), (1, 3, 1), (2, 2, 1), (3, 1, 1)):
                for u in range(-larg, larg + 1):
                    for y in range(h + 1):
                        b.poser(dehors[0] * (d + k) + dehors[1] * (sx + u), y, dehors[1] * (d + k) + dehors[0] * (sx + u), ACCENT if y == 0 else TAILLE)
            for u in (-1, 1):
                b.poser(dehors[0] * (d + 1) + dehors[1] * (sx + u), 3, dehors[1] * (d + 1) + dehors[0] * (sx + u), RUNE)
    t = l + round(H * .05) + 1                                       # temple sommital
    h = round(H * .16) + 2
    ax, az = np.abs(c.x), np.abs(c.z)
    c.poser((c.c <= t) & c.entre(y1, y1 + h), MUR)
    c.poser((c.c <= t - 2) & c.entre(y1, y1 + h - 2), "air")
    c.poser((c.c <= t) & (c.c > t - 1) & (np.minimum(ax, az) > t - 1.5) & c.entre(y1, y1 + h), TAILLE)
    for u, w in ((c.x, c.z), (c.z, c.x)):
        c.poser((np.abs(u) <= 1 + (H > 40)) & c.entre(y1, y1 + h * .6) & (np.abs(w) > t - 3), "air")
        c.poser((np.abs(np.abs(u) - 2 - (H > 40)) < .5) & c.entre(y1, y1 + h * .6) & (np.abs(np.abs(w) - t) < .5), TAILLE)
        c.poser((np.abs(u) <= 3 + (H > 40)) & (c.y == y1 + int(h * .6) + 1) & (np.abs(np.abs(w) - t) < .5), ACCENT)
    c.corniche(c.c, t, y1 + h)
    for i in range(int(H * .09)):
        c.poser((c.c <= t - 1 - i * .5) & (c.y == y1 + h + 1 + i), MUR if i % 2 else TAILLE)
    yc = y1 + h + 1 + int(H * .09)
    lc, hc = t - 1, H * 1.02 - yc
    crete = (az <= .5) & (ax <= lc * (1 - .5 * ((c.y - yc) / hc) ** 2)) & c.entre(yc, yc + hc)
    c.poser(crete, TAILLE)
    c.poser(crete & ((c.x // 1 + (c.y - yc) // 2) % 3 == 0) & (c.y > yc) & (c.y < yc + hc - 1), "air")
    b.poser(0, y1, 0, TAILLE)
    b.poser(0, y1 + 1, 0, LUEUR)
    for i in range(4):
        a = TAU * (i + .5) / 4
        _brasero(b, round(np.cos(a) * 1.25 * (R1 - 1)), y1, round(np.sin(a) * 1.25 * (R1 - 1)))
    ruiner(b, ruine, g, pas_moins=.25)
    habiller(b, s, g, .45, .22)
    if ruine:
        for i in range(int(5 + H * .08)):                            # la végétation s'installe sur les degrés
            k = int(rng.integers(0, n - 1))
            r, f, u = rs[k] - 2.5, int(rng.integers(4)), rng.choice([-1, 1]) * rng.uniform(l + 4, rs[k] - 1)
            x, z = ((u, r), (r, u), (u, -r), (-r, u))[f]
            _planter(b, ("buisson", "fougere", "buisson", "palmier")[i % 4], (5, 8, 6, H * .28)[i % 4], s, x, (k + 1) * ht, z, g + i)


@monument(1.02, 3, 9)
def temple_desert(b, H, s, rng, g, ruine=.1):
    """Temple à pylônes : deux môles talutés, bas-reliefs, mâts, porte, cour à colonnes papyriformes, sanctuaire."""
    c = Chantier(b)
    hp, W = H * .92, H * .80
    zf = H * .55
    c.poser((np.abs(c.x) <= W + 1) & (c.z <= zf + 5) & (c.z >= -H * .72) & (c.y == -1), TAILLE)
    t = np.clip(c.y / hp, 0, 1)
    porte = H * .15 + 1
    for sx in (-1, 1):                                               # môles
        cx, lx = sx * (porte + (W - porte) / 2), (W - porte) / 2
        dx, dz = np.abs(c.x - cx) - (lx - H * .09 * t), np.abs(c.z - zf) - (H * .115 + 1 - H * .055 * t)
        d = np.maximum(dx, dz)
        c.poser((d <= 0) & c.entre(0, hp), MUR)
        c.poser((np.maximum(dx, dz) <= .4) & (np.minimum(dx, dz) > -1.4) & c.entre(0, hp), TAILLE)     # tores d'angle
        c.poser((d <= .9) & (d > -2) & (c.y == int(hp)), TAILLE)
        for i in range(1, 4):                                        # gorge égyptienne
            m = (np.maximum(dx, dz) <= -.6 + i * .8) & (c.y == int(hp) + i)
            c.poser(m, TAILLE if i % 2 else ACCENT)
        # bas-reliefs : registres de signes
        for rang, y in enumerate(range(int(hp * .16), int(hp * .88), 8)):
            for k in range(-int(lx) + 4, int(lx) - 3, 5):
                gl = _glyphe(rng, 3, 6)
                for i, j in np.argwhere(gl):
                    zz = zf + (H * .115 + 1 - H * .055 * (y + j) / hp)
                    b.poser(round(cx + k + i - 1), y + j, int(np.floor(zz)), (ACCENT if rang % 3 == 1 else TAILLE) if abs(k) > 3 or rang % 2 else RUNE)
        for k in (-.45, .45):                                        # mâts à oriflammes
            xm, zm = round(cx + k * lx), int(zf + H * .115 + 2)
            c.poser((c.x == xm) & (c.z == zm) & c.entre(0, hp + H * .16), "oak_log[axis=y]")
            for y in range(int(hp + H * .05), int(hp + H * .15)):
                for w in range(1, int(H * .10)):
                    if w < H * .10 - abs(y - hp - H * .10) * .6:
                        b.poser(xm + w, y, zm + round(np.sin(w * .9) * .8), "white_wool" if (y + 1) % 4 else "red_wool", si_vide=True)
    ax = np.abs(c.x)
    c.poser((ax <= porte + 1) & (np.abs(c.z - zf) <= H * .08 + 1) & c.entre(0, hp * .72), MUR)
    c.poser((ax <= porte * .62) & (np.abs(c.z - zf) <= H * .2) & c.entre(0, hp * .50), "air")
    c.poser((ax <= porte * .62 + 1) & (ax > porte * .62) & (np.abs(np.abs(c.z - zf) - H * .08 - 1.5) < 1) & c.entre(0, hp * .53), TAILLE)
    c.poser((ax <= porte * .62 + 1) & (np.abs(np.abs(c.z - zf) - H * .08 - 1.5) < 1) & c.entre(hp * .50, hp * .54), TAILLE)
    c.poser((ax < 1.6) & (np.abs(c.y - hp * .61) < 1.6) & (np.abs(c.z - zf) <= H * .08 + 2), ACCENT)          # disque ailé
    c.poser((ax < porte * .9) & (np.abs(c.y - hp * .61 - .8 + ax * .12) < .7) & (np.abs(c.z - zf) <= H * .08 + 2), ACCENT)
    # cour : murs, portiques
    z0, hm, q = -H * .68, round(H * .40), 2 if H < 60 else 3
    wc = W * .86
    m = (ax <= wc) & (c.z >= z0) & (c.z <= zf)
    c.poser(m & ((ax > wc - 2.5) | (c.z < z0 + 2.5)) & c.entre(0, hm + 1), MUR, True)
    c.poser((ax <= wc + .9) & (c.z >= z0 - .9) & (c.z <= zf) & ((ax > wc - 3.4) | (c.z < z0 + 3.4)) & (c.y == hm + 2), TAILLE, True)
    pas = 2 * q + 3
    xc = wc - 3 - q * 2 - 2
    for z in np.arange(zf - H * .12 - q - 3, z0 + H * .30, -pas):
        for sx in (-1, 1):
            _papyrus(b, sx * xc, 0, z, hm - 1, q)
    c.poser((ax >= xc - q) & (ax <= wc) & (c.z >= z0) & (c.z <= zf - H * .1) & c.entre(hm - 1, hm), MUR, True)
    c.poser((ax >= xc - q - .5) & (ax <= xc - q + .5) & (c.z >= z0) & (c.z <= zf - H * .1) & c.entre(hm - 1, hm + 1), TAILLE)
    # sanctuaire surélevé
    zs = z0 + H * .28
    c.poser((ax <= wc * .62) & (c.z <= zs) & (c.z >= z0) & c.entre(0, 1), TAILLE)
    for i in range(2):
        c.poser((ax <= 3) & (np.abs(c.z - zs - 2 + i) < .5) & (c.y == i), "stone_brick_stairs[facing=north]")
    for k in (-3, -1, 1, 3):
        _papyrus(b, k * wc * .155, 2, zs - q, hm + 2, q)
    c.poser((ax <= wc * .62) & (c.z <= zs) & (c.z >= z0) & c.entre(hm + 4, hm + 6), MUR)
    c.poser((ax <= wc * .62 + 1) & (c.z <= zs + 1) & (c.z >= z0) & (c.y == hm + 7), TAILLE)
    c.poser((ax <= wc * .62) & (np.abs(c.z - zs) < .5) & (c.y == hm + 5) & (c.x % 3 == 0), ACCENT)
    b.boite((-1, 2, int(z0) + 6), (1, 3, int(z0) + 8), TAILLE)
    b.poser(0, 4, int(z0) + 7, RUNE)
    for sx in (-1, 1):
        o = asset("obelisque", max(16, int(H * .62)), s, g + sx)
        b.coller(o, sx * round(porte + H * .16), 0, round(zf + H * .30))
        _brasero(b, sx * round(porte * .62 + 3), 0, round(zf + H * .15 + 2))
    ruiner(b, ruine, g, pas_moins=.2)
    habiller(b, s, g, .3, .05)


def _papyrus(b, x, y, z, h, q):
    """Colonne papyriforme : fût renflé, liens, chapiteau en cloche."""
    c = Chantier(b, round(x), round(z))
    t = (c.y - y) / h
    r = np.interp(t, [0, .04, .10, .60, .72, .74, .95, 1], [q - .4, q + .1, q - .5, q - .7, q - 1, q - .9, q + .5, q + .7])
    c.poser((c.r <= r) & c.entre(y, y + h), TAILLE)
    c.poser((c.r <= r) & (c.r > r - 1) & (np.abs(t - .72) < .035), ACCENT)
    c.poser((c.r <= r) & (c.r > r - 1) & (t > .80) & (t <= 1) & (np.floor(c.a * 8 / TAU) % 2 == 0), ACCENT)


@monument(.80, 6, 6)
def arches(b, H, s, rng, g, ruine=.3):
    """Enfilade de trois arcs brisés à pinacles, cristaux au pied, voie dallée."""
    c = Chantier(b)
    c.poser((np.abs(c.x) <= H * .13 + 1) & (np.abs(c.z) <= H * .72) & (c.y == -1), TAILLE)
    c.poser((np.abs(c.x) <= H * .13) & (np.abs(c.z) <= H * .72) & (c.y == -1) & ((np.abs(c.x) + np.abs(c.z % 10 - 5)) < 3.5), ACCENT)
    for i, z0 in enumerate((-H * .52, 0, H * .52)):
        h, d = H * (1, .82, .68)[i], H * (.27, .24, .21)[i]
        z0, e = round(z0), 1 + (H > 36)
        az = np.abs(c.z - z0)
        u = c.arc(c.x, 0, d, h * .78)
        for l, p, m in ((H * .075 + 1, e, MUR), (1.1, e + 1, TAILLE)):
            c.poser((u > 0) & (u <= l) & (az <= p) & (c.y >= 0), m)
        c.poser((np.abs(u - H * .075 - 1) < .7) & (az <= e + 1) & (c.y > h * .3), TAILLE)
        k = np.floor((np.arctan2(c.y - h * .3, c.x)) * 24 / TAU * 2)
        c.poser((u > 1.1) & (u <= H * .075 + .3) & (az <= e + .5) & (k % 5 == 0) & (c.y > h * .3), ACCENT)
        for sx in (-1, 1):                                           # culées à ressauts, pinacles
            x0 = sx * round(d + H * .075 + 1)
            q = Chantier(b, x0, z0)
            for n, (l, y0, y1) in enumerate(((H * .055 + 2, 0, h * .16), (H * .045 + 1.4, h * .16, h * .40), (H * .032 + 1, h * .40, h * .60))):
                q.poser((q.c <= l) & q.entre(y0, y1), MUR)
                q.corniche(q.c, int(l), int(y1))
                q.poser((np.abs(q.x) == int(l)) & (np.abs(q.z) == int(l)) & q.entre(y0, y1), TAILLE)
            yp = int(h * .60) + 1
            q.poser((q.c <= (H * .03 + 1) * (1 - (q.y - yp) / (h * .26))) & (q.y >= yp), TOIT)
            b.poser(x0, int(yp + h * .26) + 1, z0, ACCENT)
            b.poser(x0, int(h * .28), z0 + round(H * .045 + 1.4) + 1, "white_wall_banner[facing=south]")
        ys = int(h * .78 + H * .075)
        for k in range(int(H * .16)):                                # fleuron du sommet
            r = 1.8 * (1 - k / (H * .16)) + (.9 if k % 4 == 2 else 0)
            c.poser((np.hypot(c.x, c.z - z0) <= r) & (c.y == ys + k), TAILLE if k % 4 != 2 else ACCENT)
    ruiner(b, ruine, g, pas_moins=.15)
    habiller(b, s, g, .35, .14)
    for i in range(7):
        z, sx = rng.uniform(-.65, .65) * H, rng.choice([-1, 1])
        _planter(b, "cristaux" if i % 2 == 0 else "buisson", H * rng.uniform(.10, .22) + 3, s, sx * H * rng.uniform(.16, .50), 0, z, g + i)


@monument(1.75, 6, 6)
def pont(b, H, s, rng, g, ruine=.4):
    """Pont en dos d'âne à trois arches : avant-becs, parapets, lanternes, tablier rompu. y = 0 est le niveau de l'eau."""
    c = Chantier(b)
    L, w = H * 1.6, max(3, round(H * .15))
    ax, az = np.abs(c.x), np.abs(c.z)
    tab = H * .30 + H * .32 * (1 - (c.x / L) ** 2)                    # niveau du tablier
    c.poser((ax <= L) & (az <= w) & (c.y <= tab), MUR)
    piles = (-L * .36, L * .36)
    for x0, d, h in ((0, L * .27, H * .50), (-L * .68, L * .20, H * .34), (L * .68, L * .20, H * .34)):
        u = np.hypot(c.x - x0, np.maximum(c.y, 0) * d / h) - d
        c.poser((u <= 0) & (az <= w + 1), "air")
        k = np.floor(np.arctan2(c.y / h * d, c.x - x0) * 30 / np.pi)
        c.poser((u > 0) & (u <= 1.6) & (az <= w + (k % 2 == 0) * .6) & (c.y >= 0) & (az > w - 1), TAILLE)
    for x0 in piles:
        p = np.abs(c.x - x0) + np.maximum(az - w, 0) * .8
        c.poser((p <= L * .085) & (az <= w + L * .1) & (c.y <= H * .27), MUR)
        c.poser((p <= L * .085 + .8) & (az <= w + L * .1) & (np.abs(c.y - int(H * .27)) < .5), TAILLE)
        for i in range(int(H * .10)):
            c.poser((p <= L * .085 - i) & (az <= w + L * .1) & (c.y == int(H * .27) + 1 + i), TOIT, True)
    haut = np.floor(tab)
    c.poser((ax <= L) & (az <= w - 1) & (c.y == haut), TAILLE)
    c.poser((ax <= L) & (az <= w + 1) & (az > w) & (c.y == haut), TAILLE)
    c.poser((ax <= L) & (np.abs(az - w) < .5) & (c.y == haut + 1), "stone_brick_wall")
    c.poser((ax <= L) & (np.abs(az - w) < .5) & (c.y == haut + 2), "andesite_slab[type=bottom]")
    for x0 in (*piles, 0, -L + 2, L - 2):
        x0 = round(x0)
        y = int(np.floor(H * .30 + H * .32 * (1 - (x0 / L) ** 2)))
        for sz in (-1, 1):
            q = Chantier(b, x0, sz * w)
            q.poser((q.c <= 1) & q.entre(y, y + 3), TAILLE)
            q.poser((q.r <= .5) & q.entre(y + 4, y + 5 + H * .04), "andesite_wall")
            b.poser(x0, int(y + 6 + H * .04), sz * w, LUEUR)
            b.poser(x0, int(y + 7 + H * .04), sz * w, "andesite_slab[type=bottom]")
    ruiner(b, ruine, g, pas_moins=.0, sol=0)
    if ruine > .2:                                                   # rupture franche, ferraille de bois provisoire
        x0 = rng.uniform(-.12, .12) * L
        m = np.abs(c.x - x0 - 2.5 * fbm(0, c.y, c.z + 50, 4, 2, g)) < L * (.05 + .10 * ruine)
        c.poser(m & (c.y > 0) & (c.y >= H * .2), "air")
        from .chantier import tenir
        tenir(b, 0)
        for z in range(-w + 2, w - 1, 2):
            y = int(np.floor(H * .30 + H * .32 * (1 - (x0 / L) ** 2)))
            if rng.random() < .75:
                for x in range(int(x0 - L * .2), int(x0 + L * .2) + 1):
                    b.poser(x, y, z, "oak_log[axis=x]", si_vide=True)
                    b.poser(x, y + 1, z + 1, "oak_slab[type=bottom]" if blanc(x, z, 0, g) < .6 else "air", si_vide=True)
    habiller(b, s, g, .4, .2)


@monument(.55, 6, 8)
def epee_geante(b, H, s, rng, g, ruine=0.):
    """Épée colossale plantée de biais : gouttière à runes, garde ouvragée, chaînes, sol éventré."""
    T, a = Toile(b), rng.uniform(-.5, .5)
    pen = rng.uniform(.10, .22) * rng.choice([-1, 1])
    x, y, z = T.xyz()
    u, w = x - pen * y, z - pen * .35 * y                             # cisaillement : l'épée penche
    u, w = u * np.cos(a) + w * np.sin(a), -u * np.sin(a) + w * np.cos(a)
    yg, l, e = H * .62, H * .058 + 1, H * .014 + .7                  # garde, demi-largeur, demi-épaisseur
    ph = y / yg
    biseau = l * (1 - .18 * ph) - np.abs(u) * 1.
    c = Chantier(b)
    lame = np.maximum(-biseau, np.abs(w) - np.minimum(e, .5 + biseau * .55))
    m = (lame <= 0) & (y < yg)
    c.poser(m, TAILLE)
    c.poser(m & (np.abs(u) < l * .32) & (y < yg - H * .05), MUR)
    c.poser(m & (np.abs(u) < l * .32) & (np.abs(w) > e - 1) & (y > H * .10) & (y < yg - H * .05) & (blanc(np.round(u), np.floor(y / 1), 0, g) < .5) & (y % 7 < 5), RUNE)
    k = np.abs(u) / (H * .20)                                        # quillons relevés
    yq = yg + H * .035 * np.sin(k * 3.6) + H * .02
    c.poser((k <= 1) & (np.abs(y - yq) <= (H * .024 + .6) * (1 - .45 * k)) & (np.abs(w) <= e + 1.4 - k), ACCENT)
    c.poser((np.hypot(np.abs(u) - H * .20, y - yg - H * .015) <= H * .02 + .8) & (np.abs(w) <= e + 1), TAILLE)
    c.poser((np.hypot(u, y - yg - H * .02) <= H * .05 + .6) & (np.abs(w) <= e + 1.8), ACCENT)
    c.poser((np.hypot(u, y - yg - H * .02) <= H * .026 + .5) & (np.abs(w) <= e + 2.4), RUNE)
    rp = H * .021 + .8 + .5 * (np.floor(y) % 4 == 0)
    c.poser((np.hypot(u, w) <= rp) & (y > yg + H * .05) & (y < H * .90), "oak_wood")
    c.poser((np.hypot(u, w) <= rp) & (y > yg + H * .05) & (y < H * .90) & (np.floor(y) % 4 == 0), ACCENT)
    c.poser(np.sqrt(u * u + w * w + (y - H * .945) ** 2) <= H * .042 + .8, ACCENT)
    c.poser(np.sqrt(u * u + w * w + (y - H * .945) ** 2) <= H * .024 + .6, RUNE)
    # sol éventré
    r, an = np.hypot(x, z), np.arctan2(z, x)
    f = np.abs(((an * 9 / TAU + .8 * fbm(x, 0, z, H * .12, 2, g)) % 1) - .5) * TAU / 9 * r
    bourrelet = H * .10 * np.exp(-((r - H * .17) / (H * .10)) ** 2) + 1.6 * fbm(x, 0, z, 5, 2, g + 1) - r / (H * .50) * 2.2 + 1
    sol = (y <= bourrelet) & (r < H * .50) & (r > l * .6)
    b.a[sol & (b.a == 0)] = b.id(MUR)
    b.a[sol & (f < .8 + H * .006) & (y > bourrelet - 1.6) & (blanc(x, y, z, g) < .85)] = b.id(RUNE)
    for i in range(6):
        t = _dir(TAU * i / 6 + rng.uniform(-.2, .2)) * H * rng.uniform(.20, .38)
        S = Toile(b)
        S.trait([t - (0, 3, 0), t * 1.18 + (0, H * rng.uniform(.10, .20), 0)], [H * .035 + 1, .5])
        S.deformer(.8, 3, g + i, crete=True)
        S.peindre(MUR, mode="vide")
    for i in range(4):                                               # chaînes tendues
        q = np.array([pen * yg * .9, yg * .9, pen * .35 * yg * .9])
        t = _dir(TAU * (i + .5) / 4) * H * .40
        n = int(H * 1.6)
        for v in np.linspace(0, 1, n):
            p = q + (t - q) * v - np.array([0, H * .10 * np.sin(np.pi * v), 0])
            if p[1] > 0:
                b.poser(*np.round(p), "chain[axis=y]" if abs(p[1] - round(p[1])) < .5 else "chain", si_vide=True)
    habiller(b, s, g, .25, 0)
