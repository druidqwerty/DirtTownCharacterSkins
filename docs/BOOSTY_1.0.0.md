Title / Заголовок: Dirt Town: Character Skins Pack (40 3D Crew Outfits + F8 Wardrobe) / Набор скинов персонажей Dirt Town (40 3D-образов + Гардероб F8)

---

## English

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.2.2`)** adds **40 distinct procedural 3D crew outfits** matching Dirt Town's realistic industrial, construction, heavy-machinery, quarry, rescue, and expedition vibe — complete with an adaptive HiDPI/4K resizable in-game **RU/EN Wardrobe (`F8`)** with category counters, full mouse-cursor & keyboard controls, **full bidirectional co-op skin sync (`0x7D`)** so hosts and friends see each other's skins live, and full compatibility with **Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)** on Windows 10 & Windows 11.

> **Required Game Build (`Staging 5`):** Requires the **`staging5`** test branch in Steam (`0.2.0 d92831bb5c11`, build `27700264`; `Dirt Town` → `Properties...` → `Game Versions & Betas` → `staging5`).

### Key Features
- Buttons, arrows and random selection stay in the current category. Release held keys after switching back to the game.
- **40 unique 3D outfits across 4 categories:**
  - **Construction (10):** Site Foreman, Road Crew Hi-Vis, Site Engineer, Concrete Crew, Timber Carpenter, Asphalt Paver, Structural Ironworker, Master Mason, Industrial Painter, Pipefitter.
  - **Heavy Machinery (11):** Excavator Operator, Haul Trucker, Quarry Miner, Tower Crane Rigger, Diesel Mechanic, Drill Rig Roughneck, Dozer Operator, Heavy Haul Escort, Fuel Tanker Driver, Motor Grader Op, Heavy Lift Chief.
  - **Specialist (10):** Heavy Welder, Emergency Rescue, Blasting Specialist, High-Voltage Tech, Site Paramedic, Hazmat Responder, Hydraulic Specialist, Mine Rescue, Quarry Security, Site Geologist.
  - **Expedition (9):** Timber Logger, Land Surveyor, Arctic Convoy, Backcountry Scout, Swamp Recovery, Taiga Forester, Alpine Climber, Desert Convoy, Night Shift Ops.
- **100% original procedural 3D assets (no neural-network art, no vanilla files redistributed):** **120 rigged `.skin`** (`DIGS` v2) meshes with separate summer & winter gear clearances and **320 `1024×1024`** PBR-baked workwear textures built by Blender + Python scripts. All 4 vanilla outfits stay untouched (**44 total**).
- **In-Game `F8` Wardrobe (EN / RU):** live outfit switching, category filters with live counts, automatic mouse-cursor unlock plus full keyboard navigation (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), configurable hotkey (`F7..F10`), toast notifications, and atomic saving to `character_skins_config.toml`.
- **Save-Guard & Full Co-op Skin Sync (`v1.2.0+`):** patches in memory only (never modifies `data.pack` or saves); when Host and Guests run `v1.2.0+`, everyone sees each other's chosen skins live on foot and in vehicles over CRC32-verified opcode `0x7D` (zero `0x7D` traffic sent to vanilla guests), tested alongside `VERSION.dll` (**Mod Economy**) and `WINMM.dll` (**Dirt Town Radio**).
- **Minimal, Win10/Win11-safe & Open Source (`dxgi.dll`):** imports strictly `KERNEL32.dll` only, dynamically resolves all 20 `dxgi` exports from `System32` via MASM x64 trampolines (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) with zero heavy work inside `DllMain`, and is publicly built on GitHub Actions with `SHA256SUMS.txt` and SLSA Build Provenance.

### Quick Install
- **Easiest (1-click):** Install via **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** with SHA-256 verification, `staging5` check, and automatic save backups.
- **Manual (GitHub Releases):** Download the release ZIP, copy `dxgi.dll` and the `character_skins/` folder next to `dirttown.exe`, and press `F8` in-game.

- **GitHub (source, releases & SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
**Save-Guard:** safe to add to or remove from existing saves. Close the game and remove only this mod’s `dxgi.dll` and `character_skins/`. Check SHA-256 against the release `SHA256SUMS.txt`. Unsigned DLLs can trigger heuristic warnings. [VirusTotal](https://www.virustotal.com/gui/home/search) · [Dirt Town: Fast Load](https://steamcommunity.com/sharedfiles/filedetails/?id=3864281015)

Copyright (c) 2026 druidqwerty. MIT License.

---

## Русский

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack (`v1.2.2`)** добавляет **40 уникальных 3D-образов персонажей** в реалистичном стиле Dirt Town (стройка, тяжёлая техника, карьер, спасатели и экспедиция) — со встроенным адаптивным под HiDPI/4K **Гардеробом по `F8` (RU / EN)** с ресайзом и счётчиками категорий, рабочим курсором мыши и управлением с клавиатуры, **полной двусторонней синхронизацией скинов в кооперативе (`0x7D`)** (хост и друзья видят скины друг друга в реальном времени) и полной совместимостью с **Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)** на Windows 10 и Windows 11.

> **Обязательный билд игры («Staging 5»):** требуется тестовая ветка **`staging5`** в Steam (`0.2.0 d92831bb5c11`, build `27700264`; `Dirt Town` → `Свойства...` → `Версии и бета-версии` → `staging5`).

### Основные возможности
- Кнопки, стрелки и случайный выбор работают в текущей категории. При возврате в игру отпустите зажатые клавиши.
- **40 уникальных 3D-скинов в 4 категориях:**
  - **Стройка (10):** Строитель-монтажник, Дорожный рабочий, Главный инженер, Специалист по бетону, Мастер-плотник, Асфальтоукладчик, Монтажник металлоконструкций, Каменщик-облицовщик, Промышленный маляр, Монтажник трубопроводов.
  - **Тяжёлая техника (11):** Оператор экскаватора, Водитель самосвала, Шахтёр-проходчик, Крановщик-высотник, Механик тяжёлой техники, Буровик, Бульдозерист, Сопровождение негабарита, Водитель бензовоза, Грейдерист, Бригадир тяжёлого крана.
  - **Специалисты (10):** Сварщик-металлург, Пожарный-спасатель, Подрывник карьера, Электрик подстанции, Полевой фельдшер, Специалист химзащиты, Мастер-гидравлик, Горноспасатель, Охрана карьера, Инженер-геолог.
  - **Экспедиция (9):** Лесоруб-вальщик, Геодезист-топограф, Арктический водитель, Экспедиционник, Эвакуатор болот, Таёжный егерь, Горный альпинист, Водитель пустыни, Ночная смена.
- **100% оригинальные процедурные 3D-ассеты (без нейросетей и без файлов игры):** **120 мешей `.skin`** (`DIGS` v2) с раздельными летними и зимними зазорами и **320 текстур** спецодежды `1024×1024` PNG, сгенерированных скриптами Blender + Python. Все 4 ванильных скина сохранены (**всего 44**).
- **Гардероб в игре (`F8`, RU / EN):** переключение скинов на лету, фильтры категорий со счётчиками, автоматическая разблокировка курсора мыши и полная навигация с клавиатуры (`Up`/`Down`/`PgUp`/`PgDn`/`Left`/`Right`/`R`/`Esc`), настройка клавиши (`F7..F10`), уведомления и атомарное сохранение в `character_skins_config.toml`.
- **Безопасно для сохранений + полная синхронизация в коопе (`v1.2.0+`):** работает строго в памяти (не меняет `data.pack` и сейвы); если у хоста и друзей стоит `v1.2.0+`, все игроки видят выбранные скины друг друга на лету пешком и в технике по выделенному каналу `0x7D` с CRC32 (ванильным гостям пакеты не отправляются), проверено вместе с `VERSION.dll` (**Mod Economy**) и `WINMM.dll` (**Dirt Town Radio**).
- **Минимализм, совместимость Win10/Win11 и открытый код (`dxgi.dll`):** импортирует строго только `KERNEL32.dll`, динамически разрешает все 20 экспортов `dxgi` из `System32` через MASM x64 трамплины (`src/dxgi_proxy.cpp` + `src/dxgi_trampolines.asm`) без тяжёлых операций в `DllMain`, собирается публично в GitHub Actions с `SHA256SUMS.txt` и SLSA Build Provenance.

### Быстрая установка
- **Проще всего (в 1 клик):** через **[Dirt Town Mod Installer (`.bat`, GitHub Releases)](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — с проверкой SHA-256, контролем ветки `staging5` и авто-бэкапом сейвов.
- **Вручную (GitHub Releases):** скачайте ZIP релиза, скопируйте `dxgi.dll` и папку `character_skins/` рядом с `dirttown.exe` и нажмите `F8` в игре.

- **GitHub (исходный код, релизы и SLSA Build Provenance):** https://github.com/druidqwerty/DirtTownCharacterSkins
**Save-Guard:** можно добавить или убрать на текущем сохранении. Закройте игру и удалите только `dxgi.dll` этого мода и `character_skins/`. Сверьте SHA-256 с `SHA256SUMS.txt` релиза. Неподписанная DLL может вызвать эвристическое предупреждение. [VirusTotal](https://www.virustotal.com/gui/home/search) · [Dirt Town: Fast Load](https://steamcommunity.com/sharedfiles/filedetails/?id=3864281015)

Copyright (c) 2026 druidqwerty. Лицензия MIT.
