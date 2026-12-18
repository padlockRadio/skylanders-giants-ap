// Death Link Send: the game's own deaths, from its scripts, for the client (deaths_out.txt).
#pragma once
#include <cstdint>

namespace giantsrecomp::ap {

// A script macro about to run (macro_used): "Minion - Kill Minion" is a Skylander's death,
// "Portal - Restart Chapter Confirm" after a death with no Skylander placed since is a game over.
void DeathMacroUsed(uint8_t* base, uint32_t def);
// A Skylander was put in play (its "money value" read from the figure): the last death is no longer
// the end of the chapter.
void FigurePlaced();

}  // namespace giantsrecomp::ap
