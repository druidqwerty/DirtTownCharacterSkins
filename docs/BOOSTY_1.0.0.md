Title / Заголовок: Dirt Town: Character Skins Pack (40 3D Crew Outfits + F8 Wardrobe) / Набор скинов персонажей Dirt Town (40 3D-образов + Гардероб F8)

---

## English

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.1.2`)** adds **40 distinct procedural 3D crew outfits** matching Dirt Town's realistic industrial, construction, heavy-machinery, quarry, rescue, and expedition vibe — complete with an adaptive HiDPI/4K resizable in-game **RU/EN Wardrobe (`F8`)** with category counters, full mouse-cursor & keyboard controls, co-op guest self-avatar support, and full compatibility with **Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)** on Windows 10 & Windows 11.

> **Required Game Build (`Staging 4`):** Requires the latest **`staging4`** test branch in Steam (`Dirt Town` → `Properties...` → `Game Versions & Betas` → `staging4`).

### Key Features
- **40 unique 3D outfits across 4 categories:**
  - **Construction (10):** Site Foreman, Road Crew Hi-Vis, Site Engineer, Concrete Crew, Timber Carpenter, Asphalt Paver, Structural Ironworker, Master Mason, Industrial Painter, Pipefitter.
  - **Heavy Machinery (11):** Excavator Operator, Haul Trucker, Quarry Miner, Tower Crane Rigger, Diesel Mechanic, Drill Rig Roughneck, Dozer Operator, Heavy Haul Escort, Fuel Tanker Driver, Motor Grader Op, Heavy Lift Chief.
  - **Specialist (10):** Heavy Welder, Emergency Rescue, Blasting Specialist, High-Voltage Tech, Site Paramedic, Hazmat Responder, Hydraulic Specialist, Mine Rescue, Quarry Security, Site Geologist.
  - **Expedition (9):** Timber Logger, Land Surveyor, Arctic Convoy, Backcountry Scout, Swamp Recovery, Taiga Forester, Alpine Climber, Desert Convoy, Night Shift Ops.
- **100% original procedural 3D assets (no neural-network art, no vanilla files redistributed):** **120 rigged `.skin`** (`DIGS` v2) meshes with separate summer & winter gear clearances and **320 `1024×1024`** PBR-baked workwear textures built by Blender + Python scripts. All 4 vanilla outfits stay untouched (**44 total**).
- **In-Game `F8` Wardrobe (EN / RU):** live outfit switching, category filters with live counts, automatic mouse-cursor unlock plus full keyboard navigation (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), configurable hotkey (`F7..F10`), toast notifications, and atomic saving to `character_skins_config.toml`.
- **Save-Guard & Co-op safe:** patches in memory only (never modifies `data.pack` or saves), tested running alongside `VERSION.dll` (**Mod Economy**) and `WINMM.dll` (**Dirt Town Radio**).
- **Minimal, Win10/Win11-safe & Open Source (`dxgi.dll`):** imports strictly `KERNEL32.dll` only, dynamically resolves all 20 `dxgi` exports from `System32` via MASM x64 trampolines (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) with zero heavy work inside `DllMain`, and is publicly built on GitHub Actions with `SHA256SUMS.txt` and SLSA Build Provenance.

### Quick Install
- **Easiest (1-click):** Install via **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** with SHA-256 verification, `staging4` check, and automatic save backups.
- **Manual (GitHub Releases):** Download the release ZIP, copy `dxgi.dll` and the `character_skins/` folder next to `dirttown.exe`, and press `F8` in-game.

- **GitHub (source, releases & SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
- **CI `v1.1.2` SHA-256 (`dxgi.dll`):** `5D12FE9490CEED9542F04B229A05058888D907508C8EF82097EFF12CE22848B9` *(unsigned proxy DLLs may occasionally trigger generic AV heuristics; full proxy source is open in `src/dxgi_proxy.cpp`)*.

Copyright (c) 2026 druidqwerty. MIT License.

---

## Русский

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.1.2`)** добавляет **40 уникальных 3D-образов персонажей** в реалистичном стиле Dirt Town (стройка, тяжёлая техника, карьер, спасатели и экспедиция) — со встроенным адаптивным под HiDPI/4K **Гардеробом по `F8` (RU / EN)** с ресайзом и счётчиками категорий, рабочим курсором мыши и управлением с клавиатуры, корректным выбором скина как у хоста, так и у гостя в кооперативе, и полной совместимостью с **Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)** на Windows 10 и Windows 11.

> **Обязательный билд игры («Staging 4»):** требуется последняя тестовая ветка **`staging4`** в Steam (`Dirt Town` → `Свойства...` → `Версии и бета-версии` → `staging4`).

### Основные возможности
- **40 уникальных 3D-скинов в 4 категориях:**
  - **Стройка (10):** Строитель-монтажник, Дорожный рабочий, Главный инженер, Специалист по бетону, Мастер-плотник, Асфальтоукладчик, Монтажник металлоконструкций, Каменщик-облицовщик, Промышленный маляр, Монтажник трубопроводов.
  - **Тяжёлая техника (11):** Оператор экскаватора, Водитель самосвала, Шахтёр-проходчик, Крановщик-высотник, Механик тяжёлой техники, Буровик, Бульдозерист, Сопровождение негабарита, Водитель бензовоза, Грейдерист, Бригадир тяжёлого крана.
  - **Специалисты (10):** Сварщик-металлург, Пожарный-спасатель, Подрывник карьера, Электрик подстанции, Полевой фельдшер, Специалист химзащиты, Мастер-гидравлик, Горноспасатель, Охрана карьера, Инженер-геолог.
  - **Экспедиция (9):** Лесоруб-вальщик, Геодезист-топограф, Арктический водитель, Экспедиционник, Эвакуатор болот, Таёжный егерь, Горный альпинист, Водитель пустыни, Ночная смена.
- **100% оригинальные процедурные 3D-ассеты (без нейросетей и без файлов игры):** **120 мешей `.skin`** (`DIGS` v2) с раздельными летними и зимними зазорами и **320 текстур** спецодежды `1024×1024` PNG, сгенерированных скриптами Blender + Python. Все 4 ванильных скина сохранены (**всего 44**).
- **Гардероб в игре (`F8`, RU / EN):** переключение скинов на лету, фильтры категорий со счётчиками, автоматическая разблокировка курсора мыши и полная навигация с клавиатуры (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), настройка клавиши (`F7..F10`), уведомления и атомарное сохранение в `character_skins_config.toml`.
- **Безопасно для сохранений и коопа:** работает строго в памяти (не меняет `data.pack` и сейвы), проверен вместе с `VERSION.dll` (**Mod Economy**) и `WINMM.dll` (**Dirt Town Radio**).
- **Минимализм, совместимость Win10/Win11 и открытый код (`dxgi.dll`):** импортирует строго только `KERNEL32.dll`, динамически разрешает все 20 экспортов `dxgi` из `System32` через MASM x64 трамплины (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) без тяжёлых операций в `DllMain`, собирается публично в GitHub Actions с `SHA256SUMS.txt` и SLSA Build Provenance.

### Быстрая установка
- **Проще всего (в 1 клик):** через **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — с проверкой SHA-256, контролем ветки `staging4` и авто-бэкапом сейвов.
- **Вручную (GitHub Releases):** скачайте ZIP релиза, скопируйте `dxgi.dll` и папку `character_skins/` рядом с `dirttown.exe` и нажмите `F8` в игре.

- **GitHub (исходный код, релизы и SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
- **SHA-256 CI-сборки `v1.1.2` (`dxgi.dll`):** `5D12FE9490CEED9542F04B229A05058888D907508C8EF82097EFF12CE22848B9` *(неподписанные прокси-DLL иногда вызывают общие эвристики антивирусов; весь исходник прокси открыт в `src/dxgi_proxy.cpp`)*.

Copyright (c) 2026 druidqwerty. Лицензия MIT.
