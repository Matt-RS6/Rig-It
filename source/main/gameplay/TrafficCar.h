/*
    Rig It, based on Rigs of Rods
    Copyright 2026 Matt-RS6 and contributors. GNU General Public License version 3 or later.
*/

/// @file
/// @brief Rig It: what a car of the traffic looks like up close. Far away it is one mesh; near you the body rides on springs over wheels that
/// roll, steer and go over bumps, and its brake lights and turn signals work. Meshes: rigit/tools/traffic/build_cars.py

#pragma once

#include <Ogre.h>
#include <string>

namespace RoR {

class CarLooks
{
public:
    struct Shape { const char* name; float front, rear, track, r_front, r_rear; };  //!< see TrafficModels.inl
    struct Pose
    {
        float heave = 0.f, pitch = 0.f, roll = 0.f;                     //!< of the body, on its springs: metres, radians
        float spin = 0.f, steer = 0.f, hop[4] = {};                     //!< wheels: how far round, where to, how high (front left, front right, rear left, rear right)
        int   bar = 0;                                                  //!< blue and red lamps: 0 off, 1 .. 4 the beat they are on
        bool  stop = false; int signal = 0;                             //!< brake lights; -1 left, 1 right, 0 off (already blinking)
    };

    /// node: moves with the car, its origin in the middle of it. whole: the mesh for far away, on a node of its own
    CarLooks(Ogre::SceneNode* node, Ogre::Entity* whole, Ogre::Vector3 mid, Shape const& shape);
    ~CarLooks();
    void Show(Pose const& p, float distance);
    void Paint(std::string const& material, std::string const& group);
    void Rest();                                                        //!< Nobody drives it any more: lights off, as it stands

private:
    Ogre::Entity* Add(std::string const& mesh, Ogre::SceneNode* on, float distance);
    bool          Has(const char* mesh) const;
    void          Lamp(Ogre::Entity*& e, const char* which, bool on);

    Shape            m_shape;
    Ogre::Vector3    m_mid;
    Ogre::SceneNode* m_node; Ogre::SceneNode* m_body; Ogre::SceneNode* m_wheel[3] = {};     //!< front left, front right, rear axle
    Ogre::Entity*    m_whole; Ogre::Entity* m_near = nullptr; Ogre::Entity* m_rim[3] = {}; Ogre::Entity* m_stop = nullptr; Ogre::Entity* m_left = nullptr; Ogre::Entity* m_right = nullptr; Ogre::Entity* m_red = nullptr; Ogre::Entity* m_blue = nullptr;
    std::string      m_paint, m_paint_group;
    bool             m_close = false; int m_bar = -1;        //!< m_bar: 1 with lights on the roof, 0 without, -1 not looked yet
};

} // namespace RoR
