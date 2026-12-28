// Rig It: horseshoes. Every camp ground has two stakes, 40 ft apart. Hold E for the swing, let go, and the shoe turns over once and a bit on its way. Alone,
// twenty shoes against your best, or against one of the campers, first to 21. A ringer is 3, within 6 inches is 1, and theirs cancel yours. Included by rigit_list_play.as.

// the middle of the iron seen from above, the opening towards +x: the same as U in tools/person/build_pastimes.py
const array<float> SHOE_X = {0.095f, 0.030f, -0.035f, -0.080f, -0.094f, -0.080f, -0.035f, 0.030f, 0.095f}, SHOE_Z = {0.052f, 0.078f, 0.068f, 0.036f, 0.f, -0.036f, -0.068f, -0.078f, -0.052f};
const float COURT = 12.19f, SHOE_TOUCH = 0.025f, STAKE_UP = 0.38f, SHOE_K = 0.0058f, SHOE_RISE = 0.62f, INCHES6 = 0.1524f;      // 40 ft; half the iron and half the stake; its weight's reach, squared; how steep it leaves the hand
const array<string> CAMPER = {"Sam", "Pat", "Robin", "Casey", "Lee", "Dana", "Frankie", "Jo"};
class Shoe { Ogre::SceneNode@ node = null; vector3 p, v, o; float yaw = 0.f, w = 0.f, off = 9.f, wob = 0.f; bool flying = false, down = false, ring = false, lean = false, held = false; int hits = 0; }

Horseshoes@ theShoes = null;
class Horseshoes : Feature
{
    int at = -1, game_ = 0, phase = 0, lead = 0, n_ = 0, from_ = 0, me_ = 0, him = 0, bet = 0, best = 0, wins = 0, losses = 0, ringers = 0, thrown = 0, foe = -1, wonDay = -1, frame_ = 0; float won = 0.f, tryT = 0.f, t_ = 0.f, power = 0.f, swing_ = -1.f, skill = 0.5f, clinkT = 0.f, walkT = 0.f; bool eWas = false, qWas = false, gone_ = false; string called = "";      // game_: 1 alone, 2 a match. phase: 0 the shoes are to be picked up, 1 in your hand, 2 in the air, 3 his turn, 4 counting
    array<vector3> pit = {vector3(0, 0, 0), vector3(0, 0, 0)}; array<Ogre::SceneNode@> pitNode; array<Shoe@> shoes; array<int> men; array<int> name_ = {0, 1}; array<float> good_ = {0.5f, 0.5f};
    Horseshoes() { id = "horseshoe"; @theShoes = this; }
    void leave() override { at = -1; game_ = phase = 0; pitNode.resize(0); shoes.resize(0); men.resize(0); foe = -1; best = wins = losses = ringers = 0; won = 0.f; wonDay = -1; called = ""; if (handMesh == "rigit_tool_shoe1.mesh") handMesh = ""; swing_ = -1.f; power = 0.f; }
    bool busy() override { return at >= 0 && game_ != 0 && phase == 1; }

    // ---------------------------------------------------------------- the court
    /// The rings are at the back of a camp: from them to the grass between the road and the parking
    bool courtOf(uint c, vector3 &out a, vector3 &out b)
    {
        vector3 l = CAMP_RING[c * 3], m = CAMP_RING[c * 3 + 1], r = CAMP_RING[c * 3 + 2], ex = (r - l) * (1.f / 48.f), ez = levelled(m - (l + r) * 0.5f), o = m - ez * 40.f; a = o + ex * 9.f + ez * 10.f; b = a + ex * COURT; float lo = 1e9f, hi = -1e9f; for (int i = 0; i <= 6; i++) for (int j = -1; j <= 1; j++) { vector3 q = a + ex * (COURT * i / 6.f) + ez * (0.8f * j); float g = game.getGroundHeight(q), s = game.getSurfaceHeight(q + vector3(0, 2.4f, 0)); lo = min(lo, g); hi = max(hi, s); } a.y = game.getGroundHeight(a); b.y = game.getGroundHeight(b); return hi - lo < 0.45f;
    }
    void open(uint c)
    {
        vector3 a, b; if (!courtOf(c, a, b)) { bad_ = c; game.log("[RigIt] no room for horseshoes at " + CAMP[c]); return; } at = c; pit[0] = a; pit[1] = b; float y = yawOf(levelled(b - a)); pitNode.resize(0); pitNode.insertLast(spawnProp("rigit_pit.mesh", a, y)); pitNode.insertLast(spawnProp("rigit_pit.mesh", b, y + 180.f)); shoes.resize(0); for (int i = 0; i < 4; i++) { Shoe s; @s.node = spawnProp(i < 2 ? "rigit_shoe1.mesh" : "rigit_shoe2.mesh", a, 0.f); shoes.insertLast(@s); } from_ = 0; tidyUp();
    }
    int bad_ = -1;
    void shut() { for (uint i = 0; i < pitNode.length(); i++) hideNode(pitNode[i]); for (uint i = 0; i < shoes.length(); i++) hideNode(shoes[i].node); pitNode.resize(0); shoes.resize(0); sendHome(); over_(); at = -1; }
    void sendHome() { for (uint i = 0; i < men.length(); i++) if (men[i] >= 0) game.removePerson(men[i]); men.resize(0); foe = -1; }
    vector3 along(int from) { return levelled(pit[1 - from] - pit[from]); }
    vector3 side(int from) { vector3 d = along(from); return vector3(-d.z, 0, d.x); }      // to the right of who throws from there
    /// The shoes in a row beside the stake they were last at
    void tidyUp() { for (int i = 0; i < 4; i++) lay(shoes[i], pit[from_] + side(from_) * (i < 2 ? 0.20f + 0.21f * i : -0.20f - 0.21f * (i - 2)) - along(from_) * 0.25f, 0.4f * i); }
    void lay(Shoe@ s, vector3 p, float yaw) { s.p = p; s.p.y = floorAt(p) + 0.011f; s.yaw = yaw; s.v = vector3(0, 0, 0); s.w = 0.f; s.flying = s.down = s.ring = s.lean = s.held = false; s.off = 9.f; show(s); }
    void show(Shoe@ s)
    {
        if (@s.node == null) return; s.node.setVisible(!s.held); if (s.held) return; quaternion q = yawQ(s.yaw * 57.29578f); if (s.flying && !s.down) q = quaternion(radian(0.16f * sin(s.wob)), vector3(1, 0, 0)) * quaternion(radian(0.12f * cos(s.wob * 1.3f)), vector3(0, 0, 1)) * q; if (s.lean) { vector3 u = levelled(s.p - pit[1 - from_] + vector3(0.001f, 0, 0)); q = quaternion(radian(1.05f), cross(u, vector3(0, 1, 0))) * q; s.node.setPosition(s.p + vector3(0, 0.075f, 0)); } else s.node.setPosition(s.p); s.node.setOrientation(q);
    }
    /// Sand, the boards beside it, or the land
    float floorAt(vector3 p) { for (int i = 0; i < 2; i++) { vector3 d = along(i), q = p - pit[i]; float x = abs(q.x * d.x + q.z * d.z), z = abs(q.x * -d.z + q.z * d.x); if (x < 0.95f && z < 1.08f) return max(pit[i].y + 0.032f, game.getGroundHeight(p)); } return game.getGroundHeight(p); }
    bool inSand(vector3 p) { for (int i = 0; i < 2; i++) { vector3 d = along(i), q = p - pit[i]; if (abs(q.x * d.x + q.z * d.z) < 0.90f && abs(q.x * -d.z + q.z * d.x) < 0.48f) return true; } return false; }

    void frame(float dt) override
    {
        if (tutStep >= 0) return; tryT -= dt; if (tryT <= 0.f)
        {
            tryT = 1.5f; if (at < 0) { for (uint i = 0; i * 3 + 2 < CAMP_RING.length() && i < CAMP.length(); i++) if (int(i) != bad_ && flat(CAMP_RING[i * 3 + 1], pos) < 170.f) { open(i); break; } } else if (flat(pit[0], pos) > 240.f) { shut(); return; } if (at >= 0) campers();
        }
        if (at < 0 || shoes.length() < 4 || dt <= 0.f) return; dt = min(dt, 0.25f); if (clinkT > 0.f) clinkT -= dt; frame_++; bool air = false; for (int i = 0; i < 4; i++) if (shoes[i].flying) { fly(shoes[i], dt); air = air || shoes[i].flying; } if (swing_ >= 0.f) follow(dt); if (game_ == 0) return;
        if (flat(pos, (pit[0] + pit[1]) * 0.5f) > 30.f || darkT >= 0.f || napAt != 0) { if (game_ == 2 && bet > 0) { money = max(0.f, money - bet); bad("You walked off. " + who() + " keeps the " + cash(bet)); } else say("Game over, you walked off", 3.f); over_(); return; }
        objTitle = game_ == 1 ? "HORSESHOES   " + me_ + " points, " + (20 - thrown) + " shoes left" : "YOU " + me_ + "   " + upper(who()) + " " + him; t_ += dt; if (game_ == 2 && foe >= 0) walkOver(dt);
        if (phase == 1) { if (@me != null || carryId >= 0 || tool != T_NONE || game.getPersonBoarding() != 0) { putBack(); return; } if (screen != SCR_NONE || menuId != "") { power = 0.f; eWas = true; return; } hold(dt); }
        else if (phase == 0) objText = flat(pos, pit[from_]) > 4.f ? "Walk over to the other stake, your shoes are there." : "Look at your shoes and press E to pick them up."; else if (phase == 2) { objText = ""; if (!air) { t_ = 0.f; landed(); } } else if (phase == 3) his(dt); else if (phase == 4) { objText = called; if (t_ > 2.6f) nextInning(); }
    }
    /// Some people have the time
    void campers()
    {
        float h = game.getHour(); bool there = h > 7.5f && h < 21.f && flat(pit[0], pos) < 95.f; if (!there) { if (men.length() > 0 && game_ != 2) sendHome(); return; } if (men.length() >= 2 || isLate()) return; uint i = men.length(); shift_ = coopOn ? float((mixed(uint(parseInt(game.coopSelf(), 16)), 5) % 3)) * 1.1f : 0.f;      // everybody brings his own, they shouldn't stand inside each other
        vector3 p = spotFor(i), d = levelled(pit[0] + along(0) * 3.f - p); int m = game.addPerson("", p, atan2(d.z, d.x)); if (m < 0) return; game.directPerson(m, 0, p, atan2(d.z, d.x)); men.insertLast(m); uint q = mixed(uint(at) * 5 + i, uint(dayCount)); name_[i] = int((q % 4) * 2 + i); good_[i] = 0.12f + 0.76f * float((q >> 7) % 100) / 100.f;
    }
    float shift_ = 0.f; vector3 spotFor(uint i) { vector3 p = pit[0] - side(0) * (2.1f + 0.5f * i + shift_) + along(0) * (i == 0 ? -0.7f : 0.9f); p.y = game.getSurfaceHeight(p + vector3(0, 1.f, 0)); return p; }
    string who() { return foe >= 0 ? CAMPER[name_[foe]] : "They"; }

    // ---------------------------------------------------------------- the iron
    vector3 bit(Shoe@ s, int k) { float c = cos(s.yaw), n = sin(s.yaw); return vector3(SHOE_X[k] * c + SHOE_Z[k] * n, 0, -SHOE_X[k] * n + SHOE_Z[k] * c); }
    /// How near the iron is to the stake, and where
    float gap(Shoe@ s, vector3 &out arm)
    {
        float b = 9.f; vector3 o(s.o.x, 0, s.o.z), was = bit(s, 0); for (int k = 1; k < 9; k++) { vector3 is_ = bit(s, k), e = is_ - was; float u = clamp((o * -1.f - was).dotProduct(e) / e.dotProduct(e), 0.f, 1.f); vector3 r = was + e * u; float d = (o + r).length(); if (d < b) { b = d; arm = r; } was = is_; } return b;
    }
    /// The stake between its arms, behind the line from heel to heel
    bool around(Shoe@ s) { vector3 q = s.o * -1.f; float c = cos(s.yaw), n = sin(s.yaw), x = q.x * c - q.z * n, z = q.x * n + q.z * c; if (x > 0.099f) return false; bool in_ = false; for (int i = 0, j = 8; i < 9; j = i++) if ((SHOE_Z[i] > z) != (SHOE_Z[j] > z) && x < (SHOE_X[j] - SHOE_X[i]) * (z - SHOE_Z[i]) / (SHOE_Z[j] - SHOE_Z[i]) + SHOE_X[i]) in_ = !in_; return in_; }
    void fly(Shoe@ s, float dt)
    {
        vector3 stake = pit[1 - from_], ahead = along(from_); int steps = int(dt / 0.002f) + 1; float h = dt / steps, y = floorAt(s.p) + 0.011f - stake.y;      // reckoned from the stake: out here a float knows 1/12 inch, and a step is not much more
        bool sand = inSand(s.p); s.wob += dt * 11.f;
        for (int i = 0; i < steps && s.flying; i++)
        {
            float was = s.o.y; if (i % 8 == 7) { s.p = stake + s.o; y = floorAt(s.p) + 0.011f - stake.y; sand = inSand(s.p); }
            if (!s.down) { s.v.y -= 9.81f * h; s.o += s.v * h; if (s.o.y <= y) { s.o.y = y; float fall = -s.v.y, keep = s.hits == 0 ? (sand ? 0.36f : 0.60f) : 0.7f; s.hits++; s.v.x *= keep; s.v.z *= keep; s.w *= sand ? 0.22f : 0.5f; s.v.y = fall * (sand ? 0.10f : 0.26f); if (fall > 1.f) play(sand ? "shoe_land" : "thump", s.p, clamp(fall * 0.09f, 0.1f, 0.7f)); if (s.v.y < 0.7f) { s.v.y = 0.f; s.down = true; } } }
            else { float v = s.v.length(), less = (sand ? 0.90f : 0.55f) * 9.81f * h; s.w -= clamp(s.w, -26.f * h, 26.f * h); if (v <= less) { s.v = vector3(0, 0, 0); if (abs(s.w) < 0.05f) { s.p = stake + s.o; rest(s); break; } } else { s.v *= (v - less) / v; s.o += s.v * h; } s.o.y = y; }
            s.yaw += s.w * h; vector3 q = s.o; float past = q.x * ahead.x + q.z * ahead.z; if (past > 1.10f && past < 1.35f && q.y < 0.30f && abs(q.x * -ahead.z + q.z * ahead.x) < 0.65f && s.v.dotProduct(ahead) > 0.f) { s.v -= ahead * (s.v.dotProduct(ahead) * 1.2f); s.o -= ahead * (past - 1.10f); play("drop_light", s.p, 0.5f); }
            q.y = 0.f; if (s.o.y > STAKE_UP || q.length() > 0.17f) continue; vector3 r; float d = gap(s, r); if (d >= SHOE_TOUCH) continue;
            if (was > STAKE_UP) { s.o.y = STAKE_UP + 0.004f; s.v.y = abs(s.v.y) * 0.28f; s.v.x *= 0.6f; s.v.z *= 0.6f; s.w += roll(-9.f, 9.f); clink(s, 3.f); continue; }      // right on top of it
            vector3 n = s.o + r; n.y = 0.f; if (n.length() < 0.0005f) n = s.v * -1.f; n.y = 0.f; n.normalise(); float vn = (s.v.x + s.w * r.z) * n.x + (s.v.z - s.w * r.x) * n.z, rn = r.z * n.x - r.x * n.z; if (vn < 0.f) { float j = -1.32f * vn / (1.f + rn * rn / SHOE_K); s.v += n * j; s.w = clamp(s.w + rn * j / SHOE_K, -28.f, 28.f); clink(s, -vn); } s.o += n * (SHOE_TOUCH - d + 0.0002f);
        }
        if (s.flying) s.p = stake + s.o; if (flat(s.p, stake) > 26.f) { s.v = vector3(0, 0, 0); rest(s); } show(s);
    }
    void clink(Shoe@ s, float hard) { if (clinkT > 0.f || hard < 0.15f) return; clinkT = 0.07f; play("shoe_ring", s.p, clamp(0.10f + hard * 0.16f, 0.1f, 0.9f)); }
    void rest(Shoe@ s)
    {
        s.flying = false; vector3 r; s.off = max(0.f, gap(s, r) - SHOE_TOUCH); s.ring = around(s); s.lean = !s.ring && s.off < 0.006f && roll(0.f, 1.f) < 0.4f; int under = 0; for (int i = 0; i < 4; i++) if (shoes[i] !is s && !shoes[i].held && !shoes[i].flying && flat(shoes[i].p, s.p) < 0.15f) under++; s.p.y += 0.019f * under;
    }

    // ---------------------------------------------------------------- the throw
    float airTime(float v, float up) { float u = v * sin(SHOE_RISE); return (u + sqrt(max(0.f, u * u + 2.f * 9.81f * up))) / 9.81f; }
    /// How fast it has to leave the hand to end up at the stake: the flight, and the last bit through the sand
    float needs(float far_, float up) { float a = 5.f, b = 17.f; for (int i = 0; i < 16; i++) { float v = (a + b) * 0.5f, x = v * cos(SHOE_RISE), s = x * 0.36f; if (x * airTime(v, up) + s * s / 17.7f < far_ + 0.20f) a = v; else b = v; } return (a + b) * 0.5f; }
    float bell() { float s = 0.f; for (int i = 0; i < 6; i++) s += roll(-1.f, 1.f); return s * 0.7f; }
    void toss(Shoe@ s, vector3 hand, vector3 dir, float v, float turned)
    {
        float up = hand.y - pit[1 - from_].y, t = airTime(needs(flat(hand, pit[1 - from_]), up), up); s.held = false; s.p = hand; s.o = hand - pit[1 - from_]; s.v = dir * (v * cos(SHOE_RISE)) + vector3(0, v * sin(SHOE_RISE), 0); s.w = 7.854f / t; s.yaw = atan2(-dir.z, dir.x) - 7.854f + turned; s.wob = 0.f; s.flying = true; s.down = s.ring = s.lean = false; s.hits = 0; s.off = 9.f; play("swing", hand, 0.3f);      // once and a quarter, so it comes in with the open end first
    }
    vector3 arm(float a) { vector3 r(-fwd.z, 0, fwd.x); return pos + r * 0.25f + vector3(0, 1.40f - 0.60f * cos(a), 0) + fwd * (0.60f * sin(a)); }
    bool behind() { vector3 d = along(from_), q = pit[1 - from_] - pos; float x = q.x * d.x + q.z * d.z, z = q.x * -d.z + q.z * d.x; return x > COURT - 1.02f && x < COURT + 3.5f && abs(z) < 2.6f; }
    float fits(vector3 hand) { return (needs(flat(hand, pit[1 - from_]), hand.y - pit[1 - from_].y) - 6.5f) / 8.f; }
    void hold(float dt)
    {
        bool e = inputs.isKeyDown(KC_E), q = inputs.isKeyDown(KC_Q), ok = behind(); if (q && !qWas) { qWas = q; putBack(); return; } qWas = q; handMesh = "rigit_tool_shoe1.mesh"; vector3 h = arm(1.5f - 2.3f * power);      // held up in front, back behind the hip, and through
        game.personReach(0, h, h, 2);
        vector3 d = game.getCameraDirection(); d.y = 0; d.normalise(); if (d.dotProduct(fwd) < 0.94f && (power > 0.f || d.dotProduct(fwd) < 0.4f)) game.setPersonRotation(radian(atan2(d.z, d.x)));
        objText = !ok ? "You're over the line. Stand beside or behind this stake, the front board of the pit is the line." : "Put the dot on the far stake, hold E for the swing, let go at the mark. Q puts the shoes down."; if (!e) eWas = false; if (e && !eWas && ok) { power = min(1.f, power + dt * 0.55f); return; } if (power <= 0.f) return; if (!ok) { power = 0.f; return; }
        vector3 hand = arm(0.8f), stake = pit[1 - from_], cam = game.getCameraPosition(), r(-d.z, 0, d.x), to = stake - cam; float off = to.x * r.x + to.z * r.z, need = needs(flat(hand, stake), hand.y - stake.y), v = 6.5f + 8.f * power; vector3 goal = to.x * d.x + to.z * d.z > 0.f && abs(off) < 3.f ? stake - r * (abs(off) < 0.22f ? off * 0.4f : off) : hand + d * 12.f; if (abs(v - need) < 0.5f) v = need + (v - need) * 0.35f;      // the last of it is in the wrist
        goal += r * (bell() * 0.045f); v *= 1.f + bell() * 0.006f; vector3 dir = levelled(goal - hand); Shoe@ s = shoes[inHand()]; toss(s, hand, dir, v, bell() * 0.16f); power = 0.f; swing_ = 0.f; thrown++; phase = 2; eWas = true;
    }
    int inHand() { return shoes[0].held ? 0 : 1; }
    void follow(float dt) { swing_ += dt; if (swing_ > 0.45f || @me != null) { swing_ = -1.f; if (phase != 1 && handMesh == "rigit_tool_shoe1.mesh") handMesh = shoes[1].held ? handMesh : ""; return; } vector3 h = arm(0.8f + 1.4f * min(1.f, swing_ * 4.f)); game.personReach(0, h, h, 2); }
    /// Down beside the stake you stand at
    void putBack() { for (int i = 0; i < 2; i++) if (shoes[i].held) lay(shoes[i], pit[from_] + side(from_) * (0.20f + 0.21f * i) - along(from_) * 0.25f, 0.4f * i); if (handMesh == "rigit_tool_shoe1.mesh") handMesh = ""; power = 0.f; swing_ = -1.f; if (game_ == 1) { say(thrown > 0 ? "You leave it at " + me_ + " points" : "Another time", 3.f); over_(); return; } phase = 0; say("Your shoes are beside the stake. Walk off and the game is over", 3.5f); }
    void over_() { game_ = phase = 0; bet = 0; power = 0.f; swing_ = -1.f; called = ""; if (handMesh == "rigit_tool_shoe1.mesh") handMesh = ""; if (foe >= 0 && uint(foe) < men.length()) { game.posePerson(men[foe], -1); vector3 p = spotFor(foe); game.directPerson(men[foe], 1, p, 1.4f); } foe = -1; if (shoes.length() == 4) tidyUp(); }

    // ---------------------------------------------------------------- the game
    int turnOf(int n) { return game_ == 1 ? 0 : n < 2 ? lead : 1 - lead; }
    void landed()
    {
        int w = turnOf(n_); Shoe@ s = shoes[w == 0 ? (n_ % 2) : 2 + (n_ % 2)]; string t = s.ring ? "Ringer!" : s.lean ? "A leaner" : s.off <= INCHES6 ? "Close, " + inch(s.off) : inch(s.off) + " off"; if (s.ring) play("find", s.p, 0.5f);
        if (w == 0) { if (s.ring) ringers++; if (game_ == 1) { int p = s.ring ? 3 : s.off <= INCHES6 ? 1 : 0; me_ += p; if (p > 0) good(t + "  +" + p); else say(t, 2.5f); } else say(t, 2.5f); } else say(who() + ": " + (s.ring ? "a ringer" : lower(t)), 2.5f); n_++; int all = game_ == 1 ? 2 : 4;
        if (n_ >= all) { count(); return; } go();
    }
    string inch(float m) { int i = int(m * 39.3701f + 0.5f); return i < 24 ? (i == 0 ? "touching" : i + (i == 1 ? " inch" : " inches")) : feetIn(m); }
    /// Whoever's next
    void go() { t_ = 0.f; if (turnOf(n_) == 1) { phase = 3; return; } if (shoes[0].held || shoes[1].held) { phase = 1; eWas = true; power = 0.f; } else phase = 0; }
    void count()
    {
        phase = 4; t_ = 0.f; if (game_ == 1) { called = thrown >= 20 ? "" : "Your shoes are at the other stake now."; return; } int a = 0, b = 0; float na = 9.f, nb = 9.f; for (int i = 0; i < 4; i++) { if (i < 2) { if (shoes[i].ring) a++; else na = min(na, shoes[i].off); } else { if (shoes[i].ring) b++; else nb = min(nb, shoes[i].off); } } int pa = max(0, a - b) * 3, pb = max(0, b - a) * 3; for (int i = 0; i < 4; i++) if (!shoes[i].ring && shoes[i].off <= INCHES6) { if (i < 2 && shoes[i].off < nb) pa++; if (i >= 2 && shoes[i].off < na) pb++; } if (a > b) pb = 0; else if (b > a) pa = 0;      // a ringer that counts is closer than anything of theirs, so only one side scores
        me_ += pa; him += pb; if (pa > 0) lead = 0; else if (pb > 0) lead = 1; called = (a > 0 && b > 0 ? "Ringers cancel out. " : "") + (pa > 0 ? "+" + pa + " for you." : pb > 0 ? "+" + pb + " for " + who() + "." : "Nobody scores."); if (pa > 0) good(called); else say(called, 3.f);
    }
    void nextInning()
    {
        if (game_ == 1 && thrown >= 20) { bool record = me_ > best; int m = me_; if (record) best = me_; good(m + " points with 20 shoes" + (record ? ", your best so far" : ", your best is " + best)); if (record) play("find", pos, 0.6f); from_ = 1 - from_; over_(); saveSoon(); return; }
        if (game_ == 2 && (me_ >= 21 || him >= 21)) { bool w = me_ > him; if (wonDay != dayCount) { wonDay = dayCount; won = 0.f; } if (w) { wins++; won += bet; if (bet > 0) { earn(bet, "from " + who() + ", " + me_ + " to " + him); } else good("You win, " + me_ + " to " + him); play("find", pos, 0.6f); } else { losses++; won -= bet; money = max(0.f, money - bet); bad(who() + " wins, " + him + " to " + me_ + (bet > 0 ? ". That costs you " + cash(bet) : "")); } from_ = 1 - from_; over_(); saveSoon(); return; }
        from_ = 1 - from_; n_ = 0; walkT = 0.f; gone_ = false; go();
    }
    /// He goes where the shoes are, picks his up and waits beside the stake
    void walkOver(float dt)
    {
        if (uint(foe) >= men.length()) return; walkT += dt; vector3 p = pit[from_] - side(from_) * 0.85f, now_ = game.personAt(men[foe]); p.y = game.getSurfaceHeight(p + vector3(0, 1.f, 0)); bool there = flat(now_, p) < 0.75f; if (phase == 4) return; if (!there && !gone_) { game.directPerson(men[foe], 1, p, 1.7f); if (walkT < 25.f) return; } if (!gone_ && (phase == 3 || there)) { gone_ = true; vector3 d = along(from_); game.directPerson(men[foe], 0, p, atan2(d.z, d.x)); } if (phase != 2 && (n_ == 0 || (n_ == 2 && lead == 0))) for (int i = 2; i < 4; i++) if (!shoes[i].held) { shoes[i].held = true; show(shoes[i]); }
    }
    void his(float dt)
    {
        objText = who() + " throws."; if (!gone_) { t_ = 0.f; objText = who() + " is on the way over."; return; } int m = men[foe]; if (t_ < 0.9f) return; if (t_ < 1.35f) { game.posePerson(m, 10); return; } game.posePerson(m, 13); vector3 f = game.personAt(m), d = along(from_), stake = pit[1 - from_], hand = f + d * 0.45f + side(from_) * 0.2f + vector3(0, 0.98f, 0); float miss = 0.34f - 0.27f * skill; vector3 goal = stake + side(from_) * (bell() * miss * 0.6f);
        Shoe@ s = shoes[2 + n_ % 2]; toss(s, hand, levelled(goal - hand), needs(flat(hand, stake), hand.y - stake.y) * (1.f + bell() * (0.034f - 0.022f * skill)), bell() * (0.8f - 0.6f * skill)); phase = 2; t_ = 0.f; poseT = now + 0.5f;
    }
    float poseT = 0.f;
    void start(int g) { game_ = g; me_ = him = thrown = n_ = 0; lead = 0; t_ = walkT = 0.f; gone_ = false; called = ""; for (int i = 0; i < 2; i++) { shoes[i].held = true; show(shoes[i]); } from_ = flat(pos, pit[0]) < flat(pos, pit[1]) ? 0 : 1; phase = 1; power = 0.f; eWas = true; qWas = true; play("pick", pos); }

    void offers(BeamClass@ t) override
    {
        if (at < 0 || shoes.length() < 4 || @me != null || carryId >= 0 || tool != T_NONE || phase == 1 || theMetal.busy()) return; if ((phase == 0) && eyed()) { if (game_ == 0) offer("horseshoe:solo", "Pitch 20 shoes" + (best > 0 ? ", your best is " + best + " points" : ""), 0.1f); else if (!shoes[0].held) offer("horseshoe:take", "Pick up your shoes", 0.1f); }
        for (uint i = 0; i < men.length(); i++) { vector3 p = game.personAt(men[i]); if (flat(p, pos) > 2.7f || (aimOff(p + vector3(0, 1.45f, 0)) > 0.32f && aimOff(p + vector3(0, 0.95f, 0)) > 0.32f)) continue; if (game_ == 0) offer("horseshoe:ask" + i, "Play " + CAMPER[name_[i]] + ", first to 21", 0.15f); else if (game_ == 2 && int(i) == foe) offer("horseshoe:quit", "Call it off" + (bet > 0 ? ", " + who() + " keeps the " + cash(bet) : ""), 0.15f, 0.8f); }
    }
    bool eyed() { for (int i = 0; i < 2; i++) if (!shoes[i].held && !shoes[i].flying && flat(shoes[i].p, pos) < 2.7f && on(shoes[i].p, 0.30f)) return true; return false; }
    int asked = 0;
    void action(string what, BeamClass@ t) override
    {
        if (what == "solo") { start(1); say("20 shoes. A ringer is 3, within 6 inches is 1", 4.f); } else if (what == "take") { for (int i = 0; i < 2; i++) { shoes[i].held = true; show(shoes[i]); } game.personTouch(inReach(shoes[0].p), 0.42f); play("pick", pos); if (turnOf(n_) == 0) { phase = 1; eWas = true; qWas = true; power = 0.f; } }
        else if (what == "quit") { if (bet > 0) { money = max(0.f, money - bet); won -= bet; losses++; } say("\"Suit yourself.\"", 3.f); over_(); saveSoon(); }
        else if (what.findFirst("ask") == 0) { asked = parseInt(what.substr(3)); if (wonDay != dayCount) { wonDay = dayCount; won = 0.f; } float g = good_[asked]; openMenu("horseshoe", "FIRST TO 21"); menuNote = "Two shoes each, then over to the other stake. A ringer is 3, the closest shoe within 6 inches 1, and ringers cancel each other. " + CAMPER[name_[asked]] + (g > 0.68f ? " looks like somebody who does this every evening." : g < 0.34f ? " has never done this before." : " has done this before."); menuLine("For fun"); if (won < 200.f) { if (money >= 10.f) menuLine("For $10"); if (money >= 50.f) menuLine("For $50"); } else menuNote += "\nThey've lost enough to you today."; menuLine("Not now"); }
    }
    void menu(int n) override
    {
        string l = n < 0 ? "Not now" : menuItems[n]; closeMenu(); if (l == "Not now" || at < 0 || uint(asked) >= men.length()) return; foe = asked; skill = good_[foe]; int b = l == "For $10" ? 10 : l == "For $50" ? 50 : 0; from_ = 0; tidyUp(); start(2); from_ = 0; bet = b; for (int i = 2; i < 4; i++) { shoes[i].held = true; show(shoes[i]); } good("You start. Put the dot on the far stake");
    }

    // ---------------------------------------------------------------- on the screen
    void draw(float dt) override
    {
        if (at < 0 || game_ == 0 || shoes.length() < 4) return; if (poseT > 0.f && now > poseT) { poseT = 0.f; if (foe >= 0 && uint(foe) < men.length()) game.posePerson(men[foe], -1); } thePhone.layer("rigit_horseshoes"); if (phase == 1 && behind())
        {
            vector2 z(26 * U, 300 * U), a(DS.x * 0.5f + 190 * U, DS.y * 0.5f - 150 * U); float w = clamp(fits(arm(0.8f)), 0.f, 1.f), y = a.y + z.y * (1.f - w); fillBox(a - vector2(4, 4) * U, z + vector2(8, 8) * U, color(0, 0, 0, 0.6f), 8); fillBox(vector2(a.x, y - 8 * U), vector2(z.x, 16 * U), rgb(0x5fc27e, 0.55f), 3); fillBox(vector2(a.x, a.y + z.y * (1.f - power)), vector2(z.x, z.y * power), rgb(0xf0b93c, 0.85f), 4); dl.AddLine(vector2(a.x - 5 * U, y), vector2(a.x + z.x + 5 * U, y), rgb(0xffffff), 3 * U);
        }
        // the far stake from above, too far off to see who's closest
        bool some_ = false; for (int i = 0; i < 4; i++) if (!shoes[i].held && flat(shoes[i].p, pit[1 - from_]) < 0.95f) some_ = true; if (some_ && phase != 0) { vector2 s(250 * U, 250 * U), a(DS.x - s.x - 26 * U, DS.y * 0.33f), c = a + s * 0.5f; float k = s.x / 1.15f; fillBox(a - vector2(5, 5) * U, s + vector2(10, 10) * U, rgb(0x14181b, 0.85f), 12); dl.PushClipRect(a, a + s, true); fillBox(a + vector2(0, s.y * 0.5f - 0.46f * k), vector2(s.x, 0.92f * k), rgb(0xb7a274), 4); dl.AddCircle(c, (INCHES6 + 0.0135f) * k, color(1, 1, 1, 0.55f), 40, 2 * U); vector3 d = along(from_), r = side(from_); for (int i = 0; i < 4; i++) { Shoe@ h = shoes[i]; if (h.held || flat(h.p, pit[1 - from_]) > 1.2f) continue; for (int e = 1; e < 9; e++) { vector3 p = h.p + bit(h, e - 1) - pit[1 - from_], q = h.p + bit(h, e) - pit[1 - from_]; dl.AddLine(c + vector2(p.dotProduct(r), -p.dotProduct(d)) * k, c + vector2(q.dotProduct(r), -q.dotProduct(d)) * k, i < 2 ? rgb(0x2f5f9a) : rgb(0xa8431c), 0.024f * k); } } dl.AddCircleFilled(c, max(3.f * U, 0.0135f * k), rgb(0x14181b), 14); dl.PopClipRect(); }
        thePhone.endLayer();
    }
    void save(LocalStorageClass@ d) override { d.setInt("horseshoe_best", best); d.setInt("horseshoe_wins", wins); d.setInt("horseshoe_losses", losses); d.setInt("horseshoe_ringers", ringers); }
    void load(LocalStorageClass@ d) override { leave(); if (!d.exists("horseshoe_best")) return; best = d.getInt("horseshoe_best"); if (d.exists("horseshoe_ringers")) { wins = d.getInt("horseshoe_wins"); losses = d.getInt("horseshoe_losses"); ringers = d.getInt("horseshoe_ringers"); } }
}
