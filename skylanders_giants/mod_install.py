"""Puts archipelago.dll, the game side of this world, into GiantsRecomp's mods folder.

The DLL ships inside the .apworld (skylanders_giants/mod/archipelago.dll, built by
.github/workflows/mod.yml from mod/). GiantsRecomp loads every DLL in the mods folder next to its
exe at start, so a player needs nothing but GiantsRecomp and this APWorld: the client copies the DLL
whenever the bundled one differs from the one in the game folder. While the game runs, Windows keeps
its DLL open; then the copy waits for the game to close.

No Archipelago imports, so the tests can run it anywhere.
"""
from __future__ import annotations

import hashlib
import os
import sys
from enum import Enum
from importlib import resources
from pathlib import Path

DLL_NAME = "archipelago.dll"
GAME_EXE = "giantsrecompiled.exe"
# Where GiantsRecomp's setup installs by default (installer/GiantsRecomp.iss: {localappdata}\Programs\...).
DEFAULT_INSTALL_NAMES = ("Giants Recompiled", "GiantsRecomp")


class Result(Enum):
    INSTALLED = "installed"      # copied (it wasn't there, or it was another version)
    UP_TO_DATE = "up to date"    # the game folder has this very DLL already
    IN_USE = "in use"            # the game runs and holds the old one; try again once it's closed
    NO_GAME = "no game"          # the folder has no giantsrecompiled.exe
    NO_DLL = "no dll"            # this APWorld was built without the DLL (a source checkout)
    FAILED = "failed"            # anything else (no rights to write there, a full disk)


def bundled_dll() -> bytes | None:
    """The DLL inside this APWorld, or None (a checkout that wasn't built)."""
    try:
        return resources.files(__package__).joinpath("mod", DLL_NAME).read_bytes()
    except (FileNotFoundError, OSError, TypeError):
        return None


def is_game_folder(folder: Path) -> bool:
    return (folder / GAME_EXE).is_file()


def find_game_folder() -> Path | None:
    """GiantsRecomp's folder where its setup puts it by default, if it is there."""
    if sys.platform != "win32":
        return None
    local = os.environ.get("LOCALAPPDATA")
    candidates = [Path(local) / "Programs" / name for name in DEFAULT_INSTALL_NAMES] if local else []
    for env in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(env):
            candidates += [Path(os.environ[env]) / name for name in DEFAULT_INSTALL_NAMES]
    return next((c for c in candidates if is_game_folder(c)), None)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def install(game_folder: Path, dll: bytes | None) -> Result:
    """Copies `dll` to <game_folder>/mods/archipelago.dll unless the same bytes are there already."""
    if dll is None:
        return Result.NO_DLL
    if not is_game_folder(game_folder):
        return Result.NO_GAME
    target = game_folder / "mods" / DLL_NAME
    try:
        if target.is_file() and digest(target.read_bytes()) == digest(dll):
            return Result.UP_TO_DATE
    except OSError:
        pass  # unreadable: write it anew
    temp = target.with_name(DLL_NAME + ".new")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp.write_bytes(dll)
    except OSError:
        # No rights to write in the game folder (or a full disk): not the game holding the DLL.
        _remove(temp)
        return Result.FAILED
    try:
        os.replace(temp, target)  # a running game holds the old one: PermissionError on Windows
        return Result.INSTALLED
    except PermissionError:
        _remove(temp)
        return Result.IN_USE
    except OSError:
        _remove(temp)
        return Result.FAILED


def _remove(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass
