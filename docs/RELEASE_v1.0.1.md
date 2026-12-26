[![Support on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownCharacterSkins/baec6e08084ca067fe44e9e6da0fde03a704ab43/docs/banner.png)](https://boosty.to/lrgpp)

Free and open source. The code is written by an AI; the direction, the testing and the time are mine. If the mod made your game better: [support on Boosty](https://boosty.to/lrgpp).

# Dirt Town: Character Skins Pack `v1.0.1`

Hotfix release fixing **Windows 10 / custom-drive launch failures**, **overlay / Loader Lock startup deadlocks**, and **F8 Wardrobe mouse cursor & keyboard controls** for **Dirt Town `0.2.0` (`staging4`)**.

## What's Fixed in `v1.0.1`
- **Fixed Windows 10 & non-`C:\Windows` launch failure (`0xC0000139`):** Replaced static Win11-only PE linker forwarders (`C:\Windows\System32\dxgi.*` with fixed Win11 ordinals including `DXGIDisableVBlankVirtualization`) with dynamic x64 MASM runtime trampolines (`src/dxgi.def`, `src/dxgi_trampolines.asm`, `src/dxgi_proxy.cpp`) resolving the real `dxgi.dll` via `GetSystemDirectoryW`. Missing Win11-only exports return `E_NOTIMPL` cleanly on Windows 10; static imports remain strictly **`KERNEL32.dll`-only**.
- **Eliminated `DllMain` Loader Lock deadlock risk:** Removed all MinHook, AOB scanning, and file I/O calls from `DllMain(DLL_PROCESS_ATTACH)`. Core asset/outfit hooks now initialize cleanly outside Loader Lock via `InitOnceExecuteOnce` on the first `CreateDXGIFactory*` call and worker thread, preventing deadlocks with Steam/NVIDIA/Discord/RTSS overlays and sibling proxy DLLs (`VERSION.dll`, `WINMM.dll`). Unsupported game branches (e.g., public branch instead of `staging4`) now log a clear warning and transparently pass through DXGI with zero hooks so Dirt Town always launches.
- **Fixed `F8` Wardrobe mouse cursor & added full keyboard navigation:**
  - Opening the `F8` Wardrobe during 3D gameplay now automatically releases and shows the native Windows mouse cursor (and cleanly re-locks it when closed) via Dirt Town's own SDL3/ImGui input pathway — without breaking camera look or `Mod Economy` (`VERSION.dll`) Forward Station coexistence.
  - Added full keyboard navigation while the Wardrobe is open: **`Up`/`Down`** (or **`PageUp`/`PageDown`**) equips previous/next skin in the active category, **`Left`/`Right`** switches category filter, **`R`** equips a random skin, and **`Esc`** closes the Wardrobe without triggering the game's Pause Menu.

## Quick Update / Install
1. Switch **Dirt Town** to the **`staging4`** beta branch in Steam.
2. Replace **`dxgi.dll`** (and keep/copy **`character_skins/`**) next to **`dirttown.exe`** — or update in 1 click using **Dirt Town Mod Installer**.
3. Launch Dirt Town and press **`F8`** to open the Wardrobe.

---

Бесплатно, исходники открыты. Код пишет нейросеть, а с меня — постановка задач, тесты и время. Если мод сделал игру лучше: [поддержать на Boosty](https://boosty.to/lrgpp).

Хотфикс **`v1.0.1`** для **Dirt Town `0.2.0` (`staging4`)** — исправляет запуск на Windows 10, риск зависания на старте с оверлеями и управление мышью/клавиатурой в Гардеробе `F8`:

- **Исправлен запуск на Windows 10 и нестандартных дисках (`0xC0000139`):** статические Win11-форвардеры `C:\Windows\System32\dxgi.*` заменены на динамические x64 MASM-трамплины с `GetSystemDirectoryW` + `LoadLibraryW` (отсутствующие на Win10 экспорты Win11 безопасно возвращают `E_NOTIMPL`). Импорты строго **`KERNEL32.dll`-only**.
- **Убран риск дедлока Loader Lock в `DllMain`:** MinHook, AOB-поиск и работа с файлами полностью вынесены из `DllMain` в потокобезопасную инициализацию (`InitOnceExecuteOnce`) при первом вызове `CreateDXGIFactory*` и в рабочем потоке — без конфликтов с оверлеями Steam/NVIDIA/Discord/RTSS и соседними прокси (`VERSION.dll`, `WINMM.dll`). На неподдерживаемых ветках игры мод пишет понятное предупреждение в лог и прозрачно пропускает DXGI без хуков.
- **Исправлен курсор мыши в Гардеробе `F8` и добавлено управление с клавиатуры:** при открытии Гардероба курсор автоматически освобождается и становится видимым (а при закрытии точно возвращается в режим обзора камеры без конфликтов с панелью `Mod Economy`). С клавиатуры работают: **`Up`/`Down`** (`PageUp`/`PageDown`) — смена скина, **`Left`/`Right`** — смена категории, **`R`** — случайный скин, **`Esc`** — закрыть Гардероб (без открытия меню паузы).

Copyright (c) 2026 druidqwerty. MIT License.
