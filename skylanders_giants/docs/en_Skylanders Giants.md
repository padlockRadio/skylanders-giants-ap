# Skylanders Giants

## Where is the options page?

The Options Creator in the Archipelago Launcher has every option, grouped as Figures, Progression,
Sanities and Figure Data. What each one does, and which ones the game supports yet, is in the
[setup guide](/tutorial/Skylanders%20Giants/setup/en#options).

## What does randomization do to this game?

You play Skylanders Giants (Xbox 360) on PC through GiantsRecomp, a native Windows port, with
Archipelago support added. Every figure is locked until you receive it: Skylanders, Giants and,
with the All Compatible pool, Spyro's Adventure figures, magic items and adventure packs. You start
with one Giant and two Skylanders; the rest are spread over the multiworld. A locked figure can't
be put on in the portal menu, and a locked real toy put on a USB portal is kept out of the game.

With Chapter Unlocks (on by default), Chapters 2-16 are items too, so you go where the multiworld
lets you. The game doesn't block chapters yet: it's up to you to play only the ones you have.

With Variants, variants that look or play differently in the game (LightCore, Legendary, alternate
models such as Granite Crusher) are items of their own, separate from their base form. Paint-only
variants (metallic, flocked, glow-in-the-dark and other chase paints) look like their base figure in
the game, so they are never items: they count as their base figure.

## What is the goal?

One of:

- **Kaos** (default): finish Chapter 16, Bringing Order to Chaos!. In logic once you have the
  chapter and enough different Skylanders (an option, 12 by default).
- **Legendary Treasures**: receive a set number of Legendary Treasure items (12 by default).

The client sends the goal by itself.

## Which locations are checks?

Always, in each of the 16 story chapters (and the four Spyro's Adventure adventure packs with the
All Compatible pool):

- finishing the chapter
- its Soul Gem, Legendary Treasure, Story Scroll and Winged Sapphire, where it has them
- its hats
- the Luck-O-Tron wheel (story chapters only)

As options:

- **Chestsanity:** every treasure chest
- **Achievementsanity:** the game's 45 achievements (the ones that take skill, luck or a long grind
  only ever hold filler)
- **Heroicsanity, Arenasanity, Stonesanity, Upgradesanity:** Heroic Challenges, Brock's Arena
  challenges, Skystones players and upgrades bought from Persephone. These exist in the APWorld but
  the game doesn't send them yet, so keep them off for now.

Confirmed in play so far: chapter completions, Soul Gems, Legendary Treasures, Story Scrolls,
Winged Sapphires, hats and achievements. Chests and Luck-O-Tron wheels are built but not yet
confirmed.

A hat or Soul Gem you pick up is only a check: the game doesn't give it to you. A pickup whose check
was already sent is meant not to appear again when you replay the chapter (built, not yet confirmed
in play).

## Which items can be in other worlds?

- Figures (Skylanders, Giants, magic items, adventure packs, sidekicks)
- Chapter Unlocks
- Level Cap Increases (with Level Cap)
- Legendary Treasures and hats
- Progressive Upgrades (with Upgradesanity)
- Filler: gold, XP, and Gold and XP Boosts (1% more gold and XP each)

In the game today, figures unlock, gold and XP are added to your next gold pickup or XP award, Level
Cap Increases raise the cap and Boosts raise gold and XP. Hats, Legendary Treasures, Chapter Unlocks
and Progressive Upgrades arrive and pop up but don't change anything in the game yet.

## What does another world's item look like in Skylanders Giants?

Items have no models of their own. Pickups look as they always do; when you take one, a banner at the
top of the screen, in the style of the game's hint banners, says what it held and for whom. For hats
and Soul Gems it replaces the game's own pop-up. Items you receive pop up the same way.

## How does logic work?

- Elemental zones need a Skylander of that element.
- Feats of Strength need a Giant.
- Until each pickup's area is mapped, every pickup beyond a chapter's main path needs all of that
  chapter's elemental zones and a Giant.
- With Level Cap, later chapters need enough Level Cap Increases (one more every three chapters).
- Adventure pack chapters need their adventure pack figure.

## Figure data

Figures in the portal menu keep their progress in files in `Documents\Skylanders\Figures`. Real
toys on a USB portal are saved to as on the console, and the game backs each one up the first time
it saves over it. The Sandboxed Figures option, a separate copy of every figure for each seed, isn't
in the game yet.
