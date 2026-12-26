#pragma once
#include <cstddef>
#include <cstdint>
#include <string>

namespace dtcs {

struct ResolvedTargets {
    // Core required targets (7)
    uintptr_t read_asset = 0;           // RVA 0x1358d90
    uintptr_t asset_exists = 0;         // RVA 0x1355f00
    uintptr_t emit_garments = 0;        // RVA 0x0ddf660
    uintptr_t g_local_outfit = 0;       // RVA 0x1fe0678 (int32_t, cross-checked via 0x0e036c4)
    uintptr_t game_operator_new = 0;    // RVA 0x1c974d0
    uintptr_t std_string_dtor = 0;      // RVA 0x1c4e810
    uintptr_t game_operator_delete = 0; // RVA 0x1c97450
    bool core_targets_resolved = false;

    // Co-op avatar targets (dynamic AOB + RIP-relative decoding, zero hardcoded offsets)
    uintptr_t inlined_outfit_patch = 0;            // RVA 0x0e036b5 (35-byte inlined seated-walker outfit selection)
    uint32_t  game_local_player_id_off = 0;        // Game + 0x11b34 (int32_t local_player_id: 0=host/solo, >=1=guest)
    uint32_t  game_in_multiplayer_off = 0;         // Game + 0x121e0 (uint8_t in_multiplayer: 0=solo/menu, 1=co-op)
    uint32_t  game_is_net_host_off = 0;            // Game + 0x11a60 (uint8_t is_net_host: 1=host, 0=guest)
    uint32_t  game_num_alt_outfits_off = 0;        // Game + 0x11418 (uint64_t num_alt_outfits from avatar.toml)
    uint32_t  net_session_local_player_id_off = 0; // NetSession + 0x00a8 (int32_t local_player_id)
    uint32_t  net_session_is_host_off = 0;         // NetSession + 0x1bbc (uint8_t is_host)
    bool      coop_targets_resolved = false;

    // Optional Co-op Network Skin Sync targets (4 hooks; independent graceful degradation;
    // all 4 tolerate 5-byte 0xE9 trampolines installed by VERSION.dll / Mod Economy)
    uintptr_t handle_net_message = 0;              // RVA 0x0bca8f0
    bool      handle_net_message_already_hooked = false;
    uintptr_t net_session_dtor = 0;                // RVA 0x0baad50
    bool      net_session_dtor_already_hooked = false;
    uintptr_t net_session_leave = 0;               // RVA 0x0b96140
    bool      net_session_leave_already_hooked = false;
    uintptr_t net_peer_drop = 0;                   // RVA 0x0bc3de0
    bool      net_peer_drop_already_hooked = false;
    uint32_t  net_session_peers_data_off = 0;      // NetSession + 0x1460 (void** peers data; +8 = peers count)
    bool      net_sync_targets_resolved = false;

    // Optional UI targets (19; independent graceful degradation so skins still work via config.toml)
    uintptr_t hud_overlay = 0;                // RVA 0x1323dc0 (accepts original or 0xE9 VERSION.dll hook)
    bool hud_overlay_already_hooked = false;
    uintptr_t show_toast = 0;                 // RVA 0x0cc3270

    // Dear ImGui 1.92.9 internal functions (17)
    uintptr_t imgui_begin = 0;                // RVA 0x181a1d0
    uintptr_t imgui_end = 0;                  // RVA 0x1826af0
    uintptr_t imgui_button = 0;               // RVA 0x1884f30
    uintptr_t imgui_same_line = 0;            // RVA 0x17f8780
    uintptr_t imgui_text_colored = 0;         // RVA 0x1882790
    uintptr_t imgui_push_style_color_u32 = 0; // RVA 0x17e66a0
    uintptr_t imgui_pop_style_color = 0;      // RVA 0x18205a0
    uintptr_t imgui_set_next_window_pos = 0;  // RVA 0x17f3210
    uintptr_t imgui_set_next_window_size = 0; // RVA 0x17f3250
    uintptr_t imgui_begin_child = 0;          // RVA 0x1829d10
    uintptr_t imgui_end_child = 0;            // RVA 0x1826f80
    uintptr_t imgui_is_item_hovered = 0;      // RVA 0x1822de0
    uintptr_t imgui_set_tooltip = 0;          // RVA 0x182a010
    uintptr_t imgui_push_id_str = 0;          // RVA 0x18145b0 (accepts original or 0xE9 VERSION.dll hook)
    bool imgui_push_id_str_already_hooked = false;
    uintptr_t imgui_pop_id = 0;               // RVA 0x1823a70
    uintptr_t imgui_get_io = 0;               // RVA 0x17ef7a0
    uintptr_t imgui_calc_text_size = 0;       // RVA 0x17efd40
    bool ui_targets_resolved = false;
};

// Resolve only the 7 core targets from raw .text bytes.
bool ResolveCoreTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& out,
    std::string* diagOut = nullptr
);

// Resolve the 19 optional UI targets (hud_overlay + show_toast + 17 ImGui 1.92.9 functions)
// into `inOut` without modifying already-resolved core/net fields.
bool ResolveUiTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& inOut,
    std::string* diagOut = nullptr
);

// Resolve the 4 optional co-op network skin sync targets (handle_net_message, net_session_dtor,
// net_session_leave, net_peer_drop; all 4 accept 0xE9 trampolines from VERSION.dll) into `inOut`.
bool ResolveNetSyncTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& inOut,
    std::string* diagOut = nullptr
);

// Resolve core (required), optional UI, and optional co-op net sync targets from raw .text bytes.
bool ResolveTargetsFromText(
    const uint8_t* textBytes,
    size_t textSize,
    uintptr_t textVA,
    ResolvedTargets& out,
    std::string* diagOut = nullptr
);

// Inspect PE64 headers at moduleBase, locate .text, validate g_local_outfit inside SizeOfImage,
// and resolve only the 7 core + co-op avatar targets (fast synchronous startup path).
bool ResolveCoreTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& out,
    std::string* diagOut = nullptr
);

// Inspect PE64 headers at moduleBase and resolve optional UI targets into `inOut`.
bool ResolveUiTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& inOut,
    std::string* diagOut = nullptr
);

// Inspect PE64 headers at moduleBase and resolve optional co-op net sync targets into `inOut`.
bool ResolveNetSyncTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& inOut,
    std::string* diagOut = nullptr
);

// Inspect PE64 headers at moduleBase and resolve all targets (core + optional UI).
bool ResolveTargetsFromModule(
    uintptr_t moduleBase,
    ResolvedTargets& out,
    std::string* diagOut = nullptr
);

} // namespace dtcs
