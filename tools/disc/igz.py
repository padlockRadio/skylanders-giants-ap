"""Alchemy IGZ version 6 scenes (big-endian): object list, type names and string fields."""
import struct


def _be32(b, o):
    return struct.unpack_from(">I", b, o)[0]


class Igz6:
    def __init__(self, d):
        self.d = d
        assert d[:4] == b"IGZ\x01" and _be32(d, 4) == 6
        sections = []
        for i in range(16):
            o = 0x10 + 16 * i
            if not _be32(d, o):
                break
            sections.append((_be32(d, o), _be32(d, o + 4)))
        self.pools = [s[0] for s in sections[1:]]
        base, length = sections[0]
        self.fixups = {}
        p = base + _be32(d, base + 0xC)
        while p + 24 <= base + length:
            kind, _, _, count, size, start = struct.unpack_from(">6I", d, p)
            if size < 24 or start > size:
                break
            self.fixups[kind] = (count, p + start, p + size)
            p += size
        count, p, _ = self.fixups[0]
        self.types = []
        for _ in range(count):
            e = d.index(b"\0", p)
            self.types.append(d[p:e].decode("latin1"))
            p = e + 1

    def _pointer(self, v):
        pool = v >> 24
        return self.pools[pool] + (v & 0xFFFFFF) if pool < len(self.pools) else None

    def _string(self, at):
        if at is None or at >= len(self.d):
            return ""
        e = self.d.find(b"\0", at, at + 512)
        return self.d[at:e].decode("latin1") if e >= 0 else ""

    def objects(self):
        count, start, end = self.fixups[5]
        data, out, pos, high, previous = self.d[start:end], [], 0, False, 0

        def nibble():
            nonlocal pos, high
            if pos >= len(data):
                return 0
            v = data[pos] & 0xF if not high else data[pos] >> 4
            pos += high
            high = not high
            return v

        for _ in range(count):
            if pos >= len(data):
                break
            cur = nibble()
            value, shift = cur & 7, 3
            while cur & 8:
                cur = nibble()
                value |= (cur & 7) << shift
                shift += 3
            previous += value * 4 + 4
            at = self._pointer(previous)
            if at is not None:
                out.append(at)
        return out

    def type_of(self, o):
        i = _be32(self.d, o)
        return self.types[i] if i < len(self.types) else None

    def string_field(self, o, field):
        return self._string(self._pointer(_be32(self.d, o + field))) if o + field + 4 <= len(self.d) else ""
