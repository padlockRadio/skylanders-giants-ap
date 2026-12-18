// Gold items, live: the Skylander's gold counter found in the game's memory and raised as soon as
// gold arrives (ap_gold.cpp).
#pragma once
#include <cstdint>

namespace giantsrecomp::ap {

// The game read the Skylander's gold ("money value": put in play, the shop).
void NoteMoney(int32_t value);
// A gold award is about to be added (its final amount, after Boosts and the gold cheat).
void NoteGoldAward(double amount);
// Whether the gold is being followed (a Skylander's gold was read): gold awards are wanted then.
bool GoldFollowed();
void StartGold();
void StopGold();

}  // namespace giantsrecomp::ap
