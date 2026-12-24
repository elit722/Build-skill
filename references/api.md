# Le moteur `buildkit`

Sommaire : [script](#script) · [repère](#repère) · [Build](#build) · [formes](#formes-sdf) · [matières](#matières) · [architecture](#architecture) · [terrain et arbres](#terrain-et-arbres) · [finition](#finition) · [commandes](#commandes)

Le code est court et commenté : en cas de doute sur un paramètre, lis la fonction.

## Script

```python
from buildkit import Build, finir, melange, sphere

EXPORT = dict(versions=["1.21"], formats=("schem",), face=0)

def construire():
    b = Build("rocher", (-12, 12), (-2, 20), (-12, 12), graine=3)   # nom, bornes x, y, z incluses
    b.sculpter(sphere((0, 6, 0), 9).bruiter(3, 8), melange({"stone": 3, "andesite": 1}))
    return finir(b)
```

`EXPORT` :

| Clé | Sens |
|---|---|
| `versions` | versions à exporter et à essayer en jeu |
| `formats` | `schem`, `litematic`, `nbt` (en 1.12.2, `schem` devient `.schematic`) |
| `face` | azimut de la façade : 0 sud, 90 est, 180 nord, 270 ouest |
| `flottant` | `True` si des parties sont censées être en l'air |
| `enterre` | `True` si le build a un sous-sol ou s'appuie contre une pente : ajoute `<nom>_enterre.schem`, où l'air extérieur est marqué |
| `coupe` | `"x"` ou `"z"` : ajoute une vue de l'intérieur, tranché en 0 |
| `mur_max` | côté du plus grand mur nu accepté sans alerte (12) |
| `mod` | `dict(modid=..., biomes=[...], espacement=32, separation=12)` : ajoute le paquet de structure |

## Repère

x vers l'est, y vers le haut, z vers le sud. **y = 0 est le premier bloc au-dessus du sol** ; les fondations sont en y négatif. Le point (0, 0, 0) est le point de collage : place-le au centre de la base, ou devant l'entrée. Façade principale au sud, par convention.

Pour un escalier, `facing` est la direction vers laquelle on **monte**.

## Build

| Appel | Effet |
|---|---|
| `b.poser(x, y, z, etat, si_vide=False)` | un bloc |
| `b.boite((x0,y0,z0), (x1,y1,z1), mat, mode=)` | pavé, bornes incluses |
| `b.vide(a, b)` | creuse |
| `b.sculpter(forme, mat, mode=)` | remplit une forme |
| `b.repeindre(mat, noms=None)` | change la matière de la surface déjà posée |
| `b.masque("stone", ...)` | tableau de booléens |
| `b.hauteur(x, z)`, `b.lire(x, y, z)`, `b.nom_en(x, y, z)` | lecture |
| `b.coller(autre, x, y, z, tour=0..3, miroir="x")` | assemble des modules ; états tournés et reflétés |
| `b.symetriser("x")` | recopie x ≥ 0 sur x ≤ 0 |
| `b.entites_bloc[x, y, z] = {"id": "minecraft:chest", "LootTable": "..."}` | données d'un coffre |

`mode` : `remplacer`, `vide` (seulement dans l'air), `plein` (seulement sur un bloc). Un état s'écrit `"oak_stairs[facing=north,half=top]"` ; les propriétés absentes prennent la valeur par défaut. Les coins d'escaliers et les liaisons de murets sont calculés par `finir`.

Un bloc demandé hors des bornes est compté et devient une erreur au contrôle : agrandis les bornes.

## Formes (SDF)

`sphere(c, r)` · `ellipsoide(c, (rx, ry, rz))` · `boite(a, b, arrondi=0)` · `capsule(a, b, ra, rb)` · `tube(points, rayons, k=0)` · `cylindre(c, r, h, r2=None)` · `revolution(c, [(hauteur, rayon), ...])` · `tore(c, R, r, axe)` · `voile(courbe_a, courbe_b, epaisseur, ventre=0)` (aile, voile, feuille) · `courbe(points, n)` (points d'une courbe lisse)

Combinaisons : `a | b`, `a - b`, `a & b`, `union(a, b, ..., k=4)` ou `a.fondre(b, 4)` (raccord fondu), `a.creuser(b)`, `a.coque(2)`, `a.gonfler(1)`.
Transformations : `.deplacer(dx, dy, dz)`, `.tourner("y", 45, centre)`, `.miroir("x")` (ajoute le symétrique), `.bruiter(force, echelle, graine, crete=True)`.

`k` vaut environ la moitié du rayon des pièces à raccorder. Un rayon sous 0,5 laisse des trous.

## Matières

Une matière est un état, ou une fonction `ctx -> états`. Elles s'emboîtent.

| Fonction | Usage |
|---|---|
| `melange({bloc: poids}, echelle=6, grain=.25)` | taches cohérentes |
| `degrade([blocs], de, a, axe="y", flou=.35, bruit=0)` | dégradé ; `axe` peut être une fonction de `ctx` |
| `par_pente(plat, moyen, raide)` | la pente décide |
| `peau(surface, dessous, coeur)` | couches selon la profondeur |
| `bandes([blocs], [epaisseurs], ondulation=2)` | strates |
| `ventre_dos(ventre, flanc, dos)` | créatures |
| `si(condition, alors, sinon)` | `condition(ctx)` renvoie des booléens |
| `axe_buche("oak_log")` | oriente les bûches |

`ctx.x, ctx.y, ctx.z` : positions ; `ctx.nx, ny, nz` : normale (ny proche de 1 = dessus) ; `ctx.d` : profondeur, négative dedans.
Bruit : `from buildkit.bruit import fbm, blanc`.

## Architecture

`from buildkit.archi import ...`

`Mur(b, coin, face, largeur)` : repère d'une façade. `coin` est son extrémité **gauche vue de l'extérieur**, au pied ; `u` va vers la droite, `v` vers le haut, `d` vers l'extérieur. Les états acceptent `facing=ext|int|g|dr` et `axis=u|d`. `murs(...)` et `facades(...)` renvoient les quatre repères d'un rectangle.

- `m.poser(u, v, d, etat)`, `m.boite(u0, v0, d0, u1, v1, d1, mat)`
- `m.motif(u, v, d, ["AB", "CD"], {"A": ...})` : dessin en texte, espace = ne touche pas, point = air
- `m.travees(n, module)` : appelle `module(mur_de_travee, i)`, réparti symétriquement
- `m.arc(u, v, largeur, hauteur, d0, d1, forme, remplir, cadre)` ; formes : `plat plein brise surbaisse outrepasse accolade triangle`
- `m.fenetre(...)`, `m.corniche(v, mat, escalier)`, `m.rosace(u, v, rayon, verres, pierre, d)`, `m.pilier(...)`, `m.contrefort(...)`

`toit(b, x0, z0, x1, z1, y, mat, forme="croupe"|"x"|"z", pente, profil, escalier, dalle, debord, releve, pignon, faitage)` ; profils : `droit chinois bombe mansarde cloche`, ou une fonction. `dome(b, x, y, z, rayon, mat, forme="demi"|"bulbe"|"pointe"|"surbaisse", tambour)`, `tour(...)`, `fleche(..., cotes=4|8|0, galbe)`, `creneaux(...)`, `creneaux_ronds(...)`, `volee(...)` (escalier droit), `vis(...)` (colimaçon), `etage(...)`, `user(b, {bloc: [usés]}, taux, bas=0)` (usure plus forte au pied).

## Terrain et arbres

`from buildkit.terrain import ...`

```python
h = relief(b, base=2, amplitude=40, echelle=70, crete=.6) * bord(b, 20)   # carte de hauteur
h = eroder(h, 1.0)
h, eau = riviere(b, h, [(-40, -30), (0, 5), (45, 40)])
poser_relief(b, h, peau(par_pente("grass_block", "coarse_dirt", "stone"), "dirt", "stone"), eau=eau, lit="gravel")
for x, y, z in disperser(b, 20, 11):
    arbre(b, x, y, z, 16, 1.3, "oak_log", "oak_leaves", "rond", graine=x)
semer(b, {"short_grass": 5, "fern": 2, "poppy": .5}, .3)
```

`ile(b, centre, rayon, dessus, dessous, epaisseur)`, `rocher(...)`, `terrasses(h, marche)`, `pic(b, x, z, hauteur, rayon)`.
`arbre(..., forme="rond"|"etale"|"colonne"|"conifere"|"pleureur"|"mort")` ; les feuilles sont posées persistantes.

L'eau source doit être tenue de tous les côtés. Une cascade se pose en `water[level=8]` sous une première case `water[level=1]`.

## Finition

`adoucir(b, ["stone_bricks"])` ajoute dalles et escaliers dans les marches d'une forme courbe : utile sur les petites pièces vues de près. `finir(b, miettes=12)` se met une seule fois, à la fin : retire les miettes flottantes, corrige l'herbe couverte, calcule les raccords.

## Commandes

```bash
python -m buildkit fabriquer builds/x.py [--versions 1.21,1.16.5] [--formats schem,nbt] [--sans-rendu]
python -m buildkit blocs 'copper.*stairs' --version 1.21     # noms, couleur, propriétés
python -m buildkit versions
```

Pour regarder un point précis : `from buildkit.rendu import Scene` puis `Scene(b).vue(azimut=60, elevation=15, cible=(x, y, z), distance=30)`, en cellules depuis le coin bas du build.
