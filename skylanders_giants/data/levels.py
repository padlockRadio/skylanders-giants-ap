"""Chapters and their pickups, counted from the Xbox 360 disc's level scenes.

Counts are the placed pickup objects in each level's level.bld (step 2 scan, 2026-12-07). Chapter 14's
numbers match the community wiki (2 hats, 1 story scroll, 1 Legendary Treasure).

Hats come from each level's own "_Level Defintion" macro (its "hat 1", "hat 2", "hat 3" parameters name
the level's hat boxes; tools/disc/leveldef.py, 2026-12-11): Chapter 1 has three, every other story
chapter and adventure pack two. The step 2 scan counted HatBox_Pickup actors by name and missed the
ones named after their hat (HatBox_Lampshade, HatBox_Pickup_Rasta...).
`zones` are the elemental gates found in the level (ElementalWallController actors; an icon can be missing).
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
    skystones: int  # opponents counted before 0.0.24: the place of their ids (SKYSTONES has them all)
    zones: tuple[str, ...] = field(default=())
    pack: str | None = None  # the adventure pack figure that opens it


STORY = (
    Chapter(1, "Time of the Giants", "Level_213_Tutotial", 3, 4, 1, 1, 1, "Shroomboom", 0, ("Air", "Undead", "Life")),
    Chapter(2, "Junkyard Isles", "Level_214_Tutotial_2", 2, 4, 1, 1, 1, "Hot Head", 1, ("Earth", "Fire")),
    Chapter(3, "Rumbletown", "Level_201", 2, 4, 1, 1, 1, "Hot Dog", 1, ("Undead", "Life")),
    Chapter(4, "Cutthroat Carnival", "Level_205_PirateCards", 2, 4, 1, 1, 1, "Swarm", 1, ("Air", "Undead")),
    Chapter(5, "Glacier Gully", "Level_208_Ice", 2, 4, 1, 1, 1, "Thumpback", 1, ("Fire", "Magic")),
    Chapter(6, "Secret Vault of Secrets", "Level_209_GiantRobot", 2, 4, 1, 1, 1, "Bouncer", 1, ("Tech",)),
    Chapter(7, "Wilikin Village", "Level_210_TheVillage", 2, 4, 1, 1, 1, "Pop Fizz", 2, ("Earth",)),
    Chapter(8, "Troll Home Security", "Level_206", 2, 4, 1, 1, 1, "Crusher", 2, ("Water",)),
    Chapter(9, "Kaos' Castle", "Level_215_Enter_Arkus", 2, 4, 1, 1, 1, "Ninjini", 1, ("Magic", "Tech")),
    Chapter(10, "Aerial Attack!", "Level_212_Defend_the_Ship", 2, 4, 1, 1, 1, "Fright Rider", 0, ("Air", "Water")),
    Chapter(11, "Drill-X's Big Rig", "Level_203_The_Machine", 2, 4, 1, 1, 1, "Sprocket", 1, ("Earth", "Life")),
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
    Chapter(0, "Darklight Crypt", "Level_036_Haunted_Expansion", 2, 1, 0, 1, 0, None, 0, ("Fire",), "Darklight Crypt"),
    Chapter(0, "Dragon's Peak", "Level_046_Dragon_Expansion", 2, 4, 0, 1, 0, None, 0, ("Air",), "Dragon's Peak"),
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



@dataclass(frozen=True)
class Opponent:
    """A Skystones opponent: its name in the game, and what the mod tells it by when it is beaten
    ("Card Game - Define Card Game" and "- Define Board Space" in the level's level.bld, read 2026-12-22):
    the chances in percent of its random reward (common, uncommon, rare), its chances of playing the best
    and the second best move, and whether its board starts with a square taken (only Chapter 4's are looked up,
    where nothing else tells Chance from Bandit)."""
    name: str
    loot: tuple[int, int, int]
    moves: tuple[int, int] = (70, 70)
    block: bool = False


# Every Skystones opponent, by chapter (or HUB_SKYSTONES), each in the order met. A chapter's order is that
# of its locations' ids: only add at the end. None can be missed: a level can always be played again.
# No opponent plays before the player has stones, which the first win, against Fangs in Chapter 4, gives.
HUB_SKYSTONES = "Dread-Yacht"
SKYSTONES: dict[str, tuple[Opponent, ...]] = {
    "Junkyard Isles": (Opponent("Bert", (40, 40, 20)),),
    "Rumbletown": (Opponent("Quigley", (0, 50, 50), (90, 100)), Opponent("Spooooky", (50, 50, 0))),
    "Cutthroat Carnival": (Opponent("Fangs", (100, 0, 0), (1, 100)), Opponent("Chance", (100, 0, 0), (25, 50)),
                           Opponent("Bandit", (100, 0, 0), (25, 50), True), Opponent("Dreadbeard", (0, 100, 0), (50, 75), True)),
    "Glacier Gully": (Opponent("Smoltergeist", (80, 20, 0), (60, 70)),),
    "Secret Vault of Secrets": (Opponent("Weapon Master", (70, 20, 10)),),
    "Wilikin Village": (Opponent("Rutherford", (70, 30, 0), (50, 70)), Opponent("Catherine", (20, 40, 40), (80, 100))),
    "Troll Home Security": (Opponent("Gurglefin", (50, 30, 20), (90, 90)), Opponent("Fangs", (60, 30, 10))),
    "Kaos' Castle": (Opponent("Kensington", (50, 50, 0)), Opponent("Butterworth", (60, 30, 10)),
                     Opponent("Conlan", (40, 40, 20))),
    "Drill-X's Big Rig": (Opponent("Criggler", (30, 50, 20)),),
    "Molekin Mountain": (Opponent("Quick Draw", (0, 70, 30)),),
    "The Oracle": (Opponent("Clam-Tron 4000", (0, 80, 20)),),
    "The Autogyro Adventure": (Opponent("Weapon Master", (0, 60, 40), (90, 99)),),
    "Lost City of Arkus": (Opponent("Freebot", (0, 60, 40)),),
    "Bringing Order to Chaos!": (Opponent("Freebot 001", (0, 30, 70), (70, 100)),
                                 Opponent("Freebot 002", (0, 30, 70), (80, 100))),
    # On the Dread-Yacht from the end of Chapter 4 on.
    HUB_SKYSTONES: (Opponent("Dreadbeard", (70, 30, 0)),),
}


@dataclass(frozen=True)
class HeroicChallenge:
    number: int  # its level, Challenge_Level_<number>
    title: str
    # What opens it (UI_HeroicChallengeSelect.bld): this character's Giants release put on the portal once,
    # then anyone can play it; or Auric selling it in this chapter or on the Dread-Yacht; or nothing.
    character: str | None = None
    shop: str | None = None


# The 45 Heroic Challenges, played from Cali on the Dread-Yacht. In the order of their locations' ids.
HEROIC_CHALLENGES = (
    HeroicChallenge(0, "Chompy Chomp-Down", shop="Aerial Attack!"),
    HeroicChallenge(1, "This Bomb's For You", shop="Troll Home Security"),
    HeroicChallenge(2, "Jump For It!", "Wrecking Ball"),
    HeroicChallenge(3, "Where Art Thou, Paintings?", "Spyro"),
    HeroicChallenge(4, "Lair of the Giant Spiders", "Prism Break"),
    HeroicChallenge(5, "Fight, Teleport, Fight!", "Lightning Rod"),
    HeroicChallenge(6, "The Three Teleporters", "Hex"),
    HeroicChallenge(8, "Mining for Charms", "Bash"),
    HeroicChallenge(9, "Dungeoness Creeps", "Chop Chop"),
    HeroicChallenge(10, "Mining is the Key", "Ignitor"),
    HeroicChallenge(11, "Mission Achomplished", "Stump Smash"),
    HeroicChallenge(13, "Time's A-Wastin'", "Sonic Boom"),
    HeroicChallenge(14, "Save the Purple Chompies!", "Drobot"),
    HeroicChallenge(15, "Spawner Cave", "Terrafin"),
    HeroicChallenge(16, "Arachnid Antechamber"),
    HeroicChallenge(17, "Hobson's Choice", "Trigger Happy"),
    HeroicChallenge(18, "Isle of the Automatons", "Eruptor"),
    HeroicChallenge(19, "You Break It, You Buy It!", "Double Trouble"),
    HeroicChallenge(20, "Minefield Mishap", "Stealth Elf"),
    HeroicChallenge(21, "Lobs O' Fun", "Whirlwind"),
    HeroicChallenge(23, "Charm Hunt", shop="Cutthroat Carnival"),
    HeroicChallenge(24, "Flip the Script", shop="Dread-Yacht"),
    HeroicChallenge(26, "Bombs to the Walls", "Flameslinger"),
    HeroicChallenge(28, "Jailbreak!", "Gill Grunt"),
    HeroicChallenge(29, "Environmentally Unfriendly", "Drill Sergeant"),
    HeroicChallenge(30, "Chemical Cleanup", "Slam Bam"),
    HeroicChallenge(31, "Break the Cats", "Zap"),
    HeroicChallenge(32, "Flame Pirates on Ice", "Flashwing"),
    HeroicChallenge(33, "Skylands Salute", "Sprocket"),
    HeroicChallenge(34, "S.A.B.R.I.N.A.", "Tree Rex"),
    HeroicChallenge(35, "The Sky is Falling", "Pop Fizz"),
    HeroicChallenge(36, "Nort's Winter Classic", "Jet-Vac"),
    HeroicChallenge(37, "Break the Fakes!", "Eye-Brawl"),
    HeroicChallenge(38, "Baking with Batterson", "Shroomboom"),
    HeroicChallenge(39, "Blobbers' Folly", "Bouncer"),
    HeroicChallenge(46, "Delivery Day", "Fright Rider"),
    HeroicChallenge(47, "Give a Hoot", "Crusher"),
    HeroicChallenge(48, "Zombie Dance Party", "Cynder"),
    HeroicChallenge(49, "Shepherd's Pie", "Zook"),
    HeroicChallenge(50, "Watermelon's Eleven", "Hot Head"),
    HeroicChallenge(51, "A Real Goat Getter", "Hot Dog"),
    HeroicChallenge(52, "Woolly Bullies", "Ninjini"),
    HeroicChallenge(53, "The Great Pancake Slalom", "Chill"),
    HeroicChallenge(54, "Shoot First, Shoot Later", "Swarm"),
    HeroicChallenge(55, "The King's Breech", "Thumpback"),
)
ARENAS = (("Arena 1", 7), ("Arena 2", 7), ("Arena 3", 7))  # Arena_Challenge_200/201/215_000-006
# The chapters whose end opens them. Brock comes after 3 (his script); a walkthrough has the second after
# Kaos' Castle; the third is set in Molekin Mountain. Which arena is which number isn't seen in play.
ARENA_CHAPTERS = (4, 9, 12)
ELEMENTS = ("Air", "Earth", "Fire", "Water", "Magic", "Tech", "Life", "Undead")

# Upgrade tiers: 1-4 basic, 5-7 the chosen path, 8 the Soul Gem upgrade, 9 Wow Pow (Series 2 only).
BASE_TIERS = 8
WOW_POW_TIER = 9


# Where each pickup lies, for the logic (0.0.12; every chapter since 0.0.26). A pickup's needs are elements
# whose gate it lies behind, and "Giant" for a Feat of Strength or a Giant-only wall. Read from the levels'
# own data (2026-12-22: the ElementalWallController actors, the teleporters and doors past them, and where
# each pickup stands) and compared with a published walkthrough (darkspyro.net/giants). A need is left out
# only where both have the pickup outside the gate; where they differ or one is unclear it is kept (marked
# "kept"). Chests and hats are listed one entry per pickup: the game fills "Chest 1", "Chest 2"... in the
# order they are opened, so "Chest k" needs any k of them. A kind a chapter does not list here needs every
# zone of the chapter and a Giant.
NONE: tuple[str, ...] = ()
PICKUP_NEEDS: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "Time of the Giants": {
        "hat": (("Life",), ("Air",), ("Undead",)),  # Flower Fairy, Turban, Paper Fast Food
        "chest": (NONE, ("Giant",), ("Giant",), ("Air",)),  # Turtle Falls, Ancient Mines, Hungry Depths, Windy Work Site
        "soul_gem": (("Giant",),),
        # Below the first chain's ledge on the way, not behind the Undead gate (walked to in a play test, 0.0.28).
        # The way there has gates only a Giant can break (Dylan, 2026-12-22); every seed starts with one.
        "legendary_treasure": (("Giant",),),
        "story_scroll": (NONE,),
        "winged_sapphire": (("Giant",),),
        "luck_o_tron": (("Giant",),),
    },
    "Junkyard Isles": {
        "hat": (("Earth",), ("Fire",)),  # Police Siren (Under Mines), Biter (Boiling Cavern)
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Earth",)),  # The Cave, Hephaestus's Chain, Forgotten Reach, Under Mines
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Giant",),),
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (NONE,),
    },
    "Rumbletown": {
        "hat": (("Undead", "Giant"), ("Life", "Giant")),  # Pilgrim (Stink Breeze Point), Carrot (first Life gate): both behind a stone wall
        # Cavern of Echoing Nibbles, Weed Whisper Home, Loglifter's Secret Place, Lost Well
        "chest": (NONE, ("Life",), ("Giant",), ("Giant",)),
        "soul_gem": (NONE,),  # Sour Sink Lodge, off Bridge Belly Dumps
        "legendary_treasure": (NONE,),
        "story_scroll": (("Life",),),  # Quigley's Grotto
        "winged_sapphire": (("Life",),),  # Shadow Grove
        "luck_o_tron": (NONE,),
    },
    "Cutthroat Carnival": {
        "hat": (("Air",), ("Undead",)),  # Lampshade (Swirling Vista), Mariachi (Undead Wastes)
        "chest": (NONE, ("Giant",), ("Giant",), ("Undead", "Giant")),
        "soul_gem": (NONE,),
        "legendary_treasure": (NONE,),  # Batson's Summer House
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (("Giant",),),  # Pirate Prison
    },
    "Glacier Gully": {
        "hat": (("Magic",), ("Fire",)),  # Magical Happening, Phoenix Rising
        "chest": (NONE, ("Giant",), ("Fire",), ("Giant",)),  # Windy Reach, Chilled Bowl, Burnt Depths, Island of Ice
        "soul_gem": (NONE,),
        "legendary_treasure": (NONE,),
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (NONE,),
    },
    "Secret Vault of Secrets": {
        "hat": (("Tech",), NONE),  # Vault Inner Workings, Vault Access Area
        "chest": (("Tech",), ("Giant",), ("Giant",), ("Giant",)),
        "soul_gem": (("Giant",),),
        "legendary_treasure": (NONE,),
        "story_scroll": (("Giant",),),
        "winged_sapphire": (("Tech",),),
        "luck_o_tron": (("Giant",),),
    },
    "Wilikin Village": {
        "hat": (("Earth",), NONE),  # The Mud Flats, Evie's Puzzle Place
        "chest": (NONE, NONE, ("Giant",), ("Giant",)),
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Giant",),),
        "story_scroll": (NONE,),  # Planer Plateau, by the road past the Mud Flats' gate (walked in the test game, 2026-12-22)
        "winged_sapphire": (NONE,),
        "luck_o_tron": (("Giant",),),
    },
    "Troll Home Security": {
        "hat": (("Water",), ("Giant",)),  # Frightful Filtration Pools, Circle Run House
        "chest": (("Water",), ("Giant",), ("Giant",), ("Giant",)),
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Water",),),  # Secret Cave, behind Gurglefin
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (NONE,),
    },
    "Kaos' Castle": {
        "hat": (("Magic",), ("Giant",)),  # The Ethereal Ballroom, Forgotten Sepulcher
        "chest": (("Magic",), NONE, NONE, ("Giant",)),  # Ballroom, The Man Cave, The Aviary, Shackled Island
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Giant",),),  # the Dragon Engine
        "story_scroll": (NONE,),
        "winged_sapphire": (("Tech",),),  # Mechanized Whirlygig
        "luck_o_tron": (NONE,),
    },
    "Aerial Attack!": {
        # The Water gate leads to Fishy River Rapids, the Air gate to Freewind Flats.
        "hat": (("Water",), ("Air",)),
        "chest": (NONE, ("Water", "Giant"), ("Giant",), ("Water",)),
        "soul_gem": (("Air",),),
        "legendary_treasure": (("Air",),),
        "story_scroll": (("Water",),),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (("Air",),),
    },
    "Drill-X's Big Rig": {  # two wheels, one of them past the Earth gate: not listed
        "hat": (("Earth",), ("Life",)),  # Rock Works, Spore Works
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Giant",)),
        "soul_gem": (NONE,),
        "legendary_treasure": (("Giant",),),
        "story_scroll": (("Giant",),),
        "winged_sapphire": (NONE,),
    },
    "Molekin Mountain": {
        "hat": (("Undead",), ("Tech",)),  # The Cleft of Bone, The Mechinarium
        "chest": (("Giant",), ("Tech",), ("Giant",), ("Giant",)),
        "soul_gem": (("Tech",),),
        "legendary_treasure": (("Giant",),),  # Trappe Hut
        "story_scroll": (NONE,),
        "winged_sapphire": (("Tech",),),  # Razor Box
        "luck_o_tron": (("Giant",),),
    },
    # The Oracle has no gates.
    "The Autogyro Adventure": {
        "hat": (("Undead",), ("Water",)),  # Hidden Crypt, Neverending Falls
        "chest": (NONE, NONE, NONE, ("Undead",)),
        "soul_gem": (NONE,),
        "legendary_treasure": (NONE,),
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (NONE,),
    },
    "Lost City of Arkus": {
        "hat": (("Water",), ("Fire",)),  # Water Cliff Terrace, Batterson's Stovetop
        "chest": (("Fire",), ("Giant",), ("Giant",), ("Magic",)),
        "soul_gem": (("Giant",),),
        "legendary_treasure": (("Giant",),),
        "story_scroll": (("Giant",),),  # Azure Slide: its teleporter is behind a stone wall below the arena, not past the Water gate
        "winged_sapphire": (("Fire",),),
        "luck_o_tron": (NONE,),
    },
    "Bringing Order to Chaos!": {
        "hat": (("Magic",), ("Earth", "Giant")),  # Magician's Lighthouse, Golem's Retreat
        "chest": (("Giant",), ("Giant",), ("Magic",), ("Giant",)),
        "soul_gem": (NONE,),
        "legendary_treasure": (("Giant",),),
        "story_scroll": (NONE,),
        "winged_sapphire": (NONE,),
        "luck_o_tron": (("Giant",),),
    },
    # The adventure packs. Darklight Crypt's one gate has no element icon in the data; the game asks for Fire there.
    "Darklight Crypt": {
        "hat": (("Fire",), NONE),  # The Dark Labyrinth, Hidden Nook
        "chest": (("Fire",),),  # The Dark Labyrinth
        "story_scroll": (NONE,),
    },
    "Empire of Ice": {
        "hat": (("Undead",), ("Giant",)),  # Santa Hat, Cossack Hat
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Giant",)),
        "story_scroll": (("Giant",),),
    },
    "Pirate Seas": {
        "hat": (("Life",), ("Giant",)),  # Training Grounds, the other
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Life",)),
        "story_scroll": (("Giant",),),
    },
    "Dragon's Peak": {
        "hat": (("Air",), ("Giant",)),  # Winged Hat (Obstacle Course, by the teleporter behind the gate), Royal Crown
        "chest": (("Giant",), ("Giant",), ("Giant",), ("Giant",)),
        "story_scroll": (("Giant",),),
    },
}

# What the Skystones opponents need, each in SKYSTONES' order, as PICKUP_NEEDS (0.0.26). A chapter not
# listed: all its opponents stand outside its gates.
SKYSTONES_NEEDS: dict[str, tuple[tuple[str, ...], ...]] = {
    "Rumbletown": (("Life",), ("Undead",)),  # Quigley (Quigley's Grotto, past the Life gate), Spooooky (Stink Breeze Point)
    "Glacier Gully": (("Fire",),),  # Smoltergeist, in Burnt Depths
    "Troll Home Security": (("Water",), NONE),  # Gurglefin, in Secret Cave
}

# Pickups that the ids have but the level does not hold: the adventure packs' Legendary Treasures are only
# unplaced templates in the levels' data, and the walkthrough has none either. No location and no item (0.0.26).
NOT_IN_LEVEL = frozenset({("Empire of Ice", "legendary_treasure"), ("Pirate Seas", "legendary_treasure")})


# Chests found in 0.0.26 in the levels' data, after their chapters had ids for fewer: the number that had one
# before 0.0.27. The others' ids come last (locations.py).
FIRST_CHESTS = {"Junkyard Isles": 3, "Rumbletown": 3, "Troll Home Security": 3, "Drill-X's Big Rig": 1, "Dragon's Peak": 1}


def late_chests(c: Chapter) -> range:
    return range(FIRST_CHESTS.get(c.name, c.chests) + 1, c.chests + 1)


# The chapter whose Legendary Treasure is the ship part with this id, in the Dread-Yacht's ship menu ("check
# id" of the game's Legendary Treasure macro; 16-18 are the parts the ship starts with). From the disc's
# Ship_Part_<id> models: engines, mastheads, paints and roofs, each in the order propeller, dragon, skull,
# eagle. Part 1 is the Dragon Engine for certain: the only one of the type Hatterson's door looks for. The
# paints go by their names instead (the pickup's text in each chapter against the menu's, 0.0.28):
# Starry Night, Floral Reef, Stripes Ahoy, Fire Sail.
SHIP_PARTS = (11, 9, 15, 7, 14, 16, 4, 12, 1, 5, 6, 8, 2, 13, 10, 3)


def has_treasure(c: Chapter) -> bool:
    return bool(c.legendary_treasures) and (c.name, "legendary_treasure") not in NOT_IN_LEVEL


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
# On the Dread-Yacht both shops have all of their hats from the first visit on, but Hatterson's door (the
# Galley) opens only with the Dragon Engine on the ship, Kaos' Castle's Legendary Treasure ("Galley_Blocker"
# in Level_Hub_2_Stage_1-4, read 2026-12-22). The ship menu, there in all four, offers it once its item arrived.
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
