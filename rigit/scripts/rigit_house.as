// Rig It: where the player lives: a bed, a wardrobe and a cabinet in the corner of the first garage, and the screens that go with them. Included by rigit_game.as.
// Everything here is in the garage's own frame (garagePoint), see corner() in tools/build_places.py. Places you buy: rigit_homes.as.

const int SCR_WARD = 3, SCR_STORE = 4;
const array<string> HOME_MAT = {"cream", "oak", "carpet", "tile", "sofa", "sheet", "quilt", "white", "dark", "steel", "mirror", "plant", "rug", "door", "ceil", "counter", "book1", "book2", "book3"};
vector3 bedFoot, bedDir, bedSide, wardSpot, wardFront; Place@ wardHome = null; array<string> homeStore; array<string>@ stored = homeStore;
void offerHouse()
{
    offerRooms(); offerFlats(); offerLease(); offerHomes(); if (gLift.x == 0.f || !shopMine() || flat(pos, gLift) > 12.f) return; bool empty = carryId < 0;
    if (empty && flat(pos, garagePoint(-7.3f, 5.2f)) < 1.25f && (on(garagePoint(-7.3f, 6.35f, 0.6f), 0.6f) || on(garagePoint(-7.3f, 6.35f, 1.4f), 0.6f))) offer("ward", "Open the wardrobe", 0.1f);
    if (flat(pos, garagePoint(7.6f, 5.6f)) < 1.2f && (on(garagePoint(8.6f, 5.6f, 0.6f), 0.6f) || on(garagePoint(8.6f, 5.6f, 1.4f), 0.6f))) { if (empty) offer("store", "Open the storage cabinet", 0.1f); else if (storable(info(carried()))) offer("storein", "Put the " + itemTitle(carriedKind()) + " in the cabinet", 0.02f); }
    if (empty && flat(pos, garagePoint(-7.5f, 5.0f)) < 1.3f && (on(garagePoint(-8.5f, 5.1f, 0.45f), 0.55f) || on(garagePoint(-8.5f, 6.0f, 0.45f), 0.55f))) offer("sleep", "Sleep until morning", 0.2f);
}
bool houseAction(string id)
{
    if (roomAction(id) || flatAction(id) || leaseAction(id) || homeAction(id)) return true;
    if (id == "ward") { wardSpot = garagePoint(-7.3f, 5.0f, 0.03f); wardFront = garagePoint(0, -1) - garagePoint(0, 0); @wardHome = null; openWardrobe(); }
    else if (id == "store") { @stored = shopStore(); game.personTouch(garagePoint(8.3f, 5.6f, 1.05f), 0.6f); play("door_open", pos, 0.35f); openScreen(SCR_STORE); }
    else if (id == "storein") { @stored = shopStore(); if (putAway()) { game.personTouch(garagePoint(8.3f, 5.6f, 1.1f), 0.5f); play("pick", pos); } }
    else if (id == "sleep") { bedFoot = garagePoint(-8.5f, 4.74f, 0.62f); bedDir = garagePoint(0, 1) - garagePoint(0, 0); bedSide = garagePoint(1, 0) - garagePoint(0, 0); startNap(1, null); }
    else return false;
    return true;
}

// ---------------------------------------------------------------- wardrobe

class WardRow { string name; int look; const array<string>@ list; int tint = -1; const array<uint>@ tints; float at = 0.95f, near = 2.7f; WardRow(string n, int l, const array<string>@ a, int t, const array<uint>@ c, float y, float d) { name = n; look = l; @list = a; tint = t; @tints = c; at = y; near = d; } }
array<WardRow@> wardRows; array<int> lkWas; int wardOn = -1; float wardSpin = 0.f, wardAt = 0.95f, wardNear = 2.7f, wardMx = 0.f, wardBack = 0.f;
void openWardrobe()
{
    if (wardRows.length() == 0)
    {
        wardRows.insertLast(WardRow("Build", LK_TYPE, TYPE_NAME, LK_SKIN, SKIN, 0.95f, 2.7f)); wardRows.insertLast(WardRow("Hair", LK_HAIR, HAIR_NAME, LK_HAIRC, HAIRC, 1.62f, 0.95f)); wardRows.insertLast(WardRow("Beard", LK_BEARD, BEARD_NAME, -1, null, 1.60f, 0.85f));
        wardRows.insertLast(WardRow("Top", LK_TOP, TOP_NAME, LK_TOPC, CLOTH, 1.18f, 1.7f)); wardRows.insertLast(WardRow("Pants", LK_LEGS, LEGS_NAME, LK_LEGSC, CLOTH, 0.60f, 1.9f)); wardRows.insertLast(WardRow("Shoes", LK_SHOES, SHOES_NAME, LK_SHOESC, CLOTH, 0.22f, 1.2f));
        wardRows.insertLast(WardRow("Hat", LK_HAT, HAT_NAME, LK_HATC, CLOTH, 1.66f, 0.95f)); wardRows.insertLast(WardRow("Glasses", LK_EYES, EYES_NAME, LK_EYESC, CLOTH, 1.62f, 0.80f)); wardRows.insertLast(WardRow("Hands", LK_GLOVES, GLOVES_NAME, LK_GLOVESC, CLOTH, 0.98f, 1.7f)); wardRows.insertLast(WardRow("Carrying", LK_CARRY, CARRY_NAME, -1, null, 1.0f, 2.4f)); wardRows.insertLast(WardRow("Backpack", LK_PACK, PACK_SHORT, LK_PACKC, CLOTH, 1.1f, 2.4f));
    }
    lkWas = lk; wardOn = -1; wardSpin = 0.f; wardAt = 0.95f; wardNear = 2.7f; wardBack = 0.f; tool = T_NONE; play("door_open", pos, 0.3f); openScreen(SCR_WARD);
}
void closeWardrobe(bool keep) { if (!keep) undoLook(); closeScreen(); saveSoon(); play("door_shut", pos, 0.25f); }
void undoLook() { lk = lkWas; if (packKind >= 0 && packMine(lk[LK_PACK])) packKind = lk[LK_PACK]; sendLook(); }
void runWardrobe(float dt)
{
    // stand in the room with your back to the wardrobe, and look at yourself from the front
    vector3 spot = wardSpot; float front = atan2(wardFront.z, wardFront.x); bool houseLight = @wardHome == null ? shopLight : wardHome.light; if (flat(pos, spot) > 0.06f || abs(pos.y - spot.y) > 0.3f) game.setPersonPosition(spot); bool behind = wardOn >= 0 && (wardRows[wardOn].look == LK_PACK || wardRows[wardOn].look == LK_CARRY); wardBack += ((behind ? 2.5f : 0.f) - wardBack) * clamp(dt * 4.f, 0.f, 1.f); game.setPersonRotation(radian(front + wardSpin + wardBack));       // put there once: every frame, and it hops
    float y = 0.95f, n = 2.7f; if (wardOn >= 0) { y = wardRows[wardOn].at; n = wardRows[wardOn].near; }
    float q = clamp(dt * 5.f, 0.f, 1.f); wardAt += (y - wardAt) * q; wardNear += (n - wardNear) * q; float side = wardNear * 0.36f;       // the figure stands right of the middle, the list is on the left
    vector3 f(cos(front), 0, sin(front)), r(-f.z, 0, f.x); vector3 eye = spot + f * wardNear + r * side + vector3(0, wardAt + 0.10f + wardNear * 0.05f, 0); game.setCameraPosition(eye); game.cameraLookAt(spot + r * side + vector3(0, wardAt, 0)); game.setPersonGlow(houseLight ? 0.10f + 0.40f * darkness() : 0.05f);
    if (!beginScreen(dt)) { closeWardrobe(true); endScreen(); return; }
    float w = 620 * U, x = 48 * U, top = 40 * U, rowH = 75 * U; vector2 a(x, top); color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), box_ = rgb(0x15191b, 0.88f), key = rgb(0x2c3438), gold = rgb(0xf0b93c);
    fillBox(a, vector2(w, 104 * U + rowH * wardRows.length() + 86 * U), box_, 12.f); txt(F_HEAD, 44.f, a + vector2(28 * U, 20 * U), ink, "Wardrobe"); txtRight(F_TEXT, 20.f, a + vector2(w - 28 * U, 40 * U), dim, "Drag beside the list to turn round");
    bool changed = false; int over_ = -1;
    for (uint i = 0; i < wardRows.length(); i++)
    {
        WardRow@ t = wardRows[i]; vector2 p = a + vector2(16 * U, 96 * U + rowH * i); vector2 sz(w - 32 * U, rowH - 8 * U); if (over(p, sz)) over_ = i; if (wardOn == int(i)) fillBox(p, sz, rgb(0x232b2f), 8.f);
        txt(F_BOLD, 21.f, p + vector2(14 * U, 10 * U), dim, t.name); int c = int(t.list.length()), v = known(lk[t.look], c); bool bag = t.look == LK_PACK;
        vector2 b(34 * U, 34 * U); float bx = p.x + 132 * U; if (button(vector2(bx, p.y + 5 * U), b, "<", key, ink)) { if (bag) swapPack(-1); else { v = (v + c - 1) % c; lk[t.look] = v; } changed = true; wardOn = i; }
        txtMid(F_BOLD, 23.f, vector2(bx + 34 * U + 110 * U, p.y + 22 * U), ink, bag && packKind < 0 ? "None yet" : t.list[v]); if (button(vector2(bx + 34 * U + 220 * U, p.y + 5 * U), b, ">", key, ink)) { if (bag) swapPack(1); else { v = (v + 1) % c; lk[t.look] = v; } changed = true; wardOn = i; }
        if (t.tint >= 0)
        {
            int m = int(t.tints.length()); float s = 21 * U, g = 3.2f * U, sx = bx; if (m > 13) { s = 19 * U; g = 2.6f * U; }
            for (int k = 0; k < m; k++) { vector2 o(sx + k * (s + g), p.y + 45 * U), z(s, s); fillBox(o, z, rgb(int(t.tints[k])), 4.f); if (lk[t.tint] == k) edgeBox(o - vector2(2 * U, 2 * U), z + vector2(4 * U, 4 * U), gold, 5.f, 2.5f); if (hit(o - vector2(1, 1), z + vector2(2, 2))) { lk[t.tint] = bag && lk[t.tint] == k ? -1 : k; changed = true; wardOn = i; } }
        }
    }
    float by = top + 100 * U + rowH * wardRows.length() + 14 * U; vector2 bs(180 * U, 52 * U);
    if (button(vector2(x + 24 * U, by), bs, "Surprise me", key, ink)) { randomLook(); changed = true; wardOn = -1; }
    if (button(vector2(x + 24 * U + 194 * U, by), bs, "Undo all", key, ink)) { undoLook(); wardOn = -1; }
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

const int STORE_N = 32; const float STORE_KG = 59.f;
bool storable(Item@ it) { int k = kindOf(it.kind); if (heavyKind(it.kind) || (carryId >= 0 && cargoIds.find(carryId) >= 0)) return false; return k < 0 ? it.kind == "straps" || it.kind == "radio" || it.kind == "jack_stand" || it.kind == "floor_jack" || it.kind == "creeper" || it.kind == "drain_pan" || it.kind == "gascan" || it.kind == "oil" || it.kind == "coolant" || it.kind == "atf" || it.kind == "clutch_kit" || isTire(it.kind) || isRim(it.kind) || it.kind == "compressor" : KD_KG[k] <= STORE_KG; }
string storeTitle(string s) { string h = barHead(s); if (h == "food") return barPart(s, 1) + (parseInt(barPart(s, 4)) > 1 ? ", " + barPart(s, 4) : ""); return h == "wrench" ? "Wrench" : h == "light" ? "Flashlight" : h == "spray" ? canName(parseInt(barPart(s, 1))) + (parseInt(barPart(s, 1)) >= DYE ? " interior dye" : " spray paint") : h == "brush" ? "Scrub brush" : h == "gauge" ? "Tire pressure gauge" : h == "patch" ? "Tire patches" : gearKind(h) ? (h == "key" ? barPart(s, 1) : kindName(h)) : upper1(itemTitle(h)); }
string storeNote(string s) { string h = barHead(s); if (h == "food") return tillAbout("eat " + barPart(s, 2) + " " + barPart(s, 3)); return h == "straps" || h == "radio" || h == "jack_stand" || h == "floor_jack" || h == "creeper" || h == "drain_pan" || h == "wrench" || h == "light" ? "" : h == "spray" ? pct(1.f - parseFloat(barPart(s, 2))) + " left" : h == "brush" || h == "gauge" ? "" : gearKind(h) ? (isGun(h) ? barPart(s, 1) + " loaded, " + barPart(s, 2) + " spare" : "") : h == "patch" ? barPart(s, 1) + " left" : h == "gascan" ? gal(parseFloat(barPart(s, 1)) * 20.f) + " in it" : pct(parseFloat(barPart(s, 1))); }
string storeLine(Item@ it) { return it.kind + "|" + num(it.cond) + "|" + look(it.c1, it.c2, it.dirt, it.fuel) + (it.deco == "" ? "" : "|" + it.deco); }
bool putAway()
{
    ItemClass@ c = carried(); if (@c == null) return false; Item@ it = info(c); bool roof_ = inRoofBox(); if (roof_ ? !boxable(it) : !storable(it)) { bad(roof_ ? "That doesn't fit in the roof box" : "That doesn't fit in the cabinet"); return false; }
    if (int(stored.length()) >= storeRoom()) { bad(roof_ ? "The roof box is full" : "The cabinet is full"); return false; }
    stored.insertLast(storeLine(it)); say(upper1(itemTitle(it.kind)) + " put away", 1.5f); destroyCarried(); saveSoon(); return true;
}
void takeOut(int i)
{
    string s = stored[i], h = barHead(s); int f = barFree(); if (carryId < 0 && packFree() > 0 && packable(h)) { pack_.insertLast(s); stored.removeAt(i); play("pick", pos); tell(storeTitle(s) + " is in your backpack"); saveSoon(); return; }
    if (h == "food") { if (!stash(s)) { tell("Your pockets are full", true); return; } stored.removeAt(i); play("pick", pos); saveSoon(); return; } if (h == "spray" || h == "brush" || h == "gauge" || h == "patch" || gearKind(h)) { if (f < 0) { if (packFree(h) <= 0) { tell("Your pockets are full", true); return; } pack_.insertLast(s); stored.removeAt(i); play("pick", pos); tell(storeTitle(s) + " is in your backpack"); saveSoon(); return; } bar_[f] = s; stored.removeAt(i); tell(storeTitle(s) + " is in pocket " + (f + 1)); play("pick", pos); saveSoon(); return; }
    if (carryId >= 0) { tell("Your hands are full", true); return; }
    ItemClass@ a = spawnItem(h, pos + fwd * 0.6f + vector3(0, 1.1f, 0), 0, parseFloat(barPart(s, 1))); if (@a == null) return;
    if (barPart(s, 5) != "") { paintItem(a, unColor(barPart(s, 2)), unColor(barPart(s, 3)), parseFloat(barPart(s, 4))); info(a).fuel = parseFloat(barPart(s, 5)); lvDressItem(a, barPart(s, 6)); }
    carryId = a.getId(); pickAt = -9.f; tool = T_NONE; stored.removeAt(i); play("pick", pos); saveSoon(); closeScreen();
}
void runStorage(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; }
    color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), key = rgb(0x2c3438); vector2 sz(1180 * U, 800 * U), a = (DS - sz) * 0.5f; fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); fillBox(a, sz, rgb(0x15191b, 0.96f), 12.f);
    txt(F_HEAD, 44.f, a + vector2(32 * U, 22 * U), ink, inRoofBox() ? "Roof box" : "Storage cabinet"); txtRight(F_TEXT, 21.f, a + vector2(sz.x - 32 * U, 40 * U), dim, stored.length() + " of " + storeRoom());
    float cw = 360 * U; vector2 l = a + vector2(32 * U, 104 * U); txt(F_BOLD, 22.f, l, dim, "IN YOUR POCKETS"); int row = 0;
    for (int i = 2; i < BAR_N; i++)
    {
        if (bar_[i] == "") continue; vector2 p = l + vector2(0, 38 * U + row * 74 * U), s(cw, 64 * U); row++; fillBox(p, s, over(p, s) ? rgb(0x2c3438) : rgb(0x20272a), 8.f); txt(F_BOLD, 22.f, p + vector2(16 * U, 9 * U), ink, storeTitle(bar_[i])); txt(F_TEXT, 18.f, p + vector2(16 * U, 36 * U), dim, "pocket " + (i + 1) + "   " + storeNote(bar_[i])); txtRight(F_BOLD, 19.f, p + vector2(s.x - 16 * U, 22 * U), rgb(0xf0b93c), "Store");
        if (hit(p, s)) { if (int(stored.length()) >= storeRoom()) tell(inRoofBox() ? "The roof box is full" : "The cabinet is full", true); else { if (sprayAt == i) { tool = T_NONE; updateBar(); } if (bar_[i] != "") { stored.insertLast(bar_[i]); bar_[i] = ""; play("pick", pos); saveSoon(); } } }
    }
    if (row == 0) txt(F_TEXT, 21.f, l + vector2(0, 42 * U), dim, "Nothing but your wrench and flashlight.\nThings too big for a pocket: carry them\nhere and press E.");
    vector2 r = a + vector2(32 * U + cw + 40 * U, 104 * U); txt(F_BOLD, 22.f, r, dim, inRoofBox() ? "IN THE BOX" : "PUT AWAY"); if (stored.length() == 0) txt(F_TEXT, 21.f, r + vector2(0, 42 * U), dim, inRoofBox() ? "Nothing in it. Parts, fluids, paint and tools\nup to 50 lb ride along up here." : "Empty shelves. Spare parts, gas cans, paint:\nanything up to 90 lb can go in here.");
    float w2 = (sz.x - cw - 40 * U - 64 * U - 24 * U) / 3.f; int take = -1;
    for (uint i = 0; i < stored.length(); i++) { vector2 p = r + vector2((i % 3) * (w2 + 12 * U), 38 * U + (i / 3) * 58 * U), s(w2, 50 * U); fillBox(p, s, over(p, s) ? rgb(0x2c3438) : rgb(0x20272a), 8.f); txt(F_BOLD, 18.f, p + vector2(12 * U, 6 * U), ink, storeTitle(stored[i])); txt(F_TEXT, 16.f, p + vector2(12 * U, 28 * U), dim, storeNote(stored[i])); if (hit(p, s)) take = i; }
    if (take >= 0) takeOut(take);
    if (screen == SCR_STORE && button(a + vector2(sz.x - 212 * U, sz.y - 76 * U), vector2(180 * U, 52 * U), "Close", rgb(0xf0b93c), rgb(0x1b1608))) closeScreen();
    endScreen();
}
void saveHouse(LocalStorageClass@ d) { shareShops(d); d.setInt("stored", homeStore.length()); for (uint i = 0; i < homeStore.length(); i++) d.setString("store" + i, homeStore[i]); saveHomes(d); }
void loadHouse(LocalStorageClass@ d) { takeShops(d); homeStore.resize(0); @stored = homeStore; int n = d.exists("stored") ? d.getInt("stored") : 0; for (int i = 0; i < n && i < STORE_N; i++) homeStore.insertLast(d.getString("store" + i)); }
