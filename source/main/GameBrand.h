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
#define GAME_SLOGAN          "The world is alive, and so is your engine"   // of this major release, see CHANGELOG.md
// "0.1" is a major release, "0.1.2" the second hotfix for it. Set by the Windows build (rigit/VERSION, rigit/tools/release.py); a local build is "dev" and never updates.
#ifndef GAME_VERSION
#   define GAME_VERSION      "dev"
#endif
#define GAME_HOME_WINDOWS    "Rig It"     // Documents\My Games\...
#define GAME_HOME_LINUX      ".rigit"
#define GAME_PAK_FILENAME    "rigit.pak"
#define GAME_HOTFIX_FILENAME "hotfix.pak"  // what changed since the last major release; optional

// Updates: GitHub releases tagged "v<version>". Each has RigIt-Setup-<version>.exe, the whole game; a hotfix also has
// RigIt-Hotfix-<version>.exe with only what changed since its major release.
#define GAME_UPDATE_REPO     "Matt-RS6/Rig-It"

// Game scripts, always loaded at startup (comma separated, from the game data file)
#define GAME_SCRIPTS         "rigit_tow_rope.as,rigit_game.as"

// What the 'Play' button starts
#define GAME_START_MAP       "rigit_world.terrn2"
#define GAME_TEST_MAP        "rigit_test.terrn2"   // test level: garage, lift, every item
#define GAME_START_VEHICLE   "rigit_pickup.truck"
