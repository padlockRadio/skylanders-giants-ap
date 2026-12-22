"""The gold number in the corner of a 960 wide picture of the game (the script's "shot")."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

LEFT, TOP, RIGHT, BOTTOM = 262, 496, 345, 520

# Each digit as the game draws it, learned from pictures of known amounts with `python hud.py <picture> <amount>` (the coin is an o).
KNOWN = Path(__file__).with_name("hud_digits.txt")


def glyphs(picture: Path) -> list[list[str]]:
    image = Image.open(picture).convert("RGB")

    def ink(x: int, y: int) -> bool:
        r, g, b = image.getpixel((x, y))
        return r > 190 and g > 130 and b < 140 and r > b + 90

    rows = [[ink(x, y) for x in range(LEFT, RIGHT)] for y in range(TOP, BOTTOM)]
    # Digits can touch in a column but never in a pixel: found as connected spots.
    spots, seen = [], set()
    for y, row in enumerate(rows):
        for x, on in enumerate(row):
            if not on or (x, y) in seen:
                continue
            stack, spot = [(x, y)], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                spot.append((cx, cy))
                for nx in range(cx - 1, cx + 2):
                    for ny in range(cy - 1, cy + 2):
                        if 0 <= ny < len(rows) and 0 <= nx < len(row) and rows[ny][nx] and (nx, ny) not in seen:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            if len(spot) > 25:
                spots.append(spot)
    spots.sort(key=lambda s: min(x for x, _ in s))
    out = []
    for spot in spots:
        x0, y0 = min(x for x, _ in spot), min(y for _, y in spot)
        width, height = max(x for x, _ in spot) - x0 + 1, max(y for _, y in spot) - y0 + 1
        cells = {(x - x0, y - y0) for x, y in spot}
        out.append(["".join("#" if (x, y) in cells else "." for x in range(width)) for y in range(height)])
    return out


def upgrade_list(picture: Path) -> bool:
    """Whether Persephone's list of upgrades is open: its green A and red B side by side below."""
    image = Image.open(picture).convert("RGB")
    (r, g, b), (r2, g2, b2) = image.getpixel((376, 472)), image.getpixel((502, 472))
    return g > 80 and g > 2 * r and g > 2 * b and r2 > 80 and r2 > 4 * g2 and r2 > 4 * b2


def unlike(a: list[str], b: list[str]) -> float:
    """The share of the ink that isn't in both, at the best fit within a pixel."""
    def ink(g: list[str]) -> set[tuple[int, int]]:
        return {(x, y) for y, row in enumerate(g) for x, c in enumerate(row) if c == "#"}

    one, two = ink(a), ink(b)
    return min(len(one ^ {(x + dx, y + dy) for x, y in two}) for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / len(one | two)


def known() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if KNOWN.exists():
        for block in KNOWN.read_text().split("\n\n"):
            lines = block.split()
            if lines:
                out[lines[0]] = lines[1:]
    return out


def gold(picture: Path) -> str:
    """The number shown; "?" for a digit not learned yet, "" when there is none on screen."""
    table = known()
    text = ""
    for glyph in glyphs(picture):
        score, digit = min(((unlike(glyph, g), d) for d, g in table.items()), default=(1, "?"))
        text += digit if score < 0.35 else "?"
    return text.replace("o", "")  # the coin, which a short number has inside this part of the picture


if __name__ == "__main__":
    import sys

    found = glyphs(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        if len(found) != len(sys.argv[2]):
            sys.exit(f"{len(found)} digits seen, not {len(sys.argv[2])}")
        table = known() | dict(zip(sys.argv[2], found))
        KNOWN.write_text("\n\n".join("\n".join([d, *g]) for d, g in sorted(table.items())) + "\n")
    print(gold(Path(sys.argv[1])))
