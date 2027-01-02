/*
    Rig It: engine, automatic and manual transmission, heat and oil. See Powertrain.h.
    License: GPL-3.0-or-later (part of the Rigs of Rods based engine).
*/
#include "Powertrain.h"

#include <algorithm>
#include <cmath>

using namespace RoR;

namespace {
const float RPM = 9.5492966f; // rad/s -> rpm
float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }
float lerpf(float a, float b, float t) { return a + (b - a) * t; }
float ramp(float v, float a, float b) { return clampf((v - a) / (b - a), 0.f, 1.f); } // 0 at a, 1 at b
float approach(float v, float to, float step) { return v < to ? std::min(to, v + step) : std::max(to, v - step); }
const float SHAFT_K = 3000.f, SHAFT_C = 6.f;
}

float SlipClutch::Step(float slip, float cap, float cap_back, float stiff, float damp, float dt)
{
    wind += slip * dt;
    torque = stiff * wind + damp * slip;
    if (torque > cap)            { torque = cap;       wind = (torque - damp * slip) / stiff; }
    else if (torque < -cap_back) { torque = -cap_back; wind = (torque - damp * slip) / stiff; }
    return torque;
}

void Powertrain::Setup(const PowertrainSpec& s)
{
    spec = s;
    const float w = s.converter_stall_rpm / RPM;
    m_conv_k = s.curve(s.converter_stall_rpm) / (w * w); // the pump takes all the engine has at that speed
    oil = s.oil_capacity; coolant = s.coolant_capacity; fluid = s.fluid_capacity;
    selector = s.manual ? NEUTRAL : PARK;
}

float Powertrain::rpm() const { return w_engine * RPM; }
float Powertrain::turboSpeed() const { return spec.boost_share > 0.f ? 0.22f * clampf(w_engine * RPM / spec.max_rpm, 0.f, 1.f) + 0.78f * std::sqrt(std::max(0.f, boost)) : 0.f; }

float Powertrain::IdleTarget() const
{
    const float high = (spec.cold_idle_rpm - spec.idle_rpm) * (1.f - ramp(t_block, 55.f, 80.f));
    const bool in_gear = spec.variator ? false : spec.manual ? m_want_gear != 0 : selector != PARK && selector != NEUTRAL;
    return spec.idle_rpm + (in_gear ? 0.28f : 1.f) * high;
}

// ---------------------------------------------------------------- one step of everything

void Powertrain::Step(const PowertrainInput& in, float dt)
{
    if (spec.variator) this->StepVariator(in, dt); else if (spec.manual) this->StepManual(in, dt); else this->StepAutomatic(in, dt);

    const float now = this->rpm();
    const float cold = ramp(t_oil, 70.f, 0.f);           // 1 = freezing cold
    if (running) idle_now = approach(idle_now, this->IdleTarget(), dt * 900.f); else idle_now = this->IdleTarget();
    const float idle = idle_now;
    const float full = spec.curve(now);

    // the idle governor: gives whatever it takes to hold idle, within reason
    if (running)
    {
        const float err = (idle - now) / idle;
        const float rich = 1.f / (1.f - spec.boost_share * (1.f - boost)); // a turbo engine without boost needs a bigger shot
        m_idle_i = clampf(m_idle_i + err * dt * 0.9f, 0.f, (spec.diesel ? 0.45f : 0.32f) * rich);
        if (now > idle * 1.4f) m_idle_i = std::min(m_idle_i, 0.10f);
        const float hold = now < idle * 1.25f ? clampf(m_idle_i + (spec.diesel ? 2.2f : 1.1f) * err, 0.f, spec.diesel ? 1.f : 0.48f) : 0.f; // a diesel's governor doesn't give up easily: it walks away without any gas
        mixture = std::max(in.throttle, hold);
    }
    else { mixture = 0.f; m_idle_i = 0.10f; }

    float torque = 0.f;                                  // on the crank, besides what the transmission takes
    engine_torque = 0.f;
    // friction and pumping: more with revs, with a closed throttle, with cold oil, and a lot more with none
    const float pumping = spec.diesel ? 0.50f : 1.f - 0.75f * mixture; // a diesel has nothing to suck against, so it hardly holds back
    const float drag = spec.friction * (0.12f + 0.88f * now / spec.max_rpm * pumping) * (1.f + 1.2f * cold) + m_starved * spec.peak_torque * 0.9f;
    torque -= drag * clampf(now / 60.f, -1.f, 1.f);

    // turbo: the harder it works and the faster it turns, the more exhaust there is to spin it, and that takes a moment
    if (spec.boost_share > 0.f)
    {
        const float flow = running ? ramp(now, spec.boost_rpm * 0.5f, spec.boost_rpm) : 0.f;
        const float want = flow * clampf(1.25f * mixture - 0.12f, 0.f, 1.f);
        boost += (want - boost) * clampf(dt / (want > boost ? spec.boost_lag * (1.5f - flow) : 0.45f), 0.f, 1.f);
    }

    if (running && in.contact)
    {
        const float sick = (1.f - 0.45f * ramp(t_block, 122.f, 140.f)) * (0.75f + 0.25f * ramp(engine_health, 0.f, 0.5f)); // pinging hot, or worn out
        // the rev limiter. Gas: the computer stops the fuel a little past the redline and lets it back a little under, so it stutters there.
        // Diesel: the governor in the pump just gives less and less
        const bool step = launch_rpm > 0.f && !spec.diesel && in.throttle > 0.8f && std::abs(in.road_speed) < 1.2f; const float red = step ? std::min(launch_rpm, spec.max_rpm) : spec.max_rpm;
        fuel_cut = !spec.diesel && (fuel_cut ? now > red * 0.985f : now > red * (step ? 1.005f : 1.03f));
        const float limiter = spec.diesel ? 1.f - ramp(now, spec.max_rpm * 1.00f, spec.max_rpm * 1.06f) : fuel_cut ? 0.f : 1.f;
        engine_torque = full * mixture * sick * limiter * (1.f - spec.boost_share * (1.f - boost));
        torque += engine_torque;
    }
    if (in.contact && in.starter && !running && m_starved < 0.5f) // a geared motor: strong, and out of breath at 230 rpm
    {
        torque += std::max(0.f, 0.45f * spec.peak_torque * (1.f - now / (240.f - 60.f * cold)));
    }

    // it catches once it has turned over for a moment, whether the starter or the road is turning it
    if (!running && in.contact && in.may_run && m_starved < 0.5f && now > 140.f) m_crank_t += dt; else m_crank_t = std::max(0.f, m_crank_t - 3.f * dt);
    m_grace = running ? m_grace - dt : 1.2f;
    // a cold diesel wants its glow plugs hot first; without them it cranks and cranks
    const float chill = ramp(t_block, 50.f, 0.f);
    if (spec.diesel) glow = in.contact && !running && chill > 0.f ? std::min(1.f, glow + dt / (1.5f + 5.f * chill)) : std::max(0.f, glow - dt / 15.f);
    m_glowing = spec.diesel && in.contact && !running && chill > 0.f && glow < 0.98f;
    const float crank = spec.diesel ? 0.65f + chill * (0.7f + 4.5f * (1.f - glow)) + 1.0f * (1.f - engine_health) : (spec.variator ? 0.5f : 1.f) * (0.55f + 0.6f * cold) + 0.8f * (1.f - engine_health); // a small single is there at once
    if (running && ((now < spec.stall_rpm && m_grace < 0.f) || now < 60.f || !in.contact || !in.may_run))
    {
        running = false;
        if (in.contact && in.may_run) m_events |= EV_STALLED;
    }
    else if (!running && m_crank_t > (in.starter ? crank : 0.3f))
    {
        running = true; m_crank_t = 0.f; m_grace = 1.2f;
        m_idle_i = 0.24f;
        m_events |= EV_STARTED;
    }

    // Standing still with the engine off, compression holds the crank until something pulls harder than that.
    // It may be dragged backwards, rolling back in gear.
    torque -= load_torque + in.extra_load * clampf(now / 200.f, 0.f, 1.f);
    if (!running && std::fabs(w_engine) < 2.f && std::fabs(torque) < 0.32f * spec.peak_torque && !(in.contact && in.starter)) w_engine = 0.f;
    else w_engine += torque / spec.inertia * dt;
    if (running) w_engine = std::max(0.f, w_engine);

    // heat bookkeeping, evaluated 50 times a second
    m_burn_kj += std::max(0.f, engine_torque) * w_engine * dt * 0.001f;
    m_fric_kj += drag * w_engine * dt * 0.001f;
    m_heat_t += dt;
    if (m_heat_t >= 0.02f) { this->StepHeat(in, m_heat_t); m_heat_t = 0.f; }
}

// ---------------------------------------------------------------- automatic

void Powertrain::Converter(float wp, float wt, float& pump, float& turbine) const
{
    // Oil thrown from the pump onto the turbine: torque goes with the square of the pump's speed. The stator multiplies it while the
    // turbine is slow and freewheels once it has nearly caught up. Driven backwards (coasting) it couples more loosely, one to one.
    if (wp >= wt)
    {
        const float sr = wp > 1.f ? clampf(wt / wp, -1.f, 1.f) : 1.f;
        const float s = std::max(0.f, sr), s2 = s * s;
        pump = m_conv_k * wp * wp * (1.f - s2 * s2 * s2);
        turbine = pump * std::max(1.f, lerpf(spec.converter_ratio, 1.f, s / 0.86f));
    }
    else
    {
        const float sr = wt > 1.f ? wp / wt : 1.f;
        pump = turbine = -0.55f * m_conv_k * wt * wt * (1.f - sr * sr * sr);
    }
}

float Powertrain::UpshiftRpm(int g, float a) const   // engine speed in gear g at which the next one takes over
{
    static const float LIGHT[] = {1.75f, 1.95f, 2.35f, 2.35f, 2.35f};
    const float lo = spec.light_rpm * LIGHT[std::min(g - 1, 4)], hi = spec.max_rpm * 0.93f;
    return lerpf(lo, hi, std::pow(a, 1.6f));
}

float Powertrain::DownshiftRpm(int g, float a) const // engine speed it would have in gear g, below which it drops back to g
{
    static const float LIGHT[] = {1.20f, 1.25f, 1.70f, 1.70f, 1.70f};
    const float lo = spec.light_rpm * LIGHT[std::min(g - 1, 4)], hi = spec.max_rpm * 0.80f;
    return lerpf(lo, hi, std::pow(a, 2.4f));
}

void Powertrain::Select(Selector s)
{
    if (s == selector) return;
    const bool was = selector == PARK || selector == NEUTRAL;
    selector = s;
    if (was || s == PARK || s == NEUTRAL || s == REVERSE) { m_gear = 0; m_shift_t = -1.f; m_engage = 0.f; }
    m_pawl.Reset();
}

void Powertrain::BeginAutoShift(int to)
{
    m_old_gear = m_gear; m_want_gear = to;
    m_shift_t = 0.f; m_since_shift = 0.f;
    m_carried = std::fabs(m_gearbox.torque);
    m_torque_phase = to > m_gear ? 0.12f : 0.f;
    if (to < m_gear) { m_gear = to; m_gearbox.Reset(); m_events |= EV_SHIFT; }
}

void Powertrain::ThinkAutomatic(const PowertrainInput& in, float dt)
{
    m_pedal += (in.throttle - m_pedal) * clampf(dt / (in.throttle > m_pedal ? 0.12f : 0.45f), 0.f, 1.f);
    m_accel += ((in.wheel_w - m_last_wheel_w) / dt - m_accel) * clampf(dt / 0.3f, 0.f, 1.f);
    m_last_wheel_w = in.wheel_w;
    m_since_shift += dt;

    if (selector == PARK || selector == NEUTRAL) { m_gear = 0; return; }
    if (selector == REVERSE)
    {
        if (m_gear != -1 && in.wheel_w < 5.f) { m_gear = -1; m_engage = 0.f; m_gearbox.Reset(); m_events |= EV_CLUNK; } // not while rolling forward
        return;
    }
    if (m_gear < 1)
    {
        if (in.wheel_w > -5.f)
        {
            m_gear = 1; // or whichever suits the speed it's already doing
            while (m_gear < NumGears() && in.wheel_w * Ratio(m_gear) * RPM > this->UpshiftRpm(m_gear, 0.3f)) m_gear++;
            m_engage = 0.f; m_gearbox.Reset(); m_events |= EV_CLUNK;
        }
        return;
    }
    if (m_shift_t >= 0.f) return;

    const int highest = selector == FIRST ? 1 : selector == SECOND ? std::min(2, NumGears()) : NumGears();
    // On cruise a hill or a heavy load only means more gas. It gives a lower gear when the speed really drops, not because the pedal is down
    const float a = in.cruise ? 0.55f * m_pedal : m_pedal, w = in.wheel_w;
    const float here = w * Ratio(m_gear) * RPM;

    if (m_gear > highest) // pulled the lever down: as soon as the engine can take it
    {
        if (w * Ratio(m_gear - 1) * RPM < spec.max_rpm * 0.95f) this->BeginAutoShift(m_gear - 1);
        return;
    }
    if (m_gear < highest && here > spec.max_rpm * 1.03f) { this->BeginAutoShift(m_gear + 1); return; } // in 2 and 1 it stays where the lever says, down any hill; minding the engine is the driver's job then

    if (m_gear > 1 && m_since_shift > 0.45f)
    {
        const float below = w * Ratio(m_gear - 1) * RPM;
        // lugging: foot well down, still losing speed
        m_lug_t = m_pedal > (in.cruise ? 0.90f : 0.60f) && m_accel < -0.35f ? m_lug_t + dt : 0.f;
        const bool lug = m_lug_t > (in.cruise ? 3.f : 0.8f) && m_since_shift > 1.2f && below < spec.max_rpm * 0.86f;
        if (lug) { m_hold_t = m_hold_len; m_hold_len = std::min(90.f, m_hold_len * 2.f); } // it couldn't pull that gear on this hill: wait longer each time
        if (below < this->DownshiftRpm(m_gear - 1, a) || lug) { this->BeginAutoShift(m_gear - 1); return; }
    }
    m_easy_t = a < 0.45f ? m_easy_t + dt : 0.f;
    if (m_easy_t > 1.f) { m_hold_t = 0.f; m_hold_len = 12.f; }
    m_hold_t -= dt;
    if (m_gear < highest && m_since_shift > (m_old_gear > m_gear ? 1.6f : 0.6f) && in.brake < 0.3f)
    {
        if (here > (m_hold_t > 0.f ? spec.max_rpm : this->UpshiftRpm(m_gear, a)))
        {
            // only if the next gear can carry this load with something in hand, or it would be back down in a moment
            const float next = w * Ratio(m_gear + 1) * RPM;
            const float need = std::max(0.f, m_gearbox.torque) * Ratio(m_gear);
            if (a > 0.85f || spec.curve(next) * Ratio(m_gear + 1) * 0.92f > need) this->BeginAutoShift(m_gear + 1);
        }
    }
}

void Powertrain::StepAutomatic(const PowertrainInput& in, float dt)
{
    const float It = 0.06f;
    m_think += dt;
    if (m_think >= 0.01f) { this->ThinkAutomatic(in, m_think); m_think = 0.f; }

    float tp, tt;
    this->Converter(w_engine, w_input, tp, tt);
    // it runs on its fluid: with half of it gone the pump draws air, with none nothing turns the wheels
    const float primed = ramp(fluid, 0.12f * spec.fluid_capacity, 0.60f * spec.fluid_capacity);
    tp *= primed; tt *= primed;

    // the converter clutch: third gear and up, warm, steady, not straining
    const bool may_lock = m_gear >= 3 && m_shift_t < 0.f && m_since_shift > 1.2f && t_oil > 35.f && m_pedal < 0.70f && in.brake < 0.05f
        && w_input * RPM > spec.light_rpm * 1.55f && running;
    lockup = approach(lockup, may_lock ? 1.f : 0.f, dt / (may_lock ? 0.7f : 0.12f));
    const float lock_cap = lockup * lockup * spec.peak_torque * 1.1f * primed;
    const float tl = lock_cap > 0.f ? m_lock.Step(w_engine - w_input, lock_cap, lock_cap, 1500.f, 5.f, dt) : (m_lock.Reset(), 0.f);

    load_torque = tp + tl;
    const float into = tt + tl;

    // gear clutches
    const float strong = spec.peak_torque * spec.converter_ratio * 1.5f * (0.25f + 0.75f * ramp(trans_health, 0.f, 0.35f)) * (1.f - 0.6f * ramp(t_trans, 140.f, 170.f)) * primed * primed;
    float tg = 0.f, out = 0.f;
    if (m_gear == 0)
    {
        m_gearbox.Reset();
        w_input += (into - 0.04f * w_input) / It * dt;
        m_engagement = 0.f;
    }
    else
    {
        m_engage = std::min(1.f, m_engage + dt / (0.45f + (m_engage < 0.6f ? 1.4f * ramp(w_engine * RPM, 850.f, 1500.f) * (1.f - m_pedal) : 0.f))); // the soft thump of going into gear, softer still from a high cold idle
        float cap = strong * m_engage * m_engage, back = cap, scale = 1.f;
        if (m_gear == 1 && selector == DRIVE) back = std::min(cap, 12.f); // first gear in D freewheels
        if (m_shift_t >= 0.f)
        {
            m_shift_t += dt;
            if (m_shift_t < m_torque_phase) // torque phase: the new clutch takes over the load, speeds haven't changed yet
            {
                scale = lerpf(1.f, Ratio(m_want_gear) / Ratio(m_gear), m_shift_t / m_torque_phase);
            }
            else
            {
                if (m_gear != m_want_gear) { m_gear = m_want_gear; m_gearbox.Reset(); m_events |= EV_SHIFT; }
                const float t = m_shift_t - m_torque_phase, slip = w_input - in.wheel_w * Ratio(m_gear);
                if (m_gear > m_old_gear)
                {
                    // inertia phase: the new clutch drags the turbine down, line pressure rising with throttle
                    cap = std::min(cap, std::max(std::fabs(into), 0.5f * m_carried) + (18.f + 70.f * m_pedal) + 420.f * t);
                    back = cap;
                }
                else
                {
                    // let go, let it rev up to meet the lower gear, then catch
                    cap = std::min(cap, slip < -3.f ? 0.f : 25.f + 900.f * t);
                    back = std::min(back, 14.f + 160.f * t * t);
                }
                if ((std::fabs(slip) < 2.5f && t > 0.06f) || t > 1.3f) m_shift_t = -1.f;
            }
        }
        tg = m_gearbox.Step(w_input - in.wheel_w * Ratio(m_gear), cap, back, SHAFT_K, SHAFT_C, dt);
        w_input += (into - tg - 0.02f * w_input) / It * dt;
        out = tg * Ratio(m_gear) * scale;
        m_engagement = lockup > 0.5f ? 1.f : w_engine > 5.f ? clampf(w_input / w_engine, 0.f, 1.f) : 0.f;
    }
    const float loss = 0.06f * std::fabs(out);
    out -= out > 0.f ? loss : -loss;

    if (selector == PARK) // the pawl; at speed it only rattles over the teeth
    {
        const float hold = std::fabs(in.wheel_w) < 6.f ? 7000.f : 60.f;
        out -= m_pawl.Step(in.wheel_w, hold, hold, 60000.f, 500.f, dt);
    }
    m_wheel_torque = out;

    // what didn't come out the back is heat in the fluid
    const float slip_kw = std::fabs(tp * w_engine - tt * w_input) + std::fabs(tl * (w_engine - w_input)) + std::fabs(tg * (w_input - in.wheel_w * (m_gear ? Ratio(m_gear) : 0.f)));
    m_slip_kj += (slip_kw + loss * std::fabs(in.wheel_w) * 0.6f + 0.02f * w_input * w_input) * dt * 0.001f;
}

// ---------------------------------------------------------------- manual

bool Powertrain::ShiftTo(int g)
{
    if (g < -1 || g > NumGears() || g == m_want_gear) return false;
    m_old_gear = m_gear; m_want_gear = g; m_shift_t = 0.f; m_grind_t = 0.f;
    if (!m_auto_clutch) { m_gear = 0; m_gearbox.Reset(); } // the lever comes out of gear at once
    return true;
}

void Powertrain::StepManual(const PowertrainInput& in, float dt)
{
    const float Ii = 0.03f;
    float pedal = in.clutch;
    float w_out = in.wheel_w * (m_want_gear ? Ratio(m_want_gear) : 0.f);

    if (m_auto_clutch) // someone else's left foot
    {
        if (m_want_gear > 1 && std::fabs(in.wheel_w) < 1.5f && m_shift_t < 0.f) this->ShiftTo(1);
        const bool changing = m_gear != m_want_gear;
        const float in_gear = m_gear ? in.wheel_w * Ratio(m_gear) * RPM : 0.f;
        const float low = std::max(spec.light_rpm, idle_now);
        float want = 0.f;
        if (changing || m_gear == 0) want = 1.f;
        else if (in_gear < low * 1.15f) // pulling away or stopping: slip it at the bite point, more grip as the revs come up
        {
            const float launch = low * (1.15f + 0.9f * in.throttle);
            want = in.throttle < 0.03f ? 1.f : lerpf(0.80f, 0.26f, ramp(w_engine * RPM, low, launch));
        }
        m_auto_pedal = approach(m_auto_pedal, want, dt / (want > m_auto_pedal ? 0.10f : in_gear < low * 1.15f ? 0.35f : 0.28f));
        pedal = m_auto_pedal;
        if (changing && m_auto_pedal > 0.95f && m_gear != 0) { m_gear = 0; m_gearbox.Reset(); }
    }

    // the clutch: free below the floor, bites through the middle of the travel, fully home near the top
    const float bite = 1.f - ramp(pedal, 0.18f, 0.80f);
    const float fade = 1.f - 0.6f * ramp(t_clutch, 260.f, 450.f);
    const float cap = spec.peak_torque * 1.8f * bite * bite * (0.35f + 0.65f * bite) * fade * (0.3f + 0.7f * ramp(clutch_health, 0.f, 0.4f));
    const float slip = w_engine - w_input;
    const float tc = cap > 0.f ? m_clutch.Step(slip, cap, cap, 2500.f, 5.f, dt) : (m_clutch.Reset(), 0.f);
    load_torque = tc;

    // gear lever: synchro rings bring the input shaft to speed, then the teeth go in
    float tg = 0.f;
    if (m_gear != m_want_gear && m_want_gear != 0 && m_gear == 0)
    {
        m_shift_t += dt;
        const float diff = w_input - w_out;
        const float cone = 45.f * (0.35f + 0.65f * trans_health) * ramp(m_shift_t, 0.f, 0.08f);
        const float ts = clampf(diff * 8.f, -cone, cone);
        w_input += (tc - ts - 0.03f * w_input) / Ii * dt;
        tg = ts;
        if (std::fabs(diff) < 6.f && m_shift_t > 0.10f)
        {
            m_gear = m_want_gear; m_shift_t = -1.f; m_gearbox.Reset(); m_events |= EV_SHIFT;
        }
        else if (std::fabs(tc) > 12.f && std::fabs(diff) > 12.f && m_shift_t > 0.12f) // clutch still up: it won't go in, it just screams
        {
            if (m_grind_t <= 0.f) { m_events |= EV_GRIND; m_grind_t = 0.55f; }
            m_grind_t -= dt; wear_trans += dt * 0.004f;
        }
    }
    else if (m_want_gear == 0)
    {
        m_gear = 0; m_shift_t = -1.f; m_gearbox.Reset();
        w_input += (tc - 0.03f * w_input) / Ii * dt;
    }
    else if (m_gear != 0)
    {
        tg = m_gearbox.Step(w_input - in.wheel_w * Ratio(m_gear), 4.f * spec.peak_torque, 4.f * spec.peak_torque, SHAFT_K, SHAFT_C, dt);
        w_input += (tc - tg - 0.02f * w_input) / Ii * dt;
    }
    const int g = m_gear ? m_gear : m_want_gear;
    const float out = g ? tg * Ratio(g) : 0.f;
    const float dry = ramp(fluid, 0.60f * spec.fluid_capacity, 0.12f * spec.fluid_capacity); // metal on metal: it drives, but not for long
    m_wheel_torque = out * (out * in.wheel_w > 0.f ? 0.96f - 0.22f * dry : 1.f);
    m_engagement = bite;

    m_clutch_kj += std::fabs(tc * slip) * dt * 0.001f;
    m_slip_kj += ((0.04f + 0.10f * dry) * std::fabs(out * in.wheel_w) + 0.03f * w_input * w_input * 0.3f) * dt * 0.001f;
}

// ---------------------------------------------------------------- belt and pulleys

void Powertrain::StepVariator(const PowertrainInput& in, float dt)
{
    // Rollers in the front pulley are flung out by the revs and squeeze it shut, a spring in the back one holds against them. So the engine stays
    // where it pulls best and the belt moves instead. Foot off: the rollers win at fewer revs and the ratio gets long.
    m_pedal += (in.throttle - m_pedal) * clampf(dt / (in.throttle > m_pedal ? 0.10f : 0.35f), 0.f, 1.f);
    const float worn = 1.f - ramp(belt_health, 0.f, 0.5f);       // a narrow belt sits deeper in the front pulley: slow away, and it never gets to the top
    const float low = spec.var_low * (1.f - 0.10f * worn), high = spec.var_high * (1.f + 0.25f * worn);
    if (ratio_now <= 0.f) ratio_now = low;
    const float hold = lerpf(spec.var_light, spec.var_full, std::pow(m_pedal, 0.8f)) / RPM, v = std::max(0.5f, std::fabs(in.wheel_w));
    const float want = clampf(hold / v, high, low);
    ratio_now += clampf(want - ratio_now, -low * 0.9f * dt, low * 1.3f * dt);

    // the clutch at the back: shoes on springs in a drum. It sits behind the pulleys, where things turn slower, but the numbers are for the engine
    const float now = w_engine * RPM, x = ramp(now, spec.var_bite, spec.var_home), fade = 1.f - 0.5f * ramp(t_clutch, 230.f, 420.f);
    const float cap = selector == PARK || belt_health <= 0.f ? 0.f : spec.peak_torque * 2.2f * x * fade * (0.35f + 0.65f * ramp(clutch_health, 0.f, 0.4f));
    w_input = in.wheel_w * ratio_now;
    const float slip = w_engine - w_input;
    const float tc = cap > 0.f ? m_clutch.Step(slip, cap, cap, 60.f, 0.25f, dt) : (m_clutch.Reset(), 0.f);
    load_torque = tc;
    const float out = tc * ratio_now;
    m_wheel_torque = out - clampf(in.wheel_w * 2.f, -1.f, 1.f) * 0.9f * (0.3f + 0.7f * clampf(std::fabs(in.wheel_w) / 40.f, 0.f, 1.f)); // final gears in their oil
    if (out > 0.f) m_wheel_torque -= 0.16f * out;                // a belt eats more than gears do
    m_gear = selector == PARK ? 0 : 1; m_want_gear = m_gear; m_engagement = x;
    m_clutch_kj += std::fabs(tc * slip) * dt * 0.001f;
    wear_belt += dt * (std::fabs(tc) / spec.peak_torque) * (std::fabs(in.wheel_w) / 60.f) * 2.4e-6f;
}

// ---------------------------------------------------------------- heat, oil and what they do to the metal

void Powertrain::StepHeat(const PowertrainInput& in, float dt)
{
    const float size = spec.peak_torque / 455.f, now = this->rpm();
    const float shaft_kw = m_burn_kj / dt, fric_kw = m_fric_kj / dt, slip_kw = m_slip_kj / dt, clutch_kw = m_clutch_kj / dt;
    m_burn_kj = m_fric_kj = m_slip_kj = m_clutch_kj = 0.f;

    const float level = clampf(coolant / spec.coolant_capacity, 0.f, 1.f), wet = ramp(level, 0.15f, 0.65f);
    const float oil_level = clampf(oil / spec.oil_capacity, 0.f, 1.3f);

    // Coolant takes about as much heat as the crank gets, plus most of the friction. The metal and water store it;
    // it warms up a bit over twice as fast as the real thing.
    heat_kw = running ? 0.85f * shaft_kw * (1.f + 0.12f * boost) + 0.6f * fric_kw + 5.f * size * now / 1000.f : 0.f;
    const float store = (70.f + 70.f * size) * (0.6f + 0.4f * level) * 0.42f;
    thermostat += (ramp(t_block, 86.f, 96.f) - thermostat) * clampf(dt / 2.f, 0.f, 1.f);
    fan += ((running ? ramp(t_block, 92.f, 102.f) * clampf(now / 2500.f, 0.25f, 1.f) : 0.f) - fan) * clampf(dt / 1.5f, 0.f, 1.f);
    const float air = std::fabs(in.road_speed) * (radiator > 0.f ? 1.f : 0.f);
    const float ua_rad = radiator * wet * thermostat * (0.10f + 0.36f * fan + 1.35f * (1.f - std::exp(-air / 16.f))) * (0.45f + 0.75f * size) * 1.45f;
    const float ua_skin = 0.035f + 0.0011f * std::fabs(in.road_speed);
    const float ua_oil = 0.14f + 0.22f * size;          // block to oil
    t_block += (heat_kw - (ua_rad + ua_skin) * (t_block - in.ambient) - ua_oil * (t_block - t_oil)) / store * dt;

    // oil: friction heats it, the pan cools it, thin when hot, thick when cold
    const float oil_store = (2.f * std::max(0.4f, oil) + 4.f) * 0.7f;
    t_oil += ((running ? 0.55f * fric_kw + 0.10f * shaft_kw : 0.f) + ua_oil * (t_block - t_oil) - (0.018f + 0.0022f * std::fabs(in.road_speed)) * (t_oil - in.ambient)) / oil_store * dt;

    // transmission fluid: everything that slipped, cooled through the radiator's bottom tank
    const float ua_trans = (spec.manual ? 0.02f : 0.05f + 0.20f * radiator * wet) + 0.004f * std::fabs(in.road_speed);
    const float sink = spec.manual || radiator <= 0.f ? in.ambient : lerpf(in.ambient, t_block, 0.45f);
    t_trans += (slip_kw - ua_trans * (t_trans - sink)) / (spec.manual ? 9.f : 17.f) * dt;
    t_clutch += (clutch_kw - (0.012f + 0.0000045f * now) * (t_clutch - in.ambient)) / 3.6f * dt;

    // oil pressure: the pump gives more with revs, less with thin oil, worn bearings, or a pan that's nearly empty
    const float thick = std::exp(-(t_oil - 95.f) / 62.f);
    const float pickup = ramp(oil_level, 0.12f, 0.45f);
    const float want = pickup * std::min(415.f, 0.092f * now * clampf(thick, 0.45f, 3.5f) * (0.55f + 0.45f * engine_health) * (1.f - 0.25f * ramp(oil_level, 1.05f, 1.3f)));
    oil_pressure += (want - oil_pressure) * clampf(dt / 0.35f, 0.f, 1.f);

    if (running)
    {
        // bearings want roughly 7 kPa per 100 rpm; short of that they rub
        const float asked = 0.045f * now, starve = ramp(oil_pressure, asked, asked * 0.25f);
        const float hot = ramp(t_oil, 140.f, 170.f), boil = ramp(t_block, 118.f, 135.f);
        wear_engine += dt * (now / 3000.f) * (starve * starve * 0.011f + hot * 0.004f) + dt * boil * boil * 0.012f;
        m_starved = approach(m_starved, engine_health - wear_engine < 0.04f && starve > 0.5f ? 1.f : 0.f, dt / 1.5f);
        if (m_starved > 0.95f) { running = false; m_events |= EV_SEIZED; }
        oil = std::max(0.f, oil - dt * now * 1.1e-8f * (1.f + 14.f * (1.f - engine_health))); // every engine drinks a little, a tired one a lot
    }
    else m_starved = approach(m_starved, engine_health < 0.04f ? 1.f : 0.f, dt);

    // past the boiling point (pressure cap holds to about 122) it pushes its water out
    if (t_block > 122.f && coolant > 0.f)
    {
        const float before = coolant;
        coolant = std::max(0.f, coolant - (t_block - 122.f) * 0.010f * dt);
        t_block -= (before - coolant) * 2200.f / store * 0.35f;
        m_events |= EV_BOILED;
    }
    t_block = std::min(t_block, 230.f);
    wear_trans += dt * ramp(fluid, 0.60f * spec.fluid_capacity, 0.12f * spec.fluid_capacity) * std::fabs(w_input) / 260.f * (spec.manual ? 0.0028f : m_gear != 0 ? 0.0018f : 0.0004f);
    if (!spec.manual) wear_trans += dt * ramp(t_trans, 135.f, 175.f) * 0.004f;
    wear_clutch += clutch_kw * dt * 1.6e-5f * (1.f + 12.f * ramp(t_clutch, 220.f, 420.f));
}
