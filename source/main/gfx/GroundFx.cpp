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
#include "Engine.h"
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

/// Dry and finely ground, so a little paler than what it lies on. In the order of `Ground`. It's the color of the lit side: a sprite's other tones are darker
static const ColourValue DUST_OF[] = { ColourValue(.60f, .54f, .38f), ColourValue(.76f, .67f, .46f), ColourValue(.66f, .61f, .53f), ColourValue(.86f, .76f, .58f), ColourValue(.95f, .97f, 1.f), ColourValue(.70f, .65f, .57f), ColourValue(.78f, .66f, .50f), ColourValue(.48f, .41f, .31f) };
static const ColourValue CLOD_OF[] = { ColourValue(.40f, .29f, .17f), ColourValue(.50f, .37f, .22f), ColourValue(.60f, .55f, .47f), ColourValue(.90f, .79f, .58f), ColourValue(.97f, .98f, 1.f), ColourValue(.66f, .62f, .56f), ColourValue(.62f, .54f, .44f), ColourValue(.33f, .25f, .17f) };
static const ColourValue BLADE_OF[] = { ColourValue(.50f, .66f, .24f), ColourValue(.38f, .54f, .18f), ColourValue(.62f, .72f, .32f), ColourValue(.80f, .74f, .42f) }; // three greens and a dry one
static const ColourValue WATER = ColourValue(.93f, .97f, 1.f);
static const float LOOSE[]     = { .55f, .95f, .50f, 1.05f, .70f, .85f, 1.f, 0.f };     // how much dust there is in it
static const float ROLL[]      = { .45f, .50f, .30f, .80f, .90f, .75f, .60f, .90f };     // how much a wheel throws up that only rolls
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
    m_air.clear(); m_vehicles.clear(); m_items.clear(); m_walkers.clear(); m_clouds = m_bits = 0; m_filled = false; m_near = NEAR_LEAST;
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
    Bit b; b.at = at; b.vel = vel; b.col = ColourValue::White; b.r = .3f; b.grow = 0.f; b.age = 0.f; b.life = 1.f; b.thick = 1.f; b.turn = Rnd(0.f, 3.99f); b.spin = 0.f; b.least = 0; b.down = b.wet = false; b.ground = ground; b.slope = Vector2::ZERO; b.look = Rnd(.1f, .4f); b.kind = k;
    // a road lies on top of the land: whatever drifts beside it keeps that height
    const float land = App::GetGameContext()->GetTerrain()->getGroundHeightAt(at); b.over = land > -5000.f ? Math::Clamp(ground - land, 0.f, 2.f) : 0.f;
    if (land > -5000.f && b.over < .06f) { const Vector3 up = App::GetGameContext()->GetTerrain()->GetNormalAt(at.x, land, at.z); if (up.y > .4f) b.slope = Vector2(-up.x / up.y, -up.z / up.y); }
    b.tile = (unsigned char)Rnd(0.f, k == DUST || k == SMOKE ? 3.99f : IsCloud(k) ? 1.99f : 7.99f);
    m_air.push_back(b); return &m_air.back();
}

void GroundFx::Thin(Bit* b, float much) { b->least = much < .22f ? 5 : much < .45f ? 4 : much < .75f ? 3 : 2; }

GroundFx::Bit* GroundFx::Fling(Ground g, Vector3 const& at, Vector3 const& vel, float ground)
{
    const float q = Rnd(0.f, 1.f); const Kind k = g == GRASS ? (q < .62f ? BLADE : CLOD) : g == FIELD ? (q < .30f ? BLADE : CLOD) : g == SAND ? GRAIN : g == SNOW ? FLAKE : g == WET || (g == ROAD && q < .45f) ? CLOD : q < .85f ? STONE : CLOD;
    Bit* b = this->Add(k, at, vel, ground); if (!b) return nullptr; b->life = 3.f; b->spin = Rnd(3.f, 11.f) * (q < .5f ? 1.f : -1.f); b->col = (k == BLADE ? BLADE_OF[g == FIELD ? 3 : (int)Rnd(0.f, 3.4f)] : CLOD_OF[g]) * Rnd(.86f, 1.08f);
    b->r = k == BLADE ? Rnd(.075f, .12f) : k == GRAIN ? Rnd(.07f, .12f) : k == STONE ? Rnd(.035f, .065f) : Rnd(.045f, .085f); return b;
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
    if (Bit* b = this->Add(STEAM, at, vel, at.y - 3.f)) { b->r = Rnd(.12f, .19f); b->grow = Rnd(.16f, .30f); b->life = Rnd(.9f, 1.5f) * (.6f + .8f * thick); b->thick = .60f + .30f * thick; Thin(b, thick); }
}

void GroundFx::Sparks(Vector3 const& at, Vector3 const& vel, float many)
{
    if (many <= 0.f || this->Share(at) < .3f) return; const float run = std::min(FlatLen(vel), 25.f);
    for (int n = (int)(many * this->Room(SPARK) + Rnd(0.f, 1.f)); n > 0; n--) if (Bit* b = this->Add(SPARK, at + Around(.08f, .05f), vel * Rnd(.25f, .85f) + Vector3(Rnd(-1.f, 1.f), Rnd(.1f, 1.f), Rnd(-1.f, 1.f)) * (1.2f + run * .16f), at.y - .03f)) { b->r = Rnd(.035f, .06f); b->life = Rnd(.25f, .75f); }
}

void GroundFx::Drip(Vector3 const& at, Vector3 const& vel)
{
    if (this->Share(at) < .5f || this->Room(DROP) < .8f) return; if (Bit* b = this->Add(DROP, at, vel, App::GetGameContext()->GetTerrain()->getGroundHeightAt(at))) { b->r = Rnd(.025f, .04f); b->life = 1.2f; b->col = WATER; }
}

void GroundFx::Ring(Vector3 const& at, float r)
{
    if (this->Share(at) < .3f || Rnd(0.f, 1.f) > this->Room(RING)) return; if (Bit* b = this->Add(RING, at, Vector3::ZERO, at.y)) { b->tile = r < .3f ? 1 : 0; b->r = r; b->grow = r * .7f; b->life = Rnd(.7f, 1.f) + r * .5f; b->thick = .75f; b->col = WATER; }
}

/// What the scripts ask for. Goes on, called every frame: "smoke" (a wreck), "fire" (a camp fire). All at once: "hit" (a bullet, strength is what it hit: 0 dirt, 1 metal), "dust", "steam", "sparks"
void GroundFx::Stir(std::string const& kind, Vector3 const& at, Vector3 const& vel, float strength)
{
    const float s = this->Share(at); if (!m_mesh || s <= 0.f) return; strength = To01(strength);
    if (kind == "smoke" || kind == "fire")
    {
        const bool fire = kind == "fire"; if (Rnd(0.f, 1.f) < m_step * (fire ? 5.f : 8.f) * (.4f + .6f * strength) * s * this->Room(SMOKE)) if (Bit* b = this->Add(SMOKE, at + Around(.25f, .2f), vel * Rnd(.7f, 1.2f), at.y - 2.f)) { b->r = Rnd(.16f, .26f) + .08f * strength; b->grow = Rnd(.18f, .30f); b->life = Rnd(1.6f, 2.8f); b->thick = fire ? .55f : .85f; b->col = ColourValue(.62f, .60f, .58f) * (fire ? Rnd(.9f, 1.15f) : Rnd(.38f, .75f)); Thin(b, fire ? .5f * strength : .8f); }
        if (fire && Rnd(0.f, 1.f) < m_step * 2.5f * strength) if (Bit* b = this->Add(SPARK, at + Around(.15f, .1f), vel * Rnd(.8f, 1.6f) + Around(.5f, .6f), at.y - 1.f)) { b->r = .03f; b->life = Rnd(.5f, 1.1f); }
    }
    else if (kind == "hit")
    {
        if (strength > .5f) this->Sparks(at, vel, 9.f); for (int i = 0; i < 7; i++) if (Bit* b = this->Add(strength > .5f ? CHIP : CLOD, at, vel * Rnd(.3f, 1.f) + Around(1.4f, 2.2f), at.y - 1.5f)) { b->r = Rnd(.02f, .045f); b->spin = Rnd(-9.f, 9.f); b->life = 1.f; b->col = strength > .5f ? ColourValue(.6f, .6f, .62f) : CLOD_OF[GRAVEL]; }
        for (int i = 0; i < 3; i++) if (Bit* b = this->Add(DUST, at + Around(.05f, .05f), vel * Rnd(.1f, .4f) + Around(.4f, .4f), at.y - 1.5f)) { b->r = Rnd(.07f, .13f); b->grow = .25f; b->life = Rnd(.4f, .8f); b->col = DUST_OF[GRAVEL]; Thin(b, .5f); }
    }
    else if (kind == "dust") this->Puff(at, this->GroundAt(at, nullptr), strength); else if (kind == "steam") { for (int i = 0; i < 6; i++) this->Steam(at + Around(.2f, .2f), vel, strength); } else if (kind == "sparks") this->Sparks(at, vel, 4.f + 20.f * strength);
}

void GroundFx::Puff(Vector3 const& at, Ground g, float strength)
{
    strength = To01(strength); const float s = this->Share(at) * this->Room(DUST); if (s <= 0.f) return; const int n = (int)((4.f + 13.f * strength) * s * std::min(1.f, .3f + LOOSE[g]) + Rnd(0.f, 1.f));
    for (int i = 0; i < n; i++)
    {
        const float a = Rnd(0.f, Math::TWO_PI); const Vector3 out(std::cos(a), 0.f, std::sin(a));
        if (Bit* b = this->Add(g == WET ? MIST : DUST, at + out * Rnd(.1f, .4f) + Vector3(0.f, .1f, 0.f), out * Rnd(1.f, 1.5f + 2.5f * strength) + Vector3(0.f, Rnd(.1f, .5f + .6f * strength), 0.f), at.y)) { b->r = Rnd(.14f, .24f) + .12f * strength; b->grow = Rnd(.15f, .3f) * (.5f + strength); b->life = Rnd(.8f, 1.3f) + .7f * strength; b->thick = .85f; b->col = (g == WET ? WATER : DUST_OF[g]) * Rnd(.92f, 1.04f); Thin(b, .3f + strength); }
        if (Rnd(0.f, 1.f) < strength * (.25f + SOFT[g])) this->Fling(g, at + out * .2f + Vector3(0.f, .1f, 0.f), out * Rnd(.6f, 2.4f) + Vector3(0.f, Rnd(1.f, 3.f), 0.f), at.y);
    }
}

/// Idling: a thin puff now and then, more of them and white as long as it's cold, dark ones when it's worked hard. At speed the wind takes it before anybody sees it
void GroundFx::Exhaust(Actor* a, int pipe, Vector3 const& at, Vector3 const& out, float dt)
{
    auto it = m_vehicles.find(a->ar_instance_id); if (dt <= 0.f || pipe >= MAX_PIPES || it == m_vehicles.end() || !a->ar_engine || !a->ar_engine->isRunning()) return; const float share = this->Share(at); if (share < .3f) return; EnginePtr e = a->ar_engine;
    const float gas = To01(e->getSmoke()), cold = e->hasPowertrain() ? To01((62.f - e->getCoolantTemp()) / 40.f) : 0.f, hot = To01((e->getCoolantTemp() - 122.f) / 10.f), speed = FlatLen(a->ar_nodes[0].Velocity), calm = To01(1.f - speed / 8.f), work = To01((gas - .35f) * 1.6f) * To01(1.4f - speed / 16.f);
    const float much = calm * (.22f + .45f * cold) + .8f * work + .8f * hot; float& left = it->second.pipe[pipe]; left = std::min(3.f, left + dt * 13.f * much * share * this->Room(SMOKE));
    for (; left >= 1.f; left -= 1.f)
    {
        Bit* b = this->Add(cold > .3f && work < .5f ? STEAM : SMOKE, at + Around(.03f, .02f), out * Rnd(.7f, 1.3f) * (.9f + 1.8f * work) + a->ar_nodes[0].Velocity * .35f + Around(.12f, .2f), at.y - .8f); if (!b) return; b->r = Rnd(.065f, .10f) + .06f * std::max(work, hot); b->grow = Rnd(.10f, .17f) + .10f * work; b->life = Rnd(.6f, 1.f) + .5f * cold + .5f * work; b->thick = .50f + .25f * std::max(cold, std::max(work, hot));
        const ColourValue thin(.70f, .75f, .84f), vapour(.95f, .97f, 1.f), soot(.36f, .37f, .40f); ColourValue col = thin + (vapour - thin) * cold; col = col + (soot - col) * To01(work * .8f + hot); b->col = col * Rnd(.92f, 1.06f); Thin(b, .35f + much);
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
            o.heat = 0.f; const float hard = To01((speed + slip * .5f - 1.2f) / 11.f) * To01(1.6f - deep); o.bits += dt * 34.f * hard * share * this->Room(DROP); o.dust += dt * 6.f * hard * share * this->Room(MIST); o.crown += dt * 8.f * hard * share * this->Room(CROWN); Vector3 side = axis; side.y = 0.f; side.normalise();
            if (speed > .4f && (o.ring += dt * 2.5f * share) >= 1.f) { o.ring = 0.f; Vector3 p = at; p.y = water + .04f; this->Ring(p, Rnd(.32f, .45f)); }
            for (; o.crown >= 1.f; o.crown -= 1.f) { const float d = Rnd(0.f, 1.f) > .5f ? 1.f : -1.f; Vector3 p = from + (at - from) * Rnd(0.f, 1.f); p.y = water; if (Bit* b = this->Add(CROWN, p + side * d * .22f, go * Rnd(.3f, .5f) + side * d * Rnd(.3f, .9f), water)) { b->vel.y = 0.f; b->r = Rnd(.22f, .32f) + .50f * hard; b->grow = .35f; b->life = Rnd(.40f, .55f) + .2f * hard; b->thick = .92f; b->col = WATER; } }
            for (; o.bits >= 1.f; o.bits -= 1.f) { const float d = Rnd(0.f, 1.f) > .5f ? 1.f : -1.f; Vector3 p = from + (at - from) * Rnd(0.f, 1.f); p.y = water + .04f; if (Bit* b = this->Add(DROP, p + side * d * .15f, side * d * Rnd(.8f, 2.f + 3.5f * hard) + go * Rnd(.25f, .6f) + Vector3(0.f, Rnd(1.2f, 2.f + 3.6f * hard), 0.f), water)) { b->r = Rnd(.03f, .06f) + .02f * hard; b->life = 2.f; b->wet = true; b->col = WATER; } }
            for (; o.dust >= 1.f; o.dust -= 1.f) { Vector3 p = from + (at - from) * Rnd(0.f, 1.f); p.y = water + .1f; if (Bit* b = this->Add(MIST, p, go * Rnd(.15f, .4f) + Around(.8f, .9f), water)) { b->r = Rnd(.18f, .28f); b->grow = Rnd(.3f, .5f); b->life = Rnd(.6f, 1.f); b->thick = .45f + .3f * hard; b->col = WATER; Thin(b, .2f + .5f * hard); } }
            continue;
        }
        if (before > .12f && gm && gm->fx_type == Collisions::FX_DUSTY && o.fall < -2.f) this->Puff(at, this->GroundAt(at, gm), (-o.fall - 1.5f) / 5.f);
        o.fall = go.y; if (o.touch > .12f) { o.heat = std::max(0.f, o.heat - dt); o.dust = o.bits = o.smoke = o.crown = 0.f; continue; }
        if (!gm) continue;
        if (gm->fx_type == Collisions::FX_DUSTY || gm->fx_type == Collisions::FX_CLUMPY)
        {
            o.heat = std::max(0.f, o.heat - dt); const Ground g = this->GroundAt(at, gm); const float much = To01(To01((speed - 1.5f) / 17.f) * .85f + To01((slip - 1.f) / 9.f) * .9f) * LOOSE[g];
            if (much > .015f) o.dust += dt * (3.f + 11.f * much) * share * this->Room(DUST); else o.dust = 0.f;
            for (; o.dust >= 1.f; o.dust -= 1.f)
            {
                const float t = Rnd(0.f, 1.f); const Vector3 p = from + (at - from) * t; Bit* b = this->Add(DUST, p + Around(.12f, .1f), go * Rnd(.10f, .30f) + rub * Rnd(.02f, .12f) + Vector3(Rnd(-.5f, .5f), Rnd(.25f, .7f + 1.1f * much), Rnd(-.5f, .5f)), p.y); if (!b) break; b->age = (1.f - t) * dt;
                b->r = Rnd(.17f, .27f) + .16f * much; b->grow = Rnd(.13f, .24f) + .16f * much; b->life = Rnd(.9f, 1.5f) + 1.5f * much; b->thick = .70f + .20f * much; b->col = DUST_OF[g] * Rnd(.90f, 1.05f); Thin(b, much * 1.5f);
            }
            const float dig = To01((slip - 2.f) / 7.f) * (.3f + SOFT[g]), kick = To01((speed - 3.5f) / 14.f) * ROLL[g] * .30f; o.bits = dig + kick > 0.f ? o.bits + dt * 26.f * (dig + kick) * share * this->Room(CLOD) : 0.f; const Vector3 back = slip > .1f ? rub / slip : Vector3::ZERO;
            for (; o.bits >= 1.f; o.bits -= 1.f) if (!this->Fling(g, from + (at - from) * Rnd(0.f, 1.f) + Around(.1f, .1f), go * Rnd(.35f, .6f) + back * slip * Rnd(.2f, .65f) + Vector3(Rnd(-1.f, 1.f), Rnd(1.f, 2.2f + slip * .28f + speed * .06f), Rnd(-1.f, 1.f)), at.y)) break;
        }
        else if (gm->fx_type == Collisions::FX_HARD)                      // nothing from a clean road but the tire itself, and that takes a moment to get hot
        {
            const float hot = To01((slip - 3.f) / 9.f); o.heat = slip > 3.f ? std::min(1.f, o.heat + dt * (.5f + 1.6f * hot)) : std::max(0.f, o.heat - dt * 1.4f); if (o.heat < .12f || slip < 3.f) { o.smoke = 0.f; continue; } const float much = o.heat * (.35f + .65f * hot);
            for (o.smoke += dt * (5.f + 13.f * much) * share * this->Room(SMOKE); o.smoke >= 1.f; o.smoke -= 1.f)
            {
                const float t = Rnd(0.f, 1.f); const Vector3 p = from + (at - from) * t; Bit* b = this->Add(SMOKE, p + Around(.10f, .08f), go * Rnd(.05f, .2f) + rub * Rnd(.04f, .14f) + Vector3(Rnd(-.35f, .35f), Rnd(.3f, .9f), Rnd(-.35f, .35f)), p.y); if (!b) break; b->age = (1.f - t) * dt;
                b->r = Rnd(.15f, .24f) + .10f * much; b->grow = Rnd(.18f, .32f) + .22f * much; b->life = Rnd(.9f, 1.5f) + 1.2f * much; b->thick = .65f + .20f * much; b->col = ColourValue(.93f, .95f, .99f) * Rnd(.90f, 1.04f); Thin(b, much * 1.5f);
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
            for (int i = 0; i < n; i++) if (Bit* b = this->Add(CHIP, where + Around(.3f, .3f), a->ar_nodes[0].Velocity * Rnd(.2f, .7f) + Vector3(Rnd(-2.5f, 2.5f), Rnd(.5f, 3.5f), Rnd(-2.5f, 2.5f)), floor_)) { b->r = Rnd(.022f, .05f); b->spin = Rnd(-12.f, 12.f); b->life = 2.5f; b->col = Rnd(0.f, 1.f) < .35f ? ColourValue(.80f, .92f, .96f) : ColourValue(1.f, .98f, .96f) * Rnd(.18f, .5f); }
            if (hard > .3f) this->Sparks(where, a->ar_nodes[0].Velocity, 14.f * hard);
            for (int i = 0; i < n / 4; i++) if (Bit* b = this->Add(SMOKE, where + Around(.3f, .2f), Around(.8f, .6f), floor_)) { b->r = Rnd(.14f, .2f); b->grow = .3f; b->life = Rnd(.6f, 1.f); b->thick = .7f; b->col = ColourValue(.74f, .72f, .68f); Thin(b, .3f + .4f * hard); }
        }
    }
    if (!drag) { s.scrape = 0.f; return; }
    const float fast = FlatLen(drag->Velocity); const Ground g = this->GroundAt(drag->AbsPosition, drag->nd_last_collision_gm); s.scrape = std::min(4.f, s.scrape + dt * (5.f + 1.4f * fast) * std::min(1.f, .2f + LOOSE[g]) * share * this->Room(DUST));
    for (; s.scrape >= 1.f; s.scrape -= 1.f) if (Bit* b = this->Add(DUST, drag->AbsPosition - drag->Velocity * Rnd(0.f, dt) + Around(.15f, .1f), drag->Velocity * Rnd(.15f, .35f) + Around(.5f, .8f), drag->AbsPosition.y)) { const float much = To01(fast / 14.f); b->r = Rnd(.17f, .28f); b->grow = .16f + .2f * much; b->life = Rnd(.9f, 1.4f) + 1.f * much; b->thick = .80f; b->col = DUST_OF[g] * Rnd(.90f, 1.05f); Thin(b, .2f + much); }
}

void GroundFx::Walk(size_t who, Vector3 const& at, bool on_foot, float dt)
{
    if (m_walkers.size() <= who) m_walkers.resize(who + 1); Walker& w = m_walkers[who]; const Vector3 d = at - w.last; const float far_ = FlatLen(d); w.last = at; if (!on_foot || far_ > 3.f || far_ < 3.6f * dt) { w.left = .4f; return; }
    w.left -= far_; if (w.left > 0.f) return; w.left = 1.35f; const float s = this->Share(at); if (s < .3f) return; const ground_model_t* gm = Under(at - Vector3(0.f, .03f, 0.f)); if (!gm || gm->fx_type != Collisions::FX_DUSTY) return; const Ground g = this->GroundAt(at, gm); if (LOOSE[g] < .45f) return;
    for (int i = 0; i < 2; i++) if (Bit* b = this->Add(DUST, at + Around(.1f, .05f), d / dt * Rnd(.05f, .2f) + Around(.25f, .35f), at.y)) { b->r = Rnd(.055f, .09f); b->grow = Rnd(.10f, .16f); b->life = Rnd(.5f, .9f); b->thick = .75f; b->col = DUST_OF[g]; Thin(b, .5f * LOOSE[g]); }
}

void GroundFx::Update(float dt)
{
    if (!m_mesh) return; m_frame++; for (auto it = m_vehicles.begin(); it != m_vehicles.end();) { if (it->second.seen < m_frame - 2) it = m_vehicles.erase(it); else ++it; } if (dt <= 0.f) { m_step = 0.f; return; } dt = std::min(dt, .25f); m_clock += dt; m_step = dt;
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
        if (b.kind == RING) b.r += b.grow * dt;
        else if (b.kind == CROWN) { b.vel -= b.vel * To01(dt * 2.5f); b.at += b.vel * dt; b.r += b.grow * dt; b.at.y = b.ground + b.r * .80f; }      // its lowest line stays on the water
        else if (IsCloud(b.kind))                                         // the air stops it, then it goes with the wind
        {
            const Vector3 want = wind + Vector3(0.f, b.kind == STEAM ? .8f : b.kind == SMOKE ? .42f : b.kind == MIST ? -.3f : .06f, 0.f); b.vel += (want - b.vel) * (1.f - std::exp(-dt * (b.kind == STEAM ? 1.2f : 1.9f))); b.at += b.vel * dt; b.r += b.grow * dt;
            b.ground += (b.slope.x * b.vel.x + b.slope.y * b.vel.z) * dt; if ((b.look -= dt) < 0.f) { b.look = .35f; const float h = land->getGroundHeightAt(b.at) + b.over; if (std::abs(h - b.ground) < 2.f) b.ground = h; else b.over = 0.f; }
            const float least = b.ground + b.r * (b.age < b.life * .13f ? .40f : .72f); if (b.at.y < least) b.at.y += (least - b.at.y) * To01(dt * 9.f); // it sits on the ground, a card that goes in shows a straight edge
        }
        else if (!b.down)
        {
            b.vel.y -= dt * (b.kind == BLADE ? 4.5f : b.kind == SPARK ? 7.f : 9.81f); b.vel -= b.vel * To01(dt * (b.kind == BLADE ? 2.2f : b.kind == GRAIN || b.kind == FLAKE ? 1.3f : b.kind == SPARK ? 1.f : b.kind == DROP ? .4f : .1f));
            b.at += b.vel * dt; b.turn += b.spin * dt; b.ground += (b.slope.x * b.vel.x + b.slope.y * b.vel.z) * dt; const float floor_ = b.ground + b.r * .55f;
            if (b.at.y < floor_ && b.vel.y < 0.f)                         // it lands: the hard ones hop once, a drop leaves a ring, then it's soon gone
            {
                b.at.y = floor_; if (b.kind == DROP) { b.age = b.life; if (b.wet && Rnd(0.f, 1.f) < .3f) this->Ring(Vector3(b.at.x, b.ground + .03f, b.at.z), Rnd(.12f, .2f)); }
                else if (b.vel.y < -1.4f && (b.kind == STONE || b.kind == CLOD || b.kind == CHIP || b.kind == SPARK)) { b.vel.y *= b.kind == SPARK ? -.45f : -.28f; b.vel.x *= .55f; b.vel.z *= .55f; b.spin *= .5f; }
                else { b.down = true; b.vel = Vector3::ZERO; b.life = std::min(b.life, b.age + (b.kind == SPARK ? .12f : Rnd(.25f, .8f))); }
            }
        }
        i++;
    }
}

/// Which of the eight pictures: full of dust for a while, then the holes, then it breaks up. Where it's thin the full ones are left out
static int Frame(float t, int least) { static const float UNTIL[] = { .05f, .13f, .32f, .47f, .62f, .77f, .90f }; int f = 0; while (f < 7 && t > UNTIL[f]) f++; return f < 2 ? f : std::max(f, least); }
/// A spark cools down: nearly white, yellow, orange, dark red
static ColourValue Glow(float t) { return t < .22f ? ColourValue(1.f, .97f, .78f) : t < .46f ? ColourValue(1.f, .80f, .30f) : t < .74f ? ColourValue(1.f, .50f, .12f) : ColourValue(.62f, .18f, .06f); }

void GroundFx::Draw()
{
    if (!m_mesh || m_air.empty()) return;
    const Camera* cam = App::GetCameraManager()->GetCamera(); const Vector3 eye = cam->getDerivedPosition(), look = cam->getDerivedDirection(), right = cam->getDerivedRight(), up = cam->getDerivedUp(); const float ty = std::tan(cam->getFOVy().valueRadians() * .5f), tx = ty * cam->getAspectRatio();
    m_order.clear(); float full = 0.f; // right in front of the eyes one of them would fill the picture: costs the most and shows nothing
    const auto clear_ = [&](Bit const& b, float z) { return IsCloud(b.kind) ? To01((z - m_near * .35f) / m_near) * To01(1.6f - b.r * b.r / (z * z * tx * ty * .20f)) : To01((z - .3f) * 2.f); };
    for (size_t i = 0; i < m_air.size(); i++)
    {
        Bit const& b = m_air[i]; const Vector3 d = b.at - eye; const float z = d.dotProduct(look); if (z < .3f || z > SIGHT + 60.f) continue; const float x = d.dotProduct(right), y = d.dotProduct(up); if (b.thick * clear_(b, z) < .02f) continue;
        const float w = std::min(1.f, (x + b.r) / (z * tx)) - std::max(-1.f, (x - b.r) / (z * tx)), h = std::min(1.f, (y + b.r) / (z * ty)) - std::max(-1.f, (y - b.r) / (z * ty)); if (w <= 0.f || h <= 0.f) continue; full += w * h * .25f; m_order.push_back({ z, (int)i });
    }
    const float now = (float)(Root::getSingleton().getTimer()->getMilliseconds() % 1000000u) * .001f, step = Math::Clamp(now - m_drawn, 0.f, .1f); m_drawn = now; m_near = full > MAX_SCREENS ? std::min(+NEAR_MOST, m_near + step * 6.f) : std::max(+NEAR_LEAST, m_near - step * 1.5f);     // too much of it: what is closest to the eye goes first, that is what costs
    static const bool test = std::getenv("RIGIT_DUST") != nullptr; if (test && m_frame % 8 == 0) LOG(fmt::format("[RigIt] DUST: {} clouds {} bits, {} in the picture, {:.2f} screens, from {:.1f} m, {} vehicles, light {:.2f}", m_clouds, m_bits, m_order.size(), full, m_near, m_vehicles.size(), Daylight().g));
    if (m_order.empty()) return; std::sort(m_order.begin(), m_order.end(), [](std::pair<float, int> const& a, std::pair<float, int> const& b) { return a.first > b.first; });

    const ColourValue light = Daylight(); const Vector3 mid = m_air[m_order[m_order.size() / 2].second].at; m_node->setPosition(mid);     // sorted against glass by where most of it is
    if (m_mesh->getNumSections() == 0) { m_mesh->estimateVertexCount((MAX_CLOUDS + MAX_BITS) * 4); m_mesh->estimateIndexCount((MAX_CLOUDS + MAX_BITS) * 6); m_mesh->begin("rigit/GroundFx", RenderOperation::OT_TRIANGLE_LIST, ContentManager::ResourcePack::PARTICLES.resource_group_name); } else m_mesh->beginUpdate(0);
    uint32 v = 0; static const float SX[] = { -1.f, 1.f, 1.f, -1.f }, SY[] = { -1.f, -1.f, 1.f, 1.f };
    for (auto const& o : m_order)
    {
        Bit const& b = m_air[o.second]; const float t = b.age / b.life; ColourValue c = b.kind == SPARK ? Glow(t) : b.col * light; c.saturate(); c.a = To01(b.thick * clear_(b, o.first));
        // where in the picture, see rigit/tools/dust_sheet.py
        float px, py, size = 16.f; int turn = 0; Vector3 ex = right * b.r, ey = up * b.r;
        if (b.kind >= CLOD) { size = 8.f; const int n = (b.kind - CLOD) * 8 + b.tile; px = (n % 32) * 8.f; py = 112.f + (n / 32) * 8.f; if (b.kind != DROP && b.kind != SPARK) turn = (int)std::floor(b.turn) & 3; }
        else { px = (b.tile % 2) * 128.f + (b.kind == CROWN || b.kind == RING ? std::min(7, (int)(t * 8.f)) : Frame(t, b.least)) * 16.f; py = b.kind == DUST ? (b.tile / 2) * 16.f : b.kind == SMOKE ? 32.f + (b.tile / 2) * 16.f : b.kind == CROWN ? 80.f : b.kind == RING ? 96.f : 64.f; }
        if (b.kind == RING) { ex = Vector3(b.r, 0.f, 0.f); ey = Vector3(0.f, 0.f, -b.r); }      // lies on the water
        else if (b.kind == SPARK && b.tile < 5) { const float x = b.vel.dotProduct(right), y = b.vel.dotProduct(up), l = std::sqrt(x * x + y * y); if (l > .5f) { ex = (right * x + up * y) * (b.r * (1.f + std::min(l, 14.f) * .10f) / l); ey = (up * x - right * y) * (b.r / l); } }    // a streak the way it flies
        const bool flip = b.kind < CLOD && ((int)b.turn & 1);
        for (int k = 0; k < 4; k++)
        {
            float u = SX[k], w = -SY[k]; for (int q = 0; q < turn; q++) { const float h = u; u = -w; w = h; } if (flip) u = -u;
            m_mesh->position(b.at + ex * SX[k] + ey * SY[k] - mid); m_mesh->colour(c); m_mesh->textureCoord((px + size * .5f + u * (size * .5f - .02f)) / 256.f, (py + size * .5f + w * (size * .5f - .02f)) / 128.f);
        }
        v += 4; m_mesh->quad(v - 4, v - 3, v - 2, v - 1);
    }
    m_mesh->end(); m_filled = true; this->Show(true);
}
