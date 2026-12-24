/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2025 Petr Ohlidal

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

#include "Wavefield.h"

#include "Actor.h"
#include "AppContext.h"
#include "CameraManager.h"
#include "GfxScene.h"
#include "PlatformUtils.h" // PathCombine
#include "Terrain.h"

#include <Ogre.h>

#include <algorithm>
#include <array>

using namespace RoR;

Wavefield::Wavefield(Vec3 terrn_size) :
    m_map_size(terrn_size)
{
    if (m_map_size.x < 1500 && m_map_size.z < 1500)
        m_waterplane_mesh_scale = 1.5f;

    if (this->IsBig()) // Rig It: a breeze from the southwest
    {
        for (auto const& t : { std::array<float, 3>{ 41.f, .38f, 42.f }, { 23.f, .27f, 66.f }, { 13.1f, .165f, 15.f }, { 8.3f, .095f, 88.f } })
        {
            WaveTrain w; w.wavelength = t[0]; w.amplitude = w.maxheight = t[1]; w.direction = t[2] * 0.0174533f; w.dir_sin = std::sin(w.direction); w.dir_cos = std::cos(w.direction); w.wavespeed = 1.25f * std::sqrt(t[0]); m_wavetrain_defs.push_back(w); m_max_ampl += t[1];
        }
        return;
    }

    char line[1024] = {};
    std::string filepath = PathCombine(RoR::App::sys_config_dir->getStr(), "wavefield.cfg");
    FILE* fd = fopen(filepath.c_str(), "r");
    if (fd)
    {
        while (!feof(fd))
        {
            int res = fscanf(fd, " %[^\n\r]", line);
            if (line[0] == ';')
                continue;
            float wl, amp, mx, dir;
            res = sscanf(line, "%f, %f, %f, %f", &wl, &amp, &mx, &dir);
            if (res < 4)
                continue;

            WaveTrain wavetrain;
            wavetrain.wavelength = wl;
            wavetrain.amplitude = amp;
            wavetrain.maxheight = mx;
            wavetrain.direction = dir / 57.0;
            wavetrain.dir_sin = sin(wavetrain.direction);
            wavetrain.dir_cos = cos(wavetrain.direction);

            m_wavetrain_defs.push_back(wavetrain);
        }
        fclose(fd);
    }
    for (size_t i = 0; i < m_wavetrain_defs.size(); i++)
    {
        m_wavetrain_defs[i].wavespeed = 1.25 * sqrt(m_wavetrain_defs[i].wavelength);
        m_max_ampl += m_wavetrain_defs[i].maxheight;
    }
}

float Wavefield::GetStaticWaterHeight()
{
    return m_water_height;
};

void Wavefield::SetStaticWaterHeight(float value)
{
    m_water_height = value;
}

void Wavefield::SetWavesHeight(float value)
{
    m_waves_height = value;
}

float Wavefield::CalcWavesHeight(Vec3 pos, float timeshift_sec)
{
    // no waves?
    if (!RoR::App::gfx_water_waves->getBool() || RoR::App::mp_state->getEnum<MpState>() == RoR::MpState::CONNECTED)
    {
        // constant height, sea is flat as pancake
        return m_water_height;
    }

    // uh, some upper limit?!
    if (pos.y > m_water_height + m_max_ampl)
        return m_water_height;

    const float time_sec = m_sim_time_counter + timeshift_sec;

    float waveheight = GetWaveHeight(pos);
    // we will store the result in this variable, init it with the default height
    float result = m_water_height;
    // now walk through all the wave trains. One 'train' is one sin/cos set that will generate once wave. All the trains together will sum up, so that they generate a 'rough' sea
    for (size_t i = 0; i < m_wavetrain_defs.size(); i++)
    {
        // calculate the amplitude that this wave will have. wavetrains[i].amplitude is read from the config
        // upper limit: prevent too big waves by setting an upper limit
        float amp = std::min(m_wavetrain_defs[i].amplitude * waveheight, m_wavetrain_defs[i].maxheight);
        // now the main thing:
        // calculate the sinus with the values of the config file and add it to the result
        result += amp * sin(Ogre::Math::TWO_PI * ((time_sec * m_wavetrain_defs[i].wavespeed + m_wavetrain_defs[i].dir_sin * pos.x + m_wavetrain_defs[i].dir_cos * pos.z) / m_wavetrain_defs[i].wavelength));
    }
    // return the summed up waves
    return result;
}

bool Wavefield::IsUnderWater(Vec3 pos)
{
    float waterheight = m_water_height;

    if (RoR::App::gfx_water_waves->getBool() && RoR::App::mp_state->getEnum<MpState>() == RoR::MpState::DISABLED)
    {
        float waveheight = GetWaveHeight(pos);

        if (pos.y > m_water_height + m_max_ampl * waveheight || pos.y > m_water_height + m_max_ampl)
            return false;

        waterheight = CalcWavesHeight(pos);
    }

    return pos.y < waterheight;
}

Vec3 Wavefield::CalcWavesVelocity(Vec3 pos, float timeshift_sec)
{
    if (!RoR::App::gfx_water_waves->getBool() || RoR::App::mp_state->getEnum<MpState>() == RoR::MpState::CONNECTED)
        return Vec3();

    float waveheight = GetWaveHeight(pos);

    if (pos.y > m_water_height + m_max_ampl)
        return Vec3();

    Vec3 result;

    const float time_sec = m_sim_time_counter + timeshift_sec;

    for (size_t i = 0; i < m_wavetrain_defs.size(); i++)
    {
        float amp = std::min(m_wavetrain_defs[i].amplitude * waveheight, m_wavetrain_defs[i].maxheight);
        float speed = Ogre::Math::TWO_PI * amp / (m_wavetrain_defs[i].wavelength / m_wavetrain_defs[i].wavespeed);
        float coeff = Ogre::Math::TWO_PI * (time_sec * m_wavetrain_defs[i].wavespeed + m_wavetrain_defs[i].dir_sin * pos.x + m_wavetrain_defs[i].dir_cos * pos.z) / m_wavetrain_defs[i].wavelength;
        result.y += speed * cos(coeff);
        result += Vec3(m_wavetrain_defs[i].dir_sin, 0, m_wavetrain_defs[i].dir_cos) * speed * sin(coeff);
    }

    return result;
}

void Wavefield::FrameStepWaveField(float dt)
{
    m_sim_time_counter += dt;
}

float Wavefield::GetWaveHeight(Vec3 pos)
{
    if (this->IsBig()) // Rig It
    {
        if (m_open.empty()) return 0.2f; const float cell = m_map_size.x / SHORE, u = Ogre::Math::Clamp(pos.x / cell - .5f, 0.f, SHORE - 1.01f), v = Ogre::Math::Clamp(pos.z / cell - .5f, 0.f, SHORE - 1.01f); const int i = (int)u, k = (int)v; const float a = u - i, b = v - k;
        const float o = (m_open[k * SHORE + i] * (1 - a) + m_open[k * SHORE + i + 1] * a) * (1 - b) + (m_open[(k + 1) * SHORE + i] * (1 - a) + m_open[(k + 1) * SHORE + i + 1] * a) * b;
        const float s = Ogre::Math::Clamp((o - .28f) / .42f, 0.f, 1.f), deep = Ogre::Math::Clamp((m_water_height - this->GroundAt(pos.x, pos.z)) / 3.f, .10f, 1.f); // they break on the beach
        return (.14f + .86f * s * s * (3.f - 2.f * s)) * deep;
    }
    // calculate how high the waves should be at this point
    //  (mapsize.x * m_waterplane_mesh_scale) / 2 = terrain width / 2
    //  (mapsize.z * m_waterplane_mesh_scale) / 2 = terrain height / 2
    // calculate distance to the center of the terrain and divide by 3.000.000
    float waveheight = (pos - Vec3((m_map_size.x * m_waterplane_mesh_scale) * 0.5, m_water_height, (m_map_size.z * m_waterplane_mesh_scale) * 0.5)).squaredLength() / 3000000.0;
    waveheight += m_waves_height;

    return waveheight;
}



void Wavefield::LearnShore(std::function<float(float, float)> height)
{
    m_ground = height; if (!this->IsBig()) return; const float cell = m_map_size.x / SHORE; std::vector<float> wet(SHORE * SHORE), tmp(SHORE * SHORE);
    for (int k = 0; k < SHORE; k++) for (int i = 0; i < SHORE; i++) wet[k * SHORE + i] = height((i + .5f) * cell, (k + .5f) * cell) < m_water_height ? 1.f : 0.f;
    // is there any within 900 m?
    const int R = std::max(1, (int)std::ceil(900.f / cell)); m_near.assign(SHORE * SHORE, 0); std::vector<char> row(SHORE * SHORE, 0);
    for (int k = 0; k < SHORE; k++) for (int i = 0; i < SHORE; i++) for (int d = -R; d <= R && !row[k * SHORE + i]; d++) { const int q = i + d; row[k * SHORE + i] = q < 0 || q >= SHORE || wet[k * SHORE + q] > 0.f; }
    for (int k = 0; k < SHORE; k++) for (int i = 0; i < SHORE; i++) for (int d = -R; d <= R && !m_near[k * SHORE + i]; d++) { const int q = k + d; m_near[k * SHORE + i] = q < 0 || q >= SHORE || row[q * SHORE + i]; }
    // open: how much of the mile around is water; beyond the map it all is
    const int B = std::max(1, (int)std::lround(620.f / cell));
    for (int pass = 0; pass < 2; pass++)
    {
        for (int k = 0; k < SHORE; k++) for (int i = 0; i < SHORE; i++) { float s = 0.f; for (int d = -B; d <= B; d++) { const int q = i + d; s += q < 0 || q >= SHORE ? 1.f : wet[k * SHORE + q]; } tmp[k * SHORE + i] = s / (2 * B + 1); }
        for (int k = 0; k < SHORE; k++) for (int i = 0; i < SHORE; i++) { float s = 0.f; for (int d = -B; d <= B; d++) { const int q = k + d; s += q < 0 || q >= SHORE ? 1.f : tmp[q * SHORE + i]; } wet[k * SHORE + i] = s / (2 * B + 1); }
    }
    m_open = std::move(wet);
}

bool Wavefield::WaterNear(float x, float z) const
{
    if (m_near.empty()) return true; const float cell = m_map_size.x / SHORE; const int i = (int)std::floor(x / cell), k = (int)std::floor(z / cell); return i < 0 || k < 0 || i >= SHORE || k >= SHORE || m_near[k * SHORE + i];
}

std::vector<Wavefield::Train> Wavefield::GetTrains() const
{
    std::vector<Train> o; for (WaveTrain const& w : m_wavetrain_defs) o.push_back({ w.amplitude, w.wavelength, w.wavespeed, w.dir_sin, w.dir_cos }); return o;
}
