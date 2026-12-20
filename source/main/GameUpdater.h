/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Added 2026-12-20.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file
/// @brief Checks GitHub for a newer build, downloads its installer and runs it.

#pragma once

#include <string>

namespace RoR {
namespace GameUpdater {

enum class State { IDLE, CHECKING, UP_TO_DATE, AVAILABLE, DOWNLOADING, READY, FAILED };

void        StartCheck();          //!< Runs in the background; call once at startup
State       GetState();
int         GetLatestBuild();
float       GetProgress();         //!< 0..1 while downloading
std::string GetError();
void        StartDownload();       //!< Only when AVAILABLE
bool        LaunchInstaller();     //!< Only when READY; the game should quit afterwards

} // namespace GameUpdater
} // namespace RoR
