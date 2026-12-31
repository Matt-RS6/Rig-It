/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: for trying co-op out with several games on one PC. A line made bad on purpose, and a record of how everybody's vehicles move. Both sleep unless an environment variable names a file

#pragma once

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <map>
#include <random>
#include <string>

namespace RoR { namespace CoopTest {

inline double Clock() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }      // the same in every game on this PC

/// What a line does to everything that is sent, in order as TCP keeps it
struct Way
{
    float delay = 0.f, uneven = 0.f, every = 0.f, hold = 0.f, rate = 0.f;               //!< s, s, s, s, bytes per s
    std::deque<std::pair<double, std::string>> under; size_t held = 0; double free = 0., last = 0.; std::string there; std::minstd_rand dice;
    /// Takes what fits into the buffer; `there` is what has got through by now
    void Push(std::string& out, double now)
    {
        size_t at = 0; while (at < out.size() && held < 256000)
        {
            const size_t n = std::min<size_t>(out.size() - at, 1400); double t = std::max(now, free); if (rate > 1.f) t += n / rate; free = t; t += delay + uneven * (dice() % 1000) * .001; if (every > .1f) { const double in = std::fmod(t, every); if (in < hold) t += hold - in; }
            last = std::max(last, t); under.push_back({ last, out.substr(at, n) }); held += n; at += n;
        } out.erase(0, at); while (!under.empty() && under.front().first <= now) { there += under.front().second; held -= under.front().second.size(); under.pop_front(); }
    }
};

/// RIGIT_COOP_LINE is a file with five numbers, read again every second: delay ms, uneven by up to ms, a hiccup every s, that long ms, upload kB/s (0: as fast as it goes)
class Line
{
public:
    bool On() { static const char* const f = std::getenv("RIGIT_COOP_LINE"); if (!f) return false; const double now = Clock(); if (now - m_read > 1.) { m_read = now; std::ifstream i(f); float v[5] = {}; for (float& x : v) i >> x; m_set.delay = v[0] * .001f; m_set.uneven = v[1] * .001f; m_set.every = v[2]; m_set.hold = v[3] * .001f; m_set.rate = v[4] * 1000.f; } return true; }
    std::string& Through(long long line, std::string& out) { Way& w = m_ways[line]; w.delay = m_set.delay; w.uneven = m_set.uneven; w.every = m_set.every; w.hold = m_set.hold; w.rate = m_set.rate; w.Push(out, Clock()); return w.there; }
    void Forget(long long line) { m_ways.erase(line); }
private:
    double m_read = -9.; Way m_set; std::map<long long, Way> m_ways;
};

/// RIGIT_COOP_LOG is what the files begin with, one for each player. A line: what, clock, vehicle, the driver's clock, place, ahead, speed. s: shown here, o: worked out here, b: bytes sent in the last second
class Record
{
public:
    bool On() const { static const bool on = std::getenv("RIGIT_COOP_LOG") != nullptr; return on; }
    void Moves(int me, char what, int key, double stamp, double x, double y, double z, float ax, float ay, float az, float speed) { if (this->Open(me)) std::fprintf(m_file, "%c %.4f %d %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.3f\n", what, Clock(), key, stamp, x, y, z, ax, ay, az, speed); }
    /// Everything that moves, as it is sent to someone who hears it all: what rigit/tools/check/coop_motion.cpp reads
    void Keep(int me, std::string const& picture) { if (!this->On() || picture.empty()) return; if (!m_kept) m_kept = std::fopen((std::string(std::getenv("RIGIT_COOP_LOG")) + std::to_string(me) + ".rec").c_str(), "wb"); if (!m_kept) return; const uint32_t n = (uint32_t)picture.size(); std::fwrite(&n, 4, 1, m_kept); std::fwrite(picture.data(), 1, n, m_kept); }
    void Sent(int type, size_t n) { m_bytes[type & 31] += n; }
    void Beat(int me) { const double now = Clock(); if (now - m_told < 1.) return; const double s = m_told > 0. ? now - m_told : 1.; m_told = now; if (!this->Open(me)) return; std::fprintf(m_file, "b %.4f", now); for (int i = 0; i < 32; i++) if (m_bytes[i]) std::fprintf(m_file, " %d:%.0f", i, m_bytes[i] / s); std::fprintf(m_file, "\n"); std::fflush(m_file); if (m_kept) std::fflush(m_kept); for (size_t& b : m_bytes) b = 0; }
private:
    bool Open(int me) { if (!this->On()) return false; if (!m_file) m_file = std::fopen((std::string(std::getenv("RIGIT_COOP_LOG")) + std::to_string(me)).c_str(), "w"); return m_file != nullptr; }
    std::FILE *m_file = nullptr, *m_kept = nullptr; double m_told = 0.; size_t m_bytes[32] = {};
};

} } // namespace
