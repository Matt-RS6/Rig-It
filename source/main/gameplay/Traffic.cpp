/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "Traffic.h"
#include "Coop.h"
#include <map>
#include <cstring>
#include <set>

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Character.h"
#include "GameContext.h"
#include "Parked.h"
#include "SoundScriptManager.h"

#include <OgreDataStream.h>
#include <OgreMaterialManager.h>
#include <OgreResourceGroupManager.h>
#include <OgreTechnique.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>

using namespace Ogre;
using namespace RoR;

static const float CELL = 128.f, MPH = 0.44704f, SEE = 95.f;           // SEE: how far a driver plans ahead
static const char* const PACK_GROUP = "RigItItemsRG";
struct Model { const char* name; float l, h, w, kg; float share; int colours; };
static const Model MODELS[] = { { "sedan", 4.75f, 1.42f, 1.84f, 1350.f, 30.f, 14 }, { "hatch", 4.05f, 1.43f, 1.74f, 1050.f, 17.f, 14 }, { "wagon", 4.8f, 1.46f, 1.84f, 1450.f, 12.f, 14 }, { "suv", 4.8f, 1.78f, 1.94f, 1950.f, 13.f, 14 },
    { "pickup", 5.45f, 1.74f, 1.98f, 1900.f, 15.f, 14 }, { "van", 5.15f, 2.02f, 2.0f, 1950.f, 7.f, 14 }, { "boxtruck", 7.2f, 3.05f, 2.34f, 5200.f, 4.f, 4 }, { "bus", 10.9f, 3.02f, 2.52f, 11000.f, 2.f, 3 }, { "tow", 6.1f, 1.95f, 2.0f, 2900.f, 0.7f, 14 },
    { "police", 4.8f, 1.60f, 1.84f, 1750.f, 0.f, -1 }, { "ambulance", 5.95f, 2.8f, 2.25f, 3900.f, 0.f, -8 }, { "firetruck", 9.05f, 2.95f, 2.5f, 14500.f, 0.f, -4 }, { "coupe", 4.65f, 1.31f, 1.90f, 1420.f, 3.f, 14 } };   // colours < 0: always this one
static const int MODEL_N = sizeof(MODELS) / sizeof(MODELS[0]);
static const CarLooks::Shape SHAPES[] = {
#include "TrafficModels.inl"
};

static int CellOf(float x, float z) { return (int)std::floor(x / CELL) * 4096 + (int)std::floor(z / CELL); }
static float Flat(Vector3 const& a, Vector3 const& b) { return std::hypot(a.x - b.x, a.z - b.z); }

void Traffic::Load(std::string const& group)
{
    this->Clear(); m_lanes.clear(); m_grid.clear();
    try
    {
        if (!ResourceGroupManager::getSingleton().resourceExists(group, "rigit_traffic.bin")) return;
        DataStreamPtr f = ResourceGroupManager::getSingleton().openResource("rigit_traffic.bin", group);
        struct { char tag[4]; uint32 version, count; } head; if (f->read(&head, 12) != 12 || memcmp(head.tag, "RITR", 4) != 0 || head.version != 2 || head.count > 200000) { LOG("[RigIt|Traffic] unknown file"); return; }
        m_lanes.resize(head.count);
        for (Lane& l : m_lanes)
        {
            unsigned char a[4]; uint16 n[2]; int32 node; f->read(a, 4); f->read(n, 4); if (f->read(&node, 4) != 4) throw std::runtime_error("cut short");
            l.cls = a[0]; l.speed = a[1]; l.control = a[2]; l.zone = a[3]; l.node = node; l.p.resize(n[0]); l.next.resize(n[1]); l.length = 0.f;
            struct { int32 side[2]; float from[4]; unsigned char ends, stretches; uint16 none; } more; if (f->read(&more, 28) != 28) throw std::runtime_error("cut short"); for (int k = 0; k < 2; k++) l.side[k] = more.side[k] < (int)head.count ? more.side[k] : -1; for (int k = 0; k < 4; k++) l.from[k] = more.from[k]; l.ends = more.ends != 0; l.over.resize(more.stretches * 2);
            for (Vector3& p : l.p) { float q[3]; f->read(q, 12); p = Vector3(q[0], q[1], q[2]); }
            for (unsigned& k : l.next) { uint32 q; f->read(&q, 4); k = q; }
            if (!l.over.empty()) f->read(l.over.data(), l.over.size() * 4);
            for (size_t i = 1; i < l.p.size(); i++) l.length += (l.p[i] - l.p[i - 1]).length();
        }
        for (Lane& l : m_lanes) l.next.erase(std::remove_if(l.next.begin(), l.next.end(), [&](unsigned k) { return k >= m_lanes.size() || m_lanes[k].p.size() < 2; }), l.next.end());
        for (unsigned i = 0; i < m_lanes.size(); i++) if (m_lanes[i].p.size() > 1) for (unsigned k = 0; k + 1 < m_lanes[i].p.size(); k++) m_grid[CellOf(m_lanes[i].p[k].x, m_lanes[i].p[k].z)].push_back({ i, k });
        LOG("[RigIt|Traffic] " + TOSTRING(m_lanes.size()) + " lanes");
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|Traffic] ") + e.what()); m_lanes.clear(); m_grid.clear(); }
}

void Traffic::Clear()
{
    LooseItemManager& items = App::GetGameContext()->GetActorManager()->GetLooseItems();
    for (Car& c : m_cars) { this->Quiet(c); if (c.body && !c.body->isRemoved()) items.Remove(c.body->getId()); }
    m_trail.clear(); m_blaring.clear();
    m_cars.clear(); m_target = 0.f; m_count_t = 0.f; this->Hush();
}

/// 40 seconds round: see sheets5.py. The lamps are an animated texture; ask it which picture is up, so the drivers see what you see
static float s_test_clock = -1.f;                                      // tests in fast motion have their own clock
int Traffic::Light(int control) const
{
    if (s_test_clock >= 0.f) { const int k = ((int)(s_test_clock / 5.f) + (control == 2 ? 0 : 4)) % 8; return k < 3 ? 2 : k == 3 ? 1 : 0; }
    MaterialPtr m = MaterialManager::getSingleton().getByName(control == 2 ? "rigit_b_siga" : "rigit_b_sigb"); if (!m || m->getNumTechniques() == 0) return 2;
    Pass* p = m->getTechnique(0)->getPass(0); if (!p || p->getNumTextureUnitStates() == 0) return 2;
    const int k = ((int)p->getTextureUnitState(0)->getCurrentFrame() + (control == 2 ? 0 : 4)) % 8; return k < 3 ? 2 : k == 3 ? 1 : 0;
}

Traffic::Piece Traffic::MakePiece(std::vector<Vector3> const& p, float limit, float manner) const
{
    Piece q; q.p = p; q.lane = -1; q.control = 0; q.node = -1; q.turn = 0; q.limit = limit; q.s.assign(p.size(), 0.f); q.cap.assign(p.size(), limit);
    for (size_t i = 1; i < p.size(); i++) q.s[i] = q.s[i - 1] + (p[i] - p[i - 1]).length();
    q.length = q.s.back();
    for (size_t i = 1; i + 1 < p.size(); i++)                           // slower round bends
    {
        const Vector3 a = p[i] - p[i - 1], b = p[i + 1] - p[i]; const float turn = std::abs(std::remainder(std::atan2(b.z, b.x) - std::atan2(a.z, a.x), Math::TWO_PI)), len = 0.5f * (std::hypot(a.x, a.z) + std::hypot(b.x, b.z));
        if (turn > 0.01f && len > 0.1f) q.cap[i] = std::min(limit, std::max(3.2f, std::sqrt(2.3f * manner * len / turn)));
    }
    return q;
}

void Traffic::Extend(Car& c)
{
    while (true)
    {
        float ahead = -c.s; for (size_t i = c.at; i < c.way.size(); i++) ahead += c.way[i].length;
        if (ahead > SEE + 25.f || c.way.size() > 40) break;
        const Piece& last = c.way.back(); if (last.lane < 0) break;
        const Lane& from = m_lanes[last.lane]; if (last.lane == c.goal_lane && c.route.empty()) break;
        std::vector<unsigned> next = from.next; if (c.role) for (int side : from.side) if (side >= 0) next.insert(next.end(), m_lanes[side].next.begin(), m_lanes[side].next.end());   // a siren may turn from any lane
        if (next.empty()) break; if ((c.role || c.visit) && !c.route.empty()) { const unsigned k = c.route.front(); c.route.pop_front(); if (std::find(next.begin(), next.end(), k) != next.end()) next = { k }; else { c.route.clear(); if (c.visit) { c.visit = false; c.goal_lane = -1; } } }
        const Vector3 A = last.p.back(), da = (last.p.back() - last.p[last.p.size() - 2]).normalisedCopy();
        // straight on more often than not, big roads rather than small ones, and off the highway now and then
        std::vector<float> w; float sum = 0.f;
        for (unsigned k : next)
        {
            const Lane& to = m_lanes[k]; const float along = da.dotProduct((to.p[1] - to.p[0]).normalisedCopy());
            float x = 0.25f + 1.6f * std::max(0.f, along) * std::max(0.f, along); if (to.cls == 3 && from.cls != 3) x *= 0.3f; if (to.cls == 2 && from.cls == 3) x *= 3.f; if (to.cls == 3 && to.zone == 4) x *= 0.3f; if (to.cls == 4 && from.cls == 0) x *= 0.30f; if (to.cls == 4 && from.cls != 0 && from.cls != 4) x *= 0.8f; if (along < -0.5f && next.size() > 1) x *= 0.05f;
            w.push_back(x); sum += x;
        }
        float r = this->Rnd(0.f, sum); size_t pick = 0; while (pick + 1 < w.size() && r > w[pick]) { r -= w[pick]; pick++; }
        const unsigned k = next[pick]; const Lane& to = m_lanes[k]; const Vector3 B = to.p[0], db = (to.p[1] - to.p[0]).normalisedCopy(); const float gap = (B - A).length();
        const float side = da.x * db.z - da.z * db.x, straight = da.dotProduct(db);
        if (gap > 1.5f)
        {
            const float h = gap * (straight < -0.3f ? 0.62f : 0.39f); std::vector<Vector3> p; const int n = std::max(4, std::min(14, (int)(gap / 2.2f)));
            for (int i = 0; i <= n; i++) { const float t = (float)i / n, u = 1.f - t; p.push_back(A * (u * u * u) + (A + da * h) * (3.f * u * u * t) + (B - db * h) * (3.f * u * t * t) + B * (t * t * t)); }
            Piece q = this->MakePiece(p, std::min(from.speed, to.speed) * MPH * c.manner, c.manner); q.node = from.node; q.turn = straight > 0.8f ? 0 : side > 0.f ? 1 : -1; c.way.back().turn = q.turn; c.way.push_back(q);
        }
        Piece q = this->MakePiece(to.p, to.speed * MPH * c.manner, c.manner); q.lane = (int)k; q.control = to.control; q.node = to.node; c.way.push_back(q);
    }
    while (c.at > 1) { c.way.pop_front(); c.at--; }
}

Vector3 Traffic::Along(Car const& c, float ds) const
{
    int i = c.at; float s = c.s + ds;
    while (s < 0.f && i > 0) { i--; s += c.way[i].length; }
    while (s > c.way[i].length && i + 1 < (int)c.way.size()) { s -= c.way[i].length; i++; }
    const Piece& q = c.way[i];
    if (s <= 0.f) return q.p[0] + (q.p[0] - q.p[1]).normalisedCopy() * -s;
    if (s >= q.length) return q.p.back() + (q.p.back() - q.p[q.p.size() - 2]).normalisedCopy() * (s - q.length);
    const size_t k = std::upper_bound(q.s.begin(), q.s.end(), s) - q.s.begin(); const float f = (s - q.s[k - 1]) / std::max(1e-4f, q.s[k] - q.s[k - 1]); return q.p[k - 1] + (q.p[k] - q.p[k - 1]) * f;
}

float Traffic::Gap(Car const& c, int index, float shift, float reach, Obstacle const*& who) const
{
    float gap = 1e4f; const float front = c.len, over = std::max(3.f, c.v * std::abs(shift - c.shift) / 1.25f);
    for (Obstacle const& o : m_obstacles)
    {
        if (o.car == index) continue; if (c.ghost > 0.f && o.car >= 0 && m_cars[o.car].crashed < 0.f) continue; const Vector3 to = o.at - c.pos; const float far_ = std::hypot(to.x, to.z); if (far_ > reach + o.half_length + 6.f || std::abs(to.y) > 4.5f || to.dotProduct(c.dir) < -1.f) continue;
        Vector3 was = this->Along(c, front * 0.5f - 2.2f);
        for (float d = front * 0.5f; d < reach + front; d += 2.2f)
        {
            const Vector3 at = this->Along(c, d); Vector3 p = at; if (shift != 0.f || c.shift != 0.f) { const Vector3 u = (at - was).normalisedCopy(); const float k = c.shift + (shift - c.shift) * Math::Clamp((d - front) / over, 0.f, 1.f); p += Vector3(-u.z, 0.f, u.x) * k; } was = at;
            const Vector3 q = p - o.at; const float along = q.x * o.dir.x + q.z * o.dir.z, across = std::abs(q.x * o.dir.z - q.z * o.dir.x);
            if (std::abs(along) < o.half_length + 0.4f && across < o.half_width + c.wid + (c.wide ? 0.12f : 0.35f)) { const float g = d - front - 0.6f; if (g < gap) { gap = g; who = &o; } break; }
        }
    }
    return gap;
}

static const float LOOK_STEP = 2.f, LOOK_FAR = 30.f;

/// Where it goes in the next moments. Only near a junction: elsewhere everybody stays in his lane
void Traffic::LookAhead(Car& c) const
{
    c.look.clear(); c.committed = false; if (c.crashed >= 0.f || c.way.empty()) return;
    const Piece& w = c.way[c.at]; const bool tail = c.at > 0 && c.way[c.at - 1].lane < 0 && c.s < c.len + 1.f;
    c.committed = w.lane < 0 || tail || w.control == 0 || (w.node >= 0 && c.cleared_node == w.node) || (w.control >= 2 && w.control <= 3 && this->Light(w.control) == 2);
    if (!c.committed) return; bool near_ = w.lane < 0 || tail; float base = w.length - c.s; for (int i = c.at + 1; i < (int)c.way.size() && base < LOOK_FAR && !near_; base += c.way[i].length, i++) if (c.way[i].lane < 0) near_ = true;
    if (near_) for (float d = -c.len; d <= LOOK_FAR; d += LOOK_STEP) c.look.push_back(this->Along(c, d));
}

float Traffic::Cross(Car const& c, int index, float& lead) const
{
    float gap = 1e4f; if (c.look.empty()) return gap; const int n = (int)c.look.size();
    for (int k = 0; k < (int)m_cars.size(); k++)
    {
        Car const& o = m_cars[k]; if (k == index || o.look.empty() || o.pos.squaredDistance(c.pos) > 60.f * 60.f || std::abs(o.pos.y - c.pos.y) > 3.f) continue;
        const float need = c.wid + o.wid + 0.55f; int hi = -1, hj = -1;                // the first of my places that lies on its way
        for (int i = 0; i < n && hi < 0; i++) for (int j = 0; j < (int)o.look.size(); j++) if (Flat(c.look[i], o.look[j]) < need) { hi = i; hj = j; break; }
        if (hi < 0) continue;
        const float mine = hi * LOOK_STEP - 2.f * c.len, theirs = hj * LOOK_STEP - 2.f * o.len;       // from the front bumper to there
        const Vector3 dm = c.look[std::min(hi + 1, n - 1)] - c.look[std::max(0, std::min(hi, n - 2))]; const int m = (int)o.look.size(); const Vector3 dt_ = o.look[std::min(hj + 1, m - 1)] - o.look[std::max(0, std::min(hj, m - 2))]; const float same = dm.normalisedCopy().dotProduct(dt_.normalisedCopy());
        if (hi == 0 && same > 0.8f) continue;                                          // it comes along behind
        if (same > 0.8f && hj == 0) continue;                                          // it is in front: Gap() sees to that
        bool first;                                                                   // do I get there first?
        if (mine <= 0.f && theirs > 0.f) first = true; else if (theirs <= 0.f && mine > 0.f) first = false; else if (mine <= 0.f) first = index < k;
        else { const float a = mine / std::max(1.5f, c.v), b = theirs / std::max(1.5f, o.v); first = std::abs(a - b) < 0.15f ? index < k : a < b; }
        if (first) continue; const float g = std::max(0.f, mine - 1.f); if (g < gap) { gap = g; lead = same > 0.8f ? o.v * same : 0.f; }
    }
    return gap;
}

float Traffic::Pilot(Car& c, int index, float dt)
{
    const float COMFORT = 2.4f; float free = 40.f; const float v = c.v;
    // the road itself: limits and bends, as far ahead as it takes to slow down for them
    float base = -c.s; const float look = std::min(SEE, 14.f + v * v / (2.f * COMFORT) + v);
    for (int i = c.at; i < (int)c.way.size() && base < look; base += c.way[i].length, i++)
    {
        const Piece& q = c.way[i]; if (i > c.at) free = std::min(free, std::sqrt(q.limit * q.limit + 2.f * COMFORT * std::max(0.f, base))); else free = std::min(free, q.limit);
        for (size_t k = 0; k < q.s.size(); k++) { const float d = base + q.s[k]; if (d > -1.f && d < look && q.cap[k] < free) free = std::min(free, std::sqrt(q.cap[k] * q.cap[k] + 2.f * COMFORT * std::max(0.f, d - 1.f))); }
    }
    // who is in the way
    const float reach = std::min(70.f, 9.f + v * 2.6f + v * v / 6.f), front = c.len; Obstacle const* who = nullptr; float gap = this->Gap(c, index, c.shift_to, reach, who), lead = 0.f; const bool player = who && who->car == -2;
    if (who) lead = std::max(0.f, who->vel.dotProduct(this->Along(c, front + gap + 2.f) - this->Along(c, front + gap + 1.f)));
    // something stands there and stays there: go round it, on the left, when nobody comes the other way
    const Piece& on = c.way[c.at]; const bool fixed = who && who->vel.squaredLength() < 0.2f && (who->car < 0 || m_cars[who->car].crashed >= 0.f); if (fixed && c.shift_to == 0.f) gap = std::max(0.f, gap - 3.f);   // room to steer out
    // a siren: get over to the right and stop there, or on a highway slow down and leave him the lane. Out of a junction first
    // (on a divided road the left row goes left: there is a wall, so he comes through between the rows. And nobody changes his mind halfway)
    float siren_far; int aside_ = c.passing ? 0 : this->MakeWay(c, siren_far); bool halt_ = false;
    if (aside_ && on.lane >= 0 && m_lanes[on.lane].side[1] >= 0) { if (m_lanes[on.lane].cls == 2 && m_lanes[on.lane].speed >= 50) aside_ = 2; if (aside_ == 2) c.gave = true; else if (c.gave) aside_ = 2; } else c.gave = false;
    if (aside_)
    {
        Lane const* l = on.lane >= 0 ? &m_lanes[on.lane] : nullptr; const bool highway = l && (l->cls == 0 || l->cls == 4), outer = !l || l->side[1] < 0; c.yield = true; c.yield_t += dt;
        if (!l) free = std::min(free, 7.f);
        else if (aside_ == 2) { if (!c.changing) c.shift_to = -0.4f; free = std::min(free, highway ? std::max(9.f, on.limit * 0.6f) : 4.f); }
        else
        {
            if (highway && !outer && c.yield_t < 3.5f) { c.asked = 2.f; c.asked_in = 0.f; } else if (!c.changing) c.shift_to = highway ? (outer ? 2.6f : 1.2f) : !outer ? 1.2f : l->cls == 1 ? 2.2f : 1.5f;
            free = std::min(free, highway ? std::max(9.f, on.limit * 0.55f) : 4.5f); halt_ = !highway && siren_far < 70.f && std::abs(c.shift_to - c.shift) < 0.35f && c.s > front * 2.f + 11.f;      // not right behind a junction: he has to get out of it
        }
    }
    else if (c.yield) { c.yield = false; c.yield_t = 0.f; if (!c.changing) c.shift_to = 0.f; }
    // and the one with the siren: through the middle, past everybody who has pulled over, or round them on the other side when nobody comes
    const int mine = on.lane >= 0 ? on.lane : c.at + 1 < (int)c.way.size() && on.length - c.s < 10.f ? c.way[c.at + 1].lane : -1;
    if (c.role && c.lights >= 2 && c.order != 6 && !c.racing && mine >= 0 && !c.there && !c.changing && m_lanes[mine].cls != 0 && m_lanes[mine].cls != 4 && (m_lanes[mine].side[0] < 0 || c.wide || c.stood > 0.6f))
    {
        Obstacle const* w3 = nullptr; const float straight = this->Gap(c, index, 0.f, 60.f, w3); c.look_t -= dt;
        if (straight > 34.f && c.wide && !this->Alongside(c, index, 0.f)) { c.wide = false; c.shift_to = 0.f; }
        else if (c.look_t <= 0.f && (straight < 14.f + v * 1.6f || c.wide))
        {
            // where is the most room? A line that is a little better is not worth another swerve. in: the lane on the left is his, too
            // between: the alley that opens when one row goes left and the other right. split: a wall runs along the left
            Lane const& ml = m_lanes[mine]; const bool split = ml.cls == 2 && ml.speed >= 50; float next = 3.25f; const int beside = ml.side[0] >= 0 ? ml.side[0] : ml.side[1]; if (beside >= 0) { Vector3 way; float off = 0.f; this->OnLane(m_lanes[beside], c.pos, off, way); next = Math::Clamp(std::abs(off - c.shift), 3.f, 4.5f); }
            const float between = ml.side[0] >= 0 ? (1.1f - next) * 0.5f : ml.side[1] >= 0 ? (1.1f + next) * 0.5f : 0.f;
            c.look_t = 0.4f; const float in = ml.side[0] < 0 ? 0.f : -next, TRY[] = { 0.f, between, split ? in - 0.4f : in - 1.1f, split ? in : in - 1.6f, split ? in : in - 1.95f, split ? in : in - 3.4f, 0.9f }; float best = c.shift_to, room = this->Gap(c, index, c.shift_to, 60.f, w3) + 5.f; bool comes = false;
            for (Obstacle const& o : m_obstacles) { const Vector3 to = o.at - c.pos; const float ah = to.dotProduct(c.dir), v2 = -o.vel.dotProduct(c.dir); if (o.car != index && v2 > 1.f && ah > 0.f && ah < 60.f + v2 * 5.f && std::abs(to.x * c.dir.z - to.z * c.dir.x) < 9.f && std::abs(to.y) < 6.f) comes = true; }
            for (float t : TRY) { if ((t < in - 3.f && comes) || (std::abs(t - c.shift) > 0.4f && t > c.shift && this->Alongside(c, index, t))) continue; const float was = c.shift; if (c.stood > 1.5f && t != 0.f) c.shift = t; const float g = std::min(60.f, this->Gap(c, index, t, 60.f, w3)); c.shift = was; if (g > room && (t == 0.f || g > straight + 4.f)) { room = g + 1.f; best = t; } }
            if (best < in - 3.f && comes) best = split ? in : in - 1.6f; c.shift_to = best; c.wide = best != 0.f;
        }
        if (c.wide) free = std::min(free, 15.f);
        else if (who && who->car >= 0 && who->vel.squaredLength() < 9.f) gap = std::max(0.05f, gap - 4.5f);      // not up to the bumper: room to steer out
        if (std::abs(c.shift_to - c.shift) > 0.7f) { float g3 = this->Gap(c, index, c.shift, 30.f, w3); if (g3 < 4.f && g3 < gap) { gap = g3; lead = w3 ? std::max(0.f, w3->vel.dotProduct(c.dir)) : 0.f; } }
    }
    else if (c.wide && !this->Alongside(c, index, 0.f)) { c.wide = false; if (!c.changing) c.shift_to = 0.f; }
    if (c.role && c.goal_lane >= 0) { float d = -c.s; for (int i = c.at; i < (int)c.way.size(); i++) { if (c.way[i].lane == c.goal_lane) { d += c.goal_s; if (d < 90.f && d - front < gap) { gap = std::max(0.05f, d); lead = 0.f; if (d < 24.f) c.shift_to = 2.3f; } if (d < 3.5f && v < 0.5f) c.there = true; break; } d += c.way[i].length; } if (c.there) { free = 0.1f; gap = 0.1f; } }
    if (c.visit) { float d = -c.s; for (int i = c.at; i < (int)c.way.size(); i++) { if (c.way[i].lane == c.goal_lane) { d += c.goal_s; free = std::min(free, std::sqrt(10.f + 3.4f * std::max(0.f, d - 1.f))); c.want = 0; break; } d += c.way[i].length; } }     // slower and slower towards the driveway
    if (c.passing || c.yield || c.there || c.wide) {}
    else if (c.shift_to == 0.f && fixed && v < 0.4f && gap < 9.f && c.stood > (player ? 9.f : 4.f) && (on.lane < 0 || on.control < 2 || on.length - c.s > 30.f || c.stood > 45.f))
    {
        Obstacle const* w2 = nullptr; const float need = -(who->half_width + c.wid + 0.75f) - (0.f); const float side = std::max(-4.2f, std::min(-3.f, need));
        bool comes = false; for (Obstacle const& o : m_obstacles) { const Vector3 to = o.at - c.pos; const float ah = to.dotProduct(c.dir), v2 = -o.vel.dotProduct(c.dir); if (v2 > 2.f && ah > 0.f && ah < 45.f + v2 * 5.f && std::abs(to.x * c.dir.z - to.z * c.dir.x) < 9.f && std::abs(to.y) < 6.f) comes = true; }      // not into someone's arms
        if (!comes && this->Gap(c, index, side, 42.f, w2) > 38.f) c.shift_to = side; else if (c.stood > 25.f && this->Gap(c, index, 3.f, 25.f, w2) > 20.f) c.shift_to = 3.f;
    }
    else if (c.shift_to != 0.f) { Obstacle const* w2 = nullptr; free = std::min(free, 5.5f); if (this->Gap(c, index, 0.f, 13.f, w2) > 12.f && v > 0.5f) c.shift_to = 0.f; }
    // sideways: gently out of the lane and gently into the next
    const float aside = std::abs(c.shift_to - c.shift), fastest = c.changing || c.passing ? 1.35f : 1.8f; c.slide = aside < 0.005f ? 0.f : std::min(std::min(c.slide + 1.5f * dt, fastest), std::min(v * 0.75f + (c.yield || c.wide ? 0.30f : 0.f), std::sqrt(2.2f * aside) + 0.06f)); const float slide = c.slide * dt; c.shift += Math::Clamp(c.shift_to - c.shift, -slide, slide); if (c.changing && aside < 0.12f) c.changing = false; c.shift_r += (c.shift - c.shift_r) * std::min(1.f, v * dt / (c.len * 1.1f));
    { float l2 = 0.f; const float g2 = this->Cross(c, index, l2); if (g2 < gap) { gap = g2; lead = l2; } }
    // the end of this lane: signs and lights
    const Piece& here = c.way[c.at];
    if (!c.role && here.lane >= 0 && c.cleared_node != here.node)            // nobody drives out in front of a siren, green light or not
    {
        const float d = here.length - c.s - front; if (d < 70.f && d > v * v / 9.f - 1.f && this->SirenAt(here.p.back(), c)) { if (std::max(0.f, d - 0.3f) < gap) { gap = std::max(0.f, d - 0.3f); lead = 0.f; } }
    }
    if (halt_ && gap > 0.6f + v * 1.1f) { gap = 0.6f + v * 1.1f; lead = 0.f; }
    if (here.lane >= 0 && here.control > 0 && c.cleared_node != here.node)
    {
        const float d = here.length - c.s - front; bool stop = false;
        if (d < 60.f)
        {
            const Vector3 end = here.p.back(); const Vector3 ed = (here.p.back() - here.p[here.p.size() - 2]).normalisedCopy(); bool busy = false, crossing = false;
            for (int k = 0; k < (int)m_cars.size(); k++)
            {
                if (k == index || m_cars[k].crashed >= 0.f || m_cars[k].way.empty()) continue; Car const& o = m_cars[k]; Piece const& w = o.way[o.at]; if (std::abs(o.pos.y - end.y) > 5.f) continue;
                if (w.lane < 0 && w.node == here.node && Flat(o.pos, end) < 45.f) { if (o.dir.dotProduct(ed) < 0.93f || o.v < 1.f) busy = true; }                                       // someone is on the crossing
                else if (w.lane >= 0 && w.node == here.node)
                {
                    if (o.cleared_node == here.node && o.dir.dotProduct(ed) < 0.93f) { busy = true; continue; }                                                             // and someone else is just setting off
                    const float od = w.length - o.s - o.len, t = od / std::max(1.5f, o.v); const float facing = o.dir.dotProduct(ed); const bool runs = w.control == 0 || (w.control >= 2 && w.control <= 3 && this->Light(w.control) == 2);
                    if (runs && t < 4.2f && (here.control == 1 || here.control == 4 || (here.turn < 0 && facing < -0.7f && w.turn >= 0))) crossing = true;                      // they have the right of way
                    if (here.control == 1 && w.control == 1 && od < 4.f && o.wait > c.wait + 0.05f) crossing = true;                                                         // first come, first served
                }
            }
            if (here.control == 1) stop = c.wait < 1.1f || (busy && c.stood < 9.f) || (crossing && c.stood < 8.f);
            else if (here.control == 4) stop = crossing && c.stood < 9.f;
            else { const int l = this->Light(here.control); stop = l == 0 || (l == 1 && d > v * v / (2.f * 3.4f)) || (here.turn < 0 && crossing) || (busy && d < 3.f && c.stood < 6.f); }
            if (c.role && (c.lights >= 2 || c.racing)) { if (stop && d < 30.f) free = std::min(free, 9.f); stop = false; }           // carefully, but over it
            if (d < 2.6f && v < 0.4f) c.wait += dt;
        }
        if (stop) { if (d - 0.3f < gap) { gap = std::max(0.f, d - 0.3f); lead = 0.f; } }
        else if (d < 1.5f) { c.cleared_node = here.node; c.wait = 0.f; }
    }
    if (here.lane < 0) c.cleared_node = -1;

    free = std::max(1.5f, free); const float A = 1.9f, B = 2.6f, closing = v - lead, want = 1.6f + std::max(0.f, v * 1.05f + v * closing / (2.f * std::sqrt(A * B)));
    float a = A * (1.f - std::pow(v / free, 4.f)); if (v > free) a = std::max(-3.5f, (free - v) * 1.4f);
    if (gap < 1e3f) a = std::min(a, A * (1.f - std::pow(v / free, 4.f) - (want / std::max(0.25f, gap)) * (want / std::max(0.25f, gap))));
    if (gap < 0.4f) a = -8.f;
    a = std::min(a, this->Lanes(c, index, dt, free, gap, lead, who)); if (c.passing) a = this->Overtake(c, index, dt, free, gap, lead, who); else a = std::min(a, this->Overtake(c, index, dt, free, gap, lead, who));
    this->Tempers(c, index, dt, gap, who); if (c.test_brake > 0.f) { c.test_brake -= dt; a = std::min(a, v > 5.f ? -5.5f : -1.f); }
    if (v < 0.25f) c.stood += dt; else if (v > 2.f) c.stood = 0.f;
    static const bool why = std::getenv("RIGIT_TRAFFIC_WHY") != nullptr;
    if (why && c.role && c.lights >= 2)
    {
        static std::map<int, float> told; float& t = told[index]; t -= dt;
        if (t <= 0.f)
        {
            t = v < 4.f ? 2.f : 4.f; std::string who_ = who ? TOSTRING(who->car) + " v " + TOSTRING(who->vel.length()) : std::string("-"); for (int k = 0; k < (int)m_cars.size(); k++) { Car const& o = m_cars[k]; const Vector3 to = o.pos - c.pos; const float ah = to.dotProduct(c.dir), ri = to.x * -c.dir.z + to.z * c.dir.x; if (k == index || ah < -8.f || ah > 45.f || std::abs(ri) > 12.f) continue; who_ += " | #" + TOSTRING(k) + " " + TOSTRING(std::round(ah)) + "/" + TOSTRING(std::round(ri * 10.f) / 10.f) + " v" + TOSTRING(std::round(o.v * 10.f) / 10.f) + " sh" + TOSTRING(std::round(o.shift * 10.f) / 10.f) + ">" + TOSTRING(o.shift_to) + (o.yield ? "y" : "") + (o.dir.dotProduct(c.dir) < 0.5f ? "x" : ""); }
            LOG("[RigIt|Traffic] siren " + TOSTRING(index) + " v " + TOSTRING(v) + " gap " + TOSTRING(gap) + " free " + TOSTRING(free) + " shift " + TOSTRING(c.shift) + ">" + TOSTRING(c.shift_to) + (c.wide ? " wide" : "") + " lane " + TOSTRING(here.lane) + " ends in " + TOSTRING(here.length - c.s) + " who " + who_);
        }
    }
    if (why && c.stood > 6.f && c.stood - dt <= 6.f + 8.f * std::floor((c.stood - 6.f) / 8.f) && !(here.control >= 2 && here.control <= 3)) LOG("[RigIt|Traffic] why: " + TOSTRING(index) + " stood " + TOSTRING(c.stood) + " at " + TOSTRING(c.pos) + " lane " + TOSTRING(here.lane) + " cls " + TOSTRING(here.lane >= 0 ? (int)m_lanes[here.lane].cls : -1) + " control " + TOSTRING(here.control) + " s " + TOSTRING(c.s) + "/" + TOSTRING(here.length) + " pieces left " + TOSTRING((int)c.way.size() - c.at - 1) + " gap " + TOSTRING(gap) + " free " + TOSTRING(free) + " who " + (who ? TOSTRING(who->car) + " at " + TOSTRING(who->at) : std::string("-")));
    // stuck behind each other for good: one of them squeezes past
    const bool open_ = here.lane < 0 || (here.control == 0 && who && !fixed); // no sign, no light, only another driver: nobody waits here for long
    if (c.stood > (open_ ? 3.f + (index % 5) * 1.1f : 80.f + (index % 7) * 5.f) && !player && !(here.control >= 2 && here.control <= 3 && this->Light(here.control) != 2)) { if (!c.seen || c.stood > (open_ ? 12.f + (index % 5) * 2.f : 200.f)) { c.ghost = 5.f; c.stood = 0.f; } }
    c.ghost = std::max(0.f, c.ghost - dt); return Math::Clamp(a, -8.f, A);
}

void Traffic::Place(Car& c, float dt)
{
    // it stands on its axles: the rear follows the front round corners
    const float half = c.len * 0.60f; Vector3 f = this->Along(c, half), r = this->Along(c, -half); if (c.shift != 0.f || c.shift_r != 0.f) { const Vector3 u = (f - r).normalisedCopy(), n(-u.z, 0.f, u.x); f += n * c.shift; r += n * c.shift_r; } Vector3 d = f - r; if (d.squaredLength() < 0.01f) return; d.normalise();
    const Vector3 side = d.crossProduct(Vector3::UNIT_Y).normalisedCopy(), up = side.crossProduct(d); Quaternion q(d, up, side); if (c.askew != 0.f) { q = Quaternion(Radian(c.askew), Vector3::UNIT_Y) * q; c.askew *= std::exp(-c.v * dt / 2.6f); if (std::abs(c.askew) < 0.004f) c.askew = 0.f; } const Vector3 at = (f + r) * 0.5f + up * c.body->getHalfSize().y;
    const Vector3 before = c.dir; c.dir = d; c.pos = (f + r) * 0.5f; const float yaw = dt > 1e-4f ? std::remainder(std::atan2(before.z, before.x) - std::atan2(d.z, d.x), Math::TWO_PI) / dt : 0.f;
    c.body->Drive(at, q, d * c.v, Math::Clamp(yaw, -2.f, 2.f)); this->Ride(c, dt, Math::Clamp(yaw, -1.5f, 1.5f), (at - m_eye).length());
}

/// The body hangs on its springs over the road: it dives under the brakes, leans out of a bend, floats over a crest and shivers on rough asphalt
void Traffic::Ride(Car& c, float dt, float yaw, float distance)
{
    CarLooks* looks = c.body->GetCar(); if (!looks) return; CarLooks::Pose& p = c.pose; const CarLooks::Shape& sh = SHAPES[c.shape];
    if (dt < 1e-4f || distance > 170.f) { if (distance > 170.f && (p.heave != 0.f || p.pitch != 0.f || p.stop)) { p = CarLooks::Pose(); c.heave_v = c.pitch_v = c.roll_v = 0.f; looks->Show(p, distance); } c.climb = c.dir.y * c.v; c.slope = std::asin(Math::Clamp(c.dir.y, -1.f, 1.f)); c.tip = 0.f; return; }
    static const Piece nowhere = [] { Piece q; q.lane = q.node = -1; q.control = q.turn = 0; q.length = q.limit = 0.f; return q; }(); c.went += c.v * dt; const Piece& w = c.at < (int)c.way.size() ? c.way[c.at] : nowhere; const int cls = w.lane >= 0 ? m_lanes[w.lane].cls : 3; const float rough = cls == 0 ? .0034f : cls == 4 ? .0045f : cls == 3 ? .0100f : .0065f;
    auto bump = [&](float s, float k) { return rough * (std::sin(.83f * s + k) + .75f * std::sin(2.31f * s + 1.7f * k) + .45f * std::sin(5.3f * s + 2.9f * k)); };
    const float seed = (float)c.body->getId(); for (int k = 0; k < 4; k++) p.hop[k] = bump(c.went + (k < 2 ? sh.front : sh.rear), seed + 3.1f * (k & 1));
    // what the road does under it: the springs feel how that changes
    const float climb = c.dir.y * c.v, slope = std::asin(Math::Clamp(c.dir.y, -1.f, 1.f)), lift = Math::Clamp((climb - c.climb) / dt, -9.f, 9.f), tip = Math::Clamp((slope - c.slope) / dt, -1.f, 1.f), nod = Math::Clamp((tip - c.tip) / dt, -5.f, 5.f);
    c.climb = climb; c.slope = slope; c.tip = tip; const bool big = MODELS[c.shape].kg > 5000.f; const float W = big ? 7.2f : 9.4f, K = W * W, D = 2.f * .30f * W, soft = big ? 1.35f : 1.f;
    const float mid = .25f * (p.hop[0] + p.hop[1] + p.hop[2] + p.hop[3]), up = (p.hop[0] + p.hop[1] - p.hop[2] - p.hop[3]) * .5f / (sh.front - sh.rear), over = (p.hop[0] + p.hop[2] - p.hop[1] - p.hop[3]) * .25f / sh.track;
    const float gas = Math::Clamp(c.brake, -8.f, 4.f) * .0074f * soft, bend = Math::Clamp(c.v * yaw, -6.f, 6.f) * .0125f * soft; const int n = Math::Clamp((int)std::ceil(dt / .01f), 1, 12); const float h = std::min(dt, .12f) / n;
    for (int i = 0; i < n; i++)
    {
        c.heave_v += (K * (mid - p.heave) - D * c.heave_v - lift) * h; p.heave = Math::Clamp(p.heave + c.heave_v * h, -.09f, .09f);
        c.pitch_v += (K * (up + gas - p.pitch) - D * c.pitch_v - nod) * h; p.pitch = Math::Clamp(p.pitch + c.pitch_v * h, -.075f, .075f);
        c.roll_v += (K * (over + bend - p.roll) - D * c.roll_v) * h; p.roll = Math::Clamp(p.roll + c.roll_v * h, -.09f, .09f);
    }
    p.spin = std::fmod(p.spin + c.v * dt / sh.r_front, Math::TWO_PI); const float turn = c.v > .4f ? Math::Clamp(std::atan2((sh.front - sh.rear) * yaw, std::max(c.v, 1.5f)), -.6f, .6f) : p.steer; p.steer += (turn - p.steer) * (1.f - std::exp(-dt * 7.f));
    // foot on the brake, or standing with it there; and the turn signal, from well before the corner until it is round it
    if (c.brake < -.8f || c.v < .25f) c.stop_t = .25f; else c.stop_t -= dt; p.stop = c.stop_t > 0.f;
    int side = 0; if (w.lane < 0) side = w.turn; else if (c.at + 1 < (int)c.way.size() && w.length - c.s < 45.f) side = c.way[c.at + 1].turn; if (side == 0 && std::abs(c.shift_to - c.shift) > .5f) side = c.shift_to > c.shift ? 1 : -1; if (side == 0 && c.want) side = c.want; if (c.net >= 0) side = c.want; if (c.visit && (c.order == 8 ? !c.there : side == 0 && w.lane == c.goal_lane && c.goal_s - c.s < 50.f)) side = 1;
    const float blink = std::fmod(std::chrono::duration<float>(std::chrono::steady_clock::now().time_since_epoch() % std::chrono::hours(1)).count() * 1.4f + seed * .37f, 1.f); c.side_shown = side; p.signal = blink < .5f ? side : 0;
    p.bar = c.lights > 0 ? 1 + (int)std::fmod(std::chrono::duration<float>(std::chrono::steady_clock::now().time_since_epoch() % std::chrono::hours(1)).count() * 5.2f + seed, 4.f) : 0;
    looks->Show(p, distance);
}

int Traffic::ModelOf(std::string const& name) { for (int k = 0; k < MODEL_N; k++) if (name == MODELS[k].name) return k; return -1; }
const char* Traffic::NameOf(int model) { return MODELS[model].name; }
bool Traffic::Common(int model) { return MODELS[model].colours == 14 && MODELS[model].kg < 2500.f; }

void Traffic::Dress(Car& c, int model, Vector3 const& at, int colour)
{
    const Model& m = MODELS[model]; c.len = m.l * 0.5f; c.wid = m.w * 0.5f; c.shape = model; c.body = App::GetGameContext()->GetActorManager()->GetLooseItems().Spawn(std::string("car_") + m.name, at, 0.f); if (!c.body) return;
    const int col = colour >= 0 ? colour : m.colours < 0 ? (m.colours == -1 ? 1 : m.colours == -8 ? 0 : -m.colours) : std::string(m.name) == "bus" ? 10 : std::uniform_int_distribution<int>(0, m.colours - 1)(m_rng); c.col = col; const std::string paint = "rigit_car_paint_" + TOSTRING(col);
    c.body->setMaterial(0, paint, PACK_GROUP); c.body->setViewDistance(m.colours < 0 ? 700.f : 420.f); if (CarLooks* looks = c.body->MakeCar(SHAPES[model])) looks->Paint(paint, PACK_GROUP);
}

void Traffic::Adopt(LooseItemPtr const& body, std::string const& model, int colour)
{
    const int k = ModelOf(model); if (k < 0 || !body) return; Car c; this->Character_(c, 0.f); const Model& m = MODELS[k]; c.body = body; c.shape = k; c.len = m.l * .5f; c.wid = m.w * .5f; c.col = colour; c.crashed = 0.f; c.knock = 99.f; c.pos = body->getPosition(); c.dir = body->getRotation() * Vector3::UNIT_X; m_cars.push_back(c);
}

/// A car of this model on that lane, s metres from its start
bool Traffic::Put(unsigned lane, float s, int model)
{
    const Lane& l = m_lanes[lane]; unsigned seg = 0; float left = s; while (seg + 2 < l.p.size() && left > (l.p[seg + 1] - l.p[seg]).length()) { left -= (l.p[seg + 1] - l.p[seg]).length(); seg++; }
    const Vector3 p = l.p[seg] + (l.p[seg + 1] - l.p[seg]).normalisedCopy() * left;
    Car c; this->Character_(c, l.zone);
    std::vector<Vector3> lead = { l.p[0] - (l.p[1] - l.p[0]).normalisedCopy() * 12.f, l.p[0] }; c.way.push_back(this->MakePiece(lead, l.speed * MPH, 1.f));
    Piece q = this->MakePiece(l.p, l.speed * MPH * c.manner, c.manner); q.lane = (int)lane; q.control = l.control; q.node = l.node; c.way.push_back(q); c.at = 1; c.s = s; c.v = std::min(q.limit * 0.8f, std::sqrt(2.f * 2.f * std::max(0.f, l.length - s - 6.f)));
    this->Dress(c, model, p); if (!c.body) return false;
    this->Extend(c); c.dir = (l.p[seg + 1] - l.p[seg]).normalisedCopy(); this->Place(c, 0.f); m_cars.push_back(c); return true;
}

float Traffic::NearestLane(Vector3 const& at, Vector3& p, Vector3& dir, unsigned& lane, float& s) const
{
    float best = 1e9f; const int cx = (int)std::floor(at.x / CELL), cz = (int)std::floor(at.z / CELL);
    for (int r = 0; r < 40; r++)
    {
        if (best < (r - 1) * CELL) break; // nothing nearer can come
        for (int x = cx - r; x <= cx + r; x++) for (int z = cz - r; z <= cz + r; z++)
        {
            if (std::max(std::abs(x - cx), std::abs(z - cz)) != r) continue; auto cell = m_grid.find(x * 4096 + z); if (cell == m_grid.end()) continue;
            for (auto const& e : cell->second)
            {
                Lane const& l = m_lanes[e.first]; const Vector3 a = l.p[e.second], b = l.p[e.second + 1] - a; const float n = b.x * b.x + b.z * b.z; if (n < 0.01f || l.cls == 4) continue; // not on a ramp
                const float t = Math::Clamp(((at.x - a.x) * b.x + (at.z - a.z) * b.z) / n, 0.f, 1.f); const Vector3 q = a + b * t; const float d = Flat(q, at) + std::abs(q.y - at.y) * 0.25f;
                if (d < best) { best = d; p = q; dir = b.normalisedCopy(); lane = e.first; s = b.length() * t; for (unsigned k = 0; k < e.second; k++) s += (l.p[k + 1] - l.p[k]).length(); }
            }
        }
    }
    return best < 1e8f ? best : -1.f;
}

std::vector<Vector3> Traffic::LanesNear(Vector3 const& at, float r) const
{
    std::vector<Vector3> o; for (Lane const& l : m_lanes) for (size_t i = 0; i + 1 < l.p.size(); i++) if (Flat(l.p[i], at) < r || Flat(l.p[i + 1], at) < r) { o.push_back(l.p[i]); o.push_back(l.p[i + 1]); } return o;
}

bool Traffic::Send(std::string const& model, Vector3 const& at)
{
    Vector3 p, dir; unsigned lane; float s; if (this->NearestLane(at, p, dir, lane, s) < 0.f) return false; for (int k = 0; k < MODEL_N; k++) if (model == MODELS[k].name) return this->Put(lane, std::max(1.f, s), k); return false;
}

bool Traffic::Spawn(Vector3 const& around, Vector3 const& eye, Vector3 const& look)
{
    for (int tries = 0; tries < 6; tries++)
    {
        if (m_near.empty()) return false; const float a = this->Rnd(0.f, m_near.back().first);      // by the metre, busy roads first
        const auto pick = std::lower_bound(m_near.begin(), m_near.end(), a, [](std::pair<float, std::pair<unsigned, unsigned>> const& q, float x) { return q.first < x; })->second; const Lane& l = m_lanes[pick.first]; if (l.length < 14.f || l.ends) continue;
        const Vector3 p = l.p[pick.second]; const float d = Flat(p, eye); if (d < 125.f || d > 400.f) continue;
        const Vector3 to = p - eye; if (d < 240.f && to.normalisedCopy().dotProduct(look) > 0.35f) continue;      // not out of thin air
        bool free = true; for (Vector3 const& f : App::GetCoop()->Friends()) if (Flat(p, f) < 130.f) free = false; for (Obstacle const& o : m_obstacles) if (o.at.squaredDistance(p) < 17.f * 17.f) { free = false; break; } if (!free) continue;
        float sum = 0.f; for (Model const& m : MODELS) sum += m.share; float x = this->Rnd(0.f, sum); int k = 0; while (k + 1 < MODEL_N && x > MODELS[k].share) { x -= MODELS[k].share; k++; } if (k == 7 && (l.cls == 3 || l.zone > 3)) k = 0; float s = 0.f; for (unsigned i = 1; i <= pick.second; i++) s += (l.p[i] - l.p[i - 1]).length(); if (l.length - s < 8.f || s < 1.f) continue;
        return this->Put(pick.first, s, k);
    }
    return false;
}

struct Traffic::Voice { SoundScriptInstancePtr sound; bool on = false; };

void Traffic::Sounds(Vector3 const& ear, float dt)
{
    if (!App::GetSoundScriptManager() || App::GetSoundScriptManager()->isDisabled()) return;
    if (m_voices.empty()) { for (int i = 0; i < 4; i++) m_voices.push_back(std::make_shared<Voice>()); for (auto& v : m_voices) v->sound = App::GetSoundScriptManager()->createInstance("rigit/traffic", SoundScriptInstance::ACTOR_ID_TERRAIN_OBJECT); }
    std::vector<std::pair<float, int>> near_; for (int i = 0; i < (int)m_cars.size(); i++) { const float d = m_cars[i].pos.squaredDistance(ear); if (m_cars[i].crashed < 0.f && d < 80.f * 80.f) near_.push_back({ d, i }); } std::sort(near_.begin(), near_.end());
    for (size_t k = 0; k < m_voices.size(); k++)
    {
        Voice& v = *m_voices[k]; if (!v.sound) continue; if (k >= near_.size()) { if (v.on) { v.sound->stop(); v.on = false; } continue; }
        Car& c = m_cars[near_[k].second]; v.sound->setPosition(c.pos + Vector3(0.f, 0.5f, 0.f)); v.sound->setPitch(38.f + 2.1f * c.v); v.sound->setGain(std::min(0.55f, 0.07f + c.v * 0.028f)); if (!v.on) { v.sound->start(); v.on = true; }
    }
    (void)dt;
}

void Traffic::Hush() { for (auto& v : m_voices) if (v->sound) v->sound->stop(); m_voices.clear(); }

bool Traffic::IsComing(Vector3 const& at, float seconds) const
{
    for (Obstacle const& o : m_obstacles)
    {
        const float v = o.vel.length(); if (v < 0.8f) continue; const Vector3 d = at - o.at; if (std::abs(d.y) > 4.f) continue; const Vector3 n = o.vel / v; const float along = d.x * n.x + d.z * n.z, across = std::abs(d.x * n.z - d.z * n.x);
        if (along > -3.f && along < 3.f + v * seconds && across < 5.5f) return true;
    }
    return false;
}

// ---- co-op

#pragma pack(push, 1)
struct WireCar { uint16_t id; uint8_t model, col, lights; int8_t brake, signal; float x, y, z; int16_t q[4], v; };
#pragma pack(pop)
std::string Traffic::Pack(std::vector<Vector3> const& friends)
{
    std::string o; for (Car& c : m_cars)
    {
        if (c.net >= 0 || c.gone || !c.body || c.body->isRemoved()) continue; bool near_ = false; for (Vector3 const& f : friends) near_ = near_ || Flat(c.pos, f) < 440.f; if (!near_) continue;
        const Quaternion q = c.body->getRotation(); const Vector3 p = c.body->getPosition(); const bool wreck = c.crashed >= 0.f; WireCar w = { (uint16_t)c.body->getId(), (uint8_t)c.shape, (uint8_t)c.col, (uint8_t)(c.lights | (wreck ? 128 : 0)), (int8_t)Math::Clamp(c.brake * 10.f, -120.f, 120.f), (int8_t)c.side_shown, p.x, p.y, p.z, {}, (int16_t)Math::Clamp((wreck ? 0.f : c.v) * 100.f, -30000.f, 30000.f) };
        const float r[4] = { q.w, q.x, q.y, q.z }; for (int k = 0; k < 4; k++) w.q[k] = (int16_t)Math::Clamp(r[k] * 32000.f, -32000.f, 32000.f); o.append((const char*)&w, sizeof w);
    }
    return o;
}
void Traffic::Unpack(int from, std::string const& data)
{
    if (!m_defined || data.size() % sizeof(WireCar) != 0 || data.size() > 300 * sizeof(WireCar)) return; std::set<int> now;
    for (size_t at = 0; at < data.size(); at += sizeof(WireCar))
    {
        WireCar w; std::memcpy(&w, &data[at], sizeof w); if (w.model >= MODEL_N || w.col > 20 || !std::isfinite(w.x) || !std::isfinite(w.y) || !std::isfinite(w.z)) continue; const int net = from * 65536 + w.id; now.insert(net); const Vector3 p(w.x, w.y, w.z); Quaternion q(w.q[0] / 32000.f, w.q[1] / 32000.f, w.q[2] / 32000.f, w.q[3] / 32000.f); if (q.Norm() < .5f) continue; q.normalise();
        Car* c = nullptr; for (Car& k : m_cars) if (k.net == net) c = &k; if (c && c->shape != w.model) { c->net_age = 99.f; c = nullptr; }
        if (!c) { Car k; k.net = net; k.roam = true; k.order = -1; this->Dress(k, w.model, p, w.col); if (!k.body) return; k.body->carryTo(p, q); k.pos = p - q * Vector3::UNIT_Y * k.body->getHalfSize().y; k.dir = q * Vector3::UNIT_X; m_cars.push_back(k); c = &m_cars.back(); }
        c->net_pos = p; c->net_q = q; c->net_age = 0.f; c->v = w.v * .01f; c->brake = w.brake * .1f; c->want = w.signal; const std::string lamps = std::string("rigit_car_") + MODELS[w.model].name + "_red.mesh"; c->lights = (w.lights & 127) && ResourceGroupManager::getSingleton().resourceExists(PACK_GROUP, lamps) ? std::min(w.lights & 127, 3) : 0; c->net_wreck = (w.lights & 128) != 0;
    }
    for (Car& c : m_cars) if (c.net >= 0 && c.net / 65536 == from && !now.count(c.net)) c.net_age = 99.f;
}
std::string Traffic::Report() const { std::string o; int own = 0, net = 0; for (Car const& c : m_cars) { (c.net >= 0 ? net : own)++; if (c.body && o.size() < 700 && Flat(c.pos, m_eye) < 200.f) o += "\n   " + TOSTRING(c.net >= 0 ? c.net % 65536 : (int)c.body->getId()) + (c.net >= 0 ? " from " + TOSTRING(c.net / 65536) : std::string(" own")) + " " + MODELS[c.shape].name + " " + TOSTRING((int)c.pos.x) + " " + TOSTRING((int)c.pos.z) + (c.crashed >= 0.f || c.net_wreck ? " wreck" : ""); } return "own " + TOSTRING(own) + " theirs " + TOSTRING(net) + " signals " + TOSTRING(const_cast<Traffic*>(this)->LightPhase()) + o; }
void Traffic::Forget(int from) { for (Car& c : m_cars) if (c.net >= 0 && (from < 0 || c.net / 65536 == from)) c.net_age = 99.f; }
void Traffic::Shown(Car& c, float dt)
{
    c.net_age += dt; if (!c.body || c.body->isRemoved()) return;
    if (!c.body->isDriven() && c.loose_t < .7f && c.crashed >= 0.f) { c.loose_t += dt; c.pos = c.body->getPosition(); return; }         // you ran into it: it flies the way it looks here, until its owner has had his say
    if (!c.body->isDriven() && c.crashed < 0.f && c.loose_t == 0.f && c.went > 0.f) { c.crashed = 0.f; return; }
    const Vector3 dir = c.net_q * Vector3::UNIT_X, want = c.net_pos + dir * (c.net_wreck ? 0.f : c.v * std::min(c.net_age, .4f)); const Vector3 at = c.body->getPosition(); const float k = 1.f - std::exp(-dt * 9.f); Vector3 p = at + dir * (c.net_wreck ? 0.f : c.v * dt); const bool far_ = p.squaredDistance(want) > 64.f; float theirs = 0.f;
    const float room = c.net_wreck ? -1.f : this->Room(at, dir, c.len, c.wid, theirs), goes = room < 0.f ? 0.f : (want - at).dotProduct(dir);       // somebody's vehicle is in front of it, and it would be drawn inside or beyond
    const bool held = room >= 0.f && goes > room - 1.2f && goes < 45.f; if (held) { const float v = std::min(c.v, std::max(theirs, 1.4f * std::max(0.f, room - 1.2f))); c.held = std::min(c.held < 0.f ? c.v : c.held + 3.f * dt, v); p = at + dir * std::min(c.held * dt, std::max(0.f, room - 0.4f)); Vector3 rest = want - p; rest -= dir * rest.dotProduct(dir); p += rest * k; }
    else { c.held = -1.f; p = far_ ? want : p + (want - p) * k; }
    const Quaternion q = Quaternion::Slerp(k, c.body->getRotation(), c.net_q, true); const Vector3 d = q * Vector3::UNIT_X; const float yaw = dt > 1e-4f ? std::remainder(std::atan2(c.dir.z, c.dir.x) - std::atan2(d.z, d.x), Math::TWO_PI) / dt : 0.f; c.dir = d; c.pos = p - q * Vector3::UNIT_Y * c.body->getHalfSize().y; c.crashed = -1.f; c.loose_t = 0.f;
    const float told = c.v; if (held) c.v = c.held; c.body->Drive(p, q, d * c.v, Math::Clamp(yaw, -2.f, 2.f)); if (c.net_wreck) { c.went += dt; if (CarLooks* l = c.body->GetCar()) l->Rest(); } else this->Ride(c, dt, Math::Clamp(yaw, -1.5f, 1.5f), (p - m_eye).length()); c.v = told;
}
/// The others count wherever they are, on foot too. And if somebody drives a vehicle that isn't here, or not where he is, then he still takes up the room of one:
/// the cars around him are often ours, and he sees them drive straight through him
void Traffic::Partners(float dt)
{
    Coop const& coop = *App::GetCoop(); const std::vector<int> ids = coop.Others(); for (auto i = m_partners.begin(); i != m_partners.end();) if (std::find(ids.begin(), ids.end(), i->first) == ids.end()) i = m_partners.erase(i); else ++i;
    for (int i = 0; i < (int)ids.size(); i++)
    {
        Coop::Body const* b = coop.BodyAt(i); if (!b) continue; Partner& p = m_partners[ids[i]]; const Vector3 at(b->now.x, b->now.y, b->now.z);
        if (at != p.at) { const Vector3 v = p.age > 0.02f && p.age < 1.f ? (at - p.at) / p.age : Vector3::ZERO; p.vel = v.squaredLength() > 80.f * 80.f ? Vector3::ZERO : p.vel + (v - p.vel) * 0.4f; p.at = at; p.age = 0.f; } else if ((p.age += dt) > 0.5f) p.vel = Vector3::ZERO;
        if (b->now.mode == 0) { m_obstacles.push_back({ at, Vector3::UNIT_X, p.vel, 0.45f, 0.45f, -1 }); continue; } if (b->now.mode != 1) continue;
        bool here = false; for (Obstacle const& o : m_obstacles) here = here || (o.car < -2 && Flat(o.at, at) < 6.f && std::abs(o.at.y - at.y) < 4.f); if (here) continue;
        Vector3 d = p.vel; d.y = 0.f; if (d.normalise() > 1.f) p.dir = d; m_obstacles.push_back({ at + p.vel * std::min(p.age, 0.3f) - Vector3(0.f, 0.6f, 0.f), p.dir, p.vel, 2.8f, 1.f, -1 });
    }
}

/// A car that a friend's game moves knows your vehicle only from where it was a moment ago. Here it never drives into it: it waits behind. -1: nothing there, else how far it can go
float Traffic::Room(Vector3 const& at, Vector3 const& dir, float len, float wid, float& theirs) const
{
    float room = -1.f; for (Obstacle const& o : m_obstacles)
    {
        if (o.car >= 0) continue; const Vector3 to = o.at - at; const float ah = to.dotProduct(dir); if (ah < 0.f || ah > 40.f || std::abs(to.y) > 3.f) continue; const float same = std::abs(o.dir.x * dir.x + o.dir.z * dir.z), aside = std::sqrt(std::max(0.f, 1.f - same * same));
        if (std::abs(to.x * dir.z - to.z * dir.x) > wid + o.half_width * same + o.half_length * aside) continue; const float r = std::max(0.f, ah - len - o.half_length * same - o.half_width * aside); if (room < 0.f || r < room) { room = r; theirs = std::max(0.f, o.vel.dotProduct(dir)); }
    }
    return room;
}

float Traffic::LightPhase()
{
    MaterialPtr m = MaterialManager::getSingleton().getByName("rigit_b_siga"); if (!m || m->getNumTechniques() == 0) return -1.f; Pass* p = m->getTechnique(0)->getPass(0); if (!p || p->getNumTextureUnitStates() == 0) return -1.f;
    static int was = -1; static float since = 0.f; const int k = (int)p->getTextureUnitState(0)->getCurrentFrame() % 8; const float t = std::chrono::duration<float>(std::chrono::steady_clock::now().time_since_epoch() % std::chrono::hours(1)).count(); if (k != was) { was = k; since = t; } return k + Math::Clamp((t - since) / 5.f, 0.f, .99f);
}

void Traffic::Update(ActorPtrVec& actors, float dt)
{
    for (size_t i = 0; i < m_cars.size();) if (m_cars[i].gone) { if (i + 1 < m_cars.size()) std::swap(m_cars[i], m_cars.back()); m_cars.pop_back(); } else i++;       // taken away by a script since the last time: they have no body any more
    struct Took { float& t; std::chrono::steady_clock::time_point a; ~Took() { t = t * 0.95f + 0.05f * std::chrono::duration<float, std::micro>(std::chrono::steady_clock::now() - a).count(); } } took{ m_took, std::chrono::steady_clock::now() };
    if (m_lanes.empty() || dt <= 0.f) return;
    static const int fast = std::getenv("RIGIT_TRAFFIC_FAST") ? atoi(std::getenv("RIGIT_TRAFFIC_FAST")) : 0; static bool within = false;      // for tests: an hour of traffic in a few minutes
    if (fast > 1 && !within) { within = true; for (int i = 1; i < fast; i++) this->Update(actors, 0.04f); within = false; dt = 0.04f; }
    LooseItemManager& items = App::GetGameContext()->GetActorManager()->GetLooseItems(); const float wanted = App::rigit_traffic->getFloat();
    if (!m_defined) { for (Model const& m : MODELS) items.Define(std::string("car_") + m.name, std::string("rigit_car_") + m.name + ".mesh", Vector3(m.l, m.h, m.w), 0, m.kg); m_defined = true; }
    Character* person = App::GetGameContext()->GetPlayerCharacter(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); if (!person && !mine) return;
    const Vector3 me = mine ? mine->getPosition() : person->getPosition(); SceneNode* cam = App::GetCameraManager()->GetCameraNode(); const Vector3 eye = cam->getPosition(), look = cam->getOrientation() * Vector3::NEGATIVE_UNIT_Z; m_eye = eye;

    if (fast > 1) s_test_clock = std::max(0.f, s_test_clock) + dt;
    // what there is to look out for
    m_obstacles.clear();
    for (int i = 0; i < (int)m_cars.size(); i++)
    {
        Car& c = m_cars[i]; if (!c.body || c.body->isRemoved()) { c.crashed = 1e6f; continue; }
        if (c.net >= 0) { m_obstacles.push_back({ c.pos, c.dir, c.dir * c.v, c.len, c.wid, i }); continue; }
        if (c.crashed < 0.f && !c.body->isDriven()) { c.crashed = 0.f; c.v = 0.f; c.way.clear(); if (c.body->GetCar()) c.body->GetCar()->Rest(); }                   // someone ran into it
        if (c.crashed >= 0.f) { c.pos = c.body->getPosition(); c.dir = c.body->getRotation() * Vector3::UNIT_X; }
        m_obstacles.push_back({ c.pos, c.dir, c.crashed >= 0.f ? c.body->getVelocity() : c.dir * c.v, c.len, c.wid, i });
    }
    for (ActorPtr& a : actors)
    {
        if (a->ar_state == ActorState::DISPOSED || a->ar_state == ActorState::NETWORKED_HIDDEN || a->ar_num_nodes == 0) continue; const Vector3 p = a->getPosition(); if (Flat(p, me) > 420.f) continue;
        const AxisAlignedBox& b = a->ar_bounding_box; Vector3 d = a->getDirection(); d.y = 0.f; if (d.normalise() < 0.1f) d = Vector3::UNIT_X; const Vector3 mid = b.getCenter(), s = b.getHalfSize(); if (s.x + s.z > 14.f) continue;
        // its box lies along the map; the car in it lies along its own direction
        const float cx = std::abs(d.x), cz = std::abs(d.z), den = std::max(0.2f, std::abs(cx * cx - cz * cz)); float hl, hw; if (std::abs(cx - cz) > 0.35f) { hl = (s.x * cx - s.z * cz) / (cx * cx - cz * cz); hw = (s.z * cx - s.x * cz) / (cx * cx - cz * cz); } else { hl = std::max(s.x, s.z) * 0.95f; hw = 1.0f; } (void)den;
        m_obstacles.push_back({ Vector3(mid.x, b.getMinimum().y, mid.z), d, a->ar_nodes[0].Velocity, Math::Clamp(hl, 0.6f, 9.f), Math::Clamp(hw, 0.6f, 1.5f), a == mine ? -2 : -10 - a->ar_instance_id });
    }
    if (person && !mine) m_obstacles.push_back({ person->getPosition(), Vector3::UNIT_X, Vector3::ZERO, 0.45f, 0.45f, -2 });
    this->Partners(dt);

    if (!within) this->PlayerSignals(mine, dt); this->Units(mine, me, dt);
    // drive
    for (Car& c : m_cars) { if (c.net < 0) { if (c.crashed < 0.f && !c.roam) this->Extend(c); this->LookAhead(c); } const Vector3 to = c.pos - eye; const float d = to.length(); c.seen = d < 25.f || (d < 260.f && to.dotProduct(look) > 0.35f * d); }
    for (int i = 0; i < (int)m_cars.size(); i++)
    {
        Car& c = m_cars[i]; if (c.net >= 0) { this->Shown(c, dt); continue; } if (c.crashed >= 0.f) { c.crashed += dt; if (c.order == 5 || c.order == 2 ? !this->BackUp(c) : !this->CarryOn(c)) continue; } if (c.roam) { if (c.order == 2) this->Hunt(c, i, dt); else if (c.order == 4) this->Follow(c, dt); else if (c.order == 5) this->Brawl(c, i, dt); else if (c.order == 7) this->PullOut(c, i, dt); else if (c.order == 8) this->PullIn(c, i, dt); else this->Stand(c, dt); continue; }
        if (c.visit && c.way[c.at].lane == c.goal_lane && c.s >= c.goal_s)       // here he turns off the road
        {
            if (c.s > c.goal_s + 2.5f || c.v > 6.f || c.in.empty()) { c.visit = false; c.goal_lane = -1; }
            else { c.in_s = 0.f; c.in_x = c.pos.x - c.in[0].at.x; c.in_z = c.pos.z - c.in[0].at.z; c.in_yaw = std::remainder(std::atan2(-c.dir.z, c.dir.x) - c.in[0].yaw, Math::TWO_PI); c.pos.y = c.in[0].at.y; c.yaw = c.in[0].yaw + c.in_yaw; c.roam = true; c.order = 8; c.stood = 0.f; c.way.clear(); c.route.clear(); c.passing = 0; c.shift = c.shift_r = c.shift_to = 0.f; this->PullIn(c, i, dt); continue; }
        }
        if (c.firm_t > 0.f && !c.role) { c.firm_t -= dt; if (c.firm_t <= 0.f) c.body->setFirm(1.f); }
        const float a = this->Pilot(c, i, dt); const float was = c.v; c.v = std::max(0.f, c.v + a * dt); if (c.v < 0.05f && a < 0.f) c.v = 0.f; c.brake = a; c.s += 0.5f * (was + c.v) * dt;
        while (c.s > c.way[c.at].length && c.at + 1 < (int)c.way.size()) { c.s -= c.way[c.at].length; c.at++; }
        if (c.s > c.way[c.at].length) { c.s = c.way[c.at].length; c.v = 0.f; }
        this->Place(c, dt);
    }

    this->Sounds(eye, dt);

    // come and go. A friend's surroundings count too, and where two of you are together only one brings in new ones
    const std::vector<Vector3> friends = App::GetCoop()->Friends(); const bool lead = App::GetCoop()->Leads(me);
    const float far_ = 430.f;
    for (size_t i = 0; i < m_cars.size();)
    {
        Car& c = m_cars[i]; if (c.net >= 0) { if (c.net_age > 3.f && c.body && !c.body->isRemoved() && !c.net_wreck && std::abs(c.v) < .1f) { const int model = c.shape, col = c.col; const Vector3 at = c.pos; const float yaw = std::atan2(-c.dir.z, c.dir.x); c.pos.y -= 1000.f; GetParked().Settled(MODELS[model].name, col, at, yaw); }   // a friend's, and it stood in a parking place: there it is parked now
            if (c.net_age > 3.f || !c.body || c.body->isRemoved()) { this->Quiet(c); if (c.body && !c.body->isRemoved()) items.Remove(c.body->getId()); if (i + 1 < m_cars.size()) std::swap(m_cars[i], m_cars.back()); m_cars.pop_back(); } else i++; continue; }
        float d = Flat(c.pos, me); for (Vector3 const& f : friends) d = std::min(d, Flat(c.pos, f)); const bool seen = (c.pos - eye).normalisedCopy().dotProduct(look) > 0.4f;
        const bool lost = !c.role && c.crashed < 0.f && c.at + 1 >= (int)c.way.size() && c.v < 0.1f && c.stood > 4.f;
        if (c.role ? c.gone || d > 2500.f : d > far_ || c.crashed > 1e5f || (c.crashed > 60.f && (d > 160.f || (!seen && d > 45.f))) || (lost && !seen) || (wanted <= 0.f && !seen && d > 30.f)) { this->Quiet(c); if (c.body && !c.body->isRemoved()) items.Remove(c.body->getId()); if (i + 1 < m_cars.size()) std::swap(m_cars[i], m_cars.back()); m_cars.pop_back(); }
        else i++;
    }
    Vector3 going = mine ? mine->ar_nodes[0].Velocity * 5.f : Vector3::ZERO; if (going.length() > 150.f) going *= 150.f / going.length();                  // more of them where you are heading
    m_count_t -= dt;
    if (m_count_t <= 0.f)                                               // how many belong here: by the metres of road around, and what kind
    {
        m_count_t = 2.f; float sum = 0.f; m_near.clear(); const Vector3 mid = me + going; static const float PER_M[5] = { .0090f, .0055f, .0125f, .0011f, .002f };
        for (int x = -3; x <= 3; x++) for (int z = -3; z <= 3; z++)
        {
            auto cell = m_grid.find(CellOf(mid.x + x * CELL, mid.z + z * CELL)); if (cell == m_grid.end()) continue;
            for (auto& q : cell->second) { const Lane& l = m_lanes[q.first]; const float len = (l.p[q.second + 1] - l.p[q.second]).length(); if (Flat(l.p[q.second], mid) > 380.f) continue; sum += len * PER_M[l.cls] * (l.cls == 3 ? (l.zone <= 1 ? 1.5f : l.zone == 2 ? 1.f : l.zone == 3 ? .5f : .15f) : l.zone >= 4 && l.cls != 0 ? .7f : 1.f); m_near.push_back({ sum, q }); }
        }
        m_target = std::min(54.f, sum) * wanted;
    }
    if (std::getenv("RIGIT_TRAFFIC_LOG")) { static float t = 0.f; t -= dt; if (t <= 0.f) { t = 0.3f; static std::set<std::pair<int, int>> was_; int st = 0, cr = 0, red = 0; float v = 0.f; for (Car& c : m_cars) { if (c.crashed >= 0.f) cr++; else { v += c.v; if (c.v < 0.2f) { st++; if (!c.way.empty() && c.way[c.at].control > 0) red++; } } } int laps = 0; for (size_t i = 0; i < m_cars.size(); i++) for (size_t j = 0; j < i; j++) { Car &a = m_cars[i], &b = m_cars[j]; if (a.crashed >= 0.f || b.crashed >= 0.f || a.way.empty() || b.way.empty() || std::abs(a.pos.y - b.pos.y) > 2.f) continue; bool hit = false; for (int u = -4; u <= 4 && !hit; u++) for (int w = -1; w <= 1; w++) { const Vector3 p = a.pos + a.dir * (a.len * u / 4.f) + Vector3(-a.dir.z, 0, a.dir.x) * (a.wid * w) - b.pos; if (std::abs(p.dotProduct(b.dir)) < b.len && std::abs(p.x * b.dir.z - p.z * b.dir.x) < b.wid) hit = true; } if (hit) { laps++; if (!was_.insert({ a.body->getId(), b.body->getId() }).second) continue; auto say = [](Car& c) { Piece& q = c.way[c.at]; return " at " + TOSTRING(c.pos.x) + " " + TOSTRING(c.pos.z) + std::string(" lane ") + TOSTRING(q.lane) + " node " + TOSTRING(q.node) + " ctl " + TOSTRING(q.control) + " v " + TOSTRING(c.v) + " ghost " + TOSTRING(c.ghost) + " dir " + TOSTRING(c.dir); }; LOG("[RigIt|Traffic] overlap " + TOSTRING(a.pos) + say(a) + " |" + say(b)); } }
        { float q[4] = {}; int n = 0; for (Car& c : m_cars) if (c.crashed < 0.f && (c.pos - m_eye).length() < 170.f) { n++; q[0] = std::max(q[0], std::abs(c.pose.heave) * 100.f); q[1] = std::max(q[1], std::abs(c.pose.pitch) * 57.3f); q[2] = std::max(q[2], std::abs(c.pose.roll) * 57.3f); q[3] = std::max(q[3], std::abs(c.pose.steer) * 57.3f); } LOG("[RigIt|Traffic] springs: " + TOSTRING(n) + " near, heave cm " + TOSTRING(q[0]) + " pitch " + TOSTRING(q[1]) + " roll " + TOSTRING(q[2]) + " steer " + TOSTRING(q[3])); }
        LOG("[RigIt|Traffic] "+ std::string("took ") + TOSTRING(m_took) + " us, laps " + TOSTRING(laps) + " cars " + TOSTRING(m_cars.size()) + " of " + TOSTRING(m_target) + ", standing " + TOSTRING(st) + " (at a sign or light " + TOSTRING(red) + "), crashed " + TOSTRING(cr) + ", mean " + TOSTRING(v / std::max<size_t>(1, m_cars.size()) / MPH) + " mph; lanes changed " + TOSTRING(m_told[0]) + " overtook " + TOSTRING(m_told[1]) + " gave up " + TOSTRING(m_told[2]) + " horns " + TOSTRING(m_told[3])); Car* near_ = nullptr; for (Car& c : m_cars) if (!near_ || c.pos.squaredDistance(me) < near_->pos.squaredDistance(me)) near_ = &c; if (near_) { int sh = 0; for (Car& c : m_cars) if (c.shift_to != 0.f) sh++; if (sh) LOG("[RigIt|Traffic] going round: " + TOSTRING(sh)); } if (near_) LOG("[RigIt|Traffic] nearest " + near_->body->getKind() + " at " + TOSTRING(near_->pos) + " ground " + TOSTRING(App::GetGameContext()->GetTerrain()->getHeightAt(near_->pos.x, near_->pos.z)) + " centre " + TOSTRING(near_->body->getPosition()) + " me " + TOSTRING(me) + " v " + TOSTRING(near_->v)); for (Car& c : m_cars) if (c.crashed >= 0.f && c.crashed < 5.f) LOG("[RigIt|Traffic] crash at " + TOSTRING(c.pos)); } }
    m_next_spawn -= dt;
    size_t here = 0; for (Car const& c : m_cars) here += c.role == 0 && (friends.empty() || Flat(c.pos, me) < far_);
    if (lead && m_next_spawn <= 0.f && here < m_target) { m_next_spawn = this->Spawn(me + going, eye, look) ? 0.12f : 0.05f; }
}
