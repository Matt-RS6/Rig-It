// Rig It: shopping with a cart, food you can take along, and the backpack. Included by rigit_game.as.

// ---------------------------------------------------------------- the cart of the big stores (rigit_computer.as)

array<string> cartK; array<int> cartQ; bool cartOpen = false;
int cartOf(string k) { int i = cartK.find(k); return i < 0 ? 0 : cartQ[i]; }
void cartAdd(string k, int n) { int i = cartK.find(k); if (i < 0) { if (n > 0) { cartK.insertLast(k); cartQ.insertLast(min(n, 20)); } return; } cartQ[i] = min(20, cartQ[i] + n); if (cartQ[i] <= 0) { cartK.removeAt(i); cartQ.removeAt(i); } }
float unitCost(string k) { return floor(kindCost(k) * storeCut() + 0.5f); }
float cartSum() { float s = 0.f; for (uint i = 0; i < cartK.length(); i++) s += unitCost(cartK[i]) * cartQ[i]; return s; }
int cartCount() { int n = 0; for (uint i = 0; i < cartQ.length(); i++) n += cartQ[i]; return n; }
void emptyCart() { cartK.resize(0); cartQ.resize(0); cartOpen = false; }
/// - 2 +. Returns -1, 0 or 1
int stepper(vector2 a, float w, int n, color bg, color fg, color ink)
{
    float h = 44.f; int d = 0; if (button(a, vector2(42, h) * U, "-", bg, fg, true, 6, 26)) d = -1; if (button(a + vector2(w - 42.f, 0) * U, vector2(42, h) * U, "+", bg, fg, n < 20, 6, 26)) d = 1; txtMid(F_HEAD, 28, a + vector2(w * 0.5f, h * 0.5f) * U, ink, "" + n); return d;
}
bool cardBuy(vector2 a, vector2 z, string k, string title, string about, string state, color sc, float price, color bg, color fg, bool lit)
{
    int n = cartOf(k); if (card(a, z, k, title, about, state, sc, cash(price), n > 0 ? "" : "Add", true, bg, fg, lit)) { cartAdd(k, 1); play("pick"); return true; }
    if (n > 0 && shown(a, z.y)) { int d = stepper(a + z - vector2(150, 57) * U, 134.f, n, bg, fg, rgb(0x1f272c)); if (d != 0) cartAdd(k, d); } return false;
}
void cartButton(vector2 right, color bg, color fg)
{
    int n = cartCount(); string t = cartOpen ? "Back to the store" : n == 0 ? "Cart is empty" : "Cart: " + n + (n == 1 ? " item, " : " items, ") + cash(cartSum()); vector2 s(wide(F_BOLD, 21, t) + 44 * U, 42 * U);
    if (button(right - vector2(s.x, 0), s, t, n == 0 && !cartOpen ? rgb(0xd5d2c8) : bg, n == 0 && !cartOpen ? rgb(0x6a747a) : fg, n > 0 || cartOpen, 21, 21)) { cartOpen = !cartOpen; scrollTo = 0.f; }
}
void cartPage(vector2 o, vector2 ps, Store@ st)
{
    float m = 34 * U, w = min(ps.x - 2 * m, 1150 * U), y = o.y + 8 * U; vector2 a(o.x + m, y); color ink = rgb(0x1f272c), dim = rgb(0x5c666e); if (cartK.length() == 0) { txt(F_HEAD, 34, a, ink, "Your cart is empty"); pageH = 80 * U; return; }
    for (uint i = 0; i < cartK.length(); i++)
    {
        string k = cartK[i]; vector2 z(w, 92 * U); fillBox(a + vector2(0, 2) * U, z, color(0, 0, 0, 0.08f), 9); fillBox(a, z, color(1, 1, 1, 1), 9); if (!pocketThing(k)) artPic(k, a + vector2(10, 6) * U, vector2(130, 80) * U); txt(F_BOLD, 24, a + vector2(156, 18) * U, ink, kindOf(k) >= 0 ? kindTitle(k) : kindName(k)); txt(F_TEXT, 20, a + vector2(156, 50) * U, dim, cash(unitCost(k)) + " each");
        int d = stepper(vector2(a.x + z.x - 420 * U, a.y + 24 * U), 160.f, cartQ[i], rgb(0xe0ddd3), rgb(0x2a3238), ink); txtRight(F_HEAD, 32, vector2(a.x + z.x - 90 * U, a.y + 26 * U), ink, cash(unitCost(k) * cartQ[i])); bool off = button(vector2(a.x + z.x - 66 * U, a.y + 26 * U), vector2(44, 40) * U, "X", rgb(0xe0ddd3), rgb(0x8d2b20)); a.y += 102 * U;
        if (off) { cartK.removeAt(i); cartQ.removeAt(i); return; } if (d != 0) { cartAdd(k, d); return; }
    }
    a.y += 10 * U; float sum = cartSum(); txt(F_HEAD, 40, a + vector2(6, 6) * U, ink, "Total " + cash(sum)); if (money + 0.01f < sum) txt(F_BOLD, 21, a + vector2(8, 56) * U, S_BAD, "You have " + cash(money));
    if (button(vector2(a.x + w - 250 * U, a.y), vector2(250, 60) * U, "Check out", st.bg, st.fg, money + 0.01f >= sum, 8, 26)) checkOut(); pageH = a.y + 110 * U - o.y;
}
void checkOut()
{
    int got = 0; string where = "", why = ""; while (cartK.length() > 0)
    {
        string k = cartK[0]; float c = unitCost(k); if (money + 0.01f < c) { why = "Out of money"; break; } money -= c; flashText = ""; if (inStore >= 0 ? !handOver(k) : !deliver(k)) { money += c; why = flashText; flashTime = 0.f; break; }
        got++; where = pocketThing(k) ? "in your pocket" : inStore >= 0 ? "waiting out front" : onFloor(k) ? "on the shop floor" : "on the parts rack"; cartQ[0]--; if (cartQ[0] <= 0) { cartK.removeAt(0); cartQ.removeAt(0); }
    }
    flashTime = 0.f; saveSoon(); if (got > 0) play("cash"); if (why != "") { tell((got > 0 ? got + " delivered. The rest: " : "") + why, true); return; } cartOpen = false; scrollTo = 0.f; tell(got == 1 ? "It's " + where : got + " things, " + where);
}

// ---------------------------------------------------------------- food: "food|name|seconds of quick hands|seconds of running|how many"

string foodOf(string name, float q, float f, int n = 1) { return "food|" + name + "|" + int(q) + "|" + int(f) + "|" + n; }
void eatFood(string s)
{
    float q = parseFloat(barPart(s, 2)), f = parseFloat(barPart(s, 3)); if (q > wired) wired = q; if (f > fed) fed = f; health = min(1.f, health + (f > 0.f ? 0.06f : 0.02f)); play("pick", pos);
    good(barPart(s, 1) + (q > 0.f ? ". Quick hands for " + int(q / 60.f) + " minutes" : "") + (f > 0.f ? ". You run faster for " + int(f / 60.f) + " minutes" : ""));
}
/// One of them less, "" when it was the last
string oneLess(string s) { int n = parseInt(barPart(s, 4)) - 1; return n <= 0 ? "" : "food|" + barPart(s, 1) + "|" + barPart(s, 2) + "|" + barPart(s, 3) + "|" + n; }
bool drinkable(string n) { array<string> D = {"offee", "spresso", "oda", "oot beer", "nergy", "emonade", "ocoa", "ea"}; for (uint i = 0; i < D.length() - 1; i++) if (n.findFirst(D[i]) >= 0) return true; return false; }
void foodPic(string n, vector2 c, float s)
{
    if (n.findFirst("offee") >= 0 || n.findFirst("spresso") >= 0) { array<vector2> P = {c + vector2(-0.24f, -0.22f) * s, c + vector2(0.24f, -0.22f) * s, c + vector2(0.17f, 0.36f) * s, c + vector2(-0.17f, 0.36f) * s}; dl.AddTriangleFilled(P[0], P[1], P[2], rgb(0xf1ece0)); dl.AddTriangleFilled(P[0], P[2], P[3], rgb(0xf1ece0)); dl.AddRectFilled(c + vector2(-0.28f, -0.32f) * s, c + vector2(0.28f, -0.20f) * s, rgb(0x5a3a22), 3 * U); dl.AddRectFilled(c + vector2(-0.21f, -0.04f) * s, c + vector2(0.21f, 0.18f) * s, rgb(0x8a5a34)); }
    else if (drinkable(n)) { color k = n.findFirst("nergy") >= 0 ? rgb(0x37c45a) : n.findFirst("eer") >= 0 ? rgb(0x7a4522) : n.findFirst("emon") >= 0 ? rgb(0xf0d048) : rgb(0xc8322a); dl.AddRectFilled(c + vector2(-0.19f, -0.36f) * s, c + vector2(0.19f, 0.38f) * s, rgb(0xc9d1d6), 5 * U); dl.AddRectFilled(c + vector2(-0.19f, -0.28f) * s, c + vector2(0.19f, 0.30f) * s, k, 2 * U); dl.AddRectFilled(c + vector2(-0.19f, -0.05f) * s, c + vector2(0.19f, 0.08f) * s, rgb(0xffffff, 0.75f)); }
    else if (n.findFirst("onut") >= 0 || n.findFirst("agel") >= 0 || n.findFirst("ox of six") >= 0) { dl.AddCircle(c, s * 0.24f, rgb(0xd49a58), 24, s * 0.20f); if (n.findFirst("agel") < 0) dl.AddCircle(c, s * 0.24f, rgb(0xf0a0b8), 24, s * 0.12f); }
    else if (n.findFirst("izza") >= 0 || n.findFirst("epperoni") >= 0) { dl.AddTriangleFilled(c + vector2(-0.34f, -0.28f) * s, c + vector2(0.34f, -0.28f) * s, c + vector2(0, 0.40f) * s, rgb(0xf2c14e)); dl.AddLine(c + vector2(-0.36f, -0.30f) * s, c + vector2(0.36f, -0.30f) * s, rgb(0xb87333), s * 0.13f); dl.AddCircleFilled(c + vector2(-0.10f, -0.10f) * s, s * 0.07f, rgb(0xb8322a)); dl.AddCircleFilled(c + vector2(0.12f, -0.06f) * s, s * 0.07f, rgb(0xb8322a)); dl.AddCircleFilled(c + vector2(0.f, 0.14f) * s, s * 0.06f, rgb(0xb8322a)); }
    else if (n.findFirst("urger") >= 0 || n.findFirst("andwich") >= 0) { dl.AddRectFilled(c + vector2(-0.34f, -0.26f) * s, c + vector2(0.34f, -0.02f) * s, rgb(0xd49a58), 9 * U); dl.AddRectFilled(c + vector2(-0.37f, -0.03f) * s, c + vector2(0.37f, 0.05f) * s, rgb(0x5fae4a), 3 * U); dl.AddRectFilled(c + vector2(-0.34f, 0.04f) * s, c + vector2(0.34f, 0.15f) * s, rgb(0x5a3220), 3 * U); dl.AddRectFilled(c + vector2(-0.34f, 0.15f) * s, c + vector2(0.34f, 0.28f) * s, rgb(0xd49a58), 5 * U); }
    else { dl.AddRectFilled(c + vector2(-0.34f, -0.20f) * s, c + vector2(0.34f, 0.22f) * s, rgb(0xb8482e), 5 * U); dl.AddRectFilled(c + vector2(-0.34f, -0.08f) * s, c + vector2(0.34f, 0.10f) * s, rgb(0xf4e6c8)); dl.AddLine(c + vector2(-0.34f, -0.20f) * s, c + vector2(-0.34f, 0.22f) * s, rgb(0x8d2b20), 3 * U); dl.AddLine(c + vector2(0.34f, -0.20f) * s, c + vector2(0.34f, 0.22f) * s, rgb(0x8d2b20), 3 * U); }
}
/// Whatever is in a pocket, a cabinet or the backpack
void thingPic(string s, vector2 a, float z)
{
    string h = barHead(s); vector2 m = a + vector2(z, z) * 0.5f; if (h == "food") { foodPic(barPart(s, 1), m, z * 0.86f); int n = parseInt(barPart(s, 4)); if (n > 1) txtRight(F_BOLD, 18, a + vector2(z - 6 * U, z - 25 * U), C_WHITE, "" + n); } else if (h == "spray") sprayCan(m, z * 0.72f / U, canColor(parseInt(barPart(s, 1)))); else if (h == "wrench" || h == "light" || h == "brush" || h == "gauge" || h == "patch" || gearKind(h)) toolPic(h, m, z * 0.84f); else artPic(h, a - vector2(z, z) * 0.06f, vector2(z, z) * 1.12f);
}

// ---------------------------------------------------------------- the backpack

// saved as numbers: new ones only at the end. Loops: tools that hang in them take no slot. Kg: the heaviest part it takes. Pace: how fast you run with it
const array<string> PACK_ID = {"pack_day", "pack_trail", "pack_big", "pack_hip", "pack_tool", "pack_frame"}, PACK_NAME = {"Daypack, 8 slots", "Backpack, 16 slots", "Hiking pack, 24 slots", "Hip bag, 5 slots", "Tool backpack, 12 slots, 8 tool loops", "Frame pack, 32 slots"}, PACK_SHORT = {"Daypack", "Backpack", "Hiking pack", "Hip bag", "Tool backpack", "Frame pack"},
    PACK_ABOUT = {"Goes on your back", "Goes on your back", "Goes on your back", "On your belt. You run a little faster", "Tools hang in its loops and take no slots", "Parts up to 40 lb, a gas can. You run slower"}, PACK_LOOK = {"pack", "pack", "pack", "pack_hip", "pack_tool", "pack_frame"};
const array<int> PACK_COST = {30, 65, 120, 18, 95, 210}, PACK_ROOM = {8, 16, 24, 5, 12, 32}, PACK_LOOPS = {0, 0, 0, 0, 8, 0}; const array<float> PACK_KG = {9.f, 9.f, 9.f, 9.f, 9.f, 18.2f}, PACK_PACE = {1.f, 1.f, 1.f, 1.06f, 1.f, 0.90f}; const array<uint> PACK_C1 = {0x3c5a46, 0x3c5a46, 0x3c5a46, 0x34363a, 0x34363a, 0x8c4828}, PACK_C2 = {0x283c30, 0x283c30, 0x283c30, 0xc8501e, 0xd89a24, 0x4a5e80};
int packKind = -1, packOwn = 0; array<string> pack_; const int SCR_TILL = 8, SCR_PACK = 9, STACK = 5; int packSel = -1;
bool loopThing(string h) { return h == "spray" || h == "brush" || h == "gauge" || h == "patch" || h == "wrench" || h == "light" || gearKind(h); }
int loopsUsed(int p) { int n = 0; for (uint i = 0; i < pack_.length() && n < PACK_LOOPS[p]; i++) if (loopThing(barHead(pack_[i]))) n++; return n; }
/// Slots left if that one were on your back now; below 0: what you have doesn't fit
int slotsLeft(int p) { return PACK_ROOM[p] - int(pack_.length()) + loopsUsed(p); }
int loopsLeft() { return packKind < 0 ? 0 : PACK_LOOPS[packKind] - loopsUsed(packKind); }
/// Room for one more; say what it is and the loops count too
int packFree(string h = "") { if (packKind < 0) return 0; int n = slotsLeft(packKind); return (n < 0 ? 0 : n) + (loopThing(h) ? loopsLeft() : 0); }
float packPace() { return packKind < 0 ? 1.f : PACK_PACE[packKind]; }
/// Not too heavy and not too long for a back
bool packable(string k) { return packableIn(k, packKind); }
bool packableIn(string k, int p) { int i = kindOf(k); float most = p < 0 ? 9.f : PACK_KG[p]; if (isWheel(k) || isTire(k) || isRim(k)) return false; if (k == "gascan") return most > 9.f; return i >= 0 ? KD_KG[i] <= most : k == "oil" || k == "coolant" || k == "atf" || k == "straps" || k == "radio" || k == "clutch_kit"; }
bool packMine(int i) { return i >= 0 && i < int(PACK_ID.length()) && (packOwn & (1 << i)) != 0; }
bool packFits(int i) { if (slotsLeft(i) < 0) return false; for (uint k = 0; k < pack_.length(); k++) { string h = barHead(pack_[k]); if (h != "food" && !loopThing(h) && !packableIn(h, i)) return false; } return true; }
/// Bought: on it goes, unless what you carry doesn't fit in it. The others stay yours and hang in the wardrobe
bool wearPack(int i)
{
    if (packMine(i)) { tell("You have one of those already" + (packKind == i ? "" : ", in your wardrobe"), true); return false; } packOwn |= 1 << i;
    if (packKind >= 0 && !packFits(i)) return true; packKind = i; lk[LK_CARRY] |= 2; sendLook(); return true;
}
/// The next one of yours, from the wardrobe. What you carry moves over with you
void swapPack(int way)
{
    int n = PACK_ID.length(), i = packKind; if (i < 0) { tell("Backpacks are sold at sports and hardware stores", true); return; } string no = "";
    for (int k = 1; k < n; k++) { i = (i + way + n) % n; if (!packMine(i)) continue; if (packFits(i)) { packKind = i; lk[LK_CARRY] |= 2; play("step_grass_1", pos, 0.4f); return; } no = PACK_SHORT[i]; }
    tell(no == "" ? "That's the only one you have" : "What you carry doesn't fit in the " + lower(no), true);
}
/// Into the backpack, or a pocket when there is none or it's full
bool stash(string s)
{
    if (barHead(s) == "food") { int n = parseInt(barPart(s, 4)); string k = barPart(s, 1); for (uint i = 0; i < pack_.length() && n > 0; i++) n = pileOn(pack_[i], k, n, i, true); for (int i = 2; i < BAR_N && n > 0; i++) n = pileOn(bar_[i], k, n, i, false); if (n <= 0) return true; s = foodOf(k, parseFloat(barPart(s, 2)), parseFloat(barPart(s, 3)), n); }
    if (packFree(barHead(s)) > 0) { pack_.insertLast(s); return true; } int f = barFree(); if (f < 0) return false; bar_[f] = s; return true;
}
int pileOn(string on, string k, int n, int i, bool inPack) { if (barHead(on) != "food" || barPart(on, 1) != k) return n; int has = parseInt(barPart(on, 4)), add = min(n, STACK - has); if (add <= 0) return n; string t = foodOf(k, parseFloat(barPart(on, 2)), parseFloat(barPart(on, 3)), has + add); if (inPack) pack_[i] = t; else bar_[i] = t; return n - add; }
int freeSpots() { int n = packFree(); for (int i = 2; i < BAR_N; i++) if (bar_[i] == "") n++; return n; }
void openPack() { packSel = -1; initComputer(); openScreen(SCR_PACK); play("step_grass_1", pos, 0.4f); }
void runPack(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; } standStill(); if (screenTime > 0.3f && ImGui::IsKeyPressed(KC_I, false)) { closeScreen(); endScreen(); return; }
    color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), key = rgb(0x2c3438), gold = rgb(0xf0b93c), dark = rgb(0x1b1608); vector2 sz(1180 * U, 700 * U), a = (DS - sz) * 0.5f; fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); fillBox(a, sz, rgb(0x15191b, 0.96f), 12.f);
    txt(F_HEAD, 44.f, a + vector2(32, 22) * U, ink, packKind < 0 ? "Pockets" : "Pockets and backpack"); float t = 104 * U, g = 10 * U; vector2 l = a + vector2(32, 100) * U; txt(F_BOLD, 21.f, l, dim, "POCKETS"); string go = "";
    for (int i = 2; i < BAR_N; i++) { vector2 p = l + vector2(((i - 2) % 2) * (t + g), 36 * U + ((i - 2) / 2) * (t + g)); if (packTile(p, t, bar_[i], packSel == i, "" + (i + 1))) packSel = bar_[i] == "" ? -1 : i; }
    vector2 r = a + vector2(306, 100) * U; txt(F_BOLD, 21.f, r, dim, packKind < 0 ? "NO BACKPACK" : upper(PACK_NAME[packKind])); if (packKind < 0) txt(F_TEXT, 22.f, r + vector2(0, 44 * U), dim, "Hardware and sports stores, supermarkets and gas\nstations sell them, from " + cash(PACK_COST[3]) + ". Room for snacks, fluids,\ntools and small parts.");
    else
    {
        array<int> slot, loop; for (uint i = 0; i < pack_.length(); i++) if (int(loop.length()) < PACK_LOOPS[packKind] && loopThing(barHead(pack_[i]))) loop.insertLast(i); else slot.insertLast(i);
        int rows = (PACK_ROOM[packKind] + 7) / 8; vector2 q = r + vector2(0, 44 * U + rows * (t * 0.94f + g)); if (PACK_LOOPS[packKind] > 0) txt(F_BOLD, 21.f, q, dim, "TOOL LOOPS");
        for (int i = 0; i < PACK_ROOM[packKind] + PACK_LOOPS[packKind]; i++) { bool hangs = i >= PACK_ROOM[packKind]; int n = hangs ? i - PACK_ROOM[packKind] : i, k = hangs ? (n < int(loop.length()) ? loop[n] : -1) : n < int(slot.length()) ? slot[n] : -1; vector2 p = (hangs ? q : r) + vector2((n % 8) * (t * 0.94f + g * 0.6f), 36 * U + (n / 8) * (t * 0.94f + g)); if (packTile(p, t * 0.94f, k >= 0 ? pack_[k] : "", k >= 0 && packSel == 100 + k, "")) packSel = k >= 0 ? 100 + k : -1; }
    }
    // the one you picked
    float y = a.y + sz.y - 118 * U; dl.AddLine(vector2(a.x + 32 * U, y), vector2(a.x + sz.x - 32 * U, y), color(1, 1, 1, 0.12f), 1.5f * U); string s = packSel >= 100 ? (packSel - 100 < int(pack_.length()) ? pack_[packSel - 100] : "") : packSel >= 2 ? bar_[packSel] : ""; vector2 b(a.x + 32 * U, y + 22 * U);
    if (s != "")
    {
        string h = barHead(s); bool inPack = packSel >= 100, tool_ = h == "spray" || h == "brush" || h == "gauge" || h == "patch" || h == "wrench" || h == "light" || gearKind(h); txt(F_BOLD, 26.f, b, ink, storeTitle(s)); txt(F_TEXT, 20.f, b + vector2(0, 36 * U), dim, storeNote(s)); float x = a.x + sz.x - 220 * U; vector2 q(158 * U, 54 * U); y += 28 * U;
        if (button(vector2(x - 0 * q.x, y), vector2(188, 54) * U, h == "food" ? "Throw away" : tool_ ? "" : "Set it down", key, ink, h == "food" || !tool_)) go = "drop"; x -= q.x + 12 * U;
        if (inPack ? barFree() >= 0 : packKind >= 0 && packFree(h) > 0) { if (button(vector2(x, y), q, inPack ? "To a pocket" : "To the pack", key, ink)) go = "move"; x -= q.x + 12 * U; }
        if (h == "food") { if (button(vector2(x, y), q, drinkable(barPart(s, 1)) ? "Drink it" : "Eat it", gold, dark)) go = "eat"; } else if (!tool_) { if (button(vector2(x, y), q, "Take in hand", gold, dark, carryId < 0)) go = "hold"; }
    }
    else { ItemClass@ c = carried(); if (@c != null && packable(info(c).kind)) { txt(F_BOLD, 24.f, b, ink, "In your hands: the " + itemTitle(info(c).kind)); if (button(vector2(a.x + sz.x - 402 * U, y + 28 * U), vector2(180, 54) * U, "Pack it", gold, dark, packFree() > 0)) go = "pack"; } else txt(F_TEXT, 21.f, b + vector2(0, 8 * U), dim, "Click something. The number keys use what is in your pockets."); if (button(vector2(a.x + sz.x - 210 * U, y + 28 * U), vector2(178, 54) * U, "Close", gold, dark)) go = "close"; }
    endScreen(); if (go != "") packGo(go, s);
}
bool packTile(vector2 p, float t, string s, bool on, string no) { vector2 z(t, t); fillBox(p, z, on ? rgb(0x35506a) : over(p, z) && s != "" ? rgb(0x2c3438) : rgb(0x20272a), 8.f); if (on) edgeBox(p, z, rgb(0xf0b93c), 8.f, 2.5f); if (s != "") thingPic(s, p, t); if (no != "") txt(F_BOLD, 17.f, p + vector2(7, 4) * U, color(1, 1, 1, 0.55f), no); return hit(p, z); }
void packGo(string go, string s)
{
    if (go == "close") { closeScreen(); return; } bool inPack = packSel >= 100; int i = inPack ? packSel - 100 : packSel;
    if (go == "pack") { ItemClass@ c = carried(); if (@c == null) return; Item@ it = info(c); pack_.insertLast(it.kind + "|" + num(it.cond) + "|" + look(it.c1, it.c2, it.dirt, it.fuel) + (it.deco == "" ? "" : "|" + it.deco)); destroyCarried(); play("pick", pos); saveSoon(); return; }
    if (!inPack && sprayAt == i) { tool = T_NONE; updateBar(); s = bar_[i]; } if (s == "") { packSel = -1; return; }
    if (go == "eat") { eatFood(s); string n = oneLess(s); if (inPack) { if (n == "") pack_.removeAt(i); else pack_[i] = n; } else bar_[i] = n; if (n == "") packSel = -1; saveSoon(); return; }
    if (go == "move") { if (inPack) { int f = barFree(); if (f < 0) return; bar_[f] = s; pack_.removeAt(i); } else { if (gunAt == i) { tool = T_NONE; gunAt = -1; } bar_[i] = ""; pack_.insertLast(s); } packSel = -1; play("pick", pos); saveSoon(); return; }
    if (inPack) pack_.removeAt(i); else bar_[i] = ""; packSel = -1; if (barHead(s) == "food") { play("pick", pos); saveSoon(); return; } handOut(s); if (go == "drop") putDown(); saveSoon(); closeScreen();
}
/// Out of a pocket, the pack or a cabinet, into your hands
void handOut(string s)
{
    ItemClass@ a = spawnItem(barHead(s), pos + fwd * 0.6f + vector3(0, 1.1f, 0), 0, parseFloat(barPart(s, 1))); if (@a == null) return; if (barPart(s, 5) != "") { paintItem(a, unColor(barPart(s, 2)), unColor(barPart(s, 3)), parseFloat(barPart(s, 4))); info(a).fuel = parseFloat(barPart(s, 5)); lvDressItem(a, barPart(s, 6)); }
    carryId = a.getId(); pickAt = -9.f; tool = T_NONE; play("pick", pos);
}
void savePack(LocalStorageClass@ d) { d.setInt("packKind", packKind); d.setInt("packOwn", packOwn); d.setInt("packs", pack_.length()); for (uint i = 0; i < pack_.length(); i++) d.setString("pack" + i, pack_[i]); }
void loadPack(LocalStorageClass@ d)
{
    pack_.resize(0); packKind = d.exists("packKind") ? d.getInt("packKind") : (lk[LK_CARRY] & 2) != 0 ? 0 : -1; if (packKind >= int(PACK_ID.length())) packKind = 2;      // from a newer version
    packOwn = packKind < 0 ? 0 : (d.exists("packOwn") ? clampI(d.getInt("packOwn"), 0, 0x3fffffff) : 0) | (1 << packKind); int n = d.exists("packs") ? d.getInt("packs") : 0; for (int i = 0; i < n && i < 48; i++) pack_.insertLast(d.getString("pack" + i));
}
void resetPack() { packKind = -1; packOwn = 0; pack_.resize(0); packSel = -1; emptyCart(); }

// ---------------------------------------------------------------- the counter of every small store: how many of what, then pay

class TillLine { string kind, name; int cost = 0, q = 0; TillLine() {} TillLine(string k, string n, int c) { kind = k; name = n; cost = c; } }
array<TillLine@> till; string tillName = "", tillNote = ""; int tillFrom = 0;
bool isDeed(string k) { return k == "alarm" || k.findFirst("fish:") == 0 || k.findFirst("metal:") == 0 || k == "look" || k == "covers" || k == "bed" || k == "repairs" || k == "tip"; }
void newTill(string name, string note) { till.resize(0); tillName = name; tillNote = note; initComputer(); }
void tillAdd(string k, string n, int c) { till.insertLast(TillLine(k, n, c)); }
int tillSum() { int s = 0; for (uint i = 0; i < till.length(); i++) s += till[i].q * till[i].cost; return s; }
string tillAbout(string k)
{
    if (k.findFirst("eat ") == 0) { array<string>@ f = k.split(" "); float q = parseFloat(f[1]), s = parseFloat(f[2]); return (q > 0.f ? "Quick hands, " + int(q / 60.f) + " min" : "") + (q > 0.f && s > 0.f ? ". " : "") + (s > 0.f ? "Run faster, " + int(s / 60.f) + " min" : ""); }
    int p = PACK_ID.find(k); if (p >= 0) return PACK_ABOUT[p]; return pocketThing(k) ? "For a pocket" : packable(k) ? (packKind >= 0 ? "Fits in your backpack" : "Fits in a backpack") : isDeed(k) ? "" : "Set down beside you";
}
void runTill(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; } standStill(); color ink = rgb(0xf1ece0), dim = rgb(0x9fa8a6), key = rgb(0x2c3438), gold = rgb(0xf0b93c), dark = rgb(0x1b1608); int n = till.length(), cols = n > 11 ? 2 : 1, rows = (n + cols - 1) / cols; float rh = 58.f, cw = 700.f; vector2 sz((cw * cols + 64.f + (cols - 1) * 26.f) * U, (rows * rh + 246.f) * U), a = (DS - sz) * 0.5f;
    fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); fillBox(a, sz, rgb(0x15191b, 0.96f), 12.f); txt(F_HEAD, 44.f, a + vector2(32, 20) * U, ink, tillName); txt(F_TEXT, 21.f, a + vector2(34, 74) * U, dim, tillNote); txtRight(F_HEAD, 34.f, a + vector2(sz.x - 32 * U, 26 * U), rgb(0x8be39b), cash(money)); string go = ""; bool food = false;
    for (int i = 0; i < n; i++)
    {
        TillLine@ t = till[i]; vector2 p = a + vector2(32 + (i / rows) * (cw + 26.f), 122 + (i % rows) * rh) * U, z(cw * U, (rh - 8) * U); bool eats = t.kind.findFirst("eat ") == 0, deed = isDeed(t.kind); fillBox(p, z, t.q > 0 ? rgb(0x26343c) : rgb(0x20272a), 8.f); float s = z.y;
        if (eats) foodPic(t.name, p + vector2(s * 0.62f, s * 0.5f), s * 0.8f); else if (PACK_ID.find(t.kind) >= 0) packPic(p + vector2(s * 0.62f, s * 0.5f), s * 0.9f, PACK_ID.find(t.kind)); else if (!deed) thingPic(t.kind == "air_gauge" ? "gauge" : t.kind, p + vector2(s * 0.12f, 0), s);
        txt(F_BOLD, 21.f, p + vector2(64, 4) * U, ink, t.name); txt(F_TEXT, 17.f, p + vector2(64, 28) * U, dim, tillAbout(t.kind)); txtRight(F_BOLD, 22.f, p + vector2(z.x - 176 * U, 13 * U), t.cost == 0 ? dim : ink, t.cost == 0 ? "" : cash(t.cost));
        if (deed) { if (button(p + vector2(z.x - 160 * U, 5 * U), vector2(152, 40) * U, t.kind == "tip" ? "Ask" : t.kind == "alarm" || t.kind.findFirst("fish:") == 0 || t.kind.findFirst("metal:") == 0 ? "Buy" : t.kind == "repairs" ? "Look at it" : "Go ahead", key, ink)) go = t.kind + "|" + t.cost; } else { int d = stepper(p + vector2(z.x - 160 * U, 3 * U), 152.f, t.q, key, ink, t.q > 0 ? gold : dim); if (d != 0) t.q = clampI(t.q + d, 0, PACK_ID.find(t.kind) >= 0 ? 1 : 20); if (eats && t.q > 0) food = true; }
    }
    float y = a.y + sz.y - 92 * U; int sum = tillSum(); txt(F_HEAD, 38.f, vector2(a.x + 34 * U, y + 8 * U), ink, "Total " + cash(sum)); if (sum > money) txt(F_BOLD, 20.f, vector2(a.x + 34 * U, y + 54 * U), rgb(0xe2523b), "More than you have"); float x = a.x + sz.x - 32 * U;
    x -= 150 * U; if (button(vector2(x, y), vector2(150, 58) * U, "Close", key, ink)) go = "close"; if (sum > 0) { x -= 192 * U; if (button(vector2(x, y), vector2(180, 58) * U, "Pay " + cash(sum), gold, dark, money >= sum)) go = "pay"; if (food) { x -= 232 * U; if (button(vector2(x, y), vector2(220, 58) * U, "Pay and eat here", rgb(0x2f6f4a), ink, money >= sum)) go = "here"; } }
    if (screenTime > 0.3f && ImGui::IsKeyPressed(KC_Q, false)) go = "close"; endScreen(); if (go == "") return; if (go == "close") { closeScreen(); return; } if (go == "pay" || go == "here") { tillPay(go == "here"); return; } closeScreen(); tillDeed(barHead(go), parseInt(barPart(go, 1)));
}
void packPic(vector2 c, float s, int k = 0)
{
    color a = rgb(int(PACK_C1[k])), b = rgb(int(PACK_C2[k])), m = rgb(0xc9d1d6);
    if (PACK_LOOK[k] == "pack_hip") { dl.AddLine(c + vector2(-0.46f, -0.08f) * s, c + vector2(0.46f, -0.08f) * s, m, 3 * U); dl.AddRectFilled(c + vector2(-0.34f, -0.18f) * s, c + vector2(0.34f, 0.22f) * s, a, 9 * U); dl.AddRectFilled(c + vector2(-0.20f, 0.00f) * s, c + vector2(0.20f, 0.17f) * s, b, 4 * U); return; }
    if (PACK_LOOK[k] == "pack_tool") { dl.AddLine(c + vector2(-0.14f, -0.42f) * s, c + vector2(-0.14f, -0.20f) * s, b, 5 * U); dl.AddLine(c + vector2(0.12f, -0.40f) * s, c + vector2(0.12f, -0.20f) * s, m, 3 * U); dl.AddLine(c + vector2(0.02f, -0.40f) * s, c + vector2(0.22f, -0.40f) * s, m, 4 * U); dl.AddRectFilled(c + vector2(-0.28f, -0.24f) * s, c + vector2(0.28f, 0.36f) * s, a, 3 * U); dl.AddRectFilled(c + vector2(-0.22f, 0.04f) * s, c + vector2(0.22f, 0.28f) * s, b, 2 * U); return; }
    if (PACK_LOOK[k] == "pack_frame") { dl.AddLine(c + vector2(-0.30f, -0.42f) * s, c + vector2(-0.30f, 0.44f) * s, m, 3 * U); dl.AddLine(c + vector2(0.30f, -0.42f) * s, c + vector2(0.30f, 0.44f) * s, m, 3 * U); dl.AddRectFilled(c + vector2(-0.27f, -0.28f) * s, c + vector2(0.27f, 0.22f) * s, a, 6 * U); dl.AddRectFilled(c + vector2(-0.36f, 0.24f) * s, c + vector2(0.36f, 0.42f) * s, b, 6 * U); dl.AddRectFilled(c + vector2(-0.34f, -0.44f) * s, c + vector2(0.34f, -0.31f) * s, rgb(0xd8b848), 5 * U); return; }
    dl.AddRectFilled(c + vector2(-0.26f, -0.30f) * s, c + vector2(0.26f, 0.36f) * s, rgb(0x3c5a46), 9 * U); dl.AddRectFilled(c + vector2(-0.19f, 0.04f) * s, c + vector2(0.19f, 0.30f) * s, rgb(0x283c30), 5 * U); dl.AddLine(c + vector2(-0.12f, -0.30f) * s, c + vector2(0.12f, -0.30f) * s, rgb(0xb98548), 4 * U);
}
void tillPay(bool here)
{
    int sum = tillSum(), need = 0; if (money + 0.01f < sum) { tell("That's " + cash(sum) + ". You have " + cash(money), true); return; } int will = packKind, tools = 0; string worn = "", kept = ""; for (uint i = 0; i < till.length(); i++) { int p = PACK_ID.find(till[i].kind); if (p >= 0 && till[i].q > 0 && !packMine(p) && (will < 0 || packFits(p))) will = p; }
    int room = freeSpots() - packFree() + (will < 0 ? 0 : clampI(slotsLeft(will), 0, 99)), hooks = will < 0 ? 0 : PACK_LOOPS[will] - loopsUsed(will);
    for (uint i = 0; i < till.length(); i++) if (till[i].q > 0) { if (till[i].kind.findFirst("eat ") == 0) need += here ? 0 : (till[i].q + STACK - 1) / STACK; else if (pocketThing(till[i].kind)) tools += till[i].q; } need += clampI(tools - hooks, 0, 99); if (need > room) { tell(packKind < 0 ? "Your pockets won't hold all that. A backpack would" : "Your backpack won't hold all that", true); return; }
    int beside = 0, packed = 0; float back = 0.f; money -= sum; for (int turn = 0; turn < 2; turn++) for (uint i = 0; i < till.length(); i++)
    {
        TillLine@ t = till[i]; if (t.q <= 0) continue; int p = PACK_ID.find(t.kind); if (p >= 0) { if (turn == 0 && !wearPack(p)) back += t.cost; else if (turn == 0) { if (packKind == p) worn = PACK_SHORT[p]; else kept = PACK_SHORT[p]; } if (turn == 0) t.q = 0; continue; } if (turn == 0) continue;      // first the pack, then what goes into it
        if (t.kind.findFirst("eat ") == 0) { array<string>@ f = t.kind.split(" "); string s = foodOf(t.name, parseFloat(f[1]), parseFloat(f[2]), 1); if (here) eatFood(s); for (int k = 0; k < t.q && !here; k++) { if (!stash(s)) back += t.cost; else packed++; } }
        else for (int k = 0; k < t.q; k++) { if (pocketThing(t.kind)) { if (!toPocket(t.kind)) back += t.cost; else packed++; } else if (packable(t.kind) && packFree() > 0) { pack_.insertLast(t.kind + "|1|" + look(PRIMER, PRIMER, 0.f, 0.f)); packed++; } else if (setBeside(t.kind)) beside++; else back += t.cost; } t.q = 0;
    }
    money += back; play("cash"); closeScreen(); saveSoon(); if (here && beside == 0 && packed == 0) return; if (beside == 0 && packed == 0 && back > 0.f && worn == "" && kept == "") return;
    if (beside == 0 && packed == 0 && (worn != "" || kept != "")) { good(worn != "" ? "You have the " + lower(worn) + " on" + (packOwn != (1 << packKind) ? ". What you had is in your wardrobe" : "") : "The " + lower(kept) + " is in your wardrobe: what you carry doesn't fit in it"); return; } good((packed > 0 ? (packKind >= 0 ? "In your backpack" : "In your pockets") + (beside > 0 ? ", the rest is right beside you" : "") : "It's right beside you") + (back > 0.f ? ". " + cash(back) + " back for what didn't work out" : ""));
}
/// On the floor around you, one next to the other
bool setBeside(string k)
{
    vector3 r(-fwd.z, 0, fwd.x), at = pos; bool ok = false; for (int ring = 0; ring < 3 && !ok; ring++) for (int n = 0; n < 7 && !ok; n++) { float a = (n - 3) * 0.62f + 3.14159f; vector3 d = fwd * cos(a) + r * sin(a); at = pos + d * (0.95f + 0.55f * ring); at.y = game.getSurfaceHeight(pos + d * (0.95f + 0.55f * ring) + vector3(0, 0.4f, 0)); if (abs(at.y - pos.y) > 0.25f) continue; ok = true; for (uint i = 0; i < things.length() && ok; i++) if (flat(things[i].getPosition(), at) < 0.5f && abs(things[i].getPosition().y - at.y) < 1.f) ok = false; }
    if (!ok) at = pos + fwd * 0.9f; ItemClass@ a = spawnItem(k, at + vector3(0, 0.04f, 0), 0.f); if (@a == null) return false; if (kindOf(k) >= 0) paintItem(a, isWheel(k) ? STOCK1 : PRIMER, isWheel(k) ? STOCK2 : PRIMER, 0.f); return true;
}
void tillDeed(string k, int cost)
{
    if (k == "repairs") { openRepairs(); return; } if (k == "tip") { askTip(); return; }
    if (k == "bed" && wantedNow()) { bad("Not with the police looking for you"); return; } if (cost > 0 && !spend(cost, k == "bed" ? "the room" : "that")) return;
    if (fishBuy(k) || metalBuy(k)) return; if (k == "alarm") { theTrouble.buyAlarm(); return; }
    if (k == "covers") { closeScreen(); cast<Furniture>(featureOf("furn")).openStore(true); return; }
    if (k == "look") { wardSpot = pos; vector3 l = game.roomPointLook(shopRoom, "clerk"); wardFront = l; @wardHome = null; openWardrobe(); }
    else if (k == "bed") { vector3 l = game.roomPointLook(shopRoom, "sleep"); bedFoot = game.roomPoint(shopRoom, "sleep") - l * 0.2f + vector3(0, 0.62f, 0); bedDir = l * -1.f; bedSide = vector3(-l.z, 0, l.x); startNap(1, null); } saveSoon();
}

// ---------------------------------------------------------------- putting things on shelves, benches and counters

vector3 shelfAt; bool shelfOk = false; float shelfTick = 0.f;
/// Is the crosshair on something flat above the floor, within reach? Then what you hold goes there
bool shelfAimed(ItemClass@ c)
{
    shelfTick -= frameTime; if (shelfTick > 0.f) return shelfOk; shelfTick = 0.08f; shelfOk = false; vector3 h = heldHalf(c), eye = game.getCameraPosition(), d = game.getCameraDirection(); float deep = min(h.x, h.z), last = -1.f; vector3 into(d.x, 0, d.z); into.normalise();
    for (float t = 0.35f; t < 5.f; t += 0.045f)
    {
        vector3 p = eye + d * t; float r = flat(p, pos); if (r > 1.75f) { if (t > 1.f && last > 0.f && r > last) break; last = r; continue; } last = r; if (p.y < pos.y + 0.2f) break; float s = game.getSurfaceHeight(p + vector3(0, 0.03f, 0)); if (s < pos.y + 0.28f || s > pos.y + 2.1f || p.y - s > 0.09f) continue;
        for (float in_ = deep + 0.02f; in_ >= 0.f; in_ -= 0.06f) { vector3 q = p + into * in_; float s2 = game.getSurfaceHeight(vector3(q.x, s + 0.10f, q.z)); if (abs(s2 - s) > 0.02f) continue; shelfAt = vector3(q.x, s, q.z); shelfOk = true; for (uint i = 0; i < things.length(); i++) if (things[i].getId() != c.getId() && flat(things[i].getPosition(), shelfAt) < 0.10f && abs(things[i].getPosition().y - s) < 0.4f) shelfOk = false; return shelfOk; }
        return false;
    }
    return false;
}
void putOnShelf(ItemClass@ c)
{
    vector3 h = heldHalf(c); string k = info(c).kind; carryId = -1; vector3 d(shelfAt.x - pos.x, 0, shelfAt.z - pos.z); float turn = atan2(-d.z, d.x) * 57.29578f; if (hTurn == 0.f && hTip == 0) c.carryTo(shelfAt + vector3(0, h.y + 0.008f, 0), yawQ(h.z > h.x ? turn : turn + 90.f)); else c.carryTo(shelfAt + vector3(0, h.y + 0.008f, 0), heldTurn(c)); play(dropSound(k), shelfAt, 0.6f); game.personTouch(shelfAt + vector3(0, h.y, 0), 0.45f); saveSoon(); shelfTick = 0.f;
}
