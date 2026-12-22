# archipelago.dll

The game side of Skylanders Giants for Archipelago, as a code mod for GiantsRecomp. GiantsRecomp
loads it from the `mods` folder next to `giantsrecompiled.exe` and hands it the game's events (levels
finished, Soul Gems, the scripts' pickups, achievements, gold and XP awards, figures placed). It talks
to the Skylanders Giants Client through text files in `Documents\Skylanders\Giants\Archipelago`, as
before (`src/archipelago/ap_bridge.h`).

A change here needs only this DLL rebuilt, not the game.

## Build

Any C++23 compiler; no SDK and no game code. On Windows, from a Visual Studio developer prompt:

    cmake -S mod -B mod/build
    cmake --build mod/build --config Release
    ctest --test-dir mod/build -C Release        # a stand-in for the game loads the DLL and checks it

`-DARCHIPELAGO_DEVTEST=ON` adds the automatic play test's commands (off; never for a release): see
`tools/playtest/README.md`.

Copy `mod/build/Release/archipelago.dll` into `<GiantsRecomp folder>\mods\`, or pack it into the
APWorld with `python tools/build_apworld.py mod/build/Release/archipelago.dll`: the client then copies
it into the game's `mods` folder by itself (`skylanders_giants/mod_install.py`). GitHub Actions
(`.github/workflows/mod.yml`) builds the DLL and that APWorld on every push and pull request.

## Settings

`mods\archipelago.toml` next to the DLL, `name = true` or `false` (GiantsRecomp's `giantsrecomp.toml`
is read first, so settings kept there from before still count):

| Setting | Default | What it does |
| --- | --- | --- |
| `archipelago` | true | Off: the mod loads but does nothing |
| `archipelago_keep_local_rewards` | false | Testing: collectibles picked up are also given by the game itself |
| `archipelago_script_trace` | false | Developer: logs the game's collection scripts |

## Files

- `include/giants_mod_api.h`: GiantsRecomp's mod interface, a copy of its `src/mods/giants_mod_api.h`.
- `src/main.cpp`: `GiantsModInit`, the events, the pop-ups and the gold and XP awards.
- `src/host.h`, `host.cpp`: the log, guest memory and the settings.
- `src/archipelago/`: what used to be GiantsRecomp's `src/archipelago` (`ap_ids.h` comes from
  `tools/gen_cpp_ids.py`).
