"""Skylanders Giants for Archipelago.

The game runs through a fork of GiantsRecomp (the native Windows port of the Xbox 360 version). The
Skylanders Giants Client (client.py, in the Archipelago Launcher) connects it to the server through
files in the game's Archipelago folder. See docs/setup_en.md.
"""
import json
import logging
from collections.abc import Sequence
from importlib import resources
from itertools import combinations
from typing import Any, ClassVar

from BaseClasses import ItemClassification, LocationProgressType, Region, Tutorial
from Options import OptionError
from rule_builder.rules import And, CanReachLocation, Has, HasAny, HasFromList, HasFromListUnique, Or, Rule, True_
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch as launch_component

from .data.achievements import ACHIEVEMENTS, SOUL_SURFER, Achievement, achievement_location
from .data.levels import (
    ARENAS, FREE_CHAPTERS, HAT_IDS, HEROIC_CHALLENGES, PACKS, NOT_IN_LEVEL, PICKUP_NEEDS, SHOP_HATS, SKYSTONES,
    SKYSTONES_NEEDS, STORY, HATTERSON, ARENA_CHAPTERS, Chapter, has_treasure,
)
from .items import (
    BOOST_ITEM, FIGURES, FIGURES_BY_NAME, PAINT_ONLY_BASE, FILLER, GAME, GLOBAL_UPGRADE, ITEM_GROUPS, ITEM_NAME_TO_ID,
    LEVEL_CAP_ITEM, LEVEL_CAP_ITEMS, LEVEL_CAP_START, LEVEL_CAP_STEP, MAX_TIERS, PROGRESSIVE_CHAPTER, SHOP_HAT_ITEMS, Figure, SkylandersGiantsItem,
    classification, collectible_items, wow_pow_item, hat_item, legendary_treasure_item, new_in_giants, soul_gem_item, story_scroll_item, upgrade_item, upgrade_slots,
)
from .locations import (
    ARENA_LOCATIONS, HEROIC_LOCATIONS, HUB, HUB_SKYSTONES_LOCATIONS, LOCATION_NAME_TO_ID, SkylandersGiantsLocation,
    chapter_locations, shop_hat_location, upgrade_locations,
)
from .options import GIANTS, NOT_IN_GAME_OFF, SkylandersGiantsOptions, option_groups

VICTORY = "Victory"
DRAGON_ENGINE = legendary_treasure_item(STORY[8].name)
# One source for the version: the manifest the Launcher reads.
WORLD_VERSION: str = json.loads(resources.files(__package__).joinpath("archipelago.json").read_text(encoding="utf-8"))["world_version"]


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
    unlocked_variants: list[Figure]  # besides the starting figures; see _add_checks_for_items
    hats_without_item: list[int]

    # Generation ----------------------------------------------------------------------------------

    # Tests turn this on to keep the logic of the options the game doesn't have yet covered.
    allow_not_in_game: ClassVar[bool] = False
    counted_items: frozenset[str] = frozenset()  # what the achievements of COUNTS_ITEMS ask for in this seed

    def generate_early(self) -> None:
        o = self.options
        if not self.allow_not_in_game:
            for name, off in NOT_IN_GAME_OFF.items():
                option = getattr(o, name)
                if option.value != off:
                    logging.warning(f"{self.player_name}: {name} isn't in GiantsRecomp yet; turned off.")
                    option.value = off
        if o.achievementsanity:  # before any item is made (start_inventory's come before the regions)
            self.counted_items = frozenset(n for n in ITEM_NAME_TO_ID if n.startswith(("Legendary Treasure (", "Story Scroll ("))
                                           or n in map(soul_gem_item, SOUL_SURFER))
        # A chain per character is 7 items each, over 300 in all: only Upgradesanity's checks make room for
        # them. Without it every seed has the one chain for everyone (0.0.22).
        if not o.upgradesanity:
            o.upgrade_progression.value = o.upgrade_progression.option_progressive_upgrades
        all_compatible = o.figure_pool == o.figure_pool.option_all_compatible
        self.pool_figures = [
            f for f in FIGURES
            if (all_compatible or f.giants_release) and (o.variants or not f.is_variant)
        ]
        self._pick_start()
        self.unlocked_variants = []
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
        picks: list[Figure | None] = []
        for option in (o.starting_skylander_1, o.starting_skylander_2):
            value = option.value if isinstance(option.value, str) else ""
            if not value or value.lower() in ("any", "random"):
                picks.append(None)
                continue
            figure = self._named_figure(option, value, [f for f in self.pool_figures
                                                        if f.kind == "skylander" and f.giants_release])
            if figure == giant or figure in picks:
                raise OptionError(f"{self.player_name}: {figure.name} is chosen as a starting figure twice.")
            picks.append(figure)

        chosen = [giant] + [f for f in picks if f]
        candidates = [f for f in self.pool_figures if f.kind == "skylander" and f.giants_release
                      and not f.giant and not f.is_variant and f not in chosen]
        # Fully random (0.0.12): only pickups behind a gate need its element (PICKUP_NEEDS), so every
        # start has pickups it can reach in Chapter 1.
        for k, figure in enumerate(picks):
            if figure is None:
                picks[k] = self.random.choice([f for f in candidates if f not in picks])
        self.starting_figures = [giant] + picks  # type: ignore[list-item]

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
        elif c.number > FREE_CHAPTERS:
            rule = rule & Has(PROGRESSIVE_CHAPTER, c.number - FREE_CHAPTERS)
        if self.options.level_cap and c.number:
            cap = min(15, LEVEL_CAP_START + LEVEL_CAP_STEP * ((c.number - 1) // 3))
            needed = (cap - LEVEL_CAP_START) // LEVEL_CAP_STEP
            if needed:
                rule = rule & Has(LEVEL_CAP_ITEM, needed)
        return rule

    def full_clear_rule(self, c: Chapter) -> Rule:
        """Everything a chapter holds: every elemental zone and a Giant (Feats of Strength). What a pickup
        needs whose place isn't in PICKUP_NEEDS. Always in logic."""
        rule: Rule = True_()
        for element in c.zones:
            rule = rule & self.element_rule(element)
        return rule & self.giant_rule()

    def _need_rule(self, needs: tuple[str, ...]) -> Rule:
        rule: Rule = True_()
        for need in needs:
            rule = rule & (self.giant_rule() if need == "Giant" else self.element_rule(need))
        return rule

    def pickup_rules(self, c: Chapter, kind: str, names: list[str]) -> list[Rule]:
        """Rules for a chapter's pickups of one kind. A mapped kind needs only what its pickups lie
        behind; the k-th of a counted kind needs any k of them. Unmapped kinds keep full_clear_rule."""
        mapped = PICKUP_NEEDS.get(c.name, {}).get(kind)
        if mapped is None:
            return [self.full_clear_rule(c)] * len(names)
        each = [self._need_rule(needs) for needs in mapped]
        rules: list[Rule] = []
        for k in range(1, len(names) + 1):
            options = [And(*group) if len(group) > 1 else group[0] for group in combinations(each, k)]
            rules.append(options[0] if len(options) == 1 else Or(*options))
        return rules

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
            for name in kinds["complete"]:
                self._add(region, name)
            kinds["hat"] = kinds["hat"][:c.hats]
            for kind in ("soul_gem", "legendary_treasure", "story_scroll", "winged_sapphire", "luck_o_tron", "hat"):
                if (c.name, kind) in NOT_IN_LEVEL:
                    continue
                for name, rule in zip(kinds[kind], self.pickup_rules(c, kind, kinds[kind])):
                    self._add(region, name, rule)
            if o.chestsanity:
                for name, rule in zip(kinds["chest"], self.pickup_rules(c, "chest", kinds["chest"])):
                    self._add(region, name, rule)
            if o.stonesanity:
                for name, rule in zip(kinds["skystones"], self.skystones_rules(c)):
                    self._add(region, name, rule)

        self._create_shop_locations(hub)
        if o.stonesanity:
            for name in HUB_SKYSTONES_LOCATIONS:  # there from the end of Chapter 4 on
                self._add(hub, name, self._story_progress(4))
        if o.heroicsanity:
            self._create_heroic_locations(hub)
        # Brock's Arena opens as the story goes on on the Dread-Yacht (ARENA_CHAPTERS).
        if o.arenasanity:
            per_arena = ARENAS[0][1]
            for k, name in enumerate(ARENA_LOCATIONS):
                self._add(hub, name, self._story_progress(ARENA_CHAPTERS[k // per_arena]))
        if o.upgradesanity:
            self._create_upgrade_locations(hub)
        if o.achievementsanity:
            self._create_achievement_locations(hub, ACHIEVEMENTS)

        self._add_checks_for_items(hub)

        final = STORY[-1]
        victory = SkylandersGiantsLocation(self.player, "Kaos Defeated", None, self.multiworld.get_region(final.name, self.player))
        victory.place_locked_item(SkylandersGiantsItem(VICTORY, ItemClassification.progression, None, self.player))
        victory.parent_region.locations.append(victory)
        need = min(o.skylanders_for_kaos.value, len([f for f in self.pool_figures if f.kind == "skylander"]))
        self.set_rule(victory, HasFromList(*(f.name for f in self.pool_figures if f.kind == "skylander"), count=need))

    def _open_slots(self) -> int:
        """Checks that can hold any item. Excluded ones (the hard achievements) only take filler."""
        return sum(1 for loc in self.multiworld.get_unfilled_locations(self.player)
                   if loc.progress_type != LocationProgressType.EXCLUDED)

    def _add_checks_for_items(self, hub: Region) -> None:
        """Every collectible is a check and an item, but the figures and chapter unlocks have few checks of
        their own. As many as are short come from checks whose option is off: treasure chests (every
        chapter's first opened, then the second...), then achievements. If that isn't enough either (every
        figure with variants), the last few variants start unlocked instead of being in the pool."""
        o = self.options
        if not o.chestsanity:
            chests = [(k, c, name, rule) for c in self.chapters for names in (chapter_locations(c)["chest"],)
                      for k, (name, rule) in enumerate(zip(names, self.pickup_rules(c, "chest", names)))]
            chests.sort(key=lambda chest: chest[0])
            for _, c, name, rule in chests[:max(0, self._short_of_checks())]:
                self._add(self.multiworld.get_region(c.name, self.player), name, rule)
        if not o.achievementsanity:
            easy = [a for a in ACHIEVEMENTS if not a.hard]  # the hard ones only take filler
            self._create_achievement_locations(hub, easy[:max(0, self._short_of_checks())])
        short = self._short_of_checks()
        if short > 0:
            variants = [f for f in self.pool_figures if f.is_variant and f.kind == "skylander"
                        and f not in self.starting_figures]
            self.unlocked_variants = self.random.sample(variants, min(short, len(variants)))

    def _short_of_checks(self) -> int:
        return len(self._required_items()) - self._open_slots()

    def _create_shop_locations(self, hub: Region) -> None:
        """The hats Auric and Hatterson sell, each a check of its own."""
        by_name = {c.name: c for c in STORY}
        for shop, hats in SHOP_HATS.items():
            c = by_name.get(shop)
            if shop == HATTERSON:  # behind the Dragon Engine, put on in the ship menu once its item arrived
                region, rule = hub, self._story_progress(2) & Has(DRAGON_ENGINE)
            elif c is None:  # on the Dread-Yacht, first walked freely after Chapter 2
                region, rule = hub, self._story_progress(2)
            else:
                region = self.multiworld.get_region(c.name, self.player)
                # Auric stands outside the gates in every chapter; past some bombable walls a Giant is surer.
                rule = None if c.number == 2 else self.giant_rule()
            for hat, _ in hats:
                self._add(region, shop_hat_location(shop, hat), rule)

    def skystones_rules(self, c: Chapter) -> list[Rule | None]:
        """Rules for a chapter's Skystones opponents, as locations.skystones_locations lists them."""
        # Fangs teaches the game on Chapter 4's main path and gives the first stones: without any, the
        # opponents of Chapters 2 and 3 don't play. (The chapters after 4 are never open before it.)
        opponents = SKYSTONES.get(c.name, ())
        needs = SKYSTONES_NEEDS.get(c.name, ((),) * len(opponents))
        rules = [self._need_rule(need) & self.giant_rule() for need in needs]
        if c.number == 4:
            return [None] + rules[1:]
        if c.number < 4:
            rules = [rule & self._story_progress(4) for rule in rules]
        return rules

    def _create_heroic_locations(self, hub: Region) -> None:
        """Cali has the challenges on the Dread-Yacht, first walked freely after Chapter 2."""
        shops = {c.name: c for c in STORY}
        for challenge, name in zip(HEROIC_CHALLENGES, HEROIC_LOCATIONS):
            region, rule = hub, self._story_progress(2)
            if challenge.shop in shops:  # bought from Auric there, as his hats
                c = shops[challenge.shop]
                region, rule = self.multiworld.get_region(c.name, self.player), rule & self.giant_rule()
            elif challenge.character:
                figures = [f.name for f in self.pool_figures
                           if f.character == challenge.character and f.giants_release]
                if not figures:
                    continue  # nothing in this seed opens it
                rule = rule & HasAny(*figures)
            self._add(region, name, rule)

    def _story_progress(self, chapter_number: int) -> Rule:
        return CanReachLocation(f"{STORY[chapter_number - 1].name}: Complete", parent_region_name=STORY[chapter_number - 1].name)

    def _reach(self, location: str, region: str) -> Rule:
        return CanReachLocation(location, parent_region_name=region)

    def _create_achievement_locations(self, hub: Region, achievements: Sequence[Achievement]) -> None:
        o = self.options
        region = lambda n: self.multiworld.get_region(STORY[n - 1].name, self.player)  # noqa: E731
        skylanders = [f.name for f in self.pool_figures if f.kind == "skylander"]
        kaos = HasFromList(*skylanders, count=min(o.skylanders_for_kaos.value, len(skylanders)))
        for a in achievements:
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
                where, rule = hub, self._story_progress(ARENA_CHAPTERS[-1])
            elif a.kind == "soul_gems":
                gems = [soul_gem_item(character) for character in SOUL_SURFER]
                self.counted_items |= frozenset(gems)
                where, rule = hub, Has(gems[0]) & Has(gems[1])
            elif a.kind in ("treasures", "scrolls"):  # any of them, as the mod counts the items
                items = ([legendary_treasure_item(c.name) for c in self.chapters if has_treasure(c)] if a.kind == "treasures"
                         else [story_scroll_item(c.name) for c in self.chapters if c.story_scrolls])
                self.counted_items |= frozenset(items)
                where, rule = hub, HasFromListUnique(*items, count=a.arg)
            elif a.kind == "hats":
                # Ten hat items. Asking the logic for them would make every hat of the seed progression, for one
                # check: it goes by ten hat boxes in reach instead, and holds nothing a seed needs (below).
                rule = True_()
                for c in STORY[:a.arg // 2]:
                    rule = rule & self._reach(f"{c.name}: Hat 2", c.name)
                where = hub
            elif a.kind == "max_level":
                where, rule = hub, Has(LEVEL_CAP_ITEM, LEVEL_CAP_ITEMS) if o.level_cap else None
            elif a.kind == "upgrades":
                if o.upgradesanity:
                    continue  # each upgrade is a check of its own
                where, rule = hub, Has(GLOBAL_UPGRADE, MAX_TIERS)
            else:  # late: on the Dread-Yacht once the story is through
                where, rule = hub, self._story_progress(16)
            location = self._add(where, name, rule)
            if a.hard:
                location.progress_type = LocationProgressType.EXCLUDED
            elif a.kind == "hats":
                location.item_rule = lambda item: not item.advancement

    def _upgrade_owners(self) -> dict[str, list[Figure]]:
        """Who buys upgrades: each character, all its variants together."""
        skylanders = [f for f in self.pool_figures if f.kind == "skylander"]
        owners: dict[str, list[Figure]] = {}
        for f in skylanders:
            owners.setdefault(f.character, []).append(f)
        return owners

    def _create_upgrade_locations(self, hub: Region) -> None:
        per_character = self.options.upgrade_progression == self.options.upgrade_progression.option_progressive_characters
        for owner, figures in self._upgrade_owners().items():
            has_owner = HasAny(*(f.name for f in figures))
            chain = upgrade_item(owner) if per_character else GLOBAL_UPGRADE
            slots = upgrade_slots(figures)
            for slot, name in zip(slots, upgrade_locations(owner, slots)):
                # The shop sells a tier only once that many Progressive Upgrade items arrived (the game
                # reads the same count): Upgrade 1-7 are tiers 1-7. The Soul Gem Upgrade is opened by its
                # Soul Gem item, Wow Pow by its Wow Pow item.
                # The game also sells some only after others (each character's prerequisites, read 2026-12-22):
                # the Soul Gem Upgrade after one of the basic four (Spyro's, Crusher's), so those come first.
                if slot == "Soul Gem Upgrade":
                    rule: Rule = has_owner & Has(soul_gem_item(owner)) & Has(chain, 4)
                elif slot == "Wow Pow":
                    # The game sells a Wow Pow only after a particular upgrade (Trigger Happy's needs Golden
                    # Machine Gun, a path upgrade; Spyro's his Soul Gem Upgrade), so all of those come first.
                    rule = (HasAny(*(f.name for f in figures if f.series2)) & Has(wow_pow_item(owner))
                            & Has(soul_gem_item(owner)) & Has(chain, MAX_TIERS))
                else:
                    rule = has_owner & Has(chain, int(slot.rsplit(" ", 1)[1]))
                self._add(hub, name, rule)

    # Items -----------------------------------------------------------------------------------------

    def create_item(self, name: str) -> SkylandersGiantsItem:
        legendary_goal = self.options.goal == self.options.goal.option_legendary_treasures
        kind = classification(name, legendary_goal)
        if name in self.counted_items and not kind & ItemClassification.progression:
            kind = ItemClassification.progression_deprioritized_skip_balancing  # only for an achievement
        if self.options.upgradesanity and name.startswith("Soul Gem ("):
            kind = ItemClassification.progression  # a Soul Gem Upgrade location asks for it
        if name == GLOBAL_UPGRADE and not self.options.upgradesanity and not self.options.achievementsanity:
            kind = ItemClassification.useful  # opens the shop's tiers, but no check asks for one
        return SkylandersGiantsItem(name, kind, ITEM_NAME_TO_ID[name], self.player)

    def get_filler_item_name(self) -> str:
        if self.random.randrange(100) < self.options.gold_xp_boosts.value:
            return BOOST_ITEM
        return self.random.choice(FILLER)

    def create_items(self) -> None:
        for f in self.starting_figures + self.unlocked_variants:
            self.multiworld.push_precollected(self.create_item(f.name))
        # The first unlock (Chapter 3's) in the first sphere: only two chapters are open from the start,
        # and fill could run out of room before anything else opened.
        self.multiworld.local_early_items[self.player][PROGRESSIVE_CHAPTER] = 1

        pool = self._required_items()
        unfilled = self.multiworld.get_unfilled_locations(self.player)
        open_slots = len(unfilled)
        # Excluded locations (the hard achievements) only take filler, so filler must be left for each.
        excluded = sum(1 for loc in unfilled if loc.progress_type == LocationProgressType.EXCLUDED)
        if len(pool) > open_slots - excluded:
            raise OptionError(
                f"{self.player_name}: {len(pool)} required items but only {open_slots - excluded} locations "
                f"that can hold them. Use a smaller figure pool, no Variants or no Level Cap.")
        # The game's hat ids without an item (the adventure packs' with Giants Releases): Hat Cap lets
        # those be worn once found.
        names = {hat_id: hat_item(c, k) for c, ids in HAT_IDS.items() for k, hat_id in enumerate(ids, 1)}
        names |= {figure_id - 1: hat for hats in SHOP_HATS.values() for hat, figure_id in hats}
        self.hats_without_item = sorted(hat_id for hat_id, hat in names.items() if hat not in pool)
        pool += [self.get_filler_item_name() for _ in range(open_slots - len(pool))]
        self.multiworld.itempool += [self.create_item(name) for name in pool]

    def _required_items(self) -> list[str]:
        """The items every seed has: what the logic asks for, and one for each collectible's check (hats,
        Soul Gems, Legendary Treasures, Story Scrolls, Winged Sapphires and Luck-O-Tron wheels). The rest
        of the pool is filler."""
        o = self.options
        required = [f.name for f in self.pool_figures if f not in self.starting_figures + self.unlocked_variants]
        required += [PROGRESSIVE_CHAPTER] * (len(STORY) - FREE_CHAPTERS)
        if o.level_cap:
            required += [LEVEL_CAP_ITEM] * LEVEL_CAP_ITEMS
        # The shop is gated by these in every seed (0.0.22), so all of them go in; Upgradesanity only makes
        # the upgrades checks, and adds the items whose only place is such a check: the Wow Pows, and the Soul
        # Gems of the characters from Spyro's Adventure. Without it there is no room for those.
        if o.upgrade_progression == o.upgrade_progression.option_progressive_upgrades:
            required += [GLOBAL_UPGRADE] * MAX_TIERS
        else:
            for owner in self._upgrade_owners():
                required += [upgrade_item(owner)] * MAX_TIERS
        if o.upgradesanity:
            required += [wow_pow_item(owner) for owner, figures in self._upgrade_owners().items()
                         if "Wow Pow" in upgrade_slots(figures)]
            required += [soul_gem_item(owner) for owner, figures in self._upgrade_owners().items()
                         if not new_in_giants(figures)]
        required += [hat_item(c.name, k) for c in self.chapters for k in range(1, c.hats + 1)]
        required += SHOP_HAT_ITEMS
        required += [legendary_treasure_item(c.name) for c in self.chapters if has_treasure(c)]
        required += [name for c in self.chapters for name in collectible_items(c)]  # Soul Gems too
        return required

    def _goal_treasures(self) -> list[str]:
        """The Legendary Treasures the Legendary Treasures goal counts: the story chapters' only, as the
        client counts them (the adventure packs' are items too, but never count)."""
        return [legendary_treasure_item(c.name) for c in STORY if c.legendary_treasures]

    def set_rules(self) -> None:
        o = self.options
        if o.goal == o.goal.option_kaos:
            self.set_completion_rule(Has(VICTORY))
        else:
            goal = self._goal_treasures()
            self.set_completion_rule(HasFromList(*goal, count=min(o.legendary_treasures_needed.value, len(goal))))

    # Client data -----------------------------------------------------------------------------------

    def fill_slot_data(self) -> dict[str, Any]:
        return {
            "world_version": WORLD_VERSION,
            "starting_figures": [f.name for f in self.starting_figures],
            "shop_hats": 1,  # 0.0.15: hats bought are checks and items of their own; older seeds have none
            "hats_without_item": self.hats_without_item,
            # The mod's chapter lock: Chapter k needs k - this many unlocks. 1 in seeds before 0.0.21, whose
            # logic had Chapter 2 locked too.
            "chapter_unlocks": FREE_CHAPTERS,
            # The mod's shop lock and Upgrade Cap without Upgradesanity. Seeds before 0.0.22 lack it: there
            # Upgradesanity is what turns them on.
            "progressive_upgrades": 1,
            # The Soul Gem items of the characters from Spyro's Adventure are in this seed. Those before 0.0.23
            # lack it: the game sells these characters' Soul Gem upgrade by its own rules there.
            "all_soul_gems": int(bool(self.options.upgradesanity)),
            # Paint-only variants are no items: the game counts each as its base figure.
            "paint_only_base": PAINT_ONLY_BASE,
            "pool_figures": [f.name for f in self.pool_figures],
            **self.options.as_dict(
                "goal", "legendary_treasures_needed", "figure_pool", "variants", "hat_cap", "level_cap",
                "upgradesanity", "upgrade_progression", "gold_xp_boosts", "chestsanity", "heroicsanity", "arenasanity", "stonesanity",
                "sandboxed_figures", "sandbox_start", "death_link_send", "death_link_receive", "team_size", "upgrade_cap",
            ),
        }
