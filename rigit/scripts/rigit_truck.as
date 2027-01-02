// Rig It: vehicles made of parts - what is fitted where, taking parts off and putting them on, wear, paint, dirt, fuel.
//
// Every place a part can go is a slot (rigit_parts_data.as). A Rig remembers which part sits in each slot and in what
// shape. When that changes, refit() has the engine rebuild the vehicle from its new list of parts, on the spot.

#include "rigit_kumo.as"      // the other vehicle

uint NS = 0;
array<string> CORNER = {"FR", "FL", "RR", "RL"}, W_NAME = {"front right", "front left", "rear right", "rear left"}, HUB_NODE = {"hR_AI", "hL_AI", "ax_RI", "ax_LI"};
int slotOf(string id) { return SL_ID.find(id); }
int S_CAB = -1, S_SEAT = -1, S_HOOD = -1, S_BED = -1, S_TAILGATE = -1, S_ENGINE = -1, S_RADIATOR = -1, S_BATTERY = -1, S_TANK = -1, S_TRANS = -1, S_SHAFT = -1, S_DIFF = -1, S_AXLE = -1, S_DOOR_L = -1, S_DOOR_R = -1;
array<int> S_WHEEL, S_BRAKE, S_PADS;                  // by corner, CORNER order
array<array<int>> SL_OFFI, SL_ONI, KD_FIT;            // the name lists as numbers; 1000 and up are fluids, see rigit_wrench.as
array<vector3> KD_BEDSIZE;                            // length, floor height, half width of the load floor
const color STOCK1(0.74f, 0.10f, 0.10f, 1), STOCK2(0.81f, 0.81f, 0.80f, 1), PRIMER(0.35f, 0.35f, 0.36f, 1);

dictionary kindNo;            // asked for hundreds of times a frame, and there are hundreds of kinds
int kindOf(string id) { if (kindNo.isEmpty()) for (uint i = 0; i < KD_ID.length(); i++) if (!kindNo.exists(KD_ID[i])) kindNo.set(KD_ID[i], int(i)); int n = -1; return kindNo.get(id, n) ? n : -1; }
bool heavyKind(string k) { int i = kindOf(k); return i >= 0 && KD_KG[i] >= 60; }
string kindTitle(string k) { int i = kindOf(k); return i >= 0 ? KD_TITLE[i] : k; }
bool fitsSlot(string k, int s) { int i = kindOf(k); return i >= 0 && KD_FIT[i].find(s) >= 0; }
bool isSuv(string k) { return k.findFirst("cab_suv") == 0; }
bool fourDoors(string k) { return k == "cab_kumo_sedan" || k == "cab_kumo_wagon" || k == "cab_crew" || k == "cab_suv4" || k == "cab_suvx"; }
int units(string k) { int i = kindOf(k); return i >= 0 ? KD_UNITS[i] : 0; }

void initParts()
{
    if (NS > 0) return;
    NS = SL_ID.length();
    S_CAB = slotOf("cab"); S_SEAT = slotOf("seat"); S_HOOD = slotOf("hood"); S_BED = slotOf("bed"); S_TAILGATE = slotOf("tailgate"); S_ENGINE = slotOf("engine"); S_RADIATOR = slotOf("radiator"); S_BATTERY = slotOf("battery"); S_TANK = slotOf("fuel_tank"); S_TRANS = slotOf("trans"); S_SHAFT = slotOf("driveshaft"); S_DIFF = slotOf("diff"); S_AXLE = slotOf("axle"); S_DOOR_L = slotOf("door_FL"); S_DOOR_R = slotOf("door_FR");
    initMotor(); initKumo(); initSmall();
    S_LIFT = slotOf("lift"); for (int i = 0; i < 4; i++) { S_FLARE.insertLast(slotOf("flare_" + CORNER[i])); S_WHEEL.insertLast(slotOf("wheel_" + CORNER[i])); S_BRAKE.insertLast(slotOf("brake_" + CORNER[i])); S_PADS.insertLast(slotOf("pads_" + CORNER[i])); }
    initInside(); initPanels(); initDrop();
    SL_OFFI.resize(NS); SL_ONI.resize(NS); KU_OFFI.resize(NS); KU_ONI.resize(NS); KD_FIT.resize(KD_ID.length()); KD_BEDSIZE.resize(KD_ID.length());
    for (uint i = 0; i < NS; i++)
    {
        for (int v = 0; v < 2; v++)
        {
            array<string>@ a = (v == 0 ? SL_OFF[i] : KU_OFF[i]).split(" "), b = (v == 0 ? SL_ON[i] : KU_ON[i]).split(" "); array<int>@ off, on_; if (v == 0) { @off = @SL_OFFI[i]; @on_ = @SL_ONI[i]; } else { @off = @KU_OFFI[i]; @on_ = @KU_ONI[i]; }      // not with ? : that makes copies
            for (uint j = 0; j < a.length(); j++) if (a[j] != "") off.insertLast(F_KEY.find(a[j]) >= 0 ? 1000 + F_KEY.find(a[j]) : slotOf(a[j]));
            for (uint j = 0; j < b.length(); j++) if (b[j] != "") on_.insertLast(slotOf(b[j]));
        }
    }
    for (uint i = 0; i < KD_ID.length(); i++)
    {
        array<string>@ a = KD_SLOTS[i].split(" ");
        for (uint j = 0; j < a.length(); j++) KD_FIT[i].insertLast(slotOf(a[j]));
        string k = KD_ID[i]; if (k.findFirst("bed_") == 0) KD_BEDSIZE[i] = vector3(1.79f + 0.48f * KD_UNITS[i], k == "bed_tow" ? 0.93f : k == "bed_flat" || k == "bed_fifth" ? 0.96f : 0.70f, k == "bed_flat" ? 0.95f : 0.76f);
        if (stepBed(k)) KD_BEDSIZE[i].z = 0.60f;
    }
    initWrench();
}

/// One vehicle: its frame length and what is bolted to it
class Rig
{
    int id = -1; int frame = 1; bool loose = false; double odo = 0.0, eKm = 0.0; float dirtShown = -1.f;                                                                 // km: on the truck, and on the engine that is in it
    float oil = -1.f, oilLife = 1.f, water = -1.f, fluid = -1.f, clutch = 1.f, cap = -1.f, tWater = -1.f, tOil = 20.f, tTrans = 20.f; bool wet = true;      // litres (-1 = full; fluid is the transmission's), 0..1 of its life, and temperatures; see rigit_engine.as
    // deco: the livery each part was given, see rigit_livery.as
    array<float> psi = {PSI_GOOD, PSI_GOOD, PSI_GOOD, PSI_GOOD};                                                                                 // air in the tires, by corner; see rigit_tires.as
    array<float> adj(7, 0.f);                                                                                                               // what is set on it, see rigit_tune.as
    array<string> boxed;                                                                                                                     // what lies in the roof box, see rigit_roofbox.as
    array<string> kind, deco; array<float> cond, dirt; array<color> c1, c2; color trim = TRIM_STOCK;                                                    // trim: seats, door panels, carpet
    array<float> gap(PN_N, 0.f), gapTo(PN_N, 0.f);                                                                                              // how far hood, hatch and so on are open, 0..1; see rigit_panels.as
    Rig() { kind.resize(NS); cond.resize(NS); dirt.resize(NS); c1.resize(NS); c2.resize(NS); deco.resize(NS); wipe(); }
    void wipe() { for (uint i = 0; i < NS; i++) { kind[i] = ""; cond[i] = 1.f; dirt[i] = 0.f; c1[i] = STOCK1; c2[i] = STOCK2; deco[i] = ""; } for (int i = 0; i < PN_N; i++) gap[i] = gapTo[i] = 0.f; for (int i = 0; i < 4; i++) psi[i] = PSI_GOOD; for (int i = 0; i < 6; i++) adj[i] = 0.f; }
    bool has(int s) const { return s >= 0 && kind[s] != ""; }
    void set(int s, string k, float c = 1.f) { kind[s] = k; cond[s] = c; }
    /// The list the engine builds the vehicle from. Brake pads change nothing in the build, so they are left out.
    string config() const
    {
        if (frame == KUMO) { string k = "f4+kumo+" + (turboOn(this) ? "turbo+" : "") + (allDriven(this) ? "awd+" : ""); for (uint i = 0; i < NS; i++) if (kind[i] != "" && SL_ID[i].findFirst("pads") != 0) k += SL_ID[i] + "+" + SL_ID[i] + "." + kind[i] + "+"; return k; }
        string s = "f" + frame + (turboOn(this) ? "+turbo+" : "+") + (allDriven(this) ? "4wd+" : "");
        for (uint i = 0; i < NS; i++) if (kind[i] != "" && SL_ID[i].findFirst("pads") != 0) { s += SL_ID[i] + "+"; if (kind[i] != SL_ID[i]) s += kind[i] + "+"; if (isWheel(kind[i])) s += SL_ID[i] + "." + kind[i] + "+" + SL_ID[i] + "." + tireOf(kind[i]) + "+"; }      // which corner has which wheel, and which tire is on that
        return s;
    }
    void preset(int p)
    {
        wipe(); frame = PRESET_FRAME[p]; array<string>@ a = PRESET_PARTS[p].split(" ");
        for (uint i = 0; i < a.length(); i++) { int e = a[i].findFirst("="); if (e > 0) set(slotOf(a[i].substr(0, e)), a[i].substr(e + 1)); }
        dyeRig(this, trim);
    }
    /// The other way round: a vehicle that was already in the world
    void read(string cfg)
    {
        wipe(); int e = cfg.findFirst("="); if (e < 0 && cfg.findFirst("+") < 0) { preset(0); return; }
        array<string>@ a = cfg.substr(e + 1).split("+");
        for (int f = 0; f <= KUMO; f++) if (a.find("f" + f) >= 0) frame = f;
        for (uint s = 0; s < NS; s++)
        {
            if (SL_ID[s].findFirst("pads") == 0) { if (a.find("brake_" + SL_ID[s].substr(5)) >= 0) set(s, "pads"); continue; }
            if (a.find(SL_ID[s]) < 0) continue;
            if (frame == KUMO) { for (uint k = 0; k < a.length(); k++) if (a[k].findFirst(SL_ID[s] + ".") == 0) set(s, a[k].substr(SL_ID[s].length() + 1)); continue; }
            if (S_WHEEL.find(s) >= 0) { set(s, "wheel"); for (uint k = 0; k < a.length(); k++) if (a[k].findFirst(SL_ID[s] + ".wheel") == 0) set(s, a[k].substr(SL_ID[s].length() + 1)); continue; }
            for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && a.find(KD_ID[k]) >= 0 && (!behindSeat(s) || roomFor(kind[S_CAB], s).find(KD_ID[k]) >= 0)) set(s, KD_ID[k]);
        }
        dyeRig(this, trim);
    }
    void paintAll(color a, color b) { for (uint i = 0; i < NS; i++) if (!SL_INSIDE[i]) { c1[i] = a; c2[i] = b; } }
    void dirtMore(float d) { for (uint i = 0; i < NS; i++) if (!SL_INSIDE[i]) dirt[i] = clamp(dirt[i] + d, 0.f, 1.f); }
    void dirtAll(float d) { for (uint i = 0; i < NS; i++) dirt[i] = d; }
    float tail() const { return frame == KUMO ? KU_TAIL[bodyNo(this)] : 3.94f + 0.48f * frame; }
    vector3 slotPos(int s) const { if (frame == KUMO) { vector3 a, b; kumoBox(this, s, a, b); return (a + b) * 0.5f; } vector3 p = SL_POS[s]; if (SL_TAIL[s]) p.x += tail(); p.y -= lift() * SL_DROP[s]; return p; }
    float lift() const { return frame == KUMO ? 0.f : liftOf(kind[S_LIFT]); }
    float rideUp() const { string w = kind[S_WHEEL[2]] != "" ? kind[S_WHEEL[2]] : kind[S_WHEEL[3]]; return lift() + wheelR(w) - (frame == KUMO ? KUMO_R : TYRE_R); }      // how much higher than stock it stands: the road is this far below 0 in the truck's own frame
    vector3 bedSize() const { if (frame == KUMO) return isUte(kind[S_CAB]) ? vector3(1.695f, 0.51f, 0.62f) : vector3(0, 0, 0); int k = kindOf(kind[S_BED]); return k < 0 ? vector3(0, 0, 0) : KD_BEDSIZE[k]; }
}
array<Rig@> rigs;                                      // every vehicle we know the parts of
Rig@ rig = null;                                       // the player's own
Rig@ rigOf(BeamClass@ t)
{
    if (@t == null) return rig;
    int id = t.getInstanceId(); if (rig.id == id) return rig;
    for (uint i = 0; i < rigs.length(); i++) if (rigs[i].id == id) return rigs[i];
    Rig r; r.id = id; r.read(t.getSectionConfig()); rigs.insertLast(@r); return @r;
}

// ---- the truck's own frame: x to the back from the front axle, y up from the ground, z to its left (as in the truck file) ----
bool hasFrame(BeamClass@ t) { return t.getNodeByName("fr_A3Rd") >= 0 && !t.isBike(); }      // a truck or a car: bikes have rules of their own, rigit_bikes.as
vector3 nodeAt(BeamClass@ t, string n) { int i = t.getNodeByName(n); return i >= 0 ? t.getNodePosition(i) : t.getVehiclePosition(); }
vector3 frameVel(BeamClass@ t) { int i = t.getNodeByName("fr_A4Rd"); return t.getNodeVelocity(i < 0 ? 0 : i); }
void frameOf(BeamClass@ t, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z)
{
    int a = t.getNodeByName("fr_A3Rd"); if (a < 0 && isHaul(t)) { haulFrame(t, o, x, y, z); return; }         // a trailer has rails of its own
    o = a >= 0 ? t.getNodePosition(a) : t.getVehiclePosition();
    x = (nodeAt(t, "fr_A5Rd") - o).normalisedCopy(); z = (nodeAt(t, "fr_A3Ld") - o).normalisedCopy();
    y = cross(z, x).normalisedCopy(); z = cross(x, y).normalisedCopy();
    o = o - x * 0.90f - y * 0.305f + z * 0.44f;
}
vector3 toTruck(BeamClass@ t, vector3 p) { vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 d = p - o; return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
/// The same place in the picture the camera is in: for what is drawn onto the truck, like its screens
vector3 seenTruck(BeamClass@ t, vector3 l)
{
    int a = t.getNodeByName("fr_A3Rd"), b = t.getNodeByName("fr_A5Rd"), c = t.getNodeByName("fr_A3Ld"); if (a < 0 || b < 0 || c < 0) return fromTruck(t, l); vector3 o = t.getDrawnPosition(a), x = (t.getDrawnPosition(b) - o).normalisedCopy(), z = (t.getDrawnPosition(c) - o).normalisedCopy(), y = cross(z, x).normalisedCopy(); z = cross(x, y).normalisedCopy();
    return o + x * (l.x - 0.90f) + y * (l.y - 0.305f) + z * (l.z + 0.44f);
}
vector3 fromTruck(BeamClass@ t, vector3 l) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return o + x * l.x + y * l.y + z * l.z; }
quaternion truckTurn(BeamClass@ t) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return quaternion(x, y, z); }
float truckYaw(BeamClass@ t) { vector3 d = nodeAt(t, "fr_A5Rd") - nodeAt(t, "fr_A3Rd"); return atan2(-d.z, d.x) * 57.29578f; }

/// Put a rig into the world, front axle over `at`
BeamClass@ spawnRigAt(Rig@ r, vector3 at, float yaw)
{
    BeamClass@ t = game.spawnRig(isKumo(r) ? KUMO_FILE : U1500_FILE, at, yaw, r.config()); if (@t == null) { game.log("[RigIt] FATAL: no vehicle"); return null; }
    r.id = t.getInstanceId(); if (@r != @rig) rigs.insertLast(r);
    EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) e.switchOff();
    @actors = game.getAllTrucks(); applyRig(r, t); return t;
}
/// A straight, whole truck with the same parts takes the place of your old one. The old one goes up and away first, two trucks in one spot blow apart
BeamClass@ freshTruck(vector3 at, float yaw, float gallonsAtLeast = 0.f)
{
    BeamClass@ t = actorById(truckId); float f = 0.f; if (@t != null) { f = fuelIn(t); if (@me != null && me.getInstanceId() == truckId) game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); t.carryTo(at + vector3(0, 300.f, 0), quaternion(1, 0, 0, 0)); removeActor(truckId); }
    BeamClass@ n = spawnRigAt(rig, at, yaw); if (@n == null) return null; truckId = rig.id; n.setParkingBrake(true); lastPosOk = false; setFuel(n, max(f, gallonsAtLeast)); return n;
}
/// Bring the vehicle in line with its list of parts. Everything that stays on stays exactly where and how it is.
BeamClass@ refit(Rig@ r, string fresh = "")
{
    BeamClass@ t = actorById(r.id); if (@t == null) return null;
    if (t.getSectionConfig() != r.config())
    {
        BeamClass@ n = game.rebuildRig(r.id, r.config(), fresh);
        if (@n == null) { game.log("[RigIt] rebuild failed: " + r.config()); return t; }
        int old = r.id; r.id = n.getInstanceId(); if (truckId == old) truckId = r.id; if (wreckId == old) wreckId = r.id;
        @actors = game.getAllTrucks(); @me = game.getCurrentTruck(); @t = n;
    }
    applyRig(r, t); return t;
}

// ---------------------------------------------------------------- can it run?

/// Why it won't start, "" if it will
string startProblem(Rig@ r)
{
    if (@r == @rig && !hasKeys) return "No key";
    if (!r.has(S_ENGINE)) return "No engine";
    string m = motorProblem(r); if (m == "") m = smallProblem(r); if (m != "") return m;
    if (!r.has(S_BATTERY)) return "No battery";
    if (!r.has(S_TANK)) return "No fuel tank";
    if (!r.has(S_TRANS)) return "No transmission";
    m = steerProblem(r); if (m == "") m = apartStart(r); if (m == "") m = apartSteer(r); if (m == "") m = apartDrive(r); if (m != "") return m;
    if (isKumo(r)) { m = kumoProblem(r); if (m != "") return m; }
    else if (!r.has(S_SHAFT)) return "No driveshaft";
    if (!isKumo(r) && (!r.has(S_AXLE) || !r.has(S_DIFF))) return "No differential";
    if (seized(r)) return "The engine has seized, it needs replacing";
    if (fluidIn(r, F_OIL) < 0.4f) return "No oil in the engine";
    return "";
}
int wheelNo(BeamClass@ t, int i) { return t.getWheelByNode(HUB_NODE[i]); }
/// Nobody gets into a truck without a seat, without the key, or two metres up. Kept current while you stand next to it
void lockDoors(Rig@ r, BeamClass@ t) { t.setDoorsLocked((@r != @rig && r.id == wreckId && !repoReady()) || (@r == @rig && !hasKeys) || !r.has(S_CAB) || !r.has(S_SEAT) || upOnLift(t) || tradeLocks(r)); }
/// Condition, paint and locks: everything about the parts that isn't their shape
void applyRig(Rig@ r, BeamClass@ t)
{
    for (int i = 0; i < 4; i++) applyWheel(r, t, i);
    applySprings(r, t); paintRig(r, t); lvDress(r, t); pourIn(r, t); applyPanels(r, t);
    dressDrop(r, t); dressBelt(r, t); lockDoors(r, t); blockStart(r, t); applyTune(r, t); t.setOdometer(r.odo / 1.609344);
}
void blockStart(Rig@ r, BeamClass@ t) { t.setStartBlocked((@r != @rig && r.id == wreckId && !repoReady()) || startProblem(r) != ""); }
void applyWheel(Rig@ r, BeamClass@ t, int i)
{
    int w = wheelNo(t, i); if (w < 0) return;
    t.setWheelPressure(w, psiOf(r.psi[i]) / PSI_GOOD); t.setWheelCondition(w, (0.55f + 0.45f * r.cond[S_WHEEL[i]]) * airGrip(r.psi[i]), r.has(S_PADS[i]) && r.has(S_BRAKE[i]) ? 0.15f + 0.85f * r.cond[S_PADS[i]] : 0.f);
}
void applySprings(Rig@ r, BeamClass@ t)
{
    swaySet(r, t);
    for (int k = 0; k < 2; k++)
    {
        string s = k == 0 ? "L" : "R"; int f = slotOf("coil_" + s), b = slotOf(isKumo(r) ? "rstrut_" + s : "leaf_" + s); float c = r.cond[f], l = r.cond[b];
        springSet(r, t, "h" + s + "_BL", "fr_ST" + s, f, 0.75f + 0.25f * c, 0.15f + 0.85f * c, isKumo(r) ? 0.63f : 0.69f, 0); camberSet(r, t, s);
        if (isKumo(r)) { springSet(r, t, "ax_" + s + "I", "fr_RT" + s, b, 0.75f + 0.25f * l, 0.15f + 0.85f * l, 0.56f, 1); continue; }
        int q = slotOf("shock_" + s); float d = r.cond[q], a1, a2, a3; springSet(r, t, "ax_" + s + "I", "fr_RT" + s, b, 0.8f + 0.2f * l, 1.f, 0.55f, 1); springOf(r.kind[q], a1, a2, a3); t.setSpringCondition("ax_" + s + "U", "fr_RT" + s, 1.f, (0.1f + 0.9f * d) * a2);
    }
}
void paintRig(Rig@ r, BeamClass@ t)
{
    float sum = 0; t.setTrim(r.trim);
    for (uint s = 0; s < NS; s++)
    {
        sum += r.dirt[s]; if (!r.has(s) || slMesh(r, s) == "") continue;
        array<string>@ m = slMesh(r, s).split(" ");
        for (uint i = 0; i < m.length(); i++) t.setPartPaint(swap(swap(swap(m[i], "@", r.kind[s]), "#", "" + r.frame), "~", r.has(S_LIFT) ? "_l" + units(r.kind[S_LIFT]) : "") + ".mesh", r.c1[s], r.c2[s], r.dirt[s] * (SL_INSIDE[s] ? 0.2f : 1.f));
    }
    if (!isKumo(r)) t.setPartPaint("pickup_frame_" + r.frame + ".mesh", STOCK1, STOCK2, sum / NS); r.dirtShown = r.dirt[S_CAB];
}
string swap(string s, string what, string by) { int i = s.findFirst(what); return i < 0 ? s : s.substr(0, i) + by + s.substr(i + 1); }

// ---------------------------------------------------------------- wear, once per frame while driving

vector3 lastPos; bool lastPosOk = false; float shownTimer = 0.f, agedM = 0.f; vector3 vel;    // agedM: the engine ages in steps of a few yards, single frames are too small to count
/// Running into things: the parts on that side take it. A shop puts them right (rigit_help.as), or you do
vector3 hitV; float hitT = 0.f, hitSay = 0.f; int hitOf = -1;
void hitParts(Rig@ r, string parts, float much) { array<string>@ a = parts.split(" "); for (uint i = 0; i < a.length(); i++) { int s = slotOf(a[i]); if (r.has(s)) r.cond[s] = clamp(r.cond[s] - much * (0.45f + 0.55f * chance()), 0.02f, 1.f); } }
void bumps(BeamClass@ t, Rig@ r, float dt)
{
    hitSay -= dt; hitT += min(dt, 0.05f); vector3 v = frameVel(t); if (hitOf != t.getInstanceId() || !lastPosOk) { hitOf = t.getInstanceId(); hitV = v; hitT = 0.f; return; }
    if (hitT < 0.08f) return; vector3 d = v - hitV; float hard = d.length(); hitV = v; hitT = 0.f; if (hard > 1.6f && hard < 70.f) game.padRumble(clamp(hard / 9.f, 0.15f, 1.f), clamp(hard / 18.f, 0.12f, 0.6f)); if (hard < 3.4f || hard > 70.f) return;      // 8 mph gone in the blink of an eye
    vector3 o, x, y, z; frameOf(t, o, x, y, z); float lx = d.dotProduct(x), ly = d.dotProduct(y), lz = d.dotProduct(z), m = clamp((hard - 3.4f) / 16.f, 0.02f, 0.7f);
    if (abs(ly) > abs(lx) && abs(ly) > abs(lz)) { if (hard < 5.5f) return; hitParts(r, "shock_L shock_R coil_L coil_R leaf_L leaf_R hub_L hub_R rhub_L rhub_R rstrut_L rstrut_R", m * 0.7f); }
    else if (abs(lx) >= abs(lz)) { if (lx > 0.f) { hitParts(r, "bumper_front nose", m * 1.3f); hitParts(r, "hood fender_L fender_R", m * 0.8f); hitParts(r, "radiator", m * 0.35f); if (hard > 11.f) hitParts(r, "engine", m * 0.15f); } else { hitParts(r, "bumper_rear tailgate trunk", m * 1.2f); hitParts(r, "bed", m * 0.5f); } }
    else hitParts(r, lz > 0.f ? "door_FR door_RR fender_R hub_R mirror_R" : "door_FL door_RL fender_L hub_L mirror_L", m);
    if (hard > 4.8f) { t.crush(vector3(lx, ly, lz), d); hitV = frameVel(t); }
    if (hitSay <= 0.f) { hitSay = 4.f; if (hard > 11.f) bad("That one's going to cost you"); else if (hard > 6.f) say("Something bent. A shop can look it over"); saveSoon(); }
}
void wearTruck(BeamClass@ t, float dt)
{
    Rig@ r = rigOf(t); EngineClass@ e = t.getEngine();
    if (hasFrame(t)) bumps(t, r, dt);
    vector3 p = t.getVehiclePosition();
    if (!lastPosOk || p.distance(lastPos) > 40.f) { lastPos = p; lastPosOk = true; return; }
    float m = flat(p, lastPos); lastPos = p;
    if (m <= 0.f) return;
    float km = m / 1000.f; r.odo += km; agedM += m; if (@e != null && agedM > 12.f) { agedBy(r, e, agedM / 1000.f); agedM = 0.f; } if (@e != null && e.isRunning()) r.eKm += km; if (@r == @rig) odo = r.odo; t.setOdometer(r.odo / 1.609344);
    float speed = abs(t.getSpeed());
    bool braking = inputs.isKeyDown(KC_S) || inputs.isKeyDown(KC_DOWN);
    for (int i = 0; i < 4; i++)
    {
        int b = S_PADS[i];
        if (r.has(b) && braking && speed > 1.f) r.cond[b] = clamp(r.cond[b] - km * (i < 2 ? 0.08f : 0.05f), 0.f, 1.f);
    }
    wearTires(r, t, km, speed, braking);
    rubTires(r, t, km, speed);
    for (uint i = 0; i < NS; i++)
    {
        r.dirt[i] = clamp(r.dirt[i] + km * 0.03f, 0.f, 1.f);
        if (r.has(i) && (SL_ID[i].findFirst("coil") == 0 || SL_ID[i].findFirst("leaf") == 0 || SL_ID[i].findFirst("shock") == 0 || SL_ID[i].findFirst("rstrut") == 0)) r.cond[i] = clamp(r.cond[i] - km * 0.0025f, 0.f, 1.f);
    }
    shownTimer -= dt;
    if (shownTimer <= 0.f)
    {
        shownTimer = 2.f;
        for (int i = 0; i < 4; i++) applyWheel(r, t, i);
        applySprings(r, t); if (abs(r.dirt[S_CAB] - r.dirtShown) > 0.04f) paintRig(r, t);
    }
}
double odo = 0.0;                                // km, the player's truck: a float would lose the few inches of one frame

// ---------------------------------------------------------------- tools

enum Tool { T_NONE, T_WRENCH, T_SPRAY, T_BRUSH, T_AIR, T_GAUGE, T_BAT, T_GUN, T_CUFFS, T_KEY, T_HEX, T_WIRE }
int tool = T_NONE; bool rDown = false;
color sprayColor; array<color> sprayFrom; string sprayName = ""; float sprayed = 0.f, sprayStep = 0.f;
void updateTool(BeamClass@ t)
{
    bool r = inputs.isKeyDown(KC_R);
    if (r && !rDown && menuId == "" && tool != T_GUN)          // with a gun in hand R reloads it
    {
        if (tool != T_NONE) { if (tool == T_SPRAY) say("Put the spray can away"); else if (tool == T_HEX) say("The furniture tool is back in the closet"); tool = T_NONE; }
        else if (carryId >= 0) say("Put that down first");
        else { tool = T_WRENCH; play("step_metal_2", pos, 0.25f); if (story && tutStep >= 0) say("Wrench out. Every part in reach has a marker, look at one. R puts it away", 4.5f); }
    }
    rDown = r;
}

// ---------------------------------------------------------------- taking parts off and putting them on

bool inGarage(vector3 p) { return flat(p, gLift) < 11.f && shopMine(); }      // a shop of yours, see rigit_start.as
float above(vector3 p) { return p.y - game.getGroundHeight(p); }
bool raised(BeamClass@ t) { return above(nodeAt(t, "fr_A4Rd")) > 0.85f; }
vector3 cornerPos(Rig@ r, BeamClass@ t, int i) { int w = wheelNo(t, i); return w >= 0 ? t.getWheelCentre(w) : t.getNodeByName(HUB_NODE[i]) >= 0 ? nodeAt(t, HUB_NODE[i]) : fromTruck(t, r.slotPos(S_WHEEL[i])); }
bool cornerInAir(Rig@ r, BeamClass@ t, int i) { int w = wheelNo(t, i); return (w < 0 || !t.isWheelOnGround(w)) && above(cornerPos(r, t, i)) > cornerClear(r, i); }
int cornerOf(int s) { return CORNER.find(SL_ID[s].substr(SL_ID[s].length() - 2)); }
// What must be off, drained or raised first is a table (see allClear() in rigit_wrench.as). These two are for what doesn't fit in one.
/// Anything else that keeps this part from coming off, "" if nothing does
string offProblem(Rig@ r, BeamClass@ t, int s)
{
    if (s == S_CAB && isKumo(r)) return "it is the car"; if (SL_INSIDE[s]) { string w = wayIn(r, t, s); if (w != "") return w; }
    if ((s == S_BED && loadCount(t) > 0) || (s == S_CAB && holdCount(t) > 0)) return "empty it first";
    string q = bodyOff(r, t, s); if (q != "") return q;
    return "";
}
/// Anything else that keeps part k from going on here, "" if nothing does
string onProblem(Rig@ r, BeamClass@ t, int s, string k)
{
    if (isKumo(r) && !r.has(S_SUBF) && dropSlot(s)) return "the subframe goes in first"; if (isKumo(r) && (s == S_BRAKE[0] && undone(r, 1) || s == S_BRAKE[1] && undone(r, 0))) return "bolt the strut to the knuckle first";
    if (behindSeat(s)) { string w = insideProblem(r, t, s, k); if (w != "") return w; } else if (SL_INSIDE[s]) { string w = wayIn(r, t, s); if (w != "") return w; }
    string q = bodyOn(r, s, k); if (q != "") return q;       // cab, bed, doors, fenders and wheels that go together
    return suitsMotor(r.kind[S_ENGINE], k) ? "" : "it doesn't fit the " + lower(kindTitle(r.kind[S_ENGINE]));
}
string sideName(int s) { int c = cornerOf(s); if (c >= 0) return W_NAME[c]; string e = SL_ID[s].substr(SL_ID[s].length() - 2); return e == "_L" ? "left" : e == "_R" ? "right" : ""; }
string partName(Rig@ r, int s) { return KD_FIT[kindOf(r.kind[s])].length() > 1 || KD_FIT[kindOf(r.kind[s])][0] != s ? lower(slTitle(r, s)) : lower(kindTitle(r.kind[s])); }
/// The vehicle you are standing at: your own, or on the test level any of them
BeamClass@ workTruck()
{
    if (!story) return truckHere(); BeamClass@ y = yardTruck(); return @y != null ? y : actorById(truckId);
}
/// How far a place is from the body of a truck, seen from above: 0 = in it
float offBody(Rig@ r, BeamClass@ t, vector3 p) { vector3 l = toTruck(t, p); float x = l.x < -1.f ? -1.f - l.x : l.x > r.tail() ? l.x - r.tail() : 0.f, z = abs(l.z) > 0.95f ? abs(l.z) - 0.95f : 0.f; return sqrt(x * x + z * z); }
int hereId = -1;
/// The truck you stand at and look at, whichever it is. Between two of them it doesn't jump back and forth
BeamClass@ truckHere()
{
    BeamClass@ t = null; float bd = 1e9f;
    for (uint i = 0; i < actors.length(); i++)
    {
        BeamClass@ a = actors[i]; if (!isRig(a) || !hasFrame(a)) continue; float far_ = flat(a.getVehiclePosition(), pos), d = far_;
        if (far_ < 9.f) { Rig@ r = rigOf(a); d = offBody(r, a, pos) + 0.7f * offBody(r, a, pos + fwd * 1.3f); }
        if (a.getInstanceId() == hereId) d -= 0.2f; if (d < bd) { bd = d; @t = a; }
    }
    if (@t != null) hereId = t.getInstanceId(); return @t == null ? actorById(truckId) : t;
}

string upper1(string s) { if (s.length() == 0) return s; string c = s.substr(0, 1); uint8 b = c[0]; if (b >= 97 && b <= 122) b -= 32; c[0] = b; return c + s.substr(1); }

/// Shop work: new rails under the same truck
bool swapFrame(Rig@ r, int n)
{
    if (isKumo(r)) { bad("A Kumo has no frame to change"); return false; } int u = units(r.kind[S_CAB]) + units(r.kind[S_BED]);
    if (u > n) { bad("The " + lower(kindTitle(r.kind[S_CAB])) + " and " + lower(kindTitle(r.kind[S_BED])) + " don't fit on that frame"); return false; }
    if (closedBody(r.kind[S_CAB]) && u != n) { bad("That " + bodyWord(r.kind[S_CAB]) + " only fits the " + lower(FRAME_TITLE[u]) + " frame"); return false; }
    r.frame = n; refit(r, "fr_"); good(FRAME_TITLE[n] + " frame under it"); saveSoon(); return true;
}

// ---------------------------------------------------------------- spraying and scrubbing: hold E while walking round the truck

bool besideTruck(BeamClass@ t) { vector3 l = toTruck(t, pos); return l.x > -2.2f && l.x < rigOf(t).tail() + 1.5f && abs(l.z) < 2.45f; }
void workOnBody(BeamClass@ t, float dt)
{
    if (tool != T_SPRAY && tool != T_BRUSH) return;
    Rig@ r = rigOf(t);
    if (tool == T_SPRAY && sprayDye && besideTruck(t)) { dyeInside(t, dt); return; }
    if (!besideTruck(t)) { sideHint = tool == T_SPRAY ? "Walk up to the truck to spray it    R: put the can away" : "Bring the brush to the truck    R: put it back"; return; }
    if (tool == T_SPRAY)
    {
        offId = "spray"; offText = "Spray " + lower(sprayName) + "  " + barText(sprayed); offHold = 0; sideHint = "R: put the can away";
        if (!eDown) return;
        playLoop("spray", pos + fwd);
        if (sprayed <= 0.f || sprayFrom.length() != NS) sprayFrom = r.c1;
        sprayed += dt / 9.f; sprayStep += dt;
        if (sprayStep > 0.25f || sprayed >= 1.f)
        {
            sprayStep = 0.f; float s = clamp(sprayed, 0, 1);
            for (uint i = 0; i < NS; i++) if (!SL_INSIDE[i]) r.c1[i] = color(lerp(sprayFrom[i].r, sprayColor.r, s), lerp(sprayFrom[i].g, sprayColor.g, s), lerp(sprayFrom[i].b, sprayColor.b, s), 1);
            paintRig(r, t);
        }
        if (sprayed >= 1.f) { tool = T_NONE; good("Fresh " + lower(sprayName) + " paint"); eSpent = true; saveSoon(); }
    }
    else
    {
        float most = 0; for (uint i = 0; i < NS; i++) if (r.dirt[i] > most) most = r.dirt[i];
        offId = "scrub"; offText = "Scrub the dirt off  " + barText(1.f - most); offHold = 0; sideHint = "R: put the brush back";
        if (!eDown) return;
        playLoop("scrub", pos + fwd);
        for (uint i = 0; i < NS; i++) r.dirt[i] = clamp(r.dirt[i] - dt / 10.f, 0, 1);
        sprayStep += dt; if (sprayStep > 0.25f || most - dt / 10.f <= 0.f) { sprayStep = 0.f; paintRig(r, t); }
        if (most - dt / 10.f <= 0.f) { tool = T_NONE; good("Clean enough to eat off. Please don't."); eSpent = true; saveSoon(); }
    }
}

// ---------------------------------------------------------------- fuel

const float FUEL_PRICE = 0.90f, PUMP_RATE = 6.f, STATION_RANGE = 16.f;
vector3 stationPos(int i) { return i < int(GAS_STATIONS.length()) ? GAS_STATIONS[i] : EXTRA_STATIONS[i - GAS_STATIONS.length()]; }
int nearestStation(vector3 p, float range = STATION_RANGE)
{
    int best = -1; float bd = range;
    for (int i = 0; i < int(GAS_STATIONS.length() + EXTRA_STATIONS.length()); i++) { float d = stationPos(i).distance(p); if (d < bd) { bd = d; best = i; } }
    return best;
}
float fuelIn(BeamClass@ t) { EngineClass@ e = t.getEngine(); return @e == null ? 0.f : e.getFuel(); }
void setFuel(BeamClass@ t, float litres) { EngineClass@ e = t.getEngine(); if (@e != null) e.setFuel(litres); }
bool payFuel(float litres) { float c = litres * FUEL_PRICE; if (!story) return true; if (money < c) return false; money -= c; return true; }

void fuelInTruck(BeamClass@ t, float dt)
{
    EngineClass@ e = t.getEngine(); if (@e == null) return;
    if (nearestStation(t.getVehiclePosition()) < 0) return;
    if (t.getSpeed() > 1.f) { sideHint = "Stop at the pump to fill up"; return; }
    if (e.getFuel() >= e.getFuelCapacity() - 0.05f) { sideHint = "Tank full"; return; }
    offId = "fuel"; offHold = 0; offText = "Hold to fill up, $" + formatFloat(FUEL_PRICE / 0.264172f, "", 0, 2) + "/gal   " + gal(e.getFuel());
    if (!eDown) return;
    playLoop("fuel", fromTruck(t, vector3(2.9f, 0.8f, 1.f)));
    float put = PUMP_RATE * dt;
    if (!payFuel(put)) { bad("Out of money"); eSpent = true; return; }
    e.addFuel(put);
}
/// On foot with a gas can: pour it into the truck, or refill it at a pump
void gasCan(BeamClass@ t, float dt)
{
    ItemClass@ c = carried(); if (@c == null || info(c).kind != "gascan") return;
    Item@ it = info(c); float left = it.cond * 20.f;
    if (@t != null)
    {
        vector3 l = toTruck(t, pos); Rig@ r = rigOf(t);
        EngineClass@ e = t.getEngine();
        if (@e != null && r.has(S_TANK) && l.x > 1.2f && l.x < r.tail() + 0.7f && abs(l.z) < 2.3f && left > 0.05f && e.getFuel() < e.getFuelCapacity() - 0.05f)
        {
            offId = "pour"; offHold = 0; offText = "Hold to pour gas in the tank   can " + gal(left) + ", tank " + gal(e.getFuel()); sideHint = "Step away to put the can down";
            if (eDown) { float put = e.addFuel(left < 3.5f * dt ? left : 3.5f * dt); it.cond = clamp((left - put) / 20.f, 0, 1); }
            return;
        }
    }
    if (it.cond < 0.99f && nearestStation(pos, 12.f) >= 0)
    {
        offId = "fillcan"; offHold = 0; offText = "Hold to fill the can   " + gal(left) + " of 5.3";
        if (eDown && payFuel(4.f * dt)) it.cond = clamp(it.cond + 4.f * dt / 20.f, 0, 1);
    }
}
void drawDash(BeamClass@ t)
{
    EngineClass@ e = t.getEngine(); if (@e == null) return;
    if (panel("rigit_dash", 0.5f, 0.98f, 0.5f, 1.f, 1.1f))
    {
        ImGui::TextColored(C_DIM, "ENTER: get out   V: ignition   F: starter   N: lights   M: map   " + "U: hide all this");
        if (hasFrame(t))
        {
            Rig@ r = rigOf(t); string w = isDark() && e.isRunning() && !t.getHeadlightsVisible() ? "It's dark. N turns on the lights" : "", p = startProblem(r);
            for (int i = 0; i < 4; i++) { if (r.has(S_WHEEL[i]) && r.cond[S_WHEEL[i]] < 0.2f) w = "Tires worn"; if (r.has(S_WHEEL[i]) && psiOf(r.psi[i]) < 20.f) w = "The " + W_NAME[i] + " tire is " + (psiOf(r.psi[i]) < 5.f ? "flat" : "low on air"); }
            for (int i = 0; i < 4; i++) { if (!r.has(S_PADS[i]) || r.cond[S_PADS[i]] < 0.2f) w = "Brakes worn"; }
            for (int i = 0; i < 4; i++) if (!r.has(S_WHEEL[i])) w = "The " + W_NAME[i] + " wheel is missing";
            string hot = engineWarning(r, e); if (hot != "") w = hot;
            if (e.getFuel() <= 0.f) w = "Out of gas";
            else if (p != "") w = p;
            else if (!e.isRunning() && dryWarning(r) != "") w = dryWarning(r);
            else if (!e.hasContact() && !e.isRunning()) w = "V: turn the key";
            else if (!e.isRunning()) w = e.isGlowing() ? "Glow plugs warming up. Wait, then hold F" : "Ignition on. Hold F to start";
            if (w == "" && e.isRunning() && !e.isManual() && int(e.getAutoShift()) == -1) w = "In park. Left Shift moves the lever: R, N, D"; else if (w == "" && e.isRunning() && !e.isManual() && int(e.getAutoShift()) == 1) w = "In neutral. Left Shift: drive   Left Ctrl: reverse";
            if (w != "") ImGui::TextColored(hot != "" ? C_RED : C_GOLD, w);
            else if (t.isCruising()) ImGui::TextColored(C_GREEN, "Cruise control " + speedText(t.getCruiseSpeed()) + "   Space or brake: off");
            else if (t.getSpeed() > 13.f) ImGui::TextColored(C_DIM, "Space: hold this speed");
        }
    }
    endPanel();
}
