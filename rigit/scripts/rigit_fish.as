// Rig It: fishing. Where you stand decides what bites: river, lake or the ocean shore. Rods, line and bait come from sports stores, the catch goes to
// a cooler and from there to any butcher, grocery or diner. Included by rigit_list_play.as.
#include "rigit_waters.as"
const float SEA_Y = 50.f;

// one line for each: name | water (r l s) | hours (d day, n night, e early and late, a always) | bait (w worms, l lure, c cut bait) | pounds least and most | fight 0..1 | $ a pound | how rare 1..5 | colours back, belly
const array<string> FISH = {
    "Rainbow trout|r|e|wl|0.8|7|0.45|6|2|6d7f5a,e9b9b0", "Brown trout|r|en|wl|0.8|9|0.50|6|2|7a5a34,e2c58a", "Smallmouth bass|r|d|wl|0.7|6|0.60|4|1|6a6a3a,d9d2a0", "Channel catfish|r|n|wc|1.5|22|0.60|3|1|5a626a,d8d8d0", "Salmon|r|e|lc|4|28|0.80|9|3|5e7384,e8e2da",
    "Creek chub|r|d|w|0.1|0.8|0.10|1|1|7b7f74,dcdcd4", "White sucker|r|a|w|0.6|5|0.30|1|1|8a7a55,ece6d6", "Walleye|r|n|wl|1|11|0.50|8|3|7f7434,e8e0b8", "Steelhead|r|e|l|3|18|0.90|9|4|56707f,e6b8b4", "River carp|r|d|w|2|30|0.70|1|2|8d7434,e0c078",
    "Largemouth bass|l|e|wl|0.9|12|0.65|4|2|4f6a34,dfe0b0", "Bluegill|l|d|w|0.1|1.4|0.20|3|1|3f5f6a,e39a3c", "Yellow perch|l|d|w|0.2|2|0.20|7|1|b59a30,f0e2a8", "Northern pike|l|a|lc|2|24|0.85|4|3|55703c,e8e4c0", "Black crappie|l|e|wl|0.3|3|0.30|5|1|4a5450,dfe4de", "Lake trout|l|e|lc|2|26|0.75|7|4|5b6b62,e6dcc4", "Bullhead|l|n|w|0.4|4|0.35|2|1|54452e,d9cf9a", "Musky|l|en|l|8|42|1.00|5|5|6b6f45,e6e0c0",
    "Striped bass|s|en|lc|3|45|0.90|6|3|4e6470,ece8dc", "Flounder|s|d|wc|0.8|9|0.35|8|2|6e5b3e,f2eee4", "Bluefish|s|e|lc|2|16|0.85|3|2|3f6f7e,e4ecec", "Black drum|s|a|c|4|50|0.75|3|3|4a4a4c,cfcfcc", "Sea trout|s|en|wl|1|10|0.55|6|2|6f7c80,eceae0", "Tautog|s|d|c|1.5|14|0.70|7|3|3c3f38,b9bab0", "Porgy|s|d|w|0.4|3|0.35|4|1|a7a9b4,f0eef0", "Atlantic mackerel|s|d|l|0.6|3.5|0.50|3|1|2f6f6e,eef2f0", "Red drum|s|e|lc|3|40|0.85|5|4|b0683a,f0ddc8", "Dogfish|s|n|c|2|15|0.60|1|1|7b7a74,e6e4de"};
const array<string> WATER_NAME = {"river", "lake", "ocean"}, ROD_NAME = {"", "Creek rod", "All-round rod", "Surf rod"}, BAIT_NAME = {"Worms", "Lures", "Cut bait"}; const array<int> ROD_COST = {0, 22, 68, 145}; const array<float> ROD_HOLDS = {0.f, 8.f, 22.f, 60.f};
class Catch { int kind = 0; float lb = 0.f; bool trophy = false; }

bool kindOfWater(vector3 p, int &out kind, float &out y)
{
    float g = game.getGroundHeight(p); for (uint i = 0; i < HIGH_LAKE.length(); i++) if (p.x > HIGH_LOW[i].x && p.z > HIGH_LOW[i].z && p.x < HIGH_UP[i].x && p.z < HIGH_UP[i].z && g < HIGH_LEVEL[i] - 0.15f) { kind = 1; y = HIGH_LEVEL[i]; return true; }
    if (g > SEA_Y - 0.2f) return false; y = SEA_Y; int cx = int(p.x / WATER_CELL), cz = int(p.z / WATER_CELL); for (int r = 0; r < 3; r++) for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) { int a = cx + i, b = cz + j; if (b < 0 || b >= int(WATER.length()) || a < 0 || a >= int(WATER[b].length())) continue; string s = WATER[b].substr(a, 1); if (s != ".") { kind = s == "r" ? 0 : s == "l" ? 1 : 2; return true; } } kind = 2; return true;
}
string fishWord(int k, uint n) { return FISH[k].split("|")[n]; }
/// What sports stores have for it, see goodsOf()
void fishGoods(Goods@ g) { Fishing@ f = theFishing; for (int i = 1; i <= 3; i++) if (@f == null || f.rod < i) g.deed("fish:rod" + i, ROD_NAME[i] + ", holds fish up to " + int(ROD_HOLDS[i]) + " lb", ROD_COST[i]); g.deed("fish:bait0", "Worms, box of 12", 4); g.deed("fish:bait1", "Lures, 3 of them", 11); g.deed("fish:bait2", "Cut bait, 8 pieces", 7); if (@f != null && !f.cooler) g.deed("fish:cooler", "Cooler, room for 12 fish", 35); }
bool fishBuy(string k) { if (k.findFirst("fish:") != 0 || @theFishing == null) return false; theFishing.bought(k.substr(5)); openGoods(shopRoom); return true; }
bool buysFish(string room, string kind) { return room == "BUTCHER" || room == "GROCERY" || room == "DINER" || kind == "diner" || kind == "market"; }
Fishing@ theFishing = null;

class Fishing : Feature
{
    int rod = 0, state_ = 0, bait = 0, water = 0, now_ = -1, sold = 0; array<int> baits = {0, 0, 0}; bool cooler = false, eWas = false; array<Catch@> kept; array<float> best; array<int> count; float power = 0.f, wait = 0.f, bite = 0.f, tense = 0.f, far_ = 0.f, slack = 0.f, pull = 0.f, pullT = 0.f, lb = 0.f, t_ = 0.f, dip = 0.f, wy = 0.f; vector3 bob, bobTo; Ogre::SceneNode@ node = null; bool trophy = false, seen_ = false; string where_ = "";      // state_: 0 nothing, 1 swinging, 2 waiting, 3 a bite, 4 the fight
    Fishing() { id = "fish"; @theFishing = this; best.resize(FISH.length()); count.resize(FISH.length()); }
    void begin() override { phoneAdd("fish", "Fish log", 0x2a7f8f); }
    void leave() override { stop(); rod = 0; cooler = false; kept.resize(0); for (uint i = 0; i < FISH.length(); i++) { best[i] = 0.f; count[i] = 0; } baits[0] = baits[1] = baits[2] = 0; }
    bool busy() override { return state_ != 0; }
    void stop() { state_ = 0; if (@node != null) { hideNode(node); @node = null; } if (handMesh == "rigit_tool_rod.mesh") handMesh = ""; }
    void bought(string k) { if (k.findFirst("rod") == 0) { rod = max(rod, parseInt(k.substr(3))); good("The " + lower(ROD_NAME[rod]) + " is yours. Walk up to any water and face it"); } else if (k == "cooler") { cooler = true; good("Room for 12 fish now"); } else { int b = parseInt(k.substr(4)); baits[b] += b == 0 ? 12 : b == 1 ? 3 : 8; good(BAIT_NAME[b] + ": " + baits[b]); } saveSoon(); }
    int room() { return cooler ? 12 : 3; }

    void offers(BeamClass@ t) override
    {
        if (@me != null || carryId >= 0 || state_ != 0) return; if (roomNow >= 0 && kept.length() > 0 && buysFish(game.roomName(roomNow), game.roomKind(roomNow)) && clerkRoom == roomNow && flat(pos, game.roomPoint(roomNow, "till")) < 2.6f) { offer("fish:sell", "Sell " + (kept.length() == 1 ? "the fish" : kept.length() + " fish") + ", " + cash(value()), 0.9f, 0.8f); }
        if (rod == 0 || tool != T_NONE || indoors()) return; vector3 p = pos + fwd * 9.f; int k; float y; if (!kindOfWater(p, k, y) || pos.y - y > 6.f || pos.y - y < -0.6f) { p = pos + fwd * 15.f; if (!kindOfWater(p, k, y) || pos.y - y > 6.f || pos.y - y < -0.6f) return; }
        pick(); if (baits[bait] == 0) { sideHint = "No bait. Sports stores sell it"; return; } water = k; wy = y; offer("fish:cast", "Hold to cast into the " + WATER_NAME[k] + "  (" + lower(BAIT_NAME[bait]) + ", " + baits[bait] + ")", 8.f); sideHint = "R: other bait"; bool r = inputs.isKeyDown(KC_R); if (r && !rWas) { for (int i = 1; i < 3; i++) if (baits[(bait + i) % 3] > 0) { bait = (bait + i) % 3; play("click"); break; } } rWas = r;
    }
    bool rWas = false;
    void pick() { if (baits[bait] > 0) return; for (int i = 0; i < 3; i++) if (baits[i] > 0) { bait = i; return; } }
    float value() { float v = 0.f; for (uint i = 0; i < kept.length(); i++) v += price(kept[i]); return floor(v + 0.5f); }
    float price(Catch@ c) { return c.lb * parseFloat(fishWord(c.kind, 7)) * (c.trophy ? 2.5f : 1.f) + 1.f; }
    void action(string what, BeamClass@ t) override
    {
        if (what == "cast") { state_ = 1; power = 0.f; t_ = 0.f; handMesh = "rigit_tool_rod.mesh"; eWas = true; }
        else if (what == "sell") { float v = value(); money += v; sold += kept.length(); kept.resize(0); play("cash"); good("+" + cash(v) + " for the catch"); saveSoon(); }
    }
    /// Which of them is it? By the water, the hour, the bait, and luck
    int whoBites()
    {
        float h = game.getHour(); bool night = h < 5.f || h > 20.5f, edge = (h >= 5.f && h < 8.5f) || (h > 17.f && h <= 20.5f); string w = water == 0 ? "r" : water == 1 ? "l" : "s", b = bait == 0 ? "w" : bait == 1 ? "l" : "c"; array<float> g(FISH.length()); float sum = 0.f;
        for (uint i = 0; i < FISH.length(); i++) { array<string>@ f = FISH[i].split("|"); g[i] = 0.f; if (f[1] != w) continue; float q = 1.f / pow(1.9f, parseFloat(f[8]) - 1.f); if (f[3].findFirst(b) < 0) q *= 0.12f; bool fits = f[2] == "a" || (f[2].findFirst("n") >= 0 && night) || (f[2].findFirst("e") >= 0 && edge) || (f[2].findFirst("d") >= 0 && !night); if (!fits) q *= 0.2f; g[i] = q; sum += q; }
        float x = game.rangeRandom(0.f, sum); for (uint i = 0; i < FISH.length(); i++) { x -= g[i]; if (g[i] > 0.f && x <= 0.f) return i; } return 0;
    }
    /// How steep the rod is held: back for the cast, forward with it, and up against the fish
    float rise() { return state_ == 1 ? 1.1f + 0.9f * power : state_ == 2 ? 0.95f - 0.45f * clamp(1.f - (t_ - 0.25f) * 1.6f, 0.f, 1.f) * clamp(t_ * 8.f, 0.f, 1.f) : state_ == 3 ? 0.8f : 1.05f - 0.30f * tense; }
    vector3 tip() { float a = rise(); vector3 r(-fwd.z, 0, fwd.x); return pos + fwd * (0.33f + 1.92f * cos(a)) + r * 0.09f + vector3(0, 1.04f + 1.92f * sin(a), 0); }
    void frame(float dt) override
    {
        if (state_ == 0) return; if (@me != null || carryId >= 0 || screen != SCR_NONE || menuId != "" || tool != T_NONE) { stop(); return; } t_ += dt; bool e = inputs.isKeyDown(KC_E), press = e && !eWas; eWas = e; game.personReach(14, tip(), tip(), 3);
        if (state_ == 1)
        {
            power = min(1.f, power + dt * 0.75f); if (e) return; float d = 7.f + 19.f * power * (0.7f + 0.1f * rod); bob = tip(); bobTo = pos + fwd * d; int k; float y; if (!kindOfWater(bobTo, k, y)) { for (float q = d; q > 4.f; q -= 1.f) { bobTo = pos + fwd * q; if (kindOfWater(bobTo, k, y)) break; } if (!kindOfWater(bobTo, k, y)) { bad("That landed on dry land"); stop(); return; } }
            water = k; wy = y; bobTo.y = y; @node = spawnProp("rigit_bobber.mesh", bob, 0.f); state_ = 2; t_ = 0.f; play("swing", pos + vector3(0, 1.6f, 0), 0.6f); wait = game.rangeRandom(5.f, 26.f) * (bait == 1 ? 0.8f : 1.f); return;
        }
        if (flat(pos, bobTo) > 45.f) { bad("The line ran out"); stop(); return; }
        if (state_ == 2)
        {
            float k = min(1.f, t_ / 0.8f); vector3 p = bob + (bobTo - bob) * k; p.y += sin(k * 3.1416f) * 3.f; if (k >= 1.f) { if (t_ - dt < 0.8f) play("glug", bobTo, 0.5f); p.y = wy + 0.03f * sin(now * 2.1f); } node.setPosition(p); if (k < 1.f) return; objTitle = "FISHING"; objText = "Wait for the float to go under. Q reels in."; if (inputs.isKeyDown(KC_Q)) { stop(); return; }
            wait -= dt; if (wait < 1.6f && int(wait * 3.f) % 2 == 0) node.setPosition(p - vector3(0, 0.03f, 0)); if (press && wait > 0.f) { wait += 4.f; say("Nothing on it yet. That only scares them", 2.f); } if (wait > 0.f) return; state_ = 3; bite = 1.35f; now_ = whoBites(); play("glug", bobTo, 0.8f); play("beep_low", pos + vector3(0, 1.f, 0), 0.35f); return;
        }
        if (state_ == 3)
        {
            bite -= dt; node.setPosition(bobTo - vector3(0, 0.18f, 0)); objTitle = "A BITE!"; objText = "E: set the hook"; if (press) { array<string>@ f = FISH[now_].split("|"); float a = parseFloat(f[4]), b = parseFloat(f[5]), q = game.rangeRandom(0.f, 1.f); lb = a + (b - a) * q * q * q * 1.0f + (b - a) * 0.12f * game.rangeRandom(0.f, 1.f); trophy = game.rangeRandom(0.f, 1.f) < 0.025f; if (trophy) lb = b * game.rangeRandom(1.02f, 1.25f); state_ = 4; tense = 0.35f; slack = 0.f; far_ = flat(pos, bobTo); pull = 0.f; pullT = 0.4f; t_ = 0.f; return; }
            if (bite <= 0.f) { if (game.rangeRandom(0.f, 1.f) < 0.5f) { baits[bait]--; bad("Gone, and the bait with it"); pick(); if (baits[bait] == 0) { stop(); return; } } else say("It let go", 2.f); state_ = 2; t_ = 1.f; wait = game.rangeRandom(6.f, 22.f); } return;
        }
        // the fight: E takes in line, letting go gives it back. Too tight and it snaps, too loose and the hook falls out
        float fight = parseFloat(fishWord(now_, 6)), heavy = clamp(lb / ROD_HOLDS[rod], 0.05f, 2.2f); pullT -= dt; if (pullT <= 0.f) { pullT = game.rangeRandom(0.6f, 2.2f); pull = game.rangeRandom(0.f, 1.f) < 0.35f + 0.35f * fight ? game.rangeRandom(0.5f, 1.f) * fight : 0.08f; if (pull > 0.4f) play("glug", bobTo, 0.4f); } float tired = clamp(1.f - t_ / (14.f + 26.f * fight * min(1.5f, heavy * 2.f)), 0.25f, 1.f), force = pull * tired * (0.45f + 0.75f * heavy);
        float want = e ? 0.42f + 0.30f * heavy + force * 0.75f : force * 0.42f; tense += (want - tense) * clamp(dt * 3.2f, 0.f, 1.f); far_ += (force * 2.6f - (e ? 2.5f / (0.7f + heavy) : 0.f)) * dt; if (e) playLoop("ratchet", pos + vector3(0, 1.2f, 0), 0.12f);
        slack = tense < 0.10f ? slack + dt : 0.f; vector3 d = bobTo - pos; d.y = 0; d.normalise(); float side = sin(t_ * (0.9f + fight)) * 1.8f * tired; vector3 q = pos + d * far_ + vector3(-d.z, 0, d.x) * side * min(1.f, far_ / 8.f); q.y = wy - 0.04f; node.setPosition(q); objTitle = "SOMETHING'S ON"; objText = "Hold E to reel in. Let go when the line gets tight.";
        if (tense > 1.f) { baits[bait]--; bad("The line snapped" + (heavy > 1.f ? ". That one was too big for this rod" : "")); stop(); saveSoon(); return; } if (slack > 2.6f) { bad("Too loose. It shook the hook"); baits[bait]--; stop(); saveSoon(); return; } if (far_ > 42.f) { bad("It took all your line"); baits[bait]--; stop(); saveSoon(); return; }
        if (far_ < 2.2f) landed();
    }
    void landed()
    {
        if (bait != 1 || game.rangeRandom(0.f, 1.f) < 0.2f) baits[bait]--; count[now_]++; bool record = lb > best[now_]; bool first = count[now_] == 1; if (record) best[now_] = lb; stop(); play("splash_small", pos, 0.5f); play("cash", pos, 0.2f); openMenu("fish", (trophy ? "TROPHY " : "") + upper(fishWord(now_, 0)));
        Catch c; c.kind = now_; c.lb = lb; c.trophy = trophy; menuNote = pounds(lb) + (first ? ". The first one of its kind in your log" : record ? ". Your biggest so far" : "") + ".\nWorth about " + cash(price(c)) + "."; if (int(kept.length()) < room()) menuLine("Keep it", kept.length() + " of " + room() + (cooler ? " in the cooler" : ", a cooler holds 12")); menuLine("Eat it by the fire", "a good meal"); menuLine("Let it go"); saveSoon();
    }
    string pounds(float v) { int oz = int((v - int(v)) * 16.f); return (int(v) > 0 ? int(v) + " lb " : "") + oz + " oz"; }
    void menu(int n) override { string l = n < 0 ? "Let it go" : menuItems[n]; closeMenu(); if (l == "Keep it") { Catch c; c.kind = now_; c.lb = lb; c.trophy = trophy; kept.insertLast(@c); good("In the " + (cooler ? "cooler" : "bag")); } else if (l.findFirst("Eat") == 0) { if (fireLeft > 0.f && tentAt >= 0) { eatFood(foodOf("Grilled " + lower(fishWord(now_, 0)), 0, 900 + lb * 60, 1)); health = min(1.f, health + 0.25f); } else { Catch c; c.kind = now_; c.lb = lb; c.trophy = trophy; if (int(kept.length()) < room()) kept.insertLast(@c); say("You need a campfire for that. Campgrounds have fire rings", 4.f); } } saveSoon(); }
    void draw(float dt) override
    {
        if (state_ < 2 && state_ != 1) return; thePhone.layer("rigit_fishing"); vector2 a, b; if (state_ >= 2 && @node != null && game.getScreenPosFromWorldPos(tip(), a) && game.getScreenPosFromWorldPos(node.getPosition(), b)) { vector2 m = (a + b) * 0.5f + vector2(0, state_ == 4 ? 4 * U : 34 * U), was = a; for (int i = 1; i <= 12; i++) { float k = i / 12.f; vector2 p = a * ((1 - k) * (1 - k)) + m * (2 * k * (1 - k)) + b * (k * k); dl.AddLine(was, p, color(1, 1, 1, 0.75f), 1.4f * U); was = p; } }
        vector2 c(DS.x * 0.5f, DS.y * 0.72f); if (state_ == 1) bar(c, power, "Cast", rgb(0x4da3ff)); if (state_ == 3) halo(F_HEAD, 58, c - vector2(0, 40 * U), rgb(0xf0b93c), color(0, 0, 0, 0.7f), "E!"); if (state_ == 4) { bar(c, tense, "Line", tense > 0.82f ? rgb(0xe2523b) : tense < 0.12f ? rgb(0x7d8a92) : rgb(0x5fc27e)); halo(F_BOLD, 22, c + vector2(0, 46 * U), color(1, 1, 1, 1), color(0, 0, 0, 0.7f), int(far_ * 3.281f) + " ft"); } thePhone.endLayer();
    }
    void bar(vector2 c, float v, string s, color k) { vector2 z(420 * U, 24 * U), a = c - z * 0.5f; fillBox(a - vector2(4, 4) * U, z + vector2(8, 8) * U, color(0, 0, 0, 0.6f), 8); fillBox(a, vector2(z.x * clamp(v, 0.f, 1.f), z.y), k, 5); halo(F_BOLD, 21, c - vector2(0, 34 * U), color(1, 1, 1, 1), color(0, 0, 0, 0.7f), s); }

    // ---- on the phone
    int fileAt = -1;
    void page(Phone@ p)
    {
        int n = 0; for (uint i = 0; i < count.length(); i++) if (count[i] > 0) n++; p.title("Fish log"); p.words(n + " of " + FISH.length() + " species. " + (rod == 0 ? "Rods and bait are sold in sports stores." : ROD_NAME[rod] + ". Worms " + baits[0] + ", lures " + baits[1] + ", cut bait " + baits[2] + ".") + (kept.length() > 0 ? "\nIn the " + (cooler ? "cooler" : "bag") + ": " + kept.length() + ", worth " + cash(value()) : ""));
        for (int w = 0; w < 3; w++) { p.head(w == 0 ? "Rivers" : w == 1 ? "Lakes" : "Ocean shore"); for (uint i = 0; i < FISH.length(); i++) { array<string>@ f = FISH[i].split("|"); if (f[1] != (w == 0 ? "r" : w == 1 ? "l" : "s")) continue; bool have = count[i] > 0; float y0 = p.Y; p.row(have ? f[0] : "Not caught yet", have ? "Biggest " + pounds(best[i]) + ", caught " + count[i] : hint(f), "", have); picture(p.A + vector2(346, y0 + 32) * U, 62.f, have ? f[9] : "3a4249,4a535b"); } }
    }
    string hint(array<string>@ f) { string t = f[2] == "a" ? "any time" : f[2].findFirst("e") >= 0 ? "mornings and evenings" : f[2] == "n" ? "at night" : "by day"; return "Bites " + t; }
    void picture(vector2 c, float w, string cols) { array<string>@ k = cols.split(","); color a = rgb(int(parseInt(k[0], 16))), b = rgb(int(parseInt(k[1], 16))); w *= U; dl.AddTriangleFilled(c + vector2(w * 0.26f, 0), c + vector2(w * 0.52f, -w * 0.2f), c + vector2(w * 0.52f, w * 0.2f), a); for (int i = -10; i <= 10; i++) { float x = i / 10.f, h = sqrt(1.f - x * x) * 0.17f; dl.AddRectFilled(c + vector2(x * 0.40f - 0.022f, -h) * w, c + vector2(x * 0.40f + 0.022f, 0.02f) * w, a); dl.AddRectFilled(c + vector2(x * 0.40f - 0.022f, 0.02f) * w, c + vector2(x * 0.40f + 0.022f, h) * w, b); } dl.AddCircleFilled(c + vector2(-0.27f, -0.03f) * w, 2.4f * U, color(0, 0, 0, 1), 10); }

    void save(LocalStorageClass@ d) override
    {
        d.setInt("fish_rod", rod); d.setString("fish_bait", baits[0] + " " + baits[1] + " " + baits[2] + " " + (cooler ? 1 : 0)); string s = ""; for (uint i = 0; i < FISH.length(); i++) if (count[i] > 0) s += fishWord(i, 0) + ":" + count[i] + ":" + num(best[i]) + ";"; d.setString("fish_log", s == "" ? "-" : s); s = ""; for (uint i = 0; i < kept.length(); i++) s += fishWord(kept[i].kind, 0) + ":" + num(kept[i].lb) + ":" + (kept[i].trophy ? 1 : 0) + ";"; d.setString("fish_kept", s == "" ? "-" : s);
    }
    int named(string n) { for (uint i = 0; i < FISH.length(); i++) if (fishWord(i, 0) == n) return i; return -1; }
    void load(LocalStorageClass@ d) override
    {
        leave(); if (!d.exists("fish_rod")) return; rod = clampI(d.getInt("fish_rod"), 0, 3); array<string>@ b = d.getString("fish_bait").split(" "); for (uint i = 0; i < 3 && i < b.length(); i++) baits[i] = parseInt(b[i]); cooler = b.length() > 3 && b[3] == "1";
        array<string>@ l = d.getString("fish_log").split(";"); for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(":"); if (f.length() < 3) continue; int k = named(f[0]); if (k >= 0) { count[k] = parseInt(f[1]); best[k] = parseFloat(f[2]); } } @l = d.getString("fish_kept").split(";"); for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(":"); if (f.length() < 3) continue; Catch c; c.kind = named(f[0]); c.lb = parseFloat(f[1]); c.trophy = f[2] == "1"; if (c.kind >= 0) kept.insertLast(@c); }
        if (coopGuest) kept.resize(0);      // those are in the host's cooler
    }
}
