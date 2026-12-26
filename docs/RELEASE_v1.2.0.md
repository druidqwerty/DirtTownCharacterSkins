# Dirt Town: Character Skins Pack `v1.2.0`

**Full Bidirectional Co-op Skin Sync (`0x7D`) + Guest Role Detection Fix · Dirt Town (`AppID 5275590`, `staging4`)**

## What's New & Fixed in `v1.2.0` (EN)

- **Full Bidirectional Co-op Skin Synchronization (`src/skin_sync.{h,cpp}`, `src/hooks.cpp`, `src/aob.{h,cpp}`):**
  - Previously, skins were client-side only — your friends could not see your custom skin and you could not see theirs when switching outfits in `F8`.
  - `v1.2.0` adds a lightweight, CRC32-verified reliable SteamLink channel `0` protocol (dedicated opcode **`0x7D`**, completely disjoint from vanilla `0x00..0x3A` and **Mod Economy** `0x7E`/`0x7F`):
    - **Host sees all modded guests' skins live** (on foot, in vehicles/cabs, and operating machinery).
    - **Guests see the Host's skin AND all other modded guests' skins live**, plus their own chosen skin immediately on their own character (`slot == local_player_id`).
    - Any switch in the **`F8` Wardrobe** (including back to vanilla outfits `0..3`) syncs instantaneously across all modded players in the session.
    - **100% vanilla-safe:** `data.pack` is never touched, vanilla hosts cleanly ignore `0x7D` with zero disconnect, and modded hosts send `0x7D` snapshots **strictly to modded guests** (zero `0x7D` packets ever sent to vanilla guests).
- **Fixed Co-op Guest Role Detection (`Game+0x121e0` `in_multiplayer` & `Game+0x11a60` `is_net_host`):**
  - Fixed a bug in `v1.1.2` where the guest-mode check decoded `Game+0x121e2` (`is_playing_take` replay flag, always `0` in co-op) instead of the real co-op role fields written at `RVA 0x00bc1d40` (`local_player_id`, `in_multiplayer`, `is_net_host`). Now dynamically resolved via AOB with dual cross-check (`kPatCoopRoleJoin` + `kPatCoopPlayerSlot`).
- **Full Coexistence with Sibling Mods (`VERSION.dll` & `WINMM.dll`):**
  - All 6 shared hooks (`hud_overlay`, `imgui_push_id_str`, `HandleNetMessage`, `net_session_dtor`, `net_session_leave`, `net_peer_drop`) use `0xE9`-tolerant body anchors and chain cooperatively on top of **Dirt Town: Mod Economy (`VERSION.dll`)** and **Dirt Town Radio (`WINMM.dll`)**.
- **No Asset Changes:** All **40 procedural 3D outfits** (`120` `.skin` meshes + `320` PNGs) remain unchanged. **Both Host and Guests should update to `v1.2.0`** (via `DirtTownModInstaller.bat` or replacing `dxgi.dll`) to see each other's skins in co-op.

### Install / Update
- **Recommended (1-click):** Run **[`DirtTownModInstaller.bat`](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest)** on both Host and Guest PCs — verifies `staging4`, checks SHA-256, backs up saves, and preserves `character_skins_config.toml`.
- **Manual:** Switch Dirt Town to **`staging4`**, download `DirtTownCharacterSkins-v1.2.0-win64.zip`, and copy **`dxgi.dll`** (and `character_skins/` if installing fresh) next to `dirttown.exe`.

---

## Что нового и исправлено в `v1.2.0` (RU)

- **Полная двусторонняя синхронизация скинов в кооперативе (`src/skin_sync.{h,cpp}`, `src/hooks.cpp`, `src/aob.{h,cpp}`):**
  - Раньше скины отображались только локально — друзья не видели ваш скин, а вы не видели их скины при смене через `F8`.
  - В `v1.2.0` добавлен лёгкий сетевой протокол синхронизации с проверкой CRC32 по надёжному каналу SteamLink `0` (выделенный опкод **`0x7D`**, полностью независимый от ванильных `0x00..0x3A` и **Mod Economy** `0x7E`/`0x7F`):
    - **Хост видит скины всех гостей с модом в реальном времени** (пешком, в кабине/пассажиром и за управлением техникой).
    - **Гости видят скин хоста и скины всех других гостей с модом в реальном времени**, а свой собственный выбор — строго на своём персонаже (`slot == local_player_id`).
    - Любое переключение в **Гардеробе `F8`** (включая возврат на ванильные костюмы `0..3`) мгновенно синхронизируется у всех игроков с модом в сессии.
    - **100% безопасно для ванильных игроков:** `data.pack` не модифицируется, ванильные хосты безопасно игнорируют `0x7D` без разрыва связи, а хост с модом отправляет снимки `0x7D` **только гостям с модом** (ванильным гостям пакеты `0x7D` вообще не отправляются).
- **Исправлено определение роли гостя в коопе (`Game+0x121e0` `in_multiplayer` и `Game+0x11a60` `is_net_host`):**
  - Исправлен баг `v1.1.2`, из-за которого флаг гостя декодировался из `Game+0x121e2` (флаг воспроизведения повтора `is_playing_take`, всегда `0` в коопе) вместо реальных кооп-полей из `RVA 0x00bc1d40` (`local_player_id`, `in_multiplayer`, `is_net_host`). Все смещения определяются динамически по AOB с двойной перекрёстной проверкой.
- **Полная совместимость с `VERSION.dll` и `WINMM.dll`:**
  - Все 6 общих хуков (`hud_overlay`, `imgui_push_id_str`, `HandleNetMessage`, `net_session_dtor`, `net_session_leave`, `net_peer_drop`) устойчивы к трамплинам `0xE9` и выстраиваются в цепочку поверх **Dirt Town: Mod Economy (`VERSION.dll`)** и **Dirt Town Radio (`WINMM.dll`)**.
- **Ассеты не менялись:** все **40 процедурных 3D-образов** (`120` `.skin` + `320` PNG) остались прежними. **Обновиться до `v1.2.0` нужно и хосту, и друзьям** (через `DirtTownModInstaller.bat` или заменой `dxgi.dll`), чтобы видеть скины друг друга.

### Техническая проверка
- **PE и совместимость:** строго **`KERNEL32.dll`-only** импорты + **20/20** динамических MASM x64 трамплинов `dxgi.dll` + Win64 ABI/SEH-валидный стаб `dtcs_inlined_outfit_stub` (Win10 & Win11, без конфликтов с `VERSION.dll` и `WINMM.dll`).
- **Автотесты:** **9/9 PASS** (`ctest 1/1`, **7 core + 7 co-op + 19 UI + 4 net-sync** живых AOB + 6× `0xE9` chaining + `--skip-game-exe`, включая `Test 9` на протокол `0x7D`, IEEE CRC32, round-trip `ClientAnnounce`/`HostSnapshot`, защиту от подделки/обрезки и 4/4 `0xE9` сетевых AOB).
- **Независимый аудит:** read-only критик (`gemini-4-neon / xhigh`, сверка с `dirttown.exe`, `Mod Economy`, `Dirt Town Radio`, `Fast Load`) → **`VERDICT: PASS`**.

> Check `SHA256SUMS.txt` and GitHub's **SLSA Build Provenance** attestation attached to this release.

Copyright (c) 2026 druidqwerty. MIT License.
