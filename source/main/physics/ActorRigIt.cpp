/*
    Rig It - game-specific vehicle functions, used by the game's scripts.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).

    Removable wheels and body parts, wear (tyre grip, brakes, shocks), paint and dirt,
    objects carried by hand, and locked doors.
*/

#include "Actor.h"

#include "Application.h"
#include "Collisions.h"
#include "DashBoardManager.h"
#include "Engine.h"
#include "FlexBody.h"
#include "GameContext.h"
#include "GfxActor.h"
#include "LooseItem.h"
#include "Terrain.h"

#include <OgreImage.h>
#include <OgreMaterial.h>
#include <OgreTechnique.h>
#include <OgreTextureManager.h>

using namespace Ogre;
using namespace RoR;

void Actor::rigitInitWheels()
{
    if ((int)m_rigit_wheels.size() == ar_num_wheels) return;
    m_rigit_wheels.resize(ar_num_wheels);
    for (int i = 0; i < ar_num_wheels; i++)
        m_rigit_wheels[i].friction = (ar_wheels[i].wh_num_nodes > 0) ? ar_wheels[i].wh_nodes[0]->friction_coef : 1.f;
}

bool Actor::isWheelRemoved(int wheel) const
{
    return wheel >= 0 && wheel < (int)m_rigit_wheels.size() && m_rigit_wheels[wheel].removed;
}

void Actor::setWheelRemoved(int wheel, bool removed)
{
    if (wheel < 0 || wheel >= ar_num_wheels) return;
    this->rigitInitWheels();
    m_rigit_wheels[wheel].removed = removed;
    this->rigitApplyWheels();
    if (m_gfx_actor) m_gfx_actor->SetWheelsVisible(true); // skips removed wheels
    if (ar_state == ActorState::LOCAL_SLEEPING) ar_state = ActorState::LOCAL_SIMULATED;
    ar_sleep_counter = 0.f;
}

void Actor::rigitApplyWheels() // also called after a reset, which knows nothing about removed parts
{
    for (int i = 0; i < (int)m_rigit_wheels.size(); i++)
    {
        const bool gone = m_rigit_wheels[i].removed;
        wheel_t& w = ar_wheels[i];
        w.wh_is_detached = gone;               // no drive, no brakes
        if (gone) { w.wh_speed = 0.f; w.wh_torque = 0.f; }
        for (int j = 0; j < w.wh_num_nodes; j++)
        {
            w.wh_nodes[j]->nd_no_ground_contact = gone;
            w.wh_nodes[j]->friction_coef = m_rigit_wheels[i].friction * m_rigit_wheels[i].grip * m_slow_grip;
        }
        for (int j = 0; j < w.wh_num_rim_nodes; j++)
            w.wh_rim_nodes[j]->nd_no_ground_contact = gone;
    }
}

void Actor::setOdometer(double miles)
{
    if (!ar_dashboard || miles < 0.0) return;
    double below = std::fmod(miles * 10.0, 10.0); // tenths, turning all the time
    ar_dashboard->setFloat(DD_ODOMETER_6, (float)below);
    double unit = 1.0;
    for (int i = 5; i >= 0; i--, unit *= 10.0) // the others move along while the one to their right goes from 9 to 0
    {
        const double own = std::fmod(std::floor(miles / unit), 10.0) + std::max(0.0, below - 9.0);
        ar_dashboard->setFloat(DD_ODOMETER_0 + i, (float)own); below = own;
        ar_dashboard->setFloat(DD_ODOMETER_LCD_0 + i, (float)std::fmod(std::floor(miles / unit), 10.0));
    }
}

void Actor::rigitUntangleTires(float dt)
{
    this->rigitInitWheels();
    for (int i = 0; i < ar_num_wheels; i++)
    {
        wheel_t& w = ar_wheels[i]; RigItWheel& own = m_rigit_wheels[i]; const int n = w.wh_num_nodes;
        if (own.removed || n < 16 || n > 50 || !w.wh_axis_node_0 || !w.wh_axis_node_1) continue;

        // neighbours on one edge of the tread keep their distance, whatever the tire goes through
        const float gap = 2.f * w.wh_radius * std::sin(Math::TWO_PI / n);
        bool wrong = false;
        for (int j = 0; j < n && !wrong; j++)
        {
            const float d = w.wh_nodes[j]->RelPosition.distance(w.wh_nodes[(j + 2) % n]->RelPosition);
            wrong = !(d > gap * 0.62f && d < gap * 1.45f);
        }
        own.tangled = wrong ? own.tangled + dt : 0.f;
        if (own.tangled < 1.f) continue;
        own.tangled = 0.f;

        // where each node would be on a round tire that has turned as far as this one, by the vote of all of them
        const Vector3 hub = w.wh_axis_node_0->RelPosition, axis = (w.wh_axis_node_1->RelPosition - hub).normalisedCopy(), u = axis.perpendicular(), v = axis.crossProduct(u);
        float turn = 0.f, way = 1.f, best = -1.f, side[2] = {0.f, 0.f}; Vector3 vel = Vector3::ZERO;
        for (int s = -1; s <= 1; s += 2)
        {
            float x = 0.f, y = 0.f;
            for (int j = 0; j < n; j++) { const Vector3 d = w.wh_nodes[j]->RelPosition - hub; const float a = std::atan2(d.dotProduct(v), d.dotProduct(u)) - s * j * Math::TWO_PI / n; x += std::cos(a); y += std::sin(a); }
            if (x * x + y * y > best) { best = x * x + y * y; turn = std::atan2(y, x); way = (float)s; }
        }
        for (int j = 0; j < n; j++) { side[j % 2] += (w.wh_nodes[j]->RelPosition - hub).dotProduct(axis) * 2.f / n; vel += w.wh_nodes[j]->Velocity / (float)n; }
        int put = 0;
        for (int j = 0; j < n; j++)
        {
            const float a = turn + way * j * Math::TWO_PI / n;
            const Vector3 at = hub + axis * side[j % 2] + (u * std::cos(a) + v * std::sin(a)) * w.wh_radius;
            if (at.squaredDistance(w.wh_nodes[j]->RelPosition) < gap * gap * 0.2f) continue;
            w.wh_nodes[j]->RelPosition = at; w.wh_nodes[j]->AbsPosition = ar_origin + at; w.wh_nodes[j]->Velocity = vel; w.wh_nodes[j]->Forces = Vector3::ZERO; put++;
        }
        LOG(fmt::format("[RigIt] tire {} of {} was tangled, {} nodes put back", i, ar_filename, put));
    }
}

bool Actor::isWheelOnGround(int wheel) const
{
    if (wheel < 0 || wheel >= ar_num_wheels) return false;
    const wheel_t& w = ar_wheels[wheel];
    for (int j = 0; j < w.wh_num_nodes; j++)
        if (w.wh_nodes[j]->nd_has_ground_contact || w.wh_nodes[j]->nd_has_mesh_contact) return true;
    return false;
}

Vector3 Actor::getWheelCentre(int wheel) const
{
    if (wheel < 0 || wheel >= ar_num_wheels) return Vector3::ZERO;
    return (ar_wheels[wheel].wh_axis_node_0->AbsPosition + ar_wheels[wheel].wh_axis_node_1->AbsPosition) * 0.5f;
}

void Actor::setWheelCondition(int wheel, float grip, float brakes)
{
    if (wheel < 0 || wheel >= ar_num_wheels) return;
    this->rigitInitWheels();
    m_rigit_wheels[wheel].grip = Math::Clamp(grip, 0.05f, 2.f);
    m_rigit_wheels[wheel].brakes = Math::Clamp(brakes, 0.f, 2.f);
    this->rigitApplyWheels();
}

void Actor::setWheelPressure(int wheel, float pressure)
{
    if (wheel < 0 || wheel >= ar_num_wheels) return;
    this->rigitInitWheels();
    RigItWheel& w = m_rigit_wheels[wheel]; const wheel_t& on = ar_wheels[wheel];
    if (w.beams.empty() && on.wh_num_nodes > 0)
    {
        // the air is in the beams between the hub and the tread
        auto tread = [&on](const node_t* n) { for (int j = 0; j < on.wh_num_nodes; j++) if (on.wh_nodes[j] == n) return true; return false; };
        for (int i = 0; i < ar_num_beams; i++)
        {
            const beam_t& b = ar_beams[i]; const bool a1 = b.p1 == on.wh_axis_node_0 || b.p1 == on.wh_axis_node_1, a2 = b.p2 == on.wh_axis_node_0 || b.p2 == on.wh_axis_node_1;
            if (b.bm_type == BEAM_VIRTUAL || a1 == a2 || !tread(a1 ? b.p2 : b.p1)) continue;
            w.beams.push_back(i); w.stiff.push_back(std::make_pair(b.k, b.d));
        }
    }
    pressure = Math::Clamp(pressure, 0.f, 1.6f); if (std::abs(pressure - w.air) < 0.004f) return;
    w.air = pressure; const float k = 0.05f + 0.95f * std::pow(pressure, 1.4f), d = 1.f + 1.4f * std::max(0.f, 1.f - pressure); // a flat one still has its rubber: softer than that, it jumped about and shook the truck to bits
    for (size_t i = 0; i < w.beams.size(); i++) { ar_beams[w.beams[i]].k = w.stiff[i].first * k; ar_beams[w.beams[i]].d = w.stiff[i].second * d; }
    this->rigitStir();
}

void Actor::setShockCondition(int shock, float spring, float damping)
{
    if (shock < 0 || shock >= ar_num_shocks) return;
    if (m_rigit_shocks.empty())
        for (int i = 0; i < ar_num_shocks; i++)
            m_rigit_shocks.push_back(std::make_pair(ar_beams[ar_shocks[i].beamid].k, ar_beams[ar_shocks[i].beamid].d));
    ar_beams[ar_shocks[shock].beamid].k = m_rigit_shocks[shock].first  * Math::Clamp(spring, 0.02f, 3.f);
    ar_beams[ar_shocks[shock].beamid].d = m_rigit_shocks[shock].second * Math::Clamp(damping, 0.02f, 3.f);
}

void Actor::setPartHidden(std::string const& mesh, bool hidden)
{
    if (!m_gfx_actor) return;
    for (FlexBody* fb : m_gfx_actor->GetFlexbodies())
        if (fb->getOrigMeshName() == mesh)
            fb->fb_camera_mode_active = hidden ? CAMERA_MODE_ALWAYS_HIDDEN : fb->fb_camera_mode_orig;
}

// The pickup and its parts are coloured by one small palette (4x4 swatches, see rigit/tools/truck). A painted
// part gets its own copy with the two paint swatches replaced and dirt mixed into whatever faces the road.
void RoR::MakePaintTexture(std::string const& name, ColourValue main, ColourValue lower, float dirt, ColourValue trim)
{
    static const float DIRT_SHARE[16] = { 0.85f, 1.f, 0.7f, 0.7f, 0.6f, 0.9f, 0.6f, 0.45f, 0.45f, 0.45f, 0.f, 0.4f, 1.f, 0.7f, 0.7f, 0.7f };
    static std::vector<ColourValue> s_swatch;
    const ColourValue MUD(0.33f, 0.25f, 0.17f);
    if (s_swatch.empty())
    {
        Image img;
        img.load("pickup_palette.png", ResourceGroupManager::getSingleton().findGroupContainingResource("pickup_palette.png"));
        const int cell = (int)img.getWidth() / 4;
        for (int c = 0; c < 16; c++) s_swatch.push_back(img.getColourAt((c % 4) * cell + cell / 2, (c / 4) * cell + cell / 2, 0));
    }
    dirt = Math::Clamp(dirt, 0.f, 1.f) * 0.85f;
    const int CELL = 4, SIZE = CELL * 4;
    uchar px[SIZE * SIZE * 3];
    for (int c = 0; c < 16; c++)
    {
        const float d = dirt * DIRT_SHARE[c];
        const ColourValue col = ((c == 0) ? main : (c == 1) ? lower : (c == 10 && trim.r >= 0.f) ? trim : s_swatch[c]) * (1.f - d) + MUD * d;
        const uchar rgb[3] = { (uchar)(Math::Clamp(col.r, 0.f, 1.f) * 255.f), (uchar)(Math::Clamp(col.g, 0.f, 1.f) * 255.f), (uchar)(Math::Clamp(col.b, 0.f, 1.f) * 255.f) };
        for (int y = (c / 4) * CELL; y < (c / 4 + 1) * CELL; y++)
            for (int x = (c % 4) * CELL; x < (c % 4 + 1) * CELL; x++)
                for (int k = 0; k < 3; k++) px[(y * SIZE + x) * 3 + k] = rgb[k];
    }
    Image out;
    out.loadDynamicImage(px, SIZE, SIZE, 1, PF_BYTE_RGB);
    TextureManager::getSingleton().loadImage(name, ResourceGroupManager::INTERNAL_RESOURCE_GROUP_NAME, out, TEX_TYPE_2D, 0);
}

// Hold the whole object rigidly at a pose, undeformed and at rest. Call every frame while it is carried.
void Actor::carryTo(Vector3 centre, Quaternion rot)
{
    Vector3 mid = Vector3::ZERO;
    for (int i = 0; i < ar_num_nodes; i++) mid += ar_nodes_spawn_offsets[i];
    mid /= (float)ar_num_nodes;
    for (int i = 0; i < ar_num_nodes; i++)
    {
        ar_nodes[i].AbsPosition = centre + rot * (ar_nodes_spawn_offsets[i] - mid);
        ar_nodes[i].RelPosition = ar_nodes[i].AbsPosition - ar_origin;
        ar_nodes[i].Velocity = Vector3::ZERO;
        ar_nodes[i].Forces = Vector3::ZERO;
    }
    if (ar_nodes[0].RelPosition.squaredLength() > 10000.f) this->UpdatePhysicsOrigin();
    if (ar_state == ActorState::LOCAL_SLEEPING) ar_state = ActorState::LOCAL_SIMULATED;
    ar_sleep_counter = 0.f;
    this->UpdateBoundingBoxes();
    this->calculateAveragePosition();
}

void Actor::wakeUp()
{
    if (ar_state == ActorState::LOCAL_SLEEPING) ar_state = ActorState::LOCAL_SIMULATED;
    ar_sleep_counter = 0.f;
}

float Actor::getBent(int third)
{
    float lo = 1e9f, hi = -1e9f; for (int i = 0; i < ar_num_nodes; i++) if (!ar_nodes[i].nd_tyre_node && !ar_nodes[i].nd_rim_node) { lo = std::min(lo, ar_nodes_spawn_offsets[i].x); hi = std::max(hi, ar_nodes_spawn_offsets[i].x); }
    int all = 0; float bent = 0.f;
    for (int i = 0; i < ar_num_beams; i++)
    {
        const beam_t& b = ar_beams[i];
        if (!b.p1 || !b.p2 || b.bm_inter_actor || b.bm_type != BEAM_NORMAL || b.bounded != NOSHOCK || b.refL < 0.02f || b.p1->nd_tyre_node || b.p2->nd_tyre_node || b.p1->nd_rim_node || b.p2->nd_rim_node) continue;
        const float x = (ar_nodes_spawn_offsets[b.p1->pos].x + ar_nodes_spawn_offsets[b.p2->pos].x) * 0.5f; if (Math::Clamp((int)((x - lo) / std::max(0.1f, hi - lo) * 3.f), 0, 2) != third) continue;
        all++; if (b.bm_broken) bent += 1.f; else bent += Math::Clamp((std::abs(b.L / b.refL - 1.f) - 0.004f) / 0.03f, 0.f, 1.f);
    }
    return all > 0 ? bent / all : 0.f;
}

void Actor::crush(Vector3 dv, Vector3 world)
{
    const float hard = dv.length(); if (hard < 3.f || hard > 80.f) return; const bool side = std::abs(dv.z) > std::abs(dv.x); if (std::abs(dv.y) > std::max(std::abs(dv.x), std::abs(dv.z))) return;     // on its wheels: that is for the springs
    AxisAlignedBox box; for (int i = 0; i < ar_num_nodes; i++) if (!ar_nodes[i].nd_tyre_node && !ar_nodes[i].nd_rim_node) box.merge(ar_nodes_spawn_offsets[i]);
    const Vector3 lo = box.getMinimum(), hi = box.getMaximum(); const float deep = Math::Clamp((hard - 3.f) * 0.022f, 0.f, 0.42f), zone = side ? 0.70f : 0.85f; const float at = (std::rand() % 1000) / 1000.f;      // a corner more than the other
    // where a place on the truck ends up
    auto pushed = [&](Vector3 p)
    {
        const float d = side ? (dv.z < 0.f ? hi.z - p.z : p.z - lo.z) : (dv.x > 0.f ? p.x - lo.x : hi.x - p.x); if (d > zone) return p; float k = 1.f - std::max(0.f, d) / zone; k = k * std::sqrt(k) * deep;
        if (side) { const float m = lo.x + (hi.x - lo.x) * (0.3f + 0.4f * at); k *= 0.7f * std::max(0.f, 1.f - std::abs(p.x - m) / 1.5f); p.z += dv.z < 0.f ? -k : k; } else { const float w = (p.z - lo.z) / std::max(0.1f, hi.z - lo.z); k *= 0.72f + 0.56f * (at < 0.5f ? 1.f - w : w); p.x += dv.x > 0.f ? k : -k; p.y -= k * 0.25f * Math::Clamp((p.y - lo.y - 0.35f) * 1.6f, 0.f, 1.f); }
        return p;
    };
    auto running = [&](node_t const* n) { const std::string& s = ar_nodes_name[n->pos]; return s.size() > 2 && ((s[0] == 'h' && s[2] == '_') || s.compare(0, 3, "ax_") == 0); };       // hubs and axle: the parts of the running gear wear, they don't fold up
    for (int i = 0; i < ar_num_beams; i++)
    {
        beam_t& b = ar_beams[i]; if (!b.p1 || !b.p2 || running(b.p1) || running(b.p2) || b.bm_inter_actor || b.bm_broken || b.bm_type != BEAM_NORMAL || b.bounded != NOSHOCK || b.refL < 0.02f || b.p1->nd_tyre_node || b.p2->nd_tyre_node || b.p1->nd_rim_node || b.p2->nd_rim_node) continue;
        const Vector3 p = ar_nodes_spawn_offsets[b.p1->pos], q = ar_nodes_spawn_offsets[b.p2->pos]; const float was = p.distance(q), now = pushed(p).distance(pushed(q)); if (was < 0.02f || std::abs(now - was) < 0.0005f) continue; b.L = std::max(b.refL * 0.45f, b.L * Math::Clamp(now / was, 0.6f, 1.25f));
    }
    // steel that gives doesn't throw it back
    world.y = 0.f; if (world.normalise() < 0.1f) return; float away = 0.f, mass = 0.f; for (int i = 0; i < ar_num_nodes; i++) { away += ar_nodes[i].Velocity.dotProduct(world) * ar_nodes[i].mass; mass += ar_nodes[i].mass; }
    if (mass > 0.f) away /= mass; if (away > 0.f) for (int i = 0; i < ar_num_nodes; i++) ar_nodes[i].Velocity -= world * (away * 0.72f); this->wakeUp();
}

/// The same beams as in getBent()
void Actor::pullStraight(int third, float part)
{
    float lo = 1e9f, hi = -1e9f; for (int i = 0; i < ar_num_nodes; i++) if (!ar_nodes[i].nd_tyre_node && !ar_nodes[i].nd_rim_node) { lo = std::min(lo, ar_nodes_spawn_offsets[i].x); hi = std::max(hi, ar_nodes_spawn_offsets[i].x); }
    part = Math::Clamp(part, 0.f, 1.f); this->wakeUp();
    for (int i = 0; i < ar_num_beams; i++)
    {
        beam_t& b = ar_beams[i];
        if (!b.p1 || !b.p2 || b.bm_inter_actor || b.bm_type != BEAM_NORMAL || b.bounded != NOSHOCK || b.refL < 0.02f || b.p1->nd_tyre_node || b.p2->nd_tyre_node || b.p1->nd_rim_node || b.p2->nd_rim_node) continue;
        const float x = (ar_nodes_spawn_offsets[b.p1->pos].x + ar_nodes_spawn_offsets[b.p2->pos].x) * 0.5f; if (Math::Clamp((int)((x - lo) / std::max(0.1f, hi - lo) * 3.f), 0, 2) != third) continue;
        if (b.bm_broken) { b.L = (b.p1->AbsPosition - b.p2->AbsPosition).length(); if (std::abs(b.L / b.refL - 1.f) > 0.6f) continue; b.bm_broken = b.bm_disabled = false; }      // torn off for good: that needs a new part
        b.L += (b.refL - b.L) * part; b.maxposstress = b.default_beam_deform; b.maxnegstress = -b.default_beam_deform; b.minmaxposnegstress = b.default_beam_deform; b.strength = b.initial_beam_strength;
    }
}

void Actor::pushBy(Vector3 const& force, float steer)
{
    m_push = force; m_push_steer = Math::Clamp(steer, -1.f, 1.f); m_push_time = 0.25f; this->wakeUp();
}

// ---------------------------------------------------------------- jacks and stands

void Actor::setProp(int i, std::string const& a, std::string const& b, float top, float below, float grip)
{
    if (i < 0 || i >= RIGIT_PROPS) return;
    RigItProp& p = m_props[i]; const int na = this->getNodeByName(a), nb = b.empty() ? na : this->getNodeByName(b);
    if (na < 0 || nb < 0) { p = RigItProp(); return; }
    if (!p.on || p.a != a || p.b != b)
    {
        const Vector3 at = (ar_nodes[na].AbsPosition + ar_nodes[nb].AbsPosition) * 0.5f;
        p = RigItProp(); p.a = a; p.b = b; p.x = p.x0 = at.x; p.z = p.z0 = at.z; p.on = true;
    }
    p.na = na; p.nb = nb; p.below = below; p.grip = grip;
    if (std::abs(p.top - top) > 1e-4) { p.top = top; this->wakeUp(); }
}

void Actor::clearProp(int i) { if (i >= 0 && i < RIGIT_PROPS && (m_props[i].on || m_props[i].gone)) { m_props[i] = RigItProp(); this->wakeUp(); } }

void Actor::rigitPropForces()
{
    const float K = 5e5f, C = 2600.f, SIDE = 9e4f, SIDE_C = 1200.f, OFF = 0.13f; // N/m, Ns/m; a pad is about as wide as a hand
    for (RigItProp& p : m_props)
    {
        if (!p.on || p.gone) continue;
        node_t &a = ar_nodes[p.na], &b = ar_nodes[p.nb];
        const Vector3 at = (a.RelPosition + b.RelPosition) * 0.5f, v = (a.Velocity + b.Velocity) * 0.5f;      // exact, unlike the places in the world
        const float in = (float)(p.top - (double)ar_origin.y) - (at.y - p.below), dx = (float)((double)ar_origin.x - p.x) + at.x, dz = (float)((double)ar_origin.z - p.z) + at.z;
        const float hx = (float)(p.x - p.x0), hz = (float)(p.z - p.z0);
        if (in <= 0.f) { p.load *= 0.99f; if (dx * dx + dz * dz > OFF * OFF) p.gone = true; continue; }
        if (dx * dx + dz * dz > OFF * OFF) { p.gone = true; continue; }
        const float up = Math::Clamp(K * in - C * v.y, 0.f, 6e4f), most = std::max(200.f, up * p.grip);
        Vector3 f(-SIDE * dx - SIDE_C * v.x, 0.f, -SIDE * dz - SIDE_C * v.z); const float len = f.length();
        if (len > most) // it slides, or rolls if it has wheels
        {
            f *= most / len; const float k = std::min(1.f, (len - most) / (SIDE * std::max(0.001f, std::sqrt(dx * dx + dz * dz)))); p.x += dx * k; p.z += dz * k;
            if (p.grip > 0.3f && hx * hx + hz * hz > OFF * OFF) { p.gone = true; continue; }
        }
        f.y = up; p.load += (up - p.load) * 0.004f;
        if (p.na == p.nb) a.Forces += f; else { a.Forces += f * 0.5f; b.Forces += f * 0.5f; }
    }
}

// ---------------------------------------------------------------- hit by a friend's truck

void Actor::takeHit(Vector3 push, Vector3 at)
{
    if (ar_state == ActorState::NETWORKED_OK || ar_num_nodes < 4) return; const float kg = std::max(200.f, this->getTotalMass(false)); this->wakeUp(); ar_sleep_counter = 0.f;
    Vector3 dv = push / kg; const float most = 14.f; if (dv.length() > most) dv *= most / dv.length();
    Vector3 mid = Vector3::ZERO; for (int i = 0; i < ar_num_nodes; i++) mid += ar_nodes[i].AbsPosition; mid /= (float)ar_num_nodes; Vector3 arm = at - mid; if (arm.length() > 4.f) arm *= 4.f / arm.length();
    // it turns about its middle, too: flat on the road, a truck is about 1.4 m around
    const float spin = Math::Clamp((arm.z * dv.x - arm.x * dv.z) / 1.96f, -3.f, 3.f);
    for (int i = 0; i < ar_num_nodes; i++) { const Vector3 r = ar_nodes[i].AbsPosition - mid; ar_nodes[i].Velocity += dv + Vector3(spin * r.z, 0.f, -spin * r.x); }
}

// ---------------------------------------------------------------- sway bars

/// How the ground leans under it, and whether it stands on it at all. In the air, on its side or on the roof nothing holds it: a crash is still a crash
void Actor::rigitLookAtLean()
{
    RigItSway& s = m_sway; s.on = false; static const char* AT[2] = { "fr_A3", "fr_B1" };
    if (!ar_engine || !ar_engine->hasPowertrain()) return;
    for (int i = 0; i < 2; i++) { s.l[i] = this->getNodeByName(std::string(AT[i]) + "Ld"); s.r[i] = this->getNodeByName(std::string(AT[i]) + "Rd"); if (s.l[i] < 0 || s.r[i] < 0) return; }
    int down = 0; for (int i = 0; i < ar_num_wheels; i++) if (!ar_wheels[i].wh_is_detached && this->isWheelOnGround(i)) down++;
    if (down < 1) return;
    const Vector3 l = (ar_nodes[s.l[0]].AbsPosition + ar_nodes[s.l[1]].AbsPosition) * .5f, r = (ar_nodes[s.r[0]].AbsPosition + ar_nodes[s.r[1]].AbsPosition) * .5f, mid = (l + r) * .5f; Vector3 side = l - r; side.y = 0.f; if (side.squaredLength() < .01f) return; side.normalise();
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); const float TRACK = .85f; const Vector3 a = mid + side * TRACK, b = mid - side * TRACK; const float ya = c->getSurfaceHeightBelow(a.x, a.z, mid.y), yb = c->getSurfaceHeightBelow(b.x, b.z, mid.y);
    s.ground = Math::Clamp(std::atan2(ya - yb, 2.f * TRACK), -.45f, .45f);      // more than that is a wall, not a slope
    s.most = this->getTotalMass(false) * 9.81f * TRACK * .75f; s.on = true;
}

void Actor::rigitBars()
{
    static const char* AT[2][2][2] = { { { "hL_BL", "fr_STL" }, { "hR_BL", "fr_STR" } }, { { "ax_LI", "fr_RTL" }, { "ax_RI", "fr_RTR" } } };
    for (int i = 0; i < 2; i++)
    {
        RigItBar& b = m_bars[i]; b.on = b.k > 0.f; if (!b.on) continue;
        for (int s = 0; s < 2; s++) { b.hub[s] = this->getNodeByName(AT[i][s][0]); b.body[s] = this->getNodeByName(AT[i][s][1]); if (b.hub[s] < 0 || b.body[s] < 0) b.on = false; }
    }
}

/// Every joint of a real suspension sits in rubber, and that rubber swallows vibrations. Beams don't: a wheel that slides sideways at 50 mph began to
/// whirl, toe and camber in turns, ten times a second and up to twenty degrees, and the car jumped about (Kumo, 0.6.6). So each axle resists being
/// twisted against the body. How fast it turns is all that counts here, where it points is up to the links.
void Actor::rigitBushings()
{
    const float K = 400.f;      // Nm for one radian a second
    if (ar_num_wheels == 0 || K <= 0.f || ar_main_camera_node_dir == ar_main_camera_node_roll) return;
    node_t const& o = ar_nodes[ar_main_camera_node_pos]; node_t const& d = ar_nodes[ar_main_camera_node_dir]; node_t const& r = ar_nodes[ar_main_camera_node_roll];
    Vector3 e[3] = { o.RelPosition - d.RelPosition, o.RelPosition - r.RelPosition, Vector3::ZERO }, v[3] = { o.Velocity - d.Velocity, o.Velocity - r.Velocity, Vector3::ZERO };
    const float a = e[0].length(), b = e[1].length(); if (a < 0.05f || b < 0.05f) return; e[0] /= a; v[0] /= a; e[1] /= b; v[1] /= b; e[2] = e[0].crossProduct(e[1]); v[2] = v[0].crossProduct(e[1]) + e[0].crossProduct(v[1]);
    const Vector3 body = (e[0].crossProduct(v[0]) + e[1].crossProduct(v[1]) + e[2].crossProduct(v[2])) * 0.5f;      // how fast the body turns
    for (int i = 0; i < ar_num_wheels; i++)
    {
        wheel_t& w = ar_wheels[i]; if (w.wh_is_detached || !w.wh_axis_node_0 || !w.wh_axis_node_1) continue;
        Vector3 axle = w.wh_axis_node_1->RelPosition - w.wh_axis_node_0->RelPosition; const float len = axle.length(); if (len < 0.08f) continue; axle /= len;
        Vector3 rate = axle.crossProduct((w.wh_axis_node_1->Velocity - w.wh_axis_node_0->Velocity) / len) - (body - axle * axle.dotProduct(body));      // toe and camber, not the rolling
        const float most = 40.f, s = rate.length(); if (s > most) rate *= most / s;
        const Vector3 f = (rate * -K).crossProduct(axle) / len; w.wh_axis_node_1->Forces += f; w.wh_axis_node_0->Forces -= f;
    }
}

void Actor::rigitSwayForces()
{
    // the real bars: the wheel that is pushed up further takes the other one along. Between hub and tower on each side, so it pushes nothing around by itself
    for (RigItBar const& b : m_bars)
    {
        if (!b.on) continue; Vector3 dir[2]; float len[2], rate[2];
        for (int s = 0; s < 2; s++) { const node_t& h = ar_nodes[b.hub[s]]; const node_t& t = ar_nodes[b.body[s]]; dir[s] = t.RelPosition - h.RelPosition; len[s] = dir[s].normalise(); rate[s] = (t.Velocity - h.Velocity).dotProduct(dir[s]); }
        const float far_ = len[0] - len[1]; if (len[0] < .1f || len[1] < .1f || len[0] > 1.5f || len[1] > 1.5f) continue;      // torn off
        const float f = b.k * Math::Clamp(far_, -.16f, .16f) + b.k * .012f * Math::Clamp(rate[0] - rate[1], -3.f, 3.f);
        for (int s = 0; s < 2; s++) { const Vector3 p = dir[s] * (s == 0 ? f : -f); ar_nodes[b.hub[s]].Forces += p; ar_nodes[b.body[s]].Forces -= p; }
    }
    RigItSway const& s = m_sway; if (!s.on) return; float y = 0.f, v = 0.f, w = 0.f; for (int i = 0; i < 2; i++) { const Vector3 d = ar_nodes[s.l[i]].RelPosition - ar_nodes[s.r[i]].RelPosition; w += d.length() * .5f; y += d.y * .5f; v += (ar_nodes[s.l[i]].Velocity.y - ar_nodes[s.r[i]].Velocity.y) * .5f; }
    if (w < .2f) return; const float lean = std::asin(Math::Clamp(y / w, -1.f, 1.f)) - s.ground, rate = v / w, far_ = std::abs(lean);
    // nothing for the first two degrees, everything it has from fourteen on, and past fifty it is lost
    float k = Math::Clamp((far_ - .035f) / .21f, 0.f, 1.f) * Math::Clamp((.96f - far_) / .2f, 0.f, 1.f); if (k <= 0.f) return;
    const float turn = Math::Clamp(-(lean > 0.f ? k : -k) * s.most - rate * s.most * .35f * k, -s.most, s.most), f = turn / w * .5f;
    for (int i = 0; i < 2; i++) { ar_nodes[s.l[i]].Forces.y += f; ar_nodes[s.r[i]].Forces.y -= f; }
}

void Actor::setStartBlocked(bool blocked)
{
    if (!ar_engine) return;
    ar_engine->setStartBlocked(blocked);
    // a dead vehicle is in neutral, so it can be pushed and towed; otherwise the automatic's hill hold clamps its brakes
    if (ar_engine->hasPowertrain())
    {
        if (blocked) { ar_engine->autoShiftSet(Engine::NEUTRAL); ar_brake = 0.f; }
        else if (ar_engine->getAutoShift() == Engine::NEUTRAL && !ar_engine->isRunning()) ar_engine->autoShiftSet(Engine::PARK);
    }
    else if (blocked) { ar_engine->autoShiftSet(Engine::NEUTRAL); ar_brake = 0.f; }
    else if (ar_engine->getAutoShift() == Engine::NEUTRAL) ar_engine->autoShiftSet(Engine::DRIVE);
}

void Actor::setParkingBrake(bool on)
{
    if (on != ar_parking_brake) this->parkingbrakeToggle();
    if (on) ar_brake = 0.f;
}

std::string Actor::getDriveDebug()
{
    std::string s = "brake " + TOSTRING(ar_brake) + " pbrake " + TOSTRING((int)ar_parking_brake) + " pitch " + TOSTRING(Degree(Math::ASin(getDirection().y)).valueDegrees()) + " wheels";
    for (int i = 0; i < ar_num_wheels; i++)
        s += " " + TOSTRING(ar_wheels[i].wh_speed) + "/" + TOSTRING(ar_wheels[i].wh_torque) + (ar_wheels[i].wh_is_detached ? "x" : "") + "tc" + TOSTRING(ar_wheels[i].wh_tc_coef);
    { auto f = [](float v) { char c[24]; snprintf(c, 24, "%.2f", v); return std::string(c); }; s += " steer " + f(ar_hydro_dir_command) + "/" + f(ar_hydro_dir_state) + " front " + f(m_steer_front) + " rear " + f(m_steer_rear); const Vector3 ahead = this->getDirection(), right = ahead.crossProduct(Vector3::UNIT_Y).normalisedCopy(), up = right.crossProduct(ahead);
      for (int i = 0; i < ar_num_wheels; i++) { Vector3 a = ar_wheels[i].wh_axis_node_1->RelPosition - ar_wheels[i].wh_axis_node_0->RelPosition; a.normalise(); if (a.dotProduct(right) < 0.f) a = -a; s += " toe" + f(-Degree(Math::ASin(a.dotProduct(ahead))).valueDegrees()) + " cam" + f(Degree(Math::ASin(a.dotProduct(up))).valueDegrees()) + " h" + f(ar_wheels[i].wh_axis_node_0->AbsPosition.y); } }
    if (m_bike.state > 0) { char c[160]; snprintf(c, 160, " P%d e %.3f %.3f BIKE want %.1f push %.1f rate %.2f yaw %.2f more %.3f brake %.2f", (int)m_bike.parked, (m_bike.stands[0] - ar_origin - ar_nodes[m_bike.axle[0]].RelPosition).length(), (m_bike.stands[1] - ar_origin - ar_nodes[m_bike.axle[1]].RelPosition).length(), m_bike.want * 57.3f, m_bike.push, m_bike.rate, m_bike.yaw, m_bike.more, ar_brake); s += c; }
    return s;
}

// ---- coupling: which vehicle hangs on a hook group, and does it brake and light up along with this one

int Actor::getHookedActor(int group)
{
    for (hook_t& h : ar_hooks)
        if (h.hk_group == group && h.hk_locked != UNLOCKED && h.hk_locked_actor) return h.hk_locked_actor->ar_instance_id;
    return -1;
}

bool Actor::isHookTight(int group)
{
    for (hook_t& h : ar_hooks) if (h.hk_group == group && h.hk_locked == LOCKED) return true;
    return false;
}

void Actor::followPedals(Actor* leader)
{
    if (!leader || leader == this) return;
    ar_brake = leader->ar_brake; ar_parking_brake = leader->ar_parking_brake;
    this->importLightStateMask(leader->getLightStateMask());
}
