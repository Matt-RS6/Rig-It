/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2017-2020 Petr Ohlidal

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

#include "CameraManager.h"
#include "Coop.h"

#include "GfxActor.h"

#include "AppContext.h"
#include "ApproxMath.h"
#include "Actor.h"
#include "ActorManager.h"
#include "Character.h"
#include "Collisions.h"
#include "Console.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "InputEngine.h"
#include "Language.h"
#include "OverlayWrapper.h"
#include "Replay.h"
#include "Terrain.h"
#include "GUIManager.h"
#include "PerVehicleCameraContext.h"
#include "GfxWater.h"

using namespace Ogre;
using namespace RoR;

static const float VIEW_EASE = 0.022f; // seconds the view trails the mouse, on foot
static const float STEP_EASE = 0.060f; // up and down over uneven ground
static const float SEAT_EASE = 0.030f; // in the truck: takes the buzz out of the road
static const Ogre::Vector3 CHARACTERCAM_OFFSET_1ST_PERSON(0.0f, 1.82f, 0.0f);
static const Ogre::Vector3 CHARACTERCAM_OFFSET_3RD_PERSON(0.0f, 1.45f, 0.0f);
static const float CHARACTERCAM_SHOULDER = 0.45f; // Rig It: look past the right shoulder, so the crosshair isn't on the player's back
static const int           SPLINECAM_DRAW_RESOLUTION = 200;
static const int           DEFAULT_INTERNAL_CAM_PITCH = -15;
static const float         TRANS_SPEED = 50.f;
static const float         ROTATE_SPEED = 100.f;

/// Rig It: how much of the way is free of the walls of a closed trailer, for somebody who stands in it: a roof over his head, a floor under him. See CharacterBump.cpp
float roomClear(Vector3 const& from, Vector3 const& to)
{
    float clear = 1.f;
    for (ActorPtr const& a : App::GetGameContext()->GetActorManager()->GetActors())
    {
        if (a->ar_state == ActorState::DISPOSED || a->ar_state == ActorState::NETWORKED_HIDDEN || a->ar_num_nodes == 0 || a->ar_filename.find("rigit_haul_box") == std::string::npos || a->ar_nodes[0].AbsPosition.squaredDistance(from) > 100.f) continue;
        bool over = false, under = false; float way = 1.f; const Ray up(from, Vector3::UNIT_Y), down(from, Vector3::NEGATIVE_UNIT_Y), ray(from, to - from);
        for (int i = 0; i < a->ar_num_collcabs; i++)
        {
            if (a->rigitMuted(i)) continue; const int* c = &a->ar_cabs[a->ar_collcabs[i] * 3]; const Vector3 p = a->ar_nodes[c[0]].AbsPosition, q = a->ar_nodes[c[1]].AbsPosition, r = a->ar_nodes[c[2]].AbsPosition;
            over = over || Math::intersects(up, p, q, r, true, true).first; under = under || Math::intersects(down, p, q, r, true, true).first;
            const auto hit = Math::intersects(ray, p, q, r, true, true); if (hit.first) way = std::min(way, (float)hit.second);
        }
        if (over && under) clear = std::min(clear, way);
    }
    return clear;
}

bool intersectsTerrain(Vector3 a, Vector3 b) // internal helper
{
    b.y = std::max(b.y, App::GetGameContext()->GetTerrain()->getGroundHeightAt(b) + 1.0f);

    int steps = std::max(3.0f, a.distance(b) * 2.0f);
    for (int i = 1; i < steps; i++)
    {
        Vector3 pos = a + (b - a) * (float)i / steps;
        float h = App::GetGameContext()->GetTerrain()->getGroundHeightAt(pos);
        if (h > pos.y)
        {
            return true;
        }
    }
    return App::GetGameContext()->GetTerrain()->GetCollisions()->intersectsTris(Ray(a, b - a)).first;
}

bool intersectsTerrain(Vector3 a, Vector3 start, Vector3 end, float interval) // internal helper
{
    int steps = std::max(3.0f, start.distance(end) * (6.0f / interval));
    for (int i = 0; i <= steps; i++)
    {
        Vector3 b = start + (end - start) * (float)i / steps;
        if (intersectsTerrain(a, b))
        {
            return true;
        }
    }
    return false;
}

CameraManager::CameraManager() :
      m_current_behavior(CAMERA_BEHAVIOR_INVALID)
    , m_cct_dt(0.0f)
    , m_cct_trans_scale(1.0f)
    , m_cct_sim_speed(1.0f)
    , m_cam_before_toggled(CAMERA_BEHAVIOR_INVALID)
    , m_prev_toggled_cam(CAMERA_BEHAVIOR_INVALID)
    , m_charactercam_is_3rdperson(true)
    , m_splinecam_num_linked_beams(0)
    , m_splinecam_auto_tracking(false)
    , m_splinecam_spline(new SimpleSpline())
    , m_splinecam_spline_closed(false)
    , m_splinecam_spline_len(1.0f)
    , m_splinecam_mo(0)
    , m_splinecam_spline_pos(0.5f)
    , m_staticcam_force_update(false)
    , m_staticcam_fov_exponent(1.0f)
    , m_cam_rot_x(0.0f)
    , m_cam_rot_y(0.3f)
    , m_cam_dist(5.f)
    , m_cam_dist_min(0.f)
    , m_cam_dist_max(0.f)
    , m_cam_target_direction(0.f)
    , m_cam_target_pitch(0.f)
    , m_cam_ratio (11.f)
    , m_cam_look_at(Ogre::Vector3::ZERO)
    , m_cam_look_at_last(Ogre::Vector3::ZERO)
    , m_cam_limit_movement(true)
    , m_camera_node(nullptr)
{
    m_cct_player_actor = nullptr;
    m_staticcam_update_timer.reset();

    m_camera = App::GetGfxScene()->GetSceneManager()->createCamera("PlayerCam");
    m_camera->setNearClipDistance(0.5);
    m_camera->setAutoAspectRatio(true);
    this->CreateCameraNode();

    App::GetAppContext()->GetViewport()->setCamera(m_camera);
}

CameraManager::~CameraManager()
{
    if (m_splinecam_spline)
        delete m_splinecam_spline;
    if (m_splinecam_mo)
        delete m_splinecam_mo;
}

void CameraManager::CreateCameraNode()
{
    ROR_ASSERT(!m_camera_node);
    m_camera_node = App::GetGfxScene()->GetSceneManager()->getRootSceneNode()->createChildSceneNode("PlayerCamNode");
    m_camera_node->setFixedYawAxis(true);
    m_camera_node->attachObject(m_camera);
}

void CameraManager::ReCreateCameraNode()
{
    m_camera_node = nullptr; // after call to `Ogre::SceneManager::ClearScene()`, the node pointer is invalid.
    this->CreateCameraNode();
}

bool CameraManager::EvaluateSwitchBehavior()
{
    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER: {
        if (m_charactercam_is_3rdperson)
        {
            m_charactercam_is_3rdperson = false;
            this->ResetCurrentBehavior();
            return false;
        }
        else // first person
        {
            m_charactercam_is_3rdperson = true;
            if (m_cct_player_actor != nullptr) return true;
            this->ResetCurrentBehavior(); // Rig It: on foot there are two views; a camera on a tripod somewhere is no way to walk
            return false;
        }
    }
    case CAMERA_BEHAVIOR_STATIC:          return true;
    case CAMERA_BEHAVIOR_VEHICLE:         return true;
    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:  return true;
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM: {
        if ( (m_cct_player_actor != nullptr)
            && (m_cct_player_actor->ar_current_cinecam) < (m_cct_player_actor->ar_num_cinecams-1) )
        {
            m_cct_player_actor->ar_current_cinecam++;
            m_cct_player_actor->NotifyActorCameraChanged();
            return false;
        }
        return true;
    }
    case CAMERA_BEHAVIOR_FREE:            return true;
    case CAMERA_BEHAVIOR_FIXED:           return true;
    case CAMERA_BEHAVIOR_ISOMETRIC:       return true;
    case CAMERA_BEHAVIOR_INVALID:         return true;
    default:                              return false;
    }
}

void CameraManager::UpdateCurrentBehavior()
{
    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER: {
        if (!App::GetGameContext()->GetPlayerCharacter())
            return;
        // Rig It: a touch of easing on the mouse, short enough that the view still goes where you point it
        const float turn_to = App::GetGameContext()->GetPlayerCharacter()->getRotation().valueRadians();
        const float follow = 1.f - std::exp(-m_cct_dt / std::max(1e-4f, VIEW_EASE * App::io_look_smooth->getFloat()));
        if (m_view_fresh) { m_view_turn = turn_to; m_view_tilt = m_cam_rot_y.valueRadians(); }
        m_view_turn += std::remainder(turn_to - m_view_turn, Math::TWO_PI) * follow;
        m_view_tilt += (m_cam_rot_y.valueRadians() - m_view_tilt) * follow;
        m_cam_target_direction = -Radian(m_view_turn) - Radian(Math::HALF_PI);
        if (m_charactercam_is_3rdperson)
            m_cam_rot_x = Radian(0); // Rig It: always behind the player
        if (App::GetGameContext()->GetPlayerCharacter()->m_prone_want) { if (m_charactercam_is_3rdperson && !m_back_to_3rd) { m_charactercam_is_3rdperson = false; m_back_to_3rd = true; this->ResetCurrentBehavior(); } }
        else if (m_back_to_3rd) { m_back_to_3rd = false; m_charactercam_is_3rdperson = true; this->ResetCurrentBehavior(); }
        Ogre::Vector3 offset = (!m_charactercam_is_3rdperson) ? CHARACTERCAM_OFFSET_1ST_PERSON : CHARACTERCAM_OFFSET_3RD_PERSON;
        offset.y -= (m_charactercam_is_3rdperson ? 0.45f : 0.72f) * App::GetGameContext()->GetPlayerCharacter()->getCrouch();
        const float prone = App::GetGameContext()->GetPlayerCharacter()->getProne(); offset.y -= prone * prone * (3.f - 2.f * prone) * (offset.y - (m_charactercam_is_3rdperson ? 0.75f : 0.24f)); // Rig It: on the creeper
        m_cam_look_at = App::GetGameContext()->GetPlayerCharacter()->getPosition() + offset;
        // small steps in the ground don't jolt the eyes
        const Vector3 moved = m_cam_look_at - m_view_from; m_view_from = m_cam_look_at;
        if (m_view_fresh || moved.squaredLength() > 4.f) m_view_trail = Vector3::ZERO;
        else { m_view_trail -= moved; m_view_trail *= Vector3(1.f - follow, std::exp(-m_cct_dt / STEP_EASE), 1.f - follow); }
        if (App::GetCoop()->IsRiding() || App::GetGameContext()->GetPlayerCharacter()->isCarried()) m_view_trail = Vector3::ZERO; // there are no steps in the air, and at 60 mph this would be a yard
        m_view_fresh = false;
        if (!m_charactercam_is_3rdperson)
        {
            this->GetCameraNode()->setPosition(m_cam_look_at + m_view_trail);
            this->GetCameraNode()->setOrientation(Quaternion(Radian(-m_view_turn - Math::HALF_PI), Vector3::UNIT_Y) * Quaternion(Radian(-m_view_tilt), Vector3::UNIT_X));
            m_cam_look_at_last = m_cam_look_at; // where the outside view starts from
            return;
        }
        m_cam_look_at += m_view_trail;
        m_cam_ratio = 1.f / (1.f - std::exp(-std::max(m_cct_dt, 0.0005f) / 0.08f)) - 1.f; // the same at every frame rate
        if (m_charactercam_is_3rdperson)
        {
            const float turn = m_view_turn;
            const Ogre::Vector3 right(-std::sin(turn), 0.f, std::cos(turn)); float room = 1.f; // less of it with a wall at your side
            if (App::GetGameContext()->GetTerrain() && App::GetGameContext()->GetTerrain()->GetCollisions())
                room = App::GetGameContext()->GetTerrain()->GetCollisions()->nearestTri(m_cam_look_at, m_cam_look_at + right * (CHARACTERCAM_SHOULDER + 0.25f));
            room = std::min(room, roomClear(m_cam_look_at, m_cam_look_at + right * (CHARACTERCAM_SHOULDER + 0.25f)));
            const float ease = 1.f - std::exp(-m_cct_dt * 7.f);
            m_closeup += (m_closeup_want - m_closeup) * ease;
            m_cam_look_at.y += 0.13f * m_closeup;
            m_cam_rot_y = Radian(Math::Clamp(m_cam_rot_y.valueRadians(), Degree(-10.f - 62.f * m_closeup).valueRadians(), Degree(50).valueRadians()));
            m_cam_look_at += right * (room < 1.f ? std::max(0.f, room * (CHARACTERCAM_SHOULDER + 0.25f) - 0.25f) : CHARACTERCAM_SHOULDER);
        }

        CameraManager::CameraBehaviorOrbitUpdate();
        // Rig It: no room behind the player (a hallway, a corner)? Then look through their eyes until there is, not at their back from 10 cm
        const float arm = m_cam_arm.length();
        m_squeezed = m_squeezed ? (m_cam_clear < 0.95f && arm < 1.15f) : (m_cam_clear < 0.9f && arm < 0.8f);
        m_squeeze = Math::Clamp(m_squeeze + (m_squeezed ? 5.f : -5.f) * m_cct_dt, 0.f, 1.f);
        if (m_squeeze > 0.f)
        {
            const float k = m_squeeze * m_squeeze * (3.f - 2.f * m_squeeze);
            const Vector3 eye = App::GetGameContext()->GetPlayerCharacter()->getPosition() + CHARACTERCAM_OFFSET_1ST_PERSON - Vector3(0.f, 0.72f * App::GetGameContext()->GetPlayerCharacter()->getCrouch(), 0.f) + m_view_trail;
            const Quaternion look = Quaternion(Radian(-m_view_turn - Math::HALF_PI), Vector3::UNIT_Y) * Quaternion(Radian(-m_view_tilt), Vector3::UNIT_X);
            this->GetCameraNode()->setPosition(Math::lerp(this->GetCameraNode()->getPosition(), eye, k));
            this->GetCameraNode()->setOrientation(Quaternion::Slerp(k, this->GetCameraNode()->getOrientation(), look, true));
            m_cam_arm_position = this->GetCameraNode()->getPosition();
        }
        return;
    }

    case CAMERA_BEHAVIOR_STATIC:
        m_staticcam_fov_exponent = App::gfx_static_cam_fov_exp->getFloat();
        this->UpdateCameraBehaviorStatic();
        return;

    case CAMERA_BEHAVIOR_VEHICLE:         this->UpdateCameraBehaviorVehicle();  return;
    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:  this->CameraBehaviorVehicleSplineUpdate();  return;
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM: {
        CameraManager::CameraBehaviorOrbitUpdate();

        const NodeNum_t pos_node  = m_cct_player_actor->ar_camera_node_pos [m_cct_player_actor->ar_current_cinecam];
        const NodeNum_t dir_node  = m_cct_player_actor->ar_camera_node_dir [m_cct_player_actor->ar_current_cinecam];
        const NodeNum_t roll_node = m_cct_player_actor->ar_camera_node_roll[m_cct_player_actor->ar_current_cinecam];

        // Rig It: from positions within the truck, which are exact. Those in the world come in steps of 2 mm out here, and that made the view shake
        const node_t* nodes = m_cct_player_actor->ar_nodes;
        Vector3 dir  = (nodes[pos_node].RelPosition - nodes[dir_node].RelPosition).normalisedCopy();
        Vector3 roll = (nodes[pos_node].RelPosition - nodes[roll_node].RelPosition).normalisedCopy();

        if ( m_cct_player_actor->ar_camera_node_roll_inv[m_cct_player_actor->ar_current_cinecam] )
        {
            roll = -roll;
        }

        Vector3 up = dir.crossProduct(roll);
        roll = up.crossProduct(dir);

        Quaternion orientation = Quaternion(m_cam_rot_x, up) * Quaternion(Degree(180.0) + m_cam_rot_y, roll) * Quaternion(roll, up, dir);

        // The eye rides along with the truck, but doesn't take part in every tremor
        const Quaternion truck(roll, up, dir);
        const Vector3 eye = truck.Inverse() * (nodes[m_cct_player_actor->ar_cinecam_node[m_cct_player_actor->ar_current_cinecam]].RelPosition - nodes[pos_node].RelPosition);
        const int seat = (m_cct_player_actor->ar_instance_id << 4) + m_cct_player_actor->ar_current_cinecam;
        const float follow = 1.f - std::exp(-m_cct_dt / std::max(1e-4f, SEAT_EASE * App::io_look_smooth->getFloat()));
        const bool fresh = m_seat_actor != seat; if (m_seat_actor != seat || m_seat_eye.squaredDistance(eye) > 0.25f) { m_seat_actor = seat; m_seat_view = orientation; m_seat_eye = eye; }
        m_seat_view = Quaternion::Slerp(follow, m_seat_view, orientation, true); m_seat_view.normalise();
        m_seat_eye += (eye - m_seat_eye) * follow;

        // His head is heavy and his neck gives: back when the truck pulls away, forward when it brakes, out of a bend, and a crash throws him about
        const Vector3 ahead = Vector3(dir.x, 0.f, dir.z).normalisedCopy(), right = ahead.crossProduct(Vector3::UNIT_Y); const float sway = App::io_head_sway->getFloat(), dt = std::min(m_cct_dt, 0.05f);
        const Vector3 vel = m_cct_player_actor->getVelocity(); if (fresh) { m_head_vel = vel; m_head_push = m_head_at = m_head_speed = Vector3::ZERO; m_head_shake = 0.f; }
        if (dt > 1e-4f && m_cct_dt < 0.4f)
        {
            Vector3 a = (vel - m_head_vel) / m_cct_dt; m_head_vel = vel; const float hard = a.length(); if (hard > 200.f) a *= 200.f / hard;      // put somewhere else, that isn't a crash
            m_head_push += (Vector3(a.dotProduct(right), a.y, a.dotProduct(ahead)) - m_head_push) * (1.f - std::exp(-dt / 0.05f)); if (hard > 200.f) m_head_push = Vector3::ZERO;
            const float knock = m_head_push.length(); if (knock > 14.f) m_head_shake = std::max(m_head_shake, std::min(1.f, (knock - 14.f) / 45.f));
            const Vector3 pull = -Vector3(Math::Clamp(m_head_push.x, -60.f, 60.f), Math::Clamp(m_head_push.y * 0.35f, -20.f, 20.f), Math::Clamp(m_head_push.z, -60.f, 60.f));
            for (int k = 0; k < 4; k++) { m_head_speed += (pull - m_head_at * 105.f - m_head_speed * 14.f) * (dt * 0.25f); m_head_at += m_head_speed * (dt * 0.25f); }
            const Vector3 most(0.13f, 0.05f, 0.20f); for (int k = 0; k < 3; k++) if (std::abs(m_head_at[k]) > most[k]) { m_head_at[k] = Math::Clamp(m_head_at[k], -most[k], most[k]); m_head_speed[k] = 0.f; }
            m_head_shake = std::max(0.f, m_head_shake - dt * 1.7f); m_head_clock = std::fmod(m_head_clock + dt, 100.f);
        }
        const float q = m_head_shake * m_head_shake * 0.055f, w = m_head_clock * 31.f; const Vector3 head = m_head_at * sway;
        const Quaternion nod = Quaternion(Radian(sway * (-m_head_at.z * 0.42f + q * std::sin(w))), right) * Quaternion(Radian(sway * (m_head_at.x * 0.38f + q * std::sin(w * 1.31f + 1.f))), ahead);
        const Vector3 at = nodes[pos_node].RelPosition + truck * m_seat_eye + right * head.x + Vector3::UNIT_Y * head.y + ahead * head.z, origin = m_cct_player_actor->ar_origin, in_world = origin + at;
        this->GetCameraNode()->setPosition(in_world);
        if (m_cct_player_actor->GetGfxActor()) m_cct_player_actor->GetGfxActor()->ga_eye_shift = (in_world - origin) - at;
        this->GetCameraNode()->setOrientation(nod * m_seat_view);
        return;
    }
    case CAMERA_BEHAVIOR_FREE:            this->UpdateCameraBehaviorFree(); return;
    case CAMERA_BEHAVIOR_FIXED:           this->UpdateCameraBehaviorFixed(); return;
    case CAMERA_BEHAVIOR_ISOMETRIC:       return;
    case CAMERA_BEHAVIOR_INVALID:         return;
    default:                              return;
    }
}

void CameraManager::RideAlong(Vector3 const& moved, Vector3 const& eye, Quaternion const& seat, float turned)
{
    if (m_charactercam_is_3rdperson) { this->GetCameraNode()->setPosition(this->GetCameraNode()->getPosition() + moved); return; }
    const Vector3 ahead = seat * Vector3::UNIT_X; const Quaternion level(-Radian(std::atan2(ahead.z, ahead.x)), Vector3::UNIT_Y), lean = seat * level.Inverse(); // the cab's pitch and roll; where he looks is up to him
    this->GetCameraNode()->setPosition(eye); this->GetCameraNode()->setOrientation(lean * Quaternion(-Radian(turned), Vector3::UNIT_Y) * this->GetCameraNode()->getOrientation());
}

void CameraManager::UpdateInputEvents(float dt) // Called every frame
{
    if (App::sim_state->getEnum<SimState>() != SimState::RUNNING &&
        App::sim_state->getEnum<SimState>() != SimState::EDITOR_MODE)
    {
        return;
    }

    m_cct_player_actor = App::GetGameContext()->GetPlayerActor();
    m_cct_sim_speed    = App::GetGameContext()->GetActorManager()->GetSimulationSpeed();
    m_cct_dt           = dt;
    m_cct_rot_scale    = Degree(TRANS_SPEED * dt);
    m_cct_trans_scale  = ROTATE_SPEED * dt;

    // Handle forced cinecam
    if (m_cct_player_actor && m_cct_player_actor->ar_forced_cinecam != CINECAMERAID_INVALID)
    {
        this->switchBehavior(CAMERA_BEHAVIOR_VEHICLE_CINECAM);
        m_cct_player_actor->ar_current_cinecam = m_cct_player_actor->ar_forced_cinecam;
    }
    else
    {
        if (m_current_behavior < CAMERA_BEHAVIOR_END && App::GetInputEngine()->getEventBoolValueBounce(EV_CAMERA_CHANGE))
        {
            if ((m_current_behavior == CAMERA_BEHAVIOR_INVALID) || this->EvaluateSwitchBehavior())
            {
                this->switchToNextBehavior();
            }
        }

        if (App::GetInputEngine()->getEventBoolValueBounce(EV_CAMERA_FREE_MODE_FIX))
        {
            this->ToggleCameraBehavior(CAMERA_BEHAVIOR_FIXED);
        }

        if (App::GetInputEngine()->getEventBoolValueBounce(EV_CAMERA_FREE_MODE))
        {
            this->ToggleCameraBehavior(CAMERA_BEHAVIOR_FREE);
        }
    }

    if (m_current_behavior != CAMERA_BEHAVIOR_INVALID)
    {
        this->UpdateCurrentBehavior();
        // Rig It: on foot nothing in front of the eyes is cut away. Far land needs the picture to begin half a yard out, but not in a room
        float from = 0.5f; Collisions* walls = App::GetGameContext()->GetTerrain() ? App::GetGameContext()->GetTerrain()->GetCollisions() : nullptr;
        if (m_current_behavior == CAMERA_BEHAVIOR_CHARACTER && walls)
        {
            const Vector3 at = this->GetCameraNode()->getPosition(); if (walls->nearestTri(at, at + Vector3(0.f, 4.8f, 0.f)) < 1.f) from = 0.12f;
            else for (int i = 0; i < 8 && from > 0.12f; i++) { const float a = i * 0.7853982f; if (walls->nearestTri(at, at + Vector3(std::cos(a), 0.f, std::sin(a))) < 1.f) from = 0.12f; }
        }
        if (m_current_behavior == CAMERA_BEHAVIOR_CHARACTER ? m_camera->getNearClipDistance() != from : m_camera->getNearClipDistance() == 0.12f) m_camera->setNearClipDistance(from);
    }
    else
    {
        switchBehavior(CAMERA_BEHAVIOR_CHARACTER);
    }

    // camera FOV settings
    if (this->GetCurrentBehavior() != CameraManager::CAMERA_BEHAVIOR_STATIC) // the static camera has its own fov logic
    {
        CVar* cvar_fov = ((this->GetCurrentBehavior() == CameraManager::CAMERA_BEHAVIOR_VEHICLE_CINECAM))
            ? App::gfx_fov_internal : App::gfx_fov_external;

        int modifier = 0;
        modifier = (App::GetInputEngine()->getEventBoolValueBounce(EV_COMMON_FOV_LESS, 0.1f)) ? -1 : 0;
        modifier += (App::GetInputEngine()->getEventBoolValueBounce(EV_COMMON_FOV_MORE, 0.1f)) ?  1 : 0;
        int fov = -1;
        if (modifier != 0)
        {
            fov = cvar_fov->getInt() + modifier;
            if (fov >= 10 && fov <= 160)
            {
                cvar_fov->setVal(fov);
            }
            else
            {
                App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("FOV: Limit reached"));
            }
        }
        if (App::GetInputEngine()->getEventBoolValueBounce(EV_COMMON_FOV_RESET))
        {
            CVar* cvar_fov_default = ((this->GetCurrentBehavior() == CameraManager::CAMERA_BEHAVIOR_VEHICLE_CINECAM))
                ? App::gfx_fov_internal_default : App::gfx_fov_external_default;
            cvar_fov->setVal(cvar_fov_default->getInt());
        }

        if (fov != -1)
        {
            Str<100> msg; msg << _L("FOV: ") << fov;
            App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, msg.ToCStr());
        }
    }
}

void CameraManager::switchToNextBehavior()
{
    int i = (static_cast<int>(m_current_behavior) + 1) % CAMERA_BEHAVIOR_END;
    this->switchBehavior(static_cast<CameraBehaviors>(i));
}

void CameraManager::ResetCurrentBehavior()
{
    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER: {
        CameraManager::CameraBehaviorOrbitReset();

        // Vars from CameraBehaviorOrbit
        if (!m_charactercam_is_3rdperson)
        {
            m_cam_rot_y = 0.1f;
            m_cam_dist = 0.1f;
            m_cam_ratio = 0.0f;
        }
        else
        {
            m_cam_rot_y = 0.3f;
            m_cam_dist = 5.0f;
            m_cam_ratio = 11.0f;
        }
        m_cam_dist_min = 0;
        m_cam_target_pitch = 0.0f;
        return;
    }

    case CAMERA_BEHAVIOR_STATIC:
        m_staticcam_fov_exponent = 1.0f;
        App::gfx_static_cam_fov_exp->setVal(1.0f);
        return;

    case CAMERA_BEHAVIOR_VEHICLE:
        this->CameraBehaviorVehicleReset();
        return;

    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:  this->CameraBehaviorVehicleSplineReset();  return;
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM:
        CameraManager::CameraBehaviorOrbitReset();
        m_cam_rot_y = Degree(DEFAULT_INTERNAL_CAM_PITCH);
        App::GetCameraManager()->GetCamera()->setFOVy(Degree(App::gfx_fov_internal->getInt()));
        return;

    case CAMERA_BEHAVIOR_FREE:            return;
    case CAMERA_BEHAVIOR_FIXED:           return;
    case CAMERA_BEHAVIOR_ISOMETRIC:       return;
    case CAMERA_BEHAVIOR_INVALID:         return;
    default:                              return;
    }
}

void CameraManager::ActivateNewBehavior(CameraBehaviors new_behavior, bool reset)
{
    // Assign new behavior
    m_current_behavior = new_behavior;
    m_view_fresh = true; m_seat_actor = -1; // start where it should be, don't swing over

    // Resolve per-behavior constraints and actions
    switch (new_behavior)
    {
    case CAMERA_BEHAVIOR_FREE:
        RoR::App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("Free camera"), "camera_go.png");
        break;

    case CAMERA_BEHAVIOR_ISOMETRIC:
    case CAMERA_BEHAVIOR_FIXED:
        RoR::App::GetConsole()->putMessage(RoR::Console::CONSOLE_MSGTYPE_INFO, RoR::Console::CONSOLE_SYSTEM_NOTICE, _L("Fixed camera"), "camera_link.png");
        break;

    case CAMERA_BEHAVIOR_STATIC:
        m_staticcam_previous_fov = App::GetCameraManager()->GetCamera()->getFOVy();
        break;

    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:
        if ( (m_cct_player_actor == nullptr) || m_cct_player_actor->ar_num_camera_rails <= 0)
        {
            this->switchToNextBehavior();
            return;
        }
        else if (reset)
        {
            this->CameraBehaviorVehicleSplineReset();
            this->CameraBehaviorVehicleSplineCreateSpline();
        }
        m_cct_player_actor->ar_camera_context.behavior = RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_SPLINE;
        break;

    case CAMERA_BEHAVIOR_VEHICLE_CINECAM:
        if ((m_cct_player_actor == nullptr) || (m_cct_player_actor->ar_num_cinecams <= 0))
        {
            this->switchToNextBehavior();
            return;
        }
        else if ( reset )
        {
            this->ResetCurrentBehavior();
        }

        App::GetCameraManager()->GetCamera()->setFOVy(Degree(App::gfx_fov_internal->getInt()));

        m_cct_player_actor->prepareInside(true);

        if ( RoR::App::GetOverlayWrapper() != nullptr )
        {
            bool visible = m_cct_player_actor->ar_driveable == AIRPLANE && !App::GetGuiManager()->IsGuiHidden();
            RoR::App::GetOverlayWrapper()->showDashboardOverlays(visible, m_cct_player_actor);
        }

        m_cct_player_actor->ar_current_cinecam = std::max(0, m_cct_player_actor->ar_current_cinecam);
        m_cct_player_actor->NotifyActorCameraChanged();

        m_cct_player_actor->ar_camera_context.behavior = RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_CINECAM;
        break;

    case CAMERA_BEHAVIOR_VEHICLE:
        if ( m_cct_player_actor == nullptr )
        {
            this->switchToNextBehavior();
            return;
        }
        else if ( reset )
        {
            this->ResetCurrentBehavior();
        }
        m_cct_player_actor->ar_camera_context.behavior = RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_3rdPERSON;
        break;

    case CAMERA_BEHAVIOR_CHARACTER:
        if (m_cct_player_actor != nullptr)
        {
            this->switchToNextBehavior();
            return;
        }
        else if (reset)
        {
            this->ResetCurrentBehavior();
        }
        break;

    case CAMERA_BEHAVIOR_INVALID:
        this->CameraBehaviorOrbitReset();
        break;
    }
}

void CameraManager::DeactivateCurrentBehavior()
{
    if (m_current_behavior == CAMERA_BEHAVIOR_STATIC)
    {
        App::GetCameraManager()->GetCamera()->setFOVy(m_staticcam_previous_fov);
    }
    else if (m_current_behavior == CAMERA_BEHAVIOR_VEHICLE_CINECAM)
    {
        if ( m_cct_player_actor != nullptr )
        {
            App::GetCameraManager()->GetCamera()->setFOVy(Degree(App::gfx_fov_external->getInt()));
            m_cct_player_actor->prepareInside(false);
            m_cct_player_actor->NotifyActorCameraChanged();
        }
    }
}

void CameraManager::switchBehavior(CameraBehaviors new_behavior)
{
    if (new_behavior == m_current_behavior)
    {
        return;
    }

    this->DeactivateCurrentBehavior();

    if (m_cct_player_actor != nullptr)
    {
        m_cct_player_actor->ar_camera_context.behavior = RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_EXTERNAL;
        if (!App::GetGuiManager()->IsGuiHidden())
        {
            RoR::App::GetOverlayWrapper()->showDashboardOverlays(true, m_cct_player_actor);
        }
        if (m_current_behavior == CAMERA_BEHAVIOR_VEHICLE_CINECAM)
        {
            m_cct_player_actor->ar_current_cinecam = CINECAMERAID_INVALID;
        }
    }

    this->ActivateNewBehavior(new_behavior, true);
}

void CameraManager::SwitchBehaviorOnVehicleChange(CameraBehaviors new_behavior, ActorPtr new_vehicle)
{
    if (new_behavior == m_current_behavior)
    {
        this->NotifyContextChange();
    }

    this->DeactivateCurrentBehavior();

    m_cct_player_actor = new_vehicle;

    this->ActivateNewBehavior(new_behavior, new_behavior != m_current_behavior);
}

bool CameraManager::hasActiveBehavior()
{
    return m_current_behavior != CAMERA_BEHAVIOR_INVALID;
}

void CameraManager::ResetAllBehaviors()
{
    this->SwitchBehaviorOnVehicleChange(CAMERA_BEHAVIOR_INVALID, nullptr);
}

bool CameraManager::handleMouseMoved()
{

    if (App::sim_state->getEnum<SimState>() == SimState::PAUSED)
    {
        return true; // Do nothing when paused
    }

    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

    const float turn_x = ms.X.rel * 0.13f * App::io_look_speed->getFloat(), turn_y = ms.Y.rel * 0.13f * App::io_look_speed->getFloat() * (App::io_look_invert->getBool() ? -1.f : 1.f); // Rig It
    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER: {
        if (!App::GetGameContext()->GetPlayerCharacter())
            return false;
        if (!m_charactercam_is_3rdperson)
        {
            Radian angle = App::GetGameContext()->GetPlayerCharacter()->getRotation();

            m_cam_rot_y += Degree(turn_y);
            angle += Degree(turn_x);

            m_cam_rot_y = Radian(std::min(+Math::HALF_PI * 0.65f, m_cam_rot_y.valueRadians()));
            m_cam_rot_y = Radian(std::max(m_cam_rot_y.valueRadians(), -Math::HALF_PI * 0.9f));

            App::GetGameContext()->GetPlayerCharacter()->setRotation(angle);

            RoR::App::GetGuiManager()->SetMouseCursorVisibility(RoR::GUIManager::MouseCursorVisibility::HIDDEN);

            return true;
        }

        // Rig It: third person is locked behind the player; the mouse turns the player and tilts the view
        {
            Radian angle = App::GetGameContext()->GetPlayerCharacter()->getRotation();
            angle += Degree(turn_x);
            App::GetGameContext()->GetPlayerCharacter()->setRotation(angle);
            m_cam_rot_x = Radian(0);
            m_cam_rot_y += Degree(turn_y);
            m_cam_rot_y = Radian(Math::Clamp(m_cam_rot_y.valueRadians(), Degree(-10.f - 62.f * m_closeup).valueRadians(), Degree(50).valueRadians()));
            if (ms.Z.rel != 0 && !App::rigit_hands->getBool())
                m_cam_dist = Math::Clamp(m_cam_dist - ms.Z.rel * 0.004f, 2.5f, 14.0f);
            RoR::App::GetGuiManager()->SetMouseCursorVisibility(RoR::GUIManager::MouseCursorVisibility::HIDDEN);
            return true;
        }
    }
    case CAMERA_BEHAVIOR_STATIC:          return CameraBehaviorStaticMouseMoved();
    case CAMERA_BEHAVIOR_VEHICLE: // Rig It: like in the seat, the mouse turns the view around the vehicle and no button is needed. The wheel goes closer and away
        m_cam_rot_x += Degree(turn_x); if (m_cam_rot_x.valueRadians() > Math::PI) m_cam_rot_x -= Radian(Math::TWO_PI); else if (m_cam_rot_x.valueRadians() < -Math::PI) m_cam_rot_x += Radian(Math::TWO_PI);
        m_cam_rot_y = Radian(Math::Clamp((m_cam_rot_y + Degree(turn_y)).valueRadians(), Degree(-12.f).valueRadians(), Degree(84.f).valueRadians())); m_cam_dist -= ms.Z.rel * 0.02f;
        App::GetGuiManager()->SetMouseCursorVisibility(GUIManager::MouseCursorVisibility::HIDDEN);
        return true;
    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:  return this->CameraBehaviorVehicleSplineMouseMoved();
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM: // Rig It: in the seat the mouse is where you look, no button needed
        m_cam_rot_x = Radian(Math::Clamp((m_cam_rot_x + Degree(turn_x)).valueRadians(), Degree(-155.f).valueRadians(), Degree(155.f).valueRadians()));
        m_cam_rot_y = Radian(Math::Clamp((m_cam_rot_y - Degree(turn_y)).valueRadians(), Degree(DEFAULT_INTERNAL_CAM_PITCH - 75.f).valueRadians(), Degree(DEFAULT_INTERNAL_CAM_PITCH + 75.f).valueRadians()));
        RoR::App::GetGuiManager()->SetMouseCursorVisibility(RoR::GUIManager::MouseCursorVisibility::HIDDEN);
        return true;
    case CAMERA_BEHAVIOR_FREE: {

        App::GetCameraManager()->GetCameraNode()->yaw(Degree(-ms.X.rel * 0.13f), Ogre::Node::TS_WORLD);
        App::GetCameraManager()->GetCameraNode()->pitch(Degree(-ms.Y.rel * 0.13f));

        App::GetGuiManager()->SetMouseCursorVisibility(GUIManager::MouseCursorVisibility::HIDDEN);

        return true;
    }

    case CAMERA_BEHAVIOR_FIXED:           return false;
    case CAMERA_BEHAVIOR_ISOMETRIC:       return false;
    case CAMERA_BEHAVIOR_INVALID:         return false;
    default:                              return false;
    }
}

bool CameraManager::handleMousePressed()
{
    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

    if (ms.buttonDown(OIS::MB_Right) && ms.buttonDown(OIS::MB_Middle))
    {
        ResetCurrentBehavior();
    }

    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER:       return false;
    case CAMERA_BEHAVIOR_STATIC:          return false;
    case CAMERA_BEHAVIOR_VEHICLE:         return this->CameraBehaviorVehicleMousePressed();
    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:  return this->CameraBehaviorVehicleMousePressed();
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM: return this->CameraBehaviorVehicleMousePressed();
    case CAMERA_BEHAVIOR_FREE:            return false;
    case CAMERA_BEHAVIOR_FIXED:           return false;
    case CAMERA_BEHAVIOR_ISOMETRIC:       return false;
    case CAMERA_BEHAVIOR_INVALID:         return false;
    default:                              return false;
    }
}

void CameraManager::NotifyContextChange()
{
    switch(m_current_behavior)
    {
    case CAMERA_BEHAVIOR_CHARACTER:
    case CAMERA_BEHAVIOR_VEHICLE:
    case CAMERA_BEHAVIOR_VEHICLE_SPLINE:
    case CAMERA_BEHAVIOR_VEHICLE_CINECAM:
        m_cam_look_at_last = Vector3::ZERO;
        return;

    default:
        return;
    }
}

void CameraManager::NotifyVehicleChanged(ActorPtr new_vehicle)
{
    // Getting out of vehicle
    if (new_vehicle == nullptr)
    {
        m_cct_player_actor = nullptr;
        // Rig It: also from the camera at the roadside. It would stay there and watch while you walk off
        if (this->m_current_behavior != CAMERA_BEHAVIOR_FIXED && this->m_current_behavior != CAMERA_BEHAVIOR_FREE)
        {
            this->switchBehavior(CAMERA_BEHAVIOR_CHARACTER);
        }
        return;
    }

    // Getting in vehicle
    if (this->m_current_behavior != CAMERA_BEHAVIOR_FIXED && this->m_current_behavior != CAMERA_BEHAVIOR_STATIC &&
            this->m_current_behavior != CAMERA_BEHAVIOR_FREE)
    {
        // Change camera
        switch (new_vehicle->ar_camera_context.behavior)
        {
        case RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_3rdPERSON:
            this->SwitchBehaviorOnVehicleChange(CAMERA_BEHAVIOR_VEHICLE, new_vehicle);
            break;

        case RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_SPLINE:
            this->SwitchBehaviorOnVehicleChange(CAMERA_BEHAVIOR_VEHICLE_SPLINE, new_vehicle);
            break;

        case RoR::PerVehicleCameraContext::CAMCTX_BEHAVIOR_VEHICLE_CINECAM:
            this->SwitchBehaviorOnVehicleChange(CAMERA_BEHAVIOR_VEHICLE_CINECAM, new_vehicle);
            break;

        default:
            this->SwitchBehaviorOnVehicleChange(CAMERA_BEHAVIOR_VEHICLE, new_vehicle);
        }
    }
}

void CameraManager::ToggleCameraBehavior(CameraBehaviors new_behavior) // Only accepts FREE and FREEFIX modes
{
    ROR_ASSERT(new_behavior == CAMERA_BEHAVIOR_FIXED || new_behavior == CAMERA_BEHAVIOR_FREE);

    if (m_current_behavior == new_behavior) // Leaving toggled mode?
    {
        if (m_prev_toggled_cam != CAMERA_BEHAVIOR_INVALID)
        {
            this->switchBehavior(m_prev_toggled_cam);
            m_prev_toggled_cam = CAMERA_BEHAVIOR_INVALID;
        }
        else if (m_cam_before_toggled != CAMERA_BEHAVIOR_INVALID)
        {
            this->switchBehavior(m_cam_before_toggled);
            m_cam_before_toggled = CAMERA_BEHAVIOR_INVALID;
        }
    }
    else // Entering toggled mode
    {
        if (m_cam_before_toggled == CAMERA_BEHAVIOR_INVALID)
        {
            m_cam_before_toggled = m_current_behavior;
        }
        else
        {
            m_prev_toggled_cam = m_current_behavior;
        }
        this->switchBehavior(new_behavior);
    }
}

void CameraManager::UpdateCameraBehaviorStatic()
{
    Vector3 velocity = Vector3::ZERO;
    Radian angle = Degree(90);
    float radius = 3.0f;
    float speed = 0.0f;

    if (m_cct_player_actor)
    {
        if (m_cct_player_actor->isBeingReset())
        {
            m_staticcam_force_update |= m_cct_player_actor->getPosition().distance(m_staticcam_look_at) > 100.0f;
        }
        m_staticcam_look_at = m_cct_player_actor->getPosition();
        velocity = m_cct_player_actor->ar_nodes[0].Velocity * m_cct_sim_speed;
        if (App::GetGameContext()->GetPlayerActor()->ar_driveable != AIRPLANE)
        {
            radius = m_cct_player_actor->getMinCameraRadius();
        }
        angle = (m_staticcam_look_at - m_staticcam_position).angleBetween(velocity);
        speed = velocity.normalise();

        if (m_cct_player_actor->ar_state == ActorState::LOCAL_REPLAY)
        {
            speed *= m_cct_player_actor->getReplay()->getPrecision();
        }
    }
    else
    {
        m_staticcam_look_at = App::GetGameContext()->GetPlayerCharacter()->getPosition();
    }

    m_staticcam_force_update |= RoR::App::GetInputEngine()->getEventBoolValueBounce(EV_CAMERA_RESET, 1.0f);

    if (m_staticcam_force_update || m_staticcam_update_timer.getMilliseconds() > 1000)
    {
        Vector3 lookAt = m_staticcam_look_at;
        Vector3 lookAtPrediction = lookAt + velocity * speed;
        float distance = m_staticcam_position.distance(lookAt);
        float interval = std::max(radius, speed);
        float cmradius = std::max(radius, App::gfx_camera_height->getFloat() / 7.0f);

        if (m_staticcam_force_update ||
               (distance > cmradius * 8.0f && angle < Degree(30)) ||
               (distance < cmradius * 2.0f && angle > Degree(150)) ||
                distance > cmradius * std::max(25.0f, speed * 1.15f) ||
                intersectsTerrain(m_staticcam_position, lookAt, lookAtPrediction, interval))
        {
            const auto water = App::GetGameContext()->GetTerrain()->getWater();
            float water_height = (water && !water->IsUnderWater(lookAt)) ? water->GetStaticWaterHeight() : 0.0f;
            float desired_offset = std::max(std::sqrt(radius) * 2.89f, App::gfx_camera_height->getFloat());

            std::vector<std::pair<float, Vector3>> viable_positions;
            for (int i = 0; i < 10; i++)
            {
                Vector3 pos = lookAt;
                if (speed < 2.5f)
                {
                    float angle = Math::TWO_PI * frand();
                    pos += Vector3(cos(angle), 0, sin(angle)) * cmradius * 2.5f;
                }
                else
                {
                    float dist = std::max(cmradius * 2.5f, std::sqrt(cmradius) * speed);
                    float mrnd = Math::Clamp(0.6f * cmradius / dist, 0.0f, 0.3f);
                    float arnd = mrnd + frand() * (1.0f - mrnd);
                    float  rnd = frand() > 0.5f ? arnd : -arnd;
                    pos += (velocity + velocity.crossProduct(Vector3::UNIT_Y) * rnd) * dist;
                }
                pos.y = std::max(pos.y, water_height);
                pos.y = std::max(pos.y, App::GetGameContext()->GetTerrain()->getGroundHeightAt(pos));
                pos.y += desired_offset * (i < 7 ? 1.0f : frand());
                if (!intersectsTerrain(pos, lookAt, lookAtPrediction, interval))
                {
                    float hdiff = std::abs(pos.y - lookAt.y - desired_offset);
                    viable_positions.push_back({hdiff, pos});
                    if (hdiff < 1.0f || viable_positions.size() > 2)
                        break;
                }
            }
            if (!viable_positions.empty())
            {
                std::sort(viable_positions.begin(), viable_positions.end());
                m_staticcam_update_timer.reset();
                m_staticcam_position = viable_positions.front().second;
                m_staticcam_force_update = false;
            }
        }
    }

    static float fovExp = m_staticcam_fov_exponent;
    fovExp = (1.0f / (m_cam_ratio + 1.0f)) * m_staticcam_fov_exponent + (m_cam_ratio / (m_cam_ratio + 1.0f)) * fovExp;

    float camDist = m_staticcam_position.distance(m_staticcam_look_at);
    float fov = atan2(20.0f, std::pow(camDist, fovExp));

    this->GetCameraNode()->setPosition(m_staticcam_position);
    App::GetCameraManager()->GetCameraNode()->lookAt(m_staticcam_look_at, Ogre::Node::TS_WORLD);
    App::GetCameraManager()->GetCamera()->setFOVy(Radian(fov));
}

bool CameraManager::CameraBehaviorStaticMouseMoved()
{
    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

    if (ms.buttonDown(OIS::MB_Right))
    {
        float scale = RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU) ? 0.00002f : 0.0002f;
        m_staticcam_fov_exponent += ms.Z.rel * scale;
        m_staticcam_fov_exponent = Math::Clamp(m_staticcam_fov_exponent, 0.8f, 1.50f);
        App::gfx_static_cam_fov_exp->setVal(m_staticcam_fov_exponent);
        return true;
    }

    return false;
}

void CameraManager::CameraBehaviorOrbitUpdate()
{
    if (RoR::App::GetInputEngine()->getEventBoolValueBounce(EV_CAMERA_LOOKBACK))
    {
        if (m_cam_rot_x > Degree(0))
        {
            m_cam_rot_x = Degree(0);
        }
        else
        {
            m_cam_rot_x = Degree(180);
        }
    }

    if (App::io_invert_orbitcam->getBool() && this->GetCurrentBehavior() != CameraManager::CAMERA_BEHAVIOR_VEHICLE_CINECAM)
    {
        m_cam_rot_x += (RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_LEFT) - RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_RIGHT)) * m_cct_rot_scale;
        m_cam_rot_y += (RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_DOWN) - RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_UP)) * m_cct_rot_scale;
    }
    else
    {
        m_cam_rot_x += (RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_RIGHT) - RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_LEFT)) * m_cct_rot_scale;
        m_cam_rot_y += (RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_UP) - RoR::App::GetInputEngine()->getEventValue(EV_CAMERA_ROTATE_DOWN)) * m_cct_rot_scale;
    }
    m_cam_rot_y = std::max((Radian)Degree(-80), m_cam_rot_y);
    m_cam_rot_y = std::min(m_cam_rot_y, (Radian)Degree(88));

    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_ZOOM_IN) && m_cam_dist > 1)
    {
        m_cam_dist -= m_cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_ZOOM_IN_FAST) && m_cam_dist > 1)
    {
        m_cam_dist -= m_cct_trans_scale * 10;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_ZOOM_OUT))
    {
        m_cam_dist += m_cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_ZOOM_OUT_FAST))
    {
        m_cam_dist += m_cct_trans_scale * 10;
    }

    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_RESET))
    {
        ResetCurrentBehavior();
    }

    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_RSHIFT) && RoR::App::GetInputEngine()->isKeyDownValueBounce(OIS::KC_SPACE))
    {
        m_cam_limit_movement = !m_cam_limit_movement;
        if (m_cam_limit_movement)
        {
            RoR::App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("Limited camera movement enabled"), "camera_go.png");
        }
        else
        {
            RoR::App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("Limited camera movement disabled"), "camera_go.png");
        }
    }

    if (m_cam_limit_movement && m_cam_dist_min > 0.0f)
    {
        m_cam_dist = std::max(m_cam_dist_min, m_cam_dist);
    }
    if (m_cam_limit_movement && m_cam_dist_max > 0.0f)
    {
        m_cam_dist = std::min(m_cam_dist, m_cam_dist_max);
    }

    m_cam_dist = std::max(0.0f, m_cam_dist);

    const float near_by = m_current_behavior == CAMERA_BEHAVIOR_CHARACTER && m_charactercam_is_3rdperson ? m_closeup : 0.f;
    const float dist = near_by > 0.f ? m_cam_dist + (std::min(m_cam_dist, 1.5f) - m_cam_dist) * near_by : m_cam_dist;
    // Rig It: everything is reckoned from the point it looks at, not from the middle of the map (see m_cam_arm)
    Vector3 desiredArm = dist * 0.5f * Vector3(
        sin(m_cam_target_direction.valueRadians() + m_cam_rot_x.valueRadians()) * cos(m_cam_target_pitch.valueRadians() + m_cam_rot_y.valueRadians())
        , sin(m_cam_target_pitch.valueRadians() + m_cam_rot_y.valueRadians())
        , cos(m_cam_target_direction.valueRadians() + m_cam_rot_x.valueRadians()) * cos(m_cam_target_pitch.valueRadians() + m_cam_rot_y.valueRadians())
    );

    if (m_cam_limit_movement)
    {
        const Vector3 desiredPosition = m_cam_look_at + desiredArm;
        const float h = App::GetGameContext()->GetTerrain()->getGroundHeightAt(desiredPosition) + 1.0f;
        if (h > desiredPosition.y) desiredArm.y += h - desiredPosition.y;
    }

    if (m_cam_look_at_last == Vector3::ZERO)
    {
        m_cam_look_at_last = m_cam_look_at;
    }

    const Vector3 camDisplacement = m_cam_look_at - m_cam_look_at_last;
    Vector3 precedingArm = this->GetCameraNode()->getPosition() == m_cam_arm_position ? m_cam_arm : this->GetCameraNode()->getPosition() - m_cam_look_at_last;

    if (camDisplacement.length() > 40.f || precedingArm.distance(desiredArm) > 120.f)
    {
        // Rig It: moved to another place altogether (a saved game was loaded), so be there at once instead of flying over
        precedingArm = desiredArm;
    }

    m_cam_arm = (1.0f / (m_cam_ratio + 1.0f)) * desiredArm + (m_cam_ratio / (m_cam_ratio + 1.0f)) * precedingArm;
    m_cam_look_at_last = m_cam_look_at;

    if (App::GetGameContext()->GetTerrain()->GetCollisions() && App::GetGameContext()->GetTerrain()->GetCollisions()->forcecam)
    {
        this->GetCameraNode()->setPosition(App::GetGameContext()->GetTerrain()->GetCollisions()->forcecampos);
        App::GetGameContext()->GetTerrain()->GetCollisions()->forcecam = false;
        this->GetCameraNode()->lookAt(m_cam_look_at, Ogre::Node::TS_WORLD);
        return;
    }

    m_cam_clear = 1.f;
    if (m_cct_player_actor && m_cct_player_actor->ar_state == ActorState::LOCAL_REPLAY && camDisplacement != Vector3::ZERO)
    {
        m_cam_arm = desiredArm;
    }
    else if (App::GetGameContext()->GetTerrain()->GetCollisions() && m_cam_limit_movement)
    {
        // Rig It: stay on this side of walls, otherwise the garage and every alley are a grey screen
        const Vector3 arm = m_cam_arm;
        const float len = arm.length();
        if (len > 0.5f)
        {
            const Vector3 end = m_cam_look_at + arm * (1.f + 0.6f / len);
            float clear = App::GetGameContext()->GetTerrain()->GetCollisions()->nearestTri(m_cam_look_at, end);
            if (m_current_behavior == CAMERA_BEHAVIOR_CHARACTER) // the view has some width: door posts and corners count too
            {
                const Vector3 aside = arm.crossProduct(Vector3::UNIT_Y).normalisedCopy() * 0.22f;
                for (int i = -1; i < 2; i += 2) clear = std::min(clear, App::GetGameContext()->GetTerrain()->GetCollisions()->nearestTri(m_cam_look_at, end + aside * (float)i));
                const Vector3 above = aside.crossProduct(arm).normalisedCopy() * 0.22f; for (int i = -1; i < 2; i += 2) clear = std::min(clear, App::GetGameContext()->GetTerrain()->GetCollisions()->nearestTri(m_cam_look_at, end + above * (float)i)); // ceilings and table tops
                clear = std::min(clear, roomClear(m_cam_look_at, end));
            }
            if (m_current_behavior == CAMERA_BEHAVIOR_VEHICLE)
            {
                // Lamp posts and sign posts fly by between the truck and the view: only what stays in the way pulls it closer, and gently
                const float want = clear < 1.f ? std::max(0.4f, clear * (len + 0.6f) - 0.6f) / len : 1.f;
                m_truck_view_blocked = want < 0.98f ? m_truck_view_blocked + m_cct_dt : 0.f;
                const float go = want < m_truck_view_clear ? (m_truck_view_blocked > 0.22f ? 9.f : 0.f) : 2.5f;
                m_truck_view_clear += (want - m_truck_view_clear) * (1.f - std::exp(-go * m_cct_dt));
                m_cam_arm_position = m_cam_look_at + arm * m_truck_view_clear;
                this->GetCameraNode()->setPosition(m_cam_arm_position); this->GetCameraNode()->setDirection(-arm, Ogre::Node::TS_WORLD);
                return; // m_cam_arm keeps its full length
            }
            if (clear < 1.f)
            {
                m_cam_clear = std::max(0.4f, clear * (len + 0.6f) - 0.6f) / len;
                m_cam_arm = arm * m_cam_clear;
            }
        }
    }

    if (m_current_behavior == CAMERA_BEHAVIOR_CHARACTER && m_cam_limit_movement && m_cam_clear < 0.999f && App::GetGameContext()->GetTerrain()->GetCollisions()) // Rig It: along a wall there is always a corner of the picture that would reach into it
    {
        const Vector3 at = m_cam_look_at + m_cam_arm, off = App::GetGameContext()->GetTerrain()->GetCollisions()->keepOff(at, 0.24f, true); if (off.squaredDistance(m_cam_look_at) > 0.04f) m_cam_arm = off - m_cam_look_at;
    }
    m_cam_arm_position = m_cam_look_at + m_cam_arm;
    this->GetCameraNode()->setPosition(m_cam_arm_position);
    if (m_cam_arm.squaredLength() > 1e-8f)
        this->GetCameraNode()->setDirection(-m_cam_arm, Ogre::Node::TS_WORLD);
}

bool CameraManager::CameraBehaviorOrbitMouseMoved()
{
    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

    if (ms.buttonDown(OIS::MB_Right))
    {
        App::GetGuiManager()->SetMouseCursorVisibility(GUIManager::MouseCursorVisibility::HIDDEN);
        float scale = RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU) ? 0.002f : 0.02f;
        if (App::io_invert_orbitcam->getBool() && this->GetCurrentBehavior() != CameraManager::CAMERA_BEHAVIOR_VEHICLE_CINECAM)
        {
            m_cam_rot_x += Degree(ms.X.rel * -0.13f);
            m_cam_rot_y += Degree(-ms.Y.rel * -0.13f);
        }
        else
        {
            m_cam_rot_x += Degree(ms.X.rel * 0.13f);
            m_cam_rot_y += Degree(-ms.Y.rel * 0.13f);
        }
        if (m_current_behavior != CAMERA_BEHAVIOR_VEHICLE_CINECAM) m_cam_dist += -ms.Z.rel * scale; // Rig It: in the cab the wheel is for the radio
        return true;
    }

    return false;
}

void CameraManager::CameraBehaviorOrbitReset()
{
    m_cam_rot_x = 0.0f;
    m_cam_rot_y = 0.3f;
    m_cam_look_at_last = Vector3::ZERO;
    App::GetCameraManager()->GetCamera()->setFOVy(Degree(App::gfx_fov_external->getInt()));
}

void CameraManager::UpdateCameraBehaviorFree()
{
    Degree mRotX(0.0f);
    Degree mRotY(0.0f);
    Degree cct_rot_scale(m_cct_rot_scale * 5.0f * m_cct_dt);
    Vector3 mTrans(Vector3::ZERO);
    Real cct_trans_scale(m_cct_trans_scale * 5.0f * m_cct_dt);

    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LSHIFT) || RoR::App::GetInputEngine()->isKeyDown(OIS::KC_RSHIFT))
    {
        cct_rot_scale *= 3.0f;
        cct_trans_scale *= 5.0f;
    }
    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LCONTROL))
    {
        cct_rot_scale *= 6.0f;
        cct_trans_scale *= 10.0f;
    }
    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU))
    {
        cct_rot_scale *= 0.2f;
        cct_trans_scale *= 0.2f;
    }

    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_SIDESTEP_LEFT))
    {
        mTrans.x -= cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_SIDESTEP_RIGHT))
    {
        mTrans.x += cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_FORWARD))
    {
        mTrans.z -= cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_BACKWARDS))
    {
        mTrans.z += cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_UP))
    {
        mTrans.y += cct_trans_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CAMERA_DOWN))
    {
        mTrans.y -= cct_trans_scale;
    }

    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_RIGHT))
    {
        mRotX -= cct_rot_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_LEFT))
    {
        mRotX += cct_rot_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_ROT_UP))
    {
        mRotY += cct_rot_scale;
    }
    if (RoR::App::GetInputEngine()->getEventBoolValue(EV_CHARACTER_ROT_DOWN))
    {
        mRotY -= cct_rot_scale;
    }

    App::GetCameraManager()->GetCameraNode()->yaw(mRotX, Ogre::Node::TS_WORLD);
    App::GetCameraManager()->GetCameraNode()->pitch(mRotY);

    Vector3 camPosition = this->GetCameraNode()->getPosition() + this->GetCameraNode()->getOrientation() * mTrans.normalisedCopy() * cct_trans_scale;

    this->GetCameraNode()->setPosition(camPosition);
}

void CameraManager::UpdateCameraBehaviorFixed()
{
	if (App::gfx_fixed_cam_tracking->getBool())
    {
        Vector3 look_at = m_cct_player_actor ? m_cct_player_actor->getPosition() : App::GetGameContext()->GetPlayerCharacter()->getPosition();
        App::GetCameraManager()->GetCameraNode()->lookAt(look_at, Ogre::Node::TS_WORLD);
    }
}

void CameraManager::UpdateCameraBehaviorVehicle()
{
	Vector3 dir = m_cct_player_actor->getDirection();

	m_cam_target_direction = -atan2(dir.dotProduct(Vector3::UNIT_X), dir.dotProduct(-Vector3::UNIT_Z));
	m_cam_target_pitch     = 0.0f;

	if ( RoR::App::gfx_extcam_mode->getEnum<GfxExtCamMode>() == RoR::GfxExtCamMode::PITCHING)
	{
		m_cam_target_pitch = -asin(dir.dotProduct(Vector3::UNIT_Y));
	}

	m_cam_ratio = 1.0f / (m_cct_dt * 4.0f);

	m_cam_dist_min = std::min(m_cct_player_actor->getMinimalCameraRadius() * 2.0f, 33.0f);

	// Rig It: hung on the middle of the truck the view shook with the engine, every bump and every pebble. This follows a steady drive exactly and irons out what is shorter than a blink
	const Vector3 at = m_cct_player_actor->getPosition(); const double dt = App::GetGameContext()->GetActorManager()->GetTimeOfLastFrame() /* not the clock: with uneven frames the truck slid back and forth in the picture */, keep = std::exp(-dt / 0.14);
	if (m_truck_view_of != m_cct_player_actor->ar_instance_id || Vector3((float)m_truck_view[0], (float)m_truck_view[1], (float)m_truck_view[2]).squaredDistance(at) > 9.f)
	{
		m_truck_view_of = m_cct_player_actor->ar_instance_id;
		for (int i = 0; i < 3; i++) { m_truck_view[i] = at[i]; m_truck_view_speed[i] = m_cct_player_actor->getVelocity()[i]; }
	}
	else if (dt > 0.0) for (int i = 0; i < 3; i++)
	{
		const double guess = m_truck_view[i] + m_truck_view_speed[i] * dt, off = at[i] - guess;
		m_truck_view[i] = guess + (1.0 - keep * keep) * off; m_truck_view_speed[i] += (1.0 - keep) * (1.0 - keep) * off / dt;
	}
	m_cam_look_at = Vector3((float)m_truck_view[0], (float)m_truck_view[1], (float)m_truck_view[2]);

	CameraManager::CameraBehaviorOrbitUpdate();
}

void CameraManager::CameraBehaviorVehicleReset()
{
	CameraManager::CameraBehaviorOrbitReset();
	m_cam_rot_y = 0.35f;
	m_cam_dist_min = std::min(m_cct_player_actor->getMinimalCameraRadius() * 2.0f, 33.0f);
	m_cam_dist = m_cam_dist_min * 1.5f + 2.0f;
}

bool CameraManager::CameraBehaviorVehicleMousePressed()
{
    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

	if ( ms.buttonDown(OIS::MB_Middle) && RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LSHIFT) )
	{
		if ( m_cct_player_actor && m_cct_player_actor->ar_custom_camera_node != NODENUM_INVALID)
		{
			// Calculate new camera distance
			Vector3 lookAt = m_cct_player_actor->ar_nodes[m_cct_player_actor->ar_custom_camera_node].AbsPosition;
			m_cam_dist = 2.0f * this->GetCameraNode()->getPosition().distance(lookAt);

			// Calculate new camera pitch
			Vector3 camDir = (this->GetCameraNode()->getPosition() - lookAt).normalisedCopy();
			m_cam_rot_y = asin(camDir.y);

			// Calculate new camera yaw
			Vector3 dir = -m_cct_player_actor->getDirection();
			Quaternion rotX = dir.getRotationTo(camDir, Vector3::UNIT_Y);
			m_cam_rot_x = rotX.getYaw();

			// Corner case handling
			Radian angle = dir.angleBetween(camDir);
			if ( angle > Radian(Math::HALF_PI) )
			{
				if ( std::abs(Radian(m_cam_rot_x).valueRadians()) < Math::HALF_PI )
				{
					if ( m_cam_rot_x < Radian(0.0f) )
						m_cam_rot_x -= Radian(Math::HALF_PI);
					else
						m_cam_rot_x += Radian(Math::HALF_PI);
				}
			}
		}
	}

	return false;
}

void CameraManager::CameraBehaviorVehicleSplineUpdate()
{
    if (m_cct_player_actor->ar_num_camera_rails <= 0)
    {
        this->switchToNextBehavior();
        return;
    }

    Vector3 dir = m_cct_player_actor->getDirection();

    m_cam_target_pitch = 0.0f;

    if (App::gfx_extcam_mode->getEnum<GfxExtCamMode>() == GfxExtCamMode::PITCHING)
    {
        m_cam_target_pitch = -asin(dir.dotProduct(Vector3::UNIT_Y));
    }

    if (m_cct_player_actor->ar_linked_actors.size() != m_splinecam_num_linked_beams)
    {
        this->CameraBehaviorVehicleSplineCreateSpline();
    }
    this->CameraBehaviorVehicleSplineUpdateSpline();
    this->CameraBehaviorVehicleSplineUpdateSplineDisplay();

    m_cam_look_at = m_splinecam_spline->interpolate(m_splinecam_spline_pos);

    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LSHIFT) && RoR::App::GetInputEngine()->isKeyDownValueBounce(OIS::KC_SPACE))
    {
        m_splinecam_auto_tracking = !m_splinecam_auto_tracking;
        if (m_splinecam_auto_tracking)
        {
            RoR::App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("Auto tracking enabled"), "camera_go.png");
        }
        else
        {
            RoR::App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, _L("Auto tracking disabled"), "camera_go.png");
        }
    }

    if (m_splinecam_auto_tracking)
    {
        Vector3 centerDir = m_cct_player_actor->getPosition() - m_cam_look_at;
        if (centerDir.length() > 1.0f)
        {
            centerDir.normalise();
            Radian oldTargetDirection = m_cam_target_direction;
            m_cam_target_direction = -atan2(centerDir.dotProduct(Vector3::UNIT_X), centerDir.dotProduct(-Vector3::UNIT_Z));
            if (m_cam_target_direction.valueRadians() * oldTargetDirection.valueRadians() < 0.0f && centerDir.length() < m_cam_dist_min)
            {
                m_cam_rot_x = -m_cam_rot_x;
            }
        }
    }

    CameraManager::CameraBehaviorOrbitUpdate();
}

bool CameraManager::CameraBehaviorVehicleSplineMouseMoved(  )
{
    // IMPORTANT: get mouse button state from InputEngine, not from OIS directly
    //  - that state may be dirty, see commentary in `InputEngine::getMouseState()`
    const OIS::MouseState ms = App::GetInputEngine()->getMouseState();

    m_cam_ratio = 1.0f / (m_cct_dt * 4.0f);

    if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LCONTROL) && ms.buttonDown(OIS::MB_Right))
    {
        Real splinePosDiff = ms.X.rel * std::max(0.00005f, m_splinecam_spline_len * 0.0000001f);

        if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LSHIFT) || RoR::App::GetInputEngine()->isKeyDown(OIS::KC_RSHIFT))
        {
            splinePosDiff *= 3.0f;
        }

        if (RoR::App::GetInputEngine()->isKeyDown(OIS::KC_LMENU))
        {
            splinePosDiff *= 0.1f;
        }

        m_splinecam_spline_pos += splinePosDiff;

        if (ms.X.rel > 0 && m_splinecam_spline_pos > 0.99f)
        {
            if (m_splinecam_spline_closed)
            {
                m_splinecam_spline_pos -= 1.0f;
            }
            else
            {
                // u - turn
            }
        }
        else if (ms.X.rel < 0 && m_splinecam_spline_pos < 0.01f)
        {
            if (m_splinecam_spline_closed)
            {
                m_splinecam_spline_pos += 1.0f;
            }
            else
            {
                // u - turn
            }
        }

        m_splinecam_spline_pos = std::max(0.0f, m_splinecam_spline_pos);
        m_splinecam_spline_pos = std::min(m_splinecam_spline_pos, 1.0f);

        return true;
    }
    else
    {
        return CameraManager::CameraBehaviorOrbitMouseMoved();
    }
}

void CameraManager::CameraBehaviorVehicleSplineReset()
{
    CameraManager::CameraBehaviorOrbitReset();

    m_cam_dist = std::min(m_cct_player_actor->getMinimalCameraRadius() * 2.0f, 33.0f);

    m_splinecam_spline_pos = 0.5f;
}

void CameraManager::CameraBehaviorVehicleSplineCreateSpline()
{
    m_splinecam_spline_closed = false;
    m_splinecam_spline_len = 1.0f;

    m_splinecam_spline->clear();
    m_splinecam_spline_nodes.clear();

    for (int i = 0; i < m_cct_player_actor->ar_num_camera_rails; i++)
    {
        m_splinecam_spline_nodes.push_back(&m_cct_player_actor->ar_nodes[m_cct_player_actor->ar_camera_rail[i]]);
    }

    auto linkedBeams = m_cct_player_actor->ar_linked_actors;

    m_splinecam_num_linked_beams = static_cast<int>(linkedBeams.size());

    if (m_splinecam_num_linked_beams > 0)
    {
        for (ActorPtr& actor : linkedBeams)
        {
            if (actor->ar_num_camera_rails <= 0)
                continue;

            Vector3 curSplineFront = m_splinecam_spline_nodes.front()->AbsPosition;
            Vector3 curSplineBack = m_splinecam_spline_nodes.back()->AbsPosition;

            Vector3 linkedSplineFront = actor->ar_nodes[actor->ar_camera_rail[0]].AbsPosition;
            Vector3 linkedSplineBack = actor->ar_nodes[actor->ar_camera_rail[actor->ar_num_camera_rails - 1]].AbsPosition;

            if (curSplineBack.distance(linkedSplineFront) < 5.0f)
            {
                for (int i = 1; i < actor->ar_num_camera_rails; i++)
                {
                    m_splinecam_spline_nodes.push_back(&actor->ar_nodes[actor->ar_camera_rail[i]]);
                }
            }
            else if (curSplineFront.distance(linkedSplineFront) < 5.0f)
            {
                for (int i = 1; i < actor->ar_num_camera_rails; i++)
                {
                    m_splinecam_spline_nodes.push_front(&actor->ar_nodes[actor->ar_camera_rail[i]]);
                }
            }
            else if (curSplineBack.distance(linkedSplineBack) < 5.0f)
            {
                for (int i = actor->ar_num_camera_rails - 2; i >= 0; i--)
                {
                    m_splinecam_spline_nodes.push_back(&actor->ar_nodes[actor->ar_camera_rail[i]]);
                }
            }
            else if (curSplineFront.distance(linkedSplineBack) < 5.0f)
            {
                for (int i = actor->ar_num_camera_rails - 2; i >= 0; i--)
                {
                    m_splinecam_spline_nodes.push_front(&actor->ar_nodes[actor->ar_camera_rail[i]]);
                }
            }
        }
    }

    for (unsigned int i = 0; i < m_splinecam_spline_nodes.size(); i++)
    {
        m_splinecam_spline->addPoint(m_splinecam_spline_nodes[i]->AbsPosition);
    }

    Vector3 firstPoint = m_splinecam_spline->getPoint(0);
    Vector3 lastPoint = m_splinecam_spline->getPoint(m_splinecam_spline->getNumPoints() - 1);

    if (firstPoint.distance(lastPoint) < 1.0f)
    {
        m_splinecam_spline_closed = true;
    }

    for (int i = 1; i < m_splinecam_spline->getNumPoints(); i++)
    {
        m_splinecam_spline_len += m_splinecam_spline->getPoint(i - 1).distance(m_splinecam_spline->getPoint(i));
    }

    m_splinecam_spline_len /= 2.0f;

    if (!m_splinecam_mo && RoR::App::diag_camera->getBool())
    {
        m_splinecam_mo = App::GetGfxScene()->GetSceneManager()->createManualObject();
        SceneNode* splineNode = App::GetGfxScene()->GetSceneManager()->getRootSceneNode()->createChildSceneNode();

        m_splinecam_mo->begin("tracks/transred", Ogre::RenderOperation::OT_LINE_STRIP);
        for (int i = 0; i < SPLINECAM_DRAW_RESOLUTION; i++)
        {
            m_splinecam_mo->position(0, 0, 0);
        }
        m_splinecam_mo->end();

        splineNode->attachObject(m_splinecam_mo);
    }
}

void CameraManager::CameraBehaviorVehicleSplineUpdateSpline()
{
    for (int i = 0; i < m_splinecam_spline->getNumPoints(); i++)
    {
        m_splinecam_spline->updatePoint(i, m_splinecam_spline_nodes[i]->AbsPosition);
    }
}

void CameraManager::CameraBehaviorVehicleSplineUpdateSplineDisplay()
{
    if (!m_splinecam_mo)
        return;

    m_splinecam_mo->beginUpdate(0);
    for (int i = 0; i < SPLINECAM_DRAW_RESOLUTION; i++)
    {
        Real parametricDist = i / (float)SPLINECAM_DRAW_RESOLUTION;
        Vector3 position = m_splinecam_spline->interpolate(parametricDist);
        m_splinecam_mo->position(position);
    }
    m_splinecam_mo->end();
}
