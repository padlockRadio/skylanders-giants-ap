// Upgradesanity (0.0.13): Persephone's upgrade shop sells a tier only once its Progressive Upgrade
// items arrived, and each upgrade a figure owns is the check "<character>: Upgrade k" ("Soul Gem
// Upgrade", "Wow Pow").

#pragma once

#include <cstdint>

namespace giantsrecomp::ap {

// From the script value store hook (any variable): the shop's "use cost" / "return cost" of a tier
// that isn't open yet is raised so it can't be bought, and the "upgrade N purchased" flags and
// "purchased" turn into checks.
void UpgradeValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target);

}  // namespace giantsrecomp::ap
