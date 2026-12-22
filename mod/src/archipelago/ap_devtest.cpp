// The test cycle's commands (ap_devtest.h). Lines appended to <user data>\Archipelago\devtest.txt while
// the game runs, each answered in the game's log as "TEST <command>: ...":
//
//   onehit on|off   a hit of the player's Skylander takes all of an enemy's health. The game's own script
//                   "Combat - Hurt Creature" does the hit: only the number it is about to store as the
//                   enemy's health becomes 0, so the enemy's death, the fight's count and its gate run
//                   as in play.
//   finished <n>    the ship believes n story chapters are finished, from its next load on ("off" to stop),
//                   so Flynn offers chapter n + 1. The save isn't told.
//   stores <text>   logs every value the scripts store in a variable whose name has that text ("off" to
//                   stop): for finding out why a script's store isn't seen.
//
// How a player's hit is told (the scripts, read from permanent\global.bld 2026-12-22): Hurt Creature's
// parameter "critical hit" comes in as -1, and only when the hurter is a player's creature it is set to
// that Skylander's critical chance (0 or more). Then "creature info temp.hp" = hp - damage is stored.

#include "archipelago/ap_devtest.h"

#if defined(ARCHIPELAGO_DEVTEST)

#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstring>
#include <fstream>
#include <mutex>
#include <sstream>
#include <string>
#include <string_view>
#include <thread>

#include "host.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/guest_read.h"

namespace giantsrecomp::ap {
namespace {

constexpr std::string_view kTestSlot = "CycleTest";
constexpr uint32_t kIntType = 0x826721D8u;

std::atomic<bool> g_one_hit{false};
std::atomic<int> g_finished{-1};
thread_local bool g_player_hit = false;

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

std::string_view NameAt(const uint8_t* base, uint32_t name) {
  name &= ~1u;
  return GuestHeap(name) ? GuestText(base, name) : std::string_view{};
}

bool Allowed() { return PlayerName() == kTestSlot; }

enum Var : uint8_t { kOther = 1, kCritical, kHealth, kFinished };
std::array<std::atomic<uint64_t>, 8192> g_keys{};
std::array<std::atomic<uint8_t>, 8192> g_vars{};

Var VarOf(const uint8_t* base, uint32_t target) {
  const uint32_t variable = LoadBE<uint32_t>(base + target + 0x1C), info = LoadBE<uint32_t>(base + target + 8);
  const uint64_t key = (uint64_t(target) << 32) | (variable ^ (info << 1 | info >> 31));
  const size_t slot = (target >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return Var(g_vars[slot].load(std::memory_order_relaxed));
  Var var = kOther;
  for (const std::string_view name : {NameAt(base, info), NameAt(base, variable)}) {
    if (name == "critical hit") var = kCritical;
    else if (name == "hp") var = kHealth;
    else if (name == "Levels_Completed") var = kFinished;
  }
  g_vars[slot].store(var, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return var;
}

float Number(const uint8_t* base, uint32_t cell, uint32_t type) {
  const uint32_t raw = LoadBE<uint32_t>(base + cell);
  if (type == LoadBE<uint32_t>(base + kIntType)) return float(int32_t(raw));
  float f;
  std::memcpy(&f, &raw, sizeof f);
  return f;
}

std::mutex g_stores_mutex;
std::string g_stores;
std::atomic<bool> g_stores_on{false};

void LogStore(const uint8_t* base, uint32_t cell, uint32_t target) {
  const std::string_view info = NameAt(base, LoadBE<uint32_t>(base + target + 8)),
                         variable = NameAt(base, LoadBE<uint32_t>(base + target + 0x1C));
  std::lock_guard lock(g_stores_mutex);
  if (info.find(g_stores) == std::string_view::npos && variable.find(g_stores) == std::string_view::npos) return;
  REXLOG_INFO("TEST stored {:08X} in {:08X} \"{}\" / \"{}\", cell {:08X}", LoadBE<uint32_t>(base + cell), target,
              info, variable, cell);
}

void Run(const std::string& line) {
  std::istringstream words(line);
  std::string command, value;
  words >> command >> value;
  if (command.empty()) return;
  if (!Allowed()) {
    REXLOG_WARN("TEST {}: refused, the slot isn't {}", command, kTestSlot);
  } else if (command == "onehit" && (value == "on" || value == "off")) {
    g_one_hit = value == "on";
    REXLOG_INFO("TEST onehit: {}", value);
  } else if (command == "finished" && (value == "off" || (!value.empty() && value.size() < 3 &&
             value.find_first_not_of("0123456789") == std::string::npos))) {
    g_finished = value == "off" ? -1 : std::stoi(value);
    REXLOG_INFO("TEST finished: {}", value);
  } else if (command == "stores" && !value.empty()) {
    std::lock_guard lock(g_stores_mutex);
    g_stores = line.substr(line.find(value));
    g_stores_on = value != "off";
    REXLOG_INFO("TEST stores: {}", g_stores);
  } else {
    REXLOG_WARN("TEST {}: no such command", line);
  }
}

std::filesystem::path g_file;
std::thread g_thread;
std::mutex g_mutex;
std::condition_variable g_wake;
bool g_stop = false;

void Watch() {
  std::error_code ec;
  auto offset = std::filesystem::file_size(g_file, ec);
  if (ec) offset = 0;
  std::unique_lock lock(g_mutex);
  while (!g_wake.wait_for(lock, std::chrono::milliseconds(100), [] { return g_stop; })) {
    const auto size = std::filesystem::file_size(g_file, ec);
    if (ec || size == offset) continue;
    if (size < offset) offset = 0;
    std::ifstream in(g_file, std::ios::binary);
    in.seekg(std::streamoff(offset));
    std::string line;
    while (std::getline(in, line)) {
      if (in.eof()) break;  // no line break yet: the rest of it comes
      offset += line.size() + 1;
      if (!line.empty() && line.back() == '\r') line.pop_back();
      Run(line);
    }
  }
}

}  // namespace

void InstallDevTest(const std::filesystem::path& user_data_root) {
  REXLOG_WARN("TEST BUILD of archipelago.dll: test commands work for the slot \"{}\" only (now: {})", kTestSlot,
              Allowed() ? "on" : "off");
  g_file = user_data_root / "Archipelago" / "devtest.txt";
  g_thread = std::thread(Watch);
}

void StopDevTest() {
  {
    std::lock_guard lock(g_mutex);
    g_stop = true;
  }
  g_wake.notify_all();
  if (g_thread.joinable()) g_thread.join();
}

void DevMacroUsed(uint8_t* base, uint32_t def) {
  if (!g_player_hit || !GuestHeap(def)) return;
  // The next hit: whose it is, is told anew.
  if (NameAt(base, LoadBE<uint32_t>(base + def + 8)) == "Combat - Hurt Creature") g_player_hit = false;
}

void DevValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target) {
  if (!GuestHeap(target) || !GuestHeap(cell)) return;
  if (g_stores_on && Allowed()) LogStore(base, cell, target);
  const Var var = VarOf(base, target);
  if (var == kOther) return;
  if (!Allowed()) return;
  switch (var) {
    case kCritical: {
      const float critical = Number(base, cell, type);
      if (critical == -1.0f) g_player_hit = false;
      else if (critical >= 0.0f) g_player_hit = true;
      return;
    }
    case kHealth: {
      if (!std::exchange(g_player_hit, false) || !g_one_hit) return;
      const float left = Number(base, cell, type);
      if (left <= 0.0f) return;
      StoreBE<uint32_t>(base + cell, 0u);  // 0 as a whole number and as a float
      REXLOG_INFO("TEST onehit: an enemy with {} health left is beaten", left);
      return;
    }
    case kFinished: {
      const int finished = g_finished;
      if (finished < 0) return;
      uint32_t raw = uint32_t(finished);
      if (type != LoadBE<uint32_t>(base + kIntType)) {
        const float f = float(finished);
        std::memcpy(&raw, &f, sizeof raw);
      }
      StoreBE<uint32_t>(base + cell, raw);
      REXLOG_INFO("TEST finished: the ship is told {} chapters", finished);
      return;
    }
    default: return;
  }
}

}  // namespace giantsrecomp::ap

#endif
