// Rig It: more than one vehicle. What you own beside the truck you drive, dealers (rigit_dealers.as), private sellers on the phone, the auction.
// Included by rigit_list_home.as.
//
// The one you drove last is `rig` and `truckId`, as everywhere in the game. The others are Rides: they stand where you left them, and are only in the
// world while you are near. Get into one and it becomes `rig`, and the one before becomes a Ride.

class Ride { Rig@ r; int id = -1; vector3 at; float yaw = 0.f, fuel = 20.f; int whose = 0, key = 0, no = 0; bool paid = false; string friend = "", props = ""; float ask = 0.f, least = 0.f, again = 0.f; string seller = "", town = "", says = ""; int man = -1; bool haggled = false, met = false; }      // whose: 0 yours, 1 a dealer's, 2 a private seller's, 3 at the auction. no: its number while it is for sale. friend: whose it is, if not the host's. paid: he bought it himself. again: it couldn't be put into the world, the next try is then
array<Ride@> fleet, stock, ads, lots; float auAway = 99.f;      // auAway: how long nobody has been at the auction

// ---------------------------------------------------------------- a vehicle as text, and what it is worth
string rigWords(Rig@ r)
{
    string s = r.frame + ";" + look(r.trim, r.trim, 0.f, 0.f); for (uint i = 0; i < NS; i++) s += ";" + r.kind[i] + "!" + look(r.c1[i], r.c2[i], r.dirt[i], r.cond[i]) + "!" + r.deco[i]; s += ";#";
    for (int i = 0; i < 4; i++) s += num(r.psi[i]) + " "; return s + num(r.oil) + " " + num(r.oilLife) + " " + num(r.water) + " " + num(r.fluid) + " " + num(r.clutch) + " " + num(r.cap) + " " + formatFloat(r.odo, "", 0, 2) + " " + formatFloat(r.eKm, "", 0, 2) + " " + adjText(r);
}
bool rigFrom(Rig@ r, string s)
{
    array<string>@ f = s.split(";"); int had = int(f.length()) - 3; if (had < 40) return false; r.wipe(); r.frame = parseInt(f[0]); color trim = unColor(f[1].split("|")[0]);
    for (uint i = 0; i < NS && int(i) < had; i++) { array<string>@ g = f[i + 2].split("!"); if (g.length() < 3) return false; array<string>@ c = g[1].split("|"); if (c.length() < 4) return false; r.kind[i] = g[0] != "" && kindOf(g[0]) < 0 ? "" : g[0]; r.c1[i] = unColor(c[0]); r.c2[i] = unColor(c[1]); r.dirt[i] = parseFloat(c[2]); r.cond[i] = parseFloat(c[3]); r.deco[i] = g[2]; }
    dyeRig(r, trim); array<string>@ q = f[had + 2].substr(1).split(" "); if (q.length() < 12) return false; for (int i = 0; i < 4; i++) r.psi[i] = parseFloat(q[i]);
    r.oil = parseFloat(q[4]); r.oilLife = parseFloat(q[5]); r.water = parseFloat(q[6]); r.fluid = parseFloat(q[7]); r.clutch = parseFloat(q[8]); r.cap = parseFloat(q[9]); r.odo = parseFloat(q[10]); r.eKm = parseFloat(q[11]); if (q.length() > 12) adjFrom(r, q[12]); if (had <= S_CAMS && !r.has(S_CAMS)) { fillSmall(r); fillCabin(r); } if (had <= slotOf("sway_F")) fillSway(r); if (had <= S_BELT) fillBelt(r); matchMotor(r); return true;
}
/// What the parts cost new, less for wear and miles
float worth(Rig@ r) { float v = 450.f + 60.f * r.frame; for (uint i = 0; i < NS; i++) if (r.kind[i] != "") v += kindCost(r.kind[i]) * (0.22f + 0.78f * r.cond[i] * r.cond[i]); return floor(v * (0.62f + 0.22f * exp2(-r.odo / 90000.0)) / 10.f + 0.5f) * 10.f; }
float exp2(double x) { return float(pow(2.0, x)); }
string rigName(Rig@ r) { string c = r.kind[S_CAB] == "" ? "Bare frame" : kindTitle(r.kind[S_CAB]), e = r.kind[S_ENGINE] == "" ? "no engine" : kindTitle(r.kind[S_ENGINE]); if (isKumo(r)) return c.substr(0, c.length() - 5) + ", " + e; return "U1500 " + lower(c) + ", " + e; }
string milesText(Rig@ r) { int m = int(r.odo / 1.609344); return m >= 1000 ? (m / 1000) + "," + ("" + (1000 + m % 1000)).substr(1) + " miles" : m + " miles"; }
float state(Rig@ r) { float s = 0.f; int n = 0; for (uint i = 0; i < NS; i++) if (r.kind[i] != "") { s += r.cond[i]; n++; } return n == 0 ? 0.f : s / n; }
string stateWord(float s) { return s > 0.93f ? "like new" : s > 0.8f ? "good" : s > 0.62f ? "used" : s > 0.45f ? "tired" : "rough"; }
/// The worst of it, for whoever looks closely
string faults(Rig@ r, float under = 0.4f) { string s = ""; int n = 0; for (uint i = 0; i < NS; i++) if (r.kind[i] != "" && r.cond[i] < under) { if (n++ < 5) s += (s == "" ? "" : ", ") + lower(slTitle(r, i)) + " " + pct(r.cond[i]); } return s == "" ? "nothing that stands out" : s + (n > 5 ? " and " + (n - 5) + " more" : ""); }
const array<int> TRADE_KIND = {0, 0, 1, 2, 3, 4, 9, 10, 11, 13, 14, 15, 16, 6}; const array<int> TRADE_PAINT = {0xb32a22, 0x2a4a78, 0x2f5a3c, 0xe8e4d8, 0x2a2c30, 0x8d939a, 0xc98a2c, 0x6a3a28, 0x3f7f86, 0xd9c9a0};
float roll(float a, float b) { return game.rangeRandom(a, b); }
/// Something somebody could be selling. fresh: straight from the factory
Rig@ someRig(bool fresh)
{
    Rig r; r.preset(roll(0.f, 1.f) < 0.4f ? kumoPreset() : TRADE_KIND[int(roll(0.f, TRADE_KIND.length() - 0.01f))]); if (isKumo(r)) kumoRoll(r); else if (r.has(S_ENGINE) && roll(0.f, 1.f) < 0.6f) { array<string> e = {"engine_i4", "engine_v6s", "engine_v6", "engine_v8", "engine_d4", "engine_d6"}; string k = e[int(roll(0.f, 5.99f))]; if (kindOf(k) >= 0) { r.set(S_ENGINE, k); matchMotor(r); dressMotor(r); } }
    color a = rgb(TRADE_PAINT[int(roll(0.f, TRADE_PAINT.length() - 0.01f))]), b = roll(0.f, 1.f) < 0.45f ? STOCK2 : a; float age = fresh ? 0.f : roll(0.1f, 1.f); for (uint i = 0; i < NS; i++) { r.c1[i] = a; r.c2[i] = b; r.cond[i] = fresh ? 1.f : clamp(1.f - age * roll(0.1f, 0.85f), 0.08f, 1.f); r.dirt[i] = fresh ? 0.f : clamp(age * roll(0.2f, 0.9f), 0.f, 0.9f); }
    dyeRig(r, TRIM_STOCK); r.odo = fresh ? double(roll(5.f, 60.f)) : double(8000.f + age * roll(40000.f, 260000.f)); r.eKm = r.odo; r.oilLife = fresh ? 1.f : roll(0.1f, 0.9f); r.clutch = fresh ? 1.f : roll(0.3f, 1.f); return r;
}

// ---------------------------------------------------------------- where they stand
bool wake(Ride@ q)
{
    if (q.id >= 0) return true; vector3 at = q.at; if (q.whose != 1) at.y = floorFor(at); BeamClass@ t = spawnRigAt(q.r, at, q.yaw); if (@t == null) { q.again = now + 6.f; game.log("[RigIt] number " + q.key + " can't be put at " + spot(at)); return false; } q.again = 0.f;
    q.id = q.r.id; setFuel(t, q.fuel); t.setParkingBrake(true); lockDoors(q.r, t); if (q.props != "" && q.props != "-") applyProps(q.r, t, q.props, true); return true;
}
/// The ground, or the deck of a garage or a bridge if that's where it was left
float floorFor(vector3 at) { float g = game.getGroundHeight(at); if (at.y < g + 1.5f) return g; float s = game.getSurfaceHeight(at + vector3(0, 0.8f, 0)); return abs(s - at.y) < 0.8f ? s : g; }
void doze(Ride@ q) { BeamClass@ t = actorById(q.id); if (@t != null) { if (q.whose == 0) keepPlace(q, t); unhitch(t); removeActor(q.id); } drop(q.r); q.id = -1; q.r.id = -1; }
void drop(Rig@ r) { for (int i = int(rigs.length()) - 1; i >= 0; i--) if (rigs[i] is r) rigs.removeAt(i); }
void keepPlace(Ride@ q, BeamClass@ t) { q.at = onTheFloor(t, fromTruck(t, vector3(0, -q.r.rideUp(), 0))); q.yaw = truckYaw(t); q.fuel = fuelIn(t); }
/// Those that aren't yours are locked, unless you're trying one out
bool tradeLocks(Rig@ r) { if (@trial != null && trial.r is r) return false; for (uint i = 0; i < stock.length(); i++) if (stock[i].r is r) return true; for (uint i = 0; i < ads.length(); i++) if (ads[i].r is r) return true; for (uint i = 0; i < lots.length(); i++) if (lots[i].r is r) return true; for (uint i = 0; i < trying.length(); i++) if (@trying[i].q != null && trying[i].q.r is r) return true; return false; }
const float FLEET_FROM = 300.f; const int FLEET_UP = 8;      // yours that are parked: there from this far away, unless that many are already
const float SEEN_FROM = 805.f;      // half a mile: a truck that a friend drives is there from this far away
/// One comes into the world at a time: first one that a friend drives, at the place where he is, then the nearest. One that can't is tried again later and doesn't hold up the others
void around(array<Ride@>@ a, float near__, float far__)
{
    Ride@ next = null; float best = 1e9f; vector3 to; bool his = false;
    for (uint i = 0; i < a.length(); i++)
    {
        Ride@ q = a[i]; vector3 p = q.at, w; bool driven = q.key > 0 && driverAt(q.key, w); float near_ = driven ? SEEN_FROM : near__, far_ = driven ? SEEN_FROM + 70.f : far__; BeamClass@ t = q.id >= 0 ? actorById(q.id) : null;
        if (@t == null && q.id >= 0 && q.r.id != q.id && @actorById(q.r.id) != null) { q.id = q.r.id; @t = actorById(q.id); }        // it was built anew
        if (@t != null) p = t.getVehiclePosition(); else if (driven) p = w; float d = flat(p, pos);
        if (q.id < 0) { if (d < near_ && now >= q.again && (driven ? d - 1e4f : d) < best && game.getGroundHeight(p) > -50.f) { best = driven ? d - 1e4f : d; @next = q; to = p; his = driven; } }
        else if (@t == null) { drop(q.r); q.id = -1; } else if (d > far_) doze(q); else if (q.whose == 0) keepPlace(q, t);
    }
    if (@next == null) return; if (his) { next.at = to - yawV(next.yaw, 1.3f, 0.f); next.at.y = to.y; } wake(next);
}
/// You got into another one of yours: that's the truck now
void switchTo(Ride@ q, bool quiet = false)
{
    BeamClass@ old = actorById(truckId); Ride o; @o.r = rig; o.id = truckId; o.key = rigKey; o.friend = rigFriend; o.paid = rigPaid; rigKey = q.key; rigFriend = q.friend; rigPaid = q.paid; if (@old != null) keepPlace(o, old); else { float y = 0.f; o.at = placeFor(pos, y, rig); o.yaw = y; o.id = rig.id = -1; } Rig@ was = rig;
    for (int i = int(fleet.length()) - 1; i >= 0; i--) if (fleet[i] is q) { fleet.removeAt(i); for (int k = int(sales.length()) - 1; k >= 0; k--) { if (sales[k].ride == i) sales.removeAt(k); else if (sales[k].ride > i) sales[k].ride--; } }
   
    drop(q.r); @rig = q.r; truckId = q.id; rig.id = q.id; rigs.insertLast(was); fleet.insertLast(@o); lastPosOk = false; forgetSpots(); hasKeys = true; odo = rig.odo; if (!quiet) good("The " + lower(rigName(rig)) + " is your truck now"); saveSoon();
}
void own(Ride@ q) { if (q.whose == 1) pullOut(q); q.whose = q.no = 0; q.friend = mySelf(); q.paid = coopGuest; q.key = newKey(); if (coopOn) tellRide(q); q.seller = q.says = ""; if (q.man >= 0) { game.removePerson(q.man); q.man = -1; } fleet.insertLast(@q); BeamClass@ t = actorById(q.id); if (@t != null) lockDoors(q.r, t); saveSoon(); }
/// Level ground with nothing over it, and off the road
bool levelAt(vector3 p, float ya)
{
    vector3 side(cos((ya + 90.f) * 0.0174533f), 0, -sin((ya + 90.f) * 0.0174533f)), along(-cos(ya * 0.0174533f), 0, sin(ya * 0.0174533f)); float y0 = game.getGroundHeight(p); if (y0 < 1.f) return false;
    for (int u = -1; u <= 1; u++) for (int v = -1; v <= 1; v++) { vector3 q = p - along * 1.6f + along * (3.4f * u) + side * (1.4f * v); q.y = y0; if (abs(game.getGroundHeight(q) - y0) > 0.35f || game.getSurfaceHeight(q + vector3(0, 6.f, 0)) > y0 + 0.4f) return false; }
    vector3 l, d; float o = game.nearestLane(p, l, d); return o < 0.f || o >= 7.f;
}
/// Level, empty ground for a row of vehicles somewhere around here; 0 if there is none. free_: 1 nothing may stand there, 2 only what the auction had before; 0 the same place in every game, whatever stands there
array<vector3> rowNear(vector3 mid, int want, float &out yaw, int free_ = 0, Rig@ but = null)
{
    array<vector3> best; yaw = 0.f; for (float r = 26.f; r < 84.f; r += 5.f) for (int a = 0; a < 6; a++) for (int k = 0; k < 16; k++)
    {
        float w = k * 0.3927f, ya = a * 30.f; vector3 c = mid + vector3(cos(w) * r, 0, sin(w) * r), side(cos((ya + 90.f) * 0.0174533f), 0, -sin((ya + 90.f) * 0.0174533f)); array<vector3> row; for (int i = 0; i < want; i++)
        {
            vector3 p = c + side * (3.6f * (i - (want - 1) * 0.5f)); if (!levelAt(p, ya)) break; p.y = game.getGroundHeight(p); if (free_ > 0 && takenAt(p, ya, but, free_ == 1)) break; row.insertLast(p);
        }
        if (row.length() > best.length()) { best = row; yaw = ya; if (int(best.length()) == want) return best; }
    }
    return best;
}

// ---------------------------------------------------------------- dealers
int dealer = -1, stockDay = -1, dealMan = -1; Ride@ trial = null; float trialT = 0.f; bool trialSat = false; float dealTry = 0.f;      // where they are: rigit_deal_places.as
void dealerFrame(float dt)
{
    int near_ = -1; float bd = 190.f; for (uint i = 0; i < DEAL_POS.length(); i++) if (flat(DEAL_POS[i], pos) < bd) { bd = flat(DEAL_POS[i], pos); near_ = i; }
    if (near_ != dealer || (near_ >= 0 && stockDay != dayCount && bd > 110.f))
    {
        if (@trial != null) return; clearLot(); dealer = near_; if (near_ < 0) return; float yaw = DEAL_YAW[near_]; array<vector3> row = dealSpots(near_); stockDay = dayCount; game.log("[RigIt] dealer in " + DEAL_TOWN[near_]);
        if (coopGuest) { game.coopSend("T" + TB + "ask" + TB + near_ + TB + num(yaw) + TB + rowText(row)); return; } openLot(dealDay(near_, row, yaw, -1));
    }
    if (dealer >= 0) stockFrame(dt);
    if (@trial != null)
    {
        trialT -= dt; BeamClass@ t = actorById(trial.id); if (@t == null) { tellTrial(trial, false); @trial = null; return; } bool in_ = @me != null && me.getInstanceId() == trial.id; float d = flat(t.getVehiclePosition(), trial.at); objTitle = "TEST DRIVE   " + clock(max(0.f, trialT)); objText = "Bring it back to the lot in " + trial.town + ". Get out there when you're done.";
        if (in_) trialSat = true; bool back = !in_ && d < 45.f && (trialSat || trialT < 230.f), late = trialT < -5.f || d > 3400.f; if (!back && !late) return; if (late) { game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); bad("Time's up. The dealer sent somebody for it"); } else good("What do you think?");
        t.setParkingBrake(true); EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) e.switchOff(); moveTruck(t, trial.at, trial.yaw); Ride@ q = trial; @trial = null; lockDoors(q.r, t); tellTrial(q, false);
    }
}
void clearLot() { for (uint i = 0; i < stock.length(); i++) if (stock[i].id >= 0 && !tried(stock[i].no)) doze(stock[i]); stock.resize(0); lowClear(); if (dealMan >= 0) { game.removePerson(dealMan); dealMan = -1; } }
void openLot(DealDay@ d)
{
    if (d.row.length() < 3) return; stock = d.has; vector3 m = dealPoint(dealer, vector3(1.6f, 0, 0.6f)); dealMan = game.addPerson(dealerLook(DEAL_KIND[dealer]), m, DEAL_YAW[dealer]);
}
string dealerLook(int kind) { array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0; k[LK_SKIN] = 1; k[LK_HAIR] = 4; k[LK_HAIRC] = 2; k[LK_TOP] = 4; k[LK_TOPC] = 13; k[LK_LEGSC] = 3; k[LK_SHOESC] = 10; if (kind == DK_USED) { k[LK_HAIR] = 2; k[LK_HAIRC] = 1; k[LK_BEARD] = 1; k[LK_TOPC] = 5; k[LK_LEGSC] = 8; } return lookText(k); }

// ---------------------------------------------------------------- private sellers
const array<string> SELLERS = {"Walt", "Denise", "Bud", "Marlene", "Hector", "Joanie", "Earl", "Tammy", "Ray", "Lorraine", "Skip", "Dolores", "Gus", "Peggy"}; float adT = 5.f;
const array<string> SAYS = {"Runs good, drives good.", "My late husband's. Hardly drove it.", "Selling because I need the driveway.", "Bought a bigger one. No lowballers.", "Ran when parked.", "Some rust, builds character.", "Mechanic owned, mostly by himself.", "First come, first served."};
void addAd()
{
    for (int n = 0; n < 12; n++)
    {
        int d = int(roll(0.f, DEPOT_PARK.length() - 0.01f)); if (flat(DEPOT_PARK[d], pos) > 14000.f) continue; float a = roll(0.f, 6.28f), r = roll(90.f, 420.f); vector3 p = DEPOT_PARK[d] + vector3(cos(a) * r, 0, sin(a) * r), w, u; float o = game.nearestLane(p, w, u); if (o < 0.f || o > 80.f) continue; vector3 out_(-u.z, 0, u.x), at = w + out_ * 5.6f; at.y = game.getGroundHeight(at); if (abs(at.y - w.y) > 0.9f || game.speedLimit(w) > 46.f) continue;
        vector3 w2, u2; if (game.nearestLane(at, w2, u2) < 3.6f || takenAt(at, atan2(-u.z, u.x) * 57.29578f + 180.f)) continue; Ride q; @q.r = someRig(false); q.whose = 2; q.at = at; q.yaw = atan2(-u.z, u.x) * 57.29578f + 180.f; q.seller = SELLERS[int(roll(0.f, SELLERS.length() - 0.01f))]; q.town = DEPOT_TOWN[d]; q.says = SAYS[int(roll(0.f, SAYS.length() - 0.01f))];
        float v = worth(q.r); q.ask = floor(v * roll(0.85f, 1.35f) / 50.f + 0.5f) * 50.f; q.least = floor(min(q.ask, v * roll(0.72f, 1.02f)) / 10.f) * 10.f; if (state(q.r) < 0.6f && roll(0.f, 1.f) < 0.6f) q.says += " Nothing wrong with it."; q.no = ++offerNo; ads.insertLast(@q); return;
    }
}
void sellersFrame(float dt)
{
    if (!coopGuest) adT -= dt; if (adT <= 0.f) { adT = ads.length() < 3 ? 2.f : roll(260.f, 600.f); if (ads.length() >= 5) { for (uint i = 0; i < ads.length(); i++) if (ads[i].id < 0 && !ads[i].met && (!coopOn || coopFlat(ads[i].at) > 260.f)) { ads.removeAt(i); break; } } if (ads.length() < 5) addAd(); }
    around(ads, 120.f, 200.f); for (uint i = 0; i < ads.length(); i++) { Ride@ q = ads[i]; bool here = q.id >= 0 && flat(q.at, pos) < 90.f; if (here && q.man < 0) { vector3 s = q.at + yawV(q.yaw, 1.5f, 2.0f); s.y = game.getSurfaceHeight(s + vector3(0, 1.5f, 0)) + 0.03f; q.man = game.addPerson("", s, q.yaw + 90.f); } else if (!here && q.man >= 0) { game.removePerson(q.man); q.man = -1; } }
}

// ---------------------------------------------------------------- the auction: every day from 8 to 8
int auDay = -1, auAt = -1, auLead = -1; float auBid = 0.f, auT = 0.f, auStep = 0.f; array<float> auPurse(3, 0.f); array<vector3> auRow; float auYaw = 0.f; const array<string> AU_WHO = {"The man in the hat", "Mrs. Pruitt", "Ashburn Auto Sales"}; string auSays = "";
const int AU_DEPOT = 9; bool auOpen() { float h = game.getHour(); return h >= 8.f && h < 20.f; }
/// A new lot of vehicles every two hours
int auRound() { return dayCount * 12 + int(game.getHour() / 2.f); }
void auctionFrame(float dt)
{
    vector3 yard = DEPOT_PARK[AU_DEPOT]; bool here = flat(yard, pos) < 150.f, near_ = here || (coopOn && !coopGuest && coopFlat(yard) < 150.f); auAway = near_ ? 0.f : auAway + dt; if (coopOn && !coopGuest && auAway < 15.f) near_ = true; if (!auOpen() || !near_) { if (lots.length() > 0 && (!near_ || !auOpen())) { for (uint i = 0; i < lots.length(); i++) if (lots[i].id >= 0) doze(lots[i]); lots.resize(0); auAt = -1; } return; }
    if (coopGuest) { tAsk -= dt; if (lots.length() == 0 && tAsk <= 0.f) { tAsk = 20.f; float yaw; array<vector3> row = auSpots(yaw); game.coopSend("T" + TB + "auc" + TB + num(yaw) + TB + rowText(row)); } around(lots, 110.f, 170.f); auT -= dt; return; }
    if (auDay != auRound() && here && (auAt < 0 || auAt >= int(lots.length()))) { float yaw; array<vector3> row = auSpots(yaw); startAuction(row, yaw); }
    around(lots, 110.f, 170.f); if (auAt < 0 || auAt >= int(lots.length()) || min(flat(lots[auAt].at, pos), coopOn ? coopFlat(lots[auAt].at) : 1e6f) > 45.f) return; Ride@ q = lots[auAt]; auT -= dt; auStep -= dt;
    if (auBid == 0.f) { if (auT <= 0.f) { auBid = floor(q.ask * 0.35f / 25.f) * 25.f; auLead = -1; auT = 11.f; auStep = 2.f; for (int i = 0; i < 3; i++) auPurse[i] = q.ask * roll(0.5f, 1.02f); auSays = "Lot " + (auAt + 1) + "! Who gives me " + cash(auBid) + "?"; play("cash", q.at); } return; }
    if (auStep <= 0.f) { auStep = roll(1.6f, 3.8f); int i = int(roll(0.f, 2.99f)); float next = auBid + bidStep(); if (i != auLead && auPurse[i] >= next) { auBid = next; auLead = i; auT = 9.f; auSays = AU_WHO[i] + ": " + cash(auBid); } }
    if (auT > 0.f) return; if (auLead == auMine()) { if (money >= auBid) { money -= auBid; play("cash"); good("Sold! It's yours for " + cash(auBid)); if (coopOn) game.coopSend("T" + TB + "gone" + TB + q.no); offerGone(q.no, false); own(q); auAt--; } else bad("You bid more than you have. Everybody saw that"); } else if (auLead >= 10) { say("Sold to " + game.coopName(auLead - 10) + " for " + cash(auBid), 4.f); giveTo(auLead - 10, q.no, auBid); auAt--; } else say(auLead < 0 ? "No takers" : "Sold to " + lower(AU_WHO[auLead].substr(0, 1)) + AU_WHO[auLead].substr(1) + " for " + cash(auBid), 4.f); auAt++; auBid = 0.f; auT = 8.f; auSays = "";
}
array<vector3> auSpots(float &out yaw) { return rowNear(DEPOT_PARK[AU_DEPOT] + yawV(DEPOT_YAW[AU_DEPOT], 0.f, 24.f), 4, yaw, 2); }
/// Every two hours. The host's: what is up, and in which row
void startAuction(array<vector3>@ row, float yaw)
{
    if (auDay == auRound()) return; for (uint i = 0; i < lots.length(); i++) if (lots[i].id >= 0) doze(lots[i]); auDay = auRound(); auAt = 0; auAway = 0.f; auT = 14.f; auBid = 0.f; auLead = -1; auSays = ""; auYaw = yaw; auRow = row; lots.resize(0); for (uint i = 0; i < auRow.length(); i++) { Ride q; @q.r = someRig(false); q.no = ++offerNo; q.whose = 3; q.at = auRow[i]; q.yaw = auYaw; q.ask = worth(q.r); lots.insertLast(@q); }
    if (coopOn) { game.coopSend(lotsText()); auLast = ""; } if (flat(DEPOT_PARK[AU_DEPOT], pos) < 150.f) good("The auction is on. " + lots.length() + " vehicles today");
}
void bidMade(int who) { auLead = who; auT = 9.f; auStep = max(auStep, 1.8f); auSays = (who == auMine() ? "You" : game.coopName(who - 10)) + ": " + cash(auBid); }
/// Host: a friend bids
void bidFrom(int who, int lot, float sum) { if (lot != auAt || auBid <= 0.f || auLead == 10 + who || sum + 0.5f < auBid + bidStep()) return; auBid = floor(sum); bidMade(10 + who); auLast = ""; }
float bidStep() { return auBid < 1000.f ? 50.f : auBid < 3000.f ? 100.f : 200.f; }

// ---------------------------------------------------------------- what somebody would give for yours
class Sale { int ride = -1; float ask = 0.f, left = 0.f, offer = 0.f; string who = ""; } array<Sale@> sales;
void salesFrame(float dt)
{
    for (int i = int(sales.length()) - 1; i >= 0; i--)
    {
        Sale@ s = sales[i]; if (s.ride < 0 || s.ride >= int(fleet.length())) { sales.removeAt(i); continue; } if (s.offer > 0.f) continue; s.left -= dt; if (s.left > 0.f) continue; float v = worth(fleet[s.ride].r), k = s.ask / max(1.f, v); if (roll(0.f, 1.f) < clamp((k - 0.9f) * 1.5f, 0.f, 0.85f)) { s.left = roll(90.f, 260.f); continue; }
        s.who = SELLERS[int(roll(0.f, SELLERS.length() - 0.01f))]; s.offer = floor(min(s.ask, v * roll(0.82f, 1.1f)) / 10.f) * 10.f; phoneText(s.who, "Saw your " + lower(rigName(fleet[s.ride].r)) + ". Would you take " + cash(s.offer) + "? I can pick it up today.", "sale " + s.ride);
    }
}
/// Out of what you own together, and out of what is up for sale
void dropRide(int i) { Ride@ q = fleet[i]; if (q.id >= 0) doze(q); fleet.removeAt(i); for (int k = int(sales.length()) - 1; k >= 0; k--) { if (sales[k].ride == i) sales.removeAt(k); else if (sales[k].ride > i) sales[k].ride--; } }
void soldRide(int i, float price) { dropRide(i); money += price; play("cash"); saveSoon(); }

// ---------------------------------------------------------------- the one you drive can go too
/// Why not, or ""
string keepsTruck()
{
    if (job.type != J_NONE) return "Finish your job first"; if (fareStage != 0) return "You have a passenger"; if (wantedNow()) return "Not with the police behind you"; if (@me != null && me.getInstanceId() == truckId) return "Get out of it first"; if (rigFriend == mySelf() && coopGuest && !rigPaid) return "That's the one you were given. It stays yours"; if (friendHas(rigKey, rigFriend)) return rigFriend == mySelf() || !coopGuest ? "A friend needs that one" : "That one belongs to a friend"; BeamClass@ t = actorById(truckId); if (@t == null) return "Your truck isn't here"; if (@coupled(t) != null || @pulledBy(t) != null) return "Unhook it first"; return "";
}
float dealerPays(Rig@ r, float k = 0.78f) { return floor(worth(r) * k / 10.f) * 10.f; }
Ride@ nearestRide() { Ride@ b = null; float bd = 1e9f; for (uint i = 0; i < fleet.length(); i++) { float d = flat(fleet[i].at, pos); if (friendHas(fleet[i].key, fleet[i].friend)) continue; if (saleOf(i) >= 0) d += 1e6f; if (d < bd) { bd = d; @b = fleet[i]; } } return b; }
/// Yours, nobody uses it, and you paid for it
bool canSell(Ride@ q) { return !friendHas(q.key, q.friend) && (!coopGuest || q.paid); }
bool canSellRig() { return !friendHas(rigKey, rigFriend) && (!coopGuest || rigPaid); }
/// One of yours that stands on the lot, not the one you drive
Ride@ spareHere() { for (uint i = 0; i < fleet.length(); i++) if (flat(fleet[i].at, pos) < 60.f && canSell(fleet[i])) return fleet[i]; return null; }
/// From now on you drive another one of yours, and the one before is parked. Its place in the fleet, -1 if there is no other
int parkMine(Ride@ other = null) { Ride@ q = @other != null ? other : nearestRide(); if (@q == null) return -1; Rig@ was = rig; wake(q); if (q.id < 0) return -1; switchTo(q); for (uint i = 0; i < fleet.length(); i++) if (fleet[i].r is was) return i; return -1; }

/// Five minutes with one from the lot
void tryOut(Ride@ q) { if (tried(q.no)) { bad("A friend is trying that one out"); return; } BeamClass@ t = actorById(q.id); int pad = freePad(); if (@t == null || pad < 0) { bad("No room out front. Move one of those cars first"); return; } @trial = q; trialT = 300.f; trialSat = false; tellTrial(q, true); moveTruck(t, dealPoint(dealer, DEAL_PAD[pad]), DEAL_YAW[dealer] + 180.f); if (@t != null) { setFuel(t, max(10.f, fuelIn(t))); lockDoors(q.r, t); } good("They pulled it out front, keys are in it. Five minutes, and stay close"); }

class Trade : Feature
{
    float tick = 0.f;
    Trade() { id = "trade"; }
    void begin() override { pullApart(); phoneAdd("market", "Market", 0x8a4fb0); phoneAdd("cars", "Garage", 0x2f6f7a); }
    void leave() override { lowClear(); fleet.resize(0); stock.resize(0); ads.resize(0); lots.resize(0); sales.resize(0); rigKey = 1; rigFriend = ""; rigPaid = false; marketLeave(); dealer = stockDay = dealMan = auDay = auAt = -1; @trial = null; adT = 5.f; }
    void frame(float dt) override
    {
        if (coopOn) carsHere(dt); if (coopOn || tutStep < 0) fleetFrame(dt); if (tutStep >= 0) return;
        if (@me != null && !coopOn) for (uint i = 0; i < fleet.length(); i++) if (fleet[i].id == me.getInstanceId()) { if (job.type != J_NONE && job.cargo != "" && stage == 2) { sideHint = "The cargo is on the other truck"; } switchTo(fleet[i]); break; }
        marketFrame(dt); dealerFrame(dt); sellersFrame(dt); auctionFrame(dt); salesFrame(dt); if (dayCount >= 1 && game.getHour() >= 8.f && thePhone.once("auc3")) phoneText("Calder Wholesale Auction", "We run every day now, 8 to 8, at the Redfield depot. Four vehicles every two hours. Bring cash.", "way " + int(DEPOT_PARK[AU_DEPOT].x) + " " + int(DEPOT_PARK[AU_DEPOT].z));
    }
    /// Also while you are still learning how it all works: your friends have theirs
    void fleetFrame(float dt) { tick -= dt; if (tick > 0.f) return; tick = 0.5f; int up = 0; for (uint i = 0; i < fleet.length(); i++) if (fleet[i].id >= 0) up++; around(fleet, up < FLEET_UP ? FLEET_FROM : 130.f, up <= FLEET_UP ? FLEET_FROM + 80.f : 230.f); }
    Ride@ seen(array<Ride@>@ a, float reach = 3.6f) { Ride@ b = null; float bd = 9.f; for (uint i = 0; i < a.length(); i++) { BeamClass@ t = actorById(a[i].id); if (@t == null) continue; float h = hitTruck(t, vector3(-1.0f, 0.3f, -1.0f), vector3(a[i].r.tail() + 0.1f, 2.0f, 1.0f)); if (h >= 0.f && h < bd && h < reach + 3.f && flat(fromTruck(t, vector3(1.8f, 0, 0)), pos) < reach + 1.6f) { bd = h; @b = a[i]; } } return b; }
    void offers(BeamClass@ t) override
    {
        if (@me != null || carryId >= 0) return; Ride@ q = seen(stock); if (@q == null) @q = seen(ads); if (@q != null && @trial == null) { offer("trade:look", "Look it over, " + cash(q.ask), 0.5f); @talk_ = q; return; }
        for (uint i = 0; i < ads.length(); i++) if (ads[i].man >= 0) { vector3 m = game.personAt(ads[i].man); if (flat(m, pos) < 2.6f && on(m + vector3(0, 1.2f, 0), 0.6f)) { offer("trade:look", "Talk to " + ads[i].seller, 0.4f); @talk_ = ads[i]; return; } }
        if (dealMan >= 0) { vector3 m = game.personAt(dealMan); if (flat(m, pos) < 2.8f && on(m + vector3(0, 1.2f, 0), 0.6f)) { offer("trade:dealer", "Talk to the salesman", 0.4f); return; } }
        if (auBid > 0.f && auAt >= 0 && auAt < int(lots.length()) && auLead != auMine() && flat(lots[auAt].at, pos) < 30.f) offer("trade:bid", "Bid " + cash(auBid + bidStep()), 6.f);
    }
    void action(string what, BeamClass@ t) override
    {
        if (what == "bid") { if (money < auBid + bidStep()) { bad("You don't have " + cash(auBid + bidStep())); return; } play("click"); if (coopGuest) { game.coopSend("T" + TB + "bid" + TB + auAt + TB + num(auBid + bidStep())); return; } auBid += bidStep(); bidMade(auMine()); }
        else if (what == "dealer") { openMenu("trade", upper(dealName(dealer)) + ", " + upper(DEAL_TOWN[dealer])); if (DEAL_KIND[dealer] != DK_USED) menuLine("Order one built your way"); @talk_ = null; Ride@ mine_ = spareHere(); menuNote = (DEAL_KIND[dealer] == DK_USED ? "\"Everything you see has a story. Don't ask me which. Have a look around.\"" : "\"All of them new. If yours isn't here, we build it. Have a look around.\"") + (@mine_ == null ? "" : "\n\n\"I'd take your " + lower(rigName(mine_.r)) + " off your hands, too.\""); if (@mine_ != null) menuLine("Sell the " + lower(rigName(mine_.r)), cash(dealerPays(mine_.r))); if (drove()) { if (@nearestRide() != null) menuLine("Sell the one you came in, the " + lower(rigName(rig)), cash(dealerPays(rig))); else menuNote += "\n\n\"That " + lower(rigName(rig)) + " you came in? I'd buy it, but then you'd be walking. Pick one of mine and trade it in.\""; } if (sellsBikes()) menuLine(BIKE_LINE); menuLine("Just looking"); }
        else if (what == "look" && @talk_ != null) { if (talk_.whose == 1 && dealer >= 0 && DEAL_KIND[dealer] == DK_USED) { talk_.met = true; dealersOf().openHaggle(talk_); } else openLook(); }
        if (what == "dealer" && sellsHauls()) { menuItems.insertAt(menuItems.length() - 1, HAUL_LINE); menuRight.insertAt(menuRight.length() - 1, ""); }
    }
    /// The one you drive stands here too
    bool drove() { BeamClass@ t = actorById(truckId); return @t != null && canSellRig() && flat(t.getVehiclePosition(), pos) < 60.f; }
    void openLook()
    {
        Ride@ q = talk_; q.met = true; openMenu("trade", upper(rigName(q.r))); bool deal = q.whose == 1; menuNote = milesText(q.r) + ". " + upper1(stateWord(state(q.r))) + " overall.\nOn a closer look: " + faults(q.r) + ".\n\n" + (deal ? "The sticker says " + cash(q.ask) + "." : q.seller + ": \"" + q.says + " " + cash(q.ask) + ".\"");
        menuLine("Buy it", cash(q.ask)); if (deal) { menuLine("Take it for a test drive", "5 minutes"); Ride@ m = spareHere(); if (@m != null) menuLine("Trade in your " + lower(rigName(m.r)), diff(q, m.r)); if (drove()) menuLine("Trade in the one you came in, the " + lower(rigName(rig)), diff(q, rig)); } else if (!q.haggled) { menuLine("Offer a bit less", cash(floor(q.ask * 0.9f / 10.f) * 10.f)); menuLine("Offer a lot less", cash(floor(q.ask * 0.75f / 10.f) * 10.f)); } menuLine("Walk away");
    }
    string diff(Ride@ q, Rig@ r) { float d = q.ask - dealerPays(r, 0.80f); return d >= 0.f ? cash(d) : "you get " + cash(-d); }
    void menu(int n) override
    {
        if (n >= 0 && menuItems[n] == HAUL_LINE) { closeMenu(); haulShop().open(); return; }
        if (n < 0) { closeMenu(); return; } Ride@ q = talk_; string l = menuItems[n]; closeMenu(); if (l == BIKE_LINE) { theBikes.shop.open(); return; } if (l == "Order one built your way") { dealersOf().openOrder(); return; }
        if (l.findFirst("Sell the one you came in") == 0) { string w = keepsTruck(); if (w != "") { bad(w); return; } float p = dealerPays(rig); int i = parkMine(); if (i < 0) { bad("You'd be walking"); return; } soldRide(i, p); good("Sold for " + cash(p) + ". You drive the " + lower(rigName(rig)) + " now, it's marked on the map"); BeamClass@ b = actorById(truckId); if (@b != null) { way = vector2(b.getVehiclePosition().x, b.getVehiclePosition().z); hasWay = true; } return; }
        if (@q != null && l.findFirst("Trade in the one you came in") == 0)
        {
            string w = keepsTruck(); if (w != "") { bad(w); return; } deal(q, "came", q.ask - dealerPays(rig, 0.80f)); return;
        }
        if (@q == null) { Ride@ m = spareHere(); if (@m != null && l.findFirst("Sell the") == 0) { for (uint i = 0; i < fleet.length(); i++) if (fleet[i] is m) { float p = dealerPays(m.r); soldRide(i, p); good("Sold for " + cash(p)); break; } } return; }
        if (l == "Buy it") deal(q, "", q.ask);
        else if (l.findFirst("Take it for") == 0) tryOut(q);
        else if (l.findFirst("Trade in") == 0) { Ride@ m = spareHere(); if (@m != null) deal(q, "spare", q.ask - dealerPays(m.r, 0.80f)); }
        else if (l.findFirst("Offer") == 0) { float o = floor(q.ask * (l.findFirst("bit") >= 0 ? 0.9f : 0.75f) / 10.f) * 10.f; q.haggled = true; if (o >= q.least) { q.ask = o; good(q.seller + ": \"All right, " + cash(o) + ". Cash.\""); } else if (q.least < q.ask) { q.ask = max(q.least, floor((q.ask + o) * 0.5f / 10.f) * 10.f); say(q.seller + ": \"" + cash(q.ask) + ", and that's my last word.\"", 5.f); } else say(q.seller + ": \"It's " + cash(q.ask) + ". Take it or leave it.\"", 5.f); @talk_ = q; }
    }
    void draw(float dt) override
    {
        if (auSays == "" || auAt < 0 || auAt >= int(lots.length()) || flat(lots[auAt].at, pos) > 45.f) { if (@trial == null && dealer >= 0) tags(stock); tags(ads); return; } Ride@ q = lots[auAt]; thePhone.layer("rigit_auction"); vector2 s(620 * U, 150 * U), a(DS.x * 0.5f - s.x * 0.5f, 96 * U); fillBox(a, s, rgb(0x171b20, 0.92f), 14); color w(1, 1, 1, 1); txt(F_BOLD, 19, a + vector2(22, 16) * U, rgb(0xf0b93c), "LOT " + (auAt + 1) + " OF " + lots.length() + "   " + rigName(q.r)); txt(F_TEXT, 18, a + vector2(22, 42) * U, rgb(0xb9c1c8), milesText(q.r) + ", " + stateWord(state(q.r)) + ". " + upper1(faults(q.r, 0.35f)), 576 * U); txt(F_HEAD, 32, a + vector2(22, 94) * U, auLead == auMine() ? rgb(0x7fd69a) : w, auSays); txtRight(F_HEAD, 32, a + vector2(598, 94) * U, w, auT < 3.2f ? (auT < 1.6f ? "Going twice" : "Going once") : ""); thePhone.endLayer(); drawTag("rigit_lot", q.at + vector3(0, 1.0f, 0), "Lot " + (auAt + 1), C_GOLD);
    }
    void tags(array<Ride@>@ a) { for (uint i = 0; i < a.length(); i++) if (a[i].id >= 0 && flat(a[i].at, pos) < 28.f) drawTag("rigit_sale" + i + "_" + a[i].whose, fromTruck(actorById(a[i].id), vector3(1.6f, 2.35f, 0)), cash(a[i].ask), C_GOLD); }
    void save(LocalStorageClass@ d) override
    {
        d.setInt("trade_n", fleet.length()); for (uint i = 0; i < fleet.length(); i++) { Ride@ q = fleet[i]; BeamClass@ t = actorById(q.id); if (@t != null) keepPlace(q, t); string k = "trade_" + i; d.setVector3(k + "at", q.at); d.setFloat(k + "yaw", q.yaw); d.setFloat(k + "fuel", q.fuel); string s = rigWords(q.r); d.setString(k + "rig", s); d.setInt(k + "key", q.key); d.setString(k + "friend", q.friend == "" ? "-" : q.friend); d.setBool(k + "paid", q.paid); string u = q.id >= 0 ? propsText(q.r) : q.props; d.setString(k + "props", u == "" ? "-" : u); }
        d.setInt("trade_mykey", rigKey); d.setString("trade_mine", rigFriend == "" ? "-" : rigFriend); d.setBool("trade_minepaid", rigPaid);
        d.setInt("trade_au", auDay); d.setInt("trade_s", sales.length()); for (uint i = 0; i < sales.length(); i++) d.setString("trade_s" + i, sales[i].ride + " " + num(sales[i].ask) + " " + num(sales[i].left));
    }
    void load(LocalStorageClass@ d) override
    {
        fleet.resize(0); sales.resize(0); rigKey = 1; rigFriend = ""; rigPaid = false; if (!d.exists("trade_n")) return; if (d.exists("trade_minepaid")) rigPaid = d.getBool("trade_minepaid"); if (d.exists("trade_mykey")) { rigKey = max(1, d.getInt("trade_mykey")); rigFriend = d.getString("trade_mine"); if (rigFriend == "-") rigFriend = ""; } int n = d.getInt("trade_n"); for (int i = 0; i < n && i < 40; i++) { string k = "trade_" + i; Ride q; Rig r; @q.r = r; if (!rigFrom(r, d.getString(k + "rig"))) { game.log("[RigIt] a stored vehicle can't be read"); continue; } q.at = d.getVector3(k + "at"); q.yaw = d.getFloat(k + "yaw"); q.fuel = d.getFloat(k + "fuel"); if (d.exists(k + "key")) { q.key = d.getInt(k + "key"); if (q.key == rigKey || @rideOf(q.key) != null) q.key = 0; q.friend = d.getString(k + "friend"); if (q.friend == "-") q.friend = ""; if (d.exists(k + "paid")) q.paid = d.getBool(k + "paid"); if (d.exists(k + "props")) q.props = d.getString(k + "props"); } fleet.insertLast(@q); }
        auDay = d.getInt("trade_au"); if (coopGuest) { loadOwnSales(d); return; } n = d.getInt("trade_s"); for (int i = 0; i < n; i++) { array<string>@ f = d.getString("trade_s" + i).split(" "); if (f.length() < 3) continue; Sale s; s.ride = parseInt(f[0]); s.ask = parseFloat(f[1]); s.left = parseFloat(f[2]); sales.insertLast(@s); }
    }
}

// ---------------------------------------------------------------- on the phone
int marketAt = -1, sellAt = -1;
bool tradePage(Phone@ p, string page, float dt)
{
    if (page == "cars")
    {
        p.title("Garage"); p.head("The one you drive"); BeamClass@ t = actorById(truckId); p.row(rigName(rig), milesText(rig) + ", " + stateWord(state(rig)), "", false); if (@nearestRide() != null && canSellRig() && p.row("Sell it", "Put it on the Market. You drive the " + lower(rigName(nearestRide().r)) + " from then on", cash(worth(rig)))) { string w = keepsTruck(); int i = w == "" ? parkMine() : -1; if (i < 0) { bad(w == "" ? "You need another one to drive" : w); return true; } Sale s; s.ride = i; s.ask = worth(fleet[i].r); s.left = roll(60.f, 200.f); sales.insertLast(@s); saveSoon(); return true; }
        if (fleet.length() == 0) p.words("That's the only one you own. A dealer takes it in trade for another one, or buy a second one first and then sell it. Dealers are in Ashburn, Westfield, Northshore, Fairhaven, Southport and Redfield. More on the Market.");
        if (haulRows(p)) return true;
        if (fleet.length() > 0) p.head("Parked"); for (uint i = 0; i < fleet.length(); i++) { Ride@ q = fleet[i]; if (p.row((q.friend == "" ? "" : coopOn && q.friend == game.coopSelf() ? "Yours: " : ownerOf(q.friend) + ": ") + rigName(q.r), "Near " + DEPOT_TOWN[p.depotNear(q.at)] + ", " + formatFloat(flat(q.at, pos) / 1609.f, "", 0, 1) + " miles away", worthMark(i))) { way = vector2(q.at.x, q.at.z); hasWay = true; closeScreen(); good("Waypoint set to it"); return true; } if (!canSell(q)) continue; if (saleOf(i) < 0 && p.row("Sell it", "Put it on the Market", cash(worth(q.r)))) { Sale s; s.ride = i; s.ask = worth(q.r); s.left = roll(60.f, 200.f); sales.insertLast(@s); saveSoon(); } else if (saleOf(i) >= 0 && p.row("Take it off the Market")) { sales.removeAt(saleOf(i)); saveSoon(); } } return true;
    }
    if (page != "market") return false; p.title("Market");
    if (p.open_ >= 0 && p.open_ < int(ads.length()))
    {
        Ride@ q = ads[p.open_]; p.words(rigName(q.r), color(1, 1, 1, 1)); p.words(milesText(q.r) + "\n" + q.seller + ", " + q.town + "\n\n\"" + q.says + "\""); p.row("Price", "", cash(q.ask), false); if (p.row("Go and look at it", "Sets a waypoint")) { q.met = true; if (coopGuest) game.coopSend("T" + TB + "met" + TB + q.no); way = vector2(q.at.x, q.at.z); hasWay = true; closeScreen(); good(q.seller + " is waiting for you"); return true; }
        if (!q.haggled && p.row("\"What's your best price?\"", "You only get to ask once")) { q.haggled = true; float n = max(q.least, floor(q.ask * roll(0.86f, 0.99f) / 10.f) * 10.f); string s = n < q.ask ? "For you, " + cash(n) + "." : "It's " + cash(q.ask) + ". Come look at it."; q.ask = min(q.ask, n); phoneText(q.seller, s); } return true;
    }
    p.head("For sale near you"); if (ads.length() == 0) p.words("Nobody is selling right now."); for (uint i = 0; i < ads.length(); i++) if (p.row(rigName(ads[i].r), milesText(ads[i].r) + ", " + ads[i].town + ", " + formatFloat(flat(ads[i].at, pos) / 1609.f, "", 0, 1) + " mi", cash(ads[i].ask))) { p.open_ = i; p.scroll = p.scrollTo_ = 0.f; } p.words("Wholesale auction: every day, 8 AM to 8 PM, Redfield depot. New vehicles every two hours.", rgb(0x8d979f));
    p.head("Dealers"); for (uint i = 0; i < DEAL_POS.length(); i++) { vector3 q = dealPoint(i, vector3(21.f, 0, 0)); if (p.row(dealName(i), dealMeant(i) + ". " + DEAL_TOWN[i] + ", " + formatFloat(flat(q, pos) / 1609.f, "", 0, 1) + " miles")) { way = vector2(q.x, q.z); hasWay = true; closeScreen(); good("Waypoint set to " + dealName(i) + " in " + DEAL_TOWN[i]); return true; } }
    yardRows(p); return true;
}
int saleOf(int ride) { for (uint i = 0; i < sales.length(); i++) if (sales[i].ride == ride) return i; return -1; }
string worthMark(int i) { int s = saleOf(i); return s < 0 ? "" : "for sale"; }
void tradeNote(Phone@ p, PhoneNote@ n)
{
    if (n.act.findFirst("sale ") != 0) return; int r = parseInt(n.act.substr(5)), s = saleOf(r); if (s < 0 || sales[s].offer <= 0.f || r >= int(fleet.length()) || sales[s].who != n.from) { p.words("That's settled.", rgb(0xe0a04a)); return; }
    if (!canSell(fleet[r])) { p.words("A friend is using it right now.", rgb(0xe0a04a)); return; }
    if (p.row("Sell it", rigName(fleet[r].r), cash(sales[s].offer))) { float o = sales[s].offer; n.act = ""; soldRide(r, o); closeScreen(); good("Sold for " + cash(o) + ". They'll come and get it"); return; } if (p.row("No, thanks", "Somebody else may offer more")) { sales[s].offer = 0.f; sales[s].left = roll(80.f, 260.f); n.act = ""; }
}
