#pragma once
#include <cstdint>
#include <string>

namespace dtcs::hooks {

// Phase 1 (synchronous in DllMain): loads config & skins catalog, resolves core AOB targets,
// and installs read_asset + asset_exists hooks BEFORE dirttown.exe main() starts.
bool InstallCoreSync(uintptr_t moduleBase, const std::wstring& dllDir);

// Phase 2 (worker thread): cooperatively waits for VERSION.dll (Mod Economy) to hook hud_overlay
// if present, resolves optional UI AOB targets (accepting 0xE9 trampoline), and hooks hud_overlay.
void InstallUiAsync();

// Clean shutdown from DllMain(DLL_PROCESS_DETACH).
void Shutdown(bool processTerminating);

} // namespace dtcs::hooks
