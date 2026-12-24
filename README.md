# Build-skill

Un skill pour que Claude construise des builds Minecraft Java et livre un schematic **testé dans un vrai serveur**, de la 1.12.2 aux versions récentes (1.21 par défaut).

| Dragon | Archipel flottant |
|---|---|
| ![Dragon](apercus/dragon.jpg) | ![Île](apercus/ile.jpg) |
| **Cathédrale gothique** | **Tour en ruine, structure de mod** |
| ![Cathédrale](apercus/cathedrale.jpg) | ![Tour](apercus/tour_ruinee.jpg) |

## Utiliser

Demandez un build à Claude avec le skill `build-minecraft` : une statue, un biome, un château, une structure pour un mod. Vous recevez le fichier (`.schem`, `.schematic`, `.litematic` ou `.nbt`), des images de contrôle et le résultat des tests.

À la main :

```bash
pip install -r requirements.txt
python -m buildkit fabriquer exemples/dragon.py     # fichiers, contrôles et images dans sortie/
```

## Contenu

- `SKILL.md` : la méthode et les règles de build, lues par Claude
- `references/` : moteur, organique, bâtiments et styles, versions, tests
- `buildkit/` : le moteur Python
- `exemples/` : quatre builds complets ; `builds/` : les vôtres
- `.github/workflows/` : essais en jeu, et ajout d'une nouvelle version de Minecraft

## Tests

À chaque changement du moteur, un banc d'essai et les exemples sont posés dans des serveurs Minecraft officiels, puis relus bloc par bloc. Quand seul un build change, seul ce build est essayé.

Pour prendre en charge une nouvelle version : onglet **Actions**, « Ajouter une version de Minecraft », puis son numéro.

## Sources

Les listes de blocs viennent des paquets [minecraft-data](https://github.com/PrismarineJS/minecraft-data) et [minecraft-assets](https://github.com/PrismarineJS/minecraft-assets) de PrismarineJS (licence MIT). Le dépôt ne contient que des couleurs moyennes, aucune texture du jeu. Projet non officiel, sans lien avec Mojang ni Microsoft.
