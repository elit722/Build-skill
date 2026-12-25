"""Lieux complets à poser d'un bloc : île volante, monument suspendu, épave, camp orque, chaumière, moulin, fontaine, arène.

    b = asset("chaumiere", 30, "mousse", graine=2)                # habitée
    b = asset("chaumiere", 30, "mousse", graine=2, ruine=.45)     # la même, abandonnée"""
from functools import partial

import numpy as np

from .archi import Mur, facades, lucarne, toit
from .assets import THEMES, _bloc_taille, _crane, _dir, _peindre_roche, asset, famille, fils
from .bruit import blanc, fbm
from .build import OPPOSE
from .chantier import ACCENT, ENDUIT, LUEUR, MUR, RUNE, TAILLE, TOIT, VERRE, Chantier, colonne, eboulis, habiller, ruiner, tenir
from .decor import banc, cheminee, table, tonneaux
from .statues import SOLS, _couvrir, _jardin
from .toile import Toile

TAU = 2 * np.pi
lieu = partial(famille, tenue="sol")


@famille(.74, 1, 9, "libre", 1.02)
def ile_volante(b, H, s, rng, g, ruine=.4, decor="temple_rond"):
    """Île volante : racines de roche en dents, prairie, bois, ruine, cascade de verre, îlots enchaînés."""
    th, T = THEMES[s["nature"]], Toile(b)
    ys, R = H * .56, H * .40
    x, y, z = T.xyz()

    def ile(cx, cz, y0, r, prof, k, relief):
        u, w = x[:, :1] - cx, z[:, :1] - cz
        a, q = np.arctan2(w, u), np.hypot(u, w)
        rr = r * (1 + .30 * fbm(np.cos(a) * 2 + k, 0, np.sin(a) * 2, 1.3, 3, g + k))
        t = np.clip(q / rr, 0, 1)
        haut = y0 + relief * (1 - t ** 3) * (.35 + fbm(u, k, w, r * .7, 3, g + 1 + k)) - 1.5 * t ** 6
        dents = .62 + .75 * np.clip(fbm(u, k + 9, w, max(3, r * .30), 2, g + 2 + k, crete=True) + .35, 0, 1.2)
        bas = y0 - prof * (1 - t ** 1.7) ** .8 * dents - 1.5
        d = np.maximum(np.maximum(y - haut, bas - y), (q - rr) * .8)
        T.D = np.minimum(T.D, d)
        return haut[:, 0], q[:, 0] <= rr[:, 0] - 1
    h0, dedans = ile(0, 0, ys, R, H * .50, 0, H * .10)
    ilots = []
    for i in range(4 + int(H > 50)):
        a, r = 2.399963 * i + g, H * rng.uniform(.05, .11) + 1.2
        p = _dir(a) * (R * 1.12 + r + H * .05) + (0, ys + rng.uniform(-.22, .16) * H, 0)
        ile(p[0], p[2], p[1], r, r * 2.6, 20 + i, 1.)
        ilots.append((p, r, a))
    T.deformer(1.2, 5, g, 3, True, 2.)
    _peindre_roche(T, th, g, H, 0)
    sol = np.zeros(b.dim, bool)                                      # couche de terre et de sol
    libre = b.a == 0
    for e in range(3):
        sol[:, :-1] |= (b.a[:, :-1] != 0) & (libre[:, 1:] if e == 0 else np.roll(sol, -1, 1)[:, 1:] | libre[:, 1:])[:, :b.dim[1] - 1]
    sol &= (y > ys - H * .34)
    _couvrir(b, sol, s["nature"], g)
    # source et cascade
    ac = rng.uniform(0, TAU)
    d = _dir(ac)
    for t in np.arange(0, R * 1.6, .5):
        p = np.round(d * t).astype(int)
        for k in (-1, 0, 1):
            q = p + np.round(_dir(ac + np.pi / 2) * k).astype(int)
            hq = b.hauteur(q[0], q[2])
            if hq is None or hq < ys - H * .2:
                continue
            b.poser(q[0], hq, q[2], "light_blue_stained_glass")
            b.poser(q[0], hq - 1, q[2], "prismarine" if blanc(*q, g) < .8 else "sea_lantern")
            bord = q
    for k in range(int(H * .55)):
        for u in (-1, 0, 1):
            q = np.round(bord + d * (1 + .02 * k) + _dir(ac + np.pi / 2) * u * (1 - k / (H * .8))).astype(int)
            if blanc(q[0], k, q[2], g) > (k / (H * .55)) ** 1.5:
                b.poser(q[0], int(ys) - k, q[2], ("light_blue", "white", "light_blue", "cyan")[int(blanc(q[0], k // 2, q[2], g + 1) * 4)] + "_stained_glass", si_vide=True)
    fils(b, int(H * 1.2), H * .22, th["fil"], th["lueur"], rng, serre=.8)
    _jardin(b, s, g, rng, lambda i, k: (i * i + k * k) < (R * .86) ** 2, int(9 + H * .12), H * .30, (decor,) if decor else ())
    for p, r, a in ilots:                                            # chaque îlot porte un petit arbre et tient par une chaîne
        y1 = b.hauteur(round(p[0]), round(p[2]))
        if y1 is not None and r > 2.4:
            b.coller(asset("chene_geant" if r > 4 else "buisson", max(4, int(r * 1.9)), s["nature"], g + int(r * 10)), round(p[0]), y1 + 1, round(p[2]), mode="vide")
        q0, q1 = p - _dir(a) * r * .8 - (0, 2, 0), _dir(a) * R * .85 + (0, ys - 5, 0)
        axe = "x" if abs(np.cos(a)) > abs(np.sin(a)) else "z"
        for v in np.linspace(0, 1, int(np.linalg.norm(q1 - q0) * 1.5)):
            m = np.round(q0 + (q1 - q0) * v - (0, r * .8 * np.sin(np.pi * v), 0))
            b.poser(*m, f"chain[axis={axe}]", si_vide=True)


@famille(.50, 3, 7, "libre", 1.05)
def monument_flottant(b, H, s, rng, g, ruine=.2):
    """Monolithe suspendu au-dessus d'un cercle de runes : obélisque fendu, anneaux inclinés, griffes de pierre, éclats en orbite."""
    c = Chantier(b)
    y0 = c.gradins(c.o8, H * .38, 3)
    sol, r = c.y == y0 - 1, c.r / H
    c.poser(sol & (np.abs(r - .30) < .012 + .4 / H), RUNE)
    c.poser(sol & (np.abs(r - .20) < .012 + .4 / H), ACCENT)
    c.poser(sol & (r < .30) & (r > .20) & (np.abs(((c.a * 8 / TAU) % 1) - .5) * TAU / 8 * c.r < .7), TAILLE)
    c.poser(sol & (np.abs(np.abs(c.x) + np.abs(c.z) - H * .20) < .8), RUNE)
    c.poser(sol & (np.abs(np.maximum(np.abs(c.x), np.abs(c.z)) - H * .142) < .5), RUNE)
    for i in range(6):                                               # griffes
        a = TAU * (i + .5) / 6
        T, d = Toile(b), _dir(a)
        l = 1 if i != g % 6 else .55
        pts = [d * H * .33 + (0, y0 - 2, 0), d * H * .40 + (0, H * .16, 0), d * H * .37 + (0, H * .32, 0), d * H * .25 + (0, H * .45, 0)]
        n = T.trait(pts[:3] if l < 1 else pts, [H * .040 + 1, H * .034 + .8, H * .022 + .6] + ([.6] if l == 1 else []), t=(0, l))
        T.peindre([MUR], graine=g)
        for k in range(2, len(n) - 1, 3):
            K = Toile(b)
            K.masses(n[k], H * .034 * (1 - .4 * k / len(n)) + 1.4)
            K.D = np.maximum(K.D, np.abs(K.xyz()[1] - n[k][1]) - .6)
            K.peindre(TAILLE)
        if l == 1:
            K = Toile(b)
            K.masses(n[-1], 1.1 + H * .008)
            K.peindre(RUNE)
    # monolithe en deux morceaux
    yc, hh, hb = H * .60, H * .39, H * .24
    lar = lambda v: H * .085 * np.where(v > 0, np.clip(1 - np.clip(v / hh, 0, 1) ** 1.6, 0, 1) * .85 + .15, 1 - np.clip(-v / hb, 0, 1) ** 1.15) + .3
    v = c.y - yc
    fente = v - H * .03 - .28 * c.x + 1.2 * fbm(c.x, 0, c.z, 5, 2, g)
    for sg, dx in ((1, round(H * .022)), (-1, 0)):
        o = np.maximum(np.maximum(np.abs(c.x - dx), np.abs(c.z)), (np.abs(c.x - dx) + np.abs(c.z)) * .7071)
        m = (o <= lar(v)) & (v < hh) & (v > -hb) & (sg * fente > 1.2 + H * .012)
        c.poser(m, MUR)
        c.poser(m & (o > lar(v) - 1) & (np.abs(np.abs(c.x - dx) - np.abs(c.z)) < 1.2), TAILLE)
        c.poser(m & (np.floor(v) % max(6, int(H * .13)) == 0), TAILLE)
        gl = blanc(np.floor((c.x - dx) + 50), np.floor(c.y / 1.), np.floor(c.z + 50), g) < .45
        c.poser(m & (o > lar(v) - 1) & (np.minimum(np.abs(c.x - dx), np.abs(c.z)) < H * .022 + .6) & gl & (np.floor(v) % max(6, int(H * .13)) > 1), RUNE)
        c.poser(m & (sg * fente < 2.6 + H * .012), RUNE)
    b.poser(round(H * .022), int(yc + hh), 0, ACCENT)
    c.poser((c.r < .6) & (c.y >= y0) & (v < -hb + 1), VERRE, True)
    # anneaux
    X, Y, Z = np.broadcast_arrays(c.x, c.y - yc + H * .02, c.z)
    for i, (R, inc, ax) in enumerate(((.27, .30, .4), (.345, -.42, 1.7), (.20, .85, 3.))[:3 if H > 34 else 2]):
        n = np.array([np.sin(inc) * np.cos(ax), np.cos(inc), np.sin(inc) * np.sin(ax)])
        p = X * n[0] + Y * n[1] + Z * n[2]
        q = np.sqrt(np.maximum(X * X + Y * Y + Z * Z - p * p, 0)) - R * H
        u = np.cross(n, (0, 0, 1.) if abs(n[2]) < .9 else (1., 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        th = np.arctan2(X * w[0] + Y * w[1] + Z * w[2], X * u[0] + Y * u[1] + Z * u[2])
        k = np.floor(th * 24 / TAU)
        m = (np.abs(p) < .75 + H * .006) & (np.abs(q) < 1.1 + H * .011) & (blanc(k, i, 0, g) > .12 * (ruine > 0))
        c.poser(m, ACCENT, True)
        c.poser(m & (k % 4 == 0) & (np.abs(q) < .8), RUNE)
    for i in range(int(12 + H * .15)):                               # éclats
        d = _dir(rng.uniform(0, TAU)) * H * rng.uniform(.38, .46) + (0, yc + rng.uniform(-.20, .30) * H, 0)
        K = Toile(b, d - 6, d + 6)
        _bloc_taille(K, d, H * rng.uniform(.006, .017) + .8, rng, 8, 1.6)
        K.peindre([MUR, TAILLE][i % 2], mode="vide")
    habiller(b, s, g, .3 * (ruine > 0), .1)


def _coque(t, v, L, D, B):
    """Demi-largeur de coque à la station t (-1 poupe, 1 proue) et à la hauteur v ; livet et quille."""
    ta, tr = np.clip(t, 0, 1), np.clip(-t, 0, 1)
    pont = B * np.where(t > 0, (1 - ta ** 2.6), 1 - .38 * tr ** 3)
    quille = D * (.55 * ta ** 5 + .30 * tr ** 6)
    livet = D * (1 + .24 * t * t + .22 * (t > .62) + .42 * (t < -.58))
    q = np.clip((v - quille) / np.maximum(livet - quille, 1), 0, 1.02)
    return pont * q ** (.42 + .55 * ta), livet, quille


@lieu(1.02, 4, 6)
def epave(b, H, s, rng, g, ruine=.45):
    """Épave échouée : coque bordée sur membrures, ponts crevés, château arrière, mâts brisés, voiles en lambeaux."""
    L, D, B = H * 1.55, H * .30, H * .25
    c = Chantier(b)
    x, y, z = np.broadcast_arrays(c.x, c.y, c.z)
    roulis, tangage = rng.choice([-1, 1]) * rng.uniform(.22, .34), rng.uniform(.04, .10)
    y1 = y + D * .16
    u = x * np.cos(tangage) + y1 * np.sin(tangage)
    v0 = -x * np.sin(tangage) + y1 * np.cos(tangage)
    v, w = v0 * np.cos(roulis) + z * np.sin(roulis), -v0 * np.sin(roulis) + z * np.cos(roulis)
    t = u / (L / 2)
    lb, livet, quille = _coque(t, v, L, D, B)
    d = np.abs(w) - lb
    ok = (np.abs(t) <= 1) & (v >= quille - .4) & (v <= livet)
    bordage = ok & (d <= .3) & (d > -1.1)
    c.poser(ok & (d <= -1.1), "air")
    c.poser(bordage, "oak_planks")
    c.poser(bordage & (np.floor(v) % 3 == 0), "stripped_oak_wood")
    fr = max(4, round(H * .10))
    membr = ok & (d <= -1.1) & (d > -2.3 - H * .008) & (np.floor(u) % fr == 0)
    c.poser(membr, "oak_wood")
    for h, bas in ((.52, -.9), (.98, -.60)):                          # ponts
        c.poser(ok & (np.abs(v - D * h) < .55) & (d <= -1.1) & (t < .88), "oak_planks")
        c.poser(ok & (np.abs(v - D * h + 1) < .55) & (d <= -1.1) & (np.floor(u) % fr == 0) & (t < .88), "oak_wood")
    c.poser(ok & (np.abs(v - D * .98) < .55) & (np.abs(w) < B * .3) & (np.abs(np.abs(t + .06) - .15) < .07), "air")                  # écoutilles
    for a0, a1, h in ((-1, -.58, 1.36), (.62, .97, 1.22)):             # gaillards
        c.poser(ok & (np.abs(v - D * h) < .55) & (d <= 0) & (t > a0) & (t < a1), "oak_planks")
    c.poser(ok & (np.abs(t + .58) < 1.2 / L) & (d <= 0) & (v > D) & (v < D * 1.36), "oak_planks")
    c.poser((np.abs(t) <= 1) & (np.abs(v - livet) < .6) & (d > -1.4) & (d <= 1.), "oak_wood")                       # lisse
    c.poser((np.abs(t) <= 1) & (np.abs(v - D * .80) < .5) & (d > -.5) & (d <= 1.2), "stripped_oak_wood")            # préceintes
    c.poser((np.abs(t) <= .99) & (v > livet) & (v <= livet + 1.4) & (np.abs(d + .3) < .6) & (np.floor(u) % 2 == 0), "oak_fence")
    c.poser((np.abs(w) < .7) & (np.abs(t) <= 1.01) & (v < quille + .8) & (v > quille - 1.6), "oak_wood")            # quille
    poupe = (np.abs(t + 1) < 1.6 / L) & (np.abs(w) < lb - 1.5) & (v > D * .85) & (v < livet - 1)
    c.poser(poupe & (np.floor(w) % 3 != 0) & (np.floor(v) % 4 != 0), VERRE)
    for k in (-1, 1):                                                # fanaux de poupe
        m = np.abs(u + L / 2 + .5) + np.abs(w - k * B * .5) + np.abs(v - D * 1.62) < 1.6
        c.poser(m, LUEUR)
    P = lambda uu, vv, ww=0.: _inverse(uu, vv, ww, roulis, tangage, D)
    N = Toile(b)
    N.trait([P(L * .44, D * 1.15), P(L * .64, D * 1.65)], [H * .016 + .7, .55])                                   # beaupré
    mats = []
    for t0, h, tombe in ((-.42, .50, False), (.02, .72, False), (.46, .40, True)):
        p, q = P(t0 * L / 2, 0), P(t0 * L / 2, D + h * H * (.55 if tombe else 1))
        N.trait([p, q], [H * .017 + .8, H * .010 + .55])
        mats.append((t0, h, tombe))
        if tombe:                                                    # le haut du mât est couché sur le pont
            N.trait([q, P(t0 * L / 2 + L * .16, D * 1.2, -np.sign(roulis) * B * 1.7)], [H * .012 + .6, .55])
    N.peindre("oak_wood")
    for t0, h, tombe in mats:                                        # vergues et voiles déchirées
        if tombe:
            continue
        for e, (f, larg) in enumerate(((.45, 1.45), (.82, 1.0))):
            vv, uu, lg = D + h * H * f, t0 * L / 2, B * larg
            c.poser((np.abs(v - vv) < .75) & (np.abs(u - uu - 1) < .75) & (np.abs(w) < lg), "stripped_oak_wood")
            bas = vv - h * H * .30
            gonfle = uu + 1.5 + 2.2 * np.sin(np.clip((vv - v) / (vv - bas), 0, 1) * np.pi)
            voile = (v < vv) & (v > bas + 2 * np.abs(np.sin(w * .5))) & (np.abs(w) < lg * .94) & (np.abs(u - gonfle) < .75)
            trou = fbm(w + 60 * e, v, 0, H * .13 + 2, 3, g + e) > .02 - .35 * ruine + .35 * (vv - v) / (vv - bas)
            c.poser(voile & ~trou, "white_wool", True)
            c.poser(voile & ~trou & (np.floor(w) % 5 == 0), "red_wool")
    m = (np.hypot(u - mats[1][0] * L / 2, w) < 2.4 + H * .012) & (np.abs(v - D - H * .72 * .93) < 1.6)              # hune
    c.poser(m & ((np.hypot(u, w) > 1.4 + H * .012) | (v < D + H * .72 * .93 - .6)), "oak_planks", True)
    # brèches
    for i in range(int(2 + 6 * ruine)):
        p = np.array([rng.uniform(-.75, .75) * L / 2, rng.uniform(.25, .95) * D, rng.choice([-1, 1]) * B * .85])
        r = H * rng.uniform(.05, .07 + .10 * ruine)
        m = np.sqrt((u - p[0]) ** 2 + (v - p[1]) ** 2 + (w - p[2]) ** 2) + 1.8 * fbm(x, y, z, 4, 2, g + i) < r
        c.poser(m & ~membr & (np.abs(w) > 1), "air")
    c.poser((y < -.5) & (np.hypot(x / (L * .52), z / (B * 1.5)) < 1), s["mousse_mur"][0], True)
    haut = 1.2 + 2.2 * fbm(x, 0, z, 9, 3, g) + H * .05 * np.exp(-(np.clip(np.abs(z) - B * .5, 0, None) / (H * .09)) ** 2) - 3 * np.clip(np.hypot(x / (L * .56), z / (B * 2.2)), 0, 1.5) ** 4
    b.a[(y <= haut) & (y > -4) & (b.a == 0) & (haut > -1)] = b.id("sand" if s["nature"] in ("fauve", "foret", "cerisier", "automne", "savane") else SOLS[s["nature"]][0])
    tonneaux(b, int(P(-L * .1, D)[0]), int(P(-L * .1, D)[1]) + 1, int(P(-L * .1, D)[2]), g, 5)
    for i in range(6):
        a = rng.uniform(0, TAU)
        p = (round(np.cos(a) * L * .45), round(np.sin(a) * B * 2))
        h = b.hauteur(*p)
        if h is not None and h < H * .15:
            b.poser(p[0], h + 1, p[1], ("barrel[facing=up]", "oak_planks", "oak_log[axis=x]", "barrel[facing=south]")[i % 4])
    tenir(b, 0)
    fils(b, int(H * .7), H * .16, ["chain"], None, rng, y_min=D)
    habiller(b, s, g, .2, .12)


def _inverse(u, v, w, roulis, tangage, D):
    """Repère du navire -> repère du build."""
    v0, z = v * np.cos(roulis) - w * np.sin(roulis), v * np.sin(roulis) + w * np.cos(roulis)
    return np.array([u * np.cos(tangage) - v0 * np.sin(tangage), u * np.sin(tangage) + v0 * np.cos(tangage) - D * .16, z])


def _pieu(b, p, q, r, bloc="oak_wood", pointe=True):
    T = Toile(b)
    T.trait([p, q], [r, r * .85] if not pointe else [r, r * .9, .5], n=max(4, int(np.linalg.norm(np.subtract(q, p)))))
    T.peindre(bloc, mode="vide")


def _palissade(b, R, H, rng, porte=np.pi / 2, haut=.16, trou=.0):
    """Cercle de pieux taillés en pointe, attachés par deux ceintures ; ouvert à l'angle porte."""
    n = int(TAU * R / 1.6)
    for i in range(n):
        a = TAU * i / n
        if abs((a - porte + np.pi) % TAU - np.pi) < 3.2 / R or rng.random() < trou:
            continue
        p, h = _dir(a) * R, H * haut * rng.uniform(.75, 1.2)
        q = p * (1 + rng.uniform(-.02, .05))
        for y in range(-1, int(h) + 1):
            b.poser(round(p[0] + (q - p)[0] * y / h), y, round(p[2] + (q - p)[2] * y / h), "oak_log[axis=y]" if i % 3 else "stripped_oak_log[axis=y]")
        b.poser(round(q[0]), int(h) + 1, round(q[2]), "oak_fence")


def _trophee(b, p, u, s_, g, rng):
    """Crâne cornu accroché à une façade."""
    T, V = Toile(b, np.array(p) - s_ * 5, np.array(p) + s_ * 5), Toile(b, np.array(p) - s_ * 5, np.array(p) + s_ * 5)
    _crane(T, V, p, u, s_, rng, .35, 2.2, 4)
    T.D = np.maximum(T.D, -V.D)
    T.peindre(["dripstone_block", "white_terracotta", "bone_block", "calcite"], lambda c: .55 + .3 * c.ny + .3 * c.bruit(4), graine=g)


@lieu(.46, 2, 6)
def tour_orque(b, H, s, rng, g, ruine=0.):
    """Tour de guet orque : quatre fûts inclinés, croisillons, deux plateformes, toit de peaux, trophée, palissade."""
    c = Chantier(b)
    e0, e1, y1, y2 = H * .24, H * .13, H * .34, H * .62
    pied = lambda y: e0 + (e1 - e0) * min(y / y2, 1.25)
    r = H * .018 + .7
    for sx in (-1, 1):
        for sz in (-1, 1):
            _pieu(b, (sx * e0, -2, sz * e0), (sx * pied(y2 * 1.32), y2 * 1.32, sz * pied(y2 * 1.32)), r)
    for y0, y3 in ((0, y1), (y1, y2)):                                # croisillons
        for k in range(4):
            a = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
            p, q = a[k], a[(k + 1) % 4]
            for (u, v), (h0, h1) in (((p, q), (y0 + 1, y3 - 1)), ((q, p), (y0 + 1, y3 - 1))):
                _pieu(b, (u[0] * pied(h0), h0, u[1] * pied(h0)), (v[0] * pied(h1), h1, v[1] * pied(h1)), .62, "stripped_oak_wood", False)
    for n, (y, l) in enumerate(((y1, pied(y1) + H * .05 + 1), (y2, pied(y2) + H * .09 + 1))):
        y = int(y)
        bord = l + 1.2 * (blanc(np.floor(c.x), 0, 0, g + n) - .5) * (np.abs(c.z) > np.abs(c.x)) + 1.2 * (blanc(0, 0, np.floor(c.z), g + n) - .5) * (np.abs(c.z) <= np.abs(c.x))
        c.poser((c.c <= bord) & (c.y == y), "oak_planks")
        c.poser((c.c <= l - 1) & (c.y == y - 1) & (c.x % 3 == 0), "oak_log[axis=z]")
        c.poser((c.c <= l) & (c.c > l - 1) & (c.y == y - 1), "stripped_oak_wood")
        trappe = (np.abs(c.x - (l - 4) * (1 - 2 * n)) <= 1) & (np.abs(c.z) <= 1)
        c.poser(trappe & c.entre(y - 1, y), "air")
        li = int(round(l - .5))
        for i in range(-li, li + 1):                                  # garde-corps de pointes, boucliers
            for sx, sz in ((i, li), (i, -li), (li, i), (-li, i)):
                if blanc(sx, n, sz, g) < .82:
                    b.poser(sx, y + 1, sz, "oak_fence")
                    if (i + li) % 3 == 0:
                        b.poser(sx, y + 2, sz, "oak_fence")
        for i in range(4 + 4 * n):                                   # défenses recourbées
            a = TAU * (i + .5) / (4 + 4 * n)
            p = _dir(a) * l * (1.05 if n else 1.1)
            T = Toile(b)
            T.trait([p + (0, y - 1, 0), p * 1.32 + (0, y + H * .015, 0), p * 1.42 + (0, y + H * .09, 0)], [H * .012 + .8, H * .010 + .6, .5])
            T.peindre(["white_terracotta", "bone_block", "calcite"], lambda k: .2 + .8 * k.t, mode="vide", graine=g)
        x0 = round((l - 4) * (1 - 2 * n))
        h0 = 0 if n == 0 else int(y1) + 1
        for v in range(h0, y + 1):                                   # échelle sur son montant
            b.poser(x0, v, -2, "oak_log[axis=y]", si_vide=True)
            b.poser(x0, v, -1, "ladder[facing=south]")
    # toit de peaux tendu sur perches
    yt, ht, l = int(y2 * 1.30), H * .98 - y2 * 1.30, pied(y2) + H * .10 + 1
    t = (c.y - yt) / ht
    q = c.o8 * .55 + c.r * .45
    rr = l * np.clip(1 - t, 0, 1) ** 1.35 + .35 * np.sin(c.a * 8) * (1 - t)
    peau = (t >= -.06) & (t <= 1) & (np.abs(q - rr) < .85 + .5 * (t < .1))
    c.hasard(peau, ["brown_wool", "white_wool", "brown_terracotta", "terracotta", "white_wool"], g, 5, .3)
    c.poser(peau & (np.abs(np.sin(c.a * 4)) < .10 + .35 / np.maximum(c.r, 1)), "stripped_oak_wood")
    c.poser((c.r < .8) & c.entre(y2, H), "oak_wood")
    for i in range(5):
        _pieu(b, (0, H * .90, 0), _dir(TAU * i / 5 + .3, 1.6) * H * .10 + (0, H * .90, 0), .6, "oak_wood", True)
    for sx in (-1, 1):                                               # étendards
        for u in range(int(H * .16)):
            b.poser(sx * round(pied(y2) + H * .05), int(y2) - 2 - u, round(pied(y2) + H * .09 + 2), "red_wool" if u % 5 else "white_wool", si_vide=True)
    _trophee(b, (0, y2 - H * .02, pied(y2) + H * .10 + 2), np.array([0, 0, 1.]), H * .034 + 1.1, g, rng)
    b.poser(0, int(y2) + 1, 0, "campfire[lit=true]")
    _palissade(b, H * .40, H, rng, trou=.04)
    fils(b, int(H * .35), H * .14, ["chain"], LUEUR, rng, y_min=y1 * .5, ecart=3)
    for i in range(3):
        a = rng.uniform(.5, 5.5) + np.pi / 2
        tonneaux(b, round(np.cos(a) * H * .30), 0, round(np.sin(a) * H * .30), g + i, 4)
    ruiner(b, ruine, g, gravats=.6)
    habiller(b, s, g, .15, .0)


@lieu(.95, 2, 6)
def hutte_orque(b, H, s, rng, g, ruine=0.):
    """Grande hutte orque : dôme de peaux cousues sur perches, côtes d'os à l'entrée, trophée, foyer, totem, palissade."""
    c = Chantier(b)
    R, h = H * .56, H * .74
    cote = 11
    d = np.hypot(c.r / R, np.clip(c.y, 0, None) / h) ** 1.0
    pli = .035 * np.cos(c.a * cote)
    peau = (d <= 1 + pli) & (d > 1 + pli - 1.5 / R) & (c.y >= 0)
    c.hasard(peau, ["brown_wool", "white_wool", "brown_terracotta", "white_wool", "terracotta"], g, 6, .25)
    c.poser(peau & (np.abs(((c.a * cote / TAU + .5) % 1) - .5) * TAU / cote * c.r < .55), "oak_wood")
    c.poser(peau & (np.floor(c.y) % max(5, int(H * .2)) == 2) & (c.y > 1), "oak_planks")
    c.poser((d <= 1.1) & (c.r < H * .09) & (c.y > h * .8), "air")                                                   # trou de fumée
    for i in range(cote):                                            # perches croisées au sommet
        a = TAU * i / cote
        _pieu(b, _dir(a) * H * .10 + (0, h * .92, 0), _dir(a + 2.7) * H * .13 + (0, h + H * .26 * rng.uniform(.6, 1.1), 0), .62)
    porte = (np.abs(c.x) < H * .10 + 1) & (c.z > 0) & (c.y < H * .27)
    c.poser(porte & peau, "air")
    for i in range(4):                                               # côtes en arche devant l'entrée
        z0, w0, h0 = R * .96 + i * (H * .085 + 1.6), H * (.17 - .012 * i) + 1.5, H * (.42 - .05 * i)
        for k in (-1, 1):
            T = Toile(b)
            T.trait([(k * w0, -2, z0), (k * w0 * 1.35, h0 * .55, z0), (k * w0 * .75, h0 * .98, z0 - 1), (k * .8, h0 * 1.12, z0 - 2)], [H * .012 + .65, H * .012 + .6, H * .008 + .5, .5])
            T.peindre(["dripstone_block", "white_terracotta", "bone_block", "calcite"], lambda q: .3 + .5 * q.t + .3 * q.bruit(4), graine=g)
    _trophee(b, (0, H * .55, R * .90), np.array([0, 0, 1.]), H * .042 + 1, g, rng)
    c.poser((c.r < R - 1.5) & (c.y == -1), "coarse_dirt")
    c.poser((c.r < R - 1.5) & (c.y == -1) & (fbm(c.x, 0, c.z, 5, 2, g) > .1), "brown_wool")
    for i in range(8):                                               # foyer, bancs, couches
        a = TAU * i / 8
        b.poser(round(np.cos(a) * 2), 0, round(np.sin(a) * 2), "stone_brick_slab[type=bottom]" if i % 2 else MUR)
        if i % 2 == 0 and i != 2:
            p = _dir(a) * R * .66
            b.boite((round(p[0]) - 1, 0, round(p[2])), (round(p[0]) + 1, 0, round(p[2])), "brown_wool")
            tonneaux(b, round(p[0] * 1.12), 0, round(p[2] * 1.12) - 2, g + i, 3)
    b.poser(0, 0, 0, "campfire[lit=true]")
    b.boite((0, 3, 0), (0, int(h * .85), 0), "chain[axis=y]")
    b.poser(0, 2, 0, "cauldron")
    for k in (-1, 1):                                                # totems et braseros
        x0, z0 = round(k * H * .40), round(R + H * .22)
        for y in range(0, int(H * .5)):
            b.poser(x0, y, z0, "oak_log[axis=y]" if y % 5 else "stripped_oak_log[axis=y]")
            if y % 5 == 0 and y:
                for dx in (-1, 1):
                    b.poser(x0 + dx, y, z0, "oak_stairs[facing=%s,half=top]" % ("east" if dx < 0 else "west"))
                b.poser(x0, y, z0 + 1, "red_wall_banner[facing=south]")
        _trophee(b, (x0, H * .5 + 1, z0), np.array([0, 0, 1.]), H * .020 + 1, g, rng)
        b.boite((k * round(H * .20), 0, z0), (k * round(H * .20), 1, z0), MUR)
        b.poser(k * round(H * .20), 2, z0, LUEUR)
        b.poser(k * round(H * .20), 3, z0, "oak_trapdoor[half=bottom]")
    _palissade(b, H * .90, H, rng, haut=.20, trou=.05)
    fils(b, int(H * .5), H * .16, ["chain"], LUEUR, rng, y_min=H * .25, ecart=3)
    ruiner(b, ruine, g, gravats=.4)
    habiller(b, s, g, .12, 0)


# -- maisons ------------------------------------------------------------------------------------------------------------

POT = "stripped_oak_log[axis=y]"


def _pan(m, h, rng, fen=.65, sable=True):
    """Pan de bois sur une façade (archi.Mur) : poteaux saillants, écharpes, fenêtres à volets et jardinières."""
    n = max(1, round((m.l - 1) / 4))
    us = np.round(np.linspace(0, m.l - 1, n + 1)).astype(int)
    m.boite(0, 0, 0, m.l - 1, h - 1, 0, ENDUIT)
    for v in (0, h - 1):
        m.boite(0, v, 1, m.l - 1, v, 1, "stripped_oak_log[axis=u]")
    for u in us:
        m.boite(u, 0, 1, u, h - 1, 1, POT)
    for a, z in zip(us[:-1], us[1:]):
        c, l = (a + z) // 2, z - a - 1
        if l >= 2 and rng.random() < fen:
            u0, u1 = (c, c) if l < 3 else (c, c + (l % 2 == 0)) if l < 4 else (c - (l % 2), c + 1)
            for u in range(u0, u1 + 1):
                m.boite(u, 2, 0, u, h - 3 if h > 5 else h - 2, 0, "glass_pane")
                m.poser(u, 1, 1, "rooted_dirt")
                m.poser(u, 1, 2, "oak_trapdoor[facing=ext,open=true,half=bottom]")
                m.poser(u, 2, 1, FLEURS[int(rng.integers(len(FLEURS)))])
                m.poser(u, h - 1 if h <= 5 else h - 2, 1, "oak_stairs[facing=int,half=top]")
            for u, f in ((u0 - 1, 0), (u1 + 1, 0)):
                if a < u < z:
                    m.boite(u, 2, 1, u, 3, 1, "oak_trapdoor[facing=ext,open=true,half=bottom]")
        elif l >= 2:
            k = rng.integers(3)
            for u in range(a + 1, z):
                t = (u - a - 1) / max(l - 1, 1)
                for q in ((t,), (1 - t,), (t, 1 - t))[k]:
                    m.poser(u, 1 + round(q * (h - 3)), 0, "oak_planks")


FLEURS = ("poppy", "azure_bluet", "fern", "pink_tulip", "oxeye_daisy", "allium")


def _interieur(b, x0, z0, x1, z1, y, rng, g, sorte="salle"):
    """Meubles le long des murs, table au milieu."""
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    if sorte == "salle":
        table(b, cx, y, cz, "oak")
        for k, e in enumerate(("bookshelf", "crafting_table", "barrel[facing=up]", "furnace[facing=south,lit=true]", "smoker[facing=south,lit=true]", "bookshelf")):
            if x0 + k <= x1:
                b.poser(x0 + k, y, z0, e, si_vide=True)
                if e == "bookshelf":
                    b.poser(x0 + k, y + 1, z0, e, si_vide=True)
        tonneaux(b, x1, y, z1, g, 3)
    else:
        for k in range(2):
            z = z0 + 3 * k
            if z + 1 <= z1:
                b.poser(x0, y, z, "red_bed[facing=west,part=head]", si_vide=True)
                b.poser(x0 + 1, y, z, "red_bed[facing=west,part=foot]", si_vide=True)
        b.poser(x0, y, z0 + 1, "oak_slab[type=top]", si_vide=True)
        b.poser(x0, y + 1, z0 + 1, "lantern", si_vide=True)
        b.poser(x1, y, z0, "chest[facing=west]", si_vide=True)
        b.poser(x1, y, z1, "bookshelf", si_vide=True)
        b.poser(x1, y + 1, z1, "bookshelf", si_vide=True)
    b.poser(cx, y, cz + 1, "brown_carpet", si_vide=True)


@lieu(.80, 7, 7)
def chaumiere(b, H, s, rng, g, ruine=0.):
    """Maison de conte : soubassement de pierre, pans de bois en encorbellement, toits creusés, aile, tourelle, lucarnes, jardinet."""
    k, p = max(4, round(H * .165)), max(6, round(H * .27))
    h1, h2, et = 5, 5, 1 + (H > 34)
    mx = rng.choice([-1, 1])
    # rez-de-chaussée
    b.boite((-k, -3, -p), (k, h1 - 1, p), MUR)
    b.boite((-k + 1, 0, -p + 1), (k - 1, h1 - 1, p - 1), "air")
    b.boite((-k + 1, -1, -p + 1), (k - 1, -1, p - 1), "oak_planks")
    for f, m in facades(b, -k, -p, k, p, 0).items():
        for u in range(m.l):
            m.poser(u, 0, 1, "stone_brick_stairs[facing=int]" if blanc(u, ord(f[0]), 0, g) < .8 else MUR)
            m.poser(u, -1, 1, MUR)
        for u in (0, m.l - 1):
            for v in range(h1):
                m.poser(u, v, 1 if v % 2 == 0 else 0, TAILLE)
                m.poser(u, v, 0, TAILLE)
        for u in range(3, m.l - 3, 4):
            if f != "south" or abs(u - m.l // 2) > 2:
                m.fenetre(u, 1, 2, 3, "glass_pane", "surbaisse", 0, TAILLE, None)
                m.boite(u, 0, 1, u + 1, 0, 1, "stone_brick_stairs[facing=int,half=top]")
                m.poser(u, 4, 1, "andesite_slab[type=bottom]")
                m.poser(u + 1, 4, 1, "andesite_slab[type=bottom]")
    # étages
    a, q = k + 1, p + 1
    y = h1
    for e in range(et):
        b.boite((-a, y, -q), (a, y, q), "oak_planks")
        b.boite((-a + 1, y + 1, -q + 1), (a - 1, y + h2, q - 1), "air")
        for f, m in facades(b, -a, -q, a, q, y).items():
            _pan(m, h2 + 1, rng)
            for u in range(m.l):
                m.poser(u, -1, 1 if e else 0, "oak_stairs[facing=int,half=top]" if u % 3 else "oak_log[axis=d]", si_vide=True)
        _interieur(b, -a + 1, -q + 1, a - 1, q - 1, y + 1, rng, g + e, "chambre")
        y += h2 + 1
    _interieur(b, -k + 1, -p + 1, k - 1, p - 1, 0, rng, g)
    haut = toit(b, -a, -q, a, q, y, TOIT, "z", 1.55, "chinois", "brick_stairs", "brick_slab", debord=2, pignon=ENDUIT, rive="oak_planks", faitage="brick_slab[type=bottom]")
    for z in (-q, q):                                                # pignons : œil rond et poutres
        f = Mur(b, (-a if z > 0 else a, y, z), "south" if z > 0 else "north", 2 * a + 1)
        hp = haut - y
        for v in range(1, hp - 1, 1):
            f.poser(a, v, 1, POT, True)
        for u in range(1, 2 * a, 1):
            if b.nom_en(*f.monde(u, 2, 0)) == ENDUIT:
                f.poser(u, 2, 1, "stripped_oak_log[axis=u]")
        f.boite(a - 1, 4, 0, a + 1, 5, 0, "yellow_stained_glass")
        f.boite(a, 4, 1, a, 5, 1, "oak_fence")
        for u in (a - 1, a + 1):
            f.poser(u, 3, 1, "oak_stairs[facing=int,half=top]")
    for z in np.round(np.linspace(-q * .5, q * .5, 1 + (q > 9))).astype(int):
        for sx, f in ((-1, "west"), (1, "east")):
            if sx != mx or abs(z) > 2:
                lucarne(b, sx * (a - 0), y + 1, int(z), f, 1, 3, a, ENDUIT, POT, TOIT, "glass_pane", "oak_trapdoor")
    # aile
    lw, pw = max(5, round(H * .17)), max(3, round(H * .115))
    x0, x1, zc = sorted((mx * k, mx * (k + lw + 2)))[0], sorted((mx * k, mx * (k + lw + 2)))[1], -round(p * .25)
    b.boite((x0, -3, zc - pw), (x1, h1, zc + pw), MUR, "vide")
    b.boite((min(mx * (k - 1), mx * (k + lw + 1)), 0, zc - pw + 1), (max(mx * (k - 1), mx * (k + lw + 1)), h1, zc + pw - 1), "air")
    b.boite((min(mx * k, mx * (k + lw + 1)), -1, zc - pw + 1), (max(mx * k, mx * (k + lw + 1)), -1, zc + pw - 1), "oak_planks")
    fw = "east" if mx > 0 else "west"
    for f, m in facades(b, x0, zc - pw, x1, zc + pw, 0).items():
        if f == OPPOSE[fw]:
            continue
        for u in range(2, m.l - 2, 4):
            m.fenetre(u, 2, 1, 2, "glass_pane", "plat", 0, None, "andesite_slab[type=top]", "stone_brick_stairs[facing=int]")
        for u in (0, m.l - 1):
            m.boite(u, 0, 0, u, h1, 0, TAILLE)
    toit(b, x0, zc - pw, x1, zc + pw, h1 + 1, TOIT, "x", 1.5, "chinois", "brick_stairs", "brick_slab", debord=1, pignon=ENDUIT, rive="oak_planks", faitage="brick_slab[type=bottom]")
    cheminee(b, mx * (k + lw - 1), h1, zc - 1, round(H * .42), MUR, 2, ruine == 0)
    # tourelle d'angle
    rt = max(2.6, H * .085)
    xt, zt = -mx * (k + 1), p - 1
    t = Chantier(b, xt, zt)
    ht = y + round(H * .10)
    t.poser((t.r <= rt + .6) & t.entre(-3, h1), MUR)
    t.poser((t.r <= rt + .3) & t.entre(h1 + 1, ht), ENDUIT)
    t.poser((t.r <= rt - 1) & t.entre(0, ht), "air")
    t.poser((t.r <= rt - 1) & ((t.y == -1) | (t.y == h1) | (t.y == h1 + h2 + 1)), "oak_planks")
    co = np.abs(((t.a * 6 / TAU) % 1) - .5) * TAU / 6 * t.r
    t.poser((t.r <= rt + .9) & (t.r > rt - .8) & t.entre(h1 + 1, ht) & (co > (TAU / 12 * t.r) - .75), POT)
    for yb in (h1, h1 + h2 + 1, ht):
        t.poser((t.r <= rt + 1.1) & (t.r > rt - .9) & (t.y == yb), "oak_planks")
    for i in range(6):
        for yb in range(h1 + 2, ht - 3, h2 + 1):
            t.baie_ronde(TAU * (i + .5) / 6, yb, .6, 3, rt - .9, rt + .4, "glass_pane", None)
    hc = max(6, H * .97 - ht)
    q_ = (t.y - ht - 1) / hc
    rc = (rt + 2.2) * np.clip(1 - q_, 0, 1) ** 1.45
    t.poser((q_ >= 0) & (q_ <= 1) & (t.r <= rc + .3) & (t.r > rc - 1.4), TOIT)
    t.biais((t.r <= rt + 3.1) & (t.r > rt + 1.9) & (t.y == ht + 1), TOIT)
    b.poser(xt, int(ht + 1 + hc), zt, "brick_wall")
    b.poser(xt, int(ht + 2 + hc), zt, "lightning_rod")
    # porche
    for u in (-2, 2):
        b.boite((u, -1, p + 3), (u, -1, p + 3), MUR)
        b.boite((u, 0, p + 3), (u, 3, p + 3), POT)
        b.poser(u, 3, p + 2, "oak_stairs[facing=south,half=top]", si_vide=True)
    toit(b, -2, p + 2, 2, p + 3, 4, TOIT, "z", 1., "droit", "brick_stairs", "brick_slab", debord=1, pignon=ENDUIT)
    b.boite((-1, -1, p + 1), (1, -1, p + 4), TAILLE)
    b.boite((0, 0, p), (0, 1, p), "air")
    b.poser(0, 0, p, "oak_door[facing=north,half=lower]")
    b.poser(0, 1, p, "oak_door[facing=north,half=upper]")
    b.boite((-1, 0, p), (-1, 2, p), POT)
    b.boite((1, 0, p), (1, 2, p), POT)
    b.poser(0, 2, p, "oak_planks")
    b.poser(0, 3, p + 2, "lantern[hanging=true]", si_vide=True)
    # jardinet
    c = Chantier(b)
    X, Z = round(H * .56), round(H * .58)
    cl = ((np.abs(c.x) == X) & (np.abs(c.z) <= Z)) | ((np.abs(c.z) == Z) & (np.abs(c.x) <= X))
    por = (np.abs(c.x) <= 1) & (c.z == Z)
    c.poser(cl & ~por & (c.y == 0) & (blanc(c.x, 0, c.z, g) < .94), "stone_brick_wall" if g % 2 else "oak_fence", True)
    c.poser(cl & ~por & (c.y == 0) & ((c.x + c.z) % 6 == 0), "stone_brick_wall")
    for u in (-2, 2):
        b.boite((u, 0, Z), (u, 1, Z), MUR)
        b.poser(u, 2, Z, "lantern")
    ch = (np.abs(c.x - 1.6 * np.sin(c.z * .35)) <= 1) & (c.z > p + 4) & (c.z <= Z) & (c.y == -1)
    c.hasard(ch, ["coarse_dirt", "packed_mud", "cobblestone", "stone"], g, 3, 1.)
    c.poser((np.abs(c.c) <= max(X, Z)) & (np.abs(c.x) <= X) & (np.abs(c.z) <= Z) & (c.y == -1), "grass_block", True)
    banc(b, mx * (k + 3), 0, p - 1, "south", 3, "oak")
    tonneaux(b, mx * (k + 2), 0, zc + pw + 2, g, 5)
    for i in range(3):                                               # potager
        z = -p - 4 - 2 * i
        if -z < Z - 1:
            c.poser((np.abs(c.x + mx * 2) <= k - 1) & (c.z == z) & (c.y == -1), "rooted_dirt")
            for x in range(-mx * 2 - k + 1, -mx * 2 + k):
                b.poser(x, 0, z, ("azalea", "fern", "oxeye_daisy")[i], si_vide=True)
    if ruine:
        ruiner(b, ruine, g, gravats=.7, pas_moins=.12)
        c.poser(b.masque("lantern", "campfire", "furnace", "smoker", "torch"), "air")
        v = b.masque("glass_pane", "yellow_stained_glass")
        c.poser(v & (blanc(c.x, c.y, c.z, g + 3) < .65), "air")
        i = np.argwhere(b.a == 0)
        i = i[(np.abs(i[:, 0] + b.o[0]) < k) & (np.abs(i[:, 2] + b.o[2]) < p) & (i[:, 1] + b.o[1] > 0) & (i[:, 1] + b.o[1] < y)]
        for q in i[rng.random(len(i)) < .012]:
            b.a[tuple(q)] = b.id("cobweb")
    habiller(b, s, g, .10 + .4 * (ruine > 0), .05 + .25 * ruine)
    if ruine:
        b.coller(asset("chene_geant", int(H * .75), s["nature"], g), -mx, -1, -2, mode="vide")
    for i, (x, z) in enumerate(((-mx * (X - 3), -Z + 4), (mx * (X - 3), Z - 4), (-mx * (X - 2), Z - 9))):
        b.coller(asset(("chene_geant", "buisson", "buisson")[i], (int(H * .5), 5, 4)[i], s["nature"], g + i), x, 0, z, mode="vide")
    from .terrain import semer
    semer(b, {"short_grass": 4, "fern": 1, "poppy": .4, "oxeye_daisy": .5}, .3, 6, sur=("grass_block",), graine=g)


@lieu(.54, 7, 10, haut=1.12)
def moulin(b, H, s, rng, g, ruine=0.):
    """Moulin à vent : tour talutée, galerie sur consoles, corps à pans de bois, calotte, ailes entoilées."""
    c = Chantier(b)
    yg, yc = round(H * .30), round(H * .66)
    R0, R1, R2 = H * .19 + 1, H * .155 + 1, H * .10 + 1
    ray = np.where(c.y <= yg, R0 + (R1 - R0) * np.clip(c.y / yg, 0, 1), R1 + (R2 - R1) * np.clip((c.y - yg) / (yc - yg), 0, 1))
    q = c.o8 * .6 + c.r * .4
    c.poser((q <= ray) & c.entre(-3, yg), MUR)
    c.poser((q <= ray) & c.entre(yg + 1, yc), ENDUIT)
    c.poser((q <= ray - 1.4) & c.entre(0, yc), "air")
    for y in [-1, *range(6, yc - 2, 7)]:
        c.poser((q <= ray - 1.2) & (c.y == y), "oak_planks")
    ar = np.abs(((c.a * 8 / TAU) % 1) - .5) * TAU / 8 * c.r
    c.poser((q <= ray + .8) & (q > ray - 1) & c.entre(yg + 1, yc) & (ar > TAU / 16 * c.r - .8), "stripped_oak_wood")
    c.poser((q <= ray + .8) & (q > ray - 1) & c.entre(-1, yg) & (ar > TAU / 16 * c.r - 1.0) & (np.floor(c.y / 2) % 2 == 0), TAILLE)
    for y in range(yg + 7, yc - 2, 7):
        c.poser((q <= ray + .8) & (q > ray - 1) & (c.y == y), "stripped_oak_wood")
        dia = np.abs((c.y - y + 7) - (ar * 2.2 + 1.5)) < .7
        c.poser((q <= ray) & (q > ray - 1) & c.entre(y - 6, y - 1) & dia, "oak_planks")
    for i in range(4):
        c.baie_ronde(TAU * i / 4 + np.pi / 2, 0 if i == 0 else 2, 1.1, 5 if i == 0 else 4, R0 - 2.6, R0 + 1, None if i == 0 else "glass_pane")
        for y in range(yg + 3, yc - 4, 7):
            c.baie_ronde(TAU * i / 4 + np.pi / 2, y, .6, 3, R2 - 2.6, R1 + .4, "glass_pane", "oak_planks")
    Rg = R1 + H * .07 + 2                                            # galerie
    c.poser((q <= Rg) & (q > R1 - 1) & (c.y == yg + 1), "oak_planks")
    c.poser((q <= Rg) & (q > Rg - 1) & (c.y == yg), "stripped_oak_wood")
    c.poser((q <= Rg) & (q > Rg - 1) & (c.y == yg + 2), "oak_fence")
    c.poser((q <= Rg) & (q > Rg - 1) & (c.y == yg + 3) & (ar > TAU / 16 * c.r - .8), "oak_fence")
    for i in range(16):
        a = TAU * i / 16
        _pieu(b, _dir(a) * (R1 - .3) + (0, yg - H * .09 - 1, 0), _dir(a) * (Rg - 1) + (0, yg - .4, 0), .55, "stripped_oak_wood", False)
    c.poser((q <= R1 + 2) & (np.abs(c.x) <= 1) & (c.z > 0) & c.entre(yg + 2, yg + 4) & (q > ray - 1.4), "air")
    c.poser((q <= R2 + 1.2) & (c.y == yc + 1), "oak_planks")           # calotte en carène
    hc = H * .20
    v = (c.y - yc - 1) / hc
    cal = np.hypot(c.x / (R2 + 1.4), c.z / (R2 + 2.8)) - np.clip(1 - np.clip(v, 0, 1) ** 1.9, 0, 1) ** .72
    c.poser((v >= 0) & (v <= 1) & (cal <= .06) & (cal > -.30), TOIT)
    c.poser((v >= 0) & (v <= 1) & (cal <= .06) & (np.abs(c.x) < .6), "stripped_oak_wood")
    b.poser(0, int(yc + 2 + hc), 0, "lightning_rod")
    # ailes
    yh, zh, L, w = yc + round(H * .055), round(R2 + 4.5), H * .44, H * .085 + 1
    c.poser((np.hypot(c.x, c.y - yh) < 1.4) & (c.z <= zh + 1) & (c.z > 0), "oak_wood")
    c.poser((np.hypot(c.x, c.y - yh) < .8) & (c.z == zh + 2), ACCENT)
    a0 = rng.uniform(.15, 1.3)
    for i in range(4):
        a = a0 + i * np.pi / 2
        u, t = np.cos(a) * c.x + np.sin(a) * (c.y - yh), -np.sin(a) * c.x + np.cos(a) * (c.y - yh)
        lon = L * (1 if not ruine or i != g % 4 else .45)
        plan = np.abs(c.z - zh) < .5
        aile = plan & (u > L * .16) & (u < lon) & (t > .6) & (t < w)
        latte = (np.floor(u) % 4 == 0) | (t > w - 1.1)
        c.poser(aile & ~latte & (fbm(u + 50 * i, t, 0, 7, 2, g) > -.9 + 1.0 * ruine), "white_wool", True)
        c.poser(aile & ~latte & (np.floor(u / 4) % 3 == 1) & (b.a != 0), "red_wool")
        c.poser(aile & latte, "oak_planks", True)
        c.poser(plan & (u > 0) & (u < lon) & (np.abs(t) < .75), "oak_wood")
    for k in (-1, 1):                                                # queue d'orientation
        _pieu(b, (k * R2 * .8, yc + 1, -R2 - 1), (0, yg + 2, -Rg + 1), .55, "oak_wood", False)
    # meules, sacs et abords
    c.poser((c.c <= round(H * .46)) & (c.y == -1) & (c.r < H * .47 + 2 * fbm(c.x, 0, c.z, 6, 2, g)), "grass_block", True)
    c.hasard((np.abs(c.x - 1.4 * np.sin(c.z * .4)) <= 1) & (c.z > R0) & (c.y == -1) & (c.r < H * .45), ["coarse_dirt", "packed_mud", "cobblestone"], g, 3, 1.)
    c.poser((np.hypot(c.x, c.z) < 1.6) & (c.y == 0), TAILLE)
    c.poser((np.hypot(c.x, c.z) < 1.2) & (c.y == 1), MUR)
    b.boite((0, 2, 0), (0, yc, 0), "oak_log[axis=y]")
    tonneaux(b, round(R0 + 2), 0, 3, g, 5)
    from .decor import charrette
    charrette(b, -round(R0 + 5), 0, 2, "south")
    b.boite((-1, 0, int(R0 + 1)), (1, 0, int(R0 + 2)), "stone_brick_stairs[facing=north]", "vide")
    ruiner(b, ruine, g, gravats=.6, pas_moins=.15)
    habiller(b, s, g, .08 + .35 * (ruine > 0), .06 + .2 * ruine)
    b.coller(asset("chene_geant", int(H * .36), s["nature"], g), -round(H * .34), 0, -round(H * .24), mode="vide")
    from .terrain import semer
    semer(b, {"short_grass": 4, "fern": 1, "poppy": .4, "oxeye_daisy": .5}, .3, 6, sur=("grass_block",), graine=g)


@lieu(.62, 2, 5)
def fontaine(b, H, s, rng, g, ruine=0.):
    """Fontaine à trois vasques : bassin en étoile, dauphins de pierre, jets de verre, bancs."""
    c = Chantier(b)
    R = H * .50
    et = c.r * (1 + .07 * np.cos(c.a * 8))
    c.gradins(et, R + 3.4, 1)
    c.poser((et <= R + 1.4) & (c.y == 0), MUR)
    c.poser((et <= R) & (et > R - 1.6) & c.entre(1, 1 + (H > 24)), TAILLE)
    yb = 1 + (H > 24)
    c.biais((et <= R + 1) & (et > R) & (c.y == yb), TAILLE, haut=True)
    c.poser((et <= R - 1.6) & c.entre(1, yb), "water")
    c.poser((et <= R - 1.6) & (c.y == 0) & (np.cos(c.a * 8) * .2 + .5 > c.r / R), ACCENT)
    c.poser((et <= R - 1.6) & (c.y == 0) & (np.floor(c.a * 8 / TAU * 2) % 4 == 0) & (np.abs(c.r - R * .7) < 1), LUEUR)
    for i, (y, r, ep) in enumerate(((.34, .30, .05), (.60, .19, .04), (.80, .10, .03))):      # vasques
        y0, r0 = round(H * y), r * H
        d = np.where(c.r <= r0, y0 - H * ep * 1.6 * np.sqrt(np.clip(1 - (c.r / r0) ** 2, 0, 1)), 1e3)
        c.poser((c.y >= d) & (c.y <= y0) & (c.r <= r0), TAILLE)
        c.poser((c.r <= r0 - 1.3) & (c.y == y0), "light_blue_stained_glass")
        c.poser((c.r <= r0 - 1.3) & (c.y == y0 - 1) & (c.y >= d), LUEUR if i == 0 else TAILLE)
        c.poser((c.r <= r0 + .5) & (c.r > r0 - .7) & (c.y == y0) & (np.floor(c.a * 16 / TAU) % 2 == 0), ACCENT)
        n = 8 if i == 0 else 6
        bas = yb if i == 0 else round(H * (.34, .60)[i - 1])
        for k in range(n):                                           # filets d'eau
            a = TAU * (k + .5) / n
            for y1 in range(bas + 1, y0 + 1):
                t = (y0 - y1) / (y0 - bas)
                q = _dir(a) * (r0 + .6 + H * .045 * t ** .5)
                b.poser(round(q[0]), y1, round(q[2]), "light_blue_stained_glass" if blanc(k, y1, i, g) < .7 else "white_stained_glass", si_vide=True)
    f = np.interp(c.y, [0, H * .08, H * .12, H * .30, H * .34, H * .44, H * .60, H * .80, H * .88], np.array([.12, .10, .055, .06, .10, .045, .06, .035, .03]) * H)
    c.poser((c.r <= f) & c.entre(1, H * .88), MUR)
    c.poser((c.r <= f + .7) & (c.r > f - .6) & c.entre(1, H * .88) & (np.floor(c.a * 8 / TAU * 2) % 4 == 0), TAILLE)
    T = Toile(b)
    T.trait([(0, H * .86, 0), (0, H * .93, 0), (0, H * 1.0, 0)], [H * .05 + .5, H * .035 + .4, .5])
    T.peindre(ACCENT)
    for i in range(4):                                               # poissons dressés
        a = TAU * i / 4
        d, T = _dir(a), Toile(b)
        T.trait([d * H * .12 + (0, yb + H * .02, 0), d * H * .19 + (0, yb + H * .07, 0), d * H * .17 + (0, yb + H * .16, 0), d * H * .23 + (0, yb + H * .21, 0)], [H * .026 + .6, H * .034 + .6, H * .022 + .4, .5])
        w = _dir(a + np.pi / 2)
        for k in (-1, 1):
            T.trait([d * H * .23 + (0, yb + H * .21, 0), d * H * .24 + w * k * H * .045 + (0, yb + H * .25, 0)], [.6, .5])
        T.peindre(TAILLE)
        a += np.pi / 4
        p = _dir(a) * (R + 5)
        b.poser(round(p[0]), 0, round(p[2]), MUR)
        b.poser(round(p[0]), 1, round(p[2]), "stone_brick_wall")
        b.poser(round(p[0]), 2, round(p[2]), LUEUR)
        b.poser(round(p[0]), 3, round(p[2]), "andesite_slab[type=bottom]")
    ruiner(b, ruine, g, pas_moins=.15)
    habiller(b, s, g, .10 + .3 * (ruine > 0), .06)


@lieu(1.75, 3, 5)
def arene(b, H, s, rng, g, places=12):
    """Arène à corne d'abondance : corne d'or géante pleine de coffres, socles de départ en cercle, colonnes rompues, caisses."""
    c = Chantier(b)
    R = H * 1.25
    sol = (c.y == -1) & (c.r <= R)
    c.poser((c.y <= -1) & (c.y > -3) & (c.r <= R + 2), MUR)
    c.poser(sol & (np.abs(((c.a * places / TAU) % 1) - .5) * TAU / places * c.r < 1.2), TAILLE)
    for q, m in ((.42, TAILLE), (.70, MUR), (.97, TAILLE)):
        c.poser(sol & (np.abs(c.r / R - q) < .025), m)
    c.poser(sol & (np.abs(c.r / R - .56) < .010) & (np.floor(c.a * 48 / TAU) % 2 == 0), RUNE)
    c.poser(sol & (c.r < R * .40) & (np.cos(c.a * 6) * .10 + .26 > c.r / R), ACCENT)
    c.biais((c.r > R + 1) & (c.r <= R + 2.2) & (c.y == -1), TAILLE)
    y0 = c.gradins(c.r, H * .52, 2)
    # corne
    T, V = Toile(b), Toile(b)
    axe = [(0, y0 + H * .27, H * .42), (0, y0 + H * .29, H * .10), (0, y0 + H * .33, -H * .22), (0, y0 + H * .56, -H * .44), (0, y0 + H * .84, -H * .30), (0, y0 + H * .86, -H * .08)]
    r = np.array([.30, .27, .20, .125, .065, .02]) * H
    n = T.trait(axe, r + .3, n=48)
    V.trait([(0, y0 + H * .28, H * .60), *axe[:3]], [r[0] - 1.2, r[0] - 1.6, r[1] - 1.7, r[2] - 2], n=30)
    T.D = np.maximum(T.D, -V.D)
    T.D = np.maximum(T.D, y0 - .5 - T.xyz()[1])
    T.peindre(ACCENT)
    T.peindre(TAILLE, seuil=-.9)
    for i in range(3, 46, 5):                                        # cerclages en spirale
        K = Toile(b)
        K.masses(n[i], np.interp(i / 47, np.linspace(0, 1, 6), r) + 1.3)
        d = n[min(i + 1, 47)] - n[i - 1]
        d /= np.linalg.norm(d)
        x, y, z = K.xyz()
        K.D = np.maximum(np.maximum(K.D, np.abs((x - n[i][0]) * d[0] + (y - n[i][1]) * d[1] + (z - n[i][2]) * d[2]) - .7), np.maximum(-V.D, y0 - .5 - y))
        K.peindre(TAILLE if i % 2 else MUR)
    K = Toile(b)
    K.masses(n[-1], 1.4 + H * .01)
    K.peindre(RUNE)
    for i in range(int(H * .9)):                                     # butin
        u, z = rng.normal(0, .11) * H, rng.uniform(.02, .66) * H
        y = y0 - 1
        while b.nom_en(round(u), y, round(z)) != "air" and y < y0 + H * .20:
            y += 1
        if y <= y0 + H * .14 and abs(u) < H * .22:
            b.poser(round(u), y, round(z), ("chest[facing=south]", "barrel[facing=up]", "hay_block[axis=y]", "gold_block", "barrel[facing=south]", "melon", "pumpkin", "oak_planks")[int(rng.integers(8))])
    for i in range(places):                                          # socles
        a = TAU * (i + .5) / places
        p = _dir(a) * R * .84
        k = Chantier(b, round(p[0]), round(p[2]))
        k.poser((k.r <= 2.3) & (k.y == 0), MUR)
        k.biais((k.r > 2.3) & (k.r <= 3.2) & (k.y == 0), TAILLE)
        k.poser((k.r <= 1.5) & (k.y == 1), TAILLE)
        k.poser((k.r < .6) & (k.y == 1), RUNE)
        a = TAU * i / places
        p = _dir(a) * R * .97
        h = round(H * rng.uniform(.16, .52)) + 3
        colonne(b, p[0], 0, p[2], max(h, 6), 2, casse=h - 1 if rng.random() < .6 else None, rng=rng)
        if i % 3 == 0:
            q = _dir(a + .13) * R * .56
            b.boite((round(q[0]), 0, round(q[2])), (round(q[0]) + 1, 1, round(q[2]) + 1), "oak_planks")
            tonneaux(b, round(q[0]) - 2, 0, round(q[2]), g + i, 4)
        if i % 3 == 1:
            q = _dir(a) * R * .60
            eboulis(b, q[0], q[2], 3.5, 3.5, graine=g + i)
    habiller(b, s, g, .3, .08)
