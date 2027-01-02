// Rig It: the parts computer, the paint shelf, the wash bucket. Included by rigit_game.as.

array<string> SUPPLY = {"pads", "wheel", "wheel_wide", "wheel_33", "wheel_35", "wheel_w", "wheel_a", "wheel_b", "wheel_s", "tire", "tire_33", "tire_wide", "tire_35", "tire_u15", "tire_u15w", "tire_u17", "tire_u17t", "tire_u18", "tire_u18w", "gascan", "oil", "coolant", "atf", "clutch_kit", "air_gauge", "patch", "compressor", "drain_pan", "floor_jack", "jack_stand", "creeper", "straps", "radio", "engine_stand", "wheel_k", "wheel_ka", "wheel_kt", "wheel_ks", "wheel_kb", "wheel_kbc", "wheel_kc", "wheel_kd", "wheel_ke", "tire_k", "tire_k60", "tire_k14", "tire_k14w", "tire_k16", "tire_k16t", "hubcap_15", "hubcap_14", "shop_hoist", "postlift", "generator", "spotlight", "body_puller", "cradle"}; array<int> SUPPLY_COST = {45, 140, 230, 240, 320, 180, 337, 383, 432, 85, 135, 125, 180, 78, 118, 142, 168, 172, 186, 40, 18, 14, 22, 190, 12, 8, 120, 18, 135, 28, 42, 22, 35, 160, 130, 228, 327, 118, 92, 102, 209, 323, 268, 78, 88, 58, 64, 112, 104, 14, 12, 320, 2400, 480, 65, 390, 290};

array<string> PAINT_NAME = {"Barn red", "Signal orange", "Mustard", "Forest green", "Sky blue", "Midnight blue", "Plum", "Chocolate", "Bone white", "Gunmetal", "Black", "Seafoam"};
array<color>  PAINT_COL  = {color(.62f,.10f,.09f,1), color(.90f,.36f,.06f,1), color(.84f,.62f,.10f,1), color(.09f,.30f,.15f,1), color(.30f,.55f,.78f,1), color(.07f,.12f,.32f,1),
                            color(.34f,.10f,.32f,1), color(.25f,.14f,.08f,1), color(.90f,.88f,.80f,1), color(.27f,.29f,.32f,1), color(.05f,.05f,.06f,1), color(.45f,.75f,.65f,1)};
const float PAINT_COST = 60.f;

int kindCost(string k) { int i = PACK_ID.find(k); if (i >= 0) return PACK_COST[i]; i = GEAR.find(k); if (i >= 0) return GEAR_COST[i]; i = SUPPLY.find(k); if (i >= 0) return SUPPLY_COST[i]; if (isRim(k)) { i = rimNo(k); return i < 0 ? 50 : RM_COST[i]; } i = kindOf(k); return i >= 0 ? KD_PRICE[i] : 0; }
/// Goes in a pocket, there is nothing to put on a shelf
bool pocketThing(string k) { return k == "air_gauge" || k == "patch" || GEAR.find(k) >= 0; }
bool toPocket(string k)
{
    if (loopsLeft() > 0 && barFree() < 0) { string h = k == "air_gauge" ? "gauge" : k, s = k == "patch" ? "patch|5" : isGun(k) ? k + "|" + gunHolds(k) + "|" + gunHolds(k) : h; bool has = k.findFirst("ammo_") == 0 || barFind(h) >= 0; for (uint i = 0; i < pack_.length() && !has; i++) has = barHead(pack_[i]) == h; if (!has) { pack_.insertLast(s); return true; } }      // pockets full: into a loop of the tool backpack
    if (GEAR.find(k) >= 0) return gearToPocket(k);
    int b = k == "patch" ? barFind("patch") : -1; if (b >= 0) { bar_[b] = "patch|" + (parseInt(barPart(bar_[b], 1)) + 5); return true; }
    if (k == "air_gauge" && barFind("gauge") >= 0) { bad("You have one already"); return false; } b = barFree(); if (b < 0) { bad("Your pockets are full"); return false; } bar_[b] = k == "patch" ? "patch|5" : "gauge"; return true;
}
string kindName(string k) { if (bikeThing(k)) return bikeThingName(k); int g = PACK_ID.find(k); if (g >= 0) return PACK_NAME[g]; g = GEAR.find(k); return g >= 0 ? GEAR_NAME[g] : isTire(k) ? "Tire, " + sizeName(k) : HC_ITEM.find(k) >= 0 ? HC_NAME[HC_ITEM.find(k)] : k == "air_gauge" ? "Tire pressure gauge" : k == "patch" ? "Tire patches, five" : k == "drain_pan" ? "Drain pan, 15 quarts" : k == "compressor" ? "Portable air compressor" : k == "gascan" ? "Gas can, full" : k == "oil" ? "Engine oil, 5 quarts" : k == "coolant" ? "Coolant, 5 quarts" : k == "atf" ? "Transmission fluid, 5 quarts" : k == "clutch_kit" ? "Clutch kit" : k == "engine_stand" ? "Engine stand" : workKind(k) >= 0 ? WORK_NAME[workKind(k)] : k == "floor_jack" ? "Rolling jack, 3 tons" : k == "jack_stand" ? "Jack stand" : k == "creeper" ? "Creeper, to lie on" : k == "straps" ? "Ratchet straps" : k == "radio" ? "Portable radio" : kindTitle(k); }

// ---- the parts rack: three shelves along the garage wall ----
array<float> SHELF_Y = {0.35f, 1.15f, 1.95f}, SHELF_ROOM = {0.72f, 0.72f, 2.4f}; array<int> SHELF_ORDER = {1, 0, 2};
const float RACK_X0 = -6.35f, RACK_X1 = -0.45f, RACK_Z = 6.2f;
vector3 toGarage(vector3 p) { float a = gYaw * 0.0174533f; vector3 d = p - gLift; return vector3(d.x*cos(a) - d.z*sin(a), d.y, d.x*sin(a) + d.z*cos(a)); }
float spread(ItemClass@ a, vector3 u) { quaternion q = a.getRotation(); vector3 h = a.getHalfSize(); return abs((q * vector3(1,0,0)).dotProduct(u)) * h.x + abs((q * vector3(0,1,0)).dotProduct(u)) * h.y + abs((q * vector3(0,0,1)).dotProduct(u)) * h.z; }
/// Lay a part on the first shelf with room for it: long side along the shelf, tipped flat if it is too tall
void toShelf(ItemClass@ a)
{
    vector3 h = a.getHalfSize(); array<float> s = {h.x * 2.f, h.y * 2.f, h.z * 2.f}; bool tall = s[1] > 0.72f;
    int up = 1; if (tall) up = s[0] <= s[1] && s[0] <= s[2] ? 0 : s[2] <= s[1] ? 2 : 1;
    int lng = up == 0 ? (s[1] >= s[2] ? 1 : 2) : up == 1 ? (s[0] >= s[2] ? 0 : 2) : (s[0] >= s[1] ? 0 : 1), deep = 3 - up - lng;
    vector3 U = (garagePoint(1, 0) - garagePoint(0, 0)).normalisedCopy(), V(0, 1, 0), W = cross(U, V);
    array<vector3> ax(3); ax[lng] = U; ax[up] = V; ax[deep] = W; if (cross(ax[0], ax[1]).dotProduct(ax[2]) < 0.f) ax[deep] = W * -1.f;
    for (uint o = 0; o < 3; o++)
    {
        int k = SHELF_ORDER[o]; if (s[up] > SHELF_ROOM[k]) continue;
        for (float x = RACK_X0 + s[lng] * 0.5f; x <= RACK_X1 - s[lng] * 0.5f + 0.01f || x == RACK_X0 + s[lng] * 0.5f; x += 0.1f)
        {
            bool taken = false;
            for (uint i = 0; i < things.length() && !taken; i++)
            {
                if (things[i].getId() == a.getId()) continue;
                vector3 g = toGarage(things[i].getPosition()); if (abs(g.z - RACK_Z) > 1.2f || g.y < SHELF_Y[k] - 0.02f || g.y > SHELF_Y[k] + SHELF_ROOM[k]) continue;
                taken = abs(g.x - x) < s[lng] * 0.5f + spread(things[i], U) + 0.03f;
            }
            if (taken) continue;
            a.carryTo(garagePoint(x, RACK_Z - (s[deep] > 1.f ? (s[deep] - 1.f) * 0.5f : 0.f), SHELF_Y[k] + s[up] * 0.5f + 0.004f), quaternion(ax[0], ax[1], ax[2])); return;
        }
    }
    a.carryTo(garagePoint(-3.4f, 4.4f, h.y + 0.02f), yawQ(gYaw));       // rack full: in front of it
}

float sellValue(Item@ it) { if ((it.kind == "engine_stand" || it.kind == CRADLE) && @it.eng != null) return 0.f; if (@it.eng != null) return engineCost(it.eng) * 0.45f; int c = kindCost(it.kind); return it.kind == "gascan" ? 10.f : float(c) * 0.45f * it.cond; }
bool onFloor(string k) { return heavyKind(k) || k == "engine_stand" || k == MYHOIST || k == POSTLIFT || k == GENNY || k == SPOTLIGHT || k == PULLER || k == CRADLE; }                     // too big for the rack
void offerShop()
{
    if (!shopMine() || flat(pos, gLift) > 24.f) return;
    vector3 at = garagePoint(4.0f, -5.3f), paintAt = garagePoint(-3.6f, -5.3f), wash = garagePoint(13.3f, 6.2f);
    if (flat(pos, at) < (carryId >= 0 && heavyKind(carriedKind()) ? 2.3f : 1.5f) && on(garagePoint(4.0f, -6.42f, 1.05f), 0.62f))
    {
        ItemClass@ c = carried();
        if (@c != null) { float v = sellValue(info(c)); if (v >= 0.5f) offer("sell", "Sell the " + itemTitle(info(c).kind) + " for " + cash(v), 0.05f, 1.2f); }
        else offer("shop", "Use the parts computer", 0.1f);
    }
    if (carryId < 0 && tool == T_NONE)
    {
        if (flat(pos, paintAt) < 1.7f && (on(garagePoint(-4.2f, -6.45f, 1.1f), 0.75f) || on(garagePoint(-3.0f, -6.45f, 1.1f), 0.75f))) offer("paint", "Pick a spray paint", 0.2f);
        if (flat(pos, wash) < 1.6f && barFind("brush") < 0 && barFree() >= 0 && (on(garagePoint(13.0f, 7.1f, 0.6f), 0.55f) || on(garagePoint(13.57f, 7.07f, 0.2f), 0.40f))) offer("brush", "Take the scrub brush", 0.2f);
    }
}
/// What a frame has room for, in words
string room(int n) { return n == 0 ? "single cab with a short bed, or a two-door SUV" : n == 1 ? "single cab with a long bed, or extended with a short one" : n == 2 ? "crew cab with a short bed, extended with a long one, a four-door SUV or a van" : "crew cab with a long bed, extended with an extra long one, the long SUV or a long van"; }
string fitNote(uint k)
{
    bool cab = KD_FIT[k][0] == S_CAB; if (!cab && closedBody(rig.kind[S_CAB])) return "  (your " + bodyWord(rig.kind[S_CAB]) + " takes the whole frame)";
    if (cab && closedBody(KD_ID[k])) return KD_UNITS[k] != rig.frame ? "  (needs the " + lower(FRAME_TITLE[KD_UNITS[k]]) + " frame)" : rig.has(S_BED) ? "  (the bed has to come off first)" : "";
    int other = KD_FIT[k][0] == S_CAB ? units(rig.kind[S_BED]) : units(rig.kind[S_CAB]); int u = KD_UNITS[k] + other;
    return u <= rig.frame ? "" : u < 4 ? "  (needs the " + lower(FRAME_TITLE[u]) + " frame)" : "  (too much for any frame with your " + (KD_FIT[k][0] == S_CAB ? "bed" : "cab") + ")";
}
float frameCost(int n) { return 500.f + 300.f * abs(n - rig.frame); }
string upper(string s) { string o = ""; for (uint i = 0; i < s.length(); i++) { uint8 c = s[i]; if (c >= 97 && c <= 122) c -= 32; string ch = " "; ch[0] = c; o += ch; } return o; }
void openPaint()
{
    openMenu("paint", "SPRAY PAINT"); menuNote = "One can does the whole body. Dirt shows through, so wash it first.";
    for (uint i = 0; i < PAINT_NAME.length(); i++) menuLine(PAINT_NAME[i], cash(PAINT_COST));
}
bool shopAction(string id)
{
    if (id == "shop") { menuPinned = false; openComputer(); }
    else if (id == "paint") openPaint();
    else if (id == "brush") { int i = barFree(); if (i >= 0) { bar_[i] = "brush"; useBar(i); play("pick", pos); saveSoon(); } }
    else if (id == "sell")
    {
        ItemClass@ c = carried(); if (@c == null) return true;
        string t = itemTitle(info(c).kind); float v = sellValue(info(c)); destroyCarried(); earn(v, "sold the " + t);
    }
    else return false;
    return true;
}
array<vector3> FLOOR_SPOT = {vector3(6.6f, 0.02f, 4.2f), vector3(-5.6f, 0.02f, -4.1f), vector3(3.4f, 0.02f, 4.0f), vector3(6.9f, 0.02f, -4.6f)};
/// A place on the shop floor with nothing on it, -1 if there is none
int freeSpot() { if (!shopMine()) return -1; for (uint i = 0; i < FLOOR_SPOT.length(); i++) { vector3 w = garagePoint(FLOOR_SPOT[i].x, FLOOR_SPOT[i].z); bool free = true; for (uint j = 0; j < things.length() && free; j++) free = flat(things[j].getPosition(), w) >= 1.9f; if (free) return i; } return -1; }
bool deliver(string k, bool primer = true)
{
    if (phoneShop && !phoneDrop) { phoneOrder(k); return true; }
    if (pocketThing(k)) return toPocket(k);
    if (!phoneDrop && (!shopMine() || flat(pos, gLift) > 14.f)) return deliverHome(k); if (!shopMine()) return false;
    vector3 at;
    if (onFloor(k))
    {
        int free = freeSpot();
        if (free < 0) { bad("No room on the shop floor. Sell or move something first"); return false; }
        at = garagePoint(FLOOR_SPOT[free].x, FLOOR_SPOT[free].z, 0.02f);
    }
    else at = garagePoint(-3.4f, 4.4f, 0.02f);
    ItemClass@ a = spawnItem(k, at, gYaw); if (@a == null) { bad("Out of stock"); return false; }
    if (!onFloor(k)) toShelf(a);
    dressNew(a, k);
    return true;
}
void takeSpray(int n) { pocketSpray(n); }
void shopChoice(int n)
{
    if (menuId == "paint")
    {
        if (!spend(PAINT_COST, "paint")) return;
        closeMenu(); takeSpray(n);
    }
}
