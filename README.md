[![Support on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/21b189542f765dcfb72520812d522a53985c4cfe/docs/banner.png)](https://boosty.to/lrgpp)

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

# Dirt Town: Character Skins Pack

**v1.3.0 • Windows x64 • Dirt Town `staging5` • [Download](https://github.com/druidqwerty/DirtTownCharacterSkins/releases/latest) • [Русский](#русский)**

Pick a job and dress for it. The F8 Wardrobe adds **48 outfits** to the four original looks, from a quarry mechanic to a river guide. Each outfit has a 3D headpiece and separate gear for summer and winter. Equipment is cosmetic: the camera, drone and tools don't add mechanics.

![Field Crew: summer and winter gear for outfits 41–48](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/1cf5af40d7463debaed8d696a69835d369e594b1/docs/preview_grid_3.png)

## English

### What's new in 1.3

The **New** tab collects eight new jobs (#41–48). They're also in their original work categories: Construction (12 total), Machinery (13), Services (12) and Expedition (11). With the four original outfits you'll see **52** looks in All. Numbers match the gallery; `V1`–`V4` are the original outfits.

| In the Wardrobe | What happens |
|---|---|
| F8 | Open or close on a map. Switch to third person with C/V **before** opening to see your character. |
| Click a row, Up/Down or PgUp/PgDn | Wear the outfit immediately in normal mode. |
| Left/Right | Change filters, including **New** and **Favorites**. |
| P | Start a private fitting. Browse locally; friends still see the equipped outfit. P again, Esc, X or closing with the Wardrobe key discards the preview. |
| Enter or Wear | Confirm the fitting. Only a changed outfit is saved and announced. |
| F | Add or remove the displayed look from Favorites, even during a fitting. An asterisk marks a favorite. |
| R or Random | Shuffle the current list without repeats within a round. A different filter, changed list or manual selection starts a fresh sequence. |

[Wardrobe panel (EN)](docs/wardrobe-en.png) · [Панель гардероба (RU)](docs/wardrobe-ru.png) — rendered by the headless ImGui test, not a capture of the game window.

### Installation and updates

1. Select **Steam → Dirt Town → Properties → Game Versions & Betas → `staging5`** (Dirt Town 0.2.0 `d92831bb5c11`, Steam build `27700264`, App ID `5275590`). Close the game.
2. Use [Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest) and select Character Skins, **or** download [DirtTownCharacterSkins-v1.3.0-win64.zip](https://github.com/druidqwerty/DirtTownCharacterSkins/releases/tag/v1.3.0). The former Steam Workshop guide is unavailable. No subscription is required.
3. For a manual install or upgrade **copy both `dxgi.dll` and `character_skins/`** beside `dirttown.exe`. Keep `character_skins_config.toml`. Do not overwrite an unrelated DXGI loader. The old 40 outfits keep their IDs, order and artwork. Replacing only the DLL won't install the new gear.
4. Load a map, then press **F8**. The resizable EN/RU panel follows the game's UI scale. The shortcut can be changed to F7, F8, F9 or F10.

**Settings.** The mod saves your selection and favorites by ID next to the game, not in a world save. A missing favorite stays in the file without pointing to a different outfit. If you see “Not saved”, check write access and click Retry. If your shortcut is unavailable, close the game and set `open_on_start = true` in the config to open the Wardrobe on the first gameplay HUD frame. Example (optional; don't replace your own settings):

```toml
selected_skin = "road_crew"
favorite_skins = ["road_crew", "drone_pilot", "vanilla_0"]
open_on_start = false
language = "auto"
toggle_key = "F8"
show_startup_toast = true
show_change_toast = true
```

**Co-op.** For all eight new looks, install 1.3.0 on host and guests. The existing `0x7D` v1 protocol sends equipped IDs, not assets, favorites or fitting-room selections. If a peer lacks an ID, that PC uses a vanilla fallback. Two-PC play has not been verified for this release. Compatible with Mod Economy (`VERSION.dll`), Radio (`WINMM.dll`) and Fast Load (`WinPixEventRuntime.dll`).

**Save-Guard.** Safe to add to and remove from existing saves. The catalog is merged in memory; game saves and `data.pack` aren't patched. Close the game, remove only this mod's `dxgi.dll` and `character_skins/`, and optionally remove its settings and `dirttown_character_skins.log`. For a previous version, restore its DLL and matching folder together.

**Troubleshooting.** No Wardrobe? Check the branch, check that you installed the release ZIP rather than GitHub's source archive, and look in `dirttown_character_skins.log` for the version, catalog count and UI status. An incompatible build can leave only DXGI forwarding active. If there's no mouse cursor, release any held keys after switching windows and use the keyboard controls above. Only four looks? Restore the full folder containing `skins.toml`, 144 meshes and 384 textures.

### All 48 outfits

![Outfits 1–20](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/1cf5af40d7463debaed8d696a69835d369e594b1/docs/preview_grid.png)
![Outfits 21–40](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/1cf5af40d7463debaed8d696a69835d369e594b1/docs/preview_grid_2.png)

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
| 41 | Construction | **Glass Installer** | Монтажник стекла | Face shield, twin vacuum lifter and holsters |
| 42 | Construction | **Cable Layer** | Кабельщик | Headlamp, crank reel and cable tester |
| 43 | Heavy Machinery | **Tire Technician** | Шиномонтажник | Ear defenders, impact driver and socket rail |
| 44 | Heavy Machinery | **Pump Operator** | Машинист насоса | Splash helmet, valve manifold and pressure gauge |
| 45 | Specialist | **Drone Pilot** | Пилот дрона | FPV headset, controller and quadcopter rack |
| 46 | Specialist | **Field Photographer** | Полевой фотограф | Sun hat, camera with lens and folding tripod |
| 47 | Expedition | **River Guide** | Речной проводник | Helmet camera, flotation vest and life ring |
| 48 | Expedition | **Weather Observer** | Метеонаблюдатель | Insulated cap, wind cups, solar panel and data logger |

### Verification, credits and source build

- Check the ZIP against `SHA256SUMS.txt` and verify provenance with `gh attestation verify DirtTownCharacterSkins-v1.3.0-win64.zip --repo druidqwerty/DirtTownCharacterSkins`. GitHub Actions builds the [release](.github/workflows/release.yml) with MSVC and attests the ZIP and DLL. Unsigned proxies can trigger heuristic alerts. [VirusTotal hash search](https://www.virustotal.com/gui/home/search) is a lookup, not a claim that the DLL has been scanned.
- The [proxy](src/dxgi_proxy.cpp) forwards 20 DXGI exports through [x64 trampolines](src/dxgi_trampolines.asm). Only `KERNEL32.dll` is statically imported. No telemetry, external sockets or obfuscation. Includes [MinHook](third_party/minhook/LICENSE.txt) under its own license. Changes were developed with AI assistance (DeepSeek Harness, GPT-6.3 Astra).
- The [procedural Blender/Python tools](tools/build_skins.py) generate the original gear and textures. The prebuilt pack needs no Blender. Rebuilding assets locally requires your own game installation for fitting and rig references. The [offline validator](tools/validate_skins.py) uses Python, NumPy and Pillow. Omit `--ci` to check the skeleton against your installation. See [release notes](docs/RELEASE_v1.3.0.md) and [technical journal](MODLOG.md).

Run in an x64 MSVC developer shell with CMake, MASM and Ninja:

```powershell
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
.\build\test_character_skins.exe .\build\dxgi.dll --skip-game-exe .\assets
python tools/validate_skins.py --ci
```

To verify game-specific patterns, replace `--skip-game-exe` with the path to your `dirttown.exe`. To enable the optional headless click and layout tests, set `-DDTCS_IMGUI_DIR:PATH=<checkout>` at configure time, using [Dear ImGui v1.92.9-docking](https://github.com/ocornut/imgui/tree/9b4eb24cee2071e61dc1f9ef3e5228097cdde720), then run `ctest --test-dir build --output-on-failure`. The reference library is not linked into the mod. To reproduce the ZIP layout from a tested build, run `python tools/package_release.py v1.3.0`.

### My Mods for Dirt Town
- **[Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — Plain-text `.bat` installer & repair utility for all my Dirt Town mods.
- **[Dirt Town: Mod Economy](https://github.com/druidqwerty/DirtTownModEconomy)** — Paid Forward Station shop for modded machinery, Economy Panel, Sell, Test Drive & co-op sync.
- **[Dirt Town Radio](https://github.com/druidqwerty/DirtTownRadio)** — Synchronized in-cab Yandex Music radio for solo and co-op.
- **[Dirt Town: Fast Load](https://github.com/druidqwerty/DirtTownFastLoad)** — Caches workshop previews to speed up loading.
- **[Mercedes-Benz G 350 d | Station Wagon 4.5 Pack](https://github.com/druidqwerty/DirtTownG350d)** — Seven vehicles and a trailer.

Copyright (c) 2026 druidqwerty. MIT License.

---

## Русский

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

**Dirt Town: Character Skins Pack v1.3.0** добавляет 48 комплектов одежды с объёмными головными уборами и снаряжением для лета и зимы. Все четыре стандартных образа остаются: в гардеробе **52 варианта**. Фотоаппарат, дрон и инструменты на одежде декоративные.

### Что нового

В «Новинках» — монтажник стекла, кабельщик, шиномонтажник, машинист насоса, пилот дрона, полевой фотограф, речной проводник и метеонаблюдатель. Их также можно найти в четырёх рабочих категориях: «Стройка» (12), «Техника» (13), «Спецслужбы» (12), «Экспедиция» (11). [Галерея №41–48: лето и зима](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/1cf5af40d7463debaed8d696a69835d369e594b1/docs/preview_grid_3.png) • [Все комплекты](#all-48-outfits)

| Клавиша | Действие |
|---|---|
| F8 | Открыть или закрыть гардероб на карте. Чтобы видеть персонажа, заранее включите вид от третьего лица через C/V. |
| Клик, стрелки вверх/вниз, PgUp/PgDn | В обычном режиме сразу надеть выбранный комплект. |
| Влево/вправо | Сменить фильтр, в том числе перейти к новинкам или избранному. |
| P | Начать примерку. Пока вы листаете образы, друзья видят прежний. Повторное P, Esc, крестик или закрытие через F8 отменяют примерку. |
| Enter или «Надеть» | Подтвердить примерку. Только после этого изменится сохранённый выбор. |
| F | Добавить текущий образ в избранное или снять отметку. Можно отметить даже примеряемый комплект, не надевая его. |
| R или «Случайный» | Перемешать текущую подборку без повторов в одном круге. После смены фильтра, состава списка или выбора вручную круг начинается заново. |

### Установка и обновление

1. В Steam откройте **Dirt Town → Свойства → Версии и бета-версии → `staging5`** (0.2.0 `d92831bb5c11`, сборка Steam `27700264`). Закройте игру.
2. В [Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest) выберите Character Skins. Для ручной установки скачайте [DirtTownCharacterSkins-v1.3.0-win64.zip](https://github.com/druidqwerty/DirtTownCharacterSkins/releases/tag/v1.3.0). Прежняя инструкция в Мастерской Steam недоступна. Подписка не нужна.
3. При ручном обновлении замените **и `dxgi.dll`, и папку `character_skins/`** рядом с `dirttown.exe`. Сохраните свой `character_skins_config.toml`. Не заменяйте чужой загрузчик. У прежних 40 образов остались их номера, идентификаторы и внешний вид.
4. Откройте карту и нажмите F8. Размер окна можно менять мышью. Доступны русский и английский языки, клавиша открытия настраивается от F7 до F10.

**Настройки.** Избранное привязано к идентификаторам образов, а не к местам в списке. Если какого-то комплекта нет, он временно скрыт из списка, но его отметка сохранится. При ошибке записи проверьте права на папку с игрой и нажмите «Повторить». Если горячая клавиша занята, закройте игру и задайте `open_on_start = true` в `character_skins_config.toml`: гардероб откроется сам при первом появлении игрового интерфейса на карте.

**Кооп.** Для всех восьми новинок установите v1.3.0 у хоста и гостей. Передаётся только выбранный образ, не примерка и не избранное. Если на другом ПК нет нужного комплекта, там покажется стандартный. Игра на двух ПК в этой версии не проверялась. Можно использовать вместе с Mod Economy, Radio и Fast Load.

**Save-Guard.** Можно устанавливать и удалять на текущем сохранении. Мод не правит сейвы и `data.pack`. Закройте игру, удалите только `dxgi.dll` этого мода и папку `character_skins/`. Настройки и `dirttown_character_skins.log` можно оставить. Для отката верните DLL и папку с образами одной версии.

**Если нет гардероба:** проверьте ветку игры, версию и загрузку каталога в `dirttown_character_skins.log`. Если не виден курсор, можно управлять с клавиатуры. При возврате в окно отпустите зажатые клавиши и нажмите снова. Остались только стандартные образы? Проверьте папку с `skins.toml`, 144 моделями и 384 текстурами.

**Безопасность.** Сверьте SHA-256 с `SHA256SUMS.txt` и аттестацией GitHub. Антивирус может среагировать на неподписанную DLL. [Поиск по хешу на VirusTotal](https://www.virustotal.com/gui/home/search) • [Исходники прокси](src/dxgi_proxy.cpp) • [Примечания к релизу](docs/RELEASE_v1.3.0.md) • [Лицензия MinHook](third_party/minhook/LICENSE.txt)

### Мои моды для Dirt Town
- **[Dirt Town Mod Installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — текстовый `.bat`-установщик и ремонт запуска для всех моих модов Dirt Town.
- **[Dirt Town: Mod Economy](https://github.com/druidqwerty/DirtTownModEconomy)** — экономика для модовой техники, панель настроек, продажа, тест-драйв и кооп-синхронизация.
- **[Dirt Town Radio](https://github.com/druidqwerty/DirtTownRadio)** — синхронизированное радио Яндекс Музыки в кабине для соло и коопа.
- **[Dirt Town: Fast Load](https://github.com/druidqwerty/DirtTownFastLoad)** — Ускоряет загрузку за счёт кэша превью.
- **[Mercedes-Benz G 350 d | Пак Station Wagon 4.5](https://github.com/druidqwerty/DirtTownG350d)** — семь машин и прицеп.

Copyright (c) 2026 druidqwerty. Лицензия MIT.
