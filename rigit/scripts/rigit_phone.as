// Rig It: the phone. Everything you used to get from the BACKSPACE menu, and more: calls (tow truck, taxi, 911), messages, parts brought to the
// nearest garage, the map, a camera. Included by rigit_list_home.as. Others write to the player with phoneText(), and add an app with phoneAdd().

class PhoneNote { string from, text, act; int day = 0; float hour = 0.f; bool read = false; }      // act: "way x z", "job n", "" = nothing to press
array<PhoneNote@> notes; string popFrom = "", popText = ""; float popT = 0.f;
class PhoneOrder { string kind; float left = 0.f; vector3 at; }
array<PhoneOrder@> orders; bool phoneShop = false, phoneDrop = false; array<Job@> offered; Phone@ thePhone = null;

/// A message on the phone, from anybody about anything
void phoneText(string from, string text, string act = "")
{
    PhoneNote n; n.from = from; n.text = text; n.act = act; n.day = dayCount; n.hour = game.getHour(); notes.insertAt(0, @n); while (notes.length() > 25) notes.removeLast();
    popFrom = from; popText = text; popT = 7.f; play("phone_buzz", pos + vector3(0, 1.f, 0), 0.6f); saveSoon();
}
string phoneTime(float h) { int hh = int(h) % 24, mm = int((h - int(h)) * 60.f); return (hh % 12 == 0 ? 12 : hh % 12) + ":" + (mm < 10 ? "0" : "") + mm + (hh < 12 ? " AM" : " PM"); }

// ---------------------------------------------------------------- parts by phone
float phoneFee(string k) { return onFloor(k) ? 25.f : 6.f; }
/// The store has the money, the van is on its way
void phoneOrder(string k) { PhoneOrder o; o.kind = k; o.at = pos; o.left = 70.f + game.rangeRandom(0.f, 80.f) + (onFloor(k) ? 40.f : 0.f); orders.insertLast(@o); float f = phoneFee(k); if (money >= f) money -= f; saveSoon(); }
void ordersFrame(float dt)
{
    for (int i = int(orders.length()) - 1; i >= 0; i--)
    {
        PhoneOrder@ o = orders[i]; o.left -= dt; if (o.left > 0.f) continue; string name = kindName(o.kind);
        if (pocketThing(o.kind)) { if (!toPocket(o.kind)) { o.left = 60.f; phoneText("Delivery", "The driver has your " + lower(name) + ", but your pockets are full. He'll try again in a while."); continue; } orders.removeAt(i); phoneText("Delivery", name + ": handed over. It's in your pocket."); continue; }
        vector3 at; float yaw; string where_; vector3 half(0.4f, 0.3f, 0.4f); if (heavyKind(o.kind)) half = vector3(0.8f, 0.6f, 1.0f); bool room = nearestFloor(o.at, half, at, yaw, where_), here = room && shopMine() && flat(at, gLift) < 12.f;
        if (here || !room) { phoneDrop = true; bool ok = deliver(o.kind); phoneDrop = false; if (!ok || (!room && !shopMine())) { o.left = 60.f; phoneText("Delivery", "No room for your " + lower(name) + " in any of your garages. The driver will try again."); continue; } where_ = shopName(shopAt); }
        else { ItemClass@ a = spawnItem(o.kind, at, yaw); if (@a != null) { if (bikeThing(o.kind)) bikeDressNew(a, o.kind); else if (insideKind(o.kind)) paintItem(a, coverOf(o.kind, rig.trim), secondOf(o.kind, rig.trim), 0.f); else if (kindOf(o.kind) >= 0) paintItem(a, isWheel(o.kind) ? STOCK1 : PRIMER, isWheel(o.kind) ? STOCK2 : PRIMER, 0.f); } }
        orders.removeAt(i); phoneText("Delivery", name + ": dropped off at your " + where_ + "."); saveSoon();
    }
}

// ---------------------------------------------------------------- 911
float emBest = 1e9f; bool emDirect = false; int emUnit = -1, emKind = 0, emState = 0, emFalse = 0; float emT = 0.f; vector3 emAt; const array<string> EM_CAR = {"police", "ambulance", "firetruck"}, EM_NAME = {"Police", "Ambulance", "Fire department"};
void callEmergency(int k)
{
    if (emState != 0) { bad("Somebody is already on the way"); return; } if (k == 0 && wantedNow()) { good("\"We know exactly where you are. So does everybody else.\""); poSeen = pos; return; }
    emTry = 0; if (!emSend(k)) { bad("\"There's no road to you that we can find. Get to one and call again.\""); return; } emKind = k; emState = 1; emT = 0.f; emAt = pos; phoneText("911", EM_NAME[k] + " dispatched to you. Stay where you are.");
}
/// One sets out, from a road a little way off
int emTry = 0; float emWatch = 0.f, emWas = 0.f;
bool emSend(int k)
{
    vector3 at, dir, goal, along; bool found = false; float best = 1400.f, far_ = emTry == 0 ? 340.f : 240.f; game.nearestLane(pos, goal, along);
    for (int i = 0; i < 40; i++) { float a = game.rangeRandom(0.f, 6.28f), r = game.rangeRandom(110.f, far_); vector3 p = pos + vector3(cos(a) * r, 0, sin(a) * r); p.y = game.getGroundHeight(p); vector3 w, u; float d = game.nearestLane(p, w, u); if (d < 0.f || d > 60.f || flat(w, pos) < 95.f) continue; float m = 0.f; if (game.roadTrip(w + u * 4.f, goal, m) < 0.f || m < 60.f || m > best) continue; best = m * (emTry == 0 ? 1.f : game.rangeRandom(0.6f, 1.2f)); at = w; dir = u; found = true; }
    if (!found) return false; emUnit = game.addUnit(EM_CAR[k], at, atan2(-dir.z, dir.x) * 57.29578f); if (emUnit < 0) return false; emBest = 1e9f; emDirect = false; emWatch = 0.f; emWas = flat(at, pos); game.orderUnit(emUnit, 1, goal, 62.f); game.lightUnit(emUnit, 2); return true;
}
bool emHurt() { return health < 0.92f; }
void emergencyFrame(float dt)
{
    if (emState == 0) return; emT += dt; int s = game.unitState(emUnit); if (s < 0) { emUnit = -1; emState = 0; return; } vector3 c = game.unitAt(emUnit);
    if (emState == 1)
    {
        if (s == 3 || emT > 150.f) { emState = 3; emT = 0.f; phoneText("911", "They couldn't get through to you. Call again if you still need them."); return; }
        float d = flat(c, pos); if (d < emBest) emBest = d;
        // held up by whatever stands there: another one comes from somewhere else, and the last one straight across
        emWatch += dt; if (emWatch > 9.f) { bool stuck = d > emWas - 9.f && d > 30.f; emWatch = 0.f; emWas = d; if (stuck && emTry < 4) { emTry++; if (emTry < 4 && d > 70.f) { game.removeUnit(emUnit); emUnit = -1; if (!emSend(emKind)) { emState = 3; emT = 0.f; phoneText("911", "They couldn't get through to you. Call again if you still need them."); } return; } emDirect = true; vector3 to = c - pos; to.y = 0.f; to.normalise(); array<vector3> way_; for (int i = 1; i <= 12; i++) { vector3 q = c + (pos + to * 8.f - c) * (i / 12.f); q.y = game.getGroundHeight(q); way_.insertLast(q); } game.pathUnit(emUnit, way_, 28.f, 3.f); } }
        if (!emDirect && d < 150.f && (d < 45.f || d > emBest + 5.f || s == 2)) { emDirect = true; vector3 to = c - pos; to.y = 0.f; to.normalise(); array<vector3> way_; for (int i = 1; i <= 8; i++) { vector3 q = c + (pos + to * 8.f - c) * (i / 8.f); q.y = game.getGroundHeight(q); way_.insertLast(q); } game.pathUnit(emUnit, way_, 28.f, 3.f); }      // the last bit across whatever lies between the road and you
        if (d > 13.f && !(emDirect && s == 2)) return; game.orderUnit(emUnit, 0, c, 0.f); emState = 2; emT = 0.f; bool need = false; BeamClass@ t = actorById(truckId);
        if (emKind == 1) { need = emHurt(); if (need) { float f = min(money, 140.f); money -= f; health = 1.f; good("Patched up on the spot. " + cash(f)); } }
        else if (emKind == 2) { EngineClass@ e; if (@t != null) @e = t.getEngine(); need = @e != null && flat(t.getVehiclePosition(), pos) < 30.f && e.getCoolantTemp() > 112.f; if (need) { e.setTemperatures(80.f, min(95.f, e.getOilTemp()), e.getTransmissionTemp()); good("They hosed it down. Check the coolant before you drive on"); } }
        else need = helpWanted(); if (emKind == 0 && need) good("The deputy takes it from here"); if (need) emFalse = 0;
        else { emFalse++; if (emFalse >= 3) { float f = min(money, 150.f); money -= f; bad("Third false alarm. " + cash(f) + " fine"); emFalse = 0; } else say(emKind == 0 ? "\"Looks quiet to me. Call when something happens.\"" : emKind == 1 ? "\"There's nothing wrong with you. Go home.\"" : "\"Nothing's burning here.\"", 5.f); } saveSoon(); return;
    }
    if (emState == 2 && emT > 9.f) { game.lightUnit(emUnit, 0); game.orderUnit(emUnit, 3, c, 30.f); emState = 3; emT = 0.f; }
    if (emState == 3 && (flat(c, pos) > 320.f || emT > 240.f)) { game.removeUnit(emUnit); emUnit = -1; emState = 0; }
}
/// Is there anybody around the police should deal with? Set by whoever threatens the player
float helpNeeded = 0.f; bool helpWanted() { return helpNeeded > 0.f; }

// ---------------------------------------------------------------- the apps
array<string> appId = {"calls", "notes", "parts", "map", "camera"}, appName = {"Calls", "Messages", "Parts", "Map", "Camera"}; array<int> appColor = {0x2e9e55, 0x3a7bd5, 0xd9822b, 0x6a8f3c, 0x5b5f66};
void phoneAdd(string id, string name, int colour) { if (appId.find(id) >= 0) return; appId.insertLast(id); appName.insertLast(name); appColor.insertLast(colour); }

class Phone : Feature
{
    string page = ""; float slide = 0.f, scroll = 0.f, scrollTo_ = 0.f, held_ = 0.f, zoom = 0.f, clickWait = 0.f, offerT = 240.f, tick = 0.f; bool keyWas = false, camera_ = false, mouseWas = false; int open_ = -1; string said = ""; vector2 A, S; float Y = 0.f; float fovWas = 60.f;
    Phone() { id = "phone"; @thePhone = this; }
    void begin() override { emState = 0; emUnit = -1; offered.resize(0); offerT = 200.f; }
    void leave() override { stopCamera(); notes.resize(0); orders.resize(0); offered.resize(0); page = ""; popT = 0.f; emState = 0; emUnit = -1; phoneShop = false; said = ""; emFalse = 0; helpNeeded = 0.f; }
    bool busy() override { return camera_; }
    bool isOut() { return screen == number || camera_; }

    void frame(float dt) override
    {
        if (phoneShop && screen != SCR_SHOP) phoneShop = false; if (popT > 0.f) popT -= dt; if (helpNeeded > 0.f) helpNeeded -= dt; ordersFrame(dt); emergencyFrame(dt); clickWait -= dt; if (tutStep >= 0) return;
        bool key = inputs.isKeyDown(KC_BACKSPACE), press = key && !keyWas; keyWas = key;
        if (press && camera_) { stopCamera(); page = ""; openScreen(number); play("click"); }
        else if (press && screen == SCR_NONE && menuId == "" && napAt == 0 && darkT < 0.f && @actorById(truckId) != null) { if (@me != null && abs(me.getSpeed()) > 1.5f) bad("Eyes on the road. Stop first"); else { page = ""; slide = 0.f; openScreen(number); play("click"); } }
        if (@me == null && isOut() && carryId < 0) { vector3 right(-fwd.z, 0, fwd.x), h = pos + fwd * (camera_ ? 0.42f : 0.36f) + right * 0.07f + vector3(0, camera_ ? 1.48f : 1.22f, 0); game.personReach(1, h - right * 0.16f, h, camera_ ? 3 : 2); }
        if (camera_) cameraFrame(); tick -= dt; if (tick <= 0.f) { tick = 1.f; diary(); }
    }
    // ---- things that come by themselves
    bool once(string what) { string k = what + dayCount + ";"; if (said.findFirst(k) >= 0) return false; said += k; if (said.length() > 160) said = said.substr(said.length() - 120); return true; }
    void diary()
    {
        float h = game.getHour(); int d = dayCount % 7;
        if (d == 5 && h >= 8.f && h < 20.f && once("fair")) phoneText("Calder County Fair", "We're open all weekend. Fireworks tonight at 9.", "way " + int(FAIR_GATE.x) + " " + int(FAIR_GATE.z));
        if (d == 6 && h >= 8.f && h < 16.f && once("show")) phoneText("Calder County Fair", "Truck show today from 10 to 5. Bring yours, and wash it first.", "way " + int(SHOW_AT.x) + " " + int(SHOW_AT.z));
        if (d == 4 && h >= 18.f && h < 22.f && once("drag")) phoneText("Calder County Dragway", "Test and tune this weekend. Fastest one takes the pot.");
        // work that comes to you
        if (job.type != J_NONE || duty || poHide > 0.f) return; offerT -= 1.f; if (offerT > 0.f) return; offerT = 420.f + game.rangeRandom(0.f, 420.f); int from = depotNear(pos); array<int> can = {J_HAUL, J_HAUL, J_FRAGILE, J_HEAVY}; if (jobsDone() >= 3) can.insertLast(J_TOWN); if (level(0) >= 1) can.insertLast(J_RUSH); if (level(0) >= 2) can.insertLast(J_FOOD); if (jobsDone() >= 6) { can.insertLast(J_BLAST); can.insertLast(J_CHEM); }
        Job@ j = makeJob(can[int(game.rangeRandom(0.f, can.length() - 0.01f))], from); if (@j == null || j.type == J_NONE) return; j.pay = floor(j.pay * 1.15f / 5.f + 0.5f) * 5.f; offered.insertLast(@j); Job keep = job; job = j; string to = dstName(), t = j.title(); job = keep;
        phoneText(DEPOT_TOWN[from] + " depot", "Short on drivers. " + t + " to " + to + ", " + cash(j.pay) + ". That's more than the board pays. Want it?", "job " + (offered.length() - 1));
    }
    int depotNear(vector3 p) { int b = 0; float bd = 1e9f; for (uint i = 0; i < DEPOT_PARK.length(); i++) { float d = flat(DEPOT_PARK[i], p); if (d < bd) { bd = d; b = i; } } return b; }

    // ---- drawing helpers for every app
    void screen_(float dt) override
    {
        keysHere(); if (!beginScreen(dt, false)) { endScreen(); return; } standStill(); slide += (1.f - slide) * clamp(dt * 12.f, 0.f, 1.f);
        S = vector2(404, 820) * U; A = vector2(DS.x - S.x - 92 * U, DS.y - S.y - 70 * U + (1.f - slide) * 900.f * U); fillBox(A - vector2(16, 18) * U, S + vector2(32, 36) * U, rgb(0x0c0d0f), 46); edgeBox(A - vector2(16, 18) * U, S + vector2(32, 36) * U, rgb(0x3a3d42), 46, 2.f);
        dl.PushClipRect(A, A + S, true); fillBox(A, S, rgb(0x14181d), 30); if (page == "") { fillBox(A, S, rgb(0x22405a), 30); fillBox(A + vector2(0, 410 * U), vector2(S.x, 410 * U), rgb(0x1a2c3c), 30); }
        color w(1, 1, 1, 1); txt(F_BOLD, 19, A + vector2(26, 12) * U, w, phoneTime(game.getHour())); for (int i = 0; i < 4; i++) fillBox(A + vector2(318 + i * 8, 27 - 4 * i - 2) * U, vector2(5, 5 + 4 * i) * U, w, 1); edgeBox(A + vector2(356, 14) * U, vector2(26, 14) * U, w, 3); fillBox(A + vector2(358, 16) * U, vector2(18, 10) * U, w, 1);
        bool back = screenTime > 0.25f && (ImGui::IsKeyPressed(KC_ESCAPE, false) || ImGui::IsKeyPressed(KC_BACKSPACE, false)); if (!keyOn && hit(A + vector2(130, 794) * U, vector2(144, 26) * U)) back = true; fillBox(A + vector2(140, 804) * U, vector2(124, 5) * U, color(1, 1, 1, 0.6f), 3);
        float wh = ImGui::GetMouseWheel(); if (wh != 0.f) scrollTo_ = max(0.f, scrollTo_ - wh * 90.f); if (page != "") { float more = keyScroll(scroll * U, A.y + 130 * U, A.y + S.y - 80 * U) / U; if (more != 0.f) scrollTo_ = max(0.f, scroll + more); if (keyPan != 0.f) scrollTo_ = max(0.f, scrollTo_ + keyPan / U); } scroll += (scrollTo_ - scroll) * clamp(dt * 14.f, 0.f, 1.f);
        if (page == "") home(); else { dl.PushClipRect(A + vector2(0, 92 * U), A + S - vector2(0, 32 * U), true); Y = 104.f - scroll; body(dt); scrollTo_ = clamp(scrollTo_, 0.f, max(0.f, Y + scroll - 770.f)); dl.PopClipRect(); }
        dl.PopClipRect(); if (back) { play("click"); if (page == "" ) closeScreen(); else { if (open_ >= 0) open_ = -1; else page = ""; scrollTo_ = scroll = 0.f; keyFresh(); } } keyWas = true; endScreen(); if (@me != null && abs(me.getSpeed()) > 2.5f) { closeScreen(); bad("Eyes on the road"); }
    }
    void go(string p) { page = p; open_ = -1; scroll = scrollTo_ = 0.f; keyFresh(); }
    void home()
    {
        color w(1, 1, 1, 1); txtMid(F_HEAD, 62, A + vector2(202, 96) * U, w, phoneTime(game.getHour())); txtMid(F_TEXT, 21, A + vector2(202, 140) * U, color(1, 1, 1, 0.75f), weekday() + ", day " + (dayCount + 1)); int unread = 0; for (uint i = 0; i < notes.length(); i++) if (!notes[i].read) unread++;
        for (uint i = 0; i < appId.length(); i++)
        {
            vector2 a = A + vector2(32 + (i % 3) * 122, 200 + (i / 3) * 136) * U, s(96 * U, 96 * U); bool h = over(a, s); fillBox(a, s, mix(rgb(appColor[i]), w, h ? 0.15f : 0.f), 22); glyph(appId[i], a + s * 0.5f); txtMid(F_BOLD, 18, a + vector2(48, 112) * U, w, appName[i]);
            if (appId[i] == "notes" && unread > 0) { vector2 c = a + vector2(88, 8) * U; dl.AddCircleFilled(c, 15 * U, rgb(0xd8402c), 20); txtMid(F_BOLD, 18, c, w, "" + unread); }
            if (hit(a, s)) start(appId[i]);
        }
    }
    void start(string a) { if (a == "map") { closeScreen(); openMap(); } else if (a == "camera") startCamera(); else go(a); }
    void glyph(string a, vector2 c)
    {
        color w(1, 1, 1, 1); if (a == "calls") { dl.AddCircle(c, 25 * U, w, 30, 9 * U); fillBox(c + vector2(-2, -36) * U, vector2(44, 80) * U, rgb(appColor[appId.find(a)])); fillBox(c + vector2(-10, -31) * U, vector2(22, 17) * U, w, 5); fillBox(c + vector2(-10, 14) * U, vector2(22, 17) * U, w, 5); }
        else if (a == "notes") { fillBox(c - vector2(31, 26) * U, vector2(62, 42) * U, w, 10); fillBox(c + vector2(-20, 10) * U, vector2(14, 16) * U, w, 2); for (int i = 0; i < 3; i++) dl.AddCircleFilled(c + vector2(-15 + 15 * i, -5) * U, 4 * U, rgb(0x3a7bd5), 12); }
        else if (a == "map") icon(1, 1, c + vector2(0, 26) * U, 60); else if (a == "camera") { fillBox(c - vector2(32, 18) * U, vector2(64, 42) * U, w, 8); fillBox(c - vector2(12, 27) * U, vector2(24, 12) * U, w, 4); dl.AddCircleFilled(c + vector2(0, 3) * U, 14 * U, rgb(0x5b5f66), 24); dl.AddCircleFilled(c + vector2(0, 3) * U, 8 * U, w, 20); }
        else if (a == "parts") { dl.AddCircle(c, 24 * U, w, 30, 11 * U); for (int i = 0; i < 8; i++) { float q = i * 0.785f; dl.AddCircleFilled(c + vector2(cos(q), sin(q)) * 31.f * U, 6 * U, w, 10); } } else if (a == "cars") icon(7, 0, c, 84); else if (a == "market") { fillBox(c - vector2(26, 26) * U, vector2(52, 52) * U, w, 8); txtMid(F_HEAD, 44, c, rgb(appColor[appId.find(a)]), "$"); } else if (a == "wild") { dl.AddCircleFilled(c + vector2(0, 9 * U), 13 * U, w, 20); for (int i = 0; i < 4; i++) dl.AddCircleFilled(c + vector2(-19.5f + 13.f * i, i == 0 || i == 3 ? -7.f : -17.f) * U, 6.2f * U, w, 14); } else if (a == "fish") theFishing.picture(c, 74.f, "ffffff,d5eef2"); else if (a == "metal") theMetal.glyph(c); else txtMid(F_HEAD, 46, c, w, upper(a.substr(0, 1)));
    }
    void title(string s) { dl.PopClipRect(); txt(F_HEAD, 34, A + vector2(24, 46) * U, color(1, 1, 1, 1), s); dl.PushClipRect(A + vector2(0, 92 * U), A + S - vector2(0, 32 * U), true); }
    void head(string s) { txt(F_BOLD, 17, A + vector2(26, Y + 8) * U, rgb(0x8d979f), upper(s)); Y += 36.f; }
    void words(string s, color c = color(0.86f, 0.88f, 0.90f, 1)) { float h = txt(F_TEXT, 20, A + vector2(26, Y) * U, c, s, 352 * U) / U; Y += h + 14.f; }
    /// A line to press. price: on the right
    bool row(string a, string b = "", string right = "", bool on = true, int dot = 0)
    {
        float wr = right == "" ? 330.f : 250.f; float h1 = ImGui::TextSize(F_BOLD, 21 * U, a, wr * U).y / U, h2 = b == "" ? 0.f : ImGui::TextSize(F_TEXT, 18 * U, b, wr * U).y / U + 2.f, h = h1 + h2 + 24.f; vector2 p = A + vector2(14, Y) * U, s(376 * U, h * U); bool o = on && over(p, s); fillBox(p, s, o ? rgb(0x2c3640) : rgb(0x1f262d), 12);
        color w = on ? color(1, 1, 1, 1) : color(1, 1, 1, 0.45f); if (dot != 0) dl.AddCircleFilled(p + vector2(8, h * 0.5f) * U, 4 * U, rgb(dot), 10); txt(F_BOLD, 21, p + vector2(16, 12) * U, w, a, wr * U); if (b != "") txt(F_TEXT, 18, p + vector2(16, 14 + h1) * U, fade(rgb(0xa9b2b9), w.a), b, wr * U); if (right != "") txtRight(F_BOLD, 21, p + vector2(362, h * 0.5f - 12) * U, on ? rgb(0x7fd69a) : rgb(0x8d979f), right);
        Y += h + 8.f; vector2 top = A + vector2(0, 92 * U); if (on && (MP.y <= top.y || MP.y >= A.y + S.y - 32 * U)) { hotA.insertLast(p); hotS.insertLast(s); } return on && MP.y > top.y && MP.y < A.y + S.y - 32 * U && hit(p, s);
    }
    void body(float dt)
    {
        if (page == "calls") calls(); else if (page == "notes") messages(); else if (page == "parts") parts(); else if (page == "bikes") theBikes.shop.phone(this); else if (page == "fish") theFishing.page(this); else if (page == "wild") theWild.page(this); else if (page == "metal") theMetal.page(this); else if (page == "manual") theManual.page(this); else if (!tradePage(this, page, dt)) { title("Rig It"); words("Nothing here yet."); }
    }
    // ---- calls
    void calls()
    {
        title("Calls"); if (wantedNow()) { words("Nobody comes out here with the police after you."); } else
        {
            listHelp(); head("Tow truck and taxi"); if (helpDo.length() == 0) words("You're home, and so is the truck.");
            for (uint i = 0; i < helpDo.length(); i++) if (helpDo[i] != "no" && row(helpText[i], "", cash(helpCost[i]), helpDo[i].findFirst("taxi") != 0 || money >= helpCost[i])) { closeScreen(); play("phone_ring"); helpChoice(i); return; }
            if (job.type != J_NONE) words("A tow loses the job you're on.", rgb(0xe0a04a));
        }
        head("911"); for (int k = 0; k < 3; k++) if (row(EM_NAME[k], k == 0 ? "When somebody goes after you" : k == 1 ? "When you're hurt, $140" : "When the engine boils over", "", emState == 0)) { closeScreen(); play("phone_ring"); callEmergency(k); return; }
    }
    // ---- messages
    void messages()
    {
        if (open_ >= 0 && open_ < int(notes.length()))
        {
            PhoneNote@ n = notes[open_]; n.read = true; title(n.from); words(n.text); words(WEEK[n.day % 7] + ", " + phoneTime(n.hour), rgb(0x8d979f)); array<string>@ f = n.act.split(" ");
            if (f[0] == "way" && f.length() >= 3 && row("Set a waypoint", "Shown on your map")) { way = vector2(parseFloat(f[1]), parseFloat(f[2])); hasWay = true; n.act = ""; closeScreen(); good("Waypoint set"); saveSoon(); }
            if (f[0] == "job" && f.length() >= 2) { uint q = parseInt(f[1]); if (q >= offered.length() || @offered[q] == null) words("Somebody else took it.", rgb(0xe0a04a)); else if (job.type != J_NONE) words("Finish the job you're on first.", rgb(0xe0a04a)); else if (row("Take the job", "", cash(offered[q].pay))) { board.resize(1); @board[0] = offered[q]; @offered[q] = null; n.act = ""; dutyLine = trialsLine = -1; closeScreen(); boardChoice(0); } }
            tradeNote(this, n); return;
        }
        title("Messages"); if (notes.length() == 0) words("Nothing yet."); for (uint i = 0; i < notes.length(); i++) { PhoneNote@ n = notes[i]; string s = n.text; if (s.length() > 62) s = s.substr(0, 60) + "..."; if (row(n.from, s, "", true, n.read ? 0 : 0x4da3ff)) { open_ = i; scroll = scrollTo_ = 0.f; } }
    }
    // ---- parts
    void parts()
    {
        title("Parts"); words("A van brings it to whichever of your garages is nearest. $6 a part, $25 for the heavy ones.");
        array<Rig@>@ mine_ = myRigs(); if (mine_.length() > 1) { head("For which one"); for (uint i = 0; i < mine_.length(); i++) if (row(carName(mine_[i]), "", mine_[i] is pcCar() ? "this one" : "")) @pcRig = mine_[i]; head("Stores"); }
        Rig@ was_ = rig; @rig = pcCar(); initComputer(); @rig = was_;
        for (uint i = 0; i < stores.length(); i++) { if (stores[i].iconKind == "truck" || stores[i].iconKind == "") continue; if (row(stores[i].name, stores[i].sub, "")) { closeScreen(); openScreen(SCR_SHOP); inStore = -1; phoneShop = true; goSite(i); return; } }
        if (orders.length() > 0) head("On the way"); for (uint i = 0; i < orders.length(); i++) { int m = int(orders[i].left * 24.f / 60.f) + 1; row(kindName(orders[i].kind), "", m > 60 ? "1 h " + (m - 60) + " min" : m + " min", false); }
    }
    // ---- camera
    void startCamera() { if (@me != null) { bad("Get out to take a picture"); return; } closeScreen(); camera_ = true; game.personHide(true); zoom = 0.f; clickWait = 0.4f; CVarClass@ f = console.cVarFind("gfx_fov_external"); if (@f != null) fovWas = f.getInt(); tool = T_NONE; }
    void stopCamera() { if (!camera_) return; camera_ = false; game.personHide(false); console.cVarSet("gfx_fov_external", "" + int(fovWas)); console.cVarSet("gfx_fov_internal", "" + int(fovWas)); }
    void cameraFrame()
    {
        if (screen != SCR_NONE || menuId != "" || carryId >= 0 || (@me != null && abs(me.getSpeed()) > 2.f)) { stopCamera(); return; } float wh = ImGui::GetMouseWheel(); if (wh != 0.f) { zoom = clamp(zoom + (wh > 0.f ? 0.12f : -0.12f), 0.f, 1.f); int v = int(fovWas * (1.f - 0.72f * zoom)); console.cVarSet("gfx_fov_external", "" + v); console.cVarSet("gfx_fov_internal", "" + v); }
        bool m = ImGui::IsMouseDown(0); if (m && !mouseWas && clickWait <= 0.f) { clickWait = 0.8f; game.takePhoto(); theWild.snap(); play("phone_shutter", pos + vector3(0, 1.4f, 0), 0.8f); flash_ = 0.35f; } mouseWas = m;
    }
    float flash_ = 0.f;
    void draw(float dt) override
    {
        if (popT > 0.f && !isOut()) { float k = clamp(min(popT, 7.f - popT) * 4.f, 0.f, 1.f); banner(k); } if (!camera_) return; if (flash_ > 0.f) flash_ -= dt; layer("rigit_lens"); vector2 m = DS * 0.5f, h = vector2(620, 400) * U; color w(1, 1, 1, 0.9f);
        for (int i = 0; i < 4; i++) { float sx = i % 2 == 0 ? -1.f : 1.f, sy = i < 2 ? -1.f : 1.f; vector2 c = m + vector2(h.x * sx, h.y * sy); dl.AddLine(c, c - vector2(60 * U * sx, 0), w, 3 * U); dl.AddLine(c, c - vector2(0, 60 * U * sy), w, 3 * U); }
        halo(F_BOLD, 22, m + vector2(0, h.y + 30 * U), w, color(0, 0, 0, 0.7f), "Click: take the photo    Wheel: zoom    BACKSPACE: put it away"); if (flash_ > 0.f) dl.AddRectFilled(vector2(0, 0), DS, color(1, 1, 1, flash_)); endLayer();
    }
    void layer(string n) { DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool o = true; ImGui::Begin(n, o, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false); }
    void endLayer() { dl.PopClipRect(); ImGui::End(); }
    void banner(float k)
    {
        layer("rigit_phone_pop"); vector2 s(430 * U, 96 * U), a(DS.x - s.x - 26 * U, (84.f - (1.f - k) * 190.f) * U); fillBox(a, s, rgb(0x171b20, 0.94f), 18); fillBox(a + vector2(16, 20) * U, vector2(52, 52) * U, rgb(0x3a7bd5), 13); fillBox(a + vector2(27, 33) * U, vector2(30, 20) * U, color(1, 1, 1, 1), 5); string t = popText; if (t.length() > 78) t = t.substr(0, 76) + "...";
        txt(F_BOLD, 20, a + vector2(82, 14) * U, color(1, 1, 1, 1), popFrom); txt(F_TEXT, 17, a + vector2(82, 38) * U, rgb(0xb9c1c8), t, 330 * U); endLayer();
    }

    void save(LocalStorageClass@ d) override
    {
        d.setInt("phone_n", notes.length()); for (uint i = 0; i < notes.length(); i++) { PhoneNote@ n = notes[i]; string act = n.act.findFirst("job") == 0 ? "gone" : n.act; d.setString("phone_" + i, n.day + "|" + num(n.hour) + "|" + (n.read ? "1" : "0") + "|" + act + "|" + n.from + "|" + n.text); }
        d.setInt("phone_o", orders.length()); for (uint i = 0; i < orders.length(); i++) d.setString("phone_o" + i, orders[i].kind + "|" + num(orders[i].left) + "|" + spot(orders[i].at)); d.setString("phone_said", said == "" ? "-" : said); d.setInt("phone_false", emFalse);
    }
    void load(LocalStorageClass@ d) override
    {
        notes.resize(0); orders.resize(0); if (!d.exists("phone_n")) return; int n = min(25, d.getInt("phone_n")); for (int i = 0; i < n; i++) { array<string>@ f = d.getString("phone_" + i).split("|"); if (f.length() < 6) continue; PhoneNote q; q.day = parseInt(f[0]); q.hour = parseFloat(f[1]); q.read = f[2] == "1"; q.act = f[3]; q.from = f[4]; q.text = f[5]; notes.insertLast(@q); }
        n = d.getInt("phone_o"); for (int i = 0; i < n && i < 60; i++) { array<string>@ f = d.getString("phone_o" + i).split("|"); if (f.length() < 3 || (!pocketThing(f[0]) && !bikeThing(f[0]) && kindOf(f[0]) < 0 && ITEM_KINDS.find(f[0]) < 0)) continue; PhoneOrder o; o.kind = f[0]; o.left = parseFloat(f[1]); o.at = unSpot(f[2]); orders.insertLast(@o); } said = d.getString("phone_said"); if (said == "-") said = ""; emFalse = d.getInt("phone_false");
    }
}
