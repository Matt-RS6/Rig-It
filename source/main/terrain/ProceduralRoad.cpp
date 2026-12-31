/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer

    For more information, see http://www.rigsofrods.org/

    Rigs of Rods is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.

    Rigs of Rods is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with Rigs of Rods. If not, see <http://www.gnu.org/licenses/>.
*/

#include "GameScript.h"
#include "ProceduralRoad.h"

#include "Actor.h"
#include "Application.h"
#include "Collisions.h"
#include "Console.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "Terrain.h"

#include <Ogre.h>
#include <OgreLodStrategy.h>
#include <cmath>
#include <cstring>
#include <map>
#include <unordered_map>

using namespace Ogre;
using namespace RoR;

static int id_counter = 0;
#include "RoadPaint.inl"
static const int ROAD_KINDS = sizeof(ROAD_PAINT) / sizeof(ROAD_PAINT[0]);
/// Up and down over a strip of the sheet, turning round at its edges
static float OnStrip(const float* strip, float f) { f = std::fmod(std::abs(f), 2.f); return strip[0] + (strip[1] - strip[0]) * (f > 1.f ? 2.f - f : f); }

/// Rig It: does somebody drive where this pillar would stand? Bridges got one every few yards, no matter what runs below.
/// The lanes of the traffic know every road (rigit_traffic.bin, see gameplay/Traffic); they are read once per terrain, for the first bridge.
static std::unordered_map<int64_t, std::vector<float>> s_driven; static bool s_driven_read = false;
static int64_t DrivenCell(float x, float z) { return ((int64_t)std::floor(x * 0.5f) << 32) ^ (uint32)(int)std::floor(z * 0.5f); }
static bool SomebodyDrivesHere(Vector3 const& at)
{
    if (!s_driven_read)
    {
        s_driven_read = true; const String group = App::GetGameContext()->GetTerrain()->getTerrainFileResourceGroup();
        if (ResourceGroupManager::getSingleton().resourceExists(group, "rigit_traffic.bin"))
        {
            DataStreamPtr f = ResourceGroupManager::getSingleton().openResource("rigit_traffic.bin", group); struct { char tag[4]; uint32 version, count; } head;
            if (f->read(&head, 12) == 12 && memcmp(head.tag, "RITR", 4) == 0 && head.version == 2 && head.count < 200000) for (uint32 i = 0; i < head.count; i++)
            {
                unsigned char a[4]; uint16 n[2]; int32 node; f->read(a, 4); f->read(n, 4); if (f->read(&node, 4) != 4) break; Vector3 last; unsigned char more[28]; f->read(more, 28);
                for (int k = 0; k < n[0]; k++)
                {
                    float q[3]; f->read(q, 12); const Vector3 p(q[0], q[1], q[2]); const int steps = k ? 1 + (int)(p.distance(last) / 1.5f) : 1;
                    for (int j = 1; j <= steps; j++) { const Vector3 m = k ? last + (p - last) * ((float)j / steps) : p; std::vector<float>& c = s_driven[DrivenCell(m.x, m.z)]; if (c.empty() || std::abs(c.back() - m.y) > 0.5f) c.push_back(m.y); }
                    last = p;
                }
                f->skip(4 * n[1] + 8 * more[25]);
            }
        }
    }
    for (float x = -2.5f; x < 2.6f; x += 1.25f) for (float z = -2.5f; z < 2.6f; z += 1.25f)
    {
        if (x * x + z * z > 6.8f) continue; auto it = s_driven.find(DrivenCell(at.x + x, at.z + z)); if (it == s_driven.end()) continue;
        for (float y : it->second) if (y < at.y - 2.5f && y > at.y - 60.f) return true;
    }
    return false;
}

// ---- Rig It: roads in tiles ----------------------------------------------------------------------
namespace {
struct RoadCorner { Vector3 at, normal; Vector2 uv; };
struct RoadTile   { std::vector<RoadCorner> corners; std::vector<uint32> all, far_; bool bridge = false; };
struct RoadPiece  { Entity* entity; SceneNode* node; MeshPtr mesh; };
struct RoadSquare { int far_ = -1; std::vector<int> near_; AxisAlignedBox box; int shown = -1; };      // 16 tiles, or one mesh of their surfaces
}
static bool s_collecting = false;
static std::map<std::pair<int, int>, RoadTile> s_tiles;
static std::vector<RoadPiece> s_pieces;
static std::vector<RoadSquare> s_squares; static Vector3 s_road_eye;
static const float ROAD_TILE = 512.f, ROAD_FAR = 900.f;

void ProceduralRoad::beginTiles()
{
    dropTiles(); s_tiles.clear(); s_collecting = true;
}

/// Hand the quads over to the tiles they lie in
void ProceduralRoad::toTiles()
{
    AxisAlignedBox box;
    for (size_t q = 0; q * 4 + 3 < vertex.size(); q++)
    {
        const Vector3* v = &vertex[q * 4]; const uint16_t* t = &tris[q * 6]; const Vector3 mid_ = (v[0] + v[1] + v[2] + v[3]) * 0.25f; for (int i = 0; i < 4; i++) box.merge(v[i]);
        Vector3 n[4] = { Vector3::ZERO, Vector3::ZERO, Vector3::ZERO, Vector3::ZERO }; float area = 0.f;
        for (int k = 0; k < 2; k++) { const int a = t[k * 3] - (int)q * 4, b = t[k * 3 + 1] - (int)q * 4, c = t[k * 3 + 2] - (int)q * 4; Vector3 m = (v[b] - v[a]).crossProduct(v[c] - v[a]); area += m.normalise(); n[a] += m; n[b] += m; n[c] += m; }
        if (area < 1e-4f) continue;
        RoadTile& tile = s_tiles[{ (int)std::floor(mid_.x / ROAD_TILE), (int)std::floor(mid_.z / ROAD_TILE) }]; const uint32 base = (uint32)tile.corners.size();
        for (int i = 0; i < 4; i++) tile.corners.push_back({ v[i], n[i].normalisedCopy(), tex[q * 4 + i] });
        const TextureFit fit = quadfit[q]; const bool trim = fit == TextureFit::TEXFIT_ROADS1 || fit == TextureFit::TEXFIT_ROADS2 || fit == TextureFit::TEXFIT_ROADS3 || fit == TextureFit::TEXFIT_ROADS4 || fit == TextureFit::TEXFIT_BRICKWALL || fit == TextureFit::TEXFIT_NONE;
        if (!trim && fit != TextureFit::TEXFIT_ROAD) tile.bridge = true;
        for (int i = 0; i < 6; i++) { const uint32 k = base + t[i] - (uint32)q * 4; tile.all.push_back(k); if (!trim) tile.far_.push_back(k); }
    }
    if (collision && !registeredCollTris.empty())
        App::GetGameContext()->GetTerrain()->GetCollisions()->registerCollisionMesh("RoadSystem", "RoadSystem-" + StringConverter::toString(mid), box.getCenter(), box, nullptr, registeredCollTris[0], (int)registeredCollTris.size());
    vertex = {}; tex = {}; tris = {}; quadfit = {}; vertexcount = tricount = 0;
}

static IndexData* RoadIndex(std::vector<uint32> const& list, size_t corners)
{
    IndexData* d = OGRE_NEW IndexData(); static const uint32 none[3] = { 0, 0, 0 }; const uint32* from = list.empty() ? none : list.data(); const size_t n = list.empty() ? 3 : list.size(); d->indexStart = 0; d->indexCount = n;
    if (corners < 65536)
    {
        std::vector<uint16> half(from, from + n); d->indexBuffer = HardwareBufferManager::getSingleton().createIndexBuffer(HardwareIndexBuffer::IT_16BIT, n, HardwareBuffer::HBU_STATIC_WRITE_ONLY); d->indexBuffer->writeData(0, d->indexBuffer->getSizeInBytes(), half.data(), true);
    }
    else { d->indexBuffer = HardwareBufferManager::getSingleton().createIndexBuffer(HardwareIndexBuffer::IT_32BIT, n, HardwareBuffer::HBU_STATIC_WRITE_ONLY); d->indexBuffer->writeData(0, d->indexBuffer->getSizeInBytes(), from, true); }
    return d;
}

static int MakeRoadPiece(String const& name, RoadTile& t, SceneNode* parent, bool lod, AxisAlignedBox& box)
{
    for (RoadCorner const& c : t.corners) box.merge(c.at);
    const Vector3 mid_ = box.getCenter(); for (RoadCorner& c : t.corners) c.at -= mid_;
    MeshPtr mesh = MeshManager::getSingleton().createManual(name, ResourceGroupManager::DEFAULT_RESOURCE_GROUP_NAME); SubMesh* sub = mesh->createSubMesh(); sub->setMaterialName("road2"); sub->useSharedVertices = true;
    mesh->sharedVertexData = OGRE_NEW VertexData(); mesh->sharedVertexData->vertexCount = t.corners.size(); VertexDeclaration* decl = mesh->sharedVertexData->vertexDeclaration;
    decl->addElement(0, 0, VET_FLOAT3, VES_POSITION); decl->addElement(0, 12, VET_FLOAT3, VES_NORMAL); decl->addElement(0, 24, VET_FLOAT2, VES_TEXTURE_COORDINATES, 0);
    HardwareVertexBufferSharedPtr buf = HardwareBufferManager::getSingleton().createVertexBuffer(sizeof(RoadCorner), t.corners.size(), HardwareBuffer::HBU_STATIC_WRITE_ONLY); buf->writeData(0, buf->getSizeInBytes(), t.corners.data(), true); mesh->sharedVertexData->vertexBufferBinding->setBinding(0, buf);
    OGRE_DELETE sub->indexData; sub->indexData = RoadIndex(t.all, t.corners.size());
    const AxisAlignedBox local(box.getMinimum() - mid_, box.getMaximum() - mid_); mesh->_setBounds(local, false); mesh->_setBoundingSphereRadius(local.getHalfSize().length());
    if (lod) { mesh->_setLodInfo(2); MeshLodUsage usage; usage.userValue = ROAD_FAR; usage.value = mesh->getLodStrategy()->transformUserValue(ROAD_FAR); usage.edgeData = nullptr; mesh->_setLodUsage(1, usage); mesh->_setSubMeshLodFaceList(0, 1, RoadIndex(t.far_, t.corners.size())); }
    mesh->load();
    Entity* e = App::GetGfxScene()->GetSceneManager()->createEntity(name, mesh); e->setLightMask(GameScript::ROAD_LIGHT_MASK); e->setCastShadows(lod && t.bridge); SceneNode* node = parent->createChildSceneNode(); node->setPosition(mid_); node->attachObject(e); s_pieces.push_back({ e, node, mesh });
    return (int)s_pieces.size() - 1;
}

void ProceduralRoad::endTiles(SceneNode* parent)
{
    s_driven.clear(); s_driven_read = false;
    s_collecting = false; std::map<std::pair<int, int>, RoadTile> wide; std::map<std::pair<int, int>, std::vector<int>> in; std::map<std::pair<int, int>, AxisAlignedBox> boxes;
    for (auto& entry : s_tiles)
    {
        RoadTile& t = entry.second; if (t.all.empty()) continue;
        const std::pair<int, int> key(entry.first.first >> 2, entry.first.second >> 2); RoadTile& w = wide[key];
        for (size_t i = 0; i + 5 < t.far_.size(); i += 6) // quad by quad
        {
            const uint32 q = t.far_[i] / 4 * 4, base = (uint32)w.corners.size(); for (int k = 0; k < 4; k++) w.corners.push_back(t.corners[q + k]); for (int k = 0; k < 6; k++) w.all.push_back(base + t.far_[i + k] - q);
        }
        AxisAlignedBox box; in[key].push_back(MakeRoadPiece(fmt::format("RoadTile-{}-{}", entry.first.first, entry.first.second), t, parent, true, box)); boxes[key].merge(box);
    }
    s_tiles.clear();
    for (auto& entry : wide)
    {
        RoadSquare r; r.near_ = in[entry.first]; r.box = boxes[entry.first]; AxisAlignedBox box; if (!entry.second.all.empty()) r.far_ = MakeRoadPiece(fmt::format("RoadSquare-{}-{}", entry.first.first, entry.first.second), entry.second, parent, false, box); s_squares.push_back(r);
    }
    s_road_eye = Vector3(-1e6f, 0.f, -1e6f); LOG(fmt::format("[RigIt] roads: {} tiles in {} squares", s_pieces.size() - s_squares.size(), s_squares.size()));
}

/// Tiles nearby, whole squares farther out
void ProceduralRoad::updateTiles(Vector3 const& eye)
{
    if (s_squares.empty() || eye.squaredDistance(s_road_eye) < 30.f * 30.f) return;
    s_road_eye = eye;
    for (RoadSquare& r : s_squares)
    {
        const float d = r.box.distance(eye); const int want = r.far_ < 0 || d < ROAD_FAR + (r.shown == 1 ? 100.f : 0.f) ? 1 : 0; if (want == r.shown) continue;
        r.shown = want; for (int i : r.near_) s_pieces[i].entity->setVisible(want == 1); if (r.far_ >= 0) s_pieces[r.far_].entity->setVisible(want == 0);
    }
}

void ProceduralRoad::dropTiles()
{
    for (RoadPiece& p : s_pieces)
    {
        App::GetGfxScene()->GetSceneManager()->destroyEntity(p.entity); App::GetGfxScene()->GetSceneManager()->destroySceneNode(p.node); MeshManager::getSingleton().remove(p.mesh->getName());
    }
    s_pieces.clear(); s_squares.clear();
}

ProceduralRoad::ProceduralRoad()
{
    mid = id_counter++;
}

ProceduralRoad::~ProceduralRoad()
{
    if (snode)
    {
        App::GetGfxScene()->GetSceneManager()->destroySceneNode(snode);
        snode = nullptr;
    }
    if (msh)
    {
        MeshManager::getSingleton().remove(msh->getName());
        msh.reset();
    }
    for (int number : registeredCollTris)
    {
        App::GetGameContext()->GetTerrain()->GetCollisions()->removeCollisionTri(number);
    }
}

void ProceduralRoad::finish(Ogre::SceneNode* groupingSceneNode)
{
    Vector3 pts[8];
    computePoints(pts, lastpos, lastrot, lasttype, lastwidth, lastbwidth, lastbheight);
    addQuad(pts[7], pts[6], pts[5], pts[4], TextureFit::TEXFIT_NONE, lastpos, lastpos, lastwidth);
    addQuad(pts[7], pts[4], pts[3], pts[0], TextureFit::TEXFIT_NONE, lastpos, lastpos, lastwidth);
    addQuad(pts[3], pts[2], pts[1], pts[0], TextureFit::TEXFIT_NONE, lastpos, lastpos, lastwidth);

    if (s_collecting) { this->toTiles(); return; }
    createMesh();
    String entity_name = String("RoadSystem_Instance-").append(StringConverter::toString(mid));
    String mesh_name = String("RoadSystem-").append(StringConverter::toString(mid));
    Entity* ec = App::GetGfxScene()->GetSceneManager()->createEntity(entity_name, mesh_name); ec->setLightMask(GameScript::ROAD_LIGHT_MASK);
    snode = groupingSceneNode->createChildSceneNode();
    snode->attachObject(ec);

    if (collision)
    {
        App::GetGameContext()->GetTerrain()->GetCollisions()->registerCollisionMesh(
            "RoadSystem", mesh_name,
            ec->getBoundingBox().getCenter(), ec->getMesh()->getBounds(),
            /*groundmodel:*/nullptr, registeredCollTris[0], (int)registeredCollTris.size());
    }
}

void ProceduralRoad::addBlock(Vector3 pos, Quaternion rot, RoadType type, float width, float bwidth, float bheight, int pillartype)
{
    if (type == RoadType::ROAD_AUTOMATIC)
    {
        width = 10.0;
        bwidth = 1.4;
        bheight = 0.2;
        //define type
        Vector3 leftv = pos + rot * Vector3(0, 0, bwidth + width / 2.0);
        Vector3 rightv = pos + rot * Vector3(0, 0, -bwidth - width / 2.0);
        float dleft = leftv.y - RoR::App::GetGameContext()->GetTerrain()->getHeightAt(leftv.x, leftv.z);
        float dright = rightv.y - RoR::App::GetGameContext()->GetTerrain()->getHeightAt(rightv.x, rightv.z);
        if (dleft < bheight + 0.1 && dright < bheight + 0.1)
            type = RoadType::ROAD_FLAT;
        if (dleft < bheight + 0.1 && dright >= bheight + 0.1 && dright < 4.0)
            type = RoadType::ROAD_LEFT;
        if (dleft >= bheight + 0.1 && dleft < 4.0 && dright < bheight + 0.1)
            type = RoadType::ROAD_RIGHT;
        if (dleft >= bheight + 0.1 && dleft < 4.0 && dright >= bheight + 0.1 && dright < 4.0)
            type = RoadType::ROAD_BOTH;
        if (type == RoadType::ROAD_AUTOMATIC)
            type = RoadType::ROAD_BRIDGE;
        if (type != RoadType::ROAD_FLAT)
        {
            width = 10.0;
            bwidth = 0.4;
            bheight = 0.5;
        };
    }

    Vector3 pts[8];
    if (!first)
    {
        Vector3 lpts[8]; lastrun = run; run = std::fmod(run, (double)ROAD_LONG); lastrun = run; run += Vector2(pos.x - lastpos.x, pos.z - lastpos.z).length();
        if (type == RoadType::ROAD_MONORAIL)
            pos.y += 2;

        computePoints(pts, pos, rot, type, width, bwidth, bheight);
        computePoints(lpts, lastpos, lastrot, lasttype, lastwidth, lastbwidth, lastbheight);

        //tarmac
        if (type == RoadType::ROAD_MONORAIL)
            addQuad(pts[4], lpts[4], lpts[3], pts[3], TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width);
        else
            addQuad(pts[4], lpts[4], lpts[3], pts[3], TextureFit::TEXFIT_ROAD, pos, lastpos, width);

        if (type == RoadType::ROAD_FLAT && lasttype == RoadType::ROAD_FLAT)
        {
            //sides (close)
            addQuad(pts[5], lpts[5], lpts[4], pts[4], TextureFit::TEXFIT_ROADS3, pos, lastpos, width);
            addQuad(pts[3], lpts[3], lpts[2], pts[2], TextureFit::TEXFIT_ROADS2, pos, lastpos, width);
            //sides (far)
            addQuad(pts[6], lpts[6], lpts[5], pts[5], TextureFit::TEXFIT_ROADS4, pos, lastpos, width);
            addQuad(pts[2], lpts[2], lpts[1], pts[1], TextureFit::TEXFIT_ROADS1, pos, lastpos, width);
        }
        else
        {
            //sides (close)
            addQuad(pts[5], lpts[5], lpts[4], pts[4], TextureFit::TEXFIT_CONCRETEWALLI, pos, lastpos, width, (type == RoadType::ROAD_FLAT || type == RoadType::ROAD_LEFT));
            addQuad(pts[3], lpts[3], lpts[2], pts[2], TextureFit::TEXFIT_CONCRETEWALLI, pos, lastpos, width, !(type == RoadType::ROAD_FLAT || type == RoadType::ROAD_RIGHT));
            //sides (far)
            addQuad(pts[6], lpts[6], lpts[5], pts[5], TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width, (type == RoadType::ROAD_FLAT || type == RoadType::ROAD_LEFT));
            addQuad(pts[2], lpts[2], lpts[1], pts[1], TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width, !(type == RoadType::ROAD_FLAT || type == RoadType::ROAD_RIGHT));
        }
        if (IsRoadBridge(type) || IsRoadBridge(lasttype) || type == RoadType::ROAD_MONORAIL || lasttype == RoadType::ROAD_MONORAIL)
        {
            //walls
            addQuad(pts[1], lpts[1], lpts[0], pts[0], TextureFit::TEXFIT_CONCRETEWALL, pos, lastpos, width);
            addQuad(lpts[6], pts[6], pts[7], lpts[7], TextureFit::TEXFIT_CONCRETEWALL, pos, lastpos, width);
            //underside - we flip the underside so it folds gracefully with the top
            addQuad(pts[0], lpts[0], lpts[7], pts[7], TextureFit::TEXFIT_CONCRETEUNDER, pos, lastpos, width, true);
        }
        else
        {
            //walls
            addQuad(pts[1], lpts[1], lpts[0], pts[0], TextureFit::TEXFIT_BRICKWALL, pos, lastpos, width);
            addQuad(lpts[6], pts[6], pts[7], lpts[7], TextureFit::TEXFIT_BRICKWALL, pos, lastpos, width);
        }
        if ((IsRoadBridge(type) || type == RoadType::ROAD_MONORAIL) && pillartype > 0)
        {
            /* this is the basic bridge pillar mod.
             * it will create on pillar for each segment!
             * @todo: create only a few pillars instead of so much!
             */
            // construct the pillars
            Vector3 leftv = pos + rot * Vector3(0, 0, bwidth + width / 2.0);
            Vector3 rightv = pos + rot * Vector3(0, 0, -bwidth - width / 2.0);
            Vector3 middle = lpts[0] - ((lpts[0] + (pts[1] - lpts[0]) / 2) -
                (lpts[7] + (pts[6] - lpts[7]) / 2)) * 0.5;
            float heightleft = RoR::App::GetGameContext()->GetTerrain()->getHeightAt(leftv.x, leftv.z);
            float heightright = RoR::App::GetGameContext()->GetTerrain()->getHeightAt(rightv.x, rightv.z);
            float heightmiddle = RoR::App::GetGameContext()->GetTerrain()->getHeightAt(middle.x, middle.z);

            bool builtpillars = true;

            float sidefactor = 0.5; // 0.5 = middle
            // only re-position short pillars! (< 10 meters)
            // so big bridge pillars do not get repositioned
            if (pos.y - heightmiddle < 10)
            {
                if (heightleft >= heightright)
                    sidefactor = 0.8;
                else
                    sidefactor = 0.2;
            }

            static int pillarcounter = 0;
            pillarcounter++;

            if (pillartype == 2)
            {
                // always in the middle
                sidefactor = 0.5;
                // only build every fifth pillar
                if (pillarcounter % 5)
                    builtpillars = false;
            }

            middle = lpts[0] - ((lpts[0] + (pts[1] - lpts[0]) / 2) -
                (lpts[7] + (pts[6] - lpts[7]) / 2)) * sidefactor;
            float len = middle.y - RoR::App::GetGameContext()->GetTerrain()->getHeightAt(middle.x, middle.z) + 5;
            float width2 = len / 30;

            if (pillartype == 2 && len > 20)
            // no over-long pillars
                builtpillars = false;

            // do not draw too small pillars, the bridge may hold without them ;)
            if (width2 > 5)
                width2 = 5;

            if (pillartype == 2)
                width2 = 0.2;

            if (builtpillars && width2 >= 0.2 && SomebodyDrivesHere(middle)) builtpillars = false; // Rig It

            if (width2 >= 0.2 && builtpillars)
            {
                //sides
                addQuad(middle + Vector3(-width2, -len, -width2),
                    middle + Vector3(-width2, 0, -width2),
                    middle + Vector3(width2, 0, -width2),
                    middle + Vector3(width2, -len, -width2),
                    TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width2);

                addQuad(middle + Vector3(width2, -len, width2),
                    middle + Vector3(width2, 0, width2),
                    middle + Vector3(-width2, 0, width2),
                    middle + Vector3(-width2, -len, width2),
                    TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width2);

                addQuad(middle + Vector3(-width2, -len, width2),
                    middle + Vector3(-width2, 0, width2),
                    middle + Vector3(-width2, 0, -width2),
                    middle + Vector3(-width2, -len, -width2),
                    TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width2);

                addQuad(middle + Vector3(width2, -len, -width2),
                    middle + Vector3(width2, 0, -width2),
                    middle + Vector3(width2, 0, width2),
                    middle + Vector3(width2, -len, width2),
                    TextureFit::TEXFIT_CONCRETETOP, pos, lastpos, width2);
            }
        }
    }
    else
    {
        first = false;
        computePoints(pts, pos, rot, type, width, bwidth, bheight);
        addQuad(pts[0], pts[1], pts[2], pts[3], TextureFit::TEXFIT_NONE, pos, pos, width);
        addQuad(pts[0], pts[3], pts[4], pts[7], TextureFit::TEXFIT_NONE, pos, pos, width);
        addQuad(pts[4], pts[5], pts[6], pts[7], TextureFit::TEXFIT_NONE, pos, pos, width);
    }
    lastpos = pos;
    lastrot = rot;
    lastwidth = width;
    lastbwidth = bwidth;
    lastbheight = bheight;
    lasttype = type;

    if (App::diag_terrn_log_roads->getBool())
    {
        Str<2000> msg; msg << "[RoR] Road Block |";
        msg << " pos=(" << pos.x << " " << pos.y << " " << pos.z << ")";
        msg << " rot=(" << rot.x << " " << rot.y << " " << rot.z << ")";
        msg << " width=" << width;
        msg << " bwidth=" << bwidth;
        msg << " bheight=" << bheight;
        msg << " type=" << (int)type;
        for (int i = 0; i < 8; ++i)
        {
            msg << "\n\t Point#" << i << ": " << pts[i].x << " " << pts[i].y << " " << pts[i].z;
        }
        Log(msg.ToCStr());
    }
}

void ProceduralRoad::computePoints(Vector3* pts, Vector3 pos, Quaternion rot, RoadType type, float width, float bwidth, float bheight)
{
    if (type == RoadType::ROAD_FLAT)
    {
        pts[1] = pos + rot * Vector3(0, -bheight, bwidth + width / 2.0);
        pts[0] = baseOf(pts[1]);
        pts[2] = pos + rot * Vector3(0, -bheight / 4.0, bwidth / 3.0 + width / 2.0);
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, -bheight / 4.0, -bwidth / 3.0 - width / 2.0);
        pts[6] = pos + rot * Vector3(0, -bheight, -bwidth - width / 2.0);
        pts[7] = baseOf(pts[6]);
    }
    if (type == RoadType::ROAD_BOTH)
    {
        pts[1] = pos + rot * Vector3(0, bheight, bwidth + width / 2.0);
        pts[0] = baseOf(pts[1]);
        pts[2] = pos + rot * Vector3(0, bheight, width / 2.0);
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, bheight, -width / 2.0);
        pts[6] = pos + rot * Vector3(0, bheight, -bwidth - width / 2.0);
        pts[7] = baseOf(pts[6]);
    }
    if (type == RoadType::ROAD_LEFT)
    {
        pts[1] = pos + rot * Vector3(0, -bheight, bwidth + width / 2.0);
        pts[0] = baseOf(pts[1]);
        pts[2] = pos + rot * Vector3(0, -bheight / 4.0, bwidth / 3.0 + width / 2.0);
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, bheight, -width / 2.0);
        pts[6] = pos + rot * Vector3(0, bheight, -bwidth - width / 2.0);
        pts[7] = baseOf(pts[6]);
    }
    if (type == RoadType::ROAD_RIGHT)
    {
        pts[1] = pos + rot * Vector3(0, bheight, bwidth + width / 2.0);
        pts[0] = baseOf(pts[1]);
        pts[2] = pos + rot * Vector3(0, bheight, width / 2.0);
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, -bheight / 4.0, -bwidth / 3.0 - width / 2.0);
        pts[6] = pos + rot * Vector3(0, -bheight, -bwidth - width / 2.0);
        pts[7] = baseOf(pts[6]);
    }
    if (IsRoadBridge(type))
    {
        // where another road joins there is no wall on that side, only the edge of the deck, a finger below the asphalt
        const bool wall_l = type == RoadType::ROAD_BRIDGE || type == RoadType::ROAD_BRIDGE_LEFT, wall_r = type == RoadType::ROAD_BRIDGE || type == RoadType::ROAD_BRIDGE_RIGHT;
        pts[0] = pos + rot * Vector3(0, -0.4, bwidth + width / 2.0);
        pts[1] = pos + rot * Vector3(0, wall_l ? bheight : -0.03f, bwidth + width / 2.0);
        pts[2] = pos + rot * Vector3(0, wall_l ? bheight : -0.015f, width / 2.0 + (wall_l ? 0.f : 0.05f));
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, wall_r ? bheight : -0.015f, -width / 2.0 - (wall_r ? 0.f : 0.05f));
        pts[6] = pos + rot * Vector3(0, wall_r ? bheight : -0.03f, -bwidth - width / 2.0);
        pts[7] = pos + rot * Vector3(0, -0.4, -bwidth - width / 2.0);
    }
    if (type == RoadType::ROAD_MONORAIL)
    {
        pts[0] = pos + rot * Vector3(0, -1.4, bwidth + width / 2.0);
        pts[1] = pos + rot * Vector3(0, bheight, bwidth + width / 2.0);
        pts[2] = pos + rot * Vector3(0, bheight, width / 2.0);
        pts[3] = pos + rot * Vector3(0, 0, width / 2.0);
        pts[4] = pos + rot * Vector3(0, 0, -width / 2.0);
        pts[5] = pos + rot * Vector3(0, bheight, -width / 2.0);
        pts[6] = pos + rot * Vector3(0, bheight, -bwidth - width / 2.0);
        pts[7] = pos + rot * Vector3(0, -1.4, -bwidth - width / 2.0);
    }
}

inline Vector3 ProceduralRoad::baseOf(Vector3 p)
{
    float y = RoR::App::GetGameContext()->GetTerrain()->getHeightAt(p.x, p.z) - 0.01;

    if (y > p.y)
    {
        y = p.y - 0.01;
    }

    return Vector3(p.x, y, p.z);
}

void ProceduralRoad::addQuad(Vector3 p1, Vector3 p2, Vector3 p3, Vector3 p4, TextureFit texfit, Vector3 pos, Vector3 lastpos, float width, bool flip)
{
    if (vertexcount + 3 >= MAX_VERTEX || tricount * 3 + 3 + 2 >= MAX_TRIS * 3)
        return;
    Vector2 texf[4];
    textureFit(p1, p2, p3, p4, texfit, texf, pos, lastpos, width);
    vertex.resize(vertexcount + 4); tex.resize(vertexcount + 4); tris.resize(tricount * 3 + 6); quadfit.push_back(texfit);
    //vertexes
    vertex[vertexcount] = p1;
    tex[vertexcount] = texf[0];
    vertex[vertexcount + 1] = p2;
    tex[vertexcount + 1] = texf[1];
    vertex[vertexcount + 2] = p3;
    tex[vertexcount + 2] = texf[2];
    vertex[vertexcount + 3] = p4;
    tex[vertexcount + 3] = texf[3];
    //tris
    if (flip)
    {
        tris[tricount * 3] = vertexcount;
        tris[tricount * 3 + 1] = vertexcount + 1;
        tris[tricount * 3 + 2] = vertexcount + 3;
        tris[tricount * 3 + 3] = vertexcount + 1;
        tris[tricount * 3 + 3 + 1] = vertexcount + 2;
        tris[tricount * 3 + 3 + 2] = vertexcount + 3;
    }
    else
    {
        tris[tricount * 3] = vertexcount;
        tris[tricount * 3 + 1] = vertexcount + 1;
        tris[tricount * 3 + 2] = vertexcount + 2;
        tris[tricount * 3 + 3] = vertexcount;
        tris[tricount * 3 + 3 + 1] = vertexcount + 2;
        tris[tricount * 3 + 3 + 2] = vertexcount + 3;
    }
    if (collision)
    {
        ground_model_t* gm = App::GetGameContext()->GetTerrain()->GetCollisions()->getGroundModelByString("concrete");
        if (texfit == TextureFit::TEXFIT_ROAD || texfit == TextureFit::TEXFIT_ROADS1 || texfit == TextureFit::TEXFIT_ROADS2 || texfit == TextureFit::TEXFIT_ROADS3 || texfit == TextureFit::TEXFIT_ROADS4)
            gm = App::GetGameContext()->GetTerrain()->GetCollisions()->getGroundModelByString((paint & 15) == 8 ? "gravelroad" : "asphalt"); // Rig It: the one that raises dust
        addCollisionQuad(p1, p2, p3, p4, gm, flip);
    }
    tricount += 2;
    vertexcount += 4;
}

void ProceduralRoad::textureFit(Vector3 p1, Vector3 p2, Vector3 p3, Vector3 p4, TextureFit texfit, Vector2* texc, Vector3 pos, Vector3 lastpos, float width)
{
    int i;

    if (texfit == TextureFit::TEXFIT_BRICKWALL || texfit == TextureFit::TEXFIT_CONCRETEWALL || texfit == TextureFit::TEXFIT_CONCRETEWALLI)
    {
        Vector3 ps[4];
        ps[0] = p1;
        ps[1] = p2;
        ps[2] = p3;
        ps[3] = p4;
        Vector3 pref1 = pos;
        Vector3 pref2 = lastpos;
        //make matrix
        Vector3 bx = pref2 - pref1;
        bx.normalise();
        Vector3 by = Vector3::UNIT_Y;
        Vector3 bz = bx.crossProduct(by);
        //coordinates change matrix
        Matrix3 reverse;
        reverse.SetColumn(0, bx);
        reverse.SetColumn(1, by);
        reverse.SetColumn(2, bz);
        Matrix3 forward;
        forward = reverse.Inverse();
        //transpose
        for (i = 0; i < 4; i++)
        {
            Vector3 trv = forward * (ps[i] - pref1);
            if (texfit == TextureFit::TEXFIT_BRICKWALL)
            {
                texc[i] = Vector2(trv.x / 10.0, OnStrip(ROAD_BLOCKS, trv.y / 4.5f));
            }
            if (texfit == TextureFit::TEXFIT_CONCRETEWALL)
            {
                texc[i] = Vector2(trv.x / 10.0, OnStrip(ROAD_CONCRETE, (trv.y - 0.7f) / 4.5f));
            }
            if (texfit == TextureFit::TEXFIT_CONCRETEWALLI)
            {
                texc[i] = Vector2(trv.x / 10.0, OnStrip(ROAD_CONCRETE, trv.y / 4.5f));
            }
        }
        return;
    }
    if (texfit == TextureFit::TEXFIT_ROAD || texfit == TextureFit::TEXFIT_ROADS1 || texfit == TextureFit::TEXFIT_ROADS2 || texfit == TextureFit::TEXFIT_ROADS3 || texfit == TextureFit::TEXFIT_ROADS4 || texfit == TextureFit::TEXFIT_CONCRETETOP || texfit == TextureFit::TEXFIT_CONCRETEUNDER)
    {
        Vector3 ps[4];
        ps[0] = p1;
        ps[1] = p2;
        ps[2] = p3;
        ps[3] = p4;
        Vector3 pref1 = pos;
        Vector3 pref2 = lastpos;
        //project
        for (i = 0; i < 4; i++)
            ps[i].y = 0;
        pref1.y = 0;
        pref2.y = 0;
        //make matrix
        Vector3 bx = pref2 - pref1;
        bx.normalise();
        Vector3 by = Vector3::UNIT_Y;
        Vector3 bz = bx.crossProduct(by);
        //coordinates change matrix
        Matrix3 reverse;
        reverse.SetColumn(0, bx);
        reverse.SetColumn(1, by);
        reverse.SetColumn(2, bz);
        Matrix3 forward;
        forward = reverse.Inverse();
        //transpose
        float trvrefz = 0.0;
        for (i = 0; i < 4; i++)
        {
            Vector3 trv = forward * (ps[i] - pref1);
            if (texfit == TextureFit::TEXFIT_CONCRETETOP)
            {
                if (i == 0)
                    trvrefz = trv.z;
                texc[i] = Vector2(trv.x / 10.0, OnStrip(ROAD_CONCRETE, 0.5f + (trv.z - trvrefz) / 4.5f));
            }
            else
            {
                const float* strip = ROAD_PAINT[std::min(std::max(paint & 15, 0), ROAD_KINDS - 1)]; float v1 = strip[0], v2 = strip[1];
                if (paint & 16) std::swap(v1, v2);
                if (texfit == TextureFit::TEXFIT_ROADS1) { v1 = ROAD_S1[0]; v2 = ROAD_S1[1]; }
                if (texfit == TextureFit::TEXFIT_ROADS2) { v1 = ROAD_S2[0]; v2 = ROAD_S2[1]; }
                if (texfit == TextureFit::TEXFIT_ROADS3) { v1 = ROAD_S3[0]; v2 = ROAD_S3[1]; }
                if (texfit == TextureFit::TEXFIT_ROADS4) { v1 = ROAD_S4[0]; v2 = ROAD_S4[1]; }
                if ((paint & 15) == 8 && (texfit == TextureFit::TEXFIT_ROADS1 || texfit == TextureFit::TEXFIT_ROADS2 || texfit == TextureFit::TEXFIT_ROADS3 || texfit == TextureFit::TEXFIT_ROADS4)) { v1 = strip[0]; v2 = strip[0] + (strip[1] - strip[0]) * .10f; } // a gravel road has no paved edge
                if (texfit == TextureFit::TEXFIT_CONCRETEUNDER) { v1 = ROAD_CONCRETE[0]; v2 = ROAD_CONCRETE[1]; }
                // along the middle of the road, not the slanted end of a piece in a curve: corners 1 and 2 lie at the last point
                const float u = (float)((i == 1 || i == 2 ? lastrun : run) / ROAD_LONG);
                texc[i] = Vector2(u, i < 2 ? v1 : v2);
            }
        }
        return;
    }
    //default
    for (i = 0; i < 4; i++)
        texc[i] = Vector2(0, 0);
}

void ProceduralRoad::addCollisionQuad(Vector3 p1, Vector3 p2, Vector3 p3, Vector3 p4, ground_model_t* gm, bool flip)
{
    int triID = 0;
    if (flip)
    {
        triID = App::GetGameContext()->GetTerrain()->GetCollisions()->addCollisionTri(p1, p2, p4, gm);
        if (triID >= 0)
            registeredCollTris.push_back(triID);

        triID = App::GetGameContext()->GetTerrain()->GetCollisions()->addCollisionTri(p4, p2, p3, gm);
        if (triID >= 0)
            registeredCollTris.push_back(triID);
    }
    else
    {
        triID = App::GetGameContext()->GetTerrain()->GetCollisions()->addCollisionTri(p1, p2, p3, gm);
        if (triID >= 0)
            registeredCollTris.push_back(triID);

        triID = App::GetGameContext()->GetTerrain()->GetCollisions()->addCollisionTri(p1, p3, p4, gm);
        if (triID >= 0)
            registeredCollTris.push_back(triID);
    }
}

void ProceduralRoad::addCollisionQuad(Ogre::Vector3 p1, Ogre::Vector3 p2, Ogre::Vector3 p3, Ogre::Vector3 p4, std::string const& gm_name, bool flip /*= false*/)
{
    ground_model_t* gm = App::GetGameContext()->GetTerrain()->GetCollisions()->getGroundModelByString(gm_name);
    if (gm)
    {
        this->addCollisionQuad(p1, p2, p3, p4, gm, flip);
    }
    else
    {
        App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_TERRN, Console::CONSOLE_SYSTEM_WARNING, 
            fmt::format("ProceduralRoad::addCollisionQuad() - ground model '{}' does not exist", gm_name));
    }
}

void ProceduralRoad::createMesh()
{
    AxisAlignedBox aab;
    union
    {
        float* vertices;
        CoVertice_t* covertices;
    };
    /// Create the mesh via the MeshManager
    Ogre::String mesh_name = Ogre::String("RoadSystem-").append(Ogre::StringConverter::toString(mid));
    msh = MeshManager::getSingleton().createManual(mesh_name, ResourceGroupManager::DEFAULT_RESOURCE_GROUP_NAME);

    mainsub = msh->createSubMesh();
    mainsub->setMaterialName("road2");

    /// Define the vertices
    size_t vbufCount = (2 * 3 + 2) * vertexcount;
    vertices = (float*)malloc(vbufCount * sizeof(float));
    int i;
    //fill values
    for (i = 0; i < vertexcount; i++)
    {
        covertices[i].texcoord = tex[i];
        covertices[i].vertex = vertex[i];
        //normals are computed later
        covertices[i].normal = Vector3::ZERO;
        aab.merge(vertex[i]);
    }

    /// Define triangles
    size_t ibufCount = 3 * tricount;

    //compute normals
    for (i = 0; i < tricount && i * 3 + 2 < MAX_TRIS * 3; i++)
    {
        Vector3 v1, v2;
        v1 = covertices[tris[i * 3 + 1]].vertex - covertices[tris[i * 3]].vertex;
        v2 = covertices[tris[i * 3 + 2]].vertex - covertices[tris[i * 3]].vertex;
        v1 = v1.crossProduct(v2);
        v1.normalise();
        covertices[tris[i * 3]].normal += v1;
        covertices[tris[i * 3 + 1]].normal += v1;
        covertices[tris[i * 3 + 2]].normal += v1;
    }
    //normalize
    for (i = 0; i < vertexcount; i++)
    {
        covertices[i].normal.normalise();
    }

    /// Create vertex data structure for vertices shared between sub meshes
    msh->sharedVertexData = new VertexData();
    msh->sharedVertexData->vertexCount = vertexcount;

    /// Create declaration (memory format) of vertex data
    VertexDeclaration* decl = msh->sharedVertexData->vertexDeclaration;
    size_t offset = 0;
    decl->addElement(0, offset, VET_FLOAT3, VES_POSITION);
    offset += VertexElement::getTypeSize(VET_FLOAT3);
    decl->addElement(0, offset, VET_FLOAT3, VES_NORMAL);
    offset += VertexElement::getTypeSize(VET_FLOAT3);
    decl->addElement(0, offset, VET_FLOAT2, VES_TEXTURE_COORDINATES, 0);
    offset += VertexElement::getTypeSize(VET_FLOAT2);

    /// Allocate vertex buffer of the requested number of vertices (vertexCount)
    /// and bytes per vertex (offset)
    HardwareVertexBufferSharedPtr vbuf =
        HardwareBufferManager::getSingleton().createVertexBuffer(
            offset, msh->sharedVertexData->vertexCount, HardwareBuffer::HBU_STATIC_WRITE_ONLY);

    /// Upload the vertex data to the card
    vbuf->writeData(0, vbuf->getSizeInBytes(), vertices, true);

    /// Set vertex buffer binding so buffer 0 is bound to our vertex buffer
    VertexBufferBinding* bind = msh->sharedVertexData->vertexBufferBinding;
    bind->setBinding(0, vbuf);

    //for the face
    /// Allocate index buffer of the requested number of vertices (ibufCount)
    HardwareIndexBufferSharedPtr ibuf = HardwareBufferManager::getSingleton().
        createIndexBuffer(
            HardwareIndexBuffer::IT_16BIT,
            ibufCount,
            HardwareBuffer::HBU_STATIC_WRITE_ONLY);

    /// Upload the index data to the card
    ibuf->writeData(0, ibuf->getSizeInBytes(), tris.data(), true);

    /// Set parameters of the submesh
    mainsub->useSharedVertices = true;
    mainsub->indexData->indexBuffer = ibuf;
    mainsub->indexData->indexCount = ibufCount;
    mainsub->indexData->indexStart = 0;

    msh->_setBounds(aab, true);

    /// Notify Mesh object that it has been loaded
    msh->load();

    free(vertices);
};

