// Rig It: the county fair on weekends. Food, a high striker, the demolition derby, a car show on Sundays and fireworks on Saturday nights. And camping,
// any night: a fire, a tent, breakfast is up to you. Included by rigit_game.as.

bool fairOpen() { float h = game.getHour(); return weekend() && h >= 10.f && h < 23.5f; }
vector3 fairDeep() { return levelled(DERBY_AT - DERBY_DESK); }
/// A place on the fairground: x along its front, z into it, as the world tools have it
vector3 fairAt(float x, float z) { vector3 p = FAIR_GATE + FAIR_ACROSS * x + fairDeep() * (z - 46.f); p.y = game.getSurfaceHeight(vector3(p.x, FAIR_GATE.y + 1.2f, p.z)); return p; }
const array<float> FOOD_X = {-88.f, -61.f, -34.f, -7.f, 20.f}, GAME_X = {-79.f, -52.f, -25.f, 2.f};
const array<string> FF = {"Corn dog", "Funnel cake", "Lemonade"}; const array<float> FF_COST = {5, 6, 3};
array<int> crowd; float crowdLook = 0.f, fairSaid = 0.f; int saidDay = -1;

// ---- floodlights: over the booths, over the ring, at the gate, or over the start of the drag strip. Whichever place you are at
array<int> flood; const array<float> FL_X = {-22.f, -68.f, 72.f, 0.f}, FL_Z = {59.f, 59.f, 100.f, 28.f}, FL_R = {34.f, 34.f, 40.f, 30.f};
void floodFrame()
{
    float dark = darkness(), a = flat(pos, FAIR_GATE), b = flat(pos, DRAG_START); bool strip = b < a, on = dark > 0.05f && (strip ? b < 420.f : a < 420.f && fairOpen()); if (!on && flood.length() == 0) return;
    if (flood.length() == 0) for (uint i = 0; i < 4; i++) flood.insertLast(game.addLamp(pos, color(0.6f, 0.58f, 0.52f, 1), 58.f));
    for (uint i = 0; i < 4; i++)
    {
        game.setLamp(flood[i], on); if (!on) { game.lightPool("flood" + i, "rigit_spot", pos, fwd, 0, 1, 1, 1, 0.f); continue; } vector3 c = strip ? DRAG_START + dgAlong() * (i * 32.f - 26.f) : fairAt(FL_X[i], FL_Z[i]); float r = strip ? 26.f : FL_R[i], k = 0.16f + 0.62f * dark;
        game.aimLamp(flood[i], c + vector3(0, 9.f, 0), vector3(0, 0, 0)); game.tintLamp(flood[i], color(k, k * 0.96f, k * 0.86f, 1)); vector3 d(1, 0, 0); game.lightPool("flood" + i, "rigit_spot", c - d * r, d, 0.f, r * 2.f, r * 2.f, r * 2.f, dark * 0.75f);
    }
}
void fairFrame(BeamClass@ t, float dt)
{
    float d = flat(pos, FAIR_GATE); bool open = fairOpen(); if (story && tutStep < 0 && saidDay != dayCount && weekend() && game.getHour() > 9.f && game.getHour() < 20.f) { saidDay = dayCount; if (flashTime <= 0.f) say(dayCount % 7 == 5 ? "Saturday: county fair, demolition derby, fireworks at 9" : "Sunday: county fair, demolition derby, car show until 5", 6.f); }
    fireworksFrame(dt); floodFrame(); if (d > 700.f && crowd.length() == 0 && dbState == 0) return; crowdLook -= dt;
    if (crowdLook <= 0.f)
    {
        crowdLook = 0.6f; if ((!open || d > 260.f) && crowd.length() > 0) { for (uint i = 0; i < crowd.length(); i++) letGo(crowd[i]); crowd.resize(0); }
        if (open && d < 220.f && crowd.length() < 14)
        {
            uint i = crowd.length(); float x = i % 3 == 0 ? FOOD_X[(i / 3) % FOOD_X.length()] : i % 3 == 1 ? GAME_X[(i / 3) % GAME_X.length()] : -20.f + 4.7f * i, z = i % 3 == 2 ? 71.f + (i * 7) % 15 : 62.6f; vector3 p = fairAt(x + game.rangeRandom(-1.6f, 1.6f), z + game.rangeRandom(0.f, 1.6f)), q = fairAt(x, i % 3 == 2 ? z + 3.f : 68.f);
            int m = game.addPerson("", p, atan2(q.z - p.z, q.x - p.x)); if (m >= 0) { game.directPerson(m, 0, p, atan2(q.z - p.z, q.x - p.x)); crowd.insertLast(m); } else crowdLook = 3.f;
        }
    }
    if (open && d < 190.f) playLoop("crowd", fairAt(clamp((pos - FAIR_GATE).dotProduct(FAIR_ACROSS), -80.f, 25.f), 76.f), 0.5f); derbyFrame(t, dt); swingFrame(dt);
}
void fairOffers(BeamClass@ t)
{
    if (menuId != "" || raceOn()) return; bool foot = @me == null, still = @t != null && abs(t.getSpeed()) < 0.6f;
    if (flat(pos, DRAG_DESK) < (foot ? 3.2f : 11.f) && (foot ? on(DRAG_DESK + levelled(DRAG_END - DRAG_START) * 1.9f + vector3(0, 1.3f, 0), 1.5f) : still)) offer("drag", "Sign up for a run", 0.6f);
    if (flat(pos, FAIR_GATE) > 260.f) return; bool open = fairOpen();
    if (flat(pos, DERBY_DESK) < (foot ? 4.f : 12.f) && (foot ? on(DERBY_DESK + fairDeep() * 2.4f + vector3(0, 2.2f, 0), 2.6f) : still)) { if (open) offer("derby", "Enter the demolition derby, $60", 0.6f); else if (sideHint == "") sideHint = "Demolition derby: weekends from 10"; }
    if (!foot && still && flat(pos, SHOW_AT) < 38.f) { float h = game.getHour(); if (dayCount % 7 == 6 && h >= 10.f && h < 17.f && shownDay != dayCount) offer("show", "Enter your truck in the car show, $15", 0.6f); else if (sideHint == "") sideHint = shownDay == dayCount ? "You've been judged. Next show is on Sunday" : "Car show: Sundays from 10 to 5"; }
    if (!foot || !open || swingT >= 0.f) return; for (uint i = 0; i < FOOD_X.length(); i++) if (flat(pos, fairAt(FOOD_X[i], 64.8f)) < 2.4f && on(fairAt(FOOD_X[i], 66.5f) + vector3(0, 1.4f, 0), 1.6f)) offer("fairfood", "Something fried", 0.6f); for (uint i = 0; i < GAME_X.length(); i++) if (flat(pos, fairAt(GAME_X[i], 64.8f)) < 2.4f && on(fairAt(GAME_X[i], 66.5f) + vector3(0, 1.4f, 0), 1.6f)) offer("striker", "Try the high striker, $2", 0.6f);
}
bool funAction(string id, BeamClass@ t)
{
    if (id == "drag") { openDrag(); return true; } if (id == "street") { openStreet(); return true; } if (id == "fairfood") { openMenu("fairfood", "FRIED THINGS"); menuNote = "Everything here has been in hot oil at least once. The lemonade too, probably."; for (uint i = 0; i < FF.length(); i++) menuLine(FF[i], cash(FF_COST[i])); return true; }
    if (id == "striker") { if (spend(2, "a swing")) { swingT = 0.f; swingHit = -1.f; tool = T_NONE; } return true; } if (id == "derby") { enterDerby(t); return true; } if (id == "show") { if (@t != null && spend(15, "the entry")) { shownDay = dayCount; goDark("Three men walk around it. Twice.", "show", 0.f); } return true; } return campAction(id, t);
}
void fairFoodChoice(int n) { if (n < 0) return; if (!spend(FF_COST[n], lower(FF[n]))) return; closeMenu(); fed = max(fed, n == 2 ? 120.f : 420.f); health = min(1.f, health + (n == 2 ? 0.05f : 0.15f)); play("pick", pos); good(FF[n] + ". " + (n == 0 ? "On a stick, like it should be" : n == 1 ? "There's sugar on your shirt until Tuesday" : "Sour enough to wake the dead")); }

// ---- the high striker: stop the needle near the top
float swingT = -1.f, swingHit = -1.f;
void swingFrame(float dt)
{
    if (swingT < 0.f) return; swingT += dt; float f = 0.5f - 0.5f * cos(swingT * 5.2f); standStill(); eSpent = eSpent || eEdge;
    if (swingHit < 0.f && swingT > 0.6f && eEdge) { swingHit = f; swingT = 100.f; play("clang", pos, f > 0.93f ? 1.f : 0.35f); }
    float show = swingHit >= 0.f ? swingHit * clamp((swingT - 100.f) * 2.2f, 0.f, 1.f) : f; DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 a(DS.x * 0.5f - 26.f * U, DS.y * 0.24f), z(52 * U, 420 * U); ImGui::SetNextWindowPos(a - vector2(200, 60) * U); ImGui::SetNextWindowSize(z + vector2(400, 150) * U); bool open = true; ImGui::Begin("rigit_swing", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    dl.AddRectFilled(a - vector2(6, 6) * U, a + z + vector2(6, 6) * U, rgb(0x14191d, 0.92f), 8 * U); dl.AddRectFilled(a, a + vector2(z.x, z.y * 0.07f), rgb(0xffd152), 3 * U); dl.AddRectFilled(a + vector2(0, z.y * (1.f - show)), a + z, show > 0.93f ? rgb(0xffd152) : rgb(0xd8402c), 3 * U); txtMid(F_HEAD, 30, a + vector2(z.x * 0.5f, z.y + 30 * U), C_WHITE, swingHit < 0.f ? "E: swing!" : show > 0.93f ? "DING!" : f0(show * 100.f)); ImGui::End();
    if (swingHit >= 0.f && swingT > 101.6f) { if (swingHit > 0.93f) { money += 15.f; play("cash"); good("Ding! +$15 and a stuffed bear you give to a kid"); } else say(swingHit > 0.7f ? "\"So close!\" He says that to everybody" : "\"My grandmother hits harder.\"", 3.f); swingT = -1.f; }
}

// ---------------------------------------------------------------- the demolition derby

int dbState = 0, dbOut = 0; float dbT = 0.f, dbStuck = 0.f, dbLong = 0.f; array<int> dbCar; array<Ogre::SceneNode@> dbSmoke; const float DB_R = 24.f;
void enterDerby(BeamClass@ t)
{
    string w = raceProblem(); if (w != "") { bad(w); return; } if (@t == null) return; if (loadCount(t) > 0) { bad("Take everything out of the bed first. It would come out by itself"); return; } if (!spend(60, "the entry")) return; clearDerby(); dbState = 1; dbT = 0.f; dbOut = 0; const array<string> C = {"sedan", "wagon", "hatch", "coupe", "sedan", "suv"};
    for (uint i = 0; i < C.length(); i++) { float a = 6.2832f * (i + 0.5f) / C.length(); vector3 p = DERBY_AT + FAIR_ACROSS * (cos(a) * 17.f) + fairDeep() * (sin(a) * 19.f), d = levelled(DERBY_AT - p); p.y = DERBY_AT.y + 0.12f; int id = game.addUnit(C[i], p, yawOf(d)); if (id >= 0) { dbCar.insertLast(id); dbSmoke.insertLast(null); } } good("You're in. Drive into the ring. Hit them with your back end, the radiator is in front");
}
void clearDerby() { for (uint i = 0; i < dbCar.length(); i++) game.removeUnit(dbCar[i]); for (uint i = 0; i < dbSmoke.length(); i++) hideNode(dbSmoke[i]); dbCar.resize(0); dbSmoke.resize(0); dbState = 0; }
void endDerby(bool won, string why) { float p = won ? 650.f : 45.f * dbOut; if (p > 0.f) { money += p; play("cash"); } if (won) good("Last one rolling! +" + cash(p)); else bad(why + (p > 0.f ? ". " + dbOut + " of them went out before you, " + cash(p) : "")); dbState = 3; dbT = 0.f; unmark(); saveSoon(); }
void derbyFrame(BeamClass@ t, float dt)
{
    if (dbState == 0) return; if (@t == null) { clearDerby(); return; } float d = flat(t.getVehiclePosition(), DERBY_AT), v = t.getNodeVelocity(0).length(); objTitle = "DEMOLITION DERBY"; if (d > 420.f) { clearDerby(); unmark(); return; }
    if (dbState == 1)
    {
        vector3 ring = DERBY_AT; mark(ring, "Derby ring"); objText = "Drive into the ring through the gap under the sign and stop near the middle."; if (d < 12.f && v < 0.6f && @me != null) dbT += dt; else dbT = 0.f; if (dbT > 0.7f) { dbState = 2; dbT = -3.6f; dbStuck = 0.f; } return;
    }
    if (dbState == 2)
    {
        int was = int(ceil(-dbT)); dbT += dt; int is_ = int(ceil(-dbT)); unmark(); if (dbT < 0.f) { objText = "Get ready."; if (dbT > -3.f) { bigText("" + is_, color(1, 0.85f, 0.35f, 1)); if (is_ != was) play("beep_low", ear(), 0.7f); } return; }
        if (dbT - dt < 0.f) { play("beep_high", ear(), 0.8f); for (uint i = 0; i < dbCar.length(); i++) game.arenaUnit(dbCar[i], DERBY_AT, DB_R + (i % 3) * 1.2f, 32.f + (i * 7) % 9); } if (dbT < 1.2f) bigText("GO", color(0.5f, 1, 0.5f, clamp(1.6f - dbT, 0.f, 1.f)));
        int alive = 0; dbOut = 0; for (uint i = 0; i < dbCar.length(); i++) { bool live = game.unitState(dbCar[i]) >= 0 && game.unitHp(dbCar[i]) > 0.f; if (live) alive++; else { dbOut++; smokeOver(i); } }
        dbStuck = v < 0.5f ? dbStuck + dt : max(0.f, dbStuck - dt * 3.f); objText = alive + (alive == 1 ? " car" : " cars") + " still rolling." + (dbStuck > 6.f ? "\nMove! " + f0(max(0.f, 16.f - dbStuck)) : ""); if (alive == 0) { endDerby(true, ""); return; }
        if (d > DB_R + 26.f || @me == null) { endDerby(false, "You left the ring"); return; } if (dbStuck > 16.f) endDerby(false, "They count you out"); else if (dbT > 420.f) endDerby(false, "Time. The judges give it to somebody's nephew"); return;
    }
    dbT += dt; for (uint i = 0; i < dbCar.length(); i++) if (game.unitHp(dbCar[i]) <= 0.f) smokeOver(i); else if (dbT < 1.f) game.orderUnit(dbCar[i], 0, DERBY_AT, 0.f); objText = "It's over. The ring gets cleaned up when you leave."; if (d > 75.f || dbT > 60.f) clearDerby();
}
void smokeOver(uint i)
{
    vector3 p = game.unitAt(dbCar[i]); if (p.y < -500.f) return; if (@dbSmoke[i] == null) @dbSmoke[i] = spawnProp("rigit_fx_puff.mesh", p, 0.f); if (@dbSmoke[i] == null) return; float k = (now * 0.6f + i * 0.37f); k -= floor(k); float s = 0.5f + 1.7f * k; dbSmoke[i].setPosition(p + vector3(0.3f * sin(now + i), 1.1f + 2.4f * k, 0.3f * cos(now * 0.8f + i))); dbSmoke[i].setScale(vector3(s, s, s)); dbSmoke[i].setVisible(true);
}

// ---------------------------------------------------------------- the car show

int shownDay = -1;
void judge()
{
    float shape = 0.f, clean = 0.f; int n = 0, extra = 0; for (uint s = 0; s < NS; s++) { if (!rig.has(s)) { if (!slOpt(rig, s)) shape -= 0.4f; continue; } n++; shape += rig.cond[s]; clean += 1.f - rig.dirt[s]; if (plainPart(rig.kind[s]) != rig.kind[s] || SL_ID[s] == "lift" || SL_ID[s].findFirst("flare") == 0 || (isWheel(rig.kind[s]) && rig.kind[s] != "wheel")) extra++; if (rig.deco[s] != "") extra++; }
    BeamClass@ t = actorById(truckId); float bent = @t == null ? 0.f : (t.getBent(0) + t.getBent(1) + t.getBent(2)) / 3.f, score = 40.f * clamp(shape / max(1, n), 0.f, 1.f) + 25.f * clamp(clean / max(1, n), 0.f, 1.f) + min(25.f, extra * 2.2f) + (turboOn(rig) ? 5.f : 0.f) + 5.f - 45.f * clamp(bent * 2.f, 0.f, 1.f); score = clamp(score, 3.f, 100.f);
    int place = 1; for (int i = 0; i < 6; i++) if (game.rangeRandom(38.f, 88.f) > score) place++; const array<string> P = {"", "First", "Second", "Third"}; const array<float> W = {0, 500, 240, 110}; string s = f0(score) + " points";
    if (place <= 3) { money += W[place]; play("cash"); good(P[place] + " place, " + s + "! +" + cash(W[place])); } else bad(s + ", number " + place + " of 7. \"" + (bent > 0.12f ? "Was it in the derby yesterday?" : clean / max(1, n) < 0.6f ? "They have invented water, you know." : shape / max(1, n) < 0.6f ? "It has... character." : "Nice. A bit plain.") + "\""); saveSoon();
}

// ---------------------------------------------------------------- fireworks, Saturday at nine

class Shell { Ogre::SceneNode@ node; vector3 at, vel; float t = 0.f, up = 0.f; int colour = 0; bool open = false, heard = false; } array<Shell@> shells; float shellIn = 0.f; const array<string> FW = {"fred", "fgold", "fblue", "fgreen", "fwhite"};
bool fireworksOn() { float h = game.getHour(); return story && dayCount % 7 == 5 && h >= 21.f && h < 22.f; }
void fireworksFrame(float dt)
{
    float d = flat(pos, FIREWORKS_AT); if (fireworksOn() && d < 5000.f && shells.length() < 9) { shellIn -= dt; if (shellIn <= 0.f) { bool end_ = game.getHour() > 21.88f; shellIn = game.rangeRandom(end_ ? 0.15f : 0.5f, end_ ? 0.6f : 2.2f); Shell s; s.at = FIREWORKS_AT; s.vel = vector3(game.rangeRandom(-9.f, 9.f), game.rangeRandom(58.f, 82.f), game.rangeRandom(-9.f, 9.f)); s.up = game.rangeRandom(1.7f, 2.4f); s.colour = int(game.rangeRandom(0.f, FW.length() - 0.01f)); @s.node = spawnProp("rigit_marker_rocket.mesh", s.at, 0.f); if (d < 700.f) play("fw_launch", s.at, 0.8f); shells.insertLast(s); } }
    for (int i = int(shells.length()) - 1; i >= 0; i--)
    {
        Shell@ s = shells[i]; s.t += dt; if (!s.open) { s.at = s.at + s.vel * dt; s.vel = s.vel * (1.f - 0.35f * dt); s.vel.y -= 9.8f * dt; if (@s.node != null) { s.node.setPosition(s.at); s.node.setScale(vector3(1.f, 5.f, 1.f)); } if (s.t > s.up) { s.open = true; s.t = 0.f; hideNode(s.node); @s.node = spawnProp("rigit_marker_" + FW[s.colour] + ".mesh", s.at, game.rangeRandom(0.f, 360.f)); } continue; }
        if (!s.heard && s.t > min(d, 1200.f) / 340.f) { s.heard = true; play("fw_boom", s.at, clamp(1.2f - d / 3500.f, 0.1f, 1.f)); if (s.colour == 1 && d < 900.f) later("fw_crackle", 0.5f, s.at, 0.8f); }
        float k = s.t / 2.3f; if (k >= 1.f && (s.heard || k > 3.f)) { hideNode(s.node); shells.removeAt(i); continue; } if (@s.node == null) continue; if (k >= 1.f) { s.node.setVisible(false); continue; } float r = 46.f * (1.f - pow(2.71828f, -4.2f * k)) + 1.f; if (k > 0.72f) r *= 1.f; s.node.setPosition(s.at - vector3(0, 30.f * k * k, 0)); s.node.setScale(vector3(r, r * (1.f - 0.15f * k), r)); s.node.setVisible(k < 0.75f || int(now * 22.f) % 2 == 0);
    }
}

// ---------------------------------------------------------------- camping

int fireAt = -1, tentAt = -1, fireLamp = -1; float fireLeft = 0.f; Ogre::SceneNode@ fireWood = null; Ogre::SceneNode@ fireFlame = null; Ogre::SceneNode@ tentNode = null;
int nearSpot(const array<vector3> &in P, float reach) { int b = -1; for (uint i = 0; i < P.length(); i++) { float d = flat(pos, P[i]); if (d < reach) { reach = d; b = i; } } return b; }
void showCamp()
{
    if (fireAt >= 0 && @fireWood == null) { vector3 p = CAMP_RING[fireAt]; p.y = game.getSurfaceHeight(p + vector3(0, 1.f, 0)); @fireWood = spawnProp("rigit_firewood.mesh", p, 20.f); @fireFlame = spawnProp("rigit_flame.mesh", p + vector3(0, 0.16f, 0), 0.f); }
    if (tentAt >= 0 && @tentNode == null) { vector3 p = CAMP_PAD[tentAt], r = CAMP_RING[tentAt]; p.y = game.getSurfaceHeight(p + vector3(0, 1.f, 0)); @tentNode = spawnProp("rigit_tent.mesh", p, yawOf(levelled(r - p))); }
}
void packCamp() { hideNode(fireWood); hideNode(fireFlame); hideNode(tentNode); @fireWood = null; @fireFlame = null; @tentNode = null; fireAt = tentAt = -1; if (fireLamp >= 0) game.setLamp(fireLamp, false); }
bool byFire() { return fireAt >= 0 && fireLeft > 0.f && flat(pos, CAMP_RING[fireAt]) < 5.f; }
void campFrame(float dt)
{
    if (fireAt < 0 && tentAt < 0) return; vector3 c = CAMP_RING[fireAt >= 0 ? fireAt : tentAt]; if (flat(pos, c) > 450.f) { packCamp(); return; } showCamp(); if (fireAt < 0) return;
    fireLeft -= dt; bool lit = fireLeft > 0.f; if (@fireFlame != null) { fireFlame.setVisible(lit); float f = 1.f + 0.12f * sin(now * 13.f) + 0.08f * sin(now * 21.f + 1.f), die = clamp(fireLeft / 40.f, 0.25f, 1.f); fireFlame.setScale(vector3(0.95f * die, f * die, 0.95f * die)); fireFlame.setOrientation(yawQ(now * 70.f % 360.f)); }
    if (fireLamp < 0) fireLamp = game.addLamp(c, color(0.7f, 0.42f, 0.18f, 1), 13.f); game.setLamp(fireLamp, lit); if (!lit) return; float k = (0.14f + 0.62f * darkness()) * (0.90f + 0.10f * sin(now * 11.f) * sin(now * 7.3f)); game.aimLamp(fireLamp, c + vector3(0, 0.9f, 0), vector3(0, 0, 0)); game.tintLamp(fireLamp, color(k, k * 0.60f, k * 0.26f, 1)); game.lightPool("camp", "rigit_spot", c - fwd * 6.f, fwd, 0.f, 12.f, 12.f, 12.f, darkness() * 0.5f); playLoop("campfire", c + vector3(0, 0.4f, 0), 0.7f);
    if (byFire()) { health = min(1.f, health + dt * 0.004f); awake = max(0.f, awake - dt * 0.004f); }
}
void campOffers()
{
    if (@me != null || menuId != "") return; int r = nearSpot(CAMP_RING, 2.8f), p = nearSpot(CAMP_PAD, 3.4f);
    if (r >= 0 && (fireAt != r || fireLeft <= 0.f) && on(CAMP_RING[r] + vector3(0, 0.15f, 0), 0.65f)) offer("campfire", "Light a fire, $3 for the wood", 0.5f, 0.6f);
    if (p >= 0 && !on(CAMP_PAD[p] + vector3(0, 0.45f, 0), 1.25f)) p = -1; if (p >= 0 && tentAt != p) offer("camptent", "Pitch the tent, $12 a night", 0.55f, 0.9f); else if (p >= 0) offer("campsleep", "Sleep in the tent until morning", 0.45f, 0.8f);
}
bool campAction(string id, BeamClass@ t)
{
    if (id == "campfire") { if (!spend(3, "firewood")) return true; int r = nearSpot(CAMP_RING, 3.2f); if (r < 0) return true; if (fireAt >= 0 && fireAt != r) { int keep = tentAt; packCamp(); tentAt = keep; } fireAt = r; fireLeft = 1500.f; play("fw_crackle", CAMP_RING[r], 0.4f); say("The county thanks you for not burning down the forest"); saveSoon(); return true; }
    if (id == "camptent") { if (!spend(12, "the camp site")) return true; int p = nearSpot(CAMP_PAD, 3.8f); if (p < 0) return true; hideNode(tentNode); @tentNode = null; tentAt = p; play("bed_down", pos, 0.6f); say("It stands. Two poles left over, but it stands"); saveSoon(); return true; }
    if (id == "campsleep") { startNap(3, null); return true; } return false;
}
void resetFair() { flood.resize(0); crowd.resize(0); saidDay = shownDay = -1; shells.resize(0); dbCar.resize(0); dbSmoke.resize(0); swingT = -1.f; fireAt = tentAt = fireLamp = -1; @fireWood = null; @fireFlame = null; @tentNode = null; }
void saveFun(LocalStorageClass@ d) { d.setFloat("dgBest", dgBest); for (uint i = 0; i < trBest.length(); i++) d.setFloat("trial" + i, trBest[i]); d.setInt("shown", shownDay); d.setInt("tent", tentAt); d.setInt("fire", fireLeft > 0.f ? fireAt : -1); }
void loadFun(LocalStorageClass@ d) { if (!d.exists("dgBest")) return; dgBest = d.getFloat("dgBest"); for (uint i = 0; i < trBest.length(); i++) if (d.exists("trial" + i)) trBest[i] = d.getFloat("trial" + i); shownDay = d.getInt("shown"); tentAt = d.getInt("tent"); fireAt = d.getInt("fire"); if (tentAt >= int(CAMP_PAD.length())) tentAt = -1; if (fireAt >= int(CAMP_RING.length())) fireAt = -1; if (fireAt >= 0) fireLeft = 700.f; }
