// Chapter locks: Chapter k (k > 2) opens with k - 2 Progressive Chapter Unlocks (k - 1 in seeds from
// before APWorld 0.0.21; slot_data's chapter_unlocks is the number taken off). Flynn, on the
// Dread-Yacht, is the only way to a chapter not played yet (the Level Select lists finished ones);
// when his next chapter is locked, a "yes" to "Ready to go?" reaches the scripts as a "no".
//
// Chapter 2 isn't locked: the end of Chapter 1 goes straight into it, without a question.

#pragma once

#include <cstdint>

namespace giantsrecomp::ap {

// A macro parameter being bound: the question of a yes/no dialogue.
void ChapterParameterBound(uint8_t* base, uint32_t param);

// A script value about to be stored: the chapters finished, and the answer to Flynn.
void ChapterValueStored(uint8_t* base, uint32_t cell, uint32_t target);

}  // namespace giantsrecomp::ap
