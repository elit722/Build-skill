# Build-skill

Un skill pour que Claude construise des builds Minecraft Java et livre un schematic **testé dans un vrai serveur**, de la 1.12.2 aux versions récentes (1.21 par défaut).

![Citadelle](apercus/citadelle.jpg)

| Assets : 48 familles, 24 palettes | Biomes et préfabs qui se raccordent |
|---|---|
| ![Coraux et cristaux](apercus/assets_coraux.jpg) | ![Récif onirique](apercus/biome_recif.jpg) |
| ![Statues](apercus/assets_statues.jpg) | ![Jungle abyssale](apercus/biome_jungle.jpg) |
| ![Arbres](apercus/assets_arbres.jpg) | ![Forêt géante](apercus/biome_foret.jpg) |
| ![Ruines et portails](apercus/assets_ruines.jpg) | ![Hautes terres](apercus/biome_terres.jpg) |

| Dragon oriental | Auberge à colombages, aussi en structure de mod |
|---|---|
| ![Dragon oriental](apercus/dragon_oriental.jpg) | ![Auberge](apercus/auberge.jpg) |
| **Château japonais** | **Dirigeable steampunk** |
| ![Château japonais](apercus/chateau_japonais.jpg) | ![Dirigeable](apercus/dirigeable.jpg) |
| **Tour cyberpunk** | **Canyon** |
| ![Tour cyberpunk](apercus/tour_cyberpunk.jpg) | ![Canyon](apercus/canyon.jpg) |

## Utiliser

Demandez un build à Claude avec le skill `build-minecraft` : une statue, un château, une structure pour un mod, un pack d'assets, un biome, une carte. Vous recevez le fichier (`.schem`, `.schematic`, `.litematic` ou `.nbt`), des images de contrôle et le résultat des tests.

À la main :

```bash
pip install -r requirements.txt
python -m buildkit fabriquer exemples/auberge.py             # fichiers, contrôles et images dans sortie/
python -m buildkit familles                                  # tout ce que le générateur sait faire
python -m buildkit asset corail_main 60 --theme crepuscule --nombre 3
python -m buildkit pack                                      # les 12 catégories, 417 assets
python -m buildkit prefab hautes_terres --batis 1            # six tuiles de 80 × 80, une ruine sur chacune
python -m buildkit carte foret_geante 240 240
```

Un asset se colle avec `//paste -a`. Une tuile ou une carte se colle avec `//paste`, sans `-a`.

## Contenu

- `SKILL.md` : la méthode et les règles de build, lues par Claude
- `references/` : moteur, assets et préfabs, mégabuilds, organique, bâtiments et styles, texturing, versions, tests
- `buildkit/` : le moteur Python
- `exemples/` : dix scripts complets ; `builds/` : les vôtres
- `.github/workflows/` : essais en jeu, et ajout d'une nouvelle version de Minecraft

## Tests

À chaque changement du moteur, un banc d'essai et les exemples sont posés dans des serveurs Minecraft officiels, puis relus bloc par bloc. Quand seul un build change, seul ce build est essayé.

En 1.21, chaque build est ensuite collé avec WorldEdit dans un serveur Fabric, et le monde est comparé au fichier. Le workflow « Essai Fabric et WorldEdit » fait de même pour un pack ou une carte sortis d'une commande, et fait générer au jeu une structure rangée dans un mod.

Pour prendre en charge une nouvelle version : onglet **Actions**, « Ajouter une version de Minecraft », puis son numéro.

## Sources

Les listes de blocs viennent des paquets [minecraft-data](https://github.com/PrismarineJS/minecraft-data) et [minecraft-assets](https://github.com/PrismarineJS/minecraft-assets) de PrismarineJS (licence MIT). Le dépôt ne contient que des couleurs moyennes ; pour les images de contrôle, le moteur télécharge modèles et textures du jeu sur la machine qui l'exécute. Toutes les images de ce dépôt sont des rendus de ses propres builds. Projet non officiel, sans lien avec Mojang ni Microsoft.
