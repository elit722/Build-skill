"""Exports et relecture : .schem (Sponge v2/v3), .schematic (1.12.2), .litematic, .nbt (structure vanilla)."""
from pathlib import Path

import numpy as np

from . import nbt
from .build import FACES
from .versions import TEINTURES, ecrire_etat, forme, lire_etat, version

I = nbt.Int


class Volume:
    """Volume prêt à écrire ou relu : a[x, y, z] indexe `etats` ; `o` est le coin bas par rapport au point de collage."""

    def __init__(self, a, etats, o, v, blocs_entites=None, remplaces=None, mods=()):
        self.a, self.etats, self.o, self.v = a, etats, np.asarray(o, int), v
        self.be = blocs_entites or {}
        self.remplaces, self.mods = remplaces or {}, list(mods)

    @property
    def taille(self):
        return self.a.shape

    dim = taille

    def limites(self):
        i = np.argwhere(self.a != 0)
        return i.min(0), i.max(0)

    def normaliser(self):
        """Palette sans doublon ni entrée inutile, l'air en premier."""
        a, table, neuf = self.a, {"air": 0}, ["air"]
        utiles = np.unique(a)
        trad = np.zeros(len(self.etats), np.int32)
        for i in utiles:
            e = self.etats[i]
            if e not in table:
                table[e] = len(neuf)
                neuf.append(e)
            trad[i] = table[e]
        self.a, self.etats = trad[a], neuf
        return self


def preparer(b, version_mc=None):
    """Rogne le build à son contenu et traduit chaque état pour la version voulue."""
    v = version(version_mc) if version_mc else b.v
    lo, hi = b.limites()
    a = b.a[tuple(slice(l, h + 1) for l, h in zip(lo, hi))]
    etats, remp, teints = [], {}, {}
    n = np.bincount(a.ravel(), minlength=len(b.etats))
    for e, c in zip(b.etats, n):
        if not c:
            etats.append("air")
            continue
        t, change = v.convertir(e)
        n0, f0 = lire_etat(e)[0], forme(lire_etat(e)[0])
        if not v.aplatie and f0 in ("banner", "wall_banner", "bed") and (c0 := n0.removesuffix("_" + f0)) in TEINTURES:
            k = TEINTURES.index(c0)
            teints[len(etats)] = {"id": "minecraft:bed", "color": I(k)} if f0 == "bed" else {"id": "minecraft:banner", "Base": I(15 - k)}
            change = False
        if change:
            cle = (n0, lire_etat(t)[0])
            if cle[0] != cle[1]:
                remp[cle] = remp.get(cle, 0) + int(c)
        etats.append(t)
    be = {tuple(int(q) for q in np.array(p) - b.o - lo): d for p, d in b.entites_bloc.items() if b.lire(*p) != "air"}
    for i, d in teints.items():
        be.update({tuple(map(int, q)): d for q in np.argwhere(a == i)})
    vol = Volume(a.astype(np.int32), etats, lo + b.o, v, be, remp, b.mods)
    if v.cle < (1, 17):                                 # un buisson mort n'y tient pas sur l'herbe : sa motte devient de la terre nue
        n = np.array([lire_etat(e)[0] for e in etats])
        m = np.isin(n, ("grass_block", "farmland"))[vol.a[:, :-1]] & (n == "dead_bush")[vol.a[:, 1:]]
        if m.any():
            etats.append("coarse_dirt")
            vol.a[:, :-1][m] = len(etats) - 1
    if remp or v.cle < (1, 17):
        _purger(vol, Volume(a, b.etats, lo + b.o, b.v))
    if v.aplatie and v.cle < (1, 16):                   # avant la 1.16, un muret garde son poteau dès qu'un bloc est posé dessus
        bas = [i for i, e in enumerate(etats) if forme(lire_etat(e)[0]) == "wall" and lire_etat(e)[1].get("up") == "false"]
        if bas:
            m = np.isin(vol.a, bas)
            m[:, :-1] &= vol.a[:, 1:] != 0
            m[:, -1] = False
            haut = {}
            for i in bas:
                n, p = lire_etat(etats[i])
                haut[i] = len(etats)
                etats.append(ecrire_etat(n, {**p, "up": "true"}))
            vol.a[m] = np.array([haut[i] for i in vol.a[m]], np.int32)
    if v.aplatie and v.cle < (1, 14):                   # en 1.13, une barrière ne s'accroche pas au dos d'une trappe ouverte
        lus = [lire_etat(e) for e in etats]
        trappe = np.array([forme(q) == "trapdoor" and p.get("open") == "true" for q, p in lus])
        barriere = [i for i, (q, _) in enumerate(lus) if forme(q) == "fence"]
        if trappe.any() and barriere:
            P = np.pad(trappe[vol.a], 1)
            for x, y, z in np.argwhere(np.isin(vol.a, barriere)):
                q, p = lire_etat(etats[vol.a[x, y, z]])
                libre = {f: "false" for f, (dx, dz) in FACES.items() if p.get(f) == "true" and P[x + 1 + dx, y + 1, z + 1 + dz]}
                if libre:
                    e = ecrire_etat(q, {**p, **libre})
                    if e not in etats:
                        etats.append(e)
                    vol.a[x, y, z] = etats.index(e)
    return vol.normaliser()


def _purger(vol, origine, tours=4):
    """Un sol remplacé (mousse en laine, nylium en prismarine) ne tient plus ses plantes : on les retire, comme le ferait le jeu."""
    from .controle import sans_support
    from .finition import est_plein
    noms = np.array([lire_etat(e)[0] for e in vol.etats])
    vol.a[(noms == "air")[vol.a]] = 0
    deja = np.zeros(vol.a.shape, bool)                      # ce qui ne tenait déjà pas reste, pour que le contrôle le signale
    for _, m in sans_support(origine):
        deja |= m
    liane, coiffe = noms == "vine", np.ones(len(noms), bool)
    if not vol.v.aplatie:                                   # en 1.12.2, une liane tombe si le bloc du dessus n'est ni plein, ni de l'air, ni une liane
        coiffe = np.array([n in ("air", "vine") or est_plein(n) or (forme(n) in ("slab", "stairs") and "top" in (p.get("type"), p.get("half"))) for n, p in map(lire_etat, vol.etats)])
    for _ in range(tours):
        perdus = np.zeros(vol.a.shape, bool)
        for _, m in sans_support(vol):
            perdus |= m & ~deja
        perdus[:, :-1] |= liane[vol.a[:, :-1]] & ~coiffe[vol.a[:, 1:]]
        if not perdus.any():
            return
        for i, c in enumerate(np.bincount(vol.a[perdus])):
            if c:
                cle = (str(noms[i]), "air")
                vol.remplaces[cle] = vol.remplaces.get(cle, 0) + int(c)
        vol.a[perdus] = 0


def interieur(vol):
    """Cellules d'air couvertes et entourées : à creuser dans le terrain. L'air extérieur est laissé de côté pour garder le relief."""
    p = vol.a != 0

    def cote(axe, sens):
        q = np.flip(p, axe) if sens else p
        c = np.logical_or.accumulate(q, axe)
        return np.flip(c, axe) if sens else c
    murs = sum(cote(a, s).astype(np.int8) for a, s in ((0, 0), (0, 1), (2, 0), (2, 1)))
    dessus = cote(1, 1)
    sous_sol = np.zeros(p.shape, bool)
    sous_sol[:, :max(0, -int(vol.o[1]))] = True
    return ~p & ((dessus & (murs >= 3)) | (sous_sol & (murs == 4)))


def creuser_terrain(vol):
    """Remplace l'air extérieur par structure_void : `//paste -m !structure_void` creuse l'intérieur et garde le terrain autour."""
    m = (vol.a == 0) & ~interieur(vol)
    vol.etats = [*vol.etats, "structure_void"]
    vol.a = np.where(m, len(vol.etats) - 1, vol.a)
    return vol


# -- écriture -------------------------------------------------------------------------------------------------------

def _varint(v):
    """Codage varint d'un tableau entier (indices de palette)."""
    if v.max(initial=0) < 128:
        return v.astype(np.int8)
    if v.max() >= 1 << 21:
        raise ValueError("palette trop grande")
    n = 1 + (v >= 128) + (v >= 16384)
    fin = np.cumsum(n)
    out = np.zeros(fin[-1], np.uint8)
    deb = fin - n
    out[deb] = (v & 127) | np.where(n > 1, 128, 0)
    m = n > 1
    out[deb[m] + 1] = (v[m] >> 7 & 127) | np.where(n[m] > 2, 128, 0)
    m = n > 2
    out[deb[m] + 2] = v[m] >> 14
    return out.view(np.int8)


def _dvarint(o, total):
    o = np.asarray(o).view(np.uint8)
    suite = o >= 128
    if not suite.any():
        return o.astype(np.int32)
    fins = np.flatnonzero(~suite)
    deb = np.r_[0, fins[:-1] + 1]
    r = np.zeros(len(fins), np.int32)
    for k in range(int((fins - deb).max()) + 1):
        m = deb + k <= fins
        r[m] |= (o[deb[m] + k] & 127).astype(np.int32) << 7 * k
    if len(r) != total:
        raise ValueError("données de blocs incohérentes")
    return r


def _plat(a):
    return a.transpose(1, 2, 0).ravel()          # x + z * Largeur + y * Largeur * Longueur


def _u16(n):
    if n > 65535:
        raise ValueError("dimension supérieure à 65535")
    return nbt.Short(n if n < 32768 else n - 65536)


def _compose_be(d):
    return {k: v for k, v in d.items() if k not in ("id", "x", "y", "z")}


def schem(vol, chemin, nom="build", format=None):
    """Sponge Schematic. Par défaut v3 (WorldEdit 7.3 et suivants), v2 avant la 1.20.4."""
    f = format or (3 if vol.v.cle >= (1, 20, 4) else 2)
    if not vol.v.aplatie:
        raise ValueError("la 1.12.2 utilise .schematic, pas .schem")
    X, Y, Z = vol.taille
    pal = {ecrire_etat(*lire_etat(e), espace=True): I(i) for i, e in enumerate(vol.etats)}
    donnees = _varint(_plat(vol.a))
    meta = {"Name": nom, "Author": "buildkit"}
    if vol.mods:
        meta["RequiredMods"] = nbt.Liste(vol.mods, 8)
    dims = {"Width": _u16(X), "Height": _u16(Y), "Length": _u16(Z), "Offset": np.array(vol.o, np.int32)}
    if f == 3:
        be = nbt.Liste([{"Id": d["id"], "Pos": np.array(p, np.int32), "Data": _compose_be(d)} for p, d in vol.be.items()], 10)
        r = {"Schematic": {"Version": I(3), "DataVersion": I(vol.v.data), "Metadata": meta, **dims,
                           "Blocks": {"Palette": pal, "Data": donnees, "BlockEntities": be}}}
        racine = ""
    else:
        meta |= {f"WEOffset{k}": I(q) for k, q in zip("XYZ", vol.o)}
        be = nbt.Liste([{"Id": d["id"], "Pos": np.array(p, np.int32), **_compose_be(d)} for p, d in vol.be.items()], 10)
        r = {"Version": I(2), "DataVersion": I(vol.v.data), "Metadata": meta, **dims, "PaletteMax": I(len(pal)), "Palette": pal,
             "BlockData": donnees, "BlockEntities": be}
        racine = "Schematic"
    Path(chemin).write_bytes(nbt.ecrire(r, racine))
    return Path(chemin)


def schematic(vol, chemin, nom="build"):
    """Format MCEdit de la 1.12.2 et avant : identifiants numériques."""
    if vol.v.aplatie:
        raise ValueError(".schematic est réservé à la 1.12.2")
    ids = np.array([vol.v.id_numerique(e) for e in vol.etats])
    p = _plat(vol.a)
    X, Y, Z = vol.taille
    te = [{"id": d["id"], "x": I(q[0]), "y": I(q[1]), "z": I(q[2]), **_compose_be(d)} for q, d in vol.be.items()]
    r = {"Width": _u16(X), "Height": _u16(Y), "Length": _u16(Z), "Materials": "Alpha",
         "Blocks": ids[p, 0].astype(np.uint8).view(np.int8), "Data": ids[p, 1].astype(np.int8),
         "Entities": nbt.Liste([], 10), "TileEntities": nbt.Liste(te, 10),
         **{f"WEOrigin{k}": I(q) for k, q in zip("XYZ", vol.o)}, **{f"WEOffset{k}": I(q) for k, q in zip("XYZ", vol.o)}}
    Path(chemin).write_bytes(nbt.ecrire(r, "Schematic"))
    return Path(chemin)


def _etat_nbt(e):
    nom, p = lire_etat(e)
    d = {"Name": nom if ":" in nom else "minecraft:" + nom}
    if p:
        d["Properties"] = p
    return d


def litematic(vol, chemin, nom="build"):
    if not vol.v.aplatie:
        raise ValueError("Litematica pour 1.12.2 : utiliser .schematic")
    X, Y, Z = vol.taille
    bits = max(2, int(len(vol.etats) - 1).bit_length())
    v = _plat(vol.a).astype(np.uint64)
    pos = np.arange(len(v), dtype=np.uint64) * np.uint64(bits)
    mot, dec = (pos >> np.uint64(6)).astype(np.int64), pos & np.uint64(63)
    longs = np.zeros(-(-len(v) * bits // 64), np.uint64)
    np.bitwise_or.at(longs, mot, v << dec)
    m = dec + np.uint64(bits) > 64                 # valeur à cheval sur deux mots
    np.bitwise_or.at(longs, mot[m] + 1, v[m] >> (np.uint64(64) - dec[m]))
    pt = lambda x, y, z: {"x": I(x), "y": I(y), "z": I(z)}
    te = [{"id": d["id"], **pt(*q), **_compose_be(d)} for q, d in vol.be.items()]
    n = int((vol.a != 0).sum())
    vide = lambda: nbt.Liste([], 10)
    r = {"MinecraftDataVersion": I(data_palette(vol.v)), "Version": I(7 if vol.v.cle >= (1, 20, 5) else 6 if vol.v.cle >= (1, 18) else 5), "SubVersion": I(1),
         "Metadata": {"Name": nom, "Author": "buildkit", "Description": "", "RegionCount": I(1), "TotalBlocks": I(n), "TotalVolume": I(X * Y * Z),
                      "TimeCreated": nbt.Long(0), "TimeModified": nbt.Long(0), "EnclosingSize": pt(X, Y, Z)},
         "Regions": {nom: {"Position": pt(0, 0, 0), "Size": pt(X, Y, Z), "BlockStatePalette": [_etat_nbt(e) for e in vol.etats],
                           "BlockStates": longs.view(np.int64), "Entities": vide(), "TileEntities": nbt.Liste(te, 10),
                           "PendingBlockTicks": vide(), "PendingFluidTicks": vide()}}}
    Path(chemin).write_bytes(nbt.ecrire(r))
    return Path(chemin)


def structure(vol, dossier, nom="build", piece=48, garder_air=False):
    """Structure vanilla .nbt, découpée en pièces de `piece` blocs au plus. Renvoie [(chemin, décalage)].

    L'air est omis (le terrain reste en place) sauf si garder_air : vrai (tout), ou un masque de Build.interieur()."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    if not vol.v.aplatie:
        raise ValueError("pour un mod 1.12.2, partir du .schematic")
    X, Y, Z = vol.taille
    un = max(vol.taille) <= piece
    sortie = []
    for x in range(0, X, piece):
        for y in range(0, Y, piece):
            for z in range(0, Z, piece):
                s = vol.a[x:x + piece, y:y + piece, z:z + piece]
                garde = s != 0
                if garder_air is not False:
                    garde = garde | (True if garder_air is True else garder_air[x:x + piece, y:y + piece, z:z + piece])
                i = np.argwhere(garde)
                if not len(i):
                    continue
                i = i[np.lexsort((i[:, 0], i[:, 2], i[:, 1]))]
                utiles, inv = np.unique(s[tuple(i.T)], return_inverse=True)
                blocs = []
                for p, c in zip(i, inv):
                    d = {"pos": [I(q) for q in p], "state": I(c)}
                    t = vol.be.get((int(p[0]) + x, int(p[1]) + y, int(p[2]) + z))
                    if t:
                        d["nbt"] = dict(t)
                    blocs.append(d)
                r = {"DataVersion": I(data_palette(vol.v)), "size": [I(q) for q in s.shape], "palette": [_etat_nbt(vol.etats[u]) for u in utiles],
                     "blocks": blocs, "entities": nbt.Liste([], 10)}
                c = dossier / (f"{nom}.nbt" if un else f"{nom}_{x // piece}_{y // piece}_{z // piece}.nbt")
                c.write_bytes(nbt.ecrire(r))
                sortie.append((c, (x, y, z)))
    return sortie


def exporter(b, dossier, versions=None, formats=("schem",), garder_air=False, enterre=False):
    """Écrit le build pour chaque version. formats : schem, litematic, nbt. En 1.12.2, schem devient .schematic.

    enterre : ajoute <nom>_enterre.schem, à coller dans un relief sans le combler ni le raser (voir creuser_terrain).
    Renvoie [{version, format, chemin, volume}]."""
    r = []
    versions = [versions] if isinstance(versions, str) else versions or [b.v.nom]
    for nom_v in versions:
        d = Path(dossier) / nom_v
        d.mkdir(parents=True, exist_ok=True)
        vol = preparer(b, nom_v)
        for f in formats:
            if not vol.v.aplatie:
                if f == "schem":
                    r.append(dict(version=nom_v, format="schematic", chemin=schematic(vol, d / f"{b.nom}.schematic", b.nom), volume=vol))
                continue
            if f == "schem":
                c = schem(vol, d / f"{b.nom}.schem", b.nom)
                if enterre:
                    v2 = creuser_terrain(preparer(b, nom_v))
                    r.append(dict(version=nom_v, format=f, chemin=schem(v2, d / f"{b.nom}_enterre.schem", b.nom), volume=v2))
            elif f == "litematic":
                c = litematic(vol, d / f"{b.nom}.litematic", b.nom)
            elif f == "nbt":
                c = structure(vol, d / "structure", b.nom, garder_air=garder_air)
            else:
                raise ValueError(f"format inconnu : {f}")
            r.append(dict(version=nom_v, format=f, chemin=c, volume=vol))
    return r


# -- relecture ------------------------------------------------------------------------------------------------------

def _version_de(data):
    from .versions import liste_versions
    for n, v in liste_versions().items():
        if v["data"] == data:
            return version(n)
    raise ValueError(f"numéro de données {data} inconnu")


def _forme(plat, X, Y, Z):
    return plat.reshape(Y, Z, X).transpose(2, 0, 1)


def etats_de(palette):
    """États d'une palette du jeu : {Name, Properties}, ou à partir de la 26.4 {id, properties} ou simple texte."""
    r = []
    for p in palette:
        if isinstance(p, dict) and list(p) == [""]:        # liste de types mélangés : le jeu emballe le texte sous un nom vide
            p = p[""]
        if isinstance(p, str):
            r.append(ecrire_etat(*lire_etat(p.removeprefix("minecraft:"))))
        else:
            n = p["Name"] if "Name" in p else p["id"]
            r.append(ecrire_etat(n.removeprefix("minecraft:"), p.get("Properties", p.get("properties"))))
    return r


def data_palette(v):
    """Numéro de données à écrire avec une palette {Name, Properties} : les jeux plus récents la convertissent en l'ouvrant."""
    return min(v.data, version("26.1").data)


def lire(chemin):
    """Relit n'importe lequel des formats produits. Pour le .schematic, les états sont du type '#id:donnée'."""
    chemin = Path(chemin)
    nom, r = nbt.lire(chemin.read_bytes())
    u = lambda n: int(n) & 0xFFFF
    if chemin.suffix == ".schematic":
        X, Y, Z = (u(r[k]) for k in ("Width", "Height", "Length"))
        n = r["Blocks"].view(np.uint8).astype(np.int32) * 16 + r["Data"]
        val, inv = np.unique(n, return_inverse=True)
        return Volume(_forme(inv, X, Y, Z), [f"#{q >> 4}:{q & 15}" for q in val], [r[f"WEOffset{k}"] for k in "XYZ"], version("1.12.2"))
    if chemin.suffix == ".schem":
        s = r.get("Schematic", r)
        X, Y, Z = (u(s[k]) for k in ("Width", "Height", "Length"))
        bl = s["Blocks"] if s["Version"] == 3 else {"Palette": s["Palette"], "Data": s["BlockData"], "BlockEntities": s.get("BlockEntities", [])}
        etats = [None] * (max(bl["Palette"].values()) + 1)
        for e, i in bl["Palette"].items():
            etats[i] = ecrire_etat(*lire_etat(e))
        be = {tuple(int(q) for q in d["Pos"]): {"id": d["Id"], **(d.get("Data") or {})} for d in bl["BlockEntities"]}
        return Volume(_forme(_dvarint(bl["Data"], X * Y * Z), X, Y, Z), etats, s["Offset"], _version_de(s["DataVersion"]), be)
    if chemin.suffix == ".litematic":
        g = next(iter(r["Regions"].values()))
        X, Y, Z = (int(g["Size"][k]) for k in "xyz")
        etats = etats_de(g["BlockStatePalette"])
        bits = max(2, (len(etats) - 1).bit_length())
        return Volume(_forme(deballer(g["BlockStates"], bits, X * Y * Z, True), X, Y, Z), etats, [0, 0, 0], _version_de(r["MinecraftDataVersion"]))
    if chemin.suffix == ".nbt":
        a = np.zeros([int(q) for q in r["size"]], np.int32)
        if len(r["blocks"]):
            p = np.array([[*d["pos"], d["state"]] for d in r["blocks"]])
            a[tuple(p[:, :3].T)] = p[:, 3] + 1
        return Volume(a, ["air"] + etats_de(r["palette"]), [0, 0, 0], _version_de(r["DataVersion"]))
    raise ValueError(f"extension non gérée : {chemin.suffix}")


def deballer(longs, bits, n, a_cheval):
    """Valeurs de `bits` bits rangées dans des entiers de 64 bits, à cheval (avant la 1.16) ou non."""
    l = np.asarray(longs).view(np.uint64)
    masque = np.uint64((1 << bits) - 1)
    if not a_cheval:
        par = 64 // bits
        i = np.arange(n)
        return ((l[i // par] >> (i % par * bits).astype(np.uint64)) & masque).astype(np.int32)
    pos = np.arange(n, dtype=np.uint64) * np.uint64(bits)
    mot, dec = (pos >> np.uint64(6)).astype(np.int64), pos & np.uint64(63)
    v = l[mot] >> dec
    m = dec + np.uint64(bits) > 64
    v[m] |= l[mot[m] + 1] << (np.uint64(64) - dec[m])
    return (v & masque).astype(np.int32)


__all__ = ["Volume", "creuser_terrain", "exporter", "interieur", "lire", "litematic", "preparer", "schem", "schematic", "structure"]
