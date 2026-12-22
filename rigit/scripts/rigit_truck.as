// Rig It: vehicles made of parts - what is fitted where, taking parts off and putting them on, wear, paint, dirt, fuel.
//
// Every place a part can go is a slot (rigit_parts_data.as). A Rig remembers which part sits in each slot and in what
// shape. When that changes, refit() has the engine rebuild the vehicle from its new list of parts, on the spot.

uint NS = 0;
array<string> CORNER = {"FR", "FL", "RR", "RL"}, W_NAME = {"front right", "front left", "rear right", "rear left"}, HUB_NODE = {"hR_AI", "hL_AI", "ax_RI", "ax_LI"};
int slotOf(string id) { return SL_ID.find(id); }
int S_CAB = -1, S_SEAT = -1, S_HOOD = -1, S_BED = -1, S_TAILGATE = -1, S_ENGINE = -1, S_RADIATOR = -1, S_BATTERY = -1, S_TANK = -1, S_TRANS = -1, S_SHAFT = -1, S_DIFF = -1, S_AXLE = -1, S_DOOR_L = -1, S_DOOR_R = -1;
array<int> S_WHEEL, S_BRAKE, S_PADS;                  // by corner, CORNER order
array<array<int>> SL_OFFI, SL_ONI, KD_FIT;            // the name lists as numbers
array<vector3> KD_BEDSIZE;                            // length, floor height, half width of the load floor
const color STOCK1(0.74f, 0.10f, 0.10f, 1), STOCK2(0.81f, 0.81f, 0.80f, 1), PRIMER(0.35f, 0.35f, 0.36f, 1);

int kindOf(string id) { return KD_ID.find(id); }
bool heavyKind(string k) { int i = kindOf(k); return i >= 0 && KD_KG[i] >= 60; }
string kindTitle(string k) { int i = kindOf(k); return i >= 0 ? KD_TITLE[i] : k; }
bool fitsSlot(string k, int s) { int i = kindOf(k); return i >= 0 && KD_FIT[i].find(s) >= 0; }
bool isSuv(string k) { return k.findFirst("cab_suv") == 0; }
bool fourDoors(string k) { return k == "cab_crew" || k == "cab_suv4" || k == "cab_suvx"; }
int units(string k) { int i = kindOf(k); return i >= 0 ? KD_UNITS[i] : 0; }

void initParts()
{
    if (NS > 0) return;
    NS = SL_ID.length();
    S_CAB = slotOf("cab"); S_SEAT = slotOf("seat"); S_HOOD = slotOf("hood"); S_BED = slotOf("bed"); S_TAILGATE = slotOf("tailgate"); S_ENGINE = slotOf("engine"); S_RADIATOR = slotOf("radiator"); S_BATTERY = slotOf("battery"); S_TANK = slotOf("fuel_tank"); S_TRANS = slotOf("trans"); S_SHAFT = slotOf("driveshaft"); S_DIFF = slotOf("diff"); S_AXLE = slotOf("axle"); S_DOOR_L = slotOf("door_FL"); S_DOOR_R = slotOf("door_FR");
    S_LIFT = slotOf("lift"); for (int i = 0; i < 4; i++) { S_FLARE.insertLast(slotOf("flare_" + CORNER[i])); S_WHEEL.insertLast(slotOf("wheel_" + CORNER[i])); S_BRAKE.insertLast(slotOf("brake_" + CORNER[i])); S_PADS.insertLast(slotOf("pads_" + CORNER[i])); }
    initInside(); initPanels();
    SL_OFFI.resize(NS); SL_ONI.resize(NS); KD_FIT.resize(KD_ID.length()); KD_BEDSIZE.resize(KD_ID.length());
    for (uint i = 0; i < NS; i++)
    {
        array<string>@ a = SL_OFF[i].split(" "), b = SL_ON[i].split(" ");
        for (uint j = 0; j < a.length(); j++) if (a[j] != "") SL_OFFI[i].insertLast(slotOf(a[j]));
        for (uint j = 0; j < b.length(); j++) if (b[j] != "") SL_ONI[i].insertLast(slotOf(b[j]));
    }
    for (uint i = 0; i < KD_ID.length(); i++)
    {
        array<string>@ a = KD_SLOTS[i].split(" ");
        for (uint j = 0; j < a.length(); j++) KD_FIT[i].insertLast(slotOf(a[j]));
        string k = KD_ID[i]; if (k.findFirst("bed_") == 0) KD_BEDSIZE[i] = vector3(1.79f + 0.48f * KD_UNITS[i], k == "bed_tow" ? 0.93f : k == "bed_flat" || k == "bed_fifth" ? 0.96f : 0.70f, k == "bed_flat" ? 0.95f : 0.76f);
        if (stepBed(k)) KD_BEDSIZE[i].z = 0.60f;
    }
}

/// One vehicle: its frame length and what is bolted to it
class Rig
{
    int id = -1; int frame = 1; float odo = 0.f, dirtShown = -1.f;
    float oil = -1.f, oilLife = 1.f, water = -1.f, clutch = 1.f, cap = -1.f, tWater = -1.f, tOil = 20.f, tTrans = 20.f; bool wet = true;      // litres, 0..1 of its life, and temperatures; see rigit_engine.as
    // deco: the livery each part was given, see rigit_livery.as
    array<string> kind, deco; array<float> cond, dirt; array<color> c1, c2; color trim = TRIM_STOCK;                                                    // trim: seats, door panels, carpet
    array<float> gap(PN_N, 0.f), gapTo(PN_N, 0.f);                                                                                              // how far hood, hatch and so on are open, 0..1; see rigit_panels.as
    Rig() { kind.resize(NS); cond.resize(NS); dirt.resize(NS); c1.resize(NS); c2.resize(NS); deco.resize(NS); wipe(); }
    void wipe() { for (uint i = 0; i < NS; i++) { kind[i] = ""; cond[i] = 1.f; dirt[i] = 0.f; c1[i] = STOCK1; c2[i] = STOCK2; deco[i] = ""; } for (int i = 0; i < PN_N; i++) gap[i] = gapTo[i] = 0.f; }
    bool has(int s) const { return s >= 0 && kind[s] != ""; }
    void set(int s, string k, float c = 1.f) { kind[s] = k; cond[s] = c; }
    /// The list the engine builds the vehicle from. Brake pads change nothing in the build, so they are left out.
    string config() const
    {
        string s = "f" + frame + "+";
        for (uint i = 0; i < NS; i++) if (kind[i] != "" && SL_ID[i].findFirst("pads") != 0) { s += SL_ID[i] + "+"; if (kind[i] != SL_ID[i]) s += kind[i] + "+"; if (isWheel(kind[i]) && kind[i] != "wheel") s += SL_ID[i] + "." + kind[i] + "+"; }      // which corner has which wheel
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
        for (int f = 0; f < 4; f++) if (a.find("f" + f) >= 0) frame = f;
        for (uint s = 0; s < NS; s++)
        {
            if (SL_ID[s].findFirst("pads") == 0) { if (a.find("brake_" + SL_ID[s].substr(5)) >= 0) set(s, "pads"); continue; }
            if (a.find(SL_ID[s]) < 0) continue;
            if (S_WHEEL.find(s) >= 0) { set(s, "wheel"); for (uint k = 0; k < a.length(); k++) if (a[k].findFirst(SL_ID[s] + ".") == 0) set(s, a[k].substr(SL_ID[s].length() + 1)); continue; }
            for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && a.find(KD_ID[k]) >= 0 && (!behindSeat(s) || roomFor(kind[S_CAB], s).find(KD_ID[k]) >= 0)) set(s, KD_ID[k]);
        }
        dyeRig(this, trim);
    }
    void paintAll(color a, color b) { for (uint i = 0; i < NS; i++) if (!SL_INSIDE[i]) { c1[i] = a; c2[i] = b; } }
    void dirtAll(float d) { for (uint i = 0; i < NS; i++) dirt[i] = d; }
    float tail() const { return 3.94f + 0.48f * frame; }
    vector3 slotPos(int s) const { vector3 p = SL_POS[s]; if (SL_TAIL[s]) p.x += tail(); p.y -= lift() * SL_DROP[s]; return p; }
    float lift() const { return liftOf(kind[S_LIFT]); }
    float rideUp() const { string w = kind[S_WHEEL[2]] != "" ? kind[S_WHEEL[2]] : kind[S_WHEEL[3]]; return lift() + wheelR(w) - TYRE_R; }      // how much higher than stock it stands: the road is this far below 0 in the truck's own frame
    vector3 bedSize() const { int k = kindOf(kind[S_BED]); return k < 0 ? vector3(0, 0, 0) : KD_BEDSIZE[k]; }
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
bool hasFrame(BeamClass@ t) { return t.getNodeByName("fr_A3Rd") >= 0; }
vector3 nodeAt(BeamClass@ t, string n) { int i = t.getNodeByName(n); return i >= 0 ? t.getNodePosition(i) : t.getVehiclePosition(); }
vector3 frameVel(BeamClass@ t) { int i = t.getNodeByName("fr_A4Rd"); return t.getNodeVelocity(i < 0 ? 0 : i); }
void frameOf(BeamClass@ t, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z)
{
    o = nodeAt(t, "fr_A3Rd");
    x = (nodeAt(t, "fr_A5Rd") - o).normalisedCopy(); z = (nodeAt(t, "fr_A3Ld") - o).normalisedCopy();
    y = cross(z, x).normalisedCopy(); z = cross(x, y).normalisedCopy();
    o = o - x * 0.90f - y * 0.305f + z * 0.44f;
}
vector3 toTruck(BeamClass@ t, vector3 p) { vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 d = p - o; return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
vector3 fromTruck(BeamClass@ t, vector3 l) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return o + x * l.x + y * l.y + z * l.z; }
quaternion truckTurn(BeamClass@ t) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return quaternion(x, y, z); }
float truckYaw(BeamClass@ t) { vector3 d = nodeAt(t, "fr_A5Rd") - nodeAt(t, "fr_A3Rd"); return atan2(-d.z, d.x) * 57.29578f; }

/// Put a rig into the world, front axle over `at`
BeamClass@ spawnRigAt(Rig@ r, vector3 at, float yaw)
{
    BeamClass@ t = game.spawnRig("rigit_pickup.truck", at, yaw, r.config()); if (@t == null) { game.log("[RigIt] FATAL: no pickup"); return null; }
    r.id = t.getInstanceId(); if (@r != @rig) rigs.insertLast(r);
    EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) e.switchOff();
    @actors = game.getAllTrucks(); applyRig(r, t); return t;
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
    if (!r.has(S_BATTERY)) return "No battery";
    if (!r.has(S_TANK)) return "No fuel tank";
    if (!r.has(S_TRANS)) return "No transmission";
    if (!r.has(S_SHAFT)) return "No driveshaft";
    if (!r.has(S_AXLE) || !r.has(S_DIFF)) return "No differential";
    if (seized(r)) return "The engine has seized, it needs replacing";
    return "";
}
int wheelNo(BeamClass@ t, int i) { return t.getWheelByNode(HUB_NODE[i]); }
/// Nobody gets into a truck without a seat, without the key, or two metres up. Kept current while you stand next to it
void lockDoors(Rig@ r, BeamClass@ t) { t.setDoorsLocked((@r != @rig && r.id == wreckId) || (@r == @rig && !hasKeys) || !r.has(S_CAB) || !r.has(S_SEAT) || upOnLift(t)); }
/// Condition, paint and locks: everything about the parts that isn't their shape
void applyRig(Rig@ r, BeamClass@ t)
{
    for (int i = 0; i < 4; i++) applyWheel(r, t, i);
    applySprings(r, t); paintRig(r, t); lvDress(r, t); pourIn(r, t); applyPanels(r, t);
    bool ghost = @r != @rig && r.id == wreckId;
    lockDoors(r, t); t.setStartBlocked(ghost || startProblem(r) != "");
}
void applyWheel(Rig@ r, BeamClass@ t, int i)
{
    int w = wheelNo(t, i); if (w < 0) return;
    t.setWheelCondition(w, 0.55f + 0.45f * r.cond[S_WHEEL[i]], r.has(S_PADS[i]) && r.has(S_BRAKE[i]) ? 0.15f + 0.85f * r.cond[S_PADS[i]] : 0.f);
}
void applySprings(Rig@ r, BeamClass@ t)
{
    for (int k = 0; k < 2; k++)
    {
        string s = k == 0 ? "L" : "R"; float c = r.cond[slotOf("coil_" + s)], l = r.cond[slotOf("leaf_" + s)], d = r.cond[slotOf("shock_" + s)];
        t.setSpringCondition("h" + s + "_BL", "fr_ST" + s, 0.75f + 0.25f * c, 0.15f + 0.85f * c);
        t.setSpringCondition("ax_" + s + "I", "fr_RT" + s, 0.8f + 0.2f * l, 1.f); t.setSpringCondition("ax_" + s + "U", "fr_RT" + s, 1.f, 0.1f + 0.9f * d);
    }
}
void paintRig(Rig@ r, BeamClass@ t)
{
    float sum = 0; t.setTrim(r.trim);
    for (uint s = 0; s < NS; s++)
    {
        sum += r.dirt[s]; if (!r.has(s) || SL_MESH[s] == "") continue;
        array<string>@ m = SL_MESH[s].split(" ");
        for (uint i = 0; i < m.length(); i++) t.setPartPaint(swap(swap(swap(m[i], "@", r.kind[s]), "#", "" + r.frame), "~", r.has(S_LIFT) ? "_l" + units(r.kind[S_LIFT]) : "") + ".mesh", r.c1[s], r.c2[s], r.dirt[s] * (SL_INSIDE[s] ? 0.2f : 1.f));
    }
    t.setPartPaint("pickup_frame_" + r.frame + ".mesh", STOCK1, STOCK2, sum / NS); r.dirtShown = r.dirt[S_CAB];
}
string swap(string s, string what, string by) { int i = s.findFirst(what); return i < 0 ? s : s.substr(0, i) + by + s.substr(i + 1); }

// ---------------------------------------------------------------- wear, once per frame while driving

vector3 lastPos; bool lastPosOk = false; float shownTimer = 0.f; vector3 vel;
void wearTruck(BeamClass@ t, float dt)
{
    Rig@ r = rigOf(t); EngineClass@ e = t.getEngine();
    vector3 p = t.getVehiclePosition();
    if (!lastPosOk || p.distance(lastPos) > 40.f) { lastPos = p; lastPosOk = true; return; }
    float m = flat(p, lastPos); lastPos = p;
    if (m <= 0.f) return;
    float km = m / 1000.f; r.odo += km; if (@e != null) agedBy(r, e, km); if (@r == @rig) odo = r.odo;
    float speed = abs(t.getSpeed());
    bool braking = inputs.isKeyDown(KC_S) || inputs.isKeyDown(KC_DOWN);
    for (int i = 0; i < 4; i++)
    {
        int w = S_WHEEL[i], b = S_PADS[i];
        if (r.has(w)) r.cond[w] = clamp(r.cond[w] - km * 0.0035f - (braking && speed > 5.f ? km * 0.02f : 0.f), 0.f, 1.f);
        if (r.has(b) && braking && speed > 1.f) r.cond[b] = clamp(r.cond[b] - km * (i < 2 ? 0.08f : 0.05f), 0.f, 1.f);
    }
    for (uint i = 0; i < NS; i++)
    {
        r.dirt[i] = clamp(r.dirt[i] + km * 0.03f, 0.f, 1.f);
        if (r.has(i) && (SL_ID[i].findFirst("coil") == 0 || SL_ID[i].findFirst("leaf") == 0 || SL_ID[i].findFirst("shock") == 0)) r.cond[i] = clamp(r.cond[i] - km * 0.0025f, 0.f, 1.f);
    }
    shownTimer -= dt;
    if (shownTimer <= 0.f)
    {
        shownTimer = 2.f;
        for (int i = 0; i < 4; i++) applyWheel(r, t, i);
        applySprings(r, t); if (abs(r.dirt[S_CAB] - r.dirtShown) > 0.04f) paintRig(r, t);
    }
}
float odo = 0.f;                                 // km, the player's truck

// ---------------------------------------------------------------- tools

enum Tool { T_NONE, T_WRENCH, T_SPRAY, T_BRUSH }
int tool = T_NONE; bool rDown = false;
color sprayColor; array<color> sprayFrom; string sprayName = ""; float sprayed = 0.f, sprayStep = 0.f;
void updateTool(BeamClass@ t)
{
    bool r = inputs.isKeyDown(KC_R);
    if (r && !rDown && menuId == "")
    {
        if (tool != T_NONE) { if (tool == T_SPRAY) say("Put the spray can away"); tool = T_NONE; }
        else if (carryId >= 0) say("Put that down first");
        else { tool = T_WRENCH; play("step_metal_2", pos, 0.25f); if (story && tutStep >= 0) say("Wrench out. Look at a part, Q picks between them. R puts it away", 4.f); }
    }
    rDown = r;
}

// ---------------------------------------------------------------- taking parts off and putting them on

bool inGarage(vector3 p) { return flat(p, gLift) < 11.f; }
float above(vector3 p) { return p.y - game.getGroundHeight(p); }
bool raised(BeamClass@ t) { return above(nodeAt(t, "fr_A4Rd")) > 0.85f; }
vector3 cornerPos(Rig@ r, BeamClass@ t, int i) { int w = wheelNo(t, i); return w >= 0 ? t.getWheelCentre(w) : t.getNodeByName(HUB_NODE[i]) >= 0 ? nodeAt(t, HUB_NODE[i]) : fromTruck(t, r.slotPos(S_WHEEL[i])); }
bool cornerInAir(Rig@ r, BeamClass@ t, int i) { int w = wheelNo(t, i); return (w < 0 || !t.isWheelOnGround(w)) && above(cornerPos(r, t, i)) > cornerClear(r, i); }
int cornerOf(int s) { return CORNER.find(SL_ID[s].substr(SL_ID[s].length() - 2)); }
string reachProblem(Rig@ r, BeamClass@ t, int s)
{
    if (SL_REACH[s] == 1 && !raised(t)) return "raise the truck first";
    if (SL_REACH[s] == 2 && !cornerInAir(r, t, cornerOf(s))) return "raise the truck first";
    return "";
}
/// Why this part can't come off right now, "" if it can
string offProblem(Rig@ r, BeamClass@ t, int s)
{
    for (uint i = 0; i < SL_OFFI[s].length(); i++) if (r.has(SL_OFFI[s][i]) && !(SL_OFFI[s][i] == S_HOOD && s != S_ENGINE && panelOpen(t, "hood"))) return lower(SL_TITLE[SL_OFFI[s][i]]) + " first";      // small things come out under an open hood
    if (@coupled(t) != null || @pulledBy(t) != null) return "unhook it first";
    if (SL_INSIDE[s]) { string w = wayIn(r, t, s); if (w != "") return w; }
    string q = reachProblem(r, t, s); if (q != "") return q;
    if ((s == S_BED && loadCount(t) > 0) || (s == S_CAB && holdCount(t) > 0)) return "empty it first";
    q = bodyOff(r, t, s); if (q != "") return q;
    if (heavyKind(r.kind[s]) && !inGarage(t.getVehiclePosition())) return "needs the garage hoist";
    EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning() && r.has(S_ENGINE)) return "turn the engine off";
    return "";
}
/// Why this part can't go on here, "" if it can
string onProblem(Rig@ r, BeamClass@ t, int s, string k)
{
    for (uint i = 0; i < SL_ONI[s].length(); i++) if (!r.has(SL_ONI[s][i])) return "needs the " + lower(SL_TITLE[SL_ONI[s][i]]) + " first";
    if (behindSeat(s)) { string w = insideProblem(r, t, s, k); if (w != "") return w; } else if (s == S_SEAT) { string w = wayIn(r, t, s); if (w != "") return w; }
    for (uint i = 0; i < SL_OFFI[s].length(); i++) if (r.has(SL_OFFI[s][i]) && !(SL_OFFI[s][i] == S_HOOD && s != S_ENGINE && panelOpen(t, "hood"))) return "the " + lower(SL_TITLE[SL_OFFI[s][i]]) + " is in the way";
    string q = bodyOn(r, s, k); if (q != "") return q;       // cab, bed, doors, fenders and wheels that go together
    return reachProblem(r, t, s);
}
float reachOf(int s) { return s == S_CAB || s == S_BED ? 2.1f : s == S_ENGINE || s == S_HOOD || s == S_SEAT || behindSeat(s) || s == S_TAILGATE || SL_ID[s].findFirst("bumper") == 0 || SL_ID[s] == "nose" || s == S_AXLE ? 1.6f : 1.2f; }

// the parts within reach, best first; Q steps through the ones that can be worked on
class Near { int slot; float d; string why; }
array<Near@> near_; int favSlot = -1, pick = -1;   // favSlot: what the tutorial is asking for right now
bool picked = false, qWas = false;
void offerTruck(BeamClass@ t)
{
    near_.resize(0); Rig@ r = rigOf(t); if (!hasFrame(t) || (tool != T_WRENCH && carryId < 0)) { pick = -1; return; }
    vector3 hand = pos + fwd * 0.6f + vector3(0, 0.95f, 0); string k = carriedKind(); ItemClass@ held = carried();
    if (@held != null && kindOf(k) < 0) return;
    for (uint s = 0; s < NS; s++)
    {
        bool fit = k != "" && !r.has(s) && fitsSlot(k, s), off = k == "" && tool == T_WRENCH && r.has(s);
        if (!fit && !off) continue;
        int c = SL_REACH[s] == 2 ? cornerOf(s) : -1; vector3 at = c >= 0 ? cornerPos(r, t, c) : fromTruck(t, r.slotPos(s));
        vector3 dv = at - hand; dv.y *= 0.35f; float d = dv.length(), off_ = aimOff(at);
        if (@held != null && heavyKind(k)) { float hd = flat(held.getPosition(), at); if (hd < d) d = hd; }
        d /= reachOf(s); if (d > 1.f) continue; d = d * 0.45f + clamp(off_, 0.f, 1.5f) * 0.55f; if (int(s) == favSlot) d *= 0.25f;
        Near n; n.slot = s; n.d = d; n.why = fit ? onProblem(r, t, s, k) : offProblem(r, t, s);
        if (off && (n.why.findFirst("wheel first") >= 0 || n.why.findFirst("pads first") >= 0)) continue;      // what hides behind a wheel stays hidden
        uint at_ = 0; while (at_ < near_.length() && (near_[at_].why == "" ? 0.f : 10.f) + near_[at_].d <= (n.why == "" ? 0.f : 10.f) + n.d) at_++;
        near_.insertAt(at_, @n);
    }
    uint ready = 0; int now_ = -1;
    for (uint i = 0; i < near_.length(); i++) if (near_[i].why == "") { ready++; if (near_[i].slot == pick) now_ = i; }
    bool q = inputs.isKeyDown(KC_Q), edge = q && !qWas; qWas = q;
    if (ready == 0) { pick = -1; picked = false; if (near_.length() > 0) sideHint = (k == "" ? SL_TITLE[near_[0].slot] : kindTitle(k)) + ": " + near_[0].why; return; }
    if (edge && ready > 1) { now_ = (now_ + 1) % int(ready); picked = true; }
    else if (now_ < 0 || !picked) { if (now_ < 0) picked = false; if (holdTime <= 0.f || now_ < 0) now_ = 0; }
    pick = near_[now_].slot; if (pick < 0) return;
    float kg = KD_KG[kindOf(k == "" ? r.kind[pick] : k)], hold = 1.6f + (kg > 60 ? 2.f : kg / 30.f); string cnd = pct(r.cond[pick]);
    if (k == "") offer("off:" + pick, "Take off the " + partName(r, pick) + " (" + cnd + ")", 0.2f, hold);
    else offer("fit:" + pick, "Fit the " + itemTitle(k) + (sideName(pick) != "" && KD_FIT[kindOf(k)].length() > 1 ? ", " + sideName(pick) : ""), 0.1f, hold);
}
string sideName(int s) { int c = cornerOf(s); if (c >= 0) return W_NAME[c]; string e = SL_ID[s].substr(SL_ID[s].length() - 2); return e == "_L" ? "left" : e == "_R" ? "right" : ""; }
string partName(Rig@ r, int s) { return KD_FIT[kindOf(r.kind[s])].length() > 1 || KD_FIT[kindOf(r.kind[s])][0] != s ? lower(SL_TITLE[s]) : lower(kindTitle(r.kind[s])); }
/// The list of parts at hand, next to the prompt
void drawNear()
{
    if (near_.length() < 2 || menuId != "" || @me != null) return;
    if (panel("rigit_near", 0.985f, 0.5f, 1.f, 0.5f, 1.1f))
    {
        Rig@ r = rigOf(workTruck());
        ImGui::TextColored(C_DIM, "WITHIN REACH      Q: next");
        int shut = 0;
        for (uint i = 0; i < near_.length() && i < 12; i++)
        {
            if (near_[i].why != "" && ++shut > 4) break;
            Near@ n = near_[i]; string name = r.has(n.slot) ? partName(r, n.slot) : lower(SL_TITLE[n.slot]);
            ImGui::TextColored(n.slot == pick ? C_GOLD : n.why == "" ? C_WHITE : C_DIM, (n.slot == pick ? "> " : "  ") + name + (n.why == "" ? "" : ": " + n.why));
        }
    }
    endPanel();
}
/// The vehicle you are standing at: your own, or on the test level any of them
BeamClass@ workTruck()
{
    BeamClass@ t = actorById(truckId); if (story) return t;
    float bd = @t == null ? 1e9f : flat(t.getVehiclePosition(), pos) - 0.5f;
    for (uint i = 0; i < actors.length(); i++) if (isKind(actors[i], "rigit_pickup")) { float d = flat(actors[i].getVehiclePosition(), pos); if (d < bd) { bd = d; @t = actors[i]; } }
    return t;
}

bool truckAction(BeamClass@ t, string id)
{
    int c = id.findFirst(":"); if (c < 0) return false;
    string what = id.substr(0, c); int s = parseInt(id.substr(c + 1)); Rig@ r = rigOf(t);
    if (what == "off")
    {
        string k = r.kind[s], name = partName(r, s); bool heavy = heavyKind(k); vector3 at = fromTruck(t, r.slotPos(s));
        ItemClass@ a = spawnItem(k, heavy ? at : pos + fwd * 0.72f + vector3(0, 1.12f, 0), truckYaw(t), r.cond[s]); if (@a == null) return true;
        paintItem(a, r.c1[s], r.c2[s], r.dirt[s]); lvDressItem(a, r.deco[s]);
        if (s == S_TANK) { info(a).fuel = fuelIn(t); setFuel(t, 0.f); }
        r.kind[s] = r.deco[s] = ""; if (panelNo(SL_ID[s]) >= 0) r.gap[panelNo(SL_ID[s])] = r.gapTo[panelNo(SL_ID[s])] = 0.f; refit(r); game.log("[RigIt] off: " + k); play("part_off", at); if (heavy) play("drop_metal", at, 0.5f);
        carryId = a.getId(); if (heavy) { hoistAt = at; hoistYaw = truckYaw(t); say("The " + name + " is on the hoist. Walk it where you want it"); } else say(name == "" ? "Off" : upper1(name) + " off");
    }
    else if (what == "fit")
    {
        ItemClass@ held = carried(); if (@held == null) return true;
        Item@ it = info(held); r.set(s, it.kind, it.cond); r.c1[s] = it.c1; r.c2[s] = it.c2; r.dirt[s] = it.dirt; r.deco[s] = it.deco; float fuel = it.fuel; string k = it.kind;
        destroyCarried(); BeamClass@ n = refit(r); if (s == S_TANK && @n != null) setFuel(n, fuel);
        play("part_on", pos + fwd * 0.8f); if (KD_KG[kindOf(k)] > 60) play("drop_heavy", pos + fwd * 1.2f, 0.6f);
        game.log("[RigIt] fit: " + k + " in " + SL_ID[s]); good(upper1(partName(r, s)) + " fitted"); picked = false;
    }
    else return false;
    saveSoon(); return true;
}
string upper1(string s) { if (s.length() == 0) return s; string c = s.substr(0, 1); uint8 b = c[0]; if (b >= 97 && b <= 122) b -= 32; c[0] = b; return c + s.substr(1); }

/// Shop work: new rails under the same truck
bool swapFrame(Rig@ r, int n)
{
    int u = units(r.kind[S_CAB]) + units(r.kind[S_BED]);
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

const float FUEL_PRICE = 1.35f, PUMP_RATE = 6.f, STATION_RANGE = 16.f;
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
    offId = "fuel"; offHold = 0; offText = "Hold to fill up, $" + formatFloat(FUEL_PRICE, "", 0, 2) + "/L   " + f1(e.getFuel()) + " L";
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
            offId = "pour"; offHold = 0; offText = "Hold to pour gas in the tank   can " + f1(left) + " L, tank " + f1(e.getFuel()) + " L"; sideHint = "Step away to put the can down";
            if (eDown) { float put = e.addFuel(left < 3.5f * dt ? left : 3.5f * dt); it.cond = clamp((left - put) / 20.f, 0, 1); }
            return;
        }
    }
    if (it.cond < 0.99f && nearestStation(pos, 12.f) >= 0)
    {
        offId = "fillcan"; offHold = 0; offText = "Hold to fill the can   " + f1(left) + " / 20 L";
        if (eDown && payFuel(4.f * dt)) it.cond = clamp(it.cond + 4.f * dt / 20.f, 0, 1);
    }
}
void drawDash(BeamClass@ t)
{
    EngineClass@ e = t.getEngine(); if (@e == null) return;
    if (panel("rigit_dash", 0.5f, 0.98f, 0.5f, 1.f, 1.1f))
    {
        ImGui::TextColored(C_DIM, "ENTER: get out   V: ignition   F: starter   M: map");
        if (hasFrame(t))
        {
            Rig@ r = rigOf(t); string w = "", p = startProblem(r);
            for (int i = 0; i < 4; i++) { if (r.has(S_WHEEL[i]) && r.cond[S_WHEEL[i]] < 0.2f) w = "Tyres worn"; }
            for (int i = 0; i < 4; i++) { if (!r.has(S_PADS[i]) || r.cond[S_PADS[i]] < 0.2f) w = "Brakes worn"; }
            for (int i = 0; i < 4; i++) if (!r.has(S_WHEEL[i])) w = "The " + W_NAME[i] + " wheel is missing";
            string hot = engineWarning(r, e); if (hot != "") w = hot;
            if (e.getFuel() <= 0.f) w = "Out of gas";
            else if (p != "") w = p;
            else if (!e.hasContact() && !e.isRunning()) w = "V: turn the key";
            else if (!e.isRunning()) w = "Ignition on. Hold F to start";
            if (w == "" && e.isRunning() && !e.isManual() && int(e.getAutoShift()) == -1) { w = "In park. W: drive   S: reverse"; }
            if (w != "") ImGui::TextColored(hot != "" ? C_RED : C_GOLD, w);
            else if (t.isCruising()) ImGui::TextColored(C_GREEN, "Cruise control " + speedText(t.getCruiseSpeed()) + "   Space or brake: off");
            else if (t.getSpeed() > 13.f) ImGui::TextColored(C_DIM, "Space: hold this speed");
        }
    }
    endPanel();
}
