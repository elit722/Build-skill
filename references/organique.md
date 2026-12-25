# Organique : créatures et territoires

## Créatures, monstres, statues

- **Ligne de force** d'abord : une seule courbe de la queue à la tête (`tube` à rayon variable). Une pose droite est une pose morte. Dans `dragon_oriental.py`, tout le corps tient sur une `Echine`, et chaque détail se place le long d'elle.
- Ajoute les masses par `union(..., k=3 à 6)` : poitrail, hanches, épaules. Un `k` trop grand fait de la pâte à modeler, trop petit fait des saucisses.
- Respecte l'anatomie : hanche, genou, talon, pied. Pour un monstre, pars d'un animal réel et exagère **un** trait.
- La **tête** porte l'identité. Si l'œil fait moins de 2 blocs, agrandis tout. Crâne, museau, joues, mâchoire séparée, arcade au-dessus de l'œil, œil lumineux ou très contrasté.
- Construis un côté, puis `.miroir("x")`. Casse ensuite la symétrie par la pose (cou tourné, queue, patte levée), sauf statue officielle.
- Valeurs : ventre clair, dos sombre, extrémités contrastées. `ventre_dos` suit la normale, pas les couches horizontales.
- Ailes : armature visible (`tube`), `voile` d'un bloc entre deux doigts, dégradé vers le bord.
- Écailles : `Echine.peau` les pose en quinconce, sombres à la racine, claires à la pointe, avec des plaques sur le ventre. Leur taille suit celle du build : 3 à 5 blocs pour un corps de 10 de large.
- Crinière, crête, flammes : des dizaines de `meche` de longueurs différentes, couchées dans le sens du mouvement. Dégradé de la racine à la pointe.
- Pattes : `patte(hanche, coude, cheville, pied)` donne chair et griffes ; tends-en une, plie l'autre.
- Socle ou sol : une créature posée sur un rocher à sa taille gagne en échelle.

Avant de sculpter, regarde ce qui existe : `python -m buildkit familles` liste arbres, champignons, coraux, roches, fossiles, statues et créatures prêts à varier. Pour une famille nouvelle, voir `assets-et-prefabs.md`.

## Terrain et biomes

Pour une **carte**, des **morceaux de carte** ou un biome complet, passe par `buildkit.biome` et suis `assets-et-prefabs.md`. Les conseils ci-dessous valent pour tout terrain.

- Commence par la **géologie** : qui a creusé, soulevé, érodé ? Crêtes, ravins, éboulis au pied. `relief` puis `eroder` ; un bruit seul donne des collines molles.
- **La pente décide du bloc** (`par_pente`), l'altitude et l'exposition décident de la neige.
- **Relief en vrai volume** : une carte de hauteur ne fait ni surplomb, ni arche, ni grotte. Sculpte par `Forme` ou décale le profil couche par couche, comme `canyon.py` : strates dures en saillie, tendres en retrait.
- L'eau descend, creuse son lit, s'élargit. Ses berges changent de matériau.
- **Arbres sur mesure** : trois variantes et trois tailles par espèce, un géant comme repère. Laisse du vide entre les masses de feuillage.
- Végétation en **groupes** (`semer`), avec des clairières.
- Biome fantastique : change **une ou deux règles** (couleur, gravité, taille des plantes) et garde le reste crédible.
- Île flottante : dessus habitable, dessous en pointes irrégulières, masse décentrée, îles satellites à d'autres hauteurs, un lien visible entre elles (pont, racine, cascade).
- Un **point d'intérêt** visible de loin et un élément à l'échelle du joueur : sans lui, la taille ne se lit pas.
- Bord du build : fais retomber le relief (`bord`) ou coupe net exprès. Annonce la hauteur du raccord.
