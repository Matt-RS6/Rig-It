/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Added 2026-12-20.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

#include "GameUpdater.h"

#include "GamePak.h"

#include "Application.h"
#include "GameBrand.h"
#include "PlatformUtils.h"

#include <rapidjson/document.h>

#include <array>
#include <atomic>
#include <cstdio>
#include <mutex>
#include <thread>

#ifdef USE_CURL
#   include <curl/curl.h>
#endif
#ifdef _WIN32
#   include <windows.h>
#   include <shellapi.h>
#endif

using namespace RoR;

namespace {

std::atomic<GameUpdater::State> g_state{GameUpdater::State::IDLE};
std::atomic<float> g_progress{0.f};
std::mutex         g_mutex;          // Guards the strings below
std::string        g_error;
std::string        g_download_url;
std::string        g_installer_path;
std::string        g_title;
bool               g_small = false;  // a hotfix that fits this installation
float              g_megabytes = 0.f;

typedef std::array<int, 3> Version;
/// "0.1.2" -> 0, 1, 2; "0.1" -> 0, 1, 0; anything else -> -1
Version ReadVersion(std::string const& text)
{
    Version v = {{-1, -1, -1}}; int a = 0, b = 0, c = 0;
    if (std::sscanf(text.c_str(), "%d.%d.%d", &a, &b, &c) >= 2) v = {{a, b, c}};
    return v;
}

// A failed check is not worth bothering the player with (offline, no releases yet...)
void CheckFailed(std::string const& msg)
{
    RoR::LogFormat("[RigIt|Updater] %s", msg.c_str());
    g_state = GameUpdater::State::UP_TO_DATE;
}

void Fail(std::string const& msg)
{
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        g_error = msg;
    }
    RoR::LogFormat("[RigIt|Updater] %s", msg.c_str());
    g_state = GameUpdater::State::FAILED;
}

#ifdef USE_CURL
size_t WriteString(void* ptr, size_t size, size_t nmemb, std::string* out)
{
    out->append(static_cast<char*>(ptr), size * nmemb);
    return size * nmemb;
}

size_t WriteFile(void* ptr, size_t size, size_t nmemb, FILE* out)
{
    return fwrite(ptr, size, nmemb, out);
}

int Progress(void*, curl_off_t total, curl_off_t now, curl_off_t, curl_off_t)
{
    if (total > 0)
        g_progress = static_cast<float>(now) / static_cast<float>(total);
    return 0;
}

CURL* NewRequest(std::string const& url)
{
    CURL* curl = curl_easy_init();
    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_USERAGENT, "RigIt-Updater/" GAME_VERSION); // GitHub requires one
    curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
    curl_easy_setopt(curl, CURLOPT_FAILONERROR, 1L);
    curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 15L);
#ifdef _WIN32
    curl_easy_setopt(curl, CURLOPT_SSL_OPTIONS, CURLSSLOPT_NATIVE_CA);
#endif
    return curl;
}

void CheckThread()
{
    std::string body;
    CURL* curl = NewRequest("https://api.github.com/repos/" GAME_UPDATE_REPO "/releases/latest");
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteString);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &body);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 30L);
    CURLcode res = curl_easy_perform(curl);
    curl_easy_cleanup(curl);
    if (res != CURLE_OK)
        return CheckFailed(std::string("Could not check for updates: ") + curl_easy_strerror(res));

    // Releases are tagged "v<version>", see GameBrand.h
    rapidjson::Document doc;
    doc.Parse(body.c_str());
    if (doc.HasParseError() || !doc.IsObject() || !doc.HasMember("tag_name") || !doc["tag_name"].IsString())
        return CheckFailed("Could not read the update information");
    const std::string tag = doc["tag_name"].GetString();
    const Version latest = ReadVersion(tag.rfind("v", 0) == 0 ? tag.substr(1) : ""), mine = ReadVersion(GAME_VERSION);

    std::string url; bool small = false; float mb = 0.f;
    if (doc.HasMember("assets") && doc["assets"].IsArray())
    {
        for (auto const& asset : doc["assets"].GetArray())
        {
            if (!asset.HasMember("browser_download_url") || !asset["browser_download_url"].IsString())
                continue;
            const std::string u = asset["browser_download_url"].GetString();
            const float size = asset.HasMember("size") && asset["size"].IsNumber() ? static_cast<float>(asset["size"].GetDouble() / 1e6) : 0.f;
            const Version have = ReadVersion(GamePak::GetRelease()); // what is on the disk decides whether the small one fits
            if (u.find("/RigIt-Hotfix-") != std::string::npos && have[0] == latest[0] && have[1] == latest[1]) { url = u; small = true; mb = size; }
            else if (!small && u.find("/RigIt-Setup-") != std::string::npos) { url = u; mb = size; }
        }
    }

    RoR::LogFormat("[RigIt|Updater] This is %s, the latest is %s", GAME_VERSION, tag.c_str());
    if (mine[0] < 0 || latest <= mine || url.empty())
    {
        g_state = GameUpdater::State::UP_TO_DATE;
        return;
    }
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        g_download_url = url; g_small = small; g_megabytes = mb;
        g_title = doc.HasMember("name") && doc["name"].IsString() ? doc["name"].GetString() : ""; if (g_title.empty()) g_title = tag;
    }
    g_state = GameUpdater::State::AVAILABLE;
}

void DownloadThread()
{
    std::string url, path;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        url = g_download_url;
        path = PathCombine(App::sys_cache_dir->getStr(), "RigIt-Update.exe");
        g_installer_path = path;
    }
    FILE* file = fopen(path.c_str(), "wb");
    if (!file)
        return Fail("Could not save the update to " + path);

    CURL* curl = NewRequest(url);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteFile);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, file);
    curl_easy_setopt(curl, CURLOPT_NOPROGRESS, 0L);
    curl_easy_setopt(curl, CURLOPT_XFERINFOFUNCTION, Progress);
    CURLcode res = curl_easy_perform(curl);
    curl_easy_cleanup(curl);
    fclose(file);
    if (res != CURLE_OK)
        return Fail(std::string("Download failed: ") + curl_easy_strerror(res));
    g_progress = 1.f;
    g_state = GameUpdater::State::READY;
}
#endif // USE_CURL

} // namespace

void GameUpdater::StartCheck()
{
#ifdef USE_CURL
    if (g_state != State::IDLE)
        return;
    g_state = State::CHECKING;
    std::thread(CheckThread).detach();
#endif
}

void GameUpdater::StartDownload()
{
#ifdef USE_CURL
    if (g_state != State::AVAILABLE)
        return;
    g_progress = 0.f;
    g_state = State::DOWNLOADING;
    std::thread(DownloadThread).detach();
#endif
}

bool GameUpdater::LaunchInstaller()
{
#ifdef _WIN32
    std::string path;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        path = g_installer_path;
    }
    std::wstring wpath(path.begin(), path.end());
    // /SILENT shows only a progress bar; the installer starts the game again when done
    std::string home = App::sys_process_dir->getStr(); while (!home.empty() && (home.back() == '\\' || home.back() == '/')) home.pop_back(); // a backslash before the quote would swallow it
    int len = MultiByteToWideChar(CP_UTF8, 0, home.c_str(), -1, nullptr, 0); std::wstring whome(len > 0 ? len : 1, L'\0'); if (len > 0) MultiByteToWideChar(CP_UTF8, 0, home.c_str(), -1, &whome[0], len); whome.resize(wcslen(whome.c_str()));
    const std::wstring params = L"/SILENT /NORESTART /UPDATE" + (whome.size() > 3 ? L" /DIR=\"" + whome + L"\"" : std::wstring()); // where this game is, wherever that is
    HINSTANCE res = ShellExecuteW(nullptr, L"open", wpath.c_str(), params.c_str(), nullptr, SW_SHOWNORMAL);
    if (reinterpret_cast<INT_PTR>(res) <= 32)
    {
        Fail("Could not start the installer");
        return false;
    }
    return true;
#else
    Fail("Automatic updates only work on Windows");
    return false;
#endif
}

GameUpdater::State GameUpdater::GetState()   { return g_state; }
float GameUpdater::GetProgress()             { return g_progress; }

std::string GameUpdater::GetError()
{
    std::lock_guard<std::mutex> lock(g_mutex);
    return g_error;
}

std::string GameUpdater::GetTitle() { std::lock_guard<std::mutex> lock(g_mutex); return g_title; }
bool  GameUpdater::IsHotfix()       { std::lock_guard<std::mutex> lock(g_mutex); return g_small; }
float GameUpdater::GetMegabytes()   { std::lock_guard<std::mutex> lock(g_mutex); return g_megabytes; }
