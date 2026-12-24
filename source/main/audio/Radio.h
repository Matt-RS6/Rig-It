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
/// The radio on the dash. It plays internet stations (MP3 streams) from a list the player keeps in the settings. Every link is tried when
/// it is added: a second of music has to come out of it. A stream runs in its own thread, so a slow server never holds up the game.

#pragma once

#include <memory>
#include <string>
#include <vector>

namespace RoR {

struct RadioStream; // Radio.cpp

class Radio
{
public:
    enum State { UNKNOWN, CHECKING, WORKS, BROKEN };
    struct Station { std::string name, url, note; State state = UNKNOWN; std::shared_ptr<RadioStream> probe; };

    static Radio&         Get();
    std::vector<Station>& GetStations() { this->Load(); return m_stations; }
    void                  Save();
    void                  Check(size_t i);                       //!< Listens in for a moment. The answer comes later, in `state` and `note`
    void                  Tune(std::string const& url);          //!< "" = off
    std::string const&    GetTuned() const { return m_url; }
    void                  SetSound(float gain, float muffled)    { m_gain = gain; m_muffled = muffled; } //!< 0..1 each; muffled = heard through a closed door
    std::string           GetSong();                             //!< What the station says is on, or how the connection is doing
    void                  Update();                              //!< Every frame, main thread
    void                  Shutdown();

private:
    void                  Load();
    void                  Silence();

    std::vector<Station>  m_stations;
    bool                  m_loaded = false;
    std::string           m_url;
    std::shared_ptr<RadioStream> m_stream;
    float                 m_gain = 0.f, m_muffled = 0.f, m_low[2] = {0.f, 0.f}, m_retry = 0.f;
    unsigned int          m_source = 0; std::vector<unsigned int> m_free, m_all; bool m_ready = false, m_failed = false;
    double                m_last = 0.0;
};

} // namespace RoR
