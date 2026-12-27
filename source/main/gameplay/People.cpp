/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "People.h"
#include "Coop.h"
#include <algorithm>
#include <cstring>
#include "ActorManager.h"
#include "Interiors.h"

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Collisions.h"
#include "GfxActor.h"
#include "Character.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "SkyManager.h"
#include "Terrain.h"

#include <OgreDataStream.h>
#include <OgreResourceGroupManager.h>
#include <algorithm>
#include <cmath>
#include <fmt/format.h>

using namespace Ogre;
using namespace RoR;

static const float CELL = 64.f;
static int CellOf(float x, float z) { return (int)std::floor(x / CELL) * 8192 + (int)std::floor(z / CELL); }
static float Flat(Vector3 const& a, Vector3 const& b) { return std::hypot(a.x - b.x, a.z - b.z); }

void People::Load(std::string const& group)
{
    this->Clear(); m_walks.clear(); m_grid.clear();
    try
    {
        if (!ResourceGroupManager::getSingleton().resourceExists(group, "rigit_walks.bin")) return;
        DataStreamPtr f = ResourceGroupManager::getSingleton().openResource("rigit_walks.bin", group);
        struct { char tag[4]; uint32 version, count; } head; if (f->read(&head, 12) != 12 || memcmp(head.tag, "RITW", 4) != 0 || head.version != 1 || head.count > 100000) { LOG("[RigIt|People] unknown file"); return; }
        m_walks.resize(head.count);
        for (Walk& w : m_walks)
        {
            uint16 n[2]; if (f->read(n, 4) != 4) throw std::runtime_error("cut short"); w.p.resize(n[0]); w.road.resize(n[0]); w.links.resize(n[1]); w.s.assign(n[0], 0.f);
            for (size_t i = 0; i < w.p.size(); i++) { float q[3]; uint32 on; f->read(q, 12); f->read(&on, 4); w.p[i] = Vector3(q[0], q[1], q[2]); w.road[i] = on != 0; if (i) w.s[i] = w.s[i - 1] + Flat(w.p[i], w.p[i - 1]); }
            for (Link& l : w.links) { float a, b; uint32 k; f->read(&a, 4); f->read(&k, 4); f->read(&b, 4); l = { a, k, b }; }
        }
        for (unsigned i = 0; i < m_walks.size(); i++) for (unsigned k = 0; k + 1 < m_walks[i].p.size(); k++) m_grid[CellOf(m_walks[i].p[k].x, m_walks[i].p[k].z)].push_back({ i, k });
        LOG("[RigIt|People] " + TOSTRING(m_walks.size()) + " walks");
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|People] ") + e.what()); m_walks.clear(); m_grid.clear(); }
}

void People::SetClerk(bool on, Vector3 const& pos, float yaw, std::string const& look)
{
    if (!on) { m_clerk.reset(); return; }
    if (m_clerk && m_clerk_pos.squaredDistance(pos) < 0.01f) return;
    m_clerk.reset(new Person(fmt::format("Clerk {}", m_named++))); m_clerk->SetLook(look.empty() ? this->Look() : look); m_clerk->SetGlow(0.35f); m_clerk->SetIndoors(App::GetGameContext()->GetActorManager()->GetInteriors().RoomAt(pos + Vector3(0.f, .3f, 0.f)) >= 0); m_clerk_pos = pos; m_clerk_yaw = m_clerk_turn = yaw;
}

void People::Clear() { m_ghosts.clear(); m_clerk.reset(); m_cast.clear(); m_people.clear(); m_count_t = 0.f; m_target = 0.f; }

Vector3 People::At(Walk const& w, float s, bool* road) const
{
    s = Math::Clamp(s, 0.f, w.s.back()); size_t k = std::upper_bound(w.s.begin(), w.s.end(), s) - w.s.begin(); k = std::min(std::max<size_t>(k, 1), w.p.size() - 1);
    if (road) *road = w.road[k] && w.road[k - 1]; const float f = (s - w.s[k - 1]) / std::max(1e-3f, w.s[k] - w.s[k - 1]); return w.p[k - 1] + (w.p[k] - w.p[k - 1]) * f;
}

/// Everyday clothes, the same pieces as in the player's wardrobe (scripts/rigit_person.as)
std::string People::Look()
{
    static const uint32 SKIN[] = { 0xf0c8aa, 0xe2b08a, 0xd6a080, 0xbf8a62, 0xa06c48, 0x7c5238, 0x5c3c28, 0x44291c }, HAIR[] = { 0x1a1412, 0x2c1e16, 0x4a3020, 0x6e4a2c, 0x96643a, 0xb88a4e, 0xd8b878, 0x8c3a1c, 0x707070, 0xb8b8b8 },
        CLOTH[] = { 0x96281f, 0xc8501e, 0xd89a24, 0x5e6e34, 0x2c5a3c, 0x2e6e74, 0x344a70, 0x4a6ea0, 0x503c70, 0x8c4860, 0x5c3a26, 0x9a7a52, 0xc8b894, 0xe6e4dc, 0x9a9c9e, 0x5a5c60, 0x34363a, 0x1c1c1e }, PANTS[] = { 0x344a70, 0x2a3a58, 0x4a5e80, 0x5a5c60, 0x34363a, 0x1c1c1e, 0x9a7a52, 0x6a5a40 }, SHOES[] = { 0x5c3a26, 0x34363a, 0x1c1c1e, 0xe6e4dc, 0x96281f };
    static const char* const HAIR_M[] = { "buzz", "short", "short", "parted", "slick", "mullet", "curly", "afro", "" }, * const HAIR_F[] = { "long", "bob", "ponytail", "bun", "curly", "long", "afro" }, * const TOP[] = { "tee", "tee", "tee", "tank", "long", "flannel", "work", "hoodie", "jacket", "denim" }, * const LEGS[] = { "jeans", "jeans", "jeans", "rolled", "work", "shorts", "sweats" }, * const SHOE[] = { "sneakers", "sneakers", "loafers", "boots", "western" }, * const HAT[] = { "cap", "trucker", "beanie", "capback", "western" }, * const BEARD[] = { "stubble", "full", "goatee", "tash", "handlebar" };
    auto shade = [](uint32 c, float k) { uint32 o = 0; for (int i = 16; i >= 0; i -= 8) o |= (uint32)std::min(255.f, ((c >> i) & 255) * k) << i; return o; };
    const bool f = this->Pick(2) == 1; const std::string T = f ? "_f" : "_m"; const uint32 skin = SKIN[this->Pick(8)], hair = HAIR[skin == SKIN[5] || skin == SKIN[6] || skin == SKIN[7] ? this->Pick(2) : this->Pick(10)], top = CLOTH[this->Pick(18)], legs = PANTS[this->Pick(8)], shoe = SHOES[this->Pick(5)];
    std::string s = fmt::format("body{},{:06x};brows,{:06x},{:06x}", T, skin, hair, hair); const bool hat = this->Pick(f ? 9 : 4) == 0; const std::string h = f ? HAIR_F[this->Pick(7)] : HAIR_M[this->Pick(9)];
    if (!h.empty()) s += fmt::format(";hair_{}{},{:06x},202020", h, hat ? "_h" : "", hair);
    if (!f && this->Pick(3) == 0) s += fmt::format(";beard_{},{:06x},{:06x}", BEARD[1 + this->Pick(4)], hair, hair);
    const std::string t = TOP[this->Pick(10)], l = LEGS[this->Pick(7)]; s += fmt::format(";top_{}{},{:06x},{:06x}", t, T, top, t == "flannel" ? 0x221e22u : t == "work" ? 0xdcdad2u : shade(top, 0.62f)); s += fmt::format(";leg_{}{},{:06x},{:06x}", l, T, legs, shade(legs, l == "rolled" ? 1.45f : 0.72f));
    const std::string sh = SHOE[this->Pick(5)]; s += fmt::format(";shoe_{},{:06x},{:06x}", sh, shoe, sh == "sneakers" ? 0xe4e4e0u : shade(shoe, 0.55f));
    if (hat) { const uint32 c = CLOTH[this->Pick(18)]; const std::string k = HAT[this->Pick(5)]; s += fmt::format(";hat_{},{:06x},{:06x}", k, c, k == "trucker" ? 0xe6e4dcu : shade(c, 0.55f)); }
    if (this->Pick(6) == 0) s += fmt::format(";eyes_{},1c1c1e,1c1c1e", this->Pick(2) ? "shades" : "reading");
    if (this->Pick(8) == 0) { const uint32 c = CLOTH[this->Pick(18)]; s += fmt::format(";pack{},{:06x},{:06x}", T, c, shade(c, 0.6f)); }
    return s;
}

bool People::Spawn(Vector3 const& me, Vector3 const& eye, Vector3 const& look)
{
    for (int tries = 0; tries < 8; tries++)
    {
        const float a = this->Rnd(0.f, Math::TWO_PI), r = this->Rnd(20.f, 115.f); auto cell = m_grid.find(CellOf(me.x + r * std::cos(a), me.z + r * std::sin(a))); if (cell == m_grid.end()) continue;
        const auto q = cell->second[this->Pick((int)cell->second.size())]; const Walk& w = m_walks[q.first]; const float s = this->Rnd(w.s[q.second], w.s[q.second + 1]); bool road = false; const Vector3 p = this->At(w, s, &road); if (road) continue;
        const float d = Flat(p, me); if (d < 16.f || d > 120.f) continue; bool close = false; for (Vector3 const& f : App::GetCoop()->Friends()) close = close || Flat(p, f) < 30.f; if (close) continue; if (d < 85.f && (p - eye).normalisedCopy().dotProduct(look) > 0.45f) continue;
        Walker k; k.walk = (int)q.first; k.s = s; k.dir = this->Pick(2) ? 1 : -1; k.side = k.side_to = this->Rnd(0.1f, 0.75f); k.pace = this->Rnd(1.05f, 1.6f); k.pos = p; k.number = m_named; k.look = this->Look(); k.body.reset(new Person(fmt::format("Passer-by {}", m_named++))); k.body->SetLook(k.look); k.body->SetGlow(m_glow); m_people.push_back(std::move(k)); return true;
    }
    return false;
}

void People::PushOut(Vector3& pos) const
{
    if (m_clerk) { Vector3 d = pos - m_clerk_pos; d.y = 0.f; const float l = d.length(); if (l < 0.55f && std::abs(pos.y - m_clerk_pos.y) < 1.7f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.55f - l); }
    for (Part const& a : m_cast) if (a.way != RIDE) { Vector3 d = pos - a.pos; if (std::abs(d.y) > 1.7f) continue; d.y = 0.f; const float l = d.length(); if (l < 0.45f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.45f - l); }
    for (Ghost const& g : m_ghosts) if (!g.ride) { Vector3 d = pos - g.pos; if (std::abs(d.y) > 1.7f) continue; d.y = 0.f; const float l = d.length(); if (l < 0.45f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.45f - l); }
    for (Walker const& k : m_people)
    {
        Vector3 d = pos - k.pos; if (std::abs(d.y) > 1.7f) continue; d.y = 0.f; const float l = d.length(); if (l < 0.55f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.55f - l);
    }
}

// ---- co-op

#pragma pack(push, 1)
struct WireMan { uint16_t id; float x, y, z; int16_t yaw, speed; int8_t pose; uint8_t ride, look; };
#pragma pack(pop)
std::string People::Pack(std::vector<Vector3> const& friends, bool looks)
{
    std::string o; auto add = [&](int id, Vector3 const& p, float yaw, float speed, int pose, bool ride, std::string const& look)
    {
        bool near_ = false; for (Vector3 const& f : friends) near_ = near_ || Flat(p, f) < 190.f; if (!near_) return; const size_t n = looks ? std::min<size_t>(look.size(), 250) : 0;
        WireMan w = { (uint16_t)id, p.x, p.y, p.z, (int16_t)(std::remainder(yaw, Math::TWO_PI) * 10000.f), (int16_t)(Math::Clamp(speed, -20.f, 20.f) * 1000.f), (int8_t)pose, (uint8_t)ride, (uint8_t)n }; o.append((const char*)&w, sizeof w); o.append(look, 0, n);
    };
    for (Walker const& k : m_people) add(k.number & 0x7fff, k.pos, k.yaw, k.speed, k.low > 0.f ? (int)Person::GRIP_COWER : -1, false, k.look);
    for (Part const& a : m_cast) add(0x8000 | (a.id & 0x7fff), a.pos, a.yaw, a.speed, a.pose, a.way == RIDE, a.look); return o;
}
void People::Unpack(int from, std::string const& d)
{
    std::vector<int> now; size_t at = 0;
    while (at + sizeof(WireMan) <= d.size())
    {
        WireMan w; std::memcpy(&w, &d[at], sizeof w); at += sizeof w; if (at + w.look > d.size() || now.size() > 200 || !std::isfinite(w.x) || !std::isfinite(w.y) || !std::isfinite(w.z)) return; const std::string look = d.substr(at, w.look); at += w.look; const int net = from * 65536 + w.id; now.push_back(net);
        Ghost* g = nullptr; for (Ghost& k : m_ghosts) if (k.net == net) g = &k; if (!g) { if (look.empty()) continue; Ghost k; k.net = net; k.pos = Vector3(w.x, w.y, w.z); k.yaw = w.yaw / 10000.f; k.look = look; k.body.reset(new Person(fmt::format("Theirs {}", net))); k.body->SetLook(look); k.body->SetGlow(m_glow); m_ghosts.push_back(std::move(k)); g = &m_ghosts.back(); }
        if (!look.empty() && look != g->look) { g->look = look; g->body->SetLook(look); } g->to = Vector3(w.x, w.y, w.z); g->yaw_to = w.yaw / 10000.f; g->speed = w.speed / 1000.f; g->pose = w.pose; g->ride = w.ride != 0; g->age = 0.f;
    }
    for (Ghost& g : m_ghosts) if (g.net / 65536 == from && std::find(now.begin(), now.end(), g.net) == now.end()) g.age = 99.f;
}
void People::Forget(int from) { for (Ghost& g : m_ghosts) if (from < 0 || g.net / 65536 == from) g.age = 99.f; }

void People::Update(float dt)
{
    if (dt <= 0.f) return; dt = std::min(dt, 0.1f);
    if (m_clerk)
    {
        Character* you = App::GetGameContext()->GetPlayerCharacter(); float to = m_clerk_yaw;
        if (you) { const Vector3 d = you->getPosition() - m_clerk_pos; if (Flat(you->getPosition(), m_clerk_pos) < 7.f) to = m_clerk_yaw + Math::Clamp((float)std::remainder(std::atan2(d.z, d.x) - m_clerk_yaw, Math::TWO_PI), -0.9f, 0.9f); }
        m_clerk_turn += Math::Clamp(to - m_clerk_turn, -2.f * dt, 2.f * dt); Person::Moment now; now.pos = m_clerk_pos; now.rot = Quaternion(Radian(-m_clerk_turn), Vector3::UNIT_Y); m_clerk->Update(now, dt);
    }
    for (Part& a : m_cast) this->Play(a, dt);
    for (size_t n = 0; n < m_ghosts.size();)
    {
        Ghost& g = m_ghosts[n]; g.age += dt; if (g.age > 3.f) { m_ghosts.erase(m_ghosts.begin() + n); continue; } n++; if (!g.body) continue; Person::Moment now; const float far_ = Flat(g.pos, App::GetCameraManager()->GetCameraNode()->getPosition()); g.body->SetVisible(far_ < 190.f); g.body->SetFar(far_);
        if (g.ride) { if (!App::GetCoop()->SeatBeside(g.net / 65536, now.pos, now.rot)) { now.pos = g.pos; now.rot = Quaternion(Radian(-g.yaw), Vector3::UNIT_Y); } g.pos = now.pos; now.seated = true; }
        else { const Vector3 want = g.to + Vector3(std::cos(g.yaw_to), 0.f, std::sin(g.yaw_to)) * g.speed * std::min(g.age, .4f); const float k = 1.f - std::exp(-dt * 8.f); g.pos = g.pos.squaredDistance(want) > 36.f ? want : g.pos + (want - g.pos) * k; g.yaw += std::remainder(g.yaw_to - g.yaw, Math::TWO_PI) * k; now.pos = g.pos; now.rot = Quaternion(Radian(-g.yaw), Vector3::UNIT_Y); now.crouch = g.pose == Person::GRIP_COWER ? .8f : 0.f; }
        if (g.pose >= 0) g.body->Pose(g.pose); if (far_ < 190.f) g.body->Update(now, dt);
    }
    if (m_walks.empty()) return;
    Character* person = App::GetGameContext()->GetPlayerCharacter(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); if (!person && !mine) return;
    const Vector3 me = mine ? mine->getPosition() : person->getPosition(); SceneNode* cam = App::GetCameraManager()->GetCameraNode(); const Vector3 eye = cam->getPosition(), look = cam->getOrientation() * Vector3::NEGATIVE_UNIT_Z; Traffic& cars = App::GetGameContext()->GetActorManager()->GetTraffic();

    m_count_t -= dt;
    if (m_count_t <= 0.f)
    {
        m_count_t = 2.f; float sum = 0.f, hour = 12.f;
#ifdef USE_CAELUM
        if (App::GetGameContext()->GetTerrain() && App::GetGameContext()->GetTerrain()->getSkyManager()) hour = App::GetGameContext()->GetTerrain()->getSkyManager()->GetHour();
#endif
        const bool night = hour < 6.f || hour > 20.f; m_glow = night ? 0.09f : 0.f; const int R = 2; for (int x = -R; x <= R; x++) for (int z = -R; z <= R; z++)
        {
            auto cell = m_grid.find(CellOf(me.x + x * CELL, me.z + z * CELL)); if (cell == m_grid.end()) continue; for (auto& q : cell->second) { const Walk& w = m_walks[q.first]; if (Flat(w.p[q.second], me) < 115.f) sum += w.s[q.second + 1] - w.s[q.second]; }
        }
        m_target = std::min(16.f, sum / 55.f) * (night ? 0.3f : 1.f) * App::rigit_people->getFloat(); for (Walker& k : m_people) k.body->SetGlow(m_glow);
    }
    const std::vector<Vector3> friends = App::GetCoop()->Friends(); size_t here = friends.empty() ? m_people.size() : 0; if (!friends.empty()) { for (Walker const& k : m_people) here += Flat(k.pos, me) < 150.f; for (Ghost const& g : m_ghosts) here += Flat(g.pos, me) < 150.f; }
    m_next -= dt; if (m_next <= 0.f && App::GetCoop()->Leads(me) && here + 0.5f < m_target) { m_next = 0.35f; this->Spawn(me, eye, look); }

    for (size_t n = 0; n < m_people.size();)
    {
        Walker& k = m_people[n]; float d = Flat(k.pos, me); for (Vector3 const& f : friends) d = std::min(d, Flat(k.pos, f)); const bool seen = (k.pos - eye).normalisedCopy().dotProduct(look) > 0.4f;
        if (d > 150.f || (d > 60.f && !seen && m_people.size() > m_target + 1.f) || k.turned > 6.f) { if (n + 1 < m_people.size()) std::swap(m_people[n], m_people.back()); m_people.pop_back(); continue; }
        n++;
        const Walk* w = &m_walks[k.walk]; float want = k.pace; if (k.fear > 0.f) { k.fear -= dt; want = 4.6f; k.pause = 0.f; } if (k.low > 0.f) { k.low -= dt; want = 0.f; k.pause = 0.f; k.body->Pose(Person::GRIP_COWER); if (k.low <= 0.f) k.fear = 14.f; }
        if (k.pause > 0.f) { k.pause -= dt; want = 0.f; } else if (this->Rnd(0.f, 1.f) < dt * 0.012f && !k.crossing) k.pause = this->Rnd(2.5f, 9.f);
        // before the road: is anyone coming?
        bool here = false, ahead = false; this->At(*w, k.s, &here); this->At(*w, k.s + k.dir * 1.2f, &ahead); k.crossing = here;
        if (ahead && !here) { const Vector3 mid = this->At(*w, k.s + k.dir * 5.f); if (k.fear <= 0.f && k.wait < 20.f && cars.IsComing(mid, 5.f)) { k.wait += dt; want = 0.f; } } else k.wait = 0.f;
        // you are in the way
        if (!mine && person)
        {
            const Vector3 to = me - k.pos; const Vector3 f(std::cos(k.yaw), 0.f, std::sin(k.yaw)); const float along = to.x * f.x + to.z * f.z, across = -to.x * f.z + to.z * f.x;
            if (std::abs(to.y) < 1.8f && along > 0.f && along < 2.6f && std::abs(across) < 0.8f && k.aside <= 0.f) { k.side_to = k.side + (across > 0.f ? -1.f : 1.f); if (std::abs(k.side_to) > 1.05f) k.side_to = k.side + (across > 0.f ? 1.f : -1.f); k.aside = 3.f; }
            if (along > -0.1f && along < 0.75f && std::abs(across) < 0.55f && std::abs(to.y) < 1.8f) want = 0.f;
        }
        if (k.aside > 0.f) { k.aside -= dt; if (k.aside <= 0.f) k.side_to = this->Rnd(0.1f, 0.75f); }
        k.side += Math::Clamp(k.side_to - k.side, -0.8f * dt, 0.8f * dt); k.speed += Math::Clamp(want - k.speed, -4.f * dt, 2.2f * dt);
        // along the walk, round a corner now and then, back at its end
        const float s0 = k.s; k.s += k.dir * k.speed * dt; k.turned = std::max(0.f, k.turned - dt * 0.05f);
        for (Link const& l : w->links) if ((l.s - s0) * (l.s - k.s) <= 0.f && s0 != k.s && this->Rnd(0.f, 1.f) < 0.4f) { k.walk = (int)l.walk; k.s = l.s_there; k.dir = this->Pick(2) ? 1 : -1; w = &m_walks[k.walk]; break; }
        if (k.s <= 0.3f || k.s >= w->s.back() - 0.3f) { k.dir = k.s <= 0.3f ? 1 : -1; k.s = Math::Clamp(k.s, 0.35f, w->s.back() - 0.35f); k.turned += 1.f; }
        const Vector3 a = this->At(*w, k.s), b = this->At(*w, k.s + k.dir * 1.1f); Vector3 f = b - a; f.y = 0.f; if (f.normalise() < 0.01f) f = Vector3(std::cos(k.yaw), 0.f, std::sin(k.yaw));
        const Vector3 goal = a + Vector3(-f.z, 0.f, f.x) * k.side + f * 0.35f; Vector3 go = goal - k.pos; const float rise = go.y; go.y = 0.f; const float far_ = go.length(); if (far_ > 6.f) { k.pos = goal; go = Vector3::ZERO; }
        const float step = std::min(far_, std::max(k.speed, 0.f) * dt * (far_ > 0.8f ? 1.5f : 1.f)); if (far_ > 0.02f && far_ <= 6.f) k.pos += go / far_ * step; k.pos.y += Math::Clamp(rise, -1.6f * dt, 1.6f * dt); if (std::abs(rise) > 1.2f) k.pos.y = goal.y;
        const float heading = far_ > 0.12f && k.speed > 0.2f ? std::atan2(go.z, go.x) : k.yaw, turn = std::remainder(heading - k.yaw, Math::TWO_PI); k.yaw += Math::Clamp(turn, -4.5f * dt, 4.5f * dt);
        // far away the legs may move in coarser steps
        k.late += dt; if (d > 45.f && k.late < 0.05f) continue; if (!seen && d > 12.f && k.late < 0.1f) continue;
        Person::Moment now; now.pos = k.pos; now.rot = Quaternion(Radian(-k.yaw), Vector3::UNIT_Y); now.crouch = k.low > 0.f ? std::min(1.f, k.low) : 0.f; k.body->Update(now, k.late); k.late = 0.f;
    }
}

// ---------------------------------------------------------------- people the scripts direct

int People::Enter(std::string const& look, Vector3 const& pos, float yaw)
{
    Part a; a.id = m_cast_id++; a.pos = pos; a.to = pos; a.yaw = yaw; a.body.reset(new Person(fmt::format("Cast {}", a.id))); a.look = look.empty() ? this->Look() : look; a.body->SetLook(a.look); a.body->SetGlow(a.body->IsIndoors() ? std::max(0.35f, m_glow) : m_glow); if (App::GetGameContext()->GetActorManager()->GetInteriors().RoomAt(pos + Vector3(0.f, .3f, 0.f)) >= 0) { a.body->SetIndoors(true); a.body->SetGlow(0.35f); } m_cast.push_back(std::move(a)); return m_cast.back().id;
}
void People::Leave(int id) { for (size_t i = 0; i < m_cast.size(); i++) if (m_cast[i].id == id) { m_cast.erase(m_cast.begin() + i); return; } }
void People::Direct(int id, int way, Vector3 const& to, float speed)
{
    for (Part& a : m_cast) if (a.id == id) { if (a.way != way) { a.walk = -1; a.trail.clear(); a.state = 1; } if (way == GO && a.to.squaredDistance(to) > 0.01f) a.state = 1; a.way = way; a.to = to; a.pace = speed; if (way == STAND) { a.yaw = speed; a.state = 0; } }
}
void People::Pose(int id, int grip) { for (Part& a : m_cast) if (a.id == id) a.pose = grip; }
Vector3 People::Where(int id) const { Part const* a = this->Find(id); return a ? a->pos : Vector3(0.f, -1000.f, 0.f); }
int People::State(int id) const { Part const* a = this->Find(id); return a ? a->state : -1; }

Vector3 People::Sidewalk(Vector3 const& near_, float least, float most)
{
    std::vector<Vector3> can; const int R = (int)std::ceil(most / CELL);
    for (int x = -R; x <= R; x++) for (int z = -R; z <= R; z++)
    {
        auto cell = m_grid.find(CellOf(near_.x + x * CELL, near_.z + z * CELL)); if (cell == m_grid.end()) continue;
        for (auto& q : cell->second) { const Walk& w = m_walks[q.first]; if (w.road[q.second] || w.road[q.second + 1]) continue; const Vector3 m = (w.p[q.second] + w.p[q.second + 1]) * 0.5f; const float d = Flat(m, near_); if (d >= least && d <= most) can.push_back(m); }
    }
    return can.empty() ? Vector3(0.f, -1000.f, 0.f) : can[this->Pick((int)can.size())];
}

void People::Scare(Vector3 const& at, float radius)
{
    for (Walker& k : m_people) if (Flat(k.pos, at) < radius && k.low <= 0.f)
    {
        const Walk& w = m_walks[k.walk]; const Vector3 a = this->At(w, k.s - 2.f), b = this->At(w, k.s + 2.f); k.dir = Flat(b, at) > Flat(a, at) ? 1 : -1; k.fear = this->Rnd(9.f, 16.f); k.turned = 0.f;
    }
}

int People::Hit(Vector3 const& from, Vector3 const& dir, float& dist, bool strike, bool& passer)
{
    int who = -1; passer = false; size_t at = 0;
    auto test = [&](Vector3 const& feet) // an upright post 0.28 m thick
    {
        const Vector3 o = from - feet; const float a = dir.x * dir.x + dir.z * dir.z; if (a < 1e-5f) return -1.f; const float b = o.x * dir.x + o.z * dir.z, c = o.x * o.x + o.z * o.z - 0.28f * 0.28f, q = b * b - a * c; if (q < 0.f) return -1.f;
        const float t = (-b - std::sqrt(q)) / a, y = o.y + dir.y * t; return t > 0.f && y > -0.05f && y < 1.85f ? t : -1.f;
    };
    for (Part const& a : m_cast) if (a.way != RIDE) { const float t = test(a.pos); if (t > 0.f && t < dist) { dist = t; who = a.id; passer = false; } }
    for (size_t i = 0; i < m_people.size(); i++) { const float t = test(m_people[i].pos); if (t > 0.f && t < dist) { dist = t; who = (int)i; passer = true; at = i; } }
    if (who >= 0 && passer && strike) { m_people[at].low = 7.f; m_people[at].speed = 0.f; }
    return who;
}

Vector3 People::Around(Vector3 const& from, Vector3 const& to) const
{
    for (ActorPtr const& t : App::GetGameContext()->GetActorManager()->GetActors())
    {
        if (Flat(t->getPosition(), from) > 14.f || std::abs(t->getPosition().y - from.y) > 4.f || t->ar_num_nodes < 8) continue; Vector3 f = t->getDirection(); f.y = 0.f; if (f.normalise() < 0.5f) continue; const Vector3 c = t->getPosition(); const float R = 0.32f; // seen from above a truck is a box, and people have width
        float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f; for (int i = 0; i < t->ar_num_nodes; i += 2) { const Vector3 d = t->ar_nodes[i].AbsPosition - c; if (d.squaredLength() > 81.f) continue; const float x = d.x * f.x + d.z * f.z, z = -d.x * f.z + d.z * f.x; x0 = std::min(x0, x); x1 = std::max(x1, x); z0 = std::min(z0, z); z1 = std::max(z1, z); }
        x0 -= R; x1 += R; z0 -= R; z1 += R; auto in = [&](Vector3 const& p) { const Vector3 d = p - c; return Vector2(d.x * f.x + d.z * f.z, -d.x * f.z + d.z * f.x); }; auto out = [&](Vector2 const& q) { return Vector3(c.x + f.x * q.x - f.z * q.y, from.y, c.z + f.z * q.x + f.x * q.y); };
        auto cut = [&](Vector2 const& a, Vector2 const& b) { float s = 0.f, e = 1.f; const float o[2] = { a.x, a.y }, v[2] = { b.x - a.x, b.y - a.y }, lo[2] = { x0 + 0.06f, z0 + 0.06f }, hi[2] = { x1 - 0.06f, z1 - 0.06f }; for (int k = 0; k < 2; k++) { if (std::abs(v[k]) < 1e-5f) { if (o[k] <= lo[k] || o[k] >= hi[k]) return false; continue; } float p = (lo[k] - o[k]) / v[k], q = (hi[k] - o[k]) / v[k]; if (p > q) std::swap(p, q); s = std::max(s, p); e = std::min(e, q); } return s < e; };
        auto held = [&](Vector2 const& p) { return p.x > x0 + 0.05f && p.x < x1 - 0.05f && p.y > z0 + 0.05f && p.y < z1 - 0.05f; };
        auto shove = [&](Vector2 const& p) { const float l = p.x - x0, r = x1 - p.x, n = p.y - z0, m = z1 - p.y, k = std::min(std::min(l, r), std::min(n, m)); return k == n ? Vector2(p.x, z0) : k == m ? Vector2(p.x, z1) : k == l ? Vector2(x0, p.y) : Vector2(x1, p.y); };
        const Vector2 a = in(from); if (held(a)) return out(shove(a) * 1.02f); Vector2 b = in(to); const bool into = held(b); if (into) b = shove(b); if (!cut(a, b)) { if (into) return out(b); continue; }
        float best = 1e9f; Vector2 go = b; const Vector2 K[4] = { { x0, z0 }, { x1, z0 }, { x1, z1 }, { x0, z1 } };
        for (Vector2 const& k : K) { if (cut(a, k)) continue; const float way = (k - a).length() + (b - k).length() + (cut(k, b) ? 1.5f : 0.f); if (way < best && (k - a).length() > 0.25f) { best = way; go = k; } }
        return out(go);
    }
    return to;
}

void People::Play(Part& a, float dt)
{
    Character* you = App::GetGameContext()->GetPlayerCharacter(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); const Vector3 me = mine ? mine->getPosition() : you ? you->getPosition() : a.pos; Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions();
    Person::Moment now; Vector3 goal = a.pos; float pace = a.pace; bool fixed = false;
    if (a.way == RIDE)
    {
        ActorPtr t = App::GetGameContext()->GetActorManager()->GetActorById((int)a.to.x);
        if (t && t->GetGfxActor()) { Vector3 seat; Quaternion rot; t->GetGfxActor()->CalculateDriverPos(seat, rot); a.pos = seat + rot * Vector3(0.f, 0.f, 0.82f); now.seated = true; now.pos = a.pos; now.rot = rot; a.state = 2; if (a.pose >= 0) a.body->Pose(a.pose); a.body->SetVisible(true); a.body->Update(now, dt); return; }
        a.way = STAND;
    }
    if (a.way == GO) { goal = a.to; if (Flat(goal, a.pos) < 0.45f) { a.state = 2; pace = 0.f; } }
    else if (a.way == FOLLOW)
    {
        if (!mine && (a.trail.empty() || Flat(a.trail.back(), me) > 0.3f)) a.trail.push_back(me); if (a.trail.size() > 400) a.trail.pop_front();
        float left = Flat(a.pos, me); if (a.trail.size() > 1) { left = 0.f; Vector3 p = a.pos; for (Vector3 const& q : a.trail) { left += Flat(p, q); p = q; } }
        while (a.trail.size() > 1 && Flat(a.trail.front(), a.pos) < 0.35f) a.trail.pop_front();
        goal = a.trail.empty() ? a.pos : a.trail.front(); pace = left < 1.35f || mine ? 0.f : std::min(a.pace, 1.2f + (left - 1.35f) * 1.6f); a.state = pace > 0.f ? 1 : 2;
    }
    else if (a.way == FLEE)
    {
        if (a.walk < 0) // onto the nearest sidewalk
        {
            float best = 45.f; for (int x = -1; x < 2; x++) for (int z = -1; z < 2; z++) { auto cell = m_grid.find(CellOf(a.pos.x + x * CELL, a.pos.z + z * CELL)); if (cell == m_grid.end()) continue; for (auto& q : cell->second) { const Walk& w = m_walks[q.first]; for (int k = 0; k < 2; k++) { const float d = Flat(w.p[q.second + k], a.pos); if (d < best) { best = d; a.walk = (int)q.first; a.s = w.s[q.second + k]; } } } }
            if (a.walk >= 0) { const Walk& w = m_walks[a.walk]; a.dir = Flat(this->At(w, a.s + 3.f), me) > Flat(this->At(w, a.s - 3.f), me) ? 1 : -1; }
        }
        if (a.walk < 0) { Vector3 d = a.pos - me; d.y = 0.f; if (d.normalise() < 0.01f) d = Vector3::UNIT_X; goal = a.pos + d * 5.f; a.state = 1; }
        else
        {
            const Walk* w = &m_walks[a.walk]; const float s0 = a.s; a.s += a.dir * a.speed * dt; a.state = 1; a.turned = std::max(0.f, a.turned - dt); auto worth = [&](Walk const& v, float s, int dir) { return Flat(this->At(v, s + dir * 9.f), me) - Flat(this->At(v, s), me) + ((s + dir * 9.f < 0.f || s + dir * 9.f > v.s.back()) ? -6.f : 0.f) + this->Rnd(0.f, 4.f); };
            for (Link const& l : w->links) if ((l.s - s0) * (l.s - a.s) <= 0.f && s0 != a.s) { const float on = worth(*w, a.s, a.dir), up = worth(m_walks[l.walk], l.s_there, 1), down = worth(m_walks[l.walk], l.s_there, -1); if (std::max(up, down) > on) { a.walk = (int)l.walk; a.s = l.s_there; a.dir = up > down ? 1 : -1; w = &m_walks[a.walk]; } break; }
            if (a.s <= 0.4f || a.s >= w->s.back() - 0.4f) { a.s = Math::Clamp(a.s, 0.4f, std::max(0.4f, w->s.back() - 0.4f)); if (Flat(me, a.pos) > 14.f) a.dir = -a.dir; else { a.state = 3; pace = 0.f; } }
            // headed off: turn round, but not at every step
            if (a.turned <= 0.f && a.state != 3) { const Vector3 f = this->At(*w, a.s + a.dir * 2.f) - a.pos, u = me - a.pos; if (Flat(me, a.pos) < 9.f && f.x * u.x + f.z * u.z > 0.f) { a.dir = -a.dir; a.turned = 2.5f; } }
            const Vector3 p = this->At(*w, a.s), q = this->At(*w, a.s + a.dir * 1.2f); Vector3 f = q - p; f.y = 0.f; f.normalise(); goal = p + f * 0.5f + Vector3(-f.z, 0.f, f.x) * a.side; if (Flat(goal, a.pos) > 25.f) a.walk = -1;
        }
    }
    else { pace = 0.f; fixed = true; }
    if (!fixed) goal = this->Around(a.pos, goal);
    a.speed += Math::Clamp(pace - a.speed, -9.f * dt, 6.f * dt); Vector3 go = goal - a.pos; go.y = 0.f; const float far_ = go.length(); if (far_ > 0.02f && a.speed > 0.01f) a.pos += go / far_ * std::min(far_, a.speed * dt);
    const float heading = !fixed && far_ > 0.1f && a.speed > 0.25f ? std::atan2(go.z, go.x) : !fixed && a.state != 0 ? std::atan2(me.z - a.pos.z, me.x - a.pos.x) : a.yaw; a.yaw += Math::Clamp((float)std::remainder(heading - a.yaw, Math::TWO_PI), -6.f * dt, 6.f * dt);
    if (land) { const float y = land->getSurfaceHeightBelow(a.pos.x, a.pos.z, a.pos.y + 0.9f); if (std::abs(y - a.pos.y) > 1.5f) a.pos.y = y; else a.pos.y += Math::Clamp(y - a.pos.y, -4.f * dt, 4.f * dt); }
    const float d = Flat(a.pos, App::GetCameraManager()->GetCameraNode()->getPosition()); if (d > 190.f) { a.body->SetVisible(false); return; } a.body->SetVisible(true); a.body->SetFar(d);
    if (a.pose >= 0) a.body->Pose(a.pose); now.pos = a.pos; now.rot = Quaternion(Radian(-a.yaw), Vector3::UNIT_Y); now.crouch = a.pose == Person::GRIP_COWER ? 0.8f : 0.f; a.body->SetGlow(a.body->IsIndoors() ? std::max(0.35f, m_glow) : m_glow); a.body->Update(now, dt);
}
