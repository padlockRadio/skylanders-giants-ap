"""Alchemy IGA version 8 archives (Giants' .bld/.arc), little-endian, LZMA blocks."""
import lzma
import struct


def _le32(b, o):
    return struct.unpack_from("<I", b, o)[0]


class Iga8:
    def __init__(self, data):
        self.d = h = data
        assert h[:4] == b"IGA\x1a" and _le32(h, 4) == 8
        count, self.sec = _le32(h, 0xC), _le32(h, 0x10)
        names_at = _le32(h, 0x1C)
        n_large, n_medium, n_small = _le32(h, 0x24), _le32(h, 0x28), _le32(h, 0x2C)
        entries = 0x34 + count * 4
        self.files = []
        for i in range(count):
            off, length, block = struct.unpack_from("<III", h, entries + 12 * i)
            at = names_at + _le32(h, names_at + 4 * i)
            self.files.append((h[at:h.index(b"\0", at)].decode("latin1"), off, length, block))
        t = entries + count * 12
        self.large = list(struct.unpack_from(f"<{n_large}I", h, t)); t += n_large * 4
        self.medium = list(struct.unpack_from(f"<{n_medium}H", h, t)); t += n_medium * 2
        self.small = list(h[t:t + n_small])

    def _entry(self, index, length):
        if 0x7F * self.sec < length:
            if 0x7FFF * self.sec < length:
                v = self.large[index]
                return v >> 31, v & 0x7FFFFFFF
            v = self.medium[index]
            return v >> 15, v & 0x7FFF
        v = self.small[index]
        return v >> 7, v & 0x7F

    def find(self, name):
        return next((i for i, f in enumerate(self.files) if f[0] == name), None)

    def read(self, i):
        _, off, length, block = self.files[i]
        if block == 0xFFFFFFFF:
            return self.d[off:off + length]
        assert block >> 28 == 2, "only LZMA is used on Giants' disc"
        out, b = bytearray(), 0
        while len(out) < length:
            compressed, sector = self._entry((block & 0x0FFFFFFF) + b, length)
            want, at = min(0x8000, length - b * 0x8000), off + sector * self.sec
            if not compressed:
                out += self.d[at:at + want]
            else:
                size = struct.unpack_from("<H", self.d, at)[0]
                p = self.d[at + 2:at + 2 + 5 + size]
                props, dict_size = p[0], _le32(p, 1)
                lc, rest = props % 9, props // 9
                dec = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=[{
                    "id": lzma.FILTER_LZMA1, "lc": lc, "lp": rest % 5, "pb": rest // 5, "dict_size": dict_size}])
                out += dec.decompress(p[5:], max_length=want)
            b += 1
        return bytes(out[:length])
