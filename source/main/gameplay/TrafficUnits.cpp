/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: cars that somebody sends: police, ambulances, fire trucks, and whatever a script wants to stand somewhere. They wait at the roadside,
///        drive to a place by the lanes with their sirens on, or stay behind the player wherever he goes. The scripts say what (rigit_police.as).

#include "Traffic.h"

#include "Actor.h"
#include "ActorManager.h"
#include "Collisions.h"
#include "GameContext.h"
#include "SoundScriptManager.h"
#include "Terrain.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <queue>

using namespace Ogre;
using namespace RoR;

static const float MPH = 0.44704f;
static float Ground(float x, float y, float z) { const TerrainPtr& t = App::GetGameContext()->GetTerrain(); return t ? t->GetCollisions()->getSurfaceHeightBelow(x, z, y + 2.2f) : y; }

int Traffic::AddUnit(std::string const& model, Vector3 const& at, float yaw)
{
    const int k = ModelOf(model); if (k < 0) return -1;
    Car c; c.role = 1; c.order = 0; c.roam = true; c.manner = 1.f; c.style = 1; this->Dress(c, k, at); if (!c.body) return -1; c.yaw = Math::DegreesToRadians(yaw); c.pos = at; c.dir = Vector3(std::cos(c.yaw), 0.f, -std::sin(c.yaw));
    m_cars.push_back(c); this->Stand(m_cars.back(), 0.f); return c.body->getId();
}

Traffic::Car* Traffic::Unit(int id) { for (Car& c : m_cars) if (c.role && c.body && !c.body->isRemoved() && c.body->getId() == id) return &c; return nullptr; }
Traffic::Car const* Traffic::Unit(int id) const { return const_cast<Traffic*>(this)->Unit(id); }

void Traffic::RemoveUnit(int id)
{
    for (size_t i = 0; i < m_cars.size(); i++) if (m_cars[i].role && m_cars[i].body && m_cars[i].body->getId() == id) { this->Quiet(m_cars[i]); if (!m_cars[i].body->isRemoved()) App::GetGameContext()->GetActorManager()->GetLooseItems().Remove(id); m_cars[i].body = nullptr; m_cars[i].gone = true; }
}

int Traffic::UnitState(int id) const { Car const* c = this->Unit(id); return !c ? -1 : c->crashed >= 0.f ? 3 : c->order == 0 ? 0 : c->there ? 2 : 1; }
Vector3 Traffic::UnitAt(int id) const { Car const* c = this->Unit(id); return c ? c->pos : Vector3(0.f, -1000.f, 0.f); }
Vector3 Traffic::UnitVel(int id) const { Car const* c = this->Unit(id); return c ? c->crashed >= 0.f ? c->body->getVelocity() : c->dir * c->v : Vector3::ZERO; }
void Traffic::LightUnit(int id, int mode) { if (Car* c = this->Unit(id)) { if (mode < 2) this->Quiet(*c); c->lights = mode; } }

bool Traffic::UnitSees(int id, Vector3 const& at) const
{
    Car const* c = this->Unit(id); if (!c) return false; const Vector3 a = c->pos + Vector3(0.f, 1.35f, 0.f), b = at + Vector3(0.f, 1.1f, 0.f); const float d = a.distance(b); if (d < 14.f) return true; if (d > 420.f) return false;
    const TerrainPtr& t = App::GetGameContext()->GetTerrain(); const int n = (int)(d / 7.f); for (int i = 1; i < n; i++) { const Vector3 p = a + (b - a) * ((float)i / n); if (t->getGroundHeightAt(p) > p.y + 0.3f) return false; }
    return t->GetCollisions()->nearestTri(a, b - (b - a) / d * 2.5f) >= 1.f;
}

float Traffic::LimitAt(Vector3 const& at) const { Vector3 p, d; unsigned l; float s; const float far_ = this->NearestLane(at, p, d, l, s); return far_ < 0.f || far_ > 12.f ? 0.f : (float)m_lanes[l].speed; }

/// The quickest way over the lanes. Who drives in the wrong one of two may still turn from it: he makes room for himself
bool Traffic::Plan(unsigned from, unsigned to, std::deque<unsigned>& way) const
{
    std::vector<float> best(m_lanes.size(), 1e9f); std::vector<int> back(m_lanes.size(), -1); std::priority_queue<std::pair<float, unsigned>, std::vector<std::pair<float, unsigned>>, std::greater<std::pair<float, unsigned>>> q;
    best[from] = 0.f; q.push({ 0.f, from }); int seen = 0;
    while (!q.empty())
    {
        const std::pair<float, unsigned> e = q.top(); q.pop(); if (e.first > best[e.second]) continue; if (e.second == to) break; if (++seen > 40000) return false; const Lane& l = m_lanes[e.second];
        for (int side = -1; side < 2; side++)
        {
            const int k = side < 0 ? (int)e.second : l.side[side]; if (k < 0) continue; const float extra = side < 0 ? 0.f : 1.5f;
            for (unsigned n : m_lanes[k].next) { const float t = e.first + extra + m_lanes[n].length / std::max(8.f, m_lanes[n].speed * MPH) + (m_lanes[n].control ? 2.f : 0.f); if (t < best[n]) { best[n] = t; back[n] = (int)e.second; q.push({ t, n }); } }
        }
    }
    if (best[to] > 1e8f) return false; way.clear(); for (int k = (int)to; k >= 0 && k != (int)from; k = back[k]) way.push_front((unsigned)k); return true;
}

void Traffic::OrderUnit(int id, int what, Vector3 const& goal, float mph)
{
    Car* c = this->Unit(id); if (!c || c->crashed >= 0.f) return; c->top = mph * MPH; c->there = false; c->hunt_t = 0.f;
    if (what == 0) { c->order = 0; c->roam = true; c->way.clear(); c->v = 0.f; return; }
    if (what == 2) { c->order = 2; c->roam = true; c->way.clear(); c->crumb = -1; return; }
    // onto the road
    Vector3 p, d; unsigned l; float s; if (c->way.empty() || c->roam)
    {
        const Vector3 ahead = c->pos + c->dir * 5.f; if (this->NearestLane(ahead, p, d, l, s) < 0.f) return;
        // of all the lanes here the one that goes his way
        float best = 1e9f; const int cx = (int)std::floor(ahead.x / 128.f), cz = (int)std::floor(ahead.z / 128.f);
        for (int x = cx - 1; x <= cx + 1; x++) for (int z = cz - 1; z <= cz + 1; z++) { auto cell = m_grid.find(x * 4096 + z); if (cell == m_grid.end()) continue; for (auto const& e : cell->second) { Lane const& n = m_lanes[e.first]; if (n.ends) continue; float off; Vector3 u; const float at = this->OnLane(n, ahead, off, u); if (at < 1.f || at > n.length - 6.f) continue; const float cost = std::abs(off) + 6.f * (1.f - u.dotProduct(c->dir)) + (n.cls == 4 ? 4.f : 0.f); if (cost < best) { best = cost; l = e.first; s = at; } } }
        View w; w.lane = (int)l; Vector3 u; w.s = this->OnLane(m_lanes[l], c->pos, w.off, u); w.s = Math::Clamp(w.s, 0.5f, m_lanes[l].length - 2.f); c->roam = false; c->order = 1; c->route.clear(); this->GetOver(*c, w);
    }
    c->order = what; c->route.clear(); c->goal_lane = -1; const int on = c->way[c->at].lane;
    if (what == 1 && on >= 0)
    {
        if (this->NearestLane(goal, p, d, l, s) < 0.f) return; std::deque<unsigned> way; const bool here = (int)l == on && s > c->s + 5.f; if (!here && !this->Plan((unsigned)on, l, way)) return;
        // what is planned already may not lead there
        while ((int)c->way.size() > c->at + 1) c->way.pop_back(); c->route = way; c->goal_lane = (int)l; c->goal_s = s; this->Extend(*c);
    }
}

/// Free of any lane: the front wheels are here, the rear ones follow
void Traffic::Stand(Car& c, float dt)
{
    if (!c.body) return; const Vector3 d(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); const float half = c.len * 0.60f; Vector3 f = c.pos + d * half, r = c.pos - d * half; f.y = Ground(f.x, c.pos.y, f.z); r.y = Ground(r.x, c.pos.y, r.z);
    const Vector3 u = (f - r).normalisedCopy(), side = u.crossProduct(Vector3::UNIT_Y).normalisedCopy(), up = side.crossProduct(u); const Quaternion q(u, up, side); const Vector3 before = c.dir; c.dir = u; c.pos.y = (f.y + r.y) * 0.5f; const Vector3 at = (f + r) * 0.5f + up * c.body->getHalfSize().y;
    const float yaw = dt > 1e-4f ? std::remainder(std::atan2(before.z, before.x) - std::atan2(u.z, u.x), Math::TWO_PI) / dt : 0.f; c.body->Drive(at, q, u * c.v, Math::Clamp(yaw, -2.f, 2.f)); this->Ride(c, dt, Math::Clamp(yaw, -1.5f, 1.5f), (at - m_eye).length());
}

/// Behind the player, along the very way he took
void Traffic::Hunt(Car& c, int index, float dt)
{
    const float v = c.v; c.hunt_t += dt; if (m_trail.size() < 2) { c.v = std::max(0.f, v - 6.f * dt); this->Stand(c, dt); return; }
    const long last = m_trail_base + (long)m_trail.size() - 1; auto P = [&](long k) -> Vector3 const& { return m_trail[(size_t)std::min(std::max(k - m_trail_base, 0L), (long)m_trail.size() - 1)]; };
    if (c.crumb < m_trail_base || c.hunt_t > 1.f) { float best = 1e9f; long b = last; const long a = std::max(m_trail_base, c.crumb < 0 ? m_trail_base : c.crumb - 3); for (long k = a; k <= last; k++) { const float d = P(k).distance(c.pos) - (c.crumb < 0 ? 0.04f * (k - m_trail_base) : 0.f); if (d < best) { best = d; b = k; } } c.crumb = b; c.hunt_t = 0.f; }
    while (c.crumb < last && (P(c.crumb) - c.pos).dotProduct(c.dir) < 0.5f && P(c.crumb).distance(c.pos) < 30.f) c.crumb++;
    // how far behind, and where to steer
    float behind = c.pos.distance(P(c.crumb)), reach = 5.f + 0.42f * v; Vector3 to = P(last); bool set = false; { Vector3 at = c.pos; float d = 0.f; for (long k = c.crumb; k <= last; k++) { const float step = at.distance(P(k)); if (!set && d + step >= reach) { to = at + (P(k) - at) * ((reach - d) / std::max(0.1f, step)); set = true; } d += step; at = P(k); } behind = d; }
    const float gap = behind - c.len - 5.6f; float want = std::max(0.f, m_trail_v + Math::Clamp(gap * 0.42f, -7.f, 15.f)); if (m_trail_v < 1.f && gap < 2.f) want = 0.f; want = std::min(want, c.top);
    // round whoever is in the way
    const Vector3 flat_dir(std::cos(c.yaw), 0.f, -std::sin(c.yaw)), right(-flat_dir.z, 0.f, flat_dir.x);
    for (Obstacle const& o : m_obstacles) { if (o.car == index || o.car == -2) continue; const Vector3 d = o.at - c.pos; const float a = d.dotProduct(flat_dir), s = d.dotProduct(right); if (a < 0.f || a > 9.f + v * 1.3f || std::abs(s) > o.half_width + c.wid + 0.7f || std::abs(d.y) > 4.f) continue; to += right * (s > 0.3f ? -3.3f : 3.3f); if (a < c.len + o.half_length + 2.5f) want = std::min(want, std::max(1.5f, o.vel.dotProduct(flat_dir))); }
    Vector3 h = to - c.pos; h.y = 0.f; const float far_ = std::max(0.5f, h.length()); const float aim = std::remainder(std::atan2(-h.z, h.x) - c.yaw, Math::TWO_PI); const float bend = 2.f * std::sin(Math::Clamp(aim, -1.35f, 1.35f)) / std::max(4.f, far_);
    want = std::min(want, std::sqrt(8.5f / std::max(0.004f, std::abs(bend))));
    static const bool why = std::getenv("RIGIT_TRAFFIC_WHY") != nullptr; static float told = 0.f; told -= dt; if (why && told <= 0.f) { told = 0.25f; LOG("[RigIt|Traffic] hunt v " + TOSTRING(v) + " want " + TOSTRING(want) + " gap " + TOSTRING(gap) + " him " + TOSTRING(m_trail_v) + " straight " + TOSTRING(c.pos.distance(P(last))) + " crumb " + TOSTRING((int)(last - c.crumb)) + " bend " + TOSTRING(bend) + " dt " + TOSTRING(dt)); }
    const float a = Math::Clamp((want - v) * 1.8f, -8.5f, 5.2f); c.v = std::max(0.f, v + a * dt); if (c.v < 0.12f && want < 0.1f) c.v = 0.f; c.brake = a; c.yaw = std::remainder(c.yaw + Math::Clamp(bend, -0.19f, 0.19f) * c.v * dt, Math::TWO_PI); c.pos += Vector3(std::cos(c.yaw), 0.f, -std::sin(c.yaw)) * (c.v * dt); c.there = m_trail_v < 0.6f && gap < 3.f; this->Stand(c, dt);
}

void Traffic::Quiet(Car& c) { if (c.siren) { c.siren->stop(); c.siren = SoundScriptInstancePtr(); } c.siren_mode = 0; }

/// Where the player has been, for those behind him; and the sirens
void Traffic::Units(ActorPtr const& mine, Vector3 const& me, float dt)
{
    m_trail_v = mine ? std::hypot(mine->ar_nodes[0].Velocity.x, mine->ar_nodes[0].Velocity.z) : 0.f;
    if (m_trail.empty() || m_trail.back().distance(me) > 2.f) { if (!m_trail.empty() && m_trail.back().distance(me) > 60.f) { m_trail_base += (long)m_trail.size(); m_trail.clear(); } m_trail.push_back(me); while (m_trail.size() > 320) { m_trail.pop_front(); m_trail_base++; } }
    m_blaring.clear(); if (!App::GetSoundScriptManager() || App::GetSoundScriptManager()->isDisabled()) { for (int i = 0; i < (int)m_cars.size(); i++) if (m_cars[i].role && m_cars[i].lights >= 2 && m_cars[i].crashed < 0.f) m_blaring.push_back(i); return; }
    std::vector<std::pair<float, int>> loud;
    for (int i = 0; i < (int)m_cars.size(); i++) { Car& c = m_cars[i]; if (!c.role) continue; if (c.lights >= 2 && c.crashed < 0.f && c.body) { m_blaring.push_back(i); loud.push_back({ c.pos.squaredDistance(m_eye), i }); } else if (c.siren) this->Quiet(c); }
    std::sort(loud.begin(), loud.end());
    for (size_t k = 0; k < loud.size(); k++)
    {
        Car& c = m_cars[loud[k].second]; if (k > 2 || loud[k].first > 900.f * 900.f) { if (c.siren) this->Quiet(c); continue; } const bool fire = c.len > 4.f; const int mode = fire ? 4 : c.lights;
        if (!c.siren || c.siren_mode != mode) { this->Quiet(c); c.siren = App::GetSoundScriptManager()->createInstance(mode == 4 ? "rigit/siren_fire" : mode == 3 ? "rigit/siren_yelp" : "rigit/siren_wail", SoundScriptInstance::ACTOR_ID_TERRAIN_OBJECT); c.siren_mode = mode; if (c.siren) { c.siren->setGain(0.8f); c.siren->setPosition(c.pos); c.siren->start(); } }
        if (c.siren) { c.siren->setPosition(c.pos + Vector3(0.f, 1.5f, 0.f)); }
    }
    (void)dt;
}

/// Somebody comes with a siren: over to the right, and let him by
bool Traffic::MakeWay(Car const& c) const
{
    if (c.role) return false;
    for (int i : m_blaring) { Car const& u = m_cars[i]; if (u.v < 3.f) continue; const Vector3 to = u.pos - c.pos; if (std::abs(to.y) > 6.f || std::hypot(to.x, to.z) > 85.f) continue; const float ahead = to.dotProduct(c.dir), same = u.dir.dotProduct(c.dir), side = std::abs(to.x * c.dir.z - to.z * c.dir.x); if (side > 16.f) continue; if (same > 0.5f ? ahead < 3.f && ahead > -80.f : same < -0.5f ? ahead > -4.f && ahead < 60.f && side < 9.f : false) return true; }
    return false;
}
