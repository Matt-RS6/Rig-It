/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: what the people of a town do when they aren't just walking, and what they notice. See People.h.
///
/// Everybody has something he is doing (Walker::doing) and a spot for it. Spots by a wall come from the doors of the shops: next to them, never in
/// front, and only where nothing stands between the spot and the sidewalk, so the straight way there and back is always free.

#include "People.h"

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Character.h"
#include "Collisions.h"
#include "Coop.h"
#include "GameContext.h"
#include "SoundScriptManager.h"
#include "Terrain.h"

#include <algorithm>
#include <cmath>
#include <fmt/format.h>

using namespace Ogre;
using namespace RoR;

static const float CELL = 64.f;
static int CellOf(float x, float z) { return (int)std::floor(x / CELL) * 8192 + (int)std::floor(z / CELL); }
static float Flat(Vector3 const& a, Vector3 const& b) { return std::hypot(a.x - b.x, a.z - b.z); }
static float YawTo(Vector3 const& from, Vector3 const& to) { return std::atan2(to.z - from.z, to.x - from.x); }
static Vector3 Ahead(float yaw) { return Vector3(std::cos(yaw), 0.f, std::sin(yaw)); }

// ---------------------------------------------------------------- how many, and where

float People::Busy(float walks) const
{
    // by the hour: a downtown is full at noon and after work, a village street is quiet by nightfall
    static const float HOUR[] = { 0.f, 5.f, 7.f, 9.f, 11.f, 12.5f, 14.5f, 16.5f, 18.5f, 20.5f, 22.5f, 24.f }, TOWN[] = { 0.16f, 0.08f, 0.50f, 0.85f, 1.05f, 1.25f, 0.95f, 1.05f, 1.25f, 1.05f, 0.45f, 0.16f }, VILLAGE[] = { 0.08f, 0.06f, 0.50f, 0.80f, 0.95f, 1.10f, 0.85f, 0.95f, 0.95f, 0.60f, 0.25f, 0.08f };
    int i = 0; while (i < 10 && m_hour >= HOUR[i + 1]) i++; const float f = Math::Clamp((m_hour - HOUR[i]) / (HOUR[i + 1] - HOUR[i]), 0.f, 1.f), town = Math::Clamp((walks - 3.f) / 9.f, 0.f, 1.f);
    const float a = TOWN[i] + (TOWN[i + 1] - TOWN[i]) * f, b = VILLAGE[i] + (VILLAGE[i + 1] - VILLAGE[i]) * f; float n = walks * (b + (a - b) * town);
    if (m_hour > 17.f || m_hour < 1.5f) for (Interiors::Entrance const& e : m_doors) if (e.tavern && Flat(e.at, m_spots_at) < 80.f) { n += 2.5f; break; } // somebody stands around outside
    return std::min(20.f, n);
}

bool People::Unseen(Vector3 const& p, Vector3 const& me, Vector3 const& eye, Vector3 const& look) const
{
    const float d = Flat(p, me); if (d < 16.f || d > 120.f) return false; for (Vector3 const& f : App::GetCoop()->Friends()) if (Flat(p, f) < 30.f) return false; if (d >= 85.f || (p - eye).normalisedCopy().dotProduct(look) <= 0.45f) return true;
    Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions(); return d > 28.f && land->nearestTri(eye, p + Vector3(0.f, 1.7f, 0.f)) < 0.96f && land->nearestTri(eye, p + Vector3(0.f, 0.7f, 0.f)) < 0.96f; // or behind a house
}

bool People::Somewhere(Vector3 const& me, Vector3 const& eye, Vector3 const& look, int& walk, float& s)
{
    for (int tries = 0; tries < 8; tries++)
    {
        const float a = this->Rnd(0.f, Math::TWO_PI), u = this->Rnd(0.f, 1.f), r = 18.f + 97.f * u * std::sqrt(u); auto cell = m_grid.find(CellOf(me.x + r * std::cos(a), me.z + r * std::sin(a))); if (cell == m_grid.end()) continue;
        const auto q = cell->second[this->Pick((int)cell->second.size())]; const Walk& w = m_walks[q.first]; const float at = this->Rnd(w.s[q.second], w.s[q.second + 1]); bool road = false; const Vector3 p = this->At(w, at, &road); if (road || !this->Unseen(p, me, eye, look)) continue; walk = (int)q.first; s = at; return true;
    }
    return false;
}

People::Walker& People::Add(Vector3 const& at, int walk, float s, float yaw)
{
    Walker k; k.walk = walk; k.s = s; k.dir = this->Pick(2) ? 1 : -1; k.side = k.side_to = this->Rnd(0.1f, 0.75f); k.pace = this->Rnd(1.05f, 1.6f); k.pos = at; k.yaw = yaw; k.next = this->Rnd(4.f, 40.f); if (m_named == 0) m_named = 1; k.number = m_named; k.look = this->Look();
    k.body.reset(new Person(fmt::format("Passer-by {}", m_named++))); k.body->SetLook(k.look); k.body->SetGlow(m_glow); m_people.push_back(std::move(k)); return m_people.back();
}

Vector3 People::Beside(int walk, float s, float out, float* yaw) const
{
    const Walk& w = m_walks[walk]; const Vector3 a = this->At(w, s); Vector3 f = this->At(w, s + 0.6f) - this->At(w, s - 0.6f); f.y = 0.f; if (f.normalise() < 0.01f) f = Vector3::UNIT_X; if (yaw) *yaw = std::atan2(f.z, f.x); return a + Vector3(-f.z, 0.f, f.x) * (w.out * out);
}

bool People::Free(Vector3 const& at, float room, int but) const
{
    for (Walker const& o : m_people) if (o.number != but && (Flat(o.pos, at) < room || (o.doing != WALK && Flat(o.spot, at) < room))) return false; for (Part const& a : m_cast) if (Flat(a.pos, at) < room) return false; return true;
}

bool People::MayStand(int walk, float s) const
{
    const Walk& w = m_walks[walk]; if (s < 5.f || s > w.s.back() - 5.f) return false; for (float o : { -4.f, 0.f, 4.f }) { bool road = false; this->At(w, s + o, &road); if (road) return false; }
    const Vector3 p = this->Beside(walk, s, 0.6f); for (Interiors::Entrance const& e : m_doors) { const Vector3 d = p - e.at; const float out = d.x * e.out.x + d.z * e.out.z; if (out > -1.f && out < 12.f && std::abs(d.x * e.out.z - d.z * e.out.x) < (e.kind == Interiors::ROLL || e.kind == Interiors::BARN ? e.half + 1.f : 1.15f)) return false; }
    Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions(); return std::abs(land->getSurfaceHeightBelow(p.x, p.z, p.y + 0.7f) - p.y) < 0.12f; // where a driveway crosses there is no sidewalk
}

/// Doors and what is next to them, seats in the taverns that are awake. A bit of it every frame, whenever you got somewhere else
void People::Surroundings(Vector3 const& me)
{
    Interiors const& rooms = App::GetGameContext()->GetActorManager()->GetInteriors(); Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions();
    if (Flat(me, m_spots_at) > 28.f) { m_spots_at = me; m_doors.clear(); rooms.Entrances(me, 125.f, m_doors); m_doors_todo = m_doors; m_spots_new.clear(); }
    for (int n = 0; n < 3 && !m_doors_todo.empty(); n++)
    {
        const Interiors::Entrance e = m_doors_todo.back(); m_doors_todo.pop_back(); if (m_doors_todo.empty()) n = 9; const bool shop = e.kind == Interiors::SHOPFRONT; if (!shop && e.kind != Interiors::SLIDE) continue; const Vector3 along(-e.out.z, 0.f, e.out.x); const float door = (e.at - e.mid).dotProduct(along);
        // the nearest sidewalk
        int walk = -1; float s = 0.f, best = 7.f; for (int x = -1; x < 2; x++) for (int z = -1; z < 2; z++) { auto cell = m_grid.find(CellOf(e.mid.x + x * CELL, e.mid.z + z * CELL)); if (cell == m_grid.end()) continue; for (auto& q : cell->second) { const Walk& w = m_walks[q.first]; const Vector3 a = w.p[q.second], v = w.p[q.second + 1] - a, d = e.mid - a; const float f = Math::Clamp((d.x * v.x + d.z * v.z) / std::max(1e-3f, v.x * v.x + v.z * v.z), 0.f, 1.f), l = Flat(a + v * f, e.mid); if (l < best) { best = l; walk = (int)q.first; s = w.s[q.second] + f * (w.s[q.second + 1] - w.s[q.second]); } } }
        if (walk < 0) continue; Vector3 f = this->At(m_walks[walk], s + 1.f) - this->At(m_walks[walk], s - 1.f); f.y = 0.f; f.normalise(); const float with_ = f.dotProduct(along) < 0.f ? -1.f : 1.f;
        for (int k = 0; k < 3; k++)
        {
            const bool window = k == 2; if (window && !shop) continue; const float x = window ? door * -0.55f + (door > 0.f ? -0.2f : 0.2f) - (std::abs(door) < 0.5f ? e.half * 0.55f : 0.f) : (e.half + 0.32f) * (k ? 1.f : -1.f); const Vector3 face = e.mid + along * x; bool clear = true;
            for (Interiors::Entrance const& o : m_doors) if (Flat(o.at, face) < (o.kind == Interiors::SHOPFRONT ? 1.35f : o.half + 0.9f)) { clear = false; break; } if (!clear) continue;
            const float s1 = s + x * with_; const Vector3 on = this->Beside(walk, s1, 0.5f); bool road = false; this->At(m_walks[walk], s1, &road); if (road || s1 < 1.f || s1 > m_walks[walk].s.back() - 1.f) continue; const Vector3 up(0.f, 1.15f, 0.f), from = face + e.out * 1.1f; Vector3 q = from; q.y = on.y;
            const float hit = land->nearestTri(q + up, q + up - e.out * 1.7f); if (hit >= 1.f || hit < 0.2f) continue; Vector3 at = q - e.out * (hit * 1.7f - (window ? 0.85f : 0.23f)); at.y = land->getSurfaceHeightBelow(at.x, at.z, on.y + 0.7f); if (std::abs(at.y - on.y) > 0.35f || this->Blocked(at + e.out * 0.1f, on)) continue;
            Spot p; p.at = at; p.yaw = window ? std::atan2(-e.out.z, -e.out.x) : std::atan2(e.out.z, e.out.x); p.walk = walk; p.s = s1; p.window = window; p.tavern = e.tavern; m_spots_new.push_back(p);
        }
        if (n == 9) m_spots.swap(m_spots_new);
    }
    if (m_doors.empty()) m_spots.clear();
}

/// Somebody with shoulders on his way from there to there
bool People::Blocked(Vector3 const& from, Vector3 const& to) const
{
    Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions(); Vector3 d = to - from; d.y = 0.f; if (d.normalise() < 0.05f) return false; const Vector3 r = Vector3(-d.z, 0.f, d.x) * 0.2f; for (float up : { 0.55f, 1.35f }) for (float s : { -1.f, 1.f }) { const Vector3 o = r * s + Vector3(0.f, up, 0.f); if (land->nearestTri(from + o, to + o) < 0.995f) return true; } return false;
}

bool People::Settle(Vector3 const& me, Vector3 const& eye, Vector3 const& look, int room_for)
{
    const bool evening = m_hour > 17.f || m_hour < 1.5f; const float r = this->Rnd(0.f, 1.f), wall = evening ? 0.42f : 0.30f; int walk = 0; float s = 0.f;
    if (r < wall && !m_spots.empty()) for (int tries = 0; tries < 14; tries++) // by a shop; in the evening first of all by the tavern
    {
        Spot const& p1 = m_spots[this->Pick((int)m_spots.size())], & p2 = m_spots[this->Pick((int)m_spots.size())]; Spot const& p = Flat(p1.at, me) < Flat(p2.at, me) ? p1 : p2; if ((evening && tries < 11 && !p.tavern) || (p.window && evening) || !this->Unseen(p.at, me, eye, look) || !this->Free(p.at, 1.f, 0)) continue;
        Walker& k = this->Add(p.at, p.walk, p.s, p.yaw); this->Stop(k, p.window ? WINDOW : LEAN, p.at, p.yaw, p.window ? this->Rnd(8.f, 25.f) : this->Rnd(35.f, 110.f), true); return true;
    }
    if (r < wall) return false;
    if (r > wall + 0.28f || !this->Somewhere(me, eye, look, walk, s) || !this->MayStand(walk, s)) return false;
    if (r < wall + 0.15f && room_for > 1)
    {
        if (!this->MayStand(walk, s + 1.f) || !this->Free(this->Beside(walk, s, 0.7f), 1.8f, 0)) return false; const int n = this->Add(this->Beside(walk, s, 0.7f), walk, s, 0.f).number; Walker& b = this->Add(this->Beside(walk, s + 1.f, 0.7f), walk, s + 1.f, 0.f); // the second one may move the first in memory
        for (Walker& a : m_people) if (a.number == n) this->Pair(a, b, this->Rnd(40.f, 120.f), true); return true;
    }
    float yaw = 0.f; const bool curb = r > wall + 0.22f; const Vector3 at = this->Beside(walk, s, curb ? -0.85f : 0.75f, &yaw); if (!this->Free(at, 1.f, 0)) return false; Walker& k = this->Add(at, walk, s, yaw); const float out = yaw + m_walks[walk].out * Math::HALF_PI;
    this->Stop(k, curb ? CURB : PHONE, at, curb ? out + Math::PI : out + Math::PI + this->Rnd(-1.f, 1.f), this->Rnd(20.f, 60.f), true); return true;
}

/// They come while nobody looks into the room, or only from across the street, and never walk through it
void People::Guests(Vector3 const& me, bool lead, int room_for)
{
    Interiors const& rooms = App::GetGameContext()->GetActorManager()->GetInteriors(); m_seats.clear(); rooms.GuestSeats(m_seats); int here = 0; for (Walker const& k : m_people) here += k.doing == SEAT;
    if (!lead || m_seats.empty() || here >= std::min(6, room_for)) return; const float h = m_hour; const bool meal = (h > 7.f && h < 9.5f) || (h > 11.5f && h < 13.5f) || (h > 17.f && h < 20.f);
    Interiors::GuestSeat const& g = m_seats[this->Pick((int)m_seats.size())]; const int most = std::max(1, (int)(Math::Clamp(App::rigit_people->getFloat(), 0.f, 1.f) * (g.tavern ? (h > 17.f || h < 1.f ? 5 : h > 11.f ? 2 : 0) : h < 6.f || h > 22.f ? 0 : meal ? 4 : 2) + 0.5f)); if ((g.tavern && h > 1.f && h < 11.f) || (!g.tavern && (h < 6.f || h > 22.f))) return;
    if (Flat(g.at, me) < (rooms.IsShown(g.unit) ? 26.f : 7.f)) return; int in = 0; for (Walker const& k : m_people) if (k.room == g.unit) { in++; if (Flat(k.pos, g.at) < 0.5f) return; } if (in >= most) return;
    const float chair = g.high ? 0.85f : 0.55f; Vector3 at = g.at; at.y -= g.high ? 0.76f : 0.46f; Walker& k = this->Add(at, 0, 0.f, g.yaw); k.room = g.unit; k.chair = chair; k.body->SetIndoors(true); k.body->SetGlow(0.35f); this->Stop(k, SEAT, at, g.yaw, 0.f, true); // whoever sits across from him is who he talks to
    for (Walker& o : m_people) if (o.room == k.room && o.number != k.number && !o.mate && Flat(o.pos, k.pos) < 1.7f && Flat(o.pos, k.pos) > 0.9f && Ahead(o.yaw).dotProduct(Ahead(k.yaw)) < -0.7f) { o.mate = k.number; k.mate = o.number; o.first = true; k.first = false; break; }
}

bool People::SeatTaken(Vector3 const& seat) const { for (Walker const& k : m_people) if (k.doing == SEAT && Flat(k.pos, seat) < 0.45f && std::abs(k.pos.y - seat.y) < 1.2f) return true; for (Ghost const& g : m_ghosts) if (g.pose >= 80 && Flat(g.pos, seat) < 0.45f) return true; return false; }

// ---------------------------------------------------------------- what they do

void People::Stop(Walker& k, int doing, Vector3 const& spot, float facing, float seconds, bool now)
{
    k.doing = doing; k.stage = now ? THERE : ON_THE_WAY; k.spot = spot; k.facing = facing; k.left = seconds; k.away = 0.f; k.clock = this->Rnd(0.f, 6.f); k.s_at = k.s; k.pause = 0.f; k.mate = 0; k.call = doing == PHONE && this->Pick(3) == 0; if (now) { k.pos = spot; k.yaw = facing; k.speed = 0.f; }
}

bool People::Pair(Walker& a, Walker& b, float seconds, bool now)
{
    const float s = (a.s + b.s) * 0.5f; if (!now && (!this->MayStand(a.walk, s - 0.5f) || !this->MayStand(a.walk, s + 0.5f))) return false; Walker& p = a.s <= b.s ? a : b, & q = a.s <= b.s ? b : a; float yaw = 0.f; const Vector3 at = this->Beside(a.walk, s - 0.47f, 0.70f, &yaw), to = this->Beside(a.walk, s + 0.47f, 0.70f);
    if (!now) for (Walker const& o : m_people) if (o.number != a.number && o.number != b.number && Flat(o.pos, at) < 1.6f) return false;
    this->Stop(p, TALK, at, yaw, seconds, now); this->Stop(q, TALK, to, yaw + Math::PI, seconds, now); p.mate = q.number; q.mate = p.number; p.first = true; q.first = false; return true;
}

/// He has walked for a while: something else for a change
void People::Decide(Walker& k)
{
    k.next = this->Rnd(14.f, 38.f); const float r = this->Rnd(0.f, 1.f);
    if (r < 0.55f) for (Spot const& p : m_spots) { const float on = (p.s - k.s) * k.dir; if (p.walk != k.walk || on < 1.f || on > 16.f || !this->Free(p.at, 1.f, k.number)) continue; this->Stop(k, p.window ? WINDOW : LEAN, p.at, p.yaw, p.window ? this->Rnd(7.f, 18.f) : this->Rnd(20.f, 70.f), false); k.s_at = p.s; return; }
    const float s = k.s + k.dir * 2.2f; if (r > 0.85f || !this->MayStand(k.walk, s)) { k.next = this->Rnd(5.f, 12.f); return; }
    float yaw = 0.f; const bool curb = r > 0.70f; const Vector3 at = this->Beside(k.walk, s, curb ? -0.85f : 0.75f, &yaw); if (!this->Free(at, 1.f, k.number)) return; const float out = yaw + m_walks[k.walk].out * Math::HALF_PI;
    this->Stop(k, curb ? CURB : PHONE, at, curb ? out + Math::PI : k.dir > 0 ? yaw + this->Rnd(-0.6f, 0.6f) : yaw + Math::PI + this->Rnd(-0.6f, 0.6f), curb ? this->Rnd(14.f, 40.f) : this->Rnd(8.f, 26.f), false); k.s_at = s;
}

void People::Mingle(Walker& k)
{
    const Vector3 f = Ahead(k.yaw); for (Walker& o : m_people)
    {
        if (o.number == k.number || o.doing == SEAT) continue; const Vector3 to = o.pos - k.pos; if (std::abs(to.x) > 2.6f || std::abs(to.z) > 2.6f || std::abs(to.y) > 1.5f) continue; const float along = to.x * f.x + to.z * f.z, across = -to.x * f.z + to.z * f.x; if (along < 0.f || along > 2.5f || std::abs(across) > 0.62f) continue;
        if (o.doing == WALK && o.walk == k.walk && o.dir == -k.dir && k.fear <= 0.f && o.fear <= 0.f && k.duck <= 0.f && o.duck <= 0.f && !k.crossing && !o.crossing && this->Pick(24) == 0 && this->Pair(k, o, this->Rnd(14.f, 45.f), false)) return; // they know each other
        if (k.aside <= 0.f) { k.side_to = k.side + (across > 0.f ? -0.85f : 0.85f); if (std::abs(k.side_to) > 1.05f) k.side_to = k.side + (across > 0.f ? 0.85f : -0.85f); k.side_to = Math::Clamp(k.side_to, -1.05f, 1.05f); k.aside = 2.2f; } return;
    }
}

void People::Step(Walker& k, Vector3 const& to, float pace, float dt)
{
    Vector3 go = to - k.pos; go.y = 0.f; const float l = go.length(); k.speed += Math::Clamp(std::min(pace, l * 2.5f + 0.25f) - k.speed, -5.f * dt, 5.f * dt); if (l < 0.02f) return; k.pos += go / l * std::min(l, k.speed * dt); if (l > 0.12f) k.yaw += Math::Clamp((float)std::remainder(std::atan2(go.z, go.x) - k.yaw, Math::TWO_PI), -6.f * dt, 6.f * dt);
    const float y = App::GetGameContext()->GetTerrain()->GetCollisions()->getSurfaceHeightBelow(k.pos.x, k.pos.z, k.pos.y + 0.7f); if (std::abs(y - k.pos.y) < 1.5f) k.pos.y += Math::Clamp(y - k.pos.y, -3.f * dt, 3.f * dt);
}

/// A truck comes at him: out of its way, not into a wall
bool People::Dodge(Walker& k, float dt)
{
    if (k.duck > 0.f) { k.duck -= dt; const Vector3 to = k.duck_to; this->Step(k, to, 4.4f, dt); k.speed = std::max(k.speed, k.duck > 0.3f ? 2.8f : 0.f); if (Flat(k.pos, to) < 0.1f) { k.speed = 0.f; k.yaw += Math::Clamp((float)std::remainder(YawTo(k.pos, k.noise) - k.yaw, Math::TWO_PI), -6.f * dt, 6.f * dt); } return true; }
    for (Mover const& m : m_movers)
    {
        const Vector3 d = k.pos - m.at; if (std::abs(d.y) > 2.5f) continue; const float along = d.x * m.way.x + d.z * m.way.z, across = -d.x * m.way.z + d.z * m.way.x; if (along < -1.5f || along > 4.f + m.v * 0.95f || std::abs(across) > 1.65f) continue;
        const Vector3 r(-m.way.z, 0.f, m.way.x), chest(0.f, 0.6f, 0.f); float side = std::abs(across) > 0.12f ? (across > 0.f ? 1.f : -1.f) : this->Pick(2) ? 1.f : -1.f; Collisions* land = App::GetGameContext()->GetTerrain()->GetCollisions(); k.duck_to = k.pos + m.way * 2.5f; // no room on either side: run ahead of it
        for (int n = 0; n < 2; n++, side = -side) { const Vector3 to = k.pos + r * (side * (2.35f - across * side)); if (land->nearestTri(k.pos + chest, to + r * (side * 0.35f) + chest) < 1.f) continue; k.duck_to = to; break; }
        k.duck = 1.5f; k.speed = std::max(k.speed, 1.5f); k.noise = m.at + Vector3(0.f, 1.2f, 0.f); k.stare = 2.2f; k.react = 0.f; k.pause = 0.f; k.mind.at = k.noise; k.mind.at_you = m_you_drive && Flat(m_you, m.at) < 3.f; k.mind.look = 3.5f; this->Speak(SAY_WHOA, k.number, k.pos + Vector3(0.f, 1.75f, 0.f), 2.2f); return true;
    }
    return false;
}

/// A horn, a crash
void People::Startle(Walker& k)
{
    for (Noise const& n : m_noises)
    {
        const Vector3 d = k.pos - n.at; const float l = Flat(k.pos, n.at); if (l > n.reach || std::abs(d.y) > 12.f) continue; k.mind.at = n.at; k.mind.at_you = false; k.mind.look = n.crash ? this->Rnd(3.f, 6.f) : this->Rnd(1.6f, 3.2f); if (k.doing == SEAT) continue; k.react = this->Rnd(0.1f, 0.55f); k.stare = k.mind.look; k.noise = n.at;
        // the horn is for him, he stands right in front of it
        const float along = d.x * n.ahead.x + d.z * n.ahead.z, across = -d.x * n.ahead.z + d.z * n.ahead.x; if (!n.crash && along > 0.f && along < 11.f && std::abs(across) < 1.7f && k.duck <= 0.f) { const Vector3 r(-n.ahead.z, 0.f, n.ahead.x); float side = across > 0.f ? 1.f : -1.f; for (int i = 0; i < 2; i++, side = -side) { const Vector3 to = k.pos + r * (side * (2.5f - across * side)); if (this->Blocked(k.pos, to)) continue; k.duck_to = to; k.duck = 2.4f; break; } }
        if (this->Pick(n.crash ? 2 : 3) == 0) this->Speak(n.crash ? SAY_CRASH : SAY_HORN, k.number, k.pos + Vector3(0.f, 1.75f, 0.f), 2.8f);
    }
}

/// What he does instead of walking; false: he walks
bool People::Live(Walker& k, float dt, Person::Moment& now)
{
    k.grip = -1; if (k.doing == WALK) return false; k.clock += dt; const Vector3 head = k.pos + Vector3(0.f, k.doing == SEAT ? k.chair + 0.78f : 1.75f, 0.f);
    if (k.doing != SEAT)
    {
        k.away += dt; if (k.stage == ON_THE_WAY && (k.s_at - k.s) * k.dir > 0.3f) { if (k.away > 25.f) k.doing = WALK; return false; } // first along the sidewalk
        if (k.stage == ON_THE_WAY) { if (Flat(k.pos, k.spot) < 0.12f) { k.stage = THERE; k.away = 0.f; } else if (k.away > 40.f) { k.stage = BACK; k.away = 0.f; } else { this->Step(k, k.spot, std::min(k.pace, 1.3f), dt); return true; } }
        if (k.stage == BACK) { const Vector3 to = this->Beside(k.walk, k.s, 0.4f); if (Flat(k.pos, to) < 0.3f || k.away > 15.f) { k.doing = WALK; k.side = 0.4f * m_walks[k.walk].out * k.dir; k.side_to = Math::Clamp(k.side, 0.1f, 0.75f); return false; } this->Step(k, to, k.fear > 0.f ? 4.6f : 1.3f, dt); return true; }
        if (Flat(k.pos, k.spot) > 0.25f) { this->Step(k, k.spot, 1.2f, dt); return true; } // had to jump aside
        k.speed = 0.f; k.left -= dt; if (k.left <= 0.f || k.fear > 0.f) { const bool wall = k.doing == LEAN || k.doing == WINDOW; if (k.doing == TALK && k.fear <= 0.f && this->Pick(2)) k.mind.wave = 1.1f; k.mate = 0; k.next = this->Rnd(12.f, 40.f); k.away = 0.f; if (wall) { k.stage = BACK; return true; } k.doing = WALK; return false; }
        if (k.stare <= 0.f) k.yaw += Math::Clamp((float)std::remainder(k.facing - k.yaw, Math::TWO_PI), -3.5f * dt, 3.5f * dt);
    }
    Walker const* mate = this->Mate(k); if (mate && (mate->mate != k.number || mate->doing != k.doing)) mate = nullptr; if (!mate) { k.mate = 0; if (k.doing == TALK) k.left = 0.f; } const float side = (k.number & 1) ? 1.f : -1.f; // no mate: the other one went
    if (mate && (k.doing == TALK || k.doing == SEAT))
    {
        const float t = std::fmod(k.first ? k.clock : mate->clock, 8.f); const bool both = mate->stage == THERE && k.duck <= 0.f, mine = k.first ? t < 3.6f : t > 4.f && t < 7.6f; now.eyes = true; now.eyes_at = mate->pos + Vector3(0.f, k.doing == SEAT ? k.chair + 0.72f : 1.60f, 0.f);
        if (both && mine) { k.grip = Person::GRIP_TALK; this->Chatter(k.number, head, k.doing == SEAT); return true; }
    }
    switch (k.doing)
    {
    case TALK: { static const int REST[] = { Person::GRIP_FOLD, Person::GRIP_POCKET, -1, Person::GRIP_HIPS, Person::GRIP_POCKET }; k.grip = REST[k.number % 5]; break; }
    case PHONE: k.grip = k.call ? Person::GRIP_CALL : Person::GRIP_PHONE; now.look = k.call ? 0.f : -0.62f; if (k.call && k.clock > 9.f) { k.clock = this->Rnd(-4.f, 3.f); this->Speak(SAY_CALL, k.number, head, 3.f); } break;
    case LEAN: { static const int REST[] = { Person::GRIP_FOLD, Person::GRIP_POCKET, Person::GRIP_PHONE, Person::GRIP_FOLD, -1 }; k.grip = REST[k.number % 5]; now.against = 1.f; now.look = k.grip == Person::GRIP_PHONE ? -0.62f : 0.f; break; }
    case WINDOW: { static const int REST[] = { Person::GRIP_POCKET, Person::GRIP_HIPS, -1, Person::GRIP_FOLD }; k.grip = REST[k.number % 4]; now.eyes = true; now.eyes_at = k.pos + Ahead(k.facing) * 2.f + Ahead(k.facing + Math::HALF_PI) * (1.1f * std::sin(k.clock * 0.7f)) + Vector3(0.f, 1.2f, 0.f); break; }
    case CURB: // up the road, down the road, on the phone again
    {
        const float t = std::fmod(k.clock, 17.f); const bool phone = t > 13.f; k.grip = phone ? Person::GRIP_PHONE : k.number % 3 == 0 ? Person::GRIP_FOLD : k.number % 3 == 1 ? Person::GRIP_POCKET : -1; if (phone) now.look = -0.62f; else { now.eyes = true; now.eyes_at = k.pos + Ahead(k.facing + side * (t < 6.f ? 1.05f : t < 9.f ? -0.95f : 0.2f)) * 20.f + Vector3(0.f, 1.5f, 0.f); } if (k.clock > 21.f) { k.clock = 0.f; this->Speak(SAY_WAIT, k.number, head, 2.8f); } break;
    }
    case SEAT: k.grip = k.number % 4 == 0 && !mate ? Person::GRIP_PHONE : k.chair > 0.7f ? Person::GRIP_STOOL : Person::GRIP_SIT; if (k.grip == Person::GRIP_PHONE) now.look = -0.5f; if (!mate && k.clock > 25.f) { k.clock = this->Rnd(-10.f, 10.f); this->Speak(SAY_GUEST, k.number, head, 3.2f); } break;
    }
    return true;
}

// ---------------------------------------------------------------- what they notice

void People::Listen(Vector3 const& me, float dt)
{
    m_noises.clear(); m_movers.clear(); m_parked.clear(); for (ActorPtr const& t : App::GetGameContext()->GetActorManager()->GetActors())
    {
        if (t->ar_num_nodes < 8 || t->ar_state == ActorState::NETWORKED_HIDDEN || t->ar_state == ActorState::DISPOSED) continue; const Vector3 at = t->getPosition(); if (!(Flat(at, me) < 170.f)) continue; Vector3 v = t->ar_state == ActorState::LOCAL_SLEEPING ? Vector3::ZERO : t->getVelocity(); v.y = 0.f; const float speed = v.length(); if (!std::isfinite(speed)) continue; if (speed > 75.f) { m_heard[t->ar_instance_id] = std::array<float, 3>{ { 0.f, 0.f, 1.5f } }; continue; } // nobody drives like that: it was put somewhere else
        if (speed > 1.6f) m_movers.push_back({ at, v / speed, speed }); else m_parked.push_back(at); auto got = m_heard.find(t->ar_instance_id); if (got == m_heard.end()) got = m_heard.emplace((int)t->ar_instance_id, std::array<float, 3>{ { 0.f, speed, 1.5f } }).first; std::array<float, 3>& was = got->second; was[2] -= dt;
        const bool horn = App::GetSoundScriptManager() && SOUND_GET_STATE(t, SS_TRIG_HORN); Vector3 f = t->getDirection(); f.y = 0.f; f.normalise(); if (horn && was[0] == 0.f) m_noises.push_back({ at + Vector3(0.f, 1.2f, 0.f), f, 27.f, false }); was[0] = horn ? 1.f : 0.f;
        if (was[1] - speed > 3.2f && was[1] > 4.5f && was[2] <= 0.f) { m_noises.push_back({ at + Vector3(0.f, 1.f, 0.f), f, 26.f + 2.f * was[1], true }); was[2] = 3.f; } was[1] += (speed - was[1]) * (1.f - std::exp(-dt / 0.12f)); // no brakes stop a truck that fast
    }
    if (m_heard.size() > 60) m_heard.clear();
}

/// The head of somebody nearby: it turns to you, to a horn, to a crash. The same for the people another game runs
void People::Notice(Mind& m, Person::Moment& now, int who, Vector3 const& head, float yaw, bool talks, float dt)
{
    m.quiet -= dt; m.wave -= dt; const float d = Flat(head, m_you); const bool level = std::abs(head.y - m_you.y) < 2.5f; const float rel = std::abs((float)std::remainder(YawTo(head, m_you) - yaw, Math::TWO_PI)); m.rest -= dt;
    if (m.look <= 0.f && m.rest <= 0.f && level && d < (m_you_drive ? 9.f : 5.5f) && rel < 2.1f) { if (m_you_drive && m_you_speed > 6.f) m.rest = 1.f; else if (this->Rnd(0.f, 1.f) < 0.75f) { m.look = this->Rnd(1.6f, 4.f); m.at_you = true; m.rest = this->Rnd(3.f, 8.f) + m.look; } else m.rest = this->Rnd(1.f, 3.f); }
    if (m.look > 0.f) { m.look -= dt; if (m.at_you && d > 14.f) m.look = 0.f; now.eyes = true; now.eyes_at = m.at_you ? m_you : m.at; }
    m.close = !m_you_drive && level && d < 1.7f && rel < 1.7f && m_you_speed < 0.3f ? m.close + dt : 0.f; if (!talks || !level) return;
    if (m.close > 6.f && m.quiet < 40.f) { m.close = 0.f; if (this->Speak(SAY_STARE, who, head, 2.8f)) { m.quiet = 70.f; m.look = 3.5f; m.at_you = true; } }
    if (m.quiet > 0.f || m_quiet > 0.f || m.look <= 0.f || !m.at_you) return;
    if (!m_you_drive && d < 3.4f) { m.quiet = 45.f; if (this->Rnd(0.f, 1.f) < 0.6f && this->Speak(SAY_HELLO, who, head, 2.6f)) { m_quiet = this->Rnd(5.f, 9.f); if (this->Pick(3) == 0) m.wave = 1.3f; } }
    else if (m_you_drive && d < 8.f && m_you_speed < 0.8f) { m.quiet = 60.f; if (this->Rnd(0.f, 1.f) < 0.5f && this->Speak(SAY_TRUCK, who, head, 3.2f)) m_quiet = this->Rnd(8.f, 14.f); }
}

/// Somebody has the word in a talk: now and then you catch what he says, and what the other one answers
void People::Chatter(int who, Vector3 const& head, bool)
{
    if (m_chat.no) { if (who != m_chat.who && m_chat.left > 3.f && Flat(head, m_chat.head) < 2.2f) { this->Speak(SAY_REPLY, who, head, 3.2f, m_chat.no); m_chat.no = 0; m_chat_quiet = this->Rnd(6.f, 13.f); } return; }
    if (m_chat_quiet > 0.f) return; const int no = this->Speak(SAY_CHAT, who, head, 3.2f); m_chat_quiet = no ? 6.f : 0.5f; if (no) { m_chat.no = no; m_chat.who = who; m_chat.head = head; m_chat.left = 0.f; }
}

int People::Speak(int kind, int who, Vector3 const& head, float seconds, int no)
{
    const Vector3 eye = App::GetCameraManager()->GetCameraNode()->getPosition(); const bool loud = kind == SAY_WHOA || kind == SAY_HORN || kind == SAY_CRASH || kind == SAY_SCARED; if (m_said.size() >= 3 || head.distance(eye) > (loud ? 24.f : kind == SAY_HELLO || kind == SAY_TRUCK ? 12.f : 9.f)) return 0; for (Said const& s : m_said) if (s.who == who || (loud && s.kind == kind)) return 0;
    if (App::GetGameContext()->GetTerrain()->GetCollisions()->nearestTri(eye, head) < 0.98f) return 0; if (!no) no = ++m_said_no; m_said.push_back({ no, kind, who, seconds, head }); return no; // not through a wall
}

int People::LookedAt(Vector3 const& eye, Vector3 const& dir, float reach, Vector3& head) const
{
    int who = 0; float best = reach; for (Walker const& k : m_people)
    {
        if (k.fear > 0.f || k.low > 0.f || k.duck > 0.f) continue; const float top = k.doing == SEAT ? k.chair + 0.78f : 1.62f; for (float h : { top, top - 0.35f, top - 0.75f }) { const Vector3 to = k.pos + Vector3(0.f, h, 0.f) - eye; const float a = to.dotProduct(dir); if (a < 0.2f || a > 9.f || (to - dir * a).length() > 0.30f) continue; const float d = Flat(k.pos, m_you); if (d < best) { best = d; who = k.number; head = k.pos + Vector3(0.f, top + 0.13f, 0.f); } }
    }
    return who;
}

int People::Answer(int number, float seconds, int kind)
{
    for (Walker& k : m_people) if (k.number == number)
    {
        if (k.doing == WALK) { if (k.crossing) return 0; this->Stop(k, CURB, k.pos, YawTo(k.pos, m_you), seconds + 1.5f, true); k.stage = THERE; } else if (k.doing == CURB) { k.left = std::max(k.left, seconds + 1.5f); k.facing = YawTo(k.pos, m_you); }
        k.mind.look = seconds + 1.f; k.mind.at_you = true; k.mind.quiet = 30.f; for (size_t i = 0; i < m_said.size();) if (m_said[i].who == number || m_said.size() >= 3) m_said.erase(m_said.begin() + i); else i++;
        return this->Speak(kind, number, k.pos + Vector3(0.f, k.doing == SEAT ? k.chair + 0.78f : 1.75f, 0.f), seconds);
    }
    return 0;
}

int People::Talking(int n, Vector3& head, int& kind, float& left) const { if (n < 0 || n >= (int)m_said.size()) return 0; Said const& s = m_said[n]; head = s.head; kind = s.kind; left = s.left; return s.no; }

void People::Voices(float dt)
{
    m_quiet -= dt; m_chat_quiet -= dt; if (m_chat.no) { m_chat.left += dt; if (m_chat.left > 9.f) m_chat.no = 0; }
    for (size_t i = 0; i < m_said.size();)
    {
        Said& s = m_said[i]; s.left -= dt; bool there = false; if (s.who > 0) { for (Walker const& k : m_people) if (k.number == s.who) { s.head = k.pos + Vector3(0.f, k.doing == SEAT ? k.chair + 0.78f : k.low > 0.f ? 1.3f : 1.75f, 0.f); there = true; } }
        else for (Ghost const& g : m_ghosts) if (-1 - g.net == s.who) { s.head = g.pos + Vector3(0.f, g.pose >= 80 ? 1.35f : 1.75f, 0.f); there = true; }
        if (s.left <= 0.f || !there) m_said.erase(m_said.begin() + i); else i++;
    }
}
