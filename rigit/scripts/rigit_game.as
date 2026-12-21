/// \title RIG IT
/// \brief The game: garage, truck, jobs and the opening tutorial. Loaded automatically.
/// License: GPL-3.0-or-later.

#include "imgui_utils.as"
#include "rigit_places.as"        // gas stations (generated)
#include "rigit_sites.as"         // garage, depots, farm (generated)
#include "rigit_parts_data.as"    // removable parts (generated)
#include "rigit_core.as"
#include "rigit_item_defs.as"      // shapes and weights (generated)
#include "rigit_items.as"
#include "rigit_truck.as"
#include "rigit_lift.as"
#include "rigit_shop.as"
#include "rigit_jobs.as"
#include "rigit_tutorial.as"

bool ready = false; string mapName = ""; float recover = 0.f; bool enterTold = false;

void main() {}

/// The map is gone (back to the main menu): forget everything that lived on it, so the next start is clean
void endGame()
{
    ready = false; story = false; closeMenu(); Job none; job = none; stage = 0; board.resize(0); boardAt = -1; boardSeed = -1;
    cargoIds.resize(0); cargoHealth.resize(0); @rider = null; riderIn = false; wreckId = -1;
    @me = null; @db = null; @markNode = null; @keyProp = null; markLabel = ""; objText = ""; objTitle = ""; flashTime = 0; liftGoing = 0;
    for (uint i = 0; i < rep.length(); i++) rep[i] = 0;
    console.cVarSet("rigit_story", "false");
}

void begin()
{
    game.getLoadedTerrain(mapName); defineItems(); @things = game.getAllItems(); canId.resize(0);
    CVarClass@ mp = console.cVarFind("mp_state");
    bool online = @mp != null && mp.getInt() != 0;
    resetTruckState();
    truckId = -1; carryId = -1; liftId = -1; tool = T_NONE; tutStep = -1; hasKeys = true; money = 0; @keyProp = null; @markNode = null; markBroken = false; itemInfo.deleteAll();
    for (uint i = 0; i < DEPOT_TOWN.length(); i++) if (DEPOT_TOWN[i] == "Redfield") REDFIELD = i;
    story = mapName == "Calder County" && !online;
    sandbox = !story;
    console.cVarSet("rigit_story", story ? "true" : "false");
    if (story) startStory();
    else if (mapName == "Rig It Test Level") 
    {
        gLift = vector3(517, 0.02f, 470); gYaw = 0.f; money = 9999;
        for (uint i = 0; i < ITEM_KINDS.length(); i++) spawnItem(ITEM_KINDS[i], vector3(534 + (i % 7) * 2.6f, 0.05f, 484 + (i / 7) * 2.6f), 0);
    }
    game.log("[RigIt] map " + mapName + (story ? ", story" : ", sandbox"));
}

void startStory()
{
    gLift = G_LIFT; gYaw = GARAGE_YAW;
    @db = LocalStorageClass("rigit_story", "game", "Savegames");
    CVarClass@ fresh = console.cVarFind("rigit_new_game");
    bool isNew = (@fresh != null && fresh.getBool()) || !db.exists("version");
    console.cVarSet("rigit_new_game", "false");
    float yaw = GARAGE_YAW; vector3 at = G_TRUCK; float fuel = 0.f;
    if (isNew) setupTutorial();
    else
    {
        load();
        at = db.getVector3("truckPos"); yaw = db.getFloat("truckYaw"); fuel = db.getFloat("fuel");
    }
    if (flat(at, G_LIFT) < 6.f) { at = vector3(at.x, G_TRUCK.y + 0.35f, at.z); }
    BeamClass@ t = game.spawnTruck("rigit_pickup.truck", at, vector3(0, yaw, 0));
    if (@t == null) { game.log("[RigIt] FATAL: no pickup"); return; }
    truckId = t.getInstanceId(); actors.insertLast(t);
    setFuel(t, fuel);
    applyTruck(t); t.setParkingBrake(true);
    if (isNew)
    {
        game.setPersonPosition(G_START); game.setPersonRotation(radian(atan2(G_BENCH.z - G_START.z, G_BENCH.x - G_START.x)));
        ItemClass@ w = spawnItem("wheel", G_WHEEL + vector3(0, 0.05f, 0), GARAGE_YAW + 90, 0.5f); if (@w != null) { paintItem(w, paint1, paint2, 0.7f); w.carryTo(G_WHEEL + vector3(0, 0.14f, 0), quaternion(radian(1.5708f), vector3(0, 0, 1))); }
        spawnItem("gascan", G_CAN + vector3(0, 0.05f, 0), GARAGE_YAW);
    }
    else
    {
        game.setPersonPosition(db.getVector3("playerPos"));
        int n = db.getInt("items");
        for (int i = 0; i < n; i++)
        {
            string k = "item" + i; vector3 p = db.getVector3(k + "pos");
            ItemClass@ a = spawnItem(db.getString(k), p, db.getFloat(k + "yaw"), db.getFloat(k + "cond"));
            if (@a != null && PT_KEY.find(db.getString(k)) >= 0) paintItem(a, paint1, paint2, dirt);
        }
        if (job.type != J_NONE && job.cargo != "" && stage == 2) spawnCargo(true);
        if (job.type == J_TAXI || job.type == J_TOW) stage = 1;
    }
    game.setCaelumTime(9.f * 3600.f);
}

// ---------------------------------------------------------------- saving

string bits(array<bool>@ a) { string s = "b"; for (uint i = 0; i < a.length(); i++) s += a[i] ? "1" : "0"; return s; }
void unbits(string s, array<bool>@ a) { for (uint i = 0; i < a.length() && i + 1 < s.length(); i++) a[i] = s.substr(i + 1, 1) == "1"; }
void saveList(string k, array<float>@ a) { for (uint i = 0; i < a.length(); i++) db.setFloat(k + i, a[i]); }
void loadList(string k, array<float>@ a) { for (uint i = 0; i < a.length(); i++) a[i] = db.getFloat(k + i); }

void save()
{
    BeamClass@ t = actorById(truckId); if (!story || @db == null || @t == null) return;
    db.setInt("version", 1); db.setFloat("money", money); db.setBool("keys", hasKeys); db.setInt("step", tutStep);
    db.setString("wheels", bits(wheelOn)); db.setString("padsOn", bits(padsOn)); db.setString("parts", bits(partOn));
    saveList("tyre", tyre); saveList("pads", pads); saveList("part", partCond); db.setFloat("dirt", dirt); db.setFloat("odo", odo);
    db.setVector3("paint1", vector3(paint1.r, paint1.g, paint1.b)); db.setVector3("paint2", vector3(paint2.r, paint2.g, paint2.b));
    vector3 n0 = t.getNodePosition(0);
    // the spawn point is where the truck's origin would be on the ground, not where the lift holds it
    db.setVector3("truckPos", flat(t.getVehiclePosition(), gLift) < 4.f ? G_TRUCK : vector3(n0.x, n0.y + 0.3f, n0.z)); db.setFloat("truckYaw", flat(t.getVehiclePosition(), gLift) < 4.f ? GARAGE_YAW : truckYaw(t));
    db.setFloat("fuel", fuelIn(t));
    db.setVector3("playerPos", @me == null ? pos : fromTruck(t, vector3(0.6f, 0, 1.9f)));
    for (uint i = 0; i < rep.length(); i++) db.setInt("rep" + i, rep[i]);
    db.setInt("jobType", job.type); db.setInt("jobSrc", job.src); db.setInt("jobDst", job.dst); db.setInt("jobCount", job.count); db.setString("jobCargo", job.cargo == "" ? "none" : job.cargo);
    db.setFloat("jobPay", job.pay); db.setFloat("jobLimit", job.limit); db.setFloat("jobLeft", timeLeft); db.setBool("jobFirst", job.first); db.setInt("jobStage", stage);
    int n = 0;
    for (uint i = 0; i < things.length() && n < 60; i++)
    {
        string k = things[i].getKind(); if (cargoIds.find(things[i].getId()) >= 0 || isStationCan(things[i])) continue;
        vector3 p = things[i].getPosition();
        string key = "item" + n; db.setString(key, k); db.setVector3(key + "pos", p - vector3(0, things[i].getHalfSize().y, 0)); db.setFloat(key + "yaw", GARAGE_YAW); db.setFloat(key + "cond", info(things[i]).cond); n++;
    }
    db.setInt("items", n);
    db.save();
}
void load()
{
    money = db.getFloat("money"); hasKeys = db.getBool("keys"); tutStep = db.getInt("step");
    unbits(db.getString("wheels"), wheelOn); unbits(db.getString("padsOn"), padsOn); unbits(db.getString("parts"), partOn);
    loadList("tyre", tyre); loadList("pads", pads); loadList("part", partCond); dirt = db.getFloat("dirt"); odo = db.getFloat("odo");
    vector3 a = db.getVector3("paint1"), b = db.getVector3("paint2"); paint1 = color(a.x, a.y, a.z, 1); paint2 = color(b.x, b.y, b.z, 1);
    for (uint i = 0; i < rep.length(); i++) rep[i] = db.getInt("rep" + i);
    job.type = db.getInt("jobType"); job.src = db.getInt("jobSrc"); job.dst = db.getInt("jobDst"); job.count = db.getInt("jobCount"); job.cargo = db.getString("jobCargo"); if (job.cargo == "none") job.cargo = "";
    job.pay = db.getFloat("jobPay"); job.limit = db.getFloat("jobLimit"); timeLeft = db.getFloat("jobLeft"); job.first = db.getBool("jobFirst"); stage = db.getInt("jobStage");
}

// ---------------------------------------------------------------- every frame

void frameStep(float dt)
{
    now += dt;
    string map = ""; game.getLoadedTerrain(map);
    if (map == "") { if (ready) endGame(); return; }     // main menu: nothing to run
    @actors = game.getAllTrucks(); @things = game.getAllItems();
    if (!ready) { ready = true; begin(); return; }
    if (dt <= 0.f) return;
    if (story && tutStep < 0 && job.type == J_NONE && markLabel != "") unmark();
    @me = game.getCurrentTruck();
    if (@me == null) { pos = game.getPersonPosition(); rot = game.getPersonRotation().valueRadians(); fwd = vector3(cos(rot), 0, sin(rot)); }
    else pos = me.getVehiclePosition();
    if (flashTime > 0) flashTime -= dt;
    objTitle = ""; objText = "";
    beginOffers();
    if (@actorById(truckId) == null) adoptTruck();
    BeamClass@ t = actorById(truckId);

    if (story) stationCans();
    ItemClass@ c = carried();
    if (@c == null) carryId = -1;
    else if (@me != null) { carryId = -1; }
    else holdItem(c);

    if (menuId != "")
    {
        updateLift(dt);
        int n = runMenu(); if (n != -1) menuChoice(n);
        drawTop(); drawMark(); drawPrompt(); return;
    }
    bool controls = updateLift(dt);
    if (@me == null)
    {
        if (@t != null) updateTool(t);
        if (!controls)
        {
            if (@t != null) offerTruck(t);
            offerShop(); if (story) offerBoards();
            if (tool == T_NONE || tool == T_WRENCH) offerItems();
        }
        updateTutorial(dt); updateJob(dt);
        gasCan(t, dt);
        if (@t != null) workOnBody(t, dt);
        string act = takeAction(dt);
        if (act != "") doAction(act, t);
        walkHints(t);
    }
    else
    {
        if (tool != T_NONE) tool = T_NONE;
        fuelInTruck(me, dt); if (me.getInstanceId() == truckId) wearTruck(me, dt);
        updateTutorial(dt); updateJob(dt);
        drawDash(me);
        if (story) towHome(me, dt);
    }
    drawTop(); drawMark(); drawPrompt();
    if (story) { saveTimer -= dt; if (saveTimer <= 0.f) { saveTimer = 20.f; save(); } }
}
/// Sandbox: whatever pickup is around becomes the one you can work on
void adoptTruck()
{
    if (story) return;
    float bd = 1e9f;
    for (uint i = 0; i < actors.length(); i++) if (isKind(actors[i], "rigit_pickup")) { float d = actors[i].getVehiclePosition().distance(pos); if (d < bd) { bd = d; truckId = actors[i].getInstanceId(); } }
    BeamClass@ t = actorById(truckId); if (@t != null) applyTruck(t);
}
void doAction(string id, BeamClass@ t)
{
    if (id == "drop") putDown();
    else if (id == "bed" && @t != null) loadIntoBed(t);
    else if (id.findFirst("pick:") == 0) { ItemClass@ a = itemById(parseInt(id.substr(5))); if (@a != null) { if (tool != T_NONE) tool = T_NONE; pickUp(a); } }
    else if (shopAction(id)) {}
    else if (jobAction(id)) {}
    else if (tutorialAction(id)) {}
    else if (@t != null) truckAction(t, id);
}
void menuChoice(int n)
{
    if (menuId == "shop" || menuId == "paint") { if (n >= 0) shopChoice(n); }
    else if (menuId == "board") { if (n >= 0) boardChoice(n); }
    else closeMenu();
}
void walkHints(BeamClass@ t)
{
    if (offId != "" || sideHint != "" || @t == null) return;
    float d = flat(pos, fromTruck(t, vector3(0.6f, 0, 0.45f)));
    if (d < 2.6f) sideHint = !hasKeys ? "Locked. The keys must be around here somewhere" : tool == T_WRENCH ? "Wrench out    R: put it away" : "ENTER: get in    R: wrench    V: map";
}
/// Hold Backspace: a tow back to the garage, truck set upright
void towHome(BeamClass@ t, float dt)
{
    if (t.getInstanceId() != truckId || !inputs.isKeyDown(KC_BACKSPACE)) { recover = 0; return; }
    recover += dt; offId = "tow"; offHold = 0; offText = "Calling a tow home, $50  " + barText(recover / 2.f);
    if (recover < 2.f) return;
    recover = -3.f; if (money >= 50) money -= 50; else money = 0;
    vector3 at = garagePoint(17, 0, 0.6f); vector3 p = db.getVector3("truckPos");
    float f = fuelIn(t); int old = truckId;
    if (job.type != J_NONE && !job.first) failJob("Towed home, job lost"); else if (job.first) { failJob("Towed home. Halvorsen will wait"); }
    game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}});
    removeActor(old);
    BeamClass@ n = game.spawnTruck("rigit_pickup.truck", at, vector3(0, GARAGE_YAW, 0));
    if (@n == null) return;
    truckId = n.getInstanceId(); actors.insertLast(n); setFuel(n, f < 3.f ? 3.f : f); applyTruck(n); n.setParkingBrake(true); lastPosOk = false;
    game.setPersonPosition(garagePoint(13, 4)); good("Home again. The tow driver said nothing, but you could tell");
}
