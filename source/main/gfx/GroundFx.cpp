/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "GroundFx.h"

#include "Actor.h"
#include "ActorManager.h"
#include "Application.h"
#include "CameraManager.h"
#include "Character.h"
#include "Collisions.h"
#include "ContentManager.h"
#include "Coop.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "LooseItem.h"
#include "Terrain.h"
#include "Wavefield.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <fmt/format.h>

using namespace Ogre;
using namespace RoR;

static uint32_t s_seed = 2463534242u;
static float Rnd(float a, float b) { s_seed ^= s_seed << 13; s_seed ^= s_seed >> 17; s_seed ^= s_seed << 5; return a + (b - a) * (float)(s_seed & 0xffffff) / 16777215.f; }
static float To01(float x) { return Math::Clamp(x, 0.f, 1.f); }
static float FlatLen(Vector3 const& v) { return std::hypot(v.x, v.z); }
static Vector3 Around(float side, float up) { return Vector3(Rnd(-side, side), Rnd(0.f, up), Rnd(-side, side)); }

/// Dry and finely ground, so a little paler than what it lies on. In the order of `Ground`
static const ColourValue DUST_OF[] = { ColourValue(.50f, .45f, .33f), ColourValue(.62f, .55f, .39f), ColourValue(.52f, .48f, .42f), ColourValue(.68f, .60f, .47f), ColourValue(.84f, .85f, .87f), ColourValue(.57f, .52f, .45f), ColourValue(.62f, .53f, .41f), ColourValue(.40f, .34f, .26f) };
static const ColourValue CLOD_OF[] = { ColourValue(.20f, .17f, .09f), ColourValue(.31f, .24f, .15f), ColourValue(.34f, .31f, .27f), ColourValue(.52f, .44f, .32f), ColourValue(.80f, .82f, .85f), ColourValue(.36f, .33f, .29f), ColourValue(.40f, .34f, .27f), ColourValue(.17f, .13f, .09f) };
static const float LOOSE[]     = { .55f, .95f, .50f, 1.05f, .70f, .85f, 1.f, 0.f };     // how much dust there is in it
static const float SOFT[]      = { .80f, 1.f, .20f, .90f, .90f, .35f, .35f, 1.6f };     // how much of it a spinning wheel throws

/// What a tire would stand on there. For vehicles that somebody else works out: here they are only shown, and touch nothing
static ground_model_t* Under(Vector3 const& at)
{
    node_t n; n.AbsPosition = at; n.mass = 1.f; Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); bool on = c->groundCollision(&n, PHYSICS_DT); on = c->nodeCollision(&n, PHYSICS_DT) || on; return on ? n.nd_last_collision_gm : nullptr;
}

void GroundFx::Load(SceneManager* sm)
{
    this->Clear(); m_node = sm->getRootSceneNode()->createChildSceneNode("GroundFx"); m_mesh = sm->createManualObject("GroundFx"); m_mesh->setDynamic(true); m_mesh->setCastShadows(false); m_mesh->setVisibilityFlags(DEPTHMAP_DISABLED); m_mesh->setVisible(false); m_node->attachObject(m_mesh);
    m_air.reserve(MAX_CLOUDS + MAX_BITS); m_order.reserve(MAX_CLOUDS + MAX_BITS); m_ground.clear(); m_ground_side = 0;
    if (!ResourceGroupManager::getSingleton().resourceExistsInAnyGroup("rigit_world_blend_a.png") || !ResourceGroupManager::getSingleton().resourceExistsInAnyGroup("rigit_world_blend_b.png")) return;
    try // the pictures the land is painted by, one layer over the other: the topmost that shows is what the wheels are in
    {
        Image a, b; a.load("rigit_world_blend_a.png", ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME); b.load("rigit_world_blend_b.png", ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME); const int n = (int)a.getWidth(); if ((int)b.getWidth() != n || (int)a.getHeight() != n || (int)b.getHeight() != n || n < 2) return;
        const PixelBox pa = a.getPixelBox(), pb = b.getPixelBox(); std::vector<uchar> ra(n * n * 4), rb(n * n * 4); PixelUtil::bulkPixelConversion(pa, PixelBox(n, n, 1, PF_BYTE_RGBA, ra.data())); PixelUtil::bulkPixelConversion(pb, PixelBox(n, n, 1, PF_BYTE_RGBA, rb.data())); m_ground.resize(n * n);
        for (int i = 0; i < n * n; i++)
        {
            const float up[5] = { ra[i * 4] / 255.f, ra[i * 4 + 1] / 255.f, ra[i * 4 + 2] / 255.f, ra[i * 4 + 3] / 255.f, rb[i * 4] / 255.f }; float left = 1.f, most = 0.f; unsigned char top = GRASS;
            for (int k = 4; k >= 0; k--) { const float w = up[k] * left; left -= w; if (w > most) { most = w; top = (unsigned char)(FIELD + k); } } m_ground[i] = left > most ? (unsigned char)GRASS : top;
        }
        m_ground_side = n; m_ground_cell = App::GetGameContext()->GetTerrain()->getMaxTerrainSize().x / n;
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|GroundFx] ") + e.what()); m_ground.clear(); m_ground_side = 0; }
}

void GroundFx::Clear()
{
    m_air.clear(); m_vehicles.clear(); m_items.clear(); m_walkers.clear(); m_clouds = m_bits = 0; m_filled = false;
    if (m_mesh) { SceneManager* sm = m_node->getCreator(); m_node->detachAllObjects(); sm->destroyManualObject(m_mesh); sm->destroySceneNode(m_node); m_mesh = nullptr; m_node = nullptr; }
}

ColourValue GroundFx::Daylight()
{
    ColourValue c = App::GetGfxScene()->GetSceneManager()->getAmbientLight() * .92f; const Light* sun = App::GetGameContext()->GetTerrain() ? App::GetGameContext()->GetTerrain()->getMainLight() : nullptr;
    if (sun && sun->isVisible()) c += sun->getDiffuseColour() * (.42f * To01(-sun->getDerivedDirection().normalisedCopy().y * 2.5f)); c.a = 1.f; return c;
}

float GroundFx::Share(Vector3 const& at) const
{
    const Camera* cam = App::GetCameraManager()->GetCamera(); const float d = at.distance(cam->getDerivedPosition()); if (d > SIGHT) return 0.f;
    if (d > 14.f && !cam->isVisible(Sphere(at, 9.f))) return 0.f; return d < 45.f ? 1.f : std::max(.12f, 1.f - (d - 45.f) / 130.f);
}

float GroundFx::Room(Kind k) const { const float full = IsCloud(k) ? (float)m_clouds / MAX_CLOUDS : (float)m_bits / MAX_BITS; return To01((1.f - full) * 2.f); }

GroundFx::Bit* GroundFx::Add(Kind k, Vector3 const& at, Vector3 const& vel, float ground)
{
    int& n = IsCloud(k) ? m_clouds : m_bits; if (n >= (IsCloud(k) ? MAX_CLOUDS : MAX_BITS) || !m_mesh) return nullptr; n++;
    Bit b; b.at = at; b.vel = vel; b.col = ColourValue::White; b.r = .4f; b.grow = 0.f; b.age = 0.f; b.life = 1.f; b.thick = .2f; b.turn = Rnd(0.f, Math::TWO_PI); b.ground = ground; b.slope = Vector2::ZERO; b.look = Rnd(.1f, .4f); b.kind = k;
    // a road lies on top of the land: whatever drifts beside it keeps that height
    const float land = App::GetGameContext()->GetTerrain()->getGroundHeightAt(at); b.over = land > -5000.f ? Math::Clamp(ground - land, 0.f, 2.f) : 0.f;
    if (land > -5000.f && b.over < .06f) { const Vector3 up = App::GetGameContext()->GetTerrain()->GetNormalAt(at.x, land, at.z); if (up.y > .4f) b.slope = Vector2(-up.x / up.y, -up.z / up.y); }
    b.tile = k == DUST ? (unsigned char)Rnd(0.f, 3.99f) : k == DROP ? 6 : IsCloud(k) ? (unsigned char)(4 + (Rnd(0.f, 1.f) > .5f)) : k == CHIP ? 11 : (unsigned char)(8 + Rnd(0.f, 2.99f));
    m_air.push_back(b); return &m_air.back();
}

GroundFx::Ground GroundFx::GroundAt(Vector3 const& at, const ground_model_t* gm) const
{
    if (gm && std::strcmp(gm->name, "gravelroad") == 0) return ROAD; const float water = App::GetGameContext()->GetTerrain()->getWater() ? App::GetGameContext()->GetTerrain()->getWater()->GetStaticWaterHeight() : -1e9f; if (at.y < water + .5f) return WET;
    if (m_ground.empty()) return gm && std::strcmp(gm->name, "sand") == 0 ? SAND : gm && std::strcmp(gm->name, "grass") == 0 ? GRASS : GRAVEL;
    // a cell is 16 m wide: asked a little beside the place, one kind of ground runs over into the next
    const int x = (int)((at.x + Rnd(-7.f, 7.f)) / m_ground_cell), z = (int)((at.z + Rnd(-7.f, 7.f)) / m_ground_cell); return x < 0 || z < 0 || x >= m_ground_side || z >= m_ground_side ? GRAVEL : (Ground)m_ground[z * m_ground_side + x];
}

void GroundFx::Steam(Vector3 const& at, Vector3 const& vel, float thick)
{
    if (this->Share(at) <= 0.f || Rnd(0.f, 1.f) > this->Room(STEAM)) return;
    if (Bit* b = this->Add(STEAM, at, vel, at.y - 3.f)) { b->r = Rnd(.10f, .18f); b->grow = Rnd(.35f, .6f); b->life = Rnd(1.f, 1.8f) * (.6f + .8f * thick); b->thick = .10f + .30f * thick; b->col = ColourValue(.92f, .93f, .95f); }
}

void GroundFx::Puff(Vector3 const& at, Ground g, float strength)
{
    strength = To01(strength); const float s = this->Share(at) * this->Room(DUST); if (s <= 0.f) return; const int n = (int)((3.f + 9.f * strength) * s * std::min(1.f, .3f + LOOSE[g]) + Rnd(0.f, 1.f));
    for (int i = 0; i < n; i++)
    {
        const float a = Rnd(0.f, Math::TWO_PI); const Vector3 out(std::cos(a), 0.f, std::sin(a));
        if (Bit* b = this->Add(g == WET ? MIST : DUST, at + out * Rnd(.1f, .4f) + Vector3(0.f, .1f, 0.f), out * Rnd(1.f, 1.5f + 2.5f * strength) + Vector3(0.f, Rnd(.1f, .5f + .6f * strength), 0.f), at.y)) { b->r = Rnd(.18f, .3f) + .2f * strength; b->grow = Rnd(.6f, 1.f) * (.5f + strength); b->life = Rnd(1.f, 1.6f) + strength; b->thick = .12f + .20f * strength; b->col = g == WET ? ColourValue(.8f, .84f, .88f) : DUST_OF[g]; }
        if (SOFT[g] > .3f && Rnd(0.f, 1.f) < strength * SOFT[g]) if (Bit* b = this->Add(CLOD, at + out * .2f + Vector3(0.f, .1f, 0.f), out * Rnd(.6f, 2.4f) + Vector3(0.f, Rnd(1.f, 3.f), 0.f), at.y)) { b->r = Rnd(.02f, .06f); b->life = 1.6f; b->thick = 1.f; b->col = CLOD_OF[g]; }
    }
}

void GroundFx::Vehicle(Actor* a, std::vector<NodeGfx> const& nodes, float dt)
{
    if (dt <= 0.f || !m_mesh || a->ar_state == ActorState::LOCAL_SLEEPING || a->ar_state == ActorState::NETWORKED_HIDDEN || a->ar_state == ActorState::DISPOSED || a->ar_num_nodes < 2) return;
    const Vector3 mid = a->getPosition(); const float share = this->Share(mid); if (share <= 0.f) { m_vehicles.erase(a->ar_instance_id); return; }
    if (m_vehicles.size() >= (size_t)MAX_VEHICLES && m_vehicles.find(a->ar_instance_id) == m_vehicles.end()) return; State& s = m_vehicles[a->ar_instance_id]; s.seen = m_frame; const bool shown = a->ar_state == ActorState::NETWORKED_OK;
    s.wheels.resize(a->ar_num_wheels); const bool fresh = s.vel.size() != (size_t)a->ar_num_nodes; if (fresh) s.vel.assign(a->ar_num_nodes, Vector3::ZERO); Terrain* land = App::GetGameContext()->GetTerrain().GetRef(); const float water = land->getWater() ? land->getWater()->GetStaticWaterHeight() : -1e9f;
    for (int i = 0; i < a->ar_num_wheels; i++)
    {
        wheel_t& w = a->ar_wheels[i]; Wheel& o = s.wheels[i]; if (w.wh_num_nodes < 2) continue; node_t* low = w.wh_nodes[0]; const ground_model_t* gm = nullptr;
        for (int k = 0; k < w.wh_num_nodes; k++) { node_t* n = w.wh_nodes[k]; if (n->AbsPosition.y < low->AbsPosition.y) low = n; if (!shown && n->nd_has_ground_contact && n->nd_last_collision_gm) gm = n->nd_last_collision_gm; }
        Vector3 at = (w.wh_axis_node_0->AbsPosition + w.wh_axis_node_1->AbsPosition) * .5f; const Vector3 go = (w.wh_axis_node_0->Velocity + w.wh_axis_node_1->Velocity) * .5f; at.y = low->AbsPosition.y; if (go.squaredLength() > 1e5f) continue;
        if (shown) gm = Under(at - Vector3(0.f, .035f, 0.f));
        const float before = o.touch; o.touch = gm ? 0.f : o.touch + dt; const Vector3 from = o.known && o.last.squaredDistance(at) < 400.f ? o.last : at; o.last = at; o.known = true;
        // where the tread meets the ground it stands still, unless the wheel spins, locks or goes sideways
        const Vector3 axis = (w.wh_axis_node_1->AbsPosition - w.wh_axis_node_0->AbsPosition).normalisedCopy(); Vector3 down = axis * axis.y - Vector3::UNIT_Y; down.normalise(); Vector3 roll = axis.crossProduct(down); if (w.wh_propulsed == WheelPropulsion::BACKWARD) roll = -roll;
        Vector3 rub = go + roll * (shown ? a->ar_wheel_speed : w.wh_speed); rub.y = 0.f; float slip = rub.length(); const float speed = FlatLen(go); if (slip > 40.f) { rub *= 40.f / slip; slip = 40.f; }
        const float deep = water - at.y;
        if (deep > .03f && land->getGroundHeightAt(at) < water)          // through water: a sheet to either side, and mist
        {
            o.heat = 0.f; const float hard = To01((speed + slip * .5f - 1.2f) / 11.f) * To01(1.6f - deep); o.bits += dt * 26.f * hard * share * this->Room(DROP); o.dust += dt * 9.f * hard * share * this->Room(MIST); Vector3 side = axis; side.y = 0.f; side.normalise();
            for (; o.bits >= 1.f; o.bits -= 1.f) { const float d = Rnd(0.f, 1.f) > .5f ? 1.f : -1.f; Vector3 p = from + (at - from) * Rnd(0.f, 1.f); p.y = water + .04f; if (Bit* b = this->Add(DROP, p + side * d * .15f, side * d * Rnd(.8f, 2.f + 3.5f * hard) + go * Rnd(.25f, .6f) + Vector3(0.f, Rnd(1.f, 1.6f + 3.4f * hard), 0.f), water)) { b->r = Rnd(.16f, .3f); b->grow = Rnd(.5f, 1.1f); b->life = Rnd(.6f, 1.1f); b->thick = .35f + .35f * hard; b->col = ColourValue(.82f, .87f, .90f); } }
            for (; o.dust >= 1.f; o.dust -= 1.f) { Vector3 p = from + (at - from) * Rnd(0.f, 1.f); p.y = water + .1f; if (Bit* b = this->Add(MIST, p, go * Rnd(.15f, .4f) + Around(.8f, .9f), water)) { b->r = Rnd(.25f, .4f); b->grow = Rnd(.7f, 1.2f); b->life = Rnd(.8f, 1.4f); b->thick = .10f + .12f * hard; b->col = ColourValue(.80f, .85f, .88f); } }
            continue;
        }
        if (before > .12f && gm && gm->fx_type == Collisions::FX_DUSTY && o.fall < -2.f) this->Puff(at, this->GroundAt(at, gm), (-o.fall - 1.5f) / 5.f);
        o.fall = go.y; if (o.touch > .12f) { o.heat = std::max(0.f, o.heat - dt); o.dust = o.bits = o.smoke = 0.f; continue; }
        if (!gm) continue;
        if (gm->fx_type == Collisions::FX_DUSTY || gm->fx_type == Collisions::FX_CLUMPY)
        {
            o.heat = std::max(0.f, o.heat - dt); const Ground g = this->GroundAt(at, gm); const float much = To01(To01((speed - 1.5f) / 17.f) * .85f + To01((slip - 1.f) / 9.f) * .9f) * LOOSE[g];
            // the front and the rear wheel go through the same track: few clouds that grow into each other look the same as many
            if (much > .015f) o.dust += dt * (2.f + 5.f * much) * share * this->Room(DUST); else o.dust = 0.f;
            for (; o.dust >= 1.f; o.dust -= 1.f)
            {
                const float t = Rnd(0.f, 1.f); const Vector3 p = from + (at - from) * t; Bit* b = this->Add(DUST, p + Around(.12f, .1f), go * Rnd(.10f, .30f) + rub * Rnd(.02f, .12f) + Vector3(Rnd(-.5f, .5f), Rnd(.25f, .7f + 1.1f * much), Rnd(-.5f, .5f)), p.y); if (!b) break; b->age = (1.f - t) * dt;
                b->r = Rnd(.20f, .34f) + .14f * much; b->grow = Rnd(.42f, .70f) + .45f * much; b->life = Rnd(1.3f, 2.f) + 2.2f * much; b->thick = .12f + .50f * much; b->col = DUST_OF[g] * Rnd(.94f, 1.05f);
            }
            const float dig = To01((slip - 2.f) / 7.f) * SOFT[g]; o.bits = dig > 0.f ? o.bits + dt * 24.f * dig * share * this->Room(CLOD) : 0.f; const Vector3 back = slip > .1f ? rub / slip : Vector3::ZERO;
            for (; o.bits >= 1.f; o.bits -= 1.f) { Bit* b = this->Add(CLOD, from + (at - from) * Rnd(0.f, 1.f) + Around(.1f, .1f), go * .5f + back * slip * Rnd(.2f, .65f) + Vector3(Rnd(-.8f, .8f), Rnd(1.f, 2.f + slip * .28f), Rnd(-.8f, .8f)), at.y); if (!b) break; b->r = Rnd(.018f, g == GRAVEL || g == ROAD || g == ROCK ? .035f : .075f); b->life = 2.2f; b->thick = 1.f; b->col = CLOD_OF[g] * Rnd(.8f, 1.2f); }
        }
        else if (gm->fx_type == Collisions::FX_HARD)                      // nothing from a clean road but the tire itself, and that takes a moment to get hot
        {
            const float hot = To01((slip - 3.f) / 9.f); o.heat = slip > 3.f ? std::min(1.f, o.heat + dt * (.5f + 1.6f * hot)) : std::max(0.f, o.heat - dt * 1.4f); if (o.heat < .12f || slip < 3.f) { o.smoke = 0.f; continue; } const float much = o.heat * (.35f + .65f * hot);
            for (o.smoke += dt * (4.f + 8.f * much) * share * this->Room(SMOKE); o.smoke >= 1.f; o.smoke -= 1.f)
            {
                const float t = Rnd(0.f, 1.f); const Vector3 p = from + (at - from) * t; Bit* b = this->Add(SMOKE, p + Around(.10f, .08f), go * Rnd(.05f, .2f) + rub * Rnd(.04f, .14f) + Vector3(Rnd(-.35f, .35f), Rnd(.3f, .9f), Rnd(-.35f, .35f)), p.y); if (!b) break; b->age = (1.f - t) * dt;
                b->r = Rnd(.14f, .24f); b->grow = Rnd(.55f, .9f) + .4f * much; b->life = Rnd(1.4f, 2.2f) + 1.6f * much; b->thick = .16f + .46f * much; b->col = ColourValue(.80f, .82f, .86f) * Rnd(.94f, 1.06f);
            }
        }
    }
    // the body: dirt where it drags, chips and a puff where it hits. What another player drives shows no hits here, only its wheels are known
    if (shown || share < .4f) { if (shown) return; s.vel.clear(); return; }
    float hit = 0.f; Vector3 where = Vector3::ZERO; const ground_model_t* what = nullptr; int hits = 0, drags = 0; const node_t* drag = nullptr; s.quiet -= dt;
    for (NodeGfx const& x : nodes)
    {
        const node_t& n = a->ar_nodes[x.nx_node_idx]; Vector3& was = s.vel[x.nx_node_idx]; const Vector3 jolt = n.Velocity - was; was = n.Velocity; if (x.nx_no_particles || n.nd_tyre_node || n.nd_rim_node || (!n.nd_has_ground_contact && !n.nd_has_mesh_contact) || !n.nd_last_collision_gm) continue;
        if (n.nd_has_ground_contact && n.nd_last_collision_gm->fx_type == Collisions::FX_DUSTY && n.Velocity.squaredLength() > 2.5f && Rnd(0.f, 1.f) * ++drags < 1.f) drag = &n;
        const float j = jolt.length(); if (!fresh && j > 3.5f && j < 60.f) { hits++; hit += j * n.mass; where += n.AbsPosition; what = n.nd_last_collision_gm; }
    }
    if (hits > 0 && s.quiet <= 0.f && hit > 60.f)
    {
        s.quiet = .25f; where /= (float)hits; const float hard = To01(hit / 2600.f); const bool dirt = what->fx_type == Collisions::FX_DUSTY; if (dirt) this->Puff(where, this->GroundAt(where, what), .25f + hard);
        else
        {
            const int n = (int)((4.f + 16.f * hard) * this->Room(CHIP)); const float floor_ = std::max(land->getGroundHeightAt(where), where.y - 1.5f);
            for (int i = 0; i < n; i++) if (Bit* b = this->Add(CHIP, where + Around(.3f, .3f), a->ar_nodes[0].Velocity * Rnd(.2f, .7f) + Vector3(Rnd(-2.5f, 2.5f), Rnd(.5f, 3.5f), Rnd(-2.5f, 2.5f)), floor_)) { b->r = Rnd(.012f, .035f); b->life = 2.f; b->thick = 1.f; b->col = Rnd(0.f, 1.f) < .35f ? ColourValue(.75f, .8f, .82f) : ColourValue::White * Rnd(.10f, .3f); }
            for (int i = 0; i < n / 4; i++) if (Bit* b = this->Add(SMOKE, where + Around(.3f, .2f), Around(.8f, .6f), floor_)) { b->r = .2f; b->grow = .7f; b->life = Rnd(.7f, 1.2f); b->thick = .12f + .1f * hard; b->col = ColourValue(.6f, .58f, .55f); }
        }
    }
    if (!drag) { s.scrape = 0.f; return; }
    const float fast = FlatLen(drag->Velocity); const Ground g = this->GroundAt(drag->AbsPosition, drag->nd_last_collision_gm); s.scrape = std::min(4.f, s.scrape + dt * (4.f + fast) * std::min(1.f, .2f + LOOSE[g]) * share * this->Room(DUST));
    for (; s.scrape >= 1.f; s.scrape -= 1.f) if (Bit* b = this->Add(DUST, drag->AbsPosition - drag->Velocity * Rnd(0.f, dt) + Around(.15f, .1f), drag->Velocity * Rnd(.15f, .35f) + Around(.5f, .8f), drag->AbsPosition.y)) { const float much = To01(fast / 14.f); b->r = Rnd(.2f, .35f); b->grow = .5f + .7f * much; b->life = Rnd(1.2f, 1.8f) + 1.4f * much; b->thick = .10f + .22f * much; b->col = DUST_OF[g]; }
}

void GroundFx::Walk(size_t who, Vector3 const& at, bool on_foot, float dt)
{
    if (m_walkers.size() <= who) m_walkers.resize(who + 1); Walker& w = m_walkers[who]; const Vector3 d = at - w.last; const float far_ = FlatLen(d); w.last = at; if (!on_foot || far_ > 3.f || far_ < 3.6f * dt) { w.left = .4f; return; }
    w.left -= far_; if (w.left > 0.f) return; w.left = 1.35f; const float s = this->Share(at); if (s < .3f) return; const ground_model_t* gm = Under(at - Vector3(0.f, .03f, 0.f)); if (!gm || gm->fx_type != Collisions::FX_DUSTY) return; const Ground g = this->GroundAt(at, gm); if (LOOSE[g] < .45f) return;
    for (int i = 0; i < 2; i++) if (Bit* b = this->Add(DUST, at + Around(.1f, .05f), d / dt * Rnd(.05f, .2f) + Around(.25f, .35f), at.y)) { b->r = Rnd(.07f, .12f); b->grow = Rnd(.25f, .4f); b->life = Rnd(.6f, 1.1f); b->thick = .16f * LOOSE[g]; b->col = DUST_OF[g]; }
}

void GroundFx::Update(float dt)
{
    if (!m_mesh) return; m_frame++; for (auto it = m_vehicles.begin(); it != m_vehicles.end();) { if (it->second.seen < m_frame - 2) it = m_vehicles.erase(it); else ++it; } if (dt <= 0.f) return; dt = std::min(dt, .25f); m_clock += dt;
    Terrain* land = App::GetGameContext()->GetTerrain().GetRef(); Character* me = App::GetGameContext()->GetPlayerCharacter(); if (me) this->Walk(0, me->getPosition(), !me->isSitting() && me->getAirTime() <= 0.f && !App::GetGameContext()->GetPlayerActor(), dt);
    size_t who = 1; for (Vector3 const& p : App::GetCoop()->Friends()) this->Walk(who++, p, true, dt);
    for (LooseItemPtr& i : App::GetGameContext()->GetActorManager()->GetLooseItems().GetItems())     // an engine block off the crane, a tire over the tailgate. Asleep, driven and light ones cost nothing
    {
        if (!i || i->isAsleep() || i->isDriven() || i->getStrapped() >= 0 || i->getMass() < 15.f) continue; float& was = m_items[i->getId()]; const float now = i->getVelocity().y;
        if (was < -1.8f && now > was * .4f) { Vector3 p = i->getPosition(); p.y -= std::min({ i->getHalfSize().x, i->getHalfSize().y, i->getHalfSize().z }); const float g = land->getGroundHeightAt(p); const ground_model_t* gm = std::abs(p.y - g) < .5f ? Under(Vector3(p.x, g - .02f, p.z)) : nullptr; if (gm && gm->fx_type == Collisions::FX_DUSTY) this->Puff(Vector3(p.x, g, p.z), this->GroundAt(p, gm), (-was - 1.2f) * .12f + i->getMass() * .0012f); }
        was = now;
    }
    if (m_items.size() > 200) m_items.clear();
    const Vector3 wind(.55f + .35f * std::sin(m_clock * .13f), 0.f, .30f + .35f * std::cos(m_clock * .17f));
    for (size_t i = 0; i < m_air.size();)
    {
        Bit& b = m_air[i]; b.age += dt; if (b.age >= b.life) { (IsCloud(b.kind) ? m_clouds : m_bits)--; b = m_air.back(); m_air.pop_back(); continue; }
        if (IsCloud(b.kind))                                              // the air stops it, then it goes with the wind
        {
            const Vector3 want = wind + Vector3(0.f, b.kind == STEAM ? .8f : b.kind == SMOKE ? .32f : b.kind == MIST ? -.3f : .05f, 0.f); b.vel += (want - b.vel) * (1.f - std::exp(-dt * (b.kind == STEAM ? 1.2f : 1.9f))); b.at += b.vel * dt; b.r += b.grow * dt * (1.f - .55f * b.age / b.life);
            b.ground += (b.slope.x * b.vel.x + b.slope.y * b.vel.z) * dt; if ((b.look -= dt) < 0.f) { b.look = .35f; const float h = land->getGroundHeightAt(b.at) + b.over; if (std::abs(h - b.ground) < 2.f) b.ground = h; else b.over = 0.f; } const float least = b.ground + b.r * .30f; if (b.at.y < least) b.at.y += (least - b.at.y) * To01(dt * 6.f);
        }
        else
        {
            b.vel.y -= 9.81f * dt; if (b.kind == DROP) { b.vel -= b.vel * To01(dt * 1.1f); b.r += b.grow * dt; } b.at += b.vel * dt;
            if (b.at.y < b.ground + b.r * .6f && b.vel.y < 0.f && b.kind != DROP) { b.at.y = b.ground + b.r * .6f; if (b.vel.y < -1.2f) { b.vel.y *= -.28f; b.vel.x *= .5f; b.vel.z *= .5f; } else b.vel = Vector3::ZERO; }
        }
        i++;
    }
}

/// How much of it is there: comes up at once, thins out for the rest of its life
static float Fade(float age, float life, bool cloud) { const float t = age / life; if (!cloud) return To01((1.f - t) * 4.f); const float u = 1.f - t; return To01(age * 7.f + .15f) * u * std::sqrt(u); }

void GroundFx::Draw()
{
    if (!m_mesh || m_air.empty()) return;
    const Camera* cam = App::GetCameraManager()->GetCamera(); const Vector3 eye = cam->getDerivedPosition(), look = cam->getDerivedDirection(), right = cam->getDerivedRight(), up = cam->getDerivedUp(); const float ty = std::tan(cam->getFOVy().valueRadians() * .5f), tx = ty * cam->getAspectRatio();
    m_order.clear(); float full = 0.f; // right in front of the eyes one of them would fill the picture: costs the most and shows nothing
    const auto clear_ = [&](Bit const& b, float z) { return IsCloud(b.kind) || b.kind == DROP ? To01((z - m_near * .35f) / m_near) * To01(1.6f - b.r * b.r / (z * z * tx * ty * .20f)) : To01((z - .3f) * 2.f); };
    for (size_t i = 0; i < m_air.size(); i++)
    {
        Bit const& b = m_air[i]; const Vector3 d = b.at - eye; const float z = d.dotProduct(look); if (z < .3f || z > SIGHT + 60.f) continue; const float x = d.dotProduct(right), y = d.dotProduct(up); if (b.thick * Fade(b.age, b.life, IsCloud(b.kind)) * clear_(b, z) < .008f) continue;
        const float w = std::min(1.f, (x + b.r) / (z * tx)) - std::max(-1.f, (x - b.r) / (z * tx)), h = std::min(1.f, (y + b.r) / (z * ty)) - std::max(-1.f, (y - b.r) / (z * ty)); if (w <= 0.f || h <= 0.f) continue; full += w * h * .25f; m_order.push_back({ z, (int)i });
    }
    const float now = (float)(Root::getSingleton().getTimer()->getMilliseconds() % 1000000u) * .001f, step = Math::Clamp(now - m_drawn, 0.f, .1f); m_drawn = now; m_near = full > MAX_SCREENS ? std::min(+NEAR_MOST, m_near + step * 6.f) : std::max(+NEAR_LEAST, m_near - step * 1.5f);     // too much of it: what is closest to the eye goes first, that is what costs
    static const bool test = std::getenv("RIGIT_DUST") != nullptr; if (test && m_frame % 8 == 0) LOG(fmt::format("[RigIt] DUST after: {} clouds {} bits, {} in the picture, {:.2f} screens, from {:.1f} m, {} vehicles, light {:.2f}", m_clouds, m_bits, m_order.size(), full, m_near, m_vehicles.size(), Daylight().g));
    if (m_order.empty()) return; std::sort(m_order.begin(), m_order.end(), [](std::pair<float, int> const& a, std::pair<float, int> const& b) { return a.first > b.first; });

    const ColourValue light = Daylight(); const Vector3 mid = m_air[m_order[m_order.size() / 2].second].at; m_node->setPosition(mid);     // sorted against glass by where most of it is
    if (m_mesh->getNumSections() == 0) { m_mesh->estimateVertexCount((MAX_CLOUDS + MAX_BITS) * 6); m_mesh->estimateIndexCount((MAX_CLOUDS + MAX_BITS) * 12); m_mesh->begin("rigit/GroundFx", RenderOperation::OT_TRIANGLE_LIST, ContentManager::ResourcePack::PARTICLES.resource_group_name); } else m_mesh->beginUpdate(0);
    uint32 v = 0;
    for (auto const& o : m_order)
    {
        Bit const& b = m_air[o.second]; const bool cloud = IsCloud(b.kind); ColourValue c = b.col * light; c.saturate(); c.a = To01(b.thick * Fade(b.age, b.life, cloud) * clear_(b, o.first));
        const float cell = b.tile < 8 ? .25f : .125f, cu = b.tile < 8 ? (b.tile % 4) * .25f : .75f + ((b.tile - 8) % 2) * .125f, ch = b.tile < 8 ? .5f : .25f, cv = b.tile < 8 ? (b.tile / 4) * .5f : .5f + ((b.tile - 8) / 2) * .25f, turn = b.turn + (cloud ? b.age * (b.turn > Math::PI ? .16f : -.16f) : b.kind == DROP ? 0.f : b.age * 9.f), co = std::cos(turn) * .70f, si = std::sin(turn) * .70f;
        const auto put = [&](float x, float y, float a) { const Vector3 p = b.at + right * (x * b.r) + up * (y * b.r) - mid; m_mesh->position(p); m_mesh->colour(c.r, c.g, c.b, a); m_mesh->textureCoord(cu + cell * (.5f + .5f * (x * co - y * si)), cv + ch * (.5f + .5f * (x * si + y * co))); v++; };
        // a card that goes into the ground shows a straight edge there. So it ends where the ground is, and has faded to nothing by then
        float cut[2] = { -1.f, -1.f }; bool low = false;
        if (cloud) for (int k = 0; k < 2; k++)
        {
            const float x = k ? 1.f : -1.f, over = b.at.y - b.ground + (right.y - b.slope.x * right.x - b.slope.y * right.z) * x * b.r, rise = (up.y - b.slope.x * up.x - b.slope.y * up.z) * b.r; if (rise < b.r * .12f) continue; const float y = -over / rise; if (y > -1.f) { cut[k] = std::min(y, .9f); low = true; }
        }
        if (!low) { put(-1.f, -1.f, c.a); put(1.f, -1.f, c.a); put(1.f, 1.f, c.a); put(-1.f, 1.f, c.a); m_mesh->quad(v - 4, v - 3, v - 2, v - 1); continue; }
        const float l = std::min(1.f, cut[0] + .75f), r = std::min(1.f, cut[1] + .75f); put(-1.f, cut[0], 0.f); put(1.f, cut[1], 0.f); put(1.f, r, c.a); put(-1.f, l, c.a); put(1.f, 1.f, c.a); put(-1.f, 1.f, c.a); m_mesh->quad(v - 6, v - 5, v - 4, v - 3); m_mesh->quad(v - 3, v - 4, v - 2, v - 1);
    }
    m_mesh->end(); m_filled = true; this->Show(true);
}
