from BaseClasses import LocationProgressType

from ..data.achievements import ACHIEVEMENTS, achievement_location
from ..items import FIGURES, PAINT_ONLY_BASE
from . import SkylandersGiantsTestBase


class TestDefault(SkylandersGiantsTestBase):
    def test_starting_figures(self) -> None:
        start = self.world.starting_figures
        self.assertEqual(len(start), 3)
        self.assertTrue(start[0].giant)
        self.assertEqual(len({f.name for f in start}), 3)

    def test_pool_is_all_compatible(self) -> None:
        # All Compatible is the default since 0.0.12.
        self.assertFalse(all(f.giants_release for f in self.world.pool_figures))
        self.assertFalse(any(f.is_variant for f in self.world.pool_figures))


class TestEverything(SkylandersGiantsTestBase):
    options = {
        "figure_pool": "all_compatible", "variants": True, "chestsanity": True, "heroicsanity": True,
        "arenasanity": True, "stonesanity": True, "upgradesanity": True,
        "upgrade_progression": "progressive_characters", "gold_xp_boosts": 50, "level_cap": True, "achievementsanity": True,
    }

    def test_all_figures_in_pool_or_start(self) -> None:
        names = {i.name for i in self.multiworld.itempool} | {f.name for f in self.world.starting_figures}
        self.assertTrue({f.name for f in FIGURES} <= names)


class TestNamedStart(SkylandersGiantsTestBase):
    options = {"starting_giant": "tree_rex", "starting_skylander_1": "Pop Fizz",
               "starting_skylander_2": "Spyro (Series 2)", "goal": "legendary_treasures",
               "chestsanity": True, "stonesanity": True}

    def test_named(self) -> None:
        self.assertEqual([f.name for f in self.world.starting_figures], ["Tree Rex", "Pop Fizz", "Spyro (Series 2)"])


class TestUpgradesGlobal(SkylandersGiantsTestBase):
    options = {"upgradesanity": True, "upgrade_progression": "progressive_upgrades"}


class TestNoChapterUnlocks(SkylandersGiantsTestBase):
    options = {"chestsanity": True}


class TestAchievements(SkylandersGiantsTestBase):
    options = {"achievementsanity": True, "chestsanity": True, "level_cap": True}

    def test_all_achievements_are_checks(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertEqual({achievement_location(a) for a in ACHIEVEMENTS} - names, set())

    def test_hard_ones_hold_no_progression(self) -> None:
        for a in ACHIEVEMENTS:
            if a.hard:
                location = self.multiworld.get_location(achievement_location(a), self.player)
                self.assertEqual(location.progress_type, LocationProgressType.EXCLUDED, a.name)


class TestPaintOnly(SkylandersGiantsTestBase):
    options = {"figure_pool": "all_compatible", "variants": True, "chestsanity": True, "stonesanity": True,
               "heroicsanity": True, "arenasanity": True, "achievementsanity": True}

    def test_no_paint_only_items(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        self.assertEqual(names & set(PAINT_ONLY_BASE), set())
        self.assertIn("Granite Crusher", names | {f.name for f in self.world.starting_figures})


class TestBoosts(SkylandersGiantsTestBase):
    options = {"gold_xp_boosts": 100, "chestsanity": True, "figure_pool": "giants_releases"}  # room for filler

    def test_all_filler_is_boosts(self) -> None:
        from ..items import BOOST_ITEM, FILLER
        names = [i.name for i in self.multiworld.itempool]
        self.assertIn(BOOST_ITEM, names)
        self.assertFalse(any(n in FILLER for n in names))
