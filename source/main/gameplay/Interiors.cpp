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
#include <chrono>
#include <cmath>
#include <cstring>

using namespace Ogre;
using namespace RoR;

static const float CELL = 64.f, WAKE = 46.f, SLEEP = 62.f, OPEN_AT = 14.f, SHUT_AT = 22.f, SEE_IN = 42.f, SHEET = 0.09f;
static const uint8 QUEUE_ROOM = 11, QUEUE_HOLE = 12;                    // before the land and the towns
static const char* const WHAT[] = { "clerk", "till", "sleep", "host", "lift", "lease" };
static const char* const ROOM_FILES = "RigItRooms";
static int CellOf(float x, float z) { return (int)std::floor(x / CELL) * 65536 + (int)std::floor(z / CELL); }
static bool ByHand(int kind) { return kind == Interiors::HOUSE || kind == Interiors::ROLL || kind == Interiors::BARN; }
static Vector2 Turned(int k, float x, float z) { return k == 0 ? Vector2(x, z) : k == 1 ? Vector2(z, -x) : k == 2 ? Vector2(-x, -z) : Vector2(-z, x); }
static float Hash(int a, int b, int c) { uint32 h = (uint32)a * 374761393u + (uint32)b * 668265263u + (uint32)c * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }

Interiors::~Interiors() {}

static void Materials()
{
    if (!ResourceGroupManager::getSingleton().resourceGroupExists(ROOM_FILES)) ResourceGroupManager::getSingleton().createResourceGroup(ROOM_FILES);
    if (MaterialManager::getSingleton().getByName("rigit_room")) return;
    MaterialPtr m = MaterialManager::getSingleton().create("rigit_room", ROOM_FILES); m->setReceiveShadows(false); Pass* p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setVertexColourTracking(TVC_DIFFUSE | TVC_AMBIENT);      // light is baked into the colours
    m = MaterialManager::getSingleton().create("rigit_room_hole", ROOM_FILES); m->setReceiveShadows(false); p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setColourWriteEnabled(false); p->setDepthWriteEnabled(true);
    m = MaterialManager::getSingleton().create("rigit_room_glass", ROOM_FILES); m->setReceiveShadows(false); p = m->getTechnique(0)->getPass(0); p->setLightingEnabled(false); p->setVertexColourTracking(TVC_DIFFUSE | TVC_AMBIENT); p->setSceneBlending(SBT_TRANSPARENT_ALPHA); p->setDepthWriteEnabled(false); p->setCullingMode(CULL_NONE);
}

void Interiors::Load(std::string const& group)
{
    this->Clear(); m_up = m_hollow = -1; m_buildings.clear(); m_units.clear(); m_plans.clear(); m_pieces.clear(); m_grid.clear(); m_solids.clear(); m_walls.clear(); m_colours.clear(); m_surfaces.clear(); m_kinds.clear(); m_names.clear(); m_unit_building.clear();
    if (!ResourceGroupManager::getSingleton().resourceExists(group, "rigit_rooms.bin")) return;
    try
    {
        DataStreamPtr s = ResourceGroupManager::getSingleton().openResource("rigit_rooms.bin", group); std::vector<char> d(s->size()); if (s->read(d.data(), d.size()) != d.size()) throw std::runtime_error("cut short");
        size_t at = 0; auto take = [&](void* to, size_t n) { if (at + n > d.size()) throw std::runtime_error("cut short"); std::memcpy(to, &d[at], n); at += n; };
        auto u8 = [&]() { uint8 v; take(&v, 1); return v; }; auto u16 = [&]() { uint16 v; take(&v, 2); return v; }; auto u32 = [&]() { uint32 v; take(&v, 4); return v; }; auto f32 = [&]() { float v; take(&v, 4); return v; };
        auto text = [&]() { std::string t(u8(), ' '); if (!t.empty()) take(&t[0], t.size()); return t; };
        char tag[4]; take(tag, 4); if (std::memcmp(tag, "RIRM", 4) != 0 || u32() != 1) throw std::runtime_error("unknown version");
        m_colours.resize(u8()); for (Colour& c : m_colours) { c.r = u8() / 255.f; c.g = u8() / 255.f; c.b = u8() / 255.f; c.glow = u8() != 0; }
        m_surfaces.resize(u8()); for (Surface& f : m_surfaces) { float v[6]; for (float& q : v) q = u8() / 255.f; f.a = Vector3(v[0], v[1], v[2]); f.b = Vector3(v[3], v[4], v[5]); f.pattern = u8(); }
        m_pieces.resize(u16()); for (Piece& p : m_pieces) { p.q.resize(u16()); for (PieceQuad& q : p.q) { q.colour = u8(); take(q.p.data(), 24); } p.hit.resize(u8()); for (Box16& h : p.hit) take(h.data(), 12); }
        m_kinds.resize(u8()); for (std::string& t : m_kinds) t = text(); m_names.resize(u16()); for (std::string& t : m_names) t = text();
        m_plans.resize(u32());
        for (Plan& p : m_plans)
        {
            p.kind = u8(); p.q.resize(u16()); for (Rect& r : p.q) { r.way = u8(); r.surface = u8(); take(r.v.data(), 10); }
            p.box.resize(u16()); for (Box16& b : p.box) take(b.data(), 12); p.props.resize(u16()); for (Prop& q : p.props) { q.piece = u8(); q.turn = u8(); take(&q.x, 2); take(&q.z, 2); }
            p.lamps.resize(u8()); for (auto& l : p.lamps) take(l.data(), 6); p.open.resize(u8()); for (Opening& o : p.open) { o.kind = u8(); o.side = u8(); o.var = u8(); take(&o.c, 2); take(&o.w, 2); take(&o.y0, 2); take(&o.y1, 2); take(&o.plane, 2); take(&o.inner, 2); }
            p.pts.resize(u8()); for (Point& q : p.pts) { q.what = u8(); q.turn = u8(); take(&q.x, 2); take(&q.z, 2); } p.rooms.resize(u8()); for (auto& r : p.rooms) take(r.data(), 10);
        }
        m_buildings.resize(u32());
        for (Building& b : m_buildings) { b.at.x = f32(); b.at.y = f32(); b.at.z = f32(); b.ex.x = f32(); b.ex.y = f32(); b.first = u32(); b.count = u8(); b.solids.resize(u8()); for (Vector2& v : b.solids) { v.x = f32(); v.y = f32(); } b.rest.resize(u16()); for (Box16& r : b.rest) take(r.data(), 12); }
        m_units.resize(u32()); for (Unit& u : m_units) { u.plan = u16(); u.name = u16(); u.x = f32(); u.y = f32(); u.z = f32(); if (u.plan >= m_plans.size()) throw std::runtime_error("bad plan"); }
        m_unit_building.assign(m_units.size(), 0);
        for (uint32 i = 0; i < m_buildings.size(); i++) { Building const& b = m_buildings[i]; if (b.first + b.count > m_units.size()) throw std::runtime_error("bad building"); for (int k = 0; k < b.count; k++) m_unit_building[b.first + k] = i; const Unit& u = m_units[b.first + b.count / 2]; const Vector3 w = this->World(b, u.x, 0.f, u.z); m_grid[CellOf(w.x, w.z)].push_back(i); }
        if (at < d.size()) for (Piece& p : m_pieces) p.name = text();
        for (Piece& p : m_pieces) for (PieceQuad const& q : p.q) for (int i = 0; i < 4; i++) p.size.merge(Vector3(q.p[i * 3], q.p[i * 3 + 1], q.p[i * 3 + 2]) * .001f);
        Materials(); LOG("[RigIt|Rooms] " + TOSTRING(m_buildings.size()) + " buildings to walk into, " + TOSTRING(m_units.size()) + " rooms, " + TOSTRING(m_plans.size()) + " plans");
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|Rooms] ") + e.what()); m_buildings.clear(); m_units.clear(); m_grid.clear(); }
}

void Interiors::Clear()
{
    for (auto& l : m_live) this->Sleep(*l);
    m_live.clear();
}

Interiors::Live* Interiors::Find(int building) { for (auto& l : m_live) if (l->building == building) return l.get(); return nullptr; }

bool Interiors::Inside(Building const&, Unit const& u, Vector3 const& p, float m) const
{
    for (auto const& r : m_plans[u.plan].rooms) if (p.x > u.x + r[0] * .01f - m && p.x < u.x + r[1] * .01f + m && p.z > u.z + r[2] * .01f - m && p.z < u.z + r[3] * .01f + m && p.y > u.y - .6f && p.y < u.y + r[4] * .01f + .4f) return true;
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
        if (l.building == m_up) for (Opening const& o : m_plans[m_units[b.first].plan].open) if (o.kind == WINDOW) { Unit const& u = m_units[b.first]; const float a = u.x + (o.c - o.w * .5f) * .01f, e = u.x + (o.c + o.w * .5f) * .01f, p0 = u.z + std::min(o.plane, o.inner) * .01f, p1 = u.z + std::max(o.plane, o.inner) * .01f; w.push_back(this->AddBox(b, a, e, u.y, u.y + o.y1 * .01f, p0, p1)); }      // nobody falls out of a window up there
        for (int k = 0; k < b.count; k++)
        {
            Unit const& u = m_units[b.first + k]; Plan const& p = m_plans[u.plan];
            for (Box16 const& q : p.box) add(q, u.x, u.y, u.z);
            for (Prop const& r : p.props) for (Box16 const& h : m_pieces[r.piece].hit) { const Vector2 a = Turned(r.turn, h[0] * .001f, h[4] * .001f), e = Turned(r.turn, h[1] * .001f, h[5] * .001f); const float x = u.x + r.x * .01f, z = u.z + r.z * .01f; w.push_back(this->AddBox(b, x + std::min(a.x, e.x), x + std::max(a.x, e.x), u.y + h[2] * .001f, u.y + h[3] * .001f, z + std::min(a.y, e.y), z + std::max(a.y, e.y))); }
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
    ManualObject* m; std::vector<Vector3> const* lamps = nullptr; bool lit = true; float reach = 9.f;
    float Light(Vector3 const& p, Vector3 const& n) const
    {
        if (!lit) return 1.f; float l = .47f + .05f * n.y; if (!lamps) return l + .35f;
        for (Vector3 const& q : *lamps) { const Vector3 d = q - p; const float r2 = d.squaredLength(), r = std::sqrt(r2); l += .62f * std::max(0.f, .25f + .75f * d.dotProduct(n) / std::max(.1f, r)) / (1.f + r2 / reach); }
        return std::min(1.12f, l);
    }
    void Quad(Vector3 const& a, Vector3 const& b, Vector3 const& c, Vector3 const& d, Vector3 const& col, float alpha = 1.f)
    {
        Vector3 n = (b - a).crossProduct(c - a); if (n.squaredLength() < 1e-10f) n = (c - a).crossProduct(d - a); n.normalise(); const uint32 k = (uint32)m->getCurrentVertexCount();
        for (Vector3 const* v : { &a, &b, &c, &d }) { const float l = this->Light(*v, n); m->position(*v); m->colour(std::min(1.f, col.x * l), std::min(1.f, col.y * l), std::min(1.f, col.z * l), alpha); }
        m->quad(k, k + 1, k + 2, k + 3);
    }
    void Box(float x0, float x1, float y0, float y1, float z0, float z1, Vector3 const& c)
    {
        this->Quad({ x1, y0, z1 }, { x1, y0, z0 }, { x1, y1, z0 }, { x1, y1, z1 }, c); this->Quad({ x0, y0, z0 }, { x0, y0, z1 }, { x0, y1, z1 }, { x0, y1, z0 }, c); this->Quad({ x0, y0, z1 }, { x1, y0, z1 }, { x1, y1, z1 }, { x0, y1, z1 }, c); this->Quad({ x1, y0, z0 }, { x0, y0, z0 }, { x0, y1, z0 }, { x1, y1, z0 }, c); this->Quad({ x0, y1, z1 }, { x1, y1, z1 }, { x1, y1, z0 }, { x0, y1, z0 }, c); this->Quad({ x0, y0, z0 }, { x1, y0, z0 }, { x1, y0, z1 }, { x0, y0, z1 }, c);
    }
};

} // namespace

void Interiors::Model(Live& l, LiveUnit& lu)
{
    const auto t0 = std::chrono::steady_clock::now(); Building const& b = m_buildings[l.building]; Unit const& u = m_units[lu.unit]; Plan const& p = m_plans[u.plan]; const Vector3 o(u.x, u.y, u.z);
    lu.built = true; SceneManager* sm = App::GetGfxScene()->GetSceneManager(); lu.node = l.root->createChildSceneNode();
    // lamps, room by room: walls stop the light
    std::vector<std::vector<Vector3>> lamps(p.rooms.size()); auto room = [&](float x, float z) { for (size_t i = 0; i < p.rooms.size(); i++) if (x >= p.rooms[i][0] * .01f && x <= p.rooms[i][1] * .01f && z >= p.rooms[i][2] * .01f && z <= p.rooms[i][3] * .01f) return (int)i; return -1; };
    for (auto const& q : p.lamps) { const int r = room(q[0] * .01f, q[2] * .01f); if (r >= 0) lamps[r].push_back(o + Vector3(q[0] * .01f, q[1] * .01f - .35f, q[2] * .01f)); }
    lu.room = sm->createManualObject("rigit_room_" + TOSTRING(m_named++)); lu.room->setCastShadows(false); lu.room->setRenderQueueGroup(QUEUE_ROOM); size_t n = 4000; for (Prop const& r : p.props) n += m_pieces[r.piece].q.size() * 4; lu.room->estimateVertexCount(n); lu.room->estimateIndexCount(n * 3 / 2);
    Painter g; g.m = lu.room; for (auto const& r : p.rooms) g.reach = std::max(g.reach, r[4] * r[4] * .0001f * 1.7f); lu.room->begin("rigit_room", RenderOperation::OT_TRIANGLE_LIST);
    static const Vector3 N[6] = { { 1, 0, 0 }, { -1, 0, 0 }, { 0, 1, 0 }, { 0, -1, 0 }, { 0, 0, 1 }, { 0, 0, -1 } };
    int serial = 0;
    for (Rect const& r : p.q)
    {
        serial++; const float pl = r.v[0] * .01f, a0 = r.v[1] * .01f, a1 = r.v[2] * .01f, b0 = r.v[3] * .01f, b1 = r.v[4] * .01f, W = a1 - a0, H = b1 - b0; if (W < .004f || H < .004f) continue; Surface const& s = m_surfaces[r.surface]; const bool flat = r.way == 2 || r.way == 3;
        const float ma = (a0 + a1) * .5f, mb = (b0 + b1) * .5f; Vector3 mid = r.way < 2 ? Vector3(pl, mb, ma) : flat ? Vector3(ma, pl, mb) : Vector3(ma, mb, pl); const Vector3 in = mid + N[r.way] * .05f; const int k = room(in.x, in.z); g.lamps = k >= 0 ? &lamps[k] : nullptr;
        // cells: what the pattern asks for, and small enough for the light to look right
        float du = 1.2f, dv = 1.0f; const float area = W * H; bool longwise = W >= H;
        if (s.pattern == 1) { if (flat) { du = longwise ? 2.4f : .20f; dv = longwise ? .20f : 2.4f; if (area > 120.f) (longwise ? dv : du) = .5f; } else { du = area > 60.f ? .6f : .22f; dv = 1.3f; } }
        else if (s.pattern == 2) du = dv = area > 150.f ? 1.f : .5f; else if (s.pattern == 3) du = dv = area > 300.f ? 2.f : .9f; else if (s.pattern == 4) { du = area > 150.f ? 2.f : 1.f; dv = area > 150.f ? .5f : .25f; } else if (area > 200.f) { du = 3.f; dv = 2.5f; }
        const int nu = std::max(1, (int)std::ceil(W / du - .02f)), nv = std::max(1, (int)std::ceil(H / dv - .02f));
        for (int i = 0; i < nu; i++) for (int j = 0; j < nv; j++)
        {
            float u0 = a0 + W * i / nu, u1 = a0 + W * (i + 1) / nu, v0 = b0 + H * j / nv, v1 = b0 + H * (j + 1) / nv; Vector3 c = s.a;
            if (s.pattern == 1) c = Math::lerp(s.a, s.b, Hash(i, j, serial)); else if (s.pattern == 2) c = (i + j) & 1 ? s.b : s.a; else if (s.pattern) c = Math::lerp(s.a, s.b, Hash(i, j, serial));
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
            g.Quad(o + q[0], o + q[1], o + q[2], o + q[3], c);
        }
    }
    for (Prop const& r : p.props)
    {
        const float x = r.x * .01f, z = r.z * .01f; const int k = room(x + (r.turn == 1 ? .1f : r.turn == 3 ? -.1f : 0.f), z + (r.turn == 0 ? .1f : r.turn == 2 ? -.1f : 0.f)); g.lamps = k >= 0 ? &lamps[k] : nullptr;
        for (PieceQuad const& q : m_pieces[r.piece].q)
        {
            Vector3 v[4]; for (int i = 0; i < 4; i++) { const Vector2 t = Turned(r.turn, q.p[i * 3] * .001f, q.p[i * 3 + 2] * .001f); v[i] = o + Vector3(x + t.x, q.p[i * 3 + 1] * .001f, z + t.y); }
            Colour const& c = m_colours[q.colour]; g.lit = !c.glow; g.Quad(v[0], v[1], v[2], v[3], Vector3(c.r, c.g, c.b));
        }
    }
    g.lit = false; for (auto const& q : p.lamps) { const float x = o.x + q[0] * .01f, y = o.y + q[1] * .01f + .10f, z = o.z + q[2] * .01f; const Vector3 c(1.f, .97f, .86f); g.Box(x - .55f, x + .55f, y - .06f, y, z - .10f, z + .10f, c); }
    g.lit = true; lu.room->end(); lu.node->attachObject(lu.room); this->ModelDoors(l, lu); m_modelled++; m_model_ms += std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - t0).count();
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
            if (l.open) for (LooseItemPtr& q : items) if (!q->isRemoved() && q->getPosition().squaredDistance(b.at) < 60.f * 60.f) { const Vector3 v = this->Local(b, q->getPosition()); for (LiveUnit& u : l.units) { const bool here = this->Inside(b, m_units[u.unit], v, 0.f); if (here) left = true; home[q.GetRef()] |= here; } }
            if (l.building == m_hollow) {} else if (in || door < OPEN_AT || l.building == m_up) this->Open(l, true); else if (door > SHUT_AT && !left) this->Open(l, false);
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
    // who can see what
    m_look_t -= dt; const bool look = m_look_t <= 0.f; if (look) m_look_t = .12f; int modelled = 0;
    for (auto& l : m_live)
    {
        Building const& b = m_buildings[l->building]; const Vector3 pe = this->Local(b, eye), pm = this->Local(b, feet);
        for (LiveUnit& u : l->units)
        {
            Unit const& q = m_units[u.unit]; const bool eye_in = this->Inside(b, q, pe, .12f), in = eye_in || this->Inside(b, q, pm, .1f); bool see = in;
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
std::string Interiors::SeenThing(int room, Vector3 const& person, Vector3 const& eye, Vector3 const& dir, float reach) const
{
    if (room < 0 || room >= (int)m_units.size()) return ""; Unit const& u = m_units[room]; Building const& b = m_buildings[m_unit_building[room]]; Plan const& pl = m_plans[u.plan]; const Vector3 o(u.x, u.y, u.z), e = this->Local(b, eye) - o, d = this->Local(b, eye + dir) - o - e; const Ray ray(e, d); float best = 9.f; std::string got;
    for (Prop const& r : pl.props)
    {
        Piece const& p = m_pieces[r.piece]; if (!p.size.isFinite() || p.name.compare(0, 3, "rug") == 0) continue; const Vector3 lo = p.size.getMinimum(), hi = p.size.getMaximum(); const Vector2 a = Turned(r.turn, lo.x, lo.z), c = Turned(r.turn, hi.x, hi.z);
        const AxisAlignedBox box(r.x * .01f + std::min(a.x, c.x) - .03f, lo.y - .03f, r.z * .01f + std::min(a.y, c.y) - .03f, r.x * .01f + std::max(a.x, c.x) + .03f, hi.y + .03f, r.z * .01f + std::max(a.y, c.y) + .03f);
        const auto h = Math::intersects(ray, box); if (!h.first || h.second >= best) continue; Vector3 to = ray.getPoint(h.second) - (this->Local(b, person) - o); to.y = 0.f; if (to.length() > reach) { if (h.second > 0.f) { best = h.second; got = ""; } continue; } best = h.second; got = p.name;
    }
    for (Box16 const& w : pl.box) { const auto h = Math::intersects(ray, AxisAlignedBox(w[0] * .01f, w[2] * .01f, w[4] * .01f, w[1] * .01f, w[3] * .01f, w[5] * .01f)); if (h.first && h.second > .05f && h.second < best - .10f) return ""; }      // a wall in between
    return got;
}
bool Interiors::IsDoorOpen(int k) const { Door const* d = this->FindDoor(k); return d && d->open; }
void Interiors::SetDoor(int k, bool open) { if (Door* d = const_cast<Door*>(this->FindDoor(k))) d->open = open; }
Vector3 Interiors::DoorAt(int k) const { Door const* d = this->FindDoor(k); return d ? d->at : Vector3::ZERO; }
int Interiors::DoorKindOf(int k) const { Door const* d = this->FindDoor(k); return d ? d->o.kind : 0; }
int Interiors::RoomOf(int k) const { Door const* d = this->FindDoor(k); return d ? d->unit : -1; }
int Interiors::RoomAt(Vector3 const& at) const { for (auto& l : m_live) { Building const& b = m_buildings[l->building]; const Vector3 p = this->Local(b, at); for (LiveUnit const& u : l->units) if (this->Inside(b, m_units[u.unit], p, .05f)) return u.unit; } return -1; }
std::string Interiors::KindOf(int r) const { return r < 0 || r >= (int)m_units.size() ? "" : m_kinds[m_plans[m_units[r].plan].kind]; }
std::string Interiors::NameOf(int r) const { return r < 0 || r >= (int)m_units.size() ? "" : m_names[m_units[r].name]; }
Vector3 Interiors::PointOf(int r, std::string const& what) const
{
    if (r < 0 || r >= (int)m_units.size()) return Vector3::ZERO; Unit const& u = m_units[r];
    for (Point const& p : m_plans[u.plan].pts) if (what == WHAT[p.what]) return this->World(m_buildings[m_unit_building[r]], u.x + p.x * .01f, u.y, u.z + p.z * .01f);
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

/// Puts an apartment into an upper floor of a house. side: 0 front, 1 to 3 on round; along: metres from the middle of that side; y: its floor above the street. The house around it goes hollow until LeaveUpstairs()
int Interiors::OpenUpstairs(int lobby, std::string const& kind, int variant, int side, float along, float y)
{
    App::GetGameContext()->GetActorManager()->SyncWithSimThread(); this->LeaveUpstairs(); float x0, x1, z0, z1, top; if (!this->Block(lobby, x0, x1, z0, z1, top)) return -1; std::vector<int> plans; for (int i = 0; i < (int)m_plans.size(); i++) if (m_kinds[m_plans[i].kind] == kind) plans.push_back(i); if (plans.empty()) return -1;
    const int home = (int)m_unit_building[lobby]; Live* l = this->Find(home); if (!l) { this->Wake(home); l = m_live.back().get(); } if (!l->open) this->Open(*l, true);
    Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions(); for (int i : l->walls) c->setCollisionBoxEnabled(i, false); m_hollow = home;
    Building const h = m_buildings[home]; Building b; const float mx = (x0 + x1) * .5f, mz = (z0 + z1) * .5f; float px = mx, pz = z0, ix = 0.f, iz = 1.f;                 // a point of that side, and the way in from there
    if (side == 0) px = mx - along; else if (side == 1) { px = x1; pz = mz - along; ix = -1.f; iz = 0.f; } else if (side == 2) { px = mx + along; pz = z1; iz = -1.f; } else { px = x0; pz = mz + along; ix = 1.f; iz = 0.f; }
    b.at = this->World(h, px, y, pz); const Vector2 in(ix * h.ex.x - iz * h.ex.y, ix * h.ex.y + iz * h.ex.x); b.ex = Vector2(in.y, -in.x); b.first = (uint32)m_units.size(); b.count = 1;
    Unit u; u.plan = (uint16)plans[variant % plans.size()]; u.name = m_units[lobby].name; u.x = u.y = u.z = 0.f;
    for (auto const& r : m_plans[u.plan].rooms) { Box16 q; q[0] = r[0] - 14; q[1] = r[1] + 14; q[2] = -40; q[3] = 0; q[4] = r[2] - 25; q[5] = r[3] + 14; b.rest.push_back(q); q[2] = r[4]; q[3] = r[4] + 40; b.rest.push_back(q); }
    m_units.push_back(u); m_buildings.push_back(b); m_unit_building.push_back((uint32)m_buildings.size() - 1); m_up = (int)m_buildings.size() - 1; this->Wake(m_up); Live& up = *m_live.back(); this->Open(up, true); this->Model(up, up.units[0]); up.units[0].shown = true;
    if (std::getenv("RIGIT_ROOMS_LOG")) LOG("[RigIt|Rooms] upstairs: building " + TOSTRING(m_up) + " at " + TOSTRING(b.at) + ", walls " + TOSTRING(up.walls.size()) + ", hollow " + TOSTRING(m_hollow) + " with " + TOSTRING(l->walls.size()));
    return (int)b.first;
}

void Interiors::LeaveUpstairs()
{
    if (m_up < 0) return; App::GetGameContext()->GetActorManager()->SyncWithSimThread(); Collisions* c = App::GetGameContext()->GetTerrain()->GetCollisions();
    for (size_t i = 0; i < m_live.size(); i++) if (m_live[i]->building == m_up) { this->Sleep(*m_live[i]); m_live.erase(m_live.begin() + i); break; }
    m_walls.erase(m_up); m_units.pop_back(); m_buildings.pop_back(); m_unit_building.pop_back(); m_up = -1;
    if (Live* l = this->Find(m_hollow)) { for (int i : l->walls) c->setCollisionBoxEnabled(i, true); for (Door& d : l->doors) if (d.box >= 0) c->setCollisionBoxEnabled(d.box, d.pos < .5f); } m_hollow = -1;
}
