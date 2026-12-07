"""Prints the distinct text strings (script macro and variable names, objective keys...) inside
archives on the disc that match a pattern, to find the script hooks a check needs.

    python -I tools/disc/strings.py "<Giants .iso>" "<archive regex>" "<string regex>"

Example: every collection and achievement macro of the global scripts and the first level:
    python -I tools/disc/strings.py giants.iso "permanent/global\\.bld|Level_213_Tutotial\\.bld" "Collection|Achievement"
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iga import Iga8  # noqa: E402
from xiso import XIso  # noqa: E402

RUN = re.compile(rb"[\x20-\x7e]{4,}")


def main():
    disc = XIso(sys.argv[1])
    archives, wanted = re.compile(sys.argv[2], re.I), re.compile(sys.argv[3], re.I)
    for path, start, size in disc.walk():
        if not archives.search(path) or not path.lower().endswith((".bld", ".arc")):
            continue
        try:
            archive = Iga8(disc.read(start, size))
        except AssertionError:
            continue
        seen = set()
        for i, (name, *_rest) in enumerate(archive.files):
            data = archive.read(i)
            for m in RUN.finditer(data):
                s = m.group().decode("ascii")
                if wanted.search(s) and s not in seen:
                    seen.add(s)
                    print(f"{path}\t{name}\t{s}")


if __name__ == "__main__":
    main()
