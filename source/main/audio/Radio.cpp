/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest. See Radio.h
*/

#include "Radio.h"

#include "Application.h"
#include "PlatformUtils.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <fstream>
#include <mutex>
#include <thread>

#ifdef USE_CURL
#   include <curl/curl.h>
#   include <curl/easy.h>
#endif
#ifdef USE_OPENAL
#   ifdef __APPLE__
#       include <OpenAL/al.h>
#       include <OpenAL/alc.h>
#   else
#       include <AL/al.h>
#       include <AL/alc.h>
#   endif
#endif

#define MINIMP3_IMPLEMENTATION
#define MINIMP3_NO_SIMD
#include "minimp3.h"

using namespace RoR;

namespace {
const double AHEAD = 8.0;       // seconds of music kept ready
const size_t LONGEST = 64;      // of a name typed in
std::string Lower(std::string s) { std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); }); return s; }
std::string Trim(std::string s) { while (!s.empty() && (unsigned char)s.back() <= ' ') s.pop_back(); size_t i = 0; while (i < s.size() && (unsigned char)s[i] <= ' ') i++; return s.substr(i); }
/// Stations write their titles in all kinds of ways; the game's font knows plain letters
std::string Plain(std::string const& s) { std::string o; for (unsigned char c : s) { if (c >= 32 && c < 127) o += (char)c; else if (c >= 0xC0) o += '?'; if (o.size() > 90) break; } return Trim(o); }
}

struct RoR::RadioStream
{
    struct Piece { std::vector<int16_t> pcm; int hz = 44100; };

    std::string       url;
    bool              probe = false;                     //!< only to see whether it works
    std::atomic<bool> stop{false}, done{false};
    std::atomic<int>  frames{0};
    std::mutex        lock;                              // guards everything below
    std::deque<Piece> ready; double seconds = 0.0;
    std::string       name, song, problem; int kbps = 0;

    // only the stream's own thread touches these
    mp3dec_t          dec; std::vector<uint8_t> in; size_t junk = 0;
    std::string       type, text; bool list = false; int meta_every = 0, meta_left = 0, meta_size = -1; std::string meta;

    void Fail(std::string const& s) { std::lock_guard<std::mutex> g(lock); if (problem.empty()) problem = s; }
#ifdef USE_CURL
    static size_t OnHeader(char* p, size_t size, size_t n, void* self) { ((RadioStream*)self)->Header(std::string(p, size * n)); return size * n; }
    static size_t OnData(char* p, size_t size, size_t n, void* self) { return ((RadioStream*)self)->Data((const uint8_t*)p, size * n) ? size * n : 0; }
    static int    OnTick(void* self, curl_off_t, curl_off_t, curl_off_t, curl_off_t) { return ((RadioStream*)self)->stop ? 1 : 0; }

    void Header(std::string line)
    {
        line = Trim(line); const std::string low = Lower(line); if (low.compare(0, 5, "http/") == 0 || low.compare(0, 4, "icy ") == 0) { type.clear(); meta_every = 0; return; } // after a redirect the headers start over
        const size_t c = line.find(':'); if (c == std::string::npos) return; const std::string key = low.substr(0, c), value = Trim(line.substr(c + 1));
        if (key == "content-type") type = Lower(value);
        else if (key == "icy-metaint") { meta_every = meta_left = std::max(0, std::min(1 << 20, std::atoi(value.c_str()))); }
        else if (key == "icy-name") { std::lock_guard<std::mutex> g(lock); name = Plain(value); }
        else if (key == "icy-br") { std::lock_guard<std::mutex> g(lock); kbps = std::atoi(value.c_str()); }
    }

    bool Data(const uint8_t* p, size_t n)
    {
        if (stop) return false;
        if (type.find("text/html") != std::string::npos) { this->Fail("That's a web page, not a stream"); return false; }
        if (type.find("aac") != std::string::npos || type.find("mp4") != std::string::npos) { this->Fail("Sends AAC. Only MP3 stations play here"); return false; }
        if (type.find("ogg") != std::string::npos || type.find("opus") != std::string::npos || type.find("flac") != std::string::npos) { this->Fail("Sends Ogg. Only MP3 stations play here"); return false; }
        const std::string low = Lower(url); if (type.find("mpegurl") != std::string::npos || type.find("scpls") != std::string::npos || type.find("text/plain") != std::string::npos || ((low.find(".m3u") != std::string::npos || low.find(".pls") != std::string::npos) && type.find("audio/mpeg") == std::string::npos)) list = true;
        if (list) { if (text.size() < 65536) text.append((const char*)p, n); return text.size() < 65536; }
        while (n > 0)
        {
            if (meta_every > 0 && meta_left == 0) // a note about the song sits between the music every so many bytes
            {
                if (meta_size < 0) { meta_size = *p * 16; meta.clear(); p++; n--; }
                const size_t k = std::min(n, (size_t)meta_size - meta.size()); meta.append((const char*)p, k); p += k; n -= k;
                if ((int)meta.size() < meta_size) return true;
                const size_t a = meta.find("StreamTitle='"); if (a != std::string::npos) { const size_t b = meta.find("';", a + 13); std::lock_guard<std::mutex> g(lock); song = Plain(meta.substr(a + 13, b == std::string::npos ? std::string::npos : b - a - 13)); }
                meta_size = -1; meta_left = meta_every; continue;
            }
            const size_t k = meta_every > 0 ? std::min(n, (size_t)meta_left) : n; in.insert(in.end(), p, p + k); p += k; n -= k; if (meta_every > 0) meta_left -= (int)k;
        }
        return this->Decode();
    }

    bool Decode()
    {
        size_t at = 0; int16_t pcm[MINIMP3_MAX_SAMPLES_PER_FRAME]; Piece out;
        while (in.size() - at > 3000 && !stop) // the decoder wants to see the next frame too
        {
            mp3dec_frame_info_t f; const int got = mp3dec_decode_frame(&dec, in.data() + at, (int)std::min(in.size() - at, (size_t)65536), pcm, &f);
            if (f.frame_bytes <= 0) { junk += in.size() - at - 1500; at = in.size() - 1500; break; }
            at += f.frame_bytes; if (got <= 0) { junk += f.frame_bytes; continue; }
            junk = 0; frames++; if (probe) { std::lock_guard<std::mutex> g(lock); if (kbps == 0) kbps = f.bitrate_kbps; if (frames > 20) return false; continue; }
            if (!out.pcm.empty() && out.hz != f.hz) { this->Push(out); out = Piece(); }
            out.hz = f.hz; const size_t was = out.pcm.size(); out.pcm.resize(was + got * 2); for (int i = 0; i < got; i++) for (int c = 0; c < 2; c++) out.pcm[was + i * 2 + c] = pcm[f.channels == 2 ? i * 2 + c : i];
            if (out.pcm.size() > (size_t)f.hz / 4) { this->Push(out); out = Piece(); }
        }
        if (!out.pcm.empty()) this->Push(out);
        in.erase(in.begin(), in.begin() + std::min(at, in.size()));
        if (junk > 262144 && frames == 0) { this->Fail("No MP3 music in it"); return false; }
        return !stop;
    }

    void Push(Piece& p)
    {
        for (;;) // enough ready? Then the server has to wait
        {
            { std::lock_guard<std::mutex> g(lock); if (seconds < AHEAD || stop) { seconds += p.pcm.size() / 2.0 / p.hz; ready.push_back(std::move(p)); return; } }
            std::this_thread::sleep_for(std::chrono::milliseconds(60));
        }
    }

    /// The first link in a playlist file
    static std::string LinkIn(std::string const& text)
    {
        for (size_t i = 0; (i = text.find("http", i)) != std::string::npos; i++) if (text.compare(i, 7, "http://") == 0 || text.compare(i, 8, "https://") == 0) { size_t e = i; while (e < text.size() && (unsigned char)text[e] > ' ') e++; return text.substr(i, e - i); }
        return "";
    }

    static void Run(std::shared_ptr<RadioStream> s)
    {
        for (int hop = 0; hop < 4 && !s->stop; hop++)
        {
            CURL* curl = curl_easy_init(); if (!curl) { s->Fail("Out of memory"); break; }
            mp3dec_init(&s->dec); s->in.clear(); s->text.clear(); s->type.clear(); s->list = false; s->junk = 0; s->meta_every = s->meta_left = 0; s->meta_size = -1;
            curl_slist* head = curl_slist_append(nullptr, "Icy-MetaData: 1"); curl_slist* icy = curl_slist_append(nullptr, "ICY 200 OK");
            curl_easy_setopt(curl, CURLOPT_URL, s->url.c_str()); curl_easy_setopt(curl, CURLOPT_USERAGENT, "RigIt-Radio/1.0"); curl_easy_setopt(curl, CURLOPT_HTTPHEADER, head); curl_easy_setopt(curl, CURLOPT_HTTP200ALIASES, icy);
            curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L); curl_easy_setopt(curl, CURLOPT_MAXREDIRS, 5L); curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 10L); curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L); curl_easy_setopt(curl, CURLOPT_FAILONERROR, 1L);
            curl_easy_setopt(curl, CURLOPT_LOW_SPEED_LIMIT, 200L); curl_easy_setopt(curl, CURLOPT_LOW_SPEED_TIME, 20L); if (s->probe) curl_easy_setopt(curl, CURLOPT_TIMEOUT, 15L);
#if LIBCURL_VERSION_NUM >= 0x075500
            curl_easy_setopt(curl, CURLOPT_PROTOCOLS_STR, "http,https"); curl_easy_setopt(curl, CURLOPT_REDIR_PROTOCOLS_STR, "http,https");
#else
            curl_easy_setopt(curl, CURLOPT_PROTOCOLS, (long)(CURLPROTO_HTTP | CURLPROTO_HTTPS)); curl_easy_setopt(curl, CURLOPT_REDIR_PROTOCOLS, (long)(CURLPROTO_HTTP | CURLPROTO_HTTPS));
#endif
#ifdef _WIN32
            curl_easy_setopt(curl, CURLOPT_SSL_OPTIONS, CURLSSLOPT_NATIVE_CA);
#endif
            curl_easy_setopt(curl, CURLOPT_HEADERFUNCTION, OnHeader); curl_easy_setopt(curl, CURLOPT_HEADERDATA, s.get()); curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, OnData); curl_easy_setopt(curl, CURLOPT_WRITEDATA, s.get());
            curl_easy_setopt(curl, CURLOPT_NOPROGRESS, 0L); curl_easy_setopt(curl, CURLOPT_XFERINFOFUNCTION, OnTick); curl_easy_setopt(curl, CURLOPT_XFERINFODATA, s.get());
            const CURLcode r = curl_easy_perform(curl); long code = 0; curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code); curl_easy_cleanup(curl); curl_slist_free_all(head); curl_slist_free_all(icy);
            if (s->stop || (s->probe && s->frames > 20)) break;
            if (s->list && (r == CURLE_OK || !s->text.empty()))
            {
                const std::string next = LinkIn(s->text); if (s->text.find("#EXT-X-") != std::string::npos) { s->Fail("An HLS stream. Look for the station's MP3 link"); break; }
                if (next.empty() || next == s->url) { s->Fail("The playlist has no link in it"); break; } s->url = next; continue;
            }
            if (r == CURLE_COULDNT_RESOLVE_HOST) s->Fail("No such address"); else if (r == CURLE_OPERATION_TIMEDOUT && s->frames == 0) s->Fail("No answer"); else if (r == CURLE_COULDNT_CONNECT) s->Fail("Nobody home at that address");
            else if (r == CURLE_HTTP_RETURNED_ERROR) s->Fail("The server says no (" + std::to_string(code) + ")"); else if (r == CURLE_UNSUPPORTED_PROTOCOL || r == CURLE_URL_MALFORMAT) s->Fail("Not a link. It starts with http:// or https://");
            else if (s->frames == 0) s->Fail(r == CURLE_OK ? "No MP3 music in it" : curl_easy_strerror(r)); else s->Fail("The station went quiet");
            break;
        }
        s->done = true;
    }
#endif // USE_CURL

    static std::shared_ptr<RadioStream> Start(std::string const& url, bool probe)
    {
        auto s = std::make_shared<RadioStream>(); s->url = Trim(url); s->probe = probe;
#ifdef USE_CURL
        std::thread(Run, s).detach();
#else
        s->Fail("This build has no internet"); s->done = true;
#endif
        return s;
    }
};

// ---------------------------------------------------------------- the list

Radio& Radio::Get() { static Radio radio; return radio; }

static std::string ListFile() { return PathCombine(App::sys_config_dir->getStr(), "radio.txt"); }

void Radio::Load()
{
    if (m_loaded) return; m_loaded = true; std::ifstream f(ListFile()); std::string line;
    while (std::getline(f, line) && m_stations.size() < 40) { const size_t c = line.find('|'); if (c == std::string::npos) continue; Station s; s.name = Trim(line.substr(0, c)); s.url = Trim(line.substr(c + 1)); if (!s.url.empty()) { s.state = WORKS; m_stations.push_back(s); } }
}

void Radio::Save()
{
    std::ofstream f(ListFile(), std::ios::trunc); for (Station const& s : m_stations) { if (Trim(s.url).empty() || s.state == BROKEN) continue; std::string n = Trim(s.name).substr(0, LONGEST); std::replace(n.begin(), n.end(), '|', '/'); f << n << '|' << Trim(s.url) << '\n'; }
}

void Radio::Check(size_t i)
{
    if (i >= m_stations.size()) return; Station& s = m_stations[i]; if (s.probe) s.probe->stop = true; s.probe = RadioStream::Start(s.url, true); s.state = CHECKING; s.note = "Listening in...";
}

// ---------------------------------------------------------------- playing

void Radio::Tune(std::string const& url)
{
    if (url == m_url) return; m_url = url; if (m_stream) { m_stream->stop = true; m_stream.reset(); } this->Silence(); m_retry = 0.f;
    if (!url.empty()) m_stream = RadioStream::Start(url, false);
}

std::string Radio::GetSong()
{
    if (!m_stream) return ""; std::lock_guard<std::mutex> g(m_stream->lock);
    if (!m_stream->problem.empty()) return m_stream->problem; if (m_stream->frames == 0) return "Tuning in..."; return !m_stream->song.empty() ? m_stream->song : !m_stream->name.empty() ? m_stream->name : "On the air";
}

void Radio::Silence()
{
#ifdef USE_OPENAL
    if (!m_ready) return; alSourceStop(m_source); ALint n = 0; alGetSourcei(m_source, AL_BUFFERS_PROCESSED, &n); while (n-- > 0) { ALuint b; alSourceUnqueueBuffers(m_source, 1, &b); } alSourcei(m_source, AL_BUFFER, 0); m_free = m_all; alGetError();
#endif
}

void Radio::Update()
{
    const double now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); const float dt = (float)std::min(0.5, now - m_last); m_last = now;
    for (Station& s : m_stations)
    {
        if (!s.probe || !s.probe->done) continue; std::lock_guard<std::mutex> g(s.probe->lock); const bool ok = s.probe->frames > 20;
        s.state = ok ? WORKS : BROKEN; s.note = ok ? "Works" + (s.probe->kbps > 0 ? ", " + std::to_string(s.probe->kbps) + " kbit/s" : "") : s.probe->problem; if (ok && Trim(s.name).empty()) s.name = s.probe->name.empty() ? "Station" : s.probe->name.substr(0, LONGEST);
    }
    bool changed = false; for (Station& s : m_stations) if (s.probe && s.probe->done) { s.probe.reset(); changed = true; } if (changed) this->Save();
    if (!m_stream) return;
    if (m_stream->done) // it dropped out: play what is left, then try again
    {
        bool left; { std::lock_guard<std::mutex> g(m_stream->lock); left = !m_stream->ready.empty(); }
        if (!left) { m_retry += dt; if (m_retry > 12.f) { m_retry = 0.f; m_stream = RadioStream::Start(m_url, false); return; } }
    }
#ifdef USE_OPENAL
    if (!m_ready)
    {
        if (m_failed || !alcGetCurrentContext()) return; alGetError(); alGenSources(1, &m_source); if (alGetError() != AL_NO_ERROR) { m_failed = true; return; }
        m_all.resize(10); alGenBuffers((ALsizei)m_all.size(), m_all.data()); m_free = m_all; alSourcei(m_source, AL_SOURCE_RELATIVE, AL_TRUE); alSource3f(m_source, AL_POSITION, 0.f, 0.f, 0.f); alSourcef(m_source, AL_ROLLOFF_FACTOR, 0.f); m_ready = true;
    }
    ALint n = 0; alGetSourcei(m_source, AL_BUFFERS_PROCESSED, &n); while (n-- > 0) { ALuint b = 0; alSourceUnqueueBuffers(m_source, 1, &b); m_free.push_back(b); }
    alSourcef(m_source, AL_GAIN, std::max(0.f, std::min(1.f, m_gain)));
    while (!m_free.empty())
    {
        RadioStream::Piece p; { std::lock_guard<std::mutex> g(m_stream->lock); if (m_stream->ready.empty()) break; p = std::move(m_stream->ready.front()); m_stream->ready.pop_front(); m_stream->seconds -= p.pcm.size() / 2.0 / p.hz; }
        // a small speaker in the dash, and what is left of it on the other side of the door
        const float cut = 9000.f + (700.f - 9000.f) * std::max(0.f, std::min(1.f, m_muffled)), k = 1.f - std::exp(-6.2832f * cut / p.hz); for (size_t i = 0; i < p.pcm.size(); i++) { float& l = m_low[i & 1]; l += (p.pcm[i] - l) * k; p.pcm[i] = (int16_t)l; }
        const ALuint b = m_free.back(); m_free.pop_back(); alBufferData(b, AL_FORMAT_STEREO16, p.pcm.data(), (ALsizei)(p.pcm.size() * 2), p.hz); alSourceQueueBuffers(m_source, 1, &b);
    }
    ALint state = 0, queued = 0; alGetSourcei(m_source, AL_SOURCE_STATE, &state); alGetSourcei(m_source, AL_BUFFERS_QUEUED, &queued); if (state != AL_PLAYING && queued >= 4) alSourcePlay(m_source);
    if (alGetError() != AL_NO_ERROR) this->Silence();
#endif
}

void Radio::Shutdown()
{
    this->Tune(""); for (Station& s : m_stations) if (s.probe) { s.probe->stop = true; s.probe.reset(); }
#ifdef USE_OPENAL
    if (m_ready && alcGetCurrentContext()) { alDeleteSources(1, &m_source); alDeleteBuffers((ALsizei)m_all.size(), m_all.data()); } m_ready = false; m_failed = true;
#endif
}
