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
static float Flat(Vector3 const& a, Vector3 const& b) { return std::hypot(a.x - b.x, a.z - b.z); }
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
void Traffic::PressUnit(int id, int how) { if (Car* c = this->Unit(id)) c->press = Math::Clamp(how, 0, 3); }
void Traffic::LightUnit(int id, int mode) { if (Car* c = this->Unit(id)) { if (mode < 2) this->Quiet(*c); c->lights = mode; } }

bool Traffic::UnitSees(int id, Vector3 const& at) const
{
    Car const* c = this->Unit(id); if (!c) return false; const Vector3 a = c->pos + Vector3(0.f, 1.35f, 0.f), b = at + Vector3(0.f, 1.1f, 0.f); const float d = a.distance(b); if (d < 14.f) return true; if (d > 420.f) return false;
    const TerrainPtr& t = App::GetGameContext()->GetTerrain(); const int n = (int)(d / 7.f); for (int i = 1; i < n; i++) { const Vector3 p = a + (b - a) * ((float)i / n); if (t->getGroundHeightAt(p) > p.y + 0.3f) return false; }
    return t->GetCollisions()->nearestTri(a, b - (b - a) / d * 2.5f) >= 1.f;
}

float Traffic::LimitAt(Vector3 const& at) const { Vector3 p, d; unsigned l; float s; const float far_ = this->NearestLane(at, p, d, l, s); return far_ < 0.f || far_ > 12.f ? 0.f : (float)m_lanes[l].speed; }

/// The quickest way over the lanes. Who drives in the wrong one of two may still turn from it: he makes room for himself
bool Traffic::Plan(unsigned from, unsigned to, std::deque<unsigned>& way, bool over) const
{
    std::vector<float> best(m_lanes.size(), 1e9f); std::vector<int> back(m_lanes.size(), -1); std::priority_queue<std::pair<float, unsigned>, std::vector<std::pair<float, unsigned>>, std::greater<std::pair<float, unsigned>>> q;
    best[from] = 0.f; q.push({ 0.f, from }); int seen = 0;
    while (!q.empty())
    {
        const std::pair<float, unsigned> e = q.top(); q.pop(); if (e.first > best[e.second]) continue; if (e.second == to) break; if (++seen > 40000) return false; const Lane& l = m_lanes[e.second];
        for (int side = -1; side < 2; side++)
        {
            const int k = side < 0 ? (int)e.second : over ? l.side[side] : -1; if (k < 0) continue; const float extra = side < 0 ? 0.f : 1.5f;
            for (unsigned n : m_lanes[k].next) { const float t = e.first + extra + m_lanes[n].length / std::max(8.f, m_lanes[n].speed * MPH) + (m_lanes[n].control ? 2.f : 0.f); if (t < best[n]) { best[n] = t; back[n] = (int)e.second; q.push({ t, n }); } }
        }
    }
    if (best[to] > 1e8f) return false; way.clear(); for (int k = (int)to; k >= 0 && k != (int)from; k = back[k]) way.push_front((unsigned)k); return true;
}

std::vector<Vector3> Traffic::Route(Vector3 const& from, Vector3 const& heading, Vector3 const& to) const
{
    std::vector<Vector3> out; if (m_lanes.empty()) return out; struct At { unsigned lane; float s, off; }; const bool driving = heading.squaredLength() > 0.01f; const Vector3 dir = driving ? Vector3(heading.x, 0.f, heading.z).normalisedCopy() : Vector3::ZERO;
    auto divided = [](Lane const& l) { return l.cls == 0 || (l.cls == 2 && l.speed >= 50); };
    // the lanes at a place. Over a wall or a median there is no way, over a painted line there is
    auto lanes_at = [&](Vector3 const& p, bool start)
    {
        std::vector<At> all, got; Vector3 q, d; unsigned first; float s; if (this->NearestLane(p, q, d, first, s) < 0.f) return got; const Vector3 c = p.distance(q) > 40.f ? q : Vector3(p.x, q.y, p.z); const int cx = (int)std::floor(q.x / 128.f), cz = (int)std::floor(q.z / 128.f); unsigned last = ~0u; float best = 1e9f; size_t k = 0;
        for (int x = cx - 1; x <= cx + 1; x++) for (int z = cz - 1; z <= cz + 1; z++) { auto cell = m_grid.find(x * 4096 + z); if (cell == m_grid.end()) continue; last = ~0u; for (auto const& e : cell->second) { if (e.first == last) continue; last = e.first; bool have = false; for (At const& a : all) have |= a.lane == e.first; if (have) continue; Lane const& l = m_lanes[e.first]; if (l.cls == 4 && !start) continue; Vector3 u; float off; const float at = this->OnLane(l, c, off, u); if (at < -6.f || at > l.length + 6.f) continue;
            float y = l.p.front().y; { float run = 0.f; for (size_t i = 1; i < l.p.size(); i++) { run += (l.p[i] - l.p[i - 1]).length(); y = l.p[i].y; if (run >= at) break; } } if (std::abs(y - q.y) > 4.5f) continue; off = std::abs(off); if (start && driving) off += 7.f * (1.f - u.dotProduct(dir)); if (u.dotProduct(d) < 0.f && divided(m_lanes[first]) && !(start && driving)) continue; all.push_back({ e.first, Math::Clamp(at, 0.f, l.length), off }); } }
        for (size_t i = 0; i < all.size(); i++) if (all[i].off < best) { best = all[i].off; k = i; } (void)k; for (At const& a : all) if (a.off < best + (start && driving ? 4.5f : 11.f)) got.push_back(a); return got;
    };
    const std::vector<At> A = lanes_at(from, true), B = lanes_at(to, false); if (A.empty() || B.empty()) return out;
    float top = 10.f; for (Lane const& l : m_lanes) top = std::max(top, l.speed * MPH); const float per = 0.98f / top; auto guess = [&](unsigned l) { Vector3 const& p = m_lanes[l].p.back(); return std::max(0.f, std::hypot(p.x - to.x, p.z - to.z) - 40.f) * per; };
    // best: when he comes to the end of this lane
    const float FAR_ = 1e9f; std::vector<float> best(m_lanes.size(), FAR_); std::vector<int> back(m_lanes.size(), -1); std::priority_queue<std::pair<float, unsigned>, std::vector<std::pair<float, unsigned>>, std::greater<std::pair<float, unsigned>>> open; auto pace = [&](unsigned l) { return std::max(5.f, m_lanes[l].speed * MPH); };
    float done = FAR_; int end = -1, end_from = -1; float end_s = 0.f, start_s = 0.f;
    for (At const& a : A) { for (At const& b : B) if (a.lane == b.lane && b.s >= a.s) { const float t = (b.s - a.s) / pace(a.lane); if (t < done) { done = t; end = (int)a.lane; end_from = -2; end_s = b.s; start_s = a.s; } } const float t = (m_lanes[a.lane].length - a.s) / pace(a.lane) + a.off * 0.05f; if (t < best[a.lane]) { best[a.lane] = t; back[a.lane] = -2; open.push({ t + guess(a.lane), a.lane }); } }
    while (!open.empty())
    {
        const std::pair<float, unsigned> e = open.top(); open.pop(); if (e.first >= done) break; const unsigned l = e.second; const float now = best[l]; if (e.first > now + guess(l) + 0.01f) continue;
        for (int side = -1; side < 2; side++)
        {
            const int k = side < 0 ? (int)l : m_lanes[l].side[side]; if (k < 0) continue; const float t0 = now + (side < 0 ? 0.f : 1.5f);
            for (unsigned n : m_lanes[k].next)
            {
                Lane const& to_ = m_lanes[n]; const float t1 = t0 + (to_.control ? 3.f : 0.f); for (At const& b : B) if (b.lane == n) { const float t = t1 + b.s / pace(n); if (t < done) { done = t; end = (int)n; end_from = (int)l; end_s = b.s; } }
                const float t = t1 + to_.length / pace(n); if (t < best[n] - 0.001f) { best[n] = t; back[n] = (int)l; open.push({ t + guess(n), n }); }
            }
        }
    }
    if (end < 0) return out; std::vector<unsigned> way; way.push_back((unsigned)end); for (int k = end_from; k >= 0 && way.size() < 20000; k = back[k]) way.push_back((unsigned)k); std::reverse(way.begin(), way.end());
    if (end_from != -2) for (At const& a : A) if (a.lane == way.front()) start_s = a.s;
    for (size_t w = 0; w < way.size(); w++)
    {
        Lane const& l = m_lanes[way[w]]; const float a = w == 0 ? start_s : 0.f, b = w + 1 == way.size() ? end_s : l.length, v = pace(way[w]); float s = 0.f; bool any = false; auto put = [&](Vector3 const& p) { out.push_back(Vector3(p.x, v, p.z)); };
        for (size_t i = 0; i + 1 < l.p.size(); i++)
        {
            const Vector3 u = l.p[i + 1] - l.p[i]; const float n = u.length(); if (n < 0.01f) continue; if (s + n < a) { s += n; continue; } if (s > b) break; if (!any) { put(l.p[i] + u * (std::max(0.f, a - s) / n)); any = true; } put(l.p[i] + u * (std::min(n, b - s) / n)); s += n;
        }
    }
    // straight on needs no points
    std::vector<Vector3> thin; for (size_t i = 0; i < out.size(); i++) { if (i > 0 && i + 1 < out.size() && !thin.empty()) { const Vector2 p(thin.back().x, thin.back().z), q(out[i].x, out[i].z), r(out[i + 1].x, out[i + 1].z), d = r - p; const float n = d.length(); if (n < 220.f && n > 0.01f && std::abs((q - p).crossProduct(d)) / n < 0.6f && (q - p).dotProduct(d) >= 0.f && thin.back().y == out[i].y) continue; if ((q - p).length() < 0.5f) continue; } thin.push_back(out[i]); } return thin;
}

float Traffic::RoadTrip(Vector3 const& from, Vector3 const& to, float& metres) const
{
    Vector3 p, d; unsigned a, b; float s, e; metres = 0.f; if (this->NearestLane(from, p, d, a, s) < 0.f || this->NearestLane(to, p, d, b, e) < 0.f) return -1.f;
    std::deque<unsigned> way; if (a == b && e >= s) { metres = e - s; return metres / std::max(5.f, m_lanes[a].speed * MPH); } if (!this->Plan(a, b, way)) return -1.f;
    float t = (m_lanes[a].length - s) / std::max(5.f, m_lanes[a].speed * MPH); metres = m_lanes[a].length - s; for (unsigned k : way) { const float l = k == b ? e : m_lanes[k].length; metres += l + 6.f; t += l / std::max(5.f, m_lanes[k].speed * MPH) + 0.8f; } return t;
}

void Traffic::OrderUnit(int id, int what, Vector3 const& goal, float mph)
{
    Car* c = this->Unit(id); if (!c || (c->crashed >= 0.f && what != 2)) return; c->racing = what == 6;       // after you he goes even when you have just run into him
    c->manner = c->racing ? mph / 100.f : 1.f; if (c->racing) { what = 1; mph = 110.f; } c->top = mph * MPH; c->there = false; c->hunt_t = 0.f;
    if (what == 0) { c->order = 0; c->roam = true; c->way.clear(); c->v = 0.f; return; }
    c->body->setFirm(what == 2 ? 4.f : 1.f); if (what == 2 && c->hp <= 0.f) { c->hp = 45.f; c->body->takeHardestHit(); }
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
    if (c.firm_t > 0.f) { c.firm_t -= dt; if (c.firm_t <= 0.f) c.body->setFirm(4.f); }
    const float v = c.v; c.hunt_t += dt; if (m_trail.empty()) { c.v = std::max(0.f, v - 6.f * dt); this->Stand(c, dt); return; }
    const long last = m_trail_base + (long)m_trail.size() - 1; auto P = [&](long k) -> Vector3 const& { return m_trail[(size_t)std::min(std::max(k - m_trail_base, 0L), (long)m_trail.size() - 1)]; };
    if (c.crumb < m_trail_base || c.hunt_t > 1.f) { float best = 1e9f; long b = last; const long a = std::max(m_trail_base, c.crumb < 0 ? m_trail_base : c.crumb - 3); for (long k = a; k <= last; k++) { const float d = P(k).distance(c.pos) - (c.crumb < 0 ? 0.04f * (k - m_trail_base) : 0.f); if (d < best) { best = d; b = k; } } c.crumb = b; c.hunt_t = 0.f; }
    while (c.crumb < last && (P(c.crumb) - c.pos).dotProduct(c.dir) < 0.5f && P(c.crumb).distance(c.pos) < 30.f) c.crumb++;
    // how far behind, and where to steer
    float behind = c.pos.distance(P(c.crumb)), reach = 5.f + 0.42f * v; Vector3 to = P(last); bool set = false; { Vector3 at = c.pos; float d = 0.f; for (long k = c.crumb; k <= last; k++) { const float step = at.distance(P(k)); if (!set && d + step >= reach) { to = at + (P(k) - at) * ((reach - d) / std::max(0.1f, step)); set = true; } d += step; at = P(k); } behind = d; }
    // how hard he tries: at first he hangs back and hopes you pull over, late in a chase he puts his bumper into yours, drops back, and does it again
    static const float KEEP[] = { 17.f, 11.f, 5.6f, 5.6f }, CLOSE[] = { 6.f, 10.f, 15.f, 18.f }, PULL[] = { 3.2f, 4.2f, 5.2f, 5.6f };
    if (c.push_t > 0.f) c.push_t -= dt; const bool push = c.press == 3 && c.push_t <= 0.f && m_trail_v > 9.f && behind < 40.f; const float keep = m_trail_v < 3.f ? 5.6f : push ? 1.0f : c.press == 3 ? 8.f : KEEP[c.press];
    const float gap = behind - c.len - keep; float want = std::max(0.f, m_trail_v + Math::Clamp(gap * 0.42f, -7.f, CLOSE[c.press])); if (push && gap < 7.f) want = m_trail_v + 3.2f; if (m_trail_v < 1.f && gap < 2.f) want = 0.f; want = std::min(want, c.top);
    // round whoever is in the way
    const Vector3 flat_dir(std::cos(c.yaw), 0.f, -std::sin(c.yaw)), right(-flat_dir.z, 0.f, flat_dir.x);
    for (Obstacle const& o : m_obstacles) { if (o.car == index || o.car == -2) continue; const Vector3 d = o.at - c.pos; const float a = d.dotProduct(flat_dir), s = d.dotProduct(right); if (a < 0.f || a > 9.f + v * 1.3f || std::abs(s) > o.half_width + c.wid + 0.7f || std::abs(d.y) > 4.f) continue; to += right * (s > 0.3f ? -3.3f : 3.3f); if (a < c.len + o.half_length + 2.5f) want = std::min(want, std::max(1.5f, o.vel.dotProduct(flat_dir))); }
    Vector3 h = to - c.pos; h.y = 0.f; const float far_ = std::max(0.5f, h.length()); const float aim = std::remainder(std::atan2(-h.z, h.x) - c.yaw, Math::TWO_PI); const float bend = 2.f * std::sin(Math::Clamp(aim, -1.35f, 1.35f)) / std::max(4.f, far_);
    want = std::min(want, std::sqrt(8.5f / std::max(0.004f, std::abs(bend))));
    static const bool why = std::getenv("RIGIT_TRAFFIC_WHY") != nullptr; static float told = 0.f; told -= dt; if (why && told <= 0.f) { told = 0.25f; LOG("[RigIt|Traffic] hunt v " + TOSTRING(v) + " want " + TOSTRING(want) + " gap " + TOSTRING(gap) + " him " + TOSTRING(m_trail_v) + " straight " + TOSTRING(c.pos.distance(P(last))) + " crumb " + TOSTRING((int)(last - c.crumb)) + " bend " + TOSTRING(bend) + " dt " + TOSTRING(dt)); }
    const float a = Math::Clamp((want - v) * 1.8f, -8.5f, PULL[c.press]); c.v = std::max(0.f, v + a * dt); if (c.v < 0.12f && want < 0.1f) c.v = 0.f; c.brake = a; c.yaw = std::remainder(c.yaw + Math::Clamp(bend, -0.19f, 0.19f) * c.v * dt, Math::TWO_PI); c.pos += Vector3(std::cos(c.yaw), 0.f, -std::sin(c.yaw)) * (c.v * dt); c.there = m_trail_v < 0.6f && gap < 3.f; this->Stand(c, dt);
}

// ---------------------------------------------------------------- off the lanes: races, and the demolition derby

void Traffic::PathUnit(int id, std::vector<Vector3> const& path, float mph, float pull)
{
    Car* c = this->Unit(id); if (!c || c->crashed >= 0.f || path.empty()) return; c->order = 4; c->roam = true; c->way.clear(); c->there = false; c->top = mph * MPH; c->pull = pull; c->path = path; c->path_at = 0;
}

void Traffic::ArenaUnit(int id, Vector3 const& middle, float radius, float hp)
{
    Car* c = this->Unit(id); if (!c) return; c->order = 5; c->roam = true; c->way.clear(); c->there = false; c->middle = middle; c->arena = radius; c->hp = hp; c->foe = -1; c->pick_t = 0.f; c->reverse = 0.f; c->body->takeHardestHit();
}

float Traffic::UnitHp(int id) const { Car const* c = this->Unit(id); return c ? c->hp : 0.f; }

/// The front wheels turn towards `to`; want < 0 = backwards
void Traffic::Steer(Car& c, Vector3 const& to, float want, float pull, float dt)
{
    Vector3 h = to - c.pos; h.y = 0.f; const float far_ = std::max(1.f, h.length()), aim = std::remainder(std::atan2(-h.z, h.x) - c.yaw, Math::TWO_PI), bend = Math::Clamp(2.f * std::sin(Math::Clamp(aim, -1.35f, 1.35f)) / std::max(far_, c.len * 1.6f), -0.19f, 0.19f);
    if (want > 0.f) want = std::min(want, std::sqrt(9.f / std::max(0.003f, std::abs(bend))));
    const float a = want > c.v ? std::min((want - c.v) * 2.5f, pull * std::max(0.10f, 1.f - std::pow(std::max(0.f, c.v) / std::max(4.f, c.top * 1.08f), 1.6f))) : std::max((want - c.v) * 2.5f, -9.f);
    c.v += a * dt; if (std::abs(c.v) < 0.1f && std::abs(want) < 0.1f) c.v = 0.f; c.brake = a; c.yaw = std::remainder(c.yaw + (want < 0.f ? -bend : bend) * std::abs(c.v) * dt, Math::TWO_PI);
    const Vector3 d(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); c.pos += d * (c.v * dt); this->Stand(c, dt);
}

void Traffic::Follow(Car& c, float dt)
{
    const float reach = 6.f + 0.45f * c.v; while (c.path_at + 1 < (int)c.path.size() && Vector2(c.path[c.path_at].x - c.pos.x, c.path[c.path_at].z - c.pos.z).length() < reach) c.path_at++;
    const Vector3 end = c.path.back(); float left = std::hypot(end.x - c.pos.x, end.z - c.pos.z); const Vector3 d(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); if (c.path_at + 1 >= (int)c.path.size() && (end - c.pos).dotProduct(d) < 1.f) { left = 0.f; c.there = true; }
    this->Steer(c, c.path[c.path_at], c.there ? 0.f : std::min(c.top, std::sqrt(std::max(0.f, 2.f * 5.5f * (left - 1.f)))), c.pull, dt);
}

void Traffic::Brawl(Car& c, int index, float dt)
{
    if (c.hp <= 0.f) { c.there = true; c.v = 0.f; this->Stand(c, dt); return; }
    if (c.firm_t > 0.f) { c.firm_t -= dt; if (c.firm_t <= 0.f) c.body->setFirm(1.6f); }
    // who next? Whoever is close, not going anywhere fast, and shows a side
    c.pick_t -= dt; if (c.pick_t <= 0.f)
    {
        c.pick_t = 1.6f + 0.2f * (index % 5); float best = 1e9f; c.foe = -1; const Vector3 dir(std::cos(c.yaw), 0.f, -std::sin(c.yaw));
        for (int k = 0; k < (int)m_obstacles.size(); k++)
        {
            Obstacle const& o = m_obstacles[k]; if (o.car == index || o.car == -1 || o.half_length < 1.f) continue; if (o.car >= 0 && (m_cars[o.car].order != 5 || m_cars[o.car].hp <= 0.f)) continue; Vector3 to = o.at - c.pos; to.y = 0.f; const float d = to.length();
            if (Vector2(o.at.x - c.middle.x, o.at.z - c.middle.z).length() > c.arena + 6.f) continue; const float ahead = to.dotProduct(dir) / std::max(1.f, d), cost = d * (1.6f - 0.6f * ahead) + 6.f * std::abs((float)((index * 7 + k * 13 + (int)(c.hp * 3.f)) % 9) / 9.f) + (o.car == -2 ? -2.f : 0.f); if (cost < best) { best = cost; c.foe = o.car; }
        }
    }
    Vector3 to = c.middle; float want = c.top * 0.5f; for (Obstacle const& o : m_obstacles) if (c.foe != -1 && o.car == c.foe) { to = o.at + o.vel * 0.35f; want = c.top; }
    const Vector3 dir(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); Vector3 h = to - c.pos; h.y = 0.f; const float d = h.length(), ahead = h.dotProduct(dir) / std::max(0.5f, d);
    // the wall, or a foe behind: back up and come round
    const Vector3 nose = c.pos + dir * (c.len + 2.5f + std::max(0.f, c.v) * 0.5f); const bool wall = Vector2(nose.x - c.middle.x, nose.z - c.middle.z).length() > c.arena; if (c.reverse > 0.f) c.reverse -= dt;
    if (c.reverse <= 0.f && ((wall && (c.middle - c.pos).dotProduct(dir) < 0.f) || (ahead < 0.1f && d < 11.f))) c.reverse = 1.2f + 0.15f * (index % 4);
    const Vector3 tail = c.pos - dir * (c.len + 2.f); if (c.reverse > 0.f && Vector2(tail.x - c.middle.x, tail.z - c.middle.z).length() > c.arena) c.reverse = 0.f;
    if (c.reverse > 0.f) this->Steer(c, to, -5.5f, c.pull, dt); else this->Steer(c, to, wall ? std::min(want, 5.f) : want, c.pull, dt);
}

// ---------------------------------------------------------------- parked cars, see Parked.cpp

void Traffic::DriveOff(std::string const& model, int colour, Vector3 const& at, float yaw, std::vector<Vector3> const& way, float back)
{
    const int k = ModelOf(model); if (k < 0 || way.empty()) return; Car c; this->Character_(c, 0.f); c.style = 1; c.roam = true; c.order = 7; this->Dress(c, k, at, colour); if (!c.body) return;
    c.yaw = yaw; c.pos = at; c.dir = Vector3(std::cos(yaw), 0.f, -std::sin(yaw)); c.path = way; c.path_at = 0; c.reverse = back; c.top = 5.f; c.pull = 2.2f; m_cars.push_back(c); this->Stand(m_cars.back(), 0.f);
}

int Traffic::Leaving() const { int n = 0; for (Car const& c : m_cars) n += c.order == 7 && c.crashed < 0.f; return n; }
bool Traffic::CarAt(Vector3 const& at, float r) const { for (Car const& c : m_cars) if (!c.gone && c.body && Flat(c.pos, at) < r && std::abs(c.pos.y - at.y) < 3.f) return true; return false; }

/// Out of the parking place: backwards round the corner if need be, a look at the road, and off
void Traffic::PullOut(Car& c, int index, float dt)
{
    c.stood += dt; const Vector3 d(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); const Vector3 to = c.path[c.path_at]; const float aim = std::remainder(std::atan2(-(to.z - c.pos.z), to.x - c.pos.x) - c.yaw, Math::TWO_PI);
    auto clear = [&](float way) { for (Obstacle const& o : m_obstacles) { if (o.car == index) continue; const Vector3 e = o.at - c.pos; const float a = e.dotProduct(d) * way, s = std::abs(e.x * -d.z + e.z * d.x); if (std::abs(e.y) < 3.f && a > 0.f && a < c.len + o.half_length + 1.6f && s < c.wid + std::max(o.half_width, .5f) + .35f) return false; } return true; };
    if (c.stood < 1.6f) { c.v = 0.f; c.brake = 1.f; this->Stand(c, dt); return; }                    // seat belt, key, a look over the shoulder
    if (c.reverse > 0.f)
    {
        const float want = clear(-1.f) ? -1.9f : 0.f; c.v += Math::Clamp((want - c.v) * 2.5f, -1.4f, 3.f) * dt; c.brake = -.5f; const float went = std::abs(c.v) * dt; c.reverse -= went; if (c.reverse < 4.6f) c.yaw = std::remainder(c.yaw + Math::Clamp(aim, -1.f, 1.f) * went / 4.2f, Math::TWO_PI);
        c.pos += Vector3(std::cos(c.yaw), 0.f, -std::sin(c.yaw)) * (c.v * dt); this->Stand(c, dt); return;
    }
    const float far_ = std::hypot(to.x - c.pos.x, to.z - c.pos.z); if (far_ < 3.8f || (far_ < 9.f && std::abs(aim) > 1.5f)) { if (c.path_at + 1 < (int)c.path.size()) c.path_at++; }
    float want = c.top; if (!clear(1.f)) want = 0.f; if (c.path_at == 0 && far_ > 4.5f && far_ < 10.f && c.wait < 14.f && this->IsComing(to, 3.5f)) { want = 0.f; c.wait += dt; }
    if (c.v < 0.f && want >= 0.f) { c.v = std::min(0.f, c.v + 4.f * dt); c.brake = -2.f; this->Stand(c, dt); if (c.v < 0.f) return; }
    this->Steer(c, c.path[c.path_at], want, c.pull, dt);
    // on the lane, and pointing along it?
    Vector3 p, dir; unsigned l; float s; if (c.path_at == 0 && c.stood < 40.f) return; if (this->NearestLane(c.pos, p, dir, l, s) < 0.f) return; const Vector3 now(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); float best = 5.f; View w;
    const int cx = (int)std::floor(c.pos.x / 128.f), cz = (int)std::floor(c.pos.z / 128.f);
    for (int x = cx - 1; x <= cx + 1; x++) for (int z = cz - 1; z <= cz + 1; z++) { auto cell = m_grid.find(x * 4096 + z); if (cell == m_grid.end()) continue; for (auto const& e : cell->second) { Lane const& n = m_lanes[e.first]; if (n.ends) continue; float off; Vector3 u; const float at = this->OnLane(n, c.pos, off, u); if (at < .5f || at > n.length - 3.f || u.dotProduct(now) < .88f || std::abs(off) > 2.6f) continue; const float cost = std::abs(off); if (cost < best) { best = cost; w.lane = (int)e.first; w.s = at; w.off = off; } } }
    if (w.lane < 0) { if (c.stood > 90.f) { c.crashed = 0.f; if (std::getenv("RIGIT_ERRANDS")) LOG("[RigIt|Parked] gave up"); } return; }
    const float v = c.v; c.roam = false; c.order = 0; c.path.clear(); c.path_at = 0; c.stood = c.wait = 0.f; this->GetOver(c, w); m_told[0]--; c.v = v; if (std::getenv("RIGIT_ERRANDS")) LOG("[RigIt|Parked] on the road");
}

// ---------------------------------------------------------------- and the other way round: somebody comes home

bool Traffic::LanePoint(unsigned lane, float s, Vector3& p, Vector3& dir) const
{
    if (lane >= m_lanes.size() || s < 0.f) return false; Lane const& l = m_lanes[lane];
    for (size_t i = 0; i + 1 < l.p.size(); i++) { const Vector3 u = l.p[i + 1] - l.p[i]; const float n = u.length(); if (n < .01f) continue; if (s <= n) { dir = u / n; p = l.p[i] + dir * s; return true; } s -= n; } return false;
}

int Traffic::Visitor(unsigned lane, float s, std::string& model, int& colour) const
{
    Car const* best = nullptr; float cost = 1e9f; Vector3 goal, dir; if (!this->LanePoint(lane, s, goal, dir)) return 0;
    for (Car const& c : m_cars)
    {
        if (c.role || c.net >= 0 || c.gone || c.crashed >= 0.f || c.roam || c.order || c.visit || c.passing || c.changing || !c.body || c.at >= (int)c.way.size() || !Common(c.shape)) continue;
        Piece const& on = c.way[c.at]; if (on.lane >= 0 && m_lanes[on.lane].ends) continue; if (on.lane < 0 || on.length - c.s < 25.f) { if (on.lane != (int)lane) continue; } const float d = Flat(c.pos, goal); if (d < 45.f || d > 260.f) continue;
        float trip; if (on.lane == (int)lane && s > c.s) { trip = s - c.s; if (trip < 45.f) continue; } else { std::deque<unsigned> way; if (on.lane == (int)lane || on.length - c.s < 25.f || !this->Plan((unsigned)on.lane, lane, way, false) || way.size() > 9) continue; trip = on.length - c.s + s; for (unsigned k : way) if (k != lane) trip += m_lanes[k].length; }
        if (trip > 420.f) continue; if (trip < cost) { cost = trip; best = &c; }
    }
    if (!best) return 0; model = NameOf(best->shape); colour = best->col; return best->body->getId();
}

bool Traffic::Visit(int id, unsigned lane, float s, std::vector<Stand_> const& in)
{
    for (Car& c : m_cars)
    {
        if (!c.body || c.gone || c.net >= 0 || c.role || c.roam || c.crashed >= 0.f || c.body->getId() != id || in.size() < 4) continue; const int on = c.way[c.at].lane; if (on < 0) return false;
        std::deque<unsigned> way; const bool here = on == (int)lane && s > c.s; if (!here && !this->Plan((unsigned)on, lane, way, false)) return false; while ((int)c.way.size() > c.at + 1) c.way.pop_back();
        c.route = way; c.goal_lane = (int)lane; c.goal_s = s; c.in = in; c.visit = true; c.there = false; c.want = 0; this->Extend(c); return c.visit;
    }
    return false;
}

int Traffic::VisitState(int id) const { for (Car const& c : m_cars) if (c.body && !c.gone && c.net < 0 && c.body->getId() == id) return c.crashed >= 0.f || !c.visit ? -1 : c.order != 8 ? 1 : c.there ? 3 : 2; return -1; }
void Traffic::EndVisit(int id, bool gone)
{
    for (Car& c : m_cars) if (c.body && !c.gone && c.net < 0 && !c.role && c.body->getId() == id)
    {
        if (gone) { this->Quiet(c); if (!c.body->isRemoved()) App::GetGameContext()->GetActorManager()->GetLooseItems().Remove(id); c.body = nullptr; c.gone = true; } else if (c.order != 8) { c.visit = false; c.goal_lane = -1; c.route.clear(); } return;
    }
}

/// Off the road and into the parking place, the way Parked::WayIn() found. Whoever stands in it is waited for
void Traffic::PullIn(Car& c, int index, float dt)
{
    const float all = (c.in.size() - 1) * STEP_IN; const Vector3 d(std::cos(c.yaw), 0.f, -std::sin(c.yaw)); bool clear = true;
    auto pose = [&](float s, Vector3& p, float& yaw) { const float f = Math::Clamp(s, 0.f, all) / STEP_IN; const size_t i = std::min((size_t)f, c.in.size() - 2); const float t = f - i; p = c.in[i].at + (c.in[i + 1].at - c.in[i].at) * t; yaw = c.in[i].yaw + std::remainder(c.in[i + 1].yaw - c.in[i].yaw, Math::TWO_PI) * t; };
    for (float a = 0.f; a < 4.5f && clear; a += 1.f)
    {
        Vector3 p; float yaw; pose(c.in_s + a, p, yaw); const Vector3 n(std::cos(yaw), 0.f, -std::sin(yaw));
        for (Obstacle const& o : m_obstacles) { if (o.car == index) continue; const Vector3 e = o.at - p; if (std::abs(e.y) > 3.f) continue; const float along = e.dotProduct(n), side = std::abs(e.x * n.z - e.z * n.x); if (along > 0.f && along < c.len + std::max(.5f, o.half_length) + .6f && side < c.wid + std::max(o.half_width, .4f) + .2f) { clear = false; break; } }
    }
    const float left = all - c.in_s, want = c.there || !clear ? 0.f : std::min(3.3f, std::sqrt(std::max(.02f, 2.f * 1.1f * left))), a = Math::Clamp((want - c.v) * 3.f, -4.5f, 1.4f); c.v = std::max(0.f, c.v + a * dt); if (want == 0.f && c.v < .06f) c.v = 0.f; c.brake = want == 0.f ? -1.f : a;
    c.in_s = std::min(all, c.in_s + c.v * dt); if (all - c.in_s < .03f) { c.there = true; c.v = 0.f; c.brake = -1.f; } c.stood = clear || c.there ? 0.f : c.stood + dt;
    Vector3 p; float yaw; pose(c.in_s, p, yaw); const float k = std::max(0.f, 1.f - c.in_s / 4.f), e = k * k * (3.f - 2.f * k); c.pos.x = p.x + c.in_x * e; c.pos.z = p.z + c.in_z * e; c.pos.y += Math::Clamp(p.y - c.pos.y, -.6f, .6f); c.yaw = std::remainder(yaw + c.in_yaw * e, Math::TWO_PI); this->Stand(c, dt); (void)d;
}

/// Somebody hit it, and for a moment it was a loose thing. On its wheels and not finished yet? Then on it goes
bool Traffic::CarryOn(Car& c)
{
    if (!c.body || c.role || c.net >= 0) return false; c.knock = std::max(c.knock, c.body->takeHardestHit());
    if (c.crashed < (c.knock < 1.2f ? 2.f : c.knock < 4.f ? 5.f : 11.f) || c.knock > 8.f || c.body->getVelocity().length() > 0.3f) return false;
    const Quaternion q = c.body->getRotation(); const Vector3 d = q * Vector3::UNIT_X, at = c.body->getPosition(), front = at + d * 3.f; if ((q * Vector3::UNIT_Y).y < 0.94f) return false;
    // the lane that goes his way, if one is still under him
    float best = 5.f; View w; Vector3 way; const int cx = (int)std::floor(front.x / 128.f), cz = (int)std::floor(front.z / 128.f);
    for (int x = cx - 1; x <= cx + 1; x++) for (int z = cz - 1; z <= cz + 1; z++) { auto cell = m_grid.find(x * 4096 + z); if (cell == m_grid.end()) continue; for (auto const& e : cell->second)
    {
        Lane const& n = m_lanes[e.first]; if (n.ends || n.p[e.second].distance(at) > 140.f) continue; float off; Vector3 u; const float s = this->OnLane(n, at, off, u); if (s < 0.5f || s > n.length - 3.f || std::abs(off) > 3.6f || u.dotProduct(d) < 0.6f) continue;
        const Vector3 a = n.p[e.second]; if (std::abs(a.y - at.y) > 12.f) continue; const float cost = std::abs(off) + 3.f * (1.f - u.dotProduct(d)); if (cost < best) { best = cost; w.lane = (int)e.first; w.s = s; w.off = off; way = u; }
    } }
    if (w.lane < 0) return false;
    if (c.order == 8) { c.order = 0; c.roam = false; } c.visit = false; c.goal_lane = -1; c.there = false; this->GetOver(c, w); m_told[0]--; c.changing = false; c.askew = std::remainder(std::atan2(-d.z, d.x) - std::atan2(-way.z, way.x), Math::TWO_PI); c.v = 0.f; c.crashed = -1.f; c.stood = c.wait = c.knock = 0.f; c.passing = 0; c.cleared_node = -1; c.firm_t = 2.5f; c.body->setFirm(3.f);
    if (std::getenv("RIGIT_TRAFFIC_LOG")) LOG("[RigIt|Traffic] carries on: " + TOSTRING(c.body->getId()) + " off " + TOSTRING(w.off) + " askew " + TOSTRING(c.askew));
    return true;
}

bool Traffic::BackUp(Car& c)
{
    if (!c.body) return false;
    if (c.order == 2)                                        // the police: a bump, a push, a spin, and he is after you again. Only on its roof, or after a really hard one, is it over
    {
        const float hit = c.body->takeHardestHit(); if (hit > 3.f) c.hp -= hit; const Quaternion q = c.body->getRotation(); const Vector3 d = q * Vector3::UNIT_X, up = q * Vector3::UNIT_Y, u = c.body->getVelocity(); if (c.hp <= 0.f) return false; if (up.y < 0.75f) { if (c.crashed > 5.f) c.hp = 0.f; return false; }
        const float ahead = u.dotProduct(d), aside = (u - d * ahead).length(); if (c.crashed < 0.25f || (aside > 2.2f && c.crashed < 2.f) || (ahead < -3.f && c.crashed < 2.f)) return false;
        c.yaw = std::atan2(-d.z, d.x); c.pos = c.body->getPosition(); c.pos.y = Ground(c.pos.x, c.pos.y, c.pos.z); c.v = Math::Clamp(ahead, 0.f, c.top); c.crashed = -1.f; c.crumb = -1; c.hunt_t = 0.f; c.push_t = 5.f; c.firm_t = 1.5f; c.body->setFirm(8.f); this->Stand(c, 0.f); return true;
    }
    const float hit = c.body->takeHardestHit(); if (hit > 0.4f) c.hp -= hit; const Vector3 up = c.body->getRotation() * Vector3::UNIT_Y; if (c.hp <= 0.f || c.crashed < 0.55f) return false; if (up.y < 0.7f) { if (c.crashed > 6.f) c.hp = 0.f; return false; }
    if (c.body->getVelocity().length() > 3.5f && c.crashed < 2.5f) return false;
    const Vector3 d = c.body->getRotation() * Vector3::UNIT_X; c.yaw = std::atan2(-d.z, d.x); c.pos = c.body->getPosition(); c.pos.y = Ground(c.pos.x, c.pos.y, c.pos.z); c.v = 0.f; c.crashed = -1.f; c.reverse = c.reverse > 0.f ? 0.f : 1.1f; c.firm_t = 1.3f; c.body->setFirm(7.f);      // whoever leans on it does not stop it from getting away
    c.pick_t = 0.f; this->Stand(c, 0.f); return true;
}

void Traffic::Quiet(Car& c) { if (c.siren) { c.siren->stop(); c.siren = SoundScriptInstancePtr(); } c.siren_mode = 0; }

/// Where the player has been, for those behind him; and the sirens
void Traffic::Units(ActorPtr const& mine, Vector3 const& me, float dt)
{
    m_trail_v = mine ? std::hypot(mine->ar_nodes[0].Velocity.x, mine->ar_nodes[0].Velocity.z) : 0.f;
    if (m_trail.empty() || m_trail.back().distance(me) > 2.f) { if (!m_trail.empty() && m_trail.back().distance(me) > 60.f) { m_trail_base += (long)m_trail.size(); m_trail.clear(); } m_trail.push_back(me); while (m_trail.size() > 320) { m_trail.pop_front(); m_trail_base++; } }
    m_blaring.clear(); if (!App::GetSoundScriptManager() || App::GetSoundScriptManager()->isDisabled()) { for (int i = 0; i < (int)m_cars.size(); i++) if ((m_cars[i].role || m_cars[i].net >= 0) && m_cars[i].lights >= 2 && m_cars[i].crashed < 0.f) m_blaring.push_back(i); return; }
    std::vector<std::pair<float, int>> loud;
    for (int i = 0; i < (int)m_cars.size(); i++) { Car& c = m_cars[i]; if (!c.role && c.net < 0) continue; if (c.lights >= 2 && c.crashed < 0.f && c.body) { m_blaring.push_back(i); loud.push_back({ c.pos.squaredDistance(m_eye), i }); } else if (c.siren) this->Quiet(c); }
    std::sort(loud.begin(), loud.end());
    for (size_t k = 0; k < loud.size(); k++)
    {
        Car& c = m_cars[loud[k].second]; if (k > 2 || loud[k].first > 420.f * 420.f) { if (c.siren) this->Quiet(c); continue; } const bool fire = c.len > 4.f; const int mode = fire ? 4 : c.wid > 1.1f ? 5 : c.lights;      // the wide one is the ambulance
        if (!c.siren || c.siren_mode != mode) { this->Quiet(c); c.siren = App::GetSoundScriptManager()->createInstance(mode == 4 ? "rigit/siren_fire" : mode == 5 ? "rigit/siren_hilo" : mode == 3 ? "rigit/siren_yelp" : "rigit/siren_wail", SoundScriptInstance::ACTOR_ID_TERRAIN_OBJECT); c.siren_mode = mode; if (c.siren) { c.siren->setGain(0.8f); c.siren->setPosition(c.pos); c.siren->start(); } }
        // loud beside you, and a few blocks away hardly there
        if (c.siren) { const float d = std::sqrt(loud[k].first), near_ = Math::Clamp(1.f - d / 420.f, 0.f, 1.f); c.siren->setPosition(c.pos + Vector3(0.f, 1.5f, 0.f)); c.siren->setGain(0.72f * near_ * near_); }
    }
    (void)dt;
}

/// Somebody comes with a siren. Everybody hears it from far away, from behind and from the front, also when he is stuck behind you
int Traffic::MakeWay(Car const& c, float& how_far) const
{
    int way = 0; how_far = 1e4f; if (c.role) return 0;
    for (int i : m_blaring)
    {
        Car const& u = m_cars[i]; if (u.there && u.order == 1) continue; const Vector3 to = u.pos - c.pos; const float d = std::hypot(to.x, to.z); if (std::abs(to.y) > 9.f || d > 170.f) continue;
        const float ahead = to.dotProduct(c.dir), same = u.dir.dotProduct(c.dir), right = to.x * -c.dir.z + to.z * c.dir.x, in = 14.f + d * 0.16f; if (std::abs(right) > in) continue;
        if (same > 0.4f ? (ahead < 9.f && ahead > -40.f - u.v * 5.5f) : same < -0.5f ? (ahead > -6.f && ahead < 30.f + u.v * 3.f && std::abs(right) < 13.f) : false) { if (d < how_far) { how_far = d; way = same > 0.4f && d < 45.f && right > 2.6f ? 2 : 1; } }
    }
    return way;
}

bool Traffic::SirenAt(Vector3 const& junction, Car const& c) const
{
    for (int i : m_blaring)
    {
        Car const& u = m_cars[i]; if (&u == &c || (u.there && u.order == 1)) continue; Vector3 to = junction - u.pos; if (std::abs(to.y) > 9.f) continue; to.y = 0.f; const float d = to.length();
        if (d < 14.f || (d < 45.f + u.v * 4.5f && to.dotProduct(u.dir) > 0.86f * d)) return true;
    }
    return false;
}

bool Traffic::Alongside(Car const& c, int index, float shift) const
{
    const Vector3 right(-c.dir.z, 0.f, c.dir.x);
    for (Obstacle const& o : m_obstacles) { if (o.car == index) continue; const Vector3 to = o.at - c.pos; const float a = to.dotProduct(c.dir), s = to.dotProduct(right) + c.shift - shift; if (std::abs(to.y) < 4.f && a > -(c.len + o.half_length + 1.5f) && a < c.len + o.half_length + 9.f && std::abs(s) < o.half_width + c.wid + 0.45f) return true; }
    return false;
}
