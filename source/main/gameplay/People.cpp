/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "People.h"

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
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

void People::SetClerk(bool on, Vector3 const& pos, float yaw)
{
    if (!on) { m_clerk.reset(); return; }
    if (m_clerk && m_clerk_pos.squaredDistance(pos) < 0.01f) return;
    m_clerk.reset(new Person(fmt::format("Clerk {}", m_named++))); m_clerk->SetLook(this->Look()); m_clerk->SetGlow(0.35f); m_clerk_pos = pos; m_clerk_yaw = m_clerk_turn = yaw;
}

void People::Clear() { m_clerk.reset(); m_people.clear(); m_count_t = 0.f; m_target = 0.f; }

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
        const float d = Flat(p, me); if (d < 16.f || d > 120.f) continue; if (d < 85.f && (p - eye).normalisedCopy().dotProduct(look) > 0.45f) continue;
        Walker k; k.walk = (int)q.first; k.s = s; k.dir = this->Pick(2) ? 1 : -1; k.side = k.side_to = this->Rnd(0.1f, 0.75f); k.pace = this->Rnd(1.05f, 1.6f); k.pos = p; k.body.reset(new Person(fmt::format("Passer-by {}", m_named++))); k.body->SetLook(this->Look()); k.body->SetGlow(m_glow); m_people.push_back(std::move(k)); return true;
    }
    return false;
}

void People::PushOut(Vector3& pos) const
{
    if (m_clerk) { Vector3 d = pos - m_clerk_pos; d.y = 0.f; const float l = d.length(); if (l < 0.55f && std::abs(pos.y - m_clerk_pos.y) < 1.7f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.55f - l); }
    for (Walker const& k : m_people)
    {
        Vector3 d = pos - k.pos; if (std::abs(d.y) > 1.7f) continue; d.y = 0.f; const float l = d.length(); if (l < 0.55f) pos += (l > 0.01f ? d / l : Vector3::UNIT_X) * (0.55f - l);
    }
}

void People::Update(float dt)
{
    if (dt <= 0.f) return; dt = std::min(dt, 0.1f);
    if (m_clerk)
    {
        Character* you = App::GetGameContext()->GetPlayerCharacter(); float to = m_clerk_yaw;
        if (you) { const Vector3 d = you->getPosition() - m_clerk_pos; if (Flat(you->getPosition(), m_clerk_pos) < 7.f) to = m_clerk_yaw + Math::Clamp((float)std::remainder(std::atan2(d.z, d.x) - m_clerk_yaw, Math::TWO_PI), -0.9f, 0.9f); }
        m_clerk_turn += Math::Clamp(to - m_clerk_turn, -2.f * dt, 2.f * dt); Person::Moment now; now.pos = m_clerk_pos; now.rot = Quaternion(Radian(-m_clerk_turn), Vector3::UNIT_Y); m_clerk->Update(now, dt);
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
    m_next -= dt; if (m_next <= 0.f && m_people.size() + 0.5f < m_target) { m_next = 0.35f; this->Spawn(me, eye, look); }

    for (size_t n = 0; n < m_people.size();)
    {
        Walker& k = m_people[n]; const float d = Flat(k.pos, me); const bool seen = (k.pos - eye).normalisedCopy().dotProduct(look) > 0.4f;
        if (d > 150.f || (d > 60.f && !seen && m_people.size() > m_target + 1.f) || k.turned > 6.f) { if (n + 1 < m_people.size()) std::swap(m_people[n], m_people.back()); m_people.pop_back(); continue; }
        n++;
        const Walk* w = &m_walks[k.walk]; float want = k.pace;
        if (k.pause > 0.f) { k.pause -= dt; want = 0.f; } else if (this->Rnd(0.f, 1.f) < dt * 0.012f && !k.crossing) k.pause = this->Rnd(2.5f, 9.f);
        // before the road: is anyone coming?
        bool here = false, ahead = false; this->At(*w, k.s, &here); this->At(*w, k.s + k.dir * 1.2f, &ahead); k.crossing = here;
        if (ahead && !here) { const Vector3 mid = this->At(*w, k.s + k.dir * 5.f); if (k.wait < 20.f && cars.IsComing(mid, 5.f)) { k.wait += dt; want = 0.f; } } else k.wait = 0.f;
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
        Person::Moment now; now.pos = k.pos; now.rot = Quaternion(Radian(-k.yaw), Vector3::UNIT_Y); k.body->Update(now, k.late); k.late = 0.f;
    }
}
