/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: co-op for two. One player hosts his own game, a friend joins it with a code; there is no server in between and no third player.
/// The friend gets the host's save, loads it, and from then on both games keep each other up to date:
/// what a person does, where the truck is (whoever drives it works out how it moves, the other one only shows it), and lines of text for the
/// scripts, which share everything else (rigit_coop.as). Nothing that comes in is trusted to have the right size.

#pragma once

#include "Application.h"
#include "ForwardDeclarations.h"

#include <OgreQuaternion.h>
#include <OgreVector3.h>
#include <deque>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace RoR {

class Person;

class Coop
{
public:
    enum State { OFF = 0, WAITING, JOINING, GUEST, HOST };              //!< WAITING: hosting, nobody there yet. JOINING: on the way in. GUEST and HOST: two of you

    ~Coop();
    bool        StartHost();
    bool        Join(std::string const& code);
    void        Stop(std::string const& why, bool tell = true);
    void        Update(float dt);                                       //!< every frame, in the menus too
    void        UpdateScene(float dt);                                  //!< main thread, vehicles halted
    void        DrawFriend(float dt);                                   //!< with the other people
    bool        RideSeat(Ogre::Vector3& pos, Ogre::Quaternion& rot) const;      //!< riding along: where you sit
    void        ClearScene();                                           //!< the island is going away

    int         GetState() const { return m_state; }
    bool        IsHosting() const { return m_state == WAITING; }
    bool        HasFriend() const { return m_state == HOST && m_welcome; }
    std::string const& GetCode() const { return m_code; }
    std::string const& GetNote() const { return m_note; }               //!< one line for the menu
    std::string TakeSave() { std::string s; s.swap(m_got_save); return s; }     //!< the slot to play, once

    // scripts
    void        SendText(std::string const& text);
    bool        TakeText(std::string& text);
    bool        WantsSave() const { return m_wants_save; }              //!< host: the friend is waiting for the save
    void        SendSave(std::string const& slot);
    void        Share(int key, int actor);                              //!< a vehicle both have
    bool        IsMine() const { return m_mine; }                       //!< this side works out how the shared vehicles move
    void        Claim();                                                //!< from now on this side does
    bool        IsRiding() const { return m_ride; }
    bool        Ride(bool on);                                          //!< beside your friend, or out again
    bool        PartnerDrives(int actor) const;
    void        SetPartnerLook(std::string const& look) { m_look = look; }
    Ogre::Vector3 PartnerAt() const { return m_there; }
    int         PartnerMode() const { return m_known ? m_now.mode : -1; }       //!< 0 on foot, 1 drives the shared vehicle, 2 sits beside the driver, 3 sits somewhere, -1 not here yet
    void        SetSeat(int mode, Ogre::Vector3 const& hips, float facing) { m_seat = mode; m_seat_at = hips; m_seat_facing = facing; }     //!< 2: hips in the frame of the vehicle

private:
#pragma pack(push, 1)
    struct Pose { float x, y, z, facing, crouch, look, air; unsigned char mode; };
#pragma pack(pop)
    struct Shot { double sent = 0.; std::vector<Ogre::Vector3> nodes; };
    struct Shared { int actor = -1; float spin = 0.f; std::deque<Shot> shots; float wait = 0.f; double offset = 1e18; };

    void        Send(int type, std::string const& body, bool may_skip = false);
    void        Handle(int type, std::string const& body);
    bool        Pump();                                                 //!< false = the line is dead
    void        Apply(Shared& s);
    void        ShowTruck(Shared& s, ActorPtr const& a, float dt);
    std::string PackTruck(ActorPtr const& a) const;
    void        ReadTruck(std::string const& body);
    void        OpenRouter();
    void        CloseRouter();

    State       m_state = OFF;
    long long   m_listen = -1, m_line = -1;
    std::string m_in, m_out, m_code, m_note, m_got_save, m_look, m_look_set;
    std::deque<std::string> m_texts;
    unsigned    m_pin = 0; int m_port = 0;
    bool        m_mine = true, m_ride = false, m_wants_save = false, m_welcome = false, m_known = false;
    float       m_quiet = 0.f, m_ping = 0.f, m_pose_wait = 0.f, m_since = 0.f, m_knock = 0.f;
    double      m_time = 0., m_claimed = -9.;
    Pose        m_now = {}, m_before = {}; Ogre::Vector3 m_there = Ogre::Vector3::ZERO, m_speed = Ogre::Vector3::ZERO; float m_face = 0.f;
    int         m_seat = 0; Ogre::Vector3 m_seat_at = Ogre::Vector3::ZERO; float m_seat_facing = 0.f;
    std::unique_ptr<Person> m_person;
    std::map<int, Shared> m_shared;
    std::string m_router_url, m_router_kind, m_my_address; bool m_router_open = false;
    std::shared_ptr<struct RouterJob> m_job;
};

} // namespace RoR
