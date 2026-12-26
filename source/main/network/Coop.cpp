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

static const unsigned VERSION = 2;                                       // goes up whenever two games of different age would not understand each other
static const int PORT = 27516;
static const size_t MOST = 64u << 20, CROWDED = 200u << 10;
static const int GUESTS = 2;                                             // three of you with the host
enum { M_HELLO = 1, M_NO, M_SAVE, M_POSE, M_TRUCK, M_TEXT, M_PING, M_OWNER, M_WHO, M_GONE, M_CARS, M_FOLK };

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
/// The address other machines in the same house know this one by
static uint32_t HomeAddress()
{
    Ready(); long long s = (long long)socket(AF_INET, SOCK_DGRAM, 0); if (s < 0) return 0; sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(9); a.sin_addr.s_addr = htonl(0x08080808); uint32_t r = 0;          // nothing is sent: it only picks the way out
    if (connect((Sock)s, (sockaddr*)&a, sizeof a) == 0) { sockaddr_in me = {}; socklen_t n = sizeof me; if (getsockname((Sock)s, (sockaddr*)&me, &n) == 0) r = ntohl(me.sin_addr.s_addr); } Shut(s); return r;
}
static std::string Dotted(uint32_t ip) { char t[32]; std::snprintf(t, sizeof t, "%u.%u.%u.%u", ip >> 24, (ip >> 16) & 255, (ip >> 8) & 255, ip & 255); return t; }

// ---------------------------------------------------------------- the router: asked to let the friend in, and to forget it afterwards (UPnP)

namespace RoR { struct RouterJob { std::atomic<int> step{ 0 }; std::mutex lock; std::string url, kind; uint32_t outside = 0; }; }        // step 1 = opened, 2 = no router that would

static std::string Ask(std::string const& host, int port, std::string const& what)
{
    std::string got; long long s = (long long)socket(AF_INET, SOCK_STREAM, 0); if (s < 0) return got; sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)port); if (inet_pton(AF_INET, host.c_str(), &a.sin_addr) != 1) { Shut(s); return got; }
#ifdef _WIN32
    DWORD t = 3000;
#else
    timeval t = { 3, 0 };
#endif
    setsockopt((Sock)s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&t, sizeof t); setsockopt((Sock)s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&t, sizeof t);
    if (connect((Sock)s, (sockaddr*)&a, sizeof a) == 0 && send((Sock)s, what.data(), (int)what.size(), MSG_NOSIGNAL) == (int)what.size()) { char b[2048]; int n; while (got.size() < 200000 && (n = (int)recv((Sock)s, b, sizeof b, 0)) > 0) got.append(b, n); }
    Shut(s); return got;
}
static std::string Between(std::string const& t, std::string const& a, std::string const& b, size_t from = 0) { const size_t i = t.find(a, from); if (i == std::string::npos) return ""; const size_t j = t.find(b, i + a.size()); return j == std::string::npos ? "" : t.substr(i + a.size(), j - i - a.size()); }
static bool Split(std::string const& url, std::string& host, int& port, std::string& path)
{
    if (url.compare(0, 7, "http://") != 0) return false; const size_t s = url.find('/', 7); std::string h = url.substr(7, s == std::string::npos ? std::string::npos : s - 7); path = s == std::string::npos ? "/" : url.substr(s); const size_t c = h.find(':'); port = c == std::string::npos ? 80 : std::atoi(h.c_str() + c + 1); host = h.substr(0, c); return !host.empty() && port > 0;
}
static std::string Order(std::string const& url, std::string const& kind, std::string const& verb, std::string const& args)
{
    std::string host, path; int port; if (!Split(url, host, port, path)) return ""; const std::string body = "<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:" + verb + " xmlns:u=\"" + kind + "\">" + args + "</u:" + verb + "></s:Body></s:Envelope>";
    return Ask(host, port, "POST " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(port) + "\r\nContent-Type: text/xml; charset=\"utf-8\"\r\nSOAPAction: \"" + kind + "#" + verb + "\"\r\nConnection: close\r\nContent-Length: " + std::to_string(body.size()) + "\r\n\r\n" + body);
}
static void AskRouter(std::shared_ptr<RouterJob> job, uint32_t me, int port)
{
    long long s = (long long)socket(AF_INET, SOCK_DGRAM, 0); if (s < 0) { job->step = 2; return; }
#ifdef _WIN32
    DWORD t = 700;
#else
    timeval t = { 0, 700000 };
#endif
    setsockopt((Sock)s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&t, sizeof t); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(1900); inet_pton(AF_INET, "239.255.255.250", &a.sin_addr); std::string where;
    for (int k = 0; k < 4 && where.empty(); k++)
    {
        const std::string q = std::string("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\nST: urn:schemas-upnp-org:device:InternetGatewayDevice:") + (k % 2 ? "2" : "1") + "\r\n\r\n"; sendto((Sock)s, q.data(), (int)q.size(), 0, (sockaddr*)&a, sizeof a);
        char b[2048]; const int n = (int)recvfrom((Sock)s, b, sizeof b - 1, 0, nullptr, nullptr); if (n <= 0) continue; std::string r(b, n), low = r; for (char& c : low) c = (char)std::tolower((unsigned char)c); const size_t i = low.find("location:"); if (i == std::string::npos) continue; size_t e = r.find('\r', i); where = r.substr(i + 9, e - i - 9); while (!where.empty() && where[0] == ' ') where.erase(0, 1);
    }
    Shut(s); std::string host, path; int p; if (!Split(where, host, p, path)) { job->step = 2; return; }
    const std::string d = Ask(host, p, "GET " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(p) + "\r\nConnection: close\r\n\r\n"); std::string kind, control;
    for (const char* k : { "urn:schemas-upnp-org:service:WANIPConnection:1", "urn:schemas-upnp-org:service:WANIPConnection:2", "urn:schemas-upnp-org:service:WANPPPConnection:1" }) { const size_t i = d.find(k); if (i == std::string::npos) continue; kind = k; control = Between(d, "<controlURL>", "</controlURL>", i); break; }
    if (control.empty()) { job->step = 2; return; } const std::string url = control.compare(0, 7, "http://") == 0 ? control : "http://" + host + ":" + std::to_string(p) + (control[0] == '/' ? "" : "/") + control; const std::string no = std::to_string(port);
    const std::string r = Order(url, kind, "AddPortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + no + "</NewExternalPort><NewProtocol>TCP</NewProtocol><NewInternalPort>" + no + "</NewInternalPort><NewInternalClient>" + Dotted(me) + "</NewInternalClient><NewEnabled>1</NewEnabled><NewPortMappingDescription>Rig It co-op</NewPortMappingDescription><NewLeaseDuration>0</NewLeaseDuration>");
    const std::string ip = Between(Order(url, kind, "GetExternalIPAddress", ""), "<NewExternalIPAddress>", "</NewExternalIPAddress>"); in_addr o; if (r.find(" 200 ") == std::string::npos || inet_pton(AF_INET, ip.c_str(), &o) != 1) { job->step = 2; return; }
    { std::lock_guard<std::mutex> g(job->lock); job->url = url; job->kind = kind; job->outside = ntohl(o.s_addr); } job->step = 1;
}
void Coop::OpenRouter() { const uint32_t me = HomeAddress(); if (!me) return; m_job = std::make_shared<RouterJob>(); std::shared_ptr<RouterJob> j = m_job; const int port = m_port; std::thread([j, me, port]() { AskRouter(j, me, port); }).detach(); }
void Coop::CloseRouter()
{
    if (m_router_open) { const std::string u = m_router_url, k = m_router_kind; const int port = m_port; std::thread([u, k, port]() { Order(u, k, "DeletePortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + std::to_string(port) + "</NewExternalPort><NewProtocol>TCP</NewProtocol>"); }).detach(); } m_router_open = false; m_job.reset();
}

// ---------------------------------------------------------------- coming together

Coop::Coop() {}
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
    if (!ok) { Shut(m_listen); m_note = "Another program is using the port"; return false; } Free(m_listen); std::random_device r; m_pin = r() & 0xffff; m_hosting = true; m_owner = m_me = 0; m_joined = 0; m_code = CodeOf(HomeAddress(), (unsigned)m_port, m_pin); m_note = "Asking your router to let your friends in..."; this->OpenRouter(); LOG("[RigIt|Coop] hosting on port " + TOSTRING(m_port)); return true;
}

bool Coop::Join(std::string const& code)
{
    this->Stop("", false); this->LoadSelf(); uint32_t ip = 0; unsigned port = 0; if (!ReadCode(code, ip, port, m_pin)) { m_note = "That code isn't complete. It has 13 letters and numbers"; return false; } Ready();
    long long l = (long long)socket(AF_INET, SOCK_STREAM, 0); if (l < 0) { m_note = "No network"; return false; } Free(l); Quick(l); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)port); a.sin_addr.s_addr = htonl(ip);
    if (connect((Sock)l, (sockaddr*)&a, sizeof a) != 0 && !Later()) { Shut(l); m_note = "Can't reach that game"; return false; }
    std::unique_ptr<Peer> p(new Peer()); p->line = l; m_peers.push_back(std::move(p)); m_joining = true; m_owner = 0; m_me = -1; m_note = "Knocking on your friend's door...";
    std::string h(12, '\0'); std::memcpy(&h[0], "RGCO", 4); std::memcpy(&h[4], &VERSION, 4); std::memcpy(&h[8], &m_pin, 4); this->Send(*m_peers[0], M_HELLO, h + m_self + m_name); return true;
}

int Coop::GetState() const { if (m_joining) return JOINING; if (m_hosting) { for (auto const& p : m_peers) if (p->ready) return HOST; return WAITING; } return m_peers.empty() ? OFF : GUEST; }
bool Coop::IsFull() const { int n = 0; for (auto const& p : m_peers) n += p->welcome; return n >= GUESTS; }

void Coop::DropCrowd(int id) { if (App::GetGameContext()->GetActorManager() && App::app_state->getEnum<AppState>() == AppState::SIMULATION) { App::GetGameContext()->GetActorManager()->GetTraffic().Forget(id); App::GetGfxScene()->GetPeople().Forget(id); } if (id < 0 && ControllerManager::getSingletonPtr()) ControllerManager::getSingleton().setTimeFactor(1.f); m_signals = -1.f; }
void Coop::Stop(std::string const& why, bool tell)
{
    const int was = this->GetState(); if (was != OFF) LOG("[RigIt|Coop] over: " + why); for (auto& p : m_peers) Shut(p->line); m_peers.clear(); Shut(m_listen); this->CloseRouter(); if (!tell) m_texts.clear(); else if (was == GUEST || was == HOST) m_texts.push_back("0\tbye|" + why); m_hosting = m_joining = false; m_code.clear(); if (tell) m_note = why;
    if (was == GUEST || was == HOST) this->DropCrowd(-1); m_me = m_owner = 0; m_time = 0.; for (auto& b : m_bodies) b.second.known = false;
}

static std::string Framed(int type, std::string const& body) { const uint32_t n = (uint32_t)body.size(); char h[5]; std::memcpy(h, &n, 4); h[4] = (char)type; return std::string(h, 5) + body; }
void Coop::Send(Peer& p, int type, std::string const& body, bool may_skip) { if (p.line >= 0 && !(may_skip && p.out.size() > CROWDED)) p.out += Framed(type, body); }
/// To everyone who is in the game, but not back to the one it came from
void Coop::Tell(int type, std::string const& body, bool may_skip, int but) { for (auto& p : m_peers) if (p->ready && (but < 0 || p->id != but)) this->Send(*p, type, body, may_skip); }

bool Coop::Pump(Peer& p)
{
    char b[16384]; for (int k = 0; k < 256; k++) { const int n = (int)recv((Sock)p.line, b, sizeof b, 0); if (n > 0) { p.in.append(b, n); p.quiet = 0.f; } else if (n == 0) { p.dead = true; break; } else { if (!Later()) return false; break; } }
    size_t at = 0; while (p.in.size() - at >= 5) { uint32_t n; std::memcpy(&n, &p.in[at], 4); if (n > MOST || (!p.welcome && m_hosting && n > 100)) return false; if (p.in.size() - at - 5 < n) break; const int type = (unsigned char)p.in[at + 4]; const std::string body = p.in.substr(at + 5, n); at += 5 + n; if (!this->Handle(p, type, body)) return false; } p.in.erase(0, at); if (p.dead) return false;
    size_t gone = 0; while (gone < p.out.size()) { const int n = (int)send((Sock)p.line, p.out.data() + gone, (int)std::min<size_t>(p.out.size() - gone, 60000), MSG_NOSIGNAL); if (n > 0) gone += n; else { if (!Later()) return false; break; } } p.out.erase(0, gone); return true;
}

/// Sent at once: the line closes right after it
static void Refuse(long long line, std::string const& why) { const std::string o = Framed(M_NO, why); send((Sock)line, o.data(), (int)o.size(), MSG_NOSIGNAL); }

/// false: this line is done for
bool Coop::Handle(Peer& p, int type, std::string const& b)
{
    if (m_hosting && !p.welcome)                                         // before anything else he says who he is
    {
        unsigned v = 0, pin = 0; if (type != M_HELLO || b.size() < 12 || std::memcmp(b.data(), "RGCO", 4) != 0) return false; std::memcpy(&v, &b[4], 4); std::memcpy(&pin, &b[8], 4);
        const char* no = v != VERSION ? "You two have different versions of the game. Update both" : pin != m_pin ? "That code is out of date, ask for the new one" : b.size() < 20 || b.substr(12, 8).find_first_not_of("0123456789abcdef") != std::string::npos ? "Something is wrong with that request" : this->IsFull() ? "That game is full: three can play together" : nullptr; if (no) { Refuse(p.line, no); m_knock = 1.5f; return false; }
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
        m_got_save = slot; m_joining = false; p.welcome = p.ready = true; m_note = "You are in your friend's game"; LOG("[RigIt|Coop] got the save, " + TOSTRING(b.size()) + " bytes, I am number " + TOSTRING(m_me)); break;
    }
    case M_WHO: if (!m_hosting && b.size() >= 4) { int id; std::memcpy(&id, b.data(), 4); m_bodies[id].name = CleanName(b.substr(4)); } break;
    case M_GONE: if (!m_hosting && b.size() == 4) { int id; std::memcpy(&id, b.data(), 4); this->DropCrowd(id); m_bodies.erase(id); } break;
    case M_POSE:
    {
        if (b.size() != sizeof(Pose) + 4 || !p.ready) break; int id; std::memcpy(&id, b.data(), 4); if (m_hosting) id = from; else if (id == m_me) break; Pose q; std::memcpy(&q, b.data() + 4, sizeof q); for (float f : { q.x, q.y, q.z, q.facing, q.crouch, q.look, q.air }) if (!std::isfinite(f)) return true;
        Body& w = m_bodies[id]; w.before = w.known ? w.now : q; w.now = q; w.speed = w.known && w.since > .01f && w.before.mode == q.mode ? Vector3(q.x - w.before.x, q.y - w.before.y, q.z - w.before.z) / std::max(.04f, w.since) : Vector3::ZERO; if (w.speed.length() > 15.f) w.speed = Vector3::ZERO; if (!w.known) { w.there = Vector3(q.x, q.y, q.z); w.face = q.facing; } w.known = true; w.since = 0.f;
        if (m_hosting) this->Tell(M_POSE, std::string((const char*)&id, 4) + b.substr(4), true, from); break;
    }
    case M_TRUCK: if (m_hosting && from != m_owner) break; this->ReadTruck(b); if (m_hosting) this->Tell(M_TRUCK, b, true, from); break;
    case M_CARS: case M_FOLK:
    {
        if (b.size() < 8 || !p.ready) break; int id; float phase; std::memcpy(&id, b.data(), 4); std::memcpy(&phase, b.data() + 4, 4); if (m_hosting) id = from; else if (id == m_me) break; if (m_hosting) this->Tell(type, std::string((const char*)&id, 4) + b.substr(4), true, from);
        if (App::sim_state->getEnum<SimState>() == SimState::OFF || App::app_state->getEnum<AppState>() != AppState::SIMULATION) break; ActorManager* am = App::GetGameContext()->GetActorManager(); am->SyncWithSimThread();
        if (type == M_CARS) { am->GetTraffic().Unpack(id, b.substr(8)); if (id == 0 && phase >= 0.f) m_signals = phase; } else App::GetGfxScene()->GetPeople().Unpack(id, b.substr(8)); break;
    }
    case M_OWNER:
        if (m_hosting) { if (m_owner == 0 && m_time - m_claimed < .6) this->SetOwner(0); else this->SetOwner(from); }           // both at once: the host has it
        else if (b.size() == 4) { int id; std::memcpy(&id, b.data(), 4); this->SetOwner(id); } break;
    case M_TEXT: { if (m_texts.size() > 20000) break; const size_t t = b.find('\t'); if (t == std::string::npos) break; m_texts.push_back(m_hosting ? TOSTRING(from) + b.substr(t) : b); break; }
    default: break;
    }
    return true;
}

void Coop::Update(float dt)
{
    static const char* test = std::getenv("RIGIT_COOP"); static float wait = 0.f;                       // the test of two games on one machine: "host", or the file the code comes in
    if (test && this->GetState() == OFF && (wait += dt) > 4.f) { wait = 0.f; if (std::string(test) == "host") { if (App::sim_state->getEnum<SimState>() == SimState::RUNNING) { this->StartHost(); std::ofstream("/tmp/coop.code") << CodeOf(0x7f000001, (unsigned)m_port, m_pin); } } else { std::ifstream f(test); std::string c; f >> c; if (!c.empty()) { test = nullptr; this->Join(c); } } }
    if (!m_hosting && m_peers.empty()) return; m_time += dt; for (auto& b : m_bodies) b.second.since += dt; if (m_knock > 0.f) m_knock -= dt;
    if (m_job && m_job->step != 0)
    {
        if (m_job->step == 1) { std::lock_guard<std::mutex> g(m_job->lock); m_router_url = m_job->url; m_router_kind = m_job->kind; m_router_open = true; m_code = CodeOf(m_job->outside, (unsigned)m_port, m_pin); m_note = "Send your friends this code"; }
        else m_note = "Your router didn't open the door by itself. This code works in the same house or over a shared VPN; for the internet, forward TCP port " + TOSTRING(m_port) + " to this PC";
        m_job.reset();
    }
    if (m_hosting && m_knock <= 0.f && m_peers.size() < (size_t)GUESTS + 1) { const long long s = (long long)accept((Sock)m_listen, nullptr, nullptr); if (s >= 0) { std::unique_ptr<Peer> p(new Peer()); p->line = s; Free(s); Quick(s); m_peers.push_back(std::move(p)); } }
    m_ping -= dt; const bool ping = m_ping <= 0.f; if (ping) m_ping = 1.f;
    for (size_t i = 0; i < m_peers.size(); i++)
    {
        Peer& p = *m_peers[i]; p.quiet += std::min(dt, .25f); if (ping && p.welcome) this->Send(p, M_PING, ""); const bool alive = this->Pump(p); const float patience = m_joining ? 25.f : !p.welcome ? 5.f : 240.f;           // an island takes a while to load, and he may be sitting in a menu
        if (alive && p.quiet < patience) continue;
        if (!m_hosting) { const bool refused = p.refused; const std::string said = m_note; this->Stop(refused ? said : m_joining ? "Can't reach your friend's game. Is he hosting, and is the code the new one?" : "The connection to your friend is gone"); return; }
        const bool was = p.welcome, played = p.ready; const int id = p.id; const std::string name = p.name; Shut(p.line); m_peers.erase(m_peers.begin() + i--); if (!was) continue;
        this->DropCrowd(id); m_bodies.erase(id); m_note = name + " left. The code still works"; LOG("[RigIt|Coop] number " + TOSTRING(id) + " left"); this->Tell(M_GONE, std::string((const char*)&id, 4)); if (m_owner == id) this->SetOwner(0); if (played) m_texts.push_back(TOSTRING(id) + "\tleft|" + name);
    }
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
        this->Send(p, M_SAVE, std::string((const char*)&p.id, 4) + b); auto who = [&](Peer& to, int id, std::string const& n) { this->Send(to, M_WHO, std::string((const char*)&id, 4) + n); }; who(p, 0, m_name.empty() ? "Host" : m_name); this->Send(p, M_OWNER, std::string((const char*)&m_owner, 4)); m_bodies[p.id].name = p.name;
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
    const int state = this->GetState(); if (state != GUEST && state != HOST) return true; const int driver = this->Driver(); auto f = m_shared.find(1); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); if (mine && f != m_shared.end() && mine->ar_instance_id == f->second.actor) return true;
    for (auto const& b : m_bodies) if (b.second.known && b.second.there.distance(me) < 240.f && (b.first == driver || (driver < 0 && b.first < m_me))) return false; if (driver >= 0) for (auto const& b : m_bodies) if (b.second.known && b.second.there.distance(me) < 240.f && b.first < m_me) return false; return true;
}
bool Coop::SeatBeside(Vector3& pos, Quaternion& rot) const { GfxActor* g = this->Bench(); if (!g) return false; g->CalculateDriverPos(pos, rot); pos += rot * Vector3(0.f, 0.f, .82f); return true; }

// ---------------------------------------------------------------- the shared vehicle

void Coop::Share(int key, int actor) { Shared& s = m_shared[key]; if (s.actor != actor) { s.actor = actor; s.shots.clear(); } this->Apply(s); }
void Coop::Claim() { if (this->IsMine()) return; m_claimed = m_time; if (m_hosting) { this->SetOwner(0); return; } m_owner = m_me; for (auto& e : m_shared) this->Apply(e.second); if (!m_peers.empty()) this->Send(*m_peers[0], M_OWNER, ""); }
/// The host says who has it, and everyone hears it, whoever asked too: so three can't disagree for long
void Coop::SetOwner(int id) { if (id != m_owner) for (auto& e : m_shared) { e.second.shots.clear(); e.second.offset = 1e18; } m_owner = id; if (m_hosting) this->Tell(M_OWNER, std::string((const char*)&id, 4)); for (auto& e : m_shared) this->Apply(e.second); }
bool Coop::IsMine() const { return (!m_hosting && m_peers.empty()) || m_owner == m_me; }
int  Coop::Driver() const { for (auto const& b : m_bodies) if (b.second.known && b.second.now.mode == 1) return b.first; return -1; }
bool Coop::PartnerDrives(int actor) const { auto it = m_shared.find(1); return actor >= 0 && it != m_shared.end() && it->second.actor == actor && this->Driver() >= 0; }

void Coop::Apply(Shared& s)
{
    ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(s.actor); if (!a) return; const bool shown = a->ar_state == ActorState::NETWORKED_OK; if (this->IsMine() != shown) return; App::GetGameContext()->GetActorManager()->SyncWithSimThread(); s.shots.clear(); s.offset = 1e18;
    if (!this->IsMine()) { if (a->ar_state != ActorState::DISPOSED) a->ar_state = ActorState::NETWORKED_OK; return; }
    a->ar_state = ActorState::LOCAL_SIMULATED; a->ar_sleep_counter = 0.f; for (int i = 0; i < a->ar_num_nodes; i++) a->ar_nodes[i].Forces = Vector3::ZERO;         // it goes on as fast as it was seen to go
    for (int i = 0; i < a->ar_num_beams; i++) { beam_t& b = a->ar_beams[i]; if ((b.bm_type != BEAM_NORMAL && b.bm_type != BEAM_HYDRO) || b.bounded != NOSHOCK || b.bm_disabled || b.bm_broken) continue; const float l = b.p1->RelPosition.distance(b.p2->RelPosition); if (l > .01f && std::abs(l - b.L) > b.L * (b.bm_type == BEAM_HYDRO ? .002f : .05f)) b.L = l; }        // the dents he drove into it stay
}

std::string Coop::PackTruck(ActorPtr const& a) const
{
    std::string o; auto put = [&](void const* p, size_t n) { o.append((const char*)p, n); }; const double t = m_time; put(&t, 8); const uint16_t n = (uint16_t)a->ar_num_nodes; put(&n, 2); Engine* e = a->ar_engine.GetRef();
    const float f[8] = { e ? e->getRPM() : 0.f, e ? e->getAcc() : 0.f, e ? e->getClutch() : 0.f, a->ar_hydro_dir_state, a->ar_brake, a->ar_wheel_speed, e ? (float)e->getGear() : 0.f, e ? (float)(int)e->getAutoMode() : 0.f }; put(f, sizeof f);
    const uint32_t lights = (uint32_t)a->getLightStateMask(); put(&lights, 4); const unsigned char flags = (e && e->hasContact() ? 1 : 0) | (e && e->isRunning() ? 2 : 0) | (a->ar_parking_brake ? 4 : 0); put(&flags, 1);
    const Vector3 c = a->ar_nodes[0].AbsPosition; const float cc[3] = { c.x, c.y, c.z }; put(cc, 12); for (int i = 1; i < n; i++) { const Vector3 d = a->ar_nodes[i].AbsPosition - c; const int16_t q[3] = { (int16_t)Math::Clamp(d.x * 1000.f, -32767.f, 32767.f), (int16_t)Math::Clamp(d.y * 1000.f, -32767.f, 32767.f), (int16_t)Math::Clamp(d.z * 1000.f, -32767.f, 32767.f) }; put(q, 6); }
    return o;
}

void Coop::ReadTruck(std::string const& b)
{
    if (b.size() < 60 || App::sim_state->getEnum<SimState>() == SimState::OFF) return; const int key = (unsigned char)b[0]; auto it = m_shared.find(key); if (it == m_shared.end() || this->IsMine()) return; Shared& s = it->second; ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(s.actor); if (!a || a->ar_state != ActorState::NETWORKED_OK) return;
    size_t at = 1; auto take = [&](void* p, size_t n) { std::memcpy(p, &b[at], n); at += n; }; double t; take(&t, 8); uint16_t n; take(&n, 2); float f[8]; take(f, sizeof f); uint32_t lights; take(&lights, 4); unsigned char flags; take(&flags, 1); float c[3]; take(c, 12);
    if (n != a->ar_num_nodes || b.size() != at + (size_t)(n - 1) * 6) return;       // he has a part on it that hasn't arrived here yet
    for (float v : f) if (!std::isfinite(v)) return; for (float v : c) if (!std::isfinite(v)) return; if (!std::isfinite(t)) return;
    Shot q; q.sent = t; q.nodes.resize(n); q.nodes[0] = Vector3(c[0], c[1], c[2]); for (int i = 1; i < n; i++) { int16_t d[3]; take(d, 6); q.nodes[i] = q.nodes[0] + Vector3(d[0], d[1], d[2]) * .001f; }
    if (!s.shots.empty() && (t <= s.shots.back().sent || s.shots.back().nodes.size() != n)) s.shots.clear(); s.shots.push_back(std::move(q)); while (s.shots.size() > 12) s.shots.pop_front(); s.offset = std::min(s.offset + .002, m_time - t);
    a->ar_hydro_dir_wheel_display = f[3]; a->ar_brake = f[4]; a->ar_wheel_speed = f[5]; a->ar_parking_brake = (flags & 4) != 0; if (a->ar_engine) a->ar_engine->pushNetworkState(f[0], f[1], f[2], (int)f[6], (flags & 2) != 0, (flags & 1) != 0, Math::Clamp((int)f[7], 0, 4)); if ((uint32_t)a->getLightStateMask() != lights) a->setLightStateMask((BitMask_t)lights);
}

/// A tenth of a second behind, so there is always a next picture to move towards
void Coop::ShowTruck(Shared& s, ActorPtr const& a, float dt)
{
    if (s.shots.size() < 2 || (int)s.shots.back().nodes.size() != a->ar_num_nodes) return; const double now = m_time - s.offset - .10; size_t k = 0; while (k + 2 < s.shots.size() && s.shots[k + 1].sent <= now) k++; Shot const& p = s.shots[k]; Shot const& q = s.shots[k + 1];
    const float len = (float)std::max(.005, q.sent - p.sent), t = Math::Clamp((float)(now - p.sent) / len, 0.f, 1.5f), v = t > 1.45f ? 0.f : 1.f / len; if (q.nodes[0].squaredDistance(p.nodes[0]) > 100.f) { for (int i = 0; i < a->ar_num_nodes; i++) { node_t& n = a->ar_nodes[i]; n.AbsPosition = q.nodes[i]; n.RelPosition = n.AbsPosition - a->ar_origin; n.Velocity = Vector3::ZERO; } }
    else for (int i = 0; i < a->ar_num_nodes; i++) { node_t& n = a->ar_nodes[i]; const Vector3 d = q.nodes[i] - p.nodes[i]; n.AbsPosition = p.nodes[i] + d * t; n.RelPosition = n.AbsPosition - a->ar_origin; n.Velocity = d * v; }
    s.spin = std::fmod(s.spin + a->ar_wheel_speed * dt / .38f, Math::TWO_PI);
    if (std::abs(a->ar_wheel_speed) > 3.f) for (int i = 0; i < a->ar_num_wheels; i++)        // turns too far between two pictures to go straight from one to the next
    {
        wheel_t& w = a->ar_wheels[i]; Vector3 axis = w.wh_axis_node_1->AbsPosition - w.wh_axis_node_0->AbsPosition; axis.normalise(); Vector3 arm = w.wh_near_attach_node->AbsPosition - w.wh_axis_node_0->AbsPosition; arm -= axis * arm.dotProduct(axis); if (arm.squaredLength() < 1e-6f) arm = axis.perpendicular(); Vector3 ray = (-arm).crossProduct(axis); ray.normalise();
        auto ring = [&](node_t** nodes, int count, float radius) { for (int j = 0; j < count / 2; j++) { const Vector3 u = Quaternion(Radian(s.spin - Math::TWO_PI * j / (count / 2)), axis) * ray * radius; node_t* p[2] = { nodes[j * 2], nodes[j * 2 + 1] }; p[0]->AbsPosition = w.wh_axis_node_0->AbsPosition + u; p[1]->AbsPosition = w.wh_axis_node_1->AbsPosition + u; for (node_t* n : p) { n->RelPosition = n->AbsPosition - a->ar_origin; n->Velocity = w.wh_axis_node_0->Velocity; } } };
        ring(w.wh_nodes, w.wh_num_nodes, w.wh_radius); if (w.wh_num_rim_nodes > 1) ring(w.wh_rim_nodes, w.wh_num_rim_nodes, w.wh_rim_radius);
    }
    a->m_avg_node_velocity = (q.nodes[0] - p.nodes[0]) * v; a->UpdateBoundingBoxes(); a->calculateAveragePosition(); while (k > 0) { s.shots.pop_front(); k--; }
}

/// From the driver's hips to the other places on the bench: by the door, and in the middle
static Vector3 Beside(int mode) { return Vector3(0.f, 0.f, mode == 4 ? .37f : .72f); }
GfxActor* Coop::Bench() const { auto f = m_shared.find(1); if (f == m_shared.end()) return nullptr; ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(f->second.actor); return a && a->GetGfxActor() && a->GetGfxActor()->HasDriverSeatProp() ? a->GetGfxActor() : nullptr; }
bool Coop::Ride(bool on)
{
    Character* me = App::GetGameContext()->GetPlayerCharacter(); if (!me || on == this->IsRiding()) return false; auto it = m_shared.find(1); ActorPtr a = it == m_shared.end() ? nullptr : App::GetGameContext()->GetActorManager()->GetActorById(it->second.actor); GfxActor* g = this->Bench();
    if (on) { if (!g) return false; bool door = true, middle = true; for (auto const& b : m_bodies) if (b.second.known) { if (b.second.now.mode == 2) door = false; if (b.second.now.mode == 4) middle = false; } if (!door && !middle) return false; m_ride = door ? 2 : 4; return true; }
    if (a && g && a->ar_nodes[0].Velocity.length() > 2.5f) return false; me->setSitting(false, me->getPosition(), 0.f); if (g) { Vector3 p; Quaternion q; g->CalculateDriverPos(p, q); me->setPosition(p + q * Vector3(m_ride == 4 ? -.9f : 0.f, -.75f, 1.87f)); } m_ride = 0; return true;
}

void Coop::UpdateScene(float dt)
{
    const int state = this->GetState(); const bool together = state == GUEST || state == HOST; ActorManager* am = App::GetGameContext()->GetActorManager(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); Character* me = App::GetGameContext()->GetPlayerCharacter();
    for (auto& e : m_shared)
    {
        Shared& s = e.second; ActorPtr a = am->GetActorById(s.actor); if (!a) continue; if (!together) { this->Apply(s); continue; }
        if (!this->IsMine()) { this->ShowTruck(s, a, dt); continue; } s.wait -= dt; if (s.wait > 0.f || this->Others().empty()) continue; s.wait = a->ar_state == ActorState::LOCAL_SIMULATED ? .05f : .5f; this->Tell(M_TRUCK, std::string(1, (char)e.first) + this->PackTruck(a), true);
    }
    if (!together) { for (auto& b : m_bodies) b.second.person.reset(); if (state != JOINING) m_bodies.clear(); if (m_ride) this->Ride(false); return; }
    auto f = m_shared.find(1); ActorPtr shared = f == m_shared.end() ? nullptr : am->GetActorById(f->second.actor); if (shared && mine == shared) this->Claim();
    if (m_ride && me) { GfxActor* g = this->Bench(); if (!g || mine) { me->setSitting(false, me->getPosition(), 0.f); m_ride = 0; } else { Vector3 seat; Quaternion turn; g->CalculateDriverPos(seat, turn); const Vector3 ahead = turn * Vector3::UNIT_X; me->setSitting(true, seat + turn * Beside(m_ride) - Vector3(0.f, .09f, 0.f), std::atan2(ahead.z, ahead.x)); } }
    m_crowd_wait -= dt;
    if (m_crowd_wait <= 0.f && !this->Others().empty())
    {
        m_crowd_wait = .1f; m_crowd_no++; const std::vector<Vector3> friends = this->Friends(); const float phase = m_hosting ? am->GetTraffic().LightPhase() : -1.f; const std::string head = std::string((const char*)&m_me, 4) + std::string((const char*)&phase, 4);
        this->Tell(M_CARS, head + am->GetTraffic().Pack(friends), true); if (m_crowd_no % 2 == 0) this->Tell(M_FOLK, head + App::GetGfxScene()->GetPeople().Pack(friends, m_crowd_no % 20 == 0), true);
        static const bool test = std::getenv("RIGIT_COOP") != nullptr; if (test && m_crowd_no % 50 == 0) LOG("[RigIt|Coop] crowd: people " + TOSTRING(App::GetGfxScene()->GetPeople().Count()) + " theirs " + TOSTRING(App::GetGfxScene()->GetPeople().Theirs()) + ", leads " + TOSTRING(mine ? this->Leads(mine->getPosition()) : this->Leads(me ? me->getPosition() : Vector3::ZERO)) + ", cars " + am->GetTraffic().Report());
        // the signals: whoever is ahead of the host slows his down a little until they show the same
        if (!m_hosting && m_signals >= 0.f) { const float mine_ = am->GetTraffic().LightPhase(); float err = std::remainder(m_signals - mine_, 8.f); m_signals = -1.f; if (mine_ >= 0.f) ControllerManager::getSingleton().setTimeFactor(std::abs(err) < .12f ? 1.f : Math::Clamp(1.f + err * .5f, .4f, 3.f)); }
    }
    m_pose_wait -= dt; if (m_pose_wait > 0.f || !me) return; m_pose_wait = .05f; Pose p = {}; Vector3 at = me->getPosition(); p.facing = me->getRotation().valueRadians(); p.crouch = me->getCrouch(); p.air = me->getAirTime(); const Vector3 eye = App::GetCameraManager()->GetCameraNode()->getOrientation() * Vector3::NEGATIVE_UNIT_Z; p.look = std::asin(Math::Clamp(eye.y, -1.f, 1.f));
    if (mine && mine == shared) p.mode = 1; else if (mine) at = mine->getPosition(); else if (m_ride) p.mode = (unsigned char)m_ride; else if (m_seat) { p.mode = (unsigned char)m_seat; at = m_seat_at; p.facing = m_seat_facing; } p.x = at.x; p.y = at.y; p.z = at.z; this->Tell(M_POSE, std::string((const char*)&m_me, 4) + std::string((const char*)&p, sizeof p), true);
}

bool Coop::RideSeat(Vector3& pos, Quaternion& rot) const { GfxActor* g = m_ride ? this->Bench() : nullptr; if (!g) return false; g->CalculateDriverPos(pos, rot); pos += rot * Beside(m_ride); return true; }

/// After the vehicles have been drawn: whoever sits in one moves with what is on the screen, not with the frame before
void Coop::DrawFriend(float dt)
{
    const int state = this->GetState(); if (state != GUEST && state != HOST) return; Character* me = App::GetGameContext()->GetPlayerCharacter(); if (!me) return; GfxActor* g = this->Bench(); Vector3 seat; Quaternion turn; if (g) g->CalculateDriverPos(seat, turn); auto f = m_shared.find(1); ActorPtr shared = f == m_shared.end() ? nullptr : App::GetGameContext()->GetActorManager()->GetActorById(f->second.actor);
    for (auto& e : m_bodies)
    {
        Body& b = e.second; if (!b.known) { b.person.reset(); continue; } if (!b.person) { b.person.reset(new Person("rigit_partner" + TOSTRING(e.first))); b.look_set.clear(); } if (b.look_set != b.look && !b.look.empty()) { b.look_set = b.look; b.person->SetLook(b.look); } if (b.look_set.empty()) { b.person->SetLook(me->getLook()); b.look_set = "?"; }
        Person::Moment w; bool show = true; const int mode = b.now.mode;
        if ((mode == 1 || mode == 2 || mode == 4) && g)
        {
            w.seated = true; w.pos = seat; w.rot = turn; if (mode != 1) w.pos = seat + turn * Beside(mode);
            else { Vector3 pos, face, up; float turned = 0.f; w.wheel = g->GetSteeringWheel(pos, face, up, turned); if (w.wheel) { const Quaternion inv = w.rot.Inverse(); w.wheel_pos = inv * (pos - (w.pos - w.rot * Vector3(0.f, 0.965f, 0.f))); w.wheel_face = inv * face; w.wheel_up = inv * up; w.wheel_turn = turned; w.wheel_radius = .19f; } if (shared->ar_engine) w.gas = shared->ar_engine->getAcc(); w.brake = shared->ar_brake; }
            b.there = w.pos;
        }
        else
        {
            const Vector3 want = Vector3(b.now.x, b.now.y, b.now.z) + b.speed * std::min(b.since, .15f); const float k = 1.f - std::exp(-dt * 14.f); if (want.squaredDistance(b.there) > 36.f) b.there = want; else b.there += (want - b.there) * k; float d = b.now.facing - b.face; while (d > Math::PI) d -= Math::TWO_PI; while (d < -Math::PI) d += Math::TWO_PI; b.face += d * k;
            w.pos = b.there; w.rot = Quaternion(-Radian(b.face), Vector3::UNIT_Y); w.crouch = b.now.crouch; w.air = b.now.air; w.look = b.now.look + .17f; if (mode == 3) { w.seated = true; w.pos.y += .09f; w.crouch = w.air = 0.f; } show = mode != 1;
        }
        b.person->SetVisible(show); b.person->Update(w, dt);
    }
}

void Coop::ClearScene() { m_bodies.clear(); m_shared.clear(); m_ride = 0; m_seat = 0; if (m_got_save.empty() && !m_joining && (m_hosting || !m_peers.empty())) this->Stop("The co-op game is over", false); }
