// Rig It: co-op, a wallet and a story of his own for every player. Included by rigit_list_home.as.
//
// Every game counts its own `money`; what a friend has is nobody else's business. It is kept in the host's save under his number, cp<number>_..., next to his place and his
// pockets (rigit_coop.as), with everything else that is about him and not about the world: his name in the trades, what he caught, photographed and won, his phone. That is
// made the first time he comes to this save, it is there again when he comes back, and in another save he starts over.
//
// Whoever does a job or sells something keeps what it brings, whoever buys pays. Homes and garages are open to all of you. A lease is paid by the one who signed it, and only
// he can end it. A friend who stands beside you can be handed cash.

const float NEW_PLAYER = 800.f;                          // what somebody has on him who comes to a save for the first time (Matt, Dec 28)
const array<string> OWN = {"paths", "fish", "wild", "tavern", "hoops", "bench", "junk", "phone", "metal", "horseshoe"};      // features that are about the player. Their save keys begin with their names
dictionary selfOf;                                       // host: a player's number in this session -> the one that stays the same

/// Who a lease or a vehicle belongs to is written down like this: the friend's number, nothing for the host
string mySelf() { return coopGuest ? game.coopSelf() : ""; }
/// Host: is he here right now?
bool isHere(string self) { array<string>@ k = selfOf.getKeys(); for (uint i = 0; i < k.length(); i++) { string s; if (selfOf.get(k[i], s) && s == self) return true; } return false; }

/// A friend's game, before anything is read. d is the host's save with what is known of him laid over it. known: he has been here before
void walletAdopt(LocalStorageClass@ d, bool known)
{
    string me_ = "cp" + game.coopSelf() + "_"; bool rich = d.exists(me_ + "money"); if (!rich) d.setFloat("money", NEW_PLAYER); if (d.exists(me_ + "own")) return;
    // up to 0.5.3 he had what the host had, and keeps that. Only not what would be there twice: parcels on their way, fish in the cooler, a debt
    if (known && !rich) { forgetKeys(d, "phone_"); forgetKeys(d, "junk_"); d.setString("fish_kept", "-"); return; }
    for (uint i = 0; i < OWN.length(); i++) forgetKeys(d, OWN[i] + "_"); for (uint i = 0; i < rep.length(); i++) d.setInt("rep" + i, 0); d.setFloat("dgBest", 0.f); for (uint i = 0; i < trBest.length(); i++) d.setFloat("trial" + i, 0.f);
}
void forgetKeys(LocalStorageClass@ d, string head) { array<string>@ l = d.pack(head).split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q < 0) continue; string k = head + l[i].substr(0, q); d.delete(k); } }

class Wallet : Feature
{
    LocalStorageClass@ box; float told = -1.f, tMoney = 0.f, tOwn = 0.f; string ownLast = ""; int whom = -1;
    Wallet() { id = "wallet"; }
    void begin() override { told = -1.f; ownLast = ""; tOwn = 0.f; whom = -1; selfOf.deleteAll(); }
    void leave() override { selfOf.deleteAll(); if (buyWhat != "") money += buyCost; buyWhat = buyWhich = ""; buyCost = 0.f; }
    /// A friend's game tells the host what to write down: the money at once, the rest every few seconds
    void frame(float dt) override
    {
        if (!coopOn || !coopGuest) return; tMoney -= dt; tOwn -= dt;
        if (tMoney <= 0.f && abs(money - told) > 0.004f) { tMoney = 0.25f; told = money; keep("money=" + num(money) + "\n"); }
        if (tOwn > 0.f) return; tOwn = 3.f; if (@box == null) @box = LocalStorageClass("coop_own", "game", "Savegames"); box.deleteAll(); box.setInt("own", 1); for (uint i = 0; i < rep.length(); i++) box.setInt("rep" + i, rep[i]);
        box.setFloat("dgBest", dgBest); for (uint i = 0; i < trBest.length(); i++) box.setFloat("trial" + i, trBest[i]); for (uint i = 0; i < OWN.length(); i++) { Feature@ f = featureOf(OWN[i]); if (@f != null) f.save(box); }
        if (rigFriend == mySelf()) box.setInt("own_car", rigKey); saveOwnSales(box); string s = box.pack(""); if (s != ownLast) { ownLast = s; keep(s); }
    }
    void keep(string s) { game.coopSend("g" + TB + game.coopSelf() + "|" + s); }

    // ---------------------------------------------------------------- from hand to hand
    int friendAt(int who) { int n = game.coopFriends(); for (int i = 0; i < n; i++) if (game.coopFriendId(i) == who) return i; return -1; }
    bool beside(int i) { int m = game.coopFriendMode(i); return m == 0 && pos.distance(game.coopFriendAt(i)) < 2.6f; }
    void offers(BeamClass@ t) override
    {
        if (!coopOn || @me != null || carryId >= 0 || money < 1.f) return; int n = game.coopFriends();
        for (int i = 0; i < n; i++) { if (!beside(i)) continue; float o = aimOff(game.coopFriendAt(i) + vector3(0, 1.15f, 0)); if (o < 0.42f) offer("wallet:" + game.coopFriendId(i), "Hand " + game.coopName(game.coopFriendId(i)) + " some cash", ord(o)); }
    }
    void action(string what, BeamClass@ t) override
    {
        whom = parseInt(what); if (friendAt(whom) < 0) return; openMenu("wallet", "CASH FOR " + upper(game.coopName(whom)));
        const array<int> N = {10, 50, 100, 500, 1000, 5000}; for (uint i = 0; i < N.length(); i++) if (money >= N[i]) menuLine(cash(N[i])); menuLine("All of it", cash(floor(money))); menuLine("Never mind");
    }
    void menu(int n) override
    {
        if (n < 0 || n >= int(menuItems.length())) { closeMenu(); return; } string l = menuItems[n]; closeMenu(); if (l == "Never mind") return; float sum = l == "All of it" ? floor(money) : float(parseFloat(join(l.substr(1).split(","), ""))); int i = friendAt(whom);
        if (i < 0 || !beside(i)) { bad("Too far away"); return; } if (sum < 1.f || money < sum) return;
        money -= sum; play("cash"); say("-" + cash(sum) + "  for " + game.coopName(whom), 4.f); saveSoon(); string s = "$" + TB + whom + TB + num(sum) + TB + game.coopMe(); if (coopGuest) game.coopSend(s); else { inBook(whom, sum); game.coopSendTo(whom, s); }
    }
    /// Host: what is written down for him. His own game says it again in a moment, unless that is just when his line goes dead
    void inBook(int who, float sum) { string s; if (!selfOf.get("" + who, s)) return; string k = "cp" + s + "_money"; if (db.exists(k)) db.setFloat(k, max(0.f, db.getFloat(k) + sum)); saveSoon(); }
    void hear(array<string>@ f, int from)
    {
        int to = parseInt(f[1]), giver = parseInt(f[3]); float sum = floor(parseFloat(f[2])); if (!(sum >= 1.f && sum < 1e8f)) return;
        if (to == game.coopMe()) { money += sum; play("cash"); if (giver == to) say("That didn't get there. You still have your " + cash(sum), 4.f); else good(game.coopName(giver) + " hands you " + cash(sum)); saveSoon(); return; }
        if (coopGuest) return; if (friendAt(to) < 0) { game.coopSendTo(from, "$" + TB + from + TB + f[2] + TB + from); return; } inBook(from, -sum); inBook(to, sum); game.coopSendTo(to, "$" + TB + to + TB + f[2] + TB + from);
    }
}
void walletHear(array<string>@ f, int from) { Wallet@ w = cast<Wallet>(featureOf("wallet")); if (@w != null) w.hear(f, from); }

// ---------------------------------------------------------------- a friend buys a place
// Both of you may stand in front of the same house with the money in hand. So a friend asks the host, who says who was first. Until he has, the money is put aside
string buyWhat = "", buyWhich = ""; float buyCost = 0.f;
string whoseIs(string by) { return by == mySelf() ? "Your " : ownerOf(by) + " "; }
void askToBuy(string what, string which, bool furnished, float cost)
{
    if (buyWhat != "") { bad("One at a time. They are still looking for the keys"); return; }
    buyWhat = what; buyWhich = which; buyCost = cost; money -= cost; play("cash"); game.coopSend("B" + TB + "ask" + TB + what + TB + which + TB + (furnished ? "1" : "0") + TB + mySelf());
}
void buyHear(array<string>@ f, int from)
{
    if (f[1] == "ask")
    {
        if (coopGuest || f.length() < 6) return; bool ok = false;
        if (f[2] == "home") { Place@ a = homeOf(f[3]); if (@a != null && !a.mine && !a.pub) { homeSold(a, f[4] == "1", f[5]); ok = true; say(game.coopName(from) + " bought the " + a.name(), 5.f); } }
        else for (uint i = 0; i < shops.length(); i++) if (shops[i].town == f[3] && !shops[i].mine) { shops[i].mine = true; shops[i].by = f[5]; showShop(i); shopK = -1.f; plP.resize(0); ok = true; say(game.coopName(from) + " bought the " + shopName(i), 5.f); }
        if (ok) saveSoon(); game.coopSendTo(from, "B" + TB + (ok ? "yes" : "no") + TB + f[2] + TB + f[3]); return;
    }
    if (buyWhat == "" || f[2] != buyWhat || f[3] != buyWhich) return; float back = buyCost; buyWhat = buyWhich = ""; buyCost = 0.f;
    if (f[1] == "no") { money += back; bad("Somebody was faster. You have your " + cash(back) + " back"); return; }
    if (f[2] == "home") { Place@ a = homeOf(f[3]); if (@a != null) good(boughtHome(a)); } else { for (uint i = 0; i < shops.length(); i++) if (shops[i].town == f[3]) good("The " + shopName(i) + " is yours. The lift too"); playFor("garage_door", 2.6f, garagePoint(9.f, 0, 2.f)); } saveSoon();
}

vector3 bringTo; float bringYaw = 0.f, bringT = 0.f, bringAsk = 0.f;
/// Over there nobody of the others is near it any more: now it can be his, and here it goes along, too
void bringFrame(float dt)
{
    if (bringT <= 0.f) return; bringT -= dt; BeamClass@ t = actorById(truckId); if (@t == null) return; if (flat(t.getVehiclePosition(), bringTo) < 30.f) { bringT = 0.f; return; }
    if (game.coopIsMine(rigKey)) { moveTruck(t, bringTo, bringYaw); bringT = 0.f; saveSoon(); return; } bringAsk -= dt; if (bringAsk <= 0.f) { bringAsk = 0.5f; game.coopClaim(rigKey); }
}
/// Whoever works out how it moves puts it there: that is still the host when a friend has only just come in
void bringCar(int key, vector3 p, float yaw)
{
    BeamClass@ t = carOf(key); if (@t != null && game.coopIsMine(key)) moveTruck(t, p, yaw); Ride@ q = rideOf(key); if (@q != null && @t == null) { q.at = p; q.yaw = yaw; }
}
/// Begin somewhere else than next to the host: he and his truck, on the lot of the depot there
void startIn(int k)
{
    if (k < 0 || k >= int(DEPOT_PARK.length())) return; float a = DEPOT_YAW[k] * 0.0174533f; vector3 side(sin(a), 0, cos(a)), p = DEPOT_PARK[k] + side * (4.f * (game.coopMe() % 4)); bringCar(rigKey, p, DEPOT_YAW[k]); bringTo = p; bringYaw = DEPOT_YAW[k]; bringT = 30.f; bringAsk = 1.5f; if (coopOn) game.coopSend("M" + TB + rigKey + TB + spot(p) + TB + num(DEPOT_YAW[k]));
    p += side * 2.2f; p.y = game.getSurfaceHeight(p + vector3(0, 3.f, 0)) + 0.1f; standThere(p); hasWay = false; saveSoon();
}
