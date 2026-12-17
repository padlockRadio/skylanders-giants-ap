// Reading guest memory the scripts' objects point at, beside the game's own code: a pointer field of
// an object that isn't what it seems can hold any value, and reading an unmapped page crashed the
// game at its title (2026-12-07, a guest read of 0x480003BE in strnlen). So each page is asked of
// the guest's page table first, one page at a time: the region query used before scanned the whole
// region under the heap's lock on every script assignment, which made the game stutter for seconds
// (playtest 2026-12-07: 45-50 FPS, the game thread stuck 2-6 s inside script calls).
//
// The guest page table keeps a freed (decommitted) page's protection flags, so it still reads as
// readable there while no host memory is behind it any more (a crash in the AP trace, 2026-12). The
// host's own view of the page says whether it is committed: one VirtualQuery, no heap lock.

#pragma once

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string_view>

#include "host.h"

#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace giantsrecomp::ap {

// Checked a page at a time; 4 KB is the smallest page the guest's heaps use.
inline constexpr uint32_t kGuestPage = 4096;

// Whether the page holding `address` is mapped, readable and backed by host memory.
inline bool GuestPageReadable(uint32_t address) {
  if (address < 0x40000000u || address >= 0xC0000000u) return false;
  const GiantsModHost* host = Host();
  if (!host || !host->guest_page_readable || !host->guest_page_readable(address)) return false;
#if defined(_WIN32)
  const uint8_t* base = GuestBase();
  if (!base) return false;
  MEMORY_BASIC_INFORMATION info{};
  if (VirtualQuery(base + address, &info, sizeof(info)) != sizeof(info)) return false;
  if (info.State != MEM_COMMIT || (info.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return false;
#endif
  return true;
}

// The NUL-terminated text at `address`, at most `max` bytes, read only from readable pages; empty
// when the first page isn't.
inline std::string_view GuestText(const uint8_t* base, uint32_t address, size_t max = 120) {
  if (!GuestPageReadable(address)) return {};
  const auto* text = reinterpret_cast<const char*>(base + address);
  size_t length = 0;
  uint32_t at = address;
  while (length < max) {
    const uint32_t page_end = (at / kGuestPage + 1) * kGuestPage;
    const size_t room = std::min<size_t>(max - length, page_end - at);
    const size_t n = strnlen(text + length, room);
    length += n;
    if (n < room || length >= max) break;  // the end, or the most asked for
    at = page_end;
    if (!GuestPageReadable(at)) break;  // the text runs into a page that isn't there
  }
  return std::string_view(text, length);
}

}  // namespace giantsrecomp::ap
