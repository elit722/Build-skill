# Mégabuilds

Un mégabuild dépasse 150 blocs de côté : cité, citadelle, cathédrale, arbre-monde, vaisseau. Le modèle à lire est `exemples/citadelle.py` : 281 × 235 × 197, 2,7 millions de blocs, une cathédrale, une ville de deux rangs de maisons, une enceinte, un pont, une rivière, une forêt. Il se construit en cinq secondes.

## Ce qui fait la différence

Un grand bâtiment simple reste simple. Ce qui impressionne, c'est la **densité à toutes les distances** :

| Distance | Ce que l'œil doit trouver | Dans la citadelle |
|---|---|---|
| 200 blocs | une silhouette unique, un sommet, un contrepoids | flèche de croisée, deux tours, éperon rocheux |
| 80 blocs | des masses hiérarchisées, un rythme | enceinte, contreforts, toits de la ville |
| 30 blocs | des modules différents, des objets | travées, tours de trois sortes, colosses, bannières |
| 5 blocs | moulures, matière, vie | remplages, crochets, étals, charrettes, lierre |

Trois règles de plus :

- **Un site avant un bâtiment.** Relief, eau, chemin d'accès, versant sauvage. Le terrain vient du moteur de biomes, avec ses propres arbres et ses rochers.
- **Des répertoires, jamais des copies.** Tout ce qui se répète plus de quatre fois existe en trois versions au moins : maisons, tours, travées, arbres, toits.
- **Du vide.** Place, parvis, rivière, pré : la densité ne se lit qu'à côté d'un espace calme.

## Ordre de travail

1. **Plan au sol** sur une grille : axes, niveaux (`y` de chaque terrasse), emprises, chemin du visiteur. Note les cotes en constantes en tête du script.
2. **Relief** : une fonction `relief(X, Z)` renvoie la hauteur. Les terrasses sont plates sous les bâtiments, le reste suit le bruit. `poser_terrain(b, relief(X, Z), SITE)`.
3. **Masses** : boîtes et cônes provisoires à la bonne place. Regarde la silhouette de loin et à hauteur d'œil. C'est le moment de tout déplacer.
4. **Kit de modules** : chaque module est un petit `Build` tourné vers le sud, testé seul, puis répété.
5. **Assemblage** : `b.coller(module, x, y, z, tour)`, `coller_angle` pour un angle quelconque, `enrouler` autour d'une tour ou d'un chevet.
6. **Patine d'ensemble** : la pierre se pose en blocs provisoires, `peindre` les remplace par une gamme sombre et humide en bas, claire en haut. Les nappes de couleur traversent les modules et effacent la répétition.
7. **Vie** : place de marché, étals, barques, guirlandes, bannières, jardins, ruines sur le versant. Utilise `buildkit.decor` et les assets.
8. **Forêt et plantes** : `semer_assets` partout où rien n'est bâti.

## Kit gothique

`from buildkit.gothique import ...` : `travee`, `contrefort` (à arcs-boutants), `rosace`, `portail`, `facade`, `tour_carree`, `fleche`, `toiture`, `pinacle`, `rempart`, `maison`, `banniere`, `peindre`. Les paramètres changent l'échelle, le nombre de baies et la graine.

```python
haute, basse = travee(11, 44, 3, 26, 34, False), [travee(11, 22, 2.6, 8, 14, graine=g) for g in range(3)]
for s, t in ((1, 0), (-1, 2)):                              # côté sud, puis nord tourné d'un demi-tour
    for i, x in enumerate(range(-44, 55, 11)):
        b.coller(haute, x, 0, 9 * s, t)
        b.coller(basse[i % 3], x, 0, 19 * s, t)
        b.coller(contrefort(27, 6, 3, 10, 40, 15), x + 5, 0, 19 * s, t)
enrouler(b, rempart(9, 32, 4), 60, 0, 0, 7)                  # une tour ronde
b.coller(maison(9, 11, 2, graine=4, couverture="ardoise"), 0, 0, 40)
```

**Autre style** : écris ton propre kit sur le même modèle, six à dix modules. Pour une cité asiatique : travée à claustras, angle de toit relevé, porte monumentale, pont couvert, mur de clôture, pavillon. Pour une mégastructure de science-fiction : panneau, baie, conduite, passerelle, antenne, quai. Pars de `chateau_japonais.py` et de `tour_cyberpunk.py`.

## Assets dans un grand décor

`asset(...)` donne des bâtis prêts à poser : colosses, ruines, temples, moulins, fontaines, tours. `mode="vide"` évite d'abîmer ce qui existe.

```python
b.coller(asset("gardien", 40, "mousse", 5, ruine=0., socle=False), -83, 0, 26, 1, mode="vide")
```

## Vérifier un très grand build

- `EXPORT["plans"]` : une vue d'ensemble sans cadrage (il est automatique), puis cinq ou six vues à hauteur d'œil avec `oeil` et `cible`. Les défauts sont là : porte bouchée, arbre dans un mur, toit ouvert.
- `mur_max` se règle à la taille des modules. La tranche du terrain compte comme un mur.
- Garde le script sous dix secondes : modules préparés une fois, `b.cellules` avec des tableaux plutôt que `b.poser` en triple boucle.
- L'essai en jeu pose 2,7 millions de blocs en une minute environ. Rien à changer dans le workflow.
- Livre en `.schem`. À coller avec l'air (`//paste` sans `-a`) si le build apporte son terrain. Conseille d'augmenter la limite de blocs avec `//limit` ou d'utiliser FastAsyncWorldEdit.
