/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "Voice.h"

#include "Application.h"
#include "CameraManager.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>

#ifdef USE_OPENAL
#   include <AL/al.h>
#   include <AL/alc.h>
#endif

using namespace Ogre;
using namespace RoR;

// ---------------------------------------------------------------- four bits a sample (IMA ADPCM)

static const int STEP[89] = { 7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767 };
static const int NEXT[16] = { -1,-1,-1,-1,2,4,6,8,-1,-1,-1,-1,2,4,6,8 };
static inline int Unpack(int& value, int& index, int code)
{
    const int step = STEP[index]; int d = step >> 3; if (code & 4) d += step; if (code & 2) d += step >> 1; if (code & 1) d += step >> 2;
    value = std::max(-32768, std::min(32767, code & 8 ? value - d : value + d)); index = std::max(0, std::min(88, index + NEXT[code])); return value;
}
static inline int Pack(int& value, int& index, int sample)
{
    int d = sample - value, code = 0; if (d < 0) { code = 8; d = -d; } int step = STEP[index]; if (d >= step) { code |= 4; d -= step; } step >>= 1; if (d >= step) { code |= 2; d -= step; } step >>= 1; if (d >= step) code |= 1;
    Unpack(value, index, code); return code;
}

Voice::~Voice() { this->Forget(-1); }

void Voice::Close()
{
#ifdef USE_OPENAL
    if (m_mic) { alcCaptureStop((ALCdevice*)m_mic); alcCaptureCloseDevice((ALCdevice*)m_mic); }
#endif
    m_mic = nullptr; m_heard.clear(); m_sending = m_level = 0.f; m_no_mic = false; m_retry = 0.f;
}

/// The microphone: louder if it is quiet, without the rumble below a voice, and only while you talk
void Voice::Listen(float dt, bool talk, std::vector<std::string>& out)
{
    static const char* test = std::getenv("RIGIT_VOICE");                // a test without a microphone: a raw file, 16 bit, 16000 Hz, heard over and over
    const int mode = App::rigit_voice->getInt(); const bool open = mode == 2, want = talk && mode > 0 && (open || m_held || m_sending > 0.f || test); m_retry -= dt; m_sending = std::max(0.f, m_sending - dt);
    if (!talk || mode == 0) { if (m_mic) this->Close(); return; }
#ifdef USE_OPENAL
    if (want && !m_mic && !test && m_retry <= 0.f)
    {
        m_retry = 10.f; m_mic = alcCaptureOpenDevice(nullptr, RATE, AL_FORMAT_MONO16, RATE / 2); m_no_mic = !m_mic || alcGetError((ALCdevice*)m_mic) != ALC_NO_ERROR;
        if (m_no_mic) { LOG("[RigIt|Voice] no microphone"); if (m_mic) { alcCaptureCloseDevice((ALCdevice*)m_mic); m_mic = nullptr; } } else { alcCaptureStart((ALCdevice*)m_mic); LOG("[RigIt|Voice] microphone on"); }
    }
    if (m_mic) { ALCint n = 0; alcGetIntegerv((ALCdevice*)m_mic, ALC_CAPTURE_SAMPLES, 1, &n); if (n > 0) { const size_t at = m_heard.size(); m_heard.resize(at + n); alcCaptureSamples((ALCdevice*)m_mic, &m_heard[at], n); } }
#endif
    if (test)
    {
        if (m_test.empty()) { std::ifstream f(test, std::ios::binary); std::string b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); m_test.resize(std::max<size_t>(b.size() / 2, 1)); std::memcpy(m_test.data(), b.data(), b.size() / 2 * 2); }
        const double to = m_test_at + std::min(dt, .25f) * RATE; for (long long i = (long long)m_test_at; i < (long long)to; i++) m_heard.push_back(m_test[(size_t)(i % (long long)m_test.size())]); m_test_at = to;
    }
    if (m_heard.size() > (size_t)FRAME * 12) m_heard.erase(m_heard.begin(), m_heard.end() - FRAME * 4);      // the game stood still for a while: what was said then is old
    size_t at = 0; for (; m_heard.size() - at >= (size_t)FRAME; at += FRAME)
    {
        int16_t* s = &m_heard[at]; float top = 0.f, sum = 0.f; float x[FRAME];
        for (int i = 0; i < FRAME; i++) { const float v = s[i] / 32768.f; m_hp = .965f * (m_hp + v - m_was); m_was = v; x[i] = m_hp; top = std::max(top, std::abs(m_hp)); sum += m_hp * m_hp; }
        const float loud = std::sqrt(sum / FRAME); m_level += (std::min(1.f, loud * m_gain * 3.f) - m_level) * .5f; const bool says = loud > .0045f; if (says) { const float g = Math::Clamp(.55f / std::max(top, .02f), 1.f, 14.f); m_gain += (g - m_gain) * (g < m_gain ? .5f : .04f); }
        if (m_held || (open && says) || test) m_sending = open ? .45f : .12f; if (m_sending <= 0.f) continue;
        std::string p(4, '\0'); p[0] = (char)m_gear; p[1] = (char)m_coder.index; const int16_t v0 = (int16_t)m_coder.value; std::memcpy(&p[2], &v0, 2); p.reserve(4 + FRAME / 2);
        for (int i = 0; i < FRAME; i += 2) { int c[2]; for (int k = 0; k < 2; k++) { const float y = std::tanh(x[i + k] * m_gain * 1.1f); c[k] = Pack(m_coder.value, m_coder.index, (int)(y * 30000.f)); } p += (char)(c[0] | c[1] << 4); }
        out.push_back(p);
    }
    m_heard.erase(m_heard.begin(), m_heard.begin() + at);
}

void Voice::Hear(int id, std::string const& p)
{
    if (p.size() != 4 + FRAME / 2 || App::rigit_voice->getInt() == 0) return; Speaker& s = m_speakers[id]; s.quiet = 0.f; s.gear = p[0] & 3; int index = std::max(0, std::min(88, (int)(unsigned char)p[1])); int16_t v0; std::memcpy(&v0, &p[2], 2); int value = v0;
    std::vector<int16_t> f(FRAME); for (int i = 0; i < FRAME / 2; i++) { const int b = (unsigned char)p[4 + i]; f[i * 2] = (int16_t)Unpack(value, index, b & 15); f[i * 2 + 1] = (int16_t)Unpack(value, index, b >> 4); }
    s.wait.push_back(std::move(f)); while (s.wait.size() > 14) s.wait.pop_front();      // more than half a second behind: skip ahead
}

void Voice::Place(int id, Vector3 const& mouth) { auto i = m_speakers.find(id); if (i == m_speakers.end()) return; i->second.mouth = mouth; i->second.placed = true; }
int Voice::Heard(int id) const { auto i = m_speakers.find(id); return i == m_speakers.end() || !i->second.playing || i->second.quiet > .3f ? 0 : i->second.way; }

void Voice::Forget(int id)
{
    for (auto i = m_speakers.begin(); i != m_speakers.end();)
    {
        if (id >= 0 && i->first != id) { ++i; continue; }
#ifdef USE_OPENAL
        Speaker& s = i->second; if (s.source) { alSourceStop(s.source); alSourcei(s.source, AL_BUFFER, 0); alDeleteSources(1, &s.source); alDeleteBuffers((ALsizei)s.free.size(), s.free.data()); alGetError(); }
#endif
        i = m_speakers.erase(i);
    }
    if (id < 0) this->Close();
}

/// How a voice gets here: through the air up to 50 yards, over a loudspeaker 200, over the radio as far as the antennas reach (three miles)
void Voice::Play(int id, Speaker& s, float dt)
{
#ifdef USE_OPENAL
    s.quiet += dt; const Vector3 ear = App::GetCameraManager()->GetCameraNode() ? App::GetCameraManager()->GetCameraNode()->getPosition() : Vector3::ZERO; const float d = s.placed ? ear.distance(s.mouth) : 0.f;
    auto reach = [d](float full, float far_) { return d <= full ? 1.f : d >= far_ ? 0.f : full / d * (1.f - (d - full) / (far_ - full)); };
    const float air = reach(3.f, 46.f), pa = s.gear & PA ? reach(14.f, 183.f) * .9f : 0.f, cb = (s.gear & CB) && (m_gear & CB) && d < 4830.f ? .55f : 0.f; float want = std::max(air, std::max(pa, cb)); s.way = want <= 0.f ? 0 : want == air ? 1 : want == cb ? 2 : 3;
    s.gain += (want - s.gain) * std::min(1.f, dt * 8.f);
    if (!s.source)
    {
        if (s.wait.empty()) return; alGetError(); ALuint q = 0; alGenSources(1, &q); if (alGetError() != AL_NO_ERROR) { s.wait.clear(); return; } s.source = q; s.free.resize(8); alGenBuffers(8, s.free.data());
        alSourcef(q, AL_ROLLOFF_FACTOR, 0.f); alSourcei(q, AL_LOOPING, AL_FALSE); alSourcef(q, AL_PITCH, 1.f);
    }
    ALint done = 0; alGetSourcei(s.source, AL_BUFFERS_PROCESSED, &done); while (done-- > 0) { ALuint b = 0; alSourceUnqueueBuffers(s.source, 1, &b); if (b) s.free.push_back(b); }
    ALint state = 0; alGetSourcei(s.source, AL_SOURCE_STATE, &state); s.playing = state == AL_PLAYING;
    if (!s.playing && s.wait.size() < 3 && s.quiet < .2f) return;       // a little in hand before it starts, so it doesn't stutter
    while (!s.wait.empty() && !s.free.empty())
    {
        std::vector<int16_t>& f = s.wait.front();
        if (s.way >= 2) for (int16_t& v : f)                             // a small speaker: no lows, no highs, a bit too loud. The radio hisses
        {
            const float lo = s.way == 2 ? .13f : .16f, hi = s.way == 2 ? .52f : .75f; float x = v / 32768.f; s.lo += (x - s.lo) * lo; x -= s.lo; s.hi += (x - s.hi) * hi; x = std::tanh(s.hi * (s.way == 2 ? 3.4f : 4.2f)) * .72f;
            if (s.way == 2) { s.noise = s.noise * 1664525u + 1013904223u; x += ((s.noise >> 16) / 32768.f - 1.f) * .018f; } v = (int16_t)(Math::Clamp(x, -1.f, 1.f) * 32000.f);
        }
        const ALuint b = s.free.back(); s.free.pop_back(); alBufferData(b, AL_FORMAT_MONO16, f.data(), (ALsizei)(f.size() * 2), RATE); alSourceQueueBuffers(s.source, 1, &b); s.wait.pop_front();
    }
    if (s.way == 2 || !s.placed) { alSourcei(s.source, AL_SOURCE_RELATIVE, AL_TRUE); alSource3f(s.source, AL_POSITION, 0.f, 0.f, 0.f); } else { alSourcei(s.source, AL_SOURCE_RELATIVE, AL_FALSE); alSource3f(s.source, AL_POSITION, s.mouth.x, s.mouth.y, s.mouth.z); }
    alSourcef(s.source, AL_GAIN, s.gain * App::rigit_voice_volume->getFloat());
    if (!s.playing) { ALint n = 0; alGetSourcei(s.source, AL_BUFFERS_QUEUED, &n); if (n > 0) { alSourcePlay(s.source); s.playing = true; } } alGetError();
#endif
}

void Voice::Update(float dt, bool talk, std::vector<std::string>& out)
{
#ifdef USE_OPENAL
    if (!alcGetCurrentContext()) return;
#endif
    this->Listen(dt, talk, out); for (auto& s : m_speakers) this->Play(s.first, s.second, dt);
}
