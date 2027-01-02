/*
    This source file is part of Rig It, based on Rigs of Rods.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

#include "Person.h"

#include "Application.h"
#include "GfxScene.h"

#include <algorithm>
#include <cmath>
#include <fmt/format.h>

using namespace Ogre;
using namespace RoR;

namespace {

const float TAU = 6.2831853f;
float Mix(float a, float b, float t) { return a + (b - a) * t; }
float Clip(float v, float a = 0.f, float b = 1.f) { return v < a ? a : v > b ? b : v; }
float Soft(float a, float b, float v) { const float t = Clip((v - a) / (b - a)); return t * t * (3.f - 2.f * t); }
Vector3 Mix(Vector3 const& a, Vector3 const& b, float t) { return a + (b - a) * t; }
Quaternion Pitch(float a) { return Quaternion(Radian(-a), Vector3::UNIT_Z); }       // forward
Quaternion Yaw(float a) { return Quaternion(Radian(a), Vector3::UNIT_Y); }          // right side goes forward
Quaternion Roll(float a) { return Quaternion(Radian(a), Vector3::UNIT_X); }         // leans to the right
float Near(float x, float want, float dt, float slack) { return want + (x - want) * std::exp(-dt / slack); }

const char* PART[2][7] = {{"clav_L", "uarm_L", "farm_L", "hand_L", "fina_L", "finb_L", "thum_L"}, {"clav_R", "uarm_R", "farm_R", "hand_R", "fina_R", "finb_R", "thum_R"}};
const char* LEG[2][4] = {{"thig_L", "shin_L", "foot_L", "toes_L"}, {"thig_R", "shin_R", "foot_R", "toes_R"}};

} // namespace

Person::Person(std::string const& name): m_name(name)
{
    m_node = App::GetGfxScene()->GetSceneManager()->getRootSceneNode()->createChildSceneNode(name);
    const size_t h = std::hash<std::string>()(name); m_time = (float)(h % 977) * 0.37f; m_foot_up = h / 977 % 3 != 0; // or a whole street breathes in step
}

Person::~Person()
{
    this->Clear();
    App::GetGfxScene()->GetSceneManager()->destroySceneNode(m_node);
}

void Person::Clear()
{
    SceneManager* scene = App::GetGfxScene()->GetSceneManager();
    if (m_tool) { m_tool->detachFromParent(); scene->destroyEntity(m_tool); m_tool = nullptr; }
    // the body goes last: the others borrow its skeleton
    for (size_t i = m_pieces.size(); i-- > 0;)
    {
        if (i > 0) m_pieces[i]->stopSharingSkeletonInstance();
        m_node->detachObject(m_pieces[i]); scene->destroyEntity(m_pieces[i]);
    }
    m_pieces.clear(); m_back.clear(); m_skel = nullptr;
    for (Paint& p : m_paint) MaterialManager::getSingleton().remove(p.material);
    m_paint.clear();
}

int Person::B(const char* name) const { return m_skel->getBone(name)->getHandle(); }

void Person::SetLook(std::string const& look)
{
    if (look == m_look && !m_pieces.empty()) return;
    const std::string tool = m_tool_name; this->Clear(); m_look = look; m_tool_name = "";
    SceneManager* scene = App::GetGfxScene()->GetSceneManager();
    for (String const& item : StringUtil::split(look, ";"))
    {
        StringVector f = StringUtil::split(item, ","); if (f.empty()) continue;
        ColourValue col[2] = {ColourValue(0.5f, 0.5f, 0.5f), ColourValue(0.3f, 0.3f, 0.3f)};
        for (size_t i = 1; i < f.size() && i < 3; i++) { ColourValue c; c.setAsRGBA(((RGBA)std::strtoul(f[i].c_str(), nullptr, 16) << 8) | 0xFF); col[i - 1] = c; }
        // a friend with a newer version may wear what isn't here: something plain then, there is no body under the clothes
        const std::string cut = StringUtil::endsWith(f[0], "_f") ? "_f" : "_m", plain = StringUtil::startsWith(f[0], "top_") ? "top_tee" + cut : StringUtil::startsWith(f[0], "leg_") ? "leg_jeans" + cut : StringUtil::startsWith(f[0], "shoe_") ? "shoe_boots" : ""; Entity* ent = nullptr;
        for (std::string const& n : {f[0], plain})
        {
            if (ent || n.empty()) continue; const std::string mesh_name = "rigit_ps_" + n + ".mesh";
            try { ent = scene->createEntity(fmt::format("{}#{}", m_name, m_count++), mesh_name, "RigItItemsRG"); ent->setVisibilityFlags(NEAR_SHADOW); }
            catch (Ogre::Exception& e) { LOG(fmt::format("[RoR|Person] no piece '{}': {}", mesh_name, e.getDescription())); }
        }
        if (!ent) continue; if (StringUtil::startsWith(f[0], "pack")) m_back.push_back(ent);
        ent->getMesh()->_setBounds(AxisAlignedBox(-1.3f, -0.4f, -1.3f, 1.3f, 2.4f, 1.3f), false);
        for (unsigned int i = 0; i < ent->getNumSubEntities(); i++)
        {
            SubEntity* sub = ent->getSubEntity(i); MaterialPtr mat = sub->getMaterial()->clone(fmt::format("{}#m{}", m_name, m_count++)); const std::string base = sub->getMaterialName(); Pass* pass = mat->getTechnique(0)->getPass(0);
            ColourValue c = pass->getDiffuse();
            if (StringUtil::endsWith(base, "_skin") || StringUtil::endsWith(base, "_c1")) c = col[0];
            else if (StringUtil::endsWith(base, "_c2")) c = col[1];
            else if (StringUtil::endsWith(base, "_lip")) c = ColourValue(col[0].r * 0.80f, col[0].g * 0.66f, col[0].b * 0.66f);
            if (!StringUtil::endsWith(base, "_clear")) { pass->setAmbient(c); pass->setDiffuse(c); }
            sub->setMaterial(mat); m_paint.push_back({mat, c});
        }
        if (m_pieces.empty())
        {
            m_skel = ent->getSkeleton(); const size_t n = m_skel->getNumBones(); m_bind.resize(n); m_parent.assign(n, -1); m_pos.assign(n, V3::ZERO); m_rot.assign(n, Q4::IDENTITY); m_from.assign(n, Q4::IDENTITY); m_fresh = true;
            for (size_t i = 0; i < n; i++)
            {
                Bone* b = m_skel->getBone((unsigned short)i); b->setManuallyControlled(true); m_bind[i] = b->_getDerivedPosition();
                Node* up = b->getParent(); for (size_t k = 0; k < n; k++) if (up == m_skel->getBone((unsigned short)k)) m_parent[i] = (int)k;
            }
        }
        else ent->shareSkeletonInstanceWith(m_pieces[0]);
        m_node->attachObject(ent); m_pieces.push_back(ent); m_far = 0;
    }
    const float glow = m_glow; m_glow = -1.f; this->SetGlow(glow < 0.f ? 0.f : glow); this->SetTool(tool); this->SetVisible(m_visible);
}

void Person::SetGlow(float glow)
{
    if (std::abs(glow - m_glow) < 0.01f) return;
    m_glow = glow;
    for (Paint& p : m_paint) p.material->getTechnique(0)->getPass(0)->setSelfIllumination(p.colour.r * glow, p.colour.g * glow, p.colour.b * glow * 0.94f);
}

void Person::SetTool(std::string const& mesh)
{
    if (mesh == m_tool_name || m_pieces.empty()) return;
    SceneManager* scene = App::GetGfxScene()->GetSceneManager(); m_tool_name = mesh;
    if (m_tool) { m_pieces[0]->detachObjectFromBone(m_tool); scene->destroyEntity(m_tool); m_tool = nullptr; }
    if (mesh.empty()) return;
    try { m_tool = scene->createEntity(fmt::format("{}#t{}", m_name, m_count++), mesh, "RigItItemsRG"); }
    catch (Ogre::Exception& e) { LOG(fmt::format("[RoR|Person] no tool '{}': {}", mesh, e.getDescription())); m_tool = nullptr; return; }
    // tools are modelled lying in a fist: x along the thumb, y the way the knuckles point, the fist round the origin
    const int h = this->B("hand_R"), k = this->B("fina_R"); const V3 ad = (m_bind[k] - m_bind[h]).normalisedCopy(), palm = V3::UNIT_X.crossProduct(ad);
    m_pieces[0]->attachObjectToBone("hand_R", m_tool, Q4(V3::UNIT_X, ad, V3::UNIT_X.crossProduct(ad)), ad * 0.078f + palm * 0.034f); m_tool->setVisible(m_visible);
}

void Person::SetIndoors(bool in) { m_indoors = in; for (Entity* e : m_pieces) e->setRenderQueueGroup(in ? 11 : (uint8)RENDER_QUEUE_MAIN); }

void Person::SetFar(float distance)
{
    // a town full of people was a quarter of all there was to draw; steps with some room between them, so nothing flickers
    static const float AWAY[3] = {22.f, 45.f, 90.f}; int far_ = 0; while (far_ < 3 && distance > AWAY[far_] - (m_far > far_ ? 4.f : 0.f)) far_++;
    if (far_ == m_far) return; m_far = far_; const size_t least = far_ < 2 ? 0 : far_ == 2 ? 3 * 60 : 3 * 130;
    for (Entity* e : m_pieces)
    {
        e->setCastShadows(far_ == 0);
        for (unsigned i = 0; i < e->getNumSubEntities(); i++) { SubMesh* m = e->getSubEntity(i)->getSubMesh(); e->getSubEntity(i)->setVisible(!m->indexData || m->indexData->indexCount >= least); }
    }
}

void Person::SetVisible(bool visible)
{
    visible = visible && !m_hidden; m_visible = visible; for (Entity* e : m_pieces) e->setVisible(visible); if (m_tool) m_tool->setVisible(visible);
}

void Person::Reach(int grip, V3 const& left, V3 const& right, bool use_left, bool use_right)
{
    m_grip = grip; const V3 want[2] = {left, right}; const bool use[2] = {use_left, use_right}; const Q4 inv = m_node->getOrientation().Inverse();
    for (int s = 0; s < 2; s++) if (use[s])
    {
        const V3 at = inv * (want[s] - m_node->getPosition());
        m_goal[s] = m_goal_time[s] > 0.f && m_goal_w[s] > 0.5f && (at - m_goal[s]).length() < 0.6f ? Mix(m_goal[s], at, 0.5f) : at; m_goal_time[s] = 0.18f;
    }
}

void Person::Pose(int grip)
{
    if (grip >= GRIP_PHONE && grip != m_grip && std::max(m_goal_w[L], m_goal_w[R]) > 0.12f) return; // hands come down before they go somewhere else
    m_grip = grip; const float t = m_time; for (int s = 0; s < 2; s++)
    {
        const bool lap = m_seated && s != R && (grip == GRIP_PHONE || grip == GRIP_CALL); if ((grip == GRIP_WAVE || grip == GRIP_PHONE || grip == GRIP_CALL || (grip == GRIP_TALK && !m_seated && std::sin(t * 0.7f) < -0.1f)) && s != R && !lap) continue;
        const float g = s == R ? 1.f : -1.f; const V3 rest = m_seated ? m_hip + V3(0.f, -0.93f, 0.f) : V3::ZERO; const V3 at = lap ? m_hip + V3(0.37f, 0.23f, 0.13f * g) : grip == GRIP_PHONE ? rest + V3(0.29f, 1.25f, 0.07f) : grip == GRIP_CALL ? rest + V3(0.07f, 1.60f, 0.135f)
            : grip == GRIP_TALK ? rest + V3(0.29f + 0.05f * std::sin(t * 2.3f + g), 1.13f + 0.07f * std::sin(t * 3.1f + 1.7f * g) + 0.05f * std::sin(t * 1.3f), (0.17f + 0.06f * std::sin(t * 1.9f + 0.6f * g)) * g) : grip == GRIP_FOLD ? V3(s == R ? 0.20f : 0.235f, s == R ? 1.20f : 1.16f, -0.155f * g)
            : grip == GRIP_HIPS ? V3(0.01f, 1.00f, 0.205f * g) : grip == GRIP_POCKET ? V3(0.09f, 0.90f, 0.175f * g) : grip == GRIP_SIT || grip == GRIP_STOOL ? m_hip + V3(0.37f, 0.23f, 0.13f * g)
            : grip == GRIP_WAVE ? V3(0.12f, 1.92f, 0.30f + 0.17f * std::sin(m_work * 8.f)) : grip == GRIP_HANDSUP ? V3(0.10f, 1.72f, 0.34f * g) : grip == GRIP_COWER ? V3(0.10f, 1.40f, 0.12f * g) : m_seated ? m_hip + V3(0.34f, 0.10f, 0.05f * g) : V3(-0.17f, 0.92f, 0.05f * g);
        m_goal[s] = m_goal_time[s] > 0.f ? Mix(m_goal[s], at, 0.25f) : at; m_goal_time[s] = 0.18f;
    }
}

void Person::Touch(V3 const& target, float seconds) { m_touch = m_node->getOrientation().Inverse() * (target - m_node->getPosition()); m_touch_t = m_touch_len = seconds; }

void Person::Limb(V3 const& a, V3 const& target, float l1, float l2, V3 const& pole, V3& mid, V3& end) const
{
    V3 d = target - a; float len = d.length(); if (len < 1e-4f) { d = V3::NEGATIVE_UNIT_Y; len = 1e-4f; }
    d.normalise(); len = Clip(len, std::abs(l1 - l2) + 0.02f, (l1 + l2) * 0.9985f);
    V3 out = pole - d * pole.dotProduct(d); if (out.length() < 1e-3f) out = d.perpendicular(); out.normalise();
    const float c = Clip((l1 * l1 + len * len - l2 * l2) / (2.f * l1 * len), -1.f, 1.f); mid = a + d * (l1 * c) + out * (l1 * std::sqrt(1.f - c * c)); end = a + d * len;
}

/// The turn that brings direction d0 with its bend towards p0 to direction d1 with its bend towards p1
Quaternion Person::Turn(V3 const& d0, V3 const& p0, V3 const& d1, V3 const& p1)
{
    auto frame = [](V3 const& d, V3 const& p) { V3 x = d.normalisedCopy(), z = x.crossProduct(p); if (z.length() < 1e-4f) z = x.perpendicular(); z.normalise(); return Q4(x, z.crossProduct(x), z); };
    return frame(d1, p1) * frame(d0, p0).Inverse();
}

void Person::Place(int bone, V3 const& pos, Q4 const& rot) { m_pos[bone] = pos; m_rot[bone] = rot; }

void Person::Update(Moment const& now, float dt)
{
    if (m_pieces.empty()) return;
    const float aloft = std::max(0.14f, dt * 2.5f); dt = Clip(dt, 0.f, 0.1f); m_time += dt;

    // ------------------------------------------------------------ how it moves
    if (m_fresh) { m_was = now.pos; m_vel = V3::ZERO; }
    const V3 ahead = now.rot * V3::UNIT_X; const float yaw = std::atan2(ahead.z, ahead.x); const bool sat = now.seated != m_seated;
    if (dt > 0.0005f)
    {
        V3 v = now.rot.Inverse() * ((now.pos - m_was) / dt); v.y = 0; if (v.length() > 14.f || now.seated || sat) v = V3::ZERO;
        const float k = 1.f - std::exp(-dt / 0.09f); m_vel += (v - m_vel) * k;
        float dy = yaw - m_yaw; while (dy > Math::PI) dy -= TAU; while (dy < -Math::PI) dy += TAU; m_spin += (Clip(dy / dt, -8.f, 8.f) - m_spin) * k;
        m_was = now.pos; m_yaw = yaw;
    }
    if (now.lying) { m_vel = V3::ZERO; m_spin = 0.f; m_step = 0.f; } // asleep: `rot` isn't a heading, and it doesn't walk
    if (sat || m_fresh) { m_from = m_rot; m_from_hip = m_hip; m_fade_len = 0.55f; m_fade = m_fresh ? 0.f : m_fade_len; m_seated = now.seated; }
    const float speed = m_vel.length(); const V3 way = speed > 0.05f ? m_vel / speed : V3::UNIT_X;
    const float run = Soft(2.7f, 4.6f, speed), going = Soft(0.05f, 0.7f, speed);
    m_step = Near(m_step, !now.seated && speed < 0.4f && std::abs(m_spin) > 0.7f ? 1.f : 0.f, dt, 0.10f);
    const float stance = Mix(0.60f, 0.34f, run), half = speed < 2.2f ? Mix(0.20f, 0.42f, speed / 2.2f) : Mix(0.42f, 0.56f, Clip((speed - 2.2f) / 3.5f));
    m_phase += dt * (Mix(0.f, speed * stance / (2.f * half), going) + (1.f - going) * m_step * 1.5f); m_phase -= std::floor(m_phase);

    // up in the air, and the knees giving way on landing
    const bool flying = !now.seated && now.air > aloft; m_air = Near(m_air, flying ? 1.f : 0.f, dt, flying ? 0.09f : 0.05f);
    if (flying) m_was_air = now.air; else if (m_was_air > 0.f) { m_dip_v -= Clip(m_was_air * 2.2f, 0.4f, 1.7f); m_was_air = 0.f; }
    for (float left = dt; left > 0.f; left -= 0.005f) { const float h = std::min(left, 0.005f); m_dip_v += (-m_dip * 170.f - m_dip_v * 19.f) * h; m_dip = Clip(m_dip + m_dip_v * h, -0.30f, 0.05f); }

    // ------------------------------------------------------------ what the hands are after
    V3 goal[2] = {m_goal[0], m_goal[1]}; float gw[2]; int grip = m_grip; float busy = 0.f, low = 9.f, dist = 0.f;
    for (int s = 0; s < 2; s++) { m_goal_time[s] = std::max(0.f, m_goal_time[s] - dt); m_goal_w[s] = Near(m_goal_w[s], m_goal_time[s] > 0.f ? 1.f : 0.f, dt, m_grip >= GRIP_PHONE ? 0.13f : 0.07f); gw[s] = Soft(0.02f, 0.98f, m_goal_w[s]); }
    if (m_touch_t > 0.f) { m_touch_t -= dt; const float k = std::sin(Clip(m_touch_t / m_touch_len) * Math::PI); goal[R] = m_touch; gw[R] = std::max(gw[R], Soft(0.f, 0.8f, k)); grip = GRIP_REACH; }
    for (int s = 0; s < 2; s++) if (gw[s] > 0.01f) { busy = std::max(busy, gw[s]); low = std::min(low, goal[s].y); dist = std::max(dist, V3(goal[s].x, 0, goal[s].z).length()); }
    m_work += dt * busy;
    const float reach_down = busy * (grip == GRIP_CARRY || grip >= GRIP_AIM ? 0.f : 1.f); m_kick = Near(m_kick, 0.f, dt, 0.07f);
    m_kneel = Near(m_kneel, reach_down * Soft(0.62f, 0.45f, low) * (1.f - going), dt, 0.13f); m_crouch = Near(m_crouch, reach_down * Soft(1.02f, 0.50f, low) * (1.f - going * 0.5f), dt, 0.12f);
    m_lean = Near(m_lean, reach_down * (Clip((dist - 0.42f) / 0.45f) * 0.38f + Soft(1.0f, 0.55f, low) * 0.32f) - (busy > 0.1f && grip == GRIP_CARRY ? 0.06f : 0.f), dt, 0.12f);
    m_look_up = Near(m_look_up, busy > 0.3f && grip != GRIP_CARRY && grip != GRIP_TORCH && grip < GRIP_AIM ? Clip((low - 1.55f) / std::max(0.3f, dist), -0.9f, 0.7f) : now.look, dt, 0.10f);

    // ------------------------------------------------------------ hips and back
    const float ph[2] = {m_phase < 0.5f ? m_phase + 0.5f : m_phase - 0.5f, m_phase}, wave = TAU * ph[R], idle = (1.f - going) * (1.f - m_step) * (1.f - busy * (grip >= GRIP_PHONE ? 0.4f : 1.f));
    // something to look at
    float eye_yaw = 0.f, eye_up = 0.f; if (now.eyes) { const V3 l = now.rot.Inverse() * (now.eyes_at - now.pos) - V3(0.f, now.seated ? 0.72f : 1.60f, 0.f); eye_yaw = std::atan2(l.z, l.x); if (std::abs(eye_yaw) > 2.5f) eye_yaw = m_eyes_yaw < 0.f ? -1.2f : 1.2f; eye_yaw = Clip(eye_yaw, -1.2f, 1.2f); eye_up = Clip(std::atan2(l.y, std::max(0.3f, std::hypot(l.x, l.z))), -0.7f, 0.6f); }
    m_eyes = Near(m_eyes, now.eyes ? 1.f : 0.f, dt, 0.16f); m_eyes_yaw = Near(m_eyes_yaw, eye_yaw, dt, 0.16f); m_eyes_up = Near(m_eyes_up, eye_up, dt, 0.16f); m_against = Near(m_against, now.seated ? 0.f : now.against, dt, 0.22f);
    V3 hip = m_bind[0]; Q4 pelvis, spine, chest, neck, head; const float breath = std::sin(m_time * 1.55f), drift = std::sin(m_time * 0.41f) + 0.5f * std::sin(m_time * 0.67f + 1.f);
    if (now.seated)
    {
        pelvis = Pitch(-0.24f); spine = Pitch(-0.22f + breath * 0.006f); chest = Pitch(-0.13f + breath * 0.012f) * Roll(now.wheel ? Clip(now.wheel_turn, -3.f, 3.f) * 0.02f : 0.f); neck = Pitch(0.02f);
        head = Yaw(Clip(-now.wheel_turn * 0.4f, -1.f, 1.f) * 0.35f + 0.10f * drift * (1.f - std::min(1.f, std::abs(now.wheel_turn) * 2.f))) * Pitch(0.03f);
        if (now.bars) { const float k = now.tuck; pelvis = Pitch(-0.10f + 0.25f * k); spine = Pitch(0.06f + 0.30f * k + breath * 0.006f); chest = Pitch(0.10f + 0.28f * k + breath * 0.012f); neck = Pitch(0.06f - 0.05f * k - m_look_up * 0.2f); head = Yaw(Clip(now.wheel_turn, -1.f, 1.f) * -0.5f) * Pitch(0.02f - 0.10f * k); }
        if (now.chair > 0.f) { pelvis = Pitch(-0.05f); spine = Pitch(0.04f + breath * 0.006f); chest = Pitch(0.07f + breath * 0.012f) * Yaw(0.03f * drift); neck = Pitch(0.02f - m_look_up * 0.35f); head = Yaw(0.16f * drift * (1.f - m_eyes)) * Pitch(-0.04f - m_look_up * 0.7f); }
    }
    else
    {
        const float bob = going * Mix(-0.026f - 0.017f * std::cos(2.f * wave), -0.055f - 0.034f * std::cos(2.f * (wave - TAU * 0.16f)), run), swing = Mix(0.12f, 0.17f, run) * going * (way.x * 0.75f + 0.25f), tilt = Mix(0.045f, 0.20f, run) * going * way.x;
        hip.y += bob - 0.004f - 0.02f * m_step + m_dip - m_crouch * 0.20f - m_kneel * 0.30f - 0.05f * m_air - now.crouch * 0.40f * (1.f - m_kneel); hip.z += 0.020f * going * (1.f - run * 0.5f) * std::cos(wave - TAU * 0.29f) + 0.014f * idle * drift; hip.x += -0.10f * m_lean - m_crouch * 0.09f + 0.02f * run - m_kneel * 0.02f - 0.10f * now.crouch;
        const float back = m_lean * (1.f - 0.35f * m_kneel) + m_crouch * 0.10f + now.crouch * 0.30f;
        pelvis = Yaw(swing * std::cos(wave)) * Pitch(tilt * 0.6f + back * 0.45f + m_crouch * 0.12f) * Roll(0.035f * going * std::sin(wave) + 0.012f * idle * drift);
        spine = Yaw(-swing * 0.2f * std::cos(wave)) * Pitch(tilt * 0.9f + back * 0.85f - m_dip * 0.8f); chest = Yaw(-swing * 0.95f * std::cos(wave)) * Pitch(tilt + back * 1.25f + breath * 0.010f * (1.f - going) - m_dip * 1.1f) * Roll(way.z * going * 0.05f - 0.008f * idle * drift);
        const float up = Clip(m_look_up, -1.0f, 0.9f), glance = idle * (1.f - m_eyes) * 0.30f * Soft(0.55f, 0.95f, std::sin(m_time * 0.23f + 2.f)) * std::sin(m_time * 0.6f);
        neck = Pitch(tilt * 0.5f + back * 0.6f - up * 0.35f) * Yaw(glance * 0.4f); head = Pitch(tilt * 0.15f + back * 0.25f - up * 0.80f + 0.02f) * Yaw(glance);
        if (m_against > 0.002f) { const float b = m_against; hip.x -= 0.03f * b; hip.y -= 0.025f * b; pelvis = Pitch(-0.13f * b) * pelvis; spine = Pitch(-0.10f * b) * spine; chest = Pitch(-0.02f * b) * chest; neck = Pitch(0.05f * b) * neck; }
    }
    if (std::abs(m_eyes_yaw) + std::abs(m_eyes_up) > 0.002f) { chest = Yaw(-0.18f * m_eyes_yaw) * chest; neck = Yaw(-0.50f * m_eyes_yaw) * Pitch(-0.35f * m_eyes_up) * neck; head = Yaw(-m_eyes_yaw) * Pitch(-m_eyes_up) * head; }
    const int iR = 0, iS = this->B("spine"), iC = this->B("chest"), iN = this->B("neck"), iH = this->B("head"); auto from = [&](int b, int p) { return m_pos[p] + m_rot[p] * (m_bind[b] - m_bind[p]); };
    this->Place(iR, hip, pelvis); this->Place(iS, from(iS, iR), spine); this->Place(iC, from(iC, iS), chest); this->Place(iN, from(iN, iC), neck); this->Place(iH, from(iH, iN), head);

    // ------------------------------------------------------------ legs
    for (int s = 0; s < 2; s++)
    {
        const float g = s == R ? 1.f : -1.f; const int t = this->B(LEG[s][0]), k = this->B(LEG[s][1]), f = this->B(LEG[s][2]), o = this->B(LEG[s][3]); const V3 a = from(t, iR); V3 foot = m_bind[f], knee(1.f, 0.f, 0.12f * g); float toe = 0.f, bend = 0.f, out = 0.10f * g;
        if (now.seated)
        {
            const float press = s == R ? std::max(now.gas, now.brake) : 0.f; const float down = std::min(0.302f, std::max(0.06f, now.floor - 0.095f)); /* a low car: the feet stand on its floor, not under it */ foot = hip + V3(0.665f + 0.02f * press + (s == L ? -0.05f : 0.f) + (0.302f - down) * 0.18f, -down, s == R ? (now.brake > now.gas ? -0.01f : 0.09f) : -0.17f); toe = 0.62f - 0.22f * press; if (s == L) toe = 0.42f; knee = V3(0.75f, 0.9f, 0.16f * g); out = 0.05f * g;
            if (now.bars) { foot = now.foot_at[s]; toe = 0.04f; knee = V3(0.95f, 0.75f, 0.22f * g); out = 0.10f * g; }
            if (now.chair > 0.f) { foot = hip + V3(0.37f + (s == L ? 0.05f : -0.04f), m_bind[f].y - std::min(now.chair, 0.60f), 0.105f * g); toe = 0.f; knee = V3(0.9f, 0.9f, 0.14f * g); out = 0.12f * g; }
        }
        else
        {
            const float p = ph[s]; float along, h = 0.f;
            if (p < stance) { const float u = p / stance; along = half * (1.f - 2.f * u); toe = Mix(0.28f, 0.06f, run) * (1.f - Soft(0.f, 0.20f, u)) - Mix(0.52f, 0.75f, run) * Soft(0.60f, 1.f, u); }
            else { const float q = (p - stance) / (1.f - stance); along = half * (2.f * (q * q * (3.f - 2.f * q)) - 1.f); toe = Mix(Mix(-0.52f, -0.75f, run) - Mix(0.12f, 0.65f, run) * std::sin(Clip(q * 1.6f) * Math::PI), Mix(0.28f, 0.06f, run), Soft(0.35f, 0.95f, q)); h = Mix(0.055f, 0.20f, run) * std::sin(Math::PI * std::pow(q, 0.8f)); }
            toe *= going * std::abs(way.x) + 0.25f * going * (1.f - std::abs(way.x)); h = h * going + (1.f - going) * m_step * 0.05f * std::max(0.f, std::sin(TAU * p));
            foot += way * (along * going) + V3(0, h, 0); foot.z -= g * 0.02f * run * going; foot.x += (s == L ? 0.035f : -0.03f) * (1.f - going);
            if (toe < 0.f) { foot.y += 0.115f * std::sin(-toe); foot.x += 0.115f * (1.f - std::cos(toe)) * (way.x < 0.f ? -1.f : 1.f); } // up on the ball of the foot
            bend = toe < 0.f ? std::max(0.f, -toe * 0.75f) * (p < stance ? 1.f : 0.4f) : 0.f;
            // jumping, crouching, down on one knee
            foot = Mix(foot, hip + (s == L ? V3(0.20f, -0.60f, 0.105f * g) : V3(-0.13f, -0.72f, 0.105f * g)), m_air); toe = Mix(toe, s == L ? -0.10f : -0.55f, m_air); bend *= 1.f - m_air;
            foot = Mix(foot, V3(s == L ? 0.10f : -0.10f, m_bind[f].y + (s == L ? 0.f : 0.05f), 0.14f * g), m_crouch * (1.f - going)); if (s == R) { toe = Mix(toe, -0.42f, m_crouch * (1.f - going)); bend = Mix(bend, 0.42f, m_crouch * (1.f - going)); }
            if (m_kneel > 0.001f) { foot = Mix(foot, s == L ? V3(0.27f, m_bind[f].y, 0.13f * g) : V3(-0.37f, 0.105f, 0.12f * g), m_kneel); toe = Mix(toe, s == L ? 0.f : -1.25f, m_kneel); bend = Mix(bend, s == L ? 0.f : 1.15f, m_kneel); knee = Mix(knee, s == L ? V3(1.f, 0.6f, 0.15f * g) : V3(1.f, -0.7f, 0.1f * g), m_kneel); }
        }
        if (m_against > 0.002f && !now.seated) // the feet stand a little out, one of them maybe against the wall
        {
            const float b = m_against * (1.f - going); if (m_foot_up && s == L) { foot = Mix(foot, V3(-0.15f, 0.40f, 0.10f * g), b); toe = Mix(toe, -1.15f, b); knee = Mix(knee, V3(1.f, 0.25f, 0.05f * g), b); } else foot.x += (s == L ? 0.17f : 0.21f) * b;
        }
        const float l1 = (m_bind[k] - m_bind[t]).length(), l2 = (m_bind[f] - m_bind[k]).length(); V3 mid, end; this->Limb(a, foot, l1, l2, knee, mid, end);
        this->Place(t, a, Turn(m_bind[k] - m_bind[t], V3::UNIT_X, mid - a, knee)); this->Place(k, mid, Turn(m_bind[f] - m_bind[k], V3::UNIT_X, end - mid, knee));
        const Q4 sole = Yaw(-out) * Pitch(-toe); this->Place(f, end, sole); this->Place(o, from(o, f), sole * Pitch(-bend));
    }

    // ------------------------------------------------------------ arms
    for (int s = 0; s < 2; s++)
    {
        const float g = s == R ? 1.f : -1.f; int b[7]; for (int i = 0; i < 7; i++) b[i] = this->B(PART[s][i]);
        const V3 ad = (m_bind[b[3]] - m_bind[b[2]]).normalisedCopy(), back0 = V3::NEGATIVE_UNIT_X; const float l1 = (m_bind[b[2]] - m_bind[b[1]]).length(), l2 = (m_bind[b[3]] - m_bind[b[2]]).length();
        // swinging along, or hanging
        const float beat = std::cos(TAU * ph[s]), amp = Mix(0.36f, 0.72f, run) * going * (0.3f + 0.7f * std::abs(way.x)) * (way.x < -0.2f ? -1.f : 1.f), sway = 0.05f - amp * beat + 0.02f * idle * std::sin(m_time * 0.9f + s), flex = Mix(0.20f, 1.50f, run * going) + Mix(0.16f, 0.25f, run) * going * (1.f - beat) * 0.5f, wide = 0.13f + 0.05f * run * going + 0.45f * m_air;
        auto aim = [&](float a, float w) { return V3(std::sin(a) * std::cos(w), -std::cos(a) * std::cos(w), std::sin(w) * g); };
        const Q4 body = chest; V3 d1 = body * aim(sway + 0.25f * m_air, wide), d2 = body * aim(sway + flex + 0.3f * m_air, Mix(wide * 0.6f, -0.30f, run * going));
        Goal want; want.dir = d2; bool set = false; float w = 0.f; float curl = Mix(0.35f, 1.0f, run * going), thumb = 0.25f; V3 pole(-0.75f, -0.75f, 0.45f * g);
        if (now.seated && now.wheel)
        {
            // hands at nine and three, clear of the gauges; they go along with the rim for a bit, and past that it runs through them. No letting go, no new hold: that looked frantic
            const float turn = now.wheel_turn, rest = s == R ? 1.46f : -1.46f;
            if (sat) m_hand_at[s] = turn;
            m_hand_at[s] += (turn - m_hand_at[s]) * (1.f - std::exp(-dt / 0.06f));
            const float held = rest + 0.62f * std::tanh(m_hand_at[s] / 0.62f); m_goal_w[s] = 0.f;
            V3 face = now.wheel_face, up = now.wheel_up, right = up.crossProduct(face); m_step = 0.f; const float ang = held; // 0 = top, clockwise seen by the driver
            const V3 rad = up * std::cos(ang) + right * std::sin(ang); want.at = now.wheel_pos + rad * (now.wheel_radius + 0.004f); want.dir = (-face * 0.86f + (up * std::cos(ang) + V3(0, 0.25f, 0)) * 0.30f).normalisedCopy();
            const V3 palm = -rad; want.thumb = s == R ? want.dir.crossProduct(palm) : palm.crossProduct(want.dir); want.curl = 1.30f; set = true; w = 1.f; pole = V3(-0.10f, -1.f, 0.10f * g); // elbows down
            if (s == R)
            {
                m_aside += (now.aside - m_aside) * (1.f - std::exp(-dt / 0.09f)); const float k = m_aside < 0.01f ? 0.f : Soft(0.f, 1.f, m_aside);
                if (k > 0.f) { const V3 lap(0.30f, 1.075f, 0.155f); want.at = Mix(want.at, lap, k) + V3(-0.04f, 0.05f, 0.f) * (4.f * k * (1.f - k)); want.dir = Mix(want.dir, V3(0.93f, -0.20f, -0.10f), k).normalisedCopy(); want.thumb = Mix(want.thumb, V3(0.25f, 0.20f, -0.95f), k).normalisedCopy(); want.curl = Mix(1.30f, 0.35f, k); }
            }
        }
        else if (now.seated && now.bars && gw[s] < 0.01f)
        {
            // round the grip: fingers over it and down, thumb towards the middle, elbows a little out
            const V3 in = -now.bar_out[s]; V3 fwd = s == R ? V3::UNIT_Y.crossProduct(in) : in.crossProduct(V3::UNIT_Y); fwd.normalise(); const V3 palm = (V3(0.f, -0.90f, 0.f) - fwd * 0.42f).normalisedCopy();
            want.at = now.bar_at[s] - palm * 0.016f; want.dir = (fwd - palm * fwd.dotProduct(palm)).normalisedCopy(); want.thumb = s == R ? want.dir.crossProduct(palm) : palm.crossProduct(want.dir); want.curl = 1.35f; set = true; w = 1.f; pole = V3(-0.45f, -0.75f, 0.75f * g);
        }
        else if (gw[s] > 0.01f)
        {
            set = true; w = gw[s]; want.at = goal[s]; const V3 to = (goal[s] - (m_pos[iC] + chest * (m_bind[b[1]] - m_bind[iC]))).normalisedCopy(); const V3 flat = V3(to.x, 0, to.z).normalisedCopy(); const V3 side(-flat.z, 0, flat.x);
            switch (now.seated && s == L && (grip == GRIP_PHONE || grip == GRIP_CALL) ? (int)GRIP_SIT : grip) // the other hand lies on the table
            {
            case GRIP_CARRY: want.dir = V3(0.92f, -0.28f, -0.12f * g); want.thumb = V3(0.25f, 0.9f, 0.05f * g); want.curl = 0.45f; pole = V3(-0.6f, -0.8f, 0.7f * g); break;
            case GRIP_WRENCH:
                if (s == R) // the jaws stay on the bolt while the hand works the handle up and down, with a pause to take a new bite
                {
                    float c = std::fmod(m_work * 1.25f, 1.f); c = c < 0.62f ? Soft(0.f, 0.62f, c) : 1.f - Soft(0.62f, 1.f, c); const float a = Mix(0.95f, 0.10f, c); const V3 bar = (-side * std::cos(a) + V3(0, std::sin(a), 0)).normalisedCopy();
                    want.at = goal[s] - bar * 0.165f - flat * 0.015f; want.thumb = bar; want.dir = (flat * 0.95f + V3(0, 0.1f, 0)).normalisedCopy(); want.curl = 1.35f; pole = V3(-0.5f, -0.6f, 0.9f);
                }
                else { want.dir = (to + V3(0, 0.15f, 0)).normalisedCopy(); want.thumb = V3::UNIT_Y; want.curl = 0.25f; }
                break;
            case GRIP_SPRAY: if (s == R) { want.at = goal[s] - flat * 0.10f + side * (0.13f * std::sin(m_work * 5.2f)) + V3(0, 0.05f * std::sin(m_work * 1.7f), 0); want.thumb = V3(0, 1, 0); want.dir = (flat * 0.8f - side * 0.6f).normalisedCopy(); want.curl = 1.2f; } break;
            case GRIP_SCRUB: if (s == R) { want.at = goal[s] - flat * 0.05f + side * (0.10f * std::cos(m_work * 8.f)) + V3(0, 0.08f * std::sin(m_work * 8.f), 0); want.thumb = -side; want.dir = (V3(0, 0.55f, 0) + flat * 0.8f).normalisedCopy(); want.curl = 1.0f; } break;
            case GRIP_TORCH: want.thumb = (V3(1, 0, 0) + V3(0, Clip(now.look, -0.9f, 0.9f), 0)).normalisedCopy(); want.dir = V3(0.1f, 0.25f, -g).normalisedCopy(); want.dir = (want.dir - want.thumb * want.dir.dotProduct(want.thumb)).normalisedCopy(); want.curl = 1.3f; pole = V3(-0.5f, -1.f, 0.3f * g); break;
            case GRIP_AIM: case GRIP_LONG: // the goal is what is aimed at: the barrel points there, the other hand steadies it
            {
                const V3 from_ = m_pos[iC] + chest * (V3(0.f, 0.17f, 0.f)); V3 d = goal[R] - from_; if (d.length() < 0.5f || gw[R] < 0.01f) d = V3::UNIT_X; d.normalise(); V3 across(-d.z, 0, d.x); across.normalise(); const V3 over = across.crossProduct(d) * -1.f, up_ = over.y < 0.f ? -over : over;
                d = (d + up_ * (m_kick * (grip == GRIP_AIM ? 0.55f : 0.30f))).normalisedCopy(); const V3 eye = now.inside_view ? up_ * (grip == GRIP_AIM ? 0.095f : 0.105f) - across * (grip == GRIP_AIM ? 0.03f : 0.05f) : V3::ZERO; const V3 grip_at = eye + (grip == GRIP_AIM ? from_ + d * (0.52f - 0.10f * m_kick) + up_ * 0.06f + across * 0.05f : from_ + d * (0.17f - 0.08f * m_kick) + up_ * 0.02f + across * 0.17f);
                if (s == R) { want.at = grip_at; want.dir = d; want.thumb = up_; want.curl = 1.35f; pole = V3(-0.3f, -1.f, 0.5f); }
                else if (grip == GRIP_AIM) { want.at = grip_at - up_ * 0.035f - across * 0.045f; want.dir = (d * 0.8f + across * 0.5f).normalisedCopy(); want.thumb = up_; want.curl = 1.2f; pole = V3(-0.3f, -1.f, -0.5f); }
                else { want.at = grip_at + d * 0.36f + up_ * 0.02f; want.dir = (across * 0.75f + d * 0.4f).normalisedCopy(); want.thumb = d; want.curl = 0.9f; pole = V3(-0.1f, -1.f, -0.4f); }
                break;
            }
            case GRIP_WAVE: want.dir = V3(0.10f, 1.f, 0.35f * std::sin(m_work * 8.f)).normalisedCopy(); want.thumb = V3(0.f, 0.f, -1.f); want.curl = 0.05f; pole = V3(-0.2f, -0.6f, 1.f); break;
            case GRIP_HANDSUP: want.dir = V3(0.05f, 1.f, 0.10f * g); want.thumb = V3(0.f, 0.f, -g); want.curl = 0.05f; pole = V3(-0.2f, -0.6f, 1.f * g); break;
            case GRIP_COWER: want.dir = V3(-0.35f, 0.8f, -0.45f * g); want.thumb = V3(-0.8f, -0.3f, -0.2f * g); want.curl = 0.5f; pole = V3(1.f, 0.1f, 0.5f * g); break;
            case GRIP_CUFFED: if (now.seated) { want.dir = V3(0.9f, -0.2f, -0.3f * g); want.thumb = V3::UNIT_Y; pole = V3(-0.8f, -0.4f, 0.6f * g); } else { want.dir = V3(-0.15f, -0.95f, -0.15f * g); want.thumb = V3(-0.3f, 0.f, -g); pole = V3(-1.f, 0.f, 0.35f * g); } want.curl = 0.5f; break;
            case GRIP_SWING: if (s == R) { const V3 r0 = V3(goal[s].x, 0.f, goal[s].z).normalisedCopy(); want.thumb = (r0 + V3(0, 0.55f * Clip((goal[s].y - 1.1f) * 3.f, 0.f, 1.f), 0)).normalisedCopy(); want.dir = V3(r0.z, 0.f, -r0.x); want.dir = -want.dir; want.curl = 1.35f; pole = V3(-0.5f, -0.8f, 0.7f); } break;
            case GRIP_ROD: // in front of the belt, the goal is where the tip points
            {
                const V3 hold(0.33f, 1.04f, 0.09f); V3 rod = goal[R] - hold; if (rod.length() < 0.2f || gw[R] < 0.01f) rod = V3(0.6f, 0.8f, 0.f); rod.normalise(); want.at = s == R ? hold : hold - rod * 0.17f - V3(0.f, 0.f, 0.02f); want.thumb = rod; want.dir = V3(0.85f, -0.1f, -0.5f * g); want.dir = want.dir - rod * want.dir.dotProduct(rod); want.curl = 1.35f; pole = V3(-0.5f, -0.9f, 0.35f * g); break;
            }
            case GRIP_PHONE: want.dir = V3(0.15f, 0.10f, -1.f); want.thumb = V3(0.62f, 0.78f, 0.f); want.curl = 0.75f; pole = V3(-0.5f, -1.f, 0.35f); break;
            case GRIP_CALL: want.dir = V3(0.80f, 0.55f, -0.15f); want.thumb = V3(-0.45f, 0.85f, 0.f); want.curl = 0.80f; pole = V3(0.35f, -1.f, 0.7f); break;
            case GRIP_TALK: { const float r = m_time * 2.3f; want.dir = V3(0.90f, 0.25f + 0.25f * std::sin(r + g), -0.15f * g); want.thumb = V3(0.f, 0.75f, 0.65f * g * std::sin(r * 0.7f)); want.curl = 0.25f + 0.10f * std::sin(r * 1.4f); pole = V3(-0.6f, -0.9f, 0.45f * g); break; }
            case GRIP_FOLD: want.dir = V3(-0.10f, s == R ? 0.30f : -0.05f, -g); want.thumb = V3(0.25f, 0.95f, 0.f); want.curl = 0.45f; pole = V3(-0.15f, -1.f, 0.75f * g); break;
            case GRIP_HIPS: want.dir = V3(0.55f, -0.70f, -0.35f * g); want.thumb = V3(-0.75f, -0.10f, -0.35f * g); want.curl = 0.5f; pole = V3(-0.45f, 0.f, 1.2f * g); break;
            case GRIP_POCKET: want.dir = V3(0.22f, -0.95f, -0.10f * g); want.thumb = V3(0.95f, 0.20f, 0.f); want.curl = 0.9f; pole = V3(-1.f, 0.f, 0.45f * g); break;
            case GRIP_SIT: case GRIP_STOOL: want.dir = V3(0.85f, -0.05f, -0.55f * g); want.thumb = V3(0.15f, 0.9f, -0.3f * g); want.curl = 0.4f; pole = V3(-0.6f, -0.7f, 0.7f * g); break;
            case GRIP_POUR: want.dir = V3(0.35f, -0.9f, -0.1f * g); want.thumb = V3(0.9f, 0.35f, 0); want.curl = 1.3f; break;
            default: want.dir = (to + V3(0, 0.1f, 0)).normalisedCopy(); want.thumb = (V3(0.3f, 1.f, -0.2f * g)); want.curl = 0.45f; break;
            }
        }
        // the shoulder comes along when the arm goes up or far out
        V3 joint = m_pos[iC] + chest * (m_bind[b[1]] - m_bind[iC]); float shrug = 0.f, push = 0.f; if (set) { const V3 d = (want.at - joint); shrug = w * Clip(d.y * 0.7f, 0.f, 0.35f); push = w * Clip((d.length() - 0.42f) * 0.9f, 0.f, 0.22f); }
        const Q4 clav = Roll(-g * shrug) * Yaw(g * push) * chest; this->Place(b[0], from(b[0], iC), clav); joint = from(b[1], b[0]);
        V3 elbow = joint + d1 * l1, wrist = elbow + d2 * l2; Q4 hand; const V3 palm0 = s == R ? V3::UNIT_X.crossProduct(ad) : ad.crossProduct(V3::UNIT_X); const V3 bent = body * V3(-1.f, -0.2f, 0.25f * g);
        V3 p1 = bent - d1 * bent.dotProduct(d1);
        if (set)
        {
            want.dir.normalise(); want.thumb = (want.thumb - want.dir * want.thumb.dotProduct(want.dir)).normalisedCopy(); const V3 palm = s == R ? want.thumb.crossProduct(want.dir) : want.dir.crossProduct(want.thumb);
            const V3 at = want.at - want.dir * (0.078f) - palm * (grip == GRIP_REACH || grip == GRIP_CARRY ? (now.seated ? 0.030f : 0.020f) : 0.032f); const V3 aim_at = Mix(wrist, at, w); const V3 hint = Mix(p1.normalisedCopy(), pole.normalisedCopy(), w); this->Limb(joint, aim_at, l1, l2, hint, elbow, wrist); p1 = hint; curl = Mix(curl, want.curl, w); thumb = Mix(thumb, want.curl * 0.45f, w);
        }
        this->Place(b[1], joint, Turn(ad, back0, elbow - joint, p1)); this->Place(b[2], elbow, Turn(ad, back0, wrist - elbow, p1)); hand = m_rot[b[2]];
        if (set) hand = Q4::Slerp(w, hand, Turn(ad, V3::UNIT_X, want.dir, want.thumb), true);
        this->Place(b[3], wrist, hand); static_cast<void>(palm0);
        const Q4 ca(Radian(g * curl * 0.95f), V3::UNIT_X), cb(Radian(g * curl * 1.9f), V3::UNIT_X); this->Place(b[4], from(b[4], b[3]), hand * ca); this->Place(b[5], from(b[5], b[4]), hand * cb);
        this->Place(b[6], from(b[6], b[3]), hand * Q4(Radian(g * thumb * 0.8f), V3::UNIT_X) * Q4(Radian(g * thumb * 0.5f), ad));
    }

    // ------------------------------------------------------------ from the last way of being to this one, and onto the bones
    m_hip = m_pos[0]; float k = 1.f; if (m_fade > 0.f) { m_fade = std::max(0.f, m_fade - dt); k = 1.f - m_fade / m_fade_len; k = k * k * (3.f - 2.f * k); }
    for (size_t i = 0; i < m_rot.size(); i++)
    {
        const Q4 r = k < 1.f ? Q4::Slerp(k, m_from[i], m_rot[i], true) : m_rot[i]; Bone* b = m_skel->getBone((unsigned short)i); const int p = m_parent[i];
        if (p < 0) { b->setPosition(k < 1.f ? Mix(m_from_hip, m_pos[i], k) : m_pos[i]); b->setOrientation(r); }
        else { const Q4 up = k < 1.f ? Q4::Slerp(k, m_from[p], m_rot[p], true) : m_rot[p]; b->setOrientation(up.Inverse() * r); }
    }
    for (Entity* e : m_back) e->setVisible(m_visible && !now.seated && !now.lying); // nobody sits or lies on his backpack
    m_pieces[0]->getAllAnimationStates()->_notifyDirty(); // or only the first piece would follow the bones
    m_skel->getBone("head")->setScale(now.inside_view ? V3(0.01f, 0.01f, 0.01f) : V3::UNIT_SCALE);
    m_node->setPosition(now.seated ? now.pos - now.rot * m_bind[0] : now.pos); m_node->setOrientation(now.rot); m_fresh = false;
}
