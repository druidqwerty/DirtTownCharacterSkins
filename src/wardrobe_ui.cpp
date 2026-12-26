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

constexpr int kCondFirstUseEver   = 4;
constexpr int kChildFlagsBorders  = 1 << 0;
constexpr int kHoveredDefault     = 0;

constexpr int kWardrobeWindowFlags =
    (1 << 0)  | // NoTitleBar (custom clean header with close button)
    (1 << 1)  | // NoResize
    (1 << 8)  | // NoSavedSettings
    (1 << 12);  // NoFocusOnAppearing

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

void TogglePanel() {
    g_ui.open = !g_ui.open;
}

void SetPanelOpen(bool open) {
    g_ui.open = open;
}

bool IsPanelOpen() {
    return g_ui.open;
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

    const float panelW = (std::min)(460.0f, dispSize.x - 32.0f);
    const float panelH = (std::min)(572.0f, dispSize.y - 48.0f);
    const PodVec2 initPos{ (std::max)(16.0f, dispSize.x - panelW - 24.0f), 64.0f };
    const PodVec2 pivot{ 0.0f, 0.0f };
    const PodVec2 winSize{ panelW, panelH };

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

    ui.set_next_window_pos(&initPos, kCondFirstUseEver, &pivot);
    ui.set_next_window_size(&winSize, kCondFirstUseEver);

    ui.push_style_color_u32(kColWindowBg, PackCol(16, 21, 30, 238));
    ui.push_style_color_u32(kColChildBg, PackCol(22, 28, 39, 225));
    ui.push_style_color_u32(kColBorder, PackCol(66, 152, 198, 225));

    if (ui.begin("##dtcs_wardrobe_panel", nullptr, kWardrobeWindowFlags)) {
        // Header row: title + close button
        char titleBuf[160]{};
        if (ru) {
            _snprintf_s(titleBuf, sizeof(titleBuf), _TRUNCATE, "Гардероб (%d скинов)", customCount);
        } else {
            _snprintf_s(titleBuf, sizeof(titleBuf), _TRUNCATE, "Wardrobe (%d Skins)", customCount);
        }
        ui.text_colored(&kColGold, "%s", titleBuf);
        ui.same_line(panelW - 46.0f, 0.0f);
        if (StyledButton(ui, "X##dtcs_close",
                         PackCol(156, 48, 48, 235), PackCol(190, 62, 62, 250), PackCol(124, 34, 34, 255),
                         28.0f, 0.0f)) {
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

        bool categoryClicked = false;
        if (ChipButton(ui, catAllBuf, g_ui.catBucket == CategoryBucket::All)) {
            g_ui.catBucket = CategoryBucket::All;
            categoryClicked = true;
        }
        ui.same_line(0.0f, 5.0f);
        if (ChipButton(ui, catConBuf, g_ui.catBucket == CategoryBucket::Construction)) {
            g_ui.catBucket = CategoryBucket::Construction;
            categoryClicked = true;
        }
        ui.same_line(0.0f, 5.0f);
        if (ChipButton(ui, catMchBuf, g_ui.catBucket == CategoryBucket::Machinery)) {
            g_ui.catBucket = CategoryBucket::Machinery;
            categoryClicked = true;
        }

        if (ChipButton(ui, catSrvBuf, g_ui.catBucket == CategoryBucket::Services)) {
            g_ui.catBucket = CategoryBucket::Services;
            categoryClicked = true;
        }
        ui.same_line(0.0f, 5.0f);
        if (ChipButton(ui, catExpBuf, g_ui.catBucket == CategoryBucket::Expedition)) {
            g_ui.catBucket = CategoryBucket::Expedition;
            categoryClicked = true;
        }
        ui.same_line(0.0f, 5.0f);
        if (ChipButton(ui, catVanBuf, g_ui.catBucket == CategoryBucket::Vanilla)) {
            g_ui.catBucket = CategoryBucket::Vanilla;
            categoryClicked = true;
        }

        // Extra custom categories not mapped to the 4 standard buckets
        for (const std::string& extraCat : extraCats) {
            ui.same_line(0.0f, 5.0f);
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

        // Scrollable outfit list
        const float listH = (std::max)(180.0f, panelH - 248.0f);
        const bool hasChild = (ui.begin_child != nullptr && ui.end_child != nullptr);
        bool listVisible = true;
        if (hasChild) {
            const PodVec2 childSz{ 0.0f, listH };
            listVisible = ui.begin_child("##dtcs_skins_scroll", &childSz, kChildFlagsBorders, 0);
        }

        if (listVisible) {
            const float itemW = panelW - 44.0f;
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

                if (StyledButton(ui, labelBuf, colN, colH, colA, itemW, 26.0f)) {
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

        // Quick action row: Prev / Next / Random / Vanilla
        const float qBtnW = (panelW - 44.0f) * 0.25f;
        if (StyledButton(ui, ru ? "< Пред##dtcs_prev" : "< Prev##dtcs_prev",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         qBtnW, 26.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 0) {
                const int nextIdx = (displayActiveIdx - 1 + totalOutfits) % totalOutfits;
                ctx.on_select_outfit(ctx.user, nextIdx, true);
            }
        }
        ui.same_line(0.0f, 5.0f);
        if (StyledButton(ui, ru ? "След >##dtcs_next" : "Next >##dtcs_next",
                         PackCol(46, 86, 128, 235), PackCol(60, 108, 158, 250), PackCol(34, 66, 100, 255),
                         qBtnW, 26.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 0) {
                const int nextIdx = (displayActiveIdx + 1) % totalOutfits;
                ctx.on_select_outfit(ctx.user, nextIdx, true);
            }
        }
        ui.same_line(0.0f, 5.0f);
        if (StyledButton(ui, ru ? "Случайный##dtcs_rnd" : "Random##dtcs_rnd",
                         PackCol(124, 86, 38, 235), PackCol(156, 110, 50, 250), PackCol(98, 66, 28, 255),
                         qBtnW, 26.0f)) {
            if (ctx.on_select_outfit && totalOutfits > 1) {
                int pick = static_cast<int>(NextRand() % static_cast<uint32_t>(totalOutfits));
                if (pick == displayActiveIdx) {
                    pick = (pick + 1) % totalOutfits;
                }
                ctx.on_select_outfit(ctx.user, pick, true);
            }
        }
        ui.same_line(0.0f, 5.0f);
        if (StyledButton(ui, ru ? "Ваниль##dtcs_van" : "Vanilla##dtcs_van",
                         PackCol(74, 78, 90, 235), PackCol(96, 102, 118, 250), PackCol(56, 60, 70, 255),
                         qBtnW - 4.0f, 26.0f)) {
            if (ctx.on_select_outfit) {
                ctx.on_select_outfit(ctx.user, 0, true);
            }
        }

        // Settings row: Language + Hotkey
        if (ctx.config) {
            ui.text_colored(&kColMuted, "%s", ru ? "Язык:" : "Lang:");
            ui.same_line(0.0f, 6.0f);
            auto setLang = [&](const char* code) {
                ctx.config->language = code;
                if (ctx.on_config_changed) {
                    ctx.on_config_changed(ctx.user);
                }
            };
            if (ChipButton(ui, "AUTO##dtcs_la", ctx.config->language == "auto")) setLang("auto");
            ui.same_line(0.0f, 3.0f);
            if (ChipButton(ui, "RU##dtcs_lru", ctx.config->language == "ru")) setLang("ru");
            ui.same_line(0.0f, 3.0f);
            if (ChipButton(ui, "EN##dtcs_len", ctx.config->language == "en")) setLang("en");

            ui.same_line(0.0f, 12.0f);
            ui.text_colored(&kColMuted, "%s", ru ? "Клавиша:" : "Key:");
            ui.same_line(0.0f, 5.0f);
            auto setKey = [&](const char* keyName) {
                ctx.config->toggle_key = keyName;
                if (ctx.on_config_changed) {
                    ctx.on_config_changed(ctx.user);
                }
            };
            const std::string curKey = NormalizeToggleKey(ctx.config->toggle_key);
            if (ChipButton(ui, "F7##dtcs_k7", curKey == "F7")) setKey("F7");
            ui.same_line(0.0f, 3.0f);
            if (ChipButton(ui, "F8##dtcs_k8", curKey == "F8")) setKey("F8");
            ui.same_line(0.0f, 3.0f);
            if (ChipButton(ui, "F9##dtcs_k9", curKey == "F9")) setKey("F9");
            ui.same_line(0.0f, 3.0f);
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
