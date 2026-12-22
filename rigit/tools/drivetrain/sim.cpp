// Bench for source/main/gameplay/Powertrain: one truck on a straight road, no game needed.
//   g++ -O2 -I../../../source/main/gameplay sim.cpp ../../../source/main/gameplay/Powertrain.cpp -o /tmp/dt
//   python3 ../truck/build_truck.py engines > /tmp/engines.txt && /tmp/dt [test] [engine]
// Prints acceleration, shift points, creep, hill, heat, cold start and clutch behaviour. Tests: sum engage wot part cruise heat cold oil stall man clutch
//   /tmp/dt load <engine> <kg> <axle> <tire radius> <grade>    a heavy or tall one: from a standstill, up a hill, and how hot it gets
#include "Powertrain.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <string>
#include <vector>
#include <cstdlib>
using namespace RoR;
struct Data { std::string name; float shift, red, Nm, drag, J, stall, ratio, oil, water, die, kg; bool diesel; float lag = 1, boost = 0, full = 1500; float C[12]; };
std::vector<Data> DATA;
/// engines.txt: written by  python3 ../truck/build_truck.py engines
void Read(const char* path)
{
    FILE* f = fopen(path, "r"); char n[32]; Data d; int di; if (!f) { printf("no %s: run  python3 ../truck/build_truck.py engines > %s\n", path, path); exit(1); }
    while (fscanf(f, "%31s %f %f %f %f %f %f %f %f %f %f %f %d %f %f %f", n, &d.shift, &d.red, &d.Nm, &d.drag, &d.J, &d.stall, &d.ratio, &d.oil, &d.water, &d.die, &d.kg, &di, &d.lag, &d.boost, &d.full) == 16) { d.name = n; d.diesel = di; for (float& c : d.C) if (fscanf(f, "%f", &c) != 1) exit(1); DATA.push_back(d); }
    fclose(f);
}
struct Car
{
    Powertrain p; double v = 0, x = 0, ww = 0, t = 0, mass = 1810, grade = 0; float R = 0.372f; PowertrainInput in; double jerk = 0, acc = 0, peak_jerk = 0; bool log = false; const char* name = "";
    float throttle = 0; bool ease = true;
    /// The same numbers as in rigit/tools/truck/build_truck.py, read from the truck file it writes
    void Make(int e, bool manual, double m = 0, float D = 3.42f, float tire = .39f)
    {
        R = tire * .954f; // squashed under the weight
        const Data& d = DATA[e];
        PowertrainSpec s; s.manual = manual; s.inertia = d.J + (manual ? .02f : 0.f); s.peak_torque = d.Nm; s.friction = d.drag; s.idle_rpm = 700; s.cold_idle_rpm = 1500; s.stall_rpm = d.die; s.max_rpm = d.red; s.light_rpm = d.shift / 1.6f;
        s.diesel = d.diesel; s.boost_share = d.boost; s.boost_lag = d.lag; s.boost_rpm = d.full;
        if (manual) s.ratios = {-3.35f*D, 0, 3.83f*D, 2.33f*D, 1.44f*D, 1.f*D, .79f*D}; else s.ratios = {-2.6f*D, 0, 3.06f*D, 1.63f*D, 1.f*D, .7f*D};
        s.converter_stall_rpm = d.stall; s.converter_ratio = d.ratio; s.oil_capacity = d.oil; s.coolant_capacity = d.water;
        s.curve = [&d](float r) { float q = std::max(0.f, r / 500.f); int i = std::min(10, (int)q); float f = std::min(1.f, q - i); return d.Nm * (d.C[i] + (d.C[i+1] - d.C[i]) * f); };
        p.Setup(s); mass = m ? m : 1675 + d.kg; in.wheel_inertia = 6 * std::pow(tire / .39f, 4.f);
    }
    void Step(double dt = 0.0005)
    {
        in.throttle = ease ? in.throttle + std::max(-6.0 * dt, std::min(2.6 * dt, (double)throttle - in.throttle)) : throttle;
        in.wheel_w = ww; in.road_speed = v; p.Step(in, dt);
        double slip = (ww * R - v), N = mass * 9.81 * .5, F = std::max(-.9 * N, std::min(.9 * N, slip * 9000.0));      // tyre
        double brake = in.brake * 5200; double bt = std::max(-brake, std::min(brake, ww * 4000.0));
        ww += (p.wheelTorque() - F * R - bt * .4) / in.wheel_inertia * dt;
        double fb = std::max(-brake * .6 / R, std::min(brake * .6 / R, v * 20000.0));
        double a = (F - fb - (v > .01 ? 1 : v < -.01 ? -1 : v * 100) * mass * 9.81 * .014 - .62 * v * std::fabs(v) - mass * 9.81 * grade) / mass;
        jerk += ((a - acc) / dt - jerk) * dt / .05; acc = a; peak_jerk = std::max(peak_jerk, std::fabs(jerk)); v += a * dt; x += v * dt; t += dt;
    }
    void Line() { printf("  t%6.2f  %5.1f mph  gear %2d  rpm %5.0f  in %5.0f  thr %.2f mix %.2f  wheel %6.0f Nm  a %5.2f  lock %.1f | water %3.0f oil %3.0f trans %3.0f cl %3.0f  p %3.0f kPa fan %.2f heat %3.0f kW\n", t, v * 2.237, p.gear(), p.rpm(), p.w_input * 9.55, in.throttle, p.mixture, p.wheelTorque(), acc, p.lockup, p.t_block, p.t_oil, p.t_trans, p.t_clutch, p.oil_pressure, p.fan, p.heat_kw); }
    void Run(double sec, double every = 0) { int n = int(sec / .0005), k = every ? int(every / .0005) : 0; for (int i = 0; i < n; i++) { Step(); int e = p.takeEvents(); if (e & Powertrain::EV_SHIFT) { if (log) printf("  -> gear %d at %.1f mph, %.0f rpm, t %.2f\n", p.gear(), v * 2.237, p.rpm(), t); } if (e & Powertrain::EV_STALLED) printf("  STALLED t %.2f rpm %.0f\n", t, p.rpm()); if (e & Powertrain::EV_GRIND) printf("  grind t %.2f\n", t); if (e & Powertrain::EV_STARTED) printf("  started t %.2f rpm %.0f\n", t, p.rpm()); if (e & Powertrain::EV_SEIZED) printf("  SEIZED t %.2f\n", t); if (k && i % k == 0) Line(); } }
    void Start() { in.contact = true; in.starter = true; double t0 = t; while (!p.running && t - t0 < 5) Step(); in.starter = false; p.takeEvents(); Run(2); }
    void Warm() { p.t_block = 92; p.t_oil = 98; p.t_trans = 85; }
    void Hold(double mph, double sec, double every = 0) { double i = in.throttle; int n = int(sec / .0005), k = every ? int(every / .0005) : 0; for (int j = 0; j < n; j++) { double e = mph / 2.237 - v; i = std::max(0.0, std::min(1.0, i + e * .0005 * .05)); throttle = std::max(0.0, std::min(1.0, i + e * .25)); Step(); int q = p.takeEvents(); if (log && (q & Powertrain::EV_SHIFT)) printf("  -> gear %d at %.1f mph thr %.2f t %.1f\n", p.gear(), v * 2.237, throttle, t); if (k && j % k == 0) Line(); } }
};
int main(int argc, char** argv)
{
    std::string only = argc > 1 && strcmp(argv[1], "all") ? argv[1] : "", which = argc > 2 ? argv[2] : ""; Read("/tmp/engines.txt");
    if (only == "load" && argc > 6) for (int e = 0; e < (int)DATA.size(); e++) if (DATA[e].name == which) for (double g : {0., atof(argv[6]) / 100})
    {
        Car c; c.Make(e, 0, atof(argv[3]), atof(argv[4]), atof(argv[5])); c.Start(); c.Warm(); c.p.Select(Powertrain::DRIVE); c.Run(1); c.grade = g; c.throttle = 1; double t0 = c.t, t30 = 0, t60 = 0; int shifts = 0;
        for (int i = 0; i < 480000; i++) { c.Step(); if (c.p.takeEvents() & 4) shifts++; double m = c.v * 2.237; if (!t30 && m > 30) t30 = c.t - t0; if (!t60 && m > 60) t60 = c.t - t0; }
        printf("%s %s kg axle %s tire %s, grade %.0f%%: 0-30 %.1f 0-60 %.1f, after 4 min %.0f mph in gear %d at %.0f rpm, %d shifts, water %.0f oil %.0f trans %.0f C\n", which.c_str(), argv[3], argv[4], argv[5], g * 100, t30, t60, c.v * 2.237, c.p.gear(), c.p.rpm(), shifts, c.p.t_block, c.p.t_oil, c.p.t_trans);
        if (g == 0) { Car q; q.Make(e, 0, atof(argv[3]), atof(argv[4]), atof(argv[5])); q.Start(); q.Warm(); q.p.Select(Powertrain::DRIVE); for (double mph : {35., 45., 55., 65.}) { q.Hold(mph, 40); printf("  holds %.0f: gear %d %4.0f rpm throttle %.2f lock %.0f\n", mph, q.p.gear(), q.p.rpm(), q.in.throttle, q.p.lockup); } }
    }
    for (int v8 = 0; v8 < (int)DATA.size() && only != "load"; v8++)
    {
        const char* E = DATA[v8].name.c_str(); if (which != "" && which != E) continue;
        if (only.empty() || only == "sum") { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.Run(3); double idle = c.p.rpm(); float kpa = c.p.oil_pressure; c.p.Select(Powertrain::DRIVE); c.Run(8); double creep = c.v * 2.237; c.in.brake = 1; c.Run(3); double inD = c.p.rpm(); c.throttle = 1; c.Run(3); double st = c.p.rpm(); c.throttle = 0; c.Run(2); c.in.brake = 0; double t0 = c.t, t30 = 0, t60 = 0; c.throttle = 1; for (int i = 0; i < 160000; i++) { c.Step(); double m = c.v * 2.237; if (!t30 && m > 30) t30 = c.t - t0; if (!t60 && m > 60) t60 = c.t - t0; } double top = c.v * 2.237; int tg = c.p.gear();
            Car h; h.Make(v8, 0, DATA[v8].kg + 1675 + 2500); h.Start(); h.Warm(); h.p.Select(Powertrain::DRIVE); h.throttle = 1; h.Run(25); h.grade = .08; h.Run(60); Car q; q.Make(v8, 0); q.Start(); q.Warm(); q.p.Select(Powertrain::DRIVE); q.Hold(55, 40); int cg = q.p.gear(); double cr = q.p.rpm(), cm = q.p.mixture; q.throttle = 0; double v0 = q.v; q.Run(5); 
            printf("%-4s idle %4.0f (%2.0f kPa, in D %3.0f, creep %.1f mph) stall %4.0f | 0-30 %4.1f 0-60 %5.1f top %3.0f mph in %d | 2.5 t up 8%%: %3.0f mph in %d | at 55: gear %d %4.0f rpm %2.0f%%, lift off -%.1f mph in 5 s\n", E, idle, kpa, inD, creep, st, t30, t60, top, tg, h.v * 2.237, h.p.gear(), cg, cr, cm * 100, (v0 - q.v) * 2.237); }
        if (only.empty() || only == "cold") for (int man = 0; man < 2; man++) { Car c; c.Make(v8, man); printf("%s %s, cold start:\n", E, man ? "manual" : "auto"); c.in.contact = true; c.Run(DATA[v8].diesel ? 5 : .5); c.in.starter = true; double t0 = c.t; while (!c.p.running && c.t - t0 < 9) c.Step(); printf("  cranked %.2f s\n", c.t - t0); c.in.starter = false; double next = 0; for (int i = 0; i < 1600000 && c.p.t_block < 84; i++) { c.Step(); if (c.t > next) { printf("  t%5.0f  %4.0f rpm  coolant %3.0f C  mix %.2f  oil %3.0f kPa\n", c.t, c.p.rpm(), c.p.t_block, c.p.mixture, c.p.oil_pressure); next += c.t < 9 ? 2 : 40; } }
            if (!man) { Car d; d.Make(v8, 0); d.Start(); d.Run(6); d.p.Select(Powertrain::DRIVE); double most = 0; for (int i = 0; i < 24000; i++) { d.Step(); most = std::max(most, std::fabs(d.acc)); if (i % 4000 == 0) d.Line(); } printf("  cold, into D: worst push %.2f m/s2, creeps at %.1f mph\n", most, d.v * 2.237); d.in.brake = .35; d.Run(4); d.Line(); } }
        if (only.empty() || only == "engage") for (int cold = 0; cold < 2; cold++) { Car d; d.Make(v8, 0); d.Start(); if (!cold) d.Warm(); d.Run(6); d.p.Select(Powertrain::DRIVE); double most = 0, at = 0; for (int i = 0; i < 6000; i++) { d.Step(); if (std::fabs(d.acc) > most) { most = std::fabs(d.acc); at = i * .0005; } if (which != "" && i % 200 == 0) d.Line(); } printf("%s into D, %s: hardest push %.2f m/s2 after %.2f s\n", E, cold ? "cold" : "warm", most, at); }
        if (only.empty() || only == "wot") { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.log = true; printf("%s auto, idle in D (creep):\n", E); c.Line(); c.p.Select(Powertrain::DRIVE); c.Run(8, 2); c.in.brake = 1; c.Run(2); c.Line(); c.in.brake = 0; printf("%s auto, floored:\n", E); c.throttle = 1; double t0 = c.t; c.peak_jerk = 0; double t30 = 0, t60 = 0, t70 = 0; for (int i = 0; i < 60000; i++) { c.Step(); int e = c.p.takeEvents(); if (e & 4) printf("  -> gear %d at %.1f mph, %.0f rpm\n", c.p.gear(), c.v * 2.237, c.p.rpm()); if (i % 2000 == 0 && i < 24000) c.Line(); double m = c.v * 2.237; if (!t30 && m > 30) t30 = c.t - t0; if (!t60 && m > 60) t60 = c.t - t0; if (!t70 && m > 70) t70 = c.t - t0; } printf("  0-30 %.1f  0-60 %.1f  0-70 %.1f  top %.0f  worst jerk %.0f\n", t30, t60, t70, c.v * 2.237, c.peak_jerk); }
        if (only.empty() || only == "part") for (float a : {.2f, .35f, .55f, .75f}) { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.p.Select(Powertrain::DRIVE); c.log = true; c.throttle = a; printf("%s auto, %.0f%% throttle:\n", E, a * 100); c.Run(25); c.Line(); }
        if (only.empty() || only == "cruise") { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.p.Select(Powertrain::DRIVE); c.log = true; printf("%s auto, driver holds 60:\n", E); c.Hold(60, 40, 10); printf(" 6%% hill\n"); c.grade = .06; c.Hold(60, 40, 10); printf(" flat, then lift off to a stop\n"); c.grade = 0; c.Hold(60, 15); c.throttle = 0; c.Run(40, 8); printf(" kickdown at 40\n"); c.Hold(40, 25); c.Line(); c.throttle = 1; c.Run(3, .3); }
        if (only.empty() || only == "heat") { Car c; c.Make(v8, 0); c.Start(); c.p.Select(Powertrain::DRIVE); printf("%s auto, cold start, 45 mph:\n", E); c.Hold(45, 600, 60); printf(" towing 2.5 t up 7%% at 45\n"); c.mass += 2500; c.grade = .07; c.Hold(45, 420, 60); c.p.radiator = .45; printf(" same with a tired radiator\n"); c.Hold(45, 300, 60); printf(" idling after\n"); c.grade = 0; c.throttle = 0; c.in.brake = 1; c.p.radiator = 1; c.Run(400, 100); printf("  coolant %.1f of %.1f, engine wear %.3f trans wear %.3f oil %.2f\n", c.p.coolant, c.p.spec.coolant_capacity, c.p.wear_engine, c.p.wear_trans, c.p.oil); }
        if (only.empty() || only == "oil") { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.p.Select(Powertrain::DRIVE); for (float o : {1.f, .5f, .3f, .2f, .0f}) { c.p.oil = c.p.spec.oil_capacity * o; c.p.wear_engine = 0; c.Hold(50, 40); printf("  oil %3.0f%%: %.0f kPa at %.0f rpm, wear per minute %.3f, running %d\n", o * 100, c.p.oil_pressure, c.p.rpm(), c.p.wear_engine * 1.5, c.p.running); } }
        if (only.empty() || only == "stall") { Car c; c.Make(v8, 0); c.Start(); c.Warm(); c.p.Select(Powertrain::DRIVE); c.in.brake = 1; c.throttle = 1; printf("%s brake stand:\n", E); c.Run(20, 4); }
    }
    for (int v8 = 0; v8 < (int)DATA.size() && only != "load"; v8++)
    {
        const char* E = DATA[v8].name.c_str(); if (which != "" && which != E) continue;
        if (only.empty() || only == "man") { Car c; c.Make(v8, 1); c.Start(); c.Warm(); c.p.SetAutoClutch(true); c.log = true; printf("%s manual, computer works the clutch, floored:\n", E); c.p.ShiftTo(1); c.Run(1); c.Line(); double t0 = c.t, t30 = 0, t60 = 0, tq = 0; c.throttle = 1; for (int i = 0; i < 40000; i++) { if (c.p.gear() > 0 && c.p.gear() < 5 && !c.p.shifting() && c.t > tq && c.p.rpm() > c.p.spec.max_rpm * .95) { c.p.ShiftTo(c.p.gear() + 1); tq = c.t + 1; } c.throttle = c.p.shifting() ? 0 : 1; c.Step(); int e = c.p.takeEvents(); if (e & 4) printf("  -> gear %d at %.1f mph, %.0f rpm t %.2f\n", c.p.gear(), c.v * 2.237, c.p.rpm(), c.t - t0); if (e & 8) printf("  grind\n"); if (e & 2) printf("  stall\n"); if (i % 2000 == 0 && i < 12000) c.Line(); double m = c.v * 2.237; if (!t30 && m > 30) t30 = c.t - t0; if (!t60 && m > 60) t60 = c.t - t0; } printf("  0-30 %.1f 0-60 %.1f clutch %.0f C\n", t30, t60, c.p.t_clutch); c.throttle = 0; c.in.brake = .5; c.Run(12, 3); }
        if (only.empty() || only == "clutch") {
            { Car c; c.Make(v8, 1); c.Start(); c.Warm(); printf("%s manual by hand: dump the clutch at idle\n", E); c.in.clutch = 1; c.p.ShiftTo(1); c.Run(.5); c.in.clutch = 0; c.Run(2, .25); }
            { Car c; c.Make(v8, 1); c.Start(); c.Warm(); printf("%s manual by hand: ease it out over 2.5 s, no gas\n", E); c.in.clutch = 1; c.p.ShiftTo(1); c.Run(.5); for (int i = 0; i < 25; i++) { c.in.clutch = 1 - i / 25.f; c.Run(.1); if (i % 4 == 0) c.Line(); } c.in.clutch = 0; c.Run(4, 1); }
            { Car c; c.Make(v8, 1); c.Start(); c.Warm(); printf("%s launch at 2200, clutch out in 0.7 s; shift to 2nd without the clutch\n", E); c.in.clutch = 1; c.p.ShiftTo(1); c.throttle = .35; c.Run(1); c.throttle = .6; for (int i = 0; i < 7; i++) { c.in.clutch = 1 - i / 7.f; c.Run(.1); } c.in.clutch = 0; c.Run(4, .5); c.throttle = 0; c.p.ShiftTo(2); c.throttle = .4; c.Run(1.5); c.in.clutch = 1; c.Run(.5); c.Line(); }
            { Car c; c.Make(v8, 1); printf("%s bump start: rolls at 10 mph in 2nd\n", E); c.v = 4.5; c.ww = 4.5 / .372; c.in.contact = true; c.in.clutch = 1; c.p.ShiftTo(2); c.Run(.5); c.in.clutch = 0; c.Run(2, .5); }
            { Car c; c.Make(v8, 1); c.Start(); c.Warm(); printf("%s parked in 1st on a 10%% hill, engine off\n", E); c.in.contact = false; c.p.ShiftTo(1); c.grade = .10; c.Run(3); double x = c.x; c.Run(20); printf("  rolled %.3f m in 20 s\n", c.x - x); }
            { Car c; c.Make(v8, 1); c.Start(); c.Warm(); printf("%s holding a 10%% hill on the clutch\n", E); c.p.SetAutoClutch(false); c.in.clutch = 1; c.p.ShiftTo(1); c.Run(.5); c.grade = .10; double q = .6; for (int i = 0; i < 60; i++) { c.throttle = .35; for (int k = 0; k < 2000; k++) { q += (c.v > 0 ? 1 : -1) * .00005 + c.v * .0002; q = std::max(0., std::min(1., q)); c.in.clutch = q; c.Step(); } if (i % 10 == 0) c.Line(); } printf("  clutch wear %.4f\n", c.p.wear_clutch); }
        }
    }
}
