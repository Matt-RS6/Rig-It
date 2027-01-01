// Rig It: co-op, the others see the trailers too. Hangs in rigit_trailers.as. Included by rigit_list_home.as.
//
// How a trailer moves goes the way of the vehicles (game.coopShare, Coop.cpp). What there is to know about it is a handful of facts, each a word with a name in front:
//   f whose  p paid  b what pulls it  c color  d dirt and condition  o miles  r ramps or doors open  0-3 tires and air  @ place  .name what the files beside this one keep (haulSet)
// Anybody may change one of them, and only what has changed is sent (i). Wear, miles and place come from whoever moves it, he also has the last word when two things cross.
// Every few seconds the host says which ones there are, with a number for the facts of each (e). Who has it differently asks for all of it (E), and that is the answer (h).
// Whoever moves the truck moves the trailer on it, and what stands on that: on his computer they are hooked together, on the others they are only shown.

class CoHaul { int key = 0, behind = 0; bool open = false, seen = false, was = false; array<string> told; float next = 0.f, claimed = -9.f; vector3 hostAt; }      // told: the facts the others know
HaulNet theHauls;

/// A vehicle that is tied down on a trailer: it belongs to whoever has the trailer
bool haulTied(int key) { for (uint i = 0; i < hauls.length(); i++) if (tiedOn(hauls[i]) == key) return true; return false; }
/// Another one's truck has it, and he is the one who moves that
bool haulTaken(Haul@ h) { return coopOn && h.behind != 0 && !game.coopIsMine(h.behind); }
/// How far away it is, for coming into the world and going. Behind a friend it comes and goes with his truck, and it comes at the ball of that
float haulFar(Haul@ h, BeamClass@ t, float d)
{
    if (!coopOn || h.behind == 0) return d; BeamClass@ c = carOf(h.behind); vector3 w; bool driven = driverAt(h.behind, w);
    if (@t == null && @c != null) { vector3 b = nodeAt(c, "fr_HT"); if (flat(b, h.at) > 0.5f) { h.at = b; h.at.y = floorFor(vector3(b.x, b.y - 0.4f, b.z)); float y = truckYaw(c), a = h.yaw - y; while (a > 180.f) a -= 360.f; while (a < -180.f) a += 360.f; if (abs(a) > 50.f) h.yaw = y; } }
    return !driven ? d : @c == null ? 1e6f : 0.f;
}

class HaulNet
{
    array<CoHaul@> all; bool hooked = false;
    CoHaul@ of(int key) { for (uint i = 0; i < all.length(); i++) if (all[i].key == key) return all[i]; return null; }
    CoOp@ net() { return cast<CoOp>(featureOf("coop")); }
    void forget() { all.resize(0); }

    /// With the vehicles, every frame. tell: the others hear of what came and went
    void frame(bool tell)
    {
        for (uint i = 0; i < all.length(); i++) all[i].seen = false;
        for (uint i = 0; i < hauls.length(); i++)
        {
            Haul@ h = hauls[i]; CoHaul@ c = of(h.key); if (@c == null) { @c = CoHaul(); c.key = h.key; if (tell) game.coopClaim(h.key); c.told = facts(h, null, true); c.behind = h.behind; c.open = h.open; all.insertLast(c); if (tell) game.coopSend(whole(h, c)); }
            c.seen = true; game.coopShare(h.key, h.id); BeamClass@ t = h.it(), by = h.behind == 0 ? null : carOf(h.behind); bool on = @t != null && @by != null; game.coopTow(h.key, on ? h.behind : 0, on ? by.getNodeByName("fr_HT") : -1, on ? t.getNodeByName("tl_C") : -1, tiedOn(h));      // here it is shown on the ball, whatever the line does
        }
        for (int i = int(all.length()) - 1; i >= 0; i--) if (!all[i].seen) { game.coopShare(all[i].key, -1); if (tell) game.coopSend("o" + TB + all[i].key); all.removeAt(i); }
        if (!tell) return; for (uint i = 0; i < hauls.length(); i++) { Haul@ h = hauls[i]; CoHaul@ c = of(h.key); owner(h, c); news(h, c); }
    }
    /// Who works out how it moves: whoever does that for its truck. One that stands by itself: as with the vehicles, see CoOp.claims()
    void owner(Haul@ h, CoHaul@ c)
    {
        bool mine = game.coopIsMine(h.key), was = c.was; if (c.was && !mine) c.claimed = max(c.claimed, now + 0.5f); c.was = mine;       // somebody has just taken it: what he wants with it is on its way
        if (mine) { if (!was) h.want = 0.f; int k = tiedOn(h); if (k != 0 && !game.coopIsMine(k) && game.coopDriver(k) < 0) game.coopClaim(k); return; }
        if (now - c.claimed < 0.7f) return; bool take = false; BeamClass@ t = h.it();
        if (h.behind != 0) take = game.coopIsMine(h.behind) && (@t != null || @carOf(h.behind) == null);
        else if (@t != null) { vector3 at = t.getVehiclePosition(); float d = pos.distance(at), his = coopNearest(at); take = (@me == null && d < 6.f && (his > 12.f || inputs.isKeyDown(KC_E))) || (d < 200.f && his > 200.f); }
        if (take) { c.claimed = now; h.want = 0.f; game.coopClaim(h.key); }
    }

    // ---- the facts
    string toldOf(CoHaul@ c, string name) { if (@c != null) for (uint i = 0; i < c.told.length(); i++) if (c.told[i].findFirst(name + "=") == 0) return c.told[i].substr(name.length() + 1); return ""; }
    /// The same as before as long as it has hardly changed
    string slow(string old, float a, float b, float sa, float sb) { array<string>@ q = old.split(" "); if (q.length() == 2 && abs(float(parseFloat(q[0])) - a) < sa && abs(float(parseFloat(q[1])) - b) < sb) return old; return num(a) + " " + num(b); }
    array<string> facts(Haul@ h, CoHaul@ c, bool mine)
    {
        array<string> f = {"f=" + (h.friend == "" ? "-" : h.friend), "p=" + (h.paid ? 1 : 0), "b=" + h.behind, "c=" + num(h.paint.r) + "," + num(h.paint.g) + "," + num(h.paint.b), "r=" + (h.open ? 1 : 0), "d=" + slow(toldOf(c, "d"), h.dirt, h.cond, 0.03f, 0.01f)};
        for (int i = 0; i < 4; i++) f.insertLast(i + "=" + slow(toldOf(c, "" + i), h.tire[i], h.psi[i], 0.004f, 0.7f));
        string o = toldOf(c, "o"), p = toldOf(c, "@"); if (o == "" || (mine && abs(float(parseFloat(o) - h.odo)) > 0.15f)) o = formatFloat(h.odo, "", 0, 2); f.insertLast("o=" + o);
        array<string>@ q = p.split(" "); if (q.length() != 4 || (mine && (unSpot(p).distance(h.at) > 0.15f || abs(float(parseFloat(q[3])) - h.yaw) > 1.f))) p = spot(h.at) + " " + num(h.yaw); f.insertLast("@=" + p);
        array<string>@ m = h.more.split(","); for (uint i = 0; i < m.length(); i++) if (m[i] != "") f.insertLast("." + m[i]); return f;
    }
    void hearFact(Haul@ h, CoHaul@ c, string s)
    {
        int e = s.findFirst("="); if (e < 1) return; string n = s.substr(0, e), v = s.substr(e + 1); BeamClass@ t = h.it();
        for (int i = int(c.told.length()) - 1; i >= 0; i--) if (c.told[i].findFirst(n + "=") == 0) c.told.removeAt(i); if (v != "" || n.substr(0, 1) != ".") c.told.insertLast(s);
        if (n.substr(0, 1) == ".") { haulSet(h, n.substr(1), v); return; } array<string>@ q = v.split(" ");
        if (n == "f") h.friend = v == "-" ? "" : v; else if (n == "p") h.paid = v == "1"; else if (n == "b") h.behind = c.behind = parseInt(v); else if (n == "r") h.open = c.open = v == "1"; else if (n == "o") h.odo = parseFloat(v);
        else if (n == "c") { h.paint = unColor(v); haulDress(h, t); } else if (n == "d" && q.length() == 2) { bool other = abs(float(parseFloat(q[0])) - h.dirt) > 0.05f; h.dirt = float(parseFloat(q[0])); h.cond = float(parseFloat(q[1])); if (other) haulDress(h, t); }
        else if (n == "@" && q.length() == 4) { if (@t == null || !game.coopIsMine(h.key)) { h.at = unSpot(v); h.yaw = float(parseFloat(q[3])); } }
        else if (q.length() == 2) { int i = parseInt(n); if (i >= 0 && i < 4) { h.tire[i] = float(parseFloat(q[0])); h.psi[i] = float(parseFloat(q[1])); haulWheel(h, t, i); } }
    }
    string whole(Haul@ h, CoHaul@ c) { return "h" + TB + h.key + TB + h.id_() + TB + join(c.told, TB); }
    /// What is different from what the others know. Once a second is enough, unless it was hooked up, dropped or opened
    void news(Haul@ h, CoHaul@ c)
    {
        bool quick = h.behind != c.behind || h.open != c.open; if (!quick && now < c.next) return; c.next = now + 1.f; c.behind = h.behind; c.open = h.open; bool mine = game.coopIsMine(h.key); array<string> f = facts(h, c, mine); string s = "";
        for (uint i = 0; i < f.length(); i++) if (c.told.find(f[i]) < 0) s += TB + f[i];
        for (uint i = 0; i < c.told.length(); i++) if (c.told[i].substr(0, 1) == ".") { string n = c.told[i].substr(0, c.told[i].findFirst("=") + 1); bool has = false; for (uint k = 0; k < f.length(); k++) if (f[k].findFirst(n) == 0) has = true; if (!has) s += TB + n; }
        c.told = f; if (s != "") game.coopSend("i" + TB + h.key + TB + (mine ? "1" : "0") + s);
    }
    int sum(CoHaul@ c)
    {
        array<string> a; for (uint i = 0; i < c.told.length(); i++) { string k = c.told[i].substr(0, 2); if (k != "@=" && k != "o=") a.insertLast(c.told[i]); } a.sortAsc(); string s = join(a, TB); uint x = 5381; for (uint i = 0; i < s.length(); i++) x = x * 33 + s[i]; return int(x & 0x3fffffff);
    }
    /// Host: which ones there are, and where they stand
    void list()
    {
        string s = "e"; for (uint i = 0; i < hauls.length(); i++) { Haul@ h = hauls[i]; CoHaul@ c = of(h.key); if (@c == null) continue; s += TB + h.key + " " + sum(c); if (h.behind == 0 || (game.coopDriver(h.behind) < 0 && !(@me != null && rigKey == h.behind))) s += " " + num(h.yaw) + " " + spot(h.at); } game.coopSend(s);
    }
    float listAt = -9.f;
    void hearList(array<string>@ f)
    {
        if (!coopGuest || now - listAt < 2.f) return; listAt = now; CoOp@ n = net(); for (uint i = 0; i < all.length(); i++) all[i].seen = false;
        for (uint i = 1; i < f.length(); i++)
        {
            array<string>@ a = f[i].split(" "); if (a.length() < 2) continue; int key = parseInt(a[0]); Haul@ h = haulOfKey(key); CoHaul@ c = of(key); bool lack = @h == null || @c == null; if (@c != null) c.seen = true;
            if (n.stays("h" + key, lack || sum(c) != int(parseInt(a[1])))) { game.log("[RigIt|Coop] trailer " + key + (lack ? " is missing here" : " is different here") + ", asking the host"); game.coopSend("E" + TB + key); } if (lack || a.length() < 6) continue;
            vector3 p(float(parseFloat(a[3])), float(parseFloat(a[4])), float(parseFloat(a[5]))); bool still = flat(p, c.hostAt) < 0.3f; c.hostAt = p; BeamClass@ t = h.it(); vector3 q = h.at; if (@t != null) q = fromHaul(t, vector3(0, 0, 0)); if (!n.stays("hat" + key, still && flat(p, q) > 2.5f && !game.coopIsMine(key))) continue;
            game.log("[RigIt|Coop] trailer " + key + " stands at " + spot(p) + ", not at " + spot(q)); if (@t != null) dozeHaul(h); h.at = p; h.yaw = float(parseFloat(a[2]));
        }
        for (int i = int(all.length()) - 1; i >= 0; i--) { CoHaul@ c = all[i]; if (!n.stays("hno" + c.key, !c.seen)) continue; Haul@ h = haulOfKey(c.key); game.log("[RigIt|Coop] the host has no trailer " + c.key); if (@h == null) continue; if (h.paid && h.friend == mySelf()) game.coopSend(whole(h, c)); else { all.removeAt(i); game.coopShare(h.key, -1); loseHaul(h); } }
    }
    void hear(array<string>@ f, int from)
    {
        if (f[0] == "e") { hearList(f); return; } int key = parseInt(f[1]); Haul@ h = haulOfKey(key); CoHaul@ c = of(key);
        if (f[0] == "E") { if (coopGuest) return; if (@h == null || @c == null) { game.coopSendTo(from, "o" + TB + key); return; } news(h, c); game.coopSendTo(from, whole(h, c)); }
        else if (f[0] == "o") { for (int i = int(all.length()) - 1; i >= 0; i--) if (all[i].key == key) all.removeAt(i); game.coopShare(key, -1); if (@h != null) loseHaul(h); }
        else if (f[0] == "h" && f.length() > 3)
        {
            int k = haulKind(f[2]); if (k < 0) { game.log("[RigIt|Coop] no trailer like " + f[2] + " here"); return; } if (@h == null) { @h = Haul(); h.key = key; h.kind = k; hauls.insertLast(h); } if (@c == null) { @c = CoHaul(); c.key = key; all.insertLast(c); }
            for (int i = int(c.told.length()) - 1; i >= 0; i--) if (c.told[i].substr(0, 1) == ".") { string n = c.told[i].substr(0, c.told[i].findFirst("=") + 1); bool has = false; for (uint j = 3; j < f.length(); j++) if (f[j].findFirst(n) == 0) has = true; if (!has) hearFact(h, c, n); } for (uint j = 3; j < f.length(); j++) hearFact(h, c, f[j]);
        }
        else if (f[0] == "i" && f.length() > 3 && @h != null && @c != null)
        {
            bool mine = game.coopIsMine(key); string s = ""; for (uint j = 3; j < f.length(); j++) { hearFact(h, c, f[j]); if (f[j].substr(0, 1) != "@") s += TB + f[j]; } if (mine && f[2] == "0" && s != "") game.coopSend("i" + TB + key + TB + "1" + s);
        }
    }
}

class HaulCoop : HaulPart
{
    void woke(Haul@ h, BeamClass@ t) override { if (coopOn && @theHauls.of(h.key) != null) game.coopShare(h.key, h.id); }     // somebody else's: shown from the first moment, it doesn't fall first
}
