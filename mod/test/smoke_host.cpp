// A stand-in for GiantsRecomp: loads archipelago.so/.dll the way the game does, fires a few events
// and checks what the mod wrote (checks.txt), what it asked of the portal and the banners it showed.
// Runs on any machine: `ctest --test-dir mod/build`.

#include <cstdio>
#include <cstdlib>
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
static uint8_t* Base() { return nullptr; }
static int Readable(uint32_t) { return 0; }
static const char* Level() { return "Level_213_Tutotial"; }
static void Banner(const GiantsModTextPart* parts, uint32_t count) {
  std::string s;
  for (uint32_t i = 0; i < count; ++i) s += parts[i].text;
  g_banners.push_back(s);
}
static int Figure(int, uint8_t*) { return 0; }
static void LockChanged() {}
static int FigureXp(int, uint32_t*, uint32_t*) { return 0; }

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
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 275.0);
  EXPECT(events.award_before(GIANTS_MOD_AWARD_GOLD, 25.0, 1.0, 1) == 25.0);  // paid once
  bool banner = false;
  for (const std::string& b : g_banners) banner = banner || b == "Received Gold (250) from Friend";
  EXPECT(banner);
  // Connected: a figure the APWorld lists stays locked until its item arrives.
  EXPECT(events.figure_locked(0xFFFF, 0, 0, why, sizeof(why)) == 1);

  events.shutdown();
  std::printf(g_failures ? "%d failures\n" : "all passed\n", g_failures);
  return g_failures ? 1 : 0;
}
