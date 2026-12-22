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
        from ..data.levels import STORY, has_treasure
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
                                     | {legendary_treasure_item(c.name) for c in world.chapters if has_treasure(c)},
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
        self.assertEqual([count({}, ": Chest "), count({}, "Achievement: ")], [77, 17])
        giants = {"figure_pool": 1}
        self.assertEqual([count(giants, ": Chest "), count(giants, "Achievement: ")], [49, 0])

    def test_shop_hats_need_their_shop(self) -> None:
        from BaseClasses import CollectionState
        from ..data.levels import SHOP_HATS
        multiworld = generate([{}], 1)
        world = multiworld.worlds[1]
        state = CollectionState(multiworld)
        # Chapters 1 and 2 are open from the start, and with them the Dread-Yacht.
        name = "Junkyard Isles: Auric's Shop: Cowboy Hat"
        self.assertTrue(multiworld.get_location(name, 1).can_reach(state), name)
        # Hatterson's door opens with the Dragon Engine, once its item arrived (0.0.27).
        straw = multiworld.get_location("Dread-Yacht: Hatterson's Shop: Straw Hat", 1)
        self.assertFalse(straw.can_reach(state))
        engine = world.create_item("Legendary Treasure (Kaos' Castle)")
        self.assertTrue(engine.advancement)
        with_engine = state.copy()
        with_engine.collect(engine, prevent_sweep=True)
        self.assertTrue(straw.can_reach(with_engine))
        self.assertTrue(straw.item_rule(world.create_item("Progressive Chapter Unlock")))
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
        self.assertEqual((LOCATION_NAME_TO_ID["Bash: Soul Gem Upgrade"], ITEM_NAME_TO_ID["Soul Gem (Bash)"]),
                         (2208101168, 2208000443))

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

    def test_every_chest_of_the_levels_is_a_check(self):
        """0.0.27: 4 in each chapter and pack but Darklight Crypt (1), the later ones' ids after all others."""
        from ..data.levels import PACKS, STORY, late_chests
        from ..locations import LOCATION_NAME_TO_ID
        for c in STORY + PACKS:
            self.assertEqual(c.chests, 1 if c.name == "Darklight Crypt" else 4, c.name)
        late = [LOCATION_NAME_TO_ID[f"{c.name}: Chest {k}"] for c in STORY + PACKS for k in late_chests(c)]
        self.assertEqual(len(late), 9)
        self.assertEqual(sorted(late), sorted(LOCATION_NAME_TO_ID.values())[-9:])

    def test_every_gate_holds_something(self):
        """A gate no pickup needs is one the table forgot; every chapter with gates is in the table."""
        from ..data.levels import PACKS, PICKUP_NEEDS, STORY
        for c in STORY + PACKS:
            needed = {n for needs in PICKUP_NEEDS.get(c.name, {}).values() for need in needs for n in need}
            self.assertEqual(needed - {"Giant"}, set(c.zones), c.name)

    def test_skystones_needs_match_the_opponents(self):
        from ..data.levels import SKYSTONES, SKYSTONES_NEEDS, STORY
        zones = {c.name: set(c.zones) | {"Giant"} for c in STORY}
        for chapter, needs in SKYSTONES_NEEDS.items():
            self.assertEqual(len(needs), len(SKYSTONES[chapter]))
            self.assertLessEqual({n for need in needs for n in need}, zones[chapter])

    def test_every_gate_element_is_in_the_pool(self):
        """Whatever the figure pool, each gate has a Skylander that opens it, and there is a Giant."""
        from itertools import product
        for pool, variants in product((0, 1), repeat=2):
            world = generate([{"figure_pool": pool, "variants": variants}], 1).worlds[1]
            elements = {f.element for f in world.pool_figures if f.kind == "skylander"}
            self.assertLessEqual({z for c in world.chapters for z in c.zones}, elements)
            self.assertTrue(any(f.giant for f in world.pool_figures))

    def test_pickups_are_reached_as_the_table_says(self):
        """Every pickup of every chapter: out of reach with every figure except one element of its needs."""
        from BaseClasses import CollectionState
        from ..data.levels import PACKS, PICKUP_NEEDS, STORY
        from ..locations import chapter_locations
        multiworld = generate([{"figure_pool": 0, "chestsanity": True}], 1)
        world = multiworld.worlds[1]
        for missing in ("Air", "Earth", "Fire", "Water", "Magic", "Tech", "Life", "Undead"):
            state = CollectionState(multiworld)
            start = [f for f in world.starting_figures if f.element == missing]
            if start:
                state.prog_items[1].clear()
            for f in world.pool_figures:
                if f.element != missing:
                    state.collect(world.create_item(f.name), prevent_sweep=True)
            for _ in range(len(STORY)):
                state.collect(world.create_item("Progressive Chapter Unlock"), prevent_sweep=True)
            for c in STORY + PACKS:
                for kind, needs in PICKUP_NEEDS.get(c.name, {}).items():
                    names = [n for n in chapter_locations(c)[kind] if n in {l.name for l in multiworld.get_locations(1)}]
                    open_ones = sum(missing not in need for need in needs)
                    reached = [multiworld.get_location(n, 1).can_reach(state) for n in names]
                    self.assertEqual(reached, [k < open_ones for k in range(len(names))], (c.name, kind, missing))


class TestAdventurePacks(unittest.TestCase):
    def test_everything_in_a_pack_is_in_logic_with_its_figure(self) -> None:
        """Completing an adventure pack and all it holds are checks for any item, reached with the pack's
        figure, a Giant and the elements of its gates; without its figure in the pool the pack is left out."""
        from BaseClasses import CollectionState, LocationProgressType
        from ..data.levels import NOT_IN_LEVEL, PACKS
        from ..locations import chapter_locations
        for pool in ("all_compatible", "giants_releases"):
            multiworld = generate([{"figure_pool": pool, "chestsanity": True}], 1)
            world = multiworld.worlds[1]
            items = [i.name for i in multiworld.itempool]
            for pack in PACKS:
                expected = {n for kind, names in chapter_locations(pack).items() if kind != "skystones" and (pack.name, kind) not in NOT_IN_LEVEL for n in names}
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


class TestHeroicsanity(unittest.TestCase):
    def _state(self, multiworld, names):
        from BaseClasses import CollectionState
        state = CollectionState(multiworld)
        for name in names:
            state.collect(multiworld.worlds[1].create_item(name), prevent_sweep=True)
        return state

    def test_every_challenge_is_one_check(self) -> None:
        """All 45, in every figure pool, and none without the option."""
        from ..locations import HEROIC_LOCATIONS
        self.assertEqual(len(set(HEROIC_LOCATIONS)), 45)
        for pool, variants in ((0, 0), (0, 1), (1, 0), (1, 1)):
            multiworld = generate([{"heroicsanity": True, "figure_pool": pool, "variants": variants}], 1)
            names = [loc.name for loc in multiworld.get_locations(1) if loc.name.startswith("Heroic Challenge: ")]
            self.assertEqual(sorted(names), sorted(HEROIC_LOCATIONS))
            self.assertEqual(multiworld.worlds[1].fill_slot_data()["heroicsanity"], 1)
        self.assertFalse([loc for loc in generate([{}], 1).get_locations(1) if loc.name.startswith("Heroic Challenge")])

    def test_a_challenge_needs_what_opens_it(self) -> None:
        """A character's Giants release (not one from Spyro's Adventure), or Auric's shop, or nothing."""
        from ..data.levels import HEROIC_CHALLENGES, STORY
        from ..locations import HEROIC_LOCATIONS
        multiworld = generate([{"heroicsanity": True, "figure_pool": "all_compatible", "variants": True}], 1)
        world = multiworld.worlds[1]
        start = {f.character for f in world.starting_figures}
        everything = [i.name for i in multiworld.itempool]
        chapters = {c.name: c for c in STORY}
        for challenge, name in zip(HEROIC_CHALLENGES, HEROIC_LOCATIONS):
            with self.subTest(name):
                location = multiworld.get_location(name, 1)
                if challenge.character:
                    figures = [f for f in world.pool_figures if f.character == challenge.character]
                    old = [f.name for f in figures if not f.giants_release]
                    self.assertEqual(location.can_reach(self._state(multiworld, old)), challenge.character in start)
                    for f in figures:
                        if f.giants_release:
                            self.assertTrue(location.can_reach(self._state(multiworld, [f.name])), f.name)
                elif challenge.shop in chapters:
                    self.assertFalse(location.can_reach(self._state(multiworld, [])))
                    without = [n for n in everything if n != "Progressive Chapter Unlock"]
                    self.assertFalse(location.can_reach(self._state(multiworld, without)))
                    unlocks = ["Progressive Chapter Unlock"] * (chapters[challenge.shop].number - 2)
                    self.assertTrue(location.can_reach(self._state(multiworld, without + unlocks)))
                else:
                    self.assertTrue(location.can_reach(self._state(multiworld, [])))


class TestStonesanity(unittest.TestCase):
    def test_every_opponent_is_one_check(self) -> None:
        from ..data.levels import HUB_SKYSTONES, SKYSTONES, STORY
        from ..locations import skystones_locations
        expected = [n for where in SKYSTONES for n in skystones_locations(where)]
        self.assertEqual(len(set(expected)), 24)
        self.assertLessEqual(set(SKYSTONES) - {HUB_SKYSTONES}, {c.name for c in STORY})
        multiworld = generate([{"stonesanity": True}], 1)
        names = [loc.name for loc in multiworld.get_locations(1) if ": Skystones: " in loc.name]
        self.assertEqual(sorted(names), sorted(expected))
        self.assertFalse([loc for loc in generate([{}], 1).get_locations(1) if ": Skystones: " in loc.name])

    def test_the_first_stones_are_won_in_chapter_4(self) -> None:
        """Without stones nobody plays: no opponent is in logic before Chapter 4 opens, and then Fangs is."""
        from BaseClasses import CollectionState
        multiworld = generate([{"stonesanity": True}], 1)
        world = multiworld.worlds[1]
        opponents = [loc for loc in multiworld.get_locations(1) if ": Skystones: " in loc.name]
        state = CollectionState(multiworld)
        for item in multiworld.itempool:
            if item.name != "Progressive Chapter Unlock":
                state.collect(item, prevent_sweep=True)
        for unlocks, expected in ((0, 0), (1, 0), (2, 8), (3, 9)):  # Chapters 2-4 and the Dread-Yacht, then 5's
            have = state.copy()
            for _ in range(unlocks):
                have.collect(world.create_item("Progressive Chapter Unlock"), prevent_sweep=True)
            self.assertEqual(sum(loc.can_reach(have) for loc in opponents), expected, unlocks)
        start = CollectionState(multiworld)
        for _ in range(2):
            start.collect(world.create_item("Progressive Chapter Unlock"), prevent_sweep=True)
        self.assertTrue(multiworld.get_location("Cutthroat Carnival: Skystones: Fangs", 1).can_reach(start))

    def test_the_mod_can_tell_the_opponents_apart(self) -> None:
        """What ap_challenges.cpp goes by differs between any two opponents of a level."""
        from ..data.levels import SKYSTONES
        for where, opponents in SKYSTONES.items():
            self.assertEqual(len({(o.loot, o.moves, o.block) for o in opponents}), len(opponents), where)
            for o in opponents:
                self.assertEqual(sum(o.loot), 100, o.name)


class TestCollectionAchievements(unittest.TestCase):
    def test_they_go_by_the_items_received(self) -> None:
        """As the mod counts them (ap_bridge.cpp CheckCounted): ten different ones, or the two Soul Gems."""
        from BaseClasses import CollectionState
        from ..data.achievements import ACHIEVEMENTS, COUNTS_ITEMS
        self.assertEqual(sum(a.kind in COUNTS_ITEMS for a in ACHIEVEMENTS), 4)
        multiworld = generate([{"achievementsanity": True}], 1)
        pool = {i.name for i in multiworld.itempool}
        world = multiworld.worlds[1]
        treasures, scrolls = ([n for n in sorted(pool) if n.startswith(p)] for p in ("Legendary Treasure (", "Story Scroll ("))
        gems = ["Soul Gem (Tree Rex)", "Soul Gem (Jet-Vac)"]
        for name, needed in (("Seeker Adept", treasures[:10]), ("Hint Scholar", scrolls[-10:]), ("Soul Surfer", gems)):
            location = multiworld.get_location(f"Achievement: {name}", 1)
            state = CollectionState(multiworld)
            state.prog_items[1].clear()
            self.assertEqual(len(needed), 2 if name == "Soul Surfer" else 10)
            for item in needed:
                self.assertFalse(location.can_reach(state), name)
                state.collect(world.create_item(needed[0]), prevent_sweep=True)  # the same one again doesn't count
                state.collect(world.create_item(item), prevent_sweep=True)
            self.assertTrue(location.can_reach(state), name)

    def test_fashionista_never_holds_progression(self) -> None:
        multiworld = generate([{"achievementsanity": True}], 1)
        world = multiworld.worlds[1]
        rule = multiworld.get_location("Achievement: Fashionista", 1).item_rule
        self.assertFalse(rule(world.create_item("Progressive Chapter Unlock")))
        self.assertTrue(rule(world.create_item(world.get_filler_item_name())))
