// Rig It: co-op, vehicles for sale. Everybody buys and sells, with his own money. Included by rigit_list_home.as.
//
// What dealers, private sellers and the auction have is made in the host's game and told to the others, so all of you see the same. Each of these vehicles has a number, `no`.
// Whoever wants one asks the host first: it can only go to one of you. After that it is a vehicle like any other (rigit_cars.as), marked with the number of the one who paid,
// and nobody else can sell it. In a game without friends everything here is just a list.
//
// Lines, all of them begin with T:
//   lot  place day yaw row offers...    the host: this is what stands at that dealer's today
//   ads  offers...                      the host: all the private sellers
//   lots day yaw offers...              the host: what is up at the auction
//   au   lot bid who left says          the host: how it goes
//   gone no                             the host: somebody has it
//   yours no price | no no              the host's answer to buy
//   ask  place yaw row | auc yaw row    a friend stands there and sees this much room
//   buy  no | met no | bid lot sum      a friend wants it, is on his way to it, bids
//   try  no who offer | back no         he takes it for a test drive, and brings it back. With all there is to know about it: only who is at that dealer's has it

/// A dealer's lot, made up once a day
class DealDay { int day = -1; float yaw = 0.f; array<vector3> row; array<Ride@> has; } array<DealDay@> dealt;
class Trying { int no = 0, who = -1; Ride@ q = null; } array<Trying@> trying;       // what you all are trying out
int offerNo = 0; Ride@ wants = null; string wantsHow = ""; float wantsPay = 0.f, wantsT = 0.f; string adsLast = ""; float tMarket = 0.f, tAsk = 0.f; string auLast = "";
/// How far the nearest of the others is, seen from above
float coopFlat(vector3 p) { float b = 1e6f; int n = game.coopFriends(); for (int i = 0; i < n; i++) b = min(b, flat(game.coopFriendAt(i), p)); return b; }
int auMine() { return 10 + game.coopMe(); }                                         // who leads: 0-2 the people there, 10 and up one of you

// ---------------------------------------------------------------- as text
string offerText(Ride@ q) { return q.no + "~" + num(q.ask) + "~" + num(q.least) + "~" + spot(q.at) + "~" + num(q.yaw) + "~" + q.seller + "~" + q.town + "~" + q.says + "~" + rigWords(q.r); }
Ride@ offerFrom(string s, int whose)
{
    array<string>@ f = s.split("~"); if (f.length() < 9) return null; string w = f[8]; for (uint i = 9; i < f.length(); i++) w += "~" + f[i]; Ride q; Rig r; @q.r = r; if (!rigFrom(r, w)) return null;
    q.no = parseInt(f[0]); q.ask = parseFloat(f[1]); q.least = parseFloat(f[2]); q.at = unSpot(f[3]); q.yaw = parseFloat(f[4]); q.seller = f[5]; q.town = f[6]; q.says = f[7]; q.whose = whose; return q;
}
string rowText(array<vector3>@ a) { string s = ""; for (uint i = 0; i < a.length(); i++) s += (i > 0 ? "/" : "") + spot(a[i]); return s == "" ? "-" : s; }
array<vector3> rowFrom(string s) { array<vector3> o; if (s == "-") return o; array<string>@ f = s.split("/"); for (uint i = 0; i < f.length() && i < 12; i++) o.insertLast(unSpot(f[i])); return o; }
string offersText(array<Ride@>@ a) { string s = ""; for (uint i = 0; i < a.length(); i++) s += TB + offerText(a[i]); return s; }

// ---------------------------------------------------------------- what there is
DealDay@ dealtAt(int i) { while (dealt.length() < DEAL_POS.length()) dealt.insertLast(DealDay()); return dealt[i]; }
/// The host's: what that dealer has today. Not changed under the nose of somebody who stands there
DealDay@ dealDay(int i, array<vector3>@ row, float yaw, int asker)
{
    DealDay@ d = dealtAt(i); vector3 at = DEAL_POS[i]; if (d.day == dayCount) return d; if (d.day >= 0) { if (asker >= 0 && dealer == i && flat(at, pos) < 110.f) return d; int n = game.coopFriends(); for (int k = 0; k < n && coopOn; k++) if (game.coopFriendId(k) != asker && flat(at, game.coopFriendAt(k)) < 170.f) return d; }
    d.day = dayCount; d.yaw = yaw; d.row = row; d.has.resize(0); if (row.length() < 3) return d;
    for (uint k = 1; k < row.length(); k++) { Ride q; @q.r = rigFor(DEAL_KIND[i]); q.no = ++offerNo; q.whose = 1; q.at = row[k]; q.yaw = dealCarYaw(i, k - 1); stickerFor(q, DEAL_KIND[i]); q.town = DEAL_TOWN[i]; d.has.insertLast(@q); } return d;
}
Ride@ inList(array<Ride@>@ a, int no) { for (uint i = 0; i < a.length(); i++) if (a[i].no == no) return a[i]; return null; }
Ride@ offerOf(int no) { if (no <= 0) return null; Ride@ q = inList(stock, no); if (@q == null) @q = inList(ads, no); if (@q == null) @q = inList(lots, no); for (uint i = 0; i < dealt.length() && @q == null; i++) @q = inList(dealt[i].has, no); return q; }
void offList(array<Ride@>@ a, int no) { for (int i = int(a.length()) - 1; i >= 0; i--) if (a[i].no == no) a.removeAt(i); }
/// It isn't for sale any more. away: it isn't here any more either
void offerGone(int no, bool away)
{
    Ride@ q = offerOf(no); if (@q == null) return; if (away) { if (@trial is q) @trial = null; if (@talk_ is q && menuId == "trade") { closeMenu(); say("Somebody else took it", 4.f); } if (q.id >= 0) doze(q); if (q.man >= 0) { game.removePerson(q.man); q.man = -1; } }
    offList(stock, no); offList(ads, no); offList(lots, no); for (uint i = 0; i < dealt.length(); i++) offList(dealt[i].has, no);
}
Ride@ talk_ = null;          // the one you look at
/// Somebody else drives it round the block
bool tried(int no) { for (uint i = 0; i < trying.length(); i++) if (trying[i].no == no && trying[i].who != game.coopMe()) return true; return false; }

// ---------------------------------------------------------------- buying
/// how: "" for money, "spare" for that and the one parked here, "came" for that and the one you came in. pay: what is left to pay, below 0 you get something back
void deal(Ride@ q, string how, float pay)
{
    if (pay > money) { spend(pay, how == "" ? "it" : "the difference"); return; } if (tried(q.no)) { bad("A friend is trying that one out"); return; }
    if (coopGuest) { if (@wants != null) return; @wants = q; wantsHow = how; wantsPay = pay; wantsT = 5.f; game.coopSend("T" + TB + "buy" + TB + q.no); return; }
    if (@offerOf(q.no) == null) { bad("Somebody else took it"); return; } if (coopOn) game.coopSend("T" + TB + "gone" + TB + q.no); closeDeal(q, how, pay);
}
void closeDeal(Ride@ q, string how, float pay)
{
    if (pay > 0.f && !spend(pay, how == "" ? "it" : "the difference")) return; if (pay < 0.f) money -= pay; play("cash"); offerGone(q.no, false);
    if (how == "came") { own(q); int i = parkMine(q); if (i >= 0) soldRide(i, 0.f); good("It's yours. It's out front, the keys are in it"); return; }
    if (how == "spare") { Ride@ m = spareHere(); if (@m != null) for (uint i = 0; i < fleet.length(); i++) if (fleet[i] is m) { soldRide(i, 0.f); break; } }
    bool shop_ = q.whose == 1; own(q); good(shop_ ? "It's yours, they pulled it out front. Get in and it's the one you drive; your other one waits where it stands" : "It's yours. Get in and it's the truck you drive; your other one waits where it stands");
}

// ---------------------------------------------------------------- between the games
void marketLeave() { dealt.resize(0); trying.resize(0); offerNo = 0; @wants = null; @talk_ = null; adsLast = auLast = ""; tMarket = tAsk = 0.f; }
/// Somebody came in: he has seen nothing yet
void marketHello() { adsLast = auLast = ""; for (uint i = 0; i < trying.length(); i++) game.coopSend(tryText(trying[i])); if (@trial != null && !triedBy(trial.no, game.coopMe())) tellTrial(trial, true); }
void marketGone(int who) { for (int i = int(trying.length()) - 1; i >= 0; i--) if (trying[i].who == who) { broughtBack(trying[i].no); } }
/// Everybody sees the one that is tried out drive
int tryKey(int who) { return 900 + who % 60; }
void broughtBack(int no)
{
    for (int i = int(trying.length()) - 1; i >= 0; i--) if (trying[i].no == no) { game.coopShare(tryKey(trying[i].who), -1); bool his = trying[i].who != game.coopMe(); Ride@ q = trying[i].q; trying.removeAt(i); if (his && @q != null && q.id >= 0) doze(q); }        // fresh from where the dealer wants it
}
void tellTrial(Ride@ q, bool on_)
{
    if (!coopOn || @q == null) return; if (on_) { Trying t; t.no = q.no; t.who = game.coopMe(); @t.q = q; trying.insertLast(@t); game.coopShare(tryKey(t.who), q.id); game.coopClaim(tryKey(t.who)); game.coopSend(tryText(t)); } else { broughtBack(q.no); game.coopSend("T" + TB + "back" + TB + q.no); }
}
string tryText(Trying@ t) { return "T" + TB + "try" + TB + t.no + TB + t.who + (@t.q == null ? "" : TB + offerText(t.q)); }
bool triedBy(int no, int who) { for (uint i = 0; i < trying.length(); i++) if (trying[i].no == no && trying[i].who == who) return true; return false; }
/// The one that somebody else drives round the block: it's there for you, too, when he comes by
void triedFrame()
{
    for (uint i = 0; i < trying.length(); i++)
    {
        Trying@ t = trying[i]; Ride@ q = t.q; if (@q == null) { game.coopShare(tryKey(t.who), -1); continue; } if (q.id >= 0 && @actorById(q.id) == null) { drop(q.r); q.id = -1; } vector3 p;
        if (t.who != game.coopMe()) { bool driven = driverAt(tryKey(t.who), p); if (!driven && q.id >= 0) p = actorById(q.id).getVehiclePosition(); if (q.id < 0) { if (driven && flat(p, pos) < SEEN_FROM && now >= q.again) { vector3 home = q.at; q.at = p - yawV(q.yaw, 1.3f, 0.f); q.at.y = floorFor(p); wake(q); q.at = home; } } else if (flat(p, pos) > SEEN_FROM + 70.f) doze(q); }
        game.coopShare(tryKey(t.who), q.id);
    }
}
void marketFrame(float dt)
{
    if (!coopOn) return; triedFrame();
    if (@wants != null) { wantsT -= dt; if (wantsT <= 0.f) { @wants = null; bad("No answer. Try again"); } }
    if (coopGuest) return; tMarket -= dt; if (tMarket > 0.f) return; tMarket = 0.5f; string s = offersText(ads); if (s != adsLast) { adsLast = s; game.coopSend("T" + TB + "ads" + s); }
    if (auAt >= 0) { s = auText(); if (s != auLast) { auLast = s; game.coopSend("T" + TB + "au" + TB + s); } }
}
string auText() { return auAt + TB + num(auBid) + TB + auLead + TB + num(max(0.f, floor(auT))) + TB + (auSays == "" ? "-" : auSays); }
string lotsText() { return "T" + TB + "lots" + TB + auDay + TB + num(auYaw) + offersText(lots); }
void setLots(array<Ride@>@ fresh, array<Ride@>@ old)
{
    for (int i = int(old.length()) - 1; i >= 0; i--) if (@inList(fresh, old[i].no) == null) { Ride@ q = old[i]; if (@wants is q || @trial is q) continue; if (q.id >= 0) doze(q); if (q.man >= 0) { game.removePerson(q.man); q.man = -1; } old.removeAt(i); }
    for (uint i = 0; i < fresh.length(); i++) if (@inList(old, fresh[i].no) == null) old.insertLast(fresh[i]);
}
array<Ride@> offersIn(array<string>@ f, uint from, int whose) { array<Ride@> o; for (uint i = from; i < f.length(); i++) { Ride@ q = offerFrom(f[i], whose); if (@q != null) o.insertLast(q); } return o; }
void marketHear(array<string>@ f, string line, int from)
{
    if (f.length() < 2) return; string k = f[1]; int n = f.length() > 2 ? parseInt(f[2]) : 0;
    if (k == "try" && f.length() > 3) { if (!coopGuest) game.coopPassOn(from, line); Trying t; t.no = n; t.who = parseInt(f[3]); if (triedBy(n, t.who) || t.who == game.coopMe()) return; @t.q = offerOf(n); if (@t.q == null && f.length() > 4) @t.q = offerFrom(f[4], 1); trying.insertLast(@t); return; }
    if (k == "back") { if (!coopGuest) game.coopPassOn(from, line); broughtBack(n); return; }
    if (coopGuest)
    {
        if (k == "lot" && f.length() >= 6) { if (n != dealer || @trial != null) return; DealDay d; d.day = parseInt(f[3]); d.yaw = parseFloat(f[4]); d.row = rowFrom(f[5]); d.has = offersIn(f, 6, 1); clearLot(); stockDay = d.day; openLot(d); }
        else if (k == "ads") setLots(offersIn(f, 2, 2), ads);
        else if (k == "lots" && f.length() >= 4) { auDay = n; auYaw = parseFloat(f[3]); bool was = lots.length() > 0; setLots(offersIn(f, 4, 3), lots); if (!was && lots.length() > 0) good("The auction is on. " + lots.length() + " vehicles today"); }
        else if (k == "au" && f.length() >= 7) { auAt = n; auBid = parseFloat(f[3]); auLead = parseInt(f[4]); auT = parseFloat(f[5]); auSays = f[6] == "-" ? "" : auLead == auMine() ? "You: " + cash(auBid) : f[6]; }
        else if (k == "gone") offerGone(n, true);
        else if (k == "no") { if (@wants != null && wants.no == n) @wants = null; bad("Somebody else took it"); }
        else if (k == "yours") { Ride@ q = wants; @wants = null; if (@q == null || q.no != n) { @q = offerOf(n); if (@q == null) return; closeDeal(q, "", f.length() > 3 ? float(parseFloat(f[3])) : q.ask); return; } closeDeal(q, wantsHow, wantsPay); }
        return;
    }
    if (k == "ask" && f.length() >= 5 && n >= 0 && n < int(DEAL_POS.length())) { DealDay@ d = dealDay(n, rowFrom(f[4]), parseFloat(f[3]), from); game.coopSendTo(from, "T" + TB + "lot" + TB + n + TB + d.day + TB + num(d.yaw) + TB + rowText(d.row) + offersText(d.has)); }
    else if (k == "auc" && f.length() >= 4) { if (auOpen()) startAuction(rowFrom(f[3]), parseFloat(f[2])); if (lots.length() > 0) { game.coopSendTo(from, lotsText()); auLast = ""; } }
    else if (k == "met") { Ride@ q = offerOf(n); if (@q != null) q.met = true; }
    else if (k == "bid" && f.length() >= 4) bidFrom(from, n, parseFloat(f[3]));
    else if (k == "buy") { Ride@ q = offerOf(n); bool his = @q != null && (@trial is q || tryBy(n, from)); if (@q == null || his) { game.coopSendTo(from, "T" + TB + "no" + TB + n); return; } giveTo(from, n, -1.f); }
}
/// Host: is somebody other than him trying it?
bool tryBy(int no, int but) { for (uint i = 0; i < trying.length(); i++) if (trying[i].no == no && trying[i].who != but) return true; return false; }
/// Host: that one goes to him, and the others see it go
void giveTo(int who, int no, float price) { game.coopSendTo(who, "T" + TB + "yours" + TB + no + (price < 0.f ? "" : TB + num(price))); int n = game.coopFriends(); for (int i = 0; i < n; i++) if (game.coopFriendId(i) != who) game.coopSendTo(game.coopFriendId(i), "T" + TB + "gone" + TB + no); offerGone(no, true); }

// ---------------------------------------------------------------- what a friend has put on the Market himself, by the numbers of the vehicles
void saveOwnSales(LocalStorageClass@ d) { string s = ""; for (uint i = 0; i < sales.length(); i++) if (sales[i].ride >= 0 && sales[i].ride < int(fleet.length())) s += fleet[sales[i].ride].key + " " + num(sales[i].ask) + ";"; d.setString("own_sales", s == "" ? "-" : s); }
void loadOwnSales(LocalStorageClass@ d)
{
    if (!d.exists("own_sales")) return; array<string>@ l = d.getString("own_sales").split(";"); for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(" "); if (f.length() < 2) continue; int key = parseInt(f[0]); for (uint k = 0; k < fleet.length(); k++) if (fleet[k].key == key && fleet[k].friend == mySelf()) { Sale s; s.ride = k; s.ask = parseFloat(f[1]); s.left = roll(60.f, 200.f); sales.insertLast(@s); break; } }
}
