# Skylanders Giants Setup Guide

Version 0.0.10 has the Skylanders Giants Client and the game's side of the link. It is a test
version: what the game reports as checks is still being confirmed in play (see "What counts" below).

## Requirements

- Your own Skylanders Giants Xbox 360 disc (North American release; the port checks `default.xex`).
- [GiantsRecomp with Archipelago support](https://github.com/padlockRadio/GiantsRecomp) (branch
  `archipelago`), built as its README describes.
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.9 or newer.

## Generating a seed

1. Put `skylanders_giants.apworld` into Archipelago's `custom_worlds` folder.
2. Create your options file from the Options Creator in the Archipelago Launcher.
3. Generate as usual.

## Playing

1. In GiantsRecomp's settings file (`giantsrecomp.toml`), under `[Archipelago]`, set
   `archipelago = true`.
2. Open the Archipelago Launcher and start **Skylanders Giants Client**. Connect to the room with
   your slot name, as with any client.
3. Start the game. The client says "Game connected" when it sees the game (and "Game disconnected"
   when the game closes); `/game` shows it at any time. Keep the client open while you play.

The client and the game share the folder `Documents\Skylanders\Giants\Archipelago`. Each slot gets
its own folder there (`<seed>_<slot>`), so two seeds never mix their checks. The `/folder` command
in the client shows where it is.

- Checks the game finds are sent as soon as the client sees them. A check found while the client is
  closed is sent the next time it connects.
- Items received pop up at the top of the screen, like the game's hint banners. So do the items
  your checks send to other players.
- A figure is locked in the portal menu until its item arrives. Your starting Giant and two
  Skylanders arrive when you first connect. Figures the seed's figure pool leaves out stay locked.
- The goal is sent by itself: when you finish the last chapter (Kaos), or when you have the
  Legendary Treasures the seed asks for.

## What counts so far

Confirmed in play: finishing a chapter, its Soul Gem, Legendary Treasure, Story Scroll, Winged
Sapphire and hats, and achievements (Achievementsanity). Chests and Luck-O-Tron wheels (one per
story chapter) are recorded but not yet confirmed. The level cap is in the game but not yet confirmed in play. Skystones,
Heroic Challenges, Brock's Arena and upgrades aren't reported by the game, so they aren't options. Elemental gates and Feats of Strength are always in logic.

## Traced Hats (optional)

Every chapter has two hats (Chapter 1 has three), but the game only reports the ones APWorld 0.0.8 knew
about. The **Traced Hats** option adds the other 12 as checks. The client reads them from the game's
log, so it needs two things:

1. In `giantsrecomp.toml`, set `archipelago_script_trace = true`.
2. Tell the client where the game writes its logs, once: `/logs <folder>`, the `logs` folder next to
   GiantsRecomp's exe (or start it with `--logs <folder>`). It remembers the folder.

Leave the option off unless both are set up: those 12 hats would otherwise never send, and could hold
something you need. Known limit: Traced Hats aren't marked collected in the game, so one can appear
again when you replay its chapter. In Time of the Giants, picking it up again counts as the third hat.
