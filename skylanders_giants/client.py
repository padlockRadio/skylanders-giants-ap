"""The Skylanders Giants client: connects GiantsRecomp to an Archipelago server.

The game and this client talk through plain text files in the game's Archipelago folder
(Documents\\Skylanders\\Giants\\Archipelago), so the game needs no network code of its own:

  session.txt          this client writes it: the connected slot and its options, "key<TAB>value" lines.
                       The game reads it to know which slot it plays (and which folder below).
  <seed>_<slot>/       one folder per slot, so two seeds never share checks or items:
    checks.txt         the game appends "location id<TAB>name" for each check it finds.
    items.txt          this client writes every item received so far, one per line:
                       index, item id, item name, sender, the sender's location, flags.
    scouts.txt         what each of this slot's locations holds: location id, item name, the player
                       it goes to, flags (for the game's pickup pop-ups).
    messages.txt       this client appends pop-ups the game can't work out itself:
                       "sent<TAB>item<TAB>player" when one of this slot's checks sent an item away.

Every file this client writes is written whole to a temporary file first and then renamed over the
old one, so the game never reads half a file. See docs/client.md.
"""
from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Any

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop
from NetUtils import ClientStatus, NetworkItem

from .data.levels import STORY
from .items import GAME, legendary_treasure_item

GAME_FOLDER = ("Skylanders", "Giants", "Archipelago")
POLL_SECONDS = 0.5
GAME_TIMEOUT_SECONDS = 5  # the game writes game.txt once a second while it runs
FINAL_COMPLETE = f"{STORY[-1].name}: Complete"


def documents_folder() -> Path:
    """The user's Documents folder, where GiantsRecomp keeps its data (also when Windows moved it,
    e.g. into OneDrive)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]

            # FOLDERID_Documents {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
            folder_id = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
            path = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(path)) == 0:
                result = Path(path.value)
                ctypes.windll.ole32.CoTaskMemFree(path)
                return result
        except Exception:  # noqa: BLE001 - fall back to the usual place
            pass
    return Path.home() / "Documents"


def clean(text: Any) -> str:
    """One field of a line: no tabs or line breaks."""
    return str(text).replace("\t", " ").replace("\r", " ").replace("\n", " ")


def write_whole(path: Path, text: str) -> None:
    """Writes `text` to a temporary file next to `path`, then renames it over `path`. The game may
    have the old file open for a moment (Windows refuses the rename then), so it is tried a few
    times."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(text, encoding="utf-8", newline="\n")
    for attempt in range(20):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            time.sleep(0.05 * (attempt + 1))
    os.replace(temp, path)


def slot_value(value: Any) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (list, tuple, set)):
        return ";".join(clean(v) for v in value)
    if isinstance(value, dict):
        return ";".join(f"{clean(k)}={clean(v)}" for k, v in value.items())
    return clean(value)


class SkylandersGiantsCommandProcessor(ClientCommandProcessor):
    def _cmd_folder(self) -> bool:
        """Shows the folder the game and this client share."""
        if isinstance(self.ctx, SkylandersGiantsContext):
            logger.info(f"Game folder: {self.ctx.base}")
            if self.ctx.slot_folder:
                logger.info(f"This slot's files: {self.ctx.slot_folder}")
        return True

    def _cmd_game(self) -> bool:
        """Shows whether the game is connected."""
        if isinstance(self.ctx, SkylandersGiantsContext):
            connected, folder = self.ctx.game_status()
            logger.info(f"Game {'connected' if connected else 'not connected'}" + (f" (slot folder {folder})" if folder else ""))
        return True

    def _cmd_resync(self) -> bool:
        """Sends every check the game found again and rewrites the received items."""
        if isinstance(self.ctx, SkylandersGiantsContext):
            self.ctx.sent_checks.clear()
            self.ctx.write_items()
            logger.info("Checks will be sent again; items rewritten.")
        return True


class SkylandersGiantsContext(CommonContext):
    game = GAME
    items_handling = 0b111  # every item, the starting figures and this slot's own finds too
    command_processor = SkylandersGiantsCommandProcessor
    want_slot_data = True

    def __init__(self, server_address: str | None, password: str | None, folder: str | None = None) -> None:
        super().__init__(server_address, password)
        self.base = Path(folder) if folder else documents_folder().joinpath(*GAME_FOLDER)
        self.slot_folder: Path | None = None
        self.slot_data: dict[str, Any] = {}
        self.sent_checks: set[int] = set()
        self.checks_size = -1
        self.goal_sent = False
        self.watch_task: asyncio.Task | None = None
        self.game_connected: bool | None = None  # None until first looked at

    # Connection -----------------------------------------------------------------------------------

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            self.slot_data = args.get("slot_data") or {}
            seed = clean(self.server_seed_name or self.seed_name or "seed")
            self.slot_folder = self.base / f"{seed}_{self.slot}"
            self.sent_checks.clear()
            self.checks_size = -1
            self.goal_sent = False
            self.write_session(connected=True)
            self.write_items()
            locations = sorted(self.missing_locations | self.checked_locations)
            if locations:
                Utils.async_start(self.send_msgs([{"cmd": "LocationScouts", "locations": locations,
                                                   "create_as_hint": 0}]))
            logger.info(f"Connected. The game's files for this slot: {self.slot_folder}")
        elif cmd == "ReceivedItems":
            self.write_items()
        elif cmd == "LocationInfo":
            self.write_scouts(args.get("locations", []))

    def on_print_json(self, args: dict) -> None:
        super().on_print_json(args)
        if args.get("type") != "ItemSend" or not self.slot_folder:
            return
        item = args.get("item")
        receiver = args.get("receiving")
        if not isinstance(item, NetworkItem) or item.player != self.slot or receiver == self.slot:
            return
        # One of this slot's checks sent an item to someone else: the game shows it.
        name = self.item_names.lookup_in_slot(item.item, receiver)
        line = f"sent\t{clean(name)}\t{clean(self.player_names.get(receiver, receiver))}\t{item.flags}\n"
        path = self.slot_folder / "messages.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(line)

    async def disconnect(self, allow_autoreconnect: bool = False) -> None:
        if self.slot_folder:
            self.write_session(connected=False)
        await super().disconnect(allow_autoreconnect)

    # Files ----------------------------------------------------------------------------------------

    def write_session(self, connected: bool) -> None:
        lines = {
            "connected": "1" if connected else "0",
            "game": GAME,
            "seed": clean(self.server_seed_name or self.seed_name or ""),
            "slot": str(self.slot),
            "player": clean(self.player_names.get(self.slot, self.auth or "")),
            "folder": self.slot_folder.name if self.slot_folder else "",
        }
        for key, value in self.slot_data.items():
            lines[f"slot_data.{key}"] = slot_value(value)
        write_whole(self.base / "session.txt", "".join(f"{k}\t{v}\n" for k, v in lines.items()))

    def write_items(self) -> None:
        if not self.slot_folder:
            return
        lines = []
        for index, item in enumerate(self.items_received):
            name = self.item_names.lookup_in_slot(item.item, self.slot)
            sender = self.player_names.get(item.player, item.player) if item.player else "Archipelago"
            location = self.location_names.lookup_in_slot(item.location, item.player) if item.location > 0 else ""
            lines.append(f"{index}\t{item.item}\t{clean(name)}\t{clean(sender)}\t{clean(location)}\t{item.flags}\n")
        write_whole(self.slot_folder / "items.txt", "".join(lines))
        self.check_goal()

    def write_scouts(self, locations: list[NetworkItem]) -> None:
        if not self.slot_folder:
            return
        lines = []
        for item in locations:
            name = self.item_names.lookup_in_slot(item.item, item.player)
            lines.append(f"{item.location}\t{clean(name)}\t{clean(self.player_names.get(item.player, item.player))}"
                         f"\t{item.flags}\n")
        write_whole(self.slot_folder / "scouts.txt", "".join(lines))

    # Checks ----------------------------------------------------------------------------------------

    def read_checks(self) -> set[int]:
        """The location ids in the slot's checks.txt (only when the file changed)."""
        if not self.slot_folder:
            return set()
        path = self.slot_folder / "checks.txt"
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            return set()
        if size == self.checks_size:
            return set()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return set()  # the game is writing it; next time
        self.checks_size = size
        found: set[int] = set()
        for line in text.splitlines():
            first = line.split("\t", 1)[0].strip()
            if first.isdigit():
                found.add(int(first))
        return found

    def game_status(self) -> tuple[bool, str]:
        """Whether GiantsRecomp is running with Archipelago on (its game.txt heartbeat), and its slot folder."""
        try:
            fields = dict(line.split("\t", 1) for line in
                          (self.base / "game.txt").read_text(encoding="utf-8").splitlines() if "\t" in line)
        except (OSError, ValueError):
            return False, ""
        try:
            age = time.time() - int(fields.get("heartbeat", "0")) / 1000
        except ValueError:
            return False, ""
        return fields.get("running") == "1" and age < GAME_TIMEOUT_SECONDS, fields.get("folder", "")

    def check_game(self) -> None:
        connected, folder = self.game_status()
        if connected == self.game_connected:
            return
        self.game_connected = connected
        if connected:
            mismatch = self.slot_folder and folder and folder != self.slot_folder.name
            logger.info("Game connected." + (f" It is still on another slot's folder ({folder}); it switches within a "
                                             f"second." if mismatch else ""))
        else:
            logger.info("Game disconnected (not running, or Archipelago is off in giantsrecomp.toml).")

    async def watch_game(self) -> None:
        while not self.exit_event.is_set():
            self.check_game()
            if self.server and self.server.socket and self.slot_folder:
                found = self.read_checks() & self.server_locations
                new = found - self.sent_checks - self.checked_locations
                if new:
                    await self.check_locations(new)
                self.sent_checks |= found
                self.check_goal()
            try:
                await asyncio.wait_for(self.exit_event.wait(), POLL_SECONDS)
            except asyncio.TimeoutError:
                pass

    def check_goal(self) -> None:
        if self.goal_sent or not self.slot_folder or not self.server:
            return
        goal = self.slot_data.get("goal", 0)
        if goal == 1:  # Legendary Treasures
            names = {self.item_names.lookup_in_slot(i.item, self.slot) for i in self.items_received}
            have = sum(1 for c in STORY if legendary_treasure_item(c.name) in names)
            done = have >= int(self.slot_data.get("legendary_treasures_needed", 0))
        else:  # Kaos: the last chapter finished
            final = self.location_names_to_id().get(FINAL_COMPLETE)
            done = final is not None and (final in self.checked_locations or final in self.sent_checks)
        if done:
            self.goal_sent = True
            Utils.async_start(self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}]))
            self.finished_game = True
            logger.info("Goal complete!")

    def location_names_to_id(self) -> dict[str, int]:
        from .locations import LOCATION_NAME_TO_ID
        return LOCATION_NAME_TO_ID

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Skylanders Giants Client"
        return ui


def launch(*args: str) -> None:
    async def main(parsed) -> None:
        ctx = SkylandersGiantsContext(parsed.connect, parsed.password, parsed.folder)
        ctx.auth = parsed.name
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        ctx.watch_task = asyncio.create_task(ctx.watch_game(), name="game watcher")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        await ctx.exit_event.wait()
        await ctx.shutdown()
        if ctx.watch_task:
            await ctx.watch_task

    import colorama

    parser = get_base_parser(description="Skylanders Giants client: connects GiantsRecomp to Archipelago.")
    parser.add_argument("--name", default=None, help="Slot name to connect as.")
    parser.add_argument("--folder", default=None,
                        help="The game's Archipelago folder (default: Documents\\Skylanders\\Giants\\Archipelago).")
    parser.add_argument("url", nargs="?", help="Archipelago connection url")
    parsed = parser.parse_args(args)
    if parsed.url:
        from CommonClient import handle_url_arg
        parsed = handle_url_arg(parsed, parser=parser)
    colorama.just_fix_windows_console()
    asyncio.run(main(parsed))
    colorama.deinit()
