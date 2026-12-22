// archipelago.dll: Skylanders Giants for Archipelago, as a code mod for GiantsRecomp
// (giants_mod_api.h). The game hands its events to the functions here; everything Archipelago
// does lives in this DLL and the Python client, so a change to it needs no new game build.
//
// The game and the client talk through text files in <user data>\Archipelago (archipelago/ap_bridge.h).

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include "giants_mod_api.h"
#include "host.h"

#include "archipelago/ap_bridge.h"
#include "archipelago/ap_challenges.h"
#include "archipelago/ap_chapters.h"
#include "archipelago/ap_collection.h"
#include "archipelago/ap_deathlink.h"
#include "archipelago/ap_devtest.h"
#include "archipelago/ap_upgrades.h"
#include "archipelago/ap_ids.h"
#include "archipelago/ap_level_cap.h"
#include "archipelago/ap_script_trace.h"
#include "archipelago/ap_state.h"

namespace giantsrecomp::ap {
namespace {

// The API version this mod was built against: a game older than that lacks something it uses.
constexpr uint32_t kNeededApi = GIANTS_MOD_API_VERSION;

// --- Pop-ups: the game's hint banner, "Received Bouncer from Friend" ------------------------------

constexpr uint32_t Colour(uint8_t r, uint8_t g, uint8_t b) { return 0xFF000000u | uint32_t(b) << 16 | uint32_t(g) << 8 | r; }
constexpr uint32_t kLead = Colour(255, 214, 40);         // the game's yellow
constexpr uint32_t kWhite = Colour(255, 255, 255);
constexpr uint32_t kPlayer = Colour(150, 205, 255);       // another player's name, as Archipelago's clients colour it
constexpr uint32_t kProgression = Colour(200, 170, 255);  // an item that opens something

void ShowPopup(const Popup& p) {
  const GiantsModHost* host = Host();
  if (!host || !host->show_banner) return;
  const uint32_t item = p.progression ? kProgression : kWhite;
  std::vector<std::pair<std::string, uint32_t>> parts;
  switch (p.kind) {
    case Popup::Kind::kSent:
      parts = {{"Sent", kLead}, {" " + p.item, p.player.empty() ? kWhite : item}};
      if (!p.player.empty()) parts.insert(parts.end(), {{" to ", kWhite}, {p.player, kPlayer}});
      break;
    case Popup::Kind::kFound:
      parts = {{"Found", kLead}, {" " + p.item, item}};
      break;
    case Popup::Kind::kReceived:
    default:
      parts = {{"Received", kLead}, {" " + p.item, p.player.empty() ? kWhite : item}};
      if (!p.player.empty()) parts.insert(parts.end(), {{" from ", kWhite}, {p.player, kPlayer}});
      break;
  }
  std::vector<GiantsModTextPart> c;
  for (const auto& [text, colour] : parts) c.push_back({text.c_str(), colour});
  host->show_banner(c.data(), uint32_t(c.size()));
}

void ShowPopups() {
  while (auto p = NextPopup()) ShowPopup(*p);
}

// --- Gold and XP awards (were in GiantsRecomp's multiplier_cheats_hook.cpp) ---------------------
//
// Archipelago's gold and XP items ride on the game's own awards: the next gold pickup gets the gold
// waiting added to its amount, and the next XP award the XP waiting (the amount is multiplied by the
// difficulty's XP multiplier `factor`, so it gets the XP divided by that). Gold and XP Boosts (1%
// each) raise every award before that; the fractions left over are carried to the next award, so a
// small award isn't rounded back to nothing. Last, after the game's own gold/XP cheat, an XP award is
// cut to the level cap (ap_level_cap.h).

double Boost(int kind, double amount, bool whole) {
  const int boosts = Boosts();
  if (boosts <= 0 || !(amount > 0.0)) return amount;
  const double boosted = amount * (1.0 + 0.01 * boosts);
  if (!whole) return boosted;
  static double carry[3] = {};
  double& c = carry[kind == GIANTS_MOD_AWARD_XP ? 2 : 1];
  const double total = boosted + c;
  const double out = std::floor(total);
  c = total - out;
  return out;
}

// The waiting gold (added to the pickup) or XP (to the award before the difficulty's multiplier).
double Bonus(int kind, double factor) {
  if (!RewardsPending()) return 0.0;
  // The award reads the figure's gold first, with the gold waiting in it (ap_collection.cpp).
  if (kind == GIANTS_MOD_AWARD_GOLD) return GoldInReading() ? 0.0 : double(TakeGold());
  if (!(factor > 0.0)) return 0.0;
  return double(TakeXp()) / factor;
}

int WantsAwards() { return RewardsPending() || LevelCap() > 0 || Boosts() > 0 ? 1 : 0; }

double AwardBefore(int kind, double amount, double factor, int whole) {
  amount = Boost(kind, amount, whole != 0);
  const double bonus = Bonus(kind, factor);
  if (whole) {
    const double add = std::floor(bonus + 0.5);
    if (add > 0) amount += add;
  } else if (bonus > 0.0) {
    amount += bonus;
  }
  return amount;
}

double AwardAfter(int kind, double amount, double factor) {
  if (kind != GIANTS_MOD_AWARD_XP || LevelCap() <= 0 || !(factor > 0.0) || !(amount > 0.0)) return amount;
  return CapXpAward(amount * factor) / factor;
}

// --- Events ---------------------------------------------------------------------------------------

void OnScriptAssign(uint32_t target) {
  uint8_t* base = GuestBase();
  if (!base) return;
  TraceAssignment(base, target);      // archipelago_script_trace only
  CollectionAssignment(base, target);  // chests
}

void OnScriptValueStored(uint32_t cell, uint32_t type, uint32_t target, uint32_t target_type) {
  if (uint8_t* base = GuestBase()) {
#if defined(ARCHIPELAGO_DEVTEST)
    DevValueStored(base, cell, type, target);  // first: the rest sees what the game will
#endif
    TraceValueStored(base, cell, type, target);  // archipelago_script_trace only
    CollectionValueStored(base, cell, type, target, target_type);
    UpgradeValueStored(base, cell, type, target);
    ChapterValueStored(base, cell, target);
    ChallengeValueStored(base, cell, type, target, target_type);
  }
}

int OnMacroUsed(uint32_t def) {
  uint8_t* base = GuestBase();
  if (!base) return 0;
  TraceMacroUse(base, def);  // archipelago_script_trace only
#if defined(ARCHIPELAGO_DEVTEST)
  DevMacroUsed(base, def);
#endif
  DeathMacroUsed(base, def);  // Death Link Send
  ChallengeMacroUsed(base, def);  // Heroic Challenges and Skystones
  return SkipMacro(base, def) ? 1 : 0;
}

void OnParameterBound(uint32_t param) {
  uint8_t* base = GuestBase();
  if (!base) return;
  TraceParameter(base, param);  // archipelago_script_trace only
  CollectionParameterBound(base, param);  // Hat Cap
  ChapterParameterBound(base, param);
}

void OnParameterValue(uint32_t param, uint32_t value) {
  uint8_t* base = GuestBase();
  if (!base) return;
  TraceParameterValue(base, param, value);
  CollectionParameterValue(base, param, value);
  ChallengeParameterValue(base, param, value);
}

void OnLevelFinished(const char* level) { LevelFinished(level ? level : ""); }
void OnSoulGem(const char* level) { SoulGemPickedUp(level ? level : ""); }
void OnAchievement(uint32_t id) { AchievementUnlocked(id); }

int OnFigureLocked(uint16_t toy, uint16_t variant, int german, char* why, size_t why_size) {
  std::string reason;
  if (!FigureLocked(toy, variant, german != 0, &reason)) return 0;
  if (why && why_size) {
    const size_t n = std::min(reason.size(), why_size - 1);
    std::memcpy(why, reason.data(), n);
    why[n] = '\0';
  }
  return 1;
}

int OnFigureStatLocked(uint16_t toy, uint16_t variant, int kind, int number) {
  switch (kind) {
    case GIANTS_MOD_STAT_UPGRADE: return UpgradeLocked(toy, variant, number) ? 1 : 0;
    case GIANTS_MOD_STAT_HAT: return HatWearable(number - 1) ? 0 : 1;  // the figure's value: its id + 1
    case GIANTS_MOD_STAT_LEVEL: return LevelCap();
    default: return 0;
  }
}

void OnShutdown() {
#if defined(ARCHIPELAGO_DEVTEST)
  StopDevTest();
#endif
  StopBridge();
}

std::filesystem::path FromUtf8(const char* text) {
  const std::string s = text ? text : "";
  return std::filesystem::path(std::u8string(s.begin(), s.end()));
}

}  // namespace
}  // namespace giantsrecomp::ap

extern "C" GIANTS_MOD_EXPORT int GiantsModInit(const GiantsModHost* host, GiantsModEvents* events) {
  using namespace giantsrecomp::ap;
  if (!host || !events || host->api_version < kNeededApi || host->size < sizeof(GiantsModHost) ||
      events->size < offsetof(GiantsModEvents, figure_stat_locked)) {
    if (host && host->log) {
      host->log(GIANTS_MOD_LOG_ERROR, "Archipelago: this GiantsRecomp is too old for this archipelago.dll; update the game");
    }
    return 0;
  }
  SetHost(host);
  const std::filesystem::path mod_folder = FromUtf8(host->mod_folder);
  LoadSettings(mod_folder.parent_path(), mod_folder);
  REXLOG_INFO("Archipelago: archipelago.dll for APWorld {}, game {}", kWorldVersion,
              host->game_version ? host->game_version : "?");

  // The checks found so far, always (a check found while `archipelago` was off isn't kept).
  Install(UserDataFolder());
  events->shutdown = OnShutdown;
  if (!Enabled()) {
    REXLOG_INFO("Archipelago: off (archipelago = false); the game plays as without the mod");
    return 1;
  }
  InstallBridge(UserDataFolder(), [] { ShowPopups(); });
#if defined(ARCHIPELAGO_DEVTEST)
  InstallDevTest(UserDataFolder());
#endif
  events->script_assign = OnScriptAssign;
  events->script_value_stored = OnScriptValueStored;
  events->macro_used = OnMacroUsed;
  events->parameter_bound = OnParameterBound;
  events->parameter_value = OnParameterValue;
  events->level_finished = OnLevelFinished;
  events->soul_gem = OnSoulGem;
  events->achievement_unlocked = OnAchievement;
  events->wants_awards = WantsAwards;
  events->award_before = AwardBefore;
  events->award_after = AwardAfter;
  // A figure stays locked in the portal menu (and on a USB portal) until its item arrives.
  events->figure_locked = OnFigureLocked;
  // The menu's padlocks on a figure's upgrades, hat and level: only in a game that asks for them.
  if (events->size >= offsetof(GiantsModEvents, figure_stat_locked) + sizeof(events->figure_stat_locked)) {
    events->figure_stat_locked = OnFigureStatLocked;
  }
  return 1;
}
