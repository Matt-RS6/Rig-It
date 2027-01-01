// Rig It: in the driver's seat, through your own eyes. The mouse looks around; what you look at you can use, with E or a click:
// the ignition key, the radio, whatever lies on the seat beside you. Included by rigit_game.as.

const vector3 CAB_KEY(1.062f, 1.024f, 0.160f), CAB_RADIO(1.062f, 1.027f, 0.f);       // on the dash, see tools/person/build_cockpit.py
const array<vector3> CAB_SEAT = {vector3(1.66f, 0.80f, -0.42f), vector3(1.70f, 0.80f, -0.05f), vector3(1.18f, 0.50f, -0.30f), vector3(1.18f, 0.50f, -0.62f)}; const int CAB_FLOOR = 2; int seatFor = -1;       // the free places beside the driver
class OnSeat { int id = -1; int truck = -1; int place = 0; float turn = 0.f; OnSeat(int i, int t, int p, float r) { id = i; truck = t; place = p; turn = r; } }
array<OnSeat@> onSeat_; int cabTake = -1; bool cabMouse = false, cabMouseWas = false; float cabHeld = 0.f; bool cabFresh = false; string cabAim = "";
array<int> radioKeys;      // in which vehicles it is turned on, by their number (rigit_cars.as): every truck has a radio of its own, you all listen to the same station
string radioKeysText() { string s = ""; for (uint i = 0; i < radioKeys.length(); i++) s += (i > 0 ? " " : "") + radioKeys[i]; return s == "" ? "-" : s; }
void radioKeysFrom(string s) { radioKeys.resize(0); if (s == "-" || s == "") return; array<string>@ a = s.split(" "); for (uint i = 0; i < a.length(); i++) radioKeys.insertLast(parseInt(a[i])); }
bool radioOf(BeamClass@ t) { return @t != null && hasFrame(t) && radioKeys.find(keyOf(rigOf(t))) >= 0; }
void setRadio(BeamClass@ t, bool on) { if (@t == null || !hasFrame(t)) return; int k = keyOf(rigOf(t)), i = radioKeys.find(k); if (on && i < 0) radioKeys.insertLast(k); if (!on && i >= 0) radioKeys.removeAt(i); }

OnSeat@ seatThing(int id) { for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].id == id) return onSeat_[i]; return null; }
bool onSeat(int id) { return @seatThing(id) != null; }
int seatFree(BeamClass@ t) { for (uint p = 0; p < CAB_SEAT.length(); p++) { bool taken = false; for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].truck == t.getInstanceId() && onSeat_[i].place == int(p)) taken = true; if (!taken) return p; } return -1; }
/// The free place the dot is on: the seat, or the floor in front of it
int seatEyed(BeamClass@ t) { int b = -1; float d = 0.24f; for (uint p = 0; p < CAB_SEAT.length(); p++) { bool taken = false; for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].truck == t.getInstanceId() && onSeat_[i].place == int(p)) taken = true; float o = aimOff(fromTruck(t, cabSeat(rigOf(t), p))); if (!taken && o < d) { d = o; b = p; } } return b; }
bool seatSized(string k) { ItemClass@ c = carried(); if (@c == null) return false; vector3 h = c.getHalfSize(); return c.getMass() <= 14.f && h.x < 0.26f && h.y < 0.26f && h.z < 0.26f; }

/// Things on the seat ride along; they are held there, so nothing rolls under the pedals
void seatFrame()
{
    for (int i = int(onSeat_.length()) - 1; i >= 0; i--)
    {
        OnSeat@ s = onSeat_[i]; ItemClass@ a = itemById(s.id); if (s.truck < 0) { BeamClass@ own = actorById(truckId); if (@own == null || !hasFrame(own)) continue; s.truck = own.getInstanceId(); }       // just loaded
        BeamClass@ t = actorById(s.truck);
        if (@a == null || @t == null || !hasFrame(t) || !rigOf(t).has(S_SEAT) || s.id == carryId) { onSeat_.removeAt(i); continue; }
        vector3 h = a.getHalfSize(); a.carryTo(fromTruck(t, cabSeat(rigOf(t), s.place) + vector3(0, h.y, 0)), t.getOrientation() * quaternion(radian(s.turn), vector3(0, 1, 0)));
    }
}
int seatPlace(int id) { OnSeat@ s = seatThing(id); return @s == null || (s.truck >= 0 && s.truck != truckId) ? -1 : s.place; }
/// Standing at an open front door with something small in your hands, or with something lying there to take
void offerSeat(BeamClass@ t)
{
    if (@t == null || !hasFrame(t) || !rigOf(t).has(S_SEAT) || abs(t.getSpeed()) > 1.f || tool != T_NONE) return;
    vector3 l = toTruck(t, pos); if (l.x < 0.9f || l.x > 2.3f || abs(l.z) > 2.0f || abs(l.z) < 0.7f || !panelClear(t, l.z > 0.f ? "door_FL" : "door_FR")) return;
    if (carryId >= 0) { int p = seatSized(carriedKind()) ? seatEyed(t) : -1; if (p >= 0) { seatFor = p; offer("seat_put", p >= CAB_FLOOR ? "Put it on the floor" : "Put it on the seat", 0.3f); } return; }
    for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].truck == t.getInstanceId()) { ItemClass@ a = itemById(onSeat_[i].id); if (@a != null && hitItem(a) >= 0.f) { seatFor = onSeat_[i].id; offer("seat_take", "Take the " + itemTitle(info(a).kind), 0.1f); return; } }
}
bool seatAction(string id, BeamClass@ t)
{
    if (id == "seat_put") { int p = seatFor; if (p < 0 || p >= int(CAB_SEAT.length()) || carryId < 0) return true; onSeat_.insertLast(OnSeat(carryId, t.getInstanceId(), p, 0.f)); carryId = -1; play("drop_light", pos, 0.4f); saveSoon(); return true; }
    if (id == "seat_take") { for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].truck == t.getInstanceId() && onSeat_[i].id == seatFor) { ItemClass@ a = itemById(onSeat_[i].id); onSeat_.removeAt(i); if (@a != null) pickUp(a); return true; } return true; }
    return false;
}

// ---- the radio: your own list of internet stations, see the settings
int radioAt = 0; string radioName = ""; float radioK = 0.f, radioMuf = 0.f, radioVol = 1.f, radioTold = -9.f;
void tuneRadio(int step)
{
    array<string>@ L = coopGuest && coopStations.length() > 0 ? coopStations : game.radioStations(); if (L.length() == 0) { radioName = ""; game.radioTune(""); return; }
    radioAt = (radioAt + step + int(L.length())) % int(L.length()); array<string>@ a = L[radioAt].split("|"); radioName = a[0]; if (a.length() > 1) game.radioTune(L[radioAt].substr(a[0].length() + 1)); saveSoon();
}
string radioText()
{
    bool on = radioOf(me); if (on && now - radioTold < 1.6f && now >= radioTold) return "Volume " + int(radioVol * 100.f + 0.5f) + "%";
    if (!on) return "Turn the radio on"; if (radioName == "") return "No stations. Add some under Settings, Radio"; string s = game.radioSong(); if (s.length() > 60) s = s.substr(0, 58) + "..."; return radioName + ":  " + s + "      tap: next, hold: off, wheel: volume";
}
// ---- the portable one: the same stations, its own switch and its own volume. One of yours plays at a time
bool portOn = false; float portVol = 0.8f; int portId = -1; vector3 portAt; float portHeld = 0.f, portLost = 0.f; bool portFresh = false, portMouse = false, portAimed = false;
ItemClass@ portRadio() { ItemClass@ a = portId < 0 ? null : itemById(portId); return @a != null && a.getKind() == "radio" ? a : null; }
/// On foot with the dot on it, or with it in your hands: a click turns it on and goes to the next station, holding turns it off, the wheel is the volume
void portableHands(float dt)
{
    bool was = portMouse; portMouse = ImGui::IsMouseDown(0); portAimed = false; if (@me != null || screen != SCR_NONE || menuId != "" || tool != T_NONE) { portHeld = 0.f; portFresh = false; return; }
    ItemClass@ a = null; if (carryId >= 0) { if (carriedKind() == "radio") @a = carried(); } else { float best = 9.f; for (uint i = 0; i < things.length(); i++) { if (things[i].getKind() != "radio" || flat(things[i].getPosition(), pos) > 2.4f) continue; float d = hitItem(things[i]); if (d >= 0.f && d < best) { best = d; @a = things[i]; } } }
    if (@a == null) { portHeld = 0.f; portFresh = false; return; } bool mine = portOn && portId == a.getId(); vector3 p = a.getPosition(); portAimed = true; float wh = ImGui::GetMouseWheel();
    if (wh != 0.f && mine) { portVol = clamp(portVol + (wh > 0.f ? 0.1f : -0.1f), 0.f, 1.f); radioTold = now; play("click", p, 0.25f); saveSoon(); }
    if (portMouse && !was) { portHeld = 0.f; portFresh = mine; play("click", p, 0.6f); if (!mine) { portOn = true; portId = a.getId(); if (radioName == "") tuneRadio(0); saveSoon(); } }
    if (portMouse) { portHeld += dt; if (portFresh && portHeld > 0.55f) { portFresh = false; portOn = false; play("click", p, 0.6f); saveSoon(); } } else if (portFresh) { portFresh = false; tuneRadio(1); }
    mine = portOn && portId == a.getId(); if (sideHint == "" || carryId >= 0) sideHint = !mine ? "Click: turn the radio on" : radioName == "" ? "No stations. Add some under Settings, Radio" : now - radioTold < 1.6f && now >= radioTold ? "Volume " + int(portVol * 100.f + 0.5f) + "%" : radioName + "    click: next, hold: off, wheel: volume";
}
/// How loud it is where you are, and how much is in the way
float portableHeard(float dt, float &out muf)
{
    muf = 0.f; if (!portOn) return 0.f; ItemClass@ a = portRadio();
    if (@a == null) { for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "radio" && things[i].getPosition().distance(portAt) < 3.f) { portId = things[i].getId(); portLost = 0.f; return 0.f; } portLost += dt; if (portLost > 6.f) { portOn = false; portId = -1; } return 0.f; }      // loaded from a save, or put in a backpack: that turns it off
    portLost = 0.f; portAt = a.getPosition(); if (portId == carryId) return 0.85f * portVol; if (@me != null) { int s = seatPlace(portId); if (s >= 0) { muf = ownEyes(me) ? 0.f : 0.85f; return (ownEyes(me) ? 0.9f : 0.35f) * portVol; } }
    float d = portAt.distance(@me != null ? me.getVehiclePosition() : pos + vector3(0, 1.4f, 0)), w = clamp(1.f - (d - 1.2f) / 24.f, 0.f, 1.f); w *= w; int r = game.roomAt(portAt), h = @me != null ? -1 : roomNow; bool wall = r != h || @me != null; if (wall) { w *= 0.4f; muf = 0.85f; } return w * portVol;
}
/// Every frame: it plays with the key on, and from outside you hear it through the doors
void radioFrame(float dt)
{
    portableHands(dt); float pm = 0.f, pw = portableHeard(dt, pm), want = 0.f, muf = 0.9f; bool on = portOn; int riding = game.coopRiding() ? game.coopRidesIn() : -1;
    for (uint i = 0; i < actors.length() && radioKeys.length() > 0; i++)
    {
        BeamClass@ t = actors[i]; if (@t == null || !hasFrame(t) || !radioOf(t) || (!story && @me == null)) continue; Rig@ r = rigOf(t); EngineClass@ e = t.getEngine(); if (!r.has(slotOf("battery")) || (@e != null && !e.hasContact() && !e.isRunning())) continue; on = true;
        bool mine = @me != null && me.getInstanceId() == t.getInstanceId(), with = riding >= 0 && riding == keyOf(r), wide = cabDoorOpen(r); float w, m;
        if ((mine && ownEyes(t)) || with) { w = 1.f; m = 0.f; }
        else if (mine) { w = 0.42f; m = wide ? 0.45f : 0.93f; }                                         // outside the cab only what comes through glass and sheet metal: the bass, mostly
        else { w = 0.65f * clamp(1.f - (flat(pos, t.getVehiclePosition()) - 1.5f) / 22.f, 0.f, 1.f) * (wide ? 1.f : 0.6f); m = wide ? 0.35f : 0.92f; if (@me != null || riding >= 0 || indoors() || @homeIn != null) { w *= 0.45f; m = 0.97f; } }
        if (w > want) { want = w; muf = m; }
    }
    want *= radioVol; if (on && radioName == "") { tuneRadio(0); on = radioName != ""; } if (!on) { if (radioK > 0.f) { radioK = 0.f; game.radioSound(0.f, 0.f); game.radioTune(""); radioName = ""; } return; }
    if (pw > want) { want = pw; muf = pm; }
    float k = clamp(dt * 5.f, 0.f, 1.f); radioK += (want - radioK) * k; radioMuf += (muf - radioMuf) * k; game.radioSound(want <= 0.f && radioK < 0.01f ? 0.f : radioK, radioMuf); if (radioK <= 0.f) radioK = 0.0001f;      // out of earshot is silent, not faint
}
/// Through your own eyes, not from outside
bool ownEyes(BeamClass@ t) { return @t != null && hasFrame(t) && (toTruck(t, game.getCameraPosition()) - eyeOf(rigOf(t))).length() < 0.35f; }
void cabFrame(BeamClass@ t, float dt)
{
    cabMouseWas = cabMouse; cabMouse = ImGui::IsMouseDown(0); cabAim = ""; EngineClass@ e = t.getEngine();
    if (!ownEyes(t) || screen != SCR_NONE || menuId != "") { cabHeld = 0.f; return; }
    // what you look at
    float best = 0.075f; int take = -1; string text = "";
    float k = aimOff(fromTruck(t, cabKey(rigOf(t)))); if (@e != null && k < best) { best = k; cabAim = "key"; text = e.isRunning() ? "Turn the engine off" : e.hasContact() ? "Hold: start the engine" : "Turn the key"; }
    k = aimOff(fromTruck(t, cabRadio(rigOf(t)))); if (k < best) { best = k; cabAim = "radio"; text = radioText(); }
    int door = -1; Rig@ rg = rigOf(t); for (int p = PN_DOOR; p < PN_DOOR + 2; p++) { if (!rg.has(pnSlot(rg, p))) continue; k = aimOff(fromTruck(t, leverOf(rg, p))) * 0.8f; if (k < best) { best = k; cabAim = "door"; door = p; text = panelText(rg, p); } }
    k = aimOff(fromTruck(t, domePlace(rigOf(t)))); if (k < best) { best = k; cabAim = "dome"; text = "Dome light: " + DOME[domeMode]; }
    if (navIn(t) && mapReady) { k = aimOff(fromTruck(t, navPlace(rg))) * 0.72f; if (k < best) { best = k; cabAim = "nav"; text = abs(t.getSpeed()) > 1.5f ? "" : "Navigation: where to?"; } }
    k = csEyed(rg, t); if (k < best) { best = k; cabAim = "extras"; text = csWord(rg); }
    for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i].truck == t.getInstanceId()) { ItemClass@ a = itemById(onSeat_[i].id); if (@a == null) continue; k = aimOff(a.getPosition()) * 0.45f; if (k < best) { best = k; cabAim = "seat"; take = onSeat_[i].id; text = onSeat_[i].id == cabTake ? "You'll take it along" : "Take the " + itemTitle(info(a).kind); } }
    bool down = cabMouse || eDown, edge = (cabMouse && !cabMouseWas) || eEdge;
    // the dot, and a word beside it
    DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_cab", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    dl.AddCircleFilled(DS * 0.5f, (cabAim == "" ? 2.f : 4.5f) * U, cabAim == "" ? rgb(0xffffff, 0.45f) : rgb(0xffd152, 0.95f), 14);
    if (text != "") { float w = ImGui::TextSize(F_BOLD, 21.f * U, text).x + 22.f * U; vector2 a = DS * 0.5f + vector2(18, -16) * U; dl.AddRectFilled(a, a + vector2(w, 32 * U), rgb(0x11161a, 0.80f), 6 * U); txt(F_BOLD, 21, a + vector2(11, 5) * U, C_WHITE, text); }
    ImGui::End();
    if (cabAim == "key" && @e != null)
    {
        if (edge) { cabHeld = 0.f; cabFresh = !e.hasContact() && !e.isRunning(); if (cabFresh || e.isRunning()) { e.toggleContact(); if (!cabFresh) cabHeld = -1e9f; } }
        if (down) { cabHeld += dt; if (cabHeld > 0.22f && e.hasContact() && !e.isRunning()) e.holdStarter(); }
        else if (cabHeld > 0.f) { if (cabHeld < 0.22f && !cabFresh && e.hasContact() && !e.isRunning()) e.toggleContact(); cabHeld = 0.f; }       // a tap turns it back off
    }
    else if (cabAim != "radio") cabHeld = 0.f;
    if (cabAim == "door" && edge) { if (rg.gapTo[door] < 0.5f && abs(t.getSpeed()) > 1.5f) say("Not while you're moving", 1.5f); else movePanel(rg, t, door, rg.gapTo[door] < 0.5f); }
    if (cabAim == "nav" && edge) navOpen();
    if (cabAim == "extras" && edge) csFlip(rg, t, csOver);
    if (cabAim == "dome" && edge) { domeMode = (domeMode + 1) % 3; if (domeMode == 2) domeStay = 12.f; play("click", fromTruck(t, domePlace(rigOf(t))), 0.6f); saveSoon(); }
    if (cabAim == "radio")
    {
        float wh = ImGui::GetMouseWheel(); if (wh != 0.f && radioOf(t)) { radioVol = clamp(radioVol + (wh > 0.f ? 0.1f : -0.1f), 0.f, 1.f); radioTold = now; play("click", fromTruck(t, cabRadio(rigOf(t))), 0.25f); saveSoon(); }
        if (edge) { cabHeld = 0.f; cabFresh = true; play("click", fromTruck(t, cabRadio(rigOf(t))), 0.6f); if (!radioOf(t)) { setRadio(t, true); cabFresh = false; tuneRadio(0); } }
        if (down) { cabHeld += dt; if (cabFresh && cabHeld > 0.55f) { cabFresh = false; setRadio(t, false); play("click", fromTruck(t, cabRadio(rigOf(t))), 0.6f); } }       // hold it: off
        else if (cabFresh) { cabFresh = false; tuneRadio(1); }                                                                                          // a tap: the next station
    }
    if (cabAim == "seat" && edge && take >= 0)
    {
        ItemClass@ a = itemById(take); string kind = info(a).kind; int free = barFree();
        if (pocketable(kind) && free >= 0) { bar_[free] = kind + "|" + num(info(a).cond); dropItem(take); play("pick", pos); say(upper1(itemTitle(kind)) + " in pocket " + (free + 1), 1.5f); saveSoon(); }
        else cabTake = cabTake == take ? -1 : take;                                                                                           // too big for a pocket: in your arms when you get out
    }
    if (cabAim != "") { eSpent = true; offId = ""; }
}
/// Just got out
void cabLeft() { if (cabTake < 0) return; ItemClass@ a = itemById(cabTake); OnSeat@ s = seatThing(cabTake); cabTake = -1; if (@a == null || @s == null || carryId >= 0) return; for (uint i = 0; i < onSeat_.length(); i++) if (onSeat_[i] is s) { onSeat_.removeAt(i); break; } pickUp(a); }
