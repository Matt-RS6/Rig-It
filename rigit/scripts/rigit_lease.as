// Rig It: houses full of apartments. In the lobby there is a leasing office (or a board with the plans): pick a floor, pick an apartment, look at it, rent or buy it.
// Upstairs there is nothing until somebody rides up: then the engine builds that floor, the whole hallway with everybody's door, and the one apartment you came for
// (gameplay/Interiors, OpenUpstairs). Open another door you may open, and that apartment takes its place. Included by rigit_game.as.

const array<string> UP_KIND = {"studio", "one bedroom", "two bedroom", "penthouse", "walk-up"}, UP_TITLE = {"Studio", "One bedroom", "Two bedrooms", "Penthouse", "One bedroom"}, UP_NOTE = {"One room for everything, and a bathroom", "Living room, bedroom, kitchen, bath", "Two bedrooms, two baths, a kitchen with a table", "The whole corner. A piano, a pool table, and nobody above you", "Living room, bedroom, kitchen, bath. No elevator, good knees"};
const array<float> UP_WIDE = {4.6f, 7.4f, 11.f, 15.f, 7.4f}, UP_ASK = {0.62f, 1.f, 1.55f, 3.6f, 0.9f}; const float UP_DEEP = 7.8f, STOREY = 3.2f;
class Tower { vector3 at; string name = ""; float wide_ = 0.f, deep = 0.f, first = 0.f, front = 0.f; int floors = 0, all = 0; uint seed = 0; bool high = false, walk = false; }
Tower@ upTower = null, leaseOf = null; int upRoom = -1, upLev = 0, upSlot = 0, leLev = 0, leSlot = -1, wantLev = 0, wantSlot = 0; vector3 upBed, upFloor; float leaseTick = 0.f; array<string> liftTo; string leaseTold = "";

Tower@ towerOf(int room)
{
    vector3 a = game.roomPoint(room, "lift"); if (a.length() < 1.f) return null; float n = game.roomBlock(room, 3); if (n < 1.f) return null; Tower t; t.at = a; t.wide_ = game.roomBlock(room, 0); t.deep = game.roomBlock(room, 1); t.first = game.roomBlock(room, 2); t.front = game.roomBlock(room, 4); t.floors = int(n);
    t.high = t.floors >= 9; t.walk = game.roomKind(room) == "flats"; t.name = game.roomName(room); if (t.name == "") t.name = "APARTMENTS"; t.seed = mixed(uint(int(a.x)), uint(int(a.z))); for (int i = 0; i < t.floors; i++) t.all += onFloor(t, i); return t;
}
/// The small ones at the bottom, the big ones at the top
int kindOn(Tower@ t, int lev) { if (t.walk) return 4; if (t.high && lev == t.floors - 1) return 3; float x = float(lev) / t.floors; if (!t.high) return lev == t.floors - 1 && t.floors > 2 ? 2 : (t.seed >> 3) % 3 == 0 && lev % 2 == 0 ? 0 : 1; return x < 0.5f ? 0 : x < 0.82f ? 1 : 2; }
/// How many lie along that side of the house. The front and the back take the corners
int lieAlong(Tower@ t, int lev, int side) { float w = UP_WIDE[kindOn(t, lev)], l = side % 2 == 0 ? t.wide_ - 0.4f : t.deep - 2.f * UP_DEEP - 0.6f; return l < w ? 0 : int(l / w); }
int onFloor(Tower@ t, int lev) { int n = 0; for (int s = 0; s < 4; s++) n += lieAlong(t, lev, s); return n; }
/// Which side, and how far from its middle
bool slotAt(Tower@ t, int lev, int slot, int &out side, float &out off, float &out each) { side = 0; off = 0.f; each = 0.f; for (int s = 0; s < 4; s++) { int n = lieAlong(t, lev, s); if (slot < n) { side = s; float l = s % 2 == 0 ? t.wide_ : t.deep - 2.f * UP_DEEP; each = l / n; off = (slot + 0.5f) * each - l * 0.5f; return true; } slot -= n; } return false; }
int floorNo(int lev) { int n = lev + 2; return n >= 13 ? n + 1 : n; }                                  // there is no 13th floor. Nobody talks about it
string doorNo(Tower@ t, int lev, int slot) { return kindOn(t, lev) == 3 ? "PH" + (slot + 1) : "" + (floorNo(lev) * 100 + slot + 1); }
bool lived(Tower@ t, int lev, int slot) { return mixed(t.seed, uint(lev * 64 + slot)) % 100 < (kindOn(t, lev) == 3 ? 50 : 76); }
Flat@ upFlat(vector3 lobby, int lev, int slot) { for (uint i = 0; i < flats.length(); i++) if (flats[i].up && flats[i].lev == lev && flats[i].slot == slot && flat(flats[i].at, lobby) < 3.f && abs(flats[i].at.y - lobby.y) < 3.f) return flats[i]; return null; }
float upRent(Tower@ t, int lev) { return floor(flatRent(t.at) * UP_ASK[kindOn(t, lev)] * (t.high ? 1.12f + 0.011f * lev : 1.f) / 5.f + 0.5f) * 5.f; }
const array<string> WAYS = {"north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"};
string facesTo(Tower@ t, int side) { float a = t.front + side * 1.5707963f, b = bearingTo(vector2(cos(a), sin(a))); while (b < 0.f) b += 360.f; return WAYS[int(b / 45.f + 0.5f) % 8]; }
bool upstairs() { return upRoom >= 0; } int upHall() { return upRoom + 1; }
bool atUpBed(vector3 p) { return upRoom >= 0 && flat(p, upBed) < 2.f && abs(p.y - upBed.y) < 2.5f; }
/// Where a saved game puts you when you are up there: the lobby
vector3 streetPos(vector3 p) { return upRoom >= 0 ? upTower.at : p; }

// ---------------------------------------------------------------- the elevator

void rideUp(Tower@ t, int lev, int slot) { @upTower = t; wantLev = lev; wantSlot = slot; if (screen != SCR_NONE) closeScreen(); play("switch", pos, 0.5f); goDark(kindOn(t, lev) == 3 ? "All the way up" : "Floor " + floorNo(lev), "lift up", 0.f, 1.5f); }
void turnTo3(vector3 d) { game.setPersonRotation(radian(atan2(d.z, d.x))); }
/// The engine builds the floor with that apartment open. false: it can't
bool openFloor(int lev, int slot)
{
    int lobby = game.nearRoom(upTower.at, 3.f, "lift"), side; float off, each; if (lobby < 0 || !slotAt(upTower, lev, slot, side, off, each)) return false; int k = kindOn(upTower, lev); leaveTenant();
    upRoom = game.openUpstairs(lobby, UP_KIND[k], int(mixed(upTower.seed, uint(lev * 64 + slot + 7)) % 1000), slot, lieAlong(upTower, lev, 0), lieAlong(upTower, lev, 1), lieAlong(upTower, lev, 2), lieAlong(upTower, lev, 3), upTower.first + lev * STOREY, k == 3 ? 0 : floorNo(lev) * 100, upTower.walk); if (upRoom < 0) return false;
    upLev = lev; upSlot = slot; upBed = bedOf(upRoom); upFloor = game.roomPoint(upHall(), "lift"); roomTick = 0.f; flatIn = -1; return true;
}
/// Is it lying about up there?
bool leftUp(vector3 p) { return upRoom >= 0 && p.y > upFloor.y - 0.5f && p.y < upFloor.y + 2.8f && flat(p, upFloor) < 45.f && game.roomAt(p) >= upRoom; }
/// Down again. The floor goes away, so what you put down in your apartment waits in the cabinet there, and anything else beside the elevator in the lobby
void leaveFloor()
{
    if (upRoom < 0) return; leaveTenant(); Flat@ f = upFlat(upTower.at, upLev, upSlot); array<ItemClass@>@ all = game.getAllItems(); array<ItemClass@> down; int kept = 0;
    for (uint i = 0; i < all.length(); i++) { ItemClass@ a = all[i]; vector3 p = a.getPosition(); if (a.getId() == carryId || !leftUp(p)) continue; Item@ it = info(a); if (@f != null && @it != null && game.roomAt(p) == upRoom && storable(it) && cargoIds.find(a.getId()) < 0 && f.store.length() < STORE_N) { f.store.insertLast(storeLine(it)); dropItem(a.getId()); kept++; } else down.insertLast(a); }
    game.leaveUpstairs(); upRoom = -1; flatIn = -1; roomTick = 0.f; for (uint i = 0; i < down.length(); i++) down[i].carryTo(upTower.at + vector3((i % 3) * 0.5f - 0.5f, 0.3f + (i / 9) * 0.5f, ((i / 3) % 3) * 0.5f - 0.5f), down[i].getRotation());
    if (down.length() > 0) say("What you left up there is in the lobby, by the " + (upTower.walk ? "stairs" : "elevator"), 5.f); else if (kept > 0) say("What you put down up there is in your cabinet", 4.f);
}
void liftRide(bool up)
{
    if (!up) { if (upRoom < 0) return; standThere(upTower.at + vector3(0, 0.05f, 0)); leaveFloor(); saveSoon(); return; }
    if (!openFloor(wantLev, wantSlot)) { bad(upTower.walk ? "The door upstairs is stuck. Try again" : "The elevator is stuck. Try again"); return; }
    standThere(upFloor + vector3(0, 0.05f, 0)); turnTo3(game.roomPointLook(upHall(), "lift")); tnWait = game.rangeRandom(3.f, 12.f); if (!upTower.walk) { game.setHallDoor(1000, true); liftOpen = 2.6f; play("lift_bell", upFloor + vector3(0, 2.f, 0), 0.6f); }
    string no = doorNo(upTower, upLev, upSlot); if (@upFlat(upTower.at, upLev, upSlot) == null) say("Apartment " + no + " is on this floor, the number is on the door. The papers are by the bed", 6.f); else say("Home sweet home. Number " + no, 3.f);
}
/// Another door on this floor: yours, or one that is for rent
void swapFlat(int slot)
{
    vector3 was = game.hallDoorAt(slot, -0.9f); if (!openFloor(upLev, slot)) { bad("The door is stuck. Try again"); return; } vector3 is_ = game.hallDoorAt(slot, -0.9f);
    if (flat(was, is_) > 0.1f) { is_.y += 0.05f; standThere(is_); turnTo3(game.hallDoorAt(slot, 1.f) - is_); } game.setHallDoor(slot, true); play("door_open", game.hallDoorAt(slot, 0.f) + vector3(0, 1.f, 0), 0.6f);
}
bool mayOpen(int slot) { return slot == upSlot || @upFlat(upTower.at, upLev, slot) != null || !lived(upTower, upLev, slot); }
float liftOpen = 0.f;

// ---------------------------------------------------------------- the neighbors

const array<string> KNOCK = {"\"Who is it?\" ... \"Nobody's home!\"", "\"We already have a truck, thank you.\"", "The TV gets quieter. Then louder.", "\"If this is about the noise, it was the neighbors.\"", "Somebody walks to the door, looks, and walks away", "\"Leave it on the mat!\"", "\"Wrong number, pal.\"", "A dog barks. Then a man barks", "Nothing. But the light under the door goes out"};
const array<string> HALLO = {"\"Evening.\"", "\"You the new one? Good luck with the water pressure.\"", "\"Hold the elevator? No? Fine.\"", "\"Somebody's parked in my space again.\"", "\"You didn't hear a drum set last night, did you?\"", "\"Nice boots. Wipe them.\"", "\"Laundry's out of order. Again.\"", "\"Is that your truck out there? It's leaking. Something.\""};
int tnId = -1, tnSlot = -1, tnStep = 0; bool tnHome = false, tnSaid = false; float tnWait = 8.f, tnT = 0.f; int knocks = 0;
void leaveTenant() { if (tnId >= 0) game.removePerson(tnId); if (tnSlot >= 0 && upRoom >= 0) { game.setHallDoor(tnSlot, false); game.setHallDoor(1000, false); } tnId = -1; tnSlot = -1; tnStep = 0; tnWait = game.rangeRandom(14.f, 45.f); }
void tnDoor(int d, bool open) { if (game.isHallDoorOpen(d) == open) return; game.setHallDoor(d, open); vector3 a = game.hallDoorAt(d, 0.f) + vector3(0, 1.2f, 0); if (d >= 1000) { if (open) play("lift_bell", a, 0.5f); play("lift_door", a, 0.5f); } else play(open ? "door_open" : "door_shut", a, 0.5f); }
/// true: there
bool tnWalk(vector3 to, float pace = 1.35f) { vector3 at = game.personAt(tnId); if (flat(at, to) < 0.5f) return true; game.directPerson(tnId, 1, game.hallWay(at, to), pace); return false; }
/// Somebody comes home with the elevator, or goes out: a door opens, they walk, a door shuts
void tenantFrame(float dt)
{
    if (liftOpen > 0.f) { liftOpen -= dt; if (liftOpen <= 0.f && tnStep == 0) { game.setHallDoor(1000, false); play("lift_door", upFloor + vector3(0, 1.f, 0), 0.4f); } }
    if (tnStep == 0)
    {
        tnWait -= dt; if (tnWait > 0.f || roomNow != upHall()) return; float h = game.getHour(); tnWait = game.rangeRandom(14.f, 45.f) * (h < 6.f || h > 23.f ? 3.f : 1.f); array<int> can; for (int i = 0, n = onFloor(upTower, upLev); i < n; i++) if (!mayOpen(i) && game.hallDoorAt(i, 0.f).length() > 1.f) can.insertLast(i);
        if (can.length() == 0 || (!upTower.walk && game.hallDoorAt(1000, 0.f).length() < 1.f)) return; tnSlot = can[int(game.rangeRandom(0.f, can.length() - 0.01f))]; tnHome = !upTower.walk && game.rangeRandom(0.f, 1.f) < 0.5f; if (upTower.walk && flat(pos, upFloor) < 2.5f) { tnSlot = -1; return; } tnStep = 1; tnT = 0.f; tnSaid = false; return;
    }
    tnT += dt; int from = tnHome ? 1000 : tnSlot, to = tnHome ? tnSlot : 1000; bool stairs_ = upTower.walk && !tnHome;
    if (tnStep == 1) { vector3 a = game.hallDoorAt(from, from >= 1000 ? 0.8f : 1.1f), b = game.hallDoorAt(from, 0.f) - a; a.y += 0.02f; tnId = game.addPerson("", a, atan2(b.z, b.x)); if (tnId < 0) { leaveTenant(); return; } game.directPerson(tnId, 0, a, atan2(b.z, b.x)); tnDoor(from, true); tnStep = 2; tnT = 0.f; }
    else if (tnStep == 2) { if (tnT < 1.0f) return; if (tnWalk(game.hallDoorAt(from, -0.8f)) || tnT > 5.f) { tnDoor(from, false); tnStep = 3; tnT = 0.f; } }
    else if (tnStep == 3) { if (tnWalk(stairs_ ? upFloor : game.hallDoorAt(to, -0.75f)) || tnT > 40.f) { if (stairs_) { leaveTenant(); return; } tnDoor(to, true); tnStep = 4; tnT = 0.f; } if (!tnSaid && tnT > 0.8f && roomNow == upHall() && flat(game.personAt(tnId), pos) < 2.4f) { tnSaid = true; if (flashTime <= 0.f) say(HALLO[int(game.rangeRandom(0.f, HALLO.length() - 0.01f))], 3.5f); } }
    else if (tnStep == 4) { if (tnT < (to >= 1000 ? 1.2f : 0.6f)) return; if (tnWalk(game.hallDoorAt(to, to >= 1000 ? 0.8f : 1.15f)) || tnT > 5.f) { tnDoor(to, false); tnStep = 5; tnT = 0.f; } }
    else if (tnT > 1.3f) leaveTenant();
}
bool liftEyed() { string w = game.seenRoomThing(roomNow, pos, game.getCameraPosition(), game.getCameraDirection(), 2.4f); return w == "elevator" || w == "stairs"; }
void offerLease()
{
    if (roomNow < 0 || tutStep >= 0) return; vector3 lift = game.roomPoint(roomNow, "lift");
    if (upRoom >= 0)
    {
        int d = game.seenHallDoor(pos, game.getCameraPosition(), game.getCameraDirection()); if (d >= 1000 || (upTower.walk && roomNow == upHall() && game.seenRoomThing(roomNow, pos, game.getCameraPosition(), game.getCameraDirection(), 2.6f) == "stairs")) { offer("lease:down", upTower.walk ? "Take the stairs down" : "Take the elevator down", 0.3f); return; }
        if (d < 0) return; string no = doorNo(upTower, upLev, d); if (d == upSlot) offer("lease:door:" + d, game.isHallDoorOpen(d) ? "Close the door" : "Open the door", 0.3f); else if (roomNow == upHall()) offer("lease:door:" + d, @upFlat(upTower.at, upLev, d) != null ? "Open the door" : mayOpen(d) ? "Have a look at " + no + ", it's for rent" : "Knock", 0.3f); return;
    }
    string k = game.roomKind(roomNow); if (k != "leasing" && k != "apartments" && k != "flats") return;
    if (lift.length() > 1.f && flat(pos, lift) < 2.2f && liftEyed()) offer("lease:lift", k == "flats" ? "Take the stairs up" : "Call the elevator", 0.3f);
    vector3 d = game.roomPoint(roomNow, "lease"); bool agent = k == "leasing" && clerkRoom == roomNow; if (d.length() > 1.f && flat(pos, d) < (agent ? 2.3f : 1.7f) && (agent ? clerkEyed() : aimOff(d + game.roomPointLook(roomNow, "lease") * 0.95f + vector3(0, 1.45f, 0)) < 0.6f)) offer("lease:office", k == "leasing" ? "Ask about an apartment" : "Look at the floor plans", 0.15f);
}
bool leaseAction(string id)
{
    if (id.findFirst("lease:") != 0) return false; string w = id.substr(6); if (w == "down") { if (!upTower.walk) { int d = game.seenHallDoor(pos, game.getCameraPosition(), game.getCameraDirection()); tnDoor(d >= 1000 ? d : 1000, true); } else play("switch", pos, 0.5f); goDark(upTower.walk ? "Down the stairs" : "Lobby", "lift down", 0.f, 1.2f); return true; }
    if (w.findFirst("door:") == 0)
    {
        if (upRoom < 0) return true; int d = parseInt(w.substr(5)); if (d == upSlot) { bool o = !game.isHallDoorOpen(d); vector3 h = game.hallDoorAt(d, 0.f) + vector3(0, 1.f, 0); game.setHallDoor(d, o); coopDoor("h", d + ":" + spot(game.hallDoorAt(d, 0.f)), o); game.personTouch(h, 0.6f); play(o ? "door_open" : "door_shut", h, 0.6f); }
        else if (mayOpen(d)) swapFlat(d); else { vector3 h = game.hallDoorAt(d, 0.f) + vector3(0, 1.4f, 0); game.personTouch(h, 0.6f); play("knock", h, 0.7f); say(d == tnSlot && tnStep > 0 ? "\"I just got here. Give me a minute.\"" : KNOCK[(mixed(upTower.seed, uint(d)) + uint(knocks++)) % KNOCK.length()], 4.f); } return true;
    }
    if (roomNow < 0) return true; Tower@ t = towerOf(roomNow); if (@t == null) { say("No plans on the board today", 3.f); return true; } @leaseOf = t;
    if (w == "office") { leLev = 0; leSlot = -1; for (uint i = 0; i < flats.length(); i++) if (flats[i].up && flat(flats[i].at, t.at) < 3.f) { leLev = flats[i].lev; leSlot = flats[i].slot; } if (leSlot < 0) for (int off = 0, mid = min(t.floors - 1, t.floors / 2); off < t.floors; off++) { int found = -1; for (int up = 0; up < 2 && found < 0; up++) { int l = up == 0 ? mid - off : mid + off; if (l < 0 || l >= t.floors) continue; for (int k = 0, n = onFloor(t, l); k < n && found < 0; k++) if (!lived(t, l, k)) found = l; } leLev = found >= 0 ? found : mid; if (found >= 0) break; } openScreen(SCR_LEASE); return true; }
    // the elevator: to what is yours
    array<int> mine; for (uint i = 0; i < flats.length(); i++) if (flats[i].up && flat(flats[i].at, t.at) < 3.f) mine.insertLast(i);
    if (mine.length() == 0) { say((t.walk ? "The door up there is locked. " : "The elevator wants a key card. ") + (game.roomKind(roomNow) == "leasing" ? "They have them at the leasing office" : "Pick an apartment on the board first"), 4.f); return true; }
    if (mine.length() == 1) { rideUp(t, flats[mine[0]].lev, flats[mine[0]].slot); return true; } liftTo.resize(0); openMenu("lift", t.name); menuNote = "Which floor?"; for (uint i = 0; i < mine.length(); i++) { Flat@ f = flats[mine[i]]; menuLine("Apartment " + doorNo(t, f.lev, f.slot), UP_TITLE[kindOn(t, f.lev)]); liftTo.insertLast(f.lev + " " + f.slot); } return true;
}
void liftChoice(int n) { if (n < 0) return; closeMenu(); if (n >= int(liftTo.length()) || @leaseOf == null) return; array<string>@ f = liftTo[n].split(" "); rideUp(leaseOf, int(parseInt(f[0])), int(parseInt(f[1]))); }
void leaseFrame(float dt)
{
    if (upRoom >= 0 && darkT < 0.f && (flat(pos, upFloor) > 60.f || pos.y < upFloor.y - 2.5f || @me != null)) { bool fell = flat(pos, upFloor) < 40.f && @me == null; if (fell) standThere(upTower.at + vector3(0, 0.05f, 0)); leaveFloor(); return; }
    if (upRoom >= 0) tenantFrame(dt);
    leaseTick -= dt; if (leaseTick > 0.f || @me != null || tutStep >= 0) return; leaseTick = 0.5f;
    if (leaseTold.findFirst("in") == 0) leaseTold = "";
}

// ---------------------------------------------------------------- the leasing office

const int SCR_LEASE = 7;
void runLease(float dt)
{
    if (!beginScreen(dt) || @leaseOf == null) { endScreen(); if (@leaseOf == null) closeScreen(); return; } Tower@ t = leaseOf;
    color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), key = rgb(0x2c3438), gold = rgb(0xf0b93c), free_ = rgb(0x4fae6a), gone = rgb(0x3a4448); vector2 sz(1500 * U, 880 * U), a = (DS - sz) * 0.5f; fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); fillBox(a, sz, rgb(0x15191b, 0.97f), 12.f);
    int open_ = 0; for (int l = 0; l < t.floors; l++) { int n = onFloor(t, l); for (int s = 0; s < n; s++) if (!lived(t, l, s) && @upFlat(t.at, l, s) == null) open_++; }
    txt(F_HEAD, 44.f, a + vector2(32, 20) * U, ink, upper1(lower(t.name))); txt(F_TEXT, 22.f, a + vector2(34, 72) * U, dim, t.all + " apartments on " + t.floors + " floors, " + open_ + " of them free. " + whereIs(t.at));
    // the house from the side: every floor a row, every apartment a window
    vector2 h0 = a + vector2(32, 122) * U; float rh = min(30.f, 690.f / t.floors) * U, top = h0.y + 700 * U - rh * t.floors; txt(F_BOLD, 19.f, h0, dim, "FLOOR");
    for (int l = 0; l < t.floors; l++)
    {
        vector2 p(h0.x, top + (t.floors - 1 - l) * rh), s(330 * U, rh); bool on = l == leLev, ov = over(p, s); if (on || ov) fillBox(p, s, on ? rgb(0x35506a) : rgb(0x263036), 3.f); if (rh > 13.f * U || l % 2 == 0) txt(on ? F_BOLD : F_TEXT, min(19.f, rh / U * 0.95f), p + vector2(8 * U, rh * 0.02f), on ? ink : dim, kindOn(t, l) == 3 ? "PH" : "" + floorNo(l));
        int n = onFloor(t, l); float w = 270.f * U / n; for (int k = 0; k < n; k++) { Flat@ f = upFlat(t.at, l, k); fillBox(p + vector2(54 * U + k * w, rh * 0.16f), vector2(max(1.5f, w - 2.f * U), rh * 0.68f), @f != null ? gold : lived(t, l, k) ? gone : free_, 1.5f); }
        if (hit(p, s)) { leLev = l; leSlot = -1; }
    }
    fillBox(vector2(h0.x + 46 * U, top + rh * t.floors + 3 * U), vector2(286 * U, 6 * U), rgb(0x57615c), 2.f); txt(F_TEXT, 17.f, vector2(h0.x + 54 * U, top + rh * t.floors + 12 * U), dim, "Lobby");
    // this floor from above, the street at the bottom
    float px = 640.f * U, sc = min(600.f * U / t.wide_, 540.f * U / t.deep); vector2 m = a + vector2(410 * U + px * 0.5f, 440 * U), half = vector2(t.wide_, t.deep) * sc * 0.5f; int kind = kindOn(t, leLev); txt(F_BOLD, 24.f, a + vector2(410, 118) * U, ink, (kind == 3 ? "The top floor" : "Floor " + floorNo(leLev)) + "   " + UP_TITLE[kind] + (onFloor(t, leLev) > 1 ? "s" : ""));
    fillBox(m - half - vector2(5, 5) * U, half * 2.f + vector2(10, 10) * U, rgb(0x0e1113), 4.f); fillBox(m - half, half * 2.f, rgb(0x59503f), 2.f); float dp = UP_DEEP * sc; vector2 core(min(half.x * 0.9f, 7.f * sc), max(8.f * U, min(half.y - dp - 1.2f * sc, 3.f * sc))); if (half.y - dp > 1.6f * sc) { fillBox(m - core, core * 2.f, rgb(0x2a2f33), 2.f); txtMid(F_TEXT, 16.f, m, dim, t.walk ? "Stairs" : "Elevators"); }
    int nf = onFloor(t, leLev);
    for (int k = 0; k < nf; k++)
    {
        int side; float off, each; if (!slotAt(t, leLev, k, side, off, each)) continue; float w = each * sc; vector2 c, s; if (side == 0) { c = vector2(m.x + off * sc, m.y + half.y - dp * 0.5f); s = vector2(w, dp); } else if (side == 1) { c = vector2(m.x - half.x + dp * 0.5f, m.y + off * sc); s = vector2(dp, w); } else if (side == 2) { c = vector2(m.x - off * sc, m.y - half.y + dp * 0.5f); s = vector2(w, dp); } else { c = vector2(m.x + half.x - dp * 0.5f, m.y - off * sc); s = vector2(dp, w); }
        vector2 p = c - s * 0.5f + vector2(1.5f, 1.5f) * U, q = s - vector2(3, 3) * U; Flat@ f = upFlat(t.at, leLev, k); bool taken_ = lived(t, leLev, k) && @f == null, on = k == leSlot; color b = @f != null ? gold : taken_ ? gone : free_; if (over(p, q) && !on) b = mix(b, color(1, 1, 1, 1), 0.18f); fillBox(p, q, b, 3.f); if (on) edgeBox(p, q, ink, 3.f, 3.f);
        // windows on the outside
        color sky = rgb(0xbfe0f2, taken_ ? 0.35f : 0.9f); if (side == 0) fillBox(vector2(c.x - s.x * 0.32f, m.y + half.y - 2 * U), vector2(s.x * 0.64f, 5 * U), sky); else if (side == 2) fillBox(vector2(c.x - s.x * 0.32f, m.y - half.y - 3 * U), vector2(s.x * 0.64f, 5 * U), sky); else if (side == 1) fillBox(vector2(m.x - half.x - 3 * U, c.y - s.y * 0.32f), vector2(5 * U, s.y * 0.64f), sky); else fillBox(vector2(m.x + half.x - 2 * U, c.y - s.y * 0.32f), vector2(5 * U, s.y * 0.64f), sky);
        string no = doorNo(t, leLev, k); if (s.x > 38.f * U) txtMid(F_BOLD, s.x < 62.f * U ? 15.f : 20.f, c, taken_ ? dim : rgb(0x14181a), no); if (hit(p, q)) leSlot = k;
    }
    txtMid(F_TEXT, 18.f, vector2(m.x, m.y + half.y + 24 * U), dim, "Street side"); float ly = a.y + 822 * U, lx = a.x + 410 * U; array<string> N = {"Free", "Taken", "Yours"}; array<color> L = {free_, gone, gold}; for (int i = 0; i < 3; i++) { fillBox(vector2(lx, ly + 3 * U), vector2(18, 18) * U, L[i], 3.f); txt(F_TEXT, 19.f, vector2(lx + 26 * U, ly), dim, N[i]); lx += wide(F_TEXT, 19.f, N[i]) + 58 * U; }
    // and the one you point at
    vector2 r = a + vector2(1090, 122) * U; float rw = 378.f * U; color dark = rgb(0x1b1608); string go = "";
    if (leSlot < 0) { txt(F_BOLD, 24.f, r, ink, "Pick a floor, then an apartment"); txt(F_TEXT, 20.f, r + vector2(0, 40 * U), dim, "The higher up, the better the view and the\nhigher the rent. Green ones are free. You\ncan ride up and look before you sign.", rw); }
    else
    {
        int side; float off, each; slotAt(t, leLev, leSlot, side, off, each); Flat@ f = upFlat(t.at, leLev, leSlot); bool taken_ = lived(t, leLev, leSlot) && @f == null; float rent = upRent(t, leLev), price = floor(rent * 52.f / 100.f + 0.5f) * 100.f; int sp = spaceNear(t.at); txt(F_HEAD, 46.f, r, ink, "Apartment " + doorNo(t, leLev, leSlot)); float y = 62.f;
        array<string> D = {UP_TITLE[kind] + (kind == 0 ? "" : ", " + int(each * UP_DEEP * 10.76f / 10.f) * 10 + " sq ft"), UP_NOTE[kind], "Windows to the " + facesTo(t, side) + (side == 0 ? ", over the street" : side == 2 ? ", over the back" : ""), sp >= 0 ? "Parking space number " + SPACE_NO[sp] : "Street parking"}; for (uint i = 0; i < D.length(); i++) y += txt(i == 0 ? F_BOLD : F_TEXT, 21.f, r + vector2(0, y * U), i == 0 ? ink : dim, D[i], rw) / U + 9.f; y += 14.f;
        if (taken_) { txt(F_BOLD, 24.f, r + vector2(0, y * U), rgb(0xd98b6a), "Somebody lives here"); }
        else
        {
            if (@f != null) { txt(F_BOLD, 24.f, r + vector2(0, y * U), gold, f.by != mySelf() ? (f.owned ? "A friend's" : "A friend's until " + WEEK[f.until % 7]) : f.owned ? "It's yours" : "Rented until " + WEEK[f.until % 7]); y += 44.f; } else { txt(F_BOLD, 30.f, r + vector2(0, y * U), ink, cash(rent) + " a week"); y += 40.f; txt(F_TEXT, 21.f, r + vector2(0, y * U), dim, "or " + cash(price) + ", and it's yours"); y += 50.f; }
            vector2 b(rw, 54 * U); if (button(r + vector2(0, y * U), b, @f != null ? "Ride up" : "Ride up and look at it", key, ink)) go = "up"; y += 66.f;
            if (@f == null || !f.owned) { if (button(r + vector2(0, y * U), b, (@f == null ? "Rent it for " : "Another week for ") + cash(rent), gold, dark, money >= rent)) go = "rent"; y += 66.f; if ((@f == null || f.by == mySelf()) && button(r + vector2(0, y * U), b, "Buy it for " + cash(price), rgb(0x2f6f4a), ink, money >= price)) go = "buy"; y += 66.f; }
            if (@f != null && f.by == mySelf()) { if (button(r + vector2(0, y * U), b, f.owned ? "Sell it for " + cash(floor(price * 0.7f)) : "Move out", rgb(0x5a2f28), ink)) go = "out"; y += 66.f; }
        }
    }
    txt(F_TEXT, 20.f, a + vector2(1090, 790) * U, dim, "You have " + cash(money)); if (button(a + vector2(1288, 806) * U, vector2(180, 50) * U, "Close", rgb(0x39424b), ink)) go = "close";
    endScreen(); if (go == "") return; if (go == "close") { closeScreen(); return; } if (go == "up") { rideUp(t, leLev, leSlot); return; } signUp(t, leLev, leSlot, go);
}
void signUp(Tower@ t, int lev, int slot, string how)
{
    Flat@ f = upFlat(t.at, lev, slot); float rent = upRent(t, lev), price = floor(rent * 52.f / 100.f + 0.5f) * 100.f;
    if (how == "out") { if (@f == null) return; if (f.store.length() > 0) { tell("Take your things out of the cabinet up there first", true); return; } if (f.owned) { float p = floor(price * 0.7f); money += p; tell("Sold, +" + cash(p)); } else tell("Keys on the desk. Bye"); flats.removeAt(flats.findByRef(f)); play("cash"); saveSoon(); return; }
    if (!spend(how == "rent" ? rent : price, how == "rent" ? "a week's rent" : "the apartment")) { tell("Not enough money", true); return; } bool fresh = @f == null; if (fresh) { @f = Flat(); f.by = mySelf(); f.up = true; f.at = t.at; f.lev = lev; f.slot = slot; f.rent = rent; f.id = doorNo(t, lev, slot); f.town = whereIs(t.at); f.space = spaceNear(t.at); f.until = dayCount; flats.insertLast(f); }
    if (how == "rent") { f.until += 7; tell("Apartment " + f.id + " is paid until " + WEEK[f.until % 7] + " next week"); } else { f.owned = true; tell("Apartment " + f.id + " is yours"); } play("cash"); saveSoon();
}
void resetLease() { leaveTenant(); if (upRoom >= 0) game.leaveUpstairs(); upRoom = -1; @leaseOf = null; @upTower = null; leaseTold = ""; }
