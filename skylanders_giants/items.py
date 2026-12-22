import json
from dataclasses import dataclass
from importlib import resources

from BaseClasses import Item, ItemClassification

from .data.levels import HATS, PACKS, SHOP_HATS, STORY, late_hats

GAME = "Skylanders Giants"
BASE_ID = 2_208_000_000


class SkylandersGiantsItem(Item):
    game = GAME


@dataclass(frozen=True)
class Figure:
    name: str
    toy: int
    variant: int
    game: str  # "Spyro's Adventure" or "Giants"
    category: str
    kind: str  # skylander, magic_item, adventure_pack, sidekick
    character: str | None = None
    element: str | None = None
    giant: bool = False
    series2: bool = False
    base: bool = False

    @property
    def giants_release(self) -> bool:
        return self.game == "Giants"

    @property
    def is_variant(self) -> bool:
        # LightCores, Legendary and alternate-model variants, and the golden cannon.
        return self.kind == "skylander" and not self.base or self.name.startswith("Golden ")

    @property
    def paint_only(self) -> bool:
        """A variant that differs only as a figure (metallic, flocked, glow-in-the-dark, stone, pearl,
        sparkle, bronze and other chase paints): the game shows the base model with the base abilities,
        so it is no item of its own and counts as its base figure. The deco (the variant's low byte)
        tells: 0 base, 2 and 3 an alternate model or Legendary (an archive of its own on the disc), 6
        LightCore (its portal blast); the rest are paints."""
        return self.kind == "skylander" and not self.base and self.variant & 0xFF not in (0, 2, 3, 6)

    @property
    def giants_era(self) -> bool:
        """A character new in Giants: its Soul Gem is in a Giants chapter."""
        return self.giants_release and not self.series2 and self.toy >= 100


def _load_figures() -> tuple[Figure, ...]:
    raw = json.loads(resources.files(__package__).joinpath("data/figures.json").read_text(encoding="utf-8"))
    return tuple(Figure(**{k: v for k, v in f.items()}) for f in raw)


ALL_FIGURES = _load_figures()
# The figures that are items: every figure but the paint-only variants (Figure.paint_only).
FIGURES = tuple(f for f in ALL_FIGURES if not f.paint_only)
# Each paint-only variant's base figure (same character, the base or Series 2 release of its game),
# for the game side: scanning one counts as its base figure.
PAINT_ONLY_BASE = {
    f.name: next(b.name for b in ALL_FIGURES
                 if b.base and b.character == f.character and b.kind == "skylander" and b.game == f.game)
    for f in ALL_FIGURES if f.paint_only
}
FIGURES_BY_NAME = {f.name: f for f in FIGURES}
CHARACTERS = sorted({f.character for f in FIGURES if f.character})

# Before 0.0.12 each chapter had its own unlock item; their ids stay reserved. Now one progressive
# item, a copy per chapter after the first: Chapter k opens with k - 1 copies.
CHAPTER_UNLOCKS = [f"Chapter Unlock: {c.name}" for c in STORY[1:]]
PROGRESSIVE_CHAPTER = "Progressive Chapter Unlock"
LEVEL_CAP_ITEM = "Level Cap Increase"
LEVEL_CAP_START, LEVEL_CAP_STEP, LEVEL_CAP_MAX = 5, 2, 15
LEVEL_CAP_ITEMS = (LEVEL_CAP_MAX - LEVEL_CAP_START) // LEVEL_CAP_STEP
GLOBAL_UPGRADE = "Progressive Upgrade"


def upgrade_slots(figures: list[Figure]) -> list[str]:
    """The upgrades a character (all its figures) or one figure can buy in Giants, in tier order:
    Upgrade 1-4 basic, 5-7 the chosen path, the Soul Gem upgrade (Spyro's is Earth Pound), and
    Wow Pow for Series 2 figures."""
    slots = [f"Upgrade {k}" for k in range(1, 8)] + ["Soul Gem Upgrade"]
    if any(f.series2 for f in figures):
        slots.append("Wow Pow")
    return slots


# The Progressive Upgrade chain: Upgrade 1-7 (5-7 whichever path). The Soul Gem Upgrade is opened
# by its Soul Gem item and Wow Pow by its Wow Pow item instead.
MAX_TIERS = 7


def wow_pow_item(character: str) -> str:
    return f"Wow Pow ({character})"
FILLER = ("Gold (100)", "Gold (250)", "Gold (500)", "XP (500)")
# Each copy raises all gold and XP the game gives by 1% (option Gold and XP Boosts).
BOOST_ITEM = "Gold and XP Boost"


def legendary_treasure_item(chapter_name: str) -> str:
    return f"Legendary Treasure ({chapter_name})"


STORY_TREASURES = frozenset(legendary_treasure_item(c.name) for c in STORY if c.legendary_treasures)


def hat_item(chapter_name: str, k: int) -> str:
    """A hat's item: its own name (data/levels.py HATS), or "Hat (<chapter> #k)" where it isn't known."""
    hats = HATS.get(chapter_name, ())
    return hats[k - 1][0] if k <= len(hats) else f"Hat ({chapter_name} #{k})"


SHOP_HAT_ITEMS = tuple(name for hats in SHOP_HATS.values() for name, _ in hats)


def story_scroll_item(chapter_name: str) -> str:
    return f"Story Scroll ({chapter_name})"


def winged_sapphire_item(chapter_name: str) -> str:
    return f"Winged Sapphire ({chapter_name})"


def luck_o_tron_item(chapter_name: str) -> str:
    return f"Luck-O-Tron Wheel ({chapter_name})"


def soul_gem_item(character: str) -> str:
    return f"Soul Gem ({character})"


def new_in_giants(figures: list[Figure]) -> bool:
    """A character new in Giants has its Soul Gem in a chapter. One from Spyro's Adventure had it in that
    game: here its Soul Gem is an item without a pickup, in seeds with Upgradesanity (0.0.23)."""
    return any(f.giants_era for f in figures)


def collectible_items(c) -> list[str]:
    """The items a chapter's collectibles give (0.0.12): picked up, each is only a check, and the game's
    collection fills in when the item arrives. Hats and Legendary Treasures have their own items."""
    names = [soul_gem_item(c.soul_gem)] if c.soul_gem else []
    names += [story_scroll_item(c.name)] * bool(c.story_scrolls)
    names += [winged_sapphire_item(c.name)] * bool(c.winged_sapphires)
    names += [luck_o_tron_item(c.name)] * c.level.startswith("Level_2")  # as locations.py: story chapters only
    return names


def upgrade_item(owner: str) -> str:
    return f"Progressive Upgrade: {owner}"


def _all_item_names() -> list[str]:
    names = [f.name for f in FIGURES]
    names += CHAPTER_UNLOCKS + [LEVEL_CAP_ITEM, GLOBAL_UPGRADE]
    for c in STORY + PACKS:
        names += [legendary_treasure_item(c.name)] * bool(c.legendary_treasures)
        names += [hat_item(c.name, k) for k in range(1, c.hats + 1) if k not in late_hats(c)]
    names += [upgrade_item(ch) for ch in CHARACTERS]
    names += [upgrade_item(f.name) for f in FIGURES if f.kind == "skylander" and upgrade_item(f.name) not in names]
    names += list(FILLER)
    names += [BOOST_ITEM]  # after the others, so the ids before it stay as they were
    names += [hat_item(c.name, k) for c in STORY + PACKS for k in late_hats(c)]  # 0.0.9
    names += [n for c in STORY + PACKS for n in collectible_items(c)]  # 0.0.12
    names += [PROGRESSIVE_CHAPTER]  # 0.0.12
    names += [wow_pow_item(ch) for ch in CHARACTERS if any(f.series2 for f in FIGURES if f.character == ch)]  # 0.0.13
    names += SHOP_HAT_ITEMS  # 0.0.15
    names += [soul_gem_item(ch) for ch in CHARACTERS if soul_gem_item(ch) not in names]  # 0.0.23
    return names


ITEM_NAME_TO_ID = {name: BASE_ID + i for i, name in enumerate(_all_item_names())}
HAT_ITEMS = frozenset(hat_item(c.name, k) for c in STORY + PACKS for k in range(1, c.hats + 1)) | frozenset(SHOP_HAT_ITEMS)

ITEM_GROUPS = {
    "Skylanders": {f.name for f in FIGURES if f.kind == "skylander"},
    "Giants": {f.name for f in FIGURES if f.giant},
    "Magic Items": {f.name for f in FIGURES if f.kind == "magic_item"},
    "Adventure Packs": {f.name for f in FIGURES if f.kind == "adventure_pack"},
    "Sidekicks": {f.name for f in FIGURES if f.kind == "sidekick"},
    "Chapter Unlocks": {PROGRESSIVE_CHAPTER},
    "Legendary Treasures": {n for n in ITEM_NAME_TO_ID if n.startswith("Legendary Treasure (")},
    "Hats": set(HAT_ITEMS),
    "Soul Gems": {n for n in ITEM_NAME_TO_ID if n.startswith("Soul Gem (")},
    "Wow Pows": {n for n in ITEM_NAME_TO_ID if n.startswith("Wow Pow (")},
    "Story Scrolls": {n for n in ITEM_NAME_TO_ID if n.startswith("Story Scroll (")},
    "Winged Sapphires": {n for n in ITEM_NAME_TO_ID if n.startswith("Winged Sapphire (")},
    "Luck-O-Tron Wheels": {n for n in ITEM_NAME_TO_ID if n.startswith("Luck-O-Tron Wheel (")},
}
for _element in ("Air", "Earth", "Fire", "Water", "Magic", "Tech", "Life", "Undead"):
    ITEM_GROUPS[f"{_element} Skylanders"] = {f.name for f in FIGURES if f.element == _element}


def classification(name: str, legendary_goal: bool) -> ItemClassification:
    figure = FIGURES_BY_NAME.get(name)
    if figure:
        if figure.kind == "skylander":
            return ItemClassification.progression
        if figure.kind == "adventure_pack":
            return ItemClassification.progression
        return ItemClassification.useful
    if name in CHAPTER_UNLOCKS or name in (PROGRESSIVE_CHAPTER, LEVEL_CAP_ITEM):
        return ItemClassification.progression
    if name.startswith("Legendary Treasure ("):
        # Only the story's treasures count toward the Legendary Treasures goal. Kaos' Castle's is the Dragon
        # Engine, which opens Hatterson's shop.
        needed = name == legendary_treasure_item(STORY[8].name) or legendary_goal and name in STORY_TREASURES
        return ItemClassification.progression if needed else ItemClassification.useful
    if name.startswith(("Progressive Upgrade", "Wow Pow (")):
        return ItemClassification.progression  # the shop's tiers are gated by them
    if name in HAT_ITEMS:
        return ItemClassification.useful
    if name.startswith(("Hat (", "Soul Gem (", "Story Scroll (", "Winged Sapphire (",
                        "Luck-O-Tron Wheel (")):
        return ItemClassification.useful
    return ItemClassification.filler
