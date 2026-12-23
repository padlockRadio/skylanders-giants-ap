# Skylanders Giants Setup Guide

Version 0.0.29. This is a test version: it generates and plays, but no one has yet played a whole seed from
start to finish. See [What was tested](#what-was-tested).

## What you need

- Your own **Skylanders Giants disc for Xbox 360**, the North American release, as an ISO or an extracted
  folder. Wii, PS3 and other versions don't work.
- **Windows 10 or 11 (64-bit)** and a graphics card with DirectX 12. A controller is best; a keyboard works.
- **GiantsRecomp from the `archipelago` branch** of
  [padlockRadio/GiantsRecomp](https://github.com/padlockRadio/GiantsRecomp/tree/archipelago). There is no
  download of it yet, so you build it yourself (step 1). The regular GiantsRecomp and Core of Light downloads
  can't load the Archipelago part.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.8 or newer.**
- **`skylanders_giants-0.0.29.apworld`**.
- Optional: a real Portal of Power and your figures. Without them you play from the portal menu.

## 1. Build GiantsRecomp

The [development guide](https://github.com/padlockRadio/GiantsRecomp/blob/archipelago/docs/development.md) lists
the tools to install and has the details. In short:

1. Turn on Developer Mode in Windows, then run once:

        git config --global core.symlinks true
        git config --global core.longpaths true

2. Get the branch with everything it uses:

        git clone --recursive -b archipelago https://github.com/padlockRadio/GiantsRecomp.git

3. Put the files of your disc into its `rom` folder, so that `rom\default.xex` exists.
4. Open the **x64 Native Tools Command Prompt for VS 2022**, go to the `GiantsRecomp` folder and run
   `just regen-release`. The first build takes a long time.

The game is then `out\build\win-amd64-release\giantsrecompiled.exe`.

## 2. Install the APWorld

1. Double-click the `.apworld` file, or put it into the `custom_worlds` folder of your Archipelago install.
   Remove an older `skylanders_giants` file there.
2. Restart the Archipelago Launcher. **Skylanders Giants Client** is now in its list.

## 3. Make your options file

Use **Options Creator** in the Archipelago Launcher, or start from the
[example YAML](https://github.com/padlockRadio/skylanders-giants-ap/tree/apworld-0.0.1/examples). Every option is
explained [below](#options).

Give the file to whoever generates the multiworld. To generate it yourself, put it into Archipelago's `Players`
folder and run **Generate** in the Launcher. That computer needs the APWorld too.

## 4. Connect and play

1. Start **Skylanders Giants Client** from the Archipelago Launcher.
2. The first time, tell it where the game is, with the folder that has `giantsrecompiled.exe`:

        /install C:\GiantsRecomp\out\build\win-amd64-release

   The client puts `archipelago.dll` into the game's `mods` folder. It does the same by itself after every APWorld
   update. If the game is running then, it waits until you close it.
3. Connect to the room and enter your slot name.
4. Start the game. The client says **"Game connected"**.
5. When the game asks for a Skylander, open the portal menu: Guide or Back + Start on a controller, F6 on a
   keyboard. The **Unlocked** tab has the figures you received, starting with one Giant and two Skylanders.

Keep the client open while you play. Checks found while it is closed are sent the next time it connects.

## Good to know

- **Use a new save** for each seed.
- **Chapters 1 and 2 are open.** Each Progressive Chapter Unlock opens the next one. If you say yes to Flynn and
  the next chapter is still locked, he stays and a message names the chapter.
- **A figure is locked until its item arrives**, in the portal menu and on a real portal. Metallic, flocked and
  other paint-only variants come with their base figure.
- **A real figure keeps what you earn**: its level, gold and upgrades are saved on the toy, as on the console. To
  leave your toys as they are, play from the portal menu. GiantsRecomp makes a backup of every figure you put on.
- **Persephone's upgrades are locked** until their Progressive Upgrade or Soul Gem item arrives. Locked ones
  show a padlock.
- **Hatterson's shop** opens once you received the Dragon Engine and put it on in the ship menu.
- **A collectible you already found doesn't appear again** when you replay its level.
- **You can replay any chapter**, so no check can be missed.

## Options

### Goal

| Option | Default | What it does |
|---|---|---|
| Goal | Kaos | **Kaos**: finish Chapter 16, Bringing Order to Chaos! **Legendary Treasures**: receive the number set below. |
| Legendary Treasures Needed | 12 | 1 to 16. Only the story chapters' treasures count. |
| Skylanders Needed for Kaos | 12 | 3 to 24. How many Skylanders the logic wants before Chapter 16. The game doesn't stop you from going earlier. |

### Figures

| Option | Default | What it does |
|---|---|---|
| Figure Pool | All Compatible | **All Compatible**: every figure Giants can use, with the Spyro's Adventure figures, magic items and adventure packs. **Giants Releases**: only figures released with Giants, for a shorter seed. |
| Variants as Items | Off | LightCore, Legendary and other variants that play or look different are items of their own. |
| Starting Giant | Random | The Giant you start with. |
| Starting Skylander 1 and 2 | Any | A Skylander released with Giants, by its exact name (`Pop Fizz`, `Spyro (Series 2)`), or `any`. |

### Progression

| Option | Default | What it does |
|---|---|---|
| Level Cap | Off | Skylanders stop at level 5, and 2 levels later for each Level Cap Increase. |
| Hat Cap | On | Skylanders can only wear hats you received. |
| Upgrade Cap | On | Upgrades a figure already owns are off until their item arrives. The figure keeps them. |
| Team Size per Level | 0 | 1 to 6: how many different Skylanders each player can use in a level. 0 is no limit. |
| Gold and XP Boosts | 0 | How much of the filler, in percent, is Boosts. Each raises all gold and XP by 1%. |

### Sanities

| Option | Default | What it adds |
|---|---|---|
| Chestsanity | Off | Every treasure chest. |
| Heroicsanity | Off | The first win of each of 45 Heroic Challenges. |
| Stonesanity | Off | The first win against each of 24 Skystones opponents. |
| Achievementsanity | Off | The 45 achievements. The hard ones only ever hold filler. |
| Upgradesanity | Off | Every upgrade a character first owns. This makes a much longer seed. |
| Upgrade Progression | Progressive Characters | Only with Upgradesanity: one chain of upgrades for each character, or one for everyone. |

Some chests and achievements are checks even with their options off, because the seed needs room for its items.

### Death Link

| Option | Default | What it does |
|---|---|---|
| Death Link Send | Off | **Figure Death**: everyone with Death Link dies when one of your Skylanders is knocked out. **Game Over**: when all are knocked out and you restart the chapter. |

The game doesn't react to other players' deaths yet.

## Client commands

| Command | What it does |
|---|---|
| `/game` | Says whether the game is connected. |
| `/install <folder>` | Sets the game's folder and puts `archipelago.dll` there. |
| `/folder` | Shows the folder the client and the game share. |
| `/resync` | Sends every check again and rewrites the received items. |

## If something is wrong

| What you see | What to do |
|---|---|
| The client asks where GiantsRecomp is | Type `/install` with the folder that has `giantsrecompiled.exe`. |
| "Game connected" never shows | Close the game, check that `mods\archipelago.dll` is in its folder, and start it again. If the file isn't there, use `/install`. |
| No figure can be put on | Connect the client to the room once, so your starting figures arrive. |
| A check or item is missing | Type `/resync`. |
| A real figure stays out | Its item hasn't arrived, or it arrived while the figure was on the portal. Lift it and put it back. |

To report a problem, add the version, your YAML, and what the client showed.

## What was tested

**Seen working in the game:** finishing a chapter, all kinds of collectibles, treasure chests, hat boxes, hats
sold in shops, achievements, the chapter lock, the locked upgrades, the level cap, knockouts and chapter restarts,
and Empire of Ice from start to finish. Of the Heroic Challenges and Skystones opponents, only a few were won so far.
Many of these tests were run by a script with one-hit wins.

**Not seen yet:** a whole seed from start to goal, most Heroic Challenges and Skystones opponents, and a real
portal with locked figures.

**Not in the game yet:** Brock's Arena, and reacting to other players' deaths.
