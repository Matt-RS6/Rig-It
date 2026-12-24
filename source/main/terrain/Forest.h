/*
    This source file is part of Rig It, based on Rigs of Rods.

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file   Rig It: woods and grass. The trees of a tile share one mesh, built when the camera comes near:
///         the full shape close by, a picture on two crossed cards (<name>_far.mesh) further off. A mesh may have brothers
///         (<name>_2.mesh, _3 ...); every tree is one of them. Grass grows in small tiles right around the camera.

#pragma once

#include <Ogre.h>
#include <string>
#include <unordered_map>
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
    void LoadPaving(std::string const& file);                                          //!< Driveways and parking lots: no grass there
    int  PlantGardens(std::string const& file, std::string const& collision_mesh);     //!< Single trees, placed with the houses
    void Update(Ogre::Vector3 const& eye, float sight);
    int  GetNumTrees() const { return m_num_trees; }

private:
    struct Shape { std::vector<Ogre::Vector3> pos, normal; std::vector<Ogre::Vector2> uv; std::vector<Ogre::uint32> index; };
    struct Kind  { Shape full, plain; std::string material, name; bool still = false; };
    struct Tree  { float x, z; Ogre::uint8 kind, scale, yaw, tint; };
    struct Patch { Ogre::Entity* entity = nullptr; Ogre::MeshPtr mesh; };
    struct Tile  { std::vector<Tree> trees; Patch full, plain; Ogre::SceneNode* node = nullptr; };
    struct Sod   { int x, z; Patch patch; Ogre::SceneNode* node = nullptr; };
    struct Vertex { float x, y, z, nx, ny, nz; Ogre::uint32 colour; float u, v; };

    static Shape        ReadShape(Ogre::MeshPtr const& mesh);
    Patch               Build(int index, bool full);
    Patch               Make(std::vector<Vertex> const& v, std::vector<Ogre::uint32> const& i, Ogre::SceneNode* node, std::string const& material, bool shadows);
    void                Drop(Patch& patch);
    void                UpdateGrass(Ogre::Vector3 const& eye, bool all);
    Patch               Sow(int x, int z, Ogre::SceneNode* node);

    static constexpr float TILE = 256.f, SOD = 12.f, GRASS_FAR = 60.f;
    Terrain*            m_terrain;
    std::vector<Kind>   m_kinds;
    std::vector<Tile>   m_tiles;
    struct Paving { float x[4], z[4]; }; std::vector<Paving> m_paving; std::unordered_map<int, std::vector<unsigned>> m_paving_at; //!< by squares of SOD metres
    std::vector<Sod>    m_grass; Ogre::Image m_meadow; bool m_has_grass = false; float m_share = 1.f, m_size_x = 1.f, m_size_z = 1.f; Ogre::Vector3 m_grass_eye = Ogre::Vector3(-1e6f, 0, -1e6f);
    Ogre::VertexElementType m_colour_type = Ogre::VET_COLOUR_ABGR;
    int                 m_nx = 0, m_nz = 0, m_layer = 0, m_num_trees = 0, m_count = 0;
    float               m_scale_from = 0.7f, m_scale_to = 1.4f;
    bool                m_pending = true, m_first = true;
    Ogre::Vector3       m_eye = Ogre::Vector3(-1e6f, 0, -1e6f);
};

} // namespace RoR
