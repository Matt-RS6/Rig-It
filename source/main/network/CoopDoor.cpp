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
#   include <ifaddrs.h>
#   include <netdb.h>
#   include <netinet/in.h>
#   include <sys/socket.h>
#   include <sys/time.h>
#   include <unistd.h>
#endif

#include "CoopDoor.h"

#ifdef USE_CURL
#   include <curl/curl.h>
#   include <curl/easy.h>
#endif

#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>

using namespace RoR;

#ifdef _WIN32
static void Shut(long long s) { if (s >= 0) closesocket((SOCKET)s); }
static void Ready() { static bool done = false; if (!done) { WSADATA d; WSAStartup(MAKEWORD(2, 2), &d); done = true; } }
typedef SOCKET Sock;
#else
static void Shut(long long s) { if (s >= 0) close((int)s); }
static void Ready() {}
typedef int Sock;
#endif
#ifndef MSG_NOSIGNAL
#   define MSG_NOSIGNAL 0
#endif
static void Patience(long long s, int ms)
{
#ifdef _WIN32
    DWORD t = (DWORD)ms;
#else
    timeval t = { ms / 1000, (ms % 1000) * 1000 };
#endif
    setsockopt((Sock)s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&t, sizeof t); setsockopt((Sock)s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&t, sizeof t);
}

uint32_t CoopDoor::Home()
{
    Ready(); long long s = (long long)socket(AF_INET, SOCK_DGRAM, 0); if (s < 0) return 0;
    sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(9); a.sin_addr.s_addr = htonl(0x08080808); uint32_t r = 0;          // nothing is sent: it only picks the way out
    if (connect((Sock)s, (sockaddr*)&a, sizeof a) == 0) { sockaddr_in me = {}; socklen_t n = sizeof me; if (getsockname((Sock)s, (sockaddr*)&me, &n) == 0) r = ntohl(me.sin_addr.s_addr); }
    Shut(s); return r;
}
std::string CoopDoor::Dotted(uint32_t ip) { char t[32]; std::snprintf(t, sizeof t, "%u.%u.%u.%u", ip >> 24, (ip >> 16) & 255, (ip >> 8) & 255, ip & 255); return t; }
/// Not an address the internet knows the way to
static bool Private(uint32_t ip) { return ip >> 24 == 10 || ip >> 24 == 127 || ip >> 24 == 0 || ip >> 20 == 0xac1 || ip >> 16 == 0xc0a8 || ip >> 16 == 0xa9fe || ip >> 22 == (0x64400000u >> 22); }

// ---------------------------------------------------------------- UPnP

static std::string Talk(std::string const& host, int port, std::string const& what)
{
    std::string got; long long s = (long long)socket(AF_INET, SOCK_STREAM, 0); if (s < 0) return got; Patience(s, 3000);
    sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((unsigned short)port); if (inet_pton(AF_INET, host.c_str(), &a.sin_addr) != 1) { Shut(s); return got; }
    if (connect((Sock)s, (sockaddr*)&a, sizeof a) == 0 && send((Sock)s, what.data(), (int)what.size(), MSG_NOSIGNAL) == (int)what.size()) { char b[2048]; int n; while (got.size() < 200000 && (n = (int)recv((Sock)s, b, sizeof b, 0)) > 0) got.append(b, n); }
    Shut(s); return got;
}
static std::string Between(std::string const& t, std::string const& a, std::string const& b, size_t from = 0) { const size_t i = t.find(a, from); if (i == std::string::npos) return ""; const size_t j = t.find(b, i + a.size()); return j == std::string::npos ? "" : t.substr(i + a.size(), j - i - a.size()); }
static bool Split(std::string const& url, std::string& host, int& port, std::string& path)
{
    if (url.compare(0, 7, "http://") != 0) return false; const size_t s = url.find('/', 7); std::string h = url.substr(7, s == std::string::npos ? std::string::npos : s - 7); path = s == std::string::npos ? "/" : url.substr(s);
    const size_t c = h.find(':'); port = c == std::string::npos ? 80 : std::atoi(h.c_str() + c + 1); host = h.substr(0, c); return !host.empty() && port > 0;
}
static std::string Order(std::string const& url, std::string const& kind, std::string const& verb, std::string const& args)
{
    std::string host, path; int port; if (!Split(url, host, port, path)) return "";
    const std::string body = "<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:" + verb + " xmlns:u=\"" + kind + "\">" + args + "</u:" + verb + "></s:Body></s:Envelope>";
    return Talk(host, port, "POST " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(port) + "\r\nContent-Type: text/xml; charset=\"utf-8\"\r\nSOAPAction: \"" + kind + "#" + verb + "\"\r\nConnection: close\r\nContent-Length: " + std::to_string(body.size()) + "\r\n\r\n" + body);
}
static std::string Mapping(int port, uint32_t me, const char* lease)
{
    const std::string no = std::to_string(port);
    return "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + no + "</NewExternalPort><NewProtocol>TCP</NewProtocol><NewInternalPort>" + no + "</NewInternalPort><NewInternalClient>" + CoopDoor::Dotted(me) + "</NewInternalClient><NewEnabled>1</NewEnabled><NewPortMappingDescription>Rig It co-op</NewPortMappingDescription><NewLeaseDuration>" + lease + "</NewLeaseDuration>";
}
/// Ask one device that answered. True if it opened the port
static bool Upnp(CoopDoor::Job& job, uint32_t me, std::string const& where)
{
    std::string host, path; int p; if (!Split(where, host, p, path)) return false;
    const std::string d = Talk(host, p, "GET " + path + " HTTP/1.1\r\nHost: " + host + ":" + std::to_string(p) + "\r\nConnection: close\r\n\r\n");
    for (const char* k : { "urn:schemas-upnp-org:service:WANIPConnection:1", "urn:schemas-upnp-org:service:WANIPConnection:2", "urn:schemas-upnp-org:service:WANPPPConnection:1" })      // some have several, and only one of them is in use
    {
        const size_t i = d.find(k); if (i == std::string::npos) continue; const std::string control = Between(d, "<controlURL>", "</controlURL>", i); if (control.empty()) continue;
        const std::string url = control.compare(0, 7, "http://") == 0 ? control : "http://" + host + ":" + std::to_string(p) + (control[0] == '/' ? "" : "/") + control; bool ok = false;
        for (const char* lease : { "0", "86400" }) if (!ok) ok = Order(url, k, "AddPortMapping", Mapping(job.port, me, lease)).find(" 200 ") != std::string::npos;       // until we take it back; some only do it for a day
        if (!ok) continue;
        const std::string ip = Between(Order(url, k, "GetExternalIPAddress", ""), "<NewExternalIPAddress>", "</NewExternalIPAddress>"); in_addr o; job.url = url; job.kind = k; job.result.open = true;
        if (inet_pton(AF_INET, ip.c_str(), &o) == 1) job.result.outside = ntohl(o.s_addr); return true;
    }
    return false;
}
static bool AskUpnp(CoopDoor::Job& job, uint32_t me)
{
    long long s = (long long)socket(AF_INET, SOCK_DGRAM, 0); if (s < 0) return false; Patience(s, 700); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(1900); inet_pton(AF_INET, "239.255.255.250", &a.sin_addr);
    // out through the network that leads to the internet: Windows likes to pick a virtual one, where no router ever answers
    in_addr out; out.s_addr = htonl(me); setsockopt((Sock)s, IPPROTO_IP, IP_MULTICAST_IF, (const char*)&out, sizeof out); sockaddr_in from = {}; from.sin_family = AF_INET; from.sin_addr = out; if (bind((Sock)s, (sockaddr*)&from, sizeof from) != 0) { Shut(s); return false; }
    std::vector<std::string> seen; const char* what[] = { "urn:schemas-upnp-org:device:InternetGatewayDevice:1", "urn:schemas-upnp-org:device:InternetGatewayDevice:2", "urn:schemas-upnp-org:service:WANIPConnection:1", "upnp:rootdevice" };
    for (int k = 0; k < 8 && !job.result.open; k++)
    {
        const std::string q = std::string("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\nST: ") + what[k % 4] + "\r\n\r\n"; sendto((Sock)s, q.data(), (int)q.size(), 0, (sockaddr*)&a, sizeof a);
        for (int m = 0; m < 12; m++)
        {
            char b[2048]; const int n = (int)recvfrom((Sock)s, b, sizeof b - 1, 0, nullptr, nullptr); if (n <= 0) break;
            std::string r(b, n), low = r; for (char& c : low) c = (char)std::tolower((unsigned char)c); const size_t i = low.find("location:"); if (i == std::string::npos) continue;
            const size_t e = r.find_first_of("\r\n", i); std::string where = r.substr(i + 9, e == std::string::npos ? e : e - i - 9); while (!where.empty() && where[0] == ' ') where.erase(0, 1);
            bool old = false; for (auto const& o : seen) old |= o == where; if (old) continue; seen.push_back(where); if (Upnp(job, me, where)) break;
        }
    }
    Shut(s); return job.result.open;
}

// ---------------------------------------------------------------- NAT-PMP: a handful of bytes to the router itself

static int Pmp(uint32_t gate, const unsigned char* ask, int size, unsigned char* got)
{
    long long s = (long long)socket(AF_INET, SOCK_DGRAM, 0); if (s < 0) return 0; Patience(s, 400); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(5351); a.sin_addr.s_addr = htonl(gate); int n = 0;
    if (connect((Sock)s, (sockaddr*)&a, sizeof a) == 0) for (int k = 0; k < 2 && n <= 0; k++) if (send((Sock)s, (const char*)ask, size, 0) == size) n = (int)recv((Sock)s, (char*)got, 16, 0);
    Shut(s); return n > 3 && got[1] == ask[1] + 128 && got[2] == 0 && got[3] == 0 ? n : 0;
}
/// life in seconds, 0 = shut it again
static void PmpMap(unsigned char* m, int port, uint32_t life)
{
    const unsigned char hi = (unsigned char)(port >> 8), lo = (unsigned char)port;
    const unsigned char q[12] = { 0, 2, 0, 0, hi, lo, life ? hi : (unsigned char)0, life ? lo : (unsigned char)0, (unsigned char)(life >> 24), (unsigned char)(life >> 16), (unsigned char)(life >> 8), (unsigned char)life }; std::memcpy(m, q, 12);
}
static bool AskPmp(CoopDoor::Job& job, uint32_t me)
{
    const uint32_t gate = (me & 0xffffff00u) | 1u; if (gate == me) return false; unsigned char q[12] = { 0, 0 }, r[16] = {}; if (Pmp(gate, q, 2, r) < 12) return false;       // where nearly every router at home is
    const uint32_t ip = (uint32_t)r[8] << 24 | (uint32_t)r[9] << 16 | (uint32_t)r[10] << 8 | r[11]; PmpMap(q, job.port, 86400);
    if (Pmp(gate, q, 12, r) < 16 || (r[10] << 8 | r[11]) != job.port) return false; job.gate = gate; job.result.open = true; job.result.outside = ip; return true;
}

// ---------------------------------------------------------------- the addresses of this PC

#ifdef USE_CURL
static size_t Keep(char* p, size_t a, size_t b, void* to) { static_cast<std::string*>(to)->append(p, a * b); return a * b; }
#endif
/// The way the internet sees us
static uint32_t Outside()
{
#ifdef USE_CURL
    for (const char* url : { "https://checkip.amazonaws.com", "https://api.ipify.org" })
    {
        std::string t; CURL* c = curl_easy_init(); if (!c) return 0;
        curl_easy_setopt(c, CURLOPT_URL, url); curl_easy_setopt(c, CURLOPT_USERAGENT, "RigIt"); curl_easy_setopt(c, CURLOPT_FAILONERROR, 1L); curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L); curl_easy_setopt(c, CURLOPT_IPRESOLVE, (long)CURL_IPRESOLVE_V4);
        curl_easy_setopt(c, CURLOPT_CONNECTTIMEOUT, 4L); curl_easy_setopt(c, CURLOPT_TIMEOUT, 6L); curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, Keep); curl_easy_setopt(c, CURLOPT_WRITEDATA, &t);
#ifdef _WIN32
        curl_easy_setopt(c, CURLOPT_SSL_OPTIONS, CURLSSLOPT_NATIVE_CA);
#endif
        const bool ok = curl_easy_perform(c) == CURLE_OK; curl_easy_cleanup(c); while (!t.empty() && std::isspace((unsigned char)t.back())) t.pop_back(); in_addr o; if (ok && inet_pton(AF_INET, t.c_str(), &o) == 1) return ntohl(o.s_addr);
    }
#endif
    return 0;
}
static std::vector<uint32_t> Mine()
{
    std::vector<uint32_t> v;
#ifdef _WIN32
    char name[256] = {}; addrinfo h = {}, *l = nullptr; h.ai_family = AF_INET; if (gethostname(name, sizeof name - 1) != 0 || getaddrinfo(name, nullptr, &h, &l) != 0) return v;
    for (addrinfo* i = l; i; i = i->ai_next) v.push_back(ntohl(((sockaddr_in*)i->ai_addr)->sin_addr.s_addr)); freeaddrinfo(l);
#else
    ifaddrs* l = nullptr; if (getifaddrs(&l) != 0) return v; for (ifaddrs* i = l; i; i = i->ifa_next) if (i->ifa_addr && i->ifa_addr->sa_family == AF_INET) v.push_back(ntohl(((sockaddr_in*)i->ifa_addr)->sin_addr.s_addr)); freeifaddrs(l);
#endif
    return v;
}
static std::string NetName(uint32_t ip) { return ip >> 22 == (0x64400000u >> 22) ? "Tailscale" : ip >> 24 == 26 ? "Radmin VPN" : ip >> 24 == 25 ? "Hamachi" : "Other network, " + CoopDoor::Dotted(ip); }

void CoopDoor::Ask(Job& job, uint32_t me)
{
    Result& r = job.result; r.home = me; for (uint32_t ip : Mine()) if (ip != me && ip >> 24 != 127 && ip >> 16 != 0xa9fe) r.nets.push_back({ NetName(ip), ip });
    if (!AskUpnp(job, me)) AskPmp(job, me);
    if (r.open && r.outside != 0 && !Private(r.outside)) return;
    const bool behind = r.open && r.outside != 0; r.outside = Outside();       // open, but it stands behind another one: the provider's, or a second one at home
    if (behind) { r.open = false; r.shared = true; } else if (r.outside == 0) r.open = false;
}
std::shared_ptr<CoopDoor::Job> CoopDoor::Open(int port)
{
    const uint32_t me = Home(); std::shared_ptr<Job> job = std::make_shared<Job>(); job->port = port; if (!me) { job->done = true; return job; }
    std::thread([job, me]() { Ask(*job, me); job->done = true; }).detach(); return job;
}
void CoopDoor::Close(std::shared_ptr<Job> job)
{
    std::thread([job]() {
        if (job->gate) { unsigned char q[12], r[16] = {}; PmpMap(q, job->port, 0); Pmp(job->gate, q, 12, r); }
        else if (!job->url.empty()) Order(job->url, job->kind, "DeletePortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + std::to_string(job->port) + "</NewExternalPort><NewProtocol>TCP</NewProtocol>");
    }).detach();
}
