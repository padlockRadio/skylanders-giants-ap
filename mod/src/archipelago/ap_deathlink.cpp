// Death Link Send, from the game's scripts (play test 2026-12-18 with archipelago_script_trace,
// Level_214, five Skylanders falling one after another, then the chapter restarted):
//
// - Each fall runs "Minion - Kill Minion" (its "minion actor"), then "health pct" 0, "State - Dead"
//   and the portal's "needs a break" prompt. It ran once for each of the five falls and never for an
//   enemy ("State - Dead" and "Data Mining ... / Char Death" also run for enemies and falls off the
//   level, so they aren't used).
// - There is no game-over macro: with every Skylander out of health the portal waits for another one,
//   and the way on is the pause menu's restart, "Portal - Restart Chapter Confirm". That is a game over
//   when a Skylander fell and none was placed since (a placed Skylander stores its "money value"); a
//   restart while one is still standing isn't.
//   The menu calls the restart through a reference, so it is never seen as a macro used, only by its
//   parameters: "just pressed" is bound once, as it runs (0.0.25, found by the automatic play test: before,
//   no restart was ever noticed).
//
// Each death is a line in deaths_out.txt; the client sends those its Death Link Send option names.

#include "archipelago/ap_deathlink.h"

#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstring>
#include <string_view>

#include "host.h"

#include "archipelago/guest_read.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_state.h"

namespace giantsrecomp::ap {
namespace {

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

enum DeathMacro : uint8_t { kNotYet = 0, kOther, kKillMinion, kRestartConfirm };

std::array<std::atomic<uint64_t>, 4096> g_keys{};
std::array<std::atomic<uint8_t>, 4096> g_kinds{};

DeathMacro KindOf(const uint8_t* base, uint32_t def) {
  const uint32_t name = LoadBE<uint32_t>(base + def + 8);
  const uint64_t key = (uint64_t(def) << 32) | name;
  const size_t slot = (def >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return DeathMacro(g_kinds[slot].load(std::memory_order_relaxed));
  DeathMacro kind = kOther;
  if (GuestHeap(name & ~1u)) {
    const std::string_view text = GuestText(base, name & ~1u);
    if (text == "Minion - Kill Minion") kind = kKillMinion;
    else if (text.starts_with("Portal - Restart Chapter Confirm")) kind = kRestartConfirm;
  }
  g_kinds[slot].store(kind, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return kind;
}

// A Skylander fell and none was placed since.
std::atomic<bool> g_down{false};
std::atomic<int64_t> g_last_game_over_ms{0};

int64_t NowMs() {
  using namespace std::chrono;
  return duration_cast<milliseconds>(steady_clock::now().time_since_epoch()).count();
}

void ChapterRestarted() {
  // The chapter starts over with the same level name: the portal menu's "needs a break" marks
  // and teams go (play test 2026-12-18: they stayed after the restart).
  if (const GiantsModHost* host = Host();
      host && host->size >= offsetof(GiantsModHost, portal_level_restarted) + sizeof(host->portal_level_restarted) &&
      host->portal_level_restarted) {
    host->portal_level_restarted();
  }
  if (!g_down.exchange(false, std::memory_order_relaxed)) return;
  const int64_t now = NowMs();
  if (now - g_last_game_over_ms.exchange(now, std::memory_order_relaxed) < 5000) return;
  AppendDeath("game_over");
  REXLOG_INFO("Archipelago: the chapter restarted with every Skylander down (Death Link: game over)");
}

}  // namespace

void DeathMacroUsed(uint8_t* base, uint32_t def) {
  if (!Enabled() || !GuestHeap(def)) return;
  switch (KindOf(base, def)) {
    case kKillMinion:
      g_down.store(true, std::memory_order_relaxed);
      AppendDeath("figure");
      REXLOG_INFO("Archipelago: a Skylander fell (Death Link: figure)");
      return;
    default: return;
  }
}

void DeathParameterBound(uint8_t* base, uint32_t param) {
  if (!Enabled() || !GuestHeap(param)) return;
  static constexpr char kPressed[] = "just pressed";
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(name) || base[name] != 'j' || std::memcmp(base + name, kPressed, sizeof(kPressed)) != 0) return;
  const uint32_t macro = LoadBE<uint32_t>(base + param + 0x38);
  if (GuestHeap(macro) && KindOf(base, macro) == kRestartConfirm) ChapterRestarted();
}

void FigurePlaced() { g_down.store(false, std::memory_order_relaxed); }

}  // namespace giantsrecomp::ap
