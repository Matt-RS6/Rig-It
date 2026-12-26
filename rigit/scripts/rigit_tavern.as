// Rig It: what there is to do in a tavern. Pool on the pool table, darts at the board, twenty-one in a booth; against the regulars, for a friendly bet or
// for nothing. Each is a screen of its own. Included by rigit_list_play.as.

const array<string> REGULAR = {"Lou", "Big Ed", "Patsy", "Vern", "Carla", "Smitty", "Dot", "Hank"}; const array<int> BETS = {0, 5, 20, 50, 100};
const array<int> BC = {0xf6f2e6, 0xe3b21f, 0x2347a0, 0xc2261e, 0x4a2a78, 0xdb6a1c, 0x1d6b3f, 0x7a1f22, 0x17171a};
class Ball2 { vector2 p, v; bool in_ = false; }

class Tavern : Feature
{
    int game_ = 0, bet = 1, phase = 0, wins = 0, losses = 0, foe = 0, day = -1; float won = 0.f, t_ = 0.f, skill = 0.5f; string note = ""; bool mine = true;      // game_: 1 pool, 2 darts, 3 cards. phase: 0 the bet, 1 on, 2 over
    Tavern() { id = "tavern"; for (int i = 0; i < 16; i++) balls.insertLast(Ball2()); }
    void leave() override { game_ = 0; phase = 0; day = -1; won = 0.f; wins = losses = 0; }
    void offers(BeamClass@ t) override
    {
        if (@me != null || roomNow < 0 || carryId >= 0 || tool != T_NONE || game.roomName(roomNow) != "TAVERN") return; string w = game.seenRoomThing(roomNow, pos, game.getCameraPosition(), game.getCameraDirection(), 2.6f);
        if (w.findFirst("pool") == 0) offer("tavern:1", "Play a game of pool", 0.3f); else if (w.findFirst("dartboard") == 0) offer("tavern:2", "Throw some darts", 0.3f); else if (w.findFirst("booth") == 0) offer("tavern:3", "Play twenty-one", 0.3f);
    }
    void action(string what, BeamClass@ t) override { game_ = parseInt(what); phase = 0; if (day != dayCount) { day = dayCount; won = 0.f; } foe = int(mixed(roomNow + game_, dayCount)) & 7; skill = 0.25f + 0.6f * float(mixed(foe + 5, dayCount) % 100) / 100.f; openScreen(number); }
    string who() { return REGULAR[foe]; }
    int stake() { return BETS[bet]; }
    void over(bool i_won, string why)
    {
        phase = 2; int b = stake(); if (i_won) { wins++; money += b; won += b; note = why + (b > 0 ? "  You win " + cash(b) : "  You win"); play(b > 0 ? "cash" : "good", pos); } else { losses++; money = max(0.f, money - b); won -= b; note = why + (b > 0 ? "  That costs you " + cash(b) : "  " + who() + " wins"); play("bad", pos); } saveSoon();
    }
    void screen_(float dt) override
    {
        if (!beginScreen(dt)) { quit(); endScreen(); return; } standStill(); dt = min(dt, 0.05f); t_ += dt; color ink = rgb(0xf1ece0), dim = rgb(0xa7a093); fillBox(vector2(0, 0), DS, rgb(0x1a130d)); for (int i = 0; i < 14; i++) fillBox(vector2(0, DS.y * i / 14.f), vector2(DS.x, 2 * U), rgb(0x24190f));
        const array<string> title = {"", "POOL", "DARTS, 301", "TWENTY-ONE"}; txt(F_HEAD, 48, vector2(46, 26) * U, ink, title[game_]); txt(F_TEXT, 21, vector2(48, 84) * U, dim, game_ == 3 ? "Dealer stands on 17. Twenty-one pays three to two." : "Against " + who() + (skill > 0.65f ? ", who is good" : skill < 0.4f ? ", who has had a few" : "")); txtRight(F_HEAD, 38, vector2(DS.x - 46 * U, 32 * U), rgb(0x8be39b), cash(money)); bool stop_ = false;
        if (phase == 0)
        {
            vector2 c(DS.x * 0.5f, DS.y * 0.44f); txtMid(F_HEAD, 40, c - vector2(0, 90 * U), ink, "What's it worth to you?"); for (uint i = 0; i < BETS.length(); i++) { bool can = BETS[i] <= money && (BETS[i] == 0 || won < 400.f); if (button(c + vector2((float(i) - 2.5f) * 150 + 8, -30) * U, vector2(134, 60) * U, BETS[i] == 0 ? "Nothing" : cash(BETS[i]), int(i) == bet ? rgb(0xf0b93c) : rgb(0x3a2c1e), int(i) == bet ? rgb(0x1b1608) : ink, can)) bet = i; }
            if (stake() > money || (stake() > 0 && won >= 400.f)) bet = 0; if (won >= 400.f) txtMid(F_TEXT, 21, c + vector2(0, 58 * U), dim, "They've lost enough to you today. Only friendly games now."); if (button(c + vector2(-130, 90) * U, vector2(260, 66) * U, "Play", rgb(0x2f6f4a), ink)) { phase = 1; note = ""; start(); }
        }
        else { if (game_ == 1) pool(dt); else if (game_ == 2) darts(dt); else cards(dt); if (phase == 2) { vector2 c(DS.x * 0.5f, DS.y - 118 * U); fillBox(c - vector2(420, 34) * U, vector2(840, 68) * U, rgb(0x0f0b08, 0.92f), 10); txtMid(F_BOLD, 26, c, rgb(0xf0b93c), note); if (button(c + vector2(-210, 44) * U, vector2(200, 54) * U, "Again", rgb(0x2f6f4a), ink)) phase = 0; if (button(c + vector2(10, 44) * U, vector2(200, 54) * U, "That's enough", rgb(0x3a2c1e), ink)) stop_ = true; } }
        if (phase != 2 && button(vector2(DS.x - 206 * U, DS.y - 84 * U), vector2(160, 54) * U, phase == 1 && stake() > 0 ? "Give up" : "Leave", rgb(0x3a2c1e), ink)) stop_ = true; endScreen(); if (stop_) { quit(); closeScreen(); }
    }
    /// Walking off in the middle of it is losing it
    void quit() { if (phase == 1 && stake() > 0) { over(false, "You walked away."); bad(note); } phase = 0; }
    void start() { t_ = 0.f; mine = true; if (game_ == 1) rack(); else if (game_ == 2) { left[0] = left[1] = 301; dart = 0; turnFrom = 301; hits.resize(0); wait = 0.f; } else deal(); }

    // ---------------------------------------------------------------- darts
    array<int> left = {301, 301}; int dart = 0, turnFrom = 301; float wait = 0.f, shake = 0.f; array<vector2> hits; string called = "";
    int score(vector2 p, string &out say_)
    {
        const array<int> SEQ = {6, 13, 4, 18, 1, 20, 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10}; float r = p.length(); if (r > 1.f) { say_ = "Miss"; return 0; } if (r < 0.037f) { say_ = "Bullseye, 50"; return 50; } if (r < 0.094f) { say_ = "25"; return 25; }
        float a = atan2(-p.y, p.x) / 0.314159f + 0.5f; int i = (int(floor(a)) + 40) % 20, n = SEQ[i]; if (r > 0.953f) { say_ = "Double " + n; return n * 2; } if (r > 0.582f && r < 0.629f) { say_ = "Triple " + n; return n * 3; } say_ = "" + n; return n;
    }
    void land(vector2 p)
    {
        string s; int n = score(p, s), w = mine ? 0 : 1; hits.insertLast(p); play(n > 0 ? "part_on" : "drop_can", pos, 0.6f); dart++; if (left[w] - n < 0) { left[w] = turnFrom; called = s + ". Too much, back to " + turnFrom; dart = 3; } else { left[w] -= n; called = s; } wait = dart >= 3 ? 1.6f : 0.55f; if (left[w] == 0) over(mine, mine ? "Out!" : who() + " is out.");
    }
    void darts(float dt)
    {
        const array<int> SEQ = {6, 13, 4, 18, 1, 20, 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10}; vector2 c(DS.x * 0.5f, DS.y * 0.48f); float R = 330 * U; dl.AddCircleFilled(c, R * 1.22f, rgb(0x0c0b0a), 64);
        for (int i = 0; i < 20; i++)
        {
            float a0 = (i - 0.5f) * 0.314159f; bool dark = i % 2 == 1; for (int ring = 0; ring < 4; ring++) { float r0 = ring == 0 ? 0.094f : ring == 1 ? 0.582f : ring == 2 ? 0.629f : 0.953f, r1 = ring == 0 ? 0.582f : ring == 1 ? 0.629f : ring == 2 ? 0.953f : 1.f; color k = ring % 2 == 1 ? (dark ? rgb(0xb5332a) : rgb(0x2c7a48)) : (dark ? rgb(0x1a1816) : rgb(0xe6d8b4)); for (int q = 0; q < 4; q++) { float u = a0 + q * 0.0785398f, w = u + 0.0798f; vector2 d0(cos(u), -sin(u)), d1(cos(w), -sin(w)); dl.AddTriangleFilled(c + d0 * (R * r0), c + d0 * (R * r1), c + d1 * (R * r1), k); dl.AddTriangleFilled(c + d0 * (R * r0), c + d1 * (R * r1), c + d1 * (R * r0), k); } }
            float m = i * 0.314159f; txtMid(F_BOLD, 30, c + vector2(cos(m), -sin(m)) * (R * 1.11f), rgb(0xe9e2d2), "" + SEQ[i]);
        }
        dl.AddCircleFilled(c, R * 0.094f, rgb(0x2c7a48), 32); dl.AddCircleFilled(c, R * 0.037f, rgb(0xb5332a), 24); for (uint i = 0; i < hits.length(); i++) { vector2 p = c + hits[i] * R; dl.AddLine(p, p + vector2(16, 22) * U, rgb(0xd8d4cc), 4 * U); dl.AddTriangleFilled(p + vector2(13, 16) * U, p + vector2(32, 26) * U, p + vector2(16, 38) * U, mine ? rgb(0x4da3ff) : rgb(0xf0b93c)); dl.AddCircleFilled(p, 3.4f * U, rgb(0xffffff), 10); }
        for (int w = 0; w < 2; w++) { vector2 a(w == 0 ? 60 * U : DS.x - 360 * U, 190 * U); bool on_ = (w == 0) == mine && phase == 1; fillBox(a, vector2(300, 150) * U, on_ ? rgb(0x4a3520) : rgb(0x2a1f15), 10); txt(F_BOLD, 24, a + vector2(20, 14) * U, rgb(0xd9cdb8), w == 0 ? "You" : who()); txt(F_HEAD, 72, a + vector2(20, 48) * U, color(1, 1, 1, 1), "" + left[w]); if (on_) for (int i = 0; i < 3 - dart; i++) dl.AddCircleFilled(a + vector2(200 + i * 30, 90) * U, 9 * U, rgb(0xf0b93c), 14); }
        txtMid(F_HEAD, 34, vector2(c.x, DS.y - 150 * U), color(1, 1, 1, phase == 1 ? 1.f : 0.f), called); if (phase != 1) return; if (wait > 0.f) { wait -= dt; if (wait <= 0.f && dart >= 3) { mine = !mine; dart = 0; hits.resize(0); turnFrom = left[mine ? 0 : 1]; called = mine ? "Your turn" : who() + "'s turn"; wait = 0.7f; } return; }
        if (!mine)
        {
            int n = left[1]; vector2 at = n >= 62 ? spotOf(20, 0.605f) : n == 50 ? vector2(0, 0) : n > 40 ? spotOf(min(20, n - 1), 0.4f) : n % 2 == 0 && n <= 40 ? spotOf(n / 2, 0.976f) : n <= 20 ? spotOf(n, 0.76f) : spotOf(n - 20, 0.76f); float e = 0.20f - 0.145f * skill; land(at + vector2(gauss(), gauss()) * e); return;
        }
        // your hand is never quite still. It is steadier while you hold the button, for a moment
        bool hold = ImGui::IsMouseDown(0) && ::over(c - vector2(R, R) * 1.3f, vector2(R, R) * 2.6f); shake = hold ? shake + dt : 0.f; float s = hold ? (shake < 1.4f ? 0.075f - 0.045f * min(1.f, shake / 0.7f) : 0.03f + 0.09f * (shake - 1.4f)) : 0.085f; vector2 aim_ = (MP - c) * (1.f / R) + vector2(sin(t_ * 2.3f) + 0.6f * sin(t_ * 5.1f + 1.f), cos(t_ * 1.9f + 0.4f) + 0.6f * cos(t_ * 4.3f)) * s, p = c + aim_ * R;
        dl.AddCircle(p, 15 * U, rgb(0xffffff, 0.95f), 24, 2.5f * U); dl.AddCircle(p, 16.8f * U, rgb(0x000000, 0.7f), 24, 1.4f * U); dl.AddCircleFilled(p, 3 * U, rgb(0xf0b93c), 10); if (hits.length() == 0) txtMid(F_TEXT, 21, vector2(c.x, DS.y - 112 * U), rgb(0xa7a093), "Hold the mouse button to steady your hand, let go to throw"); if (released && pressing && shakeWas > 0.05f) land(aim_ + vector2(gauss(), gauss()) * 0.012f); shakeWas = shake > 0.f ? shake : 0.f; if (!released && hold) shakeWas = shake;
    }
    float shakeWas = 0.f; float gauss() { float s = 0.f; for (int i = 0; i < 6; i++) s += game.rangeRandom(-1.f, 1.f); return s * 0.7f; }
    vector2 spotOf(int n, float r) { const array<int> SEQ = {6, 13, 4, 18, 1, 20, 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10}; float a = max(0, SEQ.find(n)) * 0.314159f; return vector2(cos(a), -sin(a)) * r; }

    // ---------------------------------------------------------------- twenty-one
    array<int> deck, me_, him; bool shown = false; float dealT = 0.f;
    int draw_() { if (deck.length() == 0) { for (int i = 0; i < 52; i++) deck.insertLast(i); for (int i = 51; i > 0; i--) { int j = int(game.rangeRandom(0.f, i + 0.999f)); int q = deck[i]; deck[i] = deck[j]; deck[j] = q; } } int c = deck[deck.length() - 1]; deck.removeLast(); play("click", pos, 0.5f); return c; }
    int total(array<int>@ h) { int s = 0, aces = 0; for (uint i = 0; i < h.length(); i++) { int v = h[i] % 13 + 1; if (v == 1) aces++; s += min(v, 10); } if (aces > 0 && s <= 11) s += 10; return s; }
    void deal() { deck.resize(0); me_.resize(0); him.resize(0); for (int i = 0; i < 2; i++) { me_.insertLast(draw_()); him.insertLast(draw_()); } shown = false; dealT = 0.f; if (total(me_) == 21) { shown = true; if (total(him) == 21) { phase = 2; note = "Both twenty-one. Nobody pays"; } else { money += stake() / 2; over(true, "Twenty-one!"); } } }
    void card(vector2 a, int c, bool up)
    {
        const array<string> R = {"A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"}; vector2 z(126, 176); fillBox(a + vector2(3, 5) * U, z * U, color(0, 0, 0, 0.35f), 10); fillBox(a, z * U, up ? rgb(0xf8f4ea) : rgb(0x7e2420), 10); if (!up) { edgeBox(a + vector2(9, 9) * U, vector2(108, 158) * U, rgb(0xe8c98a), 7, 3); return; } int s = c / 13; color k = s < 2 ? rgb(0xb5281f) : rgb(0x1c1c1e); txt(F_HEAD, 42, a + vector2(12, 4) * U, k, R[c % 13]); suit(a + vector2(63, 108) * U, 32 * U, s, k); suit(a + vector2(24, 62) * U, 11 * U, s, k);
    }
    void suit(vector2 c, float r, int s, color k)
    {
        if (s == 1) { dl.AddTriangleFilled(c + vector2(0, -r * 1.2f), c + vector2(r * 0.85f, 0), c + vector2(-r * 0.85f, 0), k); dl.AddTriangleFilled(c + vector2(0, r * 1.2f), c + vector2(r * 0.85f, 0), c + vector2(-r * 0.85f, 0), k); return; }
        if (s == 0) { dl.AddCircleFilled(c + vector2(-r * 0.46f, -r * 0.3f), r * 0.52f, k, 20); dl.AddCircleFilled(c + vector2(r * 0.46f, -r * 0.3f), r * 0.52f, k, 20); dl.AddTriangleFilled(c + vector2(-r * 0.93f, -r * 0.08f), c + vector2(r * 0.93f, -r * 0.08f), c + vector2(0, r * 1.1f), k); return; }
        if (s == 2) { dl.AddCircleFilled(c + vector2(-r * 0.46f, r * 0.22f), r * 0.5f, k, 20); dl.AddCircleFilled(c + vector2(r * 0.46f, r * 0.22f), r * 0.5f, k, 20); dl.AddTriangleFilled(c + vector2(-r * 0.90f, r * 0.02f), c + vector2(r * 0.90f, r * 0.02f), c + vector2(0, -r * 1.1f), k); } else { dl.AddCircleFilled(c + vector2(0, -r * 0.55f), r * 0.47f, k, 20); dl.AddCircleFilled(c + vector2(-r * 0.52f, r * 0.18f), r * 0.47f, k, 20); dl.AddCircleFilled(c + vector2(r * 0.52f, r * 0.18f), r * 0.47f, k, 20); } dl.AddTriangleFilled(c + vector2(0, 0), c + vector2(r * 0.34f, r * 1.1f), c + vector2(-r * 0.34f, r * 1.1f), k);
    }
    void cards(float dt)
    {
        vector2 a(DS.x * 0.5f - 620 * U, 140 * U); fillBox(a, vector2(1240, 690) * U, rgb(0x5b3a20), 40); fillBox(a + vector2(20, 20) * U, vector2(1200, 650) * U, rgb(0x1f5a3c), 28); float x = DS.x * 0.5f - (him.length() * 138 - 12) * 0.5f * U; for (uint i = 0; i < him.length(); i++) card(vector2(x + i * 138 * U, a.y + 70 * U), him[i], shown || i == 0); x = DS.x * 0.5f - (me_.length() * 138 - 12) * 0.5f * U; for (uint i = 0; i < me_.length(); i++) card(vector2(x + i * 138 * U, a.y + 380 * U), me_[i], true);
        txtMid(F_BOLD, 26, vector2(DS.x * 0.5f, a.y + 46 * U), rgb(0xdfe9df), who() + " deals" + (shown ? ",  " + total(him) : "")); txtMid(F_BOLD, 26, vector2(DS.x * 0.5f, a.y + 352 * U), rgb(0xdfe9df), "You,  " + total(me_)); if (phase != 1) return;
        if (!shown) { vector2 c(DS.x * 0.5f, a.y + 604 * U); if (button(c + vector2(-210, -24) * U, vector2(200, 58) * U, "Hit", rgb(0xf0b93c), rgb(0x1b1608))) { me_.insertLast(draw_()); if (total(me_) > 21) { shown = true; over(false, "Too many."); } else if (total(me_) == 21) { shown = true; dealT = 0.8f; } } else if (button(c + vector2(10, -24) * U, vector2(200, 58) * U, "Stand", rgb(0x3a2c1e), rgb(0xf1ece0))) { shown = true; dealT = 0.8f; } return; }
        dealT -= dt; if (dealT > 0.f) return; if (total(him) < 17) { him.insertLast(draw_()); dealT = 0.8f; return; } int m = total(me_), h = total(him); if (h > 21) over(true, who() + " has too many."); else if (h == m) { phase = 2; note = "Same count. Nobody pays"; } else over(m > h, "" + m + " against " + h + ".");
    }

    // ---------------------------------------------------------------- pool: eight ball on a table of 100 by 50 inches
    array<Ball2@> balls; int group = 0; bool rolling = false, inHand = false, opened = false; int first = -1; array<int> fell; float pull_ = 0.f, think = 0.f; vector2 aimD(1, 0); string say_ = "";      // group: yours. 0 open, 1 solids, 2 stripes
    void rack()
    {
        array<int> o = {1, 9, 2, 10, 8, 3, 11, 4, 12, 5, 13, 6, 14, 7, 15}; int n = 0; for (int i = 0; i < 16; i++) { balls[i].in_ = false; balls[i].v = vector2(0, 0); } balls[0].p = vector2(25, 25); for (int r = 0; r < 5; r++) for (int k = 0; k <= r; k++) { Ball2@ b = balls[o[n++]]; b.p = vector2(73 + r * 1.99f + game.rangeRandom(-0.02f, 0.02f), 25 + (k - r * 0.5f) * 2.30f + game.rangeRandom(-0.02f, 0.02f)); }
        group = 0; rolling = inHand = opened = false; first = -1; fell.resize(0); think = 0.f; pull_ = 0.f; say_ = "Your break";
    }
    int teamOf(int n) { return n == 0 || n == 8 ? 0 : n < 8 ? 1 : 2; }
    int leftOf(int team) { int c = 0; for (int i = 1; i < 16; i++) if (teamOf(i) == team && !balls[i].in_) c++; return c; }
    void strike(vector2 d, float v) { balls[0].v = d * v; rolling = true; first = -1; fell.resize(0); play("part_on", pos, clamp(v / 160.f, 0.2f, 1.f)); opened = true; }
    float dot2(vector2 a, vector2 b) { return a.x * b.x + a.y * b.y; }
    vector2 unit(vector2 a) { float l = a.length(); return l < 1e-5f ? vector2(1, 0) : a * (1.f / l); }
    vector2 hole(int i) { return vector2(i % 3 == 0 ? -0.6f : i % 3 == 1 ? 50.f : 100.6f, i < 3 ? (i == 1 ? -1.3f : -0.6f) : (i == 4 ? 51.3f : 50.6f)); }
    void roll_(float dt)
    {
        const float R = 1.125f; int steps = 8; float h = dt / steps, loud = 0.f; bool some_ = false;
        for (int s = 0; s < steps; s++)
        {
            for (int i = 0; i < 16; i++)
            {
                Ball2@ b = balls[i]; if (b.in_) continue; float v = b.v.length(); if (v > 0.f) { float w = max(0.f, v - (14.f + v * 0.35f) * h); b.v = w < 0.6f ? vector2(0, 0) : b.v * (w / v); b.p += b.v * h; some_ = true; } else continue;
                bool gone = false; for (int k = 0; k < 6 && !gone; k++) if (b.p.distance(hole(k)) < (k % 3 == 1 ? 2.45f : 2.7f)) gone = true; if (gone) { b.in_ = true; b.v = vector2(0, 0); fell.insertLast(i); play("drop_can", pos, 0.5f); continue; }
                bool mouth = false; for (int k = 0; k < 6; k++) if (b.p.distance(hole(k)) < 3.4f) mouth = true; if (mouth) { b.p.x = clamp(b.p.x, -1.5f, 101.5f); b.p.y = clamp(b.p.y, -1.8f, 51.8f); continue; }
                if (b.p.x < R && b.v.x < 0.f) { b.p.x = R; b.v.x *= -0.78f; loud = max(loud, v * 0.3f); } if (b.p.x > 100.f - R && b.v.x > 0.f) { b.p.x = 100.f - R; b.v.x *= -0.78f; loud = max(loud, v * 0.3f); } if (b.p.y < R && b.v.y < 0.f) { b.p.y = R; b.v.y *= -0.78f; loud = max(loud, v * 0.3f); } if (b.p.y > 50.f - R && b.v.y > 0.f) { b.p.y = 50.f - R; b.v.y *= -0.78f; loud = max(loud, v * 0.3f); }
            }
            for (int i = 0; i < 16; i++) { Ball2@ a = balls[i]; if (a.in_) continue; for (int j = i + 1; j < 16; j++) { Ball2@ b = balls[j]; if (b.in_) continue; float dx = b.p.x - a.p.x, dy = b.p.y - a.p.y, d2 = dx * dx + dy * dy; if (d2 >= 4.f * R * R || d2 < 1e-6f) continue; float d = sqrt(d2); vector2 n(dx / d, dy / d); float push = (2.f * R - d) * 0.5f; a.p -= n * push; b.p += n * push; float rel = dot2(a.v - b.v, n); if (rel <= 0.f) continue; a.v -= n * (rel * 0.97f); b.v += n * (rel * 0.97f); loud = max(loud, rel); if (i == 0 && first < 0) first = j; } }
        }
        if (loud > 6.f) play("click", pos, clamp(loud / 90.f, 0.1f, 1.f)); if (some_) return; rolling = false; settle();
    }
    /// Everything lies still: what did that shot do?
    void settle()
    {
        int own = mine ? group : group == 0 ? 0 : 3 - group; bool foul = balls[0].in_ || first < 0, good_ = false, eight = false; string s = ""; for (uint i = 0; i < fell.length(); i++) if (fell[i] == 8) eight = true; int before = own == 0 ? 7 : leftOf(own); for (uint i = 0; i < fell.length(); i++) if (own != 0 && teamOf(fell[i]) == own) before++;
        if (first > 0 && own != 0 && teamOf(first) != own && !(first == 8 && before == 0)) foul = true; if (first == 8 && own == 0) foul = true;
        if (eight) { bool won_ = !foul && own != 0 && before == 0; over(won_ == mine, won_ ? "The eight is down." : (mine ? "You" : who()) + " dropped the eight too early."); return; }
        for (uint i = 0; i < fell.length(); i++) { int t = teamOf(fell[i]); if (t == 0) continue; if (own == 0 && !foul) { own = t; group = mine ? t : 3 - t; s = (mine ? "You have " : who() + " has ") + (t == 1 ? "the solids. " : "the stripes. "); } if (t == own) good_ = true; }
        if (foul) { s += balls[0].in_ ? "Scratch" : first < 0 ? "Hit nothing" : "Wrong ball first"; if (balls[0].in_) { balls[0].in_ = false; } balls[0].v = vector2(0, 0); mine = !mine; inHand = true; balls[0].p = freeSpot(vector2(25, 25)); s += mine ? ". Put the white where you like" : ". " + who() + " places the white"; } else if (!good_) { mine = !mine; s += mine ? "Your turn" : who() + "'s turn"; } else s += mine ? "Go on" : who() + " goes on"; say_ = s; think = 1.1f; pull_ = 0.f;
    }
    vector2 freeSpot(vector2 p) { for (int n = 0; n < 60; n++) { bool ok = true; for (int i = 1; i < 16; i++) if (!balls[i].in_ && balls[i].p.distance(p) < 2.4f) ok = false; if (ok) return p; p = vector2(game.rangeRandom(6.f, 40.f), game.rangeRandom(6.f, 44.f)); } return p; }
    bool clear(vector2 a, vector2 b, int skipA, int skipB) { vector2 d = b - a; float l = d.length(); if (l < 0.01f) return true; d = d * (1.f / l); for (int i = 0; i < 16; i++) { if (i == skipA || i == skipB || balls[i].in_) continue; vector2 q = balls[i].p - a; float along = dot2(q, d); if (along < 0.f || along > l) continue; if (abs(q.x * d.y - q.y * d.x) < 2.2f) return false; } return true; }
    void hisShot()
    {
        int own = group == 0 ? 0 : 3 - group; float best = -1.f, speed = 90.f; vector2 dir = unit(balls[first > 0 ? 1 : 1].p - balls[0].p); bool last = own != 0 && leftOf(own) == 0; int some_ = -1;
        for (int i = 1; i < 16; i++)
        {
            if (balls[i].in_ || (last ? i != 8 : i == 8 || (own != 0 && teamOf(i) != own))) continue; if (some_ < 0 || balls[i].p.distance(balls[0].p) < balls[some_].p.distance(balls[0].p)) some_ = i;
            for (int k = 0; k < 6; k++) { vector2 h = hole(k), out_ = unit(h - balls[i].p), g = balls[i].p - out_ * 2.25f, in_ = unit(g - balls[0].p); float cut = dot2(in_, out_); if (cut < 0.25f || !clear(balls[0].p, g, 0, i) || !clear(balls[i].p, h, i, 0)) continue; float d1 = g.distance(balls[0].p), d2 = h.distance(balls[i].p), q = cut * cut * 100.f - d1 * 0.35f - d2 * 0.7f + 60.f; if (q > best) { best = q; dir = in_; speed = clamp(46.f + (d1 * 0.5f + d2 * 1.1f) / cut, 50.f, 190.f); } }
        }
        if (best < 0.f && some_ > 0) { dir = unit(balls[some_].p - balls[0].p); speed = 80.f; } float e = gauss() * (0.045f - 0.040f * skill); strike(vector2(dir.x * cos(e) - dir.y * sin(e), dir.x * sin(e) + dir.y * cos(e)), opened ? speed : 230.f);
    }
    void pool(float dt)
    {
        float k = min((DS.x - 260 * U) / 112.f, (DS.y - 360 * U) / 62.f); vector2 o(DS.x * 0.5f - 50 * k, DS.y * 0.475f - 25 * k); fillBox(o - vector2(6.5f, 6.5f) * k, vector2(113, 63) * k, rgb(0x5a3318), 22); fillBox(o - vector2(2.2f, 2.2f) * k, vector2(104.4f, 54.4f) * k, rgb(0x155a38), 6); fillBox(o, vector2(100, 50) * k, rgb(0x1f7a4c)); dl.AddLine(o + vector2(25, 0) * k, o + vector2(25, 50) * k, rgb(0xffffff, 0.16f), 1.5f * U); for (int i = 0; i < 6; i++) dl.AddCircleFilled(o + hole(i) * k, 2.75f * k, rgb(0x0b0b0b), 28);
        if (rolling) roll_(dt); else if (phase == 1)
        {
            if (!mine) { think -= dt; if (think <= 0.f) { inHand = false; hisShot(); } }
            else
            {
                vector2 m = (MP - o) * (1.f / k); if (inHand) { bool ok = m.x > 1.2f && m.y > 1.2f && m.x < 98.8f && m.y < 48.8f; for (int i = 1; i < 16; i++) if (!balls[i].in_ && balls[i].p.distance(m) < 2.3f) ok = false; if (ok) balls[0].p = m; if (clicked && ok) { inHand = false; pressing = false; say_ = "Your shot"; } }
                else
                {
                    if (pressing && ImGui::IsMouseDown(0) && overTable(pressAt, o, k)) { pull_ = clamp(dot2(pressAt - MP, aimD) / (260.f * U), 0.f, 1.f); } else { if (pull_ > 0.04f) { strike(aimD, 18.f + 235.f * pull_ * pull_ + 40.f * pull_); pull_ = 0.f; } else if (!pressing) { pull_ = 0.f; aimD = unit(m - balls[0].p); } }
                    if (!rolling) guide(o, k);
                }
            }
        }
        for (int i = 0; i < 16; i++) { Ball2@ b = balls[i]; if (b.in_) continue; vector2 c = o + b.p * k; float r = 1.125f * k; dl.AddCircleFilled(c + vector2(r * 0.25f, r * 0.35f), r, color(0, 0, 0, 0.35f), 22); ball(c, r, i); }
        txtMid(F_BOLD, 26, vector2(DS.x * 0.5f, DS.y * 0.475f - 41 * k), rgb(0xf1ece0), phase == 1 ? say_ : ""); if (phase == 1 && mine && !rolling && !inHand) txtMid(F_TEXT, 21, vector2(DS.x * 0.5f, DS.y * 0.475f + 41 * k), rgb(0xa7a093), "Aim with the mouse. Hold the button, pull back, let go.");
        for (int w = 0; w < 2; w++) { int g = group == 0 ? 0 : w == 0 ? group : 3 - group; float x = w == 0 ? 60 * U : DS.x - 60 * U, y = DS.y - 118 * U; if (phase != 1) continue; if (w == 0) txt(F_BOLD, 24, vector2(x, y - 40 * U), mine ? rgb(0xf0b93c) : rgb(0xa7a093), "You"); if (w == 1) { x = DS.x * 0.62f; txt(F_BOLD, 24, vector2(x, y - 40 * U), !mine ? rgb(0xf0b93c) : rgb(0xa7a093), who()); } if (g == 0) { txt(F_TEXT, 20, vector2(x, y), rgb(0xa7a093), "Open table"); continue; } int c = 0; for (int i = 1; i < 16; i++) if (teamOf(i) == g && !balls[i].in_) ball(vector2(x + 16 * U + 38 * U * c++, y + 16 * U), 15 * U, i); if (c == 0) ball(vector2(x + 16 * U, y + 16 * U), 15 * U, 8); }
    }
    bool overTable(vector2 p, vector2 o, float k) { return p.x > o.x - 60 * k && p.y > o.y - 12 * k && p.y < o.y + 60 * k; }
    void ball(vector2 c, float r, int i) { bool stripe = i > 8; color q = rgb(BC[i > 8 ? i - 8 : i]); if (!stripe) dl.AddCircleFilled(c, r, q, 26); else { dl.AddCircleFilled(c, r, rgb(0xf6f2e6), 26); for (int n = -5; n <= 5; n++) { float y = n * 0.1f, w = sqrt(1.f - y * y); fillBox(c + vector2(-w, y - 0.055f) * r, vector2(2.f * w, 0.11f) * r, q); } } if (i > 0) { dl.AddCircleFilled(c, r * 0.44f, rgb(0xfaf7ee), 18); txtMid(F_BOLD, r / U * 0.72f, c, rgb(0x17171a), "" + i); } dl.AddCircleFilled(c - vector2(0.38f, 0.42f) * r, r * 0.16f, color(1, 1, 1, 0.65f), 10); }
    void guide(vector2 o, float k)
    {
        vector2 a = balls[0].p; float best = 200.f; int hit_ = -1; for (int i = 1; i < 16; i++) { if (balls[i].in_) continue; vector2 q = balls[i].p - a; float along = dot2(q, aimD), off = abs(q.x * aimD.y - q.y * aimD.x); if (along <= 0.f || off >= 2.25f) continue; float d = along - sqrt(2.25f * 2.25f - off * off); if (d < best) { best = d; hit_ = i; } }
        if (hit_ < 0) { if (aimD.x > 0.001f) best = min(best, (98.9f - a.x) / aimD.x); if (aimD.x < -0.001f) best = min(best, (1.1f - a.x) / aimD.x); if (aimD.y > 0.001f) best = min(best, (48.9f - a.y) / aimD.y); if (aimD.y < -0.001f) best = min(best, (1.1f - a.y) / aimD.y); } vector2 g = a + aimD * best; dl.AddLine(o + a * k, o + g * k, rgb(0xffffff, 0.55f), 2 * U); dl.AddCircle(o + g * k, 1.125f * k, rgb(0xffffff, 0.7f), 24, 2 * U); if (hit_ > 0) { vector2 n = unit(balls[hit_].p - g); dl.AddLine(o + balls[hit_].p * k, o + (balls[hit_].p + n * 9.f) * k, rgb(0xf0b93c, 0.8f), 2.4f * U); }
        float back = 2.2f + 12.f * pull_; vector2 s = o + (a - aimD * back) * k, e = o + (a - aimD * (back + 46.f)) * k; dl.AddLine(s, e, rgb(0xd9b27a), 7 * U); dl.AddLine(s, s - aimD * (1.4f * k), rgb(0x9fd0e8), 7 * U); dl.AddLine(s - aimD * (28.f * k), e, rgb(0x4a2413), 9 * U); if (pull_ > 0.f) { vector2 b(o.x - 11.5f * k, o.y); fillBox(b, vector2(20 * U, 50 * k), color(0, 0, 0, 0.5f), 6); fillBox(b + vector2(0, 50 * k * (1.f - pull_)), vector2(20 * U, 50 * k * pull_), mix(rgb(0x5fc27e), rgb(0xe2523b), pull_), 6); }
    }
    void save(LocalStorageClass@ d) override { d.setInt("tavern_wins", wins); d.setInt("tavern_losses", losses); }
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("tavern_wins")) { wins = d.getInt("tavern_wins"); losses = d.getInt("tavern_losses"); } }
}
