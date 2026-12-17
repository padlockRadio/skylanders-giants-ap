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


class TestAreasanity(unittest.TestCase):
    def test_one_per_elemental_zone(self) -> None:
        multiworld = generate([{"areasanity": True}], 1)
        areas = {loc.name for loc in multiworld.get_locations(1) if ": Elemental Area " in loc.name}
        self.assertEqual(len(areas), sum(len(c.zones) for c in multiworld.worlds[1].chapters))
        self.assertIn("Time of the Giants: Elemental Area 3", areas)

    def test_off_by_default(self) -> None:
        multiworld = generate([{}], 1)
        self.assertFalse(any(": Elemental Area " in loc.name for loc in multiworld.get_locations(1)))


class TestNotInGameYet(unittest.TestCase):
    """Options GiantsRecomp has no checks or effects for are turned off, whatever a YAML says."""

    def test_turned_off(self) -> None:
        from .. import SkylandersGiantsWorld
        from ..options import NOT_IN_GAME_OFF
        SkylandersGiantsWorld.allow_not_in_game = False
        try:
            multiworld = generate([{name: True for name in NOT_IN_GAME_OFF}], 1)
        finally:
            SkylandersGiantsWorld.allow_not_in_game = True
        options = multiworld.worlds[1].options
        for name, off in NOT_IN_GAME_OFF.items():
            self.assertEqual(getattr(options, name).value, off, name)
        names = {loc.name for loc in multiworld.get_locations(1)}
        self.assertFalse(any(n.startswith(("Heroic Challenge", "Arena")) or ": Upgrade " in n or "Skystones" in n
                             for n in names))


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
