// The level cap (ap_level_cap.h).

#include "archipelago/ap_level_cap.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <mutex>
#include <optional>
#include <unordered_map>

#include "host.h"

#include "archipelago/ap_bridge.h"

namespace giantsrecomp::ap {
namespace {

// Total XP each level starts at (skylanders-portal figure_stats.cpp kLevelXpTable, levels 1 to 16):
// level L's last XP is kLevelStart[L] - 1.
constexpr std::array<uint32_t, 16> kLevelStart = {0,     1000,  2200,  3800,  6000,  9000,  13000, 18200,
                                                  24800, 33000, 42700, 53900, 66600, 80800, 96500, 113700};

struct Seen {
  uint32_t xp = 0;       // on the figure, as the game wrote it last
  double given = 0.0;    // awarded since
};

std::mutex g_mutex;
std::unordered_map<uint32_t, Seen> g_seen;  // by the figure's UID

// The most XP a figure may have at the cap, or 0 without a cap.
uint32_t TopXp() {
  const int cap = LevelCap();
  return cap <= 0 || cap >= int(kLevelStart.size()) ? 0 : kLevelStart[cap] - 1;
}

// The figure on the portal with the most XP (`highest_xp`), or null. With g_mutex held.
Seen* Highest(double& highest_xp) {
  if (!Host() || !Host()->portal_figure_xp) return nullptr;
  Seen* highest = nullptr;
  highest_xp = -1.0;
  for (int slot = 0; slot < 16; ++slot) {
    uint32_t uid = 0, figure_xp = 0;
    if (!Host()->portal_figure_xp(slot, &uid, &figure_xp)) continue;
    Seen& seen = g_seen[uid];
    if (seen.xp != figure_xp) seen = {figure_xp, 0.0};  // the game wrote it: what it holds now
    const double xp = double(seen.xp) + seen.given;
    if (xp > highest_xp) {
      highest_xp = xp;
      highest = &seen;
    }
  }
  return highest;
}

}  // namespace

uint32_t CapXpRead(uint32_t xp) {
  const uint32_t top = TopXp();
  return top ? std::min(xp, top) : xp;
}

bool AtLevelCap() {
  const uint32_t top = TopXp();
  if (!top) return false;
  std::lock_guard lock(g_mutex);
  double highest_xp = 0.0;
  return Highest(highest_xp) && highest_xp >= double(top);
}

double CapXpAward(double award) {
  const uint32_t top = TopXp();
  if (!top || !(award > 0.0)) return award;
  std::lock_guard lock(g_mutex);
  double highest_xp = 0.0;
  Seen* highest = Highest(highest_xp);
  if (!highest) return award;
  const double allowed = std::clamp(double(top) - highest_xp, 0.0, award);
  highest->given += allowed;
  if (allowed < award) {
    static int logged = 0;
    if (logged++ < 5) {
      REXLOG_INFO("Archipelago: level cap {}: an XP award of {} cut to {}", LevelCap(), award, allowed);
    }
  }
  return allowed;
}

}  // namespace giantsrecomp::ap
