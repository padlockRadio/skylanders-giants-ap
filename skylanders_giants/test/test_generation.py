from ..items import FIGURES
from . import SkylandersGiantsTestBase


class TestDefault(SkylandersGiantsTestBase):
    def test_starting_figures(self) -> None:
        start = self.world.starting_figures
        self.assertEqual(len(start), 3)
        self.assertTrue(start[0].giant)
        self.assertEqual(len({f.name for f in start}), 3)

    def test_pool_is_giants_releases(self) -> None:
        self.assertTrue(all(f.giants_release for f in self.world.pool_figures))
        self.assertFalse(any(f.is_variant for f in self.world.pool_figures))


class TestEverything(SkylandersGiantsTestBase):
    options = {
        "figure_pool": "all_compatible", "variants": True, "chestsanity": True, "heroicsanity": True,
        "arenasanity": True, "stonesanity": True, "starsanity": True, "upgradesanity": True,
        "upgrade_progression": "progressive_variants", "level_cap": True,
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
    options = {"chapter_unlocks": False, "chestsanity": True}
