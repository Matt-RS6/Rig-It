/*
    Rig It, based on Rigs of Rods
    Copyright 2026 Matt-RS6 and contributors. GNU General Public License version 3 or later.
*/

/// @file
/// @brief Rig It: the water of a big map, made of flat triangles like everything else here, moving with the same waves the physics feel.
/// A net around you, fine nearby and coarser further out, and a flat rim to the horizon. Drawn by rigit_ocean.cg

#pragma once

#include "Wavefield.h"

#include <Ogre.h>
#include <vector>

namespace RoR {

class Sea
{
public:
    Sea(Ogre::SceneManager* sm, Wavefield* waves, float level, bool mirror);
    ~Sea();
    void Update(Ogre::Vector3 const& eye, float level);
    void SetVisible(bool on);                                           //!< Not in its own reflection

private:
    struct Net                                                          //!< One mesh of loose triangles. Each corner knows the other two, so the card can tell which way the triangle faces
    {
        std::vector<Ogre::Vector2> at;                                  //!< the points, from the middle
        std::vector<unsigned>      corner;                              //!< three per triangle
        Ogre::HardwareVertexBufferSharedPtr shore;                      //!< per corner: how high the waves are here, how deep the water
        Ogre::Entity*              entity = nullptr;
        std::string                name;
    };
    void AddRing(Net& n, float cell, float inner, float outer, float finer) const; //!< Square ring of cells; next to finer ones it borrows their points, so there are no cracks
    void Build(Net& n, std::string const& name, std::string const& material);
    void Learn(Net& n);

    Ogre::SceneManager* m_scene; Wavefield* m_waves; Ogre::SceneNode* m_node = nullptr;
    Net  m_near, m_far; float m_level; Ogre::Vector2 m_mid = Ogre::Vector2(1e9f, 1e9f); bool m_visible = true, m_wet = true; int m_age = 0; std::string m_program;
};

} // namespace RoR
