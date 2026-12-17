"""Client commands take Windows paths as typed."""
import unittest
from pathlib import Path
from unittest import mock


class TestPathCommands(unittest.TestCase):
    def run_command(self, line: str, method: str) -> list:
        from ..client import SkylandersGiantsCommandProcessor, SkylandersGiantsContext
        ctx = mock.MagicMock(spec=SkylandersGiantsContext)
        ctx.logs_folder = None
        SkylandersGiantsCommandProcessor(ctx)(line)
        return [c.args for c in getattr(ctx, method).call_args_list]

    def test_install_keeps_backslashes(self) -> None:
        folder = r"D:\GitHub\GiantsRecomp\out\build\win-amd64-release"
        self.assertEqual(self.run_command(f"/install {folder}", "set_game_folder"), [(Path(folder),)])

    def test_logs_keeps_spaces_and_quotes_off(self) -> None:
        folder = r"C:\Program Files\Giants Recompiled\logs"
        self.assertEqual(self.run_command(f'/logs "{folder}"', "set_logs_folder"), [(Path(folder),)])
