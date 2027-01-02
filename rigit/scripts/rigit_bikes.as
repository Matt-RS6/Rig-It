// Rig It: two wheels. What a bike is, where yours stand, riding one. What keeps it upright is in the engine, RigItBike.cpp. Included by rigit_list_home.as.
//
// A bike is a list of parts, like a truck, but every kind of bike has places of its own. The tables are in rigit_bike_data.as (BS_ places, BK_ parts), made by
// tools/bike/export.py from catalogue_bike.py. Places on it are in the coordinates of its file: x back from the front axle, y up from the ground, z to its left.
//   rigit_bike_work.as   with the wrench: taking it apart and putting it together      rigit_bike_shop.as   buying, selling, ordering parts, the page on the phone
//   rigit_bike_coop.as   what the others hear of it
const float BIKE_FROM = 260.f, OIL_LASTS = 60.f;            // liters of gas that one tank of two-stroke oil goes with

class Bike
{
    int kind = 0, key = 0, id = -1; vector3 at; float yaw = 0.f; string friend = ""; bool paid = false;         // at: the ground under the front axle
    array<string> part; array<float> cond; array<color> paint;                                                  // by place, "" = nothing there
    float dirt = 0.f, fuel = 3.f, oil = 1.f; double odo = 0.0; bool stand = false, lying = false; array<string> boxed;
    int onTrailer = 0; float sx = 0.f, sz = 0.f; bool tied = false;                                             // the number of the trailer it stands on, where, strapped down: rigit_bike_haul.as
    float again = 0.f, was = -1.f, temp = 0.f, slow = 0.f, told = 0.f; bool fWas = false, bars = true, rode = false;           // of the moment, never saved
    Bike(int k = 0) { kind = k; part.resize(BS_ID.length()); cond.resize(BS_ID.length()); paint.resize(BS_ID.length()); for (uint i = 0; i < part.length(); i++) cond[i] = 1.f; }
    BeamClass@ it() const { return id < 0 ? null : actorById(id); }
    bool mine(int s) const { return BS_BIKE[s] == kind; }
    string on(string s) const { int i = bikeSlot(kind, s); return i < 0 ? "" : part[i]; }
    float condOf(string s) const { int i = bikeSlot(kind, s); return i < 0 || part[i] == "" ? 0.f : cond[i]; }
    void wear(string s, float by) { int i = bikeSlot(kind, s); if (i >= 0 && part[i] != "") cond[i] = clamp(cond[i] - by, 0.f, 1.f); }
    void stock(color c) { array<bool> had(BS_ID.length(), false); for (uint k = 0; k < BK_ID.length(); k++) { int s = BK_SLOT[k]; paint[s] = c; if (had[s] || !mine(s) || BS_ID[s] == "box" || BS_ID[s] == "basket") continue; had[s] = true; part[s] = BK_ID[k]; cond[s] = 1.f; } }
    string config() const { string c = "bike"; for (uint i = 0; i < part.length(); i++) if (part[i] != "") c += "+" + BS_ID[i] + "+" + part[i]; return c + (tied ? "+tied" : ""); }
    /// A number of the parts that are on it, multiplied or added up
    float num_(string n, float none, bool add = false) const { float v = none; for (uint i = 0; i < part.length(); i++) if (part[i] != "") { float q = bikeNum(part[i], n, add ? 0.f : 1.f); v = add ? v + q : v * q; } return v; }
    /// The smallest: what lets the least through
    float flow() const { float v = 9.f; for (uint i = 0; i < part.length(); i++) if (part[i] != "") v = min(v, bikeNum(part[i], "flow", 9.f)); return v; }
    float condAll() const { float a = 0.f, n = 0.f; for (uint i = 0; i < part.length(); i++) if (mine(i) && part[i] != "") { float w = BK_COST[bikeKind(part[i])]; a += cond[i] * w; n += w; } return n > 0.f ? a / n : 0.f; }
}
array<Bike@> bikes; Bikes@ theBikes = null; Bike@ onBike = null;      // onBike: the one you ride
dictionary bikeNo_;
int bikeKind(string k) { if (bikeNo_.isEmpty()) for (uint i = 0; i < BK_ID.length(); i++) bikeNo_.set(BK_ID[i], int(i)); int n = -1; return bikeNo_.get(k, n) ? n : -1; }
int bikeSlot(int bike, string s) { for (uint i = 0; i < BS_ID.length(); i++) if (BS_BIKE[i] == bike && BS_ID[i] == s) return i; return -1; }
float textNum(string text, string n, float none) { array<string>@ a = text.split(" "); for (uint i = 0; i < a.length(); i++) if (a[i].findFirst(n + "=") == 0) return float(parseFloat(a[i].substr(n.length() + 1))); return none; }
float bikeNum(string part, string n, float none) { int k = bikeKind(part); return k < 0 || BK_NUM[k] == "" ? none : textNum(BK_NUM[k], n, none); }
Bike@ bikeOf(BeamClass@ t) { if (@t != null) for (uint i = 0; i < bikes.length(); i++) if (bikes[i].id == t.getInstanceId()) return bikes[i]; return null; }
bool isBikeFile(BeamClass@ t) { return isKind(t, "rigit_bike_"); }

// ---- places on it
void bikeFrame(BeamClass@ t, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z) { o = nodeAt(t, "fr_A3Rd"); x = (nodeAt(t, "fr_A5Rd") - o).normalisedCopy(); z = (nodeAt(t, "fr_A3Ld") - o).normalisedCopy(); y = cross(z, x).normalisedCopy(); z = cross(x, y); vector3 a(0.9987f, 0.0499f, 0); vector3 X = x * a.x - y * a.y; y = x * a.y + y * a.x; x = X; o = o - x * 0.40f - y * 0.25f + z * 0.10f; }
vector3 fromBike(BeamClass@ t, vector3 l) { vector3 o, x, y, z; bikeFrame(t, o, x, y, z); return o + x * l.x + y * l.y + z * l.z; }
float bikeYaw(BeamClass@ t) { vector3 d = nodeAt(t, "fr_A5Rd") - nodeAt(t, "fr_A3Rd"); return atan2(-d.z, d.x) * 57.29578f; }

// ---- what runs and what doesn't
/// Why the engine can't run, "" if it can
string bikeProblem(const Bike@ b)
{
    const array<string> M = {"piston", "cylinder", "head", "carb"}; for (uint i = 0; i < M.length(); i++) if (b.on(M[i]) == "") return "No " + lower(BS_TITLE[bikeSlot(b.kind, M[i])]) + " in it";
    if (b.condOf("piston") < 0.03f) return "The engine is seized. It needs a piston and rings"; return "";
}
bool bikeElectric(const Bike@ b) { return b.on("battery") != "" && b.condOf("battery") > 0.05f && b.on("starter") != ""; }
bool bikeKick(const Bike@ b) { return b.on("belt_cover") != ""; }
/// Why you can't ride off on it, "" if you can
string bikeStays(const Bike@ b) { return b.onTrailer != 0 ? "It stands on the trailer" : b.lying ? "It lies on its side" : b.stand ? "It's up on the stand" : b.on("bars") == "" ? "No handlebars on it" : b.on("seat") == "" ? "No seat on it" : b.on("wheel_F") == "" || b.on("wheel_R") == "" ? "A wheel is missing" : ""; }
/// Everything that depends on the parts
void bikeApply(Bike@ b, BeamClass@ t)
{
    for (uint i = 0; i < BS_ID.length(); i++) if (b.part[i] != "") bikePaint(b, t, i); t.setOdometer(b.odo / 1.609344); t.setDoorsLocked(bikeStays(b) != "");
    int h = bikeKind(b.on("bars")); if (h >= 0) { t.setBikeHands(BK_HANDS[h]); t.setBikeSit(vector3(0.86f, b.on("seat") == "sk_seat_flat" ? 0.785f : 0.825f, 0), vector3(0.47f, 0.385f, 0.115f), BK_HANDS[h].y < -0.02f ? 0.34f : BK_HANDS[h].y > 0.02f ? 0.07f : 0.12f, 0.10f); }
    for (int w = 0; w < t.getWheelCount(); w++) { string s = flat(t.getWheelCentre(w), nodeAt(t, "fw_L")) < flat(t.getWheelCentre(w), nodeAt(t, "rw_L")) ? "wheel_F" : "wheel_R"; t.setWheelCondition(w, 0.55f + 0.45f * b.condOf(s), 1.f); }
    float firm = bikeNum(b.on("shock"), "firm", 1.f) * (b.on("shock") == "" ? 0.35f : 0.7f + 0.3f * b.condOf("shock")), damp = b.on("shock") == "" ? 0.1f : bikeNum(b.on("shock"), "firm", 1.f) * (0.25f + 0.75f * b.condOf("shock")); t.setSpringCondition("rw_L", "sh_L", firm, damp); t.setSpringCondition("rw_R", "sh_R", firm, damp);
    t.setBikeTires(0.52f * min(bikeNum(b.on("wheel_F"), "grip", 1.f), bikeNum(b.on("wheel_R"), "grip", 1.f)));
    EngineClass@ e = t.getEngine(); if (@e == null) return; if (abs(e.getFuelCapacity() - BIKE_TANK[b.kind]) > 0.01f) { float had = min(e.getFuel(), BIKE_TANK[b.kind]); e.setFuelCapacity(BIKE_TANK[b.kind]); e.setFuel(had); } string no = bikeProblem(b); t.setStartBlocked(no != ""); e.setStarterOff(!bikeElectric(b)); if (no != "" && e.isRunning()) e.switchOff();
    // the top end, the lungs and the pipe together. Whatever lets the least through holds all of it back
    float want = b.num_("gain", 1.f), low = b.num_("low", 1.f), rpm = b.num_("rpm", 0.f, true), pipe = b.on("exhaust") == "" ? 0.72f : 1.f, top = min(want, b.flow()), rings = 0.55f + 0.45f * min(1.f, b.condOf("piston") * 1.35f);
    if (b.on("carb") == "sk_carb21" && want < 1.5f) low *= 0.9f; if (b.on("exhaust") == "") rpm -= 900.f; e.setTune(low * rings * pipe, top * rings * pipe, rpm, 1.f);
    float hold = b.on("rollers") == "" ? 5200.f : bikeNum(b.on("rollers"), "hold", 6800.f), bite = bikeNum(b.on("clutch"), "bite", 2900.f), fin = bikeNum(b.on("gears"), "final", 1.f), L = textNum(BIKE_MOTOR[b.kind], "low", 33.f), sp = textNum(BIKE_MOTOR[b.kind], "spread", 2.75f) * bikeNum(b.on("variator"), "spread", 1.f);
    e.setVariator(hold - 1600.f, hold, L * fin, L * fin / sp, bite, bite + 1100.f); bool drives = b.on("belt") != "" && b.on("variator") != "" && b.on("clutch") != "" && b.on("gears") != ""; e.setBeltHealth(drives ? b.condOf("belt") : 0.f);
}
void bikePaint(Bike@ b, BeamClass@ t, int s)
{
    int k = bikeKind(b.part[s]); if (k < 0) return; array<string>@ m = BK_MESH[k].split(" "); for (uint i = 0; i < m.length(); i++) t.setPartPaint("bike_" + BIKE_ID[b.kind] + "_" + m[i] + ".mesh", b.paint[s], color(0.60f, 0.61f, 0.60f, 1), b.dirt);
}
/// After a part came off or went on
void bikeRefit(Bike@ b, string fresh = "")
{
    BeamClass@ t = b.it(); if (@t == null) return; BeamClass@ n = game.rebuildRig(b.id, b.config(), fresh); if (@n == null) { game.log("[RigIt] bike: can't rebuild " + b.config()); return; } b.id = n.getInstanceId(); @actors = game.getAllTrucks(); @me = game.getCurrentTruck(); bikeApply(b, n); theBikeNet.put(b);
}

// ---- in the world while you are near
void bikeKeep(Bike@ b, BeamClass@ t) { b.at = fromBike(t, vector3(0, 0, 0)); b.at.y = floorFor(b.at); b.yaw = bikeYaw(t); if (!bikeOurs(b)) return; EngineClass@ e = t.getEngine(); if (@e != null) b.fuel = e.getFuel(); if (b.onTrailer == 0) { b.lying = t.isBikeDown(); b.stand = t.isBikeHeld(); } }
bool bikeWake(Bike@ b)
{
    if (b.id >= 0) return true; if (b.onTrailer != 0) { Haul@ h = haulOfKey(b.onTrailer); if (@h == null) { b.onTrailer = 0; b.tied = false; } else if (@h.it() == null) { b.again = now + 0.5f; return false; } else b.at = fromHaul(h.it(), vector3(b.sx, TRL_LO[h.kind].y + 1.5f, b.sz)); } vector3 p = b.at; p.y = floorFor(p) + 0.01f; BeamClass@ t = game.spawnRig("rigit_bike_" + BIKE_ID[b.kind] + ".truck", p, b.yaw, b.config()); if (@t == null) { b.again = now + 6.f; game.log("[RigIt] bike " + b.key + " can't be put at " + spot(p)); return false; }
    b.id = t.getInstanceId(); @actors = game.getAllTrucks(); EngineClass@ e = t.getEngine(); if (@e != null) { if (e.isRunning()) e.switchOff(); e.setFuelCapacity(BIKE_TANK[b.kind]); e.setFuel(b.fuel); } bikeApply(b, t); if (b.onTrailer != 0) { Haul@ h = haulOfKey(b.onTrailer); t.setRide(h.id, vector3(b.sx, TRL_LO[h.kind].y, b.sz), 0.f, 0.f); } else if (b.stand) t.setBikeHeld(true); else if (b.lying) t.dropBike(); b.was = -1.f; theBikeNet.put(b); return true;
}
void bikeDoze(Bike@ b) { BeamClass@ t = b.it(); if (@t != null) { bikeKeep(b, t); removeActor(b.id); } b.id = -1; }
int bikeKey() { int k = 500 + game.coopMe() % 60 * 1000; while (true) { bool used = false; for (uint i = 0; i < bikes.length(); i++) if (bikes[i].key == k) used = true; if (!used) return k; k++; } return k; }
Bike@ newBike(int kind, color c, vector3 at, float yaw) { Bike b(kind); b.stock(c); b.key = bikeKey(); b.at = at; b.yaw = yaw; b.friend = mySelf(); b.paid = coopGuest; bikes.insertLast(b); bikeWake(b); return b; }
void loseBike(Bike@ b) { if (@b.it() != null) removeActor(b.id); int i = bikes.findByRef(b); if (i >= 0) bikes.removeAt(i); }
string bikeText(Bike@ b)
{
    string s = BIKE_ID[b.kind] + ";" + b.key + ";" + spot(b.at) + ";" + num(b.yaw) + ";" + (b.friend == "" ? "-" : b.friend) + ";" + (b.paid ? 1 : 0) + ";" + num(b.fuel) + " " + num(b.oil) + " " + num(b.dirt) + " " + formatFloat(b.odo, "", 0, 2) + " " + (b.stand ? 1 : 0) + " " + (b.lying ? 1 : 0) + " " + b.onTrailer + " " + num(b.sx) + " " + num(b.sz) + " " + (b.tied ? 1 : 0) + ";";
    for (uint i = 0; i < BS_ID.length(); i++) if (b.mine(i)) s += BS_ID[i] + "=" + (b.part[i] == "" ? "-" : b.part[i]) + "=" + num(b.cond[i]) + "=" + num(b.paint[i].r) + "," + num(b.paint[i].g) + "," + num(b.paint[i].b) + "/"; s += ";"; for (uint i = 0; i < b.boxed.length(); i++) s += (i > 0 ? "/" : "") + boxCode(b.boxed[i]); return s;
}
Bike@ bikeFrom(string s)
{
    array<string>@ f = s.split(";"); if (f.length() < 9) return null; int k = BIKE_ID.find(f[0]); if (k < 0) return null; Bike b(k); b.key = parseInt(f[1]); b.at = unSpot(f[2]); b.yaw = float(parseFloat(f[3])); b.friend = f[4] == "-" ? "" : f[4]; b.paid = f[5] == "1";
    array<string>@ q = f[6].split(" "); if (q.length() > 5) { b.fuel = float(parseFloat(q[0])); b.oil = float(parseFloat(q[1])); b.dirt = float(parseFloat(q[2])); b.odo = parseFloat(q[3]); b.stand = q[4] == "1"; b.lying = q[5] == "1"; } if (q.length() > 9) { b.onTrailer = parseInt(q[6]); b.sx = float(parseFloat(q[7])); b.sz = float(parseFloat(q[8])); b.tied = q[9] == "1"; }
    array<string>@ p = f[7].split("/"); for (uint i = 0; i < p.length(); i++) { array<string>@ g = p[i].split("="); if (g.length() < 4) continue; int n = bikeSlot(k, g[0]); if (n < 0) continue; b.part[n] = bikeKind(g[1]) >= 0 && BK_SLOT[bikeKind(g[1])] == n ? g[1] : ""; b.cond[n] = float(parseFloat(g[2])); b.paint[n] = unColor(g[3]); }
    array<string>@ x = f[8].split("/"); for (uint i = 0; i < x.length(); i++) if (x[i] != "") b.boxed.insertLast(boxPlain(x[i])); return b;
}

class Bikes : Feature
{
    BikeWork work; BikeShop shop; float tick = 0.f; bool kWas = false;
    Bikes() { id = "bikes"; @theBikes = this; }
    int keptFor() override { return 2; }
    void begin() override { phoneAdd("bikes", "Two wheels", 0x1f5f9e); }
    void leave() override { bikes.resize(0); @onBike = null; work.leave(); shop.leave(); }
    void frame(float dt) override
    {
        @onBike = @me == null ? null : bikeOf(me); tick -= dt;
        if (tick <= 0.f)
        {
            tick = 0.4f; Bike@ next = null; float best = BIKE_FROM;
            for (uint i = 0; i < bikes.length(); i++) { Bike@ b = bikes[i]; BeamClass@ t = b.it(); if (b.id >= 0 && @t == null) b.id = -1; if (@t != null) { bikeKeep(b, t); if (b.slow > 0.f) b.slow -= 0.4f; if (flat(b.at, pos) > BIKE_FROM + 60.f && b !is onBike) bikeDoze(b); } else if (now >= b.again) { float d = flat(b.at, pos); if (d < best) { best = d; @next = b; } } }
            if (@next != null) bikeWake(next);
        }
        for (uint i = 0; i < bikes.length(); i++) { BeamClass@ t = bikes[i].it(); if (@t != null && bikeOurs(bikes[i])) run(bikes[i], t, dt); }
        work.frame(dt);
    }
    /// What the engine and the road take out of it
    void run(Bike@ b, BeamClass@ t, float dt)
    {
        bool on_ = b is onBike; if (on_ != b.rode || (!on_ && !t.getParkingBrake())) { b.rode = on_; if (t.getParkingBrake() == on_) t.setParkingBrake(!on_); }      // on its stand it doesn't roll away
        EngineClass@ e = t.getEngine(); if (@e == null) return; bool running = e.isRunning(); float v = abs(t.getSpeed());
        if (b.was < 0.f) b.was = e.getFuel(); float burnt = max(0.f, b.was - e.getFuel()); b.was = e.getFuel(); b.oil = max(0.f, b.oil - burnt / OIL_LASTS); if (b.on("oil_tank") == "") b.oil = 0.f;
        float w = e.takeWearEngine(), belt = e.takeWearBelt(); e.takeWearTransmission(); e.takeWearClutch(); if (v > 0.3f) b.odo += v * dt * 0.001f;
        if (running)
        {
            float load = clamp(e.getRPM() / 9000.f, 0.f, 1.f); float bad_ = (b.oil <= 0.f ? 45.f : 1.f) * (b.on("fan_cover") == "" ? 6.f : 1.f) * (b.on("airbox") == "" ? 4.f : 1.f);
            b.temp = clamp(b.temp + dt * (load * (b.on("fan_cover") == "" ? 1.7f : 1.f) * b.num_("heat", 1.f) * (b.oil <= 0.f ? 1.6f : 1.f) - b.temp) * 0.02f, 0.f, 2.f);
            b.wear("piston", dt * 0.0000035f * (0.3f + load * load * 2.f) * bad_ * (b.temp > 1.1f ? 3.f : 1.f)); b.wear("belt", belt / bikeNum(b.on("belt"), "life", 1.f)); b.slow += dt;
            if (b.condOf("piston") < 0.03f) { e.switchOff(); bikeApply(b, t); if (b is onBike) bad("It locked up solid. The piston has melted to the cylinder"); play("drop_heavy", t.getVehiclePosition(), 0.5f); }
            if (b.on("belt") != "" && b.condOf("belt") <= 0.f && b.told != -1.f) { b.told = -1.f; bikeApply(b, t); if (b is onBike) bad("The drive belt snapped"); play("part_off", t.getVehiclePosition(), 0.8f); } else if (b.condOf("belt") > 0.f && b.told == -1.f) b.told = 0.f;
        }
        else b.temp = max(0.f, b.temp - dt * 0.004f);
        if (b.slow > 20.f) { b.slow = 0.f; bikeApply(b, t); } if (v > 1.f) { b.wear("wheel_F", v * dt * 0.00000012f); b.wear("wheel_R", v * dt * 0.0000002f); b.wear("clutch", v * dt * 0.00000003f); }
        if (b.onTrailer == 0 && t.isBikeDown() != b.lying)
        {
            b.lying = t.isBikeDown(); t.setDoorsLocked(bikeStays(b) != "");
            if (b.lying) { b.wear("mirrors", 0.15f); b.wear("side_L", 0.06f); b.wear("side_R", 0.06f); b.wear("shield", 0.05f); b.wear("bars", 0.02f); play("drop_heavy", t.getVehiclePosition(), 0.6f); if (b is onBike) fall(b, t, v); }
        }
    }
    /// It went down with you on it
    void fall(Bike@ b, BeamClass@ t, float v)
    {
        EngineClass@ e = t.getEngine(); if (@e != null && e.isRunning()) e.switchOff(); game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); if (v > 3.f) hurt(min(0.55f, (v - 2.f) * 0.020f), "You came off the bike"); else say("Down it goes", 2.f);
    }

    // ---- on it
    void ride(BeamClass@ t, float dt)
    {
        Bike@ b = onBike; EngineClass@ e = t.getEngine(); if (@b == null || @e == null) return; b.fuel = e.getFuel();
        bool f = inputs.isKeyDown(KC_F), edge = f && !b.fWas; b.fWas = f;
        if (edge && !e.isRunning() && !bikeElectric(b) && screen == SCR_NONE && menuId == "")
        {
            string no = bikeProblem(b); if (no != "") bad(no); else if (!e.hasContact()) say("Turn the key first: V", 1.5f); else if (!bikeKick(b)) bad("No starter that works, and no kick lever either"); else if (t.getSpeed() > 2.f) {} else { play("kick", t.getVehiclePosition(), 0.9f); if (e.getFuel() > 0.02f && game.rangeRandom(0.f, 1.f) < (b.temp > 0.15f ? 0.8f : 0.45f)) e.startEngine(); }
        }
        if (nearestStation(t.getVehiclePosition()) >= 0 && e.getFuel() < e.getFuelCapacity() - 0.05f)
        {
            if (t.getSpeed() > 1.f) sideHint = "Stop at the pump to fill up"; else
            {
                offId = "bikes:fuel"; offHold = 0; offText = "Hold to fill up, $" + formatFloat(FUEL_PRICE / 0.264172f, "", 0, 2) + "/gal   " + gal(e.getFuel()); if (eDown) { playLoop("fuel", t.getVehiclePosition()); if (payFuel(4.f * dt * 0.25f)) { e.addFuel(4.f * dt * 0.25f); b.was = e.getFuel(); } else { bad("Out of money"); eSpent = true; } }
            }
        }
    }
    string warning(Bike@ b, EngineClass@ e)
    {
        string no = bikeProblem(b); if (no != "") return no; if (e.getFuel() <= 0.f) return "Out of gas"; if (b.on("oil_tank") != "" && b.oil <= 0.f) return "No two-stroke oil. Every minute costs you a piston"; if (b.on("oil_tank") == "") return "No oil tank on it. Every minute costs you a piston";
        if (b.on("belt") == "" || b.condOf("belt") <= 0.f) return "No drive belt: it runs, but it goes nowhere"; if (b.on("variator") == "" || b.on("clutch") == "" || b.on("gears") == "") return "The drive isn't complete: it goes nowhere"; if (b.on("fan_cover") == "") return "No cooling shroud: it runs hot";
        if (b.oil < 0.15f) return "Two-stroke oil is low"; if (b.condOf("belt") < 0.2f) return "The drive belt is worn thin"; if (b.condOf("piston") < 0.25f) return "Worn rings: it has lost half its breath"; return "";
    }
    /// In place of the dashboard and the big round one of a truck
    void dash(BeamClass@ t)
    {
        Bike@ b = onBike; EngineClass@ e = t.getEngine(); if (@b == null || @e == null) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; bool open = true; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); ImGui::Begin("rigit_bikedash", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
        vector2 c(DS.x - 128.f * U, DS.y - 128.f * U); float R = 98.f * U, v = abs(t.getSpeed()) * 2.23694f, top = 60.f; bool lit = e.hasContact() || e.isRunning(); dl.AddCircleFilled(c, R + 8.f * U, rgb(0x0d1114, 0.82f), 56); dl.AddCircle(c, R + 8.f * U, rgb(0xffffff, 0.16f), 56, 2.f * U);
        for (int i = 0; i <= 12; i++) { vector2 d = dir(-120.f + 20.f * i); bool big = i % 2 == 0; dl.AddLine(c + d * (R - (big ? 15.f : 9.f) * U), c + d * (R - 1.f * U), rgb(0xffffff, big ? 0.9f : 0.45f), (big ? 2.4f : 1.5f) * U); if (big) txtMid(F_BOLD, 15, c + d * (R - 27.f * U), rgb(0xffffff, 0.75f), "" + i * 5); }
        vector2 n = dir(-120.f + 240.f * clamp(v / top, 0.f, 1.03f)); dl.AddLine(c + n * 40.f * U, c + n * (R - 7.f * U), rgb(0xffb03a), 3.6f * U); txtMid(F_HEAD, 42, c + vector2(0, -6) * U, C_WHITE, f0(v)); txtMid(F_BOLD, 13, c + vector2(0, 19) * U, rgb(0xffffff, 0.55f), "mph");
        float g = e.getFuelCapacity() > 0.f ? e.getFuel() / e.getFuelCapacity() : 0.f; vector2 a = c + vector2(-34, 42) * U, s = vector2(68, 6) * U; dl.AddRectFilled(a, a + s, rgb(0xffffff, 0.15f), 3 * U); dl.AddRectFilled(a, a + vector2(s.x * clamp(g, 0.f, 1.f), s.y), lit ? (g < 0.15f ? C_RED : rgb(0x7fdc86)) : rgb(0xffffff, 0.3f), 3 * U); txtMid(F_BOLD, 12, c + vector2(0, 60) * U, rgb(0xffffff, 0.55f), "GAS");
        if (lit && b.oil < 0.15f) txtMid(F_BOLD, 13, c + vector2(0, -38) * U, C_RED, "OIL"); dl.PopClipRect(); ImGui::End();
        if (panel("rigit_dash", 0.5f, 0.98f, 0.5f, 1.f, 1.1f))
        {
            ImGui::TextColored(C_DIM, "ENTER: get off   V: ignition   F: " + (bikeElectric(b) ? "starter" : "kick") + "   N: lights   M: map   U: hide all this"); string w = warning(b, e);
            if (w == "" && !e.hasContact() && !e.isRunning()) w = "V: turn the key"; else if (w == "" && !e.isRunning()) w = bikeElectric(b) ? "Ignition on. Hold F to start" : "Ignition on. F: kick it"; if (w != "") ImGui::TextColored(C_GOLD, w);
        }
        endPanel();
    }

    // ---- on foot
    void offers(BeamClass@ t) override
    {
        if (@me != null) return; if (shop.offers()) return; if (work.offers()) return;
        for (uint i = 0; i < bikes.length(); i++)
        {
            Bike@ b = bikes[i]; BeamClass@ m = b.it(); if (@m == null || (coopOn && game.coopDriver(b.key) >= 0) || flat(m.getVehiclePosition(), pos) > 2.4f || work.hits(m, vector3(-0.25f, 0, -0.34f), vector3(1.6f, 1.1f, 0.34f)) < 0.f) continue;
            if (b.lying) { if (carryId < 0) offer("bikes:raise", "Pick it up", 0.3f, 0.5f); else sideHint = "You need both hands for it"; return; }
            string no = bikeStays(b); if (sideHint == "") sideHint = (no == "" ? "ENTER: ride it" : no) + "    R: wrench"; return;
        }
    }
    Bike@ nearBike(float r = 3.2f) { Bike@ q = null; for (uint i = 0; i < bikes.length(); i++) { BeamClass@ t = bikes[i].it(); if (@t == null) continue; float d = flat(t.getVehiclePosition(), pos); if (d < r) { r = d; @q = bikes[i]; } } return q; }
    void action(string what, BeamClass@ t) override
    {
        if (what == "fuel") return; if (what == "raise") { Bike@ b = nearBike(); bikeTake(b); if (@b != null && @b.it() != null) { b.it().raiseBike(); play("part_on", pos, 0.4f); b.lying = false; b.it().setDoorsLocked(bikeStays(b) != ""); } return; }
        if (!shop.action(what)) work.action(what);
    }
    void menu(int line) override { shop.menu(line); }
    void draw(float dt) override { work.draw(); }
    void save(LocalStorageClass@ d) override { if (coopGuest) return; d.setInt("bikes_n", bikes.length()); for (uint i = 0; i < bikes.length(); i++) { BeamClass@ t = bikes[i].it(); if (@t != null) bikeKeep(bikes[i], t); d.setString("bikes_" + i, bikeText(bikes[i])); } }
    void load(LocalStorageClass@ d) override { bikes.resize(0); @onBike = null; if (!d.exists("bikes_n")) return; int n = min(60, d.getInt("bikes_n")); for (int i = 0; i < n; i++) { Bike@ b = bikeFrom(d.getString("bikes_" + i)); if (@b != null) bikes.insertLast(b); } }
}
