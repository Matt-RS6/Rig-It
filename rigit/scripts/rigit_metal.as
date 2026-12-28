// Rig It: metal detecting. Sports stores sell the detector. Out on the beaches, along rivers and lakes and on the old camp grounds it beeps, faster and
// higher the closer the coil is to what somebody lost there. Dig it up: most of it is junk, some of it isn't. Pawn shops buy it. Included by rigit_list_play.as.

// one line for each: name | where (a both, s shores, c camp grounds) | $ least and most | how rare, from 1 | 1 = lies deep | picture | color
const array<string> FIND = {
    "Bottle cap|a|0|0|1|0|cap|b5382c", "Pull tab|a|0|0|1|0|tab|c3cbd0", "Rusty nail|a|0|0|1.4|0|nail|7d4c2c", "Fishing sinker|s|1|2|2|0|ball|7c8288",
    "Loose change|a|2|5|1.2|0|coin|b9a06a", "Tent peg|c|1|2|1.6|0|nail|aab2b8", "Brass key|a|2|4|2.4|0|key|c79a3e", "Toy car|a|4|12|3|0|car|c23b2e",
    "Wheat penny|a|3|10|2.4|0|coin|a8683a", "Buffalo nickel|a|7|19|3|0|coin|a9adae", "Mercury dime|a|10|26|3.4|0|coin|ccd3d8", "Silver half dollar|a|19|38|4.2|1|coin|c6ced4",
    "Silver dollar|a|48|115|5.4|1|coin|d6dde2", "Gold eagle|a|380|780|8.4|1|coin|e6b53c", "Old wrench|c|5|15|2.8|0|wrench|7a7f84", "Pocket knife|c|7|24|3.2|0|knife|6d4a30",
    "Axe head|c|14|34|4|1|axe|6f655c", "Horseshoe|c|5|14|3|0|shoe|6b5b4e", "Belt buckle|c|9|28|3.6|0|buckle|c09a4a", "Harmonica|c|8|22|4|0|bar|b8c0c6",
    "Ship's button|s|12|34|3.8|1|coin|b98f3e", "Silver spoon|a|14|40|4.4|1|spoon|cfd6da", "Wristwatch|s|16|65|4.4|0|watch|c9b26a", "Silver earring|s|11|36|3.8|0|ring|d3dade",
    "Silver ring|a|20|58|5|0|ring|d3dade", "Gold chain|s|140|330|7|1|chain|e2b13a", "Gold ring|a|110|270|6.2|0|ring|e6b53c"};
const array<string> DET_NAME = {"", "Beach detector", "Deep detector"}; const array<int> DET_COST = {0, 95, 290}; const array<float> DET_HEARS = {0.f, 2.5f, 3.4f}; const array<string> DET_SAYS = {"", "finds what lies on top", "reaches further and deeper"};
const float FIND_CELL = 8.f; const int DUG_DAYS = 4, POUCH = 40;      // about one in two squares of 26 by 26 ft has something in it
class Found { int kind = 0; float worth = 0.f; }
class Buried { bool there = false; vector3 p; int cx = 0, cz = 0; }
class DugUp { int cx = 0, cz = 0, day = 0; }
string findWord(int k, uint n) { return FIND[k].split("|")[n]; }

Detecting@ theMetal = null;
/// What sports stores have for it, see goodsOf()
void metalGoods(Goods@ g) { int have = @theMetal == null ? 0 : theMetal.kit; for (int i = have + 1; i <= 2; i++) g.deed("metal:" + i, DET_NAME[i] + ", " + DET_SAYS[i], DET_COST[i]); }
bool metalBuy(string k) { if (k.findFirst("metal:") != 0 || @theMetal == null) return false; theMetal.bought(parseInt(k.substr(6))); openGoods(shopRoom); return true; }
/// A sound at another pitch, 1 = as it is
void playAt(string name, vector3 at, float gain, float pitch) { Snd@ s = snd(name); SoundScriptInstanceClass@ i = s.s.getHandle(); if (@i == null) return; i.setPosition(at); i.setGain(gain); i.setPitch(pitch); i.start(); }

class Detecting : Feature
{
    int kit = 0, state_ = 0, shownKind = -1, sold = 0; array<int> count; array<float> best; array<Found@> pouch; array<DugUp@> dug; dictionary squares; int squaresDay = -1; array<vector3> camps; array<Ogre::SceneNode@> holes; array<vector3> holeAt; Ogre::SceneNode@ hole = null;      // state_: 0 put away, 1 searching, 2 digging
    float beepT = 0.f, near_ = 0.f, off_ = 9.f, t_ = 0.f, speed = 0.f, lost = 0.f, cardT = 0.f, cardWorth = 0.f; bool cardNew = false, qWas = false; int stroke = 0; vector3 coil, was, digAt, stood; Buried@ under = null;
    Detecting() { id = "metal"; @theMetal = this; count.resize(FIND.length()); best.resize(FIND.length()); }
    void begin() override
    {
        phoneAdd("metal", "Finds", 0xa8792c); camps.resize(0); for (uint i = 0; i + 2 < CAMP_RING.length(); i += 3) { vector3 m = (CAMP_RING[i] + CAMP_RING[i + 2]) * 0.5f; camps.insertLast(CAMP_RING[i + 1] - (CAMP_RING[i + 1] - m) * 3.5f); }      // the rings are at the back of a camp, this is its middle
    }
    void leave() override { state_ = 0; @hole = null; @under = null; holes.resize(0); holeAt.resize(0); squares.deleteAll(); if (ours(handMesh)) handMesh = ""; kit = sold = 0; pouch.resize(0); dug.resize(0); cardT = 0.f; for (uint i = 0; i < FIND.length(); i++) { count[i] = 0; best[i] = 0.f; } }
    bool ours(string m) { return m == "rigit_tool_detector.mesh" || m == "rigit_tool_spade.mesh"; }
    bool busy() override { return state_ != 0; }
    void stop() { state_ = 0; @under = null; near_ = 0.f; if (ours(handMesh)) handMesh = ""; if (@hole != null) { hideNode(hole); @hole = null; } }
    void bought(int n) { kit = max(kit, n); good("The " + lower(DET_NAME[kit]) + " is yours. Take it to a beach, a river bank or an old camp ground and look at the ground"); saveSoon(); }
    float value() { float v = 0.f; for (uint i = 0; i < pouch.length(); i++) v += pouch[i].worth; return v; }

    // ---------------------------------------------------------------- what lies where
    /// 0 a shore, 1 a camp ground, -1 nothing worth a look
    int groundKind(vector3 p)
    {
        float g = game.getGroundHeight(p); p.y = g; if (game.isPaved(p) || game.getSurfaceHeight(p + vector3(0, 12.f, 0)) > g + 0.35f) return -1; vector3 l, d; float o = game.nearestLane(p, l, d); if (o >= 0.f && o < 5.f) return -1; if (theShoes.at >= 0 && (flat(p, theShoes.pit[0]) < 1.8f || flat(p, theShoes.pit[1]) < 1.8f)) return -1; for (uint i = 0; i < camps.length(); i++) if (flat(p, camps[i]) < 40.f) return 1;
        for (int i = 0; i < 16; i++) { float a = i * 0.7854f, r = i < 8 ? 15.f : 34.f; vector3 q = p + vector3(cos(a) * r, 0, sin(a) * r); int k; float y; if (kindOfWater(q, k, y) && g - y < 3.4f && g - y > -0.4f) return 0; } return -1;
    }
    /// The same place has something else in it every few days, and nothing for a while once you were there
    Buried@ square(int cx, int cz)
    {
        if (squaresDay != dayCount || squares.getSize() > 400) { squares.deleteAll(); squaresDay = dayCount; } string key = cx + " " + cz; Buried@ b; if (squares.get(key, @b)) return b; @b = Buried(); b.cx = cx; b.cz = cz; squares.set(key, @b); int turn = (dayCount + int(mixed(uint(cx), uint(cz)) % 5)) / 5; uint h = mixed(uint(cx) * 7919 + uint(cz), 31 + uint(turn)); if (h % 100 >= 47) return b;
        b.p = vector3((cx + 0.1f + 0.8f * ((h >> 8) % 100) / 100.f) * FIND_CELL, 0, (cz + 0.1f + 0.8f * ((h >> 16) % 100) / 100.f) * FIND_CELL); for (uint i = 0; i < dug.length(); i++) if (dug[i].cx == cx && dug[i].cz == cz && dayCount < dug[i].day + DUG_DAYS) return b; b.there = groundKind(b.p) >= 0; b.p.y = game.getGroundHeight(b.p); return b;
    }
    void listen()
    {
        int cx = int(coil.x / FIND_CELL), cz = int(coil.z / FIND_CELL); @under = null; off_ = 9.f; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) { Buried@ b = square(cx + i, cz + j); if (!b.there) continue; float d = flat(b.p, coil); if (d < off_) { off_ = d; @under = b; } } near_ = clamp(1.f - (off_ - 0.12f) / DET_HEARS[kit], 0.f, 1.f);
    }
    /// Which of them is it?
    int whatIsIt(bool camp)
    {
        array<float> g(FIND.length()); float sum = 0.f; for (uint i = 0; i < FIND.length(); i++) { array<string>@ f = FIND[i].split("|"); g[i] = f[1] == "a" || f[1] == (camp ? "c" : "s") ? 1.f / pow(1.9f, parseFloat(f[4]) - 1.f) * (f[5] == "1" && kit < 2 ? 0.12f : 1.f) : 0.f; sum += g[i]; } float x = roll(0.f, sum); for (uint i = 0; i < FIND.length(); i++) { x -= g[i]; if (g[i] > 0.f && x <= 0.f) return i; } return 0;
    }

    // ---------------------------------------------------------------- with the thing in your hands
    void offers(BeamClass@ t) override
    {
        if (@me != null || carryId >= 0) return; if (state_ == 1) { if (near_ > 0.f && speed < 1.2f && on(coil, 0.5f)) offer("metal:dig", "Dig here", 0.05f); return; } if (state_ != 0) return;
        if (roomNow >= 0) { if (pouch.length() == 0 || game.roomName(roomNow) != "PAWN" || clerkRoom != roomNow || flat(pos, game.roomPoint(roomNow, "till")) > 2.1f || !clerkEyed()) return; offer("metal:sell", "Sell what you dug up, " + cash(value()), 0.1f, 0.8f); if (offId == "metal:sell") offerTap("room:talk", "See what they have"); return; }
        if (kit == 0 || tool != T_NONE || theShoes.game_ != 0 || game.getCameraDirection().y > -0.2f) return; vector3 e = game.getCameraPosition(), d = game.getCameraDirection(), q = e + d * ((e.y - pos.y) / -d.y); if (flat(q, pos) > 3.2f) return; q.y = pos.y; if (tryAt.distance(q) > 1.5f || now > tryT) { tryAt = q; tryT = now + 3.f; tryOk = groundKind(q) >= 0; } if (tryOk) offer("metal:start", "Search the ground with the " + lower(DET_NAME[kit]), 7.f);
    }
    vector3 tryAt; float tryT = 0.f; bool tryOk = false;
    void action(string what, BeamClass@ t) override
    {
        if (what == "start") { state_ = 1; handMesh = "rigit_tool_detector.mesh"; beepT = 0.3f; speed = lost = 0.f; was = pos; cardT = 0.f; coil = pos + fwd * 1.3f; playAt("detector", coil, 0.4f, 0.8f); }
        else if (what == "dig" && state_ == 1) { state_ = 2; t_ = 0.f; stroke = 0; digAt = coil; stood = pos; handMesh = "rigit_tool_spade.mesh"; vector3 h = digAt; h.y = game.getGroundHeight(h); @hole = spawnProp("rigit_dughole.mesh", h, roll(0.f, 360.f)); if (@hole != null) hole.setScale(vector3(0.3f, 0.2f, 0.3f)); }
        else if (what == "sell") { float v = value(); int n = pouch.length(); sold += n; pouch.resize(0); earn(v, n == 1 ? "for the one thing" : "for " + n + " things out of the ground"); }
    }
    void frame(float dt) override
    {
        if (cardT > 0.f) cardT -= dt; for (int i = int(holes.length()) - 1; i >= 0; i--) if (flat(holeAt[i], pos) > 140.f || holes.length() > 12) { hideNode(holes[i]); holes.removeAt(i); holeAt.removeAt(i); break; }
        if (state_ == 0) return; if (@me != null || carryId >= 0 || tool != T_NONE || darkT >= 0.f || napAt != 0 || game.getPersonBoarding() != 0 || indoors()) { stop(); return; } if (screen != SCR_NONE || menuId != "") return;
        bool q = inputs.isKeyDown(KC_Q), press = q && !qWas; qWas = q; if (press) { bool dig = state_ == 2; stop(); if (dig) action("start", null); else play("pick", pos, 0.5f); return; } if (state_ == 2) { digging(dt); return; }
        if (dt > 0.f) speed += (flat(pos, was) / dt - speed) * clamp(dt * 5.f, 0.f, 1.f); was = pos; vector3 d = game.getCameraDirection(); d.y = 0; d.normalise(); if (d.dotProduct(fwd) < 0.55f) { if (speed < 0.4f) game.setPersonRotation(radian(atan2(d.z, d.x))); d = fwd; } coil = pos + d * 1.30f; coil.y = game.getSurfaceHeight(coil + vector3(0, 1.f, 0)); listen();
        vector3 c = coil + vector3(-d.z, 0, d.x) * (sin(now * 2.7f) * 0.22f) + vector3(0, 0.05f, 0); game.personReach(14, c, c, 3); bool fast = speed > 3.2f; if (fast) near_ = 0.f;
        beepT -= dt; if (near_ > 0.f && beepT <= 0.f) { beepT = 0.09f + 1.05f * pow(1.f - near_, 1.25f); playAt("detector", coil, 0.22f + 0.24f * near_, 0.70f + 1.15f * near_ * near_); }
        bool ground = groundNow(); lost = ground ? 0.f : lost + dt; if (lost > 25.f) { stop(); say("You put the detector away", 2.5f); return; }
        objTitle = upper(DET_NAME[kit]); objText = (!ground ? "Nobody loses anything here. Beaches, river banks and camp grounds are the places." : fast ? "Too fast. It needs a slow walk." : near_ <= 0.f ? "Walk slowly and listen." : near_ < 0.86f ? "Something's there. Faster and higher means closer." : "Right under the coil. Look at the coil and press E to dig.") + "\nQ puts it away.";
    }
    float groundT = 0.f; bool groundOk = true; bool groundNow() { if (now > groundT || groundT > now + 5.f) { groundT = now + 1.f; groundOk = groundKind(coil) >= 0; } return groundOk; }
    void digging(float dt)
    {
        if (flat(pos, stood) > 0.7f) { stop(); action("start", null); return; } t_ += dt; float beat = t_ * 1.15f; vector3 p = pos + (digAt - pos) * 0.52f; p.y = digAt.y + 0.30f + 0.15f * abs(cos(beat * 3.1416f)); game.personReach(0, p, p, 2); game.setPersonRotation(radian(atan2(digAt.z - pos.z, digAt.x - pos.x))); if (int(beat + 0.45f) > stroke) { stroke++; if (stroke < 4) play("dig_" + stroke, digAt, 0.7f); }
        float k = clamp(t_ / 2.6f, 0.f, 1.f); if (@hole != null) hole.setScale(vector3(0.3f + 0.7f * k, 0.2f + 0.8f * k, 0.3f + 0.7f * k)); objTitle = "DIGGING"; objText = "Q or a step back: leave it."; if (t_ < 2.75f) return;
        if (@hole != null) { holes.insertLast(hole); holeAt.insertLast(digAt); @hole = null; } state_ = 1; handMesh = "rigit_tool_detector.mesh"; was = pos; speed = 0.f; beepT = 0.4f; coil = digAt; listen(); if (@under == null || off_ > 0.45f) { say(near_ > 0.f ? "Dirt, and more dirt. It isn't right here yet" : "Nothing but dirt", 3.f); return; } unearthed();
    }
    void unearthed()
    {
        DugUp u; u.cx = under.cx; u.cz = under.cz; u.day = dayCount; dug.insertLast(@u); while (dug.length() > 0 && dayCount >= dug[0].day + DUG_DAYS) dug.removeAt(0); if (dug.length() > 240) dug.removeAt(0); under.there = false; int k = whatIsIt(groundKind(digAt) == 1); array<string>@ f = FIND[k].split("|"); float a = parseFloat(f[2]), b = parseFloat(f[3]), q = roll(0.f, 1.f); float v = floor(a + (b - a) * q * (0.35f + 0.65f * q) + 0.5f);
        count[k]++; cardNew = count[k] == 1; best[k] = max(best[k], v); shownKind = k; cardWorth = v; cardT = 6.f; bool full = int(pouch.length()) >= POUCH; if (v >= 1.f && !full) { Found n; n.kind = k; n.worth = v; pouch.insertLast(@n); }
        play(v >= 100.f ? "cash" : v >= 1.f ? "good" : "drop_can", digAt, v >= 1.f ? 0.5f : 0.3f); if (v < 1.f) say(f[0] + ". Junk, but the ground is cleaner now", 3.5f); else if (full) bad(f[0] + ". No room in the pouch, pawn shops buy what's in it"); else good(f[0] + ", worth " + cash(v)); saveSoon();
    }

    // ---------------------------------------------------------------- on the screen
    void draw(float dt) override
    {
        if (state_ == 0 && cardT <= 0.f) return; thePhone.layer("rigit_metal"); if (state_ == 1) { int n = 16, lit = int(near_ * n + 0.6f); vector2 z(22, 26), a = vector2(DS.x * 0.5f, DS.y * 0.715f) - vector2(n * 13.f, 0) * U; fillBox(a - vector2(8, 7) * U, vector2(n * 26.f + 12.f, 40) * U, color(0, 0, 0, 0.55f), 8); for (int i = 0; i < n; i++) fillBox(a + vector2(i * 26.f, 0) * U, z * U, i < lit ? (i < 7 ? rgb(0x5fc27e) : i < 13 ? rgb(0xf0b93c) : rgb(0xe2523b)) : rgb(0x2a3136), 3); }
        if (cardT > 0.f && shownKind >= 0) { float k = clamp(min(cardT, 6.f - cardT) * 4.f, 0.f, 1.f); vector2 s(400 * U, 118 * U), a(DS.x - (s.x + 26 * U) * k, DS.y * 0.34f); fillBox(a, s, rgb(0x171b20, 0.94f), 16); fillBox(a + vector2(14, 14) * U, vector2(90, 90) * U, rgb(0x3b3022), 12); picture(a + vector2(59, 59) * U, 74.f, shownKind); txt(F_BOLD, 24, a + vector2(120, 18) * U, color(1, 1, 1, 1), findWord(shownKind, 0), 268 * U); txt(F_TEXT, 19, a + vector2(120, 50) * U, rgb(0xb9c1c8), cardWorth < 1.f ? "Worth nothing" : "Worth " + cash(cardWorth)); txt(F_TEXT, 19, a + vector2(120, 76) * U, cardNew ? rgb(0xf0b93c) : rgb(0xb9c1c8), cardNew ? "The first one you found" : "Number " + count[shownKind]); } thePhone.endLayer();
    }
    void page(Phone@ p)
    {
        int n = 0; for (uint i = 0; i < count.length(); i++) if (count[i] > 0) n++; p.title("Finds"); p.words(n + " of " + FIND.length() + " kinds found. " + (kit == 0 ? "Sports stores sell metal detectors." : DET_NAME[kit] + ". Beaches, river banks and camp grounds are the places.") + (pouch.length() > 0 ? "\nIn the pouch: " + pouch.length() + " of " + POUCH + ", worth " + cash(value()) + ". Pawn shops buy it." : ""));
        p.head("Camp grounds nearby"); array<int> done; for (int r = 0; r < 2; r++) { int b = -1; for (uint i = 0; i < camps.length() && i < CAMP.length(); i++) if (done.find(i) < 0 && (b < 0 || flat(camps[i], pos) < flat(camps[b], pos))) b = i; if (b < 0) break; done.insertLast(b); if (p.row(CAMP[b], kmText(flat(camps[b], pos)) + ". Sets a waypoint")) { way = vector2(camps[b].x, camps[b].z); hasWay = true; closeScreen(); good("Waypoint set to " + CAMP[b]); return; } }
        p.head("Your collection"); for (uint i = 0; i < FIND.length(); i++) { array<string>@ f = FIND[i].split("|"); bool have = count[i] > 0; float y0 = p.Y; p.row(have ? f[0] : "Not found yet", have ? count[i] + " found" + (best[i] >= 1.f ? ", the best worth " + cash(best[i]) : ", worth nothing") : f[1] == "a" ? "Shores and camp grounds" : f[1] == "s" ? "Beaches, rivers and lakes" : "Camp grounds", "", have); picture(p.A + vector2(350, y0 + 32) * U, 46.f, i, have); }
    }
    void picture(vector2 c, float w, int k, bool have = true)
    {
        array<string>@ f = FIND[k].split("|"); string s = f[6]; color a = have ? rgb(int(parseInt(f[7], 16))) : rgb(0x3a4249), d = mix(a, rgb(0x000000), 0.35f), l = mix(a, rgb(0xffffff), 0.35f); w *= U;
        if (s == "coin") { dl.AddCircleFilled(c, w * 0.40f, d, 28); dl.AddCircleFilled(c, w * 0.35f, a, 28); dl.AddCircleFilled(c + vector2(-0.03f, -0.07f) * w, w * 0.12f, l, 16); dl.AddTriangleFilled(c + vector2(-0.19f, 0.20f) * w, c + vector2(0.15f, 0.20f) * w, c + vector2(-0.03f, -0.02f) * w, l); }
        else if (s == "cap") { for (int i = 0; i < 14; i++) dl.AddCircleFilled(c + vector2(cos(i * 0.449f), sin(i * 0.449f)) * (w * 0.33f), w * 0.07f, d, 8); dl.AddCircleFilled(c, w * 0.32f, a, 26); dl.AddCircle(c, w * 0.19f, l, 22, w * 0.05f); }
        else if (s == "tab") { dl.AddCircle(c + vector2(0, -0.08f) * w, w * 0.20f, a, 22, w * 0.09f); fillBox(c + vector2(-0.09f, 0.08f) * w, vector2(w * 0.18f, w * 0.28f), a, 4); }
        else if (s == "ring") { dl.AddCircle(c + vector2(0, 0.07f) * w, w * 0.27f, d, 28, w * 0.12f); dl.AddCircle(c + vector2(0, 0.06f) * w, w * 0.27f, a, 28, w * 0.07f); dl.AddTriangleFilled(c + vector2(-0.11f, -0.30f) * w, c + vector2(0.11f, -0.30f) * w, c + vector2(0, -0.14f) * w, l); }
        else if (s == "ball") { dl.AddCircleFilled(c + vector2(0, 0.06f) * w, w * 0.25f, a, 22); dl.AddCircle(c + vector2(0, -0.25f) * w, w * 0.08f, d, 14, w * 0.05f); dl.AddCircleFilled(c + vector2(-0.08f, -0.02f) * w, w * 0.06f, l, 10); }
        else if (s == "nail") { dl.AddLine(c + vector2(-0.30f, -0.30f) * w, c + vector2(0.32f, 0.32f) * w, a, w * 0.09f); dl.AddLine(c + vector2(-0.38f, -0.20f) * w, c + vector2(-0.20f, -0.38f) * w, a, w * 0.10f); }
        else if (s == "key") { dl.AddCircle(c + vector2(-0.20f, -0.20f) * w, w * 0.14f, a, 18, w * 0.08f); dl.AddLine(c + vector2(-0.09f, -0.09f) * w, c + vector2(0.32f, 0.32f) * w, a, w * 0.09f); dl.AddLine(c + vector2(0.20f, 0.20f) * w, c + vector2(0.31f, 0.09f) * w, a, w * 0.08f); }
        else if (s == "car") { fillBox(c + vector2(-0.40f, -0.06f) * w, vector2(w * 0.80f, w * 0.20f), a, 4); fillBox(c + vector2(-0.20f, -0.22f) * w, vector2(w * 0.38f, w * 0.18f), d, 4); dl.AddCircleFilled(c + vector2(-0.22f, 0.16f) * w, w * 0.09f, rgb(0x14181b), 14); dl.AddCircleFilled(c + vector2(0.22f, 0.16f) * w, w * 0.09f, rgb(0x14181b), 14); }
        else if (s == "wrench") { dl.AddLine(c + vector2(-0.26f, 0.26f) * w, c + vector2(0.20f, -0.20f) * w, a, w * 0.14f); dl.AddCircle(c + vector2(-0.27f, 0.27f) * w, w * 0.10f, a, 16, w * 0.08f); dl.AddCircle(c + vector2(0.25f, -0.25f) * w, w * 0.13f, a, 16, w * 0.10f); }
        else if (s == "knife") { dl.AddLine(c + vector2(-0.34f, 0.22f) * w, c + vector2(0.02f, 0.04f) * w, a, w * 0.17f); dl.AddTriangleFilled(c + vector2(-0.02f, -0.04f) * w, c + vector2(0.04f, 0.10f) * w, c + vector2(0.40f, -0.22f) * w, have ? rgb(0xc9d1d6) : a); }
        else if (s == "axe") { dl.AddTriangleFilled(c + vector2(-0.30f, -0.08f) * w, c + vector2(-0.30f, 0.14f) * w, c + vector2(0.34f, -0.30f) * w, a); dl.AddTriangleFilled(c + vector2(-0.30f, 0.14f) * w, c + vector2(0.34f, -0.30f) * w, c + vector2(0.34f, 0.34f) * w, a); dl.AddLine(c + vector2(0.34f, -0.30f) * w, c + vector2(0.34f, 0.34f) * w, l, w * 0.05f); }
        else if (s == "shoe") for (int i = 0; i < 13; i++) { float g = -2.35f + i * 0.392f; dl.AddCircleFilled(c + vector2(sin(g) * 0.27f, -cos(g) * 0.31f) * w, w * 0.075f, a, 12); }
        else if (s == "buckle") { fillBox(c + vector2(-0.38f, -0.26f) * w, vector2(w * 0.76f, w * 0.52f), a, 9); fillBox(c + vector2(-0.30f, -0.18f) * w, vector2(w * 0.60f, w * 0.36f), d, 6); dl.AddCircleFilled(c, w * 0.12f, l, 18); }
        else if (s == "bar") { fillBox(c + vector2(-0.40f, -0.15f) * w, vector2(w * 0.80f, w * 0.30f), a, 6); for (int i = 0; i < 7; i++) fillBox(c + vector2(-0.33f + i * 0.098f, -0.05f) * w, vector2(w * 0.05f, w * 0.10f), rgb(0x14181b), 1); }
        else if (s == "spoon") { dl.AddLine(c + vector2(-0.32f, 0.32f) * w, c + vector2(0.12f, -0.12f) * w, a, w * 0.07f); dl.AddCircleFilled(c + vector2(0.17f, -0.17f) * w, w * 0.15f, a, 20); dl.AddCircleFilled(c + vector2(0.25f, -0.25f) * w, w * 0.12f, a, 20); dl.AddCircleFilled(c + vector2(0.20f, -0.20f) * w, w * 0.09f, d, 16); }
        else if (s == "watch") { fillBox(c + vector2(-0.10f, -0.42f) * w, vector2(w * 0.20f, w * 0.84f), have ? rgb(0x4a3526) : d, 4); dl.AddCircleFilled(c, w * 0.24f, a, 26); dl.AddCircleFilled(c, w * 0.18f, have ? rgb(0xf4f1e8) : d, 24); dl.AddLine(c, c + vector2(0, -0.13f) * w, rgb(0x14181b), w * 0.03f); dl.AddLine(c, c + vector2(0.09f, 0.04f) * w, rgb(0x14181b), w * 0.03f); }
        else for (int i = 0; i < 12; i++) { float g = -2.6f + i * 0.473f; dl.AddCircle(c + vector2(sin(g) * 0.30f, -cos(g) * 0.24f) * w, w * 0.05f, a, 10, w * 0.035f); }
    }
    void glyph(vector2 c) { color w(1, 1, 1, 1); dl.AddLine(c + vector2(-22, -30) * U, c + vector2(8, 14) * U, w, 6 * U); dl.AddCircle(c + vector2(14, 21) * U, 14 * U, w, 24, 6 * U); dl.AddLine(c + vector2(-30, -20) * U, c + vector2(-14, -32) * U, w, 6 * U); }

    void save(LocalStorageClass@ d) override
    {
        d.setInt("metal_kit", kit); d.setInt("metal_sold", sold); string s = ""; for (uint i = 0; i < FIND.length(); i++) if (count[i] > 0) s += findWord(i, 0) + ":" + count[i] + ":" + int(best[i]) + ";"; d.setString("metal_log", s == "" ? "-" : s); s = ""; for (uint i = 0; i < pouch.length(); i++) s += findWord(pouch[i].kind, 0) + ":" + int(pouch[i].worth) + ";"; d.setString("metal_pouch", s == "" ? "-" : s); s = ""; for (uint i = 0; i < dug.length(); i++) if (dayCount < dug[i].day + DUG_DAYS) s += dug[i].cx + ":" + dug[i].cz + ":" + dug[i].day + ";"; d.setString("metal_dug", s == "" ? "-" : s);
    }
    int named(string n) { for (uint i = 0; i < FIND.length(); i++) if (findWord(i, 0) == n) return i; return -1; }
    void load(LocalStorageClass@ d) override
    {
        leave(); if (!d.exists("metal_kit")) return; kit = clampI(d.getInt("metal_kit"), 0, 2); if (d.exists("metal_sold")) sold = d.getInt("metal_sold"); if (!d.exists("metal_log") || !d.exists("metal_pouch") || !d.exists("metal_dug")) return;
        array<string>@ l = d.getString("metal_log").split(";"); for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(":"); if (f.length() < 3) continue; int k = named(f[0]); if (k >= 0) { count[k] = parseInt(f[1]); best[k] = parseFloat(f[2]); } } @l = d.getString("metal_pouch").split(";"); for (uint i = 0; i < l.length() && int(pouch.length()) < POUCH; i++) { array<string>@ f = l[i].split(":"); if (f.length() < 2) continue; Found n; n.kind = named(f[0]); n.worth = parseFloat(f[1]); if (n.kind >= 0) pouch.insertLast(@n); }
        @l = d.getString("metal_dug").split(";"); for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(":"); if (f.length() < 3) continue; DugUp u; u.cx = parseInt(f[0]); u.cz = parseInt(f[1]); u.day = parseInt(f[2]); dug.insertLast(@u); }
    }
}
