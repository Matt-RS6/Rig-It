#include "rigit_kumo_art.as"      // (generated)
// Rig It: the second kind of vehicle, the Morizaki Kumo. Included by rigit_truck.as.
//
// A Rig with frame 4 is a Kumo. Places both vehicles have share their slot; what is different about them (where it is, what blocks what, what it is
// called) stands in two tables, SL_* for the U1500 and KU_* for the Kumo (rigit_parts_data.as). Ask the functions here, never a table: they take the Rig.
// The body (slot "cab") belongs to the car like the number stamped into it: it never comes off, and no other goes on.

const int KUMO = 4; const array<string> KU_BODY = {"sedan", "coupe", "wagon", "ute"}; const array<float> KU_TAIL = {3.79f, 3.61f, 3.79f, 3.79f};
array<array<int>> KU_OFFI, KU_ONI; int S_PASS = -1, S_TRUNK = -1, S_RACK = -1; array<int> S_CV, S_RHUB;
const string KUMO_FILE = "rigit_kumo.truck", U1500_FILE = "rigit_pickup.truck";
bool isKumo(const Rig@ r) { return r.frame == KUMO; }
/// Any vehicle made of parts
bool isRig(BeamClass@ t) { return isKind(t, "rigit_pickup") || isKind(t, "rigit_kumo"); }
bool kumoPart(string k) { int i = kindOf(k); return i >= 0 && KD_FOR[i] == 2; }
bool ofMake(const Rig@ r, int kind) { return kind < 0 || KD_FOR[kind] == 0 || (KD_FOR[kind] == 2) == isKumo(r); }
int bodyNo(const Rig@ r) { string k = r.kind[S_CAB]; int n = k.length() > 9 ? KU_BODY.find(k.substr(9)) : -1; return n < 0 ? 0 : n; }
bool isUte(string k) { return k == "cab_kumo_ute"; }
bool kumoBody(string k) { return k.findFirst("cab_kumo") == 0; }
void initKumo() { S_PASS = slotOf("seat_pass"); S_TRUNK = slotOf("trunk"); S_RACK = slotOf("rack"); array<string> s = {"R", "L"}; for (uint i = 0; i < 2; i++) { S_CV.insertLast(slotOf("cv_" + s[i])); S_RHUB.insertLast(slotOf("rhub_" + s[i])); } }

string slTitle(const Rig@ r, int s) { return isKumo(r) ? KU_TITLE[s] : SL_TITLE[s]; }
string slUse(const Rig@ r, int s) { return isKumo(r) ? KU_USE[s] : SL_USE[s]; }
array<int>@ slOff(const Rig@ r, int s) { if (isKumo(r)) return @KU_OFFI[s]; return @SL_OFFI[s]; }
array<int>@ slOn(const Rig@ r, int s) { if (isKumo(r)) return @KU_ONI[s]; return @SL_ONI[s]; }
int slReach(const Rig@ r, int s) { return isKumo(r) ? KU_REACH[s] : SL_REACH[s]; }
bool slOpt(const Rig@ r, int s) { return isKumo(r) ? KU_OPT[s] : SL_OPT[s]; }
string slMesh(const Rig@ r, int s) { return isKumo(r) ? KU_MESH[bodyNo(r) * NS + s] : SL_MESH[s]; }
bool slTail(const Rig@ r, int s) { return !isKumo(r) && SL_TAIL[s]; }
/// The box a place fills in a Kumo
void kumoBox(const Rig@ r, int s, vector3 &out lo, vector3 &out hi) { int i = bodyNo(r) * NS + s; lo = KU_LO[i]; hi = lo + KU_SIZE[i]; }
/// The first kind that goes there on this vehicle
string firstFor(Rig@ r, int s) { for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && suits(r, KD_ID[k])) return KD_ID[k]; for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && ofMake(r, k)) return KD_ID[k]; return KD_ID[SL_FIRST[s]]; }
bool isManual(string k) { return k == "trans_m5" || k == "k_m5" || k == "k_m6"; }
string makeName(const Rig@ r) { return isKumo(r) ? "Kumo" : "U1500"; }
string carWord(const Rig@ r) { return isKumo(r) ? "car" : "truck"; }

// ---------------------------------------------------------------- what opens: hood and doors as on the truck, and at the back one panel that is a trunk lid, a tailgate that goes up, or one that comes down

/// Which place the panel p is on this vehicle: a Kumo has its trunk lid where an SUV has its hatch, and a ute's comes down like the truck's
int pnSlot(const Rig@ r, int p) { if (!isKumo(r)) return PN_SLOT[p]; if (p == PN_GATE) return isUte(r.kind[S_CAB]) ? S_TRUNK : -1; if (p == PN_HATCH) return isUte(r.kind[S_CAB]) ? -1 : S_TRUNK; return p == PN_BED || backDoor(p) ? -1 : PN_SLOT[p]; }
int panelAt(const Rig@ r, int s) { return isKumo(r) && s == S_TRUNK ? (isUte(r.kind[S_CAB]) ? PN_GATE : PN_HATCH) : panelNo(SL_ID[s]); }
string kumoPanelName(const Rig@ r, int p) { return p == PN_HATCH && r.kind[S_CAB] != "cab_kumo_wagon" ? "trunk" : PN_NAME[p]; }
void kumoHinge(const Rig@ r, int p, float k, vector3 &out a, float &out turn)
{
    int b = bodyNo(r); if (p == PN_HOOD) { a = vector3(0.50f, 0.950f, -0.5f); turn = -0.95f * k; }
    else if (p == PN_GATE) { a = vector3(3.735f, 0.580f, -0.5f); turn = -1.5708f * k; }
    else if (b == 2) { a = vector3(3.42f, 1.365f, -0.5f); turn = 1.45f * k; } else { a = vector3(b == 1 ? 3.02f : 3.00f, 0.975f, -0.5f); turn = 1.22f * k; }
}
const float KD_HINGE1 = 0.555f, KD_HINGE2 = 1.620f;      // the front edge of the doors, back from the front axle. GfxActor::SwingPanel has them too
float kumoDoorX(int p) { return p < PN_DOOR + 2 ? KD_HINGE1 : KD_HINGE2; }
vector3 kumoHandle(const Rig@ r, int p)
{
    float s = PN_ID[p].length() == 7 && PN_ID[p].substr(6) == "L" ? 1.f : -1.f; int b = bodyNo(r);
    if (isDoor(p)) { float x = kumoDoorX(p), l = p >= PN_DOOR + 2 ? 0.78f : b == 1 ? 1.19f : 0.93f, w = 1.12f * ease(r.gap[p]); return vector3(x + l * cos(w), 0.80f, s * (0.87f + l * sin(w))); }
    vector3 a, h = p == PN_HOOD ? vector3(-0.80f, 0.77f, 0) : p == PN_GATE ? vector3(3.79f, 0.90f, 0) : vector3(KU_TAIL[b], 0.80f, 0); float turn; kumoHinge(r, p, ease(r.gap[p]), a, turn); h = turnZ(h, a, turn); return vector3(h.x, h.y, 0);
}
vector3 kumoLever(const Rig@ r, int p) { float s = PN_ID[p].substr(6) == "L" ? 1.f : -1.f, x = kumoDoorX(p), w = 1.12f * ease(r.gap[p]), l = 0.42f, n = -0.085f; return vector3(x + l * cos(w) - n * sin(w), 0.735f, s * (0.85f + l * sin(w) + n * cos(w))); }
/// The boxes to look at while hood, lid or tailgate are shut
void kumoShut(const Rig@ r, int p, vector3 &out lo, vector3 &out hi) { if (p == PN_HOOD) { lo = vector3(-0.88f, 0.74f, -0.70f); hi = vector3(0.52f, 0.99f, 0.70f); return; } kumoBox(r, S_TRUNK, lo, hi); lo = lo - vector3(0.02f, 0.f, 0.f); hi = hi + vector3(0.03f, 0.02f, 0.f); }
/// Floor, sides and front of the place for cargo
void kumoWalls(Rig@ r, BeamClass@ t)
{
    int b = bodyNo(r); float x1 = KU_TAIL[b] - 0.10f, x0 = b == 3 ? 2.095f : b == 2 ? holdFront(r) - 0.02f : 2.53f, y = b == 3 ? 0.51f : 0.38f, w = b == 3 ? 0.65f : 0.50f, top = b == 3 ? 0.94f : b == 2 ? 1.25f : 0.92f;
    t.setWall("floor0", vector3(x0, y, -w), vector3(x1, y, -w), vector3(x1, y, w), vector3(x0, y, w), false); t.setWall("front", vector3(x0, y, -w), vector3(x0, y, w), vector3(x0, top, w), vector3(x0, top, -w), false);
    t.setWall("sideR", vector3(x0, y, -w), vector3(x1, y, -w), vector3(x1, top, -w), vector3(x0, top, -w), false); t.setWall("sideL", vector3(x0, y, w), vector3(x1, y, w), vector3(x1, top, w), vector3(x0, top, w), false);
}
/// Where cargo stands in a ute's bed, tail first; the struts take the corners in the middle
array<vector3> kumoBerths(bool gate) { array<vector3> o = {vector3(3.38f, 0, -0.31f), vector3(3.38f, 0, 0.31f), vector3(2.80f, 0, 0.f), vector3(2.38f, 0, 0.f)}; if (gate) { o.insertLast(vector3(4.00f, 0, -0.31f)); o.insertLast(vector3(4.00f, 0, 0.31f)); } return o; }

// ---------------------------------------------------------------- can it move

/// Front-wheel drive: both shafts have to be there. "" if all is well
string kumoProblem(const Rig@ r)
{
    if (!r.has(S_CV[0]) || !r.has(S_CV[1])) return "No axle shaft"; return "";
}
/// Both makes: can it be steered?
string steerProblem(const Rig@ r)
{
    if (!r.has(S_RACK)) return "No steering rack"; int c = slotOf("steering_column"), w = slotOf("steering_wheel"); if (!r.has(c)) return "No steering column"; if (!r.has(w)) return "No steering wheel"; return "";
}
/// The inside of a door is reached with that door open, everything else in the front through either one
string panelWay(Rig@ r, BeamClass@ t, int s, bool front)
{
    string id = SL_ID[s]; if (id.findFirst("panel_") != 0) return front ? "" : "open a front door first"; string d = "door_" + id.substr(6); if (panelNo(d) >= 2 && !fourDoors(r.kind[S_CAB]) && id.substr(6, 1) == "R") return front ? "" : "open a door first"; if (!r.has(slotOf(d))) return "it goes on the door"; return panelOpen(t, d) ? "" : "open that door first";
}
/// Has the car a way in for the seats, the dashboard and the rest of the inside? "" if so
string kumoWayIn(Rig@ r, BeamClass@ t, int s)
{
    bool front = panelClear(t, "door_FL") || panelClear(t, "door_FR"), rear = fourDoors(r.kind[S_CAB]) && (panelClear(t, "door_RL") || panelClear(t, "door_RR")); string id = SL_ID[s];
    if (id.findFirst("panel_") == 0) return panelWay(r, t, s, front);
    if (s == S_SEAT2) return rear || (!fourDoors(r.kind[S_CAB]) && front) ? "" : fourDoors(r.kind[S_CAB]) ? "open a rear door first" : "open a door first";
    return front ? "" : "open a front door first";
}

// ---------------------------------------------------------------- where they come from

/// The same place, another ready-made vehicle; for the test menu
BeamClass@ turnInto(Rig@ r, int p)
{
    BeamClass@ t = actorById(r.id); int was = r.frame; vector3 at; float yaw = 0.f; if (@t != null) { at = fromTruck(t, vector3(0, 0.1f, 0)); yaw = truckYaw(t); }
    r.preset(p); r.oil = r.water = r.fluid = -1.f; if (@t == null) return null; if ((was == KUMO) == isKumo(r)) return refit(r);
    if (@r == @rig) return freshTruck(at, yaw); int old = r.id; removeActor(old); return spawnRigAt(r, at, yaw);
}
/// One somebody could have ordered like that: another engine, another gearbox
void kumoRoll(Rig@ r)
{
    array<string> e = {"engine_224p", "engine_224p", "engine_256p", "engine_306p", "engine_214d"};
    if (roll(0.f, 1.f) < 0.5f) { string k = e[int(roll(0.f, 4.99f))]; if (k != r.kind[S_ENGINE]) { r.set(S_ENGINE, k); array<int> S = {S_HEAD, S_INTAKE, S_MANIFOLD, S_CAMS}; for (uint i = 0; i < 4; i++) r.set(S[i], motorPart(k, S[i])); array<int> Z = {S_INJ, S_ECU, S_PUMP}; for (uint i = 0; i < 3; i++) r.kind[Z[i]] = ""; fillSmall(r); } }
    if (roll(0.f, 1.f) < 0.3f && r.kind[slotOf("console")] != "") r.set(S_TRANS, r.kind[S_TRANS] != "k_a4" ? "k_a4" : r.kind[S_CAB] == "cab_kumo_coupe" && roll(0.f, 1.f) < 0.5f ? "k_m6" : "k_m5");
}

// ---------------------------------------------------------------- the shops

/// What a kind is made for: 0 anything, 1 the U1500, 2 the Kumo
int makeOf(string k) { int i = kindOf(k); if (i >= 0) return KD_FOR[i]; if (HC_ITEM.find(k) >= 0) return 2; if (!isTire(k) && !isRim(k)) return 0; int t = tireNo(k), m = rimNo(k); return (t >= 0 && TR_KUMO[t]) || (m >= 0 && RM_KUMO[m]) ? 2 : 1; }
/// Shops show parts for what you have: nobody scrolls past 70 parts for a car he doesn't own
bool ownsMake(int m) { if (m == 0 || !story || (m == 2) == isKumo(rig)) return true; for (uint i = 0; i < fleet.length(); i++) if ((m == 2) == isKumo(fleet[i].r)) return true; return false; }
void kumoPieces()
{
    array<string> L = {"subframe", "", "", "0", "exhaust", "exhaust", "", "0", "fuel_tank", "fuel_tank", "", "0", "rack", "rack", "", "0", "sway_f", "sway_F", "", "0", "sway_r", "sway_R", "", "0", "@", "trans", "", "0", "@", "engine", "", "0", "@", "head", "", "0", "@", "manifold", "", "0", "@", "intake", "", "0", "starter", "starter", "", "0", "radiator", "radiator", "", "0", "battery", "battery", "", "0",
        "cv_L", "cv_L", "cv_R", "0", "hub", "hub_L", "hub_R", "0", "coil", "coil_L", "coil_R", "0", "rhub", "rhub_L", "rhub_R", "0", "rstrut", "rstrut_L", "rstrut_R", "0", "brake_FL", "brake_FL", "brake_FR", "0", "brake_RL", "brake_RL", "brake_RR", "0",
        "steering_column", "steering_column", "", "1", "dash", "dash", "", "1", "console", "console", "", "1", "seat", "seat", "seat_pass", "1", "seat_rear", "seat_rear", "", "1", "%shell", "cab", "", "1", "nose", "nose", "", "1", "hood", "hood", "", "1", "%trunk", "trunk", "", "1", "fender_L", "fender_L", "fender_R", "1", "@", "bumper_front", "", "1", "@", "bumper_rear", "", "1",
        "%door_FL", "door_FL", "door_FR", "1", "%door_RL", "door_RL", "door_RR", "1", "mirror_L", "mirror_L", "mirror_R", "1", "wheel", "wheel_FL", "wheel_FR", "0", "wheel", "wheel_RL", "wheel_RR", "0"};
    for (uint i = 0; i < L.length(); i += 4) pieces.insertLast(Piece(L[i], L[i+1], L[i+2], L[i+3] == "1"));
}
/// The name of its picture on the sheet
string kumoLay(Piece@ p, string body)
{
    string k = p.lay; if (k.substr(0, 1) == "%") return body + "_" + k.substr(1); if (k != "@" && k != "wheel") return k; string on_ = rig.has(p.s) ? rig.kind[p.s] : wantFor(p.s);
    if (p.s == S_TRANS) return on_ == "k_m6" ? "trans_m6" : isManual(on_) ? "trans_m5" : "trans_a4"; if (on_ == "k_bumper_rear_s") return "bumper_rear_sport"; if (on_.findFirst("k_bumper_front") == 0) return "bumper_front"; if (on_ == "k_bumper_rear") return "bumper_rear"; return on_;
}

// ---------------------------------------------------------------- in the driver's seat (rigit_cab.as): the same things, somewhere else
vector3 cabKey(const Rig@ r) { return isKumo(r) ? vector3(0.975f, 0.745f, 0.300f) : CAB_KEY; }
vector3 cabRadio(const Rig@ r) { return isKumo(r) ? vector3(0.990f, 0.812f, 0.f) : CAB_RADIO; }
vector3 eyeOf(const Rig@ r) { return isKumo(r) ? vector3(1.52f, 1.13f, 0.36f) : vector3(1.52f, 1.42f, 0.40f); }
const array<vector3> KUMO_SEAT = {vector3(1.48f, 0.53f, -0.26f), vector3(1.48f, 0.53f, -0.46f), vector3(1.00f, 0.30f, -0.26f), vector3(1.00f, 0.30f, -0.48f)};
vector3 cabSeat(const Rig@ r, int p) { return isKumo(r) ? KUMO_SEAT[p] : CAB_SEAT[p]; }
int kumoPreset() { array<int> P; for (uint i = 0; i < PRESET_FRAME.length(); i++) if (PRESET_FRAME[i] == KUMO) P.insertLast(i); return P[int(roll(0.f, P.length() - 0.01f))]; }
