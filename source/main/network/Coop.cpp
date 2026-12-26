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

static const unsigned VERSION = 1;                                       // goes up whenever two games of different age would not understand each other
static const int PORT = 27516;
static const size_t MOST = 64u << 20, CROWDED = 200u << 10;
enum { M_HELLO = 1, M_NO, M_SAVE, M_POSE, M_TRUCK, M_TEXT, M_PING, M_CLAIM };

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

Coop::~Coop() { Shut(m_line); Shut(m_listen); }

bool Coop::StartHost()
{
    this->Stop("", false); Ready(); m_listen = (long long)socket(AF_INET, SOCK_STREAM, 0); if (m_listen < 0) { m_note = "No network"; return false; } bool ok = false;
    for (m_port = PORT; m_port < PORT + 8 && !ok; m_port++) { sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)m_port); a.sin_addr.s_addr = htonl(INADDR_ANY); ok = bind((Sock)m_listen, (sockaddr*)&a, sizeof a) == 0 && listen((Sock)m_listen, 1) == 0; } m_port--;
    if (!ok) { Shut(m_listen); m_note = "Another program is using the port"; return false; } Free(m_listen); std::random_device r; m_pin = r() & 0xffff; m_state = WAITING; m_code = CodeOf(HomeAddress(), (unsigned)m_port, m_pin); m_note = "Asking your router to let your friend in..."; this->OpenRouter(); LOG("[RigIt|Coop] hosting on port " + TOSTRING(m_port)); return true;
}

bool Coop::Join(std::string const& code)
{
    this->Stop("", false); uint32_t ip = 0; unsigned port = 0; if (!ReadCode(code, ip, port, m_pin)) { m_note = "That code isn't complete. It has 13 letters and numbers"; return false; } Ready();
    m_line = (long long)socket(AF_INET, SOCK_STREAM, 0); if (m_line < 0) { m_note = "No network"; return false; } Free(m_line); Quick(m_line); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)port); a.sin_addr.s_addr = htonl(ip);
    if (connect((Sock)m_line, (sockaddr*)&a, sizeof a) != 0 && !Later()) { Shut(m_line); m_note = "Can't reach that game"; return false; }
    m_state = JOINING; m_quiet = 0.f; m_welcome = false; m_note = "Knocking on your friend's door..."; std::string h(12, '\0'); std::memcpy(&h[0], "RGCO", 4); std::memcpy(&h[4], &VERSION, 4); std::memcpy(&h[8], &m_pin, 4); this->Send(M_HELLO, h); return true;
}

void Coop::Stop(std::string const& why, bool tell)
{
    if (m_state != OFF) LOG("[RigIt|Coop] over: " + why); Shut(m_line); Shut(m_listen); this->CloseRouter(); if (tell && (m_state == GUEST || m_state == HOST)) m_texts.push_back("bye|" + why); m_state = OFF; m_in.clear(); m_out.clear(); m_code.clear(); if (!tell) m_texts.clear(); if (tell) m_note = why;
    m_wants_save = m_welcome = m_known = false; m_time = 0.; m_look_set.clear(); m_mine = true;
}

void Coop::Send(int type, std::string const& body, bool may_skip)
{
    if (m_line < 0 || (may_skip && m_out.size() > CROWDED)) return; const uint32_t n = (uint32_t)body.size(); char h[5]; std::memcpy(h, &n, 4); h[4] = (char)type; m_out.append(h, 5); m_out += body;
}

bool Coop::Pump()
{
    char b[16384]; for (int k = 0; k < 256; k++) { const int n = (int)recv((Sock)m_line, b, sizeof b, 0); if (n > 0) { m_in.append(b, n); m_quiet = 0.f; } else if (n == 0) return false; else { if (!Later()) return false; break; } }
    size_t at = 0; while (m_in.size() - at >= 5) { uint32_t n; std::memcpy(&n, &m_in[at], 4); if (n > MOST) return false; if (m_in.size() - at - 5 < n) break; const int type = (unsigned char)m_in[at + 4]; const std::string body = m_in.substr(at + 5, n); at += 5 + n; this->Handle(type, body); if (m_line < 0) return true; } m_in.erase(0, at);
    size_t gone = 0; while (gone < m_out.size()) { const int n = (int)send((Sock)m_line, m_out.data() + gone, (int)std::min<size_t>(m_out.size() - gone, 60000), MSG_NOSIGNAL); if (n > 0) gone += n; else { if (!Later()) return false; break; } } m_out.erase(0, gone); return true;
}

void Coop::Handle(int type, std::string const& b)
{
    if (m_state == HOST && !m_welcome)                                   // before anything else he says who he is
    {
        unsigned v = 0, pin = 0; if (type != M_HELLO || b.size() != 12 || std::memcmp(b.data(), "RGCO", 4) != 0) { Shut(m_line); m_state = WAITING; return; } std::memcpy(&v, &b[4], 4); std::memcpy(&pin, &b[8], 4);
        if (v != VERSION || pin != m_pin) { const std::string no = v != VERSION ? "One of you has an older version of the game. Update both" : "That code is out of date, ask for the new one"; const uint32_t n = (uint32_t)no.size(); std::string o((const char*)&n, 4); o += (char)M_NO; o += no; send((Sock)m_line, o.data(), (int)o.size(), MSG_NOSIGNAL); Shut(m_line); m_in.clear(); m_out.clear(); m_state = WAITING; m_knock = 1.5f; return; }
        m_welcome = true; m_wants_save = true; m_note = "Your friend is here"; LOG("[RigIt|Coop] a friend joined"); return;
    }
    switch (type)
    {
    case M_NO: if (m_state == JOINING) this->Stop(b.substr(0, 200)); break;
    case M_SAVE:
        if (m_state != JOINING) break; { const std::string slot = "coop_guest"; std::ofstream f(PathCombine(App::sys_savegames_dir->getStr(), slot + ".asdata"), std::ios::binary); f << b; if (!f) { this->Stop("Can't write the save"); break; } m_got_save = slot; } m_state = GUEST; m_welcome = true; m_mine = false; m_note = "You are in your friend's game"; LOG("[RigIt|Coop] got the save, " + TOSTRING(b.size()) + " bytes"); break;
    case M_POSE: if (b.size() == sizeof(Pose)) { Pose p; std::memcpy(&p, b.data(), sizeof p); for (float f : { p.x, p.y, p.z, p.facing, p.crouch, p.look, p.air }) if (!std::isfinite(f)) return; m_before = m_known ? m_now : p; m_now = p; m_speed = m_known && m_since > .01f && m_before.mode == p.mode ? Vector3(p.x - m_before.x, p.y - m_before.y, p.z - m_before.z) / std::max(.04f, m_since) : Vector3::ZERO; if (m_speed.length() > 15.f) m_speed = Vector3::ZERO; if (!m_known) { m_there = Vector3(p.x, p.y, p.z); m_face = p.facing; } m_known = true; m_since = 0.f; } break;
    case M_TRUCK: this->ReadTruck(b); break;
    case M_CLAIM: if (m_state == HOST && m_time - m_claimed < .6) this->Send(M_CLAIM, ""); else { m_mine = false; for (auto& e : m_shared) this->Apply(e.second); } break;       // both at once: the host has it
    case M_TEXT: if (m_texts.size() < 20000) m_texts.push_back(b); break;
    default: break;
    }
}

void Coop::Update(float dt)
{
    static const char* test = std::getenv("RIGIT_COOP"); static float wait = 0.f;                       // the test of two games on one machine: "host", or the file the code comes in
    if (test && m_state == OFF && (wait += dt) > 4.f) { wait = 0.f; if (std::string(test) == "host") { if (App::sim_state->getEnum<SimState>() == SimState::RUNNING) { this->StartHost(); std::ofstream("/tmp/coop.code") << CodeOf(0x7f000001, (unsigned)m_port, m_pin); } } else { std::ifstream f(test); std::string c; f >> c; if (!c.empty()) { test = nullptr; this->Join(c); } } }
    if (m_state == OFF) return; m_time += dt; m_since += dt; if (m_knock > 0.f) m_knock -= dt;
    if (m_job && m_job->step != 0)
    {
        if (m_job->step == 1) { std::lock_guard<std::mutex> g(m_job->lock); m_router_url = m_job->url; m_router_kind = m_job->kind; m_router_open = true; if (m_state == WAITING) { m_code = CodeOf(m_job->outside, (unsigned)m_port, m_pin); m_note = "Send your friend this code"; } }
        else if (m_state == WAITING) m_note = "Your router didn't open the door by itself. This code works in the same house or over a shared VPN; for the internet, forward TCP port " + TOSTRING(m_port) + " to this PC";
        m_job.reset();
    }
    if (m_state == WAITING)
    {
        if (m_knock > 0.f) return; const long long s = (long long)accept((Sock)m_listen, nullptr, nullptr); if (s < 0) return; m_line = s; Free(m_line); Quick(m_line); m_in.clear(); m_out.clear(); m_state = HOST; m_welcome = m_known = false; m_quiet = 0.f; return;
    }
    m_quiet += std::min(dt, .25f); m_ping -= dt; if (m_ping <= 0.f && m_welcome) { m_ping = 1.f; this->Send(M_PING, ""); }
    const bool alive = this->Pump(); if (m_line < 0 && m_state != OFF && m_state != WAITING) return;
    const float patience = m_state == HOST && !m_welcome ? 5.f : m_state == JOINING ? 25.f : 240.f;           // the friend's island takes a while to load, and he may be sitting in a menu
    if (alive && m_quiet < patience) return;
    if (m_state == HOST) { const bool was = m_welcome; Shut(m_line); m_in.clear(); m_out.clear(); m_welcome = m_known = m_wants_save = false; m_state = WAITING; m_mine = true; if (was) { m_texts.push_back("bye|Your friend left"); m_note = "Your friend left. The code still works"; } return; }
    this->Stop(m_state == JOINING ? "Can't reach your friend's game. Is he hosting, and is the code the new one?" : "The connection to your friend is gone");
}

// ---------------------------------------------------------------- for the scripts

void Coop::SendText(std::string const& t) { if (m_state == GUEST || (m_state == HOST && m_welcome)) this->Send(M_TEXT, t); }
bool Coop::TakeText(std::string& t) { if (m_texts.empty()) return false; t = m_texts.front(); m_texts.pop_front(); return true; }
void Coop::SendSave(std::string const& slot)
{
    if (!m_wants_save) return; m_wants_save = false; std::ifstream f(PathCombine(App::sys_savegames_dir->getStr(), slot + ".asdata"), std::ios::binary); std::string b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); if (b.empty()) { LOG("[RigIt|Coop] no save to send: " + slot); m_wants_save = true; return; } this->Send(M_SAVE, b);
}

// ---------------------------------------------------------------- the shared vehicle

void Coop::Share(int key, int actor) { Shared& s = m_shared[key]; if (s.actor != actor) { s.actor = actor; s.shots.clear(); } this->Apply(s); }
void Coop::Claim() { if (m_mine || (m_state != GUEST && m_state != HOST)) return; m_mine = true; m_claimed = m_time; this->Send(M_CLAIM, ""); for (auto& e : m_shared) this->Apply(e.second); }
bool Coop::PartnerDrives(int actor) const { auto it = m_shared.find(1); return m_known && m_now.mode == 1 && it != m_shared.end() && it->second.actor == actor && actor >= 0; }

void Coop::Apply(Shared& s)
{
    ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(s.actor); if (!a) return; const bool shown = a->ar_state == ActorState::NETWORKED_OK; if (m_mine != shown) return; App::GetGameContext()->GetActorManager()->SyncWithSimThread(); s.shots.clear(); s.offset = 1e18;
    if (!m_mine) { if (a->ar_state != ActorState::DISPOSED) a->ar_state = ActorState::NETWORKED_OK; return; }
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
    if (b.size() < 60 || App::sim_state->getEnum<SimState>() == SimState::OFF) return; const int key = (unsigned char)b[0]; auto it = m_shared.find(key); if (it == m_shared.end() || m_mine) return; Shared& s = it->second; ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(s.actor); if (!a || a->ar_state != ActorState::NETWORKED_OK) return;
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

static const Vector3 BESIDE(0.f, 0.f, .72f);         // from the driver's hips to the other seat's
bool Coop::Ride(bool on)
{
    Character* me = App::GetGameContext()->GetPlayerCharacter(); auto it = m_shared.find(1); ActorPtr a = it == m_shared.end() ? nullptr : App::GetGameContext()->GetActorManager()->GetActorById(it->second.actor); if (!me || on == m_ride) return false; if (on && (!a || !a->GetGfxActor() || !a->GetGfxActor()->HasDriverSeatProp())) return false;
    if (!on) { if (a && a->ar_nodes[0].Velocity.length() > 2.5f) return false; me->setSitting(false, me->getPosition(), 0.f); if (a && a->GetGfxActor()) { Vector3 p; Quaternion q; a->GetGfxActor()->CalculateDriverPos(p, q); me->setPosition(p + q * Vector3(0.f, -.75f, BESIDE.z + 1.15f)); } } m_ride = on; return true;
}

void Coop::UpdateScene(float dt)
{
    const bool two = m_state == GUEST || (m_state == HOST && m_welcome); ActorManager* am = App::GetGameContext()->GetActorManager(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); Character* me = App::GetGameContext()->GetPlayerCharacter();
    for (auto& e : m_shared)
    {
        Shared& s = e.second; ActorPtr a = am->GetActorById(s.actor); if (!a) continue; if (!two) { this->Apply(s); continue; }
        if (!m_mine) { this->ShowTruck(s, a, dt); continue; } s.wait -= dt; const bool moves = a->ar_state == ActorState::LOCAL_SIMULATED; if (s.wait <= 0.f && m_known) { s.wait = moves ? .05f : .5f; this->Send(M_TRUCK, std::string(1, (char)e.first) + this->PackTruck(a), true); }
    }
    if (!two) { m_person.reset(); m_known = false; return; }
    ActorPtr shared; auto f = m_shared.find(1); if (f != m_shared.end()) shared = am->GetActorById(f->second.actor);
    if (shared && mine == shared) this->Claim();
    Vector3 seat; Quaternion turn; const bool seats = shared && shared->GetGfxActor() && shared->GetGfxActor()->HasDriverSeatProp(); if (seats) shared->GetGfxActor()->CalculateDriverPos(seat, turn);
    if (m_ride && me) { if (!seats || mine) this->Ride(false); else { const Vector3 hips = seat + turn * BESIDE - Vector3(0.f, .09f, 0.f), ahead = turn * Vector3::UNIT_X; me->setSitting(true, hips, std::atan2(ahead.z, ahead.x)); } }
    m_pose_wait -= dt;
    if (m_pose_wait <= 0.f && me)
    {
        m_pose_wait = .05f; Pose p = {}; Vector3 at = me->getPosition(); p.facing = me->getRotation().valueRadians(); p.crouch = me->getCrouch(); p.air = me->getAirTime(); const Vector3 eye = App::GetCameraManager()->GetCameraNode()->getOrientation() * Vector3::NEGATIVE_UNIT_Z; p.look = std::asin(Math::Clamp(eye.y, -1.f, 1.f));
        if (mine && mine == shared) p.mode = 1; else if (mine) { p.mode = 0; at = mine->getPosition(); } else if (m_ride) p.mode = 2; else if (m_seat) { p.mode = (unsigned char)m_seat; at = m_seat_at; p.facing = m_seat_facing; } p.x = at.x; p.y = at.y; p.z = at.z; this->Send(M_POSE, std::string((const char*)&p, sizeof p), true);
    }
}

bool Coop::RideSeat(Vector3& pos, Quaternion& rot) const
{
    auto f = m_shared.find(1); if (!m_ride || f == m_shared.end()) return false; ActorPtr a = App::GetGameContext()->GetActorManager()->GetActorById(f->second.actor); if (!a || !a->GetGfxActor() || !a->GetGfxActor()->HasDriverSeatProp()) return false; a->GetGfxActor()->CalculateDriverPos(pos, rot); pos += rot * BESIDE; return true;
}

/// After the vehicles have been drawn: whoever sits in one moves with what is on the screen, not with the frame before
void Coop::DrawFriend(float dt)
{
    if (m_state != GUEST && !(m_state == HOST && m_welcome)) return; Character* me = App::GetGameContext()->GetPlayerCharacter(); ActorPtr shared; auto f = m_shared.find(1); if (f != m_shared.end()) shared = App::GetGameContext()->GetActorManager()->GetActorById(f->second.actor);
    Vector3 seat; Quaternion turn; const bool seats = shared && shared->GetGfxActor() && shared->GetGfxActor()->HasDriverSeatProp(); if (seats) shared->GetGfxActor()->CalculateDriverPos(seat, turn);
    if (!m_known || !me) return; if (!m_person) { m_person.reset(new Person("rigit_partner")); m_look_set.clear(); } if (m_look_set != m_look && !m_look.empty()) { m_look_set = m_look; m_person->SetLook(m_look); } if (m_look_set.empty()) { m_person->SetLook(me->getLook()); m_look_set = "?"; }
    Person::Moment w; bool show = true;
    if ((m_now.mode == 1 || m_now.mode == 2) && seats)
    {
        GfxActor* g = shared->GetGfxActor(); Vector3 pos, face, up; float turned = 0.f; w.seated = true; w.pos = seat; w.rot = turn; if (m_now.mode == 2) w.pos = seat + turn * BESIDE;
        else { w.wheel = g->GetSteeringWheel(pos, face, up, turned); if (w.wheel) { const Quaternion inv = w.rot.Inverse(); w.wheel_pos = inv * (pos - (w.pos - w.rot * Vector3(0.f, 0.965f, 0.f))); w.wheel_face = inv * face; w.wheel_up = inv * up; w.wheel_turn = turned; w.wheel_radius = .19f; } if (shared->ar_engine) w.gas = shared->ar_engine->getAcc(); w.brake = shared->ar_brake; }
        m_there = w.pos;
    }
    else
    {
        const Vector3 want = Vector3(m_now.x, m_now.y, m_now.z) + m_speed * std::min(m_since, .15f); const float k = 1.f - std::exp(-dt * 14.f); if (want.squaredDistance(m_there) > 36.f) m_there = want; else m_there += (want - m_there) * k; float d = m_now.facing - m_face; while (d > Math::PI) d -= Math::TWO_PI; while (d < -Math::PI) d += Math::TWO_PI; m_face += d * k;
        w.pos = m_there; w.rot = Quaternion(-Radian(m_face), Vector3::UNIT_Y); w.crouch = m_now.crouch; w.air = m_now.air; w.look = m_now.look + .17f; if (m_now.mode == 3) { w.seated = true; w.pos.y += .09f; w.crouch = w.air = 0.f; } show = m_now.mode != 1;
    }
    m_person->SetVisible(show); m_person->Update(w, dt);
}

void Coop::ClearScene() { m_person.reset(); m_shared.clear(); m_known = m_ride = false; m_seat = 0; if (m_state != OFF && m_state != JOINING && m_got_save.empty()) this->Stop("The co-op game is over", false); }
