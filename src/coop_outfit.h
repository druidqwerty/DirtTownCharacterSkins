#pragma once

#include "config.h"
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace dtcs {

// Snapshot of the live Game struct fields controlling co-op avatar outfit assignment
// (resolved dynamically via AOB in aob.cpp, zero hardcoded offsets):
//   - Game + game_local_player_id_off  (int32_t):  0 = host/solo/menu, >= 1 = co-op guest slot
//   - Game + game_in_multiplayer_off   (uint8_t):  0 = solo/menu, 1 = active multiplayer session (host OR guest)
//   - Game + game_is_net_host_off      (uint8_t):  1 = co-op host, 0 = co-op guest (or solo)
//   - Game + game_num_alt_outfits_off  (uint64_t): count of [[figure.outfit]] entries loaded from avatar.toml
struct CoopGameSnapshot {
    bool    valid = false;
    bool    in_multiplayer = false;
    bool    is_net_host = false;
    int32_t local_player_id = 0;
    int32_t num_alt_outfits = 0;
};

// Returns true when this machine is a co-op guest (client joined to a remote host).
// Uses both (in_multiplayer && !is_net_host) AND local_player_id > 0 as defense-in-depth.
inline bool IsCoopGuest(const CoopGameSnapshot& snap) {
    if (!snap.valid) {
        return false;
    }
    return (snap.in_multiplayer && !snap.is_net_host) || (snap.local_player_id > 0);
}

// Resolves the exact outfit index (0 = vanilla base, 1..num_alt_outfits = [[figure.outfit]] entry)
// to render for a given walker/player slot on THIS machine's screen.
//
// Priority order:
//   1. Local player's own slot (`localSlot`): ALWAYS uses `activeOutfitIndex` immediately.
//   2. Remote peer slot with a synced skin from 0x7D (`syncedRemoteOutfit >= 0`): uses `syncedRemoteOutfit`.
//   3. Unsynced Host slot (`slot == 0` on a guest screen): vanilla outfit `0`.
//   4. Unsynced remote guest slot (`slot > 0`): vanilla deterministic `((slot - 1) % vanillaAltCount) + 1`.
inline int32_t ResolveOutfitForSlot(
    int32_t slot,
    int32_t activeOutfitIndex,
    int32_t totalOutfits,
    const CoopGameSnapshot& snap,
    int32_t syncedRemoteOutfit = -1
) {
    const int32_t safeTotal = (std::max)(1, totalOutfits);
    const int32_t engineAltCount = snap.valid
        ? (std::max)(0, snap.num_alt_outfits)
        : (safeTotal - 1);
    const int32_t maxOutfit = (std::min)(safeTotal - 1, engineAltCount);
    const int32_t safeMax = (std::max)(0, maxOutfit);
    const int32_t safeActive = std::clamp(activeOutfitIndex, 0, safeMax);

    if (slot < 0) {
        return 0;
    }

    int32_t localSlot = 0;
    if (IsCoopGuest(snap)) {
        // Co-op guest: never claim slot 0 (Host). If local_player_id has not been assigned yet
        // (<= 0 during initial handshake), return -1 so no remote slot is overwritten.
        localSlot = (snap.local_player_id > 0) ? snap.local_player_id : -1;
    }

    if (slot == localSlot) {
        return safeActive;
    }

    // Remote peer synced via 0x7D co-op skin protocol (only active during multiplayer!).
    if (syncedRemoteOutfit >= 0) {
        return std::clamp(syncedRemoteOutfit, 0, safeMax);
    }

    if (slot == 0) {
        // Unsynced Host seen from a guest's screen keeps vanilla outfit 0.
        return 0;
    }

    const int32_t vanillaAltCount = (std::min)(safeMax, kVanillaOutfitCount - 1);
    if (vanillaAltCount <= 0) {
        return 0;
    }
    return ((slot - 1) % vanillaAltCount) + 1;
}

// Value to synchronize into dirttown.exe's global g_local_outfit variable.
// On a co-op guest PC, slot 0 is the HOST: keep g_local_outfit equal to Host's synced outfit
// (or 0 if Host is unsynced) so no auxiliary reader can apply the guest's pick onto the Host.
inline int32_t ComputeLocalGlobalOutfitValue(
    int32_t activeOutfitIndex,
    int32_t totalOutfits,
    const CoopGameSnapshot& snap,
    int32_t syncedHostOutfit = -1
) {
    const int32_t safeTotal = (std::max)(1, totalOutfits);
    const int32_t maxOutfit = snap.valid
        ? (std::min)(safeTotal - 1, (std::max)(0, snap.num_alt_outfits))
        : (safeTotal - 1);
    const int32_t safeMax = (std::max)(0, maxOutfit);

    if (IsCoopGuest(snap)) {
        return (syncedHostOutfit >= 0) ? std::clamp(syncedHostOutfit, 0, safeMax) : 0;
    }
    return std::clamp(activeOutfitIndex, 0, safeMax);
}

// Maps a desired outfit index (0..engineNumAltOutfits) to the r8d argument expected by
// dirttown.exe's emit_garments(ctx, figure, slot, ...) without relying on g_local_outfit:
//   - targetOutfit <= 0  -> r8d = -1 (emit_garments takes jne -> jle -> xor r14d, r14d => outfit 0)
//   - 1..engineNumAlt    -> r8d = targetOutfit (emit_garments computes ((r8d - 1) % num_alt) + 1 == targetOutfit)
//   - out-of-range       -> r8d = 0 (defensive fallback to g_local_outfit)
inline int32_t MapOutfitToEmitGarmentsArg(int32_t targetOutfit, int32_t engineNumAltOutfits) {
    if (targetOutfit <= 0) {
        return -1;
    }
    if (engineNumAltOutfits > 0 && targetOutfit <= engineNumAltOutfits) {
        return targetOutfit;
    }
    return 0;
}

// Exact size of the inlined walker outfit selection block (RVA 0x00e036b5..0x00e036d7).
constexpr size_t kInlinedOutfitPatchBytes = 35;

// Verifies that the 35-byte window matches dirttown.exe's exact inlined walker outfit selection
// before patching (wildcards only the 4-byte jne rel32 and 4-byte g_local_outfit RIP disp32).
inline bool VerifyInlinedOutfitOriginalBytes(const uint8_t orig[kInlinedOutfitPatchBytes]) {
    if (!orig) {
        return false;
    }
    // [0..10]:  mov eax, dword ptr [rsp+0x80]; test eax, eax; jne rel32
    static constexpr uint8_t kLead[11] = {
        0x8Bu, 0x84u, 0x24u, 0x80u, 0x00u, 0x00u, 0x00u,
        0x85u, 0xC0u,
        0x0Fu, 0x85u
    };
    // [15..16]: mov eax, dword ptr [rip+disp32]
    static constexpr uint8_t kMid[2] = { 0x8Bu, 0x05u };
    // [21..34]: xor edx, edx; test eax, eax; cmovns edx, eax; mov dword ptr [rsp+0x130], edx
    static constexpr uint8_t kTail[14] = {
        0x31u, 0xD2u,
        0x85u, 0xC0u,
        0x0Fu, 0x49u, 0xD0u,
        0x89u, 0x94u, 0x24u, 0x30u, 0x01u, 0x00u, 0x00u
    };
    return std::memcmp(orig + 0, kLead, sizeof(kLead)) == 0 &&
           std::memcmp(orig + 15, kMid, sizeof(kMid)) == 0 &&
           std::memcmp(orig + 21, kTail, sizeof(kTail)) == 0;
}

// Encodes the 35-byte replacement for dirttown.exe's inlined walker outfit selection:
//   [00..06] (7B):  8B 94 24 80 00 00 00    mov edx, dword ptr [rsp + 0x80]   (walker_idx)
//   [07..16] (10B): 48 B8 <imm64>           mov rax, stubAddress              (&dtcs_inlined_outfit_stub)
//   [17..18] (2B):  FF D0                   call rax                          (RSI=Game*, EDX=walker_idx -> EAX=outfit)
//   [19..25] (7B):  89 84 24 30 01 00 00    mov dword ptr [rsp + 0x130], eax  (store outfit index)
//   [26..34] (9B):  90 x 9                  nop
inline void BuildInlinedOutfitPatch(uintptr_t stubAddress, uint8_t outPatch[kInlinedOutfitPatchBytes]) {
    outPatch[0] = 0x8Bu;
    outPatch[1] = 0x94u;
    outPatch[2] = 0x24u;
    outPatch[3] = 0x80u;
    outPatch[4] = 0x00u;
    outPatch[5] = 0x00u;
    outPatch[6] = 0x00u;

    outPatch[7] = 0x48u;
    outPatch[8] = 0xB8u;
    const uint64_t addr64 = static_cast<uint64_t>(stubAddress);
    std::memcpy(outPatch + 9, &addr64, sizeof(addr64));

    outPatch[17] = 0xFFu;
    outPatch[18] = 0xD0u;

    outPatch[19] = 0x89u;
    outPatch[20] = 0x84u;
    outPatch[21] = 0x24u;
    outPatch[22] = 0x30u;
    outPatch[23] = 0x01u;
    outPatch[24] = 0x00u;
    outPatch[25] = 0x00u;

    for (size_t i = 26; i < kInlinedOutfitPatchBytes; ++i) {
        outPatch[i] = 0x90u;
    }
}

} // namespace dtcs
