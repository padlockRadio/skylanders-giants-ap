"""The client's game memory reader (game_memory.py), on a fake process."""
import tempfile
import unittest
from pathlib import Path

from ..game_memory import HEAP_START, GuestMemory, guest_base_from_logs


class FakeProcess:
    def __init__(self, start: int, memory: bytearray, chunk: int = 1000) -> None:
        self.start, self.memory, self.chunk = start, memory, chunk

    def read(self, address: int, size: int) -> bytes | None:
        at = address - self.start
        return bytes(self.memory[at:at + size]) if 0 <= at < len(self.memory) else None

    def write(self, address: int, data: bytes) -> bool:
        at = address - self.start
        self.memory[at:at + len(data)] = data
        return True

    def regions(self, start: int, end: int):
        at = max(start, self.start)
        stop = min(end, self.start + len(self.memory))
        while at < stop:
            yield at, min(self.chunk, stop - at)
            at += self.chunk

    def close(self) -> None:
        pass


BASE = 0x100000000


class TestGuestMemory(unittest.TestCase):
    def setUp(self) -> None:
        self.raw = bytearray(0x4000)
        self.memory = GuestMemory(FakeProcess(BASE + HEAP_START, self.raw), BASE)

    def test_find_across_chunks(self) -> None:
        pattern = bytes(4) + b"\x07" + bytes(20) + b"\x08"
        self.raw[990:990 + len(pattern)] = pattern
        self.assertEqual(self.memory.find(pattern), [HEAP_START + 990])

    def test_find_needs_every_byte(self) -> None:
        pattern = b"\x07\x00\x00\x08"
        self.raw[100:104] = b"\x07\x01\x00\x08"
        self.assertEqual(self.memory.find(pattern), [])

    def test_read_write_big_endian(self) -> None:
        self.assertTrue(self.memory.write(HEAP_START + 8, (0x12345678).to_bytes(4, "big")))
        self.assertEqual(self.memory.u32(HEAP_START + 8), 0x12345678)


class TestGuestBase(unittest.TestCase):
    def test_from_log(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "giantsrecomp_001.log").write_text(
                "[2026-12-07 20:21:19.059] [info] [sys] [t1] Guest memory arena mapped: virtual base "
                "0x0000000100000000, physical base 0x0000000200000000\n")
            self.assertEqual(guest_base_from_logs(Path(folder)), BASE)

    def test_no_logs(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(guest_base_from_logs(Path(folder)))
