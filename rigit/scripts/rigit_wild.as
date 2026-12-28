// Rig It: animals. They live where nobody else does, keep their distance, and now and then cross the road at the worst moment. Photograph them for the
// field guide on the phone. Included by rigit_list_play.as.
//
// In co-op the one who leads a group has the animals, and the others see the same ones:
//   A at list | A down number yaw | A noise place far      where his are | somebody has run over one of his | something loud
#include "rigit_animals_at.as"

const array<string> WILD_NAME = {"Whitetail doe", "Whitetail buck", "Moose", "Red fox", "Coyote", "Raccoon", "Black bear", "Cottontail rabbit", "Wild turkey"};
const array<int> WILD_PAY = {20, 45, 120, 60, 40, 35, 150, 20, 25}; const array<float> WILD_RUN = {12.f, 13.f, 9.f, 11.f, 11.f, 5.5f, 10.f, 8.f, 6.f}, WILD_WALK = {1.2f, 1.2f, 1.3f, 1.4f, 1.6f, 0.7f, 1.1f, 0.6f, 0.7f}, WILD_SHY = {34.f, 40.f, 26.f, 38.f, 34.f, 20.f, 12.f, 16.f, 24.f}, WILD_LB = {120.f, 180.f, 900.f, 11.f, 35.f, 15.f, 300.f, 3.f, 16.f};
const array<string> WILD_WHERE = {"Woods and fields, mornings and evenings", "Woods and fields, mornings and evenings", "High in the north", "Fields, at night and early", "Hills, at night", "Near towns, at night", "The high forest", "Everywhere, by day", "Fields, by day"};

class Beast
{
    int kind = 0, mode = 0; vector3 p, goal; float yaw = 0.f, speed = 0.f, step = 0.f, t = 0.f, headA = 0.f, bodyA = 0.f, roll_ = 0.f, dead = -1.f; array<Ogre::SceneNode@> n; bool crossing = false, angry = false; int no = 0, from = -1; vector3 to_; float toYaw = 0.f, heard = 0.f;      // mode: 0 grazing, 1 walking, 2 looking up, 3 running, 4 down
    void show()
    {
        string m = "rigit_an_" + AN_MESH[kind]; n.insertLast(spawnProp(m + ".mesh", p, yaw)); n.insertLast(spawnProp(m + "_h.mesh", p, yaw)); n.insertLast(spawnProp(m + "_f.mesh", p, yaw)); n.insertLast(spawnProp(m + "_f.mesh", p, yaw)); if (AN_HIND[kind].y > 0.f) { n.insertLast(spawnProp(m + "_b.mesh", p, yaw)); n.insertLast(spawnProp(m + "_b.mesh", p, yaw)); }
    }
    void hide() { for (uint i = 0; i < n.length(); i++) if (@n[i] != null) hideNode(n[i]); n.resize(0); }
    vector3 ahead() { return yawV(yaw, 1.f, 0.f); }
    void place()
    {
        float bob = speed > 4.f ? abs(sin(step)) * 0.10f * AN_TALL[kind] : 0.f; quaternion q = yawQ(yaw) * quaternion(radian(bodyA), vector3(0, 0, 1)) * quaternion(radian(roll_), vector3(1, 0, 0)); vector3 o = p + vector3(0, bob + (roll_ > 0.01f ? AN_TALL[kind] * 0.16f * (roll_ / 1.57f) : 0.f), 0); if (@n[0] == null) return; n[0].setPosition(o); n[0].setOrientation(q); n[1].setPosition(o + q * AN_HEAD[kind]); n[1].setOrientation(q * quaternion(radian(headA), vector3(0, 0, 1)));
        float amp = min(0.75f, 0.22f + speed * 0.06f) * (speed > 0.05f ? 1.f : 0.f); bool run = speed > 4.f; for (uint i = 2; i < n.length(); i++) { bool fore = i < 4; float side = i % 2 == 0 ? 1.f : -1.f, ph = AN_HIND[kind].y <= 0.f ? (side > 0.f ? 0.f : 3.14f) : run ? (fore ? 0.f : 2.4f) + (side > 0.f ? 0.f : 0.45f) : (side > 0.f ? 0.f : 3.14f) + (fore ? 0.f : 1.57f); vector3 a = fore ? AN_FORE[kind] : AN_HIND[kind]; a.z *= side; float w = sin(step + ph) * amp; if (mode == 4) w = fore ? 0.35f * side : -0.35f * side; n[i].setPosition(o + q * a); n[i].setOrientation(q * quaternion(radian(w), vector3(0, 0, 1))); }
    }
}

Wild@ theWild = null; float noiseAt_ = -9.f;
void wildHear(array<string>@ f, string line, int from) { if (!coopGuest) game.coopPassOn(from, line); if (@theWild != null) theWild.hear(f, from); }
/// Something loud happened
void wildNoise(vector3 at, float far_, bool tell = true) { if (tell && coopOn && now - noiseAt_ > 0.5f) { noiseAt_ = now; game.coopSend("A" + TB + "noise" + TB + spot(at) + TB + num(far_)); } if (@theWild != null) for (uint i = 0; i < theWild.pack.length(); i++) if (flat(theWild.pack[i].p, at) < far_) { theWild.pack[i].angry = false; theWild.flee(theWild.pack[i], at); } }

class Wild : Feature
{
    array<Beast@> pack; float next = 12.f, crossIn = 90.f, howl = 60.f, biteT = 0.f; array<int> shots; bool met = false; int made = 0; float tTell = 0.f; bool told = false;
    Wild() { id = "wild"; @theWild = this; shots.resize(WILD_NAME.length()); }
    void begin() override { phoneAdd("wild", "Field guide", 0x5d7d3a); }
    void leave() override { pack.resize(0); next = 12.f; crossIn = 90.f; for (uint i = 0; i < shots.length(); i++) shots[i] = 0; met = false; }
    void flee(Beast@ b, vector3 from) { if (b.mode == 4) return; vector3 d = b.p - from; d.y = 0; if (d.length() < 0.1f) d = b.ahead(); d.normalise(); float a = roll(-0.5f, 0.5f); b.goal = b.p + vector3(d.x * cos(a) - d.z * sin(a), 0, d.x * sin(a) + d.z * cos(a)) * 160.f; b.mode = 3; b.t = roll(7.f, 12.f); }

    /// What lives here, at this hour? -1: nothing that shows itself
    int whoLives(vector3 p)
    {
        float h = game.getHour(); bool dark = h < 6.f || h > 20.f, edge = (h >= 5.f && h < 9.f) || (h > 16.5f && h < 21.f); float high = p.y; array<float> w = {edge ? 5.f : dark ? 2.f : 1.6f, edge ? 2.5f : 0.8f, high > 420.f ? 1.2f : 0.f, dark || edge ? 1.6f : 0.5f, high > 150.f ? (dark ? 2.f : 0.5f) : 0.f, dark ? 1.8f : 0.f, high > 330.f ? 1.1f : 0.f, dark ? 0.5f : 3.f, dark ? 0.f : 1.8f}; float s = 0.f; for (uint i = 0; i < w.length(); i++) s += w[i]; float x = roll(0.f, s); for (uint i = 0; i < w.length(); i++) { x -= w[i]; if (x <= 0.f) return i; } return 0;
    }
    bool wildGround(vector3 &inout p, float road)
    {
        p.y = game.getGroundHeight(p); if (p.y < 51.2f || p.y > 1500.f || game.getSurfaceHeight(p + vector3(0, 8, 0)) > p.y + 0.5f) return false; for (int k = 0; k < 4; k++) { vector3 q = p + vector3(k == 0 ? 3.f : k == 1 ? -3.f : 0.f, 0, k == 2 ? 3.f : k == 3 ? -3.f : 0.f); if (abs(game.getGroundHeight(q) - p.y) > 2.2f) return false; } vector3 w, u; float o = game.nearestLane(p, w, u); return o < 0.f || o > road;
    }
    void add(int kind, vector3 p, float yaw) { Beast b; b.kind = kind; b.p = b.goal = p; b.yaw = yaw; b.t = roll(1.f, 5.f); b.step = roll(0.f, 6.f); b.no = ++made; b.show(); pack.insertLast(@b); }
    void settle()
    {
        for (int k = 0; k < 6; k++)
        {
            float a = roll(0.f, 6.283f), r = roll(62.f, 120.f); vector3 p = pos + vector3(cos(a) * r, 0, sin(a) * r); if (@me != null && me.getSpeed() > 8.f) { vector3 v = me.getNodeVelocity(0); v.y = 0; v.normalise(); p = pos + v * roll(130.f, 220.f) + vector3(-v.z, 0, v.x) * (roll(0.f, 1.f) < 0.5f ? -1.f : 1.f) * roll(18.f, 60.f); } if (!wildGround(p, 14.f)) continue;
            int w = whoLives(p), many = w == 0 ? 1 + int(roll(0.f, 3.4f)) : w == 8 ? 2 + int(roll(0.f, 3.9f)) : w == 4 ? 1 + int(roll(0.f, 2.4f)) : w == 7 ? 1 + int(roll(0.f, 1.6f)) : 1; float yaw = roll(0.f, 360.f); for (int i = 0; i < many; i++) { vector3 q = p + vector3(roll(-6.f, 6.f), 0, roll(-6.f, 6.f)); if (i > 0 && !wildGround(q, 10.f)) continue; add(w == 0 && i == 0 && roll(0.f, 1.f) < 0.25f ? 1 : w, q, yaw + roll(-60.f, 60.f)); } return;
        }
    }
    /// Out in the country, at dusk, with your foot down
    void crossRoad()
    {
        vector3 at, along; if (!roadside(roll(75.f, 105.f), roll(0.f, 1.f) < 0.5f ? 7.f : -9.f, at, along)) return; vector3 w, u; game.nearestLane(at, w, u); if (game.speedLimit(w) < 38.f || game.speedLimit(w) > 60.f || hoodAt(at) >= 0) return; vector3 d = w - at; d.y = 0; if (d.length() < 0.5f) return; d.normalise(); int k = roll(0.f, 1.f) < 0.7f ? 0 : at.y > 420.f && roll(0.f, 1.f) < 0.4f ? 2 : 1, many = k == 0 ? 1 + int(roll(0.f, 2.6f)) : 1;
        for (int i = 0; i < many; i++) { vector3 p = at - d * (3.f * i) + along * roll(-1.5f, 1.5f); p.y = game.getSurfaceHeight(p + vector3(0, 2.f, 0)); add(k, p, yawOf(d)); Beast@ b = pack[pack.length() - 1]; b.goal = p + d * 46.f; b.crossing = true; b.mode = 3; b.t = 9.f; }
    }
    void frame(float dt) override
    {
        if (dt <= 0.f || dt > 0.3f || tutStep >= 0) return; bool out_ = !indoors() && !inGarage(pos) && hoodAt(pos) < 0 && (!coopOn || game.coopLeads()); if (coopOn) tellPack(dt); next -= dt; if (next <= 0.f) { next = roll(18.f, 48.f); if (out_ && pack.length() < 7) settle(); }
        float v = @me != null ? me.getNodeVelocity(0).length() : 0.f; if (out_ && v > 13.f) { float h = game.getHour(); crossIn -= dt * (h < 7.f || h > 17.5f ? 1.f : 0.3f); if (crossIn <= 0.f) { crossIn = roll(110.f, 300.f); if (pack.length() < 9) crossRoad(); } }
        howl -= dt; if (howl <= 0.f) { howl = roll(120.f, 380.f); float h = game.getHour(); if (out_ && @me == null && (h > 21.f || h < 4.5f)) { float a = roll(0.f, 6.28f); play("coyotes", ear() + vector3(cos(a) * 30.f, 4.f, sin(a) * 30.f), 0.35f); } } biteT -= dt;
        for (int i = int(pack.length()) - 1; i >= 0; i--) { Beast@ b = pack[i]; float d = flat(b.p, pos); if (d > 260.f || (b.dead > 0.f && d > 90.f && now > 0.f && (b.t -= dt) < -60.f)) { b.hide(); pack.removeAt(i); continue; } if (b.from >= 0) { b.heard += dt; if (b.heard > 3.f) { b.hide(); pack.removeAt(i); continue; } follow(b, d, v, dt); } else live(b, d, v, dt); }
    }
    // ---- with friends
    void tellPack(float dt)
    {
        tTell -= dt; if (tTell > 0.f) return; tTell = 0.25f; string s = ""; for (uint i = 0; i < pack.length(); i++) { Beast@ b = pack[i]; if (b.from >= 0 || coopNearest(b.p) > 260.f) continue; s += TB + b.no + " " + b.kind + " " + b.mode + " " + spot(b.p) + " " + formatFloat(b.yaw, "", 0, 0) + " " + formatFloat(b.speed, "", 0, 1) + " " + formatFloat(b.headA, "", 0, 2) + " " + formatFloat(b.roll_, "", 0, 1); }
        if (s != "" || told) game.coopSend("A" + TB + "at" + s); told = s != "";
    }
    void hear(array<string>@ f, int from)
    {
        if (f.length() < 2) return;
        if (f[1] == "noise" && f.length() > 3) wildNoise(unSpot(f[2]), parseFloat(f[3]), false);
        else if (f[1] == "down" && f.length() > 4) { if (parseInt(f[2]) != game.coopMe()) return; for (uint i = 0; i < pack.length(); i++) if (pack[i].from < 0 && pack[i].no == parseInt(f[3])) { Beast@ b = pack[i]; b.mode = 4; b.dead = 1.f; b.t = 0.f; b.angry = false; b.yaw = parseFloat(f[4]); b.speed = 6.f; } }
        else if (f[1] == "at")
        {
            array<string> has; for (uint i = 2; i < f.length(); i++)
            {
                array<string>@ a = f[i].split(" "); if (a.length() < 10) continue; int no = parseInt(a[0]), kind = parseInt(a[1]); if (kind < 0 || kind >= int(WILD_NAME.length())) continue; Beast@ b = null; for (uint k = 0; k < pack.length(); k++) if (pack[k].from == from && pack[k].no == no) @b = pack[k]; vector3 p(parseFloat(a[3]), parseFloat(a[4]), parseFloat(a[5])); has.insertLast(a[0]);
                if (@b == null) { if (flat(p, pos) > 250.f) continue; add(kind, p, parseFloat(a[6])); @b = pack[pack.length() - 1]; b.no = no; b.from = from; } b.heard = 0.f; b.to_ = p; b.toYaw = parseFloat(a[6]); b.goal = p; if (b.mode != 4) b.mode = parseInt(a[2]); b.speed = parseFloat(a[7]); b.headA = parseFloat(a[8]); if (b.mode == 4) b.dead = 1.f;
            }
            for (int k = int(pack.length()) - 1; k >= 0; k--) if (pack[k].from == from && has.find("" + pack[k].no) < 0) { pack[k].hide(); pack.removeAt(k); }
        }
    }
    /// One of a friend's: where he says it is
    void follow(Beast@ b, float d, float v, float dt)
    {
        if (b.mode == 4) b.roll_ = min(1.57f, b.roll_ + dt * 5.f); b.to_ += yawV(b.toYaw, 1.f, 0.f) * b.speed * dt; vector3 g = b.to_ - b.p; float k = min(1.f, dt * 6.f); if (g.length() > 12.f) b.p = b.to_; else b.p += g * k; if (b.speed > 0.05f) b.p.y = game.getSurfaceHeight(b.p + vector3(0, 1.2f, 0));
        float e = b.toYaw - b.yaw; while (e > 180.f) e -= 360.f; while (e < -180.f) e += 360.f; b.yaw += e * k; b.step += b.speed * dt * 2.2f; b.place(); if (b.mode != 4) struck(b, d, v);
    }
    void live(Beast@ b, float d, float v, float dt)
    {
        int k = b.kind; if (b.mode == 4) { b.roll_ = min(1.57f, b.roll_ + dt * 5.f); b.headA = -0.5f; b.speed = max(0.f, b.speed - dt * 14.f); b.p += b.ahead() * b.speed * dt; b.p.y = game.getSurfaceHeight(b.p + vector3(0, 1.f, 0)); b.place(); return; }
        b.t -= dt; float shy = WILD_SHY[k] * (@me != null ? 0.75f + v * 0.02f : inputs.isKeyDown(KC_LCTRL) ? 0.42f : 1.f); vector3 to = b.goal - b.p; to.y = 0; float far_ = to.length(), want = 0.f, turn = 90.f;
        if (b.angry) { b.goal = pos; b.mode = 3; if (@me != null || d > 60.f || indoors()) { b.angry = false; flee(b, pos); } else if (d < 1.9f && biteT <= 0.f) { biteT = 2.5f; hurt(k == 6 ? 0.34f : 0.28f, k == 6 ? "A bear" : "A moose"); play("bear", b.p, 1.f); if (roll(0.f, 1.f) < 0.6f) { b.angry = false; flee(b, pos); } } helpNeeded = 4.f; }
        else if (b.mode != 3)
        {
            if (d < shy) { if ((k == 6 || k == 2) && @me == null && d < (k == 6 ? 11.f : 9.f) && !met) { b.angry = true; met = true; play("bear", b.p, k == 6 ? 1.f : 0.f); bad(k == 6 ? "The bear doesn't want you here. Get in the truck!" : "The moose lowers its head. Run!"); } else if (k != 6 || d < 9.f || @me != null) flee(b, pos); }
            else if (d < shy * 1.7f && b.mode != 2) { b.mode = 2; b.t = roll(2.f, 5.f); }
            else if (b.t <= 0.f) { float x = roll(0.f, 1.f); b.mode = x < 0.55f ? 0 : 1; b.t = roll(4.f, 11.f); if (b.mode == 1) { float a = roll(0.f, 6.28f); vector3 g = b.p + vector3(cos(a), 0, sin(a)) * roll(5.f, 16.f); if (wildGround(g, 9.f)) b.goal = g; else b.mode = 0; } }
        }
        if (b.mode == 1) { if (far_ < 1.f) { b.mode = 0; b.t = roll(4.f, 9.f); } else want = WILD_WALK[k]; } else if (b.mode == 3) { want = WILD_RUN[k] * (b.crossing ? 0.55f : 1.f); turn = 240.f; if (!b.angry && (b.t <= 0.f || far_ < 3.f)) { b.mode = 0; b.t = roll(3.f, 8.f); b.crossing = false; } }
        b.speed += clamp(want - b.speed, -14.f * dt, 11.f * dt); if (want > 0.f && far_ > 0.3f) { float y = yawOf(to * (1.f / max(0.01f, far_))), e = y - b.yaw; while (e > 180.f) e -= 360.f; while (e < -180.f) e += 360.f; b.yaw += clamp(e, -turn * dt, turn * dt); }
        if (b.speed > 0.02f) { vector3 a = b.ahead(); vector3 q = b.p + a * b.speed * dt; float g = game.getSurfaceHeight(q + vector3(0, 1.2f, 0)); if (g < 50.4f || g > b.p.y + 0.9f) { b.speed = 0.f; b.goal = b.p - a * 60.f; if (b.mode == 1) b.mode = 0; } else { float s = (g - b.p.y) / max(0.001f, b.speed * dt); b.bodyA += (clamp(atan(s), -0.6f, 0.6f) - b.bodyA) * min(1.f, dt * 7.f); q.y = b.p.y + (g - b.p.y) * min(1.f, dt * 18.f); b.p = q; b.step += dt * (b.speed > 4.f ? 7.f + 5.f / (0.4f + AN_TALL[k]) : 2.2f * b.speed / max(0.12f, AN_FORE[k].y * 0.55f)); } }
        float h = b.mode == 0 ? (k == 8 ? -0.9f : -1.05f) + 0.08f * sin(now * 1.7f + b.step) : b.mode == 2 ? 0.18f : b.mode == 3 ? -0.12f : -0.15f + 0.05f * sin(b.step * 2.f); if (b.mode == 0 && sin(now * 0.13f + b.step * 3.f) > 0.6f) h = 0.05f; b.headA += (h - b.headA) * min(1.f, dt * 4.f); b.place();
        if (coopOn && !b.angry && b.mode != 3 && b.mode != 4) { int n_ = game.coopFriends(); for (int i = 0; i < n_; i++) if (flat(game.coopFriendAt(i), b.p) < WILD_SHY[k] * 0.75f) { flee(b, game.coopFriendAt(i)); break; } }
        struck(b, d, v);
    }
    /// The one thing nobody wants to happen
    void struck(Beast@ b, float d, float v)
    {
        int k = b.kind; if (@me == null || d > 14.f || v < 4.f || !hasFrame(me)) return; vector3 l = toTruck(me, b.p); Rig@ r = rigOf(me); if (l.x < -3.1f || l.x > r.tail() || abs(l.z) > 1.15f || l.y > 2.f) return; b.mode = 4; b.dead = 1.f; b.t = 0.f; b.speed = v * 0.75f; vector3 vel = me.getNodeVelocity(0); vel.y = 0; vel.normalise(); b.yaw = yawOf(vector3(-vel.z, 0, vel.x)); b.p += vel * 1.2f; if (b.from >= 0) game.coopSend("A" + TB + "down" + TB + b.from + TB + b.no + TB + num(b.yaw)); play("drop_heavy", b.p, min(1.f, 0.3f + WILD_LB[k] / 200.f)); float mph = v * 2.237f, dmg = clamp(WILD_LB[k] / 180.f, 0.f, 2.2f) * mph / 60.f; if (dmg < 0.03f) return;
        array<string> s = {"bumper_front", "nose", "hood", "radiator", "fender_L", "fender_R"}; array<float> f = {0.35f, 0.45f, 0.20f, 0.30f, 0.12f, 0.12f}; string worst = ""; for (uint i = 0; i < s.length(); i++) { int n = SL_ID.find(s[i]); if (n < 0 || !r.has(n)) continue; r.cond[n] = max(0.05f, r.cond[n] - f[i] * dmg * roll(0.6f, 1.2f)); if (worst == "" && r.cond[n] < 0.4f) worst = lower(SL_TITLE[n]); } bad("You hit " + (k == 5 || k == 7 || k == 8 ? "a " : "a ") + lower(WILD_NAME[k]) + (worst != "" ? ". Look at the " + worst : ". Check the front end")); hurt(0.06f * dmg, "The impact"); saveSoon();
    }

    // ---- the field guide
    void snap()
    {
        int best = -1; float bd = 1e9f; vector2 ds = game.getDisplaySize(); for (uint i = 0; i < pack.length(); i++) { Beast@ b = pack[i]; if (b.mode == 4) continue; vector3 c = b.p + vector3(0, AN_TALL[b.kind] * 0.6f, 0); vector2 s; if ((c - game.getCameraPosition()).dotProduct(game.getCameraDirection()) < 0.f || !game.getScreenPosFromWorldPos(c, s)) continue; if (s.x < ds.x * 0.15f || s.x > ds.x * 0.85f || s.y < ds.y * 0.1f || s.y > ds.y * 0.9f) continue; float d = flat(b.p, pos) / max(0.25f, AN_TALL[b.kind]); if (d < 75.f && d < bd) { bd = d; best = i; } }
        if (best < 0) return; int k = pack[best].kind; shots[k]++; float close_ = clamp(1.4f - bd / 70.f, 0.4f, 1.4f); if (shots[k] == 1) { int pay = int(WILD_PAY[k] * close_); money += pay; phoneText("Calder Parks", "Is that a " + lower(WILD_NAME[k]) + "? Beautiful. We'll put it on the board, here's " + cash(pay) + "."); int n = 0; for (uint i = 0; i < shots.length(); i++) if (shots[i] > 0) n++; if (n == int(shots.length())) { money += 500; phoneText("Calder Parks", "That's every animal in the guide. The county thanks you, and so does this check for $500."); } saveSoon(); } else say(WILD_NAME[k] + ", photo " + shots[k], 2.5f);
    }
    void page(Phone@ p) { int n = 0; for (uint i = 0; i < shots.length(); i++) if (shots[i] > 0) n++; p.title("Field guide"); p.words(n + " of " + shots.length() + " photographed. Calder Parks pays for the first good picture of each, more when you're close. Crouch, they don't mind you as much."); for (uint i = 0; i < shots.length(); i++) p.row(shots[i] > 0 ? WILD_NAME[i] : "?", shots[i] > 0 ? shots[i] + (shots[i] == 1 ? " photo" : " photos") : WILD_WHERE[i], shots[i] > 0 ? "" : "up to " + cash(int(WILD_PAY[i] * 1.4f)), shots[i] > 0); }
    void save(LocalStorageClass@ d) override { string s = ""; for (uint i = 0; i < shots.length(); i++) s += shots[i] + " "; d.setString("wild_shots", s); }
    void load(LocalStorageClass@ d) override { leave(); if (!d.exists("wild_shots")) return; array<string>@ f = d.getString("wild_shots").split(" "); for (uint i = 0; i < shots.length() && i < f.length(); i++) shots[i] = parseInt(f[i]); }
}
