/*
    Rig It - two wheels.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).

    A bike here is made of nodes and beams like everything else, and by itself it would fall over. What a rider does without thinking about it is done in
    this file: the steering says how tight the turn should be, the bike leans as far as that turn needs at this speed, and the bars follow the lean.
    With nobody on it, it stands on its stand. Hit hard enough it goes down and stays down until somebody picks it up.

    Nodes it needs (tools/bike/build_bike.py): hd_B, hd_T the steering head; bk_GL, bk_GR the grips; fr_A3Rd/Ld and fr_A5Rd/Ld under the rider's feet and
    behind them; fw_L and rw_L the axles; st_0..3 under the seat.
*/
#include "Actor.h"

#include "Application.h"
#include "Engine.h"
#include "GameContext.h"

using namespace Ogre;
using namespace RoR;

static const float GRAV = 9.81f;
static float Turn01(float v, float a, float b) { return Math::Clamp((v - a) / (b - a), 0.f, 1.f); }

bool Actor::isBike() { if (m_bike.state == 0) this->rigitBike(); return m_bike.state > 0; }

// ------------------------------------------------------------------ on a trailer

/// The zero point of a vehicle's file and its axes: x back, y up, z left
static bool FileFrame(Actor& c, Vector3& o, Vector3& x, Vector3& y, Vector3& z)
{
    const bool haul = c.getNodeByName("tl_r0R") >= 0; const int r = c.getNodeByName(haul ? "tl_r0R" : "fr_A3Rd"), b = c.getNodeByName(haul ? "tl_r4R" : "fr_A5Rd"), l = c.getNodeByName(haul ? "tl_r0L" : "fr_A3Ld"); if (r < 0 || b < 0 || l < 0) return false;
    const Vector3 p = c.ar_origin + c.ar_nodes[r].RelPosition; x = (c.ar_nodes[b].RelPosition - c.ar_nodes[r].RelPosition).normalisedCopy(); z = (c.ar_nodes[l].RelPosition - c.ar_nodes[r].RelPosition).normalisedCopy(); y = z.crossProduct(x).normalisedCopy(); z = x.crossProduct(y);
    o = haul ? p - x * 1.50f - y * 0.48f + z * 0.45f : p - x * 0.90f - y * 0.305f + z * 0.44f; return true;
}

void Actor::setRide(int actor, Vector3 at, float yaw, float pitch)
{
    if (!this->isBike() || actor == ar_instance_id) return; if (m_ride.on < 0) m_ride.local.clear();
    m_ride.on = actor; m_ride.at = at; m_ride.yaw = yaw; m_ride.pitch = pitch; m_bike.down = false; m_bike.held = false;
    for (int i = 0; i < ar_num_nodes; i++) ar_nodes[i].nd_immovable = false;
}

void Actor::endRide(bool fallen)
{
    if (m_ride.on < 0) return; m_ride.on = -1; m_ride.local.clear(); m_bike.fresh = true; m_bike.rate = m_bike.bend = m_bike.slide = m_bike.tip = 0.f; m_bike.down = fallen; for (int i = 0; i < ar_num_nodes; i++) ar_nodes[i].Forces = Vector3::ZERO; this->rigitStir();
}

void Actor::rideAlong(Actor& c)
{
    RigItRide& q = m_ride; RigItBike& b = m_bike; node_t* N = ar_nodes; const int* m = b.mid; if (b.state <= 0) { q.on = -1; return; }
    if ((int)q.local.size() != ar_num_nodes)                                            // how it looks when it stands straight: it may lean on its stand or lack a wheel right now
    {
        Vector3 ahead = (N[m[0]].RelPosition + N[m[1]].RelPosition - N[m[2]].RelPosition - N[m[3]].RelPosition).normalisedCopy(), right = N[m[0]].RelPosition + N[m[2]].RelPosition - N[m[1]].RelPosition - N[m[3]].RelPosition; right = (right - ahead * right.dotProduct(ahead)).normalisedCopy();
        // the line between these nodes rises 2 in 40 to the back in the file (build_bike.py)
        const Vector3 up0 = right.crossProduct(ahead), nose = (ahead + up0 * 0.05f).normalisedCopy(), up = right.crossProduct(nose), o = (N[m[0]].RelPosition + N[m[1]].RelPosition) * 0.5f + nose * 0.40f - up * 0.25f;
        q.local.resize(ar_num_nodes); for (int i = 0; i < ar_num_nodes; i++) { const Vector3 d = N[i].RelPosition - o; q.local[i] = Vector3(-d.dotProduct(nose), d.dotProduct(up), -d.dotProduct(right)); }
    }
    Vector3 o, x, y, z; if (!FileFrame(c, o, x, y, z)) { this->endRide(false); return; }
    const Quaternion t = Quaternion(Degree(q.yaw), Vector3::UNIT_Y) * Quaternion(Degree(-q.pitch), Vector3::UNIT_Z); ar_origin = c.ar_origin;
    const Vector3 speed = c.ar_nodes[0].Velocity;
    for (int i = 0; i < ar_num_nodes; i++) { const Vector3 p = q.at + t * q.local[i]; N[i].AbsPosition = o + x * p.x + y * p.y + z * p.z; N[i].RelPosition = N[i].AbsPosition - ar_origin; N[i].Velocity = speed; N[i].Forces = Vector3::ZERO; }
    ar_sleep_counter = 0.f; if (ar_state == ActorState::LOCAL_SLEEPING) ar_state = ActorState::LOCAL_SIMULATED; this->UpdateBoundingBoxes(); this->calculateAveragePosition(); m_avg_node_position_prev = m_avg_node_position; m_avg_node_velocity = speed;
}

void Actor::setBikeHeld(bool on)
{
    if (!this->isBike() || m_bike.held == on) return; RigItBike& b = m_bike; node_t* N = ar_nodes; const int* m = b.mid;
    auto frame = [&](int i) { const std::string& n = ar_nodes_name[i]; return n.compare(0, 3, "fr_") == 0 || n.compare(0, 3, "st_") == 0 || n.compare(0, 3, "sh_") == 0 || n.compare(0, 3, "ls_") == 0 || n.compare(0, 3, "hd_") == 0; };
    if (on)
    {
        Vector3 ahead = N[m[0]].RelPosition + N[m[1]].RelPosition - N[m[2]].RelPosition - N[m[3]].RelPosition; if (ahead.normalise() < 1e-4f) return;
        Vector3 right = N[m[0]].RelPosition + N[m[2]].RelPosition - N[m[1]].RelPosition - N[m[3]].RelPosition; right -= ahead * right.dotProduct(ahead); if (right.normalise() < 1e-4f) return;
        Vector3 nose(ahead.x, 0.f, ahead.z); if (nose.normalise() < 0.1f) return; const Vector3 up = right.crossProduct(ahead), side = nose.crossProduct(Vector3::UNIT_Y);
        float wheel = 0.f; for (int i = 0; i < ar_num_wheels; i++) wheel = std::max(wheel, ar_wheels[i].wh_radius); if (wheel <= 0.f) wheel = 0.23f;
        const Vector3 foot = (N[b.axle[0]].RelPosition + N[b.axle[1]].RelPosition) * 0.5f - up * wheel;
        for (int i = 0; i < ar_num_nodes; i++)
        {
            const Vector3 d = N[i].RelPosition - foot; N[i].RelPosition = foot + nose * d.dotProduct(ahead) + Vector3::UNIT_Y * (d.dotProduct(up) + 0.07f) + side * d.dotProduct(right);
            N[i].AbsPosition = N[i].RelPosition + ar_origin; N[i].Velocity = Vector3::ZERO; N[i].Forces = Vector3::ZERO;
        }
        b.down = false; b.up = 0.f; b.tip = 0.f; b.want = b.lean = b.was = b.rate = b.bend = 0.f; this->UpdateBoundingBoxes(); this->calculateAveragePosition();
    }
    for (int i = 0; i < ar_num_nodes; i++) if (frame(i)) N[i].nd_immovable = on;
    b.held = on; this->rigitStir();
}

void Actor::takeBike(bool held, bool down)
{
    if (!this->isBike() || m_ride.on >= 0) return; RigItBike& b = m_bike; for (int i = 0; i < ar_num_nodes; i++) ar_nodes[i].nd_immovable = false;
    b.held = held; b.down = down && !held; b.up = b.tip = b.rate = b.bend = b.slide = 0.f; b.fresh = true;
    if (held) for (int i = 0; i < ar_num_nodes; i++) { const std::string& n = ar_nodes_name[i]; for (const char* k : { "fr_", "st_", "sh_", "ls_", "hd_" }) if (n.compare(0, 3, k) == 0) { ar_nodes[i].nd_immovable = true; ar_nodes[i].Velocity = Vector3::ZERO; } }
    this->rigitStir();
}

void Actor::seeBike()
{
    if (!this->isBike()) return; RigItBike& b = m_bike; const node_t* N = ar_nodes; const int* m = b.mid;
    Vector3 ahead = N[m[0]].RelPosition + N[m[1]].RelPosition - N[m[2]].RelPosition - N[m[3]].RelPosition; if (ahead.normalise() < 1e-4f) return; Vector3 right = N[m[0]].RelPosition + N[m[2]].RelPosition - N[m[1]].RelPosition - N[m[3]].RelPosition; right -= ahead * right.dotProduct(ahead); if (right.normalise() < 1e-4f) return;
    const Vector3 up = right.crossProduct(ahead); Vector3 level = ahead.crossProduct(Vector3::UNIT_Y); if (level.normalise() < 0.2f) level = right; b.lean = std::atan2(up.dotProduct(level), up.dotProduct(level.crossProduct(ahead))); b.speed = N[m[0]].Velocity.dotProduct(ahead); b.fresh = true;
}

void Actor::rigitBike()
{
    RigItBike& b = m_bike; if (b.state < 0) return;
    if (b.state == 0)
    {
        b.state = -1; auto at = [&](const char* n) { return this->getNodeByName(n); };
        b.head[0] = at("hd_B"); b.head[1] = at("hd_T"); b.grip[0] = at("bk_GL"); b.grip[1] = at("bk_GR"); b.mid[0] = at("fr_A3Rd"); b.mid[1] = at("fr_A3Ld"); b.mid[2] = at("fr_A5Rd"); b.mid[3] = at("fr_A5Ld");
        const int f = at("fw_L"), r = at("rw_L"); if (f < 0 || r < 0) return; for (int n : { b.head[0], b.head[1], b.grip[0], b.grip[1], b.mid[0], b.mid[1], b.mid[2], b.mid[3] }) if (n < 0) return;
        for (int i = 0; i < 4; i++) b.seat[i] = at(("st_" + std::to_string(i)).c_str());
        for (int i = 0; i < ar_num_nodes; i++) if (!ar_nodes[i].nd_tyre_node && !ar_nodes[i].nd_rim_node) b.body.push_back(i);
        b.axle[0] = f; b.axle[1] = r; b.base = (ar_nodes[f].RelPosition - ar_nodes[r].RelPosition).length(); b.state = 1;
    }
    node_t* N = ar_nodes; const int* m = b.mid;

    // the rider is weight on the seat. His place on the saddle stays the same when the bike leans: he leans with it
    const bool ridden = App::GetGameContext()->GetPlayerActor().GetRef() == this || m_rigit_ridden;
    if (ridden != b.ridden) { const float kg = (ridden ? 1.f : -1.f) * 19.f; for (int i = 0; i < 4; i++) if (b.seat[i] >= 0) N[b.seat[i]].mass += kg; b.ridden = ridden; }

    Vector3 ahead = N[m[0]].RelPosition + N[m[1]].RelPosition - N[m[2]].RelPosition - N[m[3]].RelPosition; if (ahead.normalise() < 1e-4f) return;
    Vector3 right = N[m[0]].RelPosition + N[m[2]].RelPosition - N[m[1]].RelPosition - N[m[3]].RelPosition; right -= ahead * right.dotProduct(ahead); if (right.normalise() < 1e-4f) return;
    const Vector3 up = right.crossProduct(ahead); Vector3 level = ahead.crossProduct(Vector3::UNIT_Y); const bool flat = level.normalise() > 0.2f; if (!flat) level = right;
    b.lean = std::atan2(up.dotProduct(level), up.dotProduct(level.crossProduct(ahead))); if (b.fresh) { b.was = b.want = b.lean; b.fresh = false; }

    // how the whole of it moves and turns
    Vector3 com = Vector3::ZERO, vel = Vector3::ZERO; float kg = 0.f; for (int i : b.body) { kg += N[i].mass; com += N[i].RelPosition * N[i].mass; vel += N[i].Velocity * N[i].mass; } com /= kg; vel /= kg;
    float tipping = b.lean - b.was; if (tipping > 3.f) tipping -= Math::TWO_PI; else if (tipping < -3.f) tipping += Math::TWO_PI; b.was = b.lean; b.rate += (Math::Clamp(tipping / PHYSICS_DT, -12.f, 12.f) - b.rate) * 0.035f;
    const float v = vel.dotProduct(ahead); b.speed = v;

    // ---- where the turn goes. At a walk the bars say it, faster it is the lean, and that is as far as the tires let it
    const float s = ridden ? ar_hydro_dir_state : 0.f, v2 = std::max(v * v, 0.01f), tight = 0.72f / b.base, hold = GRAV * std::tan(0.24f + (b.most - 0.24f) * Turn01(std::abs(v), 2.5f, 8.f));
    const float bend = s * std::min(tight, hold / v2);                                  // one over the radius, to the right
    b.bend += Math::Clamp(bend - b.bend, -1.6f * PHYSICS_DT, 1.6f * PHYSICS_DT);
    const float stand = -0.13f;                                                         // on its stand it leans to the left
    float want = ridden ? std::atan(v2 * b.bend / GRAV) : stand;
    if (ridden && std::abs(v) < 1.2f) want += s * 0.03f;
    // leaning only pays when the tires really bring it round: on gravel, or asked for too much, he feels them let go and stays further up
    if (ridden && std::abs(v) > 3.f) { const float comes = std::atan(std::abs(v) * Math::Clamp(b.yaw * (want < 0.f ? -1.f : 1.f), 0.f, 4.f) / GRAV); b.feel += (comes - b.feel) * (comes > b.feel ? 0.01f : 0.002f); const float top = std::max(0.24f, b.feel + 0.26f); want = Math::Clamp(want, -top, top); } else b.feel = 0.f;
    const float quick = b.up > 0.f ? 0.9f : ridden ? 1.9f : 0.8f; b.want += Math::Clamp(want - b.want, -quick * PHYSICS_DT, quick * PHYSICS_DT); if (ridden && b.up <= 0.f) b.want = Math::Clamp(b.want, b.lean - 0.55f, b.lean + 0.55f); if (b.up > 0.f) b.up -= PHYSICS_DT;

    if (b.held) { b.want = b.lean; b.bend = 0.f; b.tip = 0.f; }
    else if (!b.down)
    {
        const float off = b.want - b.lean, tip = b.up > 0.f ? 50.f : ridden ? 75.f : 7.f;   // a stand holds only so much
        const float a = Math::Clamp((ridden ? 140.f : 85.f) * off - (ridden ? 24.f : 15.f) * b.rate, -tip, tip);
        // it turns about the line its tires stand on. Turned about its middle the tires would hold it back, and nine tenths of the push would go into the road
        float wheel = 0.f; for (int i = 0; i < ar_num_wheels; i++) wheel = std::max(wheel, ar_wheels[i].wh_radius); const Vector3 foot = (N[b.axle[0]].RelPosition + N[b.axle[1]].RelPosition) * 0.5f - up * wheel;
        b.push = a; const float lift = ahead.crossProduct(com - foot).y * a;      // leaned over, the push would also lift the whole bike off the road: that part is taken out
        for (int i : b.body) N[i].Forces += (ahead.crossProduct(N[i].RelPosition - foot) * a - Vector3(0.f, lift, 0.f)) * N[i].mass;
        // thrown from one side to the other it lags behind, that is no fall. Further down than any tire holds is one
        b.tip = (ridden ? std::abs(b.lean) > b.most + 0.34f : std::abs(off) > 0.45f) && b.up <= 0.f ? b.tip + PHYSICS_DT : 0.f; if (b.tip > 0.15f || (!flat && b.up <= 0.f)) b.down = true;
    }
    else { b.want = b.lean; b.bend = 0.f; }

    // ---- the bars
    Vector3 axis = N[b.head[1]].RelPosition - N[b.head[0]].RelPosition; axis.normalise(); const Vector3 bar = N[b.grip[1]].RelPosition - N[b.grip[0]].RelPosition; Vector3 rest = right - axis * right.dotProduct(axis); rest.normalise();
    const float now = -std::atan2(rest.crossProduct(bar).dotProduct(axis), rest.dotProduct(bar)); const float turn = (now - b.steer) / PHYSICS_DT; b.steer = now; b.slide += (turn - b.slide) * 0.05f;
    // does it come round as it should at this lean? If not, more bar: tires only push sideways when they are turned a little across the way they go
    const Vector3 vf = N[b.axle[0]].Velocity, vr = N[b.axle[1]].Velocity; b.yaw += ((vf - vr).dotProduct(level) / b.base - b.yaw) * 0.02f;
    const float should = GRAV * std::tan(Math::Clamp(b.lean, -0.9f, 0.9f)) / std::max(std::abs(v), 3.f); if (ridden && !b.down && v > 3.f) { const float calm = std::min(1.f, 6.f / std::abs(v)), lim = 0.16f * std::max(0.2f, calm); if (b.more * b.lean < 0.f) b.more *= 0.994f; b.more = Math::Clamp(b.more + (should - b.yaw) * 0.9f * calm * calm * PHYSICS_DT, -lim, lim); } else b.more *= 0.998f;   // the faster, the less bar it takes
    const float fast = Turn01(std::abs(v), 2.5f, 6.5f), lean_bend = GRAV * std::tan(Math::Clamp(b.lean, -1.f, 1.f)) / std::max(v2, 4.f);
    float to = b.down ? now : ridden ? std::atan(((1.f - fast) * s * tight * (1.f - 0.5f * Turn01(std::abs(v), 1.f, 4.f)) + fast * lean_bend) * b.base) + fast * (b.more + std::min(1.f, 6.f / std::max(std::abs(v), 1.f)) * (0.05f * std::tan(Math::Clamp(b.lean, -0.9f, 0.9f)) + 0.06f * (should - b.yaw))) : 0.45f; to = Math::Clamp(to, -0.75f, 0.75f);
    const float most_bar = ridden || b.down ? 160.f : 6.f;                               // parked it only falls over to the side. Pressed there, the front tire walked off and the whole bike went round in circles
    const Vector3 torque = axis * -(Math::Clamp(420.f * (to - now), -most_bar, most_bar) - 9.f * b.slide);
    const Vector3 f = torque.crossProduct(bar) / std::max(bar.squaredLength(), 0.05f); N[b.grip[1]].Forces += f; N[b.grip[0]].Forces -= f;
    const Vector3 arm = (N[m[0]].RelPosition + N[m[1]].RelPosition - N[m[2]].RelPosition - N[m[3]].RelPosition) * 0.5f, g = (-torque).crossProduct(arm) / std::max(arm.squaredLength(), 0.05f);
    for (int i = 0; i < 2; i++) { N[m[i]].Forces += g * 0.5f; N[m[i + 2]].Forces -= g * 0.5f; }

    // on its stand, with the steering locked over: it stays where it is, down to what rubber and a kickstand hold. Pushed harder than that it gives way
    if (!ridden && !b.down && !b.held && b.up <= 0.f && (b.parked || vel.length() < 0.5f))
    {
        const float most = 0.30f * kg * GRAV; for (int i = 0; i < 2; i++)
        {
            node_t& n = N[b.axle[i]]; const Vector3 at = ar_origin + n.RelPosition; if (!b.parked) b.stands[i] = at; Vector3 d = b.stands[i] - at; d.y = 0.f; const float far_ = d.length(); if (far_ > 0.10f) { b.stands[i] -= d * (1.f - 0.10f / far_); d *= 0.10f / far_; }
            Vector3 f = d * 7000.f - Vector3(n.Velocity.x, 0.f, n.Velocity.z) * 260.f; const float l = f.length(); if (l > most) f *= most / l; n.Forces += f;
        }
        b.parked = true;
    }
    else b.parked = false;

    // walking it back with the feet
    if (ridden && !b.down && ar_engine && ar_engine->isWalkingBack()) { const float push = Math::Clamp((-0.9f - v) * 400.f, -180.f, 180.f); for (int i : b.body) N[i].Forces += ahead * (push * N[i].mass / kg); }
}
