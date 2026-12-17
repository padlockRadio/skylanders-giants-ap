// What the Archipelago code needs from the game, through the code mod interface
// (giants_mod_api.h): the log, guest memory, the current level and the mod's settings. The names
// follow the ones this code used while it was built into GiantsRecomp (REXLOG_*, REXCVAR_*), so the
// game-side files read the same as before.

#pragma once

#include <atomic>
#include <bit>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <format>
#include <string>
#include <string_view>
#include <type_traits>
#include <utility>

#include "giants_mod_api.h"

namespace giantsrecomp::ap {

// The game's table, from GiantsModInit on; null before.
const GiantsModHost* Host();
void SetHost(const GiantsModHost* host);

void Log(int level, const std::string& text);

template <class... Args>
void LogFormat(int level, std::format_string<Args...> format, Args&&... args) {
  Log(level, std::format(format, std::forward<Args>(args)...));
}

// Host address of guest address 0 (null before the game's memory exists).
uint8_t* GuestBase();

// The level the player is in ("" before the first).
std::string CurrentLevel();

// The game's data folder (Documents\Skylanders\Giants or where Core of Light put it).
std::filesystem::path UserDataFolder();

// The folder giantsrecompiled.exe is in (the mods folder's parent), UTF-8; "" before GiantsModInit.
std::string GameFolderUtf8();

// Big-endian guest values, as on the Xbox 360.
template <class T>
T LoadBE(const void* p) {
  static_assert(std::is_integral_v<T>);
  T v;
  std::memcpy(&v, p, sizeof(T));
  if constexpr (std::endian::native == std::endian::little && sizeof(T) > 1) v = std::byteswap(v);
  return v;
}

template <class T>
void StoreBE(void* p, T v) {
  static_assert(std::is_integral_v<T>);
  if constexpr (std::endian::native == std::endian::little && sizeof(T) > 1) v = std::byteswap(v);
  std::memcpy(p, &v, sizeof(T));
}

// An on/off setting, read from the game's giantsrecomp.toml and then the mod's own
// mods\archipelago.toml ("name = true"), the later one winning. Defined at namespace scope; read
// any time, cheaply.
class BoolSetting {
 public:
  BoolSetting(const char* name, bool default_value);
  bool Get() const { return value_.load(std::memory_order_relaxed); }
  const char* name() const { return name_; }
  void Set(bool value) { value_.store(value, std::memory_order_relaxed); }

 private:
  const char* name_;
  std::atomic<bool> value_;
};

// Reads the settings files (GiantsModInit, before anything else).
void LoadSettings(const std::filesystem::path& game_folder, const std::filesystem::path& mod_folder);

}  // namespace giantsrecomp::ap

#define REXLOG_DEBUG(...) ::giantsrecomp::ap::LogFormat(GIANTS_MOD_LOG_DEBUG, __VA_ARGS__)
#define REXLOG_INFO(...) ::giantsrecomp::ap::LogFormat(GIANTS_MOD_LOG_INFO, __VA_ARGS__)
#define REXLOG_WARN(...) ::giantsrecomp::ap::LogFormat(GIANTS_MOD_LOG_WARN, __VA_ARGS__)
#define REXLOG_ERROR(...) ::giantsrecomp::ap::LogFormat(GIANTS_MOD_LOG_ERROR, __VA_ARGS__)

// `description` and `category` are for the reader; the file has no menu of its own.
#define REXCVAR_DEFINE_BOOL(name, default_value, category, description) \
  ::giantsrecomp::ap::BoolSetting g_setting_##name(#name, default_value)
#define REXCVAR_GET(name) (g_setting_##name.Get())
