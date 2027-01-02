/*
    Rig It - things on a vehicle that open and close, and the inside of closed bodies.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).

    A hood, a tailgate or a hatch is drawn turned about its hinge; the soft body knows nothing about it. What loose
    items feel of it are walls: four corners given in the truck file's coordinates (x to the back from the front axle,
    y up from the ground, z to the left), each held by the three frame nodes nearest to it, so they ride along.
    The scripts (rigit_panels.as) say which walls there are and where they stand.
*/

#include "Actor.h"
#include "ActorManager.h"
#include "GameContext.h"

#include "FlexBody.h"
#include "GfxActor.h"

using namespace Ogre;
using namespace RoR;

/// Which frame nodes hold this place, and where it is between them
RigItSpot Actor::rigitSpot(Vector3 const& local)
{
    // a trailer has rails of its own (rigit/tools/trailer/common.py): 'tl_r0R' is at (1.50, 0.48, -0.45), tl_r1 to tl_r5 behind it
    const bool haul = this->getNodeByName("fr_A3Rd") < 0 && this->getNodeByName("tl_C") >= 0;
    const Vector3 first = haul ? Vector3(1.50f, 0.48f, -0.45f) : Vector3(0.90f, 0.305f, -0.44f);
    RigItSpot s; const int a3r = this->getNodeByName(haul ? "tl_r0R" : "fr_A3Rd"), a5r = this->getNodeByName(haul ? "tl_r4R" : "fr_A5Rd"), a3l = this->getNodeByName(haul ? "tl_r0L" : "fr_A3Ld");
    if (a3r < 0 || a5r < 0 || a3l < 0) { s.at = Vector3::ZERO; return s; }
    // the truck file's axes as the vehicle was built: 'fr_A3Rd' is at (0.90, 0.305, -0.44), A5 is behind it, L to its left
    const Vector3 r = ar_nodes_spawn_offsets[a3r]; const Vector3 x = (ar_nodes_spawn_offsets[a5r] - r).normalisedCopy(), z = (ar_nodes_spawn_offsets[a3l] - r).normalisedCopy(), y = z.crossProduct(x);
    const Vector3 want = r + x * (local.x - first.x) + y * (local.y - first.y) + z * (local.z - first.z);
    // the two cross-sections of the frame nearest to it
    int k0 = -1, k1 = -1; float d0 = 1e9f, d1 = 1e9f;
    for (auto& it : m_rigit_node_index)
    {
        const std::string& n = it.first; if (haul ? n.size() != 6 || n.compare(0, 4, "tl_r") != 0 || n[5] != 'R' : n.size() != 7 || n.compare(0, 3, "fr_") != 0 || n.compare(5, 2, "Rd") != 0) continue;
        if (this->getNodeByName(haul ? n.substr(0, 5) + "L" : n.substr(0, 5) + "Ld") < 0) continue;
        const float d = std::abs((ar_nodes_spawn_offsets[it.second] - want).dotProduct(x));
        if (d < d0) { k1 = k0; d1 = d0; k0 = it.second; d0 = d; } else if (d < d1) { k1 = it.second; d1 = d; }
    }
    if (k0 < 0 || k1 < 0) { k0 = a3r; k1 = a5r; }
    s.n[0] = k0; s.n[1] = this->getNodeByName(ar_nodes_name[k0].substr(0, 5) + (haul ? "L" : "Ld")); s.n[2] = k1;
    const Vector3 o = ar_nodes_spawn_offsets[s.n[0]], a = ar_nodes_spawn_offsets[s.n[1]] - o, b = ar_nodes_spawn_offsets[s.n[2]] - o, c = a.crossProduct(b).normalisedCopy();
    Matrix3 m; m.FromAxes(a, b, c); s.at = m.Inverse() * (want - o);
    return s;
}

/// A vehicle at rest is not drawn anew. Something on it moves: it has to be
void Actor::rigitStir() { if (ar_state == ActorState::LOCAL_SLEEPING) ar_state = ActorState::LOCAL_SIMULATED; if (ar_state == ActorState::LOCAL_SIMULATED) ar_sleep_counter = 0.f; }

void Actor::setPanel(std::string const& mesh, Vector3 hinge_a, Vector3 hinge_b, float angle)
{
    if (!m_gfx_actor) return;
    for (FlexBody* fb : m_gfx_actor->GetFlexbodies())
    {
        if (fb->getOrigMeshName() != mesh) continue;
        if (fb->fb_hinge == 0.f && angle != 0.f) { fb->fb_hinge_a = this->rigitSpot(hinge_a); fb->fb_hinge_b = this->rigitSpot(hinge_b); }
        if (fb->fb_hinge != angle) this->rigitStir();
        fb->fb_hinge = angle;
    }
}

void Actor::slidePanel(std::string const& mesh, Vector3 at, Vector3 move)
{
    if (!m_gfx_actor) return;
    for (FlexBody* fb : m_gfx_actor->GetFlexbodies())
    {
        if (fb->getOrigMeshName() != mesh) continue;
        this->rigitStir(); fb->fb_slide = move.squaredLength() > 1e-7f; if (fb->fb_slide) { fb->fb_slide_a = this->rigitSpot(at); fb->fb_slide_b = this->rigitSpot(at + move); }
    }
}

bool Actor::swingDoor(std::string const& mesh, float angle) { return m_gfx_actor && m_gfx_actor->SwingPanel(mesh, angle); }

void Actor::setWall(std::string const& id, Vector3 a, Vector3 b, Vector3 c, Vector3 d, bool floor)
{
    RigItWall* w = nullptr; for (RigItWall& q : m_rigit_walls) if (q.id == id) w = &q;
    if (!w) { m_rigit_walls.push_back(RigItWall()); w = &m_rigit_walls.back(); w->id = id; }
    const Vector3 p[4] = { a, b, c, d }; for (int i = 0; i < 4; i++) w->p[i] = this->rigitSpot(p[i]);
    w->floor = floor;
}

void Actor::removeWall(std::string const& id)
{
    for (size_t i = m_rigit_walls.size(); i-- > 0;) if (id.empty() || m_rigit_walls[i].id == id) m_rigit_walls.erase(m_rigit_walls.begin() + i);
}

void Actor::muteCabs(std::string const& nodes, bool mute)
{
    std::vector<int> list; for (String const& n : StringUtil::split(nodes, " ")) { const int i = this->getNodeByName(n); if (i >= 0) list.push_back(i); }
    auto has = [&](int n) { return std::find(list.begin(), list.end(), n) != list.end(); };
    if ((int)m_rigit_muted.size() != ar_num_collcabs) { App::GetGameContext()->GetActorManager()->SyncWithSimThread(); m_rigit_muted.resize(ar_num_collcabs, 0); }      // the physics read it, too
    for (int c = 0; c < ar_num_collcabs; c++) { const int t = ar_collcabs[c] * 3; if (has(ar_cabs[t]) && has(ar_cabs[t + 1]) && has(ar_cabs[t + 2])) m_rigit_muted[c] = mute; }
}
