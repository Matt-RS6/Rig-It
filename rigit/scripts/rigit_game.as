/// \title RIG IT
/// \brief The game: garage, truck, jobs and the opening tutorial. Loaded automatically.
/// License: GPL-3.0-or-later.

#include "imgui_utils.as"
#include "rigit_places.as"        // gas stations (generated)
#include "rigit_sites.as"         // garage, depots, farm (generated)
#include "rigit_parts_data.as"    // removable parts (generated)
#include "rigit_core.as"
#include "rigit_ui.as"            // full-screen screens
#include "rigit_street_names.as"  // written by the world tools
#include "rigit_map.as"
#include "rigit_item_defs.as"      // shapes and weights (generated)
#include "rigit_items.as"
#include "rigit_truck.as"
#include "rigit_motor.as"
#include "rigit_tires.as"          // air, tread, tires off their rims
#include "rigit_wrench.as"        // markers, what blocks what, engines off the truck
#include "rigit_jack.as"          // rolling jack, stands, creeper, straps, the spare
#include "rigit_panels.as"         // hood, tailgate, hatch, doors
#include "rigit_inside.as"         // seats, cargo behind them, the bed in the back
#include "rigit_cab.as"           // from the driver's seat
#include "rigit_body.as"         // what goes together with what
#include "rigit_engine.as"
#include "rigit_drain.as"         // fluids on their way out: the stream, the pan, the mess
#include "rigit_sound.as"
#include "rigit_lights.as"
#include "rigit_person.as"
#include "rigit_home_kinds.as"     // the kinds of places for sale (generated)
#include "rigit_lots.as"           // and where they are (generated)
#include "rigit_old_lots.as"
#include "rigit_homes.as"
#include "rigit_house.as"
#include "rigit_start.as"         // where a new game begins, shops for sale, the nearest place of yours
#include "rigit_hotbar.as"
#include "rigit_gear.as"           // bat, guns, handcuffs, keys
#include "rigit_lift.as"
#include "rigit_tow.as"
#include "rigit_push.as"
#include "rigit_help.as"          // tow truck, taxi, repairs
#include "rigit_shop.as"
#include "rigit_shop_art.as"      // product pictures (generated)
#include "rigit_computer.as"
#include "rigit_livery.as"        // the decal shop
#include "rigit_jobs.as"
#include "rigit_rooms.as"          // every other building with a door
#include "rigit_shops.as"          // Torque Barn, the diner, gas station shops, the sheriff
#include "rigit_law.as"            // repo work, bail jumpers, house clear-outs
#include "rigit_venues.as"         // drag strip, fair, campgrounds (generated)
#include "rigit_self.as"           // health, sleep, what day it is
#include "rigit_race.as"           // drag strip, time trials, street races
#include "rigit_fair.as"           // the county fair, the derby, fireworks, camping
#include "rigit_cart.as"          // carts, food, the backpack, putting things on shelves
#include "rigit_lease_at.as"      // apartment towers and motels, for the map (generated)
#include "rigit_lease.as"         // leasing offices, elevators, apartments on upper floors
#include "rigit_flats.as"          // apartments to rent or own
#include "rigit_taxi.as"           // on duty, people wave you down
#include "rigit_police.as"         // the police, and what goes on in the streets
#include "rigit_dev.as"          // F9
#include "rigit_tutorial.as"
#include "rigit_feature.as"        // how new things plug in
#include "rigit_list_home.as"
#include "rigit_list_play.as"

bool bareView = false, ready = false; string mapName = ""; float recover = 0.f; bool enterTold = false;

void main() {}

/// The map is gone (back to the main menu): forget everything that lived on it, so the next start is clean
void endGame()
{
    ready = false; story = false; closeMenu(); screen = SCR_NONE; mapReady = false; hasWay = false; @wayNode = null; routeP.resize(0); console.cVarSet("rigit_screen", "false"); Job none; job = none; stage = 0; board.resize(0); boardAt = -1; boardSeed = -1;
    forgetGear(); manId = -1; riderId = -1; goingAway.resize(0); leftHere.resize(0); cargoIds.resize(0); cargoHealth.resize(0); @rider = null; riderIn = false; wreckId = -1; trailerId = -1; hitchWant = 0;
    onSeat_.resize(0); cabTake = -1; rigs.resize(0); @rig = Rig(); forgetSpots(); @chainTop = null; @chainLow = null; @wasteDrum = null;
    @me = null; @db = null; @markNode = null; @keyProp = null; markLabel = ""; objText = ""; objTitle = ""; flashTime = 0; liftGoing = 0;
    for (uint i = 0; i < rep.length(); i++) rep[i] = 0; resetPolice(); resetTaxi(); resetSelf(); resetRaces(); resetFair(); resetFlats(); resetPack(); featuresLeave();
    console.cVarSet("rigit_story", "false");
}

void begin()
{
    featuresList(); game.getLoadedTerrain(mapName); defineItems(); @things = game.getAllItems(); canId.resize(0);
    CVarClass@ mp = console.cVarFind("mp_state");
    bool online = @mp != null && mp.getInt() != 0;
    console.cVarGet("rigit_screen", CVAR_TYPE_BOOL); initParts(); rigs.resize(0); @rig = Rig(); rig.preset(0); @chainTop = null; @chainLow = null; @wasteDrum = null; lastPosOk = false;
    resetPolice(); resetTaxi(); resetSelf(); resetRaces(); resetFair(); resetFlats(); resetPack(); resetLights(); lvReset(mapName); resetBar(); shopLight = true; yardLight = false;
    truckId = -1; carryId = -1; onSeat_.resize(0); cabTake = -1; liftId = -1; tool = T_NONE; tutStep = -1; hasKeys = true; money = 0; @keyProp = null; @markNode = null; markBroken = false; itemInfo.deleteAll();
    for (uint i = 0; i < DEPOT_TOWN.length(); i++) if (DEPOT_TOWN[i] == "Redfield") REDFIELD = i;
    story = mapName == "Calder County" && !online;
    sandbox = !story; screen = SCR_NONE; @wayNode = null; plP.resize(0); homes.resize(0); @homeIn = null; @homeNear = null; mapReady = false; hasWay = false;
    if (mapName == "Calder County") { if (!story) { gLift = G_LIFT; gYaw = GARAGE_YAW; listHomes(); } initMap(); }
    console.cVarSet("rigit_story", story ? "true" : "false");
    if (story) startStory();
    else if (mapName == "Rig It Test Level") 
    {
        gLift = vector3(517, 0.02f, 470); gYaw = 0.f; money = 99999; listHomes(); bar_[2] = "bat"; bar_[3] = "revolver|6|60"; bar_[4] = "shotgun|4|40"; bar_[5] = "cuffs";
        for (uint i = 0; i < 0; i++) spawnItem(ITEM_KINDS[i], vector3(534 + (i % 8) * 3.3f, 0.05f, 496 + (i / 8) * 3.f), 0);
        for (uint p = 0; p < 0; p++) { Rig x; x.preset(p); color c = PAINT_COL[(p * 5) % PAINT_COL.length()]; x.paintAll(c, PAINT_COL[8]); spawnRigAt(x, vector3(534 + (p % 13) * 3.6f, 0, p < 13 ? 440 : 425), 90); }
        BeamClass@ tr = game.spawnRig("rigit_trailer.truck", vector3(575, 0, 440), 0, ""); if (@tr != null) tr.setParkingBrake(true);
        BeamClass@ t = spawnRigAt(rig, garagePoint(-1.42f, 0), gYaw); if (@t != null) { truckId = rig.id; setFuel(t, 40); }
    }
    featuresBegin();
    game.log("[RigIt] map " + mapName + (story ? ", story" : ", sandbox"));
}

// A save remembers where its garage stood. When the map is rebuilt and the garage moves, everything in it moves along.
bool moved = false; vector3 oldHome; float oldYaw = 0.f;
void readHome()
{
    oldHome = db.exists("home") ? db.getVector3("home") : vector3(21103.65f, 300.76f, 20464.44f); oldYaw = db.exists("home") ? db.getFloat("homeYaw") : 93.08f;
    moved = flat(oldHome, G_LIFT) > 0.5f || abs(oldHome.y - G_LIFT.y) > 0.5f || abs(oldYaw - GARAGE_YAW) > 0.5f;
    if (moved) game.log("[RigIt] the garage has moved since this save, moving everything along");
}
/// From before the garage got smaller and the house behind it went: what stood along its walls or in the rooms comes along
vector3 tidy(vector3 p)
{
    if (@db == null || db.exists("homes")) return p; vector3 g = toGarage(p); if (abs(g.y) > 4.f) return p;
    if (g.x < -9.05f && g.x > -21.f && g.z > -4.f && g.z < 9.f) { tidied++; return garagePoint(-6.2f + 0.6f * (tidied % 5), -4.2f + 0.7f * (tidied % 3), 0.06f); }
    if (abs(g.x) < 9.05f && abs(g.z) > 4.9f && abs(g.z) < 8.1f) return garagePoint(g.x, g.z - (g.z > 0.f ? 1.3f : -1.3f), g.y); return p;
}
int tidied = 0;
/// 0.4 has another land: other roads, other lots. What lay about out there comes along with the truck, with the house it was in, or lies on whatever is there now
const int WORLD_NO = 6; bool otherWorld = false, playedOld = false; vector3 truckWas, truckIs; float wentTurn = 0.f; bool truckWent = false;
vector3 alongTruck(vector3 p) { float a = wentTurn * 0.0174533f, dx = p.x - truckWas.x, dz = p.z - truckWas.z; return vector3(truckIs.x + dx * cos(a) + dz * sin(a), truckIs.y + p.y - truckWas.y, truckIs.z - dx * sin(a) + dz * cos(a)); }
vector3 newPlace(vector3 p)
{
    if (otherWorld && !moved && flat(p, G_LIFT) > 60.f)
    {
        if (truckWent && flat(p, truckWas) < 9.f) return alongTruck(p); Place@ a = wentFrom(p); if (@a != null) { vector3 l = wasLocal(a, p); return a.p(l.x, l.z, l.y); }
        p.y = game.getSurfaceHeight(vector3(p.x, 3000.f, p.z)) + 0.05f; return p;
    }
    return tidy(movedPlace(p));
}
/// Where the truck stands on the new map: in front of the same house, or on the nearest road
void truckAlong(vector3 &inout at, float &inout yaw)
{
    if (!otherWorld || moved || flat(at, G_LIFT) < 60.f) return; truckWas = at; float was = yaw; Place@ a = wentFrom(at);
    if (@a != null) { vector3 l = wasLocal(a, at); at = a.p(l.x, l.z, l.y); yaw += a.yaw - a.wasYaw; }
    else { vector3 r, d; float off = game.nearestLane(at, r, d); if (off < 0.f) return; at = r + vector3(-d.z, 0, d.x) * 0.9f; at.y = game.getSurfaceHeight(vector3(at.x, r.y + 3.f, at.z)) + 0.03f; yaw = yawOf(d) + 180.f; }
    truckIs = at; wentTurn = yaw - was; truckWent = true; game.log("[RigIt] another map since this save: the truck went from " + spot(truckWas) + " to " + spot(at));
}
vector3 movedPlace(vector3 p)
{
    if (!moved) return p;
    if (flat(p, oldHome) < 60.f)
    {
        float a = oldYaw * 0.0174533f, dx = p.x - oldHome.x, dz = p.z - oldHome.z;
        return garagePoint(dx * cos(a) - dz * sin(a), dx * sin(a) + dz * cos(a), p.y - oldHome.y);
    }
    p.y = game.getGroundHeight(vector3(p.x, 3000.f, p.z)) + 0.05f; return p;       // left somewhere out in the world: on whatever is there now
}

void startStory()
{
    moved = otherWorld = truckWent = playedOld = false;
    gLift = G_LIFT; gYaw = GARAGE_YAW; tidied = 0; listHomes(); listShops(); homeStore.resize(0);
    CVarClass@ slot = console.cVarFind("rigit_slot"); @db = LocalStorageClass(@slot != null && slot.getStr() != "" ? slot.getStr() : "rigit_story", "game", "Savegames");
    coopAdopt(db); saveNo.deleteAll();
    CVarClass@ fresh = console.cVarFind("rigit_new_game");
    bool isNew = (@fresh != null && fresh.getBool()) || !db.exists("version");
    console.cVarSet("rigit_new_game", "false");
    float yaw = GARAGE_YAW; vector3 at = garagePoint(-1.42f, 0); float fuel = 0.f; bool onLift = true;
    if (isNew) { setupTutorial(); pickStart(); at = startAt(); yaw = startYaw(); }
    else
    {
        playedOld = db.exists("placed") && db.getString("placed").findFirst(spot(db.getVector3("playerPos")) + " ") != 0; otherWorld = !db.exists("world") || db.getInt("world") != WORLD_NO || playedOld; if (playedOld) game.log("[RigIt] an older version has played this save, its places are on the old map"); readHome(); load(); fuel = db.getFloat("fuel"); vector3 was = db.getVector3("truckPos");
        if (!moved && (flat(was, G_LIFT) > 6.f || db.exists("truckLift"))) { at = was; yaw = db.getFloat("truckYaw"); onLift = db.exists("truckLift") && db.getBool("truckLift"); if (!onLift) truckAlong(at, yaw); }
        if (!moved) useShop(nearShop(at));
    }
    BeamClass@ t = spawnRigAt(rig, at, yaw); if (@t == null) return;
    truckId = rig.id; setFuel(t, fuel); t.setParkingBrake(true);
    if (isNew)
    {
        fillStart(t); askTour(true);
    }
    else
    {
        vector3 stood = db.getVector3("playerPos"); game.setPersonPosition((moved && flat(stood, oldHome) >= 40.f) || (otherWorld && !moved && flat(stood, G_LIFT) > 60.f && @wentFrom(stood) == null && !truckWent) ? baseStand(stood) + vector3(0, 0.1f, 0) : newPlace(stood));
        int n = db.getInt("items");
        for (int i = 0; i < n; i++)
        {
            string k = "item" + i; vector3 p = newPlace(db.getVector3(k + "pos")); string kind = newName(db.getString(k)); if (kind.findFirst("car_") == 0) continue;
            ItemClass@ a = spawnItem(kind, p, db.getFloat(k + "yaw"), db.getFloat(k + "cond")); if (@a != null) saveNo.set("" + a.getId(), i);
            if (@a != null && db.exists(k + "seat") && db.getInt(k + "seat") >= 0) onSeat_.insertLast(OnSeat(a.getId(), -1, db.getInt(k + "seat"), 0.f));
            if (@a != null && isEngine(kind) && !db.exists("slot_head")) { @info(a).eng = wholeEngine(kind, info(a).cond); dressItem(a); }          // from when an engine was one piece
            if (@a != null && db.exists(k + "eng")) { @info(a).eng = unpackEngine(db.getString(k + "eng")); dressItem(a); }
            if (@a != null && db.exists(k + "tie")) { array<string>@ f = db.getString(k + "tie").split("|"); if (f.length() == 4) { Item@ it = info(a); @it.tied = rig; it.how = f[0]; it.ta = unSpot(f[1]); it.tb = unSpot(f[2]); it.tc = unSpot(f[3]); dressTied(a); } }
            if (@a == null || (kindOf(kind) < 0 && !isRim(kind) && !isTire(kind))) continue;
            if (db.exists(k + "look")) { array<string>@ f = db.getString(k + "look").split("|"); if (f.length() >= 4) { paintItem(a, unColor(f[0]), unColor(f[1]), parseFloat(f[2])); info(a).fuel = isWheel(kind) && !db.exists("psi0") ? PSI_GOOD : float(parseFloat(f[3])); } if (db.exists(k + "deco")) lvDressItem(a, lvPooled(db.getInt(k + "deco"))); }
            else paintItem(a, rig.c1[S_CAB], rig.c2[S_CAB], rig.dirt[S_CAB]);
            if (insideKind(kind) && !db.exists("trim")) paintItem(a, coverOf(kind, TRIM_STOCK), secondOf(kind, TRIM_STOCK), 0.f);
        }
        if (onLift) clearUnder(t);
        if (!db.exists("props")) giveSpare(rig, t); else loadProps(db, t);
        if (job.type != J_NONE && job.cargo != "" && stage == 2 && job.type != J_TRAILER && job.type != J_CLEAR) spawnCargo(true);
        if (job.type == J_TAXI || job.type == J_TOW || job.type == J_LIFT || job.type == J_TRAILER) stage = 1;
    }
    console.cVarSet("gfx_sky_time_speed", "24"); console.cVarSet("gfx_sky_time_cycle", "true");          // a day goes by in an hour
    game.setHour(!isNew && db.exists("hour") ? db.getFloat("hour") : 9.5f);
}

/// A truck saved up on the lift comes back down on the floor: move whoever and whatever stood under it out of the way
void clearUnder(BeamClass@ t)
{
    vector3 p = game.getPersonPosition(), l = toTruck(t, p); if (underTruck(rig, l, 0.3f) && p.y < gLift.y + 0.5f) { vector3 g = toGarage(p); game.setPersonPosition(garagePoint(g.x, g.z < 0.f ? -3.f : 3.f)); }
    @things = game.getAllItems(); array<ItemClass@> low; for (uint i = 0; i < things.length(); i++) { vector3 h = things[i].getHalfSize(); if (h.y > 0.15f && things[i].getPosition().y - h.y < gLift.y + 0.25f && underTruck(rig, toTruck(t, things[i].getPosition()), h.z)) low.insertLast(things[i]); }
    for (uint i = 0; i < low.length(); i++) { int f = freeSpot(); vector3 g = toGarage(low[i].getPosition()), w = f >= 0 ? garagePoint(FLOOR_SPOT[f].x, FLOOR_SPOT[f].z) : garagePoint(g.x, g.z < 0.f ? -3.4f : 3.4f); w.y = low[i].getPosition().y; low[i].carryTo(w, low[i].getRotation()); }
}

// ---------------------------------------------------------------- saving

string num(float v) { return formatFloat(v, "", 0, 3); }
string look(color a, color b, float dirt, float extra) { return num(a.r) + "," + num(a.g) + "," + num(a.b) + "|" + num(b.r) + "," + num(b.g) + "," + num(b.b) + "|" + num(dirt) + "|" + num(extra); }
color unColor(string s) { array<string>@ f = s.split(","); return f.length() < 3 ? STOCK1 : color(parseFloat(f[0]), parseFloat(f[1]), parseFloat(f[2]), 1); }
/// Items from saves made before every part came off had other names
string spot(vector3 v) { return num(v.x) + " " + num(v.y) + " " + num(v.z); }
vector3 unSpot(string s) { array<string>@ a = s.split(" "); return a.length() < 3 ? vector3(0, 0, 0) : vector3(float(parseFloat(a[0])), float(parseFloat(a[1])), float(parseFloat(a[2]))); }
string newName(string k)
{
    array<string> A = {"door_L", "door_R", "spring_L", "spring_R", "shock_rear_L", "shock_rear_R", "engine_d4t", "engine_d6t"}, B = {"door_FL", "door_FR", "coil", "coil", "shock", "shock", "engine_d4", "engine_d6"};      // a turbo is a kit on an ordinary engine now
    int i = A.find(k); return i >= 0 ? B[i] : k;
}

/// Miles in two parts: a float alone is only good to a few yards
void saveKm(string k, double km) { int w = int(km); db.setFloat(k, w); db.setFloat(k + "M", float((km - w) * 1000.0)); }
double loadKm(string k) { double v = double(db.getFloat(k)); if (db.exists(k + "M")) v += double(db.getFloat(k + "M")) / 1000.0; return v; }
/// On the lift, or over it: standing along it, whichever way it faces
bool overLift(BeamClass@ t)
{
    vector3 d = t.getVehiclePosition() - gLift, x = gx(); return abs(d.dotProduct(x)) < 1.6f && abs(d.dotProduct(vector3(-x.z, 0, x.x))) < 0.7f && abs(sin((truckYaw(t) - gYaw) * 0.0174533f)) < 0.2f;
}
void save()
{
    BeamClass@ t = actorById(truckId); if (!story || @db == null || @t == null) return;
    db.setInt("version", 2); db.setInt("world", WORLD_NO); db.setBool("goodTires", true); db.setBool("soundTires", true); db.setBool("drainPan", true); db.setVector3("home", G_LIFT); db.setFloat("homeYaw", GARAGE_YAW); db.setFloat("money", money); db.setBool("keys", hasKeys); db.setInt("step", tutStep); db.setInt("frame", rig.frame); db.setInt("tipPath", tipPath); saveKm("odo", rig.odo); saveKm("engineKm", rig.eKm); db.setString("trim", num(rig.trim.r) + "," + num(rig.trim.g) + "," + num(rig.trim.b)); db.setString("panels", panelsText(rig)); db.setString("adj", adjText(rig));
    for (uint i = 0; i < NS; i++) db.setString("slot_" + SL_ID[i], (rig.kind[i] == "" ? "none" : rig.kind[i]) + "|" + look(rig.c1[i], rig.c2[i], rig.dirt[i], rig.cond[i]));
    // where its front axle stands; on the lift it goes back to its place on the floor
    vector3 axle = fromTruck(t, vector3(0, -rig.rideUp(), 0)); float turned = truckYaw(t); bool onLift = overLift(t); if (onLift) { bool nose_in = cos((turned - gYaw) * 0.0174533f) < 0.f; vector3 l = axle - garagePoint(0, 0); axle = garagePoint(nose_in ? clamp(l.dotProduct(gx()), 0.4f, 2.6f) : clamp(l.dotProduct(gx()), -2.6f, -0.4f), 0); turned = gYaw + (nose_in ? 180.f : 0.f); }
    db.setVector3("truckPos", onTheFloor(t, axle)); db.setFloat("truckYaw", turned); db.setBool("truckLift", onLift);
    db.setFloat("fuel", fuelIn(t)); EngineClass@ en = t.getEngine();
    db.setFloat("oil", rig.oil); db.setFloat("oilLife", rig.oilLife); db.setFloat("water", rig.water); db.setFloat("transFluid", rig.fluid); db.setFloat("clutch", rig.clutch); db.setFloat("oilCap", rig.cap);
    if (@en != null) db.setVector3("heat", vector3(en.getCoolantTemp(), en.getOilTemp(), en.getTransmissionTemp()));
    db.setVector3("playerPos", @me == null ? streetPos(pos) : fromTruck(t, vector3(1.3f, 0, 1.6f)));
    for (int i = 0; i < 4; i++) db.setFloat("psi" + i, rig.psi[i]);
    for (uint i = 0; i < rep.length(); i++) db.setInt("rep" + i, rep[i]);
    db.setString("mapShow", lgPack()); db.setInt("jobType", job.type); db.setInt("jobSrc", job.src); db.setString("jobHome", @jobHome() == null ? "none" : jobHome().id); db.setInt("jobDst", job.dst); db.setInt("jobCount", job.count); db.setString("jobCargo", job.cargo == "" ? "none" : job.cargo);
    db.setFloat("jobPay", job.pay); db.setFloat("jobLimit", job.limit); db.setFloat("jobLeft", timeLeft); db.setBool("jobFirst", job.first); db.setInt("jobStage", stage);
    int n = 0; lvPool.resize(0); saveNo.deleteAll();
    for (uint i = 0; i < things.length() && n < 160; i++)
    {
        string k = things[i].getKind(); if (cargoIds.find(things[i].getId()) >= 0 || isStationCan(things[i]) || k == CRANE) continue;
        vector3 p = things[i].getPosition();
        string key = "item" + n; db.setString(key, k); saveNo.set("" + things[i].getId(), n); if (leftUp(p)) p = upTower.at + vector3(0.5f, 0.3f + things[i].getHalfSize().y, 0); db.setVector3(key + "pos", p - vector3(0, things[i].getHalfSize().y, 0)); db.setFloat(key + "yaw", GARAGE_YAW); db.setFloat(key + "cond", info(things[i]).cond);
        Item@ it = info(things[i]); db.setString(key + "look", look(it.c1, it.c2, it.dirt, it.fuel)); db.setString(key + "eng", packEngine(it.eng)); db.setInt(key + "deco", lvPoolAt(it.deco)); db.setInt(key + "seat", seatPlace(things[i].getId())); db.setString(key + "tie", it.tied is rig && it.how != "" ? it.how + "|" + spot(it.ta) + "|" + spot(it.tb) + "|" + spot(it.tc) : "-"); n++;
    }
    saveProps(db); lvSave(db); saveLook(db); savePack(db); saveHouse(db); db.setInt("items", n); db.setString("about", truckLine()); db.setFloat("hour", game.getHour()); db.setBool("shopLight", shopLight); db.setInt("dome", domeMode); db.setBool("duty", duty); db.setFloat("health", health); db.setFloat("awake", awake); db.setFloat("hide", poState >= PO_CHASE ? HIDE_FOR : poHide); db.setInt("day", dayCount); saveFun(db); saveFlats(db); featuresSave(db); db.setBool("radio", radioKeys.find(rigKey) >= 0); db.setString("radioKeys", radioKeysText()); db.setInt("radioAt", radioAt); db.setFloat("radioVol", radioVol); db.setBool("portOn", portOn); db.setFloat("portVol", portVol); db.setVector3("portAt", portAt); db.setBool("yardLight", yardLight); for (int i = 0; i < BAR_N; i++) db.setString("bar" + i, bar_[i] == "" ? "-" : bar_[i]);
    db.setVector3("way", hasWay ? vector3(way.x, 0, way.y) : vector3(-1, 0, -1));
    // which map these places belong to. A game from before 0.4 that plays this file moves the player and leaves this line as it was: then they are places on its map
    db.setString("placed", spot(db.getVector3("playerPos")) + " " + WORLD_NO);
    if (!db.save()) { if (!saveSick) bad("Your game could not be saved. Is something else using the file?"); saveSick = true; } else saveSick = false;
}
bool saveSick = false;
void load()
{
    loadLook(db); loadPack(db); loadHouse(db); money = db.getFloat("money"); loadHomes(db); hasKeys = db.getBool("keys"); tutStep = db.getInt("step");
    tipPath = db.exists("tipPath") ? db.getInt("tipPath") : -1; odo = rig.odo = loadKm("odo"); rig.eKm = db.exists("engineKm") ? loadKm("engineKm") : rig.odo;
    radioKeys.resize(0); radioName = ""; if (db.exists("radioKeys")) radioKeysFrom(db.getString("radioKeys")); else if (db.exists("radio") && db.getBool("radio")) radioKeys.insertLast(rigKey); if (db.exists("radio")) { radioAt = db.getInt("radioAt"); } portId = -1; portLost = 0.f; portOn = db.exists("portOn") && db.getBool("portOn"); if (db.exists("portVol")) { portVol = clamp(db.getFloat("portVol"), 0.f, 1.f); portAt = db.getVector3("portAt"); } radioVol = db.exists("radioVol") ? clamp(db.getFloat("radioVol"), 0.f, 1.f) : 1.f;
    if (db.exists("hide")) { poHide = clamp(db.getFloat("hide"), 0.f, HIDE_FOR); poSeen = db.getVector3("playerPos"); } loadFun(db); loadFlats(db); featuresLoad(db); if (db.exists("day")) { health = clamp(db.getFloat("health"), 0.1f, 1.f); awake = db.getFloat("awake"); dayCount = db.getInt("day"); }
    if (db.exists("duty")) duty = db.getBool("duty");
    if (db.exists("dome")) domeMode = clampI(db.getInt("dome"), 0, 2);
    if (db.exists("bar0")) { shopLight = db.getBool("shopLight"); yardLight = db.getBool("yardLight"); for (int i = 0; i < BAR_N; i++) { bar_[i] = db.getString("bar" + i); if (bar_[i] == "-") bar_[i] = ""; } }
    if (db.exists("way")) { vector3 w = db.getVector3("way"); hasWay = w.x > 0.f; way = v2(w); }
    if (db.getInt("version") >= 2)
    {
        rig.wipe(); rig.frame = db.getInt("frame"); if (db.exists("psi0")) for (int i = 0; i < 4; i++) rig.psi[i] = db.getFloat("psi" + i);
        for (uint i = 0; i < NS; i++)
        {
            if (!db.exists("slot_" + SL_ID[i])) continue; array<string>@ f = db.getString("slot_" + SL_ID[i]).split("|"); if (f.length() < 5) continue;
            f[0] = newName(f[0]); rig.kind[i] = f[0] == "none" || kindOf(f[0]) < 0 ? "" : f[0]; rig.c1[i] = unColor(f[1]); rig.c2[i] = unColor(f[2]); rig.dirt[i] = parseFloat(f[3]); rig.cond[i] = parseFloat(f[4]);
        }
        if (!db.exists("slot_head")) dressMotor(rig); else if (!db.exists("slot_cams")) fillSmall(rig); matchMotor(rig); if (!db.exists("slot_dash")) fillCabin(rig); else if (!db.exists("slot_wipers")) fillWipers(rig); if (!db.exists("slot_sway_F")) fillSway(rig); if (!db.exists("slot_serp_belt")) fillBelt(rig); if (db.exists("adj")) adjFrom(rig, db.getString("adj"));         // from when an engine was one piece
    }
    else loadOld();
    lvLoad(db);
    if (!db.exists("slot_seat_rear")) bodyDefaults(rig);                                    // from before seats and hatch were parts
    dyeRig(rig, db.exists("trim") ? unColor(db.getString("trim")) : TRIM_STOCK); if (db.exists("panels")) panelsFrom(rig, db.getString("panels"));
    if (db.exists("oil")) { rig.oil = db.getFloat("oil"); rig.oilLife = db.getFloat("oilLife"); rig.water = db.getFloat("water"); rig.clutch = db.getFloat("clutch"); rig.cap = db.getFloat("oilCap"); vector3 h = db.getVector3("heat"); rig.tWater = h.x; rig.tOil = h.y; rig.tTrans = h.z; }
    rig.fluid = db.exists("transFluid") ? db.getFloat("transFluid") : -1.f;
    for (uint i = 0; i < rep.length(); i++) rep[i] = db.exists("rep" + i) ? db.getInt("rep" + i) : 0;
    lgUnpack(db.exists("mapShow") ? db.getString("mapShow") : "v"); job.type = db.getInt("jobType"); job.src = db.getInt("jobSrc"); job.dst = db.getInt("jobDst"); job.count = db.getInt("jobCount"); job.cargo = db.getString("jobCargo"); if (job.cargo == "none") job.cargo = "";
    job.pay = db.getFloat("jobPay"); job.limit = db.getFloat("jobLimit"); timeLeft = db.getFloat("jobLeft"); job.first = db.getBool("jobFirst"); stage = db.getInt("jobStage");
    if (job.type == J_REPO || job.type == J_CLEAR || job.type == J_BOUNTY)          // begun again where it starts, everything is still there
    {
        stage = 1; string h = db.exists("jobHome") ? db.getString("jobHome") : ""; if (job.type != J_BOUNTY) { job.src = -1; for (uint i = 0; i < homes.length(); i++) if (homes[i].id == h) job.src = i; } if (job.src < 0 || (job.type == J_BOUNTY && job.src >= int(POLICE_AT.length()))) { Job none; job = none; stage = 0; } else { dropKeys(); startLawJob(); }
    }
    else dropKeys(); if (inTown(job.type) && !dropGood(job.dst)) { Job none; job = none; stage = 0; }
    if (!db.exists("drainPan")) spawnItem("drain_pan", PAN_HOME(), GARAGE_YAW);
    if (!db.exists("soundTires")) { bool poor = false; for (int i = 0; i < 4; i++) { if (!rig.has(S_WHEEL[i])) continue; if (holed(rig.psi[i]) || psiOf(rig.psi[i]) < 28.f || rig.cond[S_WHEEL[i]] < 0.7f) poor = true; rig.psi[i] = PSI_GOOD; rig.cond[S_WHEEL[i]] = max(rig.cond[S_WHEEL[i]], 0.9f); } if (poor) good("Four good tires, on the house. The old ones picked up far too many nails"); }
}

/// A save from before the ladder-frame truck: same truck, same wear, whatever was off stays off
void loadOld()
{
    rig.preset(0); vector3 a = db.getVector3("paint1"), b = db.getVector3("paint2"); rig.paintAll(color(a.x, a.y, a.z, 1), color(b.x, b.y, b.z, 1)); rig.dirtAll(db.getFloat("dirt"));
    string w = db.getString("wheels"), p = db.getString("padsOn"), q = db.getString("parts");
    for (int i = 0; i < 4; i++)
    {
        rig.cond[S_WHEEL[i]] = db.getFloat("tyre" + i); rig.cond[S_PADS[i]] = db.getFloat("pads" + i);
        if (w.substr(i + 1, 1) == "0") rig.kind[S_WHEEL[i]] = "";
        if (p.substr(i + 1, 1) == "0") rig.kind[S_PADS[i]] = "";
    }
    array<string> old = {"hood", "door_FL", "door_FR", "tailgate", "fender_L", "fender_R", "bumper_front", "bumper_rear", "radiator", "coil_L", "coil_R", "shock_L", "shock_R"};
    for (uint i = 0; i < old.length(); i++) { int s = slotOf(old[i]); rig.cond[s] = db.getFloat("part" + i); if (q.substr(i + 1, 1) == "0") rig.kind[s] = ""; }
}

// ---------------------------------------------------------------- every frame

float frameTime = 0.f; bool wasStill = false; bool vDown = false, screenWas = false;
void frameStep(float dt)
{
    now += dt; frameTime = dt < 0.1f ? dt : 0.1f;
    string map = ""; game.getLoadedTerrain(map);
    if (map == "") { if (ready) endGame(); return; }     // main menu: nothing to run
    @actors = game.getAllTrucks(); @things = game.getAllItems();
    if (!ready) { ready = true; begin(); return; }
    CVarClass@ sim = console.cVarFind("sim_state"); bool still = dt <= 0.f || (@sim != null && sim.getInt() == 2);
    if (still) { if (!wasStill) { soundFrame(true); if (story) save(); } wasStill = true; return; }
    wasStill = false;
    soundFrame();
    if (story && tutStep < 0 && job.type == J_NONE && markLabel != "") unmark();
    bool satIn = @me != null; @me = game.getCurrentTruck(); if (satIn && @me == null) { pos = game.getPersonPosition(); cabLeft(); }
    seatFrame();
    if (@me == null) { pos = game.getPersonPosition(); rot = game.getPersonRotation().valueRadians(); fwd = vector3(cos(rot), 0, sin(rot)); }
    else pos = me.getVehiclePosition();
    if (flashTime > 0) flashTime -= dt;
    objTitle = ""; objText = "";
    beginOffers();
    bool v = inputs.isKeyDown(KC_M); if (v && !vDown && screen == SCR_NONE && menuId == "") openMap(); vDown = v;
    feet(dt); gearFrame(dt); peopleFrame(dt); muffleFrame(); natureFrame(dt); cityFrame(dt); if (gLift.x != 0.f) lightsFrame(dt); domeFrame(dt); radioFrame(dt); selfFrame(dt); if (story) { flatsFrame(dt); leaseFrame(dt); } homesFrame(dt); shopsFrame(dt); policeFrame(dt); eventsFrame(dt); roomsFrame(dt); featuresFrame(dt); lvLights(); if (@me == null) updateBar();
    if ((screen != SCR_NONE) != screenWas) { screenWas = screen != SCR_NONE; console.cVarSet("rigit_screen", screenWas ? "true" : "false"); }
    if (screen == SCR_MAP) offId = "";
    if (@actorById(truckId) == null) adoptTruck();
    BeamClass@ t = @me == null ? workTruck() : actorById(truckId);
    for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i])) { EngineClass@ en = actors[i].getEngine(); if (@en != null && (en.isRunning() || en.getCoolantTemp() > 40.f)) { Rig@ r_ = rigOf(actors[i]); if (coopOn && keyOf(r_) != 0 && !game.coopIsMine(keyOf(r_))) continue; engineFrame(r_, actors[i], frameTime); } }

    if (story) stationCans();
    ItemClass@ c = carried(); turnHeld(c);
    if (@c == null) { carryId = -1; hideChain(); }
    else if (@me != null) { carryId = -1; }
    else holdItem(c);
    personFrame(dt); creepFrame(dt);

    if (runNap(dt)) return;
    runGps(dt); panelsFrame(dt); drainFrame(dt); devFrame();
    if (screen != SCR_NONE && @me == null)
    {
        updateLift(dt); updateTutorial(dt); updateJob(dt); offId = ""; if (featuresScreen(dt)) {} else if (screen == SCR_MAP) runMap(dt); else if (screen == SCR_DEV) runDev(dt); else if (screen == SCR_WARD) runWardrobe(dt); else if (screen == SCR_STORE) runStorage(dt); else if (screen == SCR_LIVERY) runLivery(dt); else if (screen == SCR_LEASE) runLease(dt); else if (screen == SCR_TILL) runTill(dt); else if (screen == SCR_PACK) runPack(dt); else runShop(dt); return;
    }
    if (menuId != "")
    {
        updateLift(dt);
        int n = runMenu(); if (n != -1) menuChoice(n);
        drawTop(); drawMark(); drawPrompt(); return;
    }
    bool controls = updateLift(dt);
    if (@me == null)
    {
        if (@t != null) updateTool(t); leanIn(t); tiresFrame(t, dt); bool airing = runAir(dt);
        if (airing) { if (spots.length() > 0) forgetSpots(); eSpent = true; }
        else if (controls) { if (spots.length() > 0) forgetSpots(); }
        else
        {
            if (featuresBusy()) { if (spots.length() > 0) forgetSpots(); featuresOffer(t); } else { aimSpots(t); if (creep) offerItemsLying(); else {
            offerShop(); if (story) offerBoards(); offerSwitches(); offerHouse(); lvOffer();
            if (tool == T_NONE || tool == T_WRENCH) { offerItems(); offerTires(); }
            BeamClass@ at = story ? truckHere() : t; if (@at != null) { panelOn = at.getInstanceId(); offerPanels(at); }          // the doors of any truck, not just your own
            if (@t != null) { offerNap(t); offerSeat(t); } featuresOffer(t); } }
        }
        updateTutorial(dt); funFrame(t, dt); updateJob(dt);
        gasCan(t, dt); serviceEngine(t, dt); drainOffers();
        if (@t != null) workOnBody(t, dt); jackFrame(dt);
        string act = takeAction(dt);
        if (act != "") { doAction(act, t); forgetSpots(); @t = workTruck(); }      // the markers were about how it was before
        if (!creep && !pumping) pushFrame(story ? truckHere() : t, dt); if (creep) dropAside(t); walkHints(t); helpFrame(dt); if (darkT < 0.f) { drawSpots(); drawBar(); drawDip(); }
    }
    else
    {
        if (tool != T_NONE) tool = T_NONE;
        if (!runHitch(me, dt)) fuelInTruck(me, dt); if (hasFrame(me)) { wearTruck(me, dt); tiresFrame(me, dt); } lvOffer();
        updateTutorial(dt); funFrame(actorById(truckId), dt); updateJob(dt); offerNap(me); jackFrame(dt);
        string act = takeAction(dt); if (act != "" && !funAction(act, me) && !napAction(act, me) && !lvAction(act) && !lawAction(act)) hitchAction(act, me);
        bareView = tutStep < 0 && ownEyes(me); if (screen == SCR_NONE) { if (@onBike != null) { theBikes.ride(me, dt); theBikes.dash(me); } else if (!bareView) { drawDash(me); drawCluster(me); } cabFrame(me, dt); }
        helpFrame(dt);
    }
    if (darkT >= 0.f) darkFrame(dt); else if (screen == SCR_MAP) runMap(dt); else if (screen == SCR_DEV) runDev(dt); else if (@me != null && screen == SCR_SHOP) runShop(dt); else if (@me != null && featuresScreen(dt)) {} else if (@me != null && bareView) { sideHint = ""; drawPrompt(); }      // through your own eyes there are gauges and a windshield. Only what you point at and what just happened
    else { drawTop(); if (story) { drawCompass(); drawWanted(); } drawMark(); drawPrompt(); drawMini(); if (story) drawClock(); }
    if (darkT < 0.f && screen == SCR_NONE && !(@me != null && bareView)) featuresDraw(dt);
    drawSelf(dt);
    if (story) { saveTimer -= dt; if (saveTimer <= 0.f) { saveTimer = 20.f; save(); } }
}
/// Races, the fair, camping
void funFrame(BeamClass@ t, float dt)
{
    if (!story || tutStep >= 0) return; dragFrame(t, dt); trialFrame(t, dt); streetFrame(t, dt); fairFrame(t, dt); campFrame(dt); if (carryId < 0) { fairOffers(t); campOffers(); }
}
/// Sandbox: whatever pickup is around becomes the one you can work on
void adoptTruck()
{
    if (story) return;
    float bd = 1e9f; BeamClass@ t = null;
    for (uint i = 0; i < actors.length(); i++) if (isRig(actors[i])) { float d = actors[i].getVehiclePosition().distance(pos); if (d < bd) { bd = d; @t = actors[i]; } }
    if (@t == null) return;
    truckId = t.getInstanceId(); @rig = rigOf(t); applyRig(rig, t);
}
void doAction(string id, BeamClass@ t)
{
    if (featuresAction(id, t)) {}
    else if (id == "drop") putDown();
    else if (id == "bed" && @t != null) loadIntoBed(t);
    else if (id == "inside" && @t != null) loadInside(t);
    else if (id.findFirst("pick:") == 0) { ItemClass@ a = itemById(parseInt(id.substr(5))); if (@a != null) { if (tool != T_NONE && tool != T_WRENCH) tool = T_NONE; pickFrom = a.getPosition(); pickAt = now; game.personTouch(inReach(pickFrom), 0.42f); pickUp(a); } }
    else if (id == "light") { game.personTouch(switchPos() + vector3(0, 1.25f, 0), 0.6f); flipLights(); }
    else if (shopAction(id)) {}
    else if (houseAction(id)) {}
    else if (tireAction(id)) {}
    else if (tieAction(id, t)) {}
    else if (funAction(id, t)) {}
    else if (jackAction(id, t)) {}
    else if (seatAction(id, t)) {}
    else if (lvAction(id)) {}
    else if (panelAction(id, actorById(panelOn))) {}
    else if (napAction(id, t)) {}
    else if (jobAction(id)) {}
    else if (tutorialAction(id)) {}
    else if (engineAction(id, t)) {}
    else if (drainAction(id)) {}
    else wrenchAction(t, id);
}
void menuChoice(int n)
{
    if (menuId == "shop" || menuId == "paint") { if (n >= 0) shopChoice(n); }
    else if (menuId == "tour") tourChoice(n);
    else if (menuId == "police") policeChoice(n);
    else if (menuId == "drag") dragChoice(n);
    else if (menuId == "flat") flatChoice(n);
    else if (menuId == "lift") liftChoice(n);
    else if (menuId == "trials") trialsChoice(n);
    else if (menuId == "street") streetChoice(n);
    else if (menuId == "fairfood") fairFoodChoice(n);
    else if (menuId == "repairs") repairChoice(n);
    else if (menuId == "board") { if (n >= 0) boardChoice(n); }
    else if (!featuresMenu(menuId, n)) closeMenu();
}
void walkHints(BeamClass@ t)
{
    if (@t != null) lockDoors(rigOf(t), t);
    if ((offId != "" && offId.findFirst("panel:") != 0) || sideHint != "" || @t == null) return;
    float d = flat(pos, fromTruck(t, vector3(1.3f, 0, 0)));
    Rig@ r = rigOf(t);
    if (tool == T_WRENCH) { if (@aim == null && d < 2.6f) sideHint = raised(t) || !inGarage(pos) ? "R: put the wrench away" : "Raise the truck to get at what's under it    R: put the wrench away"; return; }
    if (d < 2.6f) sideHint = !r.has(S_CAB) ? "No cab on it    R: wrench" : !r.has(S_SEAT) ? "No seat to sit on    R: wrench" : !hasKeys ? "Locked. The keys must be around here somewhere" : upOnLift(t) ? "Lower the lift to get in    R: wrench" : "ENTER: get in    R: wrench    M: map";
}
