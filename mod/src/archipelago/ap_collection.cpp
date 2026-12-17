// Collectibles picked up, from the game's own scripts, as Archipelago checks.
//
// The global scripts keep every collectible through "Save - Collection Get/Set - <kind>", whose
// parameter "collected" is the literal -1 to read and 1 to set (play test 2026-12-07 with
// archipelago_script_trace: a hat box sets "Hat Collectable" with collected = 1 once, at 15:07:23.524,
// then the hat popup opens; every read in menus, portal swaps and the charm polling every 4 s binds -1).
// So the binding of "collected" to a literal of 1 or more is the pickup. Which hat it was isn't read
// yet (its id is a variable): a chapter's pickups of one kind fill its locations in order (Hat 1, 2, ...),
// the next one not yet checked.
//
// Reads only. The parameter's name pointer is read directly (the game binds that parameter now); the
// macro's name is compared once per definition and the answer kept.

#include "archipelago/ap_collection.h"

#include <array>
#include <atomic>
#include <chrono>
#include <cstring>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_set>

#include "host.h"
#include "host.h"
#include "host.h"

#include "archipelago/guest_read.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_state.h"


REXCVAR_DEFINE_BOOL(archipelago_keep_local_rewards, false, "Archipelago",
                    "Testing: collectibles picked up are also granted by the game itself, with its own pop-ups "
                    "(off: they are only checks, and the multiworld gives the items)");

namespace giantsrecomp::ap {
namespace {

enum Kind : uint8_t {
  kUnknown = 0, kNone, kHat, kStoryScroll, kWingedSapphire, kLegendaryTreasure, kLuckOTron, kSoulGem, kArea, kHatWorn
};

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

std::string_view NameAt(const uint8_t* base, uint32_t name) {
  name &= ~1u;
  if (!GuestHeap(name)) return {};
  return GuestText(base, name);  // guest_read.h: page by page, from readable pages only
}

Kind KindOfMacro(std::string_view name) {
  // Areasanity (0.0.12): the elemental zone HUD shown on entering a zone, with the zone's element
  // ("Clear Elemental Zone UI", its specialization for leaving, has a name of its own). Play test
  // 2026-12-17: "Save - Completion Get/Set Level Area Found" counts every named area of a level (its
  // area title pop-ups), not only the elemental zones, so it is no longer used.
  if (name == "MainUI - Show Elemental Zone UI") return kArea;
  // Hat Cap (0.0.12): the hat a Skylander wears when it joins, from its figure ("input hat index").
  if (name == "Minion - Hat - Equip Minion Hat In Startup") return kHatWorn;
  constexpr std::string_view kPrefix = "Save - Collection Get/Set - ";
  if (name.substr(0, kPrefix.size()) != kPrefix) return kNone;
  const std::string_view kind = name.substr(kPrefix.size());
  if (kind.starts_with("Hat Collectable")) return kHat;
  if (kind.starts_with("Story Tablet")) return kStoryScroll;
  if (kind.starts_with("Fairy Token")) return kWingedSapphire;
  if (kind.starts_with("Legendary Treasure")) return kLegendaryTreasure;  // its name ends in a space
  // The Luck-O-Tron wheel (play test 2026-12-07 17:42, Level_213): "collected" 1 when picked up.
  if (kind.starts_with("UpgradeOTron Widget")) return kLuckOTron;
  // The Soul Gem's own set (its check comes from soul_gem_hook.cpp); here only to keep it unsaved.
  if (kind.starts_with("Champion Token")) return kSoulGem;
  return kNone;
}

// SkipMacro: a hat's or Soul Gem's save, armed by its "collected" 1, for the next 50 ms of this thread.
thread_local std::chrono::steady_clock::time_point g_hold_save_until{};
enum Skip : uint8_t { kSkipUnknown = 0, kSkipNever, kSkipSave, kSkipAlways };
std::array<std::atomic<uint64_t>, 4096> g_skip_keys{};
std::array<std::atomic<uint8_t>, 4096> g_skip_kind{};

std::array<std::atomic<uint64_t>, 4096> g_keys{};
std::array<std::atomic<uint8_t>, 4096> g_kinds{};

Kind KindOfDefinition(const uint8_t* base, uint32_t def) {
  const uint32_t name = LoadBE<uint32_t>(base + def + 8);
  const uint64_t key = (uint64_t(def) << 32) | name;
  const size_t slot = (def >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return Kind(g_kinds[slot].load(std::memory_order_relaxed));
  const Kind kind = KindOfMacro(NameAt(base, name));
  g_kinds[slot].store(kind, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return kind;
}

std::string NextOf(const std::string& chapter, const char* label, int most) {
  for (int k = 1; k <= most; ++k) {
    const std::string name = chapter + ": " + label + " " + std::to_string(k);
    if (!LocationId(name)) return {};
    if (!IsChecked(name)) {
      Check(name);
      return name;
    }
  }
  return {};
}

// The id bound to a hat's "hat id" just before its "collected" (the macro's parameters go in that
// order), from the value store hook; this script thread's.
thread_local int32_t g_hat_id = 0;
thread_local bool g_hat_id_known = false;

// A parameter of a collection macro being bound on this thread, for the value store hook
// (CollectionValueStored), which sees its evaluated value right after.
enum Role : uint8_t { kNoRole = 0, kRoleId, kRoleCollected };
struct Pending {
  Kind kind = kUnknown;
  Role role = kNoRole;
};
thread_local Pending g_pending;

void PickedUp(Kind kind) {
  const std::string level = CurrentLevel();
  const Chapter* c = ChapterOfLevel(level);
  if (!c) return;  // the hub or a challenge: no location of this kind there
  const std::string chapter = c->name;
  switch (kind) {
    case kHat: {
      const std::string location = NextOf(chapter, "Hat", 8);
      if (!location.empty() && g_hat_id_known) RememberPickup(level, g_hat_id, location);
      return;
    }
    case kStoryScroll: Check(chapter + ": Story Scroll"); return;
    case kWingedSapphire: Check(chapter + ": Winged Sapphire"); return;
    case kLegendaryTreasure: Check(chapter + ": Legendary Treasure"); return;
    case kLuckOTron: Check(chapter + ": Luck-O-Tron Wheel"); return;
    default: return;
  }
}

// Chests (play tests 2026-12-07, Level_213 and Level_214): opening one sets, in its own script,
// "Chest Spin Amount" and right after it (the same millisecond) "Treasure Sequence State", then
// "Treasure Pitch" and "Treasure Spread"; no collection macro runs. Every chest's state is the same
// variable (the second and third chest of a level set the address the first did), so a chest is
// that pair: a state set within 50 ms of a spin set. One per 2 s at most. The chapter's chests fill
// Chest 1, 2, ... in the order opened.
enum ChestVar : uint8_t { kOther = 1, kState, kSpin };

std::array<std::atomic<uint64_t>, 4096> g_var_keys{};
std::array<std::atomic<uint8_t>, 4096> g_var_kind{};

ChestVar ChestVarOf(const uint8_t* base, uint32_t target) {
  const uint32_t name = LoadBE<uint32_t>(base + target + 0x1C);
  const uint64_t key = (uint64_t(target) << 32) | name;
  const size_t slot = (target >> 2) % g_var_keys.size();
  if (g_var_keys[slot].load(std::memory_order_relaxed) == key) return ChestVar(g_var_kind[slot].load(std::memory_order_relaxed));
  const std::string_view text = NameAt(base, name);
  const ChestVar kind = text == "Treasure Sequence State" ? kState : text == "Chest Spin Amount" ? kSpin : kOther;
  g_var_kind[slot].store(kind, std::memory_order_relaxed);
  g_var_keys[slot].store(key, std::memory_order_relaxed);
  return kind;
}

std::mutex g_chest_mutex;
std::chrono::steady_clock::time_point g_last_spin{}, g_last_chest{};

}  // namespace

void CollectionAssignment(uint8_t* base, uint32_t target) {
  if (!Enabled() || !GuestHeap(target)) return;
  const ChestVar kind = ChestVarOf(base, target);
  if (kind == kOther) return;
  const auto now = std::chrono::steady_clock::now();
  {
    std::lock_guard lock(g_chest_mutex);
    if (kind == kSpin) {
      g_last_spin = now;
      return;
    }
    if (now - g_last_spin > std::chrono::milliseconds(50) || now - g_last_chest < std::chrono::seconds(2)) return;
    g_last_chest = now;
  }
  const Chapter* c = ChapterOfLevel(CurrentLevel());
  if (c) (void)NextOf(c->name, "Chest", 8);
}

void CollectionParameterValue(uint8_t* base, uint32_t param, uint32_t value) {
  g_pending = {};
  if (!Enabled() || !GuestHeap(param) || !GuestHeap(value)) return;
  static constexpr char kCollected[] = "collected";
  static constexpr char kHatId[] = "hat id";
  static constexpr char kElement[] = "element";
  static constexpr char kHatIndex[] = "input hat index";
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(name)) return;
  Role role = kNoRole;
  if (base[name] == 'c' && std::memcmp(base + name, kCollected, sizeof(kCollected)) == 0) role = kRoleCollected;
  if (base[name] == 'h' && std::memcmp(base + name, kHatId, sizeof(kHatId)) == 0) role = kRoleId;
  if (base[name] == 'e' && std::memcmp(base + name, kElement, sizeof(kElement)) == 0) role = kRoleId;
  if (base[name] == 'i' && std::memcmp(base + name, kHatIndex, sizeof(kHatIndex)) == 0) role = kRoleId;
  if (role == kNoRole) return;
  const uint32_t macro = LoadBE<uint32_t>(base + param + 0x38);
  if (!GuestHeap(macro)) return;
  const Kind kind = KindOfDefinition(base, macro);
  if (kind == kNone || kind == kUnknown) return;
  if (role == kRoleId) {
    if (kind == kArea || kind == kHatWorn) {
      g_pending = {kind, role};  // its value, evaluated, comes to CollectionValueStored
      return;
    }
    if (kind != kHat) return;
    g_hat_id_known = false;
    g_pending = {kind, role};
    return;
  }
  g_pending = {kind, role};
  // The value: a literal (a ValueRHSVariant's stack with no items, its literal at +0x20).
  const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
  if (!GuestHeap(stack) || LoadBE<uint32_t>(base + stack + 8) != 0) return;
  const int32_t literal = int32_t(LoadBE<uint32_t>(base + stack + 0x20));
  if (literal < 1) return;
  g_pending = {};  // a pickup: nothing to answer
  // Every collectible is only a check (0.0.12): its save write is left out, so the game's collection
  // fills in only from the items received (CollectionValueStored), not from what was picked up.
  g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(50);
  if (kind != kSoulGem) PickedUp(kind);
}

namespace {

// Areasanity: a chapter's elemental zones fill "Elemental Area 1, 2..." in the order first entered.
// Each zone is known by its element: the first entry of an element in a level is kept with the
// pickups (as id 1000 + element), so entering the same zone again, in this run or a later one, sends
// nothing new.
void ElementalZoneEntered(int32_t element) {
  if (element <= 0) return;
  const std::string level = CurrentLevel();
  const Chapter* c = ChapterOfLevel(level);
  if (!c) return;
  if (!PickupLocation(level, 1000 + element).empty()) return;
  const std::string location = NextOf(c->name, "Elemental Area", 8);
  if (location.empty()) return;
  RememberPickup(level, 1000 + element, location);
  REXLOG_INFO("Archipelago: elemental zone {} entered in {}: \"{}\"", element, level, location);
}

// The hat item a hat location gives ("Time of the Giants: Hat 1" -> "Hat (Time of the Giants #1)").
std::string HatItemOf(const std::string& location) {
  const size_t at = location.rfind(": Hat ");
  if (at == std::string::npos) return {};
  return "Hat (" + location.substr(0, at) + " #" + location.substr(at + 6) + ")";
}

// Whether the hat with this id has arrived: the hat item of a box with this id (kHatIds, from the
// level data; or a box opened in this slot, RememberPickup). The id is the same in every level, so
// the hat menu on the Dread-Yacht asks the same question as the level's own box. Before 0.0.12 it
// was looked up in the current level only, so a hat received was never told to the hub's hat menu.
bool HatIdReceived(int32_t id, std::string* location = nullptr) {
  if (id <= 0) return false;
  for (const HatId& h : kHatIds) {
    if (h.id == id && HasItem(h.item)) {
      if (location) *location = h.item;
      return true;
    }
  }
  for (const std::string& found : PickupLocationsOf(id)) {
    if (HasItem(HatItemOf(found))) {
      if (location) *location = found;
      return true;
    }
  }
  return false;
}

bool HatReceived(std::string& location) {
  if (!g_hat_id_known) return false;
  return HatIdReceived(g_hat_id, &location);
}

// Hat Cap: a Skylander joining with a hat that hasn't arrived joins without it.
bool HatCapOn() { return SlotData("hat_cap") != "0" && !SlotData("hat_cap").empty(); }

}  // namespace

void CollectionValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target, uint32_t target_type) {
  if (g_pending.role == kNoRole) return;  // every other store: one thread-local read
  const Pending pending = g_pending;
  g_pending = {};
  // A parameter's own value slot is its own type (sub_821C8930 passes it as both).
  if (target != target_type || !type) return;
  const uint32_t int_type = LoadBE<uint32_t>(base + 0x826721D8u);
  if (type != int_type) return;
  const int32_t value = int32_t(LoadBE<uint32_t>(base + cell));
  if (pending.kind == kArea) {
    ElementalZoneEntered(value);
    return;
  }
  if (pending.kind == kHatWorn) {
    if (value > 0 && HatCapOn() && !HatIdReceived(value)) {
      StoreBE<uint32_t>(base + cell, 0u);
      REXLOG_INFO("Archipelago: hat {} taken off a joining Skylander (Hat Cap: not received)", value);
    }
    return;
  }
  if (pending.role == kRoleId) {
    g_hat_id = value;
    g_hat_id_known = true;
    return;
  }
  // "collected" -1 asks whether the pickup is collected (whether to show it). A checked one says yes:
  // the value becomes 1, so the macro takes its set path, whose save is left out (SkipMacro), and the
  // script sees "collected".
  if (value != -1 || REXCVAR_GET(archipelago_keep_local_rewards)) return;
  // Before 0.0.12 a checked pickup was answered "collected" here, but the game asks the same question
  // for its collection screens, its hat menu and its accolades (Achievement: Hint Scholar after one
  // Story Scroll, a hat wearable before its item came), and for scrolls, sapphires and the others it
  // binds no id to tell them apart. Now only a hat whose item arrived is answered "collected"; the
  // others keep the game's own answer (a pickup checked already shows again, and sends nothing new).
  if (pending.kind != kHat) return;
  std::string location;
  const bool received = HatReceived(location);
  g_hat_id_known = false;  // an id answers one question: the next hat binds its own
  if (!received) return;
  StoreBE<uint32_t>(base + cell, 1u);
  g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(50);
  static std::mutex told_mutex;
  static std::unordered_set<std::string> told;
  std::lock_guard lock(told_mutex);
  if (told.insert(location).second) {
    REXLOG_INFO("Archipelago: \"{}\": its item arrived, so the game is told the hat is collected", location);
  }
}

bool SkipMacro(uint8_t* base, uint32_t def) {
  if (!Enabled() || REXCVAR_GET(archipelago_keep_local_rewards) || !GuestHeap(def)) return false;
  const uint32_t name = LoadBE<uint32_t>(base + def + 8);
  const uint64_t key = (uint64_t(def) << 32) | name;
  const size_t slot = (def >> 2) % g_skip_keys.size();
  Skip skip;
  if (g_skip_keys[slot].load(std::memory_order_relaxed) == key) {
    skip = Skip(g_skip_kind[slot].load(std::memory_order_relaxed));
  } else {
    const std::string_view text = NameAt(base, name);
    skip = text == "Save - Collection Get/Set Internal"            ? kSkipSave
           : text == "UI - Theatrical Report - Hat - Create"      ? kSkipAlways
           : text == "UI - Theatrical Report - Soul Gem - Create" ? kSkipAlways
                                                                   : kSkipNever;
    g_skip_kind[slot].store(skip, std::memory_order_relaxed);
    g_skip_keys[slot].store(key, std::memory_order_relaxed);
  }
  if (skip == kSkipNever) return false;
  if (skip == kSkipSave) {
    // Only the save right after a hat's or Soul Gem's "collected" 1, on this script thread.
    if (std::chrono::steady_clock::now() > g_hold_save_until) return false;
    g_hold_save_until = {};
  }
  REXLOG_INFO("Archipelago: left out \"{}\" (the multiworld gives this pickup)", NameAt(base, name));
  return true;
}

}  // namespace giantsrecomp::ap
