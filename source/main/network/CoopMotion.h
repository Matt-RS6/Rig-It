/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: how somebody else's vehicle is sent and how it moves here. Nothing in here knows the engine, so it can be tried out on its own (rigit/tools/check/coop_motion.cpp).
/// A picture is where the vehicle is and how fast it goes and turns, exactly, and its shape as seen from its own frame, of which only what has changed is sent.
/// It is shown a little late, so there is a next picture to move towards. When that one is late too, the vehicle goes on the way it went. What turns out to have been
/// wrong about that is made up for over the next moments by going slower or faster: it never jumps, and never goes back

#pragma once

#include <OgreMatrix3.h>
#include <OgreQuaternion.h>
#include <OgreVector3.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <string>
#include <utility>
#include <vector>

namespace RoR { namespace CoopMotion {

using Ogre::Quaternion;
using Ogre::Vector3;

template<class T> inline T Within(T v, T low, T high) { return v < low ? low : v > high ? high : v; }

/// A place on the map. A float knows only every 2 mm of it out there, and a cab that jumps by those trembles
struct Place
{
    double x = 0., y = 0., z = 0.; Place() {} Place(double x_, double y_, double z_) : x(x_), y(y_), z(z_) {} explicit Place(Vector3 const& v) : x(v.x), y(v.y), z(v.z) {}
    Vector3 From(Place const& o) const { return Vector3((float)(x - o.x), (float)(y - o.y), (float)(z - o.z)); }
    Place   Plus(Vector3 const& d) const { return Place(x + d.x, y + d.y, z + d.z); }
};

/// A turn as axis times angle, and back
inline Quaternion Turned(Vector3 const& r) { const float a = r.length(); if (a < 1e-6f) return Quaternion::IDENTITY; const float s = std::sin(a * .5f) / a; return Quaternion(std::cos(a * .5f), r.x * s, r.y * s, r.z * s); }
inline Vector3 TurnOf(Quaternion const& q) { const float k = q.w < 0.f ? -1.f : 1.f; const Vector3 v(q.x * k, q.y * k, q.z * k); const float s = v.length(); return s < 1e-6f ? v * 2.f : v * (2.f * std::atan2(s, q.w * k) / s); }

/// speed: of `at`. spin: rad/s around the world's axes. t: on the driver's clock
struct Pose { double t = 0.; Place at; Quaternion turn = Quaternion::IDENTITY; Vector3 speed = Vector3::ZERO, spin = Vector3::ZERO; };

// ---------------------------------------------------------------- the driver's clock

/// What his clock says, from when his pictures arrive: the quickest ones count, the rest were held up on the way. It runs slow when his PC can't keep up
class Clock
{
public:
    void Heard(double sent, double now)
    {
        if (!m_beats.empty() && sent <= m_beats.back().first) { if (m_beats.back().first - sent < 5.) return; *this = Clock(); }
        m_beats.push_back({ sent, now }); while (m_beats.size() > 2 && (m_beats.size() > 120 || now - m_beats.front().second > 8.)) m_beats.pop_front();
        
        if (now - m_beats.front().second > .8) // from the quickest one of the first half to the quickest one of the second
        {
            size_t a = 0, b = m_beats.size() / 2; auto led = [&](size_t i) { return m_beats[i].first - m_beats[i].second; }; for (size_t i = 1; i < m_beats.size() / 2; i++) if (led(i) > led(a)) a = i; for (size_t i = b + 1; i < m_beats.size(); i++) if (led(i) > led(b)) b = i;
            if (m_beats[b].second - m_beats[a].second > .2) { const double r = Within((m_beats[b].first - m_beats[a].first) / (m_beats[b].second - m_beats[a].second), .02, 1.1); m_rate += ((std::abs(r - 1.) < .05 ? 1. : r) - m_rate) * .1; }
        }
        this->Reckon(); const double held = m_offset - (sent - m_rate * now); m_far = held > .5 ? m_far + 1 : 0;
        if (m_far >= 8) { while ((int)m_beats.size() > m_far) m_beats.pop_front(); m_far = 0; this->Reckon(); }                // he was in a menu, or the way has become longer: this is how it is now
        std::vector<double> l; for (size_t i = m_beats.size() > 60 ? m_beats.size() - 60 : 0; i < m_beats.size(); i++) l.push_back(m_offset - (m_beats[i].first - m_rate * m_beats[i].second));
        std::nth_element(l.begin(), l.begin() + (l.size() * 9) / 10, l.end()); const double late = l[(l.size() * 9) / 10]; m_late = m_late < 0. ? late : m_late + (late - m_late) * .12;
    }
    bool   Runs() const { return !m_beats.empty(); }
    double Says(double now) const { return m_offset + m_rate * now; }
    double Rate() const { return m_rate; }
    /// As little as the line allows: one picture, and nine out of ten of its delays. The tenth is what going on by oneself is for
    double Behind() const { return Within(.055 + std::max(m_late, 0.) * 1.1, .06, .4); }
    /// Where on his clock we are: goes on evenly, and only ever leans towards where it should be. The same for all of his vehicles, or a trailer would not stay behind its truck
    double Play(double now)
    {
        if (now == m_shown) return m_play; const double want = this->Says(now) - this->Behind(), went = now - m_shown; m_shown = now; if (m_play < 0. || std::abs(want - m_play) > 2.) return m_play = want;
        const double off = want - m_play; return m_play += went * m_rate * (1. + Within(off * .3, -.06, .06) + Within(off - Within(off, -.3, .3), -.3, .6) * .4);
    }
private:
    void Reckon() { m_offset = -1e18; for (auto const& b : m_beats) m_offset = std::max(m_offset, b.first - m_rate * b.second); }
    std::deque<std::pair<double, double>> m_beats; double m_rate = 1., m_offset = 0., m_late = -1., m_play = -1., m_shown = -1.; int m_far = 0;      //!< beats: sent and arrived
};

// ---------------------------------------------------------------- the way it goes

class Track
{
public:
    void Fresh() { m_poses.clear(); }                                                        //!< somebody else drives it now. It goes on from where it is
    void Begin(Pose const& p) { m_shown = p; m_has = true; m_play = -1.; }
    void Shift(Vector3 const& by) { m_shown.at = m_shown.at.Plus(by); }                      //!< it was put elsewhere than worked out here, and goes on from there
    bool Has() const { return m_has; }
    bool Knows() const { return !m_poses.empty(); }
    Pose const& Last() const { return m_poses.back(); }
    void Add(Pose p)
    {
        if (!m_poses.empty())
        {
            Pose l = m_poses.back(); if (p.t <= l.t) { if (l.t - p.t < 5.) return; m_poses.clear(); }
            else if (p.t - l.t > .12 && l.speed.squaredLength() < .0025f && l.spin.squaredLength() < .0025f) { l.t = p.t - .05; m_poses.push_back(l); }      // it stood there, and that is said only once a second
        } m_poses.push_back(p); while (m_poses.size() > 24) m_poses.pop_front();
    }
    /// Where he was then. Later than the last picture: where he most likely is by now
    Pose At(double t) const
    {
        size_t k = m_poses.size(); while (k > 0 && m_poses[k - 1].t > t) k--; if (k == m_poses.size()) return this->Guess(t); if (k > 0) return Between(m_poses[k - 1], m_poses[k], t);
        Pose o = m_poses.front(); const float e = (float)std::max(t - o.t, -.5); o.at = o.at.Plus(o.speed * e); o.turn = Turned(o.spin * e) * o.turn; o.t = t; return o;
    }
    /// What to draw. play: his clock. rate: how fast that runs. dt: ours since the last time
    Pose const& Show(double play, double rate, float dt)
    {
        m_jumped = false; if (m_poses.empty()) return m_shown; const Pose b = this->At(play); const float r = (float)rate; if (!m_has) { this->Land(b, play, r); return m_shown; } if (dt <= 0.f) return m_shown;
        const double before = m_play < 0. || std::abs(play - m_play - dt * rate) > .3 ? play - dt * rate : m_play; const Pose a = this->At(before); m_play = play; m_hold = this->Hold(play);
        Vector3 off = m_shown.at.From(a.at), run = m_shown.speed - a.speed * r, lean = TurnOf(m_shown.turn * a.turn.Inverse()), sway = m_shown.spin - a.spin * r;            // how far off it is, and how fast that changes
        const Vector3 went = b.at.From(a.at); if (off.length() > JUMP || lean.length() > 2.f || went.length() > 4.f + (a.speed.length() + b.speed.length()) * r * dt) { this->Land(b, play, r); return m_shown; }
        const Vector3 was = off; const float n = b.speed.length() * r; Ease(off, run, dt); Ease(lean, sway, dt); if (n > .3f) m_way = b.speed / b.speed.length();
        const float most = (2.f + .35f * n) * dt, did = off.distance(was); if (did > most) { off = was + (off - was) * (most / did); run = (off - was) / dt; }
        const float least = n > .3f ? .3f * n * dt : -.04f * dt, along = (went + off - was).dotProduct(m_way); if (was.dotProduct(m_way) > 0.f && along < least) { off += m_way * (least - along); run += m_way * (least / dt - n - run.dotProduct(m_way)); }      // too far ahead: it waits for him, rolling. It doesn't back up
        m_shown.at = b.at.Plus(off); m_shown.speed = b.speed * r + run; m_shown.turn = Turned(lean) * b.turn; m_shown.turn.normalise(); m_shown.spin = b.spin * r + sway; m_shown.t = play; return m_shown;
    }
    bool  Jumped() const { return m_jumped; }                                               //!< too far to make up for: it was put there
    float Holds() const { return m_hold; }                                                  //!< 1, or less when he hasn't been heard of for so long that it rolls to a stop
    static constexpr float JUMP = 9.f;
private:
    void Land(Pose const& p, double play, float r) { m_shown = p; m_shown.speed *= r; m_shown.spin *= r; m_has = m_jumped = true; m_play = play; m_hold = 1.f; }
    /// Critically damped: most of it is gone after a third of a second, and it starts and ends softly
    static void Ease(Vector3& off, Vector3& run, float dt) { const float w = 9.f, k = std::exp(-w * dt); const Vector3 c = (run + off * w) * dt; off = (off + c) * k; run = (run - c * w) * k; }
    float Hold(double t) const { const float e = (float)(t - m_poses.back().t); if (e <= 1.f) return 1.f; const float s = Within((e - 1.f) / 1.5f, 0.f, 1.f); return 1.f - s * s * (3.f - 2.f * s); }
    /// Through both places at the speed he had at each
    static Pose Between(Pose const& p, Pose const& q, double t)
    {
        const float T = (float)(q.t - p.t), s = (float)(t - p.t) / T, h0 = s * (s - 1.f) * (s - 1.f), h1 = s * s * (3.f - 2.f * s), h2 = s * s * (s - 1.f), v0 = (3.f * s - 1.f) * (s - 1.f), v1 = 6.f * s * (1.f - s), v2 = s * (3.f * s - 2.f); Pose o = p; o.t = t;
        const Vector3 d = q.at.From(p.at), a = p.speed * T, b = q.speed * T; if (d.distance((a + b) * .5f) > 3.f + 5.f * T * T) { o.speed = o.spin = Vector3::ZERO; return o; }      // it was put somewhere else
        o.at = p.at.Plus(a * h0 + d * h1 + b * h2); o.speed = (a * v0 + d * v1 + b * v2) / T;
        const Vector3 r = TurnOf(q.turn * p.turn.Inverse()), c = p.spin * T, e = q.spin * T; if (r.length() > 1.f || c.length() > 1.5f || e.length() > 1.5f) { o.turn = Turned(r * s) * p.turn; o.spin = r / T; return o; }
        o.turn = Turned(c * h0 + r * h1 + e * h2) * p.turn; o.spin = (c * v0 + r * v1 + e * v2) / T; return o;
    }
    /// He goes on as he went: at that speed, along that bend, up that hill. What he gained or lost by the pedals fades out, it was never going to last
    Pose Guess(double t) const
    {
        Pose o = m_poses.back(); const float e = (float)Within(t - o.t, 0., 2.5); o.t = t; if (e <= 0.f) return o;
        size_t k = m_poses.size() - 1; while (k > 0 && m_poses.back().t - m_poses[k].t < .09) k--; Pose const& w = m_poses[k]; const float T = (float)(m_poses.back().t - w.t), yaw = o.spin.y; Vector3 push = Vector3::ZERO; float rise = o.speed.y;
        if (T > .04f) { push = (o.speed - w.speed) / T - Vector3(yaw * o.speed.z, 0.f, -yaw * o.speed.x); push.y = 0.f; const float n = push.length(); if (n > 12.f) push *= 12.f / n; rise = o.at.From(w.at).y / T; }
        const Vector3 level(o.speed.x, 0.f, o.speed.z); Vector3 gone = Vector3::ZERO; float angle = 0.f; const int N = 12; const float h = e / N;
        auto speed = [&](float u, float turned) { Vector3 v = level + push * (.5f * (1.f - std::exp(-u / .5f))); if (v.dotProduct(level) <= 0.f) v = Vector3::ZERO; v = Quaternion(Ogre::Radian(turned), Vector3::UNIT_Y) * v; v.y = rise + (o.speed.y - rise) * std::exp(-u / .1f); return v * this->Hold(m_poses.back().t + u); };
        for (int i = 0; i < N; i++) { const float u = (i + .5f) * h, by = yaw * this->Hold(m_poses.back().t + u) * h; gone += speed(u, angle + by * .5f) * h; angle += by; }
        const Vector3 rock(o.spin.x, 0.f, o.spin.z); const float fade = std::exp(-e / .12f); o.at = o.at.Plus(gone); o.speed = speed(e, angle); o.turn = Quaternion(Ogre::Radian(angle), Vector3::UNIT_Y) * Turned(rock * (.12f * (1.f - fade))) * o.turn; o.spin = rock * fade; o.spin.y = yaw * this->Hold(t); return o;
    }

    std::deque<Pose> m_poses; Pose m_shown; bool m_has = false, m_jumped = false; double m_play = -1.; float m_hold = 1.f; Vector3 m_way = Vector3::ZERO;
};

// ---------------------------------------------------------------- how much the line takes

/// The other end says how much of everything has arrived. As long as that takes longer than the way there and back, nothing goes out that will be out of date anyway: the newest picture waits here, not five old ones on the way
class Pace
{
public:
    void Sent(size_t n) { m_sent += n; }
    void Off(double now) { if (m_marks.empty() || m_marks.back().first < m_sent) m_marks.push_back({ m_sent, now }); if (m_marks.size() > 4000) m_marks.pop_front(); }             //!< everything so far is on its way
    void There(uint64_t n, double now)
    {
        if (n > m_sent) return; double way = -1.; while (!m_marks.empty() && m_marks.front().first <= n) { way = now - m_marks.front().second; m_marks.pop_front(); } if (way < 0.) return;
        if (now - m_since > 5.) { m_since = now; m_before = m_quick; m_quick = way; } else m_quick = std::min(m_quick, way);
    }
    double Waits(double now) const { return m_marks.empty() ? 0. : now - m_marks.front().second; }
    double Way() const { const double w = std::min(m_quick, m_before); return w > 8. ? .2 : w; }                                                 //!< there and back at its best, s
    bool   Free(double now) const { return this->Waits(now) < .12 + 2. * this->Way(); }
private:
    uint64_t m_sent = 0; std::deque<std::pair<uint64_t, double>> m_marks; double m_quick = 9., m_before = 9., m_since = 0.;
};

// ---------------------------------------------------------------- what is sent of it

/// One moment of a vehicle. shape: 3 numbers for every node, mm from the frame's origin along its axes. Those of a wheel are seen from the hub and turn with it, so rolling changes only the angle
struct Picture
{
    struct Wheel { float angle = 0.f, spin = 0.f; };                                        //!< rad, rad/s
    Pose pose; int from = 0; unsigned no = 0;                                               //!< from: whose clock. no: goes up by one with every picture
    float rpm = 0.f, gas = 0.f, clutch = 0.f, steer = 0.f, brake = 0.f, speed = 0.f; int gear = 0, mode = 0; uint32_t lights = 0; unsigned char flags = 0;
    std::vector<Wheel> wheels; std::vector<int16_t> shape;
    int Nodes() const { return (int)shape.size() / 3; }
};

/// What the one at the other end of the line has been told about a vehicle, and what he told: both ends keep the same book, as nothing gets lost on the way
struct Told { std::vector<int16_t> shape; unsigned no = 0; double t = -99., whole = -99.; Picture last; };

static const int ROUGH = 2, MOST_NODES = 5000;                                              //!< mm a node may be off before it is worth sending

template<class T> inline void Put(std::string& o, T v) { o.append((const char*)&v, sizeof v); }
template<class T> inline bool Take(std::string const& b, size_t& at, T& v) { if (at + sizeof v > b.size()) return false; std::memcpy(&v, &b[at], sizeof v); at += sizeof v; return true; }
inline int16_t Small16(float v, float k) { return (int16_t)std::lround(Within(v * k, -32767.f, 32767.f)); }
template<class T> inline T Byte(float v, float k) { const float high = sizeof(T) == 1 && T(-1) < T(0) ? 127.f : 255.f; return (T)std::lround(Within(v * k, T(-1) < T(0) ? -127.f : 0.f, high)); }

/// For someone who has been told that much. Empty: nothing he would notice. still: he hears of it at least so often, s
inline std::string Write(Picture const& p, Told& told, int key, double still = 2.)
{
    const int n = p.Nodes(); const size_t W = p.wheels.size(); const bool known = told.shape.size() == p.shape.size() && !told.shape.empty(), whole = !known || p.pose.t - told.whole > 15.;
    std::vector<unsigned char> mask; std::string d; int changed = 0;
    if (!whole) { mask.assign((n + 7) / 8, 0); for (int i = 0; i < n; i++) { int16_t const* a = &p.shape[i * 3]; int16_t* b = &told.shape[i * 3]; const int x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; if (std::abs(x) <= ROUGH && std::abs(y) <= ROUGH && std::abs(z) <= ROUGH) continue; mask[i >> 3] |= 1 << (i & 7); changed++; if (std::abs(x) < 128 && std::abs(y) < 128 && std::abs(z) < 128) { Put(d, (int8_t)x); Put(d, (int8_t)y); Put(d, (int8_t)z); } else { Put(d, (int8_t)-128); for (int k = 0; k < 3; k++) Put(d, a[k]); } } }
    Picture const& l = told.last;
    if (!whole && !changed && p.pose.t - told.t < still && p.from == l.from && p.pose.at.From(l.pose.at).length() < .003f && TurnOf(p.pose.turn * l.pose.turn.Inverse()).length() < .002f && p.pose.speed.distance(l.pose.speed) < .02f && p.pose.spin.distance(l.pose.spin) < .02f
        && std::abs(p.rpm - l.rpm) < 40.f && std::abs(p.gas - l.gas) < .03f && std::abs(p.clutch - l.clutch) < .1f && std::abs(p.steer - l.steer) < .01f && std::abs(p.brake - l.brake) < .05f && std::abs(p.speed - l.speed) < .05f && p.gear == l.gear && p.mode == l.mode && p.lights == l.lights && p.flags == l.flags) return "";
    std::string o; o.reserve(96 + W * 4 + d.size() + mask.size()); Put(o, (uint16_t)key); Put(o, (int32_t)p.from); Put(o, p.pose.t); Put(o, (uint16_t)n); Put(o, (uint8_t)(whole ? 1 : changed ? 2 : 0)); Put(o, (uint8_t)std::min<size_t>(W, 255));
    for (double v : { p.pose.at.x, p.pose.at.y, p.pose.at.z }) Put(o, (int32_t)std::llround(Within(v * 8192., -2147483000., 2147483000.))); for (float v : { p.pose.turn.w, p.pose.turn.x, p.pose.turn.y, p.pose.turn.z }) Put(o, Small16(v, 32767.f)); for (int k = 0; k < 3; k++) Put(o, Small16(p.pose.speed[k], 200.f)); for (int k = 0; k < 3; k++) Put(o, Small16(p.pose.spin[k], 1000.f));
    Put(o, (uint16_t)Within(p.rpm, 0.f, 65535.f)); Put(o, Byte<uint8_t>(p.gas, 200.f)); Put(o, Byte<uint8_t>(p.clutch, 200.f)); Put(o, Small16(p.steer, 16000.f)); Put(o, Byte<uint8_t>(p.brake, 200.f)); Put(o, Small16(p.speed, 200.f)); Put(o, (int8_t)Within(p.gear, -100, 100)); Put(o, (uint8_t)Within(p.mode, 0, 4)); Put(o, p.lights); Put(o, p.flags);
    for (size_t i = 0; i < W && i < 255; i++) { Put(o, Small16(std::remainder(p.wheels[i].angle, Ogre::Math::TWO_PI), 10000.f)); Put(o, Small16(p.wheels[i].spin, 100.f)); }
    if (whole) { o.append((const char*)p.shape.data(), p.shape.size() * 2); told.shape = p.shape; told.whole = p.pose.t; }
    else if (changed) { o.append((const char*)mask.data(), mask.size()); o += d; for (int i = 0; i < n; i++) if (mask[i >> 3] >> (i & 7) & 1) for (int k = 0; k < 3; k++) told.shape[i * 3 + k] = p.shape[i * 3 + k]; }
    told.t = p.pose.t; told.last = p; told.last.shape.clear(); return o;
}

/// false: that isn't one. A picture whose shape we can't make out (he put a part on it, and we never saw the whole of it) has none, but says where the vehicle is
inline bool Read(std::string const& b, Told& told, int& key, Picture& p)
{
    size_t at = 0; uint16_t k = 0, n = 0; int32_t from = 0, c[3] = {}; uint8_t what = 0, W = 0; int16_t q[4] = {}, v[6] = {}; uint16_t rpm = 0; uint8_t gas = 0, clutch = 0, brake = 0, mode = 0; int8_t gear = 0; int16_t steer = 0, speed = 0; bool ok = Take(b, at, k) && Take(b, at, from) && Take(b, at, p.pose.t) && Take(b, at, n) && Take(b, at, what) && Take(b, at, W);
    for (int32_t& x : c) ok = ok && Take(b, at, x); for (int16_t& x : q) ok = ok && Take(b, at, x); for (int16_t& x : v) ok = ok && Take(b, at, x); ok = ok && Take(b, at, rpm) && Take(b, at, gas) && Take(b, at, clutch) && Take(b, at, steer) && Take(b, at, brake) && Take(b, at, speed) && Take(b, at, gear) && Take(b, at, mode) && Take(b, at, p.lights) && Take(b, at, p.flags);
    if (!ok || !std::isfinite(p.pose.t) || std::abs(p.pose.t) > 1e9 || n > MOST_NODES || mode > 4) return false; p.wheels.assign(W, Picture::Wheel()); for (Picture::Wheel& w : p.wheels) { int16_t a = 0, s = 0; if (!Take(b, at, a) || !Take(b, at, s)) return false; w.angle = a / 10000.f; w.spin = s / 100.f; }
    key = k; p.from = from; p.pose.at = Place(c[0] / 8192., c[1] / 8192., c[2] / 8192.); p.pose.turn = Quaternion(q[0] / 32767.f, q[1] / 32767.f, q[2] / 32767.f, q[3] / 32767.f); if (p.pose.turn.Norm() < .5f) return false; p.pose.turn.normalise();
    p.pose.speed = Vector3(v[0], v[1], v[2]) / 200.f; p.pose.spin = Vector3(v[3], v[4], v[5]) / 1000.f; p.rpm = rpm; p.gas = gas / 200.f; p.clutch = clutch / 200.f; p.steer = steer / 16000.f; p.brake = brake / 200.f; p.speed = speed / 200.f; p.gear = gear; p.mode = mode;
    if (what == 1) { if (b.size() != at + (size_t)n * 6) return false; told.shape.resize(n * 3); std::memcpy(told.shape.data(), &b[at], (size_t)n * 6); }
    else if (what == 2)
    {
        const size_t m = at; if ((at += (n + 7) / 8) > b.size()) return false; std::vector<int16_t> next = told.shape; const bool fits = next.size() == (size_t)n * 3; if (!fits) next.assign(n * 3, 0);
        for (int i = 0; i < n; i++) { if (!((unsigned char)b[m + (i >> 3)] >> (i & 7) & 1)) continue; int8_t d[3]; if (!Take(b, at, d[0])) return false; if (d[0] == -128) { for (int j = 0; j < 3; j++) if (!Take(b, at, next[i * 3 + j])) return false; } else { if (!Take(b, at, d[1]) || !Take(b, at, d[2])) return false; for (int j = 0; j < 3; j++) next[i * 3 + j] = (int16_t)(next[i * 3 + j] + d[j]); } }
        if (at != b.size()) return false; if (fits) told.shape.swap(next); else told.shape.clear();
    }
    else if (b.size() != at) return false; else if (told.shape.size() != (size_t)n * 3) told.shape.clear();
    p.shape = told.shape; return true;
}

} } // namespace
