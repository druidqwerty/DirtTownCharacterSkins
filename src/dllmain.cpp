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
#include <cstdint>
#include <cwchar>
#include <string>

namespace {

bool g_started = false;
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

std::wstring GetModuleDirectory(HMODULE hModule) {
    std::wstring path(512, L'\0');
    for (;;) {
        const DWORD written = GetModuleFileNameW(hModule, path.data(), static_cast<DWORD>(path.size()));
        if (written == 0) {
            return {};
        }
        if (written < path.size()) {
            path.resize(static_cast<size_t>(written));
            break;
        }
        if (path.size() >= 32768) {
            return {};
        }
        path.resize(path.size() * 2);
    }

    const size_t sep = path.find_last_of(L"\\/");
    if (sep == std::wstring::npos) {
        return {};
    }
    return path.substr(0, sep);
}

DWORD WINAPI UiWorkerProc(LPVOID /*param*/) {
    if (g_stopping.load(std::memory_order_acquire)) {
        return 0;
    }
    dtcs::hooks::InstallUiAsync();
    return 0;
}

} // namespace

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ulReason, LPVOID lpReserved) {
    switch (ulReason) {
    case DLL_PROCESS_ATTACH:
        DisableThreadLibraryCalls(hModule);
        if (IsTargetGameProcess()) {
            HMODULE pinnedMod = nullptr;
            (void)GetModuleHandleExW(
                GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
                reinterpret_cast<LPCWSTR>(&DllMain),
                &pinnedMod
            );
            (void)pinnedMod;

            g_stopping.store(false, std::memory_order_release);
            const std::wstring dllDir = GetModuleDirectory(hModule);
            if (!dllDir.empty()) {
                dtcs::log::Init(dllDir + L"\\dirttown_character_skins.log");
                const uintptr_t moduleBase = reinterpret_cast<uintptr_t>(GetModuleHandleW(nullptr));
                // Phase 1 synchronous: hook read_asset + asset_exists before dirttown.exe main() reads avatar.toml.
                const bool coreOk = dtcs::hooks::InstallCoreSync(moduleBase, dllDir);
                g_started = true;

                // Phase 2 async: install hud_overlay + ImGui wardrobe cooperatively after VERSION.dll.
                if (coreOk) {
                    HANDLE hThread = CreateThread(nullptr, 0, UiWorkerProc, nullptr, 0, nullptr);
                    if (hThread) {
                        CloseHandle(hThread);
                    }
                }
            }
        }
        break;

    case DLL_PROCESS_DETACH:
        g_stopping.store(true, std::memory_order_release);
        if (g_started) {
            const bool processTerminating = (lpReserved != nullptr);
            dtcs::hooks::Shutdown(processTerminating);
            dtcs::log::Shutdown(processTerminating);
            g_started = false;
        }
        break;

    default:
        break;
    }
    return TRUE;
}
