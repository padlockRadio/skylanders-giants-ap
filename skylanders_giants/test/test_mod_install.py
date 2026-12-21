"""The client's copy of archipelago.dll into GiantsRecomp's mods folder (mod_install.py)."""
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from .. import mod_install
from ..mod_install import Result


class TestModInstall(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.game = Path(self.dir.name) / "Giants Recompiled"
        self.game.mkdir()
        (self.game / mod_install.GAME_EXE).write_bytes(b"MZ")
        self.target = self.game / "mods" / mod_install.DLL_NAME

    def tearDown(self) -> None:
        self.dir.cleanup()

    def test_installs_then_up_to_date(self) -> None:
        self.assertIs(mod_install.install(self.game, b"one"), Result.INSTALLED)
        self.assertEqual(self.target.read_bytes(), b"one")
        self.assertIs(mod_install.install(self.game, b"one"), Result.UP_TO_DATE)

    def test_replaces_another_version(self) -> None:
        mod_install.install(self.game, b"one")
        self.assertIs(mod_install.install(self.game, b"two"), Result.INSTALLED)
        self.assertEqual(self.target.read_bytes(), b"two")
        self.assertFalse((self.game / "mods" / (mod_install.DLL_NAME + ".new")).exists())

    def test_needs_the_game_and_the_dll(self) -> None:
        self.assertIs(mod_install.install(Path(self.dir.name), b"one"), Result.NO_GAME)
        self.assertIs(mod_install.install(self.game, None), Result.NO_DLL)
        self.assertFalse(self.target.exists())

    def test_unwritable_folder_is_a_failure_not_in_use(self) -> None:
        with mock.patch.object(Path, "write_bytes", side_effect=PermissionError):
            self.assertIs(mod_install.install(self.game, b"one"), Result.FAILED)

    def test_held_dll_is_in_use(self) -> None:
        mod_install.install(self.game, b"one")
        with mock.patch.object(mod_install.os, "replace", side_effect=PermissionError):
            self.assertIs(mod_install.install(self.game, b"two"), Result.IN_USE)
        self.assertEqual(self.target.read_bytes(), b"one")
        self.assertFalse((self.game / "mods" / (mod_install.DLL_NAME + ".new")).exists())
