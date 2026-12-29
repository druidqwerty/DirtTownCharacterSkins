#pragma once
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace dtcs {

struct SkinEntry {
    std::string id;
    std::string name_en;
    std::string name_ru;
    std::string category;
    std::string collection; // Optional curated set, independent of the work category and row order.
    std::string description_en;
    std::string description_ru;
    std::vector<std::pair<std::string, std::string>> summer_garments;
    std::vector<std::pair<std::string, std::string>> winter_garments;
    std::vector<std::pair<std::string, std::string>> garments;
    std::vector<std::pair<std::string, std::string>> textures;
};

struct SkinsCatalog {
    std::string version;
    std::vector<SkinEntry> skins;
    bool loaded_from_file = false;
};

enum class VirtualAssetKind {
    None,
    AvatarToml,
    DtSkinFile
};

// UTF-8 / UTF-16 helpers (KERNEL32.dll only).
std::string Utf8FromWide(std::wstring_view wide);
std::wstring WideFromUtf8(std::string_view utf8);

// Validates UTF-8 (invalid bytes -> U+FFFD) and escapes TOML basic string characters.
std::string EscapeTomlString(std::string_view input);

// Returns true if `id` is a valid skin identifier ([A-Za-z0-9_-], non-empty, <= 64 chars).
bool IsValidSkinId(std::string_view id);

// Parses character_skins/skins.toml content into `out`.
// Tolerates UTF-8 BOM, comments, single/multi-line inline tables, and skips malformed entries safely.
bool ParseSkinsCatalogToml(
    std::string_view content,
    SkinsCatalog& out,
    std::string* errOut = nullptr
);

// Loads <gameDir>\character_skins\skins.toml into `out`.
bool LoadSkinsCatalogFromDir(
    const std::wstring& gameDir,
    SkinsCatalog& out,
    std::string* errOut = nullptr
);

// Generates TOML [[figure.outfit]] blocks for all skins in `catalog`
// (merging summer_garments + winter_garments + garments into deduplicated `garments` and `textures`).
std::string BuildAvatarOutfitsToml(const SkinsCatalog& catalog);

// Injects generated [[figure.outfit]] blocks into `vanillaAvatarToml` strictly before `[photo_camera]`
// (or right after the last [[figure.outfit]] block if `[photo_camera]` is absent).
std::string InjectOutfitsIntoAvatarToml(
    std::string_view vanillaAvatarToml,
    const SkinsCatalog& catalog
);

// Strict validation for relative paths under `avatar/dtskins/`:
// rejects empty, `..`, `.`, `:`, `\`, leading/trailing `/`, `//`, control chars, reserved Windows chars, invalid UTF-8.
bool ValidateSafeDtSkinsRelPath(std::string_view rel);

// Classifies an asset path passed to read_asset / asset_exists.
// Supports pack-relative (`avatar.toml`, `avatar/dtskins/...`), `data/`-prefixed, and `<gameDir>/data/`-prefixed paths.
// For DtSkinFile, `outRelPath` receives the validated path relative to `character_skins/`.
VirtualAssetKind ClassifyAssetPath(
    std::string_view rawPath,
    std::string_view gameDirUtf8,
    std::string& outRelPath
);

// Maps a validated relative path (from ClassifyAssetPath) to `<gameDir>\character_skins\<rel>`.
std::wstring ResolveDtSkinDiskPath(
    const std::wstring& gameDir,
    std::string_view safeRelPath
);

} // namespace dtcs
