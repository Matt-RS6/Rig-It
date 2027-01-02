// Rig It: what you can set, not only bolt on. The programmable engine computer, coilovers, arms with camber. And the small parts of 0.6: camshafts, filters, pumps, computer.
// Included by rigit_list_home.as.
//
// Rig.adj holds the settings: 0 redline (rpm more), 1 two-step (rpm, 0 = off), 2 and 3 height front and back (inches), 4 and 5 camber front and back (degrees)

int S_CAMS = -1, S_OILF = -1, S_AIRF = -1, S_INJ = -1, S_ECU = -1, S_PUMP = -1, S_TRANSFER = -1, S_BELT = -1;
void initSmall() { S_CAMS = slotOf("cams"); S_OILF = slotOf("oil_filter"); S_AIRF = slotOf("air_filter"); S_INJ = slotOf("inj_pump"); S_ECU = slotOf("ecu"); S_PUMP = slotOf("fuel_pump"); S_TRANSFER = slotOf("transfer"); S_BELT = slotOf("serp_belt"); }
/// intake_v8f and intake_v8c: injection and supercharger kits, named after the plain part like the turbos
bool kitLetter(string k, string l) { if (k.findFirst("intake_") != 0) return false; string f = motorOf(plainPart(k)); return f.length() > 2 && f.substr(f.length() - 1) == l; }
bool isBlower(string k) { return kitLetter(k, "c"); }
bool isInjected(const Rig@ r) { return isKumo(r) ? !isDiesel(r.kind[S_ENGINE]) : kitLetter(r.kind[S_INTAKE], "f"); }
/// Does the engine in here have such a place? Diesels have an injection pump, petrol engines may have a computer and an electric pump
bool motorHas(const Rig@ r, int s) { if (s == S_INJ) return r.has(S_ENGINE) && isDiesel(r.kind[S_ENGINE]); if (s == S_ECU || s == S_PUMP) return !r.has(S_ENGINE) || !isDiesel(r.kind[S_ENGINE]); return true; }
/// All five parts of the drive to the other axle are there: config() says so and the engine drives four wheels
bool allDriven(const Rig@ r)
{
    array<string> P = {"transfer", "shaft_front", "diff_front", "cv_L", "cv_R"}, K = {"coupler", "driveshaft", "diff", "rcv_L", "rcv_R"}; for (uint i = 0; i < 5; i++) if (!r.has(slotOf(isKumo(r) ? K[i] : P[i]))) return false; return true;
}
/// From before these were parts: what every engine has, as worn as the engine
void fillSmall(Rig@ r)
{
    if (r.has(S_ENGINE))
    {
        fillBelt(r); string e = r.kind[S_ENGINE]; float c = r.cond[S_ENGINE]; if (!r.has(S_CAMS) && r.has(S_HEAD)) r.set(S_CAMS, motorPart(e, S_CAMS), c); if (!r.has(S_OILF)) r.set(S_OILF, "oil_filter", 0.4f + 0.6f * r.oilLife); if (!r.has(S_AIRF) && r.has(S_INTAKE)) r.set(S_AIRF, "air_filter", 0.8f); if (isDiesel(e) && !r.has(S_INJ)) r.set(S_INJ, motorPart(e, S_INJ), c);
        if (isKumo(r) && !isDiesel(e)) { if (!r.has(S_ECU)) r.set(S_ECU, "ecu"); if (!r.has(S_PUMP)) r.set(S_PUMP, "fuel_pump"); }
    }
}
/// From before the belt was a part
void fillBelt(Rig@ r) { if (r.has(S_ENGINE) && !r.has(S_BELT)) r.set(S_BELT, "serp_belt", 0.55f + 0.35f * r.cond[S_ENGINE]); }
/// It is on and in one piece. A snapped one hangs in there as a part with nothing left of it until somebody takes it out
bool beltOn(const Rig@ r) { return r.has(S_BELT) && r.cond[S_BELT] > 0.001f; }
void dressBelt(Rig@ r, BeamClass@ t) { t.setBelt(beltOn(r)); if (r.has(S_ENGINE)) t.setPartHidden("pickup_" + (isKumo(r) ? "k_" : "") + "belt_" + r.kind[S_ENGINE].substr(7) + ".mesh", !beltOn(r)); }
float squealT = 0.f; bool squealRan = false;
/// Once a frame with the engine: an old belt squeals after the start, the older the longer, and one day it goes
void beltFrame(Rig@ r, BeamClass@ t, EngineClass@ e, float dt)
{
    bool mine = @me != null && me.getInstanceId() == t.getInstanceId(), runs = e.isRunning(); if (mine) { if (runs && !squealRan) squealT = 1.2f + 5.f * (0.28f - r.cond[S_BELT]) / 0.28f; squealRan = runs; }
    if (!r.has(S_BELT) || !runs) return; float c = r.cond[S_BELT]; if (mine && c > 0.001f && c < 0.28f && squealT > 0.f) { squealT -= dt; playLoop("belt", t.getVehiclePosition() + vector3(0, 0.6f, 0), 0.9f * min(1.f, squealT * 2.f)); }
    if (c > 0.001f && c <= 0.012f) { r.cond[S_BELT] = 0.f; dressBelt(r, t); healthOf(r, e); play("belt_snap", t.getVehiclePosition()); if (mine) bad("The serpentine belt snapped: no water pump, no alternator, heavy steering. Stop before it overheats"); saveSoon(); }
}
/// From before wipers were a part
void fillWipers(Rig@ r) { int wp = slotOf("wipers"); if (!r.loose && r.has(S_CAB) && !r.has(wp)) r.set(wp, "wipers", 0.7f); }
/// From before the truck's dashboard, steering, mirrors and door panels were parts: every truck has them
void fillCabin(Rig@ r)
{
    if (r.loose) return; fillWipers(r); if (isKumo(r)) return; array<string> S = {"dash", "steering_column", "steering_wheel", "rack", "mirror_L", "mirror_R", "panel_FL", "panel_FR", "panel_RL", "panel_RR"}, K = {"dash_u", "column_u", "swheel_u", "rack_u", "mirror_uL", "mirror_uR", "panel_u", "panel_u", "panel_ur", "panel_ur"};
    for (uint i = 0; i < S.length(); i++) { int s = slotOf(S[i]); if (r.has(s) || (S[i].findFirst("panel_") == 0 && !r.has(slotOf("door_" + S[i].substr(6)))) || (S[i].findFirst("mirror_") == 0 && !r.has(slotOf("door_F" + S[i].substr(7)))) || !suits(r, K[i])) continue; r.set(s, K[i], S[i] == "rack" ? r.cond[S_CAB] : 1.f); if (SL_INSIDE[s]) { r.c1[s] = coverOf(K[i], r.trim); r.c2[s] = secondOf(K[i], r.trim); } }
}
/// What of all this keeps the engine from starting
string smallProblem(const Rig@ r)
{
    if (!r.has(S_CAMS)) return "No camshaft"; if (!r.has(S_OILF)) return "No oil filter, the oil would run out"; if (isDiesel(r.kind[S_ENGINE]) && !r.has(S_INJ)) return "No injection pump";
    if (isInjected(r)) { if (!r.has(S_ECU)) return "No engine computer"; if (!r.has(S_PUMP)) return "No electric fuel pump"; } return "";
}
void smallTune(const Rig@ r, float &inout low, float &inout top, float &inout revs)
{
    bool d = isDiesel(r.kind[S_ENGINE]);
    if (r.has(S_CAMS) && plainPart(r.kind[S_CAMS]) != r.kind[S_CAMS]) { low *= d ? 1.03f : 0.96f; top *= d ? 1.05f : 1.08f; revs += d ? 50.f : 350.f; }
    if (r.has(S_INTAKE) && isBlower(r.kind[S_INTAKE])) { low *= 1.32f; top *= 1.24f; }
    if (r.has(S_INTAKE) && !isKumo(r) && isInjected(r)) { low *= 1.05f; top *= 1.07f; revs += 150.f; }
    if (r.has(S_INJ) && plainPart(r.kind[S_INJ]) != r.kind[S_INJ]) { low *= 1.08f; top *= 1.12f; }
    if (r.has(S_AIRF)) { float c = clamp(r.cond[S_AIRF] / 0.35f, 0.f, 1.f); top *= 0.80f + 0.20f * c; low *= 0.93f + 0.07f * c; }
    if (r.has(S_ECU) && r.kind[S_ECU] == "ecu_x" && isInjected(r)) revs += r.adj[0];
}
float launchOf(const Rig@ r) { return r.has(S_ECU) && r.kind[S_ECU] == "ecu_x" && isInjected(r) ? r.adj[1] : 0.f; }
/// Miles go into the filters; no air filter lets the dust into the engine
void smallAge(Rig@ r, float km)
{
    if (r.has(S_AIRF)) r.cond[S_AIRF] = clamp(r.cond[S_AIRF] - km * (0.0011f + 0.0025f * r.dirt[S_CAB]), 0.f, 1.f); else r.cond[S_ENGINE] = clamp(r.cond[S_ENGINE] - km * 0.004f, 0.03f, 1.f);
    if (beltOn(r)) r.cond[S_BELT] = clamp(r.cond[S_BELT] - km * (r.kind[S_BELT] == "serp_belt_x" ? 0.0006f : 0.0018f), 0.011f, 1.f);
    if (r.has(S_OILF)) { r.cond[S_OILF] = clamp(r.cond[S_OILF] - km * 0.0032f, 0.f, 1.f); r.oilLife = clamp(r.oilLife - km * 0.0045f * clamp(1.f - r.cond[S_OILF] / 0.4f, 0.f, 1.f), 0.f, 1.f); }
}

// ---------------------------------------------------------------- springs

/// How stiff, how damped, and how much higher or lower (metres) than the standard one
void springOf(string k, float &out spring, float &out damp, float &out up)
{
    string e = k.length() > 2 ? k.substr(k.length() - 2) : ""; bool leaf = k.findFirst("leaf") == 0, car = k.findFirst("k_") == 0, rear = k.findFirst("k_rstrut") == 0; spring = damp = 1.f; up = 0.f;
    // a stiffer spring gives in less under the same car, so it has to be that much shorter to stand as high (measured)
    if (e == "_s") { spring = 1.45f; damp = 1.5f; up = leaf ? -0.038f : car ? -0.055f : -0.048f; }
    else if (e == "_c") { spring = 0.78f; damp = 0.8f; up = rear ? 0.035f : car ? 0.033f : 0.014f; }
    else if (e == "_o") { spring = 1.55f; damp = 1.65f; up = rear ? -0.040f : car ? -0.037f : -0.022f; }
    else if (e == "_t") { spring = 1.6f; damp = 1.25f; up = -0.007f; }
}
/// Sway bars, by their thickness in inches: how stiff a round bar is against twisting goes with the fourth power of it. N per metre one wheel is higher than the other
float swayInch(string k) { string e = k.substr(k.length() - 2); return e == "_f" ? 0.9f : e == "f1" ? 1.06f : e == "f2" ? 1.25f : e == "_r" ? 0.65f : e == "r1" ? 0.87f : e == "r2" ? 1.0f : 0.f; }
float swayOf(const Rig@ r, string slot_) { int s = slotOf(slot_); if (!r.has(s)) return 0.f; float d = swayInch(r.kind[s]) / (slot_ == "sway_F" ? 0.9f : 0.65f); return d * d * d * d * (slot_ == "sway_F" ? 6000.f : 3500.f) * (0.7f + 0.3f * r.cond[s]); }
void swaySet(Rig@ r, BeamClass@ t) { if (isKumo(r)) t.setSway(swayOf(r, "sway_F"), swayOf(r, "sway_R")); }
/// From before the Kumo had them: every car left the factory with both
void fillSway(Rig@ r) { if (r.loose || !isKumo(r) || !r.has(S_CAB)) return; int f = slotOf("sway_F"), b = slotOf("sway_R"); if (!r.has(f)) r.set(f, "k_sway_f", 0.8f); if (!r.has(b)) r.set(b, "k_sway_r", 0.8f); }
/// The Kumo's louder exhausts: what they are worth down low and up top
void pipeTune(const Rig@ r, bool turbo, float &inout low, float &inout top)
{
    int s = slotOf("exhaust"); if (!r.has(s)) return; string k = r.kind[s]; if (k == "k_exhaust_s" || k == "k_exhaust_d") top *= turbo ? 1.05f : 1.03f; else if (k == "k_exhaust_x") { top *= turbo ? 1.07f : 1.045f; low *= 0.99f; }
}
bool isCoilover(string k) { return k.length() > 2 && k.substr(k.length() - 2) == "_o"; }
bool isCamber(string k) { return k.length() > 2 && k.substr(k.length() - 2) == "_x" && k.findFirst("hub") >= 0; }
void springSet(Rig@ r, BeamClass@ t, string a, string b, int s, float wearK, float wearD, float len, int axle)
{
    float k, d, up; springOf(r.kind[s], k, d, up); if (isCoilover(r.kind[s])) up += r.adj[2 + axle] * 0.0254f; t.setSpringCondition(a, b, k * wearK, d * wearD); t.setBeamLength(a, b, 1.f + up / len);
}
void camberSet(Rig@ r, BeamClass@ t, string side)
{
    float f = isCamber(r.kind[slotOf("hub_" + side)]) ? r.adj[4] : 0.f, m = 1.f + f * (isKumo(r) ? 0.0147f : 0.0106f); t.setBeamLength("h" + side + "_BU", "fr_UF" + side, m); t.setBeamLength("h" + side + "_BU", "fr_UR" + side, m);
    if (isKumo(r)) t.setBeamLength("ax_" + side + "U", "fr_RV" + side, 1.f + (isCamber(r.kind[slotOf("rhub_" + side)]) ? r.adj[5] : 0.f) * 0.0123f);
}
string adjText(const Rig@ r) { string s = ""; for (int i = 0; i < 7; i++) s += (i > 0 ? "," : "") + num(r.adj[i]); return s + boxText(r); }
void adjFrom(Rig@ r, string s) { array<string>@ a = s.split(","); for (uint i = 0; i < 7; i++) r.adj[i] = i < a.length() ? float(parseFloat(a[i])) : 0.f; boxFrom(r, a.length() > 7 ? a[7] : ""); }

// ---------------------------------------------------------------- setting them

class Tuning : Feature
{
    Rig@ on_ = null; Tuning() { id = "tune"; }
    bool any(Rig@ r, bool camber, int axle) { for (int k = 0; k < 2; k++) { string sd = k == 0 ? "L" : "R"; int s = slotOf(camber ? (axle == 0 ? "hub_" : "rhub_") + sd : (axle == 0 ? "coil_" : "rstrut_") + sd); if (r.has(s) && (camber ? isCamber(r.kind[s]) : isCoilover(r.kind[s]))) return true; } return false; }
    void offers(BeamClass@ t) override
    {
        if (@t == null || !hasFrame(t) || carryId >= 0 || tool != T_NONE || abs(t.getSpeed()) > 0.3f) return; Rig@ r = rigOf(t); if (tradeLocks(r)) return;
        if (r.has(S_ECU) && r.kind[S_ECU] == "ecu_x" && panelClear(t, "hood")) { vector3 p = fromTruck(t, r.slotPos(S_ECU)); if (flat(p, pos) < 1.7f && aimOff(p) < 0.17f) { offer("tune:ecu", "Connect to the engine computer", 0.1f); return; } }
        if (any(r, false, 0) || any(r, false, 1) || any(r, true, 0) || any(r, true, 1)) for (int i = 0; i < 4; i++) { vector3 p = cornerPos(r, t, i); if (flat(p, pos) < 1.8f && aimOff(p) < 0.24f) { offer("tune:sus", "Adjust the suspension", 0.3f); return; } }
    }
    void action(string what, BeamClass@ t) override { if (@t == null) return; @on_ = rigOf(t); show(what); play("click", pos, 0.5f); }
    string way = "";
    void from(Rig@ r) { @on_ = r; show("ecu"); }
    array<int> K;                          // what each line changes
    void show(string what)
    {
        way = what; K.resize(0); Rig@ r = on_; openMenu("tune", what == "ecu" ? "ENGINE COMPUTER" : "SUSPENSION");
        if (what == "ecu")
        {
            menuNote = isInjected(r) ? "It sets fuel and spark by itself. These two are up to you." : "It isn't connected to anything: this engine has a carburetor."; if (isInjected(r)) { float red = 0.f; BeamClass@ t = actorById(r.id); EngineClass@ e = null; if (@t != null) @e = t.getEngine(); if (@e != null) red = e.getShiftUpRPM(); line("Redline, " + thousand(int(red + 0.5f)) + " rpm", r.adj[0] == 0.f ? "stock" : "+" + int(r.adj[0]), 0); line("Two-step", r.adj[1] == 0.f ? "off" : thousand(int(r.adj[1])) + " rpm", 1); }
        }
        else { menuNote = "One line at a time: E goes on to the next setting."; array<string> N = {"Height, front", "Height, back", "Camber, front", "Camber, back"}; for (int i = 0; i < 4; i++) if (any(r, i > 1, i % 2)) line(N[i], i < 2 ? inch(r.adj[2 + i]) : degrees_(r.adj[2 + i]), 2 + i); }
        line("Done", "", -1);
    }
    void line(string a, string b, int k) { menuLine(a, b); K.insertLast(k); }
    string inch(float v) { return v == 0.f ? "standard" : (v > 0.f ? "+" : "") + formatFloat(v, "", 0, 1) + " in"; }
    string degrees_(float v) { return v == 0.f ? "standard" : (v > 0.f ? "+" : "") + formatFloat(v, "", 0, 1) + " degrees"; }
    void menu(int n) override
    {
        if (n < 0 || n >= int(K.length()) || K[n] < 0 || @on_ == null) { closeMenu(); return; } int k = K[n]; float v = on_.adj[k];
        if (k == 0) v = v >= 900.f ? -400.f : v + 200.f; else if (k == 1) v = v <= 0.f ? 2500.f : v >= 5000.f ? 0.f : v + 500.f; else if (k < 4) v = v <= -3.f ? 1.f : v - 0.5f; else v = v <= -4.f ? 1.f : v - 0.5f;
        on_.adj[k] = v; BeamClass@ t = actorById(on_.id); if (@t != null) { if (k < 2) applyTune(on_, t); else applySprings(on_, t); } playFor("ratchet", 0.3f, pos, 0.4f); saveSoon(); show(way);
    }
}
bool programmable(Rig@ r) { return r.has(S_ECU) && r.kind[S_ECU] == "ecu_x"; }
void tuneFrom(Rig@ r) { Tuning@ t = cast<Tuning>(featureOf("tune")); if (@t != null) t.from(r); }
