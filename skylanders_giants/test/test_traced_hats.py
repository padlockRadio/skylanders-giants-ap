"""Traced Hats: the option's locations, and the client's reading of the game's log."""
import tempfile
import unittest
from pathlib import Path

from ..data.levels import HATS_BEFORE_0_0_9
from .test_hardening import generate

SLOT = "12345_1"
OTHER = "999_2"


def line(time: str, text: str) -> str:
    return f"[2026-12-12 {time}] [info] [core] [t1] {text}\n"


def folder(name: str) -> str:
    return f"Archipelago: slot folder %USERPROFILE%\\Documents\\Skylanders\\Giants\\Archipelago\\{name}, 0 checks found so far"


def use(level: str) -> str:
    return f'AP trace: use "Save - Collection Get/Set - Hat Collectable" in {level}'


PICKUP = 'AP trace:   value "collected" of "Save - Collection Get/Set - Hat Collectable" = literal 1'
READ = 'AP trace:   value "collected" of "Save - Collection Get/Set - Hat Collectable" = literal -1'


class TestTracedHatsOption(unittest.TestCase):
    def hats(self, traced: bool) -> tuple[set[str], list]:
        multiworld = generate([{"traced_hats": traced}], 1)
        hats = {loc.name for loc in multiworld.get_locations(1) if ": Hat " in loc.name}
        return hats, multiworld.worlds[1].chapters

    def test_off_keeps_the_games_own_hats(self) -> None:
        hats, chapters = self.hats(False)
        self.assertEqual(len(hats), sum(HATS_BEFORE_0_0_9[c.level] for c in chapters))
        self.assertNotIn("Rumbletown: Hat 2", hats)

    def test_on_adds_every_hat(self) -> None:
        hats, chapters = self.hats(True)
        self.assertEqual(len(hats), sum(c.hats for c in chapters))
        self.assertIn("Rumbletown: Hat 2", hats)
        self.assertIn("Time of the Giants: Hat 3", hats)


class TestTracedHatReader(unittest.TestCase):
    def setUp(self) -> None:
        from ..client import TracedHatReader
        self.Reader = TracedHatReader
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.logs = self.root / "logs"
        self.logs.mkdir()
        self.slot = self.root / SLOT
        self.slot.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, name: str, *lines: str, append: bool = False) -> None:
        with (self.logs / name).open("a" if append else "w", encoding="utf-8") as f:
            f.writelines(lines)

    def test_counts_only_past_the_games_own(self) -> None:
        self.write("giantsrecomp_001.log", line("10:00:00.000", folder(SLOT)), line("10:00:01.000", use("Level_201")),
                   line("10:00:02.000", READ), line("10:00:03.000", PICKUP))
        reader = self.Reader(self.slot)
        self.assertEqual(reader.read(self.logs), [])  # Rumbletown's first hat: the game reports it
        self.write("giantsrecomp_001.log", line("10:01:00.000", PICKUP), append=True)
        self.assertEqual(reader.read(self.logs), ["Rumbletown: Hat 2"])
        self.write("giantsrecomp_001.log", line("10:02:00.000", PICKUP), append=True)  # no third hat
        self.assertEqual(reader.read(self.logs), ["Rumbletown: Hat 2"])

    def test_other_slots_and_half_lines_left_out(self) -> None:
        self.write("giantsrecomp_001.log", line("09:00:00.000", folder(OTHER)), line("09:00:01.000", use("Level_201")),
                   line("09:00:02.000", PICKUP), line("09:00:03.000", PICKUP))
        self.write("giantsrecomp_002.log", line("10:00:00.000", folder(SLOT)), line("10:00:01.000", use("Level_213_Tutotial")),
                   line("10:00:02.000", PICKUP), line("10:01:00.000", PICKUP), "[2026-12-12 10:02:00.000] AP trace:   value")
        reader = self.Reader(self.slot)
        self.assertEqual(reader.read(self.logs), ["Time of the Giants: Hat 2"])

    def test_kept_when_the_log_is_gone(self) -> None:
        self.write("giantsrecomp_001.log", line("10:00:00.000", folder(SLOT)), line("10:00:01.000", use("Level_200")),
                   line("10:00:02.000", PICKUP), line("10:01:00.000", PICKUP))
        self.assertEqual(self.Reader(self.slot).read(self.logs), ["Molekin Mountain: Hat 2"])
        (self.logs / "giantsrecomp_001.log").unlink()
        self.assertEqual(self.Reader(self.slot).read(self.logs), ["Molekin Mountain: Hat 2"])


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
