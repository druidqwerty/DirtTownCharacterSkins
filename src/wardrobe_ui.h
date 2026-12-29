#pragma once
#include "config.h"
#include "skins_catalog.h"

#include <cstdint>
#include <type_traits>

namespace dtcs::ui {

// Strictly trivial POD structs matching Dear ImGui 1.92.9 MinGW x64 ABI (RAX return for Vec2).
struct PodVec2 {
    float x;
    float y;
};
static_assert(sizeof(PodVec2) == 8, "PodVec2 must be 8 bytes");
static_assert(std::is_trivially_copyable_v<PodVec2>, "PodVec2 must be trivially copyable for RAX return");
static_assert(std::is_aggregate_v<PodVec2>, "PodVec2 must be trivial aggregate with zero constructors");

struct PodVec4 {
    float x;
    float y;
    float z;
    float w;
};
static_assert(sizeof(PodVec4) == 16, "PodVec4 must be 16 bytes");
static_assert(std::is_trivially_copyable_v<PodVec4>, "PodVec4 must be trivially copyable");
static_assert(std::is_aggregate_v<PodVec4>, "PodVec4 must be trivial aggregate with zero constructors");

struct ImGuiApi {
    bool    (__fastcall* begin)(const char* name, bool* pOpen, int flags) = nullptr;
    void    (__fastcall* end)() = nullptr;
    bool    (__fastcall* button)(const char* label, const PodVec2* sizeArg) = nullptr;
    void    (__fastcall* same_line)(float offsetFromStartX, float spacing) = nullptr;
    void    (__cdecl*    text_colored)(const PodVec4* col, const char* fmt, ...) = nullptr;
    void    (__fastcall* push_style_color_u32)(int idx, uint32_t col) = nullptr;
    void    (__fastcall* pop_style_color)(int count) = nullptr;
    void    (__fastcall* set_next_window_pos)(const PodVec2* pos, int cond, const PodVec2* pivot) = nullptr;
    void    (__fastcall* set_next_window_size)(const PodVec2* size, int cond) = nullptr;
    bool    (__fastcall* begin_child)(const char* strId, const PodVec2* size, int childFlags, int windowFlags) = nullptr;
    void    (__fastcall* end_child)() = nullptr;
    bool    (__fastcall* is_item_hovered)(int flags) = nullptr;
    void    (__cdecl*    set_tooltip)(const char* fmt, ...) = nullptr;
    void    (__fastcall* push_id_str)(const char* strId) = nullptr;
    void    (__fastcall* pop_id)() = nullptr;
    void*   (__fastcall* get_io)() = nullptr;
    PodVec2 (__fastcall* calc_text_size)(const char* text, const char* textEnd, bool hideAfterDoubleHash, float wrapWidth) = nullptr;
};

// Seed held keys on focus acquisition and hotkey changes instead of firing them.
struct ToggleState {
    int previousVk = 0;
    bool wasDown = false;
    bool Update(bool focused, int vk, bool down) {
        const bool edge = focused && previousVk == vk && down && !wasDown;
        previousVk = focused ? vk : 0;
        wasDown = focused && down;
        return edge;
    }
};

// Only request capture. Never release another overlay's flags or change MouseDrawCursor.
inline void RequestWardrobeCapture(uint8_t* io, bool open, bool wasOpen, int& suppressFrames) {
    if (open) suppressFrames = 0;
    if (open || wasOpen) io[0xC8] = 1; // WantCaptureMouse
    if (open || suppressFrames > 0) io[0xCA] = 1; // WantTextInput
    if (suppressFrames > 0) --suppressFrames;
}

struct WardrobeNavInput {
    bool prev_skin = false; // Up / PageUp edge
    bool next_skin = false; // Down / PageDown edge
    bool prev_cat  = false; // Left edge
    bool next_cat  = false; // Right edge
    bool random    = false; // R edge
    bool favorite  = false; // F: toggle the displayed look in Favorites
    bool try_on    = false; // P: start or discard a private fitting
    bool apply     = false; // Enter: equip the private preview
};

struct WardrobeContext {
    ImGuiApi imgui{};
    const SkinsCatalog* catalog = nullptr;
    Config* config = nullptr;
    int active_outfit_index = 0;
    int total_outfits = kVanillaOutfitCount;
    bool avatar_injected = false;
    bool use_ru = false;
    bool save_failed = false;
    WardrobeNavInput nav{};

    void (*on_select_outfit)(void* user, int newIndex, bool showToast) = nullptr;
    void (*on_config_changed)(void* user) = nullptr;
    void* user = nullptr;
};

struct WardrobeLayoutInput {
    PodVec2 disp_size{ 1920.0f, 1080.0f };
    float font_h = 15.0f;
    float max_row_w = 430.0f;
    float settings_row_w = 400.0f;
    bool has_config = true;
    bool has_warning = false;
    size_t extra_category_rows = 0;
    bool fitting = false;
};

struct WardrobeLayoutMetrics {
    float font_h = 15.0f;
    float scale = 1.0f;
    float frame_pad_x = 9.3f;
    float frame_pad_y = 4.8f;
    float btn_h = 24.6f;
    float item_sp_y = 6.3f;
    float sp_small = 4.0f;
    float sp_med = 8.0f;
    float sp_wide = 14.0f;
    float row_h = 30.9f;
    float text_row_h = 21.3f;
    float win_pad_x = 8.25f;
    float win_pad_y = 8.25f;
    float scrollbar_w = 16.0f;

    float margin_x = 24.0f;
    float top_y = 64.0f;
    float panel_w = 500.0f;
    float panel_h = 620.0f;
    bool settings_wrap = false;
    float bottom_reserve_h = 120.0f;
    float list_child_y = -120.0f; // negative = dynamic fill; positive = guaranteed min height on cramped viewports
};

WardrobeLayoutMetrics ComputeWardrobeLayout(const WardrobeLayoutInput& in);

void TogglePanel();
void SetPanelOpen(bool open);
bool IsPanelOpen();
void ResetUiState();

// Render-only: co-op announcements, snapshots and configuration always use the equipped index.
int DisplayedOutfitIndex(int equippedIndex);
bool IsTryingOn();

// Returns localized display name for any outfit index (0..3 vanilla, 4.. custom).
std::string GetOutfitDisplayName(int outfitIndex, const SkinsCatalog* catalog, bool useRu);

// Renders the Wardrobe panel when open (zero ImGui work when closed).
void RenderWardrobeOverlay(const WardrobeContext& ctx);

} // namespace dtcs::ui
