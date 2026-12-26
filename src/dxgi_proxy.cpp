#include "hooks.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <Windows.h>

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <string>

namespace {

constexpr size_t kDxgiExportCount = 20;

constexpr const char* kDxgiExportNames[kDxgiExportCount] = {
    "ApplyCompatResolutionQuirking",      // 0
    "CompatString",                       // 1
    "CompatValue",                        // 2
    "DXGIDumpJournal",                    // 3
    "PIXBeginCapture",                    // 4
    "PIXEndCapture",                      // 5
    "PIXGetCaptureState",                 // 6
    "SetAppCompatStringPointer",          // 7
    "UpdateHMDEmulationStatus",           // 8
    "CreateDXGIFactory",                  // 9
    "CreateDXGIFactory1",                 // 10
    "CreateDXGIFactory2",                 // 11
    "DXGID3D10CreateDevice",              // 12
    "DXGID3D10CreateLayeredDevice",       // 13
    "DXGID3D10GetLayeredDeviceSize",      // 14
    "DXGID3D10RegisterLayers",            // 15
    "DXGIDeclareAdapterRemovalSupport",   // 16
    "DXGIDisableVBlankVirtualization",    // 17 (Win11-only; safely nullptr -> E_NOTIMPL on Win10)
    "DXGIGetDebugInterface1",             // 18
    "DXGIReportAdapterConfiguration"      // 19
};

INIT_ONCE g_realDxgiOnce = INIT_ONCE_STATIC_INIT;
HMODULE g_realDxgiModule = nullptr;
std::atomic<void*> g_dxgiSlots[kDxgiExportCount]{};

BOOL CALLBACK LoadRealDxgiOnce(PINIT_ONCE /*initOnce*/, PVOID /*param*/, PVOID* /*context*/) {
    const DWORD savedLastError = GetLastError();

    std::wstring sysDir(MAX_PATH, L'\0');
    for (;;) {
        const UINT len = GetSystemDirectoryW(sysDir.data(), static_cast<UINT>(sysDir.size()));
        if (len == 0) {
            SetLastError(savedLastError);
            return TRUE;
        }
        if (len < sysDir.size()) {
            sysDir.resize(static_cast<size_t>(len));
            break;
        }
        if (sysDir.size() >= 32768) {
            SetLastError(savedLastError);
            return TRUE;
        }
        sysDir.resize(static_cast<size_t>(len) + 16);
    }

    if (!sysDir.empty() && sysDir.back() != L'\\' && sysDir.back() != L'/') {
        sysDir.push_back(L'\\');
    }
    sysDir.append(L"dxgi.dll");

    HMODULE selfMod = nullptr;
    (void)GetModuleHandleExW(
        GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
        reinterpret_cast<LPCWSTR>(&LoadRealDxgiOnce),
        &selfMod
    );

    HMODULE realMod = LoadLibraryW(sysDir.c_str());
    if (realMod && realMod != selfMod) {
        g_realDxgiModule = realMod;
        for (size_t i = 0; i < kDxgiExportCount; ++i) {
            FARPROC proc = GetProcAddress(realMod, kDxgiExportNames[i]);
            g_dxgiSlots[i].store(reinterpret_cast<void*>(proc), std::memory_order_release);
        }
    }

    SetLastError(savedLastError);
    return TRUE;
}

void EnsureRealDxgiLoaded() {
    InitOnceExecuteOnce(&g_realDxgiOnce, LoadRealDxgiOnce, nullptr, nullptr);
}

} // namespace

extern "C" void* dtcs_resolve_dxgi_slot(uint32_t idx) {
    if (idx >= kDxgiExportCount) {
        return nullptr;
    }

    // Trigger idempotent core hook installation on the first CreateDXGIFactory* call
    // (~30 ms after launch, strictly outside DllMain / Loader Lock and before avatar.toml is read).
    if (idx == 9u || idx == 10u || idx == 11u) {
        (void)dtcs::hooks::EnsureCoreInstalledOnce();
    }

    void* cached = g_dxgiSlots[idx].load(std::memory_order_acquire);
    if (cached) {
        return cached;
    }

    EnsureRealDxgiLoaded();
    return g_dxgiSlots[idx].load(std::memory_order_acquire);
}
