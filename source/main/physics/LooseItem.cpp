/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    License: GPL-3.0-or-later. See LooseItem.h
*/

#include "LooseItem.h"

#include "DecalSkin.h"
#include "Actor.h"
#include "Collisions.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "Terrain.h"
#include "Wavefield.h"

#include <OgreEntity.h>
#include <OgreMaterialManager.h>
#include <OgreSceneManager.h>
#include <OgreSubEntity.h>
#include <OgreTechnique.h>
#include <OgreTextureManager.h>

using namespace Ogre;
using namespace RoR;

static const char* ITEM_RG = "RigItItemsRG";
static const float GRAV = 9.81f;
static const float SLOP = 0.002f;        // resting depth
static const float PUSH_OUT = 12.f;      // 1/s per contact point, how fast overlap is corrected

// ------------------------------------------------------------------ the item

LooseItem::LooseItem(int id, std::string const& kind, LooseItemDef const& def): m_id(id), m_kind(kind), m_def(def)
{
    const Vector3 h = def.half; const float m = def.mass;
    m_radius = h.length();
    if (def.shape == LooseItemShape::BOX)
    {
        m_inertia = Vector3(h.y*h.y + h.z*h.z, h.x*h.x + h.z*h.z, h.x*h.x + h.y*h.y) * (m / 3.f);
        // corners, plus points along the edges of long things
        int n[3];
        for (int a = 0; a < 3; a++) n[a] = Math::Clamp((int)std::ceil(2.f * h[a] / 0.45f), 1, 5);
        for (int x = 0; x <= n[0]; x++) for (int y = 0; y <= n[1]; y++) for (int z = 0; z <= n[2]; z++)
        {
            const int ends = (x == 0 || x == n[0]) + (y == 0 || y == n[1]) + (z == 0 || z == n[2]);
            if (ends < 2) continue;
            ContactPoint p; p.local = Vector3(h.x * (2.f*x/n[0] - 1.f), h.y * (2.f*y/n[1] - 1.f), h.z * (2.f*z/n[2] - 1.f));
            m_points.push_back(p);
        }
    }
    else
    {
        const bool up = def.shape == LooseItemShape::CYLINDER_Y;
        const float r = h.z, len = up ? h.y : h.x;
        const float along = m * r * r * 0.5f, across = m * (3.f*r*r + 4.f*len*len) / 12.f;
        m_inertia = up ? Vector3(across, along, across) : Vector3(along, across, across);
        m_radius = std::sqrt(r*r + len*len);
        const int ring = 16;
        for (int e = -1; e <= 1; e += 2) for (int i = 0; i < ring; i++)
        {
            const float a = Math::TWO_PI * i / ring; ContactPoint p;
            p.local = up ? Vector3(r*std::cos(a), len*e, r*std::sin(a)) : Vector3(len*e, r*std::cos(a), r*std::sin(a));
            m_points.push_back(p);
        }
    }
    // Small things get a little extra resistance to spinning, otherwise a 3 kg part is a coin toss
    const float floor_i = m * 0.004f;
    for (int a = 0; a < 3; a++) m_inertia[a] = std::max(m_inertia[a], floor_i);
    m_rot.ToRotationMatrix(m_axes);
}

LooseItem::~LooseItem() { this->DestroyVisual(); }

void LooseItem::carryTo(Vector3 centre, Quaternion rot)
{
    if (m_removed) return;
    m_pos = DVec3(centre); m_rot = rot; m_rot.normalise(); m_rot.ToRotationMatrix(m_axes);
    m_vel = m_spin = Vector3::ZERO; m_held = 1; m_hit = 0.f; this->wakeUp();
}

void LooseItem::strap(Actor* truck, Vector3 centre, Vector3 along_x, Vector3 along_y)
{
    if (m_removed || !truck) return;
    m_strap_at[0] = truck->rigitSpot(centre); m_strap_at[1] = truck->rigitSpot(along_x); m_strap_at[2] = truck->rigitSpot(along_y); m_strap = truck->ar_instance_id; m_held = 0; this->FollowStrap(truck); this->wakeUp();
}

void LooseItem::MoveStrap(Actor& old, Actor& fresh)
{
    for (RigItSpot& s : m_strap_at) for (int& n : s.n) { n = n >= 0 && n < old.ar_num_nodes ? fresh.getNodeByName(old.ar_nodes_name[n]) : -1; if (n < 0) { this->unstrap(); return; } }
    m_strap = fresh.ar_instance_id;
}

/// Where the straps hold it now. False if the vehicle isn't in one piece
bool LooseItem::FollowStrap(Actor* t)
{
    const RigItSpot& s = m_strap_at[0]; for (const RigItSpot& q : m_strap_at) for (int n : q.n) if (n < 0 || n >= t->ar_num_nodes) return false;
    auto rel = [&](int n) { return t->ar_nodes[n].RelPosition; };
    const Vector3 c = s.Where(rel); Vector3 x = m_strap_at[1].Where(rel) - c, y = m_strap_at[2].Where(rel) - c; x.normalise(); y = (y - x * x.dotProduct(y)).normalisedCopy(); if (x.isNaN() || y.isNaN()) return false;
    m_pos.x = (double)t->ar_origin.x + c.x; m_pos.y = (double)t->ar_origin.y + c.y; m_pos.z = (double)t->ar_origin.z + c.z;
    m_axes.FromAxes(x, y, x.crossProduct(y)); m_rot.FromRotationMatrix(m_axes);
    m_vel = t->ar_nodes[s.n[0]].Velocity * (1.f - s.at.x - s.at.y) + t->ar_nodes[s.n[1]].Velocity * s.at.x + t->ar_nodes[s.n[2]].Velocity * s.at.y; m_spin = Vector3::ZERO; m_hit = m_jolt = m_shock = 0.f;
    return true;
}

void LooseItem::Drive(Vector3 centre, Quaternion rot, Vector3 velocity, float yaw_rate)
{
    if (m_removed) return;
    m_pos = DVec3(centre); m_rot = rot; m_rot.normalise(); m_rot.ToRotationMatrix(m_axes); m_vel = m_drive_vel = velocity; m_spin = m_drive_spin = Vector3(0.f, yaw_rate, 0.f);
    m_jolt = m_shock = 0.f; m_asleep = false; m_still = 0.f; m_driven = true;
}
void LooseItem::setMaterial(int part, std::string const& name, std::string const& group)
{
    if (m_entity && part < (int)m_entity->getNumSubEntities()) m_entity->getSubEntity(part)->setMaterialName(name, group);
}
CarLooks* LooseItem::MakeCar(CarLooks::Shape const& shape)
{
    if (!m_car && m_entity && m_node) m_car.reset(new CarLooks(m_node, m_entity, m_entity->getMesh()->getBounds().getCenter(), shape)); return m_car.get();
}
void LooseItem::SetIndoors(bool in)
{
    if (m_indoors == in) return; m_indoors = in; const uint8 q = in ? 11 : (uint8)RENDER_QUEUE_MAIN;
    if (m_entity) m_entity->setRenderQueueGroup(q); for (Entity* e : m_extra) e->setRenderQueueGroup(q);
}

void LooseItem::setViewDistance(float metres) { if (m_entity) m_entity->setRenderingDistance(metres); }

float LooseItem::InverseMassAt(Vector3 const& r, Vector3 const& n) const
{
    const Vector3 c = m_axes.transpose() * r.crossProduct(n);
    return 1.f / m_def.mass + c.x*c.x/m_inertia.x + c.y*c.y/m_inertia.y + c.z*c.z/m_inertia.z;
}

float LooseItem::Support(Vector3 const& n) const
{
    const Vector3 l = m_axes.transpose() * n; const Vector3& h = m_def.half;
    switch (m_def.shape)
    {
    case LooseItemShape::CYLINDER_Y: return std::fabs(l.y)*h.y + h.z*std::sqrt(l.x*l.x + l.z*l.z);
    case LooseItemShape::CYLINDER_X: return std::fabs(l.x)*h.x + h.z*std::sqrt(l.y*l.y + l.z*l.z);
    default:                         return std::fabs(l.x)*h.x + std::fabs(l.y)*h.y + std::fabs(l.z)*h.z;
    }
}

bool LooseItem::Contains(Vector3 const& p, float m) const
{
    const Vector3& h = m_def.half;
    switch (m_def.shape)
    {
    case LooseItemShape::CYLINDER_Y: return std::fabs(p.y) < h.y+m && p.x*p.x + p.z*p.z < (h.z+m)*(h.z+m);
    case LooseItemShape::CYLINDER_X: return std::fabs(p.x) < h.x+m && p.y*p.y + p.z*p.z < (h.z+m)*(h.z+m);
    default:                         return std::fabs(p.x) < h.x+m && std::fabs(p.y) < h.y+m && std::fabs(p.z) < h.z+m;
    }
}

void LooseItem::CreateVisual()
{
    if (m_node || m_removed) return;
    try
    {
        SceneManager* sm = App::GetGfxScene()->GetSceneManager();
        m_entity = sm->createEntity("rigit_loose_" + TOSTRING(m_id), m_def.mesh, ITEM_RG); m_entity->setVisibilityFlags(NEAR_SHADOW);
        m_entity->setRenderingDistance(300.f);
        m_node = sm->getRootSceneNode()->createChildSceneNode();
        // the mesh may be drawn from a corner: centre it on the shape
        const Vector3 mid = m_entity->getMesh()->getBounds().getCenter();
        m_node->createChildSceneNode(-mid)->attachObject(m_entity);
    }
    catch (Exception& e) { LOG("[RigIt] item '" + m_kind + "': " + e.getDescription()); m_entity = nullptr; }
}

void LooseItem::DestroyVisual()
{
    this->detachAll();
    m_decals.reset(); m_car.reset();
    if (m_entity) { SceneManager* sm = m_entity->_getManager(); m_entity->detachFromParent(); sm->destroyEntity(m_entity); m_entity = nullptr; }
    if (m_node) { SceneManager* sm = m_node->getCreator(); m_node->removeAndDestroyAllChildren(); sm->destroySceneNode(m_node); m_node = nullptr; }
}

void LooseItem::setVisible(bool visible) { if (m_node) m_node->setVisible(visible); }

void LooseItem::setPaint(ColourValue main, ColourValue lower, float dirt)
{
    if (!m_entity) return;
    m_paint[0] = main; m_paint[1] = lower; m_dirt = dirt;
    try
    {
        MaterialPtr base = MaterialManager::getSingleton().getByName("rigit_item_palette", ITEM_RG);
        RigItPaintEntity(m_entity, base, "i", main, lower, dirt);
        for (Entity* e : m_extra) RigItPaintEntity(e, base, "i", main, lower, dirt);
    }
    catch (Exception& e) { LOG("[RigIt] item paint: " + e.getDescription()); }
    if (m_decals) m_decals->SetDirt(dirt);
}

void LooseItem::setDecals(std::vector<DecalQuad> const& quads, Vector3 to_truck, float dirt)
{
    m_decals.reset();
    if (!m_entity || quads.empty()) return;
    try
    {
        std::shared_ptr<const PaintPanel> panel = PaintPanel::Get(m_def.mesh, ITEM_RG);
        if (panel->tris.empty()) return;
        m_decals.reset(new DecalSkin(panel, quads, to_truck, dirt));
        if (m_decals->IsEmpty()) { m_decals.reset(); return; }
        m_decals->setLightMask(m_entity->getLightMask());
        m_entity->getParentSceneNode()->attachObject(m_decals.get());
    }
    catch (Exception& e) { LOG("[RigIt] item decals: " + e.getDescription()); }
}

void LooseItem::attach(std::string const& mesh, Vector3 at) { this->attachScaled(mesh, at, Vector3::UNIT_SCALE); }
void LooseItem::attachScaled(std::string const& mesh, Vector3 at, Vector3 scale) { this->attachTurned(mesh, at, 0.f, scale); }
void LooseItem::attachTurned(std::string const& mesh, Vector3 at, float yaw, Vector3 scale)
{
    if (!m_entity || !m_node) return;
    try
    {
        SceneManager* sm = m_entity->_getManager(); static int serial = 0;
        Entity* e = sm->createEntity("rigit_loose_" + TOSTRING(m_id) + "_x" + TOSTRING(serial++), mesh, ITEM_RG);
        e->setRenderingDistance(300.f); e->setVisibilityFlags(NEAR_SHADOW);
        SceneNode* hung = static_cast<SceneNode*>(m_entity->getParentSceneNode())->createChildSceneNode(at); hung->setScale(scale); if (yaw != 0.f) hung->setOrientation(Quaternion(Degree(yaw), Vector3::UNIT_Y)); hung->attachObject(e);
        m_extra.push_back(e);
        if (m_dirt >= 0.f) RigItPaintEntity(e, MaterialManager::getSingleton().getByName("rigit_item_palette", ITEM_RG), "i", m_paint[0], m_paint[1], m_dirt);
    }
    catch (Exception& e) { LOG("[RigIt] item '" + m_kind + "' + '" + mesh + "': " + e.getDescription()); }
}

void LooseItem::detachAll()
{
    for (Entity* e : m_extra) { SceneNode* n = e->getParentSceneNode(); SceneManager* sm = e->_getManager(); e->detachFromParent(); sm->destroyEntity(e); if (n) sm->destroySceneNode(n); }
    m_extra.clear();
}

// ------------------------------------------------------------------ the set of items

void LooseItemManager::Define(std::string const& kind, std::string const& mesh, Vector3 const& size, int shape, float mass)
{
    LooseItemDef d; d.mesh = mesh; d.half = size * 0.5f; d.shape = (LooseItemShape)shape; d.mass = std::max(0.5f, mass);
    for (int a = 0; a < 3; a++) d.half[a] = std::max(d.half[a], 0.02f);
    m_defs[kind] = d;
}

LooseItemPtr LooseItemManager::Spawn(std::string const& kind, Vector3 const& on_floor, float yaw)
{
    auto def = m_defs.find(kind);
    if (def == m_defs.end()) { LOG("[RigIt] unknown item: " + kind); return LooseItemPtr(); }
    LooseItemPtr it = new LooseItem(m_next_id++, kind, def->second);
    it->m_rot = Quaternion(Radian(Degree(yaw)), Vector3::UNIT_Y); it->m_rot.ToRotationMatrix(it->m_axes);
    it->m_pos = DVec3(on_floor + Vector3(0, def->second.half.y + 0.005f, 0));
    it->CreateVisual();
    m_items.push_back(it);
    this->UpdateVisuals();
    return it;
}

void LooseItemManager::Remove(int id)
{
    for (auto it = m_items.begin(); it != m_items.end(); ++it)
        if ((*it)->m_id == id) { (*it)->m_removed = true; (*it)->DestroyVisual(); m_items.erase(it); m_pairs.clear(); return; }
}

void LooseItemManager::RemoveAll()
{
    for (LooseItemPtr& it : m_items) { it->m_removed = true; it->DestroyVisual(); }
    m_items.clear(); m_pairs.clear();
}

void LooseItemManager::UpdateVisuals()
{
    for (LooseItemPtr& it : m_items)
        if (it->m_node) { it->m_node->setPosition(it->m_pos.toFloat()); it->m_node->setOrientation(it->m_rot); }
}

// ------------------------------------------------------------------ physics

void LooseItemManager::PrepareFrame(ActorPtrVec& actors, float dt)
{
    m_pairs.clear();
    for (size_t i = 0; i < m_items.size(); i++)
    {
        LooseItem& it = *m_items[i].GetRef();
        it.m_tris.clear(); it.m_nodes.clear(); it.m_walls.clear();
        it.m_strap_now = nullptr;
        if (it.m_strap >= 0)
        {
            for (ActorPtr& actor : actors) if (actor->ar_instance_id == it.m_strap && actor->ar_state != ActorState::DISPOSED) it.m_strap_now = actor.GetRef();
            if (!it.m_strap_now || !it.FollowStrap(it.m_strap_now)) it.unstrap();
            else { it.m_held = 0; it.m_near_ground = true; it.m_asleep = it.m_strap_now->ar_state == ActorState::LOCAL_SLEEPING; continue; }
        }
        if (it.m_held > 0) { it.m_held--; it.m_near_ground = false; continue; }
        it.m_near_ground = true; it.m_on_vehicle = false; if (it.m_driven) it.m_pos.add(it.m_drive_vel * -dt);      // its driver has said where it is at the end of this step; the physics brings it there. (Both added up made it jump with every uneven frame.)
        const Vector3 at = it.m_pos.toFloat();
        for (ActorPtr& actor : actors)
        {
            if (actor->ar_state == ActorState::NETWORKED_HIDDEN || actor->ar_state == ActorState::DISPOSED || actor->ar_num_nodes == 0) continue;
            const bool actor_sleeps = actor->ar_state == ActorState::LOCAL_SLEEPING;
            if (it.m_asleep && actor_sleeps) continue;
            const float reach = it.m_radius + 0.15f + (it.m_vel - (actor_sleeps ? Vector3::ZERO : actor->ar_nodes[0].Velocity)).length() * dt * 1.5f;
            AxisAlignedBox box = actor->ar_bounding_box;
            box.setExtents(box.getMinimum() - reach, box.getMaximum() + reach);
            if (!box.contains(at)) continue;

            for (int n = 0; n < actor->ar_num_nodes; n++)
            {
                node_t& node = actor->ar_nodes[n];
                if (node.nd_no_ground_contact || node.AbsPosition.squaredDistance(at) > reach * reach) continue;
                it.m_nodes.push_back({ actor.GetRef(), n });
                if (it.m_asleep && node.Velocity.squaredLength() > 0.02f) it.wakeUp();
            }
            for (RigItWall const& w : actor->rigitWalls())
            {
                Vector3 q[4], lo(1e9f, 1e9f, 1e9f), hi = -lo;
                for (int k = 0; k < 4; k++) { q[k] = w.p[k].Where([&](int n) { return actor->ar_nodes[n].AbsPosition; }); lo.makeFloor(q[k]); hi.makeCeil(q[k]); }
                if (at.x < lo.x-reach || at.y < lo.y-reach || at.z < lo.z-reach || at.x > hi.x+reach || at.y > hi.y+reach || at.z > hi.z+reach) continue;
                it.m_walls.push_back({ actor.GetRef(), { w.p[0], w.p[1], w.p[2] } }); it.m_walls.push_back({ actor.GetRef(), { w.p[0], w.p[2], w.p[3] } });
                if (it.m_asleep && actor->ar_nodes[w.p[0].n[0]].Velocity.squaredLength() > 0.02f) it.wakeUp();
            }
            for (int c = 0; c < actor->ar_num_collcabs; c++)
            {
                if (actor->rigitMuted(c)) continue;
                const int t = actor->ar_collcabs[c] * 3;
                LooseItem::NearTri tri = { actor.GetRef(), actor->ar_cabs[t], actor->ar_cabs[t+1], actor->ar_cabs[t+2] };
                const node_t &a = actor->ar_nodes[tri.a], &b = actor->ar_nodes[tri.b], &d = actor->ar_nodes[tri.c];
                // reject triangles whose box is out of reach
                Vector3 lo = a.AbsPosition, hi = a.AbsPosition;
                lo.makeFloor(b.AbsPosition); lo.makeFloor(d.AbsPosition); hi.makeCeil(b.AbsPosition); hi.makeCeil(d.AbsPosition);
                if (at.x < lo.x-reach || at.y < lo.y-reach || at.z < lo.z-reach || at.x > hi.x+reach || at.y > hi.y+reach || at.z > hi.z+reach) continue;
                it.m_tris.push_back(tri);
                if (it.m_asleep && a.Velocity.squaredLength() > 0.02f) it.wakeUp();
            }
        }
    }
    for (size_t i = 0; i < m_items.size(); i++) for (size_t j = i + 1; j < m_items.size(); j++)
    {
        LooseItem &a = *m_items[i].GetRef(), &b = *m_items[j].GetRef();
        if (!a.m_near_ground || !b.m_near_ground || (a.m_asleep && b.m_asleep)) continue;
        const float reach = a.m_radius + b.m_radius + 0.05f + (a.m_vel - b.m_vel).length() * dt * 1.5f;
        if (a.m_pos.minus(b.m_pos).squaredLength() < reach * reach) m_pairs.push_back({ (int)i, (int)j });
    }
}

void LooseItemManager::Step(float dt)
{
    for (LooseItemPtr& p : m_items)
    {
        LooseItem& it = *p.GetRef();
        if (it.m_asleep || !it.m_near_ground) continue;
        if (it.m_strap_now) // tied down: goes where the truck goes and weighs on it, spread so that it tips nothing
        {
            it.FollowStrap(it.m_strap_now); const RigItSpot& s = it.m_strap_at[0]; const Vector3 w(0.f, -it.m_def.mass * GRAV, 0.f); node_t* n = it.m_strap_now->ar_nodes;
            n[s.n[0]].Forces += w * (1.f - s.at.x - s.at.y); n[s.n[1]].Forces += w * s.at.x; n[s.n[2]].Forces += w * s.at.y;
            for (auto& c : it.m_points) c.r = it.m_axes * c.local;
            continue;
        }
        for (auto& c : it.m_points) c.r = it.m_axes * c.local;
        if (!it.m_driven) it.m_vel.y -= GRAV * dt;
        this->StepActors(it, dt);
    }
    for (auto& pr : m_pairs) this->StepPair(*m_items[pr.first].GetRef(), *m_items[pr.second].GetRef(), dt);
    for (LooseItemPtr& p : m_items)
    {
        LooseItem& it = *p.GetRef();
        if (it.m_asleep || !it.m_near_ground) continue;
        if (it.m_strap_now) { it.FollowStrap(it.m_strap_now); continue; }
        if (it.m_driven)
        {
            // the driver holds it on the road through a nudge, not through a crash
            const Vector3 dv = it.m_vel - it.m_drive_vel; it.m_shoved = (it.m_shoved + dv) * (1.f - dt * 5.f);          // what it took in the last fifth of a second
            if (it.m_jolt > 0.35f * it.m_firm || dv.squaredLength() > 0.35f * 0.35f * it.m_firm * it.m_firm || it.m_shoved.squaredLength() > 0.55f * 0.55f * it.m_firm * it.m_firm) { it.m_driven = false; it.m_vel = it.m_drive_vel + it.m_shoved; it.m_shoved = Vector3::ZERO; }
            else { it.m_vel = it.m_drive_vel; it.m_spin = it.m_drive_spin; it.m_jolt = 0.f; it.m_pos.add(it.m_vel * dt); continue; }
        }
        this->StepStatic(it, dt);
        this->Integrate(it, dt);
    }
}

// Contacts are solved one after another, each seeing the speed the previous one left behind. However many
// points touch at once, together they never push harder than it takes to stop.
// n points from the obstacle toward the item. Returns the impulse on the item.
static Vector3 ContactImpulse(float inv_mass, Vector3 const& vel, Vector3 const& n, float mu)
{
    const float vn = vel.dotProduct(n);
    if (vn >= 0.f) return Vector3::ZERO;
    const float jn = -vn / inv_mass;
    Vector3 slip = vel - n * vn; const float s = slip.normalise();
    return n * jn - slip * std::min(s / inv_mass, mu * jn);
}

void LooseItem::Push(Vector3 const& j, Vector3 const& r)
{
    m_vel += j / m_def.mass;
    const Vector3 l = m_axes.transpose() * r.crossProduct(j);
    m_spin += m_axes * Vector3(l.x / m_inertia.x, l.y / m_inertia.y, l.z / m_inertia.z);
    m_jolt += j.length() / m_def.mass;
}

/// Overlap is corrected by moving, not by speed, so nothing hops off what it rests on
void LooseItem::Unstick(Vector3 const& n, float depth, float dt)
{
    if (depth > SLOP) m_pos.add(n * (std::min(depth - SLOP, 0.05f) * PUSH_OUT * dt));
}

// The engine's own ground and wall code finds the contact and calls back here for the response (see primitiveCollision())
static LooseItem* s_item = nullptr; static Vector3 s_arm;
void RoR::LooseItemGroundContact(Vector3 const& normal, float penetration, float grip, float dt)
{
    s_item->GroundContact(s_arm, normal, penetration, grip, dt);
}
void LooseItem::GroundContact(Vector3 const& r, Vector3 const& n, float depth, float grip, float dt)
{
    const Vector3 j = ContactImpulse(this->InverseMassAt(r, n), m_vel + m_spin.crossProduct(r), n, Math::Clamp(grip, 0.35f, 0.9f));
    this->Push(j, r); this->Unstick(n, depth, dt);
}

/// Ground, roads, buildings: the vehicles' own contact search, one stand-in node per contact point
void LooseItemManager::StepStatic(LooseItem& it, float dt)
{
    Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions();
    s_item = &it;
    const Vector3 at = it.m_pos.toFloat();
    for (auto& c : it.m_points)
    {
        node_t n;
        n.AbsPosition = at + c.r; n.RelPosition = c.r;
        n.Velocity = it.m_vel + it.m_spin.crossProduct(c.r);
        n.mass = it.m_def.mass; n.Forces = Vector3::ZERO;
        n.friction_coef = n.surface_coef = n.volume_coef = 1.f;
        n.nd_loose_item = true;
        s_arm = c.r;
        col->groundCollision(&n, dt); col->nodeCollision(&n, dt);
    }
    s_item = nullptr;
}

/// Vehicles: their collision triangles against our points, their nodes against our shape
void LooseItemManager::StepActors(LooseItem& it, float dt)
{
    // one flat piece: corner A with edges e1 and e2, how fast its corners move, how light they are; `push` hands them our share
    auto touchFlat = [&](Actor* actor, Vector3 const& A, Vector3 const& e1, Vector3 const& e2, node_t* const* own)
    {
        const Vector3 org = it.m_pos.minus(actor->ar_origin);         // our centre, precise, in the vehicle's frame
        Vector3 n = e1.crossProduct(e2); const float area2 = n.squaredLength(); if (area2 < 1e-10f) return;
        const Vector3 nn = n; n.normalise();
        float dc = (org - A).dotProduct(n);
        if (std::fabs(dc) > it.m_radius + 0.02f) return;
        const float side = dc >= 0.f ? 1.f : -1.f; n *= side; dc *= side;       // n: toward our centre
        const bool solid = actor->ar_state == ActorState::LOCAL_SIMULATED;
        for (auto& c : it.m_points)
        {
            const float dp = dc + c.r.dotProduct(n); if (dp > SLOP) continue;     // still on our side
            // where the line from our centre to this point goes through the plane
            const float f = dc > dp ? Math::Clamp(dc / (dc - dp), 0.f, 1.f) : 1.f;
            const Vector3 q = org + c.r * f - A;
            const float w2 = e1.crossProduct(q).dotProduct(nn) / area2, w1 = q.crossProduct(e2).dotProduct(nn) / area2, w0 = 1.f - w1 - w2;
            if (w0 < -0.005f || w1 < -0.005f || w2 < -0.005f) continue;
            const float w[3] = { w0, w1, w2 }; float inv = it.InverseMassAt(c.r, n); Vector3 vo = Vector3::ZERO;
            if (solid) for (int k = 0; k < 3; k++) { inv += w[k] * w[k] / own[k]->mass; vo += own[k]->Velocity * w[k]; }
            const Vector3 J = ContactImpulse(inv, it.m_vel + it.m_spin.crossProduct(c.r) - vo, n, 0.75f), F = J / dt;
            it.Push(J, c.r); it.Unstick(n, SLOP - dp, dt);
            if (solid) { it.m_on_vehicle = true; for (int k = 0; k < 3; k++) own[k]->Forces -= F * w[k]; }
        }
    };
    for (LooseItem::NearTri& t : it.m_tris)
    {
        node_t* own[3] = { &t.actor->ar_nodes[t.a], &t.actor->ar_nodes[t.b], &t.actor->ar_nodes[t.c] };
        touchFlat(t.actor, own[0]->RelPosition, own[1]->RelPosition - own[0]->RelPosition, own[2]->RelPosition - own[0]->RelPosition, own);
    }
    for (LooseItem::NearWall& t : it.m_walls)                                     // these hang on the nearest frame nodes
    {
        node_t* nodes = t.actor->ar_nodes; Vector3 q[3]; for (int k = 0; k < 3; k++) q[k] = t.p[k].Where([nodes](int n) { return nodes[n].RelPosition; });
        node_t* own[3] = { &nodes[t.p[0].n[0]], &nodes[t.p[1].n[1]], &nodes[t.p[2].n[2]] };
        touchFlat(t.actor, q[0], q[1] - q[0], q[2] - q[0], own);
    }
    const Matrix3 inv_axes = it.m_axes.transpose(); const Vector3& h = it.m_def.half;
    for (LooseItem::NearNode& nn : it.m_nodes)
    {
        node_t& node = nn.actor->ar_nodes[nn.n];
        const Vector3 r = node.RelPosition - it.m_pos.minus(nn.actor->ar_origin);
        if (r.squaredLength() > it.m_radius * it.m_radius) continue;
        const Vector3 l = inv_axes * r;
        if (!it.Contains(l, 0.f)) continue;
        Vector3 out; float depth;
        if (it.m_def.shape == LooseItemShape::BOX)
        {
            int best = 0; float bd = 1e9f;
            for (int a = 0; a < 3; a++) { const float d = h[a] - std::fabs(l[a]); if (d < bd) { bd = d; best = a; } }
            out = Vector3::ZERO; out[best] = l[best] < 0 ? -1.f : 1.f; depth = bd;
        }
        else
        {
            const int ax = it.m_def.shape == LooseItemShape::CYLINDER_Y ? 1 : 0;
            Vector3 rad = l; rad[ax] = 0; const float rl = rad.normalise();
            const float dr = h.z - rl, da = h[ax] - std::fabs(l[ax]);
            if (dr < da) { out = rad; depth = dr; } else { out = Vector3::ZERO; out[ax] = l[ax] < 0 ? -1.f : 1.f; depth = da; }
        }
        const Vector3 n = it.m_axes * -out;                                      // pushes us away from the node
        const bool solid = nn.actor->ar_state == ActorState::LOCAL_SIMULATED;
        const Vector3 v = it.m_vel + it.m_spin.crossProduct(r) - (solid ? node.Velocity : Vector3::ZERO);
        const Vector3 J = ContactImpulse(it.InverseMassAt(r, n) + (solid ? 1.f / node.mass : 0.f), v, n, 0.6f);
        it.Push(J, r); it.Unstick(n, depth, dt);
        if (solid) node.Forces -= J / dt;
    }
}

void LooseItemManager::StepPair(LooseItem& a, LooseItem& b, float dt)
{
    if (a.m_driven && b.m_driven) return;                                         // their drivers see to that
    const Vector3 d = a.m_pos.minus(b.m_pos);                                     // from b to a
    if (d.squaredLength() > (a.m_radius + b.m_radius) * (a.m_radius + b.m_radius)) return;
    Vector3 n = Vector3::UNIT_Y; float least = 1e9f;
    auto tryAxis = [&](Vector3 x)
    {
        if (x.squaredLength() < 1e-8f) return true;
        x.normalise(); float s = d.dotProduct(x); if (s < 0) { x = -x; s = -s; }
        const float o = a.Support(x) + b.Support(x) - s;
        if (o <= 0.f) return false;
        if (o < least - 0.001f) { least = o; n = x; }
        return true;
    };
    for (LooseItem* i : { &a, &b })
    {
        if (i->m_def.shape == LooseItemShape::BOX) { for (int x : { 1, 0, 2 }) if (!tryAxis(i->m_axes.GetColumn(x))) return; }
        else
        {
            const Vector3 ax = i->m_axes.GetColumn(i->m_def.shape == LooseItemShape::CYLINDER_Y ? 1 : 0);
            if (!tryAxis(ax) || !tryAxis(d - ax * d.dotProduct(ax))) return;
        }
    }
    if (a.m_asleep && (b.m_vel.squaredLength() > 0.01f)) a.wakeUp();
    if (b.m_asleep && (a.m_vel.squaredLength() > 0.01f)) b.wakeUp();
    const float reachA = a.Support(n), reachB = b.Support(n);
    auto touch = [&](Vector3 const& ra, Vector3 const& rb, float depth)
    {
        const Vector3 v = (a.m_asleep ? Vector3::ZERO : a.m_vel + a.m_spin.crossProduct(ra)) - (b.m_asleep ? Vector3::ZERO : b.m_vel + b.m_spin.crossProduct(rb));
        const float inv = (a.m_asleep ? 0.f : a.InverseMassAt(ra, n)) + (b.m_asleep ? 0.f : b.InverseMassAt(rb, n));
        if (inv <= 0.f) return;
        const Vector3 J = ContactImpulse(inv, v, n, 0.6f);
        if (!a.m_asleep) { a.Push(J, ra);  a.Unstick(n, depth * 0.5f + SLOP, dt); }
        if (!b.m_asleep) { b.Push(-J, rb); b.Unstick(-n, depth * 0.5f + SLOP, dt); }
    };
    const Matrix3 ia = a.m_axes.transpose(), ib = b.m_axes.transpose();
    for (auto& c : a.m_points)
    {
        const Vector3 r = a.m_axes * c.local, rb = r + d; const float depth = reachB - rb.dotProduct(n);
        if (depth > 0.f && b.Contains(ib * rb, 0.004f)) touch(r, rb, depth);
    }
    for (auto& c : b.m_points)
    {
        const Vector3 r = b.m_axes * c.local, ra = r - d; const float depth = reachA + ra.dotProduct(n);
        if (depth > 0.f && a.Contains(ia * ra, 0.004f)) touch(ra, r, depth);
    }
}

void LooseItemManager::Integrate(LooseItem& it, float dt)
{
    Wavefield* water = App::GetGameContext()->GetTerrain()->getWater();
    if (water)
    {
        const float level = water->GetStaticWaterHeight(), top = it.Support(Vector3::UNIT_Y);
        const float under = Math::Clamp((level - ((float)it.m_pos.y - top)) / (2.f * top), 0.f, 1.f);
        if (under > 0.f)
        {
            const Vector3& h = it.m_def.half; const float vol = (it.m_def.shape == LooseItemShape::BOX ? 8.f : 6.283f) * h.x * h.y * h.z;
            it.m_vel.y += under * vol * 1000.f * GRAV * 0.8f / it.m_def.mass * dt;
            it.m_vel *= 1.f - 1.8f * under * dt; it.m_spin *= 1.f - 2.5f * under * dt;
        }
    }
    it.m_vel *= 1.f - 0.05f * dt; it.m_spin *= 1.f - 0.8f * dt;
    if (it.m_vel.squaredLength() > 90.f*90.f) it.m_vel *= 90.f / it.m_vel.length();
    if (it.m_spin.squaredLength() > 30.f*30.f) it.m_spin *= 30.f / it.m_spin.length();
    if (it.m_vel.isNaN() || it.m_spin.isNaN()) { it.m_vel = it.m_spin = Vector3::ZERO; }

    it.m_pos.add(it.m_vel * dt);
    const Quaternion w(0.f, it.m_spin.x, it.m_spin.y, it.m_spin.z);
    it.m_rot = it.m_rot + (w * it.m_rot) * (0.5f * dt); it.m_rot.normalise(); it.m_rot.ToRotationMatrix(it.m_axes);

    // hardest hit: contact speed change gathered over about 10 ms, minus what simply carrying its weight takes
    it.m_shock = it.m_shock * 0.95f + it.m_jolt; it.m_jolt = 0.f;
    it.m_hit = std::max(it.m_hit, it.m_shock - 0.15f);

    if (it.m_vel.squaredLength() < 0.0016f && it.m_spin.squaredLength() < 0.02f) it.m_still += dt; else it.m_still = 0.f;
    if (it.m_still > 0.8f && !it.m_on_vehicle) { it.m_asleep = true; it.m_vel = it.m_spin = Vector3::ZERO; }
}
