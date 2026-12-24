"""Terrain : cartes de hauteur, érosion, rivières, îles flottantes, arbres sur mesure, rochers, végétation."""
import numpy as np
from numba import njit

from .bruit import blanc, fbm
from .matieres import Ctx, appliquer, axe_buche, melange
from .sdf import courbe, ellipsoide, revolution, tube, union


def grille(b):
    """(X, Z) de toutes les colonnes du build."""
    return np.meshgrid(np.arange(b.dim[0]) + b.o[0], np.arange(b.dim[2]) + b.o[2], indexing="ij")


def relief(b, base=0., amplitude=20., echelle=60., octaves=5, graine=0, crete=.5, deformation=.25):
    """Carte de hauteur. crete : part d'arêtes vives (0 collines, 1 montagnes). deformation : casse la régularité du bruit."""
    X, Z = grille(b)
    q = deformation * echelle
    x = X + q * fbm(X, 11, Z, echelle * .8, 2, graine + 31)
    z = Z + q * fbm(X, 57, Z, echelle * .8, 2, graine + 32)
    doux, vif = fbm(x, 0, z, echelle, octaves, graine), fbm(x, 0, z, echelle * 1.3, octaves, graine + 5, crete=True)
    return base + amplitude * ((1 - crete) * (doux * .9 + .35) + crete * np.maximum(vif, -.3))


def pic(b, x, z, hauteur, rayon, puissance=1.5):
    """Bosse radiale à ajouter ou à combiner avec np.maximum."""
    X, Z = grille(b)
    return hauteur * np.maximum(1 - np.hypot(X - x, Z - z) / rayon, 0) ** puissance


def bord(b, largeur=12, forme="rond", irregularite=.25, graine=0):
    """Masque 1 au centre, 0 au bord, pour que le relief retombe avant la limite du build."""
    X, Z = grille(b)
    cx, cz = b.o[0] + (b.dim[0] - 1) / 2, b.o[2] + (b.dim[2] - 1) / 2
    rx, rz = b.dim[0] / 2, b.dim[2] / 2
    if forme == "rond":
        d = (1 - np.hypot((X - cx) / rx, (Z - cz) / rz)) * min(rx, rz)
        d = d + irregularite * min(rx, rz) * (fbm(X, 3, Z, min(rx, rz) * .7, 3, graine + 9) - .25)
    else:
        d = np.minimum(rx - np.abs(X - cx), rz - np.abs(Z - cz))
    t = np.clip(d / largeur, 0, 1)
    return t * t * (3 - 2 * t)


@njit(cache=True)
def _gouttes(h, n, graine, erosion, depot, inertie, capacite):
    np.random.seed(graine)
    X, Z = h.shape
    for _ in range(n):
        x, z = np.random.random() * (X - 3) + 1, np.random.random() * (Z - 3) + 1
        dx = dz = 0.
        v, eau, sed = 1., 1., 0.
        for _ in range(60):
            i, k = int(x), int(z)
            u, w = x - i, z - k
            a, b, c, d = h[i, k], h[i + 1, k], h[i, k + 1], h[i + 1, k + 1]
            gx, gz = (b - a) * (1 - w) + (d - c) * w, (c - a) * (1 - u) + (d - b) * u
            y = (a * (1 - u) + b * u) * (1 - w) + (c * (1 - u) + d * u) * w
            dx, dz = dx * inertie - gx * (1 - inertie), dz * inertie - gz * (1 - inertie)
            l = np.hypot(dx, dz)
            if l < 1e-6:
                break
            dx, dz = dx / l, dz / l
            nx, nz = x + dx, z + dz
            if not (1 <= nx < X - 2 and 1 <= nz < Z - 2):
                break
            i2, k2 = int(nx), int(nz)
            u2, w2 = nx - i2, nz - k2
            y2 = (h[i2, k2] * (1 - u2) + h[i2 + 1, k2] * u2) * (1 - w2) + (h[i2, k2 + 1] * (1 - u2) + h[i2 + 1, k2 + 1] * u2) * w2
            dh = y2 - y
            cap = max(-dh, .02) * v * eau * capacite
            if sed > cap or dh > 0:
                q = min(dh, sed) if dh > 0 else (sed - cap) * depot
                sed -= q
            else:
                q = -min((cap - sed) * erosion, -dh)
                sed -= q
            h[i, k] += q * (1 - u) * (1 - w)
            h[i + 1, k] += q * u * (1 - w)
            h[i, k + 1] += q * (1 - u) * w
            h[i + 1, k + 1] += q * u * w
            v = np.sqrt(max(v * v - dh * .4, .01))
            eau *= .975
            x, z = nx, nz
    return h


def eroder(h, force=1., graine=1):
    """Érosion par ruissellement : creuse des ravins et étale des éboulis."""
    from scipy.ndimage import gaussian_filter
    e = _gouttes(np.array(h, np.float64), int(h.size * 1.2 * force), graine, .3, .3, .08, 5.)
    return gaussian_filter(e, .9)                      # efface les aiguilles d'un bloc


def terrasses(h, marche=4., nettete=.7):
    """Paliers (rizières, mesas, falaises étagées)."""
    t = h / marche
    f = t - np.floor(t)
    g = np.clip((f - nettete) / max(1 - nettete, 1e-3), 0, 1)
    return (np.floor(t) + g) * marche


def riviere(b, h, points, largeur=5., profondeur=3., berge=6., meandre=6., graine=0):
    """Creuse un lit le long de points [(x, z), ...] de l'amont vers l'aval. Renvoie (relief, niveau d'eau, NaN hors du lit)."""
    from scipy.spatial import cKDTree
    X, Z = grille(b)
    n = 200
    c = courbe([(p[0], 0, p[1]) for p in points], n)
    t = np.linspace(0, 1, n)
    c[:, 0] += meandre * fbm(t * 100, 0, 0, 22, 2, graine)
    c[:, 2] += meandre * fbm(t * 100, 50, 0, 22, 2, graine)
    ix = np.clip(np.round(c[:, 0] - b.o[0]).astype(int), 0, b.dim[0] - 1)
    iz = np.clip(np.round(c[:, 2] - b.o[2]).astype(int), 0, b.dim[2] - 1)
    fond = np.minimum.accumulate(h[ix, iz]) - 1                      # l'eau ne remonte jamais
    d, i = cKDTree(c[:, [0, 2]]).query(np.c_[X.ravel(), Z.ravel()], workers=-1)
    d, i = d.reshape(X.shape), i.reshape(X.shape)
    l = largeur * (.6 + .4 * t[i])
    niveau = np.floor(fond[i])
    lit = niveau - profondeur * np.maximum(1 - (d / l) ** 2, 0)
    k = np.clip((d - l) / berge, 0, 1)
    k = k * k * (3 - 2 * k)
    r = np.where(d <= l, np.minimum(h, lit), np.minimum(h, niveau + .5) * (1 - k) + h * k)
    r = np.where((d > l) & (d < l + 1.6), np.maximum(r, niveau), r)            # berge étanche
    return r, np.where(d <= l, niveau, np.nan)


def poser_relief(b, h, matiere, eau=None, bloc_eau="water", fond=None, masque=None, lit=None):
    """Remplit les colonnes sous la carte h avec une matière (normale et profondeur fournies : utiliser par_pente, peau, bandes).

    eau : hauteur (nombre ou carte, NaN = pas d'eau). lit : matière du fond sous l'eau. masque : colonnes à remplir."""
    from scipy.ndimage import gaussian_filter
    X, Z = grille(b)
    H = np.floor(h).astype(int)
    lo = b.o[1] if fond is None else fond
    m = np.ones(h.shape, bool) if masque is None else np.asarray(masque) > 0
    hl = gaussian_filter(h.astype(float), .8)
    gx, gz = np.gradient(hl)
    l = np.sqrt(gx ** 2 + gz ** 2 + 1)
    eau_c = None if eau is None else np.broadcast_to(np.asarray(eau, float), h.shape)
    noye = np.zeros(h.shape, bool) if eau_c is None else np.floor(np.nan_to_num(eau_c, nan=-1e9)) > H
    for y in range(lo, min(int(H[m].max()), b.o[1] + b.dim[1] - 1) + 1):
        for cond, mat in ((~noye, matiere), (noye, lit or matiere)):
            q = m & (H >= y) & cond
            if q.any():
                b.cellules(X[q], np.full(q.sum(), y), Z[q], mat, d=(y - h[q]).astype(np.float32), n=(-gx[q] / l[q], 1 / l[q], -gz[q] / l[q]))
    if eau_c is not None:
        E = np.floor(np.nan_to_num(eau_c, nan=-1e9)).astype(int)
        for i, k in np.argwhere(noye & m):
            b.boite((X[i, k], H[i, k] + 1, Z[i, k]), (X[i, k], E[i, k], Z[i, k]), bloc_eau, mode="vide")
    return H


def ile(b, centre, rayon, dessus, dessous, epaisseur=None, relief_haut=6., irregularite=.35, graine=0, pointes=9, sous=3.):
    """Île flottante : dessus habitable, dessous en stalactites décentrées. dessus et dessous : matières. Renvoie la carte du dessus (NaN hors île)."""
    cx, cy, cz = centre
    e = epaisseur or rayon * 1.1
    X, Z = grille(b)
    a = np.arctan2(Z - cz, X - cx)
    r = np.hypot(X - cx, Z - cz) / (rayon * (1 + irregularite * fbm(np.cos(a) * 20, np.sin(a) * 20, 0, 14, 3, graine) * 1.3))
    m = r < 1
    haut = cy + relief_haut * (fbm(X, 0, Z, rayon * .7, 4, graine + 1) + .15) * np.clip((1 - r) * 3, 0, 1)
    rng = np.random.default_rng(graine)
    ox, oz = rng.normal(0, rayon * .16, 2)                                    # masse décentrée
    corps = np.clip(1 - np.hypot(X - cx - ox, Z - cz - oz) / rayon, 0, 1)
    bas = e * .5 * corps ** .85
    crocs = np.zeros(X.shape)
    for _ in range(pointes):
        t, q = rng.uniform(0, 2 * np.pi), rng.uniform(0, .68) * rayon
        px, pz, l, w = cx + q * np.cos(t), cz + q * np.sin(t), e * rng.uniform(.25, .7) * (1.1 - q / rayon), rayon * rng.uniform(.14, .3)
        crocs = np.maximum(crocs, l * np.clip(1 - np.hypot(X - px, Z - pz) / w, 0, 1) ** 1.35)
    bas = np.minimum(bas + crocs, e) + 3. * np.clip(fbm(X, 9, Z, 9, 3, graine + 2, crete=True), 0, 1) + 1.5
    bas = cy - bas * np.clip((1 - r) * 4, .0, 1) - 1.5
    i, k = np.nonzero(m)
    for y in range(int(bas[m].min()), int(haut[m].max()) + 1):
        q = (haut[i, k] >= y) & (bas[i, k] <= y)
        if not q.any():
            continue
        x, z, ht, bs = X[i, k][q], Z[i, k][q], haut[i, k][q], bas[i, k][q]
        yy = np.full(len(x), y)
        top = ht - y < sous
        for sel, mat in ((top, dessus), (~top, dessous)):
            if sel.any():
                b.cellules(x[sel], yy[sel], z[sel], mat, d=np.minimum(y - ht, bs - y)[sel] if mat is dessous else (y - ht)[sel])
    return np.where(m, np.floor(haut), np.nan)


# -- arbres ---------------------------------------------------------------------------------------------------------

def arbre(b, x, y, z, hauteur=18, tronc=1.4, bois="oak_log", feuilles="oak_leaves", forme="rond", penche=.12, branches=None, racines=5,
          densite=1., graine=0, ecorce=None):
    """Arbre sur mesure : racines évasées, tronc courbe, branches vers la lumière, feuillage en masses séparées.

    forme : rond (chêne), etale (acacia, pin parasol), colonne (cyprès), conifere, pleureur, mort. feuilles : bloc ou {bloc: poids}."""
    rng = np.random.default_rng((int(graine) * 7919 + int(x) * 31 + int(z) * 17) & 0xFFFFFFFF)
    H = hauteur
    ang = rng.uniform(0, 2 * np.pi)
    dev = H * penche * np.array([np.cos(ang), np.sin(ang)])
    base = np.array([x, y, z], float)
    axe = [base, base + (dev[0] * .15, H * .3, dev[1] * .15), base + (dev[0] * .8, H * .62, dev[1] * .8), base + (dev[0], H * .92, dev[1])]
    if forme in ("conifere", "colonne"):
        axe = [base, base + (dev[0] * .2, H * .5, dev[1] * .2), base + (dev[0] * .3, H * .95, dev[1] * .3)]
    bois_f = [tube(axe, [tronc * 1.5, tronc, tronc * .75, max(tronc * .4, .55)])]
    for i in range(racines if tronc > 1 else 0):
        a = 2 * np.pi * (i + rng.uniform(-.3, .3)) / racines
        l = tronc * rng.uniform(2, 3.4)
        d = np.array([np.cos(a), 0, np.sin(a)])
        bois_f.append(tube([base + (0, tronc * 1.6, 0), base + d * l * .55 + (0, tronc * .35, 0), base + d * l + (0, -1.5, 0)],
                           [tronc * .8, tronc * .55, .5]))
    c = courbe(axe, 60)
    f = feuilles if not isinstance(feuilles, dict) else {f"{k}[persistent=true]" if k.endswith("leaves") else k: v for k, v in feuilles.items()}
    mat_f = melange(f, 5, graine) if isinstance(f, dict) else f + ("[persistent=true]" if f.endswith("leaves") else "")
    masses = []

    def touffe(p, rx, ry, g):
        """Masse de feuillage irrégulière : un cœur et des lobes décalés, jamais une boule nette."""
        n = int(np.clip(rx * 1.6, 3, 11))
        lobes = [ellipsoide(p, (rx * .78, ry * .8, rx * .78))]
        for j in range(n):
            a2, q2 = 2.399963 * j + rng.uniform(-.5, .5), rng.uniform(.45, .8)
            s = rng.uniform(.34, .58)
            lobes.append(ellipsoide(p + (np.cos(a2) * rx * q2, ry * rng.uniform(-.35, .55), np.sin(a2) * rx * q2), (rx * s, ry * s * 1.05, rx * s)))
        return union(lobes, k=1).bruiter(min(rx * .3, 1.9), max(rx * .55, 3), g, 3)

    if forme == "conifere":
        n = max(4, int(H / 2.6))
        for i in range(n):
            t = .2 + .8 * i / n
            p, r = c[min(int(t * 59), 59)], (H * .30) * (1 - t) ** .85 + 1.1
            p = p + (rng.normal(0, .35), 0, rng.normal(0, .35))
            masses.append(revolution(p, [(-r * .42, r), (0, r * .72), (r * .75, .4)]).bruiter(.9, 4, graine + i))
        masses.append(tube([c[-1] - (0, 2, 0), c[-1] + (0, H * .08 + 1, 0)], [1.2, .6]))
    elif forme == "colonne":
        masses.append(ellipsoide(base + (dev[0] * .2, H * .56, dev[1] * .2), (H * .13 + .8, H * .46, H * .13 + .8)).bruiter(1.1, 5, graine))
    else:
        nb = branches if branches is not None else max(4, int(H / 2.6))
        for i in range(nb):
            t = rng.uniform(.45, .95) if forme != "etale" else rng.uniform(.62, .97)
            p = c[int(t * 59)]
            a = 2.399963 * i + rng.uniform(-.4, .4)
            l = H * (rng.uniform(.26, .42) if forme != "etale" else rng.uniform(.38, .6)) * (1.25 - .55 * t)
            monte = {"rond": .55, "etale": .32, "pleureur": .5, "mort": .5}[forme] * l
            q = p + (np.cos(a) * l, monte, np.sin(a) * l)
            mil = (p + q) / 2 + (0, -monte * .12, 0)
            bois_f.append(tube([p, mil, q], [tronc * .5, tronc * .4, .5]))
            r = H * rng.uniform(.12, .17) + .8
            if forme == "mort":
                for s in (-1, 1):
                    q2 = q + (np.cos(a + s * .6) * l * .45, l * .3, np.sin(a + s * .6) * l * .45)
                    bois_f.append(tube([q, q2], [.55, .5]))
                continue
            ry = r * {"rond": .78, "etale": .42, "pleureur": .8}[forme]
            masses.append(touffe(q + (0, ry * .4, 0), r * 1.2, ry * 1.1, graine + i))
            if forme == "pleureur":
                for _ in range(9):
                    aa, rr = rng.uniform(0, 2 * np.pi), r * rng.uniform(.6, 1.15)
                    s = q + (np.cos(aa) * rr, 0, np.sin(aa) * rr)
                    masses.append(tube([s, s - (0, min(H * rng.uniform(.25, .5), s[1] - y - 2), 0)], [.75, .55]))
        if forme != "mort":
            r = H * .17 + .8
            masses.append(touffe(c[-1] + (0, r * .3, 0), r * 1.15, r * (.85 if forme != "etale" else .45), graine + 99))
    if masses:
        fe = union(masses)
        if densite < 1:
            brut = mat_f if callable(mat_f) else (lambda ctx, e=mat_f: appliquer(e, ctx))
            mat_f = lambda ctx: np.where(blanc(ctx.x, ctx.y, ctx.z, graine) < densite, brut(ctx), "air")       # noqa: E731
        b.sculpter(fe, mat_f, mode="vide")
    if bois.endswith(("log", "stem")) and tronc < 2.2:
        mat_b = axe_buche(bois)
    else:
        mat_b = ecorce or (bois.replace("_log", "_wood").replace("_stem", "_hyphae") if bois.endswith(("log", "stem")) else bois)
    b.sculpter(union(bois_f), mat_b, seuil=.05)


def rocher(b, x, y, z, rayon, mat, graine=0, aplati=.7):
    """Bloc erratique anguleux, enfoncé d'un tiers."""
    rng = np.random.default_rng(int(graine) & 0xFFFFFFFF)
    f = ellipsoide((x, y + rayon * aplati * .3, z), (rayon * rng.uniform(.8, 1.2), rayon * aplati, rayon * rng.uniform(.8, 1.2)))
    b.sculpter(f.bruiter(rayon * .35, rayon * 1.1, graine, 2, crete=True), mat)


def semer(b, plantes, densite=.25, echelle=9., sur=("grass_block", "moss_block", "podzol", "dirt", "coarse_dirt"), graine=0, zone=None):
    """Végétation en groupes. plantes : {bloc: poids} ; les plantes doubles (tall_grass, large_fern, rose_bush...) sont posées en deux moitiés.
    zone : fonction (x, z) -> booléens pour limiter l'endroit."""
    noms = b.noms()
    bon = np.isin(noms, sur)
    X, Z = grille(b)
    plein = b.a != 0
    som = np.where(plein.any(1), b.dim[1] - 1 - np.argmax(plein[:, ::-1], 1), -1)
    ii, kk = np.nonzero((som >= 0) & (som < b.dim[1] - 2))
    ok = bon[b.a[ii, som[ii, kk], kk]]
    ii, kk = ii[ok], kk[ok]
    x, z = X[ii, kk], Z[ii, kk]
    n = fbm(x, 0, z, echelle, 2, graine) * .5 + .5
    m = blanc(x, 1, z, graine) < densite * np.clip((n - .3) * 3.2, .04, 1.6)
    if zone is not None:
        m &= zone(x, z)
    ii, kk, x, z = ii[m], kk[m], x[m], z[m]
    y = som[ii, kk] + b.o[1] + 1
    if not len(x):
        return 0
    c = appliquer(melange(plantes, echelle * .7, graine + 4, grain=.4), Ctx(x, y, z))
    for a, bb, d, e in zip(x, y, z, c):
        nom = e.split("[")[0]
        if nom in ("tall_grass", "large_fern", "rose_bush", "peony", "lilac", "sunflower"):
            b.poser(a, bb, d, f"{nom}[half=lower]")
            b.poser(a, bb + 1, d, f"{nom}[half=upper]")
        else:
            b.poser(a, bb, d, e)
    return len(x)


def disperser(b, n, ecart, graine=0, sur=("grass_block", "moss_block", "podzol", "dirt"), zone=None, marge=6):
    """n points au plus, espacés d'au moins `ecart`, posés sur le sol choisi : [(x, y, z)] où planter arbres et rochers."""
    rng = np.random.default_rng(graine)
    bon, pts = set(sur), []
    for _ in range(n * 40):
        x = int(rng.integers(b.o[0] + marge, b.o[0] + b.dim[0] - marge))
        z = int(rng.integers(b.o[2] + marge, b.o[2] + b.dim[2] - marge))
        if any((x - p[0]) ** 2 + (z - p[2]) ** 2 < ecart ** 2 for p in pts) or (zone is not None and not zone(x, z)):
            continue
        y = b.hauteur(x, z)
        if y is not None and b.nom_en(x, y, z) in bon:
            pts.append((x, y + 1, z))
            if len(pts) == n:
                break
    return pts
