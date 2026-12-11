"""Generation across option combinations, multiworlds and many seeds, the goal's treasure count,
tight pools, and the item and location ids the game side relies on."""
import json
import unittest
from importlib import resources
from typing import Any, ClassVar

from BaseClasses import CollectionState, ItemClassification, LocationProgressType
from Fill import distribute_items_restrictive
from Options import OptionError
from test.general import gen_steps, setup_multiworld
from worlds.AutoWorld import call_all

from .. import WORLD_VERSION, SkylandersGiantsWorld
from ..data.levels import PACKS, STORY
from ..items import BOOST_ITEM, FILLER, LEVEL_CAP_ITEM, LEVEL_CAP_ITEMS, STORY_TREASURES, legendary_treasure_item
from . import SkylandersGiantsTestBase


def generate(options: list[dict[str, Any]], seed: int):
    """A full generation (fill included) of one Skylanders Giants slot per options dict."""
    multiworld = setup_multiworld([SkylandersGiantsWorld] * len(options), gen_steps, seed, options)
    distribute_items_restrictive(multiworld)
    call_all(multiworld, "post_fill")
    return multiworld


class TestIds(unittest.TestCase):
    """Ids are what GiantsRecomp (ap_ids.h, from tools/gen_cpp_ids.py) and running rooms know: none may
    move. A new item or location gets a new id at the end; then add it to data/ids.json."""

    def test_ids_unchanged(self) -> None:
        snapshot = json.loads(resources.files(__package__).joinpath("data/ids.json").read_text(encoding="utf-8"))
        for kind, table in (("items", SkylandersGiantsWorld.item_name_to_id),
                            ("locations", SkylandersGiantsWorld.location_name_to_id)):
            with self.subTest(kind):
                moved = {n: (i, table.get(n)) for n, i in snapshot[kind].items() if table.get(n) != i}
                self.assertEqual(moved, {}, f"{kind} whose id changed or that are gone")

    def test_ids_unique(self) -> None:
        for table in (SkylandersGiantsWorld.item_name_to_id, SkylandersGiantsWorld.location_name_to_id):
            self.assertEqual(len(set(table.values())), len(table))


class TestVersion(unittest.TestCase):
    def test_slot_data_version_is_the_manifests(self) -> None:
        manifest = json.loads(resources.files("worlds.skylanders_giants").joinpath("archipelago.json").read_text())
        self.assertEqual(WORLD_VERSION, manifest["world_version"])


# Option combinations: each class runs Archipelago's own world tests (fill, beatable, all locations
# reachable) on its options. Seeds are fixed, so a failure here always reproduces.

class TestLevelCapWithUnlocks(SkylandersGiantsTestBase):
    options = {"level_cap": True, "chestsanity": True, "stonesanity": True}
    seed = 1

    def test_level_cap_items(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertEqual(names.count(LEVEL_CAP_ITEM), LEVEL_CAP_ITEMS)

    def test_last_chapter_needs_every_increase(self) -> None:
        final = STORY[-1].name
        self.collect_all_but([LEVEL_CAP_ITEM])
        for _ in range(LEVEL_CAP_ITEMS - 1):
            self.collect(self.get_item_by_name(LEVEL_CAP_ITEM))
        self.assertFalse(self.can_reach_region(final))


class TestLevelCapNoUnlocks(SkylandersGiantsTestBase):
    options = {"level_cap": True, "chapter_unlocks": False}
    seed = 2


class TestNoUnlocksNoSanities(SkylandersGiantsTestBase):
    options = {"chapter_unlocks": False}
    seed = 3


class TestCharactersUpgradesWithCap(SkylandersGiantsTestBase):
    options = {"upgradesanity": True, "upgrade_progression": "progressive_characters", "level_cap": True,
               "heroicsanity": True, "arenasanity": True}
    seed = 4


class TestLegendaryGoalAllCompatible(SkylandersGiantsTestBase):
    """The goal counts the story's 16 treasures only, as the client does: the adventure packs' are
    items too, but never count and never are progression."""
    options = {"goal": "legendary_treasures", "legendary_treasures_needed": 16, "figure_pool": "all_compatible",
               "chestsanity": True, "stonesanity": True, "heroicsanity": True}
    seed = 5

    def test_pack_treasures_not_progression(self) -> None:
        packs = {legendary_treasure_item(c.name) for c in PACKS if c.legendary_treasures}
        self.assertTrue(packs)
        for item in self.multiworld.itempool:
            if item.name in packs:
                self.assertFalse(item.advancement, item.name)
            elif item.name in STORY_TREASURES:
                self.assertTrue(item.advancement, item.name)

    def test_story_treasures_all_in_pool(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        self.assertEqual(STORY_TREASURES - names, set())

    def test_goal_ignores_pack_treasures(self) -> None:
        packs = [legendary_treasure_item(c.name) for c in PACKS if c.legendary_treasures]
        state = CollectionState(self.multiworld)
        for name in sorted(STORY_TREASURES)[:15] + packs:
            state.collect(self.world.create_item(name), True)
        self.assertFalse(self.multiworld.completion_condition[self.player](state))
        state.collect(self.world.create_item(sorted(STORY_TREASURES)[15]), True)
        self.assertTrue(self.multiworld.completion_condition[self.player](state))


class TestLegendaryGoalFew(SkylandersGiantsTestBase):
    options = {"goal": "legendary_treasures", "legendary_treasures_needed": 1, "level_cap": True,
               "chestsanity": True}
    seed = 6


class TestBoostsOff(SkylandersGiantsTestBase):
    options = {"gold_xp_boosts": 0, "chestsanity": True}
    seed = 7

    def test_no_boosts(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertNotIn(BOOST_ITEM, names)
        self.assertTrue(any(n in FILLER for n in names))


class TestBoostsHalf(SkylandersGiantsTestBase):
    options = {"gold_xp_boosts": 50, "chestsanity": True, "heroicsanity": True}
    seed = 8

    def test_both_kinds(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertIn(BOOST_ITEM, names)
        self.assertTrue(any(n in FILLER for n in names))
        self.assertEqual(self.world.create_item(BOOST_ITEM).classification, ItemClassification.filler)


class TestKaosNeedsAll(SkylandersGiantsTestBase):
    options = {"skylanders_for_kaos": 24, "chestsanity": True, "stonesanity": True}
    seed = 9


class TestEverythingWithCap(SkylandersGiantsTestBase):
    options = {
        "figure_pool": "all_compatible", "variants": True, "chestsanity": True, "heroicsanity": True,
        "arenasanity": True, "stonesanity": True, "upgradesanity": True, "achievementsanity": True,
        "upgrade_progression": "progressive_upgrades", "level_cap": True, "goal": "legendary_treasures",
        "gold_xp_boosts": 100,
    }
    seed = 10


# Start ---------------------------------------------------------------------------------------------

class TestRandomStartOpensEarlyChapter(unittest.TestCase):
    """Random starting Skylanders always open the pickups of one of the first three chapters, so the
    first gate items have room (see SkylandersGiantsWorld._most_opening)."""

    def test_many_seeds(self) -> None:
        for seed in range(60):
            with self.subTest(seed=seed):
                world = setup_multiworld([SkylandersGiantsWorld], ("generate_early",), seed).worlds[1]
                elements = {f.element for f in world.starting_figures}
                self.assertTrue(any(set(c.zones) <= elements for c in STORY[:3]),
                                [f.name for f in world.starting_figures])
                self.assertEqual(len({f.name for f in world.starting_figures}), 3)


class TestStartErrors(unittest.TestCase):
    def test_unknown_name(self) -> None:
        with self.assertRaises(OptionError):
            setup_multiworld([SkylandersGiantsWorld], ("generate_early",), 1, {"starting_skylander_1": "Not A Skylander"})

    def test_twice(self) -> None:
        with self.assertRaises(OptionError):
            setup_multiworld([SkylandersGiantsWorld], ("generate_early",), 1,
                             {"starting_skylander_1": "Pop Fizz", "starting_skylander_2": "pop_fizz"})

    def test_series_1_only_figure_refused(self) -> None:
        # Series 1 releases are no Giants releases: refused as a start even with All Compatible.
        with self.assertRaises(OptionError):
            setup_multiworld([SkylandersGiantsWorld], ("generate_early",), 1,
                             {"figure_pool": "all_compatible", "starting_skylander_1": "Spyro"})


# Tight pools ---------------------------------------------------------------------------------------

class TestTightPool(unittest.TestCase):
    def test_hard_achievements_leave_room_for_filler(self) -> None:
        """All Compatible with variants, and Achievementsanity as the only sanity: the hard (excluded)
        achievements take filler only. Either the seed generates, or it stops with a clear OptionError,
        never a FillError."""
        options = {"figure_pool": "all_compatible", "variants": True, "achievementsanity": True,
                   "chapter_unlocks": False}
        for seed in range(5):
            with self.subTest(seed=seed):
                try:
                    multiworld = generate([options], seed)
                except OptionError:
                    continue
                for location in multiworld.get_locations(1):
                    if location.progress_type == LocationProgressType.EXCLUDED:
                        self.assertFalse(location.item.advancement or location.item.useful, location.name)

    def test_too_many_required_items(self) -> None:
        # The treasure goal's 16 required treasures too: since 0.0.9's 12 more hat locations, the pool
        # without them fits.
        with self.assertRaises(OptionError):
            setup_multiworld([SkylandersGiantsWorld], gen_steps, 1,
                             {"figure_pool": "all_compatible", "variants": True, "level_cap": True,
                              "goal": "legendary_treasures"})


# Many seeds and multiworlds ------------------------------------------------------------------------

class TestManySeeds(unittest.TestCase):
    """Default options and the common sanities over many seeds: every one fills and is beatable."""
    seeds: ClassVar[range] = range(25)
    combinations: ClassVar[list[dict[str, Any]]] = [
        {},
        {"chestsanity": True},
        {"chestsanity": True, "stonesanity": True, "heroicsanity": True, "arenasanity": True},
        {"upgradesanity": True, "achievementsanity": True, "gold_xp_boosts": 30},
        {"goal": "legendary_treasures", "legendary_treasures_needed": 16, "chestsanity": True},
        {"level_cap": True, "chapter_unlocks": False, "chestsanity": True},
    ]

    def test_fill_and_beat(self) -> None:
        for options in self.combinations:
            for seed in self.seeds:
                with self.subTest(options=options, seed=seed):
                    multiworld = generate([options], seed)
                    self.assertTrue(multiworld.can_beat_game(CollectionState(multiworld)))
                    self.assertEqual([loc.name for loc in multiworld.get_locations() if loc.item is None], [])


class TestMultiworld(unittest.TestCase):
    """Several Skylanders Giants slots with different options in one multiworld."""

    def test_mixed_slots(self) -> None:
        slots = [
            {},
            {"level_cap": True, "chestsanity": True, "stonesanity": True},
            {"goal": "legendary_treasures", "figure_pool": "all_compatible", "variants": True,
             "chestsanity": True, "heroicsanity": True, "arenasanity": True, "upgradesanity": True},
            {"chapter_unlocks": False, "gold_xp_boosts": 100, "achievementsanity": True},
        ]
        for seed in range(8):
            with self.subTest(seed=seed):
                multiworld = generate(slots, seed)
                self.assertTrue(multiworld.can_beat_game(CollectionState(multiworld)))
                for player in multiworld.player_ids:
                    slot_data = multiworld.worlds[player].fill_slot_data()
                    self.assertEqual(slot_data["world_version"], WORLD_VERSION)
                    self.assertEqual(len(slot_data["starting_figures"]), 3)
                # Items really cross worlds.
                self.assertTrue(any(loc.item.player != loc.player for loc in multiworld.get_locations()))
