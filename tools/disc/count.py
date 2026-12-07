"""Counts pickups per level from scan.py's output. A pickup's template is placed as Name(1), Name(2), ...;
a level with only the bare name has one."""
import json
import re
import sys

KINDS = {
    "hats": r"HatBox_Pickup", "chests": r"Chest", "legendary_treasures": r"Legendary_Treasure_\w+?",
    "story_scrolls": r"StoryTabletPickup", "winged_sapphires": r"Collectable_Fairy(_Template)?",
    "soul_gems": r"ChampionUpgradePickup", "skystones": r"CardGame_Template",
}


def count(names, base):
    rx = re.compile(rf"^(\d+_)?({base})(\(\d+\))?$")
    found = {n for n in names if rx.match(n)}
    numbered = [n for n in found if n.endswith(")")]
    if numbered:
        return len(numbered)
    # Prefixed copies (203_Legendary_...) are the same pickup as the bare name.
    return len({re.sub(r"^\d+_", "", n) for n in found})


def main():
    data = json.load(open(sys.argv[1]))
    print("level", *KINDS, "elemental zones", sep="\t")
    for level, names in sorted(data.items()):
        zones = sorted({m.group(1).capitalize() for n in names
                        for m in [re.search(r"(?i)elementalicon_actor_\(\d+\)_(\w+)", n)] if m})
        print(level, *(count(names, b) for b in KINDS.values()), ",".join(zones), sep="\t")


if __name__ == "__main__":
    main()
