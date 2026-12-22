/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    License: GPL-3.0-or-later.
*/

#include "DecalSkin.h"

#include "Application.h"

#include <OgreCamera.h>
#include <OgreHardwareBufferManager.h>
#include <OgreMaterialManager.h>
#include <OgreMeshManager.h>
#include <OgreRoot.h>
#include <OgreSceneNode.h>
#include <OgreSubMesh.h>
#include <OgreTechnique.h>
#include <algorithm>
#include <cmath>
#include <map>

using namespace Ogre;
using namespace RoR;

static const char* DECAL_RG = "RigItItemsRG";
static const Vector3 FACE_A[DECAL_FACES] = { Vector3(1,0,0), Vector3(-1,0,0), Vector3(0,0,1), Vector3(0,0,1), Vector3(0,0,-1) };  // to the right as you look at it
static const Vector3 FACE_B[DECAL_FACES] = { Vector3(0,1,0), Vector3(0,1,0), Vector3(1,0,0), Vector3(0,1,0), Vector3(0,1,0) };     // up
static const Vector3 FACE_N[DECAL_FACES] = { Vector3(0,0,1), Vector3(0,0,-1), Vector3(0,1,0), Vector3(-1,0,0), Vector3(1,0,0) };   // towards you
static const float   LEAN[DECAL_FACES] = { 0.34f, 0.34f, 0.7f, 0.34f, 0.34f }; // panels turned away further than 70 degrees don't take a decal from this side; from above 45, so a stripe on the hood doesn't run up the windshield posts
static const float   LIFT = 0.0002f; // film thickness, metres. More would open gaps along the creases; depth bias does the rest

// ------------------------------------------------------------------ the painted part of a mesh

static void ReadVertices(VertexData* vd, std::vector<Vector3>& pos, std::vector<Vector3>& nor, std::vector<Vector2>& uv)
{
    auto read = [vd](VertexElementSemantic what, int floats, std::vector<float>& out)
    {
        out.assign(vd->vertexCount * floats, 0.f);
        const VertexElement* e = vd->vertexDeclaration->findElementBySemantic(what);
        if (!e || VertexElement::getTypeCount(e->getType()) < floats) return;
        HardwareVertexBufferSharedPtr buf = vd->vertexBufferBinding->getBuffer(e->getSource());
        std::vector<uchar> raw(buf->getSizeInBytes());
        buf->readData(0, raw.size(), raw.data());
        for (size_t i = 0; i < vd->vertexCount; i++)
            memcpy(&out[i * floats], &raw[(vd->vertexStart + i) * buf->getVertexSize() + e->getOffset()], floats * sizeof(float));
    };
    std::vector<float> p, n, t;
    read(VES_POSITION, 3, p); read(VES_NORMAL, 3, n); read(VES_TEXTURE_COORDINATES, 2, t);
    for (size_t i = 0; i < vd->vertexCount; i++)
    {
        pos.push_back(Vector3(&p[i * 3])); nor.push_back(Vector3(&n[i * 3])); uv.push_back(Vector2(t[i * 2], t[i * 2 + 1]));
    }
}

std::shared_ptr<const PaintPanel> PaintPanel::Get(std::string const& name, std::string const& resource_group)
{
    static std::map<std::string, std::shared_ptr<const PaintPanel>> s_known;
    auto it = s_known.find(name);
    if (it != s_known.end()) return it->second;

    MeshPtr mesh = MeshManager::getSingleton().load(name, resource_group);
    auto panel = std::make_shared<PaintPanel>();
    std::vector<Vector2> uv; std::vector<int>& all = panel->all;
    if (mesh->sharedVertexData) ReadVertices(mesh->sharedVertexData, panel->pos, panel->normals, uv);
    for (SubMesh* sm : mesh->getSubMeshes())
    {
        size_t base = 0;
        if (!sm->useSharedVertices) { base = panel->pos.size(); ReadVertices(sm->vertexData, panel->pos, panel->normals, uv); }
        if (!sm->indexData || !sm->indexData->indexBuffer) continue;
        HardwareIndexBufferSharedPtr ib = sm->indexData->indexBuffer;
        std::vector<uchar> raw(ib->getSizeInBytes());
        ib->readData(0, raw.size(), raw.data());
        const bool wide = ib->getType() == HardwareIndexBuffer::IT_32BIT;
        const bool palette = sm->getMaterialName().find("palette") != std::string::npos;
        for (size_t i = 0; i + 2 < sm->indexData->indexCount; i += 3)
        {
            Tri t; bool ok = true;
            for (int k = 0; k < 3; k++)
            {
                const size_t at = sm->indexData->indexStart + i + k;
                t.v[k] = (int)(base + (wide ? ((const uint32*)raw.data())[at] : ((const uint16*)raw.data())[at]));
                ok = ok && t.v[k] < (int)panel->pos.size();
            }
            if (!ok) continue;
            for (int k = 0; k < 3; k++) all.push_back(t.v[k]);
            panel->painted.push_back(-1);
            // the first two swatches of the palette are the paint, everything else is trim, chrome, rubber...
            const Vector2 c = uv[t.v[0]];
            const int swatch = (int)(c.y * 4.f) * 4 + (int)(c.x * 4.f);
            if (!palette || swatch > 1) continue;
            t.lower = swatch == 1; t.seen = 0;
            t.normal = (panel->pos[t.v[1]] - panel->pos[t.v[0]]).crossProduct(panel->pos[t.v[2]] - panel->pos[t.v[0]]);
            if (t.normal.normalise() < 1e-9f) continue;
            panel->painted.back() = (int)panel->tris.size();
            panel->tris.push_back(t);
        }
    }
    for (Vector3 const& p : panel->pos) panel->radius = std::max(panel->radius, p.length());
    panel->FindVisible();
    s_known[name] = panel;
    return panel;
}

/// Look at the part by itself from each side, in a coarse grid: what is hidden behind other metal (the inside of a
/// bed wall, a wheel well) takes no decal from there.
void PaintPanel::FindVisible()
{
    for (int f = 0; f < DECAL_FACES && !tris.empty(); f++)
    {
        std::vector<Vector3> q(pos.size()); Vector3 lo(1e9f), hi(-1e9f);
        for (size_t i = 0; i < pos.size(); i++) { q[i] = Vector3(pos[i].dotProduct(FACE_A[f]), pos[i].dotProduct(FACE_B[f]), pos[i].dotProduct(FACE_N[f])); lo.makeFloor(q[i]); hi.makeCeil(q[i]); }
        const float cell = std::max(0.012f, std::max(hi.x - lo.x, hi.y - lo.y) / 420.f);
        const int W = (int)((hi.x - lo.x) / cell) + 2, H = (int)((hi.y - lo.y) / cell) + 2;
        std::vector<float> top(W * H, -1e9f);
        for (size_t i = 0; i + 2 < all.size(); i += 3)
        {
            const Vector3 &a = q[all[i]], &b = q[all[i+1]], &c = q[all[i+2]];
            const float area = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
            if (std::fabs(area) < 1e-9f) continue;
            const int x0 = std::max(0, (int)((std::min(a.x, std::min(b.x, c.x)) - lo.x) / cell)), x1 = std::min(W - 1, (int)((std::max(a.x, std::max(b.x, c.x)) - lo.x) / cell) + 1);
            const int y0 = std::max(0, (int)((std::min(a.y, std::min(b.y, c.y)) - lo.y) / cell)), y1 = std::min(H - 1, (int)((std::max(a.y, std::max(b.y, c.y)) - lo.y) / cell) + 1);
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++)
            {
                const float px = lo.x + (x + 0.5f) * cell, py = lo.y + (y + 0.5f) * cell;
                const float wb = ((px - a.x) * (c.y - a.y) - (c.x - a.x) * (py - a.y)) / area, wc = ((b.x - a.x) * (py - a.y) - (px - a.x) * (b.y - a.y)) / area;
                if (wb < 0.f || wc < 0.f || wb + wc > 1.f) continue;
                float& z = top[y * W + x]; z = std::max(z, a.z + wb * (b.z - a.z) + wc * (c.z - a.z));
            }
        }
        static const float SPOT[7][3] = { {.34f,.33f,.33f}, {.7f,.15f,.15f}, {.15f,.7f,.15f}, {.15f,.15f,.7f}, {.46f,.46f,.08f}, {.46f,.08f,.46f}, {.08f,.46f,.46f} };
        for (Tri& t : tris)
        {
            if (t.normal.dotProduct(FACE_N[f]) < LEAN[f]) continue;
            int clear = 0;
            for (int s = 0; s < 7; s++)
            {
                const Vector3 p = q[t.v[0]] * SPOT[s][0] + q[t.v[1]] * SPOT[s][1] + q[t.v[2]] * SPOT[s][2];
                if (p.z > top[(int)((p.y - lo.y) / cell) * W + (int)((p.x - lo.x) / cell)] - 0.025f) clear++;
            }
            if (clear > 2) t.seen |= 1 << f; // one spot may peep past an edge
        }
    }
}

// ------------------------------------------------------------------ cutting and laying the film

DecalSkin::DecalSkin(std::shared_ptr<const PaintPanel> panel, std::vector<DecalQuad> const& quads, Vector3 const& to_truck, float dirt)
    : m_panel(panel)
{
    struct P { float s, t, w[3]; };
    std::vector<uint16> idx; std::vector<P> poly, next;
    for (DecalQuad const& d : quads)
    {
        const float det = d.u.x * d.v.y - d.u.y * d.v.x;
        if (d.face < 0 || d.face >= DECAL_FACES || std::fabs(det) < 1e-9f) continue;
        const Vector3 &A = FACE_A[d.face], &B = FACE_B[d.face], &N = FACE_N[d.face];
        const Vector2 half(std::fabs(d.u.x) + std::fabs(d.v.x), std::fabs(d.u.y) + std::fabs(d.v.y));
        for (PaintPanel::Tri const& t : panel->tris)
        {
            if (!(t.seen & (1 << d.face))) continue;
            poly.clear(); bool l = true, r = true, o = true, u = true; float depth = 0.f;
            for (int k = 0; k < 3; k++)
            {
                const Vector3 q = panel->pos[t.v[k]] + to_truck; const Vector2 e(q.dotProduct(A) - d.at.x, q.dotProduct(B) - d.at.y);
                l = l && e.x < -half.x; r = r && e.x > half.x; u = u && e.y < -half.y; o = o && e.y > half.y; depth += q.dotProduct(N) / 3.f;
                P p; p.s = (e.x * d.v.y - e.y * d.v.x) / det; p.t = (d.u.x * e.y - d.u.y * e.x) / det; p.w[0] = k == 0; p.w[1] = k == 1; p.w[2] = k == 2; poly.push_back(p);
            }
            if (l || r || o || u || depth < d.far_ || depth > d.near_) continue;
            for (int side = 0; side < 4 && poly.size() > 2; side++)
            {
                auto in = [side](P const& p) { return 1.f - (side == 0 ? p.s : side == 1 ? -p.s : side == 2 ? p.t : -p.t); };
                next.clear();
                for (size_t i = 0; i < poly.size(); i++)
                {
                    P const& a = poly[i]; P const& b = poly[(i + 1) % poly.size()]; const float da = in(a), db = in(b);
                    if (da >= 0.f) next.push_back(a);
                    if ((da >= 0.f) != (db >= 0.f)) { const float k = da / (da - db); P m; m.s = a.s + (b.s - a.s) * k; m.t = a.t + (b.t - a.t) * k; for (int j = 0; j < 3; j++) m.w[j] = a.w[j] + (b.w[j] - a.w[j]) * k; next.push_back(m); }
                }
                poly.swap(next);
            }
            if (poly.size() < 3 || m_corners.size() + poly.size() > 65000) continue;
            const uint16 first = (uint16)m_corners.size();
            for (P const& p : poly)
            {
                Corner c; c.colour = d.colour; c.lower = t.lower;
                for (int j = 0; j < 3; j++) { c.v[j] = t.v[j]; c.w[j] = p.w[j]; }
                c.u = d.uv[0] + (d.uv[2] - d.uv[0]) * (p.s + 1.f) * 0.5f; c.t = d.uv[3] + (d.uv[1] - d.uv[3]) * (p.t + 1.f) * 0.5f;
                m_corners.push_back(c);
            }
            for (size_t i = 1; i + 1 < poly.size(); i++) { idx.push_back(first); idx.push_back(first + (uint16)i); idx.push_back(first + (uint16)i + 1); }
        }
    }
    if (m_corners.empty()) return;

    HardwareBufferManager& hbm = HardwareBufferManager::getSingleton();
    VertexData* vd = OGRE_NEW VertexData(); mRenderOp.vertexData = vd; vd->vertexCount = m_corners.size();
    vd->vertexDeclaration->addElement(0, 0, VET_FLOAT3, VES_POSITION);
    vd->vertexDeclaration->addElement(0, 12, VET_FLOAT3, VES_NORMAL);
    vd->vertexDeclaration->addElement(1, 0, VET_COLOUR, VES_DIFFUSE);
    vd->vertexDeclaration->addElement(1, 4, VET_FLOAT2, VES_TEXTURE_COORDINATES);
    m_shape_buf = hbm.createVertexBuffer(24, vd->vertexCount, HardwareBuffer::HBU_DYNAMIC_WRITE_ONLY_DISCARDABLE);
    m_look_buf  = hbm.createVertexBuffer(12, vd->vertexCount, HardwareBuffer::HBU_DYNAMIC_WRITE_ONLY_DISCARDABLE);
    vd->vertexBufferBinding->setBinding(0, m_shape_buf); vd->vertexBufferBinding->setBinding(1, m_look_buf);
    IndexData* id = OGRE_NEW IndexData(); mRenderOp.indexData = id; id->indexCount = idx.size();
    id->indexBuffer = hbm.createIndexBuffer(HardwareIndexBuffer::IT_16BIT, idx.size(), HardwareBuffer::HBU_STATIC_WRITE_ONLY);
    id->indexBuffer->writeData(0, idx.size() * sizeof(uint16), idx.data(), true);
    mRenderOp.operationType = RenderOperation::OT_TRIANGLE_LIST; mRenderOp.useIndexes = true;

    const float r = panel->radius; this->setBoundingBox(AxisAlignedBox(-r, -r, -r, r, r, r));
    this->setMaterial(GetMaterial()); this->setCastShadows(false); this->setQueryFlags(0); this->setRenderingDistance(260.f);
    this->Follow(nullptr, nullptr); this->Upload(); this->SetDirt(dirt);
}

DecalSkin::~DecalSkin()
{
    if (this->isAttached()) this->detachFromParent();
    OGRE_DELETE mRenderOp.vertexData; OGRE_DELETE mRenderOp.indexData;
}

void DecalSkin::Follow(Vector3 const* pos, Vector3 const* normals)
{
    if (!pos) { pos = m_panel->pos.data(); normals = m_panel->normals.data(); }
    m_live.resize(m_corners.size() * 6); float* o = m_live.data();
    for (Corner const& c : m_corners)
    {
        const Vector3 n = (normals[c.v[0]] * c.w[0] + normals[c.v[1]] * c.w[1] + normals[c.v[2]] * c.w[2]).normalisedCopy();
        const Vector3 p = pos[c.v[0]] * c.w[0] + pos[c.v[1]] * c.w[1] + pos[c.v[2]] * c.w[2] + n * LIFT;
        *o++ = p.x; *o++ = p.y; *o++ = p.z; *o++ = n.x; *o++ = n.y; *o++ = n.z;
    }
}

void DecalSkin::Upload()
{
    if (!m_live.empty()) m_shape_buf->writeData(0, m_live.size() * sizeof(float), m_live.data(), true);
}

/// Mud covers the film as it covers the paint below it (same shares as in MakePaintTexture)
void DecalSkin::SetDirt(float dirt)
{
    dirt = Math::Clamp(dirt, 0.f, 1.f) * 0.85f;
    if (m_corners.empty() || std::fabs(dirt - m_dirt) < 0.004f) return;
    m_dirt = dirt;
    struct Look { uint32 colour; float u, v; };
    std::vector<Look> look(m_corners.size()); const ColourValue mud(0.33f, 0.25f, 0.17f);
    for (size_t i = 0; i < look.size(); i++)
    {
        Corner const& c = m_corners[i]; const float d = dirt * (c.lower ? 1.f : 0.85f);
        ColourValue k = c.colour * (1.f - d) + mud * d; k.a = 1.f; k.saturate();
        Root::getSingleton().convertColourValue(k, &look[i].colour); look[i].u = c.u; look[i].v = c.t;
    }
    m_look_buf->writeData(0, look.size() * sizeof(Look), look.data(), true);
}

/// See-through things are drawn far to near: a touch further away than the windows of the same panel
Real DecalSkin::getSquaredViewDepth(Camera const* cam) const { return mParentNode ? mParentNode->getSquaredViewDepth(cam) * 1.01f + 0.01f : 0.f; }

MaterialPtr DecalSkin::GetMaterial()
{
    MaterialPtr mat = MaterialManager::getSingleton().getByName("rigit_decal", DECAL_RG);
    if (mat) return mat;
    mat = MaterialManager::getSingleton().create("rigit_decal", DECAL_RG);
    Pass* pass = mat->getTechnique(0)->getPass(0);
    pass->setAmbient(ColourValue::White); pass->setDiffuse(ColourValue::White); pass->setSpecular(ColourValue::Black);
    pass->setVertexColourTracking(TVC_AMBIENT | TVC_DIFFUSE);
    pass->setSceneBlending(SBT_TRANSPARENT_ALPHA); pass->setDepthWriteEnabled(false); pass->setDepthBias(4.f, 2.f);
    TextureUnitState* tex = pass->createTextureUnitState("rigit_decals.dds");
    tex->setTextureAddressingMode(TextureUnitState::TAM_CLAMP);
    mat->setReceiveShadows(false);
    return mat;
}

// ------------------------------------------------------------------ pointing at the truck

void RoR::PickPanel(PaintPanel const& panel, Vector3 const* pos, Vector3 const& centre, Vector3 const& to_truck, Vector3 const& from, Vector3 const& dir, DecalHit& best)
{
    const Vector3 o = from - centre;
    for (size_t i = 0; i < panel.painted.size(); i++)
    {
        const int* w = &panel.all[i * 3];
        const Vector3 a = pos[w[0]], e1 = pos[w[1]] - a, e2 = pos[w[2]] - a, h = dir.crossProduct(e2); const float det = e1.dotProduct(h);
        if (det < 1e-9f) continue; // edge on, or seen from behind
        const Vector3 s = o - a, q = s.crossProduct(e1); const float u = s.dotProduct(h) / det, v = dir.dotProduct(q) / det, d = e2.dotProduct(q) / det;
        if (u < 0.f || v < 0.f || u + v > 1.f || d < 0.f || d >= best.distance) continue;
        best.distance = d; best.face = -1; if (panel.painted[i] < 0) continue;
        PaintPanel::Tri const& t = panel.tris[panel.painted[i]];
        const Vector3 at = panel.pos[w[0]] * (1.f - u - v) + panel.pos[w[1]] * u + panel.pos[w[2]] * v + to_truck;
        // the outside of the truck, not the far wall of the cab or the bed
        const bool out[DECAL_FACES] = { at.z > 0.3f, at.z < -0.3f, at.y > 0.85f, at.x < 1.3f, at.x > 1.9f }; float most = 0.f;
        for (int f = 0; f < DECAL_FACES; f++)
            if (out[f] && (t.seen & (1 << f)) && t.normal.dotProduct(FACE_N[f]) > most) { most = t.normal.dotProduct(FACE_N[f]); best.face = f; }
        best.normal = t.normal; best.at = at;
    }
}

std::vector<DecalQuad> RoR::DecalQuadsFromNumbers(std::vector<float> const& n)
{
    std::vector<DecalQuad> out;
    for (size_t i = 0; i + DECAL_QUAD_FLOATS <= n.size(); i += DECAL_QUAD_FLOATS)
    {
        const float* f = &n[i]; DecalQuad q;
        q.face = (int)f[0]; q.at = Vector2(f[1], f[2]); q.u = Vector2(f[3], f[4]); q.v = Vector2(f[5], f[6]);
        for (int k = 0; k < 4; k++) q.uv[k] = f[7 + k];
        q.colour = ColourValue(f[11], f[12], f[13], 1.f); q.far_ = f[14]; q.near_ = f[15];
        out.push_back(q);
    }
    return out;
}
