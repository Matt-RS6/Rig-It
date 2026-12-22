/*
    This source file is part of Rig It, based on Rigs of Rods.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file   Rig It: woods of simple trees. The trees of a tile share one mesh, built when the camera comes near:
///         the full shape close by, a plainer one (<name>_far.mesh) further off.

#pragma once

#include <Ogre.h>
#include <string>
#include <vector>

namespace RoR {

class Terrain;

class Forest
{
public:
    explicit Forest(Terrain* terrain);
    ~Forest();

    /// Plants one kind of tree after a density map; returns the number of trees.
    int  Plant(std::string const& mesh, std::string const& density_map, std::string const& collision_mesh,
               float per_cell, float cell, float yaw_from, float yaw_to, float scale_from, float scale_to, float size_x, float size_z, float share);
    void Update(Ogre::Vector3 const& eye, float sight);
    int  GetNumTrees() const { return m_num_trees; }

private:
    struct Shape { std::vector<Ogre::Vector3> pos, normal; std::vector<Ogre::Vector2> uv; std::vector<Ogre::uint32> index; };
    struct Kind  { Shape full, plain; std::string material; };
    struct Tree  { float x, z; Ogre::uint8 kind, scale, yaw, tint; };
    struct Tile  { std::vector<Tree> trees; Ogre::ManualObject* full = nullptr; Ogre::ManualObject* plain = nullptr; Ogre::SceneNode* node = nullptr; };

    static Shape        ReadShape(Ogre::MeshPtr const& mesh);
    Ogre::ManualObject* Build(int index, bool full);
    void                Drop(Ogre::ManualObject*& object);

    static constexpr float TILE = 256.f;
    Terrain*            m_terrain;
    std::vector<Kind>   m_kinds;
    std::vector<Tile>   m_tiles;
    int                 m_nx = 0, m_nz = 0, m_layer = 0, m_num_trees = 0, m_count = 0;
    float               m_scale_from = 0.7f, m_scale_to = 1.4f;
    bool                m_pending = true, m_first = true;
    Ogre::Vector3       m_eye = Ogre::Vector3(-1e6f, 0, -1e6f);
};

} // namespace RoR
