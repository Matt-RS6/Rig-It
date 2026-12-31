/*
    This source file is part of Rig It, made on Rigs of Rods (GPL v3 or later).
*/

#include "Gamepad.h"

#include "Actor.h"
#include "AppContext.h"
#include "Application.h"
#include "Engine.h"
#include "GameContext.h"
#include "GUIManager.h"
#include "InputEngine.h"

#include <Ogre.h>
#include <imgui.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#ifdef _WIN32
#   include <windows.h>
#   include <xinput.h>
#endif

using namespace RoR;

namespace {

const unsigned ALL[14] = { Gamepad::UP, Gamepad::DOWN, Gamepad::LEFT, Gamepad::RIGHT, Gamepad::MENU, Gamepad::VIEW, Gamepad::L3, Gamepad::R3, Gamepad::LB, Gamepad::RB, Gamepad::A, Gamepad::B, Gamepad::X, Gamepad::Y };
int nr(unsigned b) { for (int i = 0; i < 14; i++) if (ALL[i] == b) return i; return 0; }

/// A stick rests anywhere in a circle around the middle; past that it counts from zero, so it doesn't jump
void rest(float& x, float& y, float dead)
{
    const float d = std::sqrt(x * x + y * y); if (d < dead) { x = y = 0.f; return; }
    const float k = std::min(1.f, (d - dead) / (0.96f - dead)) / d; x *= k; y *= k;
}

#ifdef _WIN32
typedef DWORD (WINAPI *GetState_t)(DWORD, XINPUT_STATE*);
typedef DWORD (WINAPI *SetState_t)(DWORD, XINPUT_VIBRATION*);
GetState_t s_get = nullptr; SetState_t s_set = nullptr; bool s_loaded = false;
/// Every Windows has one of these, which one depends on its age
bool load()
{
    if (!s_loaded)
    {
        s_loaded = true; for (const char* n : { "xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll" })
            if (HMODULE m = LoadLibraryA(n)) { s_get = (GetState_t)GetProcAddress(m, "XInputGetState"); s_set = (SetState_t)GetProcAddress(m, "XInputSetState"); if (s_get) break; }
    }
    return s_get != nullptr;
}
#endif

} // namespace

bool Gamepad::IsOurs(std::string d)
{
#ifdef _WIN32
    if (!load()) return false;
#endif
    std::transform(d.begin(), d.end(), d.begin(), [](unsigned char c) { return (char)std::tolower(c); });
    return d.find("xbox") != std::string::npos || d.find("x-box") != std::string::npos || d.find("xinput") != std::string::npos;
}

bool Gamepad::Read(State& s)
{
#ifdef _WIN32
    if (!load()) return false;
    XINPUT_STATE x; std::memset(&x, 0, sizeof x);
    if (s_get(m_slot, &x) != ERROR_SUCCESS)
    {
        if (m_wait > 0.f) return false;                         // asking for one that isn't there takes long, so only now and then
        m_wait = 1.5f; m_slot = (m_slot + 1) % 4; if (s_get(m_slot, &x) != ERROR_SUCCESS) return false;
    }
    const XINPUT_GAMEPAD& g = x.Gamepad; s.b = g.wButtons; s.lx = g.sThumbLX / 32767.f; s.ly = g.sThumbLY / 32767.f; s.rx = g.sThumbRX / 32767.f; s.ry = g.sThumbRY / 32767.f; s.lt = g.bLeftTrigger / 255.f; s.rt = g.bRightTrigger / 255.f;
#else
    static const char* from = std::getenv("RIGIT_PAD"); if (!from) return false;      // for tests: a file with "buttons lx ly rx ry lt rt"
    FILE* f = std::fopen(from, "r"); if (!f) return false; const int n = std::fscanf(f, "%x %f %f %f %f %f %f", &s.b, &s.lx, &s.ly, &s.rx, &s.ry, &s.lt, &s.rt); std::fclose(f); if (n != 7) { s = m_now; return m_connected; }
#endif
    rest(s.lx, s.ly, 0.22f); rest(s.rx, s.ry, 0.20f); s.lt = std::max(0.f, (s.lt - 0.08f) / 0.90f); s.rt = std::max(0.f, (s.rt - 0.08f) / 0.90f); s.lt = std::min(1.f, s.lt); s.rt = std::min(1.f, s.rt);
    return true;
}

void Gamepad::Rumble(float strength, float seconds)
{
#ifdef _WIN32
    if (!m_on || !s_set) return; XINPUT_VIBRATION v; v.wLeftMotorSpeed = (WORD)(65535.f * std::min(1.f, std::max(0.f, strength))); v.wRightMotorSpeed = v.wLeftMotorSpeed / 2; s_set(m_slot, &v); m_buzz = seconds;
#else
    (void)strength; (void)seconds;
#endif
}

float Gamepad::Since(unsigned b) const { return m_since[nr(b)]; }
bool Gamepad::Short(unsigned b, float s) const { return (m_was.b & b) != 0 && (m_now.b & b) == 0 && m_let[nr(b)] < s; }

Gamepad::Mode Gamepad::FindMode()
{
    if (App::app_state->getEnum<AppState>() != AppState::SIMULATION || App::sim_state->getEnum<SimState>() != SimState::RUNNING) return CURSOR;
    if (App::GetGuiManager()->IsPointerNeeded()) return CURSOR;
    if (App::rigit_menu->getBool()) return LIST;
    if (App::rigit_screen->getBool()) return CURSOR;
    if (App::GetGameContext()->GetPlayerActor()) return DRIVE;
    return App::rigit_hands->getBool() ? HANDS : FOOT;
}

void Gamepad::PutPointer(float x, float y)
{
    OIS::Mouse* mouse = App::GetInputEngine()->GetOisMouse(); if (!mouse) return; OIS::MouseState& s = const_cast<OIS::MouseState&>(mouse->getMouseState()); s.X.abs = (int)x; s.Y.abs = (int)y; s.X.rel = s.Y.rel = s.Z.rel = 0;
    OIS::MouseListener* to = App::GetAppContext(); m_sending = true; to->mouseMoved(OIS::MouseEvent(mouse, s)); m_sending = false;
}

/// The engine's own menus: the D-pad hops from one button to the next and takes the pointer along, so A clicks on it
void Gamepad::Hop(bool on, State const& s)
{
    ImGuiIO& io = ImGui::GetIO(); if (on && io.WantSetMousePos) this->PutPointer(io.MousePos.x, io.MousePos.y);
    const int flags = ImGuiConfigFlags_NavEnableGamepad | ImGuiConfigFlags_NavEnableSetMousePos; if (on) { io.ConfigFlags |= flags; io.BackendFlags |= ImGuiBackendFlags_HasGamepad | ImGuiBackendFlags_HasSetMousePos; } else io.ConfigFlags &= ~flags;
    auto is = [&](unsigned b) { return on && (s.b & b) ? 1.f : 0.f; }; io.NavInputs[ImGuiNavInput_DpadUp] = is(UP); io.NavInputs[ImGuiNavInput_DpadDown] = is(DOWN); io.NavInputs[ImGuiNavInput_DpadLeft] = is(LEFT); io.NavInputs[ImGuiNavInput_DpadRight] = is(RIGHT);
}

void Gamepad::SendMouse(float dx, float dy, int wheel)
{
    OIS::Mouse* mouse = App::GetInputEngine()->GetOisMouse(); if (!mouse) return;
    OIS::MouseState& s = const_cast<OIS::MouseState&>(mouse->getMouseState());         // the pointer stays where it was put when the real mouse goes on from there
    m_restx += dx; m_resty += dy; const int x = (int)m_restx, y = (int)m_resty; m_restx -= x; m_resty -= y; if (x == 0 && y == 0 && wheel == 0) return;
    Ogre::RenderWindow* w = App::GetAppContext()->GetRenderWindow();
    s.X.rel = x; s.Y.rel = y; s.Z.rel = wheel; s.Z.abs += wheel; s.X.abs = std::max(0, std::min((int)w->getWidth() - 1, s.X.abs + x)); s.Y.abs = std::max(0, std::min((int)w->getHeight() - 1, s.Y.abs + y));
    OIS::MouseListener* to = App::GetAppContext(); m_sending = true; to->mouseMoved(OIS::MouseEvent(mouse, s)); m_sending = false; s.X.rel = s.Y.rel = s.Z.rel = 0;
}

void Gamepad::SendButton(OIS::MouseButtonID id, bool down)
{
    bool& is = id == OIS::MB_Left ? m_lmb : m_rmb; if (is == down) return; is = down;
    OIS::Mouse* mouse = App::GetInputEngine()->GetOisMouse(); if (!mouse) return;
    OIS::MouseListener* to = App::GetAppContext(); m_sending = true; if (down) to->mousePressed(OIS::MouseEvent(mouse, mouse->getMouseState()), id); else to->mouseReleased(OIS::MouseEvent(mouse, mouse->getMouseState()), id); m_sending = false;
}

void Gamepad::SendKeys(float dt)
{
    OIS::KeyListener* to = App::GetAppContext(); OIS::Keyboard* kb = App::GetInputEngine()->GetOisKeyboard(); m_sending = true;
    for (int k = 0; k < 256; k++)
    {
        if (m_tap[k] > 0.f) { m_tap[k] -= dt; m_want[k] = true; }
        if (m_want[k] != m_key[k])
        {
            m_key[k] = m_want[k]; const bool stick = k == OIS::KC_W || k == OIS::KC_A || k == OIS::KC_S || k == OIS::KC_D;       // for whoever asks for the key; the walking and driving itself has the exact value
            if (!stick || !m_key[k]) { OIS::KeyEvent e(kb, (OIS::KeyCode)k, 0); if (m_key[k]) to->keyPressed(e); else to->keyReleased(e); }
        }
        m_want[k] = false;
    }
    m_sending = false;
}

static const RoR::events ANALOG[] = { EV_TRUCK_STEER_LEFT, EV_TRUCK_STEER_RIGHT, EV_TRUCK_ACCELERATE, EV_TRUCK_BRAKE, EV_TRUCK_MANUAL_CLUTCH, EV_CHARACTER_FORWARD, EV_CHARACTER_BACKWARDS, EV_CHARACTER_SIDESTEP_LEFT, EV_CHARACTER_SIDESTEP_RIGHT, EV_CHARACTER_RUN };

void Gamepad::SwitchOff()
{
    if (!m_on) return; m_on = false; m_run = false; this->Hop(false, State());
    for (RoR::events e : ANALOG) App::GetInputEngine()->setEventSimulatedValue(e, 0.f);
    std::memset(m_want, 0, sizeof m_want); std::memset(m_tap, 0, sizeof m_tap); this->SendKeys(0.f); this->SendButton(OIS::MB_Left, false); this->SendButton(OIS::MB_Right, false);
}

void Gamepad::Pedals(State const& s)
{
    InputEngine* in = App::GetInputEngine(); const float x = s.lx * (0.45f + 0.55f * std::fabs(s.lx));       // fine around the middle
    in->setEventSimulatedValue(EV_TRUCK_STEER_LEFT, std::max(0.f, -x)); in->setEventSimulatedValue(EV_TRUCK_STEER_RIGHT, std::max(0.f, x));
    in->setEventSimulatedValue(EV_TRUCK_ACCELERATE, s.rt * 0.985f); in->setEventSimulatedValue(EV_TRUCK_BRAKE, s.lt);      // all the way down would count as a key
    in->setEventSimulatedValue(EV_TRUCK_MANUAL_CLUTCH, m_clutch > 0.f || (this->Held(L3) && this->Since(L3) > 0.2f) ? 1.f : 0.f);
}

void Gamepad::Feet(State const& s)
{
    InputEngine* in = App::GetInputEngine(); if (this->Edge(L3)) m_run = !m_run; if (s.ly < 0.3f) m_run = m_run && this->Held(L3);
    in->setEventSimulatedValue(EV_CHARACTER_FORWARD, std::max(0.f, s.ly)); in->setEventSimulatedValue(EV_CHARACTER_BACKWARDS, std::max(0.f, -s.ly));
    in->setEventSimulatedValue(EV_CHARACTER_SIDESTEP_LEFT, std::max(0.f, -s.lx)); in->setEventSimulatedValue(EV_CHARACTER_SIDESTEP_RIGHT, std::max(0.f, s.lx)); in->setEventSimulatedValue(EV_CHARACTER_RUN, m_run && s.ly > 0.f ? 1.f : 0.f);
}

void Gamepad::Update(float dt)
{
    dt = std::min(dt, 0.1f); m_wait -= dt; m_clutch -= dt;
#ifdef _WIN32
    if (m_buzz > 0.f) { m_buzz -= dt; if (m_buzz <= 0.f && s_set) { XINPUT_VIBRATION v = {}; s_set(m_slot, &v); } }
#endif
    State s; if (!App::io_gamepad->getBool() || !this->Read(s)) { if (m_connected) { m_connected = false; this->SwitchOff(); m_now = m_was = State(); } return; }
    m_was = m_connected ? m_now : s; m_now = s; m_connected = true;
    for (int i = 0; i < 14; i++) { if (s.b & ALL[i]) m_since[i] += dt; else { m_let[i] = m_since[i]; m_since[i] = 0.f; } }
    const Mode mode = this->FindMode(); if (mode != m_mode) { if (mode == CURSOR && m_on) { Ogre::RenderWindow* w = App::GetAppContext()->GetRenderWindow(); this->PutPointer(w->getWidth() * 0.5f, w->getHeight() * 0.5f); } m_mode = mode; m_fresh = m_on; }         // also while it lies on the desk, so its first press counts
    if (!m_on)
    {
        if (!(s.b != 0 || s.lt > 0.2f || s.rt > 0.2f || std::fabs(s.lx) + std::fabs(s.ly) + std::fabs(s.rx) + std::fabs(s.ry) > 0.3f)) return;
        m_on = true;
    }

    if (m_fresh && s.b == 0 && s.lt < 0.3f && s.rt < 0.3f) m_fresh = false;         // what closed a menu isn't meant for what comes after it
    const State none; State u = s; if (m_fresh) { u.b = 0; u.lt = u.rt = 0.f; m_now.b = 0; m_was.b = 0; }
    ActorPtr car = App::GetGameContext()->GetPlayerActor(); const float height = (float)App::GetAppContext()->GetRenderWindow()->getHeight() / 1080.f; bool left = false, right = false;
    this->Pedals(mode == DRIVE ? u : none); if (mode == FOOT || mode == HANDS) this->Feet(u); else this->Feet(none);
    if (mode != CURSOR && mode != LIST)
    {
        const float d = std::sqrt(s.rx * s.rx + s.ry * s.ry); m_look = d > 0.95f ? std::min(1.7f, m_look + 1.6f * dt) : 1.f;          // slow to aim, quicker the longer it's all the way over
        this->SendMouse(s.rx * d * 1500.f * m_look * dt, -s.ry * d * 950.f * dt, 0);
        if (this->Edge(MENU)) this->Tap(OIS::KC_ESCAPE);
        if (this->Short(VIEW)) this->Tap(OIS::KC_M); this->Press(OIS::KC_CAPITAL, this->Held(VIEW) && this->Since(VIEW) > 0.35f);
    }

    const bool menu = mode == CURSOR && (App::app_state->getEnum<AppState>() != AppState::SIMULATION || App::GetGuiManager()->IsPointerNeeded()); this->Hop(menu, u);
    switch (mode)
    {
    case FOOT: case HANDS:
        this->Press(OIS::KC_E, this->Held(A)); this->Press(OIS::KC_Q, this->Held(B)); this->Press(OIS::KC_R, this->Held(X)); this->Press(OIS::KC_RETURN, this->Held(Y)); this->Press(OIS::KC_G, this->Held(LB)); this->Press(OIS::KC_Y, this->Held(LB));
        this->Press(OIS::KC_W, u.ly > 0.4f); this->Press(OIS::KC_S, u.ly < -0.4f); this->Press(OIS::KC_A, u.lx < -0.4f); this->Press(OIS::KC_D, u.lx > 0.4f);
        this->Press(OIS::KC_BACK, this->Held(RB) && this->Since(RB) > 0.35f); if (this->Short(RB)) this->Tap((OIS::KeyCode)(OIS::KC_1 + m_pocket));
        left = u.rt > 0.45f; right = u.lt > 0.35f;
        if (mode == HANDS)
        {
            this->Press(OIS::KC_Z, this->Held(LEFT)); this->Press(OIS::KC_X, this->Held(RIGHT)); this->Press(OIS::KC_T, this->Held(R3)); m_wheel_wait -= dt;
            if ((this->Held(UP) || this->Held(DOWN)) && m_wheel_wait <= 0.f) { m_wheel_wait = 0.09f; this->SendMouse(0, 0, this->Held(UP) ? 120 : -120); }
        }
        else
        {
            if (this->Edge(LEFT)) m_pocket = (m_pocket + 7) % 8; if (this->Edge(RIGHT)) m_pocket = (m_pocket + 1) % 8;
            this->Press(OIS::KC_F, this->Held(UP)); this->Press(OIS::KC_I, this->Held(DOWN)); this->Press(OIS::KC_SPACE, this->Held(R3));
        }
        break;
    case DRIVE:
    {
        Engine* e = car && car->ar_engine ? car->ar_engine.GetRef() : nullptr; const bool key = e && e->hasContact(), runs = e && e->isRunning();
        this->Press(OIS::KC_E, this->Held(A)); if (this->Short(B, 0.5f)) this->Tap(OIS::KC_P); if (this->Held(B) && this->Since(B) >= 0.5f) this->Press(OIS::KC_SPACE, true);
        this->Press(OIS::KC_H, this->Held(X)); this->Press(OIS::KC_RETURN, this->Held(Y));
        if (this->Edge(LB)) { this->Tap(OIS::KC_Z); m_clutch = 0.45f; } if (this->Edge(RB)) { this->Tap(OIS::KC_X); m_clutch = 0.45f; }      // with the clutch on its own when there is one to step on
        if (this->Short(L3, 0.2f)) this->Tap(OIS::KC_G);
        if (this->Short(R3)) this->Tap(OIS::KC_C); this->Press(OIS::KC_BACK, this->Held(R3) && this->Since(R3) > 0.35f);
        if (this->Short(UP)) this->Tap(OIS::KC_N); if (this->Held(UP) && this->Since(UP) > 0.4f) this->Press(OIS::KC_L, true);
        if (this->Short(LEFT)) this->Tap(OIS::KC_COMMA); if (this->Held(LEFT) && this->Since(LEFT) > 0.4f) this->Press(OIS::KC_B, true); if (this->Edge(RIGHT)) this->Tap(OIS::KC_PERIOD);         // held to the left: the wipers
        if (this->Edge(DOWN) && (!key || runs)) this->Tap(OIS::KC_V); if (this->Held(DOWN) && this->Since(DOWN) > 0.25f && key && !runs) { this->Press(OIS::KC_F, true); m_clutch = 0.1f; }        // key on, then the starter for as long as it's held
        this->Press(OIS::KC_S, u.lt > 0.25f); left = false; right = false;
        break;
    }
    case LIST:
        this->Press(OIS::KC_UP, this->Held(UP) || s.ly > 0.6f); this->Press(OIS::KC_DOWN, this->Held(DOWN) || s.ly < -0.6f); this->Press(OIS::KC_E, this->Held(A)); this->Press(OIS::KC_Q, this->Held(B));
        break;
    case CURSOR:
    {
        const float d = std::sqrt(s.lx * s.lx + s.ly * s.ly); this->SendMouse(s.lx * d * 1500.f * height * dt, -s.ly * d * 1500.f * height * dt, 0);
        m_wheel += s.ry * std::fabs(s.ry) * 13.f * dt; if (std::fabs(m_wheel) >= 1.f) { const int n = (int)m_wheel; m_wheel -= n; this->SendMouse(0, 0, 120 * n); } if (s.ry == 0.f) m_wheel = 0.f;
        left = this->Held(A) || u.rt > 0.45f; right = this->Held(X) || u.lt > 0.45f; if (this->Edge(B) || this->Edge(MENU)) this->Tap(OIS::KC_ESCAPE);
        this->Press(OIS::KC_Q, this->Held(LB)); this->Press(OIS::KC_E, this->Held(RB)); this->Press(OIS::KC_RETURN, this->Held(Y)); if (this->Edge(VIEW)) this->Tap(OIS::KC_M);
        this->Press(OIS::KC_UP, this->Held(UP)); this->Press(OIS::KC_DOWN, this->Held(DOWN)); this->Press(OIS::KC_LEFT, this->Held(LEFT)); this->Press(OIS::KC_RIGHT, this->Held(RIGHT));
        break;
    }
    default: break;
    }
    this->SendKeys(dt); this->SendButton(OIS::MB_Left, left); this->SendButton(OIS::MB_Right, right);
}

// ---------------------------------------------------------------- texts

std::string const& Gamepad::Say(std::string const& text, bool alone)
{
    if (!m_on || text.empty() || (text.size() == 1 && !alone)) return text; if (m_said_mode != m_mode || m_said.size() > 3000) { m_said.clear(); m_said_mode = m_mode; }
    auto f = m_said.find(text); if (f != m_said.end()) return f->second; return m_said.emplace(text, this->Translate(text, alone)).first->second;
}

std::string Gamepad::Translate(std::string const& t, bool alone) const
{
    struct Name { const char *key, *foot, *hands, *drive, *list, *cursor; };
    static const Name NAMES[] = {
        {"Up/Down", "D-pad", "D-pad", "D-pad", "D-pad", "D-pad"}, {"Arrows", "D-pad", "D-pad", "D-pad", "D-pad", "D-pad"}, {"W A S D", "Left stick", "Left stick", "Left stick", "Left stick", "Left stick"}, {"A/D", "Left stick", "Left stick", "Left stick", "Left stick", "Left stick"},
        {"Right mouse", "LT", "LT", "LT", "X", "X"}, {"Left mouse", "RT", "RT", "A", "A", "A"}, {"Right drag", "LT", "LT", "LT", "X", "X"}, {"Ctrl+wheel", "Right stick", "D-pad", "Right stick", "Right stick", "Right stick"}, {"BACKSPACE", "Hold RB", "Hold RB", "Hold right stick", "RB", "B"}, {"hold Backspace", "hold RB", "hold RB", "hold the right stick", "hold RB", "hold RB"},
        {"Hold Backspace", "Hold RB", "Hold RB", "Hold the right stick", "Hold RB", "Hold RB"}, {"Backspace", "RB", "RB", "right stick", "RB", "B"}, {"Hold Caps Lock", "Hold View", "Hold View", "Hold View", "Hold View", "Hold View"}, {"Caps Lock", "View", "View", "View", "View", "View"}, {"ENTER", "Y", "Y", "Y", "Y", "Y"},
        {"Wheel", "D-pad", "D-pad up/down", "Right stick", "Right stick", "Right stick"}, {"SPACE", "Right stick click", "Right stick click", "Hold B", "", ""}, {"Space", "Right stick click", "Right stick click", "Hold B", "", ""}, {"Hold Shift", "Click left stick", "Click left stick", "Hold left stick", "", ""}, {"Shift", "left stick click", "left stick click", "left stick click", "", ""},
        {"Esc", "Menu", "Menu", "Menu", "B", "B"}, {"Click", "RT", "RT", "A", "A", "A"}, {"Z X", "D-pad left/right", "D-pad left/right", "LB RB", "", ""}, {"Q E", "", "", "", "LB RB", "LB RB"},
        {"E", "A", "A", "A", "A", "RB"}, {"Q", "B", "B", "", "B", "LB"}, {"R", "X", "X", "", "X", ""}, {"G", "LB", "LB", "Left stick click", "LB", ""}, {"F", "D-pad up", "D-pad up", "D-pad down", "D-pad up", ""}, {"V", "D-pad down", "D-pad down", "D-pad down", "D-pad down", ""}, {"M", "View", "View", "View", "View", "View"},
        {"I", "D-pad down", "D-pad down", "", "D-pad down", ""}, {"T", "Right stick click", "Right stick click", "", "", ""}, {"Y", "LB", "LB", "", "", ""}, {"L", "", "", "Hold D-pad up", "", ""}, {"H", "", "", "X", "", ""}, {"P", "", "", "B", "", ""}, {"C", "", "", "Right stick click", "", ""},
        {"N", "", "", "D-pad up", "", ""}, {"B", "", "", "Hold D-pad left", "", ""}, {"W", "Left stick up", "Left stick up", "RT", "", ""}, {"S", "Left stick down", "Left stick down", "LT", "", ""}, {"1", "RB", "RB", "", "", ""} };
    static const char* const BEFORE[] = { "press", "Press", "hold", "Hold", "tap", "Tap", "with", "or", "then hold", "and hold" };
    auto letter = [](char c) { return std::isalnum((unsigned char)c) != 0 || c == '\''; };
    std::string o; size_t i = 0; const size_t n = t.size();
    while (i < n)
    {
        bool hit = false;
        if (i == 0 || (!letter(t[i - 1]) && t[i - 1] != '-' && t[i - 1] != '/' && t[i - 1] != '$' && t[i - 1] != '.' && t[i - 1] != '#')) for (Name const& k : NAMES)
        {
            const size_t len = std::strlen(k.key); if (t.compare(i, len, k.key) != 0 || (i + len < n && letter(t[i + len]))) continue;
            const char* to = m_mode == HANDS ? k.hands : m_mode == DRIVE ? k.drive : m_mode == LIST ? k.list : m_mode == CURSOR ? k.cursor : k.foot; if (!*to) break;
            const size_t e = i + len; auto gap = [](char c) { return c == ' ' || c == '\n'; }; bool ok = (alone && i == 0 && e == n && len == 1 && k.key[0] != 'I' && k.key[0] != '1') || (e < n && t[e] == ':' && (e + 1 == n || gap(t[e + 1])) && k.key[0] != '1');        // "E" by itself, "E: pump"
            if (!ok) for (const char* b : BEFORE) { const size_t l = std::strlen(b); if (i > l && t.compare(i - l - 1, l, b) == 0 && gap(t[i - 1]) && (i == l + 1 || !letter(t[i - l - 2]))) { ok = true; break; } }     // "hold E"
            if (!ok && len == 1 && k.key[0] != 'I' && k.key[0] != '1' && k.key[0] != 'S' && e + 1 < n && t[e] == ' ' && std::islower((unsigned char)t[e + 1]) && (i == 0 || (i >= 2 && (t[i - 2] == '.' || t[i - 2] == '!' || t[i - 2] == ',' || t[i - 2] == ' ')) || t[i - 1] == '\n')) ok = true;       // "Q puts it down"
            if (!ok) break; o += to; i = e; hit = true; break;
        }
        if (!hit) o += t[i++];
    }
    return o;
}
