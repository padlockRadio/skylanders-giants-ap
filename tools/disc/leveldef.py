"""Prints each level's "_Level Defintion" hat boxes (its "hat 1", "hat 2", "hat 3" parameters), the
level's own list of the hats it holds. The hat counts in skylanders_giants/data/levels.py come from here.

    python -I tools/disc/leveldef.py "<Giants .iso, or the extracted disc folder>"

Every story level and adventure pack names two hat boxes, Level_213 (Chapter 1) three (2026-12-11).
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iga import Iga8  # noqa: E402
from igz import Igz6  # noqa: E402
from xiso import XIso  # noqa: E402


def level_archives(source):
    """(name, bytes) of every Level_*.bld, from an .iso or an extracted disc folder."""
    root = Path(source)
    if root.is_dir():
        for p in sorted((root / "level").glob("Level_*.bld")):
            yield p.name, p.read_bytes()
        return
    disc = XIso(source)
    for path, start, size in disc.walk():
        name = path.rsplit("/", 1)[-1]
        if path.startswith("/level/") and name.startswith("Level_") and name.endswith(".bld"):
            yield name, disc.read(start, size)


def hat_boxes(scene):
    """{"hat 1": actor name or None, ...} of the scene's level definition."""
    d, objects = scene.d, scene.objects()
    known = set(objects)

    def word(o, i):
        return struct.unpack_from(">I", d, o + 4 * i)[0]

    def pointer(v):
        return scene._pointer(v) if v else None

    definitions = {o for o in objects
                   if scene.type_of(o) == "OpDefineMacro" and scene.string_field(o, 8) == "_Level Defintion"}
    hats = {}
    for p in objects:
        # A macro parameter: its macro at +0x38, its name at +0x1C, its default (a reference stack) at +0x30.
        if scene.type_of(p) != "OpMacroParameter" or pointer(word(p, 0xE)) not in definitions:
            continue
        name = scene.string_field(p, 0x1C)
        if not name.startswith("hat "):
            continue
        actor, stack = None, pointer(word(p, 0xC))
        if stack in known:
            count, items = word(stack, 2), pointer(word(stack, 5))
            if count and items is not None:
                target = pointer(struct.unpack_from(">I", d, items + 4 * (count - 1))[0])
                if target in known and scene.type_of(target) == "tfbActorInfo":
                    actor = scene.string_field(target, 8)
        hats[name] = actor
    return dict(sorted(hats.items()))


def main():
    for name, data in level_archives(sys.argv[1]):
        archive = Iga8(data)
        index = archive.find("level.bld")
        if index is None or index < 0:
            continue
        hats = hat_boxes(Igz6(archive.read(index)))
        if hats:
            placed = [a for a in hats.values() if a]
            print(f"{name}\t{len(placed)}\t" + ", ".join(f"{k}={v}" for k, v in hats.items()))


if __name__ == "__main__":
    main()
