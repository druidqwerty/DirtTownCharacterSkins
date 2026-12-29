#include "skins_catalog.h"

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
#include <cstdio>
#include <cstring>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace dtcs {
namespace {

constexpr uint64_t kMaxCatalogBytes = 4ull * 1024ull * 1024ull;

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

std::string_view StripLineComment(std::string_view line) {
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

void AppendUtf8Codepoint(std::string& out, uint32_t cp) {
    if (cp > 0x10FFFFu || (cp >= 0xD800u && cp <= 0xDFFFu)) {
        cp = 0xFFFDu;
    }
    if (cp <= 0x7Fu) {
        out.push_back(static_cast<char>(cp));
    } else if (cp <= 0x7FFu) {
        out.push_back(static_cast<char>(0xC0u | (cp >> 6)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    } else if (cp <= 0xFFFFu) {
        out.push_back(static_cast<char>(0xE0u | (cp >> 12)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 6) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    } else {
        out.push_back(static_cast<char>(0xF0u | (cp >> 18)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 12) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 6) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    }
}

bool ParseHexDigits(std::string_view sv, size_t pos, size_t count, uint32_t& outVal) {
    if (pos + count > sv.size()) {
        return false;
    }
    uint32_t v = 0;
    for (size_t i = 0; i < count; ++i) {
        const unsigned char c = static_cast<unsigned char>(sv[pos + i]);
        uint32_t d = 0;
        if (c >= '0' && c <= '9') {
            d = static_cast<uint32_t>(c - '0');
        } else if (c >= 'a' && c <= 'f') {
            d = static_cast<uint32_t>(10 + (c - 'a'));
        } else if (c >= 'A' && c <= 'F') {
            d = static_cast<uint32_t>(10 + (c - 'A'));
        } else {
            return false;
        }
        v = (v << 4) | d;
    }
    outVal = v;
    return true;
}

bool ParseTomlStringAt(std::string_view sv, size_t& pos, std::string& out) {
    out.clear();
    while (pos < sv.size() && (sv[pos] == ' ' || sv[pos] == '\t' || sv[pos] == '\r' || sv[pos] == '\n')) {
        ++pos;
    }
    if (pos >= sv.size()) {
        return false;
    }

    if (sv[pos] == '"') {
        ++pos;
        std::string res;
        while (pos < sv.size()) {
            const char c = sv[pos++];
            if (c == '\\') {
                if (pos >= sv.size()) {
                    return false;
                }
                const char esc = sv[pos++];
                switch (esc) {
                    case '\\': res.push_back('\\'); break;
                    case '"':  res.push_back('"');  break;
                    case 'n':  res.push_back('\n'); break;
                    case 'r':  res.push_back('\r'); break;
                    case 't':  res.push_back('\t'); break;
                    case 'b':  res.push_back('\b'); break;
                    case 'f':  res.push_back('\f'); break;
                    case 'u': {
                        uint32_t cp = 0;
                        if (!ParseHexDigits(sv, pos, 4, cp)) {
                            return false;
                        }
                        pos += 4;
                        AppendUtf8Codepoint(res, cp);
                        break;
                    }
                    case 'U': {
                        uint32_t cp = 0;
                        if (!ParseHexDigits(sv, pos, 8, cp)) {
                            return false;
                        }
                        pos += 8;
                        AppendUtf8Codepoint(res, cp);
                        break;
                    }
                    default:
                        return false;
                }
                continue;
            }
            if (c == '"') {
                out = std::move(res);
                return true;
            }
            res.push_back(c);
        }
        return false;
    }

    if (sv[pos] == '\'') {
        ++pos;
        const size_t start = pos;
        while (pos < sv.size() && sv[pos] != '\'') {
            ++pos;
        }
        if (pos >= sv.size()) {
            return false;
        }
        out.assign(sv.substr(start, pos - start));
        ++pos;
        return true;
    }

    return false;
}

bool ParseTomlStringValue(std::string_view raw, std::string& out) {
    size_t pos = 0;
    if (!ParseTomlStringAt(raw, pos, out)) {
        return false;
    }
    const std::string_view rest = TrimAscii(raw.substr(pos));
    return rest.empty();
}

bool IsBareKeyChar(char c) {
    return (c >= 'a' && c <= 'z') ||
           (c >= 'A' && c <= 'Z') ||
           (c >= '0' && c <= '9') ||
           c == '_' || c == '-';
}

bool ParseInlineStringTable(
    std::string_view raw,
    std::vector<std::pair<std::string, std::string>>& outPairs
) {
    outPairs.clear();
    const std::string_view sv = TrimAscii(raw);
    if (sv.size() < 2 || sv.front() != '{' || sv.back() != '}') {
        return false;
    }

    const std::string_view inner = sv.substr(1, sv.size() - 2);
    size_t pos = 0;

    auto skipWsAndComments = [&]() {
        while (pos < inner.size()) {
            const char c = inner[pos];
            if (c == ' ' || c == '\t' || c == '\r' || c == '\n') {
                ++pos;
            } else if (c == '#') {
                while (pos < inner.size() && inner[pos] != '\n') {
                    ++pos;
                }
            } else {
                break;
            }
        }
    };

    skipWsAndComments();
    while (pos < inner.size()) {
        std::string key;
        if (inner[pos] == '"' || inner[pos] == '\'') {
            if (!ParseTomlStringAt(inner, pos, key)) {
                return false;
            }
        } else {
            const size_t kStart = pos;
            while (pos < inner.size() && IsBareKeyChar(inner[pos])) {
                ++pos;
            }
            if (pos == kStart) {
                return false;
            }
            key.assign(inner.substr(kStart, pos - kStart));
        }

        skipWsAndComments();
        if (pos >= inner.size() || inner[pos] != '=') {
            return false;
        }
        ++pos;
        skipWsAndComments();

        std::string val;
        if (!ParseTomlStringAt(inner, pos, val)) {
            return false;
        }

        if (!key.empty()) {
            outPairs.emplace_back(std::move(key), std::move(val));
        }

        skipWsAndComments();
        if (pos < inner.size()) {
            if (inner[pos] == ',') {
                ++pos;
                skipWsAndComments();
                continue;
            }
            return false;
        }
    }

    return true;
}

int CountBraceDeltaOutsideQuotes(std::string_view sv) {
    int delta = 0;
    bool inBasic = false;
    bool inLiteral = false;
    bool escaped = false;
    for (size_t i = 0; i < sv.size(); ++i) {
        const char c = sv[i];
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
                break;
            } else if (c == '{') {
                ++delta;
            } else if (c == '}') {
                --delta;
            }
        }
    }
    return delta;
}

bool SplitKeyValue(std::string_view line, std::string& outKey, std::string_view& outVal) {
    size_t pos = 0;
    while (pos < line.size() && (line[pos] == ' ' || line[pos] == '\t')) {
        ++pos;
    }
    if (pos >= line.size()) {
        return false;
    }

    if (line[pos] == '"' || line[pos] == '\'') {
        if (!ParseTomlStringAt(line, pos, outKey)) {
            return false;
        }
    } else {
        const size_t start = pos;
        while (pos < line.size() && IsBareKeyChar(line[pos])) {
            ++pos;
        }
        if (pos == start) {
            return false;
        }
        outKey.assign(line.substr(start, pos - start));
    }

    while (pos < line.size() && (line[pos] == ' ' || line[pos] == '\t')) {
        ++pos;
    }
    if (pos >= line.size() || line[pos] != '=') {
        return false;
    }
    ++pos;
    outVal = TrimAscii(line.substr(pos));
    return true;
}

bool ReadWholeFileUtf8(const std::wstring& path, uint64_t maxBytes, std::string& out) {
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
    if (!GetFileSizeEx(h, &sz) || sz.QuadPart < 0 || static_cast<uint64_t>(sz.QuadPart) > maxBytes) {
        CloseHandle(h);
        return false;
    }

    const size_t total = static_cast<size_t>(sz.QuadPart);
    out.resize(total);
    size_t offset = 0;
    while (offset < total) {
        const size_t rem = total - offset;
        const DWORD chunk = rem > 1024u * 1024u ? 1024u * 1024u : static_cast<DWORD>(rem);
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

bool IsValidUtf8(std::string_view s) {
    const size_t len = s.size();
    size_t i = 0;
    while (i < len) {
        const unsigned char b0 = static_cast<unsigned char>(s[i]);
        if (b0 <= 0x7Fu) {
            ++i;
            continue;
        }
        if (b0 >= 0xC2u && b0 <= 0xDFu) {
            if (i + 1 >= len || (static_cast<unsigned char>(s[i + 1]) & 0xC0u) != 0x80u) {
                return false;
            }
            i += 2;
            continue;
        }
        if (b0 >= 0xE0u && b0 <= 0xEFu) {
            if (i + 2 >= len) {
                return false;
            }
            const unsigned char b1 = static_cast<unsigned char>(s[i + 1]);
            const unsigned char b2 = static_cast<unsigned char>(s[i + 2]);
            if ((b1 & 0xC0u) != 0x80u || (b2 & 0xC0u) != 0x80u) {
                return false;
            }
            if ((b0 == 0xE0u && b1 < 0xA0u) || (b0 == 0xEDu && b1 >= 0xA0u)) {
                return false;
            }
            i += 3;
            continue;
        }
        if (b0 >= 0xF0u && b0 <= 0xF4u) {
            if (i + 3 >= len) {
                return false;
            }
            const unsigned char b1 = static_cast<unsigned char>(s[i + 1]);
            const unsigned char b2 = static_cast<unsigned char>(s[i + 2]);
            const unsigned char b3 = static_cast<unsigned char>(s[i + 3]);
            if ((b1 & 0xC0u) != 0x80u || (b2 & 0xC0u) != 0x80u || (b3 & 0xC0u) != 0x80u) {
                return false;
            }
            if ((b0 == 0xF0u && b1 < 0x90u) || (b0 == 0xF4u && b1 > 0x8Fu)) {
                return false;
            }
            i += 4;
            continue;
        }
        return false;
    }
    return true;
}

bool AsciiEqualsIgnoreCase(char a, char b) {
    const unsigned char ua = static_cast<unsigned char>(a);
    const unsigned char ub = static_cast<unsigned char>(b);
    const unsigned char la = (ua >= 'A' && ua <= 'Z') ? static_cast<unsigned char>(ua - 'A' + 'a') : ua;
    const unsigned char lb = (ub >= 'A' && ub <= 'Z') ? static_cast<unsigned char>(ub - 'A' + 'a') : ub;
    return la == lb;
}

bool AsciiStrEqualsIgnoreCase(std::string_view a, std::string_view b) {
    if (a.size() != b.size()) {
        return false;
    }
    for (size_t i = 0; i < a.size(); ++i) {
        if (!AsciiEqualsIgnoreCase(a[i], b[i])) {
            return false;
        }
    }
    return true;
}

bool IsSep(char c) {
    return c == '/' || c == '\\';
}

bool StripPrefixPathCI(std::string_view path, std::string_view prefixDir, std::string_view& outRest) {
    while (!prefixDir.empty() && IsSep(prefixDir.back())) {
        prefixDir.remove_suffix(1);
    }
    if (prefixDir.empty() || path.size() <= prefixDir.size()) {
        return false;
    }
    for (size_t i = 0; i < prefixDir.size(); ++i) {
        if (IsSep(prefixDir[i]) && IsSep(path[i])) {
            continue;
        }
        if (!AsciiEqualsIgnoreCase(prefixDir[i], path[i])) {
            return false;
        }
    }
    if (!IsSep(path[prefixDir.size()])) {
        return false;
    }
    size_t pos = prefixDir.size();
    while (pos < path.size() && IsSep(path[pos])) {
        ++pos;
    }
    outRest = path.substr(pos);
    return true;
}

bool HasDotDotSegment(std::string_view path) {
    size_t i = 0;
    while (i < path.size()) {
        size_t j = i;
        while (j < path.size() && !IsSep(path[j])) {
            ++j;
        }
        if (j - i == 2 && path[i] == '.' && path[i + 1] == '.') {
            return true;
        }
        i = (j < path.size()) ? (j + 1) : j;
    }
    return false;
}

std::string FormatInlineTable(const std::vector<std::pair<std::string, std::string>>& pairs) {
    std::string out = "{ ";
    for (size_t i = 0; i < pairs.size(); ++i) {
        if (i > 0) {
            out.append(", ");
        }
        out.push_back('"');
        out.append(EscapeTomlString(pairs[i].first));
        out.append("\" = \"");
        out.append(EscapeTomlString(pairs[i].second));
        out.push_back('"');
    }
    out.append(" }");
    return out;
}

void AppendUniquePairs(
    const std::vector<std::pair<std::string, std::string>>& src,
    std::vector<std::pair<std::string, std::string>>& dst,
    std::unordered_map<std::string, size_t>& indexByKey
) {
    for (const auto& kv : src) {
        if (kv.first.empty()) {
            continue;
        }
        auto it = indexByKey.find(kv.first);
        if (it == indexByKey.end()) {
            indexByKey.emplace(kv.first, dst.size());
            dst.push_back(kv);
        }
    }
}

} // namespace

std::string Utf8FromWide(std::wstring_view wide) {
    if (wide.empty()) {
        return {};
    }
    const int needed = WideCharToMultiByte(
        CP_UTF8,
        0,
        wide.data(),
        static_cast<int>(wide.size()),
        nullptr,
        0,
        nullptr,
        nullptr
    );
    if (needed <= 0) {
        return {};
    }
    std::string out(static_cast<size_t>(needed), '\0');
    const int written = WideCharToMultiByte(
        CP_UTF8,
        0,
        wide.data(),
        static_cast<int>(wide.size()),
        out.data(),
        needed,
        nullptr,
        nullptr
    );
    if (written <= 0) {
        return {};
    }
    out.resize(static_cast<size_t>(written));
    return out;
}

std::wstring WideFromUtf8(std::string_view utf8) {
    if (utf8.empty()) {
        return {};
    }
    const int needed = MultiByteToWideChar(
        CP_UTF8,
        MB_ERR_INVALID_CHARS,
        utf8.data(),
        static_cast<int>(utf8.size()),
        nullptr,
        0
    );
    if (needed <= 0) {
        return {};
    }
    std::wstring out(static_cast<size_t>(needed), L'\0');
    const int written = MultiByteToWideChar(
        CP_UTF8,
        MB_ERR_INVALID_CHARS,
        utf8.data(),
        static_cast<int>(utf8.size()),
        out.data(),
        needed
    );
    if (written <= 0) {
        return {};
    }
    out.resize(static_cast<size_t>(written));
    return out;
}

std::string EscapeTomlString(std::string_view input) {
    static constexpr char kRepl[3] = { '\xEF', '\xBF', '\xBD' };
    std::string out;
    out.reserve(input.size() + 16);

    const size_t len = input.size();
    size_t i = 0;
    while (i < len) {
        const unsigned char b0 = static_cast<unsigned char>(input[i]);
        if (b0 <= 0x7Fu) {
            switch (b0) {
                case '\\': out.append("\\\\"); break;
                case '"':  out.append("\\\""); break;
                case '\b': out.append("\\b");  break;
                case '\f': out.append("\\f");  break;
                case '\n': out.append("\\n");  break;
                case '\r': out.append("\\r");  break;
                case '\t': out.append("\\t");  break;
                default:
                    if (b0 < 0x20u || b0 == 0x7Fu) {
                        char hex[8]{};
                        _snprintf_s(hex, sizeof(hex), _TRUNCATE, "\\u%04X", static_cast<unsigned>(b0));
                        out.append(hex);
                    } else {
                        out.push_back(static_cast<char>(b0));
                    }
                    break;
            }
            ++i;
            continue;
        }

        if (b0 >= 0xC2u && b0 <= 0xDFu) {
            if (i + 1 < len && (static_cast<unsigned char>(input[i + 1]) & 0xC0u) == 0x80u) {
                out.append(input.data() + i, 2);
                i += 2;
                continue;
            }
            out.append(kRepl, 3);
            ++i;
            continue;
        }

        if (b0 >= 0xE0u && b0 <= 0xEFu) {
            if (i + 2 < len) {
                const unsigned char b1 = static_cast<unsigned char>(input[i + 1]);
                const unsigned char b2 = static_cast<unsigned char>(input[i + 2]);
                const bool valid = ((b1 & 0xC0u) == 0x80u) && ((b2 & 0xC0u) == 0x80u) &&
                                   !(b0 == 0xE0u && b1 < 0xA0u) &&
                                   !(b0 == 0xEDu && b1 >= 0xA0u);
                if (valid) {
                    out.append(input.data() + i, 3);
                    i += 3;
                    continue;
                }
            }
            out.append(kRepl, 3);
            ++i;
            continue;
        }

        if (b0 >= 0xF0u && b0 <= 0xF4u) {
            if (i + 3 < len) {
                const unsigned char b1 = static_cast<unsigned char>(input[i + 1]);
                const unsigned char b2 = static_cast<unsigned char>(input[i + 2]);
                const unsigned char b3 = static_cast<unsigned char>(input[i + 3]);
                const bool valid = ((b1 & 0xC0u) == 0x80u) && ((b2 & 0xC0u) == 0x80u) && ((b3 & 0xC0u) == 0x80u) &&
                                   !(b0 == 0xF0u && b1 < 0x90u) &&
                                   !(b0 == 0xF4u && b1 > 0x8Fu);
                if (valid) {
                    out.append(input.data() + i, 4);
                    i += 4;
                    continue;
                }
            }
            out.append(kRepl, 3);
            ++i;
            continue;
        }

        out.append(kRepl, 3);
        ++i;
    }

    return out;
}

bool IsValidSkinId(std::string_view id) {
    if (id.empty() || id.size() > 64) {
        return false;
    }
    for (char c : id) {
        const bool ok = (c >= 'a' && c <= 'z') ||
                        (c >= 'A' && c <= 'Z') ||
                        (c >= '0' && c <= '9') ||
                        c == '_' || c == '-';
        if (!ok) {
            return false;
        }
    }
    return true;
}

bool ParseSkinsCatalogToml(
    std::string_view content,
    SkinsCatalog& out,
    std::string* errOut
) {
    out = SkinsCatalog{};
    if (errOut) {
        errOut->clear();
    }

    if (content.size() >= 3 &&
        static_cast<unsigned char>(content[0]) == 0xEFu &&
        static_cast<unsigned char>(content[1]) == 0xBBu &&
        static_cast<unsigned char>(content[2]) == 0xBFu) {
        content.remove_prefix(3);
    }

    bool inSkin = false;
    bool inOtherSection = false;
    SkinEntry current{};
    std::unordered_set<std::string> seenIds;

    auto flushCurrent = [&]() {
        if (!inSkin) {
            return;
        }
        if (IsValidSkinId(current.id) && seenIds.insert(current.id).second) {
            if (current.name_en.empty()) {
                current.name_en = current.id;
            }
            if (current.name_ru.empty()) {
                current.name_ru = current.name_en;
            }
            if (current.category.empty()) {
                current.category = "construction";
            }
            out.skins.push_back(std::move(current));
        }
        current = SkinEntry{};
    };

    bool collectingTable = false;
    std::string pendingKey;
    std::string pendingValue;
    int braceDepth = 0;

    auto applyKeyValue = [&](const std::string& key, std::string_view val) {
        if (!inSkin && !inOtherSection) {
            if (key == "version") {
                std::string parsed;
                if (ParseTomlStringValue(val, parsed)) {
                    out.version = std::move(parsed);
                }
            }
            return;
        }
        if (!inSkin) {
            return;
        }

        if (key == "id") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                current.id = std::move(s);
            }
        } else if (key == "name_en") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                current.name_en = std::move(s);
            }
        } else if (key == "name_ru") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                current.name_ru = std::move(s);
            }
        } else if (key == "category") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                std::transform(s.begin(), s.end(), s.begin(), [](unsigned char ch) {
                    return static_cast<char>(std::tolower(ch));
                });
                current.category = std::move(s);
            }
        } else if (key == "collection") {
            std::string s;
            if (ParseTomlStringValue(val, s) && IsValidSkinId(s)) {
                current.collection = std::move(s);
            }
        } else if (key == "description_en") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                current.description_en = std::move(s);
            }
        } else if (key == "description_ru") {
            std::string s;
            if (ParseTomlStringValue(val, s)) {
                current.description_ru = std::move(s);
            }
        } else if (key == "summer_garments") {
            std::vector<std::pair<std::string, std::string>> pairs;
            if (ParseInlineStringTable(val, pairs)) {
                current.summer_garments = std::move(pairs);
            }
        } else if (key == "winter_garments") {
            std::vector<std::pair<std::string, std::string>> pairs;
            if (ParseInlineStringTable(val, pairs)) {
                current.winter_garments = std::move(pairs);
            }
        } else if (key == "garments") {
            std::vector<std::pair<std::string, std::string>> pairs;
            if (ParseInlineStringTable(val, pairs)) {
                current.garments = std::move(pairs);
            }
        } else if (key == "textures") {
            std::vector<std::pair<std::string, std::string>> pairs;
            if (ParseInlineStringTable(val, pairs)) {
                current.textures = std::move(pairs);
            }
        }
    };

    size_t lineStart = 0;
    while (lineStart <= content.size()) {
        size_t lineEnd = content.find('\n', lineStart);
        if (lineEnd == std::string_view::npos) {
            lineEnd = content.size();
        }
        std::string_view rawLine = content.substr(lineStart, lineEnd - lineStart);
        if (!rawLine.empty() && rawLine.back() == '\r') {
            rawLine.remove_suffix(1);
        }
        const size_t nextStart = (lineEnd < content.size()) ? (lineEnd + 1) : (content.size() + 1);
        lineStart = nextStart;

        if (collectingTable) {
            const std::string_view stripped = StripLineComment(rawLine);
            pendingValue.push_back('\n');
            pendingValue.append(stripped.data(), stripped.size());
            braceDepth += CountBraceDeltaOutsideQuotes(stripped);
            if (braceDepth <= 0) {
                collectingTable = false;
                braceDepth = 0;
                applyKeyValue(pendingKey, TrimAscii(pendingValue));
                pendingKey.clear();
                pendingValue.clear();
            }
            continue;
        }

        const std::string_view clean = TrimAscii(StripLineComment(rawLine));
        if (clean.empty()) {
            continue;
        }

        if (clean.size() >= 4 && clean.substr(0, 2) == "[[" && clean.substr(clean.size() - 2) == "]]") {
            const std::string_view secName = TrimAscii(clean.substr(2, clean.size() - 4));
            flushCurrent();
            if (secName == "skin") {
                inSkin = true;
                inOtherSection = false;
            } else {
                inSkin = false;
                inOtherSection = true;
            }
            continue;
        }

        if (clean.front() == '[' && clean.back() == ']') {
            flushCurrent();
            inSkin = false;
            inOtherSection = true;
            continue;
        }

        std::string key;
        std::string_view val;
        if (!SplitKeyValue(clean, key, val)) {
            continue;
        }

        if (!val.empty() && val.front() == '{') {
            const int delta = CountBraceDeltaOutsideQuotes(val);
            if (delta > 0) {
                collectingTable = true;
                pendingKey = std::move(key);
                pendingValue.assign(val.data(), val.size());
                braceDepth = delta;
                continue;
            }
        }

        applyKeyValue(key, val);
    }

    if (collectingTable) {
        // Incomplete multiline table at EOF: discard safely without crashing.
        collectingTable = false;
    }

    flushCurrent();
    return true;
}

bool LoadSkinsCatalogFromDir(
    const std::wstring& gameDir,
    SkinsCatalog& out,
    std::string* errOut
) {
    out = SkinsCatalog{};
    if (errOut) {
        errOut->clear();
    }
    if (gameDir.empty()) {
        if (errOut) {
            *errOut = "empty game directory";
        }
        return false;
    }

    const std::wstring catalogPath = gameDir + L"\\character_skins\\skins.toml";
    std::string content;
    if (!ReadWholeFileUtf8(catalogPath, kMaxCatalogBytes, content)) {
        if (errOut) {
            *errOut = "could not read character_skins/skins.toml";
        }
        return false;
    }

    if (!ParseSkinsCatalogToml(content, out, errOut)) {
        return false;
    }
    out.loaded_from_file = true;
    return true;
}

std::string BuildAvatarOutfitsToml(const SkinsCatalog& catalog) {
    if (catalog.skins.empty()) {
        return {};
    }

    std::string out;
    out.reserve(catalog.skins.size() * 320);

    for (const SkinEntry& skin : catalog.skins) {
        std::vector<std::pair<std::string, std::string>> mergedGarments;
        std::unordered_map<std::string, size_t> garmentIdx;
        AppendUniquePairs(skin.summer_garments, mergedGarments, garmentIdx);
        AppendUniquePairs(skin.winter_garments, mergedGarments, garmentIdx);
        AppendUniquePairs(skin.garments, mergedGarments, garmentIdx);

        std::vector<std::pair<std::string, std::string>> mergedTextures;
        std::unordered_map<std::string, size_t> textureIdx;
        AppendUniquePairs(skin.textures, mergedTextures, textureIdx);

        out.append("[[figure.outfit]]\n");
        if (!mergedGarments.empty()) {
            out.append("garments = ");
            out.append(FormatInlineTable(mergedGarments));
            out.push_back('\n');
        }
        if (!mergedTextures.empty()) {
            out.append("textures = ");
            out.append(FormatInlineTable(mergedTextures));
            out.push_back('\n');
        }
    }

    return out;
}

std::string InjectOutfitsIntoAvatarToml(
    std::string_view vanillaAvatarToml,
    const SkinsCatalog& catalog
) {
    const std::string outfitsBlock = BuildAvatarOutfitsToml(catalog);
    if (outfitsBlock.empty()) {
        return std::string(vanillaAvatarToml);
    }

    size_t insertPos = std::string_view::npos;
    size_t lastOutfitEndPos = std::string_view::npos;
    bool inFigureOutfit = false;

    size_t pos = 0;
    while (pos < vanillaAvatarToml.size()) {
        const size_t lineStart = pos;
        size_t lineEnd = vanillaAvatarToml.find('\n', pos);
        const bool hasNl = (lineEnd != std::string_view::npos);
        if (!hasNl) {
            lineEnd = vanillaAvatarToml.size();
        }
        std::string_view line = vanillaAvatarToml.substr(lineStart, lineEnd - lineStart);
        if (!line.empty() && line.back() == '\r') {
            line.remove_suffix(1);
        }

        const std::string_view clean = TrimAscii(StripLineComment(line));
        if (clean == "[photo_camera]") {
            insertPos = lineStart;
            break;
        }

        if (clean == "[[figure.outfit]]") {
            inFigureOutfit = true;
            lastOutfitEndPos = hasNl ? (lineEnd + 1) : lineEnd;
        } else if (!clean.empty() && clean.front() == '[' && clean.back() == ']') {
            if (inFigureOutfit) {
                lastOutfitEndPos = lineStart;
                inFigureOutfit = false;
            }
        } else if (inFigureOutfit) {
            lastOutfitEndPos = hasNl ? (lineEnd + 1) : lineEnd;
        }

        pos = hasNl ? (lineEnd + 1) : vanillaAvatarToml.size();
    }

    if (insertPos == std::string_view::npos) {
        insertPos = (lastOutfitEndPos != std::string_view::npos)
            ? lastOutfitEndPos
            : vanillaAvatarToml.size();
    }

    std::string result;
    result.reserve(vanillaAvatarToml.size() + outfitsBlock.size() + 64);
    result.append(vanillaAvatarToml.data(), insertPos);
    if (!result.empty() && result.back() != '\n') {
        result.push_back('\n');
    }
    result.append(outfitsBlock);
    result.append(vanillaAvatarToml.data() + insertPos, vanillaAvatarToml.size() - insertPos);
    return result;
}

bool ValidateSafeDtSkinsRelPath(std::string_view rel) {
    if (rel.empty() || rel.size() > 240) {
        return false;
    }
    if (!IsValidUtf8(rel)) {
        return false;
    }
    if (rel.front() == '/' || rel.back() == '/') {
        return false;
    }

    for (char c : rel) {
        const unsigned char uc = static_cast<unsigned char>(c);
        if (uc < 0x20u || uc == 0x7Fu) {
            return false;
        }
        if (c == '\\' || c == ':' || c == '<' || c == '>' || c == '"' || c == '|' || c == '?' || c == '*') {
            return false;
        }
    }

    size_t i = 0;
    while (i < rel.size()) {
        size_t slash = rel.find('/', i);
        if (slash == std::string_view::npos) {
            slash = rel.size();
        }
        const std::string_view seg = rel.substr(i, slash - i);
        if (seg.empty() || seg == "." || seg == "..") {
            return false;
        }
        if (seg.back() == ' ' || seg.back() == '.') {
            return false;
        }
        if (slash == rel.size()) {
            break;
        }
        i = slash + 1;
    }

    return true;
}

VirtualAssetKind ClassifyAssetPath(
    std::string_view rawPath,
    std::string_view gameDirUtf8,
    std::string& outRelPath
) {
    outRelPath.clear();
    if (rawPath.empty()) {
        return VirtualAssetKind::None;
    }
    for (char c : rawPath) {
        if (c == '\0') {
            return VirtualAssetKind::None;
        }
    }
    if (HasDotDotSegment(rawPath)) {
        return VirtualAssetKind::None;
    }

    std::string_view rel = rawPath;

    // Strip leading "./" or ".\\"
    while (rel.size() >= 2 && rel[0] == '.' && IsSep(rel[1])) {
        rel.remove_prefix(2);
    }

    // Strip optional <gameDir>/ prefix if provided
    if (!gameDirUtf8.empty()) {
        std::string_view afterGameDir;
        if (StripPrefixPathCI(rel, gameDirUtf8, afterGameDir)) {
            rel = afterGameDir;
        }
    }

    // Strip optional "data/" or "data\\" prefix
    if (rel.size() >= 5 && AsciiStrEqualsIgnoreCase(rel.substr(0, 4), "data") && IsSep(rel[4])) {
        size_t p = 5;
        while (p < rel.size() && IsSep(rel[p])) {
            ++p;
        }
        rel = rel.substr(p);
    }

    if (rel == "avatar.toml") {
        return VirtualAssetKind::AvatarToml;
    }

    // Match "avatar/dtskins/<rel>" (or "avatar\\dtskins\\<rel>" ONLY at prefix; remainder still rejects '\')
    static constexpr std::string_view kPrefixFwd = "avatar/dtskins/";
    static constexpr std::string_view kPrefixBk  = "avatar\\dtskins\\";
    static constexpr std::string_view kPrefixMix = "avatar\\dtskins/";

    std::string_view skinRel;
    bool matchedPrefix = false;
    if (rel.size() > kPrefixFwd.size() && rel.substr(0, kPrefixFwd.size()) == kPrefixFwd) {
        skinRel = rel.substr(kPrefixFwd.size());
        matchedPrefix = true;
    } else if (rel.size() > kPrefixBk.size() && rel.substr(0, kPrefixBk.size()) == kPrefixBk) {
        skinRel = rel.substr(kPrefixBk.size());
        matchedPrefix = true;
    } else if (rel.size() > kPrefixMix.size() && rel.substr(0, kPrefixMix.size()) == kPrefixMix) {
        skinRel = rel.substr(kPrefixMix.size());
        matchedPrefix = true;
    }

    if (!matchedPrefix) {
        return VirtualAssetKind::None;
    }

    if (!ValidateSafeDtSkinsRelPath(skinRel)) {
        return VirtualAssetKind::None;
    }

    outRelPath.assign(skinRel.data(), skinRel.size());
    return VirtualAssetKind::DtSkinFile;
}

std::wstring ResolveDtSkinDiskPath(
    const std::wstring& gameDir,
    std::string_view safeRelPath
) {
    if (gameDir.empty() || !ValidateSafeDtSkinsRelPath(safeRelPath)) {
        return {};
    }
    std::wstring relWide = WideFromUtf8(safeRelPath);
    if (relWide.empty()) {
        return {};
    }
    for (wchar_t& ch : relWide) {
        if (ch == L'/') {
            ch = L'\\';
        }
    }
    std::wstring full = gameDir;
    if (!full.empty() && full.back() != L'\\' && full.back() != L'/') {
        full.push_back(L'\\');
    }
    full.append(L"character_skins\\");
    full.append(relWide);
    return full;
}

} // namespace dtcs
