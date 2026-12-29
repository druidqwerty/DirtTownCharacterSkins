# Field Crew • Character Skins Pack v1.3.0

**Dirt Town `staging5` • Windows x64 • 0.2.0 `d92831bb5c11` • Steam build 27700264**

![Summer and winter equipment for the eight new outfits](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/1cf5af40d7463debaed8d696a69835d369e594b1/docs/preview_grid_3.png)

## English

**Update both `dxgi.dll` and the `character_skins/` folder.** Keep `character_skins_config.toml`. Use the [installer](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest) or extract those two items from `DirtTownCharacterSkins-v1.3.0-win64.zip` beside `dirttown.exe` with the game closed. Never overwrite another DXGI loader. This release is on GitHub, not Steam Workshop.

- **Eight new outfits:** Glass Installer, Cable Layer, Tire Technician, Pump Operator, Drone Pilot, Field Photographer, River Guide and Weather Observer. Find them under **New** and in their work categories. The original forty keep their IDs, order, models and textures. That's **48 custom + 4 vanilla**. Gear is cosmetic.
- **Try on privately:** switch to third person with C/V, open **F8**, then press **P** before browsing. The panel shows both your preview and equipped look. **Enter** wears it, **P** again or closing discards it. Outside fitting mode, clicks and arrows still equip immediately.
- **F** toggles a favorite by ID, including during a fitting. **R** shuffles the current list without repeating within a round. Left/Right changes filters, Up/Down selects an outfit. The panel reports failed saves and offers Retry. Set `open_on_start = true` to open it automatically on the first gameplay HUD frame.
- The button colors now match Dear ImGui 1.92.9. Cancel and close take priority over simultaneous navigation. The game-facing sync protocol is unchanged. Install 1.3.0 on host and guests to see the new looks. Missing IDs fall back to vanilla.

**Checks:** 15 native test groups on the supported executable, 10 headless ImGui mouse scenarios across EN/RU and 720p–4K, 144 meshes checked against the 74-joint rig and 384 PNGs. Isolated game launches to the main menu, standalone and with Mod Economy, Radio and Fast Load; both seasonal catalogs loaded. Active-window F8 input and live two-PC co-op were not tested.

**Save-Guard:** safe to add to and remove from existing saves. Saves and `data.pack` are not modified. Close the game and remove only this mod's DLL and clothing folder. Compare the ZIP with `SHA256SUMS.txt` and GitHub's build attestation. Unsigned proxies can trigger heuristic alerts. [VirusTotal hash lookup](https://www.virustotal.com/gui/home/search) · [Proxy source](https://github.com/druidqwerty/DirtTownCharacterSkins/blob/v1.3.0/src/dxgi_proxy.cpp) · [Full guide](https://github.com/druidqwerty/DirtTownCharacterSkins/blob/v1.3.0/README.md)

© 2026 druidqwerty. MIT License.

---

## Русский

**Обновите и `dxgi.dll`, и папку `character_skins/`.** Настройки `character_skins_config.toml` оставьте. Закройте игру, используйте [установщик](https://github.com/druidqwerty/DirtTownModInstaller/releases/latest) или скопируйте эти два компонента из `DirtTownCharacterSkins-v1.3.0-win64.zip` рядом с `dirttown.exe`. Не заменяйте чужой загрузчик. Релиз доступен на GitHub, а не в Мастерской Steam.

- **Восемь новых образов:** монтажник стекла, кабельщик, шиномонтажник, машинист насоса, пилот дрона, полевой фотограф, речной проводник и метеонаблюдатель. Ищите их в «Новинках» и в рабочих категориях. Номера, модели и текстуры прежних 40 комплектов не изменились. Всего **48 новых и 4 стандартных образа**. Экипировка декоративная.
- **Приватная примерка:** переключите камеру через C/V, откройте **F8** и нажмите **P** до выбора одежды. В окне видно, что надето и что вы примеряете. **Enter** — надеть, повторное **P** или закрытие гардероба — отменить примерку. В обычном режиме клик и стрелки сразу меняют одежду.
- **F** добавляет текущий образ в избранное или снимает отметку, даже при примерке. **R** перемешивает текущую подборку без повторов за один круг. Влево/вправо — фильтры, вверх/вниз — выбор. При ошибке сохранения появилась кнопка «Повторить». Если задать `open_on_start = true`, гардероб откроется сам при первом появлении игрового интерфейса на карте.
- Исправлены цвета кнопок в ImGui 1.92.9. Если нажать несколько клавиш разом, отмена и закрытие важнее смены образа. Сетевой протокол не изменился. Для всех новинок поставьте 1.3.0 у хоста и гостей. На ПК без нужного комплекта отобразится стандартный образ.

**Проверки:** 15 групп нативных тестов на поддерживаемой версии игры, 10 сценариев кликов на стенде ImGui с русским и английским интерфейсом от 720p до 4K, 144 модели со сверкой 74 костей и 384 текстуры. Изолированные запуски игры до главного меню отдельно и вместе с Mod Economy, Radio и Fast Load. Загрузились оба сезонных каталога. Ввод F8 в активном окне и кооп на двух ПК не проверялись.

**Save-Guard:** можно ставить и убирать на текущем сохранении. Сейвы и `data.pack` мод не меняет. Для удаления закройте игру и уберите только DLL этого мода и папку одежды. Сверьте архив с `SHA256SUMS.txt` и аттестацией сборки GitHub. Возможна эвристическая реакция на неподписанную DLL. [Поиск по хешу на VirusTotal](https://www.virustotal.com/gui/home/search) · [Исходники прокси](https://github.com/druidqwerty/DirtTownCharacterSkins/blob/v1.3.0/src/dxgi_proxy.cpp) · [Руководство](https://github.com/druidqwerty/DirtTownCharacterSkins/blob/v1.3.0/README.md#русский)

© 2026 druidqwerty. Лицензия MIT.
