#include "wardrobe_ui.h"

#include <algorithm>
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
constexpr int kColButton          = 21;
constexpr int kColButtonHovered   = 22;
constexpr int kColButtonActive    = 23;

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

const PodVec4 kColWhite  { 0.95f, 0.96f, 0.98f, 1.0f };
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
    Extra
};

struct UiState {
    bool open = false;
    CategoryBucket catBucket = CategoryBucket::All;
    std::string extraCategory;
    uint32_t rngState = 0x9E3779B9u;

    // Dynamic viewport / DPI / language tracking so user manual drag/resize is preserved
    bool hasInitialLayout = false;
    float lastDispW = 0.0f;
    float lastDispH = 0.0f;
    float lastFontH = 0.0f;
    bool lastUseRu = false;
};

UiState g_ui{};

uint32_t NextRand() {
    uint32_t x = g_ui.rngState;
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
    int index = 0;
    bool isVanilla = false;
    const SkinEntry* skin = nullptr;
};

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

    const int bottomBtnRows = 1 + (in.has_config ? (m.settings_wrap ? 2 : 1) : 0);
    m.bottom_reserve_h = std::round(
        static_cast<float>(bottomBtnRows) * m.row_h + 2.0f * m.text_row_h + m.item_sp_y * 0.75f
    );

    const float topRowsH =
        m.row_h * (in.has_extra_cats ? 4.0f : 3.0f) +
        m.text_row_h * (in.has_warning ? 2.0f : 1.0f);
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

void TogglePanel() {
    g_ui.open = !g_ui.open;
}

void SetPanelOpen(bool open) {
    g_ui.open = open;
}

bool IsPanelOpen() {
    return g_ui.open;
}

void ResetUiState() {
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
    const int customCount = ctx.catalog ? static_cast<int>(ctx.catalog->skins.size()) : 0;
    const int totalOutfits = (std::max)(kVanillaOutfitCount, ctx.total_outfits);

    int cntCon = 0;
    int cntMch = 0;
    int cntSrv = 0;
    int cntExp = 0;
    const int cntVan = kVanillaOutfitCount;
    int cntAll = cntVan;
    if (ctx.catalog && ctx.avatar_injected) {
        for (const SkinEntry& s : ctx.catalog->skins) {
            ++cntAll;
            switch (ClassifyCategory(s.category)) {
                case CategoryBucket::Construction: ++cntCon; break;
                case CategoryBucket::Machinery:    ++cntMch; break;
                case CategoryBucket::Services:     ++cntSrv; break;
                case CategoryBucket::Expedition:   ++cntExp; break;
                default: break;
            }
        }
    }

    const float fontH = MeasureFontHeight(ui);
    WardrobeLayoutInput probeIn{};
    probeIn.disp_size = dispSize;
    probeIn.font_h = fontH;
    const WardrobeLayoutMetrics probeM = ComputeWardrobeLayout(probeIn);

    // Collect ordered category list (6 standard buckets + any extra custom categories)
    // so Left/Right keyboard navigation matches the visible filter chips 1:1.
    struct CatTab {
        CategoryBucket bucket;
        std::string extra;
    };
    std::vector<CatTab> catTabs;
    catTabs.reserve(8);
    catTabs.push_back(CatTab{ CategoryBucket::All, {} });
    catTabs.push_back(CatTab{ CategoryBucket::Construction, {} });
    catTabs.push_back(CatTab{ CategoryBucket::Machinery, {} });
    catTabs.push_back(CatTab{ CategoryBucket::Services, {} });
    catTabs.push_back(CatTab{ CategoryBucket::Expedition, {} });
    catTabs.push_back(CatTab{ CategoryBucket::Vanilla, {} });
    std::vector<std::string> extraCats;
    if (ctx.catalog) {
        for (const SkinEntry& s : ctx.catalog->skins) {
            if (ClassifyCategory(s.category) == CategoryBucket::Extra && !s.category.empty()) {
                if (std::find(extraCats.begin(), extraCats.end(), s.category) == extraCats.end()) {
                    extraCats.push_back(s.category);
                    catTabs.push_back(CatTab{ CategoryBucket::Extra, s.category });
                }
            }
        }
    }

    // Apply Left/Right keyboard category switch before building the filtered list
    if ((ctx.nav.prev_cat || ctx.nav.next_cat) && !catTabs.empty()) {
        size_t curTab = 0;
        for (size_t i = 0; i < catTabs.size(); ++i) {
            if (catTabs[i].bucket == g_ui.catBucket &&
                (catTabs[i].bucket != CategoryBucket::Extra || catTabs[i].extra == g_ui.extraCategory)) {
                curTab = i;
                break;
            }
        }
        if (ctx.nav.prev_cat) {
            curTab = (curTab + catTabs.size() - 1) % catTabs.size();
        } else if (ctx.nav.next_cat) {
            curTab = (curTab + 1) % catTabs.size();
        }
        g_ui.catBucket = catTabs[curTab].bucket;
        g_ui.extraCategory = catTabs[curTab].extra;
    }

    auto buildRows = [&]() {
        std::vector<OutfitRow> rows;
        rows.reserve(static_cast<size_t>(totalOutfits));
        if (g_ui.catBucket == CategoryBucket::All || g_ui.catBucket == CategoryBucket::Vanilla) {
            for (int v = 0; v < kVanillaOutfitCount; ++v) {
                rows.push_back(OutfitRow{ v, true, nullptr });
            }
        }
        if (ctx.catalog && ctx.avatar_injected && g_ui.catBucket != CategoryBucket::Vanilla) {
            for (size_t i = 0; i < ctx.catalog->skins.size(); ++i) {
                const SkinEntry& s = ctx.catalog->skins[i];
                const CategoryBucket b = ClassifyCategory(s.category);
                bool match = (g_ui.catBucket == CategoryBucket::All);
                if (!match && g_ui.catBucket == CategoryBucket::Extra) {
                    match = (b == CategoryBucket::Extra && s.category == g_ui.extraCategory);
                } else if (!match) {
                    match = (b == g_ui.catBucket);
                }
                if (match) {
                    rows.push_back(OutfitRow{ kVanillaOutfitCount + static_cast<int>(i), false, &s });
                }
            }
        }
        return rows;
    };

    int displayActiveIdx = ctx.active_outfit_index;
    std::vector<OutfitRow> rows = buildRows();

    // Apply Up/Down/PageUp/PageDown/R keyboard outfit actions immediately
    if (ctx.on_select_outfit) {
        if (ctx.nav.prev_skin && !rows.empty()) {
            size_t foundPos = rows.size();
            for (size_t i = 0; i < rows.size(); ++i) {
                if (rows[i].index == displayActiveIdx) {
                    foundPos = i;
                    break;
                }
            }
            const size_t nextPos = (foundPos < rows.size())
                ? ((foundPos + rows.size() - 1) % rows.size())
                : (rows.size() - 1);
            displayActiveIdx = rows[nextPos].index;
            ctx.on_select_outfit(ctx.user, displayActiveIdx, true);
        } else if (ctx.nav.next_skin && !rows.empty()) {
            size_t foundPos = rows.size();
            for (size_t i = 0; i < rows.size(); ++i) {
                if (rows[i].index == displayActiveIdx) {
                    foundPos = i;
                    break;
                }
            }
            const size_t nextPos = (foundPos < rows.size())
                ? ((foundPos + 1) % rows.size())
                : 0;
            displayActiveIdx = rows[nextPos].index;
            ctx.on_select_outfit(ctx.user, displayActiveIdx, true);
        } else if (ctx.nav.random) {
            if (rows.size() > 1) {
                size_t pickPos = static_cast<size_t>(NextRand() % static_cast<uint32_t>(rows.size()));
                if (rows[pickPos].index == displayActiveIdx) {
                    pickPos = (pickPos + 1) % rows.size();
                }
                displayActiveIdx = rows[pickPos].index;
                ctx.on_select_outfit(ctx.user, displayActiveIdx, true);
            } else if (totalOutfits > 1) {
                int pick = static_cast<int>(NextRand() % static_cast<uint32_t>(totalOutfits));
                if (pick == displayActiveIdx) {
                    pick = (pick + 1) % totalOutfits;
                }
                displayActiveIdx = pick;
                ctx.on_select_outfit(ctx.user, displayActiveIdx, true);
            }
        }
    }

    // Build header & category labels upfront so panel width matches real rendered metrics
    char titleBuf[160]{};
    if (ru) {
        _snprintf_s(titleBuf, sizeof(titleBuf), _TRUNCATE, "Гардероб (%d скинов)", customCount);
    } else {
        _snprintf_s(titleBuf, sizeof(titleBuf), _TRUNCATE, "Wardrobe (%d Skins)", customCount);
    }

    char catAllBuf[64]{}, catConBuf[64]{}, catMchBuf[64]{};
    char catSrvBuf[64]{}, catExpBuf[64]{}, catVanBuf[64]{};
    if (ru) {
        _snprintf_s(catAllBuf, sizeof(catAllBuf), _TRUNCATE, "Все (%d)##cat_all", cntAll);
        _snprintf_s(catConBuf, sizeof(catConBuf), _TRUNCATE, "Стройка (%d)##cat_con", cntCon);
        _snprintf_s(catMchBuf, sizeof(catMchBuf), _TRUNCATE, "Техника (%d)##cat_mch", cntMch);
        _snprintf_s(catSrvBuf, sizeof(catSrvBuf), _TRUNCATE, "Спецслужбы (%d)##cat_srv", cntSrv);
        _snprintf_s(catExpBuf, sizeof(catExpBuf), _TRUNCATE, "Экспедиция (%d)##cat_exp", cntExp);
        _snprintf_s(catVanBuf, sizeof(catVanBuf), _TRUNCATE, "Ваниль (%d)##cat_van", cntVan);
    } else {
        _snprintf_s(catAllBuf, sizeof(catAllBuf), _TRUNCATE, "All (%d)##cat_all", cntAll);
        _snprintf_s(catConBuf, sizeof(catConBuf), _TRUNCATE, "Construction (%d)##cat_con", cntCon);
        _snprintf_s(catMchBuf, sizeof(catMchBuf), _TRUNCATE, "Machinery (%d)##cat_mch", cntMch);
        _snprintf_s(catSrvBuf, sizeof(catSrvBuf), _TRUNCATE, "Services (%d)##cat_srv", cntSrv);
        _snprintf_s(catExpBuf, sizeof(catExpBuf), _TRUNCATE, "Expedition (%d)##cat_exp", cntExp);
        _snprintf_s(catVanBuf, sizeof(catVanBuf), _TRUNCATE, "Vanilla (%d)##cat_van", cntVan);
    }

    const float headerRowW = MeasureText(ui, titleBuf, fontH).x + probeM.sp_wide + MeasureBtnW(ui, " X ", probeM);
    const float catRow1W = MeasureBtnW(ui, catAllBuf, probeM) + probeM.sp_small +
                           MeasureBtnW(ui, catConBuf, probeM) + probeM.sp_small +
                           MeasureBtnW(ui, catMchBuf, probeM);
    const float catRow2W = MeasureBtnW(ui, catSrvBuf, probeM) + probeM.sp_small +
                           MeasureBtnW(ui, catExpBuf, probeM) + probeM.sp_small +
                           MeasureBtnW(ui, catVanBuf, probeM);
    const float quickRowW =
        MeasureBtnW(ui, ru ? "< Пред" : "< Prev", probeM) + probeM.sp_small +
        MeasureBtnW(ui, ru ? "След >" : "Next >", probeM) + probeM.sp_small +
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
    const float hint1W = MeasureText(
        ui,
        ru ? "Up/Dn: скин | Left/Right: фильтр | R: случ. | Esc: закрыть"
           : "Up/Down: skin | Left/Right: filter | R: random | Esc: close",
        fontH
    ).x;
    const float hint2W = MeasureText(
        ui,
        ru ? "Нажмите C/V (вне Гардероба) для вида от 3-го лица"
           : "Press C/V (outside Wardrobe) for 3rd-person view",
        fontH
    ).x;

    const bool hasWarning = (!ctx.avatar_injected || customCount == 0);
    const float warningW = hasWarning
        ? MeasureText(
              ui,
              ru ? "character_skins/skins.toml не загружен — доступны ванильные образы"
                 : "character_skins/skins.toml not loaded - vanilla outfits only",
              fontH
          ).x
        : 0.0f;

    float extraCatsRowW = 0.0f;
    for (size_t ei = 0; ei < extraCats.size(); ++ei) {
        if (ei > 0) {
            extraCatsRowW += probeM.sp_small;
        }
        extraCatsRowW += MeasureBtnW(ui, extraCats[ei].c_str(), probeM);
    }

    // Also measure widest outfit label so long names (e.g. "Монтажник металлоконструкций") never clip
    float widestOutfitLineW = 0.0f;
    for (int idx = 0; idx < totalOutfits; ++idx) {
        const std::string nm = GetOutfitDisplayName(idx, ctx.catalog, ru);
        char sampleActive[256]{};
        _snprintf_s(
            sampleActive, sizeof(sampleActive), _TRUNCATE,
            ru ? "Активный [%d/%d]: %s" : "Active [%d/%d]: %s",
            totalOutfits, totalOutfits, nm.c_str()
        );
        widestOutfitLineW = (std::max)(widestOutfitLineW, MeasureText(ui, sampleActive, fontH).x);
    }

    float widestRow = headerRowW;
    widestRow = (std::max)(widestRow, catRow1W);
    widestRow = (std::max)(widestRow, catRow2W);
    widestRow = (std::max)(widestRow, quickRowW);
    widestRow = (std::max)(widestRow, settingsRowW);
    widestRow = (std::max)(widestRow, hint1W);
    widestRow = (std::max)(widestRow, hint2W);
    widestRow = (std::max)(widestRow, warningW);
    widestRow = (std::max)(widestRow, extraCatsRowW);
    widestRow = (std::max)(widestRow, widestOutfitLineW);

    WardrobeLayoutInput layoutIn{};
    layoutIn.disp_size = dispSize;
    layoutIn.font_h = fontH;
    layoutIn.max_row_w = widestRow;
    layoutIn.settings_row_w = settingsRowW;
    layoutIn.has_config = (ctx.config != nullptr);
    layoutIn.has_warning = hasWarning;
    layoutIn.has_extra_cats = !extraCats.empty();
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
            g_ui.open = false;
        }

        // Active skin readout
        const std::string activeName = GetOutfitDisplayName(displayActiveIdx, ctx.catalog, ru);
        char activeBuf[256]{};
        if (ru) {
            _snprintf_s(activeBuf, sizeof(activeBuf), _TRUNCATE, "Активный [%d/%d]: %s",
                        displayActiveIdx + 1, totalOutfits, activeName.c_str());
        } else {
            _snprintf_s(activeBuf, sizeof(activeBuf), _TRUNCATE, "Active [%d/%d]: %s",
                        displayActiveIdx + 1, totalOutfits, activeName.c_str());
        }
        ui.text_colored(&kColCyan, "%s", activeBuf);

        if (!ctx.avatar_injected || customCount == 0) {
            ui.text_colored(
                &kColWarn,
                "%s",
                ru ? "character_skins/skins.toml не загружен — доступны ванильные образы"
                   : "character_skins/skins.toml not loaded - vanilla outfits only"
            );
        }

        // Category filter buttons (2 compact rows with live counts)
        bool categoryClicked = false;
        if (ChipButton(ui, catAllBuf, g_ui.catBucket == CategoryBucket::All)) {
            g_ui.catBucket = CategoryBucket::All;
            categoryClicked = true;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (ChipButton(ui, catConBuf, g_ui.catBucket == CategoryBucket::Construction)) {
            g_ui.catBucket = CategoryBucket::Construction;
            categoryClicked = true;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (ChipButton(ui, catMchBuf, g_ui.catBucket == CategoryBucket::Machinery)) {
            g_ui.catBucket = CategoryBucket::Machinery;
            categoryClicked = true;
        }

        if (ChipButton(ui, catSrvBuf, g_ui.catBucket == CategoryBucket::Services)) {
            g_ui.catBucket = CategoryBucket::Services;
            categoryClicked = true;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (ChipButton(ui, catExpBuf, g_ui.catBucket == CategoryBucket::Expedition)) {
            g_ui.catBucket = CategoryBucket::Expedition;
            categoryClicked = true;
        }
        ui.same_line(0.0f, layout.sp_small);
        if (ChipButton(ui, catVanBuf, g_ui.catBucket == CategoryBucket::Vanilla)) {
            g_ui.catBucket = CategoryBucket::Vanilla;
            categoryClicked = true;
        }

        // Extra custom categories placed cleanly on their own row so Row 2 never overflows
        for (size_t ei = 0; ei < extraCats.size(); ++ei) {
            if (ei > 0) {
                ui.same_line(0.0f, layout.sp_small);
            }
            const std::string& extraCat = extraCats[ei];
            const std::string btnLbl = extraCat + "##cat_ex_" + extraCat;
            const bool active = (g_ui.catBucket == CategoryBucket::Extra && g_ui.extraCategory == extraCat);
            if (ChipButton(ui, btnLbl.c_str(), active)) {
                g_ui.catBucket = CategoryBucket::Extra;
                g_ui.extraCategory = extraCat;
                categoryClicked = true;
            }
        }

        if (categoryClicked) {
            rows = buildRows();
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
                ui.text_colored(&kColMuted, "%s", ru ? "Нет скинов в этой категории" : "No skins in this category");
            }
            for (const OutfitRow& row : rows) {
                const bool isSelected = (row.index == displayActiveIdx);
                const std::string displayName = GetOutfitDisplayName(row.index, ctx.catalog, ru);

                char idBuf[48]{};
                _snprintf_s(idBuf, sizeof(idBuf), _TRUNCATE, "outfit_%d", row.index);
                if (ui.push_id_str) {
                    ui.push_id_str(idBuf);
                }

                char labelBuf[256]{};
                if (row.isVanilla) {
                    _snprintf_s(labelBuf, sizeof(labelBuf), _TRUNCATE, "%s[V%d] %s",
                                isSelected ? "> " : "  ", row.index + 1, displayName.c_str());
                } else {
                    const int num = row.index - kVanillaOutfitCount + 1;
                    _snprintf_s(labelBuf, sizeof(labelBuf), _TRUNCATE, "%s#%02d  %s",
                                isSelected ? "> " : "  ", num, displayName.c_str());
                }

                const uint32_t colN = isSelected ? PackCol(42, 134, 88, 245) : PackCol(34, 41, 53, 225);
                const uint32_t colH = isSelected ? PackCol(54, 160, 108, 255) : PackCol(54, 66, 84, 245);
                const uint32_t colA = isSelected ? PackCol(30, 106, 68, 255) : PackCol(28, 34, 44, 255);

                // Full dynamic inner width (-1.0f) and native ImGui auto-height (0.0f) — never vertically sliced!
                if (StyledButton(ui, labelBuf, colN, colH, colA, -1.0f, 0.0f)) {
                    if (ctx.on_select_outfit) {
                        ctx.on_select_outfit(ctx.user, row.index, true);
                    }
                }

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
        if (StyledButton(ui, ru ? "< Пред##dtcs_prev" : "< Prev##dtcs_prev",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         0.0f, 0.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 0) {
                const int nextIdx = (displayActiveIdx - 1 + totalOutfits) % totalOutfits;
                ctx.on_select_outfit(ctx.user, nextIdx, true);
            }
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "След >##dtcs_next" : "Next >##dtcs_next",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         0.0f, 0.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 0) {
                const int nextIdx = (displayActiveIdx + 1) % totalOutfits;
                ctx.on_select_outfit(ctx.user, nextIdx, true);
            }
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "Случайный##dtcs_rnd" : "Random##dtcs_rnd",
                         PackCol(124, 86, 38, 235), PackCol(156, 110, 50, 250), PackCol(98, 66, 28, 255),
                         0.0f, 0.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 1) {
                int pick = static_cast<int>(NextRand() % static_cast<uint32_t>(totalOutfits));
                if (pick == displayActiveIdx) {
                    pick = (pick + 1) % totalOutfits;
                }
                ctx.on_select_outfit(ctx.user, pick, true);
            }
        }
        ui.same_line(0.0f, layout.sp_small);
        if (StyledButton(ui, ru ? "Ваниль##dtcs_van" : "Vanilla##dtcs_van",
                         PackCol(74, 78, 90, 235), PackCol(96, 102, 118, 250), PackCol(56, 60, 70, 255),
                         0.0f, 0.0f)) {
            if (ctx.on_select_outfit) {
                ctx.on_select_outfit(ctx.user, 0, true);
            }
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

        // Footer hints: keyboard navigation + 3rd-person view
        ui.text_colored(
            &kColMuted,
            "%s",
            ru ? "Up/Dn: скин | Left/Right: фильтр | R: случ. | Esc: закрыть"
               : "Up/Down: skin | Left/Right: filter | R: random | Esc: close"
        );
        ui.text_colored(
            &kColGreen,
            "%s",
            ru ? "Нажмите C/V (вне Гардероба) для вида от 3-го лица"
               : "Press C/V (outside Wardrobe) for 3rd-person view"
        );
    }
    ui.end();
    ui.pop_style_color(3);
}

} // namespace dtcs::ui
