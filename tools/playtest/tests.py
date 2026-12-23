"""The tests of the cycle. Each starts on the ship's first deck (cycle.py takes the player back there
before every one), gets the running game and the server, and returns what it saw; anything raised is a
failure. PROVES and HAND say what a pass means and what still has to be played by hand.
"""
from __future__ import annotations

import re
import time

from harness import Program
from play import HUB, Play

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


@test(seconds=220)
def padlocks(g: Play, server: Program) -> str:
    """Persephone's list shows Chill's upgrades locked while none of their items has arrived."""
    g.enter_shop()
    start = g.size()
    g.open_shop()
    for _ in range(10):  # the mod logs them up to a second or so after the list shows
        locked = set(re.findall(r'"Chill: ([^"]+)" not open yet', g.since(start)))
        if len(locked) >= 5:
            break
        time.sleep(0.5)
    g.shot("padlocks")
    for _ in range(2):
        g.tap("a", 0.8)  # buying a locked one must do nothing
    expect(len(locked) >= 5, f"only {len(locked)} upgrades were locked: {sorted(locked)}")
    expect("bought" not in g.since(0).lower(), "a locked upgrade was bought")
    return f"{len(locked)} upgrades locked"


@test(seconds=220)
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
def hat_box_stays(g: Play, server: Program) -> str:
    """A hat that arrived before its box was opened doesn't take the box away: it is still a check. This is
    the mod's answer when the box asks; nobody walks there to see or open it."""
    box = "hat box (hat 56)"  # the Police Siren Hat's, Junkyard Isles
    before = g.pickups("Level_214", 3)
    expect(before.get(box) is False, f"before the hat came: {before}")
    server.write("/send CycleTest Police Siren Hat")
    g.received("Police Siren Hat")
    after = g.pickups("Level_214", 3)
    expect(after.get(box) is False, f"after the hat came: {after}")
    return "the box of the Police Siren Hat is still there with the hat received"


@test(needs_test_build=True, seconds=220)
def one_hit_wins(g: Play, server: Program) -> str:
    """The test build's "onehit" beats an enemy in one hit and leaves the Skylander alone. It is what lets a
    test get past fights; it says nothing about the fights themselves."""
    g.to_chompies()
    g.do("set cheat_no_health_loss true")
    g.dev("onehit on")
    start, full = g.size(), g.health_left()
    for i in range(40):
        g.tap("a", 0.3)
        if "TEST onehit" in g.since(start):
            break
        if i % 3 == 2:
            g.do("stick 0 1 200")
            time.sleep(0.25)
    time.sleep(2)
    hits = g.since(start).count("TEST onehit")
    kept = g.health_left() == full
    g.dev("onehit off")
    g.do("set cheat_no_health_loss false")
    expect(hits > 0 and kept, f"{hits} beaten, the Skylander's health {'kept' if kept else 'lost'}")
    return f"{hits} beaten in one hit, the Skylander unhurt"


@test(seconds=220)
def knockout_restart(g: Play, server: Program) -> str:
    """A Skylander knocked out by an enemy, then the game's own "Restart Chapter": the mod counts the fall and
    the game over, and the chapter starts over with the same Skylander fit to play. Its health is set to 1
    before the enemy's bite."""
    g.to_chompies()
    start = g.size()
    end = time.time() + 40
    while "a Skylander fell" not in g.since(start):
        expect(time.time() < end, "no enemy knocked the Skylander out")
        g.weaken()
        time.sleep(0.5)
        g.do("stick 0 1 100")
    g.wait("the game asks player 1 for a Skylander", 15, start)
    time.sleep(3)  # the button does nothing before its prompt is up
    g.tap("y", 2.5)
    g.tap("left", 1)
    start = g.size()
    g.tap("a", 1)
    g.wait("the chapter restarted with every Skylander down", 10, start)
    g.wait(r"player's creature \(hp variable", 30, start)
    time.sleep(6)
    expect("NeedsRemoval" not in g.since(start), "the Skylander still needs a rest after the restart")
    expect(g.health_left() > 1, f"{g.health_left()} health after the restart")
    return f"one fall, one game over, Rumbletown again with {g.health_left()} health"


@test()
def replayed_pickups(g: Play, server: Program) -> str:
    """What was found in an earlier sitting stays away on a replay; what wasn't is still there."""
    before = g.pickups("Level_201", 5)
    found = {"hat box (hat 55)", "Winged Sapphire", "Legendary Treasure"}
    left = {"hat box (hat 69)", "Luck-O-Tron Wheel"}
    expect(found | left <= set(before) and not any(before.values()), f"before: {before}")
    g.found_earlier("2208100025\tRumbletown: Legendary Treasure\n2208100027\tRumbletown: Winged Sapphire\n"
                    "2208100029\tRumbletown: Hat 1\n", "Level_201\t55\tRumbletown: Hat 1\n")
    after = g.pickups("Level_201", 5)
    expect({n for n, gone in after.items() if gone} == found, f"after: {after}")
    return "Hat 1, Winged Sapphire and Legendary Treasure gone, Hat 2 and Luck-O-Tron Wheel still there"


@test()
def collection_achievements(g: Play, server: Program) -> str:
    """Seeker Adept and Soul Surfer are sent by the mod once the items they count have arrived, not before.
    The game's own medal isn't looked at."""
    def sent(name: str) -> bool:
        return f'check "Achievement: {name}"' in g.since(start)
    start = g.size()
    chapters = ("Time of the Giants", "Junkyard Isles", "Rumbletown", "Cutthroat Carnival", "Glacier Gully",
                "Secret Vault of Secrets", "Wilikin Village", "Troll Home Security", "Aerial Attack!", "Molekin Mountain")
    for chapter in chapters[:9]:
        server.write(f"/send CycleTest Legendary Treasure ({chapter})")
    server.write("/send CycleTest Soul Gem (Tree Rex)")
    g.received("Soul Gem (Tree Rex)")
    expect(not sent("Seeker Adept") and not sent("Soul Surfer"), "sent before the last item came")
    server.write(f"/send CycleTest Legendary Treasure ({chapters[9]})")
    server.write("/send CycleTest Soul Gem (Jet-Vac)")
    g.received("Soul Gem (Jet-Vac)")
    expect(sent("Seeker Adept") and sent("Soul Surfer"), "not sent with the last item there")
    return "both sent with the last item they count"


@test(seconds=200)
def dragon_engine_opens_shop(g: Play, server: Program) -> str:
    """The Dragon Engine put on in the ship menu once its item is there opens the way down to Hatterson's
    shop, which is walked, and a hat bought there sends its check. Other tests may have sent the item before."""
    server.write("/send CycleTest Legendary Treasure (Kaos' Castle)")
    server.write("/send CycleTest Legendary Treasure (Time of the Giants)")
    server.write("/send CycleTest Gold (250)")
    g.received("Gold (250)")
    g.ready()
    for _ in range(3):  # Breakstone and Eon speak first
        g.warp(98, 328, -126.2)
        for _ in range(8):
            g.tap("a", 0.7)
    g.warp(98, 328, -126.2)
    g.tap("y", 3)
    for button in ("right", "down", "down"):
        g.tap(button, 0.8)
    g.shot("ship-menu")
    g.tap("a", 1.5)
    g.tap("b", 2)
    expect(g.get("Dragon_Engine") == 1, "the Dragon Engine isn't on the ship")
    log = g.since(0)
    expect("told ship part 1 is" in log and "told ship part 8 is" in log, "not the parts of these two chapters")
    g.tap("right", 0.6)  # "Want to fly around the ship?" No
    g.tap("a", 1.5)
    g.jump(HUB)
    g.ready()
    g.warp(15.5, -12.6, 21.4)
    for place in ((20, 21.4), (20.2, 28.5), (15, 28.6)):
        g.step_to(*place)
    at = g.here()
    expect(at[1] > 300, f"not in Hatterson's shop but at {at}")
    keeper = g.actors("^Hatterson$")[0].now
    start = g.size()
    for _ in range(2):  # he greets newcomers at length
        g.warp(keeper[0] + 1.5, keeper[1], keeper[2] + 1.5)
        g.tap("y", 1.5)
        for _ in range(14):
            g.tap("a", 1.2)
            g.tap("left", 0.4)  # from No to Yes, once he asks
            if "Hatterson's Shop" in g.since(start):
                g.tap("b", 1.5)
                return "walked in with the Dragon Engine on, and a hat bought there sent its check"
    g.shot("hatterson")
    raise AssertionError("no hat was bought")


@test(seconds=200)
def chests_and_hat_box(g: Play, server: Program) -> str:
    """The four chests and a hat box of Lost City of Arkus are opened and send their checks; all are gone when
    the chapter is loaded again. The Skylander is put beside each: nothing is said about the way to them."""
    def boxes() -> list:
        return [a for a in g.actors(r"^(Chest\(\d\)|HatBox_Pickup_water)$") if any(a.start)]
    start = g.size()
    g.jump("Level_207")
    g.ready()
    there = boxes()
    expect(len(there) == 5, f"{[a.name for a in there]}")
    unopened = [a.name for a in there if not g.open_box(a)]
    log = g.since(start)
    sent = [name for name in ("Chest 1", "Chest 2", "Chest 3", "Chest 4", "Hat 1")
            if f'check "Lost City of Arkus: {name}"' in log]
    expect(len(sent) == 5, f"only {sent} sent, {unopened} not there")
    for _ in range(3):
        g.tap("a", 1)
    g.jump("Level_207")
    g.ready()
    again = [a.name for a in boxes() if g.open_box(a)]
    expect(not again, f"{again} still there on the replay")
    return "4 chests and a hat box opened, 5 checks, none of them there on the replay"


@test(needs_test_build=True, seconds=280)
def empire_of_ice(g: Play, server: Program) -> str:
    """The whole level in its story's order: Haldor is freed, the four groups of catapult parts are brought,
    the catapult is built and breaks the wall, and the level's completion check is sent. The Skylander is put
    from place to place and wins every fight, the wall's too, in one hit."""
    def talk(times: int) -> None:
        for _ in range(times):
            g.tap("a", 0.9)

    def fetch(x: float, y: float, z: float, count: int) -> None:
        g.warp(x + 2.5, y + 0.6, z + 2.5)  # its parts are switched on once the Skylander is in the area
        time.sleep(1.2)
        for dx, dz in ((0, 0), (1, 0), (0, 1)):
            g.warp(x + dx, y + 0.4, z + dz)
        time.sleep(1.5)
        expect(g.get("Part_Count") == count, f"{g.get('Part_Count')} groups of parts instead of {count}")
        talk(8)  # no g.ready(): the parts can lie where there is no room to walk

    start = g.size()
    g.do("set cheat_no_health_loss true")
    g.jump("Level_003_IceExp_Load")
    g.ready()
    g.dev("onehit on")
    for _ in range(4):  # the Cyclopses that hold Haldor
        for place in ((3, 0.6, 132), (-8, 0.6, 142)):
            g.warp(*place)
            g.beat_all(6)
        if any(g.memory.word(a.at + 28) == 8 for a in g.actors(r"^Haldor_C$")):
            break
    g.warp(-17, 0.6, 68)
    time.sleep(1)
    fetch(-15.7, 0, 63.2, 1)
    g.ready(30)
    fetch(-35, -6.9, 65, 2)
    g.warp(-236, -22.5, 107)
    time.sleep(1.5)
    fetch(-239.5, -23.4, 104.5, 3)
    g.warp(-17, 0.6, 40)  # Haldor asks for the last one at the catapult
    time.sleep(2)
    talk(6)
    g.ready(30)
    fetch(-43, 5, -23, 4)
    g.warp(-17, 0.6, 40)
    g.ready(30)
    g.step_to(-14, 37, 4)
    done = 'check "Empire of Ice: Complete"'
    for _ in range(40):  # past the scene, then the catapult: held down it is drawn, let go it shoots
        if done in g.since(start):
            break
        g.do("tap a\nwait 0.5\nhold a 1200")
        time.sleep(3)
    g.dev("onehit off")
    expect(done in g.since(start), "the wall didn't fall")
    return "Haldor freed, the catapult built, the wall down, and the level's completion check sent"


@test(seconds=200)
def heroic_challenge(g: Play, server: Program) -> str:
    """A challenge entered through Cali is won by breaking its six paintings, and sends its check. The
    Skylander is put before each painting; enemies can't hurt it."""
    g.do("set cheat_no_health_loss true")
    g.ready()
    start = g.size()
    g.warp(-10.3, -12.6, 16.9)
    for n in range(24):
        if n % 6 == 0:
            g.tap("y", 1.5)
        g.tap("a", 1.5)
        if "Where: Challenge" in g.since(start):
            break
    g.wait(r"Where: Challenge_Level_003", 30, start)
    time.sleep(3)
    for _ in range(10):  # its introduction
        g.tap("a", 0.8)
    g.ready()
    line = len(server.lines)
    paintings = [a.start for a in g.actors("^Frame_E") if a.start[0] > 0]
    expect(len(paintings) == 6, f"{len(paintings)} paintings")
    for x, y, z in paintings:
        broken = g.get("Chompies killed")  # the game's own counter for every challenge
        for dx, dz in ((0, 1.2), (0, 3), (-3, 0), (3, 0), (0, -3), (0, 2)):
            if g.warp(x + dx, y, z + dz)[1] > y - 7:
                g.hit(x, z, 4)
            if g.get("Chompies killed") != broken or "Heroic Challenge: " in g.since(start):
                break
    g.wait(r"Heroic Challenge: .* won", 10, start)
    server.wait_line(r"Heroic Challenge: Where Art Thou, Paintings\?", 10, line)
    g.do("set cheat_no_health_loss false")
    return "Where Art Thou, Paintings? won, and the server has its check"
