"""The game's heartbeat file, game.txt, as the client reads it."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock


class TestGameStatus(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        from ..client import SkylandersGiantsContext
        self.context = SkylandersGiantsContext
        self.ctx = mock.MagicMock(spec=SkylandersGiantsContext)
        self.ctx.base = Path(folder.name)
        self.ctx.last_heartbeat = {}
        self.ctx.game_fields = lambda: SkylandersGiantsContext.game_fields(self.ctx)

    def write(self, running: int = 1, age: float = 0) -> None:
        (self.ctx.base / "game.txt").write_text(
            f"running\t{running}\nheartbeat\t{int((time.time() - age) * 1000)}\nfolder\tseed_1\n", encoding="utf-8")

    def connected(self) -> bool:
        return self.context.game_status(self.ctx)[0]

    def test_no_game_yet(self) -> None:
        self.assertFalse(self.connected())

    def test_unreadable_or_half_written_file_keeps_the_game(self) -> None:
        self.write()
        self.assertTrue(self.connected())
        (self.ctx.base / "game.txt").unlink()
        self.assertTrue(self.connected())
        (self.ctx.base / "game.txt").write_text("runn", encoding="utf-8")
        self.assertTrue(self.connected())

    def test_closed_game(self) -> None:
        self.write()
        self.assertTrue(self.connected())
        self.write(running=0)
        self.assertFalse(self.connected())

    def test_heartbeat_runs_out(self) -> None:
        self.write(age=60)
        self.assertFalse(self.connected())
        (self.ctx.base / "game.txt").unlink()
        self.assertFalse(self.connected())
