// Persephone's upgrade shop sells a tier only once its Progressive Upgrade items arrived (every seed from
// 0.0.22 on; before, with Upgradesanity). With Upgradesanity each upgrade a figure owns is the check "<character>: Upgrade k" ("Soul Gem
// Upgrade", "Wow Pow").

#pragma once

#include <cstdint>

namespace giantsrecomp::ap {

// From the script value store hook (any variable): the shop's "use cost" / "return cost" of a tier
// that isn't open yet is raised so it can't be bought, and the "upgrade N purchased" flags and
// "purchased" turn into checks.
void UpgradeValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target);

// For the portal menu's padlocks: whether the Upgrade Cap turns this tier (1-7, 8 the Soul Gem
// upgrade, 9 Wow Pow) of a figure off now.
bool UpgradeLocked(uint16_t toy, uint16_t variant, int tier);

}  // namespace giantsrecomp::ap
