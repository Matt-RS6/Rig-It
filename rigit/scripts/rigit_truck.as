// Rig It: the player's pickup - parts, wear, repair, paint, dirt, keys and fuel.

// wheels in the order the engine numbers them
array<string> W_NAME = {"front right", "front left", "rear right", "rear left"};
array<bool>  wheelOn = {true, true, true, true}, padsOn = {true, true, true, true};
array<float> tyre = {1, 1, 1, 1}, pads = {1, 1, 1, 1};
array<bool>  partOn; array<float> partCond;     // PT_KEY order, see rigit_parts_data.as
color paint1(0.74f, 0.10f, 0.10f, 1), paint2(0.81f, 0.81f, 0.80f, 1);
float dirt = 0.f, dirtShown = -1.f;
float odo = 0.f;                                 // km

enum Tool { T_NONE, T_WRENCH, T_SPRAY, T_BRUSH }
int tool = T_NONE; bool rDown = false;
color sprayColor, sprayFrom1; string sprayName = ""; float sprayed = 0.f, sprayStep = 0.f;

const int P_HOOD = 0, P_RADIATOR = 8, P_SPRING_L = 9, P_SPRING_R = 10, P_REAR_L = 11, P_REAR_R = 12;
array<int> SHOCK_OF = {2, 0, 3, 1};              // engine shock number for parts 9..12

void resetTruckState()
{
    partOn.resize(PT_KEY.length()); partCond.resize(PT_KEY.length());
    for (uint i = 0; i < PT_KEY.length(); i++) { partOn[i] = true; partCond[i] = 1.f; }
    for (int i = 0; i < 4; i++) { wheelOn[i] = padsOn[i] = true; tyre[i] = pads[i] = 1.f; }
    dirt = 0.f; dirtShown = -1.f; odo = 0.f;
    paint1 = color(0.74f, 0.10f, 0.10f, 1); paint2 = color(0.81f, 0.81f, 0.80f, 1);
}

// ---- the truck's own frame: x to the back, y up, z to its left, origin at node 9 ----
void frameOf(BeamClass@ t, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z)
{
    o = t.getNodePosition(9);
    x = (t.getNodePosition(17) - o).normalisedCopy(); z = (t.getNodePosition(10) - o).normalisedCopy();
    y = cross(z, x).normalisedCopy(); z = cross(x, y).normalisedCopy();
}
vector3 toTruck(BeamClass@ t, vector3 p) { vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 d = p - o; return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
vector3 fromTruck(BeamClass@ t, vector3 l) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return o + x * l.x + y * l.y + z * l.z; }
quaternion truckTurn(BeamClass@ t) { vector3 o, x, y, z; frameOf(t, o, x, y, z); return quaternion(x, y, z); }
float truckYaw(BeamClass@ t) { vector3 d = t.getNodePosition(17) - t.getNodePosition(9); return atan2(-d.z, d.x) * 57.29578f; }

bool canStart() { return hasKeys && partOn[P_RADIATOR]; }

/// Push the whole state into the engine
void applyTruck(BeamClass@ t)
{
    for (int i = 0; i < 4; i++) { t.setWheelRemoved(i, !wheelOn[i]); applyWheel(t, i); }
    for (uint i = 0; i < PT_KEY.length(); i++) applyPart(t, i);
    t.setDoorsLocked(!hasKeys); t.setStartBlocked(!canStart());
    t.setPaint(paint1, paint2, dirt); dirtShown = dirt;
}
void applyWheel(BeamClass@ t, int i) { t.setWheelCondition(i, 0.55f + 0.45f * tyre[i], padsOn[i] ? 0.15f + 0.85f * pads[i] : 0.f); }
void applyPart(BeamClass@ t, uint i)
{
    t.setPartHidden(PT_MESH[i], !partOn[i]);
    if (i >= uint(P_SPRING_L))
    {
        bool front = i <= uint(P_SPRING_R);
        t.setShockCondition(SHOCK_OF[i - P_SPRING_L], partOn[i] ? 0.7f + 0.3f * partCond[i] : (front ? 0.25f : 0.8f), partOn[i] ? 0.15f + 0.85f * partCond[i] : 0.03f);
    }
    if (i == uint(P_RADIATOR)) t.setStartBlocked(!canStart());
}

// ---------------------------------------------------------------- wear, once per frame while driving

vector3 lastPos; bool lastPosOk = false; float shownTimer = 0.f; vector3 vel;
void wearTruck(BeamClass@ t, float dt)
{
    vector3 p = t.getNodePosition(9);
    if (!lastPosOk || p.distance(lastPos) > 40.f) { lastPos = p; lastPosOk = true; return; }
    float m = flat(p, lastPos); lastPos = p;
    if (m <= 0.f) return;
    float km = m / 1000.f; odo += km;
    EngineClass@ e = t.getEngine();
    float speed = abs(t.getSpeed());
    bool braking = inputs.isKeyDown(KC_S) || inputs.isKeyDown(KC_DOWN);
    for (int i = 0; i < 4; i++)
    {
        if (wheelOn[i]) tyre[i] = clamp(tyre[i] - km * 0.0035f - (braking && speed > 5.f ? km * 0.02f : 0.f), 0.f, 1.f);
        if (padsOn[i] && braking && speed > 1.f) pads[i] = clamp(pads[i] - km * (i < 2 ? 0.08f : 0.05f), 0.f, 1.f);
    }
    for (int i = P_SPRING_L; i <= P_REAR_R; i++) if (partOn[i]) partCond[i] = clamp(partCond[i] - km * 0.0025f, 0.f, 1.f);
    dirt = clamp(dirt + km * 0.03f, 0.f, 1.f);
    shownTimer -= dt;
    if (shownTimer <= 0.f)
    {
        shownTimer = 2.f;
        for (int i = 0; i < 4; i++) applyWheel(t, i);
        for (int i = P_SPRING_L; i <= P_REAR_R; i++) applyPart(t, i);
        if (abs(dirt - dirtShown) > 0.04f) { t.setPaint(paint1, paint2, dirt); dirtShown = dirt; }
    }
}

// ---------------------------------------------------------------- tools

void updateTool(BeamClass@ t)
{
    bool r = inputs.isKeyDown(KC_R);
    if (r && !rDown && menuId == "")
    {
        if (tool != T_NONE) { if (tool == T_SPRAY) say("Put the spray can away"); tool = T_NONE; }
        else if (carryId >= 0) say("Put that down first");
        else { tool = T_WRENCH; say("Wrench out. Walk up to a part. R puts it away", 3.f); }
    }
    rDown = r;
}

bool wheelInAir(BeamClass@ t, int w) { return !t.isWheelOnGround(w) && t.getWheelCentre(w).y - game.getGroundHeight(vector3(t.getWheelCentre(w).x, t.getWheelCentre(w).y, t.getWheelCentre(w).z)) > 0.46f; }

/// Everything you can do to the truck with a wrench or a part in your hands
void offerTruck(BeamClass@ t)
{
    vector3 hand = pos + fwd * 0.6f + vector3(0, 0.95f, 0);
    string k = carriedKind();
    for (int i = 0; i < 4; i++)
    {
        vector3 hub = t.getWheelCentre(i); float d = flat(hub, pos + fwd * 0.6f);
        if (d > 1.15f) continue;
        if (k == "wheel" && !wheelOn[i])
        {
            if (!wheelInAir(t, i)) sideHint = "Lift the truck to fit the wheel";
            else offer("fitwheel:" + i, "Bolt the wheel on, " + W_NAME[i], d * 0.3f, 2.5f);
        }
        if (k == "pads" && !wheelOn[i] && !padsOn[i]) offer("fitpads:" + i, "Fit the brake pads, " + W_NAME[i], d * 0.3f, 2.f);
        if (tool != T_WRENCH) continue;
        if (wheelOn[i])
        {
            if (!wheelInAir(t, i)) sideHint = "Raise the truck on the lift to take this wheel off";
            else offer("offwheel:" + i, "Take off the " + W_NAME[i] + " wheel (tyre " + pct(tyre[i]) + ")", d * 0.3f, 2.5f);
        }
        else if (padsOn[i]) offer("offpads:" + i, "Remove the " + W_NAME[i] + " brake pads (" + pct(pads[i]) + ")", d * 0.35f, 2.f);
    }
    for (uint i = 0; i < PT_KEY.length(); i++)
    {
        vector3 at = fromTruck(t, PT_POS[i]); vector3 dv = at - hand; dv.y *= 0.35f; float d = dv.length();
        bool sus = i >= uint(P_SPRING_L);
        if (d > (sus ? 0.95f : 1.25f)) continue;
        if (k == PT_KEY[i] && !partOn[i]) offer("fitpart:" + i, "Fit the " + lower(PT_TITLE[i]), d * 0.3f, 2.f);
        if (tool != T_WRENCH || !partOn[i]) continue;
        if (i == uint(P_RADIATOR) && partOn[P_HOOD]) { sideHint = "Take the hood off to reach the radiator and battery"; continue; }
        if (sus)
        {
            int w = (i == uint(P_SPRING_L)) ? 1 : (i == uint(P_SPRING_R)) ? 0 : (i == uint(P_REAR_L)) ? 3 : 2;
            if (!wheelInAir(t, w)) continue;
            if (i <= uint(P_SPRING_R) && wheelOn[w]) continue;      // front springs hide behind the wheel
            offer("offpart:" + i, "Remove the " + lower(PT_TITLE[i]) + " (" + pct(partCond[i]) + ")", d * 0.6f + 0.05f, 3.f);
        }
        else offer("offpart:" + i, "Remove the " + lower(PT_TITLE[i]), d * 0.7f + 0.2f, 2.f);
    }
}

bool truckAction(BeamClass@ t, string id)
{
    int c = id.findFirst(":"); if (c < 0) return false;
    string what = id.substr(0, c); int n = parseInt(id.substr(c + 1));
    BeamClass@ held = carried();
    vector3 hands = pos + fwd * 0.72f + vector3(0, 1.12f, 0);
    if (what == "offwheel")
    {
        BeamClass@ a = spawnItem("wheel", hands, 0, tyre[n]); if (@a == null) return true;
        wheelOn[n] = false; applyTruck(t); a.setPaint(paint1, paint2, dirt); carryId = a.getInstanceId(); say("Wheel off");
    }
    else if (what == "fitwheel") { tyre[n] = info(held).cond; wheelOn[n] = true; destroyCarried(); applyTruck(t); good("Wheel on, " + W_NAME[n]); }
    else if (what == "offpads")
    {
        BeamClass@ a = spawnItem("pads", hands, 0, pads[n]); if (@a == null) return true;
        padsOn[n] = false; applyTruck(t); carryId = a.getInstanceId(); say("Pads out. " + (pads[n] < 0.3f ? "Worn to the metal." : "Still some life in them."));
    }
    else if (what == "fitpads") { pads[n] = info(held).cond; padsOn[n] = true; destroyCarried(); applyTruck(t); good("Brake pads fitted, " + W_NAME[n]); }
    else if (what == "offpart")
    {
        BeamClass@ a = spawnItem(PT_KEY[n], hands, 0, partCond[n]); if (@a == null) return true;
        partOn[n] = false; applyTruck(t); paintItem(a, paint1, paint2, dirt); carryId = a.getInstanceId(); say(PT_TITLE[n] + " off");
    }
    else if (what == "fitpart") { partCond[n] = info(held).cond; partOn[n] = true; destroyCarried(); applyTruck(t); good(PT_TITLE[n] + " fitted"); }
    else return false;
    saveSoon(); return true;
}

// ---------------------------------------------------------------- spraying and scrubbing: hold E while walking round the truck

bool besideTruck(BeamClass@ t) { vector3 l = toTruck(t, pos); return l.x > -2.9f && l.x < 5.1f && l.z > -2.0f && l.z < 2.9f; }
void workOnBody(BeamClass@ t, float dt)
{
    if (tool != T_SPRAY && tool != T_BRUSH) return;
    if (!besideTruck(t)) { sideHint = tool == T_SPRAY ? "Walk up to the truck to spray it    R: put the can away" : "Bring the brush to the truck    R: put it back"; return; }
    if (tool == T_SPRAY)
    {
        offId = "spray"; offText = "Spray " + lower(sprayName) + "  " + barText(sprayed); offHold = 0; sideHint = "R: put the can away";
        if (!eDown) return;
        sprayed += dt / 9.f; sprayStep += dt;
        if (sprayStep > 0.25f || sprayed >= 1.f)
        {
            sprayStep = 0.f; float s = clamp(sprayed, 0, 1);
            paint1 = color(lerp(sprayFrom1.r, sprayColor.r, s), lerp(sprayFrom1.g, sprayColor.g, s), lerp(sprayFrom1.b, sprayColor.b, s), 1);
            t.setPaint(paint1, paint2, dirt); dirtShown = dirt;
        }
        if (sprayed >= 1.f) { tool = T_NONE; good("Fresh " + lower(sprayName) + " paint"); eSpent = true; saveSoon(); }
    }
    else
    {
        offId = "scrub"; offText = "Scrub the dirt off  " + barText(1.f - dirt); offHold = 0; sideHint = "R: put the brush back";
        if (!eDown) return;
        dirt = clamp(dirt - dt / 10.f, 0, 1);
        if (dirtShown - dirt > 0.05f || dirt <= 0.f) { t.setPaint(paint1, paint2, dirt); dirtShown = dirt; }
        if (dirt <= 0.f) { tool = T_NONE; good("Clean enough to eat off. Please don't."); eSpent = true; saveSoon(); }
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
    float put = PUMP_RATE * dt;
    if (!payFuel(put)) { bad("Out of money"); eSpent = true; return; }
    e.addFuel(put);
}
/// On foot with a gas can: pour it into the truck, or refill it at a pump
void gasCan(BeamClass@ t, float dt)
{
    BeamClass@ c = carried(); if (@c == null || info(c).kind != "gascan") return;
    Item@ it = info(c); float left = it.cond * 20.f;
    if (@t != null)
    {
        vector3 l = toTruck(t, pos);
        EngineClass@ e = t.getEngine();
        if (@e != null && l.x > 0.6f && l.x < 4.4f && abs(l.z - 0.45f) < 2.3f && left > 0.05f && e.getFuel() < e.getFuelCapacity() - 0.05f)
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
        float f = e.getFuel() / e.getFuelCapacity();
        ImGui::TextColored(f < 0.15f ? C_RED : C_WHITE, "Fuel " + barText(f) + " " + f0(e.getFuel()) + " L");
        ImGui::SameLine(0, 24); ImGui::TextColored(C_DIM, "ENTER: get out   V: map");
        if (@t != null && t.getInstanceId() == truckId)
        {
            string w = "";
            for (int i = 0; i < 4; i++) { if (tyre[i] < 0.2f && wheelOn[i]) w = "Tyres worn"; }
            for (int i = 0; i < 4; i++) { if (!padsOn[i] || pads[i] < 0.2f) w = "Brakes worn"; }
            if (e.getFuel() <= 0.f) w = "Out of gas";
            else if (!canStart()) w = partOn[P_RADIATOR] ? "No key" : "No battery";
            else if (!e.isRunning()) w = "Press W to start the engine";
            if (w != "") ImGui::TextColored(C_GOLD, w);
        }
    }
    ImGui::End();
}
