# Dirt Town: Character Skins Pack `v1.2.1`

**Wardrobe and co-op reliability · Dirt Town `staging4` (AppID 5275590)**

## What's fixed (EN)

- Previous, Next and Random now follow the selected category with both mouse and keyboard. An empty filter leaves your outfit alone. Held keys no longer count as new presses when you return to the game or rebind the toggle.
- Guests without a synced outfit stay in vanilla clothing beyond slot 3. Late snapshots after host departure, duplicate slots and snapshots missing the host are ignored. The `0x7D` wire version is unchanged.
- Atomic configuration saves now use an exclusive temporary file, leaving an unrelated `.tmp` file alone.

**Update from 1.2.0:** close the game and replace only this mod's `dxgi.dll`. Keep `character_skins_config.toml`. For a fresh install, copy `dxgi.dll` and `character_skins/` from `DirtTownCharacterSkins-v1.2.1-win64.zip` beside `dirttown.exe`. Do not overwrite another DXGI loader.

**Verification:** 11/11 test groups. The game data matched all 74 joints and bind transforms across 40 outfits (120 meshes, 320 PNGs). Dirt Town loaded the wardrobe assets with the other four mods. Hotkeys and cursor capture were simulated; live input and multiplayer remain unverified.

Unsigned proxy DLLs can trigger heuristic alerts. Compare the archive with `SHA256SUMS.txt` and verify the GitHub build attestation. [VirusTotal hash search](https://www.virustotal.com/gui/home/search).

© 2026 druidqwerty. MIT License.

---

## Что исправлено (RU)

- Кнопки переключения и случайного выбора соблюдают фильтр так же, как клавиатура. Пустая категория не меняет костюм. При возврате в игру и смене горячей клавиши удержание не считается новым нажатием.
- Гостям без синхронизации не назначаются образы из набора в слотах выше третьего. Запоздалые снимки после выхода хоста, повторы слотов и таблицы без хоста отклоняются. Версия протокола `0x7D` прежняя.
- Атомарное сохранение создаёт отдельный временный файл и не перезаписывает существующий `.tmp`.

**Обновление с 1.2.0:** закройте игру, замените только `dxgi.dll` этого мода. Оставьте `character_skins_config.toml`. Для первой установки скопируйте также папку `character_skins/` рядом с `dirttown.exe`. Не заменяйте чужой загрузчик DXGI.

**Проверка:** 11/11 групп. Для 40 образов (120 моделей, 320 PNG) сверили с игрой все 74 сустава и матрицы привязки. Игра загрузила ресурсы гардероба вместе с остальными четырьмя модами. Клавиатуру и захват курсора проверили на стенде, не в активном окне игры. Сетевую сессию не проводили.

Неподписанная прокси-DLL может вызвать эвристические предупреждения. Сверьте архив с `SHA256SUMS.txt` и проверьте аттестацию сборки GitHub. [Поиск по хэшу на VirusTotal](https://www.virustotal.com/gui/home/search).

© 2026 druidqwerty. Лицензия MIT.
