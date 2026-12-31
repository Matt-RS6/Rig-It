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

#pragma once

#include "Person.h"
#include <memory>

#include "ForwardDeclarations.h"
#include "SurveyMapEntity.h"

#include <OgreMeshManager.h>
#include <OgreTimer.h>
#include <string>
#include <vector>

namespace RoR {

/// @addtogroup Gameplay
/// @{

/// @addtogroup Character
/// @{

class Character
{
public:

    Character(int source = -1, unsigned int streamid = 0, std::string playerName = "", int color_number = 0, bool is_remote = true);
    ~Character();
       
    int            getSourceID() const                  { return m_source_id; }
    bool           isRemote() const                     { return m_is_remote; }
    int            GetColorNum() const                  { return m_color_number; }
    bool           GetIsRemote() const                  { return m_is_remote; }
    std::string const& GetNetUsername()             { return m_net_username; }
    std::string const &    GetAnimName() const          { return m_anim_name; }
    float          GetAnimTime() const                  { return m_anim_time; }
    Ogre::Radian   getRotation() const                  { return m_character_rotation; }
    ActorPtr       GetActorCoupling();
    void           setColour(int color)                 { this->m_color_number = color; }
    Ogre::Vector3  getPosition();
    void           setPosition(Ogre::Vector3 position);
    void           setRotation(Ogre::Radian rotation);
    float          getAirTime() const                   { return m_air_time; } //!< Rig It: 0 = standing
    void           SetPace(float k)                    { m_pace = k; }         //!< Rig It: quicker or slower on his feet
    float          getCrouch() const                    { return m_crouch; }   //!< Rig It: 0 = upright, 1 = all the way down
    int            getJumps() const                     { return m_jumps; }    //!< Rig It: how often it has jumped so far
    void           move(Ogre::Vector3 offset);
    void           lead(float speed) { m_led = 0.2f; m_led_speed = speed; } //!< Rig It: a script moves the person and says how fast the feet go. Call it every frame
    float          m_led = 0.f, m_led_speed = 0.f;
    // Rig It: getting in and out takes a moment and a door
    enum Boarding { BOARD_NONE, BOARD_WALK, BOARD_OPEN, BOARD_IN, BOARD_PULL, BOARD_PUSH, BOARD_OUT, BOARD_SHUT };
    void           startBoarding(ActorPtr actor);           //!< Walk to the door, open it, get in, pull it shut
    void           startLeaving();                          //!< The same backwards
    int            getBoarding() const                  { return m_board; }
    void           setLying(bool on, Ogre::Vector3 const& feet, Ogre::Quaternion const& rot) { m_lying = on; m_lie_pos = feet; m_lie_rot = rot; } //!< Drawn standing on `feet` with this turn, wherever the player really is
    void           setProne(bool on)                   { m_prone_want = on; }   //!< Rig It: on his back on a creeper: eyes a foot off the floor, no jumping, and vehicles overhead don't lift him
    void           setSitting(bool on, Ogre::Vector3 const& hips, float facing) { m_sit = on; m_sit_pos = hips; m_sit_facing = facing; }        //!< On a chair until told otherwise. facing: radians, like getRotation()
    bool           isSitting() const                   { return m_sit; }
    float          getProne() const                    { return m_prone; }      //!< 0 = on his feet, 1 = lying
    bool           m_prone_want = false; float m_prone = 0.f;
    bool           m_sit = false; Ogre::Vector3 m_sit_pos = Ogre::Vector3::ZERO; float m_sit_facing = 0.f;
    bool           m_lying = false; Ogre::Vector3 m_lie_pos = Ogre::Vector3::ZERO; Ogre::Quaternion m_lie_rot = Ogre::Quaternion::IDENTITY;
    // Rig It: vehicles and people on foot, see CharacterBump.cpp
    float          takeHit()                           { const float h = m_hit; m_hit = 0.f; return h; }       //!< How fast the vehicle came that struck him since this was asked last, m/s. 0 = none did
    bool           isDown() const                      { return m_down > 0.f; } //!< Thrown off his feet, and not up again yet
    bool           isCarried() const                   { return m_on >= 0; }    //!< Stands on a vehicle, and goes where it goes
    std::string const& getLook() const                  { return m_look; }
    void           setLook(std::string const& look)     { m_look = look; }
    void           update(float dt);
    void           updateCharacterRotation();
    void           receiveStreamData(unsigned int& type, int& source, unsigned int& streamid, char* buffer);
    void           SetActorCoupling(bool enabled, ActorPtr actor);
    GfxCharacter*  SetupGfx();
    GfxCharacter*  getGfx()                             { return m_gfx_character; }

private:

    void           updateBoarding(float dt);
    void           meetVehicles(Ogre::Vector3& position, Ogre::Vector3 from, float dt);
    void           noteVehicles(Ogre::Vector3 const& position);
    void           forgetVehicles();
    void           knockOver(Ogre::Vector3 const& way, float speed);
    void           landed();
    void           lieAfterFall(Ogre::Vector3 const& position, float dt);
    bool           doorSpot(ActorPtr const& actor, Ogre::Vector3& spot, Ogre::Vector3& handle, float& facing);
    void           ReportError(const char* detail);
    void           SendStreamData();
    void           SendStreamSetup();
    void           SetAnimState(std::string mode, float time = 0);

    ActorPtr         m_actor_coupling; //!< The vehicle or machine which the character occupies
    Ogre::Radian     m_character_rotation;
    float            m_character_h_speed;
    float            m_character_v_speed;
    Ogre::Vector3    m_character_position;
    Ogre::Vector3    m_prev_position;
    int              m_color_number;
    int              m_stream_id;
    int              m_source_id;
    bool             m_can_jump;
    float            m_air_time = 0.f;
    float            m_crouch = 0.f;
    float            m_pace = 1.f;
    int              m_jumps = 0;
    int              m_board = BOARD_NONE; float m_board_t = 0.f, m_board_len = 0.f; ActorPtr m_board_actor; bool m_board_door = false; Ogre::Vector3 m_board_from = Ogre::Vector3::ZERO; float m_board_yaw = 0.f;
    struct Met { int actor; Ogre::Vector3 at, world, vel; float yaw; };        //!< Where he was when he was last looked at: in the frame of a vehicle near him, and in the world; and how fast that spot of it moves
    std::vector<Met> m_met; int m_on = -1; float m_hit = 0.f, m_hit_rest = 0.f; //!< m_on: the vehicle he stands on
    Ogre::Vector3    m_fling = Ogre::Vector3::ZERO, m_down_head = Ogre::Vector3::UNIT_X; float m_down = 0.f, m_down_t = 0.f; //!< How he flies, which way his head comes down, how long he stays there
    std::string      m_look;
    bool             m_is_remote;
    std::string      m_anim_name;
    float            m_anim_time;
    float            m_net_last_anim_time;
    float            m_driving_anim_length;
    std::string      m_instance_name;
    std::string  m_net_username;
    Ogre::Timer      m_net_timer;
    unsigned long    m_net_last_update_time;
    GfxCharacter*    m_gfx_character;
};

/// @} // addtogroup Character
/// @} // addtogroup Gameplay

struct GfxCharacter
{
    struct SimBuffer //!< Buffered simulation state for async gfx scene update
    {
        Ogre::Vector3      simbuf_character_pos;
        Ogre::Radian       simbuf_character_rot; //!< When on foot
        std::string    simbuf_net_username;
        bool               simbuf_is_remote;
        int                simbuf_color_number;
        ActorPtr             simbuf_actor_coupling;
        std::string        simbuf_anim_name;
        float              simbuf_anim_time; // Intentionally left empty = forces initial update.
    };
    
    ~GfxCharacter();
    
    void            BufferSimulationData();
    void            UpdateCharacterInScene(float dt);

    Ogre::SceneNode*          xc_scenenode;
    std::unique_ptr<Person>   xc_person;
    SimBuffer                 xc_simbuf;
    SimBuffer                 xc_simbuf_prev;
    Character*                xc_character;
    std::string               xc_instance_name; // TODO: Store MaterialPtr-s directly ~only_a_ptr, 05/2018
    SurveyMapEntity           xc_surveymap_entity;
};

} // namespace RoR

