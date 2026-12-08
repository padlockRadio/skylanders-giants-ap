"""Skylanders Giants for Archipelago.

The game runs through a fork of GiantsRecomp (the native Windows port of the Xbox 360 version). The
Skylanders Giants Client (client.py, in the Archipelago Launcher) connects it to the server through
files in the game's Archipelago folder. See docs/setup_en.md.
"""
from typing import Any, ClassVar

from BaseClasses import ItemClassification, LocationProgressType, Region, Tutorial
from Options import OptionError
from rule_builder.rules import CanReachLocation, Has, HasAny, HasFromList, Rule, True_
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch as launch_component

from .data.achievements import ACHIEVEMENTS, achievement_location
from .data.levels import ARENAS, PACKS, STORY, Chapter
from .items import (
    CHAPTER_UNLOCKS, FIGURES, FIGURES_BY_NAME, PAINT_ONLY_BASE, FILLER, GAME, GLOBAL_UPGRADE, ITEM_GROUPS, ITEM_NAME_TO_ID,
    LEVEL_CAP_ITEM, LEVEL_CAP_ITEMS, LEVEL_CAP_START, LEVEL_CAP_STEP, MAX_TIERS, Figure, SkylandersGiantsItem,
    classification, hat_item, legendary_treasure_item, upgrade_item, upgrade_slots,
)
from .locations import (
    ARENA_LOCATIONS, HEROIC_LOCATIONS, HUB, HUB_SKYSTONES_LOCATIONS, LOCATION_NAME_TO_ID, SkylandersGiantsLocation,
    chapter_locations, upgrade_locations,
)
from .options import GIANTS, SkylandersGiantsOptions, option_groups

VICTORY = "Victory"


def launch_client(*args: str) -> None:
    from .client import launch
    launch_component(launch, name="SkylandersGiantsClient", args=args)


components.append(Component("Skylanders Giants Client", func=launch_client, component_type=Type.CLIENT))


class SkylandersGiantsWeb(WebWorld):
    theme = "ocean"
    option_groups = option_groups
    tutorials = [Tutorial(
        "Setup Guide",
        "How to set up Skylanders Giants for Archipelago with GiantsRecomp.",
        "English",
        "setup_en.md",
        "setup/en",
        ["padlockRadio"],
    )]


class SkylandersGiantsWorld(World):
    """Skylanders Giants (2012): Flynn's Dread-Yacht, the Giants and Kaos' Arkeyan King. Every figure,
    chapter and upgrade can be somewhere in the multiworld."""

    game = GAME
    web = SkylandersGiantsWeb()
    options_dataclass = SkylandersGiantsOptions
    options: SkylandersGiantsOptions
    item_name_to_id: ClassVar[dict[str, int]] = ITEM_NAME_TO_ID
    location_name_to_id: ClassVar[dict[str, int]] = LOCATION_NAME_TO_ID
    item_name_groups = ITEM_GROUPS
    topology_present = False

    pool_figures: list[Figure]
    starting_figures: list[Figure]

    # Generation ----------------------------------------------------------------------------------

    def generate_early(self) -> None:
        o = self.options
        all_compatible = o.figure_pool == o.figure_pool.option_all_compatible
        self.pool_figures = [
            f for f in FIGURES
            if (all_compatible or f.giants_release) and (o.variants or not f.is_variant)
        ]
        self.starting_figures = []
        self._pick_start()
        self.chapters: list[Chapter] = list(STORY) + (list(PACKS) if all_compatible else [])

    def _named_figure(self, option, value: str, allowed: list[Figure]) -> Figure:
        by_lower = {f.name.lower(): f for f in allowed}
        figure = by_lower.get(value.replace("_", " ").lower()) or by_lower.get(value.lower())
        if not figure:
            raise OptionError(f"{self.player_name}: {option.display_name} '{value}' is not a Giants-release "
                              f"Skylander in the figure pool.")
        return figure

    def _pick_start(self) -> None:
        o = self.options
        giant = FIGURES_BY_NAME[GIANTS[o.starting_giant.value]]
        self.starting_figures.append(giant)
        candidates = [f for f in self.pool_figures
                      if f.kind == "skylander" and f.giants_release and not f.giant and not f.is_variant]
        for option in (o.starting_skylander_1, o.starting_skylander_2):
            value = option.value if isinstance(option.value, str) else ""
            if not value or value.lower() in ("any", "random"):
                left = [f for f in candidates if f not in self.starting_figures]
                # Chapter 1's elemental zones first, so its pickups are open from the start: without
                # them the first sphere is a handful of locations and fill can fail.
                covered = {f.element for f in self.starting_figures}
                needed = [f for f in left if f.element in STORY[0].zones and f.element not in covered]
                figure = self.random.choice(needed or left)
            else:
                figure = self._named_figure(option, value, [f for f in self.pool_figures
                                                            if f.kind == "skylander" and f.giants_release])
                if figure in self.starting_figures:
                    raise OptionError(f"{self.player_name}: {figure.name} is chosen as a starting figure twice.")
            self.starting_figures.append(figure)

    # Regions and locations -----------------------------------------------------------------------

    def _owned(self) -> list[Figure]:
        return self.pool_figures

    def element_rule(self, element: str) -> Rule:
        return HasAny(*(f.name for f in self._owned() if f.element == element))

    def giant_rule(self) -> Rule:
        return HasAny(*(f.name for f in self._owned() if f.giant))

    def chapter_rule(self, c: Chapter) -> Rule:
        rule: Rule = True_()
        if c.pack:
            rule = rule & Has(c.pack)
        elif c.number > 1 and self.options.chapter_unlocks:
            rule = rule & Has(f"Chapter Unlock: {c.name}")
        if self.options.level_cap and c.number:
            cap = min(15, LEVEL_CAP_START + LEVEL_CAP_STEP * ((c.number - 1) // 3))
            needed = (cap - LEVEL_CAP_START) // LEVEL_CAP_STEP
            if needed:
                rule = rule & Has(LEVEL_CAP_ITEM, needed)
        return rule

    def full_clear_rule(self, c: Chapter) -> Rule:
        """Until each pickup's area is mapped, every pickup beyond the main path conservatively needs
        every elemental zone of its chapter and a Giant (Feats of Strength). Always in logic."""
        rule: Rule = True_()
        for element in c.zones:
            rule = rule & self.element_rule(element)
        return rule & self.giant_rule()

    def _add(self, region: Region, name: str, rule: Rule | None = None) -> SkylandersGiantsLocation:
        location = SkylandersGiantsLocation(self.player, name, LOCATION_NAME_TO_ID[name], region)
        region.locations.append(location)
        if rule is not None:
            self.set_rule(location, rule)
        return location

    def create_regions(self) -> None:
        o = self.options
        menu = Region("Menu", self.player, self.multiworld)
        hub = Region(HUB, self.player, self.multiworld)
        self.multiworld.regions += [menu, hub]
        menu.connect(hub)

        for c in self.chapters:
            region = Region(c.name, self.player, self.multiworld)
            self.multiworld.regions.append(region)
            self.create_entrance(hub, region, self.chapter_rule(c))
            kinds = chapter_locations(c)
            clear = self.full_clear_rule(c)
            for name in kinds["complete"]:
                self._add(region, name)
            for kind in ("soul_gem", "legendary_treasure", "story_scroll", "winged_sapphire", "luck_o_tron", "hat"):
                for name in kinds[kind]:
                    self._add(region, name, clear)
            if o.chestsanity:
                for name in kinds["chest"]:
                    self._add(region, name, clear)
            if o.stonesanity:
                for name in kinds["skystones"]:
                    self._add(region, name)

        if o.stonesanity:
            for name in HUB_SKYSTONES_LOCATIONS:
                self._add(hub, name)
        # Heroic Challenges and Brock's Arena open as the story goes on on the Dread-Yacht. Until their
        # exact unlock points are read from the game, each needs a chapter of matching progress.
        if o.heroicsanity:
            for k, name in enumerate(HEROIC_LOCATIONS):
                self._add(hub, name, self._story_progress(min(16, 2 + k // 3)))
        if o.arenasanity:
            per_arena = ARENAS[0][1]
            for k, name in enumerate(ARENA_LOCATIONS):
                self._add(hub, name, self._story_progress(4 * (k // per_arena + 1)))
        if o.upgradesanity:
            self._create_upgrade_locations(hub)
        if o.achievementsanity:
            self._create_achievement_locations(hub)

        final = STORY[-1]
        victory = SkylandersGiantsLocation(self.player, "Kaos Defeated", None, self.multiworld.get_region(final.name, self.player))
        victory.place_locked_item(SkylandersGiantsItem(VICTORY, ItemClassification.progression, None, self.player))
        victory.parent_region.locations.append(victory)
        need = min(o.skylanders_for_kaos.value, len([f for f in self.pool_figures if f.kind == "skylander"]))
        self.set_rule(victory, HasFromList(*(f.name for f in self.pool_figures if f.kind == "skylander"), count=need))

    def _story_progress(self, chapter_number: int) -> Rule:
        return CanReachLocation(f"{STORY[chapter_number - 1].name}: Complete", parent_region_name=STORY[chapter_number - 1].name)

    def _reach(self, location: str, region: str) -> Rule:
        return CanReachLocation(location, parent_region_name=region)

    def _create_achievement_locations(self, hub: Region) -> None:
        o = self.options
        region = lambda n: self.multiworld.get_region(STORY[n - 1].name, self.player)  # noqa: E731
        skylanders = [f.name for f in self.pool_figures if f.kind == "skylander"]
        kaos = HasFromList(*skylanders, count=min(o.skylanders_for_kaos.value, len(skylanders)))
        for a in ACHIEVEMENTS:
            name = achievement_location(a)
            if a.kind == "chapter":
                where, rule = region(a.arg), None
            elif a.kind == "chapter_clear":
                where, rule = region(a.arg), self.full_clear_rule(STORY[a.arg - 1])
            elif a.kind == "chapter_giant":
                where, rule = region(a.arg), self.giant_rule()
            elif a.kind == "final":
                where, rule = region(16), kaos
            elif a.kind == "element_any":
                zones = STORY[a.arg - 1].zones
                where, rule = region(a.arg), HasAny(*(f.name for f in self.pool_figures if f.element in zones))
            elif a.kind == "elements_all":
                rule = True_()
                for element in STORY[a.arg - 1].zones:
                    rule = rule & self.element_rule(element)
                where = region(a.arg)
            elif a.kind == "heroic":
                where, rule = hub, self._story_progress(2)
            elif a.kind == "arena":
                where, rule = hub, self._story_progress(4)
            elif a.kind == "arenas_all":
                where, rule = hub, self._story_progress(12)
            elif a.kind == "soul_gems":
                where = hub
                rule = self._reach(f"{STORY[11].name}: Soul Gem", STORY[11].name) & \
                    self._reach(f"{STORY[13].name}: Soul Gem", STORY[13].name)
            elif a.kind in ("treasures", "scrolls", "hats"):
                field, label = {"treasures": ("legendary_treasures", "Legendary Treasure"),
                                "scrolls": ("story_scrolls", "Story Scroll"), "hats": ("hats", "Hat")}[a.kind]
                spots: list[tuple[str, str]] = []
                for c in STORY:
                    count = getattr(c, field)
                    for k in range(1, count + 1):
                        spots.append((f"{c.name}: {label} {k}" if a.kind == "hats" else f"{c.name}: {label}", c.name))
                rule = True_()
                for location, parent in spots[:a.arg]:
                    rule = rule & self._reach(location, parent)
                where = hub
            elif a.kind == "max_level":
                where, rule = hub, Has(LEVEL_CAP_ITEM, LEVEL_CAP_ITEMS) if o.level_cap else None
            elif a.kind == "upgrades":
                if o.upgradesanity:
                    continue  # every tier of one Skylander may not all be in the pool
                where, rule = hub, None
            else:  # late: on the Dread-Yacht once the story is through
                where, rule = hub, self._story_progress(16)
            location = self._add(where, name, rule)
            if a.hard:
                location.progress_type = LocationProgressType.EXCLUDED

    def _upgrade_owners(self) -> dict[str, list[Figure]]:
        """Who buys upgrades: each character, or each figure with Progressive Variants."""
        skylanders = [f for f in self.pool_figures if f.kind == "skylander"]
        if self.options.upgrade_progression == self.options.upgrade_progression.option_progressive_variants:
            return {f.name: [f] for f in skylanders}
        owners: dict[str, list[Figure]] = {}
        for f in skylanders:
            owners.setdefault(f.character, []).append(f)
        return owners

    def _create_upgrade_locations(self, hub: Region) -> None:
        gem_chapter = {c.soul_gem: c for c in STORY if c.soul_gem}
        for owner, figures in self._upgrade_owners().items():
            has_owner = HasAny(*(f.name for f in figures))
            for slot, name in zip(upgrade_slots(figures), upgrade_locations(owner, upgrade_slots(figures))):
                rule: Rule = has_owner
                if slot == "Soul Gem Upgrade":
                    chapter = gem_chapter[figures[0].character]
                    rule = rule & CanReachLocation(f"{chapter.name}: Soul Gem", parent_region_name=chapter.name)
                elif slot == "Wow Pow":
                    rule = HasAny(*(f.name for f in figures if f.series2))
                self._add(hub, name, rule)

    # Items -----------------------------------------------------------------------------------------

    def create_item(self, name: str) -> SkylandersGiantsItem:
        legendary_goal = self.options.goal == self.options.goal.option_legendary_treasures
        return SkylandersGiantsItem(name, classification(name, legendary_goal), ITEM_NAME_TO_ID[name], self.player)

    def get_filler_item_name(self) -> str:
        return self.random.choice(FILLER)

    def create_items(self) -> None:
        o = self.options
        for f in self.starting_figures:
            self.multiworld.push_precollected(self.create_item(f.name))
        # The second chapter's unlock in the first sphere: the first is a single chapter, and fill
        # could run out of room before anything opened (about 1 seed in 20).
        if o.chapter_unlocks:
            self.multiworld.local_early_items[self.player][CHAPTER_UNLOCKS[0]] = 1

        required = [f.name for f in self.pool_figures if f not in self.starting_figures]
        if o.chapter_unlocks:
            required += CHAPTER_UNLOCKS
        if o.level_cap:
            required += [LEVEL_CAP_ITEM] * LEVEL_CAP_ITEMS
        treasures = [legendary_treasure_item(c.name) for c in self.chapters if c.legendary_treasures]
        if o.goal == o.goal.option_legendary_treasures:
            required += treasures
            treasures = []
        optional = treasures + [hat_item(c.name, k) for c in self.chapters for k in range(1, c.hats + 1)]
        if o.upgradesanity:
            if o.upgrade_progression == o.upgrade_progression.option_progressive_upgrades:
                optional += [GLOBAL_UPGRADE] * MAX_TIERS
            else:
                for owner, figures in self._upgrade_owners().items():
                    optional += [upgrade_item(owner)] * len(upgrade_slots(figures))

        open_slots = len(self.multiworld.get_unfilled_locations(self.player))
        if len(required) > open_slots:
            raise OptionError(
                f"{self.player_name}: {len(required)} required items but only {open_slots} locations. "
                f"Turn on more sanities (chests, Skystones, heroic, arena, upgrades) or a smaller figure pool.")
        room = open_slots - len(required)
        if len(optional) > room:
            # Upgrades first, then hats and treasures: drop from the end, keep the start of each chain.
            optional = optional[:room]
        pool = required + optional
        pool += [self.get_filler_item_name() for _ in range(open_slots - len(pool))]
        self.multiworld.itempool += [self.create_item(name) for name in pool]

    def set_rules(self) -> None:
        self.set_completion_rule(Has(VICTORY) if self.options.goal == self.options.goal.option_kaos
                                 else HasFromList(*(legendary_treasure_item(c.name) for c in self.chapters if c.legendary_treasures),
                                                  count=self.options.legendary_treasures_needed.value))

    # Client data -----------------------------------------------------------------------------------

    def fill_slot_data(self) -> dict[str, Any]:
        return {
            "world_version": "0.0.5",
            "starting_figures": [f.name for f in self.starting_figures],
            # Paint-only variants are no items: the game counts each as its base figure.
            "paint_only_base": PAINT_ONLY_BASE,
            "pool_figures": [f.name for f in self.pool_figures],
            **self.options.as_dict(
                "goal", "legendary_treasures_needed", "figure_pool", "variants", "chapter_unlocks", "level_cap",
                "upgradesanity", "upgrade_progression", "chestsanity", "heroicsanity", "arenasanity", "stonesanity",
                "sandboxed_figures", "sandbox_start", "death_link",
            ),
        }
