"""Petits objets qui donnent l'échelle et racontent la vie d'un lieu. Chaque fonction pose un objet, pied en (x, y, z), avec des variantes."""
import numpy as np

from .build import DROITE, FACES, OPPOSE


def _p(b, x, y, z, f, u, v, w, etat, si_vide=False):
    """u : à droite de la face, v : haut, w : devant. Les états acceptent {f} (face), {o} (opposée), {d} (droite), {g} (gauche)."""
    n, t = FACES[f], FACES[OPPOSE[DROITE[f]]]
    etat = etat.replace("{f}", f).replace("{o}", OPPOSE[f]).replace("{d}", OPPOSE[DROITE[f]]).replace("{g}", DROITE[f])
    etat = etat.replace("{ax}", "x" if n[0] else "z").replace("{at}", "z" if n[0] else "x")
    b.poser(x + u * t[0] + w * n[0], y + v, z + u * t[1] + w * n[1], etat, si_vide)


def dessin(b, x, y, z, f, objets):
    """objets : [(u, v, w, état), ...] dans le repère d'une face."""
    for u, v, w, e in objets:
        _p(b, x, y, z, f, u, v, w, e)


def lampadaire(b, x, y, z, f="south", hauteur=4, bois="dark_oak", lampe="lantern"):
    dessin(b, x, y, z, f, [(0, 0, 0, "cobblestone_wall"), *[(0, i, 0, f"{bois}_fence") for i in range(1, hauteur)],
                           (0, hauteur, 0, f"{bois}_fence"), (0, hauteur, 1, f"{bois}_fence"), (0, hauteur + 1, 0, f"{bois}_slab"),
                           (0, hauteur + 1, 1, f"{bois}_slab"), (0, hauteur - 1, 1, f"{lampe}[hanging=true]")])


def tonneaux(b, x, y, z, graine=0, n=4):
    """Tas de tonneaux, caisses, foin et marmites, serré contre un mur."""
    rng = np.random.default_rng(graine)
    sortes = ["barrel[facing=up]", "barrel[facing=south]", "barrel[facing=east]", "hay_block[axis=x]", "composter", "spruce_planks",
              "stripped_spruce_log[axis=x]", "barrel[facing=up]"]
    for i in range(n):
        u, w = (0, 0) if not i else rng.integers(-1, 2, 2)
        h = 1 + int(i < n // 2 and rng.random() < .5)
        for v in range(h):
            if b.nom_en(x + u, y + v, z + w) == "air":
                b.poser(x + u, y + v, z + w, sortes[rng.integers(len(sortes))])
        if b.nom_en(x + u, y + h, z + w) == "air" and rng.random() < .4:
            objet = ["lantern", "spruce_trapdoor[half=bottom,facing=north]", "potted_fern", "candle[candles=3,lit=true]"][rng.integers(4)]
            creux = b.nom_en(x + u, y + h - 1, z + w) == "composter"            # une lanterne ou une bougie n'y tient pas
            b.poser(x + u, y + h, z + w, "potted_fern" if creux and objet[0] in "lc" else objet)


def etal(b, x, y, z, f="south", largeur=5, toile=("red_wool", "white_wool"), bois="spruce", marchandises=None):
    """Étal de marché à toile rayée."""
    m = marchandises or ["melon", "pumpkin", "hay_block", "barrel[facing=up]", "honeycomb_block", "potted_red_tulip"]
    for u in (0, largeur - 1):
        for w in (0, 2):
            dessin(b, x, y, z, f, [(u, i, w, f"{bois}_fence") for i in range(3)])
    for u in range(largeur):
        t = toile[u % 2]
        dessin(b, x, y, z, f, [(u, 3, 0, t), (u, 3, 1, t), (u, 2 if u not in (0, largeur - 1) else 3, 2, t if u in (0, largeur - 1) else "air"),
                               (u, 3, 2, t), (u, 2, 3, f"{bois}_trapdoor[facing={{f}},half=top,open=true]")])
        if 0 < u < largeur - 1:
            dessin(b, x, y, z, f, [(u, 0, 2, f"{bois}_trapdoor[facing={{f}},half=bottom,open=true]"), (u, 0, 1, m[u % len(m)]), (u, 0, 0, "barrel[facing={f}]")])


def banc(b, x, y, z, f="south", largeur=3, bois="spruce"):
    dessin(b, x, y, z, f, [(u, 0, 0, f"{bois}_stairs[facing={{o}}]") for u in range(largeur)] +
           [(-1, 0, 0, f"{bois}_trapdoor[facing={{g}},open=true,half=bottom]"), (largeur, 0, 0, f"{bois}_trapdoor[facing={{d}},open=true,half=bottom]")])


def table(b, x, y, z, bois="spruce", couvert="candle[candles=2,lit=true]"):
    b.poser(x, y, z, f"{bois}_fence")
    b.poser(x, y + 1, z, f"{bois}_pressure_plate" if not couvert else f"{bois}_slab[type=bottom]")
    if couvert:
        b.poser(x, y + 1, z, f"{bois}_slab[type=top]")
        b.poser(x, y + 2, z, couvert)
    for f, (dx, dz) in FACES.items():
        b.poser(x + dx, y, z + dz, f"{bois}_stairs[facing={f}]", True)


def charrette(b, x, y, z, f="south", chargement="hay_block"):
    o = []
    for w in range(4):
        for u in (0, 1):
            o.append((u, 1, w, "spruce_slab[type=bottom]"))
            if chargement and w < 3:
                o.append((u, 2, w, chargement))
        o += [(-1, 1, w, "spruce_trapdoor[facing={g},open=true,half=bottom]"), (2, 1, w, "spruce_trapdoor[facing={d},open=true,half=bottom]")]
    for w in (0, 3):
        o += [(-1, 0, w, "dark_oak_trapdoor[facing={g},open=true,half=bottom]"), (2, 0, w, "dark_oak_trapdoor[facing={d},open=true,half=bottom]")]
    o += [(0, 0, 1, "spruce_fence"), (1, 0, 2, "spruce_fence"), (0, 1, 4, "spruce_fence"), (0, 0, 5, "spruce_fence")]
    dessin(b, x, y, z, f, o)


def puits(b, x, y, z, bois="dark_oak"):
    b.boite((x - 1, y - 3, z - 1), (x + 1, y - 1, z + 1), "cobblestone")
    b.boite((x, y - 2, z), (x, y - 1, z), "water")
    for i in range(-1, 2):
        for k in range(-1, 2):
            if i or k:
                b.poser(x + i, y, z + k, "mossy_cobblestone" if (i + k) % 2 else "cobblestone")
    for k in (-1, 1):
        for v in range(1, 4):
            b.poser(x, y + v, z + k, f"{bois}_fence")
        for i in (-1, 1):
            b.poser(x + i, y + 4, z + k, f"{bois}_stairs[facing={'east' if i < 0 else 'west'}]")
        b.poser(x, y + 4, z + k, f"{bois}_planks")
        b.poser(x, y + 5, z + k, f"{bois}_slab")
    for i in (-1, 1):
        b.poser(x + i, y + 4, z, f"{bois}_stairs[facing={'east' if i < 0 else 'west'}]")
    b.poser(x, y + 4, z, f"{bois}_planks")
    b.poser(x, y + 5, z, f"{bois}_slab")
    b.poser(x, y + 3, z, "chain[axis=y]")
    b.poser(x, y + 2, z, "chain[axis=y]")
    b.poser(x, y + 1, z, "cauldron")


def cheminee(b, x, y, z, hauteur, mat="bricks", large=2, fumee=True):
    """Souche de cheminée élargie en tête, avec feu de camp caché pour la fumée."""
    b.boite((x, y, z), (x + large - 1, y + hauteur - 1, z + large - 1), mat)
    from .finition import variante
    e = variante(mat, "stairs", b.v.blocs)
    w = variante(mat, "wall", b.v.blocs)
    h = y + hauteur - 1
    for i in range(-1, large + 1):
        for k in range(-1, large + 1):
            bord = [f for f, c in (("east", i < 0), ("west", i >= large), ("south", k < 0), ("north", k >= large)) if c]
            if bord and e:
                b.poser(x + i, h, z + k, f"{e}[facing={bord[0]},half=top]", True)
            if bord:
                continue
            if fumee and i == k == 0:
                b.poser(x, h, z, "campfire[lit=true]")
            else:
                b.poser(x + i, h + 1, z + k, w or mat)


def guirlande(b, p, q, lampe="lantern", mou=2, pas=4, corde="chain"):
    """Chaîne tendue entre deux points, qui pend, avec des lanternes."""
    p, q = np.array(p, float), np.array(q, float)
    n = int(max(abs(q[0] - p[0]), abs(q[2] - p[2]))) or 1
    axe = "x" if abs(q[0] - p[0]) >= abs(q[2] - p[2]) else "z"
    y_av = None
    for i in range(n + 1):
        t = i / n
        c = p + (q - p) * t
        y = int(round(c[1] - mou * 4 * t * (1 - t)))
        x, z = int(round(c[0])), int(round(c[2]))
        b.poser(x, y, z, f"{corde}[axis={axe}]", True)
        if y_av is not None and abs(y - y_av) > 1:
            for v in range(min(y, y_av) + 1, max(y, y_av)):
                b.poser(x, v, z, f"{corde}[axis=y]", True)
        if i % pas == pas // 2 and b.nom_en(x, y - 1, z) == b.nom_en(x, y - 2, z) == "air":
            b.poser(x, y - 1, z, f"{corde}[axis=y]")                            # rien ne tient sous un maillon couché
            b.poser(x, y - 2, z, f"{lampe}[hanging=true]" if "lantern" in lampe else lampe)
        y_av = y


def jardiniere(b, x, y, z, f="south", largeur=3, fleurs=("poppy", "azure_bluet", "oxeye_daisy", "fern"), bois="spruce", graine=0):
    rng = np.random.default_rng(graine + x * 31 + z)
    for u in range(largeur):
        dessin(b, x, y, z, f, [(u, 0, 0, "rooted_dirt"), (u, 0, 1, f"{bois}_trapdoor[facing={{f}},open=true,half=bottom]"),
                               (u, 1, 0, fleurs[rng.integers(len(fleurs))])])


def barque(b, x, y, z, f="south", bois="spruce"):
    dessin(b, x, y, z, f, [(0, 0, w, f"{bois}_slab[type=bottom]") for w in range(-2, 3)] +
           [(u, 0, w, f"{bois}_trapdoor[facing={{{'d' if u > 0 else 'g'}}},open=true,half=bottom]") for u in (-1, 1) for w in range(-1, 2)] +
           [(0, 0, 3, f"{bois}_stairs[facing={{f}},half=top]"), (0, 0, -3, f"{bois}_stairs[facing={{o}},half=top]")])
