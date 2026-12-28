// Rig It: junk yards. Six fenced lots at the edge of six towns: shells of old cars in front, and behind them a row of wrecks that is only put there once
// you are through the gate. Pull what you need with the wrench, pay at the gate. Whoever leaves without paying
// finds the bill on the phone, and pays double before the gate opens again. Included by rigit_list_play.as.
//
// In co-op the host's game makes up each row, once a day, and all of you pull from the same wrecks. Everybody pays for what he took off himself.
//   Y ask yard | Y row yard wrecks...      a friend is at the gate | the host: this is what stands there
//   Y part yard wreck slot...              somebody took these off one, or put them back

const array<int> YARD_AT = {17, 14, 23, 6, 2, 3};      // the depots of those towns: no hoop there
#include "rigit_yards.as"
class Owed { string kind; int cost = 0, item = -1; }
class YardDay { int day = -1; array<Ride@> has; } array<YardDay@> yardDays;      // what stands in each yard today, the host's

JunkYard@ theYard = null;
/// Which wreck does he stand at with the wrench? The one he owns otherwise, see workTruck()
BeamClass@ yardTruck() { if (@theYard == null || theYard.at < 0 || theYard.row_.length() == 0 || flat(theYard.spot, pos) > 60.f) return null; BeamClass@ t = truckHere(); if (@t == null || flat(t.getVehiclePosition(), pos) > 6.f) return null; for (uint i = 0; i < theYard.row_.length(); i++) if (theYard.row_[i].r.id == t.getInstanceId()) return t; return null; }
bool yardRig(Rig@ r) { if (@theYard == null) return false; for (uint i = 0; i < theYard.row_.length(); i++) if (theYard.row_[i].r is r) return true; return false; }
void yardOff(Rig@ r, ItemClass@ a) { if (yardRig(r)) theYard.took(a); }
void yardBack(Rig@ r, ItemClass@ a) { if (yardRig(r)) theYard.gave(a.getId()); }
void yardHear(array<string>@ f, string line, int from) { if (@theYard != null) theYard.hear(f, line, from); }
/// For the phone: every yard with the way there
bool yardRows(Phone@ p) { p.head("Junk yards"); for (uint i = 0; i < YARD_POS.length(); i++) { vector3 q = YARD_POS[i]; if (p.row(YARD_NAME[i], YARD_TOWN[i] + ", " + formatFloat(flat(q, pos) / 1609.f, "", 0, 1) + " miles")) { way = vector2(q.x, q.z); hasWay = true; closeScreen(); good("Waypoint set to " + YARD_NAME[i]); return true; } } return false; }

class JunkYard : Feature
{
    int at = -1, day = -1, man = -1, debt = 0, debtAt = -1; array<Ride@> row_; float yaw = 0.f; vector3 spot, manAt; array<Owed@> owed; bool told = false, passed = false; array<string> seen; float tAsk_ = 0.f, tTell = 0.f;
    JunkYard() { id = "junk"; @theYard = this; }
    void leave() override { yardDays.resize(0); seen.resize(0); tAsk_ = 0.f; row_.resize(0); owed.resize(0); at = day = man = debtAt = -1; debt = 0; told = passed = false; }
    int bill() { int s = 0; for (uint i = 0; i < owed.length(); i++) s += owed[i].cost; return s; }
    int priceOf(Item@ it) { float v = kindCost(it.kind); if (@it.eng != null) v = engineCost(it.eng); return max(2, int(v * (0.07f + 0.24f * it.cond) + 0.5f)); }
    void took(ItemClass@ a) { Owed o; o.kind = a.getKind(); o.item = a.getId(); o.cost = priceOf(info(a)); owed.insertLast(@o); say(upper1(itemTitle(o.kind)) + ", " + pct(info(a).cond) + ". That's " + cash(o.cost) + ", " + cash(bill()) + " in all at the gate", 4.f); }
    void gave(int item) { for (int i = int(owed.length()) - 1; i >= 0; i--) if (owed[i].item == item) owed.removeAt(i); }

    /// Nobody brings these back for being good
    Rig@ wreck()
    {
        Rig@ r = someRig(false); for (uint i = 0; i < NS; i++) { if (r.kind[i] == "") continue; r.cond[i] = clamp(roll(-0.05f, 0.95f), 0.06f, 0.92f); r.dirt[i] = roll(0.45f, 1.f); r.deco[i] = ""; if (i != uint(S_CAB) && i != uint(S_ENGINE) && roll(0.f, 1.f) < 0.24f) r.kind[i] = ""; } if (r.has(S_ENGINE) && roll(0.f, 1.f) < 0.45f) { Rig e; moveOver(r, e, S_ENGINE); }
        r.oil = r.water = r.fluid = 0.f; for (int c = 0; c < 4; c++) r.psi[c] = roll(0.f, 9.f); return r;
    }
    void shut() { for (uint i = 0; i < row_.length(); i++) { row_[i].id = row_[i].r.id; if (row_[i].id >= 0) doze(row_[i]); } row_.resize(0); seen.resize(0); if (man >= 0) { game.removePerson(man); man = -1; } at = -1; passed = false; }
    /// Where in the lot is this? x: how far in from the gate, z: to the right of the middle
    vector3 inLot(vector3 p) { vector3 d = p - YARD_POS[at], a = yawV(yaw, 1.f, 0.f), b = yawV(yaw, 0.f, 1.f); return vector3(d.x * a.x + d.z * a.z, d.y, d.x * b.x + d.z * b.z); }
    vector3 lot(float x, float z) { vector3 p = YARD_POS[at] + yawV(yaw, x, z); p.y = game.getGroundHeight(p); return p; }
    bool within(vector3 l, float m = 0.f) { return l.x > -m && l.x < YARD_DEEP + m && abs(l.z) < YARD_HALF + m; }
    void open(int n)
    {
        at = n; day = dayCount; told = passed = false; yaw = YARD_YAW[n]; spot = YARD_POS[n]; game.log("[RigIt] yard in " + YARD_TOWN[n]);
        manAt = lot(4.f, 5.6f); array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0; k[LK_SKIN] = 2; k[LK_HAIR] = 1; k[LK_HAIRC] = 4; k[LK_TOP] = 9; k[LK_TOPC] = 16; k[LK_BEARD] = 2; k[LK_LEGSC] = 5; man = game.addPerson(lookText(k), manAt, yaw + 90.f);
        tAsk_ = 0.f; if (!coopGuest) setRow(dayOf(n, -1).has);
    }
    void setRow(array<Ride@>@ a) { row_.resize(0); seen.resize(0); for (uint i = 0; i < a.length(); i++) { row_.insertLast(a[i]); seen.insertLast(join(a[i].r.kind, ";")); } }
    /// New wrecks every day, but not under the nose of somebody who stands there
    YardDay@ dayOf(int n, int asker)
    {
        while (yardDays.length() < YARD_POS.length()) yardDays.insertLast(YardDay()); YardDay@ d = yardDays[n]; if (d.day == dayCount) return d;
        if (d.day >= 0) { if (asker >= 0 && at == n) return d; int k = coopOn ? game.coopFriends() : 0; for (int i = 0; i < k; i++) if (game.coopFriendId(i) != asker && flat(YARD_POS[n], game.coopFriendAt(i)) < 190.f) return d; }
        d.day = dayCount; d.has.resize(0); for (int i = 0; i < 5; i++) { Ride q; @q.r = wreck(); q.whose = 4; q.at = YARD_POS[n] + yawV(YARD_YAW[n], 24.8f + 4.1f * i, 5.6f); q.yaw = YARD_YAW[n] - 90.f + roll(-6.f, 6.f); q.fuel = 0.f; d.has.insertLast(@q); } return d;
    }
    string rowLine(int n, YardDay@ d) { string s = "Y" + TB + "row" + TB + n; for (uint i = 0; i < d.has.length(); i++) s += TB + ::spot(d.has[i].at) + "~" + num(d.has[i].yaw) + "~" + rigWords(d.has[i].r); return s; }
    /// What came off here, or went back on, does so for everybody
    void tellRow(float dt)
    {
        if (!coopOn) return; if (coopGuest && row_.length() == 0) { tAsk_ -= dt; if (tAsk_ <= 0.f) { tAsk_ = 6.f; game.coopSend("Y" + TB + "ask" + TB + at); } return; } tTell -= dt; if (tTell > 0.f) return; tTell = 0.2f;
        for (uint i = 0; i < row_.length() && i < seen.length(); i++)
        {
            Rig@ r = row_[i].r; string now_ = join(r.kind, ";"); if (now_ == seen[i]) continue; array<string>@ old = seen[i].split(";"); seen[i] = now_; string s = "";
            for (uint k = 0; k < NS; k++) if (k >= old.length() || r.kind[k] != old[k]) s += TB + k + "!" + r.kind[k] + "!" + look(r.c1[k], r.c2[k], r.dirt[k], r.cond[k]) + "!" + r.deco[k]; if (s != "") game.coopSend("Y" + TB + "part" + TB + at + TB + i + s);
        }
    }
    void hear(array<string>@ f, string line, int from)
    {
        if (f.length() < 3) return; int n = parseInt(f[2]); if (n < 0 || n >= int(YARD_POS.length())) return;
        if (f[1] == "ask" && !coopGuest) game.coopSendTo(from, rowLine(n, dayOf(n, from)));
        else if (f[1] == "row" && coopGuest && n == at && row_.length() == 0)
        {
            array<Ride@> a; for (uint i = 3; i < f.length(); i++) { array<string>@ g = f[i].split("~"); if (g.length() < 3) continue; Ride q; Rig r; @q.r = r; if (!rigFrom(r, g[2])) continue; q.whose = 4; q.at = unSpot(g[0]); q.yaw = parseFloat(g[1]); q.fuel = 0.f; a.insertLast(@q); } setRow(a);
        }
        else if (f[1] == "part" && f.length() > 4)
        {
            if (!coopGuest) game.coopPassOn(from, line); int w = parseInt(f[3]); array<Ride@>@ a = row_; if (n != at) { if (coopGuest || uint(n) >= yardDays.length()) return; @a = yardDays[n].has; } if (w < 0 || w >= int(a.length())) return; if (n == at) tTell = 0.f; if (n == at) tellRow(0.f); Ride@ q = a[w]; Rig@ r = q.r;
            for (uint i = 4; i < f.length(); i++) { array<string>@ g = f[i].split("!"); int k = parseInt(g[0]); if (g.length() < 4 || k < 0 || k >= int(NS)) continue; array<string>@ c = g[2].split("|"); if (c.length() < 4) continue; r.kind[k] = g[1]; r.c1[k] = unColor(c[0]); r.c2[k] = unColor(c[1]); r.dirt[k] = parseFloat(c[2]); r.cond[k] = parseFloat(c[3]); r.deco[k] = g[3]; }
            if (r.id >= 0) { refit(r); q.id = r.id; forgetSpots(); @me = game.getCurrentTruck(); } if (n == at && w < int(seen.length())) seen[w] = join(r.kind, ";");
        }
    }
    void frame(float dt) override
    {
        int n = -1; for (uint i = 0; i < YARD_POS.length(); i++) if (flat(YARD_POS[i], pos) < 190.f) n = i; if (n >= 0 && at < 0 && tutStep < 0) open(n);
        for (int i = int(owed.length()) - 1; i >= 0; i--) if (@itemById(owed[i].item) == null) owed[i].item = -1;      // fitted, sold or in a pack: still not paid
        if (at < 0) return; float d = flat(spot, pos); for (uint i = 0; i < row_.length(); i++) if (row_[i].r.id >= 0) row_[i].id = row_[i].r.id; vector3 l = inLot(pos); bool in_ = within(l);
        if (!passed && in_ && l.x > 1.f) passed = true;      // past the gate, and the shells in front still hide the back: now they are put there
        tellRow(dt); if (passed) around(row_, 95.f, 130.f); if (d > 135.f) passed = false;
        if (owed.length() > 0 && !within(l, 5.f) && !told) { told = true; bad("You haven't paid for " + (owed.length() == 1 ? "that part" : "those " + owed.length() + " parts")); }
        if (owed.length() > 0 && d > 150.f) { debt += bill() * 2; debtAt = at; owed.resize(0); phoneText(YARD_NAME[at], "I got your plate on camera. That's " + cash(debt) + " now, twice the price. Until then my gate is closed to you.", "way " + int(spot.x) + " " + int(spot.z)); wanted("Stealing parts from a junk yard"); saveSoon(); } if (in_) told = false;
        if (n < 0 && d > 240.f) shut(); else if (n >= 0 && n != at) shut(); else if (day != dayCount && d > 120.f && owed.length() == 0) shut();
    }
    void offers(BeamClass@ t) override { if (@me != null || man < 0) return; if (flat(manAt, pos) < 2.8f && on(manAt + vector3(0, 1.2f, 0), 0.6f)) offer("junk:talk", owed.length() > 0 ? "Pay " + cash(bill()) + " for " + (owed.length() == 1 ? "the part" : owed.length() + " parts") : "Talk to the yard man", 0.4f); }
    void action(string what, BeamClass@ t) override
    {
        if (debt > 0) { openMenu("junk", upper(YARD_NAME[at])); menuNote = "\"You again. You owe me " + cash(debt) + ".\""; menuLine("Pay it", cash(debt)); menuLine("Not today"); return; }
        if (owed.length() > 0) { int b = bill(); if (!spend(b, "the parts")) return; int n = owed.length(); owed.resize(0); play("cash"); good(n == 1 ? "Paid. It's yours" : "Paid. All " + n + " are yours"); saveSoon(); return; }
        openMenu("junk", upper(YARD_NAME[at])); ItemClass@ c = carried(); menuNote = "\"Bring your own wrench. Walk the row, take off what you like, pay me on the way out. Whatever you break is yours too.\"\n\nNew wrecks come in every day."; menuLine("Got it");
    }
    void menu(int n) override { string l = n < 0 ? "" : menuItems[n]; closeMenu(); if (l == "Pay it" && spend(debt, "the old bill")) { debt = 0; debtAt = -1; play("cash"); good("\"Alright. Clean slate.\""); saveSoon(); } }
    void draw(float dt) override
    {
        if (at < 0 || @me != null || owed.length() == 0 || screen != SCR_NONE) return; thePhone.layer("rigit_yard"); vector2 s(330 * U, 34 * U * (min(owed.length(), 6) + 1) + 20 * U), a(DS.x - s.x - 28 * U, DS.y * 0.30f); fillBox(a, s, rgb(0x15191b, 0.88f), 10); float y = a.y + 10 * U; for (uint i = 0; i < owed.length() && i < 6; i++) { txt(F_TEXT, 20, vector2(a.x + 16 * U, y), color(0.9f, 0.9f, 0.88f, 1), i == 5 && owed.length() > 6 ? "and " + (owed.length() - 5) + " more" : upper1(itemTitle(owed[i].kind))); if (i < 5 || owed.length() <= 6) txtRight(F_BOLD, 20, vector2(a.x + s.x - 16 * U, y), color(1, 1, 1, 1), cash(owed[i].cost)); y += 34 * U; }
        txt(F_BOLD, 21, vector2(a.x + 16 * U, y), rgb(0xf0b93c), "To pay at the gate"); txtRight(F_BOLD, 21, vector2(a.x + s.x - 16 * U, y), rgb(0xf0b93c), cash(bill())); thePhone.endLayer();
    }
    void save(LocalStorageClass@ d) override { d.setInt("junk_debt", debt + bill()); }      // leaving the game is no way out either
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("junk_debt")) debt = d.getInt("junk_debt"); }
}
