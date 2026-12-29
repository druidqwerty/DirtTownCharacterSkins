# MODLOG — Dirt Town: Character Skins Pack

- **Game:** Dirt Town (`AppID 5275590`, Steam beta branch `staging5`, build `0.2.0 d92831bb5c11` / `20263610013`, Steam buildid `27700264`, `dirttown.exe` `31951640` B)
- **Author:** druidqwerty (`SteamID64 76561198068633311`)
- **Repository:** `https://github.com/druidqwerty/DirtTownCharacterSkins`

---

## v1.3.0 — 2026-12-29 (Field crew & fitting room)

- Kept the existing `staging5` DXGI + ImGui route; no new game hooks, changes to the `0x7D` protocol or game files. The equipped index stays separate from a render-only atomic preview. Host snapshots, guest announcements and reconnects use only the equipped ID. P starts/cancels, Enter commits, Esc/X/toggle discards. Immediate equip is still the default.
- Eight new procedural sets (#41–48, `collection = "field_crew"`), two per profession group. `tools/field_crew.py` builds rigid instruments around shared skeletal anchors; `tools/preview_field_crew.py` re-reads the exported geometry. Removed 32 degenerate triangles on the river helmet before packaging. All 440 previous binary assets matched SHA-256 and the old 40 catalog entries kept their order. Validators check exact seasonal bindings, the new mesh winding/weights and texture inventory. Total: 144 DIGS v2 meshes, 384 RGB 1024×1024 PNGs, 74-joint rig verified against the installed build.
- The `F` list uses stable IDs, ignores unavailable favorites without losing them, accepts multiline TOML and never equips a preview while bookmarking it. R draws without replacement per filter and avoids an immediate repeat across rounds. Explicit reset clears a missing ID. Failed saves offer a retry. Simultaneous input favors closing/cancel over selection. `open_on_start` is an optional first-HUD accessibility setting.
- Matched the [Dear ImGui v1.92.9-docking reference](https://github.com/ocornut/imgui/tree/9b4eb24cee2071e61dc1f9ef3e5228097cdde720) to the game. `CheckboxSelectedBg` moved the three button color indices to 22/23/24; verified capture offsets 0xC8/0xCA, cursor 0x71 and `NoFocusOnAppearing` bit 12. The optional `DTCS_IMGUI_DIR` test links only the test program against this exact library. Mouse events in a headless context exercised both languages at five sizes from 720p to 4K, including a 42 px font. The two panel images are renders of that test's draw lists, not screenshots from the game.
- MSVC x64 Release `/MT /W4 /WX`: CTest 2/2, 15 native groups on the local game executable and in CI mode, 10 reference ImGui interactions. Verified the extracted ZIP again, including dynamic DXGI exports and KERNEL32-only imports. `tools/package_release.py` enforces an exact 533-entry inventory, fixed ZIP metadata, checksums and readback. Two packages using the same DLL matched byte-for-byte. Offline installer 2.3.0 upgraded an isolated 1.2.2 installation (530 files) then restored 442 previous files and removed the 88 additions, preserving settings, logs, unrelated files and the mock profile.
- Isolated, muted, background `staging5` runs reached the main menu both standalone and with Mod Economy 1.2.5, Fast Load 1.0.2 and Radio 0.4.0-preview.2. First two automation attempts stopped before the menu (early capture timeout and locked log); using the readiness marker and shared reads resolved both. Clean runs exited 0. Confirmed both seasonal loads (51 alternatives plus base), `weather_scout` and `drone_pilot` texture requests, the old 40-outfit catalog separately and 40/40 protected files unchanged on every run. No foreground keyboard/mouse control, in-world F8 or live two-PC test; private UI behavior was verified on the reference library, not on a live network.
- Target: Steam build `27700264` (original executable SHA-256 `e657244cd510d797dbb0f9dce853051fdbb509ecb1f228be1060a4d8a7b14dcc`). Three [Workshop comments](https://steamcommunity.com/sharedfiles/filedetails/comments/3862873969) included two earlier reports of no cursor. All selection actions remain available by keyboard. No open GitHub issues at intake.
- Distribution: GitHub Releases. Before the 1.3.0 publication, the previous guide (3862873969, 1.2.2) was unavailable publicly. Visibility alone is not proof of availability. No Workshop submission or replacement item. Localized staging copy is an offline draft only. The uploader must never auto-create a replacement.

---

## v1.2.2 — 2026-12-28 (Dirt Town `staging5` compatibility)

- Updated all AOB signatures, RVAs, and structure offsets (`src/aob.{h,cpp}`, `src/hooks.cpp`, `tests/test_character_skins.cpp`) for Dirt Town **`staging5`** (`0.2.0 d92831bb5c11`, build `20263610013`, Steam buildid `27700264`, `dirttown.exe` `31951640` B, `TimeDateStamp=0x6b306143`, `SizeOfImage=0x20b0000`).
- **Core AOB (`7/7`):** `read_asset=0x12768f0` (concrete 1st `call get_pack_ptr` `E8 F3 85 FF FF` uniquely selects `0x12768f0` and rejects duplicate twin `0x1276af0` with `E8 F3 83 FF FF`), `asset_exists=0x1276cf0` (no `push rdi`, `sub rsp, 0x98`, `rsi` SSO buffer), `emit_garments=0x0d6a050`, `g_local_outfit=0x1e41938`, `game_operator_new=0x1b24ce0`, `std_string_dtor=0x1af13b0`, `game_operator_delete=0x1b24c60`.
- **Optional `inlined_outfit_patch` (`kPatLocalOutfitRef2`):** GCC no longer inlines `emit_garments` in `staging5` (all 5 avatar sites `0x0d8ee88`, `0x0d8f499`, `0x0d90160`, `0x0d95a19`, `0x0d97267` call `emit_garments` directly; `g_local_outfit` has only `0x0d6a07d` in `.text`). Made `kPatLocalOutfitRef2` optional (still fails if ambiguous, cross-checks if present, skips cleanly with info log when absent) and guarded the `ResolveCoreTargetsFromModule` bounds check with `inlined_outfit_patch != 0` so `coop_targets_resolved`, `Hook_emit_garments` co-op branch, and `InstallNetSyncHooks()` stay fully active.
- **Co-op offsets:** `coop_role_join=0x0b5cc60` (`r12=NetSession*`, `rbx=Game*`), `coop_player_slot=0x0d92f1d` (`r15=Game*`, `rbx=slot`), decoding `Game+0x11b14` (`local_player_id`, cross-checked), `Game+0x121c0` (`in_multiplayer`), `Game+0x11a28` (`is_net_host`), `Game+0x113c8` (`num_alt_outfits`), `NetSession+0x00a8`, `NetSession+0x1ba4`, `NetSession+0x1460` (`peers.data`). Verified `Peer` (`0x00`/`0x08`/`0x0C`) and `SteamLink` (`0x10`/`0x30`) unchanged.
- **UI & Net Sync (`0xE9`-chain-compatible on all 6 shared `VERSION.dll` hooks):** `hud_overlay=0x1249a80` (body `+0x52`, `sub rsp, 0x3a8`), `show_toast=0x0c5d4c0`, all 17 ImGui `1.92.9` (incl. `imgui_push_id_str=0x1739df0` body `+0x07`), `handle_net_message=0x0b67640` (`__chkstk` frame `0x1398`, 17B prologue, body `+0x73`), `net_session_dtor=0x0b620c0` (16B prologue, body `+0x10`), `net_session_leave=0x0b3a4e0` (16B prologue, body `+0x10`), `net_peer_drop=0x0b60680` (19B prologue, body `+0x13`). Cursor/ImGuiIO sites updated in `Test 5h` (`set_mouse_locked=0x0094b9f0`, `WantCaptureMouse=0x0091e760`, `WantTextInput=0x00924128`, `MouseDrawCursor=0x017d9526`).
- Updated `kModVersion="1.2.2"`, `staging4` → `staging5` runtime warnings, `README.md`, `workshop/content/README.txt`, `workshop/workshop_{en,ru}.txt` (also fixed stale `(v1.2.0)` heading), `docs/BOOSTY_1.0.0.md`, and created `docs/RELEASE_v1.2.2.md`. Assets (`120` `.skin`, `320` PNG, `skins.toml`) unchanged.
- Live gameplay/co-op runtime session on `staging5` not yet executed (offline build + unit/PE tests + static live `dirttown.exe` checks only).

---

## v1.2.1 — 2026-12-27 (Wardrobe & co-op)

- Retained native DXGI/ImGui integration. The previous focus-loss reset fabricated key edges on return; re-seed toggle and navigation state. Prev/Next/Random used all outfits while arrows respected filters. Both now use the same rows, with no fallback outside empty or singleton categories.
- Checked the cursor reports with simulated ImGui frames: request only WantCaptureMouse and WantTextInput, never clear Economy's flags. Suppress Esc for two frames, cancel leftover suppression on reopen. Actual SDL cursor behavior still needs foreground input testing.
- `0x7D` v1: do not bind a client session from a snapshot; discard late snapshots after Bye/leave/drop. Throttle failed initial announcements. Reject duplicate/missing host slots and do not serialize incomplete snapshots over 4096 bytes. Unsynced slots 4–63 now cycle vanilla alternatives rather than indexing custom entries.
- Atomic config replacement uses exclusive per-attempt temp files. Tested existing `.tmp` and locked destination. Asset validator checks flat references against inventory and stops before indexing malformed meshes. CI requires MinHook license, asset counts and version notes.
- MSVC x64 Release `/W4 /WX`, `test_character_skins.exe dxgi.dll --skip-game-exe` 11/11 including simulated ImGui, synthetic 2 UI + 4 network E9 chains, KERNEL32-only, 20 DXGI exports and CreateDXGIFactory1/2. `python -B tools/validate_skins.py --ci`: 40 IDs, 120 DIGS meshes, 320 PNGs, unchanged catalog v1.1.0. Follow-up: dedicated modkit registry passed. Compared 74 joints and inverse bind matrices to data.pack. Local staging4 startup with all five mods: 40 outfits injected, 19/19 UI functions resolved, 4/4 co-op hooks installed. Exit 0, protected files unchanged.
- Open interaction checks: F8 in gameplay and Economy shop, close with Esc/X, switch focus holding keys; verify vanilla and modded guests across disconnect/rejoin with Radio and Fast Load present.

---

## v1.2.0 — 2026-12-27 (Full Bidirectional Co-op Skin Sync `0x7D` + Fix Guest Role Detection `Game+0x121e0/0x11a60`)

### Summary
- **Root causes fixed (verified via live `dirttown.exe` `staging4 0.2.0` disassembly):**
  1. **Guest role flag bug in `v1.1.2`:** `Game+0x121e2` is `is_playing_take` (replay playback, always `0` in co-op), NOT `is_net_client`. In real co-op (`RVA 0x00bc1d40`, executed for both Host and Guest via `0x00bc1b57`), the engine writes `Game+0x11b34` (`int32_t local_player_id`, `0` = Host/Solo, `>= 1` = Guest), `Game+0x121e0` (`uint8_t in_multiplayer = 1`, cleared at `0x00f2b96d`), and `Game+0x11a60` (`uint8_t is_net_host` from `NetSession+0x1BBC`, `1` = Host, `0` = Guest, cleared at `0x00f2b278`).
  2. **Missing co-op network skin synchronization:** Vanilla Dirt Town never transmits chosen outfits over SteamLink, so hosts and guests could never see each other's custom skins or live switches from `F8`.
- **Implementation (`src/skin_sync.{h,cpp}`, `src/coop_outfit.h`, `src/aob.{h,cpp}`, `src/hooks.cpp`, `CMakeLists.txt`, `tests/test_character_skins.cpp`):**
  - Replaced `Game+0x121e2` with `kPatCoopRoleJoin` (`RVA 0x00bc1d40`), dynamically decoding all 5 co-op fields (`Game+local_player_id`, `Game+in_multiplayer`, `Game+is_net_host`, `NetSession+local_player_id`, `NetSession+is_host`) with dual cross-check on `Game+local_player_id` (`kPatCoopPlayerSlot` + `kPatCoopRoleJoin`). `IsCoopGuest()` now checks `snap.valid && snap.in_multiplayer && !snap.is_net_host && snap.local_player_id > 0`.
  - Added dedicated reliable SteamLink channel `0` opcode **`0x7D`** (`DTSK` v1 + IEEE 802.3 CRC32; disjoint from vanilla `0x00..0x3A` and `Mod Economy` `0x7E`/`0x7F`; vanilla hosts cleanly ignore `0x7D` at `0x00bd0f04 -> 0x00bca97c` with zero disconnect):
    - **Guest → Host (`ClientAnnounce` `kind=1`):** auto-announced on the first Host frame (with 1 s HUD fallback retry) and immediately on every `F8` skin switch.
    - **Host → Modded Guests (`HostSnapshot` `kind=2`):** deterministic ascending slot snapshot `[slot 0 = host skin_id, modded peer slots...]` sent **only to modded guests** that announced `0x7D` (zero `0x7D` traffic ever sent to vanilla guests!), broadcast on join, on any Host or Guest `F8` switch, and on peer drop.
    - **Per-slot lock-free render table (`SyncedSlotTable`):** `Hook_emit_garments` and `dtcs_resolve_inlined_outfit` render Host's and all remote modded guests' chosen skins live on foot, in cabs/vehicles, and operating machinery; `ComputeLocalGlobalOutfitValue` keeps `g_local_outfit` synced with Host's `slot 0` skin on guest PCs.
    - **Full session lifecycle & `VERSION.dll` coexistence:** 4 `0xE9`-tolerant network hooks (`HandleNetMessage`, `net_session_dtor`, `net_session_leave`, `net_peer_drop` with dynamic `NetSession+peers.data` decode) chaining cleanly over `VERSION.dll` (`Mod Economy`, all 6 shared hooks `0xE9`-tolerant) and `WINMM.dll` (`Dirt Town Radio`), atomic session switch cleanup, and `0x0F Bye` latch preventing trailing queued frames from re-arming client announces.
  - Bumped `kModVersion` to `"1.2.0"` (`src/hooks.cpp`); assets (`120` `.skin`, `320` PNG, `skins.toml`) unchanged.
- **Verification (`v1.2.0`):**
  - Independent read-only Critic (`critic-sync-v120`, `gemini-4-neon / xhigh`, verified against `dirttown.exe`, `dirttown-mod-economy`, `dirttown-radio`, `dirttown-fast-load`) → **`VERDICT: PASS`** (`0 BLOCKER, 0 MAJOR`; all 4 MINOR polish items applied and re-verified).
  - MSVC x64 Release (`/MT /W4 /WX /Brepro`, 0 warnings), **`9/9` tests PASS** + `ctest 1/1` (live `dirttown.exe` **7 core + 7 co-op + 19 UI + 4 net-sync AOBs** + 6× `0xE9` trampoline chaining + `--skip-game-exe` CI mode, strictly `KERNEL32.dll`-only + 20/20 dynamic MASM trampolines + LIVE `CreateDXGIFactory1/2`, including `Test 9` IEEE CRC32, `ClientAnnounce`/`HostSnapshot` round-trip, tamper/truncation rejection, and 4/4 `0xE9` net sync AOBs).

---

## v1.1.2 — 2026-12-27 (Co-op Hotfix: Guest Skin Selection Now Applies Strictly to Local Guest Instead of Host)

### Summary
- **Root cause (verified via full `dirttown.exe` `staging4 0.2.0` disassembly):** In both `emit_garments` (`RVA 0x0ddf660`, called for on-foot walkers, vehicle operators, secondary operators, and main-menu backdrop) and the inlined seated-walker outfit block (`RVA 0x0e036b5..0x0e036d7`), Dirt Town reads `g_local_outfit` (`RVA 0x1fe0678`) **only for slot `0` (Host / Solo)**, while slots `>= 1` (Co-op Guests) always compute `((slot - 1) % num_alt_outfits) + 1`. Consequently, when a guest (`Game->is_net_client != 0`, `Game->local_player_id >= 1`) picked a skin in the `F8` Wardrobe, the mod wrote to `g_local_outfit` — changing the **Host's avatar** on the guest's screen while leaving the **guest's own avatar** stuck on vanilla outfit `1`.
- **Fix (`src/coop_outfit.h`, `src/aob.{h,cpp}`, `src/dxgi_trampolines.asm`, `src/hooks.cpp`):**
  - Added 4 dynamic AOB / RIP-relative co-op targets (zero hardcoded offsets) with dual cross-check on `num_alt_outfits`: `inlined_outfit_patch` (`RVA 0x0e036b5`), `Game + local_player_id` (`0x11b34`), `Game + is_net_client` (`0x121e2`), and `Game + num_alt_outfits` (`0x11418`), plus verification that `emit_garments`'s negative-slot branch clears `r14d = 0`.
  - Updated `Hook_emit_garments` to read `Game*` (`*(a1 + 8)`), resolve the exact outfit per slot via `ResolveOutfitForSlot` (applying the local `F8` choice strictly to `slot == local_player_id` when `is_net_client != 0`, leaving Host `slot == 0` at vanilla `0` and remote peers at their vanilla deterministic slot outfits), keep `g_local_outfit == 0` on guest PCs, and map `r8d` (`-1` for outfit `0`, `targetOutfit` for `1..num_alt_outfits`) cleanly without touching `g_local_outfit`.
  - Patched the 35-byte inlined seated-walker outfit block (`RVA 0x0e036b5..0x0e036d7`, verified 0 interior branch targets) to invoke the Win64 ABI / SEH-unwind-compliant MASM stub `dtcs_inlined_outfit_stub` (`src/dxgi_trampolines.asm`), preserving all non-volatile and volatile (`RCX`, `R8..R11`, `XMM0..XMM5`) registers with unconditional 16-byte stack alignment (`push rbp; mov rbp, rsp; and rsp, -16; sub rsp, 0B0h; ...; lea rsp, [rbp]; pop rbp; ret`) and routing through `dtcs_resolve_inlined_outfit(Game*, walkerIdx)`.
  - Updated `Hook_hud_overlay`, `OnSelectOutfitFromUi`, and `RunConfigOnlySyncFallbackLoop` so guest PCs never overwrite `g_local_outfit` with the guest's selection, and added transition-only role logging (`Avatar slot context: role=...`).
  - Bumped `kModVersion` to `"1.1.2"` (`src/hooks.cpp`); assets (`120` `.skin`, `320` PNG, `skins.toml`) unchanged.
- **Verification (`v1.1.2`):**
  - Independent read-only Critic (`critic-coop-v112`, `gemini-4-neon / xhigh`, full `.text` branch scan + Capstone decode + `.pdata`/`.xdata` unwind audit + `VERSION.dll`/`WINMM.dll` conflict check) → **`VERDICT: PASS`** (`0 BLOCKER, 0 MAJOR`; 2 MINOR polish items applied and re-tested).
  - MSVC x64 Release (`/MT /W4 /WX /Brepro`, 0 warnings), **`8/8` tests PASS** + `ctest 1/1` (both live `dirttown.exe` `26/26` + `4/4` co-op AOBs and `--skip-game-exe` CI mode, strictly `KERNEL32.dll`-only + 20/20 dynamic MASM trampolines + LIVE `CreateDXGIFactory1/2`, including `Test 8` co-op resolution, `emit_garments` round-trip across all 44 outfits, 35-byte patch verification, and synthetic co-op AOB decoding).

---

## v1.1.1 — 2026-12-26 (UI Hotfix: Adaptive HiDPI / 4K Wardrobe, Native Auto-Height Skin Rows & User-Resizable Window)

### Summary
- **Root cause (verified from user 4K screenshot & `dirttown.exe` ImGui `1.92.9`):** Hardcoded `460×572` panel dimensions, `same_line(panelW - 46)` close button, and hardcoded `26.0f` button height clipped category tabs, active outfit names, and the `X` close button, and sliced all 44 outfit rows and quick-action buttons vertically in half on 1440p/4K screens (where Dirt Town's ImGui font is ~`30 px` and native button height is `48 px`).
- **Fix (`src/wardrobe_ui.{h,cpp}`, `src/hooks.cpp`):**
  - Added deterministic font-metric layout engine (`ComputeWardrobeLayout`) measuring real rendered widths via `CalcTextSize` across header, all 44 localized outfit names, category tabs, extra custom categories, warning banner, quick-action row, settings row, and footer hints, sizing `panel_w`/`panel_h` proportionally to `fontH` and `DisplaySize`.
  - Replaced hardcoded `26.0f` button heights and fixed `itemW`/`qBtnW` with full-width auto-height outfit rows (`-1.0f, 0.0f`), auto-sized quick-action buttons (`0.0f, 0.0f`), and an auto-sized header `" X "` close button.
  - Removed `ImGuiWindowFlags_NoResize`, added `ImGuiWindowFlags_HorizontalScrollbar` safety net, used dynamic negative-Y `##dtcs_skins_scroll` (with guaranteed `>= 3.5`-row minimum height fallback on cramped viewports), and preserved user drag/resize (`FirstUseEver`) while re-anchoring pos & size on viewport, font, or `EN ↔ RU` language changes.
  - Bumped `kModVersion` to `"1.1.1"` (`src/hooks.cpp`); assets (`120` `.skin`, `320` PNG, `skins.toml`) unchanged.
- **Verification (`v1.1.1`):**
  - Independent audit (`ui-critic`, 2 rounds, verified against `dirttown.exe`): caught EN→RU pos drift, tight-viewport `BeginChild` collapse, and unmeasured warning/`extraCats` lines; all fixed and re-verified → **`VERDICT: PASS`**.
  - MSVC x64 Release (`/MT /W4 /WX /Brepro`, 0 warnings), **`7/7` tests PASS** + `ctest 1/1` (live `dirttown.exe` `26/26` AOBs + `--skip-game-exe`, strictly `KERNEL32.dll`-only + 20/20 dynamic MASM trampolines + LIVE `CreateDXGIFactory1/2`, including `Test 7` HiDPI/4K mock-ImGui layout verification).

---

## v1.1.0 — 2026-12-26 (+20 New Procedural 3D Outfits — 40 Total, Wardrobe Category Counters)

### Summary
- Expanded the pack from 20 to **40 distinct procedural 3D character outfits** (+5 per category; skins `01..20` preserved untouched):
  - **Construction (`10`):** added `#21` Asphalt Paver, `#22` Structural Ironworker, `#23` Master Mason, `#24` Industrial Painter, `#25` Pipefitter.
  - **Heavy Machinery (`11`):** added `#26` Dozer Operator, `#27` Heavy Haul Escort, `#28` Fuel Tanker Driver, `#29` Motor Grader Op, `#30` Heavy Lift Chief.
  - **Specialist (`10`):** added `#31` Hazmat Responder, `#32` Hydraulic Specialist, `#33` Mine Rescue, `#34` Quarry Security, `#35` Site Geologist.
  - **Expedition (`9`):** added `#36` Swamp Recovery, `#37` Taiga Forester, `#38` Alpine Climber, `#39` Desert Convoy, `#40` Night Shift Ops.
- Extended procedural asset pipeline (`tools/skin_catalog.py`, `tools/mesh_parts.py`, `tools/gear_parts.py`, `tools/texture_baker.py`, `tools/build_skins.py`, `tools/validate_skins.py`, `tools/render_previews.py`):
  - Added 20 unique 3D headgear builders (`_add_hood_shroud`, `_add_neck_buff`, fluted aluminum hat, reversed pipefitter hard hat, strobe escort cap, raised FR shield, hazmat hood + gas mask, bump cap + loupe, cork pith helmet, oilskin sou'wester, Siberian fur treukh, keffiyeh + agal, dual-barrel floodlight beanie, etc.) and 20 unique 3D body gear assemblies with verified summer/winter arm clearance (`SCBA` tank + corrugated hose, crane remote belly-box, HVLP spray gun, Stillson pipe wrench, coiled winch strap + hook, camelbak hydration tube, ice axe + rope pack, shoulder strobe, etc.).
  - Added 3 new procedural clothing fabric generators (`paint_splatter`, `hazmat_suit`, `taiga_camo`) + tile patterns (`canvas`, `shemagh`, `hazard`).
  - Generated **441 total asset files** in `assets/character_skins/`: `skins.toml` (`version = "1.1.0"`), **120** `DIGS` v2 `.skin` meshes (`head_01..40`, `gear_01..40`, `gear_01_w..40_w`), and **320** `1024×1024` RGB PNG textures.
  - Rendered two `1920×1080` (`5×4`) contact sheets (`docs/preview_grid.png` `#01–#20` and `docs/preview_grid_2.png` `#21–#40`) plus updated `1280×720` (`< 880 KiB`) Workshop cover `workshop/preview.png`.
- Updated `dxgi.dll` to **`v1.1.0`** (`src/hooks.cpp`, `src/wardrobe_ui.cpp`, `tests/test_character_skins.cpp`):
  - Added dynamic per-category outfit counters to `F8` Wardrobe filter chips (`All (44)`, `Construction (10)`, `Machinery (11)`, `Services (10)`, `Expedition (9)`, `Vanilla (4)`) and widened Wardrobe panel from `430 px` to `460 px`.
  - Expanded unit test `Test 1` to validate 40-skin TOML catalog parsing & injection (`44` total outfits).

---

## v1.0.1 — 2026-12-26 (Windows 10/11 Launch Fix, Loader-Lock Removal & F8 Wardrobe Cursor/Keyboard Fix)

### Root Causes Fixed
1. **Windows 10 / non-`C:\Windows` launch failure (`0xC0000139 STATUS_ENTRYPOINT_NOT_FOUND`):**
   - `v1.0.0` used static PE linker forwarders (`#pragma comment(linker, "/EXPORT:...=C:\\Windows\\System32\\dxgi.<name>,@1..@20")`) including Windows 11-only `DXGIDisableVBlankVirtualization` and fixed Win11 ordinals. On Windows 10 or non-`C:\Windows` installs, Windows failed to resolve the forwarded entrypoint and refused to start `dirttown.exe`.
   - **Fix:** Replaced static forwarders with a dynamic runtime x64 trampoline proxy (`src/dxgi.def` named exports + `src/dxgi_trampolines.asm` MASM x64 tail-jump trampolines preserving `RCX`/`RDX`/`R8`/`R9`, `XMM0..XMM3`, and 16-byte stack alignment + `src/dxgi_proxy.cpp` using `GetSystemDirectoryW` + `LoadLibraryW` inside `InitOnceExecuteOnce`). Missing OS-version-specific exports (such as Win11-only `DXGIDisableVBlankVirtualization` on Win10) return `E_NOTIMPL` (`0x80004001`) safely instead of crashing. Static imports remain strictly **`KERNEL32.dll`-only**.
2. **Windows Loader Lock deadlock risk in `DllMain`:**
   - `v1.0.0` ran `log::Init`, file I/O, AOB scanning, and `MinHook` (`CreateToolhelp32Snapshot` + `SuspendThread` + `VirtualProtect`) synchronously inside `DllMain(DLL_PROCESS_ATTACH)`, risking startup deadlocks with Steam/NVIDIA/Discord/RTSS overlays and sibling proxy DLLs (`VERSION.dll`, `WINMM.dll`).
   - **Fix:** Stripped `DllMain(DLL_PROCESS_ATTACH)` to `DisableThreadLibraryCalls`, `GET_MODULE_HANDLE_EX_FLAG_PIN`, recording `g_selfModule`, and spawning a worker thread. Core hooks (`read_asset`, `asset_exists`, `emit_garments`) are now installed strictly outside Loader Lock via idempotent `EnsureCoreInstalledOnce()` (`InitOnceExecuteOnce`), triggered both on the first `CreateDXGIFactory` / `CreateDXGIFactory1` / `CreateDXGIFactory2` call (~30 ms into startup, well before `avatar.toml` is read) and by the worker thread before `InstallUiAsync()`. On unsupported `dirttown.exe` branches (e.g., public branch instead of `staging4`), logs a clear warning, installs 0 hooks, and forwards DXGI transparently so the game always launches.
3. **F8 Wardrobe mouse cursor locked/hidden during 3D gameplay (Steam reports: D0ZER1ST & K.Plotnikof):**
   - Disassembled `dirttown.exe` (`staging4` `0.2.0`, SDL3 + Dear ImGui `1.92.9`) and verified Dirt Town's mouse-lock helper `set_mouse_locked(SDL_Window*, bool)` at `RVA 0x00989be0` (calls `SDL_SetWindowRelativeMouseMode` + toggles `ImGuiConfigFlags_NoMouse` `0x10`), main-loop LMB gate at `RVA 0x00956878` (`io->WantCaptureMouse` at `ImGuiIO+0xC8`), main-loop mouse-lock & hotkey gate at `RVA 0x00957afa` / `0x0095694a` (`io->WantTextInput` at `ImGuiIO+0xCA`), and `ImGui_ImplSDL3_NewFrame` cursor check at `RVA 0x018b3ce6` (`io->MouseDrawCursor` at `ImGuiIO+0x71`).
   - **Fix (Mouse):** While the `F8` Wardrobe is open, `Hook_hud_overlay` sets `io->WantTextInput` (`+0xCA`) and `io->WantCaptureMouse` (`+0xC8`), triggering Dirt Town's own native `set_mouse_locked(win, false)` (`SDL_SetWindowRelativeMouseMode(win, false)` + clears `ImGuiConfigFlags_NoMouse` + shows the native Windows OS cursor via `ImGui_ImplSDL3_NewFrame`) and blocking world LMB/ESC/WASD bleed-through. Because `ImGui::NewFrame()` clears `WantTextInput` every frame, closing the Wardrobe (or transitioning to Pause/Forward Station/Main Menu) automatically restores the exact native cursor state with zero leakage and full `Mod Economy` (`VERSION.dll`) Forward Station coexistence.
   - **Fix (Keyboard):** Added full edge-triggered keyboard navigation (focused window only, lazily resolved `user32.dll`) while the Wardrobe is open: `Up`/`Down` (and `PageUp`/`PageDown`) cycles and immediately equips previous/next skin in the filtered list, `Left`/`Right` switches category filter, `R` picks a random skin, `Esc` closes the Wardrobe (with a 2-frame `WantTextInput` cooldown so `Esc` never opens Dirt Town's Pause Menu), plus a 1-line RU/EN keyboard hint in the Wardrobe footer.

### Verification
- **Build:** MSVC x64 (`cl.exe 19.51` + `ml64.exe 14.51`, Ninja Release, `/MT /W4 /WX /utf-8 /Brepro`, `ASM_MASM`) — 0 warnings, 0 errors.
- **Automated Tests (`ctest` + live `dirttown.exe` + `CI=true --skip-game-exe`):** 6/6 tests PASS, including `KERNEL32.dll`-only static imports, 20/20 dynamic MASM trampoline exports (0 static PE forwarders, 0 hardcoded `C:\Windows\System32\dxgi` strings), **LIVE `LoadLibraryW(dxgi.dll)` + `CreateDXGIFactory1` / `CreateDXGIFactory2` execution**, 26/26 AOB + dual `0xE9` compatibility, and live binary verification of `0x00989be0`, `0x00956878` (`+0xC8`), `0x00957afa` (`+0xCA`), and `0x018b3ce6` (`+0x71`).

---

## v1.0.0 — 2026-12-25 (Initial Public Release)

### Summary
- Created **20 distinct procedural 3D character outfits** in realistic industrial / construction / heavy machinery / rescue / expedition style (4 categories: Construction, Heavy Machinery, Specialist, Expedition) using Blender 5.3.0 procedural `bmesh` modeling + k-NN 74-bone skin weight transfer + procedural PBR-baked `1024x1024` RGB PNG textures. Zero vanilla assets redistributed and zero neural-network image generation.
- Generated `assets/character_skins/` (**221 files, 72.35 MB**): `skins.toml` (`version = "1.0.0"`), 60 `DIGS` v2 `.skin` files (`head_01..20`, `gear_01..20`, plus winter-clearance `gear_01_w..20_w`), and 160 `1024x1024` RGB PNG textures.
- Implemented minimal native x64 proxy **`dxgi.dll`** (MSVC `/MT`, `KERNEL32.dll`-only static imports, 20/20 `dxgi` forwarders `@1..@20` to `C:\Windows\System32\dxgi`, never modifies `data.pack` so co-op `data stamps` remain untouched):
  - Hooks `read_asset` (`RVA 0x1358d90`), `asset_exists` (`RVA 0x1355f00`), and `emit_garments` (`RVA 0x0ddf660`) via AOB signatures with dual cross-check on `g_local_outfit` (`RVA 0x1fe0678`).
  - Injects all 20 custom `[[figure.outfit]]` entries into `avatar.toml` in memory (vanilla outfits `0..3` preserved untouched; total `23` outfits in summer and winter).
  - Serves virtual `avatar/dtskins/*` `.skin` and `.png` files directly from `<Dirt Town>\character_skins\` with path-traversal protection.
  - Built-in RU/EN ImGui 1.92.9 **Wardrobe (`F8`, configurable `F7..F10`)** chained cooperatively on top of `VERSION.dll` (`Dirt Town: Mod Economy`) with dual `0xE9` trampoline tolerance (`hud_overlay` and `imgui_push_id_str`), live outfit switching, toast notifications, and atomic persistence in `character_skins_config.toml`.
- Added GitHub Actions CI workflow (`.github/workflows/release.yml`) with offline tests, `SHA256SUMS.txt`, and SLSA `actions/attest-build-provenance@v2`.

### Verification
- **Offline asset validator (`tools/validate_skins.py`):** 20/20 skins, 60/60 `.skin` (`DIGS` v2, byte-exact 74 joints + `inv_bind`, weight sum 255, CCW winding > 99%, no NaN/Inf), 160/160 `1024x1024` RGB PNGs — PASS (both live against `data.pack` and `--ci`).
- **Offline & live-binary C++ tests (`test_character_skins.exe`):** 6/6 tests PASS (`KERNEL32.dll`-only import table, 20/20 `dxgi` export forwarders, 7/7 core AOB + 19/19 UI AOB against `dirttown.exe` including simulated `0xE9` trampolines on `hud_overlay` and `imgui_push_id_str`, TOML injection, path-traversal guard, atomic config roundtrip).
- **Live game run #1 & #2 in Dirt Town `0.2.0` (`staging4`) alongside `VERSION.dll` (`Mod Economy v1.2.0`) and `WINMM.dll` (`Dirt Town Radio v0.3.0`):**
  - 0 crashes, 0 crash dumps.
  - `dxgi.dll` chained cleanly over `VERSION.dll` (`hud_e9=true, push_id_e9=true`), `VERSION.dll` installed 24/24 hooks, `WINMM.dll` observed `firstFrame` and launched companion.
  - Engine loaded `23` outfits in summer and winter, all `60/60` custom `.skin` meshes (~145 ms), and rendered selected outfit #4 (`site_foreman`) loading all 5 custom `1024x1024` PNG textures (`head_01.png`, `gear_01.png`, `boots_01.png`, `shorts_01.png`, `flannel_01.png`) on the main menu backdrop.
  - **Save-Guard SHA-256 verification:** 25/25 files (`saves/`, `player/`, `settings.machine.toml`, core game files) byte-identical (0 mismatches).
