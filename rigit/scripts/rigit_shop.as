// Rig It: the parts computer, the paint shelf, the wash bucket. Included by rigit_game.as.

array<string> SH_KIND = {"pads", "wheel", "gascan", "spring_L", "spring_R", "shock_rear_L", "shock_rear_R", "radiator", "hood", "door_L", "door_R", "fender_L", "fender_R", "tailgate", "bumper_front", "bumper_rear"};
array<string> SH_NAME = {"Brake pads, one wheel", "Wheel with new tyre", "Gas can, full", "", "", "", "", "", "", "", "", "", "", "", "", ""};
array<int>    SH_COST = {45, 140, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};

array<string> PAINT_NAME = {"Barn red", "Signal orange", "Mustard", "Forest green", "Sky blue", "Midnight blue", "Plum", "Chocolate", "Bone white", "Gunmetal", "Black", "Seafoam"};
array<color>  PAINT_COL  = {color(.62f,.10f,.09f,1), color(.90f,.36f,.06f,1), color(.84f,.62f,.10f,1), color(.09f,.30f,.15f,1), color(.30f,.55f,.78f,1), color(.07f,.12f,.32f,1),
                            color(.34f,.10f,.32f,1), color(.25f,.14f,.08f,1), color(.90f,.88f,.80f,1), color(.27f,.29f,.32f,1), color(.05f,.05f,.06f,1), color(.45f,.75f,.65f,1)};
const float PAINT_COST = 60.f;

int shopCost(uint i) { if (SH_COST[i] > 0) return SH_COST[i]; int p = PT_KEY.find(SH_KIND[i]); return p >= 0 ? PT_PRICE[p] : 0; }
string shopName(uint i) { if (SH_NAME[i] != "") return SH_NAME[i]; int p = PT_KEY.find(SH_KIND[i]); return p >= 0 ? PT_TITLE[p] : SH_KIND[i]; }
int deliveries = 0;

float sellValue(Item@ it)
{
    int i = SH_KIND.find(it.kind); if (i < 0) return 0.f;
    return it.kind == "gascan" ? 10.f : float(shopCost(uint(i))) * 0.45f * it.cond;
}
void offerShop()
{
    vector3 at = garagePoint(4.0f, -6.6f), paintAt = garagePoint(-3.6f, -6.6f), wash = garagePoint(13.3f, 6.2f);
    if (flat(pos, at) < 1.5f)
    {
        ItemClass@ c = carried();
        if (@c != null) { float v = sellValue(info(c)); if (v >= 0.5f) offer("sell", "Sell the " + itemTitle(info(c).kind) + " for " + cash(v), 0.1f); }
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
    openMenu("shop", "PARTS & SUPPLIES"); menuNote = "Orders land by the parts rack across the shop. Bring used parts here to sell them.";
    for (uint i = 0; i < SH_KIND.length(); i++) menuLine(shopName(i), cash(shopCost(i)));
}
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
void shopChoice(int n)
{
    if (menuId == "shop")
    {
        if (!spend(shopCost(uint(n)), shopName(uint(n)))) return;
        vector3 at = garagePoint(-4.6f + (deliveries % 4) * 1.15f, 6.2f, 0.02f); deliveries++;
        ItemClass@ a = spawnItem(SH_KIND[n], at, gYaw);
        if (@a == null) { money += shopCost(uint(n)); bad("Out of stock"); return; }
        if (PT_KEY.find(SH_KIND[n]) >= 0) paintItem(a, color(0.35f, 0.35f, 0.36f, 1), color(0.35f, 0.35f, 0.36f, 1), 0.f);
        good(shopName(uint(n)) + " delivered to the parts rack");
    }
    else if (menuId == "paint")
    {
        if (!spend(PAINT_COST, "paint")) return;
        sprayColor = PAINT_COL[n]; sprayName = PAINT_NAME[n]; sprayFrom1 = paint1; sprayed = 0.f; tool = T_SPRAY; closeMenu();
        say("Hold E beside the truck and walk round it");
    }
}
