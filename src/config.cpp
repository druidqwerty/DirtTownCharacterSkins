#include "config.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <string_view>

namespace dtcs {
namespace {

constexpr uint64_t kMaxConfigBytes = 256ull * 1024ull;

std::string_view TrimAscii(std::string_view sv) {
    size_t start = 0;
    while (start < sv.size() &&
           (sv[start] == ' ' || sv[start] == '\t' || sv[start] == '\r' || sv[start] == '\n')) {
        ++start;
    }
    size_t end = sv.size();
    while (end > start &&
           (sv[end - 1] == ' ' || sv[end - 1] == '\t' || sv[end - 1] == '\r' || sv[end - 1] == '\n')) {
        --end;
    }
    return sv.substr(start, end - start);
}

std::string_view StripComment(std::string_view line) {
    bool inBasic = false;
    bool inLiteral = false;
    bool escaped = false;
    for (size_t i = 0; i < line.size(); ++i) {
        const char c = line[i];
        if (inBasic) {
            if (escaped) {
                escaped = false;
            } else if (c == '\\') {
                escaped = true;
            } else if (c == '"') {
                inBasic = false;
            }
        } else if (inLiteral) {
            if (c == '\'') {
                inLiteral = false;
            }
        } else {
            if (c == '"') {
                inBasic = true;
            } else if (c == '\'') {
                inLiteral = true;
            } else if (c == '#') {
                return line.substr(0, i);
            }
        }
    }
    return line;
}

bool ParseQuotedString(std::string_view raw, std::string& out) {
    out.clear();
    const std::string_view sv = TrimAscii(raw);
    if (sv.size() < 2) {
        return false;
    }
    if (sv.front() == '"' && sv.back() == '"') {
        std::string res;
        size_t i = 1;
        const size_t end = sv.size() - 1;
        while (i < end) {
            const char c = sv[i++];
            if (c == '\\') {
                if (i >= end) {
                    return false;
                }
                const char esc = sv[i++];
                switch (esc) {
                    case '\\': res.push_back('\\'); break;
                    case '"':  res.push_back('"');  break;
                    case 'n':  res.push_back('\n'); break;
                    case 'r':  res.push_back('\r'); break;
                    case 't':  res.push_back('\t'); break;
                    default:   res.push_back(esc);  break;
                }
                continue;
            }
            res.push_back(c);
        }
        out = std::move(res);
        return true;
    }
    if (sv.front() == '\'' && sv.back() == '\'') {
        out.assign(sv.substr(1, sv.size() - 2));
        return true;
    }
    return false;
}

// The writer uses a single-line TOML array of plain, quoted ASCII IDs. Do not
// interpret indices or resolve missing IDs here: they may belong to a newer pack.
void ParseFavorites(std::string_view value, Config& cfg) {
    if (value.size() < 2 || value.front() != '[' || value.back() != ']') return;
    value = value.substr(1, value.size() - 2);
    cfg.favorite_skins.clear();
    while (!value.empty() && cfg.favorite_skins.size() < kMaxFavorites) {
        const auto comma = value.find(',');
        const auto item = TrimAscii(value.substr(0, comma));
        if (item.size() >= 3 && (item.front() == '"' || item.front() == '\'') && item.back() == item.front()) {
            const auto id = item.substr(1, item.size() - 2);
            if (IsValidSkinId(id)) cfg.favorite_skins.emplace(id);
        }
        if (comma == std::string_view::npos) break;
        value.remove_prefix(comma + 1);
    }
}

bool ParseBoolValue(std::string_view raw, bool& out) {
    const std::string_view sv = TrimAscii(raw);
    if (sv == "true") {
        out = true;
        return true;
    }
    if (sv == "false") {
        out = false;
        return true;
    }
    return false;
}

bool ParseNonNegInt(std::string_view raw, int& outVal) {
    const std::string_view sv = TrimAscii(raw);
    if (sv.empty() || sv.size() > 6) {
        return false;
    }
    int v = 0;
    for (char c : sv) {
        if (c < '0' || c > '9') {
            return false;
        }
        v = v * 10 + (c - '0');
    }
    outVal = v;
    return true;
}

bool ReadFileUtf8(const std::wstring& path, std::string& out) {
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
    if (!GetFileSizeEx(h, &sz) || sz.QuadPart < 0 || static_cast<uint64_t>(sz.QuadPart) > kMaxConfigBytes) {
        CloseHandle(h);
        return false;
    }
    const size_t total = static_cast<size_t>(sz.QuadPart);
    out.resize(total);
    size_t offset = 0;
    while (offset < total) {
        const DWORD chunk = static_cast<DWORD>((std::min)(total - offset, static_cast<size_t>(65536)));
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

bool WriteAllBytes(HANDLE h, const char* data, size_t len) {
    size_t offset = 0;
    while (offset < len) {
        const DWORD chunk = static_cast<DWORD>((std::min)(len - offset, static_cast<size_t>(65536)));
        DWORD written = 0;
        if (!WriteFile(h, data + offset, chunk, &written, nullptr) || written == 0) {
            return false;
        }
        offset += static_cast<size_t>(written);
    }
    return true;
}

} // namespace

std::string NormalizeLanguage(std::string_view lang) {
    std::string lower;
    lower.reserve(lang.size());
    for (char c : TrimAscii(lang)) {
        lower.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
    }
    if (lower == "ru" || lower == "en" || lower == "auto") {
        return lower;
    }
    return "auto";
}

std::string NormalizeToggleKey(std::string_view key) {
    std::string upper;
    upper.reserve(key.size());
    for (char c : TrimAscii(key)) {
        upper.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(c))));
    }
    if (upper == "F7" || upper == "F8" || upper == "F9" || upper == "F10") {
        return upper;
    }
    return "F8";
}

int ToggleKeyToVk(std::string_view key) {
    const std::string norm = NormalizeToggleKey(key);
    if (norm == "F7")  return 0x76; // VK_F7
    if (norm == "F8")  return 0x77; // VK_F8
    if (norm == "F9")  return 0x78; // VK_F9
    if (norm == "F10") return 0x79; // VK_F10
    return 0x77;
}

bool ShouldUseRussian(const Config& cfg) {
    const std::string norm = NormalizeLanguage(cfg.language);
    if (norm == "ru") {
        return true;
    }
    if (norm == "en") {
        return false;
    }
    const LANGID langId = GetUserDefaultUILanguage();
    return PRIMARYLANGID(langId) == LANG_RUSSIAN;
}

bool ParseConfigToml(std::string_view content, Config& out, std::string* errOut) {
    out = Config{};
    if (errOut) {
        errOut->clear();
    }

    if (content.size() >= 3 &&
        static_cast<unsigned char>(content[0]) == 0xEFu &&
        static_cast<unsigned char>(content[1]) == 0xBBu &&
        static_cast<unsigned char>(content[2]) == 0xBFu) {
        content.remove_prefix(3);
    }

    bool activeSection = true; // Accept root-level keys and [settings]
    std::string pendingFavorites;
    size_t pos = 0;
    while (pos <= content.size()) {
        size_t nl = content.find('\n', pos);
        if (nl == std::string_view::npos) {
            nl = content.size();
        }
        std::string_view line = content.substr(pos, nl - pos);
        if (!line.empty() && line.back() == '\r') {
            line.remove_suffix(1);
        }
        pos = (nl < content.size()) ? (nl + 1) : (content.size() + 1);

        const std::string_view clean = TrimAscii(StripComment(line));
        if (clean.empty()) {
            continue;
        }
        if (!pendingFavorites.empty()) {
            if (clean.front() == '[' || clean.find('=') != std::string_view::npos) {
                pendingFavorites.clear(); // Malformed array: do not swallow the next setting.
            } else {
                pendingFavorites.push_back(' ');
                pendingFavorites.append(clean);
                if (clean.back() == ']') {
                    ParseFavorites(pendingFavorites, out);
                    pendingFavorites.clear();
                }
                continue;
            }
        }
        if (clean.front() == '[' && clean.back() == ']') {
            const std::string_view sec = TrimAscii(clean.substr(1, clean.size() - 2));
            activeSection = (sec == "settings");
            continue;
        }
        if (!activeSection) {
            continue;
        }

        const size_t eq = clean.find('=');
        if (eq == std::string_view::npos) {
            continue;
        }
        const std::string_view key = TrimAscii(clean.substr(0, eq));
        const std::string_view val = TrimAscii(clean.substr(eq + 1));

        if (key == "selected_skin") {
            std::string s;
            int idx = 0;
            if (ParseQuotedString(val, s) && !s.empty()) {
                out.selected_skin = std::move(s);
            } else if (ParseNonNegInt(val, idx)) {
                out.selected_skin = std::to_string(idx);
            }
        } else if (key == "favorite_skins") {
            if (!val.empty() && val.front() == '[' && val.back() != ']') pendingFavorites.assign(val);
            else ParseFavorites(val, out);
        } else if (key == "open_on_start") {
            ParseBoolValue(val, out.open_on_start);
        } else if (key == "language") {
            std::string s;
            if (ParseQuotedString(val, s)) {
                out.language = NormalizeLanguage(s);
            }
        } else if (key == "toggle_key") {
            std::string s;
            if (ParseQuotedString(val, s)) {
                out.toggle_key = NormalizeToggleKey(s);
            }
        } else if (key == "show_startup_toast") {
            bool b = true;
            if (ParseBoolValue(val, b)) {
                out.show_startup_toast = b;
            }
        } else if (key == "show_change_toast") {
            bool b = true;
            if (ParseBoolValue(val, b)) {
                out.show_change_toast = b;
            }
        }
    }

    return true;
}

std::string SerializeConfigToml(const Config& cfg) {
    std::string out;
    out.reserve(512);
    out.append("# Dirt Town: Character Skins Pack configuration\n");
    out.append("selected_skin = \"");
    out.append(EscapeTomlString(cfg.selected_skin.empty() ? "vanilla_0" : cfg.selected_skin));
    out.append("\"\n");
    out.append("language = \"");
    out.append(NormalizeLanguage(cfg.language));
    out.append("\"\n");
    out.append("toggle_key = \"");
    out.append(NormalizeToggleKey(cfg.toggle_key));
    out.append("\"\n");
    out.append("favorite_skins = [");
    size_t written = 0;
    for (const auto& id : cfg.favorite_skins) {
        if (!IsValidSkinId(id)) continue;
        if (written == kMaxFavorites) break;
        if (written++) out.append(", ");
        out.append("\"").append(id).append("\"");
    }
    out.append("]\nopen_on_start = ");
    out.append(cfg.open_on_start ? "true\n" : "false\n");
    out.append("show_startup_toast = ");
    out.append(cfg.show_startup_toast ? "true\n" : "false\n");
    out.append("show_change_toast = ");
    out.append(cfg.show_change_toast ? "true\n" : "false\n");
    return out;
}

bool LoadConfigFromDir(const std::wstring& gameDir, Config& out, std::string* errOut) {
    out = Config{};
    if (errOut) {
        errOut->clear();
    }
    if (gameDir.empty()) {
        if (errOut) {
            *errOut = "empty game directory";
        }
        return false;
    }

    const std::wstring path = gameDir + L"\\character_skins_config.toml";
    std::string raw;
    if (!ReadFileUtf8(path, raw)) {
        if (errOut) {
            *errOut = "character_skins_config.toml not found (using defaults)";
        }
        return false;
    }
    if (!ParseConfigToml(raw, out, errOut)) {
        return false;
    }
    out.loaded_from_file = true;
    return true;
}

bool SaveConfigToDir(const std::wstring& gameDir, const Config& cfg, std::string* errOut) {
    if (errOut) {
        errOut->clear();
    }
    if (gameDir.empty()) {
        if (errOut) {
            *errOut = "empty game directory";
        }
        return false;
    }

    const std::string text = SerializeConfigToml(cfg);
    const std::wstring dstPath = gameDir + L"\\character_skins_config.toml";
    const std::wstring tmpPath = dstPath + L".tmp." + std::to_wstring(GetCurrentProcessId()) +
                                 L"." + std::to_wstring(GetCurrentThreadId()) + L"." + std::to_wstring(GetTickCount64());

    HANDLE h = CreateFileW(
        tmpPath.c_str(),
        GENERIC_WRITE,
        0,
        nullptr,
        CREATE_NEW,
        FILE_ATTRIBUTE_NORMAL,
        nullptr
    );
    if (h == INVALID_HANDLE_VALUE) {
        if (errOut) {
            *errOut = "CreateFileW failed for temp config";
        }
        return false;
    }

    const bool okWrite = WriteAllBytes(h, text.data(), text.size());
    const bool okFlush = okWrite && (FlushFileBuffers(h) != 0);
    CloseHandle(h);

    if (!okWrite || !okFlush) {
        DeleteFileW(tmpPath.c_str());
        if (errOut) {
            *errOut = "WriteFile/FlushFileBuffers failed for temp config";
        }
        return false;
    }

    if (!MoveFileExW(tmpPath.c_str(), dstPath.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        DeleteFileW(tmpPath.c_str());
        if (errOut) {
            *errOut = "MoveFileExW failed for character_skins_config.toml";
        }
        return false;
    }

    return true;
}

int ResolveSelectedOutfitIndex(const Config& cfg, const SkinsCatalog& catalog) {
    const int totalOutfits = kVanillaOutfitCount + static_cast<int>(catalog.skins.size());
    if (totalOutfits <= 0) {
        return 0;
    }

    const std::string_view sel = TrimAscii(cfg.selected_skin);
    if (sel.empty()) {
        return 0;
    }

    // "vanilla_0" .. "vanilla_3"
    if (sel == "vanilla_0") return 0;
    if (sel == "vanilla_1") return 1;
    if (sel == "vanilla_2") return 2;
    if (sel == "vanilla_3") return 3;

    // Match custom skin id
    for (size_t i = 0; i < catalog.skins.size(); ++i) {
        if (catalog.skins[i].id == sel) {
            return kVanillaOutfitCount + static_cast<int>(i);
        }
    }

    // Legacy numeric index, bounded by the installed catalog.
    int numericIdx = 0;
    if (ParseNonNegInt(sel, numericIdx)) {
        return std::clamp(numericIdx, 0, totalOutfits - 1);
    }

    return 0;
}

std::string OutfitIndexToSkinId(int outfitIndex, const SkinsCatalog& catalog) {
    if (outfitIndex >= 0 && outfitIndex < kVanillaOutfitCount) {
        return "vanilla_" + std::to_string(outfitIndex);
    }
    const int customIdx = outfitIndex - kVanillaOutfitCount;
    if (customIdx >= 0 && static_cast<size_t>(customIdx) < catalog.skins.size()) {
        return catalog.skins[static_cast<size_t>(customIdx)].id;
    }
    return "vanilla_0";
}

} // namespace dtcs
