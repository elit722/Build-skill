# Bâtiments et mégastructures

- Pars du **plan** : axe, travées, cour, circulation. La façade en découle. Travées impaires pour une porte au centre.
- Trois parties en hauteur : **base** lourde et sombre, **corps** rythmé, **couronnement** qui déborde.
- Le **toit** fait la moitié de l'effet : débord d'un ou deux blocs, faîtage marqué, pente propre au style, lucarnes ou cheminées pour casser la ligne.
- Fenêtres en retrait, avec encadrement, appui et linteau. Prépare un **répertoire de 4 à 6 travées** (fenêtre, volets, croisillons, balcon, plein) et tire dedans avec une graine : voir `auberge.py` et `tour_cyberpunk.py`.
- **Compose des volumes** : corps principal, aile, tour, appentis. Un seul rectangle, même bien décoré, reste débutant.
- Fais varier l'épaisseur : encorbellement, bow-window, porche, contrefort, marquise. Vise 4 plans de profondeur sur la façade d'entrée.
- Le bâtiment touche le sol : soubassement, marches, herbes au pied, chemin usé, objets de la vie courante (`buildkit.decor`).
- Structure visible : contreforts, colonnes, pans de bois, poutres. Elle donne le rythme et la profondeur.
- Choisis des matières qui ont escaliers, dalles et murets pour les modénatures.
- **Contraste** : murs clairs et toit sombre, ou l'inverse. Un bâtiment d'une seule valeur est illisible, même très détaillé.
- Au-delà de 150 blocs de côté, suis aussi `megabuild.md`.
- Mégastructure : garde des **repères humains** (portes, garde-corps, lampes). Répète des modules de 3 tailles différentes.
- Ville : hauteurs, alignements et toits variés, palette commune, un monument par quartier. Construis 5 ou 6 maisons paramétrées, puis `b.coller(..., tour=, miroir=)`.
- Intérieur : chaque pièce a une fonction, une lumière et un passage dégagé de 2 blocs. Vérifie avec `coupe`.
- Ruine : un effondrement a une direction. Une entaille oblique, les gravats dessous, la végétation du côté humide.
- Structure de mod : fondations de 5 à 12 blocs sous zéro pour les pentes, porche au niveau 0, butin par `LootTable`.

## Repères par style

| Style | Ce qui le définit | Palette de départ |
|---|---|---|
| Roman | murs épais, arcs en plein cintre, petites ouvertures | pierre, andésite, tuf |
| Gothique | verticalité, arcs brisés, arcs-boutants, pinacles, rosace | pierre taillée, calcite, ardoise des abîmes |
| Renaissance | façades réglées, pilastres, corniches, dômes | grès lisse, terre cuite, calcite |
| Baroque et rococo | courbes, avant-corps, dômes, dorures | quartz, grès, cuivre oxydé, or en accent |
| Néoclassique | portique, fronton, symétrie stricte | quartz, calcite, diorite polie |
| Haussmannien et Second Empire | balcons filants, toit mansardé, travées régulières | grès lisse, ardoise des abîmes, barreaux de fer |
| Victorien | tourelles, bow-windows, frises en bois | briques, planches colorées, ardoise |
| Médiéval à colombages | pans de bois, encorbellement, toits raides | chêne noir, blanc cassé, pierre moussue |
| Nordique | toits très pentus, bois sombre, têtes sculptées | épicéa, chêne noir, pierre |
| Égyptien | pylônes en talus, colonnes, axe processionnel | grès, terre cuite, bleu et or en accent |
| Grec et romain | colonnades, frontons, arches, coupoles | quartz, calcite, terre cuite |
| Mésoaméricain | pyramide à degrés, escalier axial, frises | pierre moussue, tuf, rouge en accent |
| Islamique et mauresque | iwan, coupoles, minarets, motifs géométriques | grès, terre cuite émaillée, prismarine |
| Persan et moghol | grand arc central, bassin, jardins symétriques | quartz, turquoise, grès rouge |
| Indien et khmer | tours étagées, galeries, sculpture dense | grès, tuf, pierre moussue |
| Chinois | toits relevés, consoles, cours successives | bois rouge, tuiles vertes ou jaunes, pierre |
| Japonais | débords profonds, structure en bois, socle de pierre | cerisier, chêne noir, ardoise |
| Russe orthodoxe | bulbes colorés, étages de kokochniks | briques, quartz, couleurs vives |
| Art nouveau | lignes végétales, ferronnerie courbe | calcite, cuivre oxydé, verre teinté |
| Art déco | retraits successifs, lignes verticales, couronne | béton clair, or, basalte |
| Brutaliste | masses de béton, répétition, porte-à-faux | bétons gris, andésite, pierre lisse |
| Moderne | volumes blancs, grandes baies, toits plats | béton blanc, verre, bois |
| Industriel et steampunk | tuyaux, cheminées, rivets, engrenages | cuivre à tous les stades, briques, fer |
| Futuriste et cyberpunk | strates verticales, passerelles, néons | béton sombre, verre teinté, blocs lumineux |
| Fantasy elfique | courbes végétales, flèches fines, arbres habités | calcite, bouleau, cuivre oxydé |
| Fantasy naine | géométrie massive, salles taillées dans la roche | ardoise des abîmes, basalte, or |
| Fantasy sombre | pointes, asymétrie, ruine | pierre noire, basalte, rouge en accent |
| Post-apocalyptique | structure éventrée, végétation qui reprend | béton usé, fer, mousse |

Le tableau est un point de départ : les images fournies passent avant lui. Un style absent se construit de la même façon : trois traits de forme, une palette, un détail signature.
