"""The game's 45 Xbox 360 achievements (ids 200-244, from its own XDBF table as the game writes it to
Pictures\\Giants\\achievements.txt), for Achievementsanity. Each is a check named "Achievement: <name>";
`kind` and `arg` say what it needs, `hard` marks the ones that take skill, luck or a long grind
(they only ever hold filler). The game's own count of collected things doesn't include pickups, which are
only checks, so the mod sends the kinds of COUNTS_ITEMS itself once the items arrived (0.0.27)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Achievement:
    id: int
    name: str
    kind: str  # chapter, chapter_clear, chapter_giant, final, element_any, elements_all, heroic, arena,
    #            arenas_all, soul_gems, treasures, scrolls, hats, max_level, upgrades, late
    arg: int = 0
    hard: bool = False


COUNTS_ITEMS = ("soul_gems", "treasures", "scrolls", "hats")  # kinds
SOUL_SURFER = ("Tree Rex", "Jet-Vac")  # whose Soul Gems Soul Surfer asks for

ACHIEVEMENTS = (
    Achievement(200, "Rumbletown Ranger", "chapter", 3),
    Achievement(201, "Skystones Superstar", "chapter", 4),
    Achievement(202, "Glacier Great", "chapter", 5),
    Achievement(203, "Vault Victor", "chapter", 6),
    Achievement(204, "Wilikin Winner", "chapter", 7),
    Achievement(205, "Security Breacher", "chapter", 8),
    Achievement(206, "King of the Castle", "chapter", 9),
    Achievement(207, "Sky Survivor", "chapter", 10),
    Achievement(208, "Drill-X Defeator", "chapter", 11),
    Achievement(209, "Molekin Liberator", "chapter", 12),
    Achievement(210, "Trial Taker", "chapter", 13),
    Achievement(211, "Copter Captain", "chapter", 14),
    Achievement(212, "Arkus Adventurer", "chapter", 15),
    Achievement(213, "Savior of Skylands!", "final"),
    Achievement(214, "Nightmare Avenger", "final", hard=True),
    Achievement(215, "Completionist", "chapter_clear", 1),  # 3 stars on any level
    Achievement(216, "Elemental Explorer", "element_any", 1),
    Achievement(217, "A New Hero", "heroic"),
    Achievement(218, "1 and 0", "arena"),
    Achievement(219, "Great Gladiator!", "arenas_all"),
    Achievement(220, "Elemental Enthusiast", "elements_all", 1),
    Achievement(221, "Chain Champ", "chapter_giant", 2),
    Achievement(222, "Log Lifter", "chapter_giant", 3),
    Achievement(223, "Skystone Sampler", "chapter_clear", 4),
    Achievement(224, "Snowman Slammer", "chapter_clear", 5),
    Achievement(225, "Autogyro Pyrotechnician", "chapter_clear", 6),
    Achievement(226, "Talker in a Strange Land", "chapter_clear", 7),
    Achievement(227, "Cannon Confounder", "chapter_clear", 8, hard=True),
    Achievement(228, "Kaos Buster", "chapter_clear", 9),
    Achievement(229, "Mine Menace", "chapter_clear", 10),
    Achievement(230, "Pipe Petard", "chapter_clear", 11),
    Achievement(231, "Hut Wrecker", "chapter_giant", 12),
    Achievement(232, "Column Crusher", "chapter_clear", 13),
    Achievement(233, "Pedal to the Metal", "chapter_clear", 14),
    Achievement(234, "Freebot Isn't Free", "chapter_clear", 15),
    Achievement(235, "Keepin' Cool", "chapter_clear", 16, hard=True),
    Achievement(236, "Skystones Strategist", "chapter", 4, hard=True),
    Achievement(237, "Clean Jersey", "late", hard=True),
    Achievement(238, "Soul Surfer", "soul_gems"),  # SOUL_SURFER
    Achievement(239, "Seeker Adept", "treasures", 10),
    Achievement(240, "Hint Scholar", "scrolls", 10),
    Achievement(241, "Fashionista", "hats", 10),
    Achievement(242, "To the Max", "max_level", hard=True),
    Achievement(243, "Upgrade Uniter", "upgrades", hard=True),
    Achievement(244, "Spend That Loot!", "late", hard=True),
)


def achievement_location(a: Achievement) -> str:
    return f"Achievement: {a.name}"
