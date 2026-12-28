[![Support on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/21b189542f765dcfb72520812d522a53985c4cfe/docs/banner.png)](https://boosty.to/lrgpp)

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

# Dirt Town: Character Skins Pack (40 Outfits)

**v1.2.2 · Dirt Town (`AppID 5275590`, `staging5`) · 40 3D Crew Outfits + Adaptive HiDPI `F8` Wardrobe + Full Co-op Skin Sync** — [Русский](#русский)

![Character Outfits Preview 1-20](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/bdc38961f5c4d8941f4655d26c9ce4ac27385129/docs/preview_grid.png)
![Character Outfits Preview 21-40](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/bdc38961f5c4d8941f4655d26c9ce4ac27385129/docs/preview_grid_2.png)

## English

**Dirt Town: Character Skins Pack** adds **40 distinct 3D crew outfits** matching Dirt Town's realistic industrial, quarry, construction, heavy machinery, rescue, and expedition style — complete with an in-game **RU/EN Wardrobe (`F8`)** with category counters and full compatibility with **Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)**.

> **Required Game Build (`Staging 5`):** Requires the **`staging5`** test branch in Steam (`0.2.0 d92831bb5c11`, build `27700264`): right-click **Dirt Town** → **Properties...** → **Game Versions & Betas** → select **`staging5`** (no access code needed).

### v1.2.2 — Dirt Town `staging5` compatibility
Updated all AOB signatures, RVAs, and structure offsets for Dirt Town **`staging5`** (`0.2.0 d92831bb5c11`, build `20263610013` / Steam buildid `27700264`).
- `read_asset` (`0x12768f0`) now disambiguates uniquely against the duplicate `0x1276af0` copy in `staging5`.
- Because GCC no longer inlines `emit_garments` in `staging5` (all 5 engine avatar paths call `emit_garments` directly), the optional inlined outfit patch is skipped cleanly while keeping co-op slot resolution and `0x7D` network skin sync active.
- Updated `coop_role_join`, `coop_player_slot`, `hud_overlay`, `handle_net_message`, `net_session_dtor`, `net_session_leave`, `net_peer_drop`, and `show_toast` / ImGui `1.92.9` signatures; all 6 shared `VERSION.dll` hooks remain `0xE9`-chain-compatible.
- Verified statically against `staging5` `dirttown.exe` (`31951640` B); live in-game co-op runtime testing on `staging5` is pending.

### v1.2.1 — Wardrobe fixes
Previous, Next and Random now stay in the current category, just like keyboard shortcuts. After switching back to the game, release held keys before pressing them again. Unsynced guests use vanilla outfits even beyond slot 3. The game loaded all 40 outfits alongside the other four mods. Keyboard and cursor behavior were tested with simulated inputs, not in a live co-op session.

### Key Features
- **40 unique 3D character outfits across 4 categories:** every outfit has custom procedural 3D headgear (`head_01..40.skin`), custom 3D body gear with separate summer and winter clearances (`gear_01..40.skin` + `gear_01_w..40_w.skin`), and custom `1024×1024` PBR-baked workwear textures (flannel, puffer, pants, shorts, boots). All 4 vanilla outfits (`0..3`) remain untouched (**44 total outfits**).
- **100% original procedural 3D assets (no neural-network art, no vanilla assets redistributed):** all **120 `.skin`** (`DIGS` v2) meshes and **320 `.png`** textures are built deterministically by Blender 5.3.0 + Python scripts (`tools/`) with 74-bone skeleton rigging and verified winding/weights.
- **In-Game `F8` Wardrobe (RU / EN, HiDPI / 4K Adaptive & Resizable):** press `F8` (configurable `F7..F10`) to browse category tabs with live counts (`All (44)`, `Construction (10)`, `Machinery (11)`, `Services (10)`, `Expedition (9)`, `Vanilla (4)`), auto-scaling cleanly to any resolution/UI scale with mouse drag-resizing, switch outfits live with automatic mouse cursor release & restoration, full keyboard navigation (`Up`/`Down` or `PageUp`/`PageDown` to equip skins, `Left`/`Right` to switch categories, `R` for random, `Esc` to close), startup toast, and automatic atomic saving to `character_skins_config.toml`.
- **Zero `data.pack` edits & full Save-Guard safety:** injects virtual outfits strictly in memory without touching `data.pack` (preserves multiplayer `data stamps`) or game saves. Gracefully passes through DXGI with zero hooks if launched on an unsupported game branch. Remove `dxgi.dll` and `character_skins/` at any time to revert cleanly to vanilla.
- **Windows 10 & 11 ready, tested alongside `VERSION.dll` & `WINMM.dll`:** uses dynamic runtime x64 `dxgi.dll` trampolines via `GetSystemDirectoryW` (`KERNEL32.dll`-only static imports, zero MinHook/file I/O under `DllMain` Loader Lock) and chains cleanly on top of **Dirt Town: Mod Economy** (`VERSION.dll`) and **Dirt Town Radio** (`WINMM.dll`).

### All 40 Included Outfits

| # | Category | Outfit (EN) | Образ (RU) | 3D Gear Highlights |
|---:|---|---|---|---|
| 1 | Construction | **Site Foreman** | Строитель-монтажник | White hard hat + headlamp, hi-vis vest, tool belt, radio |
| 2 | Heavy Machinery | **Excavator Operator** | Оператор экскаватора | Orange hard hat + earmuffs, CAT-style harness & wrenches |
| 3 | Construction | **Road Crew Hi-Vis** | Дорожный рабочий | Neon-lime helmet + safety glasses, Class-3 reflective vest |
| 4 | Construction | **Site Engineer** | Главный инженер | Cobalt helmet + visor, organizer vest, blueprint tube |
| 5 | Heavy Machinery | **Haul Trucker** | Водитель самосвала | Crimson trucker cap + CB headset, quilted work vest |
| 6 | Specialist | **Heavy Welder** | Сварщик-металлург | Blackened steel welding hood + bandana, split leather apron |
| 7 | Heavy Machinery | **Quarry Miner** | Шахтёр-проходчик | Quarry yellow helmet + respirator, battery pack & suspenders |
| 8 | Heavy Machinery | **Tower Crane Rigger** | Крановщик-высотник | Red climbing helmet, full fall-arrest harness & carabiners |
| 9 | Heavy Machinery | **Diesel Mechanic** | Механик тяжёлой техники | Grease-stained cap + goggles, denim bib overalls & spanners |
| 10 | Expedition | **Timber Logger** | Лесоруб-вальщик | Forestry helmet + steel mesh visor, ballistic chaps & yoke |
| 11 | Specialist | **Emergency Rescue** | Пожарный-спасатель | Yellow crested rescue helmet, crimson tactical rescue rig |
| 12 | Expedition | **Land Surveyor** | Геодезист-топограф | Khaki boonie hat, safety orange vest & survey tube pack |
| 13 | Expedition | **Arctic Convoy** | Арктический водитель | Shearling ushanka + snow goggles, polar red expedition pack |
| 14 | Heavy Machinery | **Drill Rig Roughneck** | Буровик | Yellow full-brim helmet + goggles, slicker oil apron & pad |
| 15 | Specialist | **Blasting Specialist** | Подрывник карьера | Matte graphite helmet + amber visor, tactical chest rig |
| 16 | Construction | **Concrete Crew** | Специалист по бетону | Concrete-grey helmet + dust mask, rubber apron & knee pads |
| 17 | Specialist | **High-Voltage Tech** | Электрик подстанции | Class-E dielectric helmet + arc shield, insulated lineman belt |
| 18 | Specialist | **Site Paramedic** | Полевой фельдшер | White EMS helmet + red cross, hi-vis trauma vest & medpack |
| 19 | Construction | **Timber Carpenter** | Мастер-плотник | Brown canvas cap + pencil, saddle-tan framing tool rig |
| 20 | Expedition | **Backcountry Scout** | Экспедиционник | Forest knit beanie + aviators, alpine rucksack & bedroll |
| 21 | Construction | **Asphalt Paver** | Асфальтоукладчик | Charcoal cap + bandana & respirator, hi-vis X-vest, heat apron & gaiters |
| 22 | Construction | **Structural Ironworker** | Монтажник металлоконструкций | 7-fluted aluminum hard hat, leather bolt bags, spud wrench & sledge |
| 23 | Construction | **Master Mason** | Каменщик-облицовщик | 8-panel flat cap + dust glasses, canvas bib apron, trowel & torpedo level |
| 24 | Construction | **Industrial Painter** | Промышленный маляр | White Tyvek spray hood + respirator, paint-splatter coverall & HVLP gun |
| 25 | Construction | **Pipefitter** | Монтажник трубопроводов | Welding cap + reversed teal hard hat, Stillson pipe wrench & gauge |
| 26 | Heavy Machinery | **Dozer Operator** | Бульдозерист | Golden-amber cap + earmuffs & aviators, quilted vest & steel thermos |
| 27 | Heavy Machinery | **Heavy Haul Escort** | Сопровождение негабарита | Neon-lime cap + amber LED strobe & headset, escort vest & traffic wand |
| 28 | Heavy Machinery | **Fuel Tanker Driver** | Водитель бензовоза | Red FR helmet + raised splash shield, Nomex vest, gas analyzer & clamp |
| 29 | Heavy Machinery | **Motor Grader Op** | Грейдерист | Royal-blue cap + shades & dust buff, organizer vest & laser receiver |
| 30 | Heavy Machinery | **Heavy Lift Chief** | Бригадир тяжёлого крана | White brimless helmet + intercom, 3D crane remote belly-box & shackles |
| 31 | Specialist | **Hazmat Responder** | Специалист химзащиты | Yellow Tychem hood + full gas mask, SCBA air cylinder & corrugated hose |
| 32 | Specialist | **Hydraulic Specialist** | Мастер-гидравлик | Steel-blue bump cap + LED light & loupe, pressure gauge & coiled HP hose |
| 33 | Specialist | **Mine Rescue** | Горноспасатель | Crimson helmet + twin-beam headlamp, rebreather pack & side crowbar |
| 34 | Specialist | **Quarry Security** | Охрана карьера | Navy patrol kepi + brass badge & earpiece, patrol vest & Maglite baton |
| 35 | Specialist | **Site Geologist** | Инженер-геолог | Cork pith helmet + brass loupe, rock pick hammer, sample sack & core pack |
| 36 | Expedition | **Swamp Recovery** | Эвакуатор болот | Yellow oilskin sou'wester, marsh waders, coiled tow strap & winch hook |
| 37 | Expedition | **Taiga Forester** | Таёжный егерь | Fur treukh cap + brass goggles, taiga camo, canvas rucksack & camp hatchet |
| 38 | Expedition | **Alpine Climber** | Горный альпинист | Turquoise alpine helmet + goggles & buff, leg harness, rope pack & ice axe |
| 39 | Expedition | **Desert Convoy** | Водитель пустыни | Sand keffiyeh + black agal & goggles, CamelBak hydration pack & canteens |
| 40 | Expedition | **Night Shift Ops** | Ночная смена | Black beanie + twin floodlight, reflex X-vest, shoulder strobe & battery pack |

### How to Install
- **Recommended (1-click):** Download the plain-text **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — verifies SHA-256 hashes, checks `staging5`, backs up saves automatically, and installs/updates in one click.
- **Manual (GitHub Releases):**
  1. Switch **Dirt Town** to **`staging5`** in Steam.
  2. Download `DirtTownCharacterSkins-v1.2.2-win64.zip` from **[GitHub Releases](https://github.com/druidqwerty/DirtTownCharacterSkins/releases/latest)** and copy **`dxgi.dll`** and the **`character_skins/`** folder next to **`dirttown.exe`**. *(Per Dirt Town Steam Workshop rules, `.dll` files are hosted on GitHub Releases rather than the Workshop.)*
  3. Launch the game and press **`F8`** to open the Wardrobe.

### Co-op Skin Sync & Uninstall
- **Full Bidirectional Co-op Skin Sync (`v1.2.0+`):** When both the **Host** and **Guests** have `v1.2.0+` installed, everyone sees each other's selected custom skins — including live changes from the `F8` Wardrobe — across on-foot walking, seated cab riding, and machinery operation (synced over reliable SteamLink opcode `0x7D`, 100% compatible with **Mod Economy `VERSION.dll`** and **Dirt Town Radio `WINMM.dll`**). Safe to join vanilla hosts or host vanilla guests (`data.pack` is never modified; zero `0x7D` packets are sent to vanilla guests).
- **Uninstall:** Delete `dxgi.dll`, the `character_skins/` folder, and optionally `character_skins_config.toml` from the game folder.

### Security & Transparency
- Look up the exact DLL SHA-256 on [VirusTotal](https://www.virustotal.com/gui/home/search). Unsigned proxy DLLs can trigger heuristics. No online scan is implied by the offline tests.
- **Minimal static imports:** `dxgi.dll` imports strictly **`KERNEL32.dll`** only (verified in CI by `test_character_skins.exe`). No obfuscation, no telemetry, no external network sockets.
- **Dynamic runtime proxy (Windows 10 & 11):** All 20 standard `dxgi` exports are resolved dynamically at runtime via `GetSystemDirectoryW` + `LoadLibraryW` (outside `DllMain`) using x64 MASM tail-jump trampolines — full source is in [`src/dxgi_proxy.cpp`](src/dxgi_proxy.cpp), [`src/dxgi_trampolines.asm`](src/dxgi_trampolines.asm), and [`src/dxgi.def`](src/dxgi.def) (no hardcoded `C:\Windows\System32` forwarders, safe on Windows 10, Windows 11, and custom Windows drives). Some antivirus heuristics may flag unsigned proxy DLLs; every release is publicly built on GitHub Actions with **`SHA256SUMS.txt`** and cryptographic **SLSA Build Provenance** (`actions/attest-build-provenance@v2`).

### Build from Source
```powershell
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
.\build\test_character_skins.exe .\build\dxgi.dll --skip-game-exe
```

### My Mods for Dirt Town
- **[Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — Plain-text `.bat` installer & repair utility for all my Dirt Town mods.
- **[Dirt Town: Mod Economy](https://steamcommunity.com/sharedfiles/filedetails/?id=3862247526)** — Paid Forward Station shop for modded machinery, Economy Panel, Sell, Test Drive & co-op sync.
- **[Dirt Town Radio](https://steamcommunity.com/sharedfiles/filedetails/?id=3862616563)** — Synchronized in-cab Yandex Music radio for solo and co-op.
- **[Dirt Town: Fast Load](https://steamcommunity.com/sharedfiles/filedetails/?id=3864281015)** — Caches workshop previews to speed up loading.
- **[Mercedes-Benz G 350 d | Station Wagon 4.5 Pack](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240)** — Eight detailed W464 G 350 d expedition & utility vehicles.

Copyright (c) 2026 druidqwerty. MIT License.

---

## Русский

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack** добавляет **40 детальных 3D-образов персонажей** в реалистичном промышленном, карьерном, строительном, спасательном и экспедиционном стиле — со встроенным **Гардеробом на русском и английском (`F8`)** со счётчиками категорий и полной совместимостью с **Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)**.

> **Обязательный билд игры («Staging 5»):** требуется тестовая ветка **`staging5`** в Steam (`0.2.0 d92831bb5c11`, build `27700264`): ПКМ по **Dirt Town** → **Свойства...** → **Версии и бета-версии** → выбрать **`staging5`** (код доступа не нужен).

### v1.2.2 — Совместимость с Dirt Town `staging5`
Обновлены все AOB-сигнатуры, RVA и смещения структур под Dirt Town **`staging5`** (`0.2.0 d92831bb5c11`, build `20263610013` / Steam buildid `27700264`).
- Паттерн `read_asset` (`0x12768f0`) однозначно отсекает дубликат `0x1276af0` в `staging5`.
- GCC больше не инлайнит `emit_garments` (все 5 игровых путей вызывают его напрямую), поэтому опциональный патч инлайн-сайта безопасно пропускается без отключения кооп-логики и сетевой синхронизации `0x7D`.
- Обновлены сигнатуры `coop_role_join`, `coop_player_slot`, `hud_overlay`, `handle_net_message`, `net_session_dtor`, `net_session_leave`, `net_peer_drop`, `show_toast` и ImGui `1.92.9`; все 6 общих хуков с `VERSION.dll` поддерживают цепочку `0xE9`.
- Проверено статически на реальном `dirttown.exe` `staging5` (`31951640` Б); живой игровой тест коопа на `staging5` ещё не проводился.

### v1.2.1 — Исправления Гардероба
«Пред», «След» и «Случайный» теперь выбирают только из текущей категории, как и клавиатура. После возврата в игру отпустите зажатые клавиши и нажмите их снова. Гости без синхронизации получают стандартные костюмы и в слотах выше третьего. Игра загрузила все 40 образов вместе с остальными четырьмя модами. Клавиши и курсор проверяли на стенде, не в сетевой игре.

### Основные возможности
- **40 уникальных 3D-скинов в 4 категориях** (Стройка — 10, Тяжёлая техника — 11, Специалисты — 10, Экспедиция — 9): каждый образ включает собственный 3D-головной убор (`head_01..40.skin`), 3D-экипировку для лета и зимы с раздельными зазорами (`gear_01..40.skin` и `gear_01_w..40_w.skin`) и `1024×1024` PBR-текстуры спецодежды (рубашка, куртка, штаны, шорты, ботинки). Все 4 ванильных скина сохраняются (**всего 44 образа**).
- **100% процедурные 3D-ассеты без нейросетевых картинок и без файлов игры:** все **120 `.skin`-мешей** (`DIGS` v2, 74 кости скелета) и **320 `.png`-текстур** генерируются детерминированными скриптами Blender 5.3.0 + Python (`tools/`).
- **Внутриигровой Гардероб по `F8` (RU / EN, адаптивный под HiDPI / 4K и с ресайзом):** фильтры категорий со счётчиками (`Все (44)`, `Стройка (10)`, `Техника (11)`, `Спецслужбы (10)`, `Экспедиция (9)`, `Ваниль (4)`), автоматическое масштабирование под любое разрешение/шрифт и изменение размера окна мышью, смена скина на лету с автоматическим освобождением и возвратом курсора мыши, полным управлением с клавиатуры (`Up`/`Down` или `PageUp`/`PageDown` — смена скина, `Left`/`Right` — категории, `R` — случайный скин, `Esc` — закрыть), настройкой клавиши (`F7..F10`), уведомлениями и атомарным сохранением выбора в `character_skins_config.toml`.
- **Полная двусторонняя синхронизация скинов в коопе (`v1.2.0+`):** если у **хоста** и **гостей** стоит `v1.2.0+`, все игроки видят выбранные скины друг друга в реальном времени (включая мгновенную смену через `F8`) — пешком, в кабине и за управлением техникой (выделенный канал `0x7D` без конфликтов с **Mod Economy** и **Dirt Town Radio**). Подключение к ванильному хосту и игра с ванильными гостями полностью безопасны (`data.pack` не меняется, ванильным гостям пакеты `0x7D` не отправляются).
- **Без правки `data.pack` и безопасно для сохранений:** патчит каталог скинов только в памяти (`data stamps` для коопа не нарушаются), сейвы не затрагиваются; на неподдерживаемой ветке игры безопасно пропускает DXGI без установки хуков. Удалить мод можно в любой момент, убрав `dxgi.dll` и папку `character_skins/`.
- **Совместимость с Windows 10/11, `VERSION.dll` и `WINMM.dll`:** работает через динамические runtime-трамплины `dxgi.dll` с `GetSystemDirectoryW` (импорт строго `KERNEL32.dll`, без MinHook и файлового I/O в `DllMain`) и корректно выстраивается в цепочку поверх **Mod Economy** и **Dirt Town Radio**.

### Установка
- **Рекомендуемый способ (в 1 клик):** скачайте текстовый **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — автоматическая проверка `staging5` и SHA-256, бэкап сейвов и безопасная установка/обновление.
- **Вручную (GitHub Releases):**
  1. Переключите **Dirt Town** на ветку **`staging5`** в Steam.
  2. Скачайте `DirtTownCharacterSkins-v1.2.2-win64.zip` из **[GitHub Releases](https://github.com/druidqwerty/DirtTownCharacterSkins/releases/latest)** и скопируйте **`dxgi.dll`** и папку **`character_skins/`** рядом с **`dirttown.exe`**. *(По правилам Мастерской Steam для Dirt Town файлы `.dll` размещаются на GitHub, а не в Workshop.)*
  3. Запустите игру и нажмите **`F8`**, чтобы открыть Гардероб.

### Безопасность и прозрачность
- Для проверки вставьте SHA-256 своей DLL в поиск [VirusTotal](https://www.virustotal.com/gui/home/search). Эвристика может сработать на неподписанную прокси-DLL. Онлайн-проверка в офлайн-тесты не входит.
- **`dxgi.dll`** импортирует строго только системную **`KERNEL32.dll`** (проверяется в CI), без обфускации и без собственных сетевых соединений (кооп использует канал игры). Все 20 экспортов `dxgi` динамически разрешаются в рантайме через `GetSystemDirectoryW` и x64 MASM-трамплины ([`src/dxgi_proxy.cpp`](src/dxgi_proxy.cpp), [`src/dxgi_trampolines.asm`](src/dxgi_trampolines.asm), [`src/dxgi.def`](src/dxgi.def)) — без зашитых путей `C:\Windows\System32` и с полной поддержкой Windows 10 и Windows 11.
- Каждый релиз публично собирается в GitHub Actions с `SHA256SUMS.txt` и криптографической аттестацией **SLSA Build Provenance** (`actions/attest-build-provenance@v2`).

### Мои моды для Dirt Town
- **[Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — текстовый `.bat`-установщик и ремонт запуска для всех моих модов Dirt Town.
- **[Dirt Town: Mod Economy](https://steamcommunity.com/sharedfiles/filedetails/?id=3862247526)** — экономика для модовой техники, панель настроек, продажа, тест-драйв и кооп-синхронизация.
- **[Dirt Town Radio](https://steamcommunity.com/sharedfiles/filedetails/?id=3862616563)** — синхронизированное радио Яндекс Музыки в кабине для соло и коопа.
- **[Dirt Town: Fast Load](https://steamcommunity.com/sharedfiles/filedetails/?id=3864281015)** — Ускоряет загрузку за счёт кэша превью.
- **[Mercedes-Benz G 350 d | Пак Station Wagon 4.5](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240)** — восемь детальных версий W464 G 350 d.

Copyright (c) 2026 druidqwerty. Лицензия MIT.
