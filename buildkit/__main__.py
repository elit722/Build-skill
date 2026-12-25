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


def generer(a):
    """Commandes familles, asset, pack, prefab, carte. Chaque fichier est contrôlé et relu ; renvoie 1 à la moindre erreur."""
    from .assets import familles, presentoir
    from .biome import BIOMES, RELIEFS, carte, prefab
    from .controle import controler_build, controler_fichiers
    from .export import exporter
    from .packs import PACKS, fabriquer as assets, pack
    if a.cmd == "familles":
        from .assets import THEMES
        from .chantier import STYLES
        d = familles()
        for n, l in PACKS.items():
            print(f"\n{n}")
            for f, (h0, h1) in dict((x[0], x[1]) for x in l).items():
                print(f"  {f:20} {h0:3}-{h1:<3} {d[f]}")
        print("\nthèmes  ", *(t for t in THEMES if t not in STYLES), "\nstyles  ", *STYLES, "\nbiomes  ", *BIOMES, "\nreliefs ", *RELIEFS)
        return 0
    d, vs, fs, erreurs = Path(a.sortie), a.versions.split(","), a.formats.split(","), []

    def image(b, nom, **k):
        if not a.sans_rendu:
            from .rendu import Scene
            d.mkdir(parents=True, exist_ok=True)
            Scene(b, **k.pop("scene", {})).vue(taille=(1600, 1000), **k).save(d / f"{nom}.jpg", quality=88)

    def noter(b):
        erreurs.extend(f"{b.nom} : {e}" for e in b.erreurs)

    def terrain(b, **k):
        b.erreurs = controler_fichiers(exporter(b, d, vs, fs), controler_build(b, flottant=True, mur_max=999)).erreurs
        noter(b)
        image(b, b.nom, scene=dict(socle="fond"), azimut=30, ambiance=BIOMES[a.biome].ambiance.get("ambiance", "jour"), **k)
        print(f"{b.nom} : {' x '.join(map(str, b.dim))}, {int((b.a != 0).sum())} blocs", flush=True)
    if a.cmd == "asset":
        def valeur(v):
            try:
                return float(v)
            except ValueError:
                return v
        o = {k: valeur(v) for k, v in (x.split("=", 1) for x in a.option)}
        r = [(a.famille, a.hauteur, t, a.graine + i, o, f"{a.famille}_{t}_{a.graine + i:02d}") for t in a.theme.split(",") for i in range(a.nombre)]
        l = assets(r, d, vs, fs)
        image(l[0] if len(l) == 1 else presentoir(l), a.famille, azimut=20, elevation=14 if len(l) == 1 else 24)
        for b in l:
            noter(b)
            print(f"{b.nom} : {' x '.join(map(str, b.dim))}, {int((b.a != 0).sum())} blocs")
    elif a.cmd == "pack":
        for n in a.nom or PACKS:
            l, cat = pack(n, d, a.nombre, vs, fs)
            image(cat, f"{n}/{n}_catalogue", azimut=0, elevation=38)
            for b in l:
                noter(b)
            print(f"{n} : {len(l)} assets", flush=True)
    elif a.cmd == "prefab":
        for i, n in enumerate(a.relief or RELIEFS):
            b = prefab(a.biome, n, a.taille, a.graine + i, batis=a.batis)
            b.nom = f"{a.biome}_{n}" + ("_lieu" if a.batis else "")
            terrain(b, elevation=30)
    else:
        terrain(carte(a.biome, a.largeur, a.profondeur, a.graine), elevation=36)
    print("contrôle :", "aucune erreur, fichiers relus à l'identique" if not erreurs else f"{len(erreurs)} erreur(s)\n  " + "\n  ".join(erreurs))
    return 1 if erreurs else 0


def main():
    p = argparse.ArgumentParser(prog="buildkit")
    c = p.add_subparsers(dest="cmd", required=True)
    q = c.add_parser("fabriquer", help="lance un script de build : exports, contrôles, rendus")
    q.add_argument("script", nargs="+")
    q.add_argument("--sortie", default="sortie")
    q.add_argument("--versions", help="1.12.2,1.21 ; par défaut celle du script")
    q.add_argument("--formats", help="schem,litematic,nbt")
    q.add_argument("--sans-rendu", action="store_true")
    q = c.add_parser("familles", help="liste les familles d'assets par catégorie, les thèmes, les styles, les biomes et les reliefs")
    q = c.add_parser("asset", help="fabrique des assets d'une famille : python -m buildkit asset portail 40 --theme sculk --nombre 3 -o ruine=.5")
    q.add_argument("famille")
    q.add_argument("hauteur", type=int)
    q.add_argument("--theme", default="foret", help="un ou plusieurs thèmes, séparés par des virgules")
    q.add_argument("--graine", type=int, default=1)
    q.add_argument("--nombre", type=int, default=1, help="variantes par thème")
    q.add_argument("-o", "--option", action="append", default=[], help="réglage propre à la famille, clé=valeur")
    q = c.add_parser("pack", help="fabrique des catégories entières d'assets, avec catalogue et liste.csv ; sans nom : toutes")
    q.add_argument("nom", nargs="*")
    q.add_argument("--nombre", type=int, default=3, help="tailles par famille et par thème")
    q = c.add_parser("prefab", help="tuiles de biome qui se raccordent : python -m buildkit prefab hautes_terres crete lac --batis 1")
    q.add_argument("biome")
    q.add_argument("relief", nargs="*", help="sans relief : tous")
    q.add_argument("--taille", type=int, default=80)
    q.add_argument("--graine", type=int, default=20)
    q.add_argument("--batis", type=int, default=0, help="ruines ou statues par tuile")
    q = c.add_parser("carte", help="carte de biome d'un seul tenant : python -m buildkit carte foret_geante 240 240")
    q.add_argument("biome")
    q.add_argument("largeur", type=int)
    q.add_argument("profondeur", type=int)
    q.add_argument("--graine", type=int, default=5)
    for n in ("asset", "pack", "prefab", "carte"):
        c.choices[n].add_argument("--sortie", default="sortie")
        c.choices[n].add_argument("--versions", default="1.21")
        c.choices[n].add_argument("--formats", default="schem", help="schem,litematic,nbt")
        c.choices[n].add_argument("--sans-rendu", action="store_true")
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
    if a.cmd in ("familles", "asset", "pack", "prefab", "carte"):
        try:
            return generer(a)
        except ValueError as e:                 # nom inconnu : le message propose les proches
            print(e, file=sys.stderr)
            return 2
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
