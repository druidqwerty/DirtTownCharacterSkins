#include "hooks.h"
#include "logger.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <atomic>
#include <cwchar>

namespace {

std::atomic<bool> g_attached{false};
std::atomic<bool> g_stopping{false};

bool IsTargetGameProcess() {
    wchar_t exePath[1024]{};
    const DWORD len = GetModuleFileNameW(
        nullptr,
        exePath,
        static_cast<DWORD>(sizeof(exePath) / sizeof(exePath[0]))
    );
    if (len == 0 || len >= static_cast<DWORD>(sizeof(exePath) / sizeof(exePath[0]))) {
        return false;
    }

    const wchar_t* base = exePath;
    for (const wchar_t* p = exePath; *p != L'\0'; ++p) {
        if (*p == L'\\' || *p == L'/') {
            base = p + 1;
        }
    }
    return _wcsicmp(base, L"dirttown.exe") == 0;
}

DWORD WINAPI WorkerProc(LPVOID /*param*/) {
    if (g_stopping.load(std::memory_order_acquire)) {
        return 0;
    }

    // Phase 1 (outside DllMain / Loader Lock): serialized via InitOnceExecuteOnce with CreateDXGIFactory*.
    if (dtcs::hooks::EnsureCoreInstalledOnce()) {
        // Phase 2 (worker thread): cooperatively chain hud_overlay + ImGui wardrobe after VERSION.dll.
        dtcs::hooks::InstallUiAsync();
    }
    return 0;
}

} // namespace

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ulReason, LPVOID lpReserved) {
    switch (ulReason) {
    case DLL_PROCESS_ATTACH:
        DisableThreadLibraryCalls(hModule);
        if (IsTargetGameProcess()) {
            // Strictly minimal DllMain: ZERO MinHook, ZERO file I/O, ZERO AOB scanning under Loader Lock.
            HMODULE pinnedMod = nullptr;
            (void)GetModuleHandleExW(
                GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
                reinterpret_cast<LPCWSTR>(&DllMain),
                &pinnedMod
            );
            (void)pinnedMod;

            g_stopping.store(false, std::memory_order_release);
            dtcs::hooks::NotifyProcessAttach(hModule);
            g_attached.store(true, std::memory_order_release);

            HANDLE hThread = CreateThread(nullptr, 0, WorkerProc, nullptr, 0, nullptr);
            if (hThread) {
                CloseHandle(hThread);
            }
        }
        break;

    case DLL_PROCESS_DETACH:
        g_stopping.store(true, std::memory_order_release);
        if (g_attached.exchange(false, std::memory_order_acq_rel)) {
            const bool processTerminating = (lpReserved != nullptr);
            dtcs::hooks::Shutdown(processTerminating);
            dtcs::log::Shutdown(processTerminating);
        }
        break;

    default:
        break;
    }
    return TRUE;
}
