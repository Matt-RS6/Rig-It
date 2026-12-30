/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: people on the sidewalks. They follow rigit_walks.bin (rigit/tools/world/street5.py), look before they cross and
///        step aside for you. You can't walk through them, and they jump out of the way of a truck that comes at them.
///        What they do besides walking (talk in pairs, look at a phone, lean by a shop, sit in a tavern), and what they notice, is in PeopleLife.cpp.

#pragma once

#include "Application.h"
#include "Interiors.h"
#include "Person.h"

#include <OgreVector3.h>
#include <array>
#include <deque>
#include <memory>
#include <random>
#include <unordered_map>
#include <vector>

namespace RoR {

class People
{
public:
    void Load(std::string const& resource_group);
    void Clear();                                                       //!< Before the scene is wiped
    void Update(float dt);
    void PushOut(Ogre::Vector3& pos) const;                             //!< The player's feet: not inside anyone
    void SetClerk(bool on, Ogre::Vector3 const& pos, float yaw, std::string const& look = "");        //!< Someone behind the counter of the store nearby, looks your way
    std::string Pack(std::vector<Ogre::Vector3> const& friends, bool looks);      //!< co-op: the people this side runs, near a friend. looks: how they look, too
    void Unpack(int from, std::string const& data);
    void Forget(int from);
    int  Theirs() const { return (int)m_ghosts.size(); }
    int  Count() const { return (int)m_people.size(); }

    // people the scripts direct: owners who want their truck back, someone who jumped bail, a passenger
    enum Way { STAND, GO, FOLLOW, FLEE, RIDE };
    int  Enter(std::string const& look, Ogre::Vector3 const& pos, float yaw);
    void Leave(int id);
    void Direct(int id, int way, Ogre::Vector3 const& to, float speed); //!< GO: to a place; FOLLOW: after the player; FLEE: along the sidewalks away from the player; RIDE: in the passenger seat of actor `to.x`
    void Pose(int id, int grip);                                        //!< See Person::Grip, -1 = none
    Ogre::Vector3 Where(int id) const;
    int  State(int id) const;                                           //!< 0 standing, 1 on the way, 2 there, 3 nowhere left to run
    Ogre::Vector3 Sidewalk(Ogre::Vector3 const& near_, float least, float most); //!< Somewhere people walk, that far away; y < -900: none
    void Scare(Ogre::Vector3 const& at, float radius);                  //!< A bang: passers-by run
    /// What somebody nearby says: the nth of those, a number of its own for every line (0 = there is none), where his head is, what kind (see Kind) and how many seconds it stays. The words are the scripts' business
    enum Kind { SAY_CHAT = 1, SAY_REPLY = 2, SAY_HELLO = 3, SAY_EXCUSE = 4, SAY_WHOA = 5, SAY_HORN = 6, SAY_CRASH = 7, SAY_CALL = 8, SAY_WAIT = 9, SAY_TRUCK = 10, SAY_STARE = 11, SAY_SCARED = 12, SAY_GUEST = 13, SAY_ANSWER = 14 };
    int  Talking(int n, Ogre::Vector3& head, int& kind, float& left) const;
    int  LookedAt(Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach, Ogre::Vector3& head) const;    //!< The passer-by you look at: his number, 0 = nobody
    int  Answer(int number, float seconds, int kind = SAY_ANSWER);      //!< He stops, turns to you and says something: the number of the line, 0 = he can't
    bool SeatTaken(Ogre::Vector3 const& seat) const;                    //!< Somebody sits there already
    int  Hit(Ogre::Vector3 const& from, Ogre::Vector3 const& dir, float& dist, bool strike, bool& passer);  //!< Who a shot goes through, -1 = nobody

private:
    struct Link { float s; unsigned walk; float s_there; };
    struct Walk { std::vector<Ogre::Vector3> p; std::vector<unsigned char> road; std::vector<float> s; std::vector<Link> links; float out = 1.f; /* which side the houses are on, seen along it: 1 right, -1 left */ };
    enum Doing { WALK, TALK, PHONE, LEAN, WINDOW, CURB, SEAT };
    enum Stage { ON_THE_WAY, THERE, BACK };
    /// What catches the eye of somebody, also of the people another game runs
    struct Mind { float look = 0.f, rest = 1.f, quiet = 0.f, close = 0.f, wave = 0.f; bool at_you = false; Ogre::Vector3 at = Ogre::Vector3::ZERO; };
    struct Said { int no, kind, who; float left; Ogre::Vector3 head; };
    struct Spot { Ogre::Vector3 at; float yaw; int walk; float s; bool window, tavern; };      //!< by a wall next to a shop, with a clear way to it from the sidewalk
    struct Noise { Ogre::Vector3 at, ahead; float reach; bool crash; };
    struct Mover { Ogre::Vector3 at, way; float v; };
    struct Walker
    {
        std::unique_ptr<Person> body; std::string look; int number = 0; int walk = 0, dir = 1; float s = 0.f, side = 0.4f, side_to = 0.4f, pace = 1.35f, speed = 0.f, yaw = 0.f, pause = 0.f, wait = 0.f, aside = 0.f, late = 0.f, turned = 0.f; float fear = 0.f, low = 0.f; bool crossing = false; Ogre::Vector3 pos;
        int doing = WALK, stage = THERE, mate = 0, room = -1, grip = -1; float left = 0.f, next = 12.f, away = 0.f, facing = 0.f, clock = 0.f, s_at = 0.f, heed = 0.f, react = 0.f, stare = 0.f, duck = 0.f, chair = 0.f, stuck = 0.f, late_was = 0.f; bool first = false, call = false;
        Ogre::Vector3 spot = Ogre::Vector3::ZERO, noise = Ogre::Vector3::ZERO, duck_to = Ogre::Vector3::ZERO; Mind mind;
    };
    Ogre::Vector3 At(Walk const& w, float s, bool* road = nullptr) const;
    std::string   Look();
    bool          Spawn(Ogre::Vector3 const& me, Ogre::Vector3 const& eye, Ogre::Vector3 const& look);
    float         Rnd(float a, float b) { return std::uniform_real_distribution<float>(a, b)(m_rng); }
    int           Pick(int n) { return std::uniform_int_distribution<int>(0, n - 1)(m_rng); }

    std::vector<Walk>   m_walks;
    std::unordered_map<int, std::vector<std::pair<unsigned, unsigned>>> m_grid;
    std::vector<Walker> m_people;
    std::mt19937        m_rng{ 1500 };
    float               m_count_t = 0.f, m_target = 0.f, m_next = 0.f, m_glow = 0.f;
    int                 m_named = 0;
    struct Part { int id = 0; std::unique_ptr<Person> body; std::string look; int way = STAND, pose = -1, state = 0, walk = -1, dir = 1; Ogre::Vector3 pos, to; float yaw = 0.f, speed = 0.f, pace = 0.f, s = 0.f, side = 0.4f, turned = 0.f; std::deque<Ogre::Vector3> trail; };
    void  Play(Part& a, float dt);
    Ogre::Vector3 Around(Ogre::Vector3 const& from, Ogre::Vector3 const& to) const; //!< Where to head for if a truck stands in between
    Part const* Find(int id) const { for (Part const& a : m_cast) if (a.id == id) return &a; return nullptr; }
    std::vector<Part>   m_cast; int m_cast_id = 1;
    struct Ghost { int net = 0; std::unique_ptr<Person> body; std::string look; Ogre::Vector3 pos, to; float yaw = 0.f, yaw_to = 0.f, speed = 0.f, age = 0.f; int pose = -1; bool ride = false; float indoors = 0.f, late = 0.f; Mind mind; };
    std::vector<Ghost>  m_ghosts;                                       //!< the people of the other players

    // PeopleLife.cpp
    void  Surroundings(Ogre::Vector3 const& me);                        //!< Doors, places to lean, seats in taverns: a little of it every frame
    void  Listen(Ogre::Vector3 const& me, float dt);                    //!< Horns, crashes, and what drives around
    float Busy(float walks) const;                                      //!< How many people for this hour, and for this much sidewalk around
    bool  Somewhere(Ogre::Vector3 const& me, Ogre::Vector3 const& eye, Ogre::Vector3 const& look, int& walk, float& s);     //!< A place on a sidewalk where nobody sees them appear
    bool  Unseen(Ogre::Vector3 const& p, Ogre::Vector3 const& me, Ogre::Vector3 const& eye, Ogre::Vector3 const& look) const;
    bool  Settle(Ogre::Vector3 const& me, Ogre::Vector3 const& eye, Ogre::Vector3 const& look, int room_for);   //!< New people who are in the middle of something
    void  Guests(Ogre::Vector3 const& me, bool lead, int room_for);     //!< Those who sit in taverns and diners
    Walker& Add(Ogre::Vector3 const& at, int walk, float s, float yaw);
    bool  MayStand(int walk, float s) const;                            //!< Not on a crossing, in a driveway or in front of a door
    bool  Free(Ogre::Vector3 const& at, float room, int but) const;
    Ogre::Vector3 Beside(int walk, float s, float out, float* yaw = nullptr) const;    //!< On the sidewalk, `out` metres from its middle towards the houses; yaw: along it
    void  Stop(Walker& k, int doing, Ogre::Vector3 const& spot, float facing, float seconds, bool now);
    bool  Pair(Walker& a, Walker& b, float seconds, bool now);
    void  Decide(Walker& k);
    void  Mingle(Walker& k);                                            //!< Round other people, and a chat with one of them now and then
    void  Startle(Walker& k);
    bool  Dodge(Walker& k, float dt);
    bool  Live(Walker& k, float dt, Person::Moment& now);               //!< false: he just walks
    void  Step(Walker& k, Ogre::Vector3 const& to, float pace, float dt);
    bool  Blocked(Ogre::Vector3 const& from, Ogre::Vector3 const& to) const;
    void  Notice(Mind& m, Person::Moment& now, int who, Ogre::Vector3 const& head, float yaw, bool talks, float dt);
    void  Chatter(int who, Ogre::Vector3 const& head, bool guest);
    int   Speak(int kind, int who, Ogre::Vector3 const& head, float seconds, int no = 0);
    void  Voices(float dt);
    static int  Code(int grip, bool leans, bool sits) { return (grip < 0 ? 39 : grip) + (sits ? 80 : leans ? 40 : 0); }     //!< All of it in the one byte that co-op sends for the pose
    static void Hands(Person& body, int grip) { body.SetTool(grip == Person::GRIP_PHONE || grip == Person::GRIP_CALL ? "rigit_tool_phone.mesh" : ""); if (grip >= 0) body.Pose(grip); }
    Walker* Mate(Walker const& k) { if (k.mate) for (Walker& o : m_people) if (o.number == k.mate) return &o; return nullptr; }
    std::vector<Spot>   m_spots, m_spots_new; std::vector<Interiors::Entrance> m_doors, m_doors_todo; std::vector<Interiors::GuestSeat> m_seats; Ogre::Vector3 m_spots_at = Ogre::Vector3(0.f, -9999.f, 0.f);
    std::vector<Said>   m_said; std::vector<Noise> m_noises; std::vector<Mover> m_movers; std::vector<Ogre::Vector3> m_parked; std::unordered_map<int, std::array<float, 3>> m_heard;    //!< per vehicle: its horn, how fast it was a moment ago, seconds until it counts again
    Said                m_chat = { 0, 0, 0, 0.f, Ogre::Vector3::ZERO };                         //!< The line that waits for an answer
    int                 m_said_no = 0; float m_hour = 12.f, m_quiet = 2.f, m_chat_quiet = 1.f, m_guest_t = 0.f, m_you_speed = 0.f; bool m_you_drive = false; Ogre::Vector3 m_you = Ogre::Vector3::ZERO; //!< m_you: your eyes, or the cab of your truck
    int                 m_updates = 0, m_updates_was = 0, m_frames = 0; float m_cost = 0.f, m_cost_all = 0.f, m_log_t = 0.f;       //!< RIGIT_FOLK_LOG=1 writes down what they cost
    std::unique_ptr<Person> m_clerk; Ogre::Vector3 m_clerk_pos = Ogre::Vector3::ZERO; float m_clerk_yaw = 0.f, m_clerk_turn = 0.f; //!< see SetClerk()
};

} // namespace RoR
