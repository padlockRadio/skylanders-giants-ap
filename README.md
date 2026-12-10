# Skylanders Giants for Archipelago

An [Archipelago](https://archipelago.gg) world for Skylanders Giants (Xbox 360), played through a fork
of [GiantsRecomp](https://github.com/padlockRadio/GiantsRecomp), the native Windows port.

**Version 0.0.7:** the APWorld generates seeds, and the Skylanders Giants Client links GiantsRecomp (branch `archipelago`) to a room: checks go out, items come in and pop up in the game, figures stay locked until their item arrives. Being tested in play.

- Players: [setup guide](skylanders_giants/docs/setup_en.md) (building the game, installing, the client, portal modes and every option) and [game page](skylanders_giants/docs/en_Skylanders%20Giants.md).
- How the client and the game talk: [client.md](skylanders_giants/docs/client.md).

- `skylanders_giants/`: the world (copy or symlink into Archipelago's `worlds/`, or zip as `.apworld`)
- `tools/gen_figures.py`: builds `data/figures.json` from skylanders-portal's figure catalog
- `tools/disc/`: read-only scans of your own disc that produced the check counts

## Development

    git clone https://github.com/ArchipelagoMW/Archipelago
    ln -s "$PWD/skylanders_giants" Archipelago/worlds/skylanders_giants
    cd Archipelago && python -m pytest worlds/skylanders_giants

## Credits

The figure catalog and the Alchemy file formats come from
[tsapZ/skylanders-portal](https://github.com/tsapZ/skylanders-portal) (MIT). Skylanders is a trademark
of its owners; this project is unofficial and ships no game data.

## License

MIT, see [LICENSE](LICENSE). Skylanders is a trademark of Activision; no game data is included.
