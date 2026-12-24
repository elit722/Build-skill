"""Vrais modèles et textures du jeu, pour le rendu. Rien n'est copié dans le dépôt : les fichiers viennent du paquet npm
« minecraft-assets » au premier rendu, et restent dans le cache (BUILDKIT_CACHE, par défaut ~/.cache/buildkit).

Sans réseau, ou avec BUILDKIT_TEXTURES=0, le rendu se rabat sur la couleur moyenne des blocs."""
import json
import os
import sys
import tarfile
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .couleurs import ANCIENS_NOMS, TEINTE_HERBE, TEINTES, couleur
from .versions import lire_etat

PAQUET, VERSION = "https://registry.npmjs.org/minecraft-assets/-/minecraft-assets-1.19.0.tgz", "26.1"
FACES = ("west", "east", "down", "up", "north", "south")          # axe * 2 + (1 si côté positif)
_MODERNES = {v: k for k, v in ANCIENS_NOMS.items()}


@lru_cache(None)
def dossier_assets():
    """Dossier des textures et modèles, ou None. Téléchargé une fois (45 Mo environ, 7 Mo gardés)."""
    if os.environ.get("BUILDKIT_TEXTURES") == "0":
        return None
    cache = Path(os.environ.get("BUILDKIT_CACHE", Path.home() / ".cache/buildkit")) / f"assets-{VERSION}"
    if (cache / "complet").exists():
        return cache
    print("Textures : premier téléchargement...", file=sys.stderr)
    racine = f"package/minecraft-assets/data/{VERSION}/"
    try:
        with urllib.request.urlopen(PAQUET, timeout=60) as r, tarfile.open(fileobj=r, mode="r|gz") as t:
            for m in t:
                court = m.name.removeprefix(racine)
                if m.isfile() and court != m.name and ".." not in court and (
                        court.startswith("blocks/") and court.endswith(".png") or court in ("blocks_models.json", "blocks_states.json")):
                    f = cache / court
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(t.extractfile(m).read())
        (cache / "complet").write_text(PAQUET)
    except Exception as e:
        print(f"Textures indisponibles ({e}) : rendu en couleurs moyennes", file=sys.stderr)
        return None
    return cache


def _court(s):
    return s.split(":")[-1].removeprefix("block/").removeprefix("blocks/")


@lru_cache(None)
def _json(nom):
    return json.loads((dossier_assets() / nom).read_text())


@lru_cache(None)
def _modele(nom):
    """(éléments, textures) avec les parents résolus."""
    t, el, vus = {}, None, 0
    while nom and vus < 12:
        m = _json("blocks_models.json").get(_court(nom), {})
        for k, v in m.get("textures", {}).items():
            t.setdefault(k, v["sprite"] if isinstance(v, dict) else v)
        el = el or m.get("elements")
        nom, vus = m.get("parent"), vus + 1

    def suivre(v):
        for _ in range(8):
            if not v.startswith("#"):
                return _court(v)
            v = t.get(v[1:], "")
        return ""
    return el or [], {k: suivre(v) for k, v in t.items()}


def _applique(e, props):
    """Modèles d'un état : [{model, x, y, uvlock}]."""
    un = lambda a: a[0] if isinstance(a, list) else a
    if "variants" in e:
        for k, v in e["variants"].items():
            if all(props.get(c.split("=")[0]) == c.split("=")[1] for c in k.split(",") if "=" in c):
                return [un(v)]
        return [un(next(iter(e["variants"].values())))]

    def vrai(w):
        if "OR" in w or "AND" in w:
            return (any if "OR" in w else all)(vrai(q) for q in w.get("OR", w.get("AND")))
        return all(props.get(k) in str(v).lower().split("|") for k, v in w.items())
    return [un(p["apply"]) for p in e["multipart"] if "when" not in p or vrai(p["when"])]


def _rot(axe, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    m = np.eye(3)
    i, j = [(1, 2), (2, 0), (0, 1)]["xyz".index(axe)]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return np.round(m, 12)


def _uv_defaut(f, a, b):
    x1, y1, z1 = a
    x2, y2, z2 = b
    return {"down": (x1, 16 - z2, x2, 16 - z1), "up": (x1, z1, x2, z2), "north": (16 - x2, 16 - y2, 16 - x1, 16 - y1),
            "south": (x1, 16 - y2, x2, 16 - y1), "west": (z1, 16 - y2, z2, 16 - y1), "east": (16 - z2, 16 - y2, 16 - z1, 16 - y1)}[f]


class Atlas:
    """Textures utilisées par une scène, avec teinte de biome, et leurs réductions successives pour les vues lointaines."""

    def __init__(self):
        self.index, self.images = {}, []

    def ajouter(self, cle, im):
        if cle not in self.index:
            self.index[cle] = len(self.images)
            self.images.append(np.asarray(im, np.float32))
        return self.index[cle]

    def texture(self, nom, teinte=None):
        cle = (nom, teinte)
        if cle in self.index:
            return self.index[cle]
        f = dossier_assets() / "blocks" / f"{nom}.png"
        if not f.exists():
            return -1
        im = Image.open(f).convert("RGBA")
        l = im.size[0]
        im = im.crop((0, 0, l, min(l, im.size[1])))                  # première image d'une texture animée
        if im.size != (16, 16):
            im = im.resize((16, 16), Image.BOX)
        a = np.asarray(im, np.float32) / 255
        a = a.copy()
        a[..., :3] = a[..., :3] ** 2.2
        if teinte:
            a[..., :3] *= (np.array(teinte, np.float32) / 255) ** 2.2
        return self.ajouter(cle, a)

    def unie(self, rvb, alpha=1.):
        a = np.empty((16, 16, 4), np.float32)
        a[..., :3], a[..., 3] = (np.array(rvb, np.float32) / 255) ** 2.2, alpha
        return self.ajouter((tuple(rvb), alpha), a)

    def niveaux(self):
        t = np.stack(self.images or [np.zeros((16, 16, 4), np.float32)])
        r = [t]
        for k in (2, 4, 8, 16):
            q = t.reshape(len(t), 16 // k, k, 16 // k, k, 4)
            p = q[..., 3:] + 1e-6
            m = np.concatenate([(q[..., :3] * p).sum((2, 4)) / p.sum((2, 4)), q[..., 3:].mean((2, 4))], -1)
            r.append(np.repeat(np.repeat(m, k, 1), k, 2))
        return np.ascontiguousarray(np.stack(r, 1).astype(np.float32))


def _teinte(nom, i):
    if i is None or i < 0:
        return None
    return TEINTES.get(nom) or (TEINTE_HERBE if nom in ("grass_block",) else TEINTE_HERBE if nom in ("leaf_litter",) else None)


# Un pavé : bornes (6), matrice monde -> modèle (9), centre inutile (rotation autour de 0,5 déjà dans la translation, 3),
# par face : texture, u0, v0, u1, v1, rotation ; verrou d'uv.
def paves(etat, atlas):
    """Pavés texturés d'un état : liste de (bornes[6], matrice[3x3], décalage[3], faces[6x6], uvlock)."""
    nom, props = lire_etat(etat)
    a = dossier_assets()
    sortie = []
    if a and ":" not in nom and nom not in ("water", "lava"):
        moderne = _MODERNES.get(nom, nom)
        etats = _json("blocks_states.json")
        e = etats.get(nom) or etats.get(moderne) or etats.get(ANCIENS_NOMS.get(nom, ""))
        for ap in _applique(e, props) if e else []:
            el, tex = _modele(ap["model"])
            Rb = _rot("y", -ap.get("y", 0)) @ _rot("x", -ap.get("x", 0))          # modèle -> monde
            for q in el:
                p0, p1 = np.array(q["from"], float), np.array(q["to"], float)
                M, o = np.eye(3), np.full(3, 8.)
                r = q.get("rotation")
                if r and "axis" in r:
                    M, o = _rot(r["axis"], r.get("angle", 0)), np.array(r["origin"], float)
                    if r.get("rescale"):
                        k = 1 / np.cos(np.radians(abs(r.get("angle", 0))))
                        M = M @ np.diag([1 if c == r["axis"] else k for c in "xyz"])
                # monde = Rb (M (p - o) + o - 8) + 8, en seizièmes ; on garde l'inverse
                A = Rb @ M
                Ai = np.linalg.inv(A)
                dec = o - Ai @ (Rb @ (o - 8) + 8)                                 # p = Ai m + dec
                faces = np.full((6, 6), -1.)
                for i, f in enumerate(FACES):
                    w = q["faces"].get(f)
                    if not w:
                        continue
                    n = w["texture"]
                    n = tex.get(n[1:], "") if n.startswith("#") else _court(n)
                    t = atlas.texture(n, _teinte(moderne, w.get("tintindex"))) if n else -1
                    uv = w.get("uv") or _uv_defaut(f, p0, p1)
                    faces[i] = (t, *np.array(uv, float) / 16, w.get("rotation", 0) // 90)
                sortie.append((np.r_[p0, p1] / 16, Ai, dec / 16, faces, 1. if ap.get("uvlock") else 0.))
    if sortie:
        return sortie
    # pas de modèle (coffre, eau, bloc de mod, version trop récente) : formes simples
    from .rendu import boites
    c = couleur(nom)
    if a and nom in ("water", "lava"):
        t = [atlas.texture("water_still", TEINTES["water"]) if nom == "water" else atlas.texture("lava_still")] * 3
    elif a and nom in ("chest", "trapped_chest", "barrel"):
        t = [atlas.texture("spruce_planks")] * 3
    else:
        t = [atlas.unie(q, 1.) for q in c[:3]]
    for q in boites(etat):
        faces = np.full((6, 6), 0.)
        for i, f in enumerate(FACES):
            p = np.array(q) * 16
            faces[i] = (t[2 if f == "down" else 0 if f == "up" else 1], *np.array(_uv_defaut(f, p[:3], p[3:])) / 16, 0)
        sortie.append((np.array(q, float), np.eye(3), np.zeros(3), faces, 0.))
    return sortie
