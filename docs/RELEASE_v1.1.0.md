# Dirt Town: Character Skins Pack `v1.1.0`

**40 Procedural 3D Crew Outfits (+20 New) + Wardrobe Category Counters · Dirt Town (`AppID 5275590`, `staging4`)**

## What's New in `v1.1.0` (EN)

- **+20 brand-new procedural 3D character outfits (40 custom outfits total, 44 including 4 vanilla):** every new outfit includes custom rigged 3D headgear (`head_21..40.skin`), custom 3D body gear with separate summer and winter clearances (`gear_21..40.skin` + `gear_21_w..40_w.skin`), and original `1024×1024` PBR-baked workwear textures (now **120 `.skin` meshes** + **320 `.png` textures**, zero vanilla files redistributed, zero AI-generated art). All 20 outfits from `v1.0.x` remain untouched.
  - **Construction (+5 → 10):**
    - `#21` **Asphalt Paver** — charcoal cap, crimson fume bandana, half-face respirator, hi-vis X-vest, heat apron, shin gaiters, thermal bottle & asphalt temp probe
    - `#22` **Structural Ironworker** — 7-fluted brushed aluminum hard hat, leather bolt bags, 3D spud wrench, sledgehammer & dorsal D-ring harness
    - `#23` **Master Mason** — 8-panel flat cap + dust glasses, duck-canvas bib apron, pointing trowel, brick hammer & torpedo level
    - `#24` **Industrial Painter** — white Tyvek spray hood, goggles & vapor respirator, paint-splatter coverall, 3D HVLP spray gun & masking tape
    - `#25` **Pipefitter** — welding cap + reversed teal hard hat, heavy leather belt with 3D Stillson pipe wrench & chest pressure gauge
  - **Heavy Machinery (+5 → 11):**
    - `#26` **Dozer Operator** — golden-amber cap + over-cap earmuffs & aviators, quilted earth vest, stainless steel hip thermos & radio
    - `#27` **Heavy Haul Escort** — neon-lime cap with crown amber LED strobe & comms headset, Class-3 escort vest, traffic wand & clipboard manifest
    - `#28` **Fuel Tanker Driver** — petrochem FR red helmet with raised splash shield & goggles, Nomex harness, multi-gas analyzer & grounding clamp
    - `#29` **Motor Grader Op** — royal-blue sun cap, sport sunglasses & dust buff, organizer vest, 3D laser receiver & folding ruler
    - `#30` **Heavy Lift Chief** — brimless white supervisor helmet + dual-ear intercom & UHF whip, 3D crane remote belly-box with twin joysticks & shackles
  - **Specialist (+5 → 10):**
    - `#31` **Hazmat Responder** — sealed yellow Tychem hood & full-face gas mask with NATO filter, SCBA breathing cylinder, corrugated shoulder hose & dosimeter
    - `#32` **Hydraulic Specialist** — steel-blue bump cap with temple LED flashlight & flip-down loupe, chest pressure gauge, wrenches & coiled HP hose
    - `#33` **Mine Rescue** — crimson rescue helmet with twin-beam headlamp & half-visor, rigid rebreather pack with twin hoses & side crowbar
    - `#34` **Quarry Security** — navy patrol kepi with brass badge & acoustic earpiece, tactical patrol vest, Maglite baton & keyring
    - `#35` **Site Geologist** — cork pith sun helmet with brass loupe, multi-pocket field vest, rock pick hammer, sample sack & core-tube backpack
  - **Expedition (+5 → 9):**
    - `#36` **Swamp Recovery** — storm-yellow oilskin sou'wester, high-chest marsh waders, coiled dynamic recovery tow strap & forged winch hook
    - `#37` **Taiga Forester** — Siberian fur treukh cap with brass goggles, taiga camo workwear, waxed canvas rucksack, camp hatchet & canteen
    - `#38` **Alpine Climber** — glacier-turquoise climbing helmet + goggles & neck buff, leg-loop harness, assault pack with coiled rope & 3D ice axe
    - `#39` **Desert Convoy** — woven keffiyeh wrap with black agal & sand goggles, slimline hydration pack with shoulder drinking tube & dual belt canteens
    - `#40` **Night Shift Ops** — midnight-black fleece beanie with twin-barrel floodlight, reflective X-vest, shoulder strobe beacon, hip battery pack & reflex backpack
- **`F8` Wardrobe category counters:** filter chips now display live outfit counts (`All (44)`, `Construction (10)`, `Machinery (11)`, `Services (10)`, `Expedition (9)`, `Vanilla (4)`) with widened `460 px` panel layout.
- **Full Win10/11 & sibling-mod compatibility:** retains the `v1.0.1` dynamic `dxgi.dll` runtime trampoline proxy (`KERNEL32.dll`-only, zero `DllMain` Loader Lock), fixed `F8` Wardrobe mouse cursor + keyboard navigation, and cooperative chaining over **Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)**.

### Install / Update
- **Recommended (1-click):** Run **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — verifies SHA-256, checks `staging4`, backs up saves, and preserves your `character_skins_config.toml`.
- **Manual:** Switch Dirt Town to the **`staging4`** beta branch in Steam, download `DirtTownCharacterSkins-v1.1.0-win64.zip`, and extract **`dxgi.dll`** and the **`character_skins/`** folder next to `dirttown.exe`.

---

## Что нового в `v1.1.0` (RU)

- **+20 новых процедурных 3D-образов персонажей (итого 40 кастомных скинов, 44 вместе с 4 ванильными):** каждый новый образ включает собственный 3D-головной убор (`head_21..40.skin`), 3D-экипировку для лета и зимы с раздельными зазорами (`gear_21..40.skin` + `gear_21_w..40_w.skin`) и оригинальные PBR-текстуры спецодежды `1024×1024` (теперь **120 мешей `.skin`** и **320 текстур `.png`**, без нейросетей и без файлов игры). Все 20 образов из `v1.0.x` сохранены без изменений.
  - **Стройка (+5 → 10):** `#21` Асфальтоукладчик, `#22` Монтажник металлоконструкций, `#23` Каменщик-облицовщик, `#24` Промышленный маляр, `#25` Монтажник трубопроводов.
  - **Тяжёлая техника (+5 → 11):** `#26` Бульдозерист, `#27` Сопровождение негабарита, `#28` Водитель бензовоза, `#29` Грейдерист, `#30` Бригадир тяжёлого крана.
  - **Специалисты (+5 → 10):** `#31` Специалист химзащиты, `#32` Мастер-гидравлик, `#33` Горноспасатель, `#34` Охрана карьера, `#35` Инженер-геолог.
  - **Экспедиция (+5 → 9):** `#36` Эвакуатор болот, `#37` Таёжный егерь, `#38` Горный альпинист, `#39` Водитель пустыни, `#40` Ночная смена.
- **Счётчики категорий в Гардеробе (`F8`):** кнопки фильтров показывают число образов (`Все (44)`, `Стройка (10)`, `Техника (11)`, `Спецслужбы (10)`, `Экспедиция (9)`, `Ваниль (4)`), ширина панели увеличена до `460 px`.
- **Полная совместимость (Win10/11 + соседние моды):** сохранены динамические трамплины `dxgi.dll` без тяжёлой работы в `DllMain` (`KERNEL32.dll`-only), исправленный курсор мыши и управление с клавиатуры в Гардеробе `F8`, а также совместная работа поверх **Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)**.

### Установка / Обновление
- **Рекомендуется (в 1 клик):** запустите **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — проверит ветку `staging4`, сверит SHA-256, сделает бэкап сейвов и сохранит ваш `character_skins_config.toml`.
- **Вручную:** выберите в Steam ветку **`staging4`**, скачайте `DirtTownCharacterSkins-v1.1.0-win64.zip` и распакуйте **`dxgi.dll`** и папку **`character_skins/`** рядом с `dirttown.exe`.

> Check `SHA256SUMS.txt` and GitHub's **SLSA Build Provenance** attestation attached to this release.
