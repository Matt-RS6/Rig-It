/*
    Rig It: engine, automatic and manual transmission, heat and oil.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).

    Self-contained: knows nothing about vehicles, sound or drawing, so it can be tuned in a small simulator
    (rigit/tools/drivetrain). Engine.cpp feeds it pedals and wheel speed and takes back the torque at the wheels.
    Units: rad/s, N*m, seconds, degrees C, litres, kW.
*/
#pragma once

#include <functional>
#include <vector>

namespace RoR {

/// Two friction faces with a little wind-up. Grips without creeping, and slips once asked for more than 'cap'.
struct SlipClutch
{
    float wind = 0.f;    //!< rad
    float torque = 0.f;  //!< what it carried last step
    float Step(float slip, float cap, float cap_back, float stiff, float damp, float dt);
    void  Reset() { wind = 0.f; torque = 0.f; }
};

struct PowertrainSpec
{
    bool  manual = false;
    float inertia = 0.2f;        //!< crank and flywheel
    float peak_torque = 262.f;
    float friction = 50.f;       //!< engine braking at max_rpm
    float idle_rpm = 700.f, stall_rpm = 350.f, max_rpm = 4800.f;
    float cold_idle_rpm = 1500.f;//!< until the coolant is at 55 C, then easing down to idle_rpm
    float light_rpm = 780.f;     //!< the automatic's light-foot shift points are multiples of this
    bool  diesel = false;        //!< no throttle plate (hardly any engine braking), glow plugs
    float boost_share = 0.f;     //!< turbo: how much of the torque is boost, 0 = no turbo
    float boost_lag = 1.f;       //!< seconds to spool
    float boost_rpm = 1500.f;    //!< full boost from here up
    std::vector<float> ratios;   //!< R, N, 1st, 2nd... times the axle ratio; reverse is negative
    float converter_stall_rpm = 2000.f; //!< where full throttle settles with the wheels held
    float converter_ratio = 2.0f;       //!< how much it multiplies torque from a standstill
    float oil_capacity = 4.7f, coolant_capacity = 10.f;
    float fluid_capacity = 4.6f; //!< transmission
    bool  variator = false;      //!< a scooter: belt and two pulleys that change the ratio all the time, and a clutch that flings itself out. No levers
    float var_low = 30.f, var_high = 11.f;  //!< engine turns per wheel turn, standing and flat out
    float var_light = 4200.f, var_full = 6400.f; //!< where the rollers hold the engine, hardly any gas and full throttle, rpm. Lighter rollers: higher
    float var_bite = 3000.f, var_home = 4100.f;  //!< the clutch: begins to rub, holds everything
    std::function<float(float)> curve;  //!< full-throttle torque at an rpm
};

struct PowertrainInput
{
    float throttle = 0.f, brake = 0.f, clutch = 0.f; //!< pedals, 0 = up, 1 = floored
    bool  contact = false, starter = false, may_run = true;
    float wheel_w = 0.f;         //!< driven wheels, rad/s
    float wheel_inertia = 6.f;   //!< all driven wheels together
    float road_speed = 0.f;      //!< m/s, air through the radiator
    float ambient = 20.f;
    bool  cruise = false;        //!< the cruise control works the pedal: hang on to the gear
    float extra_load = 0.f;      //!< N*m on the crank: winch and boom hydraulics
};

class Powertrain
{
public:
    enum Selector { PARK = -1, REVERSE = 0, NEUTRAL, DRIVE, SECOND, FIRST };
    enum Event { EV_STARTED = 1, EV_STALLED = 2, EV_SHIFT = 4, EV_GRIND = 8, EV_BOILED = 16, EV_SEIZED = 32, EV_CLUNK = 64 };

    void  Setup(const PowertrainSpec& spec);
    void  Step(const PowertrainInput& in, float dt);  //!< one physics step

    // --- controls
    void  Select(Selector s);              //!< automatic: P R N D 2 1
    bool  ShiftTo(int gear);               //!< manual: ask for a gear, -1 = reverse, 0 = neutral
    void  SetAutoClutch(bool on) { m_auto_clutch = on; }

    // --- state others need
    float rpm() const;
    float turboSpeed() const;    //!< 0..1, for the whistle
    bool  glowing() const { return m_glowing; }   //!< waiting for the glow plugs
    float wheelTorque() const { return m_wheel_torque; }
    int   gear() const { return m_gear; }
    int   wantedGear() const { return m_want_gear; }
    float engagement() const { return m_engagement; }   //!< 0 = engine and wheels apart, 1 = solid
    bool  shifting() const { return m_shift_t >= 0.f; }
    int   takeEvents() { int e = m_events; m_events = 0; return e; }

    PowertrainSpec spec;
    Selector selector = PARK;
    bool  running = false;
    float w_engine = 0.f;       //!< crank
    float w_input = 0.f;        //!< turbine (automatic) or gearbox input shaft (manual)
    float load_torque = 0.f;    //!< what the transmission takes from the crank
    float engine_torque = 0.f;  //!< combustion
    float mixture = 0.f;        //!< throttle including the idle governor
    float boost = 0.f;          //!< turbo, 0..1
    float launch_rpm = 0.f;     //!< two-step: standing with the pedal down it is held here, 0 = none
    bool  fuel_cut = false;     //!< the rev limiter is holding it back right now
    float glow = 0.f;           //!< diesel: glow plugs, 0 = cold, 1 = hot
    float idle_now = 700.f;     //!< what the idle governor is holding, rpm
    float lockup = 0.f;         //!< torque converter clutch, 0..1
    float ratio_now = 0.f, belt_health = 1.f, wear_belt = 0.f; //!< variator: where the belt runs, and what is left of it

    // --- fluids, heat and health; the game keeps these between sessions
    float oil = 4.7f, coolant = 10.f;          //!< litres
    float fluid = 4.6f;                        //!< litres, in the transmission
    float t_block = 20.f, t_oil = 20.f, t_trans = 20.f, t_clutch = 20.f;
    float oil_pressure = 0.f;                  //!< kPa
    float radiator = 1.f;       //!< 0 = none, 1 = new
    float engine_health = 1.f, trans_health = 1.f, clutch_health = 1.f;
    float fan = 0.f, thermostat = 0.f;
    float wear_engine = 0.f, wear_trans = 0.f, wear_clutch = 0.f; //!< since the game last collected them (it zeroes them)
    float heat_kw = 0.f;        //!< into the coolant, for the curious

private:
    void  StepAutomatic(const PowertrainInput& in, float dt);
    void  StepManual(const PowertrainInput& in, float dt);
    void  StepVariator(const PowertrainInput& in, float dt);
    void  ThinkAutomatic(const PowertrainInput& in, float dt); //!< the valve body: which gear, lock up or not
    void  StepHeat(const PowertrainInput& in, float dt);
    float IdleTarget() const;    //!< high while cold, a good deal lower in gear so it doesn't pull away by itself
    void  BeginAutoShift(int to);
    void  Converter(float w_pump, float w_turbine, float& pump, float& turbine) const;
    float Ratio(int gear) const { return spec.ratios[gear + 1]; }
    int   NumGears() const { return (int)spec.ratios.size() - 2; }
    float UpshiftRpm(int gear, float throttle) const;
    float DownshiftRpm(int gear, float throttle) const;

    SlipClutch m_lock, m_gearbox, m_clutch, m_pawl;
    float m_wheel_torque = 0.f, m_engagement = 0.f, m_conv_k = 0.f;
    int   m_gear = 0, m_old_gear = 0, m_want_gear = 0;
    float m_shift_t = -1.f, m_torque_phase = 0.f, m_carried = 0.f;
    float m_pedal = 0.f, m_lock_t = 0.f, m_since_shift = 9.f, m_think = 0.f, m_accel = 0.f, m_last_wheel_w = 0.f, m_engage = 0.f;
    float m_idle_i = 0.f, m_lost = 0.f, m_slip_kj = 0.f, m_clutch_kj = 0.f, m_heat_t = 0.f, m_burn_kj = 0.f, m_fric_kj = 0.f;
    float m_auto_pedal = 1.f, m_grind_t = 0.f, m_starved = 0.f, m_crank_t = 0.f, m_grace = 0.f, m_lug_t = 0.f, m_hold_t = 0.f, m_hold_len = 12.f, m_easy_t = 0.f;
    bool  m_auto_clutch = false, m_glowing = false;
    int   m_events = 0;
};

} // namespace RoR
