/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: vehicles are solid to whoever is on foot. One that comes at him takes him along, faster than a jog it throws him off his feet;
/// one he stands on carries him. Only his own game decides that, whoever drives: a friend's vehicle is placed from pictures here, so how fast
/// it comes is measured from where it was a moment ago. What it does to his health is up to the script, see getPersonHit().

#include "Character.h"

#include "Actor.h"
#include "ActorManager.h"
#include "Application.h"
#include "Collisions.h"
#include "GameContext.h"
#include "Terrain.h"

#include <algorithm>
#include <cmath>

using namespace Ogre;
using namespace RoR;

namespace {

const float ROOM = 0.25f, TIGHT = 0.08f;    // from the middle of a person to the metal; and between a vehicle and a wall
const float STEP = 0.42f;                   // what he steps up onto. Everything higher takes a jump
const float BEND = 1.0f;                    // a vehicle held up higher than this can be walked under
const float HARM = 2.2f, FALL = 3.6f;       // metres per second: 5 mph hurts, 8 mph throws him over
const float CUT = 0.15f;                    // the vehicle is looked at in slices as long as this

/// How a vehicle stands, seen from above: x to its back, z to its left, y straight up however it leans
struct Stand
{
    Vector3 o, x, z, vel; float yaw;
    explicit Stand(ActorPtr const& a)
    {
        const node_t& p = a->ar_nodes[a->ar_main_camera_node_pos]; const node_t& d = a->ar_nodes[a->ar_main_camera_node_dir]; const node_t& r = a->ar_nodes[a->ar_main_camera_node_roll];
        o = p.AbsPosition; x = d.AbsPosition - o; x.y = 0.f;
        if (x.squaredLength() < 0.01f) { const Vector3 side = r.AbsPosition - o; x = Vector3(side.z, 0.f, -side.x); } // on its nose
        if (x.squaredLength() < 1e-6f) x = Vector3::UNIT_X;
        x.normalise(); z = x.crossProduct(Vector3::UNIT_Y); yaw = std::atan2(x.z, x.x); vel = (p.Velocity + d.Velocity + r.Velocity) / 3.f;
    }
    Vector3 In(Vector3 p) const { p -= o; return Vector3(p.dotProduct(x), p.y, p.dotProduct(z)); }
    Vector3 Out(Vector3 const& l) const { return o + x * l.x + z * l.z + Vector3(0.f, l.y, 0.f); }
};

/// A stretch of a vehicle that is in his way, seen from above
struct Plan { float x0, x1, z0, z1; };

/// The lift has its own rules (its arms are stepped over), and a bare frame is nothing to run into
bool IsSolid(ActorPtr const& a) { return a->ar_state != ActorState::DISPOSED && a->ar_state != ActorState::NETWORKED_HIDDEN && a->ar_num_collcabs > 0 && a->ar_num_nodes > 0 && a->ar_filename.find("rigit_lift") == std::string::npos; }
bool IsClose(ActorPtr const& a, Vector3 const& p) { return a->ar_nodes[a->ar_main_camera_node_pos].AbsPosition.squaredDistance(p) < 14.f * 14.f; }

/// A body one walks into through its doors (rigit/tools/trailer/box.py)
bool IsRoom(ActorPtr const& a) { return a->ar_filename.find("rigit_haul_box") != std::string::npos; }
/// One of its walls, as a thin stretch of its own. A slanted one comes in pieces
void AddWall(Vector3 const* p, std::vector<Plan>& out)
{
    const bool across = std::max({ p[0].x, p[1].x, p[2].x }) - std::min({ p[0].x, p[1].x, p[2].x }) < std::max({ p[0].z, p[1].z, p[2].z }) - std::min({ p[0].z, p[1].z, p[2].z });
    Vector3 a = p[0], b = p[0]; for (int i = 1; i < 3; i++) { if (across ? p[i].z < a.z : p[i].x < a.x) a = p[i]; if (across ? p[i].z > b.z : p[i].x > b.x) b = p[i]; }
    const int n = std::abs(a.x - b.x) > 0.15f && std::abs(a.z - b.z) > 0.15f ? 5 : 1;
    for (int i = 0; i < n; i++) { const Vector3 c = a + (b - a) * ((float)i / n), d = a + (b - a) * ((i + 1.f) / n); out.push_back({ std::min(c.x, d.x), std::max(c.x, d.x), std::min(c.z, d.z), std::max(c.z, d.z) }); }
}

/// What of it blocks somebody whose feet are at this height, from the panels it has right now: not the bed he stands on, but the cab in front of it
void Measure(ActorPtr const& a, Stand const& s, float feet, float step, std::vector<Plan>& out)
{
    struct Slice { float top = -99.f, wall = -99.f, low = 99.f, z0 = 99.f, z1 = -99.f; };
    static std::vector<Vector3> tri; static std::vector<Slice> cut; tri.clear(); out.clear(); float lo = 1e9f, hi = -1e9f;
    for (int i = 0; i < a->ar_num_collcabs; i++)
    {
        if (a->rigitMuted(i)) continue; const int t = a->ar_collcabs[i] * 3;
        for (int k = 0; k < 3; k++) { tri.push_back(s.In(a->ar_nodes[a->ar_cabs[t + k]].AbsPosition)); lo = std::min(lo, tri.back().x); hi = std::max(hi, tri.back().x); }
    }
    if (IsRoom(a)) // walls stand for themselves, the roof is over his head, the floor and the step are left: each just as big as it is
    {
        for (size_t t = 0; t < tri.size(); t += 3)
        {
            const Vector3* p = &tri[t]; const Vector3 n = (p[1] - p[0]).crossProduct(p[2] - p[0]); const float y0 = std::min({ p[0].y, p[1].y, p[2].y }), y1 = std::max({ p[0].y, p[1].y, p[2].y });
            if (y1 <= feet + step || y0 >= feet + BEND) continue; if (std::abs(n.y) < 0.5f * n.length()) { AddWall(p, out); continue; }
            const Plan f = { std::min({ p[0].x, p[1].x, p[2].x }), std::max({ p[0].x, p[1].x, p[2].x }), std::min({ p[0].z, p[1].z, p[2].z }), std::max({ p[0].z, p[1].z, p[2].z }) };
            if ((f.x1 - f.x0) * (f.z1 - f.z0) < std::abs(n.y) * 1.1f) out.push_back(f); // not where the nose narrows, its walls do there
        }
        for (int w = 0; w < a->ar_num_wheels; w++) { wheel_t const& wh = a->ar_wheels[w]; const Vector3 p = s.In(wh.wh_axis_node_0->AbsPosition), q = s.In(wh.wh_axis_node_1->AbsPosition); if (std::max(p.y, q.y) + wh.wh_radius > feet + step) out.push_back({ p.x - wh.wh_radius * 0.8f, p.x + wh.wh_radius * 0.8f, std::min(p.z, q.z), std::max(p.z, q.z) }); }
        return;
    }
    if (tri.empty()) return; const int n = std::min(200, (int)((hi - lo) / CUT) + 1); cut.assign(n, Slice());
    auto slice = [&](float x) { return Math::Clamp((int)((x - lo) / CUT), 0, n - 1); };
    for (size_t t = 0; t < tri.size(); t += 3)
    {
        Vector3 const& p = tri[t]; Vector3 const& q = tri[t + 1]; Vector3 const& r = tri[t + 2]; const Vector3 up = (q - p).crossProduct(r - p).normalisedCopy(); const bool flat = std::abs(up.y) > 0.5f;
        const float x0 = std::min({ p.x, q.x, r.x }), x1 = std::max({ p.x, q.x, r.x }), y0 = std::min({ p.y, q.y, r.y }), y1 = std::max({ p.y, q.y, r.y }), z0 = std::min({ p.z, q.z, r.z }), z1 = std::max({ p.z, q.z, r.z }), mid = (p.z + q.z + r.z) / 3.f;
        for (int i = slice(x0); i <= slice(x1); i++)
        {
            Slice& c = cut[i]; c.low = std::min(c.low, y0); c.wall = std::max(c.wall, y1); c.z0 = std::min(c.z0, z0); c.z1 = std::max(c.z1, z1);
            if (flat) { const float x = Math::Clamp(lo + (i + 0.5f) * CUT, x0, x1); c.top = std::max(c.top, Math::Clamp(p.y - (up.x * (x - p.x) + up.z * (mid - p.z)) / up.y, y0, y1)); }
        }
    }
    // wide wheels stand out from under the fenders
    for (int w = 0; w < a->ar_num_wheels; w++)
    {
        wheel_t const& wh = a->ar_wheels[w]; if (a->isWheelRemoved(w) || !wh.wh_axis_node_0 || !wh.wh_axis_node_1) continue;
        const Vector3 p = s.In(wh.wh_axis_node_0->AbsPosition), q = s.In(wh.wh_axis_node_1->AbsPosition), c = (p + q) * 0.5f; if (c.y + wh.wh_radius < feet + step || c.x < lo || c.x > hi) continue;
        for (int i = slice(c.x - wh.wh_radius * 0.8f); i <= slice(c.x + wh.wh_radius * 0.8f); i++) if (cut[i].z1 > cut[i].z0) { cut[i].z0 = std::min(cut[i].z0, std::max(cut[i].z0 - 0.3f, std::min(p.z, q.z))); cut[i].z1 = std::max(cut[i].z1, std::min(cut[i].z1 + 0.3f, std::max(p.z, q.z))); }
    }
    int gap = 99;
    for (int i = 0; i < n; i++)
    {
        Slice const& c = cut[i]; const float top = c.top > -99.f ? c.top : c.wall; if (c.z1 < c.z0 || feet > top - step || feet + BEND < c.low) { gap++; continue; }
        const float x0 = lo + i * CUT, x1 = std::min(hi, x0 + CUT);
        if (gap > 3) out.push_back({ x0, x1, c.z0, c.z1 }); else { Plan& p = out.back(); p.x1 = x1; p.z0 = std::min(p.z0, c.z0); p.z1 = std::max(p.z1, c.z1); } gap = 0;
    }
    // bumpers
    if (out.empty()) return; Plan& ahead = out.front(); Plan& behind = out.back(); const bool nose = ahead.x0 <= lo + 0.01f, tail = behind.x1 >= hi - 0.01f; const float mid = (ahead.z0 + ahead.z1) * 0.5f;
    for (int i = 0; i < a->ar_num_nodes; i++)
    {
        const Vector3 p = s.In(a->ar_nodes[i].AbsPosition); if (p.y < feet + 0.25f || p.y > feet + 1.2f || std::abs(p.z - mid) > 1.f) continue;
        if (nose && p.x < lo && p.x > lo - 0.3f) ahead.x0 = std::min(ahead.x0, p.x);
        if (tail && p.x > hi && p.x < hi + 0.3f) behind.x1 = std::max(behind.x1, p.x);
    }
}

bool Within(Plan const& p, float r, Vector3 const& l) { return l.x > p.x0 - r && l.x < p.x1 + r && l.z > p.z0 - r && l.z < p.z1 + r; }

/// Faces: 0 front, 1 back, 2 right, 3 left
int NearestFace(Plan const& p, Vector3 const& l) { const float d[4] = { l.x - p.x0, p.x1 - l.x, l.z - p.z0, p.z1 - l.z }; int f = 0; for (int i = 1; i < 4; i++) if (d[i] < d[f]) f = i; return f; }
Vector3 AtFace(Plan const& p, float r, int face, Vector3 l) { r += 0.004f; if (face == 0) l.x = p.x0 - r; else if (face == 1) l.x = p.x1 + r; else if (face == 2) l.z = p.z0 - r; else l.z = p.z1 + r; return l; }

/// Does the way from a to b end in it, or lead right through it (a fast one, a slow picture)? Through which face: -1 = he was in there already
bool Meets(Plan const& p, float r, Vector3 const& a, Vector3 const& b, int& face)
{
    const bool in_it = Within(p, r, b); face = -1; if (Within(p, r, a)) return in_it;
    const float lo[2] = { p.x0 - r, p.z0 - r }, hi[2] = { p.x1 + r, p.z1 + r }, s[2] = { a.x, a.z }, d[2] = { b.x - a.x, b.z - a.z }; float enter = 0.f, leave = 1.f;
    for (int i = 0; i < 2; i++)
    {
        if (std::abs(d[i]) < 1e-6f) { if (s[i] <= lo[i] || s[i] >= hi[i]) return false; continue; }
        float t0 = (lo[i] - s[i]) / d[i], t1 = (hi[i] - s[i]) / d[i]; if (t0 > t1) std::swap(t0, t1);
        if (t0 >= enter) { enter = t0; face = i * 2 + (d[i] > 0.f ? 0 : 1); } leave = std::min(leave, t1);
    }
    if (enter > leave || face < 0) return false; if (in_it) return true;
    return face < 2 ? b.z > lo[1] && b.z < hi[1] : b.x > lo[0] && b.x < hi[0]; // only across a corner: let him
}

Collisions* Walls() { return App::GetGameContext()->GetTerrain() ? App::GetGameContext()->GetTerrain()->GetCollisions() : nullptr; }
bool IsFree(Vector3 const& from, Vector3 const& to, float crouch)
{
    Collisions* walls = Walls(); Vector3 way = to - from; way.y = 0.f; const float len = way.length(); if (!walls || len < 1e-4f) return true; way *= (len + 0.1f) / len;
    for (float h : { 0.5f, 1.35f - 0.55f * crouch }) { const Vector3 p = from + Vector3(0.f, h, 0.f); if (walls->nearestTri(p, p + way) < 1.f) return false; }
    return true;
}

} // namespace

void Character::forgetVehicles() { m_met.clear(); m_on = -1; }

void Character::knockOver(Vector3 const& way, float speed)
{
    m_fling = way; m_fling.y = 0.f; const float len = m_fling.length(); if (len > 14.f) m_fling *= 14.f / len;
    m_character_v_speed = std::max(m_character_v_speed, Math::Clamp(0.2f + 0.15f * speed, 0.3f, 2.6f)); m_can_jump = false; m_on = -1;
    if (m_down <= 0.f) { m_down_t = 0.f; m_down_head = len > 0.1f ? m_fling * -1.f / m_fling.length() : Vector3(std::cos(m_character_rotation.valueRadians()), 0.f, std::sin(m_character_rotation.valueRadians())); }
    m_down = std::max(m_down, 1.f + 0.11f * std::min(speed, 20.f));
}

/// dt > 0: the vehicles have moved since he was at `from`. dt = 0: he has, they stand
void Character::meetVehicles(Vector3& position, Vector3 from, float dt)
{
    static std::vector<Plan> plans; auto& actors = App::GetGameContext()->GetActorManager()->GetActors();
    if (dt > 0.f)
    {
        m_hit_rest = std::max(0.f, m_hit_rest - dt);
        for (Met& m : m_met) for (ActorPtr& a : actors)
        {
            if (a->ar_instance_id != m.actor || !IsSolid(a)) continue; const Stand s(a); const Vector3 went = s.Out(m.at) - m.world; const float fast = went.length() / std::max(dt, 0.004f);
            if (fast > 80.f || (went.length() > 0.5f && s.vel.length() < fast * 0.2f)) { m.at = s.In(position); m.vel = Vector3::ZERO; if (m_on == m.actor) m_on = -1; continue; } // towed, spawned, put somewhere else
            m.vel += (went / std::max(dt, 0.004f) - m.vel) * (1.f - std::exp(-dt / 0.06f));
            if (m_on != m.actor) continue;
            position += went; from += went; m_character_rotation += Radian(std::remainder(s.yaw - m.yaw, Math::TWO_PI));
        }
    }
    for (int round = 0; round < 3; round++)
    {
        bool moved = false;
        for (ActorPtr& a : actors)
        {
            if (!IsSolid(a) || !IsClose(a, position)) continue; const Stand s(a); Met* m = nullptr; for (Met& q : m_met) if (q.actor == a->ar_instance_id) m = &q;
            Vector3 b = s.In(position), was = dt > 0.f ? (m ? m->at : b) : s.In(from); Vector3 vel = !m || m_on == a->ar_instance_id ? Vector3::ZERO : m->vel.squaredLength() > s.vel.squaredLength() ? m->vel : s.vel;
            if (a->ar_state == ActorState::NETWORKED_OK) { const float v = vel.length(), most = s.vel.length() * 1.15f + 0.3f; if (v > most) vel *= most / v; }      // a friend's: the picture may jump ahead when the game stutters, the speed his game sent doesn't
            const float reach = 0.6f + was.distance(b); const Vector3 lo = a->ar_bounding_box.getMinimum(), hi = a->ar_bounding_box.getMaximum(); if (position.x < lo.x - reach || position.x > hi.x + reach || position.z < lo.z - reach || position.z > hi.z + reach) continue;
            Measure(a, s, b.y, vel.length() > HARM ? 0.12f : STEP, plans);
            for (Plan const& p : plans)
            {
                int face; if (!Meets(p, ROOM, was, b, face)) continue; if (face < 0) face = NearestFace(p, b);
                const Vector3 out = face == 0 ? s.x * -1.f : face == 1 ? s.x : face == 2 ? s.z * -1.f : s.z; const float at_him = dt > 0.f ? vel.dotProduct(out) : 0.f, side = b.z < (p.z0 + p.z1) * 0.5f ? -1.f : 1.f;
                Vector3 to = AtFace(p, ROOM, face, b); if (at_him > 0.3f && face < 2) to.z += side * (0.3f + 0.25f * at_him) * dt; // he stumbles aside instead of being swept along for miles
                bool done = IsFree(position, s.Out(to), m_crouch);
                if (!done) // a wall behind him. He makes himself thin, or stays where he was, and only a vehicle that keeps coming squeezes him out to the side
                {
                    int f2; if (!Meets(p, TIGHT, was, b, f2)) continue; to = AtFace(p, TIGHT, face, b); done = IsFree(position, s.Out(to), m_crouch);
                    if (!done && dt <= 0.f && !Within(p, TIGHT, was)) { to = was; to.y = b.y; done = true; }
                    float best = 99.f; if (!done) for (int f = 0; f < 4; f++) { const Vector3 q = AtFace(p, TIGHT, f, b); const float d = q.distance(b); if (d < best && IsFree(position, s.Out(q), m_crouch)) { best = d; to = q; done = true; } }
                    if (!done) continue;
                }
                if (at_him > HARM)
                {
                    if (m_hit_rest <= 0.f) { m_hit = std::max(m_hit, at_him); m_hit_rest = 1.2f; }
                    if (at_him > FALL && m_down <= 0.f) this->knockOver(vel * 1.05f + (face < 2 ? s.z * side : out) * std::min(0.6f + 0.2f * at_him, 3.f), at_him);
                }
                if (m_down > 0.f) { const float slow = at_him - m_fling.dotProduct(out); if (slow > 0.f) m_fling += out * slow; }
                const Vector3 there = s.Out(to); const float shift = Vector2(there.x - position.x, there.z - position.z).length(); position.x = there.x; position.z = there.z;
                if (shift > 0.1f && Walls()) { const float ground = Walls()->getSurfaceHeightBelow(position.x, position.z, position.y + 0.8f); if (ground > position.y && ground < position.y + 0.8f) position.y = ground; }
                b = was = s.In(position); if (m && dt > 0.f) m->at = b; moved = true;
            }
        }
        if (!moved) break;
    }
}

/// Where he is now, seen from every vehicle around him
void Character::noteVehicles(Vector3 const& position)
{
    std::vector<Met> now;
    for (ActorPtr& a : App::GetGameContext()->GetActorManager()->GetActors())
    {
        if (!IsSolid(a) || !IsClose(a, position)) continue; const Stand s(a); Met n; n.actor = a->ar_instance_id; n.at = s.In(position); n.world = position; n.yaw = s.yaw; n.vel = Vector3::ZERO;
        for (Met const& m : m_met) if (m.actor == n.actor) n.vel = m.vel; now.push_back(n);
    }
    m_met.swap(now); if (m_on >= 0 && std::none_of(m_met.begin(), m_met.end(), [&](Met const& m) { return m.actor == m_on; })) m_on = -1;
}

/// He lands: off a vehicle that was moving he comes down as fast as it went
void Character::landed()
{
    if (m_on < 0) return; Vector3 vel = Vector3::ZERO; for (Met const& m : m_met) if (m.actor == m_on) vel = m.vel; m_on = -1; vel.y = 0.f; const float speed = vel.length();
    if (speed > FALL) { this->knockOver(vel * 0.8f, 1.f); m_hit = std::max(m_hit, speed * 0.6f); m_hit_rest = 1.2f; }
}

/// Off his feet: over in a third of a second, on his back for a while, and up again
void Character::lieAfterFall(Vector3 const& position, float dt)
{
    if (m_down <= 0.f) return; m_down_t += dt; if (m_fling.length() < 1.f && m_air_time < 0.15f) m_down -= dt; if (m_down_t > 7.f) m_down = 0.f;
    if (m_down <= 0.f) { m_down = 0.f; m_fling = Vector3::ZERO; m_lying = false; return; }
    float k = Math::Clamp(std::min(m_down_t / 0.32f, m_down / 0.5f), 0.f, 1.f); k = k * k * (3.f - 2.f * k); const Vector3 up = Vector3::UNIT_Y;
    m_lying = true; m_lie_pos = position - m_down_head * (1.62f * k) + up * (0.11f * k); m_lie_rot = Quaternion::Slerp(k, Quaternion(-m_character_rotation, up), Quaternion(up, m_down_head, up.crossProduct(m_down_head)), true);
}
