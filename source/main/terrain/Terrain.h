/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2023 Petr Ohlidal

    For more information, see http://www.rigsofrods.org/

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

#pragma once

#include "Application.h"
#include "RefCountingObject.h"
#include "SimConstants.h"
#include "SurveyMapEntity.h"
#include "TerrainEditor.h"
#include "Wavefield.h"

#include <OgreVector3.h>
#include <OgreVector4.h>
#include <string>
#include <unordered_map>
#include <vector>

namespace RoR {

/// @addtogroup Terrain
/// @{

class Terrain : public RefCountingObject<Terrain>
{
public:
    static const int UNLIMITED_SIGHTRANGE = 4999;

    Terrain(CacheEntryPtr entry, Terrn2DocumentPtr def);
    virtual ~Terrain() override;
    bool initialize();
    void dispose();

    // PLEASE maintain same order as in 'scripting/bindings/TerrainAngelscript.cpp' and 'doc/angelscript/TerrainClass.h'

    /// @name General
    /// @{
    std::string             getTerrainName() const;
    std::string             getTerrainFileName();
    std::string             getTerrainFileResourceGroup();
    std::string             getGUID() const;
    int                     getVersion() const;
    CacheEntryPtr           getCacheEntry();
    /// @}

    /// @name Gameplay
    /// @{
    bool                    isFlat();
    float                   getHeightAt(float x, float z);
    /// Ground height for something at `p`: the terrain height, unless `p` is inside a tunnel
    /// (Rig It), where the hillside above is not ground; then a very low value, so roads and
    /// objects inside the tunnel carry it instead.
    float                   getGroundHeightAt(Ogre::Vector3 const& p);
    bool                    IsInTunnel(Ogre::Vector3 const& p) const;
    /// Rig It: sidewalks and lots lie a little above the land and count as ground; the height of the one at x, z, or a very low value
    float                   GetPavedHeight(float x, float z, Ogre::Vector3* normal = nullptr, float above = -1e9f) const;
    Ogre::Vector3           getSpawnPos();
    Ogre::Degree            getSpawnRot();
    /// @}

    /// @name Subsystems
    /// @{
    void                    addSurveyMapEntity(const std::string& type, const std::string& filename, const std::string& resource_group, const std::string& caption, const Ogre::Vector3& pos, float angle, int id);
    void                    delSurveyMapEntities(int id);
    SurveyMapEntityVec&     getSurveyMapEntities();
    ProceduralManagerPtr    getProceduralManager();
    // Not exported to script:
    float                   getWaterHeight() const;
    TerrainGeometryManager* getGeometryManager()          { return m_geometry_manager; }
    TerrainObjectManager*   getObjectManager()            { return m_object_manager; }
    HydraxWater*            getHydraxManager()            { return m_hydrax_water; }
    SkyManager*             getSkyManager();
    SkyXManager*            getSkyXManager()              { return SkyX_manager; }
    ShadowManager*          getShadowManager()            { return m_shadow_manager; }
    TerrainEditor*          GetTerrainEditor()            { return &m_terrain_editor; }
    Collisions*             GetCollisions()               { return m_collisions; }
    Wavefield*              getWater()                    { return m_wavefield.get(); }
    IGfxWater*              getGfxWater()                 { return m_gfx_water.get(); }
    /// @}

    /// @name Visuals
    /// @{
    Ogre::Light*            getMainLight()                { return m_main_light; }
    int                     getFarClip() const            { return m_sight_range; }
    void                    SetCloseView(bool on)         { m_close_view = on; }    //!< Rig It: in the city the land far out isn't drawn, the haze takes its place
    void                    UpdateView(float dt);
    float                   getPagedDetailFactor() const  { return m_paged_detail_factor; }
    /// @}

    /// @name Simulation
    /// @{
    void                    setGravity(float value);
    float                   getGravity() const            { return m_cur_gravity; }
    Ogre::Vector3           GetNormalAt(float x, float y, float z);
    Ogre::Vector3           getMaxTerrainSize();
    Ogre::AxisAlignedBox    getTerrainCollisionAAB();
    /// @}

    /// @name Utility
    /// @{
    Terrn2DocumentPtr       GetDef();
    void                    LoadTelepoints();
    void                    LoadPredefinedActors();
    bool                    HasPredefinedActors();
    /// @}

    /// Terrain shader holes at tunnel portals, two float4 each: (cx, cz, dirx, dirz), (halflen, halfwidth, ymin, ymax), world space.
    static std::vector<Ogre::Vector4> s_tunnel_holes;
    static Ogre::Vector3 s_holes_origin_offset; ///< unused placeholder for future paging

private:
    struct TunnelSeg { Ogre::Vector3 a, b; float hw, height; };
    void                    LoadTunnels();
    void                    LoadPavedGround();             //!< Rig It: "rigit_ground.bin"
    struct PavedQuad { float x[4], z[4]; float cx, cz, y, gx, gz; };
    struct PavedCell { uint32_t first = 0; uint16_t count = 0; float top = -1e9f; };
    std::vector<PavedQuad>  m_paved;
    std::vector<uint32_t>   m_paved_list;                  //!< quads, cell after cell
    std::vector<std::vector<PavedCell>> m_paved_blocks;    //!< 128 m squares of 16 x 16 cells; empty where nothing is paved
    int                     m_paved_side = 0;
    std::vector<TunnelSeg>  m_tunnels;
    std::unordered_map<int64_t, std::vector<int>> m_tunnel_grid; ///< 64 m cells -> segment indices


    // internal methods
    void initCamera();
    void initTerrainCollisions();
    void initFog();
    void initLight();
    void initObjects();
    void initScripting();
    void initAiPresets();
    void initShadows();
    void initSkySubSystem();
    void initVegetation();
    void initWater();

    void fixCompositorClearColor();
    void loadTerrainObjects();

    // Managers

    TerrainObjectManager*   m_object_manager = nullptr;
    TerrainGeometryManager* m_geometry_manager = nullptr;
    std::unique_ptr<IGfxWater> m_gfx_water;
    std::unique_ptr<Wavefield> m_wavefield;
    TerrainEditor           m_terrain_editor;
    Collisions*             m_collisions = nullptr;
    ShadowManager*          m_shadow_manager = nullptr;
    SkyManager*             m_sky_manager = nullptr;
    SkyXManager*            SkyX_manager = nullptr;
    HydraxWater*            m_hydrax_water = nullptr;

    // Properties

    CacheEntryPtr           m_cache_entry;
    Terrn2DocumentPtr       m_def;
    float                   m_paged_detail_factor = 0.f;
    int                     m_sight_range = 1000;
    bool                    m_close_view = false;
    float                   m_view = 0.f;                 //!< 0 all of it, 1 the city's

    // Gameplay

    Ogre::Light*            m_main_light = nullptr;
    float                   m_cur_gravity = DEFAULT_GRAVITY;
    bool                    m_disposed = false;
};

/// @} // addtogroup Terrain

} // namespace RoR
