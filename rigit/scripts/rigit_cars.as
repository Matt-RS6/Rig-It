// Rig It: co-op, whose vehicle is which. Everything you own together has a number, the same in every game. Included by rigit_list_home.as.
//
// The one you drive is `rig` and `truckId`, as everywhere; the rest are the Rides in `fleet` (rigit_trade.as). Each player has another `rig`: the one he got into
// last, or stands at to work on. A friend finds a truck of his own when he first comes, marked with his number in the host's save. It can't be sold. What he buys (rigit_market.as) is marked the same way, and he can sell that.

int rigKey = 1; string rigFriend = ""; bool rigPaid = false;       // the number of `rig`, whose it is if it is a friend's, and whether he bought it. Number 2 is the lift
class CoCar { int key = 0, no = 0; string parts = "", state = "", open = "-", props = "-"; float hold = 0.f; bool seen = false; array<float> vals; }      // what the others know about it. no: how often the host has spoken about its parts
dictionary friendCar;                         // a player's number -> the key of the one he uses

Ride@ rideOf(int key) { for (uint i = 0; i < fleet.length(); i++) if (fleet[i].key == key) return fleet[i]; return null; }
Rig@ rigOfKey(int key) { if (key == rigKey) return rig; Ride@ q = rideOf(key); return @q == null ? null : q.r; }
BeamClass@ carOf(int key) { Rig@ r = rigOfKey(key); return @r == null || r.id < 0 ? null : actorById(r.id); }
int keyOf(Rig@ r) { if (r is rig) return rigKey; for (uint i = 0; i < fleet.length(); i++) if (fleet[i].r is r) return fleet[i].key; return 0; }
int newKey() { int k = 3 + game.coopMe() % 60 * 1000; while (k == rigKey || @rideOf(k) != null) k++; return k; }
string propsOf(int key) { if (key == rigKey) return propsText(rig); Ride@ q = rideOf(key); return @q == null ? "-" : q.id >= 0 ? propsText(q.r) : q.props == "" ? "-" : q.props; }
/// It is another one's, or he sits in it, or he works on it while you are somewhere else
bool friendHas(int key, string whose)
{
    if (whose != mySelf()) return true; if (!coopOn || key == 0) return false; Ride@ q = rideOf(key); BeamClass@ t = carOf(key); vector3 at = @t != null ? t.getVehiclePosition() : @q != null ? q.at : pos;
    int n = game.coopFriends(); for (int i = 0; i < n; i++) { if (game.coopFriendCar(i) == key) return true; int k = 0; if (friendCar.get("" + game.coopFriendId(i), k) && k == key && flat(game.coopFriendAt(i), at) < 15.f && flat(pos, at) > 60.f) return true; } return false;
}
/// The one you worked on last was somebody else's, and he sold it: back to one of your own
void rigSold() { Ride@ b = null; float bd = 1e9f; for (uint i = 0; i < fleet.length(); i++) { float d = flat(fleet[i].at, pos) + (fleet[i].friend == mySelf() ? 0.f : 1e6f); if (d < bd) { bd = d; @b = fleet[i]; } } int i = @b == null ? -1 : parkMine(b); if (i >= 0) dropRide(i); }
/// The others hear that this one is ours now
void tellRide(Ride@ q) { game.coopSend("V" + TB + q.key + TB + rigWords(q.r) + TB + spot(q.at) + TB + num(q.yaw) + TB + num(q.fuel) + TB + (q.friend == "" ? "-" : q.friend) + TB + (q.paid ? "1" : "0")); }
/// Whose, for the list on the phone
string ownerOf(string whose) { if (whose == "") return coopGuest ? game.coopName(0) + "'s" : "Yours"; if (whose == mySelf()) return "Yours"; array<string>@ k = selfOf.getKeys(); for (uint i = 0; i < k.length(); i++) { string s; if (selfOf.get(k[i], s) && s == whose) return game.coopName(parseInt(k[i])) + "'s"; } return "A friend's"; }
/// A place on a vehicle, also when it isn't in the world here
bool carPlace(int key, vector3 l, vector3 &out p, quaternion &out q)
{
    BeamClass@ t = carOf(key); if (@t != null) { p = fromTruck(t, l); q = truckTurn(t); return true; } Ride@ d = rideOf(key); if (@d == null) return false;
    float a = d.yaw * 0.0174533f; vector3 x(cos(a), 0, -sin(a)), y(0, 1, 0), z = cross(x, y); p = d.at + y * (d.r.rideUp() + l.y) + x * l.x + z * l.z; q = quaternion(x, y, z); return true;
}
/// Which of them something lies in, and where. 0: in none
int carAround(vector3 p, vector3 &out l)
{
    for (int i = -1; i < int(fleet.length()); i++) { Rig@ r = i < 0 ? rig : fleet[i].r; if (r.id < 0) continue; BeamClass@ t = actorById(r.id); if (@t == null || p.distance(t.getVehiclePosition()) > 6.f) continue; l = toTruck(t, p); if (abs(l.z) < 1.15f && l.y > 0.05f && l.y < 2.6f && l.x > -2.2f && l.x < 5.5f) return i < 0 ? rigKey : fleet[i].key; } return 0;
}
/// The truck a friend finds when he comes for the first time: old, but it runs. It stands near the host
void truckFor(string self, int no)
{
    if (rigFriend == self) return; for (uint i = 0; i < fleet.length(); i++) if (fleet[i].friend == self) return;
    Rig r; r.preset(0); color c = rgb(TRADE_PAINT[(no * 3 + 1) % TRADE_PAINT.length()]); for (uint i = 0; i < NS; i++) { r.c1[i] = c; r.c2[i] = STOCK2; r.cond[i] = r.kind[i] == "" ? 1.f : 0.78f; r.dirt[i] = 0.25f; } dyeRig(r, TRIM_STOCK); r.odo = 148000.0; r.eKm = r.odo; r.oilLife = 0.8f; r.clutch = 0.8f;
    Ride q; @q.r = r; q.friend = self; q.key = newKey(); q.fuel = 16.f; float yaw = 0.f; array<vector3> row = rowNear(pos, 1, yaw);
    if (row.length() > 0) { q.at = row[0]; q.yaw = yaw; } else { vector3 l, d; float o = game.nearestLane(pos, l, d); if (o < 0.f) l = pos + vector3(8, 0, 0); q.at = l; q.at.y = game.getSurfaceHeight(vector3(l.x, l.y + 3.f, l.z)); q.yaw = o < 0.f ? 0.f : yawOf(d) + 180.f; }
    fleet.insertLast(@q); game.log("[RigIt] a truck for a friend at " + spot(q.at));
}
/// A friend starts out with his own, not with the host's
void takeOwn()
{
    string self = game.coopSelf(); if (rigFriend == self) return;
    int last = db.exists("own_car") ? db.getInt("own_car") : 0; if (@rideOf(last) == null || rideOf(last).friend != self) last = 0;       // the one he drove when he left
    for (uint i = 0; i < fleet.length(); i++) if (fleet[i].friend == self && (last == 0 || fleet[i].key == last)) { Ride@ q = fleet[i]; wake(q); if (q.id < 0) return; BeamClass@ t = actorById(q.id); switchTo(q, true); if (@t != null) { vector3 p = t.getVehiclePosition(); way = vector2(p.x, p.z); hasWay = true; } return; }
}
float atOther = 0.f;
/// Together: the others come and go as you do, and whichever one you stand at is the one you work on
void carsHere(float dt)
{
    if (@me != null) { atOther = 0.f; for (uint i = 0; i < fleet.length(); i++) if (fleet[i].id == me.getInstanceId()) { switchTo(fleet[i]); return; } return; }
    if (game.coopRiding() || job.type != J_NONE || duty || menuId != "" || screen != SCR_NONE || tutStep >= 0) { atOther = 0.f; return; }
    BeamClass@ t = truckHere(); if (@t == null || t.getInstanceId() == truckId) { atOther = 0.f; return; }
    for (uint i = 0; i < fleet.length(); i++) if (fleet[i].id == t.getInstanceId()) { if (saleOf(i) >= 0 || offBody(fleet[i].r, t, pos) > 1.6f) break; atOther += dt; if (atOther > 0.5f) { atOther = 0.f; switchTo(fleet[i], true); } return; } atOther = 0.f;
}
