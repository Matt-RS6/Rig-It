/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Added 2026-12-20.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file
/// @brief The game's name and starting setup, all in one place.
/// The program name is set in source/main/CMakeLists.txt, Windows file details in icon.rc, the installer in rigit/rigit.iss.

#pragma once

#define GAME_NAME            "Rig It"
#define GAME_VERSION         "0.1.0"
#define GAME_HOME_WINDOWS    "Rig It"     // Documents\My Games\...
#define GAME_HOME_LINUX      ".rigit"
#define GAME_PAK_FILENAME    "rigit.pak"

// Updates: GitHub releases tagged "build-<number>". GAME_BUILD is set by the Windows build; 0 = local build, never updates.
#define GAME_UPDATE_REPO     "Matt-RS6/Rig-It"
#ifndef GAME_BUILD
#   define GAME_BUILD        0
#endif

// Game scripts, always loaded at startup (comma separated, from the game data file)
#define GAME_SCRIPTS         "rigit_tow_rope.as,rigit_hud.as,rigit_lift.as"

// What the 'Play' button starts
#define GAME_START_MAP       "rigit_world.terrn2"
#define GAME_TEST_MAP        "rigit_test.terrn2"   // test level: garage, lift, every item
#define GAME_START_VEHICLE   "rigit_pickup.truck"
