"""Gammes calculées : une suite de blocs qui suit un dégradé de couleurs. Remplace le tâtonnement dans les listes de blocs."""
from functools import lru_cache

import numpy as np

from .couleurs import table

# blocs trop reconnaissables, utilitaires, soumis à la gravité ou qui changent tout seuls : jamais choisis automatiquement
_EVITE = ("ore", "command", "structure", "jigsaw", "shulker", "powder", "sand", "gravel", "glass", "ice", "leaves", "infested", "bookshelf", "tnt", "table",
          "furnace", "dispenser", "dropper", "observer", "piston", "sponge", "pumpkin", "melon", "slime", "spawner", "vault", "bee", "loom", "barrel", "smoker",
          "target", "lodestone", "anchor", "jukebox", "note", "crafter", "lamp", "bulb", "sculk", "suspicious", "glazed", "glow", "froglight", "lantern",
          "magma", "crying", "amethyst_block", "bedrock", "reinforced", "farmland", "path", "grass", "mycelium", "podzol", "nylium", "dried_ghast", "hay",
          "redstone", "lapis", "emerald", "diamond", "chiseled", "cut_copper", "copper_block", "exposed", "weathered", "waxed", "grate", "log", "stem", "netherite",
          "composter", "cauldron", "cartography", "fletching", "smithing", "beacon", "respawn", "hyphae", "rooted", "budding", "test_", "creaking", "resin", "coal", "gateway", "portal", "raw_iron", "honey_block", "end_portal",
          "dead_", "coral", "creaking_heart")


def oklab(rvb):
    c = np.asarray(rvb, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    m = c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]])
    return np.cbrt(m) @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])


@lru_cache(None)
def _choix(version_mc, plus, sans):
    from .finition import est_plein
    from .versions import version
    noms = [n for n in version(version_mc).blocs if n != "light" and n in table() and (n in plus or (est_plein(n) and not any(e in n for e in _EVITE + sans)))]
    return noms, oklab([table()[n][1] for n in noms])


def _rvb(c):
    if isinstance(c, str) and c.startswith("#"):
        return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return table()[c][1] if isinstance(c, str) else c


def gamme(couleurs, n=7, version_mc="1.21", plus=(), sans=(), tolerance=.09):
    """n blocs du premier au dernier point de couleur. couleurs : "#rrggbb" ou noms de blocs, au moins deux.
    plus : blocs autorisés malgré tout ; sans : morceaux de noms à écarter. Un pas trop loin de toute couleur disponible est sauté."""
    noms, lab = _choix(version_mc, tuple(plus), tuple(sans))
    p = oklab([_rvb(c) for c in couleurs])
    t = np.linspace(0, len(p) - 1, n)
    r = []
    for v in t:
        i = min(int(v), len(p) - 2)
        cible = p[i] + (p[i + 1] - p[i]) * (v - i)
        d = np.linalg.norm((lab - cible) * (1, 1.25, 1.25), axis=1)
        for k in np.argsort(d):
            if noms[k] not in r:
                break
        if d[k] < tolerance or not r:
            r.append(noms[k])
    return r
