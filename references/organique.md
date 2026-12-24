# Organique : créatures et territoires

## Créatures, monstres, statues

- **Ligne de force** d'abord : une seule courbe de la queue à la tête (`tube` à rayon variable). Une pose droite est une pose morte. Dans `dragon.py`, tout le corps tient sur cette courbe.
- Ajoute les masses par `union(..., k=3 à 6)` : poitrail, hanches, épaules. Un `k` trop grand fait de la pâte à modeler, trop petit fait des saucisses.
- Respecte l'anatomie : hanche, genou, talon, pied. Pour un monstre, pars d'un animal réel et exagère **un** trait.
- La **tête** porte l'identité. Si l'œil fait moins de 2 blocs, agrandis tout. Crâne, museau, joues, mâchoire séparée, arcade au-dessus de l'œil, œil lumineux ou très contrasté.
- Construis un côté, puis `.miroir("x")`. Casse ensuite la symétrie par la pose (cou tourné, queue, patte levée), sauf statue officielle.
- Valeurs : ventre clair, dos sombre, extrémités contrastées. `ventre_dos` suit la normale, pas les couches horizontales.
- Ailes : armature visible (`tube`), `voile` d'un bloc entre deux doigts, dégradé vers le bord.
- Écailles, crête, poils : quelques rangées lisibles aux bons endroits, pas partout.
- Socle ou sol : une créature posée sur un rocher à sa taille gagne en échelle.

## Terrain et biomes

- Commence par la **géologie** : qui a creusé, soulevé, érodé ? Crêtes, ravins, éboulis au pied. `relief` puis `eroder` ; un bruit seul donne des collines molles.
- **La pente décide du bloc** (`par_pente`), l'altitude et l'exposition décident de la neige.
- L'eau descend, creuse son lit, s'élargit. Ses berges changent de matériau.
- **Arbres sur mesure** : trois variantes et trois tailles par espèce, un géant comme repère. Laisse du vide entre les masses de feuillage.
- Végétation en **groupes** (`semer`), avec des clairières.
- Biome fantastique : change **une ou deux règles** (couleur, gravité, taille des plantes) et garde le reste crédible.
- Île flottante : dessus habitable, dessous en pointes irrégulières, masse décentrée, îles satellites à d'autres hauteurs, un lien visible entre elles (pont, racine, cascade).
- Un **point d'intérêt** visible de loin et un élément à l'échelle du joueur : sans lui, la taille ne se lit pas.
- Bord du build : fais retomber le relief (`bord`) ou coupe net exprès. Annonce la hauteur du raccord.
