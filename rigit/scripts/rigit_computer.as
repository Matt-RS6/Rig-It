// Rig It: the shop computer. A desktop with a row of stores; everything they sell is for the Solide U1500 on your lift.

class Store
{
    string name, sub, url; color bg, fg, tag; array<int> groups; string iconKind;
    Store() {} Store(string n, string s, string u, color b, color f, color t, array<int> g, string ic) { name = n; sub = s; url = u; bg = b; fg = f; tag = t; groups = g; iconKind = ic; }
}
const int GRP_FRAMES = 100, GRP_SUPPLY = 101, GRP_PAINT = 102, GRP_TRUCK = 103;
array<Store@> stores; bool pcReady = false; Ogre::TexturePtr texParts, texLay, texPartsK, texLayK, texDesk;
int site = -1, chip = 0; float scrollY = 0.f, scrollTo = 0.f, pageH = 0.f; string glow = ""; float glowTime = 0.f; bool xray = false, engTab = false;
array<string> siteWas; const float BARH = 62.f, DOCKW = 262.f;

void initComputer()
{
    if (pcReady && stores.length() > 6)      // the shops know what you drive
    {
        bool ku = isKumo(rig); stores[6].name = "My " + makeName(rig); stores[6].sub = "What is on your " + carWord(rig) + ", and what it needs"; stores[0].name = ku ? "Morizaki Direct" : "Solide Parts Direct"; stores[0].sub = ku ? "Genuine body and interior parts" : "Genuine cab and body panels"; stores[0].url = ku ? "morizakidirect.com/kumo" : "solideparts.com/u1500"; stores[0].iconKind = ku ? "k_nose" : "nose";
    }
    if (pcReady) return; pcReady = true; texPartsK = loadTex("rigit_ui_parts_k.png"); texLayK = loadTex("rigit_ui_layers_k.png"); texParts = loadTex("rigit_ui_parts.png"); texLay = loadTex("rigit_ui_layers.png"); texDesk = loadTex("rigit_ui_desk.jpg"); if (!mapReady) texIcon = loadTex("rigit_ui_icons.png");
    color w(1, 1, 1, 1); array<int> a = {0, 2}, b = {1}, c = {GROUPS.find("Engines"), 3, 4}, d = {GRP_FRAMES, 5, 6}, e = {GRP_SUPPLY}, f = {GRP_PAINT}, g = {GRP_TRUCK};
    stores.insertLast(Store("Solide Parts Direct", "Genuine cab and body panels", "solideparts.com/u1500", rgb(0x9c2620), w, rgb(0xf6d9d2), a, "nose"));
    stores.insertLast(Store("Long Haul Beds", "A bed for every line of work", "longhaulbeds.com/solide-u1500", rgb(0x2b5140), w, rgb(0xd3e6da), b, "bed_long"));
    stores.insertLast(Store("Torque Barn", "Engines, gearboxes and axles", "torquebarn.com/solide/u1500", rgb(0xefb52a), rgb(0x1d1d1f), rgb(0x3a3012), c, "engine_v8"));
    stores.insertLast(Store("Hollis Chassis", "Frames, suspension and brakes", "hollischassis.com/u1500", rgb(0x24496b), w, rgb(0xd0e0ee), d, "coil"));
    stores.insertLast(Store("Corner Supply", "Wheels, brake pads and fuel", "cornersupply.com", rgb(0xcf5a26), w, rgb(0xfbe2d6), e, "wheel"));
    stores.insertLast(Store("Color Shack", "Spray paint for the body, dye for the inside", "colorshack.com/cans", rgb(0x54307a), w, rgb(0xe4d8f0), f, ""));
    stores.insertLast(Store("My U1500", "What is on your truck, and what it needs", "garage/mine", rgb(0x1f3a44), w, rgb(0xcfdde2), g, "truck"));
}
// ---------------------------------------------------------------- which of your cars you shop for
Rig@ pcRig = null, pcWas = null, pcReal = null;      // pcReal: the one you drive, while the shop is on the screen and `rig` is the one you picked
/// All that are yours, the one you drive first
array<Rig@>@ myRigs() { array<Rig@> a; a.insertLast(@pcReal != null ? pcReal : rig); for (uint i = 0; i < fleet.length(); i++) if (fleet[i].friend == "" || !coopOn || fleet[i].friend == game.coopSelf()) a.insertLast(fleet[i].r); return a; }
Rig@ pcCar() { if (!(pcWas is rig)) { @pcWas = rig; @pcRig = null; } if (@pcRig != null) { array<Rig@>@ a = myRigs(); for (uint i = 0; i < a.length(); i++) if (a[i] is pcRig) return pcRig; @pcRig = null; } return rig; }
string carName(const Rig@ r) { if (r.kind[S_CAB] == "") return "U1500, bare frame"; string c = kindTitle(r.kind[S_CAB]); return isKumo(r) ? c.substr(0, c.length() - 5) : "U1500, " + lower(c); }
void openComputer() { @pcRig = null; inStore = -1; emptyCart(); initComputer(); openScreen(SCR_SHOP); goSite(-1); }
void goSite(int s, int c = 0) { keyFresh(); site = s; chip = c; scrollY = scrollTo = 0.f; }
/// Open the store that sells this and point at it
void goPart(string k)
{
    int g = SUPPLY.find(k) >= 0 ? GRP_SUPPLY : KD_GROUP[kindOf(k)]; for (uint i = 0; i < stores.length(); i++) if (stores[i].groups.find(g) >= 0) { if (inStore >= 0 && int(i) != inStore) { tell("They don't carry that here. The computer in your garage finds it", true); return; } goSite(i); glow = k; glowTime = 2.6f; }
}

// ---------------------------------------------------------------- what it knows about your truck

string groupName(int g) { return g == GRP_FRAMES ? "Frames" : g < int(GROUPS.length()) ? (g == 0 && isKumo(rig) ? "Inside" : GROUPS[g]) : "All"; }
int lying(string k) { int n = 0; for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == k && cargoIds.find(things[i].getId()) < 0 && !isStationCan(things[i])) n++; return n; }
bool slotUsed(int s, Rig@ r = null)                      // does this truck (or the one given) have the place at all?
{
    return hasPlace(@r == null ? rig : r, s);
}
string wantFor(int s)                                    // what to put back in an empty or worn place
{
    if (rig.has(s)) return rig.kind[s]; if (behindSeat(s)) { array<string> a = roomFor(rig.kind[S_CAB], s); for (uint i = 0; i < a.length(); i++) if (a[i] != "-") return a[i]; }
    if (onMotor(s)) return motorPart(rig.has(S_ENGINE) ? rig.kind[S_ENGINE] : isKumo(rig) ? "engine_224p" : "engine_i4", s);
    for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && suits(rig, KD_ID[k]) && (s != S_DIFF || KD_ID[k] == "diff_342") && (s != S_BED || units(rig.kind[S_CAB]) + KD_UNITS[k] == rig.frame || rig.frame == 3)) return KD_ID[k];
    for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0) return KD_ID[k]; return "";
}
const color S_OK = rgb(0x2f8f5b), S_WARN = rgb(0xb8740c), S_BAD = rgb(0xc03a26), S_DIM = rgb(0x6b747c);
void fitState(string k, string &out t, color &out c)
{
    int i = kindOf(k); if (i < 0) { t = lying(k) > 0 ? "You have " + lying(k) + " at the garage" : isTire(k) ? (wheelFrom(rimOf(rig.kind[S_WHEEL[0]]), k) != "" ? "Fits the rims you have on" : "For rims of " + TR_DIA[max(0, tireNo(k))] + " inches") : HC_ITEM.find(k) >= 0 ? "For steel rims of " + k.substr(7) + " inches" : pocketThing(k) ? "Goes in your pocket" : "Fits anything"; c = isTire(k) && wheelFrom(rimOf(rig.kind[S_WHEEL[0]]), k) != "" ? S_OK : S_DIM; return; }
    if (behindSeat(KD_FIT[i][0])) { insideState(k, t, c); return; }
    int miss = 0, on = 0, used = 0, first = -1; float worst = 1.f;
    for (uint n = 0; n < KD_FIT[i].length(); n++) { int s = KD_FIT[i][n]; if (first < 0) first = s; if (!slotUsed(s)) continue; used++; if (!rig.has(s)) miss++; else if (rig.kind[s] == k) { on++; if (rig.cond[s] < worst) worst = rig.cond[s]; } }
    int have = lying(k); string spare = have > 0 ? ", " + have + " on hand" : "";
    string no = closedBody(rig.kind[S_CAB]) && first == S_BED ? "your " + bodyWord(rig.kind[S_CAB]) + " takes the whole frame" : !suits(rig, k) && !(first == S_TAILGATE && !rig.has(S_BED)) ? needText(rig, k) : "";
    if ((used == 0 || no != "") && on == 0) { t = no == "" ? "Your " + carWord(rig) + " has no place for it" : upper(no.substr(0, 1)) + no.substr(1); c = S_DIM; return; }
    if (first == S_CAB || first == S_BED) { string f = fitNote(i); if (f != "" && on == 0) { t = f.substr(3, f.length() - 4); t = upper(t.substr(0, 1)) + t.substr(1); c = S_WARN; return; } }
    if (!suitsMotor(rig.kind[S_ENGINE], k)) { t = "Not for your " + lower(kindTitle(rig.kind[S_ENGINE])); c = S_DIM; return; }
    if (isWheel(k) && on == 0) { string f = wheelNote(rig, k); if (f != "") { t = f + spare; c = S_WARN; return; } }
    if (miss > 0 && slOpt(rig, first)) { t = (on > 0 ? "On " + on + " corner" + (on > 1 ? "s" : "") + ", fits " + miss + " more" : "Fits your " + carWord(rig)) + spare; c = S_OK; return; }
    if (miss > 0) { t = (KD_FIT[i].length() > 1 ? "Missing on " + miss + " corner" + (miss > 1 ? "s" : "") : "Missing on your " + carWord(rig)) + spare; c = have >= miss ? S_OK : S_BAD; return; }
    if (on > 0) { t = "On your " + carWord(rig) + ", " + (on > 1 ? "worst at " : "") + pct(worst) + spare; c = worst < 0.25f ? S_BAD : worst < 0.5f ? S_WARN : S_OK; return; }
    t = "Fits. You have the " + lower(kindTitle(rig.kind[first])); c = S_OK;
}
/// Rear seats, the bed, the hatch: which bodies they are for, and whether they are in
void insideState(string k, string &out t, color &out c)
{
    int have = lying(k), at = -1, on = -1; for (uint n = 0; n < KD_FIT[kindOf(k)].length(); n++) { int s = KD_FIT[kindOf(k)][n]; if (roomFor(rig.kind[S_CAB], s).find(k) >= 0) at = s; if (rig.kind[s] == k) on = s; } string spare = have > 0 ? ", " + have + " on hand" : "";
    if (on >= 0) { t = "In your " + carWord(rig) + ", " + pct(rig.cond[on]) + spare; c = S_OK; return; }
    if (at < 0) { t = (KD_FIT[kindOf(k)][0] == S_HATCH ? "For SUV bodies" : KD_FIT[kindOf(k)][0] == S_SLEEPER ? "Needs an SUV or van body" : "Doesn't fit your " + lower(kindTitle(rig.kind[S_CAB]))) + spare; c = S_DIM; return; }
    t = (rig.has(at) ? "Fits. You have the " + lower(kindTitle(rig.kind[at])) : at == S_SLEEPER && (rig.has(S_SEAT2) || rig.has(S_SEAT3)) ? "Fits with the rear seats out" : "Fits, that place is empty") + spare; c = S_OK;
}
array<int> needs;                                        // empty or worn places, worst first
void findNeeds()
{
    needs.resize(0); for (int pass = 0; pass < 3; pass++) for (uint s = 0; s < NS; s++) { if (!slotUsed(s) || (slOpt(rig, s) && !rig.has(s))) continue; float c = rig.has(s) ? rig.cond[s] : -1.f; if (pass == 0 ? c < 0.f : pass == 1 ? c >= 0.f && c < 0.25f : c >= 0.25f && c < 0.45f) needs.insertLast(s); }
}

// ---------------------------------------------------------------- buying

void buyPart(string k)
{
    float c = floor(kindCost(k) * storeCut() + 0.5f); if (money + 0.01f < c) { tell("That's " + cash(c) + ". You have " + cash(money), true); return; }
    money -= c; saveSoon(); if (inStore >= 0 ? !handOver(k) : !deliver(k)) { money += c; tell(flashText, true); flashTime = 0.f; return; }
    play("cash");
    tell(kindName(k) + (phoneShop ? " is on its way" : pocketThing(k) ? " is in your pocket" : inStore >= 0 ? " is waiting out front" : onFloor(k) ? " is on the floor" : " is on the shelf")); flashTime = 0.f;
}
void buyFrame(int n)
{
    BeamClass@ t = actorById(rig.id); float c = frameCost(n);
    if (@t == null || !((flat(t.getVehiclePosition(), gLift) < 8.f && shopMine()) || @garageOver(t.getVehiclePosition()) != null)) { tell("Bring the truck into the garage first", true); return; }
    if (units(rig.kind[S_CAB]) + units(rig.kind[S_BED]) > n) { tell("Your " + lower(kindTitle(rig.kind[S_CAB])) + " and " + lower(kindTitle(rig.kind[S_BED])) + " don't fit on it", true); return; }
    if (closedBody(rig.kind[S_CAB])) { if (isKumo(rig)) { tell("A Kumo has no frame", true); return; } tell("Your " + bodyWord(rig.kind[S_CAB]) + " only fits the frame it was made for. It has to come off first", true); return; }
    if (money + 0.01f < c) { tell("That's " + cash(c) + ". You have " + cash(money), true); return; }
    money -= c; play("cash"); saveSoon(); swapFrame(rig, n); tell(FRAME_TITLE[n] + " frame fitted, everything back on it"); flashTime = 0.f;
}

// ---------------------------------------------------------------- the screen

void artPic(string k, vector2 a, vector2 size)           // a product picture, as big as fits
{
    k = pictured(k); int i = ART.find(k); bool ku = i < 0; if (ku) i = KART.find(k); if (i < 0) return; float sheet = ku ? KART_SHEET : ART_SHEET, s = size.x / ART_W; if (size.y / ART_H < s) s = size.y / ART_H; vector2 d(ART_W * s, ART_H * s), p = a + (size - d) * 0.5f; vector2 u((i % ART_COLS) * ART_W / 2048.f, (i / ART_COLS) * ART_H / sheet);
    dl.AddImage(ku ? texPartsK : texParts, p, p + d, u, u + vector2(ART_W / 2048.f, ART_H / sheet), color(1, 1, 1, 1));
}
void sprayCan(vector2 c, float h, color col)
{
    float w = h * 0.36f; h *= U; w *= U; vector2 a = c - vector2(w * 0.5f, h * 0.5f);
    dl.AddRectFilled(a + vector2(w * 0.36f, 0), a + vector2(w * 0.64f, h * 0.10f), rgb(0xe9ecef), 2 * U); dl.AddRectFilled(a + vector2(w * 0.12f, h * 0.09f), a + vector2(w * 0.88f, h * 0.27f), col, 5 * U);
    dl.AddRectFilled(a + vector2(0, h * 0.27f), a + vector2(w, h), rgb(0xd9dee2), 6 * U); dl.AddRectFilled(a + vector2(0, h * 0.44f), a + vector2(w, h * 0.86f), col); dl.AddRectFilled(a + vector2(w * 0.72f, h * 0.27f), a + vector2(w, h), color(0, 0, 0, 0.13f), 6 * U);
}
void siteIcon(int i, vector2 a, float s)                 // rounded tile in the store's color with something it sells
{
    fillBox(a, vector2(s, s) * U, stores[i].bg, 13); string k = stores[i].iconKind; vector2 z(s * U, s * U);
    if (k == "truck") icon(7, 0, a + z * 0.5f, s * 0.92f); else if (k == "") sprayCan(a + z * 0.5f, s * 0.74f, rgb(0xf09a3e)); else artPic(k, a - z * 0.10f, z * 1.2f);
}
void runShop(float dt) { Rig@ was = rig, at = pcCar(); @pcReal = was; @rig = at; initComputer(); shopScreen(dt); if (rig is at) @rig = was; @pcReal = null; }      // for as long as the screen takes, the car you picked is the car
void shopScreen(float dt)
{
    keysHere(); if (!beginScreen(dt)) { endScreen(); return; }
    if (screenTime > 0.25f && ImGui::IsKeyPressed(KC_BACKSPACE, false)) { play("click"); keyFresh(); if (phoneShop) { closeScreen(); endScreen(); openScreen(thePhone.number); thePhone.go("parts"); return; } if (site >= 0 && inStore < 0) goSite(-1); else { closeScreen(); endScreen(); return; } }
    standStill(); if (glowTime > 0.f) glowTime -= dt; else glow = ""; findNeeds();
    // desktop
    dl.AddImage(texDesk, vector2(0, 0), DS, vector2(0, 0), vector2(0.18f, 1), color(1, 1, 1, 1));       // the empty side of the picture; your own car stands on it
    float bar = BARH * U, dock = DOCKW * U; vector2 win(dock, 24 * U), wins(DS.x - dock - 24 * U, DS.y - bar - 48 * U);
    // dock
    float y = 24 * U; color w(1, 1, 1, 1);
    for (int i = 0; i < int(stores.length()); i++)
    {
        if (inStore >= 0 && i != inStore && i != 6) continue; if (phoneShop && stores[i].iconKind == "") continue;
        if (i == 6) { dl.AddLine(vector2(30 * U, y + 5 * U), vector2(dock - 30 * U, y + 5 * U), color(1, 1, 1, 0.22f), U); y += 18 * U; }
        vector2 a(14 * U, y), s(dock - 28 * U, 98 * U); bool on = site == i, h = over(a, s); if (on || h) fillBox(a, s, color(1, 1, 1, on ? 0.20f : 0.10f), 10);
        siteIcon(i, a + vector2(10, 12) * U, 74); array<string>@ q = stores[i].name.split(" "); string l1 = q[0], l2 = ""; for (uint n = 1; n < q.length(); n++) { if (l2 == "" && (l1 + " " + q[n]).length() < 12 && q.length() > 2) l1 += " " + q[n]; else l2 += (l2 == "" ? "" : " ") + q[n]; }
        txt(F_BOLD, 21, a + vector2(97, l2 == "" ? 37 : 24) * U, w, l1); if (l2 != "") txt(F_BOLD, 21, a + vector2(97, 49) * U, w, l2);
        if (i == 6 && needs.length() > 0) { vector2 c = a + vector2(80, 18) * U; dl.AddCircleFilled(c, 13 * U, rgb(0xd8402c), 20); txtMid(F_BOLD, 17, c, w, "" + needs.length()); }
        if (hit(a, s)) goSite(i); y += 104 * U;
    }
    if (site < 0 && inStore >= 0) { closeScreen(); endScreen(); return; } if (site < 0) home(win, wins); else { window(win, wins); }
    // task bar
    vector2 tb(0, DS.y - bar); fillBox(tb, vector2(DS.x, bar), rgb(0x12191d)); if (button(tb + vector2(14, 9) * U, vector2(170, 44) * U, "Log off", rgb(0x33424b), w)) closeScreen();
    txt(F_TEXT, 20, tb + vector2(204, 20) * U, rgb(0x8d9aa3), inStore >= 0 ? stores[inStore].name + ", " + storeOf.town + ". Eight percent off if you haul it yourself" : "Parts computer"); string clock = clockText();
    txtRight(F_BOLD, 22, tb + vector2(DS.x - 22 * U, 18 * U), w, clock); float cx = DS.x - 22 * U - wide(F_BOLD, 22, clock) - 30 * U; txtRight(F_HEAD, 34, tb + vector2(cx, 10 * U), rgb(0x8be39b), cash(money));
    if (screenTime > 0.3f && ImGui::IsKeyPressed(KC_Q, false)) closeScreen();
    endScreen();
}
/// Nothing open yet: a welcome over the desktop picture, with what the truck needs
void home(vector2 a, vector2 s)
{
    color w(1, 1, 1, 1); txt(F_HEAD, 84, a + vector2(26, 14) * U, w, isKumo(rig) ? "Morizaki Kumo" : "Solide U1500"); txt(F_TEXT, 27, a + vector2(30, 112) * U, rgb(0xcfe0e4), truckLine());
    { float len = rig.tail() + 1.15f + (rig.kind[S_BED] == "bed_tow" ? 1.25f : 0.f), P = min(190.f * U, (s.x - 560 * U) / len); vector2 org(a.x + s.x - 30 * U - (len - 1.0f) * P, a.y + s.y * 0.80f); fillBox(vector2(org.x - 1.05f * P, org.y - 7 * U), vector2(len * P, 13 * U), color(0, 0, 0, 0.28f), 7); carPicture(org, P); }
    array<Rig@>@ all = myRigs(); if (inStore >= 0 || all.length() > 1)
    {
        vector2 q = a + vector2(28 * U, s.y - 58 * U); txt(F_TEXT, 20, q - vector2(0, 30 * U), rgb(0xcfe0e4), "Shop for"); for (uint i = 0; i < all.length(); i++) { string n_ = carName(all[i]); vector2 z_(wide(F_BOLD, 21, n_) + 34 * U, 46 * U); if (q.x + z_.x > a.x + s.x) break; bool on = all[i] is rig; if (button(q, z_, n_, on ? rgb(0xe8eef0) : rgb(0x2b4651), on ? rgb(0x152a33) : w)) @pcRig = all[i]; q.x += z_.x + 10 * U; }
    }
    vector2 c(420 * U, 0); int n = needs.length() > 6 ? 6 : int(needs.length()); vector2 p = a + vector2(28, 176) * U; float h = n == 0 ? 116.f : 74.f + n * 58.f + (int(needs.length()) > n ? 34.f : 0.f); vector2 z(480 * U, h * U);
    fillBox(p, z, rgb(0xf6f4ee, 0.97f), 10); txt(F_HEAD, 34, p + vector2(22, 14) * U, rgb(0x20282d), n == 0 ? "Nothing to fix" : "Your " + carWord(rig) + " needs"); vector2 r = p + vector2(22, 64) * U;
    if (n == 0) txt(F_TEXT, 21, r, S_DIM, "Every part is on and in good shape.");
    for (int i = 0; i < n; i++)
    {
        int q = needs[i]; string k = wantFor(q); bool have = lying(k) > 0; txt(F_BOLD, 22, r + vector2(0, 3) * U, rgb(0x20282d), slTitle(rig, q)); txt(F_TEXT, 19, r + vector2(0, 28) * U, have ? S_OK : rig.has(q) ? S_WARN : S_BAD, have ? "New one on hand" : rig.has(q) ? "Worn, " + pct(rig.cond[q]) + " left" : "Missing");
        if (!have && button(r + vector2(306, 5) * U, vector2(130, 42) * U, "Find it", rgb(0x1f5a78), w)) goPart(k); r.y += 58 * U;
    }
    if (int(needs.length()) > n && button(r + vector2(0, -2) * U, vector2(240, 30) * U, "See all " + needs.length(), rgb(0xf6f4ee, 0), rgb(0x1f5a78))) goSite(6);
}
string truckLine() { if (isKumo(rig)) return "Morizaki " + kindTitle(rig.kind[S_CAB]).substr(0, kindTitle(rig.kind[S_CAB]).length() - 5) + ", " + (rig.has(S_ENGINE) ? lower(kindTitle(rig.kind[S_ENGINE])) : "no engine"); return FRAME_TITLE[rig.frame] + " frame, " + (rig.has(S_CAB) ? lower(kindTitle(rig.kind[S_CAB])) : "no cab") + ", " + (closedBody(rig.kind[S_CAB]) ? "" : (rig.has(S_BED) ? lower(kindTitle(rig.kind[S_BED])) : "no bed") + ", ") + (rig.has(S_LIFT) ? lower(kindTitle(rig.kind[S_LIFT])) + ", " : "") + (rig.has(S_ENGINE) ? lower(kindTitle(rig.kind[S_ENGINE])) : "no engine"); }

void window(vector2 a, vector2 s)
{
    Store@ st = stores[site]; color w(1, 1, 1, 1); fillBox(a + vector2(8, 10) * U, s, color(0, 0, 0, 0.35f), 10); fillBox(a, s, rgb(0xf4f2ec), 10);
    // title and address bar
    fillBox(a, vector2(s.x, 52 * U), rgb(0xdfe2e4), 10, 3); vector2 ad = a + vector2(74, 8) * U; if (button(a + vector2(12, 8) * U, vector2(50, 36) * U, "<", rgb(0xc7ccd0), rgb(0x2a3238))) goSite(-1);
    fillBox(ad, vector2(s.x - 146 * U, 36 * U), w, 18); txt(F_TEXT, 20, ad + vector2(18, 7) * U, rgb(0x4a555d), st.url); if (button(vector2(a.x + s.x - 60 * U, a.y + 8 * U), vector2(48, 36) * U, "X", rgb(0xc7ccd0), rgb(0x2a3238))) { goSite(-1); return; }
    // store band
    vector2 b = a + vector2(0, 52 * U); float bh = 112 * U; fillBox(b, vector2(s.x, bh), st.bg); txt(F_HEAD, 60, b + vector2(34, 10) * U, st.fg, st.name); txt(F_TEXT, 22, b + vector2(36, 74) * U, st.tag, st.sub);
    string l = isKumo(rig) ? "For your Morizaki Kumo" : "For your Solide U1500"; array<Rig@>@ mine_ = myRigs();
    if (mine_.length() < 2) txtRight(F_BOLD, 22, b + vector2(s.x - 34 * U, 28 * U), st.fg, l);
    else { l = "For your " + carName(rig) + "  >"; vector2 z_(wide(F_BOLD, 22, l) + 32 * U, 40 * U); if (button(b + vector2(s.x - 34 * U - z_.x, 14 * U), z_, l, fade(st.fg, 0.18f), st.fg, true, 20, 22)) { int at_ = 0; for (uint i = 0; i < mine_.length(); i++) if (mine_[i] is rig) at_ = i; @pcRig = mine_[(at_ + 1) % mine_.length()]; } }
    txtRight(F_TEXT, 19, b + vector2(s.x - 34 * U, 58 * U), st.tag, truckLine());
    vector2 pa(a.x, b.y + bh), ps(s.x, a.y + s.y - b.y - bh);
    // filters
    if (st.groups.length() > 1)
    {
        vector2 c = pa + vector2(34, 16) * U; for (int i = 0; i <= int(st.groups.length()); i++) { string t = i == 0 ? "Everything" : groupName(st.groups[i-1]); vector2 z(wide(F_BOLD, 20, t) + 36 * U, 38 * U); bool on = chip == i; if (button(c, z, t, on ? st.bg : rgb(0xe0ddd3), on ? st.fg : rgb(0x3a444b), true, 19, 20)) { chip = i; scrollTo = 0.f; } c.x += z.x + 10 * U; }
        pa.y += 68 * U; ps.y -= 68 * U;
    }
    else { pa.y += 62 * U; ps.y -= 62 * U; }
    int g = st.groups[0]; if (g != GRP_TRUCK && g != GRP_PAINT) cartButton(vector2(a.x + s.x - 34 * U, b.y + bh + 14 * U), st.bg, st.fg); else cartOpen = false;
    keyA = pa; keyB = pa + ps; dl.PushClipRect(pa, pa + ps, true); float wh = ImGui::GetMouseWheel(); if (wh != 0.f && over(pa, ps)) scrollTo -= wh * 420.f * U; if (keyOn && keyAt.y > pa.y && keyAt.x > pa.x) { float more = keyScroll(scrollY, pa.y + 60 * U, pa.y + ps.y - 90 * U); if (more != 0.f) scrollTo = scrollY + more; } if (keyPan != 0.f) scrollTo += keyPan; if (!keyOn || keyAt.y <= pa.y || keyAt.x <= pa.x) keyScrollWas = scrollY;
    float most = pageH - ps.y + 24 * U; scrollTo = clamp(scrollTo, 0.f, most > 0.f ? most : 0.f); scrollY += (scrollTo - scrollY) * clamp(frameTime * 16.f, 0.f, 1.f);
    vector2 o(pa.x, pa.y - scrollY);
    if (cartOpen) cartPage(o, ps, st); else if (g == GRP_TRUCK) truckPage(o, ps); else if (g == GRP_PAINT) paintPage(o, ps); else goods(o, ps, st);
    dl.PopClipRect(); pageBot = 0.f;
    if (most > 0.f) { float th = ps.y * ps.y / pageH, ty = pa.y + (ps.y - th) * (scrollY / most); vector2 q(a.x + s.x - 13 * U, ty); fillBox(q, vector2(7 * U, th), color(0.2f, 0.25f, 0.28f, 0.35f), 4); if (pressing && pressAt.x > a.x + s.x - 24 * U && pressAt.y > pa.y) scrollTo = clamp((MP.y - pa.y - th * 0.5f) / (ps.y - th), 0.f, 1.f) * most; }
}
float pageBot = 0.f;
bool shown(vector2 a, float h) { return a.y + h > 0.f && a.y < DS.y; }
/// One product. Returns true when its button is pressed
bool card(vector2 a, vector2 s, string pic_, string title, string about, string state, color sc, string price, string act, bool can, color bg, color fg, bool lit)
{
    if (!shown(a, s.y)) return false;
    fillBox(a + vector2(0, 3) * U, s, color(0, 0, 0, 0.10f), 9); fillBox(a, s, color(1, 1, 1, 1), 9); if (lit) edgeBox(a - vector2(3, 3) * U, s + vector2(6, 6) * U, bg, 11, 5.f * clamp(glowTime, 0.f, 1.f) + 0.5f);
    float ih = 176 * U; fillBox(a, vector2(s.x, ih), rgb(0xe9e7e0), 9, 3); if (pocketThing(pic_)) toolPic(pic_ == "patch" ? "patch" : "gauge", a + vector2(s.x, ih) * 0.5f, 120 * U); else if (pic_ != "") artPic(pic_, a + vector2(0, 4) * U, vector2(s.x, ih - 8 * U));
    vector2 p = a + vector2(18 * U, ih + 12 * U); txt(F_BOLD, 23, p, rgb(0x1f272c), title); txt(F_TEXT, 19, p + vector2(0, 31) * U, rgb(0x5c666e), about, s.x - 34 * U);
    dl.AddCircleFilled(p + vector2(6, 95) * U, 6 * U, sc, 16); txt(F_BOLD, 18, p + vector2(19, 83) * U, sc, state, s.x - 54 * U);
    txt(F_HEAD, 38, vector2(p.x, a.y + s.y - 54 * U), rgb(0x1f272c), price); if (act == "") return false; vector2 b(126 * U, 44 * U); return button(a + s - b - vector2(16, 13) * U, b, act, bg, fg, can);
}
void goods(vector2 o, vector2 ps, Store@ st)
{
    int cols = int((ps.x - 40 * U) / (336 * U)); if (cols < 2) cols = 2; float gap = 20 * U, m = 34 * U; vector2 z((ps.x - 2 * m - (cols - 1) * gap) / cols, 382 * U); int n = 0; string t; color c;
    for (uint gi = 0; gi < st.groups.length(); gi++)
    {
        if (chip > 0 && chip - 1 != int(gi)) continue; int g = st.groups[gi];
        if (g == GRP_FRAMES) for (int f = 0; f < (isKumo(rig) ? 0 : 4); f++)
        {
            vector2 a(o.x + m + (n % cols) * (z.x + gap), o.y + 8 * U + (n / cols) * (z.y + gap)); n++; int need = units(rig.kind[S_CAB]) + units(rig.kind[S_BED]); bool on = f == rig.frame, fits = closedBody(rig.kind[S_CAB]) ? need == f : need <= f;
            if (card(a, z, "frame_" + f, FRAME_TITLE[f] + " frame", "Room for a " + room(f) + ".", on ? "Under your truck" : fits ? "Fits what you have" : "Too short for your cab and bed", on || fits ? S_OK : S_WARN, on ? "" : cash(frameCost(f)), on ? "Fitted" : "Swap", !on, st.bg, st.fg, false)) buyFrame(f);
        }
        else if (g == GRP_SUPPLY) for (uint i = 0; i < SUPPLY.length(); i++) { string k = SUPPLY[i]; if (!ownsMake(makeOf(k))) continue; vector2 a(o.x + m + (n % cols) * (z.x + gap), o.y + 8 * U + (n / cols) * (z.y + gap)); n++; fitState(k, t, c); int q = kindOf(k); cardBuy(a, z, k, kindName(k), q >= 0 ? KD_ABOUT[q] : isTire(k) ? TR_ABOUT[max(0, tireNo(k))] + " Just the tire: with the wheel off and the air out, the old one comes off its rim with the wrench." : HC_ITEM.find(k) >= 0 ? "Plastic, silver. Presses on by hand, pulls off by hand." : k == "air_gauge" ? "Hold it to a tire to read the pressure. 35 psi is right for a U1500." : k == "patch" ? "For a tire with a nail in it. Goes on from the inside, off the rim." : k == "drain_pan" ? "Slide it under the plug before you pull the plug. In that order." : k == "compressor" ? "Runs off its own battery. Slower than the one in the shop, but it comes along." : k == "oil" ? "Top up through the hood, or drain the old oil on the lift first." : k == "coolant" ? "Pour it in once the engine has cooled down." : k == "clutch_kit" ? "Disc, plate and bearing. Fits from below on the lift." : k == "atf" ? "For automatics and manuals. Goes in at the hood." : k == "engine_stand" ? "Holds an engine at working height. Rolls on four casters." : "Five gallons. Pour it in beside the bed.", t, c, kindCost(k), st.bg, st.fg, glow == k); }
        else if (KD_FIT[kindOf("bed_long")][0] == S_BED && SL_GROUP[S_BED] == g && closedBody(rig.kind[S_CAB])) { noBeds(vector2(o.x + m, o.y + 8 * U), ps.x - 2 * m); n = cols; }
        else for (uint q = 0; q < KD_ID.length() * 2; q++)            // first what goes on this truck, then the parts for other engines and bodies
        {
            uint i = q % KD_ID.length(); if (KD_GROUP[i] != g || kumoBody(KD_ID[i]) || !ownsMake(KD_FOR[i]) || (suitsMotor(rig.kind[S_ENGINE], KD_ID[i]) && suits(rig, KD_ID[i])) != (q < KD_ID.length())) continue; string k = KD_ID[i]; vector2 a(o.x + m + (n % cols) * (z.x + gap), o.y + 8 * U + (n / cols) * (z.y + gap)); int rowNo = n / cols; n++;
            if (glow == k && glowTime > 2.4f) scrollTo = (rowNo * (z.y + gap)); if (!shown(a, z.y)) continue; fitState(k, t, c); cardBuy(a, z, k, KD_TITLE[i], KD_ABOUT[i], t, c, floor(KD_PRICE[i] * storeCut() + 0.5f), st.bg, st.fg, glow == k);
        }
    }
    pageH = 8 * U + ((n + cols - 1) / cols) * (z.y + gap) + 10 * U;
}
/// An SUV or van body is cab and bed in one: nothing to sell here until it comes off
void noBeds(vector2 a, float w)
{
    string b = bodyWord(rig.kind[S_CAB]); vector2 s(w, 176 * U); fillBox(a + vector2(0, 3) * U, s, color(0, 0, 0, 0.10f), 9); fillBox(a, s, color(1, 1, 1, 1), 9);
    txt(F_HEAD, 34, a + vector2(26, 20) * U, rgb(0x1f272c), isKumo(rig) ? "Your car is one piece" : "Your " + b + " takes the whole frame"); txt(F_TEXT, 21, a + vector2(26, 70) * U, rgb(0x5c666e), isKumo(rig) ? "Nothing here bolts to a Kumo. These people sell beds for trucks." : "It is cab and bed in one part, so there is no room for a bed behind it. To go back to a pickup, take the " + b + " off in the garage first, then fit a cab and a bed.", w - 52 * U);
}
void paintPage(vector2 o, vector2 ps)
{
    int cols = 6; float gap = 18 * U, m = 34 * U; vector2 z((ps.x - 2 * m - (cols - 1) * gap) / cols, 292 * U); color w(1, 1, 1, 1);
    for (uint i = 0; i < PAINT_NAME.length(); i++)
    {
        vector2 a(o.x + m + (i % cols) * (z.x + gap), o.y + 8 * U + (i / cols) * (z.y + gap)); if (!shown(a, z.y)) continue; fillBox(a + vector2(0, 3) * U, z, color(0, 0, 0, 0.10f), 9); fillBox(a, z, w, 9); fillBox(a, vector2(z.x, 170 * U), rgb(0xe9e7e0), 9, 3); sprayCan(a + vector2(z.x * 0.5f, 86 * U), 142, PAINT_COL[i]);
        txt(F_BOLD, 22, a + vector2(16, 182) * U, rgb(0x1f272c), PAINT_NAME[i]); txt(F_HEAD, 34, a + vector2(16 * U, z.y - 52 * U), rgb(0x1f272c), cash(PAINT_COST)); vector2 b(92 * U, 42 * U);
        if (button(a + z - b - vector2(14, 13) * U, b, "Buy", stores[site].bg, w)) { if (money + 0.01f < PAINT_COST) tell("That's " + cash(PAINT_COST) + ". You have " + cash(money), true); else { money -= PAINT_COST; saveSoon(); takeSpray(i); closeScreen(); } }
    }
    float y1 = dyeCards(o + vector2(m, 2 * (z.y + gap) + 60 * U), ps.x - 2 * m) - o.y; pageH = y1 + 20 * U; txt(F_TEXT, 21, vector2(o.x + m, o.y + 2 * (z.y + gap) + 16 * U), rgb(0x5c666e), "You walk away with the can in your hand. Hold E beside the truck and walk round it. Dirt shows through, so wash it first.");
}

/// Below the paint: dye for seats, door panels and carpet. Returns where it ends
float dyeCards(vector2 o, float width)
{
    int cols = 8; float gap = 14 * U; vector2 z((width - (cols - 1) * gap) / cols, 252 * U); color w(1, 1, 1, 1); o.y += 14 * U;
    txt(F_HEAD, 36, o, rgb(0x1f272c), "Interior dye"); txtRight(F_TEXT, 20, o + vector2(width, 12 * U), rgb(0x5c666e), "One can does seats, door panels and carpet. Open a door and hold E beside it."); o.y += 54 * U;
    for (uint i = 0; i < DYE_NAME.length(); i++)
    {
        vector2 a(o.x + i * (z.x + gap), o.y); if (!shown(a, z.y)) continue; fillBox(a + vector2(0, 3) * U, z, color(0, 0, 0, 0.10f), 9); fillBox(a, z, w, 9); fillBox(a, vector2(z.x, 136 * U), rgb(0xe9e7e0), 9, 3); sprayCan(a + vector2(z.x * 0.5f, 68 * U), 112, DYE_COL[i]);
        txt(F_BOLD, 19, a + vector2(12, 146) * U, rgb(0x1f272c), DYE_NAME[i]); txt(F_HEAD, 28, a + vector2(12 * U, z.y - 46 * U), rgb(0x1f272c), cash(DYE_COST)); vector2 b(66 * U, 38 * U);
        if (button(a + z - b - vector2(10, 11) * U, b, "Buy", stores[site].bg, w)) { if (money + 0.01f < DYE_COST) tell("That's " + cash(DYE_COST) + ". You have " + cash(money), true); else { money -= DYE_COST; saveSoon(); takeSpray(DYE + i); closeScreen(); } }
    }
    return o.y + z.y;
}

// ---------------------------------------------------------------- My U1500: the truck itself, part by part

class Piece { string lay; int s = -1, s2 = -1; bool body = false; float dx = 0.f; Piece() {} Piece(string l, string a, string b, bool bo) { lay = l; s = a == "" ? -1 : slotOf(a); s2 = b == "" ? -1 : slotOf(b); body = bo; } }
array<Piece@> pieces; bool piecesKumo = false;
void initPieces()
{
    array<string> L = {"frame", "", "", "0", "exhaust", "exhaust", "", "0", "driveshaft", "driveshaft", "", "0", "fuel_tank", "fuel_tank", "", "0", "axle", "axle", "", "0", "diff", "diff", "", "0", "leaf_L", "leaf_L", "leaf_R", "0", "shock_L", "shock_L", "shock_R", "0", "trans", "trans", "", "0",
        "@", "manifold", "", "0", "@", "engine", "", "0", "@", "head", "", "0", "@", "intake", "", "0", "starter", "starter", "", "0", "radiator", "radiator", "", "0", "battery", "battery", "", "0", "hub", "hub_L", "hub_R", "0", "coil_L", "coil_L", "coil_R", "0", "brake_FL", "brake_FL", "brake_FR", "0", "brake_RL", "brake_RL", "brake_RR", "0",
        "@_f", "lift", "", "0", "@_r", "lift", "", "0", "@", "seat", "", "1", "@", "seat_rear", "", "1", "@", "seat_third", "", "1", "@", "sleeper", "", "1", "@", "cab", "", "1", "hatch", "hatch", "", "1", "@", "bed", "", "1", "@", "tailgate", "", "1", "nose", "nose", "", "1", "hood", "hood", "", "1", "fender_L", "fender_L", "fender_R", "1", "bumper_front", "bumper_front", "", "1", "bumper_rear", "bumper_rear", "", "1",
        "@", "door_FL", "door_FR", "1", "door_RL", "door_RL", "door_RR", "1", "door_RR_van", "door_RR", "", "1", "@", "door_BL", "door_BR", "1", "flare_FL", "flare_FL", "flare_FR", "1", "flare_RL", "flare_RL", "flare_RR", "1", "wheel", "wheel_FL", "wheel_FR", "0", "wheel", "wheel_RL", "wheel_RR", "0"};
    for (uint i = 0; i < L.length(); i += 4) pieces.insertLast(Piece(L[i], L[i+1], L[i+2], L[i+3] == "1"));
}
/// Your car from the side, in its own colors, front wheel's foot at `org`, P pixels a meter. What is missing is missing
void carPicture(vector2 org, float P)
{
    bool ku = isKumo(rig); if (pieces.length() == 0 || ku != piecesKumo) { pieces.resize(0); piecesKumo = ku; if (ku) kumoPieces(); else initPieces(); } array<string>@ LN = ku ? KLAY : LAY; array<float>@ LR = ku ? KLAYR : LAYR; float layH = ku ? KLAY_H : LAY_H; string bd = ku ? KU_BODY[bodyNo(rig)] : ""; color w(1, 1, 1, 1);
    for (uint i = 0; i < pieces.length(); i++)
    {
        Piece@ p = pieces[i]; if (p.s >= 0 && (!slotUsed(p.s) || !rig.has(p.s) || (p.lay == "door_RR_van" && !isVan(rig.kind[S_CAB])))) continue; string k = p.lay;
        if (ku) k = kumoLay(p, bd); else if (k.substr(0, 1) == "@") k = rig.kind[p.s] + k.substr(1); else if (k == "wheel") k = rig.kind[p.s]; else if (k == "exhaust") k = rig.kind[p.s] + "_" + rig.frame; else if (k == "frame" || k == "driveshaft") k += "_" + rig.frame; int j = LN.find(pictured(k)); if (j < 0) continue; j *= 7;
        float x = LR[j+4] + (LR[j+6] > 0.5f ? rig.tail() : 0.f), y = LR[j+5]; if (p.lay == "wheel") { x += p.s == S_WHEEL[1] || p.s == S_WHEEL[0] ? 0.f : ku ? 2.67f : rig.tail() - 1.08f; y += wheelR(k); } else { if (k.findFirst("bench_narrow") == 0) { x += seatEnd(rig, p.s) - 0.73f; y += 0.70f; } y += rig.rideUp() - (p.s >= 0 ? rig.lift() * SL_DROP[p.s] : 0.f); }
        vector2 a(org.x + x * P, org.y - y * P - LR[j+3] / ART_PPM * P), b = a + vector2(LR[j+2], LR[j+3]) / ART_PPM * P; color t = p.lay == "wheel" ? rgb(0xc4ccd0) : p.body ? mix(rig.c1[p.s], w, 0.10f) : rgb(0x5b666c);
        dl.AddImage(ku ? texLayK : texLay, a, b, vector2(LR[j] / LAY_W, LR[j+1] / layH), vector2((LR[j] + LR[j+2]) / LAY_W, (LR[j+1] + LR[j+3]) / layH), t);
    }
}
color wearColor(float c) { return c < 0.f ? rgb(0xe2523b) : c < 0.25f ? rgb(0xf06a4e) : c < 0.5f ? rgb(0xf5b53c) : rgb(0xc4dbe4); }
void truckPage(vector2 o, vector2 ps)
{
    if (engTab) { enginePage(o, ps); return; }
    bool ku = isKumo(rig); if (pieces.length() == 0 || ku != piecesKumo) { pieces.resize(0); piecesKumo = ku; if (ku) kumoPieces(); else initPieces(); } array<string>@ LN = ku ? KLAY : LAY; array<float>@ LR = ku ? KLAYR : LAYR; float layH = ku ? KLAY_H : LAY_H; string bd = ku ? KU_BODY[bodyNo(rig)] : ""; color w(1, 1, 1, 1); float m = 34 * U; vector2 a(o.x + m, o.y + 4 * U), s(ps.x - 2 * m, 330 * U); fillBox(a, s, rgb(0x152a33), 10);
    for (float x = 40 * U; x < s.x; x += 40 * U) dl.AddLine(a + vector2(x, 0), a + vector2(x, s.y), color(1, 1, 1, 0.035f), U); for (float y = 40 * U; y < s.y; y += 40 * U) dl.AddLine(a + vector2(0, y), a + vector2(s.x, y), color(1, 1, 1, 0.035f), U);
    float len = rig.tail() + 1.15f + (rig.kind[S_BED] == "bed_tow" ? 1.25f : 0.f), P = (s.x - 150 * U) / len; if (P > 142.f * U) P = 142.f * U; vector2 org(a.x + s.x * 0.5f - (len * 0.5f - 1.0f) * P, a.y + s.y - 26 * U);
    dl.AddLine(vector2(a.x + 30 * U, org.y), vector2(a.x + s.x - 30 * U, org.y), color(1, 1, 1, 0.25f), 1.5f * U);
    int best = -1; float bestArea = 1e18f; array<vector2> pa(pieces.length()), pb(pieces.length()); array<int> li(pieces.length(), -1); array<bool> gone(pieces.length(), false);
    for (uint i = 0; i < pieces.length(); i++)
    {
        Piece@ p = pieces[i]; if (p.s >= 0 && (!slotUsed(p.s) || (slOpt(rig, p.s) && !rig.has(p.s) && (p.s2 < 0 || !rig.has(p.s2))) || (p.lay == "door_RR_van" && !isVan(rig.kind[S_CAB])))) continue; gone[i] = p.s >= 0 && !rig.has(p.s); string k = p.lay;
        if (ku) k = kumoLay(p, bd); else if (k.substr(0, 1) == "@") k = (rig.has(p.s) ? rig.kind[p.s] : wantFor(p.s)) + k.substr(1); else if (k == "wheel") k = rig.has(p.s) ? rig.kind[p.s] : k; else if (k == "exhaust") k = (rig.has(p.s) ? rig.kind[p.s] : k) + "_" + rig.frame; else if (k == "frame" || k == "driveshaft") k += "_" + rig.frame; int j = LN.find(pictured(k)); if (j < 0) continue; li[i] = j; j *= 7;
        float x = LR[j+4] + (LR[j+6] > 0.5f ? rig.tail() : 0.f), y = LR[j+5]; if (p.lay == "wheel") { x += p.s == S_WHEEL[1] || p.s == S_WHEEL[0] ? 0.f : ku ? 2.67f : rig.tail() - 1.08f; y += wheelR(k); } else { if (k.findFirst("bench_narrow") == 0) { x += seatEnd(rig, p.s) - 0.73f; y += 0.70f; } y += rig.rideUp() - (p.s >= 0 ? rig.lift() * SL_DROP[p.s] : 0.f); }
        pa[i] = vector2(org.x + x * P, org.y - y * P - LR[j+3] / ART_PPM * P); pb[i] = pa[i] + vector2(LR[j+2], LR[j+3]) / ART_PPM * P;
        if (p.s >= 0 && p.body != xray && over(pa[i], pb[i] - pa[i])) { float ar = (pb[i].x - pa[i].x) * (pb[i].y - pa[i].y); if (ar < bestArea) { bestArea = ar; best = i; } }
        if (p.s >= 0 && !xray && p.lay == "wheel" && over(pa[i], pb[i] - pa[i])) { best = i; bestArea = 0.f; }
    }
    for (uint i = 0; i < pieces.length(); i++)
    {
        if (li[i] < 0) continue; Piece@ p = pieces[i]; int j = li[i] * 7; vector2 u0(LR[j] / LAY_W, LR[j+1] / layH), u1((LR[j] + LR[j+2]) / LAY_W, (LR[j+1] + LR[j+3]) / layH);
        float c = p.s < 0 ? 1.f : gone[i] ? -1.f : rig.cond[p.s]; if (p.s2 >= 0 && slotUsed(p.s2)) { float c2 = rig.has(p.s2) ? rig.cond[p.s2] : -1.f; if (c2 < c && !gone[i]) c = c2; } color t = wearColor(c);
        if (p.lay == "wheel") { t = c < 0.5f ? t : rgb(0xc4ccd0); if (xray) t.a = 0.5f; } else if (p.body && !xray) t = gone[i] ? t : mix(rig.c1[p.s], w, 0.22f); if (p.lay == "frame" || p.lay == "subframe") t = rgb(0x8fa7b1);
        if (p.body && xray) t = color(1, 1, 1, 0.09f); else if (!p.body && !xray && p.lay != "wheel") t = fade(mix(t, rgb(0x152a33), 0.45f), 1.f); if (gone[i]) t = fade(t, xray == p.body ? 0.f : 0.30f); if (int(i) == best) t = mix(t, color(1, 1, 1, 1), 0.45f);
        dl.AddImage(ku ? texLayK : texLay, pa[i], pb[i], u0, u1, t);
    }
    // which view
    truckTabs(a);
    if (xray) { vector2 q(a.x + s.x - 20 * U, a.y + 22 * U); array<string> N = {"Missing", "Worn", "Good"}; array<float> V = {-1.f, 0.4f, 1.f}; for (uint i = 0; i < 3; i++) { txtRight(F_TEXT, 19, q, rgb(0xcfdde2), N[i]); q.x -= wide(F_TEXT, 19, N[i]) + 14 * U; dl.AddCircleFilled(q + vector2(0, 12) * U, 7 * U, wearColor(V[i]), 16); q.x -= 28 * U; } }
    if (best >= 0)
    {
        int q = pieces[best].s, q2 = pieces[best].s2; string t = slTitle(rig, q); if (q2 >= 0) t = t.findFirst("left") >= 0 || t.findFirst("Left") >= 0 ? t.substr(0, t.length()) : t; string d = rig.has(q) ? pct(rig.cond[q]) : "missing"; if (q2 >= 0) d = "left " + d + ", right " + (rig.has(q2) ? pct(rig.cond[q2]) : "missing");
        if (q2 >= 0) { t = kindTitle(wantFor(q)); if (t.findFirst("Left ") == 0) t = upper(t.substr(5, 1)) + t.substr(6) + "s"; else if (t.findFirst("Rear left door") == 0) t = "Rear doors"; else if (t.findFirst("Wheel") == 0) t = pieces[best].dx == 0.f && q == S_WHEEL[1] ? "Front wheels" : "Rear wheels"; }
        vector2 z(wide(F_BOLD, 21, t) > wide(F_TEXT, 19, d) ? wide(F_BOLD, 21, t) : wide(F_TEXT, 19, d), 0); z += vector2(28, 62) * U; vector2 c = MP + vector2(22, -30) * U; if (c.x + z.x > a.x + s.x) c.x = MP.x - z.x - 16 * U; fillBox(c, z, rgb(0xf6f4ee), 6); txt(F_BOLD, 21, c + vector2(14, 7) * U, rgb(0x1f272c), t); txt(F_TEXT, 19, c + vector2(14, 33) * U, S_DIM, d);
        if (hit(a, s)) goPart(wantFor(q));
    }
    // every place on it, by group
    float y0 = a.y + s.y + 18 * U, cw = (s.x - 3 * 30 * U) / 4.f; array<int> G1 = {0, 1, 2}, G2 = {GROUPS.find("Engines"), 3, 4}, G3 = {5}, G4 = {6, 7}; array<array<int>> col = {G1, G2, G3, G4}; float low = 0.f;
    for (uint c = 0; c < 4; c++)
    {
        vector2 p(a.x + c * (cw + 30 * U), y0);
        for (uint gi = 0; gi < col[c].length(); gi++)
        {
            int g = col[c][gi]; txt(F_HEAD, 27, p, rgb(0x1f3a44), groupName(g)); p.y += 33 * U; dl.AddLine(p, p + vector2(cw, 0), rgb(0xc9c5b8), 1.5f * U); p.y += 4 * U;
            for (uint i = 0; i < NS; i++)
            {
                if (SL_GROUP[i] != g || !slotUsed(i)) continue; vector2 z(cw, 28 * U); bool on = rig.has(i); float v = on ? rig.cond[i] : -1.f; if (over(p, z)) fillBox(p, z, rgb(0xe3e0d5), 4);
                txt(F_TEXT, 19, p + vector2(6, 3) * U, rgb(0x2a3338), (i == uint(S_CAB) || (SL_INSIDE[i] && !isKumo(rig)) || (isKumo(rig) && (i == uint(S_TRANS) || i == uint(S_SEAT) || i == uint(S_SEAT2) || SL_ID[i] == "dash")) || i == uint(S_BED) || i == uint(S_ENGINE) || i == uint(S_DIFF) || i == uint(S_LIFT) || (S_WHEEL.find(i) >= 0 && rig.kind[i] != "wheel" && rig.kind[i] != "wheel_k") || sporty(rig, i)) && on ? kindTitle(rig.kind[i]) : slTitle(rig, i));
                string t = on ? pct(v) : lying(wantFor(i)) > 0 ? "in the garage" : slOpt(rig, i) ? "not fitted" : "missing"; txtRight(F_BOLD, 19, p + vector2(cw - 6 * U, 3 * U), v < 0.f && slOpt(rig, i) ? S_DIM : v < 0.f ? (lying(wantFor(i)) > 0 ? S_OK : S_BAD) : v < 0.25f ? S_BAD : v < 0.5f ? S_WARN : S_OK, t); if (hit(p, z)) goPart(wantFor(i)); p.y += z.y;
            }
            p.y += 12 * U;
        }
        if (p.y - o.y > low) low = p.y - o.y;
    }
    pageH = low + 10 * U;
}

void truckTabs(vector2 a)
{
    array<string> N = {"Body", "Mechanical", "Engine"}; array<float> W = {96, 150, 108}; float x = 18; color w(1, 1, 1, 1); int at_ = engTab ? 2 : xray ? 1 : 0;
    for (int i = 0; i < 3; i++) { if (button(a + vector2(x, 16) * U, vector2(W[i], 38) * U, N[i], i == at_ ? rgb(0xe8eef0) : rgb(0x2b4651), i == at_ ? rgb(0x152a33) : w, true, 6, 20)) { engTab = i == 2; if (i < 2) xray = i == 1; scrollTo = 0.f; } x += W[i] + 6; }
}

// ---- the engine: what it is, how far it has run, what it makes ----
const array<string> EF = {"i4", "v6s", "v6", "v8", "d4", "d6", "224p", "256p", "306p", "214d"}, EF_LAY = {"Four in a row", "V6, 90 degrees", "V6, 90 degrees", "V8, 90 degrees", "Four in a row", "V6, 90 degrees", "Four across the car", "V6, 60 degrees, across", "V6, 60 degrees, across", "Four across the car"}, EF_BORE = {"3.59 x 3.62 in", "3.50 x 2.96 in", "3.86 x 3.13 in", "3.91 x 3.31 in", "3.66 x 4.06 in", "3.86 x 3.65 in", "3.43 x 3.58 in", "3.44 x 2.72 in", "3.44 x 3.27 in", "3.35 x 3.70 in"}, EF_COMP = {"8.8 to 1", "8.9 to 1", "8.6 to 1", "8.4 to 1", "20 to 1", "19.5 to 1", "9.5 to 1", "9.6 to 1", "10.0 to 1", "21 to 1"};
const array<int> EF_CI = {146, 171, 220, 318, 171, 256, 132, 152, 183, 130}, EF_CYL = {4, 6, 6, 8, 4, 6, 4, 6, 6, 4};
string engineCode(string k) { string t = kindTitle(k); int i = t.findFirst(" "); return i < 0 ? t : t.substr(0, i); }
/// "42DST 2.8 diesel four, turbocharged": the block's name with what is on it
string engineTitle(Rig@ r) { string n = kindTitle(r.kind[S_ENGINE]); if (!turboOn(r)) return n; string c = engineCode(r.kind[S_ENGINE]); return c + "T" + n.substr(c.length()) + ", turbocharged"; }
string miles(double km) { return thousand(int(km / 1.609344)) + " mi"; }
vector2 pen;
void specLine(float cw, string n, string v, color c) { vector2 p = pen; txt(F_TEXT, 20, p, rgb(0x5c666e), n); txtRight(F_BOLD, 20, p + vector2(cw, 0), c, v); p.y += 27 * U; dl.AddLine(p, p + vector2(cw, 0), rgb(0xddd9cc), U); p.y += 6 * U; pen = p; }
void enginePage(vector2 o, vector2 ps)
{
    float m = 34 * U; vector2 a(o.x + m, o.y + 4 * U), s(ps.x - 2 * m, 330 * U); color w(1, 1, 1, 1), dim = rgb(0x9fb3bc), ink = rgb(0x1f272c); fillBox(a, s, rgb(0x152a33), 10); truckTabs(a); pageH = s.y + 40 * U;
    if (!rig.has(S_ENGINE)) { txt(F_HEAD, 44, a + vector2(30, 120) * U, w, "No engine in it"); txt(F_TEXT, 22, a + vector2(30, 176) * U, dim, "Torque Barn has a few that would fit."); return; }
    string k = rig.kind[S_ENGINE], code = engineCode(k); bool t = turboOn(rig); if (t) code += "T"; int f = EF.find(motorOf(k)); if (f < 0) f = 0; bool d = isDiesel(k);
    // the code and what each sign in it stands for
    artPic(k, a + vector2(s.x - 470 * U, 34 * U), vector2(440, 262) * U); float x = a.x + 30 * U, y = a.y + 84 * U; array<string> L = {EF_CYL[f] + " cylinders", "2 valves", d ? "diesel" : "petrol", code.substr(3, 1) == "L" ? "large" : "small", "turbo"}; bool ku = isKumo(rig); if (ku) L = {"liters", "and tenths", "cylinders", d ? "diesel" : "petrol", "turbo"};
    for (uint i = 0; i < code.length() && i < 5; i++) { float cw = 84 * U; if (wide(F_TEXT, 18, L[i]) + 20 * U > cw) cw = wide(F_TEXT, 18, L[i]) + 20 * U; txtMid(F_HEAD, 104, vector2(x + cw * 0.5f, y + 52 * U), w, code.substr(i, 1)); txtMid(F_TEXT, 18, vector2(x + cw * 0.5f, y + 116 * U), dim, L[i]); x += cw; }
    string name = kindTitle(k); txt(F_HEAD, 34, a + vector2(34, 232) * U, w, (ku ? "Morizaki " : "Solide ") + name.substr(engineCode(k).length() + 1) + (t ? ", turbocharged" : "")); txt(F_TEXT, 21, a + vector2(34, 276) * U, dim, miles(rig.eKm) + " on the engine, " + miles(rig.odo) + " on the " + carWord(rig));
    // numbers
    BeamClass@ tr = actorById(rig.id); EngineClass@ e = null; if (@tr != null) @e = tr.getEngine(); readDyno(); float hp = 0, hr = 0, tq = 0, qr = 0; for (uint i = 0; i < dyNow.length(); i++) { float r = 600.f + i * DY_STEP, l = dyNow[i] * 0.7376f, p = l * r / 5252.f; if (p > hp) { hp = p; hr = r; } if (l > tq) { tq = l; qr = r; } }
    float gap = 30 * U, cw = (s.x - 2 * gap) / 3.f, y0 = a.y + s.y + 18 * U, low = 0.f, kg = 0.f; array<int> S = {S_ENGINE, S_HEAD, S_INTAKE, S_MANIFOLD, S_STARTER, slotOf("exhaust")}; for (uint i = 0; i < 5; i++) if (rig.has(S[i])) kg += KD_KG[kindOf(rig.kind[S[i]])];
    pen = vector2(a.x, y0); txt(F_HEAD, 27, pen, rgb(0x1f3a44), "What it is"); pen.y += 38 * U;
    specLine(cw, "Layout", EF_LAY[f], ink); specLine(cw, "Displacement", EF_CI[f] + " cubic inches", ink); specLine(cw, "Bore x stroke", EF_BORE[f], ink); specLine(cw, "Valves", EF_CYL[f] * (ku ? 4 : 2) + (ku ? ", four per cylinder" : ", two per cylinder"), ink); specLine(cw, "Compression", EF_COMP[f], ink); specLine(cw, "Fuel", d ? "Diesel" : "Gasoline", ink);
    specLine(cw, "Breathes through", !rig.has(S_INTAKE) ? "nothing" : ku && !t ? (d ? "an injection pump" : "fuel injection") : t ? (sporty(rig, S_MANIFOLD) ? "a big turbo" : "a turbo") : d ? (sporty(rig, S_INTAKE) ? "a big plenum" : "a plain manifold") : sporty(rig, S_INTAKE) ? "two carburetors" : "one carburetor", ink); specLine(cw, "Weight", thousand(int(kg * 2.20462f)) + " lb", ink); low = pen.y;
    pen = vector2(a.x + cw + gap, y0); txt(F_HEAD, 27, pen, rgb(0x1f3a44), "How it's doing"); pen.y += 38 * U;
    specLine(cw, "Miles on the engine", miles(rig.eKm), ink); specLine(cw, "Condition", pct(rig.cond[S_ENGINE]), condInk(rig.cond[S_ENGINE])); specLine(cw, "Power", int(hp + 0.5f) + " hp at " + thousand(int(hr)), ink); specLine(cw, "Torque", int(tq + 0.5f) + " lb-ft at " + thousand(int(qr)), ink); specLine(cw, "Redline", thousand(int(dyRed)) + " rpm", ink);
    if (@e != null) { float ol = fluidIn(rig, F_OIL) / fluidCap(rig, F_OIL), wa = fluidIn(rig, F_WATER) / fluidCap(rig, F_WATER); specLine(cw, "Oil", qtNum(fluidIn(rig, F_OIL)) + " of " + qt(fluidCap(rig, F_OIL)) + ", life " + pct(rig.oilLife), ol < 0.7f || rig.oilLife < 0.15f ? S_BAD : ink); specLine(cw, "Coolant", qtNum(fluidIn(rig, F_WATER)) + " of " + qt(fluidCap(rig, F_WATER)), wa < 0.7f ? S_BAD : ink); specLine(cw, "Right now", e.isRunning() ? "running, " + temp(e.getCoolantTemp()) + ", " + int(e.getOilPressure() * 0.145038f) + " psi" : "off, " + temp(e.getCoolantTemp()), ink); }
    if (pen.y > low) low = pen.y;
    pen = vector2(a.x + 2 * (cw + gap), y0); txt(F_HEAD, 27, pen, rgb(0x1f3a44), "Bolted to it"); pen.y += 38 * U;
    for (uint i = 1; i < S.length(); i++) { bool on = rig.has(S[i]); vector2 q = pen; string n = on ? kindTitle(rig.kind[S[i]]) : slTitle(rig, S[i]); int c = n.findFirst(","); if (c > 0) n = n.substr(0, c); specLine(cw, n, on ? pct(rig.cond[S[i]]) : "missing", on ? condInk(rig.cond[S[i]]) : S_BAD); if (hit(q, vector2(cw, 30 * U))) goPart(wantFor(S[i])); }
    txt(F_TEXT, 19, pen + vector2(0, 8) * U, rgb(0x5c666e), ku ? "Click a part to see it at Torque Barn." : "Ported heads, carburetors, headers and exhausts are at Torque Barn. Click a part to see it there.", cw); if (pen.y + 90 * U > low) low = pen.y + 90 * U;
    low += 14 * U; pageH = low - o.y + dynoCard(vector2(a.x, low), s.x) + 10 * U;
}
color condInk(float c) { return c < 0.25f ? S_BAD : c < 0.5f ? S_WARN : S_OK; }

/// What the engine makes at full throttle, as a dyno would draw it; dashed: the same engine with nothing but plain parts on it
string dynoFor = "?"; array<float> dyNow, dyPlain; float dyRed = 0.f; const float DY_STEP = 100.f;
bool readDyno()
{
    BeamClass@ t = actorById(rig.id); if (@t == null || !rig.has(S_ENGINE)) { dynoFor = "?"; return false; } EngineClass@ e = t.getEngine(); if (@e == null) return false;
    string k = rig.kind[S_ENGINE] + rig.kind[S_HEAD] + rig.kind[S_INTAKE] + rig.kind[S_MANIFOLD] + rig.kind[slotOf("exhaust")]; if (k == dynoFor) return true;
    dynoFor = k; dyNow.resize(0); dyPlain.resize(0); e.setTune(1.f, 1.f, 0.f, 1.f); float red = e.getShiftUpRPM(); for (float r = 600.f; r <= red; r += DY_STEP) dyPlain.insertLast(e.getTorqueAt(r)); applyTune(rig, t); dyRed = e.getShiftUpRPM(); for (float r = 600.f; r <= dyRed; r += DY_STEP) dyNow.insertLast(e.getTorqueAt(r)); return true;
}
float dynoCard(vector2 o, float width)
{
    if (!readDyno()) return 0.f;
    float h = 330 * U, hp = 0, hpAt = 0, tq = 0, tqAt = 0, hp0 = 0, tq0 = 0; for (uint i = 0; i < dyNow.length(); i++) { float r = 600.f + i * DY_STEP, l = dyNow[i] * 0.7376f, p = l * r / 5252.f; if (p > hp) { hp = p; hpAt = r; } if (l > tq) { tq = l; tqAt = r; } if (i < dyPlain.length()) { l = dyPlain[i] * 0.7376f; p = l * r / 5252.f; if (p > hp0) hp0 = p; if (l > tq0) tq0 = l; } }
    fillBox(o, vector2(width, h), rgb(0x152a33), 9); color w(1, 1, 1, 1), red = rgb(0xe8604c), blue = rgb(0x6fb6d8), dim = rgb(0x9fb3bc); txt(F_HEAD, 30, o + vector2(24, 16) * U, w, "What it makes"); txt(F_TEXT, 19, o + vector2(24, 52) * U, dim, engineTitle(rig));
    vector2 q = o + vector2(24, 92) * U; txt(F_HEAD, 54, q, red, int(hp + 0.5f) + " hp"); txt(F_TEXT, 19, q + vector2(0, 58) * U, dim, "at " + thousand(int(hpAt)) + " rpm" + (hp - hp0 > 1.5f ? ", plain " + int(hp0 + 0.5f) : "")); q.y += 104 * U; txt(F_HEAD, 54, q, blue, int(tq + 0.5f) + " lb-ft"); txt(F_TEXT, 19, q + vector2(0, 58) * U, dim, "at " + thousand(int(tqAt)) + " rpm" + (tq - tq0 > 1.5f ? ", plain " + int(tq0 + 0.5f) : ""));
    vector2 g = o + vector2(330, 26) * U, z(width - 330 * U - 40 * U, h - 74 * U); float top = (hp > tq ? hp : tq) * 1.08f, most = 6000.f, each = top > 400.f ? 100.f : 50.f;
    for (float v = 0.f; v <= top; v += each) { float y = g.y + z.y * (1.f - v / top); dl.AddLine(vector2(g.x, y), vector2(g.x + z.x, y), color(1, 1, 1, v == 0.f ? 0.4f : 0.10f), U); txtRight(F_TEXT, 16, vector2(g.x - 8 * U, y - 11 * U), dim, "" + int(v)); }
    for (int r = 1; r <= 6; r++) { float x = g.x + z.x * r * 1000.f / most; dl.AddLine(vector2(x, g.y), vector2(x, g.y + z.y), color(1, 1, 1, 0.10f), U); txt(F_TEXT, 16, vector2(x - 16 * U, g.y + z.y + 6 * U), dim, thousand(r * 1000)); }
    float xr = g.x + z.x * dyRed / most; dl.AddRectFilled(vector2(xr, g.y), g + z, color(0.91f, 0.38f, 0.30f, 0.14f));
    for (int n = 0; n < 4; n++)
    {
        array<float>@ c = n < 2 ? @dyPlain : @dyNow; bool power = n % 2 == 0; if (n < 2 && dynoFor.findFirst("_s") < 0) continue; color k = power ? red : blue; if (n < 2) k = fade(k, 0.45f);
        for (uint i = 1; i < c.length(); i++) { if (n < 2 && i % 2 == 0) continue; float r0 = 600.f + (i - 1) * DY_STEP, r1 = r0 + DY_STEP, a0 = c[i - 1] * 0.7376f, a1 = c[i] * 0.7376f; if (power) { a0 *= r0 / 5252.f; a1 *= r1 / 5252.f; } dl.AddLine(vector2(g.x + z.x * r0 / most, g.y + z.y * (1.f - a0 / top)), vector2(g.x + z.x * r1 / most, g.y + z.y * (1.f - a1 / top)), k, (n < 2 ? 2.f : 3.5f) * U); }
    }
    return h + 18 * U;
}
string thousand(int v) { if (v < 1000) return "" + v; string t = "" + (v % 1000); while (t.length() < 3) t = "0" + t; return (v / 1000) + "," + t; }
