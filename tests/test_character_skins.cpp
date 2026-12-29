#include "aob.h"
#include "config.h"
#include "coop_outfit.h"
#include "logger.h"
#include "skin_sync.h"
#include "skins_catalog.h"
#include "wardrobe_ui.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace {

int g_failures = 0;

#define EXPECT_TRUE(cond, msg)                                                           \
    do {                                                                                 \
        if (!(cond)) {                                                                   \
            std::fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, (msg));       \
            ++g_failures;                                                                \
            return false;                                                                \
        }                                                                                \
    } while (0)

#define EXPECT_EQ_U64(actual, expected, label)                                           \
    do {                                                                                 \
        const uint64_t _a = static_cast<uint64_t>(actual);                               \
        const uint64_t _e = static_cast<uint64_t>(expected);                             \
        if (_a != _e) {                                                                  \
            std::fprintf(stderr, "FAIL [%s:%d]: %s = 0x%llx (expected 0x%llx)\n",        \
                         __FILE__, __LINE__, (label),                                    \
                         static_cast<unsigned long long>(_a),                            \
                         static_cast<unsigned long long>(_e));                           \
            ++g_failures;                                                                \
            return false;                                                                \
        }                                                                                \
    } while (0)

bool ReadWholeFile(const std::wstring& path, std::vector<uint8_t>& out) {
    out.clear();
    HANDLE h = CreateFileW(
        path.c_str(),
        GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        nullptr,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        nullptr
    );
    if (h == INVALID_HANDLE_VALUE) {
        return false;
    }

    LARGE_INTEGER sz{};
    if (!GetFileSizeEx(h, &sz) || sz.QuadPart <= 0) {
        CloseHandle(h);
        return false;
    }

    out.resize(static_cast<size_t>(sz.QuadPart));
    size_t offset = 0;
    while (offset < out.size()) {
        const size_t rem = out.size() - offset;
        const DWORD chunk = rem > 4u * 1024u * 1024u
            ? 4u * 1024u * 1024u
            : static_cast<DWORD>(rem);
        DWORD got = 0;
        if (!ReadFile(h, out.data() + offset, chunk, &got, nullptr) || got == 0) {
            CloseHandle(h);
            out.clear();
            return false;
        }
        offset += static_cast<size_t>(got);
    }

    CloseHandle(h);
    return true;
}

bool RvaToFileOffset(
    const IMAGE_NT_HEADERS64* nt,
    const IMAGE_SECTION_HEADER* sections,
    DWORD rva,
    size_t fileSize,
    size_t& outOffset
) {
    const WORD n = nt->FileHeader.NumberOfSections;
    const uint64_t rva64 = static_cast<uint64_t>(rva);
    for (WORD i = 0; i < n; ++i) {
        const uint64_t secStart = static_cast<uint64_t>(sections[i].VirtualAddress);
        const uint64_t secSpan = static_cast<uint64_t>((std::max)(sections[i].Misc.VirtualSize, sections[i].SizeOfRawData));
        if (rva64 >= secStart && rva64 < secStart + secSpan) {
            const uint64_t delta = rva64 - secStart;
            if (delta >= static_cast<uint64_t>(sections[i].SizeOfRawData)) {
                return false;
            }
            const uint64_t off = static_cast<uint64_t>(sections[i].PointerToRawData) + delta;
            if (off >= static_cast<uint64_t>(fileSize)) {
                return false;
            }
            outOffset = static_cast<size_t>(off);
            return true;
        }
    }
    return false;
}

bool ReadCStringAtRva(
    const std::vector<uint8_t>& img,
    const IMAGE_NT_HEADERS64* nt,
    const IMAGE_SECTION_HEADER* sections,
    DWORD rva,
    std::string& out
) {
    size_t off = 0;
    if (!RvaToFileOffset(nt, sections, rva, img.size(), off)) {
        return false;
    }
    size_t end = off;
    while (end < img.size() && img[end] != 0) {
        ++end;
    }
    if (end >= img.size()) {
        return false;
    }
    out.assign(reinterpret_cast<const char*>(img.data() + off), end - off);
    return true;
}

struct TempDirCleanup {
    std::wstring dir;
    std::vector<std::wstring> files;
    ~TempDirCleanup() {
        for (const std::wstring& f : files) {
            DeleteFileW(f.c_str());
        }
        if (!dir.empty()) {
            RemoveDirectoryW(dir.c_str());
        }
    }
};

// Test 1: skins.toml parsing & 40-skin avatar.toml injection (UTF-8 Cyrillic, multiline tables, corrupt/duplicate resilience)
bool Test1_SkinsCatalogParsing() {
    std::string toml = "\xEF\xBB\xBF# 40 crew outfits catalog\nversion = \"1.1.0\"\n\n";
    static constexpr const char* kCategories[4] = {
        "construction", "heavy_machinery", "specialist", "expedition"
    };

    for (int i = 1; i <= 40; ++i) {
        char buf[640]{};
        _snprintf_s(
            buf, sizeof(buf), _TRUNCATE,
            "[[skin]]\n"
            "id = \"crew_%02d\"\n"
            "name_en = \"Crew Outfit #%02d \\\"Pro\\\"\"\n"
            "name_ru = \"Строитель-монтажник №%02d\"\n"
            "category = \"%s\"\n"
            "summer_garments = { \"avatar/hair.skin\" = \"avatar/dtskins/head_%02d.skin\", \"avatar/boots.skin\" = \"avatar/dtskins/boots_%02d.skin\" }\n"
            "winter_garments = {\n"
            "  \"avatar/beanie.skin\" = \"avatar/dtskins/head_%02d.skin\", # winter head\n"
            "  \"avatar/boots.skin\" = \"avatar/dtskins/boots_%02d.skin\"\n"
            "}\n"
            "textures = { \"avatar/flannel.skin\" = \"avatar/dtskins/flannel_%02d.png\" }\n\n",
            i, i, i, kCategories[(i - 1) % 4], i, i, i, i, i
        );
        toml.append(buf);
    }

    // Append malformed / empty / duplicate entries that must be ignored safely
    toml.append(
        "this is garbage without equals\n"
        "[[skin]]\n"
        "id = \"crew_01\"\n" // duplicate id -> ignored
        "name_en = \"Duplicate\"\n"
        "[[skin]]\n"
        "id = \"bad id with spaces\"\n" // invalid id -> ignored
        "name_en = \"Invalid\"\n"
        "[[skin]]\n"
        "name_en = \"Missing ID\"\n"
    );

    dtcs::SkinsCatalog cat{};
    std::string err;
    EXPECT_TRUE(dtcs::ParseSkinsCatalogToml(toml, cat, &err), "ParseSkinsCatalogToml should succeed");
    EXPECT_TRUE(cat.version == "1.1.0", "catalog version mismatch");
    EXPECT_EQ_U64(cat.skins.size(), 40, "expected exactly 40 valid unique skins");
    EXPECT_TRUE(cat.skins[0].id == "crew_01", "first skin id");
    EXPECT_TRUE(cat.skins[0].name_en == "Crew Outfit #01 \"Pro\"", "escaped quotes in name_en");
    EXPECT_TRUE(cat.skins[0].name_ru == "Строитель-монтажник №01", "UTF-8 Cyrillic name_ru");
    EXPECT_TRUE(cat.skins[0].category == "construction", "skin 1 category");
    EXPECT_TRUE(cat.skins[39].id == "crew_40", "40th skin id");
    EXPECT_TRUE(cat.skins[39].name_ru == "Строитель-монтажник №40", "40th skin UTF-8 Cyrillic name_ru");
    EXPECT_TRUE(cat.skins[39].category == "expedition", "40th skin category");
    EXPECT_EQ_U64(cat.skins[0].summer_garments.size(), 2, "summer_garments count");
    EXPECT_EQ_U64(cat.skins[0].winter_garments.size(), 2, "winter_garments count (multiline)");
    EXPECT_EQ_U64(cat.skins[0].textures.size(), 1, "textures count");

    size_t catCounts[4]{};
    for (const dtcs::SkinEntry& s : cat.skins) {
        for (size_t c = 0; c < 4; ++c) {
            if (s.category == kCategories[c]) {
                ++catCounts[c];
                break;
            }
        }
    }
    for (size_t c = 0; c < 4; ++c) {
        EXPECT_EQ_U64(catCounts[c], 10, "expected 10 skins per category");
    }

    // Verify 40-skin avatar.toml injection (3 vanilla + 40 custom = 43 [[figure.outfit]] blocks = 44 total outfits)
    const std::string vanillaAvatar =
        "[figure]\n"
        "file = \"avatar/bare_body.skin\"\n"
        "[[figure.outfit]]\n"
        "textures = { \"avatar/flannel.skin\" = \"avatar/flannel_white.png\" }\n"
        "[[figure.outfit]]\n"
        "textures = { \"avatar/flannel.skin\" = \"avatar/flannel_green.png\" }\n"
        "[[figure.outfit]]\n"
        "garments = { \"avatar/flannel.skin\" = \"avatar/hoodie.skin\" }\n"
        "[photo_camera]\n"
        "take_clip = \"Camera_Take\"\n";
    const std::string injected40 = dtcs::InjectOutfitsIntoAvatarToml(vanillaAvatar, cat);
    const size_t posPhoto40 = injected40.find("[photo_camera]");
    const size_t posHead40 = injected40.find("avatar/dtskins/head_40.skin");
    EXPECT_TRUE(posPhoto40 != std::string::npos, "[photo_camera] preserved in 40-skin injection");
    EXPECT_TRUE(posHead40 != std::string::npos && posHead40 < posPhoto40, "40th skin inserted before [photo_camera]");
    size_t injectedBlocks = 0;
    size_t scanPos = 0;
    while ((scanPos = injected40.find("[[figure.outfit]]", scanPos)) != std::string::npos) {
        ++injectedBlocks;
        scanPos += 17;
    }
    EXPECT_EQ_U64(injectedBlocks, 43, "3 vanilla + 40 custom [[figure.outfit]] blocks (44 total outfits)");

    std::printf("PASS: Test 1 (skins.toml parser + 40-skin avatar.toml injection: 44 total outfits, UTF-8 Cyrillic, multiline tables, guards)\n");
    return true;
}

// Test 2: avatar.toml [[figure.outfit]] generation & strict insertion before [photo_camera]
bool Test2_AvatarTomlInjectionAndEscaping() {
    const std::string skinsToml =
        "version = \"1.0.0\"\n"
        "[[skin]]\n"
        "id = \"site_foreman\"\n"
        "name_en = \"Site Foreman\"\n"
        "name_ru = \"Бригадир\"\n"
        "category = \"construction\"\n"
        "summer_garments = { \"avatar/hair.skin\" = \"avatar/dtskins/head_01.skin\", \"avatar/boots.skin\" = \"avatar/dtskins/boots_01.skin\" }\n"
        "winter_garments = { \"avatar/beanie.skin\" = \"avatar/dtskins/head_01.skin\", \"avatar/boots.skin\" = \"avatar/dtskins/boots_01.skin\" }\n"
        "textures = { \"avatar/flannel.skin\" = \"avatar/dtskins/flannel_01.png\" }\n"
        "[[skin]]\n"
        "id = \"texture_only\"\n"
        "name_en = \"Texture Only\"\n"
        "textures = { \"avatar/puffer.skin\" = \"avatar/dtskins/puffer_02.png\" }\n";

    dtcs::SkinsCatalog cat{};
    EXPECT_TRUE(dtcs::ParseSkinsCatalogToml(skinsToml, cat), "parse 2 test skins");
    EXPECT_EQ_U64(cat.skins.size(), 2, "2 skins loaded");

    const std::string vanillaAvatar =
        "[figure]\n"
        "file = \"avatar/bare_body.skin\"\n"
        "[[figure.outfit]]\n"
        "textures = { \"avatar/flannel.skin\" = \"avatar/flannel_white.png\" }\n"
        "[[figure.outfit]]\n"
        "textures = { \"avatar/flannel.skin\" = \"avatar/flannel_green.png\" }\n"
        "[[figure.outfit]]\n"
        "garments = { \"avatar/flannel.skin\" = \"avatar/hoodie.skin\" }\n"
        "textures = { \"avatar/beanie.skin\" = \"avatar/beanie_black.png\" }\n"
        "[photo_camera]\n"
        "take_clip = \"Camera_Take\"\n";

    const std::string injected = dtcs::InjectOutfitsIntoAvatarToml(vanillaAvatar, cat);

    // 1. [photo_camera] must remain present and AFTER our injected outfits
    const size_t posPhoto = injected.find("[photo_camera]");
    const size_t posHead01 = injected.find("avatar/dtskins/head_01.skin");
    const size_t posPuffer02 = injected.find("avatar/dtskins/puffer_02.png");
    EXPECT_TRUE(posPhoto != std::string::npos, "[photo_camera] preserved");
    EXPECT_TRUE(posHead01 != std::string::npos && posHead01 < posPhoto, "custom skin #1 inserted before [photo_camera]");
    EXPECT_TRUE(posPuffer02 != std::string::npos && posPuffer02 < posPhoto, "custom skin #2 inserted before [photo_camera]");

    // 2. Overlapping key "avatar/boots.skin" from summer + winter must be deduplicated (only 1 occurrence in outfit #1)
    const size_t firstBoots = injected.find("\"avatar/boots.skin\"");
    EXPECT_TRUE(firstBoots != std::string::npos, "boots key present");
    const size_t secondBoots = injected.find("\"avatar/boots.skin\"", firstBoots + 1);
    EXPECT_TRUE(secondBoots == std::string::npos, "overlapping summer/winter key must be deduplicated");

    // 3. Total [[figure.outfit]] count == 3 vanilla + 2 custom == 5
    size_t outfitCount = 0;
    size_t searchPos = 0;
    while ((searchPos = injected.find("[[figure.outfit]]", searchPos)) != std::string::npos) {
        ++outfitCount;
        searchPos += 17;
    }
    EXPECT_EQ_U64(outfitCount, 5, "3 vanilla + 2 custom [[figure.outfit]] blocks");

    // 4. Fallback insertion when [photo_camera] is absent
    const std::string noPhotoAvatar =
        "[figure]\n"
        "[[figure.outfit]]\n"
        "textures = { \"avatar/beanie.skin\" = \"avatar/beanie_black.png\" }\n"
        "[look_back]\n"
        "from_deg = 100\n";
    const std::string injectedFallback = dtcs::InjectOutfitsIntoAvatarToml(noPhotoAvatar, cat);
    const size_t fbHead = injectedFallback.find("avatar/dtskins/head_01.skin");
    const size_t fbLook = injectedFallback.find("[look_back]");
    EXPECT_TRUE(fbHead != std::string::npos && fbLook != std::string::npos && fbHead < fbLook,
                "fallback insertion must place outfits right after last [[figure.outfit]] before [look_back]");

    // 5. TOML string escaping + invalid UTF-8 sanitization
    const std::string esc = dtcs::EscapeTomlString("A\"B\\C\n\t\x01\xFF");
    EXPECT_TRUE(esc == "A\\\"B\\\\C\\n\\t\\u0001\xEF\xBF\xBD", "EscapeTomlString mismatch");

    std::printf("PASS: Test 2 (avatar.toml outfit generation, deduplication, strict pre-[photo_camera] insertion, escaping)\n");
    return true;
}

// Test 3: Path security against traversal (.., :, \, control chars, unrelated absolute dirs)
bool Test3_VirtualAssetPathSecurity() {
    const std::string gameDir = "G:\\Steam\\steamapps\\common\\Dirt Town";
    std::string rel;

    // Valid avatar.toml forms
    EXPECT_TRUE(dtcs::ClassifyAssetPath("avatar.toml", gameDir, rel) == dtcs::VirtualAssetKind::AvatarToml,
                "bare avatar.toml");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("data/avatar.toml", gameDir, rel) == dtcs::VirtualAssetKind::AvatarToml,
                "data/avatar.toml");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("./data/avatar.toml", gameDir, rel) == dtcs::VirtualAssetKind::AvatarToml,
                "./data/avatar.toml");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("G:\\Steam\\steamapps\\common\\Dirt Town\\data\\avatar.toml", gameDir, rel) ==
                    dtcs::VirtualAssetKind::AvatarToml,
                "absolute gameDir/data/avatar.toml");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("g:/steam/steamapps/common/dirt town/data/avatar.toml", gameDir, rel) ==
                    dtcs::VirtualAssetKind::AvatarToml,
                "case-insensitive forward-slash gameDir/data/avatar.toml");

    // Valid avatar/dtskins/ forms
    EXPECT_TRUE(dtcs::ClassifyAssetPath("avatar/dtskins/head_01.skin", gameDir, rel) == dtcs::VirtualAssetKind::DtSkinFile &&
                    rel == "head_01.skin",
                "bare avatar/dtskins/head_01.skin");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("data/avatar/dtskins/flannel_01.png", gameDir, rel) == dtcs::VirtualAssetKind::DtSkinFile &&
                    rel == "flannel_01.png",
                "data/avatar/dtskins/flannel_01.png");
    EXPECT_TRUE(dtcs::ClassifyAssetPath("G:\\Steam\\steamapps\\common\\Dirt Town\\data/avatar/dtskins/sub/tex_02.png", gameDir, rel) ==
                    dtcs::VirtualAssetKind::DtSkinFile && rel == "sub/tex_02.png",
                "absolute gameDir/data/avatar/dtskins/sub/tex_02.png");

    // Rejected traversal & malformed paths
    static constexpr const char* kBadPaths[] = {
        "avatar/dtskins/../dirttown.exe",
        "avatar/dtskins/sub/../../secret.txt",
        "data/avatar/dtskins/../avatar.toml",
        "avatar/dtskins/C:evil.png",
        "avatar/dtskins/foo:bar.png",
        "avatar/dtskins/sub\\evil.png",
        "avatar/dtskins/\\evil.png",
        "avatar/dtskins/",
        "avatar/dtskins/.",
        "avatar/dtskins/..",
        "avatar/dtskins//double.png",
        "avatar/dtskins/trailing/",
        "avatar/dtskins/bad*name.png",
        "avatar/dtskins/bad?name.png",
        "C:\\OtherDir\\data\\avatar/dtskins/head_01.skin",
        "C:\\OtherDir\\data\\avatar.toml",
        "avatar/flannel.skin",
        "shop.toml"
    };
    for (const char* bad : kBadPaths) {
        rel.clear();
        const auto k = dtcs::ClassifyAssetPath(bad, gameDir, rel);
        if (k != dtcs::VirtualAssetKind::None) {
            std::fprintf(stderr, "FAIL: expected None for path '%s'\n", bad);
            ++g_failures;
            return false;
        }
    }

    const std::wstring diskPath = dtcs::ResolveDtSkinDiskPath(L"G:\\Steam\\steamapps\\common\\Dirt Town", "sub/tex_02.png");
    EXPECT_TRUE(diskPath == L"G:\\Steam\\steamapps\\common\\Dirt Town\\character_skins\\sub\\tex_02.png",
                "ResolveDtSkinDiskPath output");
    EXPECT_TRUE(dtcs::ResolveDtSkinDiskPath(L"G:\\Steam\\steamapps\\common\\Dirt Town", "../escape.png").empty(),
                "ResolveDtSkinDiskPath rejects traversal");

    std::printf("PASS: Test 3 (Virtual asset path classification & traversal security)\n");
    return true;
}

// Test 4: character_skins_config.toml atomic save/load round-trip & outfit resolution
bool Test4_ConfigRoundTripAndResolution() {
    wchar_t tempRoot[MAX_PATH]{};
    const DWORD n = GetTempPathW(MAX_PATH, tempRoot);
    EXPECT_TRUE(n > 0 && n < MAX_PATH, "GetTempPathW");

    const std::wstring testDir = std::wstring(tempRoot) + L"dtcs_test_" + std::to_wstring(GetCurrentProcessId());
    EXPECT_TRUE(CreateDirectoryW(testDir.c_str(), nullptr), "test directory must be new");
    const std::wstring cfgPath = testDir + L"\\character_skins_config.toml";
    const std::wstring tmpPath = cfgPath + L".tmp";
    TempDirCleanup cleanup{ testDir, { cfgPath, tmpPath } };

    dtcs::Config orig{};
    orig.selected_skin = "site_foreman";
    orig.favorite_skins = { "site_foreman", "vanilla_0", "not-installed" };
    orig.open_on_start = true;
    orig.language = "ru";
    orig.toggle_key = "F9";
    orig.show_startup_toast = false;
    orig.show_change_toast = true;

    std::string err;
    EXPECT_TRUE(dtcs::SaveConfigToDir(testDir, orig, &err), "SaveConfigToDir atomic write");
    EXPECT_TRUE(GetFileAttributesW(tmpPath.c_str()) == INVALID_FILE_ATTRIBUTES, ".tmp file cleaned up after rename");

    HANDLE sentinel = CreateFileW(tmpPath.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    EXPECT_TRUE(sentinel != INVALID_HANDLE_VALUE, "create unrelated temp file");
    CloseHandle(sentinel);
    EXPECT_TRUE(dtcs::SaveConfigToDir(testDir, orig, &err), "save despite existing .tmp");
    EXPECT_TRUE(GetFileAttributesW(tmpPath.c_str()) != INVALID_FILE_ATTRIBUTES, "unrelated .tmp preserved");
    HANDLE guard = CreateFileW(cfgPath.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    EXPECT_TRUE(guard != INVALID_HANDLE_VALUE, "lock destination against rename");
    dtcs::Config changed = orig;
    changed.selected_skin = "vanilla_2";
    const bool overwritten = dtcs::SaveConfigToDir(testDir, changed, &err);
    CloseHandle(guard);
    EXPECT_TRUE(!overwritten && !err.empty(), "failed replace must report error and preserve original");

    dtcs::Config loaded{};
    EXPECT_TRUE(dtcs::LoadConfigFromDir(testDir, loaded, &err), "LoadConfigFromDir");
    EXPECT_TRUE(loaded.loaded_from_file, "loaded_from_file flag");
    EXPECT_TRUE(loaded.selected_skin == "site_foreman", "selected_skin round-trip");
    EXPECT_TRUE(loaded.language == "ru", "language round-trip");
    EXPECT_TRUE(loaded.favorite_skins == orig.favorite_skins && loaded.open_on_start, "favorites and accessibility flag on disk");
    dtcs::Config legacy{};
    EXPECT_TRUE(dtcs::ParseConfigToml("selected_skin = 'road_crew'\ntoggle_key = 'F10'\n", legacy) &&
                legacy.favorite_skins.empty() && !legacy.open_on_start && legacy.selected_skin == "road_crew" &&
                legacy.toggle_key == "F10", "v1.2 config keeps selection and controls");
    EXPECT_TRUE(dtcs::ParseConfigToml("[settings]\nfavorite_skins = [\"vanilla_3\", 'road_crew', 'road_crew', 'bad/id', \"\", 0, 'missing',] # test\n", legacy) &&
                legacy.favorite_skins.size() == 3 && legacy.favorite_skins.count("missing") &&
                legacy.favorite_skins.count("vanilla_3") && legacy.favorite_skins.count("road_crew"),
                "favorites deduplicate, retain unmatched IDs and discard malformed entries");
    EXPECT_TRUE(dtcs::ShouldUseRussian(loaded), "ShouldUseRussian(ru)");
    EXPECT_TRUE(loaded.toggle_key == "F9", "toggle_key round-trip");
    EXPECT_EQ_U64(dtcs::ToggleKeyToVk(loaded.toggle_key), 0x78ULL, "F9 VK code");
    EXPECT_TRUE(!loaded.show_startup_toast, "show_startup_toast round-trip");
    EXPECT_TRUE(loaded.show_change_toast, "show_change_toast round-trip");

    // Outfit index resolution across vanilla_0..3, custom skin id, numeric indices, and invalid fallback
    dtcs::SkinsCatalog cat{};
    EXPECT_TRUE(dtcs::ParseSkinsCatalogToml(
        "version = \"1.0.0\"\n"
        "[[skin]]\nid = \"site_foreman\"\nname_en = \"Site Foreman\"\n"
        "[[skin]]\nid = \"arctic_scout\"\nname_en = \"Arctic Scout\"\n",
        cat
    ), "parse mini catalog");

    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 4ULL, "site_foreman -> index 4");
    loaded.selected_skin = "arctic_scout";
    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 5ULL, "arctic_scout -> index 5");
    loaded.selected_skin = "vanilla_3";
    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 3ULL, "vanilla_3 -> index 3");
    loaded.selected_skin = "5";
    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 5ULL, "numeric '5' -> index 5");
    loaded.selected_skin = "999";
    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 5ULL, "numeric '999' clamped to totalOutfits-1");
    loaded.selected_skin = "nonexistent_skin";
    EXPECT_EQ_U64(dtcs::ResolveSelectedOutfitIndex(loaded, cat), 0ULL, "unknown id falls back to vanilla 0");

    EXPECT_TRUE(dtcs::OutfitIndexToSkinId(0, cat) == "vanilla_0", "index 0 -> vanilla_0");
    EXPECT_TRUE(dtcs::OutfitIndexToSkinId(3, cat) == "vanilla_3", "index 3 -> vanilla_3");
    EXPECT_TRUE(dtcs::OutfitIndexToSkinId(4, cat) == "site_foreman", "index 4 -> site_foreman");
    EXPECT_TRUE(dtcs::OutfitIndexToSkinId(5, cat) == "arctic_scout", "index 5 -> arctic_scout");

    // Normalization of invalid keys/languages
    EXPECT_TRUE(dtcs::NormalizeLanguage("DE") == "auto", "invalid language normalizes to auto");
    EXPECT_TRUE(dtcs::NormalizeToggleKey("F12") == "F8", "invalid toggle_key normalizes to F8");
    EXPECT_TRUE(dtcs::NormalizeToggleKey("f10") == "F10", "lowercase f10 normalizes to F10");

    EXPECT_TRUE(dtcs::ParseConfigToml("favorite_skins = [ # favorites\r\n  'vanilla_1',\n\n # saved looks\n \"road_crew\",\n]\nopen_on_start = true\n", legacy) &&
                legacy.favorite_skins.size() == 2 && legacy.favorite_skins.count("road_crew") && legacy.open_on_start,
                "multi-line array preserves quoted IDs, trailing comma, CRLF and comments");
    std::string many = "favorite_skins = [";
    for (size_t i = 0; i < dtcs::kMaxFavorites + 20; ++i) many += "'entry_" + std::to_string(i) + "',";
    many += "]\n";
    EXPECT_TRUE(dtcs::ParseConfigToml(many, legacy) && legacy.favorite_skins.size() == dtcs::kMaxFavorites,
                "bounded favorites array");
    EXPECT_TRUE(dtcs::ParseConfigToml("favorite_skins = [\"road_crew\"\nopen_on_start = true\n", legacy) &&
                legacy.favorite_skins.empty() && legacy.open_on_start, "truncated array cannot consume unrelated settings");
    std::printf("PASS: Test 4 (character_skins_config.toml atomic round-trip & outfit resolution)\n");
    return true;
}

// Test 5: AOB Scanner (synthetic PE + synthetic hud_overlay E9 trampoline + live dirttown.exe when present)
bool Test5_AobVerificationAndE9Compat(const std::wstring& exePath) {
    // 5a. Synthetic PE header rejection checks
    {
        dtcs::ResolvedTargets bad{};
        std::string diag;
        EXPECT_TRUE(!dtcs::ResolveTargetsFromModule(0, bad, &diag), "null moduleBase must fail");

        std::vector<uint8_t> synth(0x4000, 0);
        const uintptr_t synthBase = reinterpret_cast<uintptr_t>(synth.data());
        auto* sDos = reinterpret_cast<IMAGE_DOS_HEADER*>(synth.data());
        sDos->e_magic = IMAGE_DOS_SIGNATURE;
        sDos->e_lfanew = 0x80;
        auto* sNt = reinterpret_cast<IMAGE_NT_HEADERS64*>(synth.data() + 0x80);
        sNt->Signature = IMAGE_NT_SIGNATURE;
        sNt->FileHeader.NumberOfSections = 1;
        sNt->FileHeader.SizeOfOptionalHeader = sizeof(IMAGE_OPTIONAL_HEADER64);
        sNt->OptionalHeader.Magic = IMAGE_NT_OPTIONAL_HDR64_MAGIC;
        sNt->OptionalHeader.SizeOfImage = 0x2000;
        auto* sSec = IMAGE_FIRST_SECTION(sNt);
        std::memcpy(sSec[0].Name, ".text", 5);
        sSec[0].VirtualAddress = 0x1000;
        sSec[0].Misc.VirtualSize = 0x3000; // exceeds SizeOfImage
        EXPECT_TRUE(!dtcs::ResolveTargetsFromModule(synthBase, bad, &diag), ".text exceeding SizeOfImage must fail");
    }

    // 5b. Synthetic hud_overlay E9 trampoline test (runs ALWAYS, even in CI without dirttown.exe!)
    {
        dtcs::ResolvedTargets uiOut{};
        std::string uiDiag;
        EXPECT_TRUE(!dtcs::ResolveUiTargetsFromText(nullptr, 0, 0x140001000ULL, uiOut, &uiDiag),
                    "null UI buffer must fail");

        std::vector<uint8_t> synthText(0x2000, 0xCCu);
        auto writeBytes = [&](size_t off, const std::vector<uint8_t>& bytes) {
            std::memcpy(synthText.data() + off, bytes.data(), bytes.size());
        };

        // hud_overlay at +0x100: 16-byte prologue (sub rsp, 0x3a8) + body anchor at +0x152
        constexpr size_t kHudOff = 0x100;
        writeBytes(kHudOff, {
            0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
            0x55, 0x57, 0x56, 0x53, 0x48, 0x81, 0xEC, 0xA8
        });
        writeBytes(kHudOff + 0x52, {
            0xC5, 0x78, 0x11, 0xAC, 0x24, 0x70, 0x03, 0x00, 0x00,
            0xC5, 0x78, 0x11, 0xB4, 0x24, 0x80, 0x03, 0x00, 0x00,
            0xC5, 0x78, 0x11, 0xBC, 0x24, 0x90, 0x03, 0x00, 0x00,
            0x48, 0x89, 0xCB
        });
        // show_toast + 17 ImGui 1.92.9 patterns spaced cleanly inside synthText
        writeBytes(0x200, { 0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x81,0xEC,0xB8,0x00,0x00,0x00,0x48,0x89,0xCE,0x48,0x8B,0x0A,0x48,0x89,0xD0 });
        writeBytes(0x300, {
            0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x81,0xEC,0xF8,0x01,0x00,0x00,
            0x0F,0x11,0xB4,0x24,0x50,0x01,0x00,0x00, 0x0F,0x11,0xBC,0x24,0x60,0x01,0x00,0x00,
            0x44,0x0F,0x11,0x84,0x24,0x70,0x01,0x00,0x00, 0x44,0x0F,0x11,0x8C,0x24,0x80,0x01,0x00,0x00,
            0x44,0x0F,0x11,0x94,0x24,0x90,0x01,0x00,0x00, 0x44,0x0F,0x11,0x9C,0x24,0xA0,0x01,0x00,0x00,
            0x44,0x0F,0x11,0xA4,0x24,0xB0,0x01,0x00,0x00, 0x44,0x0F,0x11,0xAC,0x24,0xC0,0x01,0x00,0x00,
            0x44,0x0F,0x11,0xB4,0x24,0xD0,0x01,0x00,0x00, 0x44,0x0F,0x11,0xBC,0x24,0xE0,0x01,0x00,0x00,
            0x48,0x8B,0x35,0x11,0x22,0x33,0x44
        });
        writeBytes(0x400, { 0x57,0x56,0x53,0x48,0x83,0xEC,0x30,0x48,0x8B,0x1D,0x01,0x02,0x03,0x04,0x48,0x63,0xB3,0xF0,0x15,0x00,0x00 });
        writeBytes(0x480, { 0x41,0x57,0x41,0x56,0x57,0x56,0x53,0x48,0x81,0xEC,0x90,0x00,0x00,0x00,0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x45,0x31,0xD2,0x48,0x8B,0x18,0x4C,0x8B,0x8B,0x20,0x16,0x00,0x00,0x48,0x89,0xCE,0x41,0xC6,0x81,0x0B,0x01,0x00,0x00,0x01 });
        writeBytes(0x500, { 0x48,0x8B,0x15,0x01,0x02,0x03,0x04,0x48,0x8B,0x82,0x20,0x16,0x00,0x00,0x80,0xB8,0x0E,0x01,0x00,0x00,0x00,0x0F,0x85,0x11,0x22,0x33,0x44,0x66,0x0F,0xEF,0xD2,0xF3,0x0F,0x10,0x98,0x64,0x01,0x00,0x00 });
        writeBytes(0x580, { 0x56,0x53,0x48,0x83,0xEC,0x48,0x48,0x89,0xD3,0x48,0x8D,0x74,0x24,0x70,0x48,0x89,0xCA });
        writeBytes(0x600, { 0x41,0x56,0x57,0x56,0x53,0x48,0x83,0xEC,0x58,0x4C,0x8B,0x0D,0x01,0x02,0x03,0x04,0x48,0x63,0xD9 });
        writeBytes(0x680, { 0x48,0x83,0xEC,0x38,0x4C,0x8B,0x05,0x01,0x02,0x03,0x04,0x45,0x8B,0x90,0x10,0x21,0x00,0x00 });
        writeBytes(0x700, { 0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x48,0x8B,0x09,0x83,0x88,0x58,0x20,0x00,0x00,0x01 });
        writeBytes(0x780, { 0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x48,0x8B,0x09,0x83,0x88,0x58,0x20,0x00,0x00,0x02,0x48,0x89,0x88,0x7C,0x20,0x00,0x00,0xB9,0x01,0x00,0x00,0x00 });
        writeBytes(0x800, { 0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x83,0xEC,0x40,0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x48,0x8B,0xB0,0x20,0x16,0x00,0x00,0x48,0x8B,0x86,0x50,0x01,0x00,0x00,0xC6,0x86,0x0B,0x01,0x00,0x00,0x01,0x48,0x89,0xD7,0x48,0x63,0x96,0x48,0x01,0x00,0x00 });
        writeBytes(0x880, { 0x57,0x56,0x53,0x48,0x81,0xEC,0xA0,0x00,0x00,0x00,0x0F,0x11,0x74,0x24,0x60,0x0F,0x11,0x7C,0x24,0x70,0x44,0x0F,0x11,0x84,0x24,0x80,0x00,0x00,0x00 });
        writeBytes(0x900, { 0x57,0x56,0x53,0x48,0x83,0xEC,0x20,0x48,0x8B,0x35,0x01,0x02,0x03,0x04,0x48,0x8B,0xBE,0x20,0x16,0x00,0x00 });
        writeBytes(0x980, { 0x56,0x53,0x48,0x83,0xEC,0x38,0x48,0x89,0x54,0x24,0x58,0x48,0x89,0xCB,0x48,0x8D,0x74,0x24,0x58 });
        constexpr size_t kPushIdOff = 0xA00;
        writeBytes(kPushIdOff, {
            0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x30,
            0x48, 0x8B, 0x05, 0x01, 0x02, 0x03, 0x04,
            0x48, 0x8B, 0x98, 0x20, 0x16, 0x00, 0x00,
            0x48, 0x63, 0x93, 0x48, 0x01, 0x00, 0x00,
            0x48, 0x8B, 0x83, 0x50, 0x01, 0x00, 0x00,
            0x44, 0x8B, 0x44, 0x90, 0xFC,
            0x48, 0x89, 0xD6,
            0x31, 0xD2,
            0x48, 0x89, 0xCF,
            0xE8, 0x11, 0x22, 0x33, 0x44,
            0x41, 0x89, 0xC2
        });
        writeBytes(0xA80, { 0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x48,0x8B,0x90,0x20,0x16,0x00,0x00,0x8B,0x82,0x48,0x01,0x00,0x00,0x83,0xF8,0x01,0x7E,0x0F });
        writeBytes(0xB00, { 0x48,0x8B,0x05,0x01,0x02,0x03,0x04,0x48,0x83,0xC0,0x30,0xC3,0x0F,0x1F,0x40,0x00 });
        writeBytes(0xB80, { 0x48,0x83,0xEC,0x48,0x4C,0x8B,0x0D,0x01,0x02,0x03,0x04,0x45,0x84,0xC0,0x74,0x43,0x48,0x85,0xD2,0x0F,0x84,0xB7,0x00,0x00 });

        constexpr uintptr_t kSynthVA = 0x140001000ULL;
        EXPECT_TRUE(dtcs::ResolveUiTargetsFromText(synthText.data(), synthText.size(), kSynthVA, uiOut, &uiDiag),
                    "synthetic unmodified UI resolution must succeed");
        EXPECT_TRUE(uiOut.ui_targets_resolved && !uiOut.hud_overlay_already_hooked && !uiOut.imgui_push_id_str_already_hooked,
                    "synthetic unmodified hud_overlay + imgui_push_id_str flags");
        EXPECT_EQ_U64(uiOut.hud_overlay, kSynthVA + kHudOff, "synthetic hud_overlay VA");
        EXPECT_EQ_U64(uiOut.imgui_push_id_str, kSynthVA + kPushIdOff, "synthetic imgui_push_id_str VA");

        // Patch bytes [0..4] on BOTH hud_overlay AND imgui_push_id_str with 5-byte E9 JMP trampolines
        // (simulating VERSION.dll Mod Economy loaded before dxgi.dll UI scan)
        synthText[kHudOff + 0] = 0xE9u;
        synthText[kHudOff + 1] = 0xDEu;
        synthText[kHudOff + 2] = 0xADu;
        synthText[kHudOff + 3] = 0xBEu;
        synthText[kHudOff + 4] = 0xEFu;
        synthText[kPushIdOff + 0] = 0xE9u;
        synthText[kPushIdOff + 1] = 0x55u;
        synthText[kPushIdOff + 2] = 0x66u;
        synthText[kPushIdOff + 3] = 0x77u;
        synthText[kPushIdOff + 4] = 0x88u;
        EXPECT_TRUE(dtcs::ResolveUiTargetsFromText(synthText.data(), synthText.size(), kSynthVA, uiOut, &uiDiag),
                    "synthetic E9-patched hud_overlay + imgui_push_id_str must succeed");
        EXPECT_TRUE(uiOut.ui_targets_resolved && uiOut.hud_overlay_already_hooked && uiOut.imgui_push_id_str_already_hooked,
                    "synthetic E9-patched flags must both be true");
        EXPECT_EQ_U64(uiOut.hud_overlay, kSynthVA + kHudOff, "synthetic E9 hud_overlay VA");
        EXPECT_EQ_U64(uiOut.imgui_push_id_str, kSynthVA + kPushIdOff, "synthetic E9 imgui_push_id_str VA");

        // Corrupt byte [5] of imgui_push_id_str (outside 5-byte trampoline) -> must reject
        synthText[kPushIdOff + 5] ^= 0xFFu;
        EXPECT_TRUE(!dtcs::ResolveUiTargetsFromText(synthText.data(), synthText.size(), kSynthVA, uiOut, &uiDiag),
                    "synthetic corrupted imgui_push_id_str prologue[5] must fail");
        EXPECT_TRUE(!uiOut.ui_targets_resolved && uiOut.imgui_push_id_str == 0,
                    "synthetic push_id failure clears UI targets");
        synthText[kPushIdOff + 5] ^= 0xFFu;

        // Corrupt byte [5] of hud_overlay (outside 5-byte trampoline) -> must reject
        synthText[kHudOff + 5] ^= 0xFFu;
        EXPECT_TRUE(!dtcs::ResolveUiTargetsFromText(synthText.data(), synthText.size(), kSynthVA, uiOut, &uiDiag),
                    "synthetic corrupted hud_overlay prologue[5] must fail");
        EXPECT_TRUE(!uiOut.ui_targets_resolved && uiOut.hud_overlay == 0, "synthetic hud failure clears UI targets");
    }

    if (exePath == L"--skip-game-exe") {
        std::printf("PASS: Test 5 (synthetic PE + hud_overlay 0xE9 trampoline passed; live dirttown.exe skipped via --skip-game-exe)\n");
        return true;
    }

    std::vector<uint8_t> exeBytes;
    if (!ReadWholeFile(exePath, exeBytes)) {
        wchar_t ciEnv[16]{};
        const DWORD ciLen = GetEnvironmentVariableW(L"CI", ciEnv, 16);
        if (ciLen > 0 && ciLen < 16) {
            std::printf("PASS: Test 5 (synthetic PE + hud_overlay 0xE9 trampoline passed; live dirttown.exe not present in CI)\n");
            return true;
        }
        std::fprintf(stderr, "FAIL: Could not read dirttown.exe at %ls\n", exePath.c_str());
        ++g_failures;
        return false;
    }

    EXPECT_TRUE(exeBytes.size() > sizeof(IMAGE_DOS_HEADER), "exe too small");
    const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(exeBytes.data());
    EXPECT_TRUE(dos->e_magic == IMAGE_DOS_SIGNATURE, "exe DOS magic");
    const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(exeBytes.data() + dos->e_lfanew);
    EXPECT_TRUE(nt->Signature == IMAGE_NT_SIGNATURE && nt->OptionalHeader.Magic == IMAGE_NT_OPTIONAL_HDR64_MAGIC,
                "exe PE64");

    const IMAGE_SECTION_HEADER* sections = IMAGE_FIRST_SECTION(nt);
    const IMAGE_SECTION_HEADER* textSec = nullptr;
    for (WORD i = 0; i < nt->FileHeader.NumberOfSections; ++i) {
        char nameBuf[9]{};
        std::memcpy(nameBuf, sections[i].Name, 8);
        if (std::strcmp(nameBuf, ".text") == 0) {
            textSec = &sections[i];
            break;
        }
    }
    EXPECT_TRUE(textSec != nullptr, ".text section found");

    const size_t rawOff = static_cast<size_t>(textSec->PointerToRawData);
    const size_t textSize = textSec->Misc.VirtualSize > 0
        ? (std::min)(static_cast<size_t>(textSec->Misc.VirtualSize), static_cast<size_t>(textSec->SizeOfRawData))
        : static_cast<size_t>(textSec->SizeOfRawData);
    const uintptr_t imgBase = static_cast<uintptr_t>(nt->OptionalHeader.ImageBase);
    const uintptr_t textVA = imgBase + static_cast<uintptr_t>(textSec->VirtualAddress);

    // 5c. Full 26/26 target resolution on unmodified dirttown.exe
    dtcs::ResolvedTargets t{};
    std::string diag;
    if (!dtcs::ResolveTargetsFromText(exeBytes.data() + rawOff, textSize, textVA, t, &diag)) {
        std::fprintf(stderr, "FAIL: ResolveTargetsFromText failed: %s\n", diag.c_str());
        ++g_failures;
        return false;
    }

    // Core 7 (staging5 0.2.0 d92831bb5c11, build 27700264)
    EXPECT_TRUE(t.core_targets_resolved, "core_targets_resolved");
    EXPECT_EQ_U64(t.read_asset           - imgBase, 0x12768f0ULL, "read_asset RVA");
    EXPECT_EQ_U64(t.asset_exists         - imgBase, 0x1276cf0ULL, "asset_exists RVA");
    EXPECT_EQ_U64(t.emit_garments        - imgBase, 0x0d6a050ULL, "emit_garments RVA");
    EXPECT_EQ_U64(t.g_local_outfit       - imgBase, 0x1e41938ULL, "g_local_outfit RVA");
    EXPECT_EQ_U64(t.game_operator_new    - imgBase, 0x1b24ce0ULL, "game_operator_new RVA");
    EXPECT_EQ_U64(t.std_string_dtor      - imgBase, 0x1af13b0ULL, "std_string_dtor RVA");
    EXPECT_EQ_U64(t.game_operator_delete - imgBase, 0x1b24c60ULL, "game_operator_delete RVA");

    // Co-op avatar targets (staging5 dynamic AOB: Game+0x11b14 / 0x121c0 / 0x11a28 / 0x113c8 + NetSession+0xa8 / 0x1ba4;
    // inlined_outfit_patch is absent in staging5 because GCC routes all 5 paths through emit_garments directly)
    EXPECT_TRUE(t.coop_targets_resolved, "coop_targets_resolved on live dirttown.exe");
    EXPECT_EQ_U64(t.inlined_outfit_patch,             0ULL,         "inlined_outfit_patch absent in staging5");
    EXPECT_EQ_U64(t.game_local_player_id_off,         0x0011b14ULL, "game_local_player_id_off");
    EXPECT_EQ_U64(t.game_in_multiplayer_off,          0x00121c0ULL, "game_in_multiplayer_off");
    EXPECT_EQ_U64(t.game_is_net_host_off,             0x0011a28ULL, "game_is_net_host_off");
    EXPECT_EQ_U64(t.game_num_alt_outfits_off,         0x00113c8ULL, "game_num_alt_outfits_off");
    EXPECT_EQ_U64(t.net_session_local_player_id_off,  0x00000a8ULL, "net_session_local_player_id_off");
    EXPECT_EQ_U64(t.net_session_is_host_off,          0x0001ba4ULL, "net_session_is_host_off");

    // Co-op Network Skin Sync 4/4 targets (staging5)
    EXPECT_TRUE(t.net_sync_targets_resolved, "net_sync_targets_resolved on live dirttown.exe");
    EXPECT_TRUE(!t.handle_net_message_already_hooked && !t.net_session_dtor_already_hooked &&
                !t.net_session_leave_already_hooked && !t.net_peer_drop_already_hooked,
                "unmodified binary must have all net sync already_hooked flags == false");
    EXPECT_EQ_U64(t.handle_net_message - imgBase, 0x0b67640ULL, "handle_net_message RVA");
    EXPECT_EQ_U64(t.net_session_dtor   - imgBase, 0x0b620c0ULL, "net_session_dtor RVA");
    EXPECT_EQ_U64(t.net_session_leave  - imgBase, 0x0b3a4e0ULL, "net_session_leave RVA");
    EXPECT_EQ_U64(t.net_peer_drop      - imgBase, 0x0b60680ULL, "net_peer_drop RVA");
    EXPECT_EQ_U64(t.net_session_peers_data_off,   0x0001460ULL, "net_session_peers_data_off");

    // Optional UI 19 (staging5)
    EXPECT_TRUE(t.ui_targets_resolved, "ui_targets_resolved");
    EXPECT_TRUE(!t.hud_overlay_already_hooked, "unmodified binary must have hud_overlay_already_hooked == false");
    EXPECT_TRUE(!t.imgui_push_id_str_already_hooked, "unmodified binary must have imgui_push_id_str_already_hooked == false");
    EXPECT_EQ_U64(t.hud_overlay                - imgBase, 0x1249a80ULL, "hud_overlay RVA");
    EXPECT_EQ_U64(t.show_toast                 - imgBase, 0x0c5d4c0ULL, "show_toast RVA");
    EXPECT_EQ_U64(t.imgui_begin                - imgBase, 0x173fa10ULL, "imgui_begin RVA");
    EXPECT_EQ_U64(t.imgui_end                  - imgBase, 0x174c330ULL, "imgui_end RVA");
    EXPECT_EQ_U64(t.imgui_button               - imgBase, 0x17aa770ULL, "imgui_button RVA");
    EXPECT_EQ_U64(t.imgui_same_line            - imgBase, 0x171dfc0ULL, "imgui_same_line RVA");
    EXPECT_EQ_U64(t.imgui_text_colored         - imgBase, 0x17a7fd0ULL, "imgui_text_colored RVA");
    EXPECT_EQ_U64(t.imgui_push_style_color_u32 - imgBase, 0x170bee0ULL, "imgui_push_style_color_u32 RVA");
    EXPECT_EQ_U64(t.imgui_pop_style_color      - imgBase, 0x1745de0ULL, "imgui_pop_style_color RVA");
    EXPECT_EQ_U64(t.imgui_set_next_window_pos  - imgBase, 0x1718a50ULL, "imgui_set_next_window_pos RVA");
    EXPECT_EQ_U64(t.imgui_set_next_window_size - imgBase, 0x1718a90ULL, "imgui_set_next_window_size RVA");
    EXPECT_EQ_U64(t.imgui_begin_child          - imgBase, 0x174f550ULL, "imgui_begin_child RVA");
    EXPECT_EQ_U64(t.imgui_end_child            - imgBase, 0x174c7c0ULL, "imgui_end_child RVA");
    EXPECT_EQ_U64(t.imgui_is_item_hovered      - imgBase, 0x1748620ULL, "imgui_is_item_hovered RVA");
    EXPECT_EQ_U64(t.imgui_set_tooltip          - imgBase, 0x174f850ULL, "imgui_set_tooltip RVA");
    EXPECT_EQ_U64(t.imgui_push_id_str          - imgBase, 0x1739df0ULL, "imgui_push_id_str RVA");
    EXPECT_EQ_U64(t.imgui_pop_id               - imgBase, 0x17492b0ULL, "imgui_pop_id RVA");
    EXPECT_EQ_U64(t.imgui_get_io               - imgBase, 0x1714fe0ULL, "imgui_get_io RVA");
    EXPECT_EQ_U64(t.imgui_calc_text_size       - imgBase, 0x1715580ULL, "imgui_calc_text_size RVA");

    // 5d. CRITICAL VERSION.dll (Mod Economy) compatibility test:
    // Patch ALL 6 shared targets (hud_overlay, imgui_push_id_str, handle_net_message, net_session_dtor,
    // net_session_leave, net_peer_drop) with 5-byte E9 JMP trampolines and verify 100% resolution!
    {
        std::vector<uint8_t> patchedText(exeBytes.data() + rawOff, exeBytes.data() + rawOff + textSize);
        const size_t hudOff   = static_cast<size_t>(t.hud_overlay - textVA);
        const size_t pushIdOff = static_cast<size_t>(t.imgui_push_id_str - textVA);
        const size_t hnmOff   = static_cast<size_t>(t.handle_net_message - textVA);
        const size_t dtorOff  = static_cast<size_t>(t.net_session_dtor - textVA);
        const size_t leaveOff = static_cast<size_t>(t.net_session_leave - textVA);
        const size_t dropOff  = static_cast<size_t>(t.net_peer_drop - textVA);
        EXPECT_TRUE(hudOff + 16 <= patchedText.size(), "hud_overlay prologue within .text");
        EXPECT_TRUE(pushIdOff + 7 <= patchedText.size(), "imgui_push_id_str prologue within .text");
        EXPECT_TRUE(hnmOff + 17 <= patchedText.size() && dtorOff + 16 <= patchedText.size() &&
                    leaveOff + 16 <= patchedText.size() && dropOff + 19 <= patchedText.size(),
                    "net sync prologues within .text");

        auto patchE9 = [&](size_t off, uint8_t seed) {
            patchedText[off + 0] = 0xE9u;
            patchedText[off + 1] = seed;
            patchedText[off + 2] = static_cast<uint8_t>(seed + 1u);
            patchedText[off + 3] = static_cast<uint8_t>(seed + 2u);
            patchedText[off + 4] = static_cast<uint8_t>(seed + 3u);
        };
        patchE9(hudOff, 0x11u);
        patchE9(pushIdOff, 0x55u);
        patchE9(hnmOff, 0x21u);
        patchE9(dtorOff, 0x31u);
        patchE9(leaveOff, 0x41u);
        patchE9(dropOff, 0x61u);

        dtcs::ResolvedTargets e9Out{};
        std::string e9Diag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromText(patchedText.data(), patchedText.size(), textVA, e9Out, &e9Diag),
                    "ResolveTargetsFromText must succeed when all 6 shared VERSION.dll hooks have 0xE9 trampolines");
        EXPECT_TRUE(e9Out.ui_targets_resolved && e9Out.net_sync_targets_resolved,
                    "both UI and net sync targets must stay resolved with 6x 0xE9 trampolines");
        EXPECT_TRUE(e9Out.hud_overlay_already_hooked && e9Out.imgui_push_id_str_already_hooked &&
                    e9Out.handle_net_message_already_hooked && e9Out.net_session_dtor_already_hooked &&
                    e9Out.net_session_leave_already_hooked && e9Out.net_peer_drop_already_hooked,
                    "all 6 already_hooked flags must be true");
        EXPECT_EQ_U64(e9Out.hud_overlay, t.hud_overlay, "hud_overlay VA matches with 0xE9");
        EXPECT_EQ_U64(e9Out.imgui_push_id_str, t.imgui_push_id_str, "imgui_push_id_str VA matches with 0xE9");
        EXPECT_EQ_U64(e9Out.handle_net_message, t.handle_net_message, "handle_net_message VA matches with 0xE9");
        EXPECT_EQ_U64(e9Out.net_session_dtor, t.net_session_dtor, "net_session_dtor VA matches with 0xE9");
        EXPECT_EQ_U64(e9Out.net_session_leave, t.net_session_leave, "net_session_leave VA matches with 0xE9");
        EXPECT_EQ_U64(e9Out.net_peer_drop, t.net_peer_drop, "net_peer_drop VA matches with 0xE9");

        // Corrupting byte [5] of handle_net_message MUST reject net sync while keeping core + UI intact!
        patchedText[hnmOff + 5] ^= 0xFFu;
        dtcs::ResolvedTargets badHnm{};
        std::string badHnmDiag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromText(patchedText.data(), patchedText.size(), textVA, badHnm, &badHnmDiag),
                    "core + UI must survive handle_net_message prologue[5] corruption");
        EXPECT_TRUE(badHnm.core_targets_resolved && badHnm.ui_targets_resolved && !badHnm.net_sync_targets_resolved,
                    "net sync failure degrades cleanly without breaking core/UI");
        patchedText[hnmOff + 5] ^= 0xFFu;

        // Corrupting byte [5] of imgui_push_id_str MUST reject UI while keeping core 7 intact!
        patchedText[pushIdOff + 5] ^= 0xFFu;
        dtcs::ResolvedTargets badPushTail{};
        std::string badPushDiag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromText(patchedText.data(), patchedText.size(), textVA, badPushTail, &badPushDiag),
                    "core 7 must still succeed when imgui_push_id_str prologue[5] is corrupted");
        EXPECT_TRUE(badPushTail.core_targets_resolved, "core 7 intact on imgui_push_id_str corruption");
        EXPECT_TRUE(!badPushTail.ui_targets_resolved, "ui_targets_resolved must be false when push_id prologue[5] corrupted");
        EXPECT_EQ_U64(badPushTail.imgui_push_id_str, 0ULL, "ui failure zeroes imgui_push_id_str");
        patchedText[pushIdOff + 5] ^= 0xFFu;

        // Corrupting byte [5] of hud_overlay (outside 5-byte trampoline) MUST reject UI while keeping core 7 intact!
        patchedText[hudOff + 5] ^= 0xFFu;
        dtcs::ResolvedTargets badTailOut{};
        std::string badTailDiag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromText(patchedText.data(), patchedText.size(), textVA, badTailOut, &badTailDiag),
                    "core 7 must still succeed when hud_overlay prologue[5] is corrupted");
        EXPECT_TRUE(badTailOut.core_targets_resolved, "core 7 intact on hud_overlay corruption");
        EXPECT_TRUE(!badTailOut.ui_targets_resolved, "ui_targets_resolved must be false when hud_overlay prologue[5] corrupted");
        EXPECT_EQ_U64(badTailOut.hud_overlay, 0ULL, "ui failure zeroes hud_overlay");
    }

    // 5e. Independent UI graceful degradation test (break imgui_begin_child -> core 7 stay intact)
    {
        std::vector<uint8_t> brokenUi(exeBytes.data() + rawOff, exeBytes.data() + rawOff + textSize);
        const size_t childOff = static_cast<size_t>(t.imgui_begin_child - textVA);
        brokenUi[childOff] ^= 0xFFu;

        dtcs::ResolvedTargets deg{};
        std::string degDiag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromText(brokenUi.data(), brokenUi.size(), textVA, deg, &degDiag),
                    "core 7 must survive ImGui signature miss");
        EXPECT_TRUE(deg.core_targets_resolved, "core_targets_resolved intact");
        EXPECT_EQ_U64(deg.read_asset, t.read_asset, "read_asset preserved");
        EXPECT_EQ_U64(deg.g_local_outfit, t.g_local_outfit, "g_local_outfit preserved");
        EXPECT_TRUE(!deg.ui_targets_resolved, "ui_targets_resolved false on ImGui miss");
        EXPECT_EQ_U64(deg.imgui_begin, 0ULL, "imgui_begin zeroed on UI miss");
    }

    // 5f. Uniqueness guard: duplicated .text buffer MUST fail with "ambiguous"
    {
        std::vector<uint8_t> dupBuf(textSize * 2);
        std::memcpy(dupBuf.data(), exeBytes.data() + rawOff, textSize);
        std::memcpy(dupBuf.data() + textSize, exeBytes.data() + rawOff, textSize);
        dtcs::ResolvedTargets dupOut{};
        std::string dupDiag;
        EXPECT_TRUE(!dtcs::ResolveTargetsFromText(dupBuf.data(), dupBuf.size(), textVA, dupOut, &dupDiag),
                    "duplicated .text must fail uniqueness check");
        EXPECT_TRUE(dupDiag.find("ambiguous") != std::string::npos, "diagnostic mentions ambiguous");
    }

    // 5g. ResolveTargetsFromModule bounds check on g_local_outfit (.bss inside SizeOfImage)
    {
        const size_t textRva = static_cast<size_t>(textSec->VirtualAddress);
        const size_t mappedTextSize = (std::max)(textSize, static_cast<size_t>(textSec->Misc.VirtualSize));
        const size_t headerBytes = (std::min)(static_cast<size_t>(nt->OptionalHeader.SizeOfHeaders), exeBytes.size());
        std::vector<uint8_t> mapped(textRva + mappedTextSize, 0);
        std::memcpy(mapped.data(), exeBytes.data(), headerBytes);
        std::memcpy(mapped.data() + textRva, exeBytes.data() + rawOff, textSize);

        auto* mDos = reinterpret_cast<IMAGE_DOS_HEADER*>(mapped.data());
        auto* mNt = reinterpret_cast<IMAGE_NT_HEADERS64*>(mapped.data() + mDos->e_lfanew);
        const uintptr_t mappedBase = reinterpret_cast<uintptr_t>(mapped.data());
        const DWORD realSizeOfImage = mNt->OptionalHeader.SizeOfImage;

        // Shrink SizeOfImage to exclude .bss (g_local_outfit) -> must reject
        mNt->OptionalHeader.SizeOfImage = static_cast<DWORD>(textRva + mappedTextSize);
        dtcs::ResolvedTargets outSmall{};
        std::string smallDiag;
        EXPECT_TRUE(!dtcs::ResolveTargetsFromModule(mappedBase, outSmall, &smallDiag),
                    "ResolveTargetsFromModule must reject g_local_outfit outside SizeOfImage");
        EXPECT_EQ_U64(outSmall.g_local_outfit, 0ULL, "cleared g_local_outfit on bounds failure");

        // Restore real SizeOfImage -> must resolve core 7 + co-op 6 offsets (inlined patch absent) + UI 19
        mNt->OptionalHeader.SizeOfImage = realSizeOfImage;
        dtcs::ResolvedTargets outOk{};
        std::string okDiag;
        EXPECT_TRUE(dtcs::ResolveTargetsFromModule(mappedBase, outOk, &okDiag),
                    "ResolveTargetsFromModule succeeds with real SizeOfImage");
        EXPECT_EQ_U64(outOk.g_local_outfit - mappedBase, 0x1e41938ULL, "mapped g_local_outfit RVA");
        EXPECT_TRUE(outOk.coop_targets_resolved, "mapped coop_targets_resolved");
        EXPECT_EQ_U64(outOk.inlined_outfit_patch, 0ULL, "mapped inlined_outfit_patch absent in staging5");
        EXPECT_TRUE(outOk.ui_targets_resolved, "mapped ui_targets_resolved");
    }

    // 5h. Verify cursor-release & ImGuiIO offsets against live dirttown.exe (.text)
    {
        auto checkBytesAtRva = [&](uint64_t rva, const std::vector<uint8_t>& expected, const char* label) -> bool {
            const uint64_t textRva = static_cast<uint64_t>(textSec->VirtualAddress);
            if (rva < textRva || (rva - textRva) + expected.size() > textSize) {
                std::fprintf(stderr, "FAIL: %s RVA 0x%llx out of .text bounds\n",
                             label, static_cast<unsigned long long>(rva));
                ++g_failures;
                return false;
            }
            const size_t off = rawOff + static_cast<size_t>(rva - textRva);
            if (std::memcmp(exeBytes.data() + off, expected.data(), expected.size()) != 0) {
                std::fprintf(stderr, "FAIL: %s byte mismatch at RVA 0x%llx\n",
                             label, static_cast<unsigned long long>(rva));
                ++g_failures;
                return false;
            }
            return true;
        };

        // set_mouse_locked(win, locked) @ RVA 0x0094b9f0 (calls SDL_SetWindowRelativeMouseMode + toggles ImGuiConfigFlags_NoMouse)
        if (!checkBytesAtRva(0x0094b9f0ULL, { 0x53, 0x48, 0x83, 0xEC, 0x20, 0x0F, 0xB6, 0xD2, 0x89, 0xD3 },
                             "set_mouse_locked")) {
            return false;
        }
        // main() LMB gate: cmp byte ptr [rax + 0xC8], 0 (io->WantCaptureMouse) @ RVA 0x0091e760
        if (!checkBytesAtRva(0x0091e760ULL, { 0x80, 0xB8, 0xC8, 0x00, 0x00, 0x00, 0x00 },
                             "main() io->WantCaptureMouse (+0xC8)")) {
            return false;
        }
        // main() mouse-lock gate: cmp byte ptr [rax + 0xCA], 0 (io->WantTextInput) @ RVA 0x00924128
        if (!checkBytesAtRva(0x00924128ULL, { 0x80, 0xB8, 0xCA, 0x00, 0x00, 0x00, 0x00 },
                             "main() io->WantTextInput (+0xCA)")) {
            return false;
        }
        // ImGui_ImplSDL3_NewFrame: cmp byte ptr [rsi + 0x71], 0 (io->MouseDrawCursor) @ RVA 0x017d9526
        if (!checkBytesAtRva(0x017d9526ULL, { 0x80, 0x7E, 0x71, 0x00 },
                             "ImGui_ImplSDL3_NewFrame io->MouseDrawCursor (+0x71)")) {
            return false;
        }
    }

    std::printf("PASS: Test 5 (staging5 AOB core 7 + co-op 6/opt-inlined + net-sync 4/4 + UI 19/19 + 6x 0xE9 compat + cursor/ImGuiIO + degradation + uniqueness)\n");
    return true;
}

// Test 6: PE & LIVE trampoline verification of built dxgi.dll
// (strictly KERNEL32.dll-only, 20 dynamic named exports, ZERO hardcoded C:\Windows\System32\dxgi forwarders,
//  and live LoadLibraryW + CreateDXGIFactory1 / CreateDXGIFactory2 execution through MASM trampolines!)
bool Test6_DxgiDllPeVerification(const std::wstring& dllPath) {
    static constexpr const char* kExpectedExports[20] = {
        "ApplyCompatResolutionQuirking",
        "CompatString",
        "CompatValue",
        "DXGIDumpJournal",
        "PIXBeginCapture",
        "PIXEndCapture",
        "PIXGetCaptureState",
        "SetAppCompatStringPointer",
        "UpdateHMDEmulationStatus",
        "CreateDXGIFactory",
        "CreateDXGIFactory1",
        "CreateDXGIFactory2",
        "DXGID3D10CreateDevice",
        "DXGID3D10CreateLayeredDevice",
        "DXGID3D10GetLayeredDeviceSize",
        "DXGID3D10RegisterLayers",
        "DXGIDeclareAdapterRemovalSupport",
        "DXGIDisableVBlankVirtualization",
        "DXGIGetDebugInterface1",
        "DXGIReportAdapterConfiguration"
    };

    std::vector<uint8_t> img;
    if (!ReadWholeFile(dllPath, img)) {
        std::fprintf(stderr, "FAIL: Could not read dxgi.dll at %ls\n", dllPath.c_str());
        ++g_failures;
        return false;
    }

    EXPECT_TRUE(img.size() > sizeof(IMAGE_DOS_HEADER), "dll too small");
    const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(img.data());
    EXPECT_TRUE(dos->e_magic == IMAGE_DOS_SIGNATURE, "dll DOS magic");
    const size_t ntOff = static_cast<size_t>(dos->e_lfanew);
    EXPECT_TRUE(ntOff <= img.size() && sizeof(IMAGE_NT_HEADERS64) <= img.size() - ntOff, "dll NT bounds");

    const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(img.data() + ntOff);
    EXPECT_TRUE(nt->Signature == IMAGE_NT_SIGNATURE && nt->OptionalHeader.Magic == IMAGE_NT_OPTIONAL_HDR64_MAGIC,
                "dll PE64");
    const IMAGE_SECTION_HEADER* sections = IMAGE_FIRST_SECTION(nt);

    // 1. Strictly KERNEL32.dll-only static imports
    const IMAGE_DATA_DIRECTORY& impDir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    EXPECT_TRUE(impDir.VirtualAddress != 0 && impDir.Size >= sizeof(IMAGE_IMPORT_DESCRIPTOR),
                "missing import directory");

    size_t impOff = 0;
    EXPECT_TRUE(RvaToFileOffset(nt, sections, impDir.VirtualAddress, img.size(), impOff), "import dir RVA");
    const size_t impEnd = (std::min)(img.size(), impOff + static_cast<size_t>(impDir.Size));
    size_t importCount = 0;
    for (size_t pos = impOff; pos + sizeof(IMAGE_IMPORT_DESCRIPTOR) <= impEnd; pos += sizeof(IMAGE_IMPORT_DESCRIPTOR)) {
        IMAGE_IMPORT_DESCRIPTOR desc{};
        std::memcpy(&desc, img.data() + pos, sizeof(desc));
        if (desc.Name == 0 && desc.FirstThunk == 0 && desc.OriginalFirstThunk == 0) {
            break;
        }
        std::string dllName;
        EXPECT_TRUE(ReadCStringAtRva(img, nt, sections, desc.Name, dllName), "read imported DLL name");
        if (_stricmp(dllName.c_str(), "KERNEL32.dll") != 0) {
            std::fprintf(stderr, "FAIL: Forbidden non-KERNEL32 import in dxgi.dll: %s\n", dllName.c_str());
            ++g_failures;
            return false;
        }
        ++importCount;
    }
    EXPECT_EQ_U64(importCount, 1ULL, "expected strictly 1 imported DLL (KERNEL32.dll)");

    const IMAGE_DATA_DIRECTORY& delayDir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT];
    EXPECT_EQ_U64(delayDir.Size, 0ULL, "delay-load import directory must be empty");

    // 2. Verify NO hardcoded C:\Windows\System32\dxgi forwarder strings exist anywhere in dxgi.dll
    {
        std::string lowerImg(img.size(), '\0');
        for (size_t i = 0; i < img.size(); ++i) {
            unsigned char c = img[i];
            if (c >= 'A' && c <= 'Z') {
                c = static_cast<unsigned char>(c - 'A' + 'a');
            }
            lowerImg[i] = static_cast<char>(c);
        }
        EXPECT_TRUE(lowerImg.find("c:\\windows\\system32\\dxgi") == std::string::npos,
                    "dxgi.dll must NOT contain hardcoded C:\\Windows\\System32\\dxgi forwarder strings");
        EXPECT_TRUE(lowerImg.find("system32\\dxgi.") == std::string::npos,
                    "dxgi.dll must NOT contain static System32\\dxgi.* forwarders");
    }

    // 3. Verify all 20 named exports exist as executable runtime trampolines (NOT PE forwarders!)
    const IMAGE_DATA_DIRECTORY& expDir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT];
    EXPECT_TRUE(expDir.VirtualAddress != 0 && expDir.Size >= sizeof(IMAGE_EXPORT_DIRECTORY),
                "missing export directory");
    const uint64_t expDirStart = static_cast<uint64_t>(expDir.VirtualAddress);
    const uint64_t expDirEnd = expDirStart + static_cast<uint64_t>(expDir.Size);

    size_t expOff = 0;
    EXPECT_TRUE(RvaToFileOffset(nt, sections, expDir.VirtualAddress, img.size(), expOff), "export dir RVA");
    IMAGE_EXPORT_DIRECTORY ed{};
    std::memcpy(&ed, img.data() + expOff, sizeof(ed));
    EXPECT_EQ_U64(ed.NumberOfFunctions, 20ULL, "export NumberOfFunctions == 20");
    EXPECT_EQ_U64(ed.NumberOfNames, 20ULL, "export NumberOfNames == 20");

    size_t funcsOff = 0, namesOff = 0, ordsOff = 0;
    EXPECT_TRUE(RvaToFileOffset(nt, sections, ed.AddressOfFunctions, img.size(), funcsOff), "AddressOfFunctions");
    EXPECT_TRUE(RvaToFileOffset(nt, sections, ed.AddressOfNames, img.size(), namesOff), "AddressOfNames");
    EXPECT_TRUE(RvaToFileOffset(nt, sections, ed.AddressOfNameOrdinals, img.size(), ordsOff), "AddressOfNameOrdinals");

    bool seen[20]{};
    for (DWORD i = 0; i < ed.NumberOfNames; ++i) {
        DWORD nameRva = 0;
        WORD ordIdx = 0;
        std::memcpy(&nameRva, img.data() + namesOff + static_cast<size_t>(i) * sizeof(DWORD), sizeof(DWORD));
        std::memcpy(&ordIdx, img.data() + ordsOff + static_cast<size_t>(i) * sizeof(WORD), sizeof(WORD));
        EXPECT_TRUE(ordIdx < ed.NumberOfFunctions, "ordinal index bounds");

        DWORD funcRva = 0;
        std::memcpy(&funcRva, img.data() + funcsOff + static_cast<size_t>(ordIdx) * sizeof(DWORD), sizeof(DWORD));
        EXPECT_TRUE(static_cast<uint64_t>(funcRva) < expDirStart || static_cast<uint64_t>(funcRva) >= expDirEnd,
                    "export must be a dynamic MASM trampoline, NOT a static PE forwarder");

        // Confirm funcRva points inside an executable section (.text)
        bool inExecSection = false;
        for (WORD s = 0; s < nt->FileHeader.NumberOfSections; ++s) {
            const uint64_t sStart = static_cast<uint64_t>(sections[s].VirtualAddress);
            const uint64_t sSpan = static_cast<uint64_t>((std::max)(sections[s].Misc.VirtualSize, sections[s].SizeOfRawData));
            if (static_cast<uint64_t>(funcRva) >= sStart && static_cast<uint64_t>(funcRva) < sStart + sSpan) {
                inExecSection = (sections[s].Characteristics & IMAGE_SCN_MEM_EXECUTE) != 0;
                break;
            }
        }
        EXPECT_TRUE(inExecSection, "export RVA must reside in an executable code section");

        std::string expName;
        EXPECT_TRUE(ReadCStringAtRva(img, nt, sections, nameRva, expName), "read export name");

        size_t matchIdx = 20;
        for (size_t k = 0; k < 20; ++k) {
            if (expName == kExpectedExports[k]) {
                matchIdx = k;
                break;
            }
        }
        if (matchIdx >= 20) {
            std::fprintf(stderr, "FAIL: Unexpected export name in dxgi.dll: %s\n", expName.c_str());
            ++g_failures;
            return false;
        }
        EXPECT_TRUE(!seen[matchIdx], "duplicate export name");
        seen[matchIdx] = true;
    }

    for (size_t i = 0; i < 20; ++i) {
        EXPECT_TRUE(seen[i], "missing one of the 20 dxgi.dll exports");
    }

    // 4. LIVE runtime trampoline test: LoadLibraryW(dxgi.dll), verify all 20 GetProcAddress entries,
    //    and execute real CreateDXGIFactory1 + CreateDXGIFactory2 through our MASM trampolines!
    HMODULE mod = LoadLibraryW(dllPath.c_str());
    EXPECT_TRUE(mod != nullptr, "LoadLibraryW(dxgi.dll) failed");
    for (size_t i = 0; i < 20; ++i) {
        FARPROC p = GetProcAddress(mod, kExpectedExports[i]);
        if (!p) {
            std::fprintf(stderr, "FAIL: GetProcAddress(%s) returned NULL\n", kExpectedExports[i]);
            FreeLibrary(mod);
            ++g_failures;
            return false;
        }
    }

    // IID_IDXGIFactory1 = {770aae78-f26f-4dba-a829-253c83d1b387}
    static constexpr GUID kIidIdxgiFactory1 = {
        0x770aae78u, 0xf26fu, 0x4dbau, { 0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87 }
    };
    using FnCreateDXGIFactory1 = HRESULT(WINAPI*)(const GUID* riid, void** ppFactory);
    using FnCreateDXGIFactory2 = HRESULT(WINAPI*)(UINT flags, const GUID* riid, void** ppFactory);
    using FnIUnknownRelease    = ULONG(WINAPI*)(void* self);

    auto fnCreate1 = reinterpret_cast<FnCreateDXGIFactory1>(GetProcAddress(mod, "CreateDXGIFactory1"));
    EXPECT_TRUE(fnCreate1 != nullptr, "GetProcAddress(CreateDXGIFactory1)");
    void* factory1 = nullptr;
    const HRESULT hr1 = fnCreate1(&kIidIdxgiFactory1, &factory1);
    if (FAILED(hr1) || !factory1) {
        std::fprintf(stderr, "FAIL: Live CreateDXGIFactory1 via MASM trampoline failed (hr=0x%08lx)\n",
                     static_cast<unsigned long>(hr1));
        FreeLibrary(mod);
        ++g_failures;
        return false;
    }
    auto** vtbl1 = *reinterpret_cast<void***>(factory1);
    reinterpret_cast<FnIUnknownRelease>(vtbl1[2])(factory1);

    auto fnCreate2 = reinterpret_cast<FnCreateDXGIFactory2>(GetProcAddress(mod, "CreateDXGIFactory2"));
    EXPECT_TRUE(fnCreate2 != nullptr, "GetProcAddress(CreateDXGIFactory2)");
    void* factory2 = nullptr;
    const HRESULT hr2 = fnCreate2(0u, &kIidIdxgiFactory1, &factory2);
    if (FAILED(hr2) || !factory2) {
        std::fprintf(stderr, "FAIL: Live CreateDXGIFactory2 via MASM trampoline failed (hr=0x%08lx)\n",
                     static_cast<unsigned long>(hr2));
        FreeLibrary(mod);
        ++g_failures;
        return false;
    }
    auto** vtbl2 = *reinterpret_cast<void***>(factory2);
    reinterpret_cast<FnIUnknownRelease>(vtbl2[2])(factory2);

    FreeLibrary(mod);

    std::printf("PASS: Test 6 (dxgi.dll strictly KERNEL32.dll-only + 20 dynamic MASM trampolines + zero hardcoded forwarders + LIVE CreateDXGIFactory1/2 OK)\n");
    return true;
}

// Test 7: v1.1.1 Adaptive HiDPI / font-scaled Wardrobe layout, zero vertically sliced rows, user-resizable
namespace mock_wardrobe_ui {
struct State {
    uint8_t ioBuf[256]{};
    float fontH = 30.0f;
    float charW = 14.5f;
    int lastFlags = 0;
    dtcs::ui::PodVec2 lastWinSize{ 0.0f, 0.0f };
    int lastSizeCond = 0;
    dtcs::ui::PodVec2 lastWinPos{ 0.0f, 0.0f };
    int lastPosCond = 0;
    bool slicedOrClippedBtn = false;
    std::string badBtnMsg;
    int fullWidthAutoHeightRows = 0;
    bool sawNegativeChildY = false;
    bool sawHardcodedSameLine = false;
    std::string click;
    std::vector<std::string> labels;
    int styleDepth = 0;
    int windowDepth = 0;
    int childDepth = 0;
    int idDepth = 0;
};

State g_s{};

void SetDisp(float w, float h) {
    const dtcs::ui::PodVec2 sz{ w, h };
    std::memcpy(g_s.ioBuf + 0x08, &sz, sizeof(sz));
}

size_t VisibleCodepoints(const char* s) {
    if (!s) return 0;
    size_t n = 0;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(s); *p; ++p) {
        if (p[0] == '#' && p[1] == '#') break;
        if ((*p & 0xC0u) != 0x80u) ++n;
    }
    return n;
}

dtcs::ui::PodVec2 __fastcall CalcTextSize(const char* text, const char*, bool, float) {
    return dtcs::ui::PodVec2{ static_cast<float>(VisibleCodepoints(text)) * g_s.charW, g_s.fontH };
}

void* __fastcall GetIO() { return g_s.ioBuf; }
void __fastcall SetNextWinPos(const dtcs::ui::PodVec2* pos, int cond, const dtcs::ui::PodVec2*) {
    if (pos) {
        g_s.lastWinPos = *pos;
        g_s.lastPosCond = cond;
    }
}
void __fastcall SetNextWinSize(const dtcs::ui::PodVec2* sz, int cond) {
    if (sz) {
        g_s.lastWinSize = *sz;
        g_s.lastSizeCond = cond;
    }
}
bool __fastcall Begin(const char*, bool*, int flags) {
    g_s.lastFlags = flags;
    ++g_s.windowDepth;
    return true;
}
void __fastcall End() { --g_s.windowDepth; }
bool __fastcall BeginChild(const char*, const dtcs::ui::PodVec2* sz, int, int) {
    ++g_s.childDepth;
    if (sz && sz->y < 0.0f) {
        g_s.sawNegativeChildY = true;
    }
    return true;
}
void __fastcall EndChild() { --g_s.childDepth; }
bool __fastcall Button(const char* label, const dtcs::ui::PodVec2* sz) {
    g_s.labels.emplace_back(label ? label : "");
    if (sz) {
        if (sz->y > 0.0f && sz->y < g_s.fontH * 1.15f) {
            g_s.slicedOrClippedBtn = true;
            g_s.badBtnMsg = std::string("Vertically sliced button '") + (label ? label : "") + "'";
        }
        const float minPadX = (std::max)(8.0f, g_s.fontH * 0.62f) * 2.0f;
        const float tw = CalcTextSize(label, nullptr, true, -1.0f).x;
        if (sz->x > 0.0f && sz->x + 0.5f < tw + minPadX) {
            g_s.slicedOrClippedBtn = true;
            g_s.badBtnMsg = std::string("Horizontally clipped button '") + (label ? label : "") + "'";
        }
        if (sz->x < 0.0f && sz->y == 0.0f) {
            ++g_s.fullWidthAutoHeightRows;
        }
    }
    if (!g_s.click.empty() && label && std::strstr(label, g_s.click.c_str())) {
        g_s.click.clear();
        return true;
    }
    return false;
}
void __fastcall SameLine(float offsetX, float) {
    if (offsetX > 0.0f) {
        g_s.sawHardcodedSameLine = true;
    }
}
void __cdecl TextColored(const dtcs::ui::PodVec4*, const char*, ...) {}
void __fastcall PushStyleCol(int, uint32_t) { ++g_s.styleDepth; }
void __fastcall PopStyleCol(int count) { g_s.styleDepth -= count; }
bool __fastcall IsHovered(int) { return false; }
void __cdecl SetTooltip(const char*, ...) {}
void __fastcall PushIdStr(const char*) { ++g_s.idDepth; }
void __fastcall PopId() { --g_s.idDepth; }

dtcs::ui::ImGuiApi MakeApi() {
    dtcs::ui::ImGuiApi api{};
    api.begin = Begin;
    api.end = End;
    api.button = Button;
    api.same_line = SameLine;
    api.text_colored = TextColored;
    api.push_style_color_u32 = PushStyleCol;
    api.pop_style_color = PopStyleCol;
    api.set_next_window_pos = SetNextWinPos;
    api.set_next_window_size = SetNextWinSize;
    api.begin_child = BeginChild;
    api.end_child = EndChild;
    api.is_item_hovered = IsHovered;
    api.set_tooltip = SetTooltip;
    api.push_id_str = PushIdStr;
    api.pop_id = PopId;
    api.get_io = GetIO;
    api.calc_text_size = CalcTextSize;
    return api;
}
} // namespace mock_wardrobe_ui

bool Test7_V111AdaptiveWardrobeLayoutAndScaling() {
    // 1. Pure layout metrics across 720p, 1080p, 1440p, 4K (30px), and 4K+150% (42px)
    struct Case { float w; float h; float fontH; float maxRowW; float minPanelW; float minPanelH; };
    const Case cases[] = {
        { 1280.0f,  720.0f, 13.0f,  420.0f,  420.0f,  480.0f },
        { 1920.0f, 1080.0f, 15.0f,  480.0f,  480.0f,  580.0f },
        { 2560.0f, 1440.0f, 21.0f,  680.0f,  680.0f,  820.0f },
        { 3840.0f, 2160.0f, 30.0f,  860.0f,  880.0f, 1100.0f },
        { 3840.0f, 2160.0f, 42.0f, 1200.0f, 1240.0f, 1500.0f },
    };
    for (const Case& c : cases) {
        dtcs::ui::WardrobeLayoutInput in{};
        in.disp_size = dtcs::ui::PodVec2{ c.w, c.h };
        in.font_h = c.fontH;
        in.max_row_w = c.maxRowW;
        in.settings_row_w = c.maxRowW * 0.92f;
        in.has_config = true;
        const auto m = dtcs::ui::ComputeWardrobeLayout(in);

        EXPECT_TRUE(m.panel_w <= c.w - 20.0f && m.panel_h <= c.h - m.top_y,
                    "Wardrobe panel must stay strictly inside viewport");
        EXPECT_TRUE(m.panel_w >= c.minPanelW && m.panel_h >= c.minPanelH,
                    "Wardrobe panel must scale up cleanly with font size");
        EXPECT_TRUE(m.bottom_reserve_h >= 2.0f * m.row_h + 2.0f * m.text_row_h,
                    "Bottom reserve must cover quick actions, settings, and both hints");
    }

    // 2. Full mock ImGui render with 40 outfits (44 total) on 4K (30px font) in RU & EN
    dtcs::ui::ResetUiState();
    mock_wardrobe_ui::g_s = mock_wardrobe_ui::State{};
    mock_wardrobe_ui::SetDisp(3840.0f, 2160.0f);
    mock_wardrobe_ui::g_s.fontH = 30.0f;
    mock_wardrobe_ui::g_s.charW = 14.5f;

    dtcs::SkinsCatalog cat{};
    const char* cats[4] = { "construction", "heavy_machinery", "specialist", "expedition" };
    for (int i = 0; i < 40; ++i) {
        dtcs::SkinEntry s{};
        s.id = "skin_" + std::to_string(i + 1);
        s.name_en = (i == 21) ? "Structural Ironworker" : ("Crew Outfit " + std::to_string(i + 1));
        s.name_ru = (i == 21) ? "Монтажник металлоконструкций" : ("Образ рабочего " + std::to_string(i + 1));
        s.category = cats[i % 4];
        cat.skins.push_back(std::move(s));
    }
    dtcs::Config cfg{};
    cfg.language = "auto";
    cfg.toggle_key = "F8";

    dtcs::ui::WardrobeContext ctx{};
    ctx.imgui = mock_wardrobe_ui::MakeApi();
    ctx.catalog = &cat;
    ctx.config = &cfg;
    ctx.active_outfit_index = 25;
    ctx.total_outfits = 44;
    ctx.avatar_injected = true;

    dtcs::ui::SetPanelOpen(true);
    for (int lang = 0; lang < 2; ++lang) {
        ctx.use_ru = (lang == 0);
        mock_wardrobe_ui::g_s.fullWidthAutoHeightRows = 0;
        dtcs::ui::RenderWardrobeOverlay(ctx);
        EXPECT_TRUE(!mock_wardrobe_ui::g_s.slicedOrClippedBtn, mock_wardrobe_ui::g_s.badBtnMsg.c_str());
        EXPECT_TRUE(mock_wardrobe_ui::g_s.fullWidthAutoHeightRows == 44,
                    "All 44 outfit rows must use full dynamic width (-1) and native auto height (0)");
    }

    EXPECT_TRUE((mock_wardrobe_ui::g_s.lastFlags & (1 << 1)) == 0, "Wardrobe must be user-resizable (no NoResize)");
    EXPECT_TRUE((mock_wardrobe_ui::g_s.lastFlags & (1 << 9)) == 0, "Wardrobe must never set NoMouseInputs (1<<9)");
    EXPECT_TRUE((mock_wardrobe_ui::g_s.lastFlags & (1 << 12)) != 0, "Wardrobe must set NoFocusOnAppearing (1<<12)");
    EXPECT_TRUE(mock_wardrobe_ui::g_s.sawNegativeChildY, "Wardrobe list must use dynamic negative-Y fill");
    EXPECT_TRUE(!mock_wardrobe_ui::g_s.sawHardcodedSameLine, "Wardrobe must not use hardcoded SameLine X offsets");
    EXPECT_TRUE(mock_wardrobe_ui::g_s.lastWinSize.x >= 860.0f && mock_wardrobe_ui::g_s.lastWinSize.y >= 1100.0f,
                "4K 30px Wardrobe window size must be spacious");

    // Verify cramped viewport (800x600 @ 30px) never collapses outfit list to 4px
    {
        dtcs::ui::WardrobeLayoutInput tiny{};
        tiny.disp_size = dtcs::ui::PodVec2{ 800.0f, 600.0f };
        tiny.font_h = 30.0f;
        tiny.max_row_w = 900.0f;
        tiny.settings_row_w = 860.0f;
        tiny.has_config = true;
        tiny.has_warning = true;
        const auto sm = dtcs::ui::ComputeWardrobeLayout(tiny);
        EXPECT_TRUE(sm.list_child_y >= 3.5f * sm.row_h,
                    "Cramped viewport must fall back to guaranteed positive list height instead of collapsing to 4px");
    }

    // Steady frame must preserve user drag/resize (kCondFirstUseEver == 4)
    dtcs::ui::RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(mock_wardrobe_ui::g_s.lastSizeCond == 4 && mock_wardrobe_ui::g_s.lastPosCond == 4,
                "Steady frame must preserve manual resize/position");

    // Language switch EN <-> RU must re-anchor BOTH pos and size (kCondAlways == 1) so right edge never drifts off-screen
    ctx.use_ru = !ctx.use_ru;
    dtcs::ui::RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(mock_wardrobe_ui::g_s.lastSizeCond == 1 && mock_wardrobe_ui::g_s.lastPosCond == 1,
                "Language switch must re-anchor BOTH pos and size with ImGuiCond_Always");

    // Changing font height must re-apply kCondAlways (1)
    mock_wardrobe_ui::g_s.fontH = 18.0f;
    mock_wardrobe_ui::g_s.charW = 8.7f;
    dtcs::ui::RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(mock_wardrobe_ui::g_s.lastSizeCond == 1 && mock_wardrobe_ui::g_s.lastPosCond == 1,
                "Font/DPI change must re-apply ImGuiCond_Always");

    dtcs::ui::ResetUiState();
    std::printf("PASS: Test 7 (v1.1.1 adaptive HiDPI/font Wardrobe layout, native row heights, user-resizable)\n");
    return true;
}

// Test 8: v1.2.0 Co-op local-player & synced-peer outfit resolution (Game+0x121e0/0x11a60/0x11b34),
//         emit_garments argument mapping, 35-byte inlined patch, and synthetic co-op AOB decoding
bool Test8_CoopOutfitResolutionAndPatch() {
    // 1. Solo / Main Menu (in_mp=false, is_host=false, local_player_id=0) & Co-op Host (in_mp=true, is_host=true, id=0)
    {
        const dtcs::CoopGameSnapshot solo{ true, false, false, 0, 43 };
        EXPECT_TRUE(!dtcs::IsCoopGuest(solo), "solo must not be coop guest");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 27, 44, solo), 27ULL, "solo slot 0 gets local skin #27");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(-1, 27, 44, solo), 0ULL, "negative slot resolves safely to 0");

        const dtcs::CoopGameSnapshot host{ true, true, true, 0, 43 };
        EXPECT_TRUE(!dtcs::IsCoopGuest(host), "host must not be coop guest");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 27, 44, host), 27ULL, "host slot 0 gets host skin #27");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 0, 44, host), 0ULL, "host slot 0 gets vanilla_0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 27, 44, host, -1), 1ULL, "unsynced guest #1 stays vanilla alt 1");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 27, 44, host, 14), 14ULL, "synced guest #1 renders guest's custom skin #14 on host screen!");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 27, 44, host, 0), 0ULL, "synced guest #1 choosing vanilla_0 renders 0 on host screen!");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(2, 27, 44, host, -1), 2ULL, "unsynced guest #2 stays vanilla alt 2");
        EXPECT_EQ_U64(dtcs::ComputeLocalGlobalOutfitValue(27, 44, host), 27ULL, "host syncs g_local_outfit == 27");
    }

    // 2. Co-op Guest #1 (in_mp=true, is_host=false, local_player_id=1, 43 alt outfits):
    //    Guest #1's pick changes Guest #1 (slot 1), while Host (slot 0) shows Host's synced skin (or vanilla 0)!
    {
        const dtcs::CoopGameSnapshot guest1{ true, true, false, 1, 43 };
        EXPECT_TRUE(dtcs::IsCoopGuest(guest1), "guest #1 must be detected as coop guest");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 27, 44, guest1, -1), 0ULL, "unsynced HOST (slot 0) on guest screen stays vanilla 0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 27, 44, guest1, 33), 33ULL, "synced HOST (slot 0) on guest screen shows HOST's custom skin #33!");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 27, 44, guest1, 9), 27ULL, "GUEST #1 (slot 1) ALWAYS wears own local pick #27 immediately");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(2, 27, 44, guest1, 41), 41ULL, "synced peer #2 on guest #1 screen shows peer #2's skin #41");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(3, 27, 44, guest1, -1), 3ULL, "unsynced peer #3 stays vanilla alt 3");
        EXPECT_EQ_U64(dtcs::ComputeLocalGlobalOutfitValue(27, 44, guest1, -1), 0ULL, "unsynced host keeps g_local_outfit == 0");
        EXPECT_EQ_U64(dtcs::ComputeLocalGlobalOutfitValue(27, 44, guest1, 33), 33ULL, "synced host sets g_local_outfit == 33 (host's skin, not guest's)");

        // Guest #1 explicitly selects vanilla_0 (index 0)
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 0, 44, guest1, 33), 33ULL, "synced host stays #33 when guest picks vanilla_0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 0, 44, guest1, -1), 0ULL, "guest #1 wears vanilla_0 when selected");
    }

    // 3. Co-op Guest #2 (in_mp=true, is_host=false, local_player_id=2) + defense-in-depth when in_mp==false but id>0
    {
        const dtcs::CoopGameSnapshot guest2{ true, true, false, 2, 43 };
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 43, 44, guest2), 0ULL, "host stays 0 on guest #2 screen");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 43, 44, guest2), 1ULL, "guest #1 stays vanilla alt 1 on guest #2 screen");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(2, 43, 44, guest2), 43ULL, "guest #2 wears chosen skin #43");

        const dtcs::CoopGameSnapshot earlyGuest{ true, false, false, 1, 43 };
        EXPECT_TRUE(dtcs::IsCoopGuest(earlyGuest), "local_player_id > 0 alone must detect guest as defense-in-depth");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 19, 44, earlyGuest), 0ULL, "early guest leaves host slot 0 untouched");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 19, 44, earlyGuest), 19ULL, "early guest applies skin to slot 1");
    }

    // 4. Co-op Guest transient connect before server assigns local_player_id (in_mp=true, is_host=false, id=0)
    {
        const dtcs::CoopGameSnapshot connecting{ true, true, false, 0, 43 };
        EXPECT_TRUE(dtcs::IsCoopGuest(connecting), "connecting guest detected via in_mp && !is_host");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 15, 44, connecting), 0ULL, "connecting guest must NEVER hijack host slot 0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 15, 44, connecting), 1ULL, "slot 1 stays vanilla during connect");
        EXPECT_EQ_U64(dtcs::ComputeLocalGlobalOutfitValue(15, 44, connecting), 0ULL, "connecting guest keeps g_local_outfit == 0");
    }

    // 5. Edge cases: vanilla-only (0 custom skins, 3 alt outfits), zero alt outfits, out-of-range clamping
    {
        const dtcs::CoopGameSnapshot vanillaGuest{ true, true, false, 1, 3 };
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 2, 4, vanillaGuest), 0ULL, "vanilla-only guest leaves host at 0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 2, 4, vanillaGuest), 2ULL, "vanilla-only guest wears vanilla_2");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 40, 44, vanillaGuest), 3ULL, "clamps to engine num_alt_outfits=3");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 2, 4, vanillaGuest, 99), 3ULL, "clamps oversized remote synced outfit to 3");

        const dtcs::CoopGameSnapshot emptyAlt{ true, true, false, 1, 0 };
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(0, 5, 44, emptyAlt), 0ULL, "zero alt outfits safe for slot 0");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(1, 5, 44, emptyAlt), 0ULL, "zero alt outfits safe for slot 1");
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(2, 5, 44, emptyAlt), 0ULL, "zero alt outfits no div-by-zero for slot 2");
    }

    // 6. Exact emit_garments r8d mapping round-trip against engine formula across all 44 outfits (0..43)
    {
        constexpr int32_t kNumAlt = 43;
        for (int32_t target = 0; target <= kNumAlt; ++target) {
            const int32_t r8d = dtcs::MapOutfitToEmitGarmentsArg(target, kNumAlt);
            EXPECT_TRUE(r8d != 0, "mapped r8d for valid target must never read g_local_outfit");
            const int32_t engineResult = (r8d < 0) ? 0 : (((r8d - 1) % kNumAlt) + 1);
            EXPECT_EQ_U64(static_cast<uint64_t>(engineResult), static_cast<uint64_t>(target),
                          "emit_garments round-trip outfit mismatch");
        }
        EXPECT_EQ_U64(static_cast<uint32_t>(dtcs::MapOutfitToEmitGarmentsArg(0, 0)),
                      static_cast<uint32_t>(-1),
                      "target 0 maps to r8d=-1 even when numAlt==0");
        EXPECT_EQ_U64(static_cast<uint64_t>(dtcs::MapOutfitToEmitGarmentsArg(99, 43)), 0ULL,
                      "out-of-range target falls back defensively to r8d=0");
    }

    // 7. Exact 35-byte inlined walker outfit patch encoding & original-bytes validator
    {
        static constexpr uint8_t kValidOrig[dtcs::kInlinedOutfitPatchBytes] = {
            0x8B, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00,
            0x85, 0xC0,
            0x0F, 0x85, 0x5C, 0x2B, 0x00, 0x00,
            0x8B, 0x05, 0xAE, 0xCF, 0x1D, 0x01,
            0x31, 0xD2,
            0x85, 0xC0,
            0x0F, 0x49, 0xD0,
            0x89, 0x94, 0x24, 0x30, 0x01, 0x00, 0x00
        };
        EXPECT_TRUE(dtcs::VerifyInlinedOutfitOriginalBytes(kValidOrig), "valid original 35B sequence accepted");

        uint8_t mutated[dtcs::kInlinedOutfitPatchBytes]{};
        std::memcpy(mutated, kValidOrig, sizeof(mutated));
        mutated[28] ^= 0xFFu;
        EXPECT_TRUE(!dtcs::VerifyInlinedOutfitOriginalBytes(mutated), "corrupted tail byte rejected");

        constexpr uintptr_t kFakeStub = static_cast<uintptr_t>(0x00007FF612345678ULL);
        uint8_t patch[dtcs::kInlinedOutfitPatchBytes]{};
        dtcs::BuildInlinedOutfitPatch(kFakeStub, patch);

        static constexpr uint8_t kExpHead[9] = {
            0x8B, 0x94, 0x24, 0x80, 0x00, 0x00, 0x00, // mov edx, dword ptr [rsp + 0x80]
            0x48, 0xB8                                // mov rax, imm64
        };
        static constexpr uint8_t kExpAfterImm[9] = {
            0xFF, 0xD0,                               // call rax
            0x89, 0x84, 0x24, 0x30, 0x01, 0x00, 0x00  // mov dword ptr [rsp + 0x130], eax
        };
        EXPECT_TRUE(std::memcmp(patch + 0, kExpHead, sizeof(kExpHead)) == 0, "patch head bytes");
        uint64_t decodedStub = 0;
        std::memcpy(&decodedStub, patch + 9, sizeof(decodedStub));
        EXPECT_EQ_U64(decodedStub, static_cast<uint64_t>(kFakeStub), "patch embedded stubAddress");
        EXPECT_TRUE(std::memcmp(patch + 17, kExpAfterImm, sizeof(kExpAfterImm)) == 0, "patch call+store bytes");
        for (size_t i = 26; i < dtcs::kInlinedOutfitPatchBytes; ++i) {
            EXPECT_EQ_U64(patch[i], 0x90ULL, "patch trailing NOP sled");
        }
    }

    // 8. Synthetic Core + Co-op AOB decoding test (staging5 read_asset twin guard, optional inlined_outfit_patch,
    //    kPatCoopRoleJoin + kPatCoopPlayerSlot dual cross-check; runs in CI!)
    {
        std::vector<uint8_t> synth(0x3000, 0xCCu);
        constexpr uintptr_t kSynthVA = 0x140001000ULL;
        auto put = [&](size_t off, const std::vector<uint8_t>& b) {
            std::memcpy(synth.data() + off, b.data(), b.size());
        };
        auto putRel32 = [&](size_t dispOff, size_t nextOff, size_t targetOff) {
            const int32_t rel = static_cast<int32_t>(static_cast<intptr_t>(targetOff) - static_cast<intptr_t>(nextOff));
            std::memcpy(synth.data() + dispOff, &rel, sizeof(rel));
        };

        // Core 1: real read_asset @ +0x100 (call get_pack_ptr disp32 = E8 F3 85 FF FF)
        put(0x100, {
            0x41,0x56,0x55,0x57,0x56,0x53, 0x48,0x83,0xC4,0x80,
            0x48,0x8D,0x7C,0x24,0x70, 0xC6,0x44,0x24,0x70,0x00,
            0x48,0x89,0xCE, 0x48,0x89,0xD3,
            0x48,0x89,0x7C,0x24,0x60, 0x48,0xC7,0x44,0x24,0x68,0x00,0x00,0x00,0x00,
            0xE8,0xF3,0x85,0xFF,0xFF, 0x48,0x85,0xC0, 0x74,0x56,
            0x48,0x8B,0x56,0x08, 0x48,0x8B,0x0E, 0x4C,0x8D,0x44,0x24,0x60,
            0xE8,0x4D,0xF0,0xFF,0xFF, 0x84,0xC0, 0x74,0x41
        });
        // Duplicate staging5 twin @ +0x180 (disp32 shifted by -0x200: E8 F3 83 FF FF) — MUST NOT match!
        put(0x180, {
            0x41,0x56,0x55,0x57,0x56,0x53, 0x48,0x83,0xC4,0x80,
            0x48,0x8D,0x7C,0x24,0x70, 0xC6,0x44,0x24,0x70,0x00,
            0x48,0x89,0xCE, 0x48,0x89,0xD3,
            0x48,0x89,0x7C,0x24,0x60, 0x48,0xC7,0x44,0x24,0x68,0x00,0x00,0x00,0x00,
            0xE8,0xF3,0x83,0xFF,0xFF, 0x48,0x85,0xC0, 0x74,0x56,
            0x48,0x8B,0x56,0x08, 0x48,0x8B,0x0E, 0x4C,0x8D,0x44,0x24,0x60,
            0xE8,0x4D,0xEE,0xFF,0xFF, 0x84,0xC0, 0x74,0x41
        });
        // Core 2: asset_exists @ +0x240 (staging5: no push rdi, sub rsp 0x98, rsi)
        put(0x240, {
            0x56,0x53,0x48,0x81,0xEC,0x98,0x00,0x00,0x00,
            0x48,0x8D,0x74,0x24,0x50, 0x48,0x89,0xCB,
            0xC6,0x44,0x24,0x50,0x00, 0x48,0x89,0x74,0x24,0x40,
            0x48,0xC7,0x44,0x24,0x48,0x00,0x00,0x00,0x00,
            0xE8,0,0,0,0, 0x48,0x8B,0x0B, 0x48,0x8B,0x53,0x08, 0x48,0x85,0xC0, 0x74,0x53,
            0x4C,0x8D,0x44,0x24,0x40, 0xE8,0,0,0,0, 0x84,0xC0, 0x0F,0x84,0xE9,0x00,0x00,0x00,
            0xE8,0,0,0,0, 0x48,0x8D,0x54,0x24,0x40, 0x48,0x89,0xC1,
            0xE8,0,0,0,0, 0x48,0x85,0xC0, 0x0F,0x95,0xC3
        });
        // Core 3: emit_garments @ +0x400 (num_alt_outfits = 0x113C8)
        put(0x400, {
            0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,
            0x48,0x81,0xEC,0xA8,0x02,0x00,0x00,0x48,0x8B,0x79,0x08,
            0x48,0x8D,0x5C,0x24,0x6F,0x49,0x89,0xD5,0x48,0x83,0xE3,0xE0,
            0x45,0x85,0xC0, 0x0F,0x85,0,0,0,0, 0x8B,0x05,0,0,0,0,
            0x31,0xD2,0x85,0xC0,0x0F,0x49,0xD0,0x41,0x89,0xD6
        });
        putRel32(0x400 + 0x26 + 2, 0x400 + 0x26 + 6, 0x480);
        putRel32(0x400 + 0x2C + 2, 0x400 + 0x2C + 6, 0x2F00);
        put(0x480, { 0x7E, 0x1E, 0x4C, 0x8B, 0x8F, 0xC8, 0x13, 0x01, 0x00, 0x4D, 0x85, 0xC9 });
        put(0x4A0, { 0x45, 0x31, 0xF6 });

        // Core 5: game_operator_new @ +0x800
        put(0x800, {
            0x53,0x48,0x83,0xEC,0x20,0xB8,0x01,0x00,0x00,0x00,0x48,0x85,0xC9,
            0x48,0x0F,0x45,0xC1,0x48,0x89,0xC3,0x48,0x89,0xD9,0xE8,0,0,0,0,
            0x48,0x85,0xC0,0x74,0x06,0x48,0x83,0xC4,0x20,0x5B,0xC3,0xE8,0,0,0,0,
            0x48,0x85,0xC0,0x74,0x04,0xFF,0xD0,0xEB,0xDF
        });
        // Core 6 & 7: std_string_dtor @ +0xA00 -> E9 to +0xB00
        put(0xA00, {
            0x48,0x8B,0x01,0x48,0x83,0xC1,0x10,0x48,0x39,0xC8,0x74,0x0C,0x48,0x89,0xC1,0xE9,
            0,0,0,0,0x0F,0x1F,0x40,0x00,0xC3,0x90,0x90,0x90,0x90,0x90,0x90,0x90,
            0x57,0x56,0x53,0x48,0x83,0xEC,0x40,0x48,0xB8,0xFE,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0x7F
        });
        putRel32(0xA00 + 0x0F + 1, 0xA00 + 0x0F + 5, 0xB00);

        // Co-op role join pattern @ +0xB80 (staging5: r12=NetSession*, rbx=Game*;
        // NetSession+0xA8 / 0x1BA4; Game+0x11B14 / 0x121C0 / 0x11A28)
        put(0xB80, {
            0x48,0x89,0xDA, 0x4C,0x89,0xE1, 0xE8,0xB5,0xE6,0xFD,0xFF,
            0x41,0x8B,0x84,0x24,0xA8,0x00,0x00,0x00,
            0x48,0x89,0xD9,
            0x89,0x83,0x14,0x1B,0x01,0x00,
            0xE8,0x4F,0x83,0x11,0x00,
            0xC6,0x83,0xC0,0x21,0x01,0x00,0x01,
            0x41,0x0F,0xB6,0x84,0x24,0xA4,0x1B,0x00,0x00,
            0x88,0x83,0x28,0x1A,0x01,0x00
        });

        // Co-op slot pattern @ +0xC00 (staging5: r15=Game*, rbx=slot; cross-check local_player_id = 0x11B14)
        put(0xC00, {
            0x49,0x8B,0x87,0x18,0x1B,0x01,0x00, 0x48,0x8D,0x14,0x9D,0x00,0x00,0x00,0x00,
            0x44,0x8B,0x0C,0x98, 0x45,0x3B,0x8F,0x14,0x1B,0x01,0x00, 0x0F,0x84,0xE7,0x22,0x00,0x00,
            0x49,0x8B,0x87,0x68,0x1C,0x01,0x00, 0x80,0x3C,0x18,0x00, 0x0F,0x84,0x87,0xE6,0xFF,0xFF,
            0x41,0x80,0xBF,0xC2,0x21,0x01,0x00,0x00
        });

        // 8a. staging5 mode: NO kPatLocalOutfitRef2 present -> core + coop MUST resolve with inlined_outfit_patch == 0!
        dtcs::ResolvedTargets st{};
        std::string sdiag;
        EXPECT_TRUE(dtcs::ResolveCoreTargetsFromText(synth.data(), synth.size(), kSynthVA, st, &sdiag),
                    "synthetic staging5 core+coop AOB without ref2 must succeed");
        EXPECT_EQ_U64(st.read_asset, kSynthVA + 0x100ULL, "read_asset must pick 0x85 and skip 0x83 twin");
        EXPECT_TRUE(st.coop_targets_resolved, "synthetic coop_targets_resolved must be true without ref2");
        EXPECT_EQ_U64(st.inlined_outfit_patch, 0ULL, "inlined_outfit_patch must be 0 when ref2 absent");
        EXPECT_EQ_U64(st.game_local_player_id_off, 0x11B14ULL, "synthetic local_player_id_off");
        EXPECT_EQ_U64(st.game_in_multiplayer_off, 0x121C0ULL, "synthetic in_multiplayer_off");
        EXPECT_EQ_U64(st.game_is_net_host_off, 0x11A28ULL, "synthetic is_net_host_off");
        EXPECT_EQ_U64(st.game_num_alt_outfits_off, 0x113C8ULL, "synthetic num_alt_outfits_off");
        EXPECT_EQ_U64(st.net_session_local_player_id_off, 0xA8ULL, "synthetic net_session_local_player_id_off");
        EXPECT_EQ_U64(st.net_session_is_host_off, 0x1BA4ULL, "synthetic net_session_is_host_off");

        // 8b. Optional legacy mode: add kPatLocalOutfitRef2 @ +0x600 -> inlined_outfit_patch MUST resolve!
        put(0x600, {
            0x8B,0x84,0x24,0x80,0x00,0x00,0x00, 0x85,0xC0, 0x0F,0x85,0,0,0,0,
            0x8B,0x05,0,0,0,0, 0x31,0xD2,0x85,0xC0,0x0F,0x49,0xD0,
            0x89,0x94,0x24,0x30,0x01,0x00,0x00, 0x48,0x8B,0x86,0xE0,0x24,0x01,0x00
        });
        putRel32(0x600 + 0x09 + 2, 0x600 + 0x09 + 6, 0x680);
        putRel32(0x600 + 0x0F + 2, 0x600 + 0x0F + 6, 0x2F00);
        put(0x680, { 0x0F,0x8E,0x10,0x00,0x00,0x00, 0x48,0x8B,0x8E,0xC8,0x13,0x01,0x00, 0x48,0x85,0xC9 });

        dtcs::ResolvedTargets stOpt{};
        EXPECT_TRUE(dtcs::ResolveCoreTargetsFromText(synth.data(), synth.size(), kSynthVA, stOpt, &sdiag),
                    "synthetic core+coop AOB with optional ref2 must succeed");
        EXPECT_TRUE(stOpt.coop_targets_resolved, "coop_targets_resolved with ref2");
        EXPECT_EQ_U64(stOpt.inlined_outfit_patch, kSynthVA + 0x600ULL, "optional inlined_outfit_patch VA");

        // Mismatched local_player_id cross-check must reject coop targets safely while keeping core 7!
        synth[0xC00 + 0x16] ^= 0x04u;
        dtcs::ResolvedTargets mismatch{};
        EXPECT_TRUE(dtcs::ResolveCoreTargetsFromText(synth.data(), synth.size(), kSynthVA, mismatch, &sdiag),
                    "core 7 must survive coop local_player_id mismatch");
        EXPECT_TRUE(mismatch.core_targets_resolved && !mismatch.coop_targets_resolved,
                    "mismatched local_player_id must reject coop targets safely");
    }

    std::printf("PASS: Test 8 (v1.2.0 co-op guest/host/synced outfit resolution, emit_garments mapping, 35B patch, synthetic co-op AOB)\n");
    return true;
}

// Test 9: v1.2.0 Co-op 0x7D Skin Sync Wire Codec (CRC32, tamper/truncation guards, skin_id resolution)
//         + Synthetic 4/4 Net Sync AOB with 0xE9 trampoline tolerance (always runs, even in CI)
bool Test9_CoopSkinSyncCodecAndNetAob() {
    // 1. Standard IEEE 802.3 CRC32 check vector ("123456789" -> 0xCBF43926)
    {
        static constexpr uint8_t kVec[9] = { '1','2','3','4','5','6','7','8','9' };
        EXPECT_EQ_U64(dtcs::sync::ComputeCrc32(kVec, sizeof(kVec)), 0xCBF43926ULL, "IEEE CRC32 test vector");
    }

    // 2. ClientAnnounce encode -> decode round-trip
    {
        const std::vector<uint8_t> pkt = dtcs::sync::EncodeClientSkinAnnounce(1, "bulldozer_pilot");
        EXPECT_TRUE(!pkt.empty() && pkt[0] == dtcs::sync::kSkinSyncOpcode, "ClientAnnounce opcode 0x7D");

        dtcs::sync::SkinSyncPacket dec{};
        std::string err;
        EXPECT_TRUE(dtcs::sync::DecodeSkinSyncPacket(pkt.data(), pkt.size(), dec, &err),
                    "ClientAnnounce decode must succeed");
        EXPECT_EQ_U64(dec.version, dtcs::sync::kSkinSyncProtoVersion, "proto version");
        EXPECT_EQ_U64(dec.kind, dtcs::sync::kSkinSyncKindClientAnnounce, "packet kind");
        EXPECT_EQ_U64(dec.entries.size(), 1ULL, "1 entry");
        EXPECT_EQ_U64(static_cast<uint64_t>(dec.entries[0].slot), 1ULL, "slot 1");
        EXPECT_TRUE(dec.entries[0].skin_id == "bulldozer_pilot", "skin_id round-trip");

        // Bit-flip tamper -> CRC32 rejection
        std::vector<uint8_t> badCrc = pkt;
        badCrc.back() ^= 0x01u;
        EXPECT_TRUE(!dtcs::sync::DecodeSkinSyncPacket(badCrc.data(), badCrc.size(), dec, &err),
                    "tampered CRC must fail");
        EXPECT_TRUE(err.find("CRC32") != std::string::npos, "CRC error diagnostic");

        // Trailing garbage byte -> rejection
        std::vector<uint8_t> extra = pkt;
        extra.push_back(0x00u);
        EXPECT_TRUE(!dtcs::sync::DecodeSkinSyncPacket(extra.data(), extra.size(), dec, &err),
                    "trailing byte must fail");

        // Truncated packet -> rejection
        EXPECT_TRUE(!dtcs::sync::DecodeSkinSyncPacket(pkt.data(), pkt.size() - 1, dec, &err),
                    "truncated packet must fail");

        // Illegal skin_id characters rejected by encoder
        EXPECT_TRUE(dtcs::sync::EncodeClientSkinAnnounce(1, "../evil").empty(), "path traversal skin_id rejected");
        EXPECT_TRUE(dtcs::sync::EncodeClientSkinAnnounce(1, "").empty(), "empty skin_id rejected");
        EXPECT_TRUE(dtcs::sync::EncodeClientSkinAnnounce(-1, "road_crew").empty(), "negative slot rejected");
    }

    // 3. HostSnapshot multi-player encode -> decode round-trip
    {
        const std::vector<dtcs::sync::SkinSlotEntry> entries = {
            { 0, "road_crew" },
            { 1, "emergency_rescue" },
            { 2, "vanilla_0" },
            { 3, "crawler_crane_chief" }
        };
        const std::vector<uint8_t> pkt = dtcs::sync::EncodeHostSkinSnapshot(entries);
        EXPECT_TRUE(!pkt.empty() && pkt[0] == dtcs::sync::kSkinSyncOpcode, "HostSnapshot opcode 0x7D");

        dtcs::sync::SkinSyncPacket dec{};
        std::string err;
        EXPECT_TRUE(dtcs::sync::DecodeSkinSyncPacket(pkt.data(), pkt.size(), dec, &err),
                    "HostSnapshot decode must succeed");
        EXPECT_EQ_U64(dec.kind, dtcs::sync::kSkinSyncKindHostSnapshot, "HostSnapshot kind");
        EXPECT_EQ_U64(dec.entries.size(), 4ULL, "4 player entries");
        EXPECT_TRUE(dec.entries[0].slot == 0 && dec.entries[0].skin_id == "road_crew", "slot 0");
        EXPECT_TRUE(dec.entries[1].slot == 1 && dec.entries[1].skin_id == "emergency_rescue", "slot 1");
        EXPECT_TRUE(dec.entries[2].slot == 2 && dec.entries[2].skin_id == "vanilla_0", "slot 2");
        EXPECT_TRUE(dec.entries[3].slot == 3 && dec.entries[3].skin_id == "crawler_crane_chief", "slot 3");
    }

    // 4. Remote skin_id resolution (vanilla_0..3, custom catalog skins, unknown future skin -> -1)
    {
        dtcs::SkinsCatalog cat{};
        EXPECT_TRUE(dtcs::ParseSkinsCatalogToml(
            "version = \"1.1.0\"\n"
            "[[skin]]\nid = \"site_foreman\"\nname_en = \"Site Foreman\"\n"
            "[[skin]]\nid = \"road_crew\"\nname_en = \"Road Crew\"\n",
            cat
        ), "mini catalog parse");
        EXPECT_EQ_U64(static_cast<uint64_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("vanilla_0", cat, 6)), 0ULL, "vanilla_0 -> 0");
        EXPECT_EQ_U64(static_cast<uint64_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("vanilla_3", cat, 6)), 3ULL, "vanilla_3 -> 3");
        EXPECT_EQ_U64(static_cast<uint64_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("site_foreman", cat, 6)), 4ULL, "site_foreman -> 4");
        EXPECT_EQ_U64(static_cast<uint64_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("road_crew", cat, 6)), 5ULL, "road_crew -> 5");
        EXPECT_EQ_U64(static_cast<uint32_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("future_skin_99", cat, 6)),
                      static_cast<uint32_t>(-1), "unknown remote skin safely falls back to -1");
        EXPECT_EQ_U64(static_cast<uint32_t>(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex("road_crew", cat, 4)),
                      static_cast<uint32_t>(-1), "custom skin rejected if avatar.toml not injected (maxOutfits=4)");
    }

    // 5. Synthetic 4/4 Net Sync AOB + 0xE9 trampoline tolerance test (runs in CI without dirttown.exe!)
    {
        std::vector<uint8_t> synth(0x1000, 0xCCu);
        constexpr uintptr_t kVA = 0x140001000ULL;
        auto put = [&](size_t off, const std::vector<uint8_t>& b) {
            std::memcpy(synth.data() + off, b.data(), b.size());
        };

        // handle_net_message @ +0x100 (staging5: __chkstk frame 0x1398, prologue 17B + body at +0x173)
        put(0x100, { 0x41,0x57,0xB8,0x98,0x13,0x00,0x00,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53 });
        put(0x173, {
            0x49,0x89,0xCD,0x49,0x89,0xD4,0x4C,0x89,0xC3,0x4C,0x89,0xCD,
            0x48,0x8D,0x84,0x24,0xDF,0x12,0x00,0x00,0x48,0x83,0xE0,0xE0,
            0x49,0x89,0xC7,0x49,0x83,0x79,0x08,0x00
        });
        // net_session_dtor @ +0x300 (staging5: prologue 16B + body at +0x310)
        put(0x300, { 0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x83,0xEC,0x38 });
        put(0x310, { 0x48,0x89,0xCD,0x48,0x8D,0x0D,0x46,0xF7,0x2D,0x01,0xE8,0xC1,0xA0,0x73,0x00,0x48,0x8B,0x3D });
        // net_session_leave @ +0x400 (staging5: prologue 16B + body at +0x410)
        put(0x400, { 0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x83,0xEC,0x68 });
        put(0x410, {
            0xC5,0xF8,0x11,0x74,0x24,0x50,
            0x48,0x8D,0x3D,0xF3,0x3B,0xF0,0x00,
            0x4C,0x8D,0x25,0xFC,0x3B,0xF0,0x00,
            0x48,0x89,0xCE,0xC5,0xF9,0x10,0xF1,0xE8
        });
        // net_peer_drop @ +0x500 (staging5: prologue 19B + body at +0x513 with peers_data_off = 0x1460)
        put(0x500, { 0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x57,0x56,0x53,0x48,0x81,0xEC,0xB8,0x01,0x00,0x00 });
        put(0x513, {
            0xC5,0xF8,0x11,0xB4,0x24,0xA0,0x01,0x00,0x00,
            0x48,0x8D,0x3D,0x2D,0xDA,0xED,0x00,
            0x48,0x8B,0x81,0x60,0x14,0x00,0x00,
            0x4E,0x8B,0x24,0xC0,0x49,0x89,0xCD,0x49,0x8B,0x0C,0x24
        });

        dtcs::ResolvedTargets nt{};
        std::string diag;
        EXPECT_TRUE(dtcs::ResolveNetSyncTargetsFromText(synth.data(), synth.size(), kVA, nt, &diag),
                    "synthetic unmodified net sync AOB must succeed");
        EXPECT_TRUE(nt.net_sync_targets_resolved && !nt.handle_net_message_already_hooked &&
                    !nt.net_session_dtor_already_hooked && !nt.net_session_leave_already_hooked &&
                    !nt.net_peer_drop_already_hooked, "unmodified net flags");
        EXPECT_EQ_U64(nt.net_session_peers_data_off, 0x1460ULL, "decoded peers_data_off");

        // Patch all 4 with 0xE9 trampolines (simulating VERSION.dll loaded first)
        for (size_t off : { size_t(0x100), size_t(0x300), size_t(0x400), size_t(0x500) }) {
            synth[off + 0] = 0xE9u;
            synth[off + 1] = 0xAAu;
            synth[off + 2] = 0xBBu;
            synth[off + 3] = 0xCCu;
            synth[off + 4] = 0xDDu;
        }
        EXPECT_TRUE(dtcs::ResolveNetSyncTargetsFromText(synth.data(), synth.size(), kVA, nt, &diag),
                    "synthetic 4x 0xE9 net sync AOB must succeed");
        EXPECT_TRUE(nt.net_sync_targets_resolved && nt.handle_net_message_already_hooked &&
                    nt.net_session_dtor_already_hooked && nt.net_session_leave_already_hooked &&
                    nt.net_peer_drop_already_hooked, "4x 0xE9 flags must all be true");

        // Corrupt byte [5] of net_session_dtor -> must reject
        synth[0x305] ^= 0xFFu;
        EXPECT_TRUE(!dtcs::ResolveNetSyncTargetsFromText(synth.data(), synth.size(), kVA, nt, &diag),
                    "corrupted net_session_dtor[5] must reject");
    }

    std::printf("PASS: Test 9 (v1.2.0 0x7D skin sync codec + CRC32 + remote skin resolution + 4/4 0xE9 net sync AOB)\n");
    return true;
}

void IgnoreText(const dtcs::ui::PodVec4*, const char*, ...) {}

bool Test10_WardrobeInput() {
    using namespace dtcs::ui;
    ToggleState key;
    EXPECT_TRUE(!key.Update(true, VK_F8, false) && key.Update(true, VK_F8, true), "F8 edge");
    EXPECT_TRUE(!key.Update(true, VK_F8, true) && !key.Update(false, VK_F8, false) &&
                !key.Update(true, VK_F8, true), "held key on focus return");
    EXPECT_TRUE(!key.Update(true, VK_F9, true) && !key.Update(true, VK_F9, false) &&
                key.Update(true, VK_F9, true), "rebind while held");
    uint8_t io[256]{};
    int suppress = 0;
    RequestWardrobeCapture(io, true, false, suppress);
    EXPECT_TRUE(io[0xC8] && io[0xCA] && !io[0x71], "capture without forcing software cursor");
    RequestWardrobeCapture(io, false, false, suppress);
    EXPECT_TRUE(io[0xC8] && io[0xCA], "preserve capture requested by Economy");
    suppress = 2;
    for (int i = 0; i < 3; ++i) {
        std::memset(io, 0, sizeof(io)); // simulate ImGui::NewFrame
        RequestWardrobeCapture(io, false, i == 0, suppress);
        EXPECT_TRUE(io[0xC8] == (i == 0) && io[0xCA] == (i < 2), "Esc suppression expires after two frames");
    }
    static uint8_t fakeIo[256]{};
    static const char* click = nullptr;
    const PodVec2 size{1920, 1080};
    std::memcpy(fakeIo + 8, &size, sizeof(size));
    WardrobeContext ctx{};
    auto& api = ctx.imgui;
    api.get_io = []() -> void* { return fakeIo; };
    api.begin = [](const char*, bool*, int) { return true; };
    api.end = []() {};
    api.button = [](const char* label, const PodVec2*) { return click && std::strstr(label, click); };
    api.same_line = [](float, float) {};
    api.text_colored = IgnoreText;
    api.push_style_color_u32 = [](int, uint32_t) {};
    api.pop_style_color = [](int) {};
    api.set_next_window_pos = [](const PodVec2*, int, const PodVec2*) {};
    api.set_next_window_size = [](const PodVec2*, int) {};
    dtcs::SkinsCatalog cat;
    cat.skins.resize(3);
    cat.skins[0].category = cat.skins[2].category = "construction";
    cat.skins[1].category = "heavy_machinery";
    ctx.catalog = &cat;
    ctx.total_outfits = 7;
    ctx.avatar_injected = true;
    int selected = -1;
    ctx.user = &selected;
    ctx.on_select_outfit = [](void* user, int idx, bool) { *static_cast<int*>(user) = idx; };
    ResetUiState();
    SetPanelOpen(true);
    ctx.nav.next_cat = ctx.nav.next_skin = true;
    RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(selected == 4, "keyboard enters filtered category");
    ctx.nav = {};
    ctx.active_outfit_index = selected;
    click = "##dtcs_next";
    RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(selected == 6, "mouse skips nonmatching row");
    click = "##dtcs_rnd";
    selected = -1;
    RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(selected == 6, "random button stays in category without repeating");
    click = nullptr;
    ctx.nav.next_cat = ctx.nav.random = true;
    RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(selected == 5, "R selects singleton");
    selected = -1;
    RenderWardrobeOverlay(ctx);
    EXPECT_TRUE(selected == -1, "R ignores empty category");
    ResetUiState();
    std::puts("PASS: Test 10 (focus, capture, Esc, filtered mouse and keyboard via mock ImGui)");
    return true;
}

bool Test11_SessionBoundaries() {
    using namespace dtcs::sync;
    int first{}, second{};
    EXPECT_TRUE(CanApplySnapshot(&first, &first, nullptr) && !CanApplySnapshot(&first, nullptr, &first) &&
                !CanApplySnapshot(&first, &second, nullptr) && !CanApplySnapshot(&first, &first, &first), "late snapshot after Bye");
    const dtcs::CoopGameSnapshot host{true, true, true, 0, 43};
    for (int slot = 1; slot < 64; ++slot) {
        EXPECT_EQ_U64(dtcs::ResolveOutfitForSlot(slot, 23, 44, host), 1 + (slot - 1) % 3, "unsynced guests remain vanilla");
    }
    EXPECT_TRUE(EncodeClientSkinAnnounce(0, "road").empty(), "guest cannot announce host slot");
    EXPECT_TRUE(EncodeHostSkinSnapshot({{1, "road"}}).empty(), "host required");
    EXPECT_TRUE(EncodeHostSkinSnapshot({{0, "road"}, {0, "other"}}).empty(), "duplicate slot");
    std::vector<SkinSlotEntry> large;
    for (int i = 0; i < 64; ++i) large.push_back({i, std::string(64, 'a')});
    EXPECT_TRUE(EncodeHostSkinSnapshot(large).empty(), "never send a truncated authoritative snapshot");
    for (uint8_t slot : {uint8_t{0}, uint8_t{2}}) {
        auto bytes = EncodeHostSkinSnapshot({{0, "road"}, {2, "other"}});
        bytes[12] = slot == 0 ? 0 : 1;
        bytes[22] = slot;
        auto payload = bytes;
        payload.erase(payload.begin() + 8, payload.begin() + 12);
        const auto crc = ComputeCrc32(payload.data(), payload.size());
        std::memcpy(bytes.data() + 8, &crc, sizeof(crc));
        SkinSyncPacket packet;
        std::string error;
        EXPECT_TRUE(!DecodeSkinSyncPacket(bytes.data(), bytes.size(), packet, &error) && packet.entries.empty() &&
                    error.find("CRC") == std::string::npos, "reject valid CRC but ambiguous snapshot");
    }
    std::puts("PASS: Test 11 (session boundaries, full snapshots, vanilla fallback)");
    return true;
}

struct WardrobeFixture {
    dtcs::Config config{};
    dtcs::SkinsCatalog catalog{};
    dtcs::ui::WardrobeContext ctx{};
    int equipped = 0;
    int commits = 0;
    int edits = 0;
    std::string persisted;
    bool balanced = true;

    WardrobeFixture() {
        using namespace mock_wardrobe_ui;
        dtcs::ui::ResetUiState();
        dtcs::ui::SetPanelOpen(true);
        g_s = State{};
        SetDisp(3840, 2160);
        for (int i = 1; i <= 48; ++i) {
            dtcs::SkinEntry entry;
            entry.id = "crew_" + std::to_string(i);
            entry.name_en = "Crew " + std::to_string(i);
            entry.name_ru = "Рабочий " + std::to_string(i);
            entry.category = i % 2 ? "construction" : "expedition";
            if (i > 40) entry.collection = "field_crew";
            catalog.skins.push_back(std::move(entry));
        }
        ctx.imgui = MakeApi();
        ctx.catalog = &catalog;
        ctx.config = &config;
        ctx.total_outfits = 52;
        ctx.avatar_injected = true;
        ctx.user = this;
        ctx.on_select_outfit = [](void* user, int idx, bool) {
            auto& f = *static_cast<WardrobeFixture*>(user);
            f.equipped = idx;
            ++f.commits;
            f.config.selected_skin = dtcs::OutfitIndexToSkinId(idx, f.catalog);
            f.persisted = dtcs::SerializeConfigToml(f.config);
        };
        ctx.on_config_changed = [](void* user) {
            auto& f = *static_cast<WardrobeFixture*>(user);
            ++f.edits;
            f.persisted = dtcs::SerializeConfigToml(f.config);
        };
    }
    ~WardrobeFixture() { dtcs::ui::ResetUiState(); }
    void Frame(const char* click = "") {
        auto& state = mock_wardrobe_ui::g_s;
        state.click = click;
        state.labels.clear();
        state.fullWidthAutoHeightRows = 0;
        ctx.active_outfit_index = equipped;
        dtcs::ui::RenderWardrobeOverlay(ctx);
        ctx.nav = {};
        balanced = balanced && !state.idDepth && !state.windowDepth && !state.childDepth &&
                   !state.styleDepth && !state.slicedOrClippedBtn && state.click.empty();
    }
    bool Saw(const char* label) const {
        const auto& labels = mock_wardrobe_ui::g_s.labels;
        return std::any_of(labels.begin(), labels.end(), [&](const std::string& s) {
            return s.find(label) != std::string::npos;
        });
    }
};

bool Test12_FavoritesAndCollections() {
    WardrobeFixture f;
    f.config.favorite_skins.insert("not_in_this_catalog");
    f.Frame("##cat_fav");
    EXPECT_TRUE(f.Saw("Favorites (0)") && !mock_wardrobe_ui::g_s.fullWidthAutoHeightRows, "ignore missing favorites without remapping them to vanilla");
    f.Frame("##dtcs_next");
    f.Frame("##dtcs_rnd");
    EXPECT_TRUE(!f.commits, "empty favorites never equip an unfiltered look");
    f.ctx.nav.favorite = true;
    f.Frame();
    f.Frame(); // Rebuild the visible rows after applying the key at end of frame.
    EXPECT_TRUE(f.Saw("Favorites (1)") && f.Saw("* V1") && f.edits == 1 && !f.commits, "keyboard star for vanilla");
    f.Frame("##cat_new");
    EXPECT_TRUE(f.Saw("New (8)") && f.Saw("#48") && !f.Saw("#40") && mock_wardrobe_ui::g_s.fullWidthAutoHeightRows == 8,
                "featured outfits independent of profession");
    f.Frame("##dtcs_prev");
    EXPECT_TRUE(f.equipped == 51, "previous from outside a category starts at its end");
    f.Frame("Favorite [F]");
    EXPECT_TRUE(f.edits == 2 && f.config.favorite_skins.count("crew_48") && f.commits == 1, "mouse star persists canonical ID without re-equip");
    dtcs::Config loaded;
    EXPECT_TRUE(dtcs::ParseConfigToml(f.persisted, loaded) && loaded.favorite_skins.size() == 3 &&
                loaded.selected_skin == "crew_48", "save includes missing bookmark and equipped ID");
    std::swap(f.catalog.skins.front(), f.catalog.skins.back());
    f.config = loaded;
    f.equipped = dtcs::ResolveSelectedOutfitIndex(loaded, f.catalog);
    f.ctx.use_ru = true;
    f.ctx.nav.next_cat = true;
    f.Frame();
    EXPECT_TRUE(f.Saw("Избранное (2)") && f.Saw("* #01  Рабочий 48") && f.Saw("* V1") &&
                mock_wardrobe_ui::g_s.fullWidthAutoHeightRows == 2, "language and reordering do not break favorites");
    f.ctx.nav.favorite = true;
    f.Frame();
    f.Frame();
    EXPECT_TRUE(!f.Saw("Рабочий 48") && f.Saw("Избранное (1)") && f.equipped == 4, "removing active favorite does not change clothing");
    f.ctx.nav.random = true;
    f.Frame();
    EXPECT_TRUE(f.equipped == 0 && f.commits == 2, "one remaining vanilla favorite");
    f.Frame("Убрать отметку [F]");
    f.Frame("##dtcs_prev");
    EXPECT_TRUE(f.commits == 2 && f.Saw("Избранное (0)"), "empty after removal");
    f.ctx.nav.next_cat = true;
    f.Frame();
    EXPECT_TRUE(mock_wardrobe_ui::g_s.fullWidthAutoHeightRows == 52, "keyboard wraps to All");
    f.ctx.avatar_injected = false;
    f.Frame();
    EXPECT_TRUE(!f.Saw("##cat_new") && f.Saw("Все (4)") && mock_wardrobe_ui::g_s.fullWidthAutoHeightRows == 4, "vanilla-only fallback");
    f.ctx.save_failed = true;
    f.Frame("##dtcs_retry");
    EXPECT_TRUE(f.edits == 5 && f.commits == 2 && f.balanced, "failed settings can be retried without co-op traffic");
    f.config.selected_skin = "not_installed";
    f.ctx.save_failed = false;
    f.Frame("##dtcs_van");
    f.Frame("##dtcs_van");
    EXPECT_TRUE(f.config.selected_skin == "vanilla_0" && f.edits == 6 && f.commits == 2 && f.balanced,
                "explicit default clears an unavailable ID exactly once without broadcasting");
    std::puts("PASS: Test 12 (persistent favorites, reordered catalog, missing IDs, collection and save retry)");
    return true;
}

bool Test13_PrivateFitting() {
    using namespace dtcs::ui;
    WardrobeFixture f;
    f.Frame("#01  Crew 1");
    const std::string before = f.persisted;
    f.ctx.nav.try_on = true;
    f.Frame();
    f.Frame("##cat_new");
    f.ctx.nav.next_skin = true;
    f.Frame();
    EXPECT_TRUE(IsTryingOn() && DisplayedOutfitIndex(f.equipped) == 44 && f.equipped == 4 && f.persisted == before,
                "keyboard fitting changes only the rendered index");
    f.Frame("#48  Crew 48");
    const int preview = DisplayedOutfitIndex(f.equipped);
    const dtcs::CoopGameSnapshot guest{true, true, false, 2, 51};
    EXPECT_TRUE(preview == 51 && dtcs::ResolveOutfitForSlot(2, preview, 52, guest) == 51 &&
                dtcs::ResolveOutfitForSlot(0, preview, 52, guest, 3) == 3 &&
                dtcs::ComputeLocalGlobalOutfitValue(preview, 52, guest, 3) == 3,
                "guest's local preview never replaces the host");
    f.Frame("Favorite [F]");
    dtcs::Config during;
    EXPECT_TRUE(dtcs::ParseConfigToml(f.persisted, during) && during.selected_skin == "crew_1" &&
                during.favorite_skins.count("crew_48") && f.commits == 1, "bookmarking a preview cannot persist its index");
    f.Frame("Cancel [P]");
    EXPECT_TRUE(!IsTryingOn() && DisplayedOutfitIndex(f.equipped) == 4 && f.commits == 1, "mouse cancel");
    for (int close = 0; close < 3; ++close) {
        f.Frame("Try on [P]");
        f.Frame("##dtcs_next");
        if (close == 0) f.Frame("##dtcs_close");
        else if (close == 1) TogglePanel();
        else SetPanelOpen(false);
        EXPECT_TRUE(!IsPanelOpen() && !IsTryingOn() && DisplayedOutfitIndex(f.equipped) == 4 && f.commits == 1,
                    "X/F8/Esc all discard the fitting");
        SetPanelOpen(true);
    }
    f.Frame("Try on [P]");
    f.Frame("##dtcs_next");
    f.ctx.nav.apply = true;
    f.Frame("##dtcs_rnd");
    EXPECT_TRUE(!IsTryingOn() && f.commits == 2 && f.equipped == 44 && f.config.selected_skin == "crew_41",
                "Enter commits exactly once even with a simultaneous click");
    f.Frame("Try on [P]");
    f.Frame("Wear [Enter]");
    EXPECT_TRUE(!IsTryingOn() && f.commits == 2, "no-op fitting does not re-announce or save");
    f.Frame("Try on [P]");
    f.Frame("##dtcs_van");
    EXPECT_TRUE(f.equipped == 44 && DisplayedOutfitIndex(f.equipped) == 0, "vanilla button respects private mode");
    f.Frame("Wear [Enter]");
    EXPECT_TRUE(f.equipped == 0 && f.commits == 3 && f.balanced, "mouse apply, balanced ImGui stacks");
    f.ctx.nav.next_skin = true;
    f.Frame("Try on [P]");
    EXPECT_TRUE(IsTryingOn() && f.commits == 3, "clicking Try on takes priority over an arrow edge");
    f.Frame("##dtcs_next");
    f.ctx.nav.apply = true;
    f.Frame("Cancel [P]");
    EXPECT_TRUE(!IsTryingOn() && f.commits == 3, "cancel beats a simultaneous Enter");
    f.ctx.nav.random = true;
    f.Frame("Try on [P]");
    f.Frame("##dtcs_next");
    f.ctx.nav.apply = true;
    f.Frame("##dtcs_close");
    EXPECT_TRUE(!IsPanelOpen() && !IsTryingOn() && f.commits == 3 && f.balanced, "close beats pending preview confirmation");
    std::puts("PASS: Test 13 (private fitting, guest slot isolation, all close paths, single commit)");
    return true;
}

bool Test14_FilteredShuffle() {
    WardrobeFixture f;
    for (const auto& item : std::vector<std::pair<const char*, int>>{{"##cat_new", 8}, {"##cat_all", 52}, {"##cat_van", 4}}) {
        f.Frame(item.first);
        for (int cycle = 0; cycle < 8; ++cycle) {
            std::set<int> seen;
            for (int i = 0; i < item.second; ++i) {
                const int prior = f.equipped;
                if (i % 2) f.Frame("##dtcs_rnd");
                else { f.ctx.nav.random = true; f.Frame(); }
                EXPECT_TRUE(f.equipped != prior && seen.insert(f.equipped).second, "no repeats within complete cycles, including boundary protection");
                if (item.second == 8) EXPECT_TRUE(f.equipped >= 44 && f.equipped <= 51, "new filter");
                if (item.second == 4) EXPECT_TRUE(f.equipped >= 0 && f.equipped < 4, "vanilla filter");
            }
        }
    }
    f.config.favorite_skins = {"crew_48", "vanilla_3", "crew_1"};
    f.Frame("##cat_fav");
    f.Frame("##dtcs_rnd");
    const int removed = f.equipped;
    f.ctx.nav.favorite = true;
    f.Frame();
    for (int i = 0; i < 16; ++i) {
        f.Frame("##dtcs_rnd");
        EXPECT_TRUE(f.equipped != removed && f.config.favorite_skins.count(f.config.selected_skin), "deck invalidation after unstar");
    }
    EXPECT_TRUE(f.balanced, "no ImGui imbalance after repeated shuffle");
    std::puts("PASS: Test 14 (filtered no-repeat shuffle, mixed controls, dynamic favorites)");
    return true;
}

bool Test15_ShippedCatalog(const std::wstring& root) {
    dtcs::SkinsCatalog cat;
    std::string error;
    EXPECT_TRUE(dtcs::LoadSkinsCatalogFromDir(root, cat, &error), error.c_str());
    EXPECT_TRUE(cat.version == "1.3.0" && cat.skins.size() == 48, "exact shipped v1.3.0 catalog");
    const char* expected[] = {"glass_installer", "cable_layer", "tire_service", "pump_operator",
                              "drone_pilot", "field_camera", "river_guide", "weather_scout"};
    dtcs::SkinsCatalog legacy = cat;
    legacy.skins.resize(40);
    for (int idx = 0; idx < 52; ++idx) {
        const auto id = dtcs::OutfitIndexToSkinId(idx, cat);
        dtcs::Config cfg;
        cfg.selected_skin = id;
        EXPECT_TRUE(dtcs::ResolveSelectedOutfitIndex(cfg, cat) == idx, "local ID round-trip");
        const auto frame = dtcs::sync::EncodeClientSkinAnnounce(1, id);
        dtcs::sync::SkinSyncPacket decoded;
        EXPECT_TRUE(dtcs::sync::DecodeSkinSyncPacket(frame.data(), frame.size(), decoded) && decoded.entries.size() == 1 &&
                    dtcs::sync::ResolveRemoteSkinIdToOutfitIndex(decoded.entries[0].skin_id, cat, 52) == idx, "wire ID round-trip");
        EXPECT_TRUE(dtcs::sync::ResolveRemoteSkinIdToOutfitIndex(id, legacy, 44) == (idx < 44 ? idx : -1), "old clients keep old IDs and skip new ones");
        const int arg = dtcs::MapOutfitToEmitGarmentsArg(idx, 51);
        EXPECT_TRUE((arg <= 0 ? 0 : 1 + (arg - 1) % 51) == idx, "avatar mapping including last custom look");
        if (idx < 4) continue;
        const auto& skin = cat.skins[static_cast<size_t>(idx - 4)];
        EXPECT_TRUE(skin.summer_garments.size() == 2 && skin.winter_garments.size() == 2 && skin.textures.size() == 5,
                    "two seasonal gear pairs and five workwear textures");
        EXPECT_TRUE(idx < 44 ? skin.collection.empty() : (skin.collection == "field_crew" && id == expected[idx - 44]), "new IDs appended and tagged");
    }
    const auto text = dtcs::InjectOutfitsIntoAvatarToml("[figure]\n[[figure.outfit]]\n[[figure.outfit]]\n[[figure.outfit]]\n[photo_camera]\n", cat);
    size_t count = 0;
    for (size_t p = 0; (p = text.find("[[figure.outfit]]", p)) != std::string::npos; ++p) ++count;
    EXPECT_TRUE(count == 51 && text.find("gear_48_w.skin") < text.find("[photo_camera]"), "51 alternatives plus the default look");
    WardrobeFixture f;
    f.ctx.catalog = &cat;
    f.Frame();
    EXPECT_TRUE(f.Saw("Construction (12)") && f.Saw("Machinery (13)") && f.Saw("Services (12)") && f.Saw("Expedition (11)") &&
                f.Saw("All (52)") && f.Saw("New (8)") && f.Saw("Vanilla (4)"), "shipped counts in English");
    f.ctx.use_ru = true;
    f.Frame("##cat_new");
    EXPECT_TRUE(f.Saw("Новинки (8)") && f.Saw("Метеонаблюдатель") && f.balanced, "shipped collection in Russian");
    std::puts("PASS: Test 15 (shipped 48 + 4 looks, seasonal references, append-only IDs, v1 co-op fallback)");
    return true;
}

} // namespace

int wmain(int argc, wchar_t** argv) {
    SetConsoleOutputCP(CP_UTF8);

    std::wstring dllPath;
    std::wstring exePath = L"G:\\Steam\\steamapps\\common\\Dirt Town\\dirttown.exe";

    if (argc >= 2 && argv[1] && argv[1][0] != L'\0') {
        dllPath = argv[1];
    }
    if (argc >= 3 && argv[2] && argv[2][0] != L'\0') {
        exePath = argv[2];
    }

    Test1_SkinsCatalogParsing();
    Test2_AvatarTomlInjectionAndEscaping();
    Test3_VirtualAssetPathSecurity();
    Test4_ConfigRoundTripAndResolution();
    Test5_AobVerificationAndE9Compat(exePath);

    if (!dllPath.empty()) {
        Test6_DxgiDllPeVerification(dllPath);
    } else {
        std::printf("SKIP: Test 6 (pass path to dxgi.dll as argv[1] to verify PE imports/exports)\n");
    }
    Test7_V111AdaptiveWardrobeLayoutAndScaling();
    Test8_CoopOutfitResolutionAndPatch();
    Test9_CoopSkinSyncCodecAndNetAob();
    Test10_WardrobeInput();
    Test11_SessionBoundaries();
    Test12_FavoritesAndCollections();
    Test13_PrivateFitting();
    Test14_FilteredShuffle();
    if (argc >= 4) Test15_ShippedCatalog(argv[3]);
    else std::puts("SKIP: Test 15 (pass assets or extracted ZIP root as argv[3])");

    if (g_failures > 0) {
        std::fprintf(stderr, "\nTOTAL FAILURES: %d\n", g_failures);
        return 1;
    }

    std::printf("\nALL TESTS PASSED\n");
    return 0;
}
