/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "Interiors.h"

#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Character.h"
#include "Collisions.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "LooseItem.h"
#include "Terrain.h"

#include <OgreCamera.h>
#include <OgreDataStream.h>
#include <OgreManualObject.h>
#include <OgreMaterialManager.h>
#include <OgrePass.h>
#include <OgreResourceGroupManager.h>
#include <OgreSceneManager.h>
#include <OgreTechnique.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <functional>

using namespace Ogre;
using namespace RoR;

static const float CELL = 64.f, WAKE = 46.f, SLEEP = 62.f, OPEN_AT = 14.f, SHUT_AT = 22.f, SEE_IN = 42.f, SHEET = 0.09f;
static const uint8 QUEUE_ROOM = 11, QUEUE_HOLE = 12;                    // before the land and the towns
static const char* const WHAT[] = { "clerk", "till", "sleep", "host", "lift", "lease", "door" };
static const char* const ROOM_FILES = "RigItRooms";
static int CellOf(float x, float z) { return (int)std::floor(x / CELL) * 65536 + (int)std::floor(z / CELL); }
static bool ByHand(int kind) { return kind == Interiors::HOUSE || kind == Interiors::ROLL || kind == Interiors::BARN; }
static Vector2 Turned(int k, float x, float z) { return k == 0 ? Vector2(x, z) : k == 1 ? Vector2(z, -x) : k == 2 ? Vector2(-x, -z) : Vector2(-z, x); }
static Vector3 Spun(float yaw, Vector3 const& p) { const float c = std::cos(yaw), s = std::sin(yaw); return Vector3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c); }
static float Hash(int a, int b, int c) { uint32 h = (uint32)a * 374761393u + (uint32)b * 668265263u + (uint32)c * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }

Interiors::~Interiors() {}

static void Materials()
{
    if (!ResourceGroupManager::getSingleton().resourceGroupExists(ROOM_FILES)) ResourceGroupManager::getSingleton().createResourceGroup(ROOM_FILES);
    if (MaterialManager::getSingleton().getByName("rigit_room")) return;
    MaterialPtr m = MaterialManager::getSingleton().create("rigit_room", ROOM_FILES); m->setReceiveShadows(false); Pass* p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setVertexColourTracking(TVC_DIFFUSE | TVC_AMBIENT);      // light is baked into the colours
    { TextureUnitState* t = p->createTextureUnitState("rigit_room_atlas.png"); t->setNumMipmaps(4); t->setTextureFiltering(TFO_ANISOTROPIC); t->setTextureAnisotropy(4); t->setTextureAddressingMode(TextureUnitState::TAM_CLAMP); t->setColourOperationEx(LBX_MODULATE_X2, LBS_TEXTURE, LBS_CURRENT); }
    m = MaterialManager::getSingleton().create("rigit_room_hole", ROOM_FILES); m->setReceiveShadows(false); p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setColourWriteEnabled(false); p->setDepthWriteEnabled(true);
    m = MaterialManager::getSingleton().create("rigit_room_glass", ROOM_FILES); m->setReceiveShadows(false); p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setVertexColourTracking(TVC_DIFFUSE | TVC_AMBIENT); p->setSceneBlending(SBT_TRANSPARENT_ALPHA); p->setDepthWriteEnabled(false); p->setCullingMode(CULL_NONE);
}

void Interiors::Load(std::string const& group)
{
    this->Clear(); m_own.clear(); m_own_boxes.clear(); m_prop_boxes.clear(); m_box_pool.clear(); m_homes.clear(); m_dark.clear(); m_covers.clear(); m_up = m_hollow = -1; m_up_walls.clear(); m_up_key.clear(); m_buildings.clear(); m_units.clear(); m_plans.clear(); m_pieces.clear(); m_grid.clear(); m_solids.clear(); m_walls.clear(); m_colours.clear(); m_surfaces.clear(); m_kinds.clear(); m_names.clear(); m_unit_building.clear();
    if (!ResourceGroupManager::getSingleton().resourceExists(group, "rigit_rooms.bin")) return;
    try
    {
        DataStreamPtr s = ResourceGroupManager::getSingleton().openResource("rigit_rooms.bin", group); std::vector<char> d(s->size()); if (s->read(d.data(), d.size()) != d.size()) throw std::runtime_error("cut short");
        size_t at = 0; auto take = [&](void* to, size_t n) { if (at + n > d.size()) throw std::runtime_error("cut short"); std::memcpy(to, &d[at], n); at += n; };
        auto u8 = [&]() { uint8 v; take(&v, 1); return v; }; auto u16 = [&]() { uint16 v; take(&v, 2); return v; }; auto u32 = [&]() { uint32 v; take(&v, 4); return v; }; auto f32 = [&]() { float v; take(&v, 4); return v; };
        auto text = [&]() { std::string t(u8(), ' '); if (!t.empty()) take(&t[0], t.size()); return t; };
        char tag[4]; take(tag, 4); if (std::memcmp(tag, "RIRM", 4) != 0 || u32() != 2) throw std::runtime_error("unknown version");
        m_colours.resize(u8()); for (Colour& c : m_colours) { c.r = u8() / 255.f; c.g = u8() / 255.f; c.b = u8() / 255.f; c.glow = u8() != 0; c.tex = u8() & 15; }
        m_surfaces.resize(u8()); for (Surface& f : m_surfaces) { float v[6]; for (float& q : v) q = u8() / 255.f; f.a = Vector3(v[0], v[1], v[2]); f.b = Vector3(v[3], v[4], v[5]); f.pattern = u8(); f.tex = u8() & 15; }
        m_pieces.resize(u16()); for (Piece& p : m_pieces) { p.q.resize(u16()); for (PieceQuad& q : p.q) { q.colour = u8(); take(q.p.data(), 24); } p.hit.resize(u8()); for (Box16& h : p.hit) take(h.data(), 12); p.moves = u8() != 0; p.seats.resize(u8()); for (Seat& e : p.seats) { int16 v[3]; take(v, 6); e.at = Vector3(v[0], v[1], v[2]) * .001f; e.turn = u8() & 3; } }
        m_kinds.resize(u8()); for (std::string& t : m_kinds) t = text(); m_kinds.push_back("hallway"); m_names.resize(u16()); for (std::string& t : m_names) t = text();
        m_plans.resize(u32());
        for (Plan& p : m_plans)
        {
            p.kind = u8(); p.q.resize(u16()); for (Rect& r : p.q) { r.way = u8(); r.surface = u8(); take(r.v.data(), 10); }
            p.box.resize(u16()); for (Box16& b : p.box) take(b.data(), 12); p.props.resize(u16()); for (Prop& q : p.props) { q.piece = u8(); q.turn = u8(); take(&q.x, 2); take(&q.z, 2); take(&q.y, 2); }
            p.lamps.resize(u8()); for (auto& l : p.lamps) take(l.data(), 6); p.open.resize(u8()); for (Opening& o : p.open) { o.kind = u8(); o.side = u8(); o.var = u8(); take(&o.c, 2); take(&o.w, 2); take(&o.y0, 2); take(&o.y1, 2); take(&o.plane, 2); take(&o.inner, 2); }
            p.pts.resize(u8()); for (Point& q : p.pts) { q.what = u8(); q.turn = u8(); take(&q.x, 2); take(&q.z, 2); take(&q.y, 2); } p.rooms.resize(u8()); for (auto& r : p.rooms) take(r.data(), 12);
        }
        m_buildings.resize(u32());
        for (Building& b : m_buildings) { b.at.x = f32(); b.at.y = f32(); b.at.z = f32(); b.ex.x = f32(); b.ex.y = f32(); b.first = u32(); b.count = u8(); b.solids.resize(u8()); for (Vector2& v : b.solids) { v.x = f32(); v.y = f32(); } b.rest.resize(u16()); for (Box16& r : b.rest) take(r.data(), 12); }
        m_units.resize(u32()); for (Unit& u : m_units) { u.plan = u16(); u.name = u16(); u.x = f32(); u.y = f32(); u.z = f32(); if (u.plan >= m_plans.size()) throw std::runtime_error("bad plan"); }
        m_unit_building.assign(m_units.size(), 0);
        for (uint32 i = 0; i < m_buildings.size(); i++) { Building const& b = m_buildings[i]; if (b.first + b.count > m_units.size()) throw std::runtime_error("bad building"); for (int k = 0; k < b.count; k++) m_unit_building[b.first + k] = i; const Unit& u = m_units[b.first + b.count / 2]; const Vector3 w = this->World(b, u.x, 0.f, u.z); m_grid[CellOf(w.x, w.z)].push_back(i); }
        if (at < d.size()) for (Piece& p : m_pieces) p.name = text();
        m_surface_names.clear(); if (at < d.size()) for (size_t i = 0; i < m_surfaces.size(); i++) m_surface_names.push_back(text());
        for (Piece& p : m_pieces) for (PieceQuad const& q : p.q) for (int i = 0; i < 4; i++) p.size.merge(Vector3(q.p[i * 3], q.p[i * 3 + 1], q.p[i * 3 + 2]) * .001f);
        Materials(); LOG("[RigIt|Rooms] " + TOSTRING(m_buildings.size()) + " buildings to walk into, " + TOSTRING(m_units.size()) + " rooms, " + TOSTRING(m_plans.size()) + " plans");
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|Rooms] ") + e.what()); m_buildings.clear(); m_units.clear(); m_grid.clear(); }
}

void Interiors::Clear()
{
    this->ShowFurniture("", Vector3::ZERO, 0.f, 0);
    for (HallDoor& d : m_hall) for (ManualObject*& m : d.mesh) if (m) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(m); m = nullptr; }
    m_hall.clear(); for (auto& l : m_live) this->Sleep(*l);
    m_live.clear();
}

Interiors::Live* Interiors::Find(int building) { for (auto& l : m_live) if (l->building == building) return l.get(); return nullptr; }

bool Interiors::Inside(Building const&, Unit const& u, Vector3 const& p, float m) const
{
    for (auto const& r : m_plans[u.plan].rooms) if (p.x > u.x + r[0] * .01f - m && p.x < u.x + r[1] * .01f + m && p.z > u.z + r[2] * .01f - m && p.z < u.z + r[3] * .01f + m && p.y > u.y + r[5] * .01f - .6f && p.y < u.y + (r[5] + r[4]) * .01f + .4f) return true;
    return false;
}

// ---------------------------------------------------------------- walls to bump into

int Interiors::SolidAt(Vector2 const& at)
{
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); auto key = [](int x, int z) { return (int64)x * 1000003LL + z; };
    if (m_solids.empty())
    {
        auto const& all = c->getCollisionBoxes();
        for (int i = 0; i < (int)all.size(); i++) { collision_box_t const& b = all[i]; if (b.virt || b.hi.y - b.lo.y < 2.f) continue; const Vector3 m = b.center + (b.refined ? b.rot * b.selfcenter : b.selfcenter); m_solids[key((int)std::floor(m.x * 2.f), (int)std::floor(m.z * 2.f))] = i; }
    }
    const int x = (int)std::floor(at.x * 2.f), z = (int)std::floor(at.y * 2.f);
    for (int r = 0; r < 2; r++) for (int i = -r; i <= r; i++) for (int j = -r; j <= r; j++) { auto f = m_solids.find(key(x + i, z + j)); if (f != m_solids.end()) return f->second; }
    return -1;
}

int Interiors::AddBox(Building const& b, float x0, float x1, float y0, float y1, float z0, float z1)
{
    const Vector3 m((x0 + x1) * .5f, (y0 + y1) * .5f, (z0 + z1) * .5f), h((x1 - x0) * .5f, (y1 - y0) * .5f, (z1 - z0) * .5f); static const Vector3 none = Vector3::ZERO;
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions();
    return c->addCollisionBox(false, false, this->World(b, m.x, m.y, m.z), Vector3(0.f, Radian(this->YawOf(b)).valueDegrees(), 0.f), -h, h, none, "", "", "", false, none);
}

void Interiors::Open(Live& l, bool on)
{
    if (l.open == on) return; l.open = on; Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); Building const& b = m_buildings[l.building];
    for (int i : l.solids) c->setCollisionBoxEnabled(i, !on);
    std::vector<int>& w = m_walls[l.building];
    if (on && w.empty())
    {
        auto add = [&](Box16 const& q, float x, float y, float z) { w.push_back(this->AddBox(b, x + q[0] * .01f, x + q[1] * .01f, y + q[2] * .01f, y + q[3] * .01f, z + q[4] * .01f, z + q[5] * .01f)); };
        for (Box16 const& q : b.rest) add(q, 0.f, 0.f, 0.f);
        for (Box16 const& q : l.step_boxes) add(q, 0.f, 0.f, 0.f);
        if (l.building == m_up) for (int k = 0; k < b.count; k++) for (Opening const& o : m_plans[m_units[b.first + k].plan].open) if (o.kind == WINDOW)
        {
            Unit const& u = m_units[b.first + k]; const float a = (o.c - o.w * .5f) * .01f, e = (o.c + o.w * .5f) * .01f, p0 = std::min(o.plane, o.inner) * .01f, p1 = std::max(o.plane, o.inner) * .01f;
            if (o.side < 2) w.push_back(this->AddBox(b, u.x + a, u.x + e, u.y, u.y + o.y1 * .01f, u.z + p0, u.z + p1)); else w.push_back(this->AddBox(b, u.x + p0, u.x + p1, u.y, u.y + o.y1 * .01f, u.z + a, u.z + e));
        }      // nobody falls out of a window up there
        for (int k = 0; k < b.count; k++)
        {
            Unit const& u = m_units[b.first + k]; Plan const& p = m_plans[u.plan];
            for (Box16 const& q : p.box) add(q, u.x, u.y, u.z);
            std::vector<int>& mv = m_prop_boxes[this->PropKey(b.first + k)]; mv.clear(); for (Prop const& r : p.props) for (Box16 const& h : m_pieces[r.piece].hit) { const Vector2 a = Turned(r.turn, h[0] * .001f, h[4] * .001f), e = Turned(r.turn, h[1] * .001f, h[5] * .001f); const float x = u.x + r.x * .01f, z = u.z + r.z * .01f; w.push_back(this->AddBox(b, x + std::min(a.x, e.x), x + std::max(a.x, e.x), u.y + r.y * .01f + h[2] * .001f, u.y + r.y * .01f + h[3] * .001f, z + std::min(a.y, e.y), z + std::max(a.y, e.y))); if (m_pieces[r.piece].moves) mv.push_back(w.back()); }
        }
        for (Door& d : l.doors)
        {
            Unit const& u = m_units[d.unit]; const float c0 = (d.o.c - d.o.w * .5f) * .01f, c1 = (d.o.c + d.o.w * .5f) * .01f, p0 = std::min(d.o.plane, d.o.inner) * .01f, p1 = std::max(d.o.plane, d.o.inner) * .01f, y0 = u.y + d.o.y0 * .01f, y1 = u.y + d.o.y1 * .01f;
            if (d.o.kind == SHOPFRONT)                                   // the glass beside the door stays shut
            {
                const float w_ = d.o.w * .01f, c_ = d.o.c * .01f, a = d.o.var % 2 ? .752f : .41f, e = d.o.var % 2 ? .932f : .595f, x0 = c_ + w_ * .5f - e * w_, x1 = c_ + w_ * .5f - a * w_;
                w.push_back(this->AddBox(b, u.x + c0, u.x + x0, y0, y1, u.z + p0, u.z + p0 + .10f)); w.push_back(this->AddBox(b, u.x + x1, u.x + c1, y0, y1, u.z + p0, u.z + p0 + .10f)); w.push_back(this->AddBox(b, u.x + x0, u.x + x1, y0, y1, u.z + p0, u.z + p0 + .08f));
            }
            else if (d.o.kind == SLIDE || d.o.kind == SWING) { const float q = d.o.kind == SLIDE ? .25f : 0.f, k = (c1 - c0) * q; if (q > 0.f) { w.push_back(this->AddBox(b, u.x + c0, u.x + c0 + k, y0, y1, u.z + p0, u.z + p0 + .10f)); w.push_back(this->AddBox(b, u.x + c1 - k, u.x + c1, y0, y1, u.z + p0, u.z + p0 + .10f)); } w.push_back(this->AddBox(b, u.x + c0 + k, u.x + c1 - k, y0, y1, u.z + p0, u.z + p0 + .08f)); }
            else if (d.o.side < 2) w.push_back(this->AddBox(b, u.x + c0, u.x + c1, y0, y1, u.z + p0, u.z + p1)); else w.push_back(this->AddBox(b, u.x + p0, u.x + p1, y0, y1, u.z + c0, u.z + c1));
            d.box = w.back();
        }
        // which box belongs to which door has to survive a nap: they are the last ones, see below
    }
    else for (int i : w) c->setCollisionBoxEnabled(i, on);
    l.walls = w; for (Door& d : l.doors) if (d.box >= 0) c->setCollisionBoxEnabled(d.box, on && d.pos < .5f);
    for (int k = 0; k < b.count; k++) if (m_own.count(b.first + k)) { if (on) for (int i : m_prop_boxes[this->PropKey(b.first + k)]) c->setCollisionBoxEnabled(i, false); for (int i : m_own_boxes[b.first + k]) c->setCollisionBoxEnabled(i, on); }
}

/// How high the ground is there, porches and steps of the town included, but nothing that lies above the door sill
float Interiors::Ground(Vector3 const& p, float sill) const
{
    Terrain* t = App::GetGameContext()->GetTerrain().GetRef(); float y = t->getHeightAt(p.x, p.z); const float q = t->GetPavedHeight(p.x, p.z); if (q > y && q < sill + .30f) y = q; return y;
}

/// Where the ground lies lower than the door: a flight of steps, or a ramp for things on wheels
void Interiors::Steps(Live& l, Door const& d)
{
    if (d.o.side != 0 || d.o.y0 > 20) return; Building const& b = m_buildings[l.building]; Unit const& u = m_units[d.unit]; const float sill = u.y + d.o.y0 * .01f, front = u.z + d.o.plane * .01f; bool wheels = d.o.kind == ROLL || d.o.kind == BARN;
    float mid = u.x + d.o.c * .01f, half = d.o.w * .005f + .2f; if (d.o.kind == SHOPFRONT) { const float w_ = d.o.w * .01f, a = d.o.var % 2 ? .752f : .41f, e = d.o.var % 2 ? .932f : .595f; mid += w_ * .5f - (a + e) * .5f * w_; half = (e - a) * w_ * .5f + .3f; } if (d.o.kind == SLIDE) half = std::min(half, 1.7f);
    auto ground = [&](float out)                                         // the stoop some houses have counts too
    {
        float y = this->Ground(this->World(b, mid, 0.f, front - out), b.at.y + sill) - b.at.y; const float x = mid, z = front - out;
        for (Box16 const& q : b.rest) if (q[3] > -90 && q[3] * .01f < sill + .05f && x > q[0] * .01f && x < q[1] * .01f && z > q[4] * .01f - .02f && z < q[5] * .01f && z < front - .02f) y = std::max(y, q[3] * .01f);
        return y;
    };
    if (!l.steps) { l.steps = App::GetGfxScene()->GetSceneManager()->createManualObject("rigit_steps_" + TOSTRING(m_named++)); l.steps->setCastShadows(true); l.root->attachObject(l.steps); l.steps->begin("rigit_pl_floor", RenderOperation::OT_TRIANGLE_LIST); }
    auto quad = [&](Vector3 a, Vector3 e, Vector3 f, Vector3 h) { const Vector3 n = (e - a).crossProduct(f - a).normalisedCopy(); const uint32 k = (uint32)l.steps->getCurrentVertexCount(); for (Vector3 const& v : { a, e, f, h }) { l.steps->position(v); l.steps->normal(n); l.steps->textureCoord(0.f, 0.f); } l.steps->quad(k, k + 1, k + 2, k + 3); };
    auto block = [&](float x0, float x1, float y0, float y1, float z0, float z1) { quad({ x0, y1, z1 }, { x1, y1, z1 }, { x1, y1, z0 }, { x0, y1, z0 }); quad({ x1, y0, z0 }, { x0, y0, z0 }, { x0, y1, z0 }, { x1, y1, z0 }); quad({ x1, y0, z1 }, { x1, y0, z0 }, { x1, y1, z0 }, { x1, y1, z1 }); quad({ x0, y0, z0 }, { x0, y0, z1 }, { x0, y1, z1 }, { x0, y1, z0 }); };
    if (d.o.kind != HOUSE) { const float c = u.x + d.o.c * .01f, w = d.o.w * .005f + .04f; block(c - w, c + w, std::min(ground(.2f), sill) - .3f, sill - .002f, front - .13f, front + .05f); }         // the threshold: the picture of the door may reach lower than the floor
    float at = -1.f; for (float q = .15f; q < 5.f; q += .1f) if (sill - ground(q) > (wheels ? .07f : .30f)) { at = q; break; }
    if (at < 0.f) return; if (at > .2f) at -= .05f; else at = 0.f; if (wheels && sill - ground(at + .3f) > .55f) wheels = false; const float rise = wheels ? .04f : .18f, run = wheels ? .20f : .28f; std::vector<Box16> s; auto cm = [](float v) { return (int16)std::lround(v * 100.f); };
    for (int i = 0; i < (wheels ? 30 : 15); i++)
    {
        const float top = sill - (i + (wheels ? 0 : 1)) * rise, z1 = front - at - i * run, z0 = z1 - run, g = ground(at + (i + .6f) * run); if (top <= g + .02f) break;
        s.push_back({ cm(mid - half), cm(mid + half), cm(std::min(g, top) - .6f), cm(top), cm(z0), cm(z1) });
    }
    if (s.empty()) return;
    for (Box16 const& q : s) block(q[0] * .01f, q[1] * .01f, q[2] * .01f, q[3] * .01f, q[4] * .01f, q[5] * .01f);
    if (std::getenv("RIGIT_ROOMS_LOG")) LOG("[RigIt|Rooms] " + TOSTRING(s.size()) + " steps from " + TOSTRING(at) + " m out, sill " + TOSTRING(sill) + ", ground there " + TOSTRING(ground(at + .1f)) + ", before " + TOSTRING(ground(at - .2f)));
    l.step_boxes.insert(l.step_boxes.end(), s.begin(), s.end());
}

// ---------------------------------------------------------------- what you see

namespace {

/// Faces with the light already in their colours
struct Painter
{
    ManualObject* m; std::vector<Vector3> const* lamps = nullptr; bool lit = true, dark = false; float reach = 9.f; int tex = 0;     // tex: see atlas.py in tools/interiors
    float Light(Vector3 const& p, Vector3 const& n) const
    {
        if (!lit) return dark ? .35f : 1.f; if (dark) return .29f + .06f * n.y + .04f * n.x; float l = .47f + .05f * n.y; if (!lamps) return l + .35f;
        for (Vector3 const& q : *lamps) { const Vector3 d = q - p; const float r2 = d.squaredLength(), r = std::sqrt(r2); l += .62f * std::max(0.f, .25f + .75f * d.dotProduct(n) / std::max(.1f, r)) / (1.f + r2 / reach); }
        return std::min(1.12f, l);
    }
    void Quad(Vector3 const& a, Vector3 const& b, Vector3 const& c, Vector3 const& d, Vector3 const& col, float alpha = 1.f)
    {
        Vector3 n = (b - a).crossProduct(c - a); if (n.squaredLength() < 1e-10f) n = (c - a).crossProduct(d - a); n.normalise(); const uint32 k = (uint32)m->getCurrentVertexCount();
        // where in the picture of all surfaces. Nothing repeats in there: what is bigger than its patch gets the whole patch
        static const float SIZE[16] = { 1.f, 1.2f, .7f, .8f, 1.2f, 1.f, 0.f, 0.f, 1.f, 1.6f, .3f, .3f, 1.2f, .5f, 1.f, 1.f }; const float lu = (b - a).length(), lv = (d - a).length(), size = SIZE[tex]; float su = 1.f, sv = 1.f, ou = 0.f, ov = 0.f;
        if (size > 0.f) { su = std::min(1.f, lu / size); sv = std::min(1.f, lv / size); if (tex == 8) { const float y = std::min(a.y, c.y); ov = std::min(1.f - sv, (std::floor(y * 4.f) - 4.f * std::floor(y)) * .25f); } else { const float h = Hash((int)(a.x * 37.f), (int)(a.y * 41.f), (int)(a.z * 43.f)); ou = h; ov = std::fmod(h * 7.f, 1.f); } }
        const bool along = (tex == 1 || tex == 3 || tex == 7 || tex == 14) && lv > lu; if (along) std::swap(su, sv); if (tex != 8) { ou *= 1.f - su; ov *= 1.f - sv; } int corner = 0;
        for (Vector3 const* v : { &a, &b, &c, &d }) { const float l = this->Light(*v, n); float tu = corner == 1 || corner == 2 ? 1.f : 0.f, tv = corner > 1 ? 1.f : 0.f; corner++; if (along) { std::swap(tu, tv); } m->position(*v); m->colour(std::min(1.f, col.x * l), std::min(1.f, col.y * l), std::min(1.f, col.z * l), alpha); m->textureCoord((tex % 4 + .006f + .988f * (ou + su * tu)) * .25f, (tex / 4 + .994f - .988f * (ov + sv * tv)) * .25f); }
        m->quad(k, k + 1, k + 2, k + 3);
    }
    void Box(float x0, float x1, float y0, float y1, float z0, float z1, Vector3 const& c)
    {
        this->Quad({ x1, y0, z1 }, { x1, y0, z0 }, { x1, y1, z0 }, { x1, y1, z1 }, c); this->Quad({ x0, y0, z0 }, { x0, y0, z1 }, { x0, y1, z1 }, { x0, y1, z0 }, c); this->Quad({ x0, y0, z1 }, { x1, y0, z1 }, { x1, y1, z1 }, { x0, y1, z1 }, c); this->Quad({ x1, y0, z0 }, { x0, y0, z0 }, { x0, y1, z0 }, { x1, y1, z0 }, c); this->Quad({ x0, y1, z1 }, { x1, y1, z1 }, { x1, y1, z0 }, { x0, y1, z0 }, c); this->Quad({ x0, y0, z0 }, { x1, y0, z0 }, { x1, y0, z1 }, { x0, y0, z1 }, c);
    }
};

} // namespace

int Interiors::RoomIn(Plan const& p, float x, float y, float z)
{
    for (size_t i = 0; i < p.rooms.size(); i++) { auto const& r = p.rooms[i]; if (y > r[5] * .01f - .2f && y < (r[5] + r[4]) * .01f + .1f && x >= r[0] * .01f && x <= r[1] * .01f && z >= r[2] * .01f && z <= r[3] * .01f) return (int)i; } return -1;
}
std::vector<std::vector<Vector3>> Interiors::LampsOf(int unit) const
{
    Unit const& u = m_units[unit]; Plan const& p = m_plans[u.plan]; std::vector<std::vector<Vector3>> o(p.rooms.size());
    for (auto const& q : p.lamps) { const int r = RoomIn(p, q[0] * .01f, q[1] * .01f, q[2] * .01f); if (r >= 0) o[r].push_back(Vector3(u.x + q[0] * .01f, u.y + q[1] * .01f - .35f, u.z + q[2] * .01f)); } return o;
}

void Interiors::Model(Live& l, LiveUnit& lu)
{
    const auto t0 = std::chrono::steady_clock::now(); lu.built = true; lu.node = l.root->createChildSceneNode();
    this->ModelRoom(l, lu); this->ModelDoors(l, lu); this->ModelOwn(lu); m_modelled++; m_model_ms += std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
void Interiors::ModelRoom(Live& l, LiveUnit& lu)
{
    (void)l; Unit const& u = m_units[lu.unit]; Plan const& p = m_plans[u.plan]; const Vector3 o(u.x, u.y, u.z); SceneManager* sm = App::GetGfxScene()->GetSceneManager();
    // lamps, room by room: walls stop the light
    const std::vector<std::vector<Vector3>> lamps = this->LampsOf(lu.unit); auto room = [&](float x, float z, float y) { return RoomIn(p, x, y, z); }; const bool own = m_own.count(lu.unit) > 0; const auto cv = m_covers.find(lu.unit); auto const* cover = cv == m_covers.end() ? nullptr : &cv->second; enum { S_TRIM = 33, S_JAMB = 39 };
    lu.room = sm->createManualObject("rigit_room_" + TOSTRING(m_named++)); lu.room->setCastShadows(false); lu.room->setRenderQueueGroup(QUEUE_ROOM); size_t n = 4000; for (Prop const& r : p.props) n += m_pieces[r.piece].q.size() * 4; lu.room->estimateVertexCount(n); lu.room->estimateIndexCount(n * 3 / 2);
    Painter g; g.m = lu.room; g.dark = m_dark.count(lu.unit) > 0; for (auto const& r : p.rooms) g.reach = std::max(g.reach, r[4] * r[4] * .0001f * 1.7f); lu.room->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST);
    static const Vector3 N[6] = { { 1, 0, 0 }, { -1, 0, 0 }, { 0, 1, 0 }, { 0, -1, 0 }, { 0, 0, 1 }, { 0, 0, -1 } };
    int serial = 0;
    for (Rect const& r : p.q)
    {
        serial++; const float pl = r.v[0] * .01f, a0 = r.v[1] * .01f, a1 = r.v[2] * .01f, b0 = r.v[3] * .01f, b1 = r.v[4] * .01f, W = a1 - a0, H = b1 - b0; if (W < .004f || H < .004f) continue; int face = r.surface; if (cover) { const float c0 = (a0 + a1) * .5f, c1 = (b0 + b1) * .5f; const Vector3 q = (r.way < 2 ? Vector3(pl, c1, c0) : r.way < 4 ? Vector3(c0, pl, c1) : Vector3(c0, c1, pl)) + N[r.way] * .05f; const auto f = cover->find(RoomIn(p, q.x, q.y, q.z)); if (f != cover->end()) { if (r.way == 2 && f->second[1] >= 0) face = f->second[1]; else if (r.way != 2 && r.way != 3 && r.surface != S_TRIM && r.surface != S_JAMB && f->second[0] >= 0) face = f->second[0]; } } Surface const& s = m_surfaces[face]; const bool flat = r.way == 2 || r.way == 3;
        const float ma = (a0 + a1) * .5f, mb = (b0 + b1) * .5f; Vector3 mid = r.way < 2 ? Vector3(pl, mb, ma) : flat ? Vector3(ma, pl, mb) : Vector3(ma, mb, pl); const Vector3 in = mid + N[r.way] * .05f; const int k = room(in.x, in.z, in.y); g.lamps = k >= 0 ? &lamps[k] : nullptr;
        // cells: what the pattern asks for, and small enough for the light to look right
        float du = 1.2f, dv = 1.0f; const float area = W * H; bool longwise = W >= H;
        if (s.pattern == 1) { if (flat) { du = longwise ? 2.4f : .20f; dv = longwise ? .20f : 2.4f; if (area > 120.f) (longwise ? dv : du) = .5f; } else { du = area > 60.f ? .6f : .22f; dv = 1.3f; } }
        else if (s.pattern == 2) du = dv = area > 150.f ? 1.f : .5f; else if (s.pattern == 3) du = dv = area > 300.f ? 2.f : .9f; else if (s.pattern == 4) { du = area > 150.f ? 2.f : 1.f; dv = area > 150.f ? .5f : .25f; } else if (s.pattern == 5) { du = .16f; dv = 1.4f; } else if (s.pattern == 6) du = dv = .22f; else if (area > 200.f) { du = 3.f; dv = 2.5f; }
        const int nu = std::max(1, (int)std::ceil(W / du - .02f)), nv = std::max(1, (int)std::ceil(H / dv - .02f));
        for (int i = 0; i < nu; i++) for (int j = 0; j < nv; j++)
        {
            float u0 = a0 + W * i / nu, u1 = a0 + W * (i + 1) / nu, v0 = b0 + H * j / nv, v1 = b0 + H * (j + 1) / nv; Vector3 c = s.a;
            if (s.pattern == 1) c = Math::lerp(s.a, s.b, Hash(i, j, serial)); else if (s.pattern == 2 || s.pattern == 6) c = (i + j) & 1 ? s.b : s.a; else if (s.pattern == 5) c = i & 1 ? s.b : s.a; else if (s.pattern) c = Math::lerp(s.a, s.b, Hash(i, j, serial));
            if (!flat) { const float y = (v0 + v1) * .5f; c *= .93f + .07f * std::min(1.f, y / .8f); }
            Vector3 q[4];
            switch (r.way)                                               // seen from the room, counterclockwise
            {
            case 0: q[0] = { pl, v0, u1 }; q[1] = { pl, v0, u0 }; q[2] = { pl, v1, u0 }; q[3] = { pl, v1, u1 }; break;
            case 1: q[0] = { pl, v0, u0 }; q[1] = { pl, v0, u1 }; q[2] = { pl, v1, u1 }; q[3] = { pl, v1, u0 }; break;
            case 2: q[0] = { u0, pl, v1 }; q[1] = { u1, pl, v1 }; q[2] = { u1, pl, v0 }; q[3] = { u0, pl, v0 }; break;
            case 3: q[0] = { u0, pl, v0 }; q[1] = { u1, pl, v0 }; q[2] = { u1, pl, v1 }; q[3] = { u0, pl, v1 }; break;
            case 4: q[0] = { u0, v0, pl }; q[1] = { u1, v0, pl }; q[2] = { u1, v1, pl }; q[3] = { u0, v1, pl }; break;
            default: q[0] = { u1, v0, pl }; q[1] = { u0, v0, pl }; q[2] = { u0, v1, pl }; q[3] = { u1, v1, pl }; break;
            }
            g.tex = s.tex; g.Quad(o + q[0], o + q[1], o + q[2], o + q[3], c);
        }
    }
    for (Prop const& r : p.props)
    {
        if (own && m_pieces[r.piece].moves) continue; const float x = r.x * .01f, z = r.z * .01f; const int k = room(x + (r.turn == 1 ? .1f : r.turn == 3 ? -.1f : 0.f), z + (r.turn == 0 ? .1f : r.turn == 2 ? -.1f : 0.f), r.y * .01f + .1f); g.lamps = k >= 0 ? &lamps[k] : nullptr;
        for (PieceQuad const& q : m_pieces[r.piece].q)
        {
            Vector3 v[4]; for (int i = 0; i < 4; i++) { const Vector2 t = Turned(r.turn, q.p[i * 3] * .001f, q.p[i * 3 + 2] * .001f); v[i] = o + Vector3(x + t.x, r.y * .01f + q.p[i * 3 + 1] * .001f, z + t.y); }
            Colour const& c = m_colours[q.colour]; g.lit = !c.glow; g.tex = c.tex; g.Quad(v[0], v[1], v[2], v[3], Vector3(c.r, c.g, c.b));
        }
    }
    g.lit = false; g.tex = 0; for (auto const& q : p.lamps) { const float x = o.x + q[0] * .01f, y = o.y + q[1] * .01f + .10f, z = o.z + q[2] * .01f; const Vector3 c(1.f, .97f, .86f); g.Box(x - .55f, x + .55f, y - .06f, y, z - .10f, z + .10f, c); }
    g.lit = true; lu.room->end(); lu.node->attachObject(lu.room);
}

/// Frames, glass and the things that move
void Interiors::ModelDoors(Live& l, LiveUnit& lu)
{
    SceneManager* sm = App::GetGfxScene()->GetSceneManager(); Unit const& u = m_units[lu.unit]; const Vector3 o(u.x, u.y, u.z);
    static const Vector3 PAINT[4] = { { .62f, .16f, .14f }, { .15f, .31f, .22f }, { .15f, .23f, .42f }, { .37f, .25f, .14f } }, WHITE(.90f, .90f, .86f), ALU(.60f, .69f, .74f), WOOD(.46f, .22f, .16f), GREY(.62f, .64f, .65f), KNOB(.85f, .72f, .30f), RED(.60f, .16f, .14f);
    ManualObject* f = sm->createManualObject("rigit_frames_" + TOSTRING(m_named++)); f->setCastShadows(false); f->setRenderQueueGroup(QUEUE_ROOM); f->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter g; g.m = f; std::vector<std::array<Vector3, 4>> panes; bool any = false;
    auto leaf = [&](Door& d, int k, Vector3 const& hinge) { d.leaf[k] = lu.node->createChildSceneNode(hinge); d.mesh[k] = sm->createManualObject("rigit_leaf_" + TOSTRING(m_named++)); d.mesh[k]->setCastShadows(false); d.mesh[k]->setRenderQueueGroup(QUEUE_ROOM); d.mesh[k]->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter p; p.m = d.mesh[k]; return p; };
    auto done = [&](Door& d, int k) { d.mesh[k]->end(); d.leaf[k]->attachObject(d.mesh[k]); };
    auto sheet = [&](Opening const& q) { const float c = o.x + q.c * .01f, w = q.w * .005f, z = o.z + q.plane * .01f - SHEET, a = o.y + q.y0 * .01f, e = o.y + q.y1 * .01f; ManualObject* m = sm->createManualObject("rigit_hole_" + TOSTRING(m_named++)); m->setCastShadows(false); m->setRenderQueueGroup(QUEUE_HOLE); m->begin("rigit_room_hole", RenderOperation::OT_TRIANGLE_LIST); m->position(c + w, a, z); m->position(c - w, a, z); m->position(c - w, e, z); m->position(c + w, e, z); m->quad(0, 1, 2, 3); m->end(); m->setVisible(false); return m; };
    if (lu.has_porch) { lu.hole = sheet(lu.porch); lu.node->attachObject(lu.hole); }
    for (Door& d : l.doors)
    {
        if (d.unit != lu.unit) continue; any = true; const float w = d.o.w * .01f, c = d.o.c * .01f, y0 = d.o.y0 * .01f, y1 = d.o.y1 * .01f, h = y1 - y0, pl = d.o.plane * .01f, x0 = o.x + c - w * .5f, x1 = o.x + c + w * .5f, Y0 = o.y + y0, Y1 = o.y + y1, z = o.z + pl;
        // the sheet that keeps the facade away
        d.hole = sheet(d.o); l.root->attachObject(d.hole);
        if (d.o.kind == SHOPFRONT)
        {
            const Vector3 P = PAINT[d.o.var % 4], D = P * .62f; const bool side = d.o.var % 2; auto X = [&](float t) { return x1 - t * w; }; auto Y = [&](float t) { return Y1 - t * h; }; const float za = z - .05f, zb = z + .05f, da = side ? .752f : .41f, db = side ? .932f : .595f;
            auto fill = [&](float a, float e, float t, float q, Vector3 const& col, float in = 0.f) { g.Box(X(e), X(a), Y(q), Y(t), za + in, zb, col); };
            fill(0.f, 1.f, 0.f, .055f, P);
            struct Win { float a, b; }; std::vector<Win> wins; if (side) wins = { { .03f, .73f } }; else wins = { { .03f, .39f }, { .61f, .97f } };
            float last = 0.f; for (Win const& q : wins) { if (last < .1f) fill(last, q.a, .055f, 1.f, P); fill(q.a, q.b, .80f, 1.f, D, .01f); fill(q.a, q.b, .055f, .075f, WHITE, .02f); fill(q.a, q.b, .785f, .80f, WHITE, .02f); const int n = std::max(1, (int)std::lround((q.b - q.a) * w / 1.7f)); for (int i = 0; i <= n; i++) { const float t = q.a + (q.b - q.a) * i / n; fill(std::max(q.a, t - .006f), std::min(q.b, t + .006f), .075f, .785f, WHITE, .02f); } panes.push_back({ Vector3(X(q.a), Y(.785f), z), Vector3(X(q.b), Y(.785f), z), Vector3(X(q.b), Y(.075f), z), Vector3(X(q.a), Y(.075f), z) }); last = q.b; }
            if (side) { fill(.73f, da, .055f, 1.f, P); fill(db, 1.f, .055f, 1.f, P); } else { fill(.39f, da, .055f, 1.f, P); fill(db, .61f, .055f, 1.f, P); fill(.97f, 1.f, .055f, 1.f, P); }
            const float lx = X(db), lw = X(da) - X(db), lh = Y(.055f) - Y0; Painter q = leaf(d, 0, Vector3(lx, Y0, z)); q.Box(0.f, .09f, 0.f, lh, -.02f, .02f, WHITE); q.Box(lw - .09f, lw, 0.f, lh, -.02f, .02f, WHITE); q.Box(.09f, lw - .09f, 0.f, .22f, -.02f, .02f, WHITE); q.Box(.09f, lw - .09f, lh - .09f, lh, -.02f, .02f, WHITE); q.Box(lw - .16f, lw - .12f, .95f, 1.30f, -.06f, .06f, KNOB); done(d, 0);
        }
        else if (d.o.kind == SLIDE || d.o.kind == SWING)
        {
            const Vector3 C = d.o.kind == SLIDE ? ALU : WHITE; const float za = z - .05f, zb = z + .05f, t = .06f, bar = d.o.kind == SLIDE ? Y0 + h * .765f : Y1 - t; g.Box(x0, x0 + t, Y0, Y1, za, zb, C); g.Box(x1 - t, x1, Y0, Y1, za, zb, C); g.Box(x0 + t, x1 - t, Y1 - t, Y1, za, zb, C); if (d.o.kind == SLIDE) { g.Box(x0 + t, x1 - t, bar, bar + .10f, za, zb, C); panes.push_back({ Vector3(x1, bar + .1f, z), Vector3(x0, bar + .1f, z), Vector3(x0, Y1, z), Vector3(x1, Y1, z) }); }
            const float q0 = d.o.kind == SLIDE ? x0 + w * .25f : x0 + t, q1 = d.o.kind == SLIDE ? x1 - w * .25f : x1 - t, m = (q0 + q1) * .5f, lh = bar - Y0; if (d.o.kind == SLIDE) { g.Box(q0 - .05f, q0, Y0, bar, za, zb, C); g.Box(q1, q1 + .05f, Y0, bar, za, zb, C); panes.push_back({ Vector3(q0, Y0, z), Vector3(x0, Y0, z), Vector3(x0, bar, z), Vector3(q0, bar, z) }); panes.push_back({ Vector3(x1, Y0, z), Vector3(q1, Y0, z), Vector3(q1, bar, z), Vector3(x1, bar, z) }); }
            for (int k = 0; k < 2; k++) { const float lw = m - q0; Painter q = leaf(d, k, Vector3(k == 0 ? q0 : q1, Y0, z + (d.o.kind == SLIDE ? .06f : 0.f))); const float s = k == 0 ? 1.f : -1.f; auto B = [&](float a, float e, float y, float Y, float zz, Vector3 const& col) { q.Box(std::min(a * s, e * s), std::max(a * s, e * s), y, Y, -zz, zz, col); }; B(0.f, .07f, 0.f, lh, .02f, C); B(lw - .07f, lw, 0.f, lh, .02f, C); B(.07f, lw - .07f, 0.f, .12f, .02f, C); B(.07f, lw - .07f, lh - .08f, lh, .02f, C); if (d.o.kind == SWING) B(lw - .13f, lw - .10f, .85f, 1.25f, .05f, GREY); done(d, k); }
        }
        else if (d.o.kind == HOUSE)
        {
            const int n = w > 1.5f ? 2 : 1; const float t = .05f; g.Box(x0 - .02f, x0 + t, Y0, Y1, z - .05f, z + .06f, WHITE); g.Box(x1 - t, x1 + .02f, Y0, Y1, z - .05f, z + .06f, WHITE); g.Box(x0 + t, x1 - t, Y1 - t, Y1 + .02f, z - .05f, z + .06f, WHITE); const float lw = (w - 2 * t) / n, lh = h - t;
            for (int k = 0; k < n; k++) { Painter q = leaf(d, k, Vector3(k == 0 ? x0 + t : x1 - t, Y0, z + .02f)); const float s = k == 0 ? 1.f : -1.f; auto B = [&](float a, float e, float y, float Y, float zz, Vector3 const& col) { q.Box(std::min(a * s, e * s), std::max(a * s, e * s), y, Y, -zz, zz, col); }; B(0.f, lw, .01f, lh, .022f, WOOD); for (float a : { .12f, .56f }) for (float y : { .16f, .52f }) B(lw * a, lw * (a + .32f), lh * y, lh * (y + (y < .3f ? .30f : .22f)), .028f, WOOD * .8f); B(lw * .12f, lw * .88f, lh * .80f, lh * .92f, .028f, Vector3(.36f, .47f, .53f)); B(lw - .12f, lw - .06f, .98f, 1.04f, .07f, KNOB); done(d, k); }
        }
        else if (d.o.kind == ROLL)
        {
            Painter q = leaf(d, 0, Vector3(x0, Y0, z + .10f)); const Vector3 C = d.o.var ? WHITE : GREY; const int n = std::max(3, (int)(h / (d.o.var ? .55f : .32f))); for (int i = 0; i < n; i++) q.Box(.0f, w, h * i / n + .012f, h * (i + 1) / n, -.02f, .02f, C * (i & 1 ? .96f : 1.f)); done(d, 0); g.Box(x0 - .02f, x0 + .06f, Y0, Y1, z - .05f, z + .08f, d.o.var ? WHITE : Vector3(.86f, .70f, .16f)); g.Box(x1 - .06f, x1 + .02f, Y0, Y1, z - .05f, z + .08f, d.o.var ? WHITE : Vector3(.86f, .70f, .16f));
        }
        else if (d.o.kind == BARN) for (int k = 0; k < 2; k++) { const float lw = w * .5f; Painter q = leaf(d, k, Vector3(k == 0 ? x0 : x1, Y0, z)); const float s = k == 0 ? 1.f : -1.f; auto B = [&](float a, float e, float y, float Y, float zz, Vector3 const& col) { q.Box(std::min(a * s, e * s), std::max(a * s, e * s), y, Y, -zz, zz, col); }; B(0.f, lw, .02f, h, .03f, RED); for (float a : { 0.f, lw - .14f }) B(a, a + .14f, .02f, h, .045f, WHITE); for (float y : { .02f, h * .5f, h - .16f }) B(.14f, lw - .14f, y, y + .14f, .045f, WHITE); done(d, k); }
    }
    for (Opening const& q : m_plans[u.plan].open)                       // windows: a cross, seen from inside
    {
        if (q.kind != WINDOW && q.kind != STAINED) continue; const float a0 = (q.c - q.w * .5f) * .01f, a1 = (q.c + q.w * .5f) * .01f, y0 = o.y + q.y0 * .01f, y1 = o.y + q.y1 * .01f, p0 = std::min(q.plane, q.inner) * .01f, p1 = std::max(q.plane, q.inner) * .01f; any = true;
        auto B = [&](float a, float e, float y, float Y, float s, float t, Vector3 const& col) { if (q.side < 2) g.Box(o.x + a, o.x + e, y, Y, o.z + s, o.z + t, col); else g.Box(o.x + s, o.x + t, y, Y, o.z + a, o.z + e, col); };
        if (q.kind == WINDOW) { const float m = (p0 + p1) * .5f, c = (a0 + a1) * .5f, y = (y0 + y1) * .5f; B(a0, a1, y0, y0 + .05f, p0 + .02f, p1 + (q.side == 0 || q.side == 2 ? .05f : 0.f), WHITE); B(a0, a0 + .05f, y0, y1, m - .03f, m + .03f, WHITE); B(a1 - .05f, a1, y0, y1, m - .03f, m + .03f, WHITE); B(a0, a1, y1 - .05f, y1, m - .03f, m + .03f, WHITE); B(c - .02f, c + .02f, y0, y1, m - .02f, m + .02f, WHITE); B(a0, a1, y - .02f, y + .02f, m - .02f, m + .02f, WHITE); }
        else { static const Vector3 G[5] = { { .85f, .25f, .20f }, { .95f, .75f, .25f }, { .30f, .62f, .40f }, { .32f, .45f, .85f }, { .55f, .62f, .95f } }; const float m = (p0 + p1) * .5f; g.lit = false; const int nx = 4, ny = 9; for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) { const Vector3 col = j > 5 ? G[3 + ((i + j) & 1)] : G[(i * 2 + j * 3 + q.var) % 5]; B(a0 + (a1 - a0) * i / nx + .012f, a0 + (a1 - a0) * (i + 1) / nx - .012f, y0 + (y1 - y0) * j / ny + .012f, y0 + (y1 - y0) * (j + 1) / ny - .012f, m - .01f, m + .01f, col); } g.lit = true; B(a0, a1, y0, y1, m - .005f, m + .005f, Vector3(.12f, .12f, .13f)); }
    }
    if (any) { f->end(); lu.node->attachObject(f); } else { sm->destroyManualObject(f); }
    if (!panes.empty())
    {
        lu.glass = sm->createManualObject("rigit_glass_" + TOSTRING(m_named++)); lu.glass->setCastShadows(false); lu.glass->begin("rigit_room_glass", RenderOperation::OT_TRIANGLE_LIST);
        for (auto const& q : panes) { const uint32 k = (uint32)lu.glass->getCurrentVertexCount(); for (int i = 0; i < 4; i++) { lu.glass->position(q[i]); lu.glass->colour(.70f, .82f, .90f, i < 2 ? .06f : .22f); } lu.glass->quad(k, k + 1, k + 2, k + 3); }
        lu.glass->end(); lu.node->attachObject(lu.glass);
    }
}

void Interiors::MoveDoor(Live&, Door& d)
{
    if (!d.leaf[0]) return; const float s = d.pos * d.pos * (3.f - 2.f * d.pos), w = d.o.w * .01f, h = (d.o.y1 - d.o.y0) * .01f;
    if (d.o.kind == SHOPFRONT || d.o.kind == HOUSE) { d.leaf[0]->setOrientation(Quaternion(Degree(-100.f * s), Vector3::UNIT_Y)); if (d.leaf[1]) d.leaf[1]->setOrientation(Quaternion(Degree(100.f * s), Vector3::UNIT_Y)); }
    else if (d.o.kind == SWING || d.o.kind == BARN) { const float a = d.o.kind == BARN ? 110.f : -95.f; d.leaf[0]->setOrientation(Quaternion(Degree(a * s), Vector3::UNIT_Y)); d.leaf[1]->setOrientation(Quaternion(Degree(-a * s), Vector3::UNIT_Y)); }
    else if (d.o.kind == SLIDE) for (int k = 0; k < 2; k++) { Vector3 p = d.leaf[k]->getPosition(); const float base = (k == 0 ? -1.f : 1.f) * w * .25f; Unit const& u = m_units[d.unit]; p.x = u.x + d.o.c * .01f + base * (1.f + .93f * s); d.leaf[k]->setPosition(p); }
    else if (d.o.kind == ROLL) { Vector3 p = d.leaf[0]->getPosition(); p.y = m_units[d.unit].y + d.o.y0 * .01f + h * .97f * s; d.leaf[0]->setPosition(p); }
}

// ---------------------------------------------------------------- coming and going

void Interiors::Wake(int k)
{
    Building const& b = m_buildings[k]; std::unique_ptr<Live> l(new Live()); l->building = k; l->root = App::GetGfxScene()->GetSceneManager()->getRootSceneNode()->createChildSceneNode(b.at, Quaternion(Radian(this->YawOf(b)), Vector3::UNIT_Y));
    for (Vector2 const& s : b.solids) { const int i = this->SolidAt(s); if (i >= 0) l->solids.push_back(i); }
    for (int i = 0; i < b.count; i++)
    {
        LiveUnit u; u.unit = b.first + i; l->units.push_back(u); Unit const& q = m_units[u.unit];
        for (Opening const& o : m_plans[q.plan].open)
        {
            if (o.kind == WINDOW || o.kind == STAINED) continue; if (o.kind == PORCH) { l->units.back().porch = o; l->units.back().has_porch = true; continue; } Door d; d.unit = u.unit; d.o = o; d.by_hand = ByHand(o.kind); float x = q.x + o.c * .01f; if (o.kind == SHOPFRONT) { const float w = o.w * .01f, m = o.var % 2 ? .842f : .5025f; x += w * .5f - m * w; }
            d.at = this->World(b, x, q.y + o.y0 * .01f, q.z + o.plane * .01f); d.out = Vector3(b.ex.y, 0.f, -b.ex.x); l->doors.push_back(d); this->Steps(*l, d);
        }
    }
    if (l->steps) l->steps->end();
    auto w = m_walls.find(k); if (w != m_walls.end() && !w->second.empty()) { std::vector<int> const& v = w->second; size_t at = v.size(); for (size_t i = l->doors.size(); i-- > 0;) { l->doors[i].box = (int)v[at - 1]; const int kind = l->doors[i].o.kind; at -= kind == SHOPFRONT || kind == SLIDE ? 3 : 1; } }
    m_live.push_back(std::move(l));
}

void Interiors::Sleep(Live& l)
{
    if (App::GetGameContext()->GetTerrain() && App::GetGameContext()->GetTerrain()->GetCollisions()) this->Open(l, false);
    SceneManager* sm = App::GetGfxScene()->GetSceneManager();
    for (Door& d : l.doors) { if (d.hole) sm->destroyManualObject(d.hole); for (int k = 0; k < 2; k++) if (d.mesh[k]) sm->destroyManualObject(d.mesh[k]); }
    for (LiveUnit& u : l.units) if (u.node) { SceneNode::ObjectMap copy = u.node->getAttachedObjects(); std::vector<ManualObject*> all; for (auto& q : copy) if (ManualObject* m = dynamic_cast<ManualObject*>(q)) all.push_back(m); for (ManualObject* m : all) sm->destroyManualObject(m); }
    if (l.steps) sm->destroyManualObject(l.steps);
    if (l.root) { l.root->removeAndDestroyAllChildren(); sm->destroySceneNode(l.root); l.root = nullptr; }
}

void Interiors::Update(float dt)
{
    if (m_buildings.empty() || dt <= 0.f) return; const auto t0 = std::chrono::steady_clock::now();
    Character* person = App::GetGameContext()->GetPlayerCharacter(); ActorPtr mine = App::GetGameContext()->GetPlayerActor(); if (!person && !mine) return;
    const Vector3 me = mine ? mine->getPosition() : person->getPosition(), feet = me + Vector3(0.f, .3f, 0.f); Camera* cam = App::GetCameraManager()->GetCamera(); const Vector3 eye = cam->getDerivedPosition();
    auto nearest = [&](Building const& b, Vector3 const& p) { float best = 1e9f; for (int i = 0; i < b.count; i++) { Unit const& u = m_units[b.first + i]; best = std::min(best, this->World(b, u.x, u.y, u.z).squaredDistance(p)); } return std::sqrt(best); };
    m_near_t -= dt;
    if (m_near_t <= 0.f)
    {
        m_near_t = .3f; std::vector<std::pair<float, int>> come;
        for (auto& l : m_live) l->d = std::min(nearest(m_buildings[l->building], me), nearest(m_buildings[l->building], eye));
        for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) { auto c = m_grid.find(CellOf(me.x + x * CELL, me.z + z * CELL)); if (c == m_grid.end()) continue; for (uint32 k : c->second) if (!this->Find(k)) { const float d = nearest(m_buildings[k], me); if (d < WAKE && std::abs(m_buildings[k].at.y - me.y) < 25.f) come.push_back({ d, (int)k }); } }
        std::sort(come.begin(), come.end()); for (size_t i = 0; i < come.size() && i < 4; i++) { this->Wake(come[i].second); m_live.back()->d = come[i].first; }
        std::vector<LooseItemPtr>& items = App::GetGameContext()->GetActorManager()->GetLooseItems().GetItems();
        std::unordered_map<LooseItem*, bool> home;                       // things inside are drawn with the room, or a window would not show them
        for (size_t i = 0; i < m_live.size();)
        {
            Live& l = *m_live[i]; Building const& b = m_buildings[l.building]; const Vector3 p = this->Local(b, feet); bool in = false; for (LiveUnit& u : l.units) if (this->Inside(b, m_units[u.unit], p, .3f)) in = true;
            if (l.d > SLEEP && !in && l.building != m_hollow && l.building != m_up) { this->Sleep(l); m_live.erase(m_live.begin() + i); continue; }
            float door = 1e9f; for (Door const& d : l.doors) door = std::min(door, d.at.distance(me)); bool left = false;
            const bool lot = m_homes.count(l.building) > 0; if (l.open && !lot) for (LooseItemPtr& q : items) if (!q->isRemoved() && q->getPosition().squaredDistance(b.at) < 60.f * 60.f) { const Vector3 v = this->Local(b, q->getPosition()); for (LiveUnit& u : l.units) { const bool here = this->Inside(b, m_units[u.unit], v, 0.f); if (here) left = true; home[q.GetRef()] |= here; } }
            if (l.building == m_hollow) {} else if (in || lot || door < OPEN_AT || l.building == m_up) this->Open(l, true); else if (door > SHUT_AT && !left) this->Open(l, false);
            i++;
        }
        for (auto& q : home) q.first->SetIndoors(q.second);
    }
    // doors that mind themselves, and those that don't
    Collisions* col = App::GetGameContext()->GetTerrain()->GetCollisions();
    for (auto& l : m_live) for (Door& d : l->doors)
    {
        const float far_ = d.at.distance(me);
        if (!d.by_hand) d.open = !mine && far_ < (d.open ? 2.7f : 1.9f) * (d.o.kind == SLIDE ? 1.35f : 1.f); else if (d.open && far_ > 45.f) d.open = false;
        const float to = d.open ? 1.f : 0.f; if (d.pos == to) continue; const float v = d.o.kind == ROLL ? .45f : d.o.kind == BARN ? .7f : 2.4f; d.pos = d.pos < to ? std::min(to, d.pos + v * dt) : std::max(to, d.pos - v * dt); this->MoveDoor(*l, d); if (d.box >= 0 && l->open) col->setCollisionBoxEnabled(d.box, d.pos < .5f);
    }
    for (HallDoor& d : m_hall)
    {
        const float to = d.open ? 1.f : 0.f; if (d.pos == to || !d.leaf[0]) continue; const float v = (d.slides ? 1.1f : 2.2f) * dt; d.pos = d.pos < to ? std::min(to, d.pos + v) : std::max(to, d.pos - v); const float t = d.pos * d.pos * (3.f - 2.f * d.pos);
        if (d.slides) for (int k = 0; k < 2; k++) { const float s = (k == 0 ? -1.f : 1.f) * .5f * t; d.leaf[k]->setPosition(d.x + d.dz * s + d.dx * .07f, 0.f, d.z - d.dx * s + d.dz * .07f); }
        else d.leaf[0]->setOrientation(Quaternion(Radian(std::atan2(d.dx, d.dz)) - Degree(98.f * t), Vector3::UNIT_Y));
        if (d.box >= 0) col->setCollisionBoxEnabled(d.box, d.pos < .5f);
    }
    // who can see what
    m_look_t -= dt; const bool look = m_look_t <= 0.f; if (look) m_look_t = .12f; int modelled = 0;
    for (auto& l : m_live)
    {
        Building const& b = m_buildings[l->building]; const Vector3 pe = this->Local(b, eye), pm = this->Local(b, feet);
        for (LiveUnit& u : l->units)
        {
            Unit const& q = m_units[u.unit]; const bool eye_in = this->Inside(b, q, pe, .12f), in = eye_in || this->Inside(b, q, pm, .1f); bool see = in || l->building == m_up || (l->d < 42.f && m_homes.count(l->building) > 0);
            for (Door& d : l->doors)
            {
                if (d.unit != u.unit) continue; const bool through = !d.by_hand || d.pos > .02f;
                if (look)
                {
                    d.sees = false; const Vector3 mid = d.at + Vector3(0.f, (d.o.y1 - d.o.y0) * .005f, 0.f), c = this->World(b, q.x + d.o.c * .01f, q.y + (d.o.y0 + d.o.y1) * .005f, q.z + d.o.plane * .01f), to = eye - c; const float half = d.o.w * .005f, dist = to.length();
                    if (through && dist < SEE_IN && to.dotProduct(d.out) > -.05f)
                    {
                        const Vector3 side(b.ex.x, 0.f, b.ex.y), up(0.f, (d.o.y1 - d.o.y0) * .005f, 0.f); AxisAlignedBox a; for (int i = -1; i <= 1; i += 2) for (int j = -1; j <= 1; j += 2) a.merge(c + side * half * (float)i + up * (float)j);
                        if (cam->isVisible(a) || dist < 2.5f) for (float t : { 0.f, .8f, -.8f }) if (dist < 6.f || col->nearestTri(eye, c + side * half * t + d.out * .25f) > .98f) { d.sees = true; break; }
                    }
                    (void)mid;
                }
                if (through && d.sees) see = true;
            }
            if (see && !u.built) { if (modelled > 0 && !in) see = false; else { this->Model(*l, u); modelled++; for (Door& d : l->doors) if (d.unit == u.unit) this->MoveDoor(*l, d); } }
            if (u.built) { if (see != u.shown) { u.shown = see; u.node->setVisible(see); } for (Door& d : l->doors) if (d.unit == u.unit && d.hole) d.hole->setVisible(see && !eye_in && (!d.by_hand || d.pos > .02f)); if (u.hole) u.hole->setVisible(see && eye_in); }
        }
    }
    m_took = m_took * .97f + .03f * std::chrono::duration<float, std::micro>(std::chrono::steady_clock::now() - t0).count();
    if (std::getenv("RIGIT_ROOMS_LOG")) { static float t = 0.f; t -= dt; if (t <= 0.f) { t = 2.f; int shown = 0, open = 0; for (auto& l : m_live) { if (l->open) open++; for (LiveUnit& u : l->units) if (u.shown) shown++; } LOG("[RigIt|Rooms] live " + TOSTRING(m_live.size()) + ", open " + TOSTRING(open) + ", shown " + TOSTRING(shown) + ", modelled " + TOSTRING(m_modelled) + " in " + TOSTRING(m_model_ms / std::max(1, m_modelled)) + " ms each, took " + TOSTRING(m_took) + " us"); } }
}

// ---------------------------------------------------------------- for the scripts

Interiors::Door const* Interiors::FindDoor(int k) const { Live const* l = k < 0 ? nullptr : this->Find(k / 64); return l && k % 64 < (int)l->doors.size() ? &l->doors[k % 64] : nullptr; }
int Interiors::NearDoor(Vector3 const& at, Vector3 const& look) const
{
    float best = 1.f; int got = -1;
    for (auto& l : m_live) for (size_t i = 0; i < l->doors.size() && i < 64; i++)
    {
        Door const& d = l->doors[i]; if (!d.by_hand) continue; const float half = d.o.w * .005f, reach = d.o.kind == HOUSE ? 1.7f : 2.4f; Vector3 to = d.at - at; if (std::abs(to.y) > 1.8f) continue; to.y = 0.f; const Vector3 side(-d.out.z, 0.f, d.out.x); const float along = to.dotProduct(side), off = std::max(0.f, std::abs(along) - half), dist = std::hypot(off, to.dotProduct(d.out));
        if (dist > reach) continue; const Vector3 aim = to - side * Math::Clamp(along, -half, half); if (dist > .5f && aim.dotProduct(look) < .35f * aim.length()) continue; if (dist / reach < best) { best = dist / reach; got = l->building * 64 + (int)i; }
    }
    return got;
}
int Interiors::SeenDoor(Vector3 const& person, Vector3 const& eye, Vector3 const& dir) const
{
    float best = 9.f; int got = -1;
    for (auto& l : m_live) for (size_t i = 0; i < l->doors.size() && i < 64; i++)
    {
        Door const& d = l->doors[i]; if (!d.by_hand) continue; const float half = d.o.w * .005f, high = (d.o.y1 - d.o.y0) * .01f, reach = d.o.kind == HOUSE ? 1.9f : 2.6f; const Vector3 side(-d.out.z, 0.f, d.out.x); auto flat = [&](Vector3 const& v) { return Vector3(v.dotProduct(side), v.y, v.dotProduct(d.out)); };
        const Vector3 p = flat(person - d.at), dl = flat(dir); if (std::abs(p.y) > 1.8f || std::hypot(std::max(0.f, std::abs(p.x) - half), p.z) > reach) continue; const Ray ray(flat(eye - d.at), dl); float t = 99.f;
        auto hit = [&](Ray const& r, AxisAlignedBox const& b) { const auto h = Math::intersects(r, b); if (h.first) t = std::min(t, h.second); };
        if (!d.open) hit(ray, AxisAlignedBox(-half, 0.f, -.20f, half, high, .20f));
        else
        {
            for (float s : { -1.f, 1.f }) hit(ray, AxisAlignedBox(s * half - .14f, 0.f, -.20f, s * half + .14f, high, .20f));      // the frame
            for (int k = 0; k < 2; k++) if (d.leaf[k] && d.mesh[k]) { const Quaternion q = d.leaf[k]->_getDerivedOrientation().Inverse(); AxisAlignedBox b = d.mesh[k]->getBoundingBox(); if (b.isFinite()) hit(Ray(q * (eye - d.leaf[k]->_getDerivedPosition()), q * dir), AxisAlignedBox(b.getMinimum() - .05f, b.getMaximum() + .05f)); }
        }
        if (t < best) { best = t; got = l->building * 64 + (int)i; }
    }
    return got;
}
/// How far along the ray a piece is (in its own frame), or -1. Stairs are looked at step by step, and nothing counts that the camera itself is in
float Interiors::HitPiece(Piece const& p, Ray const& ray) const
{
    if (!p.size.isFinite()) return -1.f; const auto h = Math::intersects(ray, AxisAlignedBox(p.size.getMinimum() - .02f, p.size.getMaximum() + .02f)); if (!h.first) return -1.f; if (p.name.compare(0, 6, "flight") != 0) return h.second > .001f ? h.second : -1.f;
    float best = -1.f; for (Box16 const& b : p.hit) { const auto q = Math::intersects(ray, AxisAlignedBox(b[0] * .001f, b[2] * .001f, b[4] * .001f, b[1] * .001f, b[3] * .001f, b[5] * .001f)); if (q.first && q.second > .001f && (best < 0.f || q.second < best)) best = q.second; } return best;
}
/// The door of the closet under the stairs is the only part of them that does something
static bool OnStairs(std::string const& name, Vector3 const& q) { return name.compare(0, 6, "flight") == 0 && (name != "flight" || std::abs(q.x) < .42f || q.y > 1.6f || q.z > 1.0f); }

std::string Interiors::SeenThing(int room, Vector3 const& person, Vector3 const& eye, Vector3 const& dir, float reach) const
{
    if (room < 0 || room >= (int)m_units.size()) return ""; Unit const& u = m_units[room]; Building const& b = m_buildings[m_unit_building[room]]; Plan const& pl = m_plans[u.plan]; const Vector3 o(u.x, u.y, u.z), e = this->Local(b, eye) - o, d = this->Local(b, eye + dir) - o - e; const Ray ray(e, d); float best = 9.f; std::string got;
    for (Prop const& r : pl.props)
    {
        Piece const& p = m_pieces[r.piece]; if ((p.moves && m_own.count(room)) || !p.size.isFinite() || p.name.compare(0, 3, "rug") == 0) continue; const Vector3 lo = p.size.getMinimum(), hi = p.size.getMaximum(); const Vector2 a = Turned(r.turn, lo.x, lo.z), c = Turned(r.turn, hi.x, hi.z);
        const AxisAlignedBox box(r.x * .01f + std::min(a.x, c.x) - .03f, r.y * .01f + lo.y - .03f, r.z * .01f + std::min(a.y, c.y) - .03f, r.x * .01f + std::max(a.x, c.x) + .03f, r.y * .01f + hi.y + .03f, r.z * .01f + std::max(a.y, c.y) + .03f);
        auto h = Math::intersects(ray, box); if (!h.first || h.second < .001f) continue; if (p.name.compare(0, 6, "flight") == 0) { const float yaw = r.turn * Math::HALF_PI; const Vector3 at(r.x * .01f, r.y * .01f, r.z * .01f); const Ray in(Spun(-yaw, e - at), Spun(-yaw, d)); h.second = this->HitPiece(p, in); if (h.second < 0.f || h.second >= best) continue; if (OnStairs(p.name, in.getPoint(h.second))) { best = h.second; got = ""; continue; } } if (h.second >= best) continue; Vector3 to = ray.getPoint(h.second) - (this->Local(b, person) - o); to.y = 0.f; if (to.length() > reach) { if (h.second > 0.f) { best = h.second; got = ""; } continue; } best = h.second; got = p.name;
    }
    for (Box16 const& w : pl.box) { const auto h = Math::intersects(ray, AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .10f) return ""; }      // a wall in between
    return got;
}
bool Interiors::IsDoorOpen(int k) const { Door const* d = this->FindDoor(k); return d && d->open; }
void Interiors::SetDoor(int k, bool open) { if (Door* d = const_cast<Door*>(this->FindDoor(k))) d->open = open; }
Vector3 Interiors::DoorAt(int k) const { Door const* d = this->FindDoor(k); return d ? d->at : Vector3::ZERO; }
int Interiors::DoorKindOf(int k) const { Door const* d = this->FindDoor(k); return d ? d->o.kind : 0; }
int Interiors::RoomOf(int k) const { Door const* d = this->FindDoor(k); return d ? d->unit : -1; }
int Interiors::RoomAt(Vector3 const& at) const { for (auto& l : m_live) { if (m_homes.count(l->building)) continue; Building const& b = m_buildings[l->building]; const Vector3 p = this->Local(b, at); for (LiveUnit const& u : l->units) if (this->Inside(b, m_units[u.unit], p, .05f)) return u.unit; } return -1; }
std::string Interiors::KindOf(int r) const { return r < 0 || r >= (int)m_units.size() ? "" : m_kinds[m_plans[m_units[r].plan].kind]; }
std::string Interiors::NameOf(int r) const { return r < 0 || r >= (int)m_units.size() ? "" : m_names[m_units[r].name]; }
Vector3 Interiors::PointOf(int r, std::string const& what) const
{
    if (r < 0 || r >= (int)m_units.size()) return Vector3::ZERO; Unit const& u = m_units[r];
    for (Point const& p : m_plans[u.plan].pts) if (what == WHAT[p.what]) return this->World(m_buildings[m_unit_building[r]], u.x + p.x * .01f, u.y + p.y * .01f, u.z + p.z * .01f);
    return Vector3::ZERO;
}
Vector3 Interiors::PointLook(int r, std::string const& what) const
{
    if (r < 0 || r >= (int)m_units.size()) return Vector3::UNIT_X; Unit const& u = m_units[r]; Building const& b = m_buildings[m_unit_building[r]];
    for (Point const& p : m_plans[u.plan].pts) if (what == WHAT[p.what]) { const Vector2 t = Turned(p.turn, 0.f, 1.f); return Vector3(t.x * b.ex.x - t.y * b.ex.y, 0.f, t.x * b.ex.y + t.y * b.ex.x); }
    return Vector3::UNIT_X;
}
int Interiors::NearRoom(Vector3 const& at, float within, std::string const& what) const
{
    int got = -1; float best = within; for (auto& l : m_live) for (LiveUnit const& u : l->units) { const Vector3 p = this->PointOf(u.unit, what); if (p == Vector3::ZERO) continue; const float d = p.distance(at); if (d < best) { best = d; got = u.unit; } } return got;
}

// ---------------------------------------------------------------- for the people of the town

void Interiors::Entrances(Vector3 const& at, float within, std::vector<Entrance>& out) const
{
    const int R = (int)std::ceil(within / CELL); for (int i = -R; i <= R; i++) for (int j = -R; j <= R; j++)
    {
        auto c = m_grid.find(CellOf(at.x + i * CELL, at.z + j * CELL)); if (c == m_grid.end()) continue;
        for (uint32 k : c->second)
        {
            Building const& b = m_buildings[k]; for (int n = 0; n < b.count; n++)
            {
                Unit const& u = m_units[b.first + n]; for (Opening const& o : m_plans[u.plan].open)
                {
                    if (o.kind == WINDOW || o.kind == STAINED || o.kind == PORCH || o.side != 0) continue; const float w = o.w * .01f, x = u.x + o.c * .01f, z = u.z + o.plane * .01f, y = u.y + o.y0 * .01f, m = o.kind == SHOPFRONT ? w * .5f - (o.var % 2 ? .842f : .5025f) * w : 0.f;
                    Entrance e; e.mid = this->World(b, x, y, z); const float dx = e.mid.x - at.x, dz = e.mid.z - at.z; if (dx * dx + dz * dz > within * within) continue; e.at = this->World(b, x + m, y, z); e.out = Vector3(b.ex.y, 0.f, -b.ex.x); e.half = w * .5f; e.kind = o.kind; e.unit = (int)b.first + n; e.tavern = m_names[u.name] == "TAVERN"; out.push_back(e);
                }
            }
        }
    }
}

void Interiors::GuestSeats(std::vector<GuestSeat>& out) const
{
    static const char* const OPEN_TO_ALL[] = { "TAVERN", "DINER", "CAFE", "PIZZA", "BAKERY", "DONUTS" };
    for (auto& l : m_live) if (!m_homes.count(l->building) && l->building != m_up) for (LiveUnit const& lu : l->units)
    {
        Unit const& u = m_units[lu.unit]; if (m_own.count(lu.unit)) continue; std::string const& name = m_names[u.name]; bool yes = m_kinds[m_plans[u.plan].kind] == "diner"; for (const char* k : OPEN_TO_ALL) yes = yes || name == k; if (!yes) continue;
        for (Prop const& r : m_plans[u.plan].props) for (Seat const& s : m_pieces[r.piece].seats)
        {
            const float yaw = r.turn * Math::HALF_PI; const Vector3 at = Vector3(r.x, r.y, r.z) * .01f + Spun(yaw, s.at); const Vector2 t = Turned(s.turn, 0.f, 1.f); GuestSeat g; g.at = this->FromRoom(lu.unit, at); const Vector3 look = this->FromRoom(lu.unit, at + Spun(yaw, Vector3(t.x, 0.f, t.y))) - g.at;
            g.yaw = std::atan2(look.z, look.x); g.unit = lu.unit; g.high = s.at.y > .6f; g.tavern = name == "TAVERN"; out.push_back(g);
        }
    }
}

bool Interiors::IsShown(int room) const { for (auto& l : m_live) for (LiveUnit const& u : l->units) if (u.unit == room) return u.shown; return false; }

// ---------------------------------------------------------------- furniture of the player's own

int Interiors::PieceOf(std::string const& name) const { for (size_t i = 0; i < m_pieces.size(); i++) if (m_pieces[i].name == name) return (int)i; return -1; }
std::string Interiors::PropKey(int unit) const { return m_up >= 0 && (int)m_unit_building[unit] == m_up ? "up " + TOSTRING(unit - (int)m_buildings[m_up].first) + " " + m_up_key : TOSTRING(unit); }
Vector3 Interiors::ToRoom(int r, Vector3 const& w) const { if (r < 0 || r >= (int)m_units.size()) return Vector3::ZERO; Unit const& u = m_units[r]; return this->Local(m_buildings[m_unit_building[r]], w) - Vector3(u.x, u.y, u.z); }
Vector3 Interiors::FromRoom(int r, Vector3 const& p) const { if (r < 0 || r >= (int)m_units.size()) return Vector3::ZERO; Unit const& u = m_units[r]; return this->World(m_buildings[m_unit_building[r]], u.x + p.x, u.y + p.y, u.z + p.z); }
float Interiors::RoomYaw(int r) const { return r < 0 || r >= (int)m_units.size() ? 0.f : Radian(this->YawOf(m_buildings[m_unit_building[r]])).valueDegrees(); }

std::string Interiors::FurnitureOf(int room) const
{
    return room < 0 || room >= (int)m_units.size() ? "" : this->ListOf(m_plans[m_units[room].plan]);
}
std::string Interiors::ListOf(Plan const& p) const
{
    std::string o; char t[96];
    for (Prop const& r : p.props) if (m_pieces[r.piece].moves) { std::snprintf(t, sizeof t, " %.2f %.2f %.2f %d;", r.x * .01f, r.y * .01f, r.z * .01f, r.turn * 90); o += m_pieces[r.piece].name + t; } return o;
}

void Interiors::OwnBoxes(int unit)
{
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); App::GetGameContext()->GetActorManager()->SyncWithSimThread(); std::vector<int>& now = m_own_boxes[unit]; for (int i : now) c->setCollisionBoxEnabled(i, false); now.clear();
    auto own = m_own.find(unit); if (own == m_own.end()) return; const int home = (int)m_unit_building[unit]; Building const& b = m_buildings[home]; Unit const& u = m_units[unit]; Live* l = this->Find(home); const bool on = l && l->open;
    for (Placed const& q : own->second)
    {
        const Vector3 at = this->World(b, u.x + q.at.x, u.y + q.at.y, u.z + q.at.z); const float yaw = this->YawOf(b) + q.yaw; char key[128]; std::snprintf(key, sizeof key, "%d %.2f %.2f %.2f %.1f", q.piece, at.x, at.y, at.z, yaw * 57.3f); auto had = m_box_pool.find(key);
        if (had == m_box_pool.end())
        {
            std::vector<int> v; for (Box16 const& h : m_pieces[q.piece].hit) { const Vector3 lo(h[0] * .001f, h[2] * .001f, h[4] * .001f), hi(h[1] * .001f, h[3] * .001f, h[5] * .001f), half = (hi - lo) * .5f; v.push_back(c->addCollisionBox(false, false, at + Spun(yaw, (lo + hi) * .5f), Vector3(0.f, Radian(yaw).valueDegrees(), 0.f), -half, half, Vector3::ZERO, "", "", "", false, Vector3::ZERO)); }
            had = m_box_pool.insert({ key, v }).first;
        }
        for (int i : had->second) { c->setCollisionBoxEnabled(i, on); now.push_back(i); }
    }
}

void Interiors::ModelOwn(LiveUnit& lu)
{
    SceneManager* sm = App::GetGfxScene()->GetSceneManager(); if (lu.own) { sm->destroyManualObject(lu.own); lu.own = nullptr; } auto own = m_own.find(lu.unit); if (own == m_own.end() || own->second.empty()) return;
    Unit const& u = m_units[lu.unit]; Plan const& p = m_plans[u.plan]; const Vector3 o(u.x, u.y, u.z); const std::vector<std::vector<Vector3>> lamps = this->LampsOf(lu.unit);
    lu.own = sm->createManualObject("rigit_own_" + TOSTRING(m_named++)); lu.own->setCastShadows(false); lu.own->setRenderQueueGroup(QUEUE_ROOM); lu.own->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter g; g.m = lu.own; g.dark = m_dark.count(lu.unit) > 0; for (auto const& r : p.rooms) g.reach = std::max(g.reach, r[4] * r[4] * .0001f * 1.7f);
    for (Placed const& q : own->second)
    {
        const Vector3 in = q.at + Spun(q.yaw, Vector3(0.f, .1f, .1f)); const int k = RoomIn(p, in.x, in.y, in.z); g.lamps = k >= 0 ? &lamps[k] : nullptr;
        for (PieceQuad const& f : m_pieces[q.piece].q) { Vector3 v[4]; for (int i = 0; i < 4; i++) v[i] = o + q.at + Spun(q.yaw, Vector3(f.p[i * 3], f.p[i * 3 + 1], f.p[i * 3 + 2]) * .001f); Colour const& c = m_colours[f.colour]; g.lit = !c.glow; g.tex = c.tex; g.Quad(v[0], v[1], v[2], v[3], Vector3(c.r, c.g, c.b)); }
    }
    lu.own->end(); lu.node->attachObject(lu.own);
}

void Interiors::SetFurniture(int room, std::string const& list)
{
    if (room < 0 || room >= (int)m_units.size()) return; const bool first = m_own.count(room) == 0; std::vector<Placed>& v = m_own[room]; v.clear();
    for (size_t at = 0; at < list.size();) { size_t end = list.find(';', at); if (end == std::string::npos) end = list.size(); char name[64] = ""; float x = 0.f, y = 0.f, z = 0.f, yaw = 0.f; if (std::sscanf(list.substr(at, end - at).c_str(), "%63s %f %f %f %f", name, &x, &y, &z, &yaw) == 5) { const int k = this->PieceOf(name); if (k >= 0) v.push_back({ k, Vector3(x, y, z), Degree(yaw).valueRadians() }); else v.push_back({ -1, Vector3::ZERO, 0.f }); } at = end + 1; }
    v.erase(std::remove_if(v.begin(), v.end(), [](Placed const& q) { return q.piece < 0; }), v.end());
    const int home = (int)m_unit_building[room]; Live* l = this->Find(home); this->OwnBoxes(room); if (!l) return; if (first && l->open) for (int i : m_prop_boxes[this->PropKey(room)]) App::GetGameContext()->GetTerrain()->GetCollisions()->setCollisionBoxEnabled(i, false);
    for (LiveUnit& u : l->units) if (u.unit == room && u.built) { if (first) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(u.room); u.room = nullptr; this->ModelRoom(*l, u); } this->ModelOwn(u); u.node->setVisible(u.shown); for (Door& d : l->doors) if (d.unit == room) this->MoveDoor(*l, d); }
}

void Interiors::FreeFurniture(int room)
{
    if (m_own.count(room) == 0) return; m_own.erase(room); this->OwnBoxes(room); m_own_boxes.erase(room); Live* l = this->Find((int)m_unit_building[room]); if (!l) return; if (l->open) for (int i : m_prop_boxes[this->PropKey(room)]) App::GetGameContext()->GetTerrain()->GetCollisions()->setCollisionBoxEnabled(i, true);
    for (LiveUnit& u : l->units) if (u.unit == room && u.built) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(u.room); u.room = nullptr; this->ModelRoom(*l, u); this->ModelOwn(u); u.node->setVisible(u.shown); }
}

void Interiors::SetRoomLight(int room, bool on)
{
    if (room < 0 || room >= (int)m_units.size() || on == (m_dark.count(room) == 0)) return; if (on) m_dark.erase(room); else m_dark[room] = true; Live* l = this->Find((int)m_unit_building[room]); if (!l) return;
    for (LiveUnit& u : l->units) if (u.unit == room && u.built) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(u.room); u.room = nullptr; this->ModelRoom(*l, u); this->ModelOwn(u); u.node->setVisible(u.shown); }
}

float Interiors::CeilingAt(int room, Vector3 const& w) const { const int k = this->PartAt(room, w); if (k < 0) return 0.f; auto const& r = m_plans[m_units[room].plan].rooms[k]; return w.y - this->ToRoom(room, w).y + (r[5] + r[4]) * .01f; }
int Interiors::PartAt(int room, Vector3 const& w) const { if (room < 0 || room >= (int)m_units.size()) return -1; const Vector3 q = this->ToRoom(room, w); return RoomIn(m_plans[m_units[room].plan], q.x, q.y + .3f, q.z); }
void Interiors::SetCovers(int room, std::string const& list)
{
    if (room < 0 || room >= (int)m_units.size()) return; auto& c = m_covers[room]; c.clear(); auto find = [&](const char* n) { for (size_t i = 0; i < m_surface_names.size(); i++) if (m_surface_names[i] == n) return (int)i; return -1; };
    for (size_t at = 0; at < list.size();) { size_t e = list.find(';', at); if (e == std::string::npos) e = list.size(); int k = -1; char w[40] = "", f[40] = ""; if (std::sscanf(list.substr(at, e - at).c_str(), "%d %39s %39s", &k, w, f) == 3) c[k] = { { find(w), find(f) } }; at = e + 1; }
    if (c.empty()) m_covers.erase(room); Live* l = this->Find((int)m_unit_building[room]); if (!l) return;
    for (LiveUnit& u : l->units) if (u.unit == room && u.built) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(u.room); u.room = nullptr; this->ModelRoom(*l, u); u.node->setVisible(u.shown); for (Door& d : l->doors) if (d.unit == room) this->MoveDoor(*l, d); }
}

int Interiors::SeenFurniture(int room, Vector3 const& person, Vector3 const& eye, Vector3 const& dir, float reach) const
{
    auto own = m_own.find(room); if (own == m_own.end()) return -1; const Vector3 e = this->ToRoom(room, eye), d = this->ToRoom(room, eye + dir) - e, me = this->ToRoom(room, person); float best = 9.f; int got = -1; bool flat = false;
    for (size_t i = 0; i < own->second.size(); i++)
    {
        Placed const& q = own->second[i]; Piece const& p = m_pieces[q.piece]; const Ray ray(Spun(-q.yaw, e - q.at), Spun(-q.yaw, d)); const auto h = Math::intersects(ray, AxisAlignedBox(p.size.getMinimum() - .02f, p.size.getMaximum() + .02f)); if (!h.first || h.second < .001f) continue;
        const bool rug = p.size.getMaximum().y < .05f; if (rug ? got >= 0 && !flat : !flat && h.second >= best) continue; Vector3 to = e + d * h.second - me; to.y = 0.f; if (to.length() > reach) continue; if (rug && got >= 0 && h.second >= best) continue; best = h.second; got = (int)i; flat = rug;      // a rug only when nothing stands in between
    }
    for (Box16 const& w : m_plans[m_units[room].plan].box) { const auto h = Math::intersects(Ray(e, d), AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .10f) return -1; }
    return got;
}

std::string Interiors::SeenPiece(int room, Vector3 const& person, Vector3 const& eye, Vector3 const& dir, float reach) const
{
    if (room < 0 || room >= (int)m_units.size()) return ""; Plan const& pl = m_plans[m_units[room].plan]; const Vector3 e = this->ToRoom(room, eye), d = this->ToRoom(room, eye + dir) - e, me = this->ToRoom(room, person); auto own = m_own.find(room); float best = 9.f; std::string got; char t[128];
    auto see = [&](Piece const& p, Vector3 const& at, float yaw)
    {
        if (!p.size.isFinite() || p.size.getMaximum().y < .05f) return; const Ray ray(Spun(-yaw, e - at), Spun(-yaw, d)); const float h = this->HitPiece(p, ray); if (h < 0.f || h >= best) return;
        best = h; got = ""; Vector3 to = e + d * h - me; to.y = 0.f; if (to.length() > reach || OnStairs(p.name, ray.getPoint(h))) return; std::snprintf(t, sizeof t, "%s %.3f %.3f %.3f %.1f", p.name.c_str(), at.x, at.y, at.z, Radian(yaw).valueDegrees()); got = t;
    };
    for (Prop const& r : pl.props) if (own == m_own.end() || !m_pieces[r.piece].moves) see(m_pieces[r.piece], Vector3(r.x, r.y, r.z) * .01f, r.turn * Math::HALF_PI);
    if (own != m_own.end()) for (Placed const& q : own->second) see(m_pieces[q.piece], q.at, q.yaw);
    for (Box16 const& w : pl.box) { const auto h = Math::intersects(Ray(e, d), AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .10f) return ""; }
    return got;
}

Vector3 Interiors::WallAhead(int room, Vector3 const& eye, Vector3 const& dir, float reach, Vector3& out) const
{
    if (room < 0 || room >= (int)m_units.size()) return Vector3::ZERO; const Vector3 e = this->ToRoom(room, eye), d = this->ToRoom(room, eye + dir) - e; float best = reach; int side = -1;
    for (Box16 const& w : m_plans[m_units[room].plan].box)
    {
        const Vector3 lo(w[0] * .01f, w[2] * .01f, w[4] * .01f), hi(w[1] * .01f, w[3] * .01f, w[5] * .01f); if (hi.y - lo.y < .3f) continue; const auto h = Math::intersects(Ray(e, d), AxisAlignedBox(lo, hi)); if (!h.first || h.second < .05f || h.second >= best) continue;
        const Vector3 q = e + d * h.second; const float f[4] = { std::abs(q.x - lo.x), std::abs(q.x - hi.x), std::abs(q.z - lo.z), std::abs(q.z - hi.z) }; int k = 0; for (int i = 1; i < 4; i++) if (f[i] < f[k]) k = i; if (f[k] > .02f) continue; best = h.second; side = k;
    }
    if (side < 0) return Vector3::ZERO; static const Vector3 N[4] = { Vector3(-1.f, 0.f, 0.f), Vector3(1.f, 0.f, 0.f), Vector3(0.f, 0.f, -1.f), Vector3(0.f, 0.f, 1.f) }; const Vector3 at = e + d * best; out = this->FromRoom(room, at + N[side]) - this->FromRoom(room, at); return this->FromRoom(room, at);
}

Vector3 Interiors::FurnitureSize(std::string const& piece, bool low) const { const int k = this->PieceOf(piece); return k < 0 || !m_pieces[k].size.isFinite() ? Vector3::ZERO : low ? m_pieces[k].size.getMinimum() : m_pieces[k].size.getMaximum(); }

bool Interiors::FurnitureFits(std::string const& piece, Vector3 const& at, float yaw) const
{
    const int k = this->PieceOf(piece); if (k < 0) return false; Piece const& p = m_pieces[k]; Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); std::vector<AxisAlignedBox> all; const float a = Degree(yaw).valueRadians();
    for (Box16 const& h : p.hit) all.push_back(AxisAlignedBox(h[0] * .001f, h[2] * .001f, h[4] * .001f, h[1] * .001f, h[3] * .001f, h[5] * .001f)); if (all.empty()) all.push_back(p.size); const bool rug = p.size.getMaximum().y < .05f;
    for (AxisAlignedBox const& b : all)
    {
        Vector3 lo = b.getMinimum() + Vector3(.02f, 0.f, .02f), hi = b.getMaximum() - Vector3(.02f, .03f, .02f); lo.y = std::max(lo.y, .05f); hi.y = std::max(hi.y, lo.y + (rug ? 0.f : .01f)); const Vector3 s = hi - lo; const int nx = std::max(1, (int)std::ceil(s.x / .14f)), nz = std::max(1, (int)std::ceil(s.z / .14f)), ny = std::max(1, (int)std::ceil(s.y / .30f));
        for (int i = 0; i <= nx; i++) for (int j = 0; j <= nz; j++) for (int n = 0; n <= ny; n++) { if (i > 0 && i < nx && j > 0 && j < nz && n > 0 && n < ny) continue; Vector3 q = at + Spun(a, Vector3(lo.x + s.x * i / nx, lo.y + s.y * n / ny, lo.z + s.z * j / nz)); if (c->collisionCorrect(&q, false)) return false; }
    }
    return true;
}

void Interiors::ShowFurniture(std::string const& piece, Vector3 const& at, float yaw, int state)
{
    SceneManager* sm = App::GetGfxScene()->GetSceneManager();
    if (state == 0 || piece != m_show || state != m_show_state) { if (m_show_mesh) sm->destroyManualObject(m_show_mesh); m_show_mesh = nullptr; if (m_show_node) sm->destroySceneNode(m_show_node); m_show_node = nullptr; }
    m_show = piece; m_show_state = state; const int k = state == 0 ? -1 : this->PieceOf(piece); if (k < 0) return;
    if (!m_show_mesh)
    {
        m_show_mesh = sm->createManualObject("rigit_show_" + TOSTRING(m_named++)); m_show_mesh->setCastShadows(false); m_show_mesh->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter g; g.m = m_show_mesh; const Vector3 tint = state == 2 ? Vector3(1.f, .38f, .34f) : Vector3::UNIT_SCALE;
        for (PieceQuad const& f : m_pieces[k].q) { Vector3 v[4]; for (int i = 0; i < 4; i++) v[i] = Vector3(f.p[i * 3], f.p[i * 3 + 1], f.p[i * 3 + 2]) * .001f; Colour const& c = m_colours[f.colour]; g.lit = !c.glow; g.tex = c.tex; g.Quad(v[0], v[1], v[2], v[3], Vector3(c.r, c.g, c.b) * tint); }
        m_show_mesh->end(); m_show_node = sm->getRootSceneNode()->createChildSceneNode(); m_show_node->attachObject(m_show_mesh);
    }
    m_show_node->setPosition(at); m_show_node->setOrientation(Quaternion(Degree(yaw), Vector3::UNIT_Y));
}

int Interiors::AddHome(std::string const& kind, Vector3 const& at, float yaw)
{
    int plan = -1; for (int i = (int)m_plans.size() - 1; i >= 0; i--) if (m_kinds[m_plans[i].kind] == kind) plan = i; if (plan < 0) return -1; this->LeaveUpstairs(); const float a = Degree(yaw).valueRadians();
    Building b; b.at = at; b.ex = Vector2(std::cos(a), -std::sin(a)); b.first = (uint32)m_units.size(); b.count = 1; Unit u; u.plan = (uint16)plan; u.name = 0; u.x = u.y = u.z = 0.f;
    m_units.push_back(u); m_buildings.push_back(b); m_unit_building.push_back((uint32)m_buildings.size() - 1); const int k = (int)m_buildings.size() - 1; m_homes[k] = true; m_grid[CellOf(at.x, at.z)].push_back((uint32)k); return (int)b.first;
}
std::string Interiors::FurnitureLike(std::string const& kind, int nth) const
{
    std::vector<int> all; for (int i = 0; i < (int)m_plans.size(); i++) if (m_kinds[m_plans[i].kind] == kind) all.push_back(i); return all.empty() ? "" : this->ListOf(m_plans[all[nth % all.size()]]);
}

Vector3 Interiors::SeatAt(Vector3 const& person, Vector3 const& eye, Vector3 const& dir, float reach, Vector3& look) const
{
    float best = 9.f; Vector3 got = Vector3::ZERO;
    for (auto& l : m_live) for (LiveUnit const& lu : l->units)
    {
        Building const& b = m_buildings[l->building]; Unit const& u = m_units[lu.unit]; if (!this->Inside(b, u, this->Local(b, person), .3f)) continue; const Vector3 e = this->ToRoom(lu.unit, eye), d = this->ToRoom(lu.unit, eye + dir) - e, me = this->ToRoom(lu.unit, person); auto own = m_own.find(lu.unit);
        auto see = [&](Piece const& p, Vector3 const& at, float yaw)
        {
            if (!p.size.isFinite() || p.size.getMaximum().y < .05f) return; const Ray ray(Spun(-yaw, e - at), Spun(-yaw, d)); const float h = this->HitPiece(p, ray); if (h < 0.f || h >= best) return; best = h; got = Vector3::ZERO; Vector3 to = e + d * h - me; to.y = 0.f; if (to.length() > reach || p.seats.empty()) return;
            const Vector3 q = ray.getPoint(h); Seat const* s = nullptr; float n = 9.f; for (Seat const& c : p.seats) { const float f = Vector2(c.at.x - q.x, c.at.z - q.z).length(); if (f < n) { n = f; s = &c; } }
            got = this->FromRoom(lu.unit, at + Spun(yaw, s->at)); const Vector2 t = Turned(s->turn, 0.f, 1.f); const Vector3 w = at + Spun(yaw, s->at + Vector3(t.x, 0.f, t.y)); look = this->FromRoom(lu.unit, w) - got;
        };
        for (Prop const& r : m_plans[u.plan].props) if (own == m_own.end() || !m_pieces[r.piece].moves) see(m_pieces[r.piece], Vector3(r.x, r.y, r.z) * .01f, r.turn * Math::HALF_PI);
        if (own != m_own.end()) for (Placed const& q : own->second) see(m_pieces[q.piece], q.at, q.yaw);
        for (Box16 const& w : m_plans[u.plan].box) { const auto h = Math::intersects(Ray(e, d), AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .10f) got = Vector3::ZERO; }
    }
    return got;
}

// ---------------------------------------------------------------- upper floors

/// What stands above the rooms of a house: the box that is left of it. The street is at y = 0
bool Interiors::Block(int room, float& x0, float& x1, float& z0, float& z1, float& top) const
{
    if (room < 0 || room >= (int)m_units.size()) return false; Building const& b = m_buildings[m_unit_building[room]]; int16 t = -30000; for (Box16 const& q : b.rest) t = std::max(t, q[3]); if (t < 300) return false;
    x0 = z0 = 1e9f; x1 = z1 = -1e9f; for (Box16 const& q : b.rest) if (q[3] >= t - 3) { x0 = std::min(x0, q[0] * .01f); x1 = std::max(x1, q[1] * .01f); z0 = std::min(z0, q[4] * .01f); z1 = std::max(z1, q[5] * .01f); } top = t * .01f; return true;
}

/// what: 0 width of the front, 1 depth, 2 how high the first floor above the street level is, 3 how many floors there are from there up, 4 the angle its front looks (radians, 0 = +x, turning towards +z)
float Interiors::BlockSize(int room, int what) const
{
    float x0, x1, z0, z1, top; if (!this->Block(room, x0, x1, z0, z1, top)) return 0.f; const float STOREY = 3.2f; float ground = 6.4f, n = std::round((top - ground) / STOREY); const std::string name = this->NameOf(room); const std::string last = name.substr(name.rfind(' ') + 1); bool tower = false; for (const char* t : { "TOWER", "HOUSE", "HEIGHTS", "PLACE", "POINT", "PLAZA" }) tower = tower || last == t;      // only towers have these in their names, see world/housenames.py
    if (this->KindOf(room) == "apartments") { ground = 3.5f; n = (top - .7f - ground) / STOREY; } else if (this->KindOf(room) == "flats") { ground = 3.5f; n = (top - 1.f - ground) / STOREY; } else if (!tower) { ground = 4.4f; n = (top - 1.f - ground) / STOREY; }
    Building const& b = m_buildings[m_unit_building[room]]; switch (what) { case 0: return x1 - x0; case 1: return z1 - z0; case 2: return ground; case 3: return std::floor(n + .1f); case 4: return std::atan2(-b.ex.x, b.ex.y); default: return 0.f; }
}

// numbers of the surfaces, see SURF in tools/interiors/plan.py
enum { S_BEIGE = 8, S_GREEN = 9, S_RED = 10, S_GREY = 11, S_BLUE = 12, S_CREAM = 16, S_SAGE = 18, S_MUSTARD = 21, S_PANEL = 26, S_MARBLE = 30, S_DARKWOOD = 31, S_TRIM = 33, S_CEIL = 34 };
static const float DEEP = 7.82f, HALL = 1.84f, HALL_H = 2.7f;                                 // how far an apartment reaches in from the outside, how wide a hallway is and how high
static const float UP_WIDE_[] = { 4.6f, 7.4f, 11.f, 15.f, 7.4f };

/// The hallway of an upper floor. The house is x0..x1, z0..z1 (front at z0); px, pz, ix, iz: where the apartment that is open has its middle on the outside, and the way in. Everything goes into the frame of that apartment
void Interiors::Hallway(Plan& p, std::vector<Box16>& rest, float x0, float x1, float z0, float z1, float px, float pz, float ix, float iz, int side, int slot, std::array<int, 4> const& lie, Plan const& home, uint32_t seed, bool walk)
{
    const float W = x1 - x0, D = z1 - z0, gap = D - 2.f * DEEP, wide = W - 2.f * DEEP; const bool sides = lie[1] + lie[3] > 0; std::vector<HallRoom> rooms; int through = -1; const float e0 = x0 + .16f, e1 = x1 - .16f; float dc = 0.f; for (Point const& q : home.pts) if (std::strcmp(WHAT[q.what], "door") == 0) dc = q.x * .01f;
    float home_w = 0.f; for (auto const& r : home.rooms) home_w = std::max(home_w, r[1] * .01f);
    // the hallways, as the house sees them
    if (!sides && gap <= 5.2f) { const bool thin = gap < 1.6f; rooms.push_back({ e0, e1, thin && side == 2 ? z1 - DEEP - HALL : z0 + DEEP, thin && side != 2 ? z0 + DEEP + HALL : z1 - DEEP }); }
    else
    {
        const float a = side == 3 ? x0 + DEEP : e0, b = side == 1 ? x1 - DEEP : e1; rooms.push_back({ a, b, z0 + DEEP, z0 + DEEP + HALL }); rooms.push_back({ a, b, z1 - DEEP - HALL, z1 - DEEP }); const float m0 = z0 + DEEP + HALL, m1 = z1 - DEEP - HALL;
        if (!sides) { rooms.push_back({ e0, e0 + HALL, m0, m1 }); rooms.push_back({ e1 - HALL, e1, m0, m1 }); }
        else if (wide >= 2.f * HALL + 2.f) { rooms.push_back({ x0 + DEEP, x0 + DEEP + HALL, m0, m1 }); rooms.push_back({ x1 - DEEP - HALL, x1 - DEEP, m0, m1 }); }
        else if (wide >= 1.6f) rooms.push_back({ x0 + DEEP, x1 - DEEP, m0, m1 });
        else if (side == 1) rooms.push_back({ x1 - DEEP - HALL, x1 - DEEP, m0, m1 }); else rooms.push_back({ x0 + DEEP, x0 + DEEP + HALL, m0, m1 });
        // beside an open apartment at the side the hallway there runs through from front to back: its door may be anywhere in that wall
        if (side % 2 == 1) { through = side == 1 && rooms.size() > 3 ? 3 : 2; rooms[through].z0 = z0 + DEEP; rooms[through].z1 = z1 - DEEP; for (int k = 0; k < 2; k++) if (side == 1) rooms[k].x1 = rooms[through].x0; else rooms[k].x0 = rooms[through].x1; }
    }
    struct Hole { int room, sd; float u0, u1, y1; }; std::vector<Hole> holes; auto wall = [&](int r, int sd) { HallRoom const& q = rooms[r]; return sd == 0 ? q.z0 : sd == 1 ? q.z1 : sd == 2 ? q.x0 : q.x1; };            // 0 front, 1 back, 2 left, 3 right
    for (size_t i = 2; i < rooms.size(); i++) if ((int)i == through) for (int k = 0; k < 2; k++) { holes.push_back({ k, side == 1 ? 3 : 2, rooms[k].z0, rooms[k].z1, HALL_H }); holes.push_back({ (int)i, side == 1 ? 2 : 3, rooms[k].z0, rooms[k].z1, HALL_H }); }
    else { holes.push_back({ 0, 1, rooms[i].x0, rooms[i].x1, HALL_H }); holes.push_back({ 1, 0, rooms[i].x0, rooms[i].x1, HALL_H }); holes.push_back({ (int)i, 0, rooms[i].x0, rooms[i].x1, HALL_H }); holes.push_back({ (int)i, 1, rooms[i].x0, rooms[i].x1, HALL_H }); }
    auto free_ = [&](int r, int sd, float u0, float u1) { HallRoom const& q = rooms[r]; if (u0 < (sd < 2 ? q.x0 : q.z0) + .02f || u1 > (sd < 2 ? q.x1 : q.z1) - .02f) return false; for (Hole const& h : holes) if (h.room == r && h.sd == sd && u0 < h.u1 && u1 > h.u0) return false; return true; };
    // a door for everybody who has a wall to put it in
    m_hall.clear(); int id = 0;
    for (int s = 0; s < 4; s++) for (int k = 0; k < lie[s]; k++, id++)
    {
        const float L = s % 2 == 0 ? W : D - 15.6f, along = (k + .5f) * L / lie[s] - L * .5f; const int sd = s == 0 ? 0 : s == 1 ? 3 : s == 2 ? 1 : 2; const float mx = (x0 + x1) * .5f, mz = (z0 + z1) * .5f;
        const float u = s == 0 ? mx - along + dc : s == 2 ? mx + along - dc : s == 1 ? mz - along + dc : mz + along - dc; int in = -1;
        // the row of the apartment that is open stands where it stands, the wall of the others may be a bit off in a thin house. Nobody sees that from in here
        const float plane = s == 0 ? z0 + DEEP : s == 1 ? x1 - DEEP : s == 2 ? z1 - DEEP : x0 + DEEP;
        for (int r = 0; r < (int)rooms.size() && in < 0; r++) if ((std::abs(wall(r, sd) - plane) < .05f || rooms.size() == 1 || (s % 2 == 1 && rooms.size() == 3 && r == 2)) && free_(r, sd, u - .60f, u + .60f)) in = r;
        if (in < 0) continue; holes.push_back({ in, sd, u - .475f, u + .475f, 2.1f }); HallDoor d; d.id = id; const float w = wall(in, sd); d.x = sd < 2 ? u : w; d.z = sd < 2 ? w : u; d.dx = sd == 2 ? -1.f : sd == 3 ? 1.f : 0.f; d.dz = sd == 0 ? -1.f : sd == 1 ? 1.f : 0.f; m_hall.push_back(d);
    }
    // the elevators: where there is a wall, and nobody's kitchen behind it
    const float hx0 = -home_w - .1f, hx1 = home_w + .1f, cx = (x0 + x1) * .5f, cz = (z0 + z1) * .5f; auto to = [&](float x, float z) { const float a = x - px, c = z - pz; return Vector2(a * iz - c * ix, a * ix + c * iz); };       // house -> apartment
    float lift_x = 0.f, lift_z = 0.f; int lift_turn = 0; auto prop = [&](const char* name, float x, float z, int k) { for (size_t i = 0; i < m_pieces.size(); i++) if (m_pieces[i].name == name) { const Vector2 v = to(x, z); int t = 0; const Vector2 f = to(px + Turned(k, 0.f, 1.f).x, pz + Turned(k, 0.f, 1.f).y); for (int j = 0; j < 4; j++) if (Turned(j, 0.f, 1.f).squaredDistance(f) < .1f) t = j; p.props.push_back({ (uint8)i, (uint8)t, (int16)std::lround(v.x * 100.f), (int16)std::lround(v.y * 100.f) }); return; } };       // k: which wall it has at its back, 0 front, 1 left, 2 back, 3 right
    static const int TURN[4] = { 0, 2, 1, 3 };
    if (!walk)
    {
        int first = -1; float fu = 0.f; int fr = 0, fs = 0;
        for (int n = 0; n < (W > 13.f ? 2 : 1); n++)
        {
            float best = 1e9f, bu = 0.f; int br = -1, bs = 0;
            for (int r = 0; r < (int)rooms.size(); r++) for (int sd = 0; sd < 4; sd++)
            {
                if (first >= 0 && (r != fr || sd != fs)) continue; HallRoom const& q = rooms[r]; const float a = sd < 2 ? q.x0 : q.z0, b = sd < 2 ? q.x1 : q.z1, w = wall(r, sd);
                for (float u = a + .95f; u <= b - .95f; u += .2f)
                {
                    if (!free_(r, sd, u - .85f, u + .85f)) continue; const float o = sd == 0 || sd == 2 ? -1.f : 1.f; const HallRoom c = sd < 2 ? HallRoom{ u - .75f, u + .75f, std::min(w, w + o * 1.55f), std::max(w, w + o * 1.55f) } : HallRoom{ std::min(w, w + o * 1.55f), std::max(w, w + o * 1.55f), u - .75f, u + .75f }; bool bad = false;
                    for (size_t i = 0; i < rooms.size(); i++) if ((int)i != r && c.x0 < rooms[i].x1 - .02f && c.x1 > rooms[i].x0 + .02f && c.z0 < rooms[i].z1 - .02f && c.z1 > rooms[i].z0 + .02f) bad = true;
                    const Vector2 A = to(c.x0, c.z0), B = to(c.x1, c.z1); if (std::min(A.x, B.x) < hx1 && std::max(A.x, B.x) > hx0 && std::min(A.y, B.y) < DEEP - .02f) bad = true; if (bad) continue;
                    const bool core = c.z0 > z0 + DEEP && c.z1 < z1 - DEEP && (!sides || (c.x0 > x0 + DEEP && c.x1 < x1 - DEEP)); const float x = (c.x0 + c.x1) * .5f, z = (c.z0 + c.z1) * .5f; float v = std::hypot(x - cx, (z - cz) * .3f) + (core ? 0.f : 9.f) + (r > 0 ? .5f : 0.f); if (first >= 0) v = std::abs(u - fu); if (v < best) { best = v; bu = u; br = r; bs = sd; }
                }
            }
            if (br < 0 || (first >= 0 && best > 3.5f)) break; holes.push_back({ br, bs, bu - .53f, bu + .53f, 2.12f }); HallDoor d; d.id = 1000 + n; d.slides = true; const float w = wall(br, bs); d.x = bs < 2 ? bu : w; d.z = bs < 2 ? w : bu; d.dx = bs == 2 ? -1.f : bs == 3 ? 1.f : 0.f; d.dz = bs == 0 ? -1.f : bs == 1 ? 1.f : 0.f; m_hall.push_back(d);
            if (first < 0) { first = n; fu = bu; fr = br; fs = bs; lift_x = d.x - d.dx * .95f; lift_z = d.z - d.dz * .95f; lift_turn = TURN[bs]; }
        }
    }
    else                                                                 // stairs, at the end that has no door near it
    {
        HallRoom const& q = rooms[0]; bool right = true; for (HallDoor const& d : m_hall) if (d.x > q.x1 - 3.6f && std::abs(d.x - q.x1) < std::abs(d.x - q.x0)) right = false; const float z = side == 2 ? q.z0 + .54f : q.z1 - .54f; prop("stairs", right ? q.x1 : q.x0, z, right ? 3 : 1); lift_x = right ? q.x1 - 3.7f : q.x0 + 3.7f; lift_z = z; lift_turn = right ? 3 : 1;
    }
    { const Vector2 v = to(lift_x, lift_z), f = to(px + Turned(lift_turn, 0.f, 1.f).x, pz + Turned(lift_turn, 0.f, 1.f).y); int t = 0; for (int j = 0; j < 4; j++) if (Turned(j, 0.f, 1.f).squaredDistance(f) < .1f) t = j; for (int i = 0; i < 6; i++) if (std::strcmp(WHAT[i], "lift") == 0) p.pts.push_back({ (uint8)i, (uint8)t, (int16)std::lround(v.x * 100.f), (int16)std::lround(v.y * 100.f) }); }
    // daylight at the ends, pictures and plants where there is room
    std::vector<Hole> win; for (int r = 0; r < (int)rooms.size(); r++) for (int sd = 2; sd < 4; sd++) if (std::abs(wall(r, sd) - (sd == 2 ? e0 : e1)) < .01f) { const float m = (rooms[r].z0 + rooms[r].z1) * .5f; if (walk && (lift_turn == 3) == (sd == 3)) continue; if (free_(r, sd, m - .60f, m + .60f)) win.push_back({ r, sd, m - .55f, m + .55f, 2.25f }); }
    int serial = 0; auto hash = [&](int k) { return Hash((int)(seed & 0xffff), k, 11); }; static const char* const PIC[5] = { "picture", "picture1", "picture2", "picture3", "picture4" }; static const char* const GREEN[3] = { "plant", "plant1", "plant2" };
    for (int r = 0; r < (int)rooms.size(); r++) for (int sd = 0; sd < 4; sd++)
    {
        HallRoom const& q = rooms[r]; const float a = sd < 2 ? q.x0 : q.z0, b = sd < 2 ? q.x1 : q.z1, w = wall(r, sd); float last = -1e9f;
        if (sd < 2) for (float u = a + .8f; u < b - .8f; u += .3f) if (u - last > 3.1f && free_(r, sd, u - .62f, u + .62f) && !(walk && std::abs(u - (lift_turn == 3 ? q.x1 : q.x0)) < 3.5f)) { last = u; serial++; const float h = hash(serial); if (h < .55f) prop(PIC[(int)(h * 90.f) % 5], u, w, sd == 0 ? 0 : 2); else if (h < .72f) prop(GREEN[(int)(h * 90.f) % 3], u, w + (sd == 0 ? .34f : -.34f), 0); else if (h < .80f && b - a > 9.f && q.z1 - q.z0 > 1.8f) prop("seats", u, w, sd == 0 ? 0 : 2); }
    }
    // into the frame of the apartment
    m_hall_rooms.clear(); for (HallRoom const& q : rooms) { const Vector2 a = to(q.x0, q.z0), b = to(q.x1, q.z1); m_hall_rooms.push_back({ std::min(a.x, b.x), std::max(a.x, b.x), std::min(a.y, b.y), std::max(a.y, b.y) }); }
    for (HallDoor& d : m_hall) { const Vector2 a = to(d.x, d.z), b = to(d.x + d.dx, d.z + d.dz); d.x = a.x; d.z = a.y; d.dx = std::round(b.x - a.x); d.dz = std::round(b.y - a.y); }
    auto cm = [](float v) { return (int16)std::lround(v * 100.f); }; static const uint8 FLOOR[5] = { S_GREEN, S_RED, S_GREY, S_BEIGE, S_BLUE }, PAPER[3] = { S_CREAM, S_SAGE, S_MUSTARD }; const uint8 fl = FLOOR[(seed >> 5) % 5], wl = PAPER[(seed >> 9) % 3], low = (seed >> 13) % 4 == 0 ? S_MARBLE : S_PANEL;
    auto rect = [&](int way, uint8 sf, float pl, float a, float b, float c, float d) { if (b - a < .004f || d - c < .004f) return; Rect q; q.way = (uint8)way; q.surface = sf; q.v = { cm(pl), cm(a), cm(b), cm(c), cm(d) }; p.q.push_back(q); };
    for (int r = 0; r < (int)rooms.size(); r++)
    {
        HallRoom const& q = m_hall_rooms[r]; rect(2, fl, 0.f, q.x0, q.x1, q.z0, q.z1); rect(3, S_CEIL, HALL_H, q.x0, q.x1, q.z0, q.z1); p.rooms.push_back({ cm(q.x0), cm(q.x1), cm(q.z0), cm(q.z1), cm(HALL_H) });
        const bool lx = q.x1 - q.x0 > q.z1 - q.z0; const float len = lx ? q.x1 - q.x0 : q.z1 - q.z0; const int n = std::max(1, (int)std::lround(len / 4.2f)); for (int i = 0; i < n; i++) { const float t = (i + .5f) / n; p.lamps.push_back({ cm(lx ? q.x0 + len * t : (q.x0 + q.x1) * .5f), cm(HALL_H - .12f), cm(lx ? (q.z0 + q.z1) * .5f : q.z0 + len * t) }); }
        for (int sd = 0; sd < 4; sd++)
        {
            // which wall of the house this is
            int hs = 0; const Vector2 c((rooms[r].x0 + rooms[r].x1) * .5f, (rooms[r].z0 + rooms[r].z1) * .5f); static const float OX[4] = { 0.f, 0.f, -1.f, 1.f }, OZ[4] = { -1.f, 1.f, 0.f, 0.f }; for (int k = 0; k < 4; k++) { const Vector2 a = to(c.x, c.y), b = to(c.x + OX[k], c.y + OZ[k]); if ((b - a).squaredDistance(Vector2(OX[sd], OZ[sd])) < .1f) hs = k; }
            struct Cut { float a, b, y0, y1; }; std::vector<Cut> cut; auto add = [&](Hole const& h, float y0) { const float w = wall(h.room, h.sd); const Vector2 a = h.sd < 2 ? to(h.u0, w) : to(w, h.u0), b = h.sd < 2 ? to(h.u1, w) : to(w, h.u1); const float u = sd < 2 ? a.x : a.y, v = sd < 2 ? b.x : b.y; cut.push_back({ std::min(u, v), std::max(u, v), y0, h.y1 }); return cut.back(); };
            for (Hole const& h : holes) if (h.room == r && h.sd == hs) add(h, 0.f);
            const float pl = sd == 0 ? q.z0 : sd == 1 ? q.z1 : sd == 2 ? q.x0 : q.x1, a = sd < 2 ? q.x0 : q.z0, b = sd < 2 ? q.x1 : q.z1, o = sd == 0 || sd == 2 ? -1.f : 1.f; const int way = sd == 0 ? 4 : sd == 1 ? 5 : sd == 2 ? 0 : 1;
            for (Hole const& h : win) if (h.room == r && h.sd == hs) { const Cut c_ = add(h, .75f); Opening w; w.kind = WINDOW; w.side = (uint8)sd; w.var = 0; w.c = cm((c_.a + c_.b) * .5f); w.w = cm(c_.b - c_.a); w.y0 = cm(c_.y0); w.y1 = cm(c_.y1); w.plane = cm(pl + o * .16f); w.inner = cm(pl); p.open.push_back(w); const float p0 = std::min(pl, pl + o * .16f), p1 = std::max(pl, pl + o * .16f); if (sd < 2) { rect(0, S_TRIM, c_.a, p0, p1, c_.y0, c_.y1); rect(1, S_TRIM, c_.b, p0, p1, c_.y0, c_.y1); rect(3, S_TRIM, c_.y1, c_.a, c_.b, p0, p1); rect(2, S_TRIM, c_.y0, c_.a, c_.b, p0, p1); } else { rect(4, S_TRIM, c_.a, p0, p1, c_.y0, c_.y1); rect(5, S_TRIM, c_.b, p0, p1, c_.y0, c_.y1); rect(3, S_TRIM, c_.y1, p0, p1, c_.a, c_.b); rect(2, S_TRIM, c_.y0, p0, p1, c_.a, c_.b); } }
            std::sort(cut.begin(), cut.end(), [](Cut const& x, Cut const& y) { return x.a < y.a; });
            auto solid = [&](float u0, float u1, float y0, float y1) { if (u1 - u0 < .004f || y1 - y0 < .004f) return; rect(way, low, pl, u0, u1, y0, std::min(y1, .95f)); rect(way, wl, pl, u0, u1, std::max(y0, .95f), y1); if (y0 < .05f) rect(way, S_TRIM, pl - o * .012f, u0, u1, 0.f, .10f); const float p0 = std::min(pl, pl + o * .11f), p1 = std::max(pl, pl + o * .11f); Box16 x; if (sd < 2) x = { cm(u0), cm(u1), cm(y0), cm(y1), cm(p0), cm(p1) }; else x = { cm(p0), cm(p1), cm(y0), cm(y1), cm(u0), cm(u1) }; p.box.push_back(x); };
            float u = a; for (Cut const& c_ : cut) { solid(u, c_.a, 0.f, HALL_H); solid(c_.a, c_.b, 0.f, c_.y0); solid(c_.a, c_.b, c_.y1, HALL_H); u = c_.b; } solid(u, b, 0.f, HALL_H);
        }
    }
    // one floor under everything and one ceiling above it
    const Vector2 A = to(x0, z0), B = to(x1, z1); rest.push_back({ cm(std::min(A.x, B.x)), cm(std::max(A.x, B.x)), -40, 0, cm(std::min(A.y, B.y)), cm(std::max(A.y, B.y)) }); rest.push_back({ cm(std::min(A.x, B.x)), cm(std::max(A.x, B.x)), 290, 330, cm(std::min(A.y, B.y)), cm(std::max(A.y, B.y)) });
}

/// Doors with their numbers, elevators, and what little you see behind them
void Interiors::ModelHall(Live& l, LiveUnit& lu, int slot, int number, uint32 seed)
{
    SceneManager* sm = App::GetGfxScene()->GetSceneManager(); Unit const& u = m_units[lu.unit]; std::vector<Vector3> lamps; for (auto const& q : m_plans[u.plan].lamps) lamps.push_back(Vector3(q[0] * .01f, q[1] * .01f - .35f, q[2] * .01f));
    static const Vector3 WHITE(.90f, .90f, .86f), BRASS(.86f, .72f, .30f), STEEL(.66f, .69f, .71f), DARK(.13f, .14f, .16f), PAINT[5] = { { .34f, .20f, .13f }, { .20f, .31f, .27f }, { .47f, .18f, .15f }, { .22f, .27f, .38f }, { .42f, .28f, .16f } }, MAT[5] = { { .42f, .33f, .20f }, { .30f, .34f, .30f }, { .45f, .20f, .18f }, { .22f, .24f, .30f }, { .52f, .45f, .30f } };
    ManualObject* f = sm->createManualObject("rigit_hall_" + TOSTRING(m_named++)); f->setCastShadows(false); f->setRenderQueueGroup(QUEUE_ROOM); f->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter g; g.m = f; g.lamps = &lamps; const Vector3 paint = PAINT[(seed >> 17) % 5];
    // s: to the left as you stand before the door, d: into the wall
    auto box = [&](HallDoor const& h, float s0, float s1, float y0, float y1, float d0, float d1, Vector3 const& c) { const float ax = h.x + h.dz * s0 + h.dx * d0, az = h.z - h.dx * s0 + h.dz * d0, bx = h.x + h.dz * s1 + h.dx * d1, bz = h.z - h.dx * s1 + h.dz * d1; g.Box(std::min(ax, bx), std::max(ax, bx), y0, y1, std::min(az, bz), std::max(az, bz), c); };
    // figures of seven strokes. x: from the left
    auto figure = [](char c) { switch (c) { case '0': return 0x3f; case '1': return 0x06; case '2': return 0x5b; case '3': return 0x4f; case '4': return 0x66; case '5': return 0x6d; case '6': return 0x7d; case '7': return 0x07; case '8': return 0x7f; case '9': return 0x6f; case 'P': return 0x73; case 'H': return 0x76; default: return 0; } };
    auto text = [&](std::string const& t, float high, std::function<void(float, float, float, float)> const& put) { const float w = high * .52f, k = high * .15f, step = w + high * .24f; float x = -(step * t.size() - high * .24f) * .5f; for (char c : t) { const int m = figure(c); const float y = high * .5f; if (m & 1) put(x, x + w, high - k, high); if (m & 2) put(x + w - k, x + w, y, high); if (m & 4) put(x + w - k, x + w, 0.f, y); if (m & 8) put(x, x + w, 0.f, k); if (m & 16) put(x, x + k, 0.f, y); if (m & 32) put(x, x + k, y, high); if (m & 64) put(x, x + w, y - k * .5f, y + k * .5f); x += step; } };
    for (HallDoor& h : m_hall)
    {
        const Quaternion turn(Radian(std::atan2(h.dx, h.dz)), Vector3::UNIT_Y); const float half = h.slides ? .53f : .475f, top = h.slides ? 2.12f : 2.1f; Vector3 const& trim = h.slides ? STEEL : WHITE;
        box(h, -half - .09f, -half + .02f, 0.f, top + .09f, -.025f, .11f, trim); box(h, half - .02f, half + .09f, 0.f, top + .09f, -.025f, .11f, trim); box(h, -half + .02f, half - .02f, top - .02f, top + .09f, -.025f, .11f, trim);
        auto leaf = [&](int k, Vector3 const& at) { h.leaf[k] = lu.node->createChildSceneNode(at, turn); h.mesh[k] = sm->createManualObject("rigit_leaf_" + TOSTRING(m_named++)); h.mesh[k]->setCastShadows(false); h.mesh[k]->setRenderQueueGroup(QUEUE_ROOM); h.mesh[k]->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST); Painter p; p.m = h.mesh[k]; return p; };
        auto done = [&](int k) { h.mesh[k]->end(); h.leaf[k]->attachObject(h.mesh[k]); };
        if (h.slides)
        {
            for (int k = 0; k < 2; k++) { Painter q = leaf(k, Vector3(h.x + h.dx * .07f, 0.f, h.z + h.dz * .07f)); const float a = k == 0 ? -half : .004f, b = k == 0 ? -.004f : half; q.Box(a, b, .01f, top, -.02f, .02f, STEEL * 1.05f); q.Box(a + .06f, b - .06f, .10f, top - .12f, -.026f, -.018f, STEEL * .93f); done(k); }
            const float back = 1.45f; box(h, -.75f, .75f, -.02f, .004f, .11f, back, DARK * 1.6f); box(h, -.75f, .75f, 2.3f, 2.34f, .11f, back, WHITE); box(h, -.75f, .75f, 0.f, 2.3f, back, back + .04f, Vector3(.46f, .33f, .21f)); box(h, -.79f, -.75f, 0.f, 2.3f, .11f, back, Vector3(.46f, .33f, .21f)); box(h, .75f, .79f, 0.f, 2.3f, .11f, back, Vector3(.46f, .33f, .21f)); box(h, -.75f, -half, 0.f, 2.3f, .10f, .13f, STEEL); box(h, half, .75f, 0.f, 2.3f, .10f, .13f, STEEL); box(h, -.75f, .75f, .92f, .97f, back - .05f, back, STEEL); g.lit = false; box(h, -.45f, .45f, 2.27f, 2.295f, .4f, 1.1f, Vector3(1.f, .97f, .86f)); g.lit = true;
            // the floor you are on, above the door, and a button beside it
            box(h, -.24f, .24f, top + .14f, top + .36f, -.03f, 0.f, DARK); g.lit = false; text(number > 0 ? TOSTRING(number / 100) : "PH", .14f, [&](float a, float b, float y0, float y1) { box(h, -b, -a, top + .18f + y0, top + .18f + y1, -.034f, -.028f, Vector3(1.f, .62f, .18f)); }); box(h, -half - .24f, -half - .19f, 1.12f, 1.17f, -.028f, -.012f, Vector3(1.f, .72f, .26f)); g.lit = true; box(h, -half - .28f, -half - .15f, 1.02f, 1.27f, -.014f, 0.f, STEEL);
            continue;
        }
        const float a = .035f, w = 2.f * half - .06f, high = top - .03f; Painter q = leaf(0, Vector3(h.x + h.dz * (-half + .03f) + h.dx * .05f, 0.f, h.z - h.dx * (-half + .03f) + h.dz * .05f)); const Vector3 c = paint * (.94f + .12f * Hash(h.id, (int)(seed & 0xfff), 3)); (void)a;
        q.Box(0.f, w, .01f, high, -.022f, .022f, c); for (float y : { .16f, 1.02f }) q.Box(.13f, w - .13f, y, y < .5f ? .86f : 1.36f, -.027f, .027f, c * .84f); q.Box(.13f, w - .13f, 1.72f, 1.93f, -.027f, .027f, c * .84f); q.Box(w - .10f, w - .045f, .99f, 1.045f, -.075f, .075f, BRASS); q.Box(w - .115f, w - .03f, .90f, 1.12f, -.028f, .028f, BRASS * .9f);
        if (h.id < 40) { q.lit = false; q.Box(w * .5f - .012f, w * .5f + .012f, 1.625f, 1.649f, -.030f, -.02f, DARK); text(number > 0 ? TOSTRING(number + h.id + 1) : "PH" + TOSTRING(h.id + 1), .115f, [&](float x0, float x1, float y0, float y1) { q.Box(w * .5f - x1, w * .5f - x0, 1.46f + y0, 1.46f + y1, -.032f, -.021f, BRASS * 1.08f); }); q.lit = true; }
        done(0);
        const float m = Hash(h.id, (int)(seed >> 7), 5); if (m < .62f) box(h, -.38f, .38f, .001f, .016f, -.58f, -.10f, MAT[(int)(m * 50.f) % 5]);
        if (h.id == slot) continue; const Vector3 wall = Vector3(.80f, .72f, .58f) * (.75f + .3f * m), fl(.40f, .28f, .18f);          // a glimpse of somebody else's place
        box(h, -.70f, .70f, -.02f, .004f, .11f, 1.8f, fl); box(h, -.70f, .70f, 2.4f, 2.44f, .11f, 1.8f, WHITE * .8f); box(h, -.70f, .70f, 0.f, 2.4f, 1.8f, 1.84f, wall); box(h, -.74f, -.70f, 0.f, 2.4f, .11f, 1.8f, wall * .92f); box(h, .70f, .74f, 0.f, 2.4f, .11f, 1.8f, wall * .92f); box(h, -.22f, .22f, 1.35f, 1.75f, 1.77f, 1.80f, Vector3(.30f + .5f * m, .45f, .62f - .3f * m));
    }
    f->end(); lu.node->attachObject(f);
}

/// The house around an open floor goes hollow until LeaveUpstairs()
int Interiors::OpenUpstairs(int lobby, std::string const& kind, int variant, int slot, std::array<int, 4> const& lie, float y, int number, bool walk)
{
    App::GetGameContext()->GetActorManager()->SyncWithSimThread(); this->LeaveUpstairs(); float x0, x1, z0, z1, top; if (!this->Block(lobby, x0, x1, z0, z1, top)) return -1; std::vector<int> plans; for (int i = 0; i < (int)m_plans.size(); i++) if (m_kinds[m_plans[i].kind] == kind) plans.push_back(i); if (plans.empty()) return -1;
    int side = 0, nth = slot; while (side < 4 && nth >= lie[side]) nth -= lie[side++]; if (side > 3 || slot < 0) return -1; const float L = side % 2 == 0 ? x1 - x0 : z1 - z0 - 15.6f, along = (nth + .5f) * L / lie[side] - L * .5f;      // side: 0 front, 1 to 3 on round; along: metres from the middle of that side. The same as slotAt() in rigit_lease.as
    const int home = (int)m_unit_building[lobby]; Live* l = this->Find(home); if (!l) { this->Wake(home); l = m_live.back().get(); } if (!l->open) this->Open(*l, true);
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); for (int i : l->walls) c->setCollisionBoxEnabled(i, false); m_hollow = home;
    Building const h = m_buildings[home]; Building b; const float mx = (x0 + x1) * .5f, mz = (z0 + z1) * .5f; float px = mx, pz = z0, ix = 0.f, iz = 1.f;                 // a point of that side, and the way in from there
    if (side == 0) px = mx - along; else if (side == 1) { px = x1; pz = mz - along; ix = -1.f; iz = 0.f; } else if (side == 2) { px = mx + along; pz = z1; iz = -1.f; } else { px = x0; pz = mz + along; ix = 1.f; iz = 0.f; }
    b.at = this->World(h, px, y, pz); const Vector2 in(ix * h.ex.x - iz * h.ex.y, ix * h.ex.y + iz * h.ex.x); b.ex = Vector2(in.y, -in.x); b.first = (uint32)m_units.size(); b.count = 2;
    Unit u; u.plan = (uint16)plans[variant % plans.size()]; u.name = m_units[lobby].name; u.x = u.y = u.z = 0.f; const uint32 seed = (uint32)(Hash(home, 17, 3) * 65535.f) * 40503u + (uint32)home;
    Plan hall; hall.kind = (uint8)(m_kinds.size() - 1); this->Hallway(hall, b.rest, x0, x1, z0, z1, px, pz, ix, iz, side, slot, lie, m_plans[u.plan], seed, walk); m_plans.push_back(hall); Unit v = u; v.plan = (uint16)(m_plans.size() - 1);
    m_units.push_back(u); m_units.push_back(v); m_buildings.push_back(b); m_unit_building.push_back((uint32)m_buildings.size() - 1); m_unit_building.push_back((uint32)m_buildings.size() - 1); m_up = (int)m_buildings.size() - 1;
    m_up_key = TOSTRING(home) + " " + TOSTRING(slot) + " " + TOSTRING(y) + " " + TOSTRING(u.plan); auto had = m_up_walls.find(m_up_key); if (had != m_up_walls.end()) m_walls[m_up] = had->second;
    this->Wake(m_up); Live& up = *m_live.back(); std::vector<int>& w = m_walls[m_up]; if (!w.empty()) { std::vector<int> doors(w.end() - m_hall.size(), w.end()); for (size_t i = 0; i < m_hall.size(); i++) m_hall[i].box = doors[i]; } this->Open(up, true);
    if (had == m_up_walls.end()) { for (HallDoor& d : m_hall) { const float s = d.slides ? .53f : .475f, ax = d.x - std::abs(d.dz) * s, bx = d.x + std::abs(d.dz) * s, az = d.z - std::abs(d.dx) * s, bz = d.z + std::abs(d.dx) * s; d.box = this->AddBox(b, std::min(ax, ax + d.dx * .10f), std::max(bx, bx + d.dx * .10f), 0.f, 2.1f, std::min(az, az + d.dz * .10f), std::max(bz, bz + d.dz * .10f)); w.push_back(d.box); } up.walls = w; m_up_walls[m_up_key] = w; }
    for (int i = 0; i < 2; i++) { this->Model(up, up.units[i]); up.units[i].shown = true; } this->ModelHall(up, up.units[1], slot, number, seed);
    if (std::getenv("RIGIT_ROOMS_LOG")) LOG("[RigIt|Rooms] upstairs: building " + TOSTRING(m_up) + " at " + TOSTRING(b.at) + ", walls " + TOSTRING(up.walls.size()) + ", doors " + TOSTRING(m_hall.size()) + ", hallways " + TOSTRING(m_hall_rooms.size()) + ", hollow " + TOSTRING(m_hollow) + " with " + TOSTRING(l->walls.size()));
    return (int)b.first;
}

void Interiors::LeaveUpstairs()
{
    if (m_up < 0) return; App::GetGameContext()->GetActorManager()->SyncWithSimThread(); Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions();
    for (HallDoor& d : m_hall) for (ManualObject*& m : d.mesh) if (m) { App::GetGfxScene()->GetSceneManager()->destroyManualObject(m); m = nullptr; }
    m_hall.clear(); m_hall_rooms.clear(); for (size_t i = 0; i < m_live.size(); i++) if (m_live[i]->building == m_up) { this->Sleep(*m_live[i]); m_live.erase(m_live.begin() + i); break; }
    m_walls.erase(m_up); for (int i = 0; i < 2; i++) { const int k = (int)m_units.size() - 1; for (int q : m_own_boxes[k]) c->setCollisionBoxEnabled(q, false); m_own_boxes.erase(k); m_own.erase(k); m_dark.erase(k); m_covers.erase(k); m_units.pop_back(); m_unit_building.pop_back(); } m_plans.pop_back(); m_buildings.pop_back(); m_up = -1;
    if (Live* l = this->Find(m_hollow)) { for (int i : l->walls) c->setCollisionBoxEnabled(i, true); for (Door& d : l->doors) if (d.box >= 0) c->setCollisionBoxEnabled(d.box, d.pos < .5f); } m_hollow = -1;
}

int Interiors::SeenHallDoor(Vector3 const& person, Vector3 const& eye, Vector3 const& dir) const
{
    if (m_up < 0) return -1; Building const& b = m_buildings[m_up]; const Vector3 e = this->Local(b, eye), d = this->Local(b, eye + dir) - e, me = this->Local(b, person); const Ray ray(e, d); float best = 9.f; int got = -1;
    for (HallDoor const& h : m_hall)
    {
        const float half = h.slides ? .75f : .52f; if (std::hypot(h.x - me.x, h.z - me.z) > 2.4f) continue; auto at = [&](float s, float y, float q) { return Vector3(h.x + h.dz * s + h.dx * q, y, h.z - h.dx * s + h.dz * q); };
        auto hit = [&](float s0, float s1, float q0, float q1, float high) { AxisAlignedBox a; a.merge(at(s0, 0.f, q0)); a.merge(at(s1, high, q1)); const auto r = Math::intersects(ray, a); if (r.first && r.second < best) { best = r.second; got = h.id; } };
        if (h.slides || h.pos < .5f) hit(-half, half, -.06f, .10f, 2.15f); else { hit(-half - .06f, -half + .12f, -.06f, 1.f, 2.1f); hit(half - .05f, half + .10f, -.06f, .12f, 2.1f); }
    }
    if (got >= 0) for (int k = 0; k < 2; k++) for (Box16 const& w : m_plans[m_units[b.first + k].plan].box) { const auto h = Math::intersects(ray, AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .12f) return -1; }
    return got;
}
bool Interiors::IsHallDoorOpen(int k) const { for (HallDoor const& d : m_hall) if (d.id == k) return d.open; return false; }
void Interiors::SetHallDoor(int k, bool open) { for (HallDoor& d : m_hall) if (d.id == k) d.open = open; }
Vector3 Interiors::HallDoorAt(int k, float in) const { if (m_up >= 0) for (HallDoor const& d : m_hall) if (d.id == k) return this->World(m_buildings[m_up], d.x + d.dx * in, 0.f, d.z + d.dz * in); return Vector3::ZERO; }

/// Hallways meet where one opens into another: the middle of that place is a corner to walk round
Vector3 Interiors::HallWay(Vector3 const& from, Vector3 const& to) const
{
    if (m_up < 0 || m_hall_rooms.empty()) return to; Building const& b = m_buildings[m_up]; const Vector3 a = this->Local(b, from), e = this->Local(b, to); auto in = [](HallRoom const& r, float x, float z) { return x > r.x0 - .1f && x < r.x1 + .1f && z > r.z0 - .1f && z < r.z1 + .1f; };
    // who stands where two of them meet is in both
    std::vector<Vector2> n; n.push_back(Vector2(a.x, a.z)); n.push_back(Vector2(e.x, e.z)); const bool along = m_hall_rooms[0].x1 - m_hall_rooms[0].x0 > m_hall_rooms[0].z1 - m_hall_rooms[0].z0; auto near_ = [&](Vector2 const& p, size_t i) { HallRoom r = m_hall_rooms[i]; if ((i < 2) == along) { r.x0 -= HALL; r.x1 += HALL; } else { r.z0 -= HALL; r.z1 += HALL; } return in(r, p.x, p.y); }; std::vector<std::vector<int>> of(2); int na = -1, ne = -1; float da = 1e9f, de = 1e9f;
    for (size_t i = 0; i < m_hall_rooms.size(); i++) { HallRoom const& r = m_hall_rooms[i]; auto off = [&](Vector2 const& p) { return std::hypot(std::max(0.f, std::max(r.x0 - p.x, p.x - r.x1)), std::max(0.f, std::max(r.z0 - p.y, p.y - r.z1))); }; if (off(n[0]) < da) { da = off(n[0]); na = (int)i; } if (off(n[1]) < de) { de = off(n[1]); ne = (int)i; } }
    if (na == ne || na < 0) return to; of[0].push_back(na); of[1].push_back(ne); for (size_t i = 0; i < m_hall_rooms.size(); i++) for (int k = 0; k < 2; k++) if (near_(n[k], i) && (int)i != of[k][0]) of[k].push_back((int)i);
    for (size_t i = 2; i < m_hall_rooms.size(); i++) for (size_t k = 0; k < 2; k++) { HallRoom const& r = m_hall_rooms[i], & q = m_hall_rooms[k]; const float x = Math::Clamp((r.x0 + r.x1) * .5f, q.x0, q.x1), z = Math::Clamp((r.z0 + r.z1) * .5f, q.z0, q.z1); const bool lx = q.x1 - q.x0 > q.z1 - q.z0; n.push_back(lx ? Vector2(x, (q.z0 + q.z1) * .5f) : Vector2((q.x0 + q.x1) * .5f, z)); of.push_back({ (int)i, (int)k }); }
    std::vector<float> d(n.size(), 1e9f); std::vector<int> next(n.size(), -1); std::vector<bool> seen(n.size(), false); d[1] = 0.f;                        // from the end backwards
    for (size_t t = 0; t < n.size(); t++) { int k = -1; for (size_t i = 0; i < n.size(); i++) if (!seen[i] && (k < 0 || d[i] < d[k])) k = (int)i; if (k < 0 || d[k] > 1e8f) break; seen[k] = true; for (size_t i = 0; i < n.size(); i++) { bool joined = false; for (int x : of[i]) for (int y : of[k]) if (x == y) joined = true; const float v = d[k] + n[i].distance(n[k]); if (joined && v < d[i]) { d[i] = v; next[i] = k; } } }
    int k = next[0]; if (k > 1 && n[0].distance(n[k]) < .7f) k = next[k]; if (k < 0 || k == 1) return to; return this->World(b, n[k].x, 0.f, n[k].y);
}
