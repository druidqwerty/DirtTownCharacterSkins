# Dirt Town: Character Skins Pack `v1.2.2`

**Dirt Town `staging5` compatibility (`0.2.0 d92831bb5c11`, Steam buildid `27700264`, AppID `5275590`)**

## What's changed (EN)

- Updated all core, co-op, UI, ImGui `1.92.9`, and network sync AOB signatures, RVAs, and structure offsets for Dirt Town **`staging5`** (`0.2.0 d92831bb5c11`, build `20263610013` / Steam buildid `27700264`, `dirttown.exe` `31951640` B).
- Disambiguated `read_asset` (`0x12768f0`) uniquely from its duplicate `0x1276af0` copy in `staging5`.
- Made the legacy inlined walker outfit patch (`inlined_outfit_patch` / `kPatLocalOutfitRef2`) optional: in `staging5`, GCC no longer inlines `emit_garments` (all 5 engine avatar paths route through `emit_garments` directly), so `dxgi.dll` logs an info message and keeps co-op slot resolution, `Hook_emit_garments`, and `0x7D` network skin sync active.
- Updated `coop_role_join` (`0x0b5cc60`), `coop_player_slot` (`0x0d92f1d`), `asset_exists` (`0x1276cf0`), `hud_overlay` (`0x1249a80`), `handle_net_message` (`0x0b67640`), `net_session_dtor` (`0x0b620c0`), `net_session_leave` (`0x0b3a4e0`), `net_peer_drop` (`0x0b60680`), and `show_toast` (`0x0c5d4c0`). All 6 shared hooks with `Mod Economy` (`VERSION.dll`) remain `0xE9`-chain-compatible.
- Updated runtime branch warning messages (`staging4` → `staging5`) and version string (`v1.2.2`). Assets (`120` `.skin`, `320` `.png`, `skins.toml`) are unchanged.

**Update from 1.2.1:** switch Dirt Town to the **`staging5`** beta branch in Steam, close the game, and replace only this mod's `dxgi.dll`. Keep `character_skins_config.toml` and `character_skins/`. For a fresh install, copy `dxgi.dll` and `character_skins/` from `DirtTownCharacterSkins-v1.2.2-win64.zip` beside `dirttown.exe`. Do not overwrite another DXGI loader.

**Verification:** MSVC x64 Release (`/MT /W4 /WX /Brepro`), strictly `KERNEL32.dll`-only static imports, 20/20 dynamic MASM trampolines, live `CreateDXGIFactory1/2` checks, `11/11` tests in `--skip-game-exe` CI mode and `11/11` tests against real `staging5` `dirttown.exe` (including 6× `0xE9` trampoline chaining and `read_asset` twin rejection), plus an isolated background `staging5` launch to the main menu alongside `VERSION.dll`, `WinPixEventRuntime.dll`, and `WINMM.dll` (all 6 shared hooks chained cleanly, 40 custom outfits injected → 43 outfits loaded in summer & winter, Save-Guard 40/40 unchanged). Active-window `F8` cursor interaction and 2-PC co-op runtime testing on `staging5` have not yet been performed.

Unsigned proxy DLLs can trigger heuristic alerts. Compare the archive with `SHA256SUMS.txt` and verify the GitHub build attestation. [VirusTotal hash search](https://www.virustotal.com/gui/home/search).

© 2026 druidqwerty. MIT License.

---

## Что изменилось (RU)

- Обновлены все AOB-сигнатуры, RVA и смещения структур (core, co-op, UI, ImGui `1.92.9`, net sync) под Dirt Town **`staging5`** (`0.2.0 d92831bb5c11`, build `20263610013` / Steam buildid `27700264`, `dirttown.exe` `31951640` Б).
- Паттерн `read_asset` (`0x12768f0`) однозначно отличает рабочую функцию от дубликата `0x1276af0` в `staging5`.
- Устаревший патч инлайн-сайта (`inlined_outfit_patch` / `kPatLocalOutfitRef2`) сделан опциональным: в `staging5` GCC больше не инлайнит `emit_garments` (все 5 игровых путей вызывают его напрямую), поэтому мод логирует информационное сообщение и оставляет активными кооп-ветку `Hook_emit_garments`, разрешение слотов и сетевую синхронизацию `0x7D`.
- Обновлены `coop_role_join` (`0x0b5cc60`), `coop_player_slot` (`0x0d92f1d`), `asset_exists` (`0x1276cf0`), `hud_overlay` (`0x1249a80`), `handle_net_message` (`0x0b67640`), `net_session_dtor` (`0x0b620c0`), `net_session_leave` (`0x0b3a4e0`), `net_peer_drop` (`0x0b60680`) и `show_toast` (`0x0c5d4c0`). Все 6 общих хуков с `Mod Economy` (`VERSION.dll`) поддерживают цепочку `0xE9`.
- Обновлены сообщения о требуемой ветке (`staging4` → `staging5`) и версия (`v1.2.2`). Ассеты (`120` `.skin`, `320` `.png`, `skins.toml`) не менялись.

**Обновление с 1.2.1:** переключите Dirt Town на ветку **`staging5`** в Steam, закройте игру и замените только `dxgi.dll` этого мода. Оставьте `character_skins_config.toml` и `character_skins/`. Для первой установки скопируйте `dxgi.dll` и `character_skins/` из `DirtTownCharacterSkins-v1.2.2-win64.zip` рядом с `dirttown.exe`. Не заменяйте чужой загрузчик DXGI.

**Проверка:** сборка MSVC x64 Release (`/MT /W4 /WX /Brepro`), импорт строго `KERNEL32.dll`, 20/20 динамических MASM-трамплинов, живой вызов `CreateDXGIFactory1/2`, `11/11` тестов в режиме `--skip-game-exe` и `11/11` тестов на реальном `dirttown.exe` `staging5` (включая 6× цепочку `0xE9` и отсечение дубликата `read_asset`), плюс изолированный фоновый запуск `staging5` до главного меню вместе с `VERSION.dll`, `WinPixEventRuntime.dll` и `WINMM.dll` (все 6 общих хуков встали цепочкой, 40 скинов инъектированы → движок загрузил 43 образа для лета и зимы, Save-Guard 40/40 без изменений). Управление курсором в активном окне `F8` и сетевой кооператив на двух ПК на `staging5` не проверялись.

Неподписанная прокси-DLL может вызвать эвристические предупреждения. Сверьте архив с `SHA256SUMS.txt` и проверьте аттестацию сборки GitHub. [Поиск по хэшу на VirusTotal](https://www.virustotal.com/gui/home/search).

© 2026 druidqwerty. Лицензия MIT.
