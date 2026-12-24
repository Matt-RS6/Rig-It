// Rig It: the police, and what else goes on in the streets. Included by rigit_game.as.
//   A patrol car watches the road now and then. Too fast past it, and it comes after you until you stop, or until it has lost sight of you.
//   Ambulances and fire trucks pass, others get pulled over, sometimes two cars have met the hard way. More of it on the rough side of Harbor City, and at night.
//   The cars are driven by the engine: source/main/gameplay/TrafficUnits.cpp.

/// Which neighborhood of Harbor City this is, -1 = somewhere else
int hoodAt(vector3 p)
{
    float u = p.x / WORLD, v = p.z / WORLD; if (u < 0.695f || u > 0.925f || v < 0.375f || v > 0.672f) return -1;
    int b = -1; float best = 1e9f; for (uint i = 0; i < HOOD.length(); i++) { float x = HOOD_U[i] - u, z = HOOD_V[i] - v, d = x * x + z * z; if (d < best) { best = d; b = i; } } return b;
}
int townAt(vector3 p) { for (uint i = 1; i < TOWN.length(); i++) if (flat(p, vector3(TOWN_U[i] * WORLD, 0, TOWN_V[i] * WORLD)) < (i == 1 ? 1500.f : 720.f)) return i; return -1; }
float roughAt(vector3 p) { int h = hoodAt(p); return h >= 0 ? HOOD_ROUGH[h] : townAt(p) >= 0 ? 0.15f : 0.05f; }
bool isLate() { float h = game.getHour(); return h > 20.5f || h < 5.f; }
/// The name of this place, "" out in the country
string placeName(vector3 p)
{
    int h = hoodAt(p); if (h >= 0) return HOOD[h]; int t = townAt(p); if (t >= 0) return TOWN[t];
    float x = (p.x / WORLD - 0.768f) / 0.070f, z = (p.z / WORLD - 0.338f) / 0.072f; if (x * x + z * z < 1.f) return "Cascades State Forest"; return "";
}

// ---------------------------------------------------------------- the one after you
const int PO_NONE = 0, PO_WATCH = 1, PO_CHASE = 2, PO_STOP = 3; int poState = PO_NONE, copId = -1, copMan = -1, backId = -1; float poT = 0.f, poNext = 45.f, poLost = 0.f, poStill = 0.f, poOver = 0.f, poLimit = 0.f, poHeat = 0.f, poRun = 0.f; string poWhy = ""; bool poFled = false; array<int> unitsOff;
float ticketFor() { float f = (poWhy == "" ? 75.f + 6.f * poOver : 250.f) + (poFled ? 400.f : 0.f); return float(int(f / 5.f) * 5); }
string copLook() { array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0; int s = int(now) % 97; k[LK_SKIN] = s % 6; k[LK_HAIR] = 1 + s % 3; k[LK_HAIRC] = s % 4; k[LK_BEARD] = s % 3 == 0 ? 1 : 0; k[LK_TOP] = 4; k[LK_TOPC] = 11; k[LK_LEGS] = 2; k[LK_LEGSC] = 10; k[LK_SHOES] = 0; k[LK_SHOESC] = 17; k[LK_HAT] = 6; k[LK_HATC] = 10; return lookText(k); }
void resetPolice() { poState = PO_NONE; copId = copMan = backId = -1; poNext = 45.f; poHeat = 0.f; unitsOff.resize(0); evs.resize(0); evNext = 60.f; lastPlace = ""; placeT = 0.f; }
/// It goes about its business until nobody sees it any more
void unitLeaves(int id) { if (id < 0) return; game.lightUnit(id, 0); game.orderUnit(id, 3, vector3(0, 0, 0), 40.f); unitsOff.insertLast(id); }
void copLeaves() { if (copMan >= 0) { letGo(copMan); game.posePerson(copMan, -1); vector3 a = game.unitAt(copId); game.directPerson(copMan, 1, a, 1.8f); game.removePerson(copMan); goingAway.resize(goingAway.length() - 1); copMan = -1; } unitLeaves(copId); unitLeaves(backId); copId = backId = -1; poState = PO_NONE; poNext = 90.f + game.rangeRandom(0.f, 120.f); }
/// Somewhere on the road ahead (or behind), a little to the right of it. dist: metres, along the way you look
bool roadside(float dist, float side, vector3 &out at, vector3 &out along, float aim = 0.f)
{
    vector3 d = fwd; if (@me != null) d = me.getNodeVelocity(0); d.y = 0; if (@me != null && d.length() < 3.f) { d = fwd; if (hasFrame(me)) d = fromTruck(me, vector3(0, 0, 0)) - fromTruck(me, vector3(4.f, 0, 0)); d.y = 0; } d.normalise(); { vector3 n, l; float o = game.nearestLane(pos, n, l); if (o >= 0.f && o < 25.f && abs(l.dotProduct(d)) > 0.4f) { if (l.dotProduct(d) < 0.f) l = l * -1.f; d = l; } } float a = aim * 0.0174533f; d = vector3(d.x * cos(a) - d.z * sin(a), 0, d.x * sin(a) + d.z * cos(a));
    vector3 w, u; float off; if (dist < 0.f) { d = d * -1.f; dist = -dist; }
    if (aim == 0.f)                                                      // along the road, whichever way it bends
    {
        vector3 p = pos; for (float left = dist; left > 0.f; left -= 30.f) { off = game.nearestLane(p + d * min(30.f, left), w, u); if (off < 0.f || off > 24.f) return false; if (u.dotProduct(d) < 0.f) u = u * -1.f; d = u; p = w; }
        if (flat(w, pos) < dist * 0.4f) return false; off = game.nearestLane(w + vector3(-d.z, 0, d.x) * 1.5f, w, u); vector3 r(-u.z, 0, u.x); at = w + r * side; along = u; at.y = game.getSurfaceHeight(vector3(at.x, w.y + 2.f, at.z)); return abs(at.y - w.y) < 1.6f;
    }
    off = game.nearestLane(pos + d * dist, w, u); if (off < 0.f || off > 120.f || flat(w, pos) < dist * 0.6f) return false; vector3 r(-u.z, 0, u.x); at = w + r * side; along = u; at.y = game.getSurfaceHeight(vector3(at.x, w.y + 2.f, at.z)); return abs(at.y - w.y) < 1.6f;
}
float yawOf(vector3 d) { return atan2(-d.z, d.x) * 57.29578f; }
void seenOff(float dt) { for (int i = int(unitsOff.length()) - 1; i >= 0; i--) if (game.unitState(unitsOff[i]) < 0 || flat(game.unitAt(unitsOff[i]), pos) > 420.f) { game.removeUnit(unitsOff[i]); unitsOff.removeAt(i); } }
/// Somebody saw what you did
void wanted(string why) { if (poState == PO_CHASE || poState == PO_STOP || copId < 0) return; if (flat(game.unitAt(copId), pos) > 160.f || !game.unitSees(copId, pos)) return; poWhy = why; startChase(); }
void startChase()
{
    poState = PO_CHASE; poLost = poStill = poRun = 0.f; poFled = false; game.orderUnit(copId, 2, pos, 118.f); game.lightUnit(copId, 2); bad(poWhy != "" ? "The police saw that. Pull over" : "Police! " + f0(poLimit + poOver) + " in a " + f0(poLimit) + " zone. Pull over");
}
void policeFrame(float dt)
{
    seenOff(dt); if (poHeat > 0.f) poHeat -= dt; if (!story || tutStep >= 0) return; float v = @me != null ? me.getNodeVelocity(0).length() : 0.f, mph = v * 2.23694f;
    if (poState == PO_NONE)
    {
        if (v < 6.f) return; poNext -= dt * (poHeat > 0.f ? 2.f : 1.f) * (isLate() ? 1.3f : 1.f) * (1.f + roughAt(pos)); if (poNext > 0.f) return; poNext = 14.f; vector3 at, along; if (!roadside(330.f, 5.4f, at, along) || game.speedLimit(at - vector3(-along.z, 0, along.x) * 5.4f) < 24.f) return; vector3 w, u; if (game.nearestLane(at, w, u) < 3.4f) return;
        copId = game.addUnit("police", at, yawOf(along) + game.rangeRandom(-14.f, 14.f)); if (copId >= 0) { poState = PO_WATCH; poT = 0.f; poWhy = ""; } return;
    }
    int s = game.unitState(copId); vector3 c = game.unitAt(copId); float d = flat(c, pos);
    if (s < 0) { copId = -1; if (copMan >= 0) { game.removePerson(copMan); copMan = -1; } poState = PO_NONE; poNext = 60.f; if (menuId == "police") closeMenu(); return; }
    if (s == 3) { if (poState == PO_CHASE && d < 12.f && v > 4.f) { bad("That was a police car. They will remember this"); poHeat = 900.f; money = max(0.f, money - 500.f); say("-$500  for the police car", 4.f); } if (menuId == "police") closeMenu(); unitsOff.insertLast(copId); copId = -1; poState = PO_NONE; poNext = 100.f; return; }
    if (poState == PO_WATCH)
    {
        poT += dt; if (d > 560.f || poT > 260.f && d > 200.f) { unitLeaves(copId); copId = -1; poState = PO_NONE; poNext = 70.f + game.rangeRandom(0.f, 150.f); return; }
        if (@me == null || d > 95.f || !isMine(me)) return; float limit = game.speedLimit(pos); if (limit < 1.f || mph < limit + (limit > 45.f ? 11.f : 8.f) || !game.unitSees(copId, pos)) return; poOver = mph - limit; poLimit = limit; if (game.rangeRandom(0.f, 1.f) < dt * 4.f) startChase(); return;
    }
    if (poState == PO_CHASE)
    {
        poRun += dt; bool sees = game.unitSees(copId, pos); poLost = sees ? 0.f : poLost + dt * (d > 200.f ? 2.f : 1.f); game.lightUnit(copId, d < 45.f && poRun > 6.f ? 3 : 2); if (poRun > 11.f && v > 9.f || poRun > 45.f && v > 1.5f) poFled = true;
        if (poLost > 6.f || d > 480.f) { good("You lost them. They know the truck, though"); poHeat = 420.f; poWhy = ""; copLeaves(); return; }
        if (poFled && poRun > 40.f && backId < 0) { vector3 at, along; if (roadside(-190.f, 0.f, at, along)) { backId = game.addUnit("police", at, yawOf(along)); if (backId >= 0) { game.orderUnit(backId, 2, pos, 112.f); game.lightUnit(backId, 2); } } }
        if (v < 1.2f && d < 26.f) { poStill += dt; if (poStill > 1.3f) { poState = PO_STOP; poT = 0.f; game.lightUnit(copId, 1); if (backId >= 0) game.lightUnit(backId, 1); } } else poStill = 0.f; return;
    }
    // stopped: the officer walks up to your window
    if (copMan < 0 && poT < 60.f)
    {
        vector3 r(-(pos - c).z, 0, (pos - c).x); r.normalise(); vector3 by = c - r * 1.5f; by.y = game.getSurfaceHeight(vector3(by.x, c.y + 2.f, by.z)) + 0.05f; copMan = game.addPerson(copLook(), by, 0.f); play("door_open", by, 0.8f); poT = 0.f; if (copMan < 0) poT = 100.f;
    }
    poT += dt; vector3 window = pos + (c - pos).normalisedCopy() * 1.5f; if (@me != null && hasFrame(me)) window = fromTruck(me, vector3(1.45f, 0, 1.55f)); if (copMan >= 0) { game.directPerson(copMan, 1, window, 1.9f); if (flat(game.personAt(copMan), window) < 1.1f) { game.directPerson(copMan, 0, window, atan2(pos.z - window.z, pos.x - window.x)); if (menuId == "") askPapers(); } } if (poT > 14.f && menuId == "") askPapers();
    if (v > 3.f || d > 45.f) { if (menuId == "police") closeMenu(); game.removePerson(copMan); copMan = -1; poState = PO_CHASE; poFled = true; poRun = 12.f; poLost = poStill = 0.f; game.lightUnit(copId, 2); if (backId >= 0) game.lightUnit(backId, 2); bad("Oh, you've done it now"); }
}
bool isMine(BeamClass@ t) { return hasFrame(t); }
void askPapers()
{
    openMenu("police", "CALDER COUNTY SHERIFF"); menuNote = poWhy != "" ? "\"I saw that. The whole street saw that.\"" : "\"" + f0(poLimit + poOver) + " in a " + f0(poLimit) + ". Where's the fire?\""; if (poFled) menuNote += "\n\"And you made me run my siren for it.\""; float t = ticketFor();
    menuLine("Pay the ticket", cash(t)); menuLine("Tell a story", "it might even work"); menuLine("Drive off", "bad idea");
}
void policeChoice(int n)
{
    if (n < 0) return; float t = ticketFor(); closeMenu(); if (n == 2) { poState = PO_CHASE; poFled = true; poRun = 12.f; poStill = -4.f; poLost = 0.f; game.removePerson(copMan); copMan = -1; game.lightUnit(copId, 2); bad("Go, then"); return; }
    if (n == 1)
    {
        float x = game.rangeRandom(0.f, 1.f) + (poFled ? 0.35f : 0.f); const array<string> TALE = {"My speedometer is in kilometers.", "I'm late for my grandmother's cage fight.", "The truck saw a deer and got excited.", "I was trying to dry the paint.", "There was a bee."}; string mine = TALE[int(now) % TALE.length()];
        if (x < 0.34f) { good("\"" + mine + "\"  \"...Slow down. Have a good one.\""); poWhy = ""; copLeaves(); return; } if (x < 0.62f) { t *= 0.5f; say("\"" + mine + "\"  \"Ha. Half.\"", 5.f); } else { t *= 1.5f; bad("\"" + mine + "\"  \"That's extra.\""); }
    }
    float pays = min(money, t); money -= pays; play("cash"); if (n == 0) say("-" + cash(pays) + "  Drive safe", 4.f); saveSoon(); poWhy = ""; copLeaves();
}

// ---------------------------------------------------------------- things that happen around you
class Event { int kind; array<int> units, people; vector3 at, goal; float t = 0.f; bool told = false; }
array<Event@> evs; float evNext = 60.f; string lastPlace = ""; float placeT = 0.f;
void endEvent(Event@ e) { for (uint i = 0; i < e.units.length(); i++) game.removeUnit(e.units[i]); for (uint i = 0; i < e.people.length(); i++) game.removePerson(e.people[i]); }
const array<string> EV_CAR = {"sedan", "hatch", "wagon", "suv", "pickup", "van"};
string anyLook(int k) { string was = manLook, about = manAbout; dressSuspect(int(now) * 3 + k * 31); string l = manLook; manLook = was; manAbout = about; return l; }
string anyCar() { return EV_CAR[int(game.rangeRandom(0.f, 5.99f))]; }
void eventsFrame(float dt)
{
    if (!story || tutStep >= 0) return;
    // where you are: said once when you get there
    if (int(now * 2.f) != int((now - dt) * 2.f)) { string p = placeName(pos); if (p != lastPlace) { lastPlace = p; placeT = p == "" ? 0.f : 6.f; } } if (placeT > 0.f) placeT -= dt;
    for (int i = int(evs.length()) - 1; i >= 0; i--)
    {
        Event@ e = evs[i]; e.t += dt; bool over_ = false;
        if (e.kind == 1 || e.kind == 4) { int s = e.units.length() > 0 ? game.unitState(e.units[0]) : -1; vector3 a = pos; if (s >= 0) a = game.unitAt(e.units[0]); over_ = s < 0 || s == 3 || e.t > 150.f || (s == 2 && flat(a, pos) > 220.f) || (flat(a, pos) > 700.f && e.t > 8.f); if (s == 2) for (uint k = 0; k < e.units.length(); k++) game.lightUnit(e.units[k], 1); }
        else { if (e.kind == 5) over_ = rageFrame(e, dt); over_ = over_ || flat(e.at, pos) > 640.f || e.t > 900.f; }
        if (over_) { endEvent(e); evs.removeAt(i); }
    }
    evNext -= dt; if (evNext > 0.f || evs.length() >= 2 || poState >= PO_CHASE) return; float r = roughAt(pos); bool city = hoodAt(pos) >= 0, late = isLate();
    if (startEvent(pickEvent(r, late))) evNext = (city ? 95.f : 190.f) * (1.f - 0.55f * r) * (late ? 0.62f : 1.f) * game.rangeRandom(0.7f, 1.5f); else evNext = 7.f;
}
int pickEvent(float r, bool late) { float x = game.rangeRandom(0.f, 1.f); if (x < 0.36f) return 1; if (x < 0.53f) return 2; if (x < 0.68f + 0.04f * r) return 5; if (x < 0.88f - 0.12f * r) return 3; return 4; }
/// Two drivers who would like to discuss something: horns first, then they get out. After a while one has had enough and leaves, and so does the other
const array<string> RAGE = {"You cut me off!", "Learn to drive!", "You brake-checked me!", "That's my bumper!", "Where'd you get your license?", "It was GREEN!", "I've got a dash cam!", "Say that again!"};
bool rageFrame(Event@ e, float dt)
{
    if (e.people.length() < 2 || e.units.length() < 2) return true; float d = flat(e.at, pos), t0 = e.t - dt; bool near_ = d < 26.f;
    for (int k = 0; k < 2; k++) if (int((e.t + k * 1.3f) / 2.9f) != int((t0 + k * 1.3f) / 2.9f)) { if (e.t < 45.f) game.posePerson(e.people[k], game.rangeRandom(0.f, 1.f) < 0.55f ? 13 : -1); if (game.rangeRandom(0.f, 1.f) < (e.t < 45.f ? 0.22f : 0.f)) play("carhorn", game.unitAt(e.units[k]), 0.8f); }
    if (near_ && e.t < 45.f && int(e.t / 5.f) != int(t0 / 5.f) && flashTime <= 0.f) say("\"" + RAGE[int(game.rangeRandom(0.f, 7.99f))] + "\"", 3.f);
    if (e.t >= 45.f && t0 < 45.f) { for (int k = 0; k < 2; k++) { game.posePerson(e.people[k], -1); game.directPerson(e.people[k], 1, game.unitAt(e.units[k]), 1.9f); } }
    if (e.t >= 50.f && t0 < 50.f) { for (int k = 0; k < 2; k++) game.removePerson(e.people[k]); play("carhorn", game.unitAt(e.units[0]), 0.7f); game.orderUnit(e.units[0], 3, vector3(0, 0, 0), 48.f); }
    if (e.t >= 55.f && t0 < 55.f) game.orderUnit(e.units[1], 3, vector3(0, 0, 0), 34.f);
    if (e.t > 56.f && (d > 420.f || e.t > 130.f)) { e.people.resize(0); return true; } return false;
}
bool startEvent(int kind)
{
    Event e; e.kind = kind; vector3 a, u, b, w; float v = @me != null ? me.getNodeVelocity(0).length() : 0.f, turn = game.rangeRandom(0.f, 360.f);
    if (kind == 1 || kind == 4)                                          // somebody in a hurry comes through; or two of them, and the first one isn't police
    {
        if (!roadside(kind == 4 ? 300.f : 330.f, 0.f, a, u, v > 8.f ? 180.f + game.rangeRandom(-50.f, 50.f) : turn)) return false; vector3 on = pos * 2.f - a; float off = game.nearestLane(on + vector3(game.rangeRandom(-160.f, 160.f), 0, game.rangeRandom(-160.f, 160.f)), b, w); if (off < 0.f || off > 200.f || flat(a, b) < 350.f) return false;
        float x = game.rangeRandom(0.f, 1.f); string m = kind == 4 ? anyCar() : x < 0.55f ? "police" : x < 0.83f ? "ambulance" : "firetruck"; int id = game.addUnit(m, a, yawOf(u)); if (id < 0) return false; e.units.insertLast(id); game.orderUnit(id, 1, b, kind == 4 ? 85.f : 66.f); if (game.unitState(id) != 1) { endEvent(e); return false; } game.lightUnit(id, kind == 4 ? 0 : 2);
        if (kind == 4) { int c = game.addUnit("police", a - u * 24.f, yawOf(u)); if (c >= 0) { e.units.insertLast(c); game.orderUnit(c, 1, b, 88.f); game.lightUnit(c, 2); } } e.at = a; e.goal = b;
    }
    else if (kind == 2)                                                  // two cars have met
    {
        if (!roadside(300.f, 0.6f, a, u)) return false; if (game.speedLimit(a) < 24.f) return false; float y = yawOf(u); vector3 r(-u.z, 0, u.x); int p = game.addUnit(anyCar(), a, y + game.rangeRandom(12.f, 30.f)), q = game.addUnit(anyCar(), a - u * 5.1f + r * 0.7f, y - game.rangeRandom(4.f, 16.f)); e.units.insertLast(p); e.units.insertLast(q);
        vector3 back = a - u * 17.f + r * 2.2f; int c = game.addUnit("police", back, y); e.units.insertLast(c); game.lightUnit(c, 1); if (game.rangeRandom(0.f, 1.f) < 0.6f) { int h = game.addUnit("ambulance", a + u * 13.f + r * 2.6f, y + 8.f); e.units.insertLast(h); game.lightUnit(h, 1); }
        for (int k = 0; k < 3; k++) { vector3 s = a + r * (4.6f + 0.5f * k) + u * (-3.f + 2.6f * k); s.y = game.getSurfaceHeight(vector3(s.x, a.y + 2.f, s.z)) + 0.05f; if (k == 0) { int m = game.addPerson(copLook(), s, 0.f); if (m >= 0) { e.people.insertLast(m); game.directPerson(m, 0, s, atan2(-r.z, -r.x)); } } else { int m = game.addPerson(anyLook(k), s, 0.f); if (m >= 0) { e.people.insertLast(m); game.directPerson(m, 0, s, atan2(-r.z, -r.x) + (k == 1 ? 1.2f : -1.f)); } } } e.at = a;
    }
    else if (kind == 5)                                                  // road rage
    {
        if (!roadside(isLate() ? 210.f : 250.f, 2.2f, a, u) || game.speedLimit(a) < 24.f) return false; float y = yawOf(u); vector3 r(-u.z, 0, u.x); int p = game.addUnit(anyCar(), a, y - 9.f), q = game.addUnit(anyCar(), a - u * 7.6f, y + 3.f); if (p < 0 || q < 0) { if (p >= 0) game.removeUnit(p); if (q >= 0) game.removeUnit(q); return false; }
        e.units.insertLast(p); e.units.insertLast(q); e.at = a - u * 3.8f; for (int k = 0; k < 2; k++) { vector3 s = e.at + u * (k == 0 ? 0.62f : -0.62f) + r * 0.25f; s.y = game.getSurfaceHeight(vector3(s.x, a.y + 2.f, s.z)) + 0.05f; int m = game.addPerson(anyLook(k), s, 0.f); if (m >= 0) { e.people.insertLast(m); vector3 to = k == 0 ? u * -1.f : u; game.directPerson(m, 0, s, atan2(to.z, to.x)); } }
        if (e.people.length() < 2) { endEvent(e); return false; } play("carhorn", a, 1.f);
    }
    else                                                                 // somebody else got caught
    {
        if (!roadside(300.f, 4.6f, a, u) || game.speedLimit(a - vector3(-u.z, 0, u.x) * 4.6f) < 24.f) return false; float y = yawOf(u); e.units.insertLast(game.addUnit(anyCar(), a, y)); int c = game.addUnit("police", a - u * 9.5f - vector3(-u.z, 0, u.x) * 0.5f, y); e.units.insertLast(c); game.lightUnit(c, 1);
        vector3 r(-u.z, 0, u.x), s = a - r * 1.55f + u * 0.3f; s.y = game.getSurfaceHeight(vector3(s.x, a.y + 2.f, s.z)) + 0.05f; int m = game.addPerson(copLook(), s, 0.f); if (m >= 0) { e.people.insertLast(m); game.directPerson(m, 0, s, atan2(r.z, r.x)); } e.at = a;
    }
    game.log("[RigIt] event " + kind + " at " + f0(e.at.x) + " " + f0(e.at.z)); evs.insertLast(e); return true;
}
