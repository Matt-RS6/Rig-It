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
    void SetClerk(bool on, Ogre::Vector3 const& pos, float yaw);        //!< Someone behind the counter of the store nearby, looks your way
    int  Count() const { return (int)m_people.size(); }

private:
    struct Link { float s; unsigned walk; float s_there; };
    struct Walk { std::vector<Ogre::Vector3> p; std::vector<unsigned char> road; std::vector<float> s; std::vector<Link> links; };
    struct Walker
    {
        std::unique_ptr<Person> body; int walk = 0, dir = 1; float s = 0.f, side = 0.4f, side_to = 0.4f, pace = 1.35f, speed = 0.f, yaw = 0.f, pause = 0.f, wait = 0.f, aside = 0.f, late = 0.f, turned = 0.f; bool crossing = false; Ogre::Vector3 pos;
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
    std::unique_ptr<Person> m_clerk; Ogre::Vector3 m_clerk_pos = Ogre::Vector3::ZERO; float m_clerk_yaw = 0.f, m_clerk_turn = 0.f; //!< see SetClerk()
};

} // namespace RoR
