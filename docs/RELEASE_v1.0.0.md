[![Support on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/baec6e08084ca067fe44e9e6da0fde03a704ab43/docs/banner.png)](https://boosty.to/lrgpp)

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

# Dirt Town: Character Skins Pack `v1.0.0`

Initial public release of **20 procedural 3D character outfits** + native **`F8` RU/EN Wardrobe** for **Dirt Town `0.2.0` (`staging4`)**.

## Highlights
- **20 distinct 3D crew outfits** across 4 categories (*Construction*, *Heavy Machinery*, *Specialist*, *Expedition*), including 60 `DIGS` v2 rigged `.skin` meshes (separate summer/winter clearances) and 160 `1024×1024` PBR-baked workwear textures (`221` files in `character_skins/`).
- **In-game `F8` Wardrobe (RU/EN):** live outfit switching, category filters, configurable hotkey (`F7..F10`), toast feedback, and atomic persistence in `character_skins_config.toml`.
- **Safe `dxgi.dll` proxy (`KERNEL32.dll`-only static imports):** never modifies `data.pack` or save files; verified running alongside `VERSION.dll` (**Mod Economy v1.2.0**) and `WINMM.dll` (**Dirt Town Radio v0.3.0**) with 0 crashes and 25/25 Save-Guard SHA-256 verification.
- **Public CI Build + SLSA Build Provenance:** built automatically on GitHub Actions (`windows-latest`), verified by offline unit tests & PE table checks, and published with `SHA256SUMS.txt` and `actions/attest-build-provenance@v2`.

## Quick Install
1. Switch **Dirt Town** to the **`staging4`** beta branch in Steam.
2. Extract **`dxgi.dll`** and the **`character_skins/`** folder next to **`dirttown.exe`** (or install in 1 click using **Dirt Town Mod Installer**).
3. Launch Dirt Town and press **`F8`** to open the Wardrobe.

---

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

Первый публичный релиз **20 процедурных 3D-скинов персонажей** и внутриигрового **Гардероба по `F8` (RU/EN)** для **Dirt Town `0.2.0` (`staging4`)**.

- **20 уникальных 3D-образов** (Стройка, Тяжёлая техника, Специалисты, Экспедиция): 60 `.skin`-мешей (`DIGS` v2 с раздельными летними/зимними зазорами) и 160 текстур `1024×1024` PNG.
- **Безопасный прокси `dxgi.dll` (импорт строго `KERNEL32.dll`):** не меняет `data.pack` и сейвы, протестирован вживую вместе с `VERSION.dll` (**Mod Economy**) и `WINMM.dll` (**Dirt Town Radio**) — 0 крашей, Save-Guard 25/25.
- **Установка:** переключите игру на ветку **`staging4`** и распакуйте `dxgi.dll` + папку `character_skins/` рядом с `dirttown.exe` (либо установите в 1 клик через **Dirt Town Mod Installer**).

Copyright (c) 2026 druidqwerty. MIT License.
