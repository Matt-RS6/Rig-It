/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: the other cars. They follow the lanes in rigit_traffic.bin (rigit/tools/world/traffic.py), keep their distance, stop at signs
///        and lights and for you. Hit one hard enough and its driver lets go: from then on it is a loose thing with a car's weight.

#pragma once

#include "Application.h"
#include "LooseItem.h"

#include <OgreVector3.h>
#include <deque>
#include <map>
#include <memory>
#include <random>
#include <unordered_map>
#include <vector>

namespace RoR {

struct TrafficHorn;

class Traffic
{
public:
    void Load(std::string const& resource_group);                       //!< The lanes of this map, if it has any
    void Clear();
    void Update(ActorPtrVec& actors, float dt);                         //!< main thread, vehicles halted, before LooseItemManager::PrepareFrame()
    int  CountCars() const { return (int)m_cars.size(); }
    bool IsComing(Ogre::Vector3 const& at, float seconds) const;        //!< Is a car about to pass this spot?
    bool IsLoaded() const { return !m_lanes.empty(); }
    float NearestLane(Ogre::Vector3 const& at, Ogre::Vector3& p, Ogre::Vector3& dir, unsigned& lane, float& s) const; //!< How far it is, -1 = there are no roads. Ramps don't count
    std::vector<Ogre::Vector3> LanesNear(Ogre::Vector3 const& at, float r) const; //!< pairs of points, to draw them
    bool Send(std::string const& model, Ogre::Vector3 const& at);       //!< This car drives on from here
    // cars the scripts send, see TrafficUnits.cpp
    int   AddUnit(std::string const& model, Ogre::Vector3 const& at, float yaw);  //!< It stands there; -1 if there is no such car
    void  RemoveUnit(int id);
    void  OrderUnit(int id, int what, Ogre::Vector3 const& goal, float mph);      //!< 0 stay, 1 go there by road, 2 stay behind the player, 3 drive around like everybody else, 6 race there by road (mph = percent of the usual pace)
    void  PressUnit(int id, int how);                                   //!< In a chase: 0 keeps his distance, 1 closer, 2 on the bumper, 3 pushes
    std::vector<Ogre::Vector3> Route(Ogre::Vector3 const& from, Ogre::Vector3 const& heading, Ogre::Vector3 const& to) const; //!< The quickest way by the lanes, as a driver may go: x, z, and in y the speed limit in m/s. heading zero = either way
    void  LightUnit(int id, int mode);                                  //!< 0 dark, 1 lights, 2 and siren, 3 and siren, faster
    void  PathUnit(int id, std::vector<Ogre::Vector3> const& path, float mph, float pull); //!< Along this line, off the lanes: `pull` = acceleration from a stop, m/s2
    void  ArenaUnit(int id, Ogre::Vector3 const& middle, float radius, float hp);       //!< Demolition derby: runs into whoever else is in there, the player too, until it has taken `hp`
    float UnitHp(int id) const;
    // parked cars, see Parked.cpp
    void  DriveOff(std::string const& model, int colour, Ogre::Vector3 const& at, float yaw, std::vector<Ogre::Vector3> const& way, float back); //!< Out of its parking place, `back` metres backwards first, then along `way`, the end of which lies on a lane; from there on it is traffic
    void  Adopt(LooseItemPtr const& body, std::string const& model, int colour);     //!< Somebody ran into a parked one: a wreck like any other
    struct Stand_ { Ogre::Vector3 at; float yaw; };                     //!< one step of the way into a parking place
    int   Visitor(unsigned lane, float s, std::string& model, int& colour) const;  //!< Somebody who could come by there and turn off the road, 0 = nobody
    bool  Visit(int id, unsigned lane, float s, std::vector<Stand_> const& in);     //!< He does: by road to `s` on that lane, then these steps, STEP_IN apart
    int   VisitState(int id) const;                                     //!< -1 changed his mind or hit something, 1 on the road, 2 turns in, 3 stands there
    void  EndVisit(int id, bool gone);                                  //!< gone: a parked car now, not one of the traffic any more. Else he just drives on
    bool  LanePoint(unsigned lane, float s, Ogre::Vector3& p, Ogre::Vector3& dir) const;
    static constexpr float STEP_IN = .4f;
    int   Leaving() const;                                              //!< how many are on their way out of a parking place
    bool  CarAt(Ogre::Vector3 const& at, float r) const;
    float RoadTrip(Ogre::Vector3 const& from, Ogre::Vector3 const& to, float& metres) const; //!< Seconds by road at the speed limits, below zero if no road leads there
    int   UnitState(int id) const;                                      //!< -1 gone, 0 stands, 1 under way, 2 arrived, 3 somebody hit it
    Ogre::Vector3 UnitAt(int id) const; Ogre::Vector3 UnitVel(int id) const;
    bool  UnitSees(int id, Ogre::Vector3 const& at) const;
    // co-op, see network/Coop.h: everyone runs the cars he brought in and shows the others' the way they say
    std::string Pack(std::vector<Ogre::Vector3> const& friends);
    void  Unpack(int from, std::string const& data);
    std::string Report() const;                                         //!< for the tests
    void  Forget(int from);                                             //!< he left; -1 = all of them
    float LightPhase();                                                 //!< Which picture the signals show, 0..8, with a fraction
    float LimitAt(Ogre::Vector3 const& at) const;                       //!< Speed limit of the road here, mph; 0 = no road

private:
    struct Lane { unsigned char cls, speed, control, zone; int node; std::vector<Ogre::Vector3> p; std::vector<unsigned> next; float length; int side[2] = { -1, -1 }; float from[4] = {}; bool ends = false; std::vector<float> over; };
                                                                        //!< side: the lanes left and right of it, from .. to which metre; ends: get over before that; over: stretches with a dashed middle line
    struct Piece { std::vector<Ogre::Vector3> p; std::vector<float> s, cap; int lane, control, node, turn; float length, limit; };       //!< lane -1: the way across a junction; turn: -1 left, 0, 1 right
    struct Obstacle { Ogre::Vector3 at, dir, vel; float half_length, half_width; int car; };                                             //!< car: -2 the player, -1 somebody else, below that another vehicle, by its number
    struct View { int lane = -1; float s = 0.f, off = 0.f, room = 0.f, lead = 1e4f, lead_v = 0.f, back = 1e4f, back_v = 0.f, back_v0 = 0.f; };   //!< the lane beside: where I would be on it, who is ahead and behind
    struct Car
    {
        LooseItemPtr       body; float firm_t = 0.f, knock = 0.f, askew = 0.f;   //!< knock: how hard it was hit, m/s; askew: how far it still points away from its lane after that
        std::deque<Piece>  way; int at = 1; float s = 0.f;              //!< way[at] is the one its middle is on, way[at-1] the one before
        int side_shown = 0; float              v = 0.f, manner = 1.f, len = 2.3f, wid = 0.9f, stood = 0.f, wait = 0.f, ghost = 0.f, crashed = -1.f, shift = 0.f, shift_r = 0.f, shift_to = 0.f; bool cleared = false; int cleared_node = -1;
        int                net = -1, col = 0; Ogre::Vector3 net_pos = Ogre::Vector3::ZERO; Ogre::Quaternion net_q; float net_age = 0.f, loose_t = 0.f, held = -1.f; bool net_wreck = false;       //!< net: from another player, his number * 65536 + its own; held: how fast it goes behind a vehicle that is only here, -1: free
        int                style = 1; float change_t = 3.f, think_t = 0.f, slide = 0.f; int want = 0; bool changing = false;                  //!< style: 0 slow, 1 like most, 2 in a hurry; want: which way it would like to get over
        int                passing = 0; float pass_t = 0.f, stuck_t = 0.f; int pass_who = -1;                                             //!< overtaking on the other side of the road
        int                role = 0, order = 0, lights = 0, siren_mode = 0, goal_lane = -1; bool roam = false, there = false, gone = false, yield = false, wide = false, gave = false; int press = 2; float push_t = 0.f; float look_t = 0.f, yield_t = 0.f, yaw = 0.f, top = 20.f, goal_s = 0.f, hunt_t = 0.f; long crumb = -1; std::deque<unsigned> route; SoundScriptInstancePtr siren;   //!< role 1: sent by a script
        std::vector<Ogre::Vector3> path; int path_at = 0; float pull = 3.f, hp = 0.f, reverse = 0.f, arena = 0.f, pick_t = 0.f; Ogre::Vector3 middle = Ogre::Vector3::ZERO; int foe = -1; bool racing = false; //!< see PathUnit(), ArenaUnit()
        bool               visit = false; std::vector<Stand_> in; float in_s = 0.f, in_x = 0.f, in_z = 0.f, in_yaw = 0.f; //!< see Visit()
        float              asked = 0.f, asked_in = 0.f, test_brake = 0.f, horn = 0.f, horn_wait = 4.f, late = 0.f; int fed_up = 0;          //!< what others do to it: lights flashed, horns blown
        CarLooks::Pose     pose; float heave_v = 0.f, pitch_v = 0.f, roll_v = 0.f, climb = 0.f, slope = 0.f, tip = 0.f, went = 0.f, stop_t = 0.f; int shape = 0; //!< on its springs: see Ride()
        Ogre::Vector3      pos, dir; float brake = 0.f; std::vector<Ogre::Vector3> look; bool committed = false, seen = true;       //!< look: where it will be, every 2 m, when a junction is near
    };

    Piece        MakePiece(std::vector<Ogre::Vector3> const& p, float limit, float manner) const;
    void         Extend(Car& c);                                        //!< Decide where it goes next, far enough ahead
    Ogre::Vector3 Along(Car const& c, float ds) const;                  //!< The place ds metres further along its way
    float        Gap(Car const& c, int index, float shift, float reach, Obstacle const*& who) const; //!< Metres free ahead when it drives `shift` metres right of its lane
    void         LookAhead(Car& c) const;
    float        Cross(Car const& c, int index, float& lead) const;     //!< Metres free until its way crosses that of someone who gets there first
    float        Pilot(Car& c, int index, float dt);                    //!< The speed change its driver wants
    // TrafficDrivers.cpp
    void         Character_(Car& c, float zone_night);                  //!< Who sits at the wheel
    static float Follow(float v, float v0, float gap, float lead);      //!< The speed change that keeps a proper distance
    float        OnLane(Lane const& l, Ogre::Vector3 const& at, float& off, Ogre::Vector3& dir) const;   //!< How far along it this place is, and how far right of it
    bool         Beside(Car const& c, int index, int side, View& w) const;
    void         GetOver(Car& c, View const& w);
    float        Lanes(Car& c, int index, float dt, float free, float gap, float lead, Obstacle const* who); //!< Changing lanes, letting others in, not running out of road
    float        Overtake(Car& c, int index, float dt, float free, float gap, float lead, Obstacle const* who);
    void         Tempers(Car& c, int index, float dt, float gap, Obstacle const* who);
    // TrafficUnits.cpp
    static int   ModelOf(std::string const& name); static const char* NameOf(int model); static bool Common(int model);   //!< common: one that is parked, too
    void         Dress(Car& c, int model, Ogre::Vector3 const& at, int colour = -1);
    struct Partner { Ogre::Vector3 at = Ogre::Vector3::ZERO, vel = Ogre::Vector3::ZERO, dir = Ogre::Vector3::UNIT_X; float age = 9.f; };
    std::map<int, Partner> m_partners;                                  //!< the others in a co-op game, and how fast they go
    void         Partners(float dt);
    float        Room(Ogre::Vector3 const& at, Ogre::Vector3 const& dir, float len, float wid, float& theirs) const;
    void         Shown(Car& c, float dt);                               //!< one of somebody else's     //!< Its body, wheels and paint
    Car*         Unit(int id); Car const* Unit(int id) const;
    bool         Plan(unsigned from, unsigned to, std::deque<unsigned>& way, bool over = true) const;    //!< over: also out of the lane beside
    void         Stand(Car& c, float dt);
    void         Hunt(Car& c, int index, float dt);
    void         Follow(Car& c, float dt);
    void         Brawl(Car& c, int index, float dt);
    void         PullOut(Car& c, int index, float dt);                  //!< see DriveOff()
    void         PullIn(Car& c, int index, float dt);                   //!< see Visit()
    bool         BackUp(Car& c);                                        //!< in the arena: hit, but not done
    bool         CarryOn(Car& c);                                       //!< Somebody bumped it: a shock, a look, and it drives on. After a real crash it doesn't
    void         Steer(Car& c, Ogre::Vector3 const& to, float want, float pull, float dt);
    void         Units(ActorPtr const& mine, Ogre::Vector3 const& me, float dt);
    void         Quiet(Car& c);
    int          MakeWay(Car const& c, float& how_far) const;           //!< Somebody comes with a siren: 1 over to the right, 2 stay where you are, he comes by on the right
    bool         SirenAt(Ogre::Vector3 const& junction, Car const& c) const; //!< One of them is about to cross here
    bool         Alongside(Car const& c, int index, float shift) const; //!< Is there somebody where I would be, `shift` metres right of my lane
    void         PlayerSignals(ActorPtr const& mine, float dt);         //!< High beams flashed, horn blown
    void         Hush();
    void         Sounds(Ogre::Vector3 const& ear, float dt);
    bool         Put(unsigned lane, float s, int model);
    bool         Spawn(Ogre::Vector3 const& around, Ogre::Vector3 const& eye, Ogre::Vector3 const& look);
    void         Place(Car& c, float dt);
    void         Ride(Car& c, float dt, float yaw, float distance);     //!< Springs, wheels and lamps
    int          Light(int control) const;                              //!< 0 red, 1 yellow, 2 green
    float        Rnd(float a, float b) { return std::uniform_real_distribution<float>(a, b)(m_rng); }

    std::vector<Lane>  m_lanes;
    std::unordered_map<int, std::vector<std::pair<unsigned, unsigned>>> m_grid;     //!< cell -> (lane, point)
    std::vector<std::pair<float, std::pair<unsigned, unsigned>>> m_near;            //!< running sum of cars wanted -> (lane, point), around the player
    std::vector<Car>   m_cars;
    std::vector<Obstacle> m_obstacles;
    std::mt19937       m_rng{ 1967 };
    Ogre::Vector3      m_eye = Ogre::Vector3::ZERO;
    float              m_next_spawn = 0.f, m_target = 0.f, m_count_t = 0.f, m_took = 0.f;
    bool               m_defined = false;
    std::deque<Ogre::Vector3> m_trail; long m_trail_base = 0; float m_trail_v = 0.f; std::vector<int> m_blaring;   //!< where the player went; who has his siren on
    int                m_told[4] = {};                                          //!< for the tests: lanes changed, cars overtaken, thought better of it, horns
    bool               m_beam = false, m_horn = false; float m_beam_t[3] = { 1e3f, 1e3f, 1e3f }, m_horn_t = 0.f;
    std::vector<std::shared_ptr<TrafficHorn>> m_horns;
    struct Voice; std::vector<std::shared_ptr<Voice>> m_voices;              //!< The few nearest cars can be heard
};

} // namespace RoR
