# archipelago.dll: the game side of Skylanders Giants for Archipelago, as a code mod for
# GiantsRecomp (docs in mod/README.md). Needs only a C++23 compiler: no SDK, no game code.
#
#   cmake -S mod -B mod/build -DCMAKE_BUILD_TYPE=Release
#   cmake --build mod/build --config Release
#
# Then copy archipelago.dll into the mods folder next to giantsrecompiled.exe.

cmake_minimum_required(VERSION 3.20)
project(skylanders_giants_archipelago LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)
set(CMAKE_VISIBILITY_INLINES_HIDDEN ON)

add_library(archipelago SHARED
    src/main.cpp
    src/host.cpp
    src/archipelago/ap_bridge.cpp
    src/archipelago/ap_challenges.cpp
    src/archipelago/ap_chapters.cpp
    src/archipelago/ap_collection.cpp
    src/archipelago/ap_level_cap.cpp
    src/archipelago/ap_script_trace.cpp
    src/archipelago/ap_state.cpp
    src/archipelago/ap_upgrades.cpp
    src/archipelago/ap_deathlink.cpp)
# The automatic test cycle's commands (tools/playtest): off, and never in a DLL for players.
option(ARCHIPELAGO_DEVTEST "Developer: build the test cycle's commands into archipelago.dll" OFF)
if(ARCHIPELAGO_DEVTEST)
    target_sources(archipelago PRIVATE src/archipelago/ap_devtest.cpp)
    target_compile_definitions(archipelago PRIVATE ARCHIPELAGO_DEVTEST)
endif()
target_include_directories(archipelago PRIVATE include src)
set_target_properties(archipelago PROPERTIES PREFIX "")

if(MSVC)
    # The C and C++ runtimes inside the DLL, so it needs nothing the game doesn't already have.
    set_property(TARGET archipelago PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    target_compile_options(archipelago PRIVATE /utf-8 /W4 /permissive-)
else()
    target_compile_options(archipelago PRIVATE -Wall -Wextra)
    find_package(Threads REQUIRED)
    target_link_libraries(archipelago PRIVATE Threads::Threads)
endif()

# A stand-in for the game that loads the mod and checks what it does (mod/test/smoke_host.cpp).
include(CTest)
if(BUILD_TESTING)
    add_executable(smoke_host test/smoke_host.cpp)
    target_include_directories(smoke_host PRIVATE include)
    if(NOT WIN32)
        target_link_libraries(smoke_host PRIVATE ${CMAKE_DL_LIBS})
    endif()
    add_test(NAME smoke COMMAND smoke_host $<TARGET_FILE:archipelago>)
endif()
