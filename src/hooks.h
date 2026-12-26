#pragma once

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

namespace dtcs::hooks {

// Records our HMODULE during DllMain(DLL_PROCESS_ATTACH) without performing I/O or MinHook work.
void NotifyProcessAttach(HMODULE selfModule);

// Phase 1 (outside DllMain / Loader Lock, serialized via InitOnceExecuteOnce):
// Called from both the worker thread and the first CreateDXGIFactory* call so core hooks
// (read_asset, asset_exists, emit_garments) are guaranteed active before avatar.toml is read.
// Gracefully no-ops with a warning on unsupported game builds so the game always launches.
bool EnsureCoreInstalledOnce();

// Phase 2 (worker thread): cooperatively waits for VERSION.dll (Mod Economy) to hook hud_overlay
// if present, resolves optional UI AOB targets (accepting 0xE9 trampolines), and hooks hud_overlay.
void InstallUiAsync();

// Clean shutdown from DllMain(DLL_PROCESS_DETACH).
void Shutdown(bool processTerminating);

} // namespace dtcs::hooks
