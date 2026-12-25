"""Essai en jeu : pose le fichier livré dans un vrai serveur Minecraft, laisse tourner, sauvegarde, puis relit le monde.

Pensé pour GitHub Actions. Le contrat de Minecraft (https://aka.ms/MinecraftEULA) doit être accepté par la personne :
rien ne démarre sans MINECRAFT_EULA=true."""
import gzip
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import urllib.request
import zipfile
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit

from . import nbt
from .controle import Rapport, _PLANTES
from .export import deballer, etats_de, interieur, lire
from .versions import DATA, ecrire_etat, forme, lire_etat, version

MANIFESTE = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
# propriétés recalculées en continu par le jeu, sans effet sur l'aspect
IGNOREES = {"distance", "snowy", "powered", "power", "age", "stage", "level", "lit", "triggered", "moisture", "has_bottle_0", "has_bottle_1",
            "has_bottle_2", "occupied", "natural", "tip"}


def _json(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


@lru_cache(None)
def fiche(nom):
    v = {x["id"]: x for x in _json(MANIFESTE)["versions"]}
    if nom not in v:
        raise ValueError(f"version {nom} absente du catalogue de Mojang")
    return _json(v[nom]["url"])


def telecharger(nom, quoi, dossier):
    """quoi : 'server' ou 'client'. Vérifie l'empreinte."""
    d = fiche(nom)["downloads"][quoi]
    f = Path(dossier) / f"{quoi}-{nom}.jar"
    if not f.exists() or hashlib.sha1(f.read_bytes()).hexdigest() != d["sha1"]:
        f.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(d["url"], timeout=300) as r, open(f, "wb") as s:
            shutil.copyfileobj(r, s)
        if hashlib.sha1(f.read_bytes()).hexdigest() != d["sha1"]:
            f.unlink()
            raise OSError(f"téléchargement corrompu : {d['url']}")
    return f


def java(nom):
    """Exécutable Java adapté à la version : JAVA_HOME_<n>_X64 sur les machines de GitHub, sinon `java`."""
    veut = fiche(nom).get("javaVersion", {}).get("majorVersion", 8)
    dispo = {int(m[1]): v for k, v in os.environ.items() if (m := re.fullmatch(r"JAVA_HOME_(\d+)_(X64|ARM64|arm64)", k))}
    for n in sorted(dispo):
        if n >= veut:
            return str(Path(dispo[n]) / "bin" / "java")
    return "java"


@njit(cache=True)
def _paves(a, limite):
    """Regroupe les cellules identiques en pavés, pour poser vite."""
    X, Y, Z = a.shape
    vu = np.zeros(a.shape, np.bool_)
    out = []
    for y in range(Y):
        for z in range(Z):
            for x in range(X):
                c = a[x, y, z]
                if c == 0 or vu[x, y, z]:
                    continue
                x1 = x
                while x1 + 1 < X and a[x1 + 1, y, z] == c and not vu[x1 + 1, y, z]:
                    x1 += 1
                z1 = z
                while z1 + 1 < Z and (x1 - x + 1) * (z1 - z + 2) <= limite:
                    ok = True
                    for i in range(x, x1 + 1):
                        if a[i, y, z1 + 1] != c or vu[i, y, z1 + 1]:
                            ok = False
                            break
                    if not ok:
                        break
                    z1 += 1
                y1 = y
                while y1 + 1 < Y and (x1 - x + 1) * (z1 - z + 1) * (y1 - y + 2) <= limite:
                    ok = True
                    for i in range(x, x1 + 1):
                        for k in range(z, z1 + 1):
                            if a[i, y1 + 1, k] != c or vu[i, y1 + 1, k]:
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        break
                    y1 += 1
                vu[x:x1 + 1, y:y1 + 1, z:z1 + 1] = True
                out.append((x, y, z, x1, y1, z1, c))
    return out


def _phase(etat):
    """Ordre de pose : le solide, puis ce qui s'accroche, puis les moitiés hautes, puis les liquides, puis ce qui flotte dessus."""
    n, p = lire_etat(etat)
    f = forme(n)
    if n == "lily_pad":
        return 4
    if n in ("water", "lava"):
        return 3
    accroche = f in ("torch", "door", "carpet", "button", "pressure_plate", "hanging_sign", "wall_sign", "sign", "sapling", "lantern", "bed", "wall_banner", "banner", "candle") \
        or _PLANTES.match(n) or n in ("ladder", "vine", "snow", "sugar_cane", "glow_lichen") or n.endswith(("rail", "vines", "vines_plant"))
    return (2 if p.get("half") == "upper" or p.get("part") == "head" else 1) if accroche else 0


@lru_cache(None)
def _noms_1_12():
    return json.loads(gzip.decompress((DATA / "noms_1_12.json.gz").read_bytes()))


def commandes(vol, origine):
    """Commandes fill/setblock qui reproduisent le volume."""
    ph = np.array([0 if e.startswith("#") else _phase(e) for e in vol.etats])
    if any(e.startswith("#") for e in vol.etats):
        t = _noms_1_12()
        phases_1_12 = {"torch", "wooden_door", "tallgrass", "red_flower", "yellow_flower", "double_plant", "carpet", "ladder", "vine", "snow_layer",
                       "waterlily", "spruce_door", "birch_door", "jungle_door", "acacia_door", "dark_oak_door", "iron_door", "bed", "sapling", "standing_banner", "wall_banner",
                       "standing_sign", "wall_sign", "redstone_torch", "unlit_redstone_torch", "lever", "stone_button", "wooden_button", "deadbush", "red_mushroom", "brown_mushroom",
                       "reeds", "rail", "golden_rail", "detector_rail", "activator_rail", "stone_pressure_plate", "wooden_pressure_plate"}
        cle = [("0", "0") if e == "air" else e[1:].split(":") for e in vol.etats]
        noms = [f"minecraft:{t[i]} {d}" for i, d in cle]
        ph = np.array([4 if t[i] == "waterlily" else 3 if t[i] in ("water", "lava") else 2 if t[i].endswith("door") and int(d) & 8 else 1 if t[i] in phases_1_12 else 0 for i, d in cle])
    else:
        noms = [ecrire_etat(*lire_etat(e), espace=True) for e in vol.etats]
    air = [i for i, e in enumerate(vol.etats) if e in ("air", "#0:0")]
    ox, oy, oz = origine
    r, paires = [], []
    if vol.etats and any(e.startswith("#") for e in vol.etats):
        # 1.12.2 : une moitié de porte seule casse à la première mise à jour ; on pose chaque paire d'un trait
        doubles = [i for i, n in enumerate(noms) if "door" in n and "trapdoor" not in n or "double_plant" in n]
        cases = np.argwhere(np.isin(vol.a, doubles))
        for x, y, z in cases[np.lexsort((cases[:, 1], cases[:, 2], cases[:, 0]))] if len(cases) else []:
            paires.append(f"setblock {x + ox} {y + oy} {z + oz} {noms[vol.a[x, y, z]]}")
        ph[doubles] = 9
    for k in range(5):
        a = np.where((ph[vol.a] == k) & ~np.isin(vol.a, air), vol.a + 1, 0).astype(np.int32)
        if a.any():
            for x, y, z, x1, y1, z1, c in _paves(a, 32768):
                if (x, y, z) == (x1, y1, z1):
                    r.append(f"setblock {x + ox} {y + oy} {z + oz} {noms[c - 1]}")
                else:
                    r.append(f"fill {x + ox} {y + oy} {z + oz} {x1 + ox} {y1 + oy} {z1 + oz} {noms[c - 1]}")
    return r + paires


class Serveur:
    def __init__(self, nom, dossier, cache, memoire="3G", sol=None):
        if os.environ.get("MINECRAFT_EULA", "").lower() != "true":
            raise PermissionError("Contrat de Minecraft non accepté : la personne doit l'accepter (https://aka.ms/MinecraftEULA), "
                                  "puis définir MINECRAFT_EULA=true.")
        self.v, self.d = version(nom), Path(dossier)
        self.jar = telecharger(nom, "server", cache).resolve()
        self.mem = memoire
        self.d.mkdir(parents=True, exist_ok=True)
        (self.d / "eula.txt").write_text("eula=true\n")
        (self.d / "server.properties").write_text("\n".join([
            "online-mode=false", f"level-type={'FLAT' if self.v.cle < (1, 16) else 'minecraft:flat' if self.v.cle >= (1, 19) else 'flat'}",
            "generate-structures=false", "spawn-monsters=false", "spawn-animals=false", "spawn-npcs=false", "max-tick-time=-1", "view-distance=4",
            "simulation-distance=4", "server-port=25599", "server-ip=127.0.0.1", "difficulty=peaceful", "allow-nether=false", "level-name=world",
            "pause-when-empty-seconds=-1", "enable-command-block=true", "function-permission-level=4",
            *([f"generator-settings={json.dumps({'layers': [{'block': 'minecraft:' + n, 'height': h} for n, h in sol], 'biome': 'minecraft:plains'})}"] if sol else [])]) + "\n")

    def paquet(self, lots):
        """Écrit les fonctions du jeu qui posent le build."""
        if self.v.aplatie:
            racine = self.d / "world/datapacks/buildkit"
            f = racine / f"data/buildkit/{self.v.dossier_fonctions}"
            f.mkdir(parents=True, exist_ok=True)
            n = [4, 0]
            with zipfile.ZipFile(self.jar) as z:
                if "version.json" in z.namelist():
                    p = json.loads(z.read("version.json")).get("pack_version", 4)
                    n = [p, 0] if isinstance(p, int) else [p.get("data", p.get("data_major", 4)), p.get("data_minor", 0)]
            meta = {"description": "buildkit", "pack_format": n[0]}
            if self.v.cle >= (1, 21, 9):
                meta = {"description": "buildkit", "min_format": n, "max_format": n}
            (racine / "pack.mcmeta").write_text(json.dumps({"pack": meta}))
        else:
            f = self.d / "world/data/functions/buildkit"
            f.mkdir(parents=True, exist_ok=True)
        for i, l in enumerate(lots):
            (f / f"p{i}.mcfunction").write_text("\n".join(l) + "\n")

    def demarrer(self, delai=240):
        self.p = subprocess.Popen([java(self.v.nom), f"-Xmx{self.mem}", "-jar", str(self.jar), "nogui"], cwd=self.d, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1)
        self.q, self.journal = queue.Queue(), []

        def suivre():
            for l in self.p.stdout:
                self.journal.append(l.rstrip())
                self.q.put(l)
            self.q.put(None)
        threading.Thread(target=suivre, daemon=True).start()
        self.attendre(r"Done \(", delai)

    def attendre(self, motif, delai=300):
        fin = time.time() + delai
        while True:
            try:
                l = self.q.get(timeout=max(fin - time.time(), .01))
            except queue.Empty:
                raise TimeoutError(f"pas de « {motif} » en {delai} s. Journal :\n" + "\n".join(self.journal[-25:])) from None
            if l is None:
                raise RuntimeError("le serveur s'est arrêté. Journal :\n" + "\n".join(self.journal[-40:]))
            if re.search(motif, l):
                return l

    def dire(self, *cmd):
        for c in cmd:
            self.p.stdin.write(c + "\n")
        self.p.stdin.flush()

    def jalon(self, delai=600):
        self._n = getattr(self, "_n", 0) + 1
        self.dire(f"say JALON{self._n}.")
        self.attendre(rf"JALON{self._n}\.", delai)

    def arreter(self):
        if self.p.poll() is None:
            try:
                self.dire("stop")
                self.p.wait(120)
            except (OSError, subprocess.TimeoutExpired):
                self.p.kill()
                self.p.wait()


def lire_monde(dossier, v, lo, hi):
    """États du monde sauvegardé entre deux coins : (indices, états)."""
    f = [p.parent for p in Path(dossier).rglob("r.*.mca") if p.parent.name == "region" and not re.search(r"DIM-?1|nether|the_end", str(p))]
    if not f:
        raise FileNotFoundError("aucun fichier de région dans le monde")
    region = f[0]
    lo, hi = np.asarray(lo), np.asarray(hi)
    sortie = np.zeros(hi - lo + 1, np.int32)
    table, etats = {"air": 0}, ["air"]

    def num(e):
        if e not in table:
            table[e] = len(etats)
            etats.append(e)
        return table[e]
    fichiers = {}
    for cx in range(lo[0] >> 4, (hi[0] >> 4) + 1):
        for cz in range(lo[2] >> 4, (hi[2] >> 4) + 1):
            c = (cx >> 5, cz >> 5)
            if c not in fichiers:
                p = region / f"r.{c[0]}.{c[1]}.mca"
                fichiers[c] = p.read_bytes() if p.exists() else b""
            o = fichiers[c]
            if len(o) < 8192:
                continue
            i = 4 * ((cx & 31) + (cz & 31) * 32)
            pos = int.from_bytes(o[i:i + 3], "big") * 4096
            if not pos:
                continue
            n, comp = int.from_bytes(o[pos:pos + 4], "big"), o[pos + 4]
            brut = o[pos + 5:pos + 4 + n]
            brut = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[comp](brut)
            r = nbt.lire(brut)[1]
            r = r.get("Level", r)
            for s in r.get("sections", r.get("Sections", [])):
                y0 = int(s["Y"]) * 16
                if y0 > hi[1] or y0 + 15 < lo[1]:
                    continue
                if "Blocks" in s:
                    add = s.get("Add")
                    ids = s["Blocks"].view(np.uint8).astype(np.int32)
                    dem = lambda t: np.stack([t.view(np.uint8) & 15, t.view(np.uint8) >> 4], 1).ravel().astype(np.int32)
                    if add is not None:
                        ids = ids + (dem(add) << 8)
                    val, inv = np.unique(ids * 16 + dem(s["Data"]), return_inverse=True)
                    noms = ["air" if q < 16 else f"#{q >> 4}:{q & 15}" for q in val]
                else:
                    bs = s.get("block_states", s)
                    pal = bs.get("palette", bs.get("Palette"))
                    if pal is None:
                        continue
                    # à partir de la 26.4, un état par défaut est écrit sans ses propriétés
                    noms = [v.verifier(q) if lire_etat(q)[0] in v.blocs else q for q in etats_de(pal)]
                    d = bs.get("data", bs.get("BlockStates"))
                    inv = np.zeros(4096, np.int32) if d is None else deballer(d, max(4, (len(pal) - 1).bit_length()), 4096, v.cle < (1, 16))
                a = np.array([num(q) for q in noms])[inv].reshape(16, 16, 16).transpose(2, 0, 1)      # y, z, x -> x, y, z
                base = np.array([cx * 16, y0, cz * 16])
                d0, d1 = np.maximum(base, lo), np.minimum(base + 15, hi)
                sortie[tuple(slice(p - q, r_ - q + 1) for p, r_, q in zip(d0, d1, lo))] = \
                    a[tuple(slice(p - q, r_ - q + 1) for p, r_, q in zip(d0, d1, base))]
    return sortie, etats


def _essentiel(e):
    if e.startswith("#"):
        i, d = e[1:].split(":")
        # 1.12.2 : bits que le jeu recalcule (feuilles : vérification de décomposition ; eau qui se met à jour ; pot de fleurs, rangé à côté du bloc)
        return f"#{ {'8': '9', '10': '11'}.get(i, i)}:{int(d) & 7 if i in ('18', '161') else 0 if i in ('8', '9', '10', '11', '140') else d}"
    n, p = lire_etat(e)
    return ecrire_etat(n, {k: v for k, v in p.items() if k not in IGNOREES})


def essayer(fichier, nom=None, dossier="essai-serveur", cache="serveurs", secondes=10, rapport=None):
    """Pose `fichier` (.schem, .schematic, .litematic, .nbt) dans la version `nom` et compare le monde obtenu au fichier."""
    r = Rapport() if rapport is None else rapport
    vol = lire(fichier)
    if "air" not in vol.etats:                                # l'air porte toujours le numéro 0
        vol.etats, vol.a = ["air", *vol.etats], vol.a + 1
    vol.etats = ["air" if e == "#0:0" else e for e in vol.etats]
    vol.normaliser()
    ignore = np.zeros(vol.taille, bool)
    if "structure_void" in vol.etats:                         # « ne pas toucher au terrain »
        ignore = vol.a == vol.etats.index("structure_void")
        vol.a[ignore] = 0
    # un site entier (carte, tuile de biome) apporte son terrain : sa couche du bas couvre l'emprise, il se pose avec son air
    site = (vol.a[:, 0] != 0).mean() > .98
    creux = (vol.a == 0) & (~ignore if ignore.any() or site else interieur(vol))
    v = version(nom) if nom else vol.v
    d = Path(dossier)
    shutil.rmtree(d, ignore_errors=True)
    s = Serveur(v.nom, d, cache)
    X, Y, Z = vol.taille
    sol = -60 if v.cle >= (1, 18) else 4                      # premier bloc d'air du monde plat
    enterre = 0 if site else min(max(0, -int(vol.o[1])), Y)
    haut = v.y_max - sol + 1
    if Y > haut:
        r.dire("ALERTE", f"{v.nom} : {Y} blocs de haut, seuls les {haut} premiers sont essayés")
        vol.a, creux = vol.a[:, :haut], creux[:, :haut]
        Y = haut
    o = np.array([-(X // 2), sol, -(Z // 2)])
    if not v.aplatie and max(X, Z) > 320:
        r.dire("ALERTE", f"{v.nom} : seul le centre (320 × 320) est essayé, les blocs lointains n'étant pas chargés")
        cx, cz = max(0, (X - 320) // 2), max(0, (Z - 320) // 2)
        vol.a, creux = (t[cx:cx + 320, :, cz:cz + 320] for t in (vol.a, creux))
        vol.o = vol.o + (cx, 0, cz)
        X, Y, Z = vol.taille
        o = np.array([-(X // 2), sol, -(Z // 2)])
    herbe = "minecraft:grass_block" if v.aplatie else "minecraft:grass 0"
    prep = []
    for y in range(enterre):                                  # le terrain autour des fondations
        for x in range(0, X, 128):
            for z in range(0, Z, 128):
                prep.append(f"fill {o[0] + x} {sol + y} {o[2] + z} {o[0] + min(x + 128, X) - 1} {sol + y} {o[2] + min(z + 128, Z) - 1} {herbe}")
    prof = creux.copy()
    prof[:, enterre:] = False                                 # et l'intérieur des sous-sols, creusé dedans
    for x, y, z, x1, y1, z1, _ in _paves(prof.astype(np.int32), 32768) if prof.any() else []:
        prep.append(f"fill {x + o[0]} {y + o[1]} {z + o[2]} {x1 + o[0]} {y1 + o[1]} {z1 + o[2]} minecraft:air")
    cmd = commandes(vol, o)
    lots = [prep or ["say rien"]] + [cmd[i:i + 20000] for i in range(0, len(cmd), 20000)]
    t0 = time.time()
    if v.cle < (1, 13, 1):                                    # pas de forceload : on place le point d'apparition au centre
        s.demarrer()
        s.dire("setworldspawn 0 4 0")
        s.jalon()
        s.arreter()
    s.paquet(lots)
    try:
        s.demarrer()
        for g, val in (("doMobSpawning", "false"), ("doWeatherCycle", "false"), ("doFireTick", "false"), ("spawn_mobs", "false"),
                       ("advance_weather", "false"), ("fire_spread_radius_around_player", "0")):
            s.dire(f"gamerule {g} {val}")
        if v.cle >= (1, 13, 1):
            for x in range(o[0] >> 4, (o[0] + X >> 4) + 1, 16):
                for z in range(o[2] >> 4, (o[2] + Z >> 4) + 1, 16):
                    s.dire(f"forceload add {x * 16} {z * 16} {min(x + 15, o[0] + X >> 4) * 16} {min(z + 15, o[2] + Z >> 4) * 16}")
        s.jalon()
        time.sleep(5)
        for i in range(len(lots)):
            s.dire(f"function buildkit:p{i}")
            s.jalon()
        time.sleep(secondes)
        s.dire("save-all flush")
        s.attendre(r"Saved the (game|world)", 300)
    finally:
        s.arreter()
    refus = [l for l in s.journal if re.search(r"Couldn't load|Failed to load function|Unknown (function|block)|Could not (set|load)|Exception", l)]
    monde, etats = lire_monde(d / "world", v, o, o + (X, Y, Z) - np.array([1, 1, 1]))
    att_e = [_essentiel(e) for e in vol.etats]
    vu_e = [_essentiel(e) for e in etats]
    t = {n: i for i, n in enumerate(dict.fromkeys([*att_e, *vu_e]))}
    att, vu = np.array([t[e] for e in att_e])[vol.a], np.array([t[e] for e in vu_e])[monde]
    rev = list(t)
    nu = lambda e: e.split("[")[0] if not e.startswith("#") else e.split(":")[0]
    plein = att != t.get("air", -1)
    diff = (att != vu) & plein
    paires = {}
    for p in np.argwhere(diff):
        a, b = rev[att[tuple(p)]], rev[vu[tuple(p)]]
        paires.setdefault((a, b), []).append(tuple(int(q) for q in p + vol.o))
    # l'herbe à l'abri peut virer à la terre toute seule (observé à partir de la 1.21.5) : signalé, pas compté comme un défaut
    k = ("grass_block", "dirt")
    if k in paires:
        couvert = np.flip(np.logical_or.accumulate(np.flip(plein, 1), 1), 1)
        abri = [p for p in paires[k] if couvert[p[0] - vol.o[0], p[1] - vol.o[1] + 1:, p[2] - vol.o[2]].any()]
        reste = [p for p in paires.pop(k) if p not in set(abri)]
        if reste:
            paires[k] = reste
        for p in abri:
            diff[tuple(np.array(p) - vol.o)] = False
        if abri:
            r.dire("ALERTE", f"{v.nom} en jeu : {len(abri)} blocs d'herbe à l'abri devenus de la terre ; préférer un autre sol sous un toit")
    # l'herbe gagne la terre à l'air libre voisine : même traitement
    k = ("dirt", "grass_block")
    if k in paires and "grass_block" in t:
        gz = np.pad(att == t["grass_block"], 4)
        pousse = [p for p in paires[k] if (lambda i, j, l: gz[i - 1:i + 2, j - 1:j + 4, l - 1:l + 2].any())(*(int(p[q] - vol.o[q]) + 4 for q in range(3)))]
        reste = [p for p in paires.pop(k) if p not in set(pousse)]
        if reste:
            paires[k] = reste
        for p in pousse:
            diff[tuple(np.array(p) - vol.o)] = False
        if pousse:
            r.dire("INFO", f"{v.nom} en jeu : {len(pousse)} blocs de terre gagnés par l'herbe voisine")
    # une liane qui pousse ne fait que gagner des faces ; en perdre une reste un défaut
    faces = lambda e: {c for c, q in lire_etat(e)[1].items() if q == "true"}
    lianes = [k for k in paires if nu(k[0]) == nu(k[1]) == "vine" and faces(k[0]) < faces(k[1])]
    if lianes:
        for p in (p for k in lianes for p in paires.pop(k)):
            diff[tuple(np.array(p) - vol.o)] = False
        r.dire("INFO", f"{v.nom} en jeu : des lianes ont poussé pendant l'essai")
    noms_ = {k: q for k, q in paires.items() if nu(k[0]) != nu(k[1])}
    props = {k: q for k, q in paires.items() if nu(k[0]) == nu(k[1])}
    total, tenus = int(plein.sum()), int((plein & (att == vu)).sum())
    for titre, g in (("blocs perdus ou changés", noms_), ("états corrigés par le jeu", props)):
        if g:
            n = sum(len(q) for q in g.values())
            r.dire("ERREUR", f"{v.nom} en jeu : {n} {titre} sur {total}")
            for (a, b), q in sorted(g.items(), key=lambda kv: -len(kv[1]))[:12]:
                r.dire("INFO", f"   {len(q)} × {a} → {b}, ex. {', '.join(map(str, q[:: max(1, len(q) // 8)][:8]))}")
    libre = ~plein
    libre[:, :enterre] &= creux[:, :enterre]
    app = libre & (vu != t["air"]) if "air" in t else np.zeros(1, bool)
    if app.any():
        u, c = np.unique(vu[app], return_counts=True)
        r.dire("ALERTE", f"{v.nom} en jeu : blocs apparus dans l'air : " + ", ".join(f"{rev[i]} ({k})" for i, k in zip(u, c)))
    for l in refus[:5]:
        r.dire("ERREUR", f"{v.nom} journal : {l[:300]}")
    if not diff.any() and not refus:
        r.dire("INFO", f"{v.nom} en jeu : {tenus} blocs sur {total} posés et relus à l'identique après {secondes} s ({len(cmd)} commandes, {time.time() - t0:.0f} s)")
    return r


def essayer_mod(dossier, ident, nom, essai="essai-serveur", cache="serveurs"):
    """Charge le paquet comme un datapack et demande au jeu de générer la structure (`/place structure`, 1.19 et suivantes)."""
    r, v, d = Rapport(), version(nom), Path(essai)
    if v.cle < (1, 19):
        r.dire("ALERTE", f"{nom} : pas de commande /place structure avant la 1.19, paquet non essayé")
        return r
    shutil.rmtree(d, ignore_errors=True)
    # sol épais, sinon les parties enterrées tomberaient sous le fond du monde plat
    s = Serveur(nom, d, cache, sol=[("bedrock", 1), ("stone", 59), ("dirt", 3), ("grass_block", 1)])
    s.paquet([["say rien"]])
    shutil.copytree(Path(dossier) / "data", d / "world/datapacks/buildkit/data", dirs_exist_ok=True)
    try:
        s.demarrer()
        s.dire("forceload add -112 -112 127 127")
        s.jalon()
        time.sleep(5)
        s.dire(f"place structure {ident} 0 0 0")
        s.jalon()
        s.dire("save-all flush")
        s.attendre(r"Saved the (game|world)", 300)
    finally:
        s.arreter()
    if not any("Generated structure" in l for l in s.journal):
        r.dire("ERREUR", f"{nom} : le jeu n'a pas généré {ident}. Journal :\n" + "\n".join(s.journal[-15:]))
        return r
    module, chemin = ident.split(":")
    vol = lire(Path(dossier) / "data" / module / v.dossier_structures / f"{chemin}.nbt")
    monde, etats = lire_monde(d / "world", v, (-112, -64, -112), (127, 200, 127))
    plat = {"air", "bedrock", "dirt", "grass_block", "stone"}
    compte = lambda a, e: {n: int(c) for n, c in zip(*np.unique(np.array([lire_etat(q)[0] for q in e], object)[a].astype(str), return_counts=True)) if n not in plat}
    att, vu = compte(vol.a, vol.etats), compte(monde, etats)
    n, m = sum(att.values()), sum(min(c, vu.get(k, 0)) for k, c in att.items())
    r.dire("INFO" if m >= .995 * n else "ERREUR", f"{nom} en jeu : {ident} générée, {m} blocs retrouvés sur {n}")
    if m < .995 * n:
        r.dire("ALERTE", "manquants : " + ", ".join(f"{k} {c - vu.get(k, 0)}" for k, c in sorted(att.items(), key=lambda q: vu.get(q[0], 0) - q[1])[:8]))
    return r


# -- ajouter une version --------------------------------------------------------------------------------------------

def ajouter_version(nom, cache="serveurs"):
    """Enregistre une version inconnue à partir des fichiers officiels : liste des blocs, numéro de données, couleurs."""
    import tempfile

    from .couleurs import couleurs_depuis_assets, table
    srv = telecharger(nom, "server", cache).resolve()
    with zipfile.ZipFile(srv) as z:
        info = json.loads(z.read("version.json"))
    with tempfile.TemporaryDirectory() as t:
        nouveau = "META-INF/versions.list" in zipfile.ZipFile(srv).namelist()
        base = [java(nom)] + (["-DbundlerMainClass=net.minecraft.data.Main", "-jar", str(srv)] if nouveau else ["-cp", str(srv), "net.minecraft.data.Main"])
        subprocess.run([*base, "--reports", "--output", f"{t}/g"], cwd=t, check=True, stdout=subprocess.DEVNULL)
        rap = json.loads((Path(t) / "g/reports/blocks.json").read_text())
        blocs = {}
        for n, b in rap.items():
            props = b.get("properties", {})
            defaut = next((e.get("properties", {}) for e in b["states"] if e.get("default")), {})
            blocs[n.removeprefix("minecraft:")] = [props, defaut] if props else []
        brut = json.dumps(blocs, separators=(",", ":"), sort_keys=True).encode()
        (DATA / "blocs" / f"{nom}.json.gz").write_bytes(gzip.compress(brut, 9, mtime=0))
        lv = json.loads((DATA / "versions.json").read_text())
        lv[nom] = {"data": info["world_version"], "blocs": nom}
        lv = dict(sorted(lv.items(), key=lambda kv: -kv[1]["data"]))
        (DATA / "versions.json").write_text(json.dumps(lv, indent=1) + "\n")
        manque = [n for n in blocs if n not in table()]
        ajout = {}
        if manque:
            a = Path(t) / "assets"
            (a / "blocks").mkdir(parents=True)
            modeles, etats = {}, {}
            with zipfile.ZipFile(telecharger(nom, "client", cache)) as z:
                for f in z.namelist():
                    if m := re.fullmatch(r"assets/minecraft/textures/block/([a-z0-9_]+\.png)", f):
                        (a / "blocks" / m[1]).write_bytes(z.read(f))
                    elif m := re.fullmatch(r"assets/minecraft/models/block/([a-z0-9_]+)\.json", f):
                        modeles[m[1]] = json.loads(z.read(f))
                    elif (m := re.fullmatch(r"assets/minecraft/blockstates/([a-z0-9_]+)\.json", f)) and m[1] in manque:
                        etats[m[1]] = json.loads(z.read(f))
            (a / "blocks_models.json").write_text(json.dumps(modeles))
            (a / "blocks_states.json").write_text(json.dumps(etats))
            ajout = {k: c for k, c in couleurs_depuis_assets(a).items() if k in manque}
            f = DATA / "couleurs_ajoutees.json"
            avant = json.loads(f.read_text()) if f.exists() else {}
            f.write_text(json.dumps({**avant, **ajout}, sort_keys=True) + "\n")
    return dict(version=nom, data=info["world_version"], blocs=len(blocs), couleurs_ajoutees=sorted(ajout), sans_couleur=sorted(set(manque) - set(ajout)))
