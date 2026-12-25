# MODLOG — Dirt Town: Character Skins Pack (20 Outfits)

- **Game:** Dirt Town (`AppID 5275590`, Steam beta branch `staging4`, build `0.2.0` / `20263572033`)
- **Author:** druidqwerty (`SteamID64 76561198068633311`)
- **Repository:** `https://github.com/druidqwerty/DirtTownCharacterSkins`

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
