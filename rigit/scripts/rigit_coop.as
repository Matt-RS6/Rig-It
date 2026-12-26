// Rig It: co-op for two. The host's game is the world: the friend gets the save, loads it, and from then on both sides tell each other what changed. Included by rigit_list_home.as.
//
// The engine (source/main/network/Coop.h) carries the lines, draws the friend and moves the shared truck. Here is what the lines say, fields apart by tabs:
//   hi                      the friend is in the world
//   m  dollars              the wallet went up or down by this much
//   r  n  text              the parts of the truck     | n: how often the host has spoken about it. The host is the referee: a change made
//   w  n  text              homes, closets, furniture  | without knowing his last word doesn't count, and his own goes out again
//   b  text                 wear, fluids, fuel, air: from whoever works out how the truck moves
//   n / x / p / d  id ...   an item is new, has changed, moved, is gone
//   c  hour day   C ...     the host's clock; C: somebody slept
//   j / J                   the job as the host sees it; the friend picks one or drops it
//   l  look                 what he wears
//   g  text                 the friend's place, pockets and backpack, kept in the host's save under coop_

dictionary saveNo;                      // instance id -> its number in the save, filled by save() and load()
bool coopGuest = false, coopOn = false; // coopGuest: this is a friend's game
string coopTitle = "", coopText = "", coopMark = ""; vector3 coopMarkAt;
const string TB = "\t";

class CoItem { string uid, txt; int id = -1; vector3 p; quaternion q; bool ours = true, inTruck = false, held = false, seen = false; }

string cut3(float v) { return formatFloat(v, "", 0, 3); }
string turnText(quaternion q) { return cut3(q.w) + " " + cut3(q.x) + " " + cut3(q.y) + " " + cut3(q.z); }
quaternion unTurn(string s) { array<string>@ a = s.split(" "); if (a.length() < 4) return quaternion(1, 0, 0, 0); quaternion q(float(parseFloat(a[0])), float(parseFloat(a[1])), float(parseFloat(a[2])), float(parseFloat(a[3]))); q.normalise(); return q; }
float turnGap(quaternion a, quaternion b) { return 1.f - abs(a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z); }

/// The guest's own place and pockets lie in the host's save under another name. Called before anything is read
void coopAdopt(LocalStorageClass@ d)
{
    coopGuest = game.coopState() == 2; if (!coopGuest) return; string mine = d.pack("coop_"); vector3 at = d.getVector3("playerPos") + vector3(1.0f, 0.1f, 0.6f);
    if (mine != "") d.unpack(mine, ""); else { d.setVector3("playerPos", at); d.setInt("packs", 0); d.setInt("packKind", -1); for (int i = 0; i < BAR_N; i++) d.setString("bar" + i, "-"); d.setInt("look_topc", (d.getInt("look_topc") + 3) % 8); d.setFloat("health", 1.f); }
    d.setString("placed", spot(d.getVector3("playerPos")) + " " + WORLD_NO); d.setInt("jobType", J_NONE); d.setString("jobCargo", "none"); d.setInt("jobStage", 0); d.setInt("step", -1); d.setBool("duty", false); d.setBool("keys", true); d.setFloat("hide", 0.f);
}

class CoOp : Feature
{
    LocalStorageClass@ box; array<CoItem@> its; dictionary byUid, byId; bool started = false, friendIn = false; int made = 0; float tItems = 0.f, tFast = 0.f, tSlow = 0.f, tText = 0.f, tClaim = 0.f, out_ = -1.f, hourWas = -1.f;
    float purse = 0.f; string partsLast = "", worldLast = "", stateLast = "", selfLast = "", lookLast = "", jobLast = "", worldWaits = ""; int partsNo = 0, worldNo_ = 0; bool worldThere = false;
    CoOp() { id = "coop"; }
    void begin() override
    {
        forget(); if (!coopGuest) return; started = friendIn = true; purse = money; numberThings(); partsLast = partsText(); worldLast = worldText(); game.coopSend("hi"); good("You are in your friend's game. What you earn, buy and fix belongs to both of you");
    }
    void leave() override { forget(); coopGuest = coopOn = false; }
    void forget() { its.resize(0); byUid.deleteAll(); byId.deleteAll(); started = friendIn = false; made = 0; partsLast = worldLast = stateLast = selfLast = lookLast = jobLast = worldWaits = ""; partsNo = worldNo_ = 0; worldThere = false; coopTitle = coopText = coopMark = ""; out_ = -1.f; hourWas = -1.f; }

    void frame(float dt) override
    {
        if (out_ >= 0.f) { out_ -= dt; if (out_ < 0.f) { out_ = 1e6f; game.pushMessage(MSG_SIM_UNLOAD_TERRN_REQUESTED, {}); game.pushMessage(MSG_GUI_OPEN_MENU_REQUESTED, {}); } return; }
        int st = game.coopState(); coopOn = st >= 2 && started; if (st == 3 && game.coopWantsSave()) hand();
        for (int i = 0; i < 400; i++) { string s = game.coopNext(); if (s == "") break; hear(s); if (out_ >= 0.f) return; }
        if (!coopOn) return;
        game.coopShare(1, truckId); if (liftId >= 0) game.coopShare(2, liftId);
        claims(dt); holdThings();
        if (!friendIn) { tItems -= dt; if (tItems <= 0.f) { tItems = 0.25f; scan(false); } return; }
        if (abs(money - purse) > 0.004f) { game.coopSend("m" + TB + formatFloat(money - purse, "", 0, 2)); purse = money; }
        tItems -= dt; tText -= dt; if (tItems <= 0.f) { tItems = 0.1f; bool deep = tText <= 0.f; if (deep) tText = 0.7f; scan(deep); }
        tFast -= dt; if (tFast <= 0.f) { tFast = 0.3f; string p = partsText(); if (p != partsLast) { partsLast = p; if (!coopGuest) partsNo++; game.coopSend("r" + TB + partsNo + TB + p); } if (!coopGuest) tellJob(); if (lookText(lk) != lookLast) { lookLast = lookText(lk); game.coopSend("l" + TB + lookLast); } }
        tSlow -= dt; if (tSlow <= 0.f) { tSlow = 1.f; slow(); }
        clockFrame(dt);
    }
    /// Host: the friend knocks. The save goes over as it is this moment, and from here on he hears of every change
    void hand()
    {
        forget(); ::save(); numberThings(); purse = money; partsLast = partsText(); worldLast = worldText(); CVarClass@ slot = console.cVarFind("rigit_slot"); game.coopSendSave(slot.getStr()); started = coopOn = true; say("A friend is on the way in", 5.f);
    }
    /// Both sides give the things in the save the same names
    void numberThings()
    {
        for (uint i = 0; i < things.length(); i++) { int no = -1; if (!saveNo.get("" + things[i].getId(), no)) continue; CoItem c; c.uid = "s" + no; c.id = things[i].getId(); c.txt = itemText(things[i]); note(c, things[i]); c.ours = !coopGuest; keep(c); }
    }
    void keep(CoItem@ c) { its.insertLast(c); byUid.set(c.uid, @c); byId.set("" + c.id, @c); }

    // ---------------------------------------------------------------- who moves the truck
    void claims(float dt)
    {
        BeamClass@ t = actorById(truckId); tClaim -= dt; if (tClaim > 0.f || game.coopIsMine() || @t == null || game.coopFriend() == 1 || game.coopRiding()) return; float near = pos.distance(t.getVehiclePosition()), his = game.coopFriendAt().distance(t.getVehiclePosition());
        bool work = @me == null && near < 5.f && (his > 9.f || inputs.isKeyDown(KC_E) || liftGoing != 0); if (work || liftGoing != 0) { tClaim = 0.8f; game.coopClaim(); }
    }

    // ---------------------------------------------------------------- items
    string itemText(ItemClass@ a)
    {
        Item@ it = info(a); return it.kind + TB + formatFloat(it.cond, "", 0, 2) + TB + look(it.c1, it.c2, floor(it.dirt * 20.f) / 20.f, floor(it.fuel * 20.f + 0.5f) / 20.f) + TB + packEngine(it.eng) + TB + it.deco + TB + seatPlace(a.getId()) + TB + (it.tied is rig && it.how != "" ? it.how + "|" + spot(it.ta) + "|" + spot(it.tb) + "|" + spot(it.tc) : "-");
    }
    /// Where it is now: on the truck it counts from the truck
    void note(CoItem@ c, ItemClass@ a)
    {
        BeamClass@ t = actorById(truckId); vector3 p = a.getPosition(); quaternion q = a.getRotation(); c.held = carryId == c.id; c.inTruck = false; if (@t != null && !c.held && p.distance(t.getVehiclePosition()) < 6.f) { vector3 l = toTruck(t, p); if (abs(l.z) < 1.15f && l.y > 0.05f && l.y < 2.6f && l.x > -2.2f && l.x < 5.5f) { c.inTruck = true; p = l; q = truckTurn(t).Inverse() * q; } } c.p = p; c.q = q;
    }
    string where(CoItem@ c) { return (c.held ? "H" : c.inTruck ? "T" : "W") + TB + spot(c.p) + TB + turnText(c.q); }
    void scan(bool deep)
    {
        for (uint i = 0; i < its.length(); i++) its[i].seen = false; bool truckMine = game.coopIsMine(); vector3 his = game.coopFriendAt();
        for (uint i = 0; i < things.length(); i++)
        {
            ItemClass@ a = things[i]; CoItem@ c; if (!byId.get("" + a.getId(), @c)) { if (isStationCan(a)) continue; @c = CoItem(); c.uid = (coopGuest ? "g" : "h") + made++; c.id = a.getId(); c.txt = itemText(a); note(c, a); c.seen = true; keep(c); game.coopSend("n" + TB + c.uid + TB + where(c) + TB + c.txt); continue; }
            c.seen = true; vector3 p = c.p; quaternion q = c.q; bool held = c.held, inT = c.inTruck; CoItem now_; now_.id = c.id; note(now_, a); bool went = now_.held != held || now_.inTruck != inT || now_.p.distance(p) > 0.03f || turnGap(now_.q, q) > 0.002f;
            if (now_.held) c.ours = true; else if (went && !c.ours && !held && (now_.inTruck ? truckMine : !inT && pos.distance(a.getPosition()) + 0.5f < his.distance(a.getPosition()))) c.ours = true;
            if (went && c.ours) { c.p = now_.p; c.q = now_.q; c.held = now_.held; c.inTruck = now_.inTruck; game.coopSend("p" + TB + c.uid + TB + where(c)); }
            else if (went && !held && !inT && now_.p.distance(p) > 0.3f) a.carryTo(p, q);
            if (deep) { string s = itemText(a); if (s != c.txt) { c.txt = s; game.coopSend("x" + TB + c.uid + TB + where(c) + TB + s); } }
        }
        for (int i = int(its.length()) - 1; i >= 0; i--) if (!its[i].seen) { game.coopSend("d" + TB + its[i].uid); lose(i); }
    }
    void lose(int i) { byUid.delete(its[i].uid); byId.delete("" + its[i].id); its.removeAt(i); }
    /// What the friend carries, and what rides on a truck he moves
    void holdThings()
    {
        if (its.length() == 0) return; BeamClass@ t = actorById(truckId); bool shown = !game.coopIsMine(); quaternion r = @t != null ? truckTurn(t) : quaternion(1, 0, 0, 0); float k = clamp(frameTime * 12.f, 0.f, 1.f);
        for (uint i = 0; i < its.length(); i++)
        {
            CoItem@ c = its[i]; if (c.ours && !(c.inTruck && shown)) continue; if (!c.held && !(c.inTruck && shown && @t != null && abs(t.getSpeed()) > 0.3f)) continue; if (c.id == carryId) continue; ItemClass@ a = itemById(c.id); if (@a == null) continue;
            if (c.held) { vector3 p = a.getPosition(); a.carryTo(p.distance(c.p) > 3.f ? c.p : p + (c.p - p) * k, c.q); } else a.carryTo(fromTruck(t, c.p), r * c.q);
        }
    }
    void put(CoItem@ c, array<string>@ f, uint at)
    {
        c.held = f[at] == "H"; c.inTruck = f[at] == "T"; c.p = unSpot(f[at + 1]); c.q = unTurn(f[at + 2]); c.ours = false; ItemClass@ a = itemById(c.id); if (@a == null) return; BeamClass@ t = actorById(truckId);
        if (carryId == c.id && c.held) { if (!coopGuest) { c.ours = true; return; } carryId = -1; hideChain(); } else if (carryId == c.id) carryId = -1;
        if (c.held) return; if (c.inTruck && @t != null) a.carryTo(fromTruck(t, c.p), truckTurn(t) * c.q); else if (!c.inTruck) a.carryTo(c.p, c.q);
    }
    /// f: kind, cond, look (3 bars inside), engine, livery, place on the seat, straps, beginning at `at`
    int build(array<string>@ f, uint at, vector3 p)
    {
        if (f.length() < at + 7) return -1; ItemClass@ a = spawnItem(f[at], p, 0.f, parseFloat(f[at + 1])); if (@a == null) return -1; Item@ it = info(a); if (f[at + 3] != "" && isEngine(f[at])) { @it.eng = unpackEngine(f[at + 3]); dressItem(a); }
        array<string>@ l = f[at + 2].split("|"); if (l.length() >= 4) { if (kindOf(f[at]) >= 0 || isRim(f[at]) || isTire(f[at])) paintItem(a, unColor(l[0]), unColor(l[1]), parseFloat(l[2])); it.fuel = parseFloat(l[3]); } if (f[at + 4] != "") lvDressItem(a, f[at + 4]);
        int s = parseInt(f[at + 5]); if (s >= 0) onSeat_.insertLast(OnSeat(a.getId(), -1, s, 0.f)); array<string>@ g = f[at + 6].split("|"); if (g.length() == 4) { @it.tied = rig; it.how = g[0]; it.ta = unSpot(g[1]); it.tb = unSpot(g[2]); it.tc = unSpot(g[3]); dressTied(a); } return a.getId();
    }

    // ---------------------------------------------------------------- the truck
    string partsText()
    {
        string s = rig.frame + ";" + look(rig.trim, rig.trim, 0.f, 0.f); for (uint i = 0; i < NS; i++) s += ";" + rig.kind[i] + "!" + look(rig.c1[i], rig.c2[i], 0.f, 0.f) + "!" + rig.deco[i]; return s;
    }
    void readParts(string s)
    {
        array<string>@ f = s.split(";"); if (f.length() < NS + 2) return; rig.frame = parseInt(f[0]); color trim = unColor(f[1].split("|")[0]);
        for (uint i = 0; i < NS; i++) { array<string>@ g = f[i + 2].split("!"); if (g.length() < 3) return; array<string>@ c = g[1].split("|"); if (rig.kind[i] != g[0]) { rig.kind[i] = g[0]; rig.cond[i] = 1.f; } rig.c1[i] = unColor(c[0]); rig.c2[i] = unColor(c[1]); rig.deco[i] = g[2]; }
        dyeRig(rig, trim); refit(rig); game.coopShare(1, truckId); partsLast = partsText(); forgetSpots(); @me = game.getCurrentTruck();
    }
    string stateText()
    {
        BeamClass@ t = actorById(truckId); if (@t == null) return ""; string s = ""; for (uint i = 0; i < NS; i++) s += (i > 0 ? " " : "") + cut3(rig.cond[i]) + " " + formatFloat(rig.dirt[i], "", 0, 2); s += TB; for (int i = 0; i < 4; i++) s += cut3(rig.psi[i]) + " ";
        return s + TB + cut3(rig.oil) + " " + cut3(rig.oilLife) + " " + cut3(rig.water) + " " + cut3(rig.fluid) + " " + cut3(rig.clutch) + " " + cut3(rig.cap) + " " + formatFloat(rig.tWater, "", 0, 0) + " " + formatFloat(rig.tOil, "", 0, 0) + " " + formatFloat(rig.tTrans, "", 0, 0) + " " + formatFloat(fuelIn(t), "", 0, 2) + TB + formatFloat(rig.odo, "", 0, 2) + TB + formatFloat(rig.eKm, "", 0, 2) + TB + panelsText(rig);
    }
    void readState(array<string>@ f)
    {
        BeamClass@ t = actorById(truckId); if (f.length() < 7 || @t == null) return; array<string>@ a = f[1].split(" "), b = f[2].split(" "), c = f[3].split(" "); if (a.length() < NS * 2 || b.length() < 4 || c.length() < 10) return; float dirt = 0.f;
        for (uint i = 0; i < NS; i++) { rig.cond[i] = parseFloat(a[i * 2]); float d = parseFloat(a[i * 2 + 1]); dirt += abs(d - rig.dirt[i]); rig.dirt[i] = d; } for (int i = 0; i < 4; i++) rig.psi[i] = parseFloat(b[i]);
        rig.oil = parseFloat(c[0]); rig.oilLife = parseFloat(c[1]); rig.water = parseFloat(c[2]); rig.fluid = parseFloat(c[3]); rig.clutch = parseFloat(c[4]); rig.cap = parseFloat(c[5]); rig.tWater = parseFloat(c[6]); rig.tOil = parseFloat(c[7]); rig.tTrans = parseFloat(c[8]); setFuel(t, parseFloat(c[9])); rig.odo = parseFloat(f[4]); rig.eKm = parseFloat(f[5]);
        if (panelsText(rig) != f[6]) panelsFrom(rig, f[6]); for (int i = 0; i < 4; i++) applyWheel(rig, t, i); applySprings(rig, t); if (dirt > 0.3f) paintRig(rig, t); lockDoors(rig, t); blockStart(rig, t); t.setOdometer(rig.odo / 1.609344);
    }

    // ---------------------------------------------------------------- homes, closets, furniture
    LocalStorageClass@ emptyBox() { if (@box == null) @box = LocalStorageClass("coop_share", "game", "Savegames"); box.deleteAll(); return box; }
    string worldText() { LocalStorageClass@ d = emptyBox(); saveHouse(d); saveFlats(d); Feature@ f = featureOf("furn"); if (@f != null) f.save(d); return d.pack(""); }
    bool handsFull() { return held != "" || cover != ""; }
    void readWorld(string s)
    {
        LocalStorageClass@ d = emptyBox(); d.unpack(s, ""); if (screen != SCR_NONE && screen != SCR_MAP) closeScreen(); loadHouse(d); int n = d.exists("homes") ? d.getInt("homes") : 0;
        for (int i = 0; i < n; i++)
        {
            string k = "home" + i, id_ = d.getString(k + "id"); Place@ a = null; for (uint j = 0; j < homes.length(); j++) if (homes[j].id == id_) @a = homes[j]; if (@a == null) continue; bool fresh = !a.mine; a.mine = true; a.light = d.getBool(k + "light"); for (int j = 0; j < 2; j++) a.upTo[j] = d.getBool(k + "up" + j) ? 1.f : 0.f;
            a.store.resize(0); int m = d.getInt(k + "stored"); for (int j = 0; j < m && j < STORE_N; j++) a.store.insertLast(d.getString(k + "store" + j)); if (fresh) { buildHome(a); furnish(a); showHome(a); plP.resize(0); }
        }
        loadFlats(d); Feature@ f = featureOf("furn"); if (@f != null) { f.load(d); f.begin(); Furniture@ u = cast<Furniture>(f); if (@u != null) u.upLev_ = -99; } worldLast = worldText();
    }
    void slow()
    {
        if (worldWaits != "" && !handsFull()) { string s = worldWaits; worldWaits = ""; readWorld(s); }
        if (!handsFull() && worldWaits == "") { string s = worldText(); if (s != worldLast) { worldLast = s; if (!coopGuest) worldNo_++; game.coopSend("w" + TB + worldNo_ + TB + s); } }
        if (game.coopIsMine()) { string s = stateText(); if (s != stateLast) { stateLast = s; game.coopSend("b" + TB + s); } }
        if (coopGuest)
        {
            LocalStorageClass@ d = emptyBox(); savePack(d); saveLook(d); for (int i = 0; i < BAR_N; i++) d.setString("bar" + i, bar_[i] == "" ? "-" : bar_[i]); d.setFloat("health", floor(health * 50.f) / 50.f); d.setFloat("awake", floor(awake * 50.f) / 50.f);
            BeamClass@ t = actorById(truckId); vector3 p = @me != null || game.coopRiding() ? (@t != null ? fromTruck(t, vector3(1.3f, 0, 1.6f)) : pos) : pos; d.setVector3("playerPos", vector3(floor(p.x + 0.5f), p.y, floor(p.z + 0.5f))); string s = d.pack(""); if (s != selfLast) { selfLast = s; game.coopSend("g" + TB + s); }
        }
    }

    // ---------------------------------------------------------------- clock and job
    void clockFrame(float dt)
    {
        float h = game.getHour(); if (hourWas >= 0.f) { float d = h - hourWas; if (d < -12.f) d += 24.f; if (abs(d) > 0.25f) game.coopSend("C" + TB + cut3(h) + TB + dayCount); } hourWas = h; if (!coopGuest) { tClock -= dt; if (tClock <= 0.f) { tClock = 4.f; game.coopSend("c" + TB + cut3(h) + TB + dayCount); } }
    }
    float tClock = 0.f;
    void tellJob() { string s = job.type == J_NONE ? "" : jobTitle + TB + jobSays + TB + markLabel + TB + spot(markAt); if (s != jobLast) { jobLast = s; game.coopSend("j" + TB + s); } }

    void hear(string s)
    {
        array<string>@ f = s.split(TB); string k = f[0];
        if (k.findFirst("bye|") == 0) { string why = k.substr(4); coopOn = friendIn = false; if (coopGuest) { bad(why + ". Your friend keeps the save, back to the menu"); out_ = 4.f; game.coopStop(""); } else if (started) { bad(why); ::save(); forget(); } return; }
        if (!started) return;
        if (k == "hi") { friendIn = true; lookLast = stateLast = jobLast = ""; tClock = 0.f; good("Your friend is here"); return; } if (f.length() < 2) return;
        CoItem@ c = null; if (k == "p" || k == "d" || k == "x" || k == "n") byUid.get(f[1], @c);
        if (k == "m") { float d = parseFloat(f[1]); money += d; purse += d; say((d > 0.f ? "Your friend made " : "Your friend spent ") + cash(abs(d)), 3.f); if (!coopGuest) saveSoon(); }
        else if (k == "p" && f.length() >= 5) { if (@c != null) put(c, f, 2); }
        else if (k == "d") { if (@c == null) return; for (uint i = 0; i < its.length(); i++) if (its[i] is c) { if (carryId == c.id) { carryId = -1; hideChain(); } dropItem(c.id); lose(i); break; } }
        else if ((k == "n" || k == "x") && f.length() >= 12)
        {
            BeamClass@ t = actorById(truckId); vector3 p = unSpot(f[3]); if (f[2] == "T" && @t != null) p = fromTruck(t, p); if (@c != null) { byId.delete("" + c.id); if (carryId == c.id) { carryId = -1; hideChain(); } dropItem(c.id); c.id = build(f, 5, p); byId.set("" + c.id, @c); } else { @c = CoItem(); c.uid = f[1]; c.id = build(f, 5, p); if (c.id < 0) return; keep(c); }
            put(c, f, 2); ItemClass@ a = itemById(c.id); if (@a != null) c.txt = itemText(a);
        }
        else if (k == "r" && f.length() >= 3) { int n = parseInt(f[1]); if (coopGuest) { partsNo = n; readParts(f[2]); } else if (n == partsNo && partsText() == partsLast) readParts(f[2]); else { partsNo++; partsLast = partsText(); game.coopSend("r" + TB + partsNo + TB + partsLast); } }
        else if (k == "w" && f.length() >= 3) { string w = s.substr(3 + f[1].length()); int n = parseInt(f[1]); if (coopGuest) { worldNo_ = n; if (handsFull()) worldWaits = w; else readWorld(w); } else if (n == worldNo_ && !handsFull() && worldText() == worldLast) readWorld(w); else { worldNo_++; if (!handsFull()) worldLast = worldText(); game.coopSend("w" + TB + worldNo_ + TB + worldLast); } }
        else if (k == "b") { if (!game.coopIsMine()) readState(f); }
        else if (k == "l") game.coopFriendLook(f[1]);
        else if (k == "g" && !coopGuest) db.unpack(s.substr(2), "coop_");
        else if ((k == "c" || k == "C") && f.length() >= 3) { float h = parseFloat(f[1]), d = abs(h - game.getHour()); if (d > 12.f) d = 24.f - d; if (d > 0.06f) { game.setHour(h); hourWas = game.getHour(); } dayCount = parseInt(f[2]); }
        else if (k == "j") { if (f.length() >= 5) { coopTitle = f[1]; coopText = f[2]; coopMark = f[3]; coopMarkAt = unSpot(f[4]); } else coopTitle = coopText = coopMark = ""; }
        else if (k == "J" && !coopGuest)
        {
            if (f[1] == "drop") { if (job.type != J_NONE) failJob("Your friend dropped the job"); return; } if (f.length() < 10 || job.type != J_NONE) return;
            Job j; j.type = parseInt(f[1]); j.src = parseInt(f[2]); j.dst = parseInt(f[3]); j.count = parseInt(f[4]); j.cargo = f[5]; j.pay = parseFloat(f[6]); j.limit = parseFloat(f[7]); j.km = parseFloat(f[8]); board.resize(1); @board[0] = j; dutyLine = trialsLine = -1; string m = menuId; boardChoice(0); say("Your friend took a job", 4.f);
        }
    }
    void draw(float dt) override
    {
        if (!coopOn || !friendIn || game.coopFriend() < 0) return; vector3 p = game.coopFriendAt(); float d = pos.distance(p); if (d > 5.f && game.coopFriend() != 2 && !game.coopRiding()) drawTag("rigit_friend", p + vector3(0, 2.0f, 0), "Friend", color(0.45f, 0.78f, 1.f, 1));
    }
}
/// The friend's board: his pick goes to the host, whose game runs the job
void coopTake(Job@ j) { game.coopSend("J" + TB + j.type + TB + j.src + TB + j.dst + TB + j.count + TB + j.cargo + TB + formatFloat(j.pay, "", 0, 0) + TB + formatFloat(j.limit, "", 0, 0) + TB + cut3(j.km) + TB + "-"); }
