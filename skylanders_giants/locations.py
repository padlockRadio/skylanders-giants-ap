from BaseClasses import Location

from .data.achievements import ACHIEVEMENTS, achievement_location
from .data.levels import ARENAS, HEROIC_CHALLENGES, HUB_SKYSTONES, PACKS, STORY, Chapter, late_hats
from .items import CHARACTERS, FIGURES, GAME, upgrade_slots

BASE_ID = 2_208_100_000
HUB = "Dread-Yacht"


class SkylandersGiantsLocation(Location):
    game = GAME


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
        "skystones": [f"{n}: Skystones Player {k}" for k in range(1, c.skystones + 1)],
        # Areasanity (0.0.12): entering each elemental zone. The game names an area by its index, not
        # its element, so a chapter's areas fill in the order they are entered.
        "area": [f"{n}: Elemental Area {k}" for k in range(1, len(c.zones) + 1)],
    }


ACHIEVEMENT_LOCATIONS = [achievement_location(a) for a in ACHIEVEMENTS]
HUB_SKYSTONES_LOCATIONS = [f"{HUB}: Skystones Player {k}" for k in range(1, HUB_SKYSTONES + 1)]
HEROIC_LOCATIONS = [f"Heroic Challenge {k}" for k in range(1, HEROIC_CHALLENGES + 1)]
ARENA_LOCATIONS = [f"{arena}: Challenge {k}" for arena, count in ARENAS for k in range(1, count + 1)]


def upgrade_locations(owner: str, slots: list[str]) -> list[str]:
    return [f"{owner}: {slot}" for slot in slots]


def _all_location_names() -> list[str]:
    names: list[str] = []
    late = [f"{c.name}: Hat {k}" for c in STORY + PACKS for k in late_hats(c)]
    for c in STORY + PACKS:
        for key, kind in chapter_locations(c).items():
            if key != "area":  # 0.0.12, appended below
                names += [n for n in kind if n not in late]
    names += HUB_SKYSTONES_LOCATIONS + HEROIC_LOCATIONS + ARENA_LOCATIONS
    names += ACHIEVEMENT_LOCATIONS
    for ch in CHARACTERS:
        names += upgrade_locations(ch, upgrade_slots([f for f in FIGURES if f.character == ch]))
    for f in FIGURES:
        if f.kind == "skylander":
            names += upgrade_locations(f.name, upgrade_slots([f]))
    names += late  # hats found in 0.0.9: last, so no earlier id moves
    names += [n for c in STORY + PACKS for n in chapter_locations(c)["area"]]  # 0.0.12
    return list(dict.fromkeys(names))


LOCATION_NAME_TO_ID = {name: BASE_ID + i for i, name in enumerate(_all_location_names())}
