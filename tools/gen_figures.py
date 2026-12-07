"""Builds skylanders_giants/data/figures.json from skylanders-portal's figure catalog.

Usage: python tools/gen_figures.py <path to skylanders-portal>/src/portal/skylander_catalog_data.h
The catalog (MIT, tsapZ/skylanders-portal) lists every figure with its toy id, variant word,
name, game and category. Only the figures Giants can read are kept: Spyro's Adventure and Giants.
"""
import json
import re
import sys
from pathlib import Path

# Element of every character, by the catalog's toy id (the character a variant belongs to).
ELEMENTS = {
    # Spyro's Adventure
    0: "Air", 1: "Air", 2: "Air", 3: "Air",
    4: "Earth", 5: "Earth", 6: "Earth", 7: "Earth",
    8: "Fire", 9: "Fire", 10: "Fire", 11: "Fire",
    12: "Water", 13: "Water", 14: "Water", 15: "Water",
    16: "Magic", 17: "Magic", 18: "Magic", 23: "Magic", 28: "Magic",
    19: "Tech", 20: "Tech", 21: "Tech", 22: "Tech",
    24: "Life", 25: "Life", 26: "Life", 27: "Life",
    29: "Undead", 30: "Undead", 31: "Undead", 32: "Undead",
    # Spyro's Adventure Legendary figures (own ids, same character)
    404: "Earth", 416: "Magic", 419: "Tech", 430: "Undead",
    # Giants
    100: "Air", 101: "Air", 102: "Earth", 103: "Earth", 104: "Fire", 105: "Fire",
    106: "Water", 107: "Water", 108: "Magic", 109: "Magic", 110: "Tech", 111: "Tech",
    112: "Life", 113: "Life", 114: "Undead", 115: "Undead",
}
GIANT_IDS = {101, 102, 104, 107, 109, 110, 112, 114}
# Legendary Spyro's Adventure figures share their character with the core figure.
CHARACTER_OF = {404: 4, 416: 16, 419: 19, 430: 30, 28: 16}
ROW = re.compile(r'\{(\d+), (\d+), "([^"]+)", "([^"]+)", "([^"]+)"\}')


def main() -> None:
    catalog = Path(sys.argv[1]).read_text(encoding="utf-8")
    base_names: dict[int, str] = {}
    figures = []
    for toy, variant, name, game, category in ROW.findall(catalog):
        if game not in ("Spyro's Adventure", "Giants") or category == "Unreleased":
            continue
        toy, variant = int(toy), int(variant)
        name = name.replace("Dragon_s", "Dragon's").replace("Eye Brawl", "Eye-Brawl")
        if category in ("Cores", "Giants") and "(Series 2)" not in name:
            base_names[toy] = name
        figures.append({"toy": toy, "variant": variant, "name": name, "game": game,
                        "category": category})
    for f in figures:
        cat = f["category"]
        if cat in ("Cores", "Giants", "LightCores", "Variants", "Chase Variants"):
            character = CHARACTER_OF.get(f["toy"], f["toy"])
            f["kind"] = "skylander"
            f["character"] = base_names[character]
            f["element"] = ELEMENTS[f["toy"]]
            f["giant"] = character in GIANT_IDS
            f["series2"] = "(Series 2)" in f["name"]
            f["base"] = cat in ("Cores", "Giants")
        elif cat == "Sidekicks":
            f["kind"] = "sidekick"
        elif f["toy"] >= 300:
            f["kind"] = "adventure_pack"
        else:
            f["kind"] = "magic_item"
    out = Path(__file__).resolve().parent.parent / "skylanders_giants" / "data" / "figures.json"
    out.write_text(json.dumps(figures, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(figures), "figures ->", out)


if __name__ == "__main__":
    main()
