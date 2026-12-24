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
#include <cstring>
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
    for (Sod& g : m_grass) { this->Drop(g.patch); if (g.node) App::GetGfxScene()->GetSceneManager()->destroySceneNode(g.node); }
}

void Forest::Drop(Patch& patch)
{
    if (!patch.entity) return;
    patch.entity->detachFromParent();
    App::GetGfxScene()->GetSceneManager()->destroyEntity(patch.entity); patch.entity = nullptr;
    MeshManager::getSingleton().remove(patch.mesh); patch.mesh.reset();
}

Forest::Patch Forest::Make(std::vector<Vertex> const& v, std::vector<uint32> const& index, SceneNode* node, std::string const& material, bool shadows)
{
    Patch patch; if (v.empty() || index.empty()) return patch;
    const std::string name = fmt::format("RigIt_forest_{}", m_count++); patch.mesh = MeshManager::getSingleton().createManual(name, RGN_DEFAULT); SubMesh* sub = patch.mesh->createSubMesh(); sub->useSharedVertices = false; sub->vertexData = new VertexData();
    VertexData* vd = sub->vertexData; vd->vertexCount = v.size(); size_t at = 0; VertexDeclaration* decl = vd->vertexDeclaration;
    decl->addElement(0, at, VET_FLOAT3, VES_POSITION); at += 12; decl->addElement(0, at, VET_FLOAT3, VES_NORMAL); at += 12; decl->addElement(0, at, m_colour_type, VES_DIFFUSE); at += 4; decl->addElement(0, at, VET_FLOAT2, VES_TEXTURE_COORDINATES, 0);
    HardwareVertexBufferSharedPtr vb = HardwareBufferManager::getSingleton().createVertexBuffer(sizeof(Vertex), v.size(), HardwareBuffer::HBU_STATIC_WRITE_ONLY); vb->writeData(0, v.size() * sizeof(Vertex), v.data(), true); vd->vertexBufferBinding->setBinding(0, vb);
    const bool wide = v.size() > 65535; HardwareIndexBufferSharedPtr ib = HardwareBufferManager::getSingleton().createIndexBuffer(wide ? HardwareIndexBuffer::IT_32BIT : HardwareIndexBuffer::IT_16BIT, index.size(), HardwareBuffer::HBU_STATIC_WRITE_ONLY);
    if (wide) ib->writeData(0, index.size() * 4, index.data(), true); else { std::vector<uint16> small_(index.begin(), index.end()); ib->writeData(0, small_.size() * 2, small_.data(), true); }
    sub->indexData->indexBuffer = ib; sub->indexData->indexCount = index.size(); sub->indexData->indexStart = 0; sub->operationType = RenderOperation::OT_TRIANGLE_LIST; sub->setMaterialName(material);
    AxisAlignedBox box; for (Vertex const& q : v) box.merge(Vector3(q.x, q.y, q.z)); patch.mesh->_setBounds(box, false); patch.mesh->_setBoundingSphereRadius(box.getHalfSize().length()); patch.mesh->load();
    patch.entity = App::GetGfxScene()->GetSceneManager()->createEntity(name, name); patch.entity->setCastShadows(shadows); patch.entity->setQueryFlags(0); node->attachObject(patch.entity); return patch;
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
        m_scale_from = std::min(scale_from, 0.35f); m_scale_to = std::max(scale_to, scale_from + 0.01f); m_share = share; m_size_x = size_x; m_size_z = size_z;
        m_colour_type = VertexElement::getBestColourVertexElementType();
        const char* meadow = "rigit_meadow.png"; if (ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(meadow)) { m_meadow.load(meadow, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME); m_has_grass = true; }
    }

    const std::string stem = mesh_name.substr(0, mesh_name.rfind('.')); const size_t first = m_kinds.size();
    for (int brother = 1; brother < 10; brother++)
    {
        const std::string name = brother == 1 ? stem : fmt::format("{}_{}", stem, brother); if (brother > 1 && !ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(name + ".mesh")) break;
        Kind kind; MeshPtr mesh = MeshManager::getSingleton().load(name + ".mesh", ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME);
        kind.full = ReadShape(mesh); kind.material = mesh->getSubMesh(0)->getMaterialName(); kind.plain = kind.full;
        if (ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(name + "_far.mesh")) kind.plain = ReadShape(MeshManager::getSingleton().load(name + "_far.mesh", ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME));
        kind.name = name; kind.still = stem.find("_rock") != std::string::npos; m_kinds.push_back(kind);
    }
    const size_t brothers = m_kinds.size() - first;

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
                Tree t; t.x = (i + dice.Unit()) * cell; t.z = (j + dice.Unit()) * cell; t.kind = (uint8)(first + (brothers > 1 ? dice.Next() % brothers : 0));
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

void Forest::LoadPaving(std::string const& file)
{
    if (!ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(file)) return;
    DataStreamPtr f = ResourceGroupManager::getSingleton().openResource(file, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME); char tag[4]; uint32 count = 0; if (f->read(tag, 4) != 4 || memcmp(tag, "RITP", 4) != 0 || f->read(&count, 4) != 4) return;
    for (uint32 i = 0; i < count; i++)
    {
        float q[8]; if (f->read(q, 32) != 32) break; Paving p; for (int k = 0; k < 4; k++) { p.x[k] = q[k * 2]; p.z[k] = q[k * 2 + 1]; }
        const int x0 = (int)std::floor(*std::min_element(p.x, p.x + 4) / SOD), x1 = (int)std::floor(*std::max_element(p.x, p.x + 4) / SOD), z0 = (int)std::floor(*std::min_element(p.z, p.z + 4) / SOD), z1 = (int)std::floor(*std::max_element(p.z, p.z + 4) / SOD);
        if (x1 - x0 > 40 || z1 - z0 > 40) continue; for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) m_paving_at[z * 65536 + x].push_back((unsigned)m_paving.size()); m_paving.push_back(p);
    }
}

int Forest::PlantGardens(std::string const& file, std::string const& collision_mesh)
{
    if (m_tiles.empty() || !ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(file)) return 0;
    static const char* const SPECIES[] = { "oak", "oak_2", "oak_3", "birch", "spruce", "spruce_2", "bush_2" }; int which[7]; for (int i = 0; i < 7; i++) { which[i] = -1; for (size_t k = 0; k < m_kinds.size(); k++) if (m_kinds[k].name == std::string("rigit_tree_") + SPECIES[i]) which[i] = (int)k; }
    DataStreamPtr f = ResourceGroupManager::getSingleton().openResource(file, ResourceGroupManager::AUTODETECT_RESOURCE_GROUP_NAME); char tag[4]; uint32 count = 0; if (f->read(tag, 4) != 4 || memcmp(tag, "RITG", 4) != 0 || f->read(&count, 4) != 4) return 0;
    Dice dice(77); int planted = 0;
    for (uint32 i = 0; i < count; i++)
    {
        struct { float x, z, scale; uint32 species; } g; if (f->read(&g, 16) != 16) break; if (g.species > 6 || which[g.species] < 0) continue;
        Tree t; t.x = g.x; t.z = g.z; t.kind = (uint8)which[g.species]; const float yaw = dice.Unit() * 360.f; t.yaw = (uint8)(yaw / 360.f * 255.f); t.tint = (uint8)(dice.Next() >> 50); t.scale = (uint8)Math::Clamp((g.scale - m_scale_from) / (m_scale_to - m_scale_from) * 255.f, 0.f, 255.f);
        const int tx = (int)(t.x / TILE), tz = (int)(t.z / TILE); if (tx < 0 || tz < 0 || tx >= m_nx || tz >= m_nz) continue; m_tiles[tz * m_nx + tx].trees.push_back(t); planted++;
        if (!collision_mesh.empty()) m_terrain->GetCollisions()->addCollisionMesh("garden tree", collision_mesh, Vector3(t.x, m_terrain->getHeightAt(t.x, t.z), t.z), Quaternion(Degree(yaw), Vector3::UNIT_Y), Vector3(g.scale, g.scale, g.scale));
    }
    m_num_trees += planted; return planted;
}

Forest::Patch Forest::Build(int index, bool full)
{
    Tile& tile = m_tiles[index]; SceneManager* scene = App::GetGfxScene()->GetSceneManager();
    const Vector3 origin((index % m_nx + 0.5f) * TILE, 0.f, (index / m_nx + 0.5f) * TILE);
    if (!tile.node) tile.node = scene->getRootSceneNode()->createChildSceneNode(origin);
    static std::vector<Vertex> v; static std::vector<uint32> idx; v.clear(); idx.clear();
    size_t nv = 0, ni = 0; for (Tree const& t : tile.trees) { Shape const& s = full ? m_kinds[t.kind].full : m_kinds[t.kind].plain; nv += s.pos.size(); ni += s.index.size(); }
    v.reserve(nv); idx.reserve(ni);
    for (Tree const& t : tile.trees)
    {
        Kind const& kind = m_kinds[t.kind]; Shape const& s = full ? kind.full : kind.plain; const uint32 base = (uint32)v.size();
        const float k = m_scale_from + (m_scale_to - m_scale_from) * t.scale / 255.f, a = t.yaw / 255.f * Math::TWO_PI, c = std::cos(a), n = std::sin(a);
        const Vector3 foot(t.x - origin.x, m_terrain->getHeightAt(t.x, t.z) - 0.25f, t.z - origin.z);
        const float tint = 0.70f + 0.24f * (t.tint & 63) / 63.f, warm = ((t.tint >> 6) & 3) / 3.f; ColourValue col(std::min(1.f, tint * (0.88f + 0.16f * warm)), std::min(1.f, tint), std::min(1.f, tint * (1.f - 0.16f * warm)));
        for (size_t i = 0; i < s.pos.size(); i++)
        {
            Vector3 const& p = s.pos[i]; Vector3 const& q = s.normal[i]; col.a = Math::Clamp(std::hypot(p.x, p.z) * 0.36f - 0.06f, 0.f, 1.f) * Math::Clamp(p.y * 0.16f, 0.f, 1.f); if (kind.still) col.a = 0.f;    // how far the wind moves it
            v.push_back({ foot.x + (p.x * c + p.z * n) * k, foot.y + p.y * k, foot.z + (p.z * c - p.x * n) * k, q.x * c + q.z * n, q.y, q.z * c - q.x * n, VertexElement::convertColourValue(col, m_colour_type), s.uv[i].x, s.uv[i].y });
        }
        for (uint32 i : s.index) idx.push_back(base + i);
    }
    return this->Make(v, idx, tile.node, m_kinds[tile.trees[0].kind].material, full);
}

/// A few square metres of meadow. Nothing grows through roads, floors and sidewalks: whatever lies on the land keeps it down.
Forest::Patch Forest::Sow(int sx, int sz, SceneNode* node)
{
    static std::vector<Vertex> v; static std::vector<uint32> idx; v.clear(); idx.clear(); const int iw = (int)m_meadow.getWidth(), ih = (int)m_meadow.getHeight(); const size_t step = PixelUtil::getNumElemBytes(m_meadow.getFormat());
    Dice dice(((uint64_t)(uint32)sx << 32) ^ (uint32)sz ^ 0x6a55ull); const Vector3 origin((sx + 0.5f) * SOD, 0.f, (sz + 0.5f) * SOD); const int N = (int)(SOD * SOD * 5.2f * std::min(1.f, m_share));
    // where something lies on the land, on a raster of two metres and a little beyond
    static const int RN = (int)(SOD / 2.f) + 3; bool blocked[16][16]; for (int j = 0; j < RN; j++) for (int i = 0; i < RN; i++) { const float x = sx * SOD + (i - 1) * 2.f, z = sz * SOD + (j - 1) * 2.f; blocked[j][i] = m_terrain->GetCollisions()->getSurfaceHeight(x, z) > m_terrain->getHeightAt(x, z) + 0.03f; }
    static const float CELL[4][4] = { { .25f, .5f, .375f, .625f }, { .375f, .5f, .5f, .625f }, { .5f, .5f, .625f, .625f }, { .625f, .5f, .75f, .625f } };   // see trees.py: grass, grass2, dry, weed
    const auto paving = m_paving_at.find(sz * 65536 + sx);
    for (int n = 0; n < N; n++)
    {
        const float x = (sx + dice.Unit()) * SOD, z = (sz + dice.Unit()) * SOD, pick = dice.Unit(), size = dice.Unit(), yaw = dice.Unit() * Math::PI, tone = dice.Unit(), which = dice.Unit();
        const uchar* d = m_meadow.getData() + ((size_t)Math::Clamp((int)(z / m_size_z * ih), 0, ih - 1) * iw + Math::Clamp((int)(x / m_size_x * iw), 0, iw - 1)) * step;
        const uint32 raw = step >= 3 ? 0 : d[0]; (void)raw; ColourValue m; PixelUtil::unpackColour(&m, m_meadow.getFormat(), d); if (pick > m.g + m.r) continue; const bool dry = pick > m.g, lawn = m.b > 0.35f;     // green: grass; red: ripe fields and rough land; blue: somebody mows it
        bool paved = false;
        if (paving != m_paving_at.end()) for (unsigned i : paving->second)
        {
            const Paving& p = m_paving[i]; int left = 0, right = 0;
            for (int k = 0; k < 4; k++) { const int o = (k + 1) & 3; ((p.x[o] - p.x[k]) * (z - p.z[k]) - (p.z[o] - p.z[k]) * (x - p.x[k]) > 0.f ? left : right)++; }
            if (left == 0 || right == 0) { paved = true; break; }
        }
        if (paved) continue;
        if (m_terrain->GetPavedHeight(x, z) > -1e8f) continue;
        const float y = m_terrain->getHeightAt(x, z);
        const int ri = (int)((x - sx * SOD) / 2.f) + 1, rj = (int)((z - sz * SOD) / 2.f) + 1; if (blocked[rj][ri] || blocked[rj][ri + 1] || blocked[rj + 1][ri] || blocked[rj + 1][ri + 1]) continue;
        const float e = 1.5f, gx = (m_terrain->getHeightAt(x + e, z) - y) / e, gz = (m_terrain->getHeightAt(x, z + e) - y) / e; if (std::abs(gx) + std::abs(gz) > 1.1f) continue;
        const int kind = dry ? 2 : which < 0.50f ? 0 : which < 0.965f || lawn ? 1 : which < 0.985f ? 2 : 3; const float h = lawn ? 0.07f + 0.06f * size : (dry ? 0.45f : kind == 3 ? 0.24f : 0.15f) + (dry ? 0.38f : 0.23f) * size * size, w = h * (lawn ? 3.2f : dry ? 0.75f : 1.7f); const float* c = CELL[kind]; const float in = 0.0015f;
        const float t = lawn ? 0.56f + 0.14f * tone : 0.72f + 0.24f * tone; const ColourValue low(t * 1.00f, t * 0.86f, t * 0.72f, 0.f), high(std::min(1.f, t * (dry ? 0.98f : 1.10f)), t * (dry ? 0.93f : 0.97f), t * (dry ? 0.84f : 0.80f), h / 1.2f); const uint32 cl = VertexElement::convertColourValue(low, m_colour_type), ch = VertexElement::convertColourValue(high, m_colour_type); const Vector3 up = Vector3(-gx, 1.f, -gz).normalisedCopy();
        for (int q = 0; q < 2; q++)
        {
            const float a = yaw + q * Math::HALF_PI, dx = std::cos(a) * w * 0.5f, dz = std::sin(a) * w * 0.5f; const uint32 b = (uint32)v.size(); const float px = x - origin.x, pz = z - origin.z, lift = gx * dx + gz * dz;
            v.push_back({ px - dx, y - lift - 0.03f, pz - dz, up.x, up.y, up.z, cl, c[0] + in, c[3] - in }); v.push_back({ px + dx, y + lift - 0.03f, pz + dz, up.x, up.y, up.z, cl, c[2] - in, c[3] - in }); v.push_back({ px + dx, y + lift + h, pz + dz, up.x, up.y, up.z, ch, c[2] - in, c[1] + in }); v.push_back({ px - dx, y - lift + h, pz - dz, up.x, up.y, up.z, ch, c[0] + in, c[1] + in });
            for (uint32 i : { 0u, 1u, 2u, 0u, 2u, 3u }) idx.push_back(b + i);
        }
    }
    return this->Make(v, idx, node, "rigit_grass", false);
}

void Forest::UpdateGrass(Vector3 const& eye, bool all)
{
    if (!m_has_grass) return; if (Vector2(eye.x - m_grass_eye.x, eye.z - m_grass_eye.z).length() < 2.f && !all) return;
    const float high = eye.y - m_terrain->getHeightAt(eye.x, eye.z); const float far_ = high > 60.f ? 0.f : GRASS_FAR; bool complete = true;
    for (size_t i = 0; i < m_grass.size();)
    {
        Sod& g = m_grass[i]; if (Vector2(eye.x - (g.x + 0.5f) * SOD, eye.z - (g.z + 0.5f) * SOD).length() < far_ + SOD * 2.f) { i++; continue; }
        this->Drop(g.patch); App::GetGfxScene()->GetSceneManager()->destroySceneNode(g.node); std::swap(m_grass[i], m_grass.back()); m_grass.pop_back();
    }
    const auto start = std::chrono::steady_clock::now(); const int cx = (int)std::floor(eye.x / SOD), cz = (int)std::floor(eye.z / SOD), R = (int)std::ceil(far_ / SOD); static std::vector<std::pair<int, std::pair<int, int>>> order;
    if (order.empty()) { for (int j = -8; j <= 8; j++) for (int i = -8; i <= 8; i++) order.push_back({ i * i + j * j, { i, j } }); std::sort(order.begin(), order.end()); }
    for (auto& o : order)
    {
        const int x = cx + o.second.first, z = cz + o.second.second; if (std::abs(o.second.first) > R || std::abs(o.second.second) > R || Vector2(eye.x - (x + 0.5f) * SOD, eye.z - (z + 0.5f) * SOD).length() > far_ + SOD * 0.7f) continue;
        if (std::any_of(m_grass.begin(), m_grass.end(), [&](Sod const& g) { return g.x == x && g.z == z; })) continue;
        if (!all && std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - start).count() > 1.2f) { complete = false; break; }
        Sod g; g.x = x; g.z = z; g.node = App::GetGfxScene()->GetSceneManager()->getRootSceneNode()->createChildSceneNode(Vector3((x + 0.5f) * SOD, 0.f, (z + 0.5f) * SOD)); g.patch = this->Sow(x, z, g.node); m_grass.push_back(g);
    }
    if (complete) m_grass_eye = eye;
}

void Forest::Update(Vector3 const& eye, float sight)
{
    if (m_tiles.empty()) return;
    const float moved = Vector2(eye.x - m_eye.x, eye.z - m_eye.z).length();
    this->UpdateGrass(eye, m_first || moved > 700.f);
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
            const bool near_by = t.full.entity ? d < FULL_OUT : d < FULL_IN;
            if (near_by && !t.full.entity) jobs.push_back({d, j * m_nx + i, true});
            if (!near_by) { this->Drop(t.full); if (!t.plain.entity && d < reach) jobs.push_back({d, j * m_nx + i, false}); }
            if (t.plain.entity) t.plain.entity->setVisible(!t.full.entity);
        }
    }
    std::sort(jobs.begin(), jobs.end(), [](Job const& a, Job const& b) { return a.d < b.d; });
    const auto start = std::chrono::steady_clock::now();
    for (Job const& job : jobs)
    {
        Tile& t = m_tiles[job.index];
        if (job.full) { t.full = this->Build(job.index, true); if (t.plain.entity) t.plain.entity->setVisible(false); }
        else t.plain = this->Build(job.index, false);
        if (!all && std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - start).count() > 2.5f) { m_pending = true; break; }
    }
}
