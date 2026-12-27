/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2016 Petr Ohlidal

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

#include "Terrain.h"

#include <algorithm>
#include <cstring>

#include "Actor.h"
#include "ActorManager.h"
#include "CacheSystem.h"
#include "Collisions.h"
#include "ContentManager.h"
#include "Renderdash.h"
#include "GfxScene.h"
#include "ProceduralRoad.h"
#include "GUIManager.h"
#include "GUI_LoadingWindow.h"
#include "GUI_SurveyMap.h"
#include "HydraxWater.h"
#include "Language.h"
#include "ScriptEngine.h"
#include "ShadowManager.h"
#include "SkyManager.h"
#include "SkyXManager.h"
#include "TerrainGeometryManager.h"
#include "TerrainObjectManager.h"
#include "Terrn2FileFormat.h"
#include "Utils.h"
#include "GfxWater.h"

#include <Terrain/OgreTerrainPaging.h>
#include <Terrain/OgreTerrainGroup.h>

#include <algorithm>

using namespace RoR;
using namespace Ogre;

RoR::Terrain::Terrain(CacheEntryPtr entry, Terrn2DocumentPtr def)
    : m_collisions(0)
    , m_geometry_manager(0)
    , m_object_manager(0)
    , m_shadow_manager(0)
    , m_sky_manager(0)
    , SkyX_manager(0)
    , m_sight_range(1000)
    , m_main_light(0)
    , m_paged_detail_factor(0.0f)
    , m_cur_gravity(DEFAULT_GRAVITY)
    , m_hydrax_water(nullptr)
    , m_cache_entry(entry)
    , m_def(def)
{
}

RoR::Terrain::~Terrain()
{
    if (!m_disposed)
    {
        this->dispose();
    }
}

void RoR::Terrain::dispose()
{
    if (App::app_state->getEnum<AppState>() == AppState::SHUTDOWN)
    {
        // Rush to exit
        return;
    }

    //I think that the order is important

#ifdef USE_CAELUM
    if (m_sky_manager != nullptr)
    {
        delete(m_sky_manager);
        m_sky_manager = nullptr;
    }
#endif // USE_CAELUM

    if (SkyX_manager != nullptr)
    {
        delete(SkyX_manager);
        SkyX_manager = nullptr;
    }

    if (m_main_light != nullptr)
    {
        App::GetGfxScene()->GetSceneManager()->destroyAllLights();
        m_main_light = nullptr;
    }

    m_gfx_water.reset(); // Rig It: before the objects, which take every model in the scene with them, the waves too

    if (m_hydrax_water != nullptr)
    {
        m_gfx_water.reset(); // TODO: Currently needed - research and get rid of this ~ only_a_ptr, 08/2018
    }

    if (m_object_manager != nullptr)
    {
        delete(m_object_manager);
        m_object_manager = nullptr;
    }

    if (m_geometry_manager != nullptr)
    {
        delete(m_geometry_manager);
        m_geometry_manager = nullptr;
    }

    if (m_shadow_manager != nullptr)
    {
        delete(m_shadow_manager);
        m_shadow_manager = nullptr;
    }

    if (m_collisions != nullptr)
    {
        delete(m_collisions);
        m_collisions = nullptr;
    }

    if (m_wavefield)
    {
        m_wavefield.reset();
    }

    if (App::GetScriptEngine()->getTerrainScriptUnit() != SCRIPTUNITID_INVALID)
    {
        App::GetScriptEngine()->unloadScript(App::GetScriptEngine()->getTerrainScriptUnit());
    }

    m_disposed = true;
}

bool RoR::Terrain::initialize()
{
    auto* loading_window = &App::GetGuiManager()->LoadingWindow;

    this->setGravity(this->m_def->gravity);

    loading_window->SetProgress(10, _L("Initializing Object Subsystem"));
    this->initObjects(); // *.odef files

    loading_window->SetProgress(14, _L("Initializing Shadow Subsystem"));
    this->initShadows();

    loading_window->SetProgress(17, _L("Initializing Geometry Subsystem"));
    this->LoadTunnels(); // before the terrain material is generated: it cuts the portal holes
    this->m_geometry_manager = new TerrainGeometryManager(this);

    loading_window->SetProgress(23, _L("Initializing Camera Subsystem"));
    this->initCamera();

    // sky, must come after camera due to m_sight_range
    loading_window->SetProgress(25, _L("Initializing Sky Subsystem"));
    this->initSkySubSystem();

    loading_window->SetProgress(27, _L("Initializing Light Subsystem"));
    this->initLight();

    if (App::gfx_sky_mode->getEnum<GfxSkyMode>() != GfxSkyMode::CAELUM) //Caelum has its own fog management
    {
        loading_window->SetProgress(29, _L("Initializing Fog Subsystem"));
        this->initFog();
    }

    loading_window->SetProgress(31, _L("Initializing Vegetation Subsystem"));
    this->initVegetation();

    this->fixCompositorClearColor();

    loading_window->SetProgress(40, _L("Loading Terrain Geometry"));
    if (!this->m_geometry_manager->InitTerrain(this->m_def->ogre_ter_conf_filename))
    {
        return false; // Error already reported
    }

    loading_window->SetProgress(60, _L("Initializing Collision Subsystem"));
    this->m_collisions = new Collisions(this->getMaxTerrainSize());

    loading_window->SetProgress(75, _L("Initializing Script Subsystem"));
    this->initScripting();
    this->initAiPresets();

    loading_window->SetProgress(77, _L("Initializing Water Subsystem"));
    this->initWater();

    loading_window->SetProgress(80, _L("Loading Terrain Objects"));
    this->loadTerrainObjects(); // *.tobj files
    if (m_object_manager) m_object_manager->GroupByPlace(); // Rig It

    // init things after loading the terrain
    this->initTerrainCollisions();

    loading_window->SetProgress(90, _L("Initializing terrain light properties"));
    this->m_geometry_manager->UpdateMainLightPosition(); // Initial update takes a while
    this->m_collisions->finishLoadingTerrain();

    this->LoadPavedGround(); // Rig It: after the roads, which are laid on the bare land
    this->LoadTelepoints(); // *.terrn2 file feature

    App::GetGfxScene()->CreateDustPools(); // Particle effects

    loading_window->SetProgress(92, _L("Initializing Overview Map Subsystem"));
    // Rig It: no rendered survey map, the game script has its own (saves 64 MB and a 4096 px render on every load)

    LOG(" ===== LOADING TERRAIN ACTORS " + m_cache_entry->fname);
    loading_window->SetProgress(95, _L("Loading Terrain Actors"));
    this->LoadPredefinedActors();

    LOG(" ===== TERRAIN LOADING DONE " + m_cache_entry->fname);

    App::sim_terrain_name->setStr(m_cache_entry->fname);
    App::sim_terrain_gui_name->setStr(this->m_def->name);

    return this;
}

void RoR::Terrain::initCamera()
{
    App::GetCameraManager()->GetCamera()->getViewport()->setBackgroundColour(m_def->ambient_color);
    App::GetCameraManager()->GetCameraNode()->setPosition(m_def->start_position);

    if (App::gfx_sky_mode->getEnum<GfxSkyMode>() == GfxSkyMode::SKYX)
    {
        m_sight_range = 5000;  //Force unlimited for SkyX, lower settings are glitchy
    } 
    else
    {
        m_sight_range = App::gfx_sight_range->getInt();
    } 

    if (m_sight_range < UNLIMITED_SIGHTRANGE && App::gfx_sky_mode->getEnum<GfxSkyMode>() != GfxSkyMode::SKYX)
    {
        App::GetCameraManager()->GetCamera()->setFarClipDistance(m_sight_range);
    }
    else
    {
        // disabled in global config
        if (App::gfx_water_mode->getEnum<GfxWaterMode>() != GfxWaterMode::HYDRAX)
            App::GetCameraManager()->GetCamera()->setFarClipDistance(0); //Unlimited
        else
            App::GetCameraManager()->GetCamera()->setFarClipDistance(9999 * 6); //Unlimited for hydrax and stuff
    }
}

void RoR::Terrain::initSkySubSystem()
{
#ifdef USE_CAELUM
    // Caelum skies
    if (App::gfx_sky_mode->getEnum<GfxSkyMode>() == GfxSkyMode::CAELUM)
    {
        m_sky_manager = new SkyManager();

        // try to load caelum config
        if (!m_def->caelum_config.empty() && ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(m_def->caelum_config))
        {
            // config provided and existing, use it :)
            m_sky_manager->LoadCaelumScript(m_def->caelum_config, m_def->caelum_fog_start, m_def->caelum_fog_end);
        }
        else
        {
            // no config provided, fall back to the default one
            m_sky_manager->LoadCaelumScript("ror_default_sky");
        }
    }
    else
#endif //USE_CAELUM
    // SkyX skies
    if (App::gfx_sky_mode->getEnum<GfxSkyMode>() == GfxSkyMode::SKYX)
    {
         // try to load SkyX config
         if (!m_def->skyx_config.empty() && ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(m_def->skyx_config))
            SkyX_manager = new SkyXManager(m_def->skyx_config);
         else
            SkyX_manager = new SkyXManager("SkyXDefault.skx");
    }
    else
    {
        if (!m_def->cubemap_config.empty())
        {
            // use custom
            App::GetGfxScene()->GetSceneManager()->setSkyBox(true, m_def->cubemap_config, 100, true);
        }
        else
        {
            // use default
            App::GetGfxScene()->GetSceneManager()->setSkyBox(true, "tracks/skyboxcol", 100, true);
        }
    }
}

void RoR::Terrain::initLight()
{
    if (App::gfx_sky_mode->getEnum<GfxSkyMode>() == GfxSkyMode::CAELUM)
    {
#ifdef USE_CAELUM
        m_main_light = m_sky_manager->GetSkyMainLight();
#endif
    }
    else if (App::gfx_sky_mode->getEnum<GfxSkyMode>() == GfxSkyMode::SKYX)
    {
        m_main_light = SkyX_manager->getMainLight();
    }
    else
    {
        // screw caelum, we will roll our own light

        // Create a light
        m_main_light = App::GetGfxScene()->GetSceneManager()->createLight("MainLight");
        //directional light for shadow
        m_main_light->setType(Light::LT_DIRECTIONAL);
        m_main_light->setDirection(Ogre::Vector3(0.785, -0.423, 0.453).normalisedCopy());

        m_main_light->setDiffuseColour(m_def->ambient_color);
        m_main_light->setSpecularColour(m_def->ambient_color);
        m_main_light->setCastShadows(true);
        m_main_light->setShadowFarDistance(1000.0f);
        m_main_light->setShadowNearClipDistance(-1);
    }
}

void RoR::Terrain::UpdateView(float dt)
{
    const float want = m_close_view ? 1.f : 0.f; if (m_sight_range < UNLIMITED_SIGHTRANGE || dt <= 0.f || (m_view == want && m_view == 0.f)) return; // whoever set a shorter view has it everywhere
    static const float CITY = 4600.f, OPEN = 50000.f; // it comes in from beyond the edge of the map, so nobody sees it begin
    if (m_view != want) m_view = want > m_view ? std::min(want, m_view + dt / 9.f) : std::max(want, m_view - dt / 9.f);
    const float end = OPEN * std::pow(CITY / OPEN, m_view), start = end * (0.9f - 0.4f * m_view); Ogre::Camera* cam = App::GetCameraManager()->GetCamera();
    cam->setFarClipDistance(m_view > 0.f ? end * 1.02f : App::gfx_water_mode->getEnum<GfxWaterMode>() != GfxWaterMode::HYDRAX ? 0.f : 9999.f * 6.f);
#ifdef USE_CAELUM
    if (m_sky_manager) { m_sky_manager->SetHaze(start, m_view > 0.f ? end : 0.f); return; }
#endif
    if (m_view > 0.f) App::GetGfxScene()->GetSceneManager()->setFog(FOG_LINEAR, m_def->ambient_color, 1.f, start, end); else this->initFog();
}

void RoR::Terrain::initFog()
{
    if (m_sight_range >= UNLIMITED_SIGHTRANGE)
        App::GetGfxScene()->GetSceneManager()->setFog(FOG_NONE, ColourValue::White, 0.f); // Rig It: no density either, our shaders go by that alone
    else
        App::GetGfxScene()->GetSceneManager()->setFog(FOG_LINEAR, m_def->ambient_color, 1.f, m_sight_range * 0.65f, m_sight_range*0.9);
}

void RoR::Terrain::initVegetation()
{
    switch (App::gfx_vegetation_mode->getEnum<GfxVegetation>())
    {
    case GfxVegetation::x20PERC:
        m_paged_detail_factor = 0.2f;
        break;
    case GfxVegetation::x50PERC:
        m_paged_detail_factor = 0.5f;
        break;
    case GfxVegetation::FULL:
        m_paged_detail_factor = 1.0f;
        break;
    default:
        m_paged_detail_factor = 0.0f;
        break;
    }
}

void RoR::Terrain::fixCompositorClearColor()
{
    // hack
    // now with extensive error checking
    if (CompositorManager::getSingleton().hasCompositorChain(App::GetCameraManager()->GetCamera()->getViewport()))
    {
        CompositorInstance* co = CompositorManager::getSingleton().getCompositorChain(App::GetCameraManager()->GetCamera()->getViewport())->_getOriginalSceneCompositor();
        if (co)
        {
            CompositionTechnique* ct = co->getTechnique();
            if (ct)
            {
                CompositionTargetPass* ctp = ct->getOutputTargetPass();
                if (ctp)
                {
                    ROR_ASSERT(ctp->getPasses().size() > 0);
                    CompositionPass* p = ctp->getPasses()[0];
                    if (p)
                    {
                        p->setClearColour(Ogre::ColourValue::Black);
                    }
                }
            }
        }
    }
}

void RoR::Terrain::initWater()
{
    // disabled in global config
    if (App::gfx_water_mode->getEnum<GfxWaterMode>() == GfxWaterMode::NONE)
        return;

    // disabled in map config
    if (!m_def->has_water)
    {
        return;
    }

    m_wavefield = std::unique_ptr<Wavefield>(new Wavefield(this->getMaxTerrainSize()));
    m_wavefield->SetStaticWaterHeight(m_def->water_height);
    m_wavefield->LearnShore([this](float x, float z) { return m_geometry_manager->getHeightAt(x, z); });         // Rig It: the coast

    if (App::gfx_water_mode->getEnum<GfxWaterMode>() == GfxWaterMode::HYDRAX)
    {
        // try to load hydrax config
        if (!m_def->hydrax_conf_file.empty() && ResourceGroupManager::getSingleton().resourceExistsInAnyGroup(m_def->hydrax_conf_file))
        {
            m_hydrax_water = new HydraxWater(m_def->water_height, m_def->hydrax_conf_file);
        }
        else
        {
            // no config provided, fall back to the default one
            m_hydrax_water = new HydraxWater(m_def->water_height);
        }

        m_gfx_water = std::unique_ptr<IGfxWater>(m_hydrax_water);

        //Apply depth technique to the terrain
        TerrainGroup::TerrainIterator ti = m_geometry_manager->getTerrainGroup()->getTerrainIterator();
        while (ti.hasMoreElements())
        {
            Ogre::Terrain* t = ti.getNext()->instance;
            MaterialPtr ptr = t->getMaterial();
            m_hydrax_water->GetHydrax()->getMaterialManager()->addDepthTechnique(ptr->createTechnique());
        }
    }
    else
    {
        m_gfx_water = std::unique_ptr<IGfxWater>(new GfxWater(this->getMaxTerrainSize(), m_def->water_height));
        m_gfx_water->SetWaterBottomHeight(m_def->water_bottom_height);
    }
}

void RoR::Terrain::initShadows()
{
    m_shadow_manager = new ShadowManager();
    m_shadow_manager->loadConfiguration();
}

void RoR::Terrain::loadTerrainObjects()
{
    ProceduralRoad::beginTiles(); // Rig It
    for (std::string tobj_filename : m_def->tobj_files)
    {
        m_object_manager->LoadTObjFile(tobj_filename);
    }
    ProceduralRoad::endTiles(App::GetGfxScene()->GetSceneManager()->getRootSceneNode());
}

void RoR::Terrain::initTerrainCollisions()
{
    if (!m_def->traction_map_file.empty())
    {
        m_collisions->setupLandUse(m_def->traction_map_file.c_str());
    }
}

void RoR::Terrain::initScripting()
{
#ifdef USE_ANGELSCRIPT
    // suspend AS logging, so we dont spam the users screen with initialization messages
    App::GetScriptEngine()->setForwardScriptLogToConsole(false);

    bool loaded = false;

    for (std::string as_filename : m_def->as_files)
    {
        loaded |= this->getObjectManager()->LoadTerrainScript(as_filename);
    }

    if (!loaded)
    {
        // load a default script that does the most basic things
        this->getObjectManager()->LoadTerrainScript(DEFAULT_TERRAIN_SCRIPT);
    }

    // finally resume AS logging
    App::GetScriptEngine()->setForwardScriptLogToConsole(true);
#endif //USE_ANGELSCRIPT
}

void RoR::Terrain::initAiPresets()
{
    // Load 'bundled' AI presets - see section `[AI Presets]` in terrn2 file format
    // ----------------------------------------------------------------------------

    App::GetGuiManager()->TopMenubar.LoadBundledAiPresets(this);
}

void RoR::Terrain::setGravity(float value)
{
    m_cur_gravity = value;
}

void RoR::Terrain::initObjects()
{
    m_object_manager = new TerrainObjectManager(this);
}

Ogre::AxisAlignedBox RoR::Terrain::getTerrainCollisionAAB()
{
    return m_collisions->getCollisionAAB();
}

Ogre::Vector3 RoR::Terrain::getMaxTerrainSize()
{
    if (!m_geometry_manager)
        return Vector3::ZERO;
    return m_geometry_manager->getMaxTerrainSize();
}

float RoR::Terrain::getHeightAt(float x, float z)
{
    const float y = m_geometry_manager->getHeightAt(x, z), h = this->GetPavedHeight(x, z);
    return h > y && h < y + 1.5f ? h : y;
}

// ---- Rig It: sidewalks and lots ------------------------------------------------------------------
// Drawn as part of the towns, up to a curb's height above the land. As collision meshes they would take
// more memory than all the roads, so they are a table: "RITG", count, how many of those carry tires too,
// then per piece four corners (x y z). The rest are porches: for feet only.
static uint32_t s_paved_for_tires = 0;
void RoR::Terrain::LoadPavedGround()
{
    if (!Ogre::ResourceGroupManager::getSingleton().resourceExists(this->getTerrainFileResourceGroup(), "rigit_ground.bin")) return;
    Ogre::DataStreamPtr f = Ogre::ResourceGroupManager::getSingleton().openResource("rigit_ground.bin", this->getTerrainFileResourceGroup());
    char tag[4]; uint32_t n = 0; f->read(tag, 4); f->read(&n, 4); f->read(&s_paved_for_tires, 4);
    if (std::memcmp(tag, "RITG", 4) != 0 || n > 4000000u) { LOG("[RigIt] rigit_ground.bin is not what it should be"); return; }
    std::vector<float> d(n * 12); f->read(d.data(), d.size() * sizeof(float));
    const float side = std::max(this->getMaxTerrainSize().x, this->getMaxTerrainSize().z); m_paved_side = (int)(side / 128.f) + 1;
    m_paved.resize(n); m_paved_blocks.assign(m_paved_side * m_paved_side, {});
    std::vector<std::pair<uint32_t, uint32_t>> in; in.reserve(n * 4); // cell number, quad
    for (uint32_t k = 0; k < n; k++)
    {
        const float* v = &d[k * 12]; PavedQuad& q = m_paved[k]; float turn = 0.f;
        for (int i = 0; i < 4; i++) { const int j = (i + 1) % 4; turn += (v[i * 3] - v[0]) * (v[j * 3 + 2] - v[2]) - (v[j * 3] - v[0]) * (v[i * 3 + 2] - v[2]); } // from its first corner: 20 km out a float is too coarse for the products
        for (int i = 0; i < 4; i++) { const float* c = v + 3 * (turn > 0 ? i : 3 - i); q.x[i] = c[0]; q.z[i] = c[2]; }
        q.cx = (v[0] + v[3] + v[6] + v[9]) / 4; q.y = (v[1] + v[4] + v[7] + v[10]) / 4; q.cz = (v[2] + v[5] + v[8] + v[11]) / 4;
        const Ogre::Vector3 a(v[6] - v[0], v[7] - v[1], v[8] - v[2]), b(v[9] - v[3], v[10] - v[4], v[11] - v[5]); Ogre::Vector3 m = a.crossProduct(b); if (m.y < 0) m = -m;
        q.gx = m.y > 1e-4f ? -m.x / m.y : 0.f; q.gz = m.y > 1e-4f ? -m.z / m.y : 0.f;
        const int x0 = (int)(std::min({v[0], v[3], v[6], v[9]}) / 8.f), x1 = (int)(std::max({v[0], v[3], v[6], v[9]}) / 8.f), z0 = (int)(std::min({v[2], v[5], v[8], v[11]}) / 8.f), z1 = (int)(std::max({v[2], v[5], v[8], v[11]}) / 8.f);
        for (int x = std::max(0, x0); x <= std::min(x1, m_paved_side * 16 - 1); x++)
            for (int z = std::max(0, z0); z <= std::min(z1, m_paved_side * 16 - 1); z++)
            {
                bool out = false; // the whole cell on the outer side of one edge
                for (int i = 0; i < 4 && !out; i++)
                {
                    const int j = (i + 1) % 4; const float ex = q.x[j] - q.x[i], ez = q.z[j] - q.z[i];
                    const float px = x * 8.f + (ez < 0 ? 8.f : 0.f), pz = z * 8.f + (ex > 0 ? 8.f : 0.f); out = ex * (pz - q.z[i]) - ez * (px - q.x[i]) < 0;
                }
                if (!out) in.push_back({(uint32_t)((z / 16 * m_paved_side + x / 16) * 256 + (z % 16) * 16 + x % 16), k});
            }
    }
    std::sort(in.begin(), in.end()); m_paved_list.resize(in.size());
    for (uint32_t i = 0; i < in.size(); i++)
    {
        std::vector<PavedCell>& b = m_paved_blocks[in[i].first / 256]; if (b.empty()) b.resize(256);
        PavedCell& c = b[in[i].first % 256]; if (c.count == 0) c.first = i; c.count++; m_paved_list[i] = in[i].second;
        const PavedQuad& q = m_paved[in[i].second]; for (int j = 0; j < 4; j++) c.top = std::max(c.top, q.y + q.gx * (q.x[j] - q.cx) + q.gz * (q.z[j] - q.cz));
    }
    LOG(fmt::format("[RigIt] {} pieces of sidewalk and paving, {} entries", n, in.size()));
}

float RoR::Terrain::GetPavedHeight(float x, float z, Ogre::Vector3* normal, float above) const
{
    float best = -1e9f; const float size = m_paved_side * 128.f; if (m_paved.empty() || !(x >= 0.f && z >= 0.f && x < size && z < size)) return best; // also when x is not a number
    const int i = (int)(x * 0.125f), j = (int)(z * 0.125f); if ((unsigned)i >= (unsigned)m_paved_side * 16u || (unsigned)j >= (unsigned)m_paved_side * 16u) return best; // the compiler drops checks for "not a number", this one holds
    const std::vector<PavedCell>& b = m_paved_blocks[(j >> 4) * m_paved_side + (i >> 4)]; if (b.empty()) return best;
    const PavedCell& c = b[(j & 15) * 16 + (i & 15)]; if (c.count == 0 || c.top < above) return best;
    for (uint32_t k = c.first; k < c.first + c.count; k++)
    {
        if (above > -1e8f && m_paved_list[k] >= s_paved_for_tires) continue; // only what falls asks with a height of its own
        const PavedQuad& q = m_paved[m_paved_list[k]]; const float y = q.y + q.gx * (x - q.cx) + q.gz * (z - q.cz); if (y <= best || y < above) continue;
        bool in = true; for (int e = 0; e < 4 && in; e++) { const int f = (e + 1) & 3; in = (q.x[f] - q.x[e]) * (z - q.z[e]) - (q.z[f] - q.z[e]) * (x - q.x[e]) >= 0.f; }
        if (!in) continue;
        best = y; if (normal) *normal = Ogre::Vector3(-q.gx, 1.f, -q.gz).normalisedCopy();
    }
    return best;
}

// ---- Rig It tunnels ----------------------------------------------------------------------------
// <terrain>.tunnels lists tunnel bores, one straight piece per line:
//   tunnel x0 y0 z0 x1 y1 z1 halfwidth height      (road surface at the ends, metres)
//   hole cx cz dirx dirz halflen halfwidth ymin ymax (terrain cut-out at a portal mouth)
std::vector<Ogre::Vector4> RoR::Terrain::s_tunnel_holes;
Ogre::Vector3 RoR::Terrain::s_holes_origin_offset = Ogre::Vector3::ZERO;

static inline int64_t TunnelCellKey(int i, int j) { return ((int64_t)i << 32) ^ (uint32_t)j; }
static const float TUNNEL_CELL = 64.f;

void RoR::Terrain::LoadTunnels()
{
    m_tunnels.clear(); m_tunnel_grid.clear(); s_tunnel_holes.clear();
    std::string name = m_def->ogre_ter_conf_filename;
    size_t dot = name.rfind('.'); if (dot != std::string::npos) name = name.substr(0, dot);
    name += ".tunnels";
    Ogre::DataStreamPtr ds;
    try
    {
        if (!Ogre::ResourceGroupManager::getSingleton().resourceExists(this->getTerrainFileResourceGroup(), name))
            return;
        ds = Ogre::ResourceGroupManager::getSingleton().openResource(name, this->getTerrainFileResourceGroup());
    }
    catch (...) { return; }
    while (!ds->eof())
    {
        std::string line = ds->getLine();
        char kind[16] = {};
        float v[8];
        if (sscanf(line.c_str(), "%15s %f %f %f %f %f %f %f %f", kind, &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7]) != 9)
            continue;
        if (strcmp(kind, "tunnel") == 0)
        {
            TunnelSeg seg{ Ogre::Vector3(v[0], v[1], v[2]), Ogre::Vector3(v[3], v[4], v[5]), v[6], v[7] };
            int idx = (int)m_tunnels.size(); m_tunnels.push_back(seg);
            float r = seg.hw + 2.f;
            int i0 = (int)floorf((std::min(seg.a.x, seg.b.x) - r) / TUNNEL_CELL), i1 = (int)floorf((std::max(seg.a.x, seg.b.x) + r) / TUNNEL_CELL);
            int j0 = (int)floorf((std::min(seg.a.z, seg.b.z) - r) / TUNNEL_CELL), j1 = (int)floorf((std::max(seg.a.z, seg.b.z) + r) / TUNNEL_CELL);
            for (int i = i0; i <= i1; i++) for (int j = j0; j <= j1; j++)
                m_tunnel_grid[TunnelCellKey(i, j)].push_back(idx);
        }
        else if (strcmp(kind, "hole") == 0)
        {
            s_tunnel_holes.push_back(Ogre::Vector4(v[0], v[1], v[2], v[3]));
            s_tunnel_holes.push_back(Ogre::Vector4(v[4], v[5], v[6], v[7]));
        }
    }
    RoR::LogFormat("[RoR|Terrain] Rig It tunnels: %d bore pieces, %d portal holes", (int)m_tunnels.size(), (int)s_tunnel_holes.size() / 2);
}

bool RoR::Terrain::IsInTunnel(Ogre::Vector3 const& p) const
{
    if (m_tunnels.empty()) return false;
    auto it = m_tunnel_grid.find(TunnelCellKey((int)floorf(p.x / TUNNEL_CELL), (int)floorf(p.z / TUNNEL_CELL)));
    if (it == m_tunnel_grid.end()) return false;
    for (int idx : it->second)
    {
        const TunnelSeg& s = m_tunnels[idx];
        float dx = s.b.x - s.a.x, dz = s.b.z - s.a.z, L2 = dx*dx + dz*dz + 1e-6f;
        float t = ((p.x - s.a.x)*dx + (p.z - s.a.z)*dz) / L2;
        const float over = 1.5f / sqrtf(L2); if (t < -over || t > 1.f + over) continue;      // the pieces overlap: in a bend there would be a wedge of mountain between them
        float ex = p.x - (s.a.x + t*dx), ez = p.z - (s.a.z + t*dz);
        if (ex*ex + ez*ez > s.hw*s.hw) continue;
        float y = s.a.y + t*(s.b.y - s.a.y);
        if (p.y > y - 3.f && p.y < y + s.height) return true;
    }
    return false;
}

float RoR::Terrain::getGroundHeightAt(Ogre::Vector3 const& p)
{
    if (this->IsInTunnel(p)) return -10000.f;
    const float y = m_geometry_manager->getHeightAt(p.x, p.z), h = this->GetPavedHeight(p.x, p.z);
    return h > y && h < y + 1.5f ? h : y;
}

Ogre::Vector3 RoR::Terrain::GetNormalAt(float x, float y, float z)
{
    return m_geometry_manager->getNormalAt(x, y, z);
}

SkyManager* RoR::Terrain::getSkyManager()
{
    return m_sky_manager;
}

bool RoR::Terrain::isFlat()
{
    if (m_disposed)
        return false;
    else
        return m_geometry_manager->isFlat();
}

void RoR::Terrain::LoadTelepoints()
{
    if (m_object_manager)
        m_object_manager->LoadTelepoints();
}

void RoR::Terrain::LoadPredefinedActors()
{
    if (m_object_manager)
        m_object_manager->LoadPredefinedActors();
}

bool RoR::Terrain::HasPredefinedActors()
{
    if (m_object_manager)
        return m_object_manager->HasPredefinedActors();
    return false;
}

ProceduralManagerPtr RoR::Terrain::getProceduralManager()
{
    return m_object_manager->getProceduralManager();
}

std::string RoR::Terrain::getTerrainFileName()
{
    return m_cache_entry->fname;
}

std::string RoR::Terrain::getTerrainFileResourceGroup()
{
    return m_cache_entry->resource_group;
}

void RoR::Terrain::addSurveyMapEntity(const std::string& type, const std::string& filename, const std::string& resource_group, const std::string& caption, const Ogre::Vector3& pos, float angle, int id)
{
    m_object_manager->m_map_entities.push_back(SurveyMapEntity(type, caption, filename, resource_group, pos, Ogre::Radian(angle), id));
}

void RoR::Terrain::delSurveyMapEntities(int id)
{
    EraseIf(m_object_manager->m_map_entities, [id](const SurveyMapEntity& e) { return e.id == id; });
}

SurveyMapEntityVec& RoR::Terrain::getSurveyMapEntities()
{
    return m_object_manager->m_map_entities;
}

Terrn2DocumentPtr RoR::Terrain::GetDef() { return m_def; }

std::string   RoR::Terrain::getTerrainName() const { return m_def->name; }

std::string   RoR::Terrain::getGUID() const { return m_def->guid; }

int           RoR::Terrain::getVersion() const { return m_def->version; }

CacheEntryPtr RoR::Terrain::getCacheEntry() { return m_cache_entry; }

Ogre::Vector3 RoR::Terrain::getSpawnPos() { return m_def->start_position; }

Ogre::Degree RoR::Terrain::getSpawnRot() { return m_def->start_rotation; }

float         RoR::Terrain::getWaterHeight() const { return m_def->water_height; }
