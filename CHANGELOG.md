# Changelog

What each version changes for players. A seed is played with the version it was generated with or a newer
one: older seeds keep the rules they were made with, unless an entry says otherwise.

## Coming from 0.0.10, the last version pushed before 0.0.29

**Change in your YAML**

- Remove `chapter_unlocks` (always on since 0.0.13) and `traced_hats` (gone since 0.0.11).
- `death_link` is now `death_link_send`: `'off'`, `figure_death` or `game_over`.
- `figure_pool` defaults to `all_compatible` (was `giants_releases`). Set it yourself if you want the shorter pool.
- New options: `hat_cap` and `upgrade_cap` (both on by default), `team_size`, `upgradesanity`,
  `upgrade_progression`, `heroicsanity`, `stonesanity`.
- Archipelago 0.6.8 or newer is needed.

A YAML with every option is in [`examples/`](examples).

**New checks:** 44 hats sold in shops, the 12 hat boxes that needed Traced Hats, and as options 45 Heroic Challenges,
24 Skystones opponents and each character's upgrades.

**New items:** Soul Gems, Story Scrolls, Winged Sapphires, Luck-O-Tron wheels, shop hats, and Progressive
Upgrades; with Upgradesanity also Wow Pows and the Soul Gems of characters from Spyro's Adventure.

## 0.0.29 (2026-12-22)

- Logic: the Story Scrolls of Wilikin Village and Lost City of Arkus aren't behind an elemental gate, and
  Rumbletown's Carrot Hat needs a Giant as well as Life. All 35 elemental gates were read from the levels, and
  nearly all were also seen in the game.

## 0.0.28 (2026-12-22)

- The ship paints of Chapters 1 and 8 were swapped; each now comes with the right Legendary Treasure.
- Logic: Chapter 1's Legendary Treasure needs a Giant, not an Undead Skylander.

## 0.0.27 (2026-12-22)

- Received Legendary Treasures of the story chapters can be put on the ship. The Dragon Engine opens
  Hatterson's shop.
- The four achievements that count collected things go by the items you received.
- Every treasure chest in the levels is a check.

## 0.0.26 (2026-12-22)

- Logic for every pickup, Skystones opponent and shop, read from the levels. Before, a seed could need
  something out of reach in four places, and many checks asked for more Skylanders than they needed.
- Empire of Ice and Pirate Seas have no Legendary Treasure, so new seeds have no check or item for them.

## 0.0.25 (2026-12-22)

- The chapter lock holds when you say yes to Flynn. Before, a yes could still lead into a locked chapter.

## 0.0.24 (2026-12-22)

- New options: **Heroicsanity** (45 Heroic Challenges) and **Stonesanity** (24 Skystones opponents). Each check
  is sent for the first win in this game.

## 0.0.23 (2026-12-22)

- Received gold stays on the Skylander.
- Locked upgrades show the game's padlock and "Unavailable" in Persephone's shop.
- With Upgradesanity, characters from Spyro's Adventure have a Soul Gem item and check too.

## 0.0.22 (2026-12-22)

- Progressive Upgrades are in every seed and lock Persephone's shop. Upgradesanity only makes the upgrades checks.

## 0.0.21 (2026-12-22)

- Chapter 2 is open from the start in the logic too. The first Progressive Chapter Unlock opens Chapter 3.

## 0.0.20 (2026-12-21)

- A hat box you haven't opened stays when its hat arrives first.
- Needs Archipelago 0.6.8.

## 0.0.19 (2026-12-21)

- Collectibles whose check was sent don't appear again when you replay a level.

## 0.0.18 (2026-12-21)

- Hat boxes no longer freeze the game.
- A figure above the level cap plays at the cap and keeps its own XP.

## 0.0.15 to 0.0.17 (2026-12-21)

- The 44 hats sold in shops are checks and items of their own.
- Every hat and collectible check has its item in every seed. As many treasure chests, then achievements, are
  checks as that takes, whatever their options say.

## 0.0.14 (2026-12-21)

- With Upgradesanity, an upgrade a figure already owns sends its check only once its item arrived.
- The portal menu can show padlocks on upgrades, hats and levels. This needs a newer GiantsRecomp.

## 0.0.13 (2026-12-21)

- New options: **Hat Cap**, **Upgrade Cap**, **Team Size per Level**, **Upgradesanity**, **Upgrade Progression**
  and **Death Link Send**.
- Chapters are really locked in the game, and `chapter_unlocks` is gone: they are always items.
- Received gold is given at once.
- The game's own pop-ups for hats and charms no longer show for checks.

## 0.0.12 (2026-12-17)

- Collectibles are items. Picking one up only sends its check.
- Starting Skylanders are fully random.

## 0.0.11 (2026-12-17)

- All 41 hat boxes are checks again. `traced_hats` is gone.
