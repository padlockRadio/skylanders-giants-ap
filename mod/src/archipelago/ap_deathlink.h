// Death Link Send: the game's own deaths, from its scripts, for the client (deaths_out.txt).
#pragma once
#include <cstdint>

namespace giantsrecomp::ap {

// A script macro about to run (macro_used): "Minion - Kill Minion" is a Skylander's death.
void DeathMacroUsed(uint8_t* base, uint32_t def);
// A script parameter bound (parameter_bound): "Portal - Restart Chapter Confirm" restarts the chapter;
// after a death with no Skylander placed since that is a game over.
void DeathParameterBound(uint8_t* base, uint32_t param);
// A Skylander was put in play (its "money value" read from the figure): the last death is no longer
// the end of the chapter.
void FigurePlaced();

}  // namespace giantsrecomp::ap
