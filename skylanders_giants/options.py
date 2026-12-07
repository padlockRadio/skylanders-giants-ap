from dataclasses import dataclass

from Options import Choice, DeathLink, DefaultOnToggle, OptionGroup, PerGameCommonOptions, Range, TextChoice, Toggle

GIANTS = ("Bouncer", "Crusher", "Eye-Brawl", "Hot Head", "Ninjini", "Swarm", "Thumpback", "Tree Rex")


class Goal(Choice):
    """What finishes your game.
    Kaos: finish Chapter 16, Bringing Order to Chaos!
    Legendary Treasures: collect the number of Legendary Treasures set below."""
    display_name = "Goal"
    option_kaos = 0
    option_legendary_treasures = 1
    default = 0


class LegendaryTreasuresNeeded(Range):
    """Legendary Treasures needed for the Legendary Treasures goal."""
    display_name = "Legendary Treasures Needed"
    range_start = 1
    range_end = 16
    default = 12


class SkylandersForKaos(Range):
    """Different Skylanders (characters) you need before the final chapter is in logic."""
    display_name = "Skylanders Needed for Kaos"
    range_start = 3
    range_end = 24
    default = 12


class FigurePool(Choice):
    """Which figures are items.
    Giants Releases: only figures released alongside Giants, including the Series 2 Skylanders.
    All Compatible: also the Spyro's Adventure (Series 1) figures, magic items and adventure packs."""
    display_name = "Figure Pool"
    option_giants_releases = 0
    option_all_compatible = 1
    default = 0


class Variants(Toggle):
    """Add variants that look or play differently in the game (LightCore, Legendary, alternate models)
    as their own items. Paint-only variants (metallic, flocked, glow-in-the-dark and other chase paints)
    look like their base figure in the game, so they are never items: scanning one counts as its base.
    A variant and its base form are separate items: unlocking one never unlocks the other."""
    display_name = "Variants"


class StartingGiant(Choice):
    """The Giant you start with. Pick one by name, or random."""
    display_name = "Starting Giant"
    option_bouncer = 0
    option_crusher = 1
    option_eye_brawl = 2
    option_hot_head = 3
    option_ninjini = 4
    option_swarm = 5
    option_thumpback = 6
    option_tree_rex = 7
    default = "random"


class StartingSkylander1(TextChoice):
    """The first of the two Skylanders you start with: any Giants-release figure by its exact name
    (e.g. "Pop Fizz" or "Spyro (Series 2)"), or random."""
    display_name = "Starting Skylander 1"
    option_any = 0
    default = 0


class StartingSkylander2(TextChoice):
    """The second of the two Skylanders you start with: any Giants-release figure by its exact name,
    or random. Random never repeats a starting figure."""
    display_name = "Starting Skylander 2"
    option_any = 0
    default = 0


class ChapterUnlocks(DefaultOnToggle):
    """Chapters 2-16 are items. Off: chapters open in the game's own order."""
    display_name = "Chapter Unlocks"


class LevelCap(Toggle):
    """Skylanders can't level past a cap that starts at 5 and rises by 2 with each Level Cap Increase item."""
    display_name = "Level Cap"


class Upgradesanity(Toggle):
    """Each upgrade bought from Persephone is a check, and upgrade tiers are progressive items:
    Tier 1-4 basic, 5-7 the chosen path (a tier opens on both paths), 8 Soul Gem, 9 Wow Pow."""
    display_name = "Upgradesanity"


class UpgradeProgression(Choice):
    """What one chain of upgrade tiers covers (with Upgradesanity on).
    Progressive Upgrades: every figure at once.
    Progressive Characters: one character, including all its variants.
    Progressive Variants: one figure; each variant has its own chain."""
    display_name = "Upgrade Progression"
    option_progressive_upgrades = 0
    option_progressive_characters = 1
    option_progressive_variants = 2
    default = 1


class Chestsanity(Toggle):
    """Every treasure chest is a check."""
    display_name = "Chestsanity"


class Heroicsanity(Toggle):
    """Every Heroic Challenge is a check."""
    display_name = "Heroicsanity"


class Arenasanity(Toggle):
    """Every Brock's Arena challenge is a check."""
    display_name = "Arenasanity"


class Stonesanity(Toggle):
    """Beating every Skystones player is a check."""
    display_name = "Stonesanity"


class Starsanity(Toggle):
    """Finishing a chapter with all 3 stars is a check."""
    display_name = "Starsanity"


class Achievementsanity(Toggle):
    """The game's 45 achievements are checks. The ones that take skill, luck or a long grind (Nightmare,
    no-damage runs, Skystones tricks, level 15, 65,000 treasure) only ever hold filler. Upgrade Uniter is
    left out while Upgradesanity is on."""
    display_name = "Achievementsanity"


class SandboxedFigures(DefaultOnToggle):
    """No figure, physical or digital, ever has data written back. Each world keeps its own copy of
    every figure, made when it is first scanned, and the game reads and writes only that copy."""
    display_name = "Sandboxed Figures"


class SandboxStart(Choice):
    """How a sandboxed copy starts. Either way it is cut down to the seed's limits (level cap,
    upgrade tiers, hats) when loaded, and refreshed from the toy when scanned again after a limit rises."""
    display_name = "Sandbox Start"
    option_fresh = 0
    option_from_toy = 1
    default = 0


class ElementalGatesInLogic(DefaultOnToggle):
    """Elemental zones need a Skylander of that element in logic."""
    display_name = "Elemental Gates in Logic"


class FeatsOfStrengthInLogic(DefaultOnToggle):
    """Feats of Strength need a Giant in logic."""
    display_name = "Feats of Strength in Logic"


@dataclass
class SkylandersGiantsOptions(PerGameCommonOptions):
    goal: Goal
    legendary_treasures_needed: LegendaryTreasuresNeeded
    skylanders_for_kaos: SkylandersForKaos
    figure_pool: FigurePool
    variants: Variants
    starting_giant: StartingGiant
    starting_skylander_1: StartingSkylander1
    starting_skylander_2: StartingSkylander2
    chapter_unlocks: ChapterUnlocks
    level_cap: LevelCap
    upgradesanity: Upgradesanity
    upgrade_progression: UpgradeProgression
    chestsanity: Chestsanity
    heroicsanity: Heroicsanity
    arenasanity: Arenasanity
    stonesanity: Stonesanity
    starsanity: Starsanity
    achievementsanity: Achievementsanity
    sandboxed_figures: SandboxedFigures
    sandbox_start: SandboxStart
    elemental_gates_in_logic: ElementalGatesInLogic
    feats_of_strength_in_logic: FeatsOfStrengthInLogic
    death_link: DeathLink


option_groups = [
    OptionGroup("Figures", [FigurePool, Variants, StartingGiant, StartingSkylander1, StartingSkylander2]),
    OptionGroup("Progression", [ChapterUnlocks, LevelCap, Upgradesanity, UpgradeProgression]),
    OptionGroup("Sanities", [Chestsanity, Heroicsanity, Arenasanity, Stonesanity, Starsanity, Achievementsanity]),
    OptionGroup("Figure Data", [SandboxedFigures, SandboxStart]),
]
