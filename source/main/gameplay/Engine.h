/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2023 Petr Ohlidal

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

#pragma once

/// @file

#include "Powertrain.h"
#include <memory>
#include "Application.h"
#include "RefCountingObject.h"

#include <Ogre.h>
#include <vector>

namespace RoR {

/// @addtogroup Gameplay
/// @{

/// @addtogroup Trucks
/// @{

/// A land vehicle engine + transmission
class Engine : public RefCountingObject<Engine>
{
    friend class ActorSpawner;
    friend class Actor; // For `get/setSimAttribute()`

public:

    Engine(float min_rpm, float max_rpm, float torque, float reverse_gear, float neutral_gear, std::vector<float> gears, float dratio, ActorPtr actor);
    ~Engine();


    void           SetEngineOptions(float einertia, char etype, float eclutch, float ctime, float stime, float pstime, float irpm, float srpm, float maximix, float minimix, float ebraking, bool diesel = false, float coldidle = -1.f);
    void           SetTurboOptions(int type, float tinertiaFactor, int nturbos, float param1, float param2, float param3, float param4, float param5, float param6, float param7, float param8, float param9, float param10, float param11);
    
    /// @name Definition; keyword 'engine'
    /// @{
    float          getShiftDownRPM() const { return m_engine_shiftup_rpm; } //!< Shift down RPM ('engine' attr #1)
    float          getShiftUpRPM() const { return m_engine_max_rpm; } //!< Shift up RPM ('engine' attr #2)
    float          getEngineTorque() const { return m_engine_torque; } //!< Torque in N/m ('engine' attr #3)
    float          getDiffRatio() const { return m_diff_ratio; } //!< Global gear ratio ('engine' attr #4)
    float          getGearRatio(int pos); //!< -1=R, 0=N, 1... ('engine' attrs #5[R],#6[N],#7[1]...)
    int            getNumGears() const { return m_num_gears; }
    int            getNumGearsRanges() const { return getNumGears() / 6 + 1; }
    /// @}

    /// @name Definition, Keyword 'engoption'
    /// @{
    float          getEngineInertia() const { return m_engine_inertia; } //!< ('engoption' attr #1)
    char           getEngineType() const { return m_engine_type; } //!< 't' = truck (default), 'c' = car, 'e' = electric car ('engoption' attr #2)
    bool           isElectric() const { return m_engine_is_electric; }
    bool           hasAir() const { return m_engine_has_air; }
    bool           hasTurbo() const { return m_engine_has_turbo; }
    float          getClutchForce() const { return m_clutch_force; } //!< ('engoption' attr #3)
    float          getShiftTime() const { return m_shift_time; } //!< Time (in seconds) that it takes to shift ('engoption' attr #4)
    float          getClutchTime() const { return m_clutch_time; } //!< Time (in seconds) the clutch takes to apply ('engoption' attr #5)
    float          getPostShiftTime() const { return m_post_shift_time; } //!< Time (in seconds) until full torque is transferred ('engoption' attr #6)
    float          getStallRPM() const { return m_engine_stall_rpm; } //!< ('engoption' attr #7)
    float          getIdleRPM() const { return m_engine_idle_rpm; } //!< ('engoption' attr #8)
    float          getMaxIdleMixture() const { return m_max_idle_mixture; } //!< Maximum throttle to maintain the idle RPM ('engoption' attr #9)
    float          getMinIdleMixture() const { return m_min_idle_mixture; } //!< Minimum throttle to maintain the idle RPM ('engoption' attr #10)
    float          getBrakingTorque() const { return m_braking_torque; }
    /// @}

    /// @name Definition, Keyword 'torquecurve'
    /// @{
    TorqueCurve*   getTorqueCurve() { return m_torque_curve; }
    /// @}
    
    /// @name General state getters
    /// @{
    float          getAcc();
    float          getClutch() const { return m_cur_clutch; };
    float          getCrankFactor();
    float          getRPM() { return m_cur_engine_rpm; }
    float          getSmoke();
    float          getTorque();
    float          getTurboPSI();
    SimGearboxMode getAutoMode();
    int            getGear();
    int            getGearRange();
    bool           isRunning() { return m_engine_is_running; }
    // Rig It: fuel (litres). Electric engines don't use it.
    float          getFuel() const { return m_fuel; }
    float          getFuelCapacity() const { return m_fuel_capacity; }
    void           holdStarter() { m_script_starter = true; }                                                             //!< Rig It: a hand on the key, for this frame
    void           setStartBlocked(bool v) { m_start_blocked = v; if (v && m_engine_is_running) this->stopEngine(); } //!< Rig It: no key, dead battery...
    void           switchOff();                            //!< Rig It: engine off and silent, key still in; the pedal starts it again
    void           takeOver(Engine& old);                  //!< Rig It: same engine, rebuilt vehicle
    void           setStarterOff(bool v) { m_no_starter = v; }    //!< Rig It: no electric starter that works, but a kick lever does it
    bool           isStartBlocked() const { return m_start_blocked; }
    bool           m_script_starter = false;
    void           setFuel(float litres);
    float          addFuel(float litres);          //!< Returns how much actually went in
    void           setFuelCapacity(float litres);
    float          getFuelRate() const { return m_fuel_rate; }  //!< Litres per hour right now
    bool           hasContact() { return m_contact; } //!< Ignition
    bool           isStarterOn() const { return m_starter; }
    void           hearKey(bool contact, bool starter);     //!< Rig It: somebody else turns the key, on another PC. Before pushNetworkState()
    float          getCurEngineTorque() { return m_cur_engine_torque; }
    float          getInputShaftRPM() { return m_cur_wheel_revolutions * m_gear_ratios[m_cur_gear + 1]; }
    float          getDriveRatio() { return m_gear_ratios[m_cur_gear + 1]; }
    float          getEnginePower() { return getEnginePower(m_cur_engine_rpm); }
    float          getEnginePower(float rpm);
    float          getTurboPower();
    float          getIdleMixture();
    float          getPrimeMixture();
    int            getAutoShift();
    float          getAccToHoldRPM(); //!< estimate required throttle input to hold the current rpm
    float          getWheelSpin() const { return m_cur_wheel_revolutions; } //!< Wheel RPM
    /// @}

    /// @name Shifting diagnostic
    /// @{
    float          getPostShiftClock() { return m_post_shift_clock; }
    float          getShiftClock() { return m_shift_clock; }
    bool           isPostShifting() { return m_post_shifting != 0; }
    bool           isShifting() { return m_shifting != 0; }
    int            getShifTargetGear() { return m_shift_val; }
    float          getAutoShiftBehavior() { return m_shift_behaviour; }
    int            getUpshiftDelayCounter() { return m_upshift_delay_counter; }
    int            getKickdownDelayCounter() { return m_kickdown_delay_counter; }
    /// @}

    /// @name General state changes
    /// @{
    void           pushNetworkState(float engine_rpm, float acc, float clutch, int gear, bool running, bool contact, char auto_mode, char auto_select = -1);
    void           setAcc(float val);
    void           autoSetAcc(float val);
    void           setClutch(float clutch) { m_cur_clutch = clutch; }
    void           setRPM(float rpm);
    void           setWheelSpin(float rpm);
    void           setAutoMode(SimGearboxMode mode);
    void           setPrime(bool p);
    void           setHydroPump(float work);
    void           setManualClutch(float val);
    void           setTCaseRatio(float ratio);   //!< Set current transfer case gear (reduction) ratio
    void           toggleContact();              //!< Ignition
    void           offStart();                   //!< Quick start of vehicle engine.
    void           startEngine();                //!< Quick engine start. Plays sounds.
    void           stopEngine();                 //!< stall engine
    /// @}

    /// @name Shifting
    /// @{
    void           toggleAutoMode();
    void           autoShiftDown();
    void           autoShiftSet(int mode);
    void           autoShiftUp();
    void           setGear(int v);               //!< low level gear changing (bypasses shifting logic)
    void           setGearRange(int v);          //!< low level gear changing (bypasses shifting logic)
    void           shift(int val);               //!< Changes gear by a relative offset. Plays sounds.
    void           shiftTo(int val);             //!< Changes gear to given value. Plays sounds.
    /// @}

    /// @name Updates
    /// @{
    void           updateShifts();             //!< Changes gears. Plays sounds.
    void           UpdateEngine(float dt, int doUpdate);
    void           UpdateEngineAudio();
    void           UpdateInputEvents(float dt);
    /// @}

    enum autoswitch
    {
        PARK = -1, //!< Rig It: only engines with a powertrain
        REAR,
        NEUTRAL,
        DRIVE,
        TWO,
        ONE,
        MANUALMODE
    };

    enum turbomode
    {
        OLD,
        NEW
    };

    /// @name Rig It: engines of type 'a' and 'm' (see EnginePowertrain.cpp and Powertrain.h). Everything is harmless on other engines.
    /// @{
    bool           hasPowertrain() const { return m_power != nullptr; }
    bool           isManual() const { return m_power && m_power->spec.manual; }
    float          getCoolantTemp() const { return m_power ? m_power->t_block : 20.f; }
    float          getOilTemp() const { return m_power ? m_power->t_oil : 20.f; }
    float          getTransmissionTemp() const { return m_power ? m_power->t_trans : 20.f; }
    float          getClutchTemp() const { return m_power ? m_power->t_clutch : 20.f; }
    float          getOilPressure() const { return m_power ? m_power->oil_pressure : 0.f; } //!< kPa
    float          getOil() const { return m_power ? m_power->oil : 0.f; }                  //!< litres
    float          getOilCapacity() const { return m_power ? m_power->spec.oil_capacity : 0.f; }
    float          getCoolant() const { return m_power ? m_power->coolant : 0.f; }
    float          getCoolantCapacity() const { return m_power ? m_power->spec.coolant_capacity : 0.f; }
    float          getBoost() const { return m_power ? m_power->boost : 0.f; }                 //!< turbo, 0..1
    float          getIdleNow() const { return m_power ? m_power->idle_now : m_engine_idle_rpm; } //!< what it is idling at now: high while cold
    bool           isGlowing() const { return m_power && m_power->glowing(); }                 //!< a cold diesel waiting for its glow plugs
    float          getLockup() const { return m_power ? m_power->lockup : 0.f; }
    float          getTurbineRPM() const { return m_power ? m_power->w_input * 9.5492966f : 0.f; }
    float          addOil(float litres);
    /// Upgrades: torque at the bottom and at the top of the range times this, redline up by so many rpm, the turbo's lag times this
    void           setLaunch(float rpm) { if (m_power) m_power->launch_rpm = rpm; } //!< two-step, see Powertrain
    void           setTune(float low, float top, float more_rpm, float lag);
    float          getTorqueAt(float rpm);     //!< N*m at full throttle, with full boost
    float          addCoolant(float litres);
    float          addTransFluid(float litres);
    float          getTransFluid() const { return m_power ? m_power->fluid : 0.f; }
    float          getTransFluidCapacity() const { return m_power ? m_power->spec.fluid_capacity : 0.f; }
    void           setTemperatures(float coolant, float oil, float trans);
    void           setHealth(float engine, float trans, float clutch, float radiator); //!< 0..1 each; radiator 0 = taken out
    float          takeWearEngine();        //!< wear since the last call
    float          takeWearTransmission();
    float          takeWearClutch();
    int            takeDriveEvents();       //!< Powertrain::Event bits since the last call
    float          getClutchPedal() const { return m_clutch_pedal; }
    void           stopToLeave() { m_leaving = true; } //!< Brake to a stop and put it in park; the gas pedal cancels it
    bool           isLeaving() const { return m_leaving; }
    void           getSettled() { m_leaving = false; } //!< Somebody got in: the lever is theirs
    bool           hasVariator() const { return m_power && m_power->spec.variator; }
    void           setVariator(float light, float full, float low, float high, float bite, float home); //!< rollers, pulleys and clutch springs: rpm, rpm, engine turns per wheel turn twice, rpm, rpm
    float          getVariator() const { return m_power ? m_power->ratio_now : 0.f; }
    void           setBeltHealth(float h) { if (m_power) m_power->belt_health = h; }
    float          takeWearBelt() { if (!m_power) return 0.f; const float w = m_power->wear_belt; m_power->wear_belt = 0.f; return w; }
    bool           isWalkingBack() const { return m_walk; }  //!< sitting on a scooter, pushing it backward with the feet
    /// @}

private:

    void           SetupPowertrain(bool manual, float a3, float a4, float oil, float coolant, bool diesel, float coldidle);
    void           SetupVariator(float bite, float spread);
    void           PowertrainReady();
    void           StepPowertrain(float dt, int doUpdate);
    void           SelectPowertrain(int mode);
    void           SyncPowertrain();
    void           takeOverPowertrain(Engine& old);
    void           PowertrainInputs(float dt, float& accl, float& brake);
    bool           ShiftPowertrain(int gear);
    SimGearboxMode PowertrainMode(SimGearboxMode wanted) const;

    bool           m_walk = false;
    std::unique_ptr<Powertrain> m_power;
    float          m_tune_red = 0.f, m_tune_lag = 0.f; //!< as built
    bool           m_power_ready = false, m_gas_key = false, m_clutch_key = false, m_s_was_down = false, m_hold = false, m_leaving = false;
    float          m_gas = 0.f, m_foot_brake = 0.f, m_clutch_pedal = 0.f, m_s_released = 9.f;
    int            m_power_events = 0;

    // Vehicle
    ActorPtr         m_actor;

    // Gearbox
    float          m_ref_wheel_revolutions; //!< Gears; estimated wheel revolutions based on current vehicle speed along the longi. axis
    float          m_cur_wheel_revolutions; //!< Gears; measured wheel revolutions
    int            m_cur_gear;              //!< Gears; Current gear {-1 = reverse, 0 = neutral, 1...21 = forward} 
    int            m_cur_gear_range;        //!< Gears
    int            m_num_gears;             //!< Num. forward gears
    std::vector<float> m_gear_ratios;       //!< [R|N|1|...] ('engine' attrs #4[global],#5[R],#6[N],#7[1]...)

    // Clutch
    float          m_clutch_force;          //!< ('engoption' attr #3)
    float          m_clutch_time;           //!< Time (in seconds) the clutch takes to apply ('engoption' attr #5)
    float          m_cur_clutch;
    float          m_cur_clutch_torque;

    // Engine
    bool           m_engine_is_electric;    //!< Engine attribute
    bool           m_engine_has_air;        //!< Engine attribute
    bool           m_engine_has_turbo;      //!< Engine attribute
    int            m_engine_turbo_mode;     //!< Engine attribute
    bool           m_engine_is_running;     //!< Engine state
    bool           m_start_blocked = false, m_no_starter = false; //!< Rig It
    bool           m_key_pressed = false;   //!< Rig It
    bool           m_blow_ready = false;     //!< Rig It: boost in the pipes, waiting for the foot to come off
    float          m_fuel_capacity = 60.f;  //!< Rig It: tank size, litres
    float          m_fuel = 60.f;           //!< Rig It: litres in the tank
    float          m_fuel_rate = 0.f;       //!< Rig It: current use, litres per hour
    char           m_engine_type;           //!< 't' = truck (default), 'c' = car ('engoption' attr #2)
    float          m_braking_torque;        //!< Engine attribute
    float          m_cur_acc;               //!< Engine
    float          m_cur_engine_rpm;        //!< Engine
    float          m_cur_engine_torque;     //!< Engine
    float          m_diff_ratio;            //!< Global gear ratio ('engine' attr #4) 
    float          m_tcase_ratio;           //!< Engine
    float          m_engine_torque;         //!< Torque in N/m ('engine' attr #3) 
    float          m_hydropump_state;       //!< Engine
    float          m_min_idle_mixture;      //!< Minimum throttle to maintain the idle RPM ('engoption' attr #10)
    float          m_max_idle_mixture;      //!< Maximum throttle to maintain the idle RPM ('engoption' attr #9)
    float          m_engine_inertia;        //!< ('engoption' attr #1)
    float          m_engine_max_rpm;        //!< Shift up RPM ('engine' attr #2)
    float          m_engine_shiftup_rpm;        //!< Shift down RPM ('engine' attr #1)
    float          m_engine_idle_rpm;       //!< ('engoption' attr #8)
    float          m_engine_stall_rpm;      //!< ('engoption' attr #7)
    bool           m_engine_is_priming;     //!< Engine
    TorqueCurve*   m_torque_curve;
    float          m_air_pressure;

    // Ignition
    bool           m_contact;               //!< Ignition switch is in ON/RUN position.
    bool           m_starter;               //!< Ignition switch is in START position.

    // Shifting
    float          m_post_shift_time;       //!< Time (in seconds) until full torque is transferred ('engoption' attr #6)
    float          m_post_shift_clock;
    float          m_shift_time;            //!< Time (in seconds) that it takes to shift ('engoption' attr #4)
    float          m_shift_clock;
    int            m_post_shifting;
    int            m_shifting;
    int            m_shift_val;

    // Auto transmission
    SimGearboxMode m_auto_mode;
    autoswitch     m_autoselect;
    float          m_auto_cur_acc;
    float          m_full_rpm_range;
    float          m_one_third_rpm_range;
    float          m_half_rpm_range;
    float          m_shift_behaviour;
    int            m_upshift_delay_counter;
    int            m_kickdown_delay_counter;
    std::deque<float> m_rpms;
    std::deque<float> m_accs;
    std::deque<float> m_brakes;

    // Turbo
#define MAXTURBO 4
    int            m_turbo_ver;
    float          m_cur_turbo_rpm[MAXTURBO];
    float          m_turbo_inertia_factor;
    int            m_num_turbos;
    int            m_max_turbo_rpm;
    float          m_engine_addi_torque[MAXTURBO];
    float          m_turbo_engine_rpm_operation;
    bool           m_turbo_has_bov;
    float          m_turbo_bov_rpm[MAXTURBO];
    int            m_min_bov_psi;
    bool           m_turbo_has_wastegate;
    float          m_min_wastegate_psi;
    bool           m_turbo_flutters;
    float          m_turbo_wg_threshold_p;
    float          m_turbo_wg_threshold_n;
    bool           m_turbo_has_antilag;
    float          m_antilag_min_rpm;
    float          m_antilag_rand_chance;
    float          m_antilag_power_factor;
};

/// @} // addtogroup Trucks
/// @} // addtogroup Gameplay

} // namespace RoR
