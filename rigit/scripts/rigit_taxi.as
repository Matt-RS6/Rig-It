// Rig It: on duty as a taxi. Say so at any job board, then drive about town: people at the curb wave you down. The meter runs, they tip for a smooth
// ride, some are in a hurry, and in the rough parts of town late at night not everybody means to pay. Included by rigit_game.as.

bool duty = false; int fareStage = 0, fareMan = -1, fareKind = 0, fareRides = 0; float fareWait = 8.f, fareT = 0.f, fareMeter = 0.f, fareKm = 0.f, fareLeft = 0.f, dutyMade = 0.f, fareTalk = 0.f; vector3 fareAt, fareTo; string fareName = "";
const int FK_PLAIN = 0, FK_HURRY = 1, FK_CAREFUL = 2, FK_TALKS = 3, FK_RUNS = 4;
void resetTaxi() { duty = false; fareStage = 0; fareMan = -1; fareWait = 8.f; dutyMade = 0.f; fareRides = 0; }
void setDuty(bool on)
{
    if (duty == on) return; duty = on; if (on) { fareWait = 6.f; dutyMade = 0.f; fareRides = 0; good("On duty. Drive around town, people at the curb will wave"); } else { endFare(); say(fareRides == 0 ? "Off duty" : "Off duty. " + fareRides + (fareRides == 1 ? " ride, " : " rides, ") + cash(dutyMade), 5.f); } saveSoon();
}
void endFare()
{
    if (fareMan >= 0)
    {
        game.posePerson(fareMan, -1); BeamClass@ t = actorById(truckId);
        if (fareStage == 2 && @t != null) { play("door_shut", pos, 0.7f); vector3 o = fromTruck(t, vector3(1.5f, 0, -1.7f)); game.directPerson(fareMan, fareKind == FK_RUNS ? 3 : 1, o + (o - fromTruck(t, vector3(1.5f, 0, 0))) * 9.f, fareKind == FK_RUNS ? 5.4f : 1.5f); }
        letGo(fareMan);
    }
    fareMan = -1; fareStage = 0; fareT = 0.f; fareWait = game.rangeRandom(14.f, 40.f) * (isLate() ? 1.3f : 1.f); unmark();
}
/// Somewhere they might want to go: part of the city, a town, a gas station, the fairground
bool fareDest(vector3 from)
{
    float far = 5200.f + 2200.f * level(1);
    for (int n = 0; n < 30; n++)
    {
        float r = game.rangeRandom(0.f, 1.f); vector3 p; string name; bool city = hoodAt(from) >= 0;
        if (r < (city ? 0.62f : 0.15f)) { int h = int(game.rangeRandom(0.f, HOOD.length() - 0.01f)); p = vector3(HOOD_U[h] * WORLD, 0, HOOD_V[h] * WORLD) + vector3(game.rangeRandom(-260.f, 260.f), 0, game.rangeRandom(-260.f, 260.f)); name = HOOD[h]; }
        else if (r < 0.80f) { int t = 1 + int(game.rangeRandom(0.f, TOWN.length() - 1.01f)); p = vector3(TOWN_U[t] * WORLD, 0, TOWN_V[t] * WORLD) + vector3(game.rangeRandom(-200.f, 200.f), 0, game.rangeRandom(-200.f, 200.f)); name = TOWN[t]; }
        else if (r < 0.94f) { int g = int(game.rangeRandom(0.f, GAS_STATIONS.length() - 0.01f)); p = GAS_STATIONS[g]; name = "the gas station near " + stationName(g); }
        else { p = FAIR_GATE; name = "the fairground"; }
        float d = flat(p, from); if (d < 550.f || d > far) continue; vector3 w, u; p.y = game.getGroundHeight(p); float off = game.nearestLane(p, w, u); if (off < 0.f || off > 90.f || game.speedLimit(w) > 48.f) continue;
        fareTo = w + vector3(-u.z, 0, u.x) * 1.2f; fareName = name; fareKm = d * 1.35f / 1000.f; return true;
    }
    return false;
}
string pickLine(array<string> a) { return a[int(game.rangeRandom(0.f, a.length() - 0.01f))]; }
/// On the way in your truck, every frame. False: nothing to do with taxis now
bool dutyFrame(BeamClass@ t, float dt)
{
    if (!duty || !story || tutStep >= 0 || job.type != J_NONE || @t == null || raceOn() || srState != 0 && fareStage == 0) return false;
    vector3 tp = t.getVehiclePosition(); bool driving = @me != null && me.getInstanceId() == truckId, stopped = abs(t.getSpeed()) < 0.6f; float v = t.getNodeVelocity(0).length();
    objTitle = "TAXI, ON DUTY   " + cash(dutyMade);
    if (fareStage == 0)
    {
        objText = townAt(pos) >= 0 || hoodAt(pos) >= 0 ? "Drive around. Somebody will wave." : "Head for a town. Nobody waves out here."; if (!rig.has(slotOf("seat"))) { objText = "Your passengers would like a seat."; return true; }
        fareWait -= dt; if (fareWait > 0.f || !driving || v < 3.f || v > 26.f || poState >= PO_CHASE || (townAt(pos) < 0 && hoodAt(pos) < 0)) return true; fareWait = 2.5f; vector3 at, along;
        if (!roadside(game.rangeRandom(85.f, 135.f), 3.3f, at, along) || game.speedLimit(at) > 46.f || !fareDest(at)) return true; at.y = game.getSurfaceHeight(vector3(at.x, at.y + 1.5f, at.z)); float face = atan2(-along.x, along.z);
        fareMan = game.addPerson("", at, face); if (fareMan < 0) return true; game.directPerson(fareMan, 0, at, face); fareAt = at; fareStage = 1; fareT = 0.f; float rough = roughAt(at), q = game.rangeRandom(0.f, 1.f);
        fareKind = q < (isLate() ? 0.05f + 0.22f * rough : 0.03f * rough) ? FK_RUNS : q < 0.42f ? FK_HURRY : q < 0.60f ? FK_CAREFUL : q < 0.78f ? FK_TALKS : FK_PLAIN; return true;
    }
    if (fareStage == 1)
    {
        float d = flat(tp, fareAt); fareT += dt; bool boarding = d < 11.f && stopped && driving; mark(fareAt, "Fare"); objText = "Somebody is waving at the curb. Stop next to them.";
        if (d < 180.f && !boarding) game.posePerson(fareMan, 13); if (fareT > 1.f && fareTalk <= 0.f && d < 40.f && !boarding) { fareTalk = 9.f; say("\"" + pickLine(array<string> = {"Taxi!", "Hey! Over here!", "Taxi! Taxi!", "Cab!"}) + "\"", 2.f); } if (fareTalk > 0.f) fareTalk -= dt;
        if (d > 190.f || fareT > 75.f || (job.type != J_NONE)) { endFare(); fareWait = 10.f; return true; }
        if (boarding) { waitTime += dt; game.posePerson(fareMan, -1); objText = "Getting in..."; game.directPerson(fareMan, 1, fromTruck(t, vector3(1.45f, 0, -1.35f)), 2.4f); if (waitTime > 1.f && (game.personState(fareMan) == 2 || waitTime > 9.f)) boardFare(t); } else waitTime = 0.f;
        return true;
    }
    // ---- riding along
    if (game.personState(fareMan) < 0) { fareMan = -1; fareStage = 0; fareWait = 15.f; unmark(); return true; }
    vector3 now_ = frameVel(t), dv = now_ - lastVel; lastVel = now_; dv.y *= 0.5f; float hard = fareKind == FK_CAREFUL ? 0.16f : 0.09f;
    if (dt > 0.001f && dt < 0.12f) { float g = dv.length() / dt / 9.81f; if (g > 0.55f) comfort = clamp(comfort - (g - 0.55f) * dt * hard, 0, 1); }
    if (fareMeter < 12.f + 12.f * fareKm * 1.3f) fareMeter += v * dt * 0.012f; fareLeft -= dt; fareTalk -= dt; float to = flat(tp, fareTo); mark(fareTo, fareName);
    objText = "Take " + (fareKind == FK_HURRY ? "them, quickly, to " : "them to ") + fareName + ".\nMeter " + cash(fareMeter) + "    Ride " + pct(comfort) + (fareKind == FK_HURRY ? "    " + clock(fareLeft) : "");
    if (fareTalk <= 0.f && to > 150.f)
    {
        fareTalk = game.rangeRandom(28.f, 60.f);
        if (poState == PO_CHASE) shoutAt(pickLine(array<string> = {"Is that for us?", "I just wanted to go home!", "I am NOT with this person!"}));
        else if (comfort < 0.45f) shoutAt(pickLine(array<string> = {"Do you even have a license?", "I can walk, you know.", "My lunch is coming back up."}));
        else if (fareKind == FK_TALKS) shoutAt(pickLine(array<string> = {"You ever been up to the Cascades? Trees everywhere. Terrible.", "My cousin had one of these. Drove it into the lake. Twice.", "They say the coffee at the Blue Heron keeps you awake till Thursday.", "I had a turbo once. Had.", "You know what this town needs? Another gas station.", "I met my wife at the demolition derby. She was in the other car."}));
        else if (fareKind == FK_HURRY) shoutAt(pickLine(array<string> = {"Can this thing go any faster?", "The next light is more of a suggestion.", "I'm so late."}));
    }
    if (comfort <= 0.06f && stopped) { shoutAt("That's it. Keep the change. There isn't any."); fareMeter = 0.f; endFare(); return true; }
    if (to < 20.f && stopped) { waitTime += dt; if (waitTime > 0.8f) payFare(); } else waitTime = 0.f;
    return true;
}
void shoutAt(string s) { say("\"" + s + "\"", 4.f); }
void boardFare(BeamClass@ t)
{
    play("door_open", pos, 0.7f); play("door_shut", pos, 0.7f); game.directPerson(fareMan, 4, vector3(float(truckId), 0, 0), 0.f); fareStage = 2; waitTime = 0.f; comfort = 1.f; lastVel = frameVel(t); fareMeter = 12.f; fareLeft = 55.f + fareKm * 62.f; fareTalk = 14.f;
    shoutAt(upper1(fareName) + ", please. " + (fareKind == FK_HURRY ? "And step on it." : fareKind == FK_CAREFUL ? "Slowly. I have a cake." : fareKind == FK_RUNS ? "I'm, uh, good for it." : fareKind == FK_TALKS ? "Nice truck. Is it a truck?" : "Thanks for stopping."));
}
void payFare()
{
    waitTime = 0.f; bool late = fareKind == FK_HURRY && fareLeft < 0.f;
    if (fareKind == FK_RUNS) { endFare(); bad("Ran off without paying " + cash(fareMeter)); return; }
    float tip = fareMeter * (fareKind == FK_HURRY ? (late ? 0.f : 0.75f) : 0.35f) * comfort * tipOf(J_TAXI), all = floor(fareMeter + tip + 0.5f); fareRides++; dutyMade += all; int before = level(1); if (fareRides % 3 == 0) rep[1]++;
    endFare(); earn(all, late ? "fare. \"You call that quick?\"" : tip > 4.f ? "fare, with a " + cash(tip) + " tip" : "fare, no tip"); if (level(1) > before) good("+" + cash(all) + "  Taxi reputation up!");
}
