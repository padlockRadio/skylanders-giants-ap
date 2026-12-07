"""Chapters and their pickups, counted from the Xbox 360 disc's level scenes.

Counts are the placed pickup objects in each level's level.bld (step 2 scan, 2026-12-07). Chapter 14's
numbers match the community wiki (2 hats, 1 story scroll, 1 Legendary Treasure).
`zones` are the elemental gates found in the level (ElementalIcon actors).
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chapter:
    number: int  # 1-16 story, 0 for adventure packs
    name: str
    level: str  # the level file name, as the game's level table spells it
    hats: int
    chests: int
    legendary_treasures: int
    story_scrolls: int
    winged_sapphires: int
    soul_gem: str | None  # the Skylander whose Soul Gem lies here
    skystones: int
    zones: tuple[str, ...] = field(default=())
    pack: str | None = None  # the adventure pack figure that opens it


STORY = (
    Chapter(1, "Time of the Giants", "Level_213_Tutotial", 1, 4, 1, 1, 1, "Shroomboom", 0, ("Air", "Undead", "Life")),
    Chapter(2, "Junkyard Isles", "Level_214_Tutotial_2", 2, 3, 1, 1, 1, "Hot Head", 1, ("Earth", "Fire")),
    Chapter(3, "Rumbletown", "Level_201", 1, 3, 1, 1, 1, "Hot Dog", 1, ("Undead", "Life")),
    Chapter(4, "Cutthroat Carnival", "Level_205_PirateCards", 1, 4, 1, 1, 1, "Swarm", 1, ("Air", "Undead")),
    Chapter(5, "Glacier Gully", "Level_208_Ice", 2, 4, 1, 1, 1, "Thumpback", 1, ("Fire", "Magic")),
    Chapter(6, "Secret Vault of Secrets", "Level_209_GiantRobot", 2, 4, 1, 1, 1, "Bouncer", 1, ("Tech",)),
    Chapter(7, "Wilikin Village", "Level_210_TheVillage", 2, 4, 1, 1, 1, "Pop Fizz", 2, ("Earth",)),
    Chapter(8, "Troll Home Security", "Level_206", 2, 3, 1, 1, 1, "Crusher", 2, ("Water",)),
    Chapter(9, "Kaos' Castle", "Level_215_Enter_Arkus", 2, 4, 1, 1, 1, "Ninjini", 1, ("Magic", "Tech")),
    Chapter(10, "Aerial Attack!", "Level_212_Defend_the_Ship", 2, 4, 1, 1, 1, "Fright Rider", 0, ("Air", "Water")),
    # The scan found one chest here; to be checked in game.
    Chapter(11, "Drill-X's Big Rig", "Level_203_The_Machine", 1, 1, 1, 1, 1, "Sprocket", 1, ("Earth", "Life")),
    Chapter(12, "Molekin Mountain", "Level_200", 1, 4, 1, 1, 1, "Tree Rex", 1, ("Undead", "Tech")),
    Chapter(13, "The Oracle", "Level_204_Choices", 1, 4, 1, 1, 1, "Eye-Brawl", 1, ()),
    Chapter(14, "The Autogyro Adventure", "Level_202_ArkeyanCopter", 2, 4, 1, 1, 1, "Jet-Vac", 1, ("Undead", "Water")),
    Chapter(15, "Lost City of Arkus", "Level_207_Arkus_Adventure", 1, 4, 1, 1, 1, "Chill", 1, ("Fire", "Magic", "Water")),
    Chapter(16, "Bringing Order to Chaos!", "Level_211_Final_Level", 1, 4, 1, 1, 1, "Flashwing", 2, ("Earth", "Magic")),
)

# Spyro's Adventure adventure packs, playable in Giants with their figure.
PACKS = (
    Chapter(0, "Empire of Ice", "Level_003_Catapult", 1, 4, 1, 1, 0, None, 0, ("Undead",), "Empire of Ice"),
    Chapter(0, "Pirate Seas", "Level_008_IslandTown", 1, 4, 1, 1, 0, None, 0, ("Life",), "Pirate Seas"),
    Chapter(0, "Darklight Crypt", "Level_036_Haunted_Expansion", 1, 1, 0, 1, 0, None, 0, (), "Darklight Crypt"),
    Chapter(0, "Dragon's Peak", "Level_046_Dragon_Expansion", 2, 1, 0, 1, 0, None, 0, ("Air",), "Dragon's Peak"),
)

HUB_SKYSTONES = 4  # Skystones players on the Dread-Yacht
HEROIC_CHALLENGES = 45  # Challenge_Level_* on the disc
ARENAS = (("Arena 1", 7), ("Arena 2", 7), ("Arena 3", 7))  # Arena_Challenge_200/201/215_000-006
ELEMENTS = ("Air", "Earth", "Fire", "Water", "Magic", "Tech", "Life", "Undead")

# Upgrade tiers: 1-4 basic, 5-7 the chosen path, 8 the Soul Gem upgrade, 9 Wow Pow (Series 2 only).
BASE_TIERS = 8
WOW_POW_TIER = 9
