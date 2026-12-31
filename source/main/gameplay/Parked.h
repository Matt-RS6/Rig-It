/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: parked cars, in the lots of apartments, in front of stores and in driveways. The places come from rigit_parked.bin (rigit/tools/town/build_parked.py).
///        A neighbourhood is drawn as one mesh, so a full lot costs next to nothing. Close to you every car is solid, and once something hits it, it is a loose
///        car like any other. Now and then somebody walks up to one of them, gets in and drives off, and somebody out of the traffic comes home, or to the
///        store, parks, gets out and walks to the door.

#pragma once

#include "Application.h"
#include "LooseItem.h"
#include "Traffic.h"

#include <Ogre.h>
#include <map>
#include <string>
#include <vector>

namespace RoR {

class Parked
{
public:
    void Load(std::string const& resource_group);
    void Clear();                                                       //!< Before the scene is wiped
    void Update(ActorPtrVec& actors, float dt);                         //!< main thread, vehicles halted, after Traffic::Update()
    int  Count() const { return m_shown; }                              //!< for the tests
    std::string Report() const;
    void Settled(std::string const& model, int colour, Ogre::Vector3 const& at, float yaw); //!< Co-op: a friend's car came to rest here and is parked now
    bool Solid(Ogre::Vector3 const& at, float r) const;                 //!< Does a parked car stand within r of here?

private:
    enum Kind { HOME, STORE, GARAGE, DRIVE };
    struct Place { Ogre::Vector3 at; float yaw; unsigned char kind, col, model; unsigned short building; float luck; bool full = false, moved = false; int cell = 0; LooseItemPtr body; Ogre::Vector3 body_at = Ogre::Vector3::ZERO; };
    struct Cell { std::vector<unsigned> places; Ogre::Vector3 mid; Ogre::Entity* ent = nullptr; Ogre::SceneNode* node = nullptr; Ogre::MeshPtr mesh; bool open = false, stale = false; };
    struct Shape { std::vector<float> v; std::vector<unsigned short> i; Ogre::Vector3 mid = Ogre::Vector3::ZERO; bool ok = false; };         //!< v: place, normal, u, v
    struct Errand { int stage = 0, person = 0, car = 0, place = -1; float t = 0.f; std::vector<Ogre::Vector3> way; float back = 0.f; Ogre::Vector3 door; int model = 0, col = 0; Ogre::Vector3 at; float yaw = 0.f; };

    bool  Wanted(Place const& p, float hour) const;                     //!< Is somebody parked there at this hour?
    void  Open(Cell& c, float hour);
    void  Close(Cell& c);
    void  Build(Cell& c);
    void  Vacate(unsigned k);
    bool  LoadShape(int model);
    void  Pose(Place const& p, Ogre::Vector3& centre, Ogre::Quaternion& q) const;
    void  Errands(Ogre::Vector3 const& me, float hour, float dt);
    bool  Arrival(Ogre::Vector3 const& me, float hour);                 //!< Somebody out of the traffic is on his way to a place near you
    bool  WayIn(unsigned k, int model, unsigned lane, float s, std::vector<Traffic::Stand_>& in, float& from) const;
    void  Settle(unsigned k, int model, int colour, Ogre::Vector3 const& at, float yaw);
    bool  Taken(Place const& p) const;                                  //!< A vehicle or a thing stands in it
    Ogre::Vector3 Door(Place const& p, Ogre::Vector3 const& me) const;  //!< The nearest door of a house or a store; y < -900: none
    bool  WayOut(unsigned k, std::vector<Ogre::Vector3>& way, float& back) const;
    bool  Scrapes(unsigned k, std::vector<Ogre::Vector3> const& way, float back) const;
    static int Key(float x, float z) { return (int)std::floor(x / 64.f) * 65536 + (int)std::floor(z / 64.f); }

    std::vector<Place>  m_places;
    std::map<int, Cell> m_cells;
    std::vector<int>    m_open;                                         //!< the cells that are drawn
    std::vector<unsigned> m_solid;                                      //!< the places whose car can be touched
    std::vector<Shape>  m_shapes;
    std::vector<Errand> m_errands;
    float               m_look_t = 0.f, m_errand_t = 6.f; int m_shown = 0, m_serial = 0;
};

Parked& GetParked();

} // namespace RoR
