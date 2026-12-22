// The hub's scripts (Level_Hub_2_Stage_1..4, read from the game's files 2026-12-21):
//
//   - on load, "Levels_Completed" (a ValueInfo) is set to the number of story chapters finished;
//   - Flynn's cutscenes add "Cutscene - Add Scene - Dialogue Yes/No" with the question
//     "Flynn_YES/NO_string" and end in "Cutscene Sequence - Change Level", loading the chapter after
//     the last one finished: 2 finished loads Level_201 (Chapter 3), 3 Level_205, and so on;
//   - the question's screen sets the global "Dialogue Last YesNo Accepted" to 0 when it opens (test cycle
//     2026-12-22: taken for a "no", it ended the wait and Flynn left every time);
//   - yes sets that global to 1 (no: to 0) and right after it the dialogue's
//     own "dialogue accepted" to 1, then "CS Dialogue Yes/No - Complete" copies that into another variable
//     of the same name, which the cutscene branches on: 0 plays Flynn's "no" and stays in the hub.
//
// Every dialogue has a "dialogue accepted" and other talks store theirs in between, so only the two stores
// after a yes to Flynn's question count: the dialogue's own, then the copy. In the running game these are
// members of cloned structures, their name at +8 (play test 2026-12-22: only +0x1C was looked at, so the
// answer was never seen and Flynn left for Rumbletown).
//
// The copy is the one changed. The dialogue's own stays as the player answered it, since the dialogue
// waits for it to close.

#include "archipelago/ap_chapters.h"

#include <array>
#include <atomic>
#include <cmath>
#include <cstring>
#include <mutex>
#include <string>
#include <string_view>

#include "host.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_state.h"
#include "archipelago/guest_read.h"

namespace giantsrecomp::ap {
namespace {

constexpr const char* kUnlock = "Progressive Chapter Unlock";

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

std::string_view NameAt(const uint8_t* base, uint32_t name) {
  name &= ~1u;
  return GuestHeap(name) ? GuestText(base, name) : std::string_view{};
}

// Flynn's question on screen, or being built; and the chapters finished.
std::mutex g_mutex;
enum Question : uint8_t { kNone, kAsked, kYes };
Question g_question = kNone;
uint32_t g_dialogue = 0;  // the dialogue's own "dialogue accepted", once stored after the yes
std::atomic<int> g_finished{-1};

enum Var : uint8_t { kOther = 1, kAccepted, kAnswer, kFinished };
std::array<std::atomic<uint64_t>, 4096> g_keys{};
std::array<std::atomic<uint8_t>, 4096> g_vars{};

Var VarOf(const uint8_t* base, uint32_t target) {
  // A script variable has its name at +0x1C (its +8 is the kind of object), a ValueInfo and a structure's
  // member at +8 (their +0x1C is no name).
  const uint32_t variable = LoadBE<uint32_t>(base + target + 0x1C), info = LoadBE<uint32_t>(base + target + 8);
  const uint64_t key = (uint64_t(target) << 32) | (variable ^ (info << 1 | info >> 31));
  const size_t slot = (target >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return Var(g_vars[slot].load(std::memory_order_relaxed));
  const std::string_view name = NameAt(base, info);
  const Var var = name == "dialogue accepted" || NameAt(base, variable) == "dialogue accepted" ? kAccepted
                  : name == "Dialogue Last YesNo Accepted"                                    ? kAnswer
                  : name == "Levels_Completed"                                                ? kFinished
                                                                                              : kOther;
  g_vars[slot].store(var, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return var;
}

// A small count, stored as a whole number or a float.
int CountOf(uint32_t raw) {
  if (raw <= 64) return int(raw);
  float f;
  std::memcpy(&f, &raw, sizeof f);
  return f >= 0.0f && f <= 64.0f ? int(std::lround(f)) : -1;
}

// How many unlocks `c` needs: its number less slot_data's chapter_unlocks, the chapters the seed's logic
// has open from the start (2; 1 in seeds from before 0.0.21). -1: this slot has no chapter locks.
int UnlocksNeeded(const Chapter& c) {
  const std::string open = SlotData("chapter_unlocks");
  return open == "2" ? c.number - 2 : open == "1" ? c.number - 1 : -1;
}

// The story chapter after `finished` of them when it is locked, else null.
const Chapter* LockedChapter(int finished) {
  if (finished < 2) return nullptr;  // Chapter 2 follows Chapter 1 without Flynn
  for (const Chapter& c : kChapters) {
    if (c.number != finished + 1) continue;
    if (ItemCount(kUnlock) >= UnlocksNeeded(c)) return nullptr;
    if (HasItem(std::string("Chapter Unlock: ") + c.name)) return nullptr;  // a slot from before 0.0.12
    return &c;
  }
  return nullptr;
}

void Tell(const Chapter& c) {
  const int need = UnlocksNeeded(c) - ItemCount(kUnlock);
  REXLOG_INFO("Archipelago: Chapter {} ({}) is locked: {} more {} needed; Flynn stays", c.number, c.name, need, kUnlock);
  const GiantsModHost* host = Host();
  if (!host || !host->show_banner) return;
  const std::string lead = std::string(c.name) + " is locked";
  const std::string rest = ": needs " + (need == 1 ? std::string("a ") + kUnlock : std::to_string(need) + " more " + kUnlock + "s");
  const GiantsModTextPart parts[] = {{lead.c_str(), 0xFF28D6FFu}, {rest.c_str(), 0xFFFFFFFFu}};
  host->show_banner(parts, 2);
}

}  // namespace

void ChapterParameterBound(uint8_t* base, uint32_t param) {
  if (!Enabled() || !GuestHeap(param)) return;
  static constexpr char kQuestion[] = "yes/no question string";
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(name) || base[name] != 'y' || std::memcmp(base + name, kQuestion, sizeof(kQuestion)) != 0) return;
  // The question is a reference: its stack's first item is the ScriptReference "Flynn_YES/NO_string".
  bool flynn = false;
  const uint32_t stack = LoadBE<uint32_t>(base + param + 0x30);
  if (GuestHeap(stack) && LoadBE<uint32_t>(base + stack + 8) != 0) {
    const uint32_t items = LoadBE<uint32_t>(base + stack + 0x14);
    const uint32_t item = GuestHeap(items) ? LoadBE<uint32_t>(base + items) : 0;
    flynn = GuestHeap(item) && NameAt(base, LoadBE<uint32_t>(base + item + 8)) == "Flynn_YES/NO_string";
  }
  std::lock_guard lock(g_mutex);
  g_question = flynn ? kAsked : kNone;
  g_dialogue = 0;
  if (flynn) REXLOG_INFO("Archipelago: Flynn asks, {} story chapters finished", g_finished.load());
}

void ChapterValueStored(uint8_t* base, uint32_t cell, uint32_t target) {
  if (!Enabled() || !GuestHeap(target) || !GuestHeap(cell)) return;
  const Var var = VarOf(base, target);
  if (var == kOther) return;
  const uint32_t raw = LoadBE<uint32_t>(base + cell);
  if (var == kFinished) {
    const int finished = CountOf(raw);
    if (g_finished.exchange(finished) != finished) REXLOG_INFO("Archipelago: {} story chapters finished in this save", finished);
    return;
  }
  {
    std::lock_guard lock(g_mutex);
    if (g_question == kNone) return;
    if (var == kAnswer) {
      // 0 also comes when the question is put on screen, before the answer: it stays asked. The next
      // question of anyone's ends it (ChapterParameterBound).
      g_question = raw ? kYes : kAsked;
      g_dialogue = 0;
      return;
    }
    if (g_question != kYes || raw == 0) return;
    if (!g_dialogue) g_dialogue = target;
    if (target == g_dialogue) return;
    g_question = kNone;  // the copy: this question is answered
  }
  if (const Chapter* c = LockedChapter(g_finished.load())) {
    StoreBE<uint32_t>(base + cell, 0u);
    Tell(*c);
  } else {
    REXLOG_INFO("Archipelago: yes to Flynn: the next chapter is open");
  }
}

}  // namespace giantsrecomp::ap
