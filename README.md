# Build-skill

Un skill pour que Claude construise des builds Minecraft Java et livre un schematic **testé dans un vrai serveur**, de la 1.12.2 aux versions récentes (1.21 par défaut).

| Dragon oriental | Auberge à colombages, aussi en structure de mod |
|---|---|
| ![Dragon oriental](apercus/dragon_oriental.jpg) | ![Auberge](apercus/auberge.jpg) |
| **Château japonais** | **Dirigeable steampunk** |
| ![Château japonais](apercus/chateau_japonais.jpg) | ![Dirigeable](apercus/dirigeable.jpg) |
| **Tour cyberpunk** | **Canyon** |
| ![Tour cyberpunk](apercus/tour_cyberpunk.jpg) | ![Canyon](apercus/canyon.jpg) |

## Utiliser

Demandez un build à Claude avec le skill `build-minecraft` : une statue, un biome, un château, une structure pour un mod. Vous recevez le fichier (`.schem`, `.schematic`, `.litematic` ou `.nbt`), des images de contrôle et le résultat des tests.

À la main :

```bash
pip install -r requirements.txt
python -m buildkit fabriquer exemples/auberge.py     # fichiers, contrôles et images dans sortie/
```

## Contenu

- `SKILL.md` : la méthode et les règles de build, lues par Claude
- `references/` : moteur, organique, bâtiments et styles, texturing, versions, tests
- `buildkit/` : le moteur Python
- `exemples/` : six builds complets ; `builds/` : les vôtres
- `.github/workflows/` : essais en jeu, et ajout d'une nouvelle version de Minecraft

## Tests

À chaque changement du moteur, un banc d'essai et les exemples sont posés dans des serveurs Minecraft officiels, puis relus bloc par bloc. Quand seul un build change, seul ce build est essayé.

Pour prendre en charge une nouvelle version : onglet **Actions**, « Ajouter une version de Minecraft », puis son numéro.

## Sources

Les listes de blocs viennent des paquets [minecraft-data](https://github.com/PrismarineJS/minecraft-data) et [minecraft-assets](https://github.com/PrismarineJS/minecraft-assets) de PrismarineJS (licence MIT). Le dépôt ne contient que des couleurs moyennes ; pour les images de contrôle, le moteur télécharge modèles et textures du jeu sur la machine qui l'exécute. Projet non officiel, sans lien avec Mojang ni Microsoft.
