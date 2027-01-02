// Rig It: trailers behind the hitch ball. What one is, hooking it up, dropping it, brakes, lights, where yours stand. Included by rigit_list_home.as.
//
// Every vehicle has a ball at the back ('fr_HT', lock group 8), the trailer's coupler ('tl_C') takes it: the hook is the trailer's. The gooseneck for the fifth wheel
// stays what it was, rigit_tow.as. The kinds and their sizes: rigit_trailer_data.as, made by tools/trailer/export.py. Beside this file:
//   rigit_trailer_load.as   cargo on them: straps, what lies on the deck        rigit_trailer_car.as    a vehicle on the car hauler
//   rigit_trailer_shop.as   buying, selling, tires                              rigit_trailer_coop.as   the others see them too
//   rigit_trailer_doors.as  doors of the closed one, paint on all
const int BALL = -8, CAR_TIES = -9;                            // hook groups in the trailer files
const int TJ_UP = 1, TJ_DOWN = 2, BACK_UP = 3, BACK_DOWN = 4;      // commands in the trailer files. BACK: ramps or doors
const float BALL_REACH = 0.62f;
const float HAUL_FROM = 300.f;

class Haul
{
    int kind = 0, key = 0, id = -1; vector3 at; float yaw = 0.f;               // at: the ground under the coupler
    string friend = ""; bool paid = false;                                     // whose: as in Ride
    int behind = 0;                                                            // the number of the vehicle that pulls it, 0: it stands on its jack
    array<float> tire = {1.f, 1.f, 1.f, 1.f}, psi = {50.f, 50.f, 50.f, 50.f};  // front right, front left, back right, back left
    color paint = color(0.07f, 0.08f, 0.09f, 1.f); float dirt = 0.f, cond = 1.f; double odo = 0.0;
    bool open = false; string more = "";                                       // open: ramps or doors. more: what the files beside this one keep with it ("a=1,b=2"), never with ; or ~ in it
    float again = 0.f, want = 0.f, held = 0.f; bool letGo = false;             // of the moment, never saved
    BeamClass@ it() { return id < 0 ? null : actorById(id); }
    string id_() { return TRL_ID[kind]; }
}
array<Haul@> hauls;

bool isHaul(BeamClass@ t) { return isKind(t, "rigit_haul_"); }
Haul@ haulOf(BeamClass@ t) { if (@t != null) for (uint i = 0; i < hauls.length(); i++) if (hauls[i].id == t.getInstanceId()) return hauls[i]; return null; }
Haul@ haulOfKey(int key) { for (uint i = 0; i < hauls.length(); i++) if (hauls[i].key == key) return hauls[i]; return null; }
int haulKind(string id) { return TRL_ID.find(id); }

// ---- places on it, in the coordinates of its file: x back from the coupler, y up from the ground, z to its left
void haulFrame(BeamClass@ t, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z)
{
    vector3 r = nodeAt(t, "tl_r0R"); x = (nodeAt(t, "tl_r4R") - r).normalisedCopy(); z = (nodeAt(t, "tl_r0L") - r).normalisedCopy(); y = cross(z, x).normalisedCopy(); z = cross(x, y); o = r - x * 1.50f - y * 0.48f + z * 0.45f;
}
vector3 toHaul(BeamClass@ t, vector3 p) { vector3 o, x, y, z; haulFrame(t, o, x, y, z); vector3 d = p - o; return vector3(d.dotProduct(x), d.dotProduct(y), d.dotProduct(z)); }
vector3 fromHaul(BeamClass@ t, vector3 l) { vector3 o, x, y, z; haulFrame(t, o, x, y, z); return o + x * l.x + y * l.y + z * l.z; }
quaternion haulTurn(BeamClass@ t) { vector3 o, x, y, z; haulFrame(t, o, x, y, z); return quaternion(x, y, z); }
float haulYaw(BeamClass@ t) { vector3 d = nodeAt(t, "tl_r4R") - nodeAt(t, "tl_r0R"); return atan2(-d.z, d.x) * 57.29578f; }
/// Is it in the room for the load? up: how far above it still counts
bool onHaul(Haul@ h, BeamClass@ t, vector3 p, float air = 0.05f) { vector3 l = toHaul(t, p), a = TRL_LO[h.kind], b = TRL_HI[h.kind]; return l.x > a.x - air && l.x < b.x + air && abs(l.z) < b.z + air && l.y > a.y - 0.12f && l.y < b.y + air; }
/// The one this is in or on, null if none
Haul@ haulUnder(vector3 p) { for (uint i = 0; i < hauls.length(); i++) { BeamClass@ t = hauls[i].it(); if (@t != null && flat(t.getVehiclePosition(), p) < 9.f && onHaul(hauls[i], t, p)) return hauls[i]; } return null; }

// ---- who pulls whom
/// The trailer on this vehicle's ball, null if none
BeamClass@ haulBehind(BeamClass@ t)
{
    if (@t == null || hauls.length() == 0) return null; int id = t.getInstanceId(); for (uint i = 0; i < hauls.length(); i++) { BeamClass@ h = hauls[i].it(); if (@h != null && h.getHookedActor(BALL) == id) return h; } return null;
}
BeamClass@ haulPuller(BeamClass@ h) { return actorById(h.getHookedActor(BALL)); }
/// Off the ball at once, without the jack: the truck is taken away, rebuilt or towed. It is hooked up again if the ball is still there
void dropHaul(BeamClass@ t) { BeamClass@ h = haulBehind(t); if (@h != null) h.setHookGroupLocked(BALL, false); }
bool mineToMove(int key) { return !coopOn || key == 0 || game.coopIsMine(key); }

// ---- in the world while you are near
void keepHaul(Haul@ h, BeamClass@ t) { vector3 o = fromHaul(t, vector3(0, 0, 0)); o.y = game.getGroundHeight(o) > o.y - 1.5f ? game.getGroundHeight(o) : o.y; h.at = o; h.yaw = haulYaw(t); }
bool wakeHaul(Haul@ h)
{
    if (h.id >= 0) return true; vector3 at = h.at; at.y = floorFor(at); BeamClass@ t = game.spawnRig(TRL_FILE[h.kind], at, h.yaw, ""); if (@t == null) { h.again = now + 6.f; game.log("[RigIt] trailer " + h.key + " can't be put at " + spot(at)); return false; }
    h.id = t.getInstanceId(); @actors = game.getAllTrucks(); t.setParkingBrake(true); h.held = 0.f; h.want = 0.f; h.letGo = false; for (uint i = 0; i < haulParts.length(); i++) haulParts[i].woke(h, t); return true;
}
void dozeHaul(Haul@ h) { BeamClass@ t = h.it(); if (@t != null) { keepHaul(h, t); for (uint i = 0; i < haulParts.length(); i++) haulParts[i].dozes(h, t); removeActor(h.id); } h.id = -1; }
/// A new one of yours. at: where its coupler goes
Haul@ newHaul(int kind, vector3 at, float yaw) { Haul h; h.kind = kind; h.paint = TRL_PAINT[kind]; h.at = at; h.yaw = yaw; h.key = newHaulKey(); h.friend = coopGuest ? mySelf() : ""; hauls.insertLast(h); wakeHaul(h); return h; }
/// Numbers from 700 up in everybody's own thousand; vehicles count up from 3 (newKey), those being tried out are 900 and more
int newHaulKey() { int k = 700 + game.coopMe() % 60 * 1000; while (@haulOfKey(k) != null) k++; return k; }
void loseHaul(Haul@ h) { BeamClass@ t = h.it(); if (@t != null) removeActor(h.id); for (uint i = 0; i < hauls.length(); i++) if (hauls[i] is h) { hauls.removeAt(i); return; } }

/// What the files beside this one hang in. Everything is called for you
class HaulPart
{
    void woke(Haul@ h, BeamClass@ t) {}                        // it has just come into the world
    void dozes(Haul@ h, BeamClass@ t) {}                       // it is about to go
    void frame(float dt) {}
    void each(Haul@ h, BeamClass@ t, float dt) {}              // every frame, every one that is in the world
    void offers(BeamClass@ t) {}                               // on foot: offer("trailers:...", text, distance)
    void seated(BeamClass@ t, float dt) {}                     // behind the wheel, the same way
    bool action(string what, BeamClass@ t) { return false; }   // without the "trailers:". true: it was yours
    bool menu(int line) { return false; }                      // a line of openMenu("trailers", ...)
    void draw(float dt) {}
    void leave() {}
}
array<HaulPart@> haulParts;

class Trailers : Feature
{
    Trailers() { id = "trailers"; }
    int keptFor() override { return 2; }
    float tAround = 0.f;
    void begin() override { if (haulParts.length() == 0) { haulParts.insertLast(HaulLoad()); haulParts.insertLast(HaulCar()); haulParts.insertLast(HaulShop()); haulParts.insertLast(HaulCoop()); haulParts.insertLast(HaulDoors()); haulParts.insertLast(BikeHaul()); } }
    void leave() override { for (uint i = 0; i < haulParts.length(); i++) haulParts[i].leave(); hauls.resize(0); }
    void frame(float dt) override
    {
        tAround -= dt; if (tAround <= 0.f) { tAround = 0.5f; around_(); }
        for (uint i = 0; i < hauls.length(); i++) { BeamClass@ t = hauls[i].it(); if (@t == null) continue; if (mineToMove(hauls[i].key)) pull(hauls[i], t, dt); for (uint k = 0; k < haulParts.length(); k++) haulParts[k].each(hauls[i], t, dt); }
        for (uint i = 0; i < haulParts.length(); i++) haulParts[i].frame(dt);
        if (@me != null && hasFrame(me) && screen == SCR_NONE && menuId == "") { seated_(me, dt); for (uint i = 0; i < haulParts.length(); i++) haulParts[i].seated(me, dt); }
    }
    /// One at a time comes into the world, those far away go
    void around_()
    {
        Haul@ next = null; float best = HAUL_FROM; for (uint i = 0; i < hauls.length(); i++)
        {
            Haul@ h = hauls[i]; BeamClass@ t = h.it(); if (@t == null && h.id >= 0) h.id = -1; vector3 p = h.at; if (@t != null) { p = t.getVehiclePosition(); keepHaul(h, t); } float d = flat(p, pos);
            d = haulFar(h, t, d);
            if (@t == null) { if (d < best && now >= h.again && game.getGroundHeight(p) > -50.f) { best = d; @next = h; } } else if (d > HAUL_FROM + 50.f) dozeHaul(h);
        }
        if (@next != null) wakeHaul(next);
    }
    /// Its truck brakes and lights it up. Hooked up again when the truck was built anew, or both have just come back into the world
    void pull(Haul@ h, BeamClass@ t, float dt)
    {
        BeamClass@ by = haulPuller(t); bool tight = @by != null && t.isHookTight(BALL); h.held = @by != null ? h.held + dt : 0.f;
        if (@by != null)
        {
            t.followPedals(by); int k = keyOf(rigOf(by)); if (h.letGo) { h.want += dt; t.setCommandScriptInput(TJ_UP, 0.f); t.setCommandScriptInput(TJ_DOWN, 1.f); float gap = nodeAt(t, "tl_jF").y - game.getSurfaceHeight(nodeAt(t, "tl_C") + vector3(0, 0.1f, 0)); if ((gap < 0.05f && h.want > 1.2f) || h.want > 6.f) { h.letGo = false; h.behind = 0; t.setParkingBrake(true); t.setHookGroupLocked(BALL, false); say("Trailer standing on its jack. Pull forward"); saveSoon(); } return; }
            if (k != 0) h.behind = k; t.setCommandScriptInput(TJ_DOWN, 0.f); t.setCommandScriptInput(TJ_UP, tight && h.held < 6.f ? 1.f : 0.f); return;
        }
        t.setCommandScriptInput(TJ_UP, 0.f); h.letGo = false;
        if (haulTaken(h)) return;                              // he hooks it up at his place
        if (h.behind != 0)                                     // it should hang on one: again, or it was left behind
        {
            BeamClass@ c = carOf(h.behind); if (@rigOfKey(h.behind) == null) { h.behind = 0; return; } if (@c == null) return; h.want -= dt; float d = (nodeAt(c, "fr_HT") - nodeAt(t, "tl_C")).length();
            if (d > 2.2f) { h.behind = 0; t.setParkingBrake(true); } else if (d < 0.69f && h.want <= 0.f) { h.want = 1.f; c.wakeUp(); t.wakeUp(); t.setHookGroupLocked(BALL, true); } return;
        }
        t.setParkingBrake(true); t.setCommandScriptInput(TJ_DOWN, h.want > -3.f ? 1.f : 0.f); if (h.want > 0.f) h.want = 0.f; if (h.want > -3.f) h.want -= dt;
    }
    /// Behind the wheel: back the ball under the coupler. E takes it, holding E drops it
    void seated_(BeamClass@ t, float dt)
    {
        BeamClass@ on = haulBehind(t); bool stopped = abs(t.getSpeed()) < 0.5f; if (@on != null) { Haul@ h = haulOf(on); if (@h != null && h.letGo) sideHint = "Jack going down..."; else if (stopped && @coupledBed(t) == null) offer("trailers:drop", "Drop the trailer", 0.f, 0.8f); return; }
        vector3 ball = nodeAt(t, "fr_HT"), eye; Haul@ w = null; float bd = 14.f; for (uint i = 0; i < hauls.length(); i++) { BeamClass@ a = hauls[i].it(); if (@a == null || a.getHookedActor(BALL) >= 0 || haulTaken(hauls[i])) continue; vector3 e = nodeAt(a, "tl_C"); float d = flat(e, ball); if (d < bd) { bd = d; eye = e; @w = hauls[i]; } }
        if (@w == null) return; BeamClass@ a = w.it(); if (bd < BALL_REACH + 0.8f) a.wakeUp();
        if (bd < BALL_REACH && stopped) { offer("trailers:hitch", "Hitch the trailer", 0.f); return; }
        vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 to = eye - ball; float side = to.dotProduct(z), back = to.dotProduct(x); if (back > -1.5f && abs(side) < 5.f) sideHint = "Hitch ball to the coupler: " + feet1(back > 0 ? back : 0) + " back, " + (abs(side) < 0.15f ? "lined up" : feet1(abs(side)) + " to the " + (side > 0 ? "left" : "right")) + (bd < BALL_REACH ? ". Stop" : "");
    }
    void offers(BeamClass@ t) override { for (uint i = 0; i < haulParts.length(); i++) haulParts[i].offers(t); }
    void draw(float dt) override { for (uint i = 0; i < haulParts.length(); i++) haulParts[i].draw(dt); }
    void menu(int line) override { for (uint i = 0; i < haulParts.length(); i++) if (haulParts[i].menu(line)) return; closeMenu(); }
    void action(string what, BeamClass@ t) override
    {
        if (what == "hitch" && @me != null)
        {
            vector3 ball = nodeAt(me, "fr_HT"); Haul@ w = null; float bd = BALL_REACH + 0.1f; for (uint i = 0; i < hauls.length(); i++) { BeamClass@ a = hauls[i].it(); if (@a == null || a.getHookedActor(BALL) >= 0 || haulTaken(hauls[i])) continue; float d = flat(nodeAt(a, "tl_C"), ball); if (d < bd) { bd = d; @w = hauls[i]; } }
            if (@w == null) return; if (coopOn) game.coopClaim(w.key); BeamClass@ a = w.it(); a.wakeUp(); a.setHookGroupLocked(BALL, true); w.behind = keyOf(rigOf(me)); w.want = 1.f; w.held = 0.f; good("Hitched. Jack coming up"); saveSoon(); return;
        }
        if (what == "drop") { BeamClass@ a = haulBehind(me); Haul@ h = haulOf(a); if (@h != null) { h.letGo = true; h.want = 0.f; } return; }
        for (uint i = 0; i < haulParts.length(); i++) if (haulParts[i].action(what, t)) return;
    }

    // ---- kept: one line for each
    void save(LocalStorageClass@ d) override
    {
        for (uint i = 0; i < hauls.length(); i++) { BeamClass@ t = hauls[i].it(); if (@t != null) keepHaul(hauls[i], t); d.setString("trailers_" + i, haulWords(hauls[i])); } d.setInt("trailers_n", int(hauls.length()));
    }
    void load(LocalStorageClass@ d) override { hauls.resize(0); int n = d.exists("trailers_n") ? d.getInt("trailers_n") : 0; for (int i = 0; i < n; i++) if (d.exists("trailers_" + i)) { Haul@ h = haulFrom(d.getString("trailers_" + i)); if (@h != null) hauls.insertLast(h); } }
}
/// One as a line, for the save and for the others in co-op
string haulWords(Haul@ h)
{
    string s = "1;" + TRL_ID[h.kind] + ";" + h.key + ";" + spot(h.at) + ";" + num(h.yaw) + ";" + (h.friend == "" ? "-" : h.friend) + ";" + (h.paid ? 1 : 0) + ";" + h.behind + ";" + look(h.paint, h.paint, h.dirt, h.cond) + ";" + formatFloat(h.odo, "", 0, 2) + ";" + (h.open ? 1 : 0) + ";";
    for (int i = 0; i < 4; i++) s += num(h.tire[i]) + " " + num(h.psi[i]) + " "; return s + ";" + h.more;
}
Haul@ haulFrom(string s)
{
    array<string>@ f = s.split(";"); if (f.length() < 13) return null; int k = haulKind(f[1]); if (k < 0) return null; Haul h; h.kind = k; h.key = parseInt(f[2]); h.at = unSpot(f[3]); h.yaw = float(parseFloat(f[4])); h.friend = f[5] == "-" ? "" : f[5]; h.paid = f[6] == "1"; h.behind = parseInt(f[7]);
    array<string>@ c = f[8].split("|"); if (c.length() >= 4) { h.paint = unColor(c[0]); h.dirt = float(parseFloat(c[2])); h.cond = float(parseFloat(c[3])); } h.odo = parseFloat(f[9]); h.open = f[10] == "1"; array<string>@ q = f[11].split(" "); for (int i = 0; i < 4 && i * 2 + 1 < int(q.length()); i++) { h.tire[i] = float(parseFloat(q[i * 2])); h.psi[i] = float(parseFloat(q[i * 2 + 1])); }
    h.more = f[12]; return h;
}
/// A value in `more`
string haulGet(Haul@ h, string key) { array<string>@ a = h.more.split(","); for (uint i = 0; i < a.length(); i++) if (a[i].findFirst(key + "=") == 0) return a[i].substr(key.length() + 1); return ""; }
void haulSet(Haul@ h, string key, string value) { array<string>@ a = h.more.split(","); string s = ""; for (uint i = 0; i < a.length(); i++) if (a[i] != "" && a[i].findFirst(key + "=") != 0) s += (s == "" ? "" : ",") + a[i]; if (value != "") s += (s == "" ? "" : ",") + key + "=" + value; h.more = s; }
