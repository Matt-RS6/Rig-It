/*
    Rig It: connects the Powertrain model to the vehicle: pedals, levers, sounds, fuel. Used by engines of type 'a' (automatic)
    and 'm' (manual); every other vehicle keeps the original engine code in Engine.cpp.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).
*/
#include "Engine.h"

#include "Actor.h"
#include "Application.h"
#include "InputEngine.h"
#include "ScriptEngine.h"
#include "SimConstants.h"
#include "SoundScriptManager.h"
#include "TorqueCurve.h"

using namespace Ogre;
using namespace RoR;

static const float W2RPM = 9.5492966f;

void Engine::SetupPowertrain(bool manual, float a3, float a4, float oil, float coolant, bool diesel, float coldidle)
{
    m_engine_type = manual ? 'm' : 'a';
    m_engine_has_air = m_engine_has_turbo = m_engine_is_electric = false;
    m_power.reset(new Powertrain);
    PowertrainSpec s;
    s.manual = manual;
    s.inertia = m_engine_inertia;
    s.peak_torque = m_engine_torque;
    s.friction = -m_braking_torque;
    s.idle_rpm = m_engine_idle_rpm; s.stall_rpm = m_engine_stall_rpm; s.max_rpm = m_engine_max_rpm;
    s.light_rpm = m_engine_shiftup_rpm / 1.6f; // first number of section 'engine'
    s.diesel = diesel;
    s.cold_idle_rpm = coldidle > 0.f ? std::max(coldidle, s.idle_rpm) : s.idle_rpm;
    s.ratios = m_gear_ratios;
    if (a3 > 500.f) s.converter_stall_rpm = a3;
    if (a4 > 1.f) s.converter_ratio = a4;
    if (oil > 0.f) s.oil_capacity = oil;
    if (coolant > 0.f) s.coolant_capacity = coolant;
    s.fluid_capacity = manual ? 2.6f : 4.6f;
    s.curve = [this](float rpm) { return m_engine_torque * (m_torque_curve ? m_torque_curve->getEngineTorque(rpm) : 1.f); };
    m_power->spec = s; // the torque curve isn't read yet: Setup() waits for the first step
    m_power->oil = s.oil_capacity; m_power->coolant = s.coolant_capacity; m_power->fluid = s.fluid_capacity;
    m_power->selector = manual ? Powertrain::NEUTRAL : Powertrain::PARK;
    this->setAutoMode(m_auto_mode);
}

/// Type 'v'. bite = where the clutch begins to rub, rpm; spread = how much longer the ratio gets. First gear is the short end
void Engine::SetupVariator(float bite, float spread)
{
    m_engine_type = 'v'; PowertrainSpec& s = m_power->spec; s.variator = true; s.converter_stall_rpm = 2000.f; s.converter_ratio = 2.f;
    s.var_low = m_gear_ratios.size() > 2 ? m_gear_ratios[2] : 30.f; s.var_high = s.var_low / std::max(1.2f, spread);
    s.var_bite = bite; s.var_home = bite + 1100.f; s.var_light = s.light_rpm; s.var_full = s.max_rpm * 0.82f; s.fluid_capacity = 0.12f;
}

void Engine::setVariator(float light, float full, float low, float high, float bite, float home)
{
    if (!this->hasVariator()) return;
    PowertrainSpec& s = m_power->spec; s.var_light = light; s.var_full = full; s.var_low = low; s.var_high = high; s.var_bite = bite; s.var_home = home;
}

void Engine::PowertrainReady()
{
    if (m_power_ready) return;
    m_power_ready = true;
    Powertrain keep = *m_power;
    m_power->Setup(keep.spec);
    m_power->oil = keep.oil; m_power->coolant = keep.coolant; m_power->fluid = keep.fluid; m_power->selector = keep.selector;
}

void Engine::setTune(float low, float top, float more_rpm, float lag)
{
    if (!m_power) return;
    this->PowertrainReady();
    PowertrainSpec& s = m_power->spec;
    if (m_tune_red <= 0.f) { m_tune_red = s.max_rpm; m_tune_lag = s.boost_lag; }
    const float red = m_tune_red, now = red + more_rpm;
    s.max_rpm = m_engine_max_rpm = now; s.boost_lag = m_tune_lag * lag;
    // an engine that breathes better has the same curve, stretched to the right from the middle up
    s.curve = [this, red, now, low, top](float rpm)
    {
        const float x = Math::Clamp((rpm / now - 0.35f) / 0.45f, 0.f, 1.f), k = x * x * (3.f - 2.f * x);
        return m_engine_torque * (m_torque_curve ? m_torque_curve->getEngineTorque(rpm * (1.f + k * (red / now - 1.f))) : 1.f) * (low + (top - low) * k);
    };
    float peak = 0.f; for (float r = 500.f; r <= now; r += 100.f) peak = std::max(peak, s.curve(r));
    s.peak_torque = peak;
}

float Engine::getTorqueAt(float rpm)
{
    if (!m_power) return 0.f;
    this->PowertrainReady();
    return m_power->spec.curve(rpm);
}

/// Which modes make sense: an automatic is always automatic; a manual's clutch is worked by the computer or by the player.
SimGearboxMode Engine::PowertrainMode(SimGearboxMode wanted) const
{
    if (!m_power->spec.manual) return SimGearboxMode::AUTO;
    return wanted == SimGearboxMode::AUTO ? SimGearboxMode::SEMI_AUTO : wanted;
}

void Engine::StepPowertrain(float dt, int doUpdate)
{
    this->PowertrainReady();
    Powertrain& p = *m_power;

    PowertrainInput in;
    in.throttle = Math::Clamp(std::max(m_cur_acc, this->getPrimeMixture()), 0.f, 1.f);
    in.brake = m_actor->ar_brake; in.cruise = m_actor->isCruising() && m_actor->cc_alone;
    in.clutch = Math::Clamp(m_clutch_pedal, 0.f, 1.f);
    in.contact = m_contact; in.starter = m_starter;
    in.may_run = m_fuel > 0.f && !m_start_blocked;
    in.wheel_w = m_cur_wheel_revolutions / W2RPM;
    in.road_speed = m_actor->ar_nodes[0].Velocity.length();
    if (m_hydropump_state > 0.f && p.w_engine > 10.f) in.extra_load = 8.f * m_hydropump_state / (p.w_engine * PHYSICS_DT);
    float inertia = 0.f;
    for (int i = 0; i < m_actor->ar_num_wheels; i++)
    {
        const wheel_t& w = m_actor->ar_wheels[i];
        if (w.wh_propulsed != WheelPropulsion::NONE && !w.wh_is_detached) inertia += w.wh_mass * w.wh_radius * w.wh_radius;
    }
    in.wheel_inertia = std::max(1.f, inertia);

    // a vehicle that's asleep gets one long step per frame
    const int steps = std::min(40, std::max(1, (int)std::ceil(dt / 0.001f)));
    for (int i = 0; i < steps; i++) p.Step(in, dt / steps);

    // what the rest of the game looks at
    m_cur_engine_rpm = p.rpm();
    m_cur_engine_torque = p.engine_torque;
    m_cur_clutch_torque = p.wheelTorque();
    m_cur_gear = p.gear();
    m_cur_clutch = p.engagement();
    m_shifting = p.shifting() ? 1 : 0;

    m_fuel_rate = 0.f;
    if (p.running)
    {
        const float power_kw = std::max(0.f, p.engine_torque) * p.w_engine / 1000.f;
        m_fuel_rate = (p.spec.diesel ? power_kw * 0.215f / 0.84f + 0.3f : power_kw * 0.25f / 0.74f + 0.5f) * App::rigit_fuel_rate->getFloat();
        m_fuel = std::max(0.f, m_fuel - m_fuel_rate / 3600.f * dt);
    }

    const int ev = p.takeEvents();
    if (p.running && !m_engine_is_running)
    {
        m_engine_is_running = true;
        SOUND_START(m_actor, SS_TRIG_ENGINE);
    }
    else if (!p.running && m_engine_is_running)
    {
        this->stopEngine();
    }
    if (ev & Powertrain::EV_SHIFT)
    {
        if (p.spec.manual) SOUND_PLAY_ONCE(m_actor, SS_TRIG_SHIFT);
    }
    if (ev & Powertrain::EV_GRIND) SOUND_PLAY_ONCE(m_actor, SS_TRIG_GEARSLIDE);
    m_power_events |= ev;

    if (doUpdate)
    {
        SOUND_MODULATE(m_actor, SS_MOD_INJECTOR, p.fuel_cut ? 0.f : p.mixture);
        if (p.spec.boost_share > 0.f)
        {
            SOUND_MODULATE(m_actor, SS_MOD_TURBO, 100.f * p.turboSpeed());
            // foot off with the pipes full: the blow-off valve. Only what has a sound for it makes one, a diesel has no such valve
            if (in.throttle > 0.6f && p.boost > 0.45f) m_blow_ready = true;
            if (m_blow_ready && in.throttle < 0.12f) { m_blow_ready = false; if (p.running && p.boost > 0.3f) SOUND_PLAY_ONCE(m_actor, SS_TRIG_TURBOBOV); }
        }
    }
}

// ---------------------------------------------------------------- controls

void Engine::SelectPowertrain(int mode)
{
    m_autoselect = (autoswitch)mode;
    m_power->Select((Powertrain::Selector)mode);
}

/// Outside code moved the state by hand (saved game, rebuilt vehicle, instant start): hand it over to the model
void Engine::SyncPowertrain()
{
    Powertrain& p = *m_power;
    p.w_engine = m_cur_engine_rpm / W2RPM;
    p.running = m_engine_is_running;
    if (!p.spec.manual && m_autoselect != MANUALMODE) p.Select((Powertrain::Selector)m_autoselect);
}

void Engine::takeOverPowertrain(Engine& old)
{
    if (!old.m_power) return;
    const Powertrain& o = *old.m_power; Powertrain& p = *m_power;
    const bool same_engine = std::fabs(o.spec.oil_capacity - p.spec.oil_capacity) < 0.01f;
    if (same_engine) { p.oil = o.oil; p.coolant = o.coolant; p.t_block = o.t_block; p.t_oil = o.t_oil; p.oil_pressure = o.oil_pressure; }
    p.radiator = o.radiator; p.engine_health = o.engine_health;
    if (o.spec.manual == p.spec.manual) { p.t_trans = o.t_trans; p.t_clutch = o.t_clutch; p.trans_health = o.trans_health; p.clutch_health = o.clutch_health; p.fluid = o.fluid; }
}

/// Pedals and levers for the player's vehicle. Returns the pedal positions actually used.
void Engine::PowertrainInputs(float dt, float& accl, float& brake)
{
    InputEngine* input = App::GetInputEngine();
    Powertrain& p = *m_power;

    // Automatic: W is the gas and S the brake, whatever the lever says; the lever is yours (see below). Manual with the clutch done for you:
    // W for go and S for stop also pick the direction, unless the player turned that off in the settings
    const bool simple = App::io_arcade_controls->getBool();
    const float speed = m_actor->ar_avg_wheel_speed;
    if (p.spec.variator) // no lever at all: gas goes, S stops, and S again once it stands walks it back
    {
        const bool s_down = brake > 0.3f; if (!s_down) m_walk = false; else if (!m_s_was_down && std::fabs(speed) < 0.4f && accl < 0.05f) m_walk = true;
        m_s_was_down = s_down; m_hold = false; if (m_walk) brake = 0.f;
        if (m_leaving) { if (accl > 0.05f) m_leaving = false; else { brake = 1.f; if (std::fabs(speed) < 0.35f) this->SelectPowertrain(PARK); } }
        else if (p.selector == Powertrain::PARK && accl > 0.02f && p.running) this->SelectPowertrain(DRIVE);
    }
    else if (simple)
    {
        const bool backwards = p.spec.manual && p.wantedGear() < 0;
        if (backwards) std::swap(accl, brake);

        // S brings it to a stop and it stays there, brakes held for you. In a manual S again backs up, and W always means forward
        const bool s_down = (backwards ? accl : brake) > 0.3f, w_down = (backwards ? brake : accl) > 0.05f;
        const bool s_again = p.spec.manual && s_down && !m_s_was_down && (m_s_released < 0.7f || std::fabs(speed) < 0.25f);
        const bool own_foot = p.spec.manual && m_auto_mode != SimGearboxMode::SEMI_AUTO;
        if (s_down && !backwards && !own_foot && std::fabs(speed) < 0.12f) m_hold = true;
        if (w_down || s_again || !p.running) m_hold = false;
        m_s_released = s_down ? 0.f : m_s_released + dt;
        const bool slow = std::fabs(speed) < 1.6f;
        if (p.running)
        {
            if (p.spec.manual && m_auto_mode == SimGearboxMode::SEMI_AUTO)
            {
                if (w_down && !s_down && slow && p.gear() < 1) p.ShiftTo(1);
                else if (s_again && !w_down && slow && p.gear() >= 0) p.ShiftTo(-1);
            }
        }
        m_s_was_down = s_down;
    }
    else m_hold = false;
    if (m_leaving && !p.spec.variator) // on the way out: foot on the brake, lever in park
    {
        if (accl > 0.05f) m_leaving = false;
        else
        {
            brake = 1.f;
            if (std::fabs(speed) < 0.35f) { if (p.spec.manual) p.ShiftTo(0); else this->SelectPowertrain(PARK); }
        }
    }

    // A key is all or nothing: ease the foot onto the pedal, so a tap is a little gas and a hold is a lot
    m_gas_key = accl > 0.99f ? (m_gas_key || m_gas < 0.8f) : accl > 0.01f ? false : m_gas_key;
    m_gas = m_gas_key ? (accl > m_gas ? std::min(accl, m_gas + (m_gas < 0.35f ? 3.5f : 1.1f) * dt) : std::max(accl, m_gas - 5.f * dt)) : accl;
    if (accl < 0.01f && m_gas < 0.01f) { m_gas = 0.f; m_gas_key = false; }
    accl = m_gas;
    m_foot_brake = brake > m_foot_brake ? std::min(brake, m_foot_brake + 4.5f * dt) : brake;
    brake = m_hold ? std::max(m_foot_brake, 0.45f) : m_foot_brake;

    // the lever: P R N D 2 1. Left Shift or X goes along that row, left Ctrl or Z goes back
    const bool own = !p.spec.manual && !p.spec.variator;
    bool up = input->getEventBoolValueBounce(EV_TRUCK_AUTOSHIFT_UP), down = input->getEventBoolValueBounce(EV_TRUCK_AUTOSHIFT_DOWN);
    if (own && (input->isKeyDownValueBounce(OIS::KC_LCONTROL) || input->getEventBoolValueBounce(EV_TRUCK_SHIFT_DOWN))) up = true;
    if (own && (input->isKeyDownValueBounce(OIS::KC_LSHIFT) || input->getEventBoolValueBounce(EV_TRUCK_SHIFT_UP))) down = true;
    if (own)
    {
        if (up && p.selector > Powertrain::PARK) this->SelectPowertrain((int)p.selector - 1);
        if (down && p.selector < Powertrain::FIRST) this->SelectPowertrain((int)p.selector + 1);
        if (up || down) m_hold = m_leaving = false; // someone who works the lever wants it to creep, and is not on the way out
        if (m_starter && p.selector > Powertrain::PARK && std::fabs(speed) < 0.5f) this->SelectPowertrain(PARK); // the starter only turns in park
    }

    // clutch pedal: quick to the floor, slow through the bite on the way up, when it's a key
    float foot = input->getEventValue(EV_TRUCK_MANUAL_CLUTCH);
    if (foot > 0.99f || m_clutch_key)
    {
        m_clutch_key = true;
        const float rate = foot > m_clutch_pedal ? 9.f : m_clutch_pedal > 0.82f ? 4.f : m_clutch_pedal > 0.2f ? 0.75f : 3.f;
        m_clutch_pedal = foot > m_clutch_pedal ? std::min(foot, m_clutch_pedal + rate * dt) : std::max(foot, m_clutch_pedal - rate * dt);
        if (m_clutch_pedal < 0.01f) m_clutch_key = false;
    }
    else m_clutch_pedal = foot;
    p.SetAutoClutch(m_auto_mode == SimGearboxMode::SEMI_AUTO);
}

/// Up, down, or straight to a gear on a manual
bool Engine::ShiftPowertrain(int gear)
{
    return m_power->spec.manual && m_power->ShiftTo(gear);
}

// ---------------------------------------------------------------- for scripts

float Engine::takeWearEngine() { if (!m_power) return 0.f; float w = m_power->wear_engine; m_power->wear_engine = 0.f; return w; }
float Engine::takeWearTransmission() { if (!m_power) return 0.f; float w = m_power->wear_trans; m_power->wear_trans = 0.f; return w; }
float Engine::takeWearClutch() { if (!m_power) return 0.f; float w = m_power->wear_clutch; m_power->wear_clutch = 0.f; return w; }
int   Engine::takeDriveEvents() { int e = m_power_events; m_power_events = 0; return e; }
float Engine::addOil(float litres) { if (!m_power) return 0.f; const float was = m_power->oil; m_power->oil = Math::Clamp(was + litres, 0.f, m_power->spec.oil_capacity * 1.3f); return m_power->oil - was; }
float Engine::addTransFluid(float litres) { if (!m_power) return 0.f; const float was = m_power->fluid; m_power->fluid = Math::Clamp(was + litres, 0.f, m_power->spec.fluid_capacity); return m_power->fluid - was; }
float Engine::addCoolant(float litres)
{
    if (!m_power) return 0.f;
    const float was = m_power->coolant;
    m_power->coolant = Math::Clamp(was + litres, 0.f, m_power->spec.coolant_capacity);
    const float in = m_power->coolant - was;
    if (in > 0.f) m_power->t_block -= (m_power->t_block - 20.f) * Math::Clamp(in * 0.045f, 0.f, 0.6f); // cold water on hot iron
    return in;
}
void Engine::setTemperatures(float coolant, float oil, float trans) { if (m_power) { m_power->t_block = coolant; m_power->t_oil = oil; m_power->t_trans = trans; } }
void Engine::setHealth(float engine, float trans, float clutch, float radiator)
{
    if (!m_power) return;
    m_power->engine_health = engine; m_power->trans_health = trans; m_power->clutch_health = clutch; m_power->radiator = radiator;
}
