"""Minimal XDVDFS (Xbox 360 disc) reader."""
import struct

MAGIC = b"MICROSOFT*XBOX*MEDIA"


class XIso:
    def __init__(self, path):
        self.f = open(path, "rb")
        for off in (0, 0x18300000, 0xFD90000, 0x2080000):
            self.f.seek(off + 0x10000)
            if self.f.read(20) == MAGIC:
                self.base = off
                break
        else:
            raise SystemExit("not an Xbox disc image")
        self.f.seek(self.base + 0x10000 + 20)
        self.root_sec, self.root_size = struct.unpack("<II", self.f.read(8))

    def _sector(self, n):
        return self.base + n * 2048

    def walk(self, sec=None, size=None, prefix=""):
        """Yields (path, start sector, size) for every file."""
        if sec is None:
            sec, size = self.root_sec, self.root_size
        if size == 0:
            return
        self.f.seek(self._sector(sec))
        data = self.f.read(size)
        stack, seen = [0], set()
        while stack:
            o = stack.pop()
            if o in seen or o + 14 > len(data):
                continue
            seen.add(o)
            left, right, start, fsize, attr, nlen = struct.unpack("<HHIIBB", data[o:o + 14])
            if left == 0xFFFF:
                continue
            name = data[o + 14:o + 14 + nlen].decode("latin1")
            if left:
                stack.append(left * 4)
            if right:
                stack.append(right * 4)
            path = prefix + "/" + name
            if attr & 0x10:
                yield from self.walk(start, fsize, path)
            else:
                yield path, start, fsize

    def read(self, start, size):
        self.f.seek(self._sector(start))
        return self.f.read(size)
