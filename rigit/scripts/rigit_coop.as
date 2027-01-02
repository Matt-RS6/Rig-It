// Rig It: co-op for up to four. The host's game is the world: a friend gets the save, loads it, and from then on everyone tells the others what changed. The host passes on what one friend says to the other. Included by rigit_list_home.as.
//
// The engine (source/main/network/Coop.h) carries the lines, draws the friend and moves the shared truck. Here is what the lines say, fields apart by tabs:
//   hi                      the friend is in the world
//   q  key sum place ...   the host, every few seconds: all the vehicles there are, a number for the parts of each, and where it stands if nobody drives it. Q  key: a friend has it differently,
//                          he asks for all of it, and the host's answer is a Q with everything about it. So whatever went wrong before, it comes right by itself
//   $  whom dollars giver    cash from hand to hand, by way of the host. Everybody has a wallet of his own, see rigit_wallet.as
//   k  key                 which vehicle he uses now. V  key ...  another one is ours, and whose. v  key  it is sold
//   T  ...                  vehicles for sale, see rigit_market.as. Y  ...  the wrecks in the junk yards, see rigit_junk.as. A  ...  animals, see rigit_wild.as. H  ...  the ball, see rigit_hoops.as
//   r  key n  text          the parts of a vehicle     | n: how often the host has spoken about it. The host is the referee: a change made
//   w  n  text              homes, closets, furniture  | without knowing his last word doesn't count, and his own goes out again. Of r, only the slots that were changed go in
//   b  key  text            wear, fluids, fuel, air, where it stands: from whoever works out how it moves
//   n / x / p / d  id ...   an item is new, has changed, moved, is gone
//   c  hour day   C ...     the host's clock; C: somebody slept
//   j                       the host's job, for whoever has none. Everybody can do one of his own
//   S  list                 the host's radio stations, a line for each
//   s  keys station portable  the radios: in which vehicles they are on, and the station, which is the same for everybody
//   l  look                 what he wears. m  mesh  what he has in his hand
//   g  who ticket no all/some lines   what is a friend's alone: place, pockets, clothes, money, job, progress. Only what has changed, a line for each: path=value, a path alone: that is gone.
//                           It goes into his record in the host's save, see rigit_players.as. no goes up by one each time, ticket is from the record he was handed when he came
//   y  all no / no          the host about that: say the whole of it once more, you were at no; or: it isn't taken, you didn't begin with that record
//   t  id                   somebody else has that in his hands already
//   f  key  no value ...    he filled, drained, pumped up or washed something on one that another of you works out: 0-7 are added, the rest is how it is now
//   P  key  text            jacks and stands under a vehicle. u  dir  he lies on the creeper
//   D  what which open     a door: r in a building, h in a hallway, f of a home, g of a garage, p what stands open on a vehicle, after its key
//   B  ask what which furnished who / yes / no   a friend buys a home (home, its id) or a shop (shop, its town). The host says who was first: nothing is sold twice
//   Z  ...               the night that you all sleep through together, see rigit_night.as
//   M  key at yaw       his vehicle goes there with him: he begins in another town
//   G  x z  w|m  name    where he is going, for whoever rides with him, see rigit_rider.as. -: nowhere
//   h  key kind what=value ...   a trailer, everything about it: a new one, or the host's answer. i  key last what=value ...  what is different on one, last: from whoever moves it.
//                           o  key  it is gone. e  key sum yaw place ...  the host's list of them, as q. E  key  a friend has it differently. See rigit_trailer_coop.as
//   N  r w                  how often the host has spoken about r and w, for whoever just came in

dictionary saveNo;                      // instance id -> its number in the save, filled by save() and load()
bool coopGuest = false, coopOn = false, coopFresh = false; // coopGuest: this is a friend's game
array<string> coopStations;              // the host's radio stations
string coopTitle = "", coopText = "", coopMark = ""; vector3 coopMarkAt;
const string TB = "\t";
/// He opened or shut one
void coopDoor(string what, string which, bool open) { if (coopOn) game.coopSend("D" + TB + what + TB + which + TB + (open ? "1" : "0")); }

/// From 0.4.8, when there was only one friend: his things go to the first who comes
void coopOldFriend(LocalStorageClass@ d, string self)
{
    if (!d.exists("coop_packs")) return; string old = d.pack("coop_"); if (!d.exists("cp" + self + "_packs")) d.unpack(old, "cp" + self + "_"); array<string>@ l = old.split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0) d.delete("coop_" + l[i].substr(0, q)); }
}
float coopNearest(vector3 p) { float b = 1e6f; int n = game.coopFriends(); for (int i = 0; i < n; i++) b = min(b, game.coopFriendAt(i).distance(p)); return b; }

class CoItem { string uid, txt;       // car: the vehicle it lies in; then p and q count from that
    int id = -1, by = -1, car = 0; vector3 p; quaternion q; bool ours = true, going = false, pinned = false, held = false, seen = false; }

string cut3(float v) { return formatFloat(v, "", 0, 3); }
string turnText(quaternion q) { return cut3(q.w) + " " + cut3(q.x) + " " + cut3(q.y) + " " + cut3(q.z); }
quaternion unTurn(string s) { array<string>@ a = s.split(" "); if (a.length() < 4) return quaternion(1, 0, 0, 0); quaternion q(float(parseFloat(a[0])), float(parseFloat(a[1])), float(parseFloat(a[2])), float(parseFloat(a[3]))); q.normalise(); return q; }
float turnGap(quaternion a, quaternion b) { return 1.f - abs(a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z); }

/// The guest's own lie in the host's save in a record of his own. Called before anything is read
void coopAdopt(LocalStorageClass@ d) { coopGuest = game.coopState() == 2; if (!coopGuest) return; thePlayers.adopt(d); coopFresh = thePlayers.fresh; }

class Board { int id = -1; bool on = false; vector3 dir; Ogre::SceneNode@ node; }
/// A door that shuts by itself behind a friend
class Swing { int key = 0, p = 0; float left = 0.9f; }

class CoOp : Feature
{
    LocalStorageClass@ box; array<CoItem@> its; dictionary byUid, byId; bool started = false, friendIn = false; int made = 0; float tItems = 0.f, tFast = 0.f, tSlow = 0.f, tText = 0.f, tClaim = 0.f, out_ = -1.f, hourWas = -1.f;
    string worldLast = "", selfLast = "", lookLast = "", handLast = "", radioLast = "", listLast = "", jobLast = "", worldWaits = ""; int worldNo_ = 0, keyLast = 0; array<CoCar@> cars; bool worldThere = false;
    CoOp() { id = "coop"; }
    int keptFor() override { return 2; }
    void begin() override
    {
        wrongFor.deleteAll(); listAt = -9.f; if (coopGuest && (tutStep >= 0 || thePlayers.lost)) { forget(); coopFresh = false; noWorld(); return; }
        forget(); bringT = 0.f; if (!coopGuest) return; started = friendIn = true; takeOwn(); carsFrame(false); numberThings(); worldLast = worldText(); game.coopSend("hi"); say("You are in " + game.coopName(0) + "'s game. The marked truck is yours, and you have " + cash(money) + " of your own", 9.f);
        if (coopFresh) { coopFresh = false; towns.resize(0); openMenu("coop", "WHERE DO YOU WANT TO START?"); menuNote = "Your truck comes along. You can always drive over to the others later."; menuLine("Next to " + game.coopName(0)); for (uint i = 0; i < START_TOWN.length(); i++) { int k = DEPOT_TOWN.find(START_TOWN[i]); if (k >= 0) { towns.insertLast(k); menuLine(START_TOWN[i]); } } }
    }
    /// The host's save could not be read, so this is an empty new game: out of here before anybody hears of it
    void noWorld() { game.log("[RigIt] the host's save could not be read"); coopOn = false; game.coopStop(""); objTitle = objText = ""; closeMenu(); bad("Your friend's game didn't arrive. Nothing is lost: join again"); out_ = 5.f; }
    array<int> towns;
    /// The first time in somebody's game: next to him, or in a town of your own
    void menu(int n) override { closeMenu(); if (n < 1 || n > int(towns.length())) return; int k = towns[n - 1]; goDark(DEPOT_TOWN[k], "town " + k, 0.f); }
    void leave() override { under.resize(0); forget(); coopGuest = coopOn = false; }
    void forget() { theHauls.forget(); theBikeNet.forget(); its.resize(0); byUid.deleteAll(); byId.deleteAll(); started = friendIn = false; made = 0; cars.resize(0); friendCar.deleteAll(); noCreeper(-1); underLast = "-"; swings.resize(0); keyLast = 0; doorWaits.resize(0); modeWas.resize(0); carWas.resize(0); coopStations.resize(0); radioLast = listLast = ""; worldLast = selfLast = lookLast = jobLast = worldWaits = ""; worldNo_ = 0; worldThere = false; coopTitle = coopText = coopMark = ""; out_ = -1.f; hourWas = -1.f; }

    void frame(float dt) override
    {
        if (out_ >= 0.f) { out_ -= dt; if (out_ < 0.f) { out_ = 1e6f; game.pushMessage(MSG_SIM_UNLOAD_TERRN_REQUESTED, {}); game.pushMessage(MSG_GUI_OPEN_MENU_REQUESTED, {}); } return; }
        int st = game.coopState(); coopOn = st >= 2 && started;
        if (coopOn && friendIn) clockJump();      // before anything they say about the time
        if (waits.length() > 0) { array<string> w = waits; waits.resize(0); for (uint i = 0; i < w.length(); i++) { int q = w[i].findFirst(TB); hear(w[i].substr(q + 1), parseInt(w[i].substr(0, q))); } }
        for (int i = 0; i < 400; i++) { string s = game.coopNext(); if (s == "") break; int q = s.findFirst(TB); hear(s.substr(q + 1), parseInt(s.substr(0, q))); if (out_ >= 0.f) return; }
        if (st == 3 && game.coopWantsSave() != "") hand();      // after the last words of whoever left before: it may be him again
        if (!coopOn) return;
        carsFrame(true); if (liftId >= 0) game.coopShare(2, liftId);
        claims(dt); holdThings(); bringFrame(dt);
        if (!friendIn) { tItems -= dt; if (tItems <= 0.f) { tItems = 0.25f; scan(false); } return; }
        tItems -= dt; tText -= dt; if (tItems <= 0.f) { tItems = 0.1f; bool deep = tText <= 0.f; if (deep) tText = 0.7f; scan(deep); tellProps(); }
        tFast -= dt; if (tFast <= 0.f) { tFast = 0.3f; tellParts(); for (uint i = 0; i < cars.length(); i++) tellVals(cars[i], rigOfKey(cars[i].key), carOf(cars[i].key)); radioFrame_(); if (!coopGuest) tellJob(); if (lookText(lk) != lookLast) { lookLast = lookText(lk); game.coopSend("l" + TB + lookLast); } if (toolMesh != handLast) { handLast = toolMesh; game.coopSend("m" + TB + (toolMesh == "" ? "-" : toolMesh)); } }
        tSlow -= dt; if (tSlow <= 0.f) { tSlow = 1.f; slow(); }
        listFrame(dt);
        clockFrame(dt); doorsFrame(dt); creepers();
    }
    /// Host: a friend knocks. The save goes over as it is this moment, and from here on he hears of every change
    void hand()
    {
        if (@actorById(truckId) == null) { if (handSince == 0.f) handSince = now; if (now - handSince < 5.f) return; } handSince = 0.f; pullApart();      // without a truck nothing would be saved, and he'd get the one from before
        string self = game.coopWantsSave(); coopOldFriend(db, self); truckFor(self, friendCar.getSize() + 1); if (!started) { forget(); carsFrame(false); worldLast = worldText(); started = coopOn = true; }
        else { carsFrame(true); scan(true); } ::save(); if (its.length() == 0) scan(true);
        plHand(db, self);
        for (uint i = 0; i < its.length(); i++) { int no = -1; if (saveNo.get("" + its[i].id, no)) db.setString("item" + no + "uid", its[i].uid); } db.save(); CVarClass@ slot = console.cVarFind("rigit_slot"); game.coopSendSave(slot.getStr()); say("A friend is on the way in", 5.f);
    }
    /// The host's pause menu is open and his game stands still, theirs doesn't. What they say about themselves is written down all the same, the rest waits: he may quit from here
    array<string> waits;
    void whilePaused() override
    {
        if (coopGuest || !started || game.coopState() != 3) return; bool told_ = false;
        for (int i = 0; i < 400; i++) { string s = game.coopNext(); if (s == "") break; int q = s.findFirst(TB), from = parseInt(s.substr(0, q)); string w = s.substr(q + 1); if (w.findFirst("g" + TB) == 0) { thePlayers.hear(w, w.split(TB), from); told_ = true; continue; } if (w.findFirst("left|") == 0) thePlayers.gone(from); waits.insertLast(s); } if (told_) db.save();
    }
    /// The names of some things that all of you know them by, and back
    string uidsOf(array<int>@ ids) { string s; for (uint i = 0; i < ids.length(); i++) { CoItem@ c; if (byId.get("" + ids[i], @c)) s += (s == "" ? "" : " ") + c.uid; } return s == "" ? "-" : s; }
    array<int> idsOf(string uids) { array<int> o; array<string>@ a = uids.split(" "); for (uint i = 0; i < a.length(); i++) { CoItem@ c; if (byUid.get(a[i], @c)) o.insertLast(c.id); } return o; }
    void dropCrates(string uids)
    {
        array<string>@ a = uids.split(" "); for (uint i = 0; i < a.length(); i++) { CoItem@ c; if (!byUid.get(a[i], @c)) continue; if (carryId == c.id) { carryId = -1; hideChain(); } dropItem(c.id); game.coopSend("d" + TB + a[i]); for (uint k = 0; k < its.length(); k++) if (its[k] is c) { lose(k); break; } }
    }
    /// All of you have the same names for the things in the save
    void numberThings()
    {
        for (uint i = 0; i < things.length(); i++) { int no = -1; if (!saveNo.get("" + things[i].getId(), no) || !db.exists("item" + no + "uid")) continue; CoItem c; c.uid = db.getString("item" + no + "uid"); c.id = things[i].getId(); c.txt = itemText(things[i]); note(c, things[i]); c.ours = false; c.by = 0; keep(c); }
    }
    float handSince = 0.f;
    void keep(CoItem@ c) { its.insertLast(c); byUid.set(c.uid, @c); byId.set("" + c.id, @c); }

    // ---------------------------------------------------------------- the vehicles
    CoCar@ car(int key) { for (uint i = 0; i < cars.length(); i++) if (cars[i].key == key) return cars[i]; return null; }
    /// What is ours, and which of it is in the world here. tell: the others hear of what came and went
    void carsFrame(bool tell)
    {
        for (uint i = 0; i < cars.length(); i++) cars[i].seen = false;
        for (int i = -1; i < int(fleet.length()); i++)
        {
            Ride@ q = i < 0 ? null : fleet[i]; Rig@ r = i < 0 ? rig : q.r; bool fresh = i >= 0 && q.key == 0; if (fresh) q.key = newKey(); if (i < 0 && rigKey == 0) rigKey = newKey(); int key = i < 0 ? rigKey : q.key; CoCar@ c = car(key);
            if (@c == null) { @c = CoCar(); c.key = key; c.parts = partsText(r); c.open = openText(r); c.props = propsOf(key); cars.insertLast(c); if (tell && (fresh || (i >= 0 && q.friend != "" && !q.paid && !coopGuest))) tellRide(q); }
            c.seen = true; game.coopShare(key, i < 0 ? truckId : q.id);
        }
        for (int i = int(cars.length()) - 1; i >= 0; i--) if (!cars[i].seen) { game.coopShare(cars[i].key, -1); if (tell) game.coopSend("v" + TB + cars[i].key); cars.removeAt(i); }
        theHauls.frame(tell); theBikeNet.frame(tell);
        if (tell && friendIn && keyLast != rigKey) { keyLast = rigKey; game.coopSend("k" + TB + rigKey); }
    }
    // ---- does everybody have the same ones?
    float tList = 2.f, listAt = -9.f; dictionary wrongFor;
    /// A number for the parts of one, worked out again only when they have changed
    int sumOf(CoCar@ c)
    {
        if (c.sumFor != c.parts) { c.sumFor = c.parts; uint h = 5381; for (uint i = 0; i < c.parts.length(); i++) h = h * 33 + c.parts[i]; c.sum = int(h & 0x3fffffff); } return c.sum;
    }
    /// It may just be on its way: the second time in a row it counts, and after that every now and then
    bool stays(string what, bool wrong) { int n = 0; if (!wrongFor.get(what, n)) n = 0; n = wrong ? n + 1 : 0; wrongFor.set(what, n); return n == 2 || n == 5 || (n > 5 && n % 15 == 0); }
    bool standsAt(int key, vector3 &out p, float &out yaw)
    {
        BeamClass@ t = carOf(key); Rig@ r = rigOfKey(key); Ride@ q = rideOf(key); if (@r != null && @t != null) { p = onTheFloor(t, fromTruck(t, vector3(0, -r.rideUp(), 0))); yaw = truckYaw(t); return true; } if (@q == null) return false; p = q.at; yaw = q.yaw; return true;
    }
    void listFrame(float dt)
    {
        tList -= dt; if (tList > 0.f) return; tList = 4.f; string s = "q";
        for (uint i = 0; i < cars.length(); i++)
        {
            CoCar@ c = cars[i]; Rig@ r = rigOfKey(c.key); BeamClass@ t = carOf(c.key); if (@r != null && @t != null && stays("built" + c.key, t.getSectionConfig() != r.config())) { game.log("[RigIt|Coop] number " + c.key + " is built anew, it had other parts on than in its list"); refit(r); Ride@ q = rideOf(c.key); if (@q != null) q.id = r.id; game.coopShare(c.key, r.id); }
            if (coopGuest) continue; vector3 p; float yaw; s += TB + c.key + " " + sumOf(c); if (game.coopDriver(c.key) < 0 && !(@me != null && c.key == rigKey) && standsAt(c.key, p, yaw)) s += " " + num(yaw) + " " + spot(p);
        }
        if (!coopGuest) { game.coopSend(s); theHauls.list(); theBikeNet.list(); }
    }
    void listHear(array<string>@ f)
    {
        if (!coopGuest || now - listAt < 2.f) return; listAt = now; for (uint i = 0; i < cars.length(); i++) cars[i].seen = false;       // while you were loading they piled up
        for (uint i = 1; i < f.length(); i++)
        {
            array<string>@ a = f[i].split(" "); if (a.length() < 2) continue; int key = parseInt(a[0]); CoCar@ c = car(key); bool lack = @c == null || @rigOfKey(key) == null; if (@c != null) c.seen = true;
            if (stays("" + key, lack || sumOf(c) != int(parseInt(a[1])))) { game.log("[RigIt|Coop] number " + key + (lack ? " is missing here" : " has other parts here") + ", asking the host"); game.coopSend("Q" + TB + key); } if (lack || a.length() < 6) continue;
            // it stands somewhere else than here, and it isn't for this game to say where
            vector3 h(float(parseFloat(a[3])), float(parseFloat(a[4])), float(parseFloat(a[5]))), p; float yaw = 0.f; bool still = flat(h, c.hostAt) < 0.3f; c.hostAt = h; BeamClass@ t = carOf(key); Ride@ q = rideOf(key); if (!stays("at" + key, still && standsAt(key, p, yaw) && flat(p, h) > 2.5f && (@t == null || (!game.coopIsMine(key) && game.coopRidesIn() != key)))) continue;
            game.log("[RigIt|Coop] number " + key + " stands at " + spot(h) + ", not at " + spot(p)); yaw = float(parseFloat(a[2])); if (@t != null) moveTruck(t, h, yaw); else if (@q != null) { q.at = h; q.yaw = yaw; }
        }
        // and what the host doesn't have: your own was bought and he hasn't heard of it, any other is gone
        for (int i = int(cars.length()) - 1; i >= 0; i--)
        {
            CoCar@ c = cars[i]; if (!stays("no" + c.key, !c.seen)) continue; Ride@ q = rideOf(c.key); game.log("[RigIt|Coop] the host has no number " + c.key); if (@q != null ? q.paid && q.friend == mySelf() : rigPaid && rigFriend == mySelf()) { if (@q == null) { @q = Ride(); @q.r = rig; q.key = rigKey; q.friend = rigFriend; q.paid = true; standsAt(rigKey, q.at, q.yaw); q.fuel = fuelIn(actorById(truckId)); } tellRide(q); }
            else if (@q == null) rigSold(); else for (uint k = 0; k < fleet.length(); k++) if (fleet[k] is q) { dropRide(k); break; }
        }
    }
    /// Host: everything about one, for the friend who has it differently
    void tellWhole(int key, int to)
    {
        Rig@ r = rigOfKey(key); CoCar@ c = car(key); Ride@ q = rideOf(key); if (@r == null || @c == null) { game.coopSendTo(to, "v" + TB + key); return; } tellParts(); vector3 p; float yaw = 0.f; standsAt(key, p, yaw); BeamClass@ t = carOf(key); string whose = @q == null ? rigFriend : q.friend, props = propsOf(key);
        game.coopSendTo(to, "Q" + TB + key + TB + rigWords(r) + TB + spot(p) + TB + num(yaw) + TB + num(@t != null ? fuelIn(t) : @q != null ? q.fuel : 0.f) + TB + (whose == "" ? "-" : whose) + TB + ((@q == null ? rigPaid : q.paid) ? "1" : "0") + TB + c.no + TB + props);
    }
    void hearWhole(array<string>@ f)
    {
        int key = parseInt(f[1]); Rig@ r = rigOfKey(key); if (@r == null) newRide(f); else { Rig n; if (!rigFrom(n, f[2])) { game.log("[RigIt|Coop] can't read number " + key); return; } CoCar@ c = car(key); if (@c == null) return; tellParts(); string s = partsText(n); if (s != partsText(r)) readParts(c, r, s, conds(n)); Ride@ q = rideOf(key); if (@q != null) { q.friend = f[6] == "-" ? "" : f[6]; q.paid = f[7] == "1"; } }
        CoCar@ c = car(key); @r = rigOfKey(key); if (@c == null || @r == null) return; c.no = parseInt(f[8]); BeamClass@ t = carOf(key); Ride@ q = rideOf(key); if (@t != null) { if (f[9] != c.props) applyProps(r, t, f[9], false); } else if (@q != null) q.props = f[9]; c.props = propsOf(key);
    }
    /// Another one is ours. It comes into the world as soon as you are near it
    void newRide(array<string>@ f)
    {
        Ride q; Rig r; @q.r = r; if (!rigFrom(r, f[2])) { game.log("[RigIt|Coop] can't read number " + f[1]); return; } q.key = parseInt(f[1]); q.at = unSpot(f[3]); q.yaw = parseFloat(f[4]); q.fuel = parseFloat(f[5]); q.friend = f[6] == "-" ? "" : f[6]; q.paid = f.length() > 7 && f[7] == "1"; fleet.insertLast(@q); if (@car(q.key) != null) return;
        CoCar w; w.key = q.key; w.parts = partsText(r); w.open = openText(r); cars.insertLast(w);
    }
    array<Board@> under; string underLast = "-";
    void tellProps()
    {
        for (uint i = 0; i < cars.length(); i++) { CoCar@ c = cars[i]; string s = propsOf(c.key); if (s != c.props) { c.props = s; game.coopSend("P" + TB + c.key + TB + s); } }
        string u = creep ? num(creepDir.x) + " " + num(creepDir.z) : "-"; if (u != underLast) { underLast = u; game.coopSend("u" + TB + u); }
    }
    /// The board under a friend who lies on it
    void creepers()
    {
        for (uint k = 0; k < under.length(); k++)
        {
            Board@ b = under[k]; if (!b.on || @b.node == null) continue; int n = game.coopFriends(); for (int i = 0; i < n; i++) if (game.coopFriendId(i) == b.id) { b.node.setPosition(game.coopFriendAt(i) + b.dir * 0.16f + cross(vector3(0, 1, 0), b.dir) * -0.185f); b.node.setOrientation(yawQ(atan2(b.dir.z, -b.dir.x) * 57.29578f)); }
        }
    }
    void hearCreeper(int id_, string d)
    {
        Board@ b = null; for (uint k = 0; k < under.length(); k++) if (under[k].id == id_) @b = under[k]; array<string>@ a = d.split(" "); bool on_ = a.length() == 2; if (@b == null) { if (!on_) return; @b = Board(); b.id = id_; @b.node = spawnProp("rigit_creeper.mesh", pos, 0.f); under.insertLast(b); }
        b.on = on_; if (on_) b.dir = vector3(parseFloat(a[0]), 0, parseFloat(a[1])); if (@b.node != null) b.node.setVisible(on_);
    }
    void noCreeper(int id_) { for (uint k = 0; k < under.length(); k++) if (under[k].id == id_ || id_ < 0) { under[k].on = false; hideNode(under[k].node); } }
    // ---- oil, coolant, transmission fluid, fuel, four tires; then the life of the oil, the clutch, and the dirt on each part
    array<float> valsOf(Rig@ r, BeamClass@ t) { array<float> v = {fluidIn(r, F_OIL), fluidIn(r, F_WATER), fluidIn(r, F_TRANS), fuelIn(t), r.psi[0], r.psi[1], r.psi[2], r.psi[3], r.oilLife, r.clutch}; for (uint i = 0; i < NS; i++) v.insertLast(r.dirt[i]); return v; }
    /// What somebody did by hand to a vehicle that isn't his to work out goes to the one whose it is, or his next word would undo it
    void tellVals(CoCar@ c, Rig@ r, BeamClass@ t)
    {
        if (@r == null || @t == null) { c.vals.resize(0); return; } array<float> v = valsOf(r, t); if (game.coopIsMine(c.key) || c.vals.length() != v.length()) { c.vals = v; return; }
        string s = ""; for (uint i = 0; i < v.length(); i++) { float d = v[i] - c.vals[i]; if (abs(d) > (i < 3 ? 0.004f : i < 4 ? 0.01f : i < 8 ? 0.05f : 0.01f)) { s += TB + i + " " + cut3(i < 8 ? d : v[i]); c.vals[i] = v[i]; } } if (s != "") game.coopSend("f" + TB + c.key + s);
    }
    void hearVals(CoCar@ c, Rig@ r, array<string>@ f)
    {
        BeamClass@ t = r.id < 0 ? null : actorById(r.id); if (!game.coopIsMine(c.key) || @t == null) return; bool washed = false;
        for (uint i = 2; i < f.length(); i++)
        {
            array<string>@ a = f[i].split(" "); if (a.length() < 2) continue; int n = parseInt(a[0]); float v = parseFloat(a[1]); if (n < 3) { int k = n == 0 ? F_OIL : n == 1 ? F_WATER : F_TRANS; setFluid(r, k, max(0.f, fluidIn(r, k) + v)); }
            else if (n == 3) setFuel(t, max(0.f, fuelIn(t) + v)); else if (n < 8) { r.psi[n - 4] = max(0.f, r.psi[n - 4] + v); applyWheel(r, t, n - 4); } else if (n == 8) r.oilLife = v; else if (n == 9) r.clutch = v; else if (n - 10 < int(NS)) { r.dirt[n - 10] = v; washed = true; }
        }
        if (washed) paintRig(r, t); c.vals = valsOf(r, t); c.state = "";
    }
    string conds(Rig@ r) { string s = ""; for (uint i = 0; i < NS; i++) s += (i > 0 ? " " : "") + cut3(r.cond[i]); return s; }
    void tellParts()
    {
        for (uint i = 0; i < cars.length(); i++) { CoCar@ c = cars[i]; Rig@ r = rigOfKey(c.key); if (@r == null || r.id < 0) continue; string p = partsText(r); if (p == c.parts) continue; string old = c.parts; c.parts = p; if (!coopGuest) c.no++; game.coopSend("r" + TB + c.key + TB + c.no + TB + p + TB + conds(r) + TB + old); }
    }
    /// Who works out how one moves: whoever drives it, else whoever works on it, else whoever is there at all
    void claims(float dt)
    {
        tClaim -= dt; if (tClaim > 0.f) return; bool e = inputs.isKeyDown(KC_E) || inputs.isKeyDown(KC_G) || liftGoing != 0, lifts = false;
        for (uint i = 0; i < cars.length(); i++)
        {
            if (haulTied(cars[i].key)) continue;                               // it goes with the trailer it is tied down on
            int key = cars[i].key; BeamClass@ t = carOf(key); if (@t == null) continue; vector3 at = t.getVehiclePosition(); bool lifted = liftId >= 0 && flat(at, gLift) < 4.f; if (game.coopIsMine(key)) { lifts = lifts || lifted; continue; }
            if (game.coopDriver(key) >= 0 || game.coopRidesIn() == key) continue; float near = pos.distance(at), his = coopNearest(at); if ((@me == null && near < 5.f && (his > 9.f || (e && !lifted))) || (lifted && liftGoing != 0) || (his > 200.f && near < 200.f)) { tClaim = 0.8f; game.coopClaim(key); lifts = lifts || lifted; }
        }
        if (liftId >= 0 && !game.coopIsMine(2) && (lifts || liftGoing != 0)) { tClaim = 0.8f; game.coopClaim(2); }       // the lift goes with what stands on it
    }

    // ---------------------------------------------------------------- items
    string seatText(int id_) { OnSeat@ s = seatThing(id_); if (@s == null) return "-1"; if (s.truck < 0 || s.truck == truckId) return s.place + " " + rigKey; for (uint i = 0; i < fleet.length(); i++) if (fleet[i].id == s.truck) return s.place + " " + fleet[i].key; return "-1"; }
    string itemText(ItemClass@ a)
    {
        Item@ it = info(a); return it.kind + TB + formatFloat(it.cond, "", 0, 2) + TB + look(it.c1, it.c2, floor(it.dirt * 20.f) / 20.f, floor(it.fuel * 20.f + 0.5f) / 20.f) + TB + packEngine(it.eng) + TB + it.deco + TB + seatText(a.getId()) + TB + (@it.tied != null && keyOf(it.tied) != 0 && it.how != "" ? it.how + "|" + spot(it.ta) + "|" + spot(it.tb) + "|" + spot(it.tc) + "|" + keyOf(it.tied) : "-");
    }
    /// Where it is now: in a vehicle it counts from that
    void note(CoItem@ c, ItemClass@ a)
    {
        vector3 p = a.getPosition(), l; quaternion q = a.getRotation(); c.held = carryId == c.id; c.car = c.held ? 0 : carAround(p, l); if (c.car != 0) { p = l; q = truckTurn(carOf(c.car)).Inverse() * q; } c.p = p; c.q = q;
    }
    string where(CoItem@ c) { return (c.held ? "H" : c.car != 0 ? "T" + c.car : "W") + TB + spot(c.p) + TB + turnText(c.q); }
    void scan(bool deep)
    {
        for (uint i = 0; i < its.length(); i++) its[i].seen = false;
        for (uint i = 0; i < things.length(); i++)
        {
            ItemClass@ a = things[i]; CoItem@ c; if (!byId.get("" + a.getId(), @c)) { if (isStationCan(a)) continue; @c = CoItem(); c.uid = game.coopMe() + "." + made++; c.id = a.getId(); c.txt = itemText(a); note(c, a); c.seen = true; keep(c); game.coopSend("n" + TB + c.uid + TB + where(c) + TB + c.txt); continue; }
            c.seen = true; vector3 p = c.p; quaternion q = c.q; bool held = c.held, inT = c.car != 0; if (inT && !c.ours && @carOf(c.car) == null) continue; CoItem now_; now_.id = c.id; note(now_, a); bool went = now_.held != held || now_.car != c.car || now_.p.distance(p) > (inT ? 0.03f : 0.008f) || turnGap(now_.q, q) > (inT ? 0.002f : 0.0001f);
            if (now_.held) c.ours = true; else if (went && !c.ours && !held && (now_.car != 0 ? game.coopIsMine(now_.car) : !inT && pos.distance(a.getPosition()) + 0.5f < coopNearest(a.getPosition()))) c.ours = true;
            if (c.ours) c.by = -1; if (went && c.ours) { c.p = now_.p; c.q = now_.q; c.held = now_.held; c.car = now_.car; game.coopSend("p" + TB + c.uid + TB + where(c)); }
            else if (went && !held && !inT && !c.going) { a.carryTo(p, q); a.rest(); }
            if (deep) { string s = itemText(a); if (s != c.txt) { c.txt = s; game.coopSend("x" + TB + c.uid + TB + where(c) + TB + s); } }
        }
        for (int i = int(its.length()) - 1; i >= 0; i--) if (!its[i].seen) { game.coopSend("d" + TB + its[i].uid); lose(i); }
    }
    void lose(int i) { byUid.delete(its[i].uid); byId.delete("" + its[i].id); its.removeAt(i); }
    /// What the friend carries, and what rides on a vehicle he moves
    void holdThings()
    {
        float k = clamp(frameTime * 12.f, 0.f, 1.f); int was = -1; bool shown = false; BeamClass@ t = null; quaternion r; float v = 0.f;
        for (uint i = 0; i < its.length(); i++)
        {
            CoItem@ c = its[i]; if (c.id == carryId || c.ours || (!c.held && c.car == 0)) { if (c.pinned) loosen(c); if (c.id == carryId || c.held || (c.ours && c.car == 0)) continue; }
            if (c.car == 0 && !c.held)      // he pushes it about, or has put it down
            {
                if (!c.going) continue; ItemClass@ a = itemById(c.id); if (@a == null) continue; vector3 p = a.getPosition(); float d = p.distance(c.p); quaternion o = a.getRotation();
                if (d < 0.006f && turnGap(o, c.q) < 0.0001f) { a.carryTo(c.p, c.q); a.rest(); c.going = false; continue; } a.carryTo(p + (c.p - p) * k, blend(o, c.q, k)); a.rest(); continue;
            }
            if (c.held) { if (c.ours) continue; ItemClass@ a = itemById(c.id); if (@a == null) continue; vector3 p = a.getPosition(); a.carryTo(p.distance(c.p) > 3.f ? c.p : p + (c.p - p) * k, c.q); continue; }
            if (c.car != was) { was = c.car; shown = !game.coopIsMine(was); @t = shown ? carOf(was) : null; if (@t != null) { r = truckTurn(t); v = abs(t.getSpeed()); } } if (!shown) { if (c.pinned) loosen(c); continue; } ItemClass@ a = itemById(c.id); if (@a == null) continue;
            if (@t != null) { if (c.pinned || @info(a).tied != null || @seatThing(c.id) != null) continue; c.pinned = true; a.strap(t, c.p, c.p + c.q * vector3(1, 0, 0), c.p + c.q * vector3(0, 1, 0)); } else { vector3 p; quaternion q; if (carPlace(was, c.p, p, q) && a.getPosition().distance(p) > 6.f) a.carryTo(p, q * c.q); }
        }
    }
    /// It lay still on his truck, now it's for you to move
    void loosen(CoItem@ c) { c.pinned = false; ItemClass@ a = itemById(c.id); if (@a != null && @info(a).tied == null) a.unstrap(); }
    quaternion blend(quaternion a, quaternion b, float k) { float s = a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z < 0.f ? -1.f : 1.f; quaternion q(a.w + (b.w * s - a.w) * k, a.x + (b.x * s - a.x) * k, a.y + (b.y * s - a.y) * k, a.z + (b.z * s - a.z) * k); q.normalise(); return q; }
    void put(CoItem@ c, array<string>@ f, uint at)
    {
        c.held = f[at] == "H"; c.car = f[at].substr(0, 1) == "T" ? parseInt(f[at].substr(1)) : 0; c.p = unSpot(f[at + 1]); c.q = unTurn(f[at + 2]); c.ours = c.going = false; if (c.pinned) loosen(c); ItemClass@ a = itemById(c.id); if (@a == null) return;
        if (carryId == c.id && c.held) { carryId = -1; hideChain(); } else if (carryId == c.id) carryId = -1;
        if (c.held) return; vector3 p; quaternion q; if (c.car == 0) { if (a.getPosition().distance(c.p) < 3.f) c.going = true; else { a.carryTo(c.p, c.q); a.rest(); } } else if (carPlace(c.car, c.p, p, q)) a.carryTo(p, q * c.q);
    }
    /// Wear, paint, and what is bolted to an engine or hangs on an engine stand
    void dressAs(ItemClass@ a, array<string>@ f, uint at)
    {
        Item@ it = info(a); it.cond = parseFloat(f[at + 1]); bool stand = f[at] == "engine_stand" || f[at] == CRADLE; if (stand || isEngine(f[at])) { bool none = f[at + 3] == "" || f[at + 3] == "none"; if (!none) @it.eng = unpackEngine(f[at + 3]); else if (stand) @it.eng = null; dressItem(a); }
        array<string>@ l = f[at + 2].split("|"); if (l.length() >= 4) { if (kindOf(f[at]) >= 0 || isRim(f[at]) || isTire(f[at])) paintItem(a, unColor(l[0]), unColor(l[1]), parseFloat(l[2])); it.fuel = parseFloat(l[3]); } if (f[at + 4] != "") lvDressItem(a, f[at + 4]);
    }
    /// f: kind, cond, look (3 bars inside), engine, livery, place on the seat, straps, beginning at `at`
    int build(array<string>@ f, uint at, vector3 p)
    {
        if (f.length() < at + 7) return -1; ItemClass@ a = spawnItem(f[at], p, 0.f, parseFloat(f[at + 1])); if (@a == null) return -1; dressAs(a, f, at); Item@ it = info(a);
        array<string>@ b = f[at + 5].split(" "); int s = parseInt(b[0]); BeamClass@ in_ = s >= 0 && b.length() > 1 ? carOf(parseInt(b[1])) : null; if (@in_ != null) onSeat_.insertLast(OnSeat(a.getId(), in_.getInstanceId(), s, 0.f)); array<string>@ g = f[at + 6].split("|"); Rig@ on_ = g.length() == 5 ? rigOfKey(parseInt(g[4])) : null; if (@on_ != null) { @it.tied = on_; it.how = g[0]; it.ta = unSpot(g[1]); it.tb = unSpot(g[2]); it.tc = unSpot(g[3]); dressTied(a); } return a.getId();
    }

    // ---------------------------------------------------------------- the truck
    string partsText(Rig@ r)
    {
        string s = r.frame + ";" + look(r.trim, r.trim, 0.f, 0.f); for (uint i = 0; i < NS; i++) s += ";" + r.kind[i] + "!" + look(r.c1[i], r.c2[i], 0.f, 0.f) + "!" + r.deco[i]; return s + ";" + adjText(r);
    }
    void readParts(CoCar@ k, Rig@ r, string s, string wear)
    {
        array<string>@ f = s.split(";"); if (f.length() < NS + 2) return; Ride@ other = rideOf(k.key); if (@other != null && r.id >= 0 && (r.frame == KUMO) != (parseInt(f[0]) == KUMO)) doze(other);       // another make: it can't be built from this one
        if (f.length() > NS + 2) adjFrom(r, f[NS + 2]); r.frame = parseInt(f[0]); color trim = unColor(f[1].split("|")[0]); array<string>@ w = wear.split(" ");
        for (uint i = 0; i < NS; i++) { array<string>@ g = f[i + 2].split("!"); if (g.length() < 3) return; array<string>@ c = g[1].split("|"); if (r.kind[i] != g[0]) { r.kind[i] = g[0]; r.cond[i] = w.length() == NS ? float(parseFloat(w[i])) : 1.f; } r.c1[i] = unColor(c[0]); r.c2[i] = unColor(c[1]); r.deco[i] = g[2]; }
        dyeRig(r, trim); if (r.id >= 0) { refit(r); if (!(r is rig)) { Ride@ q = rideOf(k.key); if (@q != null) q.id = r.id; } game.coopShare(k.key, r.id); @me = game.getCurrentTruck(); } k.parts = partsText(r); forgetSpots();
    }
    string stateText(Rig@ r, BeamClass@ t)
    {
        EngineClass@ e = t.getEngine(); bool hot = @e != null && e.hasPowertrain() && r.has(S_ENGINE); string s = ""; for (uint i = 0; i < NS; i++) s += (i > 0 ? " " : "") + cut3(r.cond[i]) + " " + formatFloat(r.dirt[i], "", 0, 2); s += TB; for (int i = 0; i < 4; i++) s += cut3(r.psi[i]) + " ";
        return s + TB + cut3(r.oil) + " " + cut3(r.oilLife) + " " + cut3(r.water) + " " + cut3(r.fluid) + " " + cut3(r.clutch) + " " + cut3(r.cap) + " " + (hot ? formatFloat(e.getCoolantTemp(), "", 0, 0) + " " + formatFloat(e.getOilTemp(), "", 0, 0) + " " + formatFloat(e.getTransmissionTemp(), "", 0, 0) : "-1 -1 -1") + " " + formatFloat(fuelIn(t), "", 0, 2) + TB + formatFloat(r.odo, "", 0, 2) + TB + formatFloat(r.eKm, "", 0, 2) + TB + panelsText(r) + TB + spot(fromTruck(t, vector3(0, -r.rideUp(), 0))) + TB + num(truckYaw(t)) + TB + loadsText(r);
    }
    void readState(CoCar@ k, Rig@ r, array<string>@ f)
    {
        BeamClass@ t = r.id < 0 ? null : actorById(r.id); if (f.length() < 9) return; array<string>@ a = f[1].split(" "), b = f[2].split(" "), c = f[3].split(" "); if (a.length() < NS * 2 || b.length() < 4 || c.length() < 10) return; float dirt = 0.f;
        for (uint i = 0; i < NS; i++) { r.cond[i] = parseFloat(a[i * 2]); float d = parseFloat(a[i * 2 + 1]); dirt += abs(d - r.dirt[i]); r.dirt[i] = d; } for (int i = 0; i < 4; i++) r.psi[i] = parseFloat(b[i]);
        r.oil = parseFloat(c[0]); r.oilLife = parseFloat(c[1]); r.water = parseFloat(c[2]); r.fluid = parseFloat(c[3]); r.clutch = parseFloat(c[4]); r.cap = parseFloat(c[5]); r.tWater = parseFloat(c[6]); r.tOil = parseFloat(c[7]); r.tTrans = parseFloat(c[8]); Ride@ q = rideOf(k.key); if (@q != null) { q.at = unSpot(f[7]); q.yaw = parseFloat(f[8]); q.fuel = parseFloat(c[9]); } if (@t != null) { setFuel(t, parseFloat(c[9])); if (r.oil >= 0.f) setFluid(r, F_OIL, r.oil); if (r.water >= 0.f) setFluid(r, F_WATER, r.water); if (r.has(S_TRANS) && r.fluid >= 0.f) setFluid(r, F_TRANS, r.fluid); EngineClass@ e = t.getEngine(); if (@e != null && r.tWater > 0.f) { e.setTemperatures(r.tWater, r.tOil, r.tTrans); r.tWater = -1.f; } } r.odo = parseFloat(f[4]); r.eKm = parseFloat(f[5]);
        if (panelsText(r) != f[6] && k.hold <= 0.f) { panelsFrom(r, f[6]); k.open = openText(r); } if (@t == null) return; if (f.length() > 9) readLoads(r, f[9]); for (int i = 0; i < 4; i++) applyWheel(r, t, i); applySprings(r, t); if (dirt > 0.3f) paintRig(r, t); lockDoors(r, t); blockStart(r, t); t.setOdometer(r.odo / 1.609344);
    }

    // ---------------------------------------------------------------- homes, closets, furniture
    LocalStorageClass@ emptyBox() { if (@box == null) @box = LocalStorageClass("coop_share", "game", "Savegames"); box.deleteAll(); return box; }
    string worldText() { LocalStorageClass@ d = emptyBox(); saveHouse(d); saveFlats(d); Feature@ f = featureOf("furn"); if (@f != null) f.save(d); return d.pack(""); }
    bool handsFull() { return held != "" || cover != ""; }
    /// What the others say is from this map, whatever map the save was from
    void readWorld(string s)
    {
        LocalStorageClass@ d = emptyBox(); d.unpack(s, ""); bool old = otherWorld; otherWorld = false; if (screen != SCR_NONE && screen != SCR_MAP) closeScreen(); loadHouse(d); int n = d.exists("homes") ? d.getInt("homes") : 0;
        for (int i = 0; i < n; i++)
        {
            string k = "home" + i, id_ = d.getString(k + "id"); Place@ a = null; for (uint j = 0; j < homes.length(); j++) if (homes[j].id == id_) @a = homes[j]; if (@a == null) continue; bool fresh = !a.mine; a.mine = true; a.by = d.exists(k + "by") && d.getString(k + "by") != "-" ? d.getString(k + "by") : ""; a.light = d.getBool(k + "light"); for (int j = 0; j < 2; j++) a.upTo[j] = d.getBool(k + "up" + j) ? 1.f : 0.f;
            a.store.resize(0); int m = d.getInt(k + "stored"); for (int j = 0; j < m && j < STORE_N; j++) a.store.insertLast(d.getString(k + "store" + j)); if (fresh) { buildHome(a); furnish(a); showHome(a); plP.resize(0); }
        }
        loadFlats(d); Feature@ f = featureOf("furn"); if (@f != null) { f.load(d); f.begin(); Furniture@ u = cast<Furniture>(f); if (@u != null) u.upLev_ = -99; } otherWorld = old; worldLast = worldText();
    }
    string radioText() { return radioKeysText() + TB + radioAt + TB + (portOn ? "1" : "0"); }
    void radioFrame_()
    {
        if (!coopGuest) { string l = join(game.radioStations(), "\n"); if (l != listLast) { listLast = l; game.coopSend("S" + TB + l); } } string r = radioText(); if (r != radioLast) { if (radioLast != "" || !coopGuest) game.coopSend("s" + TB + r); radioLast = r; }
    }
    void slow()
    {
        if (worldWaits != "" && !handsFull()) { string s = worldWaits; worldWaits = ""; readWorld(s); }
        if (!handsFull() && worldWaits == "") { string s = worldText(); if (s != worldLast) { worldLast = s; if (!coopGuest) worldNo_++; game.coopSend("w" + TB + worldNo_ + TB + s); } }
        for (uint i = 0; i < cars.length(); i++) { CoCar@ c = cars[i]; BeamClass@ t = carOf(c.key); if (@t == null || !game.coopIsMine(c.key)) continue; string s = stateText(rigOfKey(c.key), t); if (s != c.state) { c.state = s; game.coopSend("b" + TB + c.key + TB + s); } }
    }

    // ---------------------------------------------------------------- doors
    array<string> doorWaits; array<int> modeWas, carWas; array<Swing@> swings; float tDoor = 0.f;
    void doorsFrame(float dt)
    {
        for (uint i = 0; i < cars.length(); i++) { CoCar@ c = cars[i]; c.hold -= dt; Rig@ r = rigOfKey(c.key); if (@r == null || r.id < 0) continue; string o = openText(r); if (o != c.open) { c.open = o; coopDoor("p", c.key + ":" + o, true); c.hold = 2.5f; } }      // his next word on it may be from before he heard of this
        // a friend gets in or out: his door swings here too
        int n = game.coopFriends(); if (int(modeWas.length()) != n) { modeWas.resize(n); carWas.resize(n); }
        for (int i = 0; i < n; i++)
        {
            int m = game.coopFriendMode(i), was = modeWas[i], key = game.coopFriendCar(i); if (key == 0) key = carWas[i]; else carWas[i] = key; modeWas[i] = m; if (m == was) continue; int side = m == 1 || was == 1 ? 0 : m == 2 || m == 4 || was == 2 || was == 4 ? 1 : -1; CoCar@ c = car(key); BeamClass@ t = carOf(key); if (side < 0 || @c == null || @t == null) continue;
            Rig@ r = rigOfKey(key); int p = PN_DOOR + side; if (!r.has(pnSlot(r, p)) || r.gapTo[p] > 0.5f) continue; Swing w; w.key = key; w.p = p; swings.insertLast(w); r.gapTo[p] = 1.f; c.open = openText(r); play(panelSound(r, p, false), fromTruck(t, handleOf(r, p)), 0.8f);
        }
        for (int i = int(swings.length()) - 1; i >= 0; i--) { Swing@ w = swings[i]; w.left -= dt; if (w.left > 0.f) continue; swings.removeAt(i); Rig@ r = rigOfKey(w.key); CoCar@ c = car(w.key); if (@r == null || @c == null) continue; r.gapTo[w.p] = 0.f; c.open = openText(r); }
        tDoor -= dt; if (tDoor > 0.f || doorWaits.length() == 0) return; tDoor = 0.7f; for (int i = int(doorWaits.length()) - 1; i >= 0; i--) { int d = parseInt(doorWaits[i].substr(1)); if (game.roomDoorKind(d) == 0) continue; game.setRoomDoor(d, doorWaits[i].substr(0, 1) == "1"); doorWaits.removeAt(i); }
    }
    void hearDoor(string what, string which, bool open)
    {
        if (what == "p")
        {
            int q = which.findFirst(":"); if (q < 0) return; int key = parseInt(which.substr(0, q)); CoCar@ c = car(key); Rig@ r = rigOfKey(key); if (@c == null || @r == null) return; BeamClass@ t = carOf(key); array<string>@ a = which.substr(q + 1).split(" ");
            for (int p = 0; p < PN_N; p++) { bool to = a.find(PN_ID[p]) >= 0; if ((r.gapTo[p] > 0.5f) == to) continue; r.gapTo[p] = to ? 1.f : 0.f; if (@t == null) r.gap[p] = r.gapTo[p]; else if (to) play(panelSound(r, p, false), fromTruck(t, handleOf(r, p)), 0.8f); } c.open = openText(r); return;
        }
        if (what == "r")
        {
            int d = parseInt(which); for (int i = int(doorWaits.length()) - 1; i >= 0; i--) if (parseInt(doorWaits[i].substr(1)) == d) doorWaits.removeAt(i);
            if (game.roomDoorKind(d) == 0) { doorWaits.insertLast((open ? "1" : "0") + which); if (doorWaits.length() > 200) doorWaits.removeAt(0); return; }       // that house isn't there for you yet: when you get to it
            if (game.isRoomDoorOpen(d) == open) return; game.setRoomDoor(d, open); play(game.roomDoorKind(d) == 1 ? "door_open" : "switch", game.roomDoorAt(d) + vector3(0, 1.f, 0), 0.6f); return;
        }
        int q = which.findFirst(":"); if (what == "h") { if (q < 0) return; int d = parseInt(which.substr(0, q)); vector3 p = game.hallDoorAt(d, 0.f); if (p.length() < 1.f || p.distance(unSpot(which.substr(q + 1))) > 1.5f || game.isHallDoorOpen(d) == open) return; game.setHallDoor(d, open); play(open ? "door_open" : "door_shut", p + vector3(0, 1.f, 0), 0.6f); return; }
        Place@ a = homeOf(what == "g" && q > 0 ? which.substr(0, q) : which); if (@a == null) return; bool same = worldLast != "" && worldText() == worldLast;
        if (what == "f") { if (a.open != open) { a.open = open; if (open) play("door_open", a.dp(0.9f, 0.f, 1.03f), 0.6f); } } else { int d = parseInt(which.substr(q + 1)); if (d >= 0 && d < 2) a.upTo[d] = open ? 1.f : 0.f; }
        if (same) worldLast = worldText();
    }

    // ---------------------------------------------------------------- clock and job
    void clockFrame(float dt)
    {
        clockJump(); quietClock -= dt; float h = game.getHour(); if (!coopGuest) { tClock -= dt; if (tClock <= 0.f) { tClock = 4.f; game.coopSend("c" + TB + cut3(h) + TB + dayCount); } }
    }
    float tClock = 0.f, quietClock = 0.f;
    /// He slept, or turned the clock: the others hear it at once, and what the host said before that no longer counts
    void clockJump() { float h = game.getHour(); if (hourWas >= 0.f) { float d = h - hourWas; if (d < -12.f) d += 24.f; if (abs(d) > 0.25f) { game.coopSend("C" + TB + cut3(h) + TB + dayCount + TB + (napAt != 0 ? "1" : "0")); quietClock = 6.f; } } hourWas = h; }
    void tellJob() { string s = job.type == J_NONE ? "" : jobTitle + TB + jobSays + TB + markLabel + TB + spot(markAt); if (s != jobLast) { jobLast = s; game.coopSend("j" + TB + s); } }

    void hear(string s, int from)
    {
        array<string>@ f = s.split(TB); string k = f[0]; string who = game.coopName(from);
        if (k.findFirst("left|") == 0)
        {
            thePlayers.gone(from);
            bad(k.substr(5) + " left"); friendCar.delete("" + from); goalOf.delete("" + from); selfOf.delete("" + from); marketGone(from); noCreeper(from); for (uint i = 0; i < its.length(); i++) if (its[i].by == from) { CoItem@ c = its[i]; c.by = -1; c.ours = true; c.held = false; ItemClass@ a = itemById(c.id); if (@a != null) { a.carryTo(a.getPosition(), a.getRotation()); a.wakeUp(); } } if (started) ::save(); if (game.coopState() != 3) forget(); return;
        }
        if (k.findFirst("bye|") == 0) thePlayers.goneAll();
        if (k.findFirst("bye|") == 0) { string why = k.substr(4); coopOn = friendIn = false; if (coopGuest) { bad(why + ". The host keeps the save, back to the menu"); out_ = 4.f; game.coopStop(""); } else if (started) { bad(why); ::save(); forget(); } return; }
        if (!started) return;
        if (k == "hi") { friendIn = true; lookLast = jobLast = handLast = ""; keyLast = 0; for (uint i = 0; i < cars.length(); i++) cars[i].state = ""; if (!coopGuest) radioLast = listLast = ""; tClock = 0.f; good(who + " is here"); if (!coopGuest) { marketHello(); string n = "N" + TB + worldNo_; for (uint i = 0; i < cars.length(); i++) n += TB + cars[i].key + " " + cars[i].no; game.coopSendTo(from, n); for (uint i = 0; i < its.length(); i++) { ItemClass@ a = itemById(its[i].id); if (@a != null && a.getKind() == CRANE) game.coopSendTo(from, "n" + TB + its[i].uid + TB + where(its[i]) + TB + its[i].txt); } game.coopPassOn(from, s); } return; } if (f.length() < 2) return;
        if (k == "N") { worldNo_ = parseInt(f[1]); for (uint i = 2; i < f.length(); i++) { array<string>@ a = f[i].split(" "); CoCar@ q = car(parseInt(a[0])); if (@q != null && a.length() > 1) q.no = parseInt(a[1]); } return; }
        if (k == "t") { CoItem@ c; if (byUid.get(f[1], @c) && carryId == c.id) { carryId = -1; hideChain(); c.ours = false; say("Somebody else has that already", 2.f); } return; }
        if (k == "h" || k == "i" || k == "o" || k == "e" || k == "E") { if (!coopGuest && k != "e" && k != "E") game.coopPassOn(from, s); theHauls.hear(f, from); return; }
        if (k == "bh" || k == "bi" || k == "bo" || k == "be" || k == "bE") { if (!coopGuest && k != "be" && k != "bE") game.coopPassOn(from, s); theBikeNet.hear(f, from); return; }
        CoItem@ c = null; if (k == "p" || k == "d" || k == "x" || k == "n") byUid.get(f[1], @c);
        if (!coopGuest)
        {
            if (k == "p" && @c != null) { if (f.length() > 2 && f[2] == "H" && ((c.id == carryId) || (c.held && c.by >= 0 && c.by != from))) { game.coopSendTo(from, "t" + TB + f[1]); return; } c.by = from; }
            if (k == "p" || k == "d" || k == "n" || k == "x" || k == "l" || k == "m" || k == "C" || k == "b" || k == "s" || k == "D" || k == "k" || k == "V" || k == "v" || k == "P" || k == "u" || k == "f" || k == "M" || k == "W" || k == "G" || (k == "Z" && f[1] != "go")) game.coopPassOn(from, s);
        }
        if (k == "$" && f.length() >= 4) walletHear(f, from);
        else if (k == "T") marketHear(f, s, from);
        else if (k == "Y") yardHear(f, s, from);
        else if (k == "A") wildHear(f, s, from);
        else if (k == "H") hoopHear(f, s, from);
        else if (k == "W") theWork.hear(f);
        else if (k == "G") goalHear(f, from);
        else if (k == "p" && f.length() >= 5) { if (@c != null) put(c, f, 2); }
        else if (k == "d") { if (@c == null) return; for (uint i = 0; i < its.length(); i++) if (its[i] is c) { if (carryId == c.id) { carryId = -1; hideChain(); } dropItem(c.id); lose(i); break; } }
        else if ((k == "n" || k == "x") && f.length() >= 12)
        {
            vector3 p = unSpot(f[3]); quaternion turn; if (f[2].substr(0, 1) == "T") { vector3 w; if (carPlace(parseInt(f[2].substr(1)), p, w, turn)) p = w; } ItemClass@ old = @c == null ? null : itemById(c.id); if (@old != null && k == "x" && info(old).kind == f[5] && (f[5] == "engine_stand" || f[5] == CRADLE || isEngine(f[5]))) { dressAs(old, f, 5); c.txt = itemText(old); return; } if (@c != null) { byId.delete("" + c.id); if (carryId == c.id) { carryId = -1; hideChain(); } dropItem(c.id); c.id = build(f, 5, p); byId.set("" + c.id, @c); } else { @c = CoItem(); c.uid = f[1]; c.id = build(f, 5, p); if (c.id < 0) return; keep(c); }
            put(c, f, 2); ItemClass@ a = itemById(c.id); if (@a != null) c.txt = itemText(a);
        }
        else if (k == "r" && f.length() >= 4)
        {
            int key = parseInt(f[1]), n = parseInt(f[2]); CoCar@ q = car(key); Rig@ r = rigOfKey(key); if (@q == null || @r == null) return; if (f.length() < 6) return; tellParts(); if (coopGuest) { q.no = n; if (f[3] != partsText(r)) readParts(q, r, f[3], f[4]); return; }
            // what he changed goes into what is here now, whatever else has changed since he looked
            array<string>@ b = f[3].split(";"), o = f[5].split(";"), h = partsText(r).split(";"); if (b.length() != h.length() || o.length() != h.length()) return; for (uint i = 0; i < h.length(); i++) if (b[i] != o[i]) h[i] = b[i];
            string s_ = join(h, ";"); if (s_ != partsText(r)) readParts(q, r, s_, f[4]); q.no++; q.parts = partsText(r); game.coopSend("r" + TB + key + TB + q.no + TB + q.parts + TB + conds(r) + TB + "-");
        }
        else if (k == "Z" && f.length() >= 2) { Night@ n = theNight(); if (@n != null) n.hear(f, from); }
        else if (k == "M" && f.length() >= 4) bringCar(parseInt(f[1]), unSpot(f[2]), parseFloat(f[3]));
        else if (k == "B" && f.length() >= 4) buyHear(f, from);
        else if (k == "w" && f.length() >= 3) { string w = s.substr(3 + f[1].length()); int n = parseInt(f[1]); if (coopGuest) { worldNo_ = n; if (handsFull()) worldWaits = w; else if (w != worldText()) readWorld(w); } else { if (n == worldNo_ && !handsFull() && worldText() == worldLast) readWorld(w); worldNo_++; if (!handsFull()) worldLast = worldText(); game.coopSend("w" + TB + worldNo_ + TB + worldLast); } }
        else if (k == "b") { int key = parseInt(f[1]); CoCar@ q = car(key); if (@q == null || (game.coopIsMine(key) && @carOf(key) != null)) return; f.removeAt(1); Rig@ r = rigOfKey(key); if (@r == null) return; tellVals(q, r, carOf(key)); readState(q, r, f); BeamClass@ t = carOf(key); if (@t != null) q.vals = valsOf(r, t); }
        else if (k == "k") friendCar.set("" + from, parseInt(f[1]));
        else if (k == "V" && f.length() >= 7) { if (@rigOfKey(parseInt(f[1])) == null) newRide(f); }
        else if (k == "q") listHear(f);
        else if (k == "Q") { if (!coopGuest) tellWhole(parseInt(f[1]), from); else if (f.length() >= 10) hearWhole(f); }
        else if (k == "f") { int key = parseInt(f[1]); CoCar@ q = car(key); Rig@ r = rigOfKey(key); if (@q != null && @r != null) hearVals(q, r, f); }
        else if (k == "P" && f.length() >= 3) { int key = parseInt(f[1]); CoCar@ q = car(key); Rig@ r = rigOfKey(key); if (@q == null || @r == null) return; BeamClass@ t = carOf(key); if (@t != null) applyProps(r, t, f[2], false); else { Ride@ d = rideOf(key); if (@d != null) d.props = f[2]; } q.props = propsOf(key); }
        else if (k == "u") hearCreeper(from, f[1]);
        else if (k == "v") { int key = parseInt(f[1]); if (key == rigKey) rigSold(); for (uint i = 0; i < fleet.length(); i++) if (fleet[i].key == key) { dropRide(i); break; } for (uint i = 0; i < cars.length(); i++) if (cars[i].key == key && key != rigKey) { cars.removeAt(i); game.coopShare(key, -1); break; } }
        else if (k == "D" && f.length() >= 4) hearDoor(f[1], f[2], f[3] == "1");
        else if (k == "S") { coopStations = s.substr(2).split("\n"); if (radioKeys.length() > 0 || portOn) tuneRadio(0); }
        else if (k == "s" && f.length() >= 4) { bool was = radioKeys.length() > 0 || portOn; int at = parseInt(f[2]); bool other = at != radioAt; radioKeysFrom(f[1]); portOn = f[3] == "1"; radioAt = max(0, at); if ((radioKeys.length() > 0 || portOn) && (other || !was)) tuneRadio(0); radioLast = radioText(); }
        else if (k == "l") game.coopFriendLook(from, f[1]);
        else if (k == "m") game.coopFriendTool(from, f[1] == "-" ? "" : f[1]);
        else if (k == "g") thePlayers.hear(s, f, from);
        else if (k == "y") { if (coopGuest && !thePlayers.answer(f)) { coopOn = friendIn = false; out_ = 5.f; game.coopStop(""); } }
        else if ((k == "c" || k == "C") && f.length() >= 3)
        {
            if (k == "c" && quietClock > 0.f) return; float h = parseFloat(f[1]), d = abs(h - game.getHour()); if (d > 12.f) d = 24.f - d; if (d > 0.06f) { game.setHour(h); hourWas = game.getHour(); ::hourWas = hourWas; } dayCount = parseInt(f[2]);
            if (k == "C" && f.length() > 3 && f[3] == "1") { slept(true); good(who + " slept until morning, and the night is over for all of you"); }
        }
        else if (k == "j") { if (f.length() >= 5) { coopTitle = f[1]; coopText = f[2]; coopMark = f[3]; coopMarkAt = unSpot(f[4]); } else coopTitle = coopText = coopMark = ""; }
    }
    void draw(float dt) override
    {
        if (!coopOn || !friendIn) return; int n = game.coopFriends(); for (int i = 0; i < n; i++) { int m = game.coopFriendMode(i); vector3 p = game.coopFriendAt(i); if (pos.distance(p) > 5.f && m != 2 && m != 4 && !(game.coopRiding() && m == 1)) drawTag("rigit_friend" + i, p + vector3(0, 2.0f, 0), game.coopName(game.coopFriendId(i)), color(0.45f, 0.78f, 1.f, 1)); }
    }
}
