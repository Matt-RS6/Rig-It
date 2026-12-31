/*
    This source file is part of Rig It, made on Rigs of Rods (GPL v3 or later).
*/

/// @file Rig It: Xbox controllers, and everything that calls itself one (Steam Controller, PlayStation pads through Steam).
/// It presses the same keys and moves the same mouse a person would, so every menu, screen and script works with it,
/// and it steers, walks and works the pedals with the full travel of the stick and triggers.
/// Texts that name a key name the button instead while the controller is in use, see Say().

#pragma once

#include <OISKeyboard.h>
#include <OISMouse.h>
#include <string>
#include <unordered_map>

namespace RoR {

class Gamepad
{
public:
    enum Button { UP = 1, DOWN = 2, LEFT = 4, RIGHT = 8, MENU = 0x10, VIEW = 0x20, L3 = 0x40, R3 = 0x80, LB = 0x100, RB = 0x200, A = 0x1000, B = 0x2000, X = 0x4000, Y = 0x8000 };
    enum Mode { NONE, FOOT, HANDS, DRIVE, LIST, CURSOR };       //!< what the buttons do now: walking, something in the hands, driving, a list to choose from, a screen with a mouse pointer

    void Update(float dt);                                      //!< once a frame, after keyboard and mouse
    bool IsOn() const { return m_on; }                          //!< the controller was the last thing used
    bool IsConnected() const { return m_connected; }
    bool IsKeyDown(OIS::KeyCode k) const { return m_on && k >= 0 && k < 256 && m_key[k]; }
    void HeardFromDesk() { if (!m_sending) this->SwitchOff(); } //!< a real key or the real mouse
    int  Pocket() const { return m_on ? m_pocket : -1; }        //!< which pocket the D-pad is on, 0 to 7
    void Rumble(float strength, float seconds);
    std::string const& Say(std::string const& text, bool alone = false);          //!< "Hold E" becomes "Hold A"
    static bool IsOurs(std::string device);                     //!< a joystick this class looks after already

private:
    struct State { unsigned b = 0; float lx = 0.f, ly = 0.f, rx = 0.f, ry = 0.f, lt = 0.f, rt = 0.f; };
    bool Read(State& s);
    void SwitchOff();
    Mode FindMode();
    void Press(OIS::KeyCode k, bool down) { if (down) m_want[k] = true; }
    void Tap(OIS::KeyCode k) { m_tap[k] = 0.09f; }
    void SendKeys(float dt);
    void SendMouse(float dx, float dy, int wheel);
    void PutPointer(float x, float y);
    void Hop(bool on, State const& s);
    void SendButton(OIS::MouseButtonID id, bool down);
    void Pedals(State const& s);
    void Feet(State const& s);
    bool Held(unsigned b) const { return (m_now.b & b) != 0; }
    bool Edge(unsigned b) const { return (m_now.b & b) != 0 && (m_was.b & b) == 0; }
    float Since(unsigned b) const;                              //!< seconds it has been down
    bool Short(unsigned b, float s = 0.35f) const;              //!< let go of just now, after less than that
    std::string Translate(std::string const& t, bool alone) const;

    State m_now, m_was; Mode m_mode = NONE; bool m_on = false, m_sending = false, m_run = false, m_lmb = false, m_rmb = false, m_connected = false, m_fresh = false;
    bool m_key[256] = {}, m_want[256] = {}; float m_tap[256] = {}, m_since[16] = {}, m_let[16] = {};
    float m_look = 1.f, m_wheel = 0.f, m_restx = 0.f, m_resty = 0.f, m_wait = 0.f, m_buzz = 0.f, m_clutch = 0.f, m_wheel_wait = 0.f; int m_pocket = 0, m_slot = 0;
    std::unordered_map<std::string, std::string> m_said; Mode m_said_mode = NONE;
};

} // namespace RoR
