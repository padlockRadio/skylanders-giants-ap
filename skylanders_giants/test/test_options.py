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

    def test_hats_without_item(self) -> None:
        """The game is told exactly the hats whose item the pool had no room for."""
        from ..data.levels import HAT_IDS, HATS, SHOP_HATS
        for options in ({}, {"variants": True}, {"level_cap": True}, {"chestsanity": True, "achievementsanity": True}):
            with self.subTest(options):
                multiworld = generate([options], 1)
                pool = {item.name for item in multiworld.itempool}
                missing = {fig - 1 for hats in (*HATS.values(), *SHOP_HATS.values()) for name, fig in hats if name not in pool}
                self.assertEqual(set(multiworld.worlds[1].fill_slot_data()["hats_without_item"]), missing)
        self.assertEqual(set(HAT_IDS), set(HATS))

    def test_shop_hats_need_their_shop(self) -> None:
        from BaseClasses import CollectionState
        multiworld = generate([{}], 1)
        world = multiworld.worlds[1]
        state = CollectionState(multiworld)
        names = ("Junkyard Isles: Auric's Shop: Cowboy Hat", "Dread-Yacht: Hatterson's Shop: Straw Hat")
        for name in names:
            self.assertFalse(multiworld.get_location(name, 1).can_reach(state), name)
        state.collect(world.create_item("Progressive Chapter Unlock"), prevent_sweep=True)
        for name in names:
            self.assertTrue(multiworld.get_location(name, 1).can_reach(state), name)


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
        names = {loc.name for loc in multiworld.get_locations(1)}
        self.assertFalse(any(n.startswith(("Heroic Challenge", "Arena")) or "Skystones" in n
                             for n in names))


class TestUpgradeGating(unittest.TestCase):
    """Upgradesanity: an upgrade's location needs as many of its Progressive Upgrade items as its tier,
    which is what the game's shop asks before it sells the tier."""

    def _check(self, per_character: bool) -> None:
        from BaseClasses import CollectionState
        from ..items import GLOBAL_UPGRADE, soul_gem_item, upgrade_item, upgrade_slots
        multiworld = generate([{"upgradesanity": True, "upgrade_progression": int(per_character)}], 1)
        world = multiworld.worlds[1]
        base = CollectionState(multiworld)
        for f in world.pool_figures:
            base.collect(world.create_item(f.name), prevent_sweep=True)
            if f.character and soul_gem_item(f.character) in world.item_name_to_id:
                base.collect(world.create_item(soul_gem_item(f.character)), prevent_sweep=True)
        owners = world._upgrade_owners()
        gem = next(o for o, fs in owners.items() if "Soul Gem Upgrade" in upgrade_slots(fs))
        wow = next(o for o, fs in owners.items() if "Wow Pow" in upgrade_slots(fs))
        pool = [i.name for i in multiworld.itempool if i.player == 1]
        for owner in (gem, wow):
            slots = upgrade_slots(owners[owner])
            item = upgrade_item(owner) if per_character else GLOBAL_UPGRADE
            self.assertEqual(pool.count(item), 7)
            if "Soul Gem Upgrade" in slots:
                self.assertTrue(multiworld.get_location(f"{owner}: Soul Gem Upgrade", 1).can_reach(base))
            if "Wow Pow" in slots:
                self.assertEqual(pool.count(f"Wow Pow ({owner})"), 1)
                loc = multiworld.get_location(f"{owner}: Wow Pow", 1)
                self.assertFalse(loc.can_reach(base))
                have = base.copy()
                have.collect(world.create_item(f"Wow Pow ({owner})"), prevent_sweep=True)
                self.assertFalse(loc.can_reach(have), "Wow Pow before the chain")
                for _ in range(7):
                    have.collect(world.create_item(item), prevent_sweep=True)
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

    def test_global(self) -> None:
        self._check(False)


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
