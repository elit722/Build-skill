#!/usr/bin/env python3
"""Essai dans un serveur Fabric avec WorldEdit : charge et colle de vrais .schem, puis compare le monde au fichier. Pour GitHub Actions.

    MINECRAFT_EULA=true python outils/essai_fabric.py 1.21 asset.schem tuile.schem --mod sortie/auberge/1.21/mod exemple:auberge

Un site (couche du bas pleine) se colle avec `//paste`, le reste avec `//paste -a`, comme le ferait une personne.
Avant la 1.21, chaque fichier est collé deux fois de suite, comme le demandent les guides.
Une tuile carrée est aussi collée après `//rotate 90`, pour vérifier le décalage d'un bloc annoncé dans les guides.
--mod range la structure dans un vrai mod (.jar) et demande au jeu de la générer."""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from buildkit import nbt  # noqa: E402
from buildkit.controle import Rapport  # noqa: E402
from buildkit.export import lire  # noqa: E402
from buildkit.serveur import Serveur, _essentiel, _json, lire_monde  # noqa: E402
from buildkit.versions import lire_etat  # noqa: E402

FABRIC = "https://meta.fabricmc.net/v2/versions"
ECART, HAUT = 640, 100                                                  # distance entre deux builds collés ; hauteur, au-dessus du monde plat


def prendre(url, chemin, sha512=None):
    with urllib.request.urlopen(url, timeout=300) as r, open(chemin, "wb") as s:
        shutil.copyfileobj(r, s)
    if sha512 and hashlib.sha512(Path(chemin).read_bytes()).hexdigest() != sha512:
        raise OSError(f"téléchargement corrompu : {url}")
    return Path(chemin)


def modrinth(projet, mc, dossier):
    q = urllib.parse.urlencode({"loaders": '["fabric"]', "game_versions": json.dumps([mc])})
    l = _json(f"https://api.modrinth.com/v2/project/{projet}/version?{q}")
    v = next((x for x in l if x["version_type"] == "release"), l[0])
    f = next((x for x in v["files"] if x["primary"]), v["files"][0])
    print(f"{projet} {v['version_number']}")
    return prendre(f["url"], Path(dossier) / f["filename"], f["hashes"]["sha512"])


def serveur_fabric(mc, dossier):
    shutil.rmtree(dossier, ignore_errors=True)
    s = Serveur(mc, dossier, "serveurs", memoire="8G")                     # WorldEdit garde en mémoire tout ce qu'il colle
    stable = lambda l: next(x for x in l if x["stable"])["version"]
    chargeur, installeur = stable(_json(f"{FABRIC}/loader")), stable(_json(f"{FABRIC}/installer"))
    s.jar = prendre(f"{FABRIC}/loader/{mc}/{chargeur}/{installeur}/server/jar", s.d / "fabric.jar").resolve()
    (s.d / "mods").mkdir()
    for p in ("fabric-api", "worldedit"):
        modrinth(p, mc, s.d / "mods")
    print(f"fabric {chargeur}")
    return s


def comparer(vol, monde, etats, r, titre, ancien=False):
    att_e, vu_e = [_essentiel(e) for e in vol.etats], [_essentiel(e) for e in etats]
    t = {n: i for i, n in enumerate(dict.fromkeys(["air", "structure_void", *att_e, *vu_e]))}
    att, vu, rev = np.array([t[e] for e in att_e])[vol.a], np.array([t[e] for e in vu_e])[monde], list(t)
    att = np.where((att == 1) & (vu == 0), 0, att)                      # WorldEdit 7.3 ne colle pas les vides de structure
    diff = att != vu
    paires = {}
    for i, j in zip(att[diff], vu[diff]):
        paires[(rev[i], rev[j])] = paires.get((rev[i], rev[j]), 0) + 1

    def vit(attendu, vu):
        """L'herbe s'étend ou passe à la terre, une liane pousse : cela arrive pendant l'essai. Une liane qui perd une face reste un défaut."""
        (na, pa), (nb, pb) = lire_etat(attendu), lire_etat(vu)
        garde = all(pb.get(f) == "true" for f, q in pa.items() if q == "true")
        return {na, nb} == {"grass_block", "dirt"} or nb == "vine" and (na == "air" or na == "vine" and garde)
    grave = {k: n for k, n in paires.items() if not vit(*k)}
    # WorldEdit 7.2 pose le haut d'une grande plante avant son pied quand ils sont dans deux tranches de 16 blocs
    hauts = {k: n for k, n in grave.items() if ancien and k[0].endswith("[half=upper]") and k[1] == "air"}
    n, perdus = int((att != 0).sum()), sum(grave.values())
    r.dire("ERREUR" if len(grave) > len(hauts) else "INFO", f"{titre} : {n - perdus} blocs sur {n} collés à l'identique")
    if hauts:
        r.dire("ALERTE", f"{titre} : WorldEdit a perdu le haut de {sum(hauts.values())} grande(s) plante(s)")
        grave = {k: n for k, n in grave.items() if k not in hauts}
    for (a, b), c in sorted(grave.items(), key=lambda q: -q[1])[:12]:
        r.dire("INFO", f"   {c} × {a} → {b}")


def deplacer(source, copie, dx, dy):
    """Copie d'un .schem dont l'origine enregistrée est (dx, dy, 0) : `//paste -o` la colle là. Pour WorldEdit avant la 7.3 : la console ne peut pas y choisir de position."""
    nom, r = nbt.lire(Path(source).read_bytes())
    r["Offset"] = r["Offset"] + np.array([dx, dy, 0], np.int32)
    Path(copie).write_bytes(nbt.ecrire(r, nom))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("fichiers", nargs="*")
    p.add_argument("--mod", nargs=2, metavar=("DOSSIER", "ID"))
    a = p.parse_args()
    s, r = serveur_fabric(a.version, "essai-fabric"), Rapport()
    vols, place = [lire(f) for f in a.fichiers], s.v.cle >= (1, 21)
    # un catalogue se colle aussi avec -a : son air ferait travailler WorldEdit dix fois plus
    sites = [bool((v.a[:, 0] != 0).mean() > .98) and "catalogue" not in str(f) for v, f in zip(vols, a.fichiers)]
    tournes = [i for i, v in enumerate(vols) if place and sites[i] and v.taille[0] == v.taille[2]]
    plans = s.d / "config/worldedit/schematics"
    plans.mkdir(parents=True)
    for i, f in enumerate(a.fichiers):
        shutil.copy(f, plans / f"essai{i}.schem") if place else deplacer(f, plans / f"essai{i}.schem", i * ECART, HAUT)
    if a.mod:
        dossier, ident = a.mod
        with zipfile.ZipFile(s.d / "mods/exemple.jar", "w") as z:
            z.writestr("fabric.mod.json", json.dumps({"schemaVersion": 1, "id": ident.split(":")[0], "version": "1.0.0", "name": "Exemple",
                                                      "depends": {"minecraft": "*", "fabric-api": "*"}}))
            for f in Path(dossier).rglob("*"):
                if f.is_file() and f.relative_to(dossier).parts[0] == "data":
                    z.write(f, f.relative_to(dossier))

    def ordre(commande, motif, delai=90):
        t0 = time.time()
        s.dire(commande)
        l = s.attendre(motif + r"|(?i:does not exist|unknown|you need|invalid|error|selection first|clipboard is empty|player is required)", delai)
        print(f"{commande} : {time.time() - t0:.0f} s", flush=True)
        if not re.search(motif, l):
            r.dire("ERREUR", f"{a.version} : « {commande} » : {l.strip()[:200]}")
    try:
        s.demarrer(400)
        for g in ("doMobSpawning", "doFireTick", "doWeatherCycle"):
            s.dire(f"gamerule {g} false")
        s.jalon()
        ordre("//world world_minecraft:overworld", "(?i)world override")
        for i in range(len(vols)):
            if place:                                                   # depuis la console, WorldEdit 7.3 colle toujours à la position 1
                ordre(f"//pos1 {i * ECART},{HAUT},0", "position set to")
            ordre(f"schem load essai{i}", "Paste it with")
            for _ in range(1 if place else 2):                          # WorldEdit 7.2 pose parfois une plante avant son support : le second collage la remet
                ordre("//paste" + (" -o" if not place else "") + ("" if sites[i] else " -a"), "has been pasted", 90 + vols[i].a.size // 50000)
                s.jalon()                                               # après un gros collage, le serveur rattrape son retard : lumière, sauvegarde
            if i in tournes:
                ordre("//rotate 90", "rotated")
                ordre(f"//pos1 {i * ECART},{HAUT},{ECART}", "position set to")
                ordre("//paste", "has been pasted", 90 + vols[i].a.size // 50000)
            s.dire("//clearhistory")
        if a.mod:
            s.dire(f"execute positioned 0 0 {4 * ECART} run forceload add ~-80 ~-80 ~80 ~80")
            s.jalon()
            time.sleep(8)
            ordre(f"place structure {a.mod[1]} 0 0 {4 * ECART}", "Generated structure")
        time.sleep(5)
        s.dire("save-all flush")
        s.attendre(r"Saved the (game|world)", 300)
    finally:
        try:                                                            # WorldEdit empêche parfois le serveur de finir ; le monde est déjà sauvegardé
            s.dire("stop")
            s.p.wait(20)
        except (OSError, subprocess.TimeoutExpired):
            s.p.kill()
            s.p.wait()
        print("\n".join(l[:220] for l in s.journal if re.search(r"(?i)worldedit|error|exception|clipboard|pasted|placing|override|structure|unknown", l)))
    for i, vol in enumerate(vols):
        octets = gzip.decompress(Path(a.fichiers[i]).read_bytes())
        titre = f"{a.version} WorldEdit, {Path(a.fichiers[i]).name} (empreinte {hashlib.sha256(octets).hexdigest()[:12]})"
        o = np.asarray(vol.o) + (i * ECART, HAUT, 0)
        monde, etats = lire_monde(s.d / "world", vol.v, o, o + vol.taille - np.array([1, 1, 1]))
        comparer(vol, monde, etats, r, titre, ancien=not place)
        if i in tournes:                                                # un quart de tour envoie (x, z) sur (-z, x) : une tuile de 80 va alors de -39 à 40
            X, Y, Z = vol.taille
            o = np.array([i * ECART - vol.o[2] - Z + 1, HAUT + vol.o[1], ECART + vol.o[0]])
            monde, etats = lire_monde(s.d / "world", vol.v, o, o + (Z - 1, Y - 1, X - 1))
            nom = lambda l: np.array([lire_etat(e)[0].replace("structure_void", "air") for e in l])      # les vides de structure ne sont pas collés
            faux = int((nom(vol.etats)[vol.a].transpose(2, 1, 0)[::-1] != nom(etats)[monde]).sum())
            r.dire("ERREUR" if faux > 50 else "INFO", f"{titre}, tournée d'un quart de tour : {faux} blocs mal placés")
    if a.mod:
        r.dire("INFO", f"{a.version} Fabric : structure {a.mod[1]} générée depuis un mod" if any("Generated structure" in l for l in s.journal) else "structure non générée")
    print(r)
    return 1 if r.erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
