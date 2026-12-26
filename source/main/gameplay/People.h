/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: people on the sidewalks. They follow rigit_walks.bin (rigit/tools/world/street5.py), look before they cross and
///        step aside for you. You can't walk through them; vehicles can.

#pragma once

#include "Application.h"
#include "Person.h"

#include <OgreVector3.h>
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
    int  Hit(Ogre::Vector3 const& from, Ogre::Vector3 const& dir, float& dist, bool strike, bool& passer);  //!< Who a shot goes through, -1 = nobody

private:
    struct Link { float s; unsigned walk; float s_there; };
    struct Walk { std::vector<Ogre::Vector3> p; std::vector<unsigned char> road; std::vector<float> s; std::vector<Link> links; };
    struct Walker
    {
        std::unique_ptr<Person> body; std::string look; int number = 0; int walk = 0, dir = 1; float s = 0.f, side = 0.4f, side_to = 0.4f, pace = 1.35f, speed = 0.f, yaw = 0.f, pause = 0.f, wait = 0.f, aside = 0.f, late = 0.f, turned = 0.f; float fear = 0.f, low = 0.f; bool crossing = false; Ogre::Vector3 pos;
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
    struct Ghost { int net = 0; std::unique_ptr<Person> body; std::string look; Ogre::Vector3 pos, to; float yaw = 0.f, yaw_to = 0.f, speed = 0.f, age = 0.f; int pose = -1; bool ride = false; };
    std::vector<Ghost>  m_ghosts;                                       //!< the people of the other players
    std::unique_ptr<Person> m_clerk; Ogre::Vector3 m_clerk_pos = Ogre::Vector3::ZERO; float m_clerk_yaw = 0.f, m_clerk_turn = 0.f; //!< see SetClerk()
};

} // namespace RoR
