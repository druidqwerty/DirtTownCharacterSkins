# Dirt Town: Character Skins Pack `v1.1.2`

**Co-op Hotfix — Guest Skin Selection Now Changes Your Own Character Instead of the Host · Dirt Town (`AppID 5275590`, `staging4`)**

## What's Fixed in `v1.1.2` (EN)

- **Fixed Co-op Client / Guest Skin Assignment (`src/coop_outfit.h`, `src/aob.{h,cpp}`, `src/dxgi_trampolines.asm`, `src/hooks.cpp`):**
  - Previously, when joining a friend's co-op server as a guest and selecting a skin in the `F8` Wardrobe, your own character stayed on the vanilla guest outfit while the **Host's character** changed to the skin you picked on your screen (because vanilla Dirt Town reads `g_local_outfit` exclusively for slot `0` = Host).
  - `v1.1.2` dynamically resolves the engine's co-op role & player-slot fields via AOB (`local_player_id`, `is_net_client`, `num_alt_outfits`, zero hardcoded offsets) and intercepts **all 5 avatar garment emission paths** (on foot, seated in vehicles, operating machinery, and main-menu backdrop).
  - Selecting a skin in `F8` as a co-op guest now applies **strictly to your own avatar** (`slot == local_player_id`), leaving the Host (`slot 0`) and other peers untouched on their vanilla outfits, while solo/host/menu mode continues to work identically.
- **Zero asset or network protocol changes:** All **40 procedural 3D outfits** (`120` `.skin` meshes + `320` PNGs) remain unchanged; `data.pack` is never modified and joining vanilla hosts remains 100% safe. Updating `dxgi.dll` alone (or running `DirtTownModInstaller.bat`) applies the fix immediately.

### Install / Update
- **Recommended (1-click):** Run **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** — verifies `staging4`, checks SHA-256, backs up saves, and preserves `character_skins_config.toml`.
- **Manual:** Switch Dirt Town to **`staging4`**, download `DirtTownCharacterSkins-v1.1.2-win64.zip`, and copy **`dxgi.dll`** (and `character_skins/` if installing fresh) next to `dirttown.exe`.

---

## Что исправлено в `v1.1.2` (RU)

- **Исправлен выбор скина у гостя в кооперативе (`src/coop_outfit.h`, `src/aob.{h,cpp}`, `src/dxgi_trampolines.asm`, `src/hooks.cpp`):**
  - Раньше при подключении к серверу друга и выборе скина в Гардеробе `F8` у гостя менялся не его собственный персонаж, а персонаж **хоста** на экране гостя (в ванильном Dirt Town глобальный скин `g_local_outfit` читается только для слота `0` = хост, а для слотов `>= 1` всегда подставляется ванильный костюм по номеру слота).
  - В `v1.1.2` поля роли и локального слота игрока (`local_player_id`, `is_net_client`, `num_alt_outfits`) динамически декодируются по AOB (без захардкоженных смещений), и перехватываются **все 5 путей отрисовки одежды аватара** (пешком, в кабине/пассажиром, за управлением техникой и на экране главного меню).
  - Теперь при выборе скина в `F8` у гостя меняется строго **его собственный персонаж** (`slot == local_player_id`), а хост и остальные игроки остаются в своих штатных костюмах; в соло, у хоста и в главном меню всё работает как раньше.
- **Ассеты и сетевой протокол не менялись:** все **40 процедурных 3D-образов** (`120` `.skin` + `320` PNG) остались прежними; `data.pack` не трогается, подключение к ванильным хостам полностью безопасно. Для обновления достаточно заменить `dxgi.dll` (или запустить `DirtTownModInstaller.bat`).

### Техническая проверка
- **PE и совместимость:** строго **`KERNEL32.dll`-only** импорты + **20/20** динамических MASM x64 трамплинов `dxgi.dll` + Win64 ABI/SEH-валидный стаб `dtcs_inlined_outfit_stub` (Win10 & Win11, без конфликтов с `VERSION.dll` и `WINMM.dll`).
- **Автотесты:** **8/8 PASS** (`ctest 1/1`, **26/26** живых AOB + **4/4** кооп-AOB + `--skip-game-exe`, включая `Test 8` на все кооп-сценарии хоста/гостя, проверку `emit_garments` по всем 44 образам и 35-байтного патча).
- **Независимый аудит:** read-only критик (`gemini-4-neon / xhigh`, полный скан переходов `.text`, Capstone-декодирование и проверка `.pdata`/`.xdata`) → **`VERDICT: PASS`**.

> Check `SHA256SUMS.txt` and GitHub's **SLSA Build Provenance** attestation attached to this release.

Copyright (c) 2026 druidqwerty. MIT License.
