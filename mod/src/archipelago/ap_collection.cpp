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
#include <iterator>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_set>
#include <utility>

#include "host.h"
#include "host.h"
#include "host.h"

#include "archipelago/guest_read.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_level_cap.h"
#include "archipelago/ap_state.h"


REXCVAR_DEFINE_BOOL(archipelago_keep_local_rewards, false, "Archipelago",
                    "Testing: collectibles picked up are also granted by the game itself, with its own pop-ups "
                    "(off: they are only checks, and the multiworld gives the items)");

namespace giantsrecomp::ap {
namespace {

enum Kind : uint8_t {
  kUnknown = 0, kNone, kHat, kStoryScroll, kWingedSapphire, kLegendaryTreasure, kLuckOTron, kSoulGem
};

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

std::string_view NameAt(const uint8_t* base, uint32_t name) {
  name &= ~1u;
  if (!GuestHeap(name)) return {};
  return GuestText(base, name);  // guest_read.h: page by page, from readable pages only
}

Kind KindOfMacro(std::string_view name) {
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

const char* KindName(Kind kind) {
  switch (kind) {
    case kHat: return "hat box";
    case kStoryScroll: return "Story Scroll";
    case kWingedSapphire: return "Winged Sapphire";
    case kLegendaryTreasure: return "Legendary Treasure";
    case kLuckOTron: return "Luck-O-Tron Wheel";
    case kSoulGem: return "Soul Gem";
    default: return "pickup";
  }
}

// SkipMacro: a hat's or Soul Gem's save, armed by its "collected" 1, for the next 50 ms of this thread.
thread_local std::chrono::steady_clock::time_point g_hold_save_until{};
enum Skip : uint8_t { kSkipUnknown = 0, kSkipNever, kSkipSave, kSkipAlways, kSkipHatReport, kSkipCharmReport, kSkipXpAward };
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
// Whether that id is the hat shop's: its scripts bind "hat id" from "item def" (is this one owned?)
// and "store item def" (bought), a hat box from its own hat.
thread_local bool g_hat_id_shop = false;

// The shops' hats and the levels' are different hats: one sold is never in a level's box (kHatIds: a hat
// with a location is sold, that location its check). So the id alone tells which one a pickup is.
const HatId* ShopHat(int32_t id) {
  for (const HatId& h : kHatIds) {
    if (h.id == id && *h.location) return &h;
  }
  return nullptr;
}

// Seeds from APWorld 0.0.15 on have a check and an item for each shop hat; in an older one a hat bought
// is no check, and simply the player's.
bool ShopHatsInSeed() { return SlotData("shop_hats") == "1"; }

// Whether this seed had no room for the hat's item (slot_data's hat ids, "8;21"): with nothing to wait
// for, such a hat is the player's once found or bought.
bool HatWithoutItem(int32_t id) {
  const std::string ids = ';' + SlotData("hats_without_item") + ';';
  return ids.find(';' + std::to_string(id) + ';') != std::string::npos;
}

// The shops keep one of each hat they sold here, under this level's name in pickups.txt, so it is
// known in every level; the location is kNoLocation in a seed without shop hats.
constexpr std::string_view kShopLevel = "Hat shop";
constexpr std::string_view kNoLocation = "(no check)";

// The pop-ups left out after a pickup: a Winged Sapphire's or Luck-O-Tron wheel's (they share the
// Legendary Treasure's macro, which stays), and the hat box's "Equip hat immediately?".
using Clock = std::chrono::steady_clock;
constexpr auto kReportWait = std::chrono::seconds(15);
thread_local Clock::time_point g_skip_charm_until{}, g_skip_equip_until{};
// A hat box sets its answer, "Equip hat?", to -1 (none yet) when it loads, and again when it asks. The
// first is made 0 (no) here, since the box waits forever for an answer to a question left out (play test
// 2026-12-21). Whether that was seen: without it the question is let through.
thread_local bool g_equip_answered = false, g_equip_asked = false;

// Hat Cap and the level cap: which of a figure's values "Save - Get/Set Minion Save Val" is reading (or
// writing): its hat (pp_Hat), its XP (pp_Exp), its gold (pp_Money) or another.
enum SavedValue : uint8_t { kSavedOther = 0, kSavedHat, kSavedXp, kSavedGold };
thread_local SavedValue g_saved_value = kSavedOther;
// "Game - Award Experience" reads the figure's XP to add to it and write it back: that read keeps the
// real XP, or a figure above the cap would lose what it has.
thread_local bool g_reading_for_award = false;
thread_local bool g_binding_value = false;  // the next store is the binding of its "val", not the answer

// Gold items. Whoever changes a figure's gold (a pickup's award, a purchase) reads it with that macro, adds
// or subtracts, and writes it back at once. So a reading has the gold waiting on top, on the screen and in
// the shop too, and the gold counts as given only when such a reading is written back: a shop closed without
// a purchase leaves it waiting. (Play test 2026-12-22: gold added to "money value", the number for the
// screen, or to the copies of it in memory, was gone at the game's next reading.)
constexpr int32_t kMaxGold = 65000;
thread_local int32_t g_gold_in_reading = 0;  // the waiting gold in the last reading
thread_local bool g_saved_set = false;       // the macro writes

// A parameter of a collection macro being bound on this thread, for the value store hook
// (CollectionValueStored), which sees its evaluated value right after.
enum Role : uint8_t { kNoRole = 0, kRoleId, kRolePart, kRoleCollected };
struct Pending {
  Kind kind = kUnknown;
  Role role = kNoRole;
};
thread_local Pending g_pending;

// The ship part a Legendary Treasure question is about ("check id", bound before its "collected"), or -1 where
// it goes by the adventure's title instead. The Dread-Yacht's ship menu asks for each part this way.
thread_local int32_t g_ship_part = -1;
constexpr int32_t kShipPartCount = int32_t(std::size(kShipParts));  // the ids after these: the ship's first parts

// Whether the "collected" question about to come is a pickup's own, asked when it appears in its level (or
// the level's list of goals about it), from what the macro is given: the same in all 20 level files. The
// accolades, the shops and the Luck-O-Tron ask about others.
thread_local bool g_pickup_asks = false;

// Whether the hat with this id was bought in this slot.
bool HatBought(int32_t id) {
  if (!PickupLocationsOf(id).empty()) return true;
  const HatId* hat = ShopHat(id);
  return hat && ShopHatsInSeed() && IsChecked(hat->location);
}

// A hat bought sends its own check, never one of the chapter's "Hat" checks: those are its hat boxes'.
void BoughtHat(int32_t id) {
  const HatId* hat = ShopHat(id);
  const bool check = hat && ShopHatsInSeed();
  if (check && !IsChecked(hat->location)) Check(hat->location);
  RememberPickup(kShopLevel, id, check ? std::string_view(hat->location) : kNoLocation);
}

// Whether this level's pickup of this kind (the hat: the one last bound) was found in this slot.
bool FoundHere(Kind kind) {
  const std::string level = CurrentLevel();
  const Chapter* c = ChapterOfLevel(level);
  if (!c) return false;
  const std::string chapter = c->name;
  switch (kind) {
    case kHat: return g_hat_id_known && !PickupLocation(level, g_hat_id).empty();
    case kStoryScroll: return IsChecked(chapter + ": Story Scroll");
    case kWingedSapphire: return IsChecked(chapter + ": Winged Sapphire");
    case kLegendaryTreasure: return IsChecked(chapter + ": Legendary Treasure");
    case kLuckOTron: return IsChecked(chapter + ": Luck-O-Tron Wheel");
    case kSoulGem: return IsChecked(chapter + ": Soul Gem");
    default: return false;
  }
}

void PickedUp(Kind kind) {
  const std::string level = CurrentLevel();
  if (kind == kHat && (g_hat_id_shop || (g_hat_id_known && ShopHat(g_hat_id)))) {
    if (g_hat_id_known) BoughtHat(g_hat_id);
    return;
  }
  // Their own pop-up would name the game's reward, which isn't given (play test 2026-12-21: "You found
  // a Charm" over the check's banner).
  g_skip_charm_until = {};
  if (kind == kWingedSapphire || kind == kLuckOTron) g_skip_charm_until = Clock::now() + kReportWait;
  const Chapter* c = ChapterOfLevel(level);
  if (!c) return;  // the hub or a challenge: no location of this kind there
  const std::string chapter = c->name;
  switch (kind) {
    case kHat: {
      // The same box opened again (a replay) sends nothing: its check went out the first time.
      if (g_hat_id_known && !PickupLocation(level, g_hat_id).empty()) return;
      const std::string location = NextOf(chapter, "Hat", 8);
      if (g_hat_id_known) RememberPickup(level, g_hat_id, location.empty() ? kNoLocation : std::string_view(location));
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

constexpr std::string_view kSaveValMacro = "Save - Get/Set Minion Save Val";

bool TextIs(const uint8_t* base, uint32_t name, std::string_view text) { return NameAt(base, name) == text; }

// The name of a parameter's value when it is a variable: the first item of its stack.
std::string_view FirstItemName(const uint8_t* base, uint32_t stack, uint32_t name_at) {
  if (!GuestHeap(stack) || !LoadBE<uint32_t>(base + stack + 8)) return {};
  const uint32_t items = LoadBE<uint32_t>(base + stack + 0x14);
  if (!GuestHeap(items)) return {};
  const uint32_t item = LoadBE<uint32_t>(base + items);
  return GuestHeap(item) ? NameAt(base, LoadBE<uint32_t>(base + item + name_at)) : std::string_view{};
}

// The stores of three variables, by name: "val", what a figure's saved value was read into, and a hat
// box's "Show Player Stage" (its step after its pop-up) and "Equip hat?" (the answer it waits for).
enum StoredVar : uint8_t { kStoredOther = 1, kStoredVal, kStoredStage, kStoredEquip };
std::array<std::atomic<uint64_t>, 4096> g_stored_keys{};
std::array<std::atomic<uint8_t>, 4096> g_stored_kind{};

StoredVar StoredVarOf(const uint8_t* base, uint32_t target) {
  const uint32_t name = LoadBE<uint32_t>(base + target + 0x1C);
  const uint64_t key = (uint64_t(target) << 32) | name;
  const size_t slot = (target >> 2) % g_stored_keys.size();
  if (g_stored_keys[slot].load(std::memory_order_relaxed) == key) {
    return StoredVar(g_stored_kind[slot].load(std::memory_order_relaxed));
  }
  const std::string_view text = NameAt(base, name);
  StoredVar kind = text == "Show Player Stage" ? kStoredStage : text == "Equip hat?" ? kStoredEquip : kStoredOther;
  if (text == "val") {  // that macro's own parameter, not some other script's "val"
    const uint32_t macro = LoadBE<uint32_t>(base + target + 0x38);
    if (GuestHeap(macro) && TextIs(base, LoadBE<uint32_t>(base + macro + 8), kSaveValMacro)) kind = kStoredVal;
  }
  g_stored_kind[slot].store(kind, std::memory_order_relaxed);
  g_stored_keys[slot].store(key, std::memory_order_relaxed);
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
  g_binding_value = false;
  if (!Enabled() || !GuestHeap(param) || !GuestHeap(value)) return;
  static constexpr char kCollected[] = "collected";
  static constexpr char kHatId[] = "hat id";
  static constexpr char kCheckId[] = "check id";
  static constexpr char kVal[] = "val";
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(name)) return;
  Role role = kNoRole;
  if (base[name] == 'c' && std::memcmp(base + name, kCollected, sizeof(kCollected)) == 0) role = kRoleCollected;
  if (base[name] == 'h' && std::memcmp(base + name, kHatId, sizeof(kHatId)) == 0) role = kRoleId;
  if (base[name] == 'c' && std::memcmp(base + name, kCheckId, sizeof(kCheckId)) == 0) role = kRolePart;
  if (g_saved_value != kSavedOther && base[name] == 'v' && std::memcmp(base + name, kVal, sizeof(kVal)) == 0) {
    g_binding_value = true;
    if (g_saved_value == kSavedGold && g_saved_set) {
      // A fixed amount (a figure reset) isn't the reading written back.
      const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
      const int32_t gold = std::exchange(g_gold_in_reading, 0);
      if (gold > 0 && GuestHeap(stack) && LoadBE<uint32_t>(base + stack + 8) != 0) TakeGold("the Skylander's gold, saved", gold);
      g_saved_value = kSavedOther;
      g_binding_value = false;
    }
    return;
  }
  static constexpr char kSet[] = "set";
  if (g_saved_value == kSavedGold && base[name] == 's' && std::memcmp(base + name, kSet, sizeof(kSet)) == 0) {
    const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
    g_saved_set = GuestHeap(stack) && LoadBE<uint32_t>(base + stack + 8) == 0 && LoadBE<uint32_t>(base + stack + 0x20) != 0;
    return;
  }
  static constexpr char kWidgetId[] = "widget id";
  if (base[name] == 'w' && std::memcmp(base + name, kWidgetId, sizeof(kWidgetId)) == 0) {
    // A level's wheel gives none (-1, its level's own); the Luck-O-Tron's menus go through them all.
    const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
    if (!GuestHeap(stack) || LoadBE<uint32_t>(base + stack + 8) != 0) g_pickup_asks = false;
    return;
  }
  if (role == kNoRole) return;
  const uint32_t macro = LoadBE<uint32_t>(base + param + 0x38);
  if (!GuestHeap(macro)) return;
  const Kind kind = KindOfDefinition(base, macro);
  if (kind == kNone || kind == kUnknown) return;
  if (role == kRoleId) {
    if (kind != kHat) return;
    g_hat_id_known = false;
    const std::string_view from = FirstItemName(base, LoadBE<uint32_t>(base + value + 8), 0x1C);
    g_hat_id_shop = from == "item def" || from == "store item def";
    // A box gives its own hat's id (two items: itself, its id); the accolades count through all ids (one).
    const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
    g_pickup_asks = !g_hat_id_shop && GuestHeap(stack) && LoadBE<uint32_t>(base + stack + 8) == 2;
    g_pending = {kind, role};
    return;
  }
  if (role == kRolePart) {
    g_ship_part = -1;
    if (kind == kLegendaryTreasure) g_pending = {kind, role};
    return;
  }
  g_pending = {kind, role};
  // The value: a literal (a ValueRHSVariant's stack with no items, its literal at +0x20).
  const uint32_t stack = LoadBE<uint32_t>(base + value + 8);
  if (!GuestHeap(stack) || LoadBE<uint32_t>(base + stack + 8) != 0) return;
  const int32_t literal = int32_t(LoadBE<uint32_t>(base + stack + 0x20));
  if (literal < 1) return;
  g_pending = {};  // a pickup: nothing to answer
  // The ship menu giving the ship the parts it starts with: no treasure, and the game may keep it.
  if (kind == kLegendaryTreasure && std::exchange(g_ship_part, -1) >= kShipPartCount) return;
  g_pickup_asks = false;
  // Every collectible is only a check (0.0.12): its save write is left out, so the game's collection
  // fills in only from the items received (CollectionValueStored), not from what was picked up.
  g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(50);
  if (kind != kSoulGem) PickedUp(kind);
  if (kind == kHat) g_hat_id_known = g_hat_id_shop = false;  // an id is one pickup's
}

void CollectionParameterBound(uint8_t* base, uint32_t param) {
  if (!Enabled() || !GuestHeap(param)) return;
  static constexpr char kInfo[] = "save param info";
  static constexpr char kTag[] = "tag data";
  const uint32_t name = LoadBE<uint32_t>(base + param + 0x1C) & ~1u;
  if (!GuestHeap(name)) return;
  // Whose pickup a "collected" is about: a level's scroll, sapphire, treasure or wheel gives the level it
  // is in, a Soul Gem its Skylander's name; the accolades and the list of goals give theirs otherwise.
  static constexpr char kTitle[] = "adventure title";
  static constexpr char kChampion[] = "champion name";
  const bool title = base[name] == 'a' && std::memcmp(base + name, kTitle, sizeof(kTitle)) == 0;
  if (title) g_ship_part = -1;
  if (title || (base[name] == 'c' && std::memcmp(base + name, kChampion, sizeof(kChampion)) == 0)) {
    const uint32_t stack = LoadBE<uint32_t>(base + param + 0x30);
    g_pickup_asks = title ? FirstItemName(base, stack, 8) == "Current Adventure Title"
                          : FirstItemName(base, stack, 0x1C) == "upgrade minion's name";
    return;
  }
  if (base[name] == 't' && std::memcmp(base + name, kTag, sizeof(kTag)) == 0) {
    // Bound just before the "save param info": the figure. Of the global scripts only the XP award (its
    // read and its write) starts from its own variable "joined data"; the others read to show or use it.
    g_reading_for_award = FirstItemName(base, LoadBE<uint32_t>(base + param + 0x30), 0x1C) == "joined data";
    return;
  }
  if (base[name] != 's' || std::memcmp(base + name, kInfo, sizeof(kInfo)) != 0) return;
  // Of the macros with a "save param info" only this one reads the figure's values into "val". Which
  // value: the parameter's reference stack (+0x30) names it, a ScriptStructure (its name at +8).
  const uint32_t macro = LoadBE<uint32_t>(base + param + 0x38);
  const bool for_award = std::exchange(g_reading_for_award, false);
  g_saved_value = kSavedOther;
  g_saved_set = false;
  if (!GuestHeap(macro) || !TextIs(base, LoadBE<uint32_t>(base + macro + 8), kSaveValMacro)) return;
  const std::string_view which = FirstItemName(base, LoadBE<uint32_t>(base + param + 0x30), 8);
  if (which == "pp_Hat") g_saved_value = kSavedHat;
  if (which == "pp_Exp" && !for_award) g_saved_value = kSavedXp;
  if (which == "pp_Money") g_saved_value = kSavedGold;
  else g_gold_in_reading = 0;
}

namespace {

// The hat item a hat location gives ("Time of the Giants: Hat 1" -> "Hat (Time of the Giants #1)").
std::string HatItemOf(const std::string& location) {
  const size_t at = location.rfind(": Hat ");
  if (at == std::string::npos) return {};
  return "Hat (" + location.substr(0, at) + " #" + location.substr(at + 6) + ")";
}

// Whether the hat with this id has arrived: its own item (kHatIds, from the level data; or the item of
// a box opened in this slot, RememberPickup, for seeds that named it otherwise). A shop hat never goes by
// a level's: before 0.0.15 buying one could be remembered as a level's hat check. The id is the same in every level, so
// the hat menu on the Dread-Yacht asks the same question as the level's own box. Before 0.0.12 it
// was looked up in the current level only, so a hat received was never told to the hub's hat menu.
bool HatIdReceived(int32_t id, std::string* location = nullptr) {
  if (id < 0) return false;
  const HatId* shop = ShopHat(id);
  if ((shop && !ShopHatsInSeed()) || HatWithoutItem(id)) {  // no item to wait for: found or bought is received
    if (shop ? HatBought(id) : !PickupLocationsOf(id).empty()) {
      if (location) *location = "hat " + std::to_string(id);
      return true;
    }
  }
  for (const HatId& h : kHatIds) {
    if (h.id == id && *h.item && HasItem(h.item)) {
      if (location) *location = h.item;
      return true;
    }
  }
  if (shop) return false;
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
  // The shop's own question, for its shelf: a hat bought is gone from it. One received but not bought
  // stays on sale, since buying it is still a check. Anywhere else a hat is collected once it arrived.
  if (!g_hat_id_shop) return HatIdReceived(g_hat_id, &location);
  if (!HatBought(g_hat_id)) return false;
  location = "hat " + std::to_string(g_hat_id);
  return true;
}

// Hat Cap: a Skylander wears only a hat that has arrived.
bool HatCapOn() { return SlotData("hat_cap") != "0" && !SlotData("hat_cap").empty(); }

// Hat Cap: the figure's hat (pp_Hat: the game's hat id + 1, 0 none) as "Save - Get/Set Minion Save
// Val" answers it, to the join, to a hat put on, to the hat's bonus and to the menus. A hat that
// hasn't arrived reads as none. Only the answer changes: the figure keeps its hat, and the macro's
// set path never stores "val".
void HatValueStored(uint8_t* base, uint32_t cell) {
  const int32_t value = int32_t(LoadBE<uint32_t>(base + cell));
  if (value <= 0 || HatWearable(value - 1)) return;
  StoreBE<uint32_t>(base + cell, 0u);
  static std::mutex told_mutex;
  static std::unordered_set<int32_t> told;
  std::lock_guard lock(told_mutex);
  if (told.insert(value).second) REXLOG_INFO("Archipelago: hat {} taken off (Hat Cap: not received)", value - 1);
}

// The level cap: the figure's XP as the same macro answers it. The game works out the level from it each
// time (health, damage, critical hits, the number on the screen), so an XP above the cap reads as the
// cap's top. Only the answer changes, as with the hat: the figure keeps its XP.
void GoldValueStored(uint8_t* base, uint32_t cell) {
  const int32_t gold = int32_t(LoadBE<uint32_t>(base + cell));
  g_gold_in_reading = 0;
  if (gold < 0 || gold >= kMaxGold) return;
  g_gold_in_reading = int32_t(std::min<int64_t>(GoldWaiting(), kMaxGold - gold));
  if (g_gold_in_reading > 0) StoreBE<uint32_t>(base + cell, uint32_t(gold + g_gold_in_reading));
}

void XpValueStored(uint8_t* base, uint32_t cell) {
  const uint32_t xp = LoadBE<uint32_t>(base + cell);
  const uint32_t capped = CapXpRead(xp);
  if (capped == xp) return;
  StoreBE<uint32_t>(base + cell, capped);
  static std::atomic<int> logged{0};
  if (logged++ < 5) REXLOG_INFO("Archipelago: level cap {}: a figure with {} XP plays with {}", LevelCap(), xp, capped);
}

}  // namespace

void CollectionValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target, uint32_t target_type) {
  const bool binding = std::exchange(g_binding_value, false);
  const bool equip = g_skip_equip_until != Clock::time_point{};
  if (!binding && GuestHeap(target) && type == LoadBE<uint32_t>(base + 0x826721D8u) &&
      (g_saved_value != kSavedOther || equip || LoadBE<uint32_t>(base + cell) == ~0u)) {
    const StoredVar var = StoredVarOf(base, target);
    if (var == kStoredVal && g_saved_value != kSavedOther) {
      const SavedValue which = std::exchange(g_saved_value, kSavedOther);
      if (which == kSavedHat) HatValueStored(base, cell);
      if (which == kSavedXp) XpValueStored(base, cell);
      if (which == kSavedGold) GoldValueStored(base, cell);
      return;
    }
    if (var == kStoredEquip && LoadBE<uint32_t>(base + cell) == ~0u) {
      if (!Enabled() || REXCVAR_GET(archipelago_keep_local_rewards)) return;
      if (std::exchange(g_equip_asked, false)) return;  // the question is on the screen after all
      StoreBE<uint32_t>(base + cell, 0u);
      g_equip_answered = true;
      return;
    }
    if (var == kStoredStage && equip && LoadBE<uint32_t>(base + cell) == 1u) {
      // A hat box after its pop-up: stage 1 asks "Equip hat immediately?" (an answer of yes put on the
      // hat, play test 2026-12-21), stage 2 acts on the answer, which is "no" since the box loaded: it
      // brings the screen and the player back.
      const bool now = Clock::now() <= g_skip_equip_until;
      g_skip_equip_until = {};
      if (!now || !g_equip_answered) {
        g_equip_asked = true;
        return;
      }
      StoreBE<uint32_t>(base + cell, 2u);
      REXLOG_INFO("Archipelago: left out the hat box's \"Equip hat?\" (the hat is only a check)");
      return;
    }
  }
  if (g_pending.role == kNoRole) return;  // every other store: one thread-local read
  const Pending pending = g_pending;
  g_pending = {};
  // A parameter's own value slot is its own type (sub_821C8930 passes it as both).
  const uint32_t int_type = LoadBE<uint32_t>(base + 0x826721D8u);
  if (target != target_type || !type) return;
  if (type != int_type) return;
  const int32_t value = int32_t(LoadBE<uint32_t>(base + cell));
  if (pending.role == kRoleId) {
    g_hat_id = value;
    g_hat_id_known = true;
    return;
  }
  if (pending.role == kRolePart) {
    g_ship_part = value;
    return;
  }
  // "collected" -1 asks whether the pickup is collected (whether to show it). A checked one says yes:
  // the value becomes 1, so the macro takes its set path, whose save is left out (SkipMacro), and the
  // script sees "collected".
  const int32_t ship_part = pending.kind == kLegendaryTreasure ? std::exchange(g_ship_part, -1) : -1;
  if (value != -1 || REXCVAR_GET(archipelago_keep_local_rewards)) return;
  // The game asks the same question for its collection screens, its hat menu and its accolades: answered
  // "collected" there, a checked pickup gave Achievement: Hint Scholar after one Story Scroll and a hat
  // before its item came (before 0.0.12). So only the pickup itself is told, in its own level, and stays
  // away on a replay (0.0.19); elsewhere only a hat, or a part in the ship menu, whose item arrived is
  // "collected".
  const bool pickup_asks = std::exchange(g_pickup_asks, false);
  const bool found = pickup_asks && FoundHere(pending.kind);
  if (pickup_asks && ChapterOfLevel(CurrentLevel())) {
    REXLOG_INFO("Archipelago: this chapter's {} asks if it was found: {}",
                pending.kind == kHat ? "hat box (hat " + std::to_string(g_hat_id) + ")" : KindName(pending.kind),
                found ? "yes, it stays away" : "no");
  }
  if (found) {
    if (pending.kind == kHat) g_hat_id_known = g_hat_id_shop = false;
    StoreBE<uint32_t>(base + cell, 1u);
    // The next save write is this answer's own.
    g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(500);
    return;
  }
  // The ship menu (0.0.27): a part can be put on the ship once its treasure's item arrived. The Dragon Engine
  // opens Hatterson's shop.
  if (ship_part >= 0 && ship_part < kShipPartCount) {
    if (!HasItem(kShipParts[ship_part])) return;
    StoreBE<uint32_t>(base + cell, 1u);
    g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(50);
    static std::array<std::atomic<bool>, std::size(kShipParts)> told{};
    if (!told[ship_part].exchange(true)) {
      REXLOG_INFO("Archipelago: \"{}\" arrived, so the ship menu is told ship part {} is collected", kShipParts[ship_part], ship_part);
    }
    return;
  }
  if (pending.kind != kHat) return;
  if (pickup_asks) {
    // A box not opened yet stays, also when its hat's item arrived first: opening it is still a check (0.0.20).
    g_hat_id_known = g_hat_id_shop = false;
    return;
  }
  std::string location;
  const bool received = HatReceived(location);
  g_hat_id_known = g_hat_id_shop = false;  // an id answers one question: the next hat binds its own
  if (!received) return;
  StoreBE<uint32_t>(base + cell, 1u);
  g_hold_save_until = std::chrono::steady_clock::now() + std::chrono::milliseconds(50);
  static std::mutex told_mutex;
  static std::unordered_set<std::string> told;
  std::lock_guard lock(told_mutex);
  if (told.insert(location).second) {
    REXLOG_INFO("Archipelago: \"{}\": its item arrived or the shop sold it, so the game is told the hat is collected", location);
  }
}

bool GoldInReading() { return g_gold_in_reading > 0; }

bool HatWearable(int32_t id) { return !HatCapOn() || id < 0 || HatIdReceived(id); }

bool SkipMacro(uint8_t* base, uint32_t def) {
  if (!Enabled() || !GuestHeap(def)) return false;
  const uint32_t name = LoadBE<uint32_t>(base + def + 8);
  const uint64_t key = (uint64_t(def) << 32) | name;
  const size_t slot = (def >> 2) % g_skip_keys.size();
  Skip skip;
  if (g_skip_keys[slot].load(std::memory_order_relaxed) == key) {
    skip = Skip(g_skip_kind[slot].load(std::memory_order_relaxed));
  } else {
    const std::string_view text = NameAt(base, name);
    skip = text == "Save - Collection Get/Set Internal"            ? kSkipSave
           : text == "UI - Theatrical Report - Hat - Create"      ? kSkipHatReport
           : text == "UI - Theatrical Report - Charm - Create"    ? kSkipCharmReport
           : text == "UI - Theatrical Report - Soul Gem - Create" ? kSkipAlways
           : text == "Game - Award Experience"                    ? kSkipXpAward
                                                                   : kSkipNever;
    g_skip_kind[slot].store(skip, std::memory_order_relaxed);
    g_skip_keys[slot].store(key, std::memory_order_relaxed);
  }
  if (skip == kSkipNever) return false;
  // At the cap the whole award is left out: the game would compare the figure's real XP with the next
  // level of its capped one, and level it up on the screen.
  if (skip == kSkipXpAward) return AtLevelCap();
  if (REXCVAR_GET(archipelago_keep_local_rewards)) return false;
  if (skip == kSkipSave) {
    // Only the save right after a hat's or Soul Gem's "collected" 1, on this script thread.
    if (std::chrono::steady_clock::now() > g_hold_save_until) return false;
    g_hold_save_until = {};
  }
  if (skip == kSkipHatReport) g_skip_equip_until = Clock::now() + kReportWait;
  if (skip == kSkipCharmReport) {
    const bool now = Clock::now() <= g_skip_charm_until;
    g_skip_charm_until = {};
    if (!now) return false;
  }
  REXLOG_INFO("Archipelago: left out \"{}\" (the multiworld gives this pickup)", NameAt(base, name));
  return true;
}

}  // namespace giantsrecomp::ap
