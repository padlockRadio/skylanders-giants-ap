"""Reading and writing the running game's memory from the client (Windows only).

GiantsRecomp keeps the Xbox 360's 4 GB guest address space in one block of its own process and
writes where in its log: "Guest memory arena mapped: virtual base 0x0000000100000000, ...". A guest
address A is then the process address base + A, and the guest is big-endian. The client opens the
process (giantsrecompiled.exe) like any memory tool does, which needs no change to the game.

Nothing here writes unless asked; GuestMemory.write is the only writer.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Iterator, Protocol

PROCESS_NAMES = ("giantsrecompiled.exe",)
ARENA = re.compile(r"Guest memory arena mapped: virtual base 0x([0-9A-Fa-f]+)")
# The guest's heaps (the same range GiantsRecomp's own readers use).
HEAP_START, HEAP_END = 0x40000000, 0xC0000000


def guest_base_from_logs(logs: Path) -> int | None:
    """The guest base from the newest log that names one, or None."""
    if not logs.is_dir():
        return None
    for log in sorted(logs.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            with open(log, "rb") as f:
                head = f.read(256 * 1024).decode("utf-8", "replace")
        except OSError:
            continue
        found = ARENA.search(head)
        if found:
            return int(found.group(1), 16)
    return None


class Process(Protocol):
    def read(self, address: int, size: int) -> bytes | None: ...
    def write(self, address: int, data: bytes) -> bool: ...
    def regions(self, start: int, end: int) -> Iterator[tuple[int, int]]: ...
    def close(self) -> None: ...


class GuestMemory:
    """The guest's memory in a process: guest addresses, big-endian."""

    def __init__(self, process: Process, base: int) -> None:
        self.process = process
        self.base = base

    def read(self, address: int, size: int) -> bytes | None:
        return self.process.read(self.base + address, size)

    def write(self, address: int, data: bytes) -> bool:
        return self.process.write(self.base + address, data)

    def u32(self, address: int) -> int | None:
        data = self.read(address, 4)
        return int.from_bytes(data, "big") if data and len(data) == 4 else None

    def find(self, pattern: bytes, mask: bytes | None = None, start: int = HEAP_START,
             end: int = HEAP_END, limit: int = 8) -> list[int]:
        """Guest addresses where `pattern` is, comparing only bytes whose `mask` byte is non-zero.
        The first unmasked byte anchors the search, so a pattern should have a distinctive one."""
        if mask is None:
            mask = b"\xff" * len(pattern)
        anchor = next((i for i, m in enumerate(mask) if m and pattern[i]), None)
        if anchor is None:
            return []
        needle = pattern[anchor:anchor + 1]
        found: list[int] = []
        for host_start, size in self.process.regions(self.base + start, self.base + end):
            # A little past the chunk, so a match across two chunks is still found.
            data = self.process.read(host_start, size + len(pattern) - 1) or self.process.read(host_start, size)
            if not data:
                continue
            i = data.find(needle, anchor)
            while i != -1:
                at = i - anchor
                if at < size and at + len(pattern) <= len(data) and all(
                        not m or data[at + k] == pattern[k] for k, m in enumerate(mask)):
                    found.append(host_start - self.base + at)
                    if len(found) >= limit:
                        return found
                i = data.find(needle, i + 1)
        return found


def open_game(logs: Path) -> tuple[GuestMemory | None, str]:
    """The running game's memory, or None with why not."""
    if sys.platform != "win32":
        return None, "reading the game's memory works on Windows only"
    base = guest_base_from_logs(logs)
    if base is None:
        return None, f"no 'Guest memory arena mapped' line in the logs in {logs}"
    process = WindowsProcess.find(PROCESS_NAMES)
    if process is None:
        return None, "GiantsRecomp isn't running"
    return GuestMemory(process, base), ""


class WindowsProcess:
    """A process opened for reading and writing its memory (kernel32 through ctypes)."""

    PROCESS_VM_READ, PROCESS_VM_WRITE, PROCESS_VM_OPERATION = 0x10, 0x20, 0x08
    PROCESS_QUERY_INFORMATION = 0x400
    MEM_COMMIT = 0x1000
    READABLE = 0x02 | 0x04 | 0x08 | 0x20 | 0x40 | 0x80  # PAGE_READONLY ... PAGE_EXECUTE_WRITECOPY
    PAGE_GUARD = 0x100

    def __init__(self, handle: int) -> None:
        import ctypes
        from ctypes import wintypes
        self.ctypes, self.wintypes = ctypes, wintypes
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.handle = handle

    @classmethod
    def find(cls, names: tuple[str, ...]) -> "WindowsProcess | None":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel32.OpenProcess.restype = wintypes.HANDLE
        snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
        if not snapshot or snapshot == wintypes.HANDLE(-1).value:
            return None
        pid = None
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(entry)
            ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
            wanted = {n.lower() for n in names}
            while ok:
                if entry.szExeFile.lower() in wanted:
                    pid = entry.th32ProcessID
                    break
                ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel32.CloseHandle(snapshot)
        if pid is None:
            return None
        access = (cls.PROCESS_VM_READ | cls.PROCESS_VM_WRITE | cls.PROCESS_VM_OPERATION
                  | cls.PROCESS_QUERY_INFORMATION)
        handle = kernel32.OpenProcess(access, False, pid)
        return cls(handle) if handle else None

    def read(self, address: int, size: int) -> bytes | None:
        ctypes = self.ctypes
        buffer = ctypes.create_string_buffer(size)
        done = ctypes.c_size_t(0)
        ok = self.kernel32.ReadProcessMemory(self.wintypes.HANDLE(self.handle), ctypes.c_void_p(address),
                                             buffer, size, ctypes.byref(done))
        return buffer.raw[:done.value] if ok else None

    def write(self, address: int, data: bytes) -> bool:
        ctypes = self.ctypes
        done = ctypes.c_size_t(0)
        ok = self.kernel32.WriteProcessMemory(self.wintypes.HANDLE(self.handle), ctypes.c_void_p(address),
                                              data, len(data), ctypes.byref(done))
        return bool(ok) and done.value == len(data)

    def regions(self, start: int, end: int, chunk: int = 16 << 20) -> Iterator[tuple[int, int]]:
        ctypes, wintypes = self.ctypes, self.wintypes

        class MEMORY_BASIC_INFORMATION(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wintypes.DWORD), ("PartitionId", wintypes.WORD),
                        ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                        ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]

        info = MEMORY_BASIC_INFORMATION()
        address = start
        while address < end:
            if not self.kernel32.VirtualQueryEx(wintypes.HANDLE(self.handle), ctypes.c_void_p(address),
                                                ctypes.byref(info), ctypes.sizeof(info)):
                return
            region_start = info.BaseAddress or 0
            region_end = min(region_start + info.RegionSize, end)
            if (info.State == self.MEM_COMMIT and info.Protect & self.READABLE
                    and not info.Protect & self.PAGE_GUARD):
                at = max(region_start, address)
                while at < region_end:
                    size = min(chunk, region_end - at)
                    yield at, size
                    at += size
            address = region_start + info.RegionSize

    def close(self) -> None:
        if self.handle:
            self.kernel32.CloseHandle(self.wintypes.HANDLE(self.handle))
            self.handle = 0
