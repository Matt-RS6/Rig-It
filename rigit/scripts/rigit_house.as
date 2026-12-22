// Rig It: the house behind the garage: its light, the wardrobe, the storage cabinet and the bed. Included by rigit_game.as.
// Everything is in the garage's own frame (garagePoint), see house() in tools/build_places.py.

const int SCR_WARD = 3, SCR_STORE = 4;
bool houseLight = true; float homeK = -1.f, homeAge = 0.f; int lampH = -1;
const array<string> HOME_MAT = {"cream", "oak", "carpet", "tile", "sofa", "sheet", "quilt", "white", "dark", "steel", "mirror", "plant", "rug", "door", "ceil", "counter", "book1", "book2", "book3"};
vector3 homeLocal(vector3 p) { float a = gYaw * 0.0174533f, dx = p.x - gLift.x, dz = p.z - gLift.z; return vector3(dx * cos(a) - dz * sin(a), p.y - gLift.y, dx * sin(a) + dz * cos(a)); }
bool inHouse(vector3 p) { if (gLift.x == 0.f) return false; vector3 l = homeLocal(p); return l.x > -20.4f && l.x < -9.15f && l.z > -3.1f && l.z < 8.1f && l.y > -1.f && l.y < 2.8f; }
float homeYaw(float x, float z) { vector3 d = garagePoint(x, z) - garagePoint(0, 0); return atan2(d.z, d.x); }        // which way the player looks for a direction in the house
void resetHouse() { homeK = -1.f; homeAge = 0.f; lampH = -1; houseLight = true; }
void houseFrame(float dt)
{
    if (gLift.x == 0.f) return;
    homeAge += dt; if (homeAge > 2.5f) { homeAge = 0.f; homeK = -1.f; }
    float k = houseLight ? 1.f : 0.f; if (k != homeK) { homeK = k; for (uint i = 0; i < HOME_MAT.length(); i++) game.glowMaterial("rigit_hi_" + HOME_MAT[i], 0.10f + 0.92f * k); game.glowMaterial("rigit_hi_lamp", 0.10f + 0.90f * k); }
}
void offerHouse()
{
    if (gLift.x == 0.f || flat(pos, garagePoint(-14.5f, 2.5f)) > 13.f) return; bool empty = carryId < 0;
    if (empty && flat(pos, garagePoint(-9.7f, 6.7f)) < 1.0f && facing(garagePoint(-9.3f, 6.72f), 0.45f)) offer("homelight", houseLight ? "House lights off" : "House lights on", 0.12f);
    if (!inHouse(pos)) return;
    if (empty && flat(pos, garagePoint(-18.9f, 3.4f)) < 1.35f) offer("ward", "Open the wardrobe", 0.1f);
    if (flat(pos, garagePoint(-10.6f, 6.9f)) < 1.15f && facing(garagePoint(-10.6f, 7.7f), 0.7f)) { if (empty) offer("store", "Open the storage cabinet", 0.1f); else if (storable(info(carried()))) offer("storein", "Put the " + itemTitle(carriedKind()) + " in the cabinet", 0.02f); }
    if (empty && flat(pos, garagePoint(-18.6f, 6.5f)) < 1.75f && homeLocal(pos).x > -18.2f) offer("sleep", "Sleep until morning", 0.2f);
}
bool houseAction(string id)
{
    if (id == "homelight") { houseLight = !houseLight; vector3 s = garagePoint(-9.3f, 6.72f, 1.24f); game.personTouch(s, 0.6f); play("switch", s, 0.9f); saveSoon(); }
    else if (id == "ward") openWardrobe();
    else if (id == "store") { game.personTouch(garagePoint(-10.6f, 7.4f, 1.05f), 0.6f); play("door_open", pos, 0.35f); openScreen(SCR_STORE); }
    else if (id == "storein") { if (putAway()) { game.personTouch(garagePoint(-10.6f, 7.4f, 1.1f), 0.5f); play("pick", pos); } }
    else if (id == "sleep") { float h = game.getHour(); game.setHour(7.f); saveSoon(); good(h > 20.f || h < 5.f ? "7 in the morning. Slept like a parked truck" : "7 in the morning. That was a long nap"); }
    else return false;
    return true;
}

// ---------------------------------------------------------------- wardrobe

class WardRow { string name; int look; const array<string>@ list; int tint = -1; const array<uint>@ tints; float at = 0.95f, near = 2.7f; WardRow(string n, int l, const array<string>@ a, int t, const array<uint>@ c, float y, float d) { name = n; look = l; @list = a; tint = t; @tints = c; at = y; near = d; } }
array<WardRow@> wardRows; array<int> lkWas; int wardOn = -1; float wardSpin = 0.f, wardAt = 0.95f, wardNear = 2.7f, wardMx = 0.f;
void openWardrobe()
{
    if (wardRows.length() == 0)
    {
        wardRows.insertLast(WardRow("Build", LK_TYPE, TYPE_NAME, LK_SKIN, SKIN, 0.95f, 2.7f)); wardRows.insertLast(WardRow("Hair", LK_HAIR, HAIR_NAME, LK_HAIRC, HAIRC, 1.62f, 0.95f)); wardRows.insertLast(WardRow("Beard", LK_BEARD, BEARD_NAME, -1, null, 1.60f, 0.85f));
        wardRows.insertLast(WardRow("Top", LK_TOP, TOP_NAME, LK_TOPC, CLOTH, 1.18f, 1.7f)); wardRows.insertLast(WardRow("Pants", LK_LEGS, LEGS_NAME, LK_LEGSC, CLOTH, 0.60f, 1.9f)); wardRows.insertLast(WardRow("Shoes", LK_SHOES, SHOES_NAME, LK_SHOESC, CLOTH, 0.22f, 1.2f));
        wardRows.insertLast(WardRow("Hat", LK_HAT, HAT_NAME, LK_HATC, CLOTH, 1.66f, 0.95f)); wardRows.insertLast(WardRow("Glasses", LK_EYES, EYES_NAME, LK_EYESC, CLOTH, 1.62f, 0.80f)); wardRows.insertLast(WardRow("Hands", LK_GLOVES, GLOVES_NAME, LK_GLOVESC, CLOTH, 0.98f, 1.7f)); wardRows.insertLast(WardRow("Carrying", LK_CARRY, CARRY_NAME, -1, null, 1.0f, 2.4f));
    }
    lkWas = lk; wardOn = -1; wardSpin = 0.f; wardAt = 0.95f; wardNear = 2.7f; tool = T_NONE; play("door_open", pos, 0.3f); openScreen(SCR_WARD);
}
void closeWardrobe(bool keep) { if (!keep) { lk = lkWas; sendLook(); } closeScreen(); saveSoon(); play("door_shut", pos, 0.25f); }
void runWardrobe(float dt)
{
    // stand in the room with your back to the wardrobe, and look at yourself from the front
    vector3 spot = garagePoint(-18.6f, 3.75f, 0.03f); float front = homeYaw(0, 1); game.setPersonPosition(spot); game.setPersonRotation(radian(front + wardSpin));
    float y = 0.95f, n = 2.7f; if (wardOn >= 0) { y = wardRows[wardOn].at; n = wardRows[wardOn].near; }
    float q = clamp(dt * 5.f, 0.f, 1.f); wardAt += (y - wardAt) * q; wardNear += (n - wardNear) * q; float side = wardNear * 0.36f;       // the figure stands right of the middle, the list is on the left
    vector3 f(cos(front), 0, sin(front)), r(-f.z, 0, f.x); vector3 eye = spot + f * wardNear + r * side + vector3(0, wardAt + 0.10f + wardNear * 0.05f, 0); game.setCameraPosition(eye); game.cameraLookAt(spot + r * side + vector3(0, wardAt, 0)); game.setPersonGlow(houseLight ? 0.10f + 0.40f * darkness() : 0.05f);
    if (!beginScreen(dt)) { closeWardrobe(true); endScreen(); return; }
    float w = 620 * U, x = 48 * U, top = 40 * U, rowH = 82 * U; vector2 a(x, top); color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), box_ = rgb(0x15191b, 0.88f), key = rgb(0x2c3438), gold = rgb(0xf0b93c);
    fillBox(a, vector2(w, 104 * U + rowH * wardRows.length() + 86 * U), box_, 12.f); txt(F_HEAD, 44.f, a + vector2(28 * U, 20 * U), ink, "Wardrobe"); txtRight(F_TEXT, 20.f, a + vector2(w - 28 * U, 40 * U), dim, "Drag beside the list to turn round");
    bool changed = false; int over_ = -1;
    for (uint i = 0; i < wardRows.length(); i++)
    {
        WardRow@ t = wardRows[i]; vector2 p = a + vector2(16 * U, 96 * U + rowH * i); vector2 sz(w - 32 * U, rowH - 8 * U); if (over(p, sz)) over_ = i; if (wardOn == int(i)) fillBox(p, sz, rgb(0x232b2f), 8.f);
        txt(F_BOLD, 21.f, p + vector2(14 * U, 10 * U), dim, t.name); int c = int(t.list.length()), v = clampI(lk[t.look], 0, c - 1);
        vector2 b(34 * U, 34 * U); float bx = p.x + 132 * U; if (button(vector2(bx, p.y + 5 * U), b, "<", key, ink)) { v = (v + c - 1) % c; lk[t.look] = v; changed = true; wardOn = i; }
        txtMid(F_BOLD, 23.f, vector2(bx + 34 * U + 110 * U, p.y + 22 * U), ink, t.list[v]); if (button(vector2(bx + 34 * U + 220 * U, p.y + 5 * U), b, ">", key, ink)) { v = (v + 1) % c; lk[t.look] = v; changed = true; wardOn = i; }
        if (t.tint >= 0)
        {
            int m = int(t.tints.length()); float s = 21 * U, g = 3.2f * U, sx = bx; if (m > 13) { s = 19 * U; g = 2.6f * U; }
            for (int k = 0; k < m; k++) { vector2 o(sx + k * (s + g), p.y + 45 * U), z(s, s); fillBox(o, z, rgb(int(t.tints[k])), 4.f); if (lk[t.tint] == k) edgeBox(o - vector2(2 * U, 2 * U), z + vector2(4 * U, 4 * U), gold, 5.f, 2.5f); if (hit(o - vector2(1, 1), z + vector2(2, 2))) { lk[t.tint] = k; changed = true; wardOn = i; } }
        }
    }
    float by = top + 100 * U + rowH * wardRows.length() + 14 * U; vector2 bs(180 * U, 52 * U);
    if (button(vector2(x + 24 * U, by), bs, "Surprise me", key, ink)) { randomLook(); changed = true; wardOn = -1; }
    if (button(vector2(x + 24 * U + 194 * U, by), bs, "Undo all", key, ink)) { lk = lkWas; changed = true; wardOn = -1; }
    if (button(vector2(x + 24 * U + 388 * U, by), bs, "Done", rgb(0xf0b93c), rgb(0x1b1608))) { closeWardrobe(true); endScreen(); return; }
    if (changed) sendLook();
    if (pressing && pressAt.x > x + w) { if (clicked) wardMx = MP.x; wardSpin -= (MP.x - wardMx) / DS.x * 7.f; wardMx = MP.x; }
    if (clicked && !overUi && over_ < 0 && MP.x > x + w) wardOn = wardOn < 0 ? wardOn : -1;
    endScreen();
}
int dice(int n) { return int(rnd() * n) % n; }
float rnd() { rndS = (rndS * 1103515245 + 12345 + uint(now * 1000.f)) & 0x7fffffff; return float(rndS >> 8) / 8388608.f; } uint rndS = 77;
void randomLook()
{
    lk[LK_TYPE] = dice(2); lk[LK_SKIN] = dice(SKIN.length()); lk[LK_HAIR] = dice(HAIR_ID.length()); lk[LK_HAIRC] = dice(4) == 0 ? dice(HAIRC.length()) : dice(7); lk[LK_BEARD] = lk[LK_TYPE] == 0 && dice(2) == 0 ? dice(BEARD_ID.length()) : 0;
    array<int> P = {LK_TOP, LK_TOPC, LK_LEGS, LK_LEGSC, LK_SHOES, LK_SHOESC, LK_HATC, LK_EYESC, LK_GLOVESC}; array<uint> N = {TOP_ID.length(), CLOTH.length(), LEGS_ID.length(), CLOTH.length(), SHOES_ID.length(), CLOTH.length(), CLOTH.length(), CLOTH.length(), CLOTH.length()}; for (uint i = 0; i < P.length(); i++) lk[P[i]] = dice(N[i]);
    lk[LK_HAT] = dice(2) == 0 ? dice(HAT_ID.length()) : 0; lk[LK_EYES] = dice(3) == 0 ? dice(EYES_ID.length()) : 0; lk[LK_GLOVES] = dice(4) == 0 ? dice(4) : 0; lk[LK_CARRY] = dice(5) == 0 ? dice(4) : 0;
}

// ---------------------------------------------------------------- storage: whatever isn't too big, "kind|condition|look" or a spray can as it is in a pocket

const int STORE_N = 32; const float STORE_KG = 40.f; array<string> stored;
bool storable(Item@ it) { int k = kindOf(it.kind); if (heavyKind(it.kind) || (carryId >= 0 && cargoIds.find(carryId) >= 0)) return false; return k < 0 ? it.kind == "gascan" || it.kind == "oil" || it.kind == "coolant" || it.kind == "clutch_kit" : KD_KG[k] <= STORE_KG; }
string storeTitle(string s) { string h = barHead(s); return h == "spray" ? PAINT_NAME[clampI(parseInt(barPart(s, 1)), 0, PAINT_NAME.length() - 1)] + " spray paint" : h == "brush" ? "Scrub brush" : upper1(itemTitle(h)); }
string storeNote(string s) { string h = barHead(s); return h == "spray" ? pct(1.f - parseFloat(barPart(s, 2))) + " left" : h == "brush" ? "" : h == "gascan" ? f0(parseFloat(barPart(s, 1)) * 20.f) + " L in it" : pct(parseFloat(barPart(s, 1))); }
bool putAway()
{
    ItemClass@ c = carried(); if (@c == null) return false; Item@ it = info(c); if (!storable(it)) { bad("That doesn't fit in the cabinet"); return false; }
    if (stored.length() >= STORE_N) { bad("The cabinet is full"); return false; }
    stored.insertLast(it.kind + "|" + num(it.cond) + "|" + look(it.c1, it.c2, it.dirt, it.fuel) + (it.deco == "" ? "" : "|" + it.deco)); say(upper1(itemTitle(it.kind)) + " put away", 1.5f); destroyCarried(); saveSoon(); return true;
}
void takeOut(int i)
{
    string s = stored[i], h = barHead(s); int f = barFree();
    if (h == "spray" || h == "brush") { if (f < 0) { tell("Your pockets are full", true); return; } bar_[f] = s; stored.removeAt(i); tell(storeTitle(s) + " is in pocket " + (f + 1)); play("pick", pos); saveSoon(); return; }
    if (carryId >= 0) { tell("Your hands are full", true); return; }
    ItemClass@ a = spawnItem(h, pos + fwd * 0.6f + vector3(0, 1.1f, 0), 0, parseFloat(barPart(s, 1))); if (@a == null) return;
    if (barPart(s, 5) != "") { paintItem(a, unColor(barPart(s, 2)), unColor(barPart(s, 3)), parseFloat(barPart(s, 4))); info(a).fuel = parseFloat(barPart(s, 5)); lvDressItem(a, barPart(s, 6)); }
    carryId = a.getId(); pickAt = -9.f; tool = T_NONE; stored.removeAt(i); play("pick", pos); saveSoon(); closeScreen();
}
void runStorage(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; }
    color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), key = rgb(0x2c3438); vector2 sz(1180 * U, 800 * U), a = (DS - sz) * 0.5f; fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); fillBox(a, sz, rgb(0x15191b, 0.96f), 12.f);
    txt(F_HEAD, 44.f, a + vector2(32 * U, 22 * U), ink, "Storage cabinet"); txtRight(F_TEXT, 21.f, a + vector2(sz.x - 32 * U, 40 * U), dim, stored.length() + " of " + STORE_N);
    float cw = 360 * U; vector2 l = a + vector2(32 * U, 104 * U); txt(F_BOLD, 22.f, l, dim, "IN YOUR POCKETS"); int row = 0;
    for (int i = 2; i < BAR_N; i++)
    {
        if (bar_[i] == "") continue; vector2 p = l + vector2(0, 38 * U + row * 74 * U), s(cw, 64 * U); row++; fillBox(p, s, over(p, s) ? rgb(0x2c3438) : rgb(0x20272a), 8.f); txt(F_BOLD, 22.f, p + vector2(16 * U, 9 * U), ink, storeTitle(bar_[i])); txt(F_TEXT, 18.f, p + vector2(16 * U, 36 * U), dim, "pocket " + (i + 1) + "   " + storeNote(bar_[i])); txtRight(F_BOLD, 19.f, p + vector2(s.x - 16 * U, 22 * U), rgb(0xf0b93c), "Store");
        if (hit(p, s)) { if (stored.length() >= STORE_N) tell("The cabinet is full", true); else { if (sprayAt == i) { tool = T_NONE; updateBar(); } if (bar_[i] != "") { stored.insertLast(bar_[i]); bar_[i] = ""; play("pick", pos); saveSoon(); } } }
    }
    if (row == 0) txt(F_TEXT, 21.f, l + vector2(0, 42 * U), dim, "Nothing but your wrench and flashlight.\nThings too big for a pocket: carry them\nhere and press E.");
    vector2 r = a + vector2(32 * U + cw + 40 * U, 104 * U); txt(F_BOLD, 22.f, r, dim, "PUT AWAY"); if (stored.length() == 0) txt(F_TEXT, 21.f, r + vector2(0, 42 * U), dim, "Empty shelves. Spare parts, gas cans, paint:\nanything up to 40 kg can go in here.");
    float w2 = (sz.x - cw - 40 * U - 64 * U - 24 * U) / 3.f; int take = -1;
    for (uint i = 0; i < stored.length(); i++) { vector2 p = r + vector2((i % 3) * (w2 + 12 * U), 38 * U + (i / 3) * 58 * U), s(w2, 50 * U); fillBox(p, s, over(p, s) ? rgb(0x2c3438) : rgb(0x20272a), 8.f); txt(F_BOLD, 18.f, p + vector2(12 * U, 6 * U), ink, storeTitle(stored[i])); txt(F_TEXT, 16.f, p + vector2(12 * U, 28 * U), dim, storeNote(stored[i])); if (hit(p, s)) take = i; }
    if (take >= 0) takeOut(take);
    if (screen == SCR_STORE && button(a + vector2(sz.x - 212 * U, sz.y - 76 * U), vector2(180 * U, 52 * U), "Close", rgb(0xf0b93c), rgb(0x1b1608))) closeScreen();
    endScreen();
}
void saveHouse(LocalStorageClass@ d) { d.setBool("houseLight", houseLight); d.setInt("stored", stored.length()); for (uint i = 0; i < stored.length(); i++) d.setString("store" + i, stored[i]); }
void loadHouse(LocalStorageClass@ d) { stored.resize(0); if (d.exists("houseLight")) houseLight = d.getBool("houseLight"); int n = d.exists("stored") ? d.getInt("stored") : 0; for (int i = 0; i < n && i < STORE_N; i++) stored.insertLast(d.getString("store" + i)); }
