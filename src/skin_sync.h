#pragma once

#include "skins_catalog.h"

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

namespace dtcs::sync {

// Reliable co-op skin synchronization protocol over Dirt Town's SteamLink channel 0.
// Opcode 0x7D is strictly disjoint from vanilla Dirt Town (0x00..0x3A) and Mod Economy
// (0x7E / 0x7F). Verified in dirttown.exe (HandleNetMessage @ RVA 0x0bca8f0 -> 0x0bd0f04)
// that vanilla clients/hosts silently ignore unknown opcodes > 0x3A without disconnecting.
inline constexpr uint8_t  kSkinSyncOpcode           = 0x7Du;
inline constexpr uint8_t  kSkinSyncProtoVersion     = 1u;
inline constexpr uint8_t  kSkinSyncKindClientAnnounce = 1u; // Guest -> Host: local player's skin_id
inline constexpr uint8_t  kSkinSyncKindHostSnapshot   = 2u; // Host  -> Guest(s): authoritative [slot -> skin_id] table
inline constexpr size_t   kSkinSyncHeaderSize       = 12u;
inline constexpr size_t   kMaxSkinSyncSlots         = 64u;
inline constexpr size_t   kMaxSkinSyncPacketBytes   = 4096u;
inline constexpr size_t   kMaxSkinIdLen             = 64u;

struct SkinSlotEntry {
    int32_t     slot = 0;
    std::string skin_id;
};

struct SkinSyncPacket {
    uint8_t                    version = 0;
    uint8_t                    kind = 0;
    std::vector<SkinSlotEntry> entries;
};

// Reject queued snapshots after Bye/leave even if the host peer flag is still set.
inline bool CanApplySnapshot(const void* incoming, const void* active, const void* bye) {
    return incoming && incoming == active && incoming != bye;
}

// Standard IEEE 802.3 CRC32 (polynomial 0xEDB88320).
uint32_t ComputeCrc32(const uint8_t* data, size_t len);

// Validates an ASCII skin ID safe for wire transmission ([A-Za-z0-9_-], 1..64 chars).
bool IsValidSyncSkinId(std::string_view skinId);

// Encodes a Guest -> Host skin announcement frame (opcode 0x7D, kind=1).
// Returns empty vector if skinId is invalid.
std::vector<uint8_t> EncodeClientSkinAnnounce(int32_t localSlot, std::string_view skinId);

// Encodes a Host -> Guest(s) authoritative skin table snapshot (opcode 0x7D, kind=2).
// Requires unique slots including host 0. Never publish a partial table.
std::vector<uint8_t> EncodeHostSkinSnapshot(const std::vector<SkinSlotEntry>& entries);

// Validates and decodes an incoming 0x7D co-op skin sync frame.
bool DecodeSkinSyncPacket(
    const uint8_t* data,
    size_t len,
    SkinSyncPacket& out,
    std::string* errOut = nullptr
);

// Resolves a peer's transmitted skin_id string ("vanilla_0".."vanilla_3" or custom skin id)
// into a local outfit index [0, maxOutfits - 1]. Returns -1 if the skin_id is unknown or
// unavailable locally (e.g., peer uses a newer skin pack), allowing safe fallback to vanilla.
int32_t ResolveRemoteSkinIdToOutfitIndex(
    std::string_view skinId,
    const SkinsCatalog& catalog,
    int32_t maxOutfits
);

} // namespace dtcs::sync
