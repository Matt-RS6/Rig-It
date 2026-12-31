// Rig It: the inside of cabs and closed bodies - which seats fit, their colours, cargo behind them, sleeping in the back.
// Included by rigit_game.as. What fits where comes from ROOM and HOLD in tools/truck/catalogue.py.

int S_SEAT2 = -1, S_SEAT3 = -1, S_SLEEPER = -1, S_HATCH = -1; array<bool> SL_INSIDE;
bool INSIDE_ID(string s) { return s == "seat_pass" || s == "dash" || s == "console" || s.findFirst("steering_") == 0 || s.findFirst("panel_") == 0 || s == "trim" || s == "gauges" || s == "nav" || s == "cb" || s == "stickers" || s == "headliner"; }
class Floor { float x0, x1, y, wide, top; Floor() {} Floor(array<string>@ f) { x0 = parseFloat(f[0]); x1 = parseFloat(f[1]); y = parseFloat(f[2]); wide = parseFloat(f[3]); top = parseFloat(f[4]); } }
array<array<Floor@>> KD_FLOOR;                        // by kind of body, front to back
const color TRIM_STOCK(0.437f, 0.324f, 0.272f, 1);
void initInside()
{
    S_SEAT2 = slotOf("seat_rear"); S_SEAT3 = slotOf("seat_third"); S_SLEEPER = slotOf("sleeper"); S_HATCH = slotOf("hatch");
    SL_INSIDE.resize(NS); for (uint i = 0; i < NS; i++) SL_INSIDE[i] = int(i) == S_SEAT || int(i) == S_SEAT2 || int(i) == S_SEAT3 || int(i) == S_SLEEPER || INSIDE_ID(SL_ID[i]);
    KD_FLOOR.resize(KD_ID.length());
    for (uint k = 0; k < KD_ID.length(); k++) { KD_FLOOR[k].resize(0); if (KD_HOLD[k] == "") continue; array<string>@ a = KD_HOLD[k].split("; "); for (uint i = 0; i < a.length(); i++) KD_FLOOR[k].insertLast(Floor(a[i].split(" "))); }
}

// ---------------------------------------------------------------- what a body has room for

/// The words after `slot` in "seat_rear a b; sleeper - c"
array<string> wordsFor(string s, string slot)
{
    array<string> o; array<string>@ a = s.split("; ");
    for (uint i = 0; i < a.length(); i++) { array<string>@ w = a[i].split(" "); if (w[0] == slot) for (uint j = 1; j < w.length(); j++) o.insertLast(w[j]); }
    return o;
}
/// Kinds that fit this place in this body, the one it came with first ("-" = came without)
array<string> roomFor(string cab, int s) { array<string> o; int k = kindOf(cab); if (k >= 0 && s >= 0) o = wordsFor(KD_ROOM[k], SL_ID[s]); return o; }
bool behindSeat(int s) { return s == S_SEAT2 || s == S_SEAT3 || s == S_SLEEPER || s == S_HATCH; }
/// Seats and hatch as the body came from the factory
void bodyDefaults(Rig@ r) { array<int> S = {S_SEAT2, S_SEAT3, S_SLEEPER, S_HATCH}; for (uint i = 0; i < 4; i++) { array<string> k = roomFor(r.kind[S_CAB], S[i]); r.set(S[i], k.length() == 0 || k[0] == "-" ? "" : k[0], r.cond[S_CAB]); if (S[i] == S_HATCH) { r.c1[S_HATCH] = r.c1[S_CAB]; r.c2[S_HATCH] = r.c2[S_CAB]; r.dirt[S_HATCH] = r.dirt[S_CAB]; } } }

/// Seats have to go through a door. Why they can't right now, "" if they can
string wayIn(Rig@ r, BeamClass@ t, int s)
{
    if (isKumo(r)) return kumoWayIn(r, t, s); string c = r.kind[S_CAB]; bool front = panelClear(t, "door_FL") || panelClear(t, "door_FR"), rear = fourDoors(c) && (panelClear(t, "door_RL") || panelClear(t, "door_RR")), back = backClear(t), van = isVan(c); if (van) rear = panelClear(t, "door_RR");
    if (s == S_SEAT) return front ? "" : "open a front door first"; if (INSIDE_ID(SL_ID[s])) return panelWay(r, t, s, front);
    if (s == S_SEAT2) return rear || back || (!fourDoors(c) && !van && front) ? "" : van ? "open the side door or a back door first" : isSuv(c) ? "open the hatch or a door first" : fourDoors(c) ? "open a rear door first" : "open a door first";
    return back ? "" : van ? "open a back door first" : "open the hatch first";
}
/// Why this seat, bed or hatch can't go in here, "" if it can
/// Where the seat in slot s stands in this body, next to where its model has it
vector3 placeOf(string cab, int s)
{
    int i = kindOf(cab); if (i < 0 || KD_PLACE[i] == "") return vector3(0, 0, 0); array<string>@ a = KD_PLACE[i].split("; ");
    for (uint n = 0; n < a.length(); n++) { array<string>@ f = a[n].split(" "); if (f[0] == SL_ID[s]) return vector3(parseFloat(f[1]), parseFloat(f[2]), 0); } return vector3(0, 0, 0);
}
string insideProblem(Rig@ r, BeamClass@ t, int s, string k)
{
    array<string> a = roomFor(r.kind[S_CAB], s); if (isKumo(r)) return a.length() == 0 ? "this one has two seats" : a.find(k) < 0 ? "it is made for another car" : wayIn(r, t, s);
    if (a.length() == 0) return s == S_HATCH ? "only SUV bodies have a hatch" : s == S_SLEEPER ? "it takes an SUV or van body" : s == S_SEAT3 ? "no room for a third row in this body" : "no room behind the seat of this cab";
    if (a.find(k) < 0) return a.find("bench_narrow") >= 0 ? "too wide, it takes a narrow bench" : a[0] == "seat_jump" ? "too big, it takes the jump seat" : "it takes a full-width bench or captain chairs";
    if (s == S_HATCH) return "";
    string w = wayIn(r, t, s); if (w != "") return w;
    float to = s == S_SEAT2 ? seatEnd(r, S_SEAT2) : s == S_SEAT3 ? seatEnd(r, S_SEAT3) : 99.f, from = s == S_SEAT3 ? seatEnd(r, S_SEAT3) - 0.8f : 0.f;
    for (uint i = 0; i < things.length(); i++) if (things[i].getId() != carryId) { vector3 l = toTruck(t, things[i].getPosition()); float h = things[i].getHalfSize().x; if (inHold(r, l) && l.x - h < to && l.x + h > from) return "clear the floor first"; }
    return "";
}

// ---------------------------------------------------------------- cargo behind the seats

float seatEnd(Rig@ r, int s) { int k = kindOf(r.kind[S_CAB]); if (k < 0) return 3.02f; array<string> a = wordsFor(KD_SEATEND[k], SL_ID[s]); return a.length() > 0 ? float(parseFloat(a[0])) : 3.02f; }
/// Where the room for cargo begins: behind the last seat that is in
float holdFront(Rig@ r) { float x = isKumo(r) ? 2.12f : 2.05f; if (r.has(S_SEAT2)) x = seatEnd(r, S_SEAT2); if (r.has(S_SEAT3)) x = seatEnd(r, S_SEAT3); return x; }
array<Floor@>@ floorsOf(Rig@ r) { int k = kindOf(r.kind[S_CAB]); if (k < 0) { array<Floor@> none; return none; } return KD_FLOOR[k]; }
bool inHold(Rig@ r, vector3 l)
{
    array<Floor@>@ F = floorsOf(r); if (F.length() == 0 || abs(l.z) > 0.95f) return false;
    return l.x > holdFront(r) - 0.1f && l.x < F[F.length() - 1].x1 + 0.12f && l.y > F[0].y - 0.12f && l.y < 1.76f;
}
int holdCount(BeamClass@ t) { Rig@ r = rigOf(t); int n = 0; for (uint i = 0; i < things.length(); i++) if (things[i].getId() != carryId && inHold(r, toTruck(t, things[i].getPosition()))) n++; return n; }
class Berth { float x, z, y, top; Berth(float a, float b, float c, float d) { x = a; z = b; y = c; top = d; } }
/// Two abreast, as many rows as there is floor, deepest first. The bed, folded down, keeps the left side to itself
array<Berth@> holdBerths(Rig@ r, float half = 0.28f)
{
    array<Berth@> o; array<Floor@>@ F = floorsOf(r); float front = holdFront(r); if (isKumo(r)) { for (uint f = 0; f < F.length(); f++) { float a = F[f].x0 > front ? F[f].x0 : front, len = F[f].x1 - a; for (int i = int((len + 0.02f) / (2.f * half)) - 1; i >= 0; i--) o.insertLast(Berth(F[f].x1 - half - 2.f * half * i, 0.f, F[f].y, F[f].top)); } return o; } bool bed = r.has(S_SLEEPER) && r.gapTo[PN_BED] > 0.5f, folded = r.has(S_SLEEPER) && !bed;
    for (uint f = 0; f < F.length(); f++)
    {
        float a = F[f].x0 > front ? F[f].x0 : front, len = F[f].x1 - a; if (len < 2.f * half - 0.02f) continue; float step = 2.f * half + 0.15f;
        for (int i = int((len - 2.f * half + 0.02f) / step); i >= 0; i--) for (int j = 0; j < (bed && F[f].x1 > r.tail() - 1.9f ? 1 : 2); j++) o.insertLast(Berth(F[f].x1 - half - step * i, 0.59f * j - 0.295f, F[f].y, j == 1 && folded ? 1.30f : F[f].top));      // folded up, it leans over the left side
    }
    return o;
}
/// A free place for something of this size: on the floor if it can, on top of the load if it must
bool holdPlace(BeamClass@ t, vector3 h, int self, vector3 &out where)
{
    Rig@ r = rigOf(t); array<Berth@> B = holdBerths(r, h.x > 0.28f ? h.x : 0.28f);
    for (int layer = 0; layer < 3; layer++) for (uint i = 0; i < B.length(); i++)
    {
        float z = B[i].z; if (h.z > 0.30f && !isKumo(r)) z = h.z > 0.55f ? 0.f : (z > 0.f ? 0.60f - h.z : h.z - 0.60f);
        vector3 at(B[i].x, B[i].y + h.y + 0.02f, z);
        if (layer > 0) { float up = B[i].y; for (uint k = 0; k < things.length(); k++) if (things[k].getId() != self) { vector3 l = toTruck(t, things[k].getPosition()), g = things[k].getHalfSize(); if (inHold(r, l) && abs(l.x - at.x) < g.x + h.x - 0.06f && abs(l.z - at.z) < g.z + h.z - 0.06f && l.y + g.y > up) up = l.y + g.y; } at.y = up + h.y + 0.03f; }
        if (at.y + h.y > B[i].top || h.z > (isKumo(r) ? 0.49f : 0.80f)) continue; bool taken = false;
        for (uint k = 0; k < things.length() && !taken; k++) { if (things[k].getId() == self) continue; vector3 l = toTruck(t, things[k].getPosition()), g = things[k].getHalfSize(); taken = inHold(r, l) && abs(l.x - at.x) < g.x + h.x - 0.10f && abs(l.y - at.y) < g.y + h.y - 0.05f && abs(l.z - at.z) < g.z + h.z - 0.10f; }
        if (!taken) { where = fromTruck(t, at); return true; }
    }
    return false;
}
/// How many crates this vehicle takes, for the job board
int loadRoom(BeamClass@ t)
{
    Rig@ r = rigOf(t); int n = closedBody(r.kind[S_CAB]) ? 0 : int(bedSlots(t).length()) * 2; array<Berth@> B = holdBerths(r); for (uint i = 0; i < B.length(); i++) n += B[i].top - B[i].y > 0.96f ? 2 : 1; return n;
}
/// Floors, wheel wells and the wall that keeps cargo off the front seats: felt by loose items only
void holdWalls(Rig@ r, BeamClass@ t)
{
    if (isKumo(r)) { kumoWalls(r, t); return; }
    int k = kindOf(r.kind[S_CAB]); if (k < 0 || KD_FLOOR[k].length() == 0) return; array<Floor@>@ F = KD_FLOOR[k]; float w = 0.90f, front = holdFront(r) - 0.02f; uint n = F.length();
    for (uint i = 0; i < n; i++)
    {
        float a = F[i].x0 - (i > 0 ? 0.04f : 0.10f), b = i + 1 < n ? F[i+1].x0 - 0.04f : F[i].x1 + 0.05f; t.setWall("floor" + i, vector3(a, F[i].y, -w), vector3(b, F[i].y, -w), vector3(b, F[i].y, w), vector3(a, F[i].y, w), false);
        if (i > 0) t.setWall("step" + i, vector3(a, F[i-1].y, -w), vector3(a, F[i-1].y, w), vector3(a, F[i].y, w), vector3(a, F[i].y, -w), false);
    }
    t.setWall("front", vector3(front, 0.45f, -w), vector3(front, 0.45f, w), vector3(front + 0.1f, 1.70f, w), vector3(front + 0.1f, 1.70f, -w), false);
    if (KD_WELL[k] <= 0.f) return; float x0 = KD_WELL[k] - 0.49f, x1 = KD_WELL[k] + 0.49f, y0 = F[n-1].y, y1 = 0.95f, zi = 0.578f;
    for (int s = -1; s <= 1; s += 2)
    {
        float i = zi * s, o = w * s; string q = s < 0 ? "R" : "L";
        t.setWall("wellin" + q, vector3(x0, y0, i), vector3(x1, y0, i), vector3(x1, y1, i), vector3(x0, y1, i), false); t.setWall("welltop" + q, vector3(x0, y1, i), vector3(x1, y1, i), vector3(x1, y1, o), vector3(x0, y1, o), false);
        t.setWall("wellfr" + q, vector3(x0, y0, i), vector3(x0, y0, o), vector3(x0, y1, o), vector3(x0, y1, i), false); t.setWall("wellre" + q, vector3(x1, y0, i), vector3(x1, y0, o), vector3(x1, y1, o), vector3(x1, y1, i), false);
    }
}

/// Which way in you stand at: 0 none, 1 the open back, 2 a side door with cargo floor behind it; 3 the back, but it is shut
int holdDoor(Rig@ r, BeamClass@ t)
{
    if (floorsOf(r).length() == 0 || holdBerths(r, 0.24f).length() == 0) return 0; vector3 l = toTruck(t, pos); if (l.y < -0.6f || l.y > 1.2f) return 0;
    bool van = isVan(r.kind[S_CAB]); if (closedBody(r.kind[S_CAB])) { if (l.x > r.tail() - 0.1f && l.x < r.tail() + 1.35f && abs(l.z) < 1.1f) return backClear(t) ? 1 : 3; }
    if (isKumo(r) || abs(l.z) < 0.8f || abs(l.z) > 1.9f) return 0; string side = l.z > 0.f ? "L" : "R";
    if (r.has(S_SEAT2) || r.has(S_SLEEPER)) return 0;
    if (van) return side == "R" && l.x > 1.6f && l.x < 3.4f && panelClear(t, "door_RR") ? 2 : 0;
    if (fourDoors(r.kind[S_CAB])) return l.x > 1.9f && l.x < 3.2f && panelClear(t, "door_R" + side) ? 2 : 0;
    return l.x > 1.2f && l.x < 2.7f && panelClear(t, "door_F" + side) ? 2 : 0;
}
void loadInside(BeamClass@ t)
{
    ItemClass@ c = carried(); vector3 w; if (@c == null) return; string k = info(c).kind; vector3 h = c.getHalfSize();
    if (!holdPlace(t, h, c.getId(), w)) { bad(holdCount(t) > 0 ? "No room left in there" : "The " + itemTitle(k) + " doesn't fit in there"); return; }
    c.carryTo(w, truckTurn(t)); carryId = -1; play(dropSound(k), w, 0.8f); play("step_metal_1", w, 0.5f); say("Loaded the " + itemTitle(k));
}
/// Can you get at something lying inside? Beds are open, bodies have doors
bool canReach(Rig@ r, BeamClass@ t, vector3 l) { if (!inHold(r, l)) return true; int d = holdDoor(r, t); return d == 1 || (d == 2 && abs(l.x - toTruck(t, pos).x) < 1.3f); }

// ---------------------------------------------------------------- colours

const array<string> DYE_NAME = {"Saddle brown", "Charcoal", "Dove gray", "Oxblood", "Navy", "Hunter green", "Sand", "Teal"};
const array<color>  DYE_COL  = {TRIM_STOCK, color(.13f,.13f,.14f,1), color(.48f,.49f,.50f,1), color(.36f,.09f,.09f,1), color(.12f,.17f,.32f,1), color(.13f,.25f,.17f,1), color(.72f,.63f,.48f,1), color(.13f,.37f,.38f,1)};
const float DYE_COST = 45.f; const int DYE = 100;                                    // cans of dye are numbered from here
bool isCloth(string k) { return k.findFirst("cloth") >= 0 || k == "rear_captain"; }
/// The second tone: pleats a shade darker, cloth a shade lighter
color toneOf(string k, color c) { float f = isCloth(k) ? 0.30f : k.findFirst("leather") >= 0 ? -0.12f : -0.28f; return f > 0.f ? color(lerp(c.r, 0.80f, f), lerp(c.g, 0.79f, f), lerp(c.b, 0.76f, f), 1) : color(c.r * (1.f + f), c.g * (1.f + f), c.b * (1.f + f), 1); }
color coverOf(string k, color trim) { return k == "sleeper" ? color(.74f, .72f, .66f, 1) : trim; }
color secondOf(string k, color trim) { return k == "sleeper" ? trim : toneOf(k, trim); }
bool insideKind(string k) { int i = kindOf(k); return i >= 0 && SL_INSIDE[KD_FIT[i][0]]; }
void dyeRig(Rig@ r, color c) { r.trim = c; for (uint s = 0; s < NS; s++) if (SL_INSIDE[s]) { r.c1[s] = coverOf(r.kind[s], c); r.c2[s] = secondOf(r.kind[s], c); } }
string canName(int n) { return n >= DYE ? DYE_NAME[clampI(n - DYE, 0, DYE_NAME.length() - 1)] : PAINT_NAME[clampI(n, 0, PAINT_NAME.length() - 1)]; }
color canColor(int n) { return n >= DYE ? DYE_COL[clampI(n - DYE, 0, DYE_COL.length() - 1)] : PAINT_COL[clampI(n, 0, PAINT_COL.length() - 1)]; }
bool sprayDye = false; color dyeFrom;
/// Dye goes on seats, door panels and carpet, so a door has to be open
void dyeInside(BeamClass@ t, float dt)
{
    Rig@ r = rigOf(t); if (!r.has(S_CAB)) { sideHint = "There is no cab to dye"; return; }
    if (!(panelClear(t, "door_FL") || panelClear(t, "door_FR") || backClear(t) || ((fourDoors(r.kind[S_CAB]) || isVan(r.kind[S_CAB])) && ((!isVan(r.kind[S_CAB]) && panelClear(t, "door_RL")) || panelClear(t, "door_RR"))))) { sideHint = "Open a door to dye the inside    R: put the can away"; return; }
    offId = "spray"; offText = "Dye the seats and trim " + lower(sprayName) + "  " + barText(sprayed); offHold = 0; sideHint = "R: put the can away";
    if (!eDown) return;
    playLoop("spray", pos + fwd); if (sprayed <= 0.f) dyeFrom = r.trim;
    sprayed += dt / 6.f; sprayStep += dt;
    if (sprayStep > 0.25f || sprayed >= 1.f) { sprayStep = 0.f; dyeRig(r, mix(dyeFrom, sprayColor, clamp(sprayed, 0, 1))); paintRig(r, t); }
    if (sprayed >= 1.f) { tool = T_NONE; good("The inside is " + lower(sprayName) + " now"); eSpent = true; saveSoon(); }
}

// ---------------------------------------------------------------- sleeping: in the house, or on the bed in the back

int napAt = 0; float napT = 0.f; bool napDone = false, napKey = true; vector3 napStood; float napRot = 0.f; BeamClass@ napIn = null;
/// at: 1 the house, 2 the back of a vehicle
void startNap(int at, BeamClass@ t) { if (wantedNow()) { bad("Not with the police looking for you"); return; } napAt = at; napT = 0.f; napDone = false; napKey = true; @napIn = t; napStood = game.getPersonPosition(); napRot = game.getPersonRotation().valueRadians(); tool = T_NONE; if (torchOn) toggleTorch(); console.cVarSet("rigit_screen", "true"); play("bed_down", pos, 0.25f); }
/// Why you can't sleep in the back now, "" if you can
string napProblem(Rig@ r, BeamClass@ t)
{
    if (abs(t.getSpeed()) > 0.3f) return "Stop first"; EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) return "Turn the engine off first";
    if (upOnLift(t)) return "Not up on the lift"; if (@pulledBy(t) != null) return "Not while it's being towed"; return "";
}
void offerNap(BeamClass@ t)
{
    if (@t == null || !hasFrame(t)) return; Rig@ r = rigOf(t); if (!r.has(S_SLEEPER)) return; bool inside = @me != null;
    if (inside) { if (offId != "" || abs(t.getSpeed()) > 0.3f) return; EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) return; }
    else { if (carryId >= 0 || tool != T_NONE || r.gap[PN_BED] < 0.9f) return; if (!panelReach(r, PN_BED, toTruck(t, pos)) || !backClear(t) || aimOff(fromTruck(t, vector3(r.tail() - 1.2f, 1.10f, 0.37f))) > 0.5f) return; }
    if (inside && panelProblem(r, t, PN_BED, true) == "Clear the left side first") return;
    offer("vsleep", "Sleep in the back until morning", inside ? 3.f : 0.12f, 0.8f);
}
bool napAction(string id, BeamClass@ t)
{
    if (id != "vsleep" || @t == null) return false; Rig@ r = rigOf(t); string w = napProblem(r, t); if (w != "") { bad(w); return true; }
    r.gapTo[PN_BED] = 1.f; startNap(2, t); return true;
}
/// The night, in five seconds. True while it lasts
bool runNap(float dt)
{
    if (napAt == 0) return false; string wait = nightWaits(); napT += dt; if (wait != "" && napT > 1.35f) { napT = 1.35f; if (inputs.isKeyDown(KC_E) && !napKey) { endNap(); return false; } } napKey = inputs.isKeyDown(KC_E); if (napAt == 2) { if (@napIn == null) { endNap(); return false; } panelsFrame(dt); }
    vector3 eye, look, feet; quaternion turn;
    if (napAt == 1) { vector3 h = bedDir; h.y = 0; h = h.normalisedCopy(); feet = bedFoot; turn = quaternion(vector3(0, 1, 0), h, cross(vector3(0, 1, 0), h)); eye = feet - h * 1.13f + bedSide * 1.23f + vector3(0, 1.08f, 0); look = feet + h * 0.87f - bedSide * 0.12f - vector3(0, 0.12f, 0); }
    else if (napAt == 3) { vector3 p = CAMP_PAD[tentAt], h = levelled(CAMP_RING[tentAt] - p), s = cross(vector3(0, 1, 0), h); p.y = game.getSurfaceHeight(p + vector3(0, 1.f, 0)); feet = p + h * 0.85f + vector3(0, 0.22f, 0); h = h * -1.f; turn = quaternion(vector3(0, 1, 0), h, cross(vector3(0, 1, 0), h)); eye = p - h * 3.6f + s * 1.3f + vector3(0, 1.25f, 0); look = p + vector3(0, 0.55f, 0); }
    else
    {
        Rig@ r = rigOf(napIn); vector3 o, x, y, z; frameOf(napIn, o, x, y, z); float e = r.tail();
        feet = fromTruck(napIn, vector3(e - 0.13f, 1.195f, 0.37f)); turn = quaternion(y, x * -1.f, z); eye = fromTruck(napIn, vector3(e - 0.10f, 1.56f, -0.62f)); look = fromTruck(napIn, vector3(e - 1.35f, 1.10f, 0.36f));
    }
    game.setPersonLying(true, feet, turn); game.setCameraPosition(eye); game.cameraLookAt(look);
    float dark = clamp((napT - 1.4f) / 0.8f, 0.f, 1.f) * clamp((3.5f - napT) / 0.8f, 0.f, 1.f);
    if (!napDone && napT > 2.25f) { napDone = true; morning(); }
    DS = game.getDisplaySize(); ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_nap", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.AddRectFilled(vector2(0, 0), DS, color(0, 0, 0, dark)); if (wait != "" && napT > 1.f) { U = DS.y / 1080.f; halo(F_BOLD, 28, vector2(DS.x * 0.5f, DS.y * 0.86f), rgb(0xffffff), rgb(0x14191d, 0.9f), wait, 2.f); } ImGui::End(); ImGui::CaptureKeyboardFromApp(true); ImGui::CaptureMouseFromApp(true);
    if (napT > 4.6f) endNap();
    return true;
}
void endNap() { napAt = 0; @napIn = null; game.setPersonLying(false, pos, quaternion(1, 0, 0, 0)); console.cVarSet("rigit_screen", "false"); eSpent = true; if (@me == null) { game.setPersonPosition(napStood); game.setPersonRotation(radian(napRot)); } }
/// 7 o'clock: the night did what nights do, and the engines are cold
void morning()
{
    float h = game.getHour(); if (h > 7.f) dayCount++; game.setHour(7.f); hourWas = 7.f; slept(true); saveSoon(); good(h > 20.f || h < 5.f ? "7 in the morning. Slept like a parked truck" : "7 in the morning. That was a long nap");
    for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i])) { EngineClass@ e = actors[i].getEngine(); if (@e != null && e.hasPowertrain() && !e.isRunning()) e.setTemperatures(18.f, 18.f, 18.f); }
}
