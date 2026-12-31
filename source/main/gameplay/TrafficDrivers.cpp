/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: the people in the other cars. Some crawl, most go with the flow, a few are late for something. They change lanes, let others in,
///        overtake on a clear stretch, get out of the way of high beams (mostly) and use the horn.

#include "Traffic.h"

#include "Actor.h"
#include "GameContext.h"
#include "SkyManager.h"
#include "SoundScriptManager.h"
#include "Terrain.h"

#include <algorithm>
#include <cmath>

using namespace Ogre;
using namespace RoR;

static const float MPH = 0.44704f, OTHER_SIDE = -3.6f;                  // OTHER_SIDE: from the middle of one lane of a country road to that of the other
static bool Night()
{
    SkyManager* sky = App::GetGameContext()->GetTerrain() ? App::GetGameContext()->GetTerrain()->getSkyManager() : nullptr; if (!sky) return false; const float h = sky->GetHour(); return h > 21.5f || h < 5.f;
}

void Traffic::Character_(Car& c, float)
{
    const float x = this->Rnd(0.f, 1.f), late = Night() ? 0.09f : 0.045f;
    if (x < 0.16f)              { c.style = 0; c.manner = this->Rnd(0.80f, 0.92f); }
    else if (x < 0.80f)         { c.style = 1; c.manner = this->Rnd(0.96f, 1.06f); }
    else if (x < 1.f - late)    { c.style = 2; c.manner = this->Rnd(1.10f, 1.20f); }
    else                        { c.style = 2; c.manner = this->Rnd(1.26f, 1.42f); }
    c.think_t = this->Rnd(0.f, 0.4f); c.horn_wait = this->Rnd(3.f, 9.f);
}

float Traffic::Follow(float v, float v0, float gap, float lead)
{
    const float A = 1.9f, B = 2.6f, want = 1.6f + std::max(0.f, v * 1.05f + v * (v - lead) / (2.f * std::sqrt(A * B))), k = want / std::max(0.25f, gap); return A * (1.f - std::pow(v / std::max(1.5f, v0), 4.f) - k * k);
}

float Traffic::OnLane(Lane const& l, Vector3 const& at, float& off, Vector3& dir) const
{
    float best = 1e12f, s = 0.f, found = 0.f; const size_t n = l.p.size();
    for (size_t k = 0; k + 1 < n; k++)
    {
        const Vector3 &a = l.p[k], &b = l.p[k + 1]; const float x = b.x - a.x, z = b.z - a.z, len = std::sqrt(x * x + z * z); if (len < 0.01f) continue;
        const float t = ((at.x - a.x) * x + (at.z - a.z) * z) / len, u = Math::Clamp(t, k == 0 ? -1e5f : 0.f, k + 2 == n ? 1e5f : len), dx = at.x - a.x - x * u / len, dz = at.z - a.z - z * u / len, d = dx * dx + dz * dz;
        if (d < best) { best = d; found = s + u; dir = Vector3(x / len, 0.f, z / len); off = (at.z - a.z) * dir.x - (at.x - a.x) * dir.z; }
        s += (b - a).length();
    }
    return found;
}

bool Traffic::Beside(Car const& c, int index, int side, View& w) const
{
    const Piece& q = c.way[c.at]; if (q.lane < 0) return false; const Lane& l = m_lanes[q.lane]; const int id = l.side[side];
    if (id < 0 || c.s < l.from[side * 2] + 1.f || c.s > l.from[side * 2 + 1] - 3.f) return false;
    const Lane& n = m_lanes[id]; Vector3 d; w = View(); w.lane = id; w.s = this->OnLane(n, c.pos, w.off, d); if (std::abs(w.off) > 8.5f || w.s < 0.5f) return false; w.room = n.length - w.s;
    for (Obstacle const& o : m_obstacles)
    {
        if (o.car == index || std::abs(o.at.y - c.pos.y) > 4.5f || std::hypot(o.at.x - c.pos.x, o.at.z - c.pos.z) > 105.f) continue;
        Vector3 along; float off; const float ds = this->OnLane(n, o.at, off, along) - w.s, turned = std::abs(o.dir.dotProduct(along)), wide = o.half_width * turned + o.half_length * (1.f - turned);
        Car const* him = o.car >= 0 ? &m_cars[o.car] : nullptr; const bool coming = him && him->crashed < 0.f && !him->way.empty() && him->way[him->at].lane == id;     // on his way into it
        if (std::abs(off) > wide + c.wid + 0.3f && !coming) continue;
        const float v = std::max(0.f, o.vel.dotProduct(along)), g = std::abs(ds) - c.len - o.half_length;
        if (ds >= 0.f) { if (g < w.lead) { w.lead = g; w.lead_v = v; } } else if (g < w.back) { w.back = g; w.back_v = v; w.back_v0 = him && him->crashed < 0.f && !him->way.empty() ? him->way[him->at].limit : v + 1.f; }
    }
    return true;
}

void Traffic::GetOver(Car& c, View const& w)
{
    const Lane& n = m_lanes[w.lane]; const Vector3 u = (n.p[1] - n.p[0]).normalisedCopy(); std::vector<Vector3> lead = { n.p[0] - u * 24.f, n.p[0] };
    c.way.clear(); c.way.push_back(this->MakePiece(lead, n.speed * MPH, 1.f)); Piece q = this->MakePiece(n.p, n.speed * MPH * c.manner, c.manner); q.lane = w.lane; q.control = n.control; q.node = n.node; c.way.push_back(q);
    c.at = 1; c.s = w.s; c.shift = c.shift_r = w.off; c.shift_to = 0.f; c.slide = 0.f; c.changing = true; c.change_t = 0.f; c.want = 0; c.asked = 0.f; this->Extend(c); m_told[0]++;
}

float Traffic::Lanes(Car& c, int index, float dt, float free, float gap, float lead, Obstacle const* who)
{
    float out = 10.f; const float v = c.v; c.change_t += dt; c.think_t -= dt; const Piece& q = c.way[c.at]; if (q.lane < 0) { c.want = 0; return out; } const Lane& l = m_lanes[q.lane];
    auto fits = [&](View const& w, float hurry)                          // hurry 0 .. 1: how little room will do
    {
        const float in = std::max(0.f, v - w.lead_v), up = std::max(0.f, w.back_v - v), b = 2.f * (2.6f + 2.2f * hurry);
        return w.lead > std::max(3.5f - 2.f * hurry, v * (0.50f - 0.32f * hurry) + 0.5f * in + in * in / b) && w.back > std::max(3.5f - 2.f * hurry, w.back_v * (0.45f - 0.28f * hurry) + 0.8f * up + up * up / b);
    };
    // somebody beside me runs out of road: ease off a little and let him in
    bool let_in = false;
    if (l.cls == 0 || l.cls == 2) for (int k = 0; k < (int)m_cars.size(); k++)
    {
        Car const& o = m_cars[k]; if (k == index || o.crashed >= 0.f || o.way.empty() || o.changing) continue; const int ol = o.way[o.at].lane; if (ol < 0) continue; const Lane& e = m_lanes[ol]; if (!e.ends) continue;
        const int side = e.side[0] >= 0 ? 0 : 1; if (e.side[side] != q.lane) continue; const Vector3 to = o.pos - c.pos; const float d = to.dotProduct(c.dir) - c.len - o.len, rem = e.from[side * 2 + 1] - o.s; if (d < -1.5f || d > 45.f || rem > 210.f || std::abs(to.y) > 4.f) continue;
        out = std::min(out, std::max(o.v < 3.f ? -2.2f : -1.5f, Follow(v, free, d + 5.f, o.v))); let_in = true;
    }
    if (l.ends)                                                          // I run out of road
    {
        const int side = l.side[0] >= 0 ? 0 : 1; const float rem = l.from[side * 2 + 1] - c.s - (l.cls == 4 ? 62.f : 3.f) - c.len; c.want = rem < 260.f ? (side ? 1 : -1) : 0;
        if (rem < 150.f) out = std::min(out, Follow(v, free, std::max(0.3f, rem), 0.f));
        View w; if (c.changing || rem > 260.f || c.s < l.from[side * 2] + 6.f || !this->Beside(c, index, side, w)) return out;
        const float hurry = Math::Clamp(1.f - rem / 200.f, 0.f, 1.f);
        if (fits(w, v < 2.f ? 1.f : hurry)) { this->GetOver(c, w); return out; }
        if (w.lead < v * 0.4f + 4.f) out = std::min(out, std::max(-2.f, Follow(v, free, std::max(1.f, w.lead + 4.f), w.lead_v)));      // in behind him
        else if (w.back_v > v + 0.5f && rem < 120.f) out = std::min(out, -0.8f);                                                         // let him go by
        return out;
    }
    if (c.visit) { c.want = 0; return out; }                              // he knows where he is going
    if (c.changing || c.passing || c.shift_to != 0.f) return out; if (l.side[0] < 0 && l.side[1] < 0) { c.want = 0; return out; }
    if (c.think_t > 0.f) return out; c.think_t = 0.3f + 0.02f * (index % 7); if (l.cls == 2 && (q.length - c.s < 55.f || v < 4.f)) { c.want = 0; return out; } if (v < 1.5f) return out;
    const float now = std::min(out, gap < 1e3f ? Follow(v, free, gap, lead) : Follow(v, free, 1e4f, 0.f)); View w;
    if (c.asked > 0.f && c.asked_in <= 0.f)                              // somebody behind wants to come through
    {
        c.want = 1; if (this->Beside(c, index, 1, w)) { if (fits(w, 0.4f) && w.lead > 6.f + 0.5f * v) { this->GetOver(c, w); return out; } } else c.want = 0;
    }
    else c.want = 0;
    if (c.change_t < 4.f) return out;
    const float worth = l.cls == 0 ? 0.30f : 0.60f;
    if (c.asked <= 0.f && c.style > 0 && this->Beside(c, index, 0, w) && fits(w, c.style == 2 ? 0.45f : 0.f) && w.room > 60.f)
    {
        if (Follow(v, free, w.lead, w.lead_v) - now > (c.style == 2 ? 0.5f : 1.f) * worth && (let_in || (who && free - lead > 1.3f))) { this->GetOver(c, w); return out; }
    }
    if (this->Beside(c, index, 1, w) && fits(w, 0.f) && w.room > 60.f)
    {
        const float then = Follow(v, free, w.lead, w.lead_v);
        if (l.cls == 0 ? c.change_t > (c.style == 0 ? 4.f : 7.f) && !let_in && then > now - 0.25f && (w.lead > v * (c.style == 2 ? 4.f : 2.6f) + 10.f || w.lead_v > free - 1.f) : then - now > worth && who && free - lead > 1.3f) { this->GetOver(c, w); return out; }
    }
    return out;
}

float Traffic::Overtake(Car& c, int index, float dt, float free, float gap, float lead, Obstacle const* who)
{
    const float v = c.v, fast = std::min(free * 1.12f + 1.5f, 34.f); const Piece& q = c.way[c.at]; const bool country = q.lane >= 0 && m_lanes[q.lane].cls == 1;
    if (!c.passing)
    {
        if (!country || c.visit || c.style == 0 || !who || lead < 1.5f || lead > free - 2.2f || gap > v * 2.f + 12.f || c.shift_to != 0.f || c.changing) { c.stuck_t = std::max(0.f, c.stuck_t - 2.f * dt); return 10.f; }
        c.stuck_t += dt; if (c.stuck_t < (c.style == 2 ? 1.5f : 5.f) || c.think_t > 0.f) return 10.f; c.think_t = 0.4f;
        const float faster = std::max(2.5f, fast - lead), t = (gap + 2.f * who->half_length + 2.f * c.len + 14.f) / faster + 1.2f, need = fast * t; if (need > 430.f) return 10.f;
        bool dashed = false; std::vector<float> const& o_ = m_lanes[q.lane].over; for (size_t i = 0; i + 1 < o_.size(); i += 2) if (o_[i] <= c.s && c.s + need * 0.75f <= o_[i + 1]) dashed = true; if (!dashed) return 10.f;
        const float ahead = (who->at - c.pos).dotProduct(c.dir);
        for (Obstacle const& o : m_obstacles)
        {
            if (&o == who || o.car == index) continue; const Vector3 to = o.at - c.pos; const float a = to.dotProduct(c.dir), side = std::abs(to.x * c.dir.z - to.z * c.dir.x), comes = -o.vel.dotProduct(c.dir); if (a < -45.f || std::abs(to.y) > 25.f) continue;
            if (comes > 1.f) { if (a > 0.f && a < need + comes * t + 50.f && side < 16.f + a * 0.2f) return 10.f; }
            else if (a > ahead ? a < ahead + who->half_length + o.half_length + 2.f * c.len + 16.f && side < 6.f : a < 0.f && side > 1.8f && side < 6.f) return 10.f;      // no room in front of him, or somebody is already coming past me
        }
        Obstacle const* w2 = nullptr; if (this->Gap(c, index, OTHER_SIDE, 70.f, w2) < 62.f) return 10.f;
        m_told[1]++; c.passing = 1; c.pass_who = who->car; c.pass_t = 0.f; c.shift_to = OTHER_SIDE; c.slide = 0.f; return Follow(v, fast, 1e4f, 0.f);
    }
    c.pass_t += dt; Obstacle const* him = nullptr; for (Obstacle const& o : m_obstacles) if (o.car == c.pass_who && (o.car != -1) && o.at.squaredDistance(c.pos) < 90.f * 90.f) him = &o;
    const float ahead = him ? (him->at - c.pos).dotProduct(c.dir) : -1e3f, room = him ? him->half_length + c.len : 0.f; const bool by = ahead < -(room + 5.f);
    if (by || !country || c.pass_t > 25.f) c.shift_to = 0.f;
    if (c.shift_to == 0.f && std::abs(c.shift) < 0.3f) { c.passing = 0; c.stuck_t = -4.f; return Follow(v, free, gap, lead); }
    if (c.passing == 1 && !by) for (Obstacle const& o : m_obstacles)     // that was a bad idea
    {
        const Vector3 to = o.at - c.pos; const float a = to.dotProduct(c.dir), side = std::abs(to.x * c.dir.z - to.z * c.dir.x), comes = -o.vel.dotProduct(c.dir);
        if (o.car != index && comes > 1.f && a > 0.f && side < 7.f && std::abs(to.y) < 8.f && (a - c.len - o.half_length) / (v + comes) < 4.f && ahead > -0.6f * room) { c.passing = 2; m_told[2]++; break; }
    }
    if (c.passing == 2) { if (ahead > room + 2.5f) c.shift_to = 0.f; const float him_v = him ? him->vel.length() : 0.f; return v > std::max(0.f, him_v - 5.f) ? -5.f : 0.f; }
    return Follow(v, fast, gap, lead);
}

// ---- horns -------------------------------------------------------------------------------------------------------------------------------------
namespace RoR { struct TrafficHorn { SoundScriptInstancePtr sound; float left = 0.f; Vector3 at, vel; }; }

static void Blow(std::vector<std::shared_ptr<TrafficHorn>>& horns, Vector3 const& at, Vector3 const& vel, float pitch, float secs)
{
    if (!App::GetSoundScriptManager() || App::GetSoundScriptManager()->isDisabled()) return;
    if (horns.empty()) for (int i = 0; i < 3; i++) { auto h = std::make_shared<TrafficHorn>(); h->sound = App::GetSoundScriptManager()->createInstance("rigit/carhorn", SoundScriptInstance::ACTOR_ID_TERRAIN_OBJECT); horns.push_back(h); }
    for (auto& h : horns) if (h->left <= 0.f && h->sound) { h->left = secs; h->at = at; h->vel = vel; h->sound->setPosition(at); h->sound->setPitch(pitch); h->sound->setGain(0.8f); h->sound->start(); return; }
}

void Traffic::Tempers(Car& c, int index, float dt, float gap, Obstacle const* who)
{
    c.asked = std::max(0.f, c.asked - dt); c.asked_in -= dt; c.horn_wait -= dt; if (!who || c.horn_wait > 0.f) { c.late = 0.f; return; }
    const Piece& q = c.way[c.at]; const bool he_stands = who->vel.squaredLength() < 0.1f, close = gap < 8.f; float secs = 0.f;
    const bool may_go = q.lane < 0 || q.control < 2 || q.control > 3 || this->Light(q.control) == 2;
    // he stands there and could go
    if (he_stands && close && c.v < 0.4f && may_go && q.length - c.s < 60.f && (who->car == -2 || (who->car >= 0 && m_cars[who->car].stood > 4.f))) c.late += dt; else c.late = 0.f;
    const float patience = c.style == 2 ? 1.6f : c.style == 1 ? 3.2f : 7.f; if (c.late > patience + 0.4f * (index % 4)) { secs = c.style == 2 ? 0.8f : 0.3f; c.late = 0.f; }
    // he crawls in front of me on the open road
    else if (who->car == -2 && c.style == 2 && c.v > 6.f && gap < c.v * 0.9f && c.stuck_t > 7.f) { secs = 0.5f; c.stuck_t = 0.f; }
    // that was close
    else if (c.v > 6.f && gap < 2.5f && who->vel.dotProduct(c.dir) < c.v - 4.f) secs = 0.9f;
    if (secs > 0.f) { m_told[3]++; c.horn_wait = this->Rnd(4.f, 11.f); if (c.pos.squaredDistance(m_eye) < 170.f * 170.f) Blow(m_horns, c.pos + Vector3(0.f, 0.7f, 0.f), c.dir * c.v, c.len > 3.f ? 41.f : 56.f + (float)(c.body->getId() % 13), secs); }
}

void Traffic::PlayerSignals(ActorPtr const& mine, float dt)
{
    for (auto& h : m_horns) if (h->left > 0.f) { h->left -= dt; h->at += h->vel * dt; if (h->sound) { h->sound->setPosition(h->at); if (h->left <= 0.f) h->sound->stop(); } }
    for (float& t : m_beam_t) t += dt; m_horn_t -= dt; if (!mine) { m_beam = m_horn = false; return; }
    const bool beam = mine->getHighBeamsVisible(), horn = App::GetSoundScriptManager() && SOUND_GET_STATE(mine, SS_TRIG_HORN); bool flashed = false, blown = horn && !m_horn && m_horn_t <= 0.f; m_horn = horn; if (blown) m_horn_t = 0.8f;
    if (beam != m_beam) { m_beam = beam; m_beam_t[2] = m_beam_t[1]; m_beam_t[1] = m_beam_t[0]; m_beam_t[0] = 0.f; flashed = m_beam_t[1] < 1.4f; if (flashed) m_beam_t[0] = m_beam_t[1] = 1e3f; }
    if (!flashed && !blown) return;
    const Vector3 at = mine->getPosition(); Vector3 d = mine->getDirection(); d.y = 0.f; if (d.normalise() < 0.1f) return; const float v = std::max(0.f, mine->ar_nodes[0].Velocity.dotProduct(d)); Car* c = nullptr; float best = flashed ? 85.f : 38.f;
    for (Car& o : m_cars)
    {
        if (o.crashed >= 0.f || o.way.empty()) continue; const Vector3 to = o.pos - at; const float a = to.dotProduct(d), side = std::abs(to.x * d.z - to.z * d.x); if (a < 3.f || a > best || side > 2.4f + a * 0.06f || std::abs(to.y) > 6.f || o.dir.dotProduct(d) < 0.7f) continue; best = a; c = &o;
    }
    if (!c) return; const float x = this->Rnd(0.f, 1.f); static const float obliging[3] = { 0.55f, 0.85f, 0.92f }, polite[3] = { 0.18f, 0.32f, 0.20f }; c->fed_up++;
    if (c->v < 0.5f && blown) { c->wait = 3.f; c->stood = std::max(c->stood, 14.5f); return; }                                 // asleep at the light
    const float test = c->fed_up > 3 ? 0.22f : 0.04f; if (c->v > 8.f && x < test) { c->test_brake = this->Rnd(0.7f, 1.3f); c->fed_up = 0; }
    else if (x - test < (flashed ? obliging : polite)[c->style]) { c->asked = 14.f; c->asked_in = this->Rnd(0.5f, 2.4f); }
    else if (c->fed_up > 2 && c->pos.squaredDistance(m_eye) < 120.f * 120.f) { Blow(m_horns, c->pos, c->dir * c->v, 58.f, 0.7f); c->fed_up = 0; }
    (void)v; if (std::getenv("RIGIT_TRAFFIC_LOG")) LOG(std::string("[RigIt|Traffic] signal: ") + (flashed ? "beams" : "horn") + " to one " + TOSTRING(best) + " m ahead at " + TOSTRING(c->v / MPH) + " mph, style " + TOSTRING(c->style) + ": " + (c->test_brake > 0.f ? "brakes" : c->asked > 0.f ? "moves over if it can" : "nothing") + ", fed up " + TOSTRING(c->fed_up));
}
