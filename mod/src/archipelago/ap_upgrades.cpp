// The upgrade lock and Upgradesanity: Persephone's shop, from the variables its scripts store (play test 2026-12-18 with
// archipelago_script_trace, Eye-Brawl buying a tier 1 upgrade for 500 of 1156 gold):
//
// - "Minion - Get Upgrade Details" stores "upgrade 1 purchased" .. "upgrade 4 purchased", the path's
//   "upgrade 5a/5b .. 7a/7b purchased", "upgrade 8 purchased" (the Soul Gem upgrade) and "wow pow
//   purchased" for the Skylander at the shop: its owned upgrades.
// - Each tier the shop lists stores its price in "return cost" (a float) and "use cost" (an int):
//   500, 700, 900, 1200 the basic tiers, 1700, 2200, 3000 a path's three, 4000 the Soul Gem upgrade,
//   5000 Wow Pow. The tier picked stores its "return cost" once more just before it is bought.
// - Buying sets "purchased" from 0 to 1 and takes the price from "money value".
//
// So a tier whose Progressive Upgrade items haven't arrived (Upgrade 1-7: that many; Wow Pow: its Wow Pow item) has its price raised to 99999 when it is
// stored, more than a Skylander can carry, and the game itself refuses to sell it. It is shown as the game
// shows a Wow Pow whose prerequisite is missing, with the padlock and "Unavailable" (ShowRow). An upgrade is a
// check once the Skylander owns it and its tier is open: its "purchased" flag reads 1. An upgrade
// bought before the multiworld can't be bought again, so it sends its check then too, but nothing
// while its tier is closed (play test 2026-12-21: Ninjini, owning seven, sent all seven at once).
//
// The Soul Gem upgrade (play test 2026-12-18, Ninjini's shop): its row stores "upgrade i" 9, then asks
// "Save - Collection Get/Set - Champion Token" (collected -1) whether the gem was collected and stores
// the answer in "purchased" (0: not yet). Gems picked up are only checks (their save is left out), so
// once "Soul Gem (<character>)" arrived that 0 becomes 1 and the shop offers the upgrade.
//
// Upgrade Cap (2026-12-18): an upgrade the figure already owns reads as not owned while its tier
// hasn't arrived, in the shop and in play (the character scripts ask the same flags).
//
// Without Upgradesanity (0.0.22): the lock and the Upgrade Cap hold in every seed whose slot_data has
// progressive_upgrades, but an upgrade owned is no check, and Wow Pow, whose items aren't in the seed, is
// the game's own business. Older seeds without Upgradesanity have no lock.
//
// Whose upgrades: the Skylander on the emulated portal (its toy id and variant from the figure data),
// as the APWorld's character. With two Skylanders on the portal, the first one's.

#include "archipelago/ap_upgrades.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cctype>
#include <cstring>
#include <mutex>
#include <set>
#include <string>
#include <string_view>

#include "host.h"

#include "archipelago/guest_read.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_deathlink.h"
#include "archipelago/ap_state.h"

namespace giantsrecomp::ap {
namespace {

bool GuestHeap(uint32_t a) { return a >= 0x40000000u && a <= 0xBFFFFF00u; }

constexpr int kSoulGemTier = 8, kWowPowTier = 9;

// The shop's variables. A flag's tier (1-9) is kept above the kind.
enum Var : uint8_t {
  kVarUnknown = 0, kVarOther, kVarUseCost, kVarReturnCost, kVarPurchased, kVarOwned, kVarRow, kVarMoney
};

// The shop row whose variables this script thread stores now ("upgrade i"; 9 the Soul Gem upgrade).
constexpr int32_t kSoulGemRow = 9;
thread_local int32_t g_row = 0;

std::array<std::atomic<uint64_t>, 4096> g_keys{};
std::array<std::atomic<uint16_t>, 4096> g_vars{};

uint16_t VarOfName(std::string_view text) {
  if (text == "use cost") return kVarUseCost;
  if (text == "return cost") return kVarReturnCost;
  if (text == "purchased") return kVarPurchased;
  if (text == "upgrade i") return kVarRow;
  if (text == "money value") return kVarMoney;
  std::string lower(text);
  for (char& c : lower) c = char(std::tolower(static_cast<unsigned char>(c)));
  if (lower == "wow pow purchased") return kVarOwned | (kWowPowTier << 8);
  constexpr std::string_view kHead = "upgrade ", kTail = " purchased";
  std::string_view s = lower;
  if (!s.starts_with(kHead) || !s.ends_with(kTail)) return kVarOther;
  s = s.substr(kHead.size(), s.size() - kHead.size() - kTail.size());  // "1", "5a", "8"
  if (s.empty() || s.size() > 2 || s[0] < '1' || s[0] > '8') return kVarOther;
  if (s.size() == 2 && s[1] != 'a' && s[1] != 'b') return kVarOther;
  return kVarOwned | uint16_t((s[0] - '0') << 8);
}

uint16_t VarOf(const uint8_t* base, uint32_t target) {
  const uint32_t name = LoadBE<uint32_t>(base + target + 0x1C);
  const uint64_t key = (uint64_t(target) << 32) | name;
  const size_t slot = (target >> 2) % g_keys.size();
  if (g_keys[slot].load(std::memory_order_relaxed) == key) return g_vars[slot].load(std::memory_order_relaxed);
  uint16_t var = kVarOther;
  if (GuestHeap(name & ~1u)) {
    const std::string_view text = GuestText(base, name & ~1u);
    if (!text.empty()) var = VarOfName(text);
  }
  g_vars[slot].store(var, std::memory_order_relaxed);
  g_keys[slot].store(key, std::memory_order_relaxed);
  return var;
}

int TierOfPrice(int price) {
  switch (price) {
    case 500: return 1;
    case 700: return 2;
    case 900: return 3;
    case 1200: return 4;
    case 1700: return 5;
    case 2200: return 6;
    case 3000: return 7;
    case 4000: return kSoulGemTier;
    case 5000: return kWowPowTier;
    default: return 0;
  }
}

std::string SlotName(int tier) {
  if (tier == kSoulGemTier) return "Soul Gem Upgrade";
  if (tier == kWowPowTier) return "Wow Pow";
  return "Upgrade " + std::to_string(tier);
}

bool UpgradesanityOn() { return SlotData("upgradesanity") == "1"; }
bool UpgradesLocked() { return UpgradesanityOn() || SlotData("progressive_upgrades") == "1"; }
bool UpgradeCapOn() { return SlotData("upgrade_cap") == "1"; }
bool PerCharacter() { return SlotData("upgrade_progression") != "0"; }

// A figure's character: this variant's, else its plain figure's; null when it has none.
const char* CharacterOf(uint16_t toy, uint16_t variant) {
  const Figure* plain = nullptr;
  for (const Figure& f : kFigures) {
    if (f.toy != toy || !*f.character) continue;
    if (f.variant == variant) return f.character;
    if (f.base) plain = &f;
  }
  return plain ? plain->character : nullptr;
}

// Whether this seed has the character's Soul Gem item. One new in Giants (toy ids 100 to 115;
// Legendary figures of older characters are 404 and up) always does.
// The gems of the characters from Spyro's Adventure were in that game, so theirs is an item without a pickup,
// in seeds with Upgradesanity from 0.0.23 on (Dylan, 2026-12-22); in the others the game sells their
// Soul Gem upgrade (Spyro's Earth Pound) by its own rules.
bool NewInGiants(const std::string& owner) {
  for (const Figure& f : kFigures) {
    if (f.toy >= 100 && f.toy <= 115 && owner == f.character) return true;
  }
  return false;
}
bool HasGemItem(const std::string& owner) { return SlotData("all_soul_gems") == "1" || NewInGiants(owner); }

// The character of the first Skylander on the emulated portal, or empty; asked again after 1 s.
std::string Owner() {
  static std::mutex mutex;
  static std::string owner;
  static std::chrono::steady_clock::time_point read{};
  const auto now = std::chrono::steady_clock::now();
  std::lock_guard lock(mutex);
  if (now - read < std::chrono::seconds(1)) return owner;
  read = now;
  owner.clear();
  const GiantsModHost* host = Host();
  if (!host || !host->portal_figure) return owner;
  static uint8_t data[1024];
  for (int slot = 0; slot < 16 && owner.empty(); ++slot) {
    if (!host->portal_figure(slot, data)) continue;
    const uint16_t toy = uint16_t(data[0x10] | data[0x11] << 8);
    const uint16_t variant = uint16_t(data[0x1C] | data[0x1D] << 8);
    if (const char* character = CharacterOf(toy, variant)) owner = character;
  }
  return owner;
}

// Whether a tier is for sale (the APWorld's rule: _create_upgrade_locations): Upgrade 1-7 once that
// many Progressive Upgrade items arrived; Wow Pow once "Wow Pow (<character>)" arrived (without
// Upgradesanity it has no item, so it is open); the Soul Gem
// upgrade once "Soul Gem (<character>)" arrived (the game itself also asks for the gem).
bool TierOpen(const std::string& owner, int tier) {
  // The Soul Gem upgrade: its Soul Gem item (play test 2026-12-18: the gem picked up in its level let
  // the game sell Ninjini's before "Soul Gem (Ninjini)" arrived). HasGemItem: whether
  // there is one for this character.
  if (tier == kSoulGemTier) return owner.empty() || !HasGemItem(owner) || HasItem("Soul Gem (" + owner + ")");
  if (tier == kWowPowTier) return !UpgradesanityOn() || owner.empty() || HasItem("Wow Pow (" + owner + ")");
  const bool per_character = PerCharacter();
  if (per_character && owner.empty()) return true;  // whose chain isn't known: the game decides
  const int have = ItemCount(per_character ? "Progressive Upgrade: " + owner : std::string("Progressive Upgrade"));
  return have >= tier;
}

void Owned(const std::string& owner, int tier) {
  if (owner.empty() || !UpgradesanityOn() || (tier == kSoulGemTier && !HasGemItem(owner))) return;
  const std::string location = owner + ": " + SlotName(tier);
  if (!LocationId(location) || IsChecked(location)) return;
  if (Check(location)) REXLOG_INFO("Archipelago: \"{}\" owned, sent", location);
}

// How the shop shows a row (misc/UpgradeUI.bld, read 2026-12-22). For each upgrade it lists, its script
// works out "return cost", then asks twice whether the upgrade is in its set "upgrades locked" (a Wow Pow
// whose prerequisite is missing): the first yes puts the padlock on the large picture and makes "use cost"
// -1, which reads "Unavailable" and can't be picked; the second puts the padlock on the small one. A "no"
// skips as many script steps as the check says (the low half of its +0x18). With that at 0 the padlock's
// steps run whatever the answer, so a locked row gets them, and the next open one its own number back.
//
// The checks are found from "return cost" itself: a level file is one block of memory, so the objects in it
// keep their distances. Both must be there as expected, or the row keeps the price of 99999 alone.
constexpr uint32_t kCheckMembership = 0x820DF318u;  // the class (its function table)
constexpr uint32_t kPictureCheck = 0x48, kIconCheck = 0x594, kSkip = 0x18;
constexpr uint32_t kPictureSkip = 0x00090003u, kIconSkip = 0x00010001u;
std::atomic<uint32_t> g_locked_row{0};  // the "return cost" whose checks are changed now, 0 for none

bool RowCheck(const uint8_t* base, uint32_t check, uint32_t skip) {
  const uint32_t now = LoadBE<uint32_t>(base + check + kSkip);
  return LoadBE<uint32_t>(base + check) == kCheckMembership && (now == skip || now == (skip & 0xFFFF0000u));
}

void ShowRow(uint8_t* base, uint32_t return_cost, bool locked) {
  const uint32_t picture = return_cost + kPictureCheck, icon = return_cost + kIconCheck;
  if (!GuestHeap(icon + 0x30) || !RowCheck(base, picture, kPictureSkip) || !RowCheck(base, icon, kIconSkip) ||
      LoadBE<uint32_t>(base + picture + 0x1C) != LoadBE<uint32_t>(base + icon + 0x1C)) {
    static std::atomic<bool> told{false};
    if (locked && !told.exchange(true)) REXLOG_INFO("Archipelago: the shop's padlock wasn't found: locked upgrades cost 99999");
    return;
  }
  StoreBE<uint32_t>(base + picture + kSkip, locked ? kPictureSkip & 0xFFFF0000u : kPictureSkip);
  StoreBE<uint32_t>(base + icon + kSkip, locked ? kIconSkip & 0xFFFF0000u : kIconSkip);
  g_locked_row.store(locked ? return_cost : 0, std::memory_order_relaxed);
}

// No lock any more (another slot, the client gone): the shop's own checks again.
void ReleaseRow(uint8_t* base) {
  if (!g_locked_row.load(std::memory_order_relaxed)) return;
  if (const uint32_t row = g_locked_row.exchange(0)) ShowRow(base, row, false);
}

}  // namespace

bool UpgradeLocked(uint16_t toy, uint16_t variant, int tier) {
  if (tier < 1 || tier > kWowPowTier || !Enabled() || !UpgradesLocked() || !UpgradeCapOn()) return false;
  const char* character = CharacterOf(toy, variant);
  return character && !TierOpen(character, tier);
}

void UpgradeValueStored(uint8_t* base, uint32_t cell, uint32_t type, uint32_t target) {
  if (!Enabled()) ReleaseRow(base);
  if (!Enabled() || !GuestHeap(target) || !GuestHeap(cell)) return;
  const uint16_t var = VarOf(base, target);
  if (var == kVarOther || var == kVarUnknown) return;
  if ((var & 0xFF) == kVarMoney) {  // the number for the screen
    if (type == LoadBE<uint32_t>(base + 0x826721D8u)) FigurePlaced();  // Death Link: a Skylander is standing again
    return;
  }
  const uint32_t raw = LoadBE<uint32_t>(base + cell);
  const bool is_int = type == LoadBE<uint32_t>(base + 0x826721D8u);
  if (!UpgradesLocked()) {
    ReleaseRow(base);
    return;
  }
  switch (var & 0xFF) {
    case kVarRow:
      if (is_int) g_row = int32_t(raw);
      return;
    case kVarUseCost:
    case kVarReturnCost: {
      int price = 0;
      if (is_int) {
        price = int32_t(raw);
      } else {
        float f;
        std::memcpy(&f, &raw, sizeof f);
        if (f > 0.f && f < 100000.f) price = int(f + 0.5f);
      }
      const int tier = TierOfPrice(price);
      if (!tier) return;
      const std::string owner = Owner();
      const bool open = TierOpen(owner, tier);
      if ((var & 0xFF) == kVarReturnCost) ShowRow(base, target, !open);
      if (open) return;
      if (is_int) {
        StoreBE<uint32_t>(base + cell, 99999u);
      } else {
        const float locked = 99999.f;
        uint32_t bits;
        std::memcpy(&bits, &locked, sizeof bits);
        StoreBE<uint32_t>(base + cell, bits);
      }
      static std::mutex told_mutex;
      static std::set<std::string> told;
      const std::string what = owner + ": " + SlotName(tier);
      std::lock_guard lock(told_mutex);
      if (told.insert(what).second) {
        REXLOG_INFO("Archipelago: \"{}\" not open yet (its item hasn't arrived): locked in the shop", what);
      }
      return;
    }
    case kVarPurchased:
      // The Soul Gem row's "purchased": the Champion Token's answer, whether the gem was collected.
      if (g_row == kSoulGemRow && is_int && raw == 0) {
        const std::string owner = Owner();
        if (NewInGiants(owner) && HasItem("Soul Gem (" + owner + ")")) {
          StoreBE<uint32_t>(base + cell, 1u);
          static std::mutex told_mutex;
          static std::set<std::string> told;
          std::lock_guard lock(told_mutex);
          if (told.insert(owner).second) {
            REXLOG_INFO("Archipelago: \"Soul Gem ({})\" arrived, so the shop is told the gem is collected", owner);
          }
        }
        return;
      }
      // Not a check by itself: the price stored last isn't always the tier bought (play test
      // 2026-12-18: a path upgrade sent the Soul Gem Upgrade, the shop's last listed price). The
      // "upgrade N purchased" flags say what is owned once the shop reads them again.
      return;
    case kVarOwned: {
      if (raw == 0) return;
      const std::string owner = Owner();
      const int tier = var >> 8;
      // Upgrade Cap: an upgrade the figure owns works only once its tier arrived. The characters'
      // own scripts read the same flags through "Minion - Get Upgrade Details" (109_Djini and
      // 009_Eruptor level.bld, 2026-12-18), so a 0 here turns the upgrade off in play too.
      // One chain for everyone counts the same whoever owns the upgrade, so a figure not read yet
      // is held to it too.
      const bool open = TierOpen(owner, tier);
      if (open) Owned(owner, tier);
      if (!UpgradeCapOn() || (owner.empty() && (PerCharacter() || tier > 7))) return;
      if (open) {
        static std::mutex on_mutex;
        static std::set<std::string> on;
        const std::string what = owner + ": " + SlotName(tier);
        std::lock_guard lock(on_mutex);
        if (on.insert(what).second) REXLOG_INFO("Archipelago: \"{}\" owned and on (Upgrade Cap: received)", what);
        return;
      }
      StoreBE<uint32_t>(base + cell, 0u);
      static std::mutex capped_mutex;
      static std::set<std::string> capped;
      const std::string what = owner + ": " + SlotName(tier);
      std::lock_guard lock(capped_mutex);
      if (capped.insert(what).second) REXLOG_INFO("Archipelago: \"{}\" owned but off (Upgrade Cap: not received)", what);
      return;
    }
    default: return;
  }
}

}  // namespace giantsrecomp::ap
