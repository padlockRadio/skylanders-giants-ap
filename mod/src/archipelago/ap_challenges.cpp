// Heroic Challenges won and Skystones opponents beaten, as Archipelago checks (0.0.24). Both come from
// the win itself, never from what a figure or the save remembers of an earlier one. Read from the disc's
// level scripts (2026-12-22):
//
// - Every Challenge_Level_NNN runs "Game - Replay Success" once, when the challenge is won. Only its body
//   then looks whether the Skylander has the reward already, so it runs for one that has; losing or
//   quitting never runs it.
// - Every Skystones opponent (CardPirate_Template.ai, the same script in every level) runs "Determine
//   Loot" after each win, a rematch's too, and never after a loss or a quit. The script doesn't pass who
//   was beaten in a way the mod can read, but the opponent's own numbers: the chances of its random reward
//   there, and its chances of playing the best moves in "Card Game - Start Card Game" before the match.
//   With the level they tell every opponent apart but two of Chapter 4's, Chance and Bandit: only Bandit's
//   board starts with a square taken ("Card Game - Add Board Object").
// - An opponent bribed to skip the match counts as beaten for the game, so it does here. No match started
//   then, so where the reward's chances don't tell, it is the first one not beaten yet.
// - "Card Game - Intro Status" runs while the opponent talks before a match: a new meeting.
//
// Reads only.

#include "archipelago/ap_challenges.h"

#include <array>
#include <atomic>
#include <cmath>
#include <cstring>
#include <mutex>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include "host.h"

#include "archipelago/guest_read.h"

#include "archipelago/ap_state.h"

namespace giantsrecomp::ap {
namespace {

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

enum Macro : uint8_t { kNotYet = 0, kOther, kChallengeWon, kCardsWon, kCardsStart, kCardsBlock, kCardsIntro };

std::array<std::atomic<uint64_t>, 4096> g_keys{};
std::array<std::atomic<uint8_t>, 4096> g_kinds{};

Macro KindOf(const uint8_t* base, uint32_t def) {
  const uint32_t name = LoadBE<uint32_t>(base + def + 8);
  const uint64_t key = (uint64_t(def) << 32) | name;
  const size_t slot = (def >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return Macro(g_kinds[slot].load(std::memory_order_relaxed));
  Macro kind = kOther;
  if (GuestHeap(name & ~1u)) {
    const std::string_view text = GuestText(base, name & ~1u);
    kind = text == "Game - Replay Success"           ? kChallengeWon
           : text == "Determine Loot"                ? kCardsWon
           : text == "Card Game - Start Card Game"   ? kCardsStart
           : text == "Card Game - Add Board Object"  ? kCardsBlock
           : text == "Card Game - Intro Status"      ? kCardsIntro
                                                     : kOther;
  }
  g_kinds[slot].store(kind, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return kind;
}

// The numbers read, by their parameters' names. -1: not seen.
enum Number : uint8_t { kCommon = 0, kUncommon, kRare, kBest, kSecond, kNumbers };
struct NumberName {
  Macro macro;
  const char* name;
};
constexpr NumberName kNumberNames[kNumbers] = {
    {kCardsWon, "Common Drop Chance"},   {kCardsWon, "Uncommon Drop Chance"},      {kCardsWon, "Rare Drop Chance"},
    {kCardsStart, "% for best move"},    {kCardsStart, "% for second best move"},
};

// The match being played: what was seen since the opponent spoke.
struct Match {
  std::array<int32_t, kNumbers> numbers{-1, -1, -1, -1, -1};
  int blocks = 0;
  bool started = false;
};
std::mutex g_mutex;
Match g_match;

// The macro whose parameters are being bound on this script thread, and the number whose evaluated value
// comes next.
thread_local Macro g_macro = kOther;
thread_local int g_number = kNumbers;

bool Same(int32_t seen, int32_t known) { return seen < 0 || seen == known; }

void CardsWon() {
  Match match;
  {
    std::lock_guard lock(g_mutex);
    match = std::exchange(g_match, Match{});
  }
  const std::string level = CurrentLevel();
  std::vector<const Opponent*> found;
  for (const Opponent& o : kOpponents) {
    if (std::string_view(level).starts_with(o.level)) found.push_back(&o);
  }
  // Each number narrows them down; one that fits nobody is left aside, as the level still tells most.
  const auto Keep = [&](auto fits) {
    if (found.size() < 2) return;
    std::vector<const Opponent*> left;
    for (const Opponent* o : found) {
      if (fits(*o)) left.push_back(o);
    }
    if (!left.empty()) found = std::move(left);
  };
  const auto& n = match.numbers;
  Keep([&](const Opponent& o) { return Same(n[kCommon], o.common) && Same(n[kUncommon], o.uncommon) && Same(n[kRare], o.rare); });
  Keep([&](const Opponent& o) { return Same(n[kBest], o.best) && Same(n[kSecond], o.second); });
  if (match.started) Keep([&](const Opponent& o) { return (match.blocks > 0) == o.block; });
  REXLOG_INFO("Archipelago: a Skystones opponent beaten in {} (reward {}/{}/{}, moves {}/{}, squares taken {}): {}", level,
              n[kCommon], n[kUncommon], n[kRare], n[kBest], n[kSecond], match.blocks,
              found.empty() ? "unknown" : found.size() == 1 ? found[0]->location : "one of several");
  for (const Opponent* o : found) {
    if (!IsChecked(o->location)) {
      Check(o->location);
      return;
    }
  }
}

void ChallengeWon() {
  const std::string level = CurrentLevel();
  for (const Challenge& c : kChallenges) {
    if (level != c.level) continue;
    REXLOG_INFO("Archipelago: {} won", c.location);
    if (!IsChecked(c.location)) Check(c.location);
    return;
  }
}

void SetNumber(int which, int32_t value) {
  bool won = false;
  {
    std::lock_guard lock(g_mutex);
    auto& n = g_match.numbers;
    n[which] = value;
    won = g_macro == kCardsWon && n[kCommon] >= 0 && n[kUncommon] >= 0 && n[kRare] >= 0;
  }
  if (!won) return;
  g_macro = kOther;
  CardsWon();
}

}  // namespace

void ChallengeMacroUsed(uint8_t* base, uint32_t def) {
  g_number = kNumbers;
  // A win whose numbers didn't all come: with those there are.
  if (g_macro == kCardsWon) CardsWon();
  g_macro = kOther;
  if (!Enabled() || !GuestHeap(def)) return;
  const Macro kind = KindOf(base, def);
  switch (kind) {
    case kChallengeWon: ChallengeWon(); return;
    case kCardsIntro: {
      std::lock_guard lock(g_mutex);
      g_match = Match{};
      return;
    }
    case kCardsBlock: {
      std::lock_guard lock(g_mutex);
      ++g_match.blocks;
      return;
    }
    case kCardsStart: {
      std::lock_guard lock(g_mutex);
      g_match.started = true;
      break;
    }
    case kCardsWon: break;
    default: return;
  }
  g_macro = kind;
}

void ChallengeParameterValue(uint8_t* base, uint32_t param, uint32_t value) {
  g_number = kNumbers;
  if (g_macro == kOther || !GuestHeap(param) || !GuestHeap(value)) return;
  const uint32_t macro = LoadBE<uint32_t>(base + param + 0x38);
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(macro) || !GuestHeap(name) || KindOf(base, macro) != g_macro) return;
  const std::string_view text = GuestText(base, name);
  for (int i = 0; i < kNumbers; ++i) {
    if (kNumberNames[i].macro == g_macro && text == kNumberNames[i].name) g_number = i;
  }
}

void ChallengeValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target, uint32_t target_type) {
  if (g_number == kNumbers) return;  // every other store: one thread-local read
  const int which = std::exchange(g_number, int(kNumbers));
  // A parameter's own value slot is its own type (sub_821C8930 passes it as both).
  if (target != target_type || !type) return;
  const uint32_t bits = LoadBE<uint32_t>(base + cell);
  int32_t number = int32_t(bits);
  if (type != LoadBE<uint32_t>(base + 0x826721D8u)) {  // not the whole number type: a float
    float f = 0.0f;
    std::memcpy(&f, &bits, sizeof(f));
    number = f >= 0.0f && f <= 1000.0f ? int32_t(std::lround(f)) : -1;
  }
  if (number >= 0 && number <= 1000) SetNumber(which, number);
}

}  // namespace giantsrecomp::ap
