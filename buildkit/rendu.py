"""Rendu d'images sans le jeu : lancer de rayons sur la grille, avec les modèles et textures du jeu (voir modeles.py),
ombre du soleil, ombre de contact, lumière des blocs, verre et eau translucides, et quatre ambiances."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw

from .versions import forme, lire_etat

P = 1 / 16
_COTE = {"north": (0, 0, 0, 1, 1, .5), "south": (0, 0, .5, 1, 1, 1), "west": (0, 0, 0, .5, 1, 1), "east": (.5, 0, 0, 1, 1, 1)}


def _plaque(face, e):
    return {"north": (0, 0, 0, 1, 1, e), "south": (0, 0, 1 - e, 1, 1, 1), "west": (0, 0, 0, e, 1, 1), "east": (1 - e, 0, 0, 1, 1, 1)}[face]


def _bras(p, l, bas, haut, oui=("true", "low", "tall")):
    a, b = .5 - l / 2, .5 + l / 2
    r = []
    if p.get("north") in oui:
        r.append((a, bas, 0, b, haut, .5))
    if p.get("south") in oui:
        r.append((a, bas, .5, b, haut, 1))
    if p.get("west") in oui:
        r.append((0, bas, a, .5, haut, b))
    if p.get("east") in oui:
        r.append((.5, bas, a, 1, haut, b))
    return r


@lru_cache(None)
def boites(etat):
    """Pavés (x0, y0, z0, x1, y1, z1) d'un état. Un cube plein renvoie un seul pavé unité."""
    nom, p = lire_etat(etat)
    f = forme(nom)
    haut = p.get("half") in ("top", "upper") or p.get("type") == "top"
    if f == "slab":
        return [(0, 0, 0, 1, 1, 1)] if p.get("type") == "double" else [(0, .5, 0, 1, 1, 1) if haut else (0, 0, 0, 1, .5, 1)]
    if f == "stairs":
        b, s = _COTE[p.get("facing", "north")], p.get("shape", "straight")
        y0, y1 = (0, .5) if haut else (.5, 1)
        from .build import DROITE, GAUCHE
        base = (0, 1 - y1, 0, 1, 1 - y0, 1)
        if s == "straight":
            m = [b]
        else:
            c = _COTE[(GAUCHE if s.endswith("left") else DROITE)[p["facing"]]]
            if s.startswith("outer"):
                m = [tuple(max(u, v) for u, v in zip(b[:3], c[:3])) + tuple(min(u, v) for u, v in zip(b[3:], c[3:]))]
            else:
                m = [b, c]
        return [base] + [(x0, y0, z0, x1, y1, z1) for x0, _, z0, x1, _, z1 in m]
    if f == "fence":
        return [(.375, 0, .375, .625, 1, .625)] + _bras(p, 2 * P, 6 * P, 9 * P) + _bras(p, 2 * P, 12 * P, 15 * P)
    if f == "wall":
        return ([(.25, 0, .25, .75, 1, .75)] if p.get("up", "true") == "true" else []) + _bras(p, 6 * P, 0, 1 if "tall" in p.values() else 14 * P)
    if f in ("glass_pane", "stained_glass_pane", "bars") or nom == "iron_bars":
        return [(7 * P, 0, 7 * P, 9 * P, 1, 9 * P)] + _bras(p, 2 * P, 0, 1)
    if f == "fence_gate":
        return [(0, .3, .4375, 1, .95, .5625) if p.get("facing") in ("north", "south") else (.4375, .3, 0, .5625, .95, 1)]
    if f == "trapdoor":
        if p.get("open") == "true":
            return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p["facing"]], 3 * P)]
        return [(0, 13 * P, 0, 1, 1, 1) if haut else (0, 0, 0, 1, 3 * P, 1)]
    if f == "door":
        return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p.get("facing", "north")], 3 * P)]
    if f == "carpet" or nom in ("moss_carpet", "pale_moss_carpet", "leaf_litter", "pink_petals", "wildflowers", "lily_pad"):
        return [(0, 0, 0, 1, P, 1)]
    if nom == "snow":
        return [(0, 0, 0, 1, int(p.get("layers", 1)) / 8, 1)]
    if nom == "ladder" or f == "wall_sign":
        return [_plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p.get("facing", "north")], 2 * P)]
    if f in ("wall_banner", "banner", "sign", "hanging_sign"):
        if f == "wall_banner":
            x0, _, z0, x1, _, z1 = _plaque({"north": "south", "south": "north", "west": "east", "east": "west"}[p["facing"]], 2 * P)
            return [(max(x0, P), 0, max(z0, P), min(x1, 15 * P), 15 * P, min(z1, 15 * P))] if x1 - x0 > .5 else [(x0, 0, P, x1, 15 * P, 15 * P)]
        large = p.get("facing", "north") in ("north", "south") if "facing" in p else int(p.get("rotation", 0)) % 8 in (0, 1, 7)

        def pan(u0, y0, u1, y1):                                   # panneau vu de face, large selon x ou selon z
            return (u0, y0, 7 * P, u1, y1, 9 * P) if large else (7 * P, y0, u0, 9 * P, y1, u1)
        if f == "hanging_sign":
            return [pan(P, 0, 15 * P, 10 * P), pan(2 * P, 10 * P, 4 * P, 1), pan(12 * P, 10 * P, 14 * P, 1)]
        return [pan(P, 3 * P, 15 * P, 1), pan(7 * P, 0, 9 * P, 3 * P)] if f == "banner" else [pan(0, 9 * P, 1, 1), pan(7 * P, 0, 9 * P, 9 * P)]
    if nom == "decorated_pot":
        return [(P, 0, P, 15 * P, 1, 15 * P)]
    if nom in ("vine", "glow_lichen"):
        return [_plaque(k, P) for k in _COTE if p.get(k) == "true"] or [(0, 15 * P, 0, 1, 1, 1)]
    if f == "lantern" or nom == "bell":
        y = P if p.get("hanging") == "true" else 0
        return [(5 * P, y, 5 * P, 11 * P, y + 9 * P, 11 * P)] + ([(7 * P, .6, 7 * P, 9 * P, 1, 9 * P)] if y else [])
    if f == "chain" or nom.endswith(("end_rod", "lightning_rod")):
        a = p.get("axis") or {"up": "y", "down": "y", "north": "z", "south": "z"}.get(p.get("facing"), "x" if p.get("facing") else "y")
        return [{"x": (0, .42, .42, 1, .58, .58), "y": (.42, 0, .42, .58, 1, .58), "z": (.42, .42, 0, .58, .58, 1)}[a]]
    if f in ("torch", "candle", "sapling") or nom.startswith("potted") or nom == "flower_pot":
        return [(.4, 0, .4, .6, .65, .6)]
    if f == "button":
        return [(.35, .35, .35, .65, .65, .65)]
    if f == "pressure_plate":
        return [(P, 0, P, 15 * P, P, 15 * P)]
    if f in ("bed",) or nom in ("daylight_detector", "stonecutter"):
        return [(0, .1, 0, 1, .56, 1)]
    if nom in ("campfire", "soul_campfire"):
        return [(0, 0, 0, 1, .44, 1)]
    if nom in ("dirt_path", "grass_path", "farmland"):
        return [(0, 0, 0, 1, 15 * P, 1)]
    if nom == "water":
        return [(0, 0, 0, 1, 14 * P, 1)]
    if nom == "cactus":
        return [(P, 0, P, 15 * P, 1, 15 * P)]
    from .finition import est_plein
    if f == "leaves" or f in ("glass", "stained_glass") or est_plein(nom) or nom in ("ice", "slime_block", "honey_block"):
        return [(0, 0, 0, 1, 1, 1)]
    if f in ("chest", "head", "skull"):
        return [(P, 0, P, 15 * P, 14 * P, 15 * P)]
    from .couleurs import table
    if ":" in nom or table().get(nom, [0, 0, 0, 0])[3] > .9:
        return [(0, 0, 0, 1, 1, 1)]
    return [(.5, 0, .15, .56, .8, .85), (.15, 0, .5, .85, .8, .56)]     # plante en croix


@njit(cache=True)
def _texel(tex, t, niv, u, v, out):
    i, j = min(max(int(v * 16), 0), 15), min(max(int(u * 16), 0), 15)
    out[3] = tex[t, 0, i, j, 3]
    for q in range(3):
        out[q] = tex[t, niv, i, j, q]


@njit(cache=True)
def _pave(pv, mt, dc, fc, vr, q, ox, oy, oz, dx, dy, dz, t0):
    """Entrée du rayon dans le pavé q : (t, axe, côté, u, v). axe -1 : manqué. Coordonnées de cellule."""
    if vr[q] >= 2:                                        # pavé droit : pas de changement de repère
        a, b, c, d, e, f = ox, oy, oz, dx, dy, dz
    else:
        m = mt[q]
        a = m[0, 0] * ox + m[0, 1] * oy + m[0, 2] * oz + dc[q, 0]
        b = m[1, 0] * ox + m[1, 1] * oy + m[1, 2] * oz + dc[q, 1]
        c = m[2, 0] * ox + m[2, 1] * oy + m[2, 2] * oz + dc[q, 2]
        d = m[0, 0] * dx + m[0, 1] * dy + m[0, 2] * dz
        e = m[1, 0] * dx + m[1, 1] * dy + m[1, 2] * dz
        f = m[2, 0] * dx + m[2, 1] * dy + m[2, 2] * dz
    tn, tf, ax = -1e30, 1e30, -1
    for k, o, r in ((0, a, d), (1, b, e), (2, c, f)):
        lo, hi = pv[q, k], pv[q, k + 3]
        if abs(r) < 1e-12:
            if o < lo or o > hi:
                return 1e30, -1, 0, 0., 0.
            continue
        x, y = (lo - o) / r, (hi - o) / r
        if x > y:
            x, y = y, x
        if x > tn:
            tn, ax = x, k
        if y < tf:
            tf = y
    if tn > tf + 1e-9 or tn < t0 or ax < 0:
        return 1e30, -1, 0, 0., 0.
    r = (d, e, f)[ax]
    cote = 0 if r > 0 else 1
    h = fc[q, ax * 2 + cote]
    if h[0] < 0:
        return 1e30, -1, 0, 0., 0.
    x, y, z = a + d * tn, b + e * tn, c + f * tn
    if vr[q] % 2 == 1:                                    # uv verrouillé sur le monde
        X, Y, Z = ox + dx * tn, oy + dy * tn, oz + dz * tn
        if ax == 1:
            # axe vertical du modèle : reste vertical, sauf escaliers retournés (même dessin)
            return tn, ax, cote, X % 1., Z % 1.
        nx = abs(mt[q][ax, 0])
        return tn, ax, cote, (Z if nx > .5 else X) % 1., (1 - Y) % 1.
    x0, y0, z0, x1, y1, z1 = pv[q]
    if ax == 1:
        s = (x - x0) / max(x1 - x0, 1e-9)
        w = (z - z0) / max(z1 - z0, 1e-9) if cote else (z1 - z) / max(z1 - z0, 1e-9)
    elif ax == 0:
        s = (z - z0) / max(z1 - z0, 1e-9) if cote == 0 else (z1 - z) / max(z1 - z0, 1e-9)
        w = (y1 - y) / max(y1 - y0, 1e-9)
    else:
        s = (x1 - x) / max(x1 - x0, 1e-9) if cote == 0 else (x - x0) / max(x1 - x0, 1e-9)
        w = (y1 - y) / max(y1 - y0, 1e-9)
    n = int(h[5])
    if n == 1:
        s, w = w, 1 - s
    elif n == 2:
        s, w = 1 - s, 1 - w
    elif n == 3:
        s, w = 1 - w, s
    return tn, ax, cote, h[1] + s * (h[3] - h[1]), h[2] + w * (h[4] - h[2])


@njit(cache=True)
def _rayon(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, ox, oy, oz, dx, dy, dz, tmin, tmax, ombre, avant, res):
    """Premier texel visible. res reçoit u, v ; renvoie t, pavé, axe, côté, état. ombre : ignore les blocs translucides.
    avant : état translucide que l'on vient de traverser (ses faces internes ne comptent pas)."""
    X, Y, Z = a.shape
    t0, t1 = tmin, tmax
    for o, d, m in ((ox, dx, X), (oy, dy, Y), (oz, dz, Z)):
        if abs(d) < 1e-12:
            if o < 0 or o >= m:
                return -1.0, -1, -1, 0, 0
            continue
        u, v = -o / d, (m - o) / d
        if u > v:
            u, v = v, u
        t0, t1 = max(t0, u), min(t1, v)
    if t0 >= t1:
        return -1.0, -1, -1, 0, 0
    t = t0 + 1e-6
    prec = avant
    while t < t1:
        i, j, k = int(np.floor(ox + dx * t)), int(np.floor(oy + dy * t)), int(np.floor(oz + dz * t))
        if i < 0 or j < 0 or k < 0 or i >= X or j >= Y or k >= Z:
            return -1.0, -1, -1, 0, 0
        s = saut[i, j, k]
        if s > 1:
            t += (s - 1) * 0.999
            prec = 0
            continue
        c = a[i, j, k]
        if c and not (c == prec and plein[c] == 2) and not (ombre and plein[c] == 2):
            mt_, mq, ma, mc = 1e30, -1, -1, 0
            for q in range(deb[c], deb[c + 1]):
                tt, aa, cc, uu, vv = _pave(pv, mt, dc, fc, vr, q, ox - i, oy - j, oz - k, dx, dy, dz, tmin)
                if aa >= 0 and tt <= mt_ + 1e-7 and tt >= t - 2e-3:
                    ti = int(fc[q, aa * 2 + cc, 0])
                    al = tex[ti, 0, min(max(int(vv * 16), 0), 15), min(max(int(uu * 16), 0), 15), 3]
                    if al > (.5 if plein[c] != 2 or ombre else .02):
                        mt_, mq, ma, mc = tt, q, aa, cc
                        res[0], res[1] = uu, vv
            if mq >= 0:
                return mt_, mq, ma, mc, c
            prec = 0                         # passé à côté (au-dessus de l'eau, près d'une vitre) : on n'est pas dans la matière
        else:
            prec = c
        n = 1e30
        for o, d, q in ((ox, dx, i), (oy, dy, j), (oz, dz, k)):
            if d > 1e-12:
                n = min(n, (q + 1 - o) / d)
            elif d < -1e-12:
                n = min(n, (q - o) / d)
        t = max(n, t) + 1e-5
    return -1.0, -1, -1, 0, 0


@njit(cache=True)
def _propager(a, plein, source):
    """Lumière des blocs, comme en jeu : 1 de moins par case."""
    X, Y, Z = a.shape
    L = np.zeros((X, Y, Z), np.uint8)
    f = []
    for i in range(X):
        for j in range(Y):
            for k in range(Z):
                s = source[a[i, j, k]]
                if s:
                    L[i, j, k] = s
                    f.append((i, j, k))
    p = 0
    while p < len(f):
        i, j, k = f[p]
        p += 1
        l = L[i, j, k]
        if l <= 1:
            continue
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            x, y, z = i + dx, j + dy, k + dz
            if 0 <= x < X and 0 <= y < Y and 0 <= z < Z and plein[a[x, y, z]] != 1 and L[x, y, z] < l - 1:
                L[x, y, z] = l - 1
                f.append((x, y, z))
    return L


@njit(cache=True)
def _lueur(L, a, plein, x, y, z):
    """Lumière lissée entre les cases libres voisines."""
    X, Y, Z = L.shape
    x, y, z = x - .5, y - .5, z - .5
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    s = n = 0.
    for p in range(8):
        u, v, w = i + (p & 1), j + (p >> 1 & 1), k + (p >> 2)
        if 0 <= u < X and 0 <= v < Y and 0 <= w < Z and plein[a[u, v, w]] != 1:
            g = max(1 - abs(x - u), 0.) * max(1 - abs(y - v), 0.) * max(1 - abs(z - w), 0.) + 1e-4
            s += g * L[u, v, w]
            n += g
    return s / n / 15. if n > 0 else 0.


@njit(cache=True, parallel=True)
def _image(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, lum, L, O, D, amb, sol, sol_t, terre, pix, brume):
    """amb : direction du soleil (3), couleur du soleil, ciel haut, ciel bas, ambiance d'en haut, ambiance d'en bas, lueur."""
    H, W = O.shape[:2]
    out = np.empty((H, W, 3), np.float32)
    dirs = np.array([[.0, 1., .0], [.8, .5, .3], [-.8, .5, .3], [.3, .5, -.8], [-.3, .5, .8], [.6, .3, -.6], [-.6, .3, .6]])
    S, cs, haut, bas, ah, ab, cl = amb
    for y in prange(H):
        res, tx = np.zeros(2), np.zeros(4)
        for x in range(W):
            ox, oy, oz = O[y, x]
            dx, dy, dz = D[y, x]
            acc, reste = np.zeros(3), np.ones(3)
            tmin, avant = 0., 0
            for couche in range(6):
                t, q, ax, cote, c = _rayon(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, ox, oy, oz, dx, dy, dz, tmin, 1e6, False, avant, res)
                sur_sol = False
                if sol >= 0 and dy < -1e-6:
                    ts = (sol - oy) / dy
                    if ts > tmin and (q < 0 or ts < t - 1e-3):
                        i, k = int(np.floor(ox + dx * ts)), int(np.floor(oz + dz * ts))
                        if i < 0 or k < 0 or i >= terre.shape[0] or k >= terre.shape[1] or terre[i, k]:
                            t, sur_sol = ts, True
                f = min(max(.35 + dy * 1.1, 0.), 1.) ** .8
                sd = max(dx * S[0] + dy * S[1] + dz * S[2], 0.)
                ciel = bas + (haut - bas) * f + cs * (.12 * sd ** 24 + .05 * sd ** 5)
                if q < 0 and not sur_sol:
                    acc += reste * ciel
                    break
                nx = ny = nz = 0.
                if sur_sol:
                    ny = 1.
                    u, v = (ox + dx * t) % 1., (oz + dz * t) % 1.
                    ti = sol_t
                else:
                    s = -1. if cote == 0 else 1.
                    if vr[q] >= 2:
                        nx, ny, nz = s * (ax == 0), s * (ax == 1), s * (ax == 2)
                    else:
                        m = mt[q]
                        nx, ny, nz = m[ax, 0] * s, m[ax, 1] * s, m[ax, 2] * s
                        g = np.sqrt(nx * nx + ny * ny + nz * nz)
                        nx, ny, nz = nx / g, ny / g, nz / g
                    u, v = res[0], res[1]
                    ti = int(fc[q, ax * 2 + cote, 0])
                r = t * pix * 16 / max(abs(nx * dx + ny * dy + nz * dz), .25)            # texels par pixel
                niv = 0 if r < 1.2 else 1 if r < 2.4 else 2 if r < 4.8 else 3 if r < 9.6 else 4
                _texel(tex, ti, niv, u, v, tx)
                px, py, pz = ox + dx * t + nx * 2e-3, oy + dy * t + ny * 2e-3, oz + dz * t + nz * 2e-3
                ns = nx * S[0] + ny * S[1] + nz * S[2]
                if not sur_sol and vr[q] < 2 and pv[q, ax] == pv[q, ax + 3]:             # plante : lumière du dessus
                    ns = S[1] * .8
                o = 0.
                if ns > 0:
                    ta, aa, _, _, _ = _rayon(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, px, py, pz, S[0], S[1], S[2], 1e-3, 1e6, True, 0, res)
                    o = 1. if aa < 0 else 0.
                som = n = 0.
                for g in range(dirs.shape[0]):
                    ux, uy, uz = dirs[g]
                    l = ux * nx + uy * ny + uz * nz
                    if l < 0:
                        ux, uy, uz = ux - 2 * l * nx, uy - 2 * l * ny, uz - 2 * l * nz
                        l = -l
                    l += .1
                    n += l
                    ta, aa, _, _, _ = _rayon(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, px, py, pz, ux, uy, uz, 1e-3, 16., True, 0, res)
                    som += l * (1. if aa < 0 or ta < 0 else min(ta / 16., 1.) ** .7 * .75)
                som /= n
                gl = _lueur(L, a, plein, px + nx * .5, py + ny * .5, pz + nz * .5)
                e = ab + (ah - ab) * (.5 + .5 * ny)
                e = e * som + cs * max(ns, 0.) * o + cl * (gl ** 2.2 * (.4 + .6 * som))
                if not sur_sol and lum[c] > 0:
                    e = e + np.ones(3) * lum[c] / 15. * cl[0] * .55 + .35
                al = 1.
                if not sur_sol and plein[c] == 2:
                    al = min(tx[3], .97)
                    fr = (1 - min(abs(nx * dx + ny * dy + nz * dz), 1.)) ** 4
                    acc += reste * (haut * .7 + bas * .3) * (.05 + .75 * fr) * (ny > .5 or ny < -.5)
                    al = min(al + .5 * fr, .97)
                b = 1. - np.exp(-t * brume)
                for g in range(3):
                    acc[g] += reste[g] * al * ((tx[g] * e[g]) * (1 - b) + ciel[g] * b)
                    reste[g] *= (1 - al) * (.45 + .55 * tx[g] / max(tx[0], tx[1], tx[2], 1e-3))
                if al >= 1. or reste.max() < .03:
                    break
                tmin, avant = t + 1e-4, c
            out[y, x, 0], out[y, x, 1], out[y, x, 2] = acc[0], acc[1], acc[2]
    return out


# hauteur du soleil, décalage par rapport à la caméra, couleur du soleil, ciel haut, ciel bas, ambiance haut, bas, lueur des blocs
AMBIANCES = {
    "jour": (48, -43, (2.6, 2.4, 2.05), (.13, .30, .68), (.62, .76, .92), (.50, .62, .85), (.24, .22, .20), (1.1, .72, .36)),
    "couchant": (15, -62, (3.1, 1.55, .62), (.11, .17, .42), (.95, .50, .28), (.46, .46, .72), (.30, .20, .20), (2.0, 1.2, .52)),
    "nuit": (42, -50, (.13, .19, .36), (.006, .012, .04), (.03, .05, .11), (.075, .10, .20), (.03, .04, .08), (2.6, 1.5, .62)),
    "brume": (34, -40, (1.3, 1.25, 1.15), (.50, .58, .66), (.70, .75, .78), (.72, .78, .86), (.40, .40, .40), (1.4, .9, .45)),
    "abysse": (40, -45, (.80, 1.0, 1.55), (.05, .09, .25), (.20, .29, .54), (.27, .35, .64), (.10, .12, .22), (2.4, 1.4, .6)),
}
_LUM = {"glowstone": 15, "sea_lantern": 15, "lantern": 15, "torch": 14, "shroomlight": 15, "froglight": 15, "end_rod": 14, "campfire": 15,
        "lava": 15, "jack_o_lantern": 15, "beacon": 15, "fire": 15, "magma_block": 5, "redstone_lamp": 15, "candle": 12, "copper_bulb": 15,
        "crying_obsidian": 10, "glow_lichen": 7, "cave_vines": 14, "cave_vines_plant": 14, "amethyst_cluster": 5, "soul_lantern": 10,
        "soul_torch": 10, "soul_campfire": 10, "sea_pickle": 9, "conduit": 15}


def _lumiere(e):
    nom, p = lire_etat(e)
    k = max((k for k in _LUM if nom.endswith(k)), key=len, default=None)
    if not k or nom.startswith("unlit") or p.get("lit") == "false" or p.get("berries") == "false":
        return 0
    if k in ("redstone_lamp", "copper_bulb", "candle", "wall_candle") and p.get("lit") != "true":
        return 0
    return _LUM[k]


class Scene:
    """Build prêt à photographier. sol : pose un terrain plat au niveau 0 ; teinte_sol : bloc du dessus de ce terrain.
    socle : le build apporte son propre terrain, le sol plat ne commence qu'à ses bords ; socle="fond" : et il est à la
    hauteur du bloc le plus bas (cartes, biomes, sites entiers)."""

    def __init__(self, b, sol=True, teinte_sol="grass_block", socle=False):
        from scipy.ndimage import distance_transform_cdt, label
        from .modeles import Atlas, paves
        lo, hi = b.limites()
        self.o = np.asarray(b.o) + lo                       # coin bas de la scène, dans le repère du build
        self.a = np.ascontiguousarray(b.a[tuple(slice(l, h + 1) for l, h in zip(lo, hi))]).astype(np.int32)
        utiles, inv = np.unique(np.r_[0, self.a.ravel()], return_inverse=True)
        self.a = np.ascontiguousarray(inv[1:].reshape(self.a.shape).astype(np.int32))
        etats = [b.etats[u] for u in utiles]
        self.taille = np.array(self.a.shape, float)
        self.sol = float(max(-lo[1] - b.o[1], 0)) if sol else -1.
        if socle == "fond":
            self.sol = 0.
        n = int(min(max(self.sol, 1), self.a.shape[1]))
        zone, _ = label(np.pad(self.a[:, n - 1] == 0, 1, constant_values=True))
        self.terre = (zone == zone[0, 0])[1:-1, 1:-1]
        if socle:
            self.terre[:] = False
        d = distance_transform_cdt(np.pad(self.a, 1) == 0, "chessboard")[1:-1, 1:-1, 1:-1]
        i = np.argwhere((self.a != 0) & (d <= 1))
        ext = np.unique(np.concatenate([i[np.lexsort((i[:, k], i[:, m]))][np.r_[0, np.flatnonzero(np.diff(np.sort(i[:, m]))) + 1]]
                                        for k in range(3) for m in range(3) if k != m] + [i[:: max(1, len(i) // 20000)]]), axis=0)
        self.points = np.unique((ext[:, None] + np.array([[n >> k & 1 for k in range(3)] for n in range(8)])).reshape(-1, 3), axis=0).astype(float)
        if (self.points[:, 1] > self.sol).any():             # ce qui est sous le sol ne compte pas dans le cadrage
            self.points = self.points[self.points[:, 1] > self.sol]
        self.saut = np.minimum(d, 200).astype(np.int32)
        atlas = Atlas()
        blocs = [paves(e, atlas) if e not in ("air", "cave_air", "structure_void", "barrier", "light") else [] for e in etats]
        self.sol_t = blocs_sol(teinte_sol, atlas)
        self.deb = np.cumsum([0] + [len(x) for x in blocs]).astype(np.int64)
        tous = [q for x in blocs for q in x] or [(np.zeros(6), np.eye(3), np.zeros(3), np.full((6, 6), -1.), 0.)]
        self.pv, self.mt, self.dc, self.fc = (np.array([q[k] for q in tous], np.float64) for k in range(4))
        droit = np.array([np.allclose(q[1], np.eye(3)) and np.allclose(q[2], 0) for q in tous])
        self.vr = (np.array([q[4] for q in tous]).astype(np.int64) + 2 * droit)
        self.tex = atlas.niveaux()
        # 1 : cube opaque, 2 : translucide (verre teinté, eau, glace), 0 : le reste
        self.plein = np.zeros(len(etats), np.int32)
        for k, x in enumerate(blocs):
            al = np.concatenate([self.tex[int(t), 0, ..., 3].ravel() for q in x for t in q[3][:, 0] if t >= 0]) if x else np.zeros(1)
            nom = lire_etat(etats[k])[0]
            if x and (nom in ("water",) or ((al > .04) & (al < .96)).mean() > .3):
                self.plein[k] = 2
            elif len(x) and np.allclose(x[0][0], [0, 0, 0, 1, 1, 1]) and al.min() > .96 and droit[self.deb[k]]:
                self.plein[k] = 1
            elif nom == "grass_block":
                self.plein[k] = 1
        self.lum = np.array([_lumiere(e) for e in etats], np.int32)
        self.L = _propager(self.a, self.plein, self.lum)

    def vue(self, azimut=35., elevation=25., taille=(1200, 900), zoom=1., cible=None, ortho=False, ouverture=38., silhouette=False, distance=None,
            oeil=None, ambiance="jour", soleil=None, brume=None, exposition=1.):
        """azimut : 0 = on regarde la face sud, 90 = la face est. oeil=(x, y, z) en cellules pour une vue à hauteur de joueur.
        ambiance : jour, couchant, nuit, brume, abysse (nuit bleue). soleil : (azimut, hauteur) en degrés, sinon placé derrière l'épaule du photographe."""
        W, H = taille
        ss = 2 if W * H <= 1.3e6 else 1
        W, H = W * ss, H * ss
        az, el = np.radians(azimut), np.radians(elevation)
        c = self.taille / 2 if cible is None else np.asarray(cible, float)
        v = np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])
        if oeil is not None:
            oeil = np.asarray(oeil, float)
            v = (oeil - c) / np.linalg.norm(oeil - c)
        d = np.cross([0, 1., 0], v) if abs(v[1]) < .999 else np.array([np.cos(az), 0, -np.sin(az)])
        d /= np.linalg.norm(d)
        h = np.cross(v, d)
        f = np.tan(np.radians(ouverture) / 2)
        # cadrage sur les blocs réels, pas sur la boîte : l'ensemble est recentré tel qu'il apparaît, perspective comprise
        for _ in range(12 if cible is None and oeil is None else 0):
            u, w, p = (self.points - c) @ d, (self.points - c) @ h, (self.points - c) @ v
            r = 0. if ortho else max((np.abs(u) / f * H / W + p).max(), (np.abs(w) / f + p).max())
            k = 1. if ortho else r / (r - p)
            u, w = u * k, w * k
            c = c + d * (u.max() + u.min()) / 2 + h * (w.max() + w.min()) / 2
        coins = self.points - c
        u, w, p = coins @ d, coins @ h, coins @ v
        tx, ty = (np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2
        if ortho:
            e = max(np.abs(u).max(), np.abs(w).max() * W / H) * 1.04 / zoom
            r = np.linalg.norm(self.taille) + 10
            O = c + v * r + tx[None, :, None] * e * d + ty[:, None, None] * e * H / W * h
            D = np.broadcast_to(-v, O.shape).copy()
        else:
            if oeil is None:
                r = distance or max((np.abs(u) / f * H / W + p).max(), (np.abs(w) / f + p).max()) * 1.05 / zoom
                oeil = c + v * r
            D = -v + tx[None, :, None] * f * W / H * d + ty[:, None, None] * f * h
            D /= np.linalg.norm(D, axis=-1, keepdims=True)
            O = np.broadcast_to(oeil, D.shape).copy()
        hs, ds, *c_ = AMBIANCES[ambiance]
        if soleil:
            sa, se = np.radians(soleil[0]), np.radians(soleil[1])
        else:
            sa, se = az + np.radians(ds), np.radians(hs)
        S = np.array([np.sin(sa) * np.cos(se), np.sin(se), np.cos(sa) * np.cos(se)])
        amb = np.array([S, *c_], np.float64)
        if silhouette:
            t = _ombre_chinoise(self.a, self.saut, self.deb, self.plein, self.pv, self.mt, self.dc, self.fc, self.vr, self.tex, O.astype(np.float64), D.astype(np.float64))
            im = np.repeat(np.where(t, .08, 1.)[..., None], 3, -1)
        else:
            pix = 2 * f / H if not ortho else 0.
            br = brume if brume is not None else (.012 if ambiance == "brume" else .0006) * 100 / max(np.linalg.norm(self.taille), 60)
            im = _image(self.a, self.saut, self.deb, self.plein, self.pv, self.mt, self.dc, self.fc, self.vr, self.tex, self.lum, self.L, O.astype(np.float64),
                        D.astype(np.float64), amb, self.sol, self.sol_t, self.terre, pix, br)
        if ss > 1:
            im = im.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
        if not silhouette:
            im = im * .52 * exposition                                    # courbe de film : hautes lumières douces
            im = np.clip(im * (2.51 * im + .03) / (im * (2.43 * im + .59) + .14), 0, 1) ** (1 / 2.2)
        return Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))


def blocs_sol(nom, atlas):
    from .modeles import paves
    p = paves(nom, atlas)
    return int(p[0][3][3, 0])


@njit(cache=True, parallel=True)
def _ombre_chinoise(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, O, D):
    H, W = O.shape[:2]
    out = np.zeros((H, W), np.bool_)
    for y in prange(H):
        res = np.zeros(2)
        for x in range(W):
            t, q, _, _, _ = _rayon(a, saut, deb, plein, pv, mt, dc, fc, vr, tex, O[y, x, 0], O[y, x, 1], O[y, x, 2], D[y, x, 0], D[y, x, 1], D[y, x, 2],
                                   0., 1e6, False, 0, res)
            out[y, x] = q >= 0
    return out


VUES = {
    "trois_quarts": dict(azimut=35, elevation=22), "arriere": dict(azimut=215, elevation=30), "face": dict(azimut=0, elevation=4),
    "cote": dict(azimut=90, elevation=4), "dessus": dict(azimut=0, elevation=89.9, ortho=True), "joueur": "joueur",
}


def vues(b, dossier, taille=(1100, 825), noms=None, silhouette=True, face=0, coupe=None, socle=False, ambiance="couchant", plans=None):
    """Rend les vues de contrôle et une planche. face : azimut de la façade principale (0 = sud).
    plans : {nom: réglages de vue()}, gros plans propres au build ; `oeil` et `cible` y sont dans le repère du build.
    coupe : 'x' ou 'z', ajoute une vue de l'intérieur, build tranché en 0 sur cet axe. Renvoie les chemins."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    s, images = Scene(b, socle=socle), {}
    for n in noms or VUES:
        r = VUES[n]
        if r == "joueur":                                  # œil à 1,6 bloc du sol, à une distance où l'on voit l'ensemble sans tout écraser
            az = np.radians(face + 24)
            rayon = np.hypot(s.taille[0], s.taille[2]) / 2 + 6 + s.taille[1] * .35
            c = s.taille / 2
            pied = max(s.sol, 0)
            r = dict(oeil=(c[0] + np.sin(az) * rayon, pied + 1.6, c[2] + np.cos(az) * rayon),
                     cible=(c[0], pied + (s.taille[1] - pied) * .42, c[2]), ouverture=70)
        else:
            r = {**r, "azimut": r["azimut"] + face}
        images[n] = s.vue(taille=taille, **r)
    for n, r in (plans or {}).items():
        images[n] = s.vue(taille=taille, **{k: tuple(np.subtract(v, s.o)) if k in ("oeil", "cible") else v for k, v in r.items()})
    if ambiance:                                           # une vue d'ambiance : lumière chaude, lanternes allumées
        images[ambiance] = s.vue(azimut=face - 28, elevation=9, taille=taille, ambiance=ambiance, exposition=1.4 if ambiance == "nuit" else 1.)
    if silhouette:
        images["silhouette"] = s.vue(azimut=35 + face, elevation=8, taille=taille, silhouette=True)
    if coupe:
        c = b.calque()
        c.etats, c.a = b.etats, b.a.copy()
        k = "xyz".index(coupe)
        c.a[tuple(slice(max(int(-b.o[q]), 0), None) if q == k else slice(None) for q in range(3))] = 0
        images["coupe"] = Scene(c, sol=False).vue(azimut=90 if coupe == "x" else 0, elevation=8, taille=taille)
    chemins = []
    for n, im in images.items():
        chemins.append(dossier / f"{b.nom}_{n}.jpg")
        im.save(chemins[-1], quality=90)
    chemins.append(planche(images, dossier / f"{b.nom}_planche.jpg"))
    return chemins


def planche(images, sortie, colonnes=3, largeur=640):
    n = len(images)
    l0, h0 = next(iter(images.values())).size
    h = round(largeur * h0 / l0)
    lignes = -(-n // colonnes)
    p = Image.new("RGB", (colonnes * largeur, lignes * (h + 22)), (28, 30, 34))
    t = ImageDraw.Draw(p)
    for i, (nom, im) in enumerate(images.items()):
        x, y = i % colonnes * largeur, i // colonnes * (h + 22)
        p.paste(im.resize((largeur, h), Image.LANCZOS), (x, y + 22))
        t.text((x + 8, y + 5), nom.replace("_", " "), fill=(230, 230, 230))
    p.save(sortie, quality=90)
    return Path(sortie)
