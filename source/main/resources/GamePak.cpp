/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Added 2026-12-20.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

#include "GamePak.h"

#include "Application.h"
#include "GameBrand.h"
#include "PlatformUtils.h"

#include <OgreZip.h>

#include <cstdint>
#include <fstream>
#include <set>

using namespace RoR;

const char* const GamePak::ARCHIVE_TYPE = "EmbeddedZip";

namespace {

std::vector<Ogre::uint8> g_data; // Must stay put: OGRE keeps pointers into it
std::set<std::string>    g_archives;
std::time_t              g_mtime = 0;

uint32_t Read(size_t pos, int num_bytes) // Little endian
{
    uint32_t value = 0;
    for (int i = 0; i < num_bytes; i++)
        value |= static_cast<uint32_t>(g_data[pos + i]) << (8 * i);
    return value;
}

bool ParseDirectory()
{
    // Find the "end of central directory" record. It's 22 bytes plus a comment.
    const size_t size = g_data.size();
    if (size < 22)
        return false;
    size_t eocd = size - 22;
    const size_t lowest = (size > 22 + 0xFFFF) ? size - 22 - 0xFFFF : 0;
    while (Read(eocd, 4) != 0x06054b50)
    {
        if (eocd == lowest)
            return false;
        eocd--;
    }

    const uint32_t num_entries = Read(eocd + 10, 2);
    size_t pos = Read(eocd + 16, 4);
    for (uint32_t i = 0; i < num_entries; i++)
    {
        if (pos + 46 > size || Read(pos, 4) != 0x02014b50)
            return false;
        const uint32_t method     = Read(pos + 10, 2);
        const size_t   data_size  = Read(pos + 24, 4);
        const size_t   name_len   = Read(pos + 28, 2);
        const size_t   extra_len  = Read(pos + 30, 2);
        const size_t   notes_len  = Read(pos + 32, 2);
        const size_t   header_pos = Read(pos + 42, 4);
        if (pos + 46 + name_len > size || header_pos + 30 > size)
            return false;
        const std::string name(reinterpret_cast<const char*>(&g_data[pos + 46]), name_len);
        const size_t data_pos = header_pos + 30 + Read(header_pos + 26, 2) + Read(header_pos + 28, 2);
        if (method != 0 || data_pos + data_size > size) // 0 = stored
            return false;

        if (data_size > 0)
        {
            const std::string archive_name = GamePak::ArchiveName(name);
            Ogre::EmbeddedZipArchiveFactory::addEmbbeddedFile(archive_name, &g_data[data_pos], data_size, nullptr);
            g_archives.insert(archive_name);
        }
        pos += 46 + name_len + extra_len + notes_len;
    }
    return !g_archives.empty();
}

} // namespace

bool GamePak::Mount(std::string const& path)
{
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file)
        return false;
    g_data.resize(static_cast<size_t>(file.tellg()));
    file.seekg(0);
    if (!file.read(reinterpret_cast<char*>(g_data.data()), g_data.size()) || !ParseDirectory())
    {
        LOG("[RigIt] Game data file is damaged: " + path);
        return false;
    }
    g_mtime = GetFileLastModifiedTime(path);
    LOG("[RigIt] Mounted game data: " + path);
    return true;
}

bool GamePak::IsMounted()
{
    return !g_archives.empty();
}

std::string GamePak::Normalize(std::string path)
{
    // Windows builds paths with backslashes; names inside the pak always use '/'
    for (char& c : path) { if (c == '\\') c = '/'; }
    return path;
}

bool GamePak::Contains(std::string const& archive_name)
{
    return g_archives.find(Normalize(archive_name)) != g_archives.end();
}

std::string GamePak::ArchiveName(std::string const& entry)
{
    return std::string(GAME_PAK_FILENAME) + "/" + entry;
}

std::vector<std::string> GamePak::ListContent()
{
    const std::string prefix = ArchiveName("content/");
    std::vector<std::string> result;
    for (std::string const& name : g_archives)
    {
        if (name.compare(0, prefix.size(), prefix) == 0)
            result.push_back(name);
    }
    return result;
}

std::time_t GamePak::GetModifiedTime()
{
    return g_mtime;
}
