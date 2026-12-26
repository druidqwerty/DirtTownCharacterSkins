Title / Заголовок: Dirt Town: Character Skins Pack (20 3D Crew Outfits + F8 Wardrobe) / Набор скинов персонажей Dirt Town (20 3D-образов + Гардероб F8)

---

## English

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.0.1`)** adds **20 distinct procedural 3D crew outfits** matching Dirt Town's realistic industrial, construction, heavy-machinery, quarry, rescue, and expedition vibe — complete with an in-game **RU/EN Wardrobe (`F8`)** with full mouse-cursor & keyboard controls and full compatibility with **Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)** on Windows 10 & Windows 11.

> **Required Game Build (`Staging 4`):** Requires the latest **`staging4`** test branch in Steam (`Dirt Town` → `Properties...` → `Game Versions & Betas` → `staging4`).

### Key Features
- **20 unique 3D outfits across 4 categories:**
  - **Construction (5):** Site Foreman, Road Crew Hi-Vis, Site Engineer, Concrete Crew, Timber Carpenter.
  - **Heavy Machinery (6):** Excavator Operator, Haul Trucker, Quarry Miner, Tower Crane Rigger, Diesel Mechanic, Drill Rig Roughneck.
  - **Specialist (5):** Heavy Welder, Emergency Rescue, Blasting Specialist, High-Voltage Tech, Site Paramedic.
  - **Expedition (4):** Timber Logger, Land Surveyor, Arctic Convoy, Backcountry Scout.
- **100% original procedural 3D assets (no neural-network art, no vanilla files redistributed):** 60 rigged `.skin` (`DIGS` v2) meshes with separate summer & winter gear clearances and 160 `1024×1024` PBR-baked workwear textures built by Blender + Python scripts. All 4 vanilla outfits stay untouched.
- **In-Game `F8` Wardrobe (EN / RU):** live outfit switching, category filters, automatic mouse-cursor unlock plus full keyboard navigation (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), configurable hotkey (`F7..F10`), toast notifications, and atomic saving to `character_skins_config.toml`.
- **Save-Guard & Co-op safe:** patches in memory only (never modifies `data.pack` or saves), tested running alongside `VERSION.dll` (**Mod Economy**) and `WINMM.dll` (**Dirt Town Radio**).
- **Minimal, Win10/Win11-safe & Open Source (`dxgi.dll`):** imports strictly `KERNEL32.dll` only, dynamically resolves all 20 `dxgi` exports from `System32` via MASM x64 trampolines (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) with zero heavy work inside `DllMain`, and is publicly built on GitHub Actions with `SHA256SUMS.txt` and SLSA Build Provenance.

### Quick Install
- **Easiest (1-click):** Install via **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** with SHA-256 verification, `staging4` check, and automatic save backups.
- **Manual (GitHub Releases):** Download the release ZIP, copy `dxgi.dll` and the `character_skins/` folder next to `dirttown.exe`, and press `F8` in-game.

- **GitHub (source, releases & SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
- **CI `v1.0.1` SHA-256 (`dxgi.dll`):** `0B604B4B511F536F344B005FA20BA4B26F6B6BF4AED978C3B38ABF1A5E95F0FC` *(unsigned proxy DLLs may occasionally trigger generic AV heuristics; full proxy source is open in `src/dxgi_proxy.cpp`)*.

Copyright (c) 2026 druidqwerty. MIT License.

---

## Русский

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.0.1`)** добавляет **20 уникальных 3D-образов персонажей** в реалистичном стиле Dirt Town (стройка, тяжёлая техника, карьер, спасатели и экспедиция) — со встроенным **Гардеробом по `F8` (RU / EN)** с рабочим курсором мыши и управлением с клавиатуры, и полной совместимостью с **Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)** на Windows 10 и Windows 11.

> **Обязательный билд игры («Staging 4»):** требуется последняя тестовая ветка **`staging4`** в Steam (`Dirt Town` → `Свойства...` → `Версии и бета-версии` → `staging4`).

### Основные возможности
- **20 уникальных 3D-скинов в 4 категориях:**
  - **Стройка (5):** Строитель-монтажник, Дорожный рабочий, Главный инженер, Специалист по бетону, Мастер-плотник.
  - **Тяжёлая техника (6):** Оператор экскаватора, Водитель самосвала, Шахтёр-проходчик, Крановщик-высотник, Механик тяжёлой техники, Буровик.
  - **Специалисты (5):** Сварщик-металлург, Пожарный-спасатель, Подрывник карьера, Электрик подстанции, Полевой фельдшер.
  - **Экспедиция (4):** Лесоруб-вальщик, Геодезист-топограф, Арктический водитель, Экспедиционник.
- **100% оригинальные процедурные 3D-ассеты (без нейросетей и без файлов игры):** 60 мешей `.skin` (`DIGS` v2) с раздельными летними и зимними зазорами и 160 текстур спецодежды `1024×1024` PNG, сгенерированных скриптами Blender + Python. Все 4 ванильных скина сохранены.
- **Гардероб в игре (`F8`, RU / EN):** переключение скинов на лету, фильтры по категориям, автоматическая разблокировка курсора мыши и полная навигация с клавиатуры (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), настройка клавиши (`F7..F10`), уведомления и атомарное сохранение в `character_skins_config.toml`.
- **Безопасно для сохранений и коопа:** работает строго в памяти (не меняет `data.pack` и сейвы), проверен вместе с `VERSION.dll` (**Mod Economy**) и `WINMM.dll` (**Dirt Town Radio**).
- **Минимализм, совместимость Win10/Win11 и открытый код (`dxgi.dll`):** импортирует строго только `KERNEL32.dll`, динамически разрешает все 20 экспортов `dxgi` из `System32` через MASM x64 трамплины (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) без тяжёлых операций в `DllMain`, собирается публично в GitHub Actions с `SHA256SUMS.txt` и SLSA Build Provenance.

### Быстрая установка
- **Проще всего (в 1 клик):** через **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — с проверкой SHA-256, контролем ветки `staging4` и авто-бэкапом сейвов.
- **Вручную (GitHub Releases):** скачайте ZIP релиза, скопируйте `dxgi.dll` и папку `character_skins/` рядом с `dirttown.exe` и нажмите `F8` в игре.

- **GitHub (исходный код, релизы и SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
- **SHA-256 CI-сборки `v1.0.1` (`dxgi.dll`):** `0B604B4B511F536F344B005FA20BA4B26F6B6BF4AED978C3B38ABF1A5E95F0FC` *(неподписанные прокси-DLL иногда вызывают общие эвристики антивирусов; весь исходник прокси открыт в `src/dxgi_proxy.cpp`)*.

Copyright (c) 2026 druidqwerty. Лицензия MIT.
