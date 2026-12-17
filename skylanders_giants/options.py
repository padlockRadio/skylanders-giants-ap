from dataclasses import dataclass

from Options import (Choice, DeathLink, DefaultOnToggle, OptionGroup, PerGameCommonOptions, Range, TextChoice, Toggle,
                     Visibility)

# Options whose checks or effects GiantsRecomp doesn't have yet. They are hidden (not in the options
# file or on the website), and generation turns them off with a warning if a YAML still sets them.
NOT_IN_GAME_YET = Visibility.none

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
    """Legendary Treasures needed for the Legendary Treasures goal: the items of the 16 story chapters'
    treasures (the adventure packs' treasures are items too, but don't count)."""
    display_name = "Legendary Treasures Needed"
    range_start = 1
    range_end = 16
    default = 12


class SkylandersForKaos(Range):
    """Different Skylanders (characters) you need before the final chapter is in logic. Logic only: the
    game doesn't stop you from playing it earlier."""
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
    (e.g. "Pop Fizz" or "Spyro (Series 2)"), or "any": picked at random among the ones whose elements
    open the most pickups in the early chapters."""
    display_name = "Starting Skylander 1"
    option_any = 0
    default = 0


class StartingSkylander2(TextChoice):
    """The second of the two Skylanders you start with: any Giants-release figure by its exact name,
    or "any", picked as for the first. Never the same figure as the first."""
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
    visibility = NOT_IN_GAME_YET


class UpgradeProgression(Choice):
    """What one chain of upgrade tiers covers (with Upgradesanity on).
    Progressive Upgrades: every figure at once.
    Progressive Characters: one character, including all its variants."""
    display_name = "Upgrade Progression"
    visibility = NOT_IN_GAME_YET
    option_progressive_upgrades = 0
    option_progressive_characters = 1
    default = 1


class GoldXpBoosts(Range):
    """How many of the filler items (in percent) are Gold and XP Boosts instead of gold or XP.
    Each Boost received raises all gold and XP the game gives by 1%, for every Skylander."""
    display_name = "Gold and XP Boosts"
    range_start = 0
    range_end = 100
    default = 0


class Chestsanity(Toggle):
    """Every treasure chest is a check (up to 4 a chapter). The game reports them; not yet confirmed in play."""
    display_name = "Chestsanity"


class Heroicsanity(Toggle):
    """Every Heroic Challenge is a check."""
    display_name = "Heroicsanity"
    visibility = NOT_IN_GAME_YET


class Arenasanity(Toggle):
    """Every Brock's Arena challenge is a check."""
    display_name = "Arenasanity"
    visibility = NOT_IN_GAME_YET


class Stonesanity(Toggle):
    """Beating every Skystones player is a check."""
    display_name = "Stonesanity"
    visibility = NOT_IN_GAME_YET


class Achievementsanity(Toggle):
    """The game's 45 achievements are checks. The ones that take skill, luck or a long grind (Nightmare,
    no-damage runs, Skystones tricks, level 15, 65,000 treasure) only ever hold filler."""
    display_name = "Achievementsanity"


class HiddenDeathLink(DeathLink):
    """Not in the game or the client yet."""
    visibility = NOT_IN_GAME_YET


class TracedHats(Toggle):
    """12 more hats as checks: the second hat of Rumbletown, Cutthroat Carnival, Drill-X's Big Rig,
    Molekin Mountain, The Oracle, Lost City of Arkus, Bringing Order to Chaos!, Empire of Ice, Pirate Seas
    and Darklight Crypt, and the second and third of Time of the Giants. The game itself doesn't report
    these yet: the client reads them from the game's log, so they need `archipelago_script_trace = true`
    in giantsrecomp.toml and the client told where the game's logs folder is (/logs)."""
    display_name = "Traced Hats"


class SandboxedFigures(DefaultOnToggle):
    """No figure, physical or digital, ever has data written back. Each world keeps its own copy of
    every figure, made when it is first scanned, and the game reads and writes only that copy."""
    display_name = "Sandboxed Figures"
    visibility = NOT_IN_GAME_YET


class SandboxStart(Choice):
    """How a sandboxed copy starts. Either way it is cut down to the seed's limits (level cap,
    upgrade tiers, hats) when loaded, and refreshed from the toy when scanned again after a limit rises."""
    display_name = "Sandbox Start"
    visibility = NOT_IN_GAME_YET
    option_fresh = 0
    option_from_toy = 1
    default = 0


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
    gold_xp_boosts: GoldXpBoosts
    chestsanity: Chestsanity
    heroicsanity: Heroicsanity
    arenasanity: Arenasanity
    stonesanity: Stonesanity
    achievementsanity: Achievementsanity
    traced_hats: TracedHats
    sandboxed_figures: SandboxedFigures
    sandbox_start: SandboxStart
    death_link: HiddenDeathLink


option_groups = [
    OptionGroup("Figures", [FigurePool, Variants, StartingGiant, StartingSkylander1, StartingSkylander2]),
    OptionGroup("Progression", [ChapterUnlocks, LevelCap, GoldXpBoosts]),
    OptionGroup("Sanities", [Chestsanity, Achievementsanity, TracedHats]),
]

# The option names of NOT_IN_GAME_YET, and the value generation sets them to.
NOT_IN_GAME_OFF = {"upgradesanity": 0, "heroicsanity": 0, "arenasanity": 0, "stonesanity": 0,
                   "sandboxed_figures": 0, "death_link": 0}
