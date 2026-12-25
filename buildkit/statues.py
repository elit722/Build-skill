"""Statues et créatures colossales : gardien, tête, hibou, main, tortue-monde, baleine céleste.

    b = asset("gardien", 70, "marbre", graine=2)

Chaque pièce (armure, drapé, ornements) a sa Toile et sa gamme : c'est ce contraste qui rend une statue lisible de loin."""
from functools import partial

import numpy as np

from .assets import _dir, asset, famille, fils
from .bruit import blanc, fbm
from .chantier import ACCENT, MUR, RUNE, TAILLE, Chantier, _mousse, habiller, ruiner
from .toile import Toile

TAU = 2 * np.pi
statue = partial(famille, tenue="sol")


def _tailler(T, gamme, g, clair=.0, plis=None, **k):
    """Pierre sculptée : arêtes claires, creux sombres, taches d'usure. plis(c) ajoute un motif."""
    return T.peindre(gamme, lambda c: .46 + clair + .24 * c.ny + .10 * c.nz + .34 * c.bruit(7, 1) + (plis(c) if plis else 0), grain=.5, graine=g, **k)


def _vider(T, V):
    T.D = np.maximum(T.D, -V.D)


def _finir(b, s, g, mousse, lianes=.1):
    """Mousse et lianes sur une statue déjà peinte."""
    noms = b.noms()
    _mousse(b, np.isin(noms, [*s["mur"], *s["taille"]])[b.a], s["mousse_mur"], mousse, g)
    if lianes and s["liane"]:
        from .patine import lierre
        lierre(b, lianes, 8, graine=g, support=("brick", "stone", "andesite", "tuff", "deepslate", "diorite", "quartz", "moss"))


def _socle(b, s, H, r, g, h, forme="o8"):
    """Piédestal mouluré ; renvoie le niveau du dessus."""
    c = Chantier(b)
    d = getattr(c, forme)
    y0 = c.gradins(d, r + 4.4, 2)
    c.poser((d <= r + .5) & c.entre(y0, y0 + h - 1), MUR)
    c.poser((d <= r + 1.2) & (c.y == y0), TAILLE)
    for i in range(4):                                               # cartouches
        a = TAU * i / 4
        u = np.abs(np.cos(a) * c.z - np.sin(a) * c.x)
        m = (np.cos(a) * c.x + np.sin(a) * c.z > r - .8) & (d <= r + .5) & c.entre(y0 + 2, y0 + h - 3)
        c.poser(m & (u < r * .42), TAILLE)
        c.poser(m & (u < r * .42 - 1) & (np.floor(u + c.y * 2) % 3 == 0) & (c.y > y0 + 2) & (c.y < y0 + h - 3), RUNE)
    c.corniche(d, r, y0 + h - 1)
    c.poser((d <= r + .5) & (c.y == y0 + h), TAILLE)
    return y0 + h + 1


@statue(.36, 3, 7)
def gardien(b, H, s, rng, g, ruine=.08, socle=True):
    """Colosse en armure appuyé sur son épée : heaume à fente lumineuse, cape plissée, spallières, socle gravé."""
    y0 = _socle(b, s, H, H * .16 + 1, g, int(H * .11) + 2) if socle else 0
    f = (H * .98 - y0) / 8.4
    P = lambda x, y, z=0.: np.array([x * f, y0 + y * f, z * f])
    A, D, E, S, V, L = (Toile(b) for _ in range(6))                 # armure, drapé, ornements, épée, vides, lueurs
    x, y, z = A.xyz()
    X, Y, Z = x / f, (y - y0) / f, z / f
    for k in (-1, 1):
        A.trait([P(k * .55, .22, -.35), P(k * .62, .20, .75)], [.34 * f, .24 * f])                              # solerets
        A.trait([P(k * .55, .2), P(k * .56, 1.2), P(k * .52, 2.1, .08)], [.36 * f, .42 * f, .36 * f])
        A.masses(P(k * .54, 2.15, .22), .42 * f)
        A.trait([P(k * .54, 2.35, .62), P(k * .54, 2.05, .66)], [.10 * f + .3, .4])
        A.trait([P(k * .52, 2.2, .05), P(k * .45, 3.9)], [.46 * f, .56 * f])
        for i, (h, r) in enumerate(((6.45, .74), (6.15, .80), (5.82, .74))):                                  # spallières à trois lames
            A.masses(P(k * (1.38 + .10 * i), h, 0), np.array([r, .36, r * .95]) * f)
        E.trait([P(k * 1.2, 6.78, .1), P(k * 1.75, 7.25, -.1), P(k * 2.1, 7.75, -.25)], [.20 * f, .16 * f, .5])      # pointes
        coude, main = P(k * 1.72, 4.72, .45), P(k * .20, 4.22, 1.42)
        A.trait([P(k * 1.5, 5.9), coude], [.36 * f, .34 * f])
        A.masses(coude, .40 * f)
        A.trait([coude, (coude + main) / 2 + P(0, 0, .1) - P(0, 0), main], [.32 * f, .34 * f, .24 * f])
        E.trait([coude + (main - coude) * .55, coude + (main - coude) * .72], [.36 * f, .33 * f])
        A.masses(main, .30 * f)
    A.masses([P(0, 5.55, .02), P(0, 4.55, 0), P(0, 3.95, 0)], np.array([(1.18, 1.05, .82), (.84, .8, .62), (.92, .5, .70)]) * f, k=.3 * f)
    A.trait([P(0, 6.2), P(0, 6.9)], [.42 * f, .34 * f])
    # heaume
    A.masses(P(0, 7.35, .04), np.array([.52, .66, .60]) * f)
    A.trait([P(0, 6.95, .42), P(0, 6.85, .62)], [.34 * f, .24 * f])
    E.forme(lambda *_: np.maximum(np.maximum(np.abs(X) - .07 - .5 / f, np.abs(np.hypot((Y - 7.45) / 1.08, Z + .05) - .74) - .12 - .35 / f), 6.9 - Y) * f)     # cimier
    for k in (-1, 1):
        E.trait([P(k * .48, 7.5, 0), P(k * .85, 7.95, -.15), P(k * .82, 8.5, -.05)], [.15 * f + .3, .12 * f + .2, .5])                     # cornes
    V.trait([P(-.34, 7.38, .60), P(.34, 7.38, .60)], [.09 * f + .35, .09 * f + .35])
    V.trait([P(0, 7.35, .66), P(0, 6.95, .70)], [.06 * f + .25, .06 * f + .25])
    L.D[:] = np.maximum(V.D, Z * f - .48 * f)
    V.D[:] = np.maximum(V.D, .46 * f - Z * f)
    # jupe d'armes fendue, tabard, cape
    jupe = np.interp(Y, [2.05, 3.0, 4.1], [1.42, 1.18, .88])
    q = np.hypot(X, Z / .82)
    D.forme(lambda *_: np.maximum(np.maximum(np.abs(q - jupe - .05 * np.sin(np.arctan2(Z, X) * 14)) - .10 - .35 / f, np.maximum(2.05 + .18 * np.cos(np.arctan2(Z, X) * 7) - Y, Y - 4.1)), .30 - np.maximum(np.abs(X), -Z + .2)) * f)
    E.forme(lambda *_: np.maximum(np.abs(q - .92) - .10 - .3 / f, np.abs(Y - 4.12) - .13) * f)                                            # ceinture
    larg, prof = np.interp(Y, [0, 3, 6.6], [1.95, 1.62, 1.20]), np.interp(Y, [0, 2.5, 5, 6.6], [-1.55, -1.18, -.92, -.62])
    onde = .16 * np.sin(X * 5.2 + .6 * np.sin(Y * .7)) * np.interp(Y, [0, 6], [1, .3]) + .35 * (np.abs(X) / larg) ** 2.5
    D.forme(lambda *_: np.maximum(np.maximum(np.abs(Z - prof - onde) - .10 - .45 / f, np.abs(X) - larg), np.maximum(-Y + .02 + .12 * np.sin(X * 4), Y - 6.55)) * f)
    E.trait([P(-1.15, 6.5, -.35), P(0, 6.2, .72), P(1.15, 6.5, -.35)], [.10 * f + .3] * 3)
    E.masses(P(0, 5.95, .84), .20 * f + .4)
    L.masses(P(0, 5.95, .98), .11 * f + .4)
    # épée
    S.forme(lambda *_: np.maximum(np.maximum(np.abs(X) - np.interp(Y, [0, .35, 3.6], [.02, .27, .34]), np.abs(Z - 1.42) - .07 - .3 / f), np.maximum(-Y, Y - 3.7)) * f)
    E.trait([P(-.95, 3.95, 1.42), P(0, 3.72, 1.42), P(.95, 3.95, 1.42)], [.10 * f + .25, .15 * f + .2, .10 * f + .25])
    A.trait([P(0, 3.7, 1.42), P(0, 4.6, 1.42)], [.11 * f + .3] * 2)
    E.masses(P(0, 4.72, 1.42), .19 * f + .3)
    _vider(A, V)
    _tailler(D, s["mur"], g, -.10, lambda c: .16 * np.sin(c.x / f * 5.2))
    _tailler(A, s["taille"], g + 1, .04, lambda c: -.16 * (np.floor(c.y) % max(4, int(f * 1.1)) == 0))
    _tailler(S, s["taille"], g + 2, .3)
    c = Chantier(b)
    m = (np.abs(c.x) < .6) & (np.abs(c.z - 1.42 * f) < .10 * f + 1.4) & c.entre(y0 + f, y0 + 3.4 * f) & (c.y % 4 != 0) & (b.a != 0)
    c.poser(m, RUNE)
    _tailler(E, s["accent"], g + 3)
    L.peindre(RUNE, graine=g)
    ruiner(b, ruine, g, gravats=.6, pas_moins=.35)
    _finir(b, s, g, .22)
    habiller(b, s, g, 0, 0)


def _racine_sur(T, S, a, y0, r, rng, H):
    """Racine qui coule sur une surface S (Toile) depuis le sommet jusqu'au sol, à l'angle a."""
    pts, d0 = [], None
    for y in np.arange(y0, -3, -max(1.5, H * .05)):
        a += rng.uniform(-.09, .09)
        d = _dir(a)
        for q in np.arange(H * .75, 0, -.7):
            i = np.round(d * q + (0, y, 0) - S.lo).astype(int)
            if (i >= 0).all() and (i < S.D.shape).all() and S.D[tuple(i)] <= .3:
                break
        d0 = q if d0 is None else max(q, d0 * .985)
        pts.append(d * (d0 + r * .35) + (0, y, 0))
    if len(pts) > 2:
        T.trait(pts, [r * .6, r, r * .8, r * 1.2], k=.6)
        for k in range(3):
            i = int(rng.uniform(.4, .95) * (len(pts) - 1))
            p = pts[i]
            u = _dir(a + rng.choice([-1, 1]) * .5)
            T.trait([p, p + u * H * .05 - (0, H * .09, 0), p + u * H * .06 - (0, H * .2, 0)], [r * .5, .6, .5])


@statue(.62, 6, 7)
def tete_geante(b, H, s, rng, g, ruine=.1):
    """Tête colossale à demi enfouie : paupières closes, diadème, longues oreilles, arbre aux racines coulantes."""
    h, c = H * .74, Chantier(b)
    inc = rng.uniform(-.10, .10)
    P = lambda x, y, z=0.: np.array([x * h + inc * y * h, y * h - H * .06, z * h])
    T, E, V, L, N = (Toile(b) for _ in range(5))                     # tête, ornements, creux, lueurs, traits en relief
    x, y, z = T.xyz()
    Y = (y + H * .06) / h
    X, Z = x / h - inc * Y, z / h
    T.masses([P(0, .54, -.03), P(0, .27, .02), P(0, .08, -.04)], np.array([(.345, .45, .375), (.29, .27, .32), (.25, .30, .24)]) * h, k=.07 * h)
    for k in (-1, 1):
        V.masses(P(k * .150, .545, .400), np.array([.118, .070, .085]) * h)                                                   # orbite
        N.trait([P(k * .025, .625, .385), P(k * .15, .675, .365), P(k * .29, .600, .225)], [.030 * h, .036 * h, .026 * h])         # arcade
        N.masses(P(k * .150, .540, .300), np.array([.090, .052, .070]) * h)                                                   # paupière
        N.trait([P(k * .065, .520, .365), P(k * .150, .502, .375), P(k * .240, .525, .300)], [.012 * h + .3] * 3)                   # cils
        N.masses(P(k * .215, .400, .255), np.array([.085, .095, .075]) * h)                                                   # pommette
        N.masses(P(k * .062, .425, .395), np.array([.046, .038, .055]) * h)                                                   # aile du nez
        V.masses(P(k * .036, .392, .455), .017 * h + .2)
        N.trait([P(k * .345, .63, -.02), P(k * .395, .53, .0), P(k * .375, .36, .02), P(k * .350, .19, .04)], [.045 * h, .056 * h, .038 * h, .045 * h])       # oreille
        V.trait([P(k * .440, .57, .02), P(k * .425, .40, .04)], [.020 * h, .018 * h])
        E.masses(P(k * .360, .13, .04), .046 * h + .4)
        V.trait([P(k * .105, .400, .400), P(k * .165, .330, .375), P(k * .150, .270, .370)], [.010 * h + .2] * 3)                   # sillon
    N.trait([P(0, .645, .355), P(0, .54, .410), P(0, .435, .480)], [.034 * h, .044 * h, .062 * h])
    N.trait([P(-.145, .322, .315), P(-.052, .358, .405), P(0, .345, .420), P(.052, .358, .405), P(.145, .322, .315)], [.018 * h, .034 * h, .030 * h, .034 * h, .018 * h])
    N.trait([P(-.120, .285, .330), P(0, .262, .410), P(.120, .285, .330)], [.020 * h, .044 * h, .020 * h])
    V.trait([P(-.155, .309, .355), P(0, .309, .470), P(.155, .309, .355)], [.010 * h + .25] * 3)
    N.masses(P(0, .165, .315), np.array([.090, .062, .070]) * h)
    # diadème et chignon de boucles
    q = np.hypot(X / .345, Z / .385)
    a = np.arctan2(Z, X)
    band = np.abs(Y - .725) < .045 + .035 * np.clip(np.sin(a), 0, 1) ** 6 * (Z > 0)
    bord = np.sqrt(np.clip(1 - ((Y - .52) / .47) ** 2, 0, 1))
    E.D[(band & (np.abs(q - bord - .05) < .07 + .5 / h))] = -1
    L.masses(P(0, .765, .375), np.array([.042, .058, .040]) * h + .3)
    for i in range(5):
        for k in (-1, 1):
            L.masses(P(np.sin(k * (i + 1) * .42) * .365, .725, np.cos(k * (i + 1) * .42) * .405), .013 * h + .3)
    boucles = .018 * np.sin(a * 22) * np.sin(Y * 95)
    T.forme(lambda *_: np.maximum(np.sqrt((X / .355) ** 2 + ((Y - .55) / .455) ** 2 + (Z / .395) ** 2) - 1 - boucles * 2, .765 - Y) * .33 * h)
    T.masses(P(0, 1.02, -.02), np.array([.15, .13, .15]) * h, k=.04 * h)
    _vider(T, V)
    T.D = np.minimum(T.D, np.maximum(N.D, -.8 * V.D))
    fente = np.abs(fbm(x, y * .6, z, H * .32, 3, g + 5)) < .010 + .10 / H
    S = Toile(b)
    S.D[:] = T.D
    T.D[fente & (T.D > -1.2) & (T.D <= 0)] = 9
    T.deformer(.35, 4, g)
    _tailler(T, s["mur"], g, .10, lambda k: .12 * (k.y > .72 * h) * np.sign(np.sin(np.arctan2(k.z, k.x) * 22) * np.sin((k.y + H * .06) / h * 95)) - .10 * (k.y < H * .12))
    _tailler(E, s["accent"], g + 1)
    L.peindre(RUNE, graine=g)
    c.poser((c.r < H * .52) & (c.y <= -.5 + 1.8 * fbm(c.x + 9, 0, c.z, 6, 2, g) - (c.r / (H * .52)) ** 2 * 2.5 + 1.2) & (c.y > -5), MUR, True)
    ruiner(b, ruine, g, gravats=.8, pas_moins=.5)
    _finir(b, s, g, .30)
    habiller(b, s, g, .25, 0)
    # l'arbre et ses racines
    n = asset(("chene_geant", "banian", "saule")[g % 3], max(10, int(H * .34)), s["nature"], g)
    haut = max(b.hauteur(i, k, 0) for i in (-1, 0, 1) for k in (-1, 0, 1))
    b.coller(n, round(inc * h), haut, 0, mode="vide")
    R = Toile(b)
    for i in range(6):                                               # le visage reste dégagé
        _racine_sur(R, S, np.pi / 2 + (.95 + i * .87 + rng.uniform(-.12, .12)), haut + 1, H * .018 + .5, rng, H)
    from .assets import THEMES
    th = THEMES[s["nature"]]
    R.peindre(th["bois"], lambda k: .4 + .5 * k.bruit(4, 1, 2.5) + .1 * k.ny, mode="vide", graine=g)


@statue(.40, 3, 6)
def hibou(b, H, s, rng, g, ruine=.06):
    """Hibou monumental : disques faciaux, yeux de lumière, aigrettes, plumes en écailles, serres sur le socle."""
    y0 = _socle(b, s, H, H * .19 + 1, g, int(H * .09) + 2, "r")
    h = H * .97 - y0
    P = lambda x, y, z=0.: np.array([x * h, y0 + y * h, z * h])
    C, W, F, E, L, V = (Toile(b) for _ in range(6))                 # corps, ailes, face, ornements, yeux, vides
    x, y, z = C.xyz()
    C.masses([P(0, .36), P(0, .20, -.02), P(0, .73, .03)], np.array([(.235, .33, .215), (.20, .20, .19), (.235, .20, .205)]) * h, k=.05 * h)
    C.trait([P(0, .22, -.14), P(0, .02, -.30)], [.12 * h, .07 * h])                                                   # queue
    for k in (-1, 1):
        W.masses(P(k * .235, .40, -.03), np.array([.060, .29, .19]) * h)
        W.trait([P(k * .24, .62, .06), P(k * .275, .36, -.04), P(k * .16, .06, -.25)], [.055 * h, .075 * h, .025 * h + .3])
        C.trait([P(k * .13, .87, .04), P(k * .20, .97, .05), P(k * .245, 1.05, .02)], [.065 * h, .040 * h, .5], k=1)        # aigrette
        o = P(k * .098, .745, .185)
        F.masses(o, np.array([.115, .120, .060]) * h)
        V.masses(o + (0, 0, .062 * h), np.array([.080, .085, .040]) * h)
        E.forme(lambda *_, o=o: np.maximum(np.abs(np.hypot(x - o[0], y - o[1]) - .062 * h) - .55, np.abs(z - o[2] - .022 * h) - 1.1))
        L.masses(o + (0, 0, .020 * h), np.array([.046, .046, .030]) * h + .2)
        C.trait([P(k * .02, .815, .235), P(k * .10, .885, .205), P(k * .20, .925, .12)], [.024 * h + .3, .026 * h + .3, .5])       # sourcil
        for t in (-1, 0, 1):
            E.trait([P(k * .105, .035, .14), P(k * .105 + t * .045, .045, .21), P(k * .105 + t * .055, -.012, .26)], [.022 * h + .3, .020 * h + .3, .5])
        C.masses(P(k * .105, .07, .10), np.array([.075, .08, .09]) * h)
    E.trait([P(0, .745, .235), P(0, .700, .275), P(0, .640, .262)], [.030 * h + .3, .030 * h + .3, .5])
    F.D = np.maximum(F.D, -V.D)
    ecaille = lambda k, a, l: ((np.floor((k.y - y0) / a) + np.floor((np.arctan2(k.z, k.x) * h * .22) / l + .5 * (np.floor((k.y - y0) / a) % 2))) % 2 - .5) * .30 + .16 * (((k.y - y0) % a) < 1)
    _tailler(C, s["mur"], g, .04, lambda k: np.where(k.z > h * .02, ecaille(k, max(3, h * .06), max(2.5, h * .05)), -.05))
    _tailler(W, s["toit"], g + 1, .0, lambda k: .30 * (((k.y - y0 + .6 * k.z) % max(4, h * .10)) < max(1.2, h * .03)) - .12 * ((k.z // max(2, h * .03)) % 2))
    _tailler(F, s["taille"], g + 2, .12)
    _tailler(E, s["accent"], g + 3)
    L.peindre(RUNE, graine=g)
    c = Chantier(b)
    for k in (-1, 1):                                                # pupilles
        o = P(k * .098, .745, .185)
        c.poser((np.hypot(c.x - o[0], c.y - o[1]) <= .016 * h + .4) & (c.z > o[2] + .02 * h) & (b.a != 0), "black_concrete")
    ruiner(b, ruine, g, gravats=.6, pas_moins=.4)
    _finir(b, s, g, .25)
    habiller(b, s, g, 0, 0)


@statue(.45, 6, 7)
def main_geante(b, H, s, rng, g, ruine=.05):
    """Main de pierre surgie du sol, doigts articulés autour d'un orbe, bracelets gravés."""
    P = lambda x, y, z=0.: np.array([x * H * m, y * H, z * H])
    m = rng.choice([-1, 1])
    T, E, V, O, L = (Toile(b) for _ in range(5))
    T.trait([P(.03, -.12, -.03), P(0, .16, -.01), P(0, .40)], [.125 * H, .10 * H, .088 * H])
    T.masses([P(0, .47), P(-.055, .52, .0), P(.055, .53, .0), P(.0, .60, .01)], np.array([(.115, .10, .062), (.085, .11, .058), (.085, .11, .058), (.15, .065, .052)]) * H, k=.04 * H)
    T.masses(P(.105, .49, .045), np.array([.055, .085, .05]) * H, k=.03 * H)
    for i, (x0, l, e) in enumerate(((-.128, .82, -.16), (-.045, 1., -.04), (.042, .95, .07), (.122, .74, .20))):
        p, ang, r = P(x0, .625, .0), .10, H * (.041 - .004 * (i in (0, 3)))
        for k, (long, plie) in enumerate(((.145, .28), (.105, .55), (.085, .62))):
            d = np.array([np.sin(e) * m * (1 - .3 * k), np.cos(ang), np.sin(ang)])
            q = p + d / np.linalg.norm(d) * long * l * H
            T.trait([p, q], [r, r * .88], t=(0, 1))
            T.masses(p - (0, 0, r * .12), r * 1.13)
            if k == 2:                                               # ongle
                E.masses(q - np.array([0, np.sin(ang), -np.cos(ang)]) * -r * .0 + (0, 0, -r * .72), (r * .55, r * .6, r * .4))
            p, r, ang = q, r * .88, ang + plie * rng.uniform(.8, 1.15)
    p, r = P(.130, .47, .035), H * .046
    for d, l in (((.62, .72, .30), .145), ((.05, .90, .42), .115)):
        d = np.array(d) * (m, 1, 1)
        q = p + d / np.linalg.norm(d) * l * H
        T.trait([p, q], [r, r * .88])
        T.masses(q, r * .98)
        p, r = q, r * .88
    for k in range(5):                                               # plis de la paume
        V.trait([P(-.12 + .05 * k, .52 + .012 * k, .085), P(-.02 + .05 * k, .50 + .03 * (k % 2), .095)], [.4, .4])
    _vider(T, V)
    c = Chantier(b)
    bras = lambda y: np.interp(y / H, [-.12, .16, .40], [.125, .10, .088]) * H
    T.deformer(.35, 5, g)
    fente = np.abs(fbm(*T.xyz(), H * .22, 3, g + 5)) < .012 + .10 / H
    T.D[fente & (T.D > -1.2) & (T.D <= 0)] = 9
    _tailler(T, s["mur"], g, .08)
    _tailler(E, s["taille"], g + 1, .3)
    for y0, ep in ((.10, 1.4 + H * .012), (.30, 1.4 + H * .018)):
        d = c.r - bras(y0 * H) - .2
        c.poser((d <= 1.6) & (d > -1.5) & (np.abs(c.y - y0 * H) <= ep), ACCENT)
        c.poser((d <= 1.6) & (d > .3) & (np.abs(c.y - y0 * H) <= ep - 1.6) & (np.floor(c.a * 12 / TAU * 2) % 2 == 0), RUNE)
        c.poser((d <= 2.3) & (d > -1.5) & (np.abs(np.abs(c.y - y0 * H) - ep) < .5), TAILLE)
    o = P(.0, .865, .135)
    O.masses(o, H * .088 + .5)
    L.masses(o, H * .045 + .5)
    O.peindre([f"{q}_stained_glass" for q in s["vitre"]], lambda k: .05 + .75 * k.t + .4 * k.bruit(6, 2), mode="vide", grain=.5, graine=g)
    L.peindre(RUNE, graine=g)
    c.poser((c.r < H * .36) & (c.y <= H * .07 * np.exp(-((c.r - H * .13) / (H * .09)) ** 2) + 1.8 * fbm(c.x + 9, 0, c.z, 5, 2, g) - (c.r / (H * .36)) ** 2 * 2 + .8) & (c.y > -5), MUR, True)
    ruiner(b, ruine, g, gravats=.5, pas_moins=.6)
    _finir(b, s, g, .28, .14)
    habiller(b, s, g, .25, 0)


def _ecailles(p, pas, g):
    """Voronoï sur une surface : distance au bord et numéro de l'écaille."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(g)
    d = p[rng.permutation(len(p))]
    s = []
    for q in d:                                                      # tirage à distance minimale
        if all((q - r) @ (q - r) > pas * pas for r in s):
            s.append(q)
        if len(s) > 260:
            break
    e, i = cKDTree(np.array(s)).query(p, 2)
    return e[:, 1] - e[:, 0], i[:, 0]


SOLS = {"foret": ["grass_block", "moss_block", "grass_block", "podzol"], "automne": ["podzol", "coarse_dirt", "grass_block"], "cerisier": ["grass_block", "moss_block", "pink_terracotta"], "feerie": ["warped_nylium", "dark_prismarine", "warped_wart_block"], "givre": ["snow_block", "snow_block", "packed_ice"],
        "crepuscule": ["purple_terracotta", "purple_concrete", "magenta_terracotta"], "braise": ["crimson_nylium", "blackstone", "nether_wart_block"], "fauve": ["end_stone", "smooth_sandstone", "end_stone_bricks"], "savane": ["orange_terracotta", "coarse_dirt", "smooth_red_sandstone"], "abysse": ["sculk", "blue_terracotta", "sculk"],
        "pale": ["light_gray_wool", "white_terracotta", "light_gray_terracotta"]}
FLORE = {"foret": {"short_grass": 5, "fern": 3, "large_fern": 1, "azalea": .4, "flowering_azalea": .4, "oxeye_daisy": .5}, "automne": {"short_grass": 3, "fern": 3, "azalea": .3, "large_fern": .8}, "cerisier": {"short_grass": 4, "pink_tulip": 1, "allium": .6, "pink_petals[flower_amount=4]": 3}}


def _couvrir(b, m, th, g, epais=3):
    """Terre et sol du thème sur les cellules de m (masque), dessus compris."""
    b.a[m] = b.id("dirt" if th in ("foret", "automne", "cerisier") else SOLS[th][-1])
    haut = m.copy()
    haut[:, :-1] &= b.a[:, 1:] == 0
    i = np.nonzero(haut)
    x, y, z = (k + o for k, o in zip(i, b.o))
    q = SOLS[th]
    v = .5 + .9 * fbm(x, 0, z, 9, 2, g) + .25 * (blanc(x, y, z, g) - .5)
    b.a[i] = np.array([b.id(k) for k in q], np.uint16)[np.clip((v * len(q)).astype(int), 0, len(q) - 1)]


def _jardin(b, s, g, rng, zone, n, h, ruines=(), th=None, densite=.35):
    """Plante sur les dessus de sol : petites ruines d'abord, puis arbres, sous-bois, rochers et herbes. zone(x, z) -> booléen."""
    from .terrain import semer
    th, pl, sols = th or s["nature"], [], set(SOLS[th or s["nature"]])
    grands = ("chene_geant", "sequoia", "peuplier", "chene_geant") if th in ("foret", "automne", "givre", "cerisier") else ("chene_geant", "parasol", "saule", "champignon_disque")
    for _ in range(n * 40):
        k = len(pl)
        if k >= n:
            break
        ruine, grand = k < len(ruines), k < len(ruines) + n * .4
        e = h * (.62 if ruine else .34 if grand else .14)
        x, z = int(rng.integers(b.o[0] + 2, b.o[0] + b.dim[0] - 2)), int(rng.integers(b.o[2] + 2, b.o[2] + b.dim[2] - 2))
        if not zone(x, z) or any((x - u) ** 2 + (z - v) ** 2 < (e + f) ** 2 for u, v, f in pl):
            continue
        y = b.hauteur(x, z)
        if y is None or b.nom_en(x, y, z) not in sols:
            continue
        pl.append((x, z, e))
        if ruine:
            a = asset(ruines[k], max(10, int(h * .8)), s, g + k, ruine=.4)
        elif grand:
            a = asset(grands[k % 4], max(7, int(h * rng.uniform(.6, 1.15))), th, g + k)
        else:
            f = ("buisson", "rochers", "fougere", "buisson", "champignon_plat")[k % 5]
            a = asset(f, max(3, int(h * rng.uniform(.14, .30))), th, g + k)
        b.coller(a, x, y + (0 if ruine else 1), z, mode="remplacer" if ruine else "vide")
    if th in FLORE:
        semer(b, FLORE[th], densite, 6, sur=("grass_block", "moss_block", "podzol", "coarse_dirt"), graine=g, zone=np.vectorize(zone, otypes=[bool]))


@statue(1.35, 3, 6, haut=1.1)
def tortue_monde(b, H, s, rng, g, ruine=0.):
    """Tortue géante qui porte une forêt et un temple sur sa carapace d'écailles."""
    h = H * .62
    P = lambda x, y, z=0.: np.array([x * h, y * h, z * h])
    T, K, E, L, V = (Toile(b) for _ in range(5))                     # peau, carapace, ornements, yeux, vides
    x, y, z = T.xyz()
    X, Y, Z = x / h, y / h, z / h
    dome = np.sqrt((X / .92) ** 2 + ((Y - .36) / .50) ** 2 + (Z / 1.12) ** 2) - 1
    K.D[:] = np.maximum(dome, .34 + .05 * np.cos(np.arctan2(Z, X) * 9) - Y) * .5 * h
    bord = np.hypot(X / .92, Z / 1.12)
    K.forme(lambda *_: np.maximum(np.abs(Y - .37 + .22 * (bord - 1)) - .055, np.abs(bord - 1.03) - .13) * h * .9)                    # rebord évasé
    T.forme(lambda *_: np.maximum(np.sqrt((X / .84) ** 2 + ((Y - .40) / .24) ** 2 + (Z / 1.04) ** 2) - 1, Y - .42) * .24 * h)           # plastron
    for k in (-1, 1):
        for zz, av in ((.66, 1), (-.72, -1)):
            pied = P(k * .86, .02, zz + av * .10)
            T.trait([P(k * .55, .32, zz * .85), P(k * .82, .22, zz), pied], [.17 * h, .16 * h, .15 * h], k=1)
            for t in range(4):
                u = _dir(np.arctan2(av, k * .8) + (t - 1.5) * .38)
                E.trait([pied + u * .13 * h + (0, .02 * h, 0), pied + u * .215 * h - (0, .015 * h, 0)], [.028 * h + .3, .5])
    T.trait([P(0, .34, .95), P(.03, .46, 1.24), P(.02, .60, 1.42)], [.165 * h, .135 * h, .125 * h])
    T.masses([P(.02, .64, 1.52), P(.02, .60, 1.68), P(.02, .57, 1.79)], np.array([(.155, .135, .165), (.125, .10, .13), (.085, .07, .08)]) * h, k=.06 * h)
    for k in (-1, 1):
        T.trait([P(.02 + k * .10, .74, 1.46), P(.02 + k * .125, .725, 1.60), P(.02 + k * .08, .665, 1.74)], [.026 * h + .3] * 3)
        V.masses(P(.02 + k * .145, .665, 1.60), .034 * h + .3)
        L.masses(P(.02 + k * .125, .665, 1.60), .028 * h + .4)
        V.trait([P(.02 + k * .145, .565, 1.58), P(.02 + k * .10, .545, 1.76), P(.02, .54, 1.88)], [.4, .4, .4])
        V.masses(P(.02 + k * .03, .60, 1.87), .3 + .008 * h)
        E.trait([P(.02 + k * .09, .77, 1.42), P(.02 + k * .17, .88, 1.30), P(.02 + k * .19, .93, 1.16)], [.034 * h + .3, .026 * h + .3, .5])
    T.trait([P(0, .30, -1.0), P(.06, .16, -1.28), P(.14, .06, -1.46)], [.10 * h, .06 * h, .6])
    _vider(T, V)
    ride = lambda k: -.16 * (np.abs(((np.hypot(k.x / .9, k.z) * .7 + k.y * .7 + 1.5 * k.bruit(5, 4)) % max(4, h * .10)) - 1) < .9)
    T.deformer(.6, 4, g, crete=True)
    _tailler(T, s["mur"], g, .02, ride)
    i = np.nonzero((K.D <= .3) & (K.D > -3.2))
    p = np.stack([q + l for q, l in zip(i, K.lo)], 1).astype(float)
    e, num = _ecailles(p, h * .20 + 2, g)
    K.D[i] += np.where(e < 1.3 + h * .008, 1.15, -.35)
    v = np.zeros(K.D.shape, np.float32)
    v[i] = np.where(e < 2.6 + h * .012, -.30, .10 + .07 * (num % 3))
    _tailler(K, s["toit"], g + 1, .02, lambda k: v[k.x - K.lo[0], k.y - K.lo[1], k.z - K.lo[2]])
    _tailler(E, s["taille"], g + 2, .25)
    L.peindre(RUNE, graine=g)
    c = Chantier(b)
    _finir(b, s, g, .25, .1)
    habiller(b, s, g, 0, 0)
    # terre, sous-bois et petite ruine sur le haut de la carapace
    lib = c.y > h * (.62 + .30 * fbm(c.x, 0, c.z, h * .35, 3, g))
    som = (np.sqrt((c.x / (.92 * h)) ** 2 + ((c.y - .36 * h) / (.50 * h + 2.5 + 3 * fbm(c.x, 5, c.z, h * .25, 2, g))) ** 2 + (c.z / (1.12 * h)) ** 2) <= 1) & lib
    _couvrir(b, som & (b.a == 0), s["nature"], g)
    fils(b, int(h * 1.6), h * .22, _fil(s), s["phare"], rng, y_min=h * .22, serre=.6)
    _jardin(b, s, g, rng, lambda i, k: (i / (.92 * h)) ** 2 + (k / (1.12 * h)) ** 2 < .60, int(16 + H * .16), H * .36, ("temple_rond",))


def _fil(s):
    from .assets import THEMES
    return THEMES[s["nature"]]["fil"]


@famille(1.45, 2, 6, "bloc", 1.1)
def baleine_celeste(b, H, s, rng, g):
    """Baleine volante au dos couvert d'un jardin : ventre cannelé, nageoires, balanes de cristal, guirlandes de lumière."""
    h = H * .55
    P = lambda x, y, z=0.: np.array([x * h, y * h, z * h])
    T, N, L, V = (Toile(b) for _ in range(4))
    y0 = .62
    axe = [P(.10, y0 + .50, -2.15), P(.04, y0 + .22, -1.55), P(0, y0 + .02, -.75), P(0, y0, .15), P(0, y0 + .04, .95), P(0, y0 + .08, 1.60), P(0, y0 + .02, 2.05)]
    T.trait(axe, np.array([.05, .13, .33, .47, .47, .37, .17]) * h, n=60, t=(0, 1))
    T.masses(P(0, y0 - .12, 1.55), np.array([.33, .22, .50]) * h, k=.06 * h)                                                   # mâchoire
    for k in (-1, 1):
        N.trait([P(.10, y0 + .50, -2.08), P(.10 + k * .42, y0 + .60, -2.42), P(.10 + k * .86, y0 + .66, -2.52)], [.10 * h, .085 * h, .5])         # caudale
        N.trait([P(.10 + k * .15, y0 + .52, -2.12), P(.10 + k * .50, y0 + .60, -2.28), P(.10 + k * .86, y0 + .66, -2.52)], [.08 * h, .06 * h, .5])
        N.trait([P(k * .38, y0 - .18, .72), P(k * .86, y0 - .36, .42), P(k * 1.22, y0 - .34, -.06), P(k * 1.36, y0 - .26, -.34)], [.12 * h, .10 * h, .07 * h, .5])       # pectorales
        N.trait([P(k * .38, y0 - .18, .52), P(k * .80, y0 - .34, .20), P(k * 1.18, y0 - .33, -.16)], [.10 * h, .08 * h, .5])
        V.masses(P(k * .43, y0 - .01, 1.20), .045 * h + .3)
        L.masses(P(k * .385, y0 - .01, 1.20), .035 * h + .4)
        V.trait([P(k * .47, y0 - .06, 1.02), P(k * .41, y0 - .06, 1.55), P(k * .16, y0 - .06, 2.10)], [.5, .5, .5])
    N.trait([P(0, y0 + .40, -.70), P(0, y0 + .56, -.92), P(0, y0 + .60, -1.06)], [.07 * h, .05 * h, .5])
    _vider(T, V)
    T.deformer(.5, 6, g)
    rain = max(3., h * .075)
    _tailler(T, s["toit"], g, -.02, lambda k: .22 * k.bruit(h * .3, 4) - .12 * (k.bruit(2.5, 9) > .22))
    c = Chantier(b)
    x, y, z = T.xyz()
    bas = (T.D <= 0) & (y < y0 * h - .02 * h - .16 * h * np.clip(np.abs(x) / (.45 * h), 0, 1) + .03 * h * np.sin(z * .4)) & (z > -.9 * h)
    c.poser(bas & ((np.abs(x) % rain) >= 1.1), "calcite")
    c.poser(bas & ((np.abs(x) % rain) < 1.1), TAILLE)
    _tailler(N, s["toit"], g + 1, .10, mode="vide")
    L.peindre(RUNE, graine=g)
    for i in range(int(5 + h * .12)):                                # balanes
        z0, k = rng.uniform(-.6, 1.5) * h, rng.choice([-1, 1])
        a = rng.uniform(-.2, .75)
        p = np.array([k * np.cos(a) * .42 * h, y0 * h + np.sin(a) * .42 * h, z0])
        C = Toile(b)
        C.trait([p, p + np.array([k * np.cos(a), np.sin(a) + .3, 0]) * h * rng.uniform(.06, .13)], [h * .02 + .6, .5])
        C.peindre([f"{q}_stained_glass" for q in s["vitre"][1:]], lambda q: .1 + .8 * q.t, mode="vide", graine=g + i)
    habiller(b, s, g, .0, 0)
    fils(b, int(h * 1.5), h * .42, _fil(s), s["phare"], rng, serre=.7, y_min=0)
    dos = np.zeros(b.dim, bool)                                      # jardin
    dos[:, 1:] = (b.a[:, :-1] != 0) & (b.a[:, 1:] == 0)
    dos &= (y > (y0 + .20) * h) & (z > -.95 * h) & (z < 1.45 * h) & (np.abs(x) < h * (.30 + .10 * fbm(x, 0, z, h * .25, 2, g)))
    e = dos.copy()
    e[:, 1:] |= dos[:, :-1] & (b.a[:, 1:] == 0) & (fbm(x, 0, z, h * .3, 2, g + 3) > -.1)[:, 1:]
    _couvrir(b, e, s["nature"], g)
    _jardin(b, s, g, rng, lambda i, k: abs(i) < h * .26 and -.85 * h < k < 1.35 * h, int(12 + H * .14), H * .36, ("arches",))
