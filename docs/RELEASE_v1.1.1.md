# Dirt Town: Character Skins Pack `v1.1.1`

**UI Hotfix — Adaptive HiDPI / 4K Font-Scaled `F8` Wardrobe, Native Auto-Height Skin Rows & User-Resizable Window · Dirt Town (`AppID 5275590`, `staging4`)**

## What's Fixed in `v1.1.1` (EN)

- **Adaptive HiDPI / 4K `F8` Wardrobe Panel (`src/wardrobe_ui.{h,cpp}`):**
  - Fixed vertically sliced skin rows and quick-action buttons on 1440p, 4K, and high UI-scale displays: removed hardcoded `26 px` button heights and switched all 44 outfit rows to full dynamic inner width (`-1.0f`) with native Dear ImGui auto-height (`0.0f`), and all quick-action buttons (`< Prev`, `Next >`, `Random`, `Vanilla`) and the header `X` close button to native auto-sizing.
  - Replaced hardcoded `460×572` panel dimensions with dynamic font-metric layout (`ComputeWardrobeLayout`) measured directly via `CalcTextSize` and `DisplaySize` across header, active skin name (including longest custom outfit names), category filter rows, settings row, and footer hints.
  - **User-Resizable Window:** Removed `ImGuiWindowFlags_NoResize`, added a dynamic negative-Y scrollable outfit list (with guaranteed `>= 3.5`-row fallback on cramped viewports and safety horizontal scrollbar on manual narrowing), and preserved manual window position/size across frames (`FirstUseEver`) while automatically re-anchoring on display, UI-scale, or EN↔RU language changes.
- **Zero asset changes:** All **40 procedural 3D outfits** (120 `.skin` meshes + 320 `1024×1024` RGB PNGs) remain unchanged; updating `dxgi.dll` alone applies the fix (and `DirtTownModInstaller.bat` updates cleanly in 1 click).

### Install / Update
- **Recommended (1-click):** Run **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — verifies `staging4`, checks SHA-256, backs up saves, and preserves `character_skins_config.toml`.
- **Manual:** Switch Dirt Town to **`staging4`**, download `DirtTownCharacterSkins-v1.1.1-win64.zip`, and copy **`dxgi.dll`** (and `character_skins/` if installing fresh) next to `dirttown.exe`.

---

## Что исправлено в `v1.1.1` (RU)

- **Адаптивная HiDPI / 4K вёрстка Гардероба `F8` (`src/wardrobe_ui.{h,cpp}`):**
  - Исправлена вертикальная обрезка строк списка скинов и нижних кнопок на 1440p, 4K и крупном масштабе интерфейса: убрана жёсткая высота `26 px`, все 44 строки скинов переведены на полную динамическую ширину (`-1.0f`) и нативную авто-высоту ImGui (`0.0f`), а кнопки быстрого переключения (`< Пред`, `След >`, `Случайный`, `Ваниль`) и кнопка закрытия `X` — на нативный авто-размер.
  - Заменены жёсткие размеры окна `460×572` на динамический расчёт от реальных метрик шрифта (`CalcTextSize`) и экрана (`DisplaySize`) с учётом заголовка, самых длинных названий образов, вкладок категорий со счётчиками, настроек языка/клавиши и подсказок.
  - **Ручной ресайз мышью:** снят флаг `NoResize`, список скинов динамически растягивается по высоте окна (с гарантированным минимумом `>= 3.5` строки на тесных экранах), ручной размер и позиция сохраняются между кадрами (`FirstUseEver`) и автоматически подстраиваются при смене разрешения, UI-масштаба или языка `EN ↔ RU`.
- **Ассеты без изменений:** все **40 процедурных 3D-образов** (`120` `.skin` + `320` PNG) остались прежними; для обновления достаточно обновить `dxgi.dll` (или запустить `DirtTownModInstaller.bat`).

### Техническая проверка
- **PE и совместимость:** строго **`KERNEL32.dll`-only** импорты + **20/20** динамических MASM x64 трамплинов `dxgi.dll` (Win10 & Win11, без работы в `DllMain`).
- **Автотесты:** **7/7 PASS** (`ctest 1/1`, **26/26** живых AOB + `--skip-game-exe`, включая `Test 7` по HiDPI/4K-масштабированию и авто-высоте всех 44 строк).
- **Независимый аудит:** 2 раунда (`ui-critic`, верификация ImGui `1.92.9` по `dirttown.exe`) → **`VERDICT: PASS`**.

> Check `SHA256SUMS.txt` and GitHub's **SLSA Build Provenance** attestation attached to this release.

Copyright (c) 2026 druidqwerty. MIT License.
