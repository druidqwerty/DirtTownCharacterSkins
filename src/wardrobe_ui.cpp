#include "wardrobe_ui.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>

namespace dtcs::ui {
namespace {

// Dear ImGui 1.92.9 constants (red line: NoFocusOnAppearing == 1 << 12, NEVER 1 << 9!)
constexpr int kColWindowBg        = 2;
constexpr int kColChildBg         = 3;
constexpr int kColBorder          = 5;
// 1.92.9 adds CheckboxSelectedBg before the slider/button colors.
constexpr int kColButton          = 22;
constexpr int kColButtonHovered   = 23;
constexpr int kColButtonActive    = 24;

constexpr int kCondAlways         = 1;
constexpr int kCondFirstUseEver   = 4;
constexpr int kChildFlagsBorders  = 1 << 0;
constexpr int kWindowFlagsHScroll = 1 << 11; // ImGuiWindowFlags_HorizontalScrollbar
constexpr int kHoveredDefault     = 0;

constexpr int kWardrobeWindowFlags =
    (1 << 0)  | // NoTitleBar (custom clean header with close button; resizable by user)
    (1 << 8)  | // NoSavedSettings
    kWindowFlagsHScroll | // Safety horizontal scrollbar only if user shrinks window narrower than content
    (1 << 12);  // NoFocusOnAppearing

float ClampFloat(float v, float lo, float hi) {
    if (!std::isfinite(v)) {
        return lo;
    }
    return (std::max)(lo, (std::min)(hi, v));
}

size_t CountVisibleUtf8Codepoints(const char* text) {
    if (!text) {
        return 0;
    }
    size_t count = 0;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text); *p != 0; ++p) {
        if (p[0] == '#' && p[1] == '#') {
            break;
        }
        if ((*p & 0xC0u) != 0x80u) {
            ++count;
        }
    }
    return count;
}

PodVec2 MeasureText(const ImGuiApi& ui, const char* text, float fallbackFontH = 15.0f) {
    if (!text || text[0] == '\0') {
        return PodVec2{ 0.0f, fallbackFontH };
    }
    if (ui.calc_text_size) {
        const PodVec2 sz = ui.calc_text_size(text, nullptr, true, -1.0f);
        if (std::isfinite(sz.x) && std::isfinite(sz.y) && sz.x >= 0.0f && sz.y >= 6.0f) {
            return sz;
        }
    }
    const float cp = static_cast<float>(CountVisibleUtf8Codepoints(text));
    return PodVec2{ cp * fallbackFontH * 0.52f, fallbackFontH };
}

float MeasureFontHeight(const ImGuiApi& ui) {
    const PodVec2 sz = MeasureText(ui, "Ag", 15.0f);
    return ClampFloat(sz.y, 10.0f, 64.0f);
}

float MeasureBtnW(const ImGuiApi& ui, const char* label, const WardrobeLayoutMetrics& m) {
    const float tw = MeasureText(ui, label, m.font_h).x;
    return tw + m.frame_pad_x * 2.15f;
}

constexpr uint32_t PackCol(uint8_t r, uint8_t g, uint8_t b, uint8_t a = 255) {
    return static_cast<uint32_t>(r) |
           (static_cast<uint32_t>(g) << 8) |
           (static_cast<uint32_t>(b) << 16) |
           (static_cast<uint32_t>(a) << 24);
}

const PodVec4 kColMuted  { 0.68f, 0.72f, 0.78f, 1.0f };
const PodVec4 kColCyan   { 0.42f, 0.88f, 1.00f, 1.0f };
const PodVec4 kColGold   { 1.00f, 0.82f, 0.30f, 1.0f };
const PodVec4 kColGreen  { 0.38f, 0.90f, 0.52f, 1.0f };
const PodVec4 kColWarn   { 1.00f, 0.64f, 0.24f, 1.0f };

enum class CategoryBucket {
    All,
    Construction,
    Machinery,
    Services,
    Expedition,
    Vanilla,
    NewArrivals,
    Favorites,
    Extra
};

struct UiState {
    bool open = false;
    CategoryBucket catBucket = CategoryBucket::All;
    std::string extraCategory;
    uint32_t rngState = 0;
    std::vector<int> shuffleRows;
    std::vector<int> remaining;

    // Dynamic viewport / DPI / language tracking so user manual drag/resize is preserved
    bool hasInitialLayout = false;
    float lastDispW = 0.0f;
    float lastDispH = 0.0f;
    float lastFontH = 0.0f;
    bool lastUseRu = false;
};

UiState g_ui{};
// Only this value crosses from the UI to the avatar draw path. The network and
// persistence layers must never observe intermediate looks via the equipped index.
std::atomic<int> g_previewIndex{-1};

uint32_t NextRand() {
    uint32_t x = g_ui.rngState;
    if (!x) x = static_cast<uint32_t>(std::chrono::steady_clock::now().time_since_epoch().count());
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    g_ui.rngState = x ? x : 0xA5A55A5Au;
    return g_ui.rngState;
}

CategoryBucket ClassifyCategory(std::string_view cat) {
    if (cat == "construction" || cat == "builder" || cat == "site" || cat == "workwear") {
        return CategoryBucket::Construction;
    }
    if (cat == "machinery" || cat == "heavy_machinery" || cat == "equipment" || cat == "operator" || cat == "mechanic" || cat == "heavy" || cat == "vehicles") {
        return CategoryBucket::Machinery;
    }
    if (cat == "services" || cat == "specialist" || cat == "emergency" || cat == "rescue" || cat == "special" || cat == "utility" || cat == "municipal") {
        return CategoryBucket::Services;
    }
    if (cat == "expedition" || cat == "arctic" || cat == "outdoor" || cat == "field" || cat == "ranger" || cat == "survey") {
        return CategoryBucket::Expedition;
    }
    return CategoryBucket::Extra;
}

const char* CategoryDisplayLabel(std::string_view cat, bool useRu) {
    switch (ClassifyCategory(cat)) {
        case CategoryBucket::Construction: return useRu ? "Стройка" : "Construction";
        case CategoryBucket::Machinery:    return useRu ? "Техника" : "Machinery";
        case CategoryBucket::Services:     return useRu ? "Спецслужбы" : "Services";
        case CategoryBucket::Expedition:   return useRu ? "Экспедиция" : "Expedition";
        default:                           return nullptr;
    }
}

bool StyledButton(
    const ImGuiApi& ui,
    const char* label,
    uint32_t colN,
    uint32_t colH,
    uint32_t colA,
    float w = 0.0f,
    float h = 0.0f
) {
    ui.push_style_color_u32(kColButton, colN);
    ui.push_style_color_u32(kColButtonHovered, colH);
    ui.push_style_color_u32(kColButtonActive, colA);
    const PodVec2 sz{ w, h };
    const bool clicked = ui.button(label, &sz);
    ui.pop_style_color(3);
    return clicked;
}

bool ChipButton(const ImGuiApi& ui, const char* label, bool active, float w = 0.0f) {
    if (active) {
        return StyledButton(
            ui, label,
            PackCol(38, 128, 174, 245),
            PackCol(52, 152, 202, 255),
            PackCol(28, 98, 136, 255),
            w, 0.0f
        );
    }
    return StyledButton(
        ui, label,
        PackCol(40, 46, 58, 225),
        PackCol(58, 68, 84, 245),
        PackCol(30, 36, 46, 255),
        w, 0.0f
    );
}

const char* VanillaOutfitName(int idx, bool useRu) {
    if (useRu) {
        switch (idx) {
            case 0:  return "Ваниль 1: Классика";
            case 1:  return "Ваниль 2: Белая рубашка / Синяя куртка";
            case 2:  return "Ваниль 3: Зелёная рубашка / Жёлтая куртка";
            case 3:  return "Ваниль 4: Худи / Парка";
            default: return "Ваниль";
        }
    }
    switch (idx) {
        case 0:  return "Vanilla 1: Classic Crew";
        case 1:  return "Vanilla 2: White Flannel / Blue Puffer";
        case 2:  return "Vanilla 3: Green Flannel / Yellow Puffer";
        case 3:  return "Vanilla 4: Hoodie / Parka";
        default: return "Vanilla";
    }
}

struct OutfitRow {
    int index;
    const SkinEntry* skin;
    CategoryBucket category;
    bool favorite;
};

struct CatTab {
    CategoryBucket bucket;
    std::string label;
    std::string extra;
};

bool Matches(const OutfitRow& row, CategoryBucket bucket, const std::string& extra) {
    switch (bucket) {
        case CategoryBucket::All: return true;
        case CategoryBucket::Favorites: return row.favorite;
        case CategoryBucket::NewArrivals: return row.skin && row.skin->collection == "field_crew";
        case CategoryBucket::Extra: return row.skin && row.category == bucket && row.skin->category == extra;
        default: return row.category == bucket;
    }
}

// A complete run of N presses covers all N entries once, including the starting
// look, but never repeats the last draw at a cycle boundary. No network RNG.
int DrawFromBag(const std::vector<OutfitRow>& rows, int current) {
    if (rows.empty() || (rows.size() == 1 && rows.front().index == current)) return current;
    auto& pool = g_ui.shuffleRows;
    auto& left = g_ui.remaining;
    if (pool.size() != rows.size() || !std::equal(pool.begin(), pool.end(), rows.begin(),
            [](int idx, const OutfitRow& row) { return idx == row.index; })) {
        pool.clear();
        for (const auto& row : rows) pool.push_back(row.index);
        left.clear();
    }
    if (left.empty()) left = pool;
    size_t count = left.size();
    const auto currentIt = std::find(left.begin(), left.end(), current);
    if (currentIt != left.end()) {
        std::iter_swap(currentIt, left.end() - 1);
        --count;
    }
    if (!count) {
        // The current look changed outside the sequence. Start a new cycle,
        // keeping it out of the first draw (singleton was handled above).
        left = pool;
        std::iter_swap(std::find(left.begin(), left.end(), current), left.end() - 1);
        count = left.size() - 1;
    }
    const size_t pick = NextRand() % count;
    const int result = left[pick];
    left[pick] = left.back();
    left.pop_back();
    return result;
}

std::string LookTag(int idx) {
    if (idx < kVanillaOutfitCount) return "V" + std::to_string(idx + 1);
    const int number = idx - kVanillaOutfitCount + 1;
    return (number < 10 ? "#0" : "#") + std::to_string(number);
}

} // namespace

WardrobeLayoutMetrics ComputeWardrobeLayout(const WardrobeLayoutInput& in) {
    WardrobeLayoutMetrics m{};
    m.font_h      = ClampFloat(in.font_h, 10.0f, 64.0f);
    m.scale       = m.font_h / 15.0f;
    m.frame_pad_x = (std::max)(8.0f, m.font_h * 0.62f);
    m.frame_pad_y = (std::max)(4.0f, m.font_h * 0.32f);
    m.btn_h       = m.font_h + m.frame_pad_y * 2.0f;
    m.item_sp_y   = (std::max)(4.0f, m.font_h * 0.42f);
    m.sp_small    = (std::max)(4.0f, std::round(m.font_h * 0.28f));
    m.sp_med      = (std::max)(7.0f, std::round(m.font_h * 0.50f));
    m.sp_wide     = (std::max)(12.0f, std::round(m.font_h * 0.85f));
    m.row_h       = m.btn_h + m.item_sp_y;
    m.text_row_h  = m.font_h + m.item_sp_y;
    m.win_pad_x   = (std::max)(8.0f, m.font_h * 0.55f);
    m.win_pad_y   = (std::max)(8.0f, m.font_h * 0.55f);
    m.scrollbar_w = (std::max)(16.0f, m.font_h * 0.78f);

    const float dispW = (std::max)(320.0f, std::isfinite(in.disp_size.x) ? in.disp_size.x : 1920.0f);
    const float dispH = (std::max)(240.0f, std::isfinite(in.disp_size.y) ? in.disp_size.y : 1080.0f);

    m.margin_x = ClampFloat(std::round(m.font_h * 0.85f), 14.0f, 32.0f);
    m.top_y    = ClampFloat(std::round(m.font_h * 2.20f), 32.0f, 96.0f);

    const float maxPanelW = (std::max)(300.0f, dispW - m.margin_x * 2.0f);
    const float baseDesiredW = (std::max)(in.max_row_w, 30.0f * m.font_h);
    const float desiredW = baseDesiredW + m.win_pad_x * 2.0f + m.scrollbar_w + m.sp_med;
    m.panel_w = std::round((std::min)(maxPanelW, (std::max)(380.0f, desiredW)));

    const float innerW = (std::max)(220.0f, m.panel_w - m.win_pad_x * 2.0f);
    m.settings_wrap = in.has_config && (in.settings_row_w > innerW);

    const int bottomBtnRows = 2 + (in.has_config ? (m.settings_wrap ? 2 : 1) : 0);
    m.bottom_reserve_h = std::round(
        static_cast<float>(bottomBtnRows) * m.row_h + 2.0f * m.text_row_h + m.item_sp_y * 0.75f
    );

    const float topRowsH =
        m.row_h * (3.0f + static_cast<float>(in.extra_category_rows)) +
        m.text_row_h * (1.0f + (in.has_warning ? 1.0f : 0.0f) + (in.fitting ? 1.0f : 0.0f));
    const float targetListH = 12.0f * m.row_h + m.win_pad_y * 2.0f;
    const float bottomMargin = ClampFloat(std::round(m.font_h * 0.90f), 16.0f, 36.0f);
    const float maxPanelH = (std::max)(240.0f, dispH - m.top_y - bottomMargin);
    const float desiredH = topRowsH + targetListH + m.bottom_reserve_h + m.win_pad_y * 2.0f + m.item_sp_y;
    m.panel_h = std::round((std::min)(maxPanelH, (std::max)(360.0f, desiredH)));

    const float minListH = std::round(3.5f * m.row_h + m.win_pad_y * 2.0f);
    const float estListAvailH = m.panel_h - topRowsH - m.bottom_reserve_h - m.win_pad_y * 2.0f;
    m.list_child_y = (estListAvailH >= minListH) ? -m.bottom_reserve_h : minListH;
    return m;
}

int DisplayedOutfitIndex(int equippedIndex) {
    const int preview = g_previewIndex.load(std::memory_order_acquire);
    return preview < 0 ? equippedIndex : preview;
}

bool IsTryingOn() {
    return g_previewIndex.load(std::memory_order_acquire) >= 0;
}

void TogglePanel() {
    SetPanelOpen(!g_ui.open);
}

void SetPanelOpen(bool open) {
    if (!open) g_previewIndex.store(-1, std::memory_order_release);
    g_ui.open = open;
}

bool IsPanelOpen() {
    return g_ui.open;
}

void ResetUiState() {
    SetPanelOpen(false);
    g_ui = UiState{};
}

std::string GetOutfitDisplayName(int outfitIndex, const SkinsCatalog* catalog, bool useRu) {
    if (outfitIndex >= 0 && outfitIndex < kVanillaOutfitCount) {
        return VanillaOutfitName(outfitIndex, useRu);
    }
    const int customIdx = outfitIndex - kVanillaOutfitCount;
    if (catalog && customIdx >= 0 && static_cast<size_t>(customIdx) < catalog->skins.size()) {
        const SkinEntry& s = catalog->skins[static_cast<size_t>(customIdx)];
        if (useRu && !s.name_ru.empty()) {
            return s.name_ru;
        }
        if (!s.name_en.empty()) {
            return s.name_en;
        }
        return s.id;
    }
    return VanillaOutfitName(0, useRu);
}

void RenderWardrobeOverlay(const WardrobeContext& ctx) {
    if (!g_ui.open) {
        return;
    }
    const ImGuiApi& ui = ctx.imgui;
    if (!ui.begin || !ui.end || !ui.button || !ui.same_line || !ui.text_colored ||
        !ui.push_style_color_u32 || !ui.pop_style_color ||
        !ui.set_next_window_pos || !ui.set_next_window_size || !ui.get_io) {
        return;
    }

    const void* io = ui.get_io();
    if (!io) {
        return;
    }

    PodVec2 dispSize{};
    std::memcpy(&dispSize, static_cast<const uint8_t*>(io) + 0x08, sizeof(dispSize));
    if (!std::isfinite(dispSize.x) || !std::isfinite(dispSize.y) ||
        dispSize.x < 100.0f || dispSize.y < 100.0f) {
        return;
    }

    const bool ru = ctx.use_ru;
    const SkinsCatalog emptyCatalog{};
    const SkinsCatalog& catalog = ctx.catalog ? *ctx.catalog : emptyCatalog;
    const int available = (std::max)(kVanillaOutfitCount, ctx.total_outfits) - kVanillaOutfitCount;
    const int customCount = ctx.avatar_injected ? (std::min)(available, static_cast<int>(catalog.skins.size())) : 0;
    const int totalOutfits = kVanillaOutfitCount + customCount;
    const int equipped = (ctx.active_outfit_index >= 0 && ctx.active_outfit_index < totalOutfits)
        ? ctx.active_outfit_index : 0;
    if (DisplayedOutfitIndex(equipped) >= totalOutfits) g_previewIndex.store(-1, std::memory_order_release);
    const int displayActiveIdx = DisplayedOutfitIndex(equipped);
    // Resolve at most one outfit action after all buttons have been drawn. A
    // simultaneous key edge must not equip something before a fitting starts.
    int clickedLook = -1;
    bool tryOn = ctx.nav.try_on;
    bool apply = ctx.nav.apply;
    bool favorite = ctx.nav.favorite;
    enum class Step { None, Previous, Next, Shuffle };
    Step step = Step::None;
    if (ctx.nav.prev_skin) step = Step::Previous;
    else if (ctx.nav.next_skin) step = Step::Next;
    else if (ctx.nav.random) step = Step::Shuffle;
    auto select = [&](int idx, bool shuffle = false) {
        if (idx == displayActiveIdx || idx < 0 || idx >= totalOutfits) return;
        if (!shuffle) g_ui.remaining.clear();
        if (IsTryingOn()) {
            g_previewIndex.store(idx, std::memory_order_release);
        } else if (ctx.on_select_outfit) {
            ctx.on_select_outfit(ctx.user, idx, true);
        }
    };
    auto toggleFitting = [&]() {
        g_previewIndex.store(IsTryingOn() ? -1 : equipped, std::memory_order_release);
        g_ui.remaining.clear();
    };
    auto wear = [&]() {
        if (!IsTryingOn() || !ctx.on_select_outfit) return;
        if (displayActiveIdx != equipped) ctx.on_select_outfit(ctx.user, displayActiveIdx, true);
        g_previewIndex.store(-1, std::memory_order_release);
    };
    auto isFavorite = [&](int idx) {
        return ctx.config && ctx.config->favorite_skins.count(OutfitIndexToSkinId(idx, catalog)) != 0;
    };
    auto toggleFavorite = [&]() {
        if (!ctx.config) return;
        const auto id = OutfitIndexToSkinId(displayActiveIdx, catalog);
        auto& fav = ctx.config->favorite_skins;
        if (!IsValidSkinId(id)) return;
        if (!fav.erase(id)) {
            if (fav.size() >= kMaxFavorites) return;
            fav.insert(id);
        }
        if (ctx.on_config_changed) ctx.on_config_changed(ctx.user);
    };

    const float fontH = MeasureFontHeight(ui);
    WardrobeLayoutInput probeIn{};
    probeIn.disp_size = dispSize;
    probeIn.font_h = fontH;
    const WardrobeLayoutMetrics probeM = ComputeWardrobeLayout(probeIn);

    // One inventory feeds counts, filters, click targets and keyboard traversal.
    std::vector<OutfitRow> all;
    all.reserve(static_cast<size_t>(totalOutfits));
    std::vector<std::string> extraCats;
    for (int i = 0; i < totalOutfits; ++i) {
        const SkinEntry* skin = i < kVanillaOutfitCount ? nullptr : &catalog.skins[static_cast<size_t>(i - kVanillaOutfitCount)];
        const auto bucket = skin ? ClassifyCategory(skin->category) : CategoryBucket::Vanilla;
        all.push_back({i, skin, bucket, isFavorite(i)});
        if (skin && bucket == CategoryBucket::Extra && !skin->category.empty() &&
            std::find(extraCats.begin(), extraCats.end(), skin->category) == extraCats.end()) {
            extraCats.push_back(skin->category);
        }
    }
    std::vector<CatTab> tabs;
    tabs.reserve(8 + extraCats.size());
    auto addTab = [&](CategoryBucket bucket, const char* name, const char* id, const std::string& extra = {}) {
        const auto count = std::count_if(all.begin(), all.end(), [&](const OutfitRow& row) {
            return Matches(row, bucket, extra);
        });
        if (!count && bucket == CategoryBucket::NewArrivals) return;
        tabs.push_back({bucket, std::string(name) + " (" + std::to_string(count) + ")##cat_" + id, extra});
    };
    addTab(CategoryBucket::All, ru ? "Все" : "All", "all");
    addTab(CategoryBucket::Construction, ru ? "Стройка" : "Construction", "con");
    addTab(CategoryBucket::Machinery, ru ? "Техника" : "Machinery", "mch");
    addTab(CategoryBucket::Services, ru ? "Спецслужбы" : "Services", "srv");
    addTab(CategoryBucket::Expedition, ru ? "Экспедиция" : "Expedition", "exp");
    addTab(CategoryBucket::Vanilla, ru ? "Ваниль" : "Vanilla", "van");
    addTab(CategoryBucket::NewArrivals, ru ? "Новинки" : "New", "new");
    if (ctx.config) addTab(CategoryBucket::Favorites, ru ? "Избранное" : "Favorites", "fav");
    for (const auto& extra : extraCats) addTab(CategoryBucket::Extra, extra.c_str(), ("ex_" + extra).c_str(), extra);

    auto activeTab = [](const CatTab& tab) {
        return g_ui.catBucket == tab.bucket && g_ui.extraCategory == tab.extra;
    };
    auto setTab = [&](const CatTab& tab) {
        if (!activeTab(tab)) g_ui.remaining.clear();
        g_ui.catBucket = tab.bucket;
        g_ui.extraCategory = tab.extra;
    };
    const auto currentTab = std::find_if(tabs.begin(), tabs.end(), activeTab);
    size_t tabIndex = currentTab == tabs.end() ? 0 : static_cast<size_t>(currentTab - tabs.begin());
    if (ctx.nav.prev_cat) tabIndex = (tabIndex + tabs.size() - 1) % tabs.size();
    else if (ctx.nav.next_cat) tabIndex = (tabIndex + 1) % tabs.size();
    setTab(tabs[tabIndex]);

    auto buildRows = [&]() {
        std::vector<OutfitRow> rows;
        rows.reserve(all.size());
        for (const auto& row : all) {
            if (Matches(row, g_ui.catBucket, g_ui.extraCategory)) rows.push_back(row);
        }
        return rows;
    };
    auto rows = buildRows();
    auto stepOutfit = [&](Step direction) {
        if (rows.empty()) return;
        if (direction == Step::Shuffle) {
            select(DrawFromBag(rows, displayActiveIdx), true);
            return;
        }
        const auto it = std::find_if(rows.begin(), rows.end(), [&](const OutfitRow& row) {
            return row.index == displayActiveIdx;
        });
        const size_t n = rows.size();
        const size_t pos = static_cast<size_t>(it - rows.begin());
        if (direction == Step::Previous) select(rows[pos == 0 ? n - 1 : pos - 1].index);
        else select(rows[pos == n ? 0 : (pos + 1) % n].index);
    };

    char titleBuf[100]{};
    _snprintf_s(titleBuf, sizeof(titleBuf), _TRUNCATE, ru ? "Гардероб  /  %d" : "Wardrobe  /  %d", totalOutfits);
    const float headerRowW = MeasureText(ui, titleBuf, fontH).x + probeM.sp_wide + MeasureBtnW(ui, " X ", probeM);
    float catRowsW = 0.0f;
    float rowW = 0.0f;
    for (size_t i = 0; i < tabs.size(); ++i) {
        if (i == 4 || tabs[i].bucket == CategoryBucket::Extra) rowW = 0.0f;
        rowW += MeasureBtnW(ui, tabs[i].label.c_str(), probeM) + probeM.sp_small;
        catRowsW = (std::max)(rowW, catRowsW);
    }
    const char* favAdd = ru ? "В избранное [F]" : "Favorite [F]";
    const char* favRemove = ru ? "Убрать отметку [F]" : "Unfavorite [F]";
    const char* favFull = ru ? "Избранное заполнено" : "Favorites full";
    const char* tryLabel = ru ? "Примерка [P]" : "Try on [P]";
    const char* cancelLabel = ru ? "Отмена [P]" : "Cancel [P]";
    const char* wearLabel = ru ? "Надеть [Enter]" : "Wear [Enter]";
    const float trialRowW = (std::max)({MeasureBtnW(ui, favAdd, probeM), MeasureBtnW(ui, favRemove, probeM),
                                     MeasureBtnW(ui, favFull, probeM)}) + 2 * probeM.sp_small +
        (std::max)(MeasureBtnW(ui, tryLabel, probeM), MeasureBtnW(ui, cancelLabel, probeM)) + MeasureBtnW(ui, wearLabel, probeM);
    const float quickRowW =
        MeasureBtnW(ui, ru ? "< Назад" : "< Prev", probeM) + probeM.sp_small +
        MeasureBtnW(ui, ru ? "Далее >" : "Next >", probeM) + probeM.sp_small +
        MeasureBtnW(ui, ru ? "Случайный" : "Random", probeM) + probeM.sp_small +
        MeasureBtnW(ui, ru ? "Ваниль" : "Vanilla", probeM);
    const float settingsRowW =
        MeasureText(ui, ru ? "Язык:" : "Lang:", fontH).x + probeM.sp_med +
        MeasureBtnW(ui, "AUTO", probeM) + probeM.sp_small +
        MeasureBtnW(ui, "RU", probeM) + probeM.sp_small +
        MeasureBtnW(ui, "EN", probeM) + probeM.sp_wide +
        MeasureText(ui, ru ? "Клавиша:" : "Key:", fontH).x + probeM.sp_med +
        MeasureBtnW(ui, "F7", probeM) + probeM.sp_small +
        MeasureBtnW(ui, "F8", probeM) + probeM.sp_small +
        MeasureBtnW(ui, "F9", probeM) + probeM.sp_small +
        MeasureBtnW(ui, "F10", probeM);
    const char* keysHint = ru ? "Вверх/вниз: образ   Влево/вправо: фильтр   R: случайный   Esc: выход"
                              : "Up/Dn: look   Left/Right: filter   R: shuffle   Esc: close";
    const char* viewHint = ru ? "C/V до открытия гардероба: вид от третьего лица"
                              : "Use C/V before opening to switch to third person";
    const char* fittingHint = ru ? "Только вы видите примерку. Закройте окно для отмены."
                                 : "Only you see this preview. Closing discards it.";
    const float hint1W = MeasureText(ui, keysHint, fontH).x;
    const float hint2W = (std::max)(MeasureText(ui, viewHint, fontH).x, MeasureText(ui, fittingHint, fontH).x);
    const char* missingText = ru ? "Каталог недоступен: только стандартные образы" : "Catalog unavailable: vanilla outfits only";
    const char* saveText = ru ? "Не сохранено. Повторить##dtcs_retry" : "Not saved. Retry##dtcs_retry";
    const bool hasWarning = !customCount || ctx.save_failed;
    const float warningW = (std::max)(MeasureText(ui, missingText, fontH).x, MeasureBtnW(ui, saveText, probeM));

    // Also measure widest outfit label so long names (e.g. "Монтажник металлоконструкций") never clip
    float widestOutfitLineW = 0.0f;
    for (int idx = 0; idx < totalOutfits; ++idx) {
        const std::string nm = GetOutfitDisplayName(idx, ctx.catalog, ru);
        const auto sample = (ru ? "Примерка  #00   " : "Trying on  #00   ") + nm;
        widestOutfitLineW = (std::max)(widestOutfitLineW, MeasureText(ui, sample.c_str(), fontH).x);
    }

    float widestRow = headerRowW;
    widestRow = (std::max)(widestRow, catRowsW);
    widestRow = (std::max)(widestRow, trialRowW);
    widestRow = (std::max)(widestRow, quickRowW);
    widestRow = (std::max)(widestRow, settingsRowW);
    widestRow = (std::max)(widestRow, hint1W);
    widestRow = (std::max)(widestRow, hint2W);
    widestRow = (std::max)(widestRow, warningW);
    widestRow = (std::max)(widestRow, widestOutfitLineW);

    WardrobeLayoutInput layoutIn{};
    layoutIn.disp_size = dispSize;
    layoutIn.font_h = fontH;
    layoutIn.max_row_w = widestRow;
    layoutIn.settings_row_w = settingsRowW;
    layoutIn.has_config = (ctx.config != nullptr);
    layoutIn.has_warning = hasWarning;
    layoutIn.extra_category_rows = extraCats.size();
    layoutIn.fitting = IsTryingOn();
    const WardrobeLayoutMetrics layout = ComputeWardrobeLayout(layoutIn);

    const bool viewportOrFontChanged =
        !g_ui.hasInitialLayout ||
        std::fabs(dispSize.x - g_ui.lastDispW) > 1.5f ||
        std::fabs(dispSize.y - g_ui.lastDispH) > 1.5f ||
        std::fabs(fontH - g_ui.lastFontH) > 1.5f;
    const bool langChanged = g_ui.hasInitialLayout && (ru != g_ui.lastUseRu);
    const int winLayoutCond = (viewportOrFontChanged || langChanged) ? kCondAlways : kCondFirstUseEver;

    const PodVec2 initPos{ (std::max)(layout.margin_x, dispSize.x - layout.panel_w - layout.margin_x), layout.top_y };
    const PodVec2 pivot{ 0.0f, 0.0f };
    const PodVec2 winSize{ layout.panel_w, layout.panel_h };

    ui.set_next_window_pos(&initPos, winLayoutCond, &pivot);
    ui.set_next_window_size(&winSize, winLayoutCond);

    g_ui.hasInitialLayout = true;
    g_ui.lastDispW = dispSize.x;
    g_ui.lastDispH = dispSize.y;
    g_ui.lastFontH = fontH;
    g_ui.lastUseRu = ru;

    ui.push_style_color_u32(kColWindowBg, PackCol(16, 21, 30, 238));
    ui.push_style_color_u32(kColChildBg, PackCol(22, 28, 39, 225));
    ui.push_style_color_u32(kColBorder, PackCol(66, 152, 198, 225));

    if (ui.begin("##dtcs_wardrobe_panel", nullptr, kWardrobeWindowFlags)) {
        // Header row: title + auto-sized close button (never clipped by scrollbar or resize)
        ui.text_colored(&kColGold, "%s", titleBuf);
        ui.same_line(0.0f, layout.sp_wide);
        if (StyledButton(ui, " X ##dtcs_close",
                         PackCol(156, 48, 48, 235), PackCol(190, 62, 62, 250), PackCol(124, 34, 34, 255),
                         0.0f, 0.0f)) {
            SetPanelOpen(false);
            ui.end();
            ui.pop_style_color(3);
            return;
        }

        const std::string activeName = GetOutfitDisplayName(displayActiveIdx, ctx.catalog, ru);
        const char* status = IsTryingOn() ? (ru ? "Примерка" : "Trying on") : (ru ? "Надето" : "Wearing");
        ui.text_colored(IsTryingOn() ? &kColGold : &kColCyan, "%s  %s   %s", status,
                        LookTag(displayActiveIdx).c_str(), activeName.c_str());
        if (IsTryingOn()) {
            const auto original = GetOutfitDisplayName(equipped, ctx.catalog, ru);
            ui.text_colored(&kColMuted, "%s  %s   %s", ru ? "Надето" : "Wearing",
                            LookTag(equipped).c_str(), original.c_str());
        }
        if (ctx.save_failed && ctx.on_config_changed) {
            if (ChipButton(ui, saveText, true)) ctx.on_config_changed(ctx.user);
        } else if (!customCount) {
            ui.text_colored(&kColWarn, "%s", missingText);
        }

        for (size_t i = 0; i < tabs.size(); ++i) {
            if (i && i != 4 && tabs[i].bucket != CategoryBucket::Extra) ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, tabs[i].label.c_str(), activeTab(tabs[i]))) {
                setTab(tabs[i]);
                rows = buildRows();
            }
        }

        // Scrollable outfit list (negative Y dynamically fills space above footer,
        // or falls back to a guaranteed positive minimum height on cramped viewports)
        const bool hasChild = (ui.begin_child != nullptr && ui.end_child != nullptr);
        bool listVisible = true;
        if (hasChild) {
            const PodVec2 childSz{ 0.0f, layout.list_child_y };
            listVisible = ui.begin_child("##dtcs_skins_scroll", &childSz, kChildFlagsBorders, 0);
        }

        if (listVisible) {
            if (rows.empty()) {
                const char* empty = g_ui.catBucket == CategoryBucket::Favorites
                    ? (ru ? "Нажмите F, чтобы добавить текущий образ" : "Press F to favorite your current look")
                    : (ru ? "Нет образов в этой категории" : "No outfits in this category");
                ui.text_colored(&kColMuted, "%s", empty);
            }
            for (const OutfitRow& row : rows) {
                const bool isSelected = (row.index == displayActiveIdx);
                const std::string displayName = GetOutfitDisplayName(row.index, ctx.catalog, ru);

                char idBuf[48]{};
                _snprintf_s(idBuf, sizeof(idBuf), _TRUNCATE, "outfit_%d", row.index);
                if (ui.push_id_str) {
                    ui.push_id_str(idBuf);
                }

                const std::string label = std::string(isSelected ? "> " : "  ") + (row.favorite ? "* " : "") +
                    LookTag(row.index) + "  " + displayName;
                const uint32_t colN = isSelected ? PackCol(42, 134, 88, 245) : PackCol(34, 41, 53, 225);
                const uint32_t colH = isSelected ? PackCol(54, 160, 108, 255) : PackCol(54, 66, 84, 245);
                const uint32_t colA = isSelected ? PackCol(30, 106, 68, 255) : PackCol(28, 34, 44, 255);

                // Full dynamic inner width (-1.0f) and native ImGui auto-height (0.0f) — never vertically sliced!
                if (StyledButton(ui, label.c_str(), colN, colH, colA, -1.0f, 0.0f)) clickedLook = row.index;

                if (ui.is_item_hovered && ui.set_tooltip && ui.is_item_hovered(kHoveredDefault)) {
                    if (row.skin) {
                        const char* catLbl = CategoryDisplayLabel(row.skin->category, ru);
                        const char* catShown = catLbl ? catLbl : row.skin->category.c_str();
                        const std::string& desc = (ru && !row.skin->description_ru.empty())
                            ? row.skin->description_ru
                            : row.skin->description_en;
                        if (!desc.empty()) {
                            ui.set_tooltip("%s (%s)\n%s", row.skin->id.c_str(), catShown, desc.c_str());
                        } else {
                            ui.set_tooltip("ID: %s | %s", row.skin->id.c_str(), catShown);
                        }
                    } else {
                        ui.set_tooltip("ID: vanilla_%d", row.index);
                    }
                }

                if (ui.pop_id) {
                    ui.pop_id();
                }
            }
        }

        if (hasChild) {
            ui.end_child();
        }

        // Quick action row: Prev / Next / Random / Vanilla (auto width & native height)
        if (StyledButton(ui, ru ? "< Назад##dtcs_prev" : "< Prev##dtcs_prev",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         0.0f, 0.0f)) {
            step = Step::Previous;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "Далее >##dtcs_next" : "Next >##dtcs_next",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         0.0f, 0.0f)) {
            step = Step::Next;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "Случайный##dtcs_rnd" : "Random##dtcs_rnd",
                         PackCol(124, 86, 38, 235), PackCol(156, 110, 50, 250), PackCol(98, 66, 28, 255),
                         0.0f, 0.0f)) {
            step = Step::Shuffle;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "Ваниль##dtcs_van" : "Vanilla##dtcs_van",
                         PackCol(74, 78, 90, 235), PackCol(96, 102, 118, 250), PackCol(56, 60, 70, 255),
                         0.0f, 0.0f)) {
            clickedLook = 0;
        }

        // The same selected look is used for local fittings and favorites. Saving a star
        // during a fitting must not persist the preview as the equipped skin.
        if (ctx.config) {
            const bool starred = isFavorite(displayActiveIdx);
            const bool full = !starred && ctx.config->favorite_skins.size() >= kMaxFavorites;
            if (ChipButton(ui, starred ? favRemove : (full ? favFull : favAdd), starred)) favorite = true;
            ui.same_line(0.0f, layout.sp_small);
        }
        if (ChipButton(ui, IsTryingOn() ? cancelLabel : tryLabel, IsTryingOn())) tryOn = true;
        if (IsTryingOn()) {
            ui.same_line(0.0f, layout.sp_small);
            if (StyledButton(ui, wearLabel, PackCol(32, 124, 80), PackCol(42, 150, 92), PackCol(23, 95, 63))) apply = true;
        }

        // Settings row: Language + Hotkey (wraps cleanly onto 2 lines on cramped viewports)
        if (ctx.config) {
            ui.text_colored(&kColMuted, "%s", ru ? "Язык:" : "Lang:");
            ui.same_line(0.0f, layout.sp_med);
            auto setLang = [&](const char* code) {
                ctx.config->language = code;
                if (ctx.on_config_changed) {
                    ctx.on_config_changed(ctx.user);
                }
            };
            if (ChipButton(ui, "AUTO##dtcs_la", ctx.config->language == "auto")) setLang("auto");
            ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, "RU##dtcs_lru", ctx.config->language == "ru")) setLang("ru");
            ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, "EN##dtcs_len", ctx.config->language == "en")) setLang("en");

            if (!layout.settings_wrap) {
                ui.same_line(0.0f, layout.sp_wide);
            }
            ui.text_colored(&kColMuted, "%s", ru ? "Клавиша:" : "Key:");
            ui.same_line(0.0f, layout.sp_med);
            auto setKey = [&](const char* keyName) {
                ctx.config->toggle_key = keyName;
                if (ctx.on_config_changed) {
                    ctx.on_config_changed(ctx.user);
                }
            };
            const std::string curKey = NormalizeToggleKey(ctx.config->toggle_key);
            if (ChipButton(ui, "F7##dtcs_k7", curKey == "F7")) setKey("F7");
            ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, "F8##dtcs_k8", curKey == "F8")) setKey("F8");
            ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, "F9##dtcs_k9", curKey == "F9")) setKey("F9");
            ui.same_line(0.0f, layout.sp_small);
            if (ChipButton(ui, "F10##dtcs_k10", curKey == "F10")) setKey("F10");
        }

        ui.text_colored(&kColMuted, "%s", keysHint);
        ui.text_colored(IsTryingOn() ? &kColGold : &kColGreen, "%s", IsTryingOn() ? fittingHint : viewHint);
    }
    ui.end();
    ui.pop_style_color(3);

    if (tryOn) toggleFitting();
    else if (apply && IsTryingOn()) wear();
    else if (favorite) toggleFavorite();
    else if (clickedLook >= 0) {
        if (!IsTryingOn() && clickedLook == 0 && equipped == 0 && ctx.config &&
            ctx.config->selected_skin != "vanilla_0") {
            // A missing or legacy ID can already render as the default. An explicit
            // reset should still clear it on disk, without a redundant announcement.
            ctx.config->selected_skin = "vanilla_0";
            if (ctx.on_config_changed) ctx.on_config_changed(ctx.user);
        } else select(clickedLook);
    } else if (step != Step::None) stepOutfit(step);
}

} // namespace dtcs::ui
