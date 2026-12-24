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
#include <memory>
#include <random>
#include <unordered_map>
#include <vector>

namespace RoR {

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

private:
    struct Lane { unsigned char cls, speed, control, zone; int node; std::vector<Ogre::Vector3> p; std::vector<unsigned> next; float length; };
    struct Piece { std::vector<Ogre::Vector3> p; std::vector<float> s, cap; int lane, control, node, turn; float length, limit; };       //!< lane -1: the way across a junction; turn: -1 left, 0, 1 right
    struct Obstacle { Ogre::Vector3 at, dir, vel; float half_length, half_width; int car; };
    struct Car
    {
        LooseItemPtr       body;
        std::deque<Piece>  way; int at = 1; float s = 0.f;              //!< way[at] is the one its middle is on, way[at-1] the one before
        float              v = 0.f, manner = 1.f, len = 2.3f, wid = 0.9f, stood = 0.f, wait = 0.f, ghost = 0.f, crashed = -1.f, shift = 0.f, shift_r = 0.f, shift_to = 0.f; bool cleared = false; int cleared_node = -1;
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
    struct Voice; std::vector<std::shared_ptr<Voice>> m_voices;              //!< The few nearest cars can be heard
};

} // namespace RoR
