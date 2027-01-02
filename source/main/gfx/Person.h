/*
    This source file is part of Rig It, based on Rigs of Rods.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file   Rig It: a person. Body, hair and clothes are separate meshes on one skeleton (made by rigit/tools/person),
///         and there are no recorded animations: every frame the limbs are placed where they have to be. Feet stay put
///         on the ground, hands really are on the steering wheel, on the wrench, on the crate.

#pragma once

#include <Ogre.h>
#include <string>
#include <vector>

namespace RoR {

class Person
{
public:
    enum Side { L = 0, R = 1 };
    enum Grip { GRIP_REACH = 0, GRIP_CARRY = 1, GRIP_WRENCH = 2, GRIP_SPRAY = 3, GRIP_SCRUB = 4, GRIP_TORCH = 5, GRIP_POUR = 6,
                GRIP_AIM = 7, GRIP_LONG = 8, GRIP_HANDSUP = 9, GRIP_CUFFED = 10, GRIP_SWING = 11, GRIP_COWER = 12, GRIP_WAVE = 13, GRIP_ROD = 14, //!< Aiming: the goal is what is aimed at; hands up, cuffed and cowering need none
                GRIP_PHONE = 15, GRIP_CALL = 16, GRIP_TALK = 17, GRIP_FOLD = 18, GRIP_HIPS = 19, GRIP_POCKET = 20, GRIP_SIT = 21, GRIP_STOOL = 22 }; //!< For Pose(): what people do with their hands while they stand or sit around. Goes over the wire in co-op, below 39

    /// What there is to know about the moment
    struct Moment
    {
        float floor = .41f;                         // seated: how far the floor is below the hips
        Ogre::Vector3 pos = Ogre::Vector3::ZERO; Ogre::Quaternion rot = Ogre::Quaternion::IDENTITY; //!< The feet; or, when seated, the hips
        bool  seated = false, inside_view = false, lying = false;
        float crouch = 0.f;
        float air = 0.f, look = 0.f;                        //!< Seconds off the ground; how far up the eyes point (radians)
        bool  eyes = false; Ogre::Vector3 eyes_at = Ogre::Vector3::ZERO; //!< Looks at something (world), as far as the neck goes
        float against = 0.f, chair = 0.f;                   //!< 0..1 leans back against a wall; how high the hips of somebody seated are above the floor, 0 = the seat of a truck
        bool  wheel = false; Ogre::Vector3 wheel_pos, wheel_face, wheel_up; float wheel_radius = 0.2f, wheel_turn = 0.f, gas = 0.f, brake = 0.f;
        bool  bars = false; Ogre::Vector3 bar_at[2], bar_out[2], foot_at[2]; float tuck = 0.f;   //!< on a bike: the grips and which way they point outward, where the ankles are, and how far he bends forward
        float aside = 0.f;                                  //!< 1 = the right hand leaves the wheel and lies on the leg: you look at the middle of the dash, and the arm would be in front of it
    };

    explicit Person(std::string const& name);
    ~Person();

    /// "body_m,d6a080;hair_short,3e2a1e;top_tee,3c3e42,000000;..." : pieces with their colours, the body first
    void SetLook(std::string const& look);
    std::string const& GetLook() const { return m_look; }
    void SetGlow(float glow);                               //!< Lamps nearby: how much of its own colour it shows in the dark
    void SetTool(std::string const& mesh);                  //!< In the right hand; empty = nothing
    /// Hands want to be somewhere (world); holds for a moment, so keep asking. Work grips move by themselves.
    void Reach(int grip, Ogre::Vector3 const& left, Ogre::Vector3 const& right, bool use_left, bool use_right);
    void Pose(int grip);                                    //!< Hands up, cuffed, cowering: keep asking, like Reach()
    void Touch(Ogre::Vector3 const& target, float seconds); //!< Once: bend to something, touch it, and back
    void Update(Moment const& now, float dt);
    void SetVisible(bool visible);
    void Hide(bool hidden) { m_hidden = hidden; }   //!< Not in the picture he is taking himself
    void SetFar(float distance);                            //!< From how far you look at them: no shadows and no buttons across the street
    bool IsIndoors() const { return m_indoors; }
    void SetIndoors(bool in);                               //!< In a room of gameplay/Interiors: drawn along with it, so a window shows them
    bool IsVisible() const { return m_visible; }
    bool m_hidden = false;
    Ogre::SceneNode* GetNode() { return m_node; }

private:
    typedef Ogre::Vector3 V3; typedef Ogre::Quaternion Q4;
    struct Piece { Ogre::Entity* entity; };
    struct Paint { Ogre::MaterialPtr material; Ogre::ColourValue colour; };
    struct Goal  { V3 at = V3::ZERO; V3 dir = V3::UNIT_X; V3 thumb = V3::UNIT_Y; float curl = 0.3f; };

    int   B(const char* name) const;
    void  Clear();
    void  Limb(V3 const& a, V3 const& target, float l1, float l2, V3 const& pole, V3& mid, V3& end) const;
    static Q4 Turn(V3 const& d0, V3 const& p0, V3 const& d1, V3 const& p1);
    void  Place(int bone, V3 const& pos, Q4 const& rot);

    std::string                m_name, m_look, m_tool_name;
    Ogre::SceneNode*           m_node = nullptr;
    int m_far = 0; std::vector<Ogre::Entity*> m_pieces, m_back; bool m_indoors = false;
    std::vector<Paint>         m_paint;
    Ogre::Entity*              m_tool = nullptr;
    Ogre::SkeletonInstance*    m_skel = nullptr;
    std::vector<V3>            m_bind;                      //!< Joints of the standing figure
    std::vector<int>           m_parent;
    std::vector<V3>            m_pos;                       //!< This frame's joints and directions, in the person's own space
    std::vector<Q4>            m_rot, m_from; V3 m_from_hip = V3::ZERO, m_hip = V3::ZERO; float m_fade = 0.f, m_fade_len = 0.3f;
    bool                       m_visible = true, m_fresh = true, m_seated = false;
    int                        m_count = 0;
    float                      m_glow = -1.f, m_kick = 0.f;
public:
    void Kick(float k) { m_kick = k; }                      //!< The recoil of a shot
private:

    V3    m_was = V3::ZERO, m_vel = V3::ZERO; float m_yaw = 0.f, m_spin = 0.f;
    float m_phase = 0.f, m_time = 0.f, m_air = 0.f, m_dip = 0.f, m_dip_v = 0.f, m_was_air = 0.f, m_crouch = 0.f, m_kneel = 0.f, m_lean = 0.f, m_look_up = 0.f, m_work = 0.f, m_step = 0.f;
    int   m_grip = 0; V3 m_goal[2]; float m_goal_time[2] = {0.f, 0.f}, m_goal_w[2] = {0.f, 0.f}; bool m_goal_used[2] = {false, false};
    V3    m_touch = V3::ZERO; float m_touch_t = 0.f, m_touch_len = 0.f;
    float m_eyes = 0.f, m_eyes_yaw = 0.f, m_eyes_up = 0.f, m_against = 0.f; bool m_foot_up = false; //!< See Moment::eyes, against
    float m_aside = 0.f;
    float m_hand_at[2] = {0.f, 0.f};                        //!< Where on the steering wheel each hand has hold
};

} // namespace RoR
