/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2018 Petr Ohlidal

    For more information, see http://www.rigsofrods.org/

    Rigs of Rods is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.

    Rigs of Rods is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with Rigs of Rods. If not, see <http://www.gnu.org/licenses/>.
*/

#ifdef USE_CAELUM

#include "SkyManager.h"

#include "Actor.h"
#include "AppContext.h"
#include "CameraManager.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "Terrain.h"
#include "TerrainGeometryManager.h"

#include <Caelum.h>

using namespace RoR;

SkyManager::SkyManager() : m_caelum_system(nullptr), m_last_clock(0.0)
{
    // Initialise CaelumSystem.
    m_caelum_system = new Caelum::CaelumSystem(
        RoR::App::GetAppContext()->GetOgreRoot(),
        App::GetGfxScene()->GetSceneManager(),
        Caelum::CaelumSystem::CAELUM_COMPONENTS_DEFAULT
    );

    m_caelum_system->attachViewport(RoR::App::GetAppContext()->GetViewport());

    // Register caelum as a listener.
    RoR::App::GetAppContext()->GetRenderWindow()->addListener(m_caelum_system);
    RoR::App::GetAppContext()->GetOgreRoot()->addFrameListener(m_caelum_system);
}

SkyManager::~SkyManager()
{
    RoR::App::GetAppContext()->GetRenderWindow()->removeListener(m_caelum_system);
    m_caelum_system->shutdown(false);
    m_caelum_system = nullptr;
}

void SkyManager::NotifySkyCameraChanged(Ogre::Camera* cam)
{
    if (m_caelum_system)
        m_caelum_system->notifyCameraChanged(cam);
}

void SkyManager::DetectSkyUpdate()
{
    if (!m_caelum_system || !App::GetGameContext()->GetTerrain())
    {
        return;
    }

    Caelum::LongReal c = m_caelum_system->getUniversalClock()->getJulianDay();

    if (c - m_last_clock > 0.02f) // Rig It: about every half hour of game time, it is slow work for a map this size
    {
        TerrainGeometryManager* gm = App::GetGameContext()->GetTerrain()->getGeometryManager();
        if (gm)
            gm->updateLightMap();
        m_last_clock = c;
    }

}

void SkyManager::SetHour(float hour)
{
    // Rig It: always early summer, so the sun gets high and the days are long
    m_caelum_system->setJulianDay(Caelum::Astronomy::getJulianDayFromGregorianDateTime(1993, 6, 14, 0, 0, 0.0) + hour / 24.0);
    m_last_clock = 0.0; // light the land anew
}

float SkyManager::GetHour()
{
    const double d = m_caelum_system->getJulianDay() + 0.5; // julian days begin at noon
    return static_cast<float>((d - std::floor(d)) * 24.0);
}

void SkyManager::SetHaze(float start, float end)
{
    if (!m_caelum_system) return;
    if (end <= 0.f)
    {
        m_caelum_system->setManageSceneFog(Ogre::FOG_EXP2); m_caelum_system->setManageSceneFogStart(900.f); m_caelum_system->setManageSceneFogEnd(1000.f); // as Caelum has them
        m_caelum_system->setSceneFogDensityMultiplier(0.000055f); return;
    }
    // our shaders take density * (depth - start) / (end - start), so the density has to come out as 1 whatever the hour of the day makes of it
    const float day = std::max(.05f, (float)m_caelum_system->getFogDensity(0.f, m_caelum_system->getSunDirection(m_caelum_system->getJulianDay())));
    m_caelum_system->setManageSceneFog(Ogre::FOG_LINEAR); m_caelum_system->setManageSceneFogStart(start); m_caelum_system->setManageSceneFogEnd(end); m_caelum_system->setSceneFogDensityMultiplier(1.f / day);
}

void SkyManager::UpdateAmbient()
{
    // Rig It: light from the open sky, by the height of the sun. A fixed 0.3 left every shaded side nearly black at noon.
    if (!m_caelum_system || !m_caelum_system->getSun())
        return;
    const float height = -m_caelum_system->getSun()->getMainLight()->getDerivedDirection().normalisedCopy().y;
    float t = Ogre::Math::Clamp((height + 0.12f) / 0.42f, 0.f, 1.f);
    t = t * t * (3.f - 2.f * t);
    const Ogre::ColourValue night(0.165f, 0.180f, 0.230f), day(0.56f, 0.59f, 0.64f);
    App::GetGfxScene()->GetSceneManager()->setAmbientLight(night * (1.f - t) + day * t);
}

void SkyManager::LoadCaelumScript(std::string script, int fogStart, int fogEnd)
{
    // load the caelum config
    try
    {
        Caelum::CaelumPlugin::getSingleton().loadCaelumSystemFromScript(m_caelum_system, script);

        // overwrite some settings
#ifdef CAELUM_VERSION_SEC
        // important: overwrite fog settings if not using infinite farclip
        if (fogStart != -1 && fogEnd != -1 && fogStart < fogEnd)
        {
            // setting farclip (hacky)
            App::GetCameraManager()->GetCamera()->setFarClipDistance(fogEnd / 0.8);
            // custom boundaries
            m_caelum_system->setManageSceneFog(Ogre::FOG_LINEAR);
            m_caelum_system->setManageSceneFogStart(fogStart);
            m_caelum_system->setManageSceneFogEnd(fogEnd);
        }
        else if (App::GetCameraManager()->GetCamera()->getFarClipDistance() > 0)
        {
            if (fogStart != -1 && fogEnd != -1)
            {
                LOG("CaelumFogStart must be smaller then CaelumFogEnd. Ignoring boundaries.");
            }
            else if (fogStart != -1 || fogEnd != -1)
            {
                LOG("You always need to define both boundaries (CaelumFogStart AND CaelumFogEnd). Ignoring boundaries.");
            }
            // non infinite farclip
            float farclip = App::GetCameraManager()->GetCamera()->getFarClipDistance();
            m_caelum_system->setManageSceneFog(Ogre::FOG_LINEAR);
            m_caelum_system->setManageSceneFogStart(farclip * 0.7);
            m_caelum_system->setManageSceneFogEnd(farclip * 0.9);
        }
        else
        {
            // Rig It: only the haze of the distance, so far mountains look far
            m_caelum_system->setManageSceneFog(Ogre::FOG_EXP2);
            m_caelum_system->setSceneFogDensityMultiplier(0.000055f);
        }
#else
#error please use a recent Caelum version, see http://www.rigsofrods.org/wiki/pages/Compiling_3rd_party_libraries#Caelum
#endif // CAELUM_VERSION
        m_caelum_system->setSceneFogColourMultiplier(Ogre::ColourValue(0.92f, 0.92f, 0.92f)); // the colour of the sky low down
        if (getenv("RIGIT_NO_FOG")) m_caelum_system->setManageSceneFog(Ogre::FOG_NONE); // for test pictures
        // now optimize the moon a bit
        if (m_caelum_system->getMoon())
        {
            m_caelum_system->getMoon()->setAutoDisable(true);
            //m_caelum_system->getMoon()->setAutoDisableThreshold(1);
            m_caelum_system->getMoon()->setForceDisable(true);
            m_caelum_system->getMoon()->getMainLight()->setCastShadows(false);
        }

        if (m_caelum_system->getCloudSystem()) for (int i = 0; i < m_caelum_system->getCloudSystem()->getLayerCount(); i++) m_caelum_system->getCloudSystem()->getLayer(i)->setCloudBlendTime(3600.f * 24.f * 30.f); // Rig It: they drift. Going over into other shapes within the hour, they all thinned out and came back
        m_caelum_system->setManageAmbientLight(false); // Rig It: UpdateAmbient() does it, without the deep blue floor
        m_caelum_system->setEnsureSingleShadowSource(true);
        m_caelum_system->setEnsureSingleLightSource(true);

        // enforcing update, so shadows are set correctly before creating the terrain
        m_caelum_system->updateSubcomponents(0.1);
    }
    catch (Ogre::Exception& e)
    {
        RoR::LogFormat("[RoR] Exception while loading sky script: %s", e.getFullDescription().c_str());
    }
    Ogre::Vector3 lightsrc = m_caelum_system->getSun()->getMainLight()->getDirection();
    m_caelum_system->getSun()->getMainLight()->setDirection(lightsrc.normalisedCopy());
}

void SkyManager::SetSkyTimeFactor(float factor)
{
    m_caelum_system->getUniversalClock()->setTimeScale(factor);
}

Ogre::Light* SkyManager::GetSkyMainLight()
{
    if (m_caelum_system && m_caelum_system->getSun())
    {
        return m_caelum_system->getSun()->getMainLight();
    }
    return nullptr;
}

float SkyManager::GetSkyTimeFactor()
{
    return m_caelum_system->getUniversalClock()->getTimeScale();
}

std::string SkyManager::GetPrettyTime()
{
    int ignore;
    int hour;
    int minute;
    Caelum::LongReal second;
    Caelum::Astronomy::getGregorianDateTimeFromJulianDay(m_caelum_system->getJulianDay()
        , ignore, ignore, ignore, hour, minute, second);

    char buf[100];
    snprintf(buf, 100, "%02d:%02d:%02d", hour, minute, static_cast<int>(second));
    return buf;
}

#endif //USE_CAELUM
