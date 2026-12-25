#include "hooks.h"
#include "aob.h"
#include "config.h"
#include "logger.h"
#include "skins_catalog.h"
#include "wardrobe_ui.h"

#include <MinHook.h>

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <string_view>
#include <unordered_set>

namespace dtcs::hooks {
namespace {

constexpr char kModVersion[] = "1.0.0";
constexpr uint64_t kMaxVirtualAssetBytes = 64ull * 1024ull * 1024ull;

// Exact MinGW GCC x64 / libstdc++ std::string ABI layout (32 bytes)
struct LibstdcxxString {
    char* _M_p;
    size_t _M_len;
    union {
        char _M_buf[16];
        size_t _M_cap;
    };
};
static_assert(sizeof(LibstdcxxString) == 32, "LibstdcxxString must be 32 bytes");

using FnReadAsset          = bool(__fastcall*)(const LibstdcxxString* path, LibstdcxxString* outBytes);
using FnAssetExists        = bool(__fastcall*)(const LibstdcxxString* path);
using FnEmitGarments       = void(__fastcall*)(uintptr_t a1, uintptr_t a2, uintptr_t a3, uintptr_t a4);
using FnGameOperatorNew    = void*(__fastcall*)(size_t size);
using FnStdStringDtor      = void(__fastcall*)(void* str);
using FnGameOperatorDelete = void(__fastcall*)(void* ptr);
using FnHudOverlay         = void(__fastcall*)(void* game, float dt);
using FnShowToast          = void(__fastcall*)(void* game, LibstdcxxString* msg, LibstdcxxString* sub);

using FnGetAsyncKeyState         = SHORT(WINAPI*)(int vKey);
using FnGetForegroundWindow      = HWND(WINAPI*)();
using FnGetWindowThreadProcessId = DWORD(WINAPI*)(HWND hWnd, LPDWORD lpdwProcessId);

INIT_ONCE g_lockOnce = INIT_ONCE_STATIC_INIT;
CRITICAL_SECTION g_lock{};

BOOL CALLBACK InitLockOnce(PINIT_ONCE /*initOnce*/, PVOID /*param*/, PVOID* /*context*/) {
    InitializeCriticalSection(&g_lock);
    return TRUE;
}

CRITICAL_SECTION* GetLock() {
    InitOnceExecuteOnce(&g_lockOnce, InitLockOnce, nullptr, nullptr);
    return &g_lock;
}

struct LockGuard {
    CRITICAL_SECTION* cs;
    LockGuard() : cs(GetLock()) { EnterCriticalSection(cs); }
    ~LockGuard() { LeaveCriticalSection(cs); }
    LockGuard(const LockGuard&) = delete;
    LockGuard& operator=(const LockGuard&) = delete;
};

// Runtime state
uintptr_t g_moduleBase = 0;
std::wstring g_gameDir;
std::string g_gameDirUtf8;
SkinsCatalog g_catalog{};
Config g_config{};
ResolvedTargets g_targets{};

FnReadAsset          g_origReadAsset   = nullptr;
FnAssetExists        g_origAssetExists = nullptr;
FnEmitGarments       g_origEmitGarments = nullptr;
FnGameOperatorNew    g_gameOpNew       = nullptr;
FnStdStringDtor      g_stdStringDtor   = nullptr;
FnGameOperatorDelete g_gameOpDelete    = nullptr;
FnHudOverlay         g_origHudOverlay  = nullptr;
FnShowToast          g_showToast       = nullptr;
ui::ImGuiApi         g_imgui{};

std::atomic<bool> g_stopping{false};
std::atomic<bool> g_mhInitialized{false};
std::atomic<bool> g_coreInstalled{false};
std::atomic<bool> g_uiInstalled{false};
std::atomic<bool> g_avatarInjected{false};
std::atomic<int>  g_activeOutfitIndex{0};
std::atomic<int>  g_totalOutfits{kVanillaOutfitCount};

// Render-thread-only UI state
bool g_startupToastShown = false;
bool g_toggleKeyWasDown = false;
bool g_user32Resolved = false;
FnGetAsyncKeyState         g_pGetAsyncKeyState         = nullptr;
FnGetForegroundWindow      g_pGetForegroundWindow      = nullptr;
FnGetWindowThreadProcessId g_pGetWindowThreadProcessId = nullptr;

// Deduplicate repetitive asset_exists missing logs
std::unordered_set<std::string> g_loggedMissingAssets;

size_t Utf8SafePrefixLen(std::string_view sv, size_t maxBytes) {
    if (sv.size() <= maxBytes) {
        return sv.size();
    }
    size_t cut = maxBytes;
    while (cut > 0 && (static_cast<unsigned char>(sv[cut]) & 0xC0u) == 0x80u) {
        --cut;
    }
    return cut;
}

// Safely replaces the contents of a game-owned libstdc++ std::string.
// Allocates new MinGW heap buffer BEFORE freeing old buffer (OOM-safe).
bool AssignGameString(LibstdcxxString* dst, std::string_view data) {
    if (!dst || !g_gameOpNew || !g_stdStringDtor) {
        return false;
    }

    if (data.size() <= 15) {
        if (dst->_M_p && dst->_M_p != dst->_M_buf) {
            g_stdStringDtor(dst);
        }
        if (!data.empty()) {
            std::memcpy(dst->_M_buf, data.data(), data.size());
        }
        dst->_M_buf[data.size()] = '\0';
        dst->_M_p = dst->_M_buf;
        dst->_M_len = data.size();
        return true;
    }

    void* mem = g_gameOpNew(data.size() + 1);
    if (!mem) {
        return false;
    }
    auto* buf = static_cast<char*>(mem);
    std::memcpy(buf, data.data(), data.size());
    buf[data.size()] = '\0';

    if (dst->_M_p && dst->_M_p != dst->_M_buf) {
        g_stdStringDtor(dst);
    }
    dst->_M_p = buf;
    dst->_M_len = data.size();
    dst->_M_cap = data.size();
    return true;
}

struct GameOwnedString {
    LibstdcxxString str{};

    GameOwnedString() {
        str._M_p = str._M_buf;
        str._M_len = 0;
        str._M_buf[0] = '\0';
    }

    explicit GameOwnedString(std::string_view sv) : GameOwnedString() {
        if (!AssignGameString(&str, sv)) {
            const size_t safeLen = Utf8SafePrefixLen(sv, 15);
            if (safeLen > 0) {
                std::memcpy(str._M_buf, sv.data(), safeLen);
            }
            str._M_buf[safeLen] = '\0';
            str._M_p = str._M_buf;
            str._M_len = safeLen;
        }
    }

    ~GameOwnedString() {
        if (str._M_p && str._M_p != str._M_buf && g_stdStringDtor) {
            g_stdStringDtor(&str);
        }
        str._M_p = str._M_buf;
        str._M_len = 0;
        str._M_buf[0] = '\0';
    }

    GameOwnedString(const GameOwnedString&) = delete;
    GameOwnedString& operator=(const GameOwnedString&) = delete;
};

void ShowGameToast(void* game, std::string_view text) {
    if (!game || !g_showToast || text.empty()) {
        return;
    }
    GameOwnedString msg(text);
    GameOwnedString logEcho(text);
    g_showToast(game, &msg.str, &logEcho.str);
}

void WriteLocalOutfitAtomic(int desiredIndex) {
    if (g_targets.g_local_outfit == 0) {
        return;
    }
    const int maxOutfits = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;
    const int clamped = std::clamp(desiredIndex, 0, (std::max)(1, maxOutfits) - 1);
    auto* ptr = reinterpret_cast<volatile LONG*>(g_targets.g_local_outfit);
    InterlockedExchange(ptr, static_cast<LONG>(clamped));
}

bool ReadDiskFileBytes(const std::wstring& path, std::string& out) {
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
    if (!GetFileSizeEx(h, &sz) || sz.QuadPart < 0 ||
        static_cast<uint64_t>(sz.QuadPart) > kMaxVirtualAssetBytes) {
        CloseHandle(h);
        return false;
    }

    const size_t total = static_cast<size_t>(sz.QuadPart);
    out.resize(total);
    size_t offset = 0;
    while (offset < total) {
        const size_t rem = total - offset;
        const DWORD chunk = rem > 4u * 1024u * 1024u ? 4u * 1024u * 1024u : static_cast<DWORD>(rem);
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

bool DiskFileExists(const std::wstring& path) {
    const DWORD attrs = GetFileAttributesW(path.c_str());
    return (attrs != INVALID_FILE_ATTRIBUTES) && ((attrs & FILE_ATTRIBUTE_DIRECTORY) == 0);
}

void EnsureUser32Loaded() {
    if (g_user32Resolved) {
        return;
    }
    g_user32Resolved = true;

    HMODULE hUser32 = GetModuleHandleW(L"user32.dll");
    if (!hUser32) {
        hUser32 = LoadLibraryW(L"user32.dll");
    }
    if (!hUser32) {
        log::Warn("Could not resolve user32.dll at runtime; wardrobe hotkey disabled");
        return;
    }

    g_pGetAsyncKeyState = reinterpret_cast<FnGetAsyncKeyState>(
        GetProcAddress(hUser32, "GetAsyncKeyState")
    );
    g_pGetForegroundWindow = reinterpret_cast<FnGetForegroundWindow>(
        GetProcAddress(hUser32, "GetForegroundWindow")
    );
    g_pGetWindowThreadProcessId = reinterpret_cast<FnGetWindowThreadProcessId>(
        GetProcAddress(hUser32, "GetWindowThreadProcessId")
    );
}

bool IsGameWindowFocused() {
    if (!g_pGetForegroundWindow || !g_pGetWindowThreadProcessId) {
        return true;
    }
    HWND fg = g_pGetForegroundWindow();
    if (!fg) {
        return false;
    }
    DWORD fgPid = 0;
    g_pGetWindowThreadProcessId(fg, &fgPid);
    return fgPid == GetCurrentProcessId();
}

// ============================================================================
// Detours
// ============================================================================

bool __fastcall Hook_asset_exists(const LibstdcxxString* path) {
    if (path && path->_M_p && path->_M_len > 0) {
        const std::string_view rawPath(path->_M_p, path->_M_len);
        std::string relPath;
        if (ClassifyAssetPath(rawPath, g_gameDirUtf8, relPath) == VirtualAssetKind::DtSkinFile) {
            const std::wstring diskPath = ResolveDtSkinDiskPath(g_gameDir, relPath);
            const bool exists = !diskPath.empty() && DiskFileExists(diskPath);
            if (!exists) {
                LockGuard lock;
                if (g_loggedMissingAssets.insert(relPath).second) {
                    log::Warn("asset_exists: missing virtual skin file character_skins/%s", relPath.c_str());
                }
            }
            return exists;
        }
    }
    return g_origAssetExists(path);
}

bool __fastcall Hook_read_asset(const LibstdcxxString* path, LibstdcxxString* outBytes) {
    if (path && path->_M_p && path->_M_len > 0) {
        const std::string_view rawPath(path->_M_p, path->_M_len);
        std::string relPath;
        const VirtualAssetKind kind = ClassifyAssetPath(rawPath, g_gameDirUtf8, relPath);

        if (kind == VirtualAssetKind::AvatarToml) {
            const bool ok = g_origReadAsset(path, outBytes);
            if (!ok || !outBytes || !outBytes->_M_p) {
                return ok;
            }
            if (g_catalog.skins.empty()) {
                log::Info("read_asset(avatar.toml): catalog empty, leaving vanilla avatar.toml unchanged");
                return ok;
            }

            const std::string_view vanilla(outBytes->_M_p, outBytes->_M_len);
            const std::string patched = InjectOutfitsIntoAvatarToml(vanilla, g_catalog);
            if (AssignGameString(outBytes, patched)) {
                const int total = kVanillaOutfitCount + static_cast<int>(g_catalog.skins.size());
                g_totalOutfits.store(total, std::memory_order_release);
                g_avatarInjected.store(true, std::memory_order_release);
                WriteLocalOutfitAtomic(g_activeOutfitIndex.load(std::memory_order_acquire));
                log::Info("Injected %zu custom outfits into avatar.toml (%zu -> %zu bytes, active outfit=%d)",
                          g_catalog.skins.size(),
                          vanilla.size(),
                          patched.size(),
                          g_activeOutfitIndex.load(std::memory_order_relaxed));
            } else {
                log::Error("read_asset(avatar.toml): failed to reallocate LibstdcxxString (%zu bytes)", patched.size());
            }
            return ok;
        }

        if (kind == VirtualAssetKind::DtSkinFile) {
            if (!outBytes) {
                return false;
            }
            const std::wstring diskPath = ResolveDtSkinDiskPath(g_gameDir, relPath);
            std::string fileBytes;
            if (diskPath.empty() || !ReadDiskFileBytes(diskPath, fileBytes)) {
                log::Warn("read_asset: failed to read character_skins/%s", relPath.c_str());
                return false;
            }
            if (!AssignGameString(outBytes, fileBytes)) {
                log::Error("read_asset: failed to allocate %zu bytes for character_skins/%s",
                           fileBytes.size(), relPath.c_str());
                return false;
            }
            log::Info("Loaded virtual skin asset avatar/dtskins/%s (%zu bytes)",
                      relPath.c_str(), fileBytes.size());
            return true;
        }
    }

    return g_origReadAsset(path, outBytes);
}

void __fastcall Hook_emit_garments(uintptr_t a1, uintptr_t a2, uintptr_t a3, uintptr_t a4) {
    // Re-sync g_local_outfit right before garment emission so lazy cxa_guard init at 0x0e06efc
    // (on title/backdrop renders before hud_overlay starts) never resets the selected skin to 0.
    if (g_avatarInjected.load(std::memory_order_acquire)) {
        WriteLocalOutfitAtomic(g_activeOutfitIndex.load(std::memory_order_acquire));
    }
    g_origEmitGarments(a1, a2, a3, a4);
}

struct HudCallbackUser {
    void* game = nullptr;
};

void OnSelectOutfitFromUi(void* user, int newIndex, bool showToast) {
    const int total = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;
    const int clamped = std::clamp(newIndex, 0, (std::max)(1, total) - 1);

    g_activeOutfitIndex.store(clamped, std::memory_order_release);
    WriteLocalOutfitAtomic(clamped);

    Config cfgCopy{};
    {
        LockGuard lock;
        g_config.selected_skin = OutfitIndexToSkinId(clamped, g_catalog);
        cfgCopy = g_config;
    }

    std::string saveErr;
    if (!SaveConfigToDir(g_gameDir, cfgCopy, &saveErr)) {
        log::Warn("Failed to save character_skins_config.toml: %s", saveErr.c_str());
    }

    const bool useRu = ShouldUseRussian(cfgCopy);
    const std::string displayName = ui::GetOutfitDisplayName(clamped, &g_catalog, useRu);
    log::Info("Active skin switched -> index=%d id=%s (%s)",
              clamped, cfgCopy.selected_skin.c_str(), displayName.c_str());

    if (showToast && cfgCopy.show_change_toast && user) {
        auto* cbUser = static_cast<HudCallbackUser*>(user);
        char toastBuf[256]{};
        if (useRu) {
            _snprintf_s(toastBuf, sizeof(toastBuf), _TRUNCATE, "Скин: %s", displayName.c_str());
        } else {
            _snprintf_s(toastBuf, sizeof(toastBuf), _TRUNCATE, "Skin: %s", displayName.c_str());
        }
        ShowGameToast(cbUser->game, toastBuf);
    }
}

void OnConfigChangedFromUi(void* /*user*/) {
    Config cfgCopy{};
    {
        LockGuard lock;
        g_config.language = NormalizeLanguage(g_config.language);
        g_config.toggle_key = NormalizeToggleKey(g_config.toggle_key);
        cfgCopy = g_config;
    }

    std::string saveErr;
    if (!SaveConfigToDir(g_gameDir, cfgCopy, &saveErr)) {
        log::Warn("Failed to save character_skins_config.toml: %s", saveErr.c_str());
    } else {
        log::Info("Config saved: skin=%s language=%s toggle_key=%s",
                  cfgCopy.selected_skin.c_str(),
                  cfgCopy.language.c_str(),
                  cfgCopy.toggle_key.c_str());
    }
}

void __fastcall Hook_hud_overlay(void* game, float dt) {
    g_origHudOverlay(game, dt);

    if (!game || g_stopping.load(std::memory_order_acquire)) {
        return;
    }

    // Keep local outfit synchronized every HUD frame (recovers from world reset at 0x0e06efc).
    const int activeIdx = g_activeOutfitIndex.load(std::memory_order_acquire);
    WriteLocalOutfitAtomic(activeIdx);

    Config cfgSnap{};
    {
        LockGuard lock;
        cfgSnap = g_config;
    }
    const bool useRu = ShouldUseRussian(cfgSnap);

    // One-time startup toast on first world HUD frame
    if (!g_startupToastShown) {
        g_startupToastShown = true;
        if (cfgSnap.show_startup_toast && g_showToast) {
            const int customCount = static_cast<int>(g_catalog.skins.size());
            const std::string keyName = NormalizeToggleKey(cfgSnap.toggle_key);
            char toastBuf[256]{};
            if (useRu) {
                _snprintf_s(toastBuf, sizeof(toastBuf), _TRUNCATE,
                            "Character Skins: [%s] Гардероб (%d скинов)",
                            keyName.c_str(), customCount);
            } else {
                _snprintf_s(toastBuf, sizeof(toastBuf), _TRUNCATE,
                            "Character Skins: [%s] Wardrobe (%d skins)",
                            keyName.c_str(), customCount);
            }
            ShowGameToast(game, toastBuf);
        }
    }

    // Edge-triggered toggle hotkey via lazily resolved user32.dll (KERNEL32.dll-only static imports)
    EnsureUser32Loaded();
    if (g_pGetAsyncKeyState && IsGameWindowFocused()) {
        const int vk = ToggleKeyToVk(cfgSnap.toggle_key);
        const bool isDown = (g_pGetAsyncKeyState(vk) & 0x8000) != 0;
        if (isDown && !g_toggleKeyWasDown) {
            ui::TogglePanel();
        }
        g_toggleKeyWasDown = isDown;
    } else {
        g_toggleKeyWasDown = false;
    }

    if (!ui::IsPanelOpen()) {
        return;
    }

    HudCallbackUser cbUser{ game };
    ui::WardrobeContext ctx{};
    ctx.imgui = g_imgui;
    ctx.catalog = &g_catalog;
    ctx.config = &g_config;
    ctx.active_outfit_index = g_activeOutfitIndex.load(std::memory_order_acquire);
    ctx.total_outfits = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;
    ctx.avatar_injected = g_avatarInjected.load(std::memory_order_acquire);
    ctx.use_ru = useRu;
    ctx.on_select_outfit = OnSelectOutfitFromUi;
    ctx.on_config_changed = OnConfigChangedFromUi;
    ctx.user = &cbUser;

    ui::RenderWardrobeOverlay(ctx);
}

void RunConfigOnlySyncFallbackLoop() {
    log::Warn("Wardrobe UI unavailable; running config-only g_local_outfit sync fallback");
    while (!g_stopping.load(std::memory_order_acquire)) {
        WriteLocalOutfitAtomic(g_activeOutfitIndex.load(std::memory_order_acquire));
        Sleep(500);
    }
}

} // namespace

bool InstallCoreSync(uintptr_t moduleBase, const std::wstring& dllDir) {
    g_stopping.store(false, std::memory_order_release);
    g_moduleBase = moduleBase;
    g_gameDir = dllDir;
    g_gameDirUtf8 = Utf8FromWide(dllDir);

    log::Info("Dirt Town: Character Skins Pack v%s initializing (moduleBase=0x%llx)",
              kModVersion, static_cast<unsigned long long>(moduleBase));

    // 1. Load skins catalog from <gameDir>\character_skins\skins.toml
    std::string catErr;
    if (LoadSkinsCatalogFromDir(g_gameDir, g_catalog, &catErr)) {
        log::Info("Loaded %zu custom skins from character_skins/skins.toml (catalog version=%s)",
                  g_catalog.skins.size(),
                  g_catalog.version.empty() ? "unknown" : g_catalog.version.c_str());
    } else {
        log::Warn("Skins catalog load warning: %s (vanilla outfits only)", catErr.c_str());
    }

    // 2. Load user config from <gameDir>\character_skins_config.toml
    std::string cfgErr;
    if (LoadConfigFromDir(g_gameDir, g_config, &cfgErr)) {
        log::Info("Loaded config: selected_skin=%s language=%s toggle_key=%s startup_toast=%s",
                  g_config.selected_skin.c_str(),
                  g_config.language.c_str(),
                  g_config.toggle_key.c_str(),
                  g_config.show_startup_toast ? "true" : "false");
    } else {
        log::Info("Config not present (%s); using defaults (selected_skin=%s, toggle_key=%s)",
                  cfgErr.c_str(),
                  g_config.selected_skin.c_str(),
                  g_config.toggle_key.c_str());
    }

    const int initialIdx = ResolveSelectedOutfitIndex(g_config, g_catalog);
    g_activeOutfitIndex.store(initialIdx, std::memory_order_release);
    log::Info("Initial resolved outfit index=%d (selected_skin=%s)",
              initialIdx, g_config.selected_skin.c_str());

    // 3. Resolve core AOB targets synchronously (fast scan of 7 core signatures)
    std::string diag;
    if (!ResolveCoreTargetsFromModule(moduleBase, g_targets, &diag)) {
        log::Error("Core AOB resolution failed: %s", diag.c_str());
        return false;
    }

    log::Info("Core AOB 7/7 resolved (RVAs): read_asset=0x%llx asset_exists=0x%llx emit_garments=0x%llx "
              "g_local_outfit=0x%llx op_new=0x%llx str_dtor=0x%llx op_delete=0x%llx",
              static_cast<unsigned long long>(g_targets.read_asset - moduleBase),
              static_cast<unsigned long long>(g_targets.asset_exists - moduleBase),
              static_cast<unsigned long long>(g_targets.emit_garments - moduleBase),
              static_cast<unsigned long long>(g_targets.g_local_outfit - moduleBase),
              static_cast<unsigned long long>(g_targets.game_operator_new - moduleBase),
              static_cast<unsigned long long>(g_targets.std_string_dtor - moduleBase),
              static_cast<unsigned long long>(g_targets.game_operator_delete - moduleBase));

    g_gameOpNew = reinterpret_cast<FnGameOperatorNew>(g_targets.game_operator_new);
    g_stdStringDtor = reinterpret_cast<FnStdStringDtor>(g_targets.std_string_dtor);
    g_gameOpDelete = reinterpret_cast<FnGameOperatorDelete>(g_targets.game_operator_delete);

    // 4. Initialize MinHook and hook read_asset + asset_exists immediately
    MH_STATUS st = MH_Initialize();
    if (st != MH_OK && st != MH_ERROR_ALREADY_INITIALIZED) {
        log::Error("MH_Initialize failed: %s (%d)", MH_StatusToString(st), static_cast<int>(st));
        return false;
    }
    g_mhInitialized.store(true, std::memory_order_release);

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.read_asset),
        reinterpret_cast<LPVOID>(&Hook_read_asset),
        reinterpret_cast<LPVOID*>(&g_origReadAsset)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(read_asset) failed: %s", MH_StatusToString(st));
        return false;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.asset_exists),
        reinterpret_cast<LPVOID>(&Hook_asset_exists),
        reinterpret_cast<LPVOID*>(&g_origAssetExists)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(asset_exists) failed: %s", MH_StatusToString(st));
        return false;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.emit_garments),
        reinterpret_cast<LPVOID>(&Hook_emit_garments),
        reinterpret_cast<LPVOID*>(&g_origEmitGarments)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(emit_garments) failed: %s", MH_StatusToString(st));
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.read_asset));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(read_asset) failed: %s", MH_StatusToString(st));
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.asset_exists));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(asset_exists) failed: %s", MH_StatusToString(st));
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.emit_garments));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(emit_garments) failed: %s", MH_StatusToString(st));
        return false;
    }

    g_coreInstalled.store(true, std::memory_order_release);
    log::Info("Core asset & outfit hooks active (read_asset + asset_exists + emit_garments)");
    return true;
}

void InstallUiAsync() {
    if (!g_coreInstalled.load(std::memory_order_acquire) || g_stopping.load(std::memory_order_acquire)) {
        return;
    }

    // Resolve optional UI targets (hud_overlay + show_toast + 17 ImGui 1.92.9 functions)
    std::string uiDiag;
    if (!ResolveUiTargetsFromModule(g_moduleBase, g_targets, &uiDiag)) {
        log::Warn("Optional UI AOB resolution missed (%s); skins continue via character_skins_config.toml",
                  uiDiag.c_str());
        RunConfigOnlySyncFallbackLoop();
        return;
    }

    // Cooperative compatibility with local VERSION.dll (Dirt Town: Mod Economy):
    // Mod Economy checks exact unmodified 16-byte prologue on hud_overlay during its worker thread startup.
    // Wait briefly for VERSION.dll to install its 0xE9 hook first, then chain cleanly on top of it!
    const std::wstring localVersionDll = g_gameDir + L"\\VERSION.dll";
    if (!g_targets.hud_overlay_already_hooked && DiskFileExists(localVersionDll)) {
        log::Info("Local VERSION.dll detected; waiting cooperatively for its hud_overlay scan/hook...");
        constexpr int kWaitStepMs = 25;
        constexpr int kMaxWaitMs = 2000;
        int waitedMs = 0;
        bool sawHook = false;
        while (waitedMs < kMaxWaitMs && !g_stopping.load(std::memory_order_acquire)) {
            const uint8_t b0 = *reinterpret_cast<const volatile uint8_t*>(g_targets.hud_overlay);
            if (b0 == 0xE9u) {
                sawHook = true;
                break;
            }
            Sleep(kWaitStepMs);
            waitedMs += kWaitStepMs;
        }
        if (g_stopping.load(std::memory_order_acquire)) {
            return;
        }
        if (sawHook) {
            log::Info("Detected VERSION.dll 0xE9 trampoline on hud_overlay after %d ms; chaining safely on top",
                      waitedMs);
            // Re-verify hud_overlay prologue tolerance after VERSION.dll patched bytes [0..4]
            if (!ResolveUiTargetsFromModule(g_moduleBase, g_targets, &uiDiag)) {
                log::Warn("Post-VERSION.dll UI re-verification failed: %s", uiDiag.c_str());
                RunConfigOnlySyncFallbackLoop();
                return;
            }
        } else {
            log::Info("No VERSION.dll hud_overlay 0xE9 hook observed within %d ms; installing hud_overlay hook",
                      kMaxWaitMs);
        }
    }

    if (g_stopping.load(std::memory_order_acquire)) {
        return;
    }

    g_showToast = reinterpret_cast<FnShowToast>(g_targets.show_toast);
    g_imgui.begin                = reinterpret_cast<decltype(g_imgui.begin)>(g_targets.imgui_begin);
    g_imgui.end                  = reinterpret_cast<decltype(g_imgui.end)>(g_targets.imgui_end);
    g_imgui.button               = reinterpret_cast<decltype(g_imgui.button)>(g_targets.imgui_button);
    g_imgui.same_line            = reinterpret_cast<decltype(g_imgui.same_line)>(g_targets.imgui_same_line);
    g_imgui.text_colored         = reinterpret_cast<decltype(g_imgui.text_colored)>(g_targets.imgui_text_colored);
    g_imgui.push_style_color_u32 = reinterpret_cast<decltype(g_imgui.push_style_color_u32)>(g_targets.imgui_push_style_color_u32);
    g_imgui.pop_style_color      = reinterpret_cast<decltype(g_imgui.pop_style_color)>(g_targets.imgui_pop_style_color);
    g_imgui.set_next_window_pos  = reinterpret_cast<decltype(g_imgui.set_next_window_pos)>(g_targets.imgui_set_next_window_pos);
    g_imgui.set_next_window_size = reinterpret_cast<decltype(g_imgui.set_next_window_size)>(g_targets.imgui_set_next_window_size);
    g_imgui.begin_child          = reinterpret_cast<decltype(g_imgui.begin_child)>(g_targets.imgui_begin_child);
    g_imgui.end_child            = reinterpret_cast<decltype(g_imgui.end_child)>(g_targets.imgui_end_child);
    g_imgui.is_item_hovered      = reinterpret_cast<decltype(g_imgui.is_item_hovered)>(g_targets.imgui_is_item_hovered);
    g_imgui.set_tooltip          = reinterpret_cast<decltype(g_imgui.set_tooltip)>(g_targets.imgui_set_tooltip);
    g_imgui.push_id_str          = reinterpret_cast<decltype(g_imgui.push_id_str)>(g_targets.imgui_push_id_str);
    g_imgui.pop_id               = reinterpret_cast<decltype(g_imgui.pop_id)>(g_targets.imgui_pop_id);
    g_imgui.get_io               = reinterpret_cast<decltype(g_imgui.get_io)>(g_targets.imgui_get_io);
    g_imgui.calc_text_size       = reinterpret_cast<decltype(g_imgui.calc_text_size)>(g_targets.imgui_calc_text_size);

    MH_STATUS st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.hud_overlay),
        reinterpret_cast<LPVOID>(&Hook_hud_overlay),
        reinterpret_cast<LPVOID*>(&g_origHudOverlay)
    );
    if (st != MH_OK) {
        log::Warn("MH_CreateHook(hud_overlay) failed: %s; falling back to config-only mode",
                  MH_StatusToString(st));
        RunConfigOnlySyncFallbackLoop();
        return;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.hud_overlay));
    if (st != MH_OK) {
        log::Warn("MH_EnableHook(hud_overlay) failed: %s; falling back to config-only mode",
                  MH_StatusToString(st));
        RunConfigOnlySyncFallbackLoop();
        return;
    }

    g_uiInstalled.store(true, std::memory_order_release);
    log::Info("UI AOB 19/19 resolved & hud_overlay hook active (RVA=0x%llx, hud_e9=%s, push_id_e9=%s, show_toast=0x%llx)",
              static_cast<unsigned long long>(g_targets.hud_overlay - g_moduleBase),
              g_targets.hud_overlay_already_hooked ? "true" : "false",
              g_targets.imgui_push_id_str_already_hooked ? "true" : "false",
              static_cast<unsigned long long>(g_targets.show_toast - g_moduleBase));
}

void Shutdown(bool processTerminating) {
    g_stopping.store(true, std::memory_order_release);

    if (processTerminating) {
        return;
    }

    if (g_mhInitialized.exchange(false, std::memory_order_acq_rel)) {
        (void)MH_DisableHook(MH_ALL_HOOKS);
        (void)MH_Uninitialize();
    }
    g_coreInstalled.store(false, std::memory_order_release);
    g_uiInstalled.store(false, std::memory_order_release);
}

} // namespace dtcs::hooks
