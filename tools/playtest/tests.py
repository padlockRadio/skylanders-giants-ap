"""The tests of the cycle. Each starts on the ship's first deck (cycle.py takes the player back there
before every one), gets the running game and the server, and returns what it saw; anything raised is a
failure. PROVES and HAND say what a pass means and what still has to be played by hand.
"""
from __future__ import annotations

import re
import time

from harness import Program
from play import Play

TESTS: list = []


def test(needs_test_build: bool = False, seconds: int = 120):
    def add(function):
        function.needs_test_build, function.seconds = needs_test_build, seconds
        TESTS.append(function)
        return function
    return add


def expect(ok: bool, text: str) -> None:
    if not ok:
        raise AssertionError(text)


@test()
def padlocks(g: Play, server: Program) -> str:
    """Persephone's list shows Chill's upgrades locked while none of their items has arrived."""
    g.enter_shop()
    log = g.open_shop()
    locked = set(re.findall(r'"Chill: ([^"]+)" not open yet', log))
    g.shot("padlocks")
    for _ in range(2):
        g.tap("a", 0.8)  # buying a locked one must do nothing
    expect(len(locked) >= 5, f"only {len(locked)} upgrades were locked: {sorted(locked)}")
    expect("bought" not in g.since(0).lower(), "a locked upgrade was bought")
    return f"{len(locked)} upgrades locked"


@test()
def gold_survives_shop(g: Play, server: Program) -> str:
    """Gold sent by the server shows, and is still there in the shop and after leaving it."""
    before = int(g.gold())
    server.write("/send CycleTest Gold (250)")
    time.sleep(2)
    g.enter_shop()
    inside = g.gold()
    g.open_shop()
    g.leave_shop()
    after = g.gold()
    want = str(before + 250)
    expect(inside == want and after == want, f"{before} + 250: {inside} in the shop, {after} after it")
    return f"{want} before, in and after the shop"


@test()
def chapter_locked(g: Play, server: Program) -> str:
    """No unlock received, two chapters finished: yes to Flynn must not lead to Chapter 3."""
    g.to_flynn()
    said = g.ask_flynn()
    expect("is locked" in said, said)
    start = g.size()
    for _ in range(4):
        g.tap("a", 1.5)
    time.sleep(4)
    expect("Where: Level_2" not in g.since(start), "Flynn left all the same")
    return said


@test()
def chapter_unlocked(g: Play, server: Program) -> str:
    """After one Progressive Chapter Unlock the same yes leads to Chapter 3."""
    server.write("/send CycleTest Progressive Chapter Unlock")
    time.sleep(1.5)
    g.to_flynn()
    said = g.ask_flynn()
    expect("is open" in said, said)
    start = g.size()
    for _ in range(25):
        g.tap("a", 1.0)
        if "Where: Level_201" in g.since(start):
            return "Flynn left for Chapter 3"
    raise AssertionError(f"still at {g.where()}")


@test()
def heroic_challenge(g: Play, server: Program) -> str:
    """A challenge entered through Cali and won sends its check. Its counter is set to the target, so this
    says nothing about playing the challenge itself."""
    g.walk((23, 18), (10, 17), near=1.5)
    g.tap("y", 1.5)
    start = g.size()
    for _ in range(12):
        g.tap("a", 1.5)
        if "Where: Challenge" in g.since(start):
            break
    g.wait(r"Where: Challenge_Level_003", 30, start)
    for _ in range(10):  # its introduction
        g.tap("a", 0.8)
    line = len(server.lines)
    start = g.size()
    g.put("Chompies killed", 6)
    g.wait(r"Heroic Challenge: .* won", 20, start)
    server.wait_line(r"Heroic Challenge: Where Art Thou, Paintings\?", 10, line)
    return "Where Art Thou, Paintings? won, and the server has its check"


@test()
def hat_box_stays(g: Play, server: Program) -> str:
    """A hat that arrived before its box was opened doesn't take the box away: it is still a check. This is
    the mod's answer when the box asks; nobody walks there to see or open it."""
    box = "hat box (hat 56)"  # the Police Siren Hat's, Junkyard Isles
    before = g.pickups("Level_214")
    expect(before.get(box) is False, f"before the hat came: {before}")
    server.write("/send CycleTest Police Siren Hat")
    g.received("Police Siren Hat")
    after = g.pickups("Level_214")
    expect(after.get(box) is False, f"after the hat came: {after}")
    return "the box of the Police Siren Hat is still there with the hat received"


@test()
def replayed_pickups(g: Play, server: Program) -> str:
    """What was found in an earlier sitting stays away on a replay; what wasn't is still there."""
    before = g.pickups("Level_201")
    found = {"hat box (hat 55)", "Winged Sapphire", "Legendary Treasure"}
    left = {"hat box (hat 69)", "Luck-O-Tron Wheel"}
    expect(found | left <= set(before) and not any(before.values()), f"before: {before}")
    g.found_earlier("2208100025\tRumbletown: Legendary Treasure\n2208100027\tRumbletown: Winged Sapphire\n"
                    "2208100029\tRumbletown: Hat 1\n", "Level_201\t55\tRumbletown: Hat 1\n")
    after = g.pickups("Level_201")
    expect({n for n, gone in after.items() if gone} == found, f"after: {after}")
    return "Hat 1, Winged Sapphire and Legendary Treasure gone, Hat 2 and Luck-O-Tron Wheel still there"
