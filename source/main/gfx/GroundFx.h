/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#pragma once

#include "ForwardDeclarations.h"
#include "GfxData.h"

#include <Ogre.h>
#include <unordered_map>
#include <vector>

namespace RoR {

/// @addtogroup Gfx
/// @{

/// Rig It: dust, tire smoke, clods, spray and chips. Everything in the air of every vehicle is one mesh with one picture, so it is one draw call,
/// and one limit holds for all of them together: `MAX_CLOUDS` big soft ones, `MAX_BITS` small hard ones and about `MAX_SCREENS` pictures full of them.
class GroundFx
{
public:
    static constexpr int   MAX_CLOUDS = 240, MAX_BITS = 140, MAX_VEHICLES = 24;
    static constexpr float MAX_SCREENS = 2.f, SIGHT = 220.f, NEAR_LEAST = 1.8f, NEAR_MOST = 6.f;

    void Load(Ogre::SceneManager* sm);                                  //!< with the terrain: which ground is where
    void Clear();                                                       //!< before the scene is wiped
    void Vehicle(Actor* a, std::vector<NodeGfx> const& nodes, float dt); //!< what its wheels and its body stir up
    void Steam(Ogre::Vector3 const& at, Ogre::Vector3 const& vel, float thick); //!< boiling coolant, wet exhausts. thick 0..1
    void Update(float dt);                                              //!< moves what is in the air
    void Draw();                                                        //!< turns it to the camera
    void Drop()                                                         { m_filled = false; this->Show(true); } //!< nothing to see until the next Draw()
    void Show(bool on)                                                  { if (m_mesh) m_mesh->setVisible(on && m_filled); } //!< the water's pictures are taken without it
    static Ogre::ColourValue Daylight();                                   //!< daylight on something that floats: nothing glows in the dark

private:
    enum Kind : unsigned char { DUST, SMOKE, STEAM, MIST, CLOD, DROP, CHIP };
    enum Ground : unsigned char { GRASS, FIELD, ROCK, SAND, SNOW, GRAVEL, ROAD, WET };
    struct Bit
    {
        Ogre::Vector3 at, vel; Ogre::ColourValue col; float r, grow, age, life, thick, turn, ground, over, look; Ogre::Vector2 slope; Kind kind; unsigned char tile;
    };
    struct Wheel { Ogre::Vector3 last = Ogre::Vector3::ZERO; float dust = 0.f, bits = 0.f, heat = 0.f, smoke = 0.f, fall = 0.f, touch = 1.f; bool known = false; };
    struct State { std::vector<Wheel> wheels; std::vector<Ogre::Vector3> vel; float scrape = 0.f, quiet = 0.f; int seen = 0; };
    struct Walker { Ogre::Vector3 last = Ogre::Vector3::ZERO; float left = 0.f; };

    static bool     IsCloud(Kind k)                                     { return k <= MIST; }
    float           Share(Ogre::Vector3 const& at) const;               //!< 1 = up close, 0 = too far away or out of sight
    float           Room(Kind k) const;                                 //!< the fuller the air, the less is added
    Bit*            Add(Kind k, Ogre::Vector3 const& at, Ogre::Vector3 const& vel, float ground);
    Ground          GroundAt(Ogre::Vector3 const& at, const ground_model_t* gm) const;
    void            Puff(Ogre::Vector3 const& at, Ground g, float strength); //!< something heavy came down
    void            Walk(size_t who, Ogre::Vector3 const& at, bool on_foot, float dt);

    Ogre::ManualObject*                m_mesh = nullptr;
    Ogre::SceneNode*                   m_node = nullptr;
    std::vector<unsigned char>         m_ground;                        //!< the top layer of the land, for every 16 m
    int                                m_ground_side = 0;
    float                              m_ground_cell = 16.f;
    std::vector<Bit>                   m_air;
    bool                               m_filled = false;
    int                                m_clouds = 0, m_bits = 0, m_frame = 0;
    std::unordered_map<int, State>     m_vehicles;
    std::unordered_map<int, float>     m_items;                         //!< how fast the heavy loose ones are coming down
    std::vector<Walker>                m_walkers;
    float                              m_near = 1.8f, m_clock = 0.f, m_drawn = 0.f;
    std::vector<std::pair<float, int>> m_order;
};

/// @} // addtogroup Gfx

} // namespace RoR
