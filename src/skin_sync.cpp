#include "skin_sync.h"
#include "config.h"

#include <algorithm>
#include <cstring>

namespace dtcs::sync {
namespace {

constexpr uint8_t kMagic[4] = { 'D', 'T', 'S', 'K' };

void SetErr(std::string* errOut, const char* msg) {
    if (errOut && msg) {
        *errOut = msg;
    }
}

void AppendU16LE(std::vector<uint8_t>& buf, uint16_t v) {
    buf.push_back(static_cast<uint8_t>(v & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
}

void AppendI32LE(std::vector<uint8_t>& buf, int32_t v) {
    const uint32_t u = static_cast<uint32_t>(v);
    buf.push_back(static_cast<uint8_t>(u & 0xFFu));
    buf.push_back(static_cast<uint8_t>((u >> 8) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((u >> 16) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((u >> 24) & 0xFFu));
}

void WriteU32LE(uint8_t* dst, uint32_t v) {
    dst[0] = static_cast<uint8_t>(v & 0xFFu);
    dst[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
    dst[2] = static_cast<uint8_t>((v >> 16) & 0xFFu);
    dst[3] = static_cast<uint8_t>((v >> 24) & 0xFFu);
}

uint16_t ReadU16LE(const uint8_t* src) {
    return static_cast<uint16_t>(
        static_cast<uint16_t>(src[0]) |
        (static_cast<uint16_t>(src[1]) << 8)
    );
}

uint32_t ReadU32LE(const uint8_t* src) {
    return static_cast<uint32_t>(src[0]) |
           (static_cast<uint32_t>(src[1]) << 8) |
           (static_cast<uint32_t>(src[2]) << 16) |
           (static_cast<uint32_t>(src[3]) << 24);
}

uint32_t ComputePacketCrc(const uint8_t* data, size_t len) {
    // CRC covers header bytes [0..7] followed by payload bytes [12..len) (skipping CRC field [8..11]).
    uint32_t crc = 0xFFFFFFFFu;
    auto feed = [&](const uint8_t* p, size_t n) {
        for (size_t i = 0; i < n; ++i) {
            crc ^= static_cast<uint32_t>(p[i]);
            for (int bit = 0; bit < 8; ++bit) {
                const uint32_t mask = static_cast<uint32_t>(-static_cast<int32_t>(crc & 1u));
                crc = (crc >> 1) ^ (0xEDB88320u & mask);
            }
        }
    };
    feed(data, 8);
    if (len > kSkinSyncHeaderSize) {
        feed(data + kSkinSyncHeaderSize, len - kSkinSyncHeaderSize);
    }
    return ~crc;
}

std::vector<uint8_t> EncodeEntriesPacket(uint8_t kind, const std::vector<SkinSlotEntry>& entries) {
    if (entries.size() > kMaxSkinSyncSlots) return {};
    bool seen[kMaxSkinSyncSlots]{};
    std::vector<uint8_t> pkt;
    pkt.reserve(kSkinSyncHeaderSize + entries.size() * 24u);

    pkt.push_back(kSkinSyncOpcode);
    pkt.push_back(kMagic[0]);
    pkt.push_back(kMagic[1]);
    pkt.push_back(kMagic[2]);
    pkt.push_back(kMagic[3]);
    pkt.push_back(kSkinSyncProtoVersion);
    pkt.push_back(kind);
    pkt.push_back(0u); // count placeholder
    // 4-byte CRC32 placeholder at [8..11]
    pkt.push_back(0u);
    pkt.push_back(0u);
    pkt.push_back(0u);
    pkt.push_back(0u);

    size_t written = 0;
    for (const SkinSlotEntry& e : entries) {
        if (e.slot < 0 || static_cast<size_t>(e.slot) >= kMaxSkinSyncSlots ||
            seen[e.slot] || !IsValidSyncSkinId(e.skin_id)) return {};
        seen[e.slot] = true;
        const size_t entryBytes = 4u + 2u + e.skin_id.size();
        if (pkt.size() + entryBytes > kMaxSkinSyncPacketBytes) return {};
        AppendI32LE(pkt, e.slot);
        AppendU16LE(pkt, static_cast<uint16_t>(e.skin_id.size()));
        pkt.insert(pkt.end(), e.skin_id.begin(), e.skin_id.end());
        ++written;
    }

    if (written == 0 || (kind == kSkinSyncKindHostSnapshot && !seen[0])) {
        return {};
    }

    pkt[7] = static_cast<uint8_t>(written);
    const uint32_t crc = ComputePacketCrc(pkt.data(), pkt.size());
    WriteU32LE(pkt.data() + 8, crc);
    return pkt;
}

} // namespace

uint32_t ComputeCrc32(const uint8_t* data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    if (data) {
        for (size_t i = 0; i < len; ++i) {
            crc ^= static_cast<uint32_t>(data[i]);
            for (int bit = 0; bit < 8; ++bit) {
                const uint32_t mask = static_cast<uint32_t>(-static_cast<int32_t>(crc & 1u));
                crc = (crc >> 1) ^ (0xEDB88320u & mask);
            }
        }
    }
    return ~crc;
}

bool IsValidSyncSkinId(std::string_view skinId) {
    if (skinId.empty() || skinId.size() > kMaxSkinIdLen) {
        return false;
    }
    for (char c : skinId) {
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

std::vector<uint8_t> EncodeClientSkinAnnounce(int32_t localSlot, std::string_view skinId) {
    if (localSlot <= 0 || static_cast<size_t>(localSlot) >= kMaxSkinSyncSlots || !IsValidSyncSkinId(skinId)) {
        return {};
    }
    std::vector<SkinSlotEntry> entries;
    entries.push_back(SkinSlotEntry{ localSlot, std::string(skinId) });
    return EncodeEntriesPacket(kSkinSyncKindClientAnnounce, entries);
}

std::vector<uint8_t> EncodeHostSkinSnapshot(const std::vector<SkinSlotEntry>& entries) {
    return EncodeEntriesPacket(kSkinSyncKindHostSnapshot, entries);
}

bool DecodeSkinSyncPacket(
    const uint8_t* data,
    size_t len,
    SkinSyncPacket& out,
    std::string* errOut
) {
    out = SkinSyncPacket{};
    if (errOut) {
        errOut->clear();
    }
    if (!data || len < kSkinSyncHeaderSize || len > kMaxSkinSyncPacketBytes) {
        SetErr(errOut, "invalid packet length");
        return false;
    }
    if (data[0] != kSkinSyncOpcode) {
        SetErr(errOut, "unexpected opcode");
        return false;
    }
    if (std::memcmp(data + 1, kMagic, sizeof(kMagic)) != 0) {
        SetErr(errOut, "magic mismatch");
        return false;
    }
    const uint8_t ver = data[5];
    if (ver != kSkinSyncProtoVersion) {
        SetErr(errOut, "unsupported protocol version");
        return false;
    }
    const uint8_t kind = data[6];
    if (kind != kSkinSyncKindClientAnnounce && kind != kSkinSyncKindHostSnapshot) {
        SetErr(errOut, "unknown packet kind");
        return false;
    }
    const uint8_t count = data[7];
    if (count == 0 || count > kMaxSkinSyncSlots) {
        SetErr(errOut, "invalid entry count");
        return false;
    }
    if (kind == kSkinSyncKindClientAnnounce && count != 1u) {
        SetErr(errOut, "client announce must carry exactly 1 entry");
        return false;
    }

    const uint32_t wireCrc = ReadU32LE(data + 8);
    const uint32_t calcCrc = ComputePacketCrc(data, len);
    if (wireCrc != calcCrc) {
        SetErr(errOut, "CRC32 mismatch");
        return false;
    }

    std::vector<SkinSlotEntry> parsed;
    bool seen[kMaxSkinSyncSlots]{};
    parsed.reserve(count);
    size_t pos = kSkinSyncHeaderSize;
    for (uint8_t i = 0; i < count; ++i) {
        if (pos + 6u > len) {
            SetErr(errOut, "truncated slot header");
            return false;
        }
        const int32_t slot = static_cast<int32_t>(ReadU32LE(data + pos));
        const uint16_t idLen = ReadU16LE(data + pos + 4u);
        pos += 6u;
        if (slot < 0 || static_cast<size_t>(slot) >= kMaxSkinSyncSlots) {
            SetErr(errOut, "slot out of range");
            return false;
        }
        if (seen[slot] || (slot == 0 && kind == kSkinSyncKindClientAnnounce)) {
            SetErr(errOut, "duplicate slot or invalid guest slot");
            return false;
        }
        seen[slot] = true;
        if (idLen == 0 || idLen > kMaxSkinIdLen || pos + idLen > len) {
            SetErr(errOut, "invalid or truncated skin_id");
            return false;
        }
        const std::string_view sv(reinterpret_cast<const char*>(data + pos), idLen);
        if (!IsValidSyncSkinId(sv)) {
            SetErr(errOut, "illegal characters in skin_id");
            return false;
        }
        parsed.push_back(SkinSlotEntry{ slot, std::string(sv) });
        pos += idLen;
    }

    if (kind == kSkinSyncKindHostSnapshot && !seen[0]) {
        SetErr(errOut, "snapshot missing host");
        return false;
    }
    if (pos != len) {
        SetErr(errOut, "unexpected trailing bytes");
        return false;
    }

    out.version = ver;
    out.kind = kind;
    out.entries = std::move(parsed);
    return true;
}

int32_t ResolveRemoteSkinIdToOutfitIndex(
    std::string_view skinId,
    const SkinsCatalog& catalog,
    int32_t maxOutfits
) {
    if (!IsValidSyncSkinId(skinId) || maxOutfits <= 0) {
        return -1;
    }
    if (skinId == "vanilla_0" || skinId == "vanilla") {
        return 0;
    }
    if (skinId == "vanilla_1") {
        return (1 < maxOutfits) ? 1 : -1;
    }
    if (skinId == "vanilla_2") {
        return (2 < maxOutfits) ? 2 : -1;
    }
    if (skinId == "vanilla_3") {
        return (3 < maxOutfits) ? 3 : -1;
    }
    for (size_t i = 0; i < catalog.skins.size(); ++i) {
        if (catalog.skins[i].id == skinId) {
            const int32_t idx = kVanillaOutfitCount + static_cast<int32_t>(i);
            return (idx < maxOutfits) ? idx : -1;
        }
    }
    return -1;
}

} // namespace dtcs::sync
