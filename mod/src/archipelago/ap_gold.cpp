// Gold items, live (Dylan 2026-12-18: "added directly to the game counter live").
//
// The game keeps a Skylander's gold in its figure data ("Game - Award Money": val = the player's
// money, val + amount, at most 65000, saved), and no script runs that the mod could hand gold to
// at an arbitrary moment. So the counter is found in memory, the way a cheat finder does:
//
// - The mod knows the gold: "money value" when a Skylander is put in play (and at the shop), and
//   every gold award after it (award_after, the final amount).
// - Once the gold is 20 or more, every copy of that number in guest memory (32-bit and 16-bit
//   big-endian, 16-bit little-endian as in the figure, 32-bit float) is a candidate. Each later
//   change keeps only the candidates that changed with it. A candidate that followed two different
//   amounts, with at most 16 of them left, is the counter. Another Skylander or the shop starts
//   the search over, and only a gold award (never a figure swap) narrows it.
// - Then gold that arrives is written there at once (all the copies, while they agree with each
//   other), and the game saves it to the figure as its own gold. Until the counter is found, gold
//   still goes out with the next gold pickup or Skylander put in play.

#include "archipelago/ap_gold.h"

#include <algorithm>
#include <cmath>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstring>
#include <mutex>
#include <thread>
#include <vector>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif

#include "host.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_state.h"

namespace giantsrecomp::ap {
namespace {

using Clock = std::chrono::steady_clock;

enum Enc : uint8_t { kU32BE = 0, kU16BE, kU16LE, kF32BE };

struct Candidate {
  uint32_t addr;
  Enc enc;
};

constexpr int32_t kMaxGold = 65000;
constexpr int32_t kScanFrom = 20;  // smaller amounts are everywhere
constexpr size_t kMaxCandidates = 4'000'000;
constexpr size_t kMaxCounter = 16;

// What the game tells (any thread, briefly locked): the gold read anew, and awards since.
std::mutex g_in_mutex;
bool g_in_set = false;
int32_t g_in_value = 0;
double g_in_add = 0.0;
bool g_in_dirty = false;
Clock::time_point g_due{};  // when the game has written it

std::mutex g_stop_mutex;
std::condition_variable g_cv;
bool g_stop = false;
std::thread g_thread;

// The finder's own (its thread only).
int32_t g_money = -1;  // the gold as the mod knows it, -1 unknown
bool g_dirty = false;  // changed since the candidates were last checked
std::vector<Candidate> g_candidates;
int g_followed = 0;  // how many different amounts the candidates followed
int32_t g_last_checked = -1;
bool g_told_found = false;

// Copies guest memory that may be freed under the reader: false instead of a crash.
bool SafeCopy(void* to, const void* from, size_t n) {
#ifdef _MSC_VER
  __try {
    std::memcpy(to, from, n);
    return true;
  } __except (EXCEPTION_EXECUTE_HANDLER) {
    return false;
  }
#else
  std::memcpy(to, from, n);
  return true;
#endif
}

int32_t Read(const uint8_t* base, const Candidate& c) {
  uint8_t p[4];
  if (!SafeCopy(p, base + c.addr, 4)) return -1;
  switch (c.enc) {
    case kU32BE: return int32_t(LoadBE<uint32_t>(p));
    case kU16BE: return int32_t(LoadBE<uint16_t>(p));
    case kU16LE: return int32_t(uint16_t(p[0] | p[1] << 8));
    case kF32BE: {
      const uint32_t bits = LoadBE<uint32_t>(p);
      float f;
      std::memcpy(&f, &bits, sizeof f);
      if (!(f >= 0.f && f <= 70000.f) || f != float(int32_t(f))) return -1;
      return int32_t(f);
    }
  }
  return -1;
}

void Write(uint8_t* base, const Candidate& c, int32_t value) {
  uint8_t p[4];
  size_t n = 4;
  switch (c.enc) {
    case kU32BE: StoreBE<uint32_t>(p, uint32_t(value)); break;
    case kU16BE: StoreBE<uint16_t>(p, uint16_t(value)); n = 2; break;
    case kU16LE:
      p[0] = uint8_t(value);
      p[1] = uint8_t(value >> 8);
      n = 2;
      break;
    case kF32BE: {
      const float f = float(value);
      uint32_t bits;
      std::memcpy(&bits, &f, sizeof bits);
      StoreBE<uint32_t>(p, bits);
      break;
    }
  }
  SafeCopy(base + c.addr, p, n);
}

// Calls `fn(from, to)` for each readable range of guest memory in [0x40000000, 0xC0000000).
template <class Fn>
void ForEachReadable(const uint8_t* base, Fn fn) {
  constexpr uint64_t kFrom = 0x40000000ull, kTo = 0xC0000000ull;
#ifdef _WIN32
  uint64_t at = kFrom;
  while (at < kTo) {
    MEMORY_BASIC_INFORMATION info{};
    if (!VirtualQuery(base + at, &info, sizeof info)) break;
    const uint64_t start = uint64_t(static_cast<const uint8_t*>(info.BaseAddress) - base);
    const uint64_t end = std::min<uint64_t>(start + info.RegionSize, kTo);
    const DWORD readable = PAGE_READONLY | PAGE_READWRITE | PAGE_WRITECOPY | PAGE_EXECUTE_READ |
                           PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY;
    if (info.State == MEM_COMMIT && (info.Protect & readable) && !(info.Protect & (PAGE_GUARD | PAGE_NOACCESS))) {
      fn(uint32_t(std::max(start, at)), uint32_t(end));
    }
    if (end <= at) break;
    at = end;
  }
#else
  (void)base;
  const GiantsModHost* host = Host();
  if (!host || !host->guest_page_readable) return;
  for (uint64_t at = kFrom; at < kTo; at += 0x1000) {
    if (host->guest_page_readable(uint32_t(at))) fn(uint32_t(at), uint32_t(at + 0x1000));
  }
#endif
}

std::vector<Candidate> Scan(const uint8_t* base, int32_t value) {
  std::vector<Candidate> out;
  float f = float(value);
  uint32_t fbits;
  std::memcpy(&fbits, &f, sizeof fbits);
  const uint16_t v16 = uint16_t(value);
  bool full = false;
  static std::vector<uint8_t> chunk(0x10000 + 4);
  ForEachReadable(base, [&](uint32_t from, uint32_t to) {
    for (uint64_t at = from; at < to && !full; at += 0x10000) {
      const uint32_t size = uint32_t(std::min<uint64_t>(0x10000, to - at));
      if (size < 4 || !SafeCopy(chunk.data(), base + at, size)) continue;
      const uint8_t* c = chunk.data();
      for (uint32_t i = 0; i + 4 <= size; i += 2) {
        const uint32_t a = uint32_t(at) + i;
        const uint8_t* p = c + i;
        if ((a & 3) == 0) {
          const uint32_t w = LoadBE<uint32_t>(p);
          if (w == uint32_t(value)) out.push_back({a, kU32BE});
          else if (w == fbits) out.push_back({a, kF32BE});
        }
        // The low half of a 32-bit match isn't a second place.
        if (LoadBE<uint16_t>(p) == v16 && !((a & 3) && i >= 2 && LoadBE<uint32_t>(p - 2) == uint32_t(value))) {
          out.push_back({a, kU16BE});
        }
        if (uint16_t(p[0] | p[1] << 8) == v16) out.push_back({a, kU16LE});
      }
      if (out.size() > kMaxCandidates) full = true;
    }
  });
  if (full) out.clear();
  return out;
}

const char* EncName(Enc e) {
  switch (e) {
    case kU32BE: return "32-bit";
    case kU16BE: return "16-bit";
    case kU16LE: return "16-bit little-endian";
    default: return "float";
  }
}

// Takes what the game told, once it has had time to write it.
void TakeInput() {
  std::lock_guard lock(g_in_mutex);
  if (!g_in_dirty || Clock::now() < g_due) return;
  if (g_in_set) {
    // The gold read anew (another Skylander, the shop): its counter may be elsewhere, so the search
    // starts over (play test 2026-12-18: a Skylander with 0 gold kept nine places that held 0, and
    // 500 gold went there). Only a gold award's change narrows the search.
    g_money = g_in_value;
    g_candidates.clear();
    g_followed = 0;
    g_told_found = false;
    g_last_checked = -1;
  }
  if (g_money >= 0 && g_in_add > 0.0) g_money = int32_t(std::min<double>(kMaxGold, g_money + std::floor(g_in_add)));
  g_in_set = false;
  g_in_add = 0.0;
  g_in_dirty = false;
  g_dirty = true;
}

// One step of the finder and the live payout (its thread).
void Step(uint8_t* base) {
  TakeInput();
  if (g_dirty && g_money >= 0) {
    g_dirty = false;
    if (g_candidates.empty()) {
      if (g_money >= kScanFrom) {
        g_candidates = Scan(base, g_money);
        g_followed = g_candidates.empty() ? 0 : 1;
        g_last_checked = g_money;
        REXLOG_INFO("Archipelago: gold counter search: {} places hold {}", g_candidates.size(), g_money);
      }
    } else if (g_money != g_last_checked && g_money >= kScanFrom) {
      std::erase_if(g_candidates, [&](const Candidate& c) { return Read(base, c) != g_money; });
      g_followed = g_candidates.empty() ? 0 : g_followed + 1;
      g_last_checked = g_money;
      REXLOG_INFO("Archipelago: gold counter search: {} places followed the gold to {}", g_candidates.size(), g_money);
    }
  }
  if (g_followed < 2 || g_candidates.empty() || g_candidates.size() > kMaxCounter) return;
  // The counter. Its copies agree, or the ones that don't are dropped.
  int32_t value = Read(base, g_candidates.front());
  const bool agree = std::all_of(g_candidates.begin(), g_candidates.end(), [&](const Candidate& c) { return Read(base, c) == value; });
  if (!agree) {
    if (g_money >= 0) std::erase_if(g_candidates, [&](const Candidate& c) { return Read(base, c) != g_money; });
    if (g_candidates.empty()) g_followed = 0;
    return;
  }
  if (value < 0 || value > kMaxGold) return;
  if (!g_told_found) {
    g_told_found = true;
    for (const Candidate& c : g_candidates) {
      REXLOG_INFO("Archipelago: gold counter at {:08X} ({}), {} gold", c.addr, EncName(c.enc), value);
    }
  }
  g_money = value;  // the shop and other spending change it without telling the mod
  g_last_checked = value;
  if (value >= kMaxGold || GoldWaiting() <= 0) return;
  const int64_t gold = TakeGold("the gold counter, live");
  if (gold <= 0) return;
  const int32_t now = int32_t(std::min<int64_t>(kMaxGold, value + gold));
  for (const Candidate& c : g_candidates) Write(base, c, now);
  g_money = now;
  g_last_checked = now;
}

void Run() {
  while (true) {
    {
      std::unique_lock lock(g_stop_mutex);
      g_cv.wait_for(lock, std::chrono::milliseconds(250), [] { return g_stop; });
      if (g_stop) return;
    }
    if (uint8_t* base = GuestBase()) Step(base);
  }
}

}  // namespace

std::atomic<bool> g_followed_any{false};

bool GoldFollowed() { return g_followed_any.load(std::memory_order_relaxed); }

void NoteMoney(int32_t value) {
  if (value < 0 || value > kMaxGold) return;
  g_followed_any.store(true, std::memory_order_relaxed);
  std::lock_guard lock(g_in_mutex);
  g_in_set = true;
  g_in_value = value;
  g_in_add = 0.0;
  g_in_dirty = true;
  g_due = Clock::now() + std::chrono::milliseconds(500);
}

void NoteGoldAward(double amount) {
  if (!(amount > 0.0)) return;
  std::lock_guard lock(g_in_mutex);
  g_in_add += amount;
  g_in_dirty = true;
  g_due = Clock::now() + std::chrono::milliseconds(1500);
}

void StartGold() {
  if (!Enabled() || g_thread.joinable()) return;
  g_thread = std::thread(Run);
}

void StopGold() {
  {
    std::lock_guard lock(g_stop_mutex);
    g_stop = true;
  }
  g_cv.notify_all();
  if (g_thread.joinable()) g_thread.join();
}

}  // namespace giantsrecomp::ap
