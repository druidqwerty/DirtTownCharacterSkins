#include "aob.h"
#include "coop_outfit.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <algorithm>
#include <cstdarg>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>

namespace dtcs {
namespace {

constexpr int16_t W = -1; // wildcard byte

void SetDiag(std::string* diagOut, const char* msg) {
    if (diagOut && msg) {
        *diagOut = msg;
    }
}

void SetDiagFmt(std::string* diagOut, const char* fmt, ...) {
    if (!diagOut || !fmt) {
        return;
    }
    char buf[512]{};
    va_list args;
    va_start(args, fmt);
    _vsnprintf_s(buf, sizeof(buf), _TRUNCATE, fmt, args);
    va_end(args);
    *diagOut = buf;
}

bool MatchPatternAt(const uint8_t* buf, size_t offset, const int16_t* pat, size_t patLen) {
    for (size_t i = 0; i < patLen; ++i) {
        const int16_t expected = pat[i];
        if (expected >= 0 && buf[offset + i] != static_cast<uint8_t>(expected)) {
            return false;
        }
    }
    return true;
}

template <size_t N>
bool FindUniqueInRange(
    const uint8_t* buf,
    size_t bufSize,
    size_t rangeStart,
    size_t rangeEnd,
    const int16_t (&pat)[N],
    const char* name,
    size_t& outOffset,
    std::string* diagOut
) {
    if (!buf || rangeStart > rangeEnd || rangeEnd > bufSize) {
        SetDiagFmt(diagOut, "%s: invalid scan range [0x%zx, 0x%zx) for size 0x%zx",
                   name, rangeStart, rangeEnd, bufSize);
        return false;
    }
    if (rangeEnd - rangeStart < N) {
        SetDiagFmt(diagOut, "%s: scan window (0x%zx bytes) smaller than pattern (%zu bytes)",
                   name, rangeEnd - rangeStart, N);
        return false;
    }

    const size_t lastStart = rangeEnd - N;
    size_t matchCount = 0;
    size_t firstOff = 0;
    size_t secondOff = 0;

    if (pat[0] >= 0) {
        const uint8_t leadByte = static_cast<uint8_t>(pat[0]);
        size_t pos = rangeStart;
        while (pos <= lastStart) {
            const size_t avail = (lastStart - pos) + 1;
            const void* hit = std::memchr(buf + pos, leadByte, avail);
            if (!hit) {
                break;
            }
            const size_t idx = static_cast<size_t>(static_cast<const uint8_t*>(hit) - buf);
            if (MatchPatternAt(buf, idx, pat, N)) {
                ++matchCount;
                if (matchCount == 1) {
                    firstOff = idx;
                } else if (matchCount == 2) {
                    secondOff = idx;
                }
            }
            pos = idx + 1;
        }
    } else {
        for (size_t idx = rangeStart; idx <= lastStart; ++idx) {
            if (MatchPatternAt(buf, idx, pat, N)) {
                ++matchCount;
                if (matchCount == 1) {
                    firstOff = idx;
                } else if (matchCount == 2) {
                    secondOff = idx;
                }
            }
        }
    }

    if (matchCount == 0) {
        SetDiagFmt(diagOut, "%s: pattern not found in [0x%zx, 0x%zx)", name, rangeStart, rangeEnd);
        return false;
    }
    if (matchCount > 1) {
        SetDiagFmt(diagOut, "%s: ambiguous pattern (%zu matches; first=+0x%zx, second=+0x%zx)",
                   name, matchCount, firstOff, secondOff);
        return false;
    }

    outOffset = firstOff;
    return true;
}

bool MatchBytes(const uint8_t* buf, size_t bufSize, size_t offset, const uint8_t* expected, size_t len) {
    if (offset > bufSize || len > bufSize - offset) {
        return false;
    }
    return std::memcmp(buf + offset, expected, len) == 0;
}

bool ReadU32LE(const uint8_t* buf, size_t bufSize, size_t offset, uint32_t& outVal) {
    if (offset > bufSize || sizeof(uint32_t) > bufSize - offset) {
        return false;
    }
    std::memcpy(&outVal, buf + offset, sizeof(outVal));
    return true;
}

void ClearCoopTargets(ResolvedTargets& res) {
    res.inlined_outfit_patch = 0;
    res.game_local_player_id_off = 0;
    res.game_in_multiplayer_off = 0;
    res.game_is_net_host_off = 0;
    res.game_num_alt_outfits_off = 0;
    res.net_session_local_player_id_off = 0;
    res.net_session_is_host_off = 0;
    res.coop_targets_resolved = false;
}

void ClearNetSyncTargets(ResolvedTargets& res) {
    res.handle_net_message = 0;
    res.handle_net_message_already_hooked = false;
    res.net_session_dtor = 0;
    res.net_session_dtor_already_hooked = false;
    res.net_session_leave = 0;
    res.net_session_leave_already_hooked = false;
    res.net_peer_drop = 0;
    res.net_peer_drop_already_hooked = false;
    res.net_session_peers_data_off = 0;
    res.net_sync_targets_resolved = false;
}

bool MatchPrologueOrE9(
    const uint8_t* buf,
    size_t bufSize,
    size_t prologueOff,
    const uint8_t* expected,
    size_t expectedLen,
    bool& outAlreadyHooked
) {
    outAlreadyHooked = false;
    if (expectedLen <= 5 || prologueOff > bufSize || expectedLen > bufSize - prologueOff) {
        return false;
    }
    if (MatchBytes(buf, bufSize, prologueOff, expected, expectedLen)) {
        return true;
    }
    if (buf[prologueOff] == 0xE9u &&
        MatchBytes(buf, bufSize, prologueOff + 5, expected + 5, expectedLen - 5)) {
        outAlreadyHooked = true;
        return true;
    }
    return false;
}

bool DecodeRipRelative(
    const uint8_t* buf,
    size_t bufSize,
    uintptr_t textVA,
    size_t instrOff,
    size_t dispOffInInstr,
    size_t instrLen,
    uintptr_t& outVA
) {
    if (instrOff > bufSize || instrLen > bufSize - instrOff || dispOffInInstr + 4 > instrLen) {
        return false;
    }
    int32_t disp = 0;
    std::memcpy(&disp, buf + instrOff + dispOffInInstr, sizeof(disp));
    const uintptr_t nextVA = textVA + instrOff + instrLen;
    outVA = nextVA + static_cast<uintptr_t>(static_cast<intptr_t>(disp));
    return true;
}

bool VAInText(uintptr_t va, uintptr_t textVA, size_t textSize, size_t& outOff) {
    if (va < textVA) {
        return false;
    }
    const uintptr_t delta = va - textVA;
    if (delta >= textSize) {
        return false;
    }
    outOff = static_cast<size_t>(delta);
    return true;
}

void ClearUiTargets(ResolvedTargets& res) {
    res.hud_overlay = 0;
    res.hud_overlay_already_hooked = false;
    res.show_toast = 0;

    res.imgui_begin = 0;
    res.imgui_end = 0;
    res.imgui_button = 0;
    res.imgui_same_line = 0;
    res.imgui_text_colored = 0;
    res.imgui_push_style_color_u32 = 0;
    res.imgui_pop_style_color = 0;
    res.imgui_set_next_window_pos = 0;
    res.imgui_set_next_window_size = 0;
    res.imgui_begin_child = 0;
    res.imgui_end_child = 0;
    res.imgui_is_item_hovered = 0;
    res.imgui_set_tooltip = 0;
    res.imgui_push_id_str = 0;
    res.imgui_push_id_str_already_hooked = false;
    res.imgui_pop_id = 0;
    res.imgui_get_io = 0;
    res.imgui_calc_text_size = 0;

    res.ui_targets_resolved = false;
}

struct TextSectionView {
    const uint8_t* bytes = nullptr;
    size_t size = 0;
    uintptr_t va = 0;
    size_t size_of_image = 0;
};

bool LocateTextSection(uintptr_t moduleBase, TextSectionView& out, std::string* diagOut) {
    out = TextSectionView{};
    if (moduleBase == 0) {
        SetDiag(diagOut, "moduleBase is null");
        return false;
    }

    const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(moduleBase);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE ||
        dos->e_lfanew < static_cast<LONG>(sizeof(IMAGE_DOS_HEADER)) ||
        dos->e_lfanew > 0x10000) {
        SetDiag(diagOut, "invalid DOS header");
        return false;
    }

    const size_t ntOffset = static_cast<size_t>(dos->e_lfanew);
    const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(moduleBase + ntOffset);
    if (nt->Signature != IMAGE_NT_SIGNATURE || nt->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR64_MAGIC) {
        SetDiag(diagOut, "invalid PE64 NT headers");
        return false;
    }

    const size_t sizeOfImage = static_cast<size_t>(nt->OptionalHeader.SizeOfImage);
    if (sizeOfImage < sizeof(IMAGE_NT_HEADERS64) ||
        ntOffset > sizeOfImage - sizeof(IMAGE_NT_HEADERS64) ||
        sizeOfImage > (std::numeric_limits<uintptr_t>::max)() - moduleBase) {
        SetDiag(diagOut, "invalid PE64 SizeOfImage");
        return false;
    }

    const size_t optHdrOff = ntOffset + offsetof(IMAGE_NT_HEADERS64, OptionalHeader);
    const size_t optHdrSize = static_cast<size_t>(nt->FileHeader.SizeOfOptionalHeader);
    if (optHdrSize < sizeof(IMAGE_OPTIONAL_HEADER64) ||
        optHdrOff > sizeOfImage ||
        optHdrSize > sizeOfImage - optHdrOff) {
        SetDiag(diagOut, "PE64 OptionalHeader out of image bounds");
        return false;
    }

    const size_t secTableOff = optHdrOff + optHdrSize;
    const WORD numSections = nt->FileHeader.NumberOfSections;
    const size_t secTableBytes = static_cast<size_t>(numSections) * sizeof(IMAGE_SECTION_HEADER);
    if (secTableOff > sizeOfImage || secTableBytes > sizeOfImage - secTableOff) {
        SetDiag(diagOut, "PE64 section table out of image bounds");
        return false;
    }

    const IMAGE_SECTION_HEADER* sec = IMAGE_FIRST_SECTION(nt);
    for (WORD i = 0; i < numSections; ++i) {
        char nameBuf[9]{};
        std::memcpy(nameBuf, sec[i].Name, 8);
        if (std::strcmp(nameBuf, ".text") == 0) {
            const size_t secRva = static_cast<size_t>(sec[i].VirtualAddress);
            const size_t textSize = sec[i].Misc.VirtualSize > 0
                ? static_cast<size_t>(sec[i].Misc.VirtualSize)
                : static_cast<size_t>(sec[i].SizeOfRawData);
            if (secRva > sizeOfImage || textSize > sizeOfImage - secRva) {
                SetDiagFmt(diagOut, ".text section out of image bounds (rva=0x%zx, size=0x%zx, image=0x%zx)",
                           secRva, textSize, sizeOfImage);
                return false;
            }
            out.va = moduleBase + secRva;
            out.bytes = reinterpret_cast<const uint8_t*>(out.va);
            out.size = textSize;
            out.size_of_image = sizeOfImage;
            return true;
        }
    }

    SetDiag(diagOut, ".text section not found in module");
    return false;
}

} // namespace

bool ResolveCoreTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& out,
    std::string* diagOut
) {
    out = ResolvedTargets{};
    if (diagOut) {
        diagOut->clear();
    }
    if (!textBytes || textSize == 0) {
        SetDiag(diagOut, "empty .text buffer");
        return false;
    }

    // 1. read_asset (RVA 0x12768f0): bool __fastcall(const LibstdcxxString* path, LibstdcxxString* outBytes)
    //    NOTE: staging5 contains a duplicate twin at RVA 0x1276af0 with identical instructions except
    //    relative call displacements shifted by -0x200. Keeping the first `call get_pack_ptr` disp32
    //    (`E8 F3 85 FF FF`) concrete uniquely selects 0x12768f0 (31 callers) and rejects 0x1276af0.
    static constexpr int16_t kPatReadAsset[] = {
        0x41, 0x56, 0x55, 0x57, 0x56, 0x53,
        0x48, 0x83, 0xC4, 0x80,
        0x48, 0x8D, 0x7C, 0x24, 0x70,
        0xC6, 0x44, 0x24, 0x70, 0x00,
        0x48, 0x89, 0xCE,
        0x48, 0x89, 0xD3,
        0x48, 0x89, 0x7C, 0x24, 0x60,
        0x48, 0xC7, 0x44, 0x24, 0x68, 0x00, 0x00, 0x00, 0x00,
        0xE8, 0xF3, 0x85, 0xFF, 0xFF,
        0x48, 0x85, 0xC0,
        0x74, 0x56,
        0x48, 0x8B, 0x56, 0x08,
        0x48, 0x8B, 0x0E,
        0x4C, 0x8D, 0x44, 0x24, 0x60,
        0xE8, W, W, W, W,
        0x84, 0xC0,
        0x74, 0x41
    };

    // 2. asset_exists (RVA 0x1276cf0): bool __fastcall(const LibstdcxxString* path)
    //    staging5 dropped `push rdi`, switched to `sub rsp, 0x98`, and uses `rsi` for SSO buffer.
    static constexpr int16_t kPatAssetExists[] = {
        0x56, 0x53, 0x48, 0x81, 0xEC, 0x98, 0x00, 0x00, 0x00,
        0x48, 0x8D, 0x74, 0x24, 0x50,
        0x48, 0x89, 0xCB,
        0xC6, 0x44, 0x24, 0x50, 0x00,
        0x48, 0x89, 0x74, 0x24, 0x40,
        0x48, 0xC7, 0x44, 0x24, 0x48, 0x00, 0x00, 0x00, 0x00,
        0xE8, W, W, W, W,
        0x48, 0x8B, 0x0B,
        0x48, 0x8B, 0x53, 0x08,
        0x48, 0x85, 0xC0,
        0x74, 0x53,
        0x4C, 0x8D, 0x44, 0x24, 0x40,
        0xE8, W, W, W, W,
        0x84, 0xC0,
        0x0F, 0x84, 0xE9, 0x00, 0x00, 0x00,
        0xE8, W, W, W, W,
        0x48, 0x8D, 0x54, 0x24, 0x40,
        0x48, 0x89, 0xC1,
        0xE8, W, W, W, W,
        0x48, 0x85, 0xC0,
        0x0F, 0x95, 0xC3
    };

    // 3. emit_garments (RVA 0x0d6a050) -> RIP-relative `8B 05 <disp32>` at +0x2C -> g_local_outfit (RVA 0x1e41938)
    static constexpr int16_t kPatEmitGarments[] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53,
        0x48, 0x81, 0xEC, 0xA8, 0x02, 0x00, 0x00,
        0x48, 0x8B, 0x79, 0x08,
        0x48, 0x8D, 0x5C, 0x24, 0x6F,
        0x49, 0x89, 0xD5,
        0x48, 0x83, 0xE3, 0xE0,
        0x45, 0x85, 0xC0,
        0x0F, 0x85, W, W, W, W,
        0x8B, 0x05, W, W, W, W,
        0x31, 0xD2,
        0x85, 0xC0,
        0x0F, 0x49, 0xD0,
        0x41, 0x89, 0xD6
    };
    constexpr size_t kEmitGarmentsOutfitMovOff = 0x2C;

    // 4. Optional second read of g_local_outfit (legacy staging4 inlined seated-walker site).
    //    Absent in staging5 where GCC no longer inlines emit_garments (all 5 paths call it directly).
    static constexpr int16_t kPatLocalOutfitRef2[] = {
        0x8B, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00,
        0x85, 0xC0,
        0x0F, 0x85, W, W, W, W,
        0x8B, 0x05, W, W, W, W,
        0x31, 0xD2,
        0x85, 0xC0,
        0x0F, 0x49, 0xD0,
        0x89, 0x94, 0x24, 0x30, 0x01, 0x00, 0x00,
        0x48, 0x8B, 0x86, 0xE0, 0x24, 0x01, 0x00
    };
    constexpr size_t kLocalOutfitRef2MovOff = 0x0F;

    // 5. game_operator_new (RVA 0x1b24ce0): libstdc++ operator new(size_t)
    static constexpr int16_t kPatGameOperatorNew[] = {
        0x53, 0x48, 0x83, 0xEC, 0x20,
        0xB8, 0x01, 0x00, 0x00, 0x00,
        0x48, 0x85, 0xC9,
        0x48, 0x0F, 0x45, 0xC1,
        0x48, 0x89, 0xC3,
        0x48, 0x89, 0xD9,
        0xE8, W, W, W, W,
        0x48, 0x85, 0xC0,
        0x74, 0x06,
        0x48, 0x83, 0xC4, 0x20, 0x5B, 0xC3,
        0xE8, W, W, W, W,
        0x48, 0x85, 0xC0,
        0x74, 0x04,
        0xFF, 0xD0,
        0xEB, 0xDF
    };

    // 6. std_string_dtor (RVA 0x1af13b0) + 7. game_operator_delete (RVA 0x1b24c60) via E9 at +0x0F
    static constexpr int16_t kPatStdStringDtor[] = {
        0x48, 0x8B, 0x01, 0x48, 0x83, 0xC1, 0x10, 0x48,
        0x39, 0xC8, 0x74, 0x0C, 0x48, 0x89, 0xC1, 0xE9,
        W, W, W, W, 0x0F, 0x1F, 0x40, 0x00, 0xC3, 0x90,
        0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x57, 0x56,
        0x53, 0x48, 0x83, 0xEC, 0x40, 0x48, 0xB8, 0xFE,
        0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x7F
    };
    static constexpr uint8_t kExpectedMovEaxRip[2] = { 0x8B, 0x05 };
    static constexpr uint8_t kExpectedJmpE9[1]     = { 0xE9 };

    size_t readAssetOff = 0;
    size_t assetExistsOff = 0;
    size_t emitGarmentsOff = 0;
    size_t outfitRef2Off = 0;
    size_t opNewOff = 0;
    size_t strDtorOff = 0;

    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatReadAsset, "read_asset", readAssetOff, diagOut)) {
        return false;
    }
    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatAssetExists, "asset_exists", assetExistsOff, diagOut)) {
        return false;
    }
    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatEmitGarments, "emit_garments", emitGarmentsOff, diagOut)) {
        return false;
    }
    std::string ref2Diag;
    const bool hasOutfitRef2 = FindUniqueInRange(textBytes, textSize, 0, textSize, kPatLocalOutfitRef2, "g_local_outfit.ref2", outfitRef2Off, &ref2Diag);
    if (!hasOutfitRef2 && ref2Diag.find("ambiguous") != std::string::npos) {
        SetDiag(diagOut, ref2Diag.c_str());
        return false;
    }
    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatGameOperatorNew, "game_operator_new", opNewOff, diagOut)) {
        return false;
    }
    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatStdStringDtor, "std_string_dtor", strDtorOff, diagOut)) {
        return false;
    }

    uintptr_t outfitVA1 = 0;
    if (!MatchBytes(textBytes, textSize, emitGarmentsOff + kEmitGarmentsOutfitMovOff,
                    kExpectedMovEaxRip, sizeof(kExpectedMovEaxRip)) ||
        !DecodeRipRelative(textBytes, textSize, textVA, emitGarmentsOff + kEmitGarmentsOutfitMovOff, 2, 6, outfitVA1)) {
        SetDiag(diagOut, "emit_garments: failed to decode g_local_outfit RIP-relative disp32");
        return false;
    }
    if (hasOutfitRef2) {
        uintptr_t outfitVA2 = 0;
        if (!MatchBytes(textBytes, textSize, outfitRef2Off + kLocalOutfitRef2MovOff,
                        kExpectedMovEaxRip, sizeof(kExpectedMovEaxRip)) ||
            !DecodeRipRelative(textBytes, textSize, textVA, outfitRef2Off + kLocalOutfitRef2MovOff, 2, 6, outfitVA2)) {
            SetDiag(diagOut, "g_local_outfit.ref2: failed to decode RIP-relative disp32");
            return false;
        }
        if (outfitVA1 != outfitVA2) {
            SetDiagFmt(diagOut, "g_local_outfit cross-check mismatch (0x%llx vs 0x%llx)",
                       static_cast<unsigned long long>(outfitVA1),
                       static_cast<unsigned long long>(outfitVA2));
            return false;
        }
    }

    uintptr_t opDeleteVA = 0;
    size_t opDeleteOff = 0;
    if (!MatchBytes(textBytes, textSize, strDtorOff + 0x0F, kExpectedJmpE9, sizeof(kExpectedJmpE9)) ||
        !DecodeRipRelative(textBytes, textSize, textVA, strDtorOff + 0x0F, 1, 5, opDeleteVA) ||
        !VAInText(opDeleteVA, textVA, textSize, opDeleteOff)) {
        SetDiag(diagOut, "std_string_dtor: failed to decode game_operator_delete jump");
        return false;
    }

    out.read_asset = textVA + readAssetOff;
    out.asset_exists = textVA + assetExistsOff;
    out.emit_garments = textVA + emitGarmentsOff;
    out.g_local_outfit = outfitVA1;
    out.game_operator_new = textVA + opNewOff;
    out.std_string_dtor = textVA + strDtorOff;
    out.game_operator_delete = opDeleteVA;
    out.core_targets_resolved = true;

    // Opportunistic dynamic resolution of co-op avatar targets (gracefully skipped if absent
    // in synthetic minimal core-only images; required & asserted against live dirttown.exe):
    //   - kPatCoopRoleJoin (RVA 0x0b5cc60; r12=NetSession*, rbx=Game*):
    //       +0x0F (uint32_t): NetSession + local_player_id_off (0x00a8)
    //       +0x18 (uint32_t): Game + local_player_id_off       (0x11b14)
    //       +0x23 (uint32_t): Game + in_multiplayer_off        (0x121c0)
    //       +0x2D (uint32_t): NetSession + is_host_off         (0x1ba4)
    //       +0x33 (uint32_t): Game + is_net_host_off           (0x11a28)
    //   - kPatCoopPlayerSlot (RVA 0x0d92f1d; r15=Game*, rbx=slot):
    //       +0x16 (uint32_t): Game + local_player_id_off       (0x11b14, independent cross-check!)
    //   - Game + num_alt_outfits_off (0x113c8) from emit_garments + 0x26 (`jne rel32` -> `jle <xor r14d, r14d>; mov r9, [rdi + off]; test r9, r9`).
    //   - Optional cross-check & inlined_outfit_patch when kPatLocalOutfitRef2 is present (absent in staging5).
    static constexpr int16_t kPatCoopRoleJoin[] = {
        0x48, 0x89, 0xDA, 0x4C, 0x89, 0xE1, 0xE8, W, W, W, W,
        0x41, 0x8B, 0x84, 0x24, W, W, W, W,
        0x48, 0x89, 0xD9,
        0x89, 0x83, W, W, W, W,
        0xE8, W, W, W, W,
        0xC6, 0x83, W, W, W, W, 0x01,
        0x41, 0x0F, 0xB6, 0x84, 0x24, W, W, W, W,
        0x88, 0x83, W, W, W, W
    };
    constexpr size_t kRoleJoinNetLocalPlayerOff  = 0x0F;
    constexpr size_t kRoleJoinGameLocalPlayerOff = 0x18;
    constexpr size_t kRoleJoinGameInMpOff        = 0x23;
    constexpr size_t kRoleJoinNetIsHostOff       = 0x2D;
    constexpr size_t kRoleJoinGameIsNetHostOff   = 0x33;

    static constexpr int16_t kPatCoopPlayerSlot[] = {
        0x49, 0x8B, 0x87, W, W, W, W,
        0x48, 0x8D, 0x14, 0x9D, 0x00, 0x00, 0x00, 0x00,
        0x44, 0x8B, 0x0C, 0x98,
        0x45, 0x3B, 0x8F, W, W, W, W,
        0x0F, 0x84, W, W, W, W,
        0x49, 0x8B, 0x87, W, W, W, W,
        0x80, 0x3C, 0x18, 0x00,
        0x0F, 0x84, W, W, W, W,
        0x41, 0x80, 0xBF, W, W, W, W, 0x00
    };
    constexpr size_t kCoopSlotLocalPlayerOff = 0x16;
    constexpr size_t kEmitGarmentsJneOff = 0x26;
    constexpr size_t kOutfitRef2JneOff = 0x09;
    static constexpr uint8_t kExpectedJneNear[2] = { 0x0F, 0x85 };
    static constexpr uint8_t kExpectedJleNear[2] = { 0x0F, 0x8E };
    static constexpr uint8_t kExpectedMovR9Rdi[3] = { 0x4C, 0x8B, 0x8F };
    static constexpr uint8_t kExpectedTestR9[3]   = { 0x4D, 0x85, 0xC9 };
    static constexpr uint8_t kExpectedXorR14d[3]  = { 0x45, 0x31, 0xF6 };
    static constexpr uint8_t kExpectedMovRcxRsi[3] = { 0x48, 0x8B, 0x8E };
    static constexpr uint8_t kExpectedTestRcx[3]   = { 0x48, 0x85, 0xC9 };

    size_t coopRoleOff = 0;
    size_t coopSlotOff = 0;
    std::string coopDiag;
    if (FindUniqueInRange(textBytes, textSize, 0, textSize, kPatCoopRoleJoin, "coop_role_join", coopRoleOff, &coopDiag) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatCoopPlayerSlot, "coop_player_slot", coopSlotOff, &coopDiag)) {
        uint32_t netLocalPlayerOff = 0;
        uint32_t localPlayerOff1 = 0;
        uint32_t localPlayerOff2 = 0;
        uint32_t inMultiplayerOff = 0;
        uint32_t netIsHostOff = 0;
        uint32_t isNetHostOff = 0;
        uintptr_t emitAltVA = 0;
        size_t emitAltOff = 0;
        uint32_t numAltOff1 = 0;

        bool coopOk =
            ReadU32LE(textBytes, textSize, coopRoleOff + kRoleJoinNetLocalPlayerOff, netLocalPlayerOff) &&
            ReadU32LE(textBytes, textSize, coopRoleOff + kRoleJoinGameLocalPlayerOff, localPlayerOff1) &&
            ReadU32LE(textBytes, textSize, coopRoleOff + kRoleJoinGameInMpOff, inMultiplayerOff) &&
            ReadU32LE(textBytes, textSize, coopRoleOff + kRoleJoinNetIsHostOff, netIsHostOff) &&
            ReadU32LE(textBytes, textSize, coopRoleOff + kRoleJoinGameIsNetHostOff, isNetHostOff) &&
            ReadU32LE(textBytes, textSize, coopSlotOff + kCoopSlotLocalPlayerOff, localPlayerOff2) &&
            MatchBytes(textBytes, textSize, emitGarmentsOff + kEmitGarmentsJneOff, kExpectedJneNear, sizeof(kExpectedJneNear)) &&
            DecodeRipRelative(textBytes, textSize, textVA, emitGarmentsOff + kEmitGarmentsJneOff, 2, 6, emitAltVA) &&
            VAInText(emitAltVA, textVA, textSize, emitAltOff) &&
            emitAltOff + 12 <= textSize &&
            textBytes[emitAltOff] == 0x7Eu &&
            MatchBytes(textBytes, textSize, emitAltOff + 2, kExpectedMovR9Rdi, sizeof(kExpectedMovR9Rdi)) &&
            ReadU32LE(textBytes, textSize, emitAltOff + 5, numAltOff1) &&
            MatchBytes(textBytes, textSize, emitAltOff + 9, kExpectedTestR9, sizeof(kExpectedTestR9));

        if (coopOk && hasOutfitRef2) {
            uintptr_t ref2AltVA = 0;
            size_t ref2AltOff = 0;
            uint32_t numAltOff2 = 0;
            coopOk =
                outfitRef2Off + kInlinedOutfitPatchBytes <= textSize &&
                VerifyInlinedOutfitOriginalBytes(textBytes + outfitRef2Off) &&
                MatchBytes(textBytes, textSize, outfitRef2Off + kOutfitRef2JneOff, kExpectedJneNear, sizeof(kExpectedJneNear)) &&
                DecodeRipRelative(textBytes, textSize, textVA, outfitRef2Off + kOutfitRef2JneOff, 2, 6, ref2AltVA) &&
                VAInText(ref2AltVA, textVA, textSize, ref2AltOff) &&
                ref2AltOff + 16 <= textSize &&
                MatchBytes(textBytes, textSize, ref2AltOff, kExpectedJleNear, sizeof(kExpectedJleNear)) &&
                MatchBytes(textBytes, textSize, ref2AltOff + 6, kExpectedMovRcxRsi, sizeof(kExpectedMovRcxRsi)) &&
                ReadU32LE(textBytes, textSize, ref2AltOff + 9, numAltOff2) &&
                MatchBytes(textBytes, textSize, ref2AltOff + 13, kExpectedTestRcx, sizeof(kExpectedTestRcx)) &&
                numAltOff2 == numAltOff1;
        }

        if (coopOk) {
            // Confirm emit_garments negative-slot jle target clears outfit index (`xor r14d, r14d`).
            const int8_t jleRel = static_cast<int8_t>(textBytes[emitAltOff + 1]);
            const intptr_t zeroSigned = static_cast<intptr_t>(emitAltOff) + 2 + static_cast<intptr_t>(jleRel);
            const bool zeroBranchOk =
                zeroSigned >= 0 &&
                MatchBytes(textBytes, textSize, static_cast<size_t>(zeroSigned),
                           kExpectedXorR14d, sizeof(kExpectedXorR14d));

            constexpr uint32_t kMaxSaneGameFieldOff = 0x00100000u;
            if (zeroBranchOk &&
                numAltOff1 != 0 &&
                localPlayerOff1 != 0 && localPlayerOff1 == localPlayerOff2 &&
                inMultiplayerOff != 0 && isNetHostOff != 0 &&
                netLocalPlayerOff != 0 && netIsHostOff != 0 &&
                localPlayerOff1 < kMaxSaneGameFieldOff &&
                inMultiplayerOff < kMaxSaneGameFieldOff &&
                isNetHostOff < kMaxSaneGameFieldOff &&
                numAltOff1 < kMaxSaneGameFieldOff &&
                netLocalPlayerOff < kMaxSaneGameFieldOff &&
                netIsHostOff < kMaxSaneGameFieldOff) {
                out.inlined_outfit_patch = hasOutfitRef2 ? (textVA + outfitRef2Off) : 0;
                out.game_local_player_id_off = localPlayerOff1;
                out.game_in_multiplayer_off = inMultiplayerOff;
                out.game_is_net_host_off = isNetHostOff;
                out.game_num_alt_outfits_off = numAltOff1;
                out.net_session_local_player_id_off = netLocalPlayerOff;
                out.net_session_is_host_off = netIsHostOff;
                out.coop_targets_resolved = true;
            }
        }
    }

    return true;
}

bool ResolveUiTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& inOut,
    std::string* diagOut
) {
    ClearUiTargets(inOut);
    if (!textBytes || textSize == 0) {
        SetDiag(diagOut, "empty .text buffer for UI targets");
        return false;
    }

    // 1. hud_overlay (RVA 0x1249a80): body anchor +0x52, prologue check allows BOTH original 16B
    //    AND 5-byte 0xE9 JMP trampoline installed by VERSION.dll (Mod Economy) with bytes [5..15] intact!
    static constexpr int16_t kPatHudOverlayBody[] = {
        0xC5, 0x78, 0x11, 0xAC, 0x24, 0x70, 0x03, 0x00, 0x00,
        0xC5, 0x78, 0x11, 0xB4, 0x24, 0x80, 0x03, 0x00, 0x00,
        0xC5, 0x78, 0x11, 0xBC, 0x24, 0x90, 0x03, 0x00, 0x00,
        0x48, 0x89, 0xCB
    };
    static constexpr uint8_t kExpectedHudOverlayPrologue[16] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53, 0x48, 0x81, 0xEC, 0xA8
    };
    constexpr size_t kHudOverlayBodyOffset = 0x52;

    // 2. show_toast (RVA 0x0c5d4c0)
    static constexpr int16_t kPatShowToast[] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53, 0x48, 0x81, 0xEC, 0xB8,
        0x00, 0x00, 0x00, 0x48, 0x89, 0xCE, 0x48, 0x8B,
        0x0A, 0x48, 0x89, 0xD0
    };

    // 3..19. Dear ImGui 1.92.9 internal functions (17)
    static constexpr int16_t kPatImguiBegin[] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53, 0x48, 0x81, 0xEC, 0xF8,
        0x01, 0x00, 0x00,
        0x0F, 0x11, 0xB4, 0x24, 0x50, 0x01, 0x00, 0x00,
        0x0F, 0x11, 0xBC, 0x24, 0x60, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0x84, 0x24, 0x70, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0x8C, 0x24, 0x80, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0x94, 0x24, 0x90, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0x9C, 0x24, 0xA0, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0xA4, 0x24, 0xB0, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0xAC, 0x24, 0xC0, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0xB4, 0x24, 0xD0, 0x01, 0x00, 0x00,
        0x44, 0x0F, 0x11, 0xBC, 0x24, 0xE0, 0x01, 0x00, 0x00,
        0x48, 0x8B, 0x35, W, W, W, W
    };

    static constexpr int16_t kPatImguiEnd[] = {
        0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x30,
        0x48, 0x8B, 0x1D, W, W, W, W,
        0x48, 0x63, 0xB3, 0xF0, 0x15, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiButton[] = {
        0x41, 0x57, 0x41, 0x56, 0x57, 0x56, 0x53,
        0x48, 0x81, 0xEC, 0x90, 0x00, 0x00, 0x00,
        0x48, 0x8B, 0x05, W, W, W, W,
        0x45, 0x31, 0xD2, 0x48, 0x8B, 0x18,
        0x4C, 0x8B, 0x8B, 0x20, 0x16, 0x00, 0x00,
        0x48, 0x89, 0xCE,
        0x41, 0xC6, 0x81, 0x0B, 0x01, 0x00, 0x00, 0x01
    };

    static constexpr int16_t kPatImguiSameLine[] = {
        0x48, 0x8B, 0x15, W, W, W, W,
        0x48, 0x8B, 0x82, 0x20, 0x16, 0x00, 0x00,
        0x80, 0xB8, 0x0E, 0x01, 0x00, 0x00, 0x00,
        0x0F, 0x85, W, W, W, W,
        0x66, 0x0F, 0xEF, 0xD2,
        0xF3, 0x0F, 0x10, 0x98, 0x64, 0x01, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiTextColored[] = {
        0x56, 0x53, 0x48, 0x83, 0xEC, 0x48,
        0x48, 0x89, 0xD3, 0x48, 0x8D, 0x74, 0x24, 0x70,
        0x48, 0x89, 0xCA
    };

    static constexpr int16_t kPatImguiPushStyleColorU32[] = {
        0x41, 0x56, 0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x58,
        0x4C, 0x8B, 0x0D, W, W, W, W,
        0x48, 0x63, 0xD9
    };

    static constexpr int16_t kPatImguiPopStyleColor[] = {
        0x48, 0x83, 0xEC, 0x38,
        0x4C, 0x8B, 0x05, W, W, W, W,
        0x45, 0x8B, 0x90, 0x10, 0x21, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiSetNextWindowPos[] = {
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x8B, 0x09,
        0x83, 0x88, 0x58, 0x20, 0x00, 0x00, 0x01
    };

    static constexpr int16_t kPatImguiSetNextWindowSize[] = {
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x8B, 0x09,
        0x83, 0x88, 0x58, 0x20, 0x00, 0x00, 0x02,
        0x48, 0x89, 0x88, 0x7C, 0x20, 0x00, 0x00,
        0xB9, 0x01, 0x00, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiBeginChild[] = {
        0x41, 0x54, 0x55, 0x57, 0x56, 0x53,
        0x48, 0x83, 0xEC, 0x40,
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x8B, 0xB0, 0x20, 0x16, 0x00, 0x00,
        0x48, 0x8B, 0x86, 0x50, 0x01, 0x00, 0x00,
        0xC6, 0x86, 0x0B, 0x01, 0x00, 0x00, 0x01,
        0x48, 0x89, 0xD7,
        0x48, 0x63, 0x96, 0x48, 0x01, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiEndChild[] = {
        0x57, 0x56, 0x53,
        0x48, 0x81, 0xEC, 0xA0, 0x00, 0x00, 0x00,
        0x0F, 0x11, 0x74, 0x24, 0x60,
        0x0F, 0x11, 0x7C, 0x24, 0x70,
        0x44, 0x0F, 0x11, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiIsItemHovered[] = {
        0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x20,
        0x48, 0x8B, 0x35, W, W, W, W,
        0x48, 0x8B, 0xBE, 0x20, 0x16, 0x00, 0x00
    };

    static constexpr int16_t kPatImguiSetTooltip[] = {
        0x56, 0x53, 0x48, 0x83, 0xEC, 0x38,
        0x48, 0x89, 0x54, 0x24, 0x58,
        0x48, 0x89, 0xCB,
        0x48, 0x8D, 0x74, 0x24, 0x58
    };

    // imgui_push_id_str (RVA 0x1739df0): body anchor +0x07, prologue check allows BOTH original 7B
    // AND 5-byte 0xE9 JMP trampoline installed by VERSION.dll (Mod Economy) with bytes [5..6] intact!
    static constexpr int16_t kPatImguiPushIdStrBody[] = {
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x8B, 0x98, 0x20, 0x16, 0x00, 0x00,
        0x48, 0x63, 0x93, 0x48, 0x01, 0x00, 0x00,
        0x48, 0x8B, 0x83, 0x50, 0x01, 0x00, 0x00,
        0x44, 0x8B, 0x44, 0x90, 0xFC,
        0x48, 0x89, 0xD6,
        0x31, 0xD2,
        0x48, 0x89, 0xCF,
        0xE8, W, W, W, W,
        0x41, 0x89, 0xC2
    };
    static constexpr uint8_t kExpectedImguiPushIdStrPrologue[7] = {
        0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x30
    };
    constexpr size_t kImguiPushIdStrBodyOffset = 0x07;

    static constexpr int16_t kPatImguiPopId[] = {
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x8B, 0x90, 0x20, 0x16, 0x00, 0x00,
        0x8B, 0x82, 0x48, 0x01, 0x00, 0x00,
        0x83, 0xF8, 0x01, 0x7E, 0x0F
    };

    static constexpr int16_t kPatImguiGetIo[] = {
        0x48, 0x8B, 0x05, W, W, W, W,
        0x48, 0x83, 0xC0, 0x30, 0xC3,
        0x0F, 0x1F, 0x40, 0x00
    };

    static constexpr int16_t kPatImguiCalcTextSize[] = {
        0x48, 0x83, 0xEC, 0x48,
        0x4C, 0x8B, 0x0D, W, W, W, W,
        0x45, 0x84, 0xC0, 0x74, 0x43,
        0x48, 0x85, 0xD2,
        0x0F, 0x84, 0xB7, 0x00, 0x00
    };

    size_t hudOverlayBodyOff = 0;
    size_t showToastOff = 0;
    size_t imguiBeginOff = 0;
    size_t imguiEndOff = 0;
    size_t imguiButtonOff = 0;
    size_t imguiSameLineOff = 0;
    size_t imguiTextColoredOff = 0;
    size_t imguiPushStyleColorU32Off = 0;
    size_t imguiPopStyleColorOff = 0;
    size_t imguiSetNextWindowPosOff = 0;
    size_t imguiSetNextWindowSizeOff = 0;
    size_t imguiBeginChildOff = 0;
    size_t imguiEndChildOff = 0;
    size_t imguiIsItemHoveredOff = 0;
    size_t imguiSetTooltipOff = 0;
    size_t imguiPushIdStrBodyOff = 0;
    size_t imguiPopIdOff = 0;
    size_t imguiGetIoOff = 0;
    size_t imguiCalcTextSizeOff = 0;

    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatHudOverlayBody, "hud_overlay.body", hudOverlayBodyOff, diagOut)) {
        return false;
    }
    if (hudOverlayBodyOff < kHudOverlayBodyOffset) {
        SetDiag(diagOut, "hud_overlay.body offset too close to .text start");
        return false;
    }

    const size_t hudPrologueOff = hudOverlayBodyOff - kHudOverlayBodyOffset;
    const bool exactPrologue = MatchBytes(
        textBytes, textSize, hudPrologueOff,
        kExpectedHudOverlayPrologue, sizeof(kExpectedHudOverlayPrologue)
    );
    const bool hookedPrologue =
        !exactPrologue &&
        hudPrologueOff + sizeof(kExpectedHudOverlayPrologue) <= textSize &&
        textBytes[hudPrologueOff] == 0xE9u &&
        MatchBytes(
            textBytes, textSize, hudPrologueOff + 5,
            kExpectedHudOverlayPrologue + 5, sizeof(kExpectedHudOverlayPrologue) - 5
        );

    if (!exactPrologue && !hookedPrologue) {
        SetDiag(diagOut, "hud_overlay prologue mismatch (neither original 16B nor 0xE9 trampoline + [5..15])");
        return false;
    }

    const bool uiOk =
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatShowToast, "show_toast", showToastOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiBegin, "imgui_begin", imguiBeginOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiEnd, "imgui_end", imguiEndOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiButton, "imgui_button", imguiButtonOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiSameLine, "imgui_same_line", imguiSameLineOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiTextColored, "imgui_text_colored", imguiTextColoredOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiPushStyleColorU32, "imgui_push_style_color_u32", imguiPushStyleColorU32Off, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiPopStyleColor, "imgui_pop_style_color", imguiPopStyleColorOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiSetNextWindowPos, "imgui_set_next_window_pos", imguiSetNextWindowPosOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiSetNextWindowSize, "imgui_set_next_window_size", imguiSetNextWindowSizeOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiBeginChild, "imgui_begin_child", imguiBeginChildOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiEndChild, "imgui_end_child", imguiEndChildOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiIsItemHovered, "imgui_is_item_hovered", imguiIsItemHoveredOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiSetTooltip, "imgui_set_tooltip", imguiSetTooltipOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiPushIdStrBody, "imgui_push_id_str.body", imguiPushIdStrBodyOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiPopId, "imgui_pop_id", imguiPopIdOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiGetIo, "imgui_get_io", imguiGetIoOff, diagOut) &&
        FindUniqueInRange(textBytes, textSize, 0, textSize, kPatImguiCalcTextSize, "imgui_calc_text_size", imguiCalcTextSizeOff, diagOut);

    if (!uiOk) {
        ClearUiTargets(inOut);
        return false;
    }

    if (imguiPushIdStrBodyOff < kImguiPushIdStrBodyOffset) {
        SetDiag(diagOut, "imgui_push_id_str.body offset too close to .text start");
        ClearUiTargets(inOut);
        return false;
    }

    const size_t pushIdPrologueOff = imguiPushIdStrBodyOff - kImguiPushIdStrBodyOffset;
    const bool exactPushIdPrologue = MatchBytes(
        textBytes, textSize, pushIdPrologueOff,
        kExpectedImguiPushIdStrPrologue, sizeof(kExpectedImguiPushIdStrPrologue)
    );
    const bool hookedPushIdPrologue =
        !exactPushIdPrologue &&
        pushIdPrologueOff + sizeof(kExpectedImguiPushIdStrPrologue) <= textSize &&
        textBytes[pushIdPrologueOff] == 0xE9u &&
        MatchBytes(
            textBytes, textSize, pushIdPrologueOff + 5,
            kExpectedImguiPushIdStrPrologue + 5, sizeof(kExpectedImguiPushIdStrPrologue) - 5
        );

    if (!exactPushIdPrologue && !hookedPushIdPrologue) {
        SetDiag(diagOut, "imgui_push_id_str prologue mismatch (neither original 7B nor 0xE9 trampoline + [5..6])");
        ClearUiTargets(inOut);
        return false;
    }

    inOut.hud_overlay = textVA + hudPrologueOff;
    inOut.hud_overlay_already_hooked = hookedPrologue;
    inOut.show_toast = textVA + showToastOff;

    inOut.imgui_begin = textVA + imguiBeginOff;
    inOut.imgui_end = textVA + imguiEndOff;
    inOut.imgui_button = textVA + imguiButtonOff;
    inOut.imgui_same_line = textVA + imguiSameLineOff;
    inOut.imgui_text_colored = textVA + imguiTextColoredOff;
    inOut.imgui_push_style_color_u32 = textVA + imguiPushStyleColorU32Off;
    inOut.imgui_pop_style_color = textVA + imguiPopStyleColorOff;
    inOut.imgui_set_next_window_pos = textVA + imguiSetNextWindowPosOff;
    inOut.imgui_set_next_window_size = textVA + imguiSetNextWindowSizeOff;
    inOut.imgui_begin_child = textVA + imguiBeginChildOff;
    inOut.imgui_end_child = textVA + imguiEndChildOff;
    inOut.imgui_is_item_hovered = textVA + imguiIsItemHoveredOff;
    inOut.imgui_set_tooltip = textVA + imguiSetTooltipOff;
    inOut.imgui_push_id_str = textVA + pushIdPrologueOff;
    inOut.imgui_push_id_str_already_hooked = hookedPushIdPrologue;
    inOut.imgui_pop_id = textVA + imguiPopIdOff;
    inOut.imgui_get_io = textVA + imguiGetIoOff;
    inOut.imgui_calc_text_size = textVA + imguiCalcTextSizeOff;
    inOut.ui_targets_resolved = true;
    return true;
}

bool ResolveNetSyncTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& inOut,
    std::string* diagOut
) {
    ClearNetSyncTargets(inOut);
    if (!textBytes || textSize == 0) {
        SetDiag(diagOut, "empty .text buffer for net sync targets");
        return false;
    }

    // 1. handle_net_message (RVA 0x0b67640): __chkstk frame 0x1398, body anchor at +0x73, 17B prologue accepts 0xE9
    static constexpr int16_t kPatHandleNetMessageBody[] = {
        0x49, 0x89, 0xCD, 0x49, 0x89, 0xD4, 0x4C, 0x89,
        0xC3, 0x4C, 0x89, 0xCD, 0x48, 0x8D, 0x84, 0x24,
        0xDF, 0x12, 0x00, 0x00, 0x48, 0x83, 0xE0, 0xE0,
        0x49, 0x89, 0xC7, 0x49, 0x83, 0x79, 0x08, 0x00
    };
    static constexpr uint8_t kExpectedHandleNetMessagePrologue[17] = {
        0x41, 0x57, 0xB8, 0x98, 0x13, 0x00, 0x00,
        0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53
    };
    constexpr size_t kHandleNetMessageBodyOff = 0x73;

    // 2. net_session_dtor (RVA 0x0b620c0): body anchor at +0x10, 16B prologue accepts 0xE9
    static constexpr int16_t kPatNetSessionDtorBody[] = {
        0x48, 0x89, 0xCD,
        0x48, 0x8D, 0x0D, W, W, W, W,
        0xE8, W, W, W, W,
        0x48, 0x8B, 0x3D
    };
    static constexpr uint8_t kExpectedNetSessionDtorPrologue[16] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x38
    };
    constexpr size_t kNetSessionDtorBodyOff = 0x10;

    // 3. net_session_leave (RVA 0x0b3a4e0): body anchor at +0x10, 16B prologue accepts 0xE9
    static constexpr int16_t kPatNetSessionLeaveBody[] = {
        0xC5, 0xF8, 0x11, 0x74, 0x24, 0x50,
        0x48, 0x8D, 0x3D, W, W, W, W,
        0x4C, 0x8D, 0x25, W, W, W, W,
        0x48, 0x89, 0xCE,
        0xC5, 0xF9, 0x10, 0xF1,
        0xE8
    };
    static constexpr uint8_t kExpectedNetSessionLeavePrologue[16] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53, 0x48, 0x83, 0xEC, 0x68
    };
    constexpr size_t kNetSessionLeaveBodyOff = 0x10;

    // 4. net_peer_drop (RVA 0x0b60680): body anchor at +0x13, 19B prologue accepts 0xE9
    //    Also decodes NetSession->peers.data offset (0x1460) from `48 8B 81 <u32>` at body+0x10!
    static constexpr int16_t kPatNetPeerDropBody[] = {
        0xC5, 0xF8, 0x11, 0xB4, 0x24, 0xA0, 0x01, 0x00, 0x00,
        0x48, 0x8D, 0x3D, W, W, W, W,
        0x48, 0x8B, 0x81, W, W, W, W,
        0x4E, 0x8B, 0x24, 0xC0,
        0x49, 0x89, 0xCD,
        0x49, 0x8B, 0x0C, 0x24
    };
    static constexpr uint8_t kExpectedNetPeerDropPrologue[19] = {
        0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54,
        0x55, 0x57, 0x56, 0x53,
        0x48, 0x81, 0xEC, 0xB8, 0x01, 0x00, 0x00
    };
    constexpr size_t kNetPeerDropBodyOff = 0x13;
    constexpr size_t kNetPeerDropPeersDispInBody = 0x13; // 9 + 7 + 3 = 19 = 0x13

    size_t hnmBodyOff = 0;
    size_t dtorBodyOff = 0;
    size_t leaveBodyOff = 0;
    size_t dropBodyOff = 0;

    if (!FindUniqueInRange(textBytes, textSize, 0, textSize, kPatHandleNetMessageBody, "handle_net_message.body", hnmBodyOff, diagOut) ||
        !FindUniqueInRange(textBytes, textSize, 0, textSize, kPatNetSessionDtorBody, "net_session_dtor.body", dtorBodyOff, diagOut) ||
        !FindUniqueInRange(textBytes, textSize, 0, textSize, kPatNetSessionLeaveBody, "net_session_leave.body", leaveBodyOff, diagOut) ||
        !FindUniqueInRange(textBytes, textSize, 0, textSize, kPatNetPeerDropBody, "net_peer_drop.body", dropBodyOff, diagOut)) {
        return false;
    }

    if (hnmBodyOff < kHandleNetMessageBodyOff ||
        dtorBodyOff < kNetSessionDtorBodyOff ||
        leaveBodyOff < kNetSessionLeaveBodyOff ||
        dropBodyOff < kNetPeerDropBodyOff) {
        SetDiag(diagOut, "net sync body anchor too close to .text start");
        return false;
    }

    const size_t hnmPrologueOff = hnmBodyOff - kHandleNetMessageBodyOff;
    const size_t dtorPrologueOff = dtorBodyOff - kNetSessionDtorBodyOff;
    const size_t leavePrologueOff = leaveBodyOff - kNetSessionLeaveBodyOff;
    const size_t dropPrologueOff = dropBodyOff - kNetPeerDropBodyOff;

    bool hnmHooked = false;
    bool dtorHooked = false;
    bool leaveHooked = false;
    bool dropHooked = false;

    if (!MatchPrologueOrE9(textBytes, textSize, hnmPrologueOff, kExpectedHandleNetMessagePrologue, sizeof(kExpectedHandleNetMessagePrologue), hnmHooked)) {
        SetDiag(diagOut, "handle_net_message prologue mismatch");
        return false;
    }
    if (!MatchPrologueOrE9(textBytes, textSize, dtorPrologueOff, kExpectedNetSessionDtorPrologue, sizeof(kExpectedNetSessionDtorPrologue), dtorHooked)) {
        SetDiag(diagOut, "net_session_dtor prologue mismatch");
        return false;
    }
    if (!MatchPrologueOrE9(textBytes, textSize, leavePrologueOff, kExpectedNetSessionLeavePrologue, sizeof(kExpectedNetSessionLeavePrologue), leaveHooked)) {
        SetDiag(diagOut, "net_session_leave prologue mismatch");
        return false;
    }
    if (!MatchPrologueOrE9(textBytes, textSize, dropPrologueOff, kExpectedNetPeerDropPrologue, sizeof(kExpectedNetPeerDropPrologue), dropHooked)) {
        SetDiag(diagOut, "net_peer_drop prologue mismatch");
        return false;
    }

    uint32_t peersDataOff = 0;
    if (!ReadU32LE(textBytes, textSize, dropBodyOff + kNetPeerDropPeersDispInBody, peersDataOff) ||
        peersDataOff == 0 || peersDataOff >= 0x00100000u) {
        SetDiag(diagOut, "net_peer_drop: failed to decode NetSession->peers.data offset");
        return false;
    }

    inOut.handle_net_message = textVA + hnmPrologueOff;
    inOut.handle_net_message_already_hooked = hnmHooked;
    inOut.net_session_dtor = textVA + dtorPrologueOff;
    inOut.net_session_dtor_already_hooked = dtorHooked;
    inOut.net_session_leave = textVA + leavePrologueOff;
    inOut.net_session_leave_already_hooked = leaveHooked;
    inOut.net_peer_drop = textVA + dropPrologueOff;
    inOut.net_peer_drop_already_hooked = dropHooked;
    inOut.net_session_peers_data_off = peersDataOff;
    inOut.net_sync_targets_resolved = true;
    return true;
}

bool ResolveTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& out,
    std::string* diagOut
) {
    if (!ResolveCoreTargetsFromText(textBytes, textSize, textVA, out, diagOut)) {
        return false;
    }
    std::string uiDiag;
    (void)ResolveUiTargetsFromText(textBytes, textSize, textVA, out, &uiDiag);
    std::string netDiag;
    (void)ResolveNetSyncTargetsFromText(textBytes, textSize, textVA, out, &netDiag);
    return true;
}

bool ResolveCoreTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& out,
    std::string* diagOut
) {
    out = ResolvedTargets{};
    if (diagOut) {
        diagOut->clear();
    }

    TextSectionView view{};
    if (!LocateTextSection(moduleBase, view, diagOut)) {
        return false;
    }

    if (!ResolveCoreTargetsFromText(view.bytes, view.size, view.va, out, diagOut)) {
        return false;
    }

    if (out.g_local_outfit < moduleBase || (out.g_local_outfit - moduleBase) >= view.size_of_image) {
        const uintptr_t badVa = out.g_local_outfit;
        out = ResolvedTargets{};
        SetDiagFmt(diagOut, "g_local_outfit VA 0x%llx outside image [0x%llx, 0x%llx)",
                   static_cast<unsigned long long>(badVa),
                   static_cast<unsigned long long>(moduleBase),
                   static_cast<unsigned long long>(moduleBase + view.size_of_image));
        return false;
    }

    if (out.coop_targets_resolved && out.inlined_outfit_patch != 0) {
        const bool patchInText =
            out.inlined_outfit_patch >= view.va &&
            (out.inlined_outfit_patch - view.va) <= view.size &&
            kInlinedOutfitPatchBytes <= view.size - (out.inlined_outfit_patch - view.va);
        if (!patchInText) {
            ClearCoopTargets(out);
        }
    }

    return true;
}

bool ResolveUiTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& inOut,
    std::string* diagOut
) {
    ClearUiTargets(inOut);
    if (diagOut) {
        diagOut->clear();
    }

    TextSectionView view{};
    if (!LocateTextSection(moduleBase, view, diagOut)) {
        return false;
    }

    return ResolveUiTargetsFromText(view.bytes, view.size, view.va, inOut, diagOut);
}

bool ResolveNetSyncTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& inOut,
    std::string* diagOut
) {
    ClearNetSyncTargets(inOut);
    if (diagOut) {
        diagOut->clear();
    }

    TextSectionView view{};
    if (!LocateTextSection(moduleBase, view, diagOut)) {
        return false;
    }

    return ResolveNetSyncTargetsFromText(view.bytes, view.size, view.va, inOut, diagOut);
}

bool ResolveTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& out,
    std::string* diagOut
) {
    if (!ResolveCoreTargetsFromModule(moduleBase, out, diagOut)) {
        return false;
    }
    std::string uiDiag;
    (void)ResolveUiTargetsFromModule(moduleBase, out, &uiDiag);
    std::string netDiag;
    (void)ResolveNetSyncTargetsFromModule(moduleBase, out, &netDiag);
    return true;
}

} // namespace dtcs
