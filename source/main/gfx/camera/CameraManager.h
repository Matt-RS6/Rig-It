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

#pragma once

#include "Application.h"

#include <OIS.h>
#include <Ogre.h>

namespace RoR {

/// @addtogroup Gfx
/// @{

/// @addtogroup Camera
/// @{

class CameraManager
{
public:

    CameraManager();
    ~CameraManager();

    enum CameraBehaviors
    {
        CAMERA_BEHAVIOR_CHARACTER=0,
        CAMERA_BEHAVIOR_STATIC,
        CAMERA_BEHAVIOR_VEHICLE,
        CAMERA_BEHAVIOR_VEHICLE_SPLINE,
        CAMERA_BEHAVIOR_VEHICLE_CINECAM,
        CAMERA_BEHAVIOR_END,
        CAMERA_BEHAVIOR_FREE,
        CAMERA_BEHAVIOR_FIXED,
        CAMERA_BEHAVIOR_ISOMETRIC,
        CAMERA_BEHAVIOR_INVALID = -1,
    };

    void UpdateInputEvents(float dt);
    void RideAlong(Ogre::Vector3 const& moved, Ogre::Vector3 const& eye, Ogre::Quaternion const& seat, float turned);     //!< Rig It: in the passenger seat, after the vehicles have been drawn. turned: since RideTurn()
    void RideTurn(float by)                       { m_view_turn += by; }  //!< Rig It: the vehicle took the passenger round with it. That isn't a movement of his own, which gets eased

    bool hasActiveBehavior();

    CameraBehaviors   GetCurrentBehavior() const  { return m_current_behavior; }
    void              SetCloseUp(float k)         { m_closeup_want = k; } //!< Rig It: on foot, 0 = the usual distance, 1 = over the shoulder, for working on something
    Ogre::SceneNode*  GetCameraNode()             { return m_camera_node; }
    Ogre::Camera*     GetCamera()                 { return m_camera; }

    void NotifyContextChange();
    void NotifyVehicleChanged(ActorPtr new_vehicle);

    void CameraBehaviorOrbitReset();
    bool CameraBehaviorOrbitMouseMoved();
    void CameraBehaviorOrbitUpdate();

    bool handleMouseMoved();
    bool handleMousePressed();

    void ResetAllBehaviors();
    void ReCreateCameraNode(); //!< Needed since we call `Ogre::SceneManager::ClearScene()` after end of sim. session

    void switchToNextBehavior();
    bool EvaluateSwitchBehavior();

protected:

    void switchBehavior(CameraBehaviors new_behavior);
    void SwitchBehaviorOnVehicleChange(CameraBehaviors new_behavior, ActorPtr new_vehicle);
    void ToggleCameraBehavior(CameraBehaviors new_behavior); //!< Only accepts FREE and FREEFIX modes
    void ActivateNewBehavior(CameraBehaviors new_behavior, bool reset);
    void UpdateCurrentBehavior();
    void ResetCurrentBehavior();
    void DeactivateCurrentBehavior();
    void UpdateCameraBehaviorStatic();
    bool CameraBehaviorStaticMouseMoved();
    void UpdateCameraBehaviorFree();
    void UpdateCameraBehaviorFixed();
    void UpdateCameraBehaviorVehicle();
    void CameraBehaviorVehicleReset();
    bool CameraBehaviorVehicleMousePressed();
    void CameraBehaviorVehicleSplineUpdate();
    bool CameraBehaviorVehicleSplineMouseMoved();
    void CameraBehaviorVehicleSplineReset();
    void CameraBehaviorVehicleSplineCreateSpline();
    void CameraBehaviorVehicleSplineUpdateSpline();
    void CameraBehaviorVehicleSplineUpdateSplineDisplay();
    void CreateCameraNode();

    Ogre::Camera*        m_camera;
    Ogre::SceneNode*     m_camera_node;

    CameraBehaviors      m_current_behavior;
    CameraBehaviors      m_cam_before_toggled;  //!< Toggled modes (FREE, FREEFIX) remember original state.
    CameraBehaviors      m_prev_toggled_cam;    //!< Switching toggled modes (FREE, FREEFIX) keeps 1-slot history.
    // Old `CameraContext`
    ActorPtr             m_cct_player_actor; // TODO: duplicates `GameContext::m_player_actor`
    Ogre::Degree         m_cct_rot_scale;
    Ogre::Real           m_cct_dt;
    Ogre::Real           m_cct_trans_scale;
    float                m_cct_sim_speed; // TODO: duplicates `ActorManager::m_simulation_speed`
    // Old `CameraBehaviorOrbit` attributes
    Ogre::Radian         m_cam_rot_x;
    Ogre::Radian         m_cam_rot_y;
    Ogre::Radian         m_cam_target_direction;
    Ogre::Radian         m_cam_target_pitch;
    float                m_cam_dist;
    float                m_cam_dist_min;
    float                m_cam_dist_max;
    float                m_cam_ratio;
    Ogre::Vector3        m_cam_look_at;
    bool                 m_cam_limit_movement;
    Ogre::Vector3        m_cam_look_at_last;
    // Static cam attributes
    bool                 m_staticcam_force_update;
    float                m_staticcam_fov_exponent;
    Ogre::Radian         m_staticcam_previous_fov;
    Ogre::Vector3        m_staticcam_look_at = Ogre::Vector3::ZERO;
    Ogre::Vector3        m_staticcam_position = Ogre::Vector3::ZERO; // Rig It: it was never set, and a garbage value could end the game
    Ogre::Timer          m_staticcam_update_timer;
    // Character cam attributes
    bool                 m_charactercam_is_3rdperson; bool m_back_to_3rd = false; //!< Rig It: on the creeper there is only the view from your own eyes
    // Rig It: a steady view. Far from the middle of the map a position only counts in steps of 2 mm, so angles are never worked out from two positions
    Ogre::Vector3        m_cam_arm = Ogre::Vector3::ZERO;          //!< Camera as seen from the point it looks at
    Ogre::Vector3        m_cam_arm_position = Ogre::Vector3::ZERO; //!< Where that put the camera; anywhere else: someone else moved it
    float                m_view_turn = 0.f, m_view_tilt = 0.f;     //!< Player's view, eased a few hundredths of a second
    Ogre::Vector3        m_view_from = Ogre::Vector3::ZERO, m_view_trail = Ogre::Vector3::ZERO;
    bool                 m_view_fresh = true;                      //!< Start at the target, don't swing over to it
    Ogre::Quaternion     m_seat_view = Ogre::Quaternion::IDENTITY;
    Ogre::Vector3        m_seat_eye = Ogre::Vector3::ZERO;         //!< Eye in the frame of the truck
    int                  m_seat_actor = -1;
    Ogre::Vector3        m_head_vel = Ogre::Vector3::ZERO, m_head_push = Ogre::Vector3::ZERO, m_head_at = Ogre::Vector3::ZERO, m_head_speed = Ogre::Vector3::ZERO; float m_head_shake = 0.f, m_head_clock = 0.f; //!< Rig It: the driver's head on his neck: right, up, forward
    float                m_cam_clear = 1.f, m_squeeze = 0.f; bool m_squeezed = false; //!< Rig It: how much of the way back to the camera is free, and how far the view has gone into the player's eyes
    double                   m_truck_view[3] = {0., 0., 0.}, m_truck_view_speed[3] = {0., 0., 0.}; // Rig It: the point the outside view of a truck hangs on, steadied
    int                      m_truck_view_of = -1;
    float                    m_truck_view_clear = 1.f, m_truck_view_blocked = 0.f;
    float                m_closeup = 0.f, m_closeup_want = 0.f; //!< Rig It: 1 = right behind the player's shoulder and free to look straight up
    // Spline cam attributes
    Ogre::ManualObject*  m_splinecam_mo;
    Ogre::SimpleSpline*  m_splinecam_spline;
    Ogre::Real           m_splinecam_spline_len;
    Ogre::Real           m_splinecam_spline_pos;
    bool                 m_splinecam_spline_closed;
    bool                 m_splinecam_auto_tracking;
    std::deque<node_t*>  m_splinecam_spline_nodes;
    unsigned int         m_splinecam_num_linked_beams;
};

/// @} // addtogroup Camera
/// @} // addtogroup Gfx

} // namespace RoR
