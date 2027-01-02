/*
    Rig It - vehicles made of parts.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).

    A truck file can hold every part a vehicle may ever have, each in its own `section`. The section's name is
    the condition for using it: part names joined by '&', with '!' in front of parts that must be missing, e.g.
        section -1 axle&f1          ; rear axle, position for frame 1
        section -1 cab&fender_L     ; brackets between the cab and the left fender
        section -1 !engine_i4&!engine_v8
    The vehicle's config string lists the installed parts, joined by '+': "f1+cab_single+bed_long+engine_i4+...".
    Sections called `Name=f1+cab+...` are ready-made vehicles for the vehicle list; `Standard=` is the default.

    Taking a part off or fitting one builds the vehicle again from the new list, in the same place and in the same
    moment: nodes both versions share keep their exact position and speed, bent beams stay bent, wheels keep
    turning, and whatever was holding the vehicle (the workshop lift) keeps holding it.
*/

#include "Actor.h"

#include "Application.h"
#include "ActorManager.h"
#include "ActorSpawner.h"
#include "DecalSkin.h"
#include "Engine.h"
#include "FlexBody.h"
#include "GameContext.h"
#include "GfxActor.h"
#include "GfxScene.h"
#include "LooseItem.h"
#include "RigDef_File.h"

#include <OgreMaterialManager.h>
#include <OgreSubEntity.h>
#include <OgreTechnique.h>
#include <OgreTextureManager.h>
#include <OgreTimer.h>
#include <algorithm>
#include <set>

using namespace Ogre;
using namespace RoR;

// ------------------------------------------------------------------ which sections to use

static std::vector<std::string> SplitOn(std::string const& s, char c)
{
    std::vector<std::string> out; size_t at = 0;
    while (at <= s.size())
    {
        size_t e = s.find(c, at); if (e == std::string::npos) e = s.size();
        if (e > at) out.push_back(s.substr(at, e - at));
        at = e + 1;
    }
    return out;
}

bool RoR::RigItSelectModules(std::string config, RigDef::DocumentPtr def, std::list<std::shared_ptr<RigDef::Document::Module>>& out)
{
    if (config.find('+') == std::string::npos && config.find('=') == std::string::npos)
    {
        for (auto& m : def->user_modules) if (m.first.compare(0, 9, "Standard=") == 0) config = m.first;
        if (config.find('=') == std::string::npos) return false; // an ordinary vehicle
    }
    if (config.find('=') != std::string::npos) config = config.substr(config.find('=') + 1);
    std::set<std::string> have;
    for (std::string& p : SplitOn(config, '+')) have.insert(p);
    for (auto& m : def->user_modules)
    {
        if (m.first.find('=') != std::string::npos) continue;
        bool wanted = true;
        for (std::string& p : SplitOn(m.first, '&'))
            wanted = wanted && (p[0] == '!' ? have.count(p.substr(1)) == 0 : have.count(p) == 1);
        if (wanted) out.push_back(m.second);
    }
    return true;
}

// ------------------------------------------------------------------ rebuilding in place

int Actor::getNodeByName(std::string const& name)
{
    if (m_rigit_node_index.empty())
        for (int i = 0; i < ar_num_nodes; i++) if (!ar_nodes_name[i].empty()) m_rigit_node_index[ar_nodes_name[i]] = i;
    auto it = m_rigit_node_index.find(name);
    return it == m_rigit_node_index.end() ? -1 : it->second;
}

int Actor::getWheelByNode(std::string const& axis_node)
{
    const int n = this->getNodeByName(axis_node);
    for (int i = 0; n >= 0 && i < ar_num_wheels; i++)
        if (ar_wheels[i].wh_axis_node_0->pos == n || ar_wheels[i].wh_axis_node_1->pos == n) return i;
    return -1;
}

void Actor::setSpringCondition(std::string const& a, std::string const& b, float spring, float damping)
{
    const int na = this->getNodeByName(a), nb = this->getNodeByName(b);
    for (int i = 0; na >= 0 && nb >= 0 && i < ar_num_shocks; i++)
    {
        const beam_t& beam = ar_beams[ar_shocks[i].beamid];
        if ((i < (int)m_rigit_shocks.size() ? m_rigit_shocks[i].first + m_rigit_shocks[i].second : beam.k + beam.d) < 500.f) continue; // a bump stop, not a spring
        if ((beam.p1->pos == na && beam.p2->pos == nb) || (beam.p1->pos == nb && beam.p2->pos == na)) { this->setShockCondition(i, spring, damping); return; }
    }
}

void Actor::setBeamLength(std::string const& a, std::string const& b, float times)
{
    const int na = this->getNodeByName(a), nb = this->getNodeByName(b); if (na < 0 || nb < 0) return;
    times = Math::Clamp(times, 0.7f, 1.4f); float& now = m_rigit_len.emplace(std::make_pair(a, b), 1.f).first->second; if (now == times) return; const float by = times / now; now = times;
    for (int i = 0; i < ar_num_beams; i++)
    {
        beam_t& m = ar_beams[i]; if (!m.p1 || !m.p2 || m.bm_inter_actor || !((m.p1->pos == na && m.p2->pos == nb) || (m.p1->pos == nb && m.p2->pos == na))) continue;
        if (m.bounded == SHOCK1 && m.k + m.d < 500.f) continue; // a bump stop: it stays where the metal is
        m.L *= by; m.refL *= by;
    }
}

/// Take over position, speed and damage from the vehicle this one replaces
void Actor::rigitTakeOver(Actor& old, std::string const& fresh)
{
    // where the old one stands: three frame nodes both share
    const char* REF[3] = { "fr_A2Rd", "fr_A3Rd", "fr_A2Ld" };
    if (old.isBike() && this->isBike()) { REF[0] = "fr_A3Rd"; REF[1] = "fr_A5Rd"; REF[2] = "fr_A3Ld"; }
    int o[3], n[3];
    { const auto were = old.m_rigit_len; for (auto& l : were) old.setBeamLength(l.first.first, l.first.second, 1.f); } // the script sets them again, from scratch
    for (int i = 0; i < 3; i++) { o[i] = old.getNodeByName(REF[i]); n[i] = this->getNodeByName(REF[i]); if (o[i] < 0 || n[i] < 0) return; }
    auto basis = [](Vector3 const& a, Vector3 const& b, Vector3 const& c)
    {
        Vector3 x = (b - a).normalisedCopy(), y = x.crossProduct(c - a).normalisedCopy(), z = x.crossProduct(y);
        Matrix3 m; m.FromAxes(x, y, z); return m;
    };
    const Matrix3 turn = basis(old.ar_nodes[o[0]].RelPosition, old.ar_nodes[o[1]].RelPosition, old.ar_nodes[o[2]].RelPosition)
        * basis(ar_nodes_spawn_offsets[n[0]], ar_nodes_spawn_offsets[n[1]], ar_nodes_spawn_offsets[n[2]]).Transpose();
    const Vector3 at = old.ar_nodes[o[0]].RelPosition, from = ar_nodes_spawn_offsets[n[0]], drift = old.ar_nodes[o[0]].Velocity;

    ar_origin = old.ar_origin;
    std::vector<int> twin(ar_num_nodes, -1);
    for (int i = 0; i < ar_num_nodes; i++)
    {
        if (ar_nodes_name[i].empty()) continue;
        if (!fresh.empty() && ar_nodes_name[i].compare(0, fresh.size(), fresh) == 0) continue;
        const int j = old.getNodeByName(ar_nodes_name[i]);
        if (j >= 0 && ((ar_nodes_spawn_offsets[i] - from) - (old.ar_nodes_spawn_offsets[j] - old.ar_nodes_spawn_offsets[o[0]])).squaredLength() < 1e-5f) twin[i] = j;
    }
    for (int w = 0; w < ar_num_wheels; w++)
    {
        wheel_t& nw = ar_wheels[w];
        const int a = twin[nw.wh_axis_node_0->pos], b = twin[nw.wh_axis_node_1->pos];
        if (a < 0 || b < 0) continue;
        for (int v = 0; v < old.ar_num_wheels; v++)
        {
            wheel_t& ow = old.ar_wheels[v];
            if (ow.wh_axis_node_0->pos != a || ow.wh_axis_node_1->pos != b || ow.wh_num_nodes != nw.wh_num_nodes || ow.wh_num_rim_nodes != nw.wh_num_rim_nodes) continue;
            for (int j = 0; j < nw.wh_num_nodes; j++) twin[nw.wh_nodes[j]->pos] = ow.wh_nodes[j]->pos;
            for (int j = 0; j < nw.wh_num_rim_nodes; j++) twin[nw.wh_rim_nodes[j]->pos] = ow.wh_rim_nodes[j]->pos;
            nw.wh_speed = ow.wh_speed; nw.wh_avg_speed = ow.wh_avg_speed; nw.wh_net_rp = ow.wh_net_rp;
        }
    }
    for (int i = 0; i < ar_num_nodes; i++)
    {
        node_t& node = ar_nodes[i];
        if (twin[i] >= 0) { node.RelPosition = old.ar_nodes[twin[i]].RelPosition; node.Velocity = old.ar_nodes[twin[i]].Velocity; }
        else { node.RelPosition = at + turn * (ar_nodes_spawn_offsets[i] - from); node.Velocity = drift; }
        node.AbsPosition = node.RelPosition + ar_origin;
        node.Forces = Vector3::ZERO;
        if (twin[i] >= 0 && old.m_bike.held) node.nd_immovable = old.ar_nodes[twin[i]].nd_immovable;
    }
    if (old.m_bike.state > 0 && m_bike.state > 0) { const RigItBike& a = old.m_bike; RigItBike& b = m_bike; b.held = a.held; b.down = a.down; b.up = a.up; b.want = a.want; b.lean = b.was = a.lean; b.fresh = a.fresh; b.most = a.most; m_bike_sit = old.m_bike_sit; m_ride = old.m_ride; m_ride.local.clear(); }
    // bent and broken metal stays that way
    std::map<std::pair<int, int>, int> beams;
    for (int i = 0; i < old.ar_num_beams; i++)
    {
        const beam_t& b = old.ar_beams[i];
        if (b.p1 && b.p2 && !b.bm_inter_actor && b.bm_type == BEAM_NORMAL && !b.bm_disabled) beams[std::make_pair(std::min(b.p1->pos, b.p2->pos), std::max(b.p1->pos, b.p2->pos))] = i;
    }
    for (int i = 0; i < ar_num_beams; i++)
    {
        beam_t& b = ar_beams[i];
        if (!b.p1 || !b.p2 || b.bm_type != BEAM_NORMAL || b.bm_inter_actor) continue;
        const int p = twin[b.p1->pos], q = twin[b.p2->pos]; if (p < 0 || q < 0) continue;
        auto it = beams.find(std::make_pair(std::min(p, q), std::max(p, q)));
        if (it == beams.end()) continue;
        b.L = old.ar_beams[it->second].L;
        if (old.ar_beams[it->second].bm_broken) { b.bm_broken = true; b.bm_disabled = true; }
    }
    if (ar_engine && old.ar_engine)
    {
        ar_engine->takeOver(*old.ar_engine.GetRef());
    }
    ar_parking_brake = old.ar_parking_brake; ar_brake = old.ar_brake;
    ar_wipers = old.ar_wipers; ar_wiper_phase = old.ar_wiper_phase; ar_wiper_strokes = old.ar_wiper_strokes;
    ar_hydro_dir_state = old.ar_hydro_dir_state; ar_hydro_dir_command = old.ar_hydro_dir_command;
    this->UpdateBoundingBoxes();
    this->calculateAveragePosition();
    m_avg_node_position_prev = m_avg_node_position; m_avg_node_velocity = old.m_avg_node_velocity;
    ar_state = ActorState::LOCAL_SIMULATED; ar_sleep_counter = 0.f;
}

ActorPtr GameContext::RigItRebuild(ActorPtr old, std::string const& config, std::string const& fresh)
{
    if (!old || old->ar_state == ActorState::DISPOSED) return nullptr;
    Ogre::Timer timer;
    m_actor_manager.SyncWithSimThread();

    ActorSpawnRequest rq;
    rq.asr_filename = old->ar_filename; rq.asr_config = config; rq.asr_enter = false;
    rq.asr_position = old->ar_nodes[0].AbsPosition;
    rq.asr_origin = ActorSpawnRequest::Origin::SAVEGAME; // no height adjustment, no seat
    ActorPtr fresh_actor = this->SpawnActor(rq);
    if (!fresh_actor || fresh_actor->ar_num_nodes == 0) return nullptr;
    fresh_actor->rigitTakeOver(*old.GetRef(), fresh);
    for (int i = 0; i < Actor::RIGIT_PROPS; i++) // jacks and stands stay where they are
    {
        Actor::RigItProp p = old->m_props[i]; if (!p.on || p.gone) continue;
        p.na = fresh_actor->getNodeByName(p.a); p.nb = p.b.empty() ? p.na : fresh_actor->getNodeByName(p.b); if (p.na >= 0 && p.nb >= 0) fresh_actor->m_props[i] = p;
    }
    for (LooseItemPtr& it : m_actor_manager.GetLooseItems().GetItems()) if (it->getStrapped() == old->ar_instance_id) it->MoveStrap(*old.GetRef(), *fresh_actor.GetRef());

    // whoever holds the old one by a hook (the lift) takes hold of the same spot on the new one
    struct Grip { ActorPtr by; int hook; int node; float length; };
    std::vector<Grip> grips;
    for (ActorPtr& a : m_actor_manager.GetActors())
        for (int h = 0; h < (int)a->ar_hooks.size(); h++)
        {
            hook_t& k = a->ar_hooks[h];
            if (a == old || k.hk_locked == UNLOCKED || k.hk_locked_actor != old || !k.hk_lock_node) continue;
            const int n = fresh_actor->getNodeByName(old->ar_nodes_name[k.hk_lock_node->pos]);
            if (n >= 0) grips.push_back({ a, h, n, k.hk_beam->L });
        }

    for (Grip& g : grips) g.by->wakeUp(); // one that has dozed off would not let go of the old vehicle, and hang on to something that is gone
    const bool seated = (old == m_player_actor);
    if (seated) this->ChangePlayerActor(fresh_actor);
    this->DeleteActor(old);

    for (Grip& g : grips)
    {
        hook_t& k = g.by->ar_hooks[g.hook];
        if (k.hk_locked != UNLOCKED) continue;
        k.hk_lock_node = &fresh_actor->ar_nodes[g.node]; k.hk_locked_actor = fresh_actor; k.hk_locked = LOCKED;
        k.hk_beam->p2 = k.hk_lock_node; k.hk_beam->bm_inter_actor = true; k.hk_beam->L = g.length; k.hk_beam->bm_disabled = false;
        g.by->AddInterActorBeam(k.hk_beam, fresh_actor, ActorLinkingRequestType::HOOK_LOCK);
    }
    LOG("[RigIt] rebuilt in " + TOSTRING(timer.getMilliseconds()) + " ms, " + TOSTRING(fresh_actor->ar_num_nodes) + " nodes, " + TOSTRING(fresh_actor->ar_num_beams) + " beams");
    return fresh_actor;
}

// ------------------------------------------------------------------ paint, part by part

/// One material per colour and dirt level, shared by every part (on a vehicle or lying about) that looks like that.
MaterialPtr RoR::RigItPaintMaterial(MaterialPtr const& base, std::string const& family, ColourValue main, ColourValue lower, float dirt, ColourValue trim)
{
    auto q = [](float v) { return (int)(Math::Clamp(v, 0.f, 1.f) * 63.f + 0.5f); };
    char key[96];
    snprintf(key, sizeof(key), "rigit_paint_%s_%02x%02x%02x_%02x%02x%02x_%02x", family.c_str(), q(main.r), q(main.g), q(main.b), q(lower.r), q(lower.g), q(lower.b), (int)(Math::Clamp(dirt, 0.f, 1.f) * 20.f + 0.5f));
    if (trim.r >= 0.f) snprintf(key + strlen(key), sizeof(key) - strlen(key), "_%02x%02x%02x", q(trim.r), q(trim.g), q(trim.b));
    const std::string& rg = ResourceGroupManager::INTERNAL_RESOURCE_GROUP_NAME;
    MaterialPtr mat = MaterialManager::getSingleton().getByName(key, rg);
    if (mat) return mat;
    const std::string tex = std::string(key).substr(0, 12) + std::string(key).substr(12 + family.size()) + "_tex";
    if (!TextureManager::getSingleton().getByName(tex, rg)) MakePaintTexture(tex, main, lower, dirt, trim);
    mat = base->clone(key, true, rg);
    for (unsigned short t = 0; t < mat->getNumTechniques(); t++)
        for (unsigned short p = 0; p < mat->getTechnique(t)->getNumPasses(); p++)
        {
            Pass* pass = mat->getTechnique(t)->getPass(p);
            for (unsigned short u = 0; u < pass->getNumTextureUnitStates(); u++)
                if (pass->getTextureUnitState(u)->getTextureName() == "pickup_palette.png" || pass->getTextureUnitState(u)->getTextureName() == "bike_palette.png") pass->getTextureUnitState(u)->setTextureName(tex);
        }
    return mat;
}

void RoR::RigItPaintEntity(Entity* ent, MaterialPtr const& base, std::string const& family, ColourValue main, ColourValue lower, float dirt, ColourValue trim)
{
    if (!ent || !base) return;
    for (size_t i = 0; i < ent->getNumSubEntities(); i++)
    {
        const std::string& now = ent->getSubEntity(i)->getMaterialName();
        if (now == base->getName() || now.compare(0, 12, "rigit_paint_") == 0)
            ent->getSubEntity(i)->setMaterial(RigItPaintMaterial(base, family, main, lower, dirt, trim));
    }
}

void Actor::setPartPaint(std::string const& mesh, ColourValue main, ColourValue lower, float dirt)
{
    if (!m_gfx_actor) return;
    const bool two = this->isBike(); MaterialPtr base = this->getManagedMaterialInstance(two ? "bike_palette" : "pickup_palette");
    try
    {
        for (FlexBody* fb : m_gfx_actor->GetFlexbodies())
            if (fb->getEntity() && (mesh.empty() || fb->getOrigMeshName() == mesh))
            {
                RigItPaintEntity(fb->getEntity(), base, two ? "b" : "v", main, lower, dirt, m_rigit_trim);
                fb->setDecalDirt(dirt);
            }
    }
    catch (Exception& e) { LOG("[RigIt] setPartPaint: " + e.getDescription()); }
}

void Actor::setPartDecals(std::string const& mesh, std::vector<DecalQuad> const& quads, Vector3 to_truck, float dirt)
{
    if (!m_gfx_actor) return;
    try
    {
        for (FlexBody* fb : m_gfx_actor->GetFlexbodies())
            if (fb->getEntity() && fb->getOrigMeshName() == mesh) fb->setDecals(quads, to_truck, dirt);
    }
    catch (Exception& e) { LOG("[RigIt] setPartDecals: " + e.getDescription()); }
}

DecalHit Actor::pickPaint(Vector3 from, Vector3 dir)
{
    DecalHit best;
    if (!m_gfx_actor) return best;
    try { for (FlexBody* fb : m_gfx_actor->GetFlexbodies()) if (fb->isVisible()) fb->pickDecal(from, dir, best); }
    catch (Exception& e) { LOG("[RigIt] pickPaint: " + e.getDescription()); }
    return best;
}
