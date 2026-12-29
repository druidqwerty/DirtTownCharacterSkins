#include "hooks.h"
#include "aob.h"
#include "config.h"
#include "coop_outfit.h"
#include "logger.h"
#include "skin_sync.h"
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
#include <limits>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>

extern "C" void dtcs_inlined_outfit_stub();
extern "C" int32_t __fastcall dtcs_resolve_inlined_outfit(const void* game, int32_t walkerIdx);

namespace dtcs::hooks {
namespace {

constexpr char kModVersion[] = "1.3.0";
constexpr uint64_t kMaxVirtualAssetBytes = 64ull * 1024ull * 1024ull;

// Verified Peer & SteamLink offsets in dirttown.exe (staging5 0.2.0; shared with Mod Economy):
constexpr size_t kMaxSessionPeersScan = 64;
constexpr size_t kPeerLinkOff         = 0x00; // void*
constexpr size_t kPeerPlayerIdOff     = 0x08; // int32_t
constexpr size_t kPeerIsHostPeerOff   = 0x0C; // uint8_t
constexpr size_t kLinkVtblSendOff     = 0x10; // void(__fastcall*)(void*, uint8_t, const uint8_t*, uint32_t)
constexpr size_t kLinkVtblIsOpenOff   = 0x30; // bool(__fastcall*)(void*)

struct LibstdcxxByteVec {
    uint8_t* data;
    size_t size;
    size_t cap;
};
static_assert(sizeof(LibstdcxxByteVec) == 24, "LibstdcxxByteVec must be 24 bytes");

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
using FnHandleNetMessage   = void(__fastcall*)(void* session, void* world, void* peer, const LibstdcxxByteVec* frame);
using FnNetSessionDtor     = void(__fastcall*)(void* session);
using FnNetSessionLeave    = void(__fastcall*)(void* session, double flushSec);
using FnNetPeerDrop        = void(__fastcall*)(void* session, void* world, size_t peerIdx);
using FnLinkSend           = void(__fastcall*)(void* link, uint8_t ch, const uint8_t* data, uint32_t len);
using FnLinkIsOpen         = bool(__fastcall*)(void* link);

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
INIT_ONCE g_coreInitOnce = INIT_ONCE_STATIC_INIT;
std::atomic<HMODULE> g_selfModule{nullptr};
std::atomic<bool> g_isTargetGame{false};
std::atomic<bool> g_coreInitDone{false};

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
FnHandleNetMessage   g_origHandleNetMessage = nullptr;
FnNetSessionDtor     g_origNetSessionDtor   = nullptr;
FnNetSessionLeave    g_origNetSessionLeave  = nullptr;
FnNetPeerDrop        g_origNetPeerDrop      = nullptr;
ui::ImGuiApi         g_imgui{};

std::atomic<bool> g_stopping{false};
std::atomic<bool> g_mhInitialized{false};
std::atomic<bool> g_coreInstalled{false};
std::atomic<bool> g_uiInstalled{false};
std::atomic<bool> g_netSyncInstalled{false};
std::atomic<bool> g_inlinedPatchActive{false};
std::atomic<bool> g_avatarInjected{false};
std::atomic<int>  g_activeOutfitIndex{0};
std::atomic<int>  g_totalOutfits{kVanillaOutfitCount};
uint8_t g_inlinedOutfitOrigBytes[kInlinedOutfitPatchBytes]{};

// Lock-free per-slot synced outfit indices for the hot render path (-1 = unsynced / vanilla).
struct SyncedSlotTable {
    std::atomic<int32_t> slots[sync::kMaxSkinSyncSlots];

    SyncedSlotTable() {
        for (auto& s : slots) {
            s.store(-1, std::memory_order_relaxed);
        }
    }

    int32_t Load(int32_t slot) const {
        if (slot < 0 || static_cast<size_t>(slot) >= sync::kMaxSkinSyncSlots) {
            return -1;
        }
        return slots[static_cast<size_t>(slot)].load(std::memory_order_acquire);
    }

    void Store(int32_t slot, int32_t outfitIdx) {
        if (slot >= 0 && static_cast<size_t>(slot) < sync::kMaxSkinSyncSlots) {
            slots[static_cast<size_t>(slot)].store(outfitIdx, std::memory_order_release);
        }
    }

    void ClearAll() {
        for (auto& s : slots) {
            s.store(-1, std::memory_order_release);
        }
    }
};

SyncedSlotTable g_syncedSlots;

// Co-op network sync session state (protected by g_lock; SteamLink::send is ALWAYS called outside g_lock).
void* g_hostNetSession = nullptr;
void* g_clientNetSession = nullptr;
void* g_clientByeSession = nullptr;
std::unordered_set<int32_t> g_hostSkinPeers;
std::unordered_map<int32_t, std::string> g_hostPeerSkinIds;
bool g_clientAnnouncedForSession = false;
std::string g_clientLastAnnouncedSkinId;
uint64_t g_lastClientAnnounceAttemptMs = 0;

// Render-thread-only UI & keyboard state
struct NavKeyState {
    bool up = false;
    bool down = false;
    bool pgUp = false;
    bool pgDn = false;
    bool left = false;
    bool right = false;
    bool keyR = false;
    bool keyF = false;
    bool keyP = false;
    bool enter = false;
    bool esc = false;
};

bool g_startupToastShown = false;
bool g_configSaveFailed = false;
ui::ToggleState g_toggleKey;
bool g_wasPanelOpenLastFrame = false;
int  g_closeInputSuppressFrames = 0;
int  g_lastLoggedCoopRole = -1;
int32_t g_lastLoggedLocalPlayerId = -1;
NavKeyState g_navKeys{};
bool g_user32Resolved = false;
FnGetAsyncKeyState         g_pGetAsyncKeyState         = nullptr;
FnGetForegroundWindow      g_pGetForegroundWindow      = nullptr;
FnGetWindowThreadProcessId g_pGetWindowThreadProcessId = nullptr;

std::wstring GetModuleDirectory(HMODULE hModule) {
    std::wstring path(512, L'\0');
    for (;;) {
        const DWORD written = GetModuleFileNameW(hModule, path.data(), static_cast<DWORD>(path.size()));
        if (written == 0) {
            return {};
        }
        if (written < path.size()) {
            path.resize(static_cast<size_t>(written));
            break;
        }
        if (path.size() >= 32768) {
            return {};
        }
        path.resize(path.size() * 2);
    }

    const size_t sep = path.find_last_of(L"\\/");
    if (sep == std::wstring::npos) {
        return {};
    }
    return path.substr(0, sep);
}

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

CoopGameSnapshot ReadCoopGameSnapshot(const void* game) {
    CoopGameSnapshot snap{};
    if (!game || !g_targets.coop_targets_resolved) {
        return snap;
    }
    const auto* base = static_cast<const uint8_t*>(game);
    int32_t localPlayerId = 0;
    uint8_t inMultiplayer = 0;
    uint8_t isNetHost = 0;
    uint64_t numAltRaw = 0;
    std::memcpy(&localPlayerId, base + g_targets.game_local_player_id_off, sizeof(localPlayerId));
    std::memcpy(&inMultiplayer, base + g_targets.game_in_multiplayer_off, sizeof(inMultiplayer));
    std::memcpy(&isNetHost, base + g_targets.game_is_net_host_off, sizeof(isNetHost));
    std::memcpy(&numAltRaw, base + g_targets.game_num_alt_outfits_off, sizeof(numAltRaw));

    snap.valid = true;
    snap.in_multiplayer = (inMultiplayer != 0);
    snap.is_net_host = (isNetHost != 0);
    snap.local_player_id = localPlayerId;
    if (numAltRaw > 0x00FFFFFFull) {
        snap.num_alt_outfits = 0x00FFFFFF;
    } else {
        snap.num_alt_outfits = static_cast<int32_t>(numAltRaw);
    }
    return snap;
}

int32_t ResolveInlinedOutfitForGame(const void* game, int32_t walkerIdx) {
    const int activeIdx = ui::DisplayedOutfitIndex(g_activeOutfitIndex.load(std::memory_order_acquire));
    const int totalOutfits = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;
    const CoopGameSnapshot snap = ReadCoopGameSnapshot(game);
    const int32_t syncedRemote = (snap.valid && snap.in_multiplayer) ? g_syncedSlots.Load(walkerIdx) : -1;
    return ResolveOutfitForSlot(walkerIdx, activeIdx, totalOutfits, snap, syncedRemote);
}

bool SendPacketOnPeerLink(void* peer, const std::vector<uint8_t>& pkt) {
    if (!peer || pkt.empty() || pkt.size() > static_cast<size_t>((std::numeric_limits<uint32_t>::max)())) {
        return false;
    }
    void* link = nullptr;
    std::memcpy(&link, static_cast<const uint8_t*>(peer) + kPeerLinkOff, sizeof(link));
    if (!link) {
        return false;
    }
    void* const* vtbl = nullptr;
    std::memcpy(&vtbl, link, sizeof(vtbl));
    if (!vtbl) {
        return false;
    }
    const auto fnIsOpen = reinterpret_cast<FnLinkIsOpen>(vtbl[kLinkVtblIsOpenOff / sizeof(void*)]);
    const auto fnSend   = reinterpret_cast<FnLinkSend>(vtbl[kLinkVtblSendOff / sizeof(void*)]);
    if (!fnIsOpen || !fnSend || !fnIsOpen(link)) {
        return false;
    }
    fnSend(link, 0, pkt.data(), static_cast<uint32_t>(pkt.size()));
    return true;
}

bool ClearCoopSyncStateLocked() {
    const bool hadState = (g_hostNetSession != nullptr || g_clientNetSession != nullptr ||
                           !g_hostSkinPeers.empty() || !g_hostPeerSkinIds.empty());
    g_hostNetSession = nullptr;
    g_clientNetSession = nullptr;
    g_clientByeSession = nullptr;
    g_hostSkinPeers.clear();
    g_hostPeerSkinIds.clear();
    g_clientAnnouncedForSession = false;
    g_clientLastAnnouncedSkinId.clear();
    g_lastClientAnnounceAttemptMs = 0;
    g_syncedSlots.ClearAll();
    return hadState;
}

void ClearCoopSyncState(const char* reason, void* markByeSession = nullptr) {
    bool hadState = false;
    {
        LockGuard lock;
        hadState = ClearCoopSyncStateLocked();
        g_clientByeSession = markByeSession;
    }
    if (hadState && reason) {
        log::Info("Co-op skin sync state cleared (%s)", reason);
    }
}

// One boundary for all three outgoing paths, including reconnects during a fitting.
std::string EquippedSkinIdForNetwork() {
    return OutfitIndexToSkinId(g_activeOutfitIndex.load(std::memory_order_acquire), g_catalog);
}

size_t BroadcastHostSkinSnapshot() {
    if (!g_netSyncInstalled.load(std::memory_order_acquire) ||
        !g_targets.coop_targets_resolved || !g_targets.net_sync_targets_resolved) {
        return 0;
    }

    void* session = nullptr;
    std::unordered_set<int32_t> targetPeers;
    std::vector<sync::SkinSlotEntry> entries;
    const std::string hostSkinId = EquippedSkinIdForNetwork();

    {
        LockGuard lock;
        if (!g_hostNetSession || g_hostSkinPeers.empty()) {
            return 0;
        }
        session = g_hostNetSession;
        const uint8_t isHostByte = *(reinterpret_cast<const uint8_t*>(session) + g_targets.net_session_is_host_off);
        if (isHostByte == 0) {
            (void)ClearCoopSyncStateLocked();
            return 0;
        }
        targetPeers = g_hostSkinPeers;
        std::vector<int32_t> sortedPids(g_hostSkinPeers.begin(), g_hostSkinPeers.end());
        std::sort(sortedPids.begin(), sortedPids.end());
        entries.reserve(1 + sortedPids.size());
        entries.push_back(sync::SkinSlotEntry{ 0, hostSkinId });
        for (int32_t pid : sortedPids) {
            auto it = g_hostPeerSkinIds.find(pid);
            if (it != g_hostPeerSkinIds.end()) {
                entries.push_back(sync::SkinSlotEntry{ pid, it->second });
            }
        }
    }

    const std::vector<uint8_t> pkt = sync::EncodeHostSkinSnapshot(entries);
    if (pkt.empty()) {
        return 0;
    }

    const auto* sessionBytes = static_cast<const uint8_t*>(session);
    void* const* peersData = nullptr;
    size_t peersCount = 0;
    std::memcpy(&peersData, sessionBytes + g_targets.net_session_peers_data_off, sizeof(peersData));
    std::memcpy(&peersCount, sessionBytes + g_targets.net_session_peers_data_off + sizeof(void*), sizeof(peersCount));
    if (!peersData || peersCount == 0 || peersCount > kMaxSessionPeersScan) {
        return 0;
    }

    size_t sent = 0;
    for (size_t i = 0; i < peersCount; ++i) {
        void* peer = peersData[i];
        if (!peer) {
            continue;
        }
        int32_t peerPid = -1;
        std::memcpy(&peerPid, static_cast<const uint8_t*>(peer) + kPeerPlayerIdOff, sizeof(peerPid));
        if (peerPid <= 0 || targetPeers.find(peerPid) == targetPeers.end()) {
            continue;
        }
        if (SendPacketOnPeerLink(peer, pkt)) {
            ++sent;
        }
    }

    if (sent > 0) {
        log::Info("Co-op skin sync (Host): broadcast snapshot (%zu slot(s), host='%s') to %zu modded peer(s)",
                  entries.size(), hostSkinId.c_str(), sent);
    }
    return sent;
}

bool SendClientSkinAnnounce(int32_t localSlot, const std::string& skinId) {
    if (!g_netSyncInstalled.load(std::memory_order_acquire) ||
        !g_targets.coop_targets_resolved || !g_targets.net_sync_targets_resolved ||
        localSlot <= 0) {
        return false;
    }

    void* session = nullptr;
    {
        LockGuard lock;
        session = g_clientNetSession;
    }
    if (!session || *(reinterpret_cast<const uint8_t*>(session) + g_targets.net_session_is_host_off) != 0) {
        return false;
    }

    const std::vector<uint8_t> pkt = sync::EncodeClientSkinAnnounce(localSlot, skinId);
    if (pkt.empty()) {
        return false;
    }

    const auto* sessionBytes = static_cast<const uint8_t*>(session);
    void* const* peersData = nullptr;
    size_t peersCount = 0;
    std::memcpy(&peersData, sessionBytes + g_targets.net_session_peers_data_off, sizeof(peersData));
    std::memcpy(&peersCount, sessionBytes + g_targets.net_session_peers_data_off + sizeof(void*), sizeof(peersCount));
    if (!peersData || peersCount == 0 || peersCount > kMaxSessionPeersScan) {
        return false;
    }

    void* hostPeer = nullptr;
    for (size_t i = 0; i < peersCount; ++i) {
        void* p = peersData[i];
        if (p && (*(reinterpret_cast<const uint8_t*>(p) + kPeerIsHostPeerOff) != 0)) {
            hostPeer = p;
            break;
        }
    }
    if (!hostPeer || !SendPacketOnPeerLink(hostPeer, pkt)) {
        return false;
    }

    {
        LockGuard lock;
        if (g_clientNetSession == session) {
            g_clientAnnouncedForSession = true;
            g_clientLastAnnouncedSkinId = skinId;
        }
    }
    log::Info("Co-op skin sync (Guest): announced skin '%s' (slot=%d) to host", skinId.c_str(), localSlot);
    return true;
}

bool InstallInlinedOutfitPatch() {
    if (!g_targets.coop_targets_resolved) {
        log::Warn("Co-op avatar targets unavailable; co-op guest outfit fix inactive");
        return false;
    }
    if (g_targets.inlined_outfit_patch == 0) {
        log::Info("inlined outfit site absent in this build; all 5 paths route through emit_garments "
                  "(local_player_off=0x%x, in_mp_off=0x%x, is_net_host_off=0x%x, num_alt_outfits_off=0x%x)",
                  g_targets.game_local_player_id_off,
                  g_targets.game_in_multiplayer_off,
                  g_targets.game_is_net_host_off,
                  g_targets.game_num_alt_outfits_off);
        return false;
    }

    auto* patchPtr = reinterpret_cast<uint8_t*>(g_targets.inlined_outfit_patch);
    std::memcpy(g_inlinedOutfitOrigBytes, patchPtr, kInlinedOutfitPatchBytes);
    if (!VerifyInlinedOutfitOriginalBytes(g_inlinedOutfitOrigBytes)) {
        log::Warn("Co-op inlined walker outfit bytes did not match expected sequence at RVA=0x%llx; skipping patch",
                  static_cast<unsigned long long>(g_targets.inlined_outfit_patch - g_moduleBase));
        return false;
    }

    uint8_t patchBytes[kInlinedOutfitPatchBytes]{};
    BuildInlinedOutfitPatch(reinterpret_cast<uintptr_t>(&dtcs_inlined_outfit_stub), patchBytes);

    DWORD oldProt = 0;
    if (!VirtualProtect(patchPtr, kInlinedOutfitPatchBytes, PAGE_EXECUTE_READWRITE, &oldProt)) {
        log::Error("VirtualProtect(RWX) failed for co-op inlined outfit patch (err=%lu)", GetLastError());
        return false;
    }
    std::memcpy(patchPtr, patchBytes, kInlinedOutfitPatchBytes);
    DWORD dummyProt = 0;
    (void)VirtualProtect(patchPtr, kInlinedOutfitPatchBytes, oldProt, &dummyProt);
    (void)FlushInstructionCache(GetCurrentProcess(), patchPtr, kInlinedOutfitPatchBytes);

    g_inlinedPatchActive.store(true, std::memory_order_release);
    log::Info("Co-op inlined walker outfit patch active (RVA=0x%llx, local_player_off=0x%x, "
              "in_mp_off=0x%x, is_net_host_off=0x%x, num_alt_outfits_off=0x%x)",
              static_cast<unsigned long long>(g_targets.inlined_outfit_patch - g_moduleBase),
              g_targets.game_local_player_id_off,
              g_targets.game_in_multiplayer_off,
              g_targets.game_is_net_host_off,
              g_targets.game_num_alt_outfits_off);
    return true;
}

void RestoreInlinedOutfitPatch() {
    // Only invoked on Shutdown(processTerminating == false); in dirttown.exe the DLL is pinned
    // via GET_MODULE_HANDLE_EX_FLAG_PIN so live gameplay always exits through processTerminating.
    if (!g_inlinedPatchActive.exchange(false, std::memory_order_acq_rel) ||
        g_targets.inlined_outfit_patch == 0) {
        return;
    }
    auto* patchPtr = reinterpret_cast<uint8_t*>(g_targets.inlined_outfit_patch);
    DWORD oldProt = 0;
    if (VirtualProtect(patchPtr, kInlinedOutfitPatchBytes, PAGE_EXECUTE_READWRITE, &oldProt)) {
        std::memcpy(patchPtr, g_inlinedOutfitOrigBytes, kInlinedOutfitPatchBytes);
        DWORD dummyProt = 0;
        (void)VirtualProtect(patchPtr, kInlinedOutfitPatchBytes, oldProt, &dummyProt);
        (void)FlushInstructionCache(GetCurrentProcess(), patchPtr, kInlinedOutfitPatchBytes);
    }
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
        return false;
    }
    HWND fg = g_pGetForegroundWindow();
    if (!fg) {
        return false;
    }
    DWORD fgPid = 0;
    g_pGetWindowThreadProcessId(fg, &fgPid);
    return fgPid == GetCurrentProcessId();
}

bool IsVkDown(int vk) {
    return g_pGetAsyncKeyState && ((g_pGetAsyncKeyState(vk) & 0x8000) != 0);
}

void SyncNavKeyStates() {
    g_navKeys.up    = IsVkDown(VK_UP);
    g_navKeys.down  = IsVkDown(VK_DOWN);
    g_navKeys.pgUp  = IsVkDown(VK_PRIOR);
    g_navKeys.pgDn  = IsVkDown(VK_NEXT);
    g_navKeys.left  = IsVkDown(VK_LEFT);
    g_navKeys.right = IsVkDown(VK_RIGHT);
    g_navKeys.keyR  = IsVkDown('R');
    g_navKeys.keyF  = IsVkDown('F');
    g_navKeys.keyP  = IsVkDown('P');
    g_navKeys.enter = IsVkDown(VK_RETURN);
    g_navKeys.esc   = IsVkDown(VK_ESCAPE);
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
    const int activeIdx = ui::DisplayedOutfitIndex(g_activeOutfitIndex.load(std::memory_order_acquire));
    const int totalOutfits = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;

    if (a1 != 0 && g_targets.coop_targets_resolved) {
        const void* game = *reinterpret_cast<const void* const*>(a1 + 8);
        const CoopGameSnapshot snap = ReadCoopGameSnapshot(game);
        if (snap.valid) {
            const int32_t slot = static_cast<int32_t>(static_cast<uint32_t>(a3));
            const int32_t syncedRemote = snap.in_multiplayer ? g_syncedSlots.Load(slot) : -1;
            const int32_t syncedHost   = snap.in_multiplayer ? g_syncedSlots.Load(0) : -1;
            const int32_t targetOutfit = ResolveOutfitForSlot(slot, activeIdx, totalOutfits, snap, syncedRemote);

            // Keep g_local_outfit aligned with slot 0 (Host's synced outfit on guest PCs,
            // or activeIdx on host/solo/menu so title backdrop stays synced).
            WriteLocalOutfitAtomic(ComputeLocalGlobalOutfitValue(activeIdx, totalOutfits, snap, syncedHost));

            const int32_t mappedArg = MapOutfitToEmitGarmentsArg(targetOutfit, snap.num_alt_outfits);
            if (mappedArg == 0) {
                WriteLocalOutfitAtomic(targetOutfit);
            }
            const uintptr_t mappedA3 = static_cast<uintptr_t>(static_cast<uint32_t>(mappedArg));
            g_origEmitGarments(a1, a2, mappedA3, a4);
            return;
        }
    }

    // Fallback when co-op targets are unavailable: original behavior.
    if (g_avatarInjected.load(std::memory_order_acquire)) {
        WriteLocalOutfitAtomic(activeIdx);
    }
    g_origEmitGarments(a1, a2, a3, a4);
}

void __fastcall Hook_net_session_dtor(void* session) {
    if (session) {
        bool match = false;
        {
            LockGuard lock;
            match = (g_hostNetSession == session || g_clientNetSession == session || g_clientByeSession == session);
        }
        if (match) {
            ClearCoopSyncState("session destroyed");
        }
    }
    g_origNetSessionDtor(session);
}

void __fastcall Hook_net_session_leave(void* session, double flushSec) {
    if (session) {
        bool match = false;
        {
            LockGuard lock;
            match = (g_hostNetSession == session || g_clientNetSession == session || g_clientByeSession == session);
        }
        if (match) {
            ClearCoopSyncState("session leave", session);
        }
    }
    g_origNetSessionLeave(session, flushSec);
}

void __fastcall Hook_net_peer_drop(void* session, void* world, size_t peerIdx) {
    const bool isHost = session && g_targets.coop_targets_resolved &&
        (*(reinterpret_cast<const uint8_t*>(session) + g_targets.net_session_is_host_off) != 0);
    bool droppedHostPeer = false;
    int32_t droppedPeerPlayerId = -1;

    if (session && g_targets.net_sync_targets_resolved) {
        const auto* sessionBytes = static_cast<const uint8_t*>(session);
        void* const* peersData = nullptr;
        size_t peersCount = 0;
        std::memcpy(&peersData, sessionBytes + g_targets.net_session_peers_data_off, sizeof(peersData));
        std::memcpy(&peersCount, sessionBytes + g_targets.net_session_peers_data_off + sizeof(void*), sizeof(peersCount));
        if (peersData != nullptr && peersCount <= kMaxSessionPeersScan && peerIdx < peersCount) {
            void* peer = peersData[peerIdx];
            if (peer) {
                if (!isHost && (*(reinterpret_cast<const uint8_t*>(peer) + kPeerIsHostPeerOff) != 0)) {
                    droppedHostPeer = true;
                } else if (isHost) {
                    std::memcpy(&droppedPeerPlayerId, static_cast<const uint8_t*>(peer) + kPeerPlayerIdOff, sizeof(droppedPeerPlayerId));
                }
            }
        }
    }

    if (droppedHostPeer) {
        ClearCoopSyncState("host peer dropped", session);
    }

    g_origNetPeerDrop(session, world, peerIdx);

    if (isHost && droppedPeerPlayerId > 0 && static_cast<size_t>(droppedPeerPlayerId) < sync::kMaxSkinSyncSlots) {
        bool needRebroadcast = false;
        {
            LockGuard lock;
            const size_t erased = g_hostSkinPeers.erase(droppedPeerPlayerId);
            g_hostPeerSkinIds.erase(droppedPeerPlayerId);
            needRebroadcast = (erased > 0) && !g_hostSkinPeers.empty();
        }
        g_syncedSlots.Store(droppedPeerPlayerId, -1);
        if (needRebroadcast) {
            (void)BroadcastHostSkinSnapshot();
        }
    }
}

void __fastcall Hook_HandleNetMessage(
    void* session,
    void* world,
    void* peer,
    const LibstdcxxByteVec* frame
) {
    if (!g_targets.coop_targets_resolved || !g_targets.net_sync_targets_resolved) {
        g_origHandleNetMessage(session, world, peer, frame);
        return;
    }

    const bool isHost = session &&
        (*(reinterpret_cast<const uint8_t*>(session) + g_targets.net_session_is_host_off) != 0);

    if (isHost) {
        bool hadPrevState = false;
        {
            LockGuard lock;
            if (g_hostNetSession != session) {
                hadPrevState = ClearCoopSyncStateLocked();
                g_hostNetSession = session;
            }
        }
        if (hadPrevState) {
            log::Info("Co-op skin sync state cleared (new host session)");
        }
    } else if (session && peer && (*(reinterpret_cast<const uint8_t*>(peer) + kPeerIsHostPeerOff) != 0)) {
        bool hadPrevState = false;
        {
            LockGuard lock;
            // Only ordinary host traffic may establish a guest session. Snapshots are
            // replies to our announcement, never evidence of a new connection.
            if (frame && frame->data && frame->size && frame->data[0] != sync::kSkinSyncOpcode &&
                frame->data[0] != 0x0Fu && g_clientByeSession != session && g_clientNetSession != session) {
                hadPrevState = ClearCoopSyncStateLocked();
                g_clientNetSession = session;
            }
        }
        if (hadPrevState) {
            log::Info("Co-op skin sync state cleared (new client session)");
        }
    }

    // Intercept our dedicated 0x7D co-op skin sync frames before VERSION.dll or dirttown.exe sees them.
    if (frame && frame->data && frame->size > 0 && frame->data[0] == sync::kSkinSyncOpcode) {
        sync::SkinSyncPacket pkt{};
        std::string err;
        if (!sync::DecodeSkinSyncPacket(frame->data, frame->size, pkt, &err)) {
            log::Warn("Co-op skin sync packet (0x%02X, %zu B) rejected: %s",
                      static_cast<unsigned>(sync::kSkinSyncOpcode),
                      frame->size,
                      err.empty() ? "invalid" : err.c_str());
            return;
        }

        const int totalOutfits = g_avatarInjected.load(std::memory_order_acquire)
            ? g_totalOutfits.load(std::memory_order_acquire)
            : kVanillaOutfitCount;

        if (isHost && pkt.kind == sync::kSkinSyncKindClientAnnounce && peer && !pkt.entries.empty()) {
            int32_t peerPid = -1;
            std::memcpy(&peerPid, static_cast<const uint8_t*>(peer) + kPeerPlayerIdOff, sizeof(peerPid));
            if (peerPid <= 0 || static_cast<size_t>(peerPid) >= sync::kMaxSkinSyncSlots) {
                log::Warn("Co-op skin sync (Host): ignored announce from invalid peer player_id=%d", peerPid);
                return;
            }
            const std::string& guestSkinId = pkt.entries[0].skin_id;
            const int32_t resolvedIdx = sync::ResolveRemoteSkinIdToOutfitIndex(guestSkinId, g_catalog, totalOutfits);
            {
                LockGuard lock;
                if (g_hostNetSession != session) return;
                g_syncedSlots.Store(peerPid, resolvedIdx);
                g_hostSkinPeers.insert(peerPid);
                g_hostPeerSkinIds[peerPid] = guestSkinId;
            }
            log::Info("Co-op skin sync (Host): peer slot=%d selected '%s' -> outfit=%d",
                      peerPid, guestSkinId.c_str(), resolvedIdx);
            (void)BroadcastHostSkinSnapshot();
            return;
        }

        if (!isHost && pkt.kind == sync::kSkinSyncKindHostSnapshot && peer &&
            (*(reinterpret_cast<const uint8_t*>(peer) + kPeerIsHostPeerOff) != 0)) {
            int32_t nextSlots[sync::kMaxSkinSyncSlots];
            for (size_t i = 0; i < sync::kMaxSkinSyncSlots; ++i) {
                nextSlots[i] = -1;
            }
            for (const sync::SkinSlotEntry& e : pkt.entries) {
                if (e.slot >= 0 && static_cast<size_t>(e.slot) < sync::kMaxSkinSyncSlots) {
                    nextSlots[static_cast<size_t>(e.slot)] =
                        sync::ResolveRemoteSkinIdToOutfitIndex(e.skin_id, g_catalog, totalOutfits);
                }
            }
            {
                LockGuard lock;
                if (!sync::CanApplySnapshot(session, g_clientNetSession, g_clientByeSession)) return;
                for (size_t i = 0; i < sync::kMaxSkinSyncSlots; ++i) {
                    g_syncedSlots.Store(static_cast<int32_t>(i), nextSlots[i]);
                }
            }
            log::Info("Co-op skin sync (Guest): applied host snapshot (%zu slot(s), host outfit=%d)",
                      pkt.entries.size(), nextSlots[0]);
            return;
        }

        return;
    }

    // Clear synced skins immediately when host sends Bye (opcode 0x0F), then forward normally.
    // Remember this dying session pointer so trailing queued frames cannot re-arm client announce.
    const bool isHostBye = !isHost && frame && frame->data && frame->size > 0 &&
        frame->data[0] == 0x0Fu && peer &&
        (*(reinterpret_cast<const uint8_t*>(peer) + kPeerIsHostPeerOff) != 0);
    if (isHostBye && session) {
        bool cleared = false;
        {
            LockGuard lock;
            if (g_clientNetSession == session) {
                cleared = ClearCoopSyncStateLocked();
                g_clientByeSession = session;
            }
        }
        if (cleared) log::Info("Co-op skin sync state cleared (host sent bye)");
    }

    g_origHandleNetMessage(session, world, peer, frame);

    // Welcome (0x02) is processed in client_join_fn before run_world, so NetSession+local_player_id
    // is already >= 1 on the first HandleNetMessage frame from Host; auto-announce once here.
    if (!isHost && !isHostBye && session && peer &&
        (*(reinterpret_cast<const uint8_t*>(peer) + kPeerIsHostPeerOff) != 0) &&
        frame && frame->data && frame->size > 0 && frame->data[0] != 0x01u) {
        int32_t sessionLocalPid = 0;
        std::memcpy(&sessionLocalPid,
                    static_cast<const uint8_t*>(session) + g_targets.net_session_local_player_id_off,
                    sizeof(sessionLocalPid));
        if (sessionLocalPid > 0 && static_cast<size_t>(sessionLocalPid) < sync::kMaxSkinSyncSlots) {
            bool needAnnounce = false;
            {
                LockGuard lock;
                const uint64_t nowMs = GetTickCount64();
                needAnnounce = g_clientNetSession == session && !g_clientAnnouncedForSession &&
                    (!g_lastClientAnnounceAttemptMs || nowMs - g_lastClientAnnounceAttemptMs >= 1000ull);
                if (needAnnounce) g_lastClientAnnounceAttemptMs = nowMs;
            }
            if (needAnnounce) {
                const std::string mySkinId = EquippedSkinIdForNetwork();
                (void)SendClientSkinAnnounce(sessionLocalPid, mySkinId);
            }
        }
    }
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
    void* gamePtr = user ? static_cast<HudCallbackUser*>(user)->game : nullptr;
    const CoopGameSnapshot coopSnap = ReadCoopGameSnapshot(gamePtr);
    const int32_t syncedHost = (coopSnap.valid && coopSnap.in_multiplayer) ? g_syncedSlots.Load(0) : -1;
    WriteLocalOutfitAtomic(ComputeLocalGlobalOutfitValue(clamped, total, coopSnap, syncedHost));

    Config cfgCopy{};
    std::string activeSkinId;
    {
        LockGuard lock;
        activeSkinId = OutfitIndexToSkinId(clamped, g_catalog);
        g_config.selected_skin = activeSkinId;
        cfgCopy = g_config;
    }

    std::string saveErr;
    g_configSaveFailed = !SaveConfigToDir(g_gameDir, cfgCopy, &saveErr);
    if (g_configSaveFailed) {
        log::Warn("Failed to save character_skins_config.toml: %s", saveErr.c_str());
    }

    const bool useRu = ShouldUseRussian(cfgCopy);
    const std::string displayName = ui::GetOutfitDisplayName(clamped, &g_catalog, useRu);
    log::Info("Active skin switched -> index=%d id=%s (%s)",
              clamped, activeSkinId.c_str(), displayName.c_str());

    // Push live skin update across co-op network immediately!
    if (IsCoopGuest(coopSnap)) {
        if (coopSnap.local_player_id > 0) {
            (void)SendClientSkinAnnounce(coopSnap.local_player_id, activeSkinId);
        }
    } else {
        (void)BroadcastHostSkinSnapshot();
    }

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
    g_configSaveFailed = !SaveConfigToDir(g_gameDir, cfgCopy, &saveErr);
    if (g_configSaveFailed) {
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

    // Keep local outfit synchronized every HUD frame (recovers from world reset
    // while keeping g_local_outfit synced to Host's skin on co-op guest PCs).
    const int activeIdx = ui::DisplayedOutfitIndex(g_activeOutfitIndex.load(std::memory_order_acquire));
    const int totalOutfits = g_avatarInjected.load(std::memory_order_acquire)
        ? g_totalOutfits.load(std::memory_order_acquire)
        : kVanillaOutfitCount;
    const CoopGameSnapshot coopSnap = ReadCoopGameSnapshot(game);
    const int32_t syncedHost = (coopSnap.valid && coopSnap.in_multiplayer) ? g_syncedSlots.Load(0) : -1;
    WriteLocalOutfitAtomic(ComputeLocalGlobalOutfitValue(activeIdx, totalOutfits, coopSnap, syncedHost));

    if (coopSnap.valid) {
        const bool isGuest = IsCoopGuest(coopSnap);
        const int roleFlag = isGuest ? 2 : (coopSnap.in_multiplayer ? 1 : 0);
        if (roleFlag != g_lastLoggedCoopRole || coopSnap.local_player_id != g_lastLoggedLocalPlayerId) {
            g_lastLoggedCoopRole = roleFlag;
            g_lastLoggedLocalPlayerId = coopSnap.local_player_id;
            log::Info("Avatar slot context: role=%s local_player_id=%d in_mp=%d is_host=%d num_alt_outfits=%d",
                      isGuest ? "coop_guest" : (coopSnap.in_multiplayer ? "coop_host" : "solo_or_menu"),
                      coopSnap.local_player_id,
                      coopSnap.in_multiplayer ? 1 : 0,
                      coopSnap.is_net_host ? 1 : 0,
                      coopSnap.num_alt_outfits);
        }

        // Belt-and-suspenders guest announce fallback (in case Welcome arrived before link/avatar settled).
        if (isGuest && coopSnap.local_player_id > 0) {
            const std::string mySkinId = EquippedSkinIdForNetwork();
            const uint64_t nowMs = GetTickCount64();
            bool needAnnounce = false;
            {
                LockGuard lock;
                if (g_clientNetSession != nullptr &&
                    (!g_clientAnnouncedForSession || g_clientLastAnnouncedSkinId != mySkinId) &&
                    (g_lastClientAnnounceAttemptMs == 0 || (nowMs - g_lastClientAnnounceAttemptMs) >= 1000ull)) {
                    g_lastClientAnnounceAttemptMs = nowMs;
                    needAnnounce = true;
                }
            }
            if (needAnnounce) {
                (void)SendClientSkinAnnounce(coopSnap.local_player_id, mySkinId);
            }
        } else if (!coopSnap.in_multiplayer) {
            // Left multiplayer cleanly: drop any residual synced peer slots.
            bool stale = false;
            {
                LockGuard lock;
                stale = (g_hostNetSession != nullptr || g_clientNetSession != nullptr ||
                         !g_hostSkinPeers.empty()); // Keep Bye marker until dtor or a new session.
            }
            if (stale) {
                ClearCoopSyncState("returned to solo/menu");
            }
        }
    }

    // Configuration is initialized before the HUD hook is installed and is then
    // owned by the HUD thread. Never copy the favorites set every frame.
    const bool useRu = ShouldUseRussian(g_config);

    // One-time startup toast on first world HUD frame
    if (!g_startupToastShown) {
        g_startupToastShown = true;
        if (g_config.open_on_start) ui::SetPanelOpen(true);
        if (g_config.show_startup_toast && g_showToast) {
            const int customCount = static_cast<int>(g_catalog.skins.size());
            const std::string keyName = NormalizeToggleKey(g_config.toggle_key);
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

    // Edge-triggered toggle hotkey + Wardrobe keyboard navigation via lazily resolved user32.dll
    // (preserves strictly KERNEL32.dll-only static imports).
    EnsureUser32Loaded();
    const bool focused = g_pGetAsyncKeyState && IsGameWindowFocused();
    const bool regainedFocus = focused && !g_toggleKey.previousVk;
    const int vkToggle = ToggleKeyToVk(g_config.toggle_key);
    if (g_toggleKey.Update(focused, vkToggle, focused && IsVkDown(vkToggle))) {
        ui::TogglePanel();
    }

    bool panelOpen = ui::IsPanelOpen();
    ui::WardrobeNavInput nav{};

    if (panelOpen && focused && g_pGetAsyncKeyState) {
        if (!g_wasPanelOpenLastFrame || regainedFocus) {
            // Seed current key states on the frame the Wardrobe opens so held keys do not misfire.
            SyncNavKeyStates();
        } else {
            auto pollEdge = [](int vk, bool& prev) -> bool {
                const bool now = IsVkDown(vk);
                const bool edge = now && !prev;
                prev = now;
                return edge;
            };
            const bool upEdge    = pollEdge(VK_UP,     g_navKeys.up);
            const bool downEdge  = pollEdge(VK_DOWN,   g_navKeys.down);
            const bool pgUpEdge  = pollEdge(VK_PRIOR,  g_navKeys.pgUp);
            const bool pgDnEdge  = pollEdge(VK_NEXT,   g_navKeys.pgDn);
            const bool leftEdge  = pollEdge(VK_LEFT,   g_navKeys.left);
            const bool rightEdge = pollEdge(VK_RIGHT,  g_navKeys.right);
            const bool rEdge     = pollEdge('R',       g_navKeys.keyR);
            const bool fEdge     = pollEdge('F',       g_navKeys.keyF);
            const bool pEdge     = pollEdge('P',       g_navKeys.keyP);
            const bool enterEdge = pollEdge(VK_RETURN, g_navKeys.enter);
            const bool escEdge   = pollEdge(VK_ESCAPE, g_navKeys.esc);

            if (escEdge) {
                ui::SetPanelOpen(false);
                panelOpen = false;
                // Keep WantTextInput set for 2 frames so any queued SDL_EVENT_KEY_DOWN(ESC)
                // is ignored by Dirt Town's main loop and never opens the Pause Menu.
                g_closeInputSuppressFrames = 2;
            } else {
                nav.prev_skin = upEdge || pgUpEdge;
                nav.next_skin = downEdge || pgDnEdge;
                nav.prev_cat  = leftEdge;
                nav.next_cat  = rightEdge;
                nav.random    = rEdge;
                nav.favorite  = fEdge;
                nav.try_on    = pEdge;
                nav.apply     = enterEdge;
            }
        }
    } else {
        g_navKeys = NavKeyState{};
    }

    if (panelOpen) {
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
        ctx.save_failed = g_configSaveFailed;
        ctx.nav = nav;
        ctx.on_select_outfit = OnSelectOutfitFromUi;
        ctx.on_config_changed = OnConfigChangedFromUi;
        ctx.user = &cbUser;

        ui::RenderWardrobeOverlay(ctx);
        panelOpen = ui::IsPanelOpen();
    }

    // Restore the equipped look on every close path, including F8, Esc and X, in
    // this very HUD frame. Never substitute the guest's preview for the host.
    if (panelOpen || g_wasPanelOpenLastFrame) {
        const int look = ui::DisplayedOutfitIndex(g_activeOutfitIndex.load(std::memory_order_acquire));
        if (look != activeIdx) {
            WriteLocalOutfitAtomic(ComputeLocalGlobalOutfitValue(look, totalOutfits, coopSnap, syncedHost));
        }
    }

    // Native Dirt Town cursor release & exact restoration via verified ImGuiIO flags:
    // - While Wardrobe is open: WantTextInput (+0xCA) = 1 triggers Dirt Town's main loop
    //   (RVA 0x00924128 -> set_mouse_locked(win, false) @ RVA 0x0094b9f0), calling
    //   SDL_SetWindowRelativeMouseMode(win, false), clearing ImGuiConfigFlags_NoMouse,
    //   updating cached_locked ([rsp+0x30e] = 0), and letting ImGui_ImplSDL3_NewFrame show
    //   the native Windows cursor. WantCaptureMouse (+0xC8) = 1 prevents world LMB clicks
    //   and mouse re-capture.
    // - When closed: ImGui::NewFrame() clears WantTextInput to 0 every frame, so Dirt Town
    //   automatically re-locks the cursor in 3D gameplay or keeps it free in Forward Station
    //   (Mod Economy / VERSION.dll), Pause Menu, or Chat with zero leakage or conflict.
    void* io = g_imgui.get_io ? g_imgui.get_io() : nullptr;
    if (io) {
        ui::RequestWardrobeCapture(static_cast<uint8_t*>(io), panelOpen,
                                    g_wasPanelOpenLastFrame, g_closeInputSuppressFrames);
    }

    g_wasPanelOpenLastFrame = panelOpen;
}

void RunConfigOnlySyncFallbackLoop() {
    if (g_targets.coop_targets_resolved || g_inlinedPatchActive.load(std::memory_order_acquire)) {
        log::Warn("Wardrobe UI unavailable; config-only mode active via co-op-aware emit_garments hook (inlined_patch=%s)",
                  g_inlinedPatchActive.load(std::memory_order_acquire) ? "true" : "false");
        return;
    }
    log::Warn("Wardrobe UI unavailable; running config-only g_local_outfit sync fallback");
    while (!g_stopping.load(std::memory_order_acquire)) {
        WriteLocalOutfitAtomic(g_activeOutfitIndex.load(std::memory_order_acquire));
        Sleep(500);
    }
}

bool InstallCoreInternal(uintptr_t moduleBase, const std::wstring& dllDir) {
    g_moduleBase = moduleBase;
    g_gameDir = dllDir;
    g_gameDirUtf8 = Utf8FromWide(dllDir);

    log::Info("Dirt Town: Character Skins Pack v%s initializing outside DllMain (moduleBase=0x%llx)",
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

    // 3. Resolve core AOB targets (graceful no-op on unsupported branches such as public instead of staging5)
    std::string diag;
    if (!ResolveCoreTargetsFromModule(moduleBase, g_targets, &diag)) {
        log::Warn("Unsupported dirttown.exe build (%s) — this mod requires the 'staging5' beta branch. "
                  "Forwarding DXGI transparently with 0 hooks installed so the game launches safely.",
                  diag.c_str());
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

    // 4. Initialize MinHook (100% outside Loader Lock) and hook read_asset + asset_exists + emit_garments
    MH_STATUS st = MH_Initialize();
    if (st != MH_OK && st != MH_ERROR_ALREADY_INITIALIZED) {
        log::Error("MH_Initialize failed: %s (%d)", MH_StatusToString(st), static_cast<int>(st));
        return false;
    }
    g_mhInitialized.store(true, std::memory_order_release);

    auto rollbackPartialHooks = []() {
        (void)MH_DisableHook(MH_ALL_HOOKS);
        (void)MH_RemoveHook(MH_ALL_HOOKS);
    };

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.read_asset),
        reinterpret_cast<LPVOID>(&Hook_read_asset),
        reinterpret_cast<LPVOID*>(&g_origReadAsset)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(read_asset) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.asset_exists),
        reinterpret_cast<LPVOID>(&Hook_asset_exists),
        reinterpret_cast<LPVOID*>(&g_origAssetExists)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(asset_exists) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.emit_garments),
        reinterpret_cast<LPVOID>(&Hook_emit_garments),
        reinterpret_cast<LPVOID*>(&g_origEmitGarments)
    );
    if (st != MH_OK) {
        log::Error("MH_CreateHook(emit_garments) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.read_asset));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(read_asset) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.asset_exists));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(asset_exists) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    st = MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.emit_garments));
    if (st != MH_OK) {
        log::Error("MH_EnableHook(emit_garments) failed: %s", MH_StatusToString(st));
        rollbackPartialHooks();
        return false;
    }

    g_coreInstalled.store(true, std::memory_order_release);
    (void)InstallInlinedOutfitPatch();
    log::Info("Core asset & outfit hooks active (read_asset + asset_exists + emit_garments, coop_targets=%s, coop_patch=%s)",
              g_targets.coop_targets_resolved ? "true" : "false",
              g_inlinedPatchActive.load(std::memory_order_acquire) ? "true" : "false");
    return true;
}

BOOL CALLBACK InitCoreOnceCallback(PINIT_ONCE /*initOnce*/, PVOID /*param*/, PVOID* /*context*/) {
    if (!g_stopping.load(std::memory_order_acquire)) {
        HMODULE selfMod = g_selfModule.load(std::memory_order_acquire);
        const std::wstring dllDir = selfMod ? GetModuleDirectory(selfMod) : std::wstring{};
        if (!dllDir.empty()) {
            dtcs::log::Init(dllDir + L"\\dirttown_character_skins.log");
            const uintptr_t moduleBase = reinterpret_cast<uintptr_t>(GetModuleHandleW(nullptr));
            if (moduleBase != 0) {
                (void)InstallCoreInternal(moduleBase, dllDir);
            } else {
                log::Warn("GetModuleHandleW(nullptr) returned null; running in DXGI passthrough mode");
            }
        }
    }
    g_coreInitDone.store(true, std::memory_order_release);
    return TRUE;
}

} // namespace

void NotifyProcessAttach(HMODULE selfModule) {
    g_stopping.store(false, std::memory_order_release);
    g_selfModule.store(selfModule, std::memory_order_release);
    g_isTargetGame.store(true, std::memory_order_release);
}

bool EnsureCoreInstalledOnce() {
    if (!g_isTargetGame.load(std::memory_order_acquire) ||
        g_stopping.load(std::memory_order_acquire)) {
        return false;
    }
    if (g_coreInitDone.load(std::memory_order_acquire)) {
        return g_coreInstalled.load(std::memory_order_acquire);
    }
    InitOnceExecuteOnce(&g_coreInitOnce, InitCoreOnceCallback, nullptr, nullptr);
    return g_coreInstalled.load(std::memory_order_acquire);
}

void InstallNetSyncHooks() {
    if (!g_targets.coop_targets_resolved || g_stopping.load(std::memory_order_acquire)) {
        return;
    }

    std::string netDiag;
    if (!ResolveNetSyncTargetsFromModule(g_moduleBase, g_targets, &netDiag)) {
        log::Warn("Optional co-op skin sync AOB missed (%s); local skins still work without network sync",
                  netDiag.c_str());
        return;
    }

    auto rollbackNetHooks = []() {
        if (g_targets.handle_net_message) {
            (void)MH_DisableHook(reinterpret_cast<LPVOID>(g_targets.handle_net_message));
            (void)MH_RemoveHook(reinterpret_cast<LPVOID>(g_targets.handle_net_message));
        }
        if (g_targets.net_session_dtor) {
            (void)MH_DisableHook(reinterpret_cast<LPVOID>(g_targets.net_session_dtor));
            (void)MH_RemoveHook(reinterpret_cast<LPVOID>(g_targets.net_session_dtor));
        }
        if (g_targets.net_session_leave) {
            (void)MH_DisableHook(reinterpret_cast<LPVOID>(g_targets.net_session_leave));
            (void)MH_RemoveHook(reinterpret_cast<LPVOID>(g_targets.net_session_leave));
        }
        if (g_targets.net_peer_drop) {
            (void)MH_DisableHook(reinterpret_cast<LPVOID>(g_targets.net_peer_drop));
            (void)MH_RemoveHook(reinterpret_cast<LPVOID>(g_targets.net_peer_drop));
        }
    };

    MH_STATUS st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.handle_net_message),
        reinterpret_cast<LPVOID>(&Hook_HandleNetMessage),
        reinterpret_cast<LPVOID*>(&g_origHandleNetMessage)
    );
    if (st != MH_OK) {
        log::Warn("MH_CreateHook(handle_net_message) failed: %s; co-op skin sync disabled", MH_StatusToString(st));
        rollbackNetHooks();
        return;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.net_session_dtor),
        reinterpret_cast<LPVOID>(&Hook_net_session_dtor),
        reinterpret_cast<LPVOID*>(&g_origNetSessionDtor)
    );
    if (st != MH_OK) {
        log::Warn("MH_CreateHook(net_session_dtor) failed: %s; co-op skin sync disabled", MH_StatusToString(st));
        rollbackNetHooks();
        return;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.net_session_leave),
        reinterpret_cast<LPVOID>(&Hook_net_session_leave),
        reinterpret_cast<LPVOID*>(&g_origNetSessionLeave)
    );
    if (st != MH_OK) {
        log::Warn("MH_CreateHook(net_session_leave) failed: %s; co-op skin sync disabled", MH_StatusToString(st));
        rollbackNetHooks();
        return;
    }

    st = MH_CreateHook(
        reinterpret_cast<LPVOID>(g_targets.net_peer_drop),
        reinterpret_cast<LPVOID>(&Hook_net_peer_drop),
        reinterpret_cast<LPVOID*>(&g_origNetPeerDrop)
    );
    if (st != MH_OK) {
        log::Warn("MH_CreateHook(net_peer_drop) failed: %s; co-op skin sync disabled", MH_StatusToString(st));
        rollbackNetHooks();
        return;
    }

    if (MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.handle_net_message)) != MH_OK ||
        MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.net_session_dtor)) != MH_OK ||
        MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.net_session_leave)) != MH_OK ||
        MH_EnableHook(reinterpret_cast<LPVOID>(g_targets.net_peer_drop)) != MH_OK) {
        log::Warn("MH_EnableHook failed for co-op skin sync hooks; rolling back net sync hooks");
        rollbackNetHooks();
        return;
    }

    g_netSyncInstalled.store(true, std::memory_order_release);
    log::Info("Co-op skin sync 4/4 hooks active (opcode=0x%02X, hnm_e9=%s, dtor_e9=%s, leave_e9=%s, drop_e9=%s, peers_off=0x%x)",
              static_cast<unsigned>(sync::kSkinSyncOpcode),
              g_targets.handle_net_message_already_hooked ? "true" : "false",
              g_targets.net_session_dtor_already_hooked ? "true" : "false",
              g_targets.net_session_leave_already_hooked ? "true" : "false",
              g_targets.net_peer_drop_already_hooked ? "true" : "false",
              g_targets.net_session_peers_data_off);
}

void InstallUiAsync() {
    if (!g_coreInstalled.load(std::memory_order_acquire) || g_stopping.load(std::memory_order_acquire)) {
        return;
    }

    const std::wstring localVersionDll = g_gameDir + L"\\VERSION.dll";

    // Resolve optional UI targets (hud_overlay + show_toast + 17 ImGui 1.92.9 functions)
    std::string uiDiag;
    if (!ResolveUiTargetsFromModule(g_moduleBase, g_targets, &uiDiag)) {
        log::Warn("Optional UI AOB resolution missed (%s); skins continue via character_skins_config.toml",
                  uiDiag.c_str());
        if (DiskFileExists(localVersionDll) && g_targets.coop_targets_resolved) {
            std::string netWaitDiag;
            if (ResolveNetSyncTargetsFromModule(g_moduleBase, g_targets, &netWaitDiag) &&
                !g_targets.handle_net_message_already_hooked && g_targets.handle_net_message != 0) {
                log::Info("Local VERSION.dll detected (UI AOB missed); waiting cooperatively for its net hooks...");
                constexpr int kWaitStepMs = 25;
                constexpr int kMaxWaitMs = 2000;
                int waitedMs = 0;
                bool sawNetHook = false;
                while (waitedMs < kMaxWaitMs && !g_stopping.load(std::memory_order_acquire)) {
                    if (*reinterpret_cast<const volatile uint8_t*>(g_targets.handle_net_message) == 0xE9u) {
                        sawNetHook = true;
                        break;
                    }
                    Sleep(kWaitStepMs);
                    waitedMs += kWaitStepMs;
                }
                if (g_stopping.load(std::memory_order_acquire)) {
                    return;
                }
                if (sawNetHook) {
                    Sleep(50);
                    log::Info("Detected VERSION.dll 0xE9 trampoline on HandleNetMessage after %d ms", waitedMs);
                }
            }
        }
        InstallNetSyncHooks();
        RunConfigOnlySyncFallbackLoop();
        return;
    }

    // Cooperative compatibility with local VERSION.dll (Dirt Town: Mod Economy):
    // Mod Economy checks exact unmodified prologues on hud_overlay and network hooks during its worker startup.
    // Wait briefly for VERSION.dll to install its 0xE9 hooks first, then chain cleanly on top of them!
    if (!g_targets.hud_overlay_already_hooked && DiskFileExists(localVersionDll)) {
        log::Info("Local VERSION.dll detected; waiting cooperatively for its hud_overlay/net hooks...");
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
            // Brief settle so VERSION.dll's single MH_EnableHook(MH_ALL_HOOKS) finishes patching net hooks too.
            Sleep(50);
            log::Info("Detected VERSION.dll 0xE9 trampoline on hud_overlay after %d ms; chaining safely on top",
                      waitedMs);
            // Re-verify hud_overlay prologue tolerance after VERSION.dll patched bytes [0..4]
            if (!ResolveUiTargetsFromModule(g_moduleBase, g_targets, &uiDiag)) {
                log::Warn("Post-VERSION.dll UI re-verification failed: %s", uiDiag.c_str());
                InstallNetSyncHooks();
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

    // Install optional co-op network skin sync hooks (0x7D) cleanly on top of VERSION.dll if present.
    InstallNetSyncHooks();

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

    ClearCoopSyncState("shutdown");
    RestoreInlinedOutfitPatch();

    if (g_mhInitialized.exchange(false, std::memory_order_acq_rel)) {
        (void)MH_DisableHook(MH_ALL_HOOKS);
        (void)MH_Uninitialize();
    }
    g_coreInstalled.store(false, std::memory_order_release);
    g_uiInstalled.store(false, std::memory_order_release);
    g_netSyncInstalled.store(false, std::memory_order_release);
}

} // namespace dtcs::hooks

extern "C" int32_t __fastcall dtcs_resolve_inlined_outfit(const void* game, int32_t walkerIdx) {
    return dtcs::hooks::ResolveInlinedOutfitForGame(game, walkerIdx);
}
