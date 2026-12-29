// Headless interaction test against the same upstream ImGui release as Dirt Town.
// No game, renderer, window, OS input injection or desktop access required.
#include "wardrobe_ui.h"
#include "imgui.h"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace dtcs::ui;
static_assert(IMGUI_VERSION_NUM == 19290, "Use v1.92.9-docking");
static_assert(offsetof(ImGuiIO, DisplaySize) == 8);
static_assert(offsetof(ImGuiIO, WantCaptureMouse) == 0xC8);
static_assert(offsetof(ImGuiIO, WantTextInput) == 0xCA);
static_assert(offsetof(ImGuiIO, MouseDrawCursor) == 0x71);

void Require(bool condition, const std::string& why) {
    if (!condition) throw std::runtime_error(why);
}

struct Item {
    std::string label;
    ImVec2 min, max;
    bool visible;
};
std::vector<Item> items;
std::vector<int> colors;
ImVec2 panelSize, panelPos, overflow;

ImGuiApi RealApi() {
    ImGuiApi api;
    api.begin = [](const char* name, bool* open, int flags) {
        const bool show = ImGui::Begin(name, open, flags);
        panelSize = ImGui::GetWindowSize();
        panelPos = ImGui::GetWindowPos();
        overflow = { ImGui::GetScrollMaxX(), ImGui::GetScrollMaxY() };
        return show;
    };
    api.end = ImGui::End;
    api.begin_child = [](const char* name, const PodVec2* size, int child, int flags) {
        return ImGui::BeginChild(name, ImVec2(size->x, size->y), child, flags);
    };
    api.end_child = ImGui::EndChild;
    api.button = [](const char* label, const PodVec2* size) {
        const bool pressed = ImGui::Button(label, ImVec2(size->x, size->y));
        items.push_back({ label, ImGui::GetItemRectMin(), ImGui::GetItemRectMax(), ImGui::IsItemVisible() });
        const auto n = colors.size();
        Require(n >= 3 && colors[n - 3] == ImGuiCol_Button && colors[n - 2] == ImGuiCol_ButtonHovered &&
                colors[n - 1] == ImGuiCol_ButtonActive, "button style indices do not match this ImGui version");
        return pressed;
    };
    api.same_line = ImGui::SameLine;
    api.text_colored = [](const PodVec4* col, const char* fmt, ...) {
        va_list ap;
        va_start(ap, fmt);
        ImGui::TextColoredV(ImVec4(col->x, col->y, col->z, col->w), fmt, ap);
        va_end(ap);
    };
    api.push_style_color_u32 = [](int key, uint32_t value) {
        colors.push_back(key);
        ImGui::PushStyleColor(key, value);
    };
    api.pop_style_color = [](int count) {
        Require(count >= 0 && static_cast<size_t>(count) <= colors.size(), "style underflow");
        colors.resize(colors.size() - static_cast<size_t>(count));
        ImGui::PopStyleColor(count);
    };
    api.set_next_window_pos = [](const PodVec2* pos, int cond, const PodVec2* pivot) {
        ImGui::SetNextWindowPos({pos->x, pos->y}, cond, {pivot->x, pivot->y});
    };
    api.set_next_window_size = [](const PodVec2* size, int cond) {
        ImGui::SetNextWindowSize({size->x, size->y}, cond);
    };
    api.is_item_hovered = ImGui::IsItemHovered;
    api.set_tooltip = ImGui::SetTooltip;
    api.push_id_str = [](const char* id) { ImGui::PushID(id); };
    api.pop_id = ImGui::PopID;
    api.get_io = []() -> void* { return &ImGui::GetIO(); };
    api.calc_text_size = [](const char* s, const char* end, bool hide, float wrap) {
        const auto size = ImGui::CalcTextSize(s, end, hide, wrap);
        return PodVec2{size.x, size.y};
    };
    return api;
}

struct Case {
    ImVec2 size;
    float font;
    bool ru;
};

void Run(const Case& test, const dtcs::SkinsCatalog& catalog, const char* fontPath) {
    ImGui::CreateContext();
    auto& io = ImGui::GetIO();
    io.IniFilename = io.LogFilename = nullptr;
    io.DisplaySize = test.size;
    io.DeltaTime = 1.0f / 60.0f;
    auto& style = ImGui::GetStyle();
    const float scale = test.font / 15.0f;
    style.FramePadding = {9.0f, 4.5f};
    style.ItemSpacing = {8.0f, 6.0f};
    style.WindowPadding = {7.5f, 7.5f};
    style.ScaleAllSizes(scale);
    style.FontSizeBase = test.font;
    Require(io.Fonts->AddFontFromFileTTF(fontPath, test.font, nullptr, io.Fonts->GetGlyphRangesCyrillic()) != nullptr,
            "Cyrillic test font unavailable");
    unsigned char* pixels = nullptr;
    int texW = 0, texH = 0;
    io.Fonts->GetTexDataAsRGBA32(&pixels, &texW, &texH);
    Require(pixels && texW && texH, "failed to build the font atlas");
    io.Fonts->SetTexID(1);
    ResetUiState();
    SetPanelOpen(true);
    struct Result { int equipped = 6; int commits = 0; int edits = 0; } result;
    dtcs::Config config;
    config.selected_skin = dtcs::OutfitIndexToSkinId(result.equipped, catalog);
    WardrobeContext ctx;
    ctx.imgui = RealApi();
    ctx.config = &config;
    ctx.catalog = &catalog;
    ctx.total_outfits = 52;
    ctx.avatar_injected = true;
    ctx.use_ru = test.ru;
    ctx.user = &result;
    ctx.on_select_outfit = [](void* user, int idx, bool) {
        auto& res = *static_cast<Result*>(user);
        res.equipped = idx;
        ++res.commits;
    };
    ctx.on_config_changed = [](void* user) { ++static_cast<Result*>(user)->edits; };
    auto frame = [&]() {
        items.clear();
        ImGui::NewFrame();
        ctx.active_outfit_index = result.equipped;
        RenderWardrobeOverlay(ctx);
        int suppress = 0;
        RequestWardrobeCapture(reinterpret_cast<uint8_t*>(&io), IsPanelOpen(), true, suppress);
        if (IsPanelOpen()) Require(io.WantCaptureMouse && io.WantTextInput && !io.MouseDrawCursor, "capture contract");
        ImGui::Render();
        Require(colors.empty(), "unbalanced styles");
        if (IsPanelOpen()) Require(ImGui::GetDrawData()->TotalVtxCount > 0, "empty wardrobe");
    };
    auto click = [&](const char* match) {
        const auto it = std::find_if(items.begin(), items.end(), [&](const Item& item) {
            return item.visible && item.label.find(match) != std::string::npos;
        });
        Require(it != items.end(), std::string("control not in view: ") + match);
        const ImVec2 pos{(it->min.x + it->max.x) / 2.0f, (it->min.y + it->max.y) / 2.0f};
        io.AddMousePosEvent(pos.x, pos.y);
        frame();
        io.AddMouseButtonEvent(0, true);
        frame();
        io.AddMouseButtonEvent(0, false);
        frame();
        frame();
    };
    for (int i = 0; i < 3; ++i) frame();
    std::printf("%s %.0fx%.0f font=%.0f panel=%.0fx%.0f overflow=%.0f/%.0f\n", test.ru ? "RU" : "EN",
                test.size.x, test.size.y, test.font, panelSize.x, panelSize.y, overflow.x, overflow.y);
    Require(panelPos.x >= 0 && panelPos.y >= 0 && panelPos.x + panelSize.x <= test.size.x &&
            panelPos.y + panelSize.y <= test.size.y, "panel outside viewport");
    Require(overflow.x == 0 && overflow.y == 0, "unexpected outer scrollbar");
    click("##cat_new");
    click("[P]");
    Require(IsTryingOn(), "fitting click missed");
    click("#45  ");
    Require(DisplayedOutfitIndex(result.equipped) == 48 && !result.commits, "private preview did not activate");
    click("[F]");
    Require(config.favorite_skins.count("drone_pilot") && result.edits == 1 && !result.commits, "bookmark click missed");
    click("[Enter]");
    Require(!IsTryingOn() && result.commits == 1 && result.equipped == 48, "must commit exactly once");
    click("##cat_fav");
    click("##dtcs_rnd");
    Require(result.commits == 1, "singleton shuffle must not re-equip");
    click("##cat_new");
    click("[P]");
    click("##dtcs_next");
    Require(DisplayedOutfitIndex(result.equipped) == 49, "next must use the new collection");
    click("##dtcs_close");
    Require(!IsPanelOpen() && !IsTryingOn() && result.commits == 1, "close did not discard fitting");
    ImGui::DestroyContext();
}
} // namespace

int wmain(int argc, wchar_t** argv) {
    try {
        Require(argc == 3, "usage: test_wardrobe_imgui <assets> <font.ttf>");
        dtcs::SkinsCatalog catalog;
        Require(dtcs::LoadSkinsCatalogFromDir(argv[1], catalog) && catalog.skins.size() == 48, "wrong catalog");
        const auto fontPath = dtcs::Utf8FromWide(argv[2]);
        for (bool ru : { false, true }) {
            for (const auto& test : { Case{{1280, 720}, 15, ru}, Case{{1920, 1080}, 15, ru},
                                      Case{{2560, 1440}, 21, ru}, Case{{3840, 2160}, 30, ru},
                                      Case{{3840, 2160}, 42, ru} }) Run(test, catalog, fontPath.c_str());
        }
        std::puts("PASS: 10 headless ImGui interactions (EN/RU, 720p-4K, private fitting, favorites and close)");
        return 0;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "FAIL: %s\n", error.what());
        return 1;
    }
}
