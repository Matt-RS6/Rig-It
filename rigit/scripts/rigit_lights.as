// Rig It: lamps and their switches, the flashlight, and what lights up by itself after dark. Included by rigit_game.as.
#include "rigit_lamp_defs.as"      // where the street lamps hang (generated)

bool shopLight = true, yardLight = false, torchOn = false, fWas = false, qSwitch = false;
int lampA = -1, lampB = -1, lampYard = -1, torch = -1; float flicker = 0.f, shopK = -1.f, yardK = -1.f; int nightWas = -1;
const array<string> GI = {"wall", "trim", "roof", "floor", "wood", "dark", "yellow", "red", "steel", "asphalt", "green", "blue", "white", "skin", "siding", "oldwall", "oldfloor", "oldroof"};
const array<string> SIGNS = {"garage", "shop", "depot", "jobs", "parts", "paint", "supply", "outfit", "flats"};
vector3 switchPos() { return garagePoint(8.4f, 3.68f); }
void resetLights() { domeLamp = -1; @domeLens = null; domeK = 0.f; lampA = lampB = lampYard = torch = lampRoad = -1; roadOn = false; roadAge = 0.f; shopK = yardK = -1.f; nightWas = -1; torchOn = false; flicker = 0.f; }

// ---- the light on the headliner: OFF, DOOR (while one is open) or AUTO (also for a while after you got in, and when you turn the engine off)
const array<string> DOME = {"OFF", "DOOR", "AUTO"}; int domeMode = 2, domeLamp = -1; float domeK = 0.f, domeStay = 0.f; bool domeRan = false, domeSat = false; Ogre::SceneNode@ domeLens = null;
vector3 domePlace(Rig@ r) { if (isKumo(r)) return vector3(1.56f, r.kind[S_CAB] == "cab_kumo_coupe" ? 1.315f : 1.355f, 0.f); return vector3(1.46f, isVan(r.kind[S_CAB]) ? 1.985f : 1.741f, 0.f); }
bool cabDoorOpen(Rig@ r)
{
    for (int p = PN_DOOR; p < PN_N; p++) { if (p == PN_BED) continue; int s = pnSlot(r, p); if (s >= 0 && r.has(s) && r.gap[p] > 0.12f) return true; }
    int b = game.getPersonBoarding(); return b >= 2 || !r.has(slotOf("door_FL"));
}
void domeFrame(float dt)
{
    BeamClass@ t = @me != null ? me : actorById(truckId); if (@t == null || !hasFrame(t)) { if (domeLamp >= 0) game.setLamp(domeLamp, false); if (@domeLens != null) domeLens.setVisible(false); return; }
    Rig@ r = rigOf(t); if (!r.has(S_CAB)) return; EngineClass@ e = t.getEngine(); bool runs = @e != null && e.isRunning(), sat = @me != null, open = cabDoorOpen(r);
    if (open || (domeRan && !runs) || sat != domeSat) domeStay = 12.f; if (runs && domeStay > 1.f && !open) domeStay = 1.f; domeRan = runs; domeSat = sat; domeStay -= dt;
    bool on = r.has(slotOf("battery")) && (domeMode == 1 ? open : domeMode == 2 ? open || domeStay > 0.f : false); domeK = clamp(domeK + (on ? dt * 5.f : -dt * 1.4f), 0.f, 1.f);
    if (domeLamp < 0) domeLamp = game.addLamp(pos, color(0.5f, 0.46f, 0.38f, 1), 3.4f); game.setLamp(domeLamp, domeK > 0.02f); if (domeK <= 0.02f) { if (@domeLens != null) domeLens.setVisible(false); return; }
    vector3 at = fromTruck(t, domePlace(r)); float k = domeK * (0.16f + 0.50f * darkness()); game.aimLamp(domeLamp, at - truckTurn(t) * vector3(0, 0.12f, 0), vector3(0, 0, 0)); game.tintLamp(domeLamp, color(k, k * 0.92f, k * 0.75f, 1));
    if (@domeLens == null) @domeLens = spawnProp("rigit_dome_lens.mesh", at, 0.f); if (@domeLens != null) { domeLens.setPosition(at); domeLens.setOrientation(truckTurn(t)); domeLens.setVisible(domeK > 0.3f); }
}
void lightsFrame(float dt)
{
    if (lampA < 0)
    {
        color warm(0.62f, 0.59f, 0.52f, 1); lampTint = -1.f;
        lampA = game.addLamp(garagePoint(-4.5f, 0, 4.2f), warm, 15.f); lampB = game.addLamp(garagePoint(4.5f, 0, 4.2f), warm, 15.f);
        lampYard = game.addLamp(garagePoint(11.5f, 0, 5.2f), warm, 22.f); torch = game.addLamp(pos, color(1.f, 0.97f, 0.88f, 1), 30.f, 46.f); game.setLamp(torch, false);
    }
    // now and then say it all again, in case the game has read a material anew
    glowAge += dt; if (glowAge > 2.5f) { glowAge = 0.f; shopK = yardK = lampTint = -1.f; nightWas = -1; }
    // fluorescent tubes take a moment to make up their minds
    float k = shopLight && shopMine() ? 1.f : 0.f; if (flicker > 0.f) { flicker -= dt; if (shopLight && int(flicker * 17.f) % 3 != 0) k = 0.12f; }
    if (k != shopK)
    {
        shopK = k; for (uint i = 0; i < GI.length(); i++) game.glowMaterial("rigit_gi_" + GI[i], 0.10f + 0.92f * k);
        game.glowMaterial("rigit_gi_lamp", 0.10f + 0.90f * k); game.setLamp(lampA, k > 0.5f); game.setLamp(lampB, k > 0.5f);
    }
    bool yard_ = yardLight && shopMine(); float y = yard_ ? 1.f : 0.f; if (y != yardK) { yardK = y; game.glowMaterial("rigit_yard_lamp", 0.10f + 0.90f * y); game.setLamp(lampYard, yard_); }
    // signs, windows and street lamps have a sensor
    int night = isDark() ? 1 : 0;
    if (night != nightWas)
    {
        nightWas = night; for (uint i = 0; i < SIGNS.length(); i++) game.glowMaterial("rigit_sign_" + SIGNS[i], night == 1 ? 0.75f : 0.15f);
        nightTown(night == 1);
    }
    // the darker it is, the more a lamp does for the eye
    float dark = darkness(); if (abs(dark - lampTint) > 0.03f)
    {
        lampTint = dark; float w = 0.60f + 0.32f * dark; color c(w, w * 0.95f, w * 0.84f, 1); game.tintLamp(lampA, c); game.tintLamp(lampB, c); game.tintLamp(lampYard, c);
    }
    game.lightPool("yard", "rigit_spot", garagePoint(11.5f, 0, 0.5f) - gx() * 11.f, gx(), 0.f, 22.f, 22.f, 22.f, yard_ ? dark * 0.6f : 0.f);
    // F on foot: flashlight
    bool f = inputs.isKeyDown(KC_F); if (f && !fWas && @me == null && screen == SCR_NONE && menuId == "") toggleTorch(); fWas = f;
    if (torchOn && @me != null) toggleTorch();
    vector3 aim = game.getCameraDirection(); float down = clamp(-aim.y, 0.05f, 0.95f), reach = clamp(1.3f / down * sqrt(1.f - down * down), 0.6f, 16.f);
    game.lightPool("torch", "rigit_spot", pos + vector3(0, 0.3f, 0), aim, reach * 0.35f, reach * 1.9f + 1.2f, 1.2f + reach * 0.4f, 1.8f + reach * 0.9f, torchOn ? (shopLight && inGarage(pos) ? 0.2f : 0.6f) * dark : 0.f);
    // what the headlights of the nearest trucks paint on the road
    for (uint i = 0; i < beams.length(); i++) beams[i] = false;
    array<BeamClass@> all = game.getAllTrucks(); int n = 0;
    for (uint i = 0; i < all.length() && n < 6 && dark > 0.02f; i++)
    {
        BeamClass@ t = all[i]; if (@t == null || !t.getHeadlightsVisible() || t.getNodeCount() < 40 || flat(t.getPosition(), pos) > 160.f) continue;
        vector3 ahead = t.getOrientation() * vector3(0, 0, -1); game.lightPool("beam" + n, "rigit_beam", t.getPosition() + ahead * 2.2f, ahead, 0.6f, 60.f, 3.4f, 30.f, dark * 0.85f); beams[n] = true; n++;
    }
    for (uint i = 0; i < beams.length(); i++) if (!beams[i]) game.lightPool("beam" + i, "rigit_beam", pos, fwd, 0, 1, 1, 1, 0.f);
    trafficBeams(dark); roadLamp(dark, dt);
    if (torchOn) { vector3 d = game.getCameraDirection(); game.aimLamp(torch, pos + vector3(0, 1.35f, 0) + fwd * 0.35f, d); }
}
/// The four nearest cars of the traffic throw light on the road as well
array<ItemClass@> litCar(4); float litTick = 0.f;
void trafficBeams(float dark)
{
    litTick -= 0.016f; if (dark < 0.05f) { if (litTick < -1.f) return; litTick = -2.f; for (uint i = 0; i < litCar.length(); i++) { @litCar[i] = null; game.lightPool("car" + i, "rigit_beam", pos, fwd, 0, 1, 1, 1, 0.f); } return; }
    if (litTick <= 0.f)
    {
        litTick = 0.4f; array<float> best(litCar.length()); for (uint i = 0; i < best.length(); i++) { best[i] = 95.f; @litCar[i] = null; } array<ItemClass@>@ all = game.getTrafficCars(); vector3 eye = game.getCameraPosition(), look = game.getCameraDirection();
        for (uint i = 0; i < all.length(); i++)
        {
            ItemClass@ c = all[i]; if (@c == null || c.isRemoved()) continue; vector3 d = c.getPosition() - eye; float l = flat(c.getPosition(), eye); if (l > 95.f || (l > 25.f && d.dotProduct(look) < 0.f)) continue;
            for (uint k = 0; k < best.length(); k++) if (l < best[k]) { best.insertAt(k, l); best.removeLast(); litCar.insertAt(k, @c); litCar.removeLast(); break; }
        }
    }
    for (uint i = 0; i < litCar.length(); i++)
    {
        ItemClass@ c = litCar[i]; if (@c == null || c.isRemoved()) { game.lightPool("car" + i, "rigit_beam", pos, fwd, 0, 1, 1, 1, 0.f); continue; }
        vector3 a = c.getRotation() * vector3(1, 0, 0); game.lightPool("car" + i, "rigit_beam", c.getPosition() + a * 2.f, a, 0.6f, 38.f, 2.8f, 20.f, dark * 0.6f);
    }
}
float glowAge = 0.f; array<bool> beams(6); float lampTint = -1.f;
vector3 gx() { vector3 d = garagePoint(1, 0) - garagePoint(0, 0); d.y = 0; return d; }
/// 0 by day, 1 at night, in between at dawn and dusk
/// The street lamps burn sodium, warm and orange. The pools on the ground are in the map; the nearest lamp lights what stands or drives under it, too
int lampRoad = -1; bool roadOn = false; float roadAge = 0.f; array<int> lampRow; const float LAMP_TILE = 512.f; const int LAMP_WIDE = 128;
void sortLamps()        // which ones are on which tile, so that nobody has to look through fifteen thousand
{
    uint n = LAMP_AT.length() / 3; lampRow.resize(LAMP_WIDE * LAMP_WIDE + 1); for (uint i = 0; i < lampRow.length(); i++) lampRow[i] = 0; lampNo.resize(n);
    for (uint i = 0; i < n; i++) lampRow[lampTile(LAMP_AT[i*3] * 0.1f, LAMP_AT[i*3+2] * 0.1f) + 1]++; for (uint i = 1; i < lampRow.length(); i++) lampRow[i] += lampRow[i-1];
    array<int> at = lampRow; for (uint i = 0; i < n; i++) { int k = lampTile(LAMP_AT[i*3] * 0.1f, LAMP_AT[i*3+2] * 0.1f); lampNo[at[k]] = i; at[k]++; }
}
array<int> lampNo;
int lampTile(float x, float z) { int a = int(x / LAMP_TILE), b = int(z / LAMP_TILE); a = a < 0 ? 0 : a > LAMP_WIDE - 1 ? LAMP_WIDE - 1 : a; b = b < 0 ? 0 : b > LAMP_WIDE - 1 ? LAMP_WIDE - 1 : b; return a * LAMP_WIDE + b; }
void roadLamp(float dark, float dt)
{
    if (dark < 0.03f) { if (roadOn) { roadOn = false; game.setLamp(lampRoad, false); } return; }
    roadAge -= dt; if (roadAge > 0.f) return; roadAge = 0.1f; if (lampRow.length() == 0) sortLamps();
    vector3 p = @me != null ? me.getPosition() : pos; float best = 24.f; vector3 at; int last = -1;
    for (int c = 0; c < 4; c++)
    {
        int k = lampTile(p.x + (c < 2 ? -24.f : 24.f), p.z + (c % 2 == 0 ? -24.f : 24.f)); if (k == last) continue; last = k;
        for (int i = lampRow[k]; i < lampRow[k+1]; i++) { int j = lampNo[i] * 3; vector3 q(LAMP_AT[j] * 0.1f, LAMP_AT[j+1] * 0.1f, LAMP_AT[j+2] * 0.1f); float d = flat(p, q); if (d < best && abs(q.y - p.y) < 14.f) { best = d; at = q; } }
    }
    bool on_ = best < 23.9f; if (on_ != roadOn) { roadOn = on_; if (lampRoad >= 0) game.setLamp(lampRoad, on_); } if (!on_) return;
    if (lampRoad < 0) lampRoad = game.addLamp(at, color(1, 1, 1, 1), 15.f); game.aimLamp(lampRoad, at, vector3(0, 0, 0)); game.tintLamp(lampRoad, color(1.05f * dark, 0.58f * dark, 0.17f * dark, 1));
}
float darkness() { float h = game.getHour(); return clamp(h < 12.f ? (5.6f - h) / 1.8f : (h - 18.8f) / 1.8f, 0.f, 1.f); }
void toggleTorch() { torchOn = !torchOn; game.setLamp(torch, torchOn); play("switch", pos + vector3(0, 1.2f, 0), 0.6f); }
void nightTown(bool on)
{
    for (uint i = 0; i < NIGHT_MATS.length() && i < NIGHT_GLOW.length(); i++) game.glowMaterial(NIGHT_MATS[i], on ? NIGHT_GLOW[i] : 0.f);
}
// the towns' windows, shop signs, street lamps and the light they throw on the ground
const array<string> NIGHT_MATS = {"rigit_b_wbrick", "rigit_b_wtan", "rigit_b_wstone", "rigit_b_wconc", "rigit_b_wglass", "rigit_b_parts", "rigit_b_signs", "rigit_b_roads", "rigit_b_guide", "rigit_b_names", "rigit_lamp_pool", "rigit_gas_pool", "rigit_lamp_halo", "rigit_car_rest", "rigit_b_v"};
const array<float> NIGHT_GLOW = {0.8f, 0.8f, 0.8f, 0.8f, 0.7f, 0.85f, 0.9f, 0.9f, 1.f, 0.95f, 0.9f, 0.9f, 0.8f, 1.f, 0.95f};
/// The two switches beside the garage door
void offerSwitches()
{
    if (!shopMine()) return;
    vector3 s = switchPos(); bool q = inputs.isKeyDown(KC_Q), edge = q && !qSwitch; qSwitch = q;
    if (flat(pos, s) > 1.35f || carryId >= 0 || !on(garagePoint(8.96f, 3.68f, 1.275f), 0.24f)) return;
    offer("light", shopLight ? "Shop lights off" : "Shop lights on", 0.15f); sideHint = yardLight ? "Q: yard light off" : "Q: yard light on";
    if (edge) { yardLight = !yardLight; play("switch", s, 0.9f); saveSoon(); }
}
void flipLights() { shopLight = !shopLight; flicker = shopLight ? 0.9f : 0.f; play("switch", switchPos(), 0.9f); saveSoon(); }
