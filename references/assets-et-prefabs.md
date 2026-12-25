# Assets, préfabs et cartes de biome

Sommaire : [choisir](#choisir) · [assets](#assets) · [thèmes](#thèmes-et-styles) · [nouvelle famille](#nouvelle-famille) · [biomes](#biomes) · [préfabs et cartes](#préfabs-et-cartes) · [juger](#juger) · [poser en jeu](#poser-en-jeu)

## Choisir

| Demande | Commande |
|---|---|
| Un arbre, un corail, une ruine, une statue | `python -m buildkit asset <famille> <hauteur> --theme <thème> --nombre 3` |
| Un pack à poser au pinceau, par catégorie | `python -m buildkit pack arbres temples --nombre 3` |
| Des morceaux de carte qui s'assemblent | `python -m buildkit prefab <biome> [reliefs] --batis 1` |
| Une carte d'un seul tenant | `python -m buildkit carte <biome> 240 240 --graine 5` |
| Ce qui existe déjà | `python -m buildkit familles` |

Options communes : `--sortie`, `--versions 1.21,1.16.5`, `--formats schem,litematic,nbt`, `--sans-rendu`. Chaque fichier est contrôlé puis relu ; la commande finit par `aucune erreur` ou par la liste des erreurs.

Ces générateurs donnent un bon départ en quelques secondes. Une demande précise mérite plus : une famille, un thème ou un biome **faits pour elle**, dans `builds/<nom>.py`.

## Assets

48 familles en 12 catégories : arbres, champignons, cristaux et coraux, roches, plantes et fossiles, ruines et portails, temples, statues, créatures et îles du ciel, maisons, maisons abandonnées, camps orques et arènes.

```python
from buildkit.assets import asset, presentoir
b = asset("banian", 48, "feerie", graine=3)                  # pied en (0, 0, 0), racines sous le sol
t = asset("tour_ruinee", 40, "sculk", graine=2, ruine=.6)    # familles bâties : ruine de 0 (neuf) à 1
v = presentoir([b, t], "essai")                              # alignés sur l'herbe, pour comparer
```

- `familles` indique la plage de hauteurs où chaque famille est belle. En dessous, les détails n'ont plus la place.
- Dans un pack, fais varier **la taille, la pose et le thème**. Trois tailles, trois graines, deux ou trois thèmes par famille suffisent.
- Regarde toujours la vue `_catalogue` : deux assets presque jumeaux, on en change un.

## Thèmes et styles

Un **thème** (foret, automne, cerisier, feerie, crepuscule, braise, fauve, prisme, ambre, savane, abysse) donne une gamme de blocs à chaque rôle : `bois feuille lueur fil chapeau taches lamelle pied verre coeur corail pointe roche veine mousse os petale herbe`. Un **style** (mousse, gres, badlands, givre, sculk, pale, cramoisi, difforme, marbre, prismarine, end, basalte, cuivre) y ajoute les matières bâties. Tout nom marche avec toute famille.

Thème tiré d'une image de la personne : relève 4 ou 5 couleurs du sombre au clair, et laisse `gamme` trouver les blocs.

```python
from buildkit.assets import THEMES, asset
from buildkit.gammes import gamme
th = {**THEMES["crepuscule"], "corail": gamme(["#16123a", "#4a1d8c", "#b0308c", "#f4e6c8"], 9), "pointe": ["ochre_froglight", "bone_block"]}
b = asset("corail_main", 70, th, graine=1)
```

Un dégradé va du **sombre en bas au lumineux au bout**. La lumière reste rare : un bloc lumineux sur cinquante, sauf là où l'œil doit aller.

## Nouvelle famille

**Forme naturelle** : une `Toile` trace des milliers de branches et de masses, puis se peint. Chaque trait garde un paramètre `t`, de 0 à la base à 1 au bout, qui sert au dégradé.

```python
from buildkit.assets import famille, _dir
from buildkit.toile import Toile

@famille(.45, bas=5)                       # demi-emprise en part de la hauteur, profondeur des racines
def algue_geante(b, H, th, rng, g):
    """Algue à trois rubans torsadés."""
    T = Toile(b)
    for i in range(3):
        d = _dir(2.1 * i + rng.uniform(-.3, .3)) * H * .16
        T.trait([(0, -3, 0), d + (0, H * .35, 0), d * .3 + (0, H * .7, 0), d * 1.4 + (0, H, 0)], [2.6, 2.2, 1.6, .7], k=1)
    T.deformer(.8, 5, g)                   # bosses ; etire=3 donne des cannelures
    T.effilocher(.6, g)                    # bord déchiqueté
    T.peindre(th["corail"], lambda c: c.t + .3 * c.bruit(6), graine=g)
```

`T.masses` et `T.houppe` font les feuillages, `T.forme(f)` accepte une distance écrite à la main, `fils(...)` suspend lianes et lumières. Modèles à lire dans `buildkit/assets.py` : `banian`, `corail_main`, `aiguille`.

**Forme bâtie** : on pose des blocs provisoires, puis `habiller` met les gammes du style. Le même code donne ainsi treize temples différents.

```python
from buildkit.chantier import MUR, TAILLE, Chantier, colonne, habiller, ruiner

c = Chantier(b)                                          # c.x c.y c.z, c.r rayon, c.a angle, c.o8 distance octogonale
y = c.gradins(c.r, 18, 4)                                # emmarchement rond, renvoie le niveau du sol
c.poser((c.r <= 11) & (c.r > 9) & c.entre(y, y + 12), MUR)
c.corniche(c.r, 11, y + 12)
ruiner(b, .4, graine=g); habiller(b, s, g)
```

Provisoires : `MUR TAILLE TOIT ACCENT RUNE LUEUR VERRE ENDUIT`, chêne pour le bois, laine blanche ou rouge pour la toile. Les importer de `buildkit.chantier`. Modèles : `temple_rond` (`assets_batis.py`), `gardien` (`statues.py`), `chaumiere` (`lieux.py`).

## Biomes

Quatre biomes : `foret_geante` (conifères et champignons géants), `recif_onirique` (coraux, lames de verre, sol noir et or), `hautes_terres` (falaises fauves, rochers à lave, arbres morts), `jungle_abyssale` (canopées sarcelle et violettes, fils lumineux). Six reliefs : `plaine colline crete gouffre lac pitons`.

Pour un biome tiré d'images, réponds à ces questions dans l'ordre, puis remplis un `Biome` :

1. **Relief** : pente dominante, hauteur des falaises, colonnes ou parois lisses. `amplitude`, `pente`, `colonnes`, `etire`.
2. **Falaise** : 6 à 9 blocs, dont deux ou trois d'une autre famille de couleur. Ils forment de grandes **taches**, jamais un mélange bloc par bloc.
3. **Dessus** : 4 à 6 blocs ; répéter le principal pour agrandir sa part.
4. **Géants** : 1 à 3 pour 100 × 100 blocs. Ils font la silhouette. Deux familles au plus.
5. **Étages** : moyens (3 à 6), petits (10 à 20), au ras du sol (20 à 40), puis `semis` de plantes. Un biome paraît vide quand un étage manque.
6. **Lumière** : `grains`, `lianes`, cœurs des cristaux. Rare et répartie.
7. **Lieux** : une ruine ou une statue tous les 100 blocs environ (`batis`), dans un style qui répond à la roche.

```python
from buildkit.biome import Biome, carte, prefab
MARAIS = Biome(falaise=["mud_bricks", "packed_mud", "deepslate", "tuff", "mossy_cobblestone", "rooted_dirt"], dessus=["moss_block", "mud", "podzol", "moss_block"],
               assets=[("saule", (24, 38), "foret", 2.5, 1.6), ("champignon_cloche", (8, 16), "abysse", 9, 2.), ("fougere", (5, 9), "foret", 30, 2.5)],
               semis=[("short_grass", .2, None), ("fern", .1, None)], grains=[("verdant_froglight", .003)], amplitude=16, eau=-3.)
b = prefab(MARAIS, "lac", taille=80, graine=2)
```

Une entrée d'`assets` : `(famille, (h_min, h_max), thème, nombre pour 100 × 100, pente maximale)`. Pente maximale : 2 pour un arbre, 9 pour un rocher.

## Préfabs et cartes

- Toutes les tuiles d'une même taille ont **le même bord** sur leurs quatre côtés : elles se posent côte à côte, dans n'importe quel ordre et quel sens, même entre biomes différents. La hauteur 0 est la surface du bord.
- Varie les reliefs : une crête ou un gouffre pour trois tuiles calmes. Tourne-les pour casser la répétition.
- `--batis 1` ajoute une ruine ou une statue sur une terrasse raccordée au terrain. Garde aussi des tuiles sans rien : un lieu se remarque s'il est entouré de vide.
- `mosaique(tuiles, 3, tours=[0, 1, 3, ...])` assemble en Python ; `carte(...)` évite tout raccord et donne de plus grands mouvements de terrain. Aucun arbre n'y est coupé au bord ; `coupe=True` les laisse aller jusqu'au bord, pour prolonger un terrain existant.
- Une carte de 240 × 240 fait 2 à 4 millions de blocs et se calcule en quelques secondes. Au-delà de 400, découpe : l'image de contrôle devient lente et WorldEdit aussi.

## Juger

Une vue aérienne flatte tout. Regarde **à hauteur d'œil** :

```python
from buildkit.biome import belvedere
from buildkit.rendu import Scene
S = Scene(b, socle="fond")
for k in range(3):
    oeil, cible = belvedere(b, 200, k)     # un point dégagé et bien entouré
    S.vue(oeil=oeil, cible=cible, ouverture=62, ambiance="couchant", brume=.0015).save(f"vue_{k}.jpg")
```

- Trois plans : quelque chose de très proche, un sujet, un lointain dans la brume.
- Les géants se détachent sur le ciel. S'ils se touchent, baisse leur nombre.
- Aucune zone de plus de 12 blocs sans changement de matière, de hauteur ou de plante.
- Compare avec l'image de la personne, côte à côte : proportions, part de chaque couleur, densité, lumière. Nomme l'écart, corrige la recette, pas le fichier.

## Poser en jeu

| Fichier | Collage WorldEdit |
|---|---|
| Asset | `//paste -a`, à l'endroit du pied ; les racines descendent sous le sol, tourner avec `//rotate 90` |
| Assets au pinceau | `//schembrush` (extension) ou un outil équivalent, avec tout le dossier d'une catégorie |
| Tuile ou carte | `//paste` **sans** `-a` : l'air du fichier dégage le terrain. Se placer à la hauteur voulue pour la surface ; pour des tuiles de 80, avancer de 80 blocs exactement entre deux collages |
| Tuile tournée | Elle se décale d'un bloc. Après `//rotate 90`, se placer un bloc plus à l'ouest ; après 180, un bloc à l'ouest et un au nord ; après 270, un bloc au nord |

Les catalogues servent à choisir en jeu, dans un monde plat.
