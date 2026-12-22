"""Hats (every one is a check, the game reports them all) and options the game can't honor yet."""
import unittest

from .test_hardening import generate


class TestHats(unittest.TestCase):
    def test_every_hat_is_a_check(self) -> None:
        multiworld = generate([{}], 1)
        hats = {loc.name for loc in multiworld.get_locations(1) if ": Hat " in loc.name}
        self.assertEqual(len(hats), sum(c.hats for c in multiworld.worlds[1].chapters))
        self.assertIn("Rumbletown: Hat 2", hats)
        self.assertIn("Time of the Giants: Hat 3", hats)

    def test_shop_hats_are_their_own(self) -> None:
        """A hat is sold or found, never both: each has one id, one item and one check."""
        from ..data.levels import HAT_IDS, HATS, SHOP_HATS
        from ..items import HAT_ITEMS, SHOP_HAT_ITEMS
        from ..locations import shop_hat_location
        found = [i for ids in HAT_IDS.values() for i in ids]
        sold = [fig - 1 for hats in SHOP_HATS.values() for _, fig in hats]
        self.assertEqual(len(set(found + sold)), len(found) + len(sold))
        self.assertEqual(len(sold), 44)
        self.assertFalse(set(SHOP_HAT_ITEMS) & {name for hats in HATS.values() for name, _ in hats})
        self.assertTrue(set(SHOP_HAT_ITEMS) <= HAT_ITEMS)
        # Everything on: room for every item, so each shop hat is in the pool once.
        multiworld = generate([{"chestsanity": True, "achievementsanity": True}], 1)
        world = multiworld.worlds[1]
        locations = {loc.name for loc in multiworld.get_locations(1)}
        for shop, hats in SHOP_HATS.items():
            for hat, _ in hats:
                self.assertIn(shop_hat_location(shop, hat), locations)
        pool = [item.name for item in multiworld.itempool]
        for hat in SHOP_HAT_ITEMS:
            self.assertEqual(pool.count(hat), 1, hat)
        self.assertEqual(world.fill_slot_data()["shop_hats"], 1)

    def test_every_hat_has_its_item(self) -> None:
        """One item for each hat check, whatever the options; chests make up for checks that lack."""
        from itertools import product
        from ..data.levels import HAT_IDS, HATS, SHOP_HATS
        from ..items import HAT_ITEMS, hat_item
        self.assertEqual(set(HAT_IDS), set(HATS))
        for pool, variants, cap, goal, upgrades in product((0, 1), repeat=5):
            options = {"figure_pool": pool, "variants": variants, "level_cap": cap, "goal": goal,
                       "upgradesanity": upgrades}
            with self.subTest(options):
                multiworld = generate([options], 1)
                world = multiworld.worlds[1]
                expected = [hat_item(c.name, k) for c in world.chapters for k in range(1, c.hats + 1)]
                expected += [name for hats in SHOP_HATS.values() for name, _ in hats]
                self.assertEqual(sorted(i.name for i in multiworld.itempool if i.name in HAT_ITEMS), sorted(expected))
                hats = [loc for loc in multiworld.get_locations(1) if ": Hat " in loc.name or "'s Shop: " in loc.name]
                self.assertEqual(len(hats), len(expected))
                # What the game is told has no item: only the packs' hats, when their packs aren't in the seed.
                ids = {fig - 1: name for hats in (*HATS.values(), *SHOP_HATS.values()) for name, fig in hats}
                self.assertEqual({ids[i] for i in world.fill_slot_data()["hats_without_item"]},
                                 set(ids.values()) - set(expected))

    def test_every_collectible_has_its_item(self) -> None:
        """Soul Gems, treasures, scrolls, sapphires and wheels: as many items as checks, whatever the
        options, and no more variants unlocked than the checks are short of."""
        from itertools import product
        from ..items import soul_gem_item, legendary_treasure_item
        from .. import SkylandersGiantsWorld
        from ..data.levels import STORY
        # Upgradesanity's Soul Gems of characters from Spyro's Adventure open an upgrade check instead.
        with_pickup = {soul_gem_item(c.soul_gem) for c in STORY if c.soul_gem}
        without_pickup = {n for n in SkylandersGiantsWorld.item_name_to_id if n.startswith("Soul Gem (")} - with_pickup
        labels = {": Soul Gem": "Soul Gem (", ": Legendary Treasure": "Legendary Treasure (",
                  ": Story Scroll": "Story Scroll (", ": Winged Sapphire": "Winged Sapphire (",
                  ": Luck-O-Tron Wheel": "Luck-O-Tron Wheel ("}
        for pool, variants, cap, chests, achievements, upgrades in product((0, 1), repeat=6):
            options = {"figure_pool": pool, "variants": variants, "level_cap": cap, "chestsanity": chests,
                       "achievementsanity": achievements, "upgradesanity": upgrades}
            with self.subTest(options):
                multiworld = generate([options], 1)
                world = multiworld.worlds[1]
                names = [i.name for i in multiworld.itempool]
                for end, start in labels.items():
                    checks = [loc for loc in multiworld.get_locations(1) if loc.name.endswith(end)]
                    items = [n for n in names if n.startswith(start) and n not in without_pickup]
                    self.assertEqual((len(items), len(set(items))), (len(checks), len(checks)), start)
                self.assertLessEqual({soul_gem_item(c.soul_gem) for c in world.chapters if c.soul_gem}
                                     | {legendary_treasure_item(c.name) for c in world.chapters if c.legendary_treasures},
                                     set(names))
                if not variants or pool:
                    self.assertEqual(world.unlocked_variants, [])
                else:
                    self.assertLessEqual(len(world.unlocked_variants), 23)
                figures = {f.name for f in world.pool_figures}
                self.assertEqual(sorted(figures), sorted([n for n in names if n in figures] + [
                    f.name for f in world.starting_figures + world.unlocked_variants]))

    def test_checks_added_only_as_needed(self) -> None:
        def count(options: dict, label: str) -> int:
            return sum(label in loc.name for loc in generate([options], 1).get_locations(1))
        self.assertEqual([count({}, ": Chest "), count({}, "Achievement: ")], [68, 26])
        giants = {"figure_pool": 1}
        self.assertEqual([count(giants, ": Chest "), count(giants, "Achievement: ")], [49, 0])

    def test_shop_hats_need_their_shop(self) -> None:
        from BaseClasses import CollectionState
        from ..data.levels import SHOP_HATS
        multiworld = generate([{}], 1)
        world = multiworld.worlds[1]
        state = CollectionState(multiworld)
        # Chapters 1 and 2 are open from the start, and with them the Dread-Yacht.
        for name in ("Junkyard Isles: Auric's Shop: Cowboy Hat", "Dread-Yacht: Hatterson's Shop: Straw Hat"):
            self.assertTrue(multiworld.get_location(name, 1).can_reach(state), name)
        for item in multiworld.itempool:
            if item.name != "Progressive Chapter Unlock":
                state.collect(item, prevent_sweep=True)
        name = "Rumbletown: Auric's Shop: " + SHOP_HATS["Rumbletown"][0][0]
        self.assertFalse(multiworld.get_location(name, 1).can_reach(state), name)
        state.collect(world.create_item("Progressive Chapter Unlock"), prevent_sweep=True)
        self.assertTrue(multiworld.get_location(name, 1).can_reach(state), name)

    def test_chapters_open_in_order(self) -> None:
        """Chapters 1 and 2 need no unlock, Chapter k needs k - 2; no unlock is left over, and the mod is
        told the same number."""
        from BaseClasses import CollectionState
        from ..data.levels import STORY
        for cap in (0, 1):
            with self.subTest(level_cap=cap):
                multiworld = generate([{"level_cap": cap}], 1)
                world = multiworld.worlds[1]
                unlocks = [i for i in multiworld.itempool if i.name == "Progressive Chapter Unlock"]
                self.assertEqual(len(unlocks), len(STORY) - 2)
                self.assertEqual(world.fill_slot_data()["chapter_unlocks"], 2)
                start = CollectionState(multiworld)
                self.assertTrue(start.can_reach_region("Junkyard Isles", 1))
                self.assertFalse(start.can_reach_region("Rumbletown", 1))
                state = CollectionState(multiworld)
                for item in multiworld.itempool:
                    if item.name != "Progressive Chapter Unlock":
                        state.collect(item, prevent_sweep=True)
                for count in range(len(unlocks) + 1):
                    opened = [c.number for c in STORY if state.can_reach_region(c.name, 1)]
                    self.assertEqual(opened, list(range(1, count + 3)))
                    if count < len(unlocks):
                        state.collect(unlocks[count], prevent_sweep=True)


class TestNotInGameYet(unittest.TestCase):
    """Options GiantsRecomp has no checks or effects for are turned off, whatever a YAML says."""

    def test_turned_off(self) -> None:
        from .. import SkylandersGiantsWorld
        from ..options import NOT_IN_GAME_OFF
        SkylandersGiantsWorld.allow_not_in_game = False
        try:
            multiworld = generate([{name: (1 if name.startswith("death_link") else True) for name in NOT_IN_GAME_OFF}], 1)
        finally:
            SkylandersGiantsWorld.allow_not_in_game = True
        options = multiworld.worlds[1].options
        for name, off in NOT_IN_GAME_OFF.items():
            self.assertEqual(getattr(options, name).value, off, name)
        # Achievements can be checks without their option ("Skystones Superstar" is finishing Chapter 4).
        names = {loc.name for loc in multiworld.get_locations(1) if not loc.name.startswith("Achievement: ")}
        self.assertFalse(any(n.startswith(("Heroic Challenge", "Arena")) or "Skystones" in n
                             for n in names))


class TestUpgradeGating(unittest.TestCase):
    """Upgradesanity: an upgrade's location needs as many of its Progressive Upgrade items as its tier,
    which is what the game's shop asks before it sells the tier."""

    def _check(self, per_character: bool) -> None:
        from BaseClasses import CollectionState
        from ..items import GLOBAL_UPGRADE, new_in_giants, soul_gem_item, upgrade_item, upgrade_slots
        multiworld = generate([{"upgradesanity": True, "upgrade_progression": int(per_character)}], 1)
        world = multiworld.worlds[1]
        base = CollectionState(multiworld)
        for f in world.pool_figures:
            base.collect(world.create_item(f.name), prevent_sweep=True)
        owners = world._upgrade_owners()
        gem = next(o for o, fs in owners.items() if new_in_giants(fs))
        wow = next(o for o, fs in owners.items() if "Wow Pow" in upgrade_slots(fs))
        pool = [i.name for i in multiworld.itempool if i.player == 1]
        self.assertNotEqual(gem, wow)
        for owner in (gem, wow, "Spyro"):
            slots = upgrade_slots(owners[owner])
            item = upgrade_item(owner) if per_character else GLOBAL_UPGRADE
            self.assertEqual(pool.count(item), 7)
            gem_item = soul_gem_item(owner)
            self.assertEqual(pool.count(gem_item), 1)
            loc = multiworld.get_location(f"{owner}: Soul Gem Upgrade", 1)
            have = base.copy()
            for _ in range(4):
                have.collect(world.create_item(item), prevent_sweep=True)
            self.assertFalse(loc.can_reach(have), "Soul Gem Upgrade without its item")
            have.collect(world.create_item(gem_item), prevent_sweep=True)
            self.assertTrue(loc.can_reach(have))
            have = base.copy()
            have.collect(world.create_item(gem_item), prevent_sweep=True)
            self.assertFalse(loc.can_reach(have), "Soul Gem Upgrade before the basic ones")
            if "Wow Pow" in slots:
                self.assertEqual(pool.count(f"Wow Pow ({owner})"), 1)
                loc = multiworld.get_location(f"{owner}: Wow Pow", 1)
                self.assertFalse(loc.can_reach(base))
                have = base.copy()
                have.collect(world.create_item(f"Wow Pow ({owner})"), prevent_sweep=True)
                self.assertFalse(loc.can_reach(have), "Wow Pow before the chain")
                for _ in range(7):
                    have.collect(world.create_item(item), prevent_sweep=True)
                self.assertFalse(loc.can_reach(have), "Wow Pow before the Soul Gem Upgrade")
                have.collect(world.create_item(gem_item), prevent_sweep=True)
                self.assertTrue(loc.can_reach(have))
            for need in range(1, 8):
                loc = multiworld.get_location(f"{owner}: Upgrade {need}", 1)
                have = base.copy()
                for _ in range(need - 1):
                    have.collect(world.create_item(item), prevent_sweep=True)
                self.assertFalse(loc.can_reach(have), f"{owner}: Upgrade {need} with {need - 1}")
                have.collect(world.create_item(item), prevent_sweep=True)
                self.assertTrue(loc.can_reach(have), f"{owner}: Upgrade {need} with {need}")

    def test_per_character(self) -> None:
        self._check(True)

    def test_soul_gems_of_every_character(self) -> None:
        """Characters from Spyro's Adventure: a Soul Gem item and an upgrade check, no pickup; the ids of
        earlier seeds stay where they were."""
        from ..items import ITEM_NAME_TO_ID, new_in_giants
        from ..locations import LOCATION_NAME_TO_ID
        for on in (True, False):
            multiworld = generate([{"upgradesanity": on}], 1)
            world = multiworld.worlds[1]
            pool = [i.name for i in multiworld.itempool]
            names = {loc.name for loc in multiworld.get_locations(1)}
            for owner, figures in world._upgrade_owners().items():
                expected = 1 if on or new_in_giants(figures) else 0
                self.assertEqual(pool.count(f"Soul Gem ({owner})"), expected, owner)
                self.assertEqual(f"{owner}: Soul Gem Upgrade" in names, on, owner)
            self.assertEqual(world.fill_slot_data()["all_soul_gems"], int(on))
        self.assertEqual((LOCATION_NAME_TO_ID["Spyro: Upgrade 5"], LOCATION_NAME_TO_ID["Spyro: Wow Pow"]),
                         (2208100591, 2208100594))
        for ids, first in ((LOCATION_NAME_TO_ID, "Bash: Soul Gem Upgrade"), (ITEM_NAME_TO_ID, "Soul Gem (Bash)")):
            self.assertEqual(ids[first], max(ids.values()) - 31)

    def test_global(self) -> None:
        self._check(False)


class TestUpgradesWithoutUpgradesanity(unittest.TestCase):
    """Progressive Upgrades are in every seed; Upgradesanity only makes the upgrades checks (0.0.22)."""

    def test_items_without_checks(self) -> None:
        from itertools import product
        from BaseClasses import ItemClassification
        for pool, variants, cap, progression, achievements in product((0, 1), repeat=5):
            options = {"figure_pool": pool, "variants": variants, "level_cap": cap, "upgradesanity": False,
                       "upgrade_progression": progression, "achievementsanity": achievements}
            with self.subTest(options):
                multiworld = generate([options], 1)
                world = multiworld.worlds[1]
                upgrades = [i for i in multiworld.itempool if i.name.startswith("Progressive Upgrade")]
                self.assertEqual([i.name for i in upgrades], ["Progressive Upgrade"] * 7)
                expected = ItemClassification.progression if achievements else ItemClassification.useful
                self.assertEqual({i.classification for i in upgrades}, {expected})
                self.assertFalse(any(i.name.startswith("Wow Pow (") for i in multiworld.itempool))
                self.assertFalse(any(": Upgrade " in loc.name and not loc.name.startswith("Achievement: ")
                                     or loc.name.endswith((": Soul Gem Upgrade", ": Wow Pow"))
                                     for loc in multiworld.get_locations(1)))
                data = world.fill_slot_data()
                self.assertEqual((data["progressive_upgrades"], data["upgradesanity"], data["upgrade_progression"]), (1, 0, 0))

    def test_with_upgradesanity_the_choice_stands(self) -> None:
        for progression in (0, 1):
            data = generate([{"upgradesanity": True, "upgrade_progression": progression}], 1).worlds[1].fill_slot_data()
            self.assertEqual((data["progressive_upgrades"], data["upgradesanity"], data["upgrade_progression"]),
                             (1, 1, progression))

    def test_upgrade_uniter_needs_the_chain(self) -> None:
        from BaseClasses import CollectionState
        multiworld = generate([{"achievementsanity": True}], 1)
        world = multiworld.worlds[1]
        location = multiworld.get_location("Achievement: Upgrade Uniter", 1)
        state = CollectionState(multiworld)
        for _ in range(6):
            state.collect(world.create_item("Progressive Upgrade"), prevent_sweep=True)
        self.assertFalse(location.can_reach(state))
        state.collect(world.create_item("Progressive Upgrade"), prevent_sweep=True)
        self.assertTrue(location.can_reach(state))


class TestPickupNeeds(unittest.TestCase):
    def test_mapped_kinds_cover_every_pickup(self):
        from ..data.levels import PACKS, PICKUP_NEEDS, STORY
        from ..locations import chapter_locations
        by_name = {c.name: c for c in STORY + PACKS}
        for chapter, kinds in PICKUP_NEEDS.items():
            c = by_name[chapter]
            for kind, needs in kinds.items():
                names = chapter_locations(c)[kind]
                self.assertGreaterEqual(len(needs), len(names), f"{chapter} {kind}")
                for need in needs:
                    for n in need:
                        self.assertIn(n, set(c.zones) | {"Giant"}, f"{chapter} {kind}")


class TestAdventurePacks(unittest.TestCase):
    def test_everything_in_a_pack_is_in_logic_with_its_figure(self) -> None:
        """Completing an adventure pack and all it holds are checks for any item, reached with the pack's
        figure, a Giant and the elements of its gates; without its figure in the pool the pack is left out."""
        from BaseClasses import CollectionState, LocationProgressType
        from ..data.levels import PACKS
        from ..locations import chapter_locations
        for pool in ("all_compatible", "giants_releases"):
            multiworld = generate([{"figure_pool": pool, "chestsanity": True}], 1)
            world = multiworld.worlds[1]
            items = [i.name for i in multiworld.itempool]
            for pack in PACKS:
                expected = {n for kind, names in chapter_locations(pack).items() if kind != "skystones" for n in names}
                locations = [loc for loc in multiworld.get_locations(1) if loc.name.startswith(pack.name + ": ")]
                if pool == "giants_releases":
                    self.assertEqual((items.count(pack.name), locations), (0, []))
                    continue
                self.assertEqual(items.count(pack.name), 1)
                self.assertEqual({loc.name for loc in locations}, expected)
                have = CollectionState(multiworld)
                for f in world.pool_figures:
                    if f.kind == "skylander" and (f.giant or f.element in pack.zones):
                        have.collect(world.create_item(f.name), prevent_sweep=True)
                for loc in locations:
                    self.assertNotEqual(loc.progress_type, LocationProgressType.EXCLUDED)
                    self.assertFalse(loc.can_reach(have), loc.name)
                have.collect(world.create_item(pack.name), prevent_sweep=True)
                for loc in locations:
                    self.assertTrue(loc.can_reach(have), loc.name)
