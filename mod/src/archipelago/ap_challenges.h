// Heroic Challenges won (Heroicsanity) and Skystones opponents beaten (Stonesanity), from the game's
// own scripts at the moment of the win.
#pragma once
#include <cstdint>

namespace giantsrecomp::ap {

// A script macro about to run (macro_used).
void ChallengeMacroUsed(uint8_t* base, uint32_t def);
// One of its parameters about to be bound (parameter_value), and its evaluated value (script_value_stored).
void ChallengeParameterValue(uint8_t* base, uint32_t param, uint32_t value);
void ChallengeValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target, uint32_t target_type);

}  // namespace giantsrecomp::ap
