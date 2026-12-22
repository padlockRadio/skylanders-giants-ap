// Test commands for the automatic test cycle (tools/playtest), only in a DLL built with
// -DARCHIPELAGO_DEVTEST=ON. A released DLL has none of this: the file isn't compiled into it.
//
// Even in a test build every command is refused unless the connected slot is named "CycleTest", so a
// test build put into a real game by mistake can't send a check of a real multiworld.
#pragma once
#if defined(ARCHIPELAGO_DEVTEST)
#include <cstdint>
#include <filesystem>

namespace giantsrecomp::ap {

void InstallDevTest(const std::filesystem::path& user_data_root);
void StopDevTest();
void DevMacroUsed(uint8_t* base, uint32_t def);
void DevValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target);

}  // namespace giantsrecomp::ap
#endif
