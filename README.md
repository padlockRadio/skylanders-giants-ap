# Skylanders Giants for Archipelago

An [Archipelago](https://archipelago.gg) world for Skylanders Giants (Xbox 360), played through a fork
of [GiantsRecomp](https://github.com/padlockRadio/GiantsRecomp), the native Windows port.

**Version 0.0.29:** the APWorld generates seeds, and the Skylanders Giants Client links GiantsRecomp (branch `archipelago`) to a room: checks go out, items come in and pop up in the game, figures stay locked until their item arrives. Being tested in play.

- `skylanders_giants/`: the world (copy or symlink into Archipelago's `worlds/`, or zip as `.apworld`)
- `mod/`: `archipelago.dll`, the game side: a code mod GiantsRecomp loads from its `mods` folder ([mod/README.md](mod/README.md))
- [Setup guide](skylanders_giants/docs/setup_en.md), [about the game](<skylanders_giants/docs/en_Skylanders Giants.md>), [changelog](CHANGELOG.md) and [example YAML](examples)
- `tools/gen_figures.py`: builds `data/figures.json` from skylanders-portal's figure catalog
- `tools/fuzz.py`: generates many seeds with random options (solo or multiworld) and reports what fails
- `tools/disc/`: read-only scans of your own disc that produced the check counts

## Development

    git clone https://github.com/ArchipelagoMW/Archipelago
    ln -s "$PWD/skylanders_giants" Archipelago/worlds/skylanders_giants
    cd Archipelago && python -m pytest worlds/skylanders_giants
    python ../tools/fuzz.py 500                 # random options, solo; --players 3 for multiworlds

## Credits

The figure catalog and the Alchemy file formats come from
[tsapZ/skylanders-portal](https://github.com/tsapZ/skylanders-portal) (MIT). Skylanders is a trademark
of its owners; this project is unofficial and ships no game data.

## License

MIT, see [LICENSE](LICENSE). Skylanders is a trademark of Activision; no game data is included.
