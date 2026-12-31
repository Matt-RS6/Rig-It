/*
    This source file is part of Rig It, a game based on Rigs of Rods.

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

/// @file
/// Loose items: crates, cans, tools, parts. Solid objects with a shape, a weight and grip.
/// They are not actors: nobody can enter, hook, list or network them as vehicles.
/// They run in the same 0.5 ms steps as the vehicles and push on them (and are pushed) both ways.

#pragma once

#include "TrafficCar.h"
#include "Application.h"
#include "ForwardDeclarations.h"
#include "RefCountingObject.h"
#include "RefCountingObjectPtr.h"
#include "SimData.h"

#include <OgreQuaternion.h>
#include <OgreSceneNode.h>
#include <OgreVector3.h>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace RoR {

class DecalSkin; struct DecalQuad; // DecalSkin.h

enum class LooseItemShape { BOX = 0, CYLINDER_Y = 1, CYLINDER_X = 2 };

struct LooseItemDef
{
    std::string    mesh;
    Ogre::Vector3  half;     //!< half size
    LooseItemShape shape = LooseItemShape::BOX;
    float          mass = 1.f;
};

struct DVec3 //!< The island is 32 km wide: single precision would lose slow movement far from the corner.
{
    double x = 0, y = 0, z = 0;
    DVec3() {}
    DVec3(Ogre::Vector3 const& v): x(v.x), y(v.y), z(v.z) {}
    Ogre::Vector3 toFloat() const { return Ogre::Vector3((float)x, (float)y, (float)z); }
    Ogre::Vector3 minus(Ogre::Vector3 const& o) const { return Ogre::Vector3((float)(x - o.x), (float)(y - o.y), (float)(z - o.z)); }
    Ogre::Vector3 minus(DVec3 const& o) const { return Ogre::Vector3((float)(x - o.x), (float)(y - o.y), (float)(z - o.z)); }
    void add(Ogre::Vector3 const& v) { x += v.x; y += v.y; z += v.z; }
};

class LooseItem : public RefCountingObject<LooseItem>
{
    friend class LooseItemManager;
public:
    LooseItem(int id, std::string const& kind, LooseItemDef const& def);
    ~LooseItem();

    // Script interface
    int                getId() { return m_id; }
    std::string        getKind() { return m_kind; }
    Ogre::Vector3      getPosition() { return m_pos.toFloat(); }          //!< centre
    Ogre::Quaternion   getRotation() { return m_rot; }
    Ogre::Vector3      getVelocity() { return m_vel; }
    Ogre::Vector3      getHalfSize() { return m_def.half; }
    float              getMass() { return m_def.mass; }
    bool               isRemoved() { return m_removed; }
    bool               isAsleep() { return m_asleep; }
    float              takeHardestHit() { float h = m_hit; m_hit = 0.f; return h; } //!< biggest sudden speed change since the last call, m/s
    void               carryTo(Ogre::Vector3 centre, Ogre::Quaternion rot);          //!< Put it there, at rest. Call every frame while it is carried.
    void               strap(Actor* truck, Ogre::Vector3 centre, Ogre::Vector3 along_x, Ogre::Vector3 along_y); //!< Rig It: tied down on a vehicle. Its centre and the ends of its own x and y axes, in truck coordinates
    void               MoveStrap(Actor& old, Actor& fresh);             //!< the vehicle was rebuilt
    void               unstrap() { m_strap = -1; this->wakeUp(); }
    int                getStrapped() const { return m_strap; }              //!< which vehicle, -1 = none
    void               setVelocity(Ogre::Vector3 v) { m_vel = v; this->wakeUp(); }
    void               wakeUp() { m_asleep = false; m_still = 0.f; }
    void               rest() { m_vel = m_spin = Ogre::Vector3::ZERO; m_held = 0; m_asleep = true; }     //!< Rig It: it lies right there until something hits it
    void               setPaint(Ogre::ColourValue main, Ogre::ColourValue lower, float dirt);
    void               setDecals(std::vector<DecalQuad> const& quads, Ogre::Vector3 to_truck, float dirt); //!< see DecalSkin.h
    void               setVisible(bool visible);
    void               Drive(Ogre::Vector3 centre, Ogre::Quaternion rot, Ogre::Vector3 velocity, float yaw_rate); //!< Rig It: moved along a road by a driver (gameplay/Traffic). A knock makes it a loose thing again
    bool               isDriven() const { return m_driven; }
    void               setFirm(float f) { m_firm = f; }              //!< Rig It: how much harder than usual a knock has to be to throw its driver off his line
    CarLooks*          MakeCar(CarLooks::Shape const& shape);               //!< Rig It: a car of the traffic, with wheels and springs up close
    CarLooks*          GetCar() { return m_car.get(); }
    void               setMaterial(int part, std::string const& name, std::string const& group);
    void               setViewDistance(float metres);
    void               SetIndoors(bool in);                                  //!< Rig It: in a room of gameplay/Interiors, drawn along with it
    void               attach(std::string const& mesh, Ogre::Vector3 at);          //!< Hang another mesh on it (looks only); `at` is measured from the corner its own mesh is drawn from
    void               attachScaled(std::string const& mesh, Ogre::Vector3 at, Ogre::Vector3 scale);
    void               attachTurned(std::string const& mesh, Ogre::Vector3 at, float yaw_degrees, Ogre::Vector3 scale); //!< and turned round its own corner
    void               detachAll();

    void               GroundContact(Ogre::Vector3 const& r, Ogre::Vector3 const& n, float depth, float grip, float dt); //!< internal

private:
    struct ContactPoint { Ogre::Vector3 local, r; };

    bool               FollowStrap(Actor* truck);
    void               CreateVisual();
    void               DestroyVisual();
    void               Push(Ogre::Vector3 const& impulse, Ogre::Vector3 const& r);
    void               Unstick(Ogre::Vector3 const& n, float depth, float dt);
    float              InverseMassAt(Ogre::Vector3 const& r, Ogre::Vector3 const& n) const;
    float              Support(Ogre::Vector3 const& n) const;               //!< how far the shape reaches from its centre along n (world)
    bool               Contains(Ogre::Vector3 const& local, float margin) const;

    int                m_id;
    std::string        m_kind;
    LooseItemDef       m_def;
    DVec3              m_pos;
    Ogre::Quaternion   m_rot = Ogre::Quaternion::IDENTITY;
    Ogre::Vector3      m_vel = Ogre::Vector3::ZERO, m_spin = Ogre::Vector3::ZERO;
    Ogre::Vector3      m_inertia;                                           //!< body axes
    Ogre::Matrix3      m_axes;                                              //!< refreshed every step
    std::vector<ContactPoint> m_points;
    float              m_radius = 1.f;
    float              m_still = 0.f;
    float              m_hit = 0.f, m_shock = 0.f, m_jolt = 0.f;
    int                m_held = 0;                                          //!< frames it stays put after carryTo()
    bool               m_asleep = false;
    int                m_strap = -1; Actor* m_strap_now = nullptr; RigItSpot m_strap_at[3]; //!< see strap()
    float              m_firm = 1.f;
    bool               m_driven = false; Ogre::Vector3 m_drive_vel = Ogre::Vector3::ZERO, m_drive_spin = Ogre::Vector3::ZERO, m_shoved = Ogre::Vector3::ZERO;
    bool               m_removed = false, m_indoors = false;
    Ogre::SceneNode*   m_node = nullptr;
    Ogre::Entity*      m_entity = nullptr;
    std::vector<Ogre::Entity*> m_extra;                                     //!< see attach()
    Ogre::ColourValue  m_paint[2]; float m_dirt = -1.f;                     //!< for what gets attached later
    std::unique_ptr<DecalSkin> m_decals;
    std::unique_ptr<CarLooks>  m_car;

    // Broad phase, rebuilt every frame
    struct NearTri { Actor* actor; int a, b, c; };
    struct NearNode { Actor* actor; int n; };
    std::vector<NearTri>  m_tris;
    std::vector<NearNode> m_nodes;
    struct NearWall { Actor* actor; RigItSpot p[3]; };
    std::vector<NearWall> m_walls;                                          //!< see Actor::setWall()
    bool               m_near_ground = true;
    bool               m_on_vehicle = false;                                //!< resting on one that is awake: keep weighing on it
};

typedef RefCountingObjectPtr<LooseItem> LooseItemPtr;

class LooseItemManager
{
public:
    void               Define(std::string const& kind, std::string const& mesh, Ogre::Vector3 const& size, int shape, float mass);
    bool               IsDefined(std::string const& kind) const { return m_defs.find(kind) != m_defs.end(); }
    LooseItemPtr       Spawn(std::string const& kind, Ogre::Vector3 const& on_floor, float yaw_degrees); //!< `on_floor` is under its middle
    void               Remove(int id);
    void               RemoveAll();
    std::vector<LooseItemPtr>& GetItems() { return m_items; }

    // Physics
    void               PrepareFrame(ActorPtrVec& actors, float dt);         //!< main thread, vehicles halted
    void               Step(float dt);                                      //!< simulation thread
    void               UpdateVisuals();                                     //!< main thread, vehicles halted

private:
    void               StepStatic(LooseItem& it, float dt);
    void               StepActors(LooseItem& it, float dt);
    void               StepPair(LooseItem& a, LooseItem& b, float dt);
    void               Integrate(LooseItem& it, float dt);

    std::map<std::string, LooseItemDef> m_defs;
    std::vector<LooseItemPtr> m_items;
    std::vector<std::pair<int, int>> m_pairs;                               //!< broad phase, indices into m_items
    int                m_next_id = 1;
};

/// Called by primitiveCollision() for a loose item's stand-in node
void LooseItemGroundContact(Ogre::Vector3 const& normal, float penetration, float grip, float dt);

/// Palette texture with new paint and dirt mixed in; trim = the interior swatch, below zero leaves it
void MakePaintTexture(std::string const& name, Ogre::ColourValue main, Ogre::ColourValue lower, float dirt, Ogre::ColourValue trim = Ogre::ColourValue(-1.f, -1.f, -1.f));
Ogre::MaterialPtr RigItPaintMaterial(Ogre::MaterialPtr const& base, std::string const& family, Ogre::ColourValue main, Ogre::ColourValue lower, float dirt, Ogre::ColourValue trim = Ogre::ColourValue(-1.f, -1.f, -1.f));
void RigItPaintEntity(Ogre::Entity* ent, Ogre::MaterialPtr const& base, std::string const& family, Ogre::ColourValue main, Ogre::ColourValue lower, float dirt, Ogre::ColourValue trim = Ogre::ColourValue(-1.f, -1.f, -1.f));

} // namespace RoR
