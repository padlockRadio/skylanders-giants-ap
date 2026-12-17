"""Keep a copy of every Skylanders Giants save as the game writes it, with the level it was in.

Run it before starting the game and leave it open while you play:

    python save_watch.py "D:\\GitHub\\GiantsRecomp\\out\\build\\win-amd64-release\\logs"

Copies go to Documents\\Skylanders\\Giants\\Archipelago\\save-snapshots, named
<time>_<save file>_<level>.xsg. Stop it with Ctrl+C. It only reads the game's files.
"""
import os
import re
import shutil
import sys
import time
from pathlib import Path

GIANTS = Path(os.path.expanduser("~")) / "Documents" / "Skylanders" / "Giants"
OUT = GIANTS / "Archipelago" / "save-snapshots"
LEVEL = re.compile(r" in (Level_\w+)")


def current_level(logs: Path | None) -> str:
    if not logs or not logs.is_dir():
        return "unknown"
    files = sorted(logs.glob("*.log"), key=lambda p: p.stat().st_mtime)
    if not files:
        return "unknown"
    with open(files[-1], "rb") as f:
        f.seek(max(0, os.path.getsize(files[-1]) - 200_000))
        tail = f.read().decode("utf-8", "replace")
    found = LEVEL.findall(tail)
    return found[-1] if found else "unknown"


def main() -> None:
    logs = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    OUT.mkdir(parents=True, exist_ok=True)
    seen: dict[Path, tuple[float, int]] = {}
    print(f"Watching {GIANTS} -> {OUT}. Ctrl+C to stop.")
    while True:
        for save in GIANTS.glob("*/*/*/Save_*/*.xsg"):
            st = save.stat()
            key = (st.st_mtime, st.st_size)
            if seen.get(save) == key:
                continue
            first = save not in seen
            seen[save] = key
            stamp = time.strftime("%Y%m%d-%H%M%S")
            level = current_level(logs)
            name = f"{stamp}_{save.stem}_{level}{'_start' if first else ''}.xsg"
            shutil.copy2(save, OUT / name)
            print(name)
        time.sleep(0.5)


if __name__ == "__main__":
    main()
