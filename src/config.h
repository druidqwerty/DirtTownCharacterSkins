#pragma once
#include "skins_catalog.h"

#include <cstddef>
#include <cstdint>
#include <set>
#include <string>
#include <string_view>

namespace dtcs {

constexpr int kVanillaOutfitCount = 4;
constexpr size_t kMaxFavorites = 256;

struct Config {
    std::string selected_skin = "vanilla_0";
    std::set<std::string, std::less<>> favorite_skins;
    bool open_on_start = false;         // Accessibility: show on the first HUD frame instead of requiring F8.
    std::string language = "auto";      // "auto" | "ru" | "en"
    std::string toggle_key = "F8";      // "F7" | "F8" | "F9" | "F10"
    bool show_startup_toast = true;
    bool show_change_toast = true;
    bool loaded_from_file = false;
};

// Parses character_skins_config.toml text into `out`.
bool ParseConfigToml(std::string_view content, Config& out, std::string* errOut = nullptr);

// Serializes Config into clean UTF-8 TOML.
std::string SerializeConfigToml(const Config& cfg);

// Loads <gameDir>\character_skins_config.toml; returns false (with defaults populated) if file missing.
bool LoadConfigFromDir(const std::wstring& gameDir, Config& out, std::string* errOut = nullptr);

// Atomically writes <gameDir>\character_skins_config.toml via .tmp + MoveFileExW.
bool SaveConfigToDir(const std::wstring& gameDir, const Config& cfg, std::string* errOut = nullptr);

// Language auto-detection (KERNEL32 GetUserDefaultUILanguage when language == "auto").
bool ShouldUseRussian(const Config& cfg);

// Canonicalizes language ("auto" | "ru" | "en") and toggle key ("F7" | "F8" | "F9" | "F10").
std::string NormalizeLanguage(std::string_view lang);
std::string NormalizeToggleKey(std::string_view key);
int ToggleKeyToVk(std::string_view key);

// Maps `selected_skin` ("vanilla_0".."vanilla_3", skin id, or legacy numeric index) to outfit index.
int ResolveSelectedOutfitIndex(const Config& cfg, const SkinsCatalog& catalog);

// Maps outfit index (0..3+N) back to canonical skin identifier ("vanilla_0".."vanilla_3" or skin.id).
std::string OutfitIndexToSkinId(int outfitIndex, const SkinsCatalog& catalog);

} // namespace dtcs
