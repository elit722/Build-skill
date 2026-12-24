#!/usr/bin/env python3
"""Fabrique buildkit/data à partir des paquets npm « minecraft-data » et « minecraft-assets » (MIT).

    python outils/construire_donnees.py <dossier minecraft-data/data> <dossier minecraft-assets/data/VERSION>

Seules des couleurs moyennes sont tirées des textures : aucune image du jeu n'est copiée.
Pour ajouter une version plus récente que ces paquets : `python -m buildkit version-ajouter`.
"""
import gzip
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from buildkit.couleurs import couleurs_depuis_assets  # noqa: E402

DATA = RACINE / "buildkit" / "data"


def ecrire_gz(chemin, objet):
    brut = json.dumps(objet, separators=(",", ":"), sort_keys=True).encode()
    chemin.write_bytes(gzip.compress(brut, 9, mtime=0))


def entiers(nom, n):
    """Valeurs d'une propriété numérique quand le paquet ne donne que leur nombre."""
    un = nom in ("layers", "delay", "candles", "pickles", "eggs", "flower_amount") or (nom == "distance" and n == 7)
    return [str(i + un) for i in range(n)]


def convertir(blocs):
    sortie = {}
    for b in blocs:
        etats, props = b["states"], {}
        for s in etats:
            props[s["name"]] = ([str(v) for v in s["values"]] if "values" in s else ["true", "false"] if s["type"] == "bool"
                                else entiers(s["name"], s["num_values"]))
        # l'identifiant d'un état se lit comme un nombre à base variable
        reste, defaut = b["defaultState"] - b["minStateId"], {}
        for nom in reversed(list(props)):
            reste, i = divmod(reste, len(props[nom]))
            defaut[nom] = props[nom][i]
        sortie[b["name"]] = [props, defaut] if props else []
    return sortie


def main(md, assets):
    md = Path(md)
    chemins = json.loads((md / "dataPaths.json").read_text())["pc"]
    protos = json.loads((md / "pc/common/protocolVersions.json").read_text())
    versions = {}
    for p in protos:
        nom, dv = p["minecraftVersion"], p.get("dataVersion")
        if not dv or not re.fullmatch(r"\d+(\.\d+){1,2}", nom) or dv < 1343 or nom in versions:
            continue
        dossier = chemins.get(nom, {}).get("blocks")
        fichier = None
        if dossier and dv >= 1519:
            fichier = dossier.split("/")[1]
            cible = DATA / "blocs" / f"{fichier}.json.gz"
            if not cible.exists():
                ecrire_gz(cible, convertir(json.loads((md / dossier / "blocks.json").read_text())))
        versions[nom] = {"data": dv, "blocs": fichier}
    # version sans liste propre : la liste connue la plus proche en dessous
    precedent = None
    for nom, v in sorted(versions.items(), key=lambda t: t[1]["data"]):
        if v["blocs"] is None and v["data"] >= 1519:
            v["blocs"], v["approx"] = precedent, True
        precedent = v["blocs"] or precedent
    (DATA / "versions.json").write_text(json.dumps(versions, indent=1) + "\n")
    ecrire_gz(DATA / "ids_1_12.json.gz", json.loads((md / "pc/common/legacy.json").read_text())["blocks"])
    noms = {b["id"]: b["name"] for b in json.loads((md / "pc/1.12/blocks.json").read_text())}
    ecrire_gz(DATA / "noms_1_12.json.gz", noms)
    ecrire_gz(DATA / "couleurs.json.gz", couleurs_depuis_assets(Path(assets)))
    print(len(versions), "versions")


if __name__ == "__main__":
    main(*sys.argv[1:3])
