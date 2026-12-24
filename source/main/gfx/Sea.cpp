/*
    Rig It, based on Rigs of Rods
    Copyright 2026 Matt-RS6 and contributors. GNU General Public License version 3 or later.
*/

#include "Sea.h"

#include "Application.h"

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <unordered_map>

using namespace Ogre;
using namespace RoR;

static const float STEP = 32.f;                                         // the net moves in steps every ring can follow
static const float EDGE = 768.f, HORIZON = 32768.f;

Sea::Sea(SceneManager* sm, Wavefield* waves, float level, bool mirror): m_scene(sm), m_waves(waves), m_level(level)
{
    m_node = sm->getRootSceneNode()->createChildSceneNode("rigit_ocean"); const std::string look = mirror ? "rigit_ocean_mirror" : "rigit_ocean"; m_program = look;
    this->AddRing(m_near, 2.f, 0.f, 80.f, 0.f); this->AddRing(m_near, 4.f, 80.f, 192.f, 2.f); this->AddRing(m_near, 8.f, 192.f, 384.f, 4.f); this->AddRing(m_near, 16.f, 384.f, EDGE, 8.f);
    this->AddRing(m_far, 128.f, EDGE, 1536.f, 0.f); this->AddRing(m_far, 512.f, 1536.f, 4096.f, 128.f); this->AddRing(m_far, 4096.f, 4096.f, HORIZON, 512.f);
    this->Build(m_near, "rigit_ocean_near", look); this->Build(m_far, "rigit_ocean_far", look);
}

Sea::~Sea()
{
    for (Net* n : { &m_near, &m_far }) { if (n->entity) m_scene->destroyEntity(n->entity); n->shore.reset(); MeshManager::getSingleton().remove(n->name, ResourceGroupManager::DEFAULT_RESOURCE_GROUP_NAME); }
    if (m_node) m_scene->destroySceneNode(m_node);
}

void Sea::AddRing(Net& n, float cell, float inner, float outer, float finer) const
{
    const int N = (int)std::lround(2.f * outer / cell), HOLE = (int)std::lround(inner / cell), every = std::max(1, (int)std::lround(STEP / cell)), split = finer > 0.f ? (int)std::lround(cell / finer) : 1;
    std::unordered_map<int, unsigned> seen; const int W = N * split + 1;
    // a point by its place on the finer lattice; a little out of line, the same way every STEP, but not where rings meet
    auto point = [&](int i, int k) -> unsigned
    {
        auto f = seen.find(k * W + i); if (f != seen.end()) return f->second;
        Vector2 p(-outer + i * cell / split, -outer + k * cell / split);
        if (i % split == 0 && k % split == 0 && cell <= 16.f)
        {
            const int a = i / split, b = k / split, ha = std::abs(a - N / 2), hb = std::abs(b - N / 2); const bool rim = a == 0 || b == 0 || a == N || b == N || (HOLE > 0 && std::max(ha, hb) == HOLE);
            if (!rim) { unsigned h = (unsigned)(a % every) * 73856093u ^ (unsigned)(b % every) * 19349663u ^ (unsigned)(cell * 7.f) * 83492791u; h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; p.x += ((h & 1023) / 1023.f - .5f) * .52f * cell; p.y += (((h >> 10) & 1023) / 1023.f - .5f) * .52f * cell; }
        }
        n.at.push_back(p); return seen[k * W + i] = (unsigned)n.at.size() - 1;
    };
    for (int k = 0; k < N; k++) for (int i = 0; i < N; i++)
    {
        if (HOLE > 0 && i >= N / 2 - HOLE && i < N / 2 + HOLE && k >= N / 2 - HOLE && k < N / 2 + HOLE) continue;
        // corners in turn; a side that touches the hole gets the finer ring's points in between
        const int c[4][2] = { { i, k }, { i, k + 1 }, { i + 1, k + 1 }, { i + 1, k } }; int side = -1; const bool ii = i >= N / 2 - HOLE && i < N / 2 + HOLE, kk = k >= N / 2 - HOLE && k < N / 2 + HOLE;
        if (HOLE > 0 && split > 1) { if (kk && i == N / 2 + HOLE) side = 0; else if (ii && k == N / 2 - HOLE - 1) side = 1; else if (kk && i == N / 2 - HOLE - 1) side = 2; else if (ii && k == N / 2 + HOLE) side = 3; }
        std::vector<unsigned> v; const int first = side >= 0 ? (side + 2) % 4 : (i + k) & 1; // the fan starts across from the divided side
        for (int q = 0; q < 4; q++)
        {
            const int e = (first + q) % 4, g = (e + 1) % 4; v.push_back(point(c[e][0] * split, c[e][1] * split));
            if (e == side) for (int m = 1; m < split; m++) v.push_back(point(c[e][0] * split + (c[g][0] - c[e][0]) * m, c[e][1] * split + (c[g][1] - c[e][1]) * m));
        }
        for (size_t q = 1; q + 1 < v.size(); q++) { n.corner.push_back(v[0]); n.corner.push_back(v[q]); n.corner.push_back(v[q + 1]); }
    }
}

void Sea::Build(Net& n, std::string const& name, std::string const& material)
{
    n.name = name; MeshPtr mesh = MeshManager::getSingleton().createManual(name, ResourceGroupManager::DEFAULT_RESOURCE_GROUP_NAME); SubMesh* sub = mesh->createSubMesh(); sub->useSharedVertices = false; sub->operationType = RenderOperation::OT_TRIANGLE_LIST;
    sub->vertexData = OGRE_NEW VertexData(); VertexData* d = sub->vertexData; d->vertexCount = n.corner.size(); VertexDeclaration* l = d->vertexDeclaration;
    l->addElement(0, 0, VET_FLOAT3, VES_POSITION); l->addElement(0, 12, VET_FLOAT4, VES_TEXTURE_COORDINATES, 0); l->addElement(1, 0, VET_FLOAT2, VES_TEXTURE_COORDINATES, 1);
    HardwareVertexBufferSharedPtr b = HardwareBufferManager::getSingleton().createVertexBuffer(28, d->vertexCount, HardwareBuffer::HBU_STATIC_WRITE_ONLY); float* f = static_cast<float*>(b->lock(HardwareBuffer::HBL_DISCARD));
    for (size_t i = 0; i < n.corner.size(); i++)
    {
        const size_t t = i - i % 3; const Vector2 p = n.at[n.corner[i]], q = n.at[n.corner[t + (i + 1) % 3]], r = n.at[n.corner[t + (i + 2) % 3]];
        *f++ = p.x; *f++ = 0.f; *f++ = p.y; *f++ = q.x - p.x; *f++ = q.y - p.y; *f++ = r.x - p.x; *f++ = r.y - p.y;
    }
    b->unlock(); d->vertexBufferBinding->setBinding(0, b);
    n.shore = HardwareBufferManager::getSingleton().createVertexBuffer(8, d->vertexCount, HardwareBuffer::HBU_DYNAMIC_WRITE_ONLY_DISCARDABLE); d->vertexBufferBinding->setBinding(1, n.shore);
    mesh->_setBounds(AxisAlignedBox(-HORIZON, -3.f, -HORIZON, HORIZON, 3.f, HORIZON)); mesh->_setBoundingSphereRadius(HORIZON * 1.5f); mesh->load();
    n.entity = m_scene->createEntity(name, name); n.entity->setMaterialName(material); n.entity->setCastShadows(false); m_node->attachObject(n.entity);
}

void Sea::Learn(Net& n)
{
    std::vector<Vector2> s(n.at.size()); const float edge = EDGE - 2.f;
    for (size_t i = 0; i < n.at.size(); i++)
    {
        const float x = m_mid.x + n.at[i].x, z = m_mid.y + n.at[i].y, deep = m_level - m_waves->GroundAt(x, z); s[i].y = deep; // on dry land: below zero, how far above the water
        const bool calm = deep < -4.f || std::max(std::abs(n.at[i].x), std::abs(n.at[i].y)) > edge; s[i].x = calm ? 0.f : m_waves->GetWaveHeight(Vec3(x, m_level, z));
    }
    float* f = static_cast<float*>(n.shore->lock(HardwareBuffer::HBL_DISCARD)); for (unsigned c : n.corner) { *f++ = s[c].x; *f++ = s[c].y; } n.shore->unlock();
}

void Sea::Update(Vector3 const& eye, float level)
{
    const Vector2 mid(std::floor(eye.x / STEP + .5f) * STEP, std::floor(eye.z / STEP + .5f) * STEP);
    if (mid != m_mid || level != m_level || ++m_age > 1200) // now and then anyway: a graphics card may forget
    {
        m_age = 0; static const bool timed = std::getenv("RIGIT_COUNT") != nullptr; const auto from = std::chrono::steady_clock::now();
        m_mid = mid; m_level = level; m_node->setPosition(mid.x, level, mid.y); const bool wet = m_waves->WaterNear(mid.x, mid.y);
        if (wet) this->Learn(m_near); this->Learn(m_far); m_wet = wet; m_near.entity->setVisible(m_visible && wet);
        if (timed) LOG("[RigIt] sea: " + TOSTRING((std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - from).count())) + " ms, " + TOSTRING(m_near.corner.size() / 3) + " triangles");
    }
    // where each train of waves is right now, seen from the middle of the net: big numbers stay here, the card gets small ones
    const std::vector<Wavefield::Train> trains = m_waves->GetTrains(); float dx[4] = {}, dz[4] = {}, k[4] = {}, a[4] = {}, ph[4] = {}; const bool on = App::gfx_water_waves->getBool() && App::mp_state->getEnum<MpState>() != MpState::CONNECTED;
    for (size_t i = 0; i < trains.size() && i < 4; i++)
    {
        const Wavefield::Train& t = trains[i]; dx[i] = t.sin; dz[i] = t.cos; k[i] = Math::TWO_PI / t.length; a[i] = on ? t.amplitude : 0.f;
        const double p = ((double)m_waves->GetTime() * t.speed + (double)t.sin * mid.x + (double)t.cos * mid.y) / t.length; ph[i] = (float)((p - std::floor(p)) * 6.283185307179586);
    }
    auto tell = [&](MaterialPtr const& m)
    {
        Technique* q = m ? m->getBestTechnique() : nullptr; if (!q || q->getNumPasses() == 0 || !q->getPass(0)->hasVertexProgram()) return; GpuProgramParametersSharedPtr g = q->getPass(0)->getVertexProgramParameters(); g->setIgnoreMissingParams(true);
        g->setNamedConstant("dirX", Vector4(dx)); g->setNamedConstant("dirZ", Vector4(dz)); g->setNamedConstant("freq", Vector4(k)); g->setNamedConstant("height", Vector4(a)); g->setNamedConstant("phase", Vector4(ph));
    };
    tell(m_near.entity->getSubEntity(0)->getMaterial()); tell(m_far.entity->getSubEntity(0)->getMaterial());
    // a lake is a mesh of the map that stays where it is
    for (size_t i = 0; i < trains.size() && i < 4; i++) { const double p = (double)m_waves->GetTime() * trains[i].speed / trains[i].length; ph[i] = (float)((p - std::floor(p)) * 6.283185307179586); }
    tell(MaterialManager::getSingleton().getByName("rigit_lake"));
}

void Sea::SetVisible(bool on) { m_visible = on; if (m_near.entity) m_near.entity->setVisible(on && m_wet); if (m_far.entity) m_far.entity->setVisible(on); }
