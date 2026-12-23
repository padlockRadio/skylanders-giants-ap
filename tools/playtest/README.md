# The automatic play test

One command builds the mod and the APWorld, makes a new seed, hosts it on this computer (127.0.0.1 only),
connects the client, starts a copy of the game with its own saves, plays the tests and closes what it started.

    python tools/playtest/cycle.py                      everything the normal build can be tested for
    python tools/playtest/cycle.py --test-build         also the tests that need the test commands
    python tools/playtest/cycle.py --only knockout_restart
    python tools/playtest/cycle.py --list               each test and what it says
    python tools/playtest/cycle.py --apworld <file>     test that file instead of building one

It prints one line per test and ends with 0 (all passed), 1 (a failure), 2 (not run: a Giants is already open)
or 3 (over the time limit, `--minutes`). For a failure, look in `testrun/logs/<time>/`: a picture of the screen,
the reason, and the logs of the game, the client and the server.

## What it touches
Only `testrun/` (not in git): copies of the Archipelago install, the game's program, one set of saves and
figures (`*-master`, copied anew for each run). The game's disc files are read where they are. It never starts
while a Giants is open and never closes a program it didn't start.

## How the game is played
- `play.py` presses buttons and takes pictures through GiantsRecomp's `--input_script`, and waits for lines in
  the game's log. `memory.py` reads and sets the scripts' own variables in the running game.
- `jump` loads any chapter the way the scripts do (`Change Level`). Within a level the player walks: a position
  written to memory is put back by the game.
- `tests.py`: each test says in its first lines what a pass proves. Ones that set a counter or a health value
  to get to an event prove what comes after that event, not how a player gets there.

## The test build
`-DARCHIPELAGO_DEVTEST=ON` adds commands (`mod/src/archipelago/ap_devtest.cpp`), written as lines to
`<user data>\Archipelago\devtest.txt`: `onehit on|off`, `finished <n>|off`, `stores <text>|off`. The option is
off, a normal DLL has none of the code, and a test DLL refuses every command unless the slot is named `CycleTest`.
Never put a test DLL into a released APWorld.

## Still by hand
The numbered story chapters from start to finish, Skystones matches (two were won once by hand-steered scripts), the other
Heroic Challenges, how anything looks or feels. `empire_of_ice` plays a whole level in story order, but with one-hit wins.
