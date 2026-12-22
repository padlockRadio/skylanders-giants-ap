from dataclasses import dataclass

from Options import (Choice, DefaultOnToggle, OptionGroup, PerGameCommonOptions, Range, TextChoice, Toggle,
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
    All Compatible: every figure Giants can use, including the Spyro's Adventure (Series 1) figures,
    magic items and adventure packs.
    Giants Releases: only figures released alongside Giants, including the Series 2 Skylanders."""
    display_name = "Figure Pool"
    # All Compatible first (0.0.12): the options page lists choices by value. The client and the game
    # read the option by name, so the swapped numbers change nothing else.
    option_all_compatible = 0
    option_giants_releases = 1
    default = 0


class Variants(Toggle):
    """If enabled, S1 and S2 variants are treated as individual Figures to be unlocked. Variants with no
    in-game differences are unlocked with their respective base figure.
    If disabled, only base figures are items. Unlocking the base unlocks variants."""
    display_name = "Variants as Items"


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
    (e.g. "Pop Fizz" or "Spyro (Series 2)"), or "any": picked at random."""
    display_name = "Starting Skylander 1"
    option_any = 0
    default = 0


class StartingSkylander2(TextChoice):
    """The second of the two Skylanders you start with: any Giants-release figure by its exact name,
    or "any", picked as for the first. Never the same figure as the first."""
    display_name = "Starting Skylander 2"
    option_any = 0
    default = 0


class TeamSize(Range):
    """Team Size per Level: in a level, each player can put on at most this many different Skylanders
    (0: no limit). The portal menu's own option, held by the slot while it plays."""
    display_name = "Team Size per Level"
    range_start = 0
    range_end = 6
    default = 0


class HatCap(DefaultOnToggle):
    """Skylanders can only wear hats you've received, found in levels or sold in shops alike. A Skylander
    that joins wearing a hat you haven't received has it taken off. Not yet confirmed in play."""
    display_name = "Hat Cap"


class LevelCap(Toggle):
    """Skylanders can't level past a cap that starts at 5 and rises by 2 with each Level Cap Increase item."""
    display_name = "Level Cap"


class UpgradeCap(DefaultOnToggle):
    """Upgrades a figure already owns are switched off until their Progressive Upgrade or Soul Gem item
    (with Upgradesanity, Wow Pow item too) arrives, in the shop and in play. The figure keeps them; they
    come back once received."""
    display_name = "Upgrade Cap"


class Upgradesanity(Toggle):
    """Each upgrade a character first owns is a check: Upgrade 1-4 basic, Upgrade 5-7 the path chosen
    (either path), the Soul Gem Upgrade and Wow Pow (Series 2 figures).
    An upgrade a figure already owns sends its check once its item has arrived, the next time the figure
    is played.
    With or without this, the shop sells Upgrade 1-7 only once that many Progressive Upgrade items arrived
    (a locked one shows a padlock), and the Soul Gem Upgrade once Soul Gem (character) arrived.
    Two kinds of items are only in the seed with this on: Wow Pow (character), which opens Wow Pow, and
    Soul Gem (character) for characters from Spyro's Adventure, who have no gem to find in Giants. With this
    off, the game sells those upgrades as usual."""
    display_name = "Upgradesanity"


class UpgradeProgression(Choice):
    """What one chain of Progressive Upgrade items covers.
    Progressive Upgrades: every figure at once (7 items).
    Progressive Characters: one character, including all its variants (7 items each). Needs Upgradesanity,
    whose checks make room for that many items; without it, Progressive Upgrades is used."""
    display_name = "Upgrade Progression"
    option_progressive_upgrades = 0
    option_progressive_characters = 1
    default = 1


class GoldXpBoosts(Range):
    """Filler is Gold (100, 250 or 500), XP (500) and Gold and XP Boosts. This sets how many of the
    filler items, in percent, are Boosts; the rest are gold and XP. Each Boost received raises all gold
    and XP the game gives by 1%, for every Skylander."""
    display_name = "Gold and XP Boosts"
    range_start = 0
    range_end = 100
    default = 0


class Chestsanity(Toggle):
    """Every treasure chest is a check (up to 4 a chapter). The game reports them; not yet confirmed in play.
    If disabled, only as many chests are checks as the seed needs to hold all its items."""
    display_name = "Chestsanity"


class Heroicsanity(Toggle):
    """Winning a Heroic Challenge for the first time in this game is a check: 45 of them, each once, whoever
    wins it. What a Skylander won before doesn't count, and one that already has the reward can still win the
    check. Most challenges open once their character's Giants figure was on the portal; Auric sells four."""
    display_name = "Heroicsanity"


class Arenasanity(Toggle):
    """Every Brock's Arena challenge is a check."""
    display_name = "Arenasanity"
    visibility = NOT_IN_GAME_YET


class Stonesanity(Toggle):
    """Beating a Skystones opponent for the first time is a check: 24 of them, 23 in the chapters and Dreadbeard
    on the Dread-Yacht. They only play once you won your first stones in Chapter 4."""
    display_name = "Stonesanity"


class Achievementsanity(Toggle):
    """The game's 45 achievements are checks. The ones that take skill, luck or a long grind (Nightmare,
    no-damage runs, Skystones tricks, level 15, 65,000 treasure) only ever hold filler.
    If disabled, the others are still checks when the treasure chests aren't enough to hold all items."""
    display_name = "Achievementsanity"


class DeathLinkSend(Choice):
    """Death Link: what this game sends to everyone with Death Link on.
    Figure Death: whenever a Skylander dies.
    Game Over: when every Skylander is down and you restart the chapter."""
    display_name = "Death Link Send"
    option_off = 0
    option_figure_death = 1
    option_game_over = 2
    default = 0


class DeathLinkReceive(Choice):
    """Death Link: what a death from someone else does here.
    Figure Death: the Skylander you're playing dies.
    Game Over: the chapter restarts."""
    display_name = "Death Link Receive"
    visibility = NOT_IN_GAME_YET
    option_off = 0
    option_figure_death = 1
    option_game_over = 2
    default = 0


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
    hat_cap: HatCap
    level_cap: LevelCap
    upgradesanity: Upgradesanity
    upgrade_progression: UpgradeProgression
    gold_xp_boosts: GoldXpBoosts
    chestsanity: Chestsanity
    heroicsanity: Heroicsanity
    arenasanity: Arenasanity
    stonesanity: Stonesanity
    achievementsanity: Achievementsanity
    sandboxed_figures: SandboxedFigures
    sandbox_start: SandboxStart
    team_size: TeamSize
    upgrade_cap: UpgradeCap
    death_link_send: DeathLinkSend
    death_link_receive: DeathLinkReceive


option_groups = [
    OptionGroup("Figures", [FigurePool, Variants, StartingGiant, StartingSkylander1, StartingSkylander2]),
    OptionGroup("Progression", [LevelCap, HatCap, GoldXpBoosts, TeamSize]),
    OptionGroup("Sanities", [Chestsanity, Heroicsanity, Stonesanity, Achievementsanity, Upgradesanity, UpgradeProgression, UpgradeCap]),
    OptionGroup("Death Link", [DeathLinkSend]),
]

# The option names of NOT_IN_GAME_YET, and the value generation sets them to.
NOT_IN_GAME_OFF = {"arenasanity": 0, "sandboxed_figures": 0, "death_link_receive": 0}
