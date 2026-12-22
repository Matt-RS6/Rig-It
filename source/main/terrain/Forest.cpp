/*
    This source file is part of Rig It, based on Rigs of Rods.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

#include "Forest.h"

#include "Application.h"
#include "Collisions.h"
#include "GfxScene.h"
#include "Terrain.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <functional>
#include <fmt/format.h>

using namespace Ogre;
using namespace RoR;

namespace {

const float FULL_IN = 340.f, FULL_OUT = 420.f;      // metres to the middle of the tile: full shapes appear and go
const float PLAIN_FAR = 3000.f, PLAIN_SLACK = 300.f;

/// Small random numbers of our own, so everybody gets the same woods
struct Dice
{
    uint64_t s;
    explicit Dice(uint64_t seed): s(seed * 0x9E3779B97F4A7C15ull + 0x632BE59BD9B4E019ull) { this->Next(); }
    uint64_t Next() { s += 0x9E3779B97F4A7C15ull; uint64_t z = s; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
    float Unit() { return (this->Next() >> 40) / 16777216.f; }
};

} // namespace

Forest::Forest(Terrain* terrain): m_terrain(terrain) {}

Forest::~Forest()
{
    for (Tile& t : m_tiles)
    {
        this->Drop(t.full); this->Drop(t.plain);
        if (t.node) { App::GetGfxScene()->GetSceneManager()->destroySceneNode(t.node); t.node = nullptr; }
    }
}

void Forest::Drop(ManualObject*& object)
{
    if (!object) return;
    object->detachFromParent();
    App::GetGfxScene()->GetSceneManager()->destroyManualObject(object);
    object = nullptr;
}

Forest::Shape Forest::ReadShape(MeshPtr const& mesh)
{
    Shape shape;
    for (unsigned short s = 0; s < mesh->getNumSubMeshes(); s++)
    {
        SubMesh* sub = mesh->getSubMesh(s);
        VertexData* vd = sub->useSharedVertices ? mesh->sharedVertexData : sub->vertexData;
        IndexData* id = sub->indexData;
        if (!vd || !id || !id->indexBuffer) continue;
        const uint32 base = (uint32)shape.pos.size();
        auto read = [&](VertexElementSemantic what, std::function<void(float*)> const& store)
        {
            const VertexElement* e = vd->vertexDeclaration->findElementBySemantic(what);
            if (!e) { for (size_t i = 0; i < vd->vertexCount; i++) { float zero[3] = {0, 1, 0}; store(zero); } return; }
            HardwareVertexBufferSharedPtr buf = vd->vertexBufferBinding->getBuffer(e->getSource());
            unsigned char* p = static_cast<unsigned char*>(buf->lock(HardwareBuffer::HBL_READ_ONLY)) + vd->vertexStart * buf->getVertexSize();
            for (size_t i = 0; i < vd->vertexCount; i++, p += buf->getVertexSize()) { float* f; e->baseVertexPointerToElement(p, &f); store(f); }
            buf->unlock();
        };
        read(VES_POSITION, [&](float* f) { shape.pos.push_back(Vector3(f[0], f[1], f[2])); });
        read(VES_NORMAL, [&](float* f) { shape.normal.push_back(Vector3(f[0], f[1], f[2])); });
        read(VES_TEXTURE_COORDINATES, [&](float* f) { shape.uv.push_back(Vector2(f[0], f[1])); });
        HardwareIndexBufferSharedPtr ib = id->indexBuffer;
        void* raw = ib->lock(HardwareBuffer::HBL_READ_ONLY); const bool wide = ib->getType() == HardwareIndexBuffer::IT_32BIT;
        for (size_t i = id->indexStart; i < id->indexStart + id->indexCount; i++)
        {
            shape.index.push_back(base + (wide ? static_cast<uint32*>(raw)[i] : static_cast<uint16*>(raw)[i]));
        }
        ib->unlock();
    }
    return shape;
}

int Forest::Plant(std::string const& mesh_name, std::string const& density_map, std::string const& collision_mesh,
    float per_cell, float cell, float yaw_from, float yaw_to, float scale_from, float scale_to, float size_x, float size_z, float share)
{
    if (cell <= 0.f || m_kinds.size() > 250) return 0;
    if (m_tiles.empty())
    {
        m_nx = (int)std::ceil(size_x / TILE); m_nz = (int)std::ceil(size_z / TILE); m_tiles.resize(m_nx * m_nz);
        m_scale_from = scale_from; m_scale_to = std::max(scale_to, scale_from + 0.01f);
    }

    Kind kind;
    MeshPtr mesh = MeshManager::getSingleton().load(mesh_name, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME);
    kind.full = ReadShape(mesh); kind.material = mesh->getSubMesh(0)->getMaterialName(); kind.plain = kind.full;
    const std::string far_name = mesh_name.substr(0, mesh_name.rfind('.')) + "_far.mesh";
    if (ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(far_name))
    {
        kind.plain = ReadShape(MeshManager::getSingleton().load(far_name, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME));
    }
    m_kinds.push_back(kind);

    Image map; map.load(density_map, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME);
    const int iw = (int)map.getWidth(), ih = (int)map.getHeight(); const size_t step = PixelUtil::getNumElemBytes(map.getFormat()); const uchar* data = map.getData();
    const int cx = (int)(size_x / cell), cz = (int)(size_z / cell); int planted = 0; m_layer++;
    for (int j = 0; j < cz; j++)
    {
        const int py = std::min(ih - 1, (int)((j + 0.5f) * cell / size_z * ih));
        for (int i = 0; i < cx; i++)
        {
            const int d = data[((size_t)py * iw + std::min(iw - 1, (int)((i + 0.5f) * cell / size_x * iw))) * step];
            if (d == 0) continue;
            Dice dice(((uint64_t)m_layer << 48) ^ ((uint64_t)j << 24) ^ (uint64_t)i);
            int n = (int)(per_cell * (d / 255.f) * share + dice.Unit() * 0.9999f);
            while (n-- > 0)
            {
                Tree t; t.x = (i + dice.Unit()) * cell; t.z = (j + dice.Unit()) * cell; t.kind = (uint8)(m_kinds.size() - 1);
                const float scale = scale_from + (scale_to - scale_from) * dice.Unit(), yaw = yaw_from + (yaw_to - yaw_from) * dice.Unit();
                t.scale = (uint8)Math::Clamp((scale - m_scale_from) / (m_scale_to - m_scale_from) * 255.f, 0.f, 255.f); t.yaw = (uint8)(std::fmod(yaw, 360.f) / 360.f * 255.f); t.tint = (uint8)(dice.Next() >> 50);
                const int tx = std::min(m_nx - 1, (int)(t.x / TILE)), tz = std::min(m_nz - 1, (int)(t.z / TILE)); m_tiles[tz * m_nx + tx].trees.push_back(t); planted++;
                if (!collision_mesh.empty())
                {
                    m_terrain->GetCollisions()->addCollisionMesh(mesh_name, collision_mesh, Vector3(t.x, m_terrain->getHeightAt(t.x, t.z), t.z), Quaternion(Degree(yaw), Vector3::UNIT_Y), Vector3(scale, scale, scale));
                }
            }
        }
    }
    m_num_trees += planted;
    return planted;
}

ManualObject* Forest::Build(int index, bool full)
{
    Tile& tile = m_tiles[index]; SceneManager* scene = App::GetGfxScene()->GetSceneManager();
    const Vector3 origin((index % m_nx + 0.5f) * TILE, 0.f, (index / m_nx + 0.5f) * TILE);
    if (!tile.node) tile.node = scene->getRootSceneNode()->createChildSceneNode(origin);
    ManualObject* mo = scene->createManualObject(fmt::format("RigIt_forest_{}", m_count++));
    size_t nv = 0, ni = 0; for (Tree const& t : tile.trees) { Shape const& s = full ? m_kinds[t.kind].full : m_kinds[t.kind].plain; nv += s.pos.size(); ni += s.index.size(); }
    mo->estimateVertexCount(nv); mo->estimateIndexCount(ni);
    std::vector<std::string> done;
    for (Kind const& first : m_kinds)               // one section for each material (as a rule all share one)
    {
        if (std::find(done.begin(), done.end(), first.material) != done.end()) continue;
        done.push_back(first.material); uint32 base = 0;
        for (Tree const& t : tile.trees)
        {
            Kind const& kind = m_kinds[t.kind]; if (kind.material != first.material) continue;
            Shape const& s = full ? kind.full : kind.plain; if (s.pos.empty()) continue;
            if (base == 0) mo->begin(first.material, RenderOperation::OT_TRIANGLE_LIST);
            const float k = m_scale_from + (m_scale_to - m_scale_from) * t.scale / 255.f, a = t.yaw / 255.f * Math::TWO_PI, c = std::cos(a), n = std::sin(a);
            const Vector3 foot(t.x - origin.x, m_terrain->getHeightAt(t.x, t.z) - 0.25f, t.z - origin.z);
            const float tint = 0.74f + 0.26f * (t.tint & 63) / 63.f, warm = ((t.tint >> 6) & 3) / 3.f; const ColourValue col(tint * (0.88f + 0.12f * warm), tint, tint * (0.98f - 0.12f * warm));
            for (size_t i = 0; i < s.pos.size(); i++)
            {
                Vector3 const& p = s.pos[i]; Vector3 const& q = s.normal[i];
                mo->position(foot.x + (p.x * c + p.z * n) * k, foot.y + p.y * k, foot.z + (p.z * c - p.x * n) * k); mo->normal(q.x * c + q.z * n, q.y, q.z * c - q.x * n);
                mo->textureCoord(s.uv[i].x, s.uv[i].y); mo->colour(col);
            }
            for (uint32 i : s.index) mo->index(base + i);
            base += (uint32)s.pos.size();
        }
        if (base > 0) mo->end();
    }
    mo->setCastShadows(full); mo->setQueryFlags(0);
    tile.node->attachObject(mo);
    return mo;
}

void Forest::Update(Vector3 const& eye, float sight)
{
    if (m_tiles.empty()) return;
    const float moved = Vector2(eye.x - m_eye.x, eye.z - m_eye.z).length();
    if (moved < 6.f && !m_pending) return;
    const bool all = m_first || moved > 700.f;        // a new place: everything at once, as part of loading
    m_eye = eye; m_first = false; m_pending = false;

    const float reach = std::min(PLAIN_FAR, sight + TILE); struct Job { float d; int index; bool full; }; std::vector<Job> jobs;
    for (int j = 0; j < m_nz; j++)
    {
        for (int i = 0; i < m_nx; i++)
        {
            Tile& t = m_tiles[j * m_nx + i]; if (t.trees.empty()) continue;
            const float d = Vector2(eye.x - (i + 0.5f) * TILE, eye.z - (j + 0.5f) * TILE).length();
            if (d > reach + PLAIN_SLACK) { this->Drop(t.full); this->Drop(t.plain); continue; }
            const bool near_by = t.full ? d < FULL_OUT : d < FULL_IN;
            if (near_by && !t.full) jobs.push_back({d, j * m_nx + i, true});
            if (!near_by) { this->Drop(t.full); if (!t.plain && d < reach) jobs.push_back({d, j * m_nx + i, false}); }
            if (t.plain) t.plain->setVisible(!t.full);
        }
    }
    std::sort(jobs.begin(), jobs.end(), [](Job const& a, Job const& b) { return a.d < b.d; });
    const auto start = std::chrono::steady_clock::now();
    for (Job const& job : jobs)
    {
        Tile& t = m_tiles[job.index];
        if (job.full) { t.full = this->Build(job.index, true); if (t.plain) t.plain->setVisible(false); }
        else t.plain = this->Build(job.index, false);
        if (!all && std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - start).count() > 2.5f) { m_pending = true; break; }
    }
}
