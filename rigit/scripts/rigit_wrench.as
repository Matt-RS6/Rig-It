// Rig It: working on the truck. Wrench out, every part within reach gets a marker; the one you look at opens a card that says
// what it is, what shape it is in, and what has to happen before it comes off. Also engines off the truck and the engine stand.
// Included by rigit_game.as.
//
// What blocks what is one table: rigit/tools/truck/catalogue.py (SL_OFF, SL_ON and SL_RIDE here). Cases that don't fit in a
// table, like "one front door off to get the seat out", are in offProblem() and onProblem() in rigit_truck.as.

// ---------------------------------------------------------------- fluids: they count as things to do, next to parts

const int F_OIL = 1000, F_WATER = 1001, F_TRANS = 1002, F_HOOD = 1003;      // where a list of slots says something else than a slot
const array<string> F_KEY = {"oil", "coolant", "fluid", "hood?"};
const array<string> F_DONE = {"Oil drained", "Coolant drained", "Fluid drained", "Hood open or off"}, F_TITLE = {"Engine oil", "Coolant", "Transmission fluid"}, F_ITEM = {"oil", "coolant", "atf"};
array<int> SL_RIDEI;                      // the slot a part stays on when that comes out, -1 = none
array<int> SL_FIRST;                      // the first kind that fits, to know how big an empty place is
void initWrench()
{
    SL_RIDEI.resize(NS); SL_FIRST.resize(NS);
    for (uint i = 0; i < NS; i++) { SL_RIDEI[i] = slotOf(SL_RIDE[i]); SL_FIRST[i] = 0; for (int k = int(KD_ID.length()) - 1; k >= 0; k--) if (KD_FIT[k].find(i) >= 0) SL_FIRST[i] = k; }
}
/// What it was bolted to is off, and took it along: the panel on a door
bool wentAlong(Rig@ r, int n) { if (SL_ID[n].findFirst("panel_") == 0) { int d = slotOf("door_" + SL_ID[n].substr(6)); return d >= 0 && !r.has(d); } array<int>@ o = slOn(r, n); for (uint i = 0; i < o.length(); i++) if (!r.has(o[i])) return true; return false; }
bool bayPart(Rig@ r, int s) { return slOff(r, s).find(F_HOOD) >= 0 && SL_ID[s] != "nose"; }
/// Hood off, or standing open
bool bayOpen(Rig@ r, BeamClass@ t) { return !r.has(S_HOOD) || panelOpen(t, "hood"); }
float fluidCap(Rig@ r, int f) { if (f == F_TRANS) return isManual(r.kind[S_TRANS]) ? 2.6f : 4.6f; BeamClass@ t = actorById(r.id); EngineClass@ e = null; if (@t != null) @e = t.getEngine(); return @e == null || !e.hasPowertrain() ? 5.f : f == F_OIL ? e.getOilCapacity() : e.getCoolantCapacity(); }
float fluidIn(Rig@ r, int f)
{
    if (!r.has(f == F_TRANS ? S_TRANS : S_ENGINE)) return 0.f; float v = f == F_OIL ? r.oil : f == F_WATER ? r.water : r.fluid; return v < 0.f ? fluidCap(r, f) : v;
}
bool drained(Rig@ r, int f) { return fluidIn(r, f) < 0.12f; }
void setFluid(Rig@ r, int f, float litres)
{
    if (f == F_OIL) r.oil = litres; else if (f == F_WATER) r.water = litres; else r.fluid = litres;
    BeamClass@ t = actorById(r.id); if (@t == null) return; EngineClass@ e = t.getEngine(); if (@e == null || !e.hasPowertrain()) return;
    if (f == F_OIL) e.addOil(litres - e.getOil()); else if (f == F_WATER) e.addCoolant(litres - e.getCoolant()); else e.addTransFluid(litres - e.getTransFluid());
}

// ---------------------------------------------------------------- engines off the truck

/// What is on an engine goes where the engine goes: head, intake, manifold
void moveOver(Rig@ from, Rig@ to, int s)
{
    for (uint i = 0; i < NS; i++) if ((int(i) == s || SL_RIDEI[i] == s) && from.has(i)) { to.set(i, from.kind[i], from.cond[i]); to.c1[i] = from.c1[i]; to.c2[i] = from.c2[i]; to.dirt[i] = from.dirt[i]; from.kind[i] = ""; }
    if (s == S_ENGINE) { to.eKm = from.eKm; from.eKm = 0.0; }          // its miles go with it
}
/// The part that belongs in a place, given what is there already
string stockKind(Rig@ r, int s)
{
    if (onMotor(s)) return motorPart(r.has(S_ENGINE) ? r.kind[S_ENGINE] : isKumo(r) ? "engine_224p" : "engine_i4", s);
    if (behindSeat(s)) { array<string> a = roomFor(r.kind[S_CAB], s); for (uint i = 0; i < a.length(); i++) if (a[i] != "-") return a[i]; }
    if (isKumo(r) || KD_NEEDS[SL_FIRST[s]] != "") return firstFor(r, s);
    return KD_ID[SL_FIRST[s]];
}
/// Which places this vehicle has: the same until it gets another cab or bed, and asked for all of them several times a second
string placesFor = "?"; array<bool> places_;
bool placeHere(Rig@ r, int s) { string k = r.kind[S_CAB] + "|" + r.kind[S_BED] + "|" + r.kind[S_ENGINE] + (isKumo(r) ? "k" : ""); if (k != placesFor) { placesFor = k; places_.resize(NS); for (uint i = 0; i < NS; i++) places_[i] = slotUsed(i, r); } return places_[s]; }
Rig@ bareEngine(string k, float cond) { Rig e; e.loose = true; if (kumoPart(k)) e.frame = KUMO; e.set(S_ENGINE, k, cond); return @e; }
/// A complete one: the block and everything that rides on it
Rig@ wholeEngine(string k, float cond)
{
    Rig@ e = bareEngine(k, cond); for (uint s = 0; s < NS; s++) if (SL_RIDEI[s] == S_ENGINE) e.set(s, stockKind(e, s), cond); return @e;
}
bool isEngine(string k) { int i = kindOf(k); return i >= 0 && KD_FIT[i].find(S_ENGINE) >= 0; }
const vector3 STAND_AT(0.70f, 0.86f, 0.40f), BELL(0.36f, 0.60f, 0.f);         // where the back of an engine sits: on the stand, and on the truck
/// Show on a loose engine, or on a stand, what is bolted to it
void dressItem(ItemClass@ a)
{
    Item@ it = info(a); a.detachAll(); if (it.kind == CRADLE) { if (@it.eng != null) dressCradle(a, it.eng); return; } if (@it.eng == null || !it.eng.has(S_ENGINE)) return;
    bool stand = it.kind == "engine_stand"; vector3 zero = stand ? BELL - STAND_AT : KE_LO[kindOf(it.eng.kind[S_ENGINE])];
    for (uint s = 0; s < NS; s++) if (it.eng.has(s) && int(s) != S_CAMS && int(s) != S_AIRF && (stand || int(s) != S_ENGINE)) a.attach("rigit_item_" + it.eng.kind[s] + ".mesh", KE_LO[kindOf(it.eng.kind[s])] - zero);
}
/// For the save: slot=kind:condition:dirt, one after the other
string packEngine(Rig@ e)
{
    string o = ""; if (@e != null) for (uint s = 0; s < NS; s++) if (e.has(s)) o += (o == "" ? "" : ";") + SL_ID[s] + "=" + e.kind[s] + ":" + num(e.cond[s]) + ":" + num(e.dirt[s]); return o == "" ? "none" : o + ";km=" + num(float(e.eKm));
}
Rig@ unpackEngine(string p)
{
    Rig e; array<string>@ a = p.split(";");
    for (uint i = 0; i < a.length(); i++) { array<string>@ f = a[i].split("="); if (f.length() < 2) continue; if (f[0] == "km") { e.eKm = parseFloat(f[1]); continue; } array<string>@ g = f[1].split(":"); int s = slotOf(f[0]); g[0] = newName(g[0]); if (s < 0 || g.length() < 3 || !fitsSlot(g[0], s)) continue; e.set(s, g[0], parseFloat(g[1])); e.dirt[s] = parseFloat(g[2]); }
    e.loose = true; if (e.has(S_SUBF)) e.frame = KUMO; else if (!e.has(S_ENGINE)) return null; else if (kumoPart(e.kind[S_ENGINE])) e.frame = KUMO; if (p.findFirst("cams=") < 0) fillSmall(e); if (p.findFirst("serp_belt=") < 0) fillBelt(e); return @e;
}
/// What an engine and everything on it is worth
float engineCost(Rig@ e) { float v = 0.f; for (uint s = 0; s < NS; s++) if (e.has(s)) v += kindCost(e.kind[s]) * e.cond[s]; return v; }

/// How far what is bolted to an engine sticks out above the block
float topOver(Rig@ e)
{
    if (@e == null || !e.has(S_ENGINE)) return 0.f; int b = kindOf(e.kind[S_ENGINE]); float top = KE_LO[b].y + KE_SIZE[b].y, best = top;
    for (uint s = 0; s < NS; s++) if (e.has(s)) { int k = kindOf(e.kind[s]); float y = KE_LO[k].y + KE_SIZE[k].y; if (y > best) best = y; } return best - top;
}

// ---- the stand ----
/// An engine on the hoist beside an empty stand: how high its middle has to be, 0 if there is no stand here
float overStand(ItemClass@ a)
{
    string k = info(a).kind; if (!isEngine(k)) return 0.f; int i = kindOf(k);
    for (uint n = 0; n < things.length(); n++) if (isStand(things[n]) && !isCradle(things[n]) && @info(things[n]).eng == null && flat(things[n].getPosition(), a.getPosition()) < 1.7f) return STAND_AT.y + KE_LO[i].y + KE_SIZE[i].y * 0.5f - BELL.y;
    return 0.f;
}
bool isStand(ItemClass@ a) { return a.getKind() == "engine_stand" || a.getKind() == CRADLE; }
bool isRolled(string k) { return k == "engine_stand" || k == "floor_jack" || k == CRANE || k == MYHOIST || k == POSTLIFT || k == GENNY || k == PULLER || k == CRADLE; }      // too heavy to carry, but it has wheels
float standYaw = 0.f;
/// Pushed along in front of you, mast towards you
void rollStand(ItemClass@ a)
{
    if (a.getKind() == CRANE || a.getKind() == MYHOIST) { theCrane.push(a); return; }
    vector3 h = a.getHalfSize(), p = a.getPosition(), want = pos + fwd * 1.15f, g = toGarage(want), me_ = toGarage(pos);
    bool in_ = abs(me_.x) < 8.7f && abs(me_.z) < 6.0f, door = g.x > 7.4f && abs(g.z) < 2.3f;                                // not through the walls of the garage, but out of its door, and anywhere else
    if (inGarage(pos) && !door) { if (in_) want = garagePoint(clamp(g.x, -8.3f, 8.6f), clamp(g.z, -5.6f, 5.6f)); else if (abs(g.x) < 9.6f && abs(g.z) < 6.9f) want = p; }
    Place@ h_ = garageOver(pos); if (@h_ != null && h_.kind == HK_GARAGE) { vector3 l = h_.local(want); if (l.x < -0.6f || abs(l.z) > 1.3f) want = h_.p(clamp(l.x, -8.0f, -0.6f), clamp(l.z, -2.5f, 2.3f)); }
    vector3 d(want.x - p.x, 0, want.z - p.z); float len = d.length(), go = frameTime * 7.f; vector3 to = p + (len > go ? d * (go / len) : d); to.y = game.getSurfaceHeight(vector3(to.x, pos.y + 0.6f, to.z)) + h.y + 0.003f; if (abs(to.y - h.y - pos.y) > 0.7f) to = vector3(p.x, p.y, p.z);
    BeamClass@ t = workTruck();
    if (@t != null && !raised(t)) { vector3 l = toTruck(t, to), was = toTruck(t, p); if (underTruck(rigOf(t), l, 0.35f) && !underTruck(rigOf(t), was, 0.30f)) to = vector3(p.x, to.y, p.z); }      // not through the truck
    float yawWant = -rot * 57.29578f + 180.f, dy = yawWant - standYaw; while (dy > 180.f) dy -= 360.f; while (dy < -180.f) dy += 360.f; standYaw += clamp(dy, -frameTime * 110.f, frameTime * 110.f);
    if (len > 0.03f) playLoop("ratchet", to, 0.10f); a.carryTo(to, yawQ(standYaw));
}
bool underTruck(Rig@ r, vector3 l, float more) { return l.x > -1.f - more && l.x < r.tail() + more && abs(l.z) < 0.95f + more; }

// ---------------------------------------------------------------- what has to be done first

/// One line of the checklist. `s` is the slot or fluid it is about, so its marker can light up
class Need { string what; bool done; int s = -1; Need() {} Need(string w, bool d, int slot = -1) { what = w; done = d; s = slot; } }

// things about the truck that hold for every part, looked up once per scan
Rig@ stRig = null; string stUnder = ""; bool stUp = false, stRuns = false, stGarage = false, stHooked = false, stFull = false; array<bool> stAir(4); array<vector3> stCorner(4); float stLow = 0.f;
void lookAtTruck(Rig@ r, BeamClass@ t)
{
    @stRig = r; EngineClass@ e = t.getEngine(); stRuns = @e != null && e.isRunning() && r.has(S_ENGINE); stLow = above(nodeAt(t, "fr_A4Rd")); stUp = stLow > 0.85f; stUnder = stUp ? "" : underProblem(r, t); stGarage = hoistAbove(t.getVehiclePosition()) || craneBy(t); stHooked = @coupled(t) != null || @pulledBy(t) != null; stFull = loadCount(t) > 0;
    for (int i = 0; i < 4; i++) { stAir[i] = cornerInAir(r, t, i); stCorner[i] = toTruck(t, cornerPos(r, t, i)); }
}
/// True if the part in slot s can come off (k == ""), or part k can go on there, right now. With a list it also writes down
/// everything that matters, done or not. t is null for an engine on a stand. Call lookAtTruck() first.
bool allClear(Rig@ r, BeamClass@ t, int s, string k, array<Need@>@ list = null)
{
    bool off = k == "", ok = true; string heavy = off ? r.kind[s] : k;
    if (@t != null)
    {
        if (stHooked) { ok = false; if (@list == null) return false; list.insertLast(Need("Unhook it", false)); }
        if (stRuns) { ok = false; if (@list == null) return false; list.insertLast(Need("Turn the engine off", false)); }
        if (heavyKind(heavy) && !stGarage) { ok = false; if (@list == null) return false; list.insertLast(Need(yardRig(r) ? "Roll the yard's hoist up to it" : "Bring it to a garage of yours, or roll a hoist up to it", false)); }
        if (slReach(r, s) != 0 && s != S_SUBF) { bool up = slReach(r, s) == 1 ? stUnder == "" : stAir[cornerOf(s)]; if (!up) { ok = false; if (@list == null) return false; } if (@list != null) list.insertLast(Need(up || slReach(r, s) != 1 ? "Truck raised" : stUnder, up)); if (creep && kindOf(heavy) >= 0 && KD_KG[kindOf(heavy)] > 100) { ok = false; if (@list == null) return false; list.insertLast(Need("On the lift: too heavy lying down", false)); } }
    }
    if (!off) for (uint i = 0; i < slOn(r, s).length(); i++) { int n = slOn(r, s)[i]; bool there = r.has(n); if (!there) { ok = false; if (@list == null) return false; list.insertLast(Need(slTitle(r, n) + " on", false, n)); } }
    for (uint i = 0; i < slOff(r, s).length(); i++)
    {
        int n = slOff(r, s)[i]; bool done;
        if (n >= 1000)
        {
            if (@t == null) continue; if (n != F_HOOD && !off) continue;                              // what goes in is dry
            if (n == F_WATER && !r.has(S_ENGINE)) continue; done = n == F_HOOD ? bayOpen(r, t) : drained(r, n);
            if (@list != null) list.insertLast(Need(F_DONE[n - 1000], done, n == F_HOOD ? S_HOOD : n));
        }
        else
        {
            if (@t == null && SL_RIDEI[n] != S_ENGINE && !(r.has(S_SUBF) && dropSlot(n))) continue; done = !r.has(n) || wentAlong(r, n);
            if (@list != null && (!done || (placeHere(r, n) && !slOpt(r, n)))) list.insertLast(Need(slTitle(r, n) + " off", done, n));
        }
        if (!done) { ok = false; if (@list == null) return false; }
    }
    if (s == S_SUBF && off && @t != null && !dropNeeds(r, t, list)) { ok = false; if (@list == null) return false; }
    string q = !off && !suitsMotor(r.kind[S_ENGINE], k) ? "it doesn't fit the " + lower(kindTitle(r.kind[S_ENGINE])) : ""; if (q == "" && @t != null) q = off ? offProblem(r, t, s) : onProblem(r, t, s, k);
    if (q != "") { ok = false; if (@list != null) { int f = int(q.length()) - 6; if (f > 0 && q.substr(f) == " first") q = q.substr(0, f); list.insertLast(Need(upper1(q), false)); } }
    return ok;
}

// ---------------------------------------------------------------- markers: where, and which one you mean

/// A thing with parts on it: the truck, or an engine stand. Its axes turn the truck file's coordinates into the world's
class Host
{
    Rig@ r; BeamClass@ t; ItemClass@ on; vector3 o, x, y, z;
    void place()
    {
        if (@t != null) { frameOf(t, o, x, y, z); return; }
        quaternion q = on.getRotation(); x = q * vector3(1, 0, 0); y = q * vector3(0, 1, 0); z = q * vector3(0, 0, 1); vector3 c = (isCradle(on) ? vector3(0, 0, 0) - CRADLE_ZERO : STAND_AT - BELL) - on.getHalfSize(); o = on.getPosition() + x * c.x + y * c.y + z * c.z;
    }
    vector3 world(vector3 l) { return o + x * l.x + y * l.y + z * l.z; }
    vector3 local(vector3 p) { vector3 d = p - o; return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
    vector3 turn(vector3 d) { return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
}
class Spot
{
    Host@ h; int s; bool have = false, ready = false, reach = false, shown = false; float cond = 1.f, d = 0.f;
    vector3 lo, hi, lp, at; vector2 px; float off = 9999.f, score = 9999.f; bool hit = false, seen = false; int under = -1, more = 0;
    ItemClass@ fit;                       // what would go in here: in your hands, on the hoist or lying close by
    string id() { return (@h.t == null ? "s" + h.on.getId() : "t") + ":" + s; }
}
array<Spot@> spots; Spot@ aim = null; string aimId = "", askId = ""; float scanAt = -9.f; array<Host@> hosts; array<Need@> aimNeeds; vector3 pickPos; bool qWas = false; int favSlot = -1;      // favSlot: what the tutorial is asking for right now
void forgetSpots() { spots.resize(0); hosts.resize(0); aimNeeds.resize(0); @aim = null; aimId = askId = ""; scanAt = -9.f; }
bool cardOwns() { return askId != "" && offId == askId; }          // what E does is on the card, no need to say it twice

/// The space a part takes up, in truck coordinates
void boxOf(Rig@ r, int s, string k, vector3 &out lo, vector3 &out hi)
{
    if (!r.loose && slReach(r, s) == 2)
    {
        int c = cornerOf(s); vector3 m = stCorner[c], w = S_WHEEL.find(s) >= 0 ? vector3(wheelR(k), wheelR(k), 0.13f) : S_PADS.find(s) >= 0 ? vector3(0.09f, 0.11f, 0.06f) : vector3(0.17f, 0.17f, 0.08f);
        if (S_WHEEL.find(s) < 0) m.z -= (c % 2 == 0 ? -1.f : 1.f) * (S_PADS.find(s) >= 0 ? 0.02f : 0.10f); lo = m - w; hi = m + w; return;
    }
    int i = kindOf(k); if (r.loose && r.has(S_SUBF)) { kumoBox(r, s, lo, hi); return; } if (r.loose) { lo = KE_LO[i]; hi = lo + KE_SIZE[i]; return; } lo = KD_LO[i]; hi = lo + KD_SIZE[i]; bool ku = isKumo(r); if (ku) kumoBox(r, s, lo, hi);
    if (!ku && behindSeat(s)) { vector3 d = placeOf(r.kind[S_CAB], s); lo += d; hi += d; }                // the same seat stands somewhere else in each body
    string side = SL_ID[s].substr(SL_ID[s].length() - 2); if (!ku && KD_FIT[i].length() > 1 && (side == "_R" || side == "FR" || side == "RR")) { float a = -hi.z; hi.z = -lo.z; lo.z = a; }
    if (slTail(r, s)) { lo.x += r.tail(); hi.x += r.tail(); }
    if (!ku && (SL_ID[s] == "driveshaft" || SL_ID[s] == "exhaust")) hi.x += 0.48f * (r.frame - 1);
    float down = r.lift() * SL_DROP[s]; lo.y -= down; hi.y -= down;
    int p = panelAt(r, s); if ((p == PN_HOOD || p == PN_GATE || p == PN_HATCH) && r.gap[p] > 0.1f)      // standing open: the space it takes is up there, not where it shuts
    {
        vector3 a, b; float turn; hingeOf(r, p, r.gap[p], a, b, turn); vector3 l = lo, h = hi; array<vector3> c = {turnZ(l, a, turn), turnZ(vector3(l.x, h.y, l.z), a, turn), turnZ(vector3(h.x, l.y, l.z), a, turn), turnZ(vector3(h.x, h.y, l.z), a, turn)}; lo = hi = c[0];
        for (uint i = 1; i < 4; i++) { if (c[i].x < lo.x) lo.x = c[i].x; if (c[i].x > hi.x) hi.x = c[i].x; if (c[i].y < lo.y) lo.y = c[i].y; if (c[i].y > hi.y) hi.y = c[i].y; } lo.z = l.z; hi.z = h.z;
    }
}
float slide(float want, float lo, float hi, float keep) { float m = (lo + hi) * 0.5f, w = (hi - lo) * 0.5f * keep; return clamp(want, m - w, m + w); }
float beyond(float v, float lo, float hi) { return v < lo ? lo - v : v > hi ? v - hi : 0.f; }
bool rides(int s) { return SL_RIDEI[s] == S_ENGINE && S_ENGINE >= 0; }

const float SEE = 3.3f, ARM = 1.15f, LOOSE_REACH = 3.2f;
/// Which places are worth a marker. A few times a second, or right after something changed
void scanSpots(BeamClass@ t)
{
    spots.resize(0); hosts.resize(0); string k = carriedKind(); ItemClass@ held = carried(); bool pan = k == "drain_pan", wrench = (tool == T_WRENCH && held is null) || pan, part = kindOf(k) >= 0 && !tutScrap(held);
    if (!wrench && !part) return;
    if (@t != null && hasFrame(t)) { Host h; @h.r = rigOf(t); @h.t = t; h.place(); vector3 l = h.local(pos); if (l.x > -4.5f && l.x < h.r.tail() + 3.5f && abs(l.z) < 4.5f) { lookAtTruck(h.r, t); hosts.insertLast(h); truckSpots(h, k, held, wrench); } }
    for (uint i = 0; i < things.length(); i++) if (isStand(things[i]) && things[i].getId() != carryId && flat(things[i].getPosition(), pos) < SEE + 1.f)
    {
        Host h; @h.on = things[i]; @h.r = info(things[i]).eng; h.place(); hosts.insertLast(h); if (@h.r == null) { if (part && isEngine(k) && !isCradle(things[i])) addSpot(h, S_ENGINE, k, held); continue; }
        for (uint s = 0; s < NS; s++) if (wrench ? (int(s) == S_ENGINE || rides(s) || h.r.has(S_SUBF) && dropSlot(s) && h.r.has(s)) : (rides(s) || h.r.has(S_SUBF) && dropSlot(s)) && !h.r.has(s) && fitsSlot(k, s) && ofMake(h.r, kindOf(k))) addSpot(h, s, k, held);
    }
}
void addSpot(Host@ h, int s, string k, ItemClass@ held)
{
    Spot p; @p.h = h; p.s = s; Rig@ r = h.r; p.have = @r != null && r.has(s); string kind = p.have ? r.kind[s] : k != "" ? k : stockKind(r, s);
    if (!p.have) { if (@held != null) @p.fit = held; else @p.fit = lyingFor(h, s); if (@p.fit != null) kind = info(p.fit).kind; }
    if (@r == null) { Rig e; e.loose = true; @r = e; }
    p.cond = p.have ? r.cond[s] : 1.f; boxOf(r, s, kind, p.lo, p.hi); p.ready = p.have ? allClear(r, h.t, s, "") : @p.fit != null && allClear(r, h.t, s, kind); spots.insertLast(p);
}
/// A part that fits this place and lies close enough to just reach for: the best one
ItemClass@ lyingFor(Host@ h, int s)
{
    ItemClass@ b = null; float bs = -9.f;
    for (uint i = 0; i < things.length(); i++)
    {
        string k = things[i].getKind(); if (kindOf(k) < 0 || tutScrap(things[i]) || isTied(things[i]) || !fitsSlot(k, s) || flat(things[i].getPosition(), pos) > LOOSE_REACH || cargoIds.find(things[i].getId()) >= 0) continue;
        if (@h.t != null && inBed(h.t, things[i].getPosition()) && SL_ID[s] == "bed") continue; if (@h.r != null && (!ofMake(h.r, kindOf(k)) || !suitsMotor(h.r.kind[S_ENGINE], k))) continue;
        float v = info(things[i]).cond - flat(things[i].getPosition(), pos) * 0.05f - (@h.r != null && !suits(h.r, k) ? 2.f : 0.f); if (v > bs) { bs = v; @b = things[i]; }
    }
    return b;
}
void truckSpots(Host@ h, string k, ItemClass@ held, bool wrench)
{
    Rig@ r = h.r; vector3 me_ = h.local(pos), eye = h.local(game.getCameraPosition()); bool up = stUp || (stLow > 0.38f && (creep || standsUnder(r) >= 2)), below = up && underTruck(r, me_, creep ? 1.3f : 0.6f), open = bayOpen(r, h.t);
    for (uint s = 0; s < NS; s++)
    {
        bool have = r.has(s); if (wrench ? !have && !placeHere(r, s) : have || !fitsSlot(k, s) || !ofMake(r, kindOf(k))) continue;
        if (wrench && !have) { bool can = true; for (uint i = 0; i < slOn(r, s).length(); i++) if (!r.has(slOn(r, s)[i])) can = false; if (!can || (slOpt(r, s) && @lyingFor(h, s) == null)) continue; }      // nothing to bolt it to yet, or an extra nobody misses
        if (wrench && (hiddenBehind(r, s) || (int(s) == S_CAB && isKumo(r)))) continue;                                                                // and a Kumo's body stays where it is
        if (wrench && below && slReach(r, s) == 0 && !bayPart(r, s) && SL_ID[s].findFirst("bumper") != 0) continue;                                          // body panels, from underneath
        if (wrench && bayPart(r, s) && !open && (have ? eye.y > 0.85f || !up : true)) continue;                                                           // under a closed hood
        if (wrench && !up && slReach(r, s) == 1 && int(s) != S_SUBF && coveredBy(r, s)) continue;                                                                        // under the truck, and the truck is on the floor
        addSpot(h, s, k, held); Spot@ p = spots[spots.length() - 1];
        float mz = (p.lo.z + p.hi.z) * 0.5f; if (!below && abs(mz) > 0.40f && mz * me_.z < 0.f && abs(me_.z) > 0.9f && (r.has(S_CAB) || r.has(S_BED))) spots.removeLast();      // round the other side
    }
    if (!wrench) return;
    if (r.has(S_ENGINE)) { if (up) drainSpot(h, F_OIL); if (up || open) drainSpot(h, F_WATER); }
    if (r.has(S_TRANS) && (up || !coveredBy(r, S_TRANS))) drainSpot(h, F_TRANS);
}
bool hiddenBehind(Rig@ r, int s)
{
    if (slReach(r, s) != 2 && SL_ID[s].findFirst("hub_") != 0 && SL_ID[s].findFirst("coil_") != 0) return false;
    for (uint i = 0; i < slOff(r, s).length(); i++) { int n = slOff(r, s)[i]; if (n < 1000 && r.has(n) && (S_WHEEL.find(n) >= 0 || S_PADS.find(n) >= 0)) return true; }
    if (S_PADS.find(s) >= 0 && r.has(S_WHEEL[S_PADS.find(s)])) return true; return false;
}
bool coveredBy(Rig@ r, int s) { float x = r.slotPos(s).x; return x < 0.6f ? r.has(S_HOOD) || r.has(S_ENGINE) : isKumo(r) ? true : x < 2.2f ? r.has(S_CAB) : r.has(S_BED) || closedBody(r.kind[S_CAB]); }
/// Drain plugs: on the oil pan, the radiator's bottom tank and the transmission pan
void drainSpot(Host@ h, int f)
{
    Spot p; @p.h = h; p.s = f; Rig@ r = h.r; p.have = !drained(r, f); vector3 c = plugOf(r, f); vector3 w(0.05f, 0.05f, 0.05f); p.lo = c - w; p.hi = c + w; p.cond = clamp(fluidIn(r, f) / fluidCap(r, f), 0.f, 1.f); p.ready = p.have && drainProblem(h, f) == ""; spots.insertLast(p);
}
string drainProblem(Host@ h, int f)
{
    if (stRuns) return "Turn the engine off"; if (f != F_WATER && stUnder != "") return stUnder;
    if (f == F_WATER) { EngineClass@ e = h.t.getEngine(); if (@e != null && e.hasPowertrain() && e.getCoolantTemp() > 101.f) return "Let it cool first, " + temp(e.getCoolantTemp()); } return "";
}

/// Every frame: where the markers are on the screen, and which one the crosshair means
void aimSpots(BeamClass@ t)
{
    bool panIn = carriedKind() == "drain_pan", working = tool == T_WRENCH || kindOf(carriedKind()) >= 0 || panIn; if (!working || menuId != "" || screen != SCR_NONE) { if (spots.length() > 0 || @aim != null) forgetSpots(); return; }
    bool busy = holdTime > 0.f && holdId == askId && @aim != null; askId = ""; if (now - scanAt > 0.14f && !busy) { scanAt = now; scanSpots(t); }
    @aim = null; if (spots.length() == 0) { aimId = ""; return; }
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector3 cam = game.getCameraPosition(), dir_ = game.getCameraDirection(), hand = pos + fwd * 0.45f + vector3(0, 1.05f, 0); vector2 mid = DS * 0.5f; string k = carriedKind(); bool lift_ = k != "" && heavyKind(k);
    for (uint i = 0; i < hosts.length(); i++) hosts[i].place();
    vector3 eyes = pos + fwd * 0.5f + vector3(-fwd.z, 0, fwd.x) * 0.55f + vector3(0, 1.2f, 0);                       // past the right shoulder: that is where you look
    float first = 99.f;
    for (uint i = 0; i < spots.length(); i++)
    {
        Spot@ p = spots[i]; Host@ h = p.h; vector3 me_ = h.local(eyes), ha = h.local(hand); p.under = -1; p.more = 0; p.hit = false; p.off = p.score = 9999.f; if (panIn && (p.s < 1000 || !p.have)) { p.seen = false; continue; }
        // wide parts keep their marker on your side
        vector3 c = (p.lo + p.hi) * 0.5f, z = p.hi - p.lo; if (z.x > 1.f) c.x = slide(me_.x, p.lo.x, p.hi.x, 0.6f); if (z.z > 0.42f && abs(c.z) < 0.15f) c.z = slide(me_.z * 3.f, p.lo.z, p.hi.z, p.s == S_ENGINE ? 0.1f : 0.62f); p.lp = c; p.at = h.world(c);
        vector3 q(beyond(ha.x, p.lo.x, p.hi.x), beyond(ha.y, p.lo.y, p.hi.y) * 0.35f, beyond(ha.z, p.lo.z, p.hi.z)); p.d = q.length();
        if (lift_ && @p.fit != null) { float hd = flat(p.fit.getPosition(), p.at) - 0.6f; if (hd < p.d) p.d = hd < 0.f ? 0.f : hd; }
        p.reach = p.d < ARM; p.seen = p.d < SEE - 0.6f && (p.at - cam).dotProduct(dir_) > 0.15f && game.getScreenPosFromWorldPos(p.at, p.px) && p.px.x > -60 * U && p.px.x < DS.x + 60 * U && p.px.y > -60 * U && p.px.y < DS.y + 60 * U; if (!p.seen) continue;
        p.off = (p.px - mid).length() / U;
        vector3 o = h.local(cam), d = h.turn(dir_); float a = 0.f, b = 9.f; for (int n = 0; n < 3; n++) { float on_ = n == 0 ? o.x : n == 1 ? o.y : o.z, dn = n == 0 ? d.x : n == 1 ? d.y : d.z, l_ = (n == 0 ? p.lo.x : n == 1 ? p.lo.y : p.lo.z) - 0.03f, h_ = (n == 0 ? p.hi.x : n == 1 ? p.hi.y : p.hi.z) + 0.03f; if (abs(dn) < 0.0001f) { if (on_ < l_ || on_ > h_) b = -1.f; continue; } float u = (l_ - on_) / dn, v = (h_ - on_) / dn; if (u > v) { float w = u; u = v; v = w; } if (u > a) a = u; if (v < b) b = v; }
        if (b > a && (p.have || (@p.fit != null && p.fit.getId() == carryId))) { p.hit = true;      // an empty place has nothing to look at but its marker
            p.score = a; if (a < first) first = a; }
    }
    // the marker you point at, or else the part you point at. Nothing else says anything (the tour helps out with its own part)
    for (uint i = 0; i < spots.length(); i++)
    {
        Spot@ p = spots[i]; if (!p.seen) continue; bool shown_ = p.s == favSlot && @p.h.t != null && p.reach; float sc = p.off < 34.f ? p.off + (first < 90.f ? clamp(((p.at - cam).length() - first) * 40.f, 0.f, 45.f) : 0.f) : shown_ ? 230.f + p.off * 0.6f : 9999.f;
        if (p.hit) { vector3 z = p.hi - p.lo; float v = 36.f + 60.f * pow(z.x * z.y * z.z, 0.3333f) + 120.f * (p.score - first); if (v < sc) sc = v; }
        if (sc > 9000.f || (p.d > ARM + 0.8f && p.s != favSlot)) { p.score = 9999.f; continue; }      // nothing about what is on the far side of the truck
        if (!p.reach) sc += 45.f; if (!p.ready) sc += 12.f; if (p.s == favSlot && @p.h.t != null) sc -= 90.f; if (p.id() == aimId) sc -= busy ? 9999.f : 8.f; p.score = sc;
    }
    Spot@ best = null; for (uint i = 0; i < spots.length(); i++) if (spots[i].score < 700.f && (@best == null || spots[i].score < best.score)) @best = spots[i];
    // (test bots put their own choice here)
    // Q goes round the ones in the same direction
    bool q = inputs.isKeyDown(KC_Q), edge = q && !qWas; qWas = q; Spot@ was = null; for (uint i = 0; i < spots.length(); i++) if (spots[i].id() == aimId) @was = spots[i];
    if (askQ && @was != null && was.seen && (was.off < 150.f || was.hit)) @best = was; else askQ = false;
    if (edge && !busy && @best != null)
    {
        Spot@ next = null, lowest = null; for (uint i = 0; i < spots.length(); i++) { Spot@ p = spots[i]; if (p is best || !p.seen || !(p.hit || p.off < 130.f)) continue; if (@lowest == null || p.score < lowest.score) @lowest = p; if (p.score > best.score + (p.id() < best.id() ? 0.001f : 0.f) && (@next == null || p.score < next.score)) @next = p; }
        if (@next == null) @next = lowest; if (@next != null) { @best = next; askQ = true; }
    }
    // markers on top of each other: the one you mean stays, then the ones that can be worked on
    array<Spot@> kept; if (@best != null) kept.insertLast(best);
    for (int pass = 0; pass < 2; pass++) for (uint i = 0; i < spots.length(); i++)
    {
        Spot@ p = spots[i]; if (!p.seen || p is best || p.ready != (pass == 0)) continue; bool room = true;
        for (uint j = 0; j < kept.length() && room; j++) if ((kept[j].px - p.px).length() < 25.f * U) { room = false; kept[j].more++; } if (room) kept.insertLast(p); else p.under = 1;
    }
    if (@best == null) { aimId = ""; aimNeeds.resize(0); return; }
    @aim = best; string nid = best.id(); if (nid != aimId || now - needsAt > 0.2f) { aimId = nid; needsAt = now; listNeeds(best); } pickPos = best.at; askFor(best);
}
bool askQ = false; float needsAt = -9.f;
void listNeeds(Spot@ p)
{
    aimNeeds.resize(0); if (p.s >= 1000) { string q = drainProblem(p.h, p.s); if (p.have && q != "") aimNeeds.insertLast(Need(q, false)); return; }
    if (@p.h.r == null) return; string k = p.have ? "" : @p.fit != null ? info(p.fit).kind : stockKind(p.h.r, p.s); if (@p.h.t != null) lookAtTruck(p.h.r, p.h.t);
    allClear(p.h.r, p.h.t, p.s, k, aimNeeds); if (!p.have && @p.fit == null) for (int i = int(aimNeeds.length()) - 1; i >= 0; i--) if (aimNeeds[i].done) aimNeeds.removeAt(i);
}
string cardVerb = "";
/// What E does with the marker you are on
void askFor(Spot@ p)
{
    askId = ""; cardVerb = ""; if (!p.ready) return; float kg = 0.f; string who = @p.h.t == null ? "s" + p.h.on.getId() : "t";
    if (carriedKind() == "drain_pan") { cardVerb = "slide the pan under it"; askId = "pan:" + p.s; }
    else if (p.s >= 1000) { cardVerb = "drain the " + (p.s == F_OIL ? "oil" : p.s == F_WATER ? "coolant" : "fluid"); askId = "drain:" + p.s; kg = 45.f; }
    else if (p.have) { string k = p.h.r.kind[p.s]; kg = KD_KG[kindOf(k)]; cardVerb = heavyKind(k) ? "lift it out with the hoist" : "remove"; askId = "off:" + p.s + ":" + who; }
    else if (@p.fit != null)
    {
        string k = info(p.fit).kind; kg = KD_KG[kindOf(k)]; bool here = p.fit.getId() == carryId;
        if (!here && heavyKind(k)) { cardVerb = "hoist up the " + itemTitle(k); askId = "pick:" + p.fit.getId(); kg = 0.f; }
        else { cardVerb = (@p.h.r == null ? "bolt the " : "fit the ") + itemTitle(k) + (@p.h.r == null ? " to it" : ""); askId = "fit:" + p.s + ":" + who + ":" + p.fit.getId(); }
    }
    if (askId == "") return; bool sure = p.off < 58.f || p.hit; if (!p.reach) { askId = ""; return; }
    offer(askId, upper1(cardVerb), sure ? 0.15f : 0.85f, kg <= 0.f ? 0.4f : (1.6f + (kg > 60 ? 2.f : kg / 30.f)) * quick());
}

// ---------------------------------------------------------------- doing it

bool wrenchAction(BeamClass@ t, string id)
{
    array<string>@ f = id.split(":"); if (f.length() < 2) return false; int s = parseInt(f[1]);
    if (f[0] == "drain" && @t != null)
    {
        blockStart(rigOf(t), t); startDrain(t, s); scanAt = -9.f; return true;
    }
    if ((f[0] != "off" && f[0] != "fit") || f.length() < 3) return false;
    ItemClass@ stand = null; if (f[2] != "t") @stand = itemById(parseInt(f[2].substr(1))); Rig@ r = null; BeamClass@ on = null; if (@stand != null) @r = info(stand).eng; else if (f[2] == "t" && @t != null) { @r = rigOf(t); @on = t; } else return true;
    scanAt = -9.f; askQ = false; if (f[0] == "off") takeOff(r, on, stand, s); else if (f.length() > 3) { ItemClass@ a = itemById(parseInt(f[3])); if (@a != null) putOn(r, on, stand, s, a); }
    saveSoon(); return true;
}
void takeOff(Rig@ r, BeamClass@ t, ItemClass@ stand, int s)
{
    if (s == S_SUBF && @t != null) { dropIt(r, t); return; }
    if (r.kind[s] == "k_roofbox" && r.boxed.length() > 0) { bad("There are things in the box. Empty it first"); return; } if (@t != null && S_WHEEL.find(s) >= 0) popCap(r, t, s);      // rigit_hubcap.as
    string k = r.kind[s], name = partName(r, s); bool heavy = heavyKind(k); vector3 at = heavy && @aim != null ? aim.h.world((aim.lo + aim.hi) * 0.5f) : pickPos;
    ItemClass@ a = spawnItem(k, heavy ? at : pos + fwd * 0.72f + vector3(0, 1.12f, 0), @t != null ? truckYaw(t) - (isKumo(r) && (s == S_ENGINE || rides(s)) ? 90.f : 0.f) : 0.f, r.cond[s]); if (@a == null) return;
    Item@ it = info(a); paintItem(a, r.c1[s], r.c2[s], r.dirt[s]); lvDressItem(a, r.deco[s]); r.deco[s] = ""; if (s == S_TANK && @t != null) { it.fuel = fuelIn(t); setFuel(t, 0.f); } if (S_WHEEL.find(s) >= 0) it.fuel = r.psi[S_WHEEL.find(s)];
    if (s == S_ENGINE) { Rig e; e.loose = true; e.frame = isKumo(r) ? KUMO : 1; moveOver(r, e, s); @it.eng = e; dressItem(a); if (@t != null) { r.oil = r.water = 0.f; r.oilLife = 1.f; } } else r.kind[s] = "";
    if (s == S_TRANS && @t != null) { r.fluid = 0.f; it.fuel = r.clutch; }                      // the clutch goes along with it
    if (@t != null) refit(r); else { if (s == S_ENGINE && !isCradle(stand)) @info(stand).eng = null; dressItem(stand); }
    yardOff(r, a); game.log("[RigIt] off: " + k); play("part_off", at); if (heavy) play("drop_metal", at, 0.5f); carryId = a.getId();
    if (heavy) { hoistAt = at; if (!hoistAbove(pos, true) && !hoistAbove(at, true)) theCrane.hook(a); if (@stand != null) { vector3 x = stand.getRotation() * vector3(1, 0, 0); hoistYaw = atan2(-x.z, x.x) * 57.29578f; } else hoistYaw = truckYaw(t) - (isKumo(r) && s == S_ENGINE ? 90.f : 0.f); say("The " + name + " is on the hoist. Walk it where you want it"); } else if (!yardRig(r)) say(upper1(name) + " off");
}
void putOn(Rig@ r, BeamClass@ t, ItemClass@ stand, int s, ItemClass@ a)
{
    Item@ it = info(a); string k = it.kind; float fuel = it.fuel; bool mount = @stand != null && s == S_ENGINE && !isCradle(stand);
    Rig@ e = it.eng; if (s == S_ENGINE && @e == null) @e = bareEngine(k, it.cond);
    if (mount) { @info(stand).eng = e; @r = e; }
    else if (s == S_ENGINE) { moveOver(e, r, s); r.oil = r.water = 0.f; r.oilLife = 1.f; }
    else { r.set(s, k, it.cond); r.c1[s] = it.c1; r.c2[s] = it.c2; r.dirt[s] = it.dirt; r.deco[s] = it.deco; if (s == S_TRANS) { r.fluid = 0.f; r.clutch = fuel > 0.f ? fuel : 1.f; } if (S_WHEEL.find(s) >= 0) r.psi[S_WHEEL.find(s)] = fuel; }
    yardBack(r, a); if (a.getId() == carryId) destroyCarried(); else dropItem(a.getId());
    if (@t != null) { BeamClass@ n = refit(r); if (s == S_TANK && @n != null) setFuel(n, fuel); } else dressItem(stand);
    play("part_on", pos + fwd * 0.8f); if (KD_KG[kindOf(k)] > 60) play("drop_heavy", pickPos, 0.6f); game.log("[RigIt] fit: " + k + " in " + SL_ID[s] + (@stand != null ? " on the stand" : ""));
    if (mount) good("Bolted to the stand. Push it where you like"); else if (@t != null && s == S_ENGINE) good("Engine in. It needs " + qt(fluidCap(r, F_OIL)) + " of oil and " + qt(fluidCap(r, F_WATER)) + " of coolant");
    else if (@t != null && s == S_TRANS) good("Transmission in. It needs " + qt(fluidCap(r, F_TRANS)) + " of fluid"); else { int c = S_WHEEL.find(s); string q = c >= 0 && @t != null ? wheelCatch(r, c, k) : ""; good(upper1(partName(r, s)) + " fitted" + (q == "" ? "" : ". " + q)); }
}

// ---------------------------------------------------------------- drawing

color condColor(float c, float a = 1.f) { color v = c < 0.25f ? rgb(0xff5a45) : c < 0.5f ? rgb(0xffc043) : rgb(0x7fdc86); v.a = a; return v; }
void drawSpots()
{
    if (@me != null || screen != SCR_NONE || menuId != "" || spots.length() == 0) return;
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 mid = DS * 0.5f; float k = DS.y < 900.f ? 1.2f : 1.f; bool open = true;
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); ImGui::Begin("rigit_spots", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    int named = 0;
    for (uint i = 0; i < spots.length(); i++)
    {
        Spot@ p = spots[i]; if (!p.seen || p.under >= 0 || p is aim) continue; bool wanted = false; for (uint n = 0; n < aimNeeds.length(); n++) if (!aimNeeds[n].done && aimNeeds[n].s == p.s && p.h is aim.h) wanted = true;
        float a = clamp(1.25f - p.d * 0.36f, 0.22f, 1.f) * clamp(1.35f - p.off / 700.f, 0.30f, 1.f); if (wanted) a = 1.f; if (!p.ready && !wanted) a *= 0.8f;
        drawSpot(p, p.px, (p.d > 1.8f ? 9.f : 11.f) * k * U, a, false); if (wanted) { float g = 17.f + 2.5f * sin(now * 5.f); dl.AddCircle(p.px, g * k * U, rgb(0xffd152, 0.95f), 28, 2.6f * U); }
        if (named < 6 && (wanted || (p.off < 190.f && p.d < 1.6f))) { named++; float b = wanted ? 1.f : clamp(1.5f - p.off / 140.f, 0.f, 1.f) * 0.85f; if (b > 0.03f) halo(F_BOLD, 16.f * k, p.px + vector2(0, 23.f * k * U), rgb(wanted ? 0xffd152 : 0xffffff, b), rgb(0x0d1114, 0.75f * b), spotName(p), 1.3f); }
    }
    if (@aim != null) { drawBox(aim); drawSpot(aim, aim.px, 14.f * k * U, 1.f, true); drawCard(aim); }
    dl.PopClipRect(); ImGui::End();
}
string spotName(Spot@ p) { return p.s >= 1000 ? F_TITLE[p.s - 1000] : @p.h.t == null && @p.h.r == null ? "Engine stand" : slTitle(p.h.r, p.s); }
/// On: a solid disc, the ring shows its condition. Missing: a dashed ring with a plus. Fluids: a drop
void drawSpot(Spot@ p, vector2 c, float r, float a, bool big)
{
    if (big) dl.AddCircle(c, r + 5.f * U, rgb(0xffd152, 0.95f), 32, 2.4f * U);
    if (p.s < 1000 && !p.have)
    {
        color g = @p.fit != null ? rgb(0xffd152, a) : rgb(0xffffff, 0.8f * a); dl.AddCircleFilled(c, r, rgb(0x0d1114, 0.35f * a), 24);
        for (int i = 0; i < 8; i++) { float b = i * 45.f; dl.AddLine(c + dir(b) * r, c + dir(b + 26.f) * r, g, 2.4f * U); } float w = r * 0.45f; dl.AddLine(c - vector2(w, 0), c + vector2(w, 0), g, 2.4f * U); dl.AddLine(c - vector2(0, w), c + vector2(0, w), g, 2.4f * U); return;
    }
    dl.AddCircleFilled(c, r + 1.5f * U, rgb(0x0d1114, 0.78f * a), 28); dl.AddCircle(c, r - 0.5f * U, rgb(0xffffff, 0.16f * a), 28, 3.f * U); float q = clamp(p.cond, 0.f, 1.f);
    if (q > 0.01f) { color v = p.s >= 1000 ? rgb(p.s == F_OIL ? 0xd9a02c : p.s == F_WATER ? 0x4fc3a1 : 0xe0625a, a) : condColor(q, a); if (q > 0.985f) dl.AddCircle(c, r - 0.5f * U, v, 28, 3.f * U); else arc(c, r - 0.5f * U, 0.f, 360.f * (q < 0.04f ? 0.04f : q), v, 3.f * U); }
    if (p.s >= 1000) { color w = rgb(0xffffff, (p.have ? 0.95f : 0.45f) * a); float h = r * 0.46f; dl.AddCircleFilled(c + vector2(0, h * 0.35f), h * 0.72f, w, 14); dl.AddTriangleFilled(c + vector2(0, -h * 1.15f), c + vector2(h * 0.62f, h * 0.05f), c + vector2(-h * 0.62f, h * 0.05f), w); return; }
    if (p.ready) dl.AddCircleFilled(c, r * 0.33f, rgb(0xffffff, 0.95f * a), 14); else dl.AddRectFilled(c - vector2(r * 0.36f, r * 0.11f), c + vector2(r * 0.36f, r * 0.11f), rgb(0xffffff, 0.6f * a), 1.f * U);
    if (p.more > 0 && !big) dl.AddCircleFilled(c + vector2(r * 0.95f, -r * 0.95f), 3.2f * U, rgb(0xffffff, 0.8f * a), 10);
}
/// Corner brackets round the part you mean
void drawBox(Spot@ p)
{
    if (p.s >= 1000) return; array<vector2> v(8); array<bool> ok(8); color c = rgb(0xffd152, 0.55f);
    for (int i = 0; i < 8; i++) { vector2 q; ok[i] = game.getScreenPosFromWorldPos(p.h.world(vector3((i & 1) == 0 ? p.lo.x : p.hi.x, (i & 2) == 0 ? p.lo.y : p.hi.y, (i & 4) == 0 ? p.lo.z : p.hi.z)), q); v[i] = q; }
    for (int i = 0; i < 8; i++) for (int b = 1; b < 8; b *= 2) { int j = i ^ b; if (!ok[i] || !ok[j]) continue; vector2 e = v[j] - v[i]; float l = e.length(); if (l < 8.f * U || l > 4000.f) continue; float n = 0.22f; if (l * n > 34.f * U) n = 34.f * U / l; dl.AddLine(v[i], v[i] + e * n, c, 2.f * U); }
}
/// One line on what is wrong with it, or what it does
string spotNote(Spot@ p)
{
    Rig@ r = p.h.r; if (p.s >= 1000) { if (!p.have) return "Empty. Pour in " + qt(fluidCap(r, p.s)) + " " + (p.s == F_TRANS ? "of fluid" : p.s == F_OIL ? "of oil" : "of coolant") + " at the hood"; return p.s == F_OIL ? "Looks " + oilLook(r.oilLife) : p.s == F_TRANS ? "Runs out through the pan" : "Drains from the bottom of the radiator"; }
    if (!p.have) return ""; string id = SL_ID[p.s]; float c = p.cond; bool on = @p.h.t != null;
    if (on && p.s == S_ENGINE) { if (drained(r, F_OIL)) return "No oil in it"; if (r.has(S_RADIATOR) && drained(r, F_WATER)) return "No coolant in it"; if (seized(r)) return "Seized. It needs replacing"; if (r.oilLife < 0.2f) return "The oil is " + oilLook(r.oilLife); }
    if (on && p.s == S_TRANS) { if (drained(r, F_TRANS)) return "No fluid in it"; if (isManual(r.kind[p.s]) && r.clutch < 0.3f) return "The clutch is down to " + pct(r.clutch); }
    int w = S_WHEEL.find(p.s); if (w >= 0) { string l = airLook(r.psi[w]); if (l != "" || (holed(r.psi[w]) && psiOf(r.psi[w]) < 33.f)) return (l == "" ? "Something is stuck in the tread" : l + (holed(r.psi[w]) ? ". Something is stuck in the tread" : "")); if (!r.has(S_PADS[w])) return "No brake pads behind it"; if (r.cond[S_PADS[w]] < 0.2f) return "The brake pads behind it are worn out"; }
    if (c < 0.25f)
    {
        if (w >= 0) return "The tread is gone"; if (id.findFirst("pads") == 0) return "Down to the metal"; if (id.findFirst("shock") == 0) return "Leaking, it bounces"; if (id.findFirst("coil") == 0 || id.findFirst("leaf") == 0 || id.findFirst("rstrut") == 0) return "Tired and sagging"; if (p.s == S_RADIATOR) return "It leaks"; if (p.s == S_ENGINE) return "Worn out, down on power"; if (p.s == S_TRANS) return "Slips and grinds"; return "Worn out";
    }
    return slUse(r, p.s);
}
/// Where to buy what is missing
string soldAt(int s) { initComputer(); for (uint i = 0; i < stores.length(); i++) if (stores[i].groups.find(SL_GROUP[s]) >= 0) return stores[i].name; return "Corner Supply"; }

void drawCard(Spot@ p)
{
    float keep = U; U *= DS.y < 900.f ? 1.2f : 1.f; float w = 392.f * U, pad = 18.f * U, in_ = w - 2.f * pad; bool fluid = p.s >= 1000, bench = @p.h.t == null, empty = !fluid && !p.have;
    string T_ = fluid || @p.h.r == null ? "" : slTitle(p.h.r, p.s); if (@p.h.r == null && !fluid) T_ = SL_TITLE[p.s];
    string title = fluid ? F_TITLE[p.s - 1000] : empty ? (bench && p.s == S_ENGINE ? "Engine stand" : T_) : kindTitle(p.h.r.kind[p.s]), side = fluid || empty ? "" : sideName(p.s), sub = fluid ? qtNum(fluidIn(p.h.r, p.s)) + " of " + qt(fluidCap(p.h.r, p.s)) : empty ? "" : lower(title) == lower(T_) ? "" : T_;
    if (side != "" && KD_FIT[kindOf(p.h.r.kind[p.s])].length() > 1) { title = T_; sub = ""; }
    string note = spotNote(p); int undone = 0; for (uint i = 0; i < aimNeeds.length(); i++) if (!aimNeeds[i].done) undone++;
    string want = ""; if (empty && @p.fit == null) { string k = stockKind(p.h.r, p.s), a = KD_FIT[kindOf(k)].length() > 1 ? itemTitle(k) : lower(T_), vowel = "aeiou"; want = "Empty: needs " + (a.findFirst("pads") >= 0 || a.findFirst("arms") >= 0 ? "" : vowel.findFirst(a.substr(0, 1)) >= 0 ? "an " : "a ") + a; note = "Sold at " + soldAt(p.s); }
    // how tall
    float h = pad * 0.8f + 36.f * U; if (sub != "") h += 23.f * U; if (!empty) h += 30.f * U; if (want != "") h += 27.f * U; float nh = note == "" ? 0.f : ImGui::TextSize(F_TEXT, 19.f * U, note, in_).y; if (nh > 0.f) h += nh + 7.f * U;
    array<Need@> show; if (undone > 0) { if (aimNeeds.length() <= 7) show = aimNeeds; else for (uint i = 0; i < aimNeeds.length(); i++) if (!aimNeeds[i].done) show.insertLast(aimNeeds[i]); } if (show.length() > 9) show.resize(9); if (show.length() > 0) h += 31.f * U + show.length() * 25.f * U;
    bool act = cardOwns(), far = p.ready && !p.reach; if (act || far) h += 42.f * U; if (p.more > 0) h += 22.f * U; h += pad * 0.7f;
    vector2 a(DS.x * 0.5f + 215.f * U, DS.y * 0.5f - h * 0.42f); if (a.x + w > DS.x - 16.f * U) a.x = DS.x - 16.f * U - w; a.y = clamp(a.y, DS.y * 0.10f, DS.y * 0.88f - h);
    if (p.px.x < a.x - 24.f * U) { vector2 e(a.x, clamp(p.px.y, a.y + 14.f * U, a.y + h - 14.f * U)), g = e - p.px; g = p.px + g * (21.f * U / g.length()); dl.AddLine(g, e, rgb(0xffd152, 0.55f), 1.6f * U); }
    dl.AddRectFilled(a, a + vector2(w, h), rgb(0x11161a, 0.90f), 10.f * U); dl.AddRect(a, a + vector2(w, h), rgb(0xffffff, 0.14f), 10.f * U, 15, 1.4f * U);
    vector2 q = a + vector2(pad, pad * 0.7f); color wh = rgb(0xffffff), dim_ = rgb(0xb8bdc7), gd = rgb(0xffd152);
    float ts = 30.f; while (ts > 20.f && wide(F_HEAD, ts, title) > in_) ts -= 1.f; txt(F_HEAD, ts, q, wh, title); q.y += 36.f * U; if (sub != "") { txt(F_TEXT, 19, q, dim_, sub); q.y += 23.f * U; }
    if (!empty) { float bw = in_ - 62.f * U, c = clamp(p.cond, 0.f, 1.f); color v = fluid ? rgb(p.s == F_OIL ? 0xd9a02c : p.s == F_WATER ? 0x4fc3a1 : 0xe0625a) : condColor(c); vector2 b = q + vector2(0, 8.f * U); dl.AddRectFilled(b, b + vector2(bw, 10.f * U), rgb(0xffffff, 0.15f), 5.f * U); if (c > 0.02f) dl.AddRectFilled(b, b + vector2(bw * c, 10.f * U), v, 5.f * U); txtRight(F_BOLD, 21, q + vector2(in_, 1.f * U), v, pct(c)); q.y += 30.f * U; }
    if (want != "") { txt(F_BOLD, 20, q, gd, want); q.y += 27.f * U; } if (note != "") { txt(F_TEXT, 19, q, dim_, note, in_); q.y += nh + 7.f * U; }
    if (show.length() > 0)
    {
        txt(F_BOLD, 18, q + vector2(0, 5.f * U), gd, empty && @p.fit == null ? "The way has to be clear" : "First"); q.y += 31.f * U;
        for (uint i = 0; i < show.length(); i++)
        {
            bool d = show[i].done; vector2 c = q + vector2(9, 11) * U; color g = d ? rgb(0x7fdc86) : wh;
            if (d) { dl.AddLine(c + vector2(-6, 0) * U, c + vector2(-1.5f, 5) * U, g, 2.8f * U); dl.AddLine(c + vector2(-1.5f, 5) * U, c + vector2(7, -6) * U, g, 2.8f * U); } else dl.AddCircle(c, 6.f * U, g, 16, 2.f * U);
            txt(d ? F_TEXT : F_BOLD, 19, q + vector2(26, 0) * U, d ? rgb(0x8b9299) : wh, show[i].what, in_ - 26.f * U); q.y += 25.f * U;
        }
    }
    if (act || far)
    {
        vector2 b = q + vector2(0, 6.f * U), s(in_, 32.f * U); float g = act && offHold > 0.f && holdId == askId ? clamp(holdTime / offHold, 0.f, 1.f) : 0.f; dl.AddRectFilled(b, b + s, rgb(0xffffff, 0.08f), 6.f * U); if (g > 0.f) dl.AddRectFilled(b, b + vector2(s.x * g, s.y), rgb(0xffb03a, 0.45f), 6.f * U);
        if (far) txt(F_TEXT, 19, b + vector2(10, 6) * U, dim_, "Step closer"); else { txt(F_BOLD, 19, b + vector2(10, 6) * U, gd, "Hold E:"); float x = wide(F_BOLD, 19, "Hold E: "); float vs = 19.f; while (vs > 14.f && wide(F_BOLD, vs, cardVerb) > in_ - x - 22.f * U) vs -= 0.5f; txt(F_BOLD, vs, b + vector2(10.f * U + x, (6.f + (19.f - vs) * 0.6f) * U), wh, cardVerb); } q.y += 42.f * U;
    }
    if (p.more > 0) txt(F_TEXT, 17, q + vector2(0, 2.f * U), rgb(0x8b9299), "Q: next part in the same place");
    U = keep;
}

// ---------------------------------------------------------------- leaning in

/// Under a truck on the lift the camera would sit on its roof, so it comes in over your shoulder. A little closer too when you work on something
void leanIn(BeamClass@ t)
{
    float k = 0.f; bool busy = tool == T_WRENCH || kindOf(carriedKind()) >= 0;
    if (@t != null && hasFrame(t)) { Rig@ r = rigOf(t); vector3 l = toTruck(t, pos); if (l.y < -0.9f && underTruck(r, l, 0.55f)) k = 1.f; else if (tool == T_WRENCH && underTruck(r, l, 1.5f)) k = 0.62f; }
    if (k < 0.6f && tool == T_WRENCH) for (uint i = 0; i < things.length(); i++) if (isStand(things[i]) && @info(things[i]).eng != null && flat(things[i].getPosition(), pos) < 2.2f) k = 0.62f;
    game.setPersonCloseUp(k);
}
