# Skylanders Giants Setup Guide

This guide covers APWorld **0.0.7** with the GiantsRecomp `archipelago` branch (build ap13, commit
`b9b3d22` or newer). Both are test versions. Parts of the game's side are built but not yet
confirmed in play; this guide marks those as **untested**, and some options do nothing in the game
yet (see [Options](#options)).

## What you need

- Your own **Skylanders Giants Xbox 360 disc** (the North American release, which is region-free),
  as an ISO or an extracted folder. GiantsRecomp checks its `default.xex`. Wii, PS3, 3DS and PC
  versions don't work.
- **Windows 10 or 11 (64-bit)** with a DirectX 12 graphics card.
- **GiantsRecomp with Archipelago support**: the `archipelago` branch of
  [padlockRadio/GiantsRecomp](https://github.com/padlockRadio/GiantsRecomp/tree/archipelago). There
  is no release of it yet, so you build it yourself (below). The regular GiantsRecomp releases and
  Core of Light do **not** have Archipelago support.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.9 or newer.**
- The APWorld, `skylanders_giants.apworld` (version 0.0.7).
- Optional: a real Portal of Power and your figures. You can play without either (see
  [Portal modes](#portal-modes)).

## 1. Build GiantsRecomp

Building needs Visual Studio 2022 (with "Desktop development with C++" and "C++ Clang tools for
Windows"), CMake 3.25+, Ninja, Git, [just](https://github.com/casey/just) and Python 3. GiantsRecomp's
[docs/development.md](https://github.com/padlockRadio/GiantsRecomp/blob/archipelago/docs/development.md)
has the full steps; in short:

1. Turn on Windows Developer Mode, then run once:

       git config --global core.symlinks true
       git config --global core.longpaths true

2. Get the branch with its submodules:

       git clone --recursive -b archipelago https://github.com/padlockRadio/GiantsRecomp.git
       cd GiantsRecomp

3. Open the **x64 Native Tools Command Prompt for VS 2022** and run everything from there.
4. Put your disc in `rom\` so that `rom\default.xex` exists. From an ISO:

       extract-xiso -d rom "path\to\Giants.iso"

5. Build and start the game:

       just regen-release     # recompiles the game's code from rom\default.xex, then builds
       just play-release

   The first build takes a long time. Later, after pulling new commits, `just build-release` is
   enough unless the commit says the generated code changed (then `just regen-release`).

## 2. Turn Archipelago on in the game

Open `giantsrecomp.toml` (next to the game's executable; copy `giantsrecomp.toml.example` there and
rename it if it doesn't exist yet) and add:

```toml
["Archipelago"]
archipelago = true
```

With `archipelago` off, the game plays as normal and records nothing.

Two more settings in the same section are for testing:

| Setting | Default | What it does |
|---|---|---|
| `archipelago_keep_local_rewards` | `false` | `true`: hats and Soul Gems you pick up are also given to you by the game, with the game's own pop-ups. Off, they are only checks. |
| `archipelago_script_trace` | `false` | `true`: writes a trace of the game's collection scripts to the log, for finding new checks. Slows the game; leave it off. |

## 3. Install the APWorld

Double-click `skylanders_giants.apworld`, or put it into the `custom_worlds` folder of your
Archipelago install. Restart the Archipelago Launcher afterwards. **Skylanders Giants Client** then
appears in the Launcher's list.

## 4. Create your options file

In the Archipelago Launcher, open **Options Creator**, pick Skylanders Giants, set your options (see
[Options](#options)) and export the YAML. Or use **Generate Template Options** and edit the
`Skylanders Giants.yaml` it writes. Give the YAML to whoever generates the multiworld, or generate
it yourself as with any game.

## 5. Connect and play

1. Open the Archipelago Launcher and start **Skylanders Giants Client**.
2. Connect to the room (`/connect <address>`, or the address field at the top) and enter your slot
   name when asked.
3. Start GiantsRecomp. The client says **"Game connected."** when it sees the game running with
   Archipelago on, and "Game disconnected" when the game closes. `/game` shows it at any time.
4. Play. Keep the client open while you play.

On connecting, the client sends your starting Giant and two Skylanders, and the portal menu
unlocks them.

### Client commands

Besides the usual Archipelago client commands (`/connect`, `/disconnect`, `/received`, `/missing`
and so on):

| Command | What it does |
|---|---|
| `/game` | Says whether the game is connected, and which slot folder it uses. |
| `/folder` | Shows the folder the client and game share, and this slot's folder in it. |
| `/resync` | Sends every check the game found again, and rewrites the received items for the game. |

### Where the files are

The client and the game share the folder `Documents\Skylanders\Giants\Archipelago` (the client finds
Documents also when Windows moved it into OneDrive). Each slot gets its own folder there,
`<seed>_<slot>`, so two seeds never mix their checks or items. The game keeps using the last slot the
client connected, also while the client is closed.

Checks are written to disk the moment the game finds them, so nothing is lost if the client is
closed or the connection drops: they are sent the next time the client connects. Checks found
before a client ever connected a slot go into `Archipelago\checks.txt` instead of a slot folder.
How the files look is in [client.md](client.md).

The client's command-line options: `--name <slot>`, `--folder <path>` (another shared folder than
the default), and an `archipelago://` URL to connect straight away.

## Portal modes

GiantsRecomp's portal is set by `portal_mode` under `["Portal"]` in `giantsrecomp.toml`, or in the
game's settings (F4 > Portal). With Archipelago on, every figure is locked until its item arrives,
whichever way it comes in.

| `portal_mode` | Settings name | With Archipelago |
|---|---|---|
| `hybrid` (default) | Automatic | The portal menu (Guide or Back + Start on a controller, F6 on the keyboard) **and** a real USB portal. Recommended. |
| `software` | Virtual | The portal menu only. Play without any figures. |
| `usb` | Real USB portal only | Runs as `hybrid` while Archipelago's lock is set, so real toys go through the lock too. **Untested.** |
| `none` | | No portal. Not playable. |

**The portal menu.** With Archipelago on, the menu gets an **Unlocked** tab with the figures you
have received. Locked figures, magic items and variants show a padlock and can't be put on. A
figure's progress is kept in a file in `Documents\Skylanders\Figures`, so you don't need to own it.

**A real USB portal** (PS3, Wii and PC portals as they are; an Xbox 360 portal needs the WinUSB
driver, as for Xenia). A locked toy put on the portal stays out of the game, with a message saying
it is locked. Once its item has arrived, lift it and put it back on. **Untested in play.**

Real toys are written to as on the console: the level, gold and upgrades you earn in a seed are
saved on the figure itself. The game backs up each figure the first time it saves over it, and
the portal menu can put an older version back. If you don't want a seed to change your figures,
use the portal menu's copies instead of the toys. (The **Sandboxed Figures** option is meant to
keep every seed's figure data apart, but the game doesn't do that yet.)

**Variants.** Paint-only variants (metallic, flocked, glow-in-the-dark and other chase paints) count
as their base figure: once the base figure's item arrives, they come in too. A figure that the
APWorld doesn't list at all (for example a later game's toy) stays locked.

## Options

The options are grouped as in the Options Creator. "In the game" says what GiantsRecomp does
with each one today.

### Goal

| Option | Values | Default | In the game |
|---|---|---|---|
| Goal | `kaos`, `legendary_treasures` | `kaos` | **Kaos**: the client sends your goal when you finish Chapter 16, Bringing Order to Chaos!. **Legendary Treasures**: the client sends it once you've received the number below. |
| Legendary Treasures Needed | 1-16 | 12 | Counted by the client from the Legendary Treasure items received (only the 16 story chapters' treasures count there, see [Known limits](#known-limits)). |
| Skylanders Needed for Kaos | 3-24 | 12 | Logic only: the final chapter is in logic once you have this many different Skylanders. The game doesn't stop you going earlier. |

### Figures

| Option | Values | Default | In the game |
|---|---|---|---|
| Figure Pool | `giants_releases`, `all_compatible` | `giants_releases` | Which figures are items. **Giants Releases**: the figures released alongside Giants, including the Series 2 Skylanders. **All Compatible**: also the Spyro's Adventure figures, magic items and adventure packs (the four adventure packs' levels are then chapters with checks). Figures outside the pool stay locked all game. |
| Variants | on/off | off | Variants that look or play differently (LightCore, Legendary, alternate models such as Granite Crusher) are items of their own. A variant and its base form are separate items. |
| Starting Giant | a Giant's name, or `random` | `random` | One of Bouncer, Crusher, Eye-Brawl, Hot Head, Ninjini, Swarm, Thumpback, Tree Rex. |
| Starting Skylander 1 and 2 | a Giants-release Skylander's exact name (for example `Pop Fizz` or `Spyro (Series 2)`), or `any` | `any` | Random picks favour elements Chapter 1's elemental zones need. The two can't be the same figure. |

### Progression

| Option | Values | Default | In the game |
|---|---|---|---|
| Chapter Unlocks | on/off | on | Chapters 2-16 are items. **Logic only: the game doesn't lock chapters yet.** Play only the chapters you have received, or you'll find checks out of logic. |
| Level Cap | on/off | off | Skylanders can't level past 5, plus 2 for each Level Cap Increase (up to 15). The game cuts XP awards at the cap. **Untested.** |
| Upgradesanity | on/off | off | **Not in the game yet. Keep it off:** the game doesn't send upgrade checks or limit upgrades, so these locations can never be checked and the seed may be impossible to finish. |
| Upgrade Progression | `progressive_upgrades`, `progressive_characters` | `progressive_characters` | Only with Upgradesanity. |
| Gold and XP Boosts | 0-100 (%) | 0 | How much of the filler is Gold and XP Boosts. Each Boost received raises all gold and XP the game gives by 1%, for every Skylander. **Untested.** |

### Sanities

| Option | Default | In the game |
|---|---|---|
| Chestsanity | off | Each treasure chest is a check, filled in the order you open them in a chapter (Chest 1, 2, ...). Built, **not yet confirmed in play**. |
| Heroicsanity | off | **Not in the game yet. Keep it off.** |
| Arenasanity | off | **Not in the game yet. Keep it off.** |
| Stonesanity | off | **Not in the game yet. Keep it off.** |
| Achievementsanity | off | The game's 45 achievements are checks. Confirmed in play. The hard ones (Nightmare, no-damage runs, Skystones tricks, level 15, 65,000 treasure) only ever hold filler. Upgrade Uniter is left out while Upgradesanity is on. See [Known limits](#known-limits) about achievements you already have. |

### Figure Data

| Option | Default | In the game |
|---|---|---|
| Sandboxed Figures | on | **Not in the game yet.** Meant to keep a separate copy of every figure for each seed. Today figures are saved as in normal play (see [Portal modes](#portal-modes)). |
| Sandbox Start | `fresh` | **Not in the game yet.** |

### Death Link

The option is there, but neither the client nor the game does anything with it yet.

If generation fails with "required items but only ... locations", turn on Chestsanity or
Achievementsanity, or pick a smaller figure pool. This can happen with All Compatible and Variants
both on.

## Known limits

- **Chapters aren't locked in the game.** Chapter Unlocks is logic only for now.
- **Upgradesanity, Heroicsanity, Arenasanity and Stonesanity** have no checks in the game yet.
- **Items the game doesn't give yet:** hats, Legendary Treasures (they count towards the goal in the
  client), Chapter Unlocks and Progressive Upgrades arrive and pop up, but change nothing in the game.
  Figures, gold, XP, Level Cap Increases and Boosts do.
- **Soul Gems** you pick up are only checks; the game doesn't give them to you, and no item gives them
  either, so Soul Gem upgrades can't be bought. `archipelago_keep_local_rewards = true` keeps them.
- **Achievements you already unlocked** on this PC don't fire again, so with Achievementsanity they
  can't be checked a second time, also not in a new seed.
- **Legendary Treasures goal with All Compatible:** generation counts the adventure packs' two
  treasures towards the goal, but the client counts only the 16 story chapters' treasures.
- Skystones, the Heroic Challenges, Brock's Arena and the shop have not been mapped in the game yet.
