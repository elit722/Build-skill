# Versions de Minecraft

Défaut : **1.21**. Le moteur connaît toutes les versions finales de Java Edition de la 1.12.2 à la 26.4 (`python -m buildkit versions`).

## Choisir la version du script

`Build(..., version_mc="1.16.5")` valide les blocs pour cette version pendant l'écriture : fais-le quand la personne vise **une** version ancienne, et choisis ta palette dans ses blocs. Pour livrer un même build à plusieurs versions, écris-le en 1.21 et liste les versions dans `EXPORT`.

À l'export, un bloc absent est remplacé par le plus proche : liste choisie à la main d'abord, puis même forme et couleur la plus proche. Chaque remplacement figure dans le rapport. **Relis cette liste** : si une matière principale change, regarde le rendu de cette version ou change la palette. S'il n'y a pas d'équivalent sûr, l'export s'arrête et nomme le bloc. Les petits décors de surface sans équivalent (pousses du Nether, coraux morts, cornichons de mer) sont simplement retirés, comme les plantes dont le sol a été remplacé.

Assets, packs, tuiles et cartes se demandent dans une autre version avec `--versions 1.12.2`. Les couleurs y sont proches ; les biomes perdent une partie de leurs petites plantes.

| Version | Fichier | Particularités |
|---|---|---|
| 1.12.2 | `.schematic` | identifiants numériques, 256 blocs de haut, 254 blocs seulement |
| 1.13 à 1.20.2 | `.schem` v2 | 256 blocs de haut avant la 1.18, 384 ensuite |
| 1.20.4 et suivantes | `.schem` v3 | WorldEdit 7.3 ou plus récent |
| toutes sauf 1.12.2 | `.litematic`, `.nbt` | `data/<modid>/structures/` avant la 1.21, `structure/` ensuite |
| 26.4 et suivantes | `.nbt`, `.litematic` | écrits avec le numéro de données de la 26.1, que le jeu convertit : la 26.4 a changé la façon d'écrire un état |
| 1.19 et suivantes | paquet de mod | fichiers de génération complets |

Une dalle de pierre `stone_slab` est la dalle lisse avant la 1.14 : normal si elle apparaît sous ce nom.

## Version inconnue du moteur

Ne devine jamais une liste de blocs. Ajoute la version à partir des fichiers officiels de Mojang :

- **GitHub Actions** : lance le workflow « Ajouter une version de Minecraft » avec le numéro. Il lit la liste des blocs du serveur, essaie le banc d'essai en jeu et pousse une branche `version-X`.
- **Sur une machine avec accès à Mojang et Java** : `python -m buildkit version-ajouter X`.

Les versions marquées « liste de blocs approchée » exportent bien, mais ignorent les blocs ajoutés par cette version. Le même workflow les complète.

Si un format change dans une future version, l'essai en jeu échoue avec le détail des blocs qui diffèrent : corrige `buildkit/export.py` ou `buildkit/serveur.py`, relance le banc d'essai sur toutes les versions.

## Blocs de mod

Écris `"monmod:acier[facing=north]"` et déclare `Build(..., mods=["monmod"])`. L'identifiant vient du jar, de la documentation ou de la personne, jamais de ta mémoire : le moteur ne peut pas le vérifier. Donne une couleur de rendu avec `from buildkit.couleurs import declarer` puis `declarer("monmod:acier", (92, 96, 104))`. L'essai sur serveur vanilla ne peut pas poser ces blocs : dis-le à la livraison.
