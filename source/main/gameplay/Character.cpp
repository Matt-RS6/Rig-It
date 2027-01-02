/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2017-2018 Petr Ohlidal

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

#include "Character.h"
#include "Coop.h"

#include "Application.h"
#include "Actor.h"
#include "ActorManager.h"
#include "CameraManager.h"
#include "Collisions.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "InputEngine.h"
#include "MovableText.h"
#include "Network.h"
#include "Terrain.h"
#include "Utils.h"
#include "GfxWater.h"

using namespace Ogre;
using namespace RoR;

#define LOGSTREAM Ogre::LogManager::getSingleton().stream()

Character::Character(int source, unsigned int streamid, std::string player_name, int color_number, bool is_remote) :
      m_actor_coupling(nullptr)
    , m_can_jump(false)
    , m_character_rotation(0.0f)
    , m_character_h_speed(2.0f)
    , m_character_v_speed(0.0f)
    , m_color_number(color_number)
    , m_anim_time(0.f)
    , m_net_last_anim_time(0.f)
    , m_net_last_update_time(0.f)
    , m_net_username(player_name)
    , m_is_remote(is_remote)
    , m_source_id(source)
    , m_stream_id(streamid)
    , m_gfx_character(nullptr)
    , m_driving_anim_length(0.f)
    , m_anim_name("Idle_sway")
{
    static int id_counter = 0;
    m_instance_name = "Character#" + TOSTRING(id_counter);
    ++id_counter;

    if (App::mp_state->getEnum<MpState>() == MpState::CONNECTED)
    {
        this->SendStreamSetup();
    }
}

Character::~Character()
{
    if (m_gfx_character != nullptr)
    {
        App::GetGfxScene()->RemoveGfxCharacter(m_gfx_character);
        delete m_gfx_character;
    }
}

void Character::updateCharacterRotation()
{
    setRotation(m_character_rotation);
}

void Character::setPosition(Vector3 position) // TODO: updates OGRE objects --> belongs to GfxScene ~ only_a_ptr, 05/2018
{
    //ASYNCSCENE OLD m_character_scenenode->setPosition(position);
    m_character_position = position;
    m_prev_position = position;
    this->forgetVehicles(); m_fling = Vector3::ZERO; if (m_down > 0.f) { m_down = 0.f; m_lying = false; } // Rig It: he is somewhere else now
}

Vector3 Character::getPosition()
{
    //ASYNCSCENE OLDreturn m_character_scenenode->getPosition();
    return m_character_position;
}

void Character::setRotation(Radian rotation)
{
    m_character_rotation = rotation;
}

void Character::SetAnimState(std::string mode, float time)
{
    if (m_anim_name != mode)
    {
        m_anim_name = mode;
        m_anim_time = time;
        m_net_last_anim_time = 0.0f;
    }
    else
    {
        m_anim_time += time;
    }
}

float calculate_collision_depth(Vector3 pos)
{
    Vector3 query = pos + 0.3f * Vector3::UNIT_Y;
    while (query.y > pos.y)
    {
        if (App::GetGameContext()->GetTerrain()->GetCollisions()->collisionCorrect(&query, false))
            break;
        query.y -= 0.001f;
    }
    return query.y - pos.y;
}

// ------------------------------------------------------------ Rig It: doors

/// Where to stand to open the driver's door, where its handle is, and which way to look
bool Character::doorSpot(ActorPtr const& actor, Vector3& spot, Vector3& handle, float& facing)
{
    if (!actor || !actor->GetGfxActor()->HasDriverSeatProp()) return false;
    Vector3 seat; Quaternion rot; actor->GetGfxActor()->CalculateDriverPos(seat, rot);
    spot = seat + rot * Vector3(0.12f, 0.f, -1.10f); handle = seat + rot * Vector3(0.02f, 0.18f, -0.60f);
    const float below = App::GetGameContext()->GetTerrain()->GetCollisions()->getSurfaceHeightBelow(spot.x, spot.z, seat.y + 0.2f); if (std::abs(below - seat.y) < 2.2f) spot.y = below; else spot.y = seat.y - 0.9f;
    const Vector3 in = rot * Vector3::UNIT_Z; facing = std::atan2(in.z, in.x);
    return true;
}

void Character::startBoarding(ActorPtr actor)
{
    if (m_board != BOARD_NONE || m_down > 0.f) return;
    Vector3 spot, handle; float facing;
    if (!this->doorSpot(actor, spot, handle, facing)) { App::GetGameContext()->PushMessage(Message(MSG_SIM_SEAT_PLAYER_REQUESTED, static_cast<void*>(new ActorPtr(actor)))); return; }
    m_board = BOARD_WALK; m_board_t = 0.f; m_board_actor = actor; m_board_from = m_character_position; m_board_yaw = m_character_rotation.valueRadians(); m_board_len = Math::Clamp((spot - m_character_position).length() / 2.3f, 0.12f, 1.5f);
}

void Character::startLeaving()
{
    if (m_board != BOARD_NONE || !m_actor_coupling) return;
    Vector3 spot, handle; float facing;
    if (!this->doorSpot(m_actor_coupling, spot, handle, facing)) { App::GetGameContext()->PushMessage(Message(MSG_SIM_SEAT_PLAYER_REQUESTED, static_cast<void*>(new ActorPtr()))); return; }
    m_board = BOARD_PUSH; m_board_t = 0.f; m_board_len = 0.38f; m_board_actor = m_actor_coupling;
}

void Character::updateBoarding(float dt)
{
    if (m_board == BOARD_NONE) return;
    const char* DOOR = "door_FL"; const float WIDE = 1.12f; auto ease = [](float t) { t = Math::Clamp(t, 0.f, 1.f); return t * t * (3.f - 2.f * t); };
    Vector3 spot, handle; float facing;
    if (!m_board_actor || m_board_actor->ar_state == ActorState::DISPOSED || !this->doorSpot(m_board_actor, spot, handle, facing)) { m_board = BOARD_NONE; m_board_actor = nullptr; return; }
    GfxActor* gfx = m_board_actor->GetGfxActor(); Person* person = m_gfx_character ? m_gfx_character->xc_person.get() : nullptr;
    m_board_t += dt; const float t = m_board_len > 0.f ? m_board_t / m_board_len : 1.f; const bool over = t >= 1.f; auto next = [&](int what, float len) { m_board = what; m_board_t = 0.f; m_board_len = len; };
    // where the edge of the door is, for the hand that has hold of it
    Vector3 seat; Quaternion rot; gfx->CalculateDriverPos(seat, rot); const Vector3 hinge = seat + rot * Vector3(1.0f, 0.18f, -0.56f);
    auto edge = [&](float open, float along) { return hinge + rot * (Quaternion(Radian(-open), Vector3::UNIT_Y) * Vector3(-along, 0.f, 0.f)); };
    switch (m_board)
    {
    case BOARD_WALK:
    {
        const float k = Math::Clamp(t, 0.f, 1.f); m_character_position = m_board_from + (spot - m_board_from) * k; m_prev_position = m_character_position;
        float turn = facing - m_board_yaw; while (turn > Math::PI) turn -= Math::TWO_PI; while (turn < -Math::PI) turn += Math::TWO_PI; m_character_rotation = Radian(m_board_yaw + turn * ease(t * 1.3f));
        if (person && t > 0.6f) person->Reach(Person::GRIP_REACH, handle, handle, false, true);
        if (over) next(BOARD_OPEN, gfx->SwingPanel(DOOR, 0.f) ? 0.52f : 0.02f);
        break;
    }
    case BOARD_OPEN:
    {
        const float open = std::max(gfx->PanelSwing(DOOR), WIDE * ease((t - 0.30f) / 0.70f)); gfx->SwingPanel(DOOR, open); /* it may be open already */ m_character_rotation = Radian(facing); m_character_position = spot; m_prev_position = spot;
        if (person && t < 0.85f) { const Vector3 h = edge(open, 0.96f); person->Reach(Person::GRIP_REACH, h, h, false, true); }
        if (over) { App::GetGameContext()->PushMessage(Message(MSG_SIM_SEAT_PLAYER_REQUESTED, static_cast<void*>(new ActorPtr(m_board_actor)))); next(BOARD_IN, 0.50f); }
        break;
    }
    case BOARD_IN: if (over) next(BOARD_PULL, 0.36f); break;
    case BOARD_PULL: gfx->SwingPanel(DOOR, WIDE * (1.f - ease(t))); break;
    case BOARD_PUSH: gfx->SwingPanel(DOOR, WIDE * ease(t)); if (over) { App::GetGameContext()->PushMessage(Message(MSG_SIM_SEAT_PLAYER_REQUESTED, static_cast<void*>(new ActorPtr()))); next(BOARD_OUT, 0.55f); } break;
    case BOARD_OUT: if (!m_actor_coupling) { m_character_position = spot; m_prev_position = spot; m_character_rotation = Radian(facing); m_character_v_speed = 0.f; } if (over) next(BOARD_SHUT, 0.40f); break;
    case BOARD_SHUT:
    {
        const float open = WIDE * (1.f - ease((t - 0.15f) / 0.85f)); gfx->SwingPanel(DOOR, open); m_character_position = spot; m_prev_position = spot;
        if (person && t < 0.9f) { const Vector3 h = edge(open, 0.80f); person->Reach(Person::GRIP_REACH, h, h, false, true); }
        break;
    }
    default: break;
    }
    if (over && (m_board == BOARD_PULL || m_board == BOARD_SHUT) && m_board_t > 0.f) { gfx->SwingPanel(DOOR, 0.f); m_board = BOARD_NONE; m_board_actor = nullptr; }
}

void Character::update(float dt)
{
    this->updateBoarding(dt);
    if (m_board != BOARD_NONE && !m_actor_coupling) { m_air_time = 0.f; m_character_v_speed = 0.f; this->forgetVehicles(); return; } // busy with a door
    if (m_sit && !m_actor_coupling && !m_is_remote) { m_character_position = m_sit_pos - Vector3(0.f, 0.90f, 0.f); m_prev_position = m_character_position; m_character_v_speed = 0.f; m_air_time = 0.f; m_crouch = 0.f; this->forgetVehicles(); return; } // Rig It: his eyes are as high as those of somebody who sits, the mouse still looks around

    if (!m_is_remote && (m_actor_coupling == nullptr) && (App::sim_state->getEnum<SimState>() != SimState::PAUSED))
    {
        // disable character movement when using the free camera mode or when the menu is opened
        // TODO: check for menu being opened
        if (App::GetCameraManager()->GetCurrentBehavior() == CameraManager::CAMERA_BEHAVIOR_FREE)
        {
            return;
        }

        Vector3 position = m_character_position; //ASYNCSCENE OLD m_character_scenenode->getPosition();

        m_air_time += dt; // Rig It: back to zero whenever the feet touch something

        // Rig It: crouch for as long as left Ctrl is held
        m_prone = Math::Clamp(m_prone + (m_prone_want || m_down > 0.5f ? dt : -dt) / 0.55f, 0.f, 1.f);
        const float down = m_down > 0.5f || (!m_prone_want && RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LCONTROL)) ? 1.f : 0.f; // friends see one who was knocked over crouch
        m_crouch += (down - m_crouch) * (1.f - std::exp(-dt / 0.09f));
        const float pace = m_pace * (1.f - 0.58f * m_crouch);

        // Rig It: vehicles that came at him, and the one he stands on. Under one on his back, or asleep in one, they leave him alone
        const bool meets = !m_prone_want && (m_prone < 0.12f || m_down > 0.f) && (!m_lying || m_down > 0.f);
        if (meets) this->meetVehicles(position, position, dt); else this->forgetVehicles();
        const Vector3 stood = position;
        if (m_down > 0.f) { position.x += m_fling.x * dt; position.z += m_fling.z * dt; if (m_air_time < 0.1f) { const float len = m_fling.length(), left = std::max(0.f, len - 7.f * dt); if (len > 0.f) m_fling *= left / len; } }
        bool on_ground = false;

        // gravity force is always on
        const float fall = std::min(dt, 0.05f); // Rig It: in a slow picture he sank into the road and got thrown back out
        position.y += m_character_v_speed * fall;
        m_character_v_speed += fall * -9.8f;

        // Trigger script events and handle mesh (ground) collision
        Vector3 query = position;
        App::GetGameContext()->GetTerrain()->GetCollisions()->collisionCorrect(&query);

        // Auto compensate minor height differences
        float depth = calculate_collision_depth(position);
        if (depth > 0.0f)
        {
            m_can_jump = true;
            if (m_character_v_speed < 1.f) m_air_time = 0.f;
            m_character_v_speed = std::max(0.0f, m_character_v_speed);
            position.y += std::min(depth, 2.0f * dt); on_ground = true;
        }

        // Submesh "collision"
        {
            float depth = 0.0f;
            for (ActorPtr& actor : App::GetGameContext()->GetActorManager()->GetActors())
            {
                if (m_prone < 0.01f && actor->ar_bounding_box.contains(position))
                {
                    const float climb = actor->ar_filename.find("rigit_lift") != std::string::npos ? 0.45f : 0.6f; // Rig It: step over the arms of the lift, but don't get carried up by them when they hang overhead. Onto a vehicle as high as it lets him, see CharacterBump.cpp
                    for (RigItWall const& w : actor->rigitWalls()) if (w.floor) // Rig It
                    {
                        Vector3 q[4]; for (int k = 0; k < 4; k++) q[k] = w.p[k].Where([&](int n) { return actor->ar_nodes[n].AbsPosition; });
                        Vector3 toe = actor->ar_nodes[0].AbsPosition - position; toe.y = 0.f; toe.normalise(); // the bumper keeps him from standing right under it
                        for (float reach : { 0.f, 0.2f }) for (int k = 1; k < 3; k++) { auto up = Math::intersects(Ray(position + toe * reach, Vector3::UNIT_Y), q[0], q[k], q[k + 1]); if (up.first && up.second < 1.8f) { depth = std::max(depth, up.second); m_on = actor->ar_instance_id; } }
                    }
                    for (int i = 0; i < actor->ar_num_collcabs; i++)
                    {
                        if (actor->rigitMuted(i)) continue;
                        int tmpv = actor->ar_collcabs[i] * 3;
                        Vector3 a = actor->ar_nodes[actor->ar_cabs[tmpv + 0]].AbsPosition;
                        Vector3 b = actor->ar_nodes[actor->ar_cabs[tmpv + 1]].AbsPosition;
                        Vector3 c = actor->ar_nodes[actor->ar_cabs[tmpv + 2]].AbsPosition;
                        auto result = Math::intersects(Ray(position, Vector3::UNIT_Y), a, b, c);
                        if (result.first && result.second < climb)
                        {
                            depth = std::max(depth, result.second); if (climb > 0.5f) m_on = actor->ar_instance_id;
                        }
                    }
                }
            }
            if (depth > 0.0f)
            {
                m_can_jump = true; on_ground = false;
                if (m_character_v_speed < 1.f) m_air_time = 0.f;
                m_character_v_speed = std::max(0.0f, m_character_v_speed);
                position.y += std::min(depth, 0.05f);
            }
        }

        // Obstacle detection
        if (position != m_prev_position)
        {
            const int numstep = 100;
            Vector3 diff = position - m_prev_position;
            Vector3 base = m_prev_position + Vector3::UNIT_Y * 0.25f;
            for (int i = 1; i < numstep; i++)
            {
                Vector3 query_ = base + diff * ((float)i / numstep);
                if (App::GetGameContext()->GetTerrain()->GetCollisions()->collisionCorrect(&query_, false))
                {
                    m_character_v_speed = std::max(0.0f, m_character_v_speed); m_fling *= 0.5f;
                    position = m_prev_position + diff * ((float)(i - 1) / numstep);
                    position.y += 0.025f;
                    break;
                }
            }
        }

        m_prev_position = position;

        // ground contact
        float pheight = App::GetGameContext()->GetTerrain()->getGroundHeightAt(position);

        if (position.y < pheight)
        {
            const float step = pheight - position.y; // Rig It: a curb is walked up, not teleported onto
            position.y = step > 0.06f && step < 0.7f && m_character_v_speed > -2.f ? position.y + std::max(0.03f, 3.f * dt) : pheight;
            if (m_character_v_speed < 1.f) m_air_time = 0.f;
            m_character_v_speed = 0.0f;
            m_can_jump = true; on_ground = true;
        }
        if (on_ground) this->landed();

        // water stuff
        bool isswimming = false;
        float wheight = -99999;

        if (App::GetGameContext()->GetTerrain()->getWater())
        {
            wheight = App::GetGameContext()->GetTerrain()->getWater()->CalcWavesHeight(position);
            if (position.y < wheight - 1.8f)
            {
                position.y = wheight - 1.8f;
                m_character_v_speed = 0.0f;
            }
        }

        // 0.1 due to 'jumping' from waves -> not nice looking
        if (App::GetGameContext()->GetTerrain()->getWater() && (wheight - pheight > 1.8f) && (position.y + 0.1f <= wheight))
        {
            isswimming = true;
        }

        float tmpJoy = 0.0f;
        if (m_can_jump && m_prone < 0.01f)
        {
            if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_JUMP))
            {
                m_character_v_speed = 3.6f; // Rig It: a real jump, about 65 cm
                m_can_jump = false;
                m_air_time = 0.2f;
                m_jumps++;
            }
        }

        const Ogre::Vector3 led_from = position; const Ogre::Radian led_facing = m_character_rotation; const std::string led_anim = m_anim_name; const float led_anim_time = m_anim_time; // Rig It: see lead()
        bool idleanim = true;
        float tmpGoForward = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_FORWARD)
                             + RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_ROT_UP);
        float tmpGoBackward = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_BACKWARDS)
                             + RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_ROT_DOWN);
        bool not_walking = (tmpGoForward == 0.f && tmpGoBackward == 0.f);

        tmpJoy = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_RIGHT);
        if (tmpJoy > 0.0f)
        {
            float scale = RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU) ? 0.1f : 1.0f;
            setRotation(m_character_rotation + dt * 2.0f * scale * Radian(tmpJoy));
            if (!isswimming && not_walking)
            {
                this->SetAnimState("Turn", -dt);
                idleanim = false;
            }
        }

        tmpJoy = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_LEFT);
        if (tmpJoy > 0.0f)
        {
            float scale = RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU) ? 0.1f : 1.0f;
            setRotation(m_character_rotation - dt * scale * 2.0f * Radian(tmpJoy));
            if (!isswimming && not_walking)
            {
                this->SetAnimState("Turn", dt);
                idleanim = false;
            }
        }

        float tmpRun = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_RUN);
        float accel = 1.0f;

        tmpJoy = accel = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_SIDESTEP_LEFT);
        if (tmpJoy > 0.0f)
        {
            if (tmpRun > 0.0f)
                accel = 3.0f * tmpRun;
            // animation missing for that
            position += dt * pace * m_character_h_speed * 0.5f * accel * Vector3(cos(m_character_rotation.valueRadians() - Math::HALF_PI), 0.0f, sin(m_character_rotation.valueRadians() - Math::HALF_PI));
            if (!isswimming && not_walking)
            {
                this->SetAnimState("Side_step", -dt);
                idleanim = false;
            }
        }

        tmpJoy = accel = RoR::App::GetInputEngine()->getEventValue(EV_CHARACTER_SIDESTEP_RIGHT);
        if (tmpJoy > 0.0f)
        {
            if (tmpRun > 0.0f)
                accel = 3.0f * tmpRun;
            // animation missing for that
            position += dt * pace * m_character_h_speed * 0.5f * accel * Vector3(cos(m_character_rotation.valueRadians() + Math::HALF_PI), 0.0f, sin(m_character_rotation.valueRadians() + Math::HALF_PI));
            if (!isswimming && not_walking)
            {
                this->SetAnimState("Side_step", dt);
                idleanim = false;
            }
        }

        tmpJoy = accel = tmpGoForward;
        float tmpBack = tmpGoBackward;

        tmpJoy = std::min(tmpJoy, 1.0f);
        tmpBack = std::min(tmpBack, 1.0f);

        if (tmpJoy > 0.0f || tmpRun > 0.0f)
        {
            if (tmpRun > 0.0f)
                accel = 3.0f * tmpRun;

            float time = dt * tmpJoy * m_character_h_speed;

            if (isswimming)
            {
                this->SetAnimState("Swim_loop", time);
                idleanim = false;
            }
            else
            {
                if (tmpRun > 0.0f)
                {
                    this->SetAnimState("Run", time);
                    idleanim = false;
                }
                else
                {
                    this->SetAnimState("Walk", time);
                    idleanim = false;
                }
            }
            position += dt * pace * (tmpRun > 0.f ? 6.4f * tmpRun : 2.5f * accel) * Vector3(cos(m_character_rotation.valueRadians()), 0.0f, sin(m_character_rotation.valueRadians())); // Rig It: walk 9 km/h, run 23
        }
        else if (tmpBack > 0.0f)
        {
            float time = -dt * m_character_h_speed;
            if (isswimming)
            {
                this->SetAnimState("Spot_swim", time);
                idleanim = false;
            }
            else
            {
                this->SetAnimState("Walk", time);
                idleanim = false;
            }
            position -= dt * pace * m_character_h_speed * tmpBack * Vector3(cos(m_character_rotation.valueRadians()), 0.0f, sin(m_character_rotation.valueRadians()));
        }

        if (idleanim)
        {
            if (isswimming)
            {
                this->SetAnimState("Spot_swim", dt * 2.0f);
            }
            else
            {
                this->SetAnimState("Idle_sway", dt * 1.0f);
            }
        }

        if (m_down > 0.f) m_led = std::max(m_led, dt + 0.001f), m_led_speed = 0.f; // Rig It: nobody walks lying down
        if (m_led > 0.f) // whatever the keys said
        {
            m_led -= dt; position.x = led_from.x; position.z = led_from.z; m_character_rotation = led_facing; m_anim_name = led_anim; m_anim_time = led_anim_time;
            if (std::abs(m_led_speed) > 0.08f) this->SetAnimState("Walk", dt * m_character_h_speed * m_led_speed / 2.5f); else this->SetAnimState("Idle_sway", dt);
        }

        App::GetGfxScene()->GetPeople().PushOut(position);
        // Rig It: shoulders. A point walks right up to the wallpaper, and the eyes end up behind it
        if (m_prone < 0.01f && (std::abs(position.x - m_prev_position.x) + std::abs(position.z - m_prev_position.z)) > 1e-5f && App::GetGameContext()->GetTerrain()->GetCollisions())
        {
            Collisions* walls = App::GetGameContext()->GetTerrain()->GetCollisions(); const float up = 1.35f - 0.55f * m_crouch;
            for (float h : { 0.5f, up }) { const Vector3 p = position + Vector3(0.f, h, 0.f), q = walls->keepOff(p, 0.27f, false); position.x += q.x - p.x; position.z += q.z - p.z; }
        }
        if (meets) { this->meetVehicles(position, stood, 0.f); this->noteVehicles(position); this->lieAfterFall(position, dt); }
        m_character_position = position;
    }
    else if (m_actor_coupling) // The character occupies a vehicle or machine
    {
        // Animation
        float angle = m_actor_coupling->ar_hydro_dir_wheel_display * -1.0f; // not getSteeringAngle(), but this, as its smoothed
        float anim_time_pos = ((angle + 1.0f) * 0.5f) * m_driving_anim_length;
        // prevent animation flickering on the borders:
        if (anim_time_pos < 0.01f)
        {
            anim_time_pos = 0.01f;
        }
        if (anim_time_pos > m_driving_anim_length - 0.01f)
        {
            anim_time_pos = m_driving_anim_length - 0.01f;
        }
        m_anim_name = "Driving"; this->forgetVehicles();
        m_anim_time = anim_time_pos;
        m_net_last_anim_time = 0.0f;
    }

#ifdef USE_SOCKETW
    if ((App::mp_state->getEnum<MpState>() == MpState::CONNECTED) && !m_is_remote)
    {
        this->SendStreamData();
    }
#endif // USE_SOCKETW
}

void Character::move(Vector3 offset)
{
    m_character_position += offset;  //ASYNCSCENE OLD m_character_scenenode->translate(offset);
}

// Helper function
void Character::ReportError(const char* detail)
{
#ifdef USE_SOCKETW
    std::string username;
    RoRnet::UserInfo info;
    if (!App::GetNetwork()->GetUserInfo(m_source_id, info))
        username = "~~ERROR getting username~~";
    else
        username = info.username;

    char msg_buf[300];
    snprintf(msg_buf, 300,
        "[RoR|Networking] ERROR on m_is_remote character (User: '%s', SourceID: %d, StreamID: %d): ",
        username.c_str(), m_source_id, m_stream_id);

    LOGSTREAM << msg_buf << detail;
#endif
}

void Character::SendStreamSetup()
{
#ifdef USE_SOCKETW
    if (m_is_remote)
        return;

    RoRnet::StreamRegister reg;
    memset(&reg, 0, sizeof(reg));
    reg.status = 1;
    strcpy(reg.name, "default");
    reg.type = 1;
    reg.data[0] = 2;

    App::GetNetwork()->AddLocalStream(&reg, sizeof(RoRnet::StreamRegister));

    m_source_id = reg.origin_sourceid;
    m_stream_id = reg.origin_streamid;
#endif // USE_SOCKETW
}

void Character::SendStreamData()
{
#ifdef USE_SOCKETW
    if (m_net_timer.getMilliseconds() - m_net_last_update_time < 100)
        return;

    // do not send position data if coupled to an actor already
    if (m_actor_coupling)
        return;

    m_net_last_update_time = m_net_timer.getMilliseconds();

    NetCharacterMsgPos msg;
    msg.command = CHARACTER_CMD_POSITION;
    msg.pos_x = m_character_position.x;
    msg.pos_y = m_character_position.y;
    msg.pos_z = m_character_position.z;
    msg.rot_angle = m_character_rotation.valueRadians();
    strncpy(msg.anim_name, m_anim_name.c_str(), CHARACTER_ANIM_NAME_LEN);
    msg.anim_time = m_anim_time - m_net_last_anim_time;

    m_net_last_anim_time = m_anim_time;

    App::GetNetwork()->AddPacket(m_stream_id, RoRnet::MSG2_STREAM_DATA_DISCARDABLE, sizeof(NetCharacterMsgPos), (char*)&msg);
#endif // USE_SOCKETW
}

void Character::receiveStreamData(unsigned int& type, int& source, unsigned int& streamid, char* buffer)
{
#ifdef USE_SOCKETW
    if (type == RoRnet::MSG2_STREAM_DATA && m_source_id == source && m_stream_id == streamid)
    {
        auto* msg = reinterpret_cast<NetCharacterMsgGeneric*>(buffer);
        if (msg->command == CHARACTER_CMD_POSITION)
        {
            auto* pos_msg = reinterpret_cast<NetCharacterMsgPos*>(buffer);
            this->setPosition(Ogre::Vector3(pos_msg->pos_x, pos_msg->pos_y, pos_msg->pos_z));
            this->setRotation(Ogre::Radian(pos_msg->rot_angle));
            if (strnlen(pos_msg->anim_name, CHARACTER_ANIM_NAME_LEN) < CHARACTER_ANIM_NAME_LEN)
            {
                this->SetAnimState(pos_msg->anim_name, pos_msg->anim_time);
            }
        }
        else if (msg->command == CHARACTER_CMD_DETACH)
        {
            if (m_actor_coupling != nullptr)
                this->SetActorCoupling(false, nullptr);
            else
                this->ReportError("Received command `DETACH`, but not currently attached to a vehicle. Ignoring command.");
        }
        else if (msg->command == CHARACTER_CMD_ATTACH)
        {
            auto* attach_msg = reinterpret_cast<NetCharacterMsgAttach*>(buffer);
            ActorPtr beam = App::GetGameContext()->GetActorManager()->GetActorByNetworkLinks(attach_msg->source_id, attach_msg->stream_id);
            if (beam != nullptr)
            {
                this->SetActorCoupling(true, beam);
            }
            else
            {
                char err_buf[200];
                snprintf(err_buf, 200, "Received command `ATTACH` with target{SourceID: %d, StreamID: %d}, "
                    "but corresponding vehicle doesn't exist. Ignoring command.",
                    attach_msg->source_id, attach_msg->stream_id);
                this->ReportError(err_buf);
            }
        }
        else
        {
            char err_buf[100];
            snprintf(err_buf, 100, "Received invalid command: %d. Cannot process.", msg->command);
            this->ReportError(err_buf);
        }
    }
#endif
}

void Character::SetActorCoupling(bool enabled, ActorPtr actor)
{
    m_actor_coupling = actor;
#ifdef USE_SOCKETW
    if (App::mp_state->getEnum<MpState>() == MpState::CONNECTED && !m_is_remote)
    {
        if (enabled)
        {
            NetCharacterMsgAttach msg;
            msg.command = CHARACTER_CMD_ATTACH;
            msg.source_id = m_actor_coupling->ar_net_source_id;
            msg.stream_id = m_actor_coupling->ar_net_stream_id;
            App::GetNetwork()->AddPacket(m_stream_id, RoRnet::MSG2_STREAM_DATA, sizeof(NetCharacterMsgAttach), (char*)&msg);
        }
        else
        {
            NetCharacterMsgGeneric msg;
            msg.command = CHARACTER_CMD_DETACH;
            App::GetNetwork()->AddPacket(m_stream_id, RoRnet::MSG2_STREAM_DATA, sizeof(NetCharacterMsgGeneric), (char*)&msg);
        }
    }
#endif // USE_SOCKETW
}

ActorPtr Character::GetActorCoupling() { return m_actor_coupling; }

// --------------------------------
// GfxCharacter

GfxCharacter* Character::SetupGfx()
{
    m_driving_anim_length = 1.f;
    if (m_look.empty()) m_look = "body_m,d6a080;brows,3e2a1e;hair_short,3e2a1e;top_flannel_m,96281f,221e22;leg_jeans_m,344a70,283858;shoe_boots,7a5230,3c2c22";

    m_gfx_character = new GfxCharacter();
    m_gfx_character->xc_person.reset(new Person(m_instance_name));
    m_gfx_character->xc_person->SetLook(m_look);
    m_gfx_character->xc_person->SetVisible(false);
    m_gfx_character->xc_scenenode = m_gfx_character->xc_person->GetNode();
    m_gfx_character->xc_character = this;
    m_gfx_character->xc_instance_name = m_instance_name;

    return m_gfx_character;
}

RoR::GfxCharacter::~GfxCharacter() {}

void RoR::GfxCharacter::BufferSimulationData()
{
    xc_simbuf_prev = xc_simbuf;

    xc_simbuf.simbuf_character_pos          = xc_character->getPosition();
    xc_simbuf.simbuf_character_rot          = xc_character->getRotation();
    xc_simbuf.simbuf_color_number           = xc_character->GetColorNum();
    xc_simbuf.simbuf_net_username           = xc_character->GetNetUsername();
    xc_simbuf.simbuf_is_remote              = xc_character->GetIsRemote();
    xc_simbuf.simbuf_actor_coupling         = xc_character->GetActorCoupling();
    xc_simbuf.simbuf_anim_name              = xc_character->GetAnimName();
    xc_simbuf.simbuf_anim_time              = xc_character->GetAnimTime();
}

void RoR::GfxCharacter::UpdateCharacterInScene(float dt)
{
    Person::Moment now; bool show = true;
    xc_person->SetLook(xc_character->getLook());
    ActorPtr actor = xc_simbuf.simbuf_actor_coupling;
    if (xc_character->m_lying) { now.pos = xc_character->m_lie_pos; now.rot = xc_character->m_lie_rot; now.lying = true; }
    else if (actor == nullptr && App::GetCoop()->RideSeat(now.pos, now.rot))
    {
        now.seated = true; float best = 3.f; // a passenger's feet stand on the same floor
        for (ActorPtr& a : App::GetGameContext()->GetActorManager()->GetActors()) { if (!a || !a->GetGfxActor() || a->ar_state == ActorState::DISPOSED) continue; const float d = a->getPosition().distance(now.pos); if (d < best && a->getNodeByName("fr_A3Rd") >= 0) { best = d; now.floor = a->GetGfxActor()->DriverFloor(now.pos, now.rot); } }
    }
    else if (xc_character->m_sit && actor == nullptr) { now.seated = true; now.pos = xc_character->m_sit_pos + Ogre::Vector3(0.f, 0.09f, 0.f); now.rot = Ogre::Quaternion(-Ogre::Radian(xc_character->m_sit_facing), Ogre::Vector3::UNIT_Y); now.inside_view = App::GetCameraManager()->GetCameraNode()->getPosition().distance(now.pos + Ogre::Vector3(0.f, 0.69f, 0.f)) < 0.42f; }
    else if (actor != nullptr)
    {
        GfxActor* gfx = actor->GetGfxActor(); show = gfx->HasDriverSeatProp() && gfx->GetSimDataBuffer().simbuf_actor_state != ActorState::NETWORKED_HIDDEN;
        if (show)
        {
            now.seated = true; gfx->CalculateDriverPos(now.pos, now.rot); now.floor = gfx->DriverFloor(now.pos, now.rot);
            Ogre::Vector3 pos, face, up; float turn = 0.f; now.wheel = gfx->GetSteeringWheel(pos, face, up, turn);
            if (now.wheel) { const Ogre::Quaternion inv = now.rot.Inverse(); now.wheel_pos = inv * (pos - (now.pos - now.rot * Ogre::Vector3(0.f, 0.965f, 0.f))); now.wheel_face = inv * face; now.wheel_up = inv * up; now.wheel_turn = turn; now.wheel_radius = 0.19f; }
            { Ogre::Vector3 hip, grip[2], out[2], foot[2]; Ogre::Quaternion r; float steer = 0.f; if (gfx->GetBikeRider(hip, r, grip, out, foot, steer)) { now.pos = hip; now.rot = r; now.bars = true; now.wheel = false; now.wheel_turn = steer; now.tuck = actor->m_bike_sit.tuck; const Ogre::Quaternion inv = r.Inverse(); const Ogre::Vector3 o = hip - r * Ogre::Vector3(0.f, 0.965f, 0.f); for (int i = 0; i < 2; i++) { now.bar_at[i] = inv * (grip[i] - o); now.bar_out[i] = inv * out[i]; now.foot_at[i] = inv * (foot[i] - o); } } }
            if (actor->ar_engine) now.gas = actor->ar_engine->getAcc();
            now.brake = actor->ar_brake;
            now.inside_view = !xc_simbuf.simbuf_is_remote && App::GetCameraManager()->GetCurrentBehavior() == CameraManager::CAMERA_BEHAVIOR_VEHICLE_CINECAM;
            if (now.wheel && now.inside_view) { const Ogre::Vector3 d = now.rot.Inverse() * (App::GetCameraManager()->GetCameraNode()->getOrientation() * Ogre::Vector3::NEGATIVE_UNIT_Z); const float yaw = std::atan2(d.z, d.x); now.aside = d.y < -.06f && yaw > .25f && yaw < 1.3f ? Ogre::Math::Clamp((yaw - .25f) / .10f, 0.f, 1.f) : 0.f; }
        }
    }
    else
    {
        now.pos = xc_simbuf.simbuf_character_pos; now.rot = Ogre::Quaternion(-xc_simbuf.simbuf_character_rot, Ogre::Vector3::UNIT_Y);
        if (!xc_simbuf.simbuf_is_remote)
        {
            now.air = xc_character->getAirTime(); now.crouch = xc_character->getCrouch();
            const Ogre::Vector3 eye = App::GetCameraManager()->GetCameraNode()->getOrientation() * Ogre::Vector3::NEGATIVE_UNIT_Z; now.look = std::asin(Ogre::Math::Clamp(eye.y, -1.f, 1.f)) + 0.17f;
            now.inside_view = App::GetCameraManager()->GetCameraNode()->getPosition().distance(now.pos + Ogre::Vector3(0.f, 1.68f - 0.72f * now.crouch, 0.f)) < 0.42f; // through its own eyes, or squeezed against a wall
        }
    }
    xc_person->SetVisible(show);
    xc_person->Update(now, dt);

    // Multiplayer label
#ifdef USE_SOCKETW
    if (App::mp_state->getEnum<MpState>() == MpState::CONNECTED && !xc_simbuf.simbuf_actor_coupling)
    {
        if ((!xc_simbuf.simbuf_is_remote && !App::mp_hide_own_net_label->getBool()) ||
            (xc_simbuf.simbuf_is_remote && !App::mp_hide_net_labels->getBool()))
        {
            float camDist = (xc_scenenode->getPosition() - App::GetCameraManager()->GetCameraNode()->getPosition()).length();
            Ogre::Vector3 scene_pos = xc_scenenode->getPosition();
            scene_pos.y += (1.9f + camDist / 100.0f);

            App::GetGfxScene()->DrawNetLabel(scene_pos, camDist, xc_simbuf.simbuf_net_username, xc_simbuf.simbuf_color_number);
        }
    }
#endif // USE_SOCKETW
}
