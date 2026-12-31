// How a friend's vehicle moves on the screen, without the game: made up or recorded driving goes through a line that is made as bad as asked for, and what would be drawn is measured.
// jolt: by how much the speed on the screen changes from one frame to the next, m/s. back: frames in which it goes backwards. stands: frames in which it stands though he drives. off: from where he really is, m
// "was" is how version 0.6 of the game did it, "now" is source/main/network/CoopMotion.h itself.
//   g++ -std=c++17 -O2 -I source/main/network -I <ogre>/include/OGRE rigit/tools/check/coop_motion.cpp -L <ogre>/lib -lOgreMain -o coop_motion && ./coop_motion [recording]
// A recording: RIGIT_COOP_LOG=/tmp/x writes /tmp/x0.rec. The last part feeds broken messages to the reader
#include "CoopMotion.h"
#include "CoopTest.h"

#include <cassert>
#include <functional>
#include <map>
#include <memory>

using namespace RoR;
using namespace RoR::CoopMotion;

static float Rnd(std::minstd_rand& r) { return (r() % 10000) / 10000.f; }

// ---------------------------------------------------------------- the driving

/// Half a minute of town: away from the light, a bend, hard on the brakes, a stop, away again, left and right, over bumps, a crash into a wall at the end
struct Drive
{
    std::vector<Pose> at; static constexpr double H = .001; double length = 34.;
    Drive()
    {
        double x = 21000.25, y = 230., z = 14000.5, v = 0., yaw = .7; std::minstd_rand dice(7);
        for (int i = 0; i * H <= length; i++)
        {
            const double t = i * H; double a = t < 1. ? 0. : t < 8. ? 3.6 * std::exp(-v / 40.) : t < 11. ? 0. : t < 14.2 ? -7.5 : t < 16. ? 0. : t < 23. ? 3.8 : t < 30. ? .3 * std::sin(t * 2.) : t < 33.2 ? 0. : -160.; if (t > 14.2 && t < 16.) v = 0.;
            const double w = t > 5. && t < 8. ? .28 : t > 18. && t < 30. ? .22 * std::sin((t - 18.) * 1.3) : 0.; v = std::max(0., v + a * H); yaw += w * H * std::min(1., v / 6.); const double hill = .05 * std::sin(t * .4), bump = .02 * std::sin(x * .9) * std::min(1., v / 8.), rise = v * hill + bump * 6.;
            Pose p; p.t = t; p.at = Place(x, y, z); p.speed = Vector3((float)(v * std::cos(yaw)), (float)rise, (float)(-v * std::sin(yaw))); p.spin = Vector3(.02f * std::sin(t * 9.) * std::min(1., v), (float)(w * std::min(1., v / 6.)), 0.f);
            p.turn = Quaternion(Ogre::Radian((float)yaw), Vector3::UNIT_Y) * Quaternion(Ogre::Radian((float)(-a * .004)), Vector3::UNIT_Z); at.push_back(p); x += p.speed.x * H; y += rise * H; z += p.speed.z * H;
        }
        for (size_t i = 1; i + 1 < at.size(); i++) at[i].spin = TurnOf(at[i + 1].turn * at[i - 1].turn.Inverse()) / (2.f * (float)H);          // the nodding, too
    }
    explicit Drive(char const* file, std::vector<Picture>& all)
    {
        std::FILE* f = std::fopen(file, "rb"); if (!f) { std::printf("can't read %s\n", file); std::exit(1); } uint32_t n; Told told; std::vector<Picture> ps;
        while (std::fread(&n, 4, 1, f) == 1 && n < 1000000) { std::string b(n, '\0'); if (std::fread(&b[0], 1, n, f) != n) break; Picture p; int key = 0; if (Read(b, told, key, p)) { if (ps.empty() || (p.shape.size() == ps[0].shape.size() && p.pose.t > ps.back().pose.t)) ps.push_back(p); } } std::fclose(f);
        Track k; size_t i = 0; const double t0 = ps.empty() ? 0. : ps[0].pose.t; length = ps.empty() ? 0. : ps.back().pose.t - t0; for (Picture& p : ps) p.pose.t -= t0; // finer than it was recorded: the curve through the pictures
        for (int j = 0; j * H <= length; j++) { while (i < ps.size() && ps[i].pose.t < j * H + .2) k.Add(ps[i++].pose); Pose p = k.At(j * H); at.push_back(p); } all = ps;
    }
    Pose At(double t) const { const double k = Within(t / H, 0., (double)at.size() - 1.01); Pose o = at[(size_t)k]; const float e = (float)((k - std::floor(k)) * H); o.at = o.at.Plus(o.speed * e); o.turn = Turned(o.spin * e) * o.turn; o.t = t; return o; }
};

// ---------------------------------------------------------------- the way it was

struct Old
{
    struct Shot { double sent; Place at; }; std::deque<Shot> shots; std::deque<std::pair<double, double>> beats; double his = 0., ours = 0., rate = 1., late = 0., play = -1., shown = 0.;
    void Fresh() { shots.clear(); beats.clear(); rate = 1.; late = 0.; play = -1.; }
    void Read(double t, Place const& c, double now)
    {
        if (!shots.empty() && t <= shots.back().sent) shots.clear(); shots.push_back({ t, c }); while (shots.size() > 24) shots.pop_front();
        if (!beats.empty() && now - beats.back().second > 1.) { const Shot last = shots.back(); Fresh(); shots.push_back(last); }
        beats.push_back({ t, now }); if (beats.size() > 50) beats.pop_front(); const double span = now - beats.front().second; if (span > .8) { const double r = Within((t - beats.front().first) / span, .02, 1.1); rate += ((std::abs(r - 1.) < .04 ? 1. : r) - rate) * .1; }
        double says = his + (now - ours) * rate; if (beats.size() == 1 || t > says) says = t; else says += (t - says) * .01; his = says; ours = now; late = std::max(late * .985, says - t);
    }
    bool Show(double now, Place& out)
    {
        if (shots.size() < 2) return false; const double want = his + (now - ours) * rate - Within(.07 + late * 1.15, .09, .45), went = now - shown; shown = now; if (play < 0. || std::abs(want - play) > .6) play = want; else play += went * rate * (1. + Within((want - play) * 2., -.12, .12));
        size_t k = 0; while (k + 2 < shots.size() && shots[k + 1].sent <= play) k++; Shot const& p = shots[k]; Shot const& q = shots[k + 1]; const float len = (float)std::max(.005, q.sent - p.sent), t = Within((float)(play - p.sent) / len, 0.f, 1.5f); const Vector3 d = q.at.From(p.at); out = d.squaredLength() > 100.f ? q.at : p.at.Plus(d * t); while (k > 0) { shots.pop_front(); k--; } return true;
    }
};

// ---------------------------------------------------------------- the measuring

struct Marks { int frames = 0, back = 0, stood = 0; double worst = 0., rough = 0., off = 0., furthest = 0., bytes = 0.; std::vector<float> jolt; };
struct Line { char const* name; float delay, uneven, every, hold, rate; };

static std::string Framed(std::string const& b) { const uint32_t n = (uint32_t)b.size(); std::string o((const char*)&n, 4); return o + b; }

static Marks Run(Drive const& drive, std::vector<Picture> const& real, Line const& l, double fps, int how, int nodes, std::FILE* trace = nullptr)
{
    const bool now_ = how > 0; CoopTest::Way way, home; way.delay = l.delay; way.uneven = l.uneven; way.every = l.every; way.hold = l.hold; way.rate = l.rate; home.delay = l.delay; std::minstd_rand dice(3); Marks m; Pace pace; Told told, heard; Old old; Clock clock; Track track; std::string out, in, wire; uint64_t got = 0, said = 0; double wait = 0., ack = 0.; size_t bytes = 0; bool has = false; Place was; float v_was = 0.f; double shown = 0.; unsigned no = 0; size_t ri = 0; Picture pic;
    const double T = drive.length; double next_send = 0., next_show = .004;
    while (std::min(next_send, next_show) < T)
    {
        if (next_send <= next_show)                                                          // his PC: 60 frames a second
        {
            const double t = next_send, dt = 1. / 60. * (.85 + .3 * Rnd(dice)); next_send += dt; wait -= dt; std::string b; home.Push(b, t); while (home.there.size() >= 8) { uint64_t n; std::memcpy(&n, &home.there[0], 8); home.there.erase(0, 8); pace.There(n, t); }
            if (wait <= 0.)
            {
                wait = std::max(wait, -.04) + .05; if (!real.empty()) { while (ri + 1 < real.size() && real[ri + 1].pose.t <= t) ri++; pic = real[ri]; } else { pic.shape.assign(nodes * 3, 0); for (int i = 0; i < nodes * 3; i++) pic.shape[i] = (int16_t)((i * 37) % 4000 - 2000); const float bounce = 25.f * std::sin((float)t * 11.f); for (int i = 0; i < nodes / 8; i++) pic.shape[i * 24 + 1] += (int16_t)bounce; pic.wheels.resize(4); }
                pic.pose = drive.At(t); pic.pose.t = t; pic.no = ++no;
                if (!now_ && out.size() < 200u << 10) { const std::string b2 = std::string(16, '\0') + std::string(45 + (nodes ? nodes : pic.Nodes()) * 6, 'x'); std::string s = Framed(b2); std::memcpy(&s[4], &t, 8); const float f[3] = { (float)pic.pose.at.x, (float)pic.pose.at.y, (float)pic.pose.at.z }; std::memcpy(&s[20], f, 12); out += s; bytes += s.size(); }
            }
            if (now_ && told.no != pic.no && pace.Free(t)) { const std::string b2 = Write(pic, told, 1); told.no = pic.no; if (!b2.empty()) { const std::string s = Framed(b2); out += s; bytes += s.size(); pace.Sent(s.size()); } } pace.Off(t); way.Push(out, t);
        }
        else
        {
            const double t = next_show, dt = 1. / fps * (.9 + .2 * Rnd(dice)); next_show += dt; std::string none; way.Push(none, t); in += way.there; got += way.there.size(); way.there.clear(); size_t at = 0;
            while (in.size() - at >= 4) { uint32_t n; std::memcpy(&n, &in[at], 4); if (in.size() - at - 4 < n) break; const std::string b = in.substr(at + 4, n); at += 4 + n; if (now_) { Picture p; int key; if (!Read(b, heard, key, p)) std::printf("can't read a picture\n"); clock.Heard(p.pose.t, t); track.Add(p.pose); } else { double s; std::memcpy(&s, &b[0], 8); float f[3]; std::memcpy(f, &b[16], 12); old.Read(s, Place(f[0], f[1], f[2]), t); } } in.erase(0, at);
            ack -= dt; if (ack <= 0. && got != said) { ack = .05; said = got; std::string a((const char*)&got, 8); home.Push(a, t); }
            Place p; bool ok = false; if (how == 2) { p = drive.At(t).at; ok = true; } else if (now_) { if (track.Knows()) { p = track.Show(clock.Play(t), clock.Rate(), has ? (float)(t - shown) : 0.f).at; ok = true; } } else ok = old.Show(t, p); if (!ok) continue;
            const Pose truth = drive.At(t); const float n = truth.speed.length();
            if (has)
            {
                const float d = (float)(t - shown); const Vector3 step = p.From(was); Vector3 ahead = truth.turn * Vector3::UNIT_X; if (!real.empty() && n > .3f) ahead = truth.speed / n; const float v = step.dotProduct(ahead) / d; m.frames++; if (v < -.02f) { m.back++; m.worst = std::min(m.worst, (double)v); } if (n > 3.f && v < n * .1f && drive.At(t - .6).speed.length() > 3.f) m.stood++; if (t < T - .9 && drive.At(t - .6).speed.distance(truth.speed) < 9.f) { m.jolt.push_back(std::abs(v - v_was)); m.rough += (v - v_was) * (v - v_was); } v_was = v;
                const double o = p.From(truth.at).length(); m.off += o; m.furthest = std::max(m.furthest, o); if (trace) std::fprintf(trace, "%.4f %.4f %.4f %.4f\n", t, n, v, o);
            }
            has = true; was = p; shown = t;
        }
    }
    m.bytes = bytes / T; m.off /= std::max(m.frames, 1); if (m.jolt.empty()) m.jolt.push_back(0.f); m.rough = std::sqrt(m.rough / m.jolt.size()); std::sort(m.jolt.begin(), m.jolt.end()); return m;
}

int main(int argc, char** argv)
{
    std::vector<Picture> real; std::unique_ptr<Drive> drive(argc > 1 ? new Drive(argv[1], real) : new Drive()); const int nodes = real.empty() ? 600 : 0; if (!real.empty()) std::printf("%zu pictures, %.0f s, %d nodes, %zu wheels\n", real.size(), drive->length, real[0].Nodes(), real[0].wheels.size());
    const Line lines[] = { { "same house", .002f, .002f, 0.f, 0.f, 0.f }, { "good, 30 ms", .03f, .01f, 0.f, 0.f, 0.f }, { "uneven, 60 + 80 ms", .06f, .08f, 0.f, 0.f, 0.f }, { "hiccups of 300 ms", .04f, .02f, 3.1f, .3f, 0.f }, { "all of it, 400 ms", .08f, .06f, 2.7f, .4f, 0.f }, { "very uneven, 300 ms", .08f, .3f, 0.f, 0.f, 0.f }, { "upload of 60 kB/s", .04f, .01f, 0.f, 0.f, 60000.f }, { "upload of 25 kB/s", .04f, .01f, 0.f, 0.f, 25000.f } };
    std::printf("%-22s %4s %5s | %7s %7s %7s | %8s %8s %8s | %7s %7s | %6s\n", "line", "fps", "", "back", "worst", "stands", "jolt avg", "jolt 99%", "jolt max", "off avg", "off max", "kB/s");
    for (Line const& l : lines) for (double fps : { 60., 144. }) for (int n = 0; n < (&l == lines ? 3 : 2); n++)
    {
        std::FILE* f = nullptr; if (std::getenv("TRACE") && fps < 100.) f = std::fopen((std::string(std::getenv("TRACE")) + (n == 2 ? "own" : n ? "now" : "was") + std::to_string(&l - lines) + ".txt").c_str(), "w"); Marks m = Run(*drive, real, l, fps, n, nodes, f); if (f) std::fclose(f);
        std::printf("%-22s %4.0f %5s | %6.2f%% %6.2f  %6.2f%% | %8.3f %8.2f %8.2f | %7.2f %7.2f | %6.1f\n", n == 2 ? "as the driver sees it" : l.name, fps, n == 2 ? "" : n ? "now" : "was", 100. * m.back / m.frames, m.worst, 100. * m.stood / m.frames, m.rough, m.jolt[m.jolt.size() * 99 / 100], m.jolt.back(), m.off, m.furthest, m.bytes / 1000.);
    }

    // both ends keep the same book, whatever is left out on the way
    std::minstd_rand dice(11); { Told a, b; Picture p; p.shape.assign(700 * 3, 0); p.wheels.resize(6); int key = 0; for (int i = 0; i < 3000; i++) { p.pose.t += .05; p.pose.at.x += .01; p.no++; for (int k = 0; k < 60; k++) p.shape[dice() % p.shape.size()] += (int16_t)(dice() % (i % 7 ? 9 : 900)) - 4; if (i == 1500) p.shape.resize(720 * 3, 5); const std::string s = Write(p, a, 77); Picture q; if (s.empty()) continue; if (!Read(s, b, key, q) || key != 77 || q.shape != a.shape || q.Nodes() != p.Nodes()) { std::printf("BOOKS DIFFER at %d\n", i); return 1; } for (size_t k = 0; k < p.shape.size(); k++) if (std::abs(p.shape[k] - q.shape[k]) > ROUGH) { std::printf("TOO FAR OFF at %d\n", i); return 1; } } }
    // nonsense from outside
    { Told a, b; Picture p; p.shape.assign(300 * 3, 7); p.wheels.resize(4); int key, read = 0; for (int i = 0; i < 200000; i++) { p.pose.t += .05; p.shape[dice() % 900] += 50; std::string s = Write(p, a, 3); if (dice() % 3 == 0) s.resize(dice() % (s.size() + 20)); for (int k = dice() % 4; k > 0 && !s.empty(); k--) s[dice() % std::min<size_t>(s.size(), 200)] = (char)dice(); Picture q; if (Read(s, b, key, q)) { read++; Track t; t.Add(q.pose); if (!std::isfinite(t.Show(q.pose.t + .1, 1., .016f).at.x)) { std::printf("NOT A NUMBER\n"); return 1; } } } std::printf("books agree, %d of 200000 broken messages could still be read, none did harm\n", read); }
    return 0;
}
