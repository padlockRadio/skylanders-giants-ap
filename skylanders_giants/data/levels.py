"""Chapters and their pickups, counted from the Xbox 360 disc's level scenes.

Counts are the placed pickup objects in each level's level.bld (step 2 scan, 2026-12-07). Chapter 14's
numbers match the community wiki (2 hats, 1 story scroll, 1 Legendary Treasure).

Hats come from each level's own "_Level Defintion" macro (its "hat 1", "hat 2", "hat 3" parameters name
the level's hat boxes; tools/disc/leveldef.py, 2026-12-11): Chapter 1 has three, every other story
chapter and adventure pack two. The step 2 scan counted HatBox_Pickup actors by name and missed the
ones named after their hat (HatBox_Lampshade, HatBox_Pickup_Rasta...).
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
    Chapter(1, "Time of the Giants", "Level_213_Tutotial", 3, 4, 1, 1, 1, "Shroomboom", 0, ("Air", "Undead", "Life")),
    Chapter(2, "Junkyard Isles", "Level_214_Tutotial_2", 2, 3, 1, 1, 1, "Hot Head", 1, ("Earth", "Fire")),
    Chapter(3, "Rumbletown", "Level_201", 2, 3, 1, 1, 1, "Hot Dog", 1, ("Undead", "Life")),
    Chapter(4, "Cutthroat Carnival", "Level_205_PirateCards", 2, 4, 1, 1, 1, "Swarm", 1, ("Air", "Undead")),
    Chapter(5, "Glacier Gully", "Level_208_Ice", 2, 4, 1, 1, 1, "Thumpback", 1, ("Fire", "Magic")),
    Chapter(6, "Secret Vault of Secrets", "Level_209_GiantRobot", 2, 4, 1, 1, 1, "Bouncer", 1, ("Tech",)),
    Chapter(7, "Wilikin Village", "Level_210_TheVillage", 2, 4, 1, 1, 1, "Pop Fizz", 2, ("Earth",)),
    Chapter(8, "Troll Home Security", "Level_206", 2, 3, 1, 1, 1, "Crusher", 2, ("Water",)),
    Chapter(9, "Kaos' Castle", "Level_215_Enter_Arkus", 2, 4, 1, 1, 1, "Ninjini", 1, ("Magic", "Tech")),
    Chapter(10, "Aerial Attack!", "Level_212_Defend_the_Ship", 2, 4, 1, 1, 1, "Fright Rider", 0, ("Air", "Water")),
    # The scan found one chest here; to be checked in game.
    Chapter(11, "Drill-X's Big Rig", "Level_203_The_Machine", 2, 1, 1, 1, 1, "Sprocket", 1, ("Earth", "Life")),
    Chapter(12, "Molekin Mountain", "Level_200", 2, 4, 1, 1, 1, "Tree Rex", 1, ("Undead", "Tech")),
    Chapter(13, "The Oracle", "Level_204_Choices", 2, 4, 1, 1, 1, "Eye-Brawl", 1, ()),
    Chapter(14, "The Autogyro Adventure", "Level_202_ArkeyanCopter", 2, 4, 1, 1, 1, "Jet-Vac", 1, ("Undead", "Water")),
    Chapter(15, "Lost City of Arkus", "Level_207_Arkus_Adventure", 2, 4, 1, 1, 1, "Chill", 1, ("Fire", "Magic", "Water")),
    Chapter(16, "Bringing Order to Chaos!", "Level_211_Final_Level", 2, 4, 1, 1, 1, "Flashwing", 2, ("Earth", "Magic")),
)

# Chapters open from the start: the end of Chapter 1 goes straight into Chapter 2, so the mod has nothing
# to lock there. Chapter k after them needs k - FREE_CHAPTERS Progressive Chapter Unlocks (0.0.21).
FREE_CHAPTERS = 2

# Spyro's Adventure adventure packs, playable in Giants with their figure.
PACKS = (
    Chapter(0, "Empire of Ice", "Level_003_Catapult", 2, 4, 1, 1, 0, None, 0, ("Undead",), "Empire of Ice"),
    Chapter(0, "Pirate Seas", "Level_008_IslandTown", 2, 4, 1, 1, 0, None, 0, ("Life",), "Pirate Seas"),
    Chapter(0, "Darklight Crypt", "Level_036_Haunted_Expansion", 2, 1, 0, 1, 0, None, 0, (), "Darklight Crypt"),
    Chapter(0, "Dragon's Peak", "Level_046_Dragon_Expansion", 2, 1, 0, 1, 0, None, 0, ("Air",), "Dragon's Peak"),
)

# The hat counts of APWorld 0.0.8 and before, by level file. Hats past these were found later; their item
# and location ids come after every other one, so no id of an earlier version moves.
HATS_BEFORE_0_0_9 = {
    "Level_213_Tutotial": 1, "Level_214_Tutotial_2": 2, "Level_201": 1, "Level_205_PirateCards": 1,
    "Level_208_Ice": 2, "Level_209_GiantRobot": 2, "Level_210_TheVillage": 2, "Level_206": 2,
    "Level_215_Enter_Arkus": 2, "Level_212_Defend_the_Ship": 2, "Level_203_The_Machine": 1, "Level_200": 1,
    "Level_204_Choices": 1, "Level_202_ArkeyanCopter": 2, "Level_207_Arkus_Adventure": 1,
    "Level_211_Final_Level": 1, "Level_003_Catapult": 1, "Level_008_IslandTown": 1,
    "Level_036_Haunted_Expansion": 1, "Level_046_Dragon_Expansion": 2,
}


def late_hats(c: Chapter) -> range:
    """The numbers of a chapter's hats added in 0.0.9 (their ids come last)."""
    return range(HATS_BEFORE_0_0_9[c.level] + 1, c.hats + 1)


HUB_SKYSTONES = 4  # Skystones players on the Dread-Yacht
HEROIC_CHALLENGES = 45  # Challenge_Level_* on the disc
ARENAS = (("Arena 1", 7), ("Arena 2", 7), ("Arena 3", 7))  # Arena_Challenge_200/201/215_000-006
ELEMENTS = ("Air", "Earth", "Fire", "Water", "Magic", "Tech", "Life", "Undead")

# Upgrade tiers: 1-4 basic, 5-7 the chosen path, 8 the Soul Gem upgrade, 9 Wow Pow (Series 2 only).
BASE_TIERS = 8
WOW_POW_TIER = 9


# Where each pickup lies, for the logic (0.0.12). A pickup's needs are elements whose gate it lies behind,
# and "Giant" for a Feat of Strength or a Giant-only wall. Read from the community wiki's chapter pages
# (skylanders.fandom.com, 2026-12-17), which say where each pickup is for Chapters 1-3 and part of
# Chapter 4; where the wiki is unclear the need is kept (Rumbletown's Loglifter's Secret Place and
# Soul Gem, reached through Bridge Belly Dumps, keep Undead). Chests and hats are listed one entry per
# pickup: the game fills "Chest 1", "Chest 2"... in the order they are opened, so "Chest k" needs any k
# of them. A kind a chapter does not list here keeps the old rule (every zone of the chapter and a Giant).
PICKUP_NEEDS: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "Time of the Giants": {
        "hat": (("Life",), ("Air",), ("Undead",)),  # Flower Fairy, Turban, Paper Fast Food
        "chest": ((), ("Giant",), ("Giant",), ("Air",)),  # Turtle Falls, Ancient Mines, Hungry Depths, Windy Work Site
        "soul_gem": (("Giant",),),
        "legendary_treasure": ((),),
        "story_scroll": ((),),
        "winged_sapphire": (("Giant",),),
        "luck_o_tron": (("Giant",),),
    },
    "Junkyard Isles": {
        "hat": (("Earth",), ("Fire",)),  # Police Siren (Under Mines), Biter (Boiling Cavern)
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Earth",)),  # The Cave, Hephaestus's Chain, Forgotten Reach, Under Mines
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Giant",),),
        "story_scroll": ((),),
        "winged_sapphire": ((),),
        "luck_o_tron": ((),),
    },
    "Rumbletown": {
        "hat": (("Undead", "Giant"), ("Life",)),  # Pilgrim (Stink Breeze Point), Carrot (first Life gate)
        # Cavern of Echoing Nibbles, Weed Whisper Home, Loglifter's Secret Place, Lost Well
        "chest": ((), ("Life",), ("Undead", "Giant"), ("Giant",)),
        "soul_gem": (("Undead",),),
        "legendary_treasure": ((),),
        "story_scroll": (("Life",),),  # Quigley's Grotto
        "winged_sapphire": (("Life",),),  # Shadow Grove
        "luck_o_tron": ((),),
    },
    "Cutthroat Carnival": {
        "legendary_treasure": ((),),  # Pirate Island
        "luck_o_tron": (("Giant",),),  # Pirate Prison
    },
}


# Each chapter's hats by the game's own "hat id" (Save - Collection Get/Set - Hat Collectable), in
# item order: "Hat (<chapter> #k)" is the k-th id here, whichever box the player opens first (the
# locations fill in opening order). The game side answers the hat menu and Hat Cap from it, so a
# received hat counts before its box is opened. Filled in as the ids are read; a chapter missing here
# falls back to the boxes opened in the slot (pickups.txt).
# Each chapter's hats, by name and the hat's id on a figure (the hat table of the community's
# Skylander figure format, NefariousTechSupport/Runes Docs/SkylanderFormat.md "Hat value"). The
# names are from the community wiki's chapter pages (the hats found in the level, not the ones sold
# in the store: SHOP_HATS); Bringing Order to Chaos' from its level scene's own hat boxes
# (HatBox_Pickup_Rasta, HatBox_Pickup_Scrum). The game's own "hat id" is the figure's id
# minus 1 (as the Runes table notes for Giants' files): play tests 2026-12-17 read 83, 65 and 54 in
# Time of the Giants, its Flower Fairy Hat (84), Turban (66) and Paper Fast Food Hat (55).
HATS: dict[str, tuple[tuple[str, int], ...]] = {
    "Time of the Giants": (("Flower Fairy Hat", 84), ("Turban", 66), ("Paper Fast Food Hat", 55)),
    "Junkyard Isles": (("Police Siren Hat", 57), ("Biter Hat", 87)),
    "Rumbletown": (("Pilgrim Hat", 56), ("Carrot Hat", 70)),
    "Cutthroat Carnival": (("Lampshade Hat", 52), ("Mariachi Hat", 53)),
    "Glacier Gully": (("Purple Fedora", 58), ("Firefighter Helmet", 50)),
    "Secret Vault of Secrets": (("Officer Cap", 49), ("Archer Hat", 59)),
    "Wilikin Village": (("Toy Soldier Hat", 79), ("Fishing Hat", 73)),
    "Troll Home Security": (("Sombrero", 89), ("Pants Hat", 77)),
    "Kaos' Castle": (("Princess Hat", 78), ("Graduation Hat", 51)),
    "Aerial Attack!": (("Sailor Hat", 62), ("Nefertiti", 75)),
    "Drill-X's Big Rig": (("Safari Hat", 61), ("Traffic Cone Hat", 65)),
    "Molekin Mountain": (("Battle Helmet", 67), ("Trucker Hat", 80)),
    "The Oracle": (("Umbrella Hat", 81), ("Bowling Pin Hat", 48)),
    "The Autogyro Adventure": (("Future Hat", 74), ("Bottle Cap Hat", 68)),
    "Lost City of Arkus": (("Funnel Hat", 85), ("Atom Hat", 88)),
    "Bringing Order to Chaos!": (("Rasta Hat", 90), ("Scrumshanks Hat", 86)),
    "Empire of Ice": (("Santa Hat", 35), ("Cossack Hat", 42)),
    "Pirate Seas": (("Pirate Hat", 6), ("Pirate Doo Rag", 41)),
    "Darklight Crypt": (("Chef Hat", 21), ("Pumpkin Hat", 40)),
    "Dragon's Peak": (("Winged Hat", 30), ("Royal Crown", 24)),
}
# The game's hat ids, per chapter in HATS order.
HAT_IDS: dict[str, tuple[int, ...]] = {c: tuple(fig - 1 for _, fig in hats) for c, hats in HATS.items()}

# The hats sold in the shops, by where they are sold: never in a level's hat box, so checks and items of
# their own (0.0.15). Read from the disc's level scenes (2026-12-21): each shop's script fills its set
# ("Things to Buy", "Hattersons_Store") with HatName objects. Together with the adventure packs' hats they
# are exactly the hats the disc has a store item for (rom/misc/StoreItem_Hat_<hat id>.bld). Names and ids
# as HATS. Auric also sells the Napoleon Hat in Lost City of Arkus; it counts where it is sold first.
# On the Dread-Yacht both shops have all of their hats from the first visit on.
HUB_AURIC, HATTERSON = "Dread-Yacht: Auric's Shop", "Dread-Yacht: Hatterson's Shop"
SHOP_HATS: dict[str, tuple[tuple[str, int], ...]] = {
    "Junkyard Isles": (("Cowboy Hat", 22), ("Plunger Head", 32), ("Kufi Hat", 91)),
    "Rumbletown": (("Elf Hat", 72), ("Fancy Hat", 10), ("Birthday Hat", 16)),
    "Cutthroat Carnival": (("Viking Helmet", 12), ("Fez", 27)),
    "Glacier Gully": (("Propeller Cap", 7), ("Top Hat", 11)),
    "Secret Vault of Secrets": (("Spy Gear", 3), ("Tropical Turban", 20)),
    "Wilikin Village": (("Rocker Hair", 23), ("Eye Hat", 26)),
    "Troll Home Security": (("Moose Hat", 31), ("Trojan Helmet", 37)),
    "Kaos' Castle": (("Dancer Hat", 64), ("Napoleon Hat", 2)),
    "Aerial Attack!": (("General's Hat", 5), ("Spiked Hat", 13)),
    "Drill-X's Big Rig": (("Combat Hat", 1), ("Beret", 15)),
    "Molekin Mountain": (("Dangling Carrot Hat", 93), ("Rocket Hat", 34)),
    "The Oracle": (("Crown of Light", 28), ("Tiki Hat", 36)),
    "The Autogyro Adventure": (("Anvil Hat", 14),),
    "Lost City of Arkus": (("Wabbit Ears", 19),),
    "Bringing Order to Chaos!": (("Caesar Hat", 83), ("Unicorn Hat", 38), ("Wizard Hat", 39)),
    HUB_AURIC: (("Bowler Hat", 18), ("Balloon Hat", 44), ("Happy Birthday!", 45)),
    HATTERSON: (("Straw Hat", 9), ("Pan Hat", 33), ("Flower Hat", 43), ("Jester Hat", 29), ("Coonskin Cap", 8),
                ("Miner Hat", 4), ("Bone Head", 17), ("Vintage Baseball Cap", 46), ("Lil' Devil", 25),
                ("Showtime Hat", 82)),
}
