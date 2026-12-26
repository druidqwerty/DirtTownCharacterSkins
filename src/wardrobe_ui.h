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

struct WardrobeNavInput {
    bool prev_skin = false; // Up / PageUp edge
    bool next_skin = false; // Down / PageDown edge
    bool prev_cat  = false; // Left edge
    bool next_cat  = false; // Right edge
    bool random    = false; // R edge
};

struct WardrobeContext {
    ImGuiApi imgui{};
    const SkinsCatalog* catalog = nullptr;
    Config* config = nullptr;
    int active_outfit_index = 0;
    int total_outfits = kVanillaOutfitCount;
    bool avatar_injected = false;
    bool use_ru = false;
    WardrobeNavInput nav{};

    void (*on_select_outfit)(void* user, int newIndex, bool showToast) = nullptr;
    void (*on_config_changed)(void* user) = nullptr;
    void* user = nullptr;
};

void TogglePanel();
void SetPanelOpen(bool open);
bool IsPanelOpen();

// Returns localized display name for any outfit index (0..3 vanilla, 4.. custom).
std::string GetOutfitDisplayName(int outfitIndex, const SkinsCatalog* catalog, bool useRu);

// Renders the Wardrobe panel when open (zero ImGui work when closed).
void RenderWardrobeOverlay(const WardrobeContext& ctx);

} // namespace dtcs::ui
