from BaseClasses import Location

from .data.achievements import ACHIEVEMENTS, achievement_location
from .data.levels import ARENAS, HEROIC_CHALLENGES, HUB_SKYSTONES, PACKS, SHOP_HATS, SKYSTONES, STORY, Chapter, late_chests, late_hats
from .items import CHARACTERS, FIGURES, GAME, new_in_giants, upgrade_slots

BASE_ID = 2_208_100_000
HUB = "Dread-Yacht"


class SkylandersGiantsLocation(Location):
    game = GAME


def skystones_locations(where: str) -> list[str]:
    """The checks for beating a chapter's (or HUB_SKYSTONES') Skystones opponents, as SKYSTONES lists them."""
    return [f"{where}: Skystones: {o.name}" for o in SKYSTONES.get(where, ())]


def chapter_locations(c: Chapter) -> dict[str, list[str]]:
    """Locations of one chapter by kind, so options can switch kinds on and off."""
    n = c.name
    return {
        "complete": [f"{n}: Complete"],
        "soul_gem": [f"{n}: Soul Gem"] if c.soul_gem else [],
        "legendary_treasure": [f"{n}: Legendary Treasure"] if c.legendary_treasures else [],
        "story_scroll": [f"{n}: Story Scroll"] if c.story_scrolls else [],
        "winged_sapphire": [f"{n}: Winged Sapphire"] if c.winged_sapphires else [],
        # One Luck-O-Tron wheel in every story and adventure level (Level_200 to Level_215, from the
        # disc's placed actors, 2026-12-08).
        "luck_o_tron": [f"{n}: Luck-O-Tron Wheel"] if c.level.startswith("Level_2") else [],
        "hat": [f"{n}: Hat {k}" for k in range(1, c.hats + 1)],
        "chest": [f"{n}: Chest {k}" for k in range(1, c.chests + 1)],
        "skystones": skystones_locations(n),
    }


ACHIEVEMENT_LOCATIONS = [achievement_location(a) for a in ACHIEVEMENTS]
HUB_SKYSTONES_LOCATIONS = skystones_locations(HUB_SKYSTONES)
# Ids of three more opponents on the Dread-Yacht, counted before 0.0.24 but not there; never in a seed.
RETIRED_LOCATIONS = [f"{HUB}: Skystones Player {k}" for k in range(2, 5)]
HEROIC_LOCATIONS = [f"Heroic Challenge: {c.title}" for c in HEROIC_CHALLENGES]
ARENA_LOCATIONS = [f"{arena}: Challenge {k}" for arena, count in ARENAS for k in range(1, count + 1)]


def shop_hat_location(shop: str, hat: str) -> str:
    """The check for buying `hat` in a shop of data/levels.py SHOP_HATS (a chapter's is Auric's)."""
    return f"{shop}: {hat}" if shop.startswith(HUB) else f"{shop}: Auric's Shop: {hat}"


def upgrade_locations(owner: str, slots: list[str]) -> list[str]:
    return [f"{owner}: {slot}" for slot in slots]


def _all_location_names() -> list[str]:
    names: list[str] = []
    late = [f"{c.name}: Hat {k}" for c in STORY + PACKS for k in late_hats(c)]
    late_chest_names = [f"{c.name}: Chest {k}" for c in STORY + PACKS for k in late_chests(c)]
    late_opponents = [n for c in STORY for n in skystones_locations(c.name)[c.skystones:]]
    for c in STORY + PACKS:
        for key, kind in chapter_locations(c).items():
            names += [n for n in kind if n not in late + late_opponents + late_chest_names]
    names += HUB_SKYSTONES_LOCATIONS + RETIRED_LOCATIONS + HEROIC_LOCATIONS + ARENA_LOCATIONS
    names += ACHIEVEMENT_LOCATIONS
    owners = [(ch, [f for f in FIGURES if f.character == ch]) for ch in CHARACTERS]
    owners += [(f.name, [f]) for f in FIGURES if f.kind == "skylander"]
    for owner, figures in owners:
        slots = upgrade_slots(figures)
        if not new_in_giants(figures):
            slots.remove("Soul Gem Upgrade")  # last, below
        names += upgrade_locations(owner, slots)
    names += late  # hats found in 0.0.9: last, so no earlier id moves
    names += [shop_hat_location(shop, hat) for shop, hats in SHOP_HATS.items() for hat, _ in hats]  # 0.0.15
    names += [f"{ch}: Soul Gem Upgrade" for ch in CHARACTERS]  # 0.0.23: the Spyro's Adventure ones; the rest are above
    names += late_opponents  # 0.0.24
    names += late_chest_names  # 0.0.27
    return list(dict.fromkeys(names))


LOCATION_NAME_TO_ID = {name: BASE_ID + i for i, name in enumerate(_all_location_names())
                       if name not in RETIRED_LOCATIONS}
