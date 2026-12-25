# Tests et livraison

## 1. Contrôle local

`python -m buildkit fabriquer` relit chaque fichier et le compare au build, puis vérifie : blocs valides, supports jugés comme en jeu (gravité, lanternes, plantes, lianes, portes, échelles), morceaux en l'air, feuilles persistantes, liquides qui couleraient, plus grand mur nu, palette. Rapport : `sortie/<nom>/rapport.txt`.

## 2. Essai en jeu, sur GitHub Actions

Il faut un accès en écriture au dépôt. **Le dépôt est public** : un script poussé est visible de tous. C'est l'usage prévu pour les builds ordinaires ; demande d'abord si le build vient d'un projet que la personne garde privé. Ne pousse ni images de référence, ni fichier de mod.

```bash
git switch -c build/<nom>
git add builds/<nom>.py && git commit -m "Build <nom>" && git push -u origin build/<nom>
```

Le workflow « Vérifier les builds » se lance tout seul et n'essaie que les scripts modifiés, dans chaque version de `EXPORT["versions"]`. Il refabrique le build, le pose dans un vrai serveur, attend dix secondes, sauvegarde, puis relit le monde et compare **chaque bloc**. Une structure de mod est en plus générée par `/place structure`. Lancé à la main dans l'onglet Actions sans nom de script, il essaie tout.

Compte 4 à 6 minutes. Résultat :

```bash
gh api "repos/elit722/Build-skill/actions/runs?branch=build/<nom>&per_page=1" --jq '.workflow_runs[0] | [.id, .status, .conclusion]'
gh api "repos/elit722/Build-skill/actions/runs/<id>/jobs" --jq '.jobs[] | [.id, .name, .conclusion]'
gh api repos/elit722/Build-skill/actions/jobs/<id>/logs | grep -E "ERREUR|ALERTE|en jeu|empreinte"
```

Réussite : `blocs posés et relus à l'identique`, puis en 1.21 `collés à l'identique`. Vérifie que l'**empreinte** du journal est celle de ton rapport local : c'est la preuve que le fichier testé est celui que tu livres.

- *Blocs perdus* : support manquant, ou bloc qui se transforme. Corrige le script.
- *États corrigés par le jeu* : raccord faux. Corrige l'état, ou `buildkit/finition.py` si le moteur se trompe.
- *Blocs apparus* : presque toujours de l'eau qui coule.

On corrige le build, on ne retire pas un contrôle pour obtenir un résultat vert. Le propriétaire du dépôt a accepté l'EULA de Minecraft pour ces tests ; dans un autre dépôt ou sur une autre machine, demande d'abord à la personne concernée.

Limites : ces essais posent les blocs par commandes, dans un serveur sans mod. Au-delà de la hauteur du monde ou de 320 blocs de côté en 1.12.2, seule une partie est posée, et le rapport le dit.

### WorldEdit et mod Fabric

En 1.21, le même workflow colle ensuite chaque `.schem` du script avec WorldEdit et recompare le monde au fichier. Cet essai est plus sévère : WorldEdit réveille chaque bloc collé, et ce qui est mal accroché tombe, alors que l'essai par commandes le laisse passer.

Pour un asset, un pack, des tuiles ou une carte sortis d'une commande, lance « Essai Fabric et WorldEdit » avec les commandes qui ont fabriqué les fichiers livrés, une machine par commande :

```bash
gh api -X POST repos/elit722/Build-skill/actions/workflows/fabric.yml/dispatches -f ref=main \
  -f 'inputs[commandes]=pack arbres ; carte recif_onirique 240 240 --graine 2'
```

Mets ta branche dans `ref` si tu as ajouté une famille ou un thème. Un pack est jugé sur son catalogue, qui contient tous ses assets. L'empreinte du journal doit être celle du fichier livré : `gzip -dc <fichier>.schem | sha256sum | cut -c1-12`.

Une tuile carrée est aussi collée après un quart de tour. Le lancement ordinaire, sans commande, génère en plus une structure rangée dans un vrai mod Fabric, en 1.20.1 et 1.21. Avant la 1.20.1, WorldEdit pour Fabric n'accepte pas les commandes de la console : pas d'essai possible. Litematica, Forge et NeoForge n'ont jamais été essayés : dis-le à la livraison.

### Assets et cartes dans les autres versions

Pour poser des assets ou un biome dans une version plus ancienne ou plus récente, ajoute un script court dans `builds/` :

```python
from buildkit.assets import asset, presentoir

EXPORT = dict(versions=["1.12.2", "26.4"], formats=("schem",), mur_max=99, flottant=True)

def construire():
    return presentoir([asset(f, h, "crepuscule", g) for f, h, g in (("corail_main", 60, 1), ("portail", 36, 4), ("banian", 50, 2))], "essai_assets")
```

`echantillon(categories, nom)` (`buildkit.packs`) y met un exemplaire de chaque famille d'une catégorie. Pour un biome, renvoie `prefab(...)`, `mosaique(...)` ou `carte(...)` avec `socle="fond"` dans `EXPORT`. Un échantillon essayé ne prouve rien pour les autres fichiers du pack : dis ce qui est passé en jeu et ce qui ne l'est pas.

## 3. Livrer

Fichiers : le schematic de chaque version demandée, la planche de rendus, un ou deux gros plans, et le dossier `mod/` pour une structure.

Mode d'emploi à donner, adapté au cas :

- **WorldEdit** : copier dans `plugins/WorldEdit/schematics/` (Bukkit, Paper) ou `config/worldedit/schematics/` (Fabric, Forge), puis `//schem load <nom>` et `//paste -a`. L'option `-a` laisse le terrain en place ; sans elle, l'air du build creuse autour. **Avant la 1.21**, coller deux fois de suite au même endroit : WorldEdit 7.2 pose parfois un buisson ou une lanterne avant son support, et le second collage les remet. Quelques hautes herbes peuvent tout de même rester coupées.
- **Terrain fourni par le build** (tuile, carte, mégabuild) : `//paste` **sans** `-a`, sinon les creux restent pleins. Se placer à la hauteur prévue pour la surface. Au-delà d'un million de blocs, conseiller FastAsyncWorldEdit et une sauvegarde du monde avant de coller. Mesuré en 1.21 : 5 à 10 secondes de collage pour 2 millions de blocs, puis jusqu'à une minute de serveur figé pour la lumière.
- **Pack d'assets** : un fichier par asset, rangé par catégorie, avec `liste.csv` et l'image du catalogue. Conseiller de coller d'abord le catalogue dans un monde plat pour choisir, avec `//paste -a` : sans `-a`, son air compte pour 18 millions de blocs.
- **Build avec sous-sol** : `-a` laisserait la cave pleine de terre. Livre plutôt `<nom>_enterre.schem` (option `enterre` de `EXPORT`), à coller avec `//paste -m !structure_void` : l'intérieur est creusé, le terrain autour reste.
- **Litematica** : copier le `.litematic` dans `schematics/`.
- **Point de collage** : la position du joueur devient le point (0, 0, 0) du build. Dis où il se trouve et combien de blocs descendent sous le sol.
- **Mod** : copier `mod/data/` dans `src/main/resources/data/`, ou dans un datapack. Essai : `/place structure <modid>:<nom>`, recherche : `/locate structure <modid>:<nom>`.
