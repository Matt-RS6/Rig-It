/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2020 Petr Ohlidal

    For more information, see http://www.rigsofrods.org/

    Rigs of Rods is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.

    Rigs of Rods is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with Rigs of Rods. If not, see <http://www.gnu.org/licenses/>.
*/

///    @file   PlatformUtils.cpp
///    @author Petr Ohlidal
///    @date   05/2014


#include "PlatformUtils.h"
#include "Application.h"

#ifdef _MSC_VER
    #include <Windows.h>
    #include <shlobj.h> // SHGetFolderPathW()
    #include <shellapi.h> // ShellExecute()
#else
    #include <sys/types.h>
    #include <sys/stat.h>
    #include <unistd.h> // readlink()
#endif

#include <OgrePlatform.h>
#include <OgreFileSystem.h>
#include <string>
#include <condition_variable>
#include <cstdio>
#include <fstream>
#include <map>
#include <mutex>
#include <set>
#include <thread>

namespace RoR {

#ifdef _MSC_VER

// -------------------------- File/path utils for MS Windows --------------------------
// Based on research in https://github.com/only-a-ptr/filepaths4rigs

char PATH_SLASH = '\\';

std::wstring MSW_Utf8ToWchar(const char* path) 
{
    if( path == nullptr || path[0] == 0 )
    {
        RoR::Log("[RoR] Internal error: MSW_Utf8ToWchar() received empty input");
        return std::wstring();
    }

    int size_needed = MultiByteToWideChar(CP_UTF8, 0, &path[0], -1, NULL, 0); // Doc: https://msdn.microsoft.com/en-us/library/windows/desktop/dd319072(v=vs.85).aspx
    std::wstring out_wstr( size_needed, 0 );
    int raw_result = MultiByteToWideChar(CP_UTF8, 0, &path[0], -1, &out_wstr[0], size_needed);
    if (raw_result <= 0)
    {
        RoR::LogFormat("[RoR] Internal error: MSW_Utf8ToWchar() could not convert UTF-8 to UTF-16; MultiByteToWideChar() returned %d", raw_result);
        return std::wstring();
    }
    return out_wstr;
}

DWORD MSW_GetFileAttrs(const char* path)
{
    if (path == nullptr || path[0] == 0)
    {
        return INVALID_FILE_ATTRIBUTES;
    }

    std::wstring wpath = MSW_Utf8ToWchar(path);
    // Function reference: https://msdn.microsoft.com/en-us/library/windows/desktop/aa364944(v=vs.85).aspx
    // File attribute constants: https://msdn.microsoft.com/en-us/library/windows/desktop/gg258117(v=vs.85).aspx
    return GetFileAttributesW(wpath.c_str());
}

std::string MSW_WcharToUtf8(const wchar_t* wstr) // wstr _must_ be NUL-terminated!
{
    if( wstr == nullptr || wstr[0] == 0 )
    {
        RoR::Log("[RoR] Internal error: MSW_WcharToUtf8() received empty input");
        return std::string();
    }

    const int dst_size = WideCharToMultiByte(CP_UTF8, 0, &wstr[0], -1, nullptr, 0, nullptr, nullptr);
    std::string dst(dst_size, 0); // Construct by length and initial value
    int raw_result = WideCharToMultiByte(CP_UTF8, 0, &wstr[0], -1, &dst[0], dst_size, nullptr, nullptr);
    if (raw_result <= 0)
    {
        RoR::LogFormat("[RoR] Internal error: MSW_WcharToUtf8() could not convert UTF-16 to UTF-8; WideCharToMultiByte() returned %d", raw_result);
        return std::string();
    }
    return dst;
}

bool WriteWholeFile(std::string const& path, std::string const& text)
{
    const std::wstring to = MSW_Utf8ToWchar(path.c_str()), beside = to + L".new"; auto write = [&](std::wstring const& name)
    {
        HANDLE f = CreateFileW(name.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr); if (f == INVALID_HANDLE_VALUE) return false;
        DWORD done = 0; const bool ok = WriteFile(f, text.data(), (DWORD)text.size(), &done, nullptr) && done == text.size(); if (ok) FlushFileBuffers(f); CloseHandle(f); return ok;
    };
    if (write(beside)) for (int i = 0; i < 8; i++) { if (MoveFileExW(beside.c_str(), to.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) return true; Sleep(12); }
    return write(to);
}

bool ReadWholeFile(std::string const& path, std::string& text)
{
    HANDLE f = CreateFileW(MSW_Utf8ToWchar(path.c_str()).c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr); if (f == INVALID_HANDLE_VALUE) return false;
    text.clear(); char b[16384]; DWORD n = 0; bool ok; while ((ok = ReadFile(f, b, sizeof b, &n, nullptr) != 0) && n > 0) text.append(b, n); CloseHandle(f); return ok;
}

bool FileExists(const char *path)
{
    DWORD file_attrs = MSW_GetFileAttrs(path);
    return (file_attrs != INVALID_FILE_ATTRIBUTES && ! (file_attrs & FILE_ATTRIBUTE_DIRECTORY));
}

bool FolderExists(const char* path)
{
    DWORD file_attrs = MSW_GetFileAttrs(path);
    return (file_attrs != INVALID_FILE_ATTRIBUTES && (file_attrs & FILE_ATTRIBUTE_DIRECTORY));
}

void CreateFolder(const char* path)
{
    if (!FolderExists(path))
    {
        std::wstring wpath = MSW_Utf8ToWchar(path);
        CreateDirectoryW(wpath.c_str(), nullptr);
    }
}

std::string GetUserHomeDirectory()
{
    std::wstring out_wstr(MAX_PATH, 0); // Length limit imposed by the function, see https://msdn.microsoft.com/en-us/library/windows/desktop/bb762181(v=vs.85).aspx
    HRESULT hres = SHGetFolderPathW(nullptr, CSIDL_PERSONAL, nullptr, SHGFP_TYPE_CURRENT, &out_wstr[0]);
    if (hres != S_OK)
    {
        RoR::LogFormat("[RoR] Internal error: GetUserHomeDirectory() failed; SHGetFolderPathW() returned %ld", static_cast<long>(hres));
        return std::string();
    }

    return MSW_WcharToUtf8(out_wstr.c_str());
}

std::string GetExecutablePath()
{
    const int BUF_SIZE = 500;
    std::wstring out_wstr(BUF_SIZE, 0);
    DWORD res = GetModuleFileNameW(nullptr, &out_wstr[0], BUF_SIZE);
    if (res <= 0)
    {
        RoR::LogFormat("[RoR] Internal error: GetExecutablePath() failed; GetModuleFileNameW() returned %d", static_cast<int>(res));
        return std::string();
    }

    return MSW_WcharToUtf8(out_wstr.c_str());
}

void OpenUrlInDefaultBrowser(std::string const& url)
{
    ::ShellExecute(0, 0, url.c_str(), 0, 0 , SW_SHOW );
}

#else

// -------------------------- File/path utils for Linux/*nix --------------------------

char PATH_SLASH = '/';

bool WriteWholeFile(std::string const& path, std::string const& text)
{
    const std::string beside = path + ".new"; { std::ofstream f(beside, std::ios::binary); f << text; f.flush(); if (!f) return false; }
    return std::rename(beside.c_str(), path.c_str()) == 0;
}

bool ReadWholeFile(std::string const& path, std::string& text)
{
    std::ifstream f(path, std::ios::binary); if (!f) return false;
    text.assign(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>()); return !f.bad();
}

bool FileExists(const char *path)
{
    struct stat st;
    return (stat(path, &st) == 0);
}

bool FolderExists(const char* path)
{
    struct stat st;
    return (stat(path, &st) == 0);
}

void CreateFolder(const char* path)
{
    mkdir(path, S_IRWXU | S_IRWXG | S_IROTH | S_IXOTH);
}

std::string GetUserHomeDirectory()
{
    return getenv("HOME");
}

std::string GetExecutablePath()
{
    const int BUF_SIZE = 500;
    std::string buf_str(BUF_SIZE, 0);
    // Linux or POSIX assumed; http://stackoverflow.com/a/625523
    if (readlink("/proc/self/exe", &buf_str[0], BUF_SIZE-1) == -1)
    {
        RoR::LogFormat("[RoR] Internal error: GetExecutablePath() failed; readlink() sets errno to %d", static_cast<int>(errno));
        return std::string();
    }

    return std::move(buf_str);
}

void OpenUrlInDefaultBrowser(std::string const& url)
{
    std::string buf = "xdg-open '" + url + "'"; // the callers escape what goes in a query, quotes included
    ::system(buf.c_str());
}

#endif // _MSC_VER

// -------------------------- File/path common utils --------------------------

std::string GetParentDirectory(const char* src_buff)
{
    const char* start = src_buff;
    size_t count = strlen(src_buff);
    // Trim trailing separator(s)
    for (;;)
    {
        if (count == 0) { return std::string(); }
        if (start[count - 1] != PATH_SLASH) { break; }
        --count;
    }
    // Remove last path entry
    for (;;)
    {
        if (count == 0) { return std::string(); }
        if (start[count - 1] == PATH_SLASH) {break; }
        --count;
    }
    // Trim rear separator(s)
    for (;;)
    {
        if (count == 0) { return std::string(); }
        if (start[count - 1] != PATH_SLASH) { break; }
        --count;
    }
    
    return std::string(start, count);
}

std::time_t GetFileLastModifiedTime(std::string const & path)
{
    Ogre::FileSystemArchiveFactory factory;
    Ogre::Archive* fs_archive = factory.createInstance(path, /*readOnly*/true);
    std::time_t time = fs_archive->getModifiedTime(path);
    factory.destroyInstance(fs_archive);
    return time;
}

// -------------------------- Rig It: files written while the game goes on --------------------------

namespace {
struct LaterWriter
{
    std::mutex lock; std::condition_variable wake, done; std::map<std::string, std::string> waiting; std::set<std::string> failed; bool busy = false, quit = false; std::thread hand;
    ~LaterWriter() { { std::lock_guard<std::mutex> l(lock); quit = true; } wake.notify_all(); if (hand.joinable()) hand.join(); }
    void Work()
    {
        std::unique_lock<std::mutex> l(lock);
        for (;;)
        {
            wake.wait(l, [&] { return quit || !waiting.empty(); }); if (waiting.empty()) return;
            const std::string path = waiting.begin()->first, text = std::move(waiting.begin()->second); waiting.erase(waiting.begin()); busy = true; l.unlock();
            bool ok = false; try { ok = WriteWholeFile(path, text); } catch (...) {}
            l.lock(); busy = false; if (ok) failed.erase(path); else failed.insert(path); done.notify_all();
        }
    }
};
LaterWriter s_later;
}

bool WriteWholeFileLater(std::string const& path, std::string const& text)
{
    bool ok; { std::lock_guard<std::mutex> l(s_later.lock); ok = s_later.failed.count(path) == 0; s_later.waiting[path] = text; if (!s_later.hand.joinable()) s_later.hand = std::thread([] { s_later.Work(); }); }
    s_later.wake.notify_all(); return ok;
}

void FinishWriting()
{
    std::unique_lock<std::mutex> l(s_later.lock); s_later.done.wait(l, [] { return s_later.waiting.empty() && !s_later.busy; });
}
} // namespace RoR
