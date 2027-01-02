/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#ifdef _WIN32
#   include <winsock2.h>
#   include <ws2tcpip.h>
    typedef int socklen_t;
#else
#   include <arpa/inet.h>
#   include <fcntl.h>
#   include <netdb.h>
#   include <netinet/in.h>
#   include <netinet/tcp.h>
#   include <sys/socket.h>
#   include <unistd.h>
#   include <cerrno>
#endif

#include "Coop.h"
#include "CoopDoor.h"
#include "CoopMotion.h"
#include "CoopTest.h"

#include "Actor.h"
#include "ActorManager.h"
#include "Application.h"
#include "CameraManager.h"
#include "Character.h"
#include "Engine.h"
#include "GameContext.h"
#include "GfxActor.h"
#include "GfxScene.h"
#include "Person.h"
#include "People.h"
#include "Traffic.h"
#include <OgreControllerManager.h>
#include "PlatformUtils.h"

#include <atomic>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <mutex>
#include <random>
#include <thread>

using namespace Ogre;
using namespace RoR;

static const unsigned VERSION = 12;                                      // goes up whenever two games of different age would not understand each other
static const int PORT = 27516;
static const size_t MOST = 64u << 20, CROWDED = 200u << 10;
static CoopTest::Line s_line;                                          // a bad one, for trying out
static CoopTest::Record s_record;
static const int GUESTS = 3;                                             // four of you with the host
enum { M_HELLO = 1, M_NO, M_SAVE, M_POSE, M_TRUCK, M_TEXT, M_PING, M_OWNER, M_WHO, M_GONE, M_CARS, M_FOLK, M_CRASH, M_BUMP, M_VOICE };

/// A line to another game: the host has one to each friend, a friend has one to the host. ready: he has the save and hears everything
struct Coop::Peer
{
    long long line = -1; std::string in, out, self, name; int id = 0; float quiet = 0.f; bool welcome = false, wants = false, ready = false, dead = false, refused = false;
    CoopMotion::Pace pace; uint64_t got = 0; bool news = false; float tell = 0.f;      //!< how fast things get there, and what he hears about that from us
    std::map<int, CoopMotion::Told> told, heard;                         //!< by vehicle: what he knows of it from us, and we from him
};

/// A vehicle all of you have
struct Coop::Shared
{
    int actor = -1, shown = -1; float wait = 0.f; double seen = 0.;      //!< shown: the one that hangs on `track` now
    CoopMotion::Track track; std::deque<CoopMotion::Picture> looks; std::vector<Vector3> shape, put; std::vector<float> turn;     //!< somebody else's: the way it goes, how it looked on it, its shape as shown, how far each wheel has turned
    std::vector<Vector3> base; std::vector<float> weight, hubs; int fit = -1;                                                     //!< ours: the shape its frame is found by, how far each node is to be trusted, its wheels while they roll
    int tow = 0, ball = -1, nose = -1, load = 0; float hung = 0.f;                                                                //!< a trailer: the truck it hangs on, the two nodes that meet, what stands on it, how firmly it is held there by now
    void Fresh() { track.Fresh(); looks.clear(); }
};
struct Coop::Fleet { std::map<int, Shared> shared; std::map<int, CoopMotion::Picture> newest; std::map<int, CoopMotion::Clock> clocks; float wait = 0.f; unsigned no = 0; bool ran = false; };      //!< clocks: by the number of the friend

// ---------------------------------------------------------------- sockets

#ifdef _WIN32
static bool Later() { const int e = WSAGetLastError(); return e == WSAEWOULDBLOCK || e == WSAEINPROGRESS || e == WSAENOTCONN || e == WSAEALREADY; }
static void Shut(long long& s) { if (s >= 0) closesocket((SOCKET)s); s = -1; }
static void Free(long long s) { u_long on = 1; ioctlsocket((SOCKET)s, FIONBIO, &on); }
static void Ready() { static bool done = false; if (!done) { WSADATA d; WSAStartup(MAKEWORD(2, 2), &d); done = true; } }
typedef SOCKET Sock;
#else
static bool Later() { return errno == EWOULDBLOCK || errno == EAGAIN || errno == EINPROGRESS || errno == ENOTCONN; }
static void Shut(long long& s) { if (s >= 0) close((int)s); s = -1; }
static void Free(long long s) { fcntl((int)s, F_SETFL, fcntl((int)s, F_GETFL, 0) | O_NONBLOCK); }
static void Ready() {}
typedef int Sock;
#   ifndef MSG_NOSIGNAL
#       define MSG_NOSIGNAL 0
#   endif
#endif
#ifdef _WIN32
#   define MSG_NOSIGNAL 0
#endif
static void Quick(long long s) { int on = 1; setsockopt((Sock)s, IPPROTO_TCP, TCP_NODELAY, (const char*)&on, sizeof on); }

// The code is the address, the port and a number that only the host's friend knows: 32 + 16 + 17 bits, 13 letters without look-alikes
static const char LETTERS[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
static std::string CodeOf(uint32_t ip, unsigned port, unsigned pin) { std::string o; unsigned long long lo = ((unsigned long long)ip << 32) | ((unsigned long long)(port & 0xffff) << 16) | (pin & 0xffff); for (int i = 0; i < 13; i++) { if (i == 4 || i == 8) o += '-'; o += LETTERS[lo & 31]; lo >>= 5; } return o; }
static bool ReadCode(std::string const& t, uint32_t& ip, unsigned& port, unsigned& pin)
{
    unsigned long long v = 0; int n = 0; for (char c : t) { c = (char)std::toupper((unsigned char)c); const char* p = c ? std::strchr(LETTERS, c) : nullptr; if (!p) { if (c == '-' || c == ' ') continue; return false; } if (n > 12) return false; v |= (unsigned long long)(p - LETTERS) << (5 * n); n++; }
    if (n != 13) return false; ip = (uint32_t)(v >> 32); port = (unsigned)(v >> 16) & 0xffff; pin = (unsigned)v & 0xffff; return port != 0;
}
// ---------------------------------------------------------------- the way in from outside: CoopDoor.cpp

void Coop::OpenRouter() { m_job = CoopDoor::Open(m_port); }
void Coop::CloseRouter() { if (m_door) CoopDoor::Close(m_door); m_door.reset(); m_job.reset(); m_codes.clear(); }
/// What came of it: one code if the router let us, otherwise one for every way a friend could come
void Coop::DoorDone()
{
    const CoopDoor::Result& r = m_job->result; auto code = [this](uint32_t ip) { return CodeOf(ip, (unsigned)m_port, m_pin); }; m_codes.clear();
    if (!m_job->url.empty() || m_job->gate) m_door = m_job; if (r.open) { m_code = code(r.outside); m_codes.push_back({ "", m_code }); m_note = "Send your friends this code"; }
    else
    {
        for (auto const& v : r.nets) m_codes.push_back({ v.first, code(v.second) }); if (r.home) m_codes.push_back({ "Same house", code(r.home) }); if (r.outside) m_codes.push_back({ "Internet, once the port is open", code(r.outside) });
        if (!m_codes.empty()) m_code = m_codes[0].second; const std::string port = TOSTRING(m_port), me = CoopDoor::Dotted(r.home);
        m_note = std::string(r.shared ? "Your router opened the door, but there is another one behind it (your provider's, or a second router at home), so nobody gets in from outside." : "Your router didn't open the door by itself. Turn on UPnP in it and host again, or forward TCP port " + port + " to this PC (" + me + ") and send the internet code.")
            + (r.nets.empty() ? " The easy way around it: all of you install Tailscale or Radmin VPN and join the same network, then host again. There will be a code for it here." : " Friends in the same VPN can use its code right away.");
    }
}

// ---------------------------------------------------------------- coming together

Coop::Coop() : m_fleet(new Fleet()) {}
Coop::~Coop() { for (auto& p : m_peers) Shut(p->line); Shut(m_listen); }

/// Who you are to a host who has seen you before: a number of your own, made once, and the name you go by
void Coop::LoadSelf()
{
    if (!m_self.empty()) return; const std::string at = PathCombine(App::sys_savegames_dir->getStr(), "coop_me.txt"); std::ifstream f(at); std::getline(f, m_self); std::getline(f, m_name); f.close(); if (m_self.size() == 8 && m_self.find_first_not_of("0123456789abcdef") == std::string::npos) return;
    std::random_device r; char t[12]; std::snprintf(t, sizeof t, "%08x", (unsigned)r()); m_self = t; m_name = ""; this->SetName("");
}
static std::string CleanName(std::string const& n) { std::string o; for (char c : n) if ((unsigned char)c >= 32 && c != 127 && c != '|' && o.size() < 16) o += c; while (!o.empty() && o.back() == ' ') o.pop_back(); return o; }
void Coop::SetName(std::string const& n) { m_name = CleanName(n); std::ofstream(PathCombine(App::sys_savegames_dir->getStr(), "coop_me.txt")) << m_self << "\n" << m_name << "\n"; }

bool Coop::StartHost()
{
    this->Stop("", false); this->LoadSelf(); Ready(); m_listen = (long long)socket(AF_INET, SOCK_STREAM, 0); if (m_listen < 0) { m_note = "No network"; return false; } bool ok = false;
    for (m_port = PORT; m_port < PORT + 8 && !ok; m_port++) { sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)m_port); a.sin_addr.s_addr = htonl(INADDR_ANY); ok = bind((Sock)m_listen, (sockaddr*)&a, sizeof a) == 0 && listen((Sock)m_listen, 2) == 0; } m_port--;
    if (!ok) { Shut(m_listen); m_note = "Another program is using the port"; return false; } Free(m_listen); std::random_device r; m_pin = r() & 0xffff; m_hosting = true; m_me = 0; m_owners.clear(); m_joined = 0; m_code = CodeOf(CoopDoor::Home(), (unsigned)m_port, m_pin); m_note = "Asking your router to let your friends in..."; this->OpenRouter(); LOG("[RigIt|Coop] hosting on port " + TOSTRING(m_port)); return true;
}

bool Coop::Join(std::string const& code)
{
    this->Stop("", false); this->LoadSelf(); uint32_t ip = 0; unsigned port = 0; if (!ReadCode(code, ip, port, m_pin)) { m_note = "That code isn't complete. It has 13 letters and numbers"; return false; } Ready();
    long long l = (long long)socket(AF_INET, SOCK_STREAM, 0); if (l < 0) { m_note = "No network"; return false; } Free(l); Quick(l); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)port); a.sin_addr.s_addr = htonl(ip);
    if (connect((Sock)l, (sockaddr*)&a, sizeof a) != 0 && !Later()) { Shut(l); m_note = "Can't reach that game"; return false; }
    std::unique_ptr<Peer> p(new Peer()); p->line = l; m_peers.push_back(std::move(p)); m_joining = true; m_owners.clear(); m_bodies.clear(); m_me = -1; m_note = "Knocking on your friend's door...";
    std::string h(12, '\0'); std::memcpy(&h[0], "RGCO", 4); std::memcpy(&h[4], &VERSION, 4); std::memcpy(&h[8], &m_pin, 4); this->Send(*m_peers[0], M_HELLO, h + m_self + m_name); return true;
}

bool Coop::HasFriend() const { if (m_hosting) for (auto const& p : m_peers) if (p->welcome) return true; return false; }
int Coop::GetState() const { if (m_joining) return JOINING; if (m_hosting) { for (auto const& p : m_peers) if (p->ready) return HOST; return WAITING; } return m_peers.empty() ? OFF : GUEST; }
bool Coop::IsFull() const { int n = 0; for (auto const& p : m_peers) n += p->welcome; return n >= GUESTS; }

void Coop::DropCrowd(int id) { if (App::GetGameContext()->GetActorManager() && App::app_state->getEnum<AppState>() == AppState::SIMULATION) { App::GetGameContext()->GetActorManager()->GetTraffic().Forget(id); App::GetGfxScene()->GetPeople().Forget(id); } if (id < 0 && ControllerManager::getSingletonPtr()) ControllerManager::getSingleton().setTimeFactor(1.f); m_signals = -1.f; }
void Coop::Stop(std::string const& why, bool tell)
{
    const int was = this->GetState(); if (was != OFF) LOG("[RigIt|Coop] over: " + why); for (auto& p : m_peers) Shut(p->line); m_peers.clear(); Shut(m_listen); this->CloseRouter(); if (!tell) m_texts.clear(); else if (was == GUEST || was == HOST) m_texts.push_back("0\tbye|" + why); m_hosting = m_joining = false; m_code.clear(); if (tell) m_note = why;
    voice.Forget(-1); if (was == GUEST || was == HOST) this->DropCrowd(-1); m_me = 0; m_owners.clear(); m_time = 0.; for (auto& b : m_bodies) b.second.known = false; m_fleet->newest.clear(); m_fleet->clocks.clear(); for (auto& e : m_fleet->shared) e.second.Fresh();
}

static std::string Framed(int type, std::string const& body) { const uint32_t n = (uint32_t)body.size(); char h[5]; std::memcpy(h, &n, 4); h[4] = (char)type; return std::string(h, 5) + body; }
/// may_skip: there will be a newer one in a moment. Of those nothing goes out while the line is behind: voices wait longest, a gap in them is heard
void Coop::Send(Peer& p, int type, std::string const& body, bool may_skip) { if (p.line < 0 || (may_skip && (p.out.size() > CROWDED || (type == M_VOICE ? p.pace.Waits(m_time) > 1. + p.pace.Way() : !p.pace.Free(m_time))))) return; p.out += Framed(type, body); p.pace.Sent(body.size() + 5); s_record.Sent(type, body.size() + 5); }
/// To everyone who is in the game, but not back to the one it came from
void Coop::Tell(int type, std::string const& body, bool may_skip, int but) { for (auto& p : m_peers) if (p->ready && (but < 0 || p->id != but)) this->Send(*p, type, body, may_skip); }

bool Coop::Pump(Peer& p)
{
    char b[16384]; for (int k = 0; k < 256; k++) { const int n = (int)recv((Sock)p.line, b, sizeof b, 0); if (n > 0) { p.in.append(b, n); p.got += n; p.quiet = 0.f; } else if (n == 0) { p.dead = true; break; } else { if (!Later()) return false; break; } }
    size_t at = 0; while (p.in.size() - at >= 5) { uint32_t n; std::memcpy(&n, &p.in[at], 4); if (n > MOST || (!p.welcome && m_hosting && n > 100)) return false; if (p.in.size() - at - 5 < n) break; const int type = (unsigned char)p.in[at + 4]; const std::string body = p.in.substr(at + 5, n); at += 5 + n; p.news = p.news || type != M_PING; if (!this->Handle(p, type, body)) return false; } p.in.erase(0, at); return !p.dead;
}

/// Of a vehicle only the newest picture is ever worth sending: they are written down just before they go, and stay here while the line is behind
void Coop::SendOff()
{
    for (auto& q : m_peers)
    {
        Peer& p = *q; if (p.line < 0 || p.dead) continue;
        if (p.ready && p.out.size() < CROWDED && p.pace.Free(m_time)) for (auto const& e : m_fleet->newest)
        {
            CoopMotion::Picture const& c = e.second; if (c.from == p.id || c.from != this->OwnerOf(e.first) || (!m_hosting && c.from != m_me)) continue; CoopMotion::Told& t = p.told[e.first]; if (t.no == c.no) continue; t.no = c.no; const std::string b = CoopMotion::Write(c, t, e.first); if (!b.empty()) this->Send(p, M_TRUCK, b);
        }
        p.pace.Off(m_time); std::string& o = s_line.On() ? s_line.Through(p.line, p.out) : p.out; size_t gone = 0; while (gone < o.size()) { const int n = (int)send((Sock)p.line, o.data() + gone, (int)std::min<size_t>(o.size() - gone, 60000), MSG_NOSIGNAL); if (n > 0) gone += n; else { if (!Later()) p.dead = true; break; } } o.erase(0, gone);
    }
}

/// Sent at once: the line closes right after it
static void Refuse(long long line, std::string const& why) { const std::string o = Framed(M_NO, why); send((Sock)line, o.data(), (int)o.size(), MSG_NOSIGNAL); }

/// false: this line is done for
bool Coop::Handle(Peer& p, int type, std::string const& b)
{
    if (m_hosting && !p.welcome)                                         // before anything else he says who he is
    {
        unsigned v = 0, pin = 0; if (type != M_HELLO || b.size() < 12 || std::memcmp(b.data(), "RGCO", 4) != 0) return false; std::memcpy(&v, &b[4], 4); std::memcpy(&pin, &b[8], 4);
        const char* no = v != VERSION ? "You two have different versions of the game. Update both" : pin != m_pin ? "That code is out of date, ask for the new one" : b.size() < 20 || b.substr(12, 8).find_first_not_of("0123456789abcdef") != std::string::npos ? "Something is wrong with that request" : this->IsFull() ? "That game is full: four can play together" : nullptr; if (no) { Refuse(p.line, no); m_knock = 1.5f; return false; }
        p.self = b.substr(12, 8); for (auto const& o : m_peers) if (o.get() != &p && o->welcome && o->self == p.self) { Refuse(p.line, "You are already in that game"); return false; }
        p.id = ++m_joined; p.welcome = p.wants = true; p.name = CleanName(b.substr(20)); if (p.name.empty()) p.name = "Friend"; m_note = p.name + " is on the way in"; LOG("[RigIt|Coop] a friend joined, number " + TOSTRING(p.id)); return true;
    }
    const int from = m_hosting ? p.id : 0;
    switch (type)
    {
    case M_NO: if (m_joining) { m_note = b.substr(0, 200); p.refused = true; } return false;
    case M_SAVE:
    {
        if (!m_joining || b.size() < 4) return false; std::memcpy(&m_me, b.data(), 4); const std::string slot = "coop_guest"; FinishWriting(); std::ofstream f(PathCombine(App::sys_savegames_dir->getStr(), slot + ".asdata"), std::ios::binary); f.write(b.data() + 4, b.size() - 4); if (!f) { m_note = "Can't write the save"; p.refused = true; return false; }
        m_got_save = slot; m_joining = false; p.welcome = p.ready = true; m_note = "You are in your friend's game"; LOG("[RigIt|Coop] got the save, " + TOSTRING(b.size()) + " bytes, I am number " + TOSTRING(m_me));
        // it went down here the last time: the host gets the note, so there is one place to look
        const std::string note = PathCombine(App::sys_logs_dir->getStr(), "crash.txt"); std::ifstream n(note, std::ios::binary); if (n) { std::string t(6000, '\0'); n.read(&t[0], t.size()); t.resize((size_t)n.gcount()); n.close(); this->Send(p, M_CRASH, t); const std::string kept = PathCombine(App::sys_logs_dir->getStr(), "crash.sent.txt"); std::remove(kept.c_str()); std::rename(note.c_str(), kept.c_str()); } break;
    }
    case M_CRASH: if (m_hosting && b.size() <= 6000) { std::string t; for (char c : b) if (c == '\n' || (unsigned char)c >= 32) t += c; LOG("[RigIt|Coop] " + p.name + "'s game went down the last time:\n" + t); } break;
    case M_WHO: if (!m_hosting && b.size() >= 4) { int id; std::memcpy(&id, b.data(), 4); m_bodies[id].name = CleanName(b.substr(4)); } break;
    case M_GONE: if (!m_hosting && b.size() == 4) { int id; std::memcpy(&id, b.data(), 4); voice.Forget(id); this->DropCrowd(id); m_bodies.erase(id); } break;
    case M_POSE:
    {
        if (b.size() != sizeof(Pose) + 4 || !p.ready) break; int id; std::memcpy(&id, b.data(), 4); if (m_hosting) id = from; else if (id == m_me) break; Pose q; std::memcpy(&q, b.data() + 4, sizeof q); for (float f : { q.x, q.y, q.z, q.facing, q.crouch, q.look, q.air }) if (!std::isfinite(f)) return true;
        Body& w = m_bodies[id]; w.before = w.known ? w.now : q; w.now = q; w.speed = w.known && w.since > .01f && w.before.mode == q.mode ? Vector3(q.x - w.before.x, q.y - w.before.y, q.z - w.before.z) / std::max(.04f, w.since) : Vector3::ZERO; if (w.speed.length() > 15.f) w.speed = Vector3::ZERO; if (!w.known) { w.there = Vector3(q.x, q.y, q.z); w.face = q.facing; } w.known = true; w.since = 0.f;
        if (m_hosting) this->Tell(M_POSE, std::string((const char*)&id, 4) + b.substr(4), true, from); break;
    }
    case M_PING: if (b.size() == 8) { uint64_t n; std::memcpy(&n, b.data(), 8); p.pace.There(n, m_time); } break;
    case M_TRUCK:
    {
        if (b.size() < 2 || !p.ready) break; uint16_t k; std::memcpy(&k, b.data(), 2); if (p.heard.size() >= 400 && !p.heard.count(k)) break; int key = 0; CoopMotion::Picture c; if (!CoopMotion::Read(b, p.heard[k], key, c)) break;
        if (m_hosting) c.from = from; if (c.from == m_me || c.from != this->OwnerOf(key)) break; c.no = ++m_fleet->no; m_fleet->clocks[c.from].Heard(c.pose.t, m_time); m_fleet->newest[key] = std::move(c); auto f = m_fleet->shared.find(key); if (f != m_fleet->shared.end()) this->HangUp(key, f->second); break;
    }
    case M_BUMP: // somebody ran into one of ours, or into one of another friend's
    {
        if (b.size() != 26 || !p.ready) break; uint16_t key; std::memcpy(&key, b.data(), 2); float f[6]; std::memcpy(f, b.data() + 2, 24); for (float v : f) if (!std::isfinite(v)) return true;
        if (this->IsMine(key)) { if (ActorPtr a = this->CarOf(key)) { App::GetGameContext()->GetActorManager()->SyncWithSimThread(); a->takeHit(Vector3(f[0], f[1], f[2]), Vector3(f[3], f[4], f[5])); } }
        else if (m_hosting) { const int to = this->OwnerOf(key); if (to != from) for (auto& q : m_peers) if (q->ready && q->id == to) this->Send(*q, M_BUMP, b); } break;
    }
    case M_VOICE: { if (b.size() < 8 || b.size() > 1000 || !p.ready) break; int id; std::memcpy(&id, b.data(), 4); if (m_hosting) id = from; else if (id == m_me) break; if (m_hosting) this->Tell(M_VOICE, std::string((const char*)&id, 4) + b.substr(4), true, from); voice.Hear(id, b.substr(4)); break; }
    case M_CARS: case M_FOLK:
    {
        if (b.size() < 8 || !p.ready) break; int id; float phase; std::memcpy(&id, b.data(), 4); std::memcpy(&phase, b.data() + 4, 4); if (m_hosting) id = from; else if (id == m_me) break; if (m_hosting) this->Tell(type, std::string((const char*)&id, 4) + b.substr(4), true, from);
        if (App::sim_state->getEnum<SimState>() == SimState::OFF || App::app_state->getEnum<AppState>() != AppState::SIMULATION) break; ActorManager* am = App::GetGameContext()->GetActorManager(); am->SyncWithSimThread();
        if (type == M_CARS) { am->GetTraffic().Unpack(id, b.substr(8)); if (id == 0 && phase >= 0.f) m_signals = phase; } else App::GetGfxScene()->GetPeople().Unpack(id, b.substr(8)); break;
    }
    case M_OWNER:
    {
        if (b.size() < 4) break; int key, id; std::memcpy(&key, b.data(), 4); if (key < 1 || key > 65535) break;
        if (m_hosting) { this->SetOwner(key, this->OwnerOf(key) == 0 && m_time - m_owners[key].claimed < .6 ? 0 : from); }           // both at once: the host has it
        else if (b.size() == 8) { std::memcpy(&id, b.data() + 4, 4); this->SetOwner(key, id); } break;
    }
    case M_TEXT: { if (m_texts.size() > 20000) break; const size_t t = b.find('\t'); if (t == std::string::npos) break; m_texts.push_back(m_hosting ? TOSTRING(from) + b.substr(t) : b); break; }
    default: break;
    }
    return true;
}

void Coop::Update(float dt)
{
    static const char* test = std::getenv("RIGIT_COOP"); static float wait = 0.f;                       // the test of two games on one machine: "host", or the file the code comes in
    if (test && this->GetState() == OFF && (wait += dt) > 4.f) { wait = 0.f; if (std::string(test) == "host") { if (App::sim_state->getEnum<SimState>() == SimState::RUNNING) { this->StartHost(); std::ofstream("/tmp/coop.code") << CodeOf(0x7f000001, (unsigned)m_port, m_pin); } } else { std::ifstream f(test); std::string c; f >> c; if (!c.empty()) { test = nullptr; this->Join(c); } } }
    if (!m_hosting && m_peers.empty()) return; { std::vector<std::string> said; const int st = this->GetState(); voice.Update(dt, (st == GUEST || st == HOST) && App::app_state->getEnum<AppState>() == AppState::SIMULATION, said); for (auto const& v : said) { const int me = std::max(m_me, 0); this->Tell(M_VOICE, std::string((const char*)&me, 4) + v, true); } }
    s_record.Beat(std::max(m_me, 0)); m_time += dt; for (auto& b : m_bodies) b.second.since += dt; if (m_knock > 0.f) m_knock -= dt;
    const bool runs = App::sim_state->getEnum<SimState>() == SimState::RUNNING; if (m_fleet->ran && !runs && App::sim_state->getEnum<SimState>() == SimState::PAUSED) // the world stands still here, and the others have to know, or they see him drive on
    {
        App::GetGameContext()->GetActorManager()->SyncWithSimThread(); m_stamp = m_sim; for (auto& e : m_fleet->shared) { ActorPtr a = this->IsMine(e.first) ? this->CarOf(e.first) : ActorPtr(); if (!a || a->ar_state != ActorState::LOCAL_SIMULATED) continue; this->TakePicture(e.first, e.second, *a.GetRef()); auto f = m_fleet->newest.find(e.first); if (f == m_fleet->newest.end()) continue; CoopMotion::Picture& c = f->second; c.pose.speed = c.pose.spin = Vector3::ZERO; c.speed = 0.f; for (auto& w : c.wheels) w.spin = 0.f; }
    } m_fleet->ran = runs;
    if (m_job && m_job->done) { this->DoorDone(); m_job.reset(); }
    if (m_hosting && m_knock <= 0.f && m_peers.size() < (size_t)GUESTS + 1) { const long long s = (long long)accept((Sock)m_listen, nullptr, nullptr); if (s >= 0) { std::unique_ptr<Peer> p(new Peer()); p->line = s; Free(s); Quick(s); m_peers.push_back(std::move(p)); } }
    for (size_t i = 0; i < m_peers.size(); i++)
    {
        Peer& p = *m_peers[i]; p.quiet += std::min(dt, .25f); p.tell -= dt; const bool alive = this->Pump(p); if (alive && p.welcome && ((p.news && p.tell <= 0.f) || p.tell < -1.f)) { p.news = false; p.tell = .05f; this->Send(p, M_PING, std::string((const char*)&p.got, 8)); } const float patience = m_joining ? 25.f : !p.welcome ? 5.f : 240.f;           // an island takes a while to load, and he may be sitting in a menu
        if (alive && p.quiet < patience) continue;
        if (!m_hosting) { const bool refused = p.refused; const std::string said = m_note; this->Stop(refused ? said : m_joining ? "Can't reach your friend's game. Is he hosting, and is the code the new one?" : "The connection to your friend is gone"); return; }
        const bool was = p.welcome, played = p.ready; const int id = p.id; const std::string name = p.name; Shut(p.line); m_peers.erase(m_peers.begin() + i--); if (!was) continue;
        voice.Forget(id); this->DropCrowd(id); m_bodies.erase(id); m_note = name + " left. The code still works"; LOG("[RigIt|Coop] number " + TOSTRING(id) + " left"); this->Tell(M_GONE, std::string((const char*)&id, 4)); for (auto& o : m_owners) if (o.second.id == id) this->SetOwner(o.first, 0); if (played) m_texts.push_back(TOSTRING(id) + "\tleft|" + name);
    }
    this->SendOff();
}

// ---------------------------------------------------------------- for the scripts

void Coop::SendText(std::string const& t, int to, int from) { const std::string b = TOSTRING(from < 0 ? std::max(m_me, 0) : from) + "\t" + t; if (to >= 0) { for (auto& p : m_peers) if (p->ready && p->id == to) this->Send(*p, M_TEXT, b); } else this->Tell(M_TEXT, b, false, from); }
bool Coop::TakeText(std::string& t) { if (m_texts.empty()) return false; t = m_texts.front(); m_texts.pop_front(); return true; }
std::string Coop::WantsSave() const { for (auto const& p : m_peers) if (p->wants) return p->self; return ""; }
void Coop::SendSave(std::string const& slot)
{
    for (auto& q : m_peers)
    {
        Peer& p = *q; if (!p.wants) continue; p.wants = false; FinishWriting(); std::ifstream f(PathCombine(App::sys_savegames_dir->getStr(), slot + ".asdata"), std::ios::binary); std::string b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); if (b.empty()) { LOG("[RigIt|Coop] no save to send: " + slot); p.wants = true; return; }
        this->Send(p, M_SAVE, std::string((const char*)&p.id, 4) + b); auto who = [&](Peer& to, int id, std::string const& n) { this->Send(to, M_WHO, std::string((const char*)&id, 4) + n); }; who(p, 0, m_name.empty() ? "Host" : m_name); for (auto const& o : m_owners) this->Send(p, M_OWNER, std::string((const char*)&o.first, 4) + std::string((const char*)&o.second.id, 4)); m_bodies[p.id].name = p.name;
        for (auto& o : m_peers) if (o->ready && o.get() != &p) { who(p, o->id, o->name); who(*o, p.id, p.name); } p.ready = true; return;
    }
}
std::vector<int> Coop::Others() const { std::vector<int> o; for (auto const& b : m_bodies) if (b.second.known) o.push_back(b.first); return o; }
Coop::Body const* Coop::BodyAt(int i) const { for (auto const& b : m_bodies) if (b.second.known && i-- == 0) return &b.second; return nullptr; }
std::string Coop::NameOf(int id) const { auto i = m_bodies.find(id); return i == m_bodies.end() || i->second.name.empty() ? "Friend" : i->second.name; }

std::vector<Vector3> Coop::Friends() const { std::vector<Vector3> o; for (auto const& b : m_bodies) if (b.second.known) o.push_back(b.second.there); return o; }
/// Where two of you are together, only one brings in traffic and passers-by: whoever drives, else the one with the lower number
bool Coop::Leads(Vector3 const& me) const
{
    const int state = this->GetState(); if (state != GUEST && state != HOST) return true; const bool drives = App::GetGameContext()->GetPlayerActor() != nullptr;
    for (auto const& b : m_bodies) if (b.second.known && b.second.there.distance(me) < 240.f) { const bool his = b.second.now.mode == 1; if (his != drives ? his : b.first < m_me) return false; } return true;
}
bool Coop::SeatBeside(int id, Vector3& pos, Quaternion& rot) const { auto b = m_bodies.find(id); GfxActor* g = b == m_bodies.end() || b->second.now.mode != 1 ? nullptr : this->Bench(b->second.now.car); if (!g) return false; g->CalculateDriverPos(pos, rot); pos += rot * Vector3(0.f, 0.f, .82f); return true; }

// ---------------------------------------------------------------- the shared vehicles

void Coop::Share(int key, int actor) { Shared& s = m_fleet->shared[key]; const bool other = s.actor != actor; if (other) { s.actor = actor; s.Fresh(); if (actor < 0 && this->IsMine(key)) m_fleet->newest.erase(key); } this->Apply(key, s); if (other && actor >= 0) this->HangUp(key, s); }
void Coop::Tow(int key, int truck, int ball, int nose, int load) { auto f = m_fleet->shared.find(key); if (f == m_fleet->shared.end()) return; Shared& s = f->second; if (s.tow != truck) s.hung = 0.f; s.tow = truck; s.ball = ball; s.nose = nose; s.load = load; }
int  Coop::KeyOf(int actor) const { if (actor >= 0) for (auto const& e : m_fleet->shared) if (e.second.actor == actor) return e.first; return 0; }
ActorPtr Coop::CarOf(int key) const { auto f = m_fleet->shared.find(key); return f == m_fleet->shared.end() || f->second.actor < 0 ? ActorPtr() : App::GetGameContext()->GetActorManager()->GetActorById(f->second.actor); }
void Coop::Claim(int key) { if (key < 1 || this->IsMine(key)) return; m_owners[key].claimed = m_time; if (m_hosting) { this->SetOwner(key, 0); return; } m_owners[key].id = m_me; auto f = m_fleet->shared.find(key); if (f != m_fleet->shared.end()) this->Apply(key, f->second); if (!m_peers.empty()) this->Send(*m_peers[0], M_OWNER, std::string((const char*)&key, 4)); }
/// The host says who has it, and everyone hears it, whoever asked too: so three can't disagree for long
void Coop::SetOwner(int key, int id) { auto f = m_fleet->shared.find(key); if (id != this->OwnerOf(key) && f != m_fleet->shared.end()) f->second.Fresh(); m_owners[key].id = id; if (m_hosting) this->Tell(M_OWNER, std::string((const char*)&key, 4) + std::string((const char*)&id, 4)); if (f != m_fleet->shared.end()) this->Apply(key, f->second); }
bool Coop::IsMine(int key) const { return (!m_hosting && m_peers.empty()) || this->OwnerOf(key) == m_me; }
int  Coop::Driver(int key) const { for (auto const& b : m_bodies) if (b.second.known && b.second.now.mode == 1 && b.second.now.car == key) return b.first; return -1; }
bool Coop::PartnerDrives(int actor) const { const int key = this->KeyOf(actor); return key > 0 && this->Driver(key) >= 0; }

void Coop::Apply(int key, Shared& s)
{
    ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(s.actor); if (!a) return; const bool shown = a->ar_state == ActorState::NETWORKED_OK; if (this->IsMine(key) != shown) return; App::GetGameContext()->GetActorManager()->SyncWithSimThread(); s.Fresh(); s.shown = -1;
    // a trailer's coupler and what ties a vehicle down on it: where the two are only shown nothing holds them together, and whoever takes over can hook up at once
    for (hook_t& h : a->ar_hooks) if (h.hk_group == -8 || h.hk_group == -9) { if (shown) h.hk_timer = 0.f; else if (h.hk_locked != UNLOCKED && a->ar_state != ActorState::DISPOSED) { a->hookToggle(h.hk_group, ActorLinkingRequestType::HOOK_UNLOCK); h.hk_timer = 0.f; } }
    if (!this->IsMine(key)) { if (a->ar_state != ActorState::DISPOSED) a->ar_state = ActorState::NETWORKED_OK; return; }
    a->ar_state = ActorState::LOCAL_SIMULATED; a->ar_sleep_counter = 0.f; for (int i = 0; i < a->ar_num_nodes; i++) a->ar_nodes[i].Forces = Vector3::ZERO;         // it goes on as fast as it was seen to go
    for (int i = 0; i < a->ar_num_beams; i++) { beam_t& b = a->ar_beams[i]; if ((b.bm_type != BEAM_NORMAL && b.bm_type != BEAM_HYDRO) || b.bounded != NOSHOCK || b.bm_disabled || b.bm_broken) continue; const float l = b.p1->RelPosition.distance(b.p2->RelPosition); if (l > .01f && std::abs(l - b.L) > b.L * (b.bm_type == BEAM_HYDRO ? .002f : .05f)) b.L = l; }        // the dents he drove into it stay
}

/// The frame a vehicle is seen in: the three nodes its first camera hangs on. Whatever parts are on it, those are the same
static CoopMotion::Pose FrameOf(Actor& a, double t)
{
    CoopMotion::Pose p; const node_t &o = a.ar_nodes[a.ar_main_camera_node_pos], &d = a.ar_nodes[a.ar_main_camera_node_dir], &r = a.ar_nodes[a.ar_main_camera_node_roll]; p.t = t; p.at = CoopMotion::Place(a.ar_origin).Plus(o.RelPosition); p.speed = o.Velocity;
    Vector3 x = d.RelPosition - o.RelPosition, y = (r.RelPosition - o.RelPosition).crossProduct(x); if (y.squaredLength() < 1e-6f) return p; x.normalise(); y.normalise(); p.turn = Quaternion(x, y, x.crossProduct(y)); return p;
}

/// A wheel in the vehicle's frame. Its nodes are kept as seen from here: along the axle, and around it counted from where the first of them is
struct Hub
{
    Vector3 at, axle, up, on; Hub(wheel_t const& w, std::vector<Vector3> const& shape) { at = shape[w.wh_axis_node_0->pos]; axle = shape[w.wh_axis_node_1->pos] - at; axle.normalise(); up = Vector3::UNIT_Y - axle * axle.y; if (up.squaredLength() < .05f) up = Vector3::UNIT_X - axle * axle.x; up.normalise(); on = axle.crossProduct(up); }
    float   Angle(Vector3 const& v) const { const Vector3 d = v - at; return std::atan2(d.dotProduct(on), d.dotProduct(up)); }
    Vector3 In(Vector3 const& v, float a) const { const Vector3 d = v - at; const float x = d.dotProduct(up), y = d.dotProduct(on), c = std::cos(a), s = std::sin(a); return Vector3(d.dotProduct(axle), x * c + y * s, y * c - x * s); }
    Vector3 Out(Vector3 const& v, float a) const { const float c = std::cos(a), s = std::sin(a); return at + axle * v.x + up * (v.y * c - v.z * s) + on * (v.y * s + v.z * c); }
};
template<class F> static void EachRound(wheel_t const& w, F f) { for (int j = 0; j < w.wh_num_nodes; j++) f(w.wh_nodes[j]->pos, false); for (int j = 0; j < w.wh_num_rim_nodes; j++) f(w.wh_rim_nodes[j]->pos, true); }
/// The nodes as seen from there, those of the wheels from their hubs. turn: how far each wheel has turned
static void ShapeOf(Actor& a, Vector3 const& at, Quaternion const& turned, std::vector<Vector3>& shape, std::vector<float>& turn)
{
    const Quaternion back = turned.Inverse(); shape.resize(a.ar_num_nodes); for (int i = 0; i < a.ar_num_nodes; i++) shape[i] = back * (a.ar_nodes[i].RelPosition - at);
    turn.assign(a.ar_num_wheels, 0.f); for (int w = 0; w < a.ar_num_wheels; w++) { wheel_t const& k = a.ar_wheels[w]; if (k.wh_num_nodes < 1) continue; const Hub h(k, shape); turn[w] = h.Angle(shape[k.wh_nodes[0]->pos]); EachRound(k, [&](int n, bool) { shape[n] = h.In(shape[n], turn[w]); }); }
}

/// Ours, as it is now. Its frame is the one in which as many nodes as possible are where they were at first: three of them alone would make it tremble, and everything seen from them
void Coop::TakePicture(int key, Shared& s, Actor& a)
{
    const int n = a.ar_num_nodes; if (n < 4) return; const CoopMotion::Pose now = FrameOf(a, m_stamp); const Vector3 o = a.ar_nodes[a.ar_main_camera_node_pos].RelPosition; CoopMotion::Picture c; c.pose = now;
    if (s.fit != a.ar_instance_id || (int)s.base.size() != n) { s.fit = a.ar_instance_id; s.hubs.clear(); s.base.resize(n); s.weight.assign(n, 1.f); const Quaternion back = now.turn.Inverse(); for (int i = 0; i < n; i++) s.base[i] = back * (a.ar_nodes[i].RelPosition - o); for (int w = 0; w < a.ar_num_wheels; w++) EachRound(a.ar_wheels[w], [&](int i, bool) { s.weight[i] = 0.f; }); }
    float all = 0.f; Vector3 mid = Vector3::ZERO, was = Vector3::ZERO, speed = Vector3::ZERO; for (int i = 0; i < n; i++) { const float w = s.weight[i]; all += w; mid += (a.ar_nodes[i].RelPosition - o) * w; was += s.base[i] * w; speed += a.ar_nodes[i].Velocity * w; } if (all < 1e-3f) { s.fit = -1; return; } mid /= all; was /= all; speed /= all;
    Vector3 A[3] = { Vector3::ZERO, Vector3::ZERO, Vector3::ZERO }, L = Vector3::ZERO; Matrix3 I = Matrix3::ZERO;
    for (int i = 0; i < n; i++) { const float w = s.weight[i] / all; if (w <= 0.f) continue; const Vector3 x = a.ar_nodes[i].RelPosition - o - mid, b = (s.base[i] - was) * w, v = (a.ar_nodes[i].Velocity - speed) * w; for (int k = 0; k < 3; k++) A[k] += x * b[k]; L += x.crossProduct(v); const float q = x.squaredLength() * w; for (int k = 0; k < 3; k++) for (int j = 0; j < 3; j++) I[k][j] += (k == j ? q : 0.f) - x[k] * x[j] * w; }
    Quaternion turn = now.turn; for (int i = 0; i < 25; i++) { const Vector3 r[3] = { turn.xAxis(), turn.yAxis(), turn.zAxis() }; const Vector3 by = (r[0].crossProduct(A[0]) + r[1].crossProduct(A[1]) + r[2].crossProduct(A[2])) / (std::abs(r[0].dotProduct(A[0]) + r[1].dotProduct(A[1]) + r[2].dotProduct(A[2])) + 1e-9f); if (by.squaredLength() < 1e-13f) break; turn = CoopMotion::Turned(by) * turn; turn.normalise(); }
    const Vector3 at = o + mid - turn * was; for (int i = 0; i < n; i++) if (s.weight[i] > 0.f) s.weight[i] = 1.f / (1.f + (a.ar_nodes[i].RelPosition - at - turn * s.base[i]).squaredLength() / 1.6e-5f);          // what has moved on its own (axles, doors, dents) has no say next time
    Matrix3 J; Vector3 spin = I.Inverse(J, 1e-9f) ? J * L : Vector3::ZERO; if (!std::isfinite(spin.x + spin.y + spin.z)) spin = Vector3::ZERO; speed += spin.crossProduct(at - o - mid); if (speed.length() < .015f && spin.length() < .01f) speed = spin = Vector3::ZERO;
    c.pose.at = CoopMotion::Place(a.ar_origin).Plus(at); c.pose.turn = turn; c.pose.speed = speed; c.pose.spin = spin; c.from = std::max(m_me, 0); c.no = ++m_fleet->no;

    std::vector<Vector3> shape; std::vector<float> angle; ShapeOf(a, at, turn, shape, angle); c.wheels.resize(a.ar_num_wheels); bool rolls = false;
    for (int w = 0; w < a.ar_num_wheels; w++)
    {
        wheel_t const& k = a.ar_wheels[w]; c.wheels[w].angle = angle[w]; if (k.wh_num_nodes < 1) continue; Vector3 axle = k.wh_axis_node_1->RelPosition - k.wh_axis_node_0->RelPosition; axle.normalise(); float round = 0.f; int many = 0;
        for (int j = 0; j < k.wh_num_nodes; j++) { node_t const& t = *k.wh_nodes[j]; const Vector3 d = t.RelPosition - k.wh_axis_node_0->RelPosition, e = axle.crossProduct(d); const float q = e.squaredLength(); if (q > 1e-4f) { round += (t.Velocity - k.wh_axis_node_0->Velocity).dotProduct(e) / q; many++; } }
        if (many) c.wheels[w].spin = round / many - spin.dotProduct(axle); rolls = rolls || std::abs(c.wheels[w].spin) * k.wh_radius > .35f;
    }
    if (!rolls) s.hubs.clear(); else                                     // rolling, a tire is flat below, not on the side that was below once: round all over, and nothing of it to send
    {
        if (s.hubs.size() != (size_t)n * 3) { s.hubs.assign(n * 3, 0.f); for (int w = 0; w < a.ar_num_wheels; w++) { std::vector<float> r[2]; auto wide = [&](int i) { return std::sqrt(shape[i].y * shape[i].y + shape[i].z * shape[i].z); }; EachRound(a.ar_wheels[w], [&](int i, bool rim) { r[rim].push_back(wide(i)); }); for (auto& v : r) if (!v.empty()) std::nth_element(v.begin(), v.begin() + v.size() / 2, v.end()); EachRound(a.ar_wheels[w], [&](int i, bool rim) { const float k = r[rim][r[rim].size() / 2] / std::max(wide(i), .01f); s.hubs[i * 3] = shape[i].x; s.hubs[i * 3 + 1] = shape[i].y * k; s.hubs[i * 3 + 2] = shape[i].z * k; }); } }
        for (int w = 0; w < a.ar_num_wheels; w++) EachRound(a.ar_wheels[w], [&](int i, bool) { shape[i] = Vector3(s.hubs[i * 3], s.hubs[i * 3 + 1], s.hubs[i * 3 + 2]); });
    }
    c.shape.resize(n * 3); for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) c.shape[i * 3 + k] = CoopMotion::Small16(shape[i][k], 1000.f);
    Engine* e = a.ar_engine.GetRef(); if (e) { c.rpm = e->getRPM(); c.gas = e->getAcc(); c.clutch = e->getClutch(); c.gear = e->getGear(); c.mode = (int)e->getAutoMode(); } c.steer = a.ar_hydro_dir_state; c.brake = a.ar_brake; c.speed = a.ar_wheel_speed; c.lights = (uint32_t)a.getLightStateMask();
    c.flags = (e && e->hasContact() ? 1 : 0) | (e && e->isRunning() ? 2 : 0) | (a.ar_parking_brake ? 4 : 0) | (e && e->isStarterOn() ? 8 : 0) | ((a.ar_wipers & 3) << 4);
    if (s_record.On() && App::GetGameContext()->GetPlayerActor() && App::GetGameContext()->GetPlayerActor()->ar_instance_id == a.ar_instance_id) { static CoopMotion::Told book; s_record.Keep(m_me, CoopMotion::Write(c, book, key)); }
    m_fleet->newest[key] = std::move(c);
}

/// The newest picture there is of it goes on the wall
void Coop::HangUp(int key, Shared& s)
{
    auto f = m_fleet->newest.find(key); if (f == m_fleet->newest.end() || this->IsMine(key) || f->second.from != this->OwnerOf(key) || (!s.looks.empty() && f->second.pose.t <= s.looks.back().pose.t)) return; s.track.Add(f->second.pose); s.looks.push_back(f->second); while (s.looks.size() > 24) s.looks.pop_front();
}

/// Where it goes, and how it looks on the way, are two things. The first is worked out in CoopMotion.h and never stops short; the second is only ever as new as the last picture
void Coop::ShowTruck(int key, Shared& s, Actor& a)
{
    CoopMotion::Clock& his = m_fleet->clocks[this->OwnerOf(key)]; if (s.looks.empty() || !s.track.Knows() || !his.Runs()) return; const int n = a.ar_num_nodes; if (n < 1) return;
    if (s.shown != a.ar_instance_id) { s.shown = a.ar_instance_id; s.shape.clear(); s.turn.clear(); s.track.Begin(FrameOf(a, 0.)); s.seen = m_time; }           // from where it stands here
    const float went = (float)(m_time - s.seen); s.seen = m_time; const double play = his.Play(m_time); CoopMotion::Pose const& now = s.track.Show(play, his.Rate(), went); const float hold = s.track.Holds();
    while (s.looks.size() > 2 && s.looks[1].pose.t <= play) s.looks.pop_front(); CoopMotion::Picture const &p = s.looks.front(), &q = s.looks.size() > 1 && play > p.pose.t ? s.looks[1] : p; const float f = &p == &q ? 1.f : CoopMotion::Within((float)((play - p.pose.t) / std::max(.001, q.pose.t - p.pose.t)), 0.f, 1.f); CoopMotion::Picture const& m = f < .5f ? p : q; auto mix = [f](float x, float y) { return x + (y - x) * f; };

    const bool fits = p.Nodes() == n && q.Nodes() == n, first = (int)s.shape.size() != n || (int)s.turn.size() != a.ar_num_wheels; if (first) ShapeOf(a, a.ar_nodes[a.ar_main_camera_node_pos].RelPosition, FrameOf(a, 0.).turn, s.shape, s.turn);
    if (fits) { const float k = first ? 1.f : 1.f - std::exp(-went / .04f); for (int i = 0; i < n; i++) s.shape[i] += (Vector3(mix(p.shape[i * 3], q.shape[i * 3]), mix(p.shape[i * 3 + 1], q.shape[i * 3 + 1]), mix(p.shape[i * 3 + 2], q.shape[i * 3 + 2])) * .001f - s.shape[i]) * k; }          // else he has a part more or less on it, and it hasn't got here yet: what stands here goes along as it is
    s.put = s.shape; for (int w = 0; w < a.ar_num_wheels; w++)
    {
        wheel_t const& k = a.ar_wheels[w]; if (k.wh_num_nodes < 1) continue; const bool known = (int)p.wheels.size() == a.ar_num_wheels && (int)q.wheels.size() == a.ar_num_wheels; const float spin = known ? mix(p.wheels[w].spin, q.wheels[w].spin) : mix(p.speed, q.speed) / std::max(k.wh_radius, .1f); s.turn[w] += spin * hold * went * (float)his.Rate();
        if (known && play < q.pose.t + .1) { const float to = m.wheels[w].angle + m.wheels[w].spin * (float)(play - m.pose.t); s.turn[w] += std::remainder(to - s.turn[w], Math::TWO_PI) * (first ? 1.f : 1.f - std::exp(-went * 12.f)); } s.turn[w] = std::remainder(s.turn[w], Math::TWO_PI);
        const Hub h(k, s.shape); EachRound(k, [&](int i, bool) { s.put[i] = h.Out(s.shape[i], s.turn[w]); });
    }
    Matrix3 turn; now.turn.ToRotationMatrix(turn); const Vector3 o = now.at.From(CoopMotion::Place(a.ar_origin)); for (int i = 0; i < n; i++) { node_t& k = a.ar_nodes[i]; const Vector3 r = turn * s.put[i]; k.RelPosition = o + r; k.AbsPosition = a.ar_origin + k.RelPosition; k.Velocity = now.speed + now.spin.crossProduct(r); }      // from the vehicle outwards: out here the world only knows steps of 2 mm
    for (int w = 0; w < a.ar_num_wheels; w++) EachRound(a.ar_wheels[w], [&](int i, bool) { a.ar_nodes[i].Velocity = a.ar_wheels[w].wh_axis_node_0->Velocity; });

    a.ar_hydro_dir_wheel_display = mix(p.steer, q.steer); a.ar_brake = mix(p.brake, q.brake); a.ar_wheel_speed = mix(p.speed, q.speed) * hold; a.ar_parking_brake = (m.flags & 4) != 0; a.ar_wipers = m.flags >> 4 & 3; if ((uint32_t)a.getLightStateMask() != m.lights) a.setLightStateMask((BitMask_t)m.lights);
    if (Engine* e = a.ar_engine.GetRef()) { e->hearKey((m.flags & 1) != 0, (m.flags & 8) != 0); e->pushNetworkState(mix(p.rpm, q.rpm), mix(p.gas, q.gas), mix(p.clutch, q.clutch), CoopMotion::Within(m.gear, -1, e->getNumGears()), (m.flags & 2) != 0, (m.flags & 1) != 0, (char)m.mode); }
    a.seeBike(); a.UpdateBoundingBoxes(); a.calculateAveragePosition(); a.m_avg_node_position_prev = a.m_avg_node_position; a.m_avg_node_velocity = now.speed;
    if (s_record.On()) { const Vector3 at = a.ar_nodes[0].RelPosition, c = a.ar_origin, d = -a.GetCameraDir(); s_record.Moves(m_me, 's', key, play, (double)c.x + at.x, (double)c.y + at.y, (double)c.z + at.z, d.x, d.y, d.z, now.speed.length()); }
}

/// Each vehicle finds its own way back when it was shown wrong, so a truck and its trailer could be wrong by different amounts. What is only shown hangs where the coupler meets the ball, and what stands on it comes along
void Coop::HangOn(Shared& s, Actor& a, float dt)
{
    ActorPtr t = this->CarOf(s.tow); if (!t || s.ball < 0 || s.nose < 0 || s.ball >= t->ar_num_nodes || s.nose >= a.ar_num_nodes) return;
    const Vector3 d = (t->ar_origin - a.ar_origin) + (t->ar_nodes[s.ball].RelPosition - a.ar_nodes[s.nose].RelPosition); const float l = d.length(); if (l > 6.f) { s.hung = 0.f; return; }
    s.hung = std::min(s.hung + dt * 2.f, 1.f); if (l < .03f) return; const Vector3 by = d * (s.hung * (1.f - .03f / l));
    auto move = [&by](Shared& m, Actor& b) { m.track.Shift(by); for (int i = 0; i < b.ar_num_nodes; i++) { node_t& k = b.ar_nodes[i]; k.RelPosition += by; k.AbsPosition = b.ar_origin + k.RelPosition; } b.UpdateBoundingBoxes(); b.calculateAveragePosition(); b.m_avg_node_position_prev = b.m_avg_node_position; };
    move(s, a); ActorPtr on = s.load > 0 && !this->IsMine(s.load) ? this->CarOf(s.load) : ActorPtr(); if (on && on->ar_state == ActorState::NETWORKED_OK) move(m_fleet->shared[s.load], *on.GetRef());
}

/// From the driver's hips to the other places on the bench: by the door, and in the middle
static Vector3 Beside(int mode) { return Vector3(0.f, 0.f, mode == 4 ? .37f : .72f); }
GfxActor* Coop::Bench(int key) const { ActorPtr a = this->CarOf(key); return a && a->GetGfxActor() && a->GetGfxActor()->HasDriverSeatProp() ? a->GetGfxActor() : nullptr; }
bool Coop::Ride(bool on, int actor)
{
    Character* me = App::GetGameContext()->GetPlayerCharacter(); if (!me || on == this->IsRiding()) return false; const int car = on ? this->KeyOf(actor) : m_ride_car; ActorPtr a = this->CarOf(car); GfxActor* g = this->Bench(car);
    if (on) { if (!g || a->isBike()) return false; bool door = true, middle = true; for (auto const& b : m_bodies) if (b.second.known && b.second.now.car == car) { if (b.second.now.mode == 2) door = false; if (b.second.now.mode == 4) middle = false; } if (!door && !middle) return false; m_ride = door ? 2 : 4; m_ride_car = car; return true; }
    if (a && g && a->ar_nodes[0].Velocity.length() > 2.5f) return false; me->setSitting(false, me->getPosition(), 0.f); if (g) { Vector3 p; Quaternion q; g->CalculateDriverPos(p, q); me->setPosition(p + q * Vector3(m_ride == 4 ? -.9f : 0.f, -.75f, 1.87f)); } m_ride = 0; return true;
}

void Coop::UpdateScene(float dt)
{
    m_stamp = m_sim; m_sim += dt; const int state = this->GetState(); const bool together = state == GUEST || state == HOST; ActorManager* am = App::GetGameContext()->GetActorManager(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); Character* me = App::GetGameContext()->GetPlayerCharacter();
    m_fleet->wait -= dt; const bool tick = together && m_fleet->wait <= 0.f && !this->Others().empty(); if (tick) m_fleet->wait = std::max(m_fleet->wait, -.04f) + .05f;       // all of them in the same moment: a trailer belongs behind its truck
    for (auto& e : m_fleet->shared)
    {
        Shared& s = e.second; const uint16_t key = (uint16_t)e.first; ActorPtr a = s.actor < 0 ? ActorPtr() : am->GetActorById(s.actor); if (!a) continue; if (!together) { this->Apply(e.first, s); continue; } if (mine == a) this->Claim(e.first);
        if (!this->IsMine(e.first))
        {
            if (a->m_net_hit_sum > 60.f) // about half the blow: here it stood as if it were nailed down, over there it gives way
            {
                const Vector3 at = a->m_net_hit_at / a->m_net_hit_sum, hit = a->m_net_hit * .55f; const float f[6] = { hit.x, hit.y, hit.z, at.x, at.y, at.z }; const std::string b = std::string((const char*)&key, 2) + std::string((const char*)f, 24);
                if (m_hosting) { const int to = this->OwnerOf(e.first); for (auto& p : m_peers) if (p->ready && p->id == to) this->Send(*p, M_BUMP, b); } else this->Tell(M_BUMP, b);
            }
            a->m_net_hit = a->m_net_hit_at = Vector3::ZERO; a->m_net_hit_sum = 0.f; this->ShowTruck(e.first, s, *a.GetRef()); continue;
        }
        if (s_record.On() && a->ar_state == ActorState::LOCAL_SIMULATED) { const Vector3 at = a->ar_nodes[0].RelPosition, o = a->ar_origin, d = -a->GetCameraDir(); s_record.Moves(m_me, 'o', e.first, m_stamp, (double)o.x + at.x, (double)o.y + at.y, (double)o.z + at.z, d.x, d.y, d.z, a->m_avg_node_velocity.length()); }
        s.wait -= dt; if (!tick || (a->ar_state != ActorState::LOCAL_SIMULATED && s.wait > 0.f)) continue; s.wait = .5f; this->TakePicture(e.first, s, *a.GetRef());
    }
    const int pulls = together && mine ? this->KeyOf(mine->ar_instance_id) : 0;
    if (together) for (auto& e : m_fleet->shared)                                                       // once all of them are where they belong by themselves
    {
        Shared& s = e.second; if (s.tow <= 0 || s.actor < 0) continue; if (s.tow == pulls) { if (!this->IsMine(e.first)) this->Claim(e.first); if (s.load > 0 && !this->IsMine(s.load) && this->Driver(s.load) < 0) this->Claim(s.load); continue; }        // whoever takes the truck has the trailer at the same moment
        ActorPtr a = this->IsMine(e.first) ? ActorPtr() : am->GetActorById(s.actor); if (a && a->ar_state == ActorState::NETWORKED_OK && !s.looks.empty()) this->HangOn(s, *a.GetRef(), dt);
    }
    if (together && !App::mp_pseudo_collisions->getBool()) App::mp_pseudo_collisions->setVal(true);      // their trucks are as solid as yours
    if (!together) { for (auto& b : m_bodies) b.second.person.reset(); if (state != JOINING) m_bodies.clear(); if (m_ride) this->Ride(false); return; }
    const int car = mine ? this->KeyOf(mine->ar_instance_id) : m_ride ? m_ride_car : 0;
    if (m_ride && me) { GfxActor* g = this->Bench(m_ride_car); if (!g || mine) { me->setSitting(false, me->getPosition(), 0.f); m_ride = 0; } else { Vector3 seat; Quaternion turn; g->CalculateDriverPos(seat, turn); const Vector3 ahead = turn * Vector3::UNIT_X; const float yaw = std::atan2(ahead.z, ahead.x), by = me->isSitting() ? std::remainder(yaw - m_ride_yaw, (float)Math::TWO_PI) : 0.f; App::GetCameraManager()->RideTurn(by); me->setRotation(me->isSitting() ? me->getRotation() + Radian(by) : Radian(yaw)); m_ride_yaw = yaw; me->setSitting(true, seat + turn * Beside(m_ride) - Vector3(0.f, .09f, 0.f), yaw); ActorPtr a = this->CarOf(m_ride_car); const Vector3 eye = this->RiderEye(*a.GetRef(), true, seat, turn), o = a->ar_origin; g->ga_eye_shift = ((o + eye) - o) - eye; } }          // what rounding will do to his eye, the cab does too: see CameraManager.cpp
    m_crowd_wait -= dt;
    if (m_crowd_wait <= 0.f && !this->Others().empty())
    {
        m_crowd_wait = .1f; m_crowd_no++; const std::vector<Vector3> friends = this->Friends(); const float phase = m_hosting ? am->GetTraffic().LightPhase() : -1.f; const std::string head = std::string((const char*)&m_me, 4) + std::string((const char*)&phase, 4);
        this->Tell(M_CARS, head + am->GetTraffic().Pack(friends), true); if (m_crowd_no % 2 == 0) this->Tell(M_FOLK, head + App::GetGfxScene()->GetPeople().Pack(friends, m_crowd_no % 20 == 0), true);
        static const bool test = std::getenv("RIGIT_COOP") != nullptr; if (test && m_crowd_no % 50 == 0) LOG("[RigIt|Coop] crowd: people " + TOSTRING(App::GetGfxScene()->GetPeople().Count()) + " theirs " + TOSTRING(App::GetGfxScene()->GetPeople().Theirs()) + ", leads " + TOSTRING(mine ? this->Leads(mine->getPosition()) : this->Leads(me ? me->getPosition() : Vector3::ZERO)) + ", cars " + am->GetTraffic().Report());
        // the signals: whoever is ahead of the host slows his down a little until they show the same
        if (!m_hosting && m_signals >= 0.f) { const float mine_ = am->GetTraffic().LightPhase(); float err = std::remainder(m_signals - mine_, 8.f); m_signals = -1.f; if (mine_ >= 0.f) ControllerManager::getSingleton().setTimeFactor(std::abs(err) < .12f ? 1.f : Math::Clamp(1.f + err * .5f, .4f, 3.f)); }
    }
    m_pose_wait -= dt; if (m_pose_wait > 0.f || !me) { this->SendOff(); return; } m_pose_wait = .05f; Pose p = {}; Vector3 at = me->getPosition(); p.facing = me->getRotation().valueRadians(); p.crouch = me->getCrouch(); p.air = me->getAirTime(); const Vector3 eye = App::GetCameraManager()->GetCameraNode()->getOrientation() * Vector3::NEGATIVE_UNIT_Z; p.look = std::asin(Math::Clamp(eye.y, -1.f, 1.f));
    p.car = (uint16_t)car; if (mine && car > 0) p.mode = 1; else if (mine) at = mine->getPosition(); else if (m_ride) p.mode = (unsigned char)m_ride; else if (m_seat) { p.mode = (unsigned char)m_seat; at = m_seat_at; p.facing = m_seat_facing; } p.x = at.x; p.y = at.y; p.z = at.z; this->Tell(M_POSE, std::string((const char*)&m_me, 4) + std::string((const char*)&p, sizeof p), true); this->SendOff();
}

/// Where a passenger's eyes are, reckoned from the vehicle's origin: exact. now: not on the screen yet
Vector3 Coop::RiderEye(Actor& a, bool now, Vector3& seat, Quaternion& turn) const
{
    GfxActor* g = a.GetGfxActor(); g->CalculateDriverSeat(seat, turn, now); Vector3 eye(.08f, .72f, 0.f); if (a.ar_num_cinecams > 0) { const NodeNum_t n = a.ar_cinecam_node[0]; eye = turn.Inverse() * ((now ? a.ar_nodes[n].RelPosition : g->GetSimNodeBuffer()[n].Local) - seat); eye.z = 0.f; } return seat + turn * (Beside(m_ride) + eye);
}

bool Coop::RideSeat(Vector3& pos, Quaternion& rot) const { GfxActor* g = m_ride ? this->Bench(m_ride_car) : nullptr; if (!g) return false; g->CalculateDriverPos(pos, rot); pos += rot * Beside(m_ride); return true; }

/// After the vehicles have been drawn: whoever sits in one moves with what is on the screen, not with the frame before
void Coop::DrawFriend(float dt)
{
    const int state = this->GetState(); if (state != GUEST && state != HOST) return; Character* me = App::GetGameContext()->GetPlayerCharacter(); if (!me) return; Vector3 seat; Quaternion turn;
    // the view of whoever rides along was placed before the truck moved on: it comes with it, or it shakes against the cab
    GfxActor* g = m_ride ? this->Bench(m_ride_car) : nullptr; if (g && me->isSitting() && App::GetCameraManager()->GetCurrentBehavior() == CameraManager::CAMERA_BEHAVIOR_CHARACTER)
    {
        const Vector3 eye = this->RiderEye(*this->CarOf(m_ride_car).GetRef(), false, seat, turn), was = me->getPosition() + Vector3(0.f, .99f, 0.f), ahead = turn * Vector3::UNIT_X;
        App::GetCameraManager()->RideAlong(g->ToWorld(seat + turn * Beside(m_ride)) - was, g->ToWorld(eye), turn, std::remainder(std::atan2(ahead.z, ahead.x) - m_ride_was, (float)Math::TWO_PI));
    } m_ride_was = m_ride_yaw;                                            // what the next view is placed by
    for (auto& e : m_bodies)
    {
        Body& b = e.second; if (!b.known) { b.person.reset(); continue; } if (!b.person) { b.person.reset(new Person("rigit_partner" + TOSTRING(e.first))); b.look_set.clear(); } if (b.look_set != b.look && !b.look.empty()) { b.look_set = b.look; b.person->SetLook(b.look); } if (b.look_set.empty()) { b.person->SetLook(me->getLook()); b.look_set = "?"; } b.person->SetTool(b.tool);
        Person::Moment w; bool show = true; const int mode = b.now.mode; ActorPtr shared = mode == 1 || mode == 2 || mode == 4 ? this->CarOf(b.now.car) : ActorPtr(); g = shared ? this->Bench(b.now.car) : nullptr; if (g) g->CalculateDriverPos(seat, turn);
        if ((mode == 1 || mode == 2 || mode == 4) && g)
        {
            w.seated = true; w.pos = seat; w.rot = turn; if (mode != 1) w.pos = seat + turn * Beside(mode);
            else { Vector3 pos, face, up; float turned = 0.f; w.wheel = g->GetSteeringWheel(pos, face, up, turned); if (w.wheel) { const Quaternion inv = w.rot.Inverse(); w.wheel_pos = inv * (pos - (w.pos - w.rot * Vector3(0.f, 0.965f, 0.f))); w.wheel_face = inv * face; w.wheel_up = inv * up; w.wheel_turn = turned; w.wheel_radius = .19f; } if (shared->ar_engine) w.gas = shared->ar_engine->getAcc(); w.brake = shared->ar_brake; g->SeatBikeRider(w); }
            b.there = w.pos;
        }
        else
        {
            const Vector3 want = Vector3(b.now.x, b.now.y, b.now.z) + b.speed * std::min(b.since, .15f); const float k = 1.f - std::exp(-dt * 14.f); if (want.squaredDistance(b.there) > 36.f) b.there = want; else b.there += (want - b.there) * k; float d = b.now.facing - b.face; while (d > Math::PI) d -= Math::TWO_PI; while (d < -Math::PI) d += Math::TWO_PI; b.face += d * k;
            w.pos = b.there; w.rot = Quaternion(-Radian(b.face), Vector3::UNIT_Y); w.crouch = b.now.crouch; w.air = b.now.air; w.look = b.now.look + .17f; if (mode == 3) { w.seated = true; w.pos.y += .09f; w.crouch = w.air = 0.f; } show = mode != 1;
        }
        voice.Place(e.first, w.pos + Vector3(0.f, w.seated || mode == 1 ? .65f : 1.62f, 0.f)); b.person->SetVisible(show); b.person->Update(w, dt);
    }
}

/// Who is who stays: the host says so together with his save, before there is an island
void Coop::ClearScene() { for (auto& b : m_bodies) { const std::string name = b.second.name; b.second = Body(); b.second.name = name; } m_fleet->shared.clear(); m_ride = 0; m_seat = 0; if (m_got_save.empty() && !m_joining && (m_hosting || !m_peers.empty())) this->Stop("The co-op game is over", false); }
