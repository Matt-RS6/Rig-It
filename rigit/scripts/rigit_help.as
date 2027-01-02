// Help on the phone: hold Backspace for a tow truck or a taxi. And the men at the gas stations, who fix trucks for parts plus labor.
// Hours are what a shop's book would say for a pickup like this one, give or take.

const float LABOR = 50.f, HELP_HOLD = 0.6f; const float MILE = 1609.344f, WINDING = 1.3f;          // roads are never straight
const vector3 BAY = vector3(14.8f, 0, 9.0f);                                                         // the middle parking space next to the shop, in the frame of the station
const array<string> HR_WHAT = {"pads", "brake", "shock", "coil", "leaf", "hub", "wheel", "engine", "head", "intake", "manifold", "starter", "radiator", "battery", "exhaust", "fuel_tank", "trans", "driveshaft", "diff", "axle", "hood", "nose", "fender", "flare", "bumper", "door", "hatch", "tailgate", "bed", "cab", "seat", "lift", "rack", "cv", "rhub", "rstrut", "trunk", "mirror", "dash", "console", "steering_wheel", "steering_column", "panel", "sway"};
const array<float> HR = {0.7f, 1.2f, 0.7f, 1.4f, 1.8f, 1.6f, 0.4f, 9.5f, 6.5f, 2.2f, 2.0f, 0.9f, 1.4f, 0.3f, 1.1f, 1.6f, 5.4f, 0.8f, 2.6f, 3.8f, 0.7f, 1.4f, 1.5f, 0.4f, 0.6f, 1.2f, 1.3f, 0.4f, 2.4f, 14.f, 0.6f, 4.5f, 2.2f, 1.4f, 1.6f, 1.2f, 0.5f, 0.3f, 3.0f, 0.4f, 0.4f, 1.0f, 0.3f, 1.2f};
const array<string> WHICH = {"front right", "front left", "rear right", "rear left"};

vector3 standAt; float standIn = 0.f;      // where to put the player once he is out of his seat
void standThere(vector3 p) { menuPinned = false; standAt = p; standIn = 0.6f; game.setPersonPosition(p); }
float helpHeld = 0.f; array<string> helpDo; array<float> helpCost;
float tripMiles(vector3 a, vector3 b) { return flat(a, b) * WINDING / MILE; }
float towCost(vector3 a, vector3 b) { return floor(45.f + 4.f * tripMiles(a, b) + 0.5f); }
float taxiCost(vector3 a, vector3 b) { return floor(4.f + 2.5f * tripMiles(a, b) + 0.5f); }
int stationNear(vector3 p) { int best = 0; float bd = 1e9f; for (uint i = 0; i < GAS_STATIONS.length(); i++) { float d = flat(GAS_STATIONS[i], p); if (d < bd) { bd = d; best = i; } } return best; }
void later(float hours) { float h = game.getHour() + hours; while (h >= 24.f) h -= 24.f; game.setHour(h); }
string hoursText(float h) { return f1(h) + (abs(h - 1.f) < 0.05f ? " hour" : " hours"); }

/// The road trip nobody wants to watch: the screen goes dark, says what is going on, and whatever has to happen happens meanwhile
float darkT = -1.f, darkLong = 2.6f; bool darkDone = true; string darkText = "", darkDo = ""; float darkCost = 0.f;
void goDark(string text, string what, float cost, float long_ = 2.6f) { darkLong = long_; darkT = 0.f; darkDone = false; darkText = text; darkDo = what; darkCost = cost; }
void darkFrame(float dt)
{
    if (darkT < 0.f) return; darkT += min(dt, 0.1f); standStill();
    if (!darkDone && darkT > 0.7f) { darkDone = true; if (darkDo.findFirst("lift") == 0) liftRide(darkDo == "lift up"); else if (darkDo.findFirst("taxi") == 0) rideTaxi(darkDo, darkCost); else if (darkDo == "tow road") towToRoad(darkCost); else if (darkDo == "hospital") wakeUp(darkCost); else if (darkDo == "show") judge(); else if (darkDo.findFirst("town ") == 0) startIn(parseInt(darkDo.substr(5))); else { int s = -1; if (darkDo != "tow home") s = int(parseInt(darkDo.substr(4))); callTow(s, darkCost); } }
    float a = darkT < 0.6f ? darkT / 0.6f : darkT > darkLong ? 1.f - (darkT - darkLong) / 0.7f : 1.f; if (darkT > darkLong + 0.7f) { darkT = -1.f; return; }
    DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_dark", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    dl.AddRectFilled(vector2(0, 0), DS, color(0.02f, 0.025f, 0.03f, clamp(a, 0.f, 1.f))); float b = clamp(a * 1.6f - 0.6f, 0.f, 1.f); txtMid(F_HEAD, 46, DS * 0.5f, color(1, 1, 1, b), darkText);
    for (int i = 0; i < 3; i++) dl.AddCircleFilled(DS * 0.5f + vector2((i - 1) * 34.f, 62.f) * U, 7.f * U, color(0.96f, 0.79f, 0.36f, b * (int(darkT * 3.f) % 3 == i ? 1.f : 0.25f))); dl.PopClipRect(); ImGui::End();
}
void helpFrame(float dt)
{
    if (standIn > 0.f) { standIn -= dt; if (@me == null) { if (flat(pos, standAt) > 1.5f) game.setPersonPosition(standAt); } else standIn = 0.6f; }
}
array<string> helpText;
void helpLine(string what, string text, float cost) { helpDo.insertLast(what); helpCost.insertLast(cost); helpText.insertLast(text); }
/// Who could come out here, and for how much: for the phone, see rigit_phone.as
void listHelp()
{
    helpDo.resize(0); helpCost.resize(0); helpText.resize(0); BeamClass@ t = actorById(truckId); vector3 home = basePark(pos), at_ = home, stand_; float yaw_; string near_; if (@t != null) at_ = basePark(t.getVehiclePosition()); nearBase(@t != null ? t.getVehiclePosition() : pos, at_, yaw_, stand_, near_);
    if (@t != null)
    {
        vector3 at = t.getVehiclePosition(); int s = stationNear(at); bool there = flat(GAS_STATIONS[s], at) < 45.f;
        vector3 road, along; float off = game.nearestLane(at, road, along); vector3 o, x, y, z; frameOf(t, o, x, y, z); if (off > 7.f || (off >= 0.f && y.y < 0.55f)) helpLine("tow road", "Tow truck, back onto the road", roadCost(off));
        if (!there) helpLine("tow " + s, "Tow truck, to the repair shop in " + stationName(s), towCost(at, GAS_STATIONS[s]));
        if (flat(at, at_) > 60.f) helpLine("tow home", "Tow truck, to your " + near_, towCost(at, at_));
    }
    if (flat(pos, home) > 150.f) helpLine("taxi home", "Taxi to your garage", taxiCost(pos, home));
    if (hasWay && flat(pos, wayPoint()) > 150.f) helpLine("taxi way", "Taxi to your waypoint", taxiCost(pos, wayPoint()));
    if (@t != null && flat(pos, t.getVehiclePosition()) > 150.f) helpLine("taxi truck", "Taxi to your truck", taxiCost(pos, t.getVehiclePosition()));
}
void helpChoice(int n)
{
    if (n < 0 || n >= int(helpDo.length())) { closeMenu(); return; } string w = helpDo[n]; float c = helpCost[n]; closeMenu(); if (w == "no") return;
    if (w.findFirst("taxi") == 0) { if (money < c) { bad("The taxi is " + cash(c) + ". You have " + cash(money)); return; } goDark("The taxi is on its way", w, c); }
    else goDark(w == "tow road" ? "The tow truck pulls you out" : "The tow truck is on its way", w, c);
}
void rideTaxi(string w, float c)
{
    BeamClass@ t = actorById(truckId); vector3 to = baseStand(pos); if (w == "taxi way") to = wayPoint(); else if (w == "taxi truck") to = fromTruck(t, vector3(1.2f, 0, 2.2f)); float far_ = tripMiles(pos, to); money -= c;
    if (@me != null) { me.setParkingBrake(true); game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); } vector3 g = to; g.y = max(0.f, game.getGroundHeight(g)) + 0.1f; if (w == "taxi way") clearWay();
    standThere(g); later(0.1f + far_ / 35.f); play("cash"); saveSoon(); good("Here we are. " + cash(c) + ", and he told you all about his knee");
}
/// A winch, some rope and a lot of head shaking: the further from the road, the more of each
float roadCost(float metres) { return min(600.f, floor(25.f + max(0.f, metres) * 0.30f + 0.5f)); }
/// Everything in and on the truck comes along
void moveTruck(BeamClass@ t, vector3 at, float yaw, float drop = 0.f)
{
    array<ItemClass@> load; array<vector3> lie; for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == carryId) continue; vector3 l = toTruck(t, things[i].getPosition()); if (l.x > 0.6f && l.x < 6.5f && abs(l.z) < 0.95f && l.y > 0.45f && l.y < 2.4f) { load.insertLast(things[i]); lie.insertLast(l); } }
    at.y = max(0.f, game.getGroundHeight(at)); t.carryTo(at + vector3(0, 1.05f + drop, 0), quaternion(radian(yaw * 0.0174533f), vector3(0, 1, 0))); t.setParkingBrake(true); lastPosOk = false;
    for (uint i = 0; i < load.length(); i++) load[i].carryTo(fromTruck(t, lie[i]) + vector3(0, 0.04f, 0), quaternion(radian(yaw * 0.0174533f), vector3(0, 1, 0)));
}
void unhitch(BeamClass@ t) { dropHaul(t); t.setHookGroupLocked(BAR, false); t.setHookGroupLocked(PLATE, false); }
void towToRoad(float cost)
{
    BeamClass@ t = actorById(truckId); if (@t == null) return; vector3 road, along; if (game.nearestLane(t.getVehiclePosition(), road, along) < 0.f) return; float paid = min(money, cost); money -= paid; bool seated = @me != null; unhitch(t); untieCar(t);
    moveTruck(t, road, atan2(along.z, -along.x) * 57.29578f); if (!seated) { vector3 stand = road + vector3(-along.z, 0, along.x) * 3.2f; stand.y = max(0.f, game.getGroundHeight(stand)) + 0.15f; standThere(stand); vector3 look = road + along * 4.f - stand; game.setPersonRotation(radian(atan2(look.z, look.x))); }
    game.sendCar("tow", road + along * 11.f); later(0.4f); play("cash"); saveSoon(); if (paid < cost) say("He took the " + cash(paid) + " you had and called it even", 5.f); else good("Back on the road for " + cash(cost) + ". He's already on his way to the next one");
}
/// The truck goes as it is, dents and all, with what lies in the bed
void callTow(int station, float cost)
{
    BeamClass@ t = actorById(truckId); if (@t == null) return; float paid = min(money, cost); money -= paid; vector3 from = t.getVehiclePosition();
    if (job.type != J_NONE) { bool f = job.first; failJob(f ? "Towed. The customer will wait" : "Towed, and the job is lost"); }
    unhitch(t); untieCar(t); if (@me != null) game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}});
    vector3 park_, stand_; float yaw_; string name_; if (station < 0 && !nearBase(from, park_, yaw_, stand_, name_)) return; float yaw = station < 0 ? yaw_ : GAS_YAW[station] + 90.f; vector3 at = station < 0 ? park_ : GAS_STATIONS[station] + yawV(GAS_YAW[station], BAY.x, BAY.z);
    moveTruck(t, at, yaw);
    if (station < 0 && fuelIn(t) < 3.f) setFuel(t, 3.f);
    vector3 stand = station < 0 ? stand_ : GAS_STATIONS[station] + yawV(GAS_YAW[station], 11.8f, 2.6f); stand.y = max(0.f, game.getGroundHeight(stand)) + 0.15f; standThere(stand); vector3 look = at - stand; game.setPersonRotation(radian(atan2(look.z, look.x)));
    later(0.6f + tripMiles(from, at) / 30.f); play("cash"); saveSoon();
    if (paid < cost) say("He took the " + cash(paid) + " you had and called it even", 5.f); else good(station < 0 ? "Home again. The tow driver said nothing, but you could tell" : "Towed to " + stationName(station) + ". Ask for repairs at the counter in the shop");
}

// ---------------------------------------------------------------- the repair shop at the counter

class Fix { string what; int kind = 0, arg = 0; float hours = 0.f, parts = 0.f; float cost() const { return floor(parts + hours * LABOR + 0.5f); } }      // kind: 0 body, 1 a part, 2 a wheel that is missing, 3 air, 4 a fluid
array<Fix@> fixes; int fixAt = -1;
float bookHours(string slot) { for (uint i = 0; i < HR_WHAT.length(); i++) if (slot.findFirst(HR_WHAT[i]) == 0) return HR[i]; return 1.f; }
void addFix(string what, int kind, int arg, float hours, float parts) { Fix f; f.what = what; f.kind = kind; f.arg = arg; f.hours = hours; f.parts = parts; fixes.insertLast(@f); }
/// What it takes to get the body straight. null = it is
Fix@ bodyFix(BeamClass@ t)
{
    float bent = 0.f, worst = 0.f; int where = 0; for (int i = 0; i < 3; i++) { float b = t.getBent(i); if (b > worst) { worst = b; where = i; } if (b > 0.01f) bent += min(1.f, b * 3.f); } if (bent <= 0.f) return null;
    Fix f; f.what = "Straighten the body, mostly the " + (where == 0 ? "front" : where == 1 ? "middle" : "back"); f.hours = 1.f + floor(bent * 24.f + 0.5f) * 0.5f; f.parts = floor(40.f + bent * 420.f); return f;
}
/// The body work at Calder Graphics: it stays in the bay, nobody has to get out
void bodyWork(BeamClass@ t)
{
    Fix@ f = bodyFix(t); if (@f == null) return; float c = f.cost(); if (money < c) { bad("That's " + cash(c) + ". You have " + cash(money)); return; }
    money -= c; for (int n = 0; n < 24; n++) { bool done = true; for (int i = 0; i < 3; i++) if (t.getBent(i) > 0.004f) { t.pullStraight(i, 0.6f); done = false; } if (done) break; }
    later(f.hours * 0.5f); play("cash"); play("clang", t.getVehiclePosition(), 0.6f); saveSoon(); good(cash(c) + ". Straight as the day it was built, " + hoursText(f.hours) + " of work");
}
/// Everything a mechanic would write down about your truck
void lookOver(BeamClass@ t)
{
    fixes.resize(0); Rig@ r = rig; Fix@ b_ = bodyFix(t); if (@b_ != null) fixes.insertLast(b_);
    for (int i = 0; i < 4; i++)
    {
        int w = S_WHEEL[i]; string c = WHICH[i];
        if (!r.has(w)) { string k = "wheel"; for (int j = 0; j < 4; j++) if (r.has(S_WHEEL[j])) k = r.kind[S_WHEEL[j]]; addFix("New wheel, " + c, 2, i, bookHours("wheel"), kindCost(k)); continue; }
        if (isWheel(r.kind[w]) && r.cond[w] < 0.35f) addFix("New tire, " + c, 1, w, 0.5f, kindCost(tireOf(r.kind[w])));
        else if (isWheel(r.kind[w]) && (holed(r.psi[i]) || psiOf(r.psi[i]) < 27.f)) addFix((holed(r.psi[i]) ? "Patch and air, " : "Air, ") + c, 3, i, holed(r.psi[i]) ? 0.3f : 0.1f, holed(r.psi[i]) ? 4.f : 0.f);
    }
    for (uint i = 0; i < NS; i++)
    {
        if (S_WHEEL.find(i) >= 0) continue; bool pad = SL_ID[i].findFirst("pads") == 0;
        if (pad && !r.has(i)) { addFix("New " + lower(slTitle(r, i)), 1, i, bookHours("pads"), kindCost("pads")); continue; }
        if (r.has(i) && r.cond[i] < 0.5f) addFix("New " + lower(slTitle(r, i)), 1, i, bookHours(SL_ID[i]), kindCost(r.kind[i]));
    }
    if (r.has(S_ENGINE))
    {
        if (r.oilLife < 0.4f || fluidIn(r, F_OIL) < fluidCap(r, F_OIL) * 0.7f) addFix("Oil change", 4, F_OIL, 0.5f, 18.f);
        if (r.has(S_RADIATOR) && fluidIn(r, F_WATER) < fluidCap(r, F_WATER) * 0.7f) addFix("Fill up the coolant", 4, F_WATER, 0.3f, 12.f);
        if (r.has(S_TRANS) && fluidIn(r, F_TRANS) < fluidCap(r, F_TRANS) * 0.7f) addFix("Transmission fluid", 4, F_TRANS, 0.7f, 16.f);
    }
}
bool truckAtShop(vector3 shop) { BeamClass@ t = actorById(truckId); return @t != null && hasFrame(t) && flat(t.getVehiclePosition(), shop) < 45.f; }
void openRepairs()
{
    BeamClass@ t = actorById(truckId); if (@t == null) { closeMenu(); return; } lookOver(t); openMenu("repairs", "REPAIRS");
    if (fixes.length() == 0) { menuNote = "\"Nothing wrong with it that I can find. Runs better than mine.\""; menuLine("Good to know"); return; }
    float h = 0.f, c = 0.f; for (uint i = 0; i < fixes.length(); i++) { h += fixes[i].hours; c += fixes[i].cost(); }
    menuNote = "\"Here's what I'd do.\" Parts, and labor at " + cash(LABOR) + " an hour."; menuLine("All of it, " + hoursText(h), cash(c));
    for (uint i = 0; i < fixes.length() && i < 11; i++) menuLine(fixes[i].what + ", " + f1(fixes[i].hours) + " h", cash(fixes[i].cost()));
    menuLine("Not today");
}
void repairChoice(int n)
{
    int many = int(fixes.length()), shown_ = min(many, 11); if (many == 0 || n < 0 || n > shown_) { closeMenu(); return; }
    float h = 0.f, c = 0.f; bool whole = false; array<Fix@> todo; if (n == 0) todo = fixes; else todo.insertLast(fixes[n - 1]);
    for (uint i = 0; i < todo.length(); i++) { h += todo[i].hours; c += todo[i].cost(); }
    if (money < c) { bad("That's " + cash(c) + ". You have " + cash(money)); return; }
    BeamClass@ t = actorById(truckId); if (@t == null) { closeMenu(); return; } money -= c; Rig@ r = rig;
    for (uint i = 0; i < todo.length(); i++)
    {
        Fix@ f = todo[i];
        if (f.kind == 0) whole = true;
        else if (f.kind == 1) { if (!r.has(f.arg)) r.set(f.arg, "pads", 1.f); else r.cond[f.arg] = 1.f; int w = S_WHEEL.find(f.arg); if (w >= 0) r.psi[w] = PSI_GOOD; if (f.arg == S_ENGINE) r.eKm = 0.f; }
        else if (f.kind == 2) { string k = "wheel"; for (int j = 0; j < 4; j++) if (r.has(S_WHEEL[j])) k = r.kind[S_WHEEL[j]]; r.set(S_WHEEL[f.arg], k, 1.f); r.psi[f.arg] = PSI_GOOD; whole = true; }
        else if (f.kind == 3) r.psi[f.arg] = PSI_GOOD;
        else { setFluid(r, f.arg, fluidCap(r, f.arg)); if (f.arg == F_OIL) { r.oilLife = 1.f; if (r.has(S_OILF)) r.cond[S_OILF] = 1.f; } }
    }
    if (whole) { vector3 at = fromTruck(t, vector3(0, -r.rideUp(), 0)); at.y = max(0.f, game.getGroundHeight(at)); @t = freshTruck(at, truckYaw(t)); if (@t == null) return; } else @t = refit(r);
    applyRig(r, t); blockStart(r, t); later(h * 0.5f); play("cash"); saveSoon(); lookOver(t);      // two men on it
    good(cash(c) + ". Done, " + hoursText(h) + " of work and he only swore twice"); if (fixes.length() > 0) openRepairs(); else closeMenu();
}
