"""Ligne de commande : python -m buildkit <commande> ..."""
import argparse
import importlib.util
import sys
from pathlib import Path


def charger(script):
    """Un script de build définit construire() -> Build, et peut définir EXPORT = dict(formats=..., versions=..., flottant=..., face=..., coupe=..., mod=dict(modid=...))."""
    s = importlib.util.spec_from_file_location(Path(script).stem, script)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def fabriquer(script, sortie, versions=None, rendu=True, formats=None, taille=(1100, 825)):
    from .controle import controler_build, controler_fichiers
    from .export import exporter
    m = charger(script)
    opt = getattr(m, "EXPORT", {})
    b = m.construire()
    d = Path(sortie) / b.nom
    d.mkdir(parents=True, exist_ok=True)
    s = exporter(b, d, versions or opt.get("versions") or [b.v.nom], formats or opt.get("formats", ("schem",)),
                 enterre=opt.get("enterre", False))
    r = controler_build(b, flottant=opt.get("flottant", False), mur_max=opt.get("mur_max", 12))
    controler_fichiers(s, r)
    if "mod" in opt:
        from .mod import paquet
        for nom_v in dict.fromkeys(x["version"] for x in s):
            if nom_v != "1.12.2":
                fichiers, avis = paquet(b, d / nom_v / "mod", version_mc=nom_v, **opt["mod"])
                r.dire("INFO", f"{nom_v} : paquet de mod, {len(fichiers)} fichiers")
                for a in avis:
                    r.dire("ALERTE", a)
    if rendu:
        from .rendu import vues
        vues(b, d / "rendus", face=opt.get("face", 0), taille=taille, coupe=opt.get("coupe"), socle=opt.get("socle", False), ambiance=opt.get("ambiance", "couchant"),
             plans=opt.get("plans"))
    (d / "rapport.txt").write_text(str(r) + "\n", encoding="utf-8")
    print(f"== {b.nom}\n{r}\n-> {d}")
    return b, s, r


def main():
    p = argparse.ArgumentParser(prog="buildkit")
    c = p.add_subparsers(dest="cmd", required=True)
    q = c.add_parser("fabriquer", help="lance un script de build : exports, contrôles, rendus")
    q.add_argument("script", nargs="+")
    q.add_argument("--sortie", default="sortie")
    q.add_argument("--versions", help="1.12.2,1.21 ; par défaut celle du script")
    q.add_argument("--formats", help="schem,litematic,nbt")
    q.add_argument("--sans-rendu", action="store_true")
    q = c.add_parser("essayer", help="pose un fichier dans un vrai serveur (demande MINECRAFT_EULA=true)")
    q.add_argument("fichier", nargs="+")
    q.add_argument("--version")
    q.add_argument("--secondes", type=int, default=10)
    q = c.add_parser("essayer-mod", help="génère une structure de mod dans un vrai serveur (demande MINECRAFT_EULA=true)")
    q.add_argument("dossier", help="dossier qui contient data/")
    q.add_argument("id", help="modid:nom")
    q.add_argument("--version", required=True)
    q = c.add_parser("version-ajouter", help="ajoute une version de Minecraft à partir des fichiers officiels")
    q.add_argument("nom")
    q = c.add_parser("versions", help="liste les versions connues")
    q = c.add_parser("blocs", help="cherche des blocs : python -m buildkit blocs copper --version 1.21")
    q.add_argument("motif")
    q.add_argument("--version")
    a = p.parse_args()

    if a.cmd == "fabriquer":
        erreurs = 0
        for s in a.script:
            erreurs += len(fabriquer(s, a.sortie, a.versions and a.versions.split(","), not a.sans_rendu, a.formats and a.formats.split(","))[2].erreurs)
        return 1 if erreurs else 0
    if a.cmd == "essayer":
        from .serveur import essayer
        erreurs = 0
        for f in a.fichier:
            r = essayer(f, a.version, secondes=a.secondes)
            print(f"== {f}\n{r}", flush=True)
            erreurs += len(r.erreurs)
        return 1 if erreurs else 0
    if a.cmd == "essayer-mod":
        from .serveur import essayer_mod
        r = essayer_mod(a.dossier, a.id, a.version)
        print(r)
        return 1 if r.erreurs else 0
    if a.cmd == "version-ajouter":
        from .serveur import ajouter_version
        print(ajouter_version(a.nom))
    if a.cmd == "versions":
        from .versions import DEFAUT, liste_versions
        for n, v in liste_versions().items():
            print(n, v["data"], "(par défaut)" if n == DEFAUT else "", "liste de blocs approchée" if v.get("approx") else "")
    if a.cmd == "blocs":
        import re

        from .couleurs import couleur
        from .versions import DEFAUT, version
        for n, d in version(a.version or DEFAUT).blocs.items():
            if re.search(a.motif, n):
                print(n, "#%02x%02x%02x" % tuple(couleur(n)[1]), " ".join(f"{k}={'|'.join(v)}" for k, v in (d or [{}])[0].items()))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:                 # sortie coupée par `| head`
        sys.stderr.close()
