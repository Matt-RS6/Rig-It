/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: co-op for up to four. One player hosts his own game, up to three friends join it with a code; there is no server in between.
/// A friend gets the host's save, loads it, and from then on both games keep each other up to date, the host passing on what one friend says to the other:
/// what a person does, where the truck is (whoever drives it works out how it moves, the other one only shows it), and lines of text for the
/// scripts, which share everything else (rigit_coop.as). Nothing that comes in is trusted to have the right size.

#pragma once

#include "Application.h"
#include "ForwardDeclarations.h"
#include "Voice.h"

#include <OgreQuaternion.h>
#include <OgreVector3.h>
#include <deque>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace RoR {

class Person;
namespace CoopDoor { struct Job; }

class Coop
{
public:
    enum State { OFF = 0, WAITING, JOINING, GUEST, HOST };              //!< WAITING: hosting, nobody there yet. JOINING: on the way in. GUEST and HOST: together
#pragma pack(push, 1)
    struct Pose { float x, y, z, facing, crouch, look, air; unsigned char mode; uint16_t car; };      //!< mode: 0 on foot, 1 drives, 2 by the door, 4 in the middle, 3 sits somewhere else. car: the vehicle he is in, as in Share()
#pragma pack(pop)
    /// Somebody else in the game
    struct Body
    {
        std::string name, look, look_set, tool; bool known = false; Pose now = {}, before = {}; float since = 0.f, face = 0.f;
        Ogre::Vector3 there = Ogre::Vector3::ZERO, speed = Ogre::Vector3::ZERO; std::unique_ptr<Person> person;
    };

    Coop(); ~Coop();
    bool        StartHost();
    bool        Join(std::string const& code);
    void        Stop(std::string const& why, bool tell = true);
    void        Update(float dt);                                       //!< every frame, in the menus too
    void        UpdateScene(float dt);                                  //!< main thread, vehicles halted
    void        DrawFriend(float dt);                                   //!< with the other people
    void        ClearScene();                                           //!< the island is going away

    int         GetState() const;
    bool        IsFull() const;
    bool        IsHosting() const { return this->GetState() == WAITING; }
    bool        HasFriend() const;
    std::string const& GetCode() const { return m_code; }
    std::vector<std::pair<std::string, std::string>> const& GetCodes() const { return m_codes; }   //!< for whom, the code: more than one if the router stays shut
    std::string const& GetNote() const { return m_note; }               //!< one line for the menu
    std::string const& GetName() { this->LoadSelf(); return m_name; }
    void        SetName(std::string const& name);
    std::string TakeSave() { std::string s; s.swap(m_got_save); return s; }     //!< the slot to play, once

    // scripts. Everyone has a number: 0 is the host, a friend gets a new one each time he joins
    int         GetMe() const { return m_me < 0 ? 0 : m_me; }
    std::string GetSelf() { this->LoadSelf(); return m_self; }          //!< stays the same, for the host's save
    void        SendText(std::string const& text, int to = -1, int from = -1);  //!< to: only him. from: passed on for him, and not back to him
    bool        TakeText(std::string& text);                            //!< the sender's number, a tab, the text
    std::string WantsSave() const;                                      //!< host: whoever is waiting for the save, see GetSelf()
    void        SendSave(std::string const& slot);
    std::string NameOf(int id) const;
    std::vector<int> Others() const;
    Body const* BodyAt(int i) const;                                    //!< i: as in Others()
    void        SetLook(int id, std::string const& look) { m_bodies[id].look = look; }
    void        SetTool(int id, std::string const& mesh) { m_bodies[id].tool = mesh; }        //!< What he has in his hand
    void        Share(int key, int actor);                              //!< a vehicle all of you have
    void Tow(int key, int truck, int ball, int nose, int load);              //!< a trailer hangs on that truck (0: on none), node on node. load: the vehicle that stands on it
    bool        IsMine(int key) const;                                  //!< this side works out how that vehicle moves
    void        Claim(int key);                                         //!< from now on this side does
    int         KeyOf(int actor) const;                                 //!< 0: not a shared one
    std::vector<Ogre::Vector3> Friends() const;                         //!< where they are
    bool        Leads(Ogre::Vector3 const& me) const;                   //!< this side brings in the traffic, the passers-by and the police around here
    bool        SeatBeside(int id, Ogre::Vector3& pos, Ogre::Quaternion& rot) const;    //!< where someone who rides with that friend sits
    int         Driver(int key) const;                                  //!< the number of the friend at the wheel of it, or -1
    bool        PartnerDrives(int actor) const;
    bool        IsRiding() const { return m_ride != 0; }
    bool        Ride(bool on, int actor = -1);                          //!< beside the friend who drives that one, or out again
    int         RidesIn() const { return m_ride ? m_ride_car : 0; }     //!< the vehicle
    bool        RideSeat(Ogre::Vector3& pos, Ogre::Quaternion& rot) const;      //!< riding along: where you sit
    Voice       voice;                                                  //!< talking to each other
    void        SetSeat(int mode, Ogre::Vector3 const& hips, float facing) { m_seat = mode; m_seat_at = hips; m_seat_facing = facing; }

private:
    struct Peer; struct Shared; struct Fleet;                            //!< Coop.cpp: the line to another game, a vehicle all of you have, all of those

    void        LoadSelf();
    void        Send(Peer& p, int type, std::string const& body, bool may_skip = false);
    void        Tell(int type, std::string const& body, bool may_skip = false, int but = -1);
    bool        Handle(Peer& p, int type, std::string const& body);
    bool        Pump(Peer& p);                                          //!< what has come in. false = the line is dead
    void        SendOff();                                              //!< what is to go out, with the newest picture of everything that moves
    void        SetOwner(int key, int id);
    int         OwnerOf(int key) const { auto i = m_owners.find(key); return i == m_owners.end() ? 0 : i->second.id; }
    ActorPtr    CarOf(int key) const;
    void        DropCrowd(int id);
    void        Apply(int key, Shared& s);
    void        TakePicture(int key, Shared& s, Actor& a);
    void        HangUp(int key, Shared& s);
    void        ShowTruck(int key, Shared& s, Actor& a);
    void HangOn(Shared& s, Actor& a, float dt);
    GfxActor*   Bench(int key) const;
    Ogre::Vector3 RiderEye(Actor& a, bool now, Ogre::Vector3& seat, Ogre::Quaternion& turn) const;
    void        OpenRouter();
    void        CloseRouter();
    void        DoorDone();
    std::shared_ptr<CoopDoor::Job> m_job, m_door;                        //!< asking the router, and what has to be shut again

    bool        m_hosting = false, m_joining = false;
    long long   m_listen = -1;
    std::vector<std::unique_ptr<Peer>> m_peers;
    std::map<int, Body> m_bodies;
    struct Owner { int id = 0; double claimed = -9.; };
    std::map<int, Owner> m_owners;                                       //!< by vehicle; the host's where nothing is said
    int         m_me = 0, m_joined = 0;
    std::string m_code, m_note, m_got_save, m_self, m_name;
    std::deque<std::string> m_texts;
    unsigned    m_pin = 0; int m_port = 0;
    float       m_crowd_wait = 0.f, m_signals = -1.f; int m_crowd_no = 0;
    float       m_pose_wait = 0.f, m_knock = 0.f;
    double      m_time = 0., m_sim = 0., m_stamp = 0.;     //!< m_sim: how far the vehicles have been worked out
    int         m_ride = 0, m_ride_car = 0, m_seat = 0; float m_ride_yaw = 0.f, m_ride_was = 0.f; Ogre::Vector3 m_seat_at = Ogre::Vector3::ZERO; float m_seat_facing = 0.f;
    std::unique_ptr<Fleet> m_fleet;
    std::vector<std::pair<std::string, std::string>> m_codes;            //!< for whom, the code
};

} // namespace RoR
