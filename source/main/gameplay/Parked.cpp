/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: parked cars, see Parked.h

#include "Parked.h"

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Character.h"
#include "Collisions.h"
#include "Coop.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "Interiors.h"
#include "LooseItem.h"
#include "People.h"
#include "SkyManager.h"
#include "SoundScriptManager.h"
#include "Terrain.h"
#include "Traffic.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>

using namespace Ogre;
using namespace RoR;

static const char* const PARK_GROUP = "RigItItemsRG";
static const float SEEN = 210.f, GONE = 250.f, TOUCH = 42.f, LEAVE = 60.f, HIGH = 26.f;
static const size_t SOLID_MAX = 26;
struct ParkedModel { const char* name; float l, h, w, share; };
static const ParkedModel CARS[] = { { "sedan", 4.75f, 1.42f, 1.84f, 30.f }, { "hatch", 4.05f, 1.43f, 1.74f, 18.f }, { "wagon", 4.8f, 1.46f, 1.84f, 12.f }, { "suv", 4.8f, 1.78f, 1.94f, 13.f }, { "pickup", 5.45f, 1.74f, 1.98f, 14.f }, { "van", 5.15f, 2.02f, 2.0f, 6.f }, { "coupe", 4.65f, 1.31f, 1.90f, 4.f } };
static const int CAR_N = sizeof(CARS) / sizeof(CARS[0]);

Parked& RoR::GetParked() { static Parked p; return p; }

static float Flat(Vector3 const& a, Vector3 const& b) { return std::hypot(a.x - b.x, a.z - b.z); }
static Vector3 Nose(float yaw) { return Vector3(std::cos(yaw), 0.f, -std::sin(yaw)); }
static float Hour()
{
#ifdef USE_CAELUM
    if (App::GetGameContext()->GetTerrain() && App::GetGameContext()->GetTerrain()->getSkyManager()) return App::GetGameContext()->GetTerrain()->getSkyManager()->GetHour();
#endif
    return 12.f;
}
static void DoorSound(Vector3 const& at)
{
    if (!App::GetSoundScriptManager() || App::GetSoundScriptManager()->isDisabled()) return; SoundScriptInstancePtr s = App::GetSoundScriptManager()->createInstance("rigit/door_shut", SoundScriptInstance::ACTOR_ID_TERRAIN_OBJECT); if (!s) return; s->setPosition(at + Vector3(0.f, 1.f, 0.f)); s->setGain(.7f); s->start();
}
static unsigned Mix(unsigned x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }

void Parked::Load(std::string const& group)
{
    this->Clear(); m_places.clear(); m_cells.clear(); m_shapes.assign(CAR_N, Shape());
    try
    {
        if (!ResourceGroupManager::getSingleton().resourceExists(group, "rigit_parked.bin")) return;
        DataStreamPtr s = ResourceGroupManager::getSingleton().openResource("rigit_parked.bin", group); char tag[4]; unsigned n = 0; s->read(tag, 4); s->read(&n, 4); if (std::memcmp(tag, "PARK", 4) != 0 || n > 200000) return;
#pragma pack(push, 1)
        struct Rec { float x, y, z; unsigned char a, kind; unsigned short building; };
#pragma pack(pop)
        std::vector<Rec> r(n); if (s->read(r.data(), n * sizeof(Rec)) != n * sizeof(Rec)) return; m_places.resize(n); float sum = 0.f; for (ParkedModel const& m : CARS) sum += m.share;
        for (unsigned k = 0; k < n; k++)
        {
            Place& p = m_places[k]; const unsigned h = Mix(k * 7919u + 17u); p.at = Vector3(r[k].x, r[k].y, r[k].z); const float a = r[k].a / 256.f * Math::TWO_PI; p.kind = r[k].kind; p.building = r[k].building;
            // nobody parks to the inch, and some like to drive out nose first
            const float side = ((h & 255) / 255.f - .5f) * .34f, deep = ((h >> 8 & 255) / 255.f - .5f) * .5f; const Vector3 d(std::sin(a), 0.f, std::cos(a)); p.at += Vector3(d.z, 0.f, -d.x) * side + d * deep;
            p.yaw = std::atan2(-d.z, d.x) + ((h >> 16 & 255) / 255.f - .5f) * .09f; if (p.kind == DRIVE && h % 5 == 0) p.yaw += Math::PI; if (p.kind != DRIVE && h % 7 == 0) p.yaw += Math::PI;
            const unsigned g = Mix(h + 5u); float x = (g % 10007) / 10007.f * sum; int m = 0; while (m + 1 < CAR_N && x > CARS[m].share) { x -= CARS[m].share; m++; } p.model = (unsigned char)m; p.col = (unsigned char)(g / 10007 % 14); p.luck = (Mix(g) % 9973) / 9973.f;
            p.cell = Key(p.at.x, p.at.z); m_cells[p.cell].places.push_back(k);
        }
        for (auto& c : m_cells) { Vector3 q = Vector3::ZERO; for (unsigned k : c.second.places) q += m_places[k].at; c.second.mid = q / (float)c.second.places.size(); }
        LOG("[RigIt|Parked] " + TOSTRING(n) + " places");
    }
    catch (Exception& e) { LOG("[RigIt|Parked] " + e.getDescription()); m_places.clear(); m_cells.clear(); }
}

void Parked::Clear()
{
    for (auto& c : m_cells) this->Close(c.second); m_open.clear(); m_solid.clear(); m_errands.clear(); m_shown = 0; m_look_t = 0.f;
}

/// At home at night, at the store by day. By luck, but the same for every player and for the whole day
bool Parked::Wanted(Place const& p, float hour) const
{
    static const float H[] = { 0.f, 5.f, 7.f, 9.f, 12.f, 15.f, 17.5f, 20.f, 22.f, 24.f }, AWAY[] = { .02f, .04f, .22f, .30f, .36f, .36f, .24f, .10f, .05f, .02f }, SHOP[] = { .02f, .03f, .10f, .28f, .42f, .40f, .44f, .30f, .10f, .02f };
    int i = 0; while (i < 8 && hour >= H[i + 1]) i++; const float f = Math::Clamp((hour - H[i]) / (H[i + 1] - H[i]), 0.f, 1.f); const float full = p.kind == DRIVE ? .62f : p.kind == GARAGE ? .55f : .66f;
    if (p.kind == STORE) return p.luck < SHOP[i] + (SHOP[i + 1] - SHOP[i]) * f;
    return p.luck < full - (AWAY[i] + (AWAY[i + 1] - AWAY[i]) * f) * (p.kind == GARAGE ? .3f : 1.f);
}

void Parked::Pose(Place const& p, Vector3& centre, Quaternion& q) const
{
    const Vector3 d = Nose(p.yaw); const float half = CARS[p.model].l * .3f; Vector3 f = p.at + d * half, r = p.at - d * half; Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions();
    const float yf = col->getSurfaceHeightBelow(f.x, f.z, p.at.y + 1.2f), yr = col->getSurfaceHeightBelow(r.x, r.z, p.at.y + 1.2f); f.y = std::abs(yf - p.at.y) < 1.2f ? yf : p.at.y; r.y = std::abs(yr - p.at.y) < 1.2f ? yr : p.at.y;
    const Vector3 u = (f - r).normalisedCopy(), side = u.crossProduct(Vector3::UNIT_Y).normalisedCopy(), up = side.crossProduct(u); q = Quaternion(u, up, side); centre = (f + r) * .5f + up * (CARS[p.model].h * .5f + .005f);
}

/// The mesh of the traffic, as it is seen from afar: its corners, to be put down many times over
bool Parked::LoadShape(int model)
{
    Shape& s = m_shapes[model]; if (s.ok) return true; MeshPtr m = MeshManager::getSingleton().load(std::string("rigit_car_") + CARS[model].name + ".mesh", PARK_GROUP); s.mid = m->getBounds().getCenter();
    for (unsigned short k = 0; k < m->getNumSubMeshes(); k++)
    {
        SubMesh* sm = m->getSubMesh(k); if (sm->useSharedVertices) continue; const bool paint = sm->getMaterialName().find("paint") != std::string::npos; VertexData* vd = sm->vertexData; const unsigned base = (unsigned)(s.v.size() / 8);
        const VertexElement* el[3] = { vd->vertexDeclaration->findElementBySemantic(VES_POSITION), vd->vertexDeclaration->findElementBySemantic(VES_NORMAL), vd->vertexDeclaration->findElementBySemantic(VES_TEXTURE_COORDINATES) }; s.v.resize(s.v.size() + vd->vertexCount * 8, 0.f);
        for (int e = 0; e < 3; e++)
        {
            if (!el[e]) continue; HardwareVertexBufferSharedPtr b = vd->vertexBufferBinding->getBuffer(el[e]->getSource()); const unsigned char* q = static_cast<const unsigned char*>(b->lock(HardwareBuffer::HBL_READ_ONLY)) + vd->vertexStart * b->getVertexSize();
            for (size_t i = 0; i < vd->vertexCount; i++, q += b->getVertexSize()) std::memcpy(&s.v[(base + i) * 8 + (e == 0 ? 0 : e == 1 ? 3 : 6)], q + el[e]->getOffset(), (e == 2 ? 2 : 3) * sizeof(float)); b->unlock();
        }
        for (size_t i = 0; i < vd->vertexCount; i++) { float* t = &s.v[(base + i) * 8 + 6]; if (paint) t[0] = -1.f; else t[1] *= .5f; }          // painted: which color, comes when it is put down
        HardwareIndexBufferSharedPtr ib = sm->indexData->indexBuffer; const bool wide = ib->getType() == HardwareIndexBuffer::IT_32BIT; const void* q = ib->lock(HardwareBuffer::HBL_READ_ONLY);
        for (size_t i = 0; i < sm->indexData->indexCount; i++) s.i.push_back((unsigned short)(base + (wide ? static_cast<const unsigned*>(q)[sm->indexData->indexStart + i] : static_cast<const unsigned short*>(q)[sm->indexData->indexStart + i]))); ib->unlock();
    }
    return s.ok = true;
}

bool Parked::Taken(Place const& p) const
{
    for (ActorPtr& a : App::GetGameContext()->GetActorManager()->GetActors()) if (a->ar_num_nodes > 0 && a->ar_state != ActorState::DISPOSED && Flat(a->getPosition(), p.at) < 4.2f && std::abs(a->getPosition().y - p.at.y) < 3.f) return true;
    for (LooseItemPtr& it : App::GetGameContext()->GetActorManager()->GetLooseItems().GetItems()) if (Flat(it->getPosition(), p.at) < 1.6f + it->getHalfSize().x && std::abs(it->getPosition().y - p.at.y) < 2.5f) return true; return false;
}

void Parked::Open(Cell& c, float hour)
{
    for (unsigned k : c.places)
    {
        Place& p = m_places[k]; p.moved = false; p.full = this->Wanted(p, hour); if (!p.full) continue;
        if (this->Taken(p)) p.full = false;
    }
    c.open = true; c.stale = true;
}

void Parked::Close(Cell& c)
{
    LooseItemManager& items = App::GetGameContext()->GetActorManager()->GetLooseItems();
    for (unsigned k : c.places) { Place& p = m_places[k]; if (p.body) { if (!p.body->isRemoved()) items.Remove(p.body->getId()); p.body = nullptr; } }
    if (c.ent) { SceneManager* sm = App::GetGfxScene()->GetSceneManager(); c.node->detachAllObjects(); sm->destroyEntity(c.ent); sm->destroySceneNode(c.node); c.ent = nullptr; c.node = nullptr; }
    if (c.mesh) { MeshManager::getSingleton().remove(c.mesh->getHandle()); c.mesh.reset(); } c.open = c.stale = false;
}

/// All of them in one mesh
void Parked::Build(Cell& c)
{
    c.stale = false; SceneManager* sm = App::GetGfxScene()->GetSceneManager(); if (c.ent) { c.node->detachAllObjects(); sm->destroyEntity(c.ent); c.ent = nullptr; } if (c.mesh) { MeshManager::getSingleton().remove(c.mesh->getHandle()); c.mesh.reset(); }
    size_t nv = 0, ni = 0; for (unsigned k : c.places) if (m_places[k].full && this->LoadShape(m_places[k].model)) { nv += m_shapes[m_places[k].model].v.size() / 8; ni += m_shapes[m_places[k].model].i.size(); } if (nv == 0) return;
    const std::string name = "rigit_parked_" + TOSTRING(m_serial++); c.mesh = MeshManager::getSingleton().createManual(name, PARK_GROUP); SubMesh* sub = c.mesh->createSubMesh(); sub->useSharedVertices = false; sub->vertexData = new VertexData(); sub->vertexData->vertexCount = nv;
    VertexDeclaration* decl = sub->vertexData->vertexDeclaration; decl->addElement(0, 0, VET_FLOAT3, VES_POSITION); decl->addElement(0, 12, VET_FLOAT3, VES_NORMAL); decl->addElement(0, 24, VET_FLOAT2, VES_TEXTURE_COORDINATES, 0);
    std::vector<float> v; v.reserve(nv * 8); std::vector<unsigned> idx; idx.reserve(ni); AxisAlignedBox box;
    for (unsigned k : c.places)
    {
        Place const& p = m_places[k]; if (!p.full) continue; Shape const& s = m_shapes[p.model]; Vector3 at; Quaternion q; this->Pose(p, at, q); at -= c.mid; const unsigned base = (unsigned)(v.size() / 8); const float cu = (p.col % 4 + .5f) / 4.f, cv = .5f + (p.col / 4 + .5f) / 8.f;
        Matrix3 r; q.ToRotationMatrix(r); for (size_t i = 0; i < s.v.size(); i += 8) { const float* e = &s.v[i]; const Vector3 w = at + r * (Vector3(e[0], e[1], e[2]) - s.mid), n = r * Vector3(e[3], e[4], e[5]); box.merge(w); const float o[8] = { w.x, w.y, w.z, n.x, n.y, n.z, e[6] < 0.f ? cu : e[6], e[6] < 0.f ? cv : e[7] }; v.insert(v.end(), o, o + 8); }
        for (unsigned short i : s.i) idx.push_back(base + i);
    }
    HardwareVertexBufferSharedPtr vb = HardwareBufferManager::getSingleton().createVertexBuffer(32, nv, HardwareBuffer::HBU_STATIC_WRITE_ONLY); vb->writeData(0, nv * 32, v.data(), true); sub->vertexData->vertexBufferBinding->setBinding(0, vb);
    const bool wide = nv > 65535; HardwareIndexBufferSharedPtr ib = HardwareBufferManager::getSingleton().createIndexBuffer(wide ? HardwareIndexBuffer::IT_32BIT : HardwareIndexBuffer::IT_16BIT, idx.size(), HardwareBuffer::HBU_STATIC_WRITE_ONLY);
    if (wide) ib->writeData(0, idx.size() * 4, idx.data(), true); else { std::vector<unsigned short> small_(idx.begin(), idx.end()); ib->writeData(0, small_.size() * 2, small_.data(), true); }
    sub->indexData->indexBuffer = ib; sub->indexData->indexCount = idx.size(); sub->setMaterialName("rigit_parked", PARK_GROUP); c.mesh->_setBounds(box); c.mesh->_setBoundingSphereRadius(box.getHalfSize().length() + box.getCenter().length()); c.mesh->load();
    c.ent = sm->createEntity(name, name, PARK_GROUP); c.ent->setRenderingDistance(GONE + 60.f); c.ent->setVisibilityFlags(NEAR_SHADOW); if (!c.node) c.node = sm->getRootSceneNode()->createChildSceneNode(c.mid); c.node->attachObject(c.ent);
}

/// It is not parked there any more
void Parked::Vacate(unsigned k)
{
    Place& p = m_places[k]; if (p.full) { p.full = false; auto c = m_cells.find(p.cell); if (c != m_cells.end() && c->second.open) c->second.stale = true; } p.body = nullptr;
}

bool Parked::Solid(Vector3 const& at, float r) const
{
    for (int key : m_open) { auto c = m_cells.find(key); if (c == m_cells.end() || Flat(c->second.mid, at) > r + 64.f) continue; for (unsigned k : c->second.places) if (m_places[k].full && Flat(m_places[k].at, at) < r && std::abs(m_places[k].at.y - at.y) < 3.f) return true; }
    return false;
}

void Parked::Update(ActorPtrVec& actors, float dt)
{
    if (m_places.empty() || dt <= 0.f || !App::GetGameContext()->GetTerrain()) return; Character* person = App::GetGameContext()->GetPlayerCharacter(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); if (!person && !mine) return;
    const Vector3 me = mine ? mine->getPosition() : person->getPosition(), eye = App::GetCameraManager()->GetCameraNode()->getPosition(); const float hour = Hour(); LooseItemManager& items = App::GetGameContext()->GetActorManager()->GetLooseItems(); Traffic& traffic = App::GetGameContext()->GetActorManager()->GetTraffic();
    if (App::rigit_traffic->getFloat() <= 0.f || !items.IsDefined("car_sedan")) { if (!m_open.empty()) this->Clear(); return; }

    // somebody ran into it: from now on it is a wreck like any other
    for (size_t i = 0; i < m_solid.size();)
    {
        Place& p = m_places[m_solid[i]]; if (!p.full || !p.body || p.body->isRemoved()) { p.body = nullptr; m_solid.erase(m_solid.begin() + i); continue; }
        if (!p.body->isAsleep() && p.body->getPosition().squaredDistance(p.body_at) > .02f * .02f) { p.body->setVisible(true); traffic.Adopt(p.body, CARS[p.model].name, p.col); this->Vacate(m_solid[i]); m_solid.erase(m_solid.begin() + i); continue; } i++;
    }

    m_look_t -= dt; if (m_look_t <= 0.f)
    {
        m_look_t = .25f;
        // the neighbourhoods around: new ones appear where the fog and the houses hide it
        for (size_t i = 0; i < m_open.size();) { Cell& c = m_cells[m_open[i]]; if (Flat(c.mid, eye) > GONE && Flat(c.mid, me) > GONE) { this->Close(c); m_open.erase(m_open.begin() + i); } else i++; }
        for (int x = -4; x <= 4; x++) for (int z = -4; z <= 4; z++) { const int key = Key(me.x + x * 64.f, me.z + z * 64.f); auto c = m_cells.find(key); if (c == m_cells.end() || c->second.open || Flat(c->second.mid, me) > SEEN) continue; this->Open(c->second, hour); m_open.push_back(key); }
        // the ones you can touch
        std::vector<std::pair<float, unsigned>> near_;
        for (int key : m_open) { Cell& c = m_cells[key]; if (Flat(c.mid, me) > TOUCH + 64.f) continue; for (unsigned k : c.places) { Place& p = m_places[k]; if (!p.full) continue; const float d = Flat(p.at, me) + std::abs(p.at.y - me.y) * 2.f; if (d < TOUCH || (p.body && d < LEAVE)) near_.push_back({ d - (p.body ? 6.f : 0.f), k }); } }
        std::sort(near_.begin(), near_.end()); if (near_.size() > SOLID_MAX) near_.resize(SOLID_MAX);
        for (size_t i = 0; i < m_solid.size();) { const unsigned k = m_solid[i]; bool stay = false; for (auto& n : near_) stay = stay || n.second == k; if (stay) { i++; continue; } if (m_places[k].body && !m_places[k].body->isRemoved()) items.Remove(m_places[k].body->getId()); m_places[k].body = nullptr; m_solid.erase(m_solid.begin() + i); }
        for (auto& n : near_)
        {
            Place& p = m_places[n.second];
            // somebody else is there already: a vehicle that was put down, or the car a friend saw driving off
            bool taken = traffic.CarAt(p.at, 2.4f); for (ActorPtr& a : actors) if (!taken && a->ar_num_nodes > 0 && a->ar_state != ActorState::DISPOSED) { const Vector3 q = a->getPosition(); taken = Flat(q, p.at) < (p.body ? 1.6f : 3.4f) && std::abs(q.y - p.at.y) < 3.f; }
            if (taken) { if (p.body && !p.body->isRemoved()) items.Remove(p.body->getId()); this->Vacate(n.second); continue; }
            if (p.body) continue; Vector3 at; Quaternion q; this->Pose(p, at, q); LooseItemPtr it = items.Spawn(std::string("car_") + CARS[p.model].name, p.at, 0.f); if (!it) continue; it->carryTo(at, q); it->setMaterial(0, "rigit_car_paint_" + TOSTRING((int)p.col), PARK_GROUP); it->rest(); it->setVisible(false); p.body = it; p.body_at = it->getPosition(); m_solid.push_back(n.second);
        }
    }
    int built = 0; m_shown = 0; for (int key : m_open) { Cell& c = m_cells[key]; if (c.stale && built < 1) { try { this->Build(c); } catch (Exception& e) { LOG("[RigIt|Parked] " + e.getDescription()); } built++; } if (c.ent) m_shown++; }
    this->Errands(me, hour, dt);
}

// ---------------------------------------------------------------- somebody has to go somewhere

/// Drives the way in the mind first, just as Traffic::PullOut() will: does it scrape along anybody who is parked here?
bool Parked::Scrapes(unsigned k, std::vector<Vector3> const& way, float back) const
{
    Place const& p = m_places[k]; Vector3 at = p.at; float yaw = p.yaw; const float len = CARS[p.model].l * .5f; Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions(); size_t i = 0;
    auto hits = [&]() { const Vector3 n = Nose(yaw); for (unsigned o : m_solid) { Place const& q = m_places[o]; if (o == k || !q.full || Flat(q.at, at) > 7.f || std::abs(q.at.y - at.y) > 3.f) continue; const Vector3 m = Nose(q.yaw); const float l = CARS[q.model].l * .5f; for (float a : { -1.f, 0.f, 1.f }) for (float b : { -1.f, 0.f, 1.f }) if (Flat(at + n * (a * (len - .9f)), q.at + m * (b * (l - .9f))) < 1.86f) return true; } return false; };
    auto aim = [&]() { return std::remainder(std::atan2(-(way[i].z - at.z), way[i].x - at.x) - yaw, Math::TWO_PI); }; Vector3 was = at; const float STEP = .4f;
    for (float left = back; left > 0.f; left -= STEP) { if (left < 4.6f) yaw += Math::Clamp(aim(), -1.f, 1.f) * STEP / 4.2f; at -= Nose(yaw) * STEP; if (hits()) return true; const Vector3 up(0.f, .9f, 0.f), n = Nose(yaw), z(n.z * .7f, 0.f, -n.x * .7f), t = at - n * (len + .5f) + up; if (col->nearestTri(at + up, t) < 1.f || col->nearestTri(t + z, t - z) < 1.f) return true; }
    for (int s = 0; s < 110; s++)
    {
        const float far_ = Flat(way[i], at); if ((far_ < 3.8f || (far_ < 9.f && std::abs(aim()) > 1.5f)) && ++i >= 1) return false; yaw += Math::Clamp(2.f * std::sin(Math::Clamp(aim(), -1.35f, 1.35f)) / std::max(std::max(far_, 1.f), len * 1.6f), -.19f, .19f) * STEP; at += Nose(yaw) * STEP; at.y += Math::Clamp(way[i].y - at.y, -.1f, .1f);
        if (hits()) return true; if (s % 4 == 3) { const Vector3 up(0.f, .9f, 0.f), n = Nose(yaw) * (len + .4f); if (col->nearestTri(was + up, at + n + up) < 1.f) return true; was = at; }
    }
    return true;
}

/// How it gets from its place onto the road: backwards first if its nose points to a wall, then in one sweep onto the nearest lane. Nothing may be in between
bool Parked::WayOut(unsigned k, std::vector<Vector3>& way, float& back) const
{
    Place const& p = m_places[k]; Traffic& traffic = App::GetGameContext()->GetActorManager()->GetTraffic(); Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions(); Vector3 q, dir; unsigned lane; float s; const float far_ = traffic.NearestLane(p.at, q, dir, lane, s); static const bool why = std::getenv("RIGIT_ERRANDS") != nullptr; auto no = [&](const char* w) { if (why) LOG(std::string("[RigIt|Parked] stays: ") + w + " road " + TOSTRING(Flat(q, p.at)) + " kind " + TOSTRING((int)p.kind)); return false; }; if (far_ < 0.f || Flat(q, p.at) > 48.f || std::abs(q.y - p.at.y) > 3.f) return no("far");
    const Vector3 nose = Nose(p.yaw); Vector3 out = q - p.at; out.y = 0.f; out.normalise(); back = 0.f; Vector3 from = p.at;
    auto free_ = [&](Vector3 a, Vector3 b) { a.y += .8f; b.y += .8f; if (a.distance(b) < .5f) return true; if (col->nearestTri(a, b) < 1.f) return false; const Vector3 d = b - a; for (unsigned o : m_solid) { if (o == k || !m_places[o].full) continue; const float t = Math::Clamp((m_places[o].at - a).dotProduct(d) / d.squaredLength(), 0.f, 1.f); if (Flat(a + d * t, m_places[o].at) < 2.6f) return false; } return true; };
    if (nose.dotProduct(out) < .25f) { back = 7.f; const Vector3 b = p.at - nose * (CARS[p.model].l * .5f + 8.f); if (!free_(p.at - nose * (CARS[p.model].l * .5f + .3f), b)) return no("behind"); from = p.at - nose * 7.f; } else if (!free_(p.at + nose * (CARS[p.model].l * .5f + .3f), p.at + nose * (CARS[p.model].l * .5f + 3.f))) return no("ahead");
    if (Flat(q, from) < 5.f) { way = { from + dir * 9.f, from + dir * 18.f }; way[0] = q + dir * 9.f; way[1] = q + dir * 18.f; return true; }        // the street is right there
    const Vector3 on = q + dir * std::max(4.f, Flat(q, from) * .35f); if (!free_(from + (on - from).normalisedCopy() * 3.f, on)) return no("across"); way = { on, on + dir * 9.f, on + dir * 18.f }; return true;
}

Vector3 Parked::Door(Place const& p, Vector3 const& me) const
{
    std::vector<Interiors::Entrance> doors; App::GetGameContext()->GetActorManager()->GetInteriors().Entrances(p.at, 40.f, doors); Vector3 from(0.f, -1000.f, 0.f); float near_ = 1e9f;
    for (Interiors::Entrance const& o : doors) { const Vector3 q = o.at + o.out * .7f; const float a = Flat(q, p.at); if (std::abs(o.at.y - p.at.y) < 3.2f && a > 3.f && a < near_ && Flat(q, me) > 4.f) { near_ = a; from = q; } }
    if (from.y > -900.f) from.y = App::GetGameContext()->GetTerrain()->GetCollisions()->getSurfaceHeightBelow(from.x, from.z, from.y + 1.f); return from;
}

/// From the lane into the place, nose first, in one sweep to the right. Tried out in the mind from several spots on the lane; the best one is taken
bool Parked::WayIn(unsigned k, int model, unsigned lane, float s, std::vector<Traffic::Stand_>& in, float& from) const
{
    Place const& p = m_places[k]; Traffic& traffic = App::GetGameContext()->GetActorManager()->GetTraffic(); Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions(); const float len = CARS[model].l * .5f, STEP = Traffic::STEP_IN; Vector3 q, dir; if (!traffic.LanePoint(lane, s, q, dir)) return false;
    Vector3 out = q - p.at; out.y = 0.f; if (out.normalise() < 3.f) return false; float yaw_in = p.yaw; if (Nose(yaw_in).dotProduct(out) > 0.f) yaw_in += Math::PI; const Vector3 nose = Nose(yaw_in), side(-nose.z, 0.f, nose.x); if (nose.dotProduct(dir) < -.35f) return false;
    std::vector<unsigned> others; for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) { auto c = m_cells.find(Key(p.at.x + x * 64.f, p.at.z + z * 64.f)); if (c != m_cells.end()) for (unsigned o : c->second.places) if (o != k && m_places[o].full && std::abs(m_places[o].at.y - p.at.y) < 3.f && Flat(m_places[o].at, p.at) < 60.f) others.push_back(o); }
    auto hits = [&](Vector3 const& at, float yaw) { const Vector3 n = Nose(yaw); for (unsigned o : others) { Place const& b = m_places[o]; if (Flat(b.at, at) > 7.f) continue; const Vector3 m = Nose(b.yaw); const float l = CARS[b.model].l * .5f; for (float u : { -1.f, 0.f, 1.f }) for (float w : { -1.f, 0.f, 1.f }) if (Flat(at + n * (u * (len - .9f)), b.at + m * (w * (l - .9f))) < 1.86f) return true; } return false; };
    float best = 1e9f; std::vector<Traffic::Stand_> way;
    for (float before = 3.f; before < 27.f; before += 1.5f)
    {
        Vector3 at, d; if (!traffic.LanePoint(lane, s - before, at, d)) break; float yaw = std::atan2(-d.z, d.x); way.assign(1, { at, yaw }); bool good = true; const float all = Flat(at, p.at);
        for (int n = 0; n < 190; n++)
        {
            const float a = (at - p.at).dotProduct(nose); if (a > -.05f) break; const Vector3 to = p.at + nose * (a + 4.4f); const float aim = std::remainder(std::atan2(-(to.z - at.z), to.x - at.x) - yaw, Math::TWO_PI), far_ = std::max(4.f, Flat(to, at));
            yaw += Math::Clamp(2.f * std::sin(Math::Clamp(aim, -1.35f, 1.35f)) / far_, -.195f, .195f) * STEP; at += Nose(yaw) * STEP; const float left = std::max(STEP, Flat(at, p.at)); at.y += (p.at.y - at.y) * std::min(1.f, STEP / left); way.push_back({ at, yaw }); if (hits(at, yaw) || way.size() > 185 || left > all + 12.f) { good = false; break; }
        }
        const float off = std::abs((at - p.at).dotProduct(side)), turned = std::abs(std::remainder(yaw - yaw_in, Math::TWO_PI)); if (!good || way.size() < 6 || off > .45f || turned > .14f || (at - p.at).dotProduct(nose) < -.5f) continue; const float cost = off + turned * 3.f + way.size() * .01f; if (cost >= best) continue;
        // walls, fences, trees
        for (size_t i = 0; i + 1 < way.size() && good; i += 4) { const Traffic::Stand_ &a = way[i], &b = way[std::min(i + 4, way.size() - 1)]; const Vector3 up(0.f, .95f, 0.f), n = Nose(b.yaw), z(n.z * .85f, 0.f, -n.x * .85f), t = b.at + n * (len + .25f) + up; if (col->nearestTri(a.at + up, t) < 1.f || col->nearestTri(t + z, t - z) < 1.f || col->nearestTri(t + z, b.at + z + up) < 1.f || col->nearestTri(t - z, b.at - z + up) < 1.f) good = false; }
        if (good) { best = cost; in = way; from = s - before; }
    }
    return best < 1e8f;
}

bool Parked::Arrival(Vector3 const& me, float hour)
{
    struct Took { std::chrono::steady_clock::time_point a = std::chrono::steady_clock::now(); ~Took() { typedef std::chrono::duration<float, std::milli> Ms; const float ms = Ms(std::chrono::steady_clock::now() - a).count(); if (std::getenv("RIGIT_ERRANDS")) LOG("[RigIt|Parked] thought for " + TOSTRING(ms) + " ms"); } } took;
    static unsigned seed = 77; static const bool often = std::getenv("RIGIT_ERRANDS") != nullptr; Traffic& traffic = App::GetGameContext()->GetActorManager()->GetTraffic(); std::vector<unsigned> free_;
    for (int key : m_open) { Cell& c = m_cells[key]; if (Flat(c.mid, me) > 130.f) continue; for (unsigned k : c.places) { Place const& p = m_places[k]; const float d = Flat(p.at, me); if (p.full || p.kind == GARAGE || d < 9.f || d > 85.f || std::abs(p.at.y - me.y) > 6.f) continue; free_.push_back(k); } }
    int tries = 0; for (int n = 0; n < 24 && !free_.empty() && tries < 2; n++)
    {
        seed = Mix(seed + 1); const unsigned k = free_[seed % free_.size()]; Place const& p = m_places[k]; const bool store = p.kind == STORE, time_ = store ? hour > 8.f && hour < 20.f : hour > 14.5f && hour < 23.f; if (!time_ && (seed >> 12) % 4) continue; bool busy = false; for (Errand const& e : m_errands) busy = busy || e.place == (int)k || Flat(m_places[e.place].at, p.at) < 7.f; if (busy) continue;
        Vector3 q, dir; unsigned lane; float s; if (traffic.NearestLane(p.at, q, dir, lane, s) < 0.f || Flat(q, p.at) > 48.f || std::abs(q.y - p.at.y) > 3.f || (p.at - q).dotProduct(Vector3(-dir.z, 0.f, dir.x)) < 1.f) continue; tries++;
        Errand e; std::string model; int id = traffic.Visitor(lane, std::max(0.f, s - 12.f), model, e.col); if (!id) { if (often) LOG("[RigIt|Parked] nobody comes by there"); continue; } e.model = -1; for (int m = 0; m < CAR_N; m++) if (model == CARS[m].name) e.model = m; if (e.model < 0) continue;
        std::vector<Traffic::Stand_> in; float from; if (this->Taken(p) || !this->WayIn(k, e.model, lane, s, in, from)) { if (often) LOG("[RigIt|Parked] no way in, kind " + TOSTRING((int)p.kind) + " road " + TOSTRING(Flat(q, p.at))); continue; } if (!traffic.Visit(id, lane, from, in)) continue;
        e.place = (int)k; e.stage = 10; e.car = id; e.at = in.back().at; e.yaw = in.back().yaw; m_errands.push_back(e); if (often) LOG("[RigIt|Parked] somebody comes, " + model + " to " + TOSTRING(p.at) + " kind " + TOSTRING((int)p.kind) + " steps " + TOSTRING(in.size())); return true;
    }
    return false;
}

void Parked::Settle(unsigned k, int model, int colour, Vector3 const& at, float yaw)
{
    Place& p = m_places[k]; p.model = (unsigned char)model; p.col = (unsigned char)colour; p.at = at; p.yaw = yaw; p.full = true; p.body = nullptr; m_look_t = 0.f; auto c = m_cells.find(p.cell); if (c == m_cells.end() || !c->second.open) return;
    try { this->Build(c->second); } catch (Exception& e) { LOG("[RigIt|Parked] " + e.getDescription()); }
}

void Parked::Settled(std::string const& model, int colour, Vector3 const& at, float yaw)
{
    for (int key : m_open) for (unsigned k : m_cells[key].places) { Place const& p = m_places[k]; if (p.full || Flat(p.at, at) > 1.9f || std::abs(p.at.y - at.y) > 2.f) continue; for (int m = 0; m < CAR_N; m++) if (model == CARS[m].name) { this->Settle(k, m, colour, at, yaw); if (std::getenv("RIGIT_ERRANDS")) LOG("[RigIt|Parked] is here, a friend's " + model); return; } }
}

void Parked::Errands(Vector3 const& me, float hour, float dt)
{
    People& folk = App::GetGfxScene()->GetPeople(); Traffic& traffic = App::GetGameContext()->GetActorManager()->GetTraffic(); static const char* often = std::getenv("RIGIT_ERRANDS");
    for (size_t i = 0; i < m_errands.size();)
    {
        Errand& e = m_errands[i]; e.t += dt; Place& p = m_places[e.place];
        if (e.car || e.stage > 9)                                       // somebody who comes here
        {
            bool done = false; const int state = e.car ? traffic.VisitState(e.car) : 0;
            if (e.stage == 10)
            {
                if (state < 0 || (state == 1 && (e.t > 90.f || p.full))) { traffic.EndVisit(e.car, false); done = true; if (often) LOG("[RigIt|Parked] doesn't come after all, " + TOSTRING(state) + " t " + TOSTRING(e.t)); }
                else if (state == 3) { e.stage = 11; e.t = 0.f; }
            }
            else if (e.stage == 11)
            {
                if (state != 3 || p.full) done = true;
                else if (e.t > 1.7f)
                {
                    traffic.EndVisit(e.car, true); e.car = 0; this->Settle(e.place, e.model, e.col, e.at, e.yaw); DoorSound(p.at); const Vector3 n = Nose(p.yaw), left(n.z, 0.f, -n.x), out = p.at + left * (CARS[p.model].w * .5f + .55f) + n * .2f;
                    e.door = this->Door(p, me); if (e.door.y < -900.f) e.door = folk.Sidewalk(p.at, 14.f, 55.f); if (often) LOG("[RigIt|Parked] is here, kind " + TOSTRING((int)p.kind) + " walks " + TOSTRING(e.door.y < -900.f ? -1.f : Flat(e.door, p.at)));
                    if (e.door.y < -900.f || Flat(out, me) < 1.f) done = true; else { e.person = folk.Enter("", out, 0.f); folk.Direct(e.person, People::GO, e.door, 1.45f); e.stage = 12; e.t = 0.f; }
                }
            }
            else if (folk.State(e.person) == 2 || Flat(folk.Where(e.person), e.door) < 1.1f || e.t > 70.f) done = true;
            if (done) { if (e.person) folk.Leave(e.person); m_errands.erase(m_errands.begin() + i); } else i++; continue;
        }
        bool over = !p.full || e.t > 80.f;
        if (!over && e.stage == 0 && (folk.State(e.person) == 2 || Flat(folk.Where(e.person), e.door) < 1.1f)) { e.stage = 1; e.t = 0.f; folk.Leave(e.person); e.person = 0; DoorSound(p.at); }
        else if (!over && e.stage == 1 && e.t > 2.5f)
        {
            if (this->WayOut(e.place, e.way, e.back) && !this->Scrapes(e.place, e.way, e.back)) { LooseItemManager& items = App::GetGameContext()->GetActorManager()->GetLooseItems(); if (p.body && !p.body->isRemoved()) items.Remove(p.body->getId()); const unsigned k = e.place; this->Vacate(k); traffic.DriveOff(CARS[p.model].name, p.col, p.at, p.yaw, e.way, e.back); if (often) LOG("[RigIt|Parked] drives off, backwards " + TOSTRING(e.back)); }
            over = true;
        }
        if (over) { if (e.person) folk.Leave(e.person); m_errands.erase(m_errands.begin() + i); } else i++;
    }
    m_errand_t -= dt; if (m_errand_t > 0.f || m_errands.size() > 2 || m_solid.empty() || !App::GetCoop()->Leads(me) || App::rigit_people->getFloat() <= 0.f) return;
    m_errand_t = often ? 3.f : hour > 6.f && hour < 22.f ? 14.f : 55.f;
    // one goes, one comes
    static bool comes = true; const bool only = often && std::string(often) == "in"; if (comes || only) { if (this->Arrival(me, hour)) { comes = false; return; } if (only) return; }
    // one of the cars near you, at random; who it belongs to comes from the sidewalk
    static unsigned seed = 7; seed = Mix(seed + 1); const unsigned k = m_solid[seed % m_solid.size()]; Place const& p = m_places[k]; const float d = Flat(p.at, me); if (d < 7.f || std::abs(p.at.y - me.y) > 6.f || p.kind == GARAGE) { m_errand_t = 1.f; return; }
    Errand e; e.place = (int)k; if (traffic.Leaving() > 1) { m_errand_t = 4.f; return; } if (!this->WayOut(k, e.way, e.back) || this->Scrapes(k, e.way, e.back)) { m_errand_t = .6f; return; } const Vector3 n = Nose(p.yaw), left(n.z, 0.f, -n.x); e.door = p.at + left * (CARS[p.model].w * .5f + .55f) + n * .2f;
    // out of the nearest door of a store or a house, else from the sidewalk
    Vector3 from = this->Door(p, me); if (from.y < -900.f) from = folk.Sidewalk(p.at, 9.f, 42.f);
    if (from.y < -900.f || Flat(from, me) < 4.f) { if (often) LOG("[RigIt|Parked] nobody around"); m_errand_t = .6f; return; } e.person = folk.Enter("", from, 0.f); folk.Direct(e.person, People::GO, e.door, 1.45f); m_errands.push_back(e); comes = true; if (often) LOG("[RigIt|Parked] somebody goes to his car, " + TOSTRING(Flat(from, p.at)) + " m");
}

std::string Parked::Report() const { size_t full = 0; for (int key : m_open) for (unsigned k : m_cells.at(key).places) full += m_places[k].full; return "parked " + TOSTRING(full) + " in " + TOSTRING(m_shown) + " meshes, solid " + TOSTRING(m_solid.size()) + ", errands " + TOSTRING(m_errands.size()); }
