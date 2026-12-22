// Rig It: the parts computer, the paint shelf, the wash bucket. Included by rigit_game.as.

array<string> SUPPLY = {"pads", "wheel", "gascan"}; array<int> SUPPLY_COST = {45, 140, 40};
array<int> shopRows; int shopGroup = -1;          // what the lines of the open menu stand for

array<string> PAINT_NAME = {"Barn red", "Signal orange", "Mustard", "Forest green", "Sky blue", "Midnight blue", "Plum", "Chocolate", "Bone white", "Gunmetal", "Black", "Seafoam"};
array<color>  PAINT_COL  = {color(.62f,.10f,.09f,1), color(.90f,.36f,.06f,1), color(.84f,.62f,.10f,1), color(.09f,.30f,.15f,1), color(.30f,.55f,.78f,1), color(.07f,.12f,.32f,1),
                            color(.34f,.10f,.32f,1), color(.25f,.14f,.08f,1), color(.90f,.88f,.80f,1), color(.27f,.29f,.32f,1), color(.05f,.05f,.06f,1), color(.45f,.75f,.65f,1)};
const float PAINT_COST = 60.f;

int kindCost(string k) { int i = SUPPLY.find(k); if (i >= 0) return SUPPLY_COST[i]; i = kindOf(k); return i >= 0 ? KD_PRICE[i] : 0; }
string kindName(string k) { return k == "gascan" ? "Gas can, full" : kindTitle(k); }

// ---- the parts rack: three shelves along the garage wall ----
array<float> SHELF_Y = {0.35f, 1.15f, 1.95f}, SHELF_ROOM = {0.72f, 0.72f, 2.4f}; array<int> SHELF_ORDER = {1, 0, 2};
const float RACK_X0 = -6.35f, RACK_X1 = -0.45f, RACK_Z = 7.5f;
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
    a.carryTo(garagePoint(-3.4f, 5.6f, h.y + 0.02f), yawQ(gYaw));       // rack full: in front of it
}

float sellValue(Item@ it) { int c = kindCost(it.kind); return it.kind == "gascan" ? 10.f : float(c) * 0.45f * it.cond; }
void offerShop()
{
    vector3 at = garagePoint(4.0f, -6.6f), paintAt = garagePoint(-3.6f, -6.6f), wash = garagePoint(13.3f, 6.2f);
    if (flat(pos, at) < (carryId >= 0 && heavyKind(carriedKind()) ? 2.3f : 1.5f))
    {
        ItemClass@ c = carried();
        if (@c != null) { float v = sellValue(info(c)); if (v >= 0.5f) offer("sell", "Sell the " + itemTitle(info(c).kind) + " for " + cash(v), 0.05f, 1.2f); }
        else offer("shop", "Order parts", 0.1f);
    }
    if (carryId < 0 && tool == T_NONE)
    {
        if (flat(pos, paintAt) < 1.7f) offer("paint", "Pick a spray paint", 0.2f);
        if (flat(pos, wash) < 1.6f) offer("brush", "Take the scrub brush", 0.2f);
    }
}
void openShop()
{
    openMenu("shop", "PARTS & SUPPLIES"); shopGroup = -1; menuNote = "Orders land by the parts rack across the shop, the big ones on the floor by the door. Bring used parts here to sell them.";
    menuLine("Supplies and wear parts"); for (uint i = 0; i < GROUPS.length() - 1; i++) menuLine(GROUPS[i]);
    menuLine("A new frame under the truck", FRAME_TITLE[rig.frame] + " now");
}
void openGroup(int g)
{
    openMenu("shop", g < 0 ? "SUPPLIES" : g < int(GROUPS.length()) ? upper(GROUPS[g]) : "FRAMES"); shopGroup = g; shopRows.resize(0); menuSel = 0; menuNote = "";
    if (g == -2) { for (uint i = 0; i < SUPPLY.length(); i++) { shopRows.insertLast(i); menuLine(kindName(SUPPLY[i]), cash(SUPPLY_COST[i])); } return; }
    if (g == int(GROUPS.length()))
    {
        menuNote = "The crew lifts everything off, swaps the rails and puts it all back. A longer frame has room for a bigger cab or a longer bed.";
        for (int n = 0; n < 4; n++) { shopRows.insertLast(n); menuLine(FRAME_TITLE[n] + ": " + room(n), n == rig.frame ? "fitted" : cash(frameCost(n))); }
        return;
    }
    if (g <= 1) menuNote = "Cab and bed share the frame. Yours is " + lower(FRAME_TITLE[rig.frame]) + ": " + room(rig.frame) + ".";
    for (uint i = 0; i < KD_ID.length(); i++) if (KD_GROUP[i] == g) { shopRows.insertLast(i); int u = KD_UNITS[i]; menuLine(KD_TITLE[i] + (g <= 1 && KD_PRICE[i] > 200 && KD_FIT[i].length() == 1 && (KD_FIT[i][0] == S_CAB || KD_FIT[i][0] == S_BED) ? fitNote(i) : ""), cash(KD_PRICE[i])); }
}
/// What a frame has room for, in words
string room(int n) { return n == 0 ? "single cab with a short bed" : n == 1 ? "single cab with a long bed, or extended with a short one" : n == 2 ? "crew cab with a short bed, extended with a long one, or single with an extra long one" : "crew cab with a long bed, or extended with an extra long one"; }
string fitNote(uint k)
{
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
    if (id == "shop") openShop();
    else if (id == "paint") openPaint();
    else if (id == "brush") { tool = T_BRUSH; say("Hold E beside the truck to scrub it"); }
    else if (id == "sell")
    {
        ItemClass@ c = carried(); if (@c == null) return true;
        string t = itemTitle(info(c).kind); float v = sellValue(info(c)); destroyCarried(); earn(v, "sold the " + t);
    }
    else return false;
    return true;
}
array<vector3> FLOOR_SPOT = {vector3(6.6f, 0.02f, 5.4f), vector3(6.6f, 0.02f, -5.4f), vector3(-5.6f, 0.02f, -4.9f), vector3(3.6f, 0.02f, 5.0f)};
bool deliver(string k, bool primer = true)
{
    vector3 at;
    if (heavyKind(k))
    {
        int free = -1;
        for (uint i = 0; i < FLOOR_SPOT.length() && free < 0; i++) { vector3 w = garagePoint(FLOOR_SPOT[i].x, FLOOR_SPOT[i].z); free = i; for (uint j = 0; j < things.length(); j++) if (flat(things[j].getPosition(), w) < 1.9f) { free = -1; break; } }
        if (free < 0) { bad("No room on the shop floor. Sell or move something first"); return false; }
        at = garagePoint(FLOOR_SPOT[free].x, FLOOR_SPOT[free].z, 0.02f);
    }
    else at = garagePoint(-3.4f, 5.6f, 0.02f);
    ItemClass@ a = spawnItem(k, at, gYaw); if (@a == null) { bad("Out of stock"); return false; }
    if (!heavyKind(k)) toShelf(a);
    if (kindOf(k) >= 0) paintItem(a, k == "wheel" ? STOCK1 : PRIMER, k == "wheel" ? STOCK2 : PRIMER, 0.f);
    return true;
}
void shopChoice(int n)
{
    if (menuId == "shop" && shopGroup == -1) { openGroup(n == 0 ? -2 : n < int(GROUPS.length()) ? n - 1 : int(GROUPS.length())); return; }
    if (menuId == "shop" && shopGroup == int(GROUPS.length()))
    {
        int to = shopRows[n]; BeamClass@ t = actorById(truckId);
        if (to == rig.frame) { bad("That's the one under it now"); return; }
        if (@t == null || flat(t.getVehiclePosition(), gLift) > 8.f) { bad("Bring the truck into the garage first"); return; }
        if (units(rig.kind[S_CAB]) + units(rig.kind[S_BED]) > to) { bad("The " + lower(kindTitle(rig.kind[S_CAB])) + " and the " + lower(kindTitle(rig.kind[S_BED])) + " don't fit on it"); return; }
        float c = frameCost(to); if (!spend(c, "the frame")) return;
        swapFrame(rig, to); closeMenu(); return;
    }
    if (menuId == "shop")
    {
        string k = shopGroup == -2 ? SUPPLY[shopRows[n]] : KD_ID[shopRows[n]]; float c = kindCost(k);
        if (!spend(c, lower(kindName(k)))) return;
        if (!deliver(k)) { money += c; return; }
        good(kindName(k) + (heavyKind(k) ? " delivered to the shop floor" : " delivered to the parts rack"));
    }
    else if (menuId == "paint")
    {
        if (!spend(PAINT_COST, "paint")) return;
        sprayColor = PAINT_COL[n]; sprayName = PAINT_NAME[n]; sprayFrom.resize(0); sprayed = 0.f; tool = T_SPRAY; closeMenu();
        say("Hold E beside the truck and walk round it");
    }
}
