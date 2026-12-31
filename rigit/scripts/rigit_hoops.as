// Rig It: basketball. A hoop beside every second town's depot: take the ball, hold E for the power, let go. A game against somebody from the town, or
// just shooting around. Included by rigit_list_play.as.

Hoops@ theHoops = null;
/// Co-op, one ball for all of you:  H place state at   state 1: he has it, 2: he threw it, 0: it lies there
void hoopHear(array<string>@ f, string line, int from) { if (!coopGuest) game.coopPassOn(from, line); if (@theHoops != null && f.length() > 3) theHoops.hear(parseInt(f[1]), parseInt(f[2]), unSpot(f[3]), from); }
const array<int> NO_HOOP = {0, 1, 4, 8, 9, 7, 19, 10, 3, 6, 5};      // where dealers and the auction had their rows
class Hoops : Feature
{
    int whose = -1; float heard = 0.f, tTell = 0.f; bool told = false; vector3 there;
    int at = -1, score = 0, streak = 0, best = 0, shotsLeft = 0, foeScore = 0, bet = 0; bool has_ = false, flying = false, rim = false, eWas = false, counted = false; vector3 hoop, face, ball, vel, foot; float yaw = 0.f, power = 0.f, spin = 0.f, tryT = 0.f; Ogre::SceneNode@ post = null, sphere = null; vector3 from;
    Hoops() { id = "hoops"; @theHoops = this; }
    void tell(float dt)
    {
        if (!coopOn) return; bool on_ = has_ || flying; if (!on_ && !told) return; tTell -= dt; if (tTell > 0.f && on_ == told) return; tTell = 0.08f; told = on_; if (whose < 0) game.coopSend("H" + TB + at + TB + (has_ ? 1 : flying ? 2 : 0) + TB + spot(ball));
    }
    void hear(int n, int st, vector3 p, int from)
    {
        if (n != at || @sphere == null || (has_ && st != 1)) return; if (has_) { if (from > game.coopMe()) return; has_ = false; say("Your friend has the ball", 2.f); } flying = false; heard = 0.f; there = p; whose = st == 0 ? -1 : from; if (st == 0) { ball = p; sphere.setPosition(ball); }
    }
    void leave() override { whose = -1; told = false; at = -1; has_ = flying = false; @post = null; @sphere = null; shotsLeft = 0; best = 0; }
    bool busy() override { return has_ && @me == null; }
    void shut() { if (@post != null) hideNode(post); if (@sphere != null) hideNode(sphere); @post = null; @sphere = null; at = -1; has_ = flying = false; shotsLeft = 0; }
    void open(int i) { array<vector3> r = rowNear(DEPOT_PARK[i] + vector3(0, 0, 0), 3, yaw); at = i; if (r.length() < 3) return; foot = r[1]; @post = spawnProp("rigit_hoop.mesh", foot, yaw); face = yawV(yaw, -1.f, 0.f); hoop = foot + face * 1.15f + vector3(0, 3.05f, 0); ball = foot + face * 3.4f + vector3(0, 0.12f, 0); ball.y = game.getSurfaceHeight(ball + vector3(0, 1.f, 0)) + 0.12f; @sphere = spawnProp("rigit_ball.mesh", ball, 0.f); }
    void frame(float dt) override
    {
        if (tutStep >= 0) return; tryT -= dt; if (tryT <= 0.f) { tryT = 1.5f; int n = -1; for (uint i = 1; i < DEPOT_PARK.length(); i += 2) if (YARD_AT.find(i) < 0 && NO_HOOP.find(i) < 0 && flat(DEPOT_PARK[i], pos) < 150.f) n = i; if (n >= 0 && at < 0) open(n); else if (at >= 0 && flat(DEPOT_PARK[at], pos) > 220.f) shut(); } if (at < 0 || @sphere == null || dt <= 0.f || dt > 0.2f) return;
        tell(dt); if (whose >= 0) { heard += dt; if (heard > 1.5f) { whose = -1; flying = true; vel = vector3(0, 0, 0); counted = true; } else { vector3 g = there - ball; ball = g.length() > 4.f ? there : ball + g * min(1.f, dt * 14.f); spin += dt * 6.f; sphere.setPosition(ball); return; } }
        if (has_) { if (@me != null || flat(pos, hoop) > 22.f || carryId >= 0 || tool != T_NONE) { has_ = false; flying = true; vel = vector3(0, 0, 0); } else { hold(dt); return; } } if (!flying) return;
        for (int s = 0; s < 4; s++)
        {
            float h = dt / 4.f; vector3 was = ball; vel.y -= 9.81f * h; ball += vel * h; spin += h * 9.f; vector3 bp = foot + face * 0.72f + vector3(0, 3.45f, 0), rel = ball - bp; float x = rel.dotProduct(face), z = rel.dotProduct(vector3(-face.z, 0, face.x)); if (abs(z) < 0.95f && abs(rel.y) < 0.62f && abs(x) < 0.14f) { float vn = vel.dotProduct(face); if ((x >= 0.f) == (vn < 0.f)) { vel -= face * (vn * 1.62f); ball += face * (x >= 0.f ? 0.14f - x : -0.14f - x); play("drop_can", ball, 0.4f); rim = true; } }
            vector3 q = ball - hoop; float d = sqrt(q.x * q.x + q.z * q.z); if (abs(q.y) < 0.12f && d > 0.10f && d < 0.36f && !counted) { vector3 n(q.x / max(0.01f, d), 0, q.z / max(0.01f, d)); if (d >= 0.215f) { vector3 c = hoop + n * 0.23f, o = ball - c; float l = o.length(); if (l < 0.125f && l > 0.001f) { o = o * (1.f / l); float vn = vel.dotProduct(o); if (vn < 0.f) { vel -= o * (vn * 1.55f); play("clang", ball, 0.25f); rim = true; } ball = c + o * 0.126f; } } }
            if (!counted && was.y >= hoop.y && ball.y < hoop.y && d < 0.215f && vel.y < 0.f) { counted = true; vel.x *= 0.25f; vel.z *= 0.25f; made(); }
            float g = game.getSurfaceHeight(ball + vector3(0, 0.4f, 0)) + 0.12f; if (ball.y < g) { ball.y = g; if (vel.y < -1.2f) play("thump", ball, min(0.7f, -vel.y * 0.09f)); vel.y = vel.y < -0.9f ? -vel.y * 0.66f : 0.f; vel.x *= 0.86f; vel.z *= 0.86f; if (!counted) { counted = true; missed(); } if (vel.length() < 0.25f) { flying = false; vel = vector3(0, 0, 0); } }
        }
        sphere.setPosition(ball); sphere.setOrientation(quaternion(radian(spin), vector3(-vel.z, 0, vel.x + 0.01f).normalisedCopy())); if (flat(ball, foot) > 30.f) { ball = foot + face * 3.4f + vector3(0, 0.12f, 0); ball.y = game.getSurfaceHeight(ball + vector3(0, 1.f, 0)) + 0.12f; flying = false; sphere.setPosition(ball); }
    }
    void hold(float dt)
    {
        bool e = inputs.isKeyDown(KC_E); vector3 r(-fwd.z, 0, fwd.x); float up = power > 0.f ? 1.9f : 1.15f + 0.25f * abs(sin(now * 5.f)) * (pos.distance(foot) > 0.f ? 0.f : 1.f); ball = pos + fwd * 0.42f + vector3(0, up, 0); sphere.setPosition(ball); game.personReach(1, ball - r * 0.13f, ball + r * 0.13f, 3); objTitle = shotsLeft > 0 ? "YOU " + score + "   THEM " + foeScore : "HOOPS"; objText = "Look at the backboard, hold E for the power, let go to shoot. Q puts the ball down."; if (inputs.isKeyDown(KC_Q)) { has_ = false; flying = true; counted = true; vel = fwd * 1.f; return; }
        if (!e) eWas = false; if (e && !eWas) { power = min(1.f, power + dt * 0.62f); return; } if (power <= 0.f) return;
        vector3 dir = game.getCameraDirection(); dir.y = 0; dir.normalise(); vector3 to = hoop - ball; float d = sqrt(to.x * to.x + to.z * to.z), ang = 0.92f, best_ = sqrt(max(1.f, 9.81f * d * d / (2.f * cos(ang) * cos(ang) * max(0.2f, d * tan(ang) - to.y)))); vector3 aim_ = vector3(to.x, 0, to.z).normalisedCopy(); float off = dir.x * aim_.z - dir.z * aim_.x; if (abs(off) < 0.10f) { dir = dir * 0.2f + aim_ * 0.8f; dir.normalise(); }        // the last of it is in the wrist
        float v = 3.6f + 9.6f * power; if (abs(v - best_) < 0.28f) v = best_ + (v - best_) * 0.35f; vel = dir * (v * cos(ang)) + vector3(0, v * sin(ang), 0); from = pos; power = 0.f; has_ = false; flying = true; counted = rim = false; play("swing", ball, 0.3f);
    }
    float want() { vector3 to = hoop - (pos + fwd * 0.42f + vector3(0, 1.9f, 0)); float d = sqrt(to.x * to.x + to.z * to.z), a = 0.92f; return clamp((sqrt(max(1.f, 9.81f * d * d / (2.f * cos(a) * cos(a) * max(0.2f, d * tan(a) - to.y)))) - 3.6f) / 9.6f, 0.f, 1.f); }
    void made() { float d = flat(from, hoop); int p = d > 6.7f ? 3 : 2; streak++; if (streak > best) best = streak; score += p; play("good", hoop, 0.5f); good((rim ? "In!  +" : "Nothing but net!  +") + p + (streak > 2 ? "   " + streak + " in a row" : "")); after(); }
    void missed() { streak = 0; after(); }
    /// Theirs comes right after yours
    void after()
    {
        if (shotsLeft <= 0) return; shotsLeft--; float x = roll(0.f, 1.f); int p = x < 0.16f ? 3 : x < 0.52f ? 2 : 0; foeScore += p; say(p > 0 ? "They answer with " + p + ".   " + score + " : " + foeScore : "They miss.   " + score + " : " + foeScore, 3.f); if (shotsLeft > 0) return;
        if (score == foeScore) say("A draw. Nobody pays", 4.f); else if (score > foeScore) { money += bet; good("You win " + score + " to " + foeScore + (bet > 0 ? ", +" + cash(bet) : "")); } else { money = max(0.f, money - bet); bad("You lose " + score + " to " + foeScore + (bet > 0 ? ", -" + cash(bet) : "")); } bet = 0; score = foeScore = 0; saveSoon();
    }
    void offers(BeamClass@ t) override { if (has_ || whose >= 0 || at < 0 || @sphere == null || @me != null || carryId >= 0 || tool != T_NONE) return; if (pos.distance(ball) < 2.2f && on(ball, 0.55f)) offer("hoops:take", "Pick up the ball", 0.1f); else if (flat(pos, foot) < 2.6f && shotsLeft == 0 && on(foot + vector3(0, 1.4f, 0), 0.7f)) offer("hoops:game", "Play somebody, ten shots each", 0.2f); }
    void action(string what, BeamClass@ t) override { if (what == "take") { has_ = true; flying = false; power = 0.f; eWas = true; play("pick", pos); } else { openMenu("hoops", "TEN SHOTS EACH"); menuNote = "Two points, three from beyond 22 feet."; menuLine("For fun"); if (money >= 20) menuLine("For $20"); if (money >= 100) menuLine("For $100"); menuLine("Not now"); } }
    void menu(int n) override { string l = n < 0 ? "Not now" : menuItems[n]; closeMenu(); if (l == "Not now") return; bet = l == "For $20" ? 20 : l == "For $100" ? 100 : 0; shotsLeft = 10; score = foeScore = streak = 0; good("You start. Get the ball"); }
    void draw(float dt) override
    {
        if (!has_ || at < 0) return; thePhone.layer("rigit_hoops"); vector2 z(26 * U, 300 * U), a(DS.x * 0.5f + 190 * U, DS.y * 0.5f - 150 * U); fillBox(a - vector2(4, 4) * U, z + vector2(8, 8) * U, color(0, 0, 0, 0.6f), 8); float w = want(), y = a.y + z.y * (1.f - w); fillBox(vector2(a.x, y - 9 * U), vector2(z.x, 18 * U), rgb(0x5fc27e, 0.55f), 3); fillBox(vector2(a.x, a.y + z.y * (1.f - power)), vector2(z.x, z.y * power), rgb(0xf0b93c, 0.85f), 4); dl.AddLine(vector2(a.x - 5 * U, y), vector2(a.x + z.x + 5 * U, y), rgb(0xffffff), 3 * U); if (shotsLeft > 0) halo(F_BOLD, 24, vector2(a.x + z.x * 0.5f, a.y - 28 * U), color(1, 1, 1, 1), color(0, 0, 0, 0.7f), "" + shotsLeft); thePhone.endLayer();
    }
    void save(LocalStorageClass@ d) override { d.setInt("hoops_best", best); }
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("hoops_best")) best = d.getInt("hoops_best"); }
}
