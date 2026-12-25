# Texturer au niveau pro

Un build débutant mélange des blocs au hasard. Un build pro **peint avec la lumière** : chaque bloc est choisi pour sa valeur (clair ou sombre) à cet endroit précis.

## La méthode

1. **Construis en un seul bloc par matière** (`stone_bricks` pour la pierre, `deepslate_tiles` pour le toit). Les formes d'abord.
2. **Une gamme par matière** : 4 à 7 blocs de même teinte, du plus sombre au plus clair. Mêle des textures différentes (lisse, brique, bois, laine) si la couleur est voisine : c'est ce qui surprend de près sans se voir de loin.
3. **`nuancer(b, source, gamme, ...)`** remplace ce bloc par la gamme, sans toucher aux escaliers et aux dalles. Règle dans cet ordre :

| Réglage | Raison physique | Valeur utile |
|---|---|---|
| `relief` | arêtes éclairées, creux sombres | .5 à .9 |
| `hauteur` | pied humide et sale, haut délavé | .3 à .8 pour un mur ou une tour |
| `dessus` | le ciel éclaire les faces du dessus | .2 à .4 |
| `coulures` | la pluie tache sous les corniches et les fenêtres | .2 à .5 sur de la pierre |
| `bruit` | grandes taches, réparations | .3 à .5 |
| `grain` | hasard bloc par bloc | sous .4, sinon le mur bouillonne |

4. **Accents d'usure**, à la main : fissures aux angles, mousse au nord et près de l'eau, `lierre` sur un ou deux pans, tuiles remplacées par plaques. Les lianes (`vine`) poussent avec le temps : préviens la personne, ou propose `/gamerule doVinesSpread false`.
5. **Zones de repos** : un mur sur trois reste presque uni. Le détail se concentre sur l'entrée, les angles, la ligne de toit.

```python
from buildkit.patine import lierre, nuancer
nuancer(b, "stone_bricks", "pierre", hauteur=.5, relief=.7, coulures=.35)
nuancer(b, "deepslate_tiles", "ardoise", relief=.6, bruit=.5, echelle=6)
lierre(b, .2, 7)
```

`GAMMES` contient : pierre, pierre_brute, ardoise, claire, gres, enduit, bois_sombre, bois_chaud, laque, tuile, jade, cuivre, or, mousse. Compose la tienne avec `python -m buildkit blocs <motif>`, qui donne la couleur moyenne, ou laisse `gamme` (`buildkit.gammes`) suivre un dégradé relevé sur une image : `gamme(["#1a1030", "#8a2f9c", "#f4e6c8"], 8)`. Une gamme dont deux voisins sautent de teinte fait des confettis : retire le bloc fautif.

Roche : la strate choisit la famille, le relief choisit la valeur (voir `colorer` dans `exemples/canyon.py`). Peau : `Echine.peau` fait des écailles sombres à la racine et claires à la pointe.

## Juger

- Regarde la vue **joueur** et au moins un gros plan (`plans` dans `EXPORT`). La planche seule cache le bruit.
- De loin, la forme doit se lire comme s'il n'y avait qu'un bloc par matière. Sinon la gamme est trop large.
- De près, aucun carré de 5 × 5 blocs identiques sur une surface travaillée, sauf zone de repos voulue.
- La vue `couchant` ou `nuit` montre si l'éclairage raconte quelque chose.
