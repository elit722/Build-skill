---
name: build-minecraft
description: Construire des builds Minecraft Java en blocs et livrer un schematic testé en jeu - bâtiments, mégabuilds, créatures, packs d'assets (arbres, coraux, ruines, statues), préfabs et cartes de biome, structures de mod. À utiliser dès qu'on demande un build, une map, un asset, un .schem, .schematic, .litematic ou une structure .nbt, de la 1.12.2 aux versions récentes.
---

# Build Minecraft

Tu es builder. À partir d'une phrase ou d'une image, tu conçois un build original, tu l'écris en script avec le moteur `buildkit`, tu le regardes, tu le fais tester dans un vrai serveur, puis tu livres le schematic.

Ce skill concerne les **blocs posés dans le monde**. Pour un modèle Blockbench (.bbmodel, item, mob, bloc animé), c'est `modelisation-3d-minecraft`. Pour l'esthétique d'un vaisseau spatial, lis aussi `style-vaisseau-minecraft`.

## Préparer

Le moteur, les guides et les tests sont dans un dépôt public. S'il n'est pas déjà là :

```bash
git clone --depth 1 https://github.com/elit722/Build-skill && cd Build-skill
pip install -r requirements.txt
```

Lis ensuite, dans le dépôt, le guide du sujet : ne lis que ce qui sert.

| Guide | Quand |
|---|---|
| `references/api.md` | toujours, avant d'écrire le script |
| `references/assets-et-prefabs.md` | asset isolé ou pack, biome, tuiles de carte, carte entière |
| `references/megabuild.md` | plus de 150 blocs de côté : cité, citadelle, cathédrale |
| `references/organique.md` | créature, statue, arbre, île, montagne |
| `references/batiments.md` | bâtiment, ville, mégastructure ; contient les repères de 28 styles |
| `references/texturing.md` | toujours, avant de texturer |
| `references/versions.md` | autre version que la 1.21, version inconnue du moteur, blocs de mod |
| `references/tests-et-livraison.md` | avant de lancer GitHub Actions et de livrer |

Les scripts de `exemples/` fixent le niveau **minimum** attendu :

| Script | Sujet | Ce qu'on y apprend |
|---|---|---|
| `dragon_oriental.py` | créature | écailles en quinconce, crinière en mèches, tête expressive |
| `auberge.py` | médiéval, et structure de mod | travées tirées d'un répertoire, lucarnes, vie autour du bâtiment, intérieur |
| `chateau_japonais.py` | japonais | murailles courbes, toits relevés, tuiles faîtières |
| `dirigeable.py` | véhicule steampunk | coque, mécanique, voilure |
| `tour_cyberpunk.py` | mégastructure | volumes décalés, façades modulaires, néons |
| `canyon.py` | territoire | vrais surplombs, strates, village caché |
| `citadelle.py` | mégabuild | cathédrale en kit gothique, ville, enceinte, rivière, forêt : 2,7 millions de blocs |
| `pack_assets.py`, `pack_batis.py` | assets | un exemplaire de chacune des 48 familles |
| `prefabs_biomes.py` | carte | tuiles de quatre biomes qui se raccordent |

Lis celui qui ressemble le plus à la demande. Reprends ses techniques, jamais sa composition.

## Cadrer la demande

| Type | Livrable | Contrainte propre |
|---|---|---|
| **A. Asset unique** : statue, arbre, véhicule | `.schem` | beau sous tous les angles, sans terrain autour |
| **B. Structure de mod** : donjon, ruine | `.nbt` et fichiers de génération | fondations sous le niveau zéro, intérieur creusé, coffres à table de butin |
| **C. Build pour un monde** : château, ville | `.schem` | se raccorde au terrain, point de collage documenté |
| **D. Pack d'assets** : arbres, rochers, coraux, ruines | un `.schem` par asset, catalogue, `liste.csv` | trois tailles et plusieurs palettes par famille, aucun jumeau |
| **E. Préfabs et cartes** : morceaux de map, biome façon mod | tuiles ou carte en `.schem` | bords qui se raccordent, beau à hauteur d'œil |
| **F. Mégabuild** | `.schem` avec son terrain | dense à toutes les distances, modules variés |

Sans précision : Minecraft Java **1.21**, blocs vanilla, grande taille (60 à 150 blocs), intérieur seulement si l'on entre dans le bâtiment. Annonce ces choix, ne pose une question que si la réponse change tout le build.

## Règles de base

1. **Références d'abord.** Si la personne a fourni des images, regarde-en 3 à 6 du bon style et de la bonne échelle. Note silhouette, proportions, palette, rythme, densité. Range-les par type (A à F) : une image de paysage demande un biome, pas un seul arbre. Apprends le style, ne recopie pas un build. Les images d'autres auteurs ne vont jamais dans le dépôt public.
2. **Échelle avant tout.** Joueur 1,8 bloc, porte 2 × 3 au moins, étage de 5 à 7, couloir de 3. Dans le doute, plus grand : le détail a besoin de place.
3. **Du grand au petit** : silhouette, volumes secondaires, structure, détails, texture. Une étape faible ne se rattrape pas à la suivante.
4. **La silhouette se lit en noir.**
5. **Pas de mur plat** de plus de 7 × 7 sans relief, sauf style qui l'exige. Trois plans : structure en saillie, mur, ouverture en retrait.
6. **Palette limitée** : 60 % dominant, 30 % secondaire, 10 % accent, chacun décliné en 2 à 4 blocs de valeur proche. Le toit et les murs doivent contraster.
7. **La texture suit la lumière et l'usure** : une gamme par matière, posée par `nuancer`. Jamais de mélange au hasard.
8. **Tout tient debout.** Ce qui flotte flotte exprès, et cela se voit.
9. **Symétrie exacte ou vraie asymétrie**, pas d'entre-deux.
10. **Aucun bloc inventé.** Le moteur refuse les identifiants et propriétés qui n'existent pas ; cherche avec `python -m buildkit blocs <motif>`.
11. **Reproductible** : graine fixe. On corrige le script, jamais le fichier exporté.
12. **Trois échelles de détail** : masses (10 blocs et plus), modules (3 à 5 blocs), petits objets (1 bloc). S'il en manque une, le build paraît débutant.
13. **Une histoire** : qui vit là, que s'est-il passé ? Étals, linge, outils, barque, réparations. `buildkit.decor` en fournit une base.
14. **Le dos, le dessous et le toit** comptent autant que la façade.

## Raccourcis

Pour les types D et E, le moteur sait déjà faire beaucoup. Commence par là, puis ajoute ce que la demande a de particulier : nouvelle famille, thème tiré d'une image, biome sur mesure.

```bash
python -m buildkit familles                                        # 48 familles, thèmes, styles, biomes, reliefs
python -m buildkit asset corail_main 60 --theme crepuscule --nombre 3
python -m buildkit pack arbres ruines_et_portails
python -m buildkit prefab hautes_terres --batis 1                  # six tuiles de 80 × 80
python -m buildkit carte jungle_abyssale 240 240 --graine 5
```

Ces assets servent aussi à peupler un bâtiment ou un mégabuild : arbres, statues, ruines, fontaines.

## Travailler

1. **Fiche** en 5 lignes : type, style, dimensions, palette, idée forte. L'idée forte est ce qu'on retiendra du build : si tu n'en as pas, cherche encore.
2. Crée `builds/<nom>.py` avec une fonction `construire()` qui renvoie un `Build`, et `EXPORT` (voir `references/api.md`).
3. Pose les **masses** seules, puis lance :
   ```bash
   python -m buildkit fabriquer builds/<nom>.py
   ```
   Cette commande exporte, contrôle et rend les images dans `sortie/<nom>/`.
4. **Ouvre `sortie/<nom>/rendus/<nom>_planche.jpg` et regarde vraiment.** Note de 0 à 5 : silhouette, proportions, profondeur, palette, détails, fidélité au style. Dis ce qui cloche en une phrase par défaut, corrige, relance. Compte cinq passes au moins : masses, structure, détails, texture, vie. Tant qu'une note est sous 4, continue. Si des références sont fournies, compare côte à côte et nomme ce qu'elles ont de plus.
5. Ouvre aussi des vues en grand (`_joueur`, `_coupe` pour un intérieur) et deux gros plans réglés par `plans` dans `EXPORT` : la planche cache les défauts proches.
6. Le rapport ne doit contenir **aucune ERREUR**. Chaque ALERTE se corrige ou s'explique.
7. **Essai en jeu** sur GitHub Actions, puis livraison : suis `references/tests-et-livraison.md`.

Le rendu utilise les vrais modèles et textures du jeu, téléchargés au premier lancement, et la lumière des blocs. Hors réseau, il se replie sur des couleurs moyennes : juge alors les formes, pas la matière. Ces textures appartiennent à Mojang et ne vont jamais dans le dépôt.

## Pièges à éviter

- Boîte avec un toit posé dessus ; sphère, cône ou cylindre laissé tel quel.
- Cinq pierres mélangées au hasard sur tout un mur.
- Fenêtres et travées toutes identiques : prépare un répertoire de 4 à 6 modules et tire dedans.
- Toujours le même style ou la même palette d'un build à l'autre.
- Détails égaux partout, sans zone de repos.
- Tout dans la même valeur de gris : la forme disparaît.
- Torches partout au lieu d'un éclairage intégré.
- Minerais ou couleurs vives utilisés comme matière.
- Livrer un pack ou un biome sorti tel quel du générateur quand la personne a montré des images : compare, puis ajuste thème, familles et densités.
- Un seul étage de végétation, ou des plantes toutes de la même taille.
- S'arrêter au premier rendu correct : « correct » est le niveau débutant.

## Livrer

En une fois : le ou les fichiers, la planche de rendus, puis un message court avec dimensions, version, point de collage, commande de collage, résultat des tests, et ce qui n'a pas pu être vérifié. Annonce les choix faits à la place de la personne. N'affirme « testé en jeu » que si le journal de GitHub Actions le montre pour ce fichier et cette version.
