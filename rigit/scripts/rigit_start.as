// Rig It: where a new game begins, the shops you can buy later, and which of your places is the nearest. Included by rigit_game.as.
//
// A new game begins in one of six towns with a small garage of your own (HK_GARAGE, rigit_homes.as): room for one truck, a cot, a parts computer. The big
// garages with the two-post lift are shops: one in each of those towns, all for sale. Whoever began before 0.5.2 owns the one in Redfield.
// gLift and gYaw are always those of the shop nearest to you, so everything that stands in a shop is where garagePoint() says, whichever shop it is.
#include "rigit_shops_at.as"       // written by tools/world/shops.py

const int SHOP_PRICE = 16500; const array<float> SHOP_COST = {0.85f, 1.55f, 1.30f, 1.0f, 0.95f, 1.05f, 1.40f, 1.10f, 1.25f, 0.95f, 0.90f, 0.85f, 0.90f, 0.95f};
class Shop { vector3 at; float yaw = 0.f; string town; int price = 0; bool mine = false, built = false; string by; array<string> store; }
array<Shop@> shops; int shopAt = 0; float shopTick = 0.f;
void listShops()
{
    shops.resize(0); shopAt = 0; if (!story) return;
    for (uint i = 0; i < SHOP_AT.length(); i++) { Shop s; s.at = SHOP_AT[i]; s.yaw = SHOP_YAW[i]; s.town = SHOP_TOWN[i]; s.price = int(SHOP_PRICE * SHOP_COST[i] / 100.f + 0.5f) * 100; shops.insertLast(@s); }
}
/// Is the shop near you yours? On the test level it is everybody's
bool shopMine() { return !story || (shopAt < int(shops.length()) && shops[shopAt].mine); }
/// What is in the steel cabinet of the shop near you
array<string>@ shopStore() { return !story || shopAt == 0 || shopAt >= int(shops.length()) ? homeStore : shops[shopAt].store; }
int nearShop(vector3 p) { int b = 0; float bd = 1e9f; for (uint i = 0; i < shops.length(); i++) { float d = flat(shops[i].at, p); if (d < bd) { bd = d; b = i; } } return b; }
void useShop(int n)
{
    if (n < 0 || n >= int(shops.length())) return; if (n != shopAt) { BeamClass@ l = theLift(); if (@l != null && liftGoing != 0) runLift(l, 0); } shopAt = n; gLift = shops[n].at; gYaw = shops[n].yaw; liftId = -1; liftGoing = 0; if (lampA < 0) return;
    game.aimLamp(lampA, garagePoint(-4.5f, 0, 4.2f), vector3(0, 0, 0)); game.aimLamp(lampB, garagePoint(4.5f, 0, 4.2f), vector3(0, 0, 0)); game.aimLamp(lampYard, garagePoint(11.5f, 0, 5.2f), vector3(0, 0, 0)); shopK = yardK = -1.f;
}
/// The door is down and the sign is out while it isn't yours
void showShop(int n)
{
    Shop@ s = shops[n]; string id = "shop_shut_" + n; if (!s.built) { if (s.mine) return; s.built = true; game.placeObject("rigit_garage_shut", id, s.at - vector3(0, 0.02f, 0), s.yaw); } game.setObjectState(id, !s.mine, !s.mine);
}
string shopName(int n) { return "shop in " + shops[n].town; }

// ---------------------------------------------------------------- places of yours with room for a truck
/// The nearest one: where the tow truck leaves a truck, which way it stands, and where the taxi lets you out
bool nearBase(vector3 from, vector3 &out park, float &out yaw, vector3 &out stand, string &out name)
{
    float bd = 1e9f; if (!story) { park = garagePoint(18.4f, 0); yaw = gYaw; stand = garagePoint(13, 4); name = "garage"; return true; }
    for (uint i = 0; i < shops.length(); i++) { Shop@ s = shops[i]; float d = flat(s.at, from); if (!s.mine || d >= bd) continue; bd = d; park = s.at + yawV(s.yaw, i == 0 ? 18.4f : 14.6f, 0.f); yaw = s.yaw; stand = s.at + yawV(s.yaw, 12.f, 4.f); name = shopName(i); }
    for (uint i = 0; i < homes.length(); i++) { Place@ a = homes[i]; float d = flat(a.at, from); if (!a.mine || a.annex || HK_ROLLS[a.kind] == 0 || d >= bd) continue; vector3 r = a.roll(0); bd = d; park = a.p(r.x + 5.6f, r.z); yaw = a.yaw; stand = a.p(r.x + 2.6f, r.z + (r.z > 1.f ? -2.8f : 2.8f)); name = a.name(); } return bd < 1e8f;
}
vector3 basePark(vector3 from) { vector3 p, s; float y; string n; return nearBase(from, p, y, s, n) ? p : from; }
vector3 baseStand(vector3 from) { vector3 p, s; float y; string n; return nearBase(from, p, y, s, n) ? s : from; }
/// Is this inside one of your garages, shops included?
Place@ garageOver(vector3 p) { for (uint i = 0; i < homes.length(); i++) if (homes[i].mine && garagePart(homes[i], p)) return homes[i]; return null; }
/// Bought on the computer in a small garage: on its shelf, or on the floor if it is too big for that
bool deliverHome(string k)
{
    vector3 half(0.4f, 0.3f, 0.4f); if (heavyKind(k)) half = vector3(0.8f, 0.6f, 1.0f); vector3 at; float yaw; string where_; if (!nearestFloor(pos, half, at, yaw, where_)) { bad("No room in the garage. Sell or move something first"); return false; }
    ItemClass@ a = spawnItem(k, at, yaw); if (@a == null) { bad("Out of stock"); return false; } dressNew(a, k); Place@ h = garageOver(pos); vector3 z = a.getHalfSize(); if (@h == null || h.kind != HK_GARAGE || onFloor(k) || max(z.x, z.z) > 0.42f || isRolled(k)) return true;
    for (int b = 1; b >= 0; b--) for (float x = -3.0f; x > -6.7f; x -= 0.6f)
    {
        vector3 w = h.p(x, 3.12f, 0.35f + 0.95f * b + z.y + 0.006f); if (z.y * 2.f > 0.85f) continue; bool free = true; for (uint i = 0; i < things.length() && free; i++) { if (things[i].getId() == a.getId()) continue; vector3 q = things[i].getPosition(), o = things[i].getHalfSize(); if (abs(q.y - w.y) < 0.55f && flat(q, w) < max(z.x, z.z) + max(o.x, o.z)) free = false; }
        if (free) { a.carryTo(w, yawQ(h.yaw)); return true; }
    }
    return true;
}
void dressNew(ItemClass@ a, string k)
{
    if (insideKind(k)) paintItem(a, coverOf(k, rig.trim), secondOf(k, rig.trim), 0.f);                   // new seats come in your truck's color
    else if (kindOf(k) >= 0) paintItem(a, isWheel(k) ? STOCK1 : PRIMER, isWheel(k) ? STOCK2 : PRIMER, 0.f);
}

// ---------------------------------------------------------------- where it begins
// The small garage of each town (rigit_lots.as names them town/kind/number), in the order of the page in the menu
const array<string> START_TOWN = {"Redfield", "Ashburn", "Westfield", "Millbrook", "Elk Ridge", "Seabright"}, START_ID = {"Redfield/garage/0", "Ashburn/garage/1", "Westfield/garage/0", "Millbrook/garage/0", "Elk Ridge/garage/0", "Seabright/garage/0"};
Place@ startHome = null; const vector3 START_AT(-2.25f, 0.02f, 0.30f);      // where the front axle stands in it: nose to the door
Place@ homeOf(string id) { for (uint i = 0; i < homes.length(); i++) if (homes[i].id == id) return homes[i]; return null; }
/// A new game: the garage is yours, and the depot down the road is where the work is
void pickStart()
{
    CVarClass@ c = console.cVarFind("rigit_start"); int n = @c == null ? 0 : START_TOWN.find(c.getStr()); if (n < 0) n = 0; Place@ a = homeOf(START_ID[n]); if (@a == null) @a = homeOf(START_ID[0]);
    @startHome = a; a.mine = true; a.price = 0; buildHome(a); furnish(a); showHome(a); REDFIELD = nearDepot(a.at); useShop(nearShop(a.at)); game.log("[RigIt] a new game in " + a.town);
}
vector3 startAt() { return startHome.p(START_AT.x, START_AT.z, START_AT.y); }
float startYaw() { return startHome.yaw + 180.f; }
/// What lies and stands in it when you walk in: a wheel off, the truck on a jack that has sunk over the years
void fillStart(BeamClass@ t)
{
    Place@ a = startHome; game.setPersonPosition(a.p(-0.75f, -2.0f, 0.05f)); vector3 l = a.p(-8.8f, -0.8f) - a.p(-0.75f, -2.0f); game.setPersonRotation(radian(atan2(l.z, l.x)));
    ItemClass@ w = spawnItem("wheel", a.p(-7.7f, 1.55f, 0.1f), a.yaw + 90, 0.5f); if (@w != null) { paintItem(w, STOCK1, STOCK2, 0.7f); w.carryTo(a.p(-7.7f, 1.55f, 0.16f), quaternion(radian(1.5708f), vector3(0, 0, 1))); }
    spawnItem("gascan", a.p(-7.9f, -1.35f, 0.06f), a.yaw); spawnItem("drain_pan", a.p(-4.3f, -2.75f, 0.06f), a.yaw); spawnItem("jack_stand", a.p(-2.6f, 2.2f, 0.04f), a.yaw); spawnItem("jack_stand", a.p(-2.1f, 2.2f, 0.04f), a.yaw);
    startJack(t);
}
/// The rolling jack under the left side of the frame, where the wheel is missing
void startJack(BeamClass@ t)
{
    float top = 0.36f; vector3 at = padAt(t, true, 2); float more = floorUnder(at + vector3(0, 0.3f, 0)) + top - at.y; if (more > 0.f && more < 0.9f) t.carryTo(t.getVehiclePosition() + vector3(0, more + 0.01f, 0), yawQ(startYaw())); setPropUnder(rig, t, true, 2, top);
}
Prop@ startProp() { return propAt(rig, true, 2); }

/// Which are yours and what is in their cabinets: for the save, and for the friends in co-op (saveHouse and loadHouse go through here)
void shareShops(LocalStorageClass@ d)
{
    string m = ""; for (uint i = 0; i < shops.length(); i++) if (shops[i].mine) { m += (m == "" ? "" : ",") + shops[i].town; if (i == 0) continue; string k = "shops_" + i + "_"; d.setInt(k + "n", shops[i].store.length()); for (uint j = 0; j < shops[i].store.length(); j++) d.setString(k + j, shops[i].store[j]); } d.setString("shops_mine", m == "" ? "-" : m); m = ""; for (uint i = 0; i < shops.length(); i++) if (shops[i].mine && shops[i].by != "") m += (m == "" ? "" : ",") + shops[i].town + "=" + shops[i].by; d.setString("shops_by", m == "" ? "-" : m);
}
void takeShops(LocalStorageClass@ d)
{
    if (!d.exists("shops_mine")) return; array<string>@ f = d.getString("shops_mine").split(","), w = d.exists("shops_by") ? d.getString("shops_by").split(",") : array<string>();
    for (uint i = 0; i < shops.length(); i++) shops[i].by = ""; for (uint j = 0; j < w.length(); j++) { int q = w[j].findFirst("="); if (q > 0) for (uint i = 0; i < shops.length(); i++) if (shops[i].town == w[j].substr(0, q)) shops[i].by = w[j].substr(q + 1); }
    for (uint i = 0; i < shops.length(); i++) { if (f.find(shops[i].town) < 0) continue; if (!shops[i].mine) { shops[i].mine = true; showShop(i); shopK = -1.f; plP.resize(0); } if (i == 0) continue; string k = "shops_" + i + "_"; shops[i].store.resize(0); int n = d.exists(k + "n") ? d.getInt(k + "n") : 0; for (int j = 0; j < n && j < STORE_N; j++) shops[i].store.insertLast(d.getString(k + j)); }
}

// ---------------------------------------------------------------- shops for sale
class Shops : Feature
{
    Shops() { id = "shops"; }
    void begin() override { shopTick = 0.f; }
    void leave() override { for (uint i = 0; i < shops.length(); i++) { shops[i].mine = shops[i].built = false; shops[i].by = ""; shops[i].store.resize(0); } shopTick = 0.f; @startHome = null; }
    void frame(float dt) override
    {
        shopTick -= dt; if (shopTick > 0.f || shops.length() == 0) return; shopTick = 0.5f; int n = nearShop(pos); if (n != shopAt && flat(shops[n].at, pos) < flat(gLift, pos) - 60.f) useShop(n);
        if (!shops[shopAt].built && !shops[shopAt].mine && flat(gLift, pos) < 420.f) showShop(shopAt);
    }
    vector3 signAt() { return garagePoint(12.4f, -4.3f, 1.25f); }
    void offers(BeamClass@ t) override
    {
        if (@me != null || shopMine() || carryId >= 0 || shops.length() == 0) return; if (flat(pos, signAt()) > 2.6f || !on(signAt(), 0.75f)) return; Shop@ s = shops[shopAt];
        offer("shops:buy", "Buy the " + shopName(shopAt) + ", " + cash(s.price), 0.4f, 1.2f); sideHint = money < s.price ? "You have " + cash(money) : "Two-post lift, hoist, compressor, workbench, parts rack, paint shelf, job board, a bed";
    }
    void action(string what, BeamClass@ t) override
    {
        if (what != "buy" || shopMine()) return; Shop@ s = shops[shopAt]; if (coopGuest) { if (money < s.price) bad("That's " + cash(s.price) + ". You have " + cash(money)); else askToBuy("shop", s.town, false, s.price); return; } if (!spend(s.price, "the " + shopName(shopAt))) return;
        s.mine = true; s.by = mySelf(); showShop(shopAt); shopK = -1.f; plP.resize(0); play("cash"); playFor("garage_door", 2.6f, garagePoint(9.f, 0, 2.f)); saveSoon(); good("The " + shopName(shopAt) + " is yours. The lift too");
    }
    void save(LocalStorageClass@ d) override
    {
        shareShops(d); d.setString("shops_from", DEPOT_TOWN[REDFIELD]); d.setString("shops_start", @startHome == null ? "-" : startHome.id);
    }
    void load(LocalStorageClass@ d) override
    {
        leave(); if (shops.length() == 0) return; if (!d.exists("shops_mine")) { shops[0].mine = true; return; }                          // from before there was a choice: the one in Redfield is yours
        takeShops(d);
        int q = DEPOT_TOWN.find(d.getString("shops_from")); if (q >= 0) REDFIELD = q; string s = d.getString("shops_start"); if (s != "-") @startHome = homeOf(s);
    }
}
