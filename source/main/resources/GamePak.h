/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Added 2026-12-20.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file
/// @brief The single game data file.
///
/// `rigit.pak` is an ordinary ZIP whose entries are stored uncompressed, and each entry is itself a ZIP
/// (`resources/icons.zip`, `content/pickup.zip`...). The whole file is held in memory and the inner ZIPs are
/// registered with OGRE as "EmbeddedZip" archives, so nothing is ever unpacked to disk.

#pragma once

#include <ctime>
#include <string>
#include <vector>

namespace RoR {
namespace GamePak {

/// OGRE archive type to use with the names returned below
extern const char* const ARCHIVE_TYPE;

/// Loads the file. Call once, after OGRE root exists. Returns false if the file is missing or damaged.
bool Mount(std::string const& path);
bool IsMounted();

/// Is this name an archive inside the mounted pak?
std::string Normalize(std::string path); //!< Backslashes to '/', as used inside the pak
bool Contains(std::string const& archive_name);

/// Composes archive name, i.e. "resources/icons.zip" -> "rigit.pak/resources/icons.zip"
std::string ArchiveName(std::string const& entry);

/// Lists archive names of all game content (vehicles, maps)
std::vector<std::string> ListContent();

/// Modification time of the pak itself
std::string GetRelease(); //!< The major release rigit.pak belongs to, "0.1"; hotfixes are made for one of them
std::time_t GetModifiedTime();

} // namespace GamePak
} // namespace RoR
