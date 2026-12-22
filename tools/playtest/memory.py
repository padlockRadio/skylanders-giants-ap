"""The test game's memory, read and written from outside. Only ever a game started by the harness: it
takes the process it started, never one it found. The console's memory is one block at BASE, big-endian.
"""
from __future__ import annotations

import ctypes
import struct
import subprocess
from ctypes import wintypes

BASE = 0x100000000
LOW, HIGH = 0x40000000, 0xC0000000  # where the game's objects are


class Region(ctypes.Structure):
    _fields_ = [("base", ctypes.c_uint64), ("allocation", ctypes.c_uint64), ("allocated", wintypes.DWORD),
                ("partition", wintypes.WORD), ("size", ctypes.c_uint64), ("state", wintypes.DWORD),
                ("protect", wintypes.DWORD), ("type", wintypes.DWORD)]


class Memory:
    def __init__(self, process: subprocess.Popen) -> None:
        k = self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        k.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_size_t)]
        k.WriteProcessMemory.argtypes = k.ReadProcessMemory.argtypes
        k.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
        self.handle = int(process._handle)

    def read(self, address: int, size: int) -> bytes:
        buffer, got = ctypes.create_string_buffer(size), ctypes.c_size_t()
        ok = self.kernel.ReadProcessMemory(self.handle, BASE + address, buffer, size, ctypes.byref(got))
        return buffer.raw if ok else b""

    def write(self, address: int, data: bytes) -> None:
        if not self.kernel.WriteProcessMemory(self.handle, BASE + address, data, len(data), None):
            raise ctypes.WinError(ctypes.get_last_error())

    def word(self, address: int) -> int:
        data = self.read(address, 4)
        return int.from_bytes(data, "big") if data else 0

    def put(self, address: int, value: int) -> None:
        self.write(address, (value & 0xFFFFFFFF).to_bytes(4, "big"))

    def floats(self, address: int, count: int) -> tuple[float, ...]:
        data = self.read(address, 4 * count)
        return struct.unpack(f">{count}f", data) if data else (0.0,) * count

    def blocks(self):
        """(address, bytes) of all memory in use, 4 MB at a time."""
        at, region = BASE + LOW, Region()
        while at < BASE + HIGH and self.kernel.VirtualQueryEx(self.handle, at, ctypes.byref(region),
                                                              ctypes.sizeof(region)):
            end = min(region.base + region.size, BASE + HIGH)
            if region.state == 0x1000 and not region.protect & 0x101:
                for start in range(at, end, 1 << 22):
                    data = self.read(start - BASE, min(1 << 22, end - start))
                    if data:
                        yield start - BASE, data
            at = region.base + region.size

    def find(self, what: bytes) -> list[int]:
        """Where these bytes are, at whole words."""
        out = []
        for start, data in self.blocks():
            i = data.find(what)
            while i >= 0:
                if not i & 3:
                    out.append(start + i)
                i = data.find(what, i + 1)
        return out
