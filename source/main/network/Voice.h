/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: talking to each other in co-op. The microphone is opened the first time you talk, never before, and closed when the game with your friends is over.
/// 16000 samples a second, four bits each (IMA ADPCM), 40 ms to a packet: about 8 KB a second while somebody talks, nothing while nobody does.
/// A voice comes from where that friend is and fades out over distance. With a CB (radio and antenna) on both ends it carries for miles, with a loudspeaker
/// under the hood it carries down the street; the scripts say who has what (rigit_cabin.as).

#pragma once

#include <OgreVector3.h>
#include <cstdint>
#include <deque>
#include <map>
#include <string>
#include <vector>

namespace RoR {

class Voice
{
public:
    enum Gear { AIR = 0, CB = 1, PA = 2 };                              //!< bits: what carries it besides the air
    ~Voice();
    void        SetTalk(bool held) { m_held = held; }                   //!< the key
    void        SetGear(int mine) { m_gear = mine; }                    //!< what you sit next to
    /// Every frame. talk: there is somebody to hear it. What comes out of `out` goes to the others
    void        Update(float dt, bool talk, std::vector<std::string>& out);
    void        Hear(int id, std::string const& packet);
    void        Place(int id, Ogre::Vector3 const& mouth);              //!< where that friend's mouth is
    void        Forget(int id);                                         //!< -1: all of them, and the microphone too
    bool        IsSending() const { return m_sending > 0.f; }
    float       GetLevel() const { return m_level; }                    //!< of the microphone, 0..1
    bool        HasNoMic() const { return m_no_mic; }
    int         Heard(int id) const;                                    //!< 0 = quiet, 1 = through the air, 2 = CB, 3 = loudspeaker

    static const int RATE = 16000, FRAME = 640;
private:
    struct Coder { int value = 0, index = 0; };
    struct Speaker { unsigned source = 0; std::vector<unsigned> free; std::deque<std::vector<int16_t>> wait; Ogre::Vector3 mouth = Ogre::Vector3::ZERO; bool placed = false, playing = false; int gear = 0, way = 0; float quiet = 9.f, lo = 0.f, hi = 0.f, gain = 0.f; unsigned noise = 1; };
    void        Listen(float dt, bool talk, std::vector<std::string>& out);
    void        Play(int id, Speaker& s, float dt);
    void        Close();
    void*       m_mic = nullptr; bool m_no_mic = false, m_held = false; float m_retry = 0.f, m_sending = 0.f, m_level = 0.f, m_gain = 4.f, m_hp = 0.f, m_was = 0.f; int m_gear = 0;
    std::vector<int16_t> m_heard; Coder m_coder;
    std::map<int, Speaker> m_speakers;
    double      m_test_at = 0.; std::vector<int16_t> m_test;
};

} // namespace RoR
