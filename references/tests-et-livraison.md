# Tests et livraison

## 1. Contrôle local

`python -m buildkit fabriquer` relit chaque fichier et le compare au build, puis vérifie : blocs valides, supports (gravité, lanternes, plantes, portes, échelles), morceaux en l'air, feuilles persistantes, liquides qui couleraient, plus grand mur nu, palette. Rapport : `sortie/<nom>/rapport.txt`.

## 2. Essai en jeu, sur GitHub Actions

Il faut un accès en écriture au dépôt. **Le dépôt est public** : un script poussé est visible de tous. C'est l'usage prévu pour les builds ordinaires ; demande d'abord si le build vient d'un projet que la personne garde privé. Ne pousse ni images de référence, ni fichier de mod.

```bash
git switch -c build/<nom>
git add builds/<nom>.py && git commit -m "Build <nom>" && git push -u origin build/<nom>
```

Le workflow « Vérifier les builds » se lance tout seul et n'essaie que les scripts modifiés, dans chaque version de `EXPORT["versions"]`. Il refabrique le build, le pose dans un vrai serveur, attend dix secondes, sauvegarde, puis relit le monde et compare **chaque bloc**. Une structure de mod est en plus générée par `/place structure`.

Compte 3 à 5 minutes. Résultat :

```bash
gh api "repos/elit722/Build-skill/actions/runs?branch=build/<nom>&per_page=1" --jq '.workflow_runs[0] | [.id, .status, .conclusion]'
gh api "repos/elit722/Build-skill/actions/runs/<id>/jobs" --jq '.jobs[] | [.id, .name, .conclusion]'
gh api repos/elit722/Build-skill/actions/jobs/<id>/logs | grep -E "ERREUR|ALERTE|en jeu|empreinte"
```

Réussite : `blocs posés et relus à l'identique`. Vérifie que l'**empreinte** du journal est celle de ton rapport local : c'est la preuve que le fichier testé est celui que tu livres.

- *Blocs perdus* : support manquant, ou bloc qui se transforme. Corrige le script.
- *États corrigés par le jeu* : raccord faux. Corrige l'état, ou `buildkit/finition.py` si le moteur se trompe.
- *Blocs apparus* : presque toujours de l'eau qui coule.

On corrige le build, on ne retire pas un contrôle pour obtenir un résultat vert. Le propriétaire du dépôt a accepté l'EULA de Minecraft pour ces tests ; dans un autre dépôt ou sur une autre machine, demande d'abord à la personne concernée.

Limites : rien n'est essayé avec un mod installé, ni avec WorldEdit lui-même. Au-delà de la hauteur du monde ou de 320 blocs de côté en 1.12.2, seule une partie est posée, et le rapport le dit.

## 3. Livrer

Fichiers : le schematic de chaque version demandée, la planche de rendus, un ou deux gros plans, et le dossier `mod/` pour une structure.

Mode d'emploi à donner, adapté au cas :

- **WorldEdit** : copier dans `plugins/WorldEdit/schematics/` (Bukkit, Paper) ou `config/worldedit/schematics/` (Fabric, Forge), puis `//schem load <nom>` et `//paste -a`. L'option `-a` laisse le terrain en place ; sans elle, l'air du build creuse autour.
- **Build avec sous-sol** : `-a` laisserait la cave pleine de terre. Livre plutôt `<nom>_enterre.schem` (option `enterre` de `EXPORT`), à coller avec `//paste -m !structure_void` : l'intérieur est creusé, le terrain autour reste.
- **Litematica** : copier le `.litematic` dans `schematics/`.
- **Point de collage** : la position du joueur devient le point (0, 0, 0) du build. Dis où il se trouve et combien de blocs descendent sous le sol.
- **Mod** : copier `mod/data/` dans `src/main/resources/data/`, ou dans un datapack. Essai : `/place structure <modid>:<nom>`, recherche : `/locate structure <modid>:<nom>`.
