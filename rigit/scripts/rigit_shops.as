// Rig It: walk-in places with something to do in them: Torque Barn, the Blue Heron Diner, the shops of the gas stations, the sheriff's office.
// Included by rigit_game.as. The buildings: tools/build_shops.py. Corner Supply and the clothes store are in rigit_homes.as.

const array<string> MART = {"gascan", "oil", "coolant", "atf", "drain_pan", "patch", "air_gauge", "pads", "straps", "floor_jack", "jack_stand"};
const float MART_BACK = 6.f;                                            // where the front wall of the shop is, in the frame of the station (world/arch.py)
const array<string> FOOD = {"Coffee", "Cheeseburger and fries", "Apple pie", "Beef jerky"}; const array<int> FOOD_COST = {2, 8, 4, 3};
float wired = 0.f, fed = 0.f, tipWait = 0.f; int tipPath = -1;          // seconds left of the coffee and of the meal; whose work pays a quarter extra
float quick() { return wired > 0.f ? 0.72f : 1.f; }                      // quicker hands: how long parts take to come off and go on
float tipOf(int type) { return tipPath >= 0 && pathOf(type) == tipPath ? 1.25f : 1.f; }
void shopsFrame(float dt)
{
    if (tipWait > 0.f) tipWait -= dt; if (wired > 0.f) { wired -= dt; if (wired <= 0.f) say("The coffee is wearing off"); }
    bool was = fed > 0.f; if (was) { fed -= dt; if (fed <= 0.f) say("Lunch is wearing off"); } game.setPersonPace(fed > 0.f ? 1.18f : 1.f);
}
void eat(int n)
{
    if (!spend(FOOD_COST[n], lower(FOOD[n]))) return; closeMenu(); play("pick", pos);
    if (n == 0) { wired = 600.f; good("Coffee. Quick hands: parts come off and go on faster for ten minutes"); }
    else { float t = n == 1 ? 900.f : n == 2 ? 420.f : 240.f; if (t > fed) fed = t; good(FOOD[n] + ". You run faster for " + int(t / 60.f) + " minutes"); }
}

// ---- the diner ----
const array<string> TIP_SAY = {"The depots can't find drivers this week. Next load you haul pays a quarter extra. Say Darlene sent you.", "Somebody big is in town and every cab is taken. Your next fare pays a quarter extra, hon.", "Two wreckers broke down on 95. Your next tow pays a quarter extra.", "The quarry is in a hurry with that nasty stuff. Next hazard load pays a quarter extra. Don't tell your mother.", "The sheriff is short on deputies. Your next law job pays a quarter extra."};
void openDiner(Place@ a)
{
    @counterOf = a; openMenu("diner", upper(HK_NAME[a.kind])); menuNote = "Darlene: \"Sit anywhere, hon. Truckers get the good coffee.\"";
    for (int i = 0; i < 3; i++) menuLine(FOOD[i], cash(FOOD_COST[i])); menuLine("\"Heard anything?\"", "free");
}
void dinerChoice(int n)
{
    if (n < 0 || n > 3) { closeMenu(); return; } if (n < 3) { eat(n); return; } closeMenu();
    if (tutStep >= 0) { say("Darlene: \"Get your feet under you first, hon. Then come back.\"", 5.f); return; }
    if (tipPath >= 0) { say("Darlene: \"I already told you! " + TIP_SAY[tipPath] + "\"", 7.f); return; } if (tipWait > 0.f) { say("Darlene: \"Nothing new since the last time. Try the pie.\"", 5.f); return; }
    array<int> can = {0, 0, 1}; if (jobsDone() >= 3) { can.insertLast(2); can.insertLast(4); } if (jobsDone() >= 6) can.insertLast(3);
    tipPath = can[int(chance() * can.length()) % int(can.length())]; tipWait = 1500.f; boardSeed = -3; say("Darlene: \"" + TIP_SAY[tipPath] + "\"", 8.f); play("cash", pos, 0.4f); saveSoon();
}

// ---- the shop of a gas station ----
void openMart(Place@ a)
{
    @counterOf = a; onCounter.resize(0); openMenu("mart", "GAS STATION SHOP"); menuNote = "Pumps are outside. Coffee is fresh, the jerky is not.";
    if (truckAtShop(pos)) { onCounter.insertLast("repairs"); menuLine("Repairs on your truck", "parts + labor"); }
    onCounter.insertLast("food0"); menuLine(FOOD[0], cash(FOOD_COST[0])); onCounter.insertLast("food3"); menuLine(FOOD[3], cash(FOOD_COST[3]));
    for (uint i = 0; i < MART.length(); i++) { onCounter.insertLast(MART[i]); menuLine(kindName(MART[i]), cash(kindCost(MART[i]))); }
}
void martChoice(int n) { if (n < 0 || n >= int(onCounter.length())) { closeMenu(); return; } if (onCounter[n] == "repairs") { openRepairs(); return; } if (onCounter[n].findFirst("food") == 0) { eat(parseInt(onCounter[n].substr(4))); return; } counterChoice(n); }

// ---- the sheriff's desk: law work only ----
void openSheriff(Place@ a)
{
    if (tutStep >= 0) { say("Deputy: \"New in town? Get yourself some work first.\"", 4.f); return; } int depot = nearDepot(pos);
    if (boardAt != 1000 + depot || boardSeed != jobsDone())
    {
        boardAt = 1000 + depot; boardSeed = jobsDone(); board.resize(0); array<int> kinds = {J_REPO, J_CLEAR, J_BOUNTY, J_REPO, J_BOUNTY}; if (jobsDone() < 3) { kinds.resize(2); }
        for (uint i = 0; i < kinds.length(); i++) { Job@ j = makeJob(kinds[i], depot); if (j.type != J_NONE) board.insertLast(j); }
    }
    showBoard("SHERIFF'S OFFICE   " + (@a == null ? DEPOT_TOWN[depot] : a.town)); if (job.type == J_NONE && jobsDone() < 4) menuNote = "Deputy: \"Bring in a few jobs first, then we talk about bail jumpers.\"";
}

// ---- Torque Barn: their own page on the counter's screen. A little cheaper than delivered, and it's put outside, next to your truck ----
int inStore = -1; Place@ storeOf = null; int storeSpot = 0;
void openStoreAt(Place@ a, int s) { initComputer(); openScreen(SCR_SHOP); inStore = s; @storeOf = a; goSite(s); }
float storeCut() { return inStore >= 0 ? 0.92f : 1.f; }
bool handOver(string k)
{
    if (pocketThing(k)) return toPocket(k); vector3 o = HK_OUT[storeOf.kind]; vector3 at = o; bool free = false;
    for (int n = 0; n < 8 && !free; n++)
    {
        int q = (storeSpot + n) % 8; at = storeOf.p(o.x + float(q / 4) * 1.9f, o.z + float(q % 4) * 1.7f, 0.05f); free = true; for (uint i = 0; i < things.length(); i++) if (flat(things[i].getPosition(), at) < 0.9f) free = false;
        array<BeamClass@>@ v = game.getAllTrucks(); for (uint i = 0; i < v.length() && free; i++) if (hasFrame(v[i])) { vector3 l = toTruck(v[i], at); if (l.x > -1.2f && l.x < 6.5f && abs(l.z) < 1.6f) free = false; } if (free) storeSpot = q + 1;
    }
    if (!free) { bad("There's no room left out front. Load something first"); return false; }
    ItemClass@ a = spawnItem(k, at, storeOf.yaw + 90.f); if (@a == null) { bad("Out of stock"); return false; }
    if (insideKind(k)) paintItem(a, coverOf(k, rig.trim), secondOf(k, rig.trim), 0.f); else if (kindOf(k) >= 0) paintItem(a, isWheel(k) ? STOCK1 : PRIMER, isWheel(k) ? STOCK2 : PRIMER, 0.f); return true;
}

// ---- what you can do in them ----
void offerShops(Place@ a, int i)
{
    if (!some(HK_COUNTER[a.kind]) || flat(pos, a.p(HK_COUNTER[a.kind])) > 1.7f || !facing(a.p(HK_TILL[a.kind]), 0.3f)) return; string h = "home:" + i + ":";
    if (a.kind == HK_BARN) offer(h + "barn", "Order parts", 0.2f); else if (a.kind == HK_DINER) offer(h + "diner", "Talk to Darlene", 0.2f); else if (a.kind == HK_MART) offer(h + "mart", "See what they have", 0.2f); else if (a.kind == HK_SHERIFF) offer(h + "sheriff", "Ask the deputy for work", 0.2f);
}
bool shopsAction(Place@ a, string w)
{
    if (w == "barn") openStoreAt(a, 2); else if (w == "diner") openDiner(a); else if (w == "mart") openMart(a); else if (w == "sheriff") openSheriff(a); else return false; return true;
}
/// Who works there, "" = anyone
string clerkLook(int kind)
{
    array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0;
    if (kind == HK_SHERIFF) { k[LK_SKIN] = 1; k[LK_HAIR] = 1; k[LK_BEARD] = 5; k[LK_TOP] = 4; k[LK_TOPC] = 11; k[LK_LEGSC] = 3; k[LK_SHOESC] = 10; k[LK_HAT] = 6; k[LK_HATC] = 11; return lookText(k); }
    if (kind == HK_DINER) { k[LK_TYPE] = 1; k[LK_SKIN] = 1; k[LK_HAIR] = 9; k[LK_HAIRC] = 4; k[LK_TOP] = 0; k[LK_TOPC] = 5; k[LK_LEGSC] = 6; k[LK_SHOESC] = 13; return lookText(k); }
    if (kind == HK_BARN) { k[LK_SKIN] = 3; k[LK_HAIR] = 2; k[LK_BEARD] = 3; k[LK_TOP] = 9; k[LK_TOPC] = 2; k[LK_LEGSC] = 6; k[LK_SHOESC] = 10; k[LK_HAT] = 1; k[LK_HATC] = 2; return lookText(k); }
    return "";
}
/// The gas stations have no plot of their own in the list: their shop stands behind the pumps
void listMarts() { for (uint i = 0; i < GAS_STATIONS.length(); i++) addHome(HK_MART, GAS_STATIONS[i] + yawV(GAS_YAW[i], 0.f, MART_BACK) + vector3(0, 0.14f, 0), GAS_YAW[i] + 90.f, stationName(i), 0, ""); }
