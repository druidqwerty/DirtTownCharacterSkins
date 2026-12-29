cmake_minimum_required(VERSION 3.20)
project(dirttown_character_skins LANGUAGES C CXX ASM_MASM)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

# Static MSVC runtime (/MT) so dxgi.dll has zero VC++ redistributable dependencies.
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

# Enforce strictly KERNEL32.dll-only imports at link time (no user32/shell32/advapi32/ole32).
if(MSVC)
    set(CMAKE_C_STANDARD_LIBRARIES "kernel32.lib" CACHE STRING "" FORCE)
    set(CMAKE_CXX_STANDARD_LIBRARIES "kernel32.lib" CACHE STRING "" FORCE)
endif()

# Third-party: MinHook (static)
if(NOT TARGET minhook)
    set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
    add_subdirectory(third_party/minhook)
    if(TARGET minhook AND MSVC)
        target_compile_options(minhook PRIVATE /W0 /Brepro)
    endif()
endif()

# Native dxgi.dll proxy (dynamic runtime MASM trampolines, Win10 & Win11 compatible)
# + Dirt Town character skins hooks & ImGui wardrobe
add_library(dxgi SHARED
    src/dxgi.def
    src/dxgi_trampolines.asm
    src/dxgi_proxy.cpp
    src/logger.cpp
    src/aob.cpp
    src/skins_catalog.cpp
    src/skin_sync.cpp
    src/config.cpp
    src/wardrobe_ui.cpp
    src/hooks.cpp
    src/dllmain.cpp
)
set_target_properties(dxgi PROPERTIES
    PREFIX ""
    OUTPUT_NAME "dxgi"
    SUFFIX ".dll"
)
target_include_directories(dxgi PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)
target_compile_definitions(dxgi PRIVATE
    $<$<COMPILE_LANGUAGE:C,CXX>:WIN32_LEAN_AND_MEAN;NOMINMAX;UNICODE;_UNICODE>
)
if(MSVC)
    target_compile_options(dxgi PRIVATE
        $<$<COMPILE_LANGUAGE:C,CXX>:/W4;/WX;/utf-8;/Brepro>
    )
    target_link_options(dxgi PRIVATE /Brepro)
endif()
target_link_libraries(dxgi PRIVATE minhook)

# Offline unit + PE/AOB verification test suite
add_executable(test_character_skins
    tests/test_character_skins.cpp
    src/logger.cpp
    src/aob.cpp
    src/skins_catalog.cpp
    src/skin_sync.cpp
    src/config.cpp
    src/wardrobe_ui.cpp
)
target_include_directories(test_character_skins PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)
target_compile_definitions(test_character_skins PRIVATE
    WIN32_LEAN_AND_MEAN
    NOMINMAX
    UNICODE
    _UNICODE
)
if(MSVC)
    target_compile_options(test_character_skins PRIVATE /W4 /WX /utf-8 /Brepro)
    target_link_options(test_character_skins PRIVATE /Brepro)
endif()

enable_testing()
add_test(
    NAME test_character_skins
    COMMAND test_character_skins $<TARGET_FILE:dxgi> "" "${CMAKE_CURRENT_SOURCE_DIR}/assets"
)

# Optional test dependency only. Never linked into or shipped with the proxy.
set(DTCS_IMGUI_DIR "" CACHE PATH "Path to Dear ImGui v1.92.9-docking for the headless interaction test")
if(DTCS_IMGUI_DIR)
    get_filename_component(DTCS_IMGUI_DIR "${DTCS_IMGUI_DIR}" ABSOLUTE)
    add_library(wardrobe_imgui_reference STATIC
        ${DTCS_IMGUI_DIR}/imgui.cpp
        ${DTCS_IMGUI_DIR}/imgui_draw.cpp
        ${DTCS_IMGUI_DIR}/imgui_tables.cpp
        ${DTCS_IMGUI_DIR}/imgui_widgets.cpp
    )
    target_include_directories(wardrobe_imgui_reference SYSTEM PUBLIC "${DTCS_IMGUI_DIR}")
    add_executable(test_wardrobe_imgui
        tests/test_wardrobe_imgui.cpp src/wardrobe_ui.cpp src/config.cpp src/skins_catalog.cpp
    )
    target_link_libraries(test_wardrobe_imgui PRIVATE wardrobe_imgui_reference)
    target_include_directories(test_wardrobe_imgui PRIVATE src)
    target_compile_definitions(test_wardrobe_imgui PRIVATE WIN32_LEAN_AND_MEAN NOMINMAX UNICODE _UNICODE)
    if(MSVC)
        target_compile_options(test_wardrobe_imgui PRIVATE /W4 /WX /utf-8 /Brepro)
    endif()
    add_test(NAME test_wardrobe_imgui COMMAND test_wardrobe_imgui
        "${CMAKE_CURRENT_SOURCE_DIR}/assets" "${DTCS_IMGUI_DIR}/misc/fonts/Roboto-Medium.ttf")
endif()
