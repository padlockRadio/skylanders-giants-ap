"""Lists every placed actor (tfbActorInfo) of each level on the disc into a JSON file."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iga import Iga8  # noqa: E402
from igz import Igz6  # noqa: E402
from xiso import XIso  # noqa: E402


def main():
    disc, out = XIso(sys.argv[1]), {}
    for path, start, size in disc.walk():
        name = path.rsplit("/", 1)[-1]
        if not (path.startswith("/level/") and name.startswith("Level_") and name.endswith(".bld")):
            continue
        archive = Iga8(disc.read(start, size))
        index = archive.find("level.bld")
        scene = Igz6(archive.read(index))
        out[name] = [scene.string_field(o, 8) for o in scene.objects() if scene.type_of(o) == "tfbActorInfo"]
        print(name, len(out[name]), flush=True)
    Path(sys.argv[2]).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
