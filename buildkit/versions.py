"""Versions de Minecraft Java : numéro de données, liste des blocs, chemins, et conversion d'un état d'une version à l'autre."""
import gzip
import json
import math
import re
from functools import lru_cache
from pathlib import Path

from .couleurs import table as couleurs

DATA = Path(__file__).parent / "data"
DEFAUT = "1.21"

# même bloc, nom différent selon la version
RENOMMAGES = [("grass", "short_grass"), ("grass_path", "dirt_path"), ("chain", "iron_chain"), ("sign", "oak_sign"),
              ("wall_sign", "oak_wall_sign"), ("stone_slab", "smooth_stone_slab")]

# remplacements choisis à la main, avant le choix automatique par couleur
PREFERES = {
    "calcite": ["diorite", "polished_diorite", "quartz_block"], "tuff": ["andesite"], "polished_tuff": ["polished_andesite"],
    "tuff_bricks": ["polished_andesite", "stone_bricks"], "chiseled_tuff": ["chiseled_stone_bricks"],
    "deepslate": ["blackstone", "gray_concrete"], "cobbled_deepslate": ["blackstone", "gray_concrete"],
    "deepslate_bricks": ["polished_blackstone_bricks", "gray_concrete"], "deepslate_tiles": ["polished_blackstone_bricks", "gray_concrete"],
    "polished_deepslate": ["polished_blackstone", "gray_concrete"],
    "blackstone": ["coal_block"], "polished_blackstone": ["black_concrete"], "polished_blackstone_bricks": ["black_concrete"],
    "basalt": ["gray_concrete"], "polished_basalt": ["gray_concrete"], "smooth_basalt": ["gray_concrete"],
    "moss_block": ["green_wool"], "moss_carpet": ["green_carpet"], "mud": ["gray_terracotta", "soul_sand"],
    "packed_mud": ["terracotta"], "mud_bricks": ["terracotta"], "rooted_dirt": ["coarse_dirt"],
    "lantern": ["torch"], "soul_lantern": ["lantern", "torch"], "ochre_froglight": ["shroomlight", "glowstone"],
    "verdant_froglight": ["sea_lantern"], "pearlescent_froglight": ["sea_lantern"], "shroomlight": ["glowstone"],
    "chain": ["iron_bars"], "iron_chain": ["iron_bars"], "tinted_glass": ["black_stained_glass"], "barrel": ["bookshelf"],
    "candle": ["torch"], "amethyst_block": ["purple_concrete"], "azalea_leaves": ["oak_leaves"], "flowering_azalea_leaves": ["oak_leaves"],
    "cherry_leaves": ["pink_wool"], "pale_oak_leaves": ["birch_leaves"], "mangrove_leaves": ["oak_leaves"],
    "copper_block": ["orange_terracotta"], "oxidized_copper": ["warped_planks", "dark_prismarine"], "weathered_copper": ["dark_prismarine"],
    "oxidized_cut_copper": ["warped_planks", "dark_prismarine"], "campfire": ["netherrack"], "snow_block": ["snow_block"],
    "lightning_rod": ["end_rod"], "amethyst_cluster": ["end_rod"], "pointed_dripstone": ["cobblestone_wall"], "glow_lichen": ["vine"],
    "mangrove_roots": ["oak_log"], "pink_petals": ["pink_carpet"], "decorated_pot": ["flower_pot"],
    "warped_nylium": ["dark_prismarine"], "crimson_nylium": ["red_nether_bricks"],
    "short_grass": ["fern"], "azalea": ["oak_leaves"], "flowering_azalea": ["azalea", "oak_leaves"], "bush": ["fern"], "firefly_bush": ["fern"], "sweet_berry_bush": ["fern"],
    "cornflower": ["blue_orchid"], "lily_of_the_valley": ["azure_bluet"], "wither_rose": ["poppy"], "torchflower": ["orange_tulip"], "wildflowers": ["dandelion"],
    "closed_eyeblossom": ["azure_bluet"], "open_eyeblossom": ["orange_tulip"], "short_dry_grass": ["dead_bush"], "tall_dry_grass": ["dead_bush"],
    "powder_snow": ["snow_block"], "grindstone": ["chiseled_stone_bricks"], "lectern": ["bookshelf"],
}

# dernier recours, quand ni la main ni la couleur ne trouvent : les petits décors de surface disparaissent au lieu de bloquer l'export
SECOURS = [(r"candle_cake$", "cake"), (r"_candle$", "torch"), (r"_hanging_sign$", "air"), (r"_wall_sign$", "oak_wall_sign"), (r"_sign$", "oak_sign"), (r"^potted_", "flower_pot"),
           (r"_amethyst_bud$", "end_rod"), (r"_grate$", "iron_bars"),
           (r"_roots$|_fungus$|_fan$|_coral$|_sapling$|_propagule$|dripleaf|_vines|^(nether_sprouts|sea_pickle|spore_blossom|pale_hanging_moss|leaf_litter|cactus_flower|pitcher_plant"
            r"|pitcher_crop|torchflower_crop|resin_clump|sculk_vein|frogspawn|seagrass|tall_seagrass|kelp|kelp_plant|glow_lichen|bamboo|scaffolding|cave_air)$", "air")]

# 1.12.2 : la couleur des bannières et des lits est rangée à côté du bloc
TEINTURES = ("white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black")

FORMES = ("stairs", "slab", "wall", "fence_gate", "fence", "trapdoor", "door", "button", "pressure_plate", "leaves", "log", "wood",
          "carpet", "stained_glass_pane", "glass_pane", "stained_glass", "glass", "sapling", "torch", "hanging_sign", "wall_sign", "sign", "bed",
          "wall_banner", "banner", "candle", "ore", "bars", "chain", "lantern", "shelf", "planks", "concrete_powder", "chest", "golem_statue",
          "lightning_rod", "skull", "head", "coral", "coral_fan", "bulb", "grate")
_NON_MATIERE = re.compile(
    r"command|spawner|structure|jigsaw|barrier|light$|portal|piston|shulker|infested|_ore|sponge|tnt|redstone|observer|dispenser|dropper"
    r"|note_block|jukebox|beacon|slime|honey_block|magma|conduit|cauldron|anvil|cactus|cake|farmland|ice|bedrock|sand$|gravel|powder"
    r"|furnace|smoker|table|bookshelf|loom|barrel|pumpkin|melon|spawn|frosted|crafter|sculk|test_|vault|target|respawn|lodestone"
    r"|beehive|bee_nest|composter|dirt_path|grass_path|mycelium|grass_block|podzol|nylium|suspicious|creaking|resin_clump|dried_ghast|glazed|netherrack")


class VersionInconnue(ValueError):
    pass


class BlocInconnu(ValueError):
    pass


def cle(nom):
    return tuple(int(x) for x in nom.split("."))


@lru_cache(None)
def liste_versions():
    return json.loads((DATA / "versions.json").read_text())


@lru_cache(None)
def _blocs(fichier):
    return json.loads(gzip.decompress((DATA / "blocs" / f"{fichier}.json.gz").read_bytes()))


@lru_cache(None)
def _ids_1_12():
    """{nom moderne: [(id, donnée, propriétés)]}"""
    t = {}
    for k, etat in json.loads(gzip.decompress((DATA / "ids_1_12.json.gz").read_bytes())).items():
        i, d = map(int, k.split(":"))
        if i < 255:                       # 255 = bloc de structure
            nom, props = lire_etat(etat)
            t.setdefault(nom, []).append((i, d, props))
    return t


def lire_etat(etat):
    """'minecraft:oak_log[axis=x]' -> ('oak_log', {'axis': 'x'}). L'espace de noms reste pour les blocs de mod."""
    m = re.fullmatch(r"([a-z0-9_.:/-]+)(?:\[(.*)\])?", etat.strip())
    if not m:
        raise BlocInconnu(f"état de bloc illisible : {etat!r}")
    props = dict(p.strip().split("=") for p in m[2].split(",")) if m[2] else {}
    return m[1].removeprefix("minecraft:"), props


def ecrire_etat(nom, props=None, espace=False):
    p = "[" + ",".join(f"{k}={props[k]}" for k in sorted(props)) + "]" if props else ""
    return ("minecraft:" if espace and ":" not in nom else "") + nom + p


def forme(nom):
    if nom in ("sea_lantern", "jack_o_lantern"):          # des cubes, malgré leur nom
        return "cube"
    for f in FORMES:
        if nom == f or nom.endswith("_" + f):
            return f
    return "cube"


def _lab(rvb):
    r, g, b = [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in rvb]
    x, y, z = (.4124 * r + .3576 * g + .1805 * b) / .9505, .2126 * r + .7152 * g + .0722 * b, (.0193 * r + .1192 * g + .9505 * b) / 1.089
    f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


class Version:
    def __init__(self, nom):
        toutes = liste_versions()
        if nom not in toutes:
            proche = max(toutes, key=cle)
            raise VersionInconnue(
                f"Minecraft {nom} n'est pas dans les données (la plus récente est {proche}). "
                f"Pour l'ajouter : python -m buildkit version-ajouter {nom} (ou le workflow « ajouter-version »).")
        v = toutes[nom]
        self.nom, self.data, self.cle = nom, v["data"], cle(nom)
        self.approx = bool(v.get("approx"))
        self.aplatie = self.cle >= (1, 13)          # la 1.13 a remplacé les identifiants numériques
        self._fichier = v["blocs"]
        self.y_min, self.y_max = (-64, 319) if self.cle >= (1, 18) else (0, 255)
        d = self.cle >= (1, 21)
        self.dossier_structures = "structure" if d else "structures"
        self.dossier_fonctions = "function" if d else "functions"

    def __repr__(self):
        return f"Version({self.nom!r})"

    @property
    def blocs(self):
        """{nom: [propriétés, valeurs par défaut]}"""
        if self.aplatie:
            return _blocs(self._fichier)
        ref = _blocs("1.13")
        return {n: ref.get(n, []) for n in _ids_1_12()}

    def verifier(self, etat):
        """Renvoie l'état complet (toutes les propriétés), ou lève BlocInconnu avec une piste."""
        nom, props = lire_etat(etat)
        if ":" in nom:
            return ecrire_etat(nom, props)          # bloc de mod : contrôlé seulement si on fournit son registre
        b = self.blocs.get(nom)
        if b is None:
            import difflib
            pistes = difflib.get_close_matches(nom, self.blocs, 4)
            raise BlocInconnu(f"{nom} n'existe pas en {self.nom}" + (f" ; proches : {', '.join(pistes)}" if pistes else ""))
        possibles, defaut = b or ({}, {})
        for k, v in props.items():
            if k not in possibles:
                raise BlocInconnu(f"{nom} n'a pas la propriété {k} en {self.nom} (possibles : {', '.join(possibles) or 'aucune'})")
            if v not in possibles[k]:
                raise BlocInconnu(f"{nom}[{k}={v}] impossible en {self.nom} (valeurs : {', '.join(possibles[k])})")
        return ecrire_etat(nom, {**defaut, **props})

    # -- conversion ---------------------------------------------------------------------------------------------

    @lru_cache(None)
    def convertir(self, etat):
        """Renvoie (état valable ici, remplacé ?)."""
        nom, props = lire_etat(etat)
        if ":" in nom:
            return etat, False
        cible, change = self._nom_ici(nom)
        if cible == "torch" and props.get("hanging") == "true":      # une torche ne pend pas
            cible = "glowstone"
        possibles, defaut = self.blocs[cible] or ({}, {})
        garde = {}
        for k, v in props.items():
            if k in possibles:
                if v not in possibles[k]:           # murets : none/low/tall depuis la 1.16, vrai/faux avant
                    v = {"none": "false", "low": "true", "tall": "true", "true": "low", "false": "none"}.get(v, v)
                if v in possibles[k]:
                    garde[k] = v
        if cible == "vine" and change and "true" not in garde.values():      # un lichen posé à plat n'a pas d'équivalent en liane
            return "air", True
        return ecrire_etat(cible, {**defaut, **garde}), change

    @lru_cache(None)
    def _nom_ici(self, nom):
        try:
            return self._chercher(nom)
        except BlocInconnu:
            for motif, autre in SECOURS:
                if re.search(motif, nom):
                    return (autre if autre == "air" else self._nom_ici(autre)[0]), True
            raise

    def _chercher(self, nom):
        ici = self.blocs
        if nom in ici and not (nom == "stone_slab" and not self.aplatie):
            return nom, False
        for a, b in RENOMMAGES:
            if nom == a and b in ici:
                return b, False
            if nom == b and a in ici:
                return a, False
        sans_cire = nom.removeprefix("waxed_")
        if sans_cire != nom:
            return self._nom_ici(sans_cire)[0], True
        for p in PREFERES.get(nom, []):
            if p in ici:
                return p, True
        f = forme(nom)
        # la variante d'un matériau remplacé suit son matériau : deepslate_brick_stairs -> polished_blackstone_brick_stairs
        if f in ("stairs", "slab", "wall"):
            base = nom.removesuffix("_" + f)
            for m in (base, base + "s", base + "_block"):
                for p in PREFERES.get(m, []):
                    if (v := f"{p.removesuffix('s') if p.endswith('bricks') else p}_{f}") in ici:
                        return v, True
        coul = couleurs()
        ref = coul.get(nom)
        meme = [n for n in ici if forme(n) == f and n in coul and not (f == "cube" and (not self._matiere(n)))]
        if f == "cube" and (ref is None or ref[3] < .95):
            raise BlocInconnu(f"{nom} n'existe pas en {self.nom} et n'a pas d'équivalent sûr : choisir un autre bloc")
        if f in ("log", "wood"):
            meme = meme or [n for n in ici if forme(n) == "log" and n in coul]
        if not meme and f == "bars":
            meme = ["iron_bars"]
        if not meme or ref is None:
            if ref is not None and ref[3] >= .95 and f in ("planks", "bulb", "grate", "ore", "concrete_powder", "shelf"):
                meme = [n for n in ici if forme(n) == "cube" and n in coul and self._matiere(n)]
            else:
                raise BlocInconnu(f"{nom} n'existe pas en {self.nom} et n'a pas d'équivalent sûr : choisir un autre bloc")
        l = _lab(ref[1])

        def ecart(n):
            return math.dist(_lab(coul[n][1]), l), n
        r = min(meme, key=ecart)
        if f == "planks" and ecart(r)[0] > 20:              # des planches bleu-vert ne deviennent pas brunes : la couleur passe avant le bois
            r = min((n for n in ici if forme(n) == "cube" and n in coul and self._matiere(n)), key=ecart)
        return r, True

    @staticmethod
    def _matiere(n):
        return couleurs()[n][3] >= .95 and not _NON_MATIERE.search(n) and couleurs()[n][0] and n in _cubes()

    @lru_cache(None)
    def id_numerique(self, etat):
        """1.12.2 : (id, donnée) pour un état déjà converti."""
        nom, props = lire_etat(etat)
        poids = {"half": 8, "type": 8, "axis": 6, "facing": 5, "persistent": 5, "open": 4, "level": 4, "layers": 4}
        if props.get("half") == "upper":
            poids["facing"], poids["hinge"] = 0, 5
        poids["shape"] = poids["hinge"] if props.get("half") == "upper" else 1
        def note(c):
            return sum(poids.get(k, 1) for k, v in c[2].items() if props.get(k) == v)
        if nom in ("sunflower", "lilac", "rose_bush", "peony", "tall_grass", "large_fern") and props.get("half") == "upper":
            return 175, 10                             # la moitié haute ne garde pas l'espèce
        # à égalité : l'eau et la lave au repos (sinon tout un lac se recalcule au collage), le buisson du désert (31:0 ne tient que sur l'herbe)
        i, d, _ = max(_ids_1_12()[nom], key=lambda c: (note(c), c[0] in (9, 11, 32), -c[0], -c[1]))
        return i, d


@lru_cache(None)
def _cubes():
    """Cubes pleins sans fonction particulière : bétons, laines, terres cuites, pierres..."""
    import re as _re
    ok = _re.compile(r"concrete$|wool$|terracotta$|stone$|andesite$|diorite$|granite$|bricks$|quartz|prismarine|planks$|purpur|_block$"
                     r"|^bricks$|tiles$|blackstone|basalt|deepslate|calcite|tuff|netherrack|^dirt$|^coarse_dirt$|^clay$|mud|copper$")
    dernier = _blocs(liste_versions()[max(liste_versions(), key=cle)]["blocs"])
    bon = {n for n in dernier if ok.search(n) and forme(n) == "cube" and "potted" not in n and "head" not in n}
    return bon


@lru_cache(None)
def version(nom=DEFAUT):
    return nom if isinstance(nom, Version) else Version(nom)


@lru_cache(None)
def derniere():
    return version(max(liste_versions(), key=cle))
