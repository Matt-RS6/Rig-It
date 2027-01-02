// Rig It: co-op, the others see the bikes too. The same way as the trailers, see rigit_trailer_coop.as. Included by rigit_list_home.as.
//
// How one moves goes the way of the vehicles (game.coopShare), and with it who sits on it. The facts, each a word with a name in front:
//   f whose  p paid  q gas and two-stroke oil  d dirt  s on the stand, lying  t trailer, where on it, strapped  x what is in the box  o kilometers  @ place  .name a part: what, condition, color
// Whoever rides it works out how it moves, or whoever stands next to it, or whoever has the trailer it stands on. On the trailer every game puts it where it belongs by itself.

class CoBike { int key = 0, trailer = 0; bool seen = false, was = false, stand = false, lying = false, tied = false; array<string> told; float next = 0.f, claimed = -9.f; vector3 hostAt; }
BikeNet theBikeNet;
Bike@ bikeOfKey(int key) { for (uint i = 0; i < bikes.length(); i++) if (bikes[i].key == key) return bikes[i]; return null; }
/// This game says how it moves and what becomes of it
bool bikeOurs(const Bike@ b) { return !coopOn || game.coopIsMine(b.key); }
/// Before you do something to it
void bikeTake(Bike@ b) { if (@b != null && !bikeOurs(b) && game.coopDriver(b.key) < 0) { game.coopClaim(b.key); theBikeNet.took(b, theBikeNet.of(b.key)); } }
/// On a trailer as far as the others know. While somebody pushes it up or down they see it move
int bikeStandsOn(Bike@ b) { return @theBikeHaul != null && b is theBikeHaul.moving ? 0 : b.onTrailer; }

class BikeNet
{
    array<CoBike@> all;
    CoBike@ of(int key) { for (uint i = 0; i < all.length(); i++) if (all[i].key == key) return all[i]; return null; }
    CoOp@ net() { return cast<CoOp>(featureOf("coop")); }
    void forget() { all.resize(0); }
    /// It has just come into the world or was built anew
    void put(Bike@ b) { if (!coopOn) return; CoBike@ c = of(b.key); if (@c == null) return; game.coopShare(b.key, b.id); c.next = min(c.next, now + 0.1f); }

    void frame(bool tell)
    {
        for (uint i = 0; i < all.length(); i++) all[i].seen = false;
        for (uint i = 0; i < bikes.length(); i++)
        {
            Bike@ b = bikes[i]; CoBike@ c = of(b.key); if (@c == null) { @c = CoBike(); c.key = b.key; if (tell) game.coopClaim(b.key); c.told = facts(b, null, true); c.was = true; same(b, c); all.insertLast(c); if (tell) game.coopSend(whole(b, c)); }
            c.seen = true; game.coopShare(b.key, b.id);
        }
        for (int i = int(all.length()) - 1; i >= 0; i--) if (!all[i].seen) { game.coopShare(all[i].key, -1); if (tell) game.coopSend("bo" + TB + all[i].key); all.removeAt(i); }
        if (!tell) return; for (uint i = 0; i < bikes.length(); i++) { CoBike@ c = of(bikes[i].key); owner(bikes[i], c); news(bikes[i], c); }
    }
    void same(Bike@ b, CoBike@ c) { c.trailer = bikeStandsOn(b); c.stand = b.stand; c.lying = b.lying; c.tied = b.tied; }
    /// From now on it is ours: it goes on from how it was seen
    void took(Bike@ b, CoBike@ c)
    {
        if (@c != null) c.was = true; b.was = -1.f; BeamClass@ t = b.it(); if (@t == null) return; EngineClass@ e = t.getEngine(); if (@e != null) e.setFuel(b.fuel); if (b.onTrailer == 0) t.takeBike(b.stand, b.lying); t.setDoorsLocked(bikeStays(b) != "");
    }
    void owner(Bike@ b, CoBike@ c)
    {
        bool mine = game.coopIsMine(b.key); if (c.was && !mine) c.claimed = max(c.claimed, now + 0.5f); if (mine && !c.was) took(b, c); c.was = mine; if (mine || now - c.claimed < 0.7f) return;
        bool take = b is onBike || (@theBikeHaul != null && b is theBikeHaul.moving); BeamClass@ t = b.it();
        if (!take && game.coopDriver(b.key) < 0) { if (b.onTrailer != 0) take = game.coopIsMine(b.onTrailer); else if (@t != null) { vector3 at = t.getVehiclePosition(); float d = pos.distance(at), his = coopNearest(at); take = (@me == null && d < 4.f && (his > 9.f || inputs.isKeyDown(KC_E))) || (d < 200.f && his > 200.f); } }
        if (take) { c.claimed = now; game.coopClaim(b.key); took(b, c); }
    }

    // ---- the facts
    string toldOf(CoBike@ c, string name) { if (@c != null) for (uint i = 0; i < c.told.length(); i++) if (c.told[i].findFirst(name + "=") == 0) return c.told[i].substr(name.length() + 1); return ""; }
    string partFact(Bike@ b, CoBike@ c, int s)
    {
        string look_ = num(b.paint[s].r) + "," + num(b.paint[s].g) + "," + num(b.paint[s].b), k = b.part[s] == "" ? "-" : b.part[s], old = toldOf(c, "." + BS_ID[s]); array<string>@ q = old.split(" "); if (q.length() == 3 && q[0] == k && q[2] == look_ && abs(float(parseFloat(q[1])) - b.cond[s]) < 0.01f) return old; return k + " " + num(b.cond[s]) + " " + look_;
    }
    array<string> facts(Bike@ b, CoBike@ c, bool mine)
    {
        array<string> f = {"f=" + (b.friend == "" ? "-" : b.friend), "p=" + (b.paid ? 1 : 0), "q=" + theHauls.slow(toldOf(c, "q"), b.fuel, b.oil, 0.12f, 0.02f), "d=" + theHauls.slow(toldOf(c, "d"), b.dirt, 0.f, 0.03f, 1.f), "s=" + (b.stand ? 1 : 0) + " " + (b.lying ? 1 : 0)}; int on = bikeStandsOn(b);
        f.insertLast("t=" + on + (on == 0 ? " 0 0 0" : " " + num(b.sx) + " " + num(b.sz) + " " + (b.tied ? 1 : 0))); string x = ""; for (uint i = 0; i < b.boxed.length(); i++) x += (i > 0 ? "/" : "") + boxCode(b.boxed[i]); f.insertLast("x=" + x);
        string o = toldOf(c, "o"), p = toldOf(c, "@"); if (o == "" || (mine && abs(float(parseFloat(o) - b.odo)) > 0.15f)) o = formatFloat(b.odo, "", 0, 2); f.insertLast("o=" + o);
        array<string>@ q = p.split(" "); if (q.length() != 4 || (mine && (unSpot(p).distance(b.at) > 0.15f || abs(float(parseFloat(q[3])) - b.yaw) > 2.f))) p = spot(b.at) + " " + num(b.yaw); f.insertLast("@=" + p);
        for (uint i = 0; i < BS_ID.length(); i++) if (b.mine(i)) f.insertLast("." + BS_ID[i] + "=" + partFact(b, c, i)); return f;
    }
    bool built = false, dress = false;             // what the facts just heard ask for: other parts, or only other numbers
    void hearFact(Bike@ b, CoBike@ c, string s)
    {
        int e = s.findFirst("="); if (e < 1) return; string n = s.substr(0, e), v = s.substr(e + 1); array<string>@ q = v.split(" "); BeamClass@ t = b.it(); bool ours = game.coopIsMine(b.key); for (int i = int(c.told.length()) - 1; i >= 0; i--) if (c.told[i].findFirst(n + "=") == 0) c.told.removeAt(i); c.told.insertLast(s);
        if (n.substr(0, 1) == ".") { int i = bikeSlot(b.kind, n.substr(1)); if (i < 0 || q.length() != 3) return; string k = bikeKind(q[0]) >= 0 && BK_SLOT[bikeKind(q[0])] == i ? q[0] : ""; if (k != b.part[i]) built = true; else dress = true; b.part[i] = k; b.cond[i] = float(parseFloat(q[1])); b.paint[i] = unColor(q[2]); return; }
        if (n == "f") b.friend = v == "-" ? "" : v; else if (n == "p") b.paid = v == "1"; else if (n == "o") b.odo = parseFloat(v); else if (n == "d") { b.dirt = float(parseFloat(q[0])); dress = true; }
        else if (n == "q" && q.length() == 2) { b.fuel = float(parseFloat(q[0])); b.oil = float(parseFloat(q[1])); if (@t != null) { EngineClass@ g = t.getEngine(); if (@g != null) { g.setFuel(b.fuel); b.was = b.fuel; } } }
        else if (n == "s" && q.length() == 2) { b.stand = c.stand = q[0] == "1"; b.lying = c.lying = q[1] == "1"; dress = true; if (ours && @t != null && b.onTrailer == 0) { if (t.isBikeHeld() != b.stand) t.setBikeHeld(b.stand); if (t.isBikeDown() != b.lying) { if (b.lying) t.dropBike(); else t.raiseBike(); } } }
        else if (n == "t" && q.length() == 4) { int on = parseInt(q[0]); bool tie = q[3] == "1"; if (tie != b.tied) built = true; if (on != b.onTrailer) { dress = true; if (on == 0 && @t != null) t.endRide(false); } b.onTrailer = c.trailer = on; b.sx = float(parseFloat(q[1])); b.sz = float(parseFloat(q[2])); b.tied = c.tied = tie; }
        else if (n == "x") { b.boxed.resize(0); array<string>@ a = v.split("/"); for (uint i = 0; i < a.length(); i++) if (a[i] != "") b.boxed.insertLast(boxPlain(a[i])); }
        else if (n == "@" && q.length() == 4) { if (@t == null || !ours) { b.at = unSpot(v); b.yaw = float(parseFloat(q[3])); } }
    }
    void heard(Bike@ b) { BeamClass@ t = b.it(); if (@t != null) { if (built) bikeRefit(b); else if (dress) bikeApply(b, t); } built = dress = false; }
    string whole(Bike@ b, CoBike@ c) { return "bh" + TB + b.key + TB + BIKE_ID[b.kind] + TB + join(c.told, TB); }
    void news(Bike@ b, CoBike@ c)
    {
        bool quick = b.stand != c.stand || b.lying != c.lying || b.tied != c.tied || bikeStandsOn(b) != c.trailer; if (!quick && now < c.next) return; c.next = now + 1.f; same(b, c); bool mine = game.coopIsMine(b.key); array<string> f = facts(b, c, mine); string s = ""; for (uint i = 0; i < f.length(); i++) if (c.told.find(f[i]) < 0) s += TB + f[i]; c.told = f; if (s != "") game.coopSend("bi" + TB + b.key + TB + (mine ? "1" : "0") + s);
    }
    int sum(CoBike@ c)
    {
        array<string> a; for (uint i = 0; i < c.told.length(); i++) { string k = c.told[i].substr(0, 2); if (k != "@=" && k != "o=") a.insertLast(c.told[i]); } a.sortAsc(); string s = join(a, TB); uint x = 5381; for (uint i = 0; i < s.length(); i++) x = x * 33 + s[i]; return int(x & 0x3fffffff);
    }
    /// Host: which ones there are, and where they stand
    void list() { string s = "be"; for (uint i = 0; i < bikes.length(); i++) { Bike@ b = bikes[i]; CoBike@ c = of(b.key); if (@c == null) continue; s += TB + b.key + " " + sum(c); if (b.onTrailer == 0 && game.coopDriver(b.key) < 0 && b !is onBike) s += " " + num(b.yaw) + " " + spot(b.at); } game.coopSend(s); }
    float listAt = -9.f;
    void hearList(array<string>@ f)
    {
        if (!coopGuest || now - listAt < 2.f) return; listAt = now; CoOp@ n = net(); for (uint i = 0; i < all.length(); i++) all[i].seen = false;
        for (uint i = 1; i < f.length(); i++)
        {
            array<string>@ a = f[i].split(" "); if (a.length() < 2) continue; int key = parseInt(a[0]); Bike@ b = bikeOfKey(key); CoBike@ c = of(key); bool lack = @b == null || @c == null; if (@c != null) c.seen = true;
            if (n.stays("b" + key, lack || sum(c) != int(parseInt(a[1])))) { game.log("[RigIt|Coop] bike " + key + (lack ? " is missing here" : " is different here") + ", asking the host"); game.coopSend("bE" + TB + key); } if (lack || a.length() < 6) continue;
            vector3 p(float(parseFloat(a[3])), float(parseFloat(a[4])), float(parseFloat(a[5]))); bool still = flat(p, c.hostAt) < 0.3f; c.hostAt = p; if (!n.stays("bat" + key, still && flat(p, b.at) > 2.5f && !game.coopIsMine(key) && b !is onBike)) continue;
            game.log("[RigIt|Coop] bike " + key + " stands at " + spot(p) + ", not at " + spot(b.at)); if (@b.it() != null) bikeDoze(b); b.at = p; b.yaw = float(parseFloat(a[2]));
        }
        for (int i = int(all.length()) - 1; i >= 0; i--) { CoBike@ c = all[i]; if (!n.stays("bno" + c.key, !c.seen)) continue; Bike@ b = bikeOfKey(c.key); game.log("[RigIt|Coop] the host has no bike " + c.key); if (@b == null) continue; if (b.paid && b.friend == mySelf()) game.coopSend(whole(b, c)); else { all.removeAt(i); game.coopShare(b.key, -1); loseBike(b); } }
    }
    void hear(array<string>@ f, int from)
    {
        if (f[0] == "be") { hearList(f); return; } int key = parseInt(f[1]); Bike@ b = bikeOfKey(key); CoBike@ c = of(key);
        if (f[0] == "bE") { if (coopGuest) return; if (@b == null || @c == null) { game.coopSendTo(from, "bo" + TB + key); return; } news(b, c); game.coopSendTo(from, whole(b, c)); }
        else if (f[0] == "bo") { for (int i = int(all.length()) - 1; i >= 0; i--) if (all[i].key == key) all.removeAt(i); game.coopShare(key, -1); if (@b != null) { if (b is onBike) game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); loseBike(b); } }
        else if (f[0] == "bh" && f.length() > 3)
        {
            int k = BIKE_ID.find(f[2]); if (k < 0) { game.log("[RigIt|Coop] no bike like " + f[2] + " here"); return; } if (@b == null) { @b = Bike(k); b.key = key; bikes.insertLast(b); } if (@c == null) { @c = CoBike(); c.key = key; all.insertLast(c); } for (uint i = 3; i < f.length(); i++) hearFact(b, c, f[i]); heard(b);
        }
        else if (f[0] == "bi" && f.length() > 3 && @b != null && @c != null)
        {
            bool mine = game.coopIsMine(key); string s = ""; for (uint i = 3; i < f.length(); i++) { hearFact(b, c, f[i]); if (f[i].substr(0, 1) != "@") s += TB + f[i]; } heard(b); if (mine && f[2] == "0" && s != "") game.coopSend("bi" + TB + key + TB + "1" + s);
        }
    }
}
