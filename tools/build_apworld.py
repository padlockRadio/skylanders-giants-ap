"""Packs skylanders_giants/ into skylanders_giants-<version>.apworld, with archipelago.dll inside.

    python tools/build_apworld.py <archipelago.dll> [<out folder>]

The DLL goes in as skylanders_giants/mod/archipelago.dll, where the client takes it from to put into
GiantsRecomp's mods folder (skylanders_giants/mod_install.py). .github/workflows/mod.yml runs this
after building the DLL; it works the same by hand after `cmake --build mod/build --config Release`.
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORLD = ROOT / "skylanders_giants"


def main() -> None:
    dll = Path(sys.argv[1])
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT
    if not dll.is_file():
        sys.exit(f"{dll} is no file")
    version = json.loads((WORLD / "archipelago.json").read_text(encoding="utf-8"))["world_version"]
    out = out_dir / f"skylanders_giants-{version}.apworld"
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(WORLD.rglob("*")):
            if path.is_dir() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.relative_to(WORLD).parts[:1] == ("mod",):
                continue  # a DLL left from an earlier local build: the one given wins
            z.write(path, Path("skylanders_giants") / path.relative_to(WORLD))
        z.write(dll, "skylanders_giants/mod/archipelago.dll")
    print(out)


if __name__ == "__main__":
    main()
