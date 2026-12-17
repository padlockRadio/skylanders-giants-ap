// What the Archipelago code needs from the game (host.h).

#include "host.h"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <mutex>
#include <string>
#include <vector>

namespace giantsrecomp::ap {
namespace {

std::atomic<const GiantsModHost*> g_host{nullptr};

// Every BoolSetting, made before main (they are globals), read by LoadSettings.
std::vector<BoolSetting*>& Settings() {
  static std::vector<BoolSetting*> settings;
  return settings;
}

std::string Trim(std::string_view s) {
  size_t a = 0, b = s.size();
  while (a < b && std::isspace(static_cast<unsigned char>(s[a]))) ++a;
  while (b > a && std::isspace(static_cast<unsigned char>(s[b - 1]))) --b;
  return std::string(s.substr(a, b - a));
}

// "name = true" lines of a TOML file; anything else (tables, other values, comments) is left alone.
void ReadFile(const std::filesystem::path& path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) return;
  std::string line;
  while (std::getline(in, line)) {
    const size_t hash = line.find('#');
    if (hash != std::string::npos) line.resize(hash);
    const size_t eq = line.find('=');
    if (eq == std::string::npos) continue;
    const std::string key = Trim(std::string_view(line).substr(0, eq));
    std::string value = Trim(std::string_view(line).substr(eq + 1));
    std::transform(value.begin(), value.end(), value.begin(), [](unsigned char c) { return char(std::tolower(c)); });
    if (value != "true" && value != "false") continue;
    for (BoolSetting* s : Settings()) {
      if (key == s->name()) s->Set(value == "true");
    }
  }
}

}  // namespace

const GiantsModHost* Host() { return g_host.load(std::memory_order_acquire); }
void SetHost(const GiantsModHost* host) { g_host.store(host, std::memory_order_release); }

void Log(int level, const std::string& text) {
  if (const GiantsModHost* host = Host(); host && host->log) host->log(level, text.c_str());
}

uint8_t* GuestBase() {
  const GiantsModHost* host = Host();
  return host && host->guest_base ? host->guest_base() : nullptr;
}

std::string CurrentLevel() {
  const GiantsModHost* host = Host();
  const char* level = host && host->current_level ? host->current_level() : nullptr;
  return level ? std::string(level) : std::string();
}

std::filesystem::path UserDataFolder() {
  const GiantsModHost* host = Host();
  if (!host || !host->user_data_folder) return {};
  const std::string utf8 = host->user_data_folder;
  return std::filesystem::path(std::u8string(utf8.begin(), utf8.end()));
}

std::string GameFolderUtf8() {
  const GiantsModHost* host = Host();
  if (!host || !host->mod_folder) return {};
  const std::string utf8 = host->mod_folder;
  const std::u8string parent =
      std::filesystem::path(std::u8string(utf8.begin(), utf8.end())).parent_path().u8string();
  return std::string(parent.begin(), parent.end());
}

BoolSetting::BoolSetting(const char* name, bool default_value) : name_(name), value_(default_value) {
  Settings().push_back(this);
}

void LoadSettings(const std::filesystem::path& game_folder, const std::filesystem::path& mod_folder) {
  // The game's own settings file first (where these settings lived while the code was built in),
  // then the mod's, which wins.
  ReadFile(game_folder / "giantsrecomp.toml");
  ReadFile(mod_folder / "archipelago.toml");
  for (const BoolSetting* s : Settings()) {
    REXLOG_INFO("Archipelago: setting {} = {}", s->name(), s->Get() ? "true" : "false");
  }
}

}  // namespace giantsrecomp::ap
