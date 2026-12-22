// A stand-in for GiantsRecomp: loads archipelago.so/.dll the way the game does, fires a few events
// and checks what the mod wrote (checks.txt), what it asked of the portal and the banners it showed.
// Runs on any machine: `ctest --test-dir mod/build`.

#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <chrono>
#include <thread>
#include <vector>

#include "giants_mod_api.h"

#if defined(_WIN32)
#include <windows.h>
#else
#include <dlfcn.h>
#include <sys/mman.h>
#endif

namespace fs = std::filesystem;

static std::string g_user, g_mod;
static std::vector<std::string> g_banners;
static int g_failures = 0;

#define EXPECT(cond)                                              \
  do {                                                            \
    if (!(cond)) {                                                \
      std::fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #cond); \
      ++g_failures;                                               \
    }                                                             \
  } while (0)

static void Log(int, const char* text) { std::printf("log: %s\n", text); }
static uint8_t* g_base = nullptr;
static uint8_t* Base() { return g_base; }
static const char* g_level = "Level_213_Tutotial";
static const char* Level() { return g_level; }

// A piece of the guest's memory with script objects in it, laid out as the game's (names, stacks and
// macros at the offsets the mod reads), at the addresses the mod accepts.
constexpr uint32_t kHeap = 0x82000000u, kHeapSize = 0x01000000u, kIntTypeSlot = 0x826721D8u, kIntType = 0x82F00000u;
static uint32_t g_next = kHeap + 0x1000;
static int Readable(uint32_t a) { return g_base && a >= kHeap && a < kHeap + kHeapSize; }

static bool ReserveGuest() {
#if defined(_WIN32)
  g_base = static_cast<uint8_t*>(VirtualAlloc(nullptr, size_t(1) << 32, MEM_RESERVE, PAGE_NOACCESS));
  return g_base && VirtualAlloc(g_base + kHeap, kHeapSize, MEM_COMMIT, PAGE_READWRITE);
#else
  void* p = mmap(nullptr, size_t(1) << 32, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
  if (p == MAP_FAILED) return false;
  g_base = static_cast<uint8_t*>(p);
  return mprotect(g_base + kHeap, kHeapSize, PROT_READ | PROT_WRITE) == 0;
#endif
}
static void Put(uint32_t a, uint32_t v) {
  for (int i = 0; i < 4; ++i) g_base[a + i] = uint8_t(v >> (24 - 8 * i));
}
static uint32_t Get(uint32_t a) {
  return uint32_t(g_base[a]) << 24 | uint32_t(g_base[a + 1]) << 16 | uint32_t(g_base[a + 2]) << 8 | g_base[a + 3];
}
static uint32_t New(uint32_t size) {
  const uint32_t at = g_next;
  g_next += (size + 15) & ~15u;
  return at;
}
static uint32_t Text(const std::string& s) {
  const uint32_t at = New(uint32_t(s.size()) + 1);
  std::memcpy(g_base + at, s.c_str(), s.size() + 1);
  return at;
}
static uint32_t Macro(const std::string& name) {
  const uint32_t at = New(0x40);
  Put(at + 8, Text(name));
  return at;
}
static uint32_t Variable(const std::string& name, uint32_t macro = 0) {
  const uint32_t at = New(0x40);
  Put(at + 0x1C, Text(name));
  Put(at + 0x38, macro);
  return at;
}
static uint32_t Structure(const std::string& name) {
  const uint32_t at = New(0x20);
  Put(at + 8, Text(name));
  return at;
}
// A stack: a literal, or one item.
static uint32_t Stack(uint32_t item, int32_t literal = 0) {
  const uint32_t at = New(0x28);
  if (item) {
    const uint32_t items = New(4);
    Put(items, item);
    Put(at + 8, 1);
    Put(at + 0x14, items);
  }
  Put(at + 0x20, uint32_t(literal));
  return at;
}
static uint32_t Value(uint32_t stack) {
  const uint32_t at = New(0x18);
  Put(at + 8, stack);
  return at;
}
static GiantsModEvents g_events{};
// A value stored as the game does: what the mod leaves of it.
static int32_t Store(uint32_t target, int32_t value, uint32_t target_type = 0) {
  static const uint32_t cell = New(4);
  Put(cell, uint32_t(value));
  if (g_events.script_assign) g_events.script_assign(target);
  g_events.script_value_stored(cell, kIntType, target, target_type);
  return int32_t(Get(cell));
}
// A parameter bound to a value: what the mod leaves of it.
static int32_t Bind(uint32_t param, uint32_t stack, int32_t value) {
  Put(param + 0x30, Value(stack));
  g_events.parameter_bound(param);
  g_events.parameter_value(param, Get(param + 0x30));
  return Store(param, value, param);
}

// "Save - Get/Set Minion Save Val" reading (or with `set` writing) a figure's value `which`; what the
// scripts get for `value`.
static int32_t SaveVal(const std::string& which, int32_t value, bool set = false, const char* from = "input minion data",
                       bool fixed = false) {
  static const uint32_t macro = Macro("Save - Get/Set Minion Save Val");
  static const uint32_t info = Variable("save param info", macro), set_param = Variable("set", macro),
                        val = Variable("val", macro), tag = Variable("tag data", macro);
  EXPECT(g_events.macro_used(macro) == 0);
  Put(tag + 0x30, Stack(Variable(from)));
  g_events.parameter_bound(tag);
  Put(info + 0x30, Stack(Structure(which)));
  g_events.parameter_bound(info);
  Bind(set_param, Stack(0, set), set);
  if (set) return Bind(val, fixed ? Stack(0, value) : Stack(Variable("chosen hat")), value);
  Bind(val, Stack(0, 0), 0);
  Store(Variable("value out"), value);
  return Store(val, value);
}

// "Save - Collection Get/Set - <kind>" with "collected" -1 (a question) or 1 (a pickup), as `from`
// asks it about hat `id`; what the scripts get for "collected".
static int32_t Collection(const std::string& kind, int32_t collected, int32_t id = -1, const char* from = "my hat id") {
  static const uint32_t save = Macro("Save - Collection Get/Set Internal");
  const uint32_t macro = Macro("Save - Collection Get/Set - " + kind);
  g_events.macro_used(macro);
  if (id >= 0) Bind(Variable("hat id", macro), Stack(Variable(from)), id);
  const int32_t answer = Bind(Variable("collected", macro), Stack(0, collected), collected);
  if (answer == 1) EXPECT(g_events.macro_used(save) == 1);  // never saved by the game
  return answer;
}
// A level's pickup (not a hat) asking whether it is collected, as every level's script does it: its
// "adventure title" (a Soul Gem: "champion name") from `from`, a wheel's "widget id" too.
static int32_t PickupAsks(const std::string& kind, const char* from, bool own_wheel = true) {
  static const uint32_t save = Macro("Save - Collection Get/Set Internal");
  const uint32_t macro = Macro("Save - Collection Get/Set - " + kind);
  const bool gem = kind == "Champion Token";
  g_events.macro_used(macro);
  const uint32_t whose = Variable(gem ? "champion name" : "adventure title", macro);
  Put(whose + 0x30, Stack(gem ? Variable(from) : Structure(from)));
  g_events.parameter_bound(whose);
  if (kind == "UpgradeOTron Widget") Bind(Variable("widget id", macro), own_wheel ? Stack(0, -1) : Stack(Variable("wheel")), own_wheel ? -1 : 3);
  const int32_t answer = Bind(Variable("collected", macro), Stack(0, -1), -1);
  EXPECT(g_events.macro_used(save) == (answer == 1));  // an answer given is never saved
  return answer;
}
// A hat box asking the same about its hat: its "hat id" from itself and its field.
static int32_t BoxAsks(int32_t id) {
  const uint32_t macro = Macro("Save - Collection Get/Set - Hat Collectable");
  const uint32_t stack = New(0x28), items = New(8);
  Put(items, Variable("me"));
  Put(items + 4, Variable("my hat"));
  Put(stack + 8, 2);
  Put(stack + 0x14, items);
  g_events.macro_used(macro);
  Bind(Variable("hat id", macro), stack, id);
  return Bind(Variable("collected", macro), Stack(0, -1), -1);
}
static void Banner(const GiantsModTextPart* parts, uint32_t count) {
  std::string s;
  for (uint32_t i = 0; i < count; ++i) s += parts[i].text;
  g_banners.push_back(s);
}
// Ninjini in slot 0 once asked for (toy 109, variant 0x1206), or Spyro (Series 2: toy 16, variant 0x1801), else
// an empty portal.
static bool g_ninjini = false, g_spyro = false;
static int Figure(int slot, uint8_t* data) {
  if (!(g_ninjini || g_spyro) || slot != 0) return 0;
  std::memset(data, 0, 1024);
  if (g_spyro) {
    data[0x10] = 16;
    data[0x1C] = 0x01;
    data[0x1D] = 0x18;
    return 1;
  }
  data[0x10] = 109;
  data[0x1C] = 0x06;
  data[0x1D] = 0x12;
  return 1;
}
static void LockChanged() {}
static uint32_t g_figure_xp = 0;  // the figure in slot 0's, 0 for none
static int FigureXp(int slot, uint32_t* uid, uint32_t* xp) {
  if (slot != 0 || !g_figure_xp) return 0;
  *uid = 1;
  *xp = g_figure_xp;
  return 1;
}

static std::string ReadAll(const fs::path& p) {
  std::ifstream in(p, std::ios::binary);
  std::stringstream s;
  s << in.rdbuf();
  return s.str();
}

int main(int argc, char** argv) {
  if (argc < 2) return 2;
  const fs::path root = fs::temp_directory_path() / "giants_mod_smoke";
  fs::remove_all(root);
  fs::create_directories(root / "user" / "Archipelago");
  fs::create_directories(root / "game" / "mods");
  g_user = (root / "user").string();
  g_mod = (root / "game" / "mods").string();

#if defined(_WIN32)
  HMODULE lib = LoadLibraryA(argv[1]);
  auto init = lib ? reinterpret_cast<GiantsModInitFn>(GetProcAddress(lib, GIANTS_MOD_INIT_NAME)) : nullptr;
#else
  void* lib = dlopen(argv[1], RTLD_NOW);
  auto init = lib ? reinterpret_cast<GiantsModInitFn>(dlsym(lib, GIANTS_MOD_INIT_NAME)) : nullptr;
#endif
  EXPECT(init != nullptr);
  if (!init) return 1;

  EXPECT(ReserveGuest());
  Put(kIntTypeSlot, kIntType);

  static int restarts = 0;  // times the portal menu was told the chapter starts over
  GiantsModHost host{};
  host.size = sizeof(host);
  host.api_version = GIANTS_MOD_API_VERSION;
  host.game_version = "smoke";
  host.user_data_folder = g_user.c_str();
  host.mod_folder = g_mod.c_str();
  host.log = Log;
  host.guest_base = Base;
  host.guest_page_readable = Readable;
  host.current_level = Level;
  host.show_banner = Banner;
  host.portal_figure = Figure;
  host.portal_lock_changed = LockChanged;
  host.portal_level_restarted = [] { ++restarts; };
  host.portal_figure_xp = FigureXp;
  GiantsModEvents events{};
  events.size = sizeof(events);

  EXPECT(init(&host, &events) == 1);
  EXPECT(events.level_finished && events.soul_gem && events.achievement_unlocked && events.figure_locked &&
         events.wants_awards && events.award_before && events.award_after && events.macro_used);

  // A finished chapter and its Soul Gem, and an achievement, become checks.
  events.level_finished("Level_213_Tutotial");
  events.soul_gem("Level_213_Tutotial");
  events.achievement_unlocked(200);
  const std::string checks = ReadAll(root / "user" / "Archipelago" / "checks.txt");
  EXPECT(checks.find("Time of the Giants: Complete") != std::string::npos);
  EXPECT(checks.find("Time of the Giants: Soul Gem") != std::string::npos);
  EXPECT(checks.find("Achievement: Rumbletown Ranger") != std::string::npos);

  // No client yet: no figure is locked and awards are left alone.
  char why[256] = {};
  EXPECT(events.figure_locked(0, 0, 0, why, sizeof(why)) == 0);
  EXPECT(events.wants_awards() == 0);
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 25.0);

  // A client connects a slot and sends 250 gold: the next gold pickup carries it, and a pop-up shows.
  const fs::path slot = root / "user" / "Archipelago" / "seed_1";
  fs::create_directories(slot);
  { std::ofstream(root / "user" / "Archipelago" / "session.txt") << "folder\tseed_1\nconnected\t1\nplayer\tMe\nslot\t1\n"; }
  { std::ofstream(slot / "items.txt") << "0\t1\tGold (250)\tFriend\tSomewhere\t0\n"; }
  bool pending = false;
  for (int i = 0; i < 40 && !pending; ++i) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    pending = events.wants_awards() != 0;
  }
  EXPECT(pending);
  g_events = events;
  // Dylan's lost gold (play test 2026-12-22): shown on every reading, and still waiting after a shop closed
  // without a purchase; the number for the screen is left as it is; a figure reset (a fixed 0) takes nothing.
  EXPECT(SaveVal("pp_Money", 706) == 956);
  EXPECT(Store(Variable("money value"), 956) == 956);
  EXPECT(SaveVal("pp_Money", 706) == 956);
  EXPECT(SaveVal("pp_Money", 0, true, "input minion data", true) == 0);
  EXPECT(SaveVal("pp_Money", 706) == 956);
  EXPECT(SaveVal("pp_Exp", 10) == 10);
  EXPECT(SaveVal("pp_Money", 300, true) == 300);  // not right after its reading: not that reading's
  EXPECT(SaveVal("pp_Money", 64900) == 65000);    // at most what a Skylander can carry
  EXPECT(SaveVal("pp_Money", 64000, true) == 64000);  // bought for 1000: 100 are given
  EXPECT(SaveVal("pp_Money", 1000) == 1150);
  // A pickup reads the gold, so its own amount isn't raised as well; written back, the gold is given.
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 25.0);
  EXPECT(SaveVal("pp_Money", 1175, true) == 1175);
  EXPECT(SaveVal("pp_Money", 1175) == 1175);
  { std::ofstream(slot / "items.txt", std::ios::app) << "1\t2\tGold (250)\tFriend\tSomewhere\t0\n"; }
  for (int i = 0; i < 40 && events.wants_awards() == 0; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  // An award whose reading wasn't seen carries the gold itself.
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 275.0);
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 25.0);  // paid once
  bool banner = false;
  for (const std::string& b : g_banners) banner = banner || b == "Received Gold (250) from Friend";
  EXPECT(banner);
  // Connected: a figure the APWorld lists stays locked until its item arrives.
  EXPECT(events.figure_locked(0xFFFF, 0, 0, why, sizeof(why)) == 1);

  // The scripts, from here on. Hat Cap and Upgrade Cap on; the Turban (65) has arrived, one
  // Progressive Upgrade and one Progressive Chapter Unlock.
  g_events = events;
  const fs::path capped = root / "user" / "Archipelago" / "seed_2";
  fs::create_directories(capped);
  { std::ofstream(capped / "items.txt") << "0\t1\tTurban\tFriend\tSomewhere\t0\n1\t2\tProgressive Upgrade\tFriend\tSomewhere\t1\n2\t3\tProgressive Chapter Unlock\tFriend\tSomewhere\t1\n3\t4\tFez\tFriend\tSomewhere\t0\n"; }
  { std::ofstream(root / "user" / "Archipelago" / "session.txt")
        << "folder\tseed_2\nconnected\t1\nplayer\tMe\nslot\t1\nslot_data.hat_cap\t1\nslot_data.upgradesanity\t1\n"
        << "slot_data.upgrade_cap\t1\nslot_data.upgrade_progression\t0\nslot_data.chapter_unlocks\t1\nslot_data.shop_hats\t1\nslot_data.hats_without_item\t31;69\n"; }
  for (int i = 0; i < 40 && (SaveVal("pp_Hat", 84) != 0 || SaveVal("pp_Hat", 66) != 66); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));

  // Hat Cap: a figure's hat (its id + 1) reads as none until the hat arrives; other values and writes
  // to the figure are left alone.
  EXPECT(SaveVal("pp_Hat", 84) == 0);
  EXPECT(SaveVal("pp_Hat", 1) == 0);
  EXPECT(SaveVal("pp_Hat", 0) == 0);
  EXPECT(SaveVal("pp_Hat", 66) == 66);
  EXPECT(SaveVal("pp_Money", 84) == 84);
  EXPECT(SaveVal("pp_Hat", 84, true) == 84);
  EXPECT(Store(Variable("val"), 7) == 7);
  EXPECT(SaveVal("pp_Hat", 84) == 0);

  // Upgrade Cap: the first tier is received, the second isn't.
  EXPECT(Store(Variable("upgrade 1 purchased"), 1) == 1);
  EXPECT(Store(Variable("upgrade 2 purchased"), 1) == 0);

  // The hat shops: a hat not bought is on sale, a bought one is gone and sends its own check, never one
  // of the chapter's hat boxes. Bought isn't received: neither the hat menu nor Hat Cap take it for that.
  const auto Checks = [&] { return ReadAll(capped / "checks.txt"); };
  g_level = "Level_214_Tutotial_2";
  EXPECT(Collection("Hat Collectable", -1, 21, "item def") == -1);
  Collection("Hat Collectable", 1, 21, "store item def");
  EXPECT(Checks().find("Junkyard Isles: Auric's Shop: Cowboy Hat") != std::string::npos);
  EXPECT(Checks().find(": Hat ") == std::string::npos);
  EXPECT(Collection("Hat Collectable", -1, 21, "item def") == 1);
  EXPECT(Collection("Hat Collectable", -1, 21) == -1);
  EXPECT(SaveVal("pp_Hat", 22) == 0);
  EXPECT(Collection("Hat Collectable", -1, 31, "item def") == -1);
  Collection("Hat Collectable", 1, 21, "store item def");
  EXPECT(Checks().find(": Hat ") == std::string::npos);
  // No item in this seed (the Plunger Head, 31): the player's once bought.
  EXPECT(SaveVal("pp_Hat", 32) == 0);
  Collection("Hat Collectable", 1, 31, "store item def");
  EXPECT(SaveVal("pp_Hat", 32) == 32);
  g_level = "Level_Hub_2_Stage_1";  // the Dread-Yacht has no chapter, but its shops' hats are checks too
  Collection("Hat Collectable", 1, 8, "store item def");
  EXPECT(Checks().find("Dread-Yacht: Hatterson's Shop: Straw Hat") != std::string::npos);
  EXPECT(Collection("Hat Collectable", -1, 8, "item def") == 1);
  // Received but not bought (the Fez): worn and in the hat menu, and still on sale for its check.
  EXPECT(SaveVal("pp_Hat", 27) == 27);
  EXPECT(Collection("Hat Collectable", -1, 26) == 1);
  EXPECT(Collection("Hat Collectable", -1, 26, "item def") == -1);
  // The ship menu: a part is there once its treasure arrived (part 1, Kaos' Castle's, is the Dragon Engine),
  // and the parts the ship starts with (16 on) are left to the game.
  const auto ShipPart = [&](int32_t part, int32_t collected) {
    const uint32_t macro = Macro("Save - Collection Get/Set - Legendary Treasure ");
    g_events.macro_used(macro);
    Bind(Variable("check id", macro), part < 0 ? Stack(0, part) : Stack(Variable("part scr")), part);
    return Bind(Variable("collected", macro), Stack(0, collected), collected);
  };
  const uint32_t save_macro = Macro("Save - Collection Get/Set Internal");
  std::this_thread::sleep_for(std::chrono::milliseconds(60));
  EXPECT(ShipPart(1, -1) == -1);
  EXPECT(events.macro_used(save_macro) == 0);
  EXPECT(ShipPart(16, 1) == 1);
  EXPECT(events.macro_used(save_macro) == 0);
  {
    std::ofstream items(capped / "items.txt", std::ios::app);
    items << "4\t5\tLegendary Treasure (Kaos' Castle)\tFriend\tSomewhere\t1\n";
    for (int k = 0; k < 8; ++k) items << 5 + k << "\t" << 6 + k << "\tLegendary Treasure (Test " << k << ")\tFriend\tSomewhere\t0\n";
    items << "13\t14\tSoul Gem (Tree Rex)\tFriend\tSomewhere\t0\n";
  }
  for (int i = 0; i < 40 && ShipPart(1, -1) != 1; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(ShipPart(1, -1) == 1);
  EXPECT(events.macro_used(save_macro) == 1);  // told, never saved
  EXPECT(ShipPart(0, -1) == -1);
  EXPECT(ShipPart(-1, -1) == -1);  // asked by title: the accolades
  EXPECT(events.macro_used(save_macro) == 0);

  // The achievements that count collected things go by the items: the tenth treasure, the second Soul Gem.
  EXPECT(Checks().find("Achievement: Seeker Adept") == std::string::npos);
  EXPECT(Checks().find("Achievement: Soul Surfer") == std::string::npos);
  { std::ofstream(capped / "items.txt", std::ios::app) << "14\t15\tLegendary Treasure (Test 8)\tFriend\tSomewhere\t0\n15\t16\tSoul Gem (Jet-Vac)\tFriend\tSomewhere\t0\n"; }
  for (int i = 0; i < 40 && Checks().find("Achievement: Soul Surfer") == std::string::npos; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(Checks().find("Achievement: Soul Surfer") != std::string::npos);
  EXPECT(Checks().find("Achievement: Seeker Adept") != std::string::npos);
  EXPECT(Checks().find("Achievement: Hint Scholar") == std::string::npos);
  EXPECT(Checks().find("Achievement: Fashionista") == std::string::npos);
  g_level = "Level_213_Tutotial";

  // A hat box: a check, its pop-up left out and its "Equip hat?" (stage 1) passed over with the answer
  // "no" it got when the box loaded; opened again it sends nothing.
  const uint32_t hat_report = Macro("UI - Theatrical Report - Hat - Create"), stage = Variable("Show Player Stage");
  Collection("Hat Collectable", 1, 83);
  EXPECT(Checks().find("Time of the Giants: Hat 1") != std::string::npos);
  EXPECT(events.macro_used(hat_report) == 1);
  // A box whose loading wasn't seen has no answer: it asks, and waits for one.
  const uint32_t equip = Variable("Equip hat?");
  EXPECT(Store(stage, 1) == 1);
  EXPECT(Store(equip, -1) == -1);
  EXPECT(Store(equip, -1) == 0);
  EXPECT(events.macro_used(hat_report) == 1);
  EXPECT(Store(stage, 1) == 2);
  EXPECT(Store(equip, 1) == 1);
  EXPECT(Store(stage, 0) == 0);
  Collection("Hat Collectable", 1, 83);
  EXPECT(Checks().find("Time of the Giants: Hat 2") == std::string::npos);

  // A level's hat without an item in this seed (the Carrot Hat, 69): the player's once found.
  EXPECT(SaveVal("pp_Hat", 70) == 0);
  g_level = "Level_201";
  Collection("Hat Collectable", 1, 69);
  EXPECT(Checks().find("Rumbletown: Hat 1") != std::string::npos);
  EXPECT(SaveVal("pp_Hat", 70) == 70);
  EXPECT(SaveVal("pp_Hat", 84) == 0);  // found above, but its item is still to come
  g_level = "Level_213_Tutotial";

  // Played again: this level's box stays away, one not opened yet doesn't, and neither the accolades (an id
  // alone) nor another level take the hat for collected.
  EXPECT(BoxAsks(83) == 1);
  EXPECT(events.macro_used(Macro("Save - Collection Get/Set Internal")) == 1);
  EXPECT(BoxAsks(82) == -1);
  EXPECT(Collection("Hat Collectable", -1, 83) == -1);
  g_level = "Level_201";
  EXPECT(BoxAsks(83) == -1);
  g_level = "Level_213_Tutotial";

  // A hat whose item arrived before its box was opened (the Turban, 65): the hat menu has it, and the box stays
  // until it is opened, for its check.
  EXPECT(Collection("Hat Collectable", -1, 65) == 1);
  EXPECT(BoxAsks(65) == -1);
  EXPECT(Checks().find("Time of the Giants: Hat 2") == std::string::npos);
  Collection("Hat Collectable", 1, 65);
  EXPECT(Checks().find("Time of the Giants: Hat 2") != std::string::npos);
  EXPECT(BoxAsks(65) == 1);

  // A Winged Sapphire: a check, and its "You found a Charm" left out; a Legendary Treasure's stays.
  const uint32_t charm_report = Macro("UI - Theatrical Report - Charm - Create");
  Collection("Fairy Token", 1);
  EXPECT(Checks().find("Time of the Giants: Winged Sapphire") != std::string::npos);
  EXPECT(events.macro_used(charm_report) == 1);
  EXPECT(events.macro_used(charm_report) == 0);
  Collection("Fairy Token", 1);
  Collection("Legendary Treasure ", 1);
  EXPECT(events.macro_used(charm_report) == 0);

  // Those checked stay away on a replay: only when the level's own pickup asks, not the accolades (another
  // level's title) or the Luck-O-Tron's menu (each wheel's id), and only the kinds checked in this chapter.
  constexpr const char* kHere = "Current Adventure Title";
  EXPECT(PickupAsks("Fairy Token", kHere) == 1);
  EXPECT(PickupAsks("Legendary Treasure ", kHere) == 1);
  EXPECT(PickupAsks("Fairy Token", "level progression data") == -1);
  EXPECT(PickupAsks("Story Tablet", kHere) == -1);
  Collection("Story Tablet", 1);
  EXPECT(PickupAsks("Story Tablet", kHere) == 1);
  EXPECT(PickupAsks("Story Tablet", "level progression data") == -1);
  EXPECT(PickupAsks("UpgradeOTron Widget", kHere) == -1);
  Collection("UpgradeOTron Widget", 1);
  EXPECT(PickupAsks("UpgradeOTron Widget", kHere) == 1);
  EXPECT(PickupAsks("UpgradeOTron Widget", kHere, false) == -1);
  EXPECT(PickupAsks("Champion Token", "upgrade minion's name") == -1);
  events.soul_gem("Level_213_Tutotial");
  EXPECT(PickupAsks("Champion Token", "upgrade minion's name") == 1);
  EXPECT(PickupAsks("Champion Token", "other") == -1);
  g_level = "Level_201";
  EXPECT(PickupAsks("Story Tablet", kHere) == -1);
  g_level = "Level_213_Tutotial";

  // The chapter lock: with one Progressive Chapter Unlock, Flynn's "yes" to Chapter 3 (two finished)
  // becomes a "no"; the dialogue's own answer, other dialogues and an open chapter are left alone.
  g_level = "Level_Hub_2_Stage_1";
  const uint32_t yes_no = Macro("Cutscene - Add Scene - Dialogue Yes/No"), dialogue = Structure("dialogue accepted"),
                 copied = Structure("dialogue accepted"), talk = Structure("dialogue accepted"),
                 last_answer = Structure("Dialogue Last YesNo Accepted"), completed = Structure("Levels_Completed");
  // As in the running game: members of cloned structures, named at +8 with their type at +0x1C.
  for (const uint32_t v : {dialogue, copied, talk, last_answer}) Put(v + 0x1C, kIntType);
  Put(completed + 0x1C, 6);
  const auto Answer = [&](const char* question, int32_t yes) {
    const uint32_t param = Variable("yes/no question string", yes_no);
    Put(param + 0x30, Stack(Structure(question)));
    g_events.parameter_bound(param);
    // Other talks store theirs too, before the answer and between the answer and its copy.
    EXPECT(Store(talk, 0) == 0);
    EXPECT(Store(talk, 1) == 1);
    EXPECT(Store(dialogue, 0) == 0);
    EXPECT(Store(copied, 0) == 0);
    EXPECT(Store(last_answer, yes) == yes);
    if (yes) EXPECT(Store(dialogue, yes) == yes);  // the dialogue's own answer stays
    EXPECT(Store(talk, 0) == 0);
    const int32_t left = Store(copied, yes);
    EXPECT(Store(talk, 1) == 1);  // answered: talks after it are left alone
    return left;
  };
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 1);  // the chapters finished not known yet
  EXPECT(Store(completed, 2) == 2);
  const size_t banners = g_banners.size();
  EXPECT(Answer("Flynn_YES/NO_string", 0) == 0);
  EXPECT(g_banners.size() == banners);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
  EXPECT(g_banners.back() == "Rumbletown is locked: needs a Progressive Chapter Unlock");
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);  // asked again, after a "no" too
  EXPECT(Answer("Generic_Skystones_WantToPlay?", 1) == 1);
  { std::ofstream(capped / "items.txt", std::ios::app) << "3\t4\tProgressive Chapter Unlock\tFriend\tSomewhere\t1\n"; }
  bool open = false;
  for (int i = 0; i < 40 && !open; ++i) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    open = Answer("Flynn_YES/NO_string", 1) == 1;
  }
  EXPECT(open);
  EXPECT(Store(completed, 3) == 3);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
  EXPECT(g_banners.back() == "Cutthroat Carnival is locked: needs a Progressive Chapter Unlock");
  EXPECT(Store(completed, 16) == 16);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 1);

  // Every chapter Flynn offers, with the two unlocks of this seed: Chapters 4 to 16 stay locked.
  for (int finished = 3; finished <= 15; ++finished) {
    EXPECT(Store(completed, finished) == finished);
    EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
    EXPECT(g_banners.back().find(" is locked: needs ") != std::string::npos);
  }

  // The shop's rows as its level file lays them out: "return cost", then the two checks for the padlock, which
  // skip 3 and 1 script steps on a "no". A locked row skips none; the next open one has its numbers back.
  const uint32_t row = New(0x700), picture = row + 0x48, icon = row + 0x594;
  Put(row + 0x1C, Text("return cost"));
  for (const uint32_t check : {picture, icon}) {
    Put(check, 0x820DF318u);
    Put(check + 0x1C, row);
  }
  Put(picture + 0x18, 0x00090003u);
  Put(icon + 0x18, 0x00010001u);
  const auto Padlock = [&] { return Get(picture + 0x18) == 0x00090000u && Get(icon + 0x18) == 0x00010000u; };
  const auto NoPadlock = [&] { return Get(picture + 0x18) == 0x00090003u && Get(icon + 0x18) == 0x00010001u; };
  g_ninjini = true;
  std::this_thread::sleep_for(std::chrono::milliseconds(1100));
  EXPECT(Store(row, 700) == 99999);
  EXPECT(Padlock());
  EXPECT(Store(Variable("use cost"), -1) == -1);  // "Unavailable", stored by the padlock's steps
  EXPECT(Store(row, 500) == 500);
  EXPECT(NoPadlock());
  EXPECT(Store(row, 5000) == 99999);
  EXPECT(Padlock());
  EXPECT(Store(row, 99999) == 99999);  // rounded: still the same row
  EXPECT(Padlock());
  // Not the shop's checks: nothing there is changed, the price alone locks.
  EXPECT(Store(row, 500) == 500);
  Put(icon, 0x820DF390u);
  EXPECT(Store(row, 700) == 99999);
  EXPECT(Get(picture + 0x18) == 0x00090003u);
  EXPECT(Get(icon + 0x18) == 0x00010001u);
  Put(icon, 0x820DF318u);
  g_ninjini = false;

  // Upgrades Ninjini already owns: a check for each open tier only; the others once their item arrives.
  g_ninjini = true;
  std::this_thread::sleep_for(std::chrono::milliseconds(1100));  // the mod asks the portal once a second
  EXPECT(Store(Variable("upgrade 1 purchased"), 1) == 1);
  EXPECT(Store(Variable("upgrade 2 purchased"), 1) == 0);
  EXPECT(Store(Variable("upgrade 7a purchased"), 1) == 0);
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 0);
  EXPECT(Checks().find("Ninjini: Upgrade 1") != std::string::npos);
  EXPECT(Checks().find("Ninjini: Upgrade 2") == std::string::npos);
  EXPECT(Checks().find("Ninjini: Upgrade 7") == std::string::npos);
  EXPECT(Checks().find("Ninjini: Soul Gem Upgrade") == std::string::npos);
  { std::ofstream(capped / "items.txt", std::ios::app) << "4\t2\tProgressive Upgrade\tFriend\tSomewhere\t1\n"; }
  for (int i = 0; i < 40 && Store(Variable("upgrade 2 purchased"), 1) != 1; ++i) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
  }
  EXPECT(Checks().find("Ninjini: Upgrade 2") != std::string::npos);
  EXPECT(Checks().find("Ninjini: Upgrade 3") == std::string::npos);

  // Spyro, who has no Soul Gem in Giants: that upgrade is the game's own business, sold and kept on; his
  // other tiers are held as everyone's.
  g_spyro = true;
  std::this_thread::sleep_for(std::chrono::milliseconds(1100));
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 1);
  EXPECT(Store(Variable("use cost"), 4000) == 4000);
  EXPECT(Store(Variable("upgrade 3 purchased"), 1) == 0);
  EXPECT(Store(Variable("use cost"), 900) == 99999);
  // His Earth Pound in this seed, whose slot data is as 0.0.18 made it: its normal price, no padlock. His Wow
  // Pow, Fireslam, then waits for its own item only.
  EXPECT(Store(row, 5000) == 99999);
  EXPECT(Padlock());
  EXPECT(Store(row, 4000) == 4000);
  EXPECT(NoPadlock());
  { std::ofstream(capped / "items.txt", std::ios::app) << "5\t2\tWow Pow (Spyro)\tFriend\tSomewhere\t1\n"; }
  for (int i = 0; i < 40 && Store(row, 5000) != 5000; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(Store(row, 5000) == 5000);
  EXPECT(NoPadlock());
  EXPECT(Store(row, 900) == 99999);
  EXPECT(events.figure_stat_locked(16, 0x1801, GIANTS_MOD_STAT_UPGRADE, 8) == 0);
  EXPECT(events.figure_stat_locked(16, 0x1801, GIANTS_MOD_STAT_UPGRADE, 3) != 0);
  g_spyro = false;
  std::this_thread::sleep_for(std::chrono::milliseconds(1100));
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 0);  // Ninjini's still waits for her gem
  EXPECT(Store(Variable("use cost"), 4000) == 99999);

  // Without a level cap a figure's XP is its own, and awards run.
  const uint32_t award_xp = Macro("Game - Award Experience");
  g_figure_xp = 26000;
  EXPECT(SaveVal("pp_Exp", 26000) == 26000);
  EXPECT(events.macro_used(award_xp) == 0);

  // The portal menu's padlocks: two Progressive Upgrades, the Turban, no Soul Gem and no level cap.
  EXPECT(events.figure_stat_locked != nullptr);
  const auto Locked = [&](int kind, int number) { return events.figure_stat_locked(109, 0x1602, kind, number) != 0; };
  EXPECT(!Locked(GIANTS_MOD_STAT_UPGRADE, 2));
  EXPECT(Locked(GIANTS_MOD_STAT_UPGRADE, 3));
  EXPECT(Locked(GIANTS_MOD_STAT_UPGRADE, 8));
  EXPECT(Locked(GIANTS_MOD_STAT_HAT, 84));
  EXPECT(!Locked(GIANTS_MOD_STAT_HAT, 66));
  EXPECT(!Locked(GIANTS_MOD_STAT_LEVEL, 0));

  // A seed from before the shop hats' own checks: buying one sends nothing, not even a level's hat check,
  // and it is the player's: worn with Hat Cap. One not bought stays off, though 0.0.12 filed a shop hat
  // under its level (the Birthday Hat, id 15, as Rumbletown's Hat 2).
  const fs::path old_seed = root / "user" / "Archipelago" / "seed_3";
  fs::create_directories(old_seed);
  { std::ofstream(old_seed / "items.txt") << "0\t1\tTurban\tFriend\tSomewhere\t0\n"; }
  { std::ofstream(old_seed / "pickups.txt") << "Level_201\t15\tRumbletown: Hat 2\n"; }
  { std::ofstream(root / "user" / "Archipelago" / "session.txt")
        << "folder\tseed_3\nconnected\t1\nplayer\tMe\nslot\t1\nslot_data.hat_cap\t1\nslot_data.level_cap\t1\nslot_data.chapter_unlocks\t2\n"; }
  for (int i = 0; i < 40 && (SaveVal("pp_Hat", 27) != 0 || SaveVal("pp_Hat", 22) != 0 || SaveVal("pp_Hat", 66) != 66); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  g_level = "Level_214_Tutotial_2";
  EXPECT(SaveVal("pp_Hat", 22) == 0);
  Collection("Hat Collectable", 1, 21, "store item def");
  EXPECT(ReadAll(old_seed / "checks.txt").find("Junkyard Isles") == std::string::npos);
  EXPECT(SaveVal("pp_Hat", 22) == 22);
  EXPECT(Collection("Hat Collectable", -1, 21, "item def") == 1);
  EXPECT(SaveVal("pp_Hat", 16) == 16);
  EXPECT(SaveVal("pp_Hat", 71) == 0);

  // The level cap, 5: a figure above it reads as level 5's last XP, one below as it is. The award's own
  // read and write keep the real XP, and at the cap no award runs.
  EXPECT(SaveVal("pp_Exp", 26000) == 8999);
  EXPECT(SaveVal("pp_Exp", 8999) == 8999);
  EXPECT(SaveVal("pp_Exp", 1200) == 1200);
  EXPECT(SaveVal("pp_Money", 26000) == 26000);
  EXPECT(SaveVal("pp_Exp", 26000, false, "joined data") == 26000);
  EXPECT(SaveVal("pp_Exp", 26010, true, "joined data") == 26010);
  EXPECT(SaveVal("pp_Exp", 26000) == 8999);
  EXPECT(events.macro_used(award_xp) == 1);
  g_figure_xp = 8900;
  EXPECT(events.macro_used(award_xp) == 0);
  EXPECT(events.award_after(GIANTS_MOD_AWARD_XP, 500.0, 1.0) == 99.0);
  EXPECT(events.macro_used(award_xp) == 1);
  { std::ofstream(old_seed / "items.txt", std::ios::app) << "1\t2\tLevel Cap Increase\tFriend\tSomewhere\t1\n"; }
  for (int i = 0; i < 40 && SaveVal("pp_Exp", 26000) != 18199; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(SaveVal("pp_Exp", 26000) == 18199);
  EXPECT(events.macro_used(award_xp) == 0);

  // The chapter lock of a seed from 0.0.21 on, with Chapter 2 open in its logic: the first unlock opens
  // Chapter 3, the second Chapter 4 (seed_2 above is an older one, a chapter later each).
  g_level = "Level_Hub_2_Stage_1";
  EXPECT(Store(completed, 1) == 1);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 1);
  EXPECT(Store(completed, 2) == 2);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
  EXPECT(g_banners.back() == "Rumbletown is locked: needs a Progressive Chapter Unlock");
  EXPECT(Store(completed, 3) == 3);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
  EXPECT(g_banners.back() == "Cutthroat Carnival is locked: needs 2 more Progressive Chapter Unlocks");
  { std::ofstream(old_seed / "items.txt", std::ios::app) << "2\t3\tProgressive Chapter Unlock\tFriend\tSomewhere\t1\n"; }
  EXPECT(Store(completed, 2) == 2);
  open = false;
  for (int i = 0; i < 40 && !open; ++i) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    open = Answer("Flynn_YES/NO_string", 1) == 1;
  }
  EXPECT(open);
  EXPECT(Store(completed, 3) == 3);
  EXPECT(Answer("Flynn_YES/NO_string", 1) == 0);
  EXPECT(g_banners.back() == "Cutthroat Carnival is locked: needs a Progressive Chapter Unlock");

  // That seed, from before 0.0.22 and without Upgradesanity, has no upgrade lock, whatever its cap says.
  std::this_thread::sleep_for(std::chrono::milliseconds(1100));
  EXPECT(Store(Variable("use cost"), 500) == 500);
  EXPECT(NoPadlock());  // the last row of the slot before was locked
  EXPECT(Store(row, 700) == 700);
  EXPECT(NoPadlock());
  EXPECT(Store(Variable("upgrade 2 purchased"), 1) == 1);
  EXPECT(!Locked(GIANTS_MOD_STAT_UPGRADE, 2));

  // Without Upgradesanity from 0.0.22 on: the shop and the Upgrade Cap wait for the Progressive Upgrades and
  // the Soul Gem, Wow Pow is left to the game, and nothing owned is a check.
  const fs::path plain = root / "user" / "Archipelago" / "seed_4";
  fs::create_directories(plain);
  { std::ofstream(plain / "items.txt") << "0\t1\tProgressive Upgrade\tFriend\tSomewhere\t1\n"; }
  { std::ofstream(root / "user" / "Archipelago" / "session.txt")
        << "folder\tseed_4\nconnected\t1\nplayer\tMe\nslot\t1\nslot_data.upgradesanity\t0\nslot_data.upgrade_cap\t1\n"
        << "slot_data.upgrade_progression\t0\nslot_data.progressive_upgrades\t1\nslot_data.chapter_unlocks\t2\n"; }
  for (int i = 0; i < 40 && Store(Variable("use cost"), 700) != 99999; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(Store(Variable("use cost"), 500) == 500);
  EXPECT(Store(Variable("use cost"), 700) == 99999);
  EXPECT(Store(Variable("use cost"), 4000) == 99999);
  EXPECT(Store(Variable("use cost"), 5000) == 5000);
  EXPECT(Store(Variable("upgrade 1 purchased"), 1) == 1);
  EXPECT(Store(Variable("upgrade 2 purchased"), 1) == 0);
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 0);
  EXPECT(Store(Variable("wow pow purchased"), 1) == 1);
  EXPECT(!Locked(GIANTS_MOD_STAT_UPGRADE, 1));
  EXPECT(Locked(GIANTS_MOD_STAT_UPGRADE, 2));
  EXPECT(Locked(GIANTS_MOD_STAT_UPGRADE, 8));
  EXPECT(!Locked(GIANTS_MOD_STAT_UPGRADE, 9));
  { std::ofstream(plain / "items.txt", std::ios::app) << "1\t2\tProgressive Upgrade\tFriend\tSomewhere\t1\n2\t3\tSoul Gem (Ninjini)\tFriend\tSomewhere\t1\n"; }
  for (int i = 0; i < 40 && Store(Variable("use cost"), 700) != 700; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(Store(Variable("use cost"), 700) == 700);
  EXPECT(Store(Variable("use cost"), 900) == 99999);
  EXPECT(Store(Variable("use cost"), 4000) == 4000);
  EXPECT(Store(Variable("upgrade 2 purchased"), 1) == 1);
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 1);
  EXPECT(ReadAll(plain / "checks.txt").find("Upgrade") == std::string::npos);
  EXPECT(ReadAll(plain / "checks.txt").find("Wow Pow") == std::string::npos);

  // A chapter restart, with or without a Skylander down: the portal menu is told each time, so everyone is back.
  EXPECT(restarts == 0);
  events.parameter_bound(Variable("just pressed", Macro("Portal - Restart Chapter Confirm")));
  EXPECT(restarts == 1);
  events.macro_used(Macro("Minion - Kill Minion"));
  EXPECT(restarts == 1);
  events.parameter_bound(Variable("just pressed", Macro("Portal - Restart Chapter Confirm")));
  EXPECT(restarts == 2);

  // A seed from 0.0.23 on with Upgradesanity: Spyro's Soul Gem is an item too, and Earth Pound a check.
  const fs::path gems = root / "user" / "Archipelago" / "seed_5";
  fs::create_directories(gems);
  { std::ofstream(gems / "items.txt") << "0\t1\tGold (100)\tFriend\tSomewhere\t0\n"; }
  { std::ofstream(root / "user" / "Archipelago" / "session.txt")
        << "folder\tseed_5\nconnected\t1\nplayer\tMe\nslot\t1\nslot_data.upgradesanity\t1\nslot_data.upgrade_cap\t1\n"
        << "slot_data.upgrade_progression\t0\nslot_data.progressive_upgrades\t1\nslot_data.all_soul_gems\t1\n"; }
  g_ninjini = false;
  g_spyro = true;
  std::this_thread::sleep_for(std::chrono::milliseconds(2000));
  EXPECT(Store(row, 4000) == 99999);
  EXPECT(Padlock());
  EXPECT(events.figure_stat_locked(16, 0x1801, GIANTS_MOD_STAT_UPGRADE, 8) != 0);
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 0);
  EXPECT(ReadAll(gems / "checks.txt").find("Spyro: Soul Gem Upgrade") == std::string::npos);
  { std::ofstream(gems / "items.txt", std::ios::app) << "1\t2\tSoul Gem (Spyro)\tFriend\tSomewhere\t1\n"; }
  for (int i = 0; i < 40 && Store(row, 4000) != 4000; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(100));
  EXPECT(Store(row, 4000) == 4000);
  EXPECT(NoPadlock());
  EXPECT(events.figure_stat_locked(16, 0x1801, GIANTS_MOD_STAT_UPGRADE, 8) == 0);
  EXPECT(Store(Variable("upgrade 8 purchased"), 1) == 1);
  EXPECT(ReadAll(gems / "checks.txt").find("Spyro: Soul Gem Upgrade") != std::string::npos);
  g_spyro = false;

  // Heroic Challenges and Skystones: a check for each first win, from the win itself.
  const auto Sent = [&](const std::string& name) {
    const std::string checks = ReadAll(gems / "checks.txt");
    int n = 0;
    for (size_t at = checks.find(name + "\n"); at != std::string::npos; at = checks.find(name + "\n", at + 1)) ++n;
    return n;
  };
  const auto Count = [&] {
    const std::string checks = ReadAll(gems / "checks.txt");
    return std::count(checks.begin(), checks.end(), '\n');
  };
  auto before = Count();
  g_level = "Challenge_Level_016";
  events.macro_used(Macro("Portal - Set/Clear Heroic Challenge Keep Tag"));  // started, then lost or left
  g_level = "Level_Hub_2_Stage_1";
  events.macro_used(Macro("Game - Replay Success"));  // no challenge's level
  EXPECT(Count() == before);
  g_level = "Challenge_Level_016";
  EXPECT(events.macro_used(Macro("Game - Replay Success")) == 0);  // the game's own reward still runs
  EXPECT(Sent("Heroic Challenge: Arachnid Antechamber") == 1);
  events.macro_used(Macro("Game - Replay Success"));
  EXPECT(Count() == before + 1);
  g_level = "Challenge_Level_055";
  events.macro_used(Macro("Game - Replay Success"));
  EXPECT(Sent("Heroic Challenge: The King's Breech") == 1);

  // Skystones as CardPirate_Template.ai runs them.
  const uint32_t intro = Macro("Card Game - Intro Status"), object = Macro("Card Game - Add Board Object"),
                 play = Macro("Card Game - Start Card Game"), loot = Macro("Determine Loot");
  const uint32_t size = Variable("Board Size", play), best = Variable("% for best move", play),
                 second = Variable("% for second best move", play);
  const uint32_t rare = Variable("Rare Drop Chance", loot), uncommon = Variable("Uncommon Drop Chance", loot),
                 common = Variable("Common Drop Chance", loot);
  const auto Talk = [&] {
    for (int frame = 0; frame < 3; ++frame) events.macro_used(intro);
  };
  const auto Play = [&](int b, int s, int objects = 0) {
    Talk();
    for (int i = 0; i < objects; ++i) events.macro_used(object);
    events.macro_used(play);
    Bind(size, Stack(Variable("size")), 3);
    Bind(best, Stack(Variable("best")), b);
    Bind(second, Stack(Variable("second")), s);
  };
  const auto Win = [&](int c, int u, int r) {
    EXPECT(events.macro_used(loot) == 0);
    EXPECT(Bind(rare, Stack(Variable("rare")), r) == r);  // only read
    Bind(uncommon, Stack(Variable("uncommon")), u);
    Bind(common, Stack(Variable("common")), c);
    events.macro_used(Macro("Cutscene - Play Cutscene"));
  };
  g_level = "Level_205_PirateCards";
  before = Count();
  Play(1, 100);  // lost or left: nothing more runs
  events.macro_used(Macro("Cutscene - Play Cutscene"));
  EXPECT(Count() == before);
  Play(25, 50, 1);
  Win(100, 0, 0);
  EXPECT(Sent("Cutthroat Carnival: Skystones: Bandit") == 1);
  Play(25, 50);
  Win(100, 0, 0);
  EXPECT(Sent("Cutthroat Carnival: Skystones: Chance") == 1);
  Play(25, 50);  // a rematch
  Win(100, 0, 0);
  EXPECT(Count() == before + 2);
  Talk();  // bribed: no match
  Win(100, 0, 0);
  EXPECT(Sent("Cutthroat Carnival: Skystones: Fangs") == 1);
  Play(50, 75, 1);
  Win(0, 100, 0);
  EXPECT(Sent("Cutthroat Carnival: Skystones: Dreadbeard") == 1);
  EXPECT(Count() == before + 4);
  g_level = "Level_211_Final_Level";
  Play(80, 100);
  Win(0, 30, 70);
  EXPECT(Sent("Bringing Order to Chaos!: Skystones: Freebot 002") == 1);
  EXPECT(Sent("Bringing Order to Chaos!: Skystones: Freebot 001") == 0);
  g_level = "Level_215_Enter_Arkus";
  Play(70, 70);
  Win(60, 30, 10);
  EXPECT(Sent("Kaos' Castle: Skystones: Butterworth") == 1);
  g_level = "Level_Hub_2_Stage_3";
  Play(70, 70);
  events.macro_used(loot);  // the numbers of the win never come: the level tells
  events.macro_used(Macro("Cutscene - Play Cutscene"));
  EXPECT(Sent("Dread-Yacht: Skystones: Dreadbeard") == 1);
  g_level = "Level_213_Tutotial";  // nobody plays there
  before = Count();
  Win(70, 30, 0);
  EXPECT(Count() == before);

  events.shutdown();
  // A game from before the padlocks: the mod loads and leaves the field it doesn't have alone.
  GiantsModEvents older{};
  older.size = offsetof(GiantsModEvents, figure_stat_locked);
  EXPECT(init(&host, &older) == 1);
  EXPECT(older.figure_locked && !older.figure_stat_locked);
  older.shutdown();
  std::printf(g_failures ? "%d failures\n" : "all passed\n", g_failures);
  return g_failures ? 1 : 0;
}
