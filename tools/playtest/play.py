"""Playing the running test game from a script: menus, walking, jumps to a chapter, reading and setting
the scripts' own variables. Buttons and pictures go through GiantsRecomp's --input_script, so all of it works
with the normal build of the mod, but dev(), which needs the test build (ap_devtest.cpp).
"""
from __future__ import annotations

import math
import re
import struct
import time
from pathlib import Path
from typing import NamedTuple

import hud
from harness import DATA, Game
from memory import Memory

# Classes of script objects in the game's program (their vtable), as found in memory 2026-12-22.
STRING_INFO, REFERENCE, VALUE_INFO = 0x820DD548, 0x820DF750, 0x820DF500
PLAYER = 0x826710BC  # its +50 is what the camera follows (the player): x, y, z at +3C, the camera's pitch and yaw after
HUB = "999_Level_Village"  # the scripts' name for "back to the ship"
FIGURES = DATA.parent / "Figures" / "Giants"


ACTOR = 0x820D83B0  # a thing in a level: +8 its name, +24 its place in the level's data, +3C its place now
# Any class of thing with a place: its first word, then the scripts' own ways to read and set the place.
THING = re.compile(rb"\x82[\x0c-\x0f][\x00-\xff]{2}(?=[\x00-\xff]{4}[\xb0-\xbf][\x00-\xff]{3}\x82\x18\x01\xb0\x82\x18\x05\x78)")


class Actor(NamedTuple):
    at: int
    kind: int
    name: str
    start: tuple[float, float, float]  # in the level's data
    now: tuple[float, float, float]


class Timeout(Exception):
    pass


class Play(Game):
    def size(self) -> int:
        """Where the log is now: a start for the waits below."""
        try:
            return self.game_log.stat().st_size
        except OSError:
            return 0

    def since(self, start: int) -> str:
        try:
            with self.game_log.open("rb") as f:
                f.seek(start)
                return f.read().decode("utf-8", "replace")
        except OSError:
            return ""

    def wait(self, pattern: str, seconds: float, start: int = 0) -> re.Match:
        end = time.time() + seconds
        while True:
            found = re.search(pattern, self.since(start), re.M)
            if found:
                return found
            if not self.running():
                raise RuntimeError(f"the game ended by itself (code {self.process.returncode})")
            if time.time() > end:
                raise Timeout(f"no {pattern!r} in the game's log within {seconds:.0f} s")
            time.sleep(0.05)

    def ask(self, line: str, pattern: str, seconds: float = 5) -> str:
        start = self.size()
        self.do(line)
        self.wait(pattern, seconds, start)
        return self.since(start)

    def tap(self, button: str, then: float = 0.5) -> None:
        self.do("tap " + button)
        time.sleep(then)

    def shot(self, name: str) -> Path:
        path = self.script.parent / f"{name}.png"
        path.unlink(missing_ok=True)
        self.do("shot " + name)
        end = time.time() + 5
        while time.time() < end and not path.exists():
            time.sleep(0.05)
        time.sleep(0.2)
        return path

    # --- memory

    @property
    def memory(self) -> Memory:
        if self._memory is None:
            self._memory = Memory(self.process)
        return self._memory

    _memory: Memory | None = None
    _objects: dict = {}

    def objects(self, name: str, kind: int) -> list[int]:
        """The scripts' objects of that class with that name (the name's text is at +8)."""
        text = name.encode() + b"\0"
        kept = [o for o in self._objects.get((name, kind), []) if self.memory.word(o) == kind
                and self.memory.read(self.memory.word(o + 8), len(text)) == text]
        if kept:
            return kept
        found = []
        for at in self.memory.find(text):
            for use in self.memory.find(at.to_bytes(4, "big")):
                if self.memory.word(use - 8) == kind:
                    found.append(use - 8)
        self._objects[name, kind] = found
        return found

    def variable(self, name: str) -> int:
        """Where a global variable of the scripts keeps its value."""
        found = self.objects(name, VALUE_INFO)
        if not found:
            raise RuntimeError(f"no global variable {name!r} in memory")
        return found[0] + 0x20

    def get(self, name: str) -> int:
        return self.memory.word(self.variable(name))

    def put(self, name: str, value: int) -> None:
        self.memory.put(self.variable(name), value)

    def text(self, address: int) -> str:
        data = self.memory.read(address & ~1, 64).split(b"\0")[0] if 0x40000000 <= address < 0xC0000000 else b""
        return data.decode("latin1") if all(31 < c < 127 for c in data) else ""

    def actors(self, name: str = "", kind: int | None = ACTOR) -> list[Actor]:
        """The things in the level whose name fits that pattern: a map of the level, read in under a second."""
        out = []
        for start, data in self.memory.blocks():
            if start < 0xB0000000:
                continue
            for m in THING.finditer(data):
                i = m.start()
                if i & 3 or i + 72 > len(data):
                    continue
                words = struct.unpack_from(">3I", data, i)
                if kind and words[0] != kind:
                    continue
                called = self.text(words[2])
                if re.search(name, called):
                    out.append(Actor(start + i, words[0], called, struct.unpack_from(">3f", data, i + 36),
                                     struct.unpack_from(">3f", data, i + 60)))
        return out

    # --- getting around

    def player(self) -> int:
        """The Skylander on the portal: of its things in memory, the one the game shows and moves."""
        for actor in self.actors(r"^\d{3}_\w+$"):
            seven, eight = struct.unpack(">2I", self.memory.read(actor.at + 28, 8))
            if (seven, eight) == (8, 100) and self.memory.word(actor.at + 116):
                return actor.at
        raise RuntimeError("no Skylander found in the level")

    def here(self) -> tuple[float, float, float]:
        """The Skylander's place, in the same numbers as actors()."""
        if self._player is None or self.memory.word(self._player) != ACTOR or \
                self.memory.read(self._player + 28, 8) != b"\0\0\0\x08\0\0\0\x64":
            self._player = self.player()
        return self.memory.floats(self._player + 60, 3)

    def ready(self, seconds: float = 60) -> None:
        """Skips what is said at a chapter's start, until the stick moves the Skylander."""
        end, i = time.time() + seconds, 0
        while time.time() < end:
            try:
                before = self.here()
                self.push(math.cos(i * 1.6), math.sin(i * 1.6), 150)
                i += 1
                if 0.3 < math.dist(before, self.here()) < 6:
                    return
            except RuntimeError:  # no Skylander yet
                pass
            self.tap("a", 0.25)
            self.tap("y", 0.25)
        raise Timeout("the Skylander can't be moved")

    def step_to(self, x: float, z: float, tries: int = 14, near: float = 1.0) -> tuple[float, float, float]:
        """Walks straight there, in the numbers of actors(); where it got to."""
        for _ in range(tries):
            at = self.here()
            far = math.hypot(x - at[0], z - at[2])
            if far < near:
                break
            self.push(x - at[0], z - at[2], int(max(120, min(400, far / 7.5 * 1000))))
            if math.dist(at, self.here()) > 50:  # through a door, into its room
                time.sleep(1.5)
                break
        return self.here()

    def hit(self, x: float, z: float, times: int = 5) -> None:
        for _ in range(times):
            at = self.here()
            self.push(x - at[0], z - at[2], 80)
            self.tap("a", 0.25)

    def mash(self, times: int = 28, button: str = "y") -> None:
        """Fast enough for the chests and hat boxes: the presses go in one batch."""
        self.do("\n".join([f"hold {button} 50\nwait 0.1"] * times))
        time.sleep(times * 0.1 + 0.4)

    def open_box(self, thing: Actor) -> bool:
        """A chest or hat box, by its place in the level; False if it isn't there."""
        x, y, z = thing.start
        self.warp(x + 2.5, y + 0.5, z)
        self.push(-1, 0, 150)
        time.sleep(0.5)
        if self.memory.word(thing.at + 28) != 8:  # 8: up and about
            return False
        self.mash()
        time.sleep(2)
        self.tap("a", 1.5)
        return True

    _player: int | None = None

    def warp(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Puts the Skylander there, a little above so that it lands; the game carries on from there."""
        self.here()
        self.memory.write(self._player + 60, struct.pack(">3f", x, y + 0.5, z))
        time.sleep(1)
        return self.here()

    def where(self) -> str:
        found = re.findall(r"Where: (\S+)", self.log_text())
        return found[-1] if found else ""

    def jump(self, level: str, seconds: float = 40) -> str:
        """Loads a level the way the scripts do: their "Change Level" is set to its name."""
        reference = self.objects("Change Level", REFERENCE)[0]
        names = self.objects(level, STRING_INFO)
        if not names:
            raise RuntimeError(f"the game's scripts have no level called {level}")
        self.memory.put(names[0] + 4, self.memory.word(names[0] + 4) + 1)  # one more use of the name
        start = self.size()
        self.memory.put(reference + 0x1C, names[0])
        expect = "Level_Hub" if level == HUB else re.match(r"Level_\d+|.*", level).group()  # some have another name in the scripts
        if self.where().startswith(expect):  # the log names a level only when it changes
            end = time.time() + seconds
            time.sleep(2)
            while self.memory.word(reference + 0x1C):  # emptied when the level is up
                if time.time() > end:
                    raise Timeout(f"{level} didn't load again")
                time.sleep(0.3)
            time.sleep(1.5)
            return self.where()
        return self.wait(rf"Where: ({expect}\S*)", seconds, start).group(1)

    def position(self) -> tuple[float, float, float]:
        """The player's place, give or take half a step: it is where the camera looks at."""
        return self.view()[:3]

    def view(self) -> tuple[float, float, float, float]:
        """x, y, z and the way the stick's "forward" goes, in radians from +x towards +z."""
        x, y, z, _, yaw = self.memory.floats(self.memory.word(self.memory.word(PLAYER) + 0x50) + 0x3C, 5)
        return x, y, z, math.radians(450 - yaw)

    def walk(self, *points: tuple[float, float], near: float = 1.2, seconds: float = 8) -> tuple[float, float, float]:
        """To each (x, z) in turn; raises Timeout when the player is held up."""
        x0, y0, z0, forward = self.view()
        for x, z in points:
            end, stuck = time.time() + seconds, 0
            while True:
                dx, dz = x - x0, z - z0
                distance = math.hypot(dx, dz)
                if distance < near:
                    break
                if stuck > 5 or time.time() > end:
                    raise Timeout(f"walking to {x:g}, {z:g}: stopped at {x0:.1f}, {y0:.1f}, {z0:.1f}")
                heading = math.atan2(dz, dx) - forward
                ms = int(min(300, max(80, distance / 7.5 * 1000)))
                self.do(f"stick {math.sin(heading):.2f} {math.cos(heading):.2f} {ms}")
                time.sleep(ms / 1000 + 0.05)
                x1, y0, z1, forward = self.view()
                stuck = stuck + 1 if math.hypot(x1 - x0, z1 - z0) < 0.2 else 0
                x0, z0 = x1, z1
        time.sleep(0.3)
        return x0, y0, z0

    def place(self, figure: str, slot: int = 0) -> None:
        self.ask(f"place {slot} {FIGURES / (figure + '.dump')}", r"placed in slot", 10)

    def load_save(self, figure: str = "Chill") -> str:
        """From the start of the program to standing on the ship: Save Game 1."""
        self.wait(r"Input script: live commands from", 60)
        self.wait(r"Where: Title", 90)
        time.sleep(1.5)
        end = time.time() + 60
        start = self.size()
        while not re.search(r"story chapters finished|Where: Level_", self.since(start)):
            if time.time() > end:
                raise Timeout("the title menus didn't lead to the ship")
            self.tap("a", 2.0)
        self.wait(r"Where: Level_", 40, start)
        self.place(figure)
        time.sleep(3)
        return self.where()

    # --- pickups

    def found_earlier(self, checks: str, pickups: str) -> None:
        """Makes the mod start over with these lines in the slot's checks.txt and pickups.txt, as after an
        earlier sitting."""
        session = DATA / "Archipelago" / "session.txt"
        text = session.read_text(encoding="utf-8")
        folder = re.search(r"^folder\t(.+)$", text, re.M).group(1)
        for name, lines in (("checks.txt", checks), ("pickups.txt", pickups)):
            with (session.parent / folder / name).open("a", encoding="utf-8", newline="\n") as f:
                f.write(lines)
        for use in (folder + "_away", folder):  # another slot and back: the mod reads the folder again
            start = self.size()
            session.write_text(text.replace(f"folder\t{folder}", f"folder\t{use}"), encoding="utf-8", newline="\n")
            self.wait(r"slot folder .*checks found so far", 5, start)

    def received(self, item: str, seconds: float = 10) -> None:
        """Waits until the client has handed the item to the mod."""
        end = time.time() + seconds
        while not any(item in f.read_text(encoding="utf-8") for f in (DATA / "Archipelago").glob("*/items.txt")):
            if time.time() > end:
                raise Timeout(f"{item} didn't come")
            time.sleep(0.2)
        time.sleep(1)  # the mod reads the file a moment later

    def pickups(self, level: str, count: int) -> dict[str, bool]:
        """Loads a chapter; the pickups that asked the mod whether they were found, and its answers. They ask
        one by one while the opening scene runs: waits for that many."""
        start = self.size()
        self.jump(level)
        end = time.time() + 25
        while True:
            asked = {kind: answer.startswith("yes") for kind, answer in
                     re.findall(r"this chapter's (.+) asks if it was found: (\w+)", self.since(start))}
            if len(asked) >= count or time.time() > end:
                return asked
            time.sleep(0.5)

    # --- the test build's commands

    def dev(self, line: str) -> None:
        start = self.size()
        with (DATA / "Archipelago" / "devtest.txt").open("a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
        self.wait(r"TEST " + re.escape(line.split()[0]), 3, start)

    # --- a fight: the bridge at the start of Rumbletown, where Chompies come at once

    def to_chompies(self) -> None:
        self.jump("Level_201")
        end = time.time() + 110
        while math.dist(self.position()[::2], (172.2, -163.3)) > 1.5:  # the opening scene is over there
            if time.time() > end:
                raise Timeout("Rumbletown's opening scene didn't end")
            self.tap("a", 0.4)
        self.walk((170.5, -168), (168, -170.8), (160, -170.2), near=1.5)

    def health(self) -> int:
        """Where the Skylander on the portal keeps its health (GiantsRecomp names it in its log)."""
        return int(re.findall(r"player's creature \(hp variable ([0-9A-F]+)\)", self.log_text())[-1], 16) + 0x20

    def health_left(self) -> int:
        return self.memory.word(self.health())

    def weaken(self) -> None:
        """The next hit is the Skylander's last."""
        if self.health_left() > 1:
            self.memory.put(self.health(), 1)

    # --- the ship

    def to_flynn(self) -> None:
        """From where the ship's first deck starts, up the left stairs and over the upper deck to the wheel."""
        for tries in range(4):  # the foot of the stairs is easily passed on the wrong side
            try:
                self.walk((20, 22), (15, 22.5))
                self.walk((15, 27.3))
                break
            except Timeout:
                if tries == 3:
                    raise
        for _ in range(14):  # up the stairs: the rails do the rest
            self.push(-0.4, 1)
            if self.position()[1] > 4.6:
                break
        self.walk((10, 32.5), (8.5, 36))

    def ask_flynn(self) -> str:
        """Talks to Flynn and says yes; the mod's answer from the log."""
        start = self.size()
        for _ in range(8):
            self.tap("y", 0.8)
            if "Flynn asks" in self.since(start):
                break
            self.do("stick 0 1 200")
            time.sleep(0.3)
        else:
            raise Timeout("didn't reach Flynn")
        for _ in range(10):  # his line first, then the question
            time.sleep(1.5)
            self.tap("a", 0.5)
            answer = re.search(r"Archipelago: (Chapter \d+ .* is locked.*|yes to Flynn.*)", self.since(start))
            if answer:
                return answer.group(1)
            if self.where()[:9] != "Level_Hub" or re.search("Where: ", self.since(start)):
                raise RuntimeError("Flynn left without the mod's say")
        raise Timeout("no answer to Flynn was seen")

    def gold(self) -> str:
        """The gold on screen, as text; read once the number shows the same twice."""
        last = None
        for _ in range(8):
            now = hud.gold(self.shot("gold"))
            if now and now == last:
                return now
            last = now
            time.sleep(0.3)
        return last or ""

    def push(self, dx: float, dz: float, ms: int = 300) -> None:
        """One step that way over the ground, wherever the camera looks."""
        heading = math.atan2(dz, dx) - self.view()[3]
        self.do(f"stick {math.sin(heading):.2f} {math.cos(heading):.2f} {ms}")
        time.sleep(ms / 1000 + 0.15)

    def enter_shop(self) -> None:
        """From where the ship's first deck starts to Persephone's room, behind the left stairs."""
        self.walk((20, 22), (13, 22), (9, 26))
        for _ in range(5):  # crates stand on both sides of the door, and the camera only roughly tells where one is
            self.walk((4, 28), near=1.5)
            for degrees in (100, 100, 130, 130, 150, 170, 150, 170):
                self.push(math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), 400)
                if self.position()[1] > 100:  # her room is far above the deck
                    time.sleep(2)
                    return
        raise Timeout("didn't get into Persephone's room")

    def open_shop(self) -> str:
        """Talks to Persephone until her list of upgrades is open; the log since."""
        start = self.size()
        for _ in range(12):
            self.tap("y", 0.8)
            self.do("tap a")
            time.sleep(1.2)
            if hud.upgrade_list(self.shot("shop")):  # the mod logs a locked upgrade only the first time
                return self.since(start)
            self.do("stick 0 1 150")
        raise Timeout("Persephone's list of upgrades didn't open")

    def leave_shop(self) -> None:
        for _ in range(3):
            self.tap("b", 1.2)
        for _ in range(12):
            if self.position()[1] < 100:
                time.sleep(1)
                return
            self.do("stick 0 -1 500")
            time.sleep(0.6)
        raise Timeout("didn't get out of Persephone's room")

