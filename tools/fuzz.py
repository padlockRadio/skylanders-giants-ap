"""Generate many seeds with random options and report what fails.

Run from an Archipelago checkout that has the world in worlds/skylanders_giants:

    python /path/to/tools/fuzz.py 500            # 500 solo seeds
    python /path/to/tools/fuzz.py 200 --players 3  # 200 multiworlds of three Skylanders Giants slots

Each run does the whole generation up to and including fill, then checks that the game can be beaten
and every location holds an item. Failures are grouped by message, with the first seed and options of
each group, so any one can be generated again on its own. An OptionError is expected for option sets
that ask for more items than locations (All Compatible with variants and few sanities).
"""
import argparse
import collections
import os
import random
import sys
import traceback

sys.path.insert(0, os.getcwd())

from BaseClasses import CollectionState  # noqa: E402
from Fill import distribute_items_restrictive  # noqa: E402
from Options import Choice, Range, TextChoice, Toggle  # noqa: E402
from test.general import gen_steps, setup_multiworld  # noqa: E402
from worlds import AutoWorldRegister  # noqa: E402
from worlds.AutoWorld import call_all  # noqa: E402

WORLD = AutoWorldRegister.world_types["Skylanders Giants"]
SKIP = {"death_link", "plando_items", "item_links", "start_inventory", "start_inventory_from_pool", "start_hints",
        "start_location_hints", "exclude_locations", "priority_locations", "local_items", "non_local_items"}


def random_options(r: random.Random) -> dict:
    options = {}
    for key, option in WORLD.options_dataclass.type_hints.items():
        if key in SKIP:
            continue
        if issubclass(option, Range):
            options[key] = r.choice([option.range_start, option.range_end, r.randint(option.range_start, option.range_end)])
        elif issubclass(option, Toggle):
            options[key] = r.random() < 0.5
        elif issubclass(option, TextChoice):
            options[key] = "any"
        elif issubclass(option, Choice):
            options[key] = r.choice(list(option.options.values()))
    return options


def generate(options: list[dict], seed: int) -> None:
    multiworld = setup_multiworld([WORLD] * len(options), gen_steps, seed, options)
    distribute_items_restrictive(multiworld)
    call_all(multiworld, "post_fill")
    if not multiworld.can_beat_game(CollectionState(multiworld)):
        raise AssertionError("not beatable")
    empty = [location.name for location in multiworld.get_locations() if location.item is None]
    if empty:
        raise AssertionError(f"{len(empty)} empty locations")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=int)
    parser.add_argument("--players", type=int, default=1)
    parser.add_argument("--first", type=int, default=0, help="first seed")
    args = parser.parse_args()

    failures: collections.Counter[str] = collections.Counter()
    first: dict[str, tuple[int, list[dict], str]] = {}
    for seed in range(args.first, args.first + args.runs):
        r = random.Random(seed * 7919 + args.players)
        options = [random_options(r) for _ in range(args.players)]
        try:
            generate(options, seed)
        except Exception as e:  # noqa: BLE001 - every failure is reported
            key = f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"
            failures[key] += 1
            first.setdefault(key, (seed, options, traceback.format_exc(limit=-3)))
    print(f"{args.runs} runs of {args.players} player(s): {sum(failures.values())} failed")
    for key, count in failures.most_common():
        seed, options, trace = first[key]
        print(f"\n{count}x {key}\n  first: seed {seed}, options {options}\n{trace}")


if __name__ == "__main__":
    main()
